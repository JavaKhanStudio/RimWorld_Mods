// The C# part of the picture tool (r166): tools/picture.sh compiles it, with TestKit.cs, beside the one file a ticket writes.
// The shortest whole scene, file Campfire.cs:
//     public class Campfire : PictureScene
//     {
//         public override async Task SceneAsync(Map map)
//         {
//             Clear(map);
//             Put(ThingDefOf.Campfire, map.Center, map);
//             await Picture("campfire", map.Center, 8);
//         }
//     }
// Everything of TestKit's Kit is there by its bare name (Clear, Put, SteadyColonist, Play, Check...). Bigger ones: tools/r166.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace TestKit
{
    public abstract class PictureScene : GameTest
    {
        static readonly HashSet<string> taken = new HashSet<string>();
        static TaskCompletionSource nextFrame;

        /// <summary>True keeps the game's buttons, bars and letters' column in the picture. A scene at the menu always shows them: it is one.</summary>
        public virtual bool Interface => AtMenu;

        /// <summary>What stands where, and each picture of it. The map is null for a scene at the menu (AtMenu).</summary>
        public abstract Task SceneAsync(Map map);

        /// <summary>The rehearsal: every step, no graphics card, no picture.</summary>
        public static bool Headless => GenCommandLine.CommandLineArgPassed("headless");

        static string Folder => Path.Combine(GenFilePaths.SaveDataFolderPath, "pictures");

        public sealed override async Task ChecksAsync(Map map)
        {
            Directory.CreateDirectory(Folder);
            // Only here, before the scene: a page the scene opens for its picture is a dialog too.
            foreach (Window w in Find.WindowStack.Windows.Where(w => w.layer == WindowLayer.Dialog).ToList()) w.Close(false);
            await SceneAsync(map);
            Check("the scene took a picture", taken.Count > 0, string.Join(", ", taken));
        }

        /// <summary>The camera on that point. The zoom is half the rows of cells it shows: 7 shows 14. Nearer than a player may go (about 11) is allowed.</summary>
        public static void Look(Vector3 at, float zoom)
        {
            CameraDriver camera = Find.CameraDriver;
            if (zoom < camera.config.sizeRange.min) camera.config.sizeRange.min = zoom;
            camera.SetRootPosAndSize(at, zoom);
        }

        public Task Picture(string name, IntVec3 at, float zoom, float settle = 3f) => Picture(name, at.ToVector3Shifted(), zoom, settle);

        public Task Picture(string name, Vector3 at, float zoom, float settle = 3f) { Look(at, zoom); return Picture(name, settle); }

        /// <summary>One picture, name.png, of what the camera sees now. settle: the real seconds left to the map to be drawn and lit.</summary>
        public async Task Picture(string name, float settle = 3f)
        {
            Name(name);
            var clock = Stopwatch.StartNew();
            do { Tidy(); await Frame(); } while (!Headless && clock.Elapsed.TotalSeconds < settle);
            string open = string.Join(", ", Find.WindowStack.Windows.Where(w => w.layer == WindowLayer.Dialog).Select(w => w.GetType().Name));
            if (open != "") open = ", open: " + open; // a dialog nobody wanted is seen in the log
            if (Headless) { Check($"picture {name}", true, "rehearsed" + open); return; }
            string file = Path.Combine(Folder, name + ".png");
            ScreenCapture.CaptureScreenshot(file);
            Check($"picture {name}", await Written(file), $"{Screen.width}x{Screen.height}{open}");
        }

        /// <summary>A clip, name.mp4, at the game's normal speed: 30 pictures a second, two ticks each. before(f) runs ahead of frame f's ticks: what
        /// happens, and when; it may move the camera (Look). What moves by the frame's time and not by ticks (splashes, smoke) is given 1/30 s a
        /// frame however long the picture takes. What reads the real clock instead runs too fast in the clip.</summary>
        public async Task Clip(string name, int frames, Action<int> before = null)
        {
            Name(name);
            string folder = Path.Combine(Folder, name + ".clip");
            Directory.CreateDirectory(folder);
            string File(int f) => Path.Combine(folder, $"{f:0000}.png");
            float longest = Time.maximumDeltaTime, least = float.MaxValue, most = 0f;
            Time.maximumDeltaTime = 1f / 30f; // the engine's step is the real time, capped here: Frame(34) makes each one reach the cap
            try
            {
                if (!Headless) for (int i = 0; i < 3; i++) { Tidy(); await Frame(34); }
                for (int f = 0; f < frames; f++)
                {
                    Tidy();
                    least = Math.Min(least, Time.deltaTime);
                    most = Math.Max(most, Time.deltaTime);
                    before?.Invoke(f);
                    for (int i = 0; i < 2; i++) Find.TickManager.DoSingleTick();
                    Follow(2);
                    if (!Headless) ScreenCapture.CaptureScreenshot(File(f));
                    await Frame(Headless ? 0 : 34);
                }
            }
            finally { Time.maximumDeltaTime = longest; }
            if (Headless) { Check($"clip {name}", true, $"rehearsed, {frames} frames"); return; }
            int written = 0;
            for (int f = 0; f < frames; f++) if (await Written(File(f))) written++; else break;
            Check($"clip {name}", written == frames, $"{written} of {frames} frames, {frames / 30f:0.0} s");
            Check($"clip {name} at real speed", least > 0.0330f && most < 0.0337f, $"a frame's step from {least * 1000:0.0} to {most * 1000:0.0} ms");
        }

        /// <summary>What the game does to the look of its pawns after a frame's ticks, and skips when it is paused and ticked by hand (r261): each is
        /// drawn where they are (PawnTweener follows at the game's speed, 0), then turns to where they walk, leans, and shakes off a blow.</summary>
        static void Follow(int ticks)
        {
            CellRect view = Find.CameraDriver.CurrentViewRect.ExpandedBy(3);
            foreach (Map map in Find.Maps)
                foreach (Pawn p in map.mapPawns.AllPawnsSpawned)
                {
                    p.Drawer.tweener.ResetTweenedPosToRoot();
                    p.ProcessPostTickVisuals(ticks, view);
                }
        }

        /// <summary>The game runs by itself for that many ticks, drawing: in Play, which ticks by hand, nobody turns to where they walk (Mining world r267).</summary>
        public static async Task Run(int ticks)
        {
            int end = Find.TickManager.TicksGame + ticks;
            var clock = Stopwatch.StartNew();
            while (Find.TickManager.TicksGame < end)
            {
                if (clock.Elapsed.TotalSeconds > 30 + ticks / 20) throw new Exception($"the game did not play {ticks} ticks");
                Find.TickManager.CurTimeSpeed = TimeSpeed.Normal;
                await Frame();
            }
            Find.TickManager.CurTimeSpeed = TimeSpeed.Paused;
        }

        /// <summary>The next frame of the game, at least that many milliseconds after now. None goes by during a long event.</summary>
        public static Task Frame(int atLeast = 0)
        {
            if (atLeast > 0) System.Threading.Thread.Sleep(atLeast);
            nextFrame ??= new TaskCompletionSource();
            return nextFrame.Task;
        }

        internal static void FrameCame()
        {
            if (LongEventHandler.AnyEventNowOrWaiting) return;
            TaskCompletionSource came = nextFrame;
            nextFrame = null; // before the scene goes on: it asks for the frame after
            came?.SetResult();
        }

        void Tidy()
        {
            if (Current.ProgramState != ProgramState.Playing) return;
            Find.TickManager.CurTimeSpeed = TimeSpeed.Paused;
            foreach (Letter letter in Find.LetterStack.LettersListForReading.ToList()) Find.LetterStack.RemoveLetter(letter);
            if (!Headless) Find.ScreenshotModeHandler.Active = !Interface;
        }

        static void Name(string name)
        {
            if (!Regex.IsMatch(name, @"^[A-Za-z0-9][A-Za-z0-9_-]*$")) throw new Exception($"'{name}' cannot name a picture: letters, digits, - and _");
            if (!taken.Add(name)) throw new Exception($"two pictures named {name}");
        }

        /// <summary>There, and the game is done writing it.</summary>
        static Task<bool> Written(string file) => Until(() =>
        {
            try { using FileStream f = File.Open(file, FileMode.Open, FileAccess.Read, FileShare.None); return f.Length > 0; }
            catch (IOException) { return false; }
        }, 15);
    }

    public class PictureFrames : GameComponent
    {
        public PictureFrames(Game game) { }
        public override void GameComponentUpdate() => PictureScene.FrameCame();
    }

    [HarmonyPatch(typeof(Root_Entry), nameof(Root_Entry.Update))]
    static class MenuFrames
    {
        static void Postfix() => PictureScene.FrameCame();
    }
}
