using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// Gắn vòng chơi M2 vào khu vườn khối thô.
    /// Menu: Lucent > M2 - Gắn vòng chơi. Chạy lại được; sau khi dựng lại M1 thì phải chạy lại M2.
    /// </summary>
    public static class M2Setup
    {
        private const string RootName = "Game_M2";

        [MenuItem("Lucent/M2 - Gắn vòng chơi")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            if (scene.name != "Garden") { Warn("Hãy mở scene Garden trước."); return; }

            GameObject blockout = GameObject.Find("Blockout_M1");
            if (blockout == null) { Warn("Chưa có vườn. Hãy chạy menu M1 trước."); return; }

            Transform planter = blockout.transform.Find("BonCay_BoCongAnh");
            Light sun = FindSun();
            if (planter == null || sun == null)
            {
                Warn("Scene thiếu bồn cây hoặc Directional Light. Hãy chạy lại menu M1.");
                return;
            }

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            GameObject root = new GameObject(RootName);

            HideOldPlant(planter);

            GameObject plant = Child(root.transform, "BoCongAnh");
            plant.transform.position = planter.TransformPoint(new Vector3(0f, 0.765f, 0f));
            DandelionView view = plant.AddComponent<DandelionView>();

            GameObject clickArea = Child(root.transform, "VungBamVaoCay");
            clickArea.transform.position = planter.position;
            BoxCollider box = clickArea.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.62f, 0f);
            box.size = new Vector3(1.2f, 1.24f, 0.7f);

            SeedFlight flight = Child(root.transform, "HatBay").AddComponent<SeedFlight>();

            DayCycle day = Child(root.transform, "NgayDem").AddComponent<DayCycle>();
            day.sun = sun;

            GameHud hud = root.AddComponent<GameHud>();
            GameController game = root.AddComponent<GameController>();
            game.day = day;
            game.plantView = view;
            game.seedFlight = flight;
            game.plantCollider = box;
            game.meadow = Child(root.transform, "BoCongAnhTrongVuon").AddComponent<MeadowFlowers>();
            game.hud = hud;
            hud.game = game;

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M2: đã gắn vòng chơi. Chạy tiếp lần lượt M3, M4.1, M4.2 và M4.3.");
        }

        private static void HideOldPlant(Transform planter)
        {
            foreach (Transform child in planter)
                if (child.name == "Than" || child.name == "Hoa" || child.name.StartsWith("La_"))
                    child.gameObject.SetActive(false);
        }

        private static Light FindSun()
        {
            foreach (Light l in Object.FindObjectsOfType<Light>())
                if (l.type == LightType.Directional) return l;
            return null;
        }

        private static GameObject Child(Transform parent, string name)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go;
        }

        private static void Warn(string text)
        {
            EditorUtility.DisplayDialog("Lucent", text, "OK");
        }
    }
}
