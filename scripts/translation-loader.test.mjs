import test from "node:test";
import assert from "node:assert/strict";
import {createTranslationLoader} from "../public/assets/js/translation-loader.mjs";

const resources={fr:{version:"one",url:"https://ssv.invalid/fr.one.json"}};
const payload={locale:"fr",version:"one",messages:{"Pause":"Pause","Pin: {name}":"Repère : {name}"}};
function cacheFixture(){
  const stored=new Map();
  return {stored, async match(key){return stored.get(key)?.clone();},
    async put(key,response){stored.set(key,response.clone());},
    async keys(){return [...stored.keys()].map(url=>({url}));},
    async delete(key){return stored.delete(typeof key==="string"?key:key.url);}};
}
test("English is synchronous fallback; only requested locale downloads and concurrent calls deduplicate",async()=>{
  let calls=0;
  const loader=createTranslationLoader({resources,openCache:()=>null,request:async url=>{
    calls++;assert.equal(url,resources.fr.url);return Response.json(payload);
  }});
  assert.deepEqual(await loader.load("en"),{});assert.equal(calls,0);
  const a=loader.load("fr"),b=loader.load("fr");assert.equal(a,b);
  assert.equal((await a)["Pin: {name}"],"Repère : {name}");
  assert.equal(await loader.load("fr"),await b);assert.equal(calls,1);
});
test("validated same-version cache works after reload with the network offline",async()=>{
  const cache=cacheFixture();
  const first=createTranslationLoader({resources,openCache:()=>cache,request:async()=>Response.json(payload)});
  await first.load("fr");
  let calls=0;
  const reloaded=createTranslationLoader({resources,openCache:()=>cache,request:async()=>{calls++;throw new Error("offline");}});
  assert.equal((await reloaded.load("fr")).Pause,"Pause");assert.equal(calls,0);
});
test("corrupt cache, mismatched version, and malformed placeholders cannot become translations",async()=>{
  for(const bad of [{...payload,version:"old"},{...payload,messages:{"Pin: {name}":"Nom: {wrong}"}},{...payload,messages:[]}]) {
    const cache=cacheFixture();await cache.put(resources.fr.url,Response.json(bad));
    let requests=0;
    const loader=createTranslationLoader({resources,openCache:()=>cache,request:async()=>{requests++;return Response.json(payload);}});
    assert.equal((await loader.load("fr")).Pause,"Pause");assert.equal(requests,1);
  }
  const loader=createTranslationLoader({resources,openCache:()=>null,request:async()=>Response.json({...payload,locale:"es"})});
  await assert.rejects(loader.load("fr"),/Invalid/);assert.equal(loader.get("fr"),undefined);
});
test("denied storage still permits memory switching; failed loads can be retried",async()=>{
  let fails=true;
  const loader=createTranslationLoader({resources,openCache:()=>{throw new Error("denied");},request:async()=>{
    if(fails)throw new Error("offline");return Response.json(payload);
  }});
  await assert.rejects(loader.load("fr"),/offline/);
  assert.deepEqual(loader.get("en"),{});
  fails=false;assert.equal((await loader.load("fr")).Pause,"Pause");
});
test("fetch timeout is bounded and does not poison retries",async()=>{
  let fails=true;
  const loader=createTranslationLoader({resources,openCache:()=>null,timeoutMs:5,request:(_url,{signal})=>{
    if(!fails)return Promise.resolve(Response.json(payload));
    return new Promise((_resolve,reject)=>signal.addEventListener("abort",()=>reject(new Error("aborted"))));
  }});
  await assert.rejects(loader.load("fr"),/aborted/);fails=false;
  assert.equal((await loader.load("fr")).Pause,"Pause");
});
test("cache cleanup removes only obsolete versions of this locale",async()=>{
  const cache=cacheFixture();
  for(const url of ["https://ssv.invalid/fr.old.json","https://ssv.invalid/es.old.json"])await cache.put(url,Response.json(payload));
  const loader=createTranslationLoader({resources,openCache:()=>cache,request:async()=>Response.json(payload)});
  await loader.load("fr");assert.equal(cache.stored.has("https://ssv.invalid/fr.old.json"),false);
  assert.equal(cache.stored.has("https://ssv.invalid/es.old.json"),true);
});

test("last choice wins; a failed switch keeps the current dictionary and a successful retry clears the error",async()=>{
  const original=globalThis.fetch;
  const pending=new Map();
  globalThis.fetch=url=>new Promise((resolve,reject)=>pending.set(new URL(url).pathname.split("/").pop().slice(0,2),{resolve,reject}));
  try {
    const ui=await import("../public/assets/js/i18n.mjs?switch-test");
    const {resources:actual}=await import("../public/assets/js/translation-manifest.mjs");
    const response=locale=>Response.json({locale,version:actual[locale].version,messages:{"Earth":locale==="fr"?"Terre":"Tierra"}});
    const french=ui.setLanguage("fr"),spanish=ui.setLanguage("es");
    await new Promise(resolve=>setTimeout(resolve,0));
    assert.equal(ui.getLanguage(),"en");assert.equal(ui.getLanguageLoadStatus().state,"loading");
    pending.get("es").resolve(response("es"));await spanish;
    pending.get("fr").resolve(response("fr"));await french;
    assert.equal(ui.getLanguage(),"es");assert.equal(ui.t("Earth"),"Tierra");
    const failed=ui.setLanguage("ar");await new Promise(resolve=>setTimeout(resolve,0));
    pending.get("ar").reject(new Error("offline"));await failed;
    assert.equal(ui.getLanguage(),"es");assert.equal(ui.getLanguageLoadStatus().state,"error");
    await ui.setLanguage("fr");assert.equal(ui.getLanguage(),"fr");
    assert.equal(ui.getLanguageLoadStatus().state,"idle");
    await ui.setLanguage("en");assert.equal(ui.t("Earth"),"Earth");
  } finally {globalThis.fetch=original;}
});

