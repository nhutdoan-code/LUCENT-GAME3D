using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>M4 bước 2: mặt đất, lối đi, cỏ, gò trồng cây và sỏi đá. Menu: Lucent > M4.2. Chạy lại được.</summary>
    public static class M4GroundSetup
    {
        // Người chơi ngồi trên cỏ, tầm mắt thấp để ngắm cây mọc dưới đất.
        private const float SeatedEyeHeight = 0.95f;
        private const float StartPitch = 16f;
        private const string Folder = "Assets/Lucent/Art/Ground";

        [MenuItem("Lucent/M4.2 - Mặt đất và cỏ")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameObject blockout = GameObject.Find("Blockout_M1");
            GameController game = Object.FindObjectOfType<GameController>();
            if (scene.name != "Garden" || blockout == null || game == null) { Warn("Hãy mở scene Garden và chạy menu M1, M2 trước."); return; }

            Shader groundShader = Shader.Find("Lucent/Ground");
            Shader grassShader = Shader.Find("Lucent/Grass");
            Shader stoneShader = Shader.Find("Lucent/Stone");
            if (groundShader == null || grassShader == null || stoneShader == null) { Warn("Không tìm thấy shader mặt đất, cỏ hoặc đá."); return; }
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Lucent/Art", "Ground");

            Color grassFar = new Color(0.36f, 0.45f, 0.20f);
            Material meadow = Ground(groundShader, "M_Meadow", new Color(0.29f, 0.34f, 0.17f), new Color(0.34f, 0.33f, 0.19f), grassFar, 1f, 1f, 3f, 0.35f);
            Material mound = Ground(groundShader, "M_Mound", new Color(0.29f, 0.34f, 0.17f), new Color(0.34f, 0.33f, 0.19f), grassFar, 1f, 0f, 3f, 0.35f);
            Material bare = Ground(groundShader, "M_BareSoil", new Color(0.50f, 0.41f, 0.30f), new Color(0.42f, 0.33f, 0.23f), Color.white, 0f, 0f, 3.5f, 0.6f);
            meadow.SetColor("_PatchColor", new Color(0.41f, 0.31f, 0.22f));
            meadow.SetVector("_Patch", new Vector4(PlantBed.CenterX, PlantBed.CenterZ, 0.36f, 0f));
            Material hills = Ground(groundShader, "M_FarHills", new Color(0.35f, 0.44f, 0.24f), new Color(0.26f, 0.37f, 0.21f), Color.white, 0f, 0f, 0.35f, 0f);

            Transform root = blockout.transform;
            SetMaterial(root, "Dat/MatDat", meadow);
            Transform planter = root.Find("BonCay_BoCongAnh");
            if (planter != null) planter.gameObject.SetActive(false);
            BuildPlantBed(game, meadow, GetMaterial(stoneShader, "M_Stone"));
            string[] zoneNames = { "VungGieoHat/Vung_A_Phai", "VungGieoHat/Vung_B_Trai" };
            Transform[] moundShapes = new Transform[2];
            Transform[] bareShapes = new Transform[2];
            for (int i = 0; i < 2; i++)
            {
                moundShapes[i] = SetMaterial(root, zoneNames[i] + "/Go", mound);
                bareShapes[i] = SetMaterial(root, zoneNames[i] + "/DatTrong", bare);
            }
            Transform far = root.Find("DoiXa");
            if (far != null)
                foreach (Renderer r in far.GetComponentsInChildren<Renderer>()) r.sharedMaterial = hills;
            // Lối đi bằng khối hộp được thay bằng lối đi vẽ ngay trên mặt đất.
            Transform oldPath = root.Find("Dat/LoiDi");
            if (oldPath != null) oldPath.gameObject.SetActive(false);

            GrassField old = Object.FindObjectOfType<GrassField>();
            if (old != null) Object.DestroyImmediate(old.gameObject);
            GrassField field = new GameObject("ThamCo").AddComponent<GrassField>();
            field.grassMaterial = GetMaterial(grassShader, "M_Grass");
            field.mounds = moundShapes;
            field.bareGround = bareShapes;

            game.grass = field;
            EditorUtility.SetDirty(game);
            foreach (SeedZone zone in game.zones)
            {
                zone.grass = field;
                zone.aliveColor = new Color(0.29f, 0.34f, 0.17f);
                EditorUtility.SetDirty(zone);
            }

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.2: đã gắn mặt đất, cỏ, gò trồng cây và sỏi đá. Các phần này chỉ hiện khi bấm Play.");
        }

        private static void BuildPlantBed(GameController game, Material ground, Material stone)
        {
            PlantBedField old = Object.FindObjectOfType<PlantBedField>();
            if (old != null) Object.DestroyImmediate(old.gameObject);
            PlantBedField bed = new GameObject("GoTrongCay").AddComponent<PlantBedField>();
            bed.groundMaterial = ground;
            bed.stoneMaterial = stone;

            Vector3 top = new Vector3(PlantBed.CenterX, PlantBed.HeightAt(PlantBed.CenterX, PlantBed.CenterZ), PlantBed.CenterZ);
            game.plantView.transform.position = top;
            EditorUtility.SetDirty(game.plantView.transform);

            BoxCollider click = game.plantCollider as BoxCollider;
            if (click != null)
            {
                click.transform.position = top;
                click.center = new Vector3(0f, 0.12f, 0f);
                click.size = new Vector3(0.5f, 0.5f, 0.5f);
                EditorUtility.SetDirty(click);
            }

            Camera cam = Camera.main;
            if (cam == null) return;
            cam.transform.position = new Vector3(0f, SeatedEyeHeight, 0f);
            cam.transform.rotation = Quaternion.Euler(StartPitch, 0f, 0f);
            EditorUtility.SetDirty(cam.transform);
            FreeLookCamera look = cam.GetComponent<FreeLookCamera>();
            if (look == null) return;
            SerializedObject so = new SerializedObject(look);
            so.FindProperty("startPitch").floatValue = StartPitch;
            so.ApplyModifiedProperties();
        }

        private static Material Ground(Shader shader, string name, Color main, Color second, Color far,
            float farAmount, float path, float scale, float bump)
        {
            Material m = GetMaterial(shader, name);
            m.SetColor("_BaseColor", main);
            m.SetColor("_SecondColor", second);
            m.SetColor("_FarColor", far);
            m.SetFloat("_FarAmount", farAmount);
            m.SetFloat("_PathAmount", path);
            m.SetFloat("_Scale", scale);
            m.SetFloat("_Bump", bump);
            EditorUtility.SetDirty(m);
            return m;
        }

        private static Material GetMaterial(Shader shader, string name)
        {
            string path = Folder + "/" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static Transform SetMaterial(Transform root, string path, Material material)
        {
            Transform t = root.Find(path);
            if (t == null) { Debug.LogError("Lucent M4.2: không tìm thấy " + path); return null; }
            t.GetComponent<Renderer>().sharedMaterial = material;
            return t;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
