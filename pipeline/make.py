#!/usr/bin/env python3
"""Turns page scans into checked text. Every step keeps what it finished, so you can stop and run it again.

usage: python3 pipeline/make.py <folder> <step>

  read      two models from different companies type every page, each without seeing the other
  compare   finds every place where the two typings differ
  referee   two other models look at each of those places, without knowing who typed what
  accept    writes the agreed text to accepted/, and the places still open to open.json
  audit     plants mistakes in a copy, has another model proofread it, and scores the result
  all       everything above, in order

The folder holds job.json. See pipeline/README.md for what goes in it."""
import collections
import json
import logging
import os
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import compare
import models
import pictures
import prompts

HERE = os.path.dirname(os.path.abspath(__file__))
log = logging.getLogger("make")
writing = threading.Lock()


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".part", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".part", path)  # a half-written file is never mistaken for a finished one


def read_json(path):
    return json.loads(read_text(path))


def write_json(path, data):
    write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def name(number):
    return "s%03d" % number


class Book:
    def __init__(self, folder):
        os.chdir(folder)
        self.job = read_json("job.json")
        self.pages = [name(n) for n in self.job["pages"]]
        self.rules = read_text(os.path.join(HERE, "TYPING-RULES.md")).rstrip()
        if os.path.exists("rules.md"):  # what this one book needs on top of the general rules
            self.rules += "\n" + read_text("rules.md").rstrip()
        readers, referees = self.job["readers"], self.job["referees"]
        for role, pair in (("readers", readers), ("referees", referees)):
            if len({models.company(m) for m in pair}) != 2:
                sys.exit("job.json: the two %s must come from two companies" % role)
        if set(readers) & set(referees + [self.job["proofreader"]]):
            sys.exit("job.json: a reader cannot also be a referee or the proofreader")

    # ---- asking models

    def images(self, page):
        os.makedirs("images", exist_ok=True)
        return pictures.cut(pictures.fetch(self.job["scan"], page, "images"), page, "images")

    def ask(self, step, page, model, prompt, check):
        """Asks up to three times until the answer passes the check. Every try is logged in runs.jsonl."""
        for attempt in (1, 2, 3):
            if os.path.exists("STOP"):
                return None
            record, result, problem = {"model": model}, None, ""
            began = time.time()
            try:
                answer, record = models.ask(model, prompt, self.images(page), self.job.get("commands"))
                result = check(answer)
            except Exception as e:
                problem = "%s: %s" % (type(e).__name__, str(e)[:300])
            record.update(step=step, page=page, attempt=attempt, seconds=round(time.time() - began), problem=problem)
            with writing, open("runs.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.info("%s %s %s: %s", step, page, model, problem or "ok")
            if not problem:
                return result
            time.sleep(20 * attempt)
        return None

    def everywhere(self, work, jobs):
        """Runs the jobs side by side. Stops the program if any of them could not be finished."""
        for page in {j[0] for j in jobs}:
            self.images(page)
        with ThreadPoolExecutor(self.job.get("at_once", 6)) as pool:
            done = list(pool.map(lambda j: work(*j), jobs))
        if not all(done):
            sys.exit("%d of %d did not finish. Look at runs.jsonl, then run this step again." % (done.count(False), len(done)))

    # ---- the steps

    def read(self):
        def one(page, letter, model):
            path = "readings/%s/%s.txt" % (letter, page)
            if os.path.exists(path):
                return True

            def check(answer):
                if "```" in answer:
                    raise ValueError("code fence in the answer")
                return answer

            text = self.ask("read", page, model, prompts.READ % self.rules, check)
            if text is None:
                return False
            write_text(path, "\n" if text == "[blank page]" else text + "\n")
            return True

        self.everywhere(one, [(p, letter, m) for p in self.pages for letter, m in zip("AB", self.job["readers"])])

    def readings(self, page):
        return read_text("readings/A/%s.txt" % page), read_text("readings/B/%s.txt" % page)

    def compare(self):
        dice, spots, same = random.Random(self.job.get("seed", 1)), [], 0
        for page in self.pages:
            found = compare.differences(*self.readings(page))
            same += not found
            for d in found:
                spots.append(dict(spot="%s-%02d" % (page, d["n"]), page=page, n=d["n"], a=d["a"], b=d["b"], before=d["before"], after=d["after"], order=dice.choice(["AB", "BA"])))
        write_json("spots.json", spots)
        log.info("%d pages, %d the same in both typings, %d spots to settle", len(self.pages), same, len(spots))

    def referee(self):
        by_page = collections.defaultdict(list)
        for s in read_json("spots.json"):
            by_page[s["page"]].append(s)

        def one(page, number, model):
            path = "referees/%d/%s.json" % (number, page)
            spots = by_page[page]
            if os.path.exists(path):
                return True
            lines = []
            for s in spots:
                x, y = (s[letter.lower()] for letter in s["order"])
                shown = [json.dumps(t, ensure_ascii=False) for t in (s["before"], x, y, s["after"])]
                lines.append("spot %s\n  before: %s\n  X: %s\n  Y: %s\n  after: %s" % (s["spot"], *shown))

            def check(answer):
                rulings = models.as_json(answer)["rulings"]
                if sorted(r["spot"] for r in rulings) != sorted(s["spot"] for s in spots):
                    raise ValueError("did not answer every spot once")
                if any(r["answer"] not in ("X", "Y", "neither", "cannot tell") for r in rulings):
                    raise ValueError("an answer that is not on the list")
                return rulings

            rulings = self.ask("referee", page, model, prompts.REFEREE % (self.rules, "\n\n".join(lines)), check)
            if rulings is None:
                return False
            write_json(path, rulings)
            return True

        self.everywhere(one, [(p, i, m) for p in sorted(by_page) for i, m in enumerate(self.job["referees"], 1)])

    def accept(self):
        """Both referees agree on one typing: that one is taken. Everything else is open until decisions.json answers it."""
        spots = read_json("spots.json")
        answers = {}
        for number in (1, 2):
            folder = "referees/%d" % number
            for f in os.listdir(folder) if os.path.isdir(folder) else []:
                for r in read_json(os.path.join(folder, f)):
                    answers[number, r["spot"]] = r
        decisions = read_json("decisions.json") if os.path.exists("decisions.json") else {}
        for s in spots:
            said = []
            for number in (1, 2):
                r = answers.get((number, s["spot"]), {"answer": "no answer", "printed": ""})
                said.append(s["order"]["XY".index(r["answer"])] if r["answer"] in ("X", "Y") else r["answer"])
            s["referees"] = said
            s["printed"] = [answers.get((n, s["spot"]), {}).get("printed", "") for n in (1, 2)]
            if s["spot"] in decisions:
                s["pick"], s["why"], s["how"] = decisions[s["spot"]]["pick"], decisions[s["spot"]]["why"], "closer look"
            elif said[0] == said[1] and said[0] in ("A", "B"):
                s["pick"], s["how"] = said[0], "two referees"
            else:
                s["pick"], s["how"] = "A", "open"
        picks = {s["spot"]: ("text", s["pick"]["text"]) if isinstance(s["pick"], dict) else s["pick"] for s in spots}
        for page in self.pages:
            a, b = self.readings(page)
            found = compare.differences(a, b)
            chosen = [picks["%s-%02d" % (page, d["n"])] for d in found]
            text = a if all(c == "A" for c in chosen) else compare.with_blank_lines(compare.rebuild(a, found, chosen), a)
            write_text("accepted/%s.txt" % page, text.strip() + "\n")
        still_open = [s for s in spots if s["how"] == "open"]
        write_json("rulings.json", spots)
        write_json("open.json", still_open)
        log.info("%d spots: %s", len(spots), dict(collections.Counter(s["how"] for s in spots)))
        if still_open:
            log.info("open.json lists %d spots to look at closely. Write the answers in decisions.json and run accept again.", len(still_open))

    def audit(self):
        """The proofreader is not told that mistakes were planted. The key stays in audit/key.json, outside its folder."""
        per_page, seed = self.job.get("planted_per_page", 2), self.job.get("seed", 1)
        texts = {p: read_text("accepted/%s.txt" % p).strip() for p in self.pages}
        if not os.path.exists("audit/key.json"):
            made = _node([{"do": "plant", "text": texts[p], "count": per_page, "seed": seed * 1000 + int(p[1:])} for p in self.pages])
            write_json("audit/key.json", dict(zip(self.pages, made)))
        key = read_json("audit/key.json")

        def one(page):
            path, copy = "audit/found/%s.json" % page, key[page]["text"]
            if os.path.exists(path) or not copy:
                return True

            def check(answer):
                return [{k: str(f[k]) for k in ("was", "now", "why")} for f in models.as_json(answer)["findings"]]

            found = self.ask("audit", page, self.job["proofreader"], prompts.PROOFREAD % (self.rules, copy), check)
            if found is None:
                return False
            write_json(path, found)
            return True

        self.everywhere(one, [(p,) for p in self.pages])
        kinds, others, lost, jobs = collections.defaultdict(lambda: [0, 0]), [], [], []
        for page in self.pages:
            path, copy = "audit/found/%s.json" % page, key[page]["text"]
            found = read_json(path) if os.path.exists(path) else []
            placed = [f for f in found if f["was"] and copy.count(f["was"]) == 1 and f["was"] != f["now"]]
            lost += [dict(page=page, **f) for f in found if f not in placed]
            jobs.append({"do": "score", "copy": copy, "plants": key[page]["plants"], "findings": placed})
        for page, result in zip(self.pages, _node(jobs)):
            for i, p in enumerate(key[page]["plants"]):
                kinds[p["kind"]][0] += i in result["caught"]
                kinds[p["kind"]][1] += 1
            others += [dict(page=page, **f) for f in result["real"]]
        caught, planted = (sum(k[i] for k in kinds.values()) for i in (0, 1))
        write_json("audit/result.json", {"planted": planted, "caught": caught, "kinds": kinds, "other_findings": others, "not_placed": lost})
        log.info("the proofreader caught %d of %d planted mistakes and reported %d other places", caught, planted, len(others))


def _node(jobs):
    done = subprocess.run(["node", os.path.join(HERE, "plant.mjs")], input=json.dumps(jobs), capture_output=True, text=True)
    if done.returncode:
        sys.exit("node: " + done.stderr[-500:])
    return json.loads(done.stdout)


STEPS = ("read", "compare", "referee", "accept", "audit")

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in STEPS + ("all",):
        sys.exit(__doc__)
    book = Book(sys.argv[1])
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler("make.log", encoding="utf-8")])
    for step in STEPS if sys.argv[2] == "all" else (sys.argv[2],):
        getattr(book, step)()
