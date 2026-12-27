using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Phần nhìn và nghe của mưa: vệt mưa quanh người, giọt bắn trên đất, nước chảy trong máng xuống thùng, tiếng mưa.
    /// Luật mưa nằm trong WeatherSim.
    /// </summary>
    public class RainSky : MonoBehaviour
    {
        private const int Streaks = 7000;
        private const int MaxSplashes = 260;
        private const float SplashReach = 7.5f;

        private static readonly int RainId = Shader.PropertyToID("_LucentRain");
        private static readonly int DriftId = Shader.PropertyToID("_LucentRainDrift");
        private static readonly int AmountId = Shader.PropertyToID("_Amount");
        private static readonly int FloorId = Shader.PropertyToID("_Floor");

        [Header("Do menu Lucent > M5.8 gán")]
        public GameController game;
        public Material fallMaterial, splashMaterial;
        public Transform barrelWater;
        public MeshRenderer gutterStream;
        public AudioClip rainSound, roofSound, pourSound;

        private struct Splash { public Vector3 at; public float age, life, size; }

        private readonly Splash[] splashes = new Splash[MaxSplashes];
        private readonly Matrix4x4[] matrices = new Matrix4x4[MaxSplashes];
        private MeshRenderer fall;
        private Mesh fallMesh, splashMesh;
        private Material streamMaterial;
        private AudioSource open, roof, pour;
        private Vector3 drift;
        private float clock, under;

        private void Awake()
        {
            GameObject go = new GameObject("VetMua");
            go.transform.SetParent(transform, false);
            fallMesh = BuildStreaks();
            go.AddComponent<MeshFilter>().sharedMesh = fallMesh;
            fall = go.AddComponent<MeshRenderer>();
            fall.sharedMaterial = fallMaterial;
            fall.shadowCastingMode = ShadowCastingMode.Off;
            fall.receiveShadows = false;
            fall.enabled = false;
            splashMesh = BuildSplash();
            for (int i = 0; i < splashes.Length; i++) splashes[i].age = 9f;
            streamMaterial = gutterStream.material; // bản riêng, không sửa file vật liệu

            open = Loop(gameObject, rainSound, 0f);
            roof = Loop(gameObject, roofSound, 0f);
            GameObject at = new GameObject("TiengNuocThung");
            at.transform.SetParent(transform, false);
            at.transform.position = new Vector3(RainSpots.BarrelX, 0.7f, RainSpots.BarrelZ);
            pour = Loop(at, pourSound, 1f);
        }

        private static AudioSource Loop(GameObject at, AudioClip clip, float spatial)
        {
            AudioSource s = at.AddComponent<AudioSource>();
            s.clip = clip;
            s.loop = true;
            s.playOnAwake = false;
            s.spatialBlend = spatial;
            s.rolloffMode = AudioRolloffMode.Linear;
            s.minDistance = 0.8f;
            s.maxDistance = 13f;
            s.volume = 0f;
            return s;
        }

        private void OnDestroy()
        {
            Shader.SetGlobalVector(RainId, new Vector4(0f, 0f, 0f, 0f));
            if (fallMesh != null) Destroy(fallMesh);
            if (splashMesh != null) Destroy(splashMesh);
            if (streamMaterial != null) Destroy(streamMaterial);
        }

        private void LateUpdate()
        {
            if (game == null || game.Weather == null) return;
            // Tua nhanh thì mưa vẫn rơi nhìn như thường.
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            WeatherState s = game.Weather.State;
            Vector3 eye = Camera.main.transform.position;
            float yaw = game.Wind.Yaw * Mathf.Deg2Rad;

            clock = Mathf.Repeat(clock + dt, 1000f);
            // Tốc độ rơi phải khớp với LucentRainFall.shader để vệt mưa nằm đúng hướng bay.
            float speed = Mathf.Lerp(5.5f, 8.6f, s.rain);
            drift += new Vector3(Mathf.Sin(yaw) * 0.9f, -speed, Mathf.Cos(yaw) * 0.9f) * dt;
            if (drift.y < -9000f) drift = Vector3.zero;
            // Trong rừng tán lá hứng bớt mưa.
            float canopy = 1f - 0.45f * Mathf.InverseLerp(27f, 34f, eye.z);
            Shader.SetGlobalVector(RainId, new Vector4(s.rain * canopy, s.wet, s.puddle, clock));
            Shader.SetGlobalVector(DriftId, new Vector4(drift.x, drift.y, drift.z, 0f));

            bool reading = game.story != null && game.story.notebook.IsOpen;
            fall.enabled = s.rain > 0.01f && !reading;
            fall.transform.position = eye;
            if (!reading) DrawSplashes(dt, s, eye, canopy);
            ShowBarrel(s);
            UpdateSound(dt, s, eye, canopy);
        }

        private void ShowBarrel(WeatherState s)
        {
            float y = RainSpots.WaterHeight(s.barrel), r = RainSpots.WaterRadius(y);
            barrelWater.position = new Vector3(RainSpots.BarrelX, y, RainSpots.BarrelZ);
            barrelWater.localScale = new Vector3(r, 1f, r);
            gutterStream.enabled = s.runoff > 0.01f;
            streamMaterial.SetFloat(AmountId, s.runoff);
            streamMaterial.SetFloat(FloorId, y);
        }

        private void DrawSplashes(float dt, WeatherState s, Vector3 eye, float canopy)
        {
            int wanted = s.rain > 0.02f ? (int)(MaxSplashes * Mathf.Lerp(0.25f, 1f, s.rain) * canopy) : 0;
            int count = 0;
            for (int i = 0; i < splashes.Length; i++)
            {
                splashes[i].age += dt / Mathf.Max(splashes[i].life, 0.05f);
                if (splashes[i].age >= 1f && (i >= wanted || !Place(ref splashes[i], i, s, eye))) continue;
                Splash p = splashes[i];
                matrices[count++] = Matrix4x4.TRS(p.at, Quaternion.identity, new Vector3(p.size, Mathf.Clamp(p.age, 0.02f, 1f), p.size));
            }
            if (count > 0) Graphics.DrawMeshInstanced(splashMesh, 0, splashMaterial, matrices, count, null, ShadowCastingMode.Off, false);
        }

        private static bool Place(ref Splash p, int index, WeatherState s, Vector3 eye)
        {
            float x, z, y;
            p.age = 0f;
            p.life = Random.Range(0.22f, 0.36f);
            p.size = Random.Range(0.022f, 0.045f);
            if (index < 8 && s.runoff > 0.05f)
            {
                // Chỗ nước máng dội xuống mặt thùng.
                y = RainSpots.WaterHeight(s.barrel);
                float a = Random.Range(0f, 6.2832f), d = Random.Range(0f, 0.05f);
                p.at = new Vector3(RainSpots.BarrelX + Mathf.Sin(a) * d, y + 0.004f, RainSpots.BarrelZ + 0.02f + Mathf.Cos(a) * d);
                p.size *= 1.5f;
                return true;
            }
            float angle = Random.Range(0f, 6.2832f), away = 0.7f + (SplashReach - 0.7f) * Mathf.Sqrt(Random.Range(0f, 1f));
            x = eye.x + Mathf.Sin(angle) * away;
            z = eye.z + Mathf.Cos(angle) * away;
            y = WalkMap.HeightAt(x, z);
            bool blocked = RainSpots.Sheltered(x, y, z) || RainSpots.Occupied(x, z, 0.03f) || GrassGenerator.IsHouse(x, z) && y < 0.1f || z > 28f && Creek.StreamDistance(x, z) < Creek.HalfWidth(z);
            if (blocked) { p.age = 1f; return false; }
            p.at = new Vector3(x, y + 0.006f, z);
            return true;
        }

        private void UpdateSound(float dt, WeatherState s, Vector3 eye, float canopy)
        {
            // Bước vào dưới mái: tiếng mưa ngoài trời nhỏ lại, tiếng gõ trên mái rõ lên.
            bool sheltered = RainSpots.Sheltered(eye.x, eye.y, eye.z);
            under = Mathf.MoveTowards(under, sheltered ? 1f : 0f, dt * 1.8f);
            float loud = Mathf.Pow(Mathf.Clamp01(s.rain), 0.7f);
            float nearHouse = 1f - Mathf.InverseLerp(1f, 9f, eye.z + 8.4f);
            Volume(open, loud * Mathf.Lerp(0.42f, 0.20f, under) * Mathf.Lerp(0.75f, 1f, canopy), dt);
            Volume(roof, loud * Mathf.Lerp(0.10f * nearHouse, 0.46f, under), dt);
            Volume(pour, Mathf.Clamp01(s.runoff * 1.3f) * 0.42f, dt);
        }

        private static void Volume(AudioSource s, float wanted, float dt)
        {
            s.volume = Mathf.MoveTowards(s.volume, wanted, dt * 0.35f);
            if (s.volume > 0.001f && !s.isPlaying) s.Play();
            else if (s.volume <= 0.001f && s.isPlaying) s.Stop();
        }

        private static Mesh BuildStreaks()
        {
            System.Random random = new System.Random(5);
            Vector3[] p = new Vector3[Streaks * 4];
            Color[] c = new Color[Streaks * 4];
            Vector2[] uv = new Vector2[Streaks * 4];
            int[] f = new int[Streaks * 6];
            for (int i = 0; i < Streaks; i++)
            {
                Color seed = new Color((float)random.NextDouble(), (float)random.NextDouble(), (float)random.NextDouble(), (float)random.NextDouble());
                for (int k = 0; k < 4; k++)
                {
                    c[i * 4 + k] = seed;
                    uv[i * 4 + k] = new Vector2(k % 2, k / 2);
                }
                Quad(f, i);
            }
            return Finish("VetMua", p, c, uv, f, 60f);
        }

        // Một vòng nước nằm ngang và bốn hạt bắn lên.
        private static Mesh BuildSplash()
        {
            const int parts = 5;
            Vector3[] p = new Vector3[parts * 4];
            Color[] c = new Color[parts * 4];
            Vector2[] uv = new Vector2[parts * 4];
            int[] f = new int[parts * 6];
            for (int i = 0; i < parts; i++)
            {
                float a = i * 1.7f + 0.4f;
                for (int k = 0; k < 4; k++)
                {
                    float u = k % 2, v = k / 2;
                    uv[i * 4 + k] = new Vector2(u, v);
                    p[i * 4 + k] = i == 0 ? new Vector3(u * 2f - 1f, 0f, v * 2f - 1f) : new Vector3(Mathf.Sin(a) * 0.55f, 0f, Mathf.Cos(a) * 0.55f);
                    c[i * 4 + k] = new Color(i == 0 ? 0f : 1f, i * 0.23f, 0f, 1f);
                }
                Quad(f, i);
            }
            return Finish("GiotBan", p, c, uv, f, 4f);
        }

        private static void Quad(int[] f, int i)
        {
            f[i * 6] = i * 4; f[i * 6 + 1] = i * 4 + 2; f[i * 6 + 2] = i * 4 + 1;
            f[i * 6 + 3] = i * 4 + 1; f[i * 6 + 4] = i * 4 + 2; f[i * 6 + 5] = i * 4 + 3;
        }

        private static Mesh Finish(string name, Vector3[] p, Color[] c, Vector2[] uv, int[] f, float size)
        {
            Mesh m = new Mesh { name = name, vertices = p, colors = c, uv = uv, triangles = f };
            m.bounds = new Bounds(Vector3.zero, Vector3.one * size); // shader tự đặt chỗ, nên báo khung rộng để không bị bỏ vẽ
            return m;
        }
    }
}
