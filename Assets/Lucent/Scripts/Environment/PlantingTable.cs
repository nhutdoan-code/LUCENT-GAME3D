using System;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Trồng cây trong luống. Cây giống nằm trong rổ trên bàn ngoài hiên; xách rổ ra đặt cạnh luống một lần,
    /// rồi mỗi lần nhấn E tay lấy một cây trong rổ, hạ xuống hốc và vun đất lấp lại. Giữ E thì trồng tiếp cây sau.
    /// Trong rổ luôn còn đúng số cây giống mà luống đang thiếu.
    /// </summary>
    public class PlantingTable : MonoBehaviour
    {
        // Bàn kê sát lan can, bên phải lối lên hiên. Phải khớp với WalkMap.
        public const float X = 0.15f, Y = 0.515f, Z = -7.76f;

        // Chỗ của từng cây giống trong rổ: x, y, z, xoay, so với đáy rổ. In ra từ build_table.py (dòng CHO).
        private static readonly float[][,] Places =
        {
            new[,] { { -0.1099f, 0.0740f, 0.0038f, 270f }, { -0.0136f, 0.0830f, -0.0970f, 210f }, { 0.0482f, 0.0740f, 0.0989f, 10f }, { 0.0367f, 0.0740f, -0.0909f, 350f }, { -0.0640f, 0.0830f, -0.0820f, 10f }, { 0.0038f, 0.0740f, 0.1099f, 340f }, { -0.0895f, 0.0740f, -0.0399f, 180f }, { 0.0820f, 0.0740f, -0.0640f, 150f } },
            new[,] { { 0.0576f, 0.0300f, 0.0332f, 90f }, { 0.0000f, 0.0300f, 0.0665f, 270f }, { -0.0576f, 0.0300f, 0.0332f, 90f }, { -0.0576f, 0.0300f, -0.0333f, 270f }, { -0.0000f, 0.0300f, -0.0665f, 90f }, { 0.0576f, 0.0300f, -0.0333f, 270f } },
            new[,] { { 0.1142f, 0.0300f, 0.0201f, 40f }, { 0.0938f, 0.0300f, 0.0682f, 40f } },
            new[,] { { 0.0148f, 0.0620f, 0.0046f, 37f }, { -0.0114f, 0.0620f, 0.0105f, 174f }, { -0.0034f, 0.0620f, -0.0151f, 69f }, { 0.0034f, 0.0690f, 0.0151f, 142f }, { -0.0148f, 0.0690f, -0.0046f, 338f }, { 0.0114f, 0.0690f, -0.0105f, 294f } }
        };

        public static readonly string[] Names = { "một cây con dâu tây", "một củ khoai giống", "một cành lý chua đen", "một nhúm hạt đậu Hà Lan" };
        public static readonly Hands.SeedGrip[] Grips =
        {
            new Hands.SeedGrip { high = 0.054f, dip = 0.065f, curl = 0.66f },
            new Hands.SeedGrip { high = 0.046f, dip = 0.060f, curl = 0.22f },
            new Hands.SeedGrip { high = 0.170f, dip = 0.110f, curl = 0.72f, across = true },
            new Hands.SeedGrip { high = 0.010f, dip = 0.045f, curl = 0.70f }
        };
        // Cây giống nằm sâu dưới mặt đất bao nhiêu: rễ cây con, cả củ khoai, một phần ba cành giâm.
        private static readonly float[] Under = { 0.050f, 0.085f, 0.080f, 0f };
        private const float SowHigh = 0.020f; // tay rải hạt cao hơn đáy rãnh chừng này
        private const float Late = 0.30f;     // cây bên cạnh đã lớn hơn mức này thì không trồng xen nữa
        private const float Across = 1.03f;   // đứng sát khung luống thì với được bấy nhiêu

        [Header("Do menu Lucent > M5.13 gán")]
        public GameController game;
        public SeedBasket basket;

        private Transform[][] stock;
        private int crop = -1, slot = -1, place = -1; // sắp trồng cây gì vào chỗ nào, hoặc trả cây đang cầm về chỗ nào trong rổ
        private bool putBack, lift;
        private string note;
        private int nextCrop = -1, nextPlace = -1; // tay đang lấy cây trong rổ, lấy xong thì trồng vào đây

        private StoryState State { get { return game.story.State; } }
        private int Held { get { return HomeRules.IsSeed(State.held) ? State.held - HomeRules.Items * 2 - 1 : -1; } }

        private static int Model(int crop, int slot) { return crop == 0 ? slot : crop < 3 ? 7 + crop : 13; }

        private void Awake() { WalkMap.TableStands = true; }
        private void OnDestroy() { WalkMap.TableStands = false; }

        public void Restore()
        {
            if (game.garden == null || game.garden.Sim == null || game.home == null || game.home.seeds == null || basket == null) return;
            nextCrop = nextPlace = busy = -1;
            if (HomeRules.IsSeed(State.held)) State.held = 0; // cây đang cầm lúc thoát game nằm lại trong rổ
            game.home.ShowHeld();
            basket.Restore();
            if (stock == null)
            {
                stock = new Transform[Places.Length][];
                for (int c = 0; c < stock.Length; c++)
                {
                    stock[c] = new Transform[GardenSim.Places[c]];
                    for (int k = 0; k < stock[c].Length; k++)
                    {
                        stock[c][k] = game.home.seeds[Model(c, k)].Place(basket.body, "Giong_" + c + "_" + (k + 1), true);
                        stock[c][k].localPosition = new Vector3(Places[c][k, 0], Places[c][k, 1], Places[c][k, 2]);
                        stock[c][k].localRotation = Quaternion.Euler(0f, Places[c][k, 3], 0f);
                    }
                }
            }
            Refill();
        }

        /// <summary>Xếp lại rổ cho khớp với số chỗ trống trong luống.</summary>
        public void Refill()
        {
            if (stock == null) return;
            for (int c = 0; c < stock.Length; c++)
                for (int k = 0; k < stock[c].Length; k++) stock[c][k].gameObject.SetActive(true);
            Match();
        }

        private Vector3 PlaceOf(int c, int k) { return stock[c][k].position; }
        private Quaternion TurnOf(int c, int k) { return stock[c][k].rotation; }

        // Bớt hoặc thêm cho đủ số cây giống còn thiếu. Bình thường đã khớp sẵn, chỉ đổi khi nạp game hoặc vừa nhổ cây chết.
        private void Match()
        {
            if (stock == null) return;
            for (int c = 0; c < stock.Length; c++)
            {
                int want = game.garden.Sim.Free(c) - (Held == c ? 1 : 0) - (busy == c ? 1 : 0), have = 0;
                foreach (Transform t in stock[c]) if (t.gameObject.activeSelf) have++;
                for (int k = stock[c].Length - 1; k >= 0 && have != want; k--)
                {
                    bool on = stock[c][k].gameObject.activeSelf;
                    if (on != have > want) continue;
                    stock[c][k].gameObject.SetActive(!on);
                    have += on ? -1 : 1;
                }
            }
        }

        private int busy = -1; // loại cây đang được lấp đất: đã rời tay nhưng chưa tính là đã trồng

        /// <summary>Tìm xem người chơi đang nhìn vào rổ, hay vào hốc trống nào. Gọi mỗi khung hình.</summary>
        public bool Look(Transform eye)
        {
            crop = slot = place = -1;
            putBack = lift = false;
            note = null;
            if (stock == null || game.hands == null) return false;
            if (nextCrop >= 0 && game.hands.IsStill) PlantNext();
            if (game.player.IsSeated) return false;
            if (game.hands.IsPlanting || nextCrop >= 0) return true;
            Match();
            bool found = basket.NeedsHand || (Held >= 0 ? LookInto(eye) || LookAtBed(eye) : LookAtBasket(eye) || LookAtBed(eye));
            if (found) game.player.ClaimE();
            return found;
        }

        private static float Away(Vector3 eye, Vector3 at)
        {
            at -= eye;
            at.y = 0f;
            return at.magnitude;
        }

        private bool LookAtBasket(Transform eye)
        {
            Vector3 at = basket.Position + Vector3.up * 0.12f;
            lift = Away(eye.position, at) < 1.45f && Vector3.Angle(eye.forward, at - eye.position) < 15f;
            return lift;
        }

        // Đang cầm một cây giống (tay với không tới hốc nên còn trên tay): nhìn vào rổ thì trả lại được.
        private bool LookInto(Transform eye)
        {
            Vector3 at = basket.Position + Vector3.up * 0.12f;
            if (Away(eye.position, at) > 1.45f || Vector3.Angle(eye.forward, at - eye.position) > 18f) return false;
            crop = Held;
            slot = Array.FindIndex(stock[crop], delegate(Transform t) { return !t.gameObject.activeSelf; });
            putBack = slot >= 0;
            return putBack;
        }

        private bool BasketIsNear { get { return !basket.NeedsHand && State.basketOut && Away(game.player.BaseEye, basket.Position) < 2.1f; } }

        private bool LookAtBed(Transform eye)
        {
            int facing = game.garden.Facing(game.player);
            if (facing < 0) return false;
            GardenSim sim = game.garden.Sim;
            if (Held >= 0 && facing != Held) { note = "Nửa luống này dành cho " + GardenView.Name(facing).ToLower() + "."; return true; }
            if (sim.IsDead(facing) || sim.Free(facing) == 0) return false;
            if (sim.State.growth[facing] > Late)
            {
                if (Held < 0) return false;
                note = "Cây ở đây đã lớn, trồng xen lúc này sẽ bị che hết nắng.";
                return true;
            }
            if (Held < 0 && !BasketIsNear) { note = "Chỗ trồng " + GardenView.Name(facing).ToLower() + " còn trống. Xách rổ cây giống ra đặt cạnh luống."; return true; }
            place = FindPlace(facing, eye);
            if (place < 0) note = "Hốc trống ở mép bên kia, đi vòng sang đó mới với tới.";
            else crop = facing;
            return true;
        }

        // Hốc trống gần chỗ đang nhìn nhất mà tay với tới được.
        private int FindPlace(int c, Transform eye)
        {
            Vector3 look = eye.position + eye.forward * Mathf.Clamp((eye.position.y - 0.25f) / Mathf.Max(0.12f, -eye.forward.y), 0f, 3f);
            float nearest = float.MaxValue;
            int found = -1;
            for (int k = 0; k < GardenSim.Places[c]; k++)
            {
                Vector3 at = GardenSoil.Spot(c, k);
                if (game.garden.Sim.Plant(c, k) >= 0f || Nearest(c, at) > Across || Away(look, at) >= nearest) continue;
                nearest = Away(look, at);
                found = k;
            }
            return found;
        }

        // Đứng ở phía đang đứng, sát vào khung luống thì cách hốc bao xa.
        private float Nearest(int c, Vector3 at)
        {
            float[] bed = GardenBeds.Centers[c / 2];
            Vector3 me = game.player.BaseEye;
            float dx = me.x - bed[0], dz = me.z - bed[1], out_ = 0.35f; // đầu gỗ thò ra và bề dày thân người
            if (Mathf.Abs(dx) < GardenBeds.HalfX) return GardenBeds.HalfZ + out_ - Mathf.Sign(dz) * (at.z - bed[1]);
            return GardenBeds.HalfX + out_ - Mathf.Sign(dx) * (at.x - bed[0]);
        }

        /// <summary>Đang lấy cây trong rổ hoặc đang trồng.</summary>
        public bool IsWorking { get { return nextCrop >= 0 || again >= 0 || game.hands != null && game.hands.IsPlanting; } }

        private bool AtTable
        {
            get
            {
                Vector3 e = game.player.BaseEye;
                return e.z < -7.9f && e.z > -9.3f && Mathf.Abs(e.x - X) < 1.5f && Camera.main.transform.forward.z > 0.2f;
            }
        }

        public string Hint()
        {
            if (stock == null || game.player.IsSeated || game.hands == null || game.hands.IsPlanting || nextCrop >= 0) return null;
            if (basket.NeedsHand)
                return basket.IsBusy ? null : AtTable ? "Nhấn G để đặt rổ lên bàn." : game.garden.Facing(game.player) >= 0 ? "Nhấn G để đặt rổ xuống cạnh luống." : null;
            if (note != null) return note;
            if (lift) return State.held > 0 || game.IsCarrying ? null : "Nhấn E để xách rổ cây giống.";
            if (crop < 0 || game.IsCarrying) return null;
            if (putBack) return "Nhấn E để đặt lại vào rổ.";
            return "Nhấn E để trồng " + Names[crop] + ". Còn " + game.garden.Sim.Free(crop) + " chỗ, giữ E để trồng liên tiếp.";
        }

        /// <summary>Phím G khi đang xách rổ.</summary>
        /// <returns>false nếu tay không xách rổ.</returns>
        public bool PutBasket()
        {
            if (stock == null || !basket.NeedsHand) return false;
            basket.Put(AtTable);
            return true;
        }

        /// <summary>Phím E.</summary>
        /// <returns>false nếu không phải chuyện của rổ hay luống.</returns>
        public bool Use()
        {
            if (stock == null || game.hands == null || game.player.IsSeated) return false;
            if (game.hands.IsPlanting || nextCrop >= 0) return true;
            if (basket.NeedsHand) { if (!PutDownForWork()) game.Say("Tay đang xách rổ. Nhấn G để đặt rổ xuống."); return true; }
            if (crop < 0 && !lift) return note != null;
            if (game.IsCarrying) { game.Say(game.CarryText); return true; }
            if (lift) { if (!game.home.HandFull()) basket.Lift(); }
            else if (putBack) PutBack(crop, slot);
            else if (Held >= 0) Plant(crop, place);
            else if (!game.home.HandFull()) TakeFor(crop, place);
            return true;
        }

        // Đang xách rổ mà nhấn E ở luống hay ở bàn thì hiểu là muốn đặt rổ xuống để làm việc.
        private bool PutDownForWork()
        {
            if (!AtTable && game.garden.Facing(game.player) < 0) return false;
            basket.Put(AtTable);
            return true;
        }

        // Lấy một cây trong rổ, rồi trồng vào chỗ đã chọn.
        private void TakeFor(int c, int k)
        {
            int from = -1;
            float best = float.MaxValue;
            for (int i = 0; i < stock[c].Length; i++)
            {
                if (!stock[c][i].gameObject.activeSelf) continue;
                // Hạt thì bốc ở lớp trên trước; cây và củ thì lấy chỗ gần mình nhất.
                float cost = Away(game.player.BaseEye, PlaceOf(c, i)) - 20f * (c == 3 ? Places[c][i, 1] : 0f);
                if (cost >= best) continue;
                best = cost;
                from = i;
            }
            if (from < 0) return;
            nextCrop = c;
            nextPlace = k;
            game.hands.FetchSeed(PlaceOf(c, from), TurnOf(c, from), Grips[c], basket.StandToTake, delegate
            {
                stock[c][from].gameObject.SetActive(false);
                State.held = HomeRules.Items * 2 + 1 + c;
                State.seedling = c == 0 ? from : 0;
                game.home.PeasLeft = 4;
                game.home.ShowHeld();
            }, delegate { nextCrop = -1; game.home.TooFar(); });
        }

        private void PlantNext()
        {
            int c = nextCrop, k = nextPlace;
            nextCrop = nextPlace = -1;
            if (Held == c && game.garden.Sim.Plant(c, k) < 0f) Plant(c, k);
        }

        private void PutBack(int c, int k)
        {
            game.hands.LaySeed(PlaceOf(c, k), TurnOf(c, k), Grips[c], PlaceOf(c, k), delegate
            {
                stock[c][k].gameObject.SetActive(true);
                State.held = 0;
                game.home.ShowHeld();
            }, game.home.TooFar, null);
        }

        // ---------------------------------------------------------------- Trồng
        private void Plant(int c, int k)
        {
            Vector3 spot = GardenSoil.Spot(c, k);
            Quaternion turn = Quaternion.identity;
            Hands.SeedGrip grip = Grips[c];
            Action undone = delegate { busy = -1; game.garden.Abandon(c, k); game.home.PeasLeft = 4; Match(); };
            if (c == (int)GardenBeds.Crop.Pea) { Sow(k, grip, undone); return; }
            Vector3 bottom = spot + Vector3.down * Under[c];
            game.hands.LaySeed(bottom, turn, grip, spot, delegate { Let(c, k, bottom, turn); }, game.home.TooFar, undone, Cover(c, k, bottom + Vector3.up * grip.high));
        }

        // Buông tay: từ đây cây đứng ở luống, không còn trong tay.
        private void Let(int c, int k, Vector3 at, Quaternion turn)
        {
            Transform left = game.home.seeds[game.home.SeedModel].Place(game.garden.transform, "VuaTrong_" + c + "_" + k, true);
            left.SetPositionAndRotation(at, turn);
            game.garden.Drop(c, k, left);
            busy = c;
            State.held = 0;
            game.home.ShowHeld();
        }

        private void Done(int c, int k)
        {
            busy = -1;
            game.garden.Planted(c, k);
            int left = game.garden.Sim.Free(c);
            game.Say(left > 0 ? "Đã trồng. Còn " + left + " chỗ trống." : "Đã trồng kín chỗ của " + GardenView.Name(c).ToLower() + ". Tưới cho đất ẩm để cây bén rễ.");
            game.SaveNow();
            again = left > 0 && Input.GetKey(KeyCode.E) ? c : -1;
        }

        private int again = -1; // còn giữ phím E: trồng tiếp loại này

        private void Update()
        {
            if (again < 0 || game.hands == null || !game.hands.IsStill || nextCrop >= 0) return;
            int c = again;
            again = -1;
            if (!Input.GetKey(KeyCode.E) || !BasketIsNear || game.IsCarrying || State.held > 0) return;
            Match();
            int k = FindPlace(c, Camera.main.transform);
            if (k >= 0) TakeFor(c, k);
            else if (game.garden.Sim.Free(c) > 0) game.Say("Hốc trống còn lại ở mép bên kia, đi vòng sang đó mới với tới.");
        }

        // Tay đi trên mặt đất: đất cao tới đâu, đầu ngón ở ngay trên đó.
        private Vector3 OnSoil(int c, int k, Vector3 p, float above)
        {
            p.y = game.garden.SoilHeight(c, k, p) + above;
            return p;
        }

        // Vun đất từ đống bên cạnh vào hốc, vòng quanh gốc rồi ấn nhẹ. Cành giâm không có hốc nên chỉ ấn đất hai bên.
        private Hands.Trail Cover(int c, int k, Vector3 from)
        {
            Vector3 spot = GardenSoil.Spot(c, k);
            float side = GardenSoil.Side(c, k);
            bool stick = c == (int)GardenBeds.Crop.Currant, plant = c == (int)GardenBeds.Crop.Strawberry;
            if (stick) side = game.player.BaseEye.x > spot.x ? 1f : -1f;
            float heap = stick ? 0.045f : GardenSoil.HeapAt(c) + 0.012f, near = plant ? 0.040f : stick ? 0.030f : 0f;
            Vector3 last = from;
            Func<float, Vector3> path = delegate(float t)
            {
                // Ba lượt gạt: giữa, một bên, bên kia. Lượt cuối xoa phẳng quanh hốc.
                const float up = 0.14f;
                float reach, angle;
                if (t < up) { reach = heap; angle = 0f; }
                else if (t < 0.72f)
                {
                    float s = (t - up) / (0.72f - up) * 3f;
                    int n = Mathf.Min(2, (int)s);
                    float u = s - n;
                    reach = Mathf.Lerp(near, heap, 0.5f + 0.5f * Mathf.Cos(u * 2f * Mathf.PI));
                    angle = Mathf.Lerp(n == 0 ? 0f : n == 1 ? -28f : 28f, n == 0 ? -28f : n == 1 ? 28f : 0f, Mathf.SmoothStep(0f, 1f, u * 2f - 1f));
                }
                else
                {
                    float u = (t - 0.72f) / 0.28f;
                    reach = Mathf.Lerp(heap, stick ? 0.032f : plant ? 0.050f : 0.034f, Mathf.SmoothStep(0f, 1f, u * 4f));
                    angle = (plant ? 105f : stick ? 60f : 170f) * Mathf.Sin(u * 2f * Mathf.PI);
                }
                Vector3 p = spot + Quaternion.Euler(0f, angle, 0f) * new Vector3(side * reach, 0f, 0f);
                p = OnSoil(c, k, p, 0.005f);
                if (t < up)
                {
                    // Rút các ngón thẳng lên khỏi hốc rồi mới đưa sang đống đất.
                    float u = t / up, high = Mathf.Max(spot.y, p.y) + 0.045f;
                    if (stick) high = from.y + 0.01f;
                    Vector3 a = from, b = new Vector3(from.x, high, from.z), d = new Vector3(p.x, high, p.z);
                    p = u < 0.35f ? Vector3.Lerp(a, b, Mathf.SmoothStep(0f, 1f, u / 0.35f)) : u < 0.7f ? Vector3.Lerp(b, d, Mathf.SmoothStep(0f, 1f, (u - 0.35f) / 0.35f)) : Vector3.Lerp(d, p, Mathf.SmoothStep(0f, 1f, (u - 0.7f) / 0.3f));
                }
                last = p;
                return p;
            };
            return new Hands.Trail
            {
                seconds = stick ? 1.6f : 2.7f, curl = 0.50f, at = path,
                during = delegate(Vector3 tip, float dt) { if (tip.y < game.garden.SoilHeight(c, k, tip) + 0.020f) game.garden.Push(c, k, tip, dt); },
                done = delegate { Done(c, k); }
            };
        }

        // Rải bốn hạt dọc rãnh, rồi gạt đất từ gờ bên cạnh xuống lấp.
        private void Sow(int k, Hands.SeedGrip grip, Action undone)
        {
            int c = (int)GardenBeds.Crop.Pea;
            Vector3 spot = GardenSoil.Spot(c, k);
            float floor = spot.y - GardenSoil.Depth(c), side = GardenSoil.Side(c, k);
            // Rải từ đầu nào gần người hơn.
            bool turned = Mathf.Abs(GardenSoil.Seed(k, 3).z - game.player.BaseEye.z) < Mathf.Abs(GardenSoil.Seed(k, 0).z - game.player.BaseEye.z);
            Vector3[] at = new Vector3[4];
            for (int i = 0; i < 4; i++) { at[i] = GardenSoil.Seed(k, turned ? 3 - i : i); at[i].y = floor; }
            int fallen = 0;
            Vector3 over = Vector3.up * (SowHigh + grip.high);
            Action<Vector3> drop = delegate(Vector3 from)
            {
                Transform one = game.home.seeds[10].Place(game.garden.transform, "HatVuaRai_" + fallen, true);
                Vector3 land = new Vector3(from.x, floor - 0.001f, from.z);
                one.position = from;
                FallingSeed f = one.gameObject.AddComponent<FallingSeed>();
                f.land = land;
                game.garden.Drop(c, k, one);
                fallen++;
                if (fallen < 4) game.home.PeasLeft = 4 - fallen;
                else { busy = c; State.held = 0; game.home.PeasLeft = 4; }
                game.home.ShowHeld();
            };
            Hands.Trail sow = new Hands.Trail
            {
                seconds = 1.7f, curl = grip.curl,
                at = delegate(float t)
                {
                    float s = t * 3.15f;
                    int n = Mathf.Min(2, (int)s);
                    // Mỗi hạt dừng tay một nhịp ngắn.
                    return Vector3.Lerp(at[n], at[n + 1], Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((s - n) * 1.25f - 0.12f))) + over;
                },
                during = delegate(Vector3 tip, float dt)
                {
                    Vector3 to = tip - at[Mathf.Min(fallen, 3)];
                    if (fallen < 4 && to.x * to.x + to.z * to.z < 0.012f * 0.012f) drop(tip - Vector3.up * 0.006f);
                },
                enough = delegate { return fallen >= 4; }
            };
            Vector3 end = at[3] + over;
            Func<float, Vector3> back = delegate(float t)
            {
                const float up = 0.10f;
                float u = Mathf.Clamp01((t - up) / (1f - up)), along = u * 1.06f - 0.03f;
                float wave = 0.5f + 0.5f * Mathf.Cos(u * 6f * 2f * Mathf.PI);
                Vector3 p = at[3] + (at[0] - at[3]) * along;
                p.x += side * Mathf.Lerp(-0.004f, GardenSoil.HeapAt(c) + 0.008f, wave);
                p = OnSoil(c, k, p, 0.005f);
                if (t < up)
                {
                    float v = t / up, high = spot.y + 0.045f;
                    Vector3 b = new Vector3(end.x, high, end.z), d = new Vector3(p.x, high, p.z);
                    p = v < 0.4f ? Vector3.Lerp(end, b, v / 0.4f) : v < 0.7f ? Vector3.Lerp(b, d, (v - 0.4f) / 0.3f) : Vector3.Lerp(d, p, (v - 0.7f) / 0.3f);
                }
                return p;
            };
            Hands.Trail cover = new Hands.Trail
            {
                seconds = 3.2f, curl = 0.50f, at = back,
                during = delegate(Vector3 tip, float dt) { if (tip.y < game.garden.SoilHeight(c, k, tip) + 0.020f) game.garden.Push(c, k, tip, dt); },
                done = delegate { Done(c, k); }
            };
            game.hands.LaySeed(at[0] + Vector3.up * SowHigh, Quaternion.identity, grip, spot, null, game.home.TooFar, undone, sow, cover);
        }
    }
}
