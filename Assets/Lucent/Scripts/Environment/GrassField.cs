using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Dựng thảm cỏ khi game bắt đầu, chia thành nhiều mảnh để Unity bỏ qua những mảnh ngoài khung nhìn.
    /// Cỏ trên hai vùng gieo hạt được dựng riêng và cao dần lên khi vùng đó xanh lại.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class GrassField : MonoBehaviour
    {
        private const int Sectors = 14;
        private static readonly int GrowId = Shader.PropertyToID("_Grow");
        private static readonly int WindId = Shader.PropertyToID("_LucentWind");

        [Header("Do menu Lucent > M4.2 gán")]
        public Material grassMaterial;
        public Transform[] mounds;
        public Transform[] bareGround;

        private readonly List<Mesh> meshes = new List<Mesh>();
        private Material[] zoneMaterials;
        private Vector2 windDirection = Vector2.up;
        private Vector2 windTravel;

        private void Awake()
        {
            Mound[] hills = ToMounds(mounds);
            Mound[] bare = ToMounds(bareGround);
            GrassGenerator generator = new GrassGenerator(hills, bare, 12345);

            float step = 2f * Mathf.PI / Sectors;
            foreach (GrassGenerator.Ring ring in GrassGenerator.Rings)
                for (int s = 0; s < Sectors; s++)
                {
                    generator.AddSector(ring, s * step, (s + 1) * step);
                    CreateChunk("Co_" + ring.from + "m_" + s, generator, grassMaterial);
                }

            zoneMaterials = new Material[bare.Length];
            for (int i = 0; i < bare.Length; i++)
            {
                generator.AddOnMound(bare[i], 110f, 0.032f);
                zoneMaterials[i] = new Material(grassMaterial);
                zoneMaterials[i].SetFloat(GrowId, 0f);
                CreateChunk("CoVungGieo_" + (i + 1), generator, zoneMaterials[i]);
            }
        }

        /// <param name="growth">0 là chưa có cỏ, 1 là cỏ mọc đủ.</param>
        public void SetZoneGrowth(Renderer patch, float growth)
        {
            for (int i = 0; i < bareGround.Length; i++)
                if (bareGround[i] == patch.transform) zoneMaterials[i].SetFloat(GrowId, growth);
        }

        public void SetWind(float yaw, float dt)
        {
            float a = yaw * Mathf.Deg2Rad;
            windDirection = Vector2.Lerp(windDirection, new Vector2(Mathf.Sin(a), Mathf.Cos(a)), 1f - Mathf.Exp(-dt / 2f));
            // Cộng dồn quãng đường nên khi gió đổi hướng, sóng cỏ không bị giật.
            windTravel += windDirection * dt * 2.6f;
            Shader.SetGlobalVector(WindId, new Vector4(windDirection.x, windDirection.y, windTravel.x, windTravel.y));
        }

        private void CreateChunk(string chunkName, GrassGenerator source, Material material)
        {
            if (source.vertices.Count == 0) return;

            Mesh mesh = new Mesh { name = chunkName, indexFormat = IndexFormat.UInt32 };
            mesh.SetVertexBufferParams(source.vertices.Count,
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4));
            mesh.SetVertexBufferData(source.vertices, 0, 0, source.vertices.Count);
            mesh.SetIndices(source.indices, MeshTopology.Triangles, 0);
            mesh.RecalculateBounds();
            Bounds b = mesh.bounds;
            b.Expand(0.4f); // chừa chỗ cho cỏ ngả theo gió
            mesh.bounds = b;
            mesh.UploadMeshData(true);
            meshes.Add(mesh);

            GameObject go = new GameObject(chunkName);
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
        }

        private void OnDestroy()
        {
            foreach (Mesh m in meshes) Destroy(m);
            if (zoneMaterials == null) return;
            foreach (Material m in zoneMaterials) Destroy(m);
        }

        private static Mound[] ToMounds(Transform[] spheres)
        {
            Mound[] result = new Mound[spheres.Length];
            for (int i = 0; i < spheres.Length; i++)
            {
                Vector3 p = spheres[i].position;
                Vector3 s = spheres[i].lossyScale;
                result[i] = new Mound { x = p.x, y = p.y, z = p.z, radius = s.x * 0.5f, halfHeight = s.y * 0.5f };
            }
            return result;
        }
    }
}
