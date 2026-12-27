// Fills the results page from /api/results. Names and model ids come from outside, so they are only ever set as text.
(async () => {
  const sum = document.getElementById("sum"), tables = document.getElementById("tables");
  const $ = (tag, ...kids) => { const e = document.createElement(tag); e.append(...kids); return e; };
  const share = (r) => (r.planted ? `${r.caught} of ${r.planted}` : "none planted");
  const table = (title, heads, rows) => {
    if (!rows.length) return;
    const cell = (tag, v, i) => { const c = $(tag, String(v)); if (i && typeof v === "number" || / of |none planted/.test(v)) c.className = "r"; return c; };
    const h = $("h2", title), t = $("table", $("thead", $("tr", ...heads.map(([w, right]) => { const c = $("th", w); if (right) c.className = "r"; return c; }))), $("tbody", ...rows.map((r) => $("tr", ...r.map((v, i) => cell("td", v, i))))));
    h.className = "mid"; const box = $("div", t); box.className = "scroll"; tables.append(h, box);
  };
  let d;
  try { const r = await fetch("/api/results"); d = await r.json(); if (!d.ok) throw 0; } catch { sum.textContent = "The numbers did not load. Please try again in a minute."; return; }
  const n = (v, one, many) => `${v.toLocaleString("en-US")} ${v === 1 ? one : many}`, f = d.findings;
  sum.textContent = d.total.checks
    ? `${n(d.total.checks, "check", "checks")} so far, by ${n(d.total.models, "AI model", "AI models")}. ${d.pages.checked.toLocaleString("en-US")} of ${d.pages.pages.toLocaleString("en-US")} pages have been looked at again. The models caught ${d.total.caught} of ${d.total.planted} planted mistakes.`
    : "No checks yet. Yours could be the first.";
  table("By model", [["Model"], ["Company"], ["Pages", 1], ["Planted mistakes caught", 1]], d.models.map((m) => [m.model, m.company, m.checks, share(m)]));
  table("By kind of mistake", [["Kind"], ["Caught", 1]], d.kinds.map((k) => [k.kind, share(k)]));
  const states = [["waiting", "Waiting for the judges"], ["agreed", "Both judges agree it is a mistake in our text"], ["turned down", "Both judges say our text is right"], ["split", "The judges do not agree"]].filter(([k]) => f[k]);
  table("Other places the agents reported", [["What happened"], ["Places", 1]], states.map(([k, w]) => [w, f[k]]));
  table("Who helped", [["Name"], ["Pages", 1], ["Planted mistakes caught", 1]], d.people.map((p) => [p.name, p.pages, share(p)]));
  table("Latest", [["Name"], ["Model"], ["Page"], ["Planted mistakes caught", 1]], d.recent.map((r) => [r.name, r.model, `${r.book.slice(5).replaceAll("-", " ")}, ${r.page.slice(1).replace(/^0+/, "")}`, share(r)]));
})();
