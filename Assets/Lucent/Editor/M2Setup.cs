using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// Gắn vòng chơi M2 vào khu vườn khối thô.
    /// Menu: Lucent > M2 - Gắn vòng chơi. Chạy lại được; sau khi dựng lại M1 thì phải chạy lại M2.
    /// </summary>
    public static class M2Setup
    {
        private const string RootName = "Game_M2";
        private const string MaterialFolder = "Assets/Lucent/Art/Blockout";

        [MenuItem("Lucent/M2 - Gắn vòng chơi")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            if (scene.name != "Garden") { Warn("Hãy mở scene Garden trước."); return; }

            GameObject blockout = GameObject.Find("Blockout_M1");
            if (blockout == null) { Warn("Chưa có vườn. Hãy chạy menu M1 trước."); return; }

            Transform planter = blockout.transform.Find("BonCay_BoCongAnh");
            Transform zoneA = blockout.transform.Find("VungGieoHat/Vung_A_Phai");
            Transform zoneB = blockout.transform.Find("VungGieoHat/Vung_B_Trai");
            Light sun = FindSun();
            if (planter == null || zoneA == null || zoneB == null || sun == null)
            {
                Warn("Scene thiếu bồn cây, vùng gieo hạt hoặc Directional Light. Hãy chạy lại menu M1.");
                return;
            }

            Material leaf = Load("BO_La"), flower = Load("BO_HoaVang"), soil = Load("BO_Dat"), wood = Load("BO_Go");
            if (leaf == null || flower == null || soil == null || wood == null)
            {
                Warn("Thiếu vật liệu khối thô. Hãy chạy lại menu M1.");
                return;
            }
            Material white = LoadOrCreateWhite();

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            GameObject root = new GameObject(RootName);

            HideOldPlant(planter);

            GameObject plant = Child(root.transform, "BoCongAnh");
            plant.transform.position = planter.TransformPoint(new Vector3(0f, 0.765f, 0f));
            DandelionView view = plant.AddComponent<DandelionView>();
            view.leafMaterial = leaf;
            view.flowerMaterial = flower;
            view.seedMaterial = wood;
            view.puffMaterial = white;

            GameObject clickArea = Child(root.transform, "VungBamVaoCay");
            clickArea.transform.position = planter.position;
            BoxCollider box = clickArea.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.62f, 0f);
            box.size = new Vector3(1.2f, 1.24f, 0.7f);

            SeedFlight flight = Child(root.transform, "HatBay").AddComponent<SeedFlight>();
            flight.seedMaterial = white;

            DayCycle day = Child(root.transform, "NgayDem").AddComponent<DayCycle>();
            day.sun = sun;

            GameHud hud = root.AddComponent<GameHud>();
            GameController game = root.AddComponent<GameController>();
            game.day = day;
            game.plantView = view;
            game.seedFlight = flight;
            game.plantCollider = box;
            game.windFlag = BuildFlag(root.transform, wood, flower);
            game.zones = new[]
            {
                SetupZone(zoneA, "gò phải", leaf, flower),
                SetupZone(zoneB, "gò trái", leaf, flower)
            };
            game.hud = hud;
            hud.game = game;

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M2: đã gắn vòng chơi và lưu scene Garden.");
        }

        private static SeedZone SetupZone(Transform zone, string displayName, Material leaf, Material flower)
        {
            SeedZone z = zone.GetComponent<SeedZone>();
            if (z == null) z = zone.gameObject.AddComponent<SeedZone>();
            z.displayName = displayName;
            z.patch = zone.Find("DatTrong").GetComponent<Renderer>();
            z.leafMaterial = leaf;
            z.flowerMaterial = flower;
            EditorUtility.SetDirty(z);
            return z;
        }

        // Cờ gió: lá cờ chỉ về phía gió thổi tới.
        private static Transform BuildFlag(Transform root, Material wood, Material cloth)
        {
            Transform flag = Child(root, "CoGio").transform;
            flag.position = new Vector3(1.4f, 0f, 6f);
            Part(PrimitiveType.Cylinder, "Cot", flag, new Vector3(0f, 1.2f, 0f), new Vector3(0.06f, 1.2f, 0.06f), wood);
            Transform pivot = Child(flag, "LaCo").transform;
            pivot.localPosition = new Vector3(0f, 2.2f, 0f);
            Part(PrimitiveType.Cube, "Vai", pivot, new Vector3(0f, 0f, 0.4f), new Vector3(0.04f, 0.3f, 0.8f), cloth);
            return pivot;
        }

        private static void HideOldPlant(Transform planter)
        {
            foreach (Transform child in planter)
                if (child.name == "Than" || child.name == "Hoa" || child.name.StartsWith("La_"))
                    child.gameObject.SetActive(false);
        }

        private static Light FindSun()
        {
            foreach (Light l in Object.FindObjectsOfType<Light>())
                if (l.type == LightType.Directional) return l;
            return null;
        }

        private static Material Load(string name)
        {
            return AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder + "/" + name + ".mat");
        }

        private static Material LoadOrCreateWhite()
        {
            Material m = Load("BO_HatTrang");
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetColor("_BaseColor", new Color(0.93f, 0.93f, 0.90f));
            m.SetFloat("_Smoothness", 0.1f);
            AssetDatabase.CreateAsset(m, MaterialFolder + "/BO_HatTrang.mat");
            return m;
        }

        private static GameObject Child(Transform parent, string name)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go;
        }

        private static void Part(PrimitiveType type, string name, Transform parent, Vector3 position, Vector3 scale, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = material;
        }

        private static void Warn(string text)
        {
            EditorUtility.DisplayDialog("Lucent", text, "OK");
        }
    }
}
