// Explicit allowlist: no automatic diagnostics or private browser state.
const fields = [
  ["summary", 200, true], ["steps", 6000, true], ["actual", 6000, true],
  ["expected", 6000, false], ["context", 2000, false],
];
export function createBugReport(input, createdAt = new Date()) {
  if (!(createdAt instanceof Date) || !Number.isFinite(createdAt.getTime())) throw new Error("Invalid report date.");
  const report = {schema_version: 1, application: "Star System Viewer", created_at_utc: createdAt.toISOString()};
  for (const [key, maximum, required] of fields) {
    const value = input?.[key] ?? "";
    if (typeof value !== "string") throw new Error(`Invalid ${key}.`);
    const text = value.trim();
    if (required && !text) throw new Error(`Please complete: ${key}.`);
    if (text.length > maximum) throw new Error(`${key} exceeds ${maximum} characters.`);
    report[key] = text;
  }
  return report;
}
