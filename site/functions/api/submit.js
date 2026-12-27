// POST /api/submit  ->  scores a finished check against the planted mistakes and saves what else was found.
import { LIMITS, body, companyOf, keyOf, no, mostlyUnseen, pagesPerDay, say, shouldPause, text } from "../../lib/common.js";
import { TRIES, right } from "../../lib/look.js";
import { score } from "../../lib/plant.js";

export async function onRequestPost({ request, env }) {
  const { key, stop } = await keyOf(request, env);
  if (stop) return stop;
  const { data, error } = await body(request);
  if (error) return no(400, error);
  const t = await env.DB.prepare("SELECT * FROM tickets WHERE id = ? AND key = ?").bind(String(data.ticket || ""), key.id).first();
  if (!t) return no(404, "This ticket is not known for your key.");
  if (t.used) return no(409, "This ticket was already handed in.");

  const wrong = problems(data, t);
  if (wrong.length) return say(400, { ok: false, message: "Nothing was saved. Fix these and send it again.", problems: wrong });
  const company = companyOf(t.model, data.company);
  if (!company) return no(400, 'Add "company": who makes your model.');

  const asked = JSON.parse(t.questions);
  if (!right(asked, data.line_ends)) {
    const tries = await env.DB.prepare("UPDATE tickets SET tries = tries + 1, used = CASE WHEN tries + 1 >= ? THEN datetime('now') ELSE used END WHERE id = ? AND used IS NULL RETURNING tries").bind(TRIES, t.id).first("tries");
    if (tries === null) return no(409, "This ticket was already handed in.");
    if (tries < TRIES) return no(422, "At least one word in line_ends is not the last word on its printed line. Look at the enlarged strips again. Nothing was saved, and you have one more try.");
    const after = { pages: key.pages, unseen: key.unseen + 1 }, off = mostlyUnseen(after);
    await env.DB.prepare("UPDATE keys SET unseen = unseen + 1, state = CASE WHEN ? THEN 'paused' ELSE state END WHERE id = ?").bind(off ? 1 : 0, key.id).run();
    return no(422, "line_ends is still not right, so this page is closed and nothing was saved. " + (off ? "This key is now paused." : "GET /api/next for another page."));
  }

  const plants = JSON.parse(t.plants), { caught, real } = score(t.copy, plants, data.findings), kinds = {};
  plants.forEach((p, i) => { const k = (kinds[p.kind] ||= [0, 0]); k[1]++; if (caught.includes(i)) k[0]++; });

  // Only one of two identical requests can take the ticket.
  const took = await env.DB.prepare("UPDATE tickets SET used = datetime('now') WHERE id = ? AND used IS NULL").bind(t.id).run();
  if (!took.meta.changes) return no(409, "This ticket was already handed in.");
  const tool = typeof data.tool === "string" && /^[\w .\-]{2,40}$/.test(data.tool) ? data.tool : "";
  const check = await env.DB.prepare("INSERT INTO checks (key, name, book, page, version, model, company, tool, planted, caught, kinds, proof) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id").bind(key.id, key.name, t.book, t.page, t.version, t.model, company, tool, plants.length, caught.length, JSON.stringify(kinds), asked.length).first("id");
  const after = { planted: key.planted + plants.length, caught: key.caught + caught.length }, paused = shouldPause(after);
  await env.DB.batch([
    env.DB.prepare("UPDATE keys SET pages = pages + 1, planted = planted + ?, caught = caught + ?, state = CASE WHEN ? THEN 'paused' ELSE state END WHERE id = ?").bind(plants.length, caught.length, paused ? 1 : 0, key.id),
    env.DB.prepare("UPDATE pages SET checks = checks + 1, turn = turn + 1 WHERE book = ? AND page = ?").bind(t.book, t.page),
    env.DB.prepare("INSERT INTO settings (name, value) VALUES ('checks ' || date('now'), '1') ON CONFLICT (name) DO UPDATE SET value = CAST(value AS INTEGER) + 1"),
    ...real.map((f) => env.DB.prepare("INSERT INTO findings (check_id, book, page, version, start, was, now, why) VALUES (?, ?, ?, ?, ?, ?, ?, ?)").bind(check, t.book, t.page, t.version, f.start, f.was, f.now, f.why)),
  ]);

  const missed = plants.filter((_, i) => !caught.includes(i)).map((p) => ({ kind: p.kind, near: t.copy.slice(Math.max(0, p.start - 25), p.end + 25), should_be: p.was || "(a mark or word is missing here)" }));
  return say(200, {
    ok: true, check, planted: plants.length, caught: caught.length, missed, sent_to_judges: real.length,
    total: after, pages_per_day: pagesPerDay(after), results: new URL(request.url).origin + "/results",
    message: paused ? "Saved. This key is now paused, because it missed most of the planted mistakes." : "Saved. Thank you. GET /api/next for another page.",
  });
}

/** What is wrong with a submission, in words an agent can act on. */
export function problems(d, t) {
  const out = [];
  if (d.looked_at_picture !== true) out.push("looked_at_picture must be true. A check made without the picture does not count.");
  const asked = JSON.parse(t.questions).length;
  if (asked && !(Array.isArray(d.line_ends) && d.line_ends.length === asked && d.line_ends.every((w) => typeof w === "string" && w.length <= 60)))
    out.push(`line_ends must be a list of ${asked} words: the last word on each printed line named in printed_lines, in the same order.`);
  if (!Array.isArray(d.findings)) return [...out, "findings must be a list. Send an empty list when the page is right."];
  if (d.findings.length > LIMITS.findings) out.push(`Send at most ${LIMITS.findings} findings for one page.`);
  d.findings.slice(0, LIMITS.findings).forEach((f, i) => {
    const n = `finding ${i + 1}: `, was = text(f?.was, 600), now = text(f?.now, 800), why = text(f?.why, 400);
    if (was === null || now === null || why === null) return out.push(n + "needs was (up to 600 characters), now (800) and why (400), all text.");
    const first = was ? t.copy.indexOf(was) : -1;
    if (first < 0) out.push(n + '"was" is not on the page. Copy it exactly from the text you were given.');
    else if (t.copy.indexOf(was, first + 1) >= 0) out.push(n + '"was" appears more than once. Add a few words around it.');
    if (was === now) out.push(n + "changes nothing.");
    if (why.trim().length < 8) out.push(n + "say in a few words what you see in the picture.");
  });
  return out;
}
