using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Ngày và đêm: mặt trời, mặt trăng, màu trời, ánh sáng môi trường và sương xa.
    /// Chỉ dùng một đèn: ban ngày là mặt trời, ban đêm là mặt trăng.
    /// </summary>
    public class DayCycle : MonoBehaviour
    {
        private const float DayShare = 0.7f; // 70% thời gian là ban ngày

        private const float CloudSpeed = 0.022f;

        public Light sun;
        [Header("Do menu Lucent > M4.1 gán")]
        public Material skyMaterial;

        public float secondsPerDay = 240f;
        public float noonIntensity = 1.6f;
        public float moonIntensity = 0.55f;
        [Range(0f, 1f)] public float cloudCover = 0.45f;

        private static readonly int ZenithId = Shader.PropertyToID("_Zenith");
        private static readonly int HorizonId = Shader.PropertyToID("_Horizon");
        private static readonly int SunColorId = Shader.PropertyToID("_SunColor");
        private static readonly int CloudColorId = Shader.PropertyToID("_CloudColor");
        private static readonly int SunDirId = Shader.PropertyToID("_SunDir");
        private static readonly int MoonDirId = Shader.PropertyToID("_MoonDir");
        private static readonly int NightId = Shader.PropertyToID("_Night");
        private static readonly int OvercastId = Shader.PropertyToID("_Overcast");
        private static readonly int CloudCoverId = Shader.PropertyToID("_CloudCover");
        private static readonly int CloudOffsetId = Shader.PropertyToID("_CloudOffset");

        private static readonly int LampId = Shader.PropertyToID("_LucentLamp");

        private struct Palette
        {
            public Color zenith, horizon, cloud, skyLight, sideLight, groundLight;

            public static Palette Mix(Palette a, Palette b, float t)
            {
                return new Palette
                {
                    zenith = Color.Lerp(a.zenith, b.zenith, t),
                    horizon = Color.Lerp(a.horizon, b.horizon, t),
                    cloud = Color.Lerp(a.cloud, b.cloud, t),
                    skyLight = Color.Lerp(a.skyLight, b.skyLight, t),
                    sideLight = Color.Lerp(a.sideLight, b.sideLight, t),
                    groundLight = Color.Lerp(a.groundLight, b.groundLight, t)
                };
            }
        }

        private static readonly Palette Noon = new Palette
        {
            zenith = new Color(0.27f, 0.50f, 0.82f), horizon = new Color(0.72f, 0.83f, 0.91f),
            cloud = new Color(0.97f, 0.98f, 1f),
            skyLight = new Color(0.52f, 0.60f, 0.70f), sideLight = new Color(0.47f, 0.50f, 0.48f),
            groundLight = new Color(0.30f, 0.29f, 0.22f)
        };

        private static readonly Palette Twilight = new Palette
        {
            zenith = new Color(0.30f, 0.36f, 0.58f), horizon = new Color(0.97f, 0.68f, 0.46f),
            cloud = new Color(0.98f, 0.72f, 0.58f),
            skyLight = new Color(0.56f, 0.53f, 0.62f), sideLight = new Color(0.54f, 0.46f, 0.44f),
            groundLight = new Color(0.29f, 0.25f, 0.23f)
        };

        private static readonly Palette Midnight = new Palette
        {
            zenith = new Color(0.07f, 0.11f, 0.23f), horizon = new Color(0.19f, 0.27f, 0.42f),
            cloud = new Color(0.21f, 0.27f, 0.40f),
            skyLight = new Color(0.35f, 0.43f, 0.62f), sideLight = new Color(0.28f, 0.34f, 0.48f),
            groundLight = new Color(0.17f, 0.19f, 0.25f)
        };

        private Material sky;
        private Vector3 cloudOffset;   // x, y: quãng đường mây đã trôi; z: độ biến dạng
        private Vector3 cloudVelocity;

        /// <summary>0 là bình minh, 0.35 là giữa trưa, 0.7 là hoàng hôn.</summary>
        public float TimeOfDay { get; set; }
        public bool IsNight { get { return TimeOfDay >= DayShare; } }

        /// <summary>Mây mưa che kín chừng nào, 0..1.</summary>
        public float Overcast { get; set; }

        /// <summary>Mưa đang rơi chừng nào, 0..1. Mưa làm khung cảnh xa mờ đi.</summary>
        public float Rain { get; set; }

        private float clearFog = -1f;

        /// <summary>Đèn trong nhà sáng cả ban ngày. Không ai bật nó.</summary>
        public bool LampLeftOn { get; set; }

        /// <summary>Độ nắng 0..1 mà cây nhận được.</summary>
        public float Sunlight
        {
            get
            {
                if (IsNight) return 0f;
                // Lên nhanh sau bình minh, giữ cao gần cả ngày.
                return Mathf.Clamp01(Mathf.Sin(Mathf.PI * TimeOfDay / DayShare) * 1.5f) * (1f - 0.6f * Overcast);
            }
        }

        /// <param name="windYaw">Hướng gió thổi tới, mây trôi theo hướng này.</param>
        public void Tick(float dt, float windYaw)
        {
            TimeOfDay = Mathf.Repeat(TimeOfDay + dt / secondsPerDay, 1f);
            // Gió trên cao đổi hướng chậm hơn gió mặt đất.
            float yaw = windYaw * Mathf.Deg2Rad;
            Vector3 wind = new Vector3(Mathf.Sin(yaw), Mathf.Cos(yaw), 0f) * CloudSpeed;
            cloudVelocity = Vector3.Lerp(cloudVelocity, wind, 1f - Mathf.Exp(-dt / 12f));
            cloudOffset += cloudVelocity * dt + new Vector3(0f, 0f, 0.012f * dt);
            Apply();
        }

        public void Apply()
        {
            float day = Mathf.Clamp01(TimeOfDay / DayShare);
            float night = Mathf.Clamp01((TimeOfDay - DayShare) / (1f - DayShare));

            // Mặt trời mọc ở phía trước bên phải nên buổi sáng chiếu thẳng vào mặt nhà,
            // trưa đi qua sau lưng người chơi, chiều lặn phía sau bên trái.
            float sunHeight = 56f * Mathf.Sin(Mathf.PI * day) - 1f;
            Vector3 toSun = Direction(Mathf.Cos(Mathf.PI * day), 0.55f * Mathf.Cos(Mathf.PI * day) - 0.55f * Mathf.Sin(Mathf.PI * day), sunHeight);
            // Mặt trăng đi qua phía trước vườn, trên hai gò đất.
            float moonHeight = 17f + 15f * Mathf.Sin(Mathf.PI * night);
            Vector3 toMoon = Direction(Mathf.Cos(Mathf.PI * night) * 0.75f, 0.8f, moonHeight);

            float dayAmount = IsNight ? 0f : Step(3f, 24f, sunHeight);
            float nightAmount = IsNight ? Step(0f, 0.16f, night) * (1f - Step(0.84f, 1f, night)) : 0f;
            Palette p = Palette.Mix(Palette.Mix(Twilight, Midnight, nightAmount), Noon, dayAmount);
            if (Overcast > 0f)
            {
                // Trời mưa: mọi màu ngả về một sắc xám hơi lạnh, sáng theo đúng giờ trong ngày.
                float g = p.horizon.r * 0.30f + p.horizon.g * 0.55f + p.horizon.b * 0.15f;
                float a = p.skyLight.r * 0.30f + p.skyLight.g * 0.55f + p.skyLight.b * 0.15f;
                p = Palette.Mix(p, new Palette
                {
                    zenith = Grey(g, 0.62f, 0.66f, 0.71f), horizon = Grey(g, 0.84f, 0.88f, 0.91f), cloud = Grey(g, 0.74f, 0.78f, 0.82f),
                    skyLight = Grey(a, 1.02f, 1.08f, 1.14f), sideLight = Grey(a, 0.80f, 0.84f, 0.84f), groundLight = Grey(a, 0.44f, 0.44f, 0.40f)
                }, Overcast * 0.94f);
            }

            Color sunColor = Color.Lerp(new Color(1f, 0.62f, 0.36f), new Color(1f, 0.95f, 0.86f), dayAmount);
            sun.transform.rotation = Quaternion.LookRotation(IsNight ? -toMoon : -toSun);
            sun.intensity = IsNight ? moonIntensity * nightAmount : noonIntensity * Step(0f, 16f, sunHeight);
            sun.intensity *= 1f - 0.86f * Overcast;
            sun.color = IsNight ? new Color(0.62f, 0.74f, 1f) : sunColor;

            // Đèn trong nhà bật lúc trời nhá nhem, tắt khi mặt trời lên.
            float lamp = IsNight ? 1f - Step(0.93f, 1f, night) : 1f - Step(4f, 9f, sunHeight);
            Shader.SetGlobalFloat(LampId, LampLeftOn ? 1f : IsNight || day > 0.5f ? lamp : 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = p.skyLight;
            RenderSettings.ambientEquatorColor = p.sideLight;
            RenderSettings.ambientGroundColor = p.groundLight;
            RenderSettings.fogColor = p.horizon;
            if (clearFog < 0f) clearFog = RenderSettings.fogDensity;
            RenderSettings.fogDensity = clearFog * (1f + 0.35f * Overcast + 0.95f * Rain);

            if (skyMaterial == null) return;
            if (sky == null)
            {
                sky = new Material(skyMaterial);
                RenderSettings.skybox = sky;
            }
            sky.SetColor(ZenithId, p.zenith);
            sky.SetColor(HorizonId, p.horizon);
            sky.SetColor(CloudColorId, p.cloud);
            sky.SetColor(SunColorId, sunColor);
            sky.SetVector(SunDirId, toSun);
            sky.SetVector(MoonDirId, toMoon);
            sky.SetFloat(NightId, nightAmount);
            sky.SetFloat(CloudCoverId, Mathf.Lerp(cloudCover, 1f, Overcast));
            sky.SetFloat(OvercastId, Overcast);
            sky.SetVector(CloudOffsetId, cloudOffset);
        }

        private void OnDestroy()
        {
            if (sky != null) Destroy(sky);
        }

        private static Vector3 Direction(float x, float z, float heightDegrees)
        {
            float h = heightDegrees * Mathf.Deg2Rad;
            Vector3 flat = new Vector3(x, 0f, z).normalized * Mathf.Cos(h);
            return new Vector3(flat.x, Mathf.Sin(h), flat.z);
        }

        private static Color Grey(float light, float r, float g, float b) { return new Color(light * r, light * g, light * b); }

        private static float Step(float from, float to, float x)
        {
            return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(from, to, x));
        }
    }
}
