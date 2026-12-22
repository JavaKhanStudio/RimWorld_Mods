using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace TickRateTest
{
    /// <summary>How fast does game time pass in a headless quick test (r30)? Logs "[tickrate]"
    /// lines: what each frame gives the tick loop (Time.deltaTime, ticks done, time spent in
    /// TickManagerUpdate) and why it would not tick (pause reasons), first at Normal, then at
    /// Ultrafast until 2500 ticks have passed. run.sh reads them.</summary>
    public class TickRateTestMod : Mod
    {
        public TickRateTestMod(ModContentPack content) : base(content)
        {
            var harmony = new Harmony("javakhanstudio.tickratetest");
            harmony.Patch(AccessTools.Method(typeof(Root), nameof(Root.Shutdown)),
                prefix: new HarmonyMethod(typeof(TickRateTestMod), nameof(HoldShutdown)));
            harmony.Patch(AccessTools.Method(typeof(TickManager), nameof(TickManager.TickManagerUpdate)),
                prefix: new HarmonyMethod(typeof(TickRateTestMod), nameof(TickUpdatePrefix)),
                postfix: new HarmonyMethod(typeof(TickRateTestMod), nameof(TickUpdatePostfix)));
        }

        public static bool Done;
        static bool _shutdownHeld;
        public static readonly Stopwatch TickUpdateClock = new Stopwatch();

        // Skips the original on purpose: -QuitAfterBoot (fixed in tools/run-game.sh) calls
        // Root.Shutdown() 180 frames after loading, long before 2500 ticks; the component calls
        // it again once it is done.
        static bool HoldShutdown()
        {
            if (Done) return true;
            if (!_shutdownHeld) Log.Message("[tickrate] holding -QuitAfterBoot's shutdown until the measure is done");
            _shutdownHeld = true;
            return false;
        }

        static void TickUpdatePrefix() => TickUpdateClock.Start();
        static void TickUpdatePostfix() => TickUpdateClock.Stop();
    }

    public class TickRateTestComponent : GameComponent
    {
        const int Target = 2500;
        const int NormalFrames = 600;
        const float UltrafastLimitSeconds = 300f;

        int _phase; // 0 waiting for control, 1 Normal, 2 Ultrafast, 3 done
        int _frames;
        int _startTick;
        int _totalTicksSeen;
        float _maxDelta;
        float _sumDelta;
        readonly Stopwatch _wall = new Stopwatch();
        readonly Stopwatch _frameClock = new Stopwatch();
        double _maxFrameMs;

        public TickRateTestComponent(Game game) { }

        public override void GameComponentUpdate()
        {
            TickManager tm = Find.TickManager;
            if (_phase == 3 || tm == null || Find.CurrentMap == null) return;
            if (_phase == 0)
            {
                if (LongEventHandler.AnyEventNowOrWaiting) return;
                Log.Message($"[tickrate] playable at frame {Time.frameCount}, tick {tm.TicksGame}, speed {tm.CurTimeSpeed}, dev mode {Prefs.DevMode}, windows: {Windows()}");
                if (tm.Paused) tm.CurTimeSpeed = TimeSpeed.Normal;
                if (tm.CurTimeSpeed != TimeSpeed.Normal) tm.CurTimeSpeed = TimeSpeed.Normal;
                Begin(1);
                return;
            }

            double frameMs = _frameClock.Elapsed.TotalMilliseconds;
            _frameClock.Restart();
            if (frameMs > _maxFrameMs) _maxFrameMs = frameMs;
            float dt = Time.deltaTime;
            _sumDelta += dt;
            if (dt > _maxDelta) _maxDelta = dt;
            _frames++;
            int ticksThisFrame = Traverse.Create(tm).Field("ticksThisFrame").GetValue<int>();
            _totalTicksSeen += ticksThisFrame;

            if (_frames % 60 == 0 || _frames <= 3)
                Log.Message($"[tickrate] {Name()} frame {_frames}: tick {tm.TicksGame}, ticksThisFrame {ticksThisFrame}, " +
                            $"deltaTime {dt:F4}s (unscaled {Time.unscaledDeltaTime:F4}), frame {frameMs:F1}ms, " +
                            $"speed {tm.CurTimeSpeed} x{tm.TickRateMultiplier}, paused {tm.Paused} (force {tm.ForcePaused}: windows {Find.WindowStack?.WindowsForcePause} long event {LongEventHandler.ForcePause}), " +
                            $"forced normal {tm.slower.ForcedNormalSpeed}, mean tick {tm.MeanTickTime:F2}ms, in TickManagerUpdate {TickRateTestMod.TickUpdateClock.Elapsed.TotalSeconds:F1}s");

            if (_phase == 1 && _frames >= NormalFrames)
            {
                Summary();
                tm.CurTimeSpeed = TimeSpeed.Ultrafast;
                Log.Message($"[tickrate] set CurTimeSpeed = Ultrafast: it reads {tm.CurTimeSpeed}, multiplier {tm.TickRateMultiplier}, player has control {Current.Game.PlayerHasControl}");
                Begin(2);
            }
            else if (_phase == 2 && (tm.TicksGame - _startTick >= Target || _wall.Elapsed.TotalSeconds > UltrafastLimitSeconds))
            {
                Summary();
                bool ok = tm.TicksGame - _startTick >= Target && _wall.Elapsed.TotalSeconds < 60;
                Log.Message($"[tickrate] {(ok ? "PASS" : "FAIL")}: {tm.TicksGame - _startTick} ticks at Ultrafast in {_wall.Elapsed.TotalSeconds:F1}s (target {Target} in under 60 s)");
                CheckColonistBar();
                _phase = 3;
                TickRateTestMod.Done = true;
                Root.Shutdown();
            }
        }

        /// <summary>Headless, UI.screenWidth is 0 unless run-sandbox fakes it (r33): then ColonistBarDrawLocsFinder.FindBestScale's
        /// while(true) (MaxColonistBarWidth = screenWidth - 520, negative) never finds a scale:
        /// anything that recaches the colonist bar's entries hangs the game. Twitch Toolkit's
        /// GameComponentPawns does, every 1000 ticks. A postfix on the loop's step throws after
        /// LoopLimit tries, so the run can say so and still end (map pawns are main thread only).</summary>
        static void CheckColonistBar()
        {
            Log.Message($"[tickrate] UI.screenWidth {UI.screenWidth}, UI.screenHeight {UI.screenHeight}");
            var harmony = new Harmony("javakhanstudio.tickratetest.colonistbar");
            harmony.Patch(AccessTools.Method(typeof(ColonistBarDrawLocsFinder), "TryDistributeHorizontalSlotsBetweenGroups"),
                postfix: new HarmonyMethod(typeof(TickRateTestComponent), nameof(CountScaleTry)));
            try
            {
                int count = Find.ColonistBar.GetColonistsInOrder().Count;
                Log.Message($"[tickrate] ColonistBar.GetColonistsInOrder returned {count} colonists after {_scaleTries} scale tries");
            }
            catch (System.Exception e) when (e.Message == LoopMessage)
            {
                Log.Message($"[tickrate] ColonistBar.GetColonistsInOrder HANGS: {LoopMessage} (screen width {UI.screenWidth})");
            }
            harmony.UnpatchAll("javakhanstudio.tickratetest.colonistbar");
        }

        const int LoopLimit = 100000;
        const string LoopMessage = "FindBestScale found no scale in 100000 tries";
        static int _scaleTries;

        static void CountScaleTry()
        {
            if (++_scaleTries >= LoopLimit) throw new System.Exception(LoopMessage);
        }

        void Begin(int phase)
        {
            _phase = phase;
            _frames = 0;
            _totalTicksSeen = 0;
            _sumDelta = 0;
            _maxDelta = 0;
            _maxFrameMs = 0;
            _startTick = Find.TickManager.TicksGame;
            TickRateTestMod.TickUpdateClock.Reset();
            _wall.Restart();
            _frameClock.Restart();
        }

        void Summary()
        {
            double s = _wall.Elapsed.TotalSeconds;
            int ticks = Find.TickManager.TicksGame - _startTick;
            Log.Message($"[tickrate] {Name()} summary: {ticks} ticks in {s:F1}s = {ticks / s:F1} ticks/s; {_frames} frames = {_frames / s:F1} fps; " +
                        $"mean deltaTime {_sumDelta / Mathf.Max(1, _frames):F4}s (max {_maxDelta:F4}), max frame {_maxFrameMs:F0}ms; " +
                        $"{TickRateTestMod.TickUpdateClock.Elapsed.TotalSeconds:F1}s in TickManagerUpdate; mean tick {Find.TickManager.MeanTickTime:F2}ms");
        }

        string Name() => _phase == 1 ? "Normal" : "Ultrafast";

        static string Windows()
        {
            IEnumerable<Window> windows = Find.WindowStack?.Windows ?? Enumerable.Empty<Window>();
            return string.Join(", ", windows.Select(w => $"{w.GetType().Name}{(w.forcePause ? " (forcePause)" : "")}"));
        }
    }
}
