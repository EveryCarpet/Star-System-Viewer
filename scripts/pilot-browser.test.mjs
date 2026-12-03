// Local integration check. Start an isolated Edge CDP instance on port 9225.
// Tests event handlers via DOM actions; not a substitute for hardware pointer/performance QA.
import assert from "node:assert/strict";
import {mkdir, writeFile, readFile, mkdtemp} from "node:fs/promises";
import {fileURLToPath} from "node:url";
const origin=process.env.SSV_PILOT_ORIGIN || "http://127.0.0.1:8001";
const debug="http://127.0.0.1:9225";
const tab=await (await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
const socket=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
let sequence=0;
const pending=new Map(), errors=[], violations=[], requests=[];
socket.onmessage=({data})=>{
  const message=JSON.parse(data);
  if(message.method==="Network.requestWillBeSent") requests.push(message.params.request);
  if(message.method==="Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
  if(message.method==="Log.entryAdded" && message.params.entry.source==="security") violations.push(message.params.entry.text);
  const entry=pending.get(message.id);
  if(entry) {clearTimeout(entry.timer);pending.delete(message.id);message.error?entry.reject(message.error):entry.resolve(message.result);}
};
function command(method,params={}) {
  return new Promise((resolve,reject)=>{
    const id=++sequence, timer=setTimeout(()=>{pending.delete(id);reject(new Error(method+" timed out"));},20000);
    pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));
  });
}
async function evaluate(expression) {
  const result=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(expression) {
  for(let i=0;i<100;i++) {if(await evaluate("Boolean("+expression+")"))return; await pause(100);}
  throw new Error("Timed out: "+expression);
}
async function screenshot(name) {
  const folder=new URL("../frontend/node_modules/.cache/pilot-verification/",import.meta.url);
  await mkdir(folder,{recursive:true});
  const shot=await command("Page.captureScreenshot",{format:"png"});
  await writeFile(new URL(name+".png",folder),Buffer.from(shot.data,"base64"));
}
try {
  await command("Runtime.enable");await command("Page.enable");await command("Log.enable");
  await command("Network.enable");
  await command("Network.enable");await command("Network.setCacheDisabled",{cacheDisabled:true});
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:origin+"/viewer?object=earth&at=2026-09-01T12%3A00%3A00Z"});
  await until("document.querySelector('#toggleSimulation')?.textContent==='Resume' && document.querySelector('#details')?.textContent.includes('Earth')");
  assert.ok(await evaluate("document.querySelector('#manualSync').disabled"));
  assert.ok(await evaluate("document.querySelector('#pilotNotice').textContent.includes('Read-only')"));
  await until("document.querySelector('#ephemerisProviderBadge').textContent.includes('offline')");
  await until("document.querySelector('#details').textContent.includes('Earth')");
  await evaluate("document.querySelector('#shareSelection').click()");
  await until("document.querySelector('#shareUrl').value.includes('object=earth')");
  const link=await evaluate("document.querySelector('#shareUrl').value");
  assert.equal(new URL(link).searchParams.get("at"),"2026-09-01T12:00:00.000Z");
  const paused=await evaluate("document.querySelector('#simulationTime').textContent");
  await pause(1100);
  assert.equal(await evaluate("document.querySelector('#simulationTime').textContent"),paused);
  await evaluate("document.querySelector('#toggleSimulation').click()");
  await pause(1300);
  assert.notEqual(await evaluate("document.querySelector('#simulationTime').textContent"),paused);
  await evaluate("document.querySelector('#toggleSimulation').click()");
  await evaluate("(()=>{const e=document.querySelector('#objectSearch');e.value='Ear';e.dispatchEvent(new Event('input',{bubbles:true}));})()");
  await until("document.querySelector('#universalSearchResults').textContent.includes('Earth')");
  await screenshot("viewer-earth");
  console.log("PASS: Earth UTC deep link, pause/resume, search, provider badge, read-only controls, copy link.");
  await until("document.querySelector('#dataBasis')?.textContent.startsWith('Approximate calculated state.')");
  await until("document.querySelector('#catalogCoverage')?.textContent.includes('cached orbital-element sets')");
  assert.equal(await evaluate("document.querySelector('#pilotHelp details summary').textContent"), "Privacy");
  assert.equal(await evaluate("document.querySelectorAll('#pilotHelp nav a').length"), 3);
  await evaluate("window.ssvTestFetch=window.fetch;window.fetch=(input,...args)=>String(input).includes('/api/simulation/state')?Promise.reject(new Error('Simulated calculation failure')):window.ssvTestFetch(input,...args)");
  await evaluate("document.querySelector('#returnToNow').click()");
  await until("document.querySelector('#dataBasis').textContent.includes('Update failed')");
  await evaluate("window.fetch=window.ssvTestFetch;delete window.ssvTestFetch;document.querySelector('#returnToNow').click()");
  await until("document.querySelector('#dataBasis').textContent.startsWith('Approximate calculated state.')");
  console.log("PASS: data provenance status, catalog coverage, retained-failure warning and recovery.");

  await command("Page.navigate",{url:origin+"/catalog?object=25544"});
  await until("document.querySelector('#name')?.textContent==='ISS (ZARYA)'");
  assert.ok(await evaluate("document.querySelector('#sync').disabled && document.querySelector('#load-orbit').disabled"));
  await evaluate("document.querySelector('#source-epoch').click()");
  await until("document.querySelector('#metadata').textContent.includes('propagated')");
  await evaluate("document.querySelector('#shareSelection').click()");
  await until("document.querySelector('#shareUrl').value.includes('object=25544')");
  const satelliteLink=await evaluate("document.querySelector('#shareUrl').value");
  await command("Page.navigate",{url:satelliteLink});
  await until("document.querySelector('#name')?.textContent==='ISS (ZARYA)' && document.querySelector('#metadata').textContent.includes('propagated')");
  assert.equal(await evaluate("document.querySelector('#usageConsent').checked"),false);
  await evaluate("document.querySelector('#pilotHelp details').open=true;document.querySelector('#usageConsent').click()");
  await screenshot("catalog-iss");
  await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(200);
  assert.ok(await evaluate("document.documentElement.scrollWidth<=innerWidth"),"Catalog overflows mobile width");
  await screenshot("catalog-mobile");
  console.log("PASS: cached ISS UTC link round-trip, opt-in initially off, mobile layout.");

  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:origin+"/viewer?lunar=3691&at=2026-09-01T12%3A00%3A00Z"});
  await until("document.querySelector('#details')?.textContent.includes('Mare Tranquillitatis')");
  await evaluate("document.querySelector('#shareSelection').click()");
  await until("document.querySelector('#shareUrl').value.includes('lunar=3691')");
  console.log("PASS: official Mare Tranquillitatis lunar deep link and share ID.");

  await command("Page.navigate",{url:origin+"/about#report-bug"});
  await until("document.querySelector('#previewReport')?.disabled===false");
  const requestStart=requests.length;
  await evaluate("document.querySelector('#previewReport').click()");
  assert.ok(await evaluate("document.querySelector('#reportStatus').textContent.includes('Please complete')"));
  await evaluate("document.querySelector('#reportSummary').value='Test draft';document.querySelector('#reportSteps').value='Select Earth';document.querySelector('#reportActual').value='<img src=x onerror=alert(1)>';document.querySelector('#previewReport').click()");
  const preview=await evaluate("JSON.parse(document.querySelector('#reportPreview').value)");
  assert.equal(preview.actual,"<img src=x onerror=alert(1)>");
  assert.equal(await evaluate("document.querySelectorAll('img').length"),0);
  const downloadRoot=fileURLToPath(new URL("../frontend/node_modules/.cache/pilot-verification/",import.meta.url));
  await mkdir(downloadRoot,{recursive:true});
  const downloadPath=await mkdtemp(downloadRoot+"report-");
  await command("Browser.setDownloadBehavior",{behavior:"allow",downloadPath});
  await evaluate("document.querySelector('#downloadReport').click()");
  let report;
  for(let i=0;i<50;i++) {
    try {report=JSON.parse(await readFile(downloadPath+"/ssv-bug-report.json","utf8"));break;}
    catch {await pause(100);}
  }
  assert.equal(report?.summary,"Test draft");
  assert.equal(report?.actual,preview.actual);
  assert.ok(await evaluate("document.querySelector('#reportStatus').textContent.includes('Nothing was sent')"));
  assert.ok(requests.slice(requestStart).every(request=>request.url.startsWith("blob:")), "Report action made a network request");
  await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(200);
  assert.ok(await evaluate("document.documentElement.scrollWidth<=innerWidth"), "About page overflows mobile width");
  await screenshot("about-report-mobile");
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await evaluate("scrollTo(0,0)");
  await screenshot("about-credits");
  console.log("PASS: About/Credits, required fields, text-safe JSON preview/download, no report network submission, mobile width.");
  assert.deepEqual(errors,[]);
  assert.deepEqual(violations,[]);
  console.log("PASS: no uncaught JavaScript errors or CSP violations.");
} finally {
  await new Promise(resolve=>{socket.onclose=resolve;socket.close();});
  await fetch(debug+"/json/close/"+tab.id).catch(()=>{});
}
