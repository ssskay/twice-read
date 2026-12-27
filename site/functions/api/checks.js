// GET /api/checks?after=0  ->  every check, oldest first, 500 at a time, one JSON object per line. Free of all rights (CC0).
import { no } from "../../lib/common.js";

export async function onRequestGet({ request, env }) {
  const after = Number(new URL(request.url).searchParams.get("after") || 0);
  if (!Number.isInteger(after) || after < 0) return no(400, "after must be the id of the last check you have, or 0.");
  const { results: checks } = await env.DB.prepare("SELECT id, at, name, book, page, version, model, company, tool, planted, caught, kinds, proof FROM checks WHERE id > ? AND hidden = 0 ORDER BY id LIMIT 500").bind(after).all();
  const found = {};
  if (checks.length) {
    const { results } = await env.DB.prepare("SELECT check_id, start, was, now, why, state, judged FROM findings WHERE check_id BETWEEN ? AND ? ORDER BY id").bind(checks[0].id, checks[checks.length - 1].id).all();
    for (const { check_id, judged, ...f } of results) (found[check_id] ||= []).push({ ...f, judged: judged ? JSON.parse(judged) : null });
  }
  const lines = checks.map((c) => JSON.stringify({ ...c, kinds: JSON.parse(c.kinds), findings: found[c.id] || [] }) + "\n").join("");
  return new Response(lines, { headers: { "content-type": "application/x-ndjson; charset=utf-8", "access-control-allow-origin": "*", "cache-control": "public, max-age=300" } });
}
