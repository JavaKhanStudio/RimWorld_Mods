using HarmonyLib;
using Verse;

namespace RimLib.Patches
{
    /// <summary>
    /// RimLib's first hook (r5): a postfix on Verse.Game.FinalizeInit, which the game calls at
    /// the end of both InitNewGame and LoadGame, so it runs once per game started or colony
    /// loaded. It only logs: the line is the proof Patcher applied a patch that then ran.
    /// </summary>
    [HarmonyPatch(typeof(Game), nameof(Game.FinalizeInit))]
    public static class Game_FinalizeInit
    {
        public static void Postfix()
        {
            Log.Message($"[RimLib] game ready: Verse.Game.FinalizeInit ran, {Find.Maps.Count} map(s)");
        }
    }
}
