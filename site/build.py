#!/usr/bin/env python3
"""Builds the website into site/dist/ from the books, and the table of books in README.md. Needs only Python 3.
The words of each page are in site/pages/. The look is in site/look/.

usage: python3 site/build.py

Ebooks and pictures are not in the repository. If they are missing, run python3 site/get_pictures.py first."""
import html
import json
import logging
import os
import re
import shutil
import sys
from string import Template

import pagemarks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DIST = os.path.join(SITE, "dist")
BOOKS = os.path.join(ROOT, "books")
PAPERS = ["#ffb71b", "#79c3f2", "#ff8a63", "#86d38c", "#ff9cc2", "#bda8f5"]
LARGEST = 25 * 1024 * 1024  # Cloudflare Pages takes no file over 25 MB

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
log = logging.getLogger("build")
esc = html.escape


# ---- small helpers


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def write(name, text):
    path = os.path.join(DIST, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def copy(source, name):
    path = os.path.join(DIST, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copyfile(source, path)


def fill(template, **words):
    """A file from site/pages/ with its $names filled in. A name that is not given is an error."""
    return Template(read(SITE, "pages", template)).substitute(words).strip()


def size(path):
    n = os.path.getsize(path)
    return "%.1f MB" % (n / 1e6) if n > 1e6 else "%d KB" % (n / 1e3)


# ---- what the site is built from

LIBRARY = json.loads(read(SITE, "library.json"))
NAME, HOME = LIBRARY["name"], LIBRARY["address"]
FRONT = json.loads(read(SITE, "look", "front.json"))
SLUGS = [s for s in sorted(os.listdir(BOOKS)) if os.path.isfile(os.path.join(BOOKS, s, "book.json"))]
BOOK = {s: json.loads(read(BOOKS, s, "book.json")) for s in SLUGS}


def look(slug):
    """A book's colors and pictures. A book without look.json gets a paper color and shows its cover."""
    if os.path.isfile(os.path.join(BOOKS, slug, "look.json")):
        return json.loads(read(BOOKS, slug, "look.json"))
    return {"paper": PAPERS[SLUGS.index(slug) % len(PAPERS)], "hero": [], "art": []}


LOOK = {s: look(s) for s in SLUGS}


def contact():
    """The address in site/contact.txt, which is not in the repository. Without that file, the issue page."""
    path = os.path.join(SITE, "contact.txt")
    if os.path.isfile(path):
        address = read(path).strip()
        return address, 'write to <a href="mailto:%s">%s</a>' % (address, address)
    return "", '<a href="%s/issues">open an issue</a>' % LIBRARY["repo"]


CONTACT, CONTACT_LINK = contact()
LANGUAGES = {"ja": "Japanese"}  # what the site calls a book's language when it is not English
SCAN = {  # where a page's picture is, for people who read books.json
    "ia": "https://archive.org/download/{scan}/page/leaf{number of the page}.jpg",
    "ndl": "https://dl.ndl.go.jp/api/iiif/{scan}/R{number of the page, seven digits}/full/full/0/default.jpg",
}


def language(b):
    return LANGUAGES.get(b["language"], "")


# ---- parts that several pages use


def bar(up=""):
    return fill("bar.html", up=up, name=esc(NAME))


FOOT = fill("foot.html", contact=CONTACT_LINK, made_by=esc(LIBRARY["made_by"]), made_by_url=LIBRARY["made_by_url"], repo=LIBRARY["repo"])


def meta(path, title, description, picture, kind="website", data=None):
    """What search engines, link previews and AI agents read."""
    title, description = esc(title, True), esc(description, True)
    tags = ['<link rel="canonical" href="%s">' % (HOME + path)]
    for name, value in (
        ("type", kind),
        ("site_name", esc(NAME, True)),
        ("title", title),
        ("description", description),
        ("url", HOME + path),
        ("image", HOME + picture),
        ("image:width", 1200),
        ("image:height", 630),
    ):
        tags.append('<meta property="og:%s" content="%s">' % (name, value))
    tags.append('<meta name="twitter:card" content="summary_large_image">')
    if not path and LIBRARY.get("google"):  # shows Google Search Console that the site is ours
        tags.append('<meta name="google-site-verification" content="%s">' % LIBRARY["google"])
    if data:
        text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False).replace("<", "\\u003c")
        tags.append('<script type="application/ld+json">%s</script>' % text)
    return "".join(tags)


def page(path, title, description, body, data=None):
    tags = meta(path, title, description, "share.jpg", data=data)
    return fill("layout.html", title=esc(title), description=esc(description, True), meta=tags, bar=bar(), body=body, foot=FOOT) + "\n"


def title_size(title):
    """The longest word has to fit its column."""
    return min(12.6, 52 / (0.42 * max(len(w) for w in title.split())))


def hero(slug, base, buttons, more=""):
    """The colored top of a book: its title, and its own pictures printed in one ink."""
    book, colors = BOOK[slug], LOOK[slug]
    title, _, subtitle = book["title"].partition(": ")
    captions = {a["to"]: a["caption"] for a in colors["art"]}
    pictures = ""
    for h in colors["hero"]:
        placed = "left" in h
        style = 'style="left:%s%%;top:%s%%;width:%s%%"' % (h["left"], h["top"], h["width"]) if placed else ""
        kind, words = "" if placed else " fill", esc(captions[h["art"]], True)
        pictures += '<img class="ink%s" %s src="%sart/%s.jpg" alt="%s">' % (kind, style, base, h["art"], words)
    if not pictures:
        pictures = '<img src="%scover.jpg" alt="Cover" style="left:8%%;top:8%%;height:84%%;width:84%%;object-fit:contain">' % base
    words = "<h1>%s</h1>" % esc(title)
    if subtitle:
        words += '<p class="sub">%s</p>' % esc(subtitle)
    words += '<p class="by">%s, %d</p>%s<div class="go">%s</div>' % (esc(book["author"]), book["year"], more, buttons)
    return '<div class="s hero paper" style="background-color:%s;--fit:%.2f"><div class="t">%s</div><div class="pic%s">%s</div></div>' % (
        colors["paper"],
        title_size(title) * (0.84 if more else 1),
        words,
        " set" if any("left" in h for h in colors["hero"]) else "",
        pictures,
    )


def plain_top(title, paper):
    return '<div class="hero plain paper" style="background-color:%s;--fit:12.6"><div class="t"><h1>%s</h1></div></div>' % (paper, title)


def steps(items):
    out = []
    for i, (title, text) in enumerate(items):
        color = PAPERS[(i + 1) % len(PAPERS)]
        out.append('<li class="paper" style="background-color:%s"><b aria-hidden="true">%d</b><h3>%s</h3><p>%s</p></li>' % (color, i + 1, title, text))
    return "\n".join(out)


# ---- the pages


def build_home():
    first = FRONT["hero"]
    order = [s for s in reversed(SLUGS) if s != first] + [first]
    cards = ""
    for s in order:
        b = BOOK[s]
        cards += '<a class="tile paper" style="background-color:%s" href="%s/index.html">' % (LOOK[s]["paper"], s)
        cards += '<img src="%s/cover.jpg" alt="" loading="lazy">' % s
        also = ". In %s" % language(b) if language(b) else ""
        cards += "<div><h3>%s</h3><p>%s, %d%s</p></div></a>" % (esc(b["title"].split(": ")[0]), esc(b["author"]), b["year"], also)
    wall = ""
    for w in FRONT["wall"]:
        caption = next(a["caption"] for a in LOOK[w["book"]]["art"] if a["to"] == w["art"])
        wall += '<a class="paper %s" style="background-color:%s;--n:%d" href="%s/index.html">' % (w.get("show", ""), w["paper"], w["span"], w["book"])
        wall += '<img class="ink" src="%s/art/%s.jpg" alt="" loading="lazy"><span>%s</span></a>' % (w["book"], w["art"], esc(caption))
    buttons = '<a class="main" href="%s/index.html">Read</a><a href="%s/%s.epub" download>Download</a>' % (first, first, first)
    body = fill("home.html", hero=hero(first, first + "/", buttons), cards=cards, wall=wall)
    data = {"@type": "WebSite", "name": NAME, "url": HOME, "description": LIBRARY["line"]}
    write("index.html", page("", NAME + ": free ebooks typed by AI from old library scans", LIBRARY["line"], body, data))


HOW = [
    ("Pick a book", "HathiTrust, a library group that records the copyright status of scanned books, must list it as public domain. For a Japanese book, the National Diet Library of Japan must mark it as out of copyright."),
    ("Read it twice", "Two AI models from different companies each type every page from its picture. Neither sees the other’s text."),
    (
        "Settle the differences",
        "A script finds every place where the two differ. Other AI models look at an enlarged picture of that spot without knowing "
        "who typed what. If they disagree, one more look at the picture decides.",
    ),
    (
        "Test the proofreader",
        "We plant mistakes in a copy of the book and give it to another AI to proofread, without saying they are there. "
        "The table below shows how many it caught.",
    ),
    ("Build the ebook", "The pages become an EPUB, a web page and a plain text file."),
]
HELP = [
    ("It gets one page", "The typed text of one page, and pictures of that page from the library scan."),
    ("It compares them", "Letter by letter and mark by mark. What is printed counts, also when it looks odd."),
    ("It sends what it found", "A list of mistakes, or an empty list when the page is right."),
    ("It gets its score", "How many of the mistakes we planted it caught. Then it tells you."),
]


def build_plain_pages():
    rows = ""
    for s, b in BOOK.items():
        m = b["made"]
        cells = (m["pages"], m["identical_pages"], m["spots_settled"], "%d of %d" % (m["planted_caught"], m["planted_mistakes"]))
        rows += '<tr><td><a href="%s/index.html">%s</a></td>' % (s, esc(b["title"].split(": ")[0]))
        rows += "".join('<td class="r">%s</td>' % c for c in cells)
        rows += '<td><a href="%s">Scan</a>, <a href="%s">rights</a></td></tr>' % (b["scan"]["url"], b["rights"]["source"])
    body = fill("how.html", top=plain_top("How it works", PAPERS[0]), steps=steps(HOW), rows=rows)
    write("how.html", page("how", "How it works. " + NAME, "How two AI readers, referees and planted mistakes turn page scans into ebooks.", body))

    body = fill("help.html", top=plain_top("Help with your AI", PAPERS[1]), steps=steps(HELP), address=HOME, repo=LIBRARY["repo"])
    description = "Paste one line to your AI agent and it checks a page of an old book against its scan."
    write("help.html", page("help", "Help with your AI. " + NAME, description, body))

    body = fill("results.html", top=plain_top("Results", PAPERS[3]))
    description = "How many planted mistakes each AI model catches when it checks an old book page against its scan."
    write("results.html", page("results", "Which AI models read old print best? " + NAME, description, body))


def book_data(slug):
    b, address = BOOK[slug], HOME + slug + "/"
    return {
        "@type": "Book",
        "name": b["title"],
        "author": {"@type": "Person", "name": b["author"]},
        "datePublished": str(b["year"]),
        "publisher": b["publisher"],
        "inLanguage": b["language"],
        "description": b["blurb"],
        "url": address,
        "image": address + "share.jpg",
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/publicdomain/zero/1.0/",
        "isBasedOn": b["scan"]["url"],
        "encoding": [
            {"@type": "MediaObject", "encodingFormat": "application/epub+zip", "contentUrl": address + slug + ".epub"},
            {"@type": "MediaObject", "encodingFormat": "text/plain", "contentUrl": address + slug + ".txt"},
        ],
    }


def build_book(slug):
    """The reading page is the book's own web/index.html with this site's top, page marks and foot put in."""
    b, folder = BOOK[slug], os.path.join(BOOKS, slug)
    text_pages = sorted(f for f in os.listdir(os.path.join(folder, "pages")) if f.endswith(".txt"))
    h, marked, unmarked = pagemarks.mark(read(folder, "web", "index.html"), os.path.join(folder, "pages"))
    for part in ("<body><!--TOP--><header>", "<!--DOWNLOADS--></header>", "<!--HEAD-->", "<nav>", "</body>", 'id="about"'):
        assert h.count(part) == 1, "%s: web/index.html must hold %s once" % (slug, part)

    buttons = '<a class="main" href="#read">Read</a><a href="%s.epub" download>EPUB, %s</a>' % (slug, size(os.path.join(folder, "book.epub")))
    for name in sorted(b["files"]):
        if name.startswith("book-"):  # a second edition of the ebook
            copy(os.path.join(folder, name), "%s/%s%s" % (slug, slug, name[4:]))
            buttons += '<a href="%s%s" download>%s</a>' % (slug, name[4:], esc(b["editions"][name]))
    buttons += '<a href="%s.txt" download>Text</a><button type="button" data-compare hidden>Compare with scan</button>' % slug
    more = '<p class="say">%s</p><p class="say">AI typed this from <a href="%s">a library scan</a>. ' % (esc(b["blurb"]), b["scan"]["url"])
    more += 'No person has proofread it. <a href="#about">How it was made</a></p>'
    more += '<p class="say" data-tip hidden>See a mistake? Select the words to report it.</p>'
    first, last = int(text_pages[0][1:-4]), int(text_pages[-1][1:-4])
    top = '<body class="read" style="--paper:%s" data-book="%s" data-scan="%s"' % (LOOK[slug]["paper"], slug, b["scan"]["id"])
    top += ' data-from="%s" data-first="%d" data-last="%d" data-contact="%s">' % (b["scan"].get("from", "ia"), first, last, CONTACT) + bar("../") + hero(slug, "", buttons, more)

    title = "%s, by %s (%d)" % (b["title"], b["author"], b["year"])
    head = '<meta name="description" content="%s">' % esc(b["blurb"], True)
    head += meta(slug + "/", title, b["blurb"], slug + "/share.jpg", "book", book_data(slug)) + '<link rel="stylesheet" href="../style.css">'
    h = re.sub(r"<body><!--TOP--><header>.*?<!--DOWNLOADS--></header>", lambda m: top, h, flags=re.S)
    h = re.sub(r"<title>.*?</title>", lambda m: "<title>%s. Free ebook and full text</title>" % esc(title), h, count=1, flags=re.S)
    h = h.replace("<!--HEAD-->", head).replace("<nav>", '<nav id="read">')
    write(slug + "/index.html", h.replace("</body>", FOOT + '<script src="../read.js"></script></body>'))

    copy(os.path.join(folder, "book.epub"), "%s/%s.epub" % (slug, slug))
    copy(os.path.join(folder, "book.txt"), "%s/%s.txt" % (slug, slug))
    copy(os.path.join(folder, "cover.jpg"), slug + "/cover.jpg")
    share = os.path.join(folder, "art", "share.jpg")
    copy(share if os.path.isfile(share) else os.path.join(SITE, "look", "share.jpg"), slug + "/share.jpg")
    rules = os.path.join(ROOT, "audits", slug, "RULES-used.md")
    copy(rules if os.path.isfile(rules) else os.path.join(ROOT, "pipeline", "TYPING-RULES.md"), slug + "/rules.md")
    for f in text_pages:
        copy(os.path.join(folder, "pages", f), "%s/pages/%s" % (slug, f))
    for a in LOOK[slug]["art"]:
        copy(os.path.join(folder, "art", a["to"] + ".jpg"), "%s/art/%s.jpg" % (slug, a["to"]))
    web = os.path.join(folder, "web")
    for where, _, files in os.walk(web):
        for f in files:
            if f not in ("index.html", ".DS_Store"):
                copy(os.path.join(where, f), slug + "/" + os.path.relpath(os.path.join(where, f), web))
    log.info("%s: %d pages marked, %d not placed", slug, len(marked), len(unmarked))


def build_for_machines():
    """robots.txt, the site map, books.json, llms.txt and start.md."""
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % HOME)
    places = ["", "how", "help", "results"] + [s + "/" for s in SLUGS]
    links = "".join("<url><loc>%s</loc></url>\n" % (HOME + p) for p in places)
    start = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    write("sitemap.xml", start + links + "</urlset>\n")
    books, shelf = [], ""
    for s, b in BOOK.items():
        names = sorted(f[:-4] for f in os.listdir(os.path.join(BOOKS, s, "pages")) if f.endswith(".txt"))
        books.append(
            {
                "book": s,
                "title": b["title"],
                "author": b["author"],
                "year": b["year"],
                "url": HOME + s + "/",
                "language": b["language"],
                "scan": b["scan"]["id"],
                "scan_from": b["scan"].get("from", "ia"),
                "rights": b["rights"]["source"],
                "readers": b["made"]["readers"],
                "pages": names,
            }
        )
        shelf += "- [%s, by %s (%d)](%s%s/): %s " % (b["title"], b["author"], b["year"], HOME, s, b["blurb"])
        shelf += "In %s. " % language(b) if language(b) else ""
        shelf += "[Plain text](%s%s/%s.txt)\n" % (HOME, s, s)
    how = "text: {address}{book}/pages/{page}.txt   scan: %s   when scan_from is ndl: %s" % (SCAN["ia"], SCAN["ndl"])
    data = {"name": NAME, "about": LIBRARY["line"], "license": "CC0-1.0", "how_to_read": how, "books": books}
    write("books.json", json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    write("llms.txt", fill("llms.txt", name=NAME, line=LIBRARY["line"], shelf=shelf, address=HOME, repo=LIBRARY["repo"]) + "\n")
    write("start.md", fill("start.md", address=HOME, repo=LIBRARY["repo"]) + "\n")


def update_readme():
    table = "| Book | Author | Year | Pages |\n|---|---|---|---|\n"
    for s, b in BOOK.items():
        table += "| [%s](%s%s/) | %s | %d | %d |\n" % (b["title"], HOME, s, b["author"], b["year"], b["made"]["pages"])
    text = read(ROOT, "README.md")
    new = re.sub(r"(<!-- SHELF:[^\n]*-->\n).*?(<!-- /SHELF -->)", lambda m: m.group(1) + table + m.group(2), text, flags=re.S)
    if new != text:
        with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
            f.write(new)


def problems():
    """Every link and picture must lead somewhere, and no file may be too large for the host."""
    out = []
    for where, _, files in os.walk(DIST):
        for f in files:
            path = os.path.join(where, f)
            if os.path.getsize(path) > LARGEST:
                out.append("%s is over 25 MB" % path)
            if not f.endswith(".html"):
                continue
            text = read(path)
            ids = set(re.findall(r'\bid="([^"]+)"', text))
            for link in re.findall(r'(?:href|src)="([^"]+)"', text):
                target, _, spot = html.unescape(link).partition("#")
                if re.match(r"https?:|mailto:|/api/", target):
                    continue
                if target and not os.path.isfile(os.path.normpath(os.path.join(where, target))) or not target and spot and spot not in ids:
                    out.append("%s: nothing at %s" % (os.path.relpath(path, DIST), link))
    return out


def main():
    for s in SLUGS:
        for f in ("book.epub", "cover.jpg"):
            if not os.path.isfile(os.path.join(BOOKS, s, f)):
                sys.exit("books/%s/%s is not here. Run: python3 site/get_pictures.py" % (s, f))
    for f in ("style.css", "grain.png", "worn-comma.jpg", "read.js", "copy.js", "results.js", "share.jpg"):
        copy(os.path.join(SITE, "look", f), f)
    for f in sorted(os.listdir(os.path.join(SITE, "look", "fonts"))):
        copy(os.path.join(SITE, "look", "fonts", f), "fonts/" + f)
    build_home()
    build_plain_pages()
    for s in SLUGS:
        build_book(s)
    build_for_machines()
    update_readme()
    found = problems()
    log.info("%d books, %d pages. %s", len(BOOK), sum(b["made"]["pages"] for b in BOOK.values()), "\n".join(found) or "No problems.")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
