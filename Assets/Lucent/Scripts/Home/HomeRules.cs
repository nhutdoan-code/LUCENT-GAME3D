using System;

namespace Lucent
{
    /// <summary>Điều đang khác đi ở nhà sau mỗi chuyến vào rừng.</summary>
    public enum HomeSign { None = 0, FlowersLean = 1, StoolMoved = 2, LampOn = 3 }

    /// <summary>
    /// Luật của những chuyện lạ ở nhà. Không phụ thuộc Unity nên chạy thử riêng được.
    /// Thả hạt khi cây khỏe: đêm đó rừng đáp lại. Để đồ lên ghế: qua một đêm, hoặc lần sau mở game, nó đã bị đổi.
    /// Bỏ chơi bao lâu cũng không mất gì.
    /// </summary>
    public static class HomeRules
    {
        public const int Items = 8;
        public const int LastApproach = 5;
        private const float HealthyFrom = 45f;

        public static bool IsGift(int thing) { return thing > Items; }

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

        public static void Swap(StoryState s)
        {
            s.stoolDue = false;
            if (s.onStool > 0 && !IsGift(s.onStool)) s.onStool += Items;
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
