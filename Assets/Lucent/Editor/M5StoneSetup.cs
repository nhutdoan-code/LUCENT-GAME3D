using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 8: tảng đá lõm cạnh lối đi. Menu: Lucent > M5.12. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5StoneSetup
    {
        private const string RootName = "TangDaLom";

        [MenuItem("Lucent/M5.12 - Tảng đá lõm")]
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

            M5GardenSetup.Build();
            if (game.garden == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            root.SetPositionAndRotation(new Vector3(OfferingStone.X, 0f, OfferingStone.Z), Quaternion.Euler(0f, OfferingStone.Yaw, 0f));

            bool ok = M4HouseSetup.AddModel(root, "Da", "offering_stone") != null;
            OfferingView view = root.gameObject.AddComponent<OfferingView>();
            view.game = game;
            view.pools = new Transform[OfferingStone.Cups.Length];
            for (int i = 0; ok && i < view.pools.Length; i++)
            {
                view.pools[i] = M4HouseSetup.AddModel(root, "Nuoc_" + (i + 1), "offering_water", false);
                ok = view.pools[i] != null;
                if (ok) view.pools[i].gameObject.SetActive(false);
            }
            if (!ok) Object.DestroyImmediate(root.gameObject);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.12: đã đặt tảng đá lõm cạnh lối đi.");
            else Warn("Thiếu file của tảng đá. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
