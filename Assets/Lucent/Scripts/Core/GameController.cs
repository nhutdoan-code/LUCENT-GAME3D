using UnityEngine;

namespace Lucent
{
    /// <summary>Nối các phần của vòng chơi: chăm cây, gió, thả hạt, vùng đất, lưu game.</summary>
    public class GameController : MonoBehaviour
    {
        private const float FastForwardScale = 10f;
        private const float AutoSaveSeconds = 10f;
        private const float ConfirmSeconds = 5f;

        [Header("Do menu Lucent > M2 tự gán")]
        public DayCycle day;
        public DandelionView plantView;
        public SeedFlight seedFlight;
        public SeedZone[] zones;
        public Transform windFlag;
        public Collider plantCollider;
        public GameHud hud;
        public GrassField grass;

        private float[] zoneProgress;
        private float saveTimer, messageUntil, releaseConfirmUntil;
        private Vector3 mouseDownPosition;
        private float mouseDownTime;
        private bool mouseDownOnHud;

        public DandelionSim Plant { get; private set; }
        public WindSim Wind { get; private set; }
        public bool FastForward { get; private set; }
        public string Message { get; private set; }
        public bool HasMessage { get { return Time.unscaledTime < messageUntil; } }

        private void Start()
        {
            float[] yaws = new float[zones.Length];
            for (int i = 0; i < zones.Length; i++) yaws[i] = zones[i].Yaw;
            Wind = new WindSim(yaws, System.Environment.TickCount);

            Apply(SaveSystem.Load());
            SetFastForward(false);
        }

        private void Update()
        {
            HandleInput();

            float dt = Time.deltaTime;
            GrowthStage before = Plant.Stage;
            Wind.Tick(dt);
            day.Tick(dt, Wind.Yaw);
            if (grass != null) grass.SetWind(Wind.Yaw, dt);
            Plant.Tick(dt, day.Sunlight);
            if (Plant.Stage != before) OnStageChanged();

            plantView.Show(Plant.Growth, Plant.State.health / 100f, day.IsNight, Wind.Yaw,
                Plant.IsFading, Plant.FadeAmount);
            windFlag.rotation = Quaternion.Euler(0f, Wind.Yaw, 0f);

            saveTimer += Time.unscaledDeltaTime;
            if (saveTimer >= AutoSaveSeconds) SaveNow();
        }

        private void OnApplicationQuit() { SaveNow(); }

        private void OnDestroy() { Time.timeScale = 1f; }

        public float ZoneProgress(int index) { return zoneProgress[index]; }

        public void WaterPlant()
        {
            if (Plant.State.water > 90f)
            {
                Say("Đất còn ẩm, chưa cần tưới thêm.");
                return;
            }
            Plant.Water();
            Say("Đã tưới nước.");
        }

        public void ReleaseSeeds()
        {
            if (!Plant.ReadyToRelease)
            {
                Say(Plant.IsFading ? "Hạt đã bay hết rồi." : "Cây chưa có hạt để thả.");
                return;
            }
            if (seedFlight.IsFlying) return;

            int zone = Wind.ZoneAhead();
            if (zone < 0 && Time.unscaledTime > releaseConfirmUntil)
            {
                releaseConfirmUntil = Time.unscaledTime + ConfirmSeconds;
                Say("Gió chưa thổi về gò nào. Hãy chờ gió đổi hướng, hoặc bấm lần nữa để vẫn thả.");
                return;
            }
            releaseConfirmUntil = 0f;

            SetFastForward(false);
            if (zone >= 0)
            {
                // Ghi kết quả ngay để thoát game lúc hạt đang bay cũng không mất.
                bool alreadyGreen = zoneProgress[zone] >= 1f;
                zoneProgress[zone] = 1f;
                SeedZone target = zones[zone];
                seedFlight.Launch(plantView, Wind.Yaw, target, delegate
                {
                    target.SetProgress(1f, false);
                    Say(alreadyGreen
                        ? "Hạt rơi xuống " + target.displayName + ", nơi vốn đã xanh."
                        : "Đất ở " + target.displayName + " đang xanh trở lại.");
                });
                Say("Hạt bay về phía " + target.displayName + ".");
            }
            else
            {
                seedFlight.Launch(plantView, Wind.Yaw, null, null);
                Say("Hạt bay ra cánh đồng.");
            }

            Plant.ReleaseSeeds();
            SaveNow();
        }

        public void ToggleCloseLook()
        {
            FreeLookCamera look = Camera.main.GetComponent<FreeLookCamera>();
            if (look != null) look.ToggleFocus(plantView.HeadPosition);
        }

        public void ToggleFastForward() { SetFastForward(!FastForward); }

        public void ResetGame()
        {
            seedFlight.Stop();
            SetFastForward(false);
            Apply(new SaveData());
            SaveNow();
            Say("Đã bắt đầu lại từ đầu.");
        }

        private void HandleInput()
        {
            if (Input.GetKeyDown(KeyCode.W)) WaterPlant();
            if (Input.GetKeyDown(KeyCode.Space)) ReleaseSeeds();
            if (Input.GetKeyDown(KeyCode.T)) ToggleFastForward();
            if (Input.GetKeyDown(KeyCode.F)) ToggleCloseLook();

            if (Input.GetMouseButtonDown(0))
            {
                mouseDownPosition = Input.mousePosition;
                mouseDownTime = Time.unscaledTime;
                mouseDownOnHud = hud.IsPointerOverPanel();
            }

            // Bấm nhanh mới là chọn cây; giữ và kéo là xoay camera.
            if (Input.GetMouseButtonUp(0) && !mouseDownOnHud
                && Time.unscaledTime - mouseDownTime < 0.35f
                && (Input.mousePosition - mouseDownPosition).sqrMagnitude < 64f)
            {
                Ray ray = Camera.main.ScreenPointToRay(Input.mousePosition);
                RaycastHit hit;
                if (plantCollider.Raycast(ray, out hit, 10f))
                {
                    if (Plant.ReadyToRelease) ReleaseSeeds();
                    else WaterPlant();
                }
            }
        }

        private void OnStageChanged()
        {
            Say(Plant.Stage == GrowthStage.Seed
                ? "Một hạt còn sót lại trong bồn. Vòng mới bắt đầu."
                : "Giai đoạn mới: " + GameHud.StageName(Plant.Stage) + ".");
            // Dừng tua nhanh để kịp chọn hướng gió.
            if (Plant.ReadyToRelease) SetFastForward(false);
            SaveNow();
        }

        private void Apply(SaveData data)
        {
            Plant = new DandelionSim(data.plant);
            zoneProgress = new float[zones.Length];
            for (int i = 0; i < zones.Length; i++)
            {
                zoneProgress[i] = i < data.zoneProgress.Length ? Mathf.Clamp01(data.zoneProgress[i]) : 0f;
                zones[i].SetProgress(zoneProgress[i], true);
            }
            day.TimeOfDay = Mathf.Repeat(data.timeOfDay, 1f);
            day.Apply();
        }

        private void SaveNow()
        {
            saveTimer = 0f;
            if (Plant == null) return;
            SaveSystem.Save(new SaveData
            {
                plant = Plant.State,
                zoneProgress = zoneProgress,
                timeOfDay = day.TimeOfDay
            });
        }

        private void SetFastForward(bool on)
        {
            FastForward = on;
            Time.timeScale = on ? FastForwardScale : 1f;
        }

        private void Say(string text)
        {
            Message = text;
            messageUntil = Time.unscaledTime + 5f;
        }
    }
}
