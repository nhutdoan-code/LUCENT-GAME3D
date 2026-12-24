using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>M5: giảm tải cho máy. Menu: Lucent > M5.2. Chạy lại được.</summary>
    public static class M5PerfSetup
    {
        [MenuItem("Lucent/M5.2 - Tối ưu tốc độ")]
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

            M4LightSetup.ApplyQuality();
            M4HouseSetup.Build(); // trồng lại rừng, lần này bóng đổ dùng bản nhẹ

            if (game.GetComponent<PerfReadout>() == null) game.gameObject.AddComponent<PerfReadout>();
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M5.2: đã giảm tải. Bấm Play rồi nhấn F3 để xem tốc độ.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
