# RimWorld Mods

A space where we develop mods for RimWorld, for myself first and for players next. The main
project is **RimLib** (in beta), the library every one of our mods builds on. Around it come the mods
themselves, each its own sub project: an AI asset generator, a super chicken mod (new animal
types), an updated version of an existing mod (the Twitch integration), and more.

**Target: the new RimWorld version, Waylith (1.7).** Waylith runs the game on its own .NET 10
runtime with a Vulkan engine; Unity is replaced by stubs. Every mod here is made for it first.

## What we believe

- We do not control the main game loop: we always hook on the reference game (Harmony
  patches and XML Defs/Patches), never replace it.
- Every mod is there to be shared, and we use existing mods the same way.
- We always attribute, we always share. A mod built on someone else's work names them and
  keeps their licence.

## Layout

```
Source/RimLib/        the shared library (C#)
Mods/RimLib/          the mod folder the game loads: About/, 1.7/Assemblies/, Defs/
tools/                build.sh, deploy.sh, run-game.sh, asminfo.py; gamedata/ = the test mod list
tools/testkit/        what every mod's game tests share: the runner (kit.sh) and the checks (TestKit.cs); TEST_REPEAT=40 plays a check red by chance 40 times in one game (r167)
tools/picture.sh      photograph the game, hidden: a ticket writes only its scene (tools/testkit/Pictures.cs, r166)
tests/                tfm-probe/ (which TargetFramework builds), patcher-failure/ (a test mod for Patcher), testkit/ (the example to copy), picture/ (the picture tool), hall/ (the hall of names)
docs/waylith.md       what changed for modders in Waylith
docs/pages.md         a mod's website and Steam page, both made from one file (tools/present/)
docs/hall/            the hall of names: how a mod names the people it stands on, and whose logos we may show (r284)
docs/site.md          the website joining those pages, and how it is hosted (tools/site/)
```

## Sub projects

Each mod is its own repository beside this one (`GitHub/<Repo>/`, as X4's mods sit beside
X4_Mods) with its own board; this repository holds RimLib only. This board is the forest. The mods
players install are its fruits, each a main board of its own: Super chicken, Mining world, and the
Twitch mod, which has Chickenification and The Doc as its sub boards. The asset generator, a tool the mods
use, is this board's own sub board; so is the mod catalogue, which lives in this repository (`modlists/`).
The gear tab, a mod players install, is for now a sub board too.

1. **Super chicken** (new animal types): the first, once RimLib loads.
2. **Twitch integration**: a fork of SirRandoo's
   [ToolkitUtils](https://github.com/SirRandoo/ToolkitUtils) (AGPL-3.0, needs hodlhodl's Twitch
   Toolkit) updated for Waylith. The fork keeps AGPL-3.0 and SirRandoo's name and copyright.
3. **AI asset generator**.
4. **Mining world**: a drill takes the colony down into the earth, one layer at a time, for gems.
5. **Gear tab** (working name, `RimWorld_GearTab`): a person's gear drawn as a blueprint sheet, its slots
   written in XML so other mods add theirs. The first mod of a quality-of-life suite; nothing built yet.

## A mod that depends on RimLib

In the mod's `About/About.xml`, list RimLib and Harmony as dependencies (the mod list flags
the mod while either is missing) and load the mod after both:

```xml
<modDependencies>
  <li>
    <packageId>brrainz.harmony</packageId>
    <displayName>Harmony</displayName>
    <steamWorkshopUrl>steam://url/CommunityFilePage/2009463077</steamWorkshopUrl>
  </li>
  <li>
    <packageId>javakhanstudio.rimlib</packageId>
    <displayName>RimLib</displayName>
    <downloadUrl>https://github.com/JavaKhanStudio/RimWorld_Mods</downloadUrl>
  </li>
</modDependencies>
<loadAfter>
  <li>brrainz.harmony</li>
  <li>javakhanstudio.rimlib</li>
</loadAfter>
```

Its csproj references `RimLib.dll` (`Mods/RimLib/1.7/Assemblies/`) with `Private="false"`, like
the game's assemblies: never copied into the mod. Its patches are applied by one call in its
`Mod` constructor:

```csharp
public MyMod(ModContentPack content) : base(content)
{
    RimLib.Patcher.PatchAll(this);   // every [HarmonyPatch] class in this assembly
}
```

`PatchAll` uses the mod's packageId as the Harmony id, logs each patched method once
(`[RimLib] <packageId>: patched Verse.Game.FinalizeInit with ...`), and logs a patch class
that fails as an error naming the mod, then applies the rest. Hook, never replace: a prefix
that returns `false` needs a comment saying why.

## The hall of names

A button in the main menu opens a temple with a niche for everyone whose work our mods stand on. A mod adds its own
people from its XML, `Defs/HallNames.xml`: [docs/hall/README.md](docs/hall/README.md).

## Licence

Code: [GNU AGPL-3.0](LICENSE), RimLib and our own mods alike. Assets (textures, sounds):
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Anything borrowed keeps its
own licence and names its author. Harmony's logo, in the hall of names: MIT, Copyright (c) 2017 Andreas
Pardeike (`docs/hall/README.md`).

## Run it

```bash
tools/build.sh && tools/deploy.sh && tools/run-game.sh
grep '\[RimLib\]' _scratch/gamedata/Player.log
# [RimLib] 0.1.0.0 loaded on 1.7.4976 rev1043
# [RimLib] javakhanstudio.rimlib: patched Verse.Game.FinalizeInit with RimLib.Patches.Game_FinalizeInit
# [RimLib] game ready: Verse.Game.FinalizeInit ran, 1 map(s)
```

The game can be started unattended: `tools/run-game.sh` runs it headless (no window, no
sound) into a quick-test map with its own save data folder, waits for it to quit and keeps
its `Player.log`. That is the only way an agent starts the game. Runs and deploys from
several sessions in this checkout queue on one lock (`tools/game-lock.sh`); a test holds it
from deploy to run with `tools/with-game-lock.sh`.

Game install on this machine: `E:\steam\steamapps\common\RimWorld`
(`/mnt/e/steam/steamapps/common/RimWorld` under WSL).
