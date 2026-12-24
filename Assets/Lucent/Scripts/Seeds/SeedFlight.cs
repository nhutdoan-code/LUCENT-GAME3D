using System;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Lucent
{
    /// <summary>Phần nhìn thấy của hạt bay. Kết quả gieo đã được tính trước ở GameController.</summary>
    public class SeedFlight : MonoBehaviour
    {
        private const int SeedCount = 40;

        public Material seedMaterial;

        private struct Seed
        {
            public Transform body;
            public Vector3 end;
            public float delay, duration, arc, phase;
        }

        private Seed[] seeds;
        private Vector3 origin;
        private float elapsed, firstLanding;
        private Action onFirstLanding;

        public bool IsFlying { get; private set; }

        private void Awake()
        {
            seeds = new Seed[SeedCount];
            for (int i = 0; i < SeedCount; i++)
            {
                GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                go.name = "HatBay_" + (i + 1);
                Destroy(go.GetComponent<Collider>());
                go.transform.SetParent(transform, false);
                go.GetComponent<Renderer>().sharedMaterial = seedMaterial;
                go.SetActive(false);
                seeds[i].body = go.transform;
            }
        }

        /// <param name="zone">Vùng đích, hoặc null nếu gió không thổi về vùng nào.</param>
        public void Launch(Vector3 from, float windYaw, SeedZone zone, Action onFirstLanding)
        {
            origin = from;
            this.onFirstLanding = onFirstLanding;
            elapsed = 0f;
            firstLanding = float.MaxValue;
            IsFlying = true;

            for (int i = 0; i < SeedCount; i++)
            {
                // Vài hạt luôn lạc ra ngoài cho tự nhiên.
                bool stray = zone == null || i % 7 == 6;
                float yaw = windYaw + Random.Range(-14f, 14f);
                Vector3 onGround = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * Random.Range(14f, 34f);
                onGround.y = 0.05f;

                seeds[i].end = stray ? onGround : zone.RandomSurfacePoint();
                seeds[i].delay = Random.Range(0f, 2.5f);
                seeds[i].duration = Random.Range(9f, 14f);
                seeds[i].arc = Random.Range(2.5f, 5.5f);
                seeds[i].phase = Random.Range(0f, 10f);
                seeds[i].body.position = origin;
                seeds[i].body.gameObject.SetActive(true);
                if (!stray) firstLanding = Mathf.Min(firstLanding, seeds[i].delay + seeds[i].duration);
            }
        }

        public void Stop()
        {
            IsFlying = false;
            onFirstLanding = null;
            for (int i = 0; i < SeedCount; i++) seeds[i].body.gameObject.SetActive(false);
        }

        private void Update()
        {
            if (!IsFlying) return;
            elapsed += Time.deltaTime;

            if (onFirstLanding != null && elapsed >= firstLanding)
            {
                Action callback = onFirstLanding;
                onFirstLanding = null;
                callback();
            }

            bool anyInAir = false;
            for (int i = 0; i < SeedCount; i++)
            {
                Seed s = seeds[i];
                float t = Mathf.Clamp01((elapsed - s.delay) / s.duration);
                if (t >= 1f)
                {
                    s.body.gameObject.SetActive(false);
                    continue;
                }

                anyInAir = true;
                float eased = t * t * (3f - 2f * t);
                Vector3 p = Vector3.Lerp(origin, s.end, eased);
                float airborne = 4f * eased * (1f - eased);
                p.y += s.arc * airborne;
                p.x += Mathf.Sin(elapsed * 0.9f + s.phase) * 0.7f * airborne;
                p.y += Mathf.Sin(elapsed * 1.6f + s.phase * 2f) * 0.35f * airborne;
                s.body.position = p;

                // Giữ hạt đủ to để vẫn thấy khi bay xa.
                float distance = p.magnitude;
                s.body.localScale = Vector3.one * Mathf.Max(0.012f, distance * 0.006f);
            }

            if (!anyInAir) IsFlying = false;
        }
    }
}
