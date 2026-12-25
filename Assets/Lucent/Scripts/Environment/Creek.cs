using System;

namespace Lucent
{
    /// <summary>
    /// Lối thú và con suối của chương 3. Suối chảy về phía z nhỏ.
    /// Phải khớp với creek(), stream() trong Tools/Blender/build_glade.py.
    /// </summary>
    public static class Creek
    {
        public const float WaterLevel = 0.36f;

        private static readonly float[] Track = { 19.6f, 44.6f, 24f, 42.5f, 28.5f, 44.5f, 32f, 43f, 35.2f, 45.2f };
        private static readonly float[] Bank = { 35.2f, 40f, 35.2f, 52f };

        public static float TrackDistance(float x, float z) { return ToLine(Track, x, z); }

        /// <summary>Âm: trên lối thú hoặc bờ suối. Dương: đã vào giữa cây rừng, mét.</summary>
        public static float Signed(float x, float z)
        {
            return Math.Min(ToLine(Track, x, z) - 0.9f, ToLine(Bank, x, z) - 3f);
        }

        public static float StreamX(float z)
        {
            return 38.6f + 1.5f * (float)Math.Sin(z * 0.22) + 0.5f * (float)Math.Sin(z * 0.55 + 1);
        }

        public static float HalfWidth(float z) { return 1.15f + 0.2f * (float)Math.Sin(z * 0.7); }

        /// <summary>Khoảng cách tới giữa dòng suối.</summary>
        public static float StreamDistance(float x, float z)
        {
            double k = 0.33 * Math.Cos(z * 0.22) + 0.275 * Math.Cos(z * 0.55 + 1);
            return (float)(Math.Abs(x - StreamX(z)) / Math.Sqrt(1 + k * k));
        }

        public static bool CanWalk(float x, float z)
        {
            return Signed(x, z) < 0.5f && x < StreamX(z) && StreamDistance(x, z) > HalfWidth(z) + 0.42f;
        }

        private static float ToLine(float[] p, float x, float z)
        {
            float best = float.MaxValue;
            for (int i = 0; i + 3 < p.Length; i += 2)
            {
                float dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1];
                float t = ((x - p[i]) * dx + (z - p[i + 1]) * dz) / (dx * dx + dz * dz);
                t = Math.Max(0f, Math.Min(1f, t));
                float ex = x - p[i] - dx * t, ez = z - p[i + 1] - dz * t;
                best = Math.Min(best, (float)Math.Sqrt(ex * ex + ez * ez));
            }
            return best;
        }
    }
}
