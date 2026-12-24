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

            Shader solid = Shader.Find("Lucent/Stone");
            Shader leafy = Shader.Find("Lucent/Tree");
            Shader glassShader = Shader.Find("Lucent/WindowGlass");
            if (solid == null || leafy == null || glassShader == null) { Warn("Không tìm thấy shader của nhà hoặc cây."); return; }
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Lucent/Art", "Environment");

            Mesh house = Load("env_house"), glass = Load("env_house_glass"), fence = Load("env_fence");
            Mesh floor = Load("env_forest_floor"), undergrowth = Load("env_undergrowth"), hills = Load("env_far_forest");
            if (house == null || glass == null || fence == null || floor == null || undergrowth == null || hills == null
                || !File.Exists(TreeList))
            {
                Warn("Thiếu file trong " + Source + ". Xem Console để biết file nào.");
                return;
            }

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
            Material floorMaterial = GetMaterial(solid, "M_ForestFloor");
            floorMaterial.SetFloat("_Grain", 9f);
            floorMaterial.SetFloat("_GrainDistance", 30f);
            floorMaterial.SetFloat("_GrainAmount", 0.9f);
            floorMaterial.SetFloat("_Bump", 0.4f);
            Material treeMaterial = GetMaterial(leafy, "M_Tree");
            Material forestMaterial = GetMaterial(leafy, "M_FarForest");
            forestMaterial.SetFloat("_Sway", 0f);
            Material glassMaterial = GetMaterial(glassShader, "M_WindowGlass");
            foreach (Material m in new[] { houseMaterial, fenceMaterial, floorMaterial, treeMaterial, forestMaterial, glassMaterial })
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
            Part(root, "NenRung", floor, floorMaterial, false);
            Part(root, "DuongXiVaBuiThap", undergrowth, treeMaterial, false);
            Part(root, "RungTrenDoiXa", hills, forestMaterial, false);
            int count = PlantForest(root, treeMaterial);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.3: đã gắn nhà gỗ, hàng rào và rừng " + count + " cây.");
        }

        // Mỗi dòng: tên model, x, z, tỉ lệ, góc xoay. Đuôi _0, _1, _2 của tên là mức chi tiết gần, vừa, xa.
        private static int PlantForest(Transform root, Material material)
        {
            Transform forest = new GameObject("Rung").transform;
            forest.SetParent(root, false);
            Dictionary<string, Mesh> meshes = new Dictionary<string, Mesh>();
            int count = 0;
            foreach (string line in File.ReadAllLines(TreeList))
            {
                string[] p = line.Split(' ');
                if (p.Length != 5) continue;
                Mesh mesh;
                if (!meshes.TryGetValue(p[0], out mesh)) meshes[p[0]] = mesh = Load(p[0]);
                if (mesh == null) continue;

                bool castShadow = !p[0].EndsWith("_2");
                Transform t = Part(forest, p[0], mesh, material, castShadow);
                t.localPosition = new Vector3(Number(p[1]), 0f, Number(p[2]));
                t.localScale = Vector3.one * Number(p[3]);
                t.localRotation = Quaternion.Euler(0f, Number(p[4]), 0f);
                count++;
            }
            return count;
        }

        private static float Number(string text) { return float.Parse(text, CultureInfo.InvariantCulture); }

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
