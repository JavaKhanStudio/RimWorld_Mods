# RimWorld Mods: agent guide

RimLib (a shared C# library) and the RimWorld mods built on it, for **Waylith (RimWorld
1.7)**. Read `README.md` first.

## Stack

- C#, built by the **Windows** .NET SDK (`dotnet.exe` from WSL; there is no dotnet inside
  WSL). The target framework is `net10.0` (decision d2, `docs/waylith.md`), built by SDK 10.0.401.
- Harmony for every hook into the game (workshop item 2009463077; its `1.7/` build is
  Harmony 3, net10.0: see `docs/waylith.md`).
- XML `Defs/` and `Patches/` for content.

## Paths

- Game: `/mnt/e/steam/steamapps/common/RimWorld` (Windows `E:\steam\steamapps\common\RimWorld`).
  Game code: `Assembly-CSharp.dll`; engine: `Waylith.dll`, `UnityStubs.dll`;
  modding notes: `ModUpdating.txt`.
- Workshop mods: `/mnt/e/steam/steamapps/workshop/content/294100/<id>/`.

## Build, deploy, test

```bash
tools/build.sh      # dotnet.exe build every Source/<Mod>/<Mod>.csproj -> Mods/<Mod>/1.7/Assemblies/<Mod>.dll
tools/deploy.sh     # copy our Mods/<Mod>/ into the game's Mods/ (only ours; never cleans Mods/)
tools/build.sh --repo ../RimWorld_SuperChicken    # the same for a mod that is its own repo (its root
tools/deploy.sh --repo ../RimWorld_SuperChicken   # is the mod folder); built against our RimLib.dll
tools/run-game.sh   # start the game headless, quick test, sound off; keeps its Player.log
```

The game is a Windows program: an agent cannot see it, but a test mod can take its picture with
`RUN_GAME_HIDDEN=<ticket>` (no window; `docs/waylith.md` §3). An agent starts it with
`tools/run-game.sh` and nothing else (headless, quick test, sound off, its own save data
folder; Simon's decision d1). Proof that a mod loaded is a line in the `Player.log` that
script keeps (`docs/waylith.md` §3).

## Rules

- Hook the reference game, never replace its loop: a Harmony prefix that skips the original
  needs a reason in the code.
- Attribute every borrowed line, asset and mod; keep the original licence.
- Our code is AGPL-3.0 (`LICENSE`), our assets CC BY-SA 4.0. Each mod is its own repo beside
  this one, with its own board.

## Traps
