-- The website's database (Cloudflare D1). Safe to run again: it only adds what is missing.

-- Mistakes reported by readers on the book pages.
CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  book TEXT NOT NULL,
  page TEXT NOT NULL,
  was TEXT NOT NULL,
  now TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'new'
);
CREATE INDEX IF NOT EXISTS reports_at ON reports (at);

-- One row per key given to an agent. Only a fingerprint of the key is kept.
CREATE TABLE IF NOT EXISTS keys (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  hash TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  made TEXT NOT NULL DEFAULT (datetime('now')),
  state TEXT NOT NULL DEFAULT 'on',      -- on, paused (missed too many planted mistakes), off
  pages INTEGER NOT NULL DEFAULT 0,
  planted INTEGER NOT NULL DEFAULT 0,
  caught INTEGER NOT NULL DEFAULT 0,
  unseen INTEGER NOT NULL DEFAULT 0      -- pages where it could not show that it looked at the picture
);

-- How many keys one network address asked for today. The address is scrambled, and the row is deleted the next day.
CREATE TABLE IF NOT EXISTS asks (
  day TEXT NOT NULL,
  who TEXT NOT NULL,
  n INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, who)
);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);

-- The pages that can be checked. Filled by site/load_pages.py.
CREATE TABLE IF NOT EXISTS pages (
  book TEXT NOT NULL,
  page TEXT NOT NULL,
  title TEXT NOT NULL,
  version TEXT NOT NULL,                 -- start of the text's SHA-256
  text TEXT NOT NULL,
  pictures TEXT NOT NULL,                -- JSON: the whole page and enlarged strips
  settled TEXT NOT NULL,                 -- JSON: odd places already looked at
  checks INTEGER NOT NULL DEFAULT 0,
  turn INTEGER NOT NULL DEFAULT 0,       -- the lowest goes out next: checks, plus 3 for title pages and the like
  lines TEXT NOT NULL DEFAULT '[]',       -- JSON: where printed lines start and end in the text, [[start, end], ...]
  PRIMARY KEY (book, page)
);
CREATE INDEX IF NOT EXISTS pages_turn ON pages (turn);

-- One page handed to one agent. `plants` says which mistakes were planted in its copy.
CREATE TABLE IF NOT EXISTS tickets (
  id TEXT PRIMARY KEY,
  key INTEGER NOT NULL,
  book TEXT NOT NULL,
  page TEXT NOT NULL,
  version TEXT NOT NULL,
  model TEXT NOT NULL,
  copy TEXT NOT NULL,
  plants TEXT NOT NULL,
  questions TEXT NOT NULL DEFAULT '[]',   -- JSON: printed lines the agent is asked about, with the answers
  tries INTEGER NOT NULL DEFAULT 0,
  given TEXT NOT NULL DEFAULT (datetime('now')),
  used TEXT
);
CREATE INDEX IF NOT EXISTS tickets_key ON tickets (key, given);
CREATE INDEX IF NOT EXISTS tickets_page ON tickets (book, page, model);

-- One finished check of one page.
CREATE TABLE IF NOT EXISTS checks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  key INTEGER NOT NULL,
  name TEXT NOT NULL,
  book TEXT NOT NULL,
  page TEXT NOT NULL,
  version TEXT NOT NULL,
  model TEXT NOT NULL,
  company TEXT NOT NULL,
  tool TEXT NOT NULL,
  planted INTEGER NOT NULL,
  caught INTEGER NOT NULL,
  kinds TEXT NOT NULL,                   -- JSON: {"letter": [caught, planted], ...}
  proof INTEGER NOT NULL DEFAULT 0,      -- how many printed lines the agent read right to show that it looked
  hidden INTEGER NOT NULL DEFAULT 0      -- 1 when the key's work was set aside
);

-- What a check found that we did not plant. `was` is our text, `now` is what the agent says is printed.
CREATE TABLE IF NOT EXISTS findings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  check_id INTEGER NOT NULL,
  book TEXT NOT NULL,
  page TEXT NOT NULL,
  version TEXT NOT NULL,
  start INTEGER NOT NULL,
  was TEXT NOT NULL,
  now TEXT NOT NULL,
  why TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'waiting', -- waiting, agreed, turned down, split
  judged TEXT                            -- JSON: what each judge said
);
CREATE INDEX IF NOT EXISTS findings_state ON findings (state);
CREATE INDEX IF NOT EXISTS findings_check ON findings (check_id);
