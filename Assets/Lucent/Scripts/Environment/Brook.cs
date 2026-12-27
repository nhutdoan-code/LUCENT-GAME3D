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
        public const float Reach = 0.80f;            // nửa bề ngang chỗ nền cỏ bị khoét
        private const float Flat = 0.15f;            // nửa bề ngang đáy phẳng

        public static float CenterX(float z)
        {
            float up = Math.Max(z - 9f, 0f), down = Math.Max(-z, 0f);
            return 4f + 0.24f * (float)Math.Sin(z * 0.62f + 0.8f) + 0.12f * (float)Math.Sin(z * 1.31f) + 0.060f * up * up + 0.10f * down * down;
        }

        public static float Slope(float z)
        {
            return 0.1488f * (float)Math.Cos(z * 0.62f + 0.8f) + 0.1572f * (float)Math.Cos(z * 1.31f)
                 + 0.12f * Math.Max(z - 9f, 0f) - 0.20f * Math.Max(-z, 0f);
        }

        /// <summary>Khoảng cách có dấu tới tim suối. Dương là bờ phải (x lớn).</summary>
        public static float Across(float x, float z)
        {
            float k = Slope(z);
            return (x - CenterX(z)) / (float)Math.Sqrt(1f + k * k);
        }

        public static bool Along(float z) { return z < From && z > To; }

        /// <summary>Độ cao đáy suối ở giữa dòng, thấp dần về phía hạ nguồn: 11 phân trên khoảng 45 mét.</summary>
        public static float BedY(float z) { return -0.15f - 0.0034f * (From - z); }

        /// <summary>Từ tim suối ra tới mép cỏ.</summary>
        public static float BankWidth(float z) { return 0.62f + 0.09f * (float)Math.Sin(z * 1.3f) + 0.06f * (float)Math.Sin(z * 2.9f + 1f); }

        /// <summary>Độ sâu lòng suối so với mặt sân, số âm. 0 nếu ở ngoài.</summary>
        public static float HeightAt(float x, float z)
        {
            if (!Along(z)) return 0f;
            float d = Math.Abs(Across(x, z)), bank = BankWidth(z);
            float ends = Smooth(0f, 1.1f, From - z) * Smooth(0f, 1.1f, z - To); // hai đầu thoải dần lên mặt đất
            return d >= bank ? 0f : BedY(z) * ends * (1f - Smooth(Flat, bank, d));
        }

        /// <summary>Bãi bùn cát nước lũ bồi lại từng quãng bên bờ phải, cỏ không mọc. 0..1.</summary>
        public static float Mud(float x, float z)
        {
            if (!Along(z)) return 0f;
            float s = Across(x, z);
            return Smooth(0.15f, 0.45f, (float)Math.Sin(z * 0.9f + 0.6f)) * Smooth(0.35f, 0.55f, s) * (1f - Smooth(1.05f, 1.22f, s));
        }

        /// <summary>Lòng suối, bãi bùn và sát mép: không để hoa mọc, không để chim đậu.</summary>
        public static bool Covers(float x, float z, float margin)
        {
            if (z > From + margin || z < To - margin) return false;
            float s = Across(x, z);
            return s > -0.80f - margin && s < 1.25f + margin;
        }

        // ---------------------------------------------------------------- Nước
        /// <summary>Lúc khô ráo suối vẫn có nước ngấm từ rừng ra, lít mỗi giây.</summary>
        public const float BaseFlow = 3f;

        // Khoảng nửa héc-ta rừng dốc về suối; đất rừng ngấm gần hết, chỉ chừng 12% nước mưa chảy tràn ra ngay.
        private const float Catchment = 5200f, RunoffShare = 0.12f;

        public static float StormInflow(float rain) { return RainWater.MillimetresPerHour(rain) * Catchment * RunoffShare / 3600f; }

        private const float Fall = 0.0024f, Roughness = 0.042f; // độ dốc mặt nước; độ nhám lòng sỏi có cỏ (Manning)
        private const int Steps = 40;
        private const float Deepest = 0.16f;
        private static readonly float[] Flows = Measure();

        private static float[] Measure()
        {
            float[] flow = new float[Steps + 1];
            for (int i = 1; i <= Steps; i++) flow[i] = SpeedAt(Deepest * i / Steps) * AreaAt(Deepest * i / Steps) * 1000f;
            return flow;
        }

        private static float SectionY(float d) { return -0.20f * (1f - Smooth(Flat, 0.62f, d)); }

        private static float AreaAt(float depth)
        {
            float area = 0f;
            for (float d = 0.0025f; d < 0.62f; d += 0.005f) area += 2f * 0.005f * Math.Max(0f, depth - 0.20f - SectionY(d));
            return area;
        }

        private static float SpeedAt(float depth)
        {
            float wet = 0f, before = SectionY(0f);
            for (float d = 0.005f; d < 0.62f; d += 0.005f)
            {
                float y = SectionY(d);
                if (y > depth - 0.20f) break;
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
