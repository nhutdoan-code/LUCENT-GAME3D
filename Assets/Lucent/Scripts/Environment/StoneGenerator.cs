using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace Lucent
{
    [StructLayout(LayoutKind.Sequential)]
    public struct StoneVertex
    {
        public float x, y, z, nx, ny, nz;
        public byte r, g, b, a; // a: độ thoáng, tối dần ở phần sát đất
    }

    /// <summary>
    /// Sinh sỏi đá quanh gốc cây, từ hạt sỏi vài milimet tới hòn đá khoảng 8 cm.
    /// Mỗi viên là khối cầu bị vạt bởi nhiều mặt phẳng ngẫu nhiên nên không viên nào giống viên nào.
    /// </summary>
    public class StoneGenerator
    {
        private struct V3
        {
            public float x, y, z;
            public V3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
            public static V3 operator +(V3 a, V3 b) { return new V3(a.x + b.x, a.y + b.y, a.z + b.z); }
            public static V3 operator -(V3 a, V3 b) { return new V3(a.x - b.x, a.y - b.y, a.z - b.z); }
            public static V3 operator *(V3 a, float f) { return new V3(a.x * f, a.y * f, a.z * f); }
            public float Dot(V3 b) { return x * b.x + y * b.y + z * b.z; }
            public V3 Unit() { float l = (float)Math.Sqrt(Dot(this)); return l < 1e-9f ? new V3(0, 1, 0) : this * (1f / l); }
            public static V3 Cross(V3 a, V3 b) { return new V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
        }

        private class Sphere { public V3[] points; public int[] triangles; }

        private static readonly float[][] Colors =
        {
            new[] { 134f, 127f, 116f }, new[] { 150f, 137f, 116f }, new[] { 104f, 101f, 97f },
            new[] { 140f, 121f, 107f }, new[] { 162f, 154f, 140f }
        };

        public readonly List<StoneVertex> vertices = new List<StoneVertex>();
        public readonly List<int> indices = new List<int>();

        private readonly Sphere[] spheres = new Sphere[5];
        private readonly List<float[]> bigStones = new List<float[]>(); // x, z, bán kính
        private readonly Random random;

        public StoneGenerator(int seed)
        {
            random = new Random(seed);
            spheres[0] = Icosahedron();
            for (int i = 1; i < spheres.Length; i++) spheres[i] = Subdivide(spheres[i - 1]);
        }

        public void Build()
        {
            // Viên lớn nhất chỉ khoảng 8 cm, nhỏ hơn hẳn cây. Đá tụ thành cụm lệch nhau, không xếp vòng tròn.
            Big(-0.264f, 0.132f, 0.040f); Big(-0.198f, 0.207f, 0.027f); Big(-0.321f, 0.053f, 0.024f);
            Big(0.268f, 0.084f, 0.034f); Big(0.308f, 0.009f, 0.022f);
            Big(0.092f, 0.290f, 0.029f); Big(-0.233f, -0.136f, 0.025f);

            for (int i = 0; i < 22; i++) Scatter(0.010f, 0.020f, 0.18f, 0.42f, 0.55f, 3);
            for (int i = 0; i < 130; i++) Scatter(0.0045f, 0.010f, 0.10f, 0.50f, 0.40f, 2);
            for (int i = 0; i < 620; i++) Scatter(0.0016f, 0.0045f, 0.03f, 0.55f, 0.25f, 1);
        }

        private void Big(float offsetX, float offsetZ, float radius)
        {
            float x = PlantBed.CenterX + offsetX, z = PlantBed.CenterZ + offsetZ;
            bigStones.Add(new[] { x, z, radius });
            AddStone(x, z, radius, 4);
        }

        /// <param name="nearBig">Xác suất viên này nằm quanh chân một tảng đá lớn.</param>
        private void Scatter(float minRadius, float maxRadius, float minDistance, float maxDistance, float nearBig, int detail)
        {
            float pick = (float)random.NextDouble();
            float radius = minRadius + (maxRadius - minRadius) * pick * pick; // viên nhỏ nhiều hơn viên to
            for (int attempt = 0; attempt < 12; attempt++)
            {
                float x, z;
                if (random.NextDouble() < nearBig)
                {
                    float[] big = bigStones[random.Next(bigStones.Count)];
                    float a = Range(0f, 6.2832f), d = big[2] * Range(1.0f, 2.6f) + radius;
                    x = big[0] + (float)Math.Sin(a) * d;
                    z = big[1] + (float)Math.Cos(a) * d;
                }
                else
                {
                    float a = Range(0f, 6.2832f);
                    float d = (float)Math.Sqrt(Range(minDistance * minDistance, maxDistance * maxDistance));
                    x = PlantBed.CenterX + (float)Math.Sin(a) * d;
                    z = PlantBed.CenterZ + (float)Math.Cos(a) * d;
                }

                float distance = PlantBed.Distance(x, z);
                if (distance < minDistance + radius || distance > maxDistance) continue;
                if (x * x + z * z < 0.12f) continue; // chỗ người chơi
                bool inside = false;
                foreach (float[] big in bigStones)
                {
                    float dx = x - big[0], dz = z - big[1], min = big[2] * 0.85f + radius * 0.6f;
                    inside |= dx * dx + dz * dz < min * min;
                }
                if (inside) continue;
                AddStone(x, z, radius, radius < 0.0025f ? 0 : detail);
                return;
            }
        }

        private void AddStone(float x, float z, float radius, int detail)
        {
            Sphere sphere = spheres[detail];
            int planes = random.Next(7, 13);
            V3[] normal = new V3[planes];
            float[] limit = new float[planes];
            for (int i = 0; i < planes; i++)
            {
                normal[i] = new V3(Range(-1f, 1f), Range(-1f, 1f), Range(-1f, 1f)).Unit();
                limit[i] = Range(0.62f, 0.92f);
            }

            float sy = Range(0.55f, 0.85f), sz = Range(0.70f, 1f);
            float yaw = Range(0f, 6.2832f), tilt = Range(-0.35f, 0.35f);
            float cy = (float)Math.Cos(yaw), siny = (float)Math.Sin(yaw), ct = (float)Math.Cos(tilt), st = (float)Math.Sin(tilt);
            float noiseShift = Range(0f, 500f);
            float bury = Range(0.15f, 0.45f);
            float groundY = PlantBed.HeightAt(x, z);

            float[] color = Colors[random.Next(Colors.Length)];
            float shade = Range(0.82f, 1.12f);

            int first = vertices.Count;
            V3[] p = new V3[sphere.points.Length];
            for (int i = 0; i < p.Length; i++)
            {
                V3 d = sphere.points[i];
                float r = 1f;
                for (int k = 0; k < planes; k++)
                {
                    float along = d.Dot(normal[k]);
                    if (along * r > limit[k]) r = limit[k] / along;
                }
                r *= 1f + 0.10f * (Noise3(d * 2.1f, noiseShift) - 0.5f) + 0.045f * (Noise3(d * 6.5f, noiseShift) - 0.5f);
                V3 q = new V3(d.x * r, d.y * r * sy, d.z * r * sz) * radius;
                q = new V3(q.x * ct - q.y * st, q.x * st + q.y * ct, q.z);
                p[i] = new V3(x + q.x * cy + q.z * siny, groundY + q.y + radius * sy * (0.72f - bury), z - q.x * siny + q.z * cy);
            }

            V3[] n = new V3[p.Length];
            for (int i = 0; i < sphere.triangles.Length; i += 3)
            {
                int a = sphere.triangles[i], b = sphere.triangles[i + 1], c = sphere.triangles[i + 2];
                V3 face = V3.Cross(p[b] - p[a], p[c] - p[a]);
                n[a] += face; n[b] += face; n[c] += face;
                indices.Add(first + a); indices.Add(first + b); indices.Add(first + c);
            }

            for (int i = 0; i < p.Length; i++)
            {
                V3 u = n[i].Unit();
                float above = (p[i].y - groundY) / radius;
                float open = Math.Max(0f, Math.Min(1f, 0.35f + 0.9f * above));
                // Phần sát đất ám màu đất.
                float dirt = Math.Max(0f, Math.Min(1f, 0.55f - 1.6f * above));
                float spots = 0.88f + 0.24f * Noise3(sphere.points[i] * 4f, noiseShift + 77f);
                vertices.Add(new StoneVertex
                {
                    x = p[i].x, y = p[i].y, z = p[i].z, nx = u.x, ny = u.y, nz = u.z,
                    r = ToByte((color[0] * (1f - dirt) + 92f * dirt) * shade * spots),
                    g = ToByte((color[1] * (1f - dirt) + 72f * dirt) * shade * spots),
                    b = ToByte((color[2] * (1f - dirt) + 52f * dirt) * shade * spots),
                    a = ToByte(open * 255f)
                });
            }
        }

        // Thứ tự đỉnh theo chiều kim đồng hồ khi nhìn từ ngoài, đúng quy ước mặt trước của Unity.
        private static Sphere Icosahedron()
        {
            float t = 1.6180340f;
            float[,] v = { { -1, t, 0 }, { 1, t, 0 }, { -1, -t, 0 }, { 1, -t, 0 }, { 0, -1, t }, { 0, 1, t },
                           { 0, -1, -t }, { 0, 1, -t }, { t, 0, -1 }, { t, 0, 1 }, { -t, 0, -1 }, { -t, 0, 1 } };
            int[] f = { 0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
                        3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1 };
            V3[] points = new V3[12];
            for (int i = 0; i < 12; i++) points[i] = new V3(v[i, 0], v[i, 1], v[i, 2]).Unit();
            for (int i = 0; i < f.Length; i += 3)
            {
                V3 a = points[f[i]], b = points[f[i + 1]], c = points[f[i + 2]];
                if (V3.Cross(b - a, c - a).Dot(a) < 0f) { int s = f[i + 1]; f[i + 1] = f[i + 2]; f[i + 2] = s; }
            }
            return new Sphere { points = points, triangles = f };
        }

        private static Sphere Subdivide(Sphere s)
        {
            List<V3> points = new List<V3>(s.points);
            Dictionary<long, int> middle = new Dictionary<long, int>();
            List<int> tris = new List<int>();
            Func<int, int, int> mid = delegate(int a, int b)
            {
                long key = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                int index;
                if (middle.TryGetValue(key, out index)) return index;
                points.Add((points[a] + points[b]).Unit());
                return middle[key] = points.Count - 1;
            };
            for (int i = 0; i < s.triangles.Length; i += 3)
            {
                int a = s.triangles[i], b = s.triangles[i + 1], c = s.triangles[i + 2];
                int ab = mid(a, b), bc = mid(b, c), ca = mid(c, a);
                tris.AddRange(new[] { a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca });
            }
            return new Sphere { points = points.ToArray(), triangles = tris.ToArray() };
        }

        private static float Noise3(V3 p, float shift)
        {
            // Ba lát nhiễu 2 chiều là đủ cho bề mặt đá.
            return (GrassGenerator.Noise(p.x + shift, p.y + 13f) + GrassGenerator.Noise(p.y + shift, p.z + 29f)
                  + GrassGenerator.Noise(p.z + shift, p.x + 47f)) / 3f;
        }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }
        private static byte ToByte(float v) { return (byte)Math.Max(0f, Math.Min(255f, v)); }
    }
}
