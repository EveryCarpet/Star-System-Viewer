# Interface languages

The active backend-served /viewer, /catalog and /about, plus the React viewer, offer English,
Arabic, Simplified Chinese, French, Russian and Spanish. Use Language at the top
of the page. Language names are written in their own scripts; no flags imply a
country or a single national variety.

## Behavior and privacy

- Switching changes presentation without reloading the page, resetting the clock,
  moving the camera or discarding a saved-place/report draft.
- Common names for the Sun, eight planets and Moon are localized in the map,
  object list, transit choices and search. Search accepts their names in all six
  languages, independently of the selected interface language.
- Catalog IDs, official IAU lunar names, satellite names and user-authored
  names/notes remain as supplied. Known source diagnostics now have translated
  readouts with an expandable verbatim original; API/cache records are unchanged.
  Scientific metadata keeps the canonical name so the source remains inspectable.
- Arabic sets HTML lang/dir and right-to-left interface text. The scientific canvas
  is not mirrored. UTC/number inputs and code remain left-to-right; reference
  frames, units, epochs, positions and time parsing do not change.
- The preference uses the localStorage key ssv-interface-language. This is a small
  interface preference, NOT the permanent annotation model. Pins and bookmarks
  still use their existing IndexedDB store and unchanged JSON schema.
- No translation API, external fonts, analytics event or extra account is used.
  Only the requested language's JSON is fetched from this application's assets.
  English and the small multilingual body-search alias table need no locale request.
- The preference is origin/profile-specific, like other browser settings. If
  preference storage is blocked, switching still works for the current page.
  Unknown stored language codes fall back to English.

The two viewers share the same authored translations and generated locale files. About/Credits and catalog
explanations, common Horizons/CelesTrak source descriptions, JPL provider caveats,
and public-catalog availability/age warnings now have supplemental translations.
This is not automatic translation of every possible upstream message. Unrecognized
diagnostics are displayed verbatim with an explicit untranslated/partial notice;
remaining source excerpts, composition narratives and technical field values can
still be English. No external translation service receives those values.
The language note on each page discloses the retained original text.
These authored translations have not had professional/native-speaker review;
scientific terminology, Arabic and narrow-screen layouts should be reviewed before
advertising a fully translated public release.

## Maintainable boundaries

- public/assets/js/ui-messages.mjs: English message keys and five translation
  columns in the order Arabic, Simplified Chinese, French, Russian, Spanish.
- public/assets/js/ui-prose-messages.mjs: 91 supplemental prose/diagnostic entries;
  529 message keys in the combined dictionary as of 2026-09-15, including compact
  viewer navigation. Human review is still pending.
- public/assets/js/diagnostics.mjs and diagnostics.css: exact/template translation,
  cautious sentence-level fallback, raw-source disclosure and a legacy custom element.
- frontend/src/components/DiagnosticText.tsx: React-owned diagnostic rendering;
  no DOM mutation by the legacy observer in the React tree.
- public/assets/js/i18n.mjs: validated locale, named-parameter interpolation,
  major-body display aliases, selector, preference and explicitly marked DOM text.
- public/assets/js/translation-loader.mjs: validated, deduplicated fetches with
  an eight-second network timeout, in-memory reuse and optional CacheStorage.
- scripts/build-translations.mjs: reproducible generation of five versioned
  public/assets/js/locales/*.json files and translation-manifest.mjs.
  These small runtime assets are versioned source outputs, not private caches.
- public/assets/js/i18n.css: selector, RTL and numeric-direction rules.
- backend/app/viewer.py: UI labels and display/search integration only.
- public/assets/js/saved-places.mjs and pilot-client.mjs: translated application
  messages and confirmations; stored data is unchanged.
- public/assets/catalog and public/assets/info: shared language control.
- frontend/src/hooks/useLanguage.ts and components/LanguageSelector.tsx: React
  subscription and controlled native selector. React renders its own translated
  text; the legacy DOM observer is never installed in the React tree.
- scripts/i18n-coverage.test.mjs: checks literal React translation keys (including
  conditional variants) against the shared dictionary. Dynamic source diagnostics
  are intentionally outside this check.

Use data-i18n on an element whose DIRECT text nodes are application-owned, or
uiText(element, englishMessage) for dynamic application messages. Use
data-i18n-attrs="placeholder aria-label title" only for the relevant authored
attributes. Never mark arbitrary user/source fields for replacement.

The observer processes changed marked nodes and new subtrees, not the scene on
every animation frame. It does not touch canvas pixels or rebuild the Moon mesh.
uiText avoids rewriting unchanged translated controls. Source strings are retained
in weak bindings so switching back to English does not translate a translation.
The viewer explicitly redraws localized body labels once on a language change.
The active viewer also refreshes the search status and any open result list.
React re-renders presentation text without changing the identities of scientific
state, focus requests or scene-effect dependencies. Switching must not recreate
Moon GPU geometry or cancel an unfinished UTC input.

React metadata dates use the chosen language's date presentation, with the
Gregorian calendar, Latin digits and explicit UTC. Vector numbers keep their
existing scientific formatting. Satellite focus readouts and the scientific canvas
remain left-to-right, even inside an Arabic interface. Focus-message parameters
also use display-only bidirectional isolation so Arabic words cannot reorder the
components of an ISO epoch; stored/exported values never acquire those characters.
The app title and official
names remain unchanged. Language preference on port 5173 is separate from 8001;
different origins do not silently share browser storage.

Use t(key, {name: value}) for confirmations/canvas text. Unknown keys remain
readable English. Parameters are preserved literally, not translated or executed.
Never inject translated or user text into HTML without the existing escaping.

## Validation

After editing the authoring tables, run `node scripts/build-translations.mjs`.
The production build checks that generated files match the authored source and
fails with stale assets; it does not silently publish obsolete translations.
Do not manually edit the generated JSON. Human-review exports still read the
complete original authoring tables, not whichever language a browser has loaded.

Switching is asynchronous: the current interface remains usable until a new
dictionary has loaded and validated. A failed request keeps the current language
and shows Retry. The most recent choice wins if requests complete out of order.
On initial load, English is usable immediately while the saved language loads.
The visible selected language and text always refer to the installed dictionary,
not a preference whose download failed.

CacheStorage contains only public versioned translation files, at most one version
per requested language on an origin. Same-version files work across page reloads
when the translation server is unavailable. English remains available without
storage; denied storage still permits in-memory switching. Browser eviction or a
new release may require a new download. Old-version translations are not silently
substituted for revised scientific caveats. There is no service worker or promise
that the entire website, ephemerides or imagery can cold-start without a server.
Private IndexedDB records, local notes and source diagnostics never enter this cache.

Direct callers of `setLanguage` should await its Promise when they need translated
text immediately afterward. `t` remains synchronous and falls back to English for
an unloaded locale. Tests explicitly load fixtures; production never preloads all
five dictionaries. The ten major-body aliases remain searchable in every language.

From the project root in PowerShell:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
node --test scripts/i18n.test.mjs scripts/i18n-coverage.test.mjs scripts/diagnostics.test.mjs scripts/translation-review.test.mjs scripts/translation-loader.test.mjs scripts/workspace.test.mjs scripts/data-status.test.mjs scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs scripts/viewport-paths.test.mjs scripts/viewer-viewport.test.mjs
pnpm --dir frontend run test
pnpm --dir frontend run build
~~~

The existing isolated Edge CDP setup (port 9225) and public test server (8002)
also support:

~~~powershell
node scripts/i18n.browser.mjs
node scripts/diagnostics.browser.mjs
node scripts/saved-places.browser.mjs
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8002"
node scripts/pilot-browser.test.mjs
~~~

Use only an isolated test profile, never a personal browser profile. Tests exercise
all locales, dynamic pause/resume, search aliases, unchanged UTC during switching,
private drafts, language persistence, catalog/About navigation, narrow Arabic
layout, invalid stored preferences and denied storage. Existing saved-place and
viewer suites must continue to pass in English. This is not a hardware FPS test.

For the React checks, run the owner-mode API on port 8000 and Vite on port 5173
with the existing local cache and official lunar assets installed. Public mode
intentionally disables the older satellite endpoint used by the secondary React
viewer. With the isolated Edge profile on port 9225, run:

~~~powershell
node scripts/react-i18n.browser.mjs
node scripts/react-search.browser.mjs
~~~

The language test checks six locales, paused epoch and unfinished UTC preservation,
canvas identity and WebGL buffer-upload counts across switching, multilingual Earth
search, unchanged official Mare and ISS names, pause/resume, RTL on a narrow screen,
remembered language, and translated missing-data messages with recovery. It does
not measure interactive frame rate or prove all possible camera interactions.

Latest continuation checks (2026-09-15): 88 Python tests, 71 shared JavaScript tests (including
the coverage test), and 9 React tests passed; TypeScript and the production build
passed. The existing Vite warning about a chunk over 500 kB remains. The shared
authoring dictionary is no longer an eager runtime dependency. Selective requests
and cached/failed-download behavior are checked by scripts/lazy-languages.browser.mjs.
No runtime dependency was added. See the [measured startup comparison](performance/startup-loading.md)
for request counts, transferred bytes, timings, reproduction and the cold-French tradeoff.

The latest React build produced one 700.44 kB JavaScript chunk
(192.14 kB reported gzip size), down from 891.46 / 264.91 kB, plus on-demand JSON.
Vite's default warning threshold is 500 kB before
compression. This is a download/parse/execute cost warning, not a failed build,
memory usage measurement or Moon FPS measurement. The active Python-served viewer
does not load that React bundle. Its static language dictionaries do add their own
loading cost. No warning threshold was raised to disguise the size.

## Human review workflow

No native-speaker or professional review has been performed. Do not describe
AI-generated revisions or another model's review as human/native-speaker sign-off.
Reproducible review packets are ready for a qualified human for each language:

~~~powershell
node scripts/export-translation-review.mjs --all
# Or export only Arabic:
node scripts/export-translation-review.mjs ar
~~~

The script prints five JSON paths under
frontend/node_modules/.cache/translation-review/. These generated working copies
are ignored by Git. Re-exporting the same dictionary never overwrites an existing
packet, so reviewer edits survive. A changed dictionary produces a different hash
and filename. Keep returned human reviews outside disposable dependency caches.

Each newly generated packet includes all current source/translation pairs, source/translation baseline
hashes, context group, suggested_translation and reviewer_notes fields. Every
entry starts pending; reviewer identity and reviewed_at_utc are null. The script
does not import translations, grant approval, contact anyone or change runtime data.

1. Give each packet to a fluent native-speaking reviewer familiar with technical UI.
2. Review the real viewer, About and catalog as well as individual sentences.
3. Check scientific distinctions, negations, uncertainty, units and Arabic bidi.
4. Put corrections in suggested_translation and rationale in reviewer_notes.
5. Record the actual reviewer's identity/date only after review, and return the file.
6. Compare baseline hashes to current messages, apply reviewed corrections explicitly,
   rerun tests/browser checks, and record which exact entries received human approval.

Official IAU names, provider IDs, placeholders such as {epoch}, scientific values
and private notes must not be changed just to make them sound more natural.

2026-09-15 authored correction: Simplified Chinese `Speed (km/s)` now uses
`速率`, and the positive-speed validation asks for a speed greater than zero,
distinguishing the scalar transit input from vector velocity. Vector labels remain
`速度矢量`. This is a model-authored terminology correction, not native-speaker
approval. No returned human review or invented reviewer identity was applied.

Manual check: select Earth, pause, change language, search for Terre or 地球,
then search Mare Tranquillitatis. Open a private pin draft, type a note and switch
to Arabic. The draft must remain intact and the UTC/coordinate inputs must remain
readable left-to-right. Reload to check that the language is remembered.

## Provenance-copy follow-up (2026-09-25)

The active viewer, React viewer and About now distinguish the approximate default
from explicitly enabled development DE440s. The copy also explains the Earth/EMB
compatibility limitation, cached Moon/other bodies, UTC versus JD(TDB), and display
approximations. All five translations were updated, without changing official
names, private drafts, source originals or provider selection.

The six current controlled-provider fallback reasons and their wrapper now have
translated explanations; unknown details still remain verbatim and are disclosed
as partial translations. There are now 536 authored message keys. These changes
are model-authored, not human/native-speaker approved. Existing review packets are
not overwritten; export new packets for the changed dictionary.

Run the additional copy regression checks:

```powershell
node --test scripts/provenance-copy.test.mjs
```

The lazy-language browser test now checks the actual approximate default, not a
stale expectation of a DE440 badge. It selects a deterministic React epoch and
reports page text on readiness failure. See
[the session record](astronomy/provenance-copy-validation.md) for validation,
the unrelated trajectory-boundary defect uncovered by that test, and remaining
release gates. On-demand loading and the existing 500 kB Vite warning threshold
are unchanged.

React development now explicitly permits only the shared generated locale
directory in Vite's filesystem allow-list. Previously its direct JSON fetches
could return 403 even though shared JavaScript imports worked. Runtime and
production asset paths are unchanged; do not widen the allow-list to the whole
repository. Both viewers' final cached/failed/retried language checks passed.
