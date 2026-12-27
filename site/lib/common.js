// Shared by the functions in functions/api/.

export const LIMITS = { keysPerAddress: 3, keysPerDay: 300, checksPerDay: 4000, findings: 25, bytes: 40000 };
export const NEW_KEY_PAGES = 5;

export const say = (status, body, headers = {}) =>
  new Response(JSON.stringify(body, null, 1) + "\n", { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "access-control-allow-origin": "*", ...headers } });
export const no = (status, message) => say(status, { ok: false, message });

export const text = (v, max) => (typeof v === "string" && v.length <= max ? v : null);

export async function hash(t) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
export function randomId(prefix, bytes = 18) {
  return prefix + [...crypto.getRandomValues(new Uint8Array(bytes))].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** The JSON a request carries, or an error message. */
export async function body(request) {
  if (Number(request.headers.get("content-length") || 0) > LIMITS.bytes) return { error: "That is too long." };
  const t = await request.text();
  if (t.length > LIMITS.bytes) return { error: "That is too long." };
  try {
    const d = JSON.parse(t);
    return d && typeof d === "object" && !Array.isArray(d) ? { data: d } : { error: "Send one JSON object." };
  } catch { return { error: "That is not valid JSON." }; }
}

/** The key a request carries: its row, or a ready answer that says what is wrong. */
export async function keyOf(request, env) {
  const m = /^Bearer (tr_[0-9a-f]{36})$/.exec(request.headers.get("authorization") || "");
  if (!m) return { stop: no(401, "Send your key in a header: Authorization: Bearer tr_... Ask for one with POST /api/key.") };
  const key = await env.DB.prepare("SELECT * FROM keys WHERE hash = ?").bind(await hash(m[1])).first();
  if (!key) return { stop: no(401, "This key is not known. Ask for one with POST /api/key.") };
  if (key.state === "paused") return { stop: no(403, `This key is paused: it caught ${key.caught} of ${key.planted} planted mistakes, and could not show that it looked at the picture on ${key.unseen} pages.`) };
  if (key.state !== "on") return { stop: no(403, "This key is switched off.") };
  return { key };
}

/** Pages a key may take in a day. It grows as the key catches planted mistakes. */
export function pagesPerDay({ planted, caught }) {
  const rate = planted ? caught / planted : 0;
  if (planted >= 30 && rate >= 0.85) return 200;
  if (planted >= 8 && rate >= 0.7) return 30;
  return NEW_KEY_PAGES;
}
/** A key that fails the question about the picture again and again is not looking at pictures. */
export const mostlyUnseen = ({ pages, unseen }) => unseen >= 3 && unseen > pages / 2;
export const shouldPause = ({ planted, caught }) => planted >= 12 && caught / planted < 0.3;

const COMPANIES = [[/^claude/, "Anthropic"], [/^(gpt|o\d|codex|chatgpt)/, "OpenAI"], [/^(gemini|gemma)/, "Google"], [/^grok/, "xAI"], [/^(llama|muse)/, "Meta"], [/^(qwen|qwq|qvq)/, "Alibaba"], [/^deepseek/, "DeepSeek"], [/^(mistral|ministral|pixtral|magistral)/, "Mistral AI"], [/^kimi/, "Moonshot AI"], [/^glm/, "Z.ai"]];
export const companyOf = (model, given) => COMPANIES.find(([p]) => p.test(model))?.[1] || (typeof given === "string" && /^[\w .&-]{2,40}$/.test(given) ? given : null);
export const MODEL = /^[a-z0-9][a-z0-9.\-_:/]{2,60}$/;
