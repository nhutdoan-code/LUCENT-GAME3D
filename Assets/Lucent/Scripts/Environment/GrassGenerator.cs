using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace Lucent
{
    /// <summary>Một đỉnh cỏ: vị trí và màu. Kênh a là độ cao trên lá cỏ, 0 ở gốc, 1 ở ngọn.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct GrassVertex
    {
        public float x, y, z;
        public byte r, g, b, a;
    }

    /// <summary>
    /// Sinh các lá cỏ theo từng ô vuông. Không phụ thuộc Unity.
    /// Mật độ tính theo khoảng cách tới nơi người chơi đi lại chứ không theo vị trí camera.
    /// </summary>
    public class GrassGenerator
    {
        public struct Layer
        {
            public string name;
            public float from, to;        // khoảng cách tới nơi đi được, mét
            public float perSquareMeter, width, cell;
            public int segments;
            public int IndicesPerBlade { get { return (2 * segments - 1) * 3; } }
            public int bladesPerTuft;
            public bool clover; // thêm cỏ ba lá mọc thành đám
        }

        /// <summary>Cỏ nền, luôn hiện.</summary>
        public static readonly Layer[] Base =
        {
            new Layer { name = "Vuon", from = 0f, to = 4f, perSquareMeter = 270f, width = 0.0042f, segments = 2, cell = 6f, bladesPerTuft = 3 },
            new Layer { name = "BaiCo", from = 4f, to = 17f, perSquareMeter = 85f, width = 0.016f, segments = 1, cell = 10f, bladesPerTuft = 3 },
            new Layer { name = "Xa", from = 17f, to = 50f, perSquareMeter = 14f, width = 0.06f, segments = 1, cell = 20f, bladesPerTuft = 2 }
        };

        /// <summary>Lá mảnh thêm vào quanh chân người chơi.</summary>
        public static readonly Layer Detail =
            new Layer { name = "GanChan", from = 0f, to = 1f, perSquareMeter = 1150f, width = 0.0025f, segments = 3, cell = 3f, bladesPerTuft = 5, clover = true };

        public const float Extent = 60f;

        public readonly List<GrassVertex> vertices = new List<GrassVertex>();
        public readonly List<int> indices = new List<int>();

        /// <summary>Vị trí các bông cỏ ba lá: x, y, z nối tiếp nhau.</summary>
        public readonly List<float> cloverHeads = new List<float>();

        /// <summary>Cả khu vườn chỉ có một chiếc bốn lá, mọc ngoài hàng rào.</summary>
        public float[] fourLeaf;

        private readonly Random random;

        public GrassGenerator(int seed) { random = new Random(seed); }

        /// <summary>Tim lối đi tại độ sâu z. Phải khớp với PathCenter trong LucentGround.shader.</summary>
        public static float PathCenter(float z)
        {
            float beyondGate = Math.Max(z - 10f, 0f);
            return -2f + 0.10f * (float)Math.Sin(z * 0.9f) + 0.010f * beyondGate * beyondGate;
        }

        /// <summary>Khoảng cách tới nơi người chơi đi được: vườn, bãi cỏ ngoài cổng, lối mòn và trảng cây. 0 nếu ở trong đó.</summary>
        public static float DistanceToWalkable(float x, float z)
        {
            float near = Math.Min(ToBox(x, z, 9f, -10f, 10f), ToBox(x, z, 13f, 10f, 27f));
            return near <= 0f ? 0f : Math.Min(near, Math.Max(0f, Glade.Land(x, z)));
        }

        private static float ToBox(float x, float z, float halfWidth, float z0, float z1)
        {
            float dx = Math.Max(0f, Math.Abs(x) - halfWidth), dz = Math.Max(0f, Math.Max(z0 - z, z - z1));
            return (float)Math.Sqrt(dx * dx + dz * dz);
        }

        public void BuildCell(Layer layer, float x0, float z0)
        {
            vertices.Clear();
            indices.Clear();
            // Ô nằm hẳn ngoài phạm vi của lớp này thì bỏ qua cho nhanh.
            float half = layer.cell * 0.5f;
            if (DistanceToWalkable(x0 + half, z0 + half) > layer.to + half * 1.42f) return;
            // Cỏ thật mọc thành bụi: nhiều lá tỏa ra từ một gốc, giữa các bụi hở nền.
            int tufts = (int)(layer.cell * layer.cell * layer.perSquareMeter / layer.bladesPerTuft);
            for (int i = 0; i < tufts; i++)
            {
                float x = x0 + Range(0f, layer.cell), z = z0 + Range(0f, layer.cell);
                float d = DistanceToWalkable(x, z);
                if (d < layer.from || d >= layer.to || IsBare(x, z)) continue;
                float width = layer.width;
                if (layer.name == "Vuon" && z > 11.5f)
                {
                    // Bãi ngoài cổng: thưa hơn, lá rộng hơn một chút, cho nhẹ máy.
                    if (random.NextDouble() < 0.35) continue;
                    width *= 1.25f;
                }
                AddTuft(x, z, width, layer.segments, layer.bladesPerTuft);
            }
            if (layer.clover) AddClover(layer.cell, x0, z0);
        }

        private void AddTuft(float x, float z, float width, int segments, int size)
        {
            float height = BladeHeight(x, z) * Range(0.75f, 1.25f);
            float r, g, b;
            TuftColor(x, z, out r, out g, out b);
            // Cả bụi hơi nghiêng về một phía, lá ngoài ngả nhiều hơn lá giữa.
            float lean = Range(0f, 6.2832f);
            float spread = Range(0.006f, 0.016f) * (0.6f + height * 8f);
            int blades = random.Next(size - size / 2, size + size / 2 + 1);
            for (int k = 0; k < blades; k++)
            {
                float yaw = lean + Range(-2.2f, 2.2f);
                float outward = (float)Math.Sqrt(random.NextDouble());
                float px = x + (float)Math.Sin(yaw) * spread * outward, pz = z + (float)Math.Cos(yaw) * spread * outward;
                float tone = Range(0.80f, 1.22f);
                float dry = random.NextDouble() < 0.05 ? 1f : 0f;
                AddBlade(px, GroundAt(px, pz), pz, yaw, width * Range(0.65f, 1.3f), segments,
                    height * Range(0.55f, 1.2f), 1.45f - 0.75f * outward * Range(0.5f, 1.2f), Range(0.25f, 1.25f),
                    Mix(r * tone, 166f, dry), Mix(g * tone, 148f, dry), Mix(b * tone, 98f, dry));
            }
        }

        private static float GroundAt(float x, float z) { return PlantBed.HeightAt(x, z) + Glade.HeightAt(x, z); }

        private static float Mix(float a, float b, float t) { return a + (b - a) * t; }

        // Cỏ ba lá mọc sát đất thành từng đám.
        private void AddClover(float cell, float x0, float z0)
        {
            int tries = (int)(cell * cell * 260f);
            for (int i = 0; i < tries; i++)
            {
                float x = x0 + Range(0f, cell), z = z0 + Range(0f, cell);
                float patch = Noise(x * 1.15f + 61f, z * 1.15f + 13f);
                if (patch < 0.66f || random.NextDouble() > (patch - 0.62f) * 4.5f) continue;
                if (DistanceToWalkable(x, z) > 0.8f || PlantBed.GrassAmount(x, z) < 1f || IsBare(x, z)) continue;

                float y = GroundAt(x, z) + Range(0.012f, 0.030f);
                float size = Range(0.0095f, 0.0175f), turn = Range(0f, 6.2832f), tone = Range(0.82f, 1.15f);
                byte r = ToByte(66f * tone), g = ToByte(98f * tone), b = ToByte(46f * tone);
                byte lr = ToByte(88f * tone), lg = ToByte(118f * tone), lb = ToByte(66f * tone);
                int leaflets = 3;
                if (fourLeaf == null && z > 13f && z < 24f && patch > 0.74f && DistanceToWalkable(x, z) <= 0f && random.NextDouble() < 0.01)
                {
                    leaflets = 4;
                    size = 0.0210f;
                    y += 0.022f;
                    fourLeaf = new[] { x, y, z };
                }
                if (leaflets == 3 && patch > 0.72f && random.NextDouble() < 0.020) AddCloverHead(x, z);
                for (int k = 0; k < leaflets; k++)
                {
                    float a = turn + k * 6.2832f / leaflets, sx = (float)Math.Sin(a), cz = (float)Math.Cos(a);
                    int first = vertices.Count;
                    // Lá hình tim: cuống, hai vai, hai thùy, khía giữa.
                    Leaflet(x, y, z, sx, cz, size, 0.05f, 0f, 0f, r, g, b);
                    Leaflet(x, y, z, sx, cz, size, 0.55f, -0.44f, 0.10f, r, g, b);
                    Leaflet(x, y, z, sx, cz, size, 0.98f, -0.27f, 0.08f, lr, lg, lb);
                    Leaflet(x, y, z, sx, cz, size, 0.88f, 0f, 0.00f, lr, lg, lb);
                    Leaflet(x, y, z, sx, cz, size, 0.98f, 0.27f, 0.08f, lr, lg, lb);
                    Leaflet(x, y, z, sx, cz, size, 0.55f, 0.44f, 0.10f, r, g, b);
                    for (int t = 1; t < 5; t++) { indices.Add(first); indices.Add(first + t); indices.Add(first + t + 1); }
                }
            }
        }

        // Bông trắng hình cầu trên một cuống mảnh, hơi cao hơn cỏ.
        private void AddCloverHead(float x, float z)
        {
            float ground = GroundAt(x, z), top = ground + Range(0.060f, 0.095f), r = Range(0.0125f, 0.0160f);
            int stem = vertices.Count;
            Add(x - 0.0008f, ground, z, 84, 104, 52, 0.1f);
            Add(x + 0.0008f, ground, z, 84, 104, 52, 0.1f);
            Add(x, top, z, 110, 128, 74, 0.6f);
            indices.Add(stem); indices.Add(stem + 1); indices.Add(stem + 2);

            // Vài chục cánh nhỏ cong lên, xếp quanh một khối cầu; hàng dưới đã già thì rủ xuống và ngả hồng nâu.
            const int petals = 34;
            for (int i = 0; i < petals; i++)
            {
                float up = 1f - 1.8f * (i + 0.5f) / petals, flat = (float)Math.Sqrt(1f - up * up);
                double a = i * 2.39996;
                float dx = (float)Math.Cos(a) * flat, dz = (float)Math.Sin(a) * flat, old = Math.Max(0f, -up);
                float lift = up < -0.35f ? -0.9f : 0.75f, sx = -(float)Math.Sin(a), sz = (float)Math.Cos(a);
                float w = r * 0.21f, reach = r * Range(0.92f, 1.08f);
                byte lr = ToByte(178f - 24f * old), lg = ToByte(172f - 60f * old), lb = ToByte(138f - 50f * old);
                byte tr = ToByte(242f - 58f * old), tg = ToByte(238f - 98f * old), tb = ToByte(226f - 104f * old);
                int first = vertices.Count;
                float bx = x + dx * r * 0.42f, by = top + up * r * 0.42f, bz = z + dz * r * 0.42f;
                float ex = x + dx * reach, ey = top + (up + 0.30f * lift) * reach, ez = z + dz * reach;
                Add(bx - sx * w * 0.6f, by, bz - sz * w * 0.6f, lr, lg, lb, 0.6f);
                Add(bx + sx * w * 0.6f, by, bz + sz * w * 0.6f, lr, lg, lb, 0.6f);
                Add(ex + sx * w, ey, ez + sz * w, tr, tg, tb, 0.6f);
                Add(ex - sx * w, ey, ez - sz * w, tr, tg, tb, 0.6f);
                indices.Add(first); indices.Add(first + 1); indices.Add(first + 2);
                indices.Add(first); indices.Add(first + 2); indices.Add(first + 3);
            }
            cloverHeads.Add(x);
            cloverHeads.Add(top);
            cloverHeads.Add(z);
        }

        private void Leaflet(float x, float y, float z, float sx, float cz, float size, float along, float side, float up, byte r, byte g, byte b)
        {
            Add(x + (sx * along + cz * side) * size, y + up * size, z + (cz * along - sx * side) * size, r, g, b, 0.75f);
        }

        /// <summary>Nền nhà chính cùng hiên, và cánh bên trái.</summary>
        public static bool IsHouse(float x, float z)
        {
            return (x > -5.7f && x < 2.5f && z > -17.7f && z < -7.2f)
                || (x > -9.8f && x < -5.4f && z > -15.7f && z < -10.3f);
        }

        private bool IsBare(float x, float z)
        {
            // Trên gò trồng cây chỉ lác đác vài bụi cỏ, cách xa gốc bồ công anh.
            float grass = PlantBed.GrassAmount(x, z);
            if (grass < 1f)
            {
                if (PlantBed.Distance(x, z) < 0.16f) return true;
                float tuft = Noise(x * 14f + 17f, z * 14f);
                float chance = grass + (1f - grass) * (tuft > 0.74f ? 0.45f : 0.015f);
                if (random.NextDouble() > chance) return true;
            }

            if (random.NextDouble() < Glade.ForestShare(x, z)) return random.NextDouble() > Glade.GrassChance(x, z);
            if (IsHouse(x, z) || RainSpots.Occupied(x, z, 0.05f) || GardenBeds.Covers(x, z, -0.05f) || OfferingStone.Covers(x, z, -0.05f)) return true;
            // Dưới tán rừng cỏ mọc rất thưa.
            if (!ForestClearing.Contains(x, z) && random.NextDouble() > 0.05) return true;

            // Lối đi, mép không thẳng và cỏ thưa dần về phía mép.
            if (z > -7.2f)
            {
                float edge = 0.52f + 0.16f * Noise(x * 1.7f, z * 1.7f);
                float d = Math.Abs(x - PathCenter(z)) - edge;
                if (d < 0f) return random.NextDouble() < 0.985;
                if (d < 0.25f && random.NextDouble() > d / 0.25f) return true;
            }

            // Cỏ mọc chỗ dày chỗ thưa.
            float cover = Noise(x * 0.9f + 31f, z * 0.9f) * 0.6f + Noise(x * 2.7f, z * 2.7f + 5f) * 0.4f;
            return random.NextDouble() > 0.35 + 1.1 * cover;
        }

        private float BladeHeight(float x, float z)
        {
            // Trong vườn cỏ được cắt, ngoài hàng rào mọc cao và lộn xộn hơn.
            bool inGarden = Math.Abs(x) < 9f && z > -10f && z < 10f;
            float patch = Noise(x * 0.55f, z * 0.55f);
            float h = inGarden
                ? Range(0.022f, 0.048f) + 0.030f * patch
                : Range(0.06f, 0.13f) + 0.08f * patch;
            // Cỏ sát hàng rào không bị cắt tới.
            float toFence = Math.Min(9f - Math.Abs(x), Math.Min(10f - z, z + 10f));
            if (inGarden && toFence < 0.3f) h *= 1.9f;
            return h;
        }

        /// <param name="up">Góc mọc ở gốc so với mặt đất, radian.</param>
        /// <param name="curl">Lá cong xuống thêm bao nhiêu radian khi tới ngọn.</param>
        private void AddBlade(float x, float y, float z, float yaw, float width, int segments, float length, float up, float curl, float r, float g, float b)
        {
            float dx = (float)Math.Sin(yaw), dz = (float)Math.Cos(yaw);
            // Bản lá xoay lệch khỏi hướng ngả, nên có lá nhìn thấy mặt, có lá chỉ thấy cạnh.
            float twist = yaw + 1.5708f + Range(-0.9f, 0.9f);
            float sx = (float)Math.Sin(twist), sz = (float)Math.Cos(twist);
            float dryTip = random.NextDouble() < 0.28 ? Range(0.4f, 0.9f) : 0f;

            int first = vertices.Count;
            float flat = 0f, high = -0.004f, step = length / segments;
            for (int k = 0; k <= segments; k++)
            {
                float t = k / (float)segments;
                float shade = 0.80f + 0.26f * t;
                float tip = dryTip * t * t;
                byte cr = ToByte(Mix(r * shade, 168f, tip)), cg = ToByte(Mix(g * shade, 146f, tip)), cb = ToByte(Mix(b * shade, 94f, tip));
                float cx = x + dx * flat, cy = y + Math.Max(high, k == 0 ? high : 0.003f), cz = z + dz * flat;
                if (k == segments) { Add(cx, cy, cz, cr, cg, cb, t); break; }
                float half = width * 0.5f * (1f - 0.62f * t * t);
                Add(cx - sx * half, cy, cz - sz * half, cr, cg, cb, t);
                Add(cx + sx * half, cy, cz + sz * half, cr, cg, cb, t);
                float angle = up - curl * (t + 0.5f / segments);
                flat += (float)Math.Cos(angle) * step;
                high += (float)Math.Sin(angle) * step;
            }

            for (int k = 0; k < segments - 1; k++)
            {
                int a = first + k * 2;
                indices.Add(a); indices.Add(a + 2); indices.Add(a + 1);
                indices.Add(a + 1); indices.Add(a + 2); indices.Add(a + 3);
            }
            int last = first + (segments - 1) * 2;
            indices.Add(last); indices.Add(last + 2); indices.Add(last + 1);
        }

        // Màu chung của cả bụi, khớp với ảnh thảm cỏ T_Turf ở dưới.
        private void TuftColor(float x, float z, out float r, out float g, out float b)
        {
            float tone = Noise(x * 0.35f + 7f, z * 0.35f) * 0.6f + Range(0f, 0.4f);
            r = 88f + 34f * tone; g = 104f + 24f * tone; b = 46f + 14f * tone;
            if (random.NextDouble() < 0.12) { r += 22f; g += 10f; b += 8f; } // bụi ngả vàng
        }

        private void Add(float x, float y, float z, byte r, byte g, byte b, float t)
        {
            vertices.Add(new GrassVertex { x = x, y = y, z = z, r = r, g = g, b = b, a = ToByte(t * 255f) });
        }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }

        private static byte ToByte(float v) { return (byte)Math.Max(0f, Math.Min(255f, v)); }

        public static float Noise(float x, float y)
        {
            float ix = (float)Math.Floor(x), iy = (float)Math.Floor(y);
            float fx = x - ix, fy = y - iy;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            float a = Hash(ix, iy) + (Hash(ix + 1f, iy) - Hash(ix, iy)) * fx;
            float b = Hash(ix, iy + 1f) + (Hash(ix + 1f, iy + 1f) - Hash(ix, iy + 1f)) * fx;
            return a + (b - a) * fy;
        }

        private static float Hash(float x, float y)
        {
            unchecked
            {
                int n = (int)x * 374761393 + (int)y * 668265263;
                n = (n ^ (n >> 13)) * 1274126177;
                return ((n ^ (n >> 16)) & 0x7fffffff) / (float)0x7fffffff;
            }
        }
    }
}
