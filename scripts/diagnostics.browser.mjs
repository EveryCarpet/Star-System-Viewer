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
 await command("Runtime.enable");await command("Page.enable");await command("Network.enable");
 await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await open("/viewer?object=earth&at=2026-09-01T12%3A00%3A00Z");
 await until("document.querySelector('.source-diagnostics ssv-diagnostic') && /^(Calculated state|Approximate calculated state)/.test(document.querySelector('#dataBasis ssv-diagnostic')?.getAttribute('data-message'))");
 const original=await evaluate("document.querySelector('.source-diagnostics ssv-diagnostic').getAttribute('data-message')");
 const epoch=await evaluate("document.querySelector('#simulationTime').textContent");
 await evaluate("window.__canvas=document.querySelector('#map')");
 for(const language of LANGUAGES.filter(item=>item.id!=="en")){
  await locale(language.id);
  await until("document.querySelector('.source-diagnostics ssv-diagnostic pre')");
  assert.equal(await evaluate("document.querySelector('.source-diagnostics ssv-diagnostic pre').textContent"),original);
  assert.notEqual(await evaluate("document.querySelector('.source-diagnostics .diagnostic-translation').textContent"),original);
  assert.equal(await evaluate("document.querySelector('#simulationTime').textContent"),epoch);
  assert.ok(await evaluate("document.querySelector('#map')===window.__canvas"));
 }
 await evaluate("document.querySelector('.source-diagnostics ssv-diagnostic details').open=true");
 await locale("ar");
 await evaluate(`(()=>{const d=document.createElement('ssv-diagnostic');d.id='diagnosticSecurityTest';
 d.setAttribute('data-message',['Unexpected <img src=x onerror=alert(1)>.','','  Identifier: 123.456'].join(String.fromCharCode(10)));document.querySelector('#details').append(d);})()`);
 await pause(100);
 assert.equal(await evaluate("document.querySelector('#diagnosticSecurityTest').querySelectorAll('img,script').length"),0);
 assert.ok(await evaluate("document.querySelector('#diagnosticSecurityTest .diagnostic-translation').textContent.includes('123.456')"));
 assert.ok(await evaluate("document.querySelector('#diagnosticSecurityTest .diagnostic-notice')"));
 const ss=await command("Page.captureScreenshot",{format:"png",clip:{x:1040,y:0,width:400,height:950,scale:1}});
 await mkdir("frontend/node_modules/.cache/diagnostics-verification",{recursive:true});
 await writeFile("frontend/node_modules/.cache/diagnostics-verification/arabic-details.png",Buffer.from(ss.data,"base64"));
 console.log("PASS: five-language provider diagnostics, verbatim source retention, unchanged UTC/canvas and text-safe unknown diagnostics.");

 await open("/about");
 const prose="In the approximate model, Earth means the Earth-Moon barycenter, not Earth's center; the Moon remains cached. Opt-in DE440s can supply separate Earth and Moon centers. Requests containing unsupported physical centers fall back together; system barycenters are not substituted for physical centers.";
 for(const language of LANGUAGES.filter(item=>item.id!=="en")){
  await locale(language.id);
  assert.ok(await evaluate("document.querySelector('#data').parentElement.textContent.includes("+JSON.stringify(t(prose,{},language.id))+")"));
 }
 await open("/catalog?object=25544&at=2026-09-01T12%3A00%3A00Z");
 await until("document.querySelector('#message ssv-diagnostic')");
 for(const language of LANGUAGES.filter(item=>item.id!=="en")){
  await locale(language.id);
  const sourceMessages=await evaluate("[...document.querySelectorAll('#message ssv-diagnostic')].map(e=>({source:e.getAttribute('data-message'),translated:e.querySelector('.diagnostic-translation').textContent,original:e.querySelector('pre')?.textContent}))");
  assert.ok(sourceMessages.some(message=>message.translated!==message.source));
  for(const message of sourceMessages)if(message.original!==undefined)assert.equal(message.source,message.original);
 }
 await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await locale("ar");
 assert.ok(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"));
 assert.deepEqual(errors,[]);
 console.log("PASS: translated About scientific caveats, cached ISS availability/age diagnostics, narrow Arabic layout; no JavaScript exceptions.");
}finally{
 await locale("en").catch(()=>{});
 await new Promise(resolve=>{if(socket.readyState===WebSocket.CLOSED)resolve();else{socket.addEventListener("close",resolve,{once:true});socket.close();}});
 await fetch("http://127.0.0.1:9225/json/close/"+tab.id);
}
