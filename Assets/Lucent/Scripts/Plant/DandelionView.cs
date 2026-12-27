using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Hình của bồ công anh, thay đổi liên tục theo growth 0..5. Trình tự theo cây thật:
    /// hạt, hai lá mầm, lá non hình thìa, lá xẻ thùy, nụ nằm sát giữa cụm lá, cuống vươn lên,
    /// hoa nở, hoa khép lại kết hạt và cuống ngả xuống, cuống dựng lên và cầu hạt bung ra.
    /// </summary>
    public class DandelionView : MonoBehaviour
    {
        [Header("Do menu Lucent > M3 gán")]
        public Mesh realFlowerMesh;
        public Mesh realStemMesh, realBudMesh, realClosedMesh, realReceptacleMesh;
        public Mesh realCotyledonMesh, realSeedMesh, realSeedFarMesh;
        public Mesh[] realYoungLeafMeshes, realLeafMeshes;
        public Material realFlowerMaterial, realPlantMaterial, realSeedMaterial;

        private static readonly int CloseId = Shader.PropertyToID("_Close");
        private static readonly int TintId = Shader.PropertyToID("_Tint");

        // Lá xếp theo thứ tự mọc. Vài lá đầu nhỏ và tròn, càng về sau càng dài và xẻ sâu,
        // những lá cuối còn non ở giữa cụm. Mỗi lá lệch lá trước một góc vàng 137.5 độ cộng sai số.
        private static readonly float[] LeafLength = { 0.030f, 0.036f, 0.050f, 0.068f, 0.088f, 0.112f, 0.134f, 0.150f, 0.166f, 0.152f, 0.160f, 0.142f, 0.150f, 0.128f, 0.134f, 0.112f, 0.118f, 0.096f, 0.084f, 0.068f };
        private static readonly float[] YawOffset = { 0f, 12f, -14f, 6f, 17f, -9f, -5f, 14f, -17f, 8f, 3f, -12f, 9f, -6f, 11f, -8f, 4f, -13f, 7f, -4f };
        private static readonly float[] Roll = { 4f, -6f, 5f, 9f, -9f, -4f, 11f, -15f, 6f, 10f, -7f, 13f, -11f, 4f, 9f, -14f, 7f, -6f, 5f, -8f };
        // Kiểu lá non của 5 lá đầu: hai lá hình thìa, một lá răng thưa, hai lá xẻ nông.
        private static readonly int[] YoungKind = { 0, 0, 1, 2, 2 };

        private const int SeedsPerHead = 120;
        private const float FlowerScale = 1.3f; // hoa gốc rộng khoảng 4 cm, thành hơn 5 cm
        private const float CotyledonLength = 0.010f;

        // Các mốc theo growth. Giai đoạn 4..5 gồm hoa nở, rồi khép lại kết hạt.
        private const float FlowerFrom = 3.92f;
        private const float FlowerUntil = 4.54f;
        private const float SeedHeadFrom = 4.84f;

        private Transform soilSeed, stemPivot, stem, head, bud, closedHead, flower, receptacle, seedHead;
        private Transform[] cotyledons, leaves, seeds;
        private Material plantInstance, cotyledonInstance, flowerInstance;
        private Mesh seedHeadMesh;
        private float openAmount = 1f;

        public Vector3 HeadPosition { get { return head.position; } }
        public int SeedCount { get { return seeds.Length; } }

        public void GetSeedPose(int index, out Vector3 position, out Quaternion rotation)
        {
            position = seeds[index].position;
            rotation = seeds[index].rotation;
        }

        private void Awake()
        {
            if (realFlowerMesh == null || realClosedMesh == null || realCotyledonMesh == null)
                Debug.LogError("Lucent: cây thiếu model. Hãy tắt Play và chạy menu Lucent > M3 - Đưa cây thật vào game.");

            plantInstance = new Material(realPlantMaterial);
            cotyledonInstance = new Material(realPlantMaterial);
            flowerInstance = new Material(realFlowerMaterial);

            soilSeed = Part("HatTrenDat", transform, realSeedMesh, realSeedMaterial);
            soilSeed.localPosition = new Vector3(0f, 0.004f, 0f);
            soilSeed.localRotation = Quaternion.Euler(74f, 35f, 0f);

            cotyledons = new Transform[2];
            for (int i = 0; i < 2; i++)
                cotyledons[i] = Part("LaMam_" + (i + 1), transform, realCotyledonMesh, cotyledonInstance);

            leaves = new Transform[LeafLength.Length];
            for (int i = 0; i < leaves.Length; i++)
            {
                Mesh mesh = i < YoungKind.Length
                    ? realYoungLeafMeshes[YoungKind[i]]
                    : realLeafMeshes[i % realLeafMeshes.Length];
                leaves[i] = Part("La_" + (i + 1), transform, mesh, plantInstance);
            }

            stemPivot = Pivot("Than", transform);
            stem = Part("Cuong", stemPivot, realStemMesh, plantInstance);
            head = Pivot("Dau", stemPivot);
            bud = Part("Nu", head, realBudMesh, plantInstance);
            closedHead = Part("HoaKhepKetHat", head, realClosedMesh, plantInstance);
            receptacle = Part("DeHoa", head, realReceptacleMesh, plantInstance);

            // Đế hoa nằm trên đầu cuống, hoa hơi nghiêng về phía người chơi.
            flower = Part("Hoa", head, realFlowerMesh, flowerInstance);
            flower.localPosition = new Vector3(0f, 0.0045f, 0f);
            flower.localRotation = Quaternion.Euler(-22f, 0f, 0f);

            CreateSeedHead();
        }

        /// <param name="growth">0..5 từ DandelionSim.Growth</param>
        /// <param name="health">0..1</param>
        /// <param name="fade">0 là bình thường hoặc vừa thả hạt, 1 là cây cũ đã tàn hết</param>
        /// <summary>Không khí đẫm nước thì chùm lông của các hạt khép lại, cầu hạt thu nhỏ thành một chỏm.</summary>
        public bool Damp { get; set; }
        private float shut;

        public void Show(float growth, float health, bool isNight, float windYaw, bool seedsGone, float fade)
        {
            // Sau khi hạt bay: cuống trơ đứng lại, héo từ từ, cuối cùng mới biến mất.
            float wilt = Mathf.Max(1f - health, Step(0.4f, 0.9f, fade));
            transform.localScale = Vector3.one * Mathf.Max(1f - Step(0.85f, 1f, fade), 0.001f);

            Color wiltTint = Color.Lerp(Color.white, new Color(1f, 0.68f, 0.50f), wilt);
            plantInstance.SetColor(TintId, wiltTint);
            flowerInstance.SetColor(TintId, wiltTint);

            Resize(soilSeed, 1f - Step(0.6f, 1.0f, growth));
            ShowCotyledons(growth, wilt);
            ShowLeaves(growth, wilt);
            ShowStem(growth, wilt, windYaw);
            ShowHead(growth, isNight, seedsGone);
        }

        // Hai lá mầm xòe ra trước tiên, sau vàng đi và rụng khi cụm lá đã lớn.
        private void ShowCotyledons(float growth, float wilt)
        {
            float size = Step(0.62f, 1.0f, growth) * (1f - Step(2.3f, 2.8f, growth));
            float yellow = Mathf.Max(wilt, Step(1.9f, 2.5f, growth));
            cotyledonInstance.SetColor(TintId, Color.Lerp(Color.white, new Color(1f, 0.80f, 0.40f), yellow));
            float lift = Mathf.Lerp(75f, 14f, Step(0.7f, 1.15f, growth)) * (1f - 0.9f * yellow);
            for (int i = 0; i < 2; i++)
            {
                Resize(cotyledons[i], CotyledonLength * size, 0.02f * CotyledonLength);
                cotyledons[i].localRotation = Quaternion.Euler(-lift, 65f + 180f * i, 0f);
                cotyledons[i].localPosition = new Vector3(0f, 0.004f, 0f);
            }
        }

        // Lá non dựng đứng ở giữa, lá già ngả dần ra ngoài. Khi héo thì xẹp xuống và ngả nâu.
        private void ShowLeaves(float growth, float wilt)
        {
            for (int i = 0; i < leaves.Length; i++)
            {
                float start = 0.95f + i * 0.13f;
                float size = Step(start, start + 1.0f, growth);
                // Mấy lá hình thìa đầu tiên tàn đi khi cụm lá trưởng thành.
                if (i < 3) size *= 1f - Step(2.6f + i * 0.15f, 3.1f + i * 0.15f, growth);
                float length = LeafLength[i] * size;
                leaves[i].gameObject.SetActive(size > 0.01f);
                if (size <= 0.01f) continue;

                float age = Step(start + 0.2f, start + 2.2f, growth);
                float lift = Mathf.Lerp(62f, 4f + i * 5 % 9, age);
                lift = Mathf.Lerp(lift, 1f, wilt * 0.85f);
                float flutter = Mathf.Sin(Time.time * 1.3f + i * 1.9f) * 1.2f * (1f - wilt);
                Quaternion rotation = Quaternion.Euler(-lift - flutter, i * 137.5f + YawOffset[i], Roll[i]);
                leaves[i].localRotation = rotation;
                leaves[i].localPosition = new Vector3(0f, 0.004f + i * 0.0005f, 0f) + rotation * Vector3.forward * 0.003f;
                // Lá héo mất nước nên hẹp và xẹp.
                leaves[i].localScale = new Vector3(length * (1f - 0.25f * wilt), length * (1f - 0.45f * wilt), length);
            }
        }

        private void ShowStem(float growth, float wilt, float windYaw)
        {
            // Nụ nằm sát đất giữa cụm lá một thời gian, rồi cuống mới vươn nhanh.
            // Lúc hạt chín, cuống dài thêm lần nữa để đưa hạt lên cao đón gió.
            float height = 0.012f * Step(2.55f, 2.9f, growth)
                         + 0.158f * Step(3.3f, 3.95f, growth)
                         + 0.070f * Step(4.70f, 4.93f, growth);
            stemPivot.gameObject.SetActive(height > 0.002f);
            float thickness = Mathf.Lerp(0.75f, 1f, Step(3.3f, 4f, growth));
            stem.localScale = new Vector3(thickness, Mathf.Max(height, 0.002f), thickness);
            head.localPosition = new Vector3(0f, height, 0f);

            // Hoa tàn thì cuống ngả sang bên, khi hạt chín lại dựng thẳng lên.
            float lean = 32f * Step(4.50f, 4.62f, growth) * (1f - Step(4.70f, 4.90f, growth));
            float sway = 4f + 2.5f * Mathf.Sin(Time.time * 1.7f) + 1.2f * Mathf.Sin(Time.time * 3.9f);
            Vector3 windAxis = Quaternion.Euler(0f, windYaw, 0f) * Vector3.right;
            Quaternion wind = Quaternion.AngleAxis(sway + wilt * 55f, windAxis);
            stemPivot.rotation = wind * Quaternion.Euler(0f, 0f, -lean);
        }

        private void ShowHead(float growth, bool isNight, bool seedsGone)
        {
            bool inFlower = growth >= FlowerFrom && growth < FlowerUntil;
            Resize(bud, growth < FlowerFrom ? Step(2.55f, 3.3f, growth) : 0f);
            Resize(closedHead, growth >= FlowerUntil && growth < SeedHeadFrom ? 1f : 0f);

            // Hoa mở ban ngày, khép ban đêm. Cuối đời khép hẳn lại để kết hạt.
            openAmount = Mathf.MoveTowards(openAmount, isNight ? 0.25f : 1f, Time.deltaTime * 0.25f);
            float opened = Step(FlowerFrom, 4.15f, growth) * (1f - Step(4.40f, FlowerUntil, growth));
            flower.gameObject.SetActive(inFlower);
            flower.localScale = Vector3.one * (FlowerScale * Mathf.Lerp(0.6f, 1f, opened));
            flowerInstance.SetFloat(CloseId, 1f - opened * openAmount);

            float ball = Step(SeedHeadFrom, 5f, growth);
            Resize(receptacle, growth >= SeedHeadFrom ? Mathf.Lerp(0.7f, 1f, ball) : 0f);
            // Khi thả, SeedFlight vẽ các hạt thay cho cây.
            Resize(seedHead, growth >= SeedHeadFrom && !seedsGone ? Mathf.Lerp(0.3f, 1f, ball) : 0f);
            shut = Mathf.MoveTowards(shut, Damp ? 1f : 0f, Time.deltaTime * 0.12f);
            float closed = Mathf.SmoothStep(0f, 1f, shut);
            Vector3 size = seedHead.localScale;
            seedHead.localScale = new Vector3(size.x * (1f - 0.52f * closed), size.y * (1f - 0.12f * closed), size.z * (1f - 0.52f * closed));
        }

        private void CreateSeedHead()
        {
            seedHead = Pivot("CauHat", head);
            seedHead.localPosition = new Vector3(0f, 0.0022f, 0f);
            seeds = new Transform[SeedsPerHead];
            CombineInstance[] parts = new CombineInstance[SeedsPerHead];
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

                // Chỉ là điểm đánh dấu chỗ hạt đậu, SeedFlight cần biết để hạt bay ra từ đúng chỗ.
                seeds[i] = Pivot("Hat_" + (i + 1), seedHead);
                seeds[i].localPosition = new Vector3(dir.x * 0.0050f, dir.y * 0.0038f, dir.z * 0.0050f);
                seeds[i].localRotation = Quaternion.FromToRotation(Vector3.up, dir)
                                         * Quaternion.Euler(0f, Random.Range(0f, 360f), 0f);
                parts[i].mesh = realSeedMesh;
                parts[i].transform = Matrix4x4.TRS(seeds[i].localPosition, seeds[i].localRotation, Vector3.one);
            }

            // Gộp 120 hạt thành một lưới để máy chỉ phải vẽ một lần.
            seedHeadMesh = new Mesh { name = "CauHat", indexFormat = IndexFormat.UInt32 };
            seedHeadMesh.CombineMeshes(parts, true, true);
            seedHead.gameObject.AddComponent<MeshFilter>().sharedMesh = seedHeadMesh;
            seedHead.gameObject.AddComponent<MeshRenderer>().sharedMaterial = realSeedMaterial;
        }

        private void OnDestroy()
        {
            if (seedHeadMesh != null) Destroy(seedHeadMesh);
            if (plantInstance != null) Destroy(plantInstance);
            if (cotyledonInstance != null) Destroy(cotyledonInstance);
            if (flowerInstance != null) Destroy(flowerInstance);
        }

        private static void Resize(Transform t, float size, float hideBelow = 0.01f)
        {
            bool visible = size > hideBelow;
            t.gameObject.SetActive(visible);
            if (visible) t.localScale = Vector3.one * size;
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

        private static Transform Part(string name, Transform parent, Mesh mesh, Material material)
        {
            Transform t = Pivot(name, parent);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterial = material;
            return t;
        }
    }
}
