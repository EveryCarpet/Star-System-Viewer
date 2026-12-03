export function normalizeSearchText(value) {
  return String(value ?? "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

function matchRank(candidate, normalizedQuery) {
  const normalizedName = candidate.normalizedName
    || normalizeSearchText(candidate.name);
  const normalizedSearchText = candidate.normalizedSearchText
    || normalizeSearchText(candidate.searchText || candidate.name);

  if (normalizedName === normalizedQuery) return 0;
  if (normalizedName.startsWith(normalizedQuery)) return 1;
  if (normalizedName.split(/[\s_-]+/).some((word) => word.startsWith(normalizedQuery))) {
    return 2;
  }
  if (normalizedSearchText.includes(normalizedQuery)) return 3;
  return null;
}

export function searchCandidates(candidates, query, limit = 14) {
  const normalizedQuery = normalizeSearchText(query);
  if (!normalizedQuery) return [];

  return candidates
    .map((candidate) => ({
      candidate,
      rank: matchRank(candidate, normalizedQuery),
    }))
    .filter((entry) => entry.rank !== null)
    .sort((left, right) => (
      left.rank - right.rank
      || (left.candidate.kindPriority ?? 99) - (right.candidate.kindPriority ?? 99)
      || (left.candidate.secondarySort ?? 0) - (right.candidate.secondarySort ?? 0)
      || String(left.candidate.name).localeCompare(String(right.candidate.name))
    ))
    .slice(0, Math.max(1, limit))
    .map((entry) => entry.candidate);
}