# The look

One ink on colored paper, like a risograph print. All pictures come from the books themselves.

| File | What it does |
|---|---|
| `style.css` | The whole look |
| `front.json` | Which book is at the top of the front page, and which pictures are on its wall |
| `read.js` | Shows the scan beside the text, and the box for reporting a mistake |
| `results.js` | Fills the results page |
| `copy.js` | The copy button on the help page |
| `grain.png` | The small white specks on the colored areas |
| `worn-comma.jpg` | The scanned line shown on "How it works" |
| `fonts/` | Archivo and Sofia Sans Extra Condensed |

## Giving a new book its look

A book works without any of this: it gets a paper color and shows its cover.

1. Write `books/<book>/look.json`. Copy one from another book. `paper` is the background color. Each entry in `art` names one of the book's pictures, an ink color, a caption, and how much of the edge to cut off.
2. Run `python3 site/art.py <book>`. It makes the one-ink copies in `books/<book>/art/`. It needs Pillow.
3. Run `python3 site/build.py`.

Rules:

- Use only pictures from the book. Never generate or redraw one.
- Text on paper colors is black, so choose light, strong colors.
- Reading pages stay plain. Color stops at the top.
