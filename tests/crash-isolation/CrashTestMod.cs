using System;
using System.Threading;
using Verse;

namespace RimLibCrashTest
{
    // Crashes the game the way r30 did: an exception nobody catches, on a background thread.
    // It touches no game state there (that is what crashed r30 for real); it only throws.
    public class CrashTestMod : Mod
    {
        public CrashTestMod(ModContentPack content) : base(content)
        {
            Log.Message("[CrashTest] throwing on a background thread in 5 s");
            new Thread(() =>
            {
                Thread.Sleep(5000);
                throw new InvalidOperationException("[CrashTest] deliberate background-thread crash (r32)");
            }) { IsBackground = true, Name = "CrashTest" }.Start();
        }
    }
}
