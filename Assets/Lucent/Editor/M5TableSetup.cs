using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 9: bàn gieo trồng trên hiên. Menu: Lucent > M5.13. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5TableSetup
    {
        private const string RootName = "BanGieoTrong";
        // Thứ tự theo HomeSigns.seeds: tám cây con dâu tây, khoai giống, cành giâm, rồi nhúm 1 đến 4 hạt đậu.
        private static readonly string[] Files =
        {
            "seed_strawberry_1", "seed_strawberry_2", "seed_strawberry_3", "seed_strawberry_4", "seed_strawberry_5", "seed_strawberry_6", "seed_strawberry_7", "seed_strawberry_8",
            "seed_potato", "seed_currant", "seed_pea_1", "seed_pea_2", "seed_pea_3", "seed_pea_4"
        };

        [MenuItem("Lucent/M5.13 - Bàn gieo trồng")]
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

            M5StoneSetup.Build();
            if (game.garden == null || game.home == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;

            Transform table = M4HouseSetup.AddModel(root, "Ban", "porch_table");
            bool ok = table != null;
            if (ok) table.localPosition = new Vector3(PlantingTable.X, PlantingTable.Y, PlantingTable.Z);
            Transform rack = M4HouseSetup.AddModel(root, "Ro", "seed_basket"), hoop = M4HouseSetup.AddModel(root, "QuaiRo", "seed_basket_bail");
            ok &= rack != null && hoop != null;
            if (ok)
            {
                hoop.SetParent(rack, false);
                hoop.localPosition = new Vector3(0f, 0.125f, 0f);
                hoop.localRotation = Quaternion.Euler(-72f, 0f, 0f);
                rack.SetPositionAndRotation(new Vector3(PlantingTable.X + 0.47f, PlantingTable.Y + 0.780f, PlantingTable.Z - 0.020f), Quaternion.Euler(0f, 210f, 0f));
            }
            GuestPart[] seeds = new GuestPart[Files.Length];
            for (int i = 0; ok && i < Files.Length; i++) seeds[i] = M5GuestSetup.Part(root, Files[i], ref ok);
            if (ok)
            {
                game.home.seeds = seeds;
                game.table = root.gameObject.AddComponent<PlantingTable>();
                game.table.game = game;
                SeedBasket basket = root.gameObject.AddComponent<SeedBasket>();
                basket.game = game;
                basket.body = rack;
                basket.bail = hoop;
                game.table.basket = basket;
            }
            else Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);
            EditorUtility.SetDirty(game.home);

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.13: đã kê bàn gieo trồng trên hiên.");
            else Warn("Thiếu file của bàn gieo trồng. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
