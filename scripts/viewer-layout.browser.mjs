import "./load-test-languages.mjs";
// Use a dedicated Edge CDP profile on :9225, never a personal browser profile.
// This instruments Canvas calls in the test page only; production rendering is unchanged.
import assert from "node:assert/strict";
import {mkdir,writeFile} from "node:fs/promises";
import {viewportBaseScale} from "../public/assets/js/viewer-viewport.mjs";
import {t} from "../public/assets/js/i18n.mjs";
const origin=process.env.SSV_OWNER_ORIGIN || "http://127.0.0.1:8001";
const debug="http://127.0.0.1:9225";
const folder=new URL("../frontend/node_modules/.cache/aspect-ratio/",import.meta.url);
await mkdir(folder,{recursive:true});
const tab=await(await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
const ws=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
let id=0;
const pending=new Map(),errors=[];
ws.onmessage=({data})=>{
  const m=JSON.parse(data);
  if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails);
  const p=pending.get(m.id);
  if(p){pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(m.error):p.resolve(m.result);}
};
function command(method,params={}){
  return new Promise((resolve,reject)=>{
    const key=++id,timer=setTimeout(()=>{pending.delete(key);reject(new Error(method+" timed out"));},30000);
    pending.set(key,{resolve,reject,timer});ws.send(JSON.stringify({id:key,method,params}));
  });
}
async function evaluate(expression){
  const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));
  return r.result.value;
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(expression){
  for(let i=0;i<200;i++){if(await evaluate("Boolean("+expression+")"))return;await pause(100);}
  throw new Error("Timed out: "+expression);
}
async function size(width,height,dpr=1){
  await command("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:dpr,mobile:false});
  await until(`(()=>{
    const c=document.querySelector("#map"),r=c.getBoundingClientRect(),d=Math.min(devicePixelRatio,2);
    return c.width===Math.floor(r.width*d)&&c.height===Math.floor(r.height*d);
  })()`);
  await pause(100);
}
async function screenshot(name){
  const shot=await command("Page.captureScreenshot",{format:"png"});
  await writeFile(new URL(name+".png",folder),Buffer.from(shot.data,"base64"));
}
const rows=[];
try{
  await command("Runtime.enable");await command("Page.enable");
  await command("Page.addScriptToEvaluateOnNewDocument",{source:`
    window.__earthCircles=[];window.__moonDraws=0;
    const clear=CanvasRenderingContext2D.prototype.clearRect,arc=CanvasRenderingContext2D.prototype.arc;
    CanvasRenderingContext2D.prototype.clearRect=function(...args){
      if(this.canvas.id==="sceneLayer")window.__earthCircles=[];return clear.apply(this,args);
    };
    CanvasRenderingContext2D.prototype.arc=function(x,y,r,...rest){
      if(this.canvas.id==="sceneLayer"&&r===8)window.__earthCircles.push({x,y});return arc.call(this,x,y,r,...rest);
    };
    const draw=WebGLRenderingContext.prototype.drawElements;
    WebGLRenderingContext.prototype.drawElements=function(...args){
      if(this.canvas.id==="moonLayer")window.__moonDraws++;return draw.apply(this,args);
    };
  `});
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await command("Page.navigate",{url:origin+"/viewer?object=earth&at=2026-09-11T12%3A00%3A00Z"});
  // Cached objects render before the requested ephemeris and shared-link camera focus are ready.
  await until(`(()=>{
    const map=document.querySelector("#map"),point=window.__earthCircles[0];
    return document.querySelector("#details")?.textContent.includes("Earth")
      && document.querySelector("#ephemerisProviderBadge")?.textContent.includes("offline")
      && point && Math.abs(point.x-map.clientWidth/2)<1 && Math.abs(point.y-map.clientHeight/2)<1;
  })()`);
  const epoch=await evaluate("document.querySelector('#simulationTime').textContent");
  for(const [width,height,dpr] of [
    [1440,1000,1],[1920,1080,1],[1920,1080,2],[1920,1080,1],
    [1280,720,1],[1366,768,1],[1101,700,1],[1100,700,1],
    [1024,768,1],[1024,576,1.25],[800,600,1],[640,480,1],[480,270,1],
    [320,568,2],[390,844,2],[844,390,2],[1080,1920,1],
    [2560,1080,1],[3440,1440,1],[3840,2160,1],
  ]){
    await size(width,height,dpr);
    await evaluate("window.scrollTo(0,0)");
    const row=await evaluate(`(()=>{
      const map=document.querySelector("#map"),rect=map.getBoundingClientRect();
      return {rect:rect.toJSON(),client:[map.clientWidth,map.clientHeight],backing:[map.width,map.height],
        docWidth:document.documentElement.scrollWidth,earth:window.__earthCircles[0],
        navigation:getComputedStyle(document.querySelector(".viewer-navigation")).display};
    })()`);
    assert.ok(row.rect.width>=280 && row.rect.height>=220,"Map collapsed: "+JSON.stringify({width,height,row}));
    assert.ok(row.rect.top>=0 && row.rect.top<height*.3,"Map hidden below controls");
    assert.ok(row.rect.bottom>100);
    assert.ok(row.docWidth<=width,"Horizontal overflow");
    assert.ok(row.earth,"Earth disappeared after resize");
    assert.ok(Math.abs(row.earth.x-row.client[0]/2)<1 && Math.abs(row.earth.y-row.client[1]/2)<1,"Focused Earth moved: "+JSON.stringify({width,height,dpr,row}));
    assert.equal(row.navigation==="none",width>1100);
    assert.equal(await evaluate("document.querySelector('#simulationTime').textContent"),epoch);
    const alpha=await evaluate(`(()=>{
      const c=document.querySelector("#sceneLayer"),p=window.__earthCircles[0],d=Math.min(devicePixelRatio,2);
      return c.getContext("2d").getImageData(Math.floor(p.x*d),Math.floor(p.y*d),1,1).data[3];
    })()`);
    assert.ok(alpha>0,"Earth is not rasterized at its displayed location");
    rows.push({width,height,dpr,...row});
    if([640,1024,1280,390].includes(width))await screenshot(width+"x"+height);
  }
  console.log("PASS: 20 viewport/density transitions, visible map, centered Earth, real pixels, fixed UTC and no horizontal overflow.");

  // A manually panned scene must remain panned, not snap back to the selection.
  await size(1440,1000);
  const rect=await evaluate("document.querySelector('#map').getBoundingClientRect().toJSON()");
  const x=rect.x+rect.width/2,y=rect.y+rect.height/2;
  await command("Input.dispatchMouseEvent",{type:"mousePressed",x,y,button:"left",buttons:1,clickCount:1});
  await command("Input.dispatchMouseEvent",{type:"mouseMoved",x:x+50,y:y-30,button:"left",buttons:1});
  await command("Input.dispatchMouseEvent",{type:"mouseReleased",x:x+50,y:y-30,button:"left",buttons:0});
  await pause(250);
  const before=await evaluate("window.__earthCircles[0]");
  assert.ok(Math.abs(before.x-rect.width/2)>20,"Pan did not occur");
  await size(1920,1080);
  const after=await evaluate("({point:window.__earthCircles[0],width:document.querySelector('#map').clientWidth,height:document.querySelector('#map').clientHeight})");
  const ratio=viewportBaseScale(after.width,after.height)/viewportBaseScale(rect.width,rect.height);
  assert.ok(Math.abs(after.point.x-after.width/2-(before.x-rect.width/2)*ratio)<1);
  assert.ok(Math.abs(after.point.y-after.height/2-(before.y-rect.height/2)*ratio)<1);
  console.log("PASS: manual pan is preserved rather than recentering the selected body.");

  await size(390,844,2);
  for(const language of ["ar","zh","fr","ru","es","en"]){
    await evaluate(`(()=>{const e=document.querySelector("#interfaceLanguage");e.value=${JSON.stringify(language)};e.dispatchEvent(new Event("change",{bubbles:true}));})()`);
    await pause(100);
    assert.equal(await evaluate("document.querySelector('[data-viewer-section=viewerMap]').textContent"),t("Map",{},language));
    assert.ok(await evaluate("document.documentElement.scrollWidth<=innerWidth"));
  }
  const hash=await evaluate("location.hash");
  for(const target of ["viewerControls","viewerSelection","viewerMap"]){
    await evaluate(`document.querySelector('[data-viewer-section=${target}]').click()`);
    await pause(100);
    assert.equal(await evaluate("document.activeElement.id"),target);
    assert.equal(await evaluate("location.hash"),hash,"Navigation changed private saved-place fragment");
    const top=await evaluate(`document.querySelector("#${target}").getBoundingClientRect().top`);
    assert.ok(top>=0 && top<(await evaluate("innerHeight")),"Section navigation did not expose target");
  }
  assert.ok(await evaluate("(()=>{const p=document.querySelector('#viewerControls');p.scrollTop=200;return p.scrollTop>0;})()"));
  console.log("PASS: compact navigation, independently scrolling controls, six languages and preserved private URL fragment.");

  await command("Page.navigate",{url:origin+"/viewer?lunar=3691&at=2026-09-11T12%3A00%3A00Z"});
  await until("document.querySelector('#details')?.textContent.includes('Mare Tranquillitatis')&&window.__moonDraws>0");
  await size(1024,576,1.25);await evaluate("window.scrollTo(0,0)");await pause(300);
  await screenshot("moon-scaled-tv");
  assert.ok(await evaluate("document.querySelector('#moonLayer').width>0&&window.__moonDraws>0"));
  assert.deepEqual(errors,[]);
  await writeFile(new URL("latest.json",folder),JSON.stringify(rows,null,2));
  console.log("PASS: lunar feature survives compact/scaled display with GPU surface; no uncaught JavaScript errors.");
}finally{
  await new Promise(resolve=>{ws.addEventListener("close",resolve,{once:true});ws.close();});
  await fetch(debug+"/json/close/"+tab.id);
}
