using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 7: hai luống trồng ở sân trái. Menu: Lucent > M5.11. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5GardenSetup
    {
        private const string RootName = "LuongTrong";

        [MenuItem("Lucent/M5.11 - Luống trồng")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameController game = Object.FindObjectOfType<GameController>();
            if (scene.name != "Garden" || game == null || game.player == null)
            {
                Warn("Hãy mở scene Garden và chạy menu M5.1 trước.");
                return;
            }

            M5HandSetup.Build();
            if (game.hands == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;

            bool ok = Add(root, "Khung_A", "garden_bed_a") & Add(root, "Khung_B", "garden_bed_b");
            ok &= Add(root, "Dat_A", "garden_soil_a") & Add(root, "Dat_B", "garden_soil_b");
            MeshRenderer[] crops = new MeshRenderer[4];
            ok &= AddCrop(crops, root, "DauTay", "crop_strawberry", GardenBeds.Crop.Strawberry);
            ok &= AddCrop(crops, root, "KhoaiTay", "crop_potato", GardenBeds.Crop.Potato);
            ok &= AddCrop(crops, root, "LyChuaDen", "crop_currant", GardenBeds.Crop.Currant);
            ok &= AddCrop(crops, root, "DauHaLan", "crop_pea", GardenBeds.Crop.Pea);
            if (ok)
            {
                game.garden = root.gameObject.AddComponent<GardenView>();
                game.garden.crops = crops;
                game.garden.beds = new[] { root.Find("Khung_A").GetComponent<MeshRenderer>(), root.Find("Khung_B").GetComponent<MeshRenderer>() };
                game.garden.grounds = new[] { root.Find("Dat_A").GetComponent<MeshRenderer>(), root.Find("Dat_B").GetComponent<MeshRenderer>() };
            }
            else Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.11: đã dựng hai luống trồng ở sân trái.");
            else Warn("Thiếu file của phần luống trồng. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static bool Add(Transform root, string name, string file)
        {
            return M4HouseSetup.AddModel(root, name, file) != null;
        }

        private static bool AddCrop(MeshRenderer[] crops, Transform root, string name, string file, GardenBeds.Crop crop)
        {
            Transform t = M4HouseSetup.AddModel(root, name, file);
            if (t == null) return false;
            float x, z;
            GardenBeds.Plot(crop, out x, out z);
            t.localPosition = new Vector3(x, 0f, z);
            crops[(int)crop] = t.GetComponent<MeshRenderer>();
            return true;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
