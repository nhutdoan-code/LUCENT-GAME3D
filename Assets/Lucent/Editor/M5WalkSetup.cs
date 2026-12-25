using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>M5 bước 1: đi bộ góc nhìn thứ nhất. Cổng rừng do menu M5.3 dựng. Menu: Lucent > M5.1. Chạy lại được.</summary>
    public static class M5WalkSetup
    {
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

            PlayerWalk player = cam.GetComponent<PlayerWalk>();
            if (player == null) player = cam.gameObject.AddComponent<PlayerWalk>();
            player.seat = cam.transform.position;
            game.player = player;
            EditorUtility.SetDirty(player);
            EditorUtility.SetDirty(game);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M5.1: đã gắn đi bộ.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
