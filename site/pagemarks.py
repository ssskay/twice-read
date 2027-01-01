#!/usr/bin/env python3
"""Finds where each scanned page starts inside a book's web page and puts a small mark there, so the site can show the scan beside the text.
It compares letters only, so line breaks and split words do not matter. A page it cannot place (a title page, a list of contents) gets no mark.
usage: python3 site/pagemarks.py      prints, for each book, how many pages were placed and how well they fit"""

import bisect
import html
import os
import re
import sys


def letters(t):
    return "".join(c.lower() for c in t if c.isalnum())


def visible(h):
    """the letters a reader sees after the book's header, with the place of each one in the html"""
    out, pos, b, n = [], [], h.index("</header>"), re.search(r"<nav.*?</nav>", h, re.S).span()
    for m in re.finditer(r"<style.*?</style>|<[^>]+>|&#?\w+;|[^<&]", h[b:], re.S):
        t, p = m.group(), b + m.start()
        if t[0] == "<" or n[0] <= p < n[1]:
            continue
        for c in html.unescape(t) if t[0] == "&" else t:
            if c.isalnum():
                out.append(c.lower())
                pos.append(p)
    return "".join(out), pos


def place(h, folder):
    """[(page name, place in the letters)], in reading order, and the pages that could not be placed"""
    S, P = visible(h)
    cand = []
    pages = []
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".txt"):
            continue
        q = letters(re.sub(r"\[(?:Caption|Footnote|Picture)[^\]]*\]", "", open(os.path.join(folder, f), encoding="utf-8").read()))
        n = f[:-4]
        pages.append((n, q))
        for off in range(0, max(1, min(len(q) - 24, 400)), 12):
            c, x, hits = q[off : off + 30], -1, []
            if len(c) < 12:
                break
            while len(hits) < 6 and (x := S.find(c, x + 1)) >= 0:
                hits.append(x - off if S[x - off : x - off + 8] == q[:8] else x)
            if hits:
                cand += [(len(pages) - 1, k) for k in sorted(hits, reverse=True) if k >= 0]
                break
    # keep the longest run of pages that goes forward through the text
    tails, idx, back = [], [], {}
    for i, (_, k) in enumerate(cand):
        j = bisect.bisect_left(tails, k)
        back[i] = idx[j - 1] if j else None
        tails[j : j + 1] = [k]
        idx[j : j + 1] = [i]
    run, i = [], idx[-1] if idx else None
    while i is not None:
        run.append(cand[i])
        i = back[i]
    run.reverse()
    got = {a for a, _ in run}
    return [(pages[a][0], k) for a, k in run], [n for a, (n, q) in enumerate(pages) if a not in got and q], S, P, dict(pages)


def mark(h, folder):
    at, miss, S, P, _ = place(h, folder)
    for n, k in reversed(at):
        p = P[k]
        while h[p - 1].isalnum() or h[p - 1] in "“‘\"'’;&(":
            p -= 1  # never inside a word
        if h[:p].endswith("<ruby>"):
            p -= 6  # a mark goes before the reading kana's tag, not inside it
        h = h[:p] + '<span class="pm" id="%s"></span>' % n + h[p:]
    return h, [n for n, _ in at], miss


if __name__ == "__main__":
    R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    bad = 0
    for s in sorted(os.listdir(R + "/books")):
        d = R + "/books/" + s
        if not os.path.isdir(d):
            continue
        at, miss, S, P, pages = place(open(d + "/web/index.html", encoding="utf-8").read(), d + "/pages")
        low = []
        for (n, k), (_, e) in zip(at, at[1:] + [("", len(S))]):
            q, seg = pages[n], S[k:e]
            g = [q[i : i + 12] for i in range(0, max(1, len(q) - 11), 12)]
            fit = sum(x in seg or x in S[max(0, k - 1500) : e + 1500] for x in g) / len(g)
            if fit < 0.85:
                low.append("%s %d%%" % (n, fit * 100))
        bad += len(low)
        print(
            "%s: %d pages placed, no mark for %s, poor fit: %s"
            % (s, len(at), ", ".join(miss) or "none", ", ".join(low) or "none")
        )
    sys.exit(1 if bad else 0)
