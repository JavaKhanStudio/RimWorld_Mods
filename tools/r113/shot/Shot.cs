// r113: RPG Style Inventory Revamped on RimWorld 1.7, in one run with no window shown: its Gear tab beside the game's own, on everyday gear, on
// Mining world's gear without and with a slot of ours (mod/Defs/Slots.xml), on an animal and a corpse; its settings; a click on Drop; its cost a draw.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using HarmonyLib;
using RimWorld;
using Sandy_Detailed_RPG_Inventory;
using UnityEngine;
using Verse;

namespace GearTabShot
{
    public class ShotMod : Mod
    {
        internal static bool done;
        internal static long ticks;
        internal static int calls;

        public ShotMod(ModContentPack content) : base(content) => new Harmony("javakhanstudio.geartabshot").PatchAll(typeof(ShotMod).Assembly);

        // Skips the original on purpose: -QuitAfterBoot would end the game before the pictures.
        [HarmonyPatch(typeof(Root), nameof(Root.Shutdown))]
        static class QuitWhenDone { static bool Prefix() => done; }

        [HarmonyPatch]
        static class Time
        {
            static IEnumerable<System.Reflection.MethodBase> TargetMethods() => new[] { typeof(ITab_Pawn_Gear), typeof(Sandy_Detailed_RPG_GearTab) }.Select(t => (System.Reflection.MethodBase)AccessTools.DeclaredMethod(t, "FillTab"));
            static void Prefix(out long __state) => __state = Stopwatch.GetTimestamp();
            static void Postfix(long __state) { ticks += Stopwatch.GetTimestamp() - __state; calls++; }
        }
    }

    public class Shot : GameComponent
    {
        static readonly string[] names = { "vanilla-everyday", "rpg-everyday", "rpg-simplified", "vanilla-mining", "rpg-mining", "rpg-mining-slots", "rpg-animal", "rpg-corpse", "rpg-settings" };
        int at = -1;
        float since;
        string file;
        Map map;
        Pawn everyday, mining, animal;
        Corpse corpse;
        InspectTabBase rpgTab;
        readonly InspectTabBase vanillaTab = new ITab_Pawn_Gear();

        public Shot(Game game) { }

        static bool Headless => GenCommandLine.CommandLineArgPassed("headless");
        static void Say(string text) => Log.Message("[gear-shot] " + text);

        public override void GameComponentUpdate()
        {
            if (ShotMod.done || Find.CurrentMap == null || LongEventHandler.AnyEventNowOrWaiting) return;
            try { Step(Time.realtimeSinceStartup); }
            catch (Exception e) { Log.Error("[gear-shot] stopped: " + e); End(); }
        }

        void Step(float now)
        {
            if (at < 0) { Prepare(); Next(0, now); return; }
            Find.TickManager.CurTimeSpeed = TimeSpeed.Paused;
            Find.LetterStack.LettersListForReading.ToList().ForEach(l => Find.LetterStack.RemoveLetter(l));
            if (file == null)
            {
                if (now - since < 2.5f) return;
                double ms = ShotMod.calls == 0 ? 0 : ShotMod.ticks * 1000.0 / Stopwatch.Frequency / ShotMod.calls;
                Say($"{names[at]}: {ShotMod.calls} draws of the tab, {ms:0.000} ms each");
                file = Path.Combine(GenFilePaths.SaveDataFolderPath, $"gear-{names[at]}.png");
                since = now;
                if (!Headless) ScreenCapture.CaptureScreenshot(file);
            }
            bool there = File.Exists(file);
            if (!there && !Headless && now - since < 15f) return;
            Say($"{names[at]}: {(there ? "picture written" : "no picture")}");
            Next(at + 1, now);
        }

        static Thing Make(string name, QualityCategory quality, float health = 1f)
        {
            ThingDef def = ThingDef.Named(name);
            Thing thing = ThingMaker.MakeThing(def, def.MadeFromStuff ? GenStuff.DefaultStuffFor(def) : null);
            thing.TryGetComp<CompQuality>()?.SetQuality(quality, ArtGenerationContext.Colony);
            thing.HitPoints = Mathf.Max(1, (int)(thing.MaxHitPoints * health));
            return thing;
        }

        Pawn Dressed(IntVec3 cell, params string[] apparel)
        {
            Pawn pawn = PawnGenerator.GeneratePawn(PawnKindDefOf.Colonist, Faction.OfPlayer);
            GenSpawn.Spawn(pawn, cell, map);
            pawn.apparel.DestroyAll();
            pawn.equipment.DestroyAllEquipment();
            pawn.inventory.DestroyAll();
            for (int i = 0; i < apparel.Length; i++) pawn.apparel.Wear((Apparel)Make(apparel[i], (QualityCategory)(1 + i % 6), 1f - 0.18f * (i % 5)), dropReplacedApparel: false);
            pawn.equipment.AddEquipment((ThingWithComps)Make("Gun_BoltActionRifle", QualityCategory.Good));
            Thing meals = ThingMaker.MakeThing(ThingDefOf.MealSurvivalPack);
            meals.stackCount = 3;
            pawn.inventory.innerContainer.TryAdd(meals);
            Say($"asked {apparel.Length}, wears {pawn.apparel.WornApparelCount}: {string.Join(", ", pawn.apparel.WornApparel.Select(a => a.def.defName))}");
            return pawn;
        }

        void Prepare()
        {
            map = Find.CurrentMap;
            IntVec3 Near(int r) => CellFinder.RandomClosewalkCellNear(map.Center, map, r);
            everyday = Dressed(Near(6), "Apparel_BasicShirt", "Apparel_Pants", "Apparel_FlakVest", "Apparel_Duster", "Apparel_SimpleHelmet", "Apparel_ShieldBelt");
            mining = Dressed(Near(6), "Apparel_BasicShirt", "Apparel_Pants", "MiningWorld_DustScales", "MiningWorld_DustCape", "MiningWorld_GemLeatherCharm", "MiningWorld_SkullMask");
            animal = PawnGenerator.GeneratePawn(PawnKindDef.Named("Muffalo"), Faction.OfPlayer);
            GenSpawn.Spawn(animal, Near(6), map);
            Thing steel = ThingMaker.MakeThing(ThingDefOf.Steel);
            steel.stackCount = 40;
            animal.inventory.innerContainer.TryAdd(steel);
            Pawn dead = Dressed(Near(6), "Apparel_BasicShirt", "Apparel_Pants", "Apparel_Duster");
            dead.Kill(null);
            corpse = dead.Corpse;
            foreach (ThingDef def in new[] { ThingDefOf.Human, animal.def, corpse.def })
                Say($"{def.defName}: gear tab is {def.inspectorTabsResolved?.OfType<ITab_Pawn_Gear>().FirstOrDefault()?.GetType().Name ?? "none"}");
            rpgTab = ThingDefOf.Human.inspectorTabsResolved.OfType<Sandy_Detailed_RPG_GearTab>().Single();
            // Which worn things of the loaded mods find no slot, with only its own slots.
            Ours(false);
            foreach (bool ours in new[] { false, true })
            {
                Ours(ours);
                List<ThingDef> none = Slots.dict.Where(p => p.Value == null).Select(p => p.Key).ToList();
                Say($"{(ours ? "with" : "without")} our two slots: {none.Count} of {Slots.dict.Count} apparel have none: {string.Join(", ", none.Select(d => d.defName))}");
            }
            Ours(false);
        }

        static List<ItemSlotDef> ourSlots;
        /// <summary>Our two slots, loaded from XML like any other mod's, taken out of the game's list or put back.</summary>
        static void Ours(bool there)
        {
            ourSlots = ourSlots ?? DefDatabase<ItemSlotDef>.AllDefsListForReading.Where(d => d.defName.StartsWith("MiningWorldSlot_")).ToList();
            if (ourSlots.Count != 2) throw new Exception("our two slots did not load from XML");
            foreach (ItemSlotDef slot in ourSlots)
            {
                bool now = DefDatabase<ItemSlotDef>.AllDefsListForReading.Contains(slot);
                if (there && !now) DefDatabase<ItemSlotDef>.Add(slot);
                if (!there && now) AccessTools.Method(typeof(DefDatabase<ItemSlotDef>), "Remove").Invoke(null, new object[] { slot });
            }
            Slots.MakePreps(false, true);
        }

        void Next(int next, float now)
        {
            at = next;
            file = null;
            since = now;
            if (at == names.Length) { Drop(); End(); return; }
            string name = names[at];
            Thing who = name.EndsWith("animal") ? animal : name.EndsWith("corpse") ? corpse : name.Contains("mining") ? mining : everyday;
            Ours(name == "rpg-mining-slots");
            ((Dictionary<ThingDef, bool>)AccessTools.Field(AccessTools.TypeByName("Sandy_Detailed_RPG_Inventory.Sandy_RPG_Settings"), "simplifiedView").GetValue(null))[ThingDefOf.Human] = name == "rpg-simplified";
            AccessTools.Field(typeof(Sandy_Detailed_RPG_GearTab), "cacheddef").SetValue(rpgTab, null);
            List<InspectTabBase> tabs = ThingDefOf.Human.inspectorTabsResolved;
            int i = tabs.FindIndex(t => t is ITab_Pawn_Gear);
            tabs[i] = name.StartsWith("vanilla") ? vanillaTab : rpgTab;
            Find.Selector.ClearSelection();
            Find.Selector.Select(who, false);
            Find.CameraDriver.SetRootPosAndSize(who.DrawPosHeld ?? who.DrawPos, 14f);
            InspectTabBase open = InspectPaneUtility.OpenTab(typeof(ITab_Pawn_Gear));
            Say($"{name}: opened {open?.GetType().Name ?? "nothing"}, size {(open == null ? default : (Vector2)AccessTools.Field(typeof(InspectTabBase), "size").GetValue(open))}");
            if (name == "rpg-settings") Find.WindowStack.Add(new Dialog_ModSettings(LoadedModManager.ModHandles.Single(m => m.GetType().Assembly == typeof(Slots).Assembly)));
            ShotMod.ticks = 0;
            ShotMod.calls = 0;
        }

        /// <summary>What its right-click Drop does, on a worn thing: the game's own order to take it off.</summary>
        void Drop()
        {
            Find.WindowStack.TryRemove(typeof(Dialog_ModSettings));
            AccessTools.Field(typeof(Sandy_Detailed_RPG_GearTab), "cachedPawn").SetValue(rpgTab, everyday);
            Apparel duster = everyday.apparel.WornApparel.First(a => a.def.defName == "Apparel_Duster");
            AccessTools.Method(typeof(Sandy_Detailed_RPG_GearTab), "InterfaceDrop").Invoke(rpgTab, new object[] { duster });
            Say($"drop: {(everyday.CurJobDef == JobDefOf.RemoveApparel && everyday.CurJob.targetA.Thing == duster ? "ok, the wearer takes it off" : "WRONG, job is " + everyday.CurJobDef)}");
        }

        void End()
        {
            Say("done");
            ShotMod.done = true;
            Root.Shutdown();
        }
    }
}
