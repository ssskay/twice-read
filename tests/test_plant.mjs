// Plants mistakes in every page of every book and checks the scoring. Needs only Node. usage: node tests/test_plant.mjs
import fs from "node:fs";
import path from "node:path";
import { plant, score } from "../site/lib/plant.js";

const BOOKS = path.join(import.meta.dirname, "..", "books");
const count = { pages: 0, planted: 0, caught: 0, real: 0 };
const fail = (why, ...rest) => { console.error("FAILED:", why, ...rest); process.exit(1); };
const once = (text, words) => text.indexOf(words) >= 0 && text.indexOf(words) === text.lastIndexOf(words);

/** The true text of a stretch of the copy. */
function truth(copy, plants, from, to) {
  let out = "", at = from;
  for (const p of plants) if (p.start >= from && p.end <= to) { out += copy.slice(at, p.start) + p.was; at = p.end; }
  return out + copy.slice(at, to);
}

for (const book of fs.readdirSync(BOOKS)) {
  const folder = path.join(BOOKS, book, "pages");
  if (!fs.existsSync(folder)) continue;
  for (const file of fs.readdirSync(folder)) {
    const text = fs.readFileSync(path.join(folder, file), "utf8").trim(), where = `${book} ${file}`;
    if (text.length < 200) continue;
    const { text: copy, plants } = plant(text, 3);
    count.pages++; count.planted += plants.length;
    if (truth(copy, plants, 0, copy.length) !== text) fail("the plants do not undo to the page", where);

    // An agent that finds every planted mistake, with some words around each one.
    const findings = plants.map((p) => {
      for (let room = 5; ; room += 5) {
        const from = Math.max(0, p.start - room), to = Math.min(copy.length, p.end + room);
        const inside = plants.filter((q) => q.start < to && q.end > from).every((q) => q.start >= from && q.end <= to);
        if (inside && once(copy, copy.slice(from, to))) return { was: copy.slice(from, to), now: truth(copy, plants, from, to), why: "seen in the picture" };
      }
    });
    const all = score(copy, plants, findings);
    if (all.caught.length !== plants.length || all.real.length) fail("a right answer was not counted", where, plants, findings, all);
    count.caught += all.caught.length;

    if (score(copy, plants, []).caught.length) fail("an empty answer caught something", where);

    // Changing something we did not plant must come out as a change to the true text.
    const word = [...text.matchAll(/[a-z]{5,}/g)].find((m) => {
      const w = text.slice(Math.max(0, m.index - 12), m.index + m[0].length + 12), at = copy.indexOf(w);
      return once(text, w) && once(copy, w) && plants.every((p) => p.end < at - 5 || p.start > at + w.length + 5);
    });
    if (!word) continue;
    const was = text.slice(Math.max(0, word.index - 12), word.index + word[0].length + 12), now = was.replace(word[0], word[0] + "zz");
    const other = score(copy, plants, [{ was, now, why: "seen in the picture" }]), r = other.real[0];
    if (other.caught.length || !r || text.slice(0, r.start) + r.now + text.slice(r.start + r.was.length) !== text.replace(was, now)) fail("another finding was put in the wrong place", where, was, other);
    count.real++;
  }
}

// One finding that repairs a planted mistake and also changes something else.
const copy = "the old kiug sat by the shore, and the sea was calm", plants = [{ kind: "letter", start: 8, end: 12, was: "king" }];
const both = score(copy, plants, [{ was: "old kiug sat by the shore,", now: "old king sat by the shore.", why: "x" }]);
if (both.caught.length !== 1 || both.real.length !== 1 || !both.real[0].was.startsWith("king")) fail("a double finding", both);
// A planted mistake changed into something else that is also wrong is not caught, and is not sent on as a finding.
const wrong = score(copy, plants, [{ was: "kiug", now: "kinq", why: "x" }]);
if (wrong.caught.length || wrong.real.length) fail("a wrong repair", wrong);

console.log(`ALL GOOD: ${count.pages} pages, ${count.caught} of ${count.planted} planted mistakes scored right, ${count.real} other findings placed right`);
