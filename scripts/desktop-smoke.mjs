// Real WebView2 rehearsal with either desktop host harness; never a personal profile.
import assert from "node:assert/strict";
import {mkdir, readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const folder = path.resolve(process.argv[2] || "");
assert.ok(folder.startsWith(path.join(root, "pilot-data", "desktop-rehearsals") + path.sep));
const family = process.argv.includes("--family");
const testSatellites = process.argv.includes("--satellites");
const reference = process.argv.includes("--reference") || family;
const reopen = process.argv.includes("--reopen"), moon = process.argv.includes("--moon") || reference;
const importIndex = process.argv.indexOf("--import-json");
const importFile = importIndex < 0 ? null : path.resolve(process.argv[importIndex + 1] || "");
if (importFile) assert.ok(importFile.startsWith(path.join(root, "pilot-data", "desktop-rehearsals") + path.sep));
const origin = "http://127.0.0.1:8766";
const tabs = await (await fetch("http://127.0.0.1:9335/json/list")).json();
const target = tabs.find(tab => tab.url.startsWith(origin + "/"));
assert.ok(target, "Native desktop test window is not open");
const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {socket.onopen = resolve; socket.onerror = reject;});
let sequence = 0;
let pageLoads = 0;
const pending = new Map(), errors = [], requests = [], cancelled = new Set();
const blockedProbe = "http://127.0.0.1:9/desktop-blocked-test";
let probeRequestId;
socket.onmessage = ({data}) => {
  const message = JSON.parse(data);
  if (message.method === "Page.loadEventFired") pageLoads += 1;
  if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails.text);
  if (message.method === "Network.requestWillBeSent") {
    requests.push(message.params.request.url);
    if (message.params.request.url === blockedProbe) probeRequestId = message.params.requestId;
  }
  if (message.method === "Network.loadingFailed" && message.params.canceled) cancelled.add(message.params.requestId);
  const entry = pending.get(message.id);
  if (entry) {
    pending.delete(message.id); clearTimeout(entry.timer);
    message.error ? entry.reject(Error(JSON.stringify(message.error))) : entry.resolve(message.result);
  }
};
socket.onclose = () => {
  for (const {timer, reject} of pending.values()) {
    clearTimeout(timer); reject(Error("Isolated test browser connection closed"));
  }
  pending.clear();
};
function command(method, params = {}) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {pending.delete(id); reject(Error(method + " timed out"));}, 20000);
    pending.set(id, {resolve, reject, timer}); socket.send(JSON.stringify({id, method, params}));
  });
}
async function evaluate(expression) {
  const result = await command("Runtime.evaluate", {expression, awaitPromise:true, returnByValue:true});
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(expression) {
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    if (await evaluate("Boolean(" + expression + ")")) return;
    await pause(100);
  }
  throw Error("Timed out: " + expression);
}
async function click(selector) {await evaluate("document.querySelector(" + JSON.stringify(selector) + ").click()");}
async function fill(selector, value) {
  await evaluate("(()=>{const e=document.querySelector(" + JSON.stringify(selector) +
    ");e.value=" + JSON.stringify(value) + ";e.dispatchEvent(new Event('input',{bubbles:true}));})()");
}
async function screenshot(name) {
  const result = await command("Page.captureScreenshot", {format:"png"});
  await writeFile(path.join(folder, name + ".png"), Buffer.from(result.data, "base64"));
}
const recordsExpression = "(async()=>{const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');const s=await openWorkspaceStore();try{return await s.list();}finally{s.close();}})()";
const summary = {
  phase:reopen ? "reopen" : "first", importedMoon:moon && !reference, bundledMoonReference:reference, checks:[],
  environmentScope:"host_rehearsal_not_clean_guest", cleanMachineCertified:false,
  nativeFileDialogs:"not_tested",
};
try {
  await command("Runtime.enable"); await command("Page.enable"); await command("Network.enable");
  // WebView2 may throttle a covered/minimized test window. This affects only the
  // CDP test session, not normal app behavior or the user's other windows.
  await command("Emulation.setFocusEmulationEnabled", {enabled:true});
  summary.focusEmulated = true;
  const previousLoads = pageLoads;
  await command("Page.reload");
  const loadDeadline = Date.now() + 15000;
  while (pageLoads <= previousLoads && Date.now() < loadDeadline) await pause(100);
  assert.ok(pageLoads > previousLoads, "Reload must commit before reading its UI");
  await until("document.querySelector('#pilotNotice')?.textContent");
  await until("document.querySelector('#simulationStatus')?.textContent.includes('nasa-jpl-approximate-offline')");
  assert.equal((await fetch(origin + "/health")).status, 401, "Server must not accept another browser without launch authentication");
  assert.equal(await evaluate("fetch('/health').then(r=>r.status)"), 200);
  assert.equal(await evaluate("fetch('/ready').then(r=>r.status)"), 200);
  assert.equal(await evaluate("fetch('/api/sync',{method:'POST'}).then(r=>r.status)"), 403);
  assert.ok(await evaluate(family
    ? "document.querySelector('#pilotNotice').textContent.includes('Desktop family test')"
    : "document.querySelector('#pilotNotice').textContent.includes('Desktop offline prototype')"));
  const count = await evaluate("fetch('/api/objects').then(r=>r.json()).then(x=>x.objects.length)");
  assert.ok(moon ? count > 9 : count === 9);
  if (reference) {
    assert.equal(count, family ? 28 : 10, "A fresh reference profile needs no imported catalog");
    const lunar = await evaluate("fetch('/api/objects/moon').then(r=>r.json())");
    assert.equal(lunar.state_vector.kernel_target.target_naif_id, 301);
    assert.equal(lunar.reference_parent.state_vector.kernel_target.target_naif_id, 399);
    assert.equal(lunar.state_vector.epoch_utc, lunar.reference_parent.state_vector.epoch_utc);
    assert.match(lunar.data_quality.label, /not current/);
    const status = await evaluate("fetch('/api/sync/status').then(r=>r.json())");
    assert.equal(status.last_successful_sync_at_utc, null);
    assert.equal(await evaluate("fetch('/api/app-config').then(r=>r.json()).then(x=>x.desktop_reference.status)"), "available");
    assert.equal(await evaluate("Array.from(document.querySelector('#transitOrigin').options).some(o=>o.value==='moon')"), false);
    summary.checks.push("bundled physical-center reference; no imported data or fabricated successful sync");
  }
  if (family) {
    assert.equal(await evaluate("document.querySelector('#showSatellites').disabled"), false);
    assert.ok(await evaluate("document.querySelector('#showSatellites').closest('label').textContent.includes('CSV/OMM')"));
    const asteroid = await evaluate("fetch('/api/objects/vesta').then(r=>r.json())");
    assert.equal(asteroid.reference_only, true);
    assert.match(asteroid.data_quality.label, /not current/);
    assert.match(asteroid.state_vector.epoch_utc, /^2026-08-03/);
    await fill("#objectSearch", "Vesta");
    await until("document.querySelector('#universalSearchResults').textContent.includes('Vesta')");
    await click("#universal-search-result-0");
    await until("document.querySelector('#details').textContent.includes('Vesta')");
    assert.ok(await evaluate("document.querySelector('#details').textContent.includes('not the current position')"));
    await screenshot("asteroid-" + summary.phase);
    summary.checks.push("18 named public asteroid references; searchable/centerable with honest fixed epochs");
  }
  summary.checks.push("authenticated local service; read-only; useful offline scene");

  await click("#toggleSimulation");
  assert.equal(await evaluate("document.querySelector('#toggleSimulation').textContent"), "Resume");
  const paused = await evaluate("document.querySelector('#simulationTime').dateTime");
  await pause(650);
  assert.equal(await evaluate("document.querySelector('#simulationTime').dateTime"), paused);
  await click("#toggleSimulation"); await pause(650);
  assert.notEqual(await evaluate("document.querySelector('#simulationTime').dateTime"), paused);
  await click("#toggleSimulation");
  summary.checks.push("clock pause/resume");
  await fill("#objectSearch", "Earth");
  await until("document.querySelector('#universalSearchResults').textContent.includes('Earth')");
  await click("#universal-search-result-0");
  await until("document.querySelector('#details').textContent.includes('Earth')");
  await screenshot("earth-" + summary.phase);
  summary.checks.push("Earth search and centering");

  if (reopen) {
    const records = await evaluate(recordsExpression);
    const backup = JSON.parse(await readFile(path.join(folder, "synthetic-saved-places.json"), "utf8"));
    assert.deepEqual(records.sort((a,b)=>a.id.localeCompare(b.id)), backup.records.sort((a,b)=>a.id.localeCompare(b.id)));
    assert.ok(records.some(record => record.name === "Desktop rehearsal Earth bookmark"));
    const pin = records.find(record => record.name === "Desktop rehearsal lunar pin");
    assert.equal(pin.latitude_deg, 8.5); assert.equal(pin.longitude_deg_east, 31.4);
    summary.checks.push("bookmark and exact lunar coordinates survive complete process restart");
  } else if (importFile) {
    const backup = JSON.parse(await readFile(importFile, "utf8"));
    await command("DOM.enable");
    const {root: document} = await command("DOM.getDocument");
    const {nodeId} = await command("DOM.querySelector", {nodeId:document.nodeId,selector:"#workspaceImportFile"});
    await command("DOM.setFileInputFiles", {nodeId,files:[importFile]});
    await until("document.querySelector('#workspaceStatus').textContent.includes('Imported')");
    const records = await evaluate(recordsExpression);
    assert.deepEqual(records.sort((a,b)=>a.id.localeCompare(b.id)), backup.records.sort((a,b)=>a.id.localeCompare(b.id)));
    await writeFile(path.join(folder, "synthetic-saved-places.json"), JSON.stringify(backup, null, 2));
    summary.checks.push("saved-place JSON migrates exactly through the viewer file-input handler");
  } else {
    const persisted = await evaluate("(async()=>{const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');" +
      "const {newRecord}=await import('/assets/js/workspace-model.mjs');const s=await openWorkspaceStore();" +
      "try{await s.save(newRecord('bookmark',{name:'Desktop rehearsal Earth bookmark',target:{kind:'body',body_id:'earth'},at_utc:null}));" +
      "await s.save(newRecord('surface_annotation',{name:'Desktop rehearsal lunar pin',body_id:'moon',latitude_deg:8.5,longitude_deg_east:31.4,coordinate_system:'planetocentric-east-positive',surface_model:'sphere'}));" +
      "const backup=await s.exportJson();const result=await s.importJson(backup);return {result,backup:JSON.parse(backup)};}finally{s.close();}})()");
    assert.equal(persisted.backup.records.length, 2);
    assert.equal(persisted.result.conflicts, 0);
    await writeFile(path.join(folder, "synthetic-saved-places.json"), JSON.stringify(persisted.backup, null, 2));
    summary.checks.push("real IndexedDB writes and JSON export/import round trip");
  }
  // Exercise the packaged viewer's real file-input handler, not the native OS picker.
  const originalRecords = (await evaluate(recordsExpression)).sort((a,b)=>a.id.localeCompare(b.id));
  const backup = {format:"ssv-personal-workspace",schema_version:1,exported_at_utc:new Date().toISOString(),records:originalRecords};
  const conflicting = structuredClone(backup);
  conflicting.records[0].name = "Conflicting import must not replace local data";
  await command("DOM.enable");
  const {root: importDocument} = await command("DOM.getDocument");
  const {nodeId: importNode} = await command("DOM.querySelector", {nodeId:importDocument.nodeId,selector:"#workspaceImportFile"});
  for (const [name, content, expected] of [
    ["malformed", '{"format":', "The file is not valid JSON."],
    ["unsupported", JSON.stringify({...backup,schema_version:999}), "Unsupported backup format/version"],
    ["conflicting", JSON.stringify(conflicting), "conflicts 1 (kept existing versions)"],
  ]) {
    const file = path.join(folder, "synthetic-" + name + "-backup.json");
    await writeFile(file, content);
    await command("DOM.setFileInputFiles", {nodeId:importNode,files:[file]});
    await until("document.querySelector('#workspaceStatus').textContent.includes(" + JSON.stringify(expected) + ") && !document.querySelector('#workspaceImportFile').disabled");
    const after = (await evaluate(recordsExpression)).sort((a,b)=>a.id.localeCompare(b.id));
    assert.deepEqual(after, originalRecords, name + " import changed saved records");
  }
  await evaluate("document.querySelector('#workspaceImportFile').dispatchEvent(new Event('change',{bubbles:true}))");
  await until("!document.querySelector('#workspaceImportFile').disabled");
  assert.deepEqual((await evaluate(recordsExpression)).sort((a,b)=>a.id.localeCompare(b.id)), originalRecords);
  summary.checks.push("malformed, unsupported, conflicting and empty file-input imports preserve exact private records");
  if (moon) {
    await fill("#objectSearch", "Mare Tranquillitatis");
    await until("document.querySelector('#universalSearchResults').textContent.includes('Mare Tranquillitatis')");
    await click("#universal-search-result-0");
    await until("document.querySelector('#details').textContent.includes('Mare Tranquillitatis')");
    if (reference) {
      assert.equal(await evaluate("document.querySelector('#details').textContent.includes('Lunar phase')"), false);
      assert.ok(await evaluate("document.querySelector('#details').textContent.includes('not current')"));
      assert.ok(await evaluate("document.querySelector('#details').textContent.includes('Not available yet')"));
      summary.checks.push("reference not mislabeled as current phase, transit endpoint or cached synchronization");
    }
    summary.visibilityBeforeMoonDrag = await evaluate("document.visibilityState");
    assert.equal(summary.visibilityBeforeMoonDrag, "visible", "Moon frame measurement requires a visible test page");
    const rect = await evaluate("(()=>{const r=document.querySelector('#map').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()");
    await evaluate("window.__desktopFrames=[];window.__desktopFrameStart=performance.now();window.__desktopFrameStop=false;" +
      "requestAnimationFrame(function tick(t){if(window.__desktopFrameStop)return;window.__desktopFrames.push(t-window.__desktopFrameStart);window.__desktopFrameStart=t;requestAnimationFrame(tick);})");
    await command("Input.dispatchMouseEvent", {type:"mousePressed",...rect,button:"right",buttons:2,clickCount:1});
    const dragDeadline = Date.now() + 10000;
    for (let index = 1; index <= 25; index++) {
      assert.ok(Date.now() < dragDeadline, "Moon test drag exceeded its wall-clock budget");
      await command("Input.dispatchMouseEvent", {type:"mouseMoved",x:rect.x+index*4,y:rect.y+index,button:"right",buttons:2});
      await pause(20);
    }
    await command("Input.dispatchMouseEvent", {type:"mouseReleased",x:rect.x+100,y:rect.y+25,button:"right",buttons:0,clickCount:1});
    await evaluate("window.__desktopFrameStop=true");
    summary.frameIntervalsMs = await evaluate("(()=>{const a=window.__desktopFrames.slice(1).sort((a,b)=>a-b);return {samples:a.length,median:a[Math.floor(a.length/2)],p95:a[Math.floor(a.length*.95)]};})()");
    assert.ok(summary.frameIntervalsMs.samples > 5);
    await screenshot("moon-" + summary.phase);
    summary.checks.push("official lunar search and right-drag native WebView2 rendering");
  }
  if (testSatellites) {
    assert.ok(family, "Satellite rehearsal requires the family build flag");
    await click("#showSatellites");
    await until("document.querySelector('#satelliteLayerStatus').textContent.includes('144 satellites loaded')");
    await fill("#objectSearch", "ISS");
    await until("document.querySelector('#universalSearchResults').textContent.includes('ISS')");
    await click("#universal-search-result-0");
    await until("document.querySelector('#details').textContent.includes('OMM source epoch')");
    assert.ok(await evaluate("document.querySelector('#details').textContent.includes('OMM/SGP4')"));
    assert.equal(await evaluate("document.querySelector('#details').textContent.includes('TLE line 1')"), false);
    await screenshot("satellite-" + summary.phase);
    summary.checks.push("CelesTrak CSV/OMM layer; ISS search/centering; source epoch and SGP4 provenance");
  }
  const before = await evaluate("location.href");
  await evaluate("location.href='http://127.0.0.1:9/desktop-blocked-test'");
  await pause(300);
  assert.equal(await evaluate("location.href"), before, "Foreign navigation must be cancelled");
  await command("Page.navigate", {url:origin + "/about"});
  await until("document.body.textContent.includes('Credits')");
  summary.checks.push("internal About navigation; foreign navigation rejected");
  assert.equal(errors.length, 0, errors.join("\n"));
  if (probeRequestId) assert.ok(cancelled.has(probeRequestId), "Probe navigation was not cancelled");
  const external = requests.filter(url => /^https?:/.test(url) && !url.startsWith(origin + "/") && url !== blockedProbe);
  assert.deepEqual(external, []);
  summary.checks.push("no uncaught page exceptions or external page/data requests during test");
  summary.status = "passed";
  await mkdir(folder, {recursive:true});
  await writeFile(path.join(folder, summary.phase + "-result.json"), JSON.stringify(summary, null, 2));
  console.log(JSON.stringify(summary, null, 2));
} catch (error) {
  summary.status = "failed";
  summary.error = error.message;
  await writeFile(path.join(folder, summary.phase + "-failure.json"), JSON.stringify(summary, null, 2));
  await screenshot("failure").catch(() => {});
  console.error("Desktop smoke failure:", error.message);
  throw error;
} finally {
  socket.close();
  for (const {timer} of pending.values()) clearTimeout(timer);
  await writeFile(path.join(folder, "close-request"), "close this isolated test window");
}
