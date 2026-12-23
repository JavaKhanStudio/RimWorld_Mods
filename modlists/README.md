# The mod catalogue

What RimWorld mods are out there, which are popular, which fit a theme, which Simon has
and has played: swept from Steam once a week, read as one page (r78). Simon asked for a
« veille techno » of mods, so "give me a run in a roman setting" starts from what is
already known: open the page on *Rome and the classical world*, select, copy.

```bash
modlists/sweep.py             # this week's sweep, then the page (~80 Steam calls, ~4 min; free on a rerun this week)
modlists/sweep.py --offline   # rebuild from this week's cache only
```

Open `modlists/site/index.html` in a browser (from Windows:
`C:\Users\Simon\Documents\GitHub\RimWorld_Mods\modlists\site\index.html`). Its data is
`site/catalogue.js` beside it, loaded by a `<script>` tag: no server needed.

| File | What it is |
|---|---|
| `themes.toml` | the themes: the words that tag a mod (strong, and weak ones that need a second word), the Steam search words, the curated core mods, a scenario idea. **Adding a theme is adding a table here.** |
| `sweep.py` | Steam's 300 most subscribed, 90 trending, one search page per theme word → GetPublishedFileDetails → `site/catalogue.js` |
| `page.py` | writes `site/catalogue.js`, one mod a line; `page.load()` reads it back for a session |
| `site/catalogue.js` | the sweep's answer, committed, the only copy: the page and any session read it. It must stay under the push check's 1 MB (827 KB on the first sweep): a field at its default is left out, excerpts are 150 characters, a translation pack is kept only when installed |
| `site/index.html` | the page, static: one section per theme, filters, click a card to select it, copy the selection as workshop ids, a list, packageIds or a link |
| `tests/test_themes.py` | the tagging rules on real titles, offline |

## What the page says, and how far to trust it

- **1.7** means the mod declares it: its `About.xml` when it is installed, else its Steam
  tag. It is not a test. A list works only once the game has loaded it
  (`tools/run-game.sh`).
- A theme is **guessed** when a word caught it (the card says which word, in the title or
  the description), **curated** when `themes.toml`'s `core` names it.
- **in N saves**: how many of Simon's 345 saves (r48's index) load the mod. Only mod ids
  are read from a save.
- Descriptions are strangers' text: cut to an excerpt and shown as text, never as HTML.

## Steam, politely

No key is needed. Browse pages are HTML (30 ids a page: only the ids are kept); the facts
come from one POST of up to 100 ids. Each answer is cached under
`~/.cache/rimworld-modlists/<ISO week>/`, so a sweep calls Steam once a week at most;
weeks older than 21 days are removed. Two seconds between calls; a call refused four times
stops the sweep and leaves the last `site/catalogue.js` as it was.

Steam's text search matches **inside** words: "roman" returns Romance mods, "rome"
returns chrome. The search only brings candidates; `themes.toml`'s whole-word patterns
decide.

## The weekly sweep

One run of `modlists/sweep.py`, then read what changed (the themes' counts it prints, and
`git diff modlists/site/catalogue.js`, one mod a line): a theme that came back empty
needs better words, a mod caught wrongly goes in its theme's `skip`, a new popular mod
that defines a theme goes in its `core`. Run `modlists/tests/test_themes.py` after a
`themes.toml` change. Commit `site/catalogue.js` and any `themes.toml` change.
