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
        }

        /// <summary>Cỏ nền, luôn hiện.</summary>
        public static readonly Layer[] Base =
        {
            new Layer { name = "Vuon", from = 0f, to = 4f, perSquareMeter = 330f, width = 0.0070f, segments = 2, cell = 6f },
            new Layer { name = "BaiCo", from = 4f, to = 17f, perSquareMeter = 85f, width = 0.022f, segments = 1, cell = 10f },
            new Layer { name = "Xa", from = 17f, to = 50f, perSquareMeter = 14f, width = 0.075f, segments = 1, cell = 20f }
        };

        /// <summary>Lá mảnh thêm vào quanh chân người chơi.</summary>
        public static readonly Layer Detail =
            new Layer { name = "GanChan", from = 0f, to = 1f, perSquareMeter = 480f, width = 0.0046f, segments = 3, cell = 3f };

        public const float Extent = 60f;

        public readonly List<GrassVertex> vertices = new List<GrassVertex>();
        public readonly List<int> indices = new List<int>();

        private readonly Random random;

        public GrassGenerator(int seed) { random = new Random(seed); }

        /// <summary>Tim lối đi tại độ sâu z. Phải khớp với PathCenter trong LucentGround.shader.</summary>
        public static float PathCenter(float z)
        {
            float beyondGate = Math.Max(z - 10f, 0f);
            return -2f + 0.10f * (float)Math.Sin(z * 0.9f) + 0.010f * beyondGate * beyondGate;
        }

        /// <summary>Khoảng cách tới nơi người chơi đi được: vườn và bãi cỏ ngoài cổng. 0 nếu ở trong đó.</summary>
        public static float DistanceToWalkable(float x, float z)
        {
            return Math.Min(ToBox(x, z, 9f, -10f, 10f), ToBox(x, z, 13f, 10f, 27f));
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
            int count = (int)(layer.cell * layer.cell * layer.perSquareMeter);
            for (int i = 0; i < count; i++)
            {
                float x = x0 + Range(0f, layer.cell), z = z0 + Range(0f, layer.cell);
                float d = DistanceToWalkable(x, z);
                if (d < layer.from || d >= layer.to || IsBare(x, z)) continue;
                float width = layer.width;
                if (layer.name == "Vuon" && z > 11.5f)
                {
                    // Bãi ngoài cổng: thưa hơn, lá rộng hơn một chút, cho nhẹ máy.
                    if (random.NextDouble() < 0.4) continue;
                    width *= 1.3f;
                }
                AddBlade(x, PlantBed.HeightAt(x, z), z, width, layer.segments, BladeHeight(x, z));
            }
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

            if (IsHouse(x, z)) return true;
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

        private void AddBlade(float x, float y, float z, float width, int segments, float height)
        {
            float yaw = Range(0f, (float)(2 * Math.PI));
            float sideX = (float)Math.Cos(yaw), sideZ = -(float)Math.Sin(yaw);
            float leanAngle = Range(0f, (float)(2 * Math.PI));
            float lean = height * Range(0.10f, 0.65f);
            float leanX = lean * (float)Math.Sin(leanAngle), leanZ = lean * (float)Math.Cos(leanAngle);
            width *= Range(0.7f, 1.3f);

            byte red, green, blue;
            BladeColor(x, z, out red, out green, out blue);

            int first = vertices.Count;
            for (int k = 0; k < segments; k++)
            {
                float t = k / (float)segments;
                float half = width * 0.5f * (1f - 0.55f * t * t);
                float cx = x + leanX * t * t, cy = y - 0.01f + (height + 0.01f) * t, cz = z + leanZ * t * t;
                Add(cx - sideX * half, cy, cz - sideZ * half, red, green, blue, t);
                Add(cx + sideX * half, cy, cz + sideZ * half, red, green, blue, t);
            }
            Add(x + leanX, y + height, z + leanZ, red, green, blue, 1f);

            for (int k = 0; k < segments - 1; k++)
            {
                int a = first + k * 2;
                indices.Add(a); indices.Add(a + 2); indices.Add(a + 1);
                indices.Add(a + 1); indices.Add(a + 2); indices.Add(a + 3);
            }
            int last = first + (segments - 1) * 2;
            indices.Add(last); indices.Add(last + 2); indices.Add(last + 1);
        }

        private void BladeColor(float x, float z, out byte r, out byte g, out byte b)
        {
            float tone = Noise(x * 0.35f + 7f, z * 0.35f) * 0.7f + Range(0f, 0.3f);
            float cr = 72f + 44f * tone, cg = 100f + 38f * tone, cb = 42f + 18f * tone;
            double pick = random.NextDouble();
            if (pick < 0.07) { cr = 158f; cg = 146f; cb = 90f; }        // lá khô
            else if (pick < 0.20) { cr += 22f; cg += 12f; cb += 2f; }   // lá ngả vàng
            float jitter = Range(0.90f, 1.10f);
            r = ToByte(cr * jitter); g = ToByte(cg * jitter); b = ToByte(cb * jitter);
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
