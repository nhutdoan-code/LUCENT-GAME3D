using System;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Lucent
{
    /// <summary>
    /// Phần nhìn thấy của hạt bay: từng hạt rời khỏi cầu hạt rồi trôi theo gió.
    /// Nơi mỗi hạt rơi được chọn ngay lúc thả và báo cho GameController.
    /// </summary>
    public class SeedFlight : MonoBehaviour
    {
        private const float FarMeshDistance = 4f;

        private struct Seed
        {
            public Transform body;
            public MeshFilter filter;
            public Vector3 start, end;
            public Quaternion startRotation;
            public float delay, duration, arc, phase, spin;
        }

        private Seed[] seeds;
        private DandelionView plant;
        private float elapsed;

        public bool IsFlying { get; private set; }

        /// <param name="landed">Gọi cho từng hạt: x, z nơi rơi và số giây nữa hạt chạm đất.</param>
        public void Launch(DandelionView from, float windYaw, Action<float, float, float> landed)
        {
            plant = from;
            if (seeds == null) CreateSeeds();
            elapsed = 0f;
            IsFlying = true;

            for (int i = 0; i < seeds.Length; i++)
            {
                Seed s = seeds[i];
                // Tản theo hình quạt quanh hướng gió, gần nhiều hơn xa.
                float yaw = windYaw + (Random.Range(-1f, 1f) + Random.Range(-1f, 1f)) * 20f;
                float distance = 2.5f + 21f * Mathf.Pow(Random.value, 1.4f);
                s.end = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * distance;
                s.end.y = 0.04f;
                // Bình phương để đa số hạt bay sớm, vài hạt bám lại lâu hơn.
                float late = Random.value;
                s.delay = late * late * 5f;
                s.duration = 5f + distance * 0.42f + Random.Range(0f, 3f);
                s.arc = Random.Range(0.10f, 0.22f) * distance + 0.6f;
                s.phase = Random.Range(0f, 10f);
                s.spin = Random.Range(-70f, 70f);
                s.body.gameObject.SetActive(true);
                seeds[i] = s;
                StayOnPlant(i);
                landed(s.end.x, s.end.z, s.delay + s.duration);
            }
        }

        public void Stop()
        {
            IsFlying = false;
            if (seeds == null) return;
            for (int i = 0; i < seeds.Length; i++) seeds[i].body.gameObject.SetActive(false);
        }

        // Chạy sau khi cây đã cập nhật, để hạt chưa bay bám đúng vào cây đang đung đưa.
        private void LateUpdate()
        {
            if (!IsFlying) return;
            elapsed += Time.deltaTime;

            Vector3 eye = Camera.main.transform.position;
            bool anyLeft = false;
            for (int i = 0; i < seeds.Length; i++)
            {
                if (elapsed < seeds[i].delay)
                {
                    StayOnPlant(i);
                    anyLeft = true;
                    continue;
                }
                if (Fly(i, eye)) anyLeft = true;
            }
            if (!anyLeft) IsFlying = false;
        }

        private bool Fly(int i, Vector3 eye)
        {
            Seed s = seeds[i];
            float seconds = elapsed - s.delay;
            float t = seconds / s.duration;
            if (t >= 1f)
            {
                s.body.gameObject.SetActive(false);
                return false;
            }

            float eased = t * t * (3f - 2f * t);
            float airborne = 4f * eased * (1f - eased);
            Vector3 p = Vector3.Lerp(s.start, s.end, eased);
            p.y += s.arc * airborne;
            p.x += Mathf.Sin(elapsed * 0.9f + s.phase) * 0.7f * airborne;
            p.y += Mathf.Sin(elapsed * 1.6f + s.phase * 2f) * 0.35f * airborne;
            s.body.position = p;

            // Dù lông quay lên trên, hạt treo ở dưới, lắc nhẹ.
            Quaternion hanging = Quaternion.Euler(
                12f * Mathf.Sin(elapsed * 1.7f + s.phase), s.spin * seconds, 12f * Mathf.Cos(elapsed * 1.4f + s.phase));
            s.body.rotation = Quaternion.Slerp(s.startRotation, hanging, Mathf.Clamp01(seconds / 1.5f));

            // Phóng to dần theo khoảng cách để vẫn thấy hạt khi bay xa.
            float distance = (p - eye).magnitude;
            s.body.localScale = Vector3.one * Mathf.Max(1f, distance * 0.36f);
            s.filter.sharedMesh = distance > FarMeshDistance ? plant.realSeedFarMesh : plant.realSeedMesh;
            return true;
        }

        private void StayOnPlant(int i)
        {
            Seed s = seeds[i];
            plant.GetSeedPose(i, out s.start, out s.startRotation);
            s.body.position = s.start;
            s.body.rotation = s.startRotation;
            s.body.localScale = Vector3.one;
            s.filter.sharedMesh = plant.realSeedMesh;
            seeds[i] = s;
        }

        private void CreateSeeds()
        {
            seeds = new Seed[plant.SeedCount];
            for (int i = 0; i < seeds.Length; i++)
            {
                GameObject go = new GameObject("HatBay_" + (i + 1));
                seeds[i].filter = go.AddComponent<MeshFilter>();
                MeshRenderer renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = plant.realSeedMaterial;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                go.transform.SetParent(transform, false);
                seeds[i].body = go.transform;
            }
        }
    }
}
