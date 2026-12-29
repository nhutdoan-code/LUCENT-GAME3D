using System;

namespace Lucent
{
    /// <summary>
    /// Khoảng trống giữa rừng: vườn, bãi cỏ phía trước và lối đi.
    /// Khớp với in_clearing trong Tools/Blender/build_environment.py, trừ lối mòn từ z = 30 trở đi: chỗ đó thuộc Glade.
    /// </summary>
    public static class ForestClearing
    {
        public static bool Contains(float x, float z)
        {
            double side = 12.6 + 1.2 * Math.Sin(z * 0.42) + 0.7 * Math.Sin(z * 1.13 + 1.0);
            if (Math.Abs(x) < side && z > -19.5f && z < 13f) return true;
            double dx = x / (15.5 + 1.6 * Math.Sin(z * 0.5)), dz = (z - 13) / (17.0 + 2.0 * Math.Sin(x * 0.45));
            if (z >= 13f && dx * dx + dz * dz < 1) return true;
            return z > 0f && z < 30f && Math.Abs(x - GrassGenerator.PathCenter(z)) < 2.6f;
        }

        /// <summary>Chỗ hạt bồ công anh có thể mọc: trên cỏ, tránh nhà, lối đi, ụ đất và chỗ người chơi.</summary>
        public static bool CanGrowFlower(float x, float z)
        {
            return Contains(x, z)
                && !GrassGenerator.IsHouse(x, z)
                && !(z > -8f && Math.Abs(x - GrassGenerator.PathCenter(z)) < 0.85f)
                && PlantBed.Distance(x, z) > 0.60f
                && Math.Abs(Math.Abs(x) - 9f) > 0.30f && Math.Abs(z - 10f) > 0.30f // hàng rào
                && !RainSpots.Occupied(x, z, 0.30f)
                && !GardenBeds.Covers(x, z, 0.20f)
                && !OfferingStone.Covers(x, z, 0.18f)
                && !Brook.Covers(x, z, 0.15f)
                && x * x + z * z > 0.8f;
        }
    }
}
