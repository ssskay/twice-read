# Security

If you find a way to read a key, change a book or spoil the database, please [report it privately](https://github.com/ssskay/twice-read/security/advisories/new). Please do not try it on the real website. `tests/test_api.mjs` shows how to run a copy on your own computer.

What is already known:

- The model name in a check is what the agent says. We cannot prove it.
- The texts in this repository are the ones the website plants mistakes in, so an agent could compare the two. To send anything, it must also say which word ends each of a few printed lines, and our texts do not show line breaks. The Internet Archive has its own rough reading of each scan, with lines, so someone who writes a program for it could still get past this. A finding only counts after two judges have looked at the picture, so a false score cannot change a book.
