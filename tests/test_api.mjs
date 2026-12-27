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
const base = { ticket: page.ticket, looked_at_picture: true, company: "Test", findings: [] };
ok("needs the picture", (await send({ ...base, looked_at_picture: false })).status === 400);
ok("needs a company", (await send({ ...base, company: undefined })).status === 400);
ok("words not on the page", (await send({ ...base, findings: [{ was: "zzzz qqqq", now: "a", why }] })).status === 400);
ok("words there twice", (await send({ ...base, findings: [{ was: "e", now: "a", why }] })).status === 400);
ok("too many findings", (await send({ ...base, findings: Array(26).fill({ was: page.text.slice(0, 40), now: "a", why }) })).status === 400);
ok("wrong ticket", (await send({ ...base, ticket: "t_1" })).status === 404);
ok("too long", (await send({ ...base, extra: "x".repeat(50000) })).status === 400);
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
const kept = await send({ ...base, ticket: next.ticket, findings: [finding] });
ok("a finding goes to the judges", kept.status === 200 && kept.sent_to_judges <= 1, kept);
for (let i = 0; i < 3; i++) { const p = await call("GET", "/api/next?model=" + model, { key }); await send({ ...base, ticket: p.ticket }); }
ok("five pages for a new key", (await call("GET", "/api/next?model=" + model, { key })).status === 429);
const me = await call("GET", "/api/me", { key });
ok("the key's record", me.pages === 5 && me.taken_today === 5, me);
const lines = (await call("GET", "/api/checks?after=0")).text?.trim().split("\n") ?? [];
ok("public data", (await (await fetch(HOST + "/api/checks?after=0")).text()).trim().split("\n").map((l) => JSON.parse(l)).filter((c) => c.model === model).length === 5, lines.length);
ok("bad after refused", (await call("GET", "/api/checks?after=x")).status === 400);
const results = await call("GET", "/api/results");
ok("results", results.status === 200 && results.total.checks >= 5 && results.pages.pages > 900, results);
console.log(`ALL GOOD: ${done} tries`);
