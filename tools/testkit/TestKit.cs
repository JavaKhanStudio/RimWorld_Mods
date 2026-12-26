// The C# part of the shared test kit (r165), compiled into each test by TestKit.props; kit.sh runs the game and reads the log.
// A test is one class:   public class MyTest : GameTest { public override async Task ChecksAsync(Map map) { Check("...", true, seen); } }
// Its [HarmonyPatch] classes are applied, and Kit's methods are in scope by their bare names.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading.Tasks;
using HarmonyLib;
using RimWorld;
using Verse;

namespace TestKit
{
    /// <summary>What the kit keeps from happening by chance. A test that studies one of them says no to it: see GameTest.Holds.</summary>
    [Flags]
    public enum Hold
    {
        None = 0,
        /// <summary>The sky stays as it is, clear on the first map. Rain sets a powered bench without a roof on fire (Mining world r202).</summary>
        Weather = 1,
        /// <summary>No wild animal comes, and those of the first map are taken away.</summary>
        Animals = 2,
        /// <summary>No raid, illness or other incident of the storyteller's.</summary>
        Storyteller = 4,
        All = Weather | Animals | Storyteller,
    }

    public abstract class GameTest
    {
        /// <summary>The [name] of its lines in the log; run.sh says it too (kit_tag) if it is not the .csproj's name.</summary>
        public virtual string Tag => GetType().Assembly.GetName().Name;
        /// <summary>To study the weather: Hold.All &amp; ~Hold.Weather. In the middle of a test: Kit.Held, Kit.HeldOn.</summary>
        public virtual Hold Holds => Hold.All;
        /// <summary>True keeps the game at its main menu, for a test of the pages before a game: ChecksAsync gets no map (r166).</summary>
        public virtual bool AtMenu => false;
        /// <summary>The checks, on the main thread, paused: time passes only in Play.</summary>
        public abstract Task ChecksAsync(Map map);
    }

    public static class Kit
    {
        static Hold held;
        static int ok, failed;
        internal static bool Started, Finished;
        public static string Tag { get; private set; } = typeof(Kit).Assembly.GetName().Name;

        /// <summary>The holds in force. Can change during a test.</summary>
        public static Hold Held
        {
            get => held;
            set { held = value; DebugSettings.enableStoryteller = (value & Hold.Storyteller) == 0; }
        }

        /// <summary>The maps whose weather and animals are held: all of them unless a test says otherwise.</summary>
        public static Func<Map, bool> HeldOn = _ => true;

        internal static bool Holding(Hold what, Map map) => (held & what) != 0 && HeldOn(map);

        static GameTest test;

        /// <summary>The one test of this mod.</summary>
        internal static GameTest Test
        {
            get
            {
                if (test != null) return test;
                Type[] tests = typeof(Kit).Assembly.GetTypes().Where(t => t.IsSubclassOf(typeof(GameTest)) && !t.IsAbstract).ToArray();
                if (tests.Length != 1) throw new Exception($"one GameTest wanted in {typeof(Kit).Assembly.GetName().Name}, {tests.Length} found");
                return test = (GameTest)Activator.CreateInstance(tests[0]);
            }
        }

        internal static async Task RunAsync()
        {
            try
            {
                Tag = Test.Tag;
                Map map = Test.AtMenu ? null : Find.CurrentMap;
                Held = Test.Holds;
                if (map != null) { Find.TickManager.Pause(); Calm(map); }
                Say($"held: {Held}"); // a reader of the log sees what this test did not meet
                await Test.ChecksAsync(map);
            }
            catch (Exception e) { Check("no exception", false, e); }
            Say($"at tick {Current.Game?.tickManager?.TicksGame}");
            Say($"done: {ok} ok, {failed} failed");
            Finished = true;
            Root.Shutdown();
        }

        public static void Say(string line) => Log.Message($"[{Tag}] {line}");

        /// <summary>One line in the log: what is proved, and what was seen, said on a pass too.</summary>
        public static void Check(string what, bool pass, object seen)
        {
            if (pass) ok++; else failed++;
            Say($"{(pass ? "ok  " : "FAIL")} {what} ({seen?.ToString().Replace("\r", "").Replace("\n", " / ")})");
        }

        /// <summary>For what takes real time and no tick, such as a load. For anything the game does in ticks: Play.</summary>
        public static async Task<bool> Until(Func<bool> condition, int seconds)
        {
            for (int i = 0; i < seconds * 20 && !condition(); i++) await Task.Delay(50);
            return condition();
        }

        /// <summary>Plays the game until the condition holds, at most that many ticks: never real seconds, in which a busy machine plays few
        /// ticks (Mining world r149). No tick during a long event, as in the game; a frame goes by at least every 200 ms.</summary>
        public static async Task<bool> Play(Func<bool> until, int ticks)
        {
            Find.TickManager.Pause(); // the only ticks are those played here
            var frame = Stopwatch.StartNew();
            for (int i = 0; i < ticks && !until(); i++)
            {
                if (LongEventHandler.AnyEventNowOrWaiting && !await Until(() => !LongEventHandler.AnyEventNowOrWaiting, 90)) break;
                if (until()) break;
                Find.TickManager.DoSingleTick();
                if (frame.ElapsedMilliseconds > 200) { await Task.Delay(1); frame.Restart(); }
            }
            return until();
        }

        public static Task Play(int ticks) => Play(() => false, ticks);

        /// <summary>A map as the holds want it: a clear sky, no wild animal. Done on the first map; a map made later is the test's to calm.</summary>
        public static void Calm(Map map)
        {
            if (Holding(Hold.Weather, map)) map.weatherManager.curWeather = map.weatherManager.lastWeather = WeatherDefOf.Clear;
            if (Holding(Hold.Animals, map))
                foreach (Pawn p in Everybody(map).Where(p => p.Faction == null && p.IsAnimal)) p.Destroy();
        }

        /// <summary>Never AllPawnsSpawned: the game leaves out who sleeps, and a mechanoid of an ancient ruin woke and shot a crafter (Mining world r191).</summary>
        public static List<Pawn> Everybody(Map map) => map.listerThings.AllThings.OfType<Pawn>().ToList();

        /// <summary>Nobody left on the map, and bare open soil this far around its middle.</summary>
        public static void Clear(Map map, int radius = 13)
        {
            // Not Destroy() for a leader: the faction would hold a destroyed one, and its next raid logs an error.
            foreach (Pawn p in Everybody(map)) if (p.Faction?.leader == p) p.DeSpawn(); else p.Destroy();
            foreach (IntVec3 cell in CellRect.CenteredOn(map.Center, radius).ClipInsideMap(map))
            {
                foreach (Thing thing in cell.GetThingList(map).ToList()) if (thing.def.destroyable && !thing.Destroyed) thing.Destroy();
                map.roofGrid.SetRoof(cell, null);
                map.terrainGrid.SetTerrain(cell, TerrainDefOf.Soil);
            }
            map.roofCollapseBuffer.Clear();
        }

        /// <summary>A new thing on that cell: the player's if it can be somebody's, allowed, of its usual stuff if none is said.</summary>
        public static Thing Put(ThingDef def, IntVec3 at, Map map, int count = 1, ThingDef stuff = null)
        {
            Thing thing = ThingMaker.MakeThing(def, stuff ?? (def.MadeFromStuff ? GenStuff.DefaultStuffFor(def) : null));
            thing.stackCount = count;
            if (def.CanHaveFaction) thing.SetFactionDirect(Faction.OfPlayer);
            thing = Put(thing, at, map);
            thing.SetForbidden(false, false);
            return thing;
        }

        public static T Put<T>(T thing, IntVec3 at, Map map) where T : Thing => (T)GenSpawn.Spawn(thing, at, map);

        /// <summary>A colonist whose work does not depend on the draw (Mining world r173), able to do these kinds of work: 30 years old, no
        /// wound, illness, trait or xenotype, every skill at 10, rested and fed. Not on a map yet: Put. A test that studies who chance
        /// brings makes its own with PawnGenerator.
        /// Ask for the work type, not a WorkTags: who can do no skilled labor cannot mine either, has Mining 0 whatever Level is set, and
        /// works at the least speed, 10%: 5000 ticks for a rock.</summary>
        public static Pawn SteadyColonist(params WorkTypeDef[] able)
        {
            Pawn pawn;
            do
            {
                pawn = PawnGenerator.GeneratePawn(new PawnGenerationRequest(PawnKindDefOf.Colonist, Faction.OfPlayer, forceGenerateNewPawn: true, fixedBiologicalAge: 30f,
                    fixedChronologicalAge: 30f, forcedXenotype: ModsConfig.BiotechActive ? XenotypeDefOf.Baseliner : null));
                foreach (Trait trait in pawn.story.traits.allTraits.ToList()) pawn.story.traits.RemoveTrait(trait);
            }
            while (able.Any(work => pawn.WorkTypeIsDisabled(work)));
            foreach (Hediff hediff in pawn.health.hediffSet.hediffs.ToList()) if (pawn.health.hediffSet.hediffs.Contains(hediff)) pawn.health.RemoveHediff(hediff);
            foreach (SkillRecord skill in pawn.skills.skills) { skill.Level = 10; skill.passion = Passion.None; }
            Feed(pawn);
            return pawn;
        }

        /// <summary>Every need full. Again now and then in a test that plays for hours.</summary>
        public static void Feed(Pawn pawn) { foreach (Need need in pawn.needs.AllNeeds) need.CurLevel = need.MaxLevel; }

        /// <summary>Saves, loads that save and waits for it. Every Map, Thing and Pawn held from before is of the old game: find them again.</summary>
        public static async Task SaveAndLoad()
        {
            Game old = Current.Game;
            GameDataSaveLoader.SaveGame(Tag);
            GameDataSaveLoader.LoadGame(Tag);
            if (!await Until(() => Current.Game != old && Current.ProgramState == ProgramState.Playing && Find.CurrentMap != null && !LongEventHandler.AnyEventNowOrWaiting, 90))
                throw new Exception("the save did not load");
            Find.TickManager.Pause();
        }
    }

    public class KitMod : Mod
    {
        public KitMod(ModContentPack content) : base(content) => new Harmony(content.PackageId).PatchAll(typeof(KitMod).Assembly);
    }

    public class KitRunner : GameComponent
    {
        public KitRunner(Game game) { }

        public override void GameComponentUpdate()
        {
            if (Kit.Started || Find.CurrentMap == null || LongEventHandler.AnyEventNowOrWaiting) return;
            Kit.Started = true;
            _ = Kit.RunAsync(); // from the main thread: each await comes back to it
        }
    }

    [HarmonyPatch(typeof(Root_Entry), nameof(Root_Entry.Update))]
    static class MenuRunner
    {
        static void Postfix()
        {
            if (Kit.Started || !PlayDataLoader.Loaded || LongEventHandler.AnyEventNowOrWaiting || !Kit.Test.AtMenu) return;
            Kit.Started = true;
            _ = Kit.RunAsync();
        }
    }

    // The four prefixes below skip the game's own method on purpose.
    // -QuitAfterBoot (fixed in run-game.sh) shuts the game 180 frames after boot: held until the test is done.
    [HarmonyPatch(typeof(Root), nameof(Root.Shutdown))]
    static class HoldShutdown
    {
        static bool Prefix() => Kit.Finished;
    }

    // -quicktest (fixed in run-game.sh) would leave the menu.
    [HarmonyPatch(typeof(QuickStarter), nameof(QuickStarter.CheckQuickStart))]
    static class HoldQuickStart
    {
        static bool Prefix(ref bool __result) => !Kit.Test.AtMenu || (__result = false);
    }

    [HarmonyPatch(typeof(WeatherDecider), nameof(WeatherDecider.StartNextWeather))]
    static class HoldWeather
    {
        static bool Prefix(Map ___map) => !Kit.Holding(Hold.Weather, ___map);
    }

    [HarmonyPatch(typeof(WildAnimalSpawner), nameof(WildAnimalSpawner.WildAnimalSpawnerTick))]
    static class HoldAnimals
    {
        static bool Prefix(Map ___map) => !Kit.Holding(Hold.Animals, ___map);
    }
}
