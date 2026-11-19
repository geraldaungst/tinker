# Tinker

Source for https://tinker.quisitivity.com/ — interactive tools for teachers,
families, and students. Static files only; everything runs in the browser.
See the Tinker Project Brief for decisions and constraints.

## Layout

- `index.html` — placeholder home page
- `css/tinker.css` — the one shared stylesheet (colors, fonts, buttons)
- `fonts/` — self-hosted Fraunces and Instrument Sans, with their licenses
- `vendor/pyscript/`, `vendor/micropython/` — PyScript and MicroPython,
  hosted here instead of a CDN. Don't edit; replace as a set when upgrading.
- `vendor/THIRD-PARTY-NOTICES.txt` — copyright notices and licenses for
  everything in `vendor/`. Recheck it whenever either folder is replaced.
- `pyscript-test/` — minimal MicroPython page used to test hosting
- `.htaccess` — declares the `.mjs` and `.wasm` types. Required on SiteGround.

## Run locally

Browsers won't load the Python runtime from a `file://` address, so serve
the folder over HTTP:

    python3 -m http.server 8000

Then open http://localhost:8000/

## Deploy

Upload to `/tinker.quisitivity.com/public_html` on SiteGround (File Manager
for now), then flush the cache: Site Tools > Speed > Caching > Flush Cache.
Keep `.htaccess` in the upload; the Python tools stop working without it.
