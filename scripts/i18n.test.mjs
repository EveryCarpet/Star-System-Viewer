import "./load-test-languages.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {messages} from "../public/assets/js/ui-messages.mjs";
import {LANGUAGES,t,translateMessage,bodyName,bodySearchNames,setLanguage,supportedLanguage} from "../public/assets/js/i18n.mjs";

test("six interface languages have complete matching message parameters", () => {
  assert.deepEqual(LANGUAGES.map(l=>l.id),["en","ar","zh","fr","ru","es"]);
  for(const [key,translations] of Object.entries(messages)) {
    assert.equal(translations.length,5,key);
    const parameters=value=>[...value.matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort();
    for(const value of translations) {
      assert.ok(typeof value==="string" && value.trim(),key);
      assert.deepEqual(parameters(value),parameters(key),key);
    }
  }
});
test("English and unsupported locales fall back without inventing translations",()=>{
  assert.equal(supportedLanguage("de"),"en");
  assert.equal(t("Pause",{},"en"),"Pause");
  assert.equal(t("NASA unknown diagnostic",{},"ar"),"NASA unknown diagnostic");
  assert.equal(t("Pause",{},"xx"),"Pause");
});
test("template interpolation preserves private names and source identifiers verbatim",()=>{
  const name='Earth <script> & Name';
  assert.equal(translateMessage("Pin: "+name,"fr"),"Repère : "+name);
  assert.equal(translateMessage("Bookmark: "+name,"zh"),"书签："+name);
  assert.equal(translateMessage("  Saved privately: "+name+".  ","es"),"  Guardado en privado: "+name+".  ");
  assert.equal(translateMessage("DE440s · offline","fr"),"DE440s · hors ligne");
});
test("major-body aliases are presentation only and remain searchable across languages",async()=>{
  const original={object_id:"earth",name:"Earth",position_km:[1,2,3]};
  const before=structuredClone(original);
  await setLanguage("ar");
  assert.equal(bodyName(original.object_id,original.name),"الأرض");
  for(const alias of ["Earth","الأرض","地球","Terre","Земля","Tierra"]) assert.ok(bodySearchNames("earth","Earth").includes(alias));
  assert.equal(bodyName("mare-tranquillitatis","Mare Tranquillitatis"),"Mare Tranquillitatis");
  assert.deepEqual(original,before);
  await setLanguage("en");
});
test("Arabic changes text direction only; other languages are left to right",()=>{
  assert.equal(LANGUAGES.find(l=>l.id==="ar").direction,"rtl");
  assert.ok(LANGUAGES.filter(l=>l.id!=="ar").every(l=>l.direction==="ltr"));
});

test("React provider and failure messages preserve scientific IDs and raw diagnostics",()=>{
  assert.equal(translateMessage("DE440s | offline","fr"),"DE440s | hors ligne");
  const detail="TEME <unknown> Earth 2026-09-08T00:00:00Z";
  const key="Time-aware state unavailable; the last valid state remains visible. {detail}";
  for(const locale of LANGUAGES) {
    const result=translateMessage(key.replace("{detail}",detail),locale.id);
    assert.equal(result,t(key,{detail},locale.id));
    assert.ok(result.endsWith(detail));
  }
});

test("optional readout isolation keeps full ISO epochs separate from Arabic text",()=>{
  const epoch="2026-09-08T17:54:03Z";
  const source=`ISS | Earth-centered TEME | ${epoch} | enlarged marker`;
  assert.equal(translateMessage(source,"en",{isolateParameters:true}),source);
  const isolated=translateMessage(source,"ar",{isolateParameters:true});
  assert.ok(isolated.includes("\u2068"+epoch+"\u2069"));
  assert.ok(isolated.includes("\u2068ISS\u2069"));
  assert.equal(translateMessage(source,"ar").includes("\u2068"),false,"Default translation leaves parameters untouched");
});
