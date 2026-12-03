declare module "*diagnostics.mjs" {
  export type DiagnosticStatus = "original" | "translated" | "partial" | "unavailable";
  export function diagnosticPresentation(value: string, locale?: string): {original: string; translated: string; status: DiagnosticStatus};
  export function diagnosticNotice(status: DiagnosticStatus): string;
}
