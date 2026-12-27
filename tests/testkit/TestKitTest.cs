using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using HarmonyLib;
using RimWorld;
using Verse;
using Verse.AI;

namespace TestKitTest
{
    /// <summary>Every part of the shared test kit (tools/testkit, r165), used as a mod's test uses it.</summary>
    public class TestKitTest : GameTest
    {
        public override async Task ChecksAsync(Map map)
        {
            if (Environment.GetEnvironmentVariable("TESTKIT_CONTROL") == "1")
            {
                Check("a check that fails (--control)", false, "on purpose");
                Log.Error("an error line (--control)");
                Log.Warning("[RimLib] a warning of ours (--control)");
                LongEventHandler.QueueLongEvent(() => throw new Exception("in the middle of a test (--control)"), null, true, null);
                await Until(() => !LongEventHandler.AnyEventNowOrWaiting, 30);
                await Task.Delay(3000); // longer than run-game.sh takes to look at the log
                throw new Exception("on purpose (--control)");
            }

            // A story is not an error, whatever its words (r264): kit_read must stay green on it.
            Log.Message("[RimLib] past: Warner could not sleep. She warned them of an error, without exception.");
            Check("the first map is calm", map.weatherManager.curWeather == WeatherDefOf.Clear && !Everybody(map).Any(p => p.Faction == null && p.IsAnimal), map.weatherManager.curWeather);
            Check("the storyteller is held", !DebugSettings.enableStoryteller, Held);
            await Group("the holds", m => { Holds(m); return Task.CompletedTask; });

            Clear(map);
            Check("Clear leaves nobody", Everybody(map).Count == 0, Everybody(map).Count);
            CellRect bare = CellRect.CenteredOn(map.Center, 13);
            Check("and bare open soil", bare.All(c => c.GetTerrain(map) == TerrainDefOf.Soil && c.GetRoof(map) == null && !c.GetThingList(map).Any(t => t.def.destroyable)), bare);

            await Group("one in four", OneInFour);
            await Below();

            IntVec3 mid = map.Center;
            Thing steel = Put(ThingDefOf.Steel, mid + new IntVec3(5, 0, 5), map, 40), wall = Put(ThingDefOf.Wall, mid + new IntVec3(-5, 0, 5), map);
            Check("Put: a pile of 40, allowed", steel.Spawned && steel.stackCount == 40 && !steel.IsForbidden(Faction.OfPlayer), steel.LabelCap);
            Check("Put: a wall, the player's, of some stuff", wall.Faction == Faction.OfPlayer && wall.Stuff != null, wall.LabelCap);

            List<Pawn> steady = Enumerable.Range(0, 20).Select(_ => SteadyColonist(WorkTypeDefOf.Mining)).ToList();
            float[] speeds = steady.Select(p => p.GetStatValue(StatDefOf.MiningSpeed)).ToArray();
            Check("20 steady colonists mine at one speed", speeds.Max() - speeds.Min() < 0.001f && speeds[0] > 0.5f, $"{speeds.Min()} to {speeds.Max()}");
            Check("with no trait, no wound, and all able to mine", steady.All(p => p.story.traits.allTraits.Count == 0 && p.health.hediffSet.hediffs.Count == 0 && !p.WorkTypeIsDisabled(WorkTypeDefOf.Mining)), steady.Count);

            int start = Find.TickManager.TicksGame;
            await Play(500);
            Check("Play(500) plays 500 ticks", Find.TickManager.TicksGame - start == 500, Find.TickManager.TicksGame - start);
            await Task.Delay(500);
            Check("and none goes by outside it", Find.TickManager.TicksGame - start == 500, Find.TickManager.TicksGame - start);
            Check("Play stops at the tick its condition holds", await Play(() => Find.TickManager.TicksGame >= start + 700, 5000) && Find.TickManager.TicksGame == start + 700, Find.TickManager.TicksGame - start);
            Check("and says no when the time is up", !await Play(() => false, 10), Find.TickManager.TicksGame - start);

            Pawn miner = Put(steady[0], mid, map);
            Thing rock = Put(ThingDefOf.MineableSteel, mid + new IntVec3(3, 0, 0), map);
            map.designationManager.AddDesignation(new Designation(rock.Position, DesignationDefOf.Mine));
            miner.jobs.StartJob(JobMaker.MakeJob(JobDefOf.Mine, rock), JobCondition.InterruptForced);
            start = Find.TickManager.TicksGame;
            Check("a steady colonist mines a rock", await Play(() => rock.Destroyed, 5000), $"{Find.TickManager.TicksGame - start} ticks");

            string id = miner.ThingID;
            await SaveAndLoad();
            int at = Find.TickManager.TicksGame;
            await Task.Delay(500);
            Check("SaveAndLoad: the loaded game stays paused", Find.TickManager.TicksGame == at, Find.TickManager.TicksGame - at);
            Map loaded = Find.CurrentMap;
            Check("SaveAndLoad: another game, the same colonist", loaded != map && Everybody(loaded).Any(p => p.ThingID == id), id);
            Check("and the holds still hold", Ran<WeatherDecider>(loaded, Hold.All) == false && !DebugSettings.enableStoryteller, Held);
            await Group("the last colonist dies", LastColonist);
        }

        /// <summary>For --repeat (r260): the end of a repeated group, thrown through one more method, puts "TrySetException" in the stacks of the last lines.</summary>
        static async Task Below() => await Group("one below", m => { Check("a map to play on", m != null, m); return Task.CompletedTask; });

        /// <summary>The stranger in black is no incident of the storyteller's own clock: the death of the last colonist queues her (r262).</summary>
        static async Task LastColonist(Map map)
        {
            IncidentQueue queue = Find.Storyteller.incidentQueue;
            void KillTheOnlyOne()
            {
                Clear(map);
                queue.Clear();
                Put(SteadyColonist(), map.Center, map).Kill(null);
            }
            string Queued() => string.Join(", ", ((List<QueuedIncident>)AccessTools.Field(typeof(IncidentQueue), "queuedIncidents").GetValue(queue)).Select(q => q.FiringIncident.def.defName));

            Held = Hold.All & ~Hold.Storyteller;
            KillTheOnlyOne();
            Check("the storyteller let go: the last colonist dies, and the stranger in black is on her way", Queued() == "StrangerInBlackJoin", Queued());
            Held = Hold.All;
            KillTheOnlyOne();
            // An incident a test queues itself still comes.
            queue.Add(IncidentDefOf.TraderCaravanArrival, Find.TickManager.TicksGame + 5000, StorytellerUtility.DefaultParmsNow(IncidentDefOf.TraderCaravanArrival.category, map));
            string queued = Queued();
            await Play(1000);
            List<Pawn> here = Everybody(map);
            Check("held: nobody comes in 1000 ticks", here.Count == 0, string.Join(", ", here.Select(p => $"{p.LabelShort} ({p.kindDef.defName})")));
            Check("and what a test queues itself stays queued", Queued() == "TraderCaravanArrival", $"{queued}; 1000 ticks later {Queued()}");
        }

        static int played;

        /// <summary>For --repeat (r167): red one time in four, by chance, and each turn leaves a mess the next one must not find. Played once, as in
        /// a run without --repeat, it draws nothing.</summary>
        static async Task OneInFour(Map map)
        {
            bool repeated = Environment.GetEnvironmentVariable("TEST_GROUP") == "one in four";
            IntVec3 corner = map.Center + new IntVec3(9, 0, 9);
            string seed = Find.World.info.seedString;
            Check("the scene is fresh", !corner.GetThingList(map).Any(t => t.def == ThingDefOf.Gold) && Held == Hold.All, $"tick {Find.TickManager.TicksGame}, seed {seed}");
            Clear(map);
            Put(ThingDefOf.Gold, corner, map, 7);
            await Play(50);
            Held = repeated ? Hold.None : Held;
            float drawn = repeated ? Rand.Value : 1f;
            Say($"draw {++played}: {(drawn < 0.25f ? "red" : "green")}, seed {seed}");
            Check("the draw is green", drawn >= 0.25f, $"drew {drawn:0.000}");
            if (drawn < 0.25f) throw new Exception("on purpose, after a red draw");
            Check("the end of the group", true, "reached");
        }

        /// <summary>Each hold, and each way to say no to it. Seen by whether the game's own method ran: what the weather and the animals would have done is chance.</summary>
        static void Holds(Map map)
        {
            Check("the weather is held", !Ran<WeatherDecider>(map, Hold.All), "StartNextWeather did not run");
            Check("the animals are held", !Ran<WildAnimalSpawner>(map, Hold.All), "WildAnimalSpawnerTick did not run");
            Check("a test can say no to the weather's hold alone", Ran<WeatherDecider>(map, Hold.All & ~Hold.Weather) && !Ran<WildAnimalSpawner>(map, Hold.All & ~Hold.Weather), Hold.All & ~Hold.Weather);
            Check("or to the animals' alone", Ran<WildAnimalSpawner>(map, Hold.All & ~Hold.Animals) && !Ran<WeatherDecider>(map, Hold.All & ~Hold.Animals), Hold.All & ~Hold.Animals);
            Held = Hold.All & ~Hold.Storyteller;
            Check("or to the storyteller's", DebugSettings.enableStoryteller, Held);
            Held = Hold.All;
            HeldOn = m => m != map;
            Check("or to all of them on one map", Ran<WeatherDecider>(map, Hold.All) && Ran<WildAnimalSpawner>(map, Hold.All), "HeldOn");
            HeldOn = _ => true;
            Calm(map); // the weather and the animals that came while let go
        }

        /// <summary>Did the game's own method run, with these holds?</summary>
        static bool Ran<T>(Map map, Hold holds)
        {
            Hold before = Held;
            Held = holds;
            Seen.Ran = null;
            if (typeof(T) == typeof(WeatherDecider)) map.weatherDecider.StartNextWeather(); else map.wildAnimalSpawner.WildAnimalSpawnerTick();
            Held = before;
            return Seen.Ran ?? throw new Exception("the patch that looks did not run");
        }
    }

    [HarmonyPatch]
    static class Seen
    {
        public static bool? Ran;
        static IEnumerable<System.Reflection.MethodBase> TargetMethods() => new[]
        {
            AccessTools.Method(typeof(WeatherDecider), nameof(WeatherDecider.StartNextWeather)),
            AccessTools.Method(typeof(WildAnimalSpawner), nameof(WildAnimalSpawner.WildAnimalSpawnerTick)),
        };
        static void Postfix(bool __runOriginal) => Ran = __runOriginal;
    }
}
