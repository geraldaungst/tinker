# Tinker

Source for https://tinker.quisitivity.com/ — interactive tools for teachers,
families, and students. Static files only; everything runs in the browser.
No accounts, cookies, analytics, or stored student data. See the Tinker
Project Brief for decisions and constraints.

## Layout

- `index.html` — home page, with a card for each activity
- `css/tinker.css` — the one shared stylesheet: design tokens (colors, type,
  spacing, shadows) and shared components (buttons, links, panels, header,
  footer). Colors are defined only as custom properties on `:root`.
- `fonts/` — self-hosted fonts with their licenses. In use: Andika (body
  text) and Fraunces (headings, trimmed variable file). Not used yet, kept
  for planned sections: Fraunces 600 and Instrument Sans.
- `nim/` — the Nim game. `index.html` and `nim.css` are the page and its
  game-only styles; `nim.py` is the page layer (the only module that
  imports `pyscript`); `board.py`, `rules.py`, `gamedata.py` and
  `defaults.py` are plain Python with no browser dependency; `nim_test.py`
  tests them and is not uploaded.
- `vendor/pyscript/`, `vendor/micropython/` — PyScript 0.7.31 and
  MicroPython 1.29.0-6, hosted here instead of a CDN. Don't edit; replace
  as a set when upgrading. `package.json` pins the versions they came from.
- `vendor/THIRD-PARTY-NOTICES.txt` — copyright notices and licenses for
  everything in `vendor/`. Recheck it whenever either folder is replaced,
  and keep the byte-order mark at the start of the file (it makes browsers
  read it as UTF-8).
- `pyscript-test/` — minimal MicroPython page used to test hosting
- `.htaccess` — declares the `.mjs` and `.wasm` types (required on
  SiteGround) and sends `Cache-Control: no-cache` for `.html` and `.py`.
- `favicon.ico`, `apple-touch-icon.png` — site icons

## Run locally

Browsers won't load the Python runtime from a `file://` address, so serve
the folder over HTTP from the repository root (pages use root-absolute
paths such as `/css/tinker.css`):

    python3 -m http.server 8000

Then open http://localhost:8000/

## Test

    python3 nim/nim_test.py

This covers `board.py`, `rules.py` and `gamedata.py` under regular Python.
The browser runs MicroPython, which lacks parts of the standard library, so
also run the tests under the vendored MicroPython after changing those
modules or upgrading `vendor/`, and play the game in a browser.

## Versions and caching

SiteGround tells browsers to keep `.css` and `.js` files for a year. To make
returning visitors fetch a changed file, the HTML requests the CSS and
Python files with a version string, for example `tinker.css?v=1`.

- One version number for the whole site, written in every place it appears.
  List them with `grep -rn "?v=" --include=*.html .`
- `?v=MAJOR.MINOR`: a major number for a big change (a new tool), a minor
  number for a smaller one (dark mode).
- Change the number only when an old cached copy would break or visibly
  misbehave. A renamed class or id, or changed HTML structure that a CSS
  rule depends on, counts: the HTML is always fetched fresh, but the CSS
  may be a year old.
- `vendor/` files carry no version string. When upgrading, use a new
  folder name (for example `vendor/micropython-1.30/`) and update the
  references.
- Link to pages by their folder URL (`/`, `/nim/`), never by `index.html`:
  SiteGround caches a page requested by name for 180 days and ignores the
  `no-cache` rule.

## Deploy

1. Work on a branch. Merge into `main` only after testing; `main` is what
   is on the live site.
2. Upload the changed files to `/tinker.quisitivity.com/public_html` on
   SiteGround (File Manager for now). Keep `.htaccess` on the server; the
   Python tools stop working without it.
3. Never upload: `notes/`, `node_modules/`, `.git/`, `.gitignore`,
   `.idea/`, `PyCharmHome/`, `package.json`, `package-lock.json`,
   `README.md`, `nim/nim_test.py`, `__pycache__/`, `.DS_Store`, or any
   local test scripts.
4. Flush the cache: Site Tools > Speed > Caching > Flush Cache.
5. Load the changed pages in a private window and check the headers with
   `curl -sI` if `.htaccess` changed.
