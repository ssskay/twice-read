// Lets the pipeline use the website's own planting and scoring, so both follow one set of rules.
// reads JSON on standard input: {"do": "plant", "text", "count", "seed"} or {"do": "score", "copy", "plants", "findings"}
import { plant, score } from "../site/lib/plant.js";

function dice(seed) {
  return () => { // mulberry32: the same seed gives the same mistakes again
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
let input = "";
for await (const part of process.stdin) input += part;
const jobs = JSON.parse(input);
console.log(JSON.stringify(jobs.map((j) => (j.do === "plant" ? plant(j.text, j.count, dice(j.seed)) : score(j.copy, j.plants, j.findings)))));
