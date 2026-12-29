using System;
using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    [Serializable]
    public struct MeadowFlower
    {
        public float x, z;
        public float age; // giây; âm nghĩa là hạt còn đang bay tới
        public float withering; // 0 là đang sống, lên tới 1 thì cây tàn hẳn
    }

    /// <summary>Những cây bồ công anh mới mọc lên ở nơi hạt rơi xuống, làm khu vườn nở vàng dần.</summary>
    public class MeadowFlowers : MonoBehaviour
    {
        // Hạt nhiều nhưng ít hạt nảy mầm, và khu vườn chỉ nuôi được chừng này cây. Cây già nhường chỗ cho cây mới.
        private const int Capacity = 10;
        private const float WitherSeconds = 45f;
        private const float GrowSeconds = 75f;
        private const float MinSpacing = 0.95f;
        private const float BloomHeight = 0.142f; // phải khớp với meadow_dandelion() trong build_environment.py

        [Header("Do menu Lucent > M4.3 gán")]
        public Mesh flowerMesh;
        public Material flowerMaterial;

        private readonly List<MeadowFlower> flowers = new List<MeadowFlower>();
        private readonly List<Transform> bodies = new List<Transform>();

        /// <summary>Số cây đã nhú lên khỏi mặt đất.</summary>
        public int Count { get; private set; }

        public MeadowFlower[] Snapshot() { return flowers.ToArray(); }

        public void Restore(MeadowFlower[] saved)
        {
            foreach (Transform t in bodies) Destroy(t.gameObject);
            bodies.Clear();
            flowers.Clear();
            if (saved != null)
                foreach (MeadowFlower f in saved)
                    if (!GardenBeds.Covers(f.x, f.z, 0.10f) && !OfferingStone.Covers(f.x, f.z, 0.10f)) Add(f); // bản lưu cũ có thể có hoa đúng chỗ nay là luống trồng hay tảng đá
            Refresh();
        }

        /// <param name="secondsToLand">Số giây nữa hạt mới chạm đất.</param>
        /// <returns>false nếu chỗ này không mọc được.</returns>
        public bool Sow(float x, float z, float secondsToLand)
        {
            if (!ForestClearing.CanGrowFlower(x, z)) return false;
            foreach (MeadowFlower f in flowers)
                if ((f.x - x) * (f.x - x) + (f.z - z) * (f.z - z) < MinSpacing * MinSpacing) return false;
            Add(new MeadowFlower { x = x, z = z, age = -secondsToLand });
            return true;
        }

        public void Tick(float dt)
        {
            // Danh sách xếp theo thứ tự mọc nên cây đầu tiên là cây già nhất. Mỗi lúc chỉ một cây tàn.
            if (flowers.Count > Capacity)
            {
                MeadowFlower old = flowers[0];
                old.withering += dt / WitherSeconds;
                flowers[0] = old;
                if (old.withering >= 1f)
                {
                    Destroy(bodies[0].gameObject);
                    flowers.RemoveAt(0);
                    bodies.RemoveAt(0);
                }
            }
            for (int i = 0; i < flowers.Count; i++)
            {
                if (flowers[i].age >= GrowSeconds) continue;
                MeadowFlower f = flowers[i];
                f.age += dt;
                flowers[i] = f;
            }
            Refresh();
        }

        /// <summary>Mặt trên của những bông đã nở, cho ong và bướm đậu.</summary>
        public void CollectBlooms(List<P3> into, float x, float z, float within)
        {
            for (int i = 0; i < flowers.Count; i++)
            {
                float dx = flowers[i].x - x, dz = flowers[i].z - z;
                if (flowers[i].age < GrowSeconds * 0.8f || flowers[i].withering > 0f || dx * dx + dz * dz > within * within) continue;
                Vector3 top = bodies[i].TransformPoint(0f, BloomHeight, 0f);
                into.Add(new P3(top.x, top.y, top.z));
            }
        }

        // Game lưu từ trước khi có suối: cây nào đứng đúng lòng suối thì dời sang bờ gần nhất.
        private static MeadowFlower OffBrook(MeadowFlower f)
        {
            if (!Brook.Covers(f.x, f.z, 0.10f)) return f;
            bool left = Brook.Across(f.x, f.z) < 0.25f;
            for (int i = 0; i < 90 && Brook.Covers(f.x, f.z, 0.15f); i++) f.x += left ? -0.06f : 0.06f;
            return f;
        }

        private void Add(MeadowFlower f)
        {
            f = OffBrook(f);
            GameObject go = new GameObject("BoCongAnhMoi_" + (flowers.Count + 1));
            go.transform.SetParent(transform, false);
            go.transform.localPosition = new Vector3(f.x, 0f, f.z);
            // Góc xoay lấy từ vị trí nên mở lại game cây vẫn y như cũ.
            go.transform.localRotation = Stand(f);
            go.AddComponent<MeshFilter>().sharedMesh = flowerMesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = flowerMaterial;
            go.SetActive(false);
            flowers.Add(f);
            bodies.Add(go.transform);
        }

        /// <summary>Cả vườn hoa ngả về phía cổng rừng, giống những thân bạch dương quanh trảng.</summary>
        public void LeanToForest(bool on)
        {
            leaning = on;
            for (int i = 0; i < bodies.Count; i++) bodies[i].localRotation = Stand(flowers[i]);
        }

        private bool leaning;

        private Quaternion Stand(MeadowFlower f)
        {
            Quaternion turn = Quaternion.Euler(0f, Mathf.Repeat(f.x * 137.3f + f.z * 71.9f, 360f), 0f);
            if (!leaning) return turn;
            Vector3 way = new Vector3(-2f - f.x, 0f, 30f - f.z).normalized;
            return Quaternion.AngleAxis(24f, Vector3.Cross(Vector3.up, way)) * turn;
        }

        private void Refresh()
        {
            Count = 0;
            for (int i = 0; i < flowers.Count; i++)
            {
                float size = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(flowers[i].age / GrowSeconds) * (1f - flowers[i].withering));
                bool visible = size > 0.02f;
                if (visible) Count++;
                if (bodies[i].gameObject.activeSelf != visible) bodies[i].gameObject.SetActive(visible);
                float full = 0.85f + 0.35f * Mathf.Repeat(flowers[i].x * 5.7f + flowers[i].z * 3.1f, 1f);
                if (visible) bodies[i].localScale = Vector3.one * (size * full);
            }
        }
    }
}
