using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using HarmonyLib;
using RimLib;
using RimWorld;
using Verse;

/// <summary>The hall of names (r284): its button in the main menu, and everybody in it once, six a page.</summary>
public class HallTest : PictureScene
{
    public override bool AtMenu => true;

    // The menu's list as the game draws it, after RimLib's prefix.
    static List<ListableOption> menu;

    [HarmonyPatch(typeof(OptionListingUtility), nameof(OptionListingUtility.DrawOptionListing))]
    static class SeeMenu
    {
        static void Postfix(List<ListableOption> optList)
        {
            if (optList.Any(option => option.label == "Credits".Translate())) menu = optList;
        }
    }

    public override async Task SceneAsync(Map _)
    {
        await Until(() => menu != null, 20);
        string[] labels = menu?.Select(option => option.label).ToArray() ?? new string[0];
        Check("the main menu has the hall's button once, under Credits",
            labels.Count(label => label == "The hall of names") == 1 && labels.ToList().IndexOf("The hall of names") == labels.ToList().IndexOf("Credits".Translate()) + 1, string.Join(" | ", labels));
        await Picture("menu");
        if (menu == null) return;

        menu.First(option => option.label == "The hall of names").action();
        var hall = Find.WindowStack.WindowOfType<HallOfNames>();
        Check("the button opens the hall", hall != null, hall);

        List<HallNameDef> defs = DefDatabase<HallNameDef>.AllDefsListForReading;
        var shown = new List<HallPerson>();
        for (int page = 0; page < hall.Pages; page++)
        {
            hall.Page = page;
            Check($"page {page + 1} holds one to six names", hall.Shown.Count() is > 0 and <= 6, string.Join(", ", hall.Shown.Select(person => person.Name)));
            shown.AddRange(hall.Shown);
            await Picture($"hall-{page + 1}", 1f);
        }
        string[] named = defs.Select(def => def.label.ToLower()).Distinct().OrderBy(name => name).ToArray();
        Check("everybody named by a loaded mod is there, once", shown.Select(person => person.Name.ToLower()).OrderBy(name => name).SequenceEqual(named), $"{defs.Count} defs, {shown.Count} niches");
        Check("every contribution is there", shown.Sum(person => person.Defs.Count) == defs.Count, shown.Sum(person => person.Defs.Count));
        Check("the names come from two mods or more", defs.Select(def => def.modContentPack).Distinct().Count() >= 2, string.Join(", ", defs.Select(def => def.modContentPack.Name).Distinct()));

        HallPerson both = shown.First(person => person.Name == "Ludeon Studios");
        Check("a person two mods name has both contributions, each with its mod", both.Defs.Count >= 2 && both.Defs.All(def => both.Contributions.Contains(def.description) && both.Details.Contains($"{def.description} ({def.modContentPack.Name})")), both.Details);
        HallPerson harmony = shown.First(person => person.Name == "Andreas Pardeike");
        Check("Harmony's logo is found", harmony.Logo != null && harmony.Logo != BaseContent.BadTex, harmony.Logo);

        HallNameDef[] seven = defs.GroupBy(def => def.label.ToLower()).Select(same => same.First()).Take(7).ToArray();
        var six = new HallOfNames(HallPerson.From(seven.Take(6)));
        Check("six names, one page", seven.Length == 7 && six.Pages == 1, six.Pages);
        var more = new HallOfNames(HallPerson.From(seven)) { Page = 1 };
        Check("a seventh opens a second page, alone on it", more.Pages == 2 && more.Shown.Single().Name == seven[6].label, string.Join(", ", more.Shown.Select(person => person.Name)));
        more.Page = 5;
        Check("no page after the last", more.Page == 1, more.Page);
    }
}
