#!/usr/bin/env python3
"""Downloads the ebooks, covers and pictures (about 100 MB) from the website into books/. Needs only Python 3.
They are not in the repository, to keep it small. Files that are already here are left alone.

usage: python3 site/get_pictures.py [book ...]"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def wanted(slug):
    """[(address on the website, place in the book's folder)]"""
    folder = os.path.join(ROOT, "books", slug)
    with open(folder + "/web/index.html", encoding="utf-8") as f:
        pictures = sorted(set(re.findall(r'<img[^>]*\bsrc="([^":]+)"', f.read())))
    out = [(slug + ".epub", "book.epub"), ("cover.jpg", "cover.jpg"), ("share.jpg", "art/share.jpg")]
    out += [(html.unescape(p), "web/" + html.unescape(p)) for p in pictures]
    with open(folder + "/book.json", encoding="utf-8") as f:
        out += [(slug + n[4:], n) for n in json.load(f)["files"] if n.startswith("book-")]
    if os.path.isfile(folder + "/look.json"):
        with open(folder + "/look.json", encoding="utf-8") as f:
            out += [("art/%s.jpg" % a["to"],) * 2 for a in json.load(f)["art"]]
    return [(slug + "/" + there, os.path.join(folder, here)) for there, here in out]


def get(job):
    there, here = job
    if os.path.isfile(here):
        return "here"
    request = urllib.request.Request(HOME + urllib.parse.quote(there), headers={"User-Agent": "get_pictures"})
    try:
        data = urllib.request.urlopen(request, timeout=120).read()
    except OSError as e:
        return "%s: %s" % (there, e)
    os.makedirs(os.path.dirname(here), exist_ok=True)
    with open(here + ".part", "wb") as f:
        f.write(data)
    os.replace(here + ".part", here)
    return "new"


if __name__ == "__main__":
    with open(os.path.join(ROOT, "site", "library.json"), encoding="utf-8") as f:
        HOME = json.load(f)["address"]
    have = lambda s: os.path.isfile(os.path.join(ROOT, "books", s, "book.json"))
    books = sys.argv[1:] or sorted(s for s in os.listdir(os.path.join(ROOT, "books")) if have(s))
    with ThreadPoolExecutor(6) as pool:
        done = list(pool.map(get, [job for s in books for job in wanted(s)]))
    failed = [d for d in done if d not in ("here", "new")]
    print("\n".join(failed + ["%d downloaded, %d already here, %d failed" % (done.count("new"), done.count("here"), len(failed))]))
    sys.exit(1 if failed else 0)
