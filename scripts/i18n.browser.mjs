import "./load-test-languages.mjs";
// Run only against an isolated profile with CDP on 9225, not a personal browser.
import assert from "node:assert/strict";
import {mkdir,writeFile} from "node:fs/promises";
import {LANGUAGES,t} from "../public/assets/js/i18n.mjs";
const origin=process.env.SSV_PILOT_ORIGIN || "http://127.0.0.1:8002";
const tab=await (await fetch("http://127.0.0.1:9225/json/new?about:blank",{method:"PUT"})).json();
const socket=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
let id=0; const pending=new Map(),errors=[];
socket.onmessage=({data})=>{
 const m=JSON.parse(data);
 if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails);
 const entry=pending.get(m.id);
 if(entry){pending.delete(m.id);clearTimeout(entry.timer);m.error?entry.reject(m.error):entry.resolve(m.result);}
};
function command(method,params={}) {
 const key=++id;
 return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error(method+" timed out")),20000);pending.set(key,{resolve,reject,timer});socket.send(JSON.stringify({id:key,method,params}));});
}
async function evaluate(expression) {
 const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
 if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));
 return r.result.value;
}
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(expression){
 for(let i=0;i<180;i++){if(await evaluate("Boolean("+expression+")"))return;await pause(100);}
 throw new Error("Timed out: "+expression);
}
const click=selector=>evaluate("document.querySelector("+JSON.stringify(selector)+").click()");
async function fill(selector,value){
 await evaluate("(()=>{const e=document.querySelector("+JSON.stringify(selector)+");e.value="+JSON.stringify(value)+";e.dispatchEvent(new Event('input',{bubbles:true}));})()");
}
async function locale(value){
 await evaluate("(()=>{const e=document.querySelector('#interfaceLanguage');e.value="+JSON.stringify(value)+";e.dispatchEvent(new Event('change',{bubbles:true}));})()");
 await until("document.documentElement.lang==="+JSON.stringify(value));
}
async function open(path){
 await evaluate("window.__i18nNavigation=true");
 await command("Page.navigate",{url:origin+path});
 await until("!window.__i18nNavigation && document.querySelector('#interfaceLanguage')");
}
async function reload(){
 await evaluate("window.__i18nNavigation=true");
 await command("Page.reload");
 await until("!window.__i18nNavigation && document.querySelector('#interfaceLanguage')");
}
try{
 await command("Runtime.enable");await command("Page.enable");
 await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await open("/viewer?object=earth&at=2026-09-01T12%3A00%3A00Z");
 await until("document.querySelector('#details')?.textContent.includes('Earth') && document.querySelector('#saveBookmark')?.disabled===false");
 const rect=await evaluate("document.querySelector('#map').getBoundingClientRect().toJSON()");
 for(const item of LANGUAGES){
  const epoch=await evaluate("document.querySelector('#simulationTime').textContent");
  await locale(item.id);
  assert.equal(await evaluate("document.documentElement.lang"),item.id);
  assert.equal(await evaluate("document.documentElement.dir"),item.direction);
  assert.equal(await evaluate("document.querySelector('#resetCamera').textContent"),t("Reset camera",{},item.id));
  assert.ok(await evaluate("document.body.textContent.includes("+JSON.stringify(t("NASA/JPL's approximate model is the default (1800-2050). DE440s requires explicit development opt-in; its presence alone does not activate it. The badge identifies the model actually used.",{},item.id))+")"), "Default provenance explanation is translated");
  assert.equal(await evaluate("document.querySelector('#simulationTime').textContent"),epoch);
  assert.equal(await evaluate("document.querySelector('#map').getBoundingClientRect().width"),rect.width);
  assert.equal(await evaluate("document.querySelector('#transitOrigin').value"),"earth");
  const name=t("Earth",{},item.id);
  await fill("#objectSearch",name);
  await until("document.querySelector('.search-result-name')?.textContent==="+JSON.stringify(name));
  await click(".search-result");
  assert.ok(await evaluate("document.querySelector('#details').textContent.includes('Earth')"));
  await click("#toggleSimulation");
  assert.equal(await evaluate("document.querySelector('#toggleSimulation').textContent"),t("Pause",{},item.id));
  await click("#toggleSimulation");
 }
 console.log("PASS: all six languages, translated planet search, unchanged coordinates/UTC inputs, Arabic direction, dynamic pause/resume.");
 await locale("fr");
 await fill("#objectSearch","Mare Tranquillitatis");
 await until("[...document.querySelectorAll('.search-result-name')].some(e=>e.textContent==='Mare Tranquillitatis')");
 await click(".search-result");
 await until("document.querySelector('#details').textContent.includes('Mare Tranquillitatis')");
 await click("#openSavedPlaces");await click("#enterMoonPin");
 await fill("#workspaceName","Earth");await fill("#workspaceNotes","Name");
 await locale("ar");
 assert.equal(await evaluate("document.querySelector('#workspaceName').value"),"Earth");
 assert.equal(await evaluate("document.querySelector('#workspaceNotes').value"),"Name");
 assert.equal(await evaluate("document.querySelector('#workspaceLatitude').value"),"0");
 assert.equal(await evaluate("document.querySelector('#workspaceName').dir"),"");
 assert.equal(await evaluate("getComputedStyle(document.querySelector('#simulationDateTime')).direction"),"ltr");
 await mkdir("frontend/node_modules/.cache/language-verification",{recursive:true});
 await evaluate("document.querySelector('.language-control').scrollIntoView()");
 const shot=await command("Page.captureScreenshot",{format:"png",clip:{x:0,y:0,width:370,height:950,scale:1}});
 await writeFile("frontend/node_modules/.cache/language-verification/arabic.png",Buffer.from(shot.data,"base64"));
 await evaluate("window.confirm=()=>true");await click("#cancelWorkspaceEdit");
 await reload();await until("document.querySelector('#interfaceLanguage')?.value==='ar'");
 assert.equal(await evaluate("document.querySelector('#resetCamera').textContent"),t("Reset camera",{},"ar"));
 console.log("PASS: official lunar name and dirty personal draft unchanged; language survives reload; UTC input stays LTR.");
 await open("/catalog");
 await until("document.querySelector('#saveBookmark')?.disabled===false");
 assert.equal(await evaluate("document.querySelector('#interfaceLanguage').value"),"ar");
 await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await pause(100);
 assert.ok(await evaluate("document.documentElement.scrollWidth <= innerWidth+1"),"Arabic catalog must fit a narrow screen");
 await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 for(const item of LANGUAGES){await locale(item.id);assert.equal(await evaluate("document.querySelector('#reset').textContent"),t("Reset view",{},item.id));}
 await open("/about");
 await until("document.querySelector('#previewReport')?.disabled===false");
 assert.equal(await evaluate("document.querySelector('#interfaceLanguage').value"),"es");
 await fill("#reportSummary","Name");await locale("ru");
 const stellarCredits=await evaluate("document.querySelector('#stellar-source-credits').textContent");
 assert.ok(stellarCredits.includes("CDS/SIMBAD") && stellarCredits.includes("ODbL 1.0"));
 for(const item of LANGUAGES){
  await locale(item.id);
  for(const key of ["The default clock uses the NASA/JPL approximate model. DE440s requires explicit development opt-in; shadow comparisons do not change displayed positions. The badge identifies the model actually used. Evaluation UTC is a calculation time, not a live measurement.","In the approximate model, Earth means the Earth-Moon barycenter, not Earth's center; the Moon remains cached. Opt-in DE440s can supply separate Earth and Moon centers. Requests containing unsupported physical centers fall back together; system barycenters are not substituted for physical centers.","Controls show UTC. The approximate model uses JD(UTC) directly; DE440s uses converted two-part JD(TDB). Positions are kilometers; velocities, when available, are kilometers per second. Solar System states are heliocentric J2000 ecliptic; satellite inspection is Earth-centered TEME. Do not mix these frames."]){
   assert.ok(await evaluate("document.querySelector('[aria-labelledby=data]').textContent.includes("+JSON.stringify(t(key,{},item.id))+")"), "About provenance translation: "+item.id);
  }
  assert.equal(await evaluate("document.querySelector('#reportSummary').value"),"Name");
  assert.equal(await evaluate("document.querySelector('#stellar-source-credits').textContent"),stellarCredits);
  assert.equal(await evaluate("getComputedStyle(document.querySelector('#stellar-source-credits bdi')).direction"),"ltr");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('#stellar-source-credits')).direction"),item.direction);
 }
 await locale("ru");
 assert.equal(await evaluate("document.querySelector('#reportSummary').value"),"Name");
 assert.equal(await evaluate("document.querySelector('#previewReport').textContent"),t("Preview report",{},"ru"));
 await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await locale("ar");await pause(150);
 assert.ok(await evaluate("document.documentElement.scrollWidth <= innerWidth+1"));
 console.log("PASS: catalog/About share language preference; report text preserved; mobile Arabic fits.");
 await evaluate(`(() => {
   const source=document.createElement('p'); source.id='protectedSource';
   source.dataset.i18n=''; source.dataset.i18nSkip=''; source.dataset.i18nAttrs='title';
   source.title='Earth'; source.textContent='Name'; document.body.append(source);
 })()`);
 await locale("fr");
 assert.equal(await evaluate("document.querySelector('#protectedSource').textContent"),"Name");
 assert.equal(await evaluate("document.querySelector('#protectedSource').title"),"Earth");
 await evaluate("document.querySelector('#protectedSource').remove()");
 console.log("PASS: protected source text and attributes remain untranslated.");
 await evaluate("localStorage.setItem('ssv-interface-language','invalid')");
 await reload();await until("document.querySelector('#interfaceLanguage')?.value==='en'");
 const injection=await command("Page.addScriptToEvaluateOnNewDocument",{source:"Storage.prototype.getItem=function(){throw new Error('test storage denied')};Storage.prototype.setItem=function(){throw new Error('test storage denied')};"});
 await reload();
 await locale("zh");assert.equal(await evaluate("document.documentElement.lang"),"zh");
 await command("Page.removeScriptToEvaluateOnNewDocument",{identifier:injection.identifier});
 assert.deepEqual(errors,[]);
 console.log("PASS: unsupported saved locale and denied preference storage degrade safely; no uncaught browser errors.");
}finally{
 await locale("en").catch(()=>{});
 await new Promise(resolve=>{if(socket.readyState===WebSocket.CLOSED)resolve();else{socket.addEventListener("close",resolve,{once:true});socket.close();}});
 await fetch("http://127.0.0.1:9225/json/close/"+tab.id);
}
