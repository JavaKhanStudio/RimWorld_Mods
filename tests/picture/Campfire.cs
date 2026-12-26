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
        await Clip("walk", 60, f =>
        {
            if (f == 5) walker.jobs.StartJob(JobMaker.MakeJob(JobDefOf.Goto, from + new IntVec3(10, 0, 0)), JobCondition.InterruptForced);
        });
        Check("two seconds of clip are 120 ticks of walking", walker.Position.x - from.x is >= 2 and <= 10, walker.Position.x - from.x);

        int tick = Find.TickManager.TicksGame;
        await Run(120);
        Check("Run(120) plays 120 ticks or a few more, then stops", Find.TickManager.TicksGame - tick is >= 120 and <= 130 && Find.TickManager.Paused, Find.TickManager.TicksGame - tick);
        buttons = true;
        await Picture("buttons", map.Center, 8);
    }
}
