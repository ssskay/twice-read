# The books

One folder for each book, named by year and title.

| File | What it holds |
|---|---|
| `book.json` | Title, author, scan, rights record, the models that read it, and how the test went |
| `pages/s042.txt` | One typed page. The number is the picture's number in the scan |
| `book.txt` | The whole book as plain text |
| `scan.json` | For each page, the size of its picture and where the print is on it |
| `web/index.html` | The reading page, before the website puts its own top and foot on it |
| `look.json` | The book's paper color, and which of its own pictures are printed on it |

The scan of page `s042` is at `https://archive.org/download/<scan id>/page/leaf42.jpg`. The scan id is in `book.json`.

`book.epub`, `cover.jpg`, `art/` and `web/images/` are not in the repository. `python3 site/get_pictures.py` downloads them from the website.

Do not edit a page by hand. The text only changes after two judges have looked at the scan, and the change is written down in `audits/`.
