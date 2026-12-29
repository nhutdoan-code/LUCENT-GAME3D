using System.Collections.Generic;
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
            string[] materials;
            return Import(source, assetPath, out materials);
        }

        /// <param name="materials">Tên vật liệu của từng phần (submesh). Rỗng với file phiên bản 1.</param>
        public static Mesh Import(string source, string assetPath, out string[] materials)
        {
            materials = new string[0];
            if (!File.Exists(source)) { Debug.LogError("Lucent: thiếu file " + source); return null; }

            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
            bool isNew = mesh == null;
            if (isNew) mesh = new Mesh();
            if (!Read(source, mesh, out materials)) { Debug.LogError("Lucent: sai định dạng " + source); return null; }
            mesh.name = Path.GetFileNameWithoutExtension(assetPath);
            if (isNew) AssetDatabase.CreateAsset(mesh, assetPath);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        private static bool Read(string source, Mesh mesh, out string[] materials)
        {
            materials = new string[0];
            using (BinaryReader r = new BinaryReader(File.OpenRead(source)))
            {
                string magic = new string(r.ReadChars(4));
                int version = r.ReadInt32();
                if (magic != "LMSH" || version < 1 || version > 3) return false;

                int vertexCount = r.ReadInt32();
                int parts = version == 1 ? 1 : r.ReadInt32();
                int[] indexCounts = new int[parts];
                if (version == 1) indexCounts[0] = r.ReadInt32();
                else
                {
                    materials = new string[parts];
                    for (int i = 0; i < parts; i++)
                    {
                        materials[i] = System.Text.Encoding.ASCII.GetString(r.ReadBytes(r.ReadInt32()));
                        indexCounts[i] = r.ReadInt32();
                    }
                }

                Vector3[] vertices = ReadVectors(r, vertexCount);
                Vector3[] normals = ReadVectors(r, vertexCount);
                Color32[] colors = new Color32[vertexCount];
                for (int i = 0; i < vertexCount; i++)
                    colors[i] = new Color32(r.ReadByte(), r.ReadByte(), r.ReadByte(), r.ReadByte());
                Vector2[] uv = null;
                if (version >= 2)
                {
                    uv = new Vector2[vertexCount];
                    for (int i = 0; i < vertexCount; i++) uv[i] = new Vector2(r.ReadSingle(), r.ReadSingle());
                }

                // Phiên bản 3: cây trong luống, mỗi đỉnh có thêm chỗ mọc, ngày sinh, gốc cây, ngày rụng.
                List<Vector4> born = version == 3 ? ReadVectors4(r, vertexCount) : null, ends = version == 3 ? ReadVectors4(r, vertexCount) : null;

                mesh.Clear();
                mesh.indexFormat = IndexFormat.UInt32;
                mesh.vertices = vertices;
                mesh.normals = normals;
                mesh.colors32 = colors;
                if (uv != null) mesh.uv = uv;
                if (born != null) { mesh.SetUVs(1, born); mesh.SetUVs(2, ends); }
                mesh.subMeshCount = parts;
                for (int part = 0; part < parts; part++)
                {
                    int[] indices = new int[indexCounts[part]];
                    for (int i = 0; i < indices.Length; i++) indices[i] = r.ReadInt32();
                    mesh.SetTriangles(indices, part);
                }
                mesh.RecalculateBounds();
                // Chừa chỗ cho hoa khép lại và cành ngả theo gió, vượt ra ngoài khung bao ban đầu.
                Bounds b = mesh.bounds;
                b.Expand(version == 1 ? 0.03f : 0.5f);
                mesh.bounds = b;
                return true;
            }
        }

        private static List<Vector4> ReadVectors4(BinaryReader r, int count)
        {
            List<Vector4> a = new List<Vector4>(count);
            for (int i = 0; i < count; i++) a.Add(new Vector4(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle()));
            return a;
        }

        private static Vector3[] ReadVectors(BinaryReader r, int count)
        {
            Vector3[] a = new Vector3[count];
            for (int i = 0; i < count; i++) a[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
            return a;
        }
    }
}
