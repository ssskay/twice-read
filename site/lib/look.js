// Asks for something that only the picture can answer: the last word of a few printed lines.
// Our texts do not keep the book's line breaks, so nobody can look the answer up in them.
// Where the lines end is kept in the database and not in this repository.

export const QUESTIONS = 3;
export const NEEDED = 2; // a page with fewer usable lines than this is given without planted mistakes, so it has no score
export const TRIES = 2;

const count = (text, words) => text.split(words).length - 1;

/** The letters and digits of the last word in an answer. Case, marks and accents do not matter. */
export function word(answer) {
  const words = String(answer ?? "").normalize("NFD").toLowerCase().replace(/[\u0300-\u036f]/g, "").trim().split(/\s+/);
  for (const w of words.reverse()) { const bare = w.replace(/[^\p{L}\p{N}]/gu, ""); if (bare) return bare; }
  return "";
}

/** Picks lines that no planted mistake touches. `lines` are [start, end] places in the true text. */
export function questions(text, copy, plants, lines, random = Math.random) {
  let moved = 0;
  const changed = plants.map((p) => { const start = p.start + moved, end = start + p.was.length; moved += p.was.length - (p.end - p.start); return [start, end]; });
  const usable = lines.filter(([a, b]) => changed.every(([c, d]) => d < a - 1 || c > b + 1)).map(([a, b]) => {
    const words = text.slice(a, b).split(/\s+/);
    return { starts: words.slice(0, 3).join(" "), last: word(words[words.length - 1]) };
  }).filter((q) => q.last && count(copy, q.starts) === 1);
  for (let i = usable.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [usable[i], usable[j]] = [usable[j], usable[i]]; }
  return usable.slice(0, QUESTIONS);
}

export const right = (asked, answers) => Array.isArray(answers) && answers.length === asked.length && asked.every((q, i) => word(answers[i]) === q.last);
