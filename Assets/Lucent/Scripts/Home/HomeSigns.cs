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

        private Transform[] onStool, inHand, onLedge;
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
            if (Input.GetKeyDown(KeyCode.E) && !game.player.IsSeated && !game.player.IsNearPlant && !AtBarrel) Use(eye);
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

        /// <summary>Đưa món đồ theo mắt. Hands gọi lại sau khi camera đã đứng yên chỗ.</summary>
        public void FollowEye(Transform eye)
        {
            Transform hand = inHand[0].parent;
            hand.position = eye.TransformPoint(HandPlace);
            hand.rotation = eye.rotation * Quaternion.Euler(-38f, 24f, 6f);
        }

        private void FollowHand(Transform eye, bool hide)
        {
            Transform hand = inHand[0].parent;
            FollowEye(eye);
            bool show = !hide && !game.player.IsSeated;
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

        private void Use(Transform eye)
        {
            if (HomeRules.IsGift(State.held) && NearLedge(eye)) { Change(delegate { HomeRules.PutOnLedge(State); }); return; }
            if (NearStool(eye) && State.hasNotebook)
            {
                if (State.held == 0 && State.onStool > 0)
                    Change(delegate { State.held = State.onStool; State.onStool = 0; State.stoolDue = false; });
                else if (State.held > 0 && State.onStool == 0 && !HomeRules.IsGift(State.held))
                    Change(delegate { State.onStool = State.held; State.held = 0; });
                return;
            }
            // Đang cầm thứ được trả lại thì phải bày nó lên đã, để không lỡ tay làm mất.
            if (target > 0 && !HomeRules.IsGift(State.held)) Change(delegate { State.held = target; });
        }

        private int FindTarget(Transform eye)
        {
            if (game.player.IsSeated || game.player.IsNearPlant || !State.gateOpen || !State.hasNotebook) return Point(0);
            Vector3 e = eye.position;
            bool lookingDown = eye.forward.y < -0.55f;
            int found = 0;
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
                    if (lookingDown && best > 13f) { best = 13f; found = item; }
                    continue;
                }
                float angle = Vector3.Angle(eye.forward, spot.position - e);
                if (angle < best) { best = angle; found = item; }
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
            if (State.held == 0 && target > 0 && pointed > 0.35f) return "Nhấn E để nhặt " + Names[target - 1] + ".";
            return null;
        }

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
