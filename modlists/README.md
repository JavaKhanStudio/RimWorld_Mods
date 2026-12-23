# The mod catalogue

What RimWorld mods are out there, which are popular, which fit a theme, which Simon has
and has played: swept from Steam once a week, read as one page (r78). Simon asked for a
« veille techno » of mods, so "give me a run in a roman setting" starts from what is
already known: open the page on *Rome and the classical world*, select, copy.

It has its own board, **Mod catalogue** (`rimworld-modlists`, a sub board of rimworld), rooted in
this folder: its tickets, the weekly sweep and the page on Labs are there. Every command and path
below is from this folder, `modlists/`; `../` is the RimWorld_Mods repo.

```bash
./sweep.py             # this week's sweep, then the page (~170 Steam calls, ~10 min; free on a rerun this week)
./sweep.py --offline   # rebuild from this week's cache only
```

Open `site/index.html` in a browser (from Windows:
`C:\Users\Simon\Documents\GitHub\RimWorld_Mods\modlists\site\index.html`). Its data is
`site/catalogue.js` and `site/collections.js` beside it, loaded by `<script>` tags: no server needed.

| File | What it is |
|---|---|
| `themes.toml` | the themes: the words that tag a mod (strong, and weak ones that need a second word), the Steam search words, the curated core mods, a scenario idea. **Adding a theme is adding a table here.** `kind = "use"` makes it a list of what a mod *does* (interface light or heavy, quality of life, storage), with an `about` line instead of a scenario |
| `sweep.py` | Steam's 300 most subscribed, 90 trending, one search page per theme word → GetPublishedFileDetails → `site/catalogue.js` |
| `combos.py` | which mods go together: Steam collections per theme, and what Simon's saves load together; called by `sweep.py` |
| `page.py` | writes `site/catalogue.js`, one mod a line, and `site/collections.js`; `page.load()` and `page.load_combos()` read them back for a session |
| `site/catalogue.js` | the sweep's answer, committed, the only copy: the page and any session read it. It must stay under the push check's 1 MB (854 KB with 29 lists): a field at its default is left out, excerpts are 110 characters, a theme guessed from the title is only its word, a translation pack is kept only when installed |
| `site/collections.js` | the combinations, committed (636 KB with 29 lists, same 1 MB limit): 8 collections a theme at most, each with its mod ids; a mod the catalogue does not hold is a title and a 1.7 flag |
| `site/index.html` | the page, static: one section per theme, filters, click a card to select it, copy the selection as workshop ids, a list, packageIds or a link |
| `tests/test_themes.py`, `tests/test_combos.py` | the tagging rules on real titles, the combination rules; offline |

## What the page says, and how far to trust it

- **1.7** means the mod declares it: its `About.xml` when it is installed, else its Steam
  tag. It is not a test. A list works only once the game has loaded it
  (`../tools/run-game.sh`).
- A theme is **guessed** when a word caught it (the card says which word, in the title or
  the description), **picked by hand** when `themes.toml`'s `core` names it.
- **Interface, light or heavy** is how much of the screen changes: light adds to a vanilla
  screen, heavy replaces one or brings a big new one. It never says what a mod costs to run:
  nothing in the catalogue measures that.
- A list by use has broad words: its guesses need 20 000 subscribers (`min_subs`), and its mods
  picked by hand come first.
- **in N saves**: how many of Simon's 345 saves (r48's index) load the mod. Only mod ids
  are read from a save.
- **Collections**: a theme is read from the collection's title only, and one under 5
  favourites is left out. Popularity is **favourites**: Steam's API answers 0 subscribers
  for every collection (checked on 60, 2026-12-23). "63 of 181 on 1.7" counts what the
  mods declare; nobody has loaded the list on 1.7.
- **Played together**: the theme's mods his saves load together, the three most frequent
  sets. A mod only its description put in the theme does not count.
- Descriptions are strangers' text: cut to an excerpt and shown as text, never as HTML.

## Steam, politely

No key is needed. Browse pages are HTML (30 ids a page: only the ids are kept); the facts
come from one POST of up to 100 ids; a collection's mods come from
`GetCollectionDetails/v1`, also a POST with no key. Each answer is cached under
`~/.cache/rimworld-modlists/<ISO week>/`, so a sweep calls Steam once a week at most;
weeks older than 21 days are removed. Two seconds between calls; a call refused four times
stops the sweep and leaves the last `site/catalogue.js` as it was.

Steam's text search matches **inside** words: "roman" returns Romance mods, "rome"
returns chrome. The search only brings candidates; `themes.toml`'s whole-word patterns
decide.

## The weekly sweep

One run of `./sweep.py`, then read what changed (the themes' counts it prints, and
`git diff site/`, one mod a line in `site/catalogue.js`): a theme that came back empty
needs better words, a mod caught wrongly goes in its theme's `skip`, a new popular mod
that defines a theme goes in its `core`. Run `tests/test_themes.py` after a
`themes.toml` change. Commit `site/catalogue.js`, `site/collections.js` and any
`themes.toml` change, by name.
