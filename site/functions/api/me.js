// GET /api/me  ->  how a key is doing.
import { keyOf, pagesPerDay, say } from "../../lib/common.js";

export async function onRequestGet({ request, env }) {
  const { key, stop } = await keyOf(request, env);
  if (stop) return stop;
  const taken = await env.DB.prepare("SELECT count(*) AS n FROM tickets WHERE key = ? AND given >= date('now')").bind(key.id).first("n");
  const { results } = await env.DB.prepare("SELECT f.state, count(*) AS n FROM findings f JOIN checks c ON c.id = f.check_id WHERE c.key = ? GROUP BY f.state").bind(key.id).all();
  return say(200, { ok: true, name: key.name, pages: key.pages, planted: key.planted, caught: key.caught, pages_per_day: pagesPerDay(key), taken_today: taken, findings: Object.fromEntries(results.map((r) => [r.state, r.n])) });
}
