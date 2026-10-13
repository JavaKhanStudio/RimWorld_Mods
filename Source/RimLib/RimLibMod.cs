using Verse;

namespace RimLib
{
    /// <summary>RimLib's entry point: the game builds one instance of every Mod subclass at load.</summary>
    public class RimLibMod : Mod
    {
        public RimLibMod(ModContentPack content) : base(content)
        {
        }
    }
}
