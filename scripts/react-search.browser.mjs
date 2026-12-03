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
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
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

try {
  await command("Runtime.enable");
  await command("Page.enable");
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await command("Page.navigate", { url: viewerUrl });
  await until("document.querySelector('.viewer-canvas') && document.querySelectorAll('.object-list-item').length > 0", "rendered catalog");
  await until("document.querySelector('.search-status')?.textContent.includes('lunar records loaded')", "official lunar records");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Pause')?.click()");
  await screenshot("initial");

  await typeSearch("Ear");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Earth'", "Earth prefix result");
  await key("Enter");
  await until("document.querySelector('.focus-status')?.textContent.includes('Earth | selected and focused')", "Earth focus");
  await pause(800);
  await screenshot("earth");
  const paused = await evaluate("document.querySelector('.simulation-time').textContent");
  await pause(500);
  assert.equal(await evaluate("document.querySelector('.simulation-time').textContent"), paused);

  await typeSearch("Mare Tranquillitatis");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Mare Tranquillitatis'", "Mare result");
  await key("Enter");
  await until("document.querySelector('.focus-status')?.textContent.includes('Mare Tranquillitatis')", "lunar focus");
  await pause(1000);
  await screenshot("mare");
  assert.ok(await evaluate("document.querySelector('.search-details')?.textContent.includes('Adopted by IAU')"));
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Moon labels'))?.click()");
  await pause(300);
  assert.ok(await evaluate("document.querySelector('.focus-status')?.textContent.includes('Mare Tranquillitatis')"));

  await typeSearch("Statio Tranquillitatis");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Statio Tranquillitatis'", "tiny feature outside label filter");
  await key("Enter");
  await pause(800);
  await screenshot("statio");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Reset view').click()");
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Moon labels')).click()");
  await pause(200);
  assert.equal(await evaluate("document.querySelector('.focus-status').textContent"), "", "Reset does not reactivate old lunar focus after a layer toggle");

  await typeSearch("Moon");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Moon'", "Moon body result");
  const option = await evaluate("(() => { const r=document.querySelector('[role=option]').getBoundingClientRect(); return {x:r.x+40,y:r.y+r.height/2}; })()");
  await command("Input.dispatchMouseEvent", { type:"mousePressed", ...option, button:"left", clickCount:1 });
  await command("Input.dispatchMouseEvent", { type:"mouseReleased", ...option, button:"left", clickCount:1 });
  await until("document.querySelector('.focus-status')?.textContent.includes('Moon | selected and focused')", "pointer selection of Moon");
  await pause(800);
  await screenshot("moon-body");

  await typeSearch("ISS");
  await until("[...document.querySelectorAll('[role=option] strong')].some(e=>e.textContent.includes('ISS'))", "live ISS result", 40000);
  await key("Enter");
  await until("document.querySelector('.focus-status')?.textContent.includes('Earth-centered TEME')", "satellite inspection");
  await pause(700);
  await screenshot("satellite");
  assert.ok(await evaluate("document.querySelector('.search-details')?.textContent.includes('Snapshot UTC')"));

  await typeSearch("Neptune");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Neptune'", "Neptune result");
  await key("Enter");
  await pause(800);
  await screenshot("neptune");
  await evaluate("[...document.querySelectorAll('.object-list-item')].find(b=>b.textContent.includes('Mercury'))?.click()");
  await pause(300);
  assert.equal(await evaluate("document.querySelector('.focus-status').textContent"), "");
  await screenshot("ordinary-selection");

  await typeSearch("zzzz-no-such-object");
  await until("document.querySelector('.search-empty')", "no-results feedback");
  await key("Escape");
  assert.equal(await evaluate("document.querySelector('[role=combobox]').getAttribute('aria-expanded')"), "false");
  await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: false });
  await pause(500);
  await screenshot("mobile");
  assert.ok(await evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "No horizontal overflow on mobile");
  await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await command("Network.enable");
  await command("Network.setBlockedURLs", { urls: ["*moon_iau_features.geojson*", "*/api/satellites?*"] });
  await command("Page.reload", { ignoreCache: true });
  await until("document.querySelector('.search-status')?.textContent.includes('Lunar names unavailable')", "missing lunar asset feedback");
  await typeSearch("Earth");
  await until("document.querySelector('[role=option] strong')?.textContent === 'Earth'", "body search with missing assets");
  await until("document.querySelector('.search-status')?.textContent.includes('Satellite service unavailable')", "satellite failure feedback");
  await command("Network.setBlockedURLs", { urls: [] });
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Retry search data').click()");
  await until("document.querySelector('.search-status')?.textContent.includes('lunar records loaded')", "retry recovers lunar data");
  await until("document.querySelector('.search-status')?.textContent.includes('144 satellites loaded')", "retry recovers satellite data");
  assert.deepEqual(pageErrors, [], "No browser JavaScript exceptions");
  console.log("Browser PASS: Earth prefix/Enter, pause, Mare, small Statio feature, lunar toggle, live ISS, Neptune, ordinary selection, no results/Escape, mobile layout, missing-assets/service failure and retry; no JS exceptions.");
} finally {
  await new Promise(resolve => {
    if (socket.readyState === WebSocket.CLOSED) resolve();
    else { socket.addEventListener('close', resolve, { once: true }); socket.close(); }
  });
  await fetch(`${debuggingUrl}/json/close/${tab.id}`);
}
