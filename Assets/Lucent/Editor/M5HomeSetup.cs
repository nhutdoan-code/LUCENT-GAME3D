using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 3: chiếc ghế đổi đồ, dấu chân về nhà, hoa dương xỉ. Menu: Lucent > M5.7. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5HomeSetup
    {
        private const string RootName = "DauHieuONha";
        private const string SpotList = "SourceArt/Export/env_plant_spots.txt";
        private static readonly string[] Things = { "clover", "bilberry", "spruce", "pine", "fern", "birch", "forget", "stone" };

        [MenuItem("Lucent/M5.7 - Dấu hiệu ở nhà: chiếc ghế và dấu chân")]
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

            M5GuestSetup.Build();
            if (game.guests == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            HomeSigns home = root.gameObject.AddComponent<HomeSigns>();
            home.game = game;
            home.stool = game.story.transform.Find("Ghe");

            bool ok = home.stool != null;
            home.things = new GuestPart[Things.Length * 2];
            for (int i = 0; i < Things.Length; i++)
            {
                home.things[i] = M5GuestSetup.Part(root, "keep_" + Things[i], ref ok);
                home.things[Things.Length + i] = M5GuestSetup.Part(root, "keep_" + Things[i] + "_back", ref ok);
            }
            // Bậu cửa sổ cạnh chiếc ghế, dài 1,7 m.
            home.ledgeFrom = new Vector3(0.62f, 1.207f, -9.278f);
            home.ledgeStep = new Vector3(-0.20f, 0f, 0f);

            home.tracks = new GameObject[HomeRules.LastApproach];
            for (int i = 0; i < home.tracks.Length; i++)
            {
                Transform stage = M5ChapterOneSetup.Child(root, "DauChan_" + (i + 1), Vector3.zero, 0f);
                home.tracks[i] = stage.gameObject;
                ok &= M4HouseSetup.AddModel(stage, "Dau", "home_track_" + (i + 1), false) != null;
                if (i < 4) ok &= AddSprouts(stage, 8.8f - 4.1f * i);
                if (i != 2) continue;
                // Đứng lại cạnh cây một lúc rồi mới đi tiếp.
                Transform bed = M4HouseSetup.AddModel(stage, "CanhCay", "home_track_bed", false);
                ok &= bed != null;
                if (bed != null) bed.localPosition = new Vector3(0f, 0.008f, 0f);
            }

            Transform ring = M5ChapterOneSetup.Child(root, "VongMam", Vector3.zero, 0f);
            home.ring = ring.gameObject;
            for (int i = 0; i < 9; i++)
            {
                float a = i * Mathf.PI * 2f / 9f + 0.2f;
                Vector3 at = new Vector3(PlantBed.CenterX + Mathf.Sin(a) * 0.52f, 0f, PlantBed.CenterZ + Mathf.Cos(a) * 0.52f);
                at.y = PlantBed.HeightAt(at.x, at.z) + 0.002f;
                Transform place = M5ChapterOneSetup.Child(ring, "Mam_" + (i + 1), at, i * 137f);
                ok &= M4HouseSetup.AddModel(place, "Mam", "env_linnea_sprout", false) != null;
            }

            home.fernFlower = M5ChapterOneSetup.Child(root, "HoaDuongXi", FindFern(), 0f);
            Transform flower = M4HouseSetup.AddModel(home.fernFlower, "Hoa", "keep_fern_flower", false);
            ok &= flower != null;
            if (flower != null) flower.GetComponent<MeshRenderer>().sharedMaterial = PaleMaterial(flower.GetComponent<MeshRenderer>().sharedMaterial);

            game.home = ok ? home : null;
            if (!ok) Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.7: đã dựng các dấu hiệu ở nhà.");
            else Warn("Thiếu file của phần dấu hiệu ở nhà. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        // Vài mầm linnea mọc dọc mép lối đi, theo dấu chân.
        private static bool AddSprouts(Transform stage, float z)
        {
            bool ok = true;
            for (int i = 0; i < 3; i++)
            {
                float at = z - 1.15f * i, side = i % 2 == 0 ? 0.40f : -0.42f;
                Transform place = M5ChapterOneSetup.Child(stage, "Mam_" + (i + 1), new Vector3(GrassGenerator.PathCenter(at) + side, 0.004f, at), i * 137f + z * 40f);
                ok &= M4HouseSetup.AddModel(place, "Mam", "env_linnea_sprout", false) != null;
            }
            return ok;
        }

        // Bụi dương xỉ gần đầu lối mòn, đứng từ lối đi nhìn thấy được.
        private static Vector3 FindFern()
        {
            Vector3 best = new Vector3(3f, 0.42f, 33f);
            float bestScore = float.MaxValue;
            if (!File.Exists(SpotList)) return best;
            CultureInfo c = CultureInfo.InvariantCulture;
            foreach (string text in File.ReadAllLines(SpotList))
            {
                string[] p = text.Trim().Split(' ');
                if (p.Length != 4 || p[0] != "fern") continue;
                float x = float.Parse(p[1], c), y = float.Parse(p[2], c), z = float.Parse(p[3], c);
                float score = Mathf.Abs(z - 34f) + 3f * Mathf.Abs(Glade.TrailDistance(x, z) - 2.1f);
                if (score >= bestScore) continue;
                bestScore = score;
                best = new Vector3(x, y + 0.46f, z);
            }
            return best;
        }

        // Trắng nhạt, đủ sáng để từ xa thấy một đốm trong đêm chứ không rực lên.
        private static Material PaleMaterial(Material source)
        {
            const string path = "Assets/Lucent/Art/Environment/M_FernFlower.mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(source.shader);
                AssetDatabase.CreateAsset(m, path);
            }
            m.SetColor("_Tint", new Color(2.6f, 2.7f, 2.4f, 1f));
            m.SetFloat("_Translucency", 0.8f);
            EditorUtility.SetDirty(m);
            return m;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
