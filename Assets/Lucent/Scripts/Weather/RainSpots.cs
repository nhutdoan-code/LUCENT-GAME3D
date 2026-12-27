using System;

namespace Lucent
{
    /// <summary>
    /// Chỗ đặt thùng hứng nước, máng và bình tưới; và chỗ nào nằm dưới mái nhà.
    /// Khớp với build_rain.py, build_environment.house() và LucentRain.hlsl.
    /// </summary>
    public static class RainSpots
    {
        public const float BarrelX = 2.30f, BarrelZ = -7.74f, BarrelRadius = 0.34f;
        public const float BarrelRim = 0.895f;
        private const float BarrelBase = 0.055f, BarrelHeight = 0.84f;
        public const float PostX = 2.27f, PostZ = -8.40f;
        public const float CanX = 0.70f, CanZ = 0.95f; // cạnh ụ bồ công anh, bên phải chỗ ngồi

        /// <summary>Độ cao mặt nước trong thùng. level: 0 là cạn, 1 là đầy tới miệng.</summary>
        public static float WaterHeight(float level) { return RainWater.SurfaceAt(level * RainWater.Capacity); }

        /// <summary>Bán kính lòng thùng ở độ cao y.</summary>
        public static float WaterRadius(float y)
        {
            double t = Math.Max(0.0, Math.Min(1.0, (y - BarrelBase) / BarrelHeight));
            return (float)(0.275 + 0.050 * Math.Pow(Math.Sin(Math.PI * t), 0.9)) - 0.022f;
        }

        public static bool Sheltered(float x, float y, float z)
        {
            float main = Math.Abs(x + 2f), wing = Math.Abs(z + 13f);
            return main < 4.20f && z > -18.1f && z < -8.35f && y < 6.28f - 0.8693f * main
                || x > -10.05f && x < -5.5f && wing < 3.05f && y < 4.92f - 0.8693f * wing;
        }

        /// <summary>Chỗ đã có đồ vật đứng, cỏ và hoa không mọc vào.</summary>
        public static bool Occupied(float x, float z, float margin)
        {
            return Near(x, z, BarrelX, BarrelZ, BarrelRadius + margin) || Near(x, z, PostX, PostZ, 0.05f + margin) || Near(x, z, CanX, CanZ, 0.09f + margin);
        }

        private static bool Near(float x, float z, float px, float pz, float r)
        {
            return (x - px) * (x - px) + (z - pz) * (z - pz) < r * r;
        }
    }
}
