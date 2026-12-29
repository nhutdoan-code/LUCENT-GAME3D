using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Những chuyện lạ ở nhà: chiếc ghế đổi đồ, dấu chân mỗi đêm một gần, vườn đổi khác sau mỗi chuyến vào rừng.
    /// Mọi thứ chỉ đổi khi người chơi không nhìn thấy. Game cố ý không giải thích.
    /// </summary>
    public class HomeSigns : MonoBehaviour
    {
        private const float DeepInForest = 36f;
        private const float NightFrom = 0.80f;
        private const float ReachStool = 1.6f;
        private static readonly Vector3 StoolHome = new Vector3(0.75f, 0.515f, -9.0f);
        private static readonly Vector3 StoolAway = new Vector3(0.30f, 0f, 3.95f); // bên kia ụ hoa, đối diện chỗ ngồi
        // Món đồ được đưa sát mắt và thu nhỏ tương ứng: trông y như cũ mà không thò xuyên qua thân cây hay vách nhà.
        public const float HandScale = 0.4f;
        private static readonly Vector3 HandPlace = new Vector3(0.17f, -0.15f, 0.42f) * HandScale;

        // Cùng thứ tự với things: lấy ở cây nào, gọi là gì.
        private static readonly NotebookPage[] Sources =
        {
            NotebookPage.Clover, NotebookPage.Bilberry, NotebookPage.Spruce, NotebookPage.Pine,
            NotebookPage.Fern, NotebookPage.Birch, NotebookPage.ForgetMeNot
        };
        private const int Pebble = 8;
        private static readonly string[] Names =
        {
            "một chiếc cỏ ba lá", "một nhành việt quất", "một quả vân sam", "một quả thông",
            "một lá dương xỉ", "một chiếc lá bạch dương", "một nhành lưu ly", "một hòn sỏi"
        };

        [Header("Do menu Lucent > M5.7 gán")]
        public GameController game;
        public Transform stool;
        public GuestPart[] things;       // 8 món nhặt được, rồi 8 thứ được trả lại
        public GameObject[] tracks;      // theo HomeRules.LastApproach
        public GameObject ring;
        public Transform fernFlower;
        public Vector3 ledgeFrom, ledgeStep;

        // Các ngón khép lại chừng nào thì vừa ôm món đồ, đo trên từng model bằng build_hands.py.
        private static readonly float[] Curls = { 0.30f, 0.27f, 0.51f, 0.51f, 0.30f, 0.30f, 0.12f, 0.51f, 0.30f, 0.33f, 0.42f, 0.51f, 0.18f, 0.30f, 0.51f, 0.51f };
        private const int MostLaid = 6;

        private Transform[] onStool, inHand, onLedge;
        private Transform laidRoot;
        private int laidTarget = -1; // món dưới đất đang chỉ vào
        private float waited, lastTime, pointed, fernLooked, fernOpen;
        private bool deep;
        private int target;              // món đang chỉ vào, 0 là không có

        private StoryState State { get { return game.story.State; } }
        private bool StoolIsAway { get { return State.homeSign == (int)HomeSign.StoolMoved; } }

        private void Awake()
        {
            onStool = Spread(new GameObject("TrenGhe").transform);
            inHand = Spread(new GameObject("TrongTay").transform);
            onLedge = new Transform[HomeRules.Items];
            for (int i = 0; i < onLedge.Length; i++)
            {
                onLedge[i] = things[HomeRules.Items + i].Place(transform, "BauCuaSo_" + i, true);
                onLedge[i].position = ledgeFrom + ledgeStep * i;
                onLedge[i].gameObject.SetActive(false);
            }
            laidRoot = new GameObject("DatXuongDat").transform;
            laidRoot.SetParent(transform, false);
            inHand[0].parent.localScale = Vector3.one * HandScale;
            foreach (Transform t in inHand) t.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        private Transform[] Spread(Transform parent)
        {
            parent.SetParent(transform, false);
            Transform[] all = new Transform[things.Length];
            for (int i = 0; i < all.Length; i++)
            {
                all[i] = things[i].Place(parent, "Mon_" + (i + 1), true);
                all[i].gameObject.SetActive(false);
            }
            return all;
        }

        /// <summary>Vừa nạp game: thứ để lại trên ghế từ lần trước đã bị đổi.</summary>
        public void Restore()
        {
            HomeRules.Swap(State);
            if (State.answer != 0) HomeRules.Answer(State);
            lastTime = game.day.TimeOfDay;
            deep = false;
            pointed = fernLooked = fernOpen = 0f;
            Show();
        }

        public void OnReleased(int rooted) { HomeRules.Release(State, rooted, game.Plant.State.health); }

        private void Update()
        {
            if (game == null || game.Plant == null || game.story == null || game.guests == null) return;
            Transform eye = Camera.main.transform;
            float now = game.day.TimeOfDay;
            if (now < lastTime - 0.5f && State.onStool > 0 && !HomeRules.IsGift(State.onStool)) State.stoolDue = true;
            lastTime = now;

            bool covered = game.story.notebook.IsOpen; // sổ che kín màn hình thì cũng là không nhìn thấy
            if (State.stoolDue && (covered || Unseen(eye, stool.position, 15f, 80f))) Change(delegate { HomeRules.Swap(State); });
            bool due = State.answer != 0 && now > NightFrom;
            // Người chơi cứ ngồi nhìn về phía đó mãi thì dễ dãi dần: chỉ cần không nhìn thẳng vào.
            waited = due ? waited + Mathf.Min(Time.unscaledDeltaTime, 0.05f) : 0f;
            bool hidden = State.approach >= HomeRules.LastApproach
                ? eye.position.z > 28f // lần này cả khu vườn đổi khác, phải đợi người chơi vào rừng
                : Unseen(eye, NextTrackPlace(), 18f, Mathf.Lerp(80f, 26f, waited / 40f));
            if (due && (covered || hidden)) Change(delegate { HomeRules.Answer(State); });

            // Mỗi chuyến vào sâu trong rừng, ở nhà có một thứ đổi khác.
            if (!deep && eye.position.z > DeepInForest)
            {
                deep = true;
                if (State.sproutSeen) Change(delegate { HomeRules.NextSign(State); });
            }
            if (deep && eye.position.z < 12f) deep = false;

            UpdateLamp(eye.position);
            UpdateFern(eye);
            bool busy = game.story.notebook.IsOpen;
            FollowHand(eye, busy);
            if (busy) { target = 0; return; }
            target = FindTarget(eye);
            if (Input.GetKeyDown(KeyCode.G)) PutDown(eye);
            if (Input.GetKeyDown(KeyCode.E) && !HandBusy && !game.player.IsSeated && (!game.player.IsNearPlant || laidTarget >= 0) && !AtBarrel) Use(eye);
            TellOnce(eye);
        }

        private bool AtBarrel { get { return game.can != null && game.can.IsAtWater; } } // phím E lúc này là để múc nước

        private delegate void Step();

        private void Change(Step step)
        {
            step();
            Show();
            game.SaveNow();
        }

        private static bool Unseen(Transform eye, Vector3 at, float far, float angle)
        {
            Vector3 to = at - eye.position;
            return to.magnitude > far || Vector3.Angle(eye.forward, to) > angle;
        }

        private Vector3 NextTrackPlace()
        {
            int next = Mathf.Min(State.approach, tracks.Length - 1);
            return new Vector3(-2f, 0f, 8f - 4f * next);
        }

        private void Show()
        {
            for (int i = 0; i < things.Length; i++)
            {
                onStool[i].gameObject.SetActive(State.onStool == i + 1);
                inHand[i].gameObject.SetActive(State.held == i + 1);
            }
            for (int i = 0; i < onLedge.Length; i++) onLedge[i].gameObject.SetActive((State.ledge & (1 << i)) != 0);
            for (int i = 0; i < tracks.Length; i++) tracks[i].SetActive(State.approach > i);
            ring.SetActive(State.ring);

            Vector3 place = StoolIsAway ? StoolAway : StoolHome;
            stool.position = place;
            stool.rotation = Quaternion.Euler(0f, StoolIsAway ? 184f : 6f, 0f);
            game.player.Map.MoveStool(place.x, place.z);
            onStool[0].parent.position = place + Vector3.up * 0.418f;
            onStool[0].parent.rotation = stool.rotation;
            ShowLaid();
            game.meadow.LeanToForest(State.homeSign == (int)HomeSign.FlowersLean);
        }

        // Từ xa thấy trong nhà sáng đèn giữa ban ngày. Tới gần hiên thì đèn tắt.
        private void UpdateLamp(Vector3 eye)
        {
            bool on = State.homeSign == (int)HomeSign.LampOn;
            if (on && eye.z < -3.5f && !game.day.IsNight)
            {
                State.homeSign = 0;
                on = false;
                game.SaveNow();
            }
            game.day.LampLeftOn = on;
        }

        // Bông hoa dương xỉ: chỉ có ban đêm. Nhìn thấy rồi thì nó khép lại và không còn nữa.
        private void UpdateFern(Transform eye)
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            bool night = game.day.IsNight && game.day.TimeOfDay > 0.76f && game.day.TimeOfDay < 0.97f;
            bool blooming = State.fernNight && night && fernLooked < 5f;
            fernOpen = Mathf.MoveTowards(fernOpen, blooming ? 1f : 0f, dt * (blooming ? 0.5f : 0.16f));
            fernFlower.gameObject.SetActive(fernOpen > 0.01f);
            fernFlower.localScale = new Vector3(Mathf.SmoothStep(0.15f, 1f, fernOpen), Mathf.SmoothStep(0.6f, 1f, fernOpen), Mathf.SmoothStep(0.15f, 1f, fernOpen));
            Vector3 to = fernFlower.position - eye.position;
            if (blooming && fernOpen > 0.9f && to.magnitude < 3.2f && Vector3.Angle(eye.forward, to) < 16f) fernLooked += dt;
            if (fernLooked < 5f || fernOpen > 0.01f) return;
            fernLooked = 0f;
            State.fernNight = false;
            game.SaveNow();
        }

        /// <summary>Món đồ đang hiện trong tay, null nếu tay không.</summary>
        public Transform HeldItem
        {
            get { return State.held > 0 && inHand[0].parent.gameObject.activeSelf ? inHand[0].parent : null; }
        }

        /// <summary>Các ngón tay khép lại chừng nào thì vừa ôm món đang cầm.</summary>
        public float Curl { get { return State.held > 0 ? Curls[Mathf.Min(State.held, Curls.Length) - 1] : 0.25f; } }

        // Món đồ cao bao nhiêu mét, đo trên mesh keep_*: lòng bàn tay phải ở trên đỉnh nó.
        private static readonly float[] Talls = { 0.008f, 0.021f, 0.032f, 0.044f, 0.030f, 0.004f, 0.016f, 0.026f, 0.008f, 0.018f, 0.018f, 0.072f, 0.014f, 0.004f, 0.026f, 0.056f };

        private static float Tall(int thing) { return thing > 0 ? Talls[Mathf.Min(thing, Talls.Length) - 1] : 0.03f; }

        /// <summary>Hands đặt món đồ vào đúng lòng bàn tay.</summary>
        public void PlaceHeld(Vector3 at, Quaternion turn, float size)
        {
            Transform hand = inHand[0].parent;
            hand.SetPositionAndRotation(at, turn);
            hand.localScale = Vector3.one * size;
        }

        // Dùng khi scene chưa có đôi tay.
        private void FollowEye(Transform eye)
        {
            Transform hand = inHand[0].parent;
            hand.position = eye.TransformPoint(HandPlace);
            hand.rotation = eye.rotation * Quaternion.Euler(-38f, 24f, 6f);
        }

        private void FollowHand(Transform eye, bool hide)
        {
            Transform hand = inHand[0].parent;
            if (game.hands == null) FollowEye(eye);
            // Đang cầm bình hay chạm cầu hạt thì món đồ nằm trong túi áo.
            bool busy = game.can != null && game.can.NeedsHand || game.hands != null && game.hands.IsTouching;
            bool show = !hide && !busy && (!game.player.IsSeated || game.hands != null && game.hands.IsLaying);
            if (hand.gameObject.activeSelf != show) hand.gameObject.SetActive(show);
        }

        // ---------------------------------------------------------------- Nhặt, đặt, cầm lên
        private bool NearStool(Transform eye)
        {
            Vector3 to = onStool[0].parent.position - eye.position;
            float angle = Vector3.Angle(eye.forward, to);
            to.y = 0f;
            return !game.player.IsSeated && !game.player.IsNearPlant && to.magnitude < ReachStool && angle < 34f;
        }

        private bool NearLedge(Transform eye)
        {
            Vector3 to = ledgeFrom + ledgeStep * 3.5f - eye.position;
            return !game.player.IsSeated && eye.position.z < -7.7f && Mathf.Abs(to.x) < 1.5f && Vector3.Angle(eye.forward, to) < 48f;
        }

        private bool HandBusy { get { return game.hands != null && game.hands.IsLaying || game.can != null && game.can.IsBusy; } }

        // Có đôi tay thì tay đưa món đồ tới nơi rồi mọi thứ mới đổi. Đang bận xách bình thì đổi luôn.
        private void Lay(Vector3 at, Quaternion turn, Step step)
        {
            if (game.hands == null || HeldItem == null) Change(step);
            else game.hands.Lay(at, turn, Tall(State.held), delegate { Change(step); }, TooFar);
        }

        private void Fetch(Vector3 at, Quaternion turn, int thing, Step step)
        {
            if (game.hands == null) Change(step);
            else game.hands.Fetch(at, turn, Tall(thing), delegate { Change(step); }, TooFar);
        }

        private void TooFar() { game.Say("Chỗ này không với tới. Thử đứng gần hơn một chút."); }

        // Tay bận thì không nhặt được gì thêm.
        private bool HandFull()
        {
            if (game.can != null && game.can.NeedsHand) { game.Say("Tay đang xách bình tưới."); return true; }
            if (State.held > 0) { game.Say("Tay đang cầm " + NameOf(State.held) + ". Nhấn G để đặt xuống trước."); return true; }
            return false;
        }

        // Hái ở cây hoặc nhặt dưới đất: tay phải với tới nơi rồi món đồ mới nằm trong tay.
        private void Gather(Transform eye, int item)
        {
            Vector3 ground;
            bool near = FindGround(eye, out ground);
            Quaternion turn = Quaternion.Euler(0f, eye.eulerAngles.y + 40f, 0f);
            Step take = delegate { State.held = item; };
            if (targetOnGround) { if (near) Fetch(ground, turn, item, take); else TooFar(); return; }
            if (game.hands == null) { Change(take); return; }
            // Cây mọc ở chỗ không bước vào được thì nhặt ngay dưới chân mình.
            game.hands.Fetch(targetAt, turn, Tall(item), delegate { Change(take); }, delegate { if (near) Fetch(ground, turn, item, take); else TooFar(); });
        }

        /// <summary>Phím G: đặt món đang cầm xuống đất. Nó nằm lại đó tới khi được nhặt lên.</summary>
        private void PutDown(Transform eye)
        {
            if (State.held == 0 || game.player.IsSeated || HandBusy) return;
            Vector3 at;
            if (!FindGround(eye, out at)) { game.Say("Chỗ này không đặt đồ xuống được. Thử bước sang bên một chút."); return; }
            float yaw = Mathf.Repeat(eye.eulerAngles.y + 40f, 360f);
            Lay(at + Vector3.up * 0.004f, Quaternion.Euler(0f, yaw, 0f), delegate
            {
                if (State.held == 0) return;
                State.laid.Add(new LaidThing { thing = State.held, x = at.x, z = at.z, yaw = yaw });
                State.held = 0;
                // Để nhiều quá thì món nhặt được cũ nhất lẫn vào cỏ; thứ được rừng trả lại thì không bao giờ mất.
                int old = State.laid.Count > MostLaid ? State.laid.FindIndex(delegate(LaidThing t) { return !HomeRules.IsGift(t.thing); }) : -1;
                if (old >= 0) State.laid.RemoveAt(old);
            });
        }

        private bool FindGround(Transform eye, out Vector3 at)
        {
            Vector3 e = game.player.BaseEye;
            float here = WalkMap.HeightAt(e.x, e.z), yaw = eye.eulerAngles.y;
            foreach (float far in new[] { 0.52f, 0.40f })
                foreach (float side in new[] { 12f, -15f, 45f, -45f, 80f, -80f })
                {
                    Vector3 p = e + Quaternion.Euler(0f, yaw + side, 0f) * Vector3.forward * far;
                    p.y = WalkMap.HeightAt(p.x, p.z);
                    bool wet = WalkMap.BrookFlows && Brook.Covers(p.x, p.z, 0.05f) || Creek.StreamDistance(p.x, p.z) < Creek.HalfWidth(p.z) + 0.1f && p.z > 30f;
                    if (wet || Mathf.Abs(p.y - here) > 0.12f || !game.player.Map.CanStand(p.x, p.z)) continue;
                    if (State.laid.Exists(delegate(LaidThing t) { return (t.x - p.x) * (t.x - p.x) + (t.z - p.z) * (t.z - p.z) < 0.16f * 0.16f; })) continue;
                    at = p;
                    return true;
                }
            at = Vector3.zero;
            return false;
        }

        private static Vector3 LaidPlace(LaidThing t) { return new Vector3(t.x, WalkMap.HeightAt(t.x, t.z), t.z); }

        private void ShowLaid()
        {
            for (int i = laidRoot.childCount - 1; i >= 0; i--) Destroy(laidRoot.GetChild(i).gameObject);
            for (int i = 0; i < State.laid.Count; i++)
            {
                LaidThing t = State.laid[i];
                GardenBeds.PushOut(ref t.x, ref t.z, 0.15f); // đồ đặt từ trước khi có luống trồng
                if (OfferingStone.Covers(t.x, t.z, 0.10f)) t.x = OfferingStone.X - 0.95f; // từ trước khi có tảng đá: dời ra mép lối đi
                State.laid[i] = t;
                Transform shown = things[t.thing - 1].Place(laidRoot, "DatXuong_" + i, true);
                shown.SetPositionAndRotation(LaidPlace(t) + Vector3.up * 0.004f, Quaternion.Euler(0f, t.yaw, 0f));
            }
        }

        private void Use(Transform eye)
        {
            if (HomeRules.IsGift(State.held) && NearLedge(eye) && !(game.can != null && game.can.NeedsHand))
            {
                Transform spot = onLedge[HomeRules.IndexOf(State.held)];
                Lay(spot.position, spot.rotation, delegate { HomeRules.PutOnLedge(State); });
                return;
            }
            if (NearStool(eye) && State.hasNotebook)
            {
                Transform top = onStool[0].parent;
                if (game.can != null && game.can.NeedsHand && (State.held > 0 || State.onStool > 0)) { game.Say("Tay đang xách bình tưới."); return; }
                if (State.held == 0 && State.onStool > 0)
                    Fetch(top.position, top.rotation, State.onStool, delegate { State.held = State.onStool; State.onStool = 0; State.stoolDue = false; });
                else if (State.held > 0 && State.onStool == 0 && !HomeRules.IsGift(State.held))
                    Lay(top.position, top.rotation, delegate { State.onStool = State.held; State.held = 0; });
                return;
            }
            if (laidTarget >= 0)
            {
                if (HandFull()) return;
                LaidThing t = State.laid[laidTarget];
                Fetch(LaidPlace(t) + Vector3.up * 0.004f, Quaternion.Euler(0f, t.yaw, 0f), t.thing, delegate { if (State.laid.Remove(t)) State.held = t.thing; });
                return;
            }
            // Đang cầm thứ được trả lại thì phải bày nó lên đã, để không lỡ tay làm mất.
            if (target > 0 && !HomeRules.IsGift(State.held) && !HandFull()) Gather(eye, target);
        }

        private int FindTarget(Transform eye)
        {
            Vector3 e = eye.position;
            laidTarget = -1;
            float nearest = 16f;
            for (int i = 0; i < State.laid.Count && !game.player.IsSeated; i++)
            {
                Vector3 to = LaidPlace(State.laid[i]) - e;
                float angle = Vector3.Angle(eye.forward, to);
                to.y = 0f;
                if (to.magnitude > 1.5f || angle > nearest) continue;
                nearest = angle;
                laidTarget = i;
            }
            if (laidTarget >= 0) { game.player.ClaimE(); return Point(0); }
            if (game.player.IsSeated || game.player.IsNearPlant || !State.gateOpen || !State.hasNotebook) return Point(0);
            bool lookingDown = eye.forward.y < -0.55f;
            int found = 0;
            targetOnGround = true;
            float best = 14f;
            foreach (ChapterOne.SpeciesSpot spot in game.story.Places)
            {
                if (!State.HasPage(spot.page)) continue;
                float dx = spot.position.x - e.x, dz = spot.position.z - e.z, d = dx * dx + dz * dz;
                bool tree = spot.radius > 3f;
                if (d > (tree ? 2.6f * 2.6f : 1.5f * 1.5f)) continue;
                int item = System.Array.IndexOf(Sources, spot.page) + 1;
                if (item == 0) continue;
                if (tree)
                {
                    // Quả và lá của cây lớn thì nhặt dưới gốc.
                    if (lookingDown && best > 13f) { best = 13f; found = item; targetOnGround = true; }
                    continue;
                }
                float angle = Vector3.Angle(eye.forward, spot.position - e);
                if (angle < best) { best = angle; found = item; targetOnGround = false; targetAt = spot.position + Vector3.up * 0.05f; }
            }
            if (found == 0 && lookingDown && State.tracksSeen && Creek.StreamDistance(e.x, e.z) < Creek.HalfWidth(e.z) + 1.4f) found = Pebble;
            return Point(found);
        }

        private int Point(int item)
        {
            pointed = item > 0 && item == lastPointed ? pointed + Time.unscaledDeltaTime : 0f;
            lastPointed = item;
            return item;
        }

        private int lastPointed;
        private Vector3 targetAt; // chỗ cây đang nhìn
        private bool targetOnGround; // không có cây thấp để hái thì nhặt dưới đất trước mặt

        /// <summary>Lời nhắc phím, null nếu không có gì.</summary>
        public string Hint()
        {
            if (State == null || game.player.IsSeated || AtBarrel) return null;
            Transform eye = Camera.main.transform;
            if (HomeRules.IsGift(State.held) && NearLedge(eye)) return "Nhấn E để đặt lên bậu cửa sổ.";
            if (State.hasNotebook && NearStool(eye))
            {
                if (State.held == 0 && State.onStool > 0) return "Nhấn E để cầm lên.";
                if (State.held > 0 && State.onStool == 0 && !HomeRules.IsGift(State.held)) return "Nhấn E để đặt lên ghế.";
            }
            if (laidTarget >= 0 && laidTarget < State.laid.Count && State.held == 0) return "Nhấn E để nhặt lại " + NameOf(State.laid[laidTarget].thing) + ".";
            if (State.held == 0 && target > 0 && pointed > 0.35f) return "Nhấn E để nhặt " + Names[target - 1] + ".";
            return null;
        }

        private static string NameOf(int thing) { return HomeRules.IsGift(thing) ? "thứ rừng trả lại" : Names[thing - 1]; }

        /// <summary>Đang cầm gì đó và có thể đặt xuống, để bảng thông tin nhắc phím G.</summary>
        public bool CanPutDown { get { return game.story != null && State.held > 0 && !game.player.IsSeated; } }

        private void TellOnce(Transform eye)
        {
            if (game.story.IsBusy) return;
            if (!State.toldGift && HomeRules.IsGift(State.onStool) && NearStool(eye))
            {
                State.toldGift = true;
                game.story.Tell("Thứ trên ghế không còn là thứ bạn đã để lại.");
                return;
            }
            if (State.toldTracks || State.approach == 0 || game.player.IsSeated) return;
            Vector3 e = eye.position;
            if (e.z > 11f || e.z < 5f || Mathf.Abs(e.x + 2f) > 2.2f || eye.forward.y > -0.3f) return;
            State.toldTracks = true;
            game.story.Tell("Trên lối vào có dấu hai móng, đi từ phía cổng vào. Hôm qua chưa có.");
        }
    }
}
