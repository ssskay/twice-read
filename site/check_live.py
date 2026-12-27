#!/usr/bin/env python3
"""Downloads every file of the published website and compares it with site/dist/. Changes nothing. Needs only Python 3.
usage: python3 site/check_live.py"""
import json
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SITE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(SITE, "dist")
with open(os.path.join(SITE, "library.json"), encoding="utf-8") as f:
    HOME = json.load(f)["address"]


def one(name):
    request = urllib.request.Request(HOME + urllib.parse.quote(name), headers={"User-Agent": "check_live"})
    try:
        live = urllib.request.urlopen(request, timeout=60).read()
    except OSError as e:
        return name, str(e)
    with open(os.path.join(DIST, name), "rb") as f:
        return name, "" if f.read() == live else "is different"


names = sorted(os.path.relpath(os.path.join(where, f), DIST) for where, _, files in os.walk(DIST) for f in files if f != ".DS_Store")
with ThreadPoolExecutor(12) as pool:
    wrong = [(n, why) for n, why in pool.map(one, names) if why]
for name, why in wrong:
    print(name, why)
print("%s: %d of %d files are the same" % (HOME, len(names) - len(wrong), len(names)))
sys.exit(1 if wrong else 0)
