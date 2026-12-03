import "./load-test-languages.mjs";
// Requires owner :8001, read-only pilot :8002 and an isolated Edge CDP profile on :9225.
// Override origins with SSV_OWNER_ORIGIN / SSV_PILOT_ORIGIN. No personal browser storage.
import assert from "node:assert/strict";
import {mkdir, writeFile} from "node:fs/promises";
import {t} from "../public/assets/js/i18n.mjs";

const owner = process.env.SSV_OWNER_ORIGIN || "http://127.0.0.1:8001";
const pilot = process.env.SSV_PILOT_ORIGIN || "http://127.0.0.1:8002";
// Overrides allow an isolated, network-disabled fixture server instead of a live download.
const satelliteName = process.env.SSV_SATELLITE_TEST_NAME || "ISS (ZARYA)";
const satelliteId = process.env.SSV_SATELLITE_TEST_ID || "25544";
assert.equal((await (await fetch(owner + "/api/app-config")).json()).public_mode, false);
assert.equal((await (await fetch(pilot + "/api/app-config")).json()).public_mode, true);
const debug = "http://127.0.0.1:9225";
const tab = await (await fetch(debug + "/json/new?about:blank", {method:"PUT"})).json();
const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {socket.onopen=resolve; socket.onerror=reject;});
let sequence = 0;
const pending = new Map(), errors = [], requests = [];
socket.onmessage = ({data}) => {
  const message = JSON.parse(data);
  if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
  if (message.method === "Network.requestWillBeSent") requests.push(message.params.request.url);
  const entry = pending.get(message.id);
  if (entry) {
    pending.delete(message.id); clearTimeout(entry.timer);
    message.error ? entry.reject(message.error) : entry.resolve(message.result);
  }
};
function command(method, params={}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => {pending.delete(id); reject(new Error(method + " timed out"));}, 20000);
    pending.set(id, {resolve, reject, timer});
    socket.send(JSON.stringify({id, method, params}));
  });
}
async function evaluate(expression) {
  const result = await command("Runtime.evaluate", {expression, returnByValue:true, awaitPromise:true});
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(expression, timeoutMs=20000) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    if (await evaluate("Boolean(" + expression + ")")) return;
    await pause(100);
  }
  throw new Error("Timed out: " + expression);
}
async function open(origin) {
  await evaluate("window.__oldSatelliteTestDocument=true");
  await command("Page.navigate", {url:origin + "/viewer"});
  await until("!window.__oldSatelliteTestDocument && document.querySelector('#ephemerisProviderBadge')?.textContent.includes('offline')");
}
async function click(selector) {
  const point = await evaluate(`(() => {
    const element=document.querySelector(${JSON.stringify(selector)});
    element.scrollIntoView({block:"center"});
    const box=element.getBoundingClientRect();
    return {x:box.x+box.width/2, y:box.y+box.height/2};
  })()`);
  await command("Input.dispatchMouseEvent", {type:"mousePressed", ...point, button:"left", clickCount:1});
  await command("Input.dispatchMouseEvent", {type:"mouseReleased", ...point, button:"left", clickCount:1});
}
async function search(query) {
  await evaluate(`(() => {
    const input=document.querySelector("#objectSearch");
    input.value=${JSON.stringify(query)};
    input.dispatchEvent(new Event("input",{bubbles:true}));
  })()`);
}
try {
  await command("Runtime.enable"); await command("Page.enable"); await command("Network.enable");
  await command("Network.setCacheDisabled", {cacheDisabled:true});
  await command("Emulation.setDeviceMetricsOverride", {width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await open(owner);
  assert.equal(await evaluate("document.querySelector('#showSatellites').disabled"), false);
  assert.equal(await evaluate("document.querySelector('#satelliteModeNotice').hidden"), true);
  assert.equal(await evaluate("getComputedStyle(document.querySelector('#satelliteModeNotice')).display"), "none");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('#satelliteLayerStatus')).display"), "none");
  await click("#showSatellites");
  await until("/[1-9][0-9]* satellites loaded/.test(document.querySelector('#satelliteLayerStatus').textContent)", 180000);
  const loaded = await evaluate("document.querySelector('#satelliteLayerStatus').textContent");
  await search(satelliteName);
  await until("[...document.querySelectorAll('.search-result')].some(e=>e.textContent.includes(" + JSON.stringify(satelliteName) + "))");
  await evaluate("[...document.querySelectorAll('.search-result')].find(e=>e.textContent.includes(" + JSON.stringify(satelliteName) + ")).click()");
  await until("document.querySelector('#details').textContent.includes(" + JSON.stringify(satelliteId) + ")");
  assert.ok(await evaluate("document.querySelector('#details').textContent.includes('TEME')"));
  await until("document.querySelector('#details').textContent.includes('minutes') && !document.querySelector('#details').textContent.includes('load orbit tracks to calculate')", 30000);
  const folder = new URL("../frontend/node_modules/.cache/satellite-controls/", import.meta.url);
  await mkdir(folder, {recursive:true});
  const shot = await command("Page.captureScreenshot", {format:"png"});
  await writeFile(new URL("iss.png",folder), Buffer.from(shot.data,"base64"));
  console.log("PASS: owner pointer checkbox, " + loaded + " " + satelliteName + " search/focus, TEME metadata and sampled orbit.");

  await open(owner);
  await evaluate(`window.__originalFetch=window.fetch;
    window.fetch=(url,...args)=>String(url).startsWith("/api/satellites?")
      ?Promise.resolve(new Response('{"detail":"Test source failure"}',{status:503}))
      :window.__originalFetch(url,...args);`);
  await click("#showSatellites");
  await until("document.querySelector('#satelliteLayerStatus').textContent.includes('Satellite service unavailable')");
  await evaluate("window.fetch=window.__originalFetch; delete window.__originalFetch");
  await click("#showSatellites"); await click("#showSatellites");
  await until("/[1-9][0-9]* satellites loaded/.test(document.querySelector('#satelliteLayerStatus').textContent)");
  console.log("PASS: source failure is visible beside the checkbox; toggle retry recovers.");

  await open(pilot);
  assert.equal(await evaluate("document.querySelector('#showSatellites').disabled"), true);
  assert.equal(await evaluate("document.querySelector('#satelliteModeNotice').hidden"), false);
  assert.notEqual(await evaluate("getComputedStyle(document.querySelector('#satelliteModeNotice')).display"), "none");
  assert.equal(await evaluate("document.querySelector('#satelliteModeNotice a').getAttribute('href')"), "/catalog");
  const notice = "Satellite overlay disabled in public-preview mode. Inspect cached satellites in the public catalog instead.";
  for (const locale of ["ar","zh","fr","ru","es","en"]) {
    await evaluate(`(() => { const e=document.querySelector("#interfaceLanguage");
      e.value=${JSON.stringify(locale)}; e.dispatchEvent(new Event("change",{bubbles:true})); })()`);
    await until("document.querySelector('#satelliteModeNotice span').textContent === " + JSON.stringify(t(notice,{},locale)));
  }
  await search("ISS"); await pause(600);
  assert.equal(requests.some(url=>url.startsWith(pilot + "/api/satellites")), false);
  assert.equal((await fetch(pilot + "/api/satellites")).status,403);
  assert.deepEqual(errors,[]);
  console.log("PASS: public restriction stays enforced, catalog link and six-language notice visible; no uncaught JS exceptions.");
} finally {
  await new Promise(resolve => {
    if (socket.readyState === WebSocket.CLOSED) resolve();
    else {socket.addEventListener("close",resolve,{once:true}); socket.close();}
  });
  await fetch(debug + "/json/close/" + tab.id).catch(()=>{});
}
