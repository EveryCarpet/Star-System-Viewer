import {t, bodyName} from "../../../public/assets/js/i18n.mjs";
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { searchCandidates } from "../../../public/assets/js/universal-search.mjs";
import type { SearchResult } from "../features/search/searchData";

interface Props {
  candidates: SearchResult[];
  status: string;
  onChoose: (result: SearchResult) => void;
  onActivate: () => void;
  onRetry: () => void;
  hasError: boolean;
}

export function UniversalSearch({ candidates, status, onChoose, onActivate, onRetry, hasError }: Props) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const id = useId();
  const results = useMemo(() => searchCandidates(candidates, query, 14), [candidates, query]);
  const expanded = open && Boolean(query.trim());
  const active = Math.min(activeIndex, Math.max(0, results.length - 1));

  useEffect(() => {
    if (expanded) document.getElementById(`${id}-${active}`)?.scrollIntoView({ block: "nearest" });
  }, [active, expanded, id]);

  function choose(result: SearchResult) {
    onChoose(result);
    setQuery(result.kind === "object" ? bodyName(result.objectId, result.name) : result.name);
    setOpen(false);
    inputRef.current?.focus();
    // onFocus may reopen a blurred input; closing after focus keeps selection final.
    setOpen(false);
  }

  return (
    <div className="universal-search" ref={wrapperRef}
      onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOpen(false); }}>
      <label htmlFor={id}>{t("Find a body, satellite, or lunar feature")}</label>
      <div className="search-input-row">
        <input ref={inputRef} id={id} role="combobox" aria-autocomplete="list"
          aria-expanded={expanded} aria-controls={`${id}-results`}
          aria-activedescendant={expanded && results.length ? `${id}-${active}` : undefined}
          autoComplete="off" placeholder={t("Earth, Mare Tranquillitatis, ISS...")} value={query}
          onFocus={() => { onActivate(); setOpen(true); }}
          onChange={(event) => { setQuery(event.target.value); setActiveIndex(0); setOpen(true); }}
          onKeyDown={(event) => {
            if (event.key === "Escape") { setOpen(false); return; }
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
              event.preventDefault(); setOpen(true);
              if (results.length) setActiveIndex((active + (event.key === "ArrowDown" ? 1 : -1) + results.length) % results.length);
            } else if (event.key === "Enter" && expanded && results[active]) {
              event.preventDefault(); choose(results[active]);
            }
          }} />
        {query && <button type="button" className="viewer-button secondary" aria-label={t("Clear search")}
          onClick={() => { setQuery(""); setOpen(false); inputRef.current?.focus(); }}>{t("Clear")}</button>}
        {hasError && <button type="button" className="viewer-button secondary" onClick={onRetry}>{t("Retry search data")}</button>}
      </div>
      <p className="search-status" role="status">{status}</p>
      {expanded && <div className="search-dropdown">
        {results.length === 0 && <p className="search-empty">{t("No matches in the loaded records.")}</p>}
        <ul id={`${id}-results`} role="listbox" aria-label={t("Search results")}>
          {results.map((result, index) => <li key={result.id} id={`${id}-${index}`} role="option"
            aria-selected={index === active} className={index === active ? "active" : ""}
            onPointerDown={(event) => event.preventDefault()} onClick={() => choose(result)}
            onMouseMove={() => setActiveIndex(index)}>
            <strong>{result.kind === "object" ? bodyName(result.objectId, result.name) : result.name}</strong>
            <span>{t(result.kind === "lunar-feature" ? "Lunar feature" : result.kind === "satellite" ? "Satellite" : "Body")} | {result.meta}</span>
          </li>)}
        </ul>
      </div>}
    </div>
  );
}
