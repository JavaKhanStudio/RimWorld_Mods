using System;
using System.IO;
using System.Reflection;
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
            if (GenCommandLine.CommandLineArgPassed("headless"))
            {
                FakeScreen();
                NoAutosave();
            }
        }

        // The autosave is a synchronous long event, which waits until its "Autosaving" box was drawn:
        // headless draws nothing, so at tick 60000 (one day, the default) the game paused for good
        // (r93). 10000 days is never reached, and 6e8 ticks still fits Autosaver's int. The field, not
        // Prefs.AutosaveIntervalDays: that setter calls Apply(), which sets the resolution again.
        private static void NoAutosave()
        {
            const float days = 10000f;
            FieldInfo data = typeof(Prefs).GetField("data", BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingFieldException("Verse.Prefs", "data");
            ((PrefsData)data.GetValue(null)).autosaveIntervalDays = days;
            if (Prefs.AutosaveIntervalDays != days)
                throw new InvalidOperationException("[RunSandbox] autosave interval still " + Prefs.AutosaveIntervalDays);
            Log.Message("[RunSandbox] headless autosave off: every " + days + " days");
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
