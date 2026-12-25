using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Vài hạt không chịu rơi xuống: bay tới trước cổng, lơ lửng ở đó,
    /// rồi khi người chơi đến gần thì bay qua cổng, theo lối mòn vào rừng.
    /// </summary>
    public class GuideSeeds : MonoBehaviour
    {
        private const int Count = 9;
        private const float ArriveSeconds = 9f;
        private const float LeaveSeconds = 13f;
        private const float VanishZ = 31f; // khuất trong sương

        /// <summary>Chỗ các hạt lơ lửng, ngay phía trong cổng.</summary>
        public static readonly Vector3 WaitPoint = new Vector3(-2f, 1.5f, 8.9f);

        private enum Phase { Hidden, Arriving, Waiting, Leaving }

        private Phase phase = Phase.Hidden;
        private Transform[] bodies;
        private Vector3[] from;
        private float time, clock;

        public bool IsWaiting { get { return phase == Phase.Waiting; } }

        public void FlyFrom(Vector3 head, Mesh mesh, Material material)
        {
            Create(mesh, material);
            for (int i = 0; i < Count; i++) from[i] = head;
            Begin(Phase.Arriving);
        }

        /// <summary>Mở lại game giữa chừng: hạt đã ở trước cổng sẵn.</summary>
        public void AppearWaiting(Mesh mesh, Material material)
        {
            Create(mesh, material);
            Begin(Phase.Waiting);
        }

        public void Leave()
        {
            for (int i = 0; i < Count; i++) from[i] = bodies[i].position;
            Begin(Phase.Leaving);
        }

        public void Hide()
        {
            phase = Phase.Hidden;
            if (bodies == null) return;
            foreach (Transform t in bodies) t.gameObject.SetActive(false);
        }

        private void Begin(Phase next)
        {
            phase = next;
            time = 0f;
            foreach (Transform t in bodies) t.gameObject.SetActive(true);
        }

        private void LateUpdate()
        {
            if (phase == Phase.Hidden) return;
            time += Time.deltaTime;
            clock += Time.deltaTime;

            Vector3 eye = Camera.main.transform.position;
            bool allDone = true;
            for (int i = 0; i < Count; i++)
            {
                float t = Progress(i);
                if (t < 1f) allDone = false;
                Vector3 p = phase == Phase.Arriving ? Arrive(i, t) : phase == Phase.Leaving ? Depart(i, t) : Hover(i);
                bodies[i].position = p;
                bodies[i].rotation = Quaternion.Euler(
                    10f * Mathf.Sin(clock * 1.5f + i * 2.1f), clock * (14f + i * 3f), 10f * Mathf.Cos(clock * 1.2f + i * 1.3f));
                // Phóng to theo khoảng cách để nhìn thấy từ chỗ cây; ở cuối đường thì nhỏ dần rồi khuất.
                float size = Mathf.Max(1.6f, (p - eye).magnitude * 0.42f);
                if (phase == Phase.Leaving) size *= 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.82f, 1f, t));
                bodies[i].localScale = Vector3.one * Mathf.Max(size, 0.001f);
            }

            if (!allDone) return;
            if (phase == Phase.Arriving) Begin(Phase.Waiting);
            else if (phase == Phase.Leaving) Hide();
        }

        private float Progress(int i)
        {
            if (phase == Phase.Waiting) return 0f;
            float delay = i * (phase == Phase.Arriving ? 0.45f : 0.35f);
            return Mathf.Clamp01((time - delay) / (phase == Phase.Arriving ? ArriveSeconds : LeaveSeconds));
        }

        // Quay chậm thành một vòng không đều trước cổng.
        private Vector3 Hover(int i)
        {
            float a = i * 2.39996f + clock * (0.22f + 0.03f * (i % 3));
            float r = 0.28f + 0.09f * (i % 4);
            return WaitPoint + new Vector3(
                Mathf.Cos(a) * r,
                0.10f * (i % 5 - 2) + 0.07f * Mathf.Sin(clock * 0.8f + i * 1.7f),
                Mathf.Sin(a) * r * 0.6f);
        }

        private Vector3 Arrive(int i, float t)
        {
            float eased = t * t * (3f - 2f * t);
            Vector3 p = Vector3.Lerp(from[i], Hover(i), eased);
            p.y += Mathf.Sin(Mathf.PI * eased) * (0.8f + 0.12f * (i % 4));
            p.x += Mathf.Sin(clock * 0.9f + i) * 0.35f * Mathf.Sin(Mathf.PI * eased);
            return p;
        }

        // Nhấc qua cổng rồi trôi dọc theo lối mòn.
        private Vector3 Depart(int i, float t)
        {
            float eased = t * t * (2f - t);
            float z = Mathf.Lerp(from[i].z, VanishZ, eased);
            float follow = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(9f, 13f, z));
            float side = 0.55f * Mathf.Sin(i * 2.4f + clock * 0.35f);
            float x = Mathf.Lerp(from[i].x, GrassGenerator.PathCenter(z) + side, follow);
            float y = Mathf.Lerp(from[i].y, 1.75f + 0.16f * (i % 4), Mathf.Clamp01(t * 6f))
                    + 0.14f * Mathf.Sin(clock * 0.9f + i * 1.9f);
            return new Vector3(x, y, z);
        }

        private void Create(Mesh mesh, Material material)
        {
            if (bodies != null) return;
            bodies = new Transform[Count];
            from = new Vector3[Count];
            for (int i = 0; i < Count; i++)
            {
                GameObject go = new GameObject("HatDanDuong_" + (i + 1));
                go.transform.SetParent(transform, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                MeshRenderer renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                bodies[i] = go.transform;
            }
        }
    }
}
