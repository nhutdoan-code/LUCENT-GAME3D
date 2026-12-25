using System;

namespace Lucent
{
    /// <summary>Các trang trong sổ. Thứ tự này được lưu vào file, chỉ thêm vào cuối, không đổi chỗ.</summary>
    public enum NotebookPage { Dandelion = 0, Birch = 1, Spruce = 2, Pine = 3, Ring = 4, Linnea = 5, ForgetMeNot = 6, Clover = 7, Bilberry = 8, Fern = 9, Moss = 10, Sedge = 11 }

    /// <summary>Phần truyện được lưu lại.</summary>
    [Serializable]
    public class StoryState
    {
        public bool seedsWaiting; // vài hạt đang lơ lửng trước cổng
        public bool gateOpen;
        public bool hasNotebook;

        // Chương 2
        public bool gladeOpen;    // sương đầu lối mòn đã loãng
        public bool seedsHome;    // chín hạt đã nằm giữa vòng hoa
        public bool linneaFound;
        public bool sproutSeen;

        // Chương 3
        public bool tracksSeen;   // đã thấy dấu chân trong trảng
        public bool mistLooped;   // đã đi thẳng vào sương và ra chỗ cũ
        public bool forgetMeNotFound;
        public bool driftSeen;    // đã thấy hạt trôi ngược dòng

        public int pages;         // mỗi bit là một trang đã hiện ra
        public long notes;        // mỗi loài 4 bit: những điều người chơi tự thấy, xem FieldNotes

        private const int NotesPerPage = 4;

        public static long NoteBit(NotebookPage page, int slot) { return 1L << ((int)page * NotesPerPage + slot); }

        public static long NotesOf(NotebookPage page) { return 15L << ((int)page * NotesPerPage); }

        public bool HasNote(NotebookPage page, int slot) { return (notes & NoteBit(page, slot)) != 0; }

        public bool HasPage(NotebookPage page) { return (pages & (1 << (int)page)) != 0; }

        /// <returns>true nếu trang này vừa mới hiện ra.</returns>
        public bool AddPage(NotebookPage page)
        {
            if (HasPage(page)) return false;
            pages |= 1 << (int)page;
            return true;
        }
    }
}
