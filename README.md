# Open Authors

Open author details for audiobook and book apps: names in many scripts, a short text and a freely licensed photo. All authors are welcome, Indian and international.

**Browse:** https://shubham-yadav-git.github.io/open-authors/ (`index.html`; to run it locally: `python3 -m http.server`)

- `authors/*.json`: one file per author. Edit these.
- `dist/authors.json`: all authors in one file, by id.
- `dist/index.json`: `names` maps a simplified spelling to author ids. `ambiguous` lists names shared by several known people.
- `photos/`: cropped photos only. All other photos are links. Say `(cropped)` in the credit.
- `shared-names.json`: names that belong to more than one known person.

## Use it in an app
1. Download both files and keep a copy:
   - https://shubham-yadav-git.github.io/open-authors/dist/authors.json
   - https://shubham-yadav-git.github.io/open-authors/dist/index.json
2. Simplify the name you have (`norm()` in `tools/build.py`) and look it up in `names`. Accept exact matches only, never "close enough".
3. If the name is in `ambiguous`, check a book title too, or ask the person.
4. Show the photo's `credit`, `license` and `source` next to it.

Audiobookshelf cannot read this directly: its custom providers cover books only. `tools/abs_preview.py` shows what would change and writes nothing. `tools/abs_apply.py` applies that plan and saves the old values first.

## Add or correct an author
- On Wikidata: `python3 tools/fetch.py Q174152`
- Not on Wikidata: copy a file in `authors/`, change it and leave `wikidata` as `null`.
- Changed by hand: add `"edited": true` so a refresh does not overwrite it.
- Write the text yourself. Do not copy from Amazon, Audible, Goodreads or Wikipedia.
- Use only photos with a free licence, with credit and source.
- Run `python3 tools/build.py`. It must print `ok`.

## Licences
Author data and texts: CC0 1.0. Code: MIT. Each photo has its own licence, stated in the author's file. Facts come from Wikidata (CC0).
