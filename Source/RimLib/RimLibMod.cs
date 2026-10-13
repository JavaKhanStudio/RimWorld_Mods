using RimWorld;
using Verse;

namespace RimLib
{
    /// <summary>RimLib's entry point: the game builds one instance of every Mod subclass at load.</summary>
    public class RimLibMod : Mod
    {
        public RimLibMod(ModContentPack content) : base(content)
        {
            // The line tools/run-game.sh's Player.log is searched for: proof RimLib loaded (r4).
            Log.Message($"[RimLib] {typeof(RimLibMod).Assembly.GetName().Version} loaded on {VersionControl.CurrentVersionStringWithRev}");
            Patcher.PatchAll(this);
        }
    }
}
