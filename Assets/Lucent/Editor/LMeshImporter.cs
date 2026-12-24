using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>Đọc file .lmesh do các script trong Tools/Blender xuất ra và lưu thành mesh của Unity.</summary>
    public static class LMeshImporter
    {
        /// <returns>null nếu thiếu file hoặc sai định dạng, chi tiết ghi ở Console.</returns>
        public static Mesh Import(string source, string assetPath)
        {
            if (!File.Exists(source)) { Debug.LogError("Lucent: thiếu file " + source); return null; }

            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
            bool isNew = mesh == null;
            if (isNew) mesh = new Mesh();
            if (!Read(source, mesh)) { Debug.LogError("Lucent: sai định dạng " + source); return null; }
            mesh.name = Path.GetFileNameWithoutExtension(assetPath);
            if (isNew) AssetDatabase.CreateAsset(mesh, assetPath);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        private static bool Read(string source, Mesh mesh)
        {
            using (BinaryReader r = new BinaryReader(File.OpenRead(source)))
            {
                string magic = new string(r.ReadChars(4));
                int version = r.ReadInt32();
                if (magic != "LMSH" || version != 1) return false;

                int vertexCount = r.ReadInt32();
                int indexCount = r.ReadInt32();
                Vector3[] vertices = ReadVectors(r, vertexCount);
                Vector3[] normals = ReadVectors(r, vertexCount);
                Color32[] colors = new Color32[vertexCount];
                for (int i = 0; i < vertexCount; i++)
                    colors[i] = new Color32(r.ReadByte(), r.ReadByte(), r.ReadByte(), r.ReadByte());
                int[] indices = new int[indexCount];
                for (int i = 0; i < indexCount; i++) indices[i] = r.ReadInt32();

                mesh.Clear();
                mesh.indexFormat = IndexFormat.UInt32;
                mesh.vertices = vertices;
                mesh.normals = normals;
                mesh.colors32 = colors;
                mesh.triangles = indices;
                mesh.RecalculateBounds();
                // Khi khép, cánh dựng đứng lên cao hơn khung bao ban đầu.
                Bounds b = mesh.bounds;
                b.Expand(0.03f);
                mesh.bounds = b;
                return true;
            }
        }

        private static Vector3[] ReadVectors(BinaryReader r, int count)
        {
            Vector3[] a = new Vector3[count];
            for (int i = 0; i < count; i++) a[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
            return a;
        }
    }
}
