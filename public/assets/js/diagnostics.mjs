import {getLanguage, onLanguageChange, supportedLanguage, t, translateMessage} from "./i18n.mjs";

const DETAIL_WRAPPERS = [
  "The approximate provider was used: {reason}",
  "Local propagation unavailable: {detail}",
  "Orbital-source refresh failed; last good cache retained: {detail}",
  "Time-aware state unavailable; the last valid state remains visible. {detail}",
  "Trajectories could not be refreshed; the last valid paths remain visible. {detail}",
  "High-precision local ephemeris was unavailable; the approximate provider was used instead. Reason: {reason}",
];

// A translation is presentation, not an amended provider record. Unknown text is
// retained verbatim; no remote translator receives diagnostics or user data.
export function diagnosticPresentation(value, locale = getLanguage(), depth = 0) {
  const original = String(value ?? "");
  locale=supportedLanguage(locale);
  if (locale === "en" || !original.trim()) return {original, translated:original, status:"original"};
  // Only explicit diagnostic wrappers may contain another translatable diagnostic.
  // Arbitrary template parameters (IDs, epochs, names) are never recursively translated.
  if (depth < 3) for (const key of DETAIL_WRAPPERS) {
    const marker=key.match(/\{(\w+)\}$/);
    const prefix=key.slice(0,-marker[0].length);
    if (!original.startsWith(prefix)) continue;
    const detail=diagnosticPresentation(original.slice(prefix.length),locale,depth+1);
    return {original, translated:t(key,{[marker[1]]:detail.translated},locale),
      status:detail.status === "translated" ? "translated" : "partial"};
  }
  const exact = translateMessage(original, locale, {isolateParameters:true});
  if (exact !== original) return {original, translated:exact, status:"translated"};
  // Providers sometimes join several authored warnings. Translate recognized
  // sentences independently without splitting decimals or rewriting unknown text.
  const parts = original.split(/(?<=[.!?])(\s+)(?=[A-Z])/);
  const rendered = parts.map((part,index) => index % 2 ? part : translateMessage(part, locale, {isolateParameters:true}));
  const translatedCount = rendered.filter((part,index) => index % 2 === 0 && part !== parts[index]).length;
  if (!translatedCount) return {original, translated:original, status:"unavailable"};
  return {original, translated:rendered.join(""),
    status:translatedCount === (parts.length+1)/2 ? "translated" : "partial"};
}
export function diagnosticNotice(status, locale = getLanguage()) {
  return status === "partial" ? t("Partial translation; unrecognized text remains in the original language.",{},locale)
    : status === "unavailable" ? t("Translation unavailable for this diagnostic; original text is shown.",{},locale)
    : t("SSV translation; original source text is available below.",{},locale);
}
const escapeHtml = value => String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export function diagnosticHtml(value) {
  return '<ssv-diagnostic data-message="'+escapeHtml(value ?? "")+'"></ssv-diagnostic>';
}
export function uiDiagnostic(element, value) {
  const source=String(value ?? "");
  let child=element.firstElementChild;
  if (element.childNodes.length !== 1 || child?.localName !== "ssv-diagnostic") {
    child=document.createElement("ssv-diagnostic");
    element.replaceChildren(child);
  }
  if (child.getAttribute("data-message") !== source) child.setAttribute("data-message",source);
}
export function uiDiagnosticList(element, values) {
  element.replaceChildren();
  for (const value of values.filter(Boolean)) {
    const child=document.createElement("ssv-diagnostic");
    child.setAttribute("data-message",String(value));
    element.append(child);
  }
}
if (typeof customElements !== "undefined" && !customElements.get("ssv-diagnostic")) {
  customElements.define("ssv-diagnostic", class extends HTMLElement {
    static observedAttributes = ["data-message"];
    connectedCallback() {
      this.dataset.i18nSkip="";
      this.unsubscribe=onLanguageChange(()=>this.render());
      this.render();
    }
    disconnectedCallback() { this.unsubscribe?.(); }
    attributeChangedCallback() { if(this.isConnected)this.render(); }
    render() {
      const presentation=diagnosticPresentation(this.getAttribute("data-message"));
      const open=this.querySelector("details")?.open || false;
      const content=document.createElement("span");
      content.className="diagnostic-translation";
      content.dir="auto"; content.textContent=presentation.translated;
      this.replaceChildren(content);
      if (presentation.status === "original") return;
      const note=document.createElement("small");
      note.className="diagnostic-notice"; note.textContent=diagnosticNotice(presentation.status);
      this.append(note);
      if (presentation.status === "unavailable") return;
      const details=document.createElement("details"),summary=document.createElement("summary"),source=document.createElement("pre");
      details.open=open; summary.textContent=t("Original diagnostic (verbatim)");
      source.dir="auto"; source.textContent=presentation.original;
      details.append(summary,source); this.append(details);
    }
  });
}
