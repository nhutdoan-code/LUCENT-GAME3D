using UnityEngine;

namespace Lucent
{
    /// <summary>Cổng rừng: then gỗ trượt ra, một lát sau cánh cổng mới từ từ mở về phía rừng.</summary>
    public class ForestGate : MonoBehaviour
    {
        private const float OpenAngle = -100f;
        private const float LatchTravel = 0.26f;
        private const float LatchSeconds = 0.35f;
        private const float SwingFrom = 1.3f;
        private const float SwingSeconds = 5f;

        [Header("Do menu Lucent > M5.3 gán")]
        public Transform latch;

        private float time = -1f; // âm là không chuyển động

        /// <summary>Cánh cổng đã mở đủ rộng để đi qua.</summary>
        public bool IsPassable { get; private set; }

        public void SetOpen(bool open)
        {
            time = -1f;
            Pose(open ? 1f : 0f, open ? 1f : 0f);
            IsPassable = open;
        }

        public void Open()
        {
            if (time < 0f && !IsPassable) time = 0f;
        }

        private void Update()
        {
            if (time < 0f) return;
            time += Time.deltaTime;

            float slide = Mathf.Clamp01(time / LatchSeconds);
            float t = Mathf.Clamp01((time - SwingFrom) / SwingSeconds);
            // Khựng nhẹ lúc bản lề cũ mới nhúc nhích, sau đó trôi đều và chậm dần.
            float swing = t * t * (3f - 2f * t) + 0.012f * Mathf.Sin(t * 34f) * (1f - t) * Mathf.Clamp01(t * 8f);
            Pose(slide * slide, swing);
            if (t > 0.65f) IsPassable = true;
            if (t >= 1f) time = -1f;
        }

        private void Pose(float slide, float swing)
        {
            latch.localPosition = new Vector3(-LatchTravel * slide, 0f, 0f);
            transform.localRotation = Quaternion.Euler(0f, OpenAngle * swing, 0f);
        }
    }
}
