using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>
    /// Phần nhìn và nghe của mưa: vệt mưa quanh người, giọt văng trên đất, nước từ máng đổ xuống thùng, tiếng mưa.
    /// Luật mưa nằm trong WeatherSim, số đo dòng nước trong RainWater, giọt và bọt trong SplashSim.
    /// </summary>
    public class RainSky : MonoBehaviour
    {
        private const int Streaks = 7000;
        private const float SplashReach = 6f;
        private const float ImpactsPerSecond = 210f; // số giọt mưa chạm đất quanh người được vẽ hạt văng

        private static readonly int RainId = Shader.PropertyToID("_LucentRain");
        private static readonly int DriftId = Shader.PropertyToID("_LucentRainDrift");
        private static readonly int PoolId = Shader.PropertyToID("_LucentPool");
        private static readonly int ImpactId = Shader.PropertyToID("_LucentImpact");
        private static readonly int BedId = Shader.PropertyToID("_LucentBed");
        private static readonly int AmountId = Shader.PropertyToID("_Amount");
        private static readonly int RadiusId = Shader.PropertyToID("_Radius");
        private static readonly int SpeedId = Shader.PropertyToID("_Speed");
        private static readonly int LastId = Shader.PropertyToID("_Last");
        private static readonly int BeatId = Shader.PropertyToID("_Beat");
        private static readonly int RateId = Shader.PropertyToID("_Rate");
        private static readonly int FloorId = Shader.PropertyToID("_Floor");

        [Header("Do menu Lucent > M5.8 gán")]
        public GameController game;
        public Material fallMaterial, dropMaterial, splashMaterial;
        public Transform barrelWater;
        public MeshRenderer gutterStream, overflow;
        public AudioClip rainSound, roofSound, pourSound;

        private readonly Matrix4x4[] matrices = new Matrix4x4[SplashSim.MaxDrops + SplashSim.MaxBubbles];
        private SplashSim splash;
        private RainOnWater onWater;
        private MeshRenderer fall;
        private Mesh fallMesh, dropMesh;
        private Material streamMaterial, overflowMaterial;
        private AudioSource open, roof, pour;
        private Vector3 drift;
        private float clock, under, beat, impactDebt;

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
            dropMesh = BuildQuad();
            splash = new SplashSim(System.Environment.TickCount);
            onWater = new RainOnWater(transform, splashMaterial);
            streamMaterial = gutterStream.material; // bản riêng, không sửa file vật liệu
            overflowMaterial = overflow.material;
            gutterStream.GetComponent<MeshFilter>().mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 6f);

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
            if (onWater != null) onWater.Destroy();
            Shader.SetGlobalVector(ImpactId, new Vector4(0f, 0f, 0f, 0f));
            if (dropMesh != null) Destroy(dropMesh);
            if (streamMaterial != null) Destroy(streamMaterial);
            if (overflowMaterial != null) Destroy(overflowMaterial);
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
            // Mỗi giọt rơi nhanh chậm theo cỡ của nó (tính trong LucentRainFall.shader), ở đây chỉ cộng dồn thời gian.
            drift += new Vector3(Mathf.Sin(yaw) * 0.9f, -1f, Mathf.Cos(yaw) * 0.9f) * dt;
            if (drift.y < -1000f) drift = Vector3.zero;
            // Trong rừng tán lá hứng bớt mưa.
            float canopy = 1f - 0.45f * Mathf.InverseLerp(27f, 34f, eye.z);
            Shader.SetGlobalVector(RainId, new Vector4(s.rain * canopy, s.wet, s.puddle, clock));
            Shader.SetGlobalVector(DriftId, new Vector4(drift.x, drift.y, drift.z, 0f));
            Shader.SetGlobalFloat(BedId, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(12f, 80f, game.Plant.State.water)));

            bool reading = game.story != null && game.story.notebook.IsOpen;
            fall.enabled = s.rain > 0.01f && !reading;
            fall.transform.position = eye;
            FlowIntoBarrel(dt, s);
            if (s.rain > 0.03f) RainOnGround(dt, s, eye, canopy);
            splash.Tick(dt, surface, landing.x, landing.z, RainWater.ImpactPower(s.runoff, landingSpeed));
            onWater.Tick(eye, s.rain, surface, reading);
            if (!reading) DrawDrops();
            UpdateSound(dt, s, eye, canopy);
        }

        private float surface, landingSpeed;
        private Vector3 landing;

        // Từ lưu lượng trong máng suy ra dòng nước dày bao nhiêu, rơi tới đâu, đập mạnh cỡ nào.
        private void FlowIntoBarrel(float dt, WeatherState s)
        {
            float flow = s.runoff, radius = 0.0015f;
            surface = RainSpots.WaterHeight(s.barrel);
            float speed = RainWater.LipSpeed(flow), fallSeconds = RainWater.FallSeconds(RainWater.LipY - surface, 0f);
            landing = new Vector3(RainWater.LipX, surface, RainWater.LipZ + speed * fallSeconds);
            landingSpeed = RainWater.Gravity * fallSeconds;
            bool flowing = flow > 0f;
            gutterStream.enabled = flowing;
            if (flowing)
            {
                radius = RainWater.LipRadius(flow, speed);
                float rate = RainWater.DropsPerSecond(flow, radius), before = beat;
                beat += rate * dt;
                streamMaterial.SetFloat(RadiusId, radius);
                streamMaterial.SetFloat(SpeedId, speed);
                streamMaterial.SetFloat(LastId, fallSeconds + 0.02f);
                streamMaterial.SetFloat(BeatId, beat);
                streamMaterial.SetFloat(RateId, rate);
                streamMaterial.SetFloat(FloorId, surface);
                if (flow > 0.006f) splash.StrikePool(landing.x, surface, landing.z, flow, landingSpeed, dt);
                else if (Mathf.Floor(beat - rate * fallSeconds) > Mathf.Floor(before - rate * fallSeconds)) splash.Plop(landing.x, surface, landing.z, 1f, true);
                if (beat > 5000f) beat -= 5000f;
            }

            barrelWater.position = new Vector3(RainSpots.BarrelX, surface, RainSpots.BarrelZ);
            float r = RainSpots.WaterRadius(surface);
            barrelWater.localScale = new Vector3(r, 1f, r);
            Shader.SetGlobalVector(PoolId, new Vector4(RainSpots.BarrelX, RainSpots.BarrelZ, r, 0f));
            Shader.SetGlobalVector(ImpactId, new Vector4(landing.x, landing.z, flowing ? RainWater.ImpactPower(flow, landingSpeed) : 0f, clock));

            // Nước tràn miệng thùng bằng đúng lượng nước chảy vào.
            spill = Mathf.MoveTowards(spill, Mathf.Clamp01(game.Weather.Overflow / 0.12f), dt * 0.25f);
            overflow.enabled = spill > 0.01f;
            overflowMaterial.SetFloat(AmountId, spill);
        }

        private float spill;

        /// <summary>Nước tưới chạm đất.</summary>
        public void WetSoil(Vector3 at, float spread, int count) { splash.StrikeSoil(at.x, at.y, at.z, spread, count); }

        /// <summary>Bước chân xuống nước: nước văng lên quanh cổ chân.</summary>
        public void Step(float x, float y, float z, float strength)
        {
            for (int i = 0; i < 5; i++)
            {
                float a = Random.Range(0f, 6.2832f);
                splash.Plop(x + Mathf.Sin(a) * 0.09f, y + 0.002f, z + Mathf.Cos(a) * 0.09f, strength, false);
            }
        }

        // Giọt mưa đập xuống chỗ cứng thì vỡ thành vài hạt văng lên một hai phân. Rơi vào cỏ thì cỏ đỡ hết.
        private void RainOnGround(float dt, WeatherState s, Vector3 eye, float canopy)
        {
            impactDebt += dt * ImpactsPerSecond * s.rain * canopy;
            for (; impactDebt >= 1f; impactDebt--)
            {
                float angle = Random.Range(0f, 6.2832f), away = 0.6f + (SplashReach - 0.6f) * Mathf.Sqrt(Random.Range(0f, 1f));
                float x = eye.x + Mathf.Sin(angle) * away, z = eye.z + Mathf.Cos(angle) * away, y = WalkMap.HeightAt(x, z);
                if (OfferingStone.Covers(x, z, -0.10f)) // mặt trên tảng đá
                {
                    splash.Plop(x, OfferingStone.Top + 0.008f, z, Random.Range(0.15f, 0.65f) * s.rain, false);
                    continue;
                }
                bool hard = y > 0.1f && z < 0f || z > -7.2f && z < 28f && Mathf.Abs(x - GrassGenerator.PathCenter(z)) < 0.62f || PlantBed.Distance(x, z) < 0.30f;
                if (!hard || RainSpots.Sheltered(x, y, z) || RainSpots.Occupied(x, z, 0.03f) || GardenBeds.Covers(x, z, 0f)) continue;
                if (OfferingStone.Covers(x, z, 0.02f)) continue;
                splash.Plop(x, y + 0.002f, z, Random.Range(0.15f, 0.65f) * s.rain, false);
            }
        }

        // Mỗi giọt gói vận tốc, cỡ và chỗ đứng vào một ma trận, xem LucentDrops.shader.
        private void DrawDrops()
        {
            int n = 0;
            for (int i = 0; i < splash.dropCount; i++)
            {
                SplashSim.Drop d = splash.drops[i];
                matrices[n++] = Pack(d.x, d.y, d.z, d.vx, d.vy, d.vz, d.radius, 0f, 1f);
            }
            for (int i = 0; i < splash.bubbleCount; i++)
            {
                float r, clear;
                SplashSim.Look(splash.bubbles[i], out r, out clear);
                matrices[n++] = Pack(splash.bubbles[i].x, surface, splash.bubbles[i].z, 0f, 0f, 0f, r, 1f, clear);
            }
            if (n > 0) Graphics.DrawMeshInstanced(dropMesh, 0, dropMaterial, matrices, n, null, ShadowCastingMode.Off, false);
        }

        private static Matrix4x4 Pack(float x, float y, float z, float vx, float vy, float vz, float radius, float kind, float clear)
        {
            Matrix4x4 m = Matrix4x4.identity;
            m.m00 = vx; m.m10 = vy; m.m20 = vz;
            m.m01 = radius; m.m11 = kind; m.m21 = clear;
            m.m03 = x; m.m13 = y; m.m23 = z;
            return m;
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
            Volume(pour, Mathf.Pow(RainWater.ImpactPower(s.runoff, landingSpeed), 0.5f) * 0.46f, dt);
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

        private static Mesh BuildQuad()
        {
            Vector3[] p = new Vector3[4];
            Color[] c = new Color[4];
            Vector2[] uv = new Vector2[4];
            int[] f = new int[6];
            for (int k = 0; k < 4; k++) uv[k] = new Vector2(k % 2, k / 2);
            Quad(f, 0);
            return Finish("GiotNuoc", p, c, uv, f, 60f);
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
