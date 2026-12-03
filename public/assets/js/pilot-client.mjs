
import {uiText} from "./i18n.mjs";
// No tracking identifiers, searches, coordinates, stacks or free-text reports are sent.
let config = {public_mode:true, usage_enabled:false};
let consenting = false;
const sentAt = new Map();
const events = new Set(["viewer_open", "catalog_open", "object_selected", "share_copied", "client_error"]);
export function recordEvent(event) {
  if (!events.has(event) || !config.usage_enabled || !consenting || navigator.doNotTrack === "1" || navigator.globalPrivacyControl) return;
  const now = Date.now();
  if (now - (sentAt.get(event) ?? -Infinity) < 10000) return;
  sentAt.set(event, now);
  void fetch("/api/usage/" + event, {method:"POST", headers:{"SSV-Usage-Consent":"1"}, credentials:"omit", referrerPolicy:"no-referrer"}).catch(() => {});
}

export async function configurePilot(container, page, selection) {
  const notice = document.createElement("p");
  notice.id = "pilotNotice"; notice.setAttribute("role", "status");
  container.append(notice);
  try {
    const response = await fetch("/api/app-config");
    if (!response.ok) throw new Error("config unavailable");
    config = await response.json();
    uiText(notice, config.desktop_mode
      ? config.satellite_overlay_enabled
        ? "Desktop family test. Planets and fixed-epoch Moon/asteroid references work offline. Enable satellites to request public CelesTrak CSV/OMM data; two-hour caching and source-epoch limits apply. Saved places remain private in this application's local profile."
        : "Desktop offline prototype. No astronomy downloads or remote refreshes. Supplemental objects require an imported cache; saved places stay in this application's local profile."
      : config.public_mode
      ? (page === "viewer"
        ? "Read-only public pilot. The host refreshes data. Major-body states update every 5 seconds while visible; other objects retain their stated epochs. Satellite inspection is in the public catalog."
        : "Read-only public pilot. The host refreshes catalog records and orbital elements. Inspection calculates locally from the last successful cache; unavailable positions remain absent.")
      : "Local owner mode. Use search to center a body or official Moon feature; ordinary selection keeps its screen position.");
  } catch {
    uiText(notice, "Server configuration unavailable. Remote refresh controls are disabled; reload to retry.");
  }
  const links = document.createElement("nav");
  links.setAttribute("aria-label", "Project information");
  for (const [title, href] of [["About", "/about"], ["Credits", "/about#credits"], ["Report a bug", "/about#report-bug"]]) {
    const link = document.createElement("a");
    uiText(link, title); link.href = href; link.target = "_blank"; link.rel = "noopener noreferrer";
    if (links.childNodes.length) links.append(" | ");
    links.append(link);
  }
  container.append(links);
  const help = document.createElement("details"), summary = document.createElement("summary");
  uiText(summary, "Privacy");
  help.append(summary);
  const privacy = document.createElement("p");
  uiText(privacy, config.desktop_mode
    ? "No advertising or usage analytics. A temporary local session cookie protects this application's loopback server. Saved places and preferences stay in the private desktop profile; no account or cloud upload is required."
    : "No advertising, cookies or visitor identifiers. Optional usage counts store only event type and UTC day in a rolling 30-day window, cleaned hourly while running and at startup; no search text or location. Hosting infrastructure still receives network requests and may retain connection logs. Opt-in resets when this page is closed or reloaded.");
  help.append(privacy);
  if (config.usage_enabled) {
    const label=document.createElement("label"), check=document.createElement("input");
    check.type="checkbox"; check.id="usageConsent";
    label.style.display="flex"; label.style.alignItems="baseline"; label.style.gap="8px";
    check.disabled=navigator.doNotTrack === "1" || Boolean(navigator.globalPrivacyControl);
    label.dataset.i18n="";
    label.append(check, " Allow anonymous daily event counts on this page (optional)");
    check.addEventListener("change", () => {consenting=check.checked; if(consenting) recordEvent(page+"_open");});
    help.append(label);
  }
  container.append(help);
  const button=document.createElement("button"), output=document.createElement("input"), result=document.createElement("p");
  button.type="button"; button.id="shareSelection"; uiText(button, "Share selected object");
  output.id="shareUrl"; output.readOnly=true; output.hidden=true; output.style.width="100%"; output.style.boxSizing="border-box"; output.setAttribute("aria-label","Shareable object URL");
  result.id="shareStatus"; result.setAttribute("role","status");
  button.addEventListener("click", async () => {
    try {
      output.value=selection(); output.hidden=false;
      try {await navigator.clipboard.writeText(output.value); uiText(result, "Link copied. Anyone with it can open this selection and UTC.");}
      catch {output.focus(); output.select(); uiText(result, "Clipboard unavailable. The link is selected for manual copying.");}
      recordEvent("share_copied");
    } catch(error) {uiText(result, error.message);}
  });
  container.append(button,output,result);
  window.addEventListener("error",()=>recordEvent("client_error"));
  window.addEventListener("unhandledrejection",()=>recordEvent("client_error"));
  return config;
}
