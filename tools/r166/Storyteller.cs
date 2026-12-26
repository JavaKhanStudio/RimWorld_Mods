// Mining world r147's three pictures, taken again with the picture tool (r166): the storyteller page with each of ours picked.
//   tools/picture.sh r166 tools/r166/Storyteller.cs --mod ../RimWorld_MiningWorld --expansions odyssey
using HarmonyLib;

public class Storyteller : PictureScene
{
    public override bool AtMenu => true;

    public override async Task SceneAsync(Map _)
    {
        var choose = new Page_SelectScenario();
        Find.WindowStack.Add(choose);
        Traverse.Create(choose).Field("curScen").SetValue(DefDatabase<ScenarioDef>.GetNamed("MiningWorld_BorrowedMoney").scenario);
        choose.next = new Page_SelectStoryteller();
        if (Traverse.Create(choose).Method("CanDoNext").GetValue<bool>()) Traverse.Create(choose).Method("DoNext").GetValue();
        Check("the storyteller page opens", await Until(() => Find.WindowStack.WindowOfType<Page_SelectStoryteller>() != null, 20), "");
        foreach (string who in new[] { "Fiona", "Mabel", "Lucas" })
        {
            Traverse.Create(Find.WindowStack.WindowOfType<Page_SelectStoryteller>()).Field("storyteller").SetValue(DefDatabase<StorytellerDef>.GetNamed("MiningWorld_" + who));
            await Picture(who);
        }
    }
}
