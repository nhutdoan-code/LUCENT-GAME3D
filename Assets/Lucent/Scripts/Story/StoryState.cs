using System;
using System.Collections.Generic;

namespace Lucent
{
    /// <summary>Các trang trong sổ. Thứ tự này được lưu vào file, chỉ thêm vào cuối, không đổi chỗ.</summary>
    public enum NotebookPage { Dandelion = 0, Birch = 1, Spruce = 2, Pine = 3, Ring = 4, Linnea = 5, ForgetMeNot = 6, Clover = 7, Bilberry = 8, Fern = 9, Moss = 10, Sedge = 11, Siskin = 12, Bumblebee = 13, Butterfly = 14 }

    /// <summary>Một món đồ người chơi đã đặt xuống đất.</summary>
    [Serializable]
    public struct LaidThing
    {
        public int thing;
        public float x, z, yaw;
    }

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
        // Khách ghé thăm
        public float birdTrust;        // 0 là lạ, 1 là quen hẳn
        public int birdSeedGeneration; // đời cây mà con chim đã tha đi một hạt

        // Dấu hiệu ở nhà, xem HomeRules
        public int held;       // món đang cầm: 0 là không, 1..8 là đồ nhặt được, 9..16 là thứ được trả lại, 17..20 là cây giống
        public bool basketOut; // rổ cây giống đang nằm ngoài sân, không ở trên bàn
        public float basketX, basketZ, basketYaw;
        public int seedling;   // đang cầm cây con thứ mấy trong khay dâu
        public List<LaidThing> laid = new List<LaidThing>(); // những món đã đặt xuống đất
        public int[] onStone = new int[5]; // món nằm trong từng hõm đá, cùng cách đánh số
        public bool stoneDue;  // đã qua một đêm, chờ lúc người chơi không nhìn thì đổi
        public int onStool;    // chỉ để đọc bản lưu cũ: trước đây đồ được để trên ghế
        public int ledge;      // mỗi bit là một món đã bày trên bậu cửa sổ
        public int answer;     // rừng sắp đáp lại lần thả hạt: 0 không, 1 dấu chân, 2 hoa dương xỉ
        public int approach;   // dấu chân đã tới đâu, 0..5
        public bool fernNight; // đêm nào cũng có một bông hoa dương xỉ, tới khi được nhìn thấy
        public int homeSign;   // điều đang khác ở nhà, xem HomeSign
        public int signsShown; // đã có bao nhiêu lần đổi khác
        public bool ring;      // vòng mầm quanh ụ bồ công anh
        public bool toldGift, toldTracks;

        // Dòng suối trong sân
        public bool brook;     // đã chảy qua sân
        public bool brookDue;  // đêm nay mưa lớn, chờ lúc người chơi không nhìn
        public bool toldBrook, toldBank;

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
