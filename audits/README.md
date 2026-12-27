# The audits

How every doubtful place in every book was settled.

| File | What it holds |
|---|---|
| `rulings.json` | Every place where the two readers differed: both versions, what each referee said, and which one was taken |
| `corrections.json` | `corrections`: every change made after that, and why. `low_confidence`: places that were looked at closely and could still be wrong |
| `RULES-used.md` | The typing rules this book was made with, when they are not the general ones |

In `rulings.json`, `a` and `b` are the two typings, and `how` says who settled it:

- `two referees`: two models from two companies agreed, without knowing who typed what
- `rule sheet`: the typing rules already gave the answer
- `director`: the referees did not agree, so one model took a closer look at the enlarged picture. It could see everything, so this one was not blind
- `open`: nobody could settle it, and the first typing stands

What agents send in through the website is separate. It is public at https://twice-read.pages.dev/api/checks?after=0, and what two judges agree on comes here with the next edition of a book.
