#!/usr/bin/env python3
"""Tests how the pipeline compares two typings, on every page of every book. Needs only Python 3.
usage: python3 tests/test_compare.py"""
import glob
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import compare  # noqa: E402

dice = random.Random(1880)


def misprint(text):
    """The page with a few small changes, the way a second typist might differ."""
    for _ in range(dice.randint(1, 6)):
        i = dice.randrange(len(text))
        text = text[:i] + dice.choice(["", "x", " ", "\n", ",", text[i] * 2]) + text[i + dice.randint(0, 2):]
    return text


pages = 0
for path in sorted(glob.glob(os.path.join(ROOT, "books", "*", "pages", "*.txt"))):
    with open(path, encoding="utf-8") as f:
        a = f.read()
    if len(a) < 50:
        continue
    b, where = misprint(a), os.path.relpath(path, ROOT)
    spots = compare.differences(a, b)
    assert compare.differences(a, a) == [], where
    assert compare.rebuild(a, spots, ["B"] * len(spots)) == compare.tidy(b), "taking every B must give the second typing: " + where
    assert compare.rebuild(a, spots, ["A"] * len(spots)) == compare.tidy(a), "taking every A must give the first typing: " + where
    lines = "\n".join(re.sub(r" +", " ", line).strip() for line in a.strip().split("\n"))
    paragraphs = re.sub(r"\n{3,}", "\n\n", lines)  # several blank lines count as one
    assert compare.with_blank_lines(compare.tidy(a), a) == paragraphs, "blank lines must come back: " + where
    pages += 1
print("ALL GOOD: %d pages" % pages)
