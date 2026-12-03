# Uses PowerShell 5.1-era APIs; guest execution is pending. Host rehearsed on 7.6.5.
# No Python, Node, Docker or test framework is required by this runner.
param(
  [Parameter(Mandatory=$true)][string]$OutputDirectory,
  [switch]$Reopen,
  [switch]$HostRehearsal
)
$ErrorActionPreference = 'Stop'
if (![IO.Path]::IsPathRooted($OutputDirectory)) { throw 'Use an absolute local output directory.' }
$output = [IO.Path]::GetFullPath($OutputDirectory)
if ($output -match '(?i)(^|[\\/])OneDrive[^\\/]*([\\/]|$)') { throw 'Choose a local directory outside OneDrive.' }
if ($output -eq [IO.Path]::GetPathRoot($output)) { throw 'Do not use a drive root.' }
$phase = if ($Reopen) {'reopen'} else {'first'}
$archive = Join-Path $PSScriptRoot 'Star-System-Viewer.zip'
$artifact = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'expected-artifact.json') -Raw | ConvertFrom-Json
if ($artifact.schema_version -ne 2 -or $artifact.acceptance_contract -ne 'family-reference-28-offline-v1' -or
    $artifact.automated_source_downloads -ne $false) { throw 'Unsupported acceptance contract. Regenerate the current family test kit.' }
$expected = $artifact.candidate_sha256
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Candidate checksum mismatch.' }
if ((Get-Item -LiteralPath $archive).Length -ne $artifact.candidate_bytes) { throw 'Candidate size mismatch.' }
# Check before extraction: an occupied rehearsal must not leave a half-created run.
$listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
if (@($listeners | Where-Object { $_.Port -in 8766,9335 }).Count) {
  throw 'Test ports 8766/9335 are occupied. Close the other isolated rehearsal; do not change profile ports.'
}
if ($Reopen) {
  if (!(Test-Path -LiteralPath (Join-Path $output 'first-result.json'))) { throw 'Run first launch before reopen.' }
  $first = Get-Content -LiteralPath (Join-Path $output 'first-result.json') -Raw | ConvertFrom-Json
  if ($first.status -ne 'automated_checks_passed_manual_gates_open' -or $first.candidate_sha256 -ne $expected) {
    throw 'Reopen requires a successful first run of this exact candidate. Keep failed evidence; use a new run.'
  }
  if (Test-Path -LiteralPath (Join-Path $output 'reopen-result.json')) { throw 'Reopen evidence already exists; use a new rehearsal instead of overwriting it.' }
} else {
  if (Test-Path -LiteralPath $output) { throw 'First launch requires a NEW output folder; no existing profile will be overwritten.' }
  New-Item -ItemType Directory -Path $output | Out-Null
  Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $output 'application')
}
$executable = Join-Path $output 'application\Star-System-Viewer\Star-System-Viewer.exe'
$manifest = Get-Content -LiteralPath (Join-Path (Split-Path $executable) 'package-manifest.json') -Raw | ConvertFrom-Json
$packageRoot = Split-Path $executable
$listedFiles = @($manifest.files.PSObject.Properties.Name)
foreach ($item in $manifest.files.PSObject.Properties) {
  $file = [IO.Path]::GetFullPath((Join-Path (Split-Path $executable) $item.Name))
  if (!$file.StartsWith((Split-Path $executable) + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Manifest path escapes package.' }
  if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $item.Value.sha256) { throw ('Packaged file changed: ' + $item.Name) }
  if ((Get-Item -LiteralPath $file).Length -ne $item.Value.bytes) { throw ('Packaged file size changed: ' + $item.Name) }
}
$actualFiles = @(Get-ChildItem -LiteralPath $packageRoot -File -Recurse -Force | ForEach-Object {
  $_.FullName.Substring($packageRoot.Length + 1).Replace('\','/')
})
if (@(Compare-Object ($listedFiles + 'package-manifest.json') $actualFiles).Count) { throw 'Unexpected or missing packaged files.' }
$profile = Join-Path $output 'profile'
$origin = 'http://127.0.0.1:8766'
$debug = 'http://127.0.0.1:9335'
$computer = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
$report = [ordered]@{
  schema_version=2; phase=$phase; status='failed'; candidate_sha256=$expected
  acceptance_contract=$artifact.acceptance_contract; source_downloads_requested_by_runner=$false
  environment_scope=$(if($HostRehearsal){'host_rehearsal_not_clean_guest'}else{'operator_declared_guest_not_independently_verified'})
  clean_machine_certified=$false; native_file_dialogs='not_tested'
  powershell_version=$PSVersionTable.PSVersion.ToString()
  os=$os.Caption; os_build=$os.BuildNumber; machine_model=$computer.Model
  checks=@()
}
$envNames = @('PATH','PYTHONHOME','PYTHONPATH','VIRTUAL_ENV','PYTHONNOUSERSITE','WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS')
$oldEnv = @{}; foreach($name in $envNames) {$oldEnv[$name]=[Environment]::GetEnvironmentVariable($name,'Process')}
$process=$null; $socket=$null; $script:messageId=0

function Write-Json($path,$value) {
  [IO.File]::WriteAllText($path,($value|ConvertTo-Json -Depth 30),[Text.UTF8Encoding]::new($false))
}
function Cdp($method,$parameters) {
  $script:messageId++
  $id=$script:messageId
  $payload=@{id=$id;method=$method;params=$parameters}|ConvertTo-Json -Compress -Depth 20
  $bytes=[Text.Encoding]::UTF8.GetBytes($payload)
  $cancel=[Threading.CancellationTokenSource]::new(20000)
  try {
    $null=$socket.SendAsync([ArraySegment[byte]]::new($bytes),[Net.WebSockets.WebSocketMessageType]::Text,$true,$cancel.Token).GetAwaiter().GetResult()
    do {
      $memory=[IO.MemoryStream]::new()
      try {
        do {
          $buffer=New-Object byte[] 32768
          $received=$socket.ReceiveAsync([ArraySegment[byte]]::new($buffer),$cancel.Token).GetAwaiter().GetResult()
          if ($received.MessageType -eq [Net.WebSockets.WebSocketMessageType]::Close) { throw 'Test connection closed.' }
          $memory.Write($buffer,0,$received.Count)
          if ($memory.Length -gt 16777216) { throw 'Test response exceeded its limit.' }
        } until($received.EndOfMessage)
        $message=[Text.Encoding]::UTF8.GetString($memory.ToArray())|ConvertFrom-Json
      } finally {$memory.Dispose()}
    } until($message.id -eq $id)
    if($message.error){throw ($message.error|ConvertTo-Json -Compress)}
    return $message.result
  } finally {$cancel.Dispose()}
}
function Js($expression) {
  $result=Cdp 'Runtime.evaluate' @{expression=$expression;awaitPromise=$true;returnByValue=$true}
  if($result.exceptionDetails){throw ($result.exceptionDetails|ConvertTo-Json -Depth 8 -Compress)}
  return $result.result.value
}
function Check($ok,$description) {
  if(!$ok){throw $description}
  $report.checks += $description
}
function Wait-Js($expression) {
  $deadline=[DateTime]::UtcNow.AddSeconds(20)
  do {
    if (Js ('Boolean('+$expression+')')) { return }
    Start-Sleep -Milliseconds 150
  } until ([DateTime]::UtcNow -ge $deadline)
  throw ('Viewer did not reach expected state: '+$expression)
}
function Search-Object($name) {
  $literal=$name|ConvertTo-Json -Compress
  $null=Js "(()=>{const e=document.querySelector('#objectSearch');e.value=$literal;e.dispatchEvent(new Event('input',{bubbles:true}));})()"
  Wait-Js "document.querySelector('#universalSearchResults')?.textContent.includes($literal)"
  $null=Js "document.querySelector('#universal-search-result-0').click()"
  Wait-Js "document.querySelector('#details')?.textContent.includes($literal)"
  Check $true ('Search and select '+$name)
}
# Hidden test window: close only our exact child normally, allowing IndexedDB to flush.
if (-not ('SsvAcceptanceWindow' -as [type])) {
  Add-Type @'
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class SsvAcceptanceWindow {
  public delegate bool Callback(IntPtr hwnd, IntPtr param);
  [DllImport("user32.dll")] static extern bool EnumWindows(Callback callback, IntPtr param);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int max);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr w, IntPtr l);
  public static IntPtr[] Find(uint pid) {
    var result = new List<IntPtr>();
    EnumWindows((h,p) => {
      uint owner; GetWindowThreadProcessId(h, out owner);
      if (owner == pid) {
        var text = new StringBuilder(256); GetWindowText(h, text, 256);
        if (text.ToString().StartsWith("Star System Viewer", StringComparison.Ordinal)) result.Add(h);
      }
      return true;
    }, IntPtr.Zero);
    return result.ToArray();
  }
}
'@
}

try {
  $env:PATH="$env:SystemRoot\System32;$env:SystemRoot"
  Remove-Item Env:PYTHONHOME,Env:PYTHONPATH,Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
  $env:PYTHONNOUSERSITE='1'
  $env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS='--remote-debugging-port=9335 --remote-debugging-address=127.0.0.1'
  $process=Start-Process -FilePath $executable -ArgumentList @('--profile',('"'+$profile+'"'),'--port','8766') -WorkingDirectory (Split-Path $executable) -WindowStyle Hidden -PassThru
  $deadline=[DateTime]::UtcNow.AddSeconds(60); $tab=$null
  do {
    try {$tab=@(Invoke-RestMethod ($debug+'/json/list') -TimeoutSec 2)|Where-Object {$_.url -like ($origin+'/*')}|Select-Object -First 1} catch {}
    if(!$tab){Start-Sleep -Milliseconds 300}
    $process.Refresh()
    if($process.HasExited){throw 'Application exited before the viewer became ready.'}
  } until($tab -or [DateTime]::UtcNow -ge $deadline)
  if(!$tab){throw 'No test viewer appeared; inspect the app prerequisite message or profile log.'}
  $socket=[Net.WebSockets.ClientWebSocket]::new()
  $uri=[Uri]$tab.webSocketDebuggerUrl
  if($uri.Scheme -ne 'ws' -or $uri.Host -ne '127.0.0.1' -or $uri.Port -ne 9335){throw 'Refusing non-local debugging connection.'}
  $connectTimeout=[Threading.CancellationTokenSource]::new(10000)
  try {$null=$socket.ConnectAsync($uri,$connectTimeout.Token).GetAwaiter().GetResult()}
  finally {$connectTimeout.Dispose()}
  $null=Cdp 'Runtime.enable' @{}
  $null=Cdp 'Page.enable' @{}
  $null=Cdp 'Emulation.setFocusEmulationEnabled' @{enabled=$true}
  $report.focus_emulated=$true
  $deadline=[DateTime]::UtcNow.AddSeconds(30)
  do {
    $ready=Js "Boolean(document.querySelector('#simulationStatus')?.textContent.includes('nasa-jpl-approximate-offline'))"
    if(!$ready){Start-Sleep -Milliseconds 200}
  } until($ready -or [DateTime]::UtcNow -ge $deadline)
  Check $ready 'Offline approximate viewer became ready without development runtimes on PATH'
  $state=Js "(async()=>({health:(await fetch('/health')).status,ready:(await fetch('/ready')).status,sync:(await fetch('/api/sync',{method:'POST'})).status,objects:(await (await fetch('/api/objects')).json()).objects,config:await(await fetch('/api/app-config')).json()}))()"
  $report.object_count=@($state.objects).Count
  Check ($state.health -eq 200 -and $state.ready -eq 200 -and $report.object_count -eq 28) '28 offline bodies including Moon and 18 asteroid references; health/readiness 200'
  $moon=$state.objects|Where-Object {$_.object_id -eq 'moon'}
  $vesta=$state.objects|Where-Object {$_.object_id -eq 'vesta'}
  Check ($moon.state_vector.kernel_target.target_naif_id -eq 301 -and $moon.reference_parent.state_vector.kernel_target.target_naif_id -eq 399 -and
    $moon.state_vector.epoch_utc -eq $moon.reference_parent.state_vector.epoch_utc -and $moon.data_quality.label -like '*not current*') 'Moon physical-center fixed reference and same-epoch Earth anchor remain explicit'
  Check (@($state.objects|Where-Object {$_.reference_only}).Count -eq 18 -and $vesta.reference_only -and
    $vesta.state_vector.epoch_utc -like '2026-08-03*' -and $vesta.data_quality.label -like '*not current*') '18 fixed-epoch asteroid references are not presented as current ephemerides'
  Check ($state.sync -eq 403 -and $state.config.desktop_mode -and !$state.config.usage_enabled) 'Remote refresh rejected and analytics disabled'
  Check ($state.config.satellite_overlay_enabled -and $state.config.satellite_layer_format -eq 'csv_omm') 'Modern satellite capability is available, not automatically requested'
  Wait-Js "document.querySelector('#showSatellites') && !document.querySelector('#showSatellites').disabled"
  Check (Js "!document.querySelector('#showSatellites').checked") 'Satellite layer remains off; automated run makes no GP requests'
  $syncStatus=Js "fetch('/api/sync/status').then(r=>r.json())"
  Check ($null -eq $syncStatus.last_successful_sync_at_utc) 'Bundled references do not fabricate a successful source sync'
  $null=Js "document.querySelector('#toggleSimulation').click()"
  $paused=Js "document.querySelector('#simulationTime').dateTime"
  Start-Sleep -Milliseconds 700
  Check ((Js "document.querySelector('#simulationTime').dateTime") -eq $paused) 'Clock pauses deterministically'
  $null=Js "document.querySelector('#toggleSimulation').click()"
  Start-Sleep -Milliseconds 700
  Check ((Js "document.querySelector('#simulationTime').dateTime") -ne $paused) 'Clock resumes'
  Search-Object 'Earth'
  Search-Object 'Vesta'
  Check (Js "document.querySelector('#details').textContent.includes('not the current position')") 'Vesta selection shows its reference limitation'
  Search-Object 'Mare Tranquillitatis'
  Check (Js "document.querySelector('#details').textContent.includes('not current') && !document.querySelector('#details').textContent.includes('Lunar phase')") 'Official lunar feature is selectable without a false current phase'
  if($Reopen){
    $backup=Get-Content -LiteralPath (Join-Path $output 'synthetic-backup.json') -Raw
    $literal=$backup|ConvertTo-Json -Compress
    $equal=Js "(async()=>{const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');const s=await openWorkspaceStore();try{const a=await s.list(),b=JSON.parse($literal).records;const sort=x=>x.sort((p,q)=>p.id.localeCompare(q.id));return JSON.stringify(sort(a))===JSON.stringify(sort(b));}finally{s.close();}})()"
    Check $equal 'Exact synthetic bookmark and lunar coordinates survive full process restart'
  }else{
    $backup=Js "(async()=>{const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');const {newRecord}=await import('/assets/js/workspace-model.mjs');const s=await openWorkspaceStore();try{await s.save(newRecord('bookmark',{name:'Clean Windows test Earth',target:{kind:'body',body_id:'earth'},at_utc:null}));await s.save(newRecord('surface_annotation',{name:'Clean Windows test pin',body_id:'moon',latitude_deg:8.5,longitude_deg_east:31.4,coordinate_system:'planetocentric-east-positive',surface_model:'sphere'}));const backup=await s.exportJson();const result=await s.importJson(backup);if(result.conflicts)throw Error('Unexpected conflict');return backup;}finally{s.close();}})()"
    [IO.File]::WriteAllText((Join-Path $output 'synthetic-backup.json'),$backup,[Text.UTF8Encoding]::new($false))
    Check $true 'Real IndexedDB write and synthetic JSON backup round trip'
  }
  $image=Cdp 'Page.captureScreenshot' @{format='png'}
  [IO.File]::WriteAllBytes((Join-Path $output ($phase+'.png')),[Convert]::FromBase64String($image.data))
  $report.status='automated_checks_passed_manual_gates_open'
} catch {
  $report.error=$_.Exception.Message
} finally {
  if($socket){$socket.Dispose()}
  foreach($name in $envNames){[Environment]::SetEnvironmentVariable($name,$oldEnv[$name],'Process')}
  if($process){
    $process.Refresh()
    if(!$process.HasExited){
      $closed=$process.CloseMainWindow()
      if(!$closed){
        $windows=@([SsvAcceptanceWindow]::Find([uint32]$process.Id))
        if($windows.Count -eq 1){$closed=[SsvAcceptanceWindow]::PostMessage($windows[0],0x0010,[IntPtr]::Zero,[IntPtr]::Zero)}
      }
      if(!$closed -or !$process.WaitForExit(15000)){
        $report.status='failed';$report.close_error='Only this test process did not close normally; no other app was stopped.'
      }
    }
    if($process.HasExited){
      $report.exit_code=$process.ExitCode
      if($process.ExitCode -ne 0){$report.status='failed'}
    }
  }
  Write-Json (Join-Path $output ($phase+'-result.json')) $report
}
$report|ConvertTo-Json -Depth 10
if($report.status -eq 'failed'){exit 1}
exit 0
