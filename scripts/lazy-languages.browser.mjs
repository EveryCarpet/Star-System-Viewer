import "./load-test-languages.mjs";
import assert from "node:assert/strict";
import {LANGUAGES, t} from "../public/assets/js/i18n.mjs";
import {messages} from "../public/assets/js/ui-messages.mjs";
const debug="http://127.0.0.1:9225";
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
for(const viewer of ["active","react"]) {
 const origin=viewer==="active"?"http://127.0.0.1:8001":"http://127.0.0.1:5173";
 const url=origin+(viewer==="active"?"/viewer?object=earth&at=2026-09-01T12%3A00%3A00Z":"");
 const tab=await(await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
 const socket=new WebSocket(tab.webSocketDebuggerUrl);
 await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
 let id=0,mode="normal";
 const pending=new Map(),errors=[],requests=[];
 socket.onmessage=({data})=>{
  const m=JSON.parse(data);
  if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails);
  if(m.method==="Network.requestWillBeSent")requests.push(m.params.request.url);
  const entry=pending.get(m.id);if(entry){clearTimeout(entry.timer);pending.delete(m.id);m.error?entry.reject(m.error):entry.resolve(m.result);}
 };
 function command(method,params={}){return new Promise((resolve,reject)=>{
  const key=++id,timer=setTimeout(()=>reject(new Error(method+" timed out")),20000);
  pending.set(key,{resolve,reject,timer});socket.send(JSON.stringify({id:key,method,params}));
 });}
 async function evaluate(expression){const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
 async function until(expression){for(let i=0;i<300;i++){if(await evaluate("Boolean("+expression+")"))return;await sleep(100);}throw new Error("Timed out "+expression+"\n"+await evaluate("document.body.innerText.slice(0,7000)"));}
 async function choose(locale){await evaluate(`(()=>{const e=document.querySelector("#interfaceLanguage");e.value="${locale}";e.dispatchEvent(new Event("change",{bubbles:true}));})()`);}
 async function locale(locale){await choose(locale);await until(`document.documentElement.lang==="${locale}"`);}
 async function fill(selector,value){await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.focus();Object.getOwnPropertyDescriptor(e instanceof HTMLTextAreaElement?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,"value").set.call(e,${JSON.stringify(value)});e.dispatchEvent(new Event("input",{bubbles:true}));})()`);}
 async function navigate(){await evaluate("window.__oldDocument=true");await command("Page.navigate",{url});await until('!window.__oldDocument && document.querySelector("#interfaceLanguage")');}
 const translations=()=>requests.filter(url=>/\/(ar|zh|fr|ru|es)\.[^/]+\.json/.test(url));
 try{
  await command("Page.enable");await command("Runtime.enable");await command("Network.enable");
  await command("Storage.clearDataForOrigin",{origin,storageTypes:"cache_storage"});
  await command("Network.setCacheDisabled",{cacheDisabled:true});
  await command("Page.addScriptToEvaluateOnNewDocument",{source:`
    window.__uploads=0;
    for(const type of [WebGLRenderingContext,WebGL2RenderingContext]){const old=type.prototype.bufferData;type.prototype.bufferData=function(...args){window.__uploads++;return old.apply(this,args);};}
  `});
  // Set preferences only in this isolated browser, without touching its IndexedDB.
  await command("Page.navigate",{url});await until('document.querySelector("#interfaceLanguage")');
  await locale("en");await evaluate('localStorage.setItem("ssv-interface-language","en")');
  await command("Storage.clearDataForOrigin",{origin,storageTypes:"cache_storage"});
  requests.length=0;await navigate();
  await until(viewer==="active"?'document.querySelector("#ephemerisProviderBadge")?.title.includes("jpl-table-1-mean-elements-1800-2050")':'document.querySelector(".object-list-item")');
  assert.equal(translations().length,0,"English fetched a translation dictionary");
  assert.equal(requests.some(url=>/ui-(prose-)?messages\.mjs/.test(url)),false,"Authored full dictionaries shipped to browser");
  if(viewer==="active") {for(let i=0;i<300 && !requests.some(url=>url.includes("api/orbits?objects=ceres"));i++)await sleep(100);}
  if(viewer==="react") {
    // This fixed epoch previously caused an outer-trail boundary-rounding failure.
    await fill('input[type=datetime-local]', "2026-09-01T12:00:00");
    await evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent==="Set UTC").click()');
    await until('/[1-9][0-9]* loaded/.test(document.querySelector(".simulation-status-grid")?.textContent) && document.querySelector(".search-status")?.textContent.includes("lunar records loaded")');
  }
  await sleep(2000);
  const timeSelector=viewer==="active"?"#simulationTime":".simulation-time";
  const inputSelector=viewer==="active"?"#simulationDateTime":"input[type=datetime-local]";
  await fill(inputSelector,"2026-08-15T12:34:56");
  if(viewer==="active"){
    await evaluate('document.querySelector("#openSavedPlaces").click();document.querySelector("#enterMoonPin").click()');
    await fill("#workspaceName","Private Earth note");await fill("#workspaceNotes","Do not translate or transmit me");
  }
  await fill(inputSelector,"2026-08-15T12:34:56");
  await evaluate('window.__canvas=document.querySelector("canvas");');
  const before={time:await evaluate(`document.querySelector("${timeSelector}").textContent`),uploads:await evaluate("window.__uploads")};
  // While the dictionary is in flight, there must be no language or scene reset.
  await command("Network.emulateNetworkConditions",{offline:false,latency:1000,downloadThroughput:200000,uploadThroughput:93750});
  const apiBefore=requests.filter(url=>url.includes("/api/")).length;
  await choose("fr");await until('document.querySelector(".language-load-status").textContent.includes("Loading")');
  assert.equal(await evaluate("document.documentElement.lang"),"en");
  assert.equal(await evaluate('document.querySelector("canvas")===window.__canvas'),true);
  await until('document.documentElement.lang==="fr"');
  await command("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  assert.equal(translations().length,1);assert.ok(translations()[0].includes("/fr."));
  assert.equal(await evaluate(`document.querySelector("${timeSelector}").textContent`),before.time);
  assert.equal(await evaluate(`document.querySelector("${inputSelector}").value`),"2026-08-15T12:34:56");
  assert.equal(await evaluate('document.querySelector("canvas")===window.__canvas'),true);
  assert.equal(await evaluate("window.__uploads"),before.uploads);
  assert.equal(requests.filter(url=>url.includes("/api/")).length,apiBefore,"Unexpected API requests: "+JSON.stringify(requests.filter(url=>url.includes("/api/")).slice(apiBefore)));
  if(viewer==="active")assert.equal(await evaluate('document.querySelector("#workspaceNotes").value'),"Do not translate or transmit me");
  await command("Network.setBlockedURLs",{urls:["*/es.*.json"]});
  await choose("es");await until('document.querySelector(".language-load-status").textContent.includes("Impossible")');
  assert.equal(await evaluate("document.documentElement.lang"),"fr");
  assert.equal(await evaluate(`document.querySelector("${inputSelector}").value`),"2026-08-15T12:34:56");
  await command("Network.setBlockedURLs",{urls:[]});
  await evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent==="Réessayer le chargement").click()');
  await until('document.documentElement.lang==="es"');
  await locale("fr");
  const beforeReload=translations().length;
  await command("Network.setBlockedURLs",{urls:["*/fr.*.json"]});
  await navigate();await until('document.documentElement.lang==="fr"');
  assert.equal(translations().length,beforeReload,"Persisted dictionary should not refetch on reload");
  // Fresh browser without that dictionary falls back to usable English.
  await command("Storage.clearDataForOrigin",{origin,storageTypes:"cache_storage"});
  await navigate();await until('document.querySelector(".language-load-status").textContent.includes("Could not load")');
  assert.equal(await evaluate("document.documentElement.lang"),"en");
  await command("Network.setBlockedURLs",{urls:[]});
  await evaluate('[...document.querySelectorAll("button")].find(e=>e.textContent==="Retry language").click()');
  await until('document.documentElement.lang==="fr"');
  const copyKeys = Object.keys(messages).filter(key =>
    key.startsWith("NASA/JPL's approximate model is the default") ||
    key.startsWith(viewer === "active" ? "Projection: heliocentric ecliptic J2000" : "Only states returned by the active clock provider"));
  assert.equal(copyKeys.length, 2);
  for (const {id: language} of LANGUAGES) {
    await locale(language);
    for (const key of copyKeys) {
      await until("document.body.textContent.includes(" + JSON.stringify(t(key, {}, language)) + ")");
    }
  }
  assert.deepEqual(errors,[]);
  console.log("PASS "+viewer+": English has no locale request; one selected locale; slow/failing/retried loads preserve scene, clock and drafts; cached reload and uncached English fallback.");
  console.log("PASS "+viewer+": corrected provider and cached-body explanations appear in all six languages.");
 }finally{
  await command("Network.setBlockedURLs",{urls:[]}).catch(()=>{});
  await command("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1}).catch(()=>{});
  await locale("en").catch(()=>{});
  await new Promise(resolve=>{socket.addEventListener("close",resolve,{once:true});socket.close();});
  await fetch(debug+"/json/close/"+tab.id);
 }
}
