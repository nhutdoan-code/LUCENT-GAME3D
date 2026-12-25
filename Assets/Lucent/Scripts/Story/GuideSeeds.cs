using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Vài hạt không chịu rơi xuống: bay tới trước cổng, lơ lửng ở đó,
    /// rồi khi người chơi đến gần thì bay qua cổng, theo lối mòn vào rừng.
    /// Chương 2: dẫn đường trong rừng, người chơi dừng thì chúng chờ, cuối cùng đáp xuống giữa vòng hoa.
    /// </summary>
    public class GuideSeeds : MonoBehaviour
    {
        private const int Count = 9;
        private const float ArriveSeconds = 9f;
        private const float LeaveSeconds = 13f;
        private const float VanishZ = 31f; // khuất trong sương

        /// <summary>Chỗ các hạt lơ lửng, ngay phía trong cổng.</summary>
        public static readonly Vector3 WaitPoint = new Vector3(-2f, 1.5f, 8.9f);

        private enum Phase { Hidden, Arriving, Waiting, Leaving, Leading, Settling, Resting }

        private Phase phase = Phase.Hidden;
        private Transform[] bodies;
        private Vector3[] from;
        private float time, clock;

        private const float LeadStart = 31.5f;
        private const float LeadEnd = 45.2f;
        private const float LeadAhead = 5.5f;   // giữ khoảng cách này với người chơi
        private const float LeadSpeed = 3.3f;   // kịp cả khi người chơi chạy
        private const float SettleSeconds = 8f;
        private const float RestScale = 1.7f;
        private float leadZ, leadSpeed;

        public bool IsIdle { get { return phase == Phase.Hidden; } }
        public bool IsResting { get { return phase == Phase.Resting; } }

        /// <summary>Hiện ra trong sương và bắt đầu dẫn đường.</summary>
        public void Lead(Mesh mesh, Material material)
        {
            Create(mesh, material);
            leadZ = LeadStart;
            leadSpeed = 0f;
            Begin(Phase.Leading);
        }

        /// <summary>Mở lại game khi hạt đã nằm yên giữa vòng hoa.</summary>
        public void Rest(Mesh mesh, Material material)
        {
            Create(mesh, material);
            Begin(Phase.Resting);
        }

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
            if (phase == Phase.Leading) UpdateLead(eye);
            bool allDone = true;
            for (int i = 0; i < Count; i++)
            {
                float t = Progress(i);
                if (t < 1f) allDone = false;
                Vector3 p = PositionOf(i, t);
                bodies[i].position = p;
                if (phase == Phase.Settling || phase == Phase.Resting)
                {
                    Settle(i, phase == Phase.Resting ? 1f : t, (p - eye).magnitude);
                    continue;
                }
                bodies[i].rotation = Quaternion.Euler(
                    10f * Mathf.Sin(clock * 1.5f + i * 2.1f), clock * (14f + i * 3f), 10f * Mathf.Cos(clock * 1.2f + i * 1.3f));
                // Phóng to theo khoảng cách để nhìn thấy từ chỗ cây; ở cuối đường thì nhỏ dần rồi khuất.
                float size = Mathf.Max(1.6f, (p - eye).magnitude * 0.42f);
                if (phase == Phase.Leaving) size *= 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.82f, 1f, t));
                if (phase == Phase.Leading) size *= Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((time - i * 0.3f) / 2.5f));
                bodies[i].localScale = Vector3.one * Mathf.Max(size, 0.001f);
            }

            if (!allDone) return;
            if (phase == Phase.Arriving) Begin(Phase.Waiting);
            else if (phase == Phase.Leaving) Hide();
            else if (phase == Phase.Settling) Begin(Phase.Resting);
        }

        private Vector3 PositionOf(int i, float t)
        {
            switch (phase)
            {
                case Phase.Arriving: return Arrive(i, t);
                case Phase.Leaving: return Depart(i, t);
                case Phase.Leading: return Drift(i);
                case Phase.Settling: return Land(i, t);
                case Phase.Resting: return Bed(i);
                default: return Hover(i);
            }
        }

        // Tốc độ đổi từ từ, nên lúc người chơi dừng thì hạt trôi chậm dần chứ không khựng lại.
        private void UpdateLead(Vector3 eye)
        {
            float target = Mathf.Clamp(eye.z + LeadAhead, LeadStart, LeadEnd);
            float wanted = Mathf.Clamp((target - leadZ) * 0.9f, 0f, LeadSpeed);
            leadSpeed = Mathf.Lerp(leadSpeed, wanted, 1f - Mathf.Exp(-Time.deltaTime / 0.8f));
            leadZ += leadSpeed * Time.deltaTime;
            if (leadZ < LeadEnd - 0.25f || eye.z < LeadEnd - LeadAhead + 0.5f) return;
            for (int i = 0; i < Count; i++) from[i] = bodies[i].position;
            Begin(Phase.Settling);
        }

        private Vector3 Drift(int i)
        {
            float z = leadZ + 0.42f * (i % 5) + 0.35f * Mathf.Sin(clock * 0.31f + i * 1.9f);
            float x = GrassGenerator.PathCenter(z) + 0.60f * Mathf.Sin(i * 2.4f + clock * 0.27f);
            float y = Glade.HeightAt(x, z) + 1.25f + 0.13f * (i % 4) + 0.12f * Mathf.Sin(clock * 0.8f + i * 1.7f);
            return new Vector3(x, y, z);
        }

        // Chỗ nằm của từng hạt trên khoảng đất trống giữa vòng.
        private static Vector3 Bed(int i)
        {
            float a = i * 2.39996f + 0.6f, r = 0.34f * Mathf.Sqrt(i + 0.4f);
            float x = Glade.CenterX + Mathf.Sin(a) * r, z = Glade.CenterZ + Mathf.Cos(a) * r;
            return new Vector3(x, Glade.HeightAt(x, z) + 0.004f, z);
        }

        private Vector3 Land(int i, float t)
        {
            Vector3 bed = Bed(i);
            float across = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t / 0.72f));
            float down = t * t * (3f - 2f * t);
            Vector3 p = Vector3.Lerp(from[i], bed, across);
            float turn = i * 1.3f + t * 7f, width = 0.45f * (1f - t) * Mathf.Clamp01(t * 5f);
            return new Vector3(p.x + Mathf.Sin(turn) * width, Mathf.Lerp(from[i].y, bed.y, down * down), p.z + Mathf.Cos(turn) * width);
        }

        private void Settle(int i, float t, float distance)
        {
            // Chạm đất thì hạt cắm nghiêng, chùm lông hướng lên.
            Quaternion flying = Quaternion.Euler(10f * Mathf.Sin(clock * 1.5f + i * 2.1f), clock * (14f + i * 3f), 10f * Mathf.Cos(clock * 1.2f + i * 1.3f));
            Quaternion resting = Quaternion.Euler(14f + 5f * (i % 3), i * 137f, 0f);
            bodies[i].rotation = Quaternion.Slerp(flying, resting, Mathf.Clamp01((t - 0.75f) / 0.25f));
            bodies[i].localScale = Vector3.one * Mathf.Lerp(Mathf.Max(1.6f, distance * 0.42f), RestScale, t);
        }

        private float Progress(int i)
        {
            if (phase == Phase.Waiting || phase == Phase.Leading || phase == Phase.Resting) return 0f;
            if (phase == Phase.Settling) return Mathf.Clamp01((time - i * 0.55f) / SettleSeconds);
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
