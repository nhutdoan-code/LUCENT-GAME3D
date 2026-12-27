using UnityEngine;

namespace Lucent
{
    /// <summary>Nối các phần của vòng chơi: chăm cây, gió, thả hạt, vườn nở hoa, lưu game.</summary>
    public class GameController : MonoBehaviour
    {
        private const float FastForwardScale = 10f;
        private const float AutoSaveSeconds = 10f;
        private const int SeedsThatRoot = 2; // cả trăm hạt bay đi, chỉ một hai hạt gặp đất hợp

        [Header("Do menu Lucent > M2 tự gán")]
        public DayCycle day;
        public DandelionView plantView;
        public SeedFlight seedFlight;
        public MeadowFlowers meadow;
        public Collider plantCollider;
        public GameHud hud;
        public GrassField grass;
        public PlayerWalk player;
        public ChapterOne story;
        public GuestFlock guests;
        public HomeSigns home;

        private float saveTimer, messageUntil;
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
            Wind = new WindSim(System.Environment.TickCount);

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
            if (grass != null) grass.SetWind(Wind.Yaw, guests != null ? dt * guests.Breath : dt);
            Plant.Tick(dt, day.Sunlight, player != null && player.IsAwayFromPlant);
            meadow.Tick(dt);
            if (Plant.Stage != before) OnStageChanged();

            plantView.Show(Plant.Growth, Plant.State.health / 100f, day.IsNight, Wind.Yaw,
                Plant.IsFading, Plant.FadeAmount);

            saveTimer += Time.unscaledDeltaTime;
            if (saveTimer >= AutoSaveSeconds) SaveNow();
        }

        private void OnApplicationQuit() { SaveNow(); }

        private void OnDestroy() { Time.timeScale = 1f; }

        private bool IsPlantInReach()
        {
            if (player == null || player.IsNearPlant) return true;
            Say("Lại gần cây bồ công anh hơn.");
            return false;
        }

        public void WaterPlant()
        {
            if (!IsPlantInReach()) return;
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
            if (!IsPlantInReach()) return;
            if (!Plant.ReadyToRelease)
            {
                Say(Plant.IsFading ? "Hạt đã bay hết rồi." : "Cây chưa có hạt để thả.");
                return;
            }
            if (seedFlight.IsFlying) return;
            bool first = story != null && story.IsFirstRelease;
            if (first && Mathf.Abs(Wind.Yaw - ChapterOne.GateYaw) > 8f)
            {
                Say("Gió đang đổi hướng. Chờ một chút.");
                return;
            }

            SetFastForward(false);
            // Hạt nào rơi vào chỗ hợp thì nảy mầm. Kết quả lưu ngay để thoát game lúc hạt đang bay cũng không mất.
            int rooted = 0;
            seedFlight.Launch(plantView, Wind.Yaw, delegate(float x, float z, float seconds)
            {
                if (rooted < SeedsThatRoot && meadow.Sow(x, z, seconds)) rooted++;
            });
            Say(rooted > 0
                ? "Hạt bay " + Wind.DirectionName() + ". Cả trăm hạt, chỉ một hai hạt gặp được đất hợp."
                : "Hạt bay hết vào rừng.");

            if (first) story.OnSeedsReleased(plantView.HeadPosition);
            if (home != null) home.OnReleased(rooted);
            Plant.ReleaseSeeds();
            SaveNow();
        }

        public void ToggleCloseLook()
        {
            if (player != null && !player.IsSeated)
            {
                Say(player.IsNearPlant ? "Nhấn E để ngồi xuống ngắm cây." : "Lại gần cây bồ công anh hơn.");
                return;
            }
            FreeLookCamera look = Camera.main.GetComponent<FreeLookCamera>();
            if (look != null) look.ToggleFocus(plantView.HeadPosition);
        }

        /// <summary>Truyện cần nhịp bình thường thì tắt tua nhanh.</summary>
        public void SlowDown() { SetFastForward(false); }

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
            if (story != null && story.notebook.IsOpen) return;
            if (Input.GetKeyDown(KeyCode.Q)) WaterPlant();
            if (Input.GetKeyDown(KeyCode.Space)) ReleaseSeeds();
            if (Input.GetKeyDown(KeyCode.T)) ToggleFastForward();
            if (Input.GetKeyDown(KeyCode.F)) ToggleCloseLook();

            if (Input.GetMouseButtonDown(0))
            {
                mouseDownPosition = Input.mousePosition;
                mouseDownTime = Time.unscaledTime;
                mouseDownOnHud = hud.IsPointerOverPanel();
            }

            // Khi đi bộ không có con trỏ chuột, dùng phím thay cho bấm vào cây.
            if (player != null && !player.IsSeated) return;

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
                ? "Một hạt còn sót lại trên ụ đất. Vòng mới bắt đầu."
                : "Giai đoạn mới: " + GameHud.StageName(Plant.Stage) + ".");
            // Dừng tua nhanh để kịp ngắm và chọn hướng gió.
            if (Plant.ReadyToRelease) SetFastForward(false);
            SaveNow();
        }

        private void Apply(SaveData data)
        {
            Plant = new DandelionSim(data.plant);
            meadow.Restore(data.flowers);
            day.TimeOfDay = Mathf.Repeat(data.timeOfDay, 1f);
            day.Apply();
            if (story != null) story.Restore(this, data.story);
            if (guests != null && story != null) guests.Restore();
            if (home != null && story != null) home.Restore();
        }

        public void SaveNow()
        {
            saveTimer = 0f;
            if (Plant == null) return;
            SaveSystem.Save(new SaveData
            {
                plant = Plant.State,
                flowers = meadow.Snapshot(),
                timeOfDay = day.TimeOfDay,
                story = story != null ? story.State : new StoryState()
            });
        }

        private void SetFastForward(bool on)
        {
            FastForward = on;
            Time.timeScale = on ? FastForwardScale : 1f;
        }

        public void Say(string text)
        {
            Message = text;
            messageUntil = Time.unscaledTime + 5f;
        }
    }
}
