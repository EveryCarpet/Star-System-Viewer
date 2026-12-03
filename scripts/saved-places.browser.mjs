// Isolated local-browser regression. Never run with a personal browser profile.
// Start the public-mode test server and a fresh headless Edge CDP profile on 9225.
import assert from "node:assert/strict";
import {mkdir, readFile, writeFile, mkdtemp} from "node:fs/promises";
import {fileURLToPath} from "node:url";
const origin=process.env.SSV_PILOT_ORIGIN || "http://127.0.0.1:8002";
const debug="http://127.0.0.1:9225";
const folder=fileURLToPath(new URL("../frontend/node_modules/.cache/saved-place-verification/",import.meta.url));
await mkdir(folder,{recursive:true});
const tab=await (await fetch(debug+"/json/new?about:blank",{method:"PUT"})).json();
const socket=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
let sequence=0;
const pending=new Map(),errors=[],violations=[],requests=[];
socket.onmessage=({data})=>{
  const message=JSON.parse(data);
  if(message.method==="Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
  if(message.method==="Log.entryAdded" && message.params.entry.source==="security") violations.push(message.params.entry.text);
  if(message.method==="Network.requestWillBeSent") requests.push(message.params.request);
  const entry=pending.get(message.id);
  if(entry){pending.delete(message.id);clearTimeout(entry.timer);message.error?entry.reject(new Error(JSON.stringify(message.error))):entry.resolve(message.result);}
};
function command(method,params={}){
  const id=++sequence;
  return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>{pending.delete(id);reject(new Error(method+" timed out"));},25000);
    pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));
  });
}
async function evaluate(expression){
  const result=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(expression){
  for(let i=0;i<160;i++){if(await evaluate("Boolean("+expression+")"))return;await pause(100);}
  throw new Error("Timed out: "+expression);
}
async function click(selector){await evaluate("document.querySelector("+JSON.stringify(selector)+").click()");}
async function fill(selector,value){
  await evaluate("(()=>{const el=document.querySelector("+JSON.stringify(selector)+");el.value="+JSON.stringify(value)+";el.dispatchEvent(new Event('input',{bubbles:true}));})()");
}
async function allRecords(){
  return evaluate("(async()=>{const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');const s=await openWorkspaceStore();try{return await s.list();}finally{s.close();}})()");
}
async function screenshot(name,clip){
  const shot=await command("Page.captureScreenshot",{format:"png",...(clip ? {clip} : {})});
  await writeFile(folder+name+".png",Buffer.from(shot.data,"base64"));
}
async function mouse(x,y,type,button="left",buttons=1){
  await command("Input.dispatchMouseEvent",{type,x,y,button,buttons,clickCount:1});
}
async function openRow(name){
  const selector=await evaluate("(()=>{const row=[...document.querySelectorAll('.workspace-item')].find(row=>row.querySelector('.workspace-go').textContent.endsWith("+JSON.stringify(name)+"));return row?'[data-record-id=\"'+row.dataset.recordId+'\"] .workspace-go':null;})()");
  assert.ok(selector);await click(selector);
}
async function upload(file){
  const {root}=await command("DOM.getDocument");
  const {nodeId}=await command("DOM.querySelector",{nodeId:root.nodeId,selector:"#workspaceImportFile"});
  await command("DOM.setFileInputFiles",{nodeId,files:[file]});
}
try{
  await command("Runtime.enable");await command("Page.enable");await command("Network.enable");await command("Log.enable");
  // This suite asserts English messages; do not inherit another suite's locale.
  await command("Page.addScriptToEvaluateOnNewDocument",{source:"localStorage.setItem('ssv-interface-language','en');"});
  await command("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  if(process.env.SSV_WORKSPACE_TEST_PHASE==="reopen"){
    const proof=JSON.parse(await readFile(folder+"proof.json","utf8"));
    await command("Page.navigate",{url:origin+"/viewer#saved="+proof.pin.id});
    await until("document.querySelector('#details')?.textContent.includes('Private surface pin')");
    assert.ok((await allRecords()).some(record=>record.id===proof.pin.id && record.latitude_deg===proof.pin.latitude_deg && record.longitude_deg_east===proof.pin.longitude_deg_east));
    assert.ok((await allRecords()).some(record=>record.id===proof.bookmark.id));
    await click("#openSavedPlaces");
    await screenshot("saved-places-panel",{x:0,y:0,width:360,height:700,scale:1});
    console.log("PASS: pins/bookmarks and exact lunar coordinates survive a complete browser process restart.");
  }else{
    await command("Page.navigate",{url:origin+"/viewer?lunar=3691&at=2026-09-01T12%3A00%3A00Z"});
    await until("document.querySelector('#details')?.textContent.includes('Mare Tranquillitatis') && document.querySelector('#placeMoonPin')?.disabled===false");
    const storageResult=await evaluate(`(async()=>{
      const {openWorkspaceStore}=await import('/assets/js/workspace-store.mjs');
      const {newRecord,exportBackup}=await import('/assets/js/workspace-model.mjs');
      const name='ssv-test-'+crypto.randomUUID(), a=await openWorkspaceStore({name}),b=await openWorkspaceStore({name});
      const record=newRecord('bookmark',{name:'Fixture',target:{kind:'body',body_id:'earth'},at_utc:null});
      let invalidations=0;b.subscribe(()=>invalidations++);
      await a.save(record);
      const edited={...record,notes:'newer local edit'};
      await b.save(edited,record);
      let conflict=false;try{await a.save({...record,notes:'stale write'},record);}catch{conflict=true;}
      const imported=await a.importJson(exportBackup([record]));
      const second=newRecord('bookmark',{name:'Second',target:{kind:'body',body_id:'mars'},at_utc:null});
      const third=newRecord('bookmark',{name:'Third',target:{kind:'body',body_id:'venus'},at_utc:null});
      const original=IDBObjectStore.prototype.add;
      let added=0, aborted=false;
      IDBObjectStore.prototype.add=function(...args){if(++added===2)throw new Error('injected write failure');return original.apply(this,args);};
      try{await a.importJson(exportBackup([second,third]));}catch{aborted=true;}finally{IDBObjectStore.prototype.add=original;}
      const after=await a.list();
      a.close();b.close();
      const reopened=await openWorkspaceStore({name});const retained=await reopened.list();
      let staleDelete=false;try{await reopened.remove(record.id,record);}catch{staleDelete=true;}
      await reopened.remove(edited.id,edited);const deleted=(await reopened.list()).length===0;
      await reopened.importJson(exportBackup(retained));const restored=(await reopened.list())[0].notes===edited.notes;
      reopened.close();
      return {conflict,imported,aborted,count:after.length,notes:retained[0].notes,invalidations,staleDelete,deleted,restored};
    })()`);
    assert.ok(storageResult.conflict && storageResult.aborted);
    assert.equal(storageResult.imported.conflicts,1);assert.equal(storageResult.count,1);assert.equal(storageResult.notes,"newer local edit");
    assert.ok(storageResult.invalidations>0);
    assert.ok(storageResult.staleDelete && storageResult.deleted && storageResult.restored);
    console.log("PASS: real IndexedDB commits/reopen, cross-connection updates, stale-edit conflict and atomic import rollback.");
    await evaluate("document.querySelector('#workspacePanel').open=true");
    await click("#saveBookmark");
    await fill("#workspaceName","QA Mare bookmark " + Date.now());await click("#saveWorkspaceItem");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Saved privately:')");
    assert.ok((await allRecords()).some(record=>record.target?.feature_id==="3691"));
    await click("#placeMoonPin");
    const rect=await evaluate("(()=>{const r=document.querySelector('#map').getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};})()");
    const x=rect.x+rect.width/2+40,y=rect.y+rect.height/2+25;
    await mouse(x,y,"mousePressed");await mouse(x,y,"mouseReleased","left",0);
    await until("document.querySelector('#workspaceEditor')?.hidden===false");
    const coordinates=await evaluate("({latitude_deg:Number(document.querySelector('#workspaceLatitude').value),longitude_deg_east:Number(document.querySelector('#workspaceLongitude').value)})");
    assert.ok(Number.isFinite(coordinates.latitude_deg));
    const stamp=Date.now().toString(), pinName="QA lunar pin "+stamp, bookmarkName="QA Earth bookmark "+stamp;
    await fill("#workspaceName",pinName);await fill("#workspaceNotes","private-note-do-not-upload <img src=x>");
    await fill("#workspaceTags","test, lunar");await click("#saveWorkspaceItem");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Saved privately:')");
    let records=await allRecords();const pin=records.find(record=>record.name===pinName);
    assert.ok(pin);assert.equal(pin.latitude_deg,coordinates.latitude_deg);assert.equal(pin.longitude_deg_east,coordinates.longitude_deg_east);
    await click('[data-record-id="'+pin.id+'"] button[aria-label^="Edit "]');
    await fill("#workspaceTags","test, lunar, edited");await click("#saveWorkspaceItem");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Saved privately:')");
    pin.tags=["test","lunar","edited"];
    pin.modified_at_utc=(await allRecords()).find(record=>record.id===pin.id).modified_at_utc;
    assert.deepEqual((await allRecords()).find(record=>record.id===pin.id),pin);
    assert.equal(await evaluate("document.querySelectorAll('#savedPlaces img').length"),0);
    await openRow(pinName);
    await until("document.querySelector('#details').textContent.includes('Private surface pin')");
    await mouse(rect.x+rect.width/2,rect.y+rect.height/2,"mousePressed");
    await mouse(rect.x+rect.width/2,rect.y+rect.height/2,"mouseReleased","left",0);
    assert.ok(await evaluate("document.querySelector('#details').textContent.includes("+JSON.stringify(pinName)+")"),"Selected pin lost an overlapping marker hit");
    await click("#showMoonLabels");
    const markerColor=await evaluate("(()=>{const c=document.querySelector('#map');return Array.from(c.getContext('2d').getImageData(Math.floor(c.width/2),Math.floor(c.height/2),1,1).data);})()");
    assert.deepEqual(markerColor.slice(0,3),[124,232,220]);
    await click("#showPersonalPins");
    await evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))");
    const hiddenColor=await evaluate("(()=>{const c=document.querySelector('#map');return Array.from(c.getContext('2d').getImageData(Math.floor(c.width/2),Math.floor(c.height/2),1,1).data);})()");
    assert.notDeepEqual(hiddenColor.slice(0,3),[124,232,220]);
    await click("#showPersonalPins");
    await evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))");
    await mouse(x,y,"mousePressed","right",2);
    await mouse(x+70,y+40,"mouseMoved","right",2);
    await mouse(x+70,y+40,"mouseReleased","right",0);
    await command("Input.dispatchKeyEvent",{type:"keyDown",key:"ArrowLeft",code:"ArrowLeft"});
    await command("Input.dispatchKeyEvent",{type:"keyUp",key:"ArrowLeft",code:"ArrowLeft"});
    await command("Input.dispatchMouseEvent",{type:"mouseWheel",x,y,deltaX:0,deltaY:-100});
    assert.deepEqual((await allRecords()).find(record=>record.id===pin.id),pin);
    await screenshot("moon-private-pin");
    await command("Page.reload");
    await until("document.querySelector('#saveBookmark')?.disabled===false && document.querySelector('#details')?.textContent.includes('Mare Tranquillitatis')");
    assert.ok((await allRecords()).some(record=>record.id===pin.id));
    await evaluate("document.querySelector('#workspacePanel').open=true");
    await fill("#objectSearch",pinName);
    await until("document.querySelector('#universalSearchResults').textContent.includes('Saved place')");
    await click("#universal-search-result-0");
    await until("document.querySelector('#details').textContent.includes('Private surface pin')");
    console.log("PASS: pointer placement, pin persistence/reload/search, cyan overlay independent of IAU labels, and camera controls leave coordinates unchanged.");
    await fill("#objectSearch","Earth");await until("document.querySelector('#universalSearchResults').textContent.includes('Earth')");
    await click("#universal-search-result-0");
    await click("#saveBookmark");await fill("#workspaceName",bookmarkName);await click("#saveWorkspaceItem");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Saved privately:')");
    const bookmark=(await allRecords()).find(record=>record.name===bookmarkName);
    assert.equal(bookmark.target.body_id,"earth");assert.equal(bookmark.at_utc,"2026-09-01T12:00:00.000Z");
    await click("#returnToNow");await openRow(bookmarkName);
    await until("document.querySelector('#toggleSimulation').textContent==='Resume' && document.querySelector('#simulationTime').textContent.includes('2026-09-01')");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Opened QA Earth bookmark')");
    console.log("PASS: body bookmark restores the saved UTC, pauses and navigates to Earth.");
    const downloads=await mkdtemp(folder+"download-");
    await command("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:downloads});
    await click("#exportWorkspace");
    const filename="ssv-saved-places-"+new Date().toISOString().slice(0,10)+".json";
    let backup;
    for(let i=0;i<70;i++){try{backup=JSON.parse(await readFile(downloads+"/"+filename,"utf8"));break;}catch{await pause(100);}}
    assert.ok(backup?.records.some(record=>record.id===pin.id));
    await upload(downloads+"/"+filename);
    await until("document.querySelector('#workspaceStatus').textContent.includes('Imported 0; unchanged')");
    const badFile=folder+"invalid.json";await writeFile(badFile,JSON.stringify({...backup,schema_version:99}));
    const before=(await allRecords()).length;await upload(badFile);
    await until("document.querySelector('#workspaceStatus').textContent.includes('Unsupported backup format/version')");
    assert.equal((await allRecords()).length,before);
    console.log("PASS: actual JSON download/import, idempotent merge and invalid-version rejection with existing records intact.");
    await command("Page.navigate",{url:origin+"/catalog?object=25544"});
    await until("document.querySelector('#name')?.textContent==='ISS (ZARYA)' && document.querySelector('#saveBookmark')?.disabled===false");
    await evaluate("document.querySelector('#workspacePanel').open=true");
    await click("#saveBookmark");await fill("#workspaceName","QA ISS bookmark "+stamp);await click("#saveWorkspaceItem");
    await until("document.querySelector('#workspaceStatus').textContent.startsWith('Saved privately:')");
    assert.ok((await allRecords()).some(record=>record.target?.catalog_id==="25544"));
    await openRow(pinName);
    await until("document.querySelector('#details')?.textContent.includes('Private surface pin')");
    assert.ok((await evaluate("location.hash")).includes(pin.id));
    console.log("PASS: catalog bookmark and shared same-origin library; private lunar navigation uses a fragment, not a coordinate-bearing request.");
    const blocking=await command("Page.addScriptToEvaluateOnNewDocument",{source:"Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true});"});
    await command("Page.reload");
    await until("document.querySelector('#workspaceStatus')?.textContent.includes('IndexedDB is unavailable')");
    await until("document.querySelector('#ephemerisProviderBadge')?.textContent.includes('offline')");
    await command("Page.removeScriptToEvaluateOnNewDocument",{identifier:blocking.identifier});
    await command("Page.reload");
    await until("document.querySelector('#saveBookmark')?.disabled===false");
    assert.ok((await allRecords()).some(record=>record.id===pin.id));
    await writeFile(folder+"proof.json",JSON.stringify({pin,bookmark}));
    assert.ok(!requests.some(request=>request.url.includes("private-note-do-not-upload") || request.postData?.includes("private-note-do-not-upload")));
    console.log("PASS: denied storage leaves astronomy usable; no private note transmitted.");
  }
  assert.deepEqual(errors,[]);assert.deepEqual(violations,[]);
  console.log("PASS: no uncaught JavaScript errors or CSP violations.");
}finally{
  await new Promise(resolve=>{socket.onclose=resolve;socket.close();});
  await fetch(debug+"/json/close/"+tab.id).catch(()=>{});
}
