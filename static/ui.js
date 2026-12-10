/* Shared interface behaviour for every page (design system companion to static/design.css):
   1. a slow, low-opacity ambient background of flowing curves and floating nodes
   2. a "← Home" back link above each tool's title
   3. an "AI is working" panel with steps and a timer while a tool generates
   It only reads the page; no tool's own JavaScript depends on it.
   It also adds the account's CSRF token to every same-site request that changes
   data, and sends the teacher to the login page if their session has ended. */
(function () {
  const nativeFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    init = init || {};
    const method = String(init.method || (input && input.method) || "GET").toUpperCase();
    const url = new URL(typeof input === "string" ? input : input.url, window.location.href);
    const sameOrigin = url.origin === window.location.origin;
    if (sameOrigin && method !== "GET" && method !== "HEAD") {
      const meta = document.querySelector('meta[name="csrf-token"]');
      const headers = new Headers(init.headers || (input && input.headers) || {});
      if (meta && !headers.has("X-CSRF-Token")) headers.set("X-CSRF-Token", meta.content);
      init = Object.assign({}, init, { headers });
    }
    return nativeFetch(input, init).then((resp) => {
      if (sameOrigin && resp.status === 401 && url.pathname.startsWith("/api/")) {
        const next = window.location.pathname + window.location.search;
        window.location.href = "/login?next=" + encodeURIComponent(next);
      }
      return resp;
    });
  };

  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- 1. Ambient background ---------- */
  function startAmbient() {
    if (reduceMotion || document.getElementById("ambientCanvas")) return; // Math in Business has its own
    const canvas = document.createElement("canvas");
    canvas.className = "sterling-ambient";
    canvas.setAttribute("aria-hidden", "true");
    document.body.prepend(canvas);
    const ctx = canvas.getContext("2d");
    let w = 0, h = 0, dpr = 1;
    const nodes = Array.from({ length: 16 }, (_, i) => ({
      x: Math.random(), y: Math.random(), r: 1.4 + Math.random() * 2.2,
      vx: (Math.random() - 0.5) * 0.00006, vy: (Math.random() - 0.5) * 0.00006,
      gold: i % 4 === 0,
    }));
    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth; h = window.innerHeight;
      canvas.width = w * dpr; canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    let last = 0;
    function frame(t) {
      if (document.hidden) { requestAnimationFrame(frame); return; }
      if (t - last < 33) { requestAnimationFrame(frame); return; } // ~30 fps is plenty
      last = t;
      ctx.clearRect(0, 0, w, h);
      const time = t * 0.00006;

      // Flowing curves (very faint navy and gold lines)
      for (let k = 0; k < 4; k++) {
        ctx.beginPath();
        const base = h * (0.22 + k * 0.2);
        const amp = 26 + k * 10;
        for (let x = -20; x <= w + 20; x += 18) {
          const y = base + Math.sin(x * 0.0032 + time * (1.3 + k * 0.25) + k) * amp
                         + Math.sin(x * 0.0011 - time * 0.9 + k * 2) * amp * 0.8;
          if (x === -20) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = k % 2 ? "rgba(184,137,51,0.09)" : "rgba(30,58,95,0.06)";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }

      // Floating nodes with faint links
      nodes.forEach((n) => {
        n.x += n.vx * 33; n.y += n.vy * 33;
        if (n.x < -0.05 || n.x > 1.05) n.vx *= -1;
        if (n.y < -0.05 || n.y > 1.05) n.vy *= -1;
      });
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const a = nodes[i], b = nodes[j];
          const dx = (a.x - b.x) * w, dy = (a.y - b.y) * h, d = Math.hypot(dx, dy);
          if (d < 190) {
            ctx.strokeStyle = `rgba(30,58,95,${0.05 * (1 - d / 190)})`;
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(a.x * w, a.y * h); ctx.lineTo(b.x * w, b.y * h); ctx.stroke();
          }
        }
      }
      nodes.forEach((n) => {
        ctx.beginPath();
        ctx.arc(n.x * w, n.y * h, n.r, 0, Math.PI * 2);
        ctx.fillStyle = n.gold ? "rgba(184,137,51,0.28)" : "rgba(30,58,95,0.16)";
        ctx.fill();
      });
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  /* ---------- 2. Back link above the page title ---------- */
  function addBackLink() {
    if (location.pathname === "/" || document.getElementById("ambientCanvas") || document.body.classList.contains("auth-body")) return; // home, Math in Business
    const kicker = document.querySelector('[class$="-kicker"]');
    const anchor = kicker || document.querySelector(".mw-head, .setup-eyebrow");
    if (!anchor || document.querySelector(".page-crumb")) return;
    const crumb = document.createElement("nav");
    crumb.className = "page-crumb";
    crumb.setAttribute("aria-label", "Back");
    crumb.innerHTML = '<a href="/"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>Home</a>';
    anchor.parentNode.insertBefore(crumb, anchor);
  }

  /* ---------- 3. "AI is working" panel ---------- */
  const STEPS = {
    cia: ["Reading your course outcomes", "Choosing question types for each Bloom's level", "Writing the questions", "Checking that the marks add up", "Preparing the answer key"],
    eval: ["Reading the question paper and answer key", "Reading the student's answers", "Marking each question", "Checking the total", "Writing feedback for the student"],
    fb: ["Reading your rubric", "Finding the student's own words for each criterion", "Writing one next step per criterion", "Keeping it short and kind"],
    plat: ["Understanding your request", "Gathering examples and sources", "Writing the draft", "Checking numbers and timings"],
    ppt: ["Planning the slide sequence", "Writing the slide content", "Adding examples and case studies", "Writing the teaching script"],
    cp: ["Writing the lesson plan", "Building the slides", "Writing the teaching script", "Creating the exit quiz"],
  };
  const TITLES = {
    cia: "Writing your question paper", eval: "Marking the answer sheet", fb: "Drafting feedback",
    plat: "Working on your request", ppt: "Building your slides", cp: "Preparing your class pack",
  };
  const OUTPUT = { cia: "#ciaThread", eval: "#evalThread", fb: "#fbThread", plat: "#platThread", ppt: "#pptThread", cp: "#packPreview" };
  let page = null; // which tool this is, found once the page has loaded

  const MAIN_BUTTONS = '[class*="-primary-btn"], .plat-send-btn';
  const ANY_BUTTONS = 'button';
  const isBusy = (b) => b.disabled && /(\.\.\.|…)\s*$/.test((b.textContent || "").trim());

  let loader = null, stepTimer = null, clock = null, started = 0;
  function showLoader() {
    if (loader || !page) return;
    const out = document.querySelector(OUTPUT[page]);
    if (!out) return;
    const steps = STEPS[page] || ["Working on it"];
    loader = document.createElement("div");
    loader.className = "ui-loader";
    loader.setAttribute("role", "status");
    loader.innerHTML =
      '<div class="ui-loader-row"><span class="ui-loader-orb" aria-hidden="true"><i></i><i></i><b></b></span>' +
      `<div><div class="ui-loader-title">${TITLES[page] || "Working on it"}…</div><div class="ui-loader-step"></div></div>` +
      '<span class="ui-loader-time">0s</span></div>' +
      '<div class="ui-loader-bar" aria-hidden="true"><span></span></div>' +
      '<div class="ui-skeleton" aria-hidden="true"><i></i><i></i><i></i><i></i></div>';
    out.parentNode.insertBefore(loader, out);
    const stepEl = loader.querySelector(".ui-loader-step");
    const timeEl = loader.querySelector(".ui-loader-time");
    let i = 0;
    stepEl.textContent = steps[0];
    stepTimer = setInterval(() => {
      i = Math.min(i + 1, steps.length - 1);
      stepEl.style.opacity = 0;
      setTimeout(() => { stepEl.textContent = steps[i]; stepEl.style.opacity = 1; }, 250);
    }, 3800);
    started = Date.now();
    clock = setInterval(() => { timeEl.textContent = `${Math.round((Date.now() - started) / 1000)}s`; }, 1000);
  }
  function hideLoader() {
    if (!loader) return;
    clearInterval(stepTimer); clearInterval(clock);
    const el = loader; loader = null;
    el.style.transition = "opacity .3s ease"; el.style.opacity = 0;
    setTimeout(() => el.remove(), 300);
  }

  function watchBusy() {
    setInterval(() => {
      let mainBusy = false;
      document.querySelectorAll(ANY_BUTTONS).forEach((b) => {
        const busy = isBusy(b);
        if (busy !== b.classList.contains("is-busy")) b.classList.toggle("is-busy", busy);
        if (busy && b.matches(MAIN_BUTTONS)) mainBusy = true;
      });
      // Slides: the main button reads "Working…" while busy; Teaching Assistant: "Running..."
      if (mainBusy) showLoader(); else hideLoader();
    }, 250);
  }

  function init() {
    page = Object.keys(OUTPUT).find((k) => document.querySelector(`.${k}-shell`)) || null;
    startAmbient();
    addBackLink();
    watchBusy();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

/* Small, safe Markdown renderer for previews: headings, bullets, numbered lists, tables, bold, italics. */
window.SterlingMarkdown = (function () {
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const inline = (t) => esc(t)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  function render(md) {
    const lines = String(md || "").replace(/\r/g, "").split("\n");
    const out = [];
    let list = null, para = [];
    const flushPara = () => { if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para = []; } };
    const flushList = () => { if (list) { out.push(`<${list.tag}>${list.items.map((i) => `<li>${inline(i)}</li>`).join("")}</${list.tag}>`); list = null; } };
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const t = line.trim();
      if (!t || /^```/.test(t) || /^-{3,}$/.test(t)) { flushPara(); flushList(); continue; }
      let m;
      if ((m = t.match(/^(#{1,6})\s+(.*)$/))) {
        flushPara(); flushList();
        const level = Math.min(m[1].length + 1, 5);
        out.push(`<h${level}>${inline(m[2])}</h${level}>`);
        continue;
      }
      if (/^\|.*\|$/.test(t)) {
        flushPara(); flushList();
        const rows = [];
        while (i < lines.length && /^\|.*\|$/.test(lines[i].trim())) { rows.push(lines[i].trim()); i++; }
        i--;
        const cells = (r) => r.slice(1, -1).split("|").map((c) => c.trim());
        const body = rows.filter((r) => !/^\|[\s:|-]+\|$/.test(r));
        if (!body.length) continue;
        const head = cells(body[0]);
        out.push(`<table><thead><tr>${head.map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>` +
          body.slice(1).map((r) => `<tr>${cells(r).map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`).join("") + "</tbody></table>");
        continue;
      }
      if ((m = t.match(/^[-*•]\s+(.*)$/)) || (m = t.match(/^\d+[.)]\s+(.*)$/))) {
        flushPara();
        const tag = /^\d/.test(t) ? "ol" : "ul";
        if (!list || list.tag !== tag) { flushList(); list = { tag, items: [] }; }
        list.items.push(m[1]);
        continue;
      }
      flushList();
      para.push(t);
    }
    flushPara(); flushList();
    return out.join("");
  }
  return { render };
})();
