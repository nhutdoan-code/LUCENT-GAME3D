using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Dựng thảm cỏ khi game bắt đầu, chia thành nhiều mảnh để Unity bỏ qua những mảnh ngoài khung nhìn.
    /// Quanh chân người chơi có thêm lớp lá mảnh, thấp dần ở rìa nên không thấy cỏ hiện ra đột ngột.
    /// </summary>
    public class GrassField : MonoBehaviour
    {
        private const float FadeStart = 5.5f;
        private const float FadeEnd = 8f;
        private static readonly int FadeStartId = Shader.PropertyToID("_FadeStart");
        private static readonly int FadeEndId = Shader.PropertyToID("_FadeEnd");
        private static readonly int WindId = Shader.PropertyToID("_LucentWind");

        [Header("Do menu Lucent > M4.2 gán")]
        public Material grassMaterial;

        private readonly List<Mesh> meshes = new List<Mesh>();
        private readonly List<GameObject> detailChunks = new List<GameObject>();
        private readonly List<Vector2> detailCenters = new List<Vector2>();
        private Material detailMaterial;
        private Vector2 windDirection = Vector2.up;
        private Vector2 windTravel;

        private void Awake()
        {
            GrassGenerator generator = new GrassGenerator(12345);

            foreach (GrassGenerator.Layer layer in GrassGenerator.Base) BuildLayer(generator, layer, GrassGenerator.Extent, grassMaterial);

            detailMaterial = new Material(grassMaterial);
            detailMaterial.SetFloat(FadeStartId, FadeStart);
            detailMaterial.SetFloat(FadeEndId, FadeEnd);
            BuildLayer(generator, GrassGenerator.Detail, 12f, detailMaterial);
        }

        private void BuildLayer(GrassGenerator generator, GrassGenerator.Layer layer, float extent, Material material)
        {
            bool isDetail = material == detailMaterial;
            for (float x = -extent; x < extent; x += layer.cell)
                for (float z = -extent; z < extent; z += layer.cell)
                {
                    generator.BuildCell(layer, x, z);
                    GameObject chunk = CreateChunk("Co_" + layer.name, generator, material);
                    if (chunk == null || !isDetail) continue;
                    detailChunks.Add(chunk);
                    detailCenters.Add(new Vector2(x + layer.cell * 0.5f, z + layer.cell * 0.5f));
                }
        }

        private void Update()
        {
            Vector3 eye = Camera.main.transform.position;
            for (int i = 0; i < detailChunks.Count; i++)
            {
                Vector2 c = detailCenters[i];
                float dx = c.x - eye.x, dz = c.y - eye.z;
                bool near = dx * dx + dz * dz < (FadeEnd + 2.2f) * (FadeEnd + 2.2f);
                if (detailChunks[i].activeSelf != near) detailChunks[i].SetActive(near);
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

        private GameObject CreateChunk(string chunkName, GrassGenerator source, Material material)
        {
            if (source.vertices.Count == 0) return null;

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
            return go;
        }

        private void OnDestroy()
        {
            foreach (Mesh m in meshes) Destroy(m);
            if (detailMaterial != null) Destroy(detailMaterial);
        }
    }
}
