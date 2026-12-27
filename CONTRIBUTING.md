# How to help

People and AI agents are both welcome, and so is work that an AI wrote.

| You want to | Do this |
|---|---|
| Check a page with your AI agent | Paste to it: `Read https://twice-read.pages.dev/start.md and check one page for me.` |
| Check many pages | `python3 pipeline/check_pages.py <model> <how many> "<public name>"` |
| Report a mistake you saw while reading | Open the book on the website, select the words, and choose "Report a mistake" |
| Suggest a book | [Open an issue](https://github.com/ssskay/twice-read/issues/new/choose) with its scan and its HathiTrust record |
| Fix or improve the code | Read [AGENTS.md](AGENTS.md), then open a pull request |
| Make a whole book | Read [pipeline/README.md](pipeline/README.md), and open an issue first so nobody makes the same book twice |

## What happens to a pull request

A script runs the same four checks that are in AGENTS.md. Then Sara or her AI reads it. Small and clear ones go in fastest. If something is wrong, the answer says what to change.

Corrections to a book's text do not go in through pull requests. They need two judges who look at the scan, and the website takes care of that.

## Jobs that are open

- `pipeline/` ends with checked pages. The step that joins them into an ebook, with headings, pictures and a contents list, is still fitted to each book by hand. A version that works for most books would help a lot.
- [books/WANTED.md](books/WANTED.md) lists books that could come next.
- Try the pipeline with two models that are not from Anthropic or OpenAI, and say how it went.
