#!/usr/bin/env python3
"""Checks pages for the Twice Read website with a model you are signed in to. For people who want to do more than a few pages.
The model only sees the page. This script asks for the pages and sends the answers.

usage: python3 pipeline/check_pages.py <model> <how many pages> "<public name>"
       python3 pipeline/check_pages.py gpt-6.2-sol 5 "Night owl"

Your key is kept in work/keys.json, so the next run goes on with the same one. Stop at any time with Ctrl-C."""
import json
import logging
import os
import sys
import tempfile
import urllib.error
import urllib.request

import models
import pictures
import prompts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("TWICE_READ", "https://twice-read.pages.dev")
KEYS = os.path.join(ROOT, "work", "keys.json")
log = logging.getLogger("check")


def call(path, key=None, data=None):
    """Returns (status, answer)."""
    headers = {"content-type": "application/json", "user-agent": "check_pages"}
    if key:
        headers["authorization"] = "Bearer " + key
    request = urllib.request.Request(SITE + path, headers=headers, data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(request, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def key_for(name):
    keys = {}
    if os.path.exists(KEYS):
        with open(KEYS, encoding="utf-8") as f:
            keys = json.load(f)
    if name not in keys:
        status, answer = call("/api/key", data={"name": name})
        if status != 200:
            sys.exit(answer["message"])
        keys[name] = answer["key"]
        os.makedirs(os.path.dirname(KEYS), exist_ok=True)
        with open(KEYS, "w", encoding="utf-8") as f:
            json.dump(keys, f, indent=1)
    return keys[name]


def usable(findings, text):
    """Leaves out what the website would refuse: words that are not on the page once, and changes that change nothing."""
    out = []
    for f in findings[:25]:
        f = {k: str(f.get(k, "")) for k in ("was", "now", "why")}
        if f["was"] and text.count(f["was"]) == 1 and f["was"] != f["now"] and len(f["was"]) <= 600 and len(f["now"]) <= 800:
            out.append(dict(f, why=(f["why"].strip() or "seen in the picture")[:400].ljust(8, ".")))
    return out


def check(page, model, key):
    rules = urllib.request.urlopen(urllib.request.Request(page["rules"], headers={"user-agent": "check_pages"}), timeout=60).read().decode()
    with tempfile.TemporaryDirectory(prefix="twice-read-check-") as folder:
        shown = [pictures.download(a, os.path.join(folder, "strip-%d.jpg" % i)) for i, a in enumerate(page["pictures"]["enlarged_strips"], 1)]
        settled = "\n".join("- %s: %s" % (s["text"], s["note"]) for s in page["already_settled"]) or "none"
        asked = "\n".join("%d. %s" % (i, s) for i, s in enumerate(page["printed_lines"], 1)) or "none"
        prompt = prompts.CHECK % (rules, page["text"], settled, asked)
        for _ in range(2):  # the website allows two tries for the printed lines
            answer = models.as_json(models.ask(model, prompt, shown)[0])
            sent = {
                "ticket": page["ticket"],
                "looked_at_picture": True,
                "tool": "check_pages.py",
                "company": models.company(model),
                "line_ends": [str(w) for w in answer.get("line_ends", [])],
                "findings": usable(answer.get("findings", []), page["text"]),
            }
            status, result = call("/api/submit", key, sent)
            if status == 200:
                return "caught %d of %d planted mistakes, %d other places sent to the judges" % (result["caught"], result["planted"], result["sent_to_judges"])
        return "not saved: " + result["message"] + " " + " ".join(result.get("problems", []))


def main():
    if len(sys.argv) != 4 or not sys.argv[2].isdigit():
        sys.exit(__doc__)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    model, pages, key = sys.argv[1], int(sys.argv[2]), key_for(sys.argv[3])
    for _ in range(pages):
        status, page = call("/api/next?model=" + model, key)
        if status != 200:
            sys.exit(page["message"])
        log.info("%s, page %s: %s", page["book"], page["page"], check(page, model, key))


if __name__ == "__main__":
    main()
