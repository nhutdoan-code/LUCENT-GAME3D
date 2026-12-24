using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>
    /// Đọc hoa (export_flower.py) và lá, cuống, nụ (build_plant_parts.py) rồi gắn vào cây trong scene.
    /// Menu: Lucent > M3 - Đưa cây thật vào game. Chạy lại được mỗi khi xuất model mới.
    /// </summary>
    public static class M3FlowerImport
    {
        private const string SourceFolder = "SourceArt/Export/";
        private const int LeafVariants = 4;
        private const int YoungVariants = 3;
        private const string Folder = "Assets/Lucent/Art/Dandelion";

        [MenuItem("Lucent/M3 - Đưa cây thật vào game")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            DandelionView view = Object.FindObjectOfType<DandelionView>();
            if (scene.name != "Garden" || view == null) { Warn("Hãy mở scene Garden và chạy menu M2 trước."); return; }

            Shader shader = Shader.Find("Lucent/Plant");
            if (shader == null) { Warn("Không tìm thấy shader Lucent/Plant."); return; }

            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Lucent/Art", "Dandelion");

            Mesh flower = Import("dandelion_flower", "Flower");
            Mesh stem = Import("dandelion_stem", "Stem");
            Mesh bud = Import("dandelion_bud", "Bud");
            Mesh receptacle = Import("dandelion_receptacle", "Receptacle");
            Mesh seed = Import("dandelion_seed", "Seed");
            Mesh seedFar = Import("dandelion_seed_far", "SeedFar");
            Mesh closed = Import("dandelion_closed", "ClosedHead");
            Mesh cotyledon = Import("dandelion_cotyledon", "Cotyledon");
            Mesh[] young = new Mesh[YoungVariants];
            Mesh[] leaves = new Mesh[LeafVariants];
            bool complete = flower != null && stem != null && bud != null
                            && receptacle != null && seed != null && seedFar != null
                            && closed != null && cotyledon != null;
            for (int i = 0; i < YoungVariants; i++)
            {
                young[i] = Import("dandelion_young_" + (i + 1), "YoungLeaf_" + (i + 1));
                complete &= young[i] != null;
            }
            for (int i = 0; i < LeafVariants; i++)
            {
                leaves[i] = Import("dandelion_leaf_" + (i + 1), "Leaf_" + (i + 1));
                complete &= leaves[i] != null;
            }
            if (!complete) { Warn("Thiếu hoặc hỏng file trong " + SourceFolder + ". Xem Console để biết file nào."); return; }

            view.realFlowerMesh = flower;
            view.realStemMesh = stem;
            view.realBudMesh = bud;
            view.realLeafMeshes = leaves;
            view.realReceptacleMesh = receptacle;
            view.realSeedMesh = seed;
            view.realSeedFarMesh = seedFar;
            view.realClosedMesh = closed;
            view.realCotyledonMesh = cotyledon;
            view.realYoungLeafMeshes = young;
            view.realFlowerMaterial = GetMaterial(shader, "M_Flower", 0.55f, 0.15f);
            view.realPlantMaterial = GetMaterial(shader, "M_Plant", 0.40f, 0.30f);
            view.realSeedMaterial = GetMaterial(shader, "M_Seed", 0.85f, 0.05f);
            EditorUtility.SetDirty(view);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M3: đã gắn hoa, cuống, nụ, lá và cầu hạt thật.");
        }

        private static Mesh Import(string fileName, string assetName)
        {
            string source = SourceFolder + fileName + ".lmesh";
            if (!File.Exists(source)) { Debug.LogError("Lucent M3: thiếu file " + source); return null; }

            string assetPath = Folder + "/" + assetName + ".asset";
            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
            bool isNew = mesh == null;
            if (isNew) mesh = new Mesh();
            if (!Read(source, mesh)) { Debug.LogError("Lucent M3: sai định dạng " + source); return null; }
            mesh.name = assetName;
            if (isNew) AssetDatabase.CreateAsset(mesh, assetPath);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        private static Material GetMaterial(Shader shader, string name, float translucency, float gloss)
        {
            string assetPath = Folder + "/" + name + ".mat";
            Material material = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
            if (material != null) return material;
            material = new Material(shader);
            material.SetFloat("_Translucency", translucency);
            material.SetFloat("_Gloss", gloss);
            AssetDatabase.CreateAsset(material, assetPath);
            return material;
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

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
