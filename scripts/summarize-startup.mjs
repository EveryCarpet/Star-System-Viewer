import {readFile,writeFile} from "node:fs/promises";
const runs={};
for(const stage of ["before","after"]){
 const data=JSON.parse(await readFile(new URL("../frontend/node_modules/.cache/startup/"+stage+".json",import.meta.url),"utf8"));
 runs[stage]={profile:data.profile,browser:data.browser.Browser,samples:data.samples.map(({resources,errors,...sample})=>({
   ...sample,exceptionCount:errors.length,
   javascriptAndLocaleBytes:resources.filter(r=>r.type==="Script"||/\/(ar|zh|fr|ru|es)\.[^/]+\.json/.test(r.url)).reduce((sum,r)=>sum+r.bytes,0),
 }))};
}
await writeFile(new URL("../docs/performance/startup-loading-results.json",import.meta.url),JSON.stringify({
 measuredOn:"2026-09-15",description:"Cold browser, warm local services; bytes sampled at the first data-backed scene, not full lunar readiness.",runs
},null,2)+"\n");
console.log("Recorded compact before/after samples without cached data or private records.");

