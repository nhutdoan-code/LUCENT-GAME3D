using System;

namespace Lucent
{
    /// <summary>
    /// Dòng suối nhỏ chảy qua bên phải sân, nhánh tràn ra từ suối trong rừng: vào từ mép rừng ngoài cổng (z lớn),
    /// chui dưới rào trước, qua sân, ra dưới rào phải (z nhỏ). Không phụ thuộc Unity. Đơn vị: mét, giây, lít.
    /// Phải khớp với LucentBrook.hlsl và build_brook.py.
    /// </summary>
    public static class Brook
    {
        public const float From = 22.4f, To = -9.7f; // hai đầu theo z, đều nằm trong bụi rậm mép rừng
        public const float Reach = 1.80f;            // nửa bề ngang chỗ nền cỏ bị khoét

        public static float CenterX(float z)
        {
            float up = Math.Max(z - 9f, 0f), down = Math.Max(-z, 0f);
            return 4.12f + 0.34f * Sin(z * 0.50f + 1.1f) + 0.10f * Sin(z * 1.17f) + 0.060f * up * up + 0.105f * down * down;
        }

        public static float Slope(float z)
        {
            return 0.170f * (float)Math.Cos(z * 0.50f + 1.1f) + 0.117f * (float)Math.Cos(z * 1.17f)
                 + 0.12f * Math.Max(z - 9f, 0f) - 0.21f * Math.Max(-z, 0f);
        }

        /// <summary>Quãng đường dọc theo dòng, tính từ đầu hạ nguồn, mét. Khớp với uv.x của mặt nước trong build_brook.py.</summary>
        public static float WayAt(float z)
        {
            float way = 0f;
            const float step = 0.05f;
            for (float a = To; a < z; a += step)
            {
                float part = Math.Min(step, z - a), k = Slope(a + part * 0.5f);
                way += (float)Math.Sqrt(1f + k * k) * part;
            }
            return way;
        }

        /// <summary>Khoảng cách có dấu tới tim suối. Dương là bờ phải (x lớn).</summary>
        public static float Across(float x, float z)
        {
            float k = Slope(z);
            return (x - CenterX(z)) / (float)Math.Sqrt(1f + k * k);
        }

        public static bool Along(float z) { return z < From && z > To; }

        /// <summary>Đáy suối tính trung bình, thấp dần về phía hạ nguồn. Mặt nước nằm trên đường này.</summary>
        public static float MeanBedY(float z) { return -0.25f - 0.0034f * (From - z); }

        /// <summary>Độ cao đáy thật ở giữa dòng: chỗ vũng sâu, chỗ gờ sỏi nông.</summary>
        public static float BedY(float z) { return MeanBedY(z) - 0.045f * Sin(z * 0.9f + 0.4f); }

        // Suối thắt lại chỗ chui dưới rào (z = 10 và khoảng z = -7) và ở mép rừng.
        private static float Narrow(float z)
        {
            float gate = (z - 10f) / 1.4f;
            return 1f - 0.30f * (float)Math.Exp(-gate * gate) - 0.34f * Smooth(5.0f, 6.6f, -z) - 0.20f * Smooth(7.3f, 8.1f, -z) - 0.15f * Smooth(19.5f, 21f, z);
        }

        /// <summary>Từ tim suối ra tới mép cỏ. Hai bờ không song song. side: -1 bờ trái, 1 bờ phải.</summary>
        public static float BankWidth(float z, float side)
        {
            return (1.26f + 0.20f * Sin(z * 0.83f + 1f + side * 1.3f) + 0.09f * Sin(z * 2.3f + side * 2f) + 0.04f * Sin(z * 5.3f + side)) * Narrow(z);
        }

        /// <summary>Độ sâu lòng suối so với mặt sân, số âm. 0 nếu ở ngoài.</summary>
        public static float HeightAt(float x, float z)
        {
            if (!Along(z)) return 0f;
            float s = Across(x, z), d = Math.Abs(s);
            if (d >= Reach) return 0f;
            float bank = BankWidth(z, s < 0f ? -1f : 1f);
            float ends = Smooth(0f, 1.1f, From - z) * Smooth(0f, 1.1f, z - To); // hai đầu thoải dần lên mặt đất
            return d >= bank ? 0f : BedY(z) * ends * (1f - Smooth(0.40f * bank, bank, d));
        }

        /// <summary>Bãi bùn cát nước lũ bồi lại từng quãng bên bờ phải, cỏ không mọc. 0..1.</summary>
        public static float Mud(float x, float z)
        {
            if (!Along(z)) return 0f;
            float s = Across(x, z) - BankWidth(z, 1f);
            return Smooth(0.15f, 0.45f, Sin(z * 0.9f + 0.6f)) * Smooth(-0.40f, -0.20f, s) * (1f - Smooth(0.42f, 0.62f, s));
        }

        /// <summary>Lòng suối, bãi bùn và sát mép: không để hoa mọc, không để chim đậu.</summary>
        public static bool Covers(float x, float z, float margin)
        {
            if (z > From + margin || z < To - margin) return false;
            float s = Across(x, z);
            return s > -BankWidth(z, -1f) - margin && s < BankWidth(z, 1f) + 0.5f + margin;
        }

        private static float Sin(float a) { return (float)Math.Sin(a); }

        /// <summary>Đá tảng người chơi phải đi vòng: x, z, bán kính. Chép từ build_brook.py.</summary>
        public static readonly float[][] Boulders =
        {
            new[] { 5.31f, 12.98f, 0.17f }, new[] { 3.32f, 7.28f, 0.21f }, new[] { 7.30f, 16.51f, 0.17f }, new[] { 9.40f, -7.13f, 0.18f },
            new[] { 12.49f, 21.37f, 0.20f }, new[] { 12.48f, 20.00f, 0.28f }, new[] { 5.01f, 4.80f, 0.22f }, new[] { 3.80f, -1.03f, 0.24f },
            new[] { 3.35f, 10.01f, 0.18f }, new[] { 6.35f, -3.82f, 0.17f }, new[] { 3.49f, 0.71f, 0.24f }, new[] { 7.49f, 14.98f, 0.21f },
            new[] { 5.66f, -2.39f, 0.17f }
        };

        // ---------------------------------------------------------------- Nước
        /// <summary>Lúc khô ráo suối vẫn có nước ngấm từ rừng ra, lít mỗi giây.</summary>
        public const float BaseFlow = 25f;

        // Gần năm héc-ta rừng dốc về suối; đất rừng ngấm gần hết, chỉ chừng 12% nước mưa chảy tràn ra ngay.
        private const float Catchment = 47600f, RunoffShare = 0.12f;

        public static float StormInflow(float rain) { return RainWater.MillimetresPerHour(rain) * Catchment * RunoffShare / 3600f; }

        private const float Fall = 0.0021f, Roughness = 0.030f; // độ dốc mặt nước; độ nhám lòng sỏi có cỏ (Manning)
        private const int Steps = 40;
        private const float Deepest = 0.20f;
        private static readonly float[] Flows = Measure();

        private static float[] Measure()
        {
            float[] flow = new float[Steps + 1];
            for (int i = 1; i <= Steps; i++) flow[i] = SpeedAt(Deepest * i / Steps) * AreaAt(Deepest * i / Steps) * 1000f;
            return flow;
        }

        private const float HalfWidth = 1.22f, Drop = 0.30f; // mặt cắt điển hình

        private static float SectionY(float d) { return -Drop * (1f - Smooth(0.40f * HalfWidth, HalfWidth, d)); }

        private static float AreaAt(float depth)
        {
            float area = 0f;
            for (float d = 0.0025f; d < HalfWidth; d += 0.005f) area += 2f * 0.005f * Math.Max(0f, depth - Drop - SectionY(d));
            return area;
        }

        private static float SpeedAt(float depth)
        {
            float wet = 0f, before = SectionY(0f);
            for (float d = 0.005f; d < HalfWidth; d += 0.005f)
            {
                float y = SectionY(d);
                if (y > depth - Drop) break;
                wet += 2f * (float)Math.Sqrt(0.005f * 0.005f + (y - before) * (y - before));
                before = y;
            }
            // Công thức Manning: tốc độ theo độ sâu, độ dốc và độ nhám.
            return wet <= 0f ? 0f : (float)(Math.Pow(AreaAt(depth) / wet, 2.0 / 3.0) * Math.Sqrt(Fall)) / Roughness;
        }

        /// <summary>Nước sâu bao nhiêu mét ở giữa dòng khi có chừng ấy lít mỗi giây chảy qua.</summary>
        public static float DepthFor(float litresPerSecond)
        {
            if (litresPerSecond <= 0f) return 0f;
            for (int i = 1; i <= Steps; i++)
                if (litresPerSecond <= Flows[i])
                    return Deepest / Steps * (i - 1 + (litresPerSecond - Flows[i - 1]) / (Flows[i] - Flows[i - 1]));
            return Deepest;
        }

        /// <summary>Tốc độ trung bình của dòng nước, m/s.</summary>
        public static float SpeedFor(float litresPerSecond) { return litresPerSecond <= 0f ? 0f : litresPerSecond / 1000f / AreaAt(DepthFor(litresPerSecond)); }

        public static float Smooth(float a, float b, float x)
        {
            float t = Math.Max(0f, Math.Min(1f, (x - a) / (b - a)));
            return t * t * (3f - 2f * t);
        }
    }
}
