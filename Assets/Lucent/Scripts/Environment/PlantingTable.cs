using System;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Bàn gỗ trên hiên, nơi để cây giống. Lấy ở đây, mang ra luống, tay hạ cây xuống hốc rồi vun đất lấp lại.
    /// Bốn loại trồng bốn cách: cây con tách từ ngó, củ nhú mầm, cành giâm cắm thẳng, hạt rải theo rãnh.
    /// Trên bàn luôn còn đúng số cây giống mà luống đang thiếu.
    /// </summary>
    public class PlantingTable : MonoBehaviour
    {
        // Bàn kê sát lan can, bên phải lối lên hiên. Phải khớp với WalkMap.
        public const float X = 0.15f, Y = 0.515f, Z = -7.76f;

        // Chỗ để từng cây giống trên bàn: x, y, z, xoay. In ra từ build_table.py (dòng CHO).
        private static readonly float[][,] Places =
        {
            new[,] { { -0.5870f, 0.7850f, -0.0825f, 0f }, { -0.4890f, 0.7850f, -0.0825f, 36f }, { -0.3910f, 0.7850f, -0.0825f, 0f }, { -0.2930f, 0.7850f, -0.0825f, 48f }, { -0.5870f, 0.7850f, 0.0425f, 156f }, { -0.4890f, 0.7850f, 0.0425f, 0f }, { -0.3910f, 0.7850f, 0.0425f, 108f }, { -0.2930f, 0.7850f, 0.0425f, 36f } },
            new[,] { { -0.1130f, 0.7960f, -0.0740f, 0f }, { -0.0300f, 0.7960f, -0.0740f, 94f }, { 0.0530f, 0.7960f, -0.0740f, 188f }, { -0.1130f, 0.7960f, 0.0140f, 47f }, { -0.0300f, 0.7960f, 0.0140f, 141f }, { 0.0530f, 0.7960f, 0.0140f, 235f } },
            new[,] { { 0.3520f, 0.7925f, 0.0110f, 0f }, { 0.3780f, 0.7925f, 0.0190f, 150f } },
            new[,] { { 0.2398f, 0.8055f, -0.0773f, 17f }, { 0.2209f, 0.8055f, -0.0587f, 77f }, { 0.1958f, 0.8055f, -0.0674f, 137f }, { 0.1893f, 0.8055f, -0.0932f, 197f }, { 0.2095f, 0.8055f, -0.1104f, 256f }, { 0.2351f, 0.8055f, -0.1031f, 316f } }
        };

        public static readonly string[] Names = { "một cây con dâu tây", "một củ khoai giống", "một cành lý chua đen", "một nhúm hạt đậu Hà Lan" };
        private static readonly string[] How = { "Nhấn E để trồng cây con xuống hốc.", "Nhấn E để đặt củ xuống hốc.", "Nhấn E để cắm cành xuống đất.", "Nhấn E để rải hạt xuống rãnh." };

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

        private Transform[][] stock;
        private int crop = -1, slot = -1, place = -1; // đang nhìn vào cây giống nào trên bàn, hoặc chỗ trồng nào
        private bool putBack;
        private string note;

        private StoryState State { get { return game.story.State; } }
        private int Held { get { return HomeRules.IsSeed(State.held) ? State.held - HomeRules.Items * 2 - 1 : -1; } }

        private static int Model(int crop, int slot) { return crop == 0 ? slot : crop < 3 ? 7 + crop : 13; }

        private void Awake() { WalkMap.TableStands = true; }
        private void OnDestroy() { WalkMap.TableStands = false; }

        public void Restore()
        {
            if (game.garden == null || game.garden.Sim == null || game.home == null || game.home.seeds == null) return;
            if (stock == null)
            {
                stock = new Transform[Places.Length][];
                for (int c = 0; c < stock.Length; c++)
                {
                    stock[c] = new Transform[GardenSim.Places[c]];
                    for (int k = 0; k < stock[c].Length; k++)
                    {
                        stock[c][k] = game.home.seeds[Model(c, k)].Place(transform, "Giong_" + c + "_" + (k + 1), true);
                        stock[c][k].SetPositionAndRotation(PlaceOf(c, k), TurnOf(c, k));
                    }
                }
            }
            for (int c = 0; c < stock.Length; c++)
                for (int k = 0; k < stock[c].Length; k++) stock[c][k].gameObject.SetActive(true);
            Match();
        }

        private static Vector3 PlaceOf(int c, int k) { return new Vector3(X + Places[c][k, 0], Y + Places[c][k, 1], Z + Places[c][k, 2]); }
        private static Quaternion TurnOf(int c, int k) { return Quaternion.Euler(0f, Places[c][k, 3], 0f); }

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

        /// <summary>Tìm xem người chơi đang nhìn vào cây giống nào, hoặc hốc nào. Gọi mỗi khung hình.</summary>
        public bool Look(Transform eye)
        {
            crop = slot = place = -1;
            putBack = false;
            note = null;
            if (stock == null || game.player.IsSeated) return false;
            if (game.hands != null && game.hands.IsPlanting) return true;
            Match();
            bool found = LookAtTable(eye) || LookAtBed(eye);
            if (found) game.player.ClaimE();
            return found;
        }

        private bool LookAtTable(Transform eye)
        {
            Vector3 e = eye.position;
            if (e.z > -7.7f || Mathf.Abs(e.x - X) > 1.7f || State.held > 0 && Held < 0) return false;
            float nearest = Held >= 0 ? 32f : 15f; // đặt lại thì chỉ cần nhìn về phía bàn
            for (int c = 0; c < stock.Length; c++)
                for (int k = 0; k < stock[c].Length; k++)
                {
                    if (stock[c][k].gameObject.activeSelf == Held >= 0 || Held >= 0 && Held != c) continue;
                    Vector3 to = PlaceOf(c, k) + Vector3.up * Grips[c].high - e;
                    float angle = Vector3.Angle(eye.forward, to);
                    to.y = 0f;
                    if (angle >= nearest || to.magnitude > 1.35f) continue;
                    nearest = angle;
                    crop = c;
                    slot = k;
                }
            putBack = Held >= 0 && slot >= 0;
            return slot >= 0;
        }

        private bool LookAtBed(Transform eye)
        {
            if (Held < 0) return false;
            int facing = game.garden.Facing(game.player);
            if (facing < 0) return false;
            GardenSim sim = game.garden.Sim;
            string mine = GardenView.Name(Held).ToLower();
            if (facing != Held) { note = "Nửa luống này dành cho " + GardenView.Name(facing).ToLower() + "."; return true; }
            if (sim.IsDead(Held)) return false; // phải nhổ cây khô trước
            if (sim.Free(Held) == 0) { note = "Chỗ trồng " + mine + " đã kín."; return true; }
            if (sim.State.growth[Held] > Late) { note = "Cây ở đây đã lớn, trồng xen lúc này sẽ bị che hết nắng."; return true; }
            Vector3 look = eye.position + eye.forward * Mathf.Clamp((eye.position.y - 0.25f) / Mathf.Max(0.12f, -eye.forward.y), 0f, 3f);
            float nearest = float.MaxValue;
            for (int k = 0; k < GardenSim.Places[Held]; k++)
            {
                if (sim.Plant(Held, k) >= 0f) continue;
                Vector3 at = GardenSoil.Spot(Held, k), from = game.player.BaseEye - at, to = look - at;
                from.y = to.y = 0f;
                if (Nearest(Held, at) > Across || to.magnitude >= nearest) continue;
                nearest = to.magnitude;
                place = k;
            }
            if (place < 0) note = "Hốc trống ở mép bên kia, đi vòng sang đó mới với tới.";
            else crop = Held;
            return true;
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

        public string Hint()
        {
            if (stock == null || game.player.IsSeated || game.hands != null && game.hands.IsPlanting) return null;
            if (note != null) return note;
            if (crop < 0 || game.can != null && game.can.NeedsHand && Held < 0) return null;
            if (place >= 0) return How[crop];
            return putBack ? "Nhấn E để đặt lại lên bàn." : "Nhấn E để lấy " + Names[crop] + ".";
        }

        /// <summary>Phím E.</summary>
        /// <returns>false nếu không phải chuyện của bàn hay luống.</returns>
        public bool Use()
        {
            if (stock == null || crop < 0 && note == null) return false;
            if (crop < 0 || game.hands == null) return true;
            if (game.can != null && game.can.NeedsHand) { game.Say("Tay đang xách bình tưới."); return true; }
            if (place >= 0) Plant(crop, place);
            else if (putBack) PutBack(crop, slot);
            else if (!game.home.HandFull()) Take(crop, slot);
            return true;
        }

        private void Take(int c, int k)
        {
            game.hands.FetchSeed(PlaceOf(c, k), TurnOf(c, k), Grips[c], delegate
            {
                stock[c][k].gameObject.SetActive(false);
                State.held = HomeRules.Items * 2 + 1 + c;
                State.seedling = c == 0 ? k : 0;
                game.home.PeasLeft = 4;
                game.home.ShowHeld();
            }, game.home.TooFar);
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
                seconds = stick ? 2.4f : 4.2f, curl = 0.50f, at = path,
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
                seconds = 2.3f, curl = grip.curl,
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
                seconds = 4.6f, curl = 0.50f, at = back,
                during = delegate(Vector3 tip, float dt) { if (tip.y < game.garden.SoilHeight(c, k, tip) + 0.020f) game.garden.Push(c, k, tip, dt); },
                done = delegate { Done(c, k); }
            };
            game.hands.LaySeed(at[0] + Vector3.up * SowHigh, Quaternion.identity, grip, spot, null, game.home.TooFar, undone, sow, cover);
        }
    }
}
