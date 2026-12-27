using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Nước bật lên ở chỗ giọt mưa rơi xuống mặt nước: suối trong sân, thùng nước và suối trong rừng.
    /// Ở đây chỉ dựng lưới và báo người chơi đang ở đâu; mọi chuyển động tính trong LucentRainSplash.shader nên không tốn CPU.
    /// </summary>
    public class RainOnWater
    {
        private const int Layers = 3, Parts = 8; // số lớp giọt to và số phần của một giọt, khớp với shader
        private const int Marks = 128;
        private const float CreekFlow = 0.45f;   // m/s, khớp với _FlowSpeed của M_Water
        private static readonly int WayId = Shader.PropertyToID("_LucentWay");
        private static readonly int WayInfoId = Shader.PropertyToID("_LucentWayInfo");
        private static readonly int AtId = Shader.PropertyToID("_LucentRainAt");
        private static readonly int PoolTopId = Shader.PropertyToID("_LucentPoolTop");
        private static readonly int FrameId = Shader.PropertyToID("_Frame");

        private readonly Mesh wide, small;
        private readonly Material[] materials = new Material[3];
        private readonly MeshRenderer brook, barrel, creek;
        private readonly float[] ways = new float[Marks];
        private readonly float step;

        public RainOnWater(Transform parent, Material material)
        {
            // Quanh người chơi 6 mét dọc suối, hết bề ngang suối; trong thùng thì chỉ vài ô.
            wide = Build(22, 6);
            small = Build(2, 2);
            for (int i = 0; i < materials.Length; i++)
            {
                materials[i] = new Material(material);
                materials[i].SetFloat(FrameId, i);
            }
            brook = Place(parent, "MuaTrenSuoi", wide, materials[0]);
            barrel = Place(parent, "MuaTrongThung", small, materials[1]);
            creek = Place(parent, "MuaTrenSuoiRung", wide, materials[2]);

            // Quãng đường dọc dòng suối, để shader đổi ngược ra vị trí.
            step = Brook.WayAt(Brook.From) / (Marks - 1);
            Vector4[] packed = new Vector4[Marks / 4];
            float z = Brook.To, way = 0f;
            const float dz = 0.005f;
            for (int i = 0; i < Marks; i++)
            {
                while (way < i * step && z < Brook.From)
                {
                    float k = Brook.Slope(z + dz * 0.5f);
                    way += Mathf.Sqrt(1f + k * k) * dz;
                    z += dz;
                }
                ways[i] = z;
            }
            for (int i = 0; i < packed.Length; i++) packed[i] = new Vector4(ways[i * 4], ways[i * 4 + 1], ways[i * 4 + 2], ways[i * 4 + 3]);
            Shader.SetGlobalVectorArray(WayId, packed);
        }

        public void Destroy()
        {
            Object.Destroy(wide);
            Object.Destroy(small);
            foreach (Material m in materials) Object.Destroy(m);
        }

        /// <param name="surface">Độ cao mặt nước trong thùng.</param>
        public void Tick(Vector3 eye, float rain, float surface, bool hidden)
        {
            bool on = rain > 0.03f && !hidden;
            brook.enabled = on && WalkMap.BrookFlows && eye.z < Brook.From + 7f && eye.z > Brook.To - 7f && Mathf.Abs(Brook.Across(eye.x, eye.z)) < 9f;
            float bx = eye.x - RainSpots.BarrelX, bz = eye.z - RainSpots.BarrelZ;
            barrel.enabled = on && bx * bx + bz * bz < 50f;
            creek.enabled = on && eye.z > 28f && Creek.StreamDistance(eye.x, eye.z) < 9f;
            if (!on) return;
            float near = Nearest(eye);
            Shader.SetGlobalVector(AtId, new Vector4(Brook.WayAt(near), 0f, eye.z, 0f));
            Shader.SetGlobalVector(WayInfoId, new Vector4(step, Time.timeSinceLevelLoad * CreekFlow, 0f, 0f));
            Shader.SetGlobalVector(PoolTopId, new Vector4(surface, 0f, 0f, 0f));
        }

        private static float Nearest(Vector3 eye)
        {
            float best = float.MaxValue, at = 0f;
            for (float z = Brook.To; z < Brook.From; z += 0.5f)
            {
                float dx = Brook.CenterX(z) - eye.x, dz = z - eye.z, d = dx * dx + dz * dz;
                if (d < best) { best = d; at = z; }
            }
            return at;
        }

        private static MeshRenderer Place(Transform parent, string name, Mesh mesh, Material material)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.enabled = false;
            return r;
        }

        // Mỗi ô có tám miếng vuông: vành, cột, giọt đầu cột, bốn hạt văng, bong bóng.
        private static Mesh Build(int halfLong, int halfWide)
        {
            int count = (2 * halfLong + 1) * (2 * halfWide + 1) * Layers * Parts, n = 0;
            Vector3[] p = new Vector3[count * 4], part = new Vector3[count * 4];
            Vector2[] uv = new Vector2[count * 4];
            int[] f = new int[count * 6];
            for (int layer = 0; layer < Layers; layer++)
                for (int a = -halfLong; a <= halfLong; a++)
                    for (int b = -halfWide; b <= halfWide; b++)
                        for (int k = 0; k < Parts; k++, n++)
                        {
                            for (int c = 0; c < 4; c++)
                            {
                                p[n * 4 + c] = new Vector3(a, b, layer);
                                part[n * 4 + c] = new Vector3(k, 0f, 0f);
                                uv[n * 4 + c] = new Vector2(c % 2, c / 2);
                            }
                            f[n * 6] = n * 4; f[n * 6 + 1] = n * 4 + 2; f[n * 6 + 2] = n * 4 + 1;
                            f[n * 6 + 3] = n * 4 + 1; f[n * 6 + 4] = n * 4 + 2; f[n * 6 + 5] = n * 4 + 3;
                        }
            Mesh m = new Mesh { name = "MuaTrenNuoc", indexFormat = IndexFormat.UInt32 };
            m.vertices = p;
            m.normals = part;
            m.uv = uv;
            m.triangles = f;
            m.bounds = new Bounds(Vector3.zero, Vector3.one * 300f); // shader tự đặt chỗ, nên báo khung rộng để không bị bỏ vẽ
            return m;
        }
    }
}
