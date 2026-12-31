using System.Collections.Generic;
using HarmonyLib;
using RimWorld;
using Verse;

namespace RimLib.Patches
{
    /// <summary>
    /// The hall of names' button in the main menu (r284), under the game's own Credits. The game builds the menu's list inside
    /// MainMenuDrawer.DoMainMenuControls and hands it to DrawOptionListing: ours is added there, so the game lays it out and draws it
    /// like the others. The prefix never skips the original.
    /// </summary>
    [HarmonyPatch(typeof(OptionListingUtility), nameof(OptionListingUtility.DrawOptionListing))]
    public static class MainMenu_HallButton
    {
        public static void Prefix(List<ListableOption> optList)
        {
            if (Current.ProgramState != ProgramState.Entry) return;
            // The menu's other list, the web links, has no Credits.
            string credits = "Credits".Translate();
            int at = optList.FindIndex(option => option.label == credits);
            if (at < 0) return;
            optList.Insert(at + 1, new ListableOption("RimLib_HallOfNames".Translate(), () => Find.WindowStack.Add(new HallOfNames())));
        }
    }
}
