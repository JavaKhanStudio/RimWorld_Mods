// The picture tool's own test (r166), run by tests/picture/run.sh: a still, then a clip of a colonist who walks past the fire.
using Verse.AI;

public class Campfire : PictureScene
{
    public override async Task SceneAsync(Map map)
    {
        Clear(map);
        Put(ThingDefOf.Campfire, map.Center, map);
        await Picture("campfire", map.Center, 8);

        Pawn walker = Put(SteadyColonist(), map.Center + new IntVec3(-5, 0, -2), map);
        IntVec3 from = walker.Position;
        await Clip("walk", 60, f =>
        {
            if (f == 5) walker.jobs.StartJob(JobMaker.MakeJob(JobDefOf.Goto, from + new IntVec3(10, 0, 0)), JobCondition.InterruptForced);
        });
        Check("two seconds of clip are 120 ticks of walking", walker.Position.x - from.x is >= 2 and <= 10, walker.Position.x - from.x);
    }
}
