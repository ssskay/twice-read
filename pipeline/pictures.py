"""Gets a page's picture from the Internet Archive and cuts the enlarged halves the models look at.
Needs Pillow, numpy and scipy."""
import io
import os
import time
import urllib.request

import numpy as np
from PIL import Image
from scipy import ndimage

LONGEST = 1560  # the longest side of an enlarged half, in pixels
AGENT = {"User-Agent": "twice-read pipeline (https://twice-read.pages.dev/)"}


def download(address, path):
    """Saves one picture. Tries again a few times, because the Archive is sometimes busy."""
    for wait in (5, 20, 60, None):
        try:
            data = urllib.request.urlopen(urllib.request.Request(address, headers=AGENT), timeout=120).read()
            Image.open(io.BytesIO(data)).verify()
            break
        except Exception:
            if wait is None:
                raise
            time.sleep(wait)
    with open(path, "wb") as f:
        f.write(data)
    return path


def fetch(scan, page, folder):
    """The full picture of one page. Kept in the folder, so it is downloaded once."""
    path = os.path.join(folder, page + "-scan.jpg")
    if not os.path.exists(path):
        download("https://archive.org/download/%s/page/leaf%d.jpg" % (scan, int(page[1:])), path)
        time.sleep(1)  # one at a time, with a pause
    return path


def text_box(gray):
    """Where the print is on the page: (left, top, right, bottom)."""
    width, height = gray.size
    scale = 1000 / height
    small = np.asarray(gray.resize((round(width * scale), 1000), Image.BOX), float)
    tiny = np.asarray(gray.resize((round(width * scale / 4), 250), Image.BOX))
    paper = Image.fromarray(ndimage.percentile_filter(tiny, 80, 11)).resize((small.shape[1], 1000), Image.BILINEAR)
    ink = small < np.asarray(paper, float) - 28
    ink[:12] = ink[-12:] = False
    ink[:, :8] = ink[:, -8:] = False
    labels, _ = ndimage.label(ndimage.binary_dilation(ink, np.ones((5, 21))))
    boxes = []
    for rows, cols in ndimage.find_objects(labels):
        h, w = rows.stop - rows.start, cols.stop - cols.start
        at_the_edge = cols.start <= 10 or cols.stop >= small.shape[1] - 10
        if (at_the_edge and w < 60) or w < 28 or h > 12 * w or ink[rows, cols].sum() < 25:
            continue
        boxes.append((cols.start, rows.start, cols.stop, rows.stop))
    if not boxes:
        return 0, round(height * 0.04), width, round(height * 0.97)
    b, u = np.array(boxes) / scale, height / 4700
    return (
        round(max(0, b[:, 0].min() - 130 * u)),
        round(max(0, b[:, 1].min() - 120 * u)),
        round(min(width, b[:, 2].max() + 130 * u)),
        round(min(height, b[:, 3].max() + 160 * u)),
    )


def cut(scan_path, page, folder):
    """Three pictures of the page: all of it, the upper half and the lower half of the text."""
    names = [os.path.join(folder, "%s-%s.jpg" % (page, n)) for n in ("full", "top", "bottom")]
    if all(os.path.exists(n) for n in names):
        return names
    image = Image.open(scan_path).convert("RGB")
    left, top, right, bottom = text_box(image.convert("L"))
    middle, lap = (top + bottom) // 2, round(130 * image.height / 4700)
    whole = image.copy()
    whole.thumbnail((1500, 1500), Image.LANCZOS)
    whole.save(names[0], quality=82)
    for name, y0, y1 in ((names[1], top, middle + lap), (names[2], middle - lap, bottom)):
        half = image.crop((left, y0, right, y1))
        half.thumbnail((LONGEST, LONGEST), Image.LANCZOS)
        half.save(name, quality=88)
    return names
