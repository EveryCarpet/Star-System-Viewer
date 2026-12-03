export const TRANSLATION_CACHE = "ssv-ui-translations-v1";

// Cache only versioned public dictionaries, never source records, drafts or notes.
export function createTranslationLoader({resources, request=(...args)=>fetch(...args),
  openCache=()=>globalThis.caches?.open(TRANSLATION_CACHE), timeoutMs=8000}) {
  const dictionaries=new Map([["en",Object.freeze({})]]), pending=new Map();
  function validate(value,locale) {
    if(value?.locale!==locale || value?.version!==resources[locale]?.version
      || !value.messages || typeof value.messages!=="object" || Array.isArray(value.messages))
      throw new Error("Invalid translation asset");
    const entries=Object.entries(value.messages);
    if(!entries.length || entries.length>2000 || entries.some(([key,text])=>
      key.length>16000 || typeof text!=="string" || !text || text.length>16000))
      throw new Error("Invalid translation messages");
    for(const [key,text] of entries){
      const parameters=s=>[...s.matchAll(/\{(\w+)\}/g)].map(match=>match[1]).sort().join(",");
      if(parameters(key)!==parameters(text)) throw new Error("Invalid translation parameters");
    }
    return Object.freeze(Object.fromEntries(entries));
  }
  async function read(locale) {
    const resource=resources[locale];
    if(!resource) throw new Error("Unsupported translation language");
    let cache;
    try {
      cache=await openCache();
      const hit=await cache?.match(resource.url);
      if(hit) {
        try {return validate(await hit.json(),locale);}
        catch {await cache.delete(resource.url);}
      }
    } catch {cache=null;}
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),timeoutMs);
    try {
      const response=await request(resource.url,{signal:controller.signal,cache:"no-cache"});
      if(!response.ok) throw new Error("Translation request failed: "+response.status);
      const value=await response.json(), dictionary=validate(value,locale);
      try {
        await cache?.put(resource.url,new Response(JSON.stringify(value),{headers:{"Content-Type":"application/json"}}));
        // Bound persistence to one version per language on this origin.
        for(const key of await cache?.keys() || []) {
          if(key.url!==resource.url && new URL(key.url).pathname.split("/").pop()?.startsWith(locale+"."))
            await cache.delete(key);
        }
      } catch { /* Denied/full storage must not prevent in-memory language changes. */ }
      return dictionary;
    } finally {clearTimeout(timeout);}
  }
  return {
    get:locale=>dictionaries.get(locale),
    load(locale){
      if(dictionaries.has(locale)) return Promise.resolve(dictionaries.get(locale));
      if(!pending.has(locale)) pending.set(locale,read(locale).then(dictionary=>{
        dictionaries.set(locale,dictionary);return dictionary;
      }).finally(()=>pending.delete(locale)));
      return pending.get(locale);
    },
  };
}

