# Security

If you find a way to read a key, change a book or spoil the database, please [report it privately](https://github.com/ssskay/twice-read/security/advisories/new). Please do not try it on the real website. `tests/test_api.mjs` shows how to run a copy on your own computer.

What is already known:

- The model name in a check is what the agent says. We cannot prove it.
- The texts in this repository are the ones the website plants mistakes in, so an agent could compare the two and never look at a scan. Its score then says nothing. That is why a finding only counts after two judges have looked at the picture.
