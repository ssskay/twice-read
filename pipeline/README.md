# The pipeline

Turns page scans into checked text. This is the part you can run yourself, on any book, with any two AI models that can look at pictures.

## What you need

- Python 3.9 or later with `pip install -r pipeline/requirements.txt`
- Node 20.11 or later, for the planted mistakes
- Two AI programs you are signed in to. `claude` and `codex` work as they are. For anything else, name a command in `job.json`

It uses your own plans. It removes API keys from the environment before it starts a program, so it cannot run up a bill by accident.

## Try it

Make a folder with a `job.json`:

```json
{
  "scan": "passingofliliuok00hodg",
  "pages": [43, 45, 65],
  "readers": ["claude-sonnet-5-6", "gpt-5.6-sol"],
  "referees": ["claude-opus-5-6", "gpt-6.3-astra"],
  "proofreader": "gpt-6.2-sol"
}
```

`scan` is the last part of the scan's address at the Internet Archive. `pages` are picture numbers in that scan. Then:

```
python3 pipeline/make.py work/my-book all
```

Three pages take about ten questions. You can stop at any time and run the same line again. Finished pages are kept.

## The steps

| Step | What happens | What it writes |
|---|---|---|
| `read` | Two models from two companies type every page. Each runs in an empty folder that holds only that page's pictures | `readings/A/`, `readings/B/` |
| `compare` | A script finds every place where the two differ | `spots.json` |
| `referee` | Two other models look at each place, with the two versions in random order and no names | `referees/` |
| `accept` | Where both referees agree, that version is taken | `accepted/`, `rulings.json`, `open.json` |
| `audit` | A script plants mistakes in a copy. Another model proofreads it without being told | `audit/result.json` |

`open.json` lists the places the referees did not settle. Look at the scan and answer them in `decisions.json`, then run `accept` again:

```json
{ "s042-02": { "pick": "B", "why": "the a is worn but there is ink left" } }
```

A pick is `"A"`, `"B"` or `{"text": "what is really printed"}`.

## Other settings in job.json

| Setting | What it does |
|---|---|
| `at_once` | How many questions run side by side. 6 if you do not say |
| `planted_per_page` | How many mistakes the audit plants on each page. 2 if you do not say |
| `seed` | A number. The same number plants the same mistakes and shuffles the same way |
| `commands` | How to ask a model that is not from Anthropic or OpenAI. `models.py` shows the form |

A file named `rules.md` in the folder is added to the typing rules, for anything special about one book. A file named `STOP` stops new questions.

## What is not here yet

The last step, joining the pages into an ebook with headings, pictures and a contents list, is still fitted to each book by hand.

## The files

`make.py` runs the steps. `models.py` asks a model a question. `prompts.py` holds the questions. `pictures.py` gets and cuts the pictures. `compare.py` finds the differences. `plant.mjs` uses the website's own code to plant and score mistakes. `check_pages.py` checks pages for the website with a model you are signed in to. `judge.py` is for the library's owner: it has two judges look at what agents send in.
