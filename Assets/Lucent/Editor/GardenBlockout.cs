using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M1: dựng khu vườn bằng khối thô để duyệt bố cục.
    /// Menu: Lucent > M1 - Dựng vườn khối thô. Chạy lại sẽ thay bản khối thô cũ.
    /// Đơn vị mét. Người chơi đứng ở (0, 0, 0), nhìn về +Z.
    /// </summary>
    public static class GardenBlockout
    {
        private const string RootName = "Blockout_M1";
        private const string MaterialFolder = "Assets/Lucent/Art/Blockout";
        private const float EyeHeight = 1.6f;

        // Khoảng rào: X từ -9 đến 9, Z từ -8 đến 10.
        private const float FenceX = 9f;
        private const float FenceBack = -8f;
        private const float FenceFront = 10f;

        private static Material grass, soil, wood, wall, roof, leaf, flower, path, dryLand, hill;

        [MenuItem("Lucent/M1 - Dựng vườn khối thô")]
        public static void Build()
        {
            if (EditorApplication.isPlaying)
            {
                EditorUtility.DisplayDialog("Lucent", "Hãy tắt Play trước.", "OK");
                return;
            }

            var scene = EditorSceneManager.GetActiveScene();
            if (scene.name != "Garden")
            {
                EditorUtility.DisplayDialog("Lucent", "Hãy mở scene Garden trước.", "OK");
                return;
            }

            Camera cam = Camera.main;
            if (cam == null)
            {
                EditorUtility.DisplayDialog("Lucent", "Không tìm thấy Main Camera trong scene.", "OK");
                return;
            }

            LoadMaterials();

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;

            BuildGround(root);
            BuildPlanter(root);
            BuildHouse(root);
            BuildFence(root);
            BuildSeedZones(root);
            BuildTreesAndHills(root);
            SetupCamera(cam);

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M1: đã dựng vườn khối thô và lưu scene Garden.");
        }

        private static void BuildGround(Transform root)
        {
            Transform g = Group(root, "Dat");
            Shape(PrimitiveType.Plane, "MatDat", g, Vector3.zero, new Vector3(30f, 1f, 30f), grass);
            Box("LoiDi", g, new Vector3(-2f, 0.02f, 1f), new Vector3(1.2f, 0.04f, 18f), path);
        }

        // Bồn gỗ cao để ngắm cây gần tầm mắt mà không cần cúi xuống đất.
        private static void BuildPlanter(Transform root)
        {
            Transform g = Group(root, "BonCay_BoCongAnh");
            g.localPosition = new Vector3(0f, 0f, 1.15f);
            Box("BonGo", g, new Vector3(0f, 0.375f, 0f), new Vector3(1.2f, 0.75f, 0.7f), wood);
            Box("DatTrong", g, new Vector3(0f, 0.75f, 0f), new Vector3(1.1f, 0.03f, 0.6f), soil);

            const float soilTop = 0.765f;
            Shape(PrimitiveType.Cylinder, "Than", g, new Vector3(0f, soilTop + 0.15f, 0f),
                new Vector3(0.012f, 0.15f, 0.012f), leaf);
            Shape(PrimitiveType.Sphere, "Hoa", g, new Vector3(0f, soilTop + 0.31f, 0f),
                new Vector3(0.05f, 0.03f, 0.05f), flower);

            // Góc và chiều dài lệch nhau để không thành hình sao biển.
            float[] angles = { 5f, 48f, 82f, 141f, 176f, 229f, 262f, 325f };
            float[] lengths = { 0.18f, 0.13f, 0.20f, 0.15f, 0.12f, 0.19f, 0.14f, 0.17f };
            for (int i = 0; i < angles.Length; i++)
            {
                Quaternion rot = Quaternion.Euler(-12f, angles[i], 0f);
                Vector3 pos = new Vector3(0f, soilTop + 0.01f, 0f) + rot * Vector3.forward * (lengths[i] * 0.5f);
                Box("La_" + (i + 1), g, pos, new Vector3(0.035f, 0.004f, lengths[i]), leaf, rot);
            }
        }

        // Nhà ở sau lưng người chơi, cửa quay về phía vườn (+Z).
        private static void BuildHouse(Transform root)
        {
            Transform g = Group(root, "Nha");
            g.localPosition = new Vector3(-2f, 0f, -10.5f);

            Box("Tuong", g, new Vector3(0f, 1.4f, 0f), new Vector3(6f, 2.8f, 5f), wall);
            // Khối vuông xoay 45 độ tạo hai đầu hồi tam giác, nửa dưới nằm trong tường.
            Box("DauHoi", g, new Vector3(0f, 2.8f, 0f), new Vector3(5.98f, 3.53f, 3.53f), wall,
                Quaternion.Euler(45f, 0f, 0f));
            Box("MaiTruoc", g, new Vector3(0f, 3.95f, 1.45f), new Vector3(6.8f, 0.15f, 4.2f), roof,
                Quaternion.Euler(45f, 0f, 0f));
            Box("MaiSau", g, new Vector3(0f, 3.95f, -1.45f), new Vector3(6.8f, 0.15f, 4.2f), roof,
                Quaternion.Euler(-45f, 0f, 0f));
            Box("OngKhoi", g, new Vector3(1.9f, 4.9f, -0.9f), new Vector3(0.6f, 1.8f, 0.6f), roof);

            Box("Cua", g, new Vector3(0f, 1f, 2.52f), new Vector3(1f, 2f, 0.08f), wood);
            Box("CuaSo_Trai", g, new Vector3(-1.9f, 1.5f, 2.52f), new Vector3(1f, 1f, 0.08f), wood);
            Box("CuaSo_Phai", g, new Vector3(1.9f, 1.5f, 2.52f), new Vector3(1f, 1f, 0.08f), wood);
        }

        private static void BuildFence(Transform root)
        {
            Transform g = Group(root, "HangRao");
            FenceRun(g, new Vector3(-FenceX, 0f, FenceBack), new Vector3(-FenceX, 0f, FenceFront));
            FenceRun(g, new Vector3(FenceX, 0f, FenceBack), new Vector3(FenceX, 0f, FenceFront));
            // Phía trước chừa cổng ở lối đi, phía sau chừa chỗ cho nhà.
            FenceRun(g, new Vector3(-FenceX, 0f, FenceFront), new Vector3(-3f, 0f, FenceFront));
            FenceRun(g, new Vector3(-1f, 0f, FenceFront), new Vector3(FenceX, 0f, FenceFront));
            FenceRun(g, new Vector3(-FenceX, 0f, FenceBack), new Vector3(-5f, 0f, FenceBack));
            FenceRun(g, new Vector3(1f, 0f, FenceBack), new Vector3(FenceX, 0f, FenceBack));
        }

        private static void FenceRun(Transform parent, Vector3 from, Vector3 to)
        {
            Vector3 dir = to - from;
            float length = dir.magnitude;
            Quaternion rot = Quaternion.LookRotation(dir);
            int spans = Mathf.Max(1, Mathf.RoundToInt(length / 2f));

            for (int i = 0; i <= spans; i++)
            {
                Vector3 p = Vector3.Lerp(from, to, i / (float)spans);
                Box("Cot", parent, p + Vector3.up * 0.5f, new Vector3(0.1f, 1f, 0.1f), wood, rot);
            }

            Vector3 mid = (from + to) * 0.5f;
            Box("Thanh", parent, mid + Vector3.up * 0.45f, new Vector3(0.05f, 0.1f, length), wood, rot);
            Box("Thanh", parent, mid + Vector3.up * 0.8f, new Vector3(0.05f, 0.1f, length), wood, rot);
        }

        // Hai vùng gieo hạt nằm trên gò để nhìn thấy được qua hàng rào.
        private static void BuildSeedZones(Transform root)
        {
            Transform g = Group(root, "VungGieoHat");
            SeedZone(g, "Vung_A_Phai", new Vector3(14f, 0f, 24f));
            SeedZone(g, "Vung_B_Trai", new Vector3(-18f, 0f, 20f));
        }

        private static void SeedZone(Transform parent, string name, Vector3 position)
        {
            Transform z = Group(parent, name);
            z.localPosition = position;
            Shape(PrimitiveType.Sphere, "Go", z, Vector3.zero, new Vector3(16f, 7f, 16f), grass);
            // Đất trống nằm ở sườn gò quay về phía người chơi (gốc tọa độ).
            Vector3 towardPlayer = -position.normalized * 3f;
            Shape(PrimitiveType.Sphere, "DatTrong", z, towardPlayer + Vector3.up * 1.3f,
                new Vector3(9f, 4.2f, 9f), dryLand);
        }

        private static void BuildTreesAndHills(Transform root)
        {
            Transform t = Group(root, "Cay");
            Tree(t, new Vector3(6.3f, 0f, 3f), 5.5f);
            Tree(t, new Vector3(-13f, 0f, 3f), 7f);
            Tree(t, new Vector3(-12f, 0f, -9f), 8f);
            Tree(t, new Vector3(13f, 0f, -5f), 7.5f);
            Tree(t, new Vector3(8f, 0f, -14f), 8.5f);
            Tree(t, new Vector3(25f, 0f, 13f), 9f);
            Tree(t, new Vector3(-3f, 0f, 34f), 9f);
            Tree(t, new Vector3(2f, 0f, 38f), 7.5f);
            Tree(t, new Vector3(-32f, 0f, 16f), 9f);

            Transform h = Group(root, "DoiXa");
            Shape(PrimitiveType.Sphere, "Doi_1", h, new Vector3(-45f, 0f, 90f), new Vector3(110f, 32f, 50f), hill);
            Shape(PrimitiveType.Sphere, "Doi_2", h, new Vector3(50f, 0f, 100f), new Vector3(130f, 42f, 50f), hill);
            Shape(PrimitiveType.Sphere, "Doi_3", h, new Vector3(110f, 0f, 5f), new Vector3(50f, 28f, 130f), hill);
            Shape(PrimitiveType.Sphere, "Doi_4", h, new Vector3(-110f, 0f, -5f), new Vector3(50f, 30f, 130f), hill);
            Shape(PrimitiveType.Sphere, "Doi_5", h, new Vector3(0f, 0f, -110f), new Vector3(160f, 34f, 50f), hill);
        }

        private static void Tree(Transform parent, Vector3 position, float height)
        {
            Transform t = Group(parent, "Cay");
            t.localPosition = position;
            float trunk = height * 0.45f;
            float crown = height * 0.65f;
            Shape(PrimitiveType.Cylinder, "Than", t, new Vector3(0f, trunk * 0.5f, 0f),
                new Vector3(height * 0.06f, trunk * 0.5f, height * 0.06f), wood);
            Shape(PrimitiveType.Sphere, "Tan", t, new Vector3(0f, height - crown * 0.5f, 0f),
                new Vector3(crown * 0.85f, crown, crown * 0.85f), leaf);
        }

        private static void SetupCamera(Camera cam)
        {
            cam.transform.SetPositionAndRotation(new Vector3(0f, EyeHeight, 0f), Quaternion.Euler(12f, 0f, 0f));
            cam.fieldOfView = 60f;
            cam.nearClipPlane = 0.05f;
            cam.farClipPlane = 500f;
            if (cam.GetComponent<FreeLookCamera>() == null)
                cam.gameObject.AddComponent<FreeLookCamera>();
        }

        private static void LoadMaterials()
        {
            EnsureFolder("Assets/Lucent", "Art");
            EnsureFolder("Assets/Lucent/Art", "Blockout");
            grass = Mat("Co", new Color(0.36f, 0.47f, 0.24f));
            soil = Mat("Dat", new Color(0.25f, 0.17f, 0.11f));
            wood = Mat("Go", new Color(0.42f, 0.31f, 0.21f));
            wall = Mat("Tuong", new Color(0.80f, 0.76f, 0.67f));
            roof = Mat("Mai", new Color(0.47f, 0.25f, 0.19f));
            leaf = Mat("La", new Color(0.24f, 0.38f, 0.17f));
            flower = Mat("HoaVang", new Color(0.93f, 0.74f, 0.10f));
            path = Mat("LoiDi", new Color(0.58f, 0.52f, 0.43f));
            dryLand = Mat("DatTrong", new Color(0.56f, 0.45f, 0.31f));
            hill = Mat("DoiXa", new Color(0.40f, 0.50f, 0.45f));
        }

        private static void EnsureFolder(string parent, string name)
        {
            if (!AssetDatabase.IsValidFolder(parent + "/" + name))
                AssetDatabase.CreateFolder(parent, name);
        }

        private static Material Mat(string name, Color color)
        {
            string assetPath = MaterialFolder + "/BO_" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
            if (m != null) return m;

            m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetColor("_BaseColor", color);
            m.SetFloat("_Smoothness", 0.1f);
            AssetDatabase.CreateAsset(m, assetPath);
            return m;
        }

        private static Transform Group(Transform parent, string name)
        {
            Transform t = new GameObject(name).transform;
            t.SetParent(parent, false);
            return t;
        }

        private static void Box(string name, Transform parent, Vector3 position, Vector3 scale, Material material,
            Quaternion? rotation = null)
        {
            Shape(PrimitiveType.Cube, name, parent, position, scale, material, rotation);
        }

        private static void Shape(PrimitiveType type, string name, Transform parent, Vector3 position, Vector3 scale,
            Material material, Quaternion? rotation = null)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localRotation = rotation ?? Quaternion.identity;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = material;
            Object.DestroyImmediate(go.GetComponent<Collider>());
        }
    }
}
