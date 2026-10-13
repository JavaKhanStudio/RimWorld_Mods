using HarmonyLib;
using Verse;

namespace RimLibPatcherTest
{
    /// <summary>A mod with two good patches on one method and one broken patch: run.sh checks
    /// Patcher.PatchAll logs the broken one, still applies both good ones, and names each.</summary>
    public class PatcherTestMod : Mod
    {
        public PatcherTestMod(ModContentPack content) : base(content)
        {
            RimLib.Patcher.PatchAll(this);
        }
    }

    /// <summary>Broken on purpose: Verse.Game has no NoSuchMethod, so Harmony throws.</summary>
    [HarmonyPatch(typeof(Game), "NoSuchMethod")]
    public static class Broken
    {
        public static void Postfix() { }
    }

    [HarmonyPatch(typeof(Game), nameof(Game.FinalizeInit))]
    public static class GoodA
    {
        public static void Postfix() => Log.Message("[PatcherTest] GoodA postfix ran");
    }

    /// <summary>Same method as GoodA: Patcher must still log a "patched" line for it.</summary>
    [HarmonyPatch(typeof(Game), nameof(Game.FinalizeInit))]
    public static class GoodB
    {
        public static void Postfix() => Log.Message("[PatcherTest] GoodB postfix ran");
    }
}
