// Uses only an isolated local Edge instance with CDP enabled; no personal profile.
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";

const debug = "http://127.0.0.1:9225";
const origin = "http://127.0.0.1:8000";
const tab = await (await fetch(`${debug}/json/new?${origin}/catalog`, {method:"PUT"})).json();
const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
let sequence=0;
const pending=new Map(), errors=[];
socket.onmessage=({data})=>{
  const message=JSON.parse(data);
  if(message.method==="Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
  const entry=pending.get(message.id);
  if(entry) {clearTimeout(entry.timer);pending.delete(message.id);message.error?entry.reject(message.error):entry.resolve(message.result);}
};
function command(method,params={}) {
  return new Promise((resolve,reject)=>{
    const timeout=method==="Page.captureScreenshot" ? 60000 : 30000;
    const id=++sequence,timer=setTimeout(()=>{pending.delete(id);reject(new Error(method+" timed out"));},timeout);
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
  for(let i=0;i<160;i++) {if(await evaluate(`Boolean(${expression})`))return;await pause(100);}
  throw new Error("Timeout: "+expression+"\n"+await evaluate("document.body.innerText.slice(0,3000)"));
}
async function input(id,value) {
  await evaluate(`(()=>{const e=document.getElementById(${JSON.stringify(id)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('input',{bubbles:true}));})()`);
}
async function click(selector) {
  console.log("Browser click:",selector);
  await evaluate(`document.querySelector(${JSON.stringify(selector)}).scrollIntoView({block:'center'})`);
  const rect=await evaluate(`(()=>{const r=document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
  await command("Input.dispatchMouseEvent",{type:"mousePressed",button:"left",clickCount:1,...rect});
  await command("Input.dispatchMouseEvent",{type:"mouseReleased",button:"left",clickCount:1,...rect});
}
async function screenshot(name) {
  const directory=new URL("../frontend/node_modules/.cache/catalog-verification/",import.meta.url);
  await mkdir(directory,{recursive:true});
  const shot=await command("Page.captureScreenshot",{format:"png"});
  await writeFile(new URL(name+".png",directory),Buffer.from(shot.data,"base64"));
}
try {
  await command("Runtime.enable");await command("Page.enable");
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1050,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:origin+"/catalog"});
  await until("document.querySelectorAll('#results button').length===50");
  const cached=await (await fetch(origin+"/api/public-catalog/status")).json();
  assert.ok(cached.catalog_count>1000,"Run one real catalog sync before the live browser test.");
  await click("#sync");await until("!document.querySelector('#sync').disabled");
  assert.equal((await (await fetch(origin+"/api/public-catalog/status")).json()).catalog_download.attempted_at_utc,cached.catalog_download.attempted_at_utc,"UI sync must respect persistent cooldown");
  await input("query","25544");await until("document.querySelector('#results [data-catalog-id=\"25544\"]')");
  await click('#results [data-catalog-id="25544"]');
  await until("document.querySelector('#name').textContent==='ISS (ZARYA)'");
  await until("document.querySelector('#metadata').textContent.includes('propagated')");
  await screenshot("iss-inspection");
  const first=await evaluate("document.querySelector('#metadata').textContent");
  await input("epoch","1970-01-01T00:00:00");await click("#evaluate");
  await until("document.querySelector('#message').textContent.includes('seven days')");
  assert.ok(await evaluate("document.querySelector('#view-description').textContent.includes('No marker')"));
  await click("#source-epoch");await until("document.querySelector('#metadata').textContent.includes('propagated')");
  assert.notEqual(await evaluate("document.querySelector('#metadata').textContent"),first);
  const orbitalAttempt=(await (await fetch(origin+"/api/public-catalog/25544/state")).json()).orbit_source.attempted_at_utc;
  await click("#load-orbit");await until("document.querySelector('#message').textContent.includes('two hours')");
  assert.equal((await (await fetch(origin+"/api/public-catalog/25544/state")).json()).orbit_source.attempted_at_utc,orbitalAttempt);
  await input("query","");await input("kind","debris");
  await until("document.querySelectorAll('#results button').length===50 && [...document.querySelectorAll('#results small')].every(e=>e.textContent.includes('debris'))");
  await click("#next");await until("document.querySelector('#count').textContent.includes('51-100')");
  await input("kind","");await input("query","38760");
  await until("document.querySelector('#results [data-catalog-id=\"38760\"]')");
  await click('#results [data-catalog-id="38760"]');
  await until("document.querySelector('#message').textContent.includes('NEA')");
  assert.ok(await evaluate("document.querySelector('#load-orbit').disabled"));
  assert.ok(await evaluate("document.querySelector('#view-description').textContent.includes('No marker')"));
  await screenshot("unavailable-record");
  await input("query","no-such-object-ssv-test");await until("document.querySelector('#count').textContent.startsWith('0 matches')");
  await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(200);
  assert.ok(await evaluate("document.documentElement.scrollWidth<=window.innerWidth"),"Mobile layout overflows horizontally");
  await screenshot("mobile");
  assert.deepEqual(errors,[]);
  console.log("PASS: real catalog search/pagination, debris filter, ISS selection, local UTC evaluation, persisted cooldowns, NEA record without marker, empty search, mobile layout, no JS exceptions.");
  if (process.argv.includes("--backend-viewer")) {
  // Keep the owner's active backend-served viewer in the regression path too.
  // Reuse the already-cached real ISS OMM state for the legacy search contract.
  // A server restart must not cause six redundant upstream group downloads just
  // for a UI test. No synthetic position or withheld trajectory is introduced.
  const iss=await (await fetch(origin+"/api/public-catalog/25544/state")).json();
  const legacySource={source_id:iss.provider_id,name:"Cached public OMM / SGP4",provider:"CelesTrak",
    provider_url:iss.orbit_source.source_url,license_name:"Public source; see CelesTrak policy",
    tier:"lower_precision",badge_label:"Cached OMM / SGP4",notes:iss.precision};
  const cachedLegacy={generated_at_utc:iss.requested_utc,satellites:[{
    object_id:"sat-25544",name:iss.record.name,category:"stations",source:legacySource,
    data_quality:{label:legacySource.badge_label,tier:"lower_precision",summary:iss.precision},
    epoch_utc:iss.requested_utc,reference_frame:"TEME",origin_body:"earth",
    position_km:{x_km:iss.position_km[0],y_km:iss.position_km[1],z_km:iss.position_km[2]},
    velocity_km_s:{x_km_s:iss.velocity_km_s[0],y_km_s:iss.velocity_km_s[1],z_km_s:iss.velocity_km_s[2]},
    owner_code:iss.record.owner_code,tle_line_1:"",tle_line_2:"",
  }]};
  await command("Page.addScriptToEvaluateOnNewDocument",{source:`(()=>{
    const nativeFetch=window.fetch;
    window.fetch=(input,options)=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(path==='/api/satellites') return Promise.resolve(new Response(JSON.stringify(${JSON.stringify(cachedLegacy)}),{headers:{'Content-Type':'application/json'}}));
      if(path==='/api/satellites/orbit-tracks') return Promise.resolve(new Response(JSON.stringify({tracks:[]}),{headers:{'Content-Type':'application/json'}}));
      return nativeFetch(input,options);
    };
  })();`});
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1050,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:origin+"/viewer"});
  console.log("Backend viewer smoke test started");
  await until("document.querySelectorAll('.object-row').length>0 && document.querySelector('#ephemerisProviderBadge').textContent.includes('offline')");
  await click("#toggleSimulation");
  await until("document.querySelector('#toggleSimulation').textContent==='Resume'");
  const paused=await evaluate("document.querySelector('#simulationTime').textContent");
  await pause(1200);
  assert.equal(await evaluate("document.querySelector('#simulationTime').textContent"),paused);
  await click("#toggleSimulation");await pause(1200);
  assert.notEqual(await evaluate("document.querySelector('#simulationTime').textContent"),paused);
  await click("#toggleSimulation");
  await input("objectSearch","Ear");await until("document.querySelector('.search-result-name')?.textContent==='Earth'");
  await click("#universal-search-result-0");await until("document.querySelector('#details dd')?.textContent==='Earth'");
  await input("objectSearch","Mare Tranquillitatis");
  await until("document.querySelector('.search-result-name')?.textContent==='Mare Tranquillitatis'");
  await click("#universal-search-result-0");
  await until("document.querySelector('#details').textContent.includes('Mare Tranquillitatis')");
  const rect=await evaluate("(()=>{const r=document.querySelector('#map').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()");
  await command("Input.dispatchMouseEvent",{type:"mousePressed",button:"right",buttons:2,clickCount:1,...rect});
  await command("Input.dispatchMouseEvent",{type:"mouseMoved",button:"right",buttons:2,x:rect.x+70,y:rect.y+20});
  await command("Input.dispatchMouseEvent",{type:"mouseReleased",button:"right",clickCount:1,x:rect.x+70,y:rect.y+20});
  assert.ok(await evaluate("document.querySelector('#details').textContent.includes('Mare Tranquillitatis')"));
  await screenshot("backend-moon");
  await evaluate("[...document.querySelectorAll('.object-row')].find(b=>b.querySelector('strong').textContent==='Earth').click()");
  await until("document.querySelector('#details dd')?.textContent==='Earth'");
  await input("objectSearch","ISS (ZARYA)");
  await until("document.querySelector('.search-result-name')?.textContent==='ISS (ZARYA)'");
  await click("#universal-search-result-0");await until("document.querySelector('#details').textContent.includes('25544')");
  assert.deepEqual(errors,[]);
  console.log("PASS: backend /viewer pause/resume, Earth and Mare search, lunar right-drag, ordinary object-list selection, and real cached ISS state adapted to the legacy search contract (no repeated group downloads).");
  }
} finally {
  await fetch(`${debug}/json/close/${tab.id}`);
  if(socket.readyState===WebSocket.OPEN) await new Promise(resolve=>{socket.onclose=resolve;socket.close();});
}
