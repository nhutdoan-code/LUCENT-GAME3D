using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Dòng suối nhỏ xuất hiện trong sân sau một đêm mưa lớn, rồi ở lại luôn.
    /// Mực nước, tốc độ và độ đục theo lượng mưa thật, xem Brook và WeatherSim. Game cố ý không giải thích vì sao nó tới.
    /// </summary>
    public class YardBrook : MonoBehaviour
    {
        private static readonly int BrookId = Shader.PropertyToID("_LucentBrook");
        private const float SurfaceFaster = 1.25f; // mặt nước chảy nhanh hơn trung bình cả dòng chừng một phần tư
        private const float DuskFrom = 0.60f, DuskTo = 0.72f; // mây kéo tới lúc xế chiều, mưa đổ khi trời tối
        private const float StormSeconds = 58f;               // mưa hết đêm, gần sáng mới ngớt

        [Header("Do menu Lucent > M5.9 gán")]
        public GameController game;
        public GameObject parts;     // lòng suối, đá, cây, dấu chân
        public Transform water;
        public AudioSource sound;

        private static readonly int StepsId = Shader.PropertyToID("_LucentSteps");
        private static readonly int FlowId = Shader.PropertyToID("_LucentFlow");
        private const float Stride = 0.62f;
        private readonly Vector4[] steps = new Vector4[4];
        private Vector3 lastStep;
        private int nextStep;

        private float length, clock;
        private float depth, travel, waited, looked, lookedBank;

        private StoryState State { get { return game.story.State; } }

        /// <summary>Vừa nạp game hoặc chơi lại từ đầu.</summary>
        public void Restore()
        {
            depth = Brook.DepthFor(game.Weather.BrookFlow);
            length = Brook.WayAt(Brook.From);
            waited = looked = lookedBank = 0f;
            Show();
        }

        /// <summary>Phím thử: cho suối hiện ra hoặc mất đi ngay.</summary>
        public void Toggle()
        {
            State.brook = !State.brook;
            State.brookDue = State.toldBrook = State.toldBank = false;
            Restore();
            game.SaveNow();
        }

        private void Show()
        {
            WalkMap.BrookFlows = State.brook;
            parts.SetActive(State.brook);
            water.gameObject.SetActive(State.brook);
            Apply();
        }

        private void Apply()
        {
            Shader.SetGlobalVector(FlowId, new Vector4(Brook.SpeedFor(game.Weather.BrookFlow) * SurfaceFaster, clock, length, 0f));
            Shader.SetGlobalVector(BrookId, new Vector4(State.brook ? 1f : 0f, depth, game.Weather.BrookMurk, travel));
        }

        private void OnDestroy()
        {
            WalkMap.BrookFlows = false;
            Shader.SetGlobalVector(BrookId, Vector4.zero);
        }

        private void Update()
        {
            if (game == null || game.Weather == null || game.story == null || game.story.State == null) return;
            Transform eye = Camera.main.transform;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (!State.brook)
            {
                if (sound.isPlaying) sound.Stop();
                WaitForStorm(eye, dt);
                return;
            }

            float flow = game.Weather.BrookFlow;
            depth = Mathf.Lerp(depth, Brook.DepthFor(flow), 1f - Mathf.Exp(-dt / 1.5f));
            travel += Brook.SpeedFor(flow) * SurfaceFaster * dt;
            clock = Mathf.Repeat(clock + dt, 1150f); // bội số của chu kỳ hoa văn trong shader
            water.localPosition = new Vector3(0f, depth, 0f);
            Apply();
            Wade(eye, dt);
            UpdateSound(eye.position, flow, dt);
            Tell(eye, dt);
        }

        // Lội qua suối: mỗi bước để lại một vòng sóng và ít nước văng.
        private void Wade(Transform eye, float dt)
        {
            for (int i = 0; i < steps.Length; i++) steps[i].z += dt;
            Vector3 e = eye.position;
            float surface = Brook.MeanBedY(e.z) + depth;
            Vector3 moved = e - lastStep;
            moved.y = 0f;
            if (!game.player.IsSeated && moved.magnitude > Stride && Brook.Along(e.z))
            {
                lastStep = e;
                float side = nextStep % 2 == 0 ? 0.09f : -0.09f;
                Vector3 foot = e + Quaternion.Euler(0f, eye.eulerAngles.y, 0f) * new Vector3(side, 0f, 0.12f);
                if (Brook.HeightAt(foot.x, foot.z) < surface - 0.015f)
                {
                    float strength = Mathf.Lerp(0.55f, 1f, Mathf.InverseLerp(1f, 3f, game.player.Speed));
                    steps[nextStep % steps.Length] = new Vector4(foot.x, foot.z, 0f, strength);
                    if (game.rain != null) game.rain.Step(foot.x, surface, foot.z, strength);
                }
                nextStep = (nextStep + 1) % 1000;
            }
            Shader.SetGlobalVectorArray(StepsId, steps);
        }

        private void WaitForStorm(Transform eye, float dt)
        {
            float now = game.day.TimeOfDay;
            WeatherState w = game.Weather.State;
            // Người chơi đã gặp con suối trong rừng: tới một buổi chiều thì trời đổ mưa lớn.
            if (State.driftSeen && !State.brookDue && now > DuskFrom && now < DuskTo && w.rainLeft < 20f && !game.HoldRain)
                game.Weather.StartStorm(StormSeconds);
            if (State.driftSeen && !State.brookDue && game.day.IsNight && game.Weather.IsHeavyRain)
            {
                State.brookDue = true;
                game.SaveNow();
            }
            if (!State.brookDue || now > 0.03f && now < 0.88f) { waited = 0f; return; }

            // Chỉ đổi khi không nhìn thấy. Cứ nhìn mãi về phía đó thì dễ dãi dần: đêm mưa tối, khóe mắt không nhận ra.
            waited += dt;
            if (!game.story.notebook.IsOpen && !IsUnseen(eye, Mathf.Lerp(75f, 32f, waited / 14f))) return;
            State.brook = true;
            State.brookDue = false;
            Restore();
            game.SaveNow();
        }

        private static bool IsUnseen(Transform eye, float angle)
        {
            for (float z = Brook.To; z < Brook.From; z += 1f)
            {
                Vector3 to = new Vector3(Brook.CenterX(z), 0f, z) - eye.position;
                if (to.magnitude < 22f && Vector3.Angle(eye.forward, to) < angle) return false;
            }
            return true;
        }

        // Tiếng nước ở đúng đoạn suối gần người chơi nhất.
        private void UpdateSound(Vector3 eye, float flow, float dt)
        {
            float best = float.MaxValue, at = 0f;
            for (float z = Brook.To; z < Brook.From; z += 0.8f)
            {
                float dx = Brook.CenterX(z) - eye.x, dz = z - eye.z, d = dx * dx + dz * dz;
                if (d < best) { best = d; at = z; }
            }
            Vector3 place = new Vector3(Brook.CenterX(at), 0f, at);
            float k = 1f - Mathf.Exp(-dt / 0.5f);
            sound.transform.position = sound.isPlaying ? Vector3.Lerp(sound.transform.position, place, k) : place;
            sound.volume = Mathf.Lerp(sound.volume, Mathf.Lerp(0.16f, 0.50f, Mathf.InverseLerp(17f, 84f, flow)), k);
            sound.pitch = 1.18f; // suối nhỏ nghe trong hơn suối rừng
            if (!sound.isPlaying) sound.Play();
        }

        private void Tell(Transform eye, float dt)
        {
            if (game.story.IsBusy || game.player.IsSeated) { looked = lookedBank = 0f; return; }
            Vector3 e = eye.position, f = eye.forward;
            if (!State.toldBrook)
            {
                Vector3 spot = e + f * (e.y / Mathf.Max(0.12f, -f.y));
                bool sees = !game.day.IsNight && f.y < -0.12f && Brook.Along(spot.z) && Mathf.Abs(Brook.Across(spot.x, spot.z)) < 1.3f && (spot - e).magnitude < 8f;
                looked = sees ? looked + dt : 0f;
                if (looked < 0.7f) return;
                State.toldBrook = true;
                game.story.Tell("Có một dòng nước chảy qua sân. Hôm qua chỗ này còn là cỏ.");
                game.SaveNow();
                return;
            }
            if (State.toldBank) return;
            Vector3 down = e + f * (e.y / Mathf.Max(0.3f, -f.y));
            lookedBank = f.y < -0.4f && Brook.Mud(down.x, down.z) > 0.5f && (down - e).magnitude < 3f ? lookedBank + dt : 0f;
            if (lookedBank < 0.6f) return;
            State.toldBank = true;
            game.story.Tell("Trên bãi bùn có dấu hai móng, đi ngược dòng nước.");
            game.SaveNow();
        }
    }
}
