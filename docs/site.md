# The website: the mods' pages joined, at simonbedardprog.com/rimworld/

```bash
tools/site/build.py                                      # writes _site/rimworld/ (git-ignored)
npx -y wrangler@4 dev --config tools/site/wrangler.jsonc --port 8816     # serve it as Cloudflare does
tools/site/probe.sh http://127.0.0.1:8816                # every file and the two rules answer right
```

**It is not online yet.** The first publication, its address and which mods show are Simon's to say (r94).

- **Which mods, in which order, the home page's words**: `docs/site/site.toml`. `show = false` hides a mod.
- **A mod's page**: its own `page.toml` (`docs/pages.md`), read from the mod's repo beside this one.
  The site adds the way home, the search and share lines, and "Not on the Steam Workshop yet" until
  `workshop` is set.
- **Private repos**: a link to a repo of ours that is not in `public_repos` becomes a link to that
  mod's page, or plain words. Add the repo there the day it is made public.

## Hosting

The domain is on Cloudflare. Its main site is one Worker, and a project under a path is a Worker of
its own (as `/ficelle/mongodb/`): ours is `rimworld-mods`, on the route `/rimworld*`, with no
script, because the built folder already carries the path. The main site is not touched.
It answers 200 to every path, `/rimworld/` included, so check what comes back, not the status.

Going live, once Simon has said so and `npx -y wrangler@4 whoami` names his account (`wrangler login` is his):

```bash
tools/site/build.py && npx -y wrangler@4 deploy --config tools/site/wrangler.jsonc
tools/site/probe.sh https://simonbedardprog.com
```

Pushing `main` publishes nothing.
