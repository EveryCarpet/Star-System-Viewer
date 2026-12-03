
import {uiText, installLanguages} from "../js/i18n.mjs";
import {uiDiagnostic, uiDiagnosticList} from "../js/diagnostics.mjs";
import { createOrbitView } from "./orbit-view.mjs";
import {configurePilot, recordEvent} from "../js/pilot-client.mjs";
import {readShareLink, makeShareLink} from "../js/share-links.mjs";
import {describeCatalogCoverage, describeOrbitData} from "../js/data-status.mjs";
import {createSavedPlaces} from "../js/saved-places.mjs";
let pilot = {public_mode:true};
const $ = id => document.getElementById(id);
installLanguages(document.querySelector("header"));
const orbitView = createOrbitView($("orbit-view"));
let offset=0, total=0, selected=null, snapshot=null, searchController=null, inspectionController=null, debounce;
let inspectionSequence=0;
const savedPlaces = createSavedPlaces($("savedPlaces"), {
  getBookmark: () => {
    if (!snapshot) throw new Error("Select a loaded catalog record first. A missing orbit does not prevent bookmarking its record.");
    return {name:snapshot.record.name,target:{kind:"catalog",catalog_id:snapshot.record.catalog_id},at_utc:new Date(snapshot.requested_utc).toISOString()};
  },
  navigate: async record => {
    if (record.kind === "bookmark" && record.target.kind === "catalog") {
      if (record.at_utc) $("epoch").value = record.at_utc.slice(0,19);
      await select(record.target.catalog_id);
    } else {
      // Fragments stay in the browser: private locations never enter request URLs.
      location.assign("/viewer#saved=" + encodeURIComponent(record.id));
    }
  },
});
const utcInput = date => date.toISOString().slice(0,19);
$("epoch").value=utcInput(new Date());
async function api(path, options={}) {
  const response=await fetch("/api/public-catalog"+path,options);
  const data=await response.json();
  if(!response.ok) throw new Error(typeof data.detail==="string" ? data.detail : `Request failed: HTTP ${response.status}`);
  return data;
}
async function status() {
  const data=await api("/status");
  const d=data.catalog_download;
  uiText($("status"), `${describeCatalogCoverage(data)} Last catalog ingestion: ${d.ingested_at_utc || "never"}. Next upstream check allowed: ${d.next_attempt_at_utc || "now"}. ${d.error || ""}`);
  return data;
}
async function search() {
  searchController?.abort(); searchController=new AbortController();
  const params=new URLSearchParams({q:$("query").value, center:$("center").value,limit:"50",offset:String(offset)});
  for(const [id,key] of [["kind","object_type"],["activity","activity"],["owner","owner"]]) if($(id).value) params.set(key,$(id).value.trim());
  if($("unavailable").checked) params.set("unavailable","true");
  if($("include-decayed").checked) params.set("include_decayed","true");
  try {
    const data=await api("?"+params,{signal:searchController.signal});
    total=data.total; uiText($("count"), `${total.toLocaleString()} matches. ${total ? offset+1 : 0}-${Math.min(total,offset+50)} shown.`);
    $("results").replaceChildren();
    for(const record of data.records) {
      const button=document.createElement("button"), title=document.createElement("strong"), sub=document.createElement("small");
      title.textContent=record.name;
      uiText(sub, `#${record.catalog_id} | ${record.object_type.replaceAll("_"," ")} | ${record.activity.replaceAll("_"," ")} | ${record.owner_code || "owner unknown"}`);
      button.append(title,sub); button.dataset.catalogId=record.catalog_id; button.setAttribute("aria-pressed",String(record.catalog_id===selected));
      button.addEventListener("click",()=>select(record.catalog_id));
      $("results").append(button);
    }
    if(!total) uiText($("results"), pilot.public_mode ? "No matching cached records. Broaden your filters; the host manages catalog updates." : "No matching cached records. Sync the catalog if this is your first visit, or broaden your filters.");
    $("previous").disabled=offset===0; $("next").disabled=offset+50>=total;
  } catch(error) { if(error.name!=="AbortError") uiText($("count"), "Local catalog search failed: "+error.message); }
}
function field(label,value,diagnostic=false) {
  const dt=document.createElement("dt"),dd=document.createElement("dd");
  uiText(dt, label);
  if(diagnostic) uiDiagnostic(dd,value ?? "Unavailable / not supplied");
  else if(value == null) uiText(dd,"Unavailable / not supplied");
  else dd.textContent=value;
  $("metadata").append(dt,dd);
}
function render(data) {
  snapshot=data; const r=data.record;
  $("name").textContent=r.name; uiText($("summary"), `Catalog ${r.catalog_id} | ${r.object_type} | ${r.activity} | Owner ${r.owner_code || "unknown"}`);
  $("raw").textContent=JSON.stringify(r.raw_fields,null,2);
  $("load-orbit").disabled=pilot.public_mode || r.orbit_center!=="EA" || r.orbit_type!=="ORB" || r.activity==="decayed" || ["NEA","NIE","NCE"].includes(r.data_status_code);
  $("source-epoch").disabled=!data.source_epoch_utc;
  $("evaluate").disabled=false; $("now").disabled=false;
  uiDiagnosticList($("message"), [describeOrbitData(data), data.reason || "", ...data.warnings]);
  $("metadata").replaceChildren();
  field("Provider",data.provider_id); field("Method",data.method);
  field("Position availability",data.availability);
  field("Inspection UTC",data.requested_utc);
  field("Element epoch (UTC)",data.source_epoch_utc);
  field("Catalog source update",data.catalog_source.source_updated_at_utc);
  field("Catalog ingestion (UTC)",data.catalog_source.ingested_at_utc);
  field("Orbital source update",data.orbit_source.source_updated_at_utc);
  field("Orbital ingestion (UTC)",data.orbit_source.ingested_at_utc);
  field("Orbital source URL",data.orbit_source.source_url);
  field("Frame / origin",data.reference_frame ? data.reference_frame+" / "+data.origin : "Not applicable; catalog center: "+(r.orbit_center || "unknown"));
  field("Position X, Y, Z (km)",data.position_km?.map(v=>v.toFixed(3)).join(", "));
  field("Velocity X, Y, Z (km/s)",data.velocity_km_s?.map(v=>v.toFixed(6)).join(", "));
  field("Earth-center distance (km)",data.position_km ? Math.hypot(...data.position_km).toFixed(1) : null);
  field("Precision",data.precision,true);
  field("Last orbital fetch error",data.orbit_source.error || "None recorded",true);
  uiText($("view-description"), data.position_km ? `Path: ${data.track_position_km.length} sampled positions over approximately one period from the inspection UTC. It is an Earth-centered orbit trajectory, not a ground track. Earth is a spherical WGS-72 radius reference (${data.earth_reference_radius_km} km); no terrain or geographical orientation.` : "No marker or path is drawn for an unavailable position.");
  orbitView.setSnapshot(data);
}
async function inspect() {
  if(!selected) return;
  inspectionController?.abort(); inspectionController=new AbortController();
  const sequence=++inspectionSequence;
  uiText($("message"), "Evaluating cached elements locally...");
  try {
    const epoch=new Date($("epoch").value+"Z");
    if(!Number.isFinite(epoch.getTime())) throw new Error("Enter a valid UTC timestamp.");
    const data=await api("/"+selected+"/state?at_utc="+encodeURIComponent(epoch.toISOString()),{signal:inspectionController.signal});
    if(sequence===inspectionSequence) render(data);
  } catch(error) {
    if(error.name!=="AbortError") { uiDiagnostic($("message"), "Inspection failed: "+error.message); orbitView.setSnapshot(null); }
  }
}
function select(id) {
  recordEvent("object_selected");
  selected=id; snapshot=null; orbitView.setSnapshot(null); orbitView.reset();
  $("name").textContent="Catalog "+id;
  uiText($("summary"), "Loading this catalog record...");
  $("raw").textContent="Loading...";
  uiText($("view-description"), "No computed position yet.");
  $("metadata").replaceChildren(); $("source-epoch").disabled=true; $("load-orbit").disabled=true;
  for(const button of $("results").querySelectorAll("button")) button.setAttribute("aria-pressed",String(button.dataset.catalogId===id));
  return inspect();
}
$("filters").addEventListener("submit",e=>e.preventDefault());
for(const id of ["query","owner","kind","activity","center","unavailable","include-decayed"]) $(id).addEventListener("input",()=>{
  clearTimeout(debounce); offset=0; debounce=setTimeout(search,180);
});
$("previous").addEventListener("click",()=>{offset=Math.max(0,offset-50);search();});
$("next").addEventListener("click",()=>{offset+=50;search();});
$("sync").addEventListener("click",async()=>{
  $("sync").disabled=true; uiText($("status"), "Refreshing the public catalog if permitted; the previous local snapshot remains available...");
  try {await api("/sync",{method:"POST"}); await status(); await search();}
  catch(error) {uiText($("status"), "Catalog sync failed: "+error.message);}
  finally {$("sync").disabled=false;}
});
$("load-orbit").addEventListener("click",async()=>{
  const id=selected; $("load-orbit").disabled=true; uiText($("message"), "Checking the public orbital cache...");
  try {
    const result=await api("/"+id+"/sync-orbit",{method:"POST"});
    if(id===selected) { await inspect(); const notice=document.createElement("div"); uiDiagnostic(notice,result.message); $("message").append(notice); }
    await status();
  } catch(error) {if(id===selected) {uiDiagnostic($("message"), error.message); $("load-orbit").disabled=false;}}
});
$("time-form").addEventListener("submit",e=>{e.preventDefault();inspect();});
$("now").addEventListener("click",()=>{$("epoch").value=utcInput(new Date());inspect();});
$("source-epoch").addEventListener("click",()=>{if(snapshot?.source_epoch_utc){$("epoch").value=utcInput(new Date(snapshot.source_epoch_utc));inspect();}});
$("reset").addEventListener("click",()=>orbitView.reset());
// Catalog-only refresh while this page is open and visible; remote cooldowns live in SQLite.
setInterval(async()=>{
  if(document.hidden || pilot.public_mode) return;
  try {
    const cached=await status(), d=cached.catalog_download;
    if(cached.catalog_count && new Date(d.next_attempt_at_utc).getTime()<=Date.now()) $("sync").click();
  } catch { /* The existing visible snapshot remains usable while the API is offline. */ }
},60*60*1000);
async function boot() {
  pilot=await configurePilot($("pilotHelp"), "catalog", () => makeShareLink(location.origin,
    {object:selected,atUtc:new Date($("epoch").value+"Z").toISOString()},"catalog"));
  $("sync").disabled=pilot.public_mode;
  if (pilot.public_mode) {
    uiText($("sync"), "Host-managed catalog");
    uiText($("load-orbit"), "Host-managed orbital cache");
  }
  let shared={};
  try {
    shared=readShareLink(location.search,"catalog");
    if(shared.atUtc) $("epoch").value=utcInput(new Date(shared.atUtc));
    if(shared.object) {$("query").value=shared.object;$("center").value="";$("include-decayed").checked=true;}
  } catch(error) {uiText($("shareStatus"), error.message);}
  await status().catch(error=>{uiText($("status"), "Cannot read the local cache: "+error.message);});
  await search();
  if(shared.object) await select(shared.object);
}
boot().catch(error=>{uiText($("status"), "Catalog startup failed: "+error.message);});
