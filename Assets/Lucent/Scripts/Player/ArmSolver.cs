using UnityEngine;

namespace Lucent
{
    /// <summary>Cánh tay đang ở tư thế nào. Tính cho tay trái, hệ trục thân người: x sang phải, y lên, z ra trước. Tay phải là ảnh gương.</summary>
    public struct ArmPose
    {
        public Vector3 shoulder, wrist;
        public Quaternion upper;   // cánh tay trên: z chỉ xuống khuỷu, y về phía bắp tay
        public Quaternion hand;    // bàn tay: z dọc ngón, y phía mu, x phía ngón cái
        public Vector3 fore;       // hướng cẳng tay
        public float flex;         // gập khuỷu
        public float pronation;    // dương là úp lòng bàn tay
        public float extension;    // dương là ngửa cổ tay về phía mu
        public float radial;       // dương là nghiêng về phía ngón cái
        public float raise;        // cánh tay trên giơ cao khỏi phương thẳng đứng
        public float gap;          // còn thiếu bao xa mới tới, 0 là tới
    }

    /// <summary>
    /// Tìm tư thế tay như người thật: xương dài cố định, khớp không vượt biên độ bình thường, chọn dáng đỡ gò bó nhất.
    /// Biên độ (độ): khuỷu 0-145, úp 80, ngửa 85, cổ tay ngửa 65 và gập 65, nghiêng phía ngón cái 20, phía ngón út 32.
    /// </summary>
    public static class ArmSolver
    {
        public const float Upper = 0.290f, Fore = 0.250f; // khớp với build_hands.py và LucentWool.shader
        private const float Deg = Mathf.Rad2Deg;
        private const float Full = (Upper + Fore) * 0.996f; // tay không bao giờ duỗi cứng đờ

        // Khuỷu tự nhiên chùng xuống, hơi ra sau và ra ngoài.
        private static readonly Vector3 ElbowRest = new Vector3(-0.42f, -0.62f, -0.66f);

        /// <summary>Dựng tư thế khi đã biết cổ tay, hướng bàn tay và góc xoay khuỷu quanh đường vai - cổ tay.</summary>
        public static ArmPose Build(Vector3 shoulder, Vector3 wrist, Quaternion hand, float swivel)
        {
            ArmPose a = new ArmPose { shoulder = shoulder, hand = hand };
            Vector3 d = wrist - shoulder;
            float far = Mathf.Max(d.magnitude, 0.001f);
            Vector3 dir = d / far;
            a.gap = Mathf.Max(0f, far - Full);
            far = Mathf.Clamp(far, 0.16f, Full);
            a.wrist = shoulder + dir * far;

            float foot = (Upper * Upper - Fore * Fore + far * far) / (2f * far);
            float off = Mathf.Sqrt(Mathf.Max(0f, Upper * Upper - foot * foot));
            Vector3 down = ElbowRest - dir * Vector3.Dot(ElbowRest, dir);
            down.Normalize();
            Vector3 side = Vector3.Cross(dir, down);
            float s = swivel / Deg;
            Vector3 elbow = shoulder + dir * foot + (down * Mathf.Cos(s) + side * Mathf.Sin(s)) * off;

            Vector3 upper = (elbow - shoulder) / Upper;
            a.fore = (a.wrist - elbow) / Fore;
            Vector3 n = Vector3.Cross(upper, a.fore);
            n.Normalize();
            a.upper = Quaternion.LookRotation(upper, Vector3.Cross(n, upper));
            a.flex = Mathf.Acos(Mathf.Clamp(Vector3.Dot(upper, a.fore), -1f, 1f)) * Deg;
            a.raise = Mathf.Acos(Mathf.Clamp(-upper.y, -1f, 1f)) * Deg;

            Vector3 f = Quaternion.Inverse(hand) * a.fore; // cẳng tay nhìn từ bàn tay
            a.extension = Mathf.Atan2(-f.y, f.z) * Deg;
            a.radial = Mathf.Atan2(-f.x, f.z) * Deg;
            Vector3 thumb = Swing(hand * Vector3.forward, a.fore, hand * Vector3.right);
            a.pronation = Mathf.Atan2(-Vector3.Dot(thumb, n), Vector3.Dot(thumb, Vector3.Cross(n, a.fore))) * Deg;
            return a;
        }

        // Xoay v theo phép xoay ngắn nhất đưa from về to.
        private static Vector3 Swing(Vector3 from, Vector3 to, Vector3 v)
        {
            Vector3 h = from + to;
            float m = Vector3.Dot(h, h);
            if (m < 1e-4f) return v;
            // Hai lần lấy đối xứng bằng một lần xoay
            v -= from * (2f * Vector3.Dot(v, from));
            return v - h * (2f * Vector3.Dot(v, h) / m);
        }

        private static float Over(float value, float low, float high)
        {
            float e = value < low ? low - value : value > high ? value - high : 0f;
            return e * e * 0.12f + e * 0.4f;
        }

        private static float Square(float v) { return v * v; }

        /// <summary>Tư thế gò bó chừng nào. Vượt biên độ khớp thì điểm phạt tăng rất nhanh.</summary>
        public static float Strain(ref ArmPose a, float swivel)
        {
            float cost = Square((a.extension - 12f) / 38f) + Square((a.radial + 4f) / 17f) + Square((a.pronation - 10f) / 55f)
                + Square(Mathf.Max(0f, a.raise - 25f) / 55f) + Square(swivel / 60f) * 0.45f + Square((a.flex - 70f) / 90f) * 0.3f;
            cost += Over(a.extension, -60f, 60f) + Over(a.radial, -30f, 18f) + Over(a.pronation, -82f, 78f) + Over(a.flex, 0f, 142f);
            // Khuỷu không cắm vào sườn và không bẻ quặt ra sau lưng.
            Vector3 upper = a.upper * Vector3.forward, elbow = a.shoulder + upper * Upper;
            cost += Mathf.Max(0f, elbow.x - a.shoulder.x - 0.03f) * 45f * (elbow.z < a.shoulder.z + 0.16f ? 1f : 0.35f);
            cost += Mathf.Max(0f, -upper.z - 0.75f) * 20f;
            return cost + a.gap * 200f;
        }

        /// <summary>Bàn tay có một điểm và một trục bị giữ chặt (quai bình, mép cầu hạt...), còn được xoay tự do quanh trục đó.</summary>
        public struct Hold
        {
            public Vector3 localPoint, localAxis; // trên bàn tay
            public Vector3 point, axis;           // chỗ cần tới

            /// <summary>Hướng bàn tay gần hướng cũ nhất mà vẫn giữ đúng trục.</summary>
            public Quaternion Keep(Quaternion with) { return Quaternion.FromToRotation(with * localAxis, axis) * with; }

            public ArmPose Pose(Vector3 shoulder, Quaternion from, float around, float swivel)
            {
                Quaternion hand = Quaternion.AngleAxis(around, axis) * from;
                return Build(shoulder, point - hand * localPoint, hand, swivel);
            }
        }

        /// <summary>Tìm hướng bàn tay và góc khuỷu đỡ gò bó nhất. fresh: dò cả vòng; không thì chỉ dò quanh chỗ cũ, nên tay đi liền mạch.</summary>
        public static float Search(ref Hold hold, Vector3 shoulder, ref Quaternion hand, ref float swivel, bool fresh)
        {
            Quaternion from = hold.Keep(hand);
            float best = float.MaxValue, bestA = 0f, bestS = swivel;
            if (fresh)
                for (float a = -180f; a < 180f; a += 20f)
                    for (float s = -75f; s <= 135f; s += 15f) Try(ref hold, shoulder, from, a, s, ref best, ref bestA, ref bestS);
            for (float step = fresh ? 10f : 6f; step > 0.6f; step *= 0.5f)
            {
                float a0 = bestA, s0 = bestS;
                for (int i = -1; i <= 1; i++)
                    for (int j = -1; j <= 1; j++) Try(ref hold, shoulder, from, a0 + i * step, Mathf.Clamp(s0 + j * step, -80f, 140f), ref best, ref bestA, ref bestS);
            }
            hand = Quaternion.AngleAxis(bestA, hold.axis) * from;
            swivel = bestS;
            return best;
        }

        private static void Try(ref Hold hold, Vector3 shoulder, Quaternion from, float a, float s, ref float best, ref float bestA, ref float bestS)
        {
            ArmPose p = hold.Pose(shoulder, from, a, s);
            float cost = Strain(ref p, s);
            if (cost >= best) return;
            best = cost;
            bestA = a;
            bestS = s;
        }
    }
}
