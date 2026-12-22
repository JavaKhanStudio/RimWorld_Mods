# A mod's page: one source, a website and a Steam page

Each mod has one `page.toml`. `tools/present/present.py` makes both pages from it (r46):

```bash
tools/present/present.py ../RimWorld_SuperChicken/page               # writes page/out/
tools/present/present.py ../RimWorld_SuperChicken/page --look poster --out /tmp/try   # try a look
tools/present/shoot.mjs   # node: photograph a page to look at it (usage in its header)
```

| Written | What to do with it |
|---|---|
| `out/site/` | the website page: upload the folder, or serve it as is |
| `out/steam/workshop.txt` | paste as the Workshop description |
| `out/steam/img/` | the pictures that text shows: they must be at a public address first |
| `out/steam/preview.html` | that text in a copy of Steam's column: look at it before pasting |
| `out/Preview.png` | copy to the mod's `About/Preview.png` |

## What swaps

- **The mod**: `page.toml` and its `art/`. Name, dependencies, game version and author come from
  `About/About.xml`: change them there.
- **The look**: `look = "poster"` in `page.toml`, or `--look`. A look is one file,
  `tools/present/looks/<name>/look.css`; copy one to start another. Sizes shared by all looks are in
  `tools/present/base.css`. `accent` in `page.toml` is the mod's own colour in any look.

## Writing page.toml

`tagline`, `pitch` and `accent` are required; `hero`, `source`, `workshop` (the item id), `credits`,
`mod` (path to the mod folder, default `..`) and `images_at` are not. Then `[[section]]` with a
`title` and any of `text`, `[[section.card]]`, `list`, `qa`. A card has a `title` and any of `tag`,
`image`, `text`, `facts`, `link`. Text takes `**bold**`, `*italic*` and `[words](url)`.
"What it needs" and "Credits" are added at the end of every page.

Examples: `../RimWorld_SuperChicken/page/page.toml` (with art), `docs/pages/rimlib/page.toml` (without).

- Write only what is built. A plan belongs in a pitch, not on a page players install from.
- On Steam a card is a picture: search and translation cannot read it. Anything a player must find
  (compatibility, load order) goes in `text`, `list` or `qa`.

## How the groups do it (60 Workshop pages read on 22 Dec 2026)

The 30 most subscribed RimWorld items and 30 trending ones, read through Steam's
`GetPublishedFileDetails`:

- **Vanilla Expanded** (14 of the top 30) builds every page the same way: a picture as each section's
  heading, plain text under it, then 640 px pictures that each present one item. Newer pages keep the
  pictures in the mod's own GitHub `About/` folder (`Banner_Details.png`, `Infographic1.png`); older
  ones are on imgur. One skeleton, one new hero and colour per mod.
- **Alpha Biomes** (Sarg Bjornson) gives each biome one 631 x 237 card: picture, name, difficulty,
  details, where to find it.
- **Single authors** (Harmony, RimHUD, Pick Up And Haul) mostly write plain text under `[h1]`
  headings: what it does, compatibility, FAQ, credits.

We took the section banners and the one-card-per-item, and generate them instead of drawing each.

## Steam's limits, checked by the tool or built into it

- Description: 8000 bytes, BBCode only, no CSS. Preview picture: under 1 MB (Steamworks docs).
- The description column is 655 px and pictures are capped at 630 px (measured on a live page). Ours
  are 1260 px wide, so they stay sharp.
- Steam does not host description pictures. The default address is the mod's repo on GitHub, branch
  main: a private repo shows holes. `--check-links` fetches every picture and fails if one is missing.

Fonts: Barlow, Oxanium and Anton, under the SIL Open Font License (`tools/present/fonts/OFL-*.txt`).
