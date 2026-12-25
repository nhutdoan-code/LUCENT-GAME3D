using System;

namespace Lucent
{
    /// <summary>
    /// Lối mòn trong rừng và trảng bạch dương của chương 2: hình dáng, độ cao nền, chỗ cỏ mọc.
    /// Phải khớp với signed() và height() trong Tools/Blender/build_glade.py.
    /// </summary>
    public static class Glade
    {
        public const float CenterX = 14.9f;
        public const float CenterZ = 51f;
        public const float Radius = 8f;
        public const float RingRadius = 2.3f;
        private const float TrailStart = 27f;
        private const float TrailEnd = 66f;

        /// <summary>Lối mòn đi vào sương. Quá chỗ này thì người chơi thấy mình lại ở đầu bên kia.</summary>
        public const float WalkEnd = 65f;

        public static float RingDistance(float x, float z)
        {
            float dx = x - CenterX, dz = z - CenterZ;
            return (float)Math.Sqrt(dx * dx + dz * dz);
        }

        /// <summary>Khoảng cách tới giữa lối mòn.</summary>
        public static float TrailDistance(float x, float z)
        {
            float c = Math.Max(TrailStart, Math.Min(TrailEnd, z));
            float slope = 0.02f * (c - 10f);
            return Math.Abs(x - GrassGenerator.PathCenter(c)) / (float)Math.Sqrt(1f + slope * slope) + Math.Abs(z - c);
        }

        /// <summary>Âm: trên lối mòn hoặc trong trảng. Dương: đã vào giữa cây rừng, mét.</summary>
        public static float Signed(float x, float z)
        {
            return Math.Min(TrailDistance(x, z) - 1.3f, RingDistance(x, z) - Radius);
        }

        /// <summary>Khoảng cách tới mọi chỗ đi được trong rừng: lối mòn, trảng, lối thú, bờ suối.</summary>
        public static float Land(float x, float z) { return Math.Min(Signed(x, z), Creek.Signed(x, z)); }

        public static bool CanWalk(float x, float z)
        {
            return z > 26.5f && z < WalkEnd && Signed(x, z) < 0.8f;
        }

        public static float HeightAt(float x, float z)
        {
            if (z < 26.2f && x < 24f || z < 18f) return 0f;
            float s = Land(x, z);
            float end = 7.5f + 6f * Smooth(22f, 30f, x);
            if (s > end + 2f) return 0f;
            double wave = 0.5 + 0.25 * Math.Sin(x * 0.9 + 1.3 * Math.Sin(z * 0.6)) + 0.25 * Math.Sin(z * 1.1 + 1.7 * Math.Sin(x * 0.5));
            float h = 0.035f + (float)wave * (0.03f + 0.17f * Smooth(-1f, 3f, s));
            // Nằm sát mặt cỏ ở cửa rừng rồi mới cao dần, để hai nền chuyển vào nhau.
            float y = 0.006f + (h - 0.006f) * Smooth(27f, 30.5f, z);
            // Đất nâng dần về phía suối rồi thụt xuống thành lòng suối.
            float d = Creek.StreamDistance(x, z), half = Creek.HalfWidth(z);
            y += 0.42f * (1f - Smooth(2.5f, 10f, d));
            double bedX = x * 2.3, bedZ = z * 2.3;
            double bedWave = 0.5 + 0.25 * Math.Sin(bedX * 0.9 + 1.3 * Math.Sin(bedZ * 0.6)) + 0.25 * Math.Sin(bedZ * 1.1 + 1.7 * Math.Sin(bedX * 0.5));
            float bed = 0.08f + 0.10f * (float)bedWave;
            y = bed + (y - bed) * Smooth(half * 0.5f, half + 0.6f, d);
            return Math.Max(0f, -0.25f + (y + 0.25f) * (1f - Smooth(end, end + 2f, s)));
        }

        /// <summary>0: cỏ mọc như ngoài bãi. 1: cỏ mọc theo quy tắc của rừng. Chuyển dần qua vài bước chân.</summary>
        public static float ForestShare(float x, float z)
        {
            return z > 27f && Land(x, z) < 6f ? Smooth(27f, 31f, z) : 0f;
        }

        /// <summary>Tỉ lệ cỏ mọc so với bãi cỏ thường. Giữa vòng hoa không mọc gì.</summary>
        public static float GrassChance(float x, float z)
        {
            float r = RingDistance(x, z), t = TrailDistance(x, z);
            if (r < 1.95f) return 0f;
            if (Math.Abs(r - RingRadius) < 0.40f) return 0.03f;
            if (Creek.Signed(x, z) < 1.5f && r > Radius)
            {
                if (Creek.TrackDistance(x, z) < 0.35f || Creek.StreamDistance(x, z) < Creek.HalfWidth(z) + 0.35f) return 0f;
                return 0.06f + 0.40f * Smooth(0.45f, 0.75f, GrassGenerator.Noise(x * 0.8f + 3f, z * 0.8f + 9f));
            }
            float patch = GrassGenerator.Noise(x * 0.8f + 3f, z * 0.8f + 9f);
            if (r < Radius) return 0.55f * Smooth(0.40f, 0.75f, patch) * Smooth(2.7f, 3.6f, r);
            if (t < 0.75f) return 0.01f;
            return 0.22f * Smooth(0.75f, 1.2f, t) * (1f - Smooth(1.6f, 4f, t)) + 0.02f;
        }

        private static float Smooth(float a, float b, float x)
        {
            float t = Math.Max(0f, Math.Min(1f, (x - a) / (b - a)));
            return t * t * (3f - 2f * t);
        }
    }
}
