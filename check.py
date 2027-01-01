#!/usr/bin/env python3
"""Checks that every book is complete and that its files agree with each other. Needs only Python 3.
It reads files, changes nothing and uses no network.

usage: python3 check.py [folder]      prints ALL GOOD, or a list of problems"""
import hashlib
import json
import os
import re
import sys
import zipfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
NEEDED = ("README.md", "AGENTS.md", "LICENSE", "books/LICENSE.md", "pipeline/TYPING-RULES.md", "site/library.json")
SECRETS = re.compile(r"tr_[0-9a-f]{36}|gh[pousr]_\w{30,}|sk-[\w-]{30,}|/Users/\w+|/home/\w+")
found = []


def problem(path, why):
    found.append("%s: %s" % (os.path.relpath(path, ROOT), why))


def need(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as e:
        problem(path, "cannot be read as UTF-8 text (%s)" % type(e).__name__)


def load(path):
    text = read(path)
    try:
        return None if text is None else json.loads(text)
    except ValueError as e:
        problem(path, "is not valid JSON (%s)" % e)


def names(folder):
    return sorted(n for n in os.listdir(folder) if n != ".DS_Store") if os.path.isdir(folder) else []


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_facts(slug, book, folder):
    """book.json: where the book comes from, who read it, and how the test went."""
    made, scan = book["made"], book["scan"]["id"]
    for field in ("title", "author", "year", "publisher", "blurb"):
        need(book[field], field + " is empty")
    need(slug.startswith(str(book["year"])), "the year is not the one in the folder name")
    rights = book["rights"]
    if book["scan"].get("from") == "ndl":  # the National Diet Library of Japan: the library itself marks the scan as out of copyright
        need(rights["code"] == "pdm" and rights["source"] == "https://dl.ndl.go.jp/pid/" + scan, "rights must be code pdm with the National Diet Library's record")
        need(rights["author_died"] <= 1967 and book["year"] <= 1930, "the author must have died by 1967 and the book be from 1930 or earlier")
        need(scan.isdigit() and book["scan"]["url"] == "https://dl.ndl.go.jp/pid/" + scan, "the scan's link and id do not match")
    else:
        need(rights["code"] == "pd" and rights["source"].startswith("https://catalog.hathitrust.org/Record/"), "rights must be code pd with its HathiTrust record")
        need(not scan.lower().endswith("goog"), "scans made by Google are not used")
        need(book["scan"]["url"] == "https://archive.org/details/" + scan, "the scan's link and id do not match")
    need(len({company for _, company in made["readers"]}) >= 2, "needs two readers from two companies")
    need(made["auditor"][0] not in [model for model, _ in made["readers"]], "the proofreader was also a reader")
    need(made["planted_mistakes"] >= made["planted_caught"] >= 0.9 * made["planted_mistakes"] > 0, "the proofreader caught under 90% of the planted mistakes")
    need(type(made["proofread_by_a_person"]) is bool, "proofread_by_a_person must be true or false")
    need(len(names(os.path.join(folder, "pages"))) == made["pages"], "says %s pages, and the folder holds another number" % made["pages"])
    need(sha(os.path.join(folder, "book.txt")) == book["files"]["book.txt"], "book.txt is not the file that was recorded")
    ebook = os.path.join(folder, "book.epub")
    if os.path.isfile(ebook):  # not in the repository, so it may be missing
        need(sha(ebook) == book["files"]["book.epub"], "book.epub is not the file that was recorded")
        with zipfile.ZipFile(ebook) as z:
            need(z.testzip() is None and z.read("mimetype") == b"application/epub+zip", "book.epub is damaged")
    for name in book["files"]:  # a second edition of the ebook, like book-sideways.epub
        other = os.path.join(folder, name)
        if name not in ("book.txt", "book.epub") and os.path.isfile(other):
            need(sha(other) == book["files"][name], name + " is not the file that was recorded")


def check_pages(slug, book, folder):
    blank = book["made"].get("pages_without_text", [])
    places = load(os.path.join(folder, "scan.json")) or {}
    for n in names(os.path.join(folder, "pages")):
        path = os.path.join(folder, "pages", n)
        if not re.fullmatch(r"s\d{3,4}\.txt", n):
            problem(path, "page files are named like s120.txt")
        elif not (read(path) or "").strip() and n[:-4] not in blank:
            problem(path, "is empty and not listed in book.json under pages_without_text")
        elif n[:-4] not in places:
            problem(path, "has no place in scan.json")


def check_audits(slug, folder):
    """Every correction must still be true of the page it was made on."""
    audits = os.path.join(ROOT, "audits", slug)
    corrections, rulings = load(os.path.join(audits, "corrections.json")), load(os.path.join(audits, "rulings.json"))
    if corrections is None or rulings is None:
        return
    for c in corrections["corrections"]:
        page = os.path.join(folder, "pages", c["page"] + ".txt")
        if c["now"] and c["now"] not in (read(page) or ""):
            problem(page, "does not hold a correction that audits/%s/corrections.json says was made: %r" % (slug, c["now"][:60]))


def check_book(slug):
    folder = os.path.join(ROOT, "books", slug)
    path = os.path.join(folder, "book.json")
    if not re.fullmatch(r"\d{4}-[a-z0-9\-]+", slug):
        problem(folder, "a book's folder is named by year and plain words, like 1880-aloha")
    book = load(path) if os.path.isfile(path) else problem(folder, "has no book.json")
    if book is None:
        return
    try:
        check_facts(slug, book, folder)
        check_pages(slug, book, folder)
        check_audits(slug, folder)
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        problem(path, "a field is missing or wrong (%s: %s)" % (type(e).__name__, e))
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        problem(path, str(e))
    if not os.path.isfile(os.path.join(folder, "web", "index.html")):
        problem(folder, "has no web/index.html")


def check_every_file():
    """No links to other places, no large files, and nothing private."""
    for where, folders, files in os.walk(ROOT):
        folders[:] = [f for f in folders if f not in (".git", "dist", "node_modules", "__pycache__", ".wrangler", "work")]
        for n in folders + files:
            if os.path.islink(os.path.join(where, n)):
                problem(os.path.join(where, n), "links to other places are not allowed")
        for n in files:
            path = os.path.join(where, n)
            if n.endswith((".py", ".js", ".mjs", ".json", ".md", ".txt", ".html", ".yml", ".toml", ".sql")):
                if n != "contact.txt" and SECRETS.search(read(path) or ""):
                    problem(path, "holds something that looks like a key or a folder on someone's computer")
                if os.path.getsize(path) > 2_000_000:
                    problem(path, "is over 2 MB")


for name in NEEDED:
    if not os.path.isfile(os.path.join(ROOT, name)):
        problem(os.path.join(ROOT, name), "is missing")
books = [n for n in names(os.path.join(ROOT, "books")) if os.path.isdir(os.path.join(ROOT, "books", n))]
if not books:
    problem(os.path.join(ROOT, "books"), "holds no books")
for slug in books:
    check_book(slug)
check_every_file()
if found:
    print("\n".join(found))
    print("\n%d problem%s" % (len(found), "" if len(found) == 1 else "s"))
    sys.exit(1)
print("ALL GOOD: %d books" % len(books))
