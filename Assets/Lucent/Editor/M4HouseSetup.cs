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
            complete &= Part(root, "NenTrangCay", "env_glade_ground", false) != null;
            complete &= Part(root, "CayThapTrangCay", "env_glade_plants", false) != null;
            Transform creekPlants = Part(root, "CayVaDaBoSuoi", "env_creek_plants", false);
            complete &= creekPlants != null;
            complete &= Part(root, "RungTrenDoiXa", "env_far_forest", false) != null;
            int count = PlantForest(root);
            if (creekPlants != null) root.GetComponentInChildren<ForestDetail>().creekPlants = creekPlants.gameObject;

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
            ok &= Surface(surface, "Paper", "T_PaperFibre", 0.4f, 0.05f);
            // Gỗ xẻ có loài rõ ràng, màu thật nằm trong ảnh (build_wood.py): thông đỏ, vân sam, bạch dương.
            ok &= Surface(surface, "Pine", "T_Pine", 1.0f, 0.24f);
            ok &= Surface(surface, "Spruce", "T_Spruce", 1.0f, 0.12f);
            ok &= Surface(surface, "Birch", "T_Birch", 1.0f, 0.30f);
            if (File.Exists("Assets/Lucent/Art/Textures/T_Metal.png")) // có từ gói mưa trở đi
            {
                ok &= Surface(surface, "Metal", "T_Metal", 0.5f, 0.42f);
                Materials["Metal"].SetFloat("_Triplanar", 1f);
                Materials["Metal"].SetFloat("_Tiling", 6f);
                Shader pour = Shader.Find("Lucent/Pour");
                if (pour == null) { Debug.LogError("Lucent: thiếu shader Lucent/Pour"); return false; }
                Materials["Pour"] = GetMaterial(pour, "M_Pour");
                Shader trickle = Shader.Find("Lucent/Trickle");
                if (trickle == null) { Debug.LogError("Lucent: thiếu shader Lucent/Trickle"); return false; }
                Materials["Trickle"] = GetMaterial(trickle, "M_Trickle");
            }
            if (File.Exists("Assets/Lucent/Art/Textures/T_FoliageCrops.png")) // có từ gói luống trồng trở đi
            {
                Shader growing = Shader.Find("Lucent/Crop");
                if (growing == null) { Debug.LogError("Lucent: thiếu shader Lucent/Crop"); return false; }
                Material crop = Materials["Crop"] = GetMaterial(growing, "M_Crop");
                ok &= SurfaceTextures.Assign(crop, "T_FoliageCrops");
                crop.SetFloat("_Sway", 0.35f); // cây thấp, thân cứng: chỉ rung nhẹ
                ok &= Surface(surface, "Soil", "T_Soil", 1.0f, 0.0f);
                Materials["Soil"].SetFloat("_Porous", 1f); // đất hút nước, ướt thì sẫm chứ không bóng
                Materials["Soil"].SetFloat("_Triplanar", 1f);
                Materials["Soil"].SetFloat("_Tiling", 1.43f);
                ok &= Surface(surface, "WoodBed", "T_WoodBed", 1.2f, 0.06f); // gỗ khung luống: phơi nắng mưa, sẫm và cũ hơn gỗ nhà
                ok &= Surface(surface, "EndBed", "T_EndBed", 1.0f, 0.05f);
                Material twig = Materials["BarkTwig"] = GetMaterial(growing, "M_CropTwig");
                ok &= SurfaceTextures.Assign(twig, "T_BarkSpruce");
                twig.SetFloat("_Translucency", 0f);
                twig.SetFloat("_Sway", 0.35f);
                Material fruit = Materials["Fruit"] = GetMaterial(growing, "M_CropFruit"); // vỏ quả nhẵn bóng, màu lấy từ model
                ok &= SurfaceTextures.Assign(fruit, "T_CropFruit");
                fruit.SetFloat("_Translucency", 0.1f);
                fruit.SetFloat("_Sway", 0.35f);
                fruit.SetFloat("_Gloss", 1f);
            }
            Materials["Foliage"] = GetMaterial(foliage, "M_Foliage");
            ok &= SurfaceTextures.Assign(Materials["Foliage"], "T_Foliage");
            Shader forest = Shader.Find("Lucent/ForestGround");
            if (forest == null) { Debug.LogError("Lucent: thiếu shader Lucent/ForestGround"); return false; }
            Material floor = Materials["ForestGround"] = GetMaterial(forest, "M_ForestGround");
            ok &= SurfaceTextures.Assign(floor, "T_Litter", "_LitterTex", "_LitterNormal");
            ok &= SurfaceTextures.Assign(floor, "T_Moss", "_MossTex", "_MossNormal");
            ok &= SurfaceTextures.Assign(floor, "T_Path", "_DirtTex", "_DirtNormal");
            Shader water = Shader.Find("Lucent/Water"), track = Shader.Find("Lucent/Track");
            if (water == null || track == null) { Debug.LogError("Lucent: thiếu shader Lucent/Water hoặc Lucent/Track"); return false; }
            Materials["Water"] = GetMaterial(water, "M_Water");
            Material still = Materials["Still"] = GetMaterial(water, "M_BarrelWater"); // nước đứng trong thùng
            still.SetFloat("_FlowSpeed", 0.03f);
            still.SetFloat("_Wave", 0.30f);
            if (AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Lucent/Art/Textures/T_RiverStone.png") != null)
            {
                ok &= Surface(surface, "Boulder", "T_RiverStone", 1.1f, 0.16f); // tảng đá lõm ngoài sân
                Materials["Boulder"].SetFloat("_Triplanar", 1f);
                Materials["Boulder"].SetFloat("_Tiling", 2.1f);
                ok &= Surface(surface, "Moss", "T_Moss", 1.2f, 0f);
                Materials["Moss"].SetFloat("_Triplanar", 1f);
                Materials["Moss"].SetFloat("_Tiling", 4.2f);
                Materials["Moss"].SetFloat("_Porous", 1f);
                Material cup = Materials["Cup"] = GetMaterial(water, "M_CupWater"); // nước mưa đọng trong hõm đá
                cup.SetFloat("_FlowSpeed", 0f);
                cup.SetFloat("_Wave", 0.05f);
                cup.SetFloat("_Open", 1f);
                cup.SetColor("_DeepColor", new Color(0.030f, 0.034f, 0.026f, 1f));
            }
            Materials["Track"] = GetMaterial(track, "M_Track");
            Materials["Track"].SetFloat("_Strength", 1f);
            ok &= SurfaceTextures.Assign(Materials["Track"], "T_Track");
            Materials["Glass"] = GetMaterial(glass, "M_WindowGlass");
            Materials["Plant"] = GetMaterial(plant, "M_MeadowDandelion");
            Material feather = Materials["Feather"] = GetMaterial(plant, "M_Feather"); // lông vũ, lông tơ của ong
            feather.SetFloat("_Translucency", 0.14f);
            feather.SetFloat("_Gloss", 0.30f);
            Material wing = Materials["Wing"] = GetMaterial(plant, "M_ButterflyWing");
            wing.SetFloat("_Translucency", 0.75f);
            wing.SetFloat("_Gloss", 0.08f);
            Shader insect = Shader.Find("Lucent/InsectWing");
            if (insect == null) { Debug.LogError("Lucent: thiếu shader Lucent/InsectWing"); return false; }
            Materials["InsectWing"] = GetMaterial(insect, "M_BeeWing");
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

        private struct Tree
        {
            public string name, group;
            public int lod;
            public float x, z, scale, yaw, lean;
            public string File(int level) { return name + "_" + level; }
        }

        // Mỗi dòng: tên model, x, z, tỉ lệ, góc xoay, độ nghiêng về phía vườn, cụm.
        // Đuôi _0, _1, _2 của tên là mức chi tiết gần, vừa, xa. Cụm: V quanh vườn, T quanh trảng, C luôn giữ nguyên.
        private static List<Tree> ReadTrees()
        {
            List<Tree> trees = new List<Tree>();
            foreach (string line in File.ReadAllLines(TreeList))
            {
                string[] p = line.Trim().Split(' ');
                if (p.Length < 5) continue;
                trees.Add(new Tree
                {
                    name = p[0].Substring(0, p[0].Length - 2),
                    lod = p[0][p[0].Length - 1] - '0',
                    x = Number(p[1]), z = Number(p[2]), scale = Number(p[3]), yaw = Number(p[4]),
                    lean = p.Length > 5 ? Number(p[5]) : 0f,
                    group = p.Length > 6 ? p[6] : "C"
                });
            }
            return trees;
        }

        private static readonly Dictionary<string, Model> TreeModels = new Dictionary<string, Model>();

        private static Model TreeModel(string file)
        {
            Model model;
            if (!TreeModels.TryGetValue(file, out model))
                TreeModels[file] = model = File.Exists(Source + file + ".lmesh") ? Load(file) : null;
            return model;
        }

        private static int PlantForest(Transform root)
        {
            Transform forest = new GameObject("Rung").transform;
            forest.SetParent(root, false);
            TreeModels.Clear();
            ForestDetail detail = forest.gameObject.AddComponent<ForestDetail>();
            Transform always = Group(forest, "LuonVe");
            detail.gardenNear = Group(forest, "QuanhVuon_Ky").gameObject;
            detail.gardenFar = Group(forest, "QuanhVuon_Nhe").gameObject;
            detail.gladeNear = Group(forest, "QuanhTrang_Ky").gameObject;
            detail.gladeFar = Group(forest, "QuanhTrang_Nhe").gameObject;

            int count = 0;
            foreach (Tree tree in ReadTrees())
            {
                bool swaps = tree.lod < 2 && tree.group != "C";
                Transform near = !swaps ? always : tree.group == "V" ? detail.gardenNear.transform : detail.gladeNear.transform;
                if (!PlantTree(near, tree, tree.lod)) continue;
                if (swaps) PlantTree(tree.group == "V" ? detail.gardenFar.transform : detail.gladeFar.transform, tree, 2);
                count++;
            }
            detail.gardenFar.SetActive(false);
            detail.gladeFar.SetActive(false);
            return count;
        }

        private const float ShadowReach = 12f;

        private static bool PlantTree(Transform parent, Tree tree, int level)
        {
            Model model = TreeModel(tree.File(level));
            if (model == null) { Debug.LogError("Lucent: thiếu cây " + tree.File(level)); return false; }
            Model shadow = TreeModel(tree.File(level) + "_shadow");

            // Cây đứng sâu trong rừng: bóng của nó chỉ rơi lên cây khác, khỏi tính.
            bool casts = level < 2 && GrassGenerator.DistanceToWalkable(tree.x, tree.z) < ShadowReach;
            Transform t = Place(parent, tree.File(level), model, shadow == null && casts);
            // Cây nhìn thấy giữ đủ chi tiết, còn bóng đổ dùng một bản nhẹ hơn nhiều.
            if (shadow != null && casts)
                Place(t, "Bong", shadow, true).GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            t.localPosition = new Vector3(tree.x, 0f, tree.z);
            t.localScale = Vector3.one * tree.scale;
            Quaternion turn = Quaternion.Euler(0f, tree.yaw, 0f);
            if (tree.lean > 0f)
            {
                // Mọi cây nghiêng về đúng một điểm: ụ bồ công anh trong vườn.
                Vector3 home = new Vector3(PlantBed.CenterX - tree.x, 0f, PlantBed.CenterZ - tree.z).normalized;
                turn = Quaternion.AngleAxis(tree.lean, Vector3.Cross(Vector3.up, home)) * turn;
            }
            t.localRotation = turn;
            return true;
        }

        private static Transform Group(Transform parent, string name)
        {
            Transform t = new GameObject(name).transform;
            t.SetParent(parent, false);
            return t;
        }

        /// <summary>Gốc cây nằm trong hoặc sát chỗ đi được của chương 2. x, z là vị trí, y là bán kính.</summary>
        public static Vector3[] FindTrunks()
        {
            List<Vector3> trunks = new List<Vector3>();
            foreach (Tree tree in ReadTrees())
                if ((tree.z > 24f || tree.x > 24f) && Glade.Land(tree.x, tree.z) < 2.2f)
                    trunks.Add(new Vector3(tree.x, (tree.name.Contains("birch") ? 0.17f : 0.26f) * tree.scale, tree.z));
            return trunks.ToArray();
        }

        /// <summary>Mỗi loài lấy các cây đứng gần chỗ người chơi đi được, để cuốn sổ nhận ra.</summary>
        public static ChapterOne.SpeciesSpot[] FindSpecies()
        {
            List<ChapterOne.SpeciesSpot> spots = new List<ChapterOne.SpeciesSpot>();
            foreach (Tree tree in ReadTrees())
            {
                if (GrassGenerator.DistanceToWalkable(tree.x, tree.z) > 3.5f) continue;
                spots.Add(new ChapterOne.SpeciesSpot
                {
                    page = tree.name.Contains("birch") ? NotebookPage.Birch : tree.name.Contains("pine") ? NotebookPage.Pine : NotebookPage.Spruce,
                    position = new Vector3(tree.x, 0f, tree.z),
                    radius = 4f
                });
            }
            AddSpots(spots, "env_plant_spots.txt");
            AddSpots(spots, "env_creek_flowers.txt");
            return spots.ToArray();
        }

        // Cây thấp: đứng sát và nhìn xuống thì mới nhận ra.
        private static void AddSpots(List<ChapterOne.SpeciesSpot> spots, string file)
        {
            if (!File.Exists(Source + file)) { Debug.LogError("Lucent: thiếu " + Source + file); return; }
            foreach (string text in File.ReadAllLines(Source + file))
            {
                string[] p = text.Trim().Split(' ');
                if (p.Length < 3) continue;
                int at = p.Length - 3;
                NotebookPage page = at == 0 ? NotebookPage.ForgetMeNot : p[0] == "fern" ? NotebookPage.Fern : p[0] == "bilberry" ? NotebookPage.Bilberry
                    : p[0] == "sedge" ? NotebookPage.Sedge : NotebookPage.Moss;
                CultureInfo c = CultureInfo.InvariantCulture;
                float lift = page == NotebookPage.Fern ? 0.35f : page == NotebookPage.Moss ? 0f : 0.2f;
                spots.Add(new ChapterOne.SpeciesSpot
                {
                    page = page,
                    position = new Vector3(float.Parse(p[at], c), float.Parse(p[at + 1], c) + (at == 0 ? 0f : lift), float.Parse(p[at + 2], c)),
                    radius = page == NotebookPage.Fern ? 2.4f : 2f
                });
            }
        }

        private static float Number(string text) { return float.Parse(text, CultureInfo.InvariantCulture); }

        /// <summary>Thêm một model lẻ, dùng chung vật liệu với nhà và rừng.</summary>
        public static Transform AddModel(Transform root, string name, string file, bool castShadow = true)
        {
            return PrepareMaterials() ? Part(root, name, file, castShadow) : null;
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
