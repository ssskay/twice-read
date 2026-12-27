// GET /api/results  ->  the numbers on the results page. Kept for ten minutes, so many readers cost one look at the database.
import { say } from "../../lib/common.js";

export async function onRequestGet({ request, env, waitUntil }) {
  const cache = caches.default, id = new Request(new URL("/api/results", request.url));
  const kept = await cache.match(id);
  if (kept) return kept;
  const q = (sql) => env.DB.prepare(sql);
  const [total, models, kinds, people, findings, recent, pages] = (await env.DB.batch([
    q("SELECT count(*) AS checks, coalesce(sum(planted), 0) AS planted, coalesce(sum(caught), 0) AS caught, count(DISTINCT model) AS models, count(DISTINCT key) AS keys FROM checks WHERE hidden = 0"),
    q("SELECT model, company, count(*) AS checks, sum(planted) AS planted, sum(caught) AS caught FROM checks WHERE hidden = 0 GROUP BY model, company ORDER BY checks DESC LIMIT 30"),
    q("SELECT k.key AS kind, sum(json_extract(k.value, '$[0]')) AS caught, sum(json_extract(k.value, '$[1]')) AS planted FROM checks c, json_each(c.kinds) k WHERE c.hidden = 0 GROUP BY k.key ORDER BY planted DESC"),
    q("SELECT name, pages, planted, caught FROM keys WHERE state = 'on' AND pages > 0 AND caught * 2 >= planted ORDER BY pages DESC, caught DESC LIMIT 50"),
    q("SELECT f.state, count(*) AS n FROM findings f JOIN checks c ON c.id = f.check_id WHERE c.hidden = 0 GROUP BY f.state"),
    q("SELECT c.at, c.name, c.model, c.book, c.page, c.planted, c.caught, (SELECT count(*) FROM findings f WHERE f.check_id = c.id) AS found FROM checks c WHERE c.hidden = 0 ORDER BY c.id DESC LIMIT 20"),
    q("SELECT count(*) AS pages, coalesce(sum(checks > 0), 0) AS checked FROM pages"),
  ])).map((r) => r.results);
  const answer = say(200, { ok: true, total: total[0], pages: pages[0], models, kinds, people, findings: Object.fromEntries(findings.map((f) => [f.state, f.n])), recent }, { "cache-control": "public, max-age=600" });
  waitUntil(cache.put(id, answer.clone()));
  return answer;
}
