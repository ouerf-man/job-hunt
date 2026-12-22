(() => {
  const store = new Map(Object.entries(FIXTURE));
  const listeners = [];
  const fire = () => { for (const l of [...listeners]) setTimeout(l, 0); };
  const meta = { fromCache: false, hasPendingWrites: false };
  const snapDoc = path => { const d = store.get(path); return { id: path.split("/").pop(), exists: !!d, data: () => d, metadata: meta }; };
  function docRef(path) {
    return {
      id: path.split("/").pop(), path,
      get: async () => snapDoc(path),
      set: async d => { store.set(path, structuredClone(d)); fire(); },
      update: async d => { if (!store.has(path)) throw { code: "invalid_argument" }; store.set(path, { ...store.get(path), ...d }); fire(); },
      delete: async () => { store.delete(path); fire(); },
      onSnapshot(next) { const l = () => next(snapDoc(path)); listeners.push(l); setTimeout(l, 30); return () => { const i = listeners.indexOf(l); if (i >= 0) listeners.splice(i, 1); }; },
    };
  }
  function query(coll, filters = [], order = null, lim = 1000) {
    const depth = coll.split("/").length + 1;
    const run = () => {
      let docs = [...store.keys()].filter(p => p.startsWith(coll + "/") && p.split("/").length === depth).map(snapDoc);
      for (const [f, op, v] of filters) if (op === "==") docs = docs.filter(d => d.data()[f] === v);
      if (order) docs.sort((a, b) => { const x = a.data()[order[0]], y = b.data()[order[0]]; return (x > y ? 1 : x < y ? -1 : 0) * (order[1] === "desc" ? -1 : 1); });
      docs = docs.slice(0, lim);
      return { docs, size: docs.length, empty: !docs.length, metadata: meta, docChanges: () => [] };
    };
    return {
      where: (f, op, v) => query(coll, [...filters, [f, op, v]], order, lim),
      orderBy: (f, dir = "asc") => query(coll, filters, [f, dir], lim),
      limit: n => query(coll, filters, order, n),
      get: async () => run(),
      onSnapshot(next) { const l = () => next(run()); listeners.push(l); setTimeout(l, 30); return () => { const i = listeners.indexOf(l); if (i >= 0) listeners.splice(i, 1); }; },
      doc: id => docRef(coll + "/" + id),
    };
  }
  const db = { doc: docRef, collection: c => query(c) };
  const sample = Object.assign(async (input, opts = {}) => {
    const text = "MATCHES: Python, Django, PostgreSQL\nMISSING: Kubernetes (looks like a real gap)\nCHANGES: Put the payments API first under Experience.";
    opts.onText?.({ text: text.slice(0, 25), delta: text.slice(0, 25) });
    await new Promise(r => setTimeout(r, 300));
    return { text, truncated: false, sources: opts.webSearch ? [{ url: "https://example.com/about", title: "About us" }] : [] };
  }, { limits: async () => ({ webSearch: true }), json: async () => ({}) });
  window.sentToClaude = [];
  const comments = {
    canSendToClaude: async () => window.noChat ? "no_session" : "available",
    anchorFor: async el => { if (!el?.isConnected) throw { code: "invalid", message: "detached" }; return ({ path: "x", x: 0, y: 0 }); },
    sendToClaude: async m => { window.sentToClaude.push(m.text); return { threadId: "t", commentId: "c" }; },
  };
  window.assetsLog = [];
  const assets = {
    upload: async (b, o) => { await new Promise(r => setTimeout(r, 200)); if ((o?.type || b.type) !== "application/pdf") throw { code: "unsupported_type" }; const id = "a".repeat(31) + window.assetsLog.length; window.assetsLog.push("up " + id + " " + b.size); return { id, url: "/_blob/" + id }; },
    delete: async id => { window.assetsLog.push("del " + id); return { deleted: true }; },
  };
  if (location.search.includes("new")) store.delete("profile/me");
  window.stub = store; window.claudeRead = () => db.doc("profile/upload").delete();
  window.claude = { use: async name => { await new Promise(r => setTimeout(r, 50)); return name === "db" ? db : name === "sample" ? sample : name === "comments" ? comments : name === "assets" ? assets : null; } };
})();
