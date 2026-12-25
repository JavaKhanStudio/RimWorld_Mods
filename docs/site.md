# The website: the mods' pages joined, at simonbedardprog.com/rimworld/

```bash
tools/site/build.py                                      # writes _site/rimworld/ (git-ignored)
npx -y wrangler@4 dev --config tools/site/wrangler.jsonc --port 8816     # serve it as Cloudflare does
tools/site/probe.sh http://127.0.0.1:8816                # every file and the two rules answer right
```

**It is online** since 25 December 2026: Simon said yes to the address and to the four mods, and picked the
home page, a wall of posters (r94). A new mod on it is his to say.

- **Which mods, in which order, the home page's words**: `docs/site/site.toml`. `show = false` hides a mod.
- **A mod's page**: its own `page.toml` (`docs/pages.md`), read from the mod's repo beside this one.
  The site adds the way home, the search and share lines, and "Not on the Steam Workshop yet" until
  `workshop` is set.
- **For search engines**: `sitemap.xml`, and on each page a schema.org block that says only what
  About.xml, page.toml and LICENSE hold (no price, no rating, no install link before the Workshop).
  The build refuses a page the sitemap misses. robots.txt is the main site's, not ours.
- **Private repos**: a link to a repo of ours that is not in `public_repos` becomes a link to that
  mod's page, or plain words. Add the repo there the day it is made public.

## Hosting

The domain is on Cloudflare. Its main site is one Worker, and a project under a path is a Worker of
its own (as `/ficelle/mongodb/`): ours is `rimworld-mods`, on the route `/rimworld*`, with no
script, because the built folder already carries the path. The main site is not touched.
It answers 200 to every path, `/rimworld/` included, so check what comes back, not the status.

## Deploy

Simon's sign-in to Cloudflare is on the Windows side, not in WSL: wrangler deploys through `cmd.exe`,
from this folder. `whoami` there names his account; if it does not, the sign-in is his to redo.

```bash
tools/site/build.py
/mnt/c/Windows/System32/cmd.exe /c "npx -y wrangler@4 deploy --config tools/site/wrangler.jsonc"
tools/site/probe.sh https://simonbedardprog.com
tools/site/indexnow.py          # after a deploy that adds a page or changes its words
```

`indexnow.py` gives the live sitemap to Bing, DuckDuckGo, Ecosia, Qwant and Yandex; Google does not
take it. `--dry-run` checks the live site and sends nothing.

Commit and push first, here and in the mods' repos: the site is built from the checkouts as they are,
another session's half-done edits included. If `git status` shows any, build and deploy from a worktree
of `origin/main` beside this folder (`git worktree add --detach ../RimWorld_Mods-r<N> origin/main`).
Deploy again after a change to a mod's page.toml or art, to a look, or to `site.toml`.
Pushing `main` publishes nothing.
