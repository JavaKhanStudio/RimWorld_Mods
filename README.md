# RimWorld Mods

A space where we develop mods for RimWorld, for myself first and for players next. The main
project is **RimLib**, the library every one of our mods builds on. Around it come the mods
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

## Layout (planned)

```
Source/RimLib/        the shared library (C#)
Mods/RimLib/          the mod folder the game loads: About/, 1.7/Assemblies/, Defs/
tools/                build and deploy scripts
docs/waylith.md       what changed for modders in Waylith
```

## Run it

Nothing runs yet. The first tickets build RimLib, deploy it into the game's `Mods/` folder
and prove it loads.

Game install on this machine: `E:\steam\steamapps\common\RimWorld`
(`/mnt/e/steam/steamapps/common/RimWorld` under WSL).
