import {validateRecord, parseBackup, exportBackup, mergeRecords, sameRecord} from "./workspace-model.mjs";
export const WORKSPACE_DB = "ssv-personal-workspace";

export async function openWorkspaceStore({factory = globalThis.indexedDB, name = WORKSPACE_DB} = {}) {
  if (!factory) throw new Error("IndexedDB is unavailable. Allow browser storage to save private places.");
  const db = await new Promise((resolve,reject) => {
    const request = factory.open(name,1);
    let abandoned = false;
    const fail = message => {abandoned = true; reject(new Error(message));};
    request.onblocked = () => fail("Saved-place storage is blocked by another tab. Close older SSV tabs and retry.");
    request.onerror = () => fail("Cannot open saved-place storage. Check browser privacy/storage permissions; existing data was not reset.");
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains("records")) request.result.createObjectStore("records",{keyPath:"id"});
    };
    request.onsuccess = () => {if (abandoned) request.result.close(); else resolve(request.result);};
  });
  let closed = false;
  const listeners = new Set();
  // Same-origin invalidation only: no private payload or network transmission.
  let channel = null;
  try {if (typeof BroadcastChannel === "function") channel = new BroadcastChannel(name);} catch { /* Focus refresh remains available if messaging is restricted. */ }
  const notify = () => listeners.forEach(listener => listener());
  if (channel) channel.onmessage = () => notify();
  db.onversionchange = () => {closed = true; db.close(); notify();};
  function run(mode, action) {
    return new Promise((resolve,reject) => {
      if (closed) {reject(new Error("Saved-place storage was closed. Reload to reconnect.")); return;}
      let result, failure, tx;
      try { tx = db.transaction("records",mode,{durability:"strict"}); } catch(error) {reject(error); return;}
      tx.oncomplete = () => {
        resolve(result);
        if (mode === "readwrite" && !closed) {channel?.postMessage("changed"); notify();}
      };
      tx.onabort = () => reject(failure || new Error("Storage write failed (" + (tx.error?.name || "transaction aborted") + "). No changes were saved."));
      const store = tx.objectStore("records"), request = store.getAll();
      request.onsuccess = () => {
        try { result = action(request.result.map(validateRecord), store); }
        catch(error) {failure = error; tx.abort();}
      };
    });
  }
  return {
    list: () => run("readonly", records => records),
    save: (input, expected = null) => {
      const record = validateRecord(input);
      return run("readwrite",(records,store) => {
        const previous = records.find(item => item.id === record.id);
        if (expected ? !previous || !sameRecord(previous,expected) : previous) {
          throw new Error("This item changed in another tab. Reopen it before saving; your draft was not written.");
        }
        const remaining = records.filter(item => item.id !== record.id);
        mergeRecords(remaining,[record]);
        store.put(record);
        return record;
      });
    },
    remove: (id, expected) => run("readwrite",(records,store) => {
      const previous = records.find(item => item.id === id);
      if (!previous || !expected || !sameRecord(previous,expected)) throw new Error("This item changed or was removed in another tab. Refresh before deleting.");
      store.delete(id);
    }),
    importJson: json => {
      const incoming = parseBackup(json);
      return run("readwrite",(records,store) => {
        const plan = mergeRecords(records,incoming);
        for (const record of plan.additions) store.add(record);
        return {added:plan.additions.length,unchanged:plan.unchanged,conflicts:plan.conflicts};
      });
    },
    exportJson: () => run("readonly", records => exportBackup(records)),
    subscribe: listener => {listeners.add(listener); return () => listeners.delete(listener);},
    close: () => {closed = true; db.close(); channel?.close(); listeners.clear();},
  };
}
