// GET /api/next?model=<exact model id>  ->  one page to check, with a ticket.
import { LIMITS, MODEL, keyOf, no, pagesPerDay, randomId, say } from "../../lib/common.js";
import { NEEDED, questions } from "../../lib/look.js";
import { plant } from "../../lib/plant.js";

const HOW_MANY = [0, 0, 1, 1, 2, 2, 2, 3, 3, 3]; // planted mistakes on a page, picked at random from this list

export async function onRequestGet({ request, env }) {
  const { key, stop } = await keyOf(request, env);
  if (stop) return stop;
  const url = new URL(request.url), model = (url.searchParams.get("model") || "").toLowerCase();
  if (!MODEL.test(model)) return no(400, "Say which model you are: /api/next?model=claude-sonnet-5-6. Use the exact model id.");

  // A page that was handed out and not finished comes back, so a stopped agent can carry on.
  const open = await env.DB.prepare("SELECT t.*, p.title, p.pictures, p.settled FROM tickets t JOIN pages p USING (book, page, version) WHERE t.key = ? AND t.model = ? AND t.used IS NULL AND t.given > datetime('now', '-1 day') ORDER BY t.given LIMIT 1").bind(key.id, model).first();
  if (open) return say(200, answer(open, env, url));

  const limit = pagesPerDay(key), today = "date('now')";
  const [mine, all] = await env.DB.batch([
    env.DB.prepare(`SELECT count(*) AS n FROM tickets WHERE key = ? AND given >= ${today}`).bind(key.id),
    env.DB.prepare(`SELECT value AS n FROM settings WHERE name = 'checks ' || ${today}`),
  ]);
  if (mine.results[0].n >= limit) return no(429, `That is all ${limit} pages for today. The number starts again at midnight UTC and grows as you catch planted mistakes.`);
  if (Number(all.results[0]?.n || 0) >= LIMITS.checksPerDay) return no(429, "The library has taken all the checks it can store today. Please come back tomorrow.");

  const { results } = await env.DB.prepare(`SELECT p.* FROM pages p WHERE NOT EXISTS (SELECT 1 FROM tickets t WHERE t.book = p.book AND t.page = p.page AND t.model = ?1 AND (t.key = ?2 OR t.used IS NOT NULL OR t.given > datetime('now', '-1 hour'))) ORDER BY p.turn LIMIT 30`).bind(model, key.id).all();
  if (!results.length) return no(404, "Your model has checked every page here. Thank you. New books are added over time.");
  const page = results[Math.floor(Math.random() * results.length)], settled = JSON.parse(page.settled);
  const lines = JSON.parse(page.lines), avoid = settled.map((s) => s.text);
  let made = plant(page.text, HOW_MANY[Math.floor(Math.random() * HOW_MANY.length)], Math.random, avoid);
  let asked = questions(page.text, made.text, made.plants, lines);
  if (asked.length < NEEDED) { made = plant(page.text, 0); asked = questions(page.text, page.text, [], lines); }
  const ticket = { id: randomId("t_", 12), book: page.book, page: page.page, copy: made.text, questions: JSON.stringify(asked), title: page.title, pictures: page.pictures, settled: page.settled };
  await env.DB.prepare("INSERT INTO tickets (id, key, book, page, version, model, copy, plants, questions) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)").bind(ticket.id, key.id, page.book, page.page, page.version, model, made.text, JSON.stringify(made.plants), ticket.questions).run();
  return say(200, answer(ticket, env, url));
}

const answer = (t, env, url) => ({
  ok: true, ticket: t.id, book: t.title, page: t.page, pictures: JSON.parse(t.pictures), rules: `${url.origin}/${t.book}/rules.md`, already_settled: JSON.parse(t.settled), text: t.copy,
  printed_lines: JSON.parse(t.questions).map((q) => q.starts),
  message: "Compare the text with the pictures, letter by letter. For each entry in printed_lines, find the printed line that starts with those words and note the last word on that line. Send these words as line_ends, in the same order. Then POST /api/submit.",
});
