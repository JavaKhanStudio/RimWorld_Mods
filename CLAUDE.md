# RimWorld Mods: agent guide

RimLib (a shared C# library) and the RimWorld mods built on it, for **Waylith (RimWorld
1.7)**. Read `README.md` first.

## Stack

- C#, built by the **Windows** .NET SDK (`dotnet.exe` from WSL; there is no dotnet inside
  WSL). The target framework is `net10.0` (`docs/waylith.md`), which SDK 8.0.400 cannot build.
- Harmony for every hook into the game (workshop item 2009463077; its `1.7/` build is
  Harmony 3, net10.0: see `docs/waylith.md`).
- XML `Defs/` and `Patches/` for content.

## Paths

- Game: `/mnt/e/steam/steamapps/common/RimWorld` (Windows `E:\steam\steamapps\common\RimWorld`).
  Game code: `Assembly-CSharp.dll`; engine: `Waylith.dll`, `UnityStubs.dll`;
  modding notes: `ModUpdating.txt`.
- Workshop mods: `/mnt/e/steam/steamapps/workshop/content/294100/<id>/`.

## Build, deploy, test (planned)

```bash
tools/build.sh      # dotnet.exe build Source/RimLib, output into Mods/RimLib/1.7/Assemblies
tools/deploy.sh     # copy Mods/<mod> into the game's Mods/ folder
```

The game is a Windows program: an agent cannot see it. Proof that a mod loaded is a line in
the game's `Logs/Player.log` (path in `docs/waylith.md` §3), read after the game ran.

## Rules

- Hook the reference game, never replace its loop: a Harmony prefix that skips the original
  needs a reason in the code.
- Attribute every borrowed line, asset and mod; keep the original licence.

## Traps
