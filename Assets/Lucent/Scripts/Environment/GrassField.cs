using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Dựng thảm cỏ khi game bắt đầu, chia thành nhiều mảnh để Unity bỏ qua những mảnh ngoài khung nhìn.
    /// </summary>
    public class GrassField : MonoBehaviour
    {
        private const int Sectors = 14;
        private static readonly int WindId = Shader.PropertyToID("_LucentWind");

        [Header("Do menu Lucent > M4.2 gán")]
        public Material grassMaterial;

        private readonly List<Mesh> meshes = new List<Mesh>();
        private Vector2 windDirection = Vector2.up;
        private Vector2 windTravel;

        private void Awake()
        {
            GrassGenerator generator = new GrassGenerator(12345);

            float step = 2f * Mathf.PI / Sectors;
            foreach (GrassGenerator.Ring ring in GrassGenerator.Rings)
                for (int s = 0; s < Sectors; s++)
                {
                    generator.AddSector(ring, s * step, (s + 1) * step);
                    CreateChunk("Co_" + ring.from + "m_" + s, generator, grassMaterial);
                }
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
        }
    }
}
