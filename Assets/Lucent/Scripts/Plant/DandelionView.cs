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

        // Góc và chiều dài lệch nhau để cụm lá không thành hình sao biển.
        private static readonly float[] LeafAngles = { 5f, 141f, 262f, 82f, 325f, 200f, 48f, 176f, 293f, 112f };
        private static readonly float[] LeafLengths = { 0.18f, 0.15f, 0.14f, 0.20f, 0.17f, 0.19f, 0.13f, 0.12f, 0.16f, 0.14f };
        private static readonly Color WiltedColor = new Color(0.45f, 0.36f, 0.16f);

        private Transform seed, stemPivot, stem, head, bud, flower, puff;
        private Transform[] leaves;
        private Material greenInstance;
        private Color healthyColor;
        private float openAmount = 1f;

        public Vector3 HeadPosition { get { return head.position; } }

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
            seed.gameObject.SetActive(seedSize > 0.01f);

            // Lá mọc lần lượt, không mọc cùng lúc.
            for (int i = 0; i < leaves.Length; i++)
            {
                float start = 0.75f + i * 0.13f;
                float size = Step(start, start + 1.1f, growth);
                leaves[i].gameObject.SetActive(size > 0.01f);
                leaves[i].localScale = Vector3.one * Mathf.Max(size, 0.001f);
                float lift = Mathf.Lerp(18f + (i % 3) * 7f, 1f, wilt);
                leaves[i].localRotation = Quaternion.Euler(-lift, LeafAngles[i], 0f);
                leaves[i].localPosition = new Vector3(0f, 0.006f + i * 0.0008f, 0f);
            }

            float height = 0.10f * Step(2.7f, 3.2f, growth)
                         + 0.18f * Step(3.2f, 4.1f, growth)
                         + 0.05f * Step(4.6f, 5f, growth);
            bool hasStem = height > 0.003f;
            stemPivot.gameObject.SetActive(hasStem);
            stem.localScale = new Vector3(0.010f, Mathf.Max(height, 0.002f) * 0.5f, 0.010f);
            stem.localPosition = new Vector3(0f, height * 0.5f, 0f);
            head.localPosition = new Vector3(0f, height, 0f);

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

            bud.gameObject.SetActive(budSize > 0.01f);
            flower.gameObject.SetActive(bloom > 0.01f);
            puff.gameObject.SetActive(puffSize > 0.01f);
        }

        private void OnDestroy()
        {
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
