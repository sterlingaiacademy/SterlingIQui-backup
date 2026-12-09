/* My Work: saves each finished output in this browser (IndexedDB) so a teacher
   can reopen it after a refresh or on another day. Nothing leaves the computer.

   Each tool calls SterlingHistory.save({ id, tool, title, summary, state })
   after a reply; the same id is reused until the teacher starts something new,
   so one paper / deck / evaluation is one entry that updates as they refine it. */
(function () {
  const DB_NAME = "sterling-my-work";
  const STORE = "items";
  const MAX_ITEMS = 300;

  const TOOLS = {
    ppt: { label: "Slides & Teaching Script", url: "/ppt-builder" },
    classpack: { label: "Class Pack", url: "/class-pack" },
    platform: { label: "Teaching Assistant", url: "/platform" },
    cia: { label: "Question Paper", url: "/cia-setter" },
    evaluator: { label: "Answer Sheet Marking", url: "/answer-evaluator" },
    batch: { label: "Class Marking", url: "/answer-evaluator" },
    feedback: { label: "Assignment Feedback", url: "/feedback-automation" },
  };

  let dbPromise = null;
  function openDb() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise((resolve, reject) => {
      if (!window.indexedDB) return reject(new Error("This browser cannot save work."));
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => {
        const store = req.result.createObjectStore(STORE, { keyPath: "id" });
        store.createIndex("updatedAt", "updatedAt");
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
    return dbPromise;
  }

  function run(mode, fn) {
    return openDb().then(
      (db) =>
        new Promise((resolve, reject) => {
          const tx = db.transaction(STORE, mode);
          const result = fn(tx.objectStore(STORE));
          tx.oncomplete = () => resolve(result && "result" in result ? result.result : undefined);
          tx.onerror = () => reject(tx.error);
          tx.onabort = () => reject(tx.error);
        })
    );
  }

  function newId() {
    return `w${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
  }

  function list() {
    return run("readonly", (s) => s.getAll()).then((items) =>
      (items || []).sort((a, b) => b.updatedAt - a.updatedAt)
    );
  }

  function get(id) {
    return run("readonly", (s) => s.get(id));
  }

  function remove(id) {
    return run("readwrite", (s) => s.delete(id));
  }

  function plainSummary(text, max = 180) {
    const flat = String(text || "")
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/[#*_`>|]/g, " ")
      .replace(/-{3,}/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    return flat.length > max ? `${flat.slice(0, max - 1).trim()}…` : flat;
  }

  async function prune() {
    const items = await list();
    if (items.length <= MAX_ITEMS) return;
    const extra = items.slice(MAX_ITEMS);
    await run("readwrite", (s) => extra.forEach((it) => s.delete(it.id)));
  }

  async function save(entry) {
    const id = entry.id || newId();
    let existing = null;
    try {
      existing = await get(id);
    } catch (_) {}
    const now = Date.now();
    const item = {
      id,
      tool: entry.tool,
      title: (entry.title || "Untitled").slice(0, 160),
      summary: plainSummary(entry.summary || ""),
      state: entry.state || {},
      createdAt: existing ? existing.createdAt : now,
      updatedAt: now,
    };
    await run("readwrite", (s) => s.put(item));
    prune().catch(() => {});
    if (!entry.quiet) showToast(existing ? "Updated in My Work" : "Saved to My Work");
    return id;
  }

  /* Save without ever breaking the tool if storage is full or blocked. */
  function saveQuietly(entry) {
    return save(entry).catch((err) => {
      console.warn("My Work: could not save", err);
      return entry.id || null;
    });
  }

  function openIdFromUrl() {
    try {
      return new URLSearchParams(window.location.search).get("open");
    } catch (_) {
      return null;
    }
  }

  /* Remove ?open= so a refresh after "New" doesn't reload the old item. */
  function clearOpenParam() {
    if (!openIdFromUrl()) return;
    const url = new URL(window.location.href);
    url.searchParams.delete("open");
    window.history.replaceState(null, "", url.pathname + url.search + url.hash);
  }

  /* Form helpers: remember what the teacher typed so exports (which read the
     form) still work after reopening. File inputs are skipped. */
  function captureFields(ids) {
    const out = {};
    ids.forEach((id) => {
      const el = document.getElementById(id);
      if (!el) return;
      out[id] = el.type === "checkbox" ? el.checked : el.value;
    });
    return out;
  }

  function restoreFields(fields) {
    Object.entries(fields || {}).forEach(([id, value]) => {
      const el = document.getElementById(id);
      if (!el || el.type === "file") return;
      if (el.type === "checkbox") el.checked = Boolean(value);
      else if (el.tagName === "SELECT" && value && !Array.from(el.options).some((o) => o.value === value)) {
        // e.g. a programme that is no longer in the college setup: keep it selectable
        const opt = document.createElement("option");
        opt.value = value;
        opt.textContent = value;
        el.appendChild(opt);
        el.value = value;
      } else el.value = value;
    });
  }

  function firstLine(text, max = 90) {
    const line = String(text || "").split("\n").find((l) => l.trim()) || "";
    const clean = line.replace(/^[A-Za-z /]{1,40}:\s*/, "").trim() || line.trim();
    return clean.length > max ? `${clean.slice(0, max - 1)}…` : clean;
  }

  function openUrl(item) {
    const tool = TOOLS[item.tool];
    return tool ? `${tool.url}?open=${encodeURIComponent(item.id)}` : "/";
  }

  function formatWhen(ts) {
    const d = new Date(ts);
    const now = new Date();
    const time = d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    const dayMs = 86400000;
    const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    if (ts >= startOfToday) return `Today, ${time}`;
    if (ts >= startOfToday - dayMs) return `Yesterday, ${time}`;
    const sameYear = d.getFullYear() === now.getFullYear();
    return d.toLocaleDateString([], { day: "numeric", month: "short", year: sameYear ? undefined : "numeric" });
  }

  let toastTimer = null;
  function showToast(text) {
    let el = document.getElementById("myWorkToast");
    if (!el) {
      el = document.createElement("a");
      el.id = "myWorkToast";
      el.href = "/my-work";
      el.className = "my-work-toast";
      el.setAttribute("role", "status");
      document.body.appendChild(el);
    }
    el.textContent = `✓ ${text}`;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  window.SterlingHistory = {
    TOOLS,
    newId,
    list,
    get,
    remove,
    save: saveQuietly,
    openIdFromUrl,
    clearOpenParam,
    captureFields,
    restoreFields,
    firstLine,
    plainSummary,
    openUrl,
    formatWhen,
  };
})();
