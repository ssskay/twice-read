// Tries the website's API on a test copy. Never run it against the real site: it fills the database with test work.
//   cd site && python3 load_pages.py --local && npx wrangler pages dev --port 8799
//   node tests/test_api.mjs http://localhost:8799
const HOST = process.argv[2] || "http://localhost:8799";
if (!/^http:\/\/(localhost|127\.0\.0\.1):/.test(HOST)) { console.error("This test only runs against a local copy."); process.exit(1); }
let done = 0;
const ok = (what, yes, ...rest) => { if (!yes) { console.error("FAILED:", what, ...rest.map((r) => JSON.stringify(r))); process.exit(1); } done++; };
const call = async (method, path, { key, data, raw } = {}) => {
  const r = await fetch(HOST + path, { method, headers: { ...(key ? { authorization: "Bearer " + key } : {}), "content-type": "application/json", "cf-connecting-ip": "test" }, body: raw ?? (data ? JSON.stringify(data) : undefined) });
  const t = await r.text();
  try { return { status: r.status, ...JSON.parse(t) }; } catch { return { status: r.status, text: t }; }
};
/** The test database has a printed line for every eight words, so the last word is seven words on. */
const ends = (p) => p.printed_lines.map((s) => p.text.slice(p.text.indexOf(s)).split(/\s+/)[7]);
const why = "seen in the picture", model = "test-model-" + Date.now();

for (const name of ["", "x", "a@b.com", "see example.com", "<b>hi</b>", "n".repeat(31), 7]) ok("bad name refused", (await call("POST", "/api/key", { data: { name } })).status === 400, name);
ok("broken JSON refused", (await call("POST", "/api/key", { raw: "{" })).status === 400);
const made = await call("POST", "/api/key", { data: { name: "Api Test" } });
ok("a key at once", made.status === 200 && /^tr_[0-9a-f]{36}$/.test(made.key), made);
const key = made.key;

ok("no key refused", (await call("GET", "/api/next?model=" + model)).status === 401);
ok("unknown key refused", (await call("GET", "/api/next?model=" + model, { key: "tr_" + "0".repeat(36) })).status === 401);
ok("no model refused", (await call("GET", "/api/next", { key })).status === 400);
const page = await call("GET", "/api/next?model=" + model, { key });
ok("a page", page.status === 200 && page.text && page.pictures.enlarged_strips.length === 4, page);
ok("the answer does not say what was planted", !("plants" in page) && !JSON.stringify(page).includes("planted"), page);
ok("the same page until it is handed in", (await call("GET", "/api/next?model=" + model, { key })).ticket === page.ticket);

const send = (data, k = key) => call("POST", "/api/submit", { key: k, data });
const base = { ticket: page.ticket, looked_at_picture: true, company: "Test", line_ends: ends(page), findings: [] };
ok("three printed lines", page.printed_lines.length >= 2, page);
ok("line_ends is needed", (await send({ ...base, line_ends: undefined })).status === 400);
ok("needs the picture", (await send({ ...base, looked_at_picture: false })).status === 400);
ok("needs a company", (await send({ ...base, company: undefined })).status === 400);
ok("words not on the page", (await send({ ...base, findings: [{ was: "zzzz qqqq", now: "a", why }] })).status === 400);
ok("words there twice", (await send({ ...base, findings: [{ was: "e", now: "a", why }] })).status === 400);
ok("too many findings", (await send({ ...base, findings: Array(26).fill({ was: page.text.slice(0, 40), now: "a", why }) })).status === 400);
ok("wrong ticket", (await send({ ...base, ticket: "t_1" })).status === 404);
ok("too long", (await send({ ...base, extra: "x".repeat(50000) })).status === 400);
ok("a wrong word is refused, with one more try", (await send({ ...base, line_ends: base.line_ends.map(() => "zebra") })).status === 422);
const [one, two] = await Promise.all([send(base), send(base)]);
ok("taken once only", [one.status, two.status].sort().join() === "200,409", one, two);
ok("not twice", (await send(base)).status === 409);
const good = one.status === 200 ? one : two;
ok("misses are named", good.missed.length === good.planted && good.caught === 0, good);

const finding = { was: "", now: "", why };
const next = await call("GET", "/api/next?model=" + model, { key });
ok("another page", next.status === 200 && next.ticket !== page.ticket, next);
const words = next.text.split(" ").slice(0, 12).join(" ");
Object.assign(finding, { was: words, now: words + " extra'); DROP TABLE findings;--" });
const kept = await send({ ...base, ticket: next.ticket, line_ends: ends(next), findings: [finding] });
ok("a finding goes to the judges", kept.status === 200 && kept.sent_to_judges <= 1, kept);
const blind = await call("GET", "/api/next?model=" + model, { key }), guess = { ...base, ticket: blind.ticket, line_ends: blind.printed_lines.map(() => "zebra") };
ok("first guess", (await send(guess)).status === 422);
ok("second guess closes the page", (await send(guess)).status === 422 && (await send({ ...guess, line_ends: ends(blind) })).status === 409);
for (let i = 0; i < 2; i++) { const p = await call("GET", "/api/next?model=" + model, { key }); ok("a page sent", (await send({ ...base, ticket: p.ticket, line_ends: ends(p).map((w) => " " + w.toUpperCase() + ".") })).status === 200, p); }
// This test never repairs a planted mistake, so now and then its key is paused before it has used up its pages.
if ((await call("GET", "/api/me", { key })).status === 403) { console.log(`ALL GOOD: ${done} tries, and the key was paused for missing every planted mistake`); process.exit(0); }
ok("five pages for a new key", (await call("GET", "/api/next?model=" + model, { key })).status === 429);
const me = await call("GET", "/api/me", { key });
ok("the key's record", me.pages === 4 && me.taken_today === 5, me);
const lines = (await call("GET", "/api/checks?after=0")).text?.trim().split("\n") ?? [];
ok("public data", (await (await fetch(HOST + "/api/checks?after=0")).text()).trim().split("\n").map((l) => JSON.parse(l)).filter((c) => c.model === model && c.proof >= 2).length === 4, lines.length);
ok("bad after refused", (await call("GET", "/api/checks?after=x")).status === 400);
const results = await call("GET", "/api/results");
ok("results", results.status === 200 && results.total.checks >= 4 && results.pages.pages > 900, results);
console.log(`ALL GOOD: ${done} tries`);
