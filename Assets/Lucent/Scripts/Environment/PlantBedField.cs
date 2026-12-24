using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>Dựng gò đất trồng cây và sỏi đá khi game bắt đầu.</summary>
    public class PlantBedField : MonoBehaviour
    {
        [Header("Do menu Lucent > M4.2 gán")]
        public Material groundMaterial;
        public Material stoneMaterial;

        private readonly List<Mesh> meshes = new List<Mesh>();

        private void Awake()
        {
            Create("GoDat", BuildMound(), groundMaterial);

            StoneGenerator stones = new StoneGenerator(2024);
            stones.Build();
            Mesh mesh = new Mesh { name = "SoiDa", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertexBufferParams(stones.vertices.Count,
                new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
                new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.Float32, 3),
                new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4));
            mesh.SetVertexBufferData(stones.vertices, 0, 0, stones.vertices.Count);
            mesh.SetIndices(stones.indices, MeshTopology.Triangles, 0);
            mesh.RecalculateBounds();
            Create("SoiDa", mesh, stoneMaterial);
        }

        private static Mesh BuildMound()
        {
            const int rings = 70, sides = 120;
            const float outer = PlantBed.Radius * 1.25f;
            Vector3[] vertices = new Vector3[rings * sides + 1];
            List<int> triangles = new List<int>();
            vertices[0] = Point(0f, 0f);
            for (int r = 0; r < rings; r++)
                for (int s = 0; s < sides; s++)
                {
                    float a = 2f * Mathf.PI * s / sides;
                    float d = outer * (r + 1) / rings;
                    vertices[1 + r * sides + s] = Point(Mathf.Sin(a) * d, Mathf.Cos(a) * d);

                    int next = (s + 1) % sides;
                    int here = 1 + r * sides + s, hereNext = 1 + r * sides + next;
                    if (r == 0)
                    {
                        triangles.AddRange(new[] { 0, here, hereNext });
                        continue;
                    }
                    int inner = here - sides, innerNext = hereNext - sides;
                    triangles.AddRange(new[] { inner, here, hereNext, inner, hereNext, innerNext });
                }

            Mesh mesh = new Mesh { name = "GoDat" };
            mesh.vertices = vertices;
            mesh.triangles = triangles.ToArray();
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        private static Vector3 Point(float dx, float dz)
        {
            float x = PlantBed.CenterX + dx, z = PlantBed.CenterZ + dz;
            float h = PlantBed.HeightAt(x, z);
            // Rìa gò chìm nhẹ xuống dưới mặt đất để không thấy mép.
            return new Vector3(x, h > 0.0015f ? h : -0.008f, z);
        }

        private void Create(string partName, Mesh mesh, Material material)
        {
            meshes.Add(mesh);
            GameObject go = new GameObject(partName);
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = material;
        }

        private void OnDestroy()
        {
            foreach (Mesh m in meshes) Destroy(m);
        }
    }
}
