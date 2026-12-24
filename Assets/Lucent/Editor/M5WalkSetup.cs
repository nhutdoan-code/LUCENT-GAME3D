using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>M5 bước 1: đi bộ góc nhìn thứ nhất và cổng rừng còn khóa. Menu: Lucent > M5.1. Chạy lại được.</summary>
    public static class M5WalkSetup
    {
        private const string GateName = "CongRung";

        [MenuItem("Lucent/M5.1 - Đi bộ trong vườn")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameController game = Object.FindObjectOfType<GameController>();
            Camera cam = Camera.main;
            if (scene.name != "Garden" || game == null || cam == null || game.meadow == null)
            {
                Warn("Hãy mở scene Garden và chạy menu M4.2, M4.3 trước.");
                return;
            }

            GameObject old = GameObject.Find(GateName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(GateName).transform;
            Transform gate = M4HouseSetup.AddModel(root, "CanhCong", "env_gate");
            if (gate == null) { Warn("Thiếu model cổng. Xem Console để biết file nào."); return; }
            // Gốc của cổng là bản lề, đặt cạnh cột trái, nên sau này chỉ cần xoay là cổng mở.
            root.position = new Vector3(-2.92f, 0f, 10f);

            PlayerWalk player = cam.GetComponent<PlayerWalk>();
            if (player == null) player = cam.gameObject.AddComponent<PlayerWalk>();
            player.seat = cam.transform.position;
            game.player = player;
            EditorUtility.SetDirty(player);
            EditorUtility.SetDirty(game);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M5.1: đã gắn đi bộ và cổng rừng.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
