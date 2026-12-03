declare module "*universal-search.mjs" {
  export function normalizeSearchText(value: unknown): string;
  export function searchCandidates<T extends {
    name: string; searchText?: string; kindPriority?: number; secondarySort?: number;
  }>(candidates: T[], query: string, limit?: number): T[];
}
