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
        public RainSky rain;
        public WaterCan can;
        public YardBrook brook;
        public Hands hands;
        public GardenView garden;
        public PlantingTable table;

        /// <summary>Rổ cây giống, chỉ khi nó đang ở trên tay. Không thì null.</summary>
        public SeedBasket Basket { get { return table != null && table.basket != null && table.basket.NeedsHand ? table.basket : null; } }

        /// <summary>Tay phải đang xách bình hoặc xách rổ.</summary>
        public bool IsCarrying { get { return can != null && can.NeedsHand || Basket != null; } }
        public string CarryText { get { return Basket != null ? "Tay đang xách rổ. Nhấn G để đặt rổ xuống." : "Tay đang xách bình tưới."; } }

        private float saveTimer, messageUntil;
        private GardenState keptGarden = new GardenState();
        private Vector3 mouseDownPosition;
        private float mouseDownTime;
        private bool mouseDownOnHud;

        public DandelionSim Plant { get; private set; }
        public WindSim Wind { get; private set; }
        public WeatherSim Weather { get; private set; }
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
            if (rain != null)
            {
                Weather.Tick(dt, day.Sunlight, HoldRain);
                day.Overcast = Weather.State.overcast;
                day.Rain = Weather.State.rain;
            }
            day.Tick(dt, Wind.Yaw);
            if (grass != null) grass.SetWind(Wind.Yaw, guests != null ? dt * guests.Breath : dt);
            Plant.Tick(dt, day.Sunlight, player != null && player.IsAwayFromPlant);
            Plant.Rain(Weather.State.rain * dt);
            meadow.Tick(dt);
            if (garden != null) garden.Tick(player != null && player.IsOutsideGate ? dt * 0.35f : dt, day.Sunlight, Weather.State.rain); // đi rừng xa thì ở nhà trôi chậm lại, không phạt người mải khám phá
            plantView.Damp = Weather.IsDamp;
            if (Plant.Stage != before) OnStageChanged();

            plantView.Show(Plant.Growth, Plant.State.health / 100f, day.IsNight || Weather.IsRaining, Wind.Yaw,
                Plant.IsFading, Plant.FadeAmount);

            saveTimer += Time.unscaledDeltaTime;
            if (saveTimer >= AutoSaveSeconds) SaveNow();
        }

        private void OnApplicationQuit() { SaveNow(); }

        private void OnDestroy() { Time.timeScale = 1f; }

        /// <summary>Đang có chuyện của truyện hoặc hạt đang bay thì khoan đổ mưa.</summary>
        public bool HoldRain
        {
            get
            {
                return seedFlight.IsFlying || story != null && (story.IsBusy || story.guides.IsWaiting || story.IsFirstRelease && Plant.ReadyToRelease);
            }
        }

        /// <summary>Nước vừa chạm gốc cây.</summary>
        public void OnWatered()
        {
            Plant.Water();
            Say("Đã tưới nước.");
            SaveNow();
        }

        private bool IsPlantInReach()
        {
            if (player == null || player.IsNearPlant) return true;
            Say("Lại gần cây bồ công anh hơn.");
            return false;
        }

        public void WaterPlant()
        {
            if (!IsPlantInReach() || hands != null && hands.IsTouching) return;
            if (Basket != null) { Say(CarryText); return; }
            if (Plant.State.water > 90f)
            {
                Say("Đất còn ẩm, chưa cần tưới thêm.");
                return;
            }
            if (can != null) can.Pour();
            else OnWatered();
        }

        /// <summary>Đang nhìn vào luống trồng thì phím Q tưới cho luống.</summary>
        /// <returns>false nếu không phải chuyện của luống.</returns>
        private bool WaterBed()
        {
            int crop = garden != null && can != null ? garden.Facing(player) : -1;
            if (crop < 0) return false;
            if (can.IsBusy || hands != null && hands.IsPlanting) return true;
            string name = GardenView.Name(crop);
            if (garden.Sim.IsDead(crop)) Say(name + " đã chết khô, tưới cũng không sống lại.");
            else if (!can.IsCarried) Say("Bình tưới để cạnh cây bồ công anh. Lại đó, nhấn C để xách.");
            else if (garden.Sim.State.water[crop] > 0.80f) Say("Đất còn ẩm, chưa cần tưới thêm.");
            else
            {
                float rose;
                Vector3 at = garden.Spot(crop, player.BaseEye, player.Map, out rose);
                can.PourAt(at, rose, delegate
                {
                    garden.Sim.Water(crop);
                    Say("Đã tưới " + name.ToLower() + ".");
                    SaveNow();
                });
            }
            return true;
        }

        private void PullDead()
        {
            int crop = garden != null ? garden.Facing(player) : -1;
            if (crop < 0 || !garden.Sim.IsDead(crop)) return;
            garden.Clear(crop);
            Say("Đã nhổ hết cây khô. Cây giống mới để trên bàn ngoài hiên.");
            SaveNow();
        }

        public void ReleaseSeeds()
        {
            if (!IsPlantInReach()) return;
            if (!Plant.ReadyToRelease)
            {
                Say(Plant.IsFading ? "Hạt đã bay hết rồi." : "Cây chưa có hạt để thả.");
                return;
            }
            if (seedFlight.IsFlying || hands != null && hands.IsTouching) return;
            if (can != null && can.IsBusy) return;
            if (Weather.IsDamp)
            {
                Say(Weather.IsRaining ? "Mưa làm chùm lông của hạt khép lại, chưa bay được." : "Hạt còn ướt, chùm lông chưa xòe ra.");
                return;
            }
            bool first = story != null && story.IsFirstRelease;
            if (first && Mathf.Abs(Wind.Yaw - ChapterOne.GateYaw) > 8f)
            {
                Say("Gió đang đổi hướng. Chờ một chút.");
                return;
            }

            SetFastForward(false);
            // Đưa tay chạm vào cầu hạt rồi hạt mới rời ra. Tay không với tới thì gió tự cuốn đi.
            if (hands == null || !hands.Touch(plantView.HeadPosition, LetSeedsGo)) LetSeedsGo();
        }

        private void LetSeedsGo()
        {
            if (!Plant.ReadyToRelease || seedFlight.IsFlying) return;
            bool first = story != null && story.IsFirstRelease;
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
            if (Input.GetKeyDown(KeyCode.Q) && !WaterBed()) WaterPlant();
            if (can != null && Input.GetKeyDown(KeyCode.C) && !(hands != null && hands.IsPlanting)) { if (Basket != null) Say(CarryText); else can.PickOrPut(); }
            if (Input.GetKeyDown(KeyCode.E)) PullDead();
            if (Input.GetKeyDown(KeyCode.Space)) ReleaseSeeds();
            if (Input.GetKeyDown(KeyCode.T)) ToggleFastForward();
            if (rain != null && Input.GetKeyDown(KeyCode.F4)) Weather.Toggle(); // phím thử, bỏ đi khi xuất bản
            if (brook != null && Input.GetKeyDown(KeyCode.F6)) brook.Toggle(); // phím thử, bỏ đi khi xuất bản
            if (garden != null && Input.GetKeyDown(KeyCode.F7)) { float grown = garden.Skip(); Say(grown < 0f ? "Phím thử: cả hai luống đã trống." : "Phím thử: cây trong luống lớn tới " + Mathf.RoundToInt(grown * 100f) + "%."); if (table != null) table.Refill(); } // bỏ đi khi xuất bản
            if (garden != null && Input.GetKeyDown(KeyCode.F8)) { garden.Parch(90f); Say("Phím thử: bỏ khát thêm 90 giây."); } // bỏ đi khi xuất bản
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
            Weather = new WeatherSim(data.weather, System.Environment.TickCount);
            meadow.Restore(data.flowers);
            day.TimeOfDay = Mathf.Repeat(data.timeOfDay, 1f);
            day.Apply();
            if (story != null) story.Restore(this, data.story);
            if (guests != null && story != null) guests.Restore();
            if (home != null && story != null) home.Restore();
            if (can != null) can.Restore();
            if (hands != null) hands.Restore();
            if (brook != null && story != null) brook.Restore();
            keptGarden = data.garden;
            if (garden != null) garden.Restore(data.garden);
            if (table != null) table.Restore();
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
                weather = Weather.State,
                garden = garden != null && garden.Sim != null ? garden.Sim.State : keptGarden,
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
