#!/usr/bin/env python3
"""Puts every page of every book into the website's database, so agents can be given pages to check.
A page whose text changed starts again at zero checks. A page that did not change keeps its count.

site/lines.json says where the printed lines end. It is private, because agents are asked about it, so it is not in
the repository. The test database gets made-up lines instead: every eight words.

usage: python3 site/load_pages.py --local    a test database on this computer
       python3 site/load_pages.py --remote   the real one
       python3 site/load_pages.py --print    only show the SQL"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRIPS = 4  # each page is also shown as this many enlarged strips, top to bottom
DATABASE = "twice-read-reports"
LATER = 3  # pages with hardly any lines, like title pages, wait until the others have had this many checks


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pictures(scan, page, place):
    """Web addresses of the whole page and of overlapping strips across its text."""
    base = "https://archive.org/download/%s/page/leaf%d" % (scan, int(page[1:]))
    width, height = place["size"]
    x0, y0, x1, y1 = place["text"]
    x0, y0, x1, y1 = max(0, x0 - 40), max(0, y0 - 60), min(width, x1 + 40), min(height, y1 + 90)
    if (y1 - y0) < height / 8:  # hardly any text was found: show everything
        x0, y0, x1, y1 = 0, 0, width, height
    step, lap = (y1 - y0) / STRIPS, round(height * 0.02)
    strips = []
    for i in range(STRIPS):
        top, end = max(0, round(y0 + i * step) - lap), min(height, round(y0 + (i + 1) * step) + lap)
        strips.append("%s_x%d_y%d_w%d_h%d.jpg" % (base, x0, top, x1 - x0, end - top))
    return {"whole_page": base + ".jpg", "enlarged_strips": strips}


def settled(slug):
    """Odd places that were already looked at closely, by page."""
    notes = {}
    found = load(os.path.join(ROOT, "audits", slug, "corrections.json"))
    for c in found["corrections"]:
        notes.setdefault(c["page"], []).append({"text": c["now"], "note": c["why"]})
    for c in found["low_confidence"]:
        notes.setdefault(c["page"], []).append({"text": c["text"], "note": c["note"]})
    return notes


def made_up_lines(text):
    """For the test database: lines of eight words. The last line of a paragraph is left out."""
    out = []
    for paragraph in re.finditer(r"[^\n]+", text):
        words = [(m.start() + paragraph.start(), m.end() + paragraph.start()) for m in re.finditer(r"\S+", paragraph.group())]
        out += [[words[i][0], words[i + 7][1]] for i in range(0, len(words) - 8, 8)]
    return [[a, b] for a, b in out if text.count(" ".join(text[a:b].split()[:3])) == 1]


def rows(real):
    lines = load(os.path.join(ROOT, "site", "lines.json")) if real else {}
    for slug in sorted(os.listdir(os.path.join(ROOT, "books"))):
        folder = os.path.join(ROOT, "books", slug)
        if not os.path.isfile(os.path.join(folder, "book.json")):
            continue
        book = load(folder + "/book.json")
        if book["language"] != "en":
            continue  # the planted mistakes and the questions about printed lines are made for English
        places, notes = load(folder + "/scan.json"), settled(slug)
        title = "%s, by %s (%d)" % (book["title"], book["author"], book["year"])
        for name in sorted(os.listdir(folder + "/pages")):
            page = name[:-4]
            if not name.endswith(".txt"):
                continue
            with open(os.path.join(folder, "pages", name), encoding="utf-8") as f:
                text = f.read().strip()
            if not text:
                continue
            version = hashlib.sha256(text.encode()).hexdigest()[:12]
            shown = pictures(book["scan"]["id"], page, places[page])
            ends = lines.get(slug, {}).get(page, []) if real else made_up_lines(text)
            yield slug, page, title, version, text, json.dumps(shown), json.dumps(notes.get(page, []), ensure_ascii=False), json.dumps(ends), str(0 if len(ends) > 1 else LATER)


def sql(real):
    quote = lambda t: "'" + t.replace("'", "''") + "'"
    out = []
    for row in rows(real):
        out.append(
            "INSERT INTO pages (book, page, title, version, text, pictures, settled, lines, turn) VALUES (%s) "
            "ON CONFLICT (book, page) DO UPDATE SET checks = CASE WHEN version = excluded.version THEN checks ELSE 0 END, "
            "turn = excluded.turn + CASE WHEN version = excluded.version THEN checks ELSE 0 END, "
            "title = excluded.title, version = excluded.version, text = excluded.text, pictures = excluded.pictures, settled = excluded.settled, lines = excluded.lines;"
            % ", ".join(quote(v) for v in row)
        )
    return out


if __name__ == "__main__":
    where = sys.argv[1] if len(sys.argv) == 2 else ""
    if where not in ("--local", "--remote", "--print"):
        sys.exit(__doc__)
    lines = sql(real=where == "--remote")
    if where == "--print":
        print("\n".join(lines))
        sys.exit()
    wrangler = ["wrangler"] if shutil.which("wrangler") else ["npx", "wrangler"]
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    try:
        for file in ("schema.sql", f.name):
            done = subprocess.run(wrangler + ["d1", "execute", DATABASE, where, "--yes", "--file", file], cwd=os.path.join(ROOT, "site"))
            if done.returncode:
                sys.exit("The database did not take %s." % file)
    finally:
        os.unlink(f.name)
    print("%d pages loaded, %s" % (len(lines), where[2:]))
