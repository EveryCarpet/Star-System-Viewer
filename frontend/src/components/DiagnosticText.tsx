import {diagnosticNotice, diagnosticPresentation} from "../../../public/assets/js/diagnostics.mjs";
import {t} from "../../../public/assets/js/i18n.mjs";
import {useSyncExternalStore} from "react";
import {getLanguage, onLanguageChange} from "../../../public/assets/js/i18n.mjs";

export function DiagnosticText({text}: {text: string | null | undefined}) {
  const language=useSyncExternalStore(onLanguageChange,getLanguage,getLanguage);
  const message=diagnosticPresentation(text ?? "",language);
  return <div className="diagnostic-message" data-i18n-skip>
    <span className="diagnostic-translation" dir="auto">{message.translated}</span>
    {message.status !== "original" && <small className="diagnostic-notice">{diagnosticNotice(message.status)}</small>}
    {message.status !== "original" && message.status !== "unavailable" && <details>
      <summary>{t("Original diagnostic (verbatim)")}</summary>
      <pre dir="auto">{message.original}</pre>
    </details>}
  </div>;
}
