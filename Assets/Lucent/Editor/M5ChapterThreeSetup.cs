using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 3, chương 3: lối thú, con suối, lưu ly nước. Menu: Lucent > M5.5. Chạy lại được.
    /// Tự dựng lại rừng, chương 1 và chương 2 trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5ChapterThreeSetup
    {
        private const string RootName = "Chuong3";
        private const string FlowerList = "SourceArt/Export/env_creek_flowers.txt";

        [MenuItem("Lucent/M5.5 - Chương 3: con suối")]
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
            M5ChapterTwoSetup.Build();
            if (game.story == null || game.story.next == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            ChapterThree chapter = root.gameObject.AddComponent<ChapterThree>();
            Material mist = game.story.next.entryMist.GetComponent<MeshRenderer>().sharedMaterial;

            // Sương che lối thú cho tới khi người chơi thấy mầm lạ ở nhà.
            chapter.trackMist = Mist(root, "SuongLoiThu", mist, 46, 3f, new Vector2(38f, 47f), new Vector2(32f, 43f), new Vector2(23.5f, 43.5f));
            // Hai đầu suối khuất trong sương.
            Mist(root, "SuongThuongNguon", mist, 26, 4f, new Vector2(38.5f, 74f), new Vector2(38.5f, 63f));
            Mist(root, "SuongHaNguon", mist, 26, 4f, new Vector2(38.5f, 22f), new Vector2(38.5f, 31f));

            Transform tracks = M5ChapterOneSetup.Child(root, "DauVet", Vector3.zero, 0f);
            Transform creek = M5ChapterOneSetup.Child(root, "Suoi", Vector3.zero, 0f);
            bool ok = M4HouseSetup.AddModel(tracks, "DauChan", "env_tracks", false) != null;
            ok &= M4HouseSetup.AddModel(tracks, "MamLinnea", "env_track_linnea", false) != null;
            ok &= M4HouseSetup.AddModel(creek, "Nuoc", "env_creek_water", false) != null;
            ok &= M4HouseSetup.AddModel(creek, "LuuLyNuoc", "env_forget_me_not", false) != null;
            ok &= File.Exists(FlowerList);
            if (!ok)
            {
                Object.DestroyImmediate(root.gameObject);
                Warn("Thiếu file của chương 3. Hãy giải nén lại gói rồi xem Console để biết file nào.");
                return;
            }

            chapter.tracks = tracks.gameObject;
            chapter.creekParts = creek.gameObject;
            chapter.drifting = M5ChapterOneSetup.Child(root, "HatTroiNguocDong", Vector3.zero, 0f).gameObject.AddComponent<DriftingSeeds>();
            chapter.flowers = ReadFlowers();

            game.story.next.next = chapter;
            EditorUtility.SetDirty(game.story.next);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M5.5: đã dựng chương 3.");
        }

        private static MistBank Mist(Transform root, string name, Material material, int puffs, float halfWidth, params Vector2[] line)
        {
            MistBank bank = M5ChapterOneSetup.PlaceMist(root, name, material, 0f, 0f);
            bank.line = line;
            bank.puffs = puffs;
            bank.halfWidth = halfWidth;
            return bank;
        }

        private static Vector3[] ReadFlowers()
        {
            List<Vector3> spots = new List<Vector3>();
            foreach (string text in File.ReadAllLines(FlowerList))
            {
                string[] p = text.Trim().Split(' ');
                if (p.Length == 3) spots.Add(new Vector3(Number(p[0]), Number(p[1]), Number(p[2])));
            }
            return spots.ToArray();
        }

        private static float Number(string text) { return float.Parse(text, CultureInfo.InvariantCulture); }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
