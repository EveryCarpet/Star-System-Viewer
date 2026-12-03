import assert from "node:assert/strict";
import {mkdir, writeFile, readFile} from "node:fs/promises";

// Use an isolated CDP profile only. No private user profile or remote API sync.
const stage = process.argv[2] || "baseline";
assert.match(stage, /^[a-z0-9-]+$/);
const debug = "http://127.0.0.1:9225";
const output = new URL("../frontend/node_modules/.cache/startup/", import.meta.url);
await mkdir(output, {recursive:true});
const profile = {latency:150, downloadThroughput:200000, uploadThroughput:93750, cpuSlowdown:4, width:1440, height:1000};
const sleep = ms => new Promise(resolve=>setTimeout(resolve,ms));
const samples = process.argv.includes("--resume") ? JSON.parse(await readFile(new URL(stage+".json",output),"utf8")).samples : [];
for (const viewer of ["active","react"]) for (const locale of ["en","fr"]) for (let run=1; run<=3; run++) {
  if(samples.some(s=>s.viewer===viewer && s.locale===locale && s.run===run)) continue;
  const tab = await (await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
  const socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let sequence=0;
  const pending=new Map(), requests=new Map(), errors=[];
  socket.onmessage=({data})=>{
    const message=JSON.parse(data), p=message.params;
    if(message.method==="Network.requestWillBeSent") requests.set(p.requestId,{url:p.request.url,type:p.type,bytes:0,finished:false});
    if(message.method==="Network.dataReceived" && requests.has(p.requestId)) requests.get(p.requestId).bytes+=p.encodedDataLength;
    if(message.method==="Network.responseReceived" && requests.has(p.requestId)) Object.assign(requests.get(p.requestId),{status:p.response.status,encoding:p.response.headers["content-encoding"]||"identity"});
    if(message.method==="Network.loadingFinished" && requests.has(p.requestId)) Object.assign(requests.get(p.requestId),{bytes:p.encodedDataLength,finished:true});
    if(message.method==="Runtime.exceptionThrown") errors.push(p.exceptionDetails);
    const entry=pending.get(message.id);
    if(entry){pending.delete(message.id);clearTimeout(entry.timer);message.error?entry.reject(message.error):entry.resolve(message.result);}
  };
  function command(method,params={}){return new Promise((resolve,reject)=>{
    const id=++sequence,timer=setTimeout(()=>reject(new Error(method+" timed out")),30000);
    pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));
  });}
  async function evaluate(expression){const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
  try {
    await command("Page.enable");await command("Runtime.enable");await command("Network.enable");
    await command("Network.clearBrowserCache");
    for(const origin of ["http://127.0.0.1:8001","http://127.0.0.1:5173"]) await command("Storage.clearDataForOrigin",{origin,storageTypes:"cache_storage"});
    await command("Network.setCacheDisabled",{cacheDisabled:true});
    await command("Network.emulateNetworkConditions",{offline:false,latency:profile.latency,downloadThroughput:profile.downloadThroughput,uploadThroughput:profile.uploadThroughput});
    await command("Emulation.setCPUThrottlingRate",{rate:profile.cpuSlowdown});
    await command("Emulation.setDeviceMetricsOverride",{width:profile.width,height:profile.height,deviceScaleFactor:1,mobile:false});
    await command("Page.addScriptToEvaluateOnNewDocument",{source:`
      try { localStorage.setItem("ssv-interface-language",${JSON.stringify(locale)}); } catch {}
      Date.now=()=>Date.parse("2026-09-01T12:00:00Z");
      window.__startup={}; window.__sceneDraws=0;
      for (const type of [WebGLRenderingContext,WebGL2RenderingContext]) {
        const original=type.prototype.drawElements;
        type.prototype.drawElements=function(...args){window.__sceneDraws++;return original.apply(this,args);};
      }
      const measure=setInterval(()=>{
        const active=${viewer==="active"};
        const language=document.documentElement?.lang===${JSON.stringify(locale)};
        if(!window.__startup.controlsMs && language && document.querySelector("#interfaceLanguage"))
          window.__startup.controlsMs=performance.now();
        const data=active ? document.querySelector("#ephemerisProviderBadge")?.textContent.includes("offline") || document.querySelector("#ephemerisProviderBadge")?.textContent.includes("hors ligne")
          : document.querySelector(".metadata-panel")?.textContent.includes("Earth");
        const scene=active ? document.querySelector("#details")?.textContent.includes("Earth") && data
          : window.__sceneDraws>0 && document.querySelector(".simulation-time") && document.querySelector(".object-list-item");
        if(!window.__startup.sceneMs && language && scene) window.__startup.sceneMs=performance.now();
      },25);
    `});
    const url=viewer==="active" ? "http://127.0.0.1:8001/viewer?object=earth&at=2026-09-01T12%3A00%3A00Z" : "http://127.0.0.1:5173";
    await command("Page.navigate",{url});
    let metrics;
    for(let attempt=0;attempt<900;attempt++){
      metrics=await evaluate("({...window.__startup,paint:performance.getEntriesByType('paint').map(p=>({name:p.name,startTime:p.startTime}))})");
      if(metrics.sceneMs && metrics.controlsMs) break;
      await sleep(200);
    }
    assert.ok(metrics.sceneMs,JSON.stringify({viewer,locale,metrics,body:await evaluate("document.body.innerText.slice(0,2000)")}));
    const values=[...requests.values()].filter(r=>!r.url.startsWith("data:"));
    const sample={viewer,locale,run,...metrics,requests:values.length,completedRequests:values.filter(r=>r.finished).length,transferredBytes:values.reduce((sum,r)=>sum+r.bytes,0),resources:values,errors};
    samples.push(sample);
    await writeFile(new URL(stage+".json",output),JSON.stringify({stage,profile,browser:await (await fetch(debug+"/json/version")).json(),samples},null,2));
    console.log(JSON.stringify({...sample,resources:undefined,errors:errors.length}));
    assert.equal(errors.length,0);
  } finally {
    await command("Emulation.setCPUThrottlingRate",{rate:1}).catch(()=>{});
    await command("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1}).catch(()=>{});
    await new Promise(resolve=>{socket.addEventListener("close",resolve,{once:true});socket.close();});
    await fetch(debug+"/json/close/"+tab.id);
  }
}

