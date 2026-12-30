// r113, second round: takes of OUR gear tab and of the hall of names, drawn by the game itself on Mining world's gear. A sketch to choose from, not
// the mod: slots and places are written by hand here. Nothing of RPG Style Inventory is copied (no licence); the blueprint is our own, from the
// mech's upgrades tab (Mining world: Mechanitor, UpgradePanel.cs).
// tools/picture.sh r113 tools/r113/GearTakes.cs --mod ../RimWorld_MiningWorld
using System.Collections.Generic;
using RimWorld.Planet;

public class GearTakes : PictureScene
{
    public override bool Interface => true;

    static Thing Make(string name, QualityCategory quality, float health)
    {
        ThingDef def = ThingDef.Named(name);
        Thing thing = ThingMaker.MakeThing(def, def.MadeFromStuff ? GenStuff.DefaultStuffFor(def) : null);
        thing.TryGetComp<CompQuality>()?.SetQuality(quality, ArtGenerationContext.Colony);
        thing.HitPoints = Mathf.Max(1, (int)(thing.MaxHitPoints * health));
        return thing;
    }

    public override async Task SceneAsync(Map map)
    {
        Clear(map);
        Pawn pawn = Put(SteadyColonist(), map.Center, map);
        pawn.apparel.DestroyAll();
        pawn.equipment.DestroyAllEquipment();
        pawn.inventory.DestroyAll();
        var worn = new Dictionary<string, Thing>();
        void Wear(string slot, string def, QualityCategory q, float hp)
        {
            var piece = (Apparel)Make(def, q, hp);
            pawn.apparel.Wear(piece, false);
            worn[slot] = piece;
        }
        Wear("Skin", "Apparel_BasicShirt", QualityCategory.Poor, 1f);
        Wear("Legs", "Apparel_Pants", QualityCategory.Normal, 0.82f);
        Wear("Armor", "MiningWorld_DustScales", QualityCategory.Good, 0.64f);
        Wear("Over armor", "MiningWorld_DustCape", QualityCategory.Excellent, 0.46f);
        Wear("Charm", "MiningWorld_GemLeatherCharm", QualityCategory.Normal, 0.9f);
        Wear("Head", "MiningWorld_SkullMask", QualityCategory.Normal, 1f);
        var gun = (ThingWithComps)Make("Gun_BoltActionRifle", QualityCategory.Good, 0.95f);
        pawn.equipment.AddEquipment(gun);
        worn["Weapon"] = gun;
        Thing meals = ThingMaker.MakeThing(ThingDefOf.MealSurvivalPack);
        meals.stackCount = 3;
        pawn.inventory.innerContainer.TryAdd(meals);
        Check("all seven pieces are on", pawn.apparel.WornApparelCount == 6 && pawn.equipment.Primary == gun, pawn.apparel.WornApparelCount);

        Find.Selector.ClearSelection();
        Find.Selector.Select(pawn, false);
        foreach (string take in new[] { "blueprint", "colours", "slots", "temple", "wall" })
        {
            Window window = take == "temple" || take == "wall" ? new HallTake(take == "temple") : new GearTake(pawn, worn, take);
            Find.WindowStack.Add(window);
            await Picture(take, map.Center, 12, 1.5f);
            window.Close(false);
        }
    }
}

static class Pen
{
    public static readonly Color Lines = new Color32(118, 168, 208, 255), Full = new Color32(32, 44, 54, 255), Empty = new Color32(25, 29, 33, 255),
        Edge = new Color32(62, 70, 78, 255), Grey = new Color32(160, 164, 168, 255);

    public static void Text(Rect at, string text, GameFont font, Color color, TextAnchor anchor = TextAnchor.UpperLeft)
    {
        Verse.Text.Font = font;
        Verse.Text.Anchor = anchor;
        GUI.color = color;
        Widgets.Label(at, text);
        GUI.color = Color.white;
        Verse.Text.Anchor = TextAnchor.UpperLeft;
        Verse.Text.Font = GameFont.Small;
    }
}

public class GearTake : Window
{
    readonly Pawn pawn;
    readonly Dictionary<string, Thing> worn;
    readonly string take;
    Texture2D lines, colours;
    static readonly string[] Left = { "Head", "Charm", "Skin", "Weapon" }, Right = { "Over armor", "Armor", "Belt", "Legs" };
    // Where each is worn, on the picture of the wearer: 0 to 1 from the top left.
    static readonly Dictionary<string, Vector2> On = new Dictionary<string, Vector2>
    {
        ["Head"] = new Vector2(.47f, .27f), ["Charm"] = new Vector2(.46f, .53f), ["Skin"] = new Vector2(.44f, .64f), ["Weapon"] = new Vector2(.30f, .72f),
        ["Over armor"] = new Vector2(.68f, .56f), ["Armor"] = new Vector2(.56f, .63f), ["Belt"] = new Vector2(.55f, .76f), ["Legs"] = new Vector2(.55f, .86f)
    };

    public GearTake(Pawn pawn, Dictionary<string, Thing> worn, string take)
    {
        (this.pawn, this.worn, this.take) = (pawn, worn, take);
        doCloseX = true;
        preventCameraMotion = false;
        soundAppear = null;
    }

    protected override float Margin => 0f;
    public override Vector2 InitialSize => take == "slots" ? new Vector2(480f, 530f) : new Vector2(630f, 530f);
    protected override void SetInitialSizeAndPosition() => windowRect = new Rect(0f, UI.screenHeight - 35f - 165f - 30f - InitialSize.y, InitialSize.x, InitialSize.y);

    public override void DoWindowContents(Rect all)
    {
        if (colours == null && Event.current.type == EventType.Repaint) Draw();
        Pen.Text(new Rect(16f, 10f, 300f, 34f), pawn.LabelShortCap, GameFont.Medium, Color.white);
        if (take == "slots") Slots(all); else Sheet(all);
    }

    void Grid(Rect at)
    {
        GUI.color = new Color(Pen.Lines.r, Pen.Lines.g, Pen.Lines.b, 0.06f);
        for (float x = at.x; x <= at.xMax; x += 20f) GUI.DrawTexture(new Rect(x, at.y, 1f, at.height), BaseContent.WhiteTex);
        for (float y = at.y; y <= at.yMax; y += 20f) GUI.DrawTexture(new Rect(at.x, y, at.width, 1f), BaseContent.WhiteTex);
        GUI.color = Color.white;
    }

    void Sheet(Rect all)
    {
        Grid(new Rect(5f, 45f, 620f, 380f));
        var middle = new Rect(190f, 105f, 250f, 250f);
        if (colours != null) GUI.DrawTexture(middle, take == "blueprint" ? lines : colours);
        for (int side = 0; side < 2; side++)
            for (int i = 0; i < 4; i++)
            {
                string slot = (side == 0 ? Left : Right)[i];
                var box = new Rect(side == 0 ? 12f : all.width - 197f, 50f + i * 93f, 185f, 86f);
                worn.TryGetValue(slot, out Thing thing);
                if (thing != null)
                {
                    Vector2 to = middle.position + On[slot] * middle.width;
                    Widgets.DrawLine(new Vector2(side == 0 ? box.xMax : box.x, box.center.y), to, Pen.Lines, 1f);
                    Widgets.DrawBoxSolid(new Rect(to.x - 2f, to.y - 2f, 5f, 5f), Pen.Lines);
                }
                Box(box, slot, thing);
            }
        Stats(new Rect(12f, 428f, all.width - 24f, 28f));
        Carried(new Rect(12f, 462f, all.width - 24f, 58f));
    }

    void Box(Rect box, string slot, Thing thing)
    {
        Widgets.DrawBoxSolidWithOutline(box, thing != null ? Pen.Full : Pen.Empty, thing != null ? Pen.Lines : Pen.Edge);
        Pen.Text(new Rect(box.x + 7f, box.y + 2f, 120f, 18f), slot, GameFont.Tiny, Pen.Grey);
        if (thing == null) { Pen.Text(box, "nothing", GameFont.Small, Pen.Edge, TextAnchor.MiddleCenter); return; }
        Widgets.ThingIcon(new Rect(box.x + 5f, box.y + 20f, 42f, 42f), thing);
        Pen.Text(new Rect(box.x + 52f, box.y + 18f, box.width - 56f, 22f), thing.def.LabelCap.ToString().Truncate(box.width - 56f), GameFont.Small, Color.white);
        string quality = thing.TryGetQuality(out QualityCategory q) ? q.GetLabel() + ", " : "";
        Pen.Text(new Rect(box.x + 52f, box.y + 39f, box.width - 54f, 18f), quality + thing.GetStatValue(StatDefOf.Mass).ToString("0.##") + " kg", GameFont.Tiny, Pen.Grey);
        Condition(new Rect(box.x + 7f, box.yMax - 14f, box.width - 62f, 6f), thing);
        GUI.DrawTexture(new Rect(box.xMax - 46f, box.yMax - 23f, 18f, 18f), TexButton.Drop);
        GUI.DrawTexture(new Rect(box.xMax - 24f, box.yMax - 23f, 18f, 18f), TexButton.Info);
    }

    static void Condition(Rect at, Thing thing)
    {
        float left = thing.HitPoints / (float)thing.MaxHitPoints;
        Widgets.DrawBoxSolid(at, new Color(0f, 0f, 0f, .5f));
        Widgets.DrawBoxSolid(new Rect(at.x, at.y, at.width * left, at.height), left > .5f ? new Color32(110, 160, 110, 255) : new Color32(200, 140, 70, 255));
    }

    void Stats(Rect at)
    {
        FloatRange warm = pawn.ComfortableTemperatureRange();
        string[] says = { MassUtility.GearAndInventoryMass(pawn).ToString("0.#") + " / " + MassUtility.Capacity(pawn).ToString("0") + " kg", warm.min.ToStringTemperature("F0") + " to " + warm.max.ToStringTemperature("F0"),
            "Sharp " + Armor(StatDefOf.ArmorRating_Sharp), "Blunt " + Armor(StatDefOf.ArmorRating_Blunt), "Heat " + Armor(StatDefOf.ArmorRating_Heat) };
        Widgets.DrawBoxSolidWithOutline(at, Pen.Full, Pen.Edge);
        for (int i = 0; i < says.Length; i++)
            Pen.Text(new Rect(at.x + i * at.width / says.Length, at.y, at.width / says.Length, at.height), says[i], take == "slots" ? GameFont.Tiny : GameFont.Small, Color.white, TextAnchor.MiddleCenter);
    }

    string Armor(StatDef stat)
    {
        // The game's own sum: over the body, what each part's coverage lets through.
        float each = Mathf.Clamp01(pawn.GetStatValue(stat) / 2f), sum = 0f;
        foreach (BodyPartRecord part in pawn.RaceProps.body.AllParts)
        {
            float through = 1f - each;
            foreach (Apparel a in pawn.apparel.WornApparel)
                if (a.def.apparel.CoversBodyPart(part)) through *= 1f - Mathf.Clamp01(a.GetStatValue(stat) / 2f);
            sum += part.coverageAbs * (1f - through);
        }
        return Mathf.Clamp(sum * 2f, 0f, 2f).ToStringPercent();
    }

    void Carried(Rect at)
    {
        Pen.Text(new Rect(at.x, at.y, 100f, 18f), "Carried", GameFont.Tiny, Pen.Grey);
        int i = 0;
        foreach (Thing thing in pawn.inventory.innerContainer)
        {
            var slot = new Rect(at.x + 60f + 46f * i++, at.y, 42f, 42f);
            Widgets.DrawBoxSolidWithOutline(slot, Pen.Full, Pen.Edge);
            Widgets.ThingIcon(slot.ContractedBy(4f), thing);
            Pen.Text(slot.ContractedBy(2f), "x" + thing.stackCount, GameFont.Tiny, Color.white, TextAnchor.LowerRight);
        }
    }

    void Slots(Rect all)
    {
        if (colours != null) GUI.DrawTexture(new Rect(95f, 55f, 290f, 290f), colours);
        for (int side = 0; side < 2; side++)
            for (int i = 0; i < 4; i++)
            {
                string slot = (side == 0 ? Left : Right)[i];
                var box = new Rect(side == 0 ? 14f : all.width - 86f, 48f + i * 78f, 72f, 72f);
                worn.TryGetValue(slot, out Thing thing);
                Color edge = thing == null ? Pen.Edge : thing.TryGetQuality(out QualityCategory q) ? Quality(q) : Pen.Grey;
                Widgets.DrawBoxSolidWithOutline(box, thing != null ? Pen.Full : Pen.Empty, edge, slot == "Over armor" ? 3 : 2);
                if (thing == null) { Pen.Text(box, slot, GameFont.Tiny, Pen.Edge, TextAnchor.MiddleCenter); continue; }
                Widgets.ThingIcon(box.ContractedBy(8f), thing);
                Condition(new Rect(box.x + 5f, box.yMax - 9f, box.width - 10f, 4f), thing);
            }
        // The piece the mouse is on: here, the cape.
        Thing on = worn["Over armor"];
        var card = new Rect(14f, 366f, all.width - 28f, 66f);
        Widgets.DrawBoxSolidWithOutline(card, Pen.Full, Quality(QualityCategory.Excellent));
        Widgets.ThingIcon(new Rect(card.x + 6f, card.y + 8f, 50f, 50f), on);
        Pen.Text(new Rect(card.x + 64f, card.y + 6f, 300f, 24f), on.def.LabelCap, GameFont.Small, Color.white);
        Pen.Text(new Rect(card.x + 64f, card.y + 28f, 300f, 34f), "excellent, 46% left, " + on.GetStatValue(StatDefOf.Mass).ToString("0.##") + " kg\nworn over armor", GameFont.Tiny, Pen.Grey);
        GUI.DrawTexture(new Rect(card.xMax - 58f, card.y + 21f, 24f, 24f), TexButton.Drop);
        GUI.DrawTexture(new Rect(card.xMax - 30f, card.y + 21f, 24f, 24f), TexButton.Info);
        Stats(new Rect(14f, 438f, all.width - 28f, 28f));
        Carried(new Rect(14f, 474f, all.width - 28f, 46f));
    }

    static Color Quality(QualityCategory q) => q switch
    {
        QualityCategory.Awful => new Color32(150, 80, 70, 255), QualityCategory.Poor => new Color32(150, 120, 90, 255), QualityCategory.Normal => new Color32(170, 175, 180, 255),
        QualityCategory.Good => new Color32(100, 180, 100, 255), QualityCategory.Excellent => new Color32(90, 140, 220, 255), QualityCategory.Masterwork => new Color32(170, 100, 210, 255),
        _ => new Color32(230, 170, 60, 255)
    };

    // ---- the wearer's picture, and the same as lines (the mech tab's sums)
    const int Px = 580;

    void Draw()
    {
        Color32[] seen = Shot(1f);
        int reach = 8;
        for (int i = 0; i < seen.Length; i++)
            if (seen[i].a > 40) reach = Math.Max(reach, Math.Max(Math.Abs(i % Px - Px / 2), Math.Abs(i / Px - Px / 2)));
        seen = Shot(Px / 2f / reach / 1.04f);
        colours = Keep(seen);
        var alpha = seen.Select(c => c.a / 255f).ToArray();
        var light = seen.Select((c, i) => (c.r + c.g + c.b) / 765f * alpha[i]).ToArray();
        lines = Keep(seen.Select((c, i) => new Color32(118, 168, 208, (byte)Mathf.Clamp((Mathf.Clamp01((Slope(alpha, i) * 3f + Slope(light, i) * 2.4f) * Px / 330f) * 150f + alpha[i] * 16f) * 1.2f, 0f, 255f))).ToArray());
    }

    static float Slope(float[] of, int i)
    {
        int x = i % Px, y = i / Px;
        if (x == 0 || y == 0 || x == Px - 1 || y == Px - 1) return 0f;
        float across = (of[i + 1] - of[i - 1]) / 2f, up = (of[i + Px] - of[i - Px]) / 2f;
        return Mathf.Sqrt(across * across + up * up);
    }

    static Texture2D Keep(Color32[] picture)
    {
        var kept = new Texture2D(Px, Px, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
        kept.SetPixels32(picture);
        kept.Apply();
        return kept;
    }

    Color32[] Shot(float zoom)
    {
        RenderTexture before = RenderTexture.active, rt = RenderTexture.GetTemporary(Px, Px, 24, RenderTextureFormat.ARGB32);
        var read = new Texture2D(Px, Px, TextureFormat.RGBA32, false);
        try
        {
            RenderTexture.active = rt;
            GL.Clear(true, true, Color.clear);
            Find.PawnCacheRenderer.RenderPawn(pawn, rt, Vector3.zero, zoom, 0f, Rot4.South, portrait: true);
            RenderTexture.active = rt;
            read.ReadPixels(new Rect(0f, 0f, Px, Px), 0, 0, false);
            return read.GetPixels32();
        }
        finally
        {
            RenderTexture.active = before;
            RenderTexture.ReleaseTemporary(rt);
            UnityEngine.Object.Destroy(read);
        }
    }
}

public class HallTake : Window
{
    readonly bool temple;
    static readonly (string who, string what, string mark, Color32 color)[] Names =
    {
        ("Sandy", "RPG Style Inventory: gear shown in slots around the wearer", "S", new Color32(150, 70, 60, 255)),
        ("avilmask", "RPG Style Inventory Revamped: slots any mod can add", "av", new Color32(70, 110, 150, 255)),
        ("Andreas Pardeike", "Harmony: what lets a mod change the game", "AP", new Color32(120, 90, 150, 255)),
        ("SirRandoo", "ToolkitUtils, ToolkitRaids, ToolkitPolls", "SR", new Color32(70, 130, 90, 255)),
        ("hodlhodl", "Twitch Toolkit and Toolkit Core", "hh", new Color32(170, 120, 50, 255)),
        ("swemoney", "Channel Points for Twitch", "sw", new Color32(90, 100, 110, 255))
    };
    static readonly Color32 Marble = new Color32(196, 188, 170, 255), Shade = new Color32(150, 142, 124, 255), Dark = new Color32(66, 60, 52, 255), Night = new Color32(24, 23, 26, 255),
        Brass = new Color32(196, 160, 90, 255);

    public HallTake(bool temple) { this.temple = temple; doCloseX = true; soundAppear = null; }
    protected override float Margin => 0f;
    public override Vector2 InitialSize => new Vector2(860f, 620f);

    public override void DoWindowContents(Rect all)
    {
        Widgets.DrawBoxSolid(all.ContractedBy(1f), Night);
        if (temple) Temple(all); else Wall(all);
    }

    static void Mark(Rect at, string mark, Color32 color)
    {
        Widgets.DrawBoxSolidWithOutline(at, color, Brass, 2);
        Pen.Text(at, mark, GameFont.Medium, Color.white, TextAnchor.MiddleCenter);
    }

    static void Temple(Rect all)
    {
        float mid = all.width / 2f;
        for (int i = 0; i < 84; i++) Widgets.DrawBoxSolid(new Rect(mid - 4.6f * i - 6f, 20f + i, 9.2f * i + 12f, 1f), i < 78 ? Marble : Shade);
        for (int i = 0; i < 56; i++) Widgets.DrawBoxSolid(new Rect(mid - 4.6f * i, 39f + i, 9.2f * i, 1f), Shade);
        Pen.Text(new Rect(mid - 200f, 62f, 400f, 32f), "The hall of names", GameFont.Medium, Dark, TextAnchor.MiddleCenter);
        Widgets.DrawBoxSolid(new Rect(34f, 104f, all.width - 68f, 34f), Marble);
        Widgets.DrawBoxSolid(new Rect(34f, 134f, all.width - 68f, 4f), Shade);
        Pen.Text(new Rect(34f, 104f, all.width - 68f, 30f), "They built first. These mods stand on their work.", GameFont.Small, Dark, TextAnchor.MiddleCenter);
        for (int c = 0; c < 4; c++)
        {
            float x = 48f + c * (all.width - 96f - 44f) / 3f;
            Widgets.DrawBoxSolid(new Rect(x - 7f, 138f, 58f, 12f), Marble);
            Widgets.DrawBoxSolid(new Rect(x, 150f, 44f, 396f), Marble);
            for (int f = 0; f < 4; f++) Widgets.DrawBoxSolid(new Rect(x + 6f + f * 10f, 154f, 3f, 388f), Shade);
            Widgets.DrawBoxSolid(new Rect(x - 7f, 546f, 58f, 12f), Marble);
        }
        for (int s = 0; s < 3; s++) Widgets.DrawBoxSolid(new Rect(34f - 9f * s, 558f + 16f * s, all.width - 68f + 18f * s, 15f), s % 2 == 0 ? Marble : Shade);
        for (int i = 0; i < Names.Length; i++)
        {
            var (who, what, mark, color) = Names[i];
            float gap = (all.width - 96f - 44f) / 3f;
            var niche = new Rect(48f + 44f + 12f + i % 3 * gap, 158f + i / 3 * 194f, gap - 44f - 24f, 184f);
            Widgets.DrawBoxSolidWithOutline(niche, new Color32(40, 38, 40, 255), Dark);
            Mark(new Rect(niche.center.x - 28f, niche.y + 12f, 56f, 56f), mark, color);
            Pen.Text(new Rect(niche.x, niche.y + 74f, niche.width, 26f), who, GameFont.Small, Brass, TextAnchor.MiddleCenter);
            Pen.Text(new Rect(niche.x + 8f, niche.y + 100f, niche.width - 16f, 80f), what, GameFont.Small, Marble, TextAnchor.UpperCenter);
        }
    }

    static void Wall(Rect all)
    {
        Texture stone = TerrainDef.Named("TileSlate").DrawMatSingle.mainTexture;
        GUI.color = new Color(.55f, .55f, .58f);
        GUI.DrawTextureWithTexCoords(all.ContractedBy(1f), stone, new Rect(0f, 0f, 1f, .72f));
        GUI.color = Color.white;
        Pen.Text(new Rect(0f, 22f, all.width, 36f), "The hall of names", GameFont.Medium, Brass, TextAnchor.MiddleCenter);
        Pen.Text(new Rect(0f, 56f, all.width, 24f), "They built first. These mods stand on their work.", GameFont.Small, Marble, TextAnchor.MiddleCenter);
        for (int i = 0; i < Names.Length; i++)
        {
            var (who, what, mark, color) = Names[i];
            var plaque = new Rect(40f + i % 2 * 398f, 104f + i / 2 * 164f, 382f, 146f);
            Widgets.DrawBoxSolid(new Rect(plaque.x + 4f, plaque.y + 5f, plaque.width, plaque.height), new Color(0f, 0f, 0f, .4f));
            Widgets.DrawBoxSolidWithOutline(plaque, new Color32(92, 74, 42, 255), Brass, 2);
            foreach (Vector2 nail in new[] { new Vector2(8f, 8f), new Vector2(368f, 8f), new Vector2(8f, 132f), new Vector2(368f, 132f) }) Widgets.DrawBoxSolid(new Rect(plaque.position + nail, new Vector2(6f, 6f)), Brass);
            Mark(new Rect(plaque.x + 24f, plaque.y + 39f, 68f, 68f), mark, color);
            Pen.Text(new Rect(plaque.x + 110f, plaque.y + 30f, 255f, 32f), who, GameFont.Medium, new Color32(240, 214, 150, 255));
            Pen.Text(new Rect(plaque.x + 110f, plaque.y + 66f, 255f, 60f), what, GameFont.Small, Marble);
        }
    }
}
