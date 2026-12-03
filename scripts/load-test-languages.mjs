import {readFile} from "node:fs/promises";
import {loadLanguage} from "../public/assets/js/i18n.mjs";

// Explicit test-only fixture loading, never an eager import in either viewer.
const originalFetch=globalThis.fetch;
globalThis.fetch=async (url,options)=>{
  if(String(url).startsWith("file:")) return new Response(await readFile(new URL(url)));
  return originalFetch(url,options);
};
try {for(const locale of ["ar","zh","fr","ru","es"]) await loadLanguage(locale);}
finally {globalThis.fetch=originalFetch;}
