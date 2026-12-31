# A mod's page: one source, a website and a Steam page

Each mod has one `page.toml`. `tools/present/present.py` makes both pages from it (r46):

```bash
tools/present/present.py ../RimWorld_SuperChicken/page               # writes page/out/
tools/present/present.py ../RimWorld_SuperChicken/page --look NAME --out /tmp/try   # try another look
tools/present/shoot.mjs   # node: photograph a page to look at it (usage in its header)
```

| Written | What to do with it |
|---|---|
| `out/site/` | the website page: upload the folder, or serve it as is |
| `out/steam/workshop.txt` | paste as the Workshop description |
| `out/steam/img/` | the pictures that text shows: they must be at a public address first |
| `out/steam/preview.html` | that text in a copy of Steam's column: look at it before pasting |
| `out/Preview.png` | copy to the mod's `About/Preview.png` |

Commit `out/steam/` (Steam loads its pictures from there) and `About/Preview.png`. `out/site/` and
`out/Preview.png` are ignored by git: make them again.

## What swaps

- **The mod**: `page.toml` and its `art/`. Name, dependencies, game version and author come from
  `About/About.xml`: change them there.
- **The look**: poster, the one Simon chose (r46), unless `look =` in `page.toml` or `--look` says
  otherwise. A look is one file,
  `tools/present/looks/<name>/look.css`; copy one to start another. Sizes shared by all looks are in
  `tools/present/base.css`. `accent` in `page.toml` is the mod's own colour in any look.

## Writing page.toml

`tagline`, `pitch` and `accent` are required; `hero`, `source`, `workshop` (the item id), `credits`,
`mod` (path to the mod folder, default `..`), `images_at`, `over` and `accent2` are not. `accent2` is a second colour, for the line
under each heading (without it, `accent`). `over` is the start of a long
name, written small above the rest: `over = "Mining world:"` for *Mining world: Xeno*. `mark = "Beta"` draws that word on
a yellow ribbon across the corner of the title picture (Simon's pick, r98), and the title drops the "(Beta)" of
About.xml's name. Delete the line and the mark is gone. `short_names = true` names a card's
picture file after its scene (`art/scene-found.svg`: `2-found.png`), not after the section's and the card's titles, and a section's heading after its number alone (`2.png`): each address is shorter,
for a page near Steam's 8000 bytes, and new words on a card do not move its picture. It renames the pictures, so on a page
already on Steam, paste `workshop.txt` again. Then `[[section]]` with a
`title` and any of `text`, `[[section.card]]`, `list`, `qa`. A card has a `title` and a `scene`
(both required), and any of `tag`, `text`, `facts`, `link`. Text takes `**bold**`, `*italic*` and
`[words](url)`.
"What it needs" and "Credits" are added at the end of every page. On Steam, a mod that
`docs/site/site.toml` shows then gets a link to its page on the website (r294): change its `slug` or `show` there and
its `workshop.txt` is to be made and pasted again. With no room left for it in Steam's 8000 bytes, the link is left out and the tool says so.
The disclaimer Ludeon's licence asks for (`DISCLAIMER` in present.py, word for word from https://rimworldgame.com/eula/)
is at the foot of every website page, and last in each Steam text that has room for it. The licence accepts the
website, so where Steam's 8000 bytes are full it goes first, before the link, and the tool says so (r298).

Examples: `../RimWorld_SuperChicken/page/page.toml` (its scenes place the mod's own pictures),
`docs/pages/rimlib/page.toml` (a mod with no pictures: its hero and scenes are all drawn).

- Write only what is built. A plan belongs in a pitch, not on a page players install from.
- On Steam the scene and its title are a picture; the card's other words are text under it, which
  search and translation can read.

## The picture says it, the words come second

Simon, on r46: more images, clearly showing the meaning of the words; the words stay, for the
passionate; a tourist can guess.

- A card is one **scene** that tells its feature without its words: the mud and who is stuck in it,
  not a portrait of the bird. Its title is two to five words. The rest is small, under the picture.
- A scene is an SVG in `art/`, viewBox `0 0 630 300`, flat colours, black outlines 5 wide. It can
  place the mod's own pictures: `<image href="art/walking.png" .../>`. Keep the top left 330 x 50
  free: the title goes there. `hero` is drawn the same way, without a background.
- Test it: `tools/present/guess.py <page> [scene ...]` hides the words and asks a small model that
  knows nothing what each scene says. Redraw the ones it gets wrong before the page is shown.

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

Fonts: Barlow and Anton, under the SIL Open Font License (`tools/present/fonts/OFL-*.txt`).
