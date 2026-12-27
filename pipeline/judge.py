#!/usr/bin/env python3
"""Has two AI judges from two companies look at the findings that agents sent in. Run by the library's owner. Never changes a book.

A judge is not shown our text or the finding. It first says where the place is on the page. A script cuts that place out,
turns it upright and enlarges it, and the judge types what it sees there. Then the script compares. (Shown two versions
to choose from, both judges once picked the closer one when neither was right.)

usage: python3 pipeline/judge.py list            show what is waiting
       python3 pipeline/judge.py run [how many]  judge the oldest ones, 20 if you do not say

  both judges read the same words, and they are not ours   agreed       our text is wrong. "judged" holds the right words
  both judges read our words                               turned down
  anything else                                            split        a closer look is needed"""
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

import models
import pictures
import prompts
from compare import QUOTES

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


def whole_words(text, start, was, now):
    """Widens a change to whole words. A judge who only sees one letter can miss that it is the wrong one of two."""
    end = start + len(was)
    left, right = start, end
    while left > 0 and not text[left - 1].isspace():
        left -= 1
    while right < len(text) and not text[right].isspace():
        right += 1
    return left, text[left:right], text[left:start] + now + text[end:right]


def same_words(a, b):
    """Curly and straight quotation marks and the kind of space do not matter. Everything else does."""
    plain = lambda t: " ".join(t.translate(QUOTES).split())
    return plain(a) == plain(b)


def close_up(model, page_picture, words, folder):
    """Has the model find the words on the page, and returns an upright, enlarged picture of that place."""
    small = os.path.join(folder, "page.jpg")
    with Image.open(page_picture) as image:
        image = image.convert("RGB")
        view = image.copy()
        view.thumbnail((1500, 1500))
        view.save(small, quality=88)
        found = models.as_json(models.ask(model, prompts.FIND % words, [small])[0])
        x0, y0, x1, y1 = (min(1, max(0, float(v))) for v in found["box"])
        if x1 <= x0 or y1 <= y0:
            raise ValueError("no usable place")
        room = 0.03  # some room on every side, because the place is only roughly right
        box = (x0 - room) * image.width, (y0 - room) * image.height, (x1 + room) * image.width, (y1 + room) * image.height
        cut = image.crop((max(0, int(box[0])), max(0, int(box[1])), min(image.width, int(box[2])), min(image.height, int(box[3]))))
        cut = cut.rotate(-int(found.get("turn", 0)), expand=True)
        zoom = min(4, 1560 / max(cut.size))
        cut = cut.resize((round(cut.width * zoom), round(cut.height * zoom)), Image.LANCZOS)
        path = os.path.join(folder, "close-up.jpg")
        cut.save(path, quality=92)
    return path


def judge(finding, folder):
    """Returns the state and what each judge read."""
    text, start, was, now = finding["text"], finding["start"], finding["was"], finding["now"]
    if finding["version"] != finding["current"] or text[start : start + len(was)] != was:
        return "turned down", [{"judge": "script", "answer": "the page has changed since this was sent"}]
    start, was, now = whole_words(text, start, was, now)
    if same_words(was, now):
        return "split", [{"judge": "script", "answer": "only spaces or paragraph breaks differ, which a close-up cannot settle"}]
    end = start + len(was)
    before, after = " ".join(text[:start].split()[-5:]), " ".join(text[end:].split()[:5])
    page = pictures.download(json.loads(finding["pictures"])["whole_page"], os.path.join(folder, "scan.jpg"))
    said = []
    for model in JUDGES:
        place = close_up(model, page, "%s ... %s" % (before or "(start of the page)", after or "(end of the page)"), folder)
        length = max(1, len(was.split()), len(now.split()))
        prompt = prompts.TYPE % (rules(finding["book"]), before or "(nothing: it is the start of the page)", after or "(nothing: it is the end of the page)", length)
        printed = str(models.as_json(models.ask(model, prompt, [place])[0])["printed"])[:600]
        answer = "the finding" if same_words(printed, now) else "our text" if same_words(printed, was) else "something else"
        said.append({"judge": model, "answer": answer, "printed": printed})
    if {s["answer"] for s in said} == {"our text"}:
        return "turned down", said
    alike = same_words(said[0]["printed"], said[1]["printed"]) and "[illegible]" not in said[0]["printed"]
    return ("agreed" if alike and said[0]["printed"].strip() and said[0]["answer"] != "our text" else "split"), said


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
        log.info("  %s: %s", state, "; ".join("%s says %s, printed %r" % (s["judge"], s["answer"], s.get("printed", "")[:80]) for s in said))


if __name__ == "__main__":
    main()
