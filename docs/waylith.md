# Waylith (RimWorld 1.7) for modders

What a mod built here has to match, surveyed on 2026-10-13 against the install at
`/mnt/e/steam/steamapps/common/RimWorld` (`Version.txt`: `1.7.4976 rev1043`). Every claim
names the file or command that shows it; `$G` is the game folder, `$W` the workshop folder
`/mnt/e/steam/steamapps/workshop/content/294100`.

Tools used, both re-runnable:

- `tools/asminfo.py <dll>...`: reads an assembly's identity, `TargetFrameworkAttribute` and
  assembly references straight from its metadata (pure Python, no dotnet in WSL).
  `--tfm` prints one line per assembly.
- `tests/tfm-probe/run.sh [tfm...]`: builds a mod-shaped probe (a Verse type, a UnityEngine
  type, a Harmony call) with the Windows SDK, once per TargetFramework.

Decompiled sources were read with `ilspycmd` 9.1 (`dotnet.exe tool install ilspycmd --version
9.1.0.7988 --tool-path _scratch/tools`; 8.2 cannot read .NET 10 metadata). They live in the
gitignored `_scratch/src/`, not in the repo.

## The runtime

`$G/RimWorld.runtimeconfig.json`: `tfm` `net10.0`, framework `Microsoft.NETCore.App`
`10.0.10-waylithclr.dev`: a patched CoreCLR shipped beside the game (`coreclr.dll`,
`System.*.dll`, `mscorlib.dll`, `netstandard.dll` are all in `$G`). Its `configProperties`
are what let old mods load:

- `WaylithClr.AssemblyNameRedirects`: `UnityEngine*`, `Unity.*` and `Assembly-CSharp-firstpass`
  resolve to `UnityStubs`; `Unity.Newtonsoft.Json` to nothing.
- `LaxAssemblyBinding`, `LaxTypeRefResolution`, `LaxMemberSignatures`, `LaxCallvirt`,
  `LaxPrivateFieldNames`, `LaxInheritedFieldRefs`, `SkipAccessChecks`, `MonoStringHashCode`,
  `MonoFloatFormatPrecision`: references that do not match exactly are bound anyway, and Mono
  behaviours mods relied on are kept.
- `JitPatchableAssemblies`: `Assembly-CSharp`, so Harmony can patch the game's methods;
  `JitNoInlinePatchableIntoDynamicMethods`: game methods are not inlined into patches.

Everything Ludeon ships is .NET 10: `tools/asminfo.py $G/{Assembly-CSharp,UnityStubs,Waylith,Waylith.UnityCompat}.dll`
prints `.NETCoreApp,Version=v10.0` for all four. `Assembly-CSharp` is
`1.7.9781.31297` and references `System.Runtime 10.0.0.0`, `UnityStubs`, `Waylith`,
`Brutal.*` (the engine's libraries).

## 1. TargetFramework of a mod assembly

`tools/asminfo.py --tfm $W/*/1.7/Assemblies/*.dll`: 7 installed workshop mods ship a `1.7/`
folder with assemblies; their 10 dlls split in two:

| Mod (workshop id) | Assembly | TargetFramework | References |
|---|---|---|---|
| Harmony (2009463077) | 0Harmony, HarmonyMod | `.NETCoreApp,Version=v10.0` | 0Harmony 3.0.0.0; Assembly-CSharp 1.7.9781, UnityStubs, Waylith |
| Search and Destroy (3232242247) | SearchAndDestroy | `.NETCoreApp,Version=v10.0` | 0Harmony 2.3.6.0, Assembly-CSharp 1.7.9765, UnityStubs |
| Fortified Features Framework (3498575851) | Fortified | `.NETCoreApp,Version=v10.0` | 0Harmony 3.0.0.0, Assembly-CSharp 1.7.9781, UnityStubs |
| same | 0MultiplayerAPI | `.NETFramework,Version=v4.7.2` | |
| Long Distance (2028511550) | LongDistance | `.NETFramework,Version=v4.7.2` | mscorlib 4.0, Assembly-CSharp 1.7.9781, UnityStubs |
| Biotech Expansion Core / Mythic (2884018485, 2883216840) | BiotechExpansion_* | `.NETFramework,Version=v4.7.2` | |
| Winter Taiga Biome 2 (3666855302) | ReelWinterTaiga2 | `.NETFramework,Version=v4.8` | |

The game does not check the target framework: `Verse.ModAssemblyHandler.ReloadAll`
(`_scratch/src/Assembly-CSharp/Verse/ModAssemblyHandler.cs`) calls `Assembly.LoadFrom` on each
dll under `Assemblies/` and keeps it if `GetTypes()` does not throw.

**Finding.** `net10.0` is what Waylith is built for: the game, its stubs and the 1.7 Harmony
all target it, and the mods rebuilt for Waylith (Search and Destroy, Fortified) did too.
`net472` assemblies are accepted and kept running by the `WaylithClr.Lax*` switches and the
`mscorlib`/`netstandard` facades; that four installed 1.7 mods still ship `net472` shows the
game takes them, but nothing here has proved they run cleanly (there is no Waylith
Player.log yet, see 3).

**Recommendation:** `<TargetFramework>net10.0</TargetFramework>`, compiled against the game's
own assemblies, so a mod binds exactly and needs none of the Lax switches.

### Which SDK

**Decided (d2): RimLib and our mods target `net10.0`, built with the .NET 10 SDK.** Simon
installed SDK 10.0.401 beside 8.0.400 (`dotnet.exe --list-sdks`, 2026-10-13).

SDK 8.0.400 alone was not enough. `tests/tfm-probe/run.sh` with only it installed:

```
net10.0 FAILS  error NETSDK1045  (the current .NET SDK does not support targeting .NET 10.0)
net8.0  FAILS  error CS1705      (Assembly-CSharp uses System.Runtime 10.0.0.0, higher than the referenced 8.0.0.0)
net472  BUILDS                   (with the Microsoft.NETFramework.ReferenceAssemblies 1.0.3 package)
```

With SDK 10.0.401 installed, the same script gives `net10.0 BUILDS`, `net8.0 FAILS` (CS1705),
`net472 BUILDS`; `tools/asminfo.py` on the net10.0 probe reads `.NETCoreApp,Version=v10.0`,
references `0Harmony 3.0.0.0`, `Assembly-CSharp 1.7.9781.31297`, `UnityStubs 1.0.0.0`.
`net8.0` is a dead end whatever the SDK: the game's own assemblies reference .NET 10.
`dotnet.exe` picks the newest SDK, so no `global.json` is needed.

Probe trap: pass the framework through a property the project copies into
`<TargetFramework>` (the probe uses `-p:ProbeTfm=`). `-p:TargetFramework=` on the command line
of a single-target project fails restore with NETSDK1013 "TargetFramework ''".

## 2. What to reference, and which Unity APIs still work

Reference, with `Private="false"` (never copy them into the mod):

| Assembly | From | Why |
|---|---|---|
| `Assembly-CSharp.dll` | `$G` | the game: `Verse`, `RimWorld` |
| `UnityStubs.dll` | `$G` | every `UnityEngine.*`, `Unity.*`, `TMPro` type a mod uses; old `UnityEngine.CoreModule` references are redirected here |
| `0Harmony.dll` | `$W/2009463077/1.7/Assemblies/` | `HarmonyLib` |

`Waylith.UnityCompat.dll` and `Waylith.dll` are not needed for mod-shaped code: the probe
(`tests/tfm-probe/Probe.cs`: `Verse.Log`, `StaticConstructorOnStartup`, `Mathf`, `Color`,
`new Harmony(...).PatchAll()`) builds for net10.0 (and net472) with only the three above. A mod that touches
the engine directly (`Waylith.*` namespaces) would add them; we do not, we hook the game.

**Harmony on 1.7 is Harmony 3**: `0Harmony 3.0.0.0`, informational version
`3.0.0.0-rc.2+1fea026` (`strings -el 0Harmony.dll`), About.xml `modVersion` 3.0.0.0,
packageId `brrainz.harmony`. The API keeps the `HarmonyLib` namespace (`ilspycmd -l c` lists
`HarmonyLib.Harmony`, `HarmonyPatch`, `AccessTools`). Search and Destroy was built against
0Harmony 2.3.6.0 and is still loaded by name (`LaxAssemblyBinding`).

**Unity.** `UnityStubs` (decompiled: `_scratch/src/UnityStubs/`) reimplements the Unity API on
the Waylith engine: 285 files in `UnityEngine/` alone, plus `UnityEngine.Rendering`, `UI`,
`InputSystem`, `Unity.Collections`, `Unity.Mathematics`, `Unity.Jobs`, `TMPro`. A member Waylith
has not implemented calls `UnityStubs.Internal.StubWarner.LogStub()`, which writes one warning
per call site to the log (`-SuppressUnityStubs` silences it): that is the list of what a mod
cannot rely on. Counting `LogStub` per file (`grep -rc StubWarner.LogStub _scratch/src/UnityStubs`):

- Fully there (no stub): `GUI`, `GUILayout`, `Debug`, `AssetBundle`, `MonoBehaviour`. Text and
  textures through `Verse.Widgets` / `ContentFinder` are the game's own code on top of these.
- Mostly there, a few members stubbed:
  `Texture2D` (`PackTextures`, `SetPixelData`), `Material` (`SetTexture` with a
  `RenderTextureSubElement`), `Mesh` (`Optimize`, one `SetIndices` overload), `Shader`
  (property reflection: `GetPropertyName/Type/RangeLimits`, `GetGlobalTexture`), `Graphics`
  (`ExecuteCommandBuffer*`, one `Blit` and one `DrawTexture` overload), `Input` (`GetAxis`,
  touch and IME), `Time.timeScale` setter, `Resources.GetBuiltinResource`, `Camera` (stereo,
  command buffers).
- Do not use: `Rendering.CommandBuffer` (30 stubs), `ComputeShader` (12), `CullingGroup`,
  `ParticleSystem`, `GL`, `VideoPlayer`, `TextCore.LowLevel.FontEngine`, `Profiler`.

Rule for our mods: draw and read through Verse (`Widgets`, `Graphic`, `ContentFinder<Texture2D>`),
not raw Unity rendering; a `UnityStubs` warning in the log is a bug of ours.

## 3. Player.log, and starting the game for a test

**Where.** On Windows: `%USERPROFILE%\AppData\LocalLow\Ludeon Studios\RimWorld by Ludeon Studios\Logs\Player.log`,
the previous run in `Player-prev.log` beside it. Under WSL:
`/mnt/c/Users/Simon/AppData/LocalLow/Ludeon Studios/RimWorld by Ludeon Studios/Logs/Player.log`.
Shown by:

- `RimWorldWaylith.Bootstrap.ConfigureRuntime` passes `ResolveLogDataRoot()` as the log
  directory; on Windows that is `ResolvePersistentDataRoot()` = LocalLow (known folder
  `A520A1A4-…`) + `Ludeon Studios\RimWorld by Ludeon Studios` (`_scratch/src/RimWorld/RimWorldWaylith/Bootstrap.cs`).
- `Waylith.Logging.FileLog` writes `Logs/Player.log` under it and rotates `Player-prev.log`
  (`_scratch/src/Waylith/Waylith.Logging/FileLog.cs`, `LogSubfolder = "Logs"`).
- `UnityEngine.Application.consoleLogPath` returns the same path (`_scratch/src/UnityStubs/UnityEngine/Application.cs`).

This is **one folder deeper than under Unity**: the `Player.log` directly in
`RimWorld by Ludeon Studios\` is the old 1.6 log (it starts with `Mono path[0]`, engine
2022.3.35f1; `Config/LastPlayedVersion.txt` says `1.6.4566`). `Logs\` does not exist yet:
Waylith has not been run on this machine since its install (2026-10-13 09:04, `ls -l $G/Version.txt`).
`-savedatafolder=` moves saves and config, not the log. `-NoFileLog` disables the file.
It does not move `Application.persistentDataPath` either: that is still LocalLow
(`WaylithAppState.PersistentDataPath`, set once by `ConfigurePaths`, internal setter), and mods
that build their folder from it (Twitch Toolkit's `SaveHelper.dataPath`) write into the player's
own data. `tools/run-game.sh` repoints it with a mod of its own, `tools/run-sandbox` (r23).
Crash reports go to `LogDataPath\Crashes\crash-<date>.txt` (`Waylith.Diagnostics.CrashReporter`,
`ResolveCrashDirectory`), and `LogDataPath` is LocalLow too: run-sandbox repoints it as well (r32).
Since 1.7.5041 (rev1065, 2026-12-18) that file is only the fallback. `Waylith.CrashHandler.exe`
takes the crash: `CrashContext.Initialize` makes `Crashes\.pending\<pid>\` (`context.json`,
`system.txt`) at start, before any mod loads, and `ProcessLifetime.OnProcessExit` deletes it, leaving
the empty `.pending`; a crash turns it into `Crashes\<date>.zip` (`summary.txt`, `report.txt`, dump,
log; the newest 10 are kept) and a managed one leaves no event 1000. The path is `System.Runtime.DbgMiniDumpName`
in `RimWorld.runtimeconfig.json`, LocalLow spelled out; the environment variable
`DOTNET_DbgMiniDumpName` wins over it, and `tools/run-game.sh` sets it to the run's data folder (r44).
`Player.log` stays in `Logs\`: `FileLog` opened it before any mod loads. A crashed game may
exit 0 under `-NoCrashDialog` (seen, and 82 the next run): the crash report is what says it crashed.

**Exit codes seen from WSL are a low byte** (r42). A Windows exit code passes WSL interop as its
last byte: an unhandled .NET exception (0xE0434352) reads 82, a native access violation
(0xC0000005) reads 5. The game sometimes dies ~23 s into a headless run, before the map, with
the second: the Application event log (event 1000) says 0xc0000005 in `coreclr.dll`+0x1dbae0,
the same offset each time (5 times on 2026-10-13, with and without our test mods, in every
session's runs). That is a crash inside Waylith's own runtime: no managed crash report, Player.log
just stops. Not ours to fix. `tools/run-game.sh` never passes the game's code on: any nonzero
one becomes 9, printed with the event log's fault, or the crash report's first line (r44).
That coreclr crash is not seen since the 2026-12-18 update (new `coreclr.dll`, 1.7.5041): 24 clean
runs out of 24 on 2026-12-22 (`tools/r43/crash-rate.sh`), where 1 in 8 would leave a 4 % chance of
that. So the retry Simon picked for it (r43) is not built: its offset names nothing in the new dll.
If a run dies in coreclr.dll again, take the new offset from run-game.sh's output and build it then.

**Starting for a test.** Switches read by `RimWorldWaylith.Program.Main` and `Bootstrap`
(matched case-insensitively, `-` or `+` prefix, values as `-name=value`,
`Verse.GenCommandLine`):

| Switch | Effect | Source |
|---|---|---|
| `-headless` | no window, no graphics device, audio on the null output, still boots the Entry scene and loads mods | `Program.cs`, `Waylith/EngineApplication.cs` (ctor, `RunLoop` → `RunHeadlessLoop`) |
| `-QuitAfterBoot` | `Root.Shutdown()` 180 frames after the game finished loading (`PlayDataLoader.Loaded`, no long event) | `Bootstrap.RunAfterBootSwitches` |
| `-ScreenshotAfterBoot=<file>` | screenshot 120 frames after boot | same |
| `-quicktest` | the classic quick test: Crashlanded, Cassandra Rough, straight into a map | `Verse/QuickStarter.cs`, `Root_Play.SetupForQuickTestPlay` |
| `-savedatafolder=<dir>` | saves, config and shader cache elsewhere | `Bootstrap.ResolveCacheRootOverride` |
| `-console` | attaches a console to the Windows process (also implied by `-headless`) | `WindowsConsole.cs` |
| `-Verbose` | trace-level logging | `Program.InitLogger` |
| `-SuppressUnityStubs`, `-NoFileLog`, `-NoCrashDialog` | as named | `Program.cs` |

**Proved on 2026-10-13** with `tools/run-game.sh` (Simon's decision d1: an agent may start the
game with `-quicktest` and the sound off): `RimWorld.exe -headless -quicktest -QuitAfterBoot
-NoCrashDialog -savedatafolder=<repo>\_scratch\gamedata` opened no window, played no sound,
reached `Initializing new game with mods:` and exited 0 after 46 s. Its Player.log header
shows `Runtime: .NET 10.0.10-waylithclr.dev` and `Save data folder overridden to ...`; the
isolated folder got a fresh `Config/ModsConfig.xml` (Core and the five DLCs), and Simon's own
`Config/LastPlayedVersion.txt` still read `1.6.4566` afterwards. Two lines every headless run
logs and that are not ours: `ERROR [Verse] Resolution too small (0x0)` (gone since r33) and
`WARN [UnityStubs] DrawTexture (Graphics.cs:434): Stub!`. The run still writes the shared
`Logs/Player.log` (rotating the previous one to `Player-prev.log`); the script copies it out.
A direct `RimWorld.exe` start does see workshop mods: with `tools/gamedata/Config/ModsConfig.xml`
listing `brrainz.harmony` and `javakhanstudio.rimlib`, the r4 run logged
`Harmony Mod v3.0.0.0; Harmony library v3.0.0.0-rc.2` then `[RimLib] 0.1.0.0 loaded on 1.7.4976 rev1043`.

**A picture of the game.** Headless has no graphics device, so nothing can be captured.
`RUN_GAME_HIDDEN=<ticket> tools/run-game.sh` (rimworld-miningworld r98) starts with `-NoWindow`
instead: the engine creates its window hidden and never shows it (`EngineApplication.RunLoop`,
`Options.HideWindow`), but draws every frame, and `ScreenCapture.CaptureScreenshot` from a test mod
writes the picture. Muted, 1600x900, no yes needed each time (Simon, r98); it uses the graphics card,
so only for a picture. `tools/hidden-watch.ps1` listens to Windows and looks at every window during
the run, stops the game if one of its windows shows, and `run-game.sh` then exits 11, as it does when
the watcher cannot prove the run stayed hidden; a watcher that hangs ends the game within 10 s
(`tests/hidden-watch-hung/run.sh`, r227). `tests/hidden-picture/run.sh` proved it on 2026-12-25:
the main menu and a map, no window shown, 34 s. `run-sandbox` holds the mouse off the screen, so
where the real one is changes nothing; a test that wants it somewhere calls `InputSystem.QueueMouseMove`
(rimworld-miningworld r219). The main menu names the Steam account: never publish that picture.
Rehearse headless first. `tools/picture.sh` does all of this for a ticket that brings only its scene (r166). A clip at real
speed: 30 frames a second, two ticks each, `Time.maximumDeltaTime` at 1/30 s and each frame made to last at least that, since
the engine has no `captureFramerate`.
A check that greps the log for errors must leave out the [Vulkan] lines, overlays of other programs.

For a ticket where Simon said yes to a window, `RUN_GAME_WINDOWED=<ticket> tools/run-game.sh` drops `-headless`:
muted, 1600x900, on his desktop. Rehearse the test headless first, then spend the one run
(`../RimWorld_TwitchMod/tests/settings-window/run.sh`; `ScreenCapture.CaptureScreenshot` from a
test mod takes the picture, RimWorld_TwitchMod r31).

**Letting game time pass in a test (r30).** Headless ticks at full speed: no dev mode, no flag.
`tests/tick-rate/run.sh` (a test mod; prints its `[tickrate]` lines, exit 0 on PASS) measured on
2026-10-13 with the default mod list: once the quick test is playable (`Find.CurrentMap` set,
`!LongEventHandler.AnyEventNowOrWaiting`), Normal runs 52 ticks/s at ~900 frames/s
(`RunHeadlessLoop` spins without a frame cap; `Time.deltaTime` is the real Stopwatch delta,
capped at `maximumDeltaTime` 1/3 s), and `Find.TickManager.CurTimeSpeed = TimeSpeed.Ultrafast`
set from a `GameComponentUpdate` holds (`TickRateMultiplier` 15): 2500 ticks pass in 2.8 s.
The setter is refused silently while `Current.Game.PlayerHasControl` is false (`TickManager.CurTimeSpeed`),
so set it once playable. `-QuitAfterBoot` (fixed in `run-game.sh`) calls `Root.Shutdown()` 180
frames after boot, a fraction of a second here: a test that lets time pass holds it with a
`Root.Shutdown` prefix until it is done (`tests/tick-rate/TickRateTest.cs`).

**Headless hang: the colonist bar (cut, r33).** The headless screen is 0x0, and at
`UI.screenWidth` 0 `ColonistBarDrawLocsFinder.FindBestScale` (`while (true)` until the colonists
fit in `UI.screenWidth - 520`) never returns: anything that recached `Find.ColonistBar.Entries`
hung the game. Twitch Toolkit's `GameComponentPawns.GameComponentTick` does it every 1000 ticks,
so its runs froze there. `tools/run-sandbox` now fakes a 1920x1080 screen under `-headless`
(Simon's pick: test runs only, players untouched); nothing headless sets it back. It also ends the
`Resolution too small (0x0)` error. `tests/tick-rate/run.sh` fails if the bar hangs again; it
passes with `../RimWorld_TwitchMod/tests/load/gamedata` too (2518 ticks in 3.4 s, 2026-12-22).

**Headless hang: the daily autosave (cut, r93).** `Autosaver.AutosaverTick` queues a synchronous
long event ("Autosaving") every `Prefs.AutosaveIntervalDays` (1: tick 60000), and
`LongEventHandler.UpdateCurrentSynchronousEvent` returns while `ShouldWaitUntilDisplayed`: headless
draws nothing, so the game stayed paused for good, and any later save or load waited behind it.
`tools/run-sandbox` sets the interval to 10000 days under `-headless`. `tests/autosave/run.sh`
plays past tick 60000; `--control` puts the day back and must freeze.

**Headless hang: no first map (cut, r263).** An exception while the quick test makes its game (a ThingDef with no
`thingClass`: `ReadingPolicyDatabase` throws) is logged by `LongEventHandler.RunEventFromAnotherThread` as `Exception from
asynchronous event`, and the game goes back to its menu. A test that waits for a map, holding `Root.Shutdown`, then sat
there until `RUN_GAME_TIMEOUT`. `run-game.sh` now stops the game and exits 12 if that line comes before `[RunSandbox] the
first map is ready`. `tests/testkit/run.sh --broken` proves it; one thrown later is the test's to report (`--control`).

## 4. ModUpdating.txt

Nothing new for 1.7. `$G/ModUpdating.txt` is dated 2021-07-20 (`ls -l`); its CHANGELOG has
only `1.0 -> 1.1` (`grep -n -- '->' ModUpdating.txt`), and it never mentions .NET, Unity
replacement, Harmony or Waylith. Its MOD FILE STRUCTURE, MOD METADATA and LOAD FOLDERS
sections still apply: Harmony's own `LoadFolders.xml` has a `<v1.7>` entry loading `/` and
`1.7` (`$W/2009463077/LoadFolders.xml`), the layout we follow.
