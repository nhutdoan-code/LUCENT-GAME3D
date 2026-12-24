using UnityEngine;

namespace Lucent
{
    /// <summary>Vùng đất trống trên gò. Nhận đủ hạt thì xanh lại và mọc hoa.</summary>
    public class SeedZone : MonoBehaviour
    {
        public string displayName = "Vùng";
        public Renderer patch;
        public GrassField grass;
        public Material leafMaterial, flowerMaterial;
        public Color aliveColor = new Color(0.33f, 0.50f, 0.20f);
        public int plantCount = 26;
        public float revealSeconds = 8f;

        private Material patchInstance;
        private Color dryColor, drySecondColor;
        private bool hasSecondColor;
        private Transform[] plants;
        private float shown, target;

        /// <summary>Hướng từ người chơi (gốc tọa độ) tới vùng này, tính bằng độ.</summary>
        public float Yaw
        {
            get { return Mathf.Atan2(patch.transform.position.x, patch.transform.position.z) * Mathf.Rad2Deg; }
        }

        private void Awake()
        {
            patchInstance = patch.material;
            dryColor = patchInstance.GetColor("_BaseColor");
            hasSecondColor = patchInstance.HasProperty("_SecondColor");
            if (hasSecondColor) drySecondColor = patchInstance.GetColor("_SecondColor");

            plants = new Transform[plantCount];
            for (int i = 0; i < plantCount; i++) plants[i] = CreatePlant(i);
            Refresh();
        }

        private void Update()
        {
            if (Mathf.Approximately(shown, target)) return;
            shown = Mathf.MoveTowards(shown, target, Time.deltaTime / revealSeconds);
            Refresh();
        }

        /// <param name="progress">0 là đất trống, 1 là xanh hoàn toàn.</param>
        public void SetProgress(float progress, bool instant)
        {
            target = Mathf.Clamp01(progress);
            if (!instant) return;
            shown = target;
            Refresh();
        }

        /// <summary>Một điểm ngẫu nhiên trên mặt đất trống, phía người chơi nhìn thấy.</summary>
        public Vector3 RandomSurfacePoint()
        {
            Vector3 toPlayer = -patch.transform.position;
            toPlayer.y = 0f;
            toPlayer.Normalize();
            Vector3 side = Vector3.Cross(Vector3.up, toPlayer);
            Vector3 dir = Vector3.up + toPlayer * Random.Range(-0.1f, 1.3f) + side * Random.Range(-0.9f, 0.9f);
            // Khối cầu gốc của Unity có bán kính 0.5.
            return patch.transform.TransformPoint(dir.normalized * 0.5f);
        }

        private void Refresh()
        {
            if (plants == null) return;
            patchInstance.SetColor("_BaseColor", Color.Lerp(dryColor, aliveColor, shown));
            if (hasSecondColor) patchInstance.SetColor("_SecondColor", Color.Lerp(drySecondColor, aliveColor * 0.85f, shown));
            if (grass != null) grass.SetZoneGrowth(patch, Mathf.SmoothStep(0f, 1f, shown));
            for (int i = 0; i < plants.Length; i++)
            {
                float start = 0.7f * i / plants.Length;
                float size = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(start, start + 0.3f, shown));
                plants[i].gameObject.SetActive(size > 0.01f);
                plants[i].localScale = Vector3.one * Mathf.Max(size, 0.001f);
            }
        }

        private Transform CreatePlant(int index)
        {
            Transform t = new GameObject("CayMoi_" + (index + 1)).transform;
            t.SetParent(transform, false);
            t.position = RandomSurfacePoint();
            float height = Random.Range(0.25f, 0.5f);

            // To hơn thật để thấy được từ xa, chỉ là hình tạm.
            Part(PrimitiveType.Sphere, t, new Vector3(0f, 0.05f, 0f), new Vector3(0.4f, 0.15f, 0.4f), leafMaterial);
            Part(PrimitiveType.Cylinder, t, new Vector3(0f, height * 0.5f, 0f), new Vector3(0.04f, height * 0.5f, 0.04f), leafMaterial);
            Part(PrimitiveType.Sphere, t, new Vector3(0f, height, 0f), new Vector3(0.2f, 0.12f, 0.2f), flowerMaterial);
            return t;
        }

        private static void Part(PrimitiveType type, Transform parent, Vector3 position, Vector3 scale, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = material;
        }
    }
}
