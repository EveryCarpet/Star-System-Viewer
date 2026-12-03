import "./load-test-languages.mjs";
// Connect only to an isolated local browser launched for this test (see docs).
import assert from "node:assert/strict";
import { writeFile, mkdir } from "node:fs/promises";

const debuggingUrl = "http://127.0.0.1:9225";
const viewerUrl = "http://127.0.0.1:5173";
const tab = await (await fetch(`${debuggingUrl}/json/new?${viewerUrl}`, { method: "PUT" })).json();
const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
let sequence = 0;
const pending = new Map();
const pageErrors = [];
const apiRequests = [];
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (message.method === "Network.requestWillBeSent" && message.params.request.url.includes("/api/")) {
    apiRequests.push(message.params.request.url);
  }
  if (message.method === "Runtime.exceptionThrown") pageErrors.push(message.params.exceptionDetails);
  const request = pending.get(message.id);
  if (request) {
    clearTimeout(request.timeout);
    pending.delete(message.id);
    if (message.error) request.reject(new Error(JSON.stringify(message.error)));
    else request.resolve(message.result);
  }
};
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`Timed out: ${method}`)); }, 15000);
    pending.set(id, { resolve, reject, timeout });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const response = await command("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (response.exceptionDetails) throw new Error(JSON.stringify(response.exceptionDetails));
  return response.result.value;
}
const pause = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
async function until(expression, label, timeoutMs = 30000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (await evaluate(`Boolean(${expression})`)) return;
    await pause(150);
  }
  throw new Error(`Timed out waiting for ${label}: ${await evaluate("document.body.innerText.slice(0,3000)")}`);
}
async function typeSearch(value) {
  await evaluate(`(() => { const input=document.querySelector('[role=combobox]'); input.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,${JSON.stringify(value)});
    input.dispatchEvent(new Event('input',{bubbles:true})); })()`);
}
async function key(name) {
  await command("Input.dispatchKeyEvent", { type: "keyDown", key: name, code: name, windowsVirtualKeyCode: name === "Enter" ? 13 : name === "Escape" ? 27 : 40 });
  await command("Input.dispatchKeyEvent", { type: "keyUp", key: name, code: name });
}
async function screenshot(name) {
  const directory = new URL("../frontend/node_modules/.cache/search-verification/", import.meta.url);
  await mkdir(directory, { recursive: true });
  const result = await command("Page.captureScreenshot", { format: "png" });
  await writeFile(new URL(`${name}.png`, directory), Buffer.from(result.data, "base64"));
}


import {LANGUAGES,t} from "../public/assets/js/i18n.mjs";

async function locale(value) {
  await until("document.querySelector('#interfaceLanguage')", "language selector ready");
  await evaluate(`(() => {const select=document.querySelector('#interfaceLanguage');
    select.value=${JSON.stringify(value)};
    select.dispatchEvent(new Event('change',{bubbles:true}));})()`);
  await until("document.documentElement.lang === "+JSON.stringify(value),"language switch");
  await pause(150);
}
async function reload() {
  // Page.reload acknowledges navigation before replacing the old document.
  await evaluate("window.__beforeReload=true");
  await command("Page.reload", {ignoreCache:true});
  await until("!window.__beforeReload && document.querySelector('#interfaceLanguage')", "new document");
}
async function clickText(text) {
  await evaluate("[...document.querySelectorAll('button')].find(button=>button.textContent.trim()==="+JSON.stringify(text)+").click()");
}
try {
  await command("Runtime.enable"); await command("Page.enable"); await command("Network.enable");
  await command("Page.addScriptToEvaluateOnNewDocument",{source:`
    window.__geometryUploads=0;
    for (const type of [WebGLRenderingContext,WebGL2RenderingContext]) {
      const original=type.prototype.bufferData;
      type.prototype.bufferData=function(...args){window.__geometryUploads++;return original.apply(this,args);};
    }
  `});
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:viewerUrl});
  await until("document.querySelector('#interfaceLanguage') && document.querySelector('.viewer-canvas')","viewer and language selector");
  await locale("en");
  await until("document.querySelector('.search-status')?.textContent.includes('lunar records loaded')","official lunar records");
  await clickText("Pause");
  await pause(2500);
  await evaluate(`(() => {
    const input=document.querySelector('input[type=datetime-local]');
    input.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'2026-08-15T12:34:56');
    input.dispatchEvent(new Event('input',{bubbles:true}));
    window.__originalCanvas=document.querySelector('canvas');
  })()`);
  const utc=await evaluate("document.querySelector('.simulation-time').textContent");
  const uploads=await evaluate("window.__geometryUploads");
  const requestsBeforeSwitch = apiRequests.length;
  for (const language of LANGUAGES) {
    await locale(language.id);
    assert.equal(await evaluate("document.documentElement.dir"),language.direction);
    assert.equal(await evaluate("document.querySelector('.simulation-time').textContent"),utc);
    assert.equal(await evaluate("document.querySelector('input[type=datetime-local]').value"),"2026-08-15T12:34:56");
    assert.equal(await evaluate("document.querySelector('canvas')===window.__originalCanvas"),true);
    assert.ok(await evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent.trim()==="+JSON.stringify(t("Resume",{},language.id))+")"));
  }
  assert.equal(await evaluate("window.__geometryUploads"),uploads,"Language switching must not recreate GPU geometry");
  assert.equal(apiRequests.length, requestsBeforeSwitch, "Language switching must not refetch astronomy data");
  console.log("PASS: six React locales, translated controls, UTC draft, paused epoch and canvas/GPU geometry preserved.");
  await locale("fr");
  await typeSearch("地球");
  await until("document.querySelector('[role=option] strong')?.textContent==='Terre'","Chinese alias in French UI");
  await key("Enter");
  await until("document.querySelector('.focus-status')?.textContent.includes('Earth')","Earth focus");
  await typeSearch("Mare Tranquillitatis");
  await until("document.querySelector('[role=option] strong')?.textContent==='Mare Tranquillitatis'","official lunar name");
  await key("Enter");
  await until("document.querySelector('.search-details')?.textContent.includes('Mare Tranquillitatis')","lunar details");
  await pause(1200);
  const moonUploads=await evaluate("window.__geometryUploads");
  await locale("ar");
  assert.equal(await evaluate("window.__geometryUploads"),moonUploads,"Lunar geometry preserved");
  assert.ok(await evaluate("document.querySelector('.search-details').textContent.includes('Mare Tranquillitatis')"));
  assert.ok(await evaluate("document.querySelector('.search-details').textContent.includes('درجات') || document.querySelector('.search-details').textContent.includes('درجة')"));
  const paused=await evaluate("document.querySelector('.simulation-time').textContent");
  await clickText(t("Resume",{},"ar"));
  await pause(700);
  assert.notEqual(await evaluate("document.querySelector('.simulation-time').textContent"),paused);
  await clickText(t("Pause",{},"ar"));
  await typeSearch("ISS");
  await until("[...document.querySelectorAll('[role=option] strong')].some(e=>e.textContent.includes('ISS'))","ISS search",45000);
  await key("Enter");
  await until("document.querySelector('.search-details')?.textContent.includes('TEME')","satellite details");
  assert.ok(await evaluate("document.querySelector('.search-details').textContent.includes('ISS')"));
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.focus-status')).direction"), "ltr", "Scientific timestamp order is preserved in Arabic");
  assert.ok(await evaluate("/\\u2068\\d{4}-\\d{2}-\\d{2}T[^\\u2069]+\\u2069/.test(document.querySelector('.focus-status').textContent)"), "Complete ISO epoch is isolated from Arabic text");
  assert.ok(await evaluate("document.querySelector('.search-details').textContent.includes("+JSON.stringify(t("Snapshot UTC",{},"ar"))+")"));
  console.log("PASS: cross-language Earth search, official Mare name, unchanged lunar GPU geometry, Arabic pause/resume, ISS source details.");
  await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
  await pause(400);
  assert.ok(await evaluate("document.documentElement.scrollWidth<=innerWidth"),"No narrow-screen Arabic horizontal overflow");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.viewer-canvas')).direction"),"ltr");
  await screenshot("react-arabic-mobile");
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await reload();
  await until("document.documentElement.lang==='ar' && document.querySelector('.viewer-canvas')","persisted Arabic preference");
  await locale("es");
  await command("Network.setBlockedURLs",{urls:["*moon_iau_features.geojson*","*/api/satellites?*"]});
  await reload();
  await until("document.querySelector('.search-status')?.textContent.includes('Nombres lunares no disponibles')","localized asset error");
  await typeSearch("Ear");
  await until("document.querySelector('[role=option] strong')?.textContent==='Tierra'","body search with missing assets");
  await until("document.querySelector('.search-status')?.textContent.includes("+JSON.stringify(t("Satellite service unavailable; body and lunar search still work.",{},"es"))+")","localized satellite failure");
  await command("Network.setBlockedURLs",{urls:[]});
  await clickText(t("Retry search data",{},"es"));
  await locale("en");
  await until("document.querySelector('.search-status')?.textContent.includes('lunar records loaded')","lunar retry");
  await until("/\\d+ satellites loaded\\./.test(document.querySelector('.search-status')?.textContent)","satellite retry",45000);
  assert.deepEqual(pageErrors,[],"No browser JS exceptions");
  console.log("PASS: narrow Arabic layout, language persistence, Spanish missing-source errors and English recovery; no JS exceptions.");
} finally {
  await command("Network.setBlockedURLs",{urls:[]}).catch(()=>{});
  await locale("en").catch(()=>{});
  await new Promise(resolve=>{if(socket.readyState===WebSocket.CLOSED)resolve();else{socket.addEventListener("close",resolve,{once:true});socket.close();}});
  await fetch(debuggingUrl+"/json/close/"+tab.id);
}
