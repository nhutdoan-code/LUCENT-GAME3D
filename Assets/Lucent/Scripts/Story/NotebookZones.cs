namespace Lucent
{
    /// <summary>
    /// Sổ chia theo vùng. Vị trí hình và chỗ ghi tên phải khớp với ZONES trong Tools/Blender/build_notebook.py.
    /// Vùng chưa mở thì chưa có trong sổ, và sổ không bao giờ nói còn thiếu mấy loài.
    /// </summary>
    public static class NotebookZones
    {
        public struct Card
        {
            public readonly NotebookPage page;
            public readonly float x, y;

            public Card(NotebookPage page, float x, float y)
            {
                this.page = page;
                this.x = x;
                this.y = y;
            }
        }

        public const int Home = 0, Glade = 1, Creek = 2, Guests = 3, Count = 4;

        public static readonly Card[][] Cards =
        {
            new[]
            {
                new Card(NotebookPage.Dandelion, 110f, 265f), new Card(NotebookPage.Clover, 110f, 590f), new Card(NotebookPage.Birch, 110f, 915f),
                new Card(NotebookPage.Spruce, 1100f, 150f), new Card(NotebookPage.Pine, 1100f, 560f)
            },
            new[]
            {
                new Card(NotebookPage.Linnea, 110f, 265f), new Card(NotebookPage.Bilberry, 110f, 590f), new Card(NotebookPage.Moss, 110f, 915f),
                new Card(NotebookPage.Fern, 1100f, 780f)
            },
            new[] { new Card(NotebookPage.ForgetMeNot, 110f, 330f), new Card(NotebookPage.Sedge, 110f, 760f) },
            new[]
            {
                new Card(NotebookPage.Siskin, 110f, 330f), new Card(NotebookPage.Bumblebee, 110f, 760f), new Card(NotebookPage.Butterfly, 1100f, 330f)
            }
        };

        public static bool IsOpen(int zone, StoryState state)
        {
            if (zone == Home) return true;
            if (zone == Glade) return state.gladeOpen;
            if (zone == Guests) return state.HasPage(NotebookPage.Siskin) || state.HasPage(NotebookPage.Bumblebee) || state.HasPage(NotebookPage.Butterfly);
            return state.tracksSeen || state.forgetMeNotFound;
        }
    }
}
