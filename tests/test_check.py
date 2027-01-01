#!/usr/bin/env python3
"""Tests check.py on a temporary copy: the library as it is must pass, and each broken copy must be refused for the right reason.
usage: python3 tests/test_check.py"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = "1918-passing-of-liliuokalani"
JAPANESE = "1921-okashimi"
skip = shutil.ignore_patterns(".git", "dist", ".wrangler", "work", "images", "art", "*.epub", "*.jpg", "__pycache__")
results = []


def run(folder):
    done = subprocess.run([sys.executable, os.path.join(ROOT, "check.py"), folder], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def case(what, expected, folder, path=None, change=None):
    """Changes one file, looks at what check.py says, and puts the file back."""
    before = None
    if path:
        path = os.path.join(folder, path)
        if os.path.exists(path):
            with open(path, "rb") as f:
                before = f.read()
        after = change(before)
        if after is None:
            os.remove(path)
        else:
            with open(path, "wb") as f:
                f.write(after)
    code, said = run(folder)
    good = (code == 0 and "ALL GOOD" in said) if expected is None else (code == 1 and expected in said and said.rstrip().endswith("1 problem"))
    results.append(good)
    print("ok   " if good else "WRONG", what, "" if good else "\n" + said)
    if path and before is None:
        os.remove(path)
    elif path:
        with open(path, "wb") as f:
            f.write(before)


def swap(old, new):
    def change(data):
        assert old.encode() in data, old
        return data.replace(old.encode(), new.encode(), 1)

    return change


with tempfile.TemporaryDirectory() as temporary:
    copy = os.path.join(temporary, "copy")
    shutil.copytree(ROOT, copy, ignore=skip)
    facts, audits = "books/%s/book.json" % BOOK, "audits/%s/corrections.json" % BOOK
    case("the library as it is", None, copy)
    case("a book that is not public domain", "rights must be", copy, facts, swap('"code": "pd"', '"code": "ic"'))
    japan = "books/%s/book.json" % JAPANESE
    case("a Japanese book without the library's mark", "rights must be code pdm", copy, japan, swap('"code": "pdm"', '"code": "pd"'))
    case("a Japanese author who died too late", "died by 1967", copy, japan, swap('"author_died": 1948', '"author_died": 1968'))
    case("both readers from one company", "two companies", copy, facts, swap('"OpenAI"', '"Anthropic"'))
    case("a proofreader that was also a reader", "also a reader", copy, facts, swap('"gpt-6.2-sol"', '"gpt-5.6-sol"'))
    case("too few planted mistakes caught", "under 90%", copy, facts, swap('"planted_caught": 112', '"planted_caught": 90'))
    case("broken JSON", "not valid JSON", copy, facts, lambda data: data[:-5])
    case("a changed book", "not the file that was recorded", copy, "books/%s/book.txt" % BOOK, swap("Queen", "Quean"))
    case("a missing page", "holds another number", copy, "books/%s/pages/s035.txt" % BOOK, lambda data: None)
    case("an empty page", "is empty", copy, "books/%s/pages/s035.txt" % BOOK, lambda data: b"\n")
    case("a correction that was lost", "does not hold a correction", copy, audits, swap("of the Kalakaua dynasty,", "of the Kalakaua dynasty;"))
    case("a key in a file", "looks like a key", copy, "notes.md", lambda data: b"tr_" + b"0" * 36)
    case("a missing licence", "is missing", copy, "LICENSE", lambda data: None)

print("ALL GOOD: %d of %d" % (sum(results), len(results)) if all(results) else "%d of %d are wrong" % (results.count(False), len(results)))
sys.exit(0 if all(results) else 1)
