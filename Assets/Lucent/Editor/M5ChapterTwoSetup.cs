using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 2, chương 2: lối mòn, trảng bạch dương, vòng hoa linnea. Menu: Lucent > M5.4. Chạy lại được.
    /// Tự dựng lại rừng và chương 1 trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5ChapterTwoSetup
    {
        private const string RootName = "Chuong2";
        private const string BrookPath = "Assets/Lucent/Audio/A_Brook.wav";

        [MenuItem("Lucent/M5.4 - Chương 2: rừng bạch dương")]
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

            M4HouseSetup.Build();
            M5ChapterOneSetup.Build();
            if (game.story == null) return; // menu M5.3 đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            ChapterTwo chapter = root.gameObject.AddComponent<ChapterTwo>();

            chapter.entryMist = game.story.GetComponentInChildren<MistBank>();
            Material mist = chapter.entryMist.GetComponent<MeshRenderer>().sharedMaterial;
            M5ChapterOneSetup.PlaceMist(root, "SuongCuoiTrang", mist, 60f, 69f);

            Transform ring = M4HouseSetup.AddModel(root, "VongHoaLinnea", "env_linnea_ring", false);
            Transform bed = M5ChapterOneSetup.Child(root, "MamLinnea", new Vector3(0.40f, 0.002f, 1.02f), 35f);
            Transform sprout = M4HouseSetup.AddModel(bed, "Mam", "env_linnea_sprout");
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(BrookPath);
            if (ring == null || sprout == null || clip == null)
            {
                Object.DestroyImmediate(root.gameObject);
                Warn("Thiếu file của chương 2. Hãy giải nén lại gói rồi xem Console để biết file nào.");
                return;
            }
            chapter.linneaRing = ring.gameObject;
            chapter.sprout = bed.gameObject;
            chapter.trunks = M4HouseSetup.FindTrunks();

            // Tiếng nước, chỉ nghe được khi đã vào trảng. Chương 3 điều khiển vị trí.
            AudioSource brook = M5ChapterOneSetup.Child(root, "TiengSuoi", new Vector3(34f, 0f, 74f), 0f).gameObject.AddComponent<AudioSource>();
            brook.clip = clip;
            brook.loop = true;
            brook.playOnAwake = false;
            brook.spatialBlend = 1f;
            brook.spread = 70f;
            brook.volume = 0.55f;
            brook.rolloffMode = AudioRolloffMode.Linear;
            brook.minDistance = 8f;
            brook.maxDistance = 40f;
            chapter.brook = brook;

            game.story.next = chapter;
            chapter.next = null; // chương 3 do menu M5.5 dựng
            EditorUtility.SetDirty(game.story);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M5.4: đã dựng chương 2.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
