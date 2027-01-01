using System;
using System.Collections.Generic;

namespace Lucent
{
    /// <summary>Các vùng trong game. Vùng nào mở khóa thì người chơi mới đi vào được.</summary>
    public enum WalkArea { Garden = 0, Meadow = 1, Glade = 2, Creek = 3 }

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
        private const float FarAway = -900f;
        private const float DeckHeight = 0.515f;

        private static readonly Zone[] Zones =
        {
            new Zone(WalkArea.Garden, -8.62f, 8.62f, -7.02f, 9.62f),   // sân vườn
            new Zone(WalkArea.Garden, 2.80f, 8.62f, -9.62f, 9.62f),    // bên phải nhà
            new Zone(WalkArea.Garden, -8.62f, -6.05f, -9.95f, 9.62f),  // bên trái nhà
            new Zone(WalkArea.Garden, -2.42f, -1.58f, -7.95f, -6.90f), // bậc thang
            new Zone(WalkArea.Garden, -5.15f, 1.15f, -8.55f, -7.80f),  // hiên, dọc lan can
            new Zone(WalkArea.Garden, -3.35f, 1.15f, -9.08f, -7.80f),  // hiên, sát cửa
            new Zone(WalkArea.Meadow, -2.60f, -1.38f, 9.50f, 10.60f)   // lọt qua cổng
        };

        // Vật cản tròn: x, z, bán kính. Ụ bồ công anh được chừa ra để không giẫm lên cây.
        private static readonly float[][] Obstacles =
        {
            new[] { PlantBed.CenterX, PlantBed.CenterZ, 0.36f },
            new[] { RainSpots.BarrelX, RainSpots.BarrelZ, RainSpots.BarrelRadius },
            new[] { RainSpots.PostX, RainSpots.PostZ, 0.05f },
            OfferingStone.Rounds[0], OfferingStone.Rounds[1], OfferingStone.Rounds[2],
            new[] { 6.6f, 3.2f, 0.16f },
            new[] { 7.5f, 4.7f, 0.14f },
            new[] { -3.00f, 10.45f, 0.05f }, // cánh cổng khi đã mở
            new[] { -3.08f, 10.90f, 0.05f },
            new[] { -3.16f, 11.35f, 0.05f },
            new[] { -3.24f, 11.80f, 0.05f },
            new[] { 5.2f, 21.0f, 0.75f },    // cây lẻ ngoài bãi cỏ
            new[] { -7.6f, 17.5f, 1.05f },
            new[] { 11.0f, 17.0f, 0.18f },
            new[] { -10.0f, 23.0f, 0.24f }
        };

        private readonly List<float[]> trunks = new List<float[]> { new[] { 0.75f, -9.0f, 0.20f }, new[] { FarAway, FarAway, 0.09f }, new[] { FarAway, FarAway, SeedBasket.Radius } }; // chiếc ghế, bình tưới, rổ cây giống
        /// <summary>Suối đã chảy qua sân chưa.</summary>
        public static bool BrookFlows;

        private readonly bool[] unlocked = new bool[Enum.GetValues(typeof(WalkArea)).Length];

        public WalkMap() { Unlock(WalkArea.Garden); }

        public void Unlock(WalkArea area) { SetUnlocked(area, true); }
        public void SetUnlocked(WalkArea area, bool open) { unlocked[(int)area] = open; }
        public bool IsUnlocked(WalkArea area) { return unlocked[(int)area]; }

        public bool CanStand(float x, float z)
        {
            bool inside = false;
            foreach (Zone zone in Zones) inside |= unlocked[(int)zone.area] && zone.Contains(x, z);
            inside |= unlocked[(int)WalkArea.Meadow] && InMeadow(x, z);
            inside |= unlocked[(int)WalkArea.Glade] && Glade.CanWalk(x, z);
            inside |= unlocked[(int)WalkArea.Creek] && Creek.CanWalk(x, z);
            return inside && !(BrookFlows && Hits(Brook.Boulders, x, z)) && !Hits(Obstacles, x, z) && !Hits(trunks, x, z)
                && !GardenBeds.Covers(x, z, BodyRadius - 0.001f) && !HitsTable(x, z);
        }

        /// <summary>Chiếc ghế không phải lúc nào cũng ở yên một chỗ.</summary>
        public void MoveStool(float x, float z)
        {
            trunks[0][0] = x;
            trunks[0][1] = z;
        }

        /// <summary>Bình tưới có đang đứng cạnh ụ đất không.</summary>
        public void SetCan(bool there)
        {
            trunks[1][0] = there ? RainSpots.CanX : FarAway;
            trunks[1][1] = there ? RainSpots.CanZ : FarAway;
        }

        /// <summary>Rổ cây giống có đang nằm dưới đất không.</summary>
        public void SetBasket(bool there, float x, float z)
        {
            trunks[2][0] = there ? x : FarAway;
            trunks[2][1] = there ? z : FarAway;
        }

        /// <summary>Thêm gốc cây trong rừng làm vật cản.</summary>
        public void AddTrunk(float x, float z, float radius) { trunks.Add(new[] { x, z, radius }); }

        private static bool Hits(IEnumerable<float[]> obstacles, float x, float z)
        {
            foreach (float[] o in obstacles)
            {
                float dx = x - o[0], dz = z - o[1], r = o[2] + BodyRadius - 0.001f;
                if (dx * dx + dz * dz < r * r) return true;
            }
            return false;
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
                PushOut(Obstacles, ref nx, ref nz);
                PushOut(trunks, ref nx, ref nz);
                GardenBeds.PushOut(ref nx, ref nz, BodyRadius);
                if (BrookFlows) PushOut(Brook.Boulders, ref nx, ref nz);
                if (CanStand(nx, nz)) { x = nx; z = nz; }
                else if (CanStand(x + dx, z)) x += dx;
                else if (CanStand(x, z + dz)) z += dz;
                else return;
            }
        }

        /// <summary>Có ụ đất, bình hay thùng nước chắn giữa đường thì đổi đích sang điểm vòng cạnh nó. Trả về false nếu đi thẳng được.</summary>
        public bool Around(float x, float z, ref float tx, ref float tz)
        {
            float vx = tx - x, vz = tz - z, d = (float)Math.Sqrt(vx * vx + vz * vz);
            if (d < 0.05f) return false;
            vx /= d;
            vz /= d;
            float first = float.MaxValue, bx = 0f, bz = 0f;
            foreach (IEnumerable<float[]> group in new IEnumerable<float[]>[] { Obstacles, trunks })
                foreach (float[] o in group)
                {
                    float ox = o[0] - x, oz = o[1] - z, r = o[2] + BodyRadius;
                    float along = ox * vx + oz * vz, side = ox * vz - oz * vx; // side > 0: vật ở bên phải đường đi
                    if (along <= 0f || along >= d || along >= first || Math.Abs(side) >= r) continue;
                    float ex = o[0] - tx, ez = o[1] - tz;
                    if (ex * ex + ez * ez < r * r) continue; // đích nằm sát ngay vật đó: cứ đi thẳng tới
                    first = along;
                    float turn = side >= 0f ? -1f : 1f;
                    bx = o[0] + vz * turn * (r + 0.08f);
                    bz = o[1] - vx * turn * (r + 0.08f);
                    if (!CanStand(bx, bz)) // bên này kẹt giữa hai vật thì vòng bên kia
                    {
                        bx = o[0] - vz * turn * (r + 0.08f);
                        bz = o[1] + vx * turn * (r + 0.08f);
                    }
                }
            if (first == float.MaxValue) return false;
            tx = bx;
            tz = bz;
            return true;
        }

        // Bàn gieo trồng kê sát lan can trên hiên: nửa bề dài, nửa bề ngang.
        private const float TableX = 0.15f, TableZ = -7.76f, TableHalfX = 0.71f, TableHalfZ = 0.21f;

        /// <summary>Có bàn gieo trồng trên hiên chưa.</summary>
        public static bool TableStands;

        private static bool HitsTable(float x, float z)
        {
            return TableStands && Math.Abs(x - TableX) < TableHalfX + BodyRadius - 0.05f && Math.Abs(z - TableZ) < TableHalfZ + BodyRadius - 0.03f && z < -7.4f;
        }

        /// <summary>Độ cao mặt đất, bậc thang hoặc sàn hiên dưới chân.</summary>
        public static float HeightAt(float x, float z)
        {
            if (z < -7.38f && z > -9.5f && x > -5.7f && x < 1.7f) return DeckHeight;
            if (Math.Abs(x + 2f) < 0.80f && z < -6.53f && z >= -7.38f)
                return z < -7.10f ? 0.46f : z < -6.82f ? 0.31f : 0.16f;
            return PlantBed.HeightAt(x, z) + Glade.HeightAt(x, z) + (BrookFlows ? Brook.HeightAt(x, z) : 0f);
        }

        // Bãi cỏ ngoài cổng, tới sát mép rừng. Phía cuối lối mòn là sương.
        private static bool InMeadow(float x, float z)
        {
            const float m = 1.6f;
            return z > 10.35f && z < MistZ
                && ForestClearing.Contains(x + m, z) && ForestClearing.Contains(x - m, z)
                && ForestClearing.Contains(x, z + m);
        }

        private const float MistZ = 28f;

        /// <summary>Đang đứng trước dải sương cuối lối mòn.</summary>
        public static bool IsAtMist(float x, float z)
        {
            return z > MistZ - 2.2f && Math.Abs(x - GrassGenerator.PathCenter(z)) < 4f;
        }

        /// <summary>Đang đứng sát cổng rừng còn khóa.</summary>
        public static bool IsAtGate(float x, float z) { return z > 8.7f && z < 10f && Math.Abs(x + 2f) < 1.3f; }

        /// <summary>Cuối trảng, nơi lối mòn còn đi tiếp vào sương.</summary>
        public static bool IsAtGladeEnd(float x, float z) { return z > 56.5f && z < 61f && Glade.TrailDistance(x, z) < 2.5f; }

        private static void PushOut(IEnumerable<float[]> obstacles, ref float x, ref float z)
        {
            foreach (float[] o in obstacles)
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
