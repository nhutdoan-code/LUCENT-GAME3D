using UnityEngine;

namespace Lucent
{
    /// <summary>Ngày và đêm đơn giản: xoay mặt trời, đổi ánh sáng môi trường.</summary>
    public class DayCycle : MonoBehaviour
    {
        private const float DayShare = 0.7f; // 70% thời gian là ban ngày

        public Light sun;
        public float secondsPerDay = 240f;
        public float noonIntensity = 1.6f;

        private static readonly Color DayAmbient = new Color(0.42f, 0.46f, 0.52f);
        private static readonly Color NightAmbient = new Color(0.27f, 0.32f, 0.46f);

        /// <summary>0 là bình minh, 0.35 là giữa trưa, 0.7 là hoàng hôn.</summary>
        public float TimeOfDay { get; set; }
        public bool IsNight { get { return TimeOfDay >= DayShare; } }

        /// <summary>Độ nắng 0..1 mà cây nhận được.</summary>
        public float Sunlight
        {
            get
            {
                if (IsNight) return 0f;
                // Lên nhanh sau bình minh, giữ cao gần cả ngày.
                return Mathf.Clamp01(Mathf.Sin(Mathf.PI * TimeOfDay / DayShare) * 1.5f);
            }
        }

        public void Tick(float dt)
        {
            TimeOfDay = Mathf.Repeat(TimeOfDay + dt / secondsPerDay, 1f);
            Apply();
        }

        public void Apply()
        {
            float angle = IsNight
                ? 180f + 180f * (TimeOfDay - DayShare) / (1f - DayShare)
                : 180f * TimeOfDay / DayShare;

            float light = Sunlight;
            sun.transform.rotation = Quaternion.Euler(angle, -30f, 0f);
            sun.intensity = noonIntensity * light;
            sun.color = Color.Lerp(new Color(1f, 0.72f, 0.48f), new Color(1f, 0.96f, 0.88f), light);

            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = Color.Lerp(NightAmbient, DayAmbient, light);
        }
    }
}
