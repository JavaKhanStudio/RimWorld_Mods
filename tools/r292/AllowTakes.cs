// r292: three looks of our Allow Tool rework's buttons, in the game's own Orders menu, for Simon to pick from. A sketch: the buttons do nothing.
//   tools/r292/icons.py && tools/picture.sh r292 tools/r292/AllowTakes.cs
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;

public class AllowTakes : PictureScene
{
    public override bool Interface => true;

    static string Here([CallerFilePath] string file = "") => Path.GetDirectoryName(file);

    static Texture2D Load(string name)
    {
        string file = Path.Combine(Here(), "..", "..", "_scratch", "r292", "takes", name + ".png");
        if (!File.Exists(file)) return null;
        var t = new Texture2D(2, 2, TextureFormat.ARGB32, false);
        t.LoadImage(File.ReadAllBytes(file));
        return t;
    }

    public class Sketch : Designator
    {
        readonly Texture2D under, mark;
        readonly bool pair;
        public override AcceptanceReport CanDesignateCell(IntVec3 loc) => false;

        public Sketch(char take, string name, string label)
        {
            defaultLabel = label;
            mark = Load(take + "_" + name);
            if (take != 'b') { icon = mark; return; }
            pair = name == "Similar";
            icon = under = pair ? ThingDefOf.WoodLog.uiIcon
                : ContentFinder<Texture2D>.Get("UI/Designators/" + name switch { "Haul" => "Haul", "Finish" => "Slaughter", "Harvest" => "Harvest", _ => "Mine" });
        }

        public override void DrawIcon(Rect rect, Material buttonMat, GizmoRenderParms parms)
        {
            if (under == null) { base.DrawIcon(rect, buttonMat, parms); return; }
            if (!pair)
            {
                base.DrawIcon(rect, buttonMat, parms);
                GUI.DrawTexture(new Rect(rect.xMax - 31f, rect.y + 4f, 27f, 27f), mark);
                return;
            }
            GUI.DrawTexture(new Rect(rect.x + 13f, rect.y + 14f, 28f, 28f), under);
            GUI.DrawTexture(new Rect(rect.x + 34f, rect.y + 25f, 28f, 28f), under);
            GUI.DrawTexture(rect.ContractedBy(7f), mark);
        }
    }

    public override async Task SceneAsync(Map map)
    {
        Clear(map);
        var orders = DefDatabase<DesignationCategoryDef>.GetNamed("Orders");
        List<Designator> all = orders.AllResolvedDesignators;
        int at = all.FindIndex(d => d is Designator_Forbid) + 1;
        Check("the menu has the game's Forbid", at > 0, $"{all.Count} orders");
        // Shortened for the picture: with every order the five wrap onto a second row, and the looks cannot be compared at a glance.
        var kept = new[] { "Designator_PlantsHarvest", "Designator_Mine", "Designator_Hunt", "Designator_Haul", "Designator_Unforbid", "Designator_Forbid" };
        List<Designator> whole = all.ToList();
        all.RemoveAll(d => !kept.Contains(d.GetType().Name));
        at = all.Count;
        Find.MainTabsRoot.SetCurrentTab(MainButtonDefOf.Architect, false);
        var window = (MainTabWindow_Architect)MainButtonDefOf.Architect.TabWindow;
        var tabs = HarmonyLib.Traverse.Create(window).Field("desPanelsCached").GetValue<List<ArchitectCategoryTab>>();
        window.selectedDesPanel = tabs.First(t => t.def == orders);
        foreach (char take in "abc")
        {
            var ours = new List<Designator> { new Sketch(take, "Haul", "Haul urgently"), new Sketch(take, "Similar", "Select similar"), new Sketch(take, "Finish", "Finish off"),
                new Sketch(take, "Harvest", "Harvest fully grown"), new Sketch(take, "Strip", "Strip mine") };
            all.InsertRange(at, ours);
            await Picture("take_" + take, map.Center, 14);
            all.RemoveRange(at, ours.Count);
        }
        all.Clear();
        all.AddRange(whole);
    }
}
