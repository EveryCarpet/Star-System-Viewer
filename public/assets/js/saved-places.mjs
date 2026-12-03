
import {uiText, t} from "./i18n.mjs";
import {openWorkspaceStore} from "./workspace-store.mjs";
import {COORDINATE_SYSTEM, MAX_BACKUP_BYTES, newRecord, validateRecord, utcTimestamp} from "./workspace-model.mjs";
import {normalizeSearchText} from "./universal-search.mjs";

export function createSavedPlaces(container, {getBookmark, navigate, onRecords = () => {}, onPinMode = null, onSelection = () => {}}) {
  container.classList.add("saved-places");
  container.innerHTML = `
    <details id="workspacePanel">
      <summary data-i18n="">Saved places <span id="workspaceCount"></span></summary>
      <p data-i18n="">Private to this browser and site address. No upload or account. Export a backup before clearing browser data or changing address.</p>
      <p class="personal-key" data-i18n="">Cyan diamonds are your pins, not official IAU features. Pins use the displayed sphere; elevation is unavailable.</p>
      <div class="workspace-actions">
        <button id="saveBookmark" type="button" disabled data-i18n="">Bookmark selection</button>
        <button id="placeMoonPin" type="button" disabled data-i18n="">Place Moon pin</button>
        <button id="enterMoonPin" type="button" disabled data-i18n="">Enter Moon coordinates</button>
      </div>
      <label class="workspace-check"><input id="showPersonalPins" type="checkbox" checked> Show personal pins</label>
      <p id="workspaceStatus" role="status" data-i18n="">Opening private saved-place storage...</p>
      <button id="retryWorkspace" type="button" hidden data-i18n="">Retry storage</button>
      <form id="workspaceEditor" hidden>
        <h3 id="workspaceEditorTitle"></h3>
        <label data-i18n="">Name<input id="workspaceName" maxlength="120" required></label>
        <div id="workspaceCoordinates">
          <label data-i18n="">Planetocentric latitude (degrees)<input id="workspaceLatitude" type="number" min="-90" max="90" step="any"></label>
          <label data-i18n="">East-positive longitude (degrees)<input id="workspaceLongitude" type="number" min="-180" max="180" step="any"></label>
        </div>
        <div id="workspaceTime">
          <label class="workspace-check"><input id="rememberBookmarkTime" type="checkbox"> Restore this UTC time and pause</label>
          <label data-i18n="">UTC time<input id="workspaceEpoch" type="datetime-local" step="0.001"></label>
          <p data-i18n="">A bookmark saves a destination, not a frozen copy of its scientific data or an exact camera pose.</p>
        </div>
        <p id="workspaceDestination"></p>
        <label data-i18n="">Notes<textarea id="workspaceNotes" maxlength="5000" rows="3"></textarea></label>
        <label data-i18n="">Tags (comma separated)<input id="workspaceTags" maxlength="820"></label>
        <div class="workspace-actions"><button id="saveWorkspaceItem" type="submit" data-i18n="">Save privately</button><button id="cancelWorkspaceEdit" type="button" data-i18n="">Cancel</button></div>
      </form>
      <label data-i18n="">Find saved places<input id="workspaceFilter" type="search" maxlength="160" placeholder="Name, notes or tag" data-i18n-attrs="placeholder"></label>
      <div id="workspaceList"></div>
      <div class="workspace-actions"><button id="exportWorkspace" type="button" disabled data-i18n="">Export backup</button><button id="importWorkspace" type="button" disabled data-i18n="">Import backup</button></div>
      <input id="workspaceImportFile" type="file" accept=".json,application/json" hidden>
      <p data-i18n="">Import merges new IDs only. Conflicting IDs keep your existing version. Maximum 5,000 records / 5 MiB. Unsupported bodies remain stored but may not be navigable yet.</p>
    </details>`;
  const $ = id => container.querySelector("#" + id);
  let store = null, records = [], draft = null, original = null, dirty = false, busy = false, pinMode = false, refreshVersion = 0;
  const status = message => {uiText($("workspaceStatus"), message);};
  const error = exception => status(exception.message || "Saved-place operation failed.");
  function setBusy(value) {
    busy = value;
    container.setAttribute("aria-busy",String(value));
    for (const control of container.querySelectorAll("button,input,textarea")) {
      if (control.id !== "retryWorkspace") control.disabled = value || !store;
    }
  }
  const pin = record => record.kind === "surface_annotation";
  function allowDiscard() {return !dirty || window.confirm(t("Discard the unsaved saved-place draft?"));}
  function setPinMode(enabled) {
    pinMode = enabled;
    uiText($("placeMoonPin"), enabled ? "Cancel pin placement" : "Place Moon pin");
    $("placeMoonPin").setAttribute("aria-pressed",String(enabled));
    onPinMode?.(enabled);
  }
  function renderList() {
    const query = normalizeSearchText($("workspaceFilter").value);
    const filtered = records.filter(record => normalizeSearchText([record.name,record.notes,...record.tags, pin(record) ? record.body_id : record.target.kind].join(" ")).includes(query))
      .sort((a,b) => a.name.localeCompare(b.name));
    uiText($("workspaceCount"), "(" + records.length + ")");
    $("workspaceList").replaceChildren();
    if (!filtered.length) uiText($("workspaceList"), records.length ? "No matching saved places." : "No pins or bookmarks saved yet.");
    for (const record of filtered.slice(0,100)) {
      const row = document.createElement("div"), go = document.createElement("button"), edit = document.createElement("button"), remove = document.createElement("button");
      row.className = "workspace-item"; row.dataset.recordId = record.id; row.dataset.kind = record.kind;
      edit.dataset.i18nAttrs = remove.dataset.i18nAttrs = "aria-label";
      go.type = edit.type = remove.type = "button";
      go.disabled = edit.disabled = remove.disabled = busy || !store;
      go.className = "workspace-go"; go.textContent = (pin(record) ? "Pin: " : "Bookmark: ") + record.name;
      go.title = record.notes; go.addEventListener("click",() => void navigateRecord(record));
      uiText(edit, "Edit"); edit.setAttribute("aria-label","Edit " + record.name); edit.addEventListener("click",() => openEditor(record,record));
      uiText(remove, "Delete"); remove.setAttribute("aria-label","Delete " + record.name);
      remove.addEventListener("click",() => void operation(async () => {
        if (!window.confirm(t('Delete "{name}" from this browser? Export a backup first if you may need it.', {name:record.name}))) return;
        await store.remove(record.id,record);
        if (draft?.id === record.id) closeEditor();
        status("Deleted privately. Existing backup files were not changed.");
      }));
      row.append(go,edit,remove); $("workspaceList").append(row);
    }
    if (filtered.length > 100) $("workspaceList").append("Showing the first 100 matches. Narrow your search to find others.");
  }
  async function refresh() {
    const version = ++refreshVersion;
    try {
      const loaded = await store.list();
      if (version !== refreshVersion) return;
      records = loaded; renderList(); onRecords(records);
      return true;
    } catch(exception) {error(exception);return false;}
  }
  async function operation(action) {
    if (!store || busy) return;
    setBusy(true);
    try {await action();} catch(exception) {error(exception);}
    finally {setBusy(false);}
  }
  function openEditor(record, previous = null) {
    if (busy || !allowDiscard()) return;
    draft = structuredClone(record); original = previous ? structuredClone(previous) : null; dirty = false;
    setPinMode(false);
    $("workspacePanel").open = true; $("workspaceEditor").hidden = false;
    uiText($("workspaceEditorTitle"), previous ? "Edit private " + (pin(record) ? "pin" : "bookmark") : "New private " + (pin(record) ? "pin" : "bookmark"));
    $("workspaceName").value = record.name; $("workspaceNotes").value = record.notes; $("workspaceTags").value = record.tags.join(", ");
    $("workspaceCoordinates").hidden = !pin(record); $("workspaceTime").hidden = pin(record);
    $("workspaceLatitude").required = $("workspaceLongitude").required = pin(record);
    if (pin(record)) {
      $("workspaceLatitude").value = record.latitude_deg; $("workspaceLongitude").value = record.longitude_deg_east;
      uiText($("workspaceDestination"), record.body_id + " | Body-fixed display sphere. Latitude/longitude are not an elevation or surveyed-location claim.");
    } else {
      $("rememberBookmarkTime").checked = Boolean(record.at_utc);
      $("workspaceEpoch").value = record.at_utc?.slice(0,-1) || "";
      uiText($("workspaceDestination"), "Destination: " + JSON.stringify(record.target));
    }
    onSelection(record);
    status("Draft only. Select Save privately to keep it.");
    $("workspaceName").focus();
  }
  function closeEditor() {
    draft = original = null; dirty = false; $("workspaceEditor").hidden = true;
  }
  async function navigateRecord(record) {
    if (busy || !allowDiscard()) return;
    closeEditor(); setPinMode(false);
    setBusy(true); status("Opening " + record.name + "...");
    try {await navigate(record); status("Opened " + record.name + ".");}
    catch(exception) {error(exception);}
    finally {setBusy(false);}
  }
  async function connect() {
    $("retryWorkspace").hidden = true;
    try {
      store?.close(); store = await openWorkspaceStore();
      store.subscribe(() => void refresh());
      if (!await refresh()) throw new Error("Saved-place records could not be read. Existing storage was not reset; reload or retry.");
      setBusy(false);
      status("Saved in IndexedDB on this browser/site only. Export for backup or migration.");
    } catch(exception) {store?.close();store = null;setBusy(false);error(exception);$("retryWorkspace").hidden = false;}
  }
  $("placeMoonPin").hidden = $("enterMoonPin").hidden = !onPinMode;
  $("showPersonalPins").closest("label").hidden = !onPinMode;
  $("placeMoonPin").addEventListener("click",() => {
    if (busy || !allowDiscard()) return;
    closeEditor();
    try {
      setPinMode(!pinMode);
      status(pinMode ? "Click/tap the visible Moon surface to draft a pin. Drag still moves the camera; Escape cancels." : "Pin placement cancelled.");
    } catch(exception) {setPinMode(false);error(exception);}
  });
  function newPin(coordinates) {
    if (!store) {status("Storage is not ready; no pin was saved.");return;}
    openEditor(newRecord("surface_annotation",{name:"Moon pin",body_id:"moon",...coordinates,coordinate_system:COORDINATE_SYSTEM,surface_model:"sphere"}));
  }
  $("enterMoonPin").addEventListener("click",() => newPin({latitude_deg:0,longitude_deg_east:0}));
  $("saveBookmark").addEventListener("click",() => {
    try {
      const selected = getBookmark();
      openEditor(newRecord("bookmark",{name:selected.name,target:selected.target,at_utc:selected.at_utc || null}));
    } catch(exception) {error(exception);}
  });
  $("workspaceEditor").addEventListener("input",() => {dirty = true;});
  $("workspaceEditor").addEventListener("submit",event => {
    event.preventDefault();
    void operation(async () => {
      if (!draft) return;
      const values = {...draft,name:$("workspaceName").value,notes:$("workspaceNotes").value,
        tags:$("workspaceTags").value.split(",").map(tag => tag.trim()).filter(Boolean),
        modified_at_utc:new Date(Math.max(Date.now(),Date.parse(draft.modified_at_utc))).toISOString()};
      if (pin(draft)) {
        if (!$("workspaceLatitude").value || !$("workspaceLongitude").value) throw new Error("Enter latitude and longitude.");
        values.latitude_deg = Number($("workspaceLatitude").value); values.longitude_deg_east = Number($("workspaceLongitude").value);
      } else {
        const utc = $("workspaceEpoch").value;
        values.at_utc = $("rememberBookmarkTime").checked ? utcTimestamp((utc.length === 16 ? utc + ":00" : utc) + "Z") : null;
      }
      const saved = await store.save(validateRecord(values),original);
      closeEditor(); onSelection(saved); await refresh(); status("Saved privately: " + saved.name + ".");
    });
  });
  $("cancelWorkspaceEdit").addEventListener("click",() => {if (allowDiscard()) {closeEditor();status("Draft cancelled; saved records unchanged.");}});
  $("workspaceFilter").addEventListener("input",renderList);
  $("retryWorkspace").addEventListener("click",() => void connect());
  $("exportWorkspace").addEventListener("click",() => void operation(async () => {
    const url = URL.createObjectURL(new Blob([await store.exportJson()],{type:"application/json"}));
    const link = document.createElement("a");
    link.href = url; link.download = "ssv-saved-places-" + new Date().toISOString().slice(0,10) + ".json";
    document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url),1000);
    status("Backup download requested. It contains private notes; share it only intentionally.");
  }));
  $("importWorkspace").addEventListener("click",() => $("workspaceImportFile").click());
  $("workspaceImportFile").addEventListener("change",() => void operation(async () => {
    const file = $("workspaceImportFile").files[0]; $("workspaceImportFile").value = "";
    if (!file) return;
    if (file.size > MAX_BACKUP_BYTES) throw new Error("Backup exceeds 5 MiB. Nothing was imported.");
    const result = await store.importJson(await file.text()); await refresh();
    status(`Imported ${result.added}; unchanged ${result.unchanged}; conflicts ${result.conflicts} (kept existing versions).`);
  }));
  const ready = connect();
  window.addEventListener("focus",() => {if (store) void refresh();});
  window.addEventListener("beforeunload",event => {if (dirty) {event.preventDefault();event.returnValue = ""; }});
  return {
    ready, newPin, navigateRecord,
    edit: record => openEditor(record,record), status,
    cancelPlacement: () => {setPinMode(false);status("Pin placement cancelled.");},
    get placingPin() {return pinMode;},
    get showPins() {return $("showPersonalPins").checked;},
    onVisibilityChange: listener => $("showPersonalPins").addEventListener("change",listener),
  };
}
