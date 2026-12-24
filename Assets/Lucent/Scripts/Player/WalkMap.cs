using System;

namespace Lucent
{
    /// <summary>Các vùng trong game. Vùng nào mở khóa thì người chơi mới đi vào được.</summary>
    public enum WalkArea { Garden = 0 }

    /// <summary>
    /// Bản đồ đi bộ: chỗ nào đứng được, cao bao nhiêu. Không phụ thuộc Unity nên kiểm thử riêng được.
    /// Các khung đã trừ sẵn bề rộng cơ thể khoảng 30 cm so với hàng rào và tường.
    /// </summary>
    public class WalkMap
    {
        private struct Zone
        {
            public WalkArea area;
            public float x0, x1, z0, z1;
            public Zone(WalkArea area, float x0, float x1, float z0, float z1)
            {
                this.area = area; this.x0 = x0; this.x1 = x1; this.z0 = z0; this.z1 = z1;
            }
            public bool Contains(float x, float z) { return x >= x0 && x <= x1 && z >= z0 && z <= z1; }
        }

        private const float BodyRadius = 0.28f;
        private const float DeckHeight = 0.515f;

        private static readonly Zone[] Zones =
        {
            new Zone(WalkArea.Garden, -8.62f, 8.62f, -7.02f, 9.62f),   // sân vườn
            new Zone(WalkArea.Garden, 2.80f, 8.62f, -9.62f, 9.62f),    // bên phải nhà
            new Zone(WalkArea.Garden, -8.62f, -6.05f, -9.95f, 9.62f),  // bên trái nhà
            new Zone(WalkArea.Garden, -2.42f, -1.58f, -7.95f, -6.90f), // bậc thang
            new Zone(WalkArea.Garden, -5.15f, 1.15f, -8.55f, -7.80f),  // hiên, dọc lan can
            new Zone(WalkArea.Garden, -3.35f, 1.15f, -9.08f, -7.80f)   // hiên, sát cửa
        };

        // Vật cản tròn: x, z, bán kính. Ụ bồ công anh được chừa ra để không giẫm lên cây.
        private static readonly float[][] Obstacles =
        {
            new[] { PlantBed.CenterX, PlantBed.CenterZ, 0.36f },
            new[] { 6.6f, 3.2f, 0.16f },
            new[] { 7.5f, 4.7f, 0.14f }
        };

        private readonly bool[] unlocked = new bool[Enum.GetValues(typeof(WalkArea)).Length];

        public WalkMap() { Unlock(WalkArea.Garden); }

        public void Unlock(WalkArea area) { unlocked[(int)area] = true; }
        public bool IsUnlocked(WalkArea area) { return unlocked[(int)area]; }

        public bool CanStand(float x, float z)
        {
            bool inside = false;
            foreach (Zone zone in Zones) inside |= unlocked[(int)zone.area] && zone.Contains(x, z);
            if (!inside) return false;
            foreach (float[] o in Obstacles)
            {
                float dx = x - o[0], dz = z - o[1], r = o[2] + BodyRadius - 0.001f;
                if (dx * dx + dz * dz < r * r) return false;
            }
            return true;
        }

        /// <summary>Di chuyển và trượt dọc theo rào, tường, gốc cây thay vì đứng khựng lại.</summary>
        public void Move(ref float x, ref float z, float dx, float dz)
        {
            int steps = Math.Max(1, (int)Math.Ceiling(Math.Sqrt(dx * dx + dz * dz) / 0.04));
            dx /= steps;
            dz /= steps;
            for (int i = 0; i < steps; i++)
            {
                float nx = x + dx, nz = z + dz;
                PushOut(ref nx, ref nz);
                if (CanStand(nx, nz)) { x = nx; z = nz; }
                else if (CanStand(x + dx, z)) x += dx;
                else if (CanStand(x, z + dz)) z += dz;
                else return;
            }
        }

        /// <summary>Độ cao mặt đất, bậc thang hoặc sàn hiên dưới chân.</summary>
        public static float HeightAt(float x, float z)
        {
            if (z < -7.38f && z > -9.5f && x > -5.7f && x < 1.7f) return DeckHeight;
            if (Math.Abs(x + 2f) < 0.80f && z < -6.53f && z >= -7.38f)
                return z < -7.10f ? 0.46f : z < -6.82f ? 0.31f : 0.16f;
            return PlantBed.HeightAt(x, z);
        }

        /// <summary>Đang đứng sát cổng rừng còn khóa.</summary>
        public static bool IsAtGate(float x, float z) { return z > 8.7f && Math.Abs(x + 2f) < 1.3f; }

        private static void PushOut(ref float x, ref float z)
        {
            foreach (float[] o in Obstacles)
            {
                float dx = x - o[0], dz = z - o[1], r = o[2] + BodyRadius;
                float d = (float)Math.Sqrt(dx * dx + dz * dz);
                if (d >= r || d < 0.0001f) continue;
                x = o[0] + dx / d * r;
                z = o[1] + dz / d * r;
            }
        }
    }
}
