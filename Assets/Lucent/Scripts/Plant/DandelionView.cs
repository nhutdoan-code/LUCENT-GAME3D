using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Hình tạm của bồ công anh bằng khối cơ bản, thay đổi liên tục qua 6 giai đoạn.
    /// Ở mốc M3 sẽ thay bằng model thật; luật chơi không đổi.
    /// </summary>
    public class DandelionView : MonoBehaviour
    {
        public Material leafMaterial, flowerMaterial, seedMaterial, puffMaterial;

        [Header("Do menu Lucent > M3 gán. Để trống thì dùng hình tạm")]
        public Mesh realFlowerMesh;
        public Mesh[] realLeafMeshes;
        public Mesh realStemMesh, realBudMesh, realReceptacleMesh, realSeedMesh, realSeedFarMesh;
        public Material realFlowerMaterial, realPlantMaterial, realSeedMaterial;

        private static readonly int CloseId = Shader.PropertyToID("_Close");
        private static readonly int TintId = Shader.PropertyToID("_Tint");

        // Lá thật: mỗi lá mọc lệch lá trước một góc vàng 137.5 độ cộng sai số, như ngoài tự nhiên.
        private static readonly float[] RealYawOffset = { 0f, 12f, -14f, 6f, 17f, -9f, -5f, 14f, -17f, 8f, 3f, -12f, 9f, -6f, 11f, -8f, 4f, -13f };
        private static readonly float[] RealLength = { 0.150f, 0.128f, 0.168f, 0.138f, 0.158f, 0.120f, 0.146f, 0.112f, 0.130f, 0.104f, 0.118f, 0.092f, 0.100f, 0.080f, 0.088f, 0.070f, 0.076f, 0.060f };
        private static readonly float[] RealRoll = { 8f, -12f, 5f, 14f, -9f, -4f, 11f, -15f, 6f, 10f, -7f, 13f, -11f, 4f, 9f, -14f, 7f, -6f };
        private const int SeedsPerHead = 120;
        private const float FlowerScale = 1.3f; // hoa gốc rộng khoảng 4 cm, thành hơn 5 cm

        // Góc và chiều dài lệch nhau để cụm lá không thành hình sao biển.
        private static readonly float[] LeafAngles = { 5f, 141f, 262f, 82f, 325f, 200f, 48f, 176f, 293f, 112f };
        private static readonly float[] LeafLengths = { 0.18f, 0.15f, 0.14f, 0.20f, 0.17f, 0.19f, 0.13f, 0.12f, 0.16f, 0.14f };
        private static readonly Color WiltedColor = new Color(0.45f, 0.36f, 0.16f);

        private Transform seed, stemPivot, stem, head, bud, flower, puff;
        private Transform[] leaves;
        private Transform realFlower;
        private Transform[] realLeaves;
        private Transform realStem, realBud, realReceptacle, realSeedHead, realSoilSeed;
        private Transform[] realSeeds;
        private Material realFlowerInstance, realPlantInstance;
        private Material greenInstance;
        private Color healthyColor;
        private float openAmount = 1f;

        public Vector3 HeadPosition { get { return head.position; } }
        public int SeedCount { get { return realSeeds == null ? 0 : realSeeds.Length; } }

        public void GetSeedPose(int index, out Vector3 position, out Quaternion rotation)
        {
            position = realSeeds[index].position;
            rotation = realSeeds[index].rotation;
        }

        private void Awake()
        {
            greenInstance = new Material(leafMaterial);
            healthyColor = greenInstance.GetColor("_BaseColor");

            seed = Part(PrimitiveType.Sphere, "Hat", transform, seedMaterial);

            leaves = new Transform[LeafAngles.Length];
            for (int i = 0; i < leaves.Length; i++)
            {
                leaves[i] = Pivot("La_" + (i + 1), transform);
                Transform blade = Part(PrimitiveType.Cube, "PhienLa", leaves[i], greenInstance);
                blade.localScale = new Vector3(0.035f, 0.004f, LeafLengths[i]);
                blade.localPosition = new Vector3(0f, 0f, LeafLengths[i] * 0.5f);
            }

            stemPivot = Pivot("Than", transform);
            stem = Part(PrimitiveType.Cylinder, "OngThan", stemPivot, greenInstance);
            head = Pivot("Dau", stemPivot);
            bud = Part(PrimitiveType.Sphere, "Nu", head, greenInstance);
            flower = Part(PrimitiveType.Sphere, "Hoa", head, flowerMaterial);
            puff = Part(PrimitiveType.Sphere, "CauHat", head, puffMaterial);
            CreateRealFlower();
            CreateRealPlant();
        }

        /// <param name="growth">0..5 từ DandelionSim.Growth</param>
        /// <param name="health">0..1</param>
        /// <param name="fade">0 là bình thường hoặc vừa thả hạt, 1 là cây cũ đã tàn hết</param>
        public void Show(float growth, float health, bool isNight, float windYaw, bool seedsGone, float fade)
        {
            // Sau khi hạt bay: cuống trơ đứng lại, héo từ từ, cuối cùng mới biến mất.
            float wilt = Mathf.Max(1f - health, Step(0.4f, 0.9f, fade));
            transform.localScale = Vector3.one * Mathf.Max(1f - Step(0.85f, 1f, fade), 0.001f);
            greenInstance.SetColor("_BaseColor", Color.Lerp(healthyColor, WiltedColor, wilt));

            // Hạt nằm trên đất rồi chìm dần khi cây con nhú lên.
            float seedSize = 1f - Step(0.7f, 1.2f, growth);
            seed.localScale = new Vector3(0.012f, 0.012f, 0.03f) * seedSize;
            seed.localPosition = new Vector3(0f, 0.004f, 0f);
            seed.gameObject.SetActive(seedSize > 0.01f && realSoilSeed == null);
            if (realSoilSeed != null)
            {
                realSoilSeed.gameObject.SetActive(seedSize > 0.01f);
                realSoilSeed.localScale = Vector3.one * Mathf.Max(seedSize, 0.001f);
            }

            if (HasRealPlant) ShowRealLeaves(growth, wilt);

            // Lá mọc lần lượt, không mọc cùng lúc.
            for (int i = 0; i < leaves.Length; i++)
            {
                if (HasRealPlant)
                {
                    leaves[i].gameObject.SetActive(false);
                    continue;
                }
                float start = 0.75f + i * 0.13f;
                float size = Step(start, start + 1.1f, growth);
                leaves[i].gameObject.SetActive(size > 0.01f);
                leaves[i].localScale = Vector3.one * Mathf.Max(size, 0.001f);
                float lift = Mathf.Lerp(18f + (i % 3) * 7f, 1f, wilt);
                leaves[i].localRotation = Quaternion.Euler(-lift, LeafAngles[i], 0f);
                leaves[i].localPosition = new Vector3(0f, 0.006f + i * 0.0008f, 0f);
            }

            float height = 0.05f * Step(2.7f, 3.2f, growth)
                         + 0.12f * Step(3.2f, 4.1f, growth)
                         + 0.07f * Step(4.6f, 5f, growth);
            bool hasStem = height > 0.003f;
            stemPivot.gameObject.SetActive(hasStem);
            stem.localScale = new Vector3(0.010f, Mathf.Max(height, 0.002f) * 0.5f, 0.010f);
            stem.localPosition = new Vector3(0f, height * 0.5f, 0f);
            head.localPosition = new Vector3(0f, height, 0f);
            stem.gameObject.SetActive(!HasRealPlant);
            if (HasRealPlant)
            {
                float thickness = Mathf.Lerp(0.75f, 1f, Step(3f, 4f, growth));
                realStem.localScale = new Vector3(thickness, Mathf.Max(height, 0.002f), thickness);
            }

            // Đung đưa theo gió, cúi xuống khi héo.
            float sway = 4f + 2.5f * Mathf.Sin(Time.time * 1.7f) + 1.2f * Mathf.Sin(Time.time * 3.9f);
            Vector3 windAxis = Quaternion.Euler(0f, windYaw, 0f) * Vector3.right;
            stemPivot.rotation = Quaternion.AngleAxis(sway + wilt * 55f, windAxis);

            // Bồ công anh thật khép hoa vào ban đêm.
            openAmount = Mathf.MoveTowards(openAmount, isNight ? 0.35f : 1f, Time.deltaTime * 0.25f);
            float bloom = Step(3.85f, 4.15f, growth) * (1f - Step(4.6f, 4.8f, growth));
            float budSize = Step(2.75f, 3.3f, growth) * (1f - Step(4.85f, 5f, growth));
            float puffSize = Step(4.85f, 5f, growth) * (seedsGone ? 1f - Step(0f, 0.1f, fade) : 1f);
            if (seedsGone) budSize = 0.6f; // đế hoa trơ còn lại trên cuống

            bud.localScale = new Vector3(0.022f, 0.030f, 0.022f) * budSize;
            float width = 0.055f * bloom * openAmount;
            flower.localScale = new Vector3(width, 0.028f * bloom, width);
            flower.localPosition = new Vector3(0f, 0.012f, 0f);
            puff.localScale = Vector3.one * (0.075f * puffSize);
            puff.localPosition = new Vector3(0f, 0.02f, 0f);

            // Hoa thật đã có sẵn lá bắc xanh, nên lúc nở không cần nụ tạm.
            bool budHidden = realFlower != null && IsBlooming(growth);
            bool hasSeedHead = realSeeds != null;
            bool budVisible = budSize > 0.01f && !budHidden && !(hasSeedHead && growth > 4.8f);
            bud.gameObject.SetActive(budVisible && !HasRealPlant);
            if (HasRealPlant)
            {
                realBud.gameObject.SetActive(budVisible);
                realBud.localScale = Vector3.one * Mathf.Max(budSize, 0.001f);
            }
            flower.gameObject.SetActive(realFlower == null && bloom > 0.01f);
            if (realFlower != null) ShowRealFlower(growth);
            puff.gameObject.SetActive(puffSize > 0.01f && !hasSeedHead);
            if (hasSeedHead) ShowSeedHead(growth, seedsGone);
        }

        private void CreateRealFlower()
        {
            if (realFlowerMesh == null || realFlowerMaterial == null) return;
            GameObject go = new GameObject("HoaThat");
            go.transform.SetParent(head, false);
            // Đế hoa nằm trên đầu cuống, hoa hơi nghiêng về phía người chơi.
            go.transform.localPosition = new Vector3(0f, 0.0045f, 0f);
            go.transform.localRotation = Quaternion.Euler(-22f, 0f, 0f);
            realFlowerInstance = new Material(realFlowerMaterial);
            go.AddComponent<MeshFilter>().sharedMesh = realFlowerMesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = realFlowerInstance;
            realFlower = go.transform;
        }

        private bool HasRealPlant { get { return realLeaves != null; } }

        private void CreateRealPlant()
        {
            if (realPlantMaterial == null || realStemMesh == null || realBudMesh == null
                || realLeafMeshes == null || realLeafMeshes.Length == 0) return;

            realPlantInstance = new Material(realPlantMaterial);
            realStem = MeshPart("CuongThat", stemPivot, realStemMesh, realPlantInstance);
            realBud = MeshPart("NuThat", head, realBudMesh, realPlantInstance);
            CreateSeedHead();
            realLeaves = new Transform[RealLength.Length];
            for (int i = 0; i < realLeaves.Length; i++)
                realLeaves[i] = MeshPart("LaThat_" + (i + 1), transform, realLeafMeshes[i % realLeafMeshes.Length], realPlantInstance);
        }

        private void CreateSeedHead()
        {
            if (realReceptacleMesh == null || realSeedMesh == null || realSeedMaterial == null) return;

            realReceptacle = MeshPart("DeHoa", head, realReceptacleMesh, realPlantInstance);
            realSoilSeed = MeshPart("HatTrenDat", transform, realSeedMesh, realSeedMaterial);
            realSoilSeed.localPosition = new Vector3(0f, 0.004f, 0f);
            realSoilSeed.localRotation = Quaternion.Euler(74f, 35f, 0f);

            realSeedHead = Pivot("CauHatThat", head);
            realSeedHead.localPosition = new Vector3(0f, 0.0022f, 0f);
            realSeeds = new Transform[SeedsPerHead];
            float lowest = Mathf.Cos(142f * Mathf.Deg2Rad); // chừa chỗ cho cuống
            for (int i = 0; i < SeedsPerHead; i++)
            {
                // Xếp xoắn ốc góc vàng như hạt thật, cộng chút sai lệch.
                float up = 1f - (i + 0.5f) / SeedsPerHead * (1f - lowest);
                float around = i * 2.39996f;
                float ring = Mathf.Sqrt(1f - up * up);
                Vector3 dir = new Vector3(Mathf.Cos(around) * ring, up, Mathf.Sin(around) * ring);
                dir += new Vector3(Random.Range(-0.05f, 0.05f), Random.Range(-0.05f, 0.05f), Random.Range(-0.05f, 0.05f));
                dir.Normalize();

                realSeeds[i] = MeshPart("Hat_" + (i + 1), realSeedHead, realSeedMesh, realSeedMaterial);
                realSeeds[i].localPosition = new Vector3(dir.x * 0.0050f, dir.y * 0.0038f, dir.z * 0.0050f);
                realSeeds[i].localRotation = Quaternion.FromToRotation(Vector3.up, dir)
                                             * Quaternion.Euler(0f, Random.Range(0f, 360f), 0f);
            }
        }

        // Cầu hạt bung ra ở cuối giai đoạn hoa. Khi thả, SeedFlight vẽ các hạt thay cho cây.
        private void ShowSeedHead(float growth, bool seedsGone)
        {
            float open = Step(4.8f, 5f, growth);
            realReceptacle.gameObject.SetActive(open > 0.01f);
            realReceptacle.localScale = Vector3.one * Mathf.Lerp(0.6f, 1f, open);
            realSeedHead.gameObject.SetActive(open > 0.01f && !seedsGone);
            realSeedHead.localScale = Vector3.one * Mathf.Lerp(0.3f, 1f, open);
        }

        // Lá non dựng đứng ở giữa, lá già ngả dần ra ngoài. Khi héo thì xẹp xuống và ngả nâu.
        private void ShowRealLeaves(float growth, float wilt)
        {
            realPlantInstance.SetColor(TintId, Color.Lerp(Color.white, new Color(1f, 0.68f, 0.50f), wilt));
            for (int i = 0; i < realLeaves.Length; i++)
            {
                float start = 0.75f + i * 0.15f;
                float size = Step(start, start + 1.1f, growth);
                realLeaves[i].gameObject.SetActive(size > 0.01f);
                if (size <= 0.01f) continue;

                float age = Step(start + 0.2f, start + 2.4f, growth);
                float lift = Mathf.Lerp(62f, 4f + i * 5 % 9, age);
                lift = Mathf.Lerp(lift, 1f, wilt * 0.85f);
                float flutter = Mathf.Sin(Time.time * 1.3f + i * 1.9f) * 1.2f * (1f - wilt);
                Quaternion rotation = Quaternion.Euler(-lift - flutter, i * 137.5f + RealYawOffset[i], RealRoll[i]);
                realLeaves[i].localRotation = rotation;
                realLeaves[i].localPosition = new Vector3(0f, 0.004f + i * 0.0005f, 0f) + rotation * Vector3.forward * 0.003f;
                // Lá héo mất nước nên mỏng và xẹp.
                float length = RealLength[i] * size;
                realLeaves[i].localScale = new Vector3(length * (1f - 0.25f * wilt), length * (1f - 0.45f * wilt), length);
            }
        }

        private static Transform MeshPart(string name, Transform parent, Mesh mesh, Material material)
        {
            Transform t = Pivot(name, parent);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterial = material;
            return t;
        }

        private static bool IsBlooming(float growth) { return growth > 3.85f && growth < 4.85f; }

        // Nở: cánh từ khép mở dần ra. Cuối đời hoa khép lại trước khi thành cầu hạt.
        private void ShowRealFlower(float growth)
        {
            realFlower.gameObject.SetActive(IsBlooming(growth));
            float opened = Step(3.88f, 4.2f, growth) * (1f - Step(4.6f, 4.83f, growth));
            float night = Mathf.InverseLerp(0.35f, 1f, openAmount);
            realFlowerInstance.SetFloat(CloseId, 1f - opened * Mathf.Lerp(0.25f, 1f, night));
            realFlower.localScale = Vector3.one * (FlowerScale * Mathf.Lerp(0.6f, 1f, opened));
        }

        private void OnDestroy()
        {
            if (realFlowerInstance != null) Destroy(realFlowerInstance);
            if (realPlantInstance != null) Destroy(realPlantInstance);
            if (greenInstance != null) Destroy(greenInstance);
        }

        private static float Step(float from, float to, float x)
        {
            return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(from, to, x));
        }

        private static Transform Pivot(string name, Transform parent)
        {
            Transform t = new GameObject(name).transform;
            t.SetParent(parent, false);
            return t;
        }

        private static Transform Part(PrimitiveType type, string name, Transform parent, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go.transform;
        }
    }
}
