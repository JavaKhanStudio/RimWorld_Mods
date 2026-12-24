using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using HarmonyLib;
using Verse;

namespace AutosaveTest
{
    /// <summary>Plays a headless quick test past its first daily autosave (r93), and says whether
    /// the game still ticks after it. With Config/autosave-control in the data folder the interval
    /// is put back to the default day first: the game must then freeze.</summary>
    public class AutosaveTestMod : Mod
    {
        public static bool Done;

        public AutosaveTestMod(ModContentPack content) : base(content)
        {
            new Harmony("javakhanstudio.autosavetest").Patch(AccessTools.Method(typeof(Root), nameof(Root.Shutdown)),
                prefix: new HarmonyMethod(typeof(AutosaveTestMod), nameof(HoldShutdown)));
        }

        // Skips the original on purpose: -QuitAfterBoot (fixed in tools/run-game.sh) shuts the game
        // down 180 frames after loading; the component calls it again once it is done.
        static bool HoldShutdown() => Done;
    }

    public class AutosaveTestComponent : GameComponent
    {
        const int Target = 61000;      // one autosave interval (60000) and a bit
        const int FramesAfter = 60;    // frames with no event pending, once there
        const int FrozenAfterMs = 20000;

        int _start = -1;
        int _after;
        static long _lastProgress;
        static volatile int _tick;

        public AutosaveTestComponent(Game game) { }

        public override void GameComponentUpdate()
        {
            TickManager tm = Find.TickManager;
            if (AutosaveTestMod.Done || Find.CurrentMap == null) return;
            if (_start < 0)
            {
                if (LongEventHandler.AnyEventNowOrWaiting) return;
                if (File.Exists(Path.Combine(GenFilePaths.ConfigFolderPath, "autosave-control")))
                    AccessTools.StaticFieldRefAccess<PrefsData>(AccessTools.Field(typeof(Prefs), "data"))().autosaveIntervalDays = 1f;
                _start = tm.TicksGame;
                Log.Message($"[autosave] playing from tick {_start}, autosave every {Prefs.AutosaveIntervalDays} days");
                Interlocked.Exchange(ref _lastProgress, Environment.TickCount64);
                new Thread(Watch) { IsBackground = true }.Start();
            }
            // Frozen, the game still calls this: only the event that never ends says so.
            if (LongEventHandler.AnyEventNowOrWaiting) return;
            Interlocked.Exchange(ref _lastProgress, Environment.TickCount64);
            // Ticked here, not by the game's speed: a raid would force it back to Normal.
            Stopwatch frame = Stopwatch.StartNew();
            while (tm.TicksGame - _start < Target && frame.ElapsedMilliseconds < 200 && !LongEventHandler.AnyEventNowOrWaiting)
                tm.DoSingleTick();
            _tick = tm.TicksGame;
            if (tm.TicksGame - _start < Target || ++_after < FramesAfter) return;
            Log.Message($"[autosave] PASS: {tm.TicksGame - _start} ticks played, still free to tick at tick {tm.TicksGame}");
            AutosaveTestMod.Done = true;
            Root.Shutdown();
        }

        // Another thread, so that a game stuck in any way still ends.
        static void Watch()
        {
            while (!AutosaveTestMod.Done)
            {
                Thread.Sleep(1000);
                if (Environment.TickCount64 - Interlocked.Read(ref _lastProgress) < FrozenAfterMs) continue;
                Log.Message($"[autosave] FROZEN at tick {_tick}: no tick for {FrozenAfterMs / 1000} s");
                Thread.Sleep(1000);
                Process.GetCurrentProcess().Kill();
            }
        }
    }
}
