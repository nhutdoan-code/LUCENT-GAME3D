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
        // Cỏ trong vườn ở xa chỉ vẽ một nửa số lá: lá lúc đó nhỏ hơn một điểm ảnh, nền đã có ảnh thảm cỏ.
        private const float HalfDistance = 15f;
        private const float GladeGrassDistance = 26f;
        private readonly List<MeshRenderer> thinned = new List<MeshRenderer>();
        private readonly List<Vector2> thinnedCenters = new List<Vector2>();
        private readonly List<bool> isHalf = new List<bool>();
        private const float DetailHalfDistance = 6.8f;
        private readonly List<MeshRenderer> detailRenderers = new List<MeshRenderer>();
        private readonly List<bool> detailIsHalf = new List<bool>();
        private Material[] fullSet, halfSet, detailFullSet, detailHalfSet;
        private Material detailMaterial;
        private Vector2 windDirection = Vector2.up;
        private Vector2 windTravel;

        private readonly List<Vector3> clover = new List<Vector3>();

        private void Awake()
        {
            GrassGenerator generator = new GrassGenerator(12345);

            fullSet = new[] { grassMaterial, grassMaterial };
            halfSet = new[] { grassMaterial };
            foreach (GrassGenerator.Layer layer in GrassGenerator.Base) BuildLayer(generator, layer, GrassGenerator.Extent, grassMaterial);

            detailMaterial = new Material(grassMaterial);
            detailMaterial.SetFloat(FadeStartId, FadeStart);
            detailMaterial.SetFloat(FadeEndId, FadeEnd);
            detailFullSet = new[] { detailMaterial, detailMaterial };
            detailHalfSet = new[] { detailMaterial };
            BuildLayer(generator, GrassGenerator.Detail, 60f, detailMaterial);
            for (int i = 0; i + 2 < generator.cloverHeads.Count; i += 3)
                clover.Add(new Vector3(generator.cloverHeads[i], generator.cloverHeads[i + 1], generator.cloverHeads[i + 2]));
        }

        /// <summary>Thêm các đám cỏ ba lá đang nở hoa vào danh sách cây mà cuốn sổ nhận ra.</summary>
        public ChapterOne.SpeciesSpot[] AddClover(ChapterOne.SpeciesSpot[] spots)
        {
            List<ChapterOne.SpeciesSpot> all = new List<ChapterOne.SpeciesSpot>(spots);
            foreach (Vector3 at in clover) all.Add(new ChapterOne.SpeciesSpot { page = NotebookPage.Clover, position = at, radius = 1.8f });
            return all.ToArray();
        }

        /// <summary>Những bông cỏ ba lá ở gần.</summary>
        public void CollectClover(List<P3> into, float x, float z, float within)
        {
            foreach (Vector3 c in clover)
            {
                float dx = c.x - x, dz = c.z - z;
                if (dx * dx + dz * dz < within * within) into.Add(new P3(c.x, c.y + 0.009f, c.z));
            }
        }

        private void BuildLayer(GrassGenerator generator, GrassGenerator.Layer layer, float extent, Material material)
        {
            bool isDetail = material == detailMaterial;
            for (float x = -extent; x < extent; x += layer.cell)
                for (float z = -extent; z < extent; z += layer.cell)
                {
                    generator.BuildCell(layer, x, z);
                    GameObject chunk = CreateChunk("Co_" + layer.name, generator, material, isDetail || layer.name == "Vuon" ? layer.IndicesPerBlade : 0);
                    if (chunk == null) continue;
                    Vector2 center = new Vector2(x + layer.cell * 0.5f, z + layer.cell * 0.5f);
                    if (isDetail)
                    {
                        detailChunks.Add(chunk);
                        detailCenters.Add(center);
                        detailRenderers.Add(chunk.GetComponent<MeshRenderer>());
                        detailRenderers[detailRenderers.Count - 1].sharedMaterials = detailFullSet;
                        detailIsHalf.Add(false);
                    }
                    else if (layer.name == "Vuon")
                    {
                        thinned.Add(chunk.GetComponent<MeshRenderer>());
                        thinnedCenters.Add(center);
                        isHalf.Add(false);
                    }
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
                // Từ khoảng này lá đã thấp dần rồi biến mất, chỉ cần vẽ nửa số lá.
                bool half = dx * dx + dz * dz > DetailHalfDistance * DetailHalfDistance;
                if (!near || detailIsHalf[i] == half) continue;
                detailIsHalf[i] = half;
                detailRenderers[i].sharedMaterials = half ? detailHalfSet : detailFullSet;
            }
            for (int i = 0; i < thinned.Count; i++)
            {
                float dx = thinnedCenters[i].x - eye.x, dz = thinnedCenters[i].y - eye.z;
                float away = dx * dx + dz * dz;
                // Cỏ trong trảng đứng từ vườn không nhìn thấy, khỏi vẽ.
                if (thinnedCenters[i].y > 30f)
                {
                    bool visible = away < GladeGrassDistance * GladeGrassDistance;
                    if (thinned[i].enabled != visible) thinned[i].enabled = visible;
                }
                bool half = away > HalfDistance * HalfDistance;
                if (isHalf[i] == half) continue;
                isHalf[i] = half;
                // Lưới có hai phần; chỉ gán một vật liệu thì Unity chỉ vẽ phần đầu.
                thinned[i].sharedMaterials = half ? halfSet : fullSet;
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

        private GameObject CreateChunk(string chunkName, GrassGenerator source, Material material, int splitEvery)
        {
            if (source.vertices.Count == 0) return null;

            Mesh mesh = new Mesh { name = chunkName, indexFormat = IndexFormat.UInt32 };
            mesh.SetVertexBufferParams(source.vertices.Count,
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4));
            mesh.SetVertexBufferData(source.vertices, 0, 0, source.vertices.Count);
            int total = source.indices.Count;
            if (splitEvery > 0)
            {
                int half = total / splitEvery / 2 * splitEvery;
                mesh.subMeshCount = 2;
                mesh.SetIndices(source.indices, 0, half, MeshTopology.Triangles, 0);
                mesh.SetIndices(source.indices, half, total - half, MeshTopology.Triangles, 1);
            }
            else mesh.SetIndices(source.indices, MeshTopology.Triangles, 0);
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
            if (splitEvery > 0) renderer.sharedMaterials = fullSet;
            else renderer.sharedMaterial = material;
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
