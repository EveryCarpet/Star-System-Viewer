import {useSyncExternalStore} from "react";
import {LANGUAGES, setLanguage, t, getLanguageLoadStatus, onLanguageLoadChange, languageLoadMessage} from "../../../public/assets/js/i18n.mjs";
import {useLanguage} from "../hooks/useLanguage";

export function LanguageSelector() {
  const language = useLanguage();
  const loading=useSyncExternalStore(onLanguageLoadChange,getLanguageLoadStatus,getLanguageLoadStatus);
  return <section className="react-language-control" aria-label={t("Language")}>
    <label htmlFor="interfaceLanguage">{t("Language")}</label>
    <select id="interfaceLanguage" value={language} aria-busy={loading.state==="loading"} onChange={event => void setLanguage(event.target.value)}>
      {LANGUAGES.map(item => <option key={item.id} value={item.id} lang={item.id} dir={item.direction}>{item.name}</option>)}
    </select>
    <p className="language-load-status" role="status">{languageLoadMessage()}</p>
    {loading.state==="error" && <button type="button" onClick={()=>void setLanguage(loading.requested)}>{t("Retry language")}</button>}
    <p>{t("Known diagnostic translations retain their original text. Official names and your notes remain unchanged. Human language review is pending.")}</p>
  </section>;
}
