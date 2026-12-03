param(
  [Parameter(Mandatory=$true)][string]$Package,
  [Parameter(Mandatory=$true)][string]$Profile,
  [string]$ImportCache
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$packagePath = [IO.Path]::GetFullPath((Join-Path $root $Package))
$profilePath = [IO.Path]::GetFullPath((Join-Path $root $Profile))
if (!$packagePath.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase) -or
    !$profilePath.StartsWith((Join-Path $root 'pilot-data\desktop-rehearsals\'), [StringComparison]::OrdinalIgnoreCase)) {
  throw 'Package must be inside SSV and profile inside pilot-data/desktop-rehearsals.'
}
$executable = Join-Path $packagePath 'Star-System-Viewer.exe'
if (!(Test-Path -LiteralPath $executable -PathType Leaf)) { throw 'Packaged executable not found.' }
$stopFile = Join-Path $profilePath 'close-request'
if (Test-Path -LiteralPath $stopFile) { throw 'Remove only the previous rehearsal close-request before restarting.' }
$arguments = @('--profile', ('"' + $profilePath + '"'), '--port', '8766')
if ($ImportCache) {
  $cache = [IO.Path]::GetFullPath((Join-Path $root $ImportCache))
  if (!$cache.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Use a project-local test cache.' }
  $arguments += @('--import-cache', ('"' + $cache + '"'))
}
$keys = @('PATH','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','PYTHONNOUSERSITE','WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS')
# Never let a smoke test attach to an older or unrelated instance.
$listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
if (@($listeners | Where-Object { $_.Port -in 8766,9335 }).Count) {
  throw 'Test ports 8766/9335 are occupied. Close the previous isolated test before starting another.'
}
# CloseMainWindow cannot discover an SW_HIDE window. Locate only the window
# owned by this launcher child and send WM_CLOSE so WebView2 flushes storage.
if (-not ('SsvRehearsalWindow' -as [type])) {
  Add-Type @'
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class SsvRehearsalWindow {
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
$old = @{}
foreach ($key in $keys) { $old[$key] = [Environment]::GetEnvironmentVariable($key, 'Process') }
$process = $null
try {
  $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
  Remove-Item Env:PYTHONPATH,Env:PYTHONHOME,Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
  $env:PYTHONNOUSERSITE = '1'
  # Test-only WebView2 inspection, never configured by the application launcher.
  $env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS = '--remote-debugging-port=9335 --remote-debugging-address=127.0.0.1'
  $process = Start-Process -FilePath $executable -ArgumentList $arguments -WorkingDirectory $packagePath -WindowStyle Hidden -PassThru
  Write-Output ("Frozen test PID: " + $process.Id + "; Python/Node removed from PATH")
  $deadline = [DateTime]::UtcNow.AddMinutes(4)
  while ([DateTime]::UtcNow -lt $deadline) {
    $process.Refresh()
    if ($process.HasExited -or (Test-Path -LiteralPath $stopFile)) { break }
    Start-Sleep -Milliseconds 200
  }
} finally {
  foreach ($key in $keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
  if ($process) {
    $process.Refresh()
    if (!$process.HasExited) {
      # Request normal closure of only this exact child, so WebView2 flushes storage.
      if (!$process.CloseMainWindow()) {
        $windows = @([SsvRehearsalWindow]::Find([uint32]$process.Id))
        if ($windows.Count -ne 1 -or ![SsvRehearsalWindow]::PostMessage($windows[0],0x0010,[IntPtr]::Zero,[IntPtr]::Zero)) {
          throw 'Could not identify and close the exact isolated test window. No other process was stopped.'
        }
      }
      if (!$process.WaitForExit(15000)) {
        throw 'Isolated desktop did not close normally; inspect its window. No other process was stopped.'
      }
    }
    Write-Output ("Frozen test exited: " + $process.ExitCode)
    if ($process.ExitCode -ne 0) { throw 'Packaged app failed; inspect this profile log.' }
  }
}
