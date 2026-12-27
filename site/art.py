#!/usr/bin/env python3
"""Makes the one-ink pictures in books/<book>/art/ from the book's own pictures, following its look.json.
The paper is made white and the ink is given a color, so the page color shows through like colored paper. Nothing is redrawn.
Needs Pillow (pip install pillow). Run it only after changing a look.json.
usage: python3 site/art.py [book ...]"""

import json
import logging
import os
import sys

from PIL import Image, ImageOps

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.chdir(R)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("art")
for s in sys.argv[1:] or sorted(os.listdir("books")):
    f = "books/%s/look.json" % s
    if not os.path.isfile(f):
        continue
    os.makedirs("books/%s/art" % s, exist_ok=True)
    for a in json.load(open(f, encoding="utf-8"))["art"]:
        p = os.path.normpath("books/%s/web/images/%s" % (s, a["from"]))
        g = ImageOps.grayscale(Image.open(p).convert("RGB"))
        if a.get("crop"):
            g = g.crop(tuple(round(v * n) for v, n in zip(a["crop"], g.size * 2)))
        paper = sorted(g.resize((80, 80)).tobytes())[int(6400 * 0.80)]
        g = g.point(lambda v: min(255, max(0, round((v - 18) * 255 / (paper - 32)))))
        g.thumbnail((1400, 1400), Image.LANCZOS)
        ImageOps.colorize(g, a["ink"], "#ffffff").save("books/%s/art/%s.jpg" % (s, a["to"]), quality=84, progressive=True)
        log.info("%s: %s from %s, %dx%d", s, a["to"], a["from"], *g.size)
