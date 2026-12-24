using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>M4 bước 3: nhà, hàng rào, cây to và rừng xa. Menu: Lucent > M4.3. Chạy lại được.</summary>
    public static class M4HouseSetup
    {
        private const string Source = "SourceArt/Export/";
        private const string Folder = "Assets/Lucent/Art/Environment";
        private const string RootName = "NhaVaCay";

        private struct TreeSpot
        {
            public int kind;
            public float x, z, scale, yaw;
            public TreeSpot(int kind, float x, float z, float scale, float yaw)
            {
                this.kind = kind; this.x = x; this.z = z; this.scale = scale; this.yaw = yaw;
            }
        }

        // Loại 0: cây táo trong vườn. Loại 1 và 2: hai dáng cây đoạn ngoài hàng rào.
        private static readonly string[] TreeFiles = { "env_tree_apple", "env_tree_linden_1", "env_tree_linden_2" };
        private static readonly TreeSpot[] Trees =
        {
            new TreeSpot(0, 6.3f, 3f, 1f, 40f),
            new TreeSpot(1, -13f, 3f, 0.88f, 10f),
            new TreeSpot(2, -12f, -9f, 1f, 80f),
            new TreeSpot(2, 13f, -5f, 0.94f, 200f),
            new TreeSpot(1, 8f, -14f, 1.06f, 150f),
            new TreeSpot(2, 25f, 13f, 1.12f, 300f),
            new TreeSpot(1, -3f, 34f, 1.12f, 60f),
            new TreeSpot(2, 2f, 38f, 0.94f, 120f),
            new TreeSpot(1, -32f, 16f, 1.12f, 220f)
        };

        [MenuItem("Lucent/M4.3 - Nhà, hàng rào và cây to")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameObject blockout = GameObject.Find("Blockout_M1");
            if (scene.name != "Garden" || blockout == null) { Warn("Hãy mở scene Garden và chạy menu M1 trước."); return; }

            Shader solid = Shader.Find("Lucent/Stone");
            Shader leafy = Shader.Find("Lucent/Tree");
            Shader glassShader = Shader.Find("Lucent/WindowGlass");
            if (solid == null || leafy == null || glassShader == null) { Warn("Không tìm thấy shader của nhà hoặc cây."); return; }
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Lucent/Art", "Environment");

            Mesh house = Load("env_house"), glass = Load("env_house_glass"), fence = Load("env_fence"), forest = Load("env_far_forest");
            Mesh[] trees = new Mesh[TreeFiles.Length];
            bool complete = house != null && glass != null && fence != null && forest != null;
            for (int i = 0; i < trees.Length; i++)
            {
                trees[i] = Load(TreeFiles[i]);
                complete &= trees[i] != null;
            }
            if (!complete) { Warn("Thiếu file trong " + Source + ". Xem Console để biết file nào."); return; }

            Material houseMaterial = GetMaterial(solid, "M_House");
            houseMaterial.SetFloat("_Grain", 14f);
            houseMaterial.SetFloat("_GrainDistance", 26f);
            houseMaterial.SetFloat("_GrainAmount", 0.55f);
            houseMaterial.SetFloat("_Bump", 0.25f);
            Material fenceMaterial = GetMaterial(solid, "M_Fence");
            fenceMaterial.SetFloat("_Grain", 26f);
            fenceMaterial.SetFloat("_GrainDistance", 20f);
            fenceMaterial.SetFloat("_GrainAmount", 0.7f);
            fenceMaterial.SetFloat("_Bump", 0.35f);
            Material treeMaterial = GetMaterial(leafy, "M_Tree");
            Material forestMaterial = GetMaterial(leafy, "M_FarForest");
            forestMaterial.SetFloat("_Sway", 0f);
            Material glassMaterial = GetMaterial(glassShader, "M_WindowGlass");
            foreach (Material m in new[] { houseMaterial, fenceMaterial, treeMaterial, forestMaterial, glassMaterial })
                EditorUtility.SetDirty(m);

            foreach (string name in new[] { "Nha", "HangRao", "Cay" })
            {
                Transform old = blockout.transform.Find(name);
                if (old != null) old.gameObject.SetActive(false);
            }

            GameObject previous = GameObject.Find(RootName);
            if (previous != null) Object.DestroyImmediate(previous);
            Transform root = new GameObject(RootName).transform;

            Part(root, "Nha", house, houseMaterial, true);
            Part(root, "KinhCuaSo", glass, glassMaterial, false);
            Part(root, "HangRao", fence, fenceMaterial, true);
            Part(root, "RungXa", forest, forestMaterial, false);
            foreach (TreeSpot spot in Trees)
            {
                Transform t = Part(root, "Cay", trees[spot.kind], treeMaterial, true);
                t.localPosition = new Vector3(spot.x, 0f, spot.z);
                t.localRotation = Quaternion.Euler(0f, spot.yaw, 0f);
                t.localScale = Vector3.one * spot.scale;
            }

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.3: đã gắn nhà, hàng rào, cây to và rừng xa.");
        }

        private static Mesh Load(string file)
        {
            return LMeshImporter.Import(Source + file + ".lmesh", Folder + "/" + file + ".asset");
        }

        private static Transform Part(Transform root, string name, Mesh mesh, Material material, bool castShadow)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = castShadow ? ShadowCastingMode.On : ShadowCastingMode.Off;
            return go.transform;
        }

        private static Material GetMaterial(Shader shader, string name)
        {
            string path = Folder + "/" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
