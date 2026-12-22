using System;
using System.IO;
using UnityEngine;
using Verse;
using Waylith.Runtime;
using Waylith.UnityCompat;

namespace RunSandbox
{
    // Mod classes are built in load order, before any static of a later mod is read:
    // run-game.sh puts this mod first, so Twitch Toolkit's SaveHelper.dataPath
    // (Application.persistentDataPath + "/TwitchToolkit/") already sees the run's folder.
    public class RunSandboxMod : Mod
    {
        public RunSandboxMod(ModContentPack content) : base(content)
        {
            if (!GenCommandLine.TryGetCommandLineArg("savedatafolder", out _))
            {
                Log.Warning("[RunSandbox] no -savedatafolder: persistentDataPath left alone");
                return;
            }
            string dir = Path.GetFullPath(GenFilePaths.SaveDataFolderPath);
            string was = Application.persistentDataPath;
            // WaylithAppState.PersistentDataPath has an internal setter: Application.persistentDataPath
            // reads it. UnityData keeps its own copy from startup (UnityData.CopyUnityData).
            typeof(WaylithAppState).GetProperty(nameof(WaylithAppState.PersistentDataPath))
                .SetValue(WaylithRuntime.Current.App, dir);
            // The crash reporter writes to LogDataPath/Crashes (Waylith CrashReporter.ResolveCrashDirectory),
            // which is LocalLow too (r32). Player.log is not moved: FileLog opened its file at startup.
            string logWas = WaylithRuntime.Current.App.LogDataPath;
            typeof(WaylithAppState).GetProperty(nameof(WaylithAppState.LogDataPath))
                .SetValue(WaylithRuntime.Current.App, dir);
            UnityData.persistentDataPath = dir;
            if (Application.persistentDataPath != dir)
                throw new InvalidOperationException("[RunSandbox] persistentDataPath still " + Application.persistentDataPath);
            if (WaylithRuntime.Current.App.LogDataPath != dir)
                throw new InvalidOperationException("[RunSandbox] LogDataPath still " + WaylithRuntime.Current.App.LogDataPath);
            Log.Message("[RunSandbox] persistentDataPath " + was + " -> " + dir);
            Log.Message("[RunSandbox] crash reports " + Path.Combine(logWas, "Crashes") + " -> " + Path.Combine(dir, "Crashes"));
            if (GenCommandLine.CommandLineArgPassed("headless")) FakeScreen();
        }

        // Headless, the screen is 0x0 and ColonistBarDrawLocsFinder.FindBestScale (while(true) until
        // the colonists fit in UI.screenWidth - 520) never returns (r33, Simon's pick: fake the size
        // here, in test runs only). Once is enough: headless, Bootstrap never syncs the window size
        // and Root.OnGUI, the caller of UI.ApplyUIScale, is not drawn. Screen is set too, so an
        // ApplyUIScale called by a mod does not put 0 back.
        private static void FakeScreen()
        {
            const int width = 1920, height = 1080;
            UnityRuntime.Current.ConfigureScreen(width, height);
            UI.screenWidth = width;
            UI.screenHeight = height;
            Log.Message("[RunSandbox] headless screen faked: " + Screen.width + "x" + Screen.height);
        }
    }
}
