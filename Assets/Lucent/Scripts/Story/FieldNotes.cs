namespace Lucent
{
    /// <summary>
    /// "Tự thấy": mỗi loài có vài câu hỏi bút chì, chỉ được trả lời khi người chơi thật sự gặp đúng lúc, đúng chỗ.
    /// Thứ tự câu phải khớp với MORE trong Tools/Blender/build_notebook.py.
    /// </summary>
    public static class FieldNotes
    {
        /// <summary>Những gì người chơi đang thấy.</summary>
        public struct Sight
        {
            public float time;            // giờ trong ngày, xem DayCycle.TimeOfDay
            public int near;              // mỗi bit là một loài đang ở gần
            public int close;             // mỗi bit là một loài đang được nhìn sát
            public float growth;          // độ lớn của cây bồ công anh
            public bool ripe, fading;     // hạt đã chín, hạt đã bay
            public bool walking;          // đang đứng, không ngồi ngắm cây
            public bool beyondFence;
            public bool fourLeaf;
            public float ring, stream, bank; // khoảng cách tới giữa vòng hoa, tới suối, tới lối thú và bờ suối
            public bool sproutSeen, tracksSeen, driftSeen;

            public bool Near(NotebookPage page) { return (near & (1 << (int)page)) != 0; }
            public bool Close(NotebookPage page) { return (close & (1 << (int)page)) != 0; }
            public bool IsNoon { get { return time > 0.25f && time < 0.47f; } }
            public bool IsEvening { get { return time > 0.56f && time < 0.76f; } }
            public bool IsNight { get { return time > 0.77f && time < 0.96f; } }
        }

        // Cùng thứ tự với NotebookPage. Trang vòng hoa chưa có tên thì không có gì để ghi thêm.
        private static readonly int[] Counts = { 3, 3, 2, 2, 0, 3, 2, 2, 2, 2, 2, 2 };

        public const int Pages = 12;

        public static int Count(NotebookPage page) { return Counts[(int)page]; }

        /// <summary>Điều đã xảy ra trong truyện thì ghi ngay, không cần đứng nhìn lại.</summary>
        public static bool IsRemembered(NotebookPage page, int slot, Sight s)
        {
            if (page == NotebookPage.Linnea) return slot == 1 && s.sproutSeen || slot == 2 && s.tracksSeen;
            return page == NotebookPage.ForgetMeNot && slot == 1 && s.driftSeen;
        }

        public static bool IsWitnessed(NotebookPage page, int slot, Sight s)
        {
            if (IsRemembered(page, slot, s)) return true;
            switch (page)
            {
                case NotebookPage.Dandelion:
                    if (!s.Near(page)) return false;
                    if (slot == 0) return s.IsNight && s.growth >= 4f && s.growth < 4.5f;
                    return slot == 1 ? s.ripe : s.fading;
                case NotebookPage.Birch:
                    if (slot == 1) return s.walking && s.ring < 7f;
                    return s.walking && s.Near(page) && (slot == 0 ? s.IsNight : s.IsNoon);
                case NotebookPage.Spruce:
                    return s.walking && s.Near(page) && (slot == 0 ? s.IsNoon : s.IsNight);
                case NotebookPage.Pine:
                    return s.walking && s.Near(page) && (slot == 0 ? s.IsEvening : s.IsNoon);
                case NotebookPage.Linnea:
                    return slot == 0 && s.walking && s.ring < 4f && s.IsEvening;
                case NotebookPage.ForgetMeNot:
                    return slot == 0 && s.Close(page);
                case NotebookPage.Clover:
                    return slot == 0 ? s.Near(page) && s.beyondFence : s.fourLeaf;
                case NotebookPage.Bilberry:
                    return slot == 0 ? s.Close(page) && !s.IsNight : s.Near(page) && s.IsNight;
                case NotebookPage.Fern:
                    return s.Near(page) && (slot == 0 ? s.stream < 7f : s.IsNight);
                case NotebookPage.Moss:
                    return s.walking && (slot == 0 ? s.ring > 1.6f && s.ring < 3.3f : s.stream < 4f);
                case NotebookPage.Sedge:
                    return s.walking && (slot == 0 ? s.IsNight && s.stream < 5f : s.bank < 1f && s.stream > 7f && s.stream < 13f);
                default:
                    return false;
            }
        }
    }
}
