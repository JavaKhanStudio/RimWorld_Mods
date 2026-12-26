// Pictures of Mining world r108 and r283, taken again with the picture tool (r166): a hunter of the Blind Lake, its light, then someone
// held; and its clip, in which it strikes, holds, is hurt, lets go and sinks, then strikes again and pulls them under.
//   tools/picture.sh r166 tools/r166/Lake.cs --mod ../RimWorld_MiningWorld --expansions odyssey
using HarmonyLib;
using MiningWorld;

public class Lake : PictureScene
{
    const string Hunter = "FalseLamp";
    Map map;
    Pawn pawn;
    Building_Lurker lurker;

    public override async Task SceneAsync(Map surface)
    {
        map = Layers.Generate(surface, 6, kind: DefDatabase<CaveKindDef>.GetNamed("MiningWorld_BlindLake"));
        Current.Game.CurrentMap = map;
        foreach (Pawn p in Everybody(map)) p.Destroy();
        map.fogGrid.ClearAllFog();
        foreach (Building_Lurker l in map.listerThings.AllThings.OfType<Building_Lurker>().ToList()) l.Destroy();
        pawn = Put(SteadyColonist(), map.GetComponent<LayerInfo>().landingSpot, map);
        pawn.drafter.Drafted = true;

        lurker = (Building_Lurker)ThingMaker.MakeThing(ThingDef.Named("MiningWorld_" + Hunter));
        Check("a place for it by the shore", map.GetComponent<LakeBelow>().Surface(lurker), lurker.Position);
        Stand(GenRadial.RadialCellsAround(lurker.Position, lurker.Ways.reach - 0.2f, false)
            .First(c => c.InBounds(map) && c.Standable(map) && !c.GetTerrain(map).IsWater && GenSight.LineOfSight(c, lurker.Position, map)));
        Vector3 middle = (lurker.DrawPos + pawn.DrawPos) / 2f;
        await Picture("light", middle, 7);
        lurker.Strike(pawn);
        await Play(30);
        await Picture("held", middle, 7);
        Check("it holds them", lurker.Held == pawn, lurker.Held);
        lurker.Destroy();

        // In the most open of the deep water, with ground for the prey where it is wanted, and a lamp to see them by.
        IntVec3 mid = map.AllCells.Where(c => c.GetTerrain(map).defName == "MiningWorld_BlackDeep").MaxBy(c =>
            GenRadial.RadialCellsAround(c, 7f, true).Count(n => n.InBounds(map) && n.GetTerrain(map).IsWater && n.GetEdifice(map) == null));
        IntVec3 first = mid + new IntVec3(-3, 0, 4), second = mid + new IntVec3(1, 0, -5);
        foreach (IntVec3 cell in new[] { first, second })
        {
            cell.GetEdifice(map)?.Destroy();
            map.terrainGrid.SetTerrain(cell, TerrainDef.Named("MiningWorld_BlackShallows"));
        }
        foreach (int x in new[] { -7, 7 }) GenSpawn.Spawn(ThingDef.Named("MiningWorld_LostLamp"), mid + new IntVec3(x, 0, -2), map);
        Look(mid.ToVector3Shifted(), 7);
        Up(mid);
        Stand(first);
        Building_Lurker one = lurker;
        await Clip("hunter", 330, f =>
        {
            if (f == 20) one.Strike(pawn);
            if (f == 80) one.TakeDamage(new DamageInfo(DamageDefOf.Bullet, one.HurtToFree + 1f));
            if (f == 130) one.Sink(one.Ways.hurtHours);
            if (f == 180) { Up(mid); Stand(second); }
            if (f == 200) lurker.Strike(pawn);
            if (f == 250) AccessTools.Method(typeof(Building_Lurker), "PullUnder").Invoke(lurker, null);
        });
        Check("it pulled them under", !pawn.Spawned && !lurker.Spawned, "");
    }

    void Up(IntVec3 cell) => lurker = (Building_Lurker)GenSpawn.Spawn(ThingDef.Named("MiningWorld_" + Hunter), cell, map);

    void Stand(IntVec3 cell)
    {
        pawn.Position = cell;
        pawn.Notify_Teleported();
        pawn.stances.stunner.StopStun();
        pawn.Rotation = Rot4.South;
    }
}
