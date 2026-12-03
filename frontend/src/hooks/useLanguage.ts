import {useEffect, useSyncExternalStore} from "react";
import {getLanguage, onLanguageChange, initializeLanguage} from "../../../public/assets/js/i18n.mjs";

// React owns its text nodes. Do not install the legacy DOM observer in React.
export function useLanguage() {
  const language = useSyncExternalStore(onLanguageChange, getLanguage, getLanguage);
  useEffect(() => { void initializeLanguage(); }, []);
  return language;
}
