using System;

namespace Lucent
{
    /// <summary>Hình dáng ụ đất thấp nơi trồng bồ công anh, chỉ rộng hơn cụm lá một chút. Dùng chung cho đất, cỏ, đá và vị trí cây.</summary>
    public static class PlantBed
    {
        public const float CenterX = 0f;
        public const float CenterZ = 1.35f;
        public const float Radius = 0.35f;
        private const float Height = 0.06f;

        public static float Distance(float x, float z)
        {
            float dx = x - CenterX, dz = z - CenterZ;
            return (float)Math.Sqrt(dx * dx + dz * dz);
        }

        public static float HeightAt(float x, float z)
        {
            // Méo nhẹ để gò không tròn xoe.
            float d = Distance(x, z) + 0.24f * (GrassGenerator.Noise(x * 4.5f + 40f, z * 4.5f) - 0.5f) * Math.Min(Distance(x, z), Radius);
            float t = Math.Max(0f, Math.Min(1f, (d - 0.05f) / (Radius - 0.05f)));
            float rise = 1f - t * t * (3f - 2f * t);
            if (rise <= 0f) return 0f;
            float lumps = 0.014f * (GrassGenerator.Noise(x * 13f, z * 13f + 9f) - 0.5f)
                        + 0.007f * (GrassGenerator.Noise(x * 34f + 3f, z * 34f) - 0.5f);
            // Đỉnh gò phẳng hơn để cụm lá nằm đẹp.
            lumps *= Math.Min(1f, Distance(x, z) / 0.12f);
            return Math.Max(0f, Height * rise + lumps * Math.Min(1f, rise * 3f));
        }

        /// <summary>0 là đất trọc trên gò, 1 là cỏ mọc bình thường.</summary>
        public static float GrassAmount(float x, float z)
        {
            float t = Math.Max(0f, Math.Min(1f, (Distance(x, z) - 0.22f) / 0.30f));
            return t * t * (3f - 2f * t);
        }
    }
}
