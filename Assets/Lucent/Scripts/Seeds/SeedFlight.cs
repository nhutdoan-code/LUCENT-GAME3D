using System;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Lucent
{
    /// <summary>
    /// Phần nhìn thấy của hạt bay: từng hạt rời khỏi cầu hạt rồi trôi theo gió.
    /// Kết quả gieo đã được tính trước ở GameController.
    /// </summary>
    public class SeedFlight : MonoBehaviour
    {
        private const int PlaceholderCount = 40;
        private const float FarMeshDistance = 4f;

        public Material seedMaterial;

        private struct Seed
        {
            public Transform body;
            public MeshFilter filter;
            public Vector3 start, end;
            public Quaternion startRotation;
            public float delay, duration, arc, phase, spin;
            public bool stray;
        }

        private Seed[] seeds;
        private DandelionView plant;
        private bool useRealSeeds;
        private float elapsed, firstLanding;
        private Action onFirstLanding;

        public bool IsFlying { get; private set; }

        /// <param name="zone">Vùng đích, hoặc null nếu gió không thổi về vùng nào.</param>
        public void Launch(DandelionView from, float windYaw, SeedZone zone, Action onFirstLanding)
        {
            plant = from;
            if (seeds == null) CreateSeeds();

            this.onFirstLanding = onFirstLanding;
            elapsed = 0f;
            firstLanding = float.MaxValue;
            IsFlying = true;

            for (int i = 0; i < seeds.Length; i++)
            {
                Seed s = seeds[i];
                // Vài hạt luôn lạc ra ngoài cho tự nhiên.
                s.stray = zone == null || i % 7 == 6;
                Vector3 onGround = Quaternion.Euler(0f, windYaw + Random.Range(-14f, 14f), 0f)
                                   * Vector3.forward * Random.Range(14f, 34f);
                onGround.y = 0.05f;

                s.end = s.stray ? onGround : zone.RandomSurfacePoint();
                // Bình phương để đa số hạt bay sớm, vài hạt bám lại lâu hơn.
                float late = Random.value;
                s.delay = late * late * 5f;
                s.duration = Random.Range(10f, 16f);
                s.arc = Random.Range(2f, 5.5f);
                s.phase = Random.Range(0f, 10f);
                s.spin = Random.Range(-70f, 70f);
                s.body.gameObject.SetActive(true);
                if (!s.stray) firstLanding = Mathf.Min(firstLanding, s.delay + s.duration);
                seeds[i] = s;
                StayOnPlant(i);
            }
        }

        public void Stop()
        {
            IsFlying = false;
            onFirstLanding = null;
            if (seeds == null) return;
            for (int i = 0; i < seeds.Length; i++) seeds[i].body.gameObject.SetActive(false);
        }

        // Chạy sau khi cây đã cập nhật, để hạt chưa bay bám đúng vào cây đang đung đưa.
        private void LateUpdate()
        {
            if (!IsFlying) return;
            elapsed += Time.deltaTime;

            if (onFirstLanding != null && elapsed >= firstLanding)
            {
                Action callback = onFirstLanding;
                onFirstLanding = null;
                callback();
            }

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
            if (useRealSeeds)
            {
                s.body.localScale = Vector3.one * Mathf.Max(1f, distance * 0.36f);
                s.filter.sharedMesh = distance > FarMeshDistance ? plant.realSeedFarMesh : plant.realSeedMesh;
            }
            else
            {
                s.body.localScale = Vector3.one * Mathf.Max(0.012f, distance * 0.006f);
            }
            return true;
        }

        private void StayOnPlant(int i)
        {
            Seed s = seeds[i];
            if (useRealSeeds) plant.GetSeedPose(i, out s.start, out s.startRotation);
            else
            {
                s.start = plant.HeadPosition;
                s.startRotation = Quaternion.identity;
            }
            s.body.position = s.start;
            s.body.rotation = s.startRotation;
            s.body.localScale = Vector3.one * (useRealSeeds ? 1f : 0.012f);
            if (useRealSeeds) s.filter.sharedMesh = plant.realSeedMesh;
            seeds[i] = s;
        }

        private void CreateSeeds()
        {
            useRealSeeds = plant.SeedCount > 0 && plant.realSeedFarMesh != null;
            seeds = new Seed[useRealSeeds ? plant.SeedCount : PlaceholderCount];
            for (int i = 0; i < seeds.Length; i++)
            {
                GameObject go;
                if (useRealSeeds)
                {
                    go = new GameObject();
                    seeds[i].filter = go.AddComponent<MeshFilter>();
                    go.AddComponent<MeshRenderer>().sharedMaterial = plant.realSeedMaterial;
                }
                else
                {
                    go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                    Destroy(go.GetComponent<Collider>());
                    go.GetComponent<Renderer>().sharedMaterial = seedMaterial;
                }
                go.name = "HatBay_" + (i + 1);
                go.transform.SetParent(transform, false);
                seeds[i].body = go.transform;
            }
        }
    }
}
