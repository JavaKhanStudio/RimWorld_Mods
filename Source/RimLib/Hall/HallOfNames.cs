using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Verse;

namespace RimLib
{
    /// <summary>
    /// The hall of names (r284): a temple with, in each niche, someone our loaded mods stand on. One hall for all of them,
    /// six names a page. Simon's pick on r113 (take 2A, tools/r113/GearTakes.cs).
    /// </summary>
    public class HallOfNames : Window
    {
        public const int PerPage = 6;

        static readonly Color Marble = new Color32(196, 188, 170, 255), Shade = new Color32(150, 142, 124, 255), Dark = new Color32(66, 60, 52, 255),
            Night = new Color32(24, 23, 26, 255), Niche = new Color32(40, 38, 40, 255), Brass = new Color32(196, 160, 90, 255);

        readonly List<HallPerson> people;
        readonly List<Texture2D> logos;
        int page;

        public HallOfNames() : this(HallPerson.From(DefDatabase<HallNameDef>.AllDefsListForReading)) { }

        public HallOfNames(List<HallPerson> people)
        {
            this.people = people;
            logos = people.Select(person => person.Logo).ToList();
            closeOnClickedOutside = true;
            absorbInputAroundWindow = true;
        }

        public int Pages => Mathf.Max(1, Mathf.CeilToInt(people.Count / (float)PerPage));

        public int Page
        {
            get => page;
            set => page = Mathf.Clamp(value, 0, Pages - 1);
        }

        /// <summary>Who stands in the niches of the open page.</summary>
        public IEnumerable<HallPerson> Shown => people.Skip(page * PerPage).Take(PerPage);

        protected override float Margin => 0f;
        public override Vector2 InitialSize => new Vector2(860f, 620f);

        public override void DoWindowContents(Rect all)
        {
            Widgets.DrawBoxSolid(all.ContractedBy(1f), Night);
            Building(all);
            float gap = (all.width - 140f) / 3f;
            int i = 0;
            foreach (HallPerson person in Shown)
            {
                InNiche(new Rect(104f + i % 3 * gap, 158f + i / 3 * 194f, gap - 68f, 184f), person, logos[page * PerPage + i]);
                i++;
            }
            if (Pages > 1) Turn(all);
            // Not doCloseX: the game draws that one before the contents, under our night.
            if (Widgets.CloseButtonFor(all)) Close();
        }

        static void Building(Rect all)
        {
            float mid = all.width / 2f;
            // The pediment, a row of pixels at a time: the game draws no triangle.
            for (int i = 0; i < 84; i++) Widgets.DrawBoxSolid(new Rect(mid - 4.6f * i - 6f, 20f + i, 9.2f * i + 12f, 1f), i < 78 ? Marble : Shade);
            for (int i = 0; i < 56; i++) Widgets.DrawBoxSolid(new Rect(mid - 4.6f * i, 39f + i, 9.2f * i, 1f), Shade);
            Write(new Rect(mid - 200f, 62f, 400f, 32f), "RimLib_HallOfNames".Translate(), GameFont.Medium, Dark);
            Widgets.DrawBoxSolid(new Rect(34f, 104f, all.width - 68f, 34f), Marble);
            Widgets.DrawBoxSolid(new Rect(34f, 134f, all.width - 68f, 4f), Shade);
            Write(new Rect(34f, 104f, all.width - 68f, 30f), "RimLib_HallOfNamesLine".Translate(), GameFont.Small, Dark);
            for (int c = 0; c < 4; c++)
            {
                float x = 48f + c * (all.width - 140f) / 3f;
                Widgets.DrawBoxSolid(new Rect(x - 7f, 138f, 58f, 12f), Marble);
                Widgets.DrawBoxSolid(new Rect(x, 150f, 44f, 396f), Marble);
                for (int f = 0; f < 4; f++) Widgets.DrawBoxSolid(new Rect(x + 6f + f * 10f, 154f, 3f, 388f), Shade);
                Widgets.DrawBoxSolid(new Rect(x - 7f, 546f, 58f, 12f), Marble);
            }
            for (int s = 0; s < 3; s++) Widgets.DrawBoxSolid(new Rect(34f - 9f * s, 558f + 16f * s, all.width - 68f + 18f * s, 15f), s % 2 == 0 ? Marble : Shade);
        }

        static void InNiche(Rect niche, HallPerson person, Texture2D logo)
        {
            Widgets.DrawBoxSolidWithOutline(niche, Niche, Mouse.IsOver(niche) ? Brass : Dark);
            var mark = new Rect(niche.center.x - 28f, niche.y + 12f, 56f, 56f);
            if (logo != null) GUI.DrawTexture(mark, logo, ScaleMode.ScaleToFit);
            else
            {
                Widgets.DrawBoxSolidWithOutline(mark, person.Color, Brass, 2);
                Write(mark, person.Letters, GameFont.Medium, Color.white);
            }
            Write(new Rect(niche.x, niche.y + 74f, niche.width, 26f), person.Name.Truncate(niche.width), GameFont.Small, Brass);
            var room = new Rect(niche.x + 8f, niche.y + 100f, niche.width - 16f, 80f);
            string what = person.Contributions;
            Text.Font = GameFont.Small;
            bool fits = Text.CalcHeight(what, room.width) <= room.height;
            // Smaller if it is long; what still does not fit is cut, and whole under the mouse.
            Text.Font = fits ? GameFont.Small : GameFont.Tiny;
            Write(room, fits ? what : what.TruncateHeight(room.width, room.height), Text.Font, Marble, TextAnchor.UpperCenter);
            TooltipHandler.TipRegion(niche, person.Details);
            if (person.Link != null && Widgets.ButtonInvisible(niche)) Application.OpenURL(person.Link);
        }

        void Turn(Rect all)
        {
            float mid = all.width / 2f;
            if (page > 0 && Widgets.ButtonText(new Rect(mid - 150f, 566f, 90f, 30f), "RimLib_HallBack".Translate())) Page--;
            Widgets.DrawBoxSolidWithOutline(new Rect(mid - 40f, 566f, 80f, 30f), Night, Brass);
            Write(new Rect(mid - 40f, 566f, 80f, 30f), $"{page + 1} / {Pages}", GameFont.Small, Marble);
            if (page < Pages - 1 && Widgets.ButtonText(new Rect(mid + 60f, 566f, 90f, 30f), "RimLib_HallNext".Translate())) Page++;
        }

        static void Write(Rect at, string text, GameFont font, Color color, TextAnchor anchor = TextAnchor.MiddleCenter)
        {
            Text.Font = font;
            Text.Anchor = anchor;
            GUI.color = color;
            Widgets.Label(at, text);
            GUI.color = Color.white;
            Text.Anchor = TextAnchor.UpperLeft;
            Text.Font = GameFont.Small;
        }
    }
}
