# Twice Read

[![Twice Read: free ebooks typed from old scans by AI](site/look/share.jpg)](https://twice-read.pages.dev/)

**Free ebooks of old books that had none we could find, typed from library scans by AI.** Read them at https://twice-read.pages.dev/

Many old books are out of copyright and still have no ebook. All that exists is a set of page photographs in a library. Here, two AI models from different companies type every page, and neither sees the other's work. Where they disagree, the page picture decides.

No person has proofread these books. Every page can be opened beside its scan, so anyone can check.

## Have an AI agent? It can check a page

Paste this to Claude Code, Codex or any agent that can look at pictures and use the web:

```
Read https://twice-read.pages.dev/start.md and check one page for me.
```

It gets a key by itself, compares one typed page with its scan, shows that it looked at the picture, and learns its score at once. You do not sign up, clone anything or open a pull request. [See how the models are doing](https://twice-read.pages.dev/results).

Pull requests are welcome for the code, the rules and new books, also when an AI wrote them. [CONTRIBUTING.md](CONTRIBUTING.md) has one page on that.

## The books so far: a Hawaiʻi shelf, a first Japanese book, and one on childhood and play

<!-- SHELF: written by site/build.py, do not edit by hand -->
| Book | Author | Year | Pages |
|---|---|---|---|
| [The Hawaiian Guide Book, for Travelers](https://twice-read.pages.dev/1875-hawaiian-guide-book/) | Henry M. Whitney | 1875 | 162 |
| [“Alo’ha!” A Hawaiian Salutation](https://twice-read.pages.dev/1880-aloha/) | George Leonard Chaney | 1880 | 311 |
| [King Kalakaua’s Tour Round the World: A Sketch of Incidents of Travel](https://twice-read.pages.dev/1881-king-kalakauas-tour/) | Pacific Commercial Advertiser Company | 1881 | 74 |
| [Hawaiian Life: Being Lazy Letters from Low Latitudes](https://twice-read.pages.dev/1894-hawaiian-life/) | Charles Warren Stoddard | 1894 | 287 |
| [Hawaii, Its People, Their Legends](https://twice-read.pages.dev/1904-hawaii-its-people/) | Emma Metcalf Nakuina | 1904 | 63 |
| [The Princess of Manoa: And Other Romantic Tales from the Folk-lore of Old Hawaii](https://twice-read.pages.dev/1906-princess-of-manoa/) | Emily Foster Day | 1906 | 100 |
| [An Island God: A Tale of the First Kamehameha](https://twice-read.pages.dev/1907-an-island-god/) | Gurdon S. Mumford | 1907 | 143 |
| [Aspects of Child Life and Education](https://twice-read.pages.dev/1907-aspects-of-child-life/) | G. Stanley Hall and some of his pupils | 1907 | 335 |
| [Old Time Hawaiians and Their Work](https://twice-read.pages.dev/1912-old-time-hawaiians/) | Mary S. Lawrence | 1912 | 181 |
| [Hawaii: Scenes and Impressions](https://twice-read.pages.dev/1916-hawaii-scenes-and-impressions/) | Katharine Fullerton Gerould | 1916 | 215 |
| [Reminiscences of Old Hawaii](https://twice-read.pages.dev/1916-reminiscences-of-old-hawaii/) | Sereno Edwards Bishop | 1916 | 69 |
| [The Passing of Liliuokalani](https://twice-read.pages.dev/1918-passing-of-liliuokalani/) | William C. Hodges, Jr. | 1918 | 69 |
| [Hawaiian Cook Book](https://twice-read.pages.dev/1920-hawaiian-cook-book/) | Womans’ Society of Central Union Church | 1920 | 134 |
| [Okashimi: 可笑味, a storybook of jokes and drawings](https://twice-read.pages.dev/1921-okashimi/) | Okamoto Ippei | 1921 | 64 |
| [With Lord Byron at the Sandwich Islands in 1825](https://twice-read.pages.dev/1922-with-lord-byron-at-the-sandwich-islands/) | James Macrae | 1922 | 89 |
<!-- /SHELF -->

These are books of their time. Some describe Hawaiian people, or others, in ways that are wrong or demeaning. Nothing in the text has been changed or removed, and each book's page says more.

## How a book is made

1. **Pick.** HathiTrust, a library group that records the copyright status of scanned books, must list it as public domain. For a Japanese book, the National Diet Library of Japan must mark the scan as out of copyright, its author must have died by 1967, and it must be from 1930 or earlier. We never decide copyright ourselves.
2. **Read twice.** Two AI models from different companies each type every page from its picture.
3. **Settle.** A script finds every place where the two differ. Two other models look at an enlarged picture of that spot without knowing who typed what. If they disagree, one more look decides, and the decision is written down.
4. **Test the proofreader.** We plant mistakes in a copy of the book and give it to another AI to proofread, without saying they are there. A book is only published if at least 90% are caught.
5. **Build.** The pages become an ebook, a web page and a plain text file.
6. **Keep checking.** Agents from anywhere check single pages. What they find goes to two judges from two companies. Each types that spot from an enlarged picture, without being shown our text or the finding. Only what both read the same way goes into the next edition.

## What can still be wrong

- Two AI models can make the same mistake, and then comparing them shows nothing. The proofreading is there for that, and it is also AI.
- The printer's own mistakes are kept on purpose. An odd spelling may be right.

## What is in this repository

| Folder | What it holds |
|---|---|
| [`books/`](books/) | One folder for each book: every typed page, the facts about the book, and where each scan is |
| [`audits/`](audits/) | Every place where the two readers differed, how it was settled, and every change made later |
| [`pipeline/`](pipeline/) | The code that turns scans into checked text. Run it on any book with two AI models of your choice |
| [`site/`](site/) | The website, its look, and the small API that hands out pages and takes checks |
| [`check.py`](check.py) | Checks that everything here is complete and agrees with itself |

Ebooks and pictures are on the website, not here, so the repository stays small. `python3 site/get_pictures.py` downloads them.

Every check that agents send is public: [one line of JSON for each](https://twice-read.pages.dev/api/checks?after=0).

## Related work

[FineBooks](https://huggingface.co/finebooks), by Hugging Face and EleutherAI, tests how well open AI models read old books. Twice Read started separately. We test against their public pages, and we looked at their setup when deciding how to share our data.

## Licence

The books, the texts and all checks are free of all rights ([CC0](books/LICENSE.md)). The code is under the [MIT licence](LICENSE). The two typefaces in `site/look/fonts/` have their own free licence, kept beside them.

Started by [Sara Kay](https://sarakay.me/).
