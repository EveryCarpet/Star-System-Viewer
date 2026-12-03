import {resources, templateKeys, bodyAliases} from "./translation-manifest.mjs";
import {createTranslationLoader} from "./translation-loader.mjs";

export const LANGUAGES = Object.freeze([
  {id:"en",name:"English",direction:"ltr"},
  {id:"ar",name:"العربية",direction:"rtl"},
  {id:"zh",name:"中文（简体）",direction:"ltr"},
  {id:"fr",name:"Français",direction:"ltr"},
  {id:"ru",name:"Русский",direction:"ltr"},
  {id:"es",name:"Español",direction:"ltr"},
]);
export const LANGUAGE_STORAGE_KEY = "ssv-interface-language";
export function supportedLanguage(value) {
  return LANGUAGES.some(language => language.id === value) ? value : "en";
}
const loader=createTranslationLoader({resources});
let language = "en", preference = "en", initialized=false, switchSequence=0;
try { preference = supportedLanguage(globalThis.localStorage?.getItem(LANGUAGE_STORAGE_KEY)); } catch { /* In-memory switching still works when storage is blocked. */ }
export const loadLanguage = locale => loader.load(supportedLanguage(locale));
export function getLanguage() { return language; }
export function t(key, parameters = {}, locale = language) {
  const dictionary=loader.get(supportedLanguage(locale));
  const translated = dictionary && Object.hasOwn(dictionary,key) ? dictionary[key] : key;
  return translated.replace(/\{([a-zA-Z][a-zA-Z0-9_]*)\}/g,(token,name) =>
    Object.hasOwn(parameters,name) ? String(parameters[name]) : token);
}
// Exact, authored message templates only. Captured values are never translated.
const templates = templateKeys.map(key => {
  const names = [];
  const source = key.split(/(\{\w+\})/g).map(part => {
    if (/^\{\w+\}$/.test(part)) { names.push(part.slice(1,-1)); return "([\\s\\S]*?)"; }
    return part.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  }).join("");
  return {key,names,pattern:new RegExp("^"+source+"$")};
});
export function translateMessage(value, locale = language, {isolateParameters = false} = {}) {
  const raw = String(value);
  const leading = raw.match(/^\s*/)[0], trailing = raw.match(/\s*$/)[0];
  const text = raw.trim();
  if (!text) return raw;
  const messages=loader.get(supportedLanguage(locale)) || {};
  if (Object.hasOwn(messages,text)) return leading + t(text,{},locale) + trailing;
  const normalized = text.replace(/\s+/g," ");
  if (Object.hasOwn(messages,normalized)) return leading + t(normalized,{},locale) + trailing;
  for (const {key,names,pattern} of templates) {
    const match = text.match(pattern);
    if (match) {
      // Presentation-only bidi isolation keeps ISO epochs and IDs intact beside RTL text.
      // Do not add these control characters to stored scientific or user records.
      const parameters = Object.fromEntries(names.map((name,index) => [name,
        isolateParameters && supportedLanguage(locale) === "ar"
          ? "\u2068" + match[index+1] + "\u2069" : match[index+1]]));
      return leading + t(key,parameters,locale) + trailing;
    }
  }
  return raw;
}
const BODY_NAMES = Object.freeze({sun:"Sun",mercury:"Mercury",venus:"Venus",earth:"Earth",moon:"Moon",mars:"Mars",jupiter:"Jupiter",saturn:"Saturn",uranus:"Uranus",neptune:"Neptune"});
export function bodyName(id, original) { return BODY_NAMES[id] ? t(BODY_NAMES[id]) : original; }
export function bodySearchNames(id, original) {
  const key = BODY_NAMES[id];
  return key ? [original,...bodyAliases[key]].join(" ") : original;
}

const listeners = new Set();
const textSources = new WeakMap();
export function onLanguageChange(listener) { listeners.add(listener); return () => listeners.delete(listener); }
const loadListeners = new Set();
let loadStatus=Object.freeze({state:"idle",requested:"en"});
export function getLanguageLoadStatus() {return loadStatus;}
export function onLanguageLoadChange(listener) {loadListeners.add(listener);return ()=>loadListeners.delete(listener);}
function updateLoadStatus(state,requested) {
  loadStatus=Object.freeze({state,requested});
  for(const listener of loadListeners) listener();
}
export function languageLoadMessage() {
  const name=LANGUAGES.find(item=>item.id===loadStatus.requested).name;
  return loadStatus.state==="loading" ? t("Loading {language}...",{language:name})
    : loadStatus.state==="error" ? t("Could not load {language}; keeping {current}. Try again.",{language:name,current:LANGUAGES.find(item=>item.id===language).name})
    : "";
}
export async function setLanguage(value) {
  initialized=true;
  const requested=supportedLanguage(value), sequence=++switchSequence;
  if(!loader.get(requested)) updateLoadStatus("loading",requested);
  try {await loadLanguage(requested);}
  catch {
    if(sequence===switchSequence) updateLoadStatus("error",requested);
    return language;
  }
  // A slow earlier response must not overwrite the user's newer choice.
  if(sequence!==switchSequence) return language;
  language=requested;
  try { globalThis.localStorage?.setItem(LANGUAGE_STORAGE_KEY,language); } catch { /* Preference persistence is optional; annotation storage is separate. */ }
  if (typeof document !== "undefined") {
    document.documentElement.lang = language;
    document.documentElement.dir = LANGUAGES.find(item=>item.id===language).direction;
  }
  for (const listener of listeners) listener(language);
  updateLoadStatus("idle",requested);
  return language;
}
export function initializeLanguage() {
  return initialized ? Promise.resolve(language) : setLanguage(preference);
}

// Only explicitly marked application text participates. User fields, source values,
// canvas pixels and arbitrary DOM subtrees are not scanned for English replacements.
export function installLanguages(mount) {
  const control = document.createElement("div");
  control.className = "language-control";
  const label = document.createElement("label"), title = document.createElement("span"), select = document.createElement("select");
  title.dataset.i18n = ""; title.textContent = "Language";
  select.id = "interfaceLanguage";
  select.setAttribute("aria-label","Language"); select.dataset.i18nAttrs = "aria-label";
  for (const item of LANGUAGES) {
    const option = document.createElement("option");
    option.value=item.id; option.textContent=item.name; option.lang=item.id; option.dir=item.direction;
    select.append(option);
  }
  label.append(title,select);
  const note = document.createElement("p");
  note.dataset.i18n = ""; note.className="language-note";
  note.textContent = "Known diagnostic translations retain their original text. Official names and your notes remain unchanged. Human language review is pending.";
  control.append(label,note); mount.prepend(control);
  const status=document.createElement("p"), retry=document.createElement("button");
  status.setAttribute("role","status"); status.className="language-load-status";
  retry.type="button"; retry.textContent="Retry language"; retry.dataset.i18n="";
  retry.addEventListener("click",()=>void setLanguage(loadStatus.requested));
  control.append(status,retry);
  const updateStatus=()=>{
    status.textContent=languageLoadMessage();
    retry.hidden=loadStatus.state!=="error";
    select.value=language;
    select.setAttribute("aria-busy",String(loadStatus.state==="loading"));
  };
  const removeStatusListener=onLanguageLoadChange(updateStatus);
  updateStatus();
  const sources = textSources, attributeSources = new WeakMap();
  function updateNode(node) {
    const saved = sources.get(node);
    const source = saved && node.data === saved.rendered ? saved.source : node.data;
    const rendered = translateMessage(source);
    sources.set(node,{source,rendered});
    if (node.data !== rendered) node.data=rendered;
  }
  function updateElement(element) {
    if (!(element instanceof Element) || element.closest("[data-i18n-skip]")) return;
    if (element.hasAttribute("data-i18n") && !element.closest("[data-i18n-skip]")) {
      for (const node of element.childNodes) if (node.nodeType === Node.TEXT_NODE) updateNode(node);
    }
    const saved = attributeSources.get(element) || {};
    for (const name of (element.dataset.i18nAttrs || "").split(" ").filter(Boolean)) {
      if (!["title","placeholder","aria-label"].includes(name)) continue;
      const value = element.getAttribute(name) || "";
      const source = saved[name] && value === saved[name].rendered ? saved[name].source : value;
      const rendered = translateMessage(source);
      saved[name]={source,rendered};
      if (value !== rendered) element.setAttribute(name,rendered);
    }
    attributeSources.set(element,saved);
  }
  function updateTree(root) {
    updateElement(root);
    if (root.querySelectorAll) for (const element of root.querySelectorAll("[data-i18n],[data-i18n-attrs]")) updateElement(element);
  }
  const observer = new MutationObserver(records => {
    const elements = new Set();
    for (const record of records) {
      if (record.type === "characterData") elements.add(record.target.parentElement);
      else if (record.type === "attributes") elements.add(record.target);
      else {
        elements.add(record.target);
        for (const added of record.addedNodes) if (added.nodeType === Node.ELEMENT_NODE) updateTree(added);
      }
    }
    for (const element of elements) updateElement(element);
  });
  observer.observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,
    attributeFilter:["data-i18n","data-i18n-attrs","title","placeholder","aria-label"]});
  const refresh = () => {select.value=language;updateTree(document.body);};
  onLanguageChange(refresh);
  select.addEventListener("change",()=>setLanguage(select.value));
  void initializeLanguage();
  return {refresh,disconnect:()=>{observer.disconnect();listeners.delete(refresh);removeStatusListener();}};
}

// Bind a display message, never an input value or a scientific/source record.
export function uiText(element, value) {
  if (!element.hasAttribute("data-i18n")) element.dataset.i18n="";
  const source = String(value), rendered = translateMessage(source);
  if (element.textContent !== rendered) element.textContent=rendered;
  if (element.firstChild?.nodeType === 3) textSources.set(element.firstChild,{source,rendered});
}
