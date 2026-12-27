// Plants small mistakes in a copy of a page, and scores an agent's findings against them.
// The agent is told in the public rules that this happens. The mistakes are picked at random for every ticket,
// so reading this file does not tell anyone which mistakes are on their page.

const LETTERS = [["m", "rn"], ["rn", "m"], ["e", "c"], ["c", "e"], ["b", "h"], ["h", "b"], ["n", "u"], ["u", "n"], ["o", "a"], ["a", "o"], ["i", "l"], ["t", "f"], ["v", "r"]];
const SMALL_WORDS = "a an the of to in it is and that as at by or on be so not but".split(" ");
// printed form -> the form an AI tends to put there instead
const USUAL = {
  "to-day": "today", "to-morrow": "tomorrow", "to-night": "tonight", "any one": "anyone", "every one": "everyone", "some one": "someone", "for ever": "forever",
  "every thing": "everything", "any thing": "anything", cocoanut: "coconut", cocoanuts: "coconuts", gray: "grey", grey: "gray", centre: "center", center: "centre",
  color: "colour", colored: "coloured", honor: "honour", favorite: "favourite", neighbor: "neighbour", neighbors: "neighbours", harbor: "harbour", labor: "labour",
  traveller: "traveler", travellers: "travelers", travelled: "traveled", traveled: "travelled", skilful: "skillful", fulness: "fullness", gayly: "gaily", clew: "clue",
};
const VOWELS = "aeiou";
const GAP = 60; // planted mistakes stand at least this many characters apart

/** Every place on the page where a mistake could be planted: [{ start, end, now, kind }]. */
export function places(text, random) {
  const out = [];
  const pick = (list) => list[Math.floor(random() * list.length)];
  const add = (kind, start, end, now) => { if (text.slice(start, end) !== now) out.push({ kind, start, end, now }); };
  const each = (pattern, f) => { for (const m of text.matchAll(pattern)) f(m); };

  each(/(?<![\w'’\-_])[a-z]{4,}(?![\w'’\-_])/g, (m) => {
    const word = m[0], fits = LETTERS.filter(([from]) => word.includes(from));
    if (!fits.length) return;
    const [from, to] = pick(fits), at = word.indexOf(from);
    add("letter", m.index, m.index + word.length, word.slice(0, at) + to + word.slice(at + from.length));
  });
  each(/(?<=[a-z,;] )[A-Z][a-z]{4,}(?![\w'’\-_])/g, (m) => {
    const word = m[0], spots = [...word].map((c, i) => (i && VOWELS.includes(c) ? i : -1)).filter((i) => i > 0);
    if (!spots.length) return;
    const at = pick(spots), other = pick([...VOWELS].filter((v) => v !== word[at]));
    add("name", m.index, m.index + word.length, word.slice(0, at) + other + word.slice(at + 1));
  });
  each(new RegExp(`(?<![\\w-])(${Object.keys(USUAL).join("|")})(?![\\w-])`, "g"), (m) => add("usual spelling", m.index, m.index + m[0].length, USUAL[m[0]]));
  each(new RegExp(`(?<=[a-z,] )(${SMALL_WORDS.join("|")}) (?=[a-z])`, "g"), (m) => add("missing word", m.index, m.index + m[0].length, ""));
  each(/(?<=[a-z]),(?= [a-z])/g, (m) => add("punctuation", m.index, m.index + 1, ""));
  each(/(?<=[a-z]{3})[;:](?= )/g, (m) => add("punctuation", m.index, m.index + 1, m[0] === ";" ? ":" : ";"));
  each(/(?<=[a-z][.,!?])"/g, (m) => add("quotation mark", m.index, m.index + 1, ""));
  each(/(?<![\d.,])\d{2,4}(?![\d,])/g, (m) => {
    const at = m[0].length - 1, other = pick([..."0123456789"].filter((d) => d !== m[0][at]));
    add("number", m.index, m.index + m[0].length, m[0].slice(0, at) + other);
  });
  return out;
}

/** A copy of the page with `count` planted mistakes. Places are given in the copy; `was` is the true text. */
export function plant(text, count, random = Math.random, avoid = []) {
  const closed = avoid.flatMap((words) => { const i = words ? text.indexOf(words) : -1; return i < 0 ? [] : [[i, i + words.length]]; });
  const byKind = {};
  for (const p of places(text, random)) {
    if (closed.some(([a, b]) => p.start < b && p.end > a)) continue;
    (byKind[p.kind] ||= []).push(p);
  }
  const kinds = Object.keys(byKind), chosen = [];
  for (let tries = 0; chosen.length < count && kinds.length && tries < 40; tries++) {
    const list = byKind[kinds[Math.floor(random() * kinds.length)]], p = list[Math.floor(random() * list.length)];
    if (chosen.every((c) => p.start >= c.end + GAP || p.end + GAP <= c.start)) chosen.push(p);
  }
  chosen.sort((a, b) => a.start - b.start);
  let copy = "", from = 0;
  const plants = chosen.map((p) => {
    copy += text.slice(from, p.start);
    const start = copy.length;
    copy += p.now; from = p.end;
    return { kind: p.kind, start, end: copy.length, was: text.slice(p.start, p.end) };
  });
  return { text: copy + text.slice(from), plants };
}

const straight = (t) => t.replace(/[“”„]/g, '"').replace(/[‘’‚]/g, "'").replace(/\r\n/g, "\n");

/** The part that differs between two texts: how many characters they share at the start and at the end. */
function shared(a, b) {
  const most = Math.min(a.length, b.length);
  let head = 0, tail = 0;
  while (head < most && a[head] === b[head]) head++;
  while (tail < most - head && a[a.length - 1 - tail] === b[b.length - 1 - tail]) tail++;
  return [head, tail];
}

/** The true text between two places in the copy, and where it starts in the true text. */
function truth(copy, plants, from, to) {
  let out = "", at = from, moved = 0;
  for (const p of plants) {
    if (p.end <= from && !(p.start === p.end && p.start === from)) { moved += p.was.length - (p.end - p.start); continue; }
    if (p.start > to || (p.start === to && p.start !== p.end)) break;
    out += copy.slice(at, p.start) + p.was; at = p.end;
  }
  return { text: out + copy.slice(at, to), start: from + moved };
}

/** Which plants were found, and the findings that are about the real page, written as changes to the true text. */
export function score(copy, plants, findings) {
  const caught = new Set(), real = [];
  for (const f of findings) {
    const now = straight(f.now), at = copy.indexOf(f.was), [head, tail] = shared(f.was, now);
    const a = at + head, b = at + f.was.length - tail, fix = now.slice(head, now.length - tail);
    for (const near of [4, 0]) {
      const touched = plants.map((p, i) => ({ ...p, i })).filter((p) => p.start <= b + near && p.end >= a - near);
      if (near && !touched.length) continue;
      const from = Math.min(a, ...touched.map((p) => p.start)), to = Math.max(b, ...touched.map((p) => p.end));
      const t = truth(copy, plants, from, to), fixed = copy.slice(from, a) + fix + copy.slice(b, to);
      if (fixed === t.text) { touched.forEach((p) => caught.add(p.i)); break; }
      if (near) continue;
      // Something else is changed here too. A plant counts as caught when its place now reads as the true text does.
      const [h, l] = shared(t.text, fixed), all = touched.every((p) => {
        const e = truth(copy, plants, from, p.end).text.length, s = e - p.was.length;
        const ok = e <= h || s >= t.text.length - l;
        if (ok) caught.add(p.i);
        return ok;
      });
      if (all) real.push({ start: t.start, was: t.text, now: fixed, why: f.why });
    }
  }
  return { caught: [...caught].sort((x, y) => x - y), real };
}
