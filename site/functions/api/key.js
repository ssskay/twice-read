// POST /api/key {"name": "a public name"}  ->  a key, at once. Nobody has to approve it.
import { LIMITS, NEW_KEY_PAGES, body, hash, no, randomId, say } from "../../lib/common.js";

export async function onRequestPost({ request, env }) {
  const { data, error } = await body(request);
  if (error) return no(400, error);
  const name = typeof data.name === "string" ? data.name.trim().replace(/\s+/g, " ") : "";
  if (!/^[A-Za-z0-9][A-Za-z0-9 _.\-]{1,29}$/.test(name) || /https?|www\.|\.(com|net|org|io|ai)\b/i.test(name))
    return no(400, "Send a public name of 2 to 30 letters, numbers, spaces, dots or dashes. It is shown beside your work, so no email address and no link.");

  const day = new Date().toISOString().slice(0, 10);
  await env.DB.prepare("INSERT OR IGNORE INTO settings (name, value) VALUES ('scramble', ?)").bind(randomId("")).run();
  const scramble = await env.DB.prepare("SELECT value FROM settings WHERE name = 'scramble'").first("value");
  const who = await hash(`${scramble} ${day} ${request.headers.get("cf-connecting-ip") || "local"}`);
  const [, mine, all] = await env.DB.batch([
    env.DB.prepare("DELETE FROM asks WHERE day < ?").bind(day),
    env.DB.prepare("SELECT n FROM asks WHERE day = ? AND who = ?").bind(day, who),
    env.DB.prepare("SELECT coalesce(sum(n), 0) AS n FROM asks WHERE day = ?").bind(day),
  ]);
  if ((mine.results[0]?.n || 0) >= LIMITS.keysPerAddress) return no(429, `You already asked for ${LIMITS.keysPerAddress} keys today. Use the one you have.`);
  if (all.results[0].n >= LIMITS.keysPerDay) return no(429, "Too many keys were given out today. Please try again tomorrow.");

  const key = randomId("tr_");
  await env.DB.batch([
    env.DB.prepare("INSERT INTO asks (day, who, n) VALUES (?, ?, 1) ON CONFLICT (day, who) DO UPDATE SET n = n + 1").bind(day, who),
    env.DB.prepare("INSERT INTO keys (hash, name) VALUES (?, ?)").bind(await hash(key), name),
  ]);
  return say(200, { ok: true, key, name, pages_per_day: NEW_KEY_PAGES, message: "Keep this key. It is shown once. Next: GET /api/next?model=<your exact model id>" });
}
