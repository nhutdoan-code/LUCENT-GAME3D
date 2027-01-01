using System;
using System.Collections.Generic;

namespace Lucent
{
    /// <summary>Điều đang khác đi ở nhà sau mỗi chuyến vào rừng.</summary>
    public enum HomeSign { None = 0, FlowersLean = 1, StoolMoved = 2, LampOn = 3 }

    /// <summary>
    /// Luật của những chuyện lạ ở nhà. Không phụ thuộc Unity nên chạy thử riêng được.
    /// Thả hạt khi cây khỏe: đêm đó rừng đáp lại. Để đồ vào hõm đá: qua một đêm, hoặc lần sau mở game, có món đã bị đổi, có món biến mất.
    /// Bỏ chơi bao lâu cũng không mất gì.
    /// </summary>
    public static class HomeRules
    {
        public const int Items = 8;
        public const int LastApproach = 5;
        private const float HealthyFrom = 45f;

        public static bool IsGift(int thing) { return thing > Items && thing <= Items * 2; }

        /// <summary>Cây giống: 17 dâu tây, 18 khoai tây, 19 lý chua đen, 20 đậu Hà Lan (thứ tự theo GardenBeds.Crop).</summary>
        public static bool IsSeed(int thing) { return thing > Items * 2; }

        /// <summary>Số thứ tự của món, 0..7, dù là đồ để lại hay thứ được trả.</summary>
        public static int IndexOf(int thing) { return (thing - 1) % Items; }

        public static void Release(StoryState s, int rooted, float health)
        {
            // Cây héo thì rừng im lặng.
            if (health < HealthyFrom || !s.gateOpen) return;
            s.answer = rooted > 0 ? 1 : 2;
        }

        /// <summary>Đêm xuống: rừng đáp lại. Chỉ gọi khi người chơi không nhìn thấy chỗ sắp đổi.</summary>
        public static void Answer(StoryState s)
        {
            if (s.answer == 2) s.fernNight = true;
            else if (s.answer == 1)
            {
                if (s.approach < LastApproach)
                {
                    s.approach++;
                    // Dấu chân tới giữa vườn thì đêm đó cũng có hoa dương xỉ, để ai cũng có dịp gặp.
                    if (s.approach == 2) s.fernNight = true;
                }
                else NextSign(s);
            }
            s.answer = 0;
        }

        /// <summary>Người chơi vừa vào sâu trong rừng: ở nhà có một thứ đổi khác.</summary>
        public static void NextSign(StoryState s)
        {
            s.signsShown++;
            // Lần thứ tư là vòng mầm quanh ụ đất; nó ở lại luôn, các lần sau xoay vòng ba điều còn lại.
            if (s.signsShown == 4) { s.ring = true; s.homeSign = 0; return; }
            int turn = s.signsShown < 4 ? s.signsShown : s.signsShown - 1;
            s.homeSign = (turn - 1) % 3 + 1;
        }

        /// <summary>Có món nào người chơi để trên đá mà rừng chưa đụng tới không.</summary>
        public static bool HasOffering(StoryState s)
        {
            foreach (int thing in s.onStone) if (thing > 0 && !IsGift(thing)) return true;
            return false;
        }

        /// <summary>
        /// Rừng ghé tảng đá. Luôn có ít nhất một món được đổi lấy thứ khác; những món còn lại nửa được đổi, nửa mất hẳn.
        /// Thứ rừng đã trả thì nằm yên đó tới khi được cầm lên.
        /// </summary>
        public static void Swap(StoryState s, Random random)
        {
            s.stoneDue = false;
            List<int> left = new List<int>();
            for (int i = 0; i < s.onStone.Length; i++) if (s.onStone[i] > 0 && !IsGift(s.onStone[i])) left.Add(i);
            if (left.Count == 0) return;
            // Món chắc chắn được đổi: ưu tiên thứ chưa bày trên bậu cửa sổ, để bộ sưu tầm không giậm chân tại chỗ.
            List<int> fresh = left.FindAll(delegate(int i) { return (s.ledge & (1 << IndexOf(s.onStone[i]))) == 0; });
            List<int> from = fresh.Count > 0 ? fresh : left;
            int sure = from[random.Next(from.Count)];
            foreach (int i in left) s.onStone[i] = i == sure || random.Next(2) == 0 ? s.onStone[i] + Items : 0;
        }

        /// <summary>Bản lưu cũ để đồ trên ghế: chuyển sang hõm đá còn trống.</summary>
        public static void MoveFromStool(StoryState s)
        {
            if (s.onStone == null || s.onStone.Length != OfferingStone.Cups.Length) s.onStone = new int[OfferingStone.Cups.Length];
            if (s.onStool == 0) return;
            int free = Array.IndexOf(s.onStone, 0);
            if (free >= 0) s.onStone[free] = s.onStool;
            s.onStool = 0;
        }

        /// <summary>Đặt món quà đang cầm lên bậu cửa sổ.</summary>
        public static void PutOnLedge(StoryState s)
        {
            if (!IsGift(s.held)) return;
            s.ledge |= 1 << IndexOf(s.held);
            s.held = 0;
        }
    }
}
