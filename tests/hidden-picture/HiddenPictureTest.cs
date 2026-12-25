using System;
using System.IO;
using System.Linq;
using HarmonyLib;
using UnityEngine;
using Verse;

namespace HiddenPictureTest
{
    /// <summary>Takes a picture of the main menu, then one of the quick test's map, in a run that shows no window
    /// (rimworld-miningworld r98). The map is taken twice: with the mouse put on the Architect button, whose tooltip must show, then
    /// with run-sandbox's hold, which must clear it (r219). Headless, the rehearsal, it goes the same way and takes none.</summary>
    public class HiddenPictureTestMod : Mod
    {
        static bool menuDone, tipDone, done;
        static float since = -1f;
        static string waitingFor;

        public HiddenPictureTestMod(ModContentPack content) : base(content)
        {
            var harmony = new Harmony("javakhanstudio.hiddenpicturetest");
            harmony.Patch(AccessTools.Method(typeof(Root), nameof(Root.Shutdown)), prefix: new HarmonyMethod(typeof(HiddenPictureTestMod), nameof(HoldShutdown)));
            harmony.Patch(AccessTools.Method(typeof(QuickStarter), nameof(QuickStarter.CheckQuickStart)), prefix: new HarmonyMethod(typeof(HiddenPictureTestMod), nameof(HoldQuickStart)));
            harmony.Patch(AccessTools.Method(typeof(Root_Entry), nameof(Root_Entry.Update)), postfix: new HarmonyMethod(typeof(HiddenPictureTestMod), nameof(AtMenu)));
        }

        // Skips the original on purpose: -QuitAfterBoot would end the game before the pictures.
        static bool HoldShutdown() => done;

        // Skips the original on purpose: -quicktest (fixed in tools/run-game.sh) would leave the menu before it is ever drawn.
        static bool HoldQuickStart() => menuDone;

        static void AtMenu()
        {
            if (menuDone || !Shot("menu", 4f)) return;
            menuDone = true;
            QuickStarter.CheckQuickStart();
        }

        internal static void AtMap()
        {
            if (done || Find.CurrentMap == null || LongEventHandler.AnyEventNowOrWaiting) return;
            if (!tipDone)
            {
                // Where a real mouse resting at the bottom left would be; queued once, as the game does at its start.
                if (since < 0f) UnityEngine.InputSystem.InputSystem.QueueMouseMove(new Vector2(60f, 17f));
                if (!Shot("tooltip", 3f)) return;
                tipDone = true;
                // By name: run-sandbox is a test rail of tools/run-game.sh, not a reference.
                AccessTools.Method("RunSandbox.RunSandboxMod:HoldMouse").Invoke(null, null);
                return;
            }
            if (!Shot("map", 3f)) return;
            done = true;
            Log.Message("[hidden-picture] done");
            Root.Shutdown();
        }

        static int Tips() => ((System.Collections.IDictionary)AccessTools.Field(typeof(TooltipHandler), "activeTips").GetValue(null)).Count;

        /// <summary>Once nothing loads any more, waits, takes the picture, and is true when its file is there.</summary>
        static bool Shot(string name, float settle)
        {
            if (LongEventHandler.AnyEventNowOrWaiting) return false;
            float now = Time.realtimeSinceStartup;
            if (since < 0f) since = now;
            if (waitingFor == null)
            {
                foreach (Window w in Find.WindowStack.Windows.Where(w => w.layer == WindowLayer.Dialog).ToList()) w.Close(false);
                if (now - since < settle) return false;
                waitingFor = Path.Combine(GenFilePaths.SaveDataFolderPath, $"hidden-{name}.png");
                since = now;
                Log.Message($"[hidden-picture] {name}: screen {Screen.width}x{Screen.height}, volume {AudioListener.volume}, mouse {Input.mousePosition.x:0},{Input.mousePosition.y:0}, tooltips {Tips()}");
                if (!GenCommandLine.CommandLineArgPassed("headless")) ScreenCapture.CaptureScreenshot(waitingFor);
            }
            bool there = File.Exists(waitingFor);
            if (!there && !GenCommandLine.CommandLineArgPassed("headless") && now - since < 15f) return false;
            Log.Message($"[hidden-picture] {name}: {(there ? "picture written" : "no picture")}");
            since = -1f;
            waitingFor = null;
            return true;
        }
    }

    public class HiddenPictureTestComponent : GameComponent
    {
        public HiddenPictureTestComponent(Game game) { }
        public override void GameComponentUpdate() => HiddenPictureTestMod.AtMap();
    }
}
