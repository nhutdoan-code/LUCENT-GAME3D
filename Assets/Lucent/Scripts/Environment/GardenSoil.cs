using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Mặt đất của một luống. Chỗ chưa trồng là hốc đã xới sẵn, đất moi lên nằm thành đống bên cạnh.
    /// Đất chỉ đổi hình ở chỗ các ngón tay đang vun tới, nên không bao giờ tự lấp.
    /// </summary>
    public class GardenSoil
    {
        // Phải khớp với lưới đất trong build_garden.py: Across hàng theo x, Along điểm theo z.
        private const int Across = 96, Along = 314;
        // Hốc rộng, sâu bao nhiêu; đống đất cách tâm hốc bao xa. Cành giâm thì cắm thẳng xuống, không cần đào.
        private static readonly float[] Wide = { 0.070f, 0.082f, 0f, 0.034f }, Deep = { 0.052f, 0.086f, 0f, 0.036f }, Heap = { 0.108f, 0.120f, 0f, 0.060f };
        public const float HeapHigh = 0.026f, RowHeapHigh = 0.017f;

        private class Hole
        {
            public int[] at;
            public float[] delta, dark, fill; // đất ở đỉnh này đang lệch so với lúc đã vun phẳng, tối đi chừng nào, đã vun được mấy phần
        }

        private readonly Mesh mesh;
        private readonly Vector3[] flat, now, normals;
        private readonly Color32[] tone, light;
        private readonly Dictionary<int, Hole> holes = new Dictionary<int, Hole>();
        private bool changed;

        public GardenSoil(Mesh mesh, params int[] crops)
        {
            this.mesh = mesh;
            flat = mesh.vertices;
            now = mesh.vertices;
            normals = mesh.normals;
            tone = mesh.colors32;
            light = mesh.colors32;
            if (flat.Length != Across * Along) return;
            foreach (int crop in crops)
                for (int k = 0; k < GardenSim.Places[crop] && Wide[crop] > 0f; k++) holes[crop * GardenSim.Most + k] = Dig(crop, k);
        }

        public static float Depth(int crop) { return Deep[crop]; }
        public static float HeapAt(int crop) { return Heap[crop]; }

        /// <summary>Tâm một chỗ trồng, ngang mặt đất lúc đã vun phẳng.</summary>
        public static Vector3 Spot(int crop, int place)
        {
            float x, z;
            GardenBeds.Plot((GardenBeds.Crop)crop, out x, out z);
            float[,] s = GardenBeds.Spots[crop];
            return new Vector3(x + s[place, 0], s[place, 1], z + s[place, 2]);
        }

        public static Vector3 Seed(int place, int i)
        {
            float x, z;
            GardenBeds.Plot(GardenBeds.Crop.Pea, out x, out z);
            return new Vector3(x + GardenBeds.Seeds[place, i * 2], GardenBeds.Spots[3][place, 1], z + GardenBeds.Seeds[place, i * 2 + 1]);
        }

        /// <summary>Đống đất nằm về mép luống nào: 1 là phía +x, -1 là phía -x.</summary>
        public static float Side(int crop, int place) { return GardenBeds.Spots[crop][place, 0] < 0f ? -1f : 1f; }

        private Hole Dig(int crop, int place)
        {
            Vector3 c = Spot(crop, place);
            float out_ = Side(crop, place), wide = Wide[crop], deep = Deep[crop], heap = Heap[crop];
            bool row = crop == (int)GardenBeds.Crop.Pea;
            Vector3 from = row ? Seed(place, 0) : c, to = row ? Seed(place, 3) : c;
            List<int> at = new List<int>();
            List<float> delta = new List<float>(), dark = new List<float>();
            for (int i = 0; i < flat.Length; i++)
            {
                Vector3 p = flat[i];
                float t = row ? Mathf.Clamp01((p.z - from.z) / (to.z - from.z)) : 0f;
                float dx = p.x - (row ? Mathf.Lerp(from.x, to.x, t) : c.x), dz = p.z - (row ? Mathf.Lerp(from.z, to.z, t) : c.z);
                if (dx * dx + dz * dz > 0.055f) continue;
                float wobble = 1f + 0.10f * Mathf.Sin(p.x * 61f + p.z * 47f) + 0.07f * Mathf.Sin(p.z * 93f - p.x * 71f);
                float r = Mathf.Sqrt(dx * dx + dz * dz) * wobble, hx = dx - out_ * heap;
                float pit = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(wide * 0.38f, wide, r));
                float pile = (row ? RowHeapHigh * Mathf.Exp(-(hx * hx + dz * dz) / (2f * 0.013f * 0.013f)) : HeapHigh * Mathf.Exp(-(hx * hx / (2f * 0.022f * 0.022f) + dz * dz / (2f * 0.036f * 0.036f)))) * wobble;
                if (pit < 0.001f && pile < 0.0004f) continue;
                at.Add(i);
                delta.Add(pile * (1f - pit) - deep * pit);
                dark.Add(Mathf.Max(0.50f * pit, 0.16f * Mathf.Clamp01(pile / 0.010f))); // đất mới xới còn ẩm nên sẫm hơn mặt đất đã phơi nắng
            }
            return new Hole { at = at.ToArray(), delta = delta.ToArray(), dark = dark.ToArray(), fill = new float[at.Count] };
        }

        /// <summary>Lấp phẳng hoặc mở lại hốc ngay lập tức, dùng lúc nạp game.</summary>
        public void Set(int crop, int place, bool filled)
        {
            Hole h;
            if (!holes.TryGetValue(crop * GardenSim.Most + place, out h)) return;
            for (int i = 0; i < h.at.Length; i++) h.fill[i] = filled ? 1f : 0f;
            Shape(h);
        }

        /// <summary>Các ngón tay đang vun ở điểm tip: đất ngay dưới tay lấp đầy dần, đất gần đó lở theo một ít.</summary>
        public void Push(int crop, int place, Vector3 tip, float dt)
        {
            Hole h;
            if (!holes.TryGetValue(crop * GardenSim.Most + place, out h)) return;
            for (int i = 0; i < h.at.Length; i++)
            {
                if (h.fill[i] >= 1f) continue;
                Vector3 p = flat[h.at[i]];
                float d2 = (p.x - tip.x) * (p.x - tip.x) + (p.z - tip.z) * (p.z - tip.z);
                float rate = 11f * Mathf.Exp(-d2 / (0.034f * 0.034f)) + (d2 < 0.11f * 0.11f ? 0.45f : 0f);
                h.fill[i] = Mathf.Min(1f, h.fill[i] + rate * dt);
            }
            Shape(h);
        }

        /// <summary>Còn phần nào chưa vun phẳng, 0..1.</summary>
        public float Left(int crop, int place)
        {
            Hole h;
            if (!holes.TryGetValue(crop * GardenSim.Most + place, out h)) return 0f;
            float worst = 0f;
            for (int i = 0; i < h.at.Length; i++) worst = Mathf.Max(worst, (1f - h.fill[i]) * Mathf.Abs(h.delta[i]));
            return worst / Deep[crop];
        }

        /// <summary>Mặt đất lúc này cao bao nhiêu ở một điểm, lấy chỗ cao nhất trong vòng bằng đầu ngón tay.</summary>
        public float HeightAt(int crop, int place, Vector3 p)
        {
            Hole h;
            float top = GardenBeds.Spots[crop][place, 1] - 0.004f;
            if (!holes.TryGetValue(crop * GardenSim.Most + place, out h)) return top;
            foreach (int i in h.at)
            {
                Vector3 q = now[i];
                if ((q.x - p.x) * (q.x - p.x) + (q.z - p.z) * (q.z - p.z) < 0.016f * 0.016f) top = Mathf.Max(top, q.y);
            }
            return top;
        }

        private void Shape(Hole h)
        {
            for (int i = 0; i < h.at.Length; i++)
            {
                int v = h.at[i];
                float left = 1f - Mathf.SmoothStep(0f, 1f, h.fill[i]);
                now[v].y = flat[v].y + h.delta[i] * left;
                float shade = 1f - h.dark[i] * left;
                Color32 c = tone[v];
                light[v] = new Color32((byte)(c.r * shade), (byte)(c.g * shade), (byte)(c.b * shade), (byte)(c.a * shade));
            }
            foreach (int v in h.at)
            {
                int a = v / Along, b = v % Along;
                if (a == 0 || b == 0 || a == Across - 1 || b == Along - 1) continue;
                Vector3 across = now[v + Along] - now[v - Along], along = now[v + 1] - now[v - 1];
                normals[v] = Vector3.Cross(along, across).normalized;
            }
            changed = true;
        }

        /// <summary>Gửi hình mới lên card đồ họa, chỉ khi có gì thay đổi.</summary>
        public void Flush()
        {
            if (!changed) return;
            changed = false;
            mesh.vertices = now;
            mesh.normals = normals;
            mesh.colors32 = light;
        }
    }
}
