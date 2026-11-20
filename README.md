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
- `docs/` — write-ups for outside readers on how the site was planned and built.
  Not uploaded.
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
- `tools/` — `deploy.py`, which puts the site on the server, and
  `deploy-filter.txt`, which lists the committed files that stay local.
  Not uploaded.
- `favicon.ico`, `apple-touch-icon.png` — site icons

## Who wrote the code

This site is also Gerald Aungst's project for learning Python and web
programming, so each file starts with a short note on how it came
about, beginning "About this file". Claude is an AI model made by
Anthropic. The notes use these labels:

- **Written by Gerald:** Gerald wrote it; Claude may have reviewed it
  and pointed out problems, which Gerald fixed.
- **Written by Gerald, coached by Claude:** Claude explained what to
  write, step by step, and Gerald wrote the code.
- **Started by Claude, reworked by Gerald:** Claude wrote the first
  version and Gerald has since rewritten much of it.
- **Drafted by Claude in discussion with Gerald:** they worked out the
  details together and Claude wrote the code.
- **Written entirely by Claude:** Gerald handed the whole task to
  Claude, then checked and tested the result.

Where a file mixes these, its note gives the best overall description.
In the usual open-source terms, "written entirely by Claude" is
AI-generated and the other labels are AI-assisted. Dark mode, this
README and the deploy tools were made with Claude Opus 5.5, the rest
with Claude Sonnet 5.5.

Files with no note: `vendor/` (other people's software, with its
licenses in `vendor/THIRD-PARTY-NOTICES.txt`, which Claude compiled),
`fonts/` (third-party fonts with their licenses), the icon files (the
Quisitivity logo by a hired designer, converted by ChatGPT), and
`package.json` and `package-lock.json` (made by npm; JSON can't hold
comments).

This README was written entirely by Claude and reviewed by Gerald.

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

1. Work on a branch, started before the first edit. Merge into `main`
   only after testing; `main` is what is on the live site.
2. On `main`, from the repository's top folder, run a dry run. It lists
   what would change on the server and changes nothing:

       python3 tools/deploy.py

3. Deploy. The script lists the changes again, asks before sending
   anything, then prints the remaining steps (flush SiteGround's cache,
   check in a private window, push `main`):

       python3 tools/deploy.py --live

The script sends only committed files (an export of the last commit
made with `git archive`), so `.git/`, `notes/` and untracked files never
reach the server. The committed files listed in
`tools/deploy-filter.txt` stay local too. It compares files by
checksum, sends pages and `.htaccess` in a second pass so a stylesheet
with a new `?v=` is on the server before any page asks for it, and
never deletes anything on the server.

It needs Homebrew's rsync (`brew install rsync`; the one that comes
with macOS has a checksum bug) and an SSH host alias `tinker-sg` in
`~/.ssh/config`. The server's address and login live only there, never
in this repository.
