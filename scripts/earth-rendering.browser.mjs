import assert from "node:assert/strict";
import {writeFile, mkdir} from "node:fs/promises";
// Isolated browser-only instrumentation; never adds debug hooks to the served application.
// Start an owner server and a dedicated Edge CDP profile on :9225 before running.
const origin=process.env.SSV_OWNER_ORIGIN || "http://127.0.0.1:8001";
const debug="http://127.0.0.1:9225";
const names=["draw","drawLightYearGrid","drawLightYearShells","drawAsteroidBelt","drawDistanceGuides","drawOrbitTrails","drawEarthMoonLink","drawNaturalSatelliteLinks","drawSatelliteTracks","drawSatellites","drawMoonSurface","drawMoonFeatureLabels"];
const instrument=`
  const __times={}; let __skip=new Set();
  ${names.map(name=>`const __${name}=${name}; ${name}=function(...args) { if(__skip.has("${name}"))return; const start=performance.now(); try {return __${name}(...args);}finally{ const m=__times["${name}"] ||= {ms:0,calls:0};m.ms+=performance.now()-start;m.calls++; } };`).join("\n")}
  window.__ssvProfile={
    ready:()=>objects.length && moonTextureReady && orbitTrailWorldCache.length>8,
    run:async (config)=>{
      simulationClock.pause(Date.now());
      selectedId="earth"; camera={x:0,y:0,zoom:config.zoom,pitch:config.pitch||0,yaw:0,roll:0};
      showSatellites=false; satellites=[]; satelliteTracks=[];
      showMoonTexture=config.texture!==false;
      __skip=new Set(config.skip||[]);
      centerObjectInViewport("earth"); draw();
      for(const key of Object.keys(__times))delete __times[key];
      const frames=[];
      for(let i=0;i<8;i++){
        const start=performance.now();
        camera.yaw=i*0.1; isInteracting=true; drag={mode:"rotate"};
        draw();
        // Force Canvas2D rasterization: JS submission alone misses deferred path work.
        sceneContext.getImageData(0,0,1,1);
        frames.push(performance.now()-start);
        await new Promise(resolve=>setTimeout(resolve,0));
      }
      isInteracting=false;drag=null;
      return {config,frames,breakdown:structuredClone(__times),moonGpu:!!moonWebGlRenderer,textureReady:moonTextureReady,
        moon:plotted.find(p=>p.object.object_id==="moon")?.visualRadius};
    }
  };
`;
let html=await(await fetch(origin+"/viewer")).text();
html=html.replace("    boot().catch((error) => {",instrument+"\n    boot().catch((error) => {");
const tab=await(await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
const socket=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r,j)=>{socket.onopen=r;socket.onerror=j;});
const pending=new Map();let seq=0;
const errors=[];
socket.onmessage=({data})=>{
 const m=JSON.parse(data);
 if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails);
 if(m.method==="Fetch.requestPaused")void command("Fetch.fulfillRequest",{requestId:m.params.requestId,responseCode:200,responseHeaders:[{name:"Content-Type",value:"text/html; charset=utf-8"}],body:Buffer.from(html).toString("base64")});
 const p=pending.get(m.id);if(p){pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(m.error):p.resolve(m.result);}
};
function command(method,params={}){
 return new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(new Error(method+" timed out"));},180000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));});
}
async function evaluate(expression){
 const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
 if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;
}
const output=[];
try{
 await command("Runtime.enable");await command("Page.enable");
 await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await command("Fetch.enable",{patterns:[{urlPattern:origin+"/viewer",resourceType:"Document",requestStage:"Request"}]});
 await command("Page.navigate",{url:origin+"/viewer"});
 for(let i=0;i<180;i++){if(await evaluate("Boolean(window.__ssvProfile?.ready())"))break;await new Promise(r=>setTimeout(r,250));}
 if(!await evaluate("Boolean(window.__ssvProfile?.ready())"))throw new Error("Viewer failed to load: "+JSON.stringify(errors));
 for(const config of [
  {zoom:3000}, {zoom:3000,texture:false},
  {zoom:3000,skip:["drawLightYearShells"]},
  {zoom:3000,skip:["drawDistanceGuides","drawAsteroidBelt"]},
  {zoom:3000,skip:["drawLightYearShells","drawDistanceGuides","drawAsteroidBelt","drawOrbitTrails"]},
  {zoom:10000}, {zoom:10000,pitch:45}, {zoom:100000,pitch:45}
 ]){
   const result=await evaluate("window.__ssvProfile.run("+JSON.stringify(config)+")");
   output.push(result);console.log(JSON.stringify(result));
   assert.equal(result.breakdown.drawMoonSurface?.calls || 0, 0, "Earth-only draw unexpectedly rendered the lunar surface");
 }
 if(errors.length)throw new Error(JSON.stringify(errors));
 const pixels=await evaluate(`(async()=>{
  const {strokeDashedPolylineInViewport}=await import("/assets/js/viewport-paths.mjs");
  const cases=[
    {points:[{x:-111,y:50},{x:550,y:50}],dash:[4,8]},
    {points:[{x:550,y:50},{x:-111,y:50}],dash:[3,5,7]},
    {points:[{x:20,y:20},{x:450,y:20},{x:450,y:180},{x:20,y:180}],dash:[4,8]},
    {points:Array.from({length:257},(_,i)=>({x:100+350*Math.cos(i*Math.PI*2/256),y:110+140*Math.sin(i*Math.PI*2/256)})),dash:[4,8]},
  ];
  return cases.map(({points,dash})=>{
    function render(clipped){
      const c=document.createElement("canvas");c.width=400;c.height=220;
      const ctx=c.getContext("2d",{willReadFrequently:true});
      ctx.strokeStyle="white";ctx.lineWidth=1.5;ctx.setLineDash(dash);ctx.lineDashOffset=2;
      if(clipped)strokeDashedPolylineInViewport(ctx,points,c.width,c.height,dash);
      else {ctx.beginPath();ctx.moveTo(points[0].x,points[0].y);for(const p of points.slice(1))ctx.lineTo(p.x,p.y);ctx.stroke();}
      return ctx.getImageData(0,0,c.width,c.height).data;
    }
    const reference=render(false),clipped=render(true);let error=0,referencePixels=0,missingPixels=0;
    for(let i=3;i<reference.length;i+=4){error+=Math.abs(reference[i]-clipped[i]);if(reference[i]>32){referencePixels++;if(clipped[i]===0)missingPixels++;}}
    return {meanAlphaError:error/(reference.length/4),referencePixels,missingPixels};
  });
 })()`);
 console.log("Canvas comparison:", JSON.stringify(pixels));
 for(const check of pixels){
   assert.ok(check.referencePixels>0,"Empty reference image");
   assert.ok(check.meanAlphaError<0.5,"Clipping changed the visible dash pattern: "+JSON.stringify(check));
   assert.ok(check.missingPixels/check.referencePixels<0.01,"Missing visible path pixels");
 }
 console.log("PASS: clipped paths match Canvas dash phase and visible geometry (antialiasing tolerance).");
 const folder=new URL("../frontend/node_modules/.cache/earth-rendering/",import.meta.url);
 await mkdir(folder,{recursive:true});
 await writeFile(new URL("latest.json",folder),JSON.stringify(output,null,2));
}finally{
 await new Promise(r=>{socket.addEventListener("close",r,{once:true});socket.close();});
 await fetch(debug+"/json/close/"+tab.id);
}
