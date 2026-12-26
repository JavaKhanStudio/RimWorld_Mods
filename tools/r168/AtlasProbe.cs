// r168: how long the static texture atlas takes in a headless start, part by part, and the same start without it (R168_SKIP=1).
using System;
using System.Diagnostics;
using System.Threading.Tasks;
using HarmonyLib;
using Verse;
using CoreTexture = Waylith.Rendering.Texture2D;

namespace AtlasProbe
{
    public class AtlasProbe : GameTest
    {
        internal static readonly bool Skip = Environment.GetEnvironmentVariable("R168_SKIP") == "1";
        internal static readonly Stopwatch All = new Stopwatch(), Pages = new Stopwatch(), Compress = new Stopwatch(), Load = new Stopwatch(), After = new Stopwatch();
        internal static double UntilNewGame;

        public override async Task ChecksAsync(Map map)
        {
            Say($"times: skip {(Skip ? 1 : 0)} bake {All.Elapsed.TotalSeconds:0.00} pages {Pages.Elapsed.TotalSeconds:0.00} compress {Compress.Elapsed.TotalSeconds:0.00} load {Load.Elapsed.TotalSeconds:0.00} then {UntilNewGame:0.00}");
            Check("deferred loading is closed", !CoreTexture.DeferringLoads, CoreTexture.DeferringLoads);
            await Play(250);
            Check("the map plays", Find.TickManager.TicksGame >= 250, Find.TickManager.TicksGame);
        }
    }

    [HarmonyPatch(typeof(GlobalTextureAtlasManager), nameof(GlobalTextureAtlasManager.BakeStaticAtlases))]
    static class TheBake
    {
        static bool Prefix()
        {
            AtlasProbe.All.Start();
            if (!AtlasProbe.Skip) return true;
            // The trial itself: only the end of the bake is kept, or every texture loaded later would stay without pixels.
            CoreTexture.EndDeferredLoading(_ => true);
            return false;
        }
        static void Postfix() { AtlasProbe.All.Stop(); AtlasProbe.After.Start(); }
    }

    [HarmonyPatch(typeof(StaticTextureAtlas), nameof(StaticTextureAtlas.Bake))]
    static class APage
    {
        static void Prefix() => AtlasProbe.Pages.Start();
        static void Postfix() => AtlasProbe.Pages.Stop();
    }

    [HarmonyPatch(typeof(GlobalTextureAtlasManager), "CompressAtlas")]
    static class ACompression
    {
        static void Prefix() => AtlasProbe.Compress.Start();
        static void Postfix() => AtlasProbe.Compress.Stop();
    }

    [HarmonyPatch(typeof(CoreTexture), nameof(CoreTexture.EndDeferredLoading))]
    static class TheLoads
    {
        static void Prefix() => AtlasProbe.Load.Start();
        static void Postfix() => AtlasProbe.Load.Stop();
    }

    [HarmonyPatch(typeof(Game), nameof(Game.InitNewGame))]
    static class TheNewGame
    {
        static void Prefix() => AtlasProbe.UntilNewGame = AtlasProbe.After.Elapsed.TotalSeconds;
    }
}
