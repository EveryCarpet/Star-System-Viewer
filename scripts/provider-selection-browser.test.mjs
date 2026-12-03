// Isolated Edge CDP integration; DOM-handler tests, not hardware pointer/performance QA.
// Supply three running local servers: approximate, shadow, and physical-center DE440s.
// Optional fourth origin: DE440s requested with mixed supported/unsupported physical targets.
import assert from "node:assert/strict";
import {mkdir, writeFile} from "node:fs/promises";

const origins = (process.env.SSV_PROVIDER_TEST_ORIGINS || "http://127.0.0.1:8012,http://127.0.0.1:8013,http://127.0.0.1:8014").split(",");
const debug = process.env.SSV_CDP_ORIGIN || "http://127.0.0.1:9225";
const tab = await (await fetch(debug + "/json/new?about:blank", {method: "PUT"})).json();
const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {socket.onopen = resolve; socket.onerror = reject;});
let sequence = 0;
const pending = new Map(), errors = [], evidence = [];
socket.onmessage = ({data}) => {
  const message = JSON.parse(data);
  if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
  const entry = pending.get(message.id);
  if (entry) {clearTimeout(entry.timer); pending.delete(message.id); message.error ? entry.reject(message.error) : entry.resolve(message.result);}
};
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => {pending.delete(id); reject(new Error(method + " timed out"));}, 30000);
    pending.set(id, {resolve, reject, timer}); socket.send(JSON.stringify({id, method, params}));
  });
}
async function evaluate(expression) {
  const result = await command("Runtime.evaluate", {expression, returnByValue: true, awaitPromise: true});
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(expression) {
  for (let i = 0; i < 200; i++) {
    if (await evaluate("Boolean(" + expression + ")")) return;
    await delay(100);
  }
  throw new Error("Timed out: " + expression);
}
async function fetchState(origin, epoch) {
  const response = await fetch(origin + "/api/simulation/state?at_utc=" + encodeURIComponent(epoch));
  return {status: response.status, data: await response.json()};
}
const badge = "document.querySelector('#ephemerisProviderBadge').textContent";
const time = "document.querySelector('#simulationTime').dateTime";
const folder = new URL("../pilot-data/provider-selection/browser/", import.meta.url);
try {
  await mkdir(folder, {recursive: true});
  await command("Runtime.enable"); await command("Page.enable"); await command("Network.enable");
  await command("Network.setBlockedURLs", {urls: ["https://*"]}); // Runtime assets/data are local.
  await command("Emulation.setDeviceMetricsOverride", {width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false});
  const currentUtc = new Date().toISOString();
  for (const epoch of [currentUtc, "1900-01-01T00:00:00Z", "2025-01-01T00:00:00Z", "1849-12-25T23:59:18Z", "1849-12-25T23:59:19Z"]) {
    const baseline = await fetchState(origins[0], epoch);
    const shadow = await fetchState(origins[1], epoch);
    assert.equal(baseline.status, 200); assert.equal(shadow.status, 200);
    assert.deepEqual(shadow.data.objects, baseline.data.objects);
    assert.equal(shadow.data.provider_id, baseline.data.provider_id);
    assert.equal(shadow.data.fallback_used, false);
    evidence.push({scenario: "default/shadow exact API objects", epoch, objects: baseline.data.objects.length});
  }
  let originalHtml;
  for (let index = 0; index < origins.length; index++) {
    const origin = origins[index], mode = ["approximate", "shadow", "de440s", "unsupported-fallback"][index];
    if (index === 3) {
      const response = await fetchState(origin, "2025-01-01T00:00:00Z");
      assert.equal(response.data.selection.fallback_code, "unsupported_physical_target");
      assert.deepEqual(response.data.objects, (await fetchState(origins[0], "2025-01-01T00:00:00Z")).data.objects);
    }
    assert.equal((await fetch(origin + "/health")).status, 200);
    const html = await (await fetch(origin + "/viewer")).text();
    if (originalHtml === undefined) originalHtml = html;
    else assert.equal(html, originalHtml, "Provider configuration changed viewer HTML");
    await command("Page.navigate", {url: origin + "/viewer?object=earth&at=1900-01-01T00%3A00%3A00Z"});
    await until("document.querySelector('#toggleSimulation')?.textContent==='Resume' && document.querySelector('#details')?.textContent.includes('Earth')");
    await until(badge + ".includes('offline')");
    assert.equal((await evaluate(badge)).includes("DE440"), index === 2);
    const historical = await evaluate(time);
    await delay(1100); assert.equal(await evaluate(time), historical);
    await evaluate("document.querySelector('#toggleSimulation').click()");
    await delay(1500); assert.notEqual(await evaluate(time), historical);
    await evaluate("(()=>{const e=document.querySelector('#simulationRate');e.value='86400';e.dispatchEvent(new Event('change',{bubbles:true}));})()");
    const fastStart = Date.parse(await evaluate(time));
    await delay(1400);
    assert.ok(Date.parse(await evaluate(time)) - fastStart > 50000000, "Accelerated time did not advance");
    await evaluate("document.querySelector('#toggleSimulation').click()");
    await evaluate("document.querySelector('#returnToNow').click()");
    await until("Math.abs(Date.parse(document.querySelector('#simulationTime').dateTime)-Date.now())<15000");
    for (const body of ["earth", "moon", "mercury", "venus", "jupiter", "neptune"]) {
      await command("Page.navigate", {url: origin + "/viewer?object=" + body + "&at=2025-01-01T00%3A00%3A00Z"});
      await until("document.querySelector('#details')?.textContent.toLowerCase().includes(" + JSON.stringify(body) + ") && document.querySelector('#toggleSimulation')?.textContent==='Resume'");
      await until(badge + ".includes('offline')");
      assert.ok(await evaluate("[...document.querySelectorAll('canvas')].some(e=>e.width>0&&e.height>0)"));
      evidence.push({mode, scenario: "paused selection", body, badge: await evaluate(badge)});
    }
    await command("Page.navigate", {url: origin + "/viewer?lunar=3691&at=2025-01-01T00%3A00%3A00Z"});
    await until("document.querySelector('#details')?.textContent.includes('Mare Tranquillitatis')");
    const shot = await command("Page.captureScreenshot", {format: "png"});
    await writeFile(new URL(mode + "-moon.png", folder), Buffer.from(shot.data, "base64"));
    evidence.push({mode, scenario: "historical pause/resume; accelerated; now; lunar navigation", passed: true});
  }
  assert.deepEqual(errors, [], "Unhandled viewer JavaScript exceptions");
  await writeFile(new URL("results.json", folder), JSON.stringify({checkedAtUtc: new Date().toISOString(), evidence}, null, 2));
  console.log(JSON.stringify({passed: evidence.length, unhandledExceptions: errors.length, modes: origins.length}));
} finally {
  socket.close();
  await fetch(debug + "/json/close/" + tab.id).catch(() => {});
}
