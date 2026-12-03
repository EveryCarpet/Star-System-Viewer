// Loopback-only release smoke check. Use a restored PUBLIC-MODE database, never owner mode.
// No source refresh occurs; denied mutation checks run only after public mode is verified.
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import {request} from "node:http";
import {fileURLToPath} from "node:url";
import path from "node:path";

const root=fileURLToPath(new URL("../",import.meta.url));
const origin=new URL(process.env.SSV_PILOT_ORIGIN || "http://127.0.0.1:8002");
assert.ok(origin.protocol==="http:" && ["127.0.0.1","localhost"].includes(origin.hostname)
  && origin.pathname==="/" && !origin.username && !origin.password && !origin.search && !origin.hash,
  "This rehearsal only accepts a loopback HTTP origin.");
const python=process.env.SSV_RELEASE_PYTHON || path.join(root,"backend/.venv",
  process.platform==="win32"?"Scripts/python.exe":"bin/python");
const preflight=spawnSync(python,["-m","app.release_checks"],{
  cwd:root,encoding:"utf8",windowsHide:true,timeout:30000,
  env:{...process.env,PYTHONPATH:path.join(root,"backend")},
});
assert.equal(preflight.status,0,preflight.error?.message || preflight.stderr || preflight.stdout);
const assetReport=JSON.parse(preflight.stdout);
const evidence={origin:origin.origin,checked_at_utc:new Date().toISOString(),checks:[]};

async function check(route,status=200,options={}) {
  const response=await fetch(new URL(route,origin),{...options,signal:AbortSignal.timeout(30000)});
  assert.equal(response.status,status,route);
  evidence.checks.push({path:route,status:response.status});
  return response;
}
const config=await (await check("/api/app-config")).json();
assert.equal(config.public_mode,true,"Stop: this is not the isolated public-mode test server.");
for(const route of ["/health","/ready","/viewer","/catalog","/about"]) {
  const response=await check(route);
  assert.ok(response.headers.get("content-security-policy"),route);
  assert.equal(response.headers.get("x-content-type-options"),"nosniff");
}
for(const [asset,entry] of Object.entries(assetReport.assets)) {
  const response=await check("/assets/"+asset);
  const bytes=Buffer.from(await response.arrayBuffer());
  assert.equal(createHash("sha256").update(bytes).digest("hex"),entry.sha256,asset);
  if(asset.startsWith("js/locales/"))
    assert.ok(response.headers.get("content-type").includes("application/json"));
}
for(const route of ["/api/sync","/api/public-catalog/sync","/api/public-catalog/25544/sync-orbit"])
  await check(route,403,{method:"POST"});
for(const route of ["/api/satellites","/api/satellites/orbit-tracks","/api/small-bodies"])
  await check(route,403);
for(const route of ["/docs","/assets/moon/source/absent.tif"])await check(route,404);

// Fetch can replace Host. Use a raw HTTP request to actually test TrustedHostMiddleware.
const hostStatus=await new Promise((resolve,reject)=>{
  const connection=request(new URL("/health",origin),{headers:{host:"untrusted.invalid"}},response=>{
    response.resume(); resolve(response.statusCode);
  });
  connection.setTimeout(10000,()=>connection.destroy(new Error("Host-header check timed out")));
  connection.on("error",reject);connection.end();
});
assert.equal(hostStatus,400);
evidence.checks.push({path:"/health (untrusted Host)",status:hostStatus});

const simulation=await (await check("/api/simulation/state?at_utc=2026-09-01T12%3A00%3A00Z")).json();
assert.equal(simulation.provider_id,"nasa-jpl-approximate-offline",
  "Public mode must retain the approximate provider; DE440s is development-only.");
evidence.provider={id:simulation.provider_id,model:simulation.model_id,fallback_reason:simulation.fallback_reason};

// A prepared ISS cache is required, as in pilot-browser.test.mjs. No download is attempted.
const satellite=await (await check("/api/public-catalog/25544/state")).json();
assert.ok(satellite.source_epoch_utc,"Prepare a lawful public ISS OMM cache before running this rehearsal.");
const historical=await (await check("/api/public-catalog/25544/state?at_utc="
  +encodeURIComponent(satellite.source_epoch_utc))).json();
assert.equal(historical.availability,"propagated");
assert.ok(historical.position_km);
if(Math.abs(Date.parse(satellite.requested_utc)-Date.parse(satellite.source_epoch_utc))>7*86400000) {
  assert.equal(satellite.availability,"unavailable");
  assert.equal(satellite.position_km,null);
}
evidence.satellite={source_epoch_utc:satellite.source_epoch_utc,
  historical:historical.availability,current:satellite.availability,current_position:satellite.position_km};
console.log(JSON.stringify(evidence,null,2));
console.log("PASS: "+evidence.checks.length+" HTTP checks; "+assetReport.asset_count+" served-asset hashes match.");
