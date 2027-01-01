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

The scan of page `s042` is at `https://archive.org/download/<scan id>/page/leaf42.jpg`. The scan id is in `book.json`. When `scan.from` is `ndl`, the scan is at the National Diet Library of Japan: `https://dl.ndl.go.jp/api/iiif/<scan id>/R0000042/full/full/0/default.jpg`. One of those pictures can show two printed pages, and the typed page then holds both, the right one first.

In a Japanese page, `｜小坊主《こばうず》` is 小坊主 with the small reading kana printed beside it, and `＜` `＞` stand around words with emphasis marks.

`book.epub`, `cover.jpg`, `art/` and `web/images/` are not in the repository. `python3 site/get_pictures.py` downloads them from the website.

Do not edit a page by hand. The text only changes after two judges have looked at the scan, and the change is written down in `audits/`.
