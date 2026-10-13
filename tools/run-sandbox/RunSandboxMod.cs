using System;
using System.IO;
using UnityEngine;
using Verse;
using Waylith.Runtime;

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
            UnityData.persistentDataPath = dir;
            if (Application.persistentDataPath != dir)
                throw new InvalidOperationException("[RunSandbox] persistentDataPath still " + Application.persistentDataPath);
            Log.Message("[RunSandbox] persistentDataPath " + was + " -> " + dir);
        }
    }
}
