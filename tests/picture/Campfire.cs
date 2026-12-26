// The picture tool's own test (r166), run by tests/picture/run.sh: a still, then a clip of a colonist who walks past the fire,
// then the game left to run by itself, and the same place with the game's buttons.
using Verse.AI;

public class Campfire : PictureScene
{
    bool buttons;
    public override bool Interface => buttons;

    public override async Task SceneAsync(Map map)
    {
        Clear(map);
        Put(ThingDefOf.Campfire, map.Center, map);
        await Picture("campfire", map.Center, 8);

        Pawn walker = Put(SteadyColonist(), map.Center + new IntVec3(-5, 0, -2), map);
        IntVec3 from = walker.Position;
        float furthest = 0f; // from where they are to where they are drawn (r261)
        int ten = 0, turned = 0;
        await Clip("walk", 120, f =>
        {
            if (f == 5) walker.jobs.StartJob(JobMaker.MakeJob(JobDefOf.Goto, from + new IntVec3(10, 0, 0)), JobCondition.InterruptForced);
            Vector3 off = walker.DrawPos - walker.Position.ToVector3Shifted();
            furthest = Math.Max(furthest, Math.Max(Math.Abs(off.x), Math.Abs(off.z))); // by axis: a step may be diagonal
            if (walker.Rotation == Rot4.East) turned++;
            if (ten == 0 && walker.Position.x - from.x == 10) ten = f;
        });
        Check("the clip's ticks walk them 10 cells, at a walker's speed", ten is >= 50 and <= 119, $"there at frame {ten}");
        Check("in every frame of the clip the walker is drawn within a cell of where they are", furthest is > 0.3f and < 1.05f, $"at most {furthest:0.00} cells off");
        Check("they face where they walk", turned >= 40, $"east in {turned} frames");

        int tick = Find.TickManager.TicksGame;
        await Run(120);
        Check("Run(120) plays 120 ticks or a few more, then stops", Find.TickManager.TicksGame - tick is >= 120 and <= 130 && Find.TickManager.Paused, Find.TickManager.TicksGame - tick);
        buttons = true;
        await Picture("buttons", map.Center, 8);
    }
}
