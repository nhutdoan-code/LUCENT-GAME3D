using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>M5 bước 2, chương 1: cổng rừng có then, cuốn sổ trên hiên, sương cuối lối mòn. Menu: Lucent > M5.3. Chạy lại được.</summary>
    public static class M5ChapterOneSetup
    {
        private const string RootName = "Chuong1";
        private const string Folder = "Assets/Lucent/Art/Notebook/";
        private const string MistPath = "Assets/Lucent/Art/Environment/M_Mist.mat";

        // Cùng thứ tự với NotebookPage. Loài đã có tên thì có thêm ảnh _more.
        private static readonly string[] Pages =
        {
            "N_dandelion", "N_birch", "N_spruce", "N_pine", "N_ring", "N_linnea", "N_forget", "N_clover", "N_bilberry", "N_fern", "N_moss", "N_sedge"
        };

        private static readonly string[] Zones = { "N_zone_home", "N_zone_glade", "N_zone_creek", "N_zone_guest" };

        [MenuItem("Lucent/M5.3 - Chương 1: cổng rừng và cuốn sổ")]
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

            foreach (string name in new[] { RootName, "CongRung" }) // CongRung là cổng cũ, chưa có then riêng
            {
                GameObject old = GameObject.Find(name);
                if (old != null) Object.DestroyImmediate(old);
            }
            Transform root = new GameObject(RootName).transform;
            ChapterOne story = root.gameObject.AddComponent<ChapterOne>();

            // Gốc của cổng là bản lề, đặt cạnh cột trái.
            Transform hinge = Child(root, "CongRung", new Vector3(-2.92f, 0f, 10f), 0f);
            bool ok = M4HouseSetup.AddModel(hinge, "CanhCong", "env_gate") != null;
            Transform latch = M4HouseSetup.AddModel(hinge, "Then", "env_gate_latch");
            story.gate = hinge.gameObject.AddComponent<ForestGate>();
            story.gate.latch = latch;

            Transform stool = Child(root, "Ghe", new Vector3(0.75f, 0.515f, -9.0f), 6f);
            ok &= M4HouseSetup.AddModel(stool, "GheGo", "env_stool") != null;
            Transform book = Child(root, "CuonSo", new Vector3(0.72f, 0.515f + 0.418f, -8.99f), 24f);
            ok &= M4HouseSetup.AddModel(book, "So", "env_notebook") != null;
            story.bookOnStool = book.gameObject;

            story.guides = Child(root, "HatDanDuong", Vector3.zero, 0f).gameObject.AddComponent<GuideSeeds>();
            ok &= AddMist(root);

            story.notebook = root.gameObject.AddComponent<NotebookView>();
            ok &= FillNotebook(story.notebook);
            story.notebook.font = AssetDatabase.LoadAssetAtPath<Font>(Folder + "SquarePeg-Regular.ttf");
            ok &= latch != null && story.notebook.font != null;
            story.spots = M4HouseSetup.FindSpecies();

            // Font của bản sổ cũ, không còn dùng.
            AssetDatabase.DeleteAsset(Folder + "PatrickHand-Regular.ttf");
            AssetDatabase.DeleteAsset(Folder + "PatrickHand-OFL.txt");
            AssetDatabase.DeleteAsset(Folder + "N_index.png"); // trang đầu của sổ cũ, nay chia theo vùng
            AssetDatabase.DeleteAsset(Folder + "N_index_red.png");

            game.story = ok ? story : null;
            if (!ok) Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.3: đã dựng chương 1.");
            else Warn("Thiếu file của chương 1. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static bool FillNotebook(NotebookView book)
        {
            bool ok = (book.spread = Picture("N_spread")) != null;
            ok &= (book.cards = Picture("N_cards")) != null;
            ok &= (book.guestCards = Picture("N_guest_cards")) != null;
            ok &= (book.tabs = Picture("N_tabs")) != null;
            book.zoneInk = new Texture2D[Zones.Length];
            book.zoneRed = new Texture2D[Zones.Length];
            for (int i = 0; i < Zones.Length; i++) ok &= (book.zoneInk[i] = Picture(Zones[i])) != null;
            ok &= (book.zoneRed[NotebookZones.Home] = Picture("N_zone_home_red")) != null; // hai vùng rừng không có dòng mực đỏ
            ok &= (book.zoneRed[NotebookZones.Guests] = Picture("N_zone_guest_red")) != null;

            book.ink = new Texture2D[Pages.Length];
            book.redInk = new Texture2D[Pages.Length];
            book.more = new Texture2D[Pages.Length];
            for (int i = 0; i < Pages.Length; i++)
            {
                ok &= (book.ink[i] = Picture(Pages[i])) != null;
                ok &= (book.redInk[i] = Picture(Pages[i] + "_red")) != null;
                if ((NotebookPage)i == NotebookPage.Ring) continue; // loài chưa rõ, không có gì để ghi thêm
                ok &= (book.more[i] = Picture(Pages[i] + "_more")) != null;
            }
            return ok;
        }

        private static bool AddMist(Transform root)
        {
            Shader shader = Shader.Find("Lucent/Mist");
            if (shader == null) { Debug.LogError("Lucent: thiếu shader Lucent/Mist"); return false; }
            Material material = AssetDatabase.LoadAssetAtPath<Material>(MistPath);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, MistPath);
            }
            PlaceMist(root, "Suong", material, 28.5f, 40f);
            return true;
        }

        public static MistBank PlaceMist(Transform root, string name, Material material, float fromZ, float toZ)
        {
            MistBank mist = Child(root, name, Vector3.zero, 0f).gameObject.AddComponent<MistBank>();
            mist.fromZ = fromZ;
            mist.toZ = toZ;
            mist.GetComponent<MeshRenderer>().sharedMaterial = material;
            return mist;
        }

        private static Texture2D Picture(string name)
        {
            string path = Folder + name + ".png";
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) { Debug.LogError("Lucent: thiếu ảnh " + path); return null; }
            if (importer.npotScale != TextureImporterNPOTScale.None || importer.textureCompression != TextureImporterCompression.CompressedHQ)
            {
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.textureCompression = TextureImporterCompression.CompressedHQ; // giữ nét chữ mảnh
                importer.filterMode = FilterMode.Trilinear;
                importer.alphaIsTransparency = true;
                importer.mipmapEnabled = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        public static Transform Child(Transform root, string name, Vector3 position, float yaw)
        {
            Transform t = new GameObject(name).transform;
            t.SetParent(root, false);
            t.localPosition = position;
            t.localRotation = Quaternion.Euler(0f, yaw, 0f);
            return t;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
