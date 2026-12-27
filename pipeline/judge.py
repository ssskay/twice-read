#!/usr/bin/env python3
"""Has two AI judges from two companies look at the findings that agents sent in. Run by the library's owner.
Neither judge is told which text is ours. Books are never changed here.

usage: python3 pipeline/judge.py list            show what is waiting
       python3 pipeline/judge.py run [how many]  judge the oldest ones, 20 if you do not say

  both judges choose the finding      agreed        it goes into the next edition of the book
  both judges choose our text         turned down
  anything else                       split         a closer look is needed"""
import json
import logging
import os
import random
import shutil
import subprocess
import sys
import tempfile

import models
import pictures
import prompts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUDGES = ("claude-opus-5-6", "gpt-6.3-astra")
log = logging.getLogger("judge")
quote = lambda t: "'" + str(t).replace("'", "''") + "'"


def database(sql):
    """Runs SQL on the website's database and returns the rows of the last statement."""
    wrangler = ["wrangler"] if shutil.which("wrangler") else ["npx", "wrangler"]
    done = subprocess.run(wrangler + ["d1", "execute", "twice-read-reports", "--remote", "--json", "--command", sql], capture_output=True, text=True, cwd=os.path.join(ROOT, "site"))
    if done.returncode:
        sys.exit("database: " + (done.stderr or done.stdout)[-500:])
    return json.loads(done.stdout[done.stdout.index("[") :])[-1]["results"]


def waiting(limit):
    """The oldest findings, with the same finding by several agents counted once."""
    return database(
        "SELECT min(f.id) AS id, count(*) AS times, f.book, f.page, f.version, f.start, f.was, f.now, p.version AS current, p.text, p.pictures, p.settled "
        "FROM findings f JOIN checks c ON c.id = f.check_id JOIN pages p ON p.book = f.book AND p.page = f.page "
        "WHERE f.state = 'waiting' AND c.hidden = 0 GROUP BY f.book, f.page, f.version, f.start, f.was, f.now ORDER BY times DESC, id LIMIT %d" % limit
    )


def rules(book):
    for path in ("audits/%s/RULES-used.md" % book, "pipeline/TYPING-RULES.md"):
        if os.path.exists(os.path.join(ROOT, path)):
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                return f.read()


def judge(finding, folder):
    """Returns the state and what each judge said."""
    text, start, was, now = finding["text"], finding["start"], finding["was"], finding["now"]
    if finding["version"] != finding["current"] or text[start : start + len(was)] != was:
        return "turned down", [{"judge": "script", "answer": "the page has changed since this was sent"}]
    strips = [pictures.download(a, os.path.join(folder, "strip-%d.jpg" % i)) for i, a in enumerate(json.loads(finding["pictures"])["enlarged_strips"], 1)]
    ours_first = random.random() < 0.5
    x, y = (was, now) if ours_first else (now, was)
    shown = [json.dumps(t, ensure_ascii=False) for t in (text[max(0, start - 60) : start], x, y, text[start + len(was) : start + len(was) + 60])]
    spot = "spot 1\n  before: %s\n  X: %s\n  Y: %s\n  after: %s" % tuple(shown)
    notes = [n["note"] for n in json.loads(finding["settled"]) if n["text"] in text[max(0, start - 60) : start + len(was) + 60]]
    if notes:
        spot += "\n\nAn earlier close look at this place noted: " + json.dumps(notes, ensure_ascii=False)
    prompt = prompts.JUDGE % (rules(finding["book"]), spot)
    said = []
    for model in JUDGES:
        answer, _ = models.ask(model, prompt, strips)
        ruling = models.as_json(answer)["rulings"][0]
        choice = ruling["answer"]
        if choice in ("X", "Y"):
            choice = "our text" if (choice == "X") == ours_first else "the finding"
        said.append({"judge": model, "answer": choice, "printed": str(ruling.get("printed", ""))[:300]})
    choices = {s["answer"] for s in said}
    return {frozenset(["the finding"]): "agreed", frozenset(["our text"]): "turned down"}.get(frozenset(choices), "split"), said


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("list", "run"):
        sys.exit(__doc__)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    found = waiting(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    log.info("%d findings waiting", len(found))
    for f in found:
        log.info("%s %s, sent %d times: %r -> %r", f["book"], f["page"], f["times"], f["was"][:100], f["now"][:100])
        if sys.argv[1] == "list":
            continue
        with tempfile.TemporaryDirectory(prefix="twice-read-judge-") as folder:
            try:
                state, said = judge(f, folder)
            except Exception as e:
                log.error("  not judged: %s", str(e)[:300])
                continue
        same = " AND ".join("%s = %s" % (k, quote(f[k])) for k in ("book", "page", "version", "was", "now")) + " AND start = %d" % f["start"]
        database("UPDATE findings SET state = %s, judged = %s WHERE state = 'waiting' AND %s" % (quote(state), quote(json.dumps(said, ensure_ascii=False)), same))
        log.info("  %s: %s", state, "; ".join("%s says %s" % (s["judge"], s["answer"]) for s in said))


if __name__ == "__main__":
    main()
