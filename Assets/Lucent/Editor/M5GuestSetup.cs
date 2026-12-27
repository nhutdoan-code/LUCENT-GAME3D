using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 2: chim, ong, bướm. Menu: Lucent > M5.6. Chạy lại được.
    /// Tự dựng lại rừng và cả ba chương trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5GuestSetup
    {
        private const string RootName = "KhachGheTham";
        private const string PerchList = "SourceArt/Export/env_perches.txt";

        [MenuItem("Lucent/M5.6 - Khách ghé thăm: chim, ong, bướm")]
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

            M5ChapterThreeSetup.Build();
            if (game.story == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            GameObject root = new GameObject(RootName);
            GuestFlock flock = root.AddComponent<GuestFlock>();
            flock.game = game;

            bool ok = true;
            flock.birdBody = Part(root.transform, "guest_bird_body", ref ok);
            flock.birdHead = Part(root.transform, "guest_bird_head", ref ok);
            flock.birdFolded = Part(root.transform, "guest_bird_wing_folded", ref ok);
            flock.birdOpen = Part(root.transform, "guest_bird_wing_open", ref ok);
            flock.birdLegs = Part(root.transform, "guest_bird_legs", ref ok);
            flock.beeBody = Part(root.transform, "guest_bee_body", ref ok);
            flock.beeWing = Part(root.transform, "guest_bee_wing", ref ok);
            flock.butterflyBody = Part(root.transform, "guest_butterfly_body", ref ok);
            flock.butterflyWing = Part(root.transform, "guest_butterfly_wing", ref ok);
            ok &= (flock.songs = Clip("A_Birds")) != null;
            ok &= (flock.twitter = Clip("A_Siskin")) != null;
            ok &= (flock.buzz = Clip("A_Bee")) != null;
            flock.perches = ReadPerches();
            ok &= flock.perches.Length > 0;

            game.guests = ok ? flock : null;
            if (!ok) Object.DestroyImmediate(root);
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.6: đã mời chim, ong, bướm tới vườn.");
            else Warn("Thiếu file của phần khách ghé thăm. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static GuestPart Part(Transform root, string file, ref bool ok)
        {
            Transform t = M4HouseSetup.AddModel(root, file, file, false);
            if (t == null) { ok = false; return new GuestPart(); }
            GuestPart part = new GuestPart { mesh = t.GetComponent<MeshFilter>().sharedMesh, materials = t.GetComponent<MeshRenderer>().sharedMaterials };
            Object.DestroyImmediate(t.gameObject);
            return part;
        }

        private static AudioClip Clip(string name)
        {
            string path = "Assets/Lucent/Audio/" + name + ".wav";
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (clip == null) Debug.LogError("Lucent: thiếu " + path);
            return clip;
        }

        private static Vector3[] ReadPerches()
        {
            List<Vector3> tops = new List<Vector3>();
            if (!File.Exists(PerchList)) { Debug.LogError("Lucent: thiếu " + PerchList); return tops.ToArray(); }
            foreach (string text in File.ReadAllLines(PerchList))
            {
                string[] p = text.Trim().Split(' ');
                if (p.Length == 3) tops.Add(new Vector3(Number(p[0]), Number(p[1]), Number(p[2])));
            }
            return tops.ToArray();
        }

        private static float Number(string text) { return float.Parse(text, CultureInfo.InvariantCulture); }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
