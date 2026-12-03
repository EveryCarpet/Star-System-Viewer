declare module "*i18n.mjs" {
  export type Language = "en" | "ar" | "zh" | "fr" | "ru" | "es";
  export const LANGUAGES: readonly {id: Language; name: string; direction: "ltr" | "rtl"}[];
  export const LANGUAGE_STORAGE_KEY: string;
  export function getLanguage(): Language;
  export function setLanguage(value: string): Promise<Language>;
  export function initializeLanguage(): Promise<Language>;
  export function loadLanguage(value: string): Promise<Record<string,string>>;
  export function getLanguageLoadStatus(): {state:"idle" | "loading" | "error";requested:Language};
  export function onLanguageLoadChange(listener: () => void): () => void;
  export function languageLoadMessage(): string;
  export function supportedLanguage(value: unknown): Language;
  export function onLanguageChange(listener: () => void): () => void;
  export function t(key: string, parameters?: Record<string, unknown>, locale?: string): string;
  export function translateMessage(value: string, locale?: string, options?: {isolateParameters?: boolean}): string;
  export function bodyName(id: string, original: string): string;
  export function bodySearchNames(id: string, original: string): string;
}
