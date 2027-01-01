// The scan beside the text, and the box for reporting a mistake.
(() => {
  const body = document.body, book = body.dataset.book, scan = body.dataset.scan, first = +body.dataset.first, last = +body.dataset.last;
  const $ = (tag, attrs = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) k in e ? (e[k] = v) : e.setAttribute(k, v); e.append(...kids); return e; };
  const num = (s) => +s.slice(1), name = (n) => "s" + String(n).padStart(3, "0");
  const ndl = body.dataset.from === "ndl", library = ndl ? "National Diet Library" : "Internet Archive";
  const photo = (n, big) => ndl
    ? `https://dl.ndl.go.jp/api/iiif/${scan}/R${String(n).padStart(7, "0")}/full/${big ? "full" : "1600,"}/0/default.jpg`
    : `https://archive.org/download/${scan}/page/leaf${n}${big ? "" : "_w900"}.jpg`;
  const marks = [...document.querySelectorAll(".pm")].map((e) => ({ e, n: num(e.id) }));
  const wide = matchMedia("(min-width:1000px)");
  let shown = 0, picked = null, scrolled = null;

  // ---- the scan
  const img = $("img", { alt: "" }), wait = $("p", { className: "wait", textContent: "Loading the scan" }), label = $("strong"), full = $("a", { target: "_blank", rel: "noopener", textContent: "Full size" });
  const button = (t, f, cls = "") => $("button", { type: "button", textContent: t, onclick: f, className: cls });
  const back = button("Previous", () => show(shown - 1)), next = button("Next", () => show(shown + 1));
  const panel = $("aside", { className: "s scanview", hidden: true, "aria-label": "Scan of the page" },
    $("div", { className: "tools" }, label, back, next, full, button("Report a mistake", () => report("", name(shown))), button("Close", close, "main")), $("div", { className: "sheet" }, wait, img));
  img.onload = () => { wait.hidden = true; img.hidden = false; for (const n of [shown + 1, shown - 1]) if (n >= first && n <= last) new Image().src = photo(n); };
  img.onerror = () => { wait.textContent = `The scan did not load. The ${library} may be busy.`; };
  function show(n) {
    n = Math.min(last, Math.max(first, n)); if (n === shown) return;
    shown = n; label.textContent = "Scan page " + n; img.hidden = true; wait.hidden = false; wait.textContent = "Loading the scan"; img.src = photo(n); img.alt = "Photograph of scan page " + n; full.href = photo(n, true);
    back.disabled = n <= first; next.disabled = n >= last; panel.querySelector(".sheet").scrollTop = 0;
  }
  function here() { let m = marks[0]; for (const x of marks) { if (x.e.getBoundingClientRect().top > innerHeight * 0.4) break; m = x; } return m; }
  function open(n) {
    const keep = here(), y = keep && keep.e.getBoundingClientRect().top, up = scrollY < document.getElementById("read").offsetTop;
    panel.hidden = false; body.classList.add("compare"); show(n || (keep ? keep.n : first));
    if (wide.matches && keep) { if (up && !n) keep.e.scrollIntoView({ block: "start" }); else scrollBy(0, keep.e.getBoundingClientRect().top - y); }
    scrolled = here(); panel.querySelector(".main").focus({ preventScroll: true });
  }
  function close() { const k = here(), y = k && k.e.getBoundingClientRect().top; panel.hidden = true; body.classList.remove("compare"); if (k) scrollBy(0, k.e.getBoundingClientRect().top - y); }
  for (const { e, n } of marks) e.append($("button", { type: "button", textContent: n, title: "Show scan page " + n, "aria-label": "Show scan page " + n, onclick: () => open(n) }));
  document.querySelectorAll("[data-compare]").forEach((b) => { b.hidden = false; b.onclick = () => open(); });
  let tick = 0; addEventListener("scroll", () => { if (!tick) tick = requestAnimationFrame(() => { tick = 0; if (!panel.hidden && wide.matches) { const m = here(); if (m && m !== scrolled) { scrolled = m; show(m.n); } } }); }, { passive: true });

  // ---- reporting a mistake
  // the selected words without the small reading kana, which would be mixed into the sentence
  const words = (s) => { if (!s.rangeCount || !document.querySelector("rt")) return s.toString(); const d = s.getRangeAt(0).cloneContents(); d.querySelectorAll("rt, .pm").forEach((e) => e.remove()); return d.textContent; };
  const float = button("Report a mistake", () => picked && report(picked.was, picked.page), "float"); float.hidden = true;
  float.onpointerdown = (e) => e.preventDefault();
  document.addEventListener("selectionchange", () => {
    if (box.open) return; const s = getSelection(), t = words(s).replace(/\s+/g, " ").trim(), n = s.rangeCount && s.getRangeAt(0).startContainer, el = n && (n.nodeType === 1 ? n : n.parentElement);
    if (t.length < 2 || !el || !el.closest("body.read>section, body.read>div:not(.s)") || el.closest("#about, #about-ja")) { float.hidden = true; return; }
    const r = s.getRangeAt(0); let page = ""; for (const m of marks) { if (r.comparePoint(m.e, 0) >= 0) break; page = name(m.n); }
    picked = { was: t.slice(0, 1500), page }; float.hidden = false;
  });
  const quote = $("blockquote"), where = $("p"), field = $("textarea", { rows: 4, required: true, maxLength: 1500, id: "fix" }), trap = $("input", { name: "website", tabIndex: -1, autocomplete: "off", className: "trap", "aria-hidden": "true" }), msg = $("p", { className: "msg", role: "status" }), send = $("button", { className: "main", textContent: "Send" }), ask = $("label", { htmlFor: "fix" });
  const who = body.dataset.contact, answer = who ? [" To get an answer, write to ", $("a", { href: "mailto:" + who, textContent: who }), "."] : [], look = button("Show the scan", () => { box.close(); open(num(current.page || name(first))); });
  const form = $("form", { onsubmit: go }, $("h2", { textContent: "Report a mistake" }), where, quote, ask, field, trap, msg, $("div", { className: "go" }, send, look, button("Cancel", () => box.close())), $("p", { className: "small" }, "Your report is saved without your name. An AI checks it against the scan before anything changes.", ...answer));
  const box = $("dialog", { className: "s report" }, form); let current = {};
  function report(was, page) {
    current = { was, page }; float.hidden = true; quote.hidden = !was; quote.textContent = was; where.textContent = page ? "Scan page " + num(page) : ""; ask.textContent = was ? "What should it say?" : "What is wrong on this page?";
    field.value = ""; msg.textContent = ""; send.disabled = false; look.hidden = !page || !panel.hidden; if (!box.open) box.showModal(); field.focus();
  }
  async function go(e) {
    e.preventDefault(); send.disabled = true; msg.textContent = "Sending";
    try {
      const r = await fetch("/api/report", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ book, page: current.page, was: current.was, now: field.value, website: trap.value }) }), d = await r.json();
      if (!r.ok) throw new Error(d.message); msg.textContent = "Saved. Thank you."; setTimeout(() => box.close(), 1600);
    } catch (x) { send.disabled = false; msg.textContent = (x instanceof SyntaxError || x instanceof TypeError ? "It did not send." : x.message) + " Your words are still in the box."; }
  }
  body.append(panel, float, box);
  document.querySelectorAll("[data-tip]").forEach((e) => { e.hidden = false; });
  addEventListener("keydown", (e) => { if (e.key === "Escape" && !box.open && !panel.hidden) close(); });
})();
