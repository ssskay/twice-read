// Saves one reader's report of a typing mistake. It keeps no name, email or network address.
// A report never changes a book. It is checked against the scan first.
const say = (status, message) => new Response(JSON.stringify({ ok: status === 200, message }), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const text = (v, max) => (typeof v === "string" ? v.trim().slice(0, max) : "");
export async function onRequestPost({ request, env }) {
  if (request.headers.get("origin") !== new URL(request.url).origin) return say(403, "Reports come from the book pages only.");
  if (Number(request.headers.get("content-length") || 0) > 12000) return say(413, "That report is too long.");
  let d;
  try { d = await request.json(); } catch { return say(400, "That report could not be read."); }
  if (!d || typeof d !== "object") return say(400, "That report could not be read.");
  if (d.website) return say(200, "Saved."); // a hidden box that only automatic form fillers use
  const book = text(d.book, 80), page = text(d.page, 6), was = text(d.was, 1500), now = text(d.now, 1500);
  if (!/^\d{4}-[a-z0-9-]+$/.test(book) || !/^(s\d{3,4})?$/.test(page)) return say(400, "That report does not name a page of a book here.");
  if (now.length < 1) return say(400, "Please write what it should say.");
  const n = await env.DB.prepare("SELECT count(*) AS n FROM reports WHERE at > datetime('now', '-1 hour')").first("n");
  if (n >= 300) return say(429, "Too many reports are arriving right now. Please try again in an hour.");
  await env.DB.prepare("INSERT INTO reports (book, page, was, now) VALUES (?, ?, ?, ?)").bind(book, page, was, now).run();
  return say(200, "Saved.");
}
