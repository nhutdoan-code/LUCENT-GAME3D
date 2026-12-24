using System;

namespace Lucent
{
    /// <summary>
    /// Khoảng trống giữa rừng: vườn, hai gò đất, lối đi và tầm nhìn từ chỗ người chơi tới hai gò.
    /// Phải khớp với in_clearing trong Tools/Blender/build_environment.py.
    /// </summary>
    public static class ForestClearing
    {
        private static readonly float[] ZoneX = { 14f, -18f };
        private static readonly float[] ZoneZ = { 24f, 20f };

        public static bool Contains(float x, float z)
        {
            if (Math.Abs(x) < 12.5f && z > -19.5f && z < 13f) return true;
            if (x > -11f && x < 8f && z > 0f && z < 27f) return true;
            if (z > 0f && z < 50f && Math.Abs(x - GrassGenerator.PathCenter(z)) < 3.2f) return true;
            for (int i = 0; i < ZoneX.Length; i++)
            {
                float zx = ZoneX[i], zz = ZoneZ[i];
                if ((x - zx) * (x - zx) + (z - zz) * (z - zz) < 121f) return true;
                float far = (float)Math.Sqrt(zx * zx + zz * zz);
                float along = (x * zx + z * zz) / far;
                float aside = Math.Abs(x * zz - z * zx) / far;
                if (along > 0f && along < far && aside < 2f + along * 0.20f) return true;
            }
            return false;
        }
    }
}
