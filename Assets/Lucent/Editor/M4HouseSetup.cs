using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>M4 bước 3: nhà gỗ, hàng rào và rừng Bắc Âu quanh vườn. Menu: Lucent > M4.3. Chạy lại được.</summary>
    public static class M4HouseSetup
    {
        private const string Source = "SourceArt/Export/";
        private const string Folder = "Assets/Lucent/Art/Environment";
        private const string RootName = "NhaVaCay";

        private const string TreeList = Source + "env_trees.txt";

        [MenuItem("Lucent/M4.3 - Nhà gỗ và rừng Bắc Âu")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameObject blockout = GameObject.Find("Blockout_M1");
            if (scene.name != "Garden" || blockout == null) { Warn("Hãy mở scene Garden và chạy menu M1 trước."); return; }

            GameController game = Object.FindObjectOfType<GameController>();
            if (game == null || game.meadow == null) { Warn("Hãy chạy menu M4.2 trước."); return; }
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Lucent/Art", "Environment");
            if (!File.Exists(TreeList)) { Warn("Thiếu file " + TreeList); return; }
            if (!PrepareMaterials()) { Warn("Thiếu shader hoặc ảnh bề mặt. Xem Console để biết file nào."); return; }

            foreach (string name in new[] { "Nha", "HangRao", "Cay" })
            {
                Transform old = blockout.transform.Find(name);
                if (old != null) old.gameObject.SetActive(false);
            }

            GameObject previous = GameObject.Find(RootName);
            if (previous != null) Object.DestroyImmediate(previous);
            Transform root = new GameObject(RootName).transform;

            bool complete = Part(root, "Nha", "env_house", true) != null;
            complete &= Part(root, "KinhCuaSo", "env_house_glass", false) != null;
            complete &= Part(root, "HangRao", "env_fence", true) != null;
            complete &= Part(root, "NenRung", "env_forest_floor", false) != null;
            complete &= Part(root, "DuongXiVaBuiThap", "env_undergrowth", false) != null;
            complete &= Part(root, "RungTrenDoiXa", "env_far_forest", false) != null;
            int count = PlantForest(root);

            Model dandelion = Load("meadow_dandelion");
            if (dandelion != null)
            {
                game.meadow.flowerMesh = dandelion.mesh;
                game.meadow.flowerMaterial = dandelion.materials[0];
                EditorUtility.SetDirty(game.meadow);
            }
            if (!complete || count == 0 || dandelion == null) Warn("Thiếu vài model trong " + Source + ". Xem Console để biết file nào.");

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.3: đã gắn nhà gỗ, hàng rào và rừng " + count + " cây.");
        }

        private class Model
        {
            public Mesh mesh;
            public Material[] materials;
        }

        private static readonly Dictionary<string, Material> Materials = new Dictionary<string, Material>();

        // Tên bên trái là tên vật liệu ghi trong file .lmesh.
        private static bool PrepareMaterials()
        {
            Shader surface = Shader.Find("Lucent/Surface"), foliage = Shader.Find("Lucent/Foliage");
            Shader glass = Shader.Find("Lucent/WindowGlass"), plant = Shader.Find("Lucent/Plant");
            if (surface == null || foliage == null || glass == null || plant == null) return false;

            Materials.Clear();
            bool ok = Surface(surface, "Log", "T_Log", 1.0f, 0.30f);
            ok &= Surface(surface, "WoodOld", "T_WoodOld", 1.1f, 0.12f);
            ok &= Surface(surface, "EndGrain", "T_EndGrain", 0.8f, 0.10f);
            ok &= Surface(surface, "BarkSpruce", "T_BarkSpruce", 1.2f, 0.08f);
            ok &= Surface(surface, "BarkPine", "T_BarkPine", 1.3f, 0.08f);
            ok &= Surface(surface, "BarkBirch", "T_BarkBirch", 1.0f, 0.20f);
            ok &= Surface(surface, "Floor", "T_BarkSpruce", 1.3f, 0.02f);
            ok &= Surface(surface, "Stone", "T_Stone", 1.1f, 0.22f);
            Materials["Stone"].SetFloat("_Triplanar", 1f);
            Materials["Stone"].SetFloat("_Tiling", 1.7f);
            // Da và giấy của cuốn sổ dùng lại ảnh có sẵn, thu nhỏ vân cho hợp cỡ.
            ok &= Surface(surface, "Leather", "T_Stone", 0.5f, 0.28f);
            Materials["Leather"].SetFloat("_Triplanar", 1f);
            Materials["Leather"].SetFloat("_Tiling", 14f);
            ok &= Surface(surface, "Paper", "T_WoodOld", 0.4f, 0.05f);
            Materials["Foliage"] = GetMaterial(foliage, "M_Foliage");
            ok &= SurfaceTextures.Assign(Materials["Foliage"], "T_Foliage");
            Materials["Glass"] = GetMaterial(glass, "M_WindowGlass");
            Materials["Plant"] = GetMaterial(plant, "M_MeadowDandelion");
            foreach (Material m in Materials.Values) EditorUtility.SetDirty(m);
            return ok;
        }

        private static bool Surface(Shader shader, string name, string texture, float relief, float smoothness)
        {
            Material m = GetMaterial(shader, "M_" + name);
            m.SetFloat("_NormalStrength", relief);
            m.SetFloat("_Smoothness", smoothness);
            Materials[name] = m;
            return SurfaceTextures.Assign(m, texture);
        }

        // Mỗi dòng: tên model, x, z, tỉ lệ, góc xoay. Đuôi _0, _1, _2 của tên là mức chi tiết gần, vừa, xa.
        private static int PlantForest(Transform root)
        {
            Transform forest = new GameObject("Rung").transform;
            forest.SetParent(root, false);
            Dictionary<string, Model> models = new Dictionary<string, Model>();
            Dictionary<string, Model> shadows = new Dictionary<string, Model>();
            int count = 0;
            foreach (string line in File.ReadAllLines(TreeList))
            {
                string[] p = line.Split(' ');
                if (p.Length != 5) continue;
                Model model;
                if (!models.TryGetValue(p[0], out model))
                {
                    models[p[0]] = model = Load(p[0]);
                    string light = p[0] + "_shadow";
                    shadows[p[0]] = File.Exists(Source + light + ".lmesh") ? Load(light) : null;
                }
                if (model == null) continue;
                Model shadow = shadows[p[0]];

                Transform t = Place(forest, p[0], model, shadow == null && !p[0].EndsWith("_2"));
                // Cây nhìn thấy giữ đủ chi tiết, còn bóng đổ dùng một bản nhẹ hơn nhiều.
                if (shadow != null)
                    Place(t, "Bong", shadow, true).GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                t.localPosition = new Vector3(Number(p[1]), 0f, Number(p[2]));
                t.localScale = Vector3.one * Number(p[3]);
                t.localRotation = Quaternion.Euler(0f, Number(p[4]), 0f);
                count++;
            }
            return count;
        }

        /// <summary>Mỗi loài lấy các cây đứng gần chỗ người chơi đi được, để cuốn sổ nhận ra.</summary>
        public static ChapterOne.SpeciesSpot[] FindSpecies()
        {
            List<ChapterOne.SpeciesSpot> spots = new List<ChapterOne.SpeciesSpot>();
            foreach (string line in File.ReadAllLines(TreeList))
            {
                string[] p = line.Split(' ');
                if (p.Length != 5) continue;
                float x = Number(p[1]), z = Number(p[2]);
                if (GrassGenerator.DistanceToWalkable(x, z) > 3.5f) continue;
                spots.Add(new ChapterOne.SpeciesSpot
                {
                    page = p[0].Contains("birch") ? NotebookPage.Birch : p[0].Contains("pine") ? NotebookPage.Pine : NotebookPage.Spruce,
                    position = new Vector3(x, 0f, z),
                    radius = 4f
                });
            }
            return spots.ToArray();
        }

        private static float Number(string text) { return float.Parse(text, CultureInfo.InvariantCulture); }

        /// <summary>Thêm một model lẻ, dùng chung vật liệu với nhà và rừng.</summary>
        public static Transform AddModel(Transform root, string name, string file)
        {
            return PrepareMaterials() ? Part(root, name, file, true) : null;
        }

        private static Model Load(string file)
        {
            string[] names;
            Mesh mesh = LMeshImporter.Import(Source + file + ".lmesh", Folder + "/" + file + ".asset", out names);
            if (mesh == null || names.Length == 0) return null;
            Model model = new Model { mesh = mesh, materials = new Material[names.Length] };
            for (int i = 0; i < names.Length; i++)
                if (!Materials.TryGetValue(names[i], out model.materials[i]))
                    Debug.LogError("Lucent M4.3: không có vật liệu " + names[i] + " cho " + file);
            return model;
        }

        private static Transform Part(Transform root, string name, string file, bool castShadow)
        {
            Model model = Load(file);
            return model == null ? null : Place(root, name, model, castShadow);
        }

        private static Transform Place(Transform root, string name, Model model, bool castShadow)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = model.mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = model.materials;
            renderer.shadowCastingMode = castShadow ? ShadowCastingMode.On : ShadowCastingMode.Off;
            return go.transform;
        }

        private static Material GetMaterial(Shader shader, string name)
        {
            string path = Folder + "/" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null)
            {
                if (m.shader != shader) m.shader = shader;
                return m;
            }
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
