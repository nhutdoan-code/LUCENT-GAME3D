using System;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Đôi tay của người chơi. Chỉ hiện khi đang làm việc: xách, tưới, múc nước, cầm món đồ, đặt đồ xuống, chạm vào cầu hạt.
    /// Tư thế do ArmSolver tính theo xương và biên độ khớp thật. Thêm việc mới sau này: cho biết điểm và trục bàn tay phải giữ.
    /// Mọi phép tính làm cho tay trái trong khung thân người, tay phải là ảnh gương của khung đó.
    /// </summary>
    [DefaultExecutionOrder(200)] // sau khi camera, bình tưới và món đồ đã đứng yên chỗ
    public class Hands : MonoBehaviour
    {
        // Số đo in ra từ build_hands.py: gốc ở cổ tay, z dọc ngón, y phía mu, x phía ngón cái.
        private static readonly Vector3 BarAt = new Vector3(0f, -0.0248f, 0.0942f);
        private static readonly Vector3 BarWay = new Vector3(0.9806f, 0f, 0.1961f);
        private static readonly Vector3 PalmRest = new Vector3(0f, -0.0312f, 0.0770f);
        private static readonly Vector3 TouchTip = new Vector3(0.0296f, -0.0474f, 0.1472f);
        // Áo dựng trên thân người đứng dang tay nhẹ: hướng cánh tay và hướng bắp tay lúc đó.
        private static readonly Vector3 BindFore = new Vector3(-0.0510f, 0.2442f, 0.9684f); // cẳng tay của lưới bàn tay lúc chưa gập
        private static readonly Vector3 BindUpper = new Vector3(-0.6380f, -0.7700f, -0.0062f);
        private static readonly Vector3 BindFront = new Vector3(-0.1186f, 0.0903f, 0.9888f);

        private const float ReachSeconds = 0.50f, CloseSeconds = 0.20f, CarryItemSeconds = 1.15f;
        private const float Comfort = 0.485f; // vai tới cổ tay khi khuỷu gập chừng 65 độ: tầm với thoải mái

        private static readonly int CloseId = Shader.PropertyToID("_Close");
        private static readonly int ForceId = Shader.PropertyToID("_Force");
        private static readonly int HasRodId = Shader.PropertyToID("_HasRod");
        private static readonly int[] RodIds = Rods();

        private static int[] Rods()
        {
            int[] ids = new int[32];
            for (int i = 0; i < ids.Length; i++) ids[i] = Shader.PropertyToID("_Rod" + i);
            return ids;
        }
        private static readonly int TurnId = Shader.PropertyToID("_WristTurn");
        private static readonly int JointId = Shader.PropertyToID("_Joint");
        private static readonly int ShoulderId = Shader.PropertyToID("_Shoulder");
        private static readonly int UpperId = Shader.PropertyToID("_Upper");
        private static readonly int ChestId = Shader.PropertyToID("_Chest");

        /// <summary>Một bên tay: bàn tay có thể nắm lại, bàn tay chạm, và ống tay áo, cùng nằm trong một khung.</summary>
        [Serializable]
        public class Arm
        {
            public Transform rig, hand, touch, sleeve;
            [NonSerialized] public bool right;
            [NonSerialized] public float pronated;
            [NonSerialized] public float near, close, swivel, squeeze, pull, give, force, tuck;
            [NonSerialized] public Quaternion turn = Quaternion.identity; // hướng bàn tay tại chỗ làm việc
            [NonSerialized] public Quaternion aim = Quaternion.identity; // dáng đang nhắm tới; tay chuyển êm về đó
            [NonSerialized] public float aimSwivel;
            [NonSerialized] public bool fresh = true;
            [NonSerialized] public int again;
            [NonSerialized] public ArmSolver.Hold hold;
            [NonSerialized] public ArmPose pose;
            [NonSerialized] public Material skin, still, wool;

            public void Prepare(bool isRight)
            {
                right = isRight;
                skin = hand.GetComponent<MeshRenderer>().material;
                still = touch.GetComponent<MeshRenderer>().material;
                wool = sleeve.GetComponent<MeshRenderer>().material;
                // Shader tự uốn ống tay theo cánh tay, nên báo khung rộng để không bị bỏ vẽ.
                sleeve.GetComponent<MeshFilter>().mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 4f);
                Hide();
            }

            public void Hide()
            {
                near = close = force = 0f;
                fresh = true;
                Show(false, false);
            }

            public void Show(bool on, bool touching)
            {
                Set(hand, on && !touching);
                Set(touch, on && touching);
                Set(sleeve, on);
            }

            private static void Set(Transform t, bool on) { if (t.gameObject.activeSelf != on) t.gameObject.SetActive(on); }
        }

        private enum Job { None, Can, Basket, Touch, Item, Away } // Away: tay không, đang rút về

        [Header("Do menu Lucent > M5.10 gán")]
        public GameController game;
        public Arm left, right;

        private Job job;
        private float bodyYaw, stoop;
        private Vector3 touchAt;
        private float touchTime = -1f;
        private Action then;

        // Đặt món đồ xuống hoặc nhặt lên: 0 là trên tay, 1 là ở chỗ đặt.
        private Vector3 layAt;
        private Quaternion layTurn = Quaternion.identity;
        private const float FingerDrop = 0.043f; // lòng bàn tay úp cách mặt đất chừng này thì đầu ngón vừa chạm đất
        private float layHigh = FingerDrop;
        private float lay;
        // Nhón bằng đầu ngón: dùng khi món đồ nằm trong hõm đá, cả bàn tay không lọt vào được.
        private bool pinching;
        private float pinchCurl, tuckIn; // tuckIn: món tròn to thì lăn sát các ngón khi chuyền từ đầu ngón vào lòng bàn tay
        // Hướng các đầu ngón chỉ tới. Mở rộng ngón thì nghiêng bàn tay về phía ngón cái, để ngón cái và ngón trỏ cùng chạm một lúc.
        private Vector3 PinchAxis { get { return Vector3.Lerp(new Vector3(0.50f, -0.72f, 0.48f), new Vector3(0.05f, -0.70f, 0.71f), (pinchCurl - 0.22f) / 0.45f).normalized; } }
        // Điểm giữa đầu ngón cái và đầu ngón trỏ khi các ngón khép chừng c, đo trên lưới bàn tay.
        private static Vector3 PinchPoint(float c) { return new Vector3(0.0458f - 0.038f * c, -0.0405f - 0.0235f * c, 0.1405f - 0.047f * c); }

        private int laying; // 1 đang đặt xuống, -1 đang đưa lên, 2 đang với tới để nhặt; cây giống: 3 làm tiếp bằng đầu ngón, 4 hạ thẳng xuống hốc, 5 nhấc thẳng lên

        /// <summary>Cách cầm một cây giống: các ngón giữ ở độ cao nào, nhấc hay hạ thẳng đứng bao nhiêu, ngón khép chừng nào.</summary>
        public class SeedGrip
        {
            public float high, dip, curl;
            public bool across; // cành dài thì nằm vắt ngang lòng bàn tay
        }

        /// <summary>Việc làm tiếp bằng đầu ngón ngay sau khi hạ tay: rải hạt, vun đất.</summary>
        public class Trail
        {
            public float seconds, curl;
            public Func<float, Vector3> at;           // các đầu ngón ở đâu, theo phần thời gian đã qua
            public Action<Vector3, float> during;     // các đầu ngón đang thật sự ở đâu, và thời gian của khung hình
            public Func<bool> enough;                 // null là hết giờ thì xong
            public Action done;
        }

        private SeedGrip seed;                        // null là món đồ thường
        private readonly System.Collections.Generic.List<Trail> trails = new System.Collections.Generic.List<Trail>();
        private Vector3 standAt;                      // chỗ người đứng gần lại, khi tay còn đi dọc rãnh
        private bool coming;
        private bool standThere;                      // phải đứng đúng chỗ đó, không chỉ gần đó
        private float down, trailTime, lift, fromCurl;
        private Action given;                         // bỏ dở giữa chừng
        private const float LiftSeconds = 0.30f;

        private const float TouchReach = 0.55f, TouchHold = 0.35f;

        public bool IsTouching { get { return touchTime >= 0f; } }

        /// <summary>Đang cúi đặt đồ hoặc nhặt đồ.</summary>
        public bool IsLaying { get { return laying > 0; } }

        /// <summary>Đang trồng hoặc lấy cây giống: chưa làm việc khác được.</summary>
        public bool IsPlanting { get { return laying > 0 && seed != null; } }

        /// <summary>Tay không đang đưa món gì lên hay xuống.</summary>
        public bool IsStill { get { return laying == 0; } }

        /// <summary>Tay đã nắm chặt quai rổ.</summary>
        public bool HasBasket { get { return job == Job.Basket && right.close >= 1f && right.force > 0.4f; } }

        private void Awake()
        {
            left.Prepare(false);
            right.Prepare(true);
        }

        private void OnDestroy()
        {
            foreach (Arm arm in new[] { left, right })
            {
                if (arm.skin != null) Destroy(arm.skin);
                if (arm.still != null) Destroy(arm.still);
                if (arm.wool != null) Destroy(arm.wool);
            }
        }

        /// <summary>Vừa nạp game hoặc chơi lại.</summary>
        public void Restore()
        {
            left.Hide();
            right.Hide();
            job = Job.None;
            touchTime = -1f;
            then = null;
            laying = 0;
            lay = 0f;
            seed = null;
            trails.Clear();
        }

        /// <summary>Tay đã nắm chắc quai chưa.</summary>
        public bool HasCan { get { return job == Job.Can && right.close >= 1f && right.force > 0.5f; /* siết chặt rồi mới nhấc */ } }

        private bool HoldsItem { get { return game.home != null && game.home.HeldItem != null; } }

        /// <returns>false nếu đứng xa quá, tay không với tới.</returns>
        public bool Touch(Vector3 at, Action done)
        {
            if (IsTouching) return true;
            if (job != Job.None && job != Job.Away || IsLaying) return false; // tay phải đang bận
            Vector3 to = at - game.player.BaseEye;
            to.y = 0f;
            if (to.magnitude > 1.75f) return false;
            touchAt = at;
            touchTime = 0f;
            then = done;
            return true;
        }

        /// <summary>Đặt món đồ đang cầm xuống một chỗ rồi mới gọi done. Không với tới thì giữ nguyên trên tay và gọi missed.</summary>
        public void Lay(Vector3 at, Quaternion turn, float tall, Action done, Action missed = null, float grip = 0f)
        {
            if (IsLaying) return;
            seed = null;
            standAt = layAt = at;
            layTurn = turn;
            pinching = grip > 0f;
            pinchCurl = grip;
            tuckIn = pinching && (grip < 0.3f || tall > 0.05f) ? 0.016f : 0f;
            layHigh = pinching ? (grip < 0.3f ? tall + (tall < 0.03f ? 0.012f : 0.004f) : Mathf.Max(tall * 0.62f, 0.008f)) : Mathf.Max(tall + 0.003f, FingerDrop);
            laying = 1;
            lay = 0f;
            wait = 0f;
            then = done;
            orElse = missed;
        }

        /// <summary>Với tay tới món đồ, chỉ gọi done khi các ngón đã khép quanh nó, rồi đưa lên. Không với tới thì gọi missed.</summary>
        public void Fetch(Vector3 at, Quaternion turn, float tall, Action done, Action missed = null, float grip = 0f)
        {
            if (IsLaying) return;
            seed = null;
            standAt = layAt = at;
            layTurn = turn;
            pinching = grip > 0f;
            pinchCurl = grip;
            tuckIn = pinching && (grip < 0.3f || tall > 0.05f) ? 0.016f : 0f;
            layHigh = pinching ? (grip < 0.3f ? tall + (tall < 0.03f ? 0.012f : 0.004f) : Mathf.Max(tall * 0.62f, 0.008f)) : Mathf.Max(tall + 0.003f, FingerDrop);
            laying = 2;
            lay = 1f;
            wait = 0f;
            then = done;
            orElse = missed;
        }

        /// <summary>Lấy một cây giống: khép ngón quanh nó, nhấc thẳng lên rồi mới đưa về trước ngực.</summary>
        public void FetchSeed(Vector3 at, Quaternion turn, SeedGrip how, Vector3? stand, Action done, Action missed)
        {
            if (IsLaying) return;
            Fetch(at, turn, how.high, done, missed, how.curl);
            Take(how, stand ?? at);
            standThere = stand.HasValue;
            down = 1f;
        }

        /// <summary>Đặt cây giống xuống theo đường thẳng đứng, buông ra rồi làm tiếp các việc trong next. Bỏ dở thì gọi abandoned.</summary>
        public void LaySeed(Vector3 at, Quaternion turn, SeedGrip how, Vector3 stand, Action done, Action missed, Action abandoned, params Trail[] next)
        {
            if (IsLaying) return;
            Lay(at, turn, how.high, done, missed, how.curl);
            Take(how, stand);
            given = abandoned;
            trails.AddRange(next);
            down = 0f;
        }

        private void Take(SeedGrip how, Vector3 stand)
        {
            seed = how;
            standThere = false;
            standAt = stand;
            layHigh = how.high;
            tuckIn = 0f;
            trailTime = 0f;
            trails.Clear();
            given = null;
        }

        // Hạ thẳng, buông, làm tiếp, hoặc nhấc thẳng lên. Tay chưa tới đúng chỗ thì đợi, không bỏ qua bước nào.
        private void Plant(float dt)
        {
            bool there = right.pose.gap < 0.010f;
            trailTime += there ? 0f : dt;
            if (!there && trailTime < 4f) return;
            if (laying == 5)
            {
                down = Mathf.MoveTowards(down, 0f, dt / (LiftSeconds + seed.dip * 1.5f));
                if (down <= 0f) laying = -1;
                return;
            }
            if (laying == 4)
            {
                down = Mathf.MoveTowards(down, 1f, dt / (LiftSeconds + seed.dip * 2.5f));
                if (down < 1f) return;
                Finish();
                laying = 3;
                lift = 0f;
                fromCurl = pinchCurl;
            }
            if (trails.Count == 0) { Release(); return; }
            Trail now = trails[0];
            lift += dt;
            float t = Mathf.Clamp01(lift / now.seconds);
            pinchCurl = Mathf.Lerp(fromCurl, now.curl, Mathf.SmoothStep(0f, 1f, lift / 0.25f));
            layHigh = Mathf.MoveTowards(layHigh, 0f, dt * 0.35f);
            layAt = now.at(t) - Vector3.up * (seed.dip * (1f - down));
            if (now.during != null) now.during(eyeAt + Out(right, right.pose.wrist + right.pose.hand * PinchPoint(pinchCurl)), dt);
            if (t < 1f || now.enough != null && !now.enough() && lift < now.seconds + 2f) return;
            trails.RemoveAt(0);
            lift = 0f;
            fromCurl = pinchCurl;
            if (now.done != null) now.done();
        }

        private Vector3 eyeAt;

        // Trồng cây thì quỳ xuống nhiều hơn chồm tới: mắt luôn ở phía sau chỗ đang làm, nhìn thấy tay mình.
        private float OverBed()
        {
            Vector3 to = (standThere ? layAt : standAt) - game.player.BaseEye;
            to.y = 0f;
            return Mathf.Clamp(to.magnitude - 0.27f, 0f, 0.62f);
        }

        private void Release()
        {
            right.close = pinchCurl;
            laying = 0;
            lay = 0f;
            job = Job.Away;
            given = null;
        }

        // ---------------------------------------------------------------- Mỗi khung hình
        private void LateUpdate()
        {
            if (game == null || game.Plant == null || game.player == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Transform eye = Camera.main.transform;
            bool reading = game.story != null && game.story.notebook.IsOpen;
            Job next = reading ? Job.None
                : IsTouching ? Job.Touch
                : game.can != null && game.can.NeedsHand ? Job.Can
                : game.Basket != null ? Job.Basket
                : laying != 0 || HoldsItem ? Job.Item : Job.None;
            // Đổi việc thì buông việc cũ, rút tay về rồi mới làm việc mới.
            if (next != job)
            {
                if (job == Job.None || right.near <= 0f) { job = next; right.fresh = true; right.close = 0f; }
                else if (job != Job.Away) job = Job.Away;
            }
            // Đang nhặt hay đặt mà tay phải chuyển sang cầm bình thì bỏ việc kia, món đồ ở đâu vẫn ở đó.
            if (IsLaying && (next == Job.Can || next == Job.Basket))
            {
                laying = 0;
                lay = 0f;
                trails.Clear();
                Miss();
                if (given != null) { Action stop = given; given = null; stop(); }
            }
            if (game.can != null && game.can.IsBusy && !game.player.IsSeated) game.player.Look.Widen();
            if (game.Basket != null && game.Basket.IsBusy) game.player.Look.Widen();
            TurnBody(eye, dt);
            left.Show(false, false);
            if (reading) { right.Hide(); job = Job.None; return; }

            bool on;
            switch (job)
            {
                case Job.Can: on = HoldCan(eye, dt); break;
                case Job.Basket: on = HoldBasket(eye, dt); break;
                case Job.Touch: on = TouchHead(eye, dt); break;
                case Job.Item: on = HoldItem(eye, dt); break;
                case Job.Away: on = Retreat(eye, dt); break;
                default: on = false; break;
            }
            if (!on) right.Show(false, false);
        }

        // Thân người quay theo mắt nhưng chậm hơn; tay đang giữ thứ gì thì chỉ vặn được một góc vừa phải.
        private void TurnBody(Transform eye, float dt)
        {
            float yaw = eye.eulerAngles.y;
            bool still = game.player.IsHeld || IsTouching || IsLaying;
            if (!still)
            {
                bodyYaw += Mathf.DeltaAngle(bodyYaw, yaw) * (1f - Mathf.Exp(-14f * dt));
                return;
            }
            Vector3 focus = IsTouching ? touchAt : IsLaying ? layAt : game.Basket != null ? game.Basket.WorkPoint : game.can.WorkPoint;
            Vector3 to = focus - game.player.BaseEye;
            to.y = 0f;
            if (to.sqrMagnitude < 0.04f) return;
            float facing = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg + (IsTouching || IsLaying || game.Basket != null ? 0f : game.can.SideOn);
            float turn = game.can != null && game.can.NeedsHand && game.can.SideOn != 0f ? 0f : IsPlanting ? 8f : 25f; // đã quỳ nghiêng thì người giữ yên, chỉ mắt nhìn theo
            float want = facing + Mathf.Clamp(Mathf.DeltaAngle(facing, yaw), -turn, turn);
            bodyYaw += Mathf.DeltaAngle(bodyYaw, want) * (1f - Mathf.Exp(-6f * dt));
        }

        // Đang phóng to thì đừng nghiêng người, kẻo thứ đang ngắm trôi khỏi khung hình.
        private static bool Zoomed { get { return Camera.main.fieldOfView < 45f; } }

        private Quaternion Body { get { return Quaternion.Euler(0f, bodyYaw, 0f); } }

        // Thế giới -> khung tay trái của thân người, gốc ở mắt. Tay phải thì soi gương.
        private Vector3 Point(Arm arm, Vector3 eye, Vector3 p) { return Way(arm, p - eye); }

        private Vector3 Way(Arm arm, Vector3 v)
        {
            v = Quaternion.Inverse(Body) * v;
            if (arm.right) v.x = -v.x;
            return v;
        }

        private Vector3 Out(Arm arm, Vector3 v)
        {
            if (arm.right) v.x = -v.x;
            return Body * v;
        }

        // Đã cúi cả lưng thì thôi, vì lúc đó vai cũng đưa tới rồi.
        // Cúi đầu nhìn xuống thì đầu đưa ra trước vai, nhờ vậy người thật nhìn thấy tay mình chứ không bị vai che.
        private static float NeckForward
        {
            get { return 0.13f * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(12f, 55f, Mathf.DeltaAngle(0f, Camera.main.transform.eulerAngles.x))); }
        }

        // Vai thấp hơn mắt 21 cm, lùi sau mắt 9 cm. Cúi người thì vai xoay theo lưng; với xa thì vai đưa tới vài phân.
        private Vector3 Shoulder(Vector3 lean, Vector3 target)
        {
            float pitch = Mathf.Clamp(new Vector3(lean.x, 0f, lean.z).magnitude / 0.75f, 0f, 0.8f) * 0.55f;
            float s = Mathf.Sin(pitch), c = Mathf.Cos(pitch);
            stoop = pitch * Mathf.Rad2Deg;
            Vector3 at = new Vector3(-0.19f, -0.21f * c + 0.09f * s, -0.09f * c - 0.21f * s - NeckForward * (1f - Mathf.Clamp01(lean.magnitude / 0.25f)));
            if (game.can != null && job == Job.Can && game.can.IsAtWaterLevel) at.z -= 0.05f; // chồm ra mặt nước: đầu ở trước vai hẳn
            Vector3 to = target - at;
            return at + to.normalized * Mathf.Clamp((to.magnitude - 0.50f) * 0.5f, 0f, 0.05f);
        }

        // Với không tới thì nghiêng lưng trước, còn thiếu thì khuỵu gối.
        private void Lean(Vector3 wrist, float over, float most = 0.44f, float lowest = 0.42f)
        {
            if (Zoomed && !IsLaying) return;
            bool seated = game.player.IsSeated;
            Vector3 shoulder = game.player.BaseEye + Out(right, new Vector3(-0.19f, -0.22f, -0.14f));
            Vector3 v = wrist - shoulder, flat = new Vector3(v.x, 0f, v.z);
            float across = flat.magnitude;
            float lean = Mathf.Clamp(across - over, 0f, most);
            float rest = Mathf.Max(0f, across - lean);
            float tall = Mathf.Sqrt(Mathf.Max(0.01f, Comfort * Comfort - rest * rest));
            // Đầu không chúi vào thành thùng hay xuống nước.
            float ground = WalkMap.HeightAt(game.player.BaseEye.x, game.player.BaseEye.z);
            float drop = Mathf.Clamp(-v.y - tall, 0f, seated ? 0.17f : Mathf.Max(0f, game.player.BaseEye.y - ground - lowest));
            game.player.LeanTo((across > 0.01f ? flat / across * lean : Vector3.zero) + Vector3.down * drop);
        }

        // ---------------------------------------------------------------- Bình tưới
        private bool HoldCan(Transform eye, float dt)
        {
            WaterCan can = game.can;
            Vector3 bar, way;
            can.Handle(out bar, out way);
            // Người nghiêng tới trước theo chỗ bình sắp đến, không phải chạy theo bình.
            Vector3 ahead;
            if (can.NeedsHand && can.LeansTo(bar, out ahead))
            {
                Vector3 back = game.player.BaseEye - ahead;
                back.y = 0f;
                Lean(ahead + Vector3.up * 0.07f + back.normalized * (can.IsInBarrel ? -0.14f : 0.05f), can.IsInBarrel ? 0.02f : can.IsAtWaterLevel ? 0.08f : 0.40f, can.IsAtWaterLevel ? 0.70f : can.IsInBarrel ? 0.74f : 0.44f, can.IsInBarrel ? RainSpots.BarrelRim + 0.38f : 0.42f);
            }
            if (can.IsBusy) game.player.Look.Glance(Vector3.Lerp(bar, can.WorkPoint + Vector3.up * 0.15f, can.IsPouring ? 0.45f : 0f), 15f);
            Vector3 at = Point(right, eye.position, bar);
            // Nắm tay không phải cái kẹp: quai được lệch trong lòng bàn tay chừng hai chục độ trước khi cổ tay phải vặn.
            float radial = right.pose.radial, off = radial < -27f ? radial + 27f : radial > 17f ? radial - 17f : 0f;
            if (right.near < 0.5f) right.give = 0f;
            else right.give = Mathf.Clamp(right.give * Mathf.Exp(-0.5f * dt) + Mathf.Clamp(off * 7f, -110f, 110f) * dt, -24f, 24f);
            right.hold = new ArmSolver.Hold { localPoint = BarAt, localAxis = Quaternion.AngleAxis(right.give, Vector3.up) * BarWay, point = at, axis = Way(right, way).normalized };
            bool reach = (at - Shoulder(eye.position - game.player.BaseEye, at)).magnitude < ArmSolver.Upper + ArmSolver.Fore + (right.close >= 1f ? 0.16f : 0.10f);
            Grab(right, can.NeedsHand && (reach || right.close >= 1f), dt); // đã nắm thì không buông giữa chừng, dù với hơi quá tầm
            if (right.near <= 0f && !can.NeedsHand) return false;
            // Bình đầy nặng gần 3 kg: nắm chặt, bắp tay căng. Lúc trượt tay dọc quai thì nới các ngón ra một chút.
            float load = can.Load * (right.close >= 1f ? 1f : 0f);
            right.squeeze = Mathf.MoveTowards(right.squeeze, 0.25f + 0.75f * load, dt * 3f);
            right.pull = Mathf.MoveTowards(right.pull, load, dt * 3f);
            Pose(eye, right, new Vector3(0f, 0.045f, -0.020f) * (1f - right.close), dt, 1f);
            // Đã nắm thì bình nằm trong tay: tay với tới đâu, bình ở đó.
            if (right.near >= 1f && right.close >= 1f && right.pose.gap > 0.0002f)
            {
                can.Follow(right.rig.TransformPoint(right.hand.localPosition + right.hand.localRotation * BarAt) - bar);
                can.Pipe(right.rig, right.hand, right.skin, RodIds);
            }
            right.skin.SetFloat(CloseId, right.close * (1f - 0.16f * can.Slipping));
            Squeeze(right, right.close >= 1f ? Mathf.Max(0.62f, 0.45f + 0.55f * load) * (1f - can.Slipping) : 0f, dt);
            right.Show(true, false);
            return true;
        }

        // ---------------------------------------------------------------- Rổ cây giống
        private bool HoldBasket(Transform eye, float dt)
        {
            SeedBasket basket = game.table.basket;
            Vector3 bar, way, ahead;
            basket.Handle(out bar, out way);
            if (basket.LeansTo(bar, out ahead))
            {
                Vector3 back = game.player.BaseEye - ahead;
                back.y = 0f;
                Lean(ahead + Vector3.up * 0.07f + back.normalized * 0.05f, 0.40f);
            }
            if (basket.IsBusy) game.player.Look.Glance(bar, 15f);
            Vector3 at = Point(right, eye.position, bar);
            float radial = right.pose.radial, off = radial < -27f ? radial + 27f : radial > 17f ? radial - 17f : 0f;
            if (right.near < 0.5f) right.give = 0f;
            else right.give = Mathf.Clamp(right.give * Mathf.Exp(-0.5f * dt) + Mathf.Clamp(off * 7f, -110f, 110f) * dt, -24f, 24f);
            right.hold = new ArmSolver.Hold { localPoint = BarAt, localAxis = Quaternion.AngleAxis(right.give, Vector3.up) * BarWay, point = at, axis = Way(right, way).normalized };
            bool reach = (at - Shoulder(eye.position - game.player.BaseEye, at)).magnitude < ArmSolver.Upper + ArmSolver.Fore + 0.10f;
            Grab(right, reach || right.close >= 1f, dt);
            // Rổ nặng chừng ký rưỡi.
            float load = right.close >= 1f ? 0.45f : 0f;
            right.squeeze = Mathf.MoveTowards(right.squeeze, 0.25f + 0.75f * load, dt * 3f);
            right.pull = Mathf.MoveTowards(right.pull, load, dt * 3f);
            Pose(eye, right, new Vector3(0f, 0.045f, -0.020f) * (1f - right.close), dt, 1f);
            if (right.near >= 1f && right.close >= 1f && right.pose.gap > 0.0002f)
            {
                basket.Follow(right.rig.TransformPoint(right.hand.localPosition + right.hand.localRotation * BarAt) - bar);
                basket.Pipe(right.rig, right.hand, right.skin, RodIds);
            }
            right.skin.SetFloat(CloseId, right.close);
            Squeeze(right, right.close >= 1f ? 0.70f : 0f, dt);
            right.Show(true, false);
            return true;
        }

        // Người chưa cúi tới nơi thì tay đợi ở lưng chừng, không vươn dài ra.
        private static float Reached(Arm arm) { return arm.pose.gap > 0.008f && arm.near > 0.4f ? arm.near : 1f; }

        private static void Grab(Arm arm, bool wanted, float dt)
        {
            if (wanted)
            {
                arm.near = Mathf.MoveTowards(arm.near, Reached(arm), dt / ReachSeconds);
                if (arm.near >= 1f) arm.close = Mathf.MoveTowards(arm.close, 1f, dt / CloseSeconds);
            }
            else
            {
                arm.close = Mathf.MoveTowards(arm.close, 0f, dt / CloseSeconds);
                if (arm.close < 0.25f) arm.near = Mathf.MoveTowards(arm.near, 0f, dt / ReachSeconds);
            }
        }

        // Lực siết lên nhanh, buông ra chậm hơn một chút, như gân thật.
        private static void Squeeze(Arm arm, float wanted, float dt)
        {
            arm.force += (wanted - arm.force) * (1f - Mathf.Exp(-dt * (wanted > arm.force ? 11f : 7f)));
            arm.skin.SetFloat(ForceId, arm.force);
        }

        // Buông tay rồi hạ về bên hông.
        private bool Retreat(Transform eye, float dt)
        {
            Grab(right, false, dt);
            right.squeeze = Mathf.MoveTowards(right.squeeze, 0f, dt * 3f);
            right.pull = Mathf.MoveTowards(right.pull, 0f, dt * 3f);
            if (right.near <= 0f) { job = Job.None; right.Hide(); return false; }
            Pose(eye, right, (pinching ? PinchAxis * -0.060f : new Vector3(0f, 0.045f, -0.020f)) * (1f - right.close), dt, 1f, false, pinching);
            right.skin.SetFloat(CloseId, right.close);
            Squeeze(right, 0f, dt);
            bool touching = right.touch.gameObject.activeSelf;
            right.Show(true, touching);
            return true;
        }

        // ---------------------------------------------------------------- Chạm vào cầu hạt
        private const float HeadRadius = 0.027f;
        private float wait;

        private bool TouchHead(Transform eye, float dt)
        {
            right.near = Mathf.MoveTowards(right.near, Reached(right), dt / TouchReach);
            wait = right.near < 1f ? wait + dt : 0f;
            if (right.near >= 1f || wait > 2f || touchTime < TouchReach * 0.9f) touchTime += dt;
            touchAt = Vector3.Lerp(touchAt, game.plantView.HeadPosition, 0.2f);
            // Hai đầu ngón đưa ngang tầm cầu hạt, chạm vào mép gần mình nhất.
            Vector3 to = Point(right, eye.position, touchAt) - Shoulder(eye.position - game.player.BaseEye, Vector3.zero);
            to.y *= 0.5f;
            to.Normalize();
            float nudge = 0.012f * Mathf.Clamp01((touchTime - TouchReach) / 0.12f);
            Vector3 tip = Point(right, eye.position, touchAt) - to * (HeadRadius - nudge);
            Lean(eye.position + Out(right, tip - to * 0.15f), 0.28f, 0.88f);
            right.hold = new ArmSolver.Hold { localPoint = TouchTip, localAxis = Vector3.forward, point = tip, axis = to };
            right.squeeze = right.pull = 0f;
            if (touchTime > TouchReach + 0.10f) Finish();
            if (touchTime > TouchReach + TouchHold) touchTime = -1f;
            Pose(eye, right, Vector3.zero, dt, 1f, true);
            right.Show(true, true);
            return true;
        }

        private Action orElse;

        private void Miss()
        {
            Action now = orElse;
            then = orElse = null;
            if (now != null) now();
        }

        private void Finish()
        {
            if (then == null) return;
            Action now = then;
            then = null;
            now();
        }

        // ---------------------------------------------------------------- Món đồ trên tay
        // Món đồ được vẽ thu nhỏ sát mắt để không cắm vào tường, tay cũng làm y như vậy. Đặt xuống thì trở lại cỡ thật.
        private bool HoldItem(Transform eye, float dt)
        {
            HomeSigns home = game.home;
            // Món đồ ở xa thì bước lại gần. Quá ba giây vẫn chưa với tới thì thôi, món đồ nằm yên chỗ cũ chứ không tự bay vào tay.
            if (laying > 0)
            {
                if (laying <= 2) wait += dt;
                coming = false;
                if (seed != null && standThere)
                {
                    // Bước tới đúng chỗ đã rồi mới với tay.
                    coming = laying == 2 && right.near < 0.5f && !game.player.StepCloser(standAt, 0.10f);
                    if (coming) wait = 0f;
                }
                else if (seed != null) game.player.StepRing(standAt, 0.42f, 0.58f); // đứng ngay trên đầu cái rổ thì lùi lại nửa bước
                else game.player.StepCloser(standAt, 0.58f);
                if (seed != null) game.player.Look.Glance(layAt + Vector3.up * 0.05f, 9f);
                game.player.Look.Widen();
            }
            eyeAt = eye.position;
            bool late = wait > (pinching ? 4.5f : 3f); // ở tảng đá có khi phải men theo mép đá mới tới gần
            if (late && laying == 2) { laying = 0; lay = 0f; job = Job.Away; Miss(); return Retreat(eye, dt); }
            if (late && laying == 1 && lay < 1f) { laying = -1; Miss(); }
            if (laying == 1 && right.pose.gap < 0.004f) lay = Mathf.MoveTowards(lay, 1f, dt / (seed != null ? 0.85f : CarryItemSeconds));
            if (laying == -1) { lay = Mathf.MoveTowards(lay, 0f, dt / (seed != null ? 0.80f : CarryItemSeconds)); if (lay <= 0f) laying = 0; }
            if (laying == 2 && right.near >= 1f && right.close >= 1f && right.pose.gap < 0.006f) { Finish(); laying = seed != null ? 5 : -1; }
            if (laying == 1 && lay >= 1f && seed != null) { laying = 4; trailTime = 0f; }
            if (laying >= 3)
            {
                Plant(dt);
                if (laying == 0) return Retreat(eye, dt);
            }
            if (laying == 1 && lay >= 1f)
            {
                right.close = pinching ? pinchCurl : 0.5f;
                Finish();
                laying = 0;
                job = Job.Away;
                return Retreat(eye, dt);
            }
            if (laying > 0) game.player.Hold();

            // Cúi nhìn xuống thì tay đưa theo một phần, như khi ngắm một vật trên tay.
            float pitch = Mathf.DeltaAngle(0f, eye.eulerAngles.x);
            Quaternion follow = Quaternion.Euler(Mathf.Clamp(pitch * 0.55f, -14f, 30f), 0f, 0f);
            float t = Mathf.SmoothStep(0f, 1f, lay);
            Vector3 shown = follow * new Vector3(-0.15f, -0.165f, 0.42f), palm = follow * new Vector3(0.10f, 0.88f, -0.46f);
            // Ở chỗ đặt, bàn tay úp xuống, món đồ nằm giữa các ngón.
            // Lật tay bằng cách xoay cẳng tay (qua một bên), không bẻ ngửa cổ tay; nhón thì chúi đầu ngón xuống sau cùng.
            Vector3 over = new Vector3(0.35f, -0.94f, 0f).normalized;
            if (pinching) over = Vector3.Slerp(over, new Vector3(0.08f, -0.93f, 0.36f).normalized, Mathf.SmoothStep(0f, 1f, lay * 2.4f - 1.4f));
            Vector3 ground = Point(right, eye.position, layAt) - over * layHigh;
            if (seed != null) ground = Point(right, eye.position, layAt + Vector3.up * (layHigh + seed.dip * (1f - down))); // nhấc và hạ thẳng đứng
            Vector3 at = Vector3.Lerp(shown, ground, t), up = Vector3.Slerp(palm.normalized, over, Mathf.SmoothStep(0f, 1f, lay * 1.25f)).normalized;
            at += Vector3.up * (0.10f * 4f * t * (1f - t));
            if (lay > 0f) Lean(Vector3.Lerp(eye.position + Out(right, shown), layAt + Vector3.up * 0.10f, Mathf.Clamp01(lay * 1.6f)), seed != null ? Mathf.Lerp(0.36f, 0.16f, wait - 0.5f) : pinching ? Mathf.Lerp(0.42f, 0.20f, wait - 0.8f) : 0.28f, seed != null ? OverBed() : 0.44f, seed != null ? 0.36f : 0.42f); // mãi chưa tới thì rướn thêm

            float size = Mathf.Lerp(HomeSigns.HandScale, 1f, t);
            // Món đồ đi từ lòng bàn tay ra đầu ngón khi nhón.
            float tips = pinching ? Mathf.SmoothStep(0f, 1f, lay * 2.4f - 1.4f) : 0f; // úp tay xuống trước đã
            Vector3 held = Vector3.Lerp(PalmRest, PinchPoint(pinchCurl), tips), facing = Vector3.Slerp(Vector3.down, PinchAxis, tips);
            right.hold = new ArmSolver.Hold { localPoint = held, localAxis = facing, point = at, axis = up };
            if (!coming) right.near = Mathf.MoveTowards(right.near, Reached(right), dt / ReachSeconds);
            if (right.near >= 1f || laying != 2) right.close = Mathf.MoveTowards(right.close, 1f, dt / CloseSeconds);
            right.squeeze = Mathf.MoveTowards(right.squeeze, 0.15f, dt);
            right.pull = Mathf.MoveTowards(right.pull, 0.10f, dt);
            Pose(eye, right, laying == 2 ? (pinching ? facing * -0.085f : new Vector3(0f, 0.100f, 0f)) * (1f - right.close) : Vector3.zero, dt, size, true, pinching); // tay còn mở thì ở trên cao, vừa khép vừa hạ xuống
            // Nhón thì các ngón xòe rộng hơn món đồ một chút rồi mới khép vào.
            right.skin.SetFloat(CloseId, pinching && laying == 2 ? Mathf.Lerp(Mathf.Max(0f, pinchCurl - 0.14f), pinchCurl, right.close)
                : Mathf.Lerp(home.Curl, pinching ? pinchCurl : 0.42f, pinching ? Mathf.SmoothStep(0f, 1f, lay * 2f - 0.8f) : t) * right.close);
            right.Show(true, false);

            if (laying != 2 && home.HeldItem != null)
            {
                Quaternion hand = right.pose.hand;
                Vector3 centre = right.pose.wrist + hand * held;
                Vector3 worldUp = Out(right, hand * Vector3.down), ahead = Out(right, hand * new Vector3(0.45f, 0f, 0.89f));
                Quaternion turn = Quaternion.LookRotation(ahead, worldUp);
                // Lúc úp tay, món đồ đứng dưới đầu các ngón đúng chỗ nó nằm; ngửa tay lên thì nó lăn dần vào lòng bàn tay.
                float pinch = Mathf.SmoothStep(0f, 1f, lay * 2.5f - 1.5f);
                turn = Quaternion.Slerp(turn, layTurn, pinch);
                if (seed != null || home.HeldGrip != null)
                {
                    // Cây giống được giữ ở lưng chừng thân, nên xoay quanh chỗ các ngón đang giữ.
                    SeedGrip how = seed ?? home.HeldGrip;
                    Quaternion flat = how.across ? Quaternion.LookRotation(ahead, worldUp) * Quaternion.Euler(0f, 0f, -90f) : Quaternion.LookRotation(ahead, worldUp);
                    turn = Quaternion.Slerp(flat, layTurn, pinch);
                    float grip = (how.across ? 1f : pinch) * how.high;
                    home.PlaceHeld(eye.position + (Out(right, centre + hand * (Vector3.up * (home.Sink * (1f - pinch)))) - turn * Vector3.up * grip) * size, turn, size);
                }
                else home.PlaceHeld(eye.position + Out(right, centre + hand * (facing * (layHigh * pinch) + Vector3.up * (home.Sink * (1f - pinch) + tuckIn * 4f * pinch * (1f - pinch)))) * size, turn, size);
            }
            return true;
        }

        // ---------------------------------------------------------------- Đặt tay và ống tay áo
        private static readonly Quaternion HangTurn = Quaternion.LookRotation(new Vector3(0f, -1f, 0.12f), Vector3.left);

        private void Pose(Transform eye, Arm arm, Vector3 back, float dt, float size, bool item = false, bool fromAbove = false)
        {
            Vector3 lean = eye.position - game.player.BaseEye;
            Vector3 shoulder = Shoulder(lean, arm.hold.point);
            float cost = ArmSolver.Search(ref arm.hold, shoulder, ref arm.aim, ref arm.aimSwivel, arm.fresh);
            // Lâu lâu dò lại từ đầu: có dáng thoải mái hơn hẳn thì nhắm sang dáng đó luôn, không lưỡng lự giữa hai dáng.
            if (!arm.fresh && --arm.again <= 0)
            {
                Quaternion h = arm.aim;
                float s = arm.aimSwivel;
                if (ArmSolver.Search(ref arm.hold, shoulder, ref h, ref s, true) < cost - 1.0f) { arm.aim = h; arm.aimSwivel = s; }
                arm.again = 6;
            }
            // Khớp người có quán tính: góc xoay đổi êm chứ không nhảy. Điểm nắm thì lúc nào cũng đúng chỗ.
            float ease = arm.fresh ? 1f : 1f - Mathf.Exp(-11f * dt);
            arm.turn = arm.hold.Keep(Quaternion.Slerp(arm.hold.Keep(arm.turn), arm.aim, ease));
            arm.swivel += (arm.aimSwivel - arm.swivel) * ease;
            if (arm.fresh) arm.again = 6;
            arm.fresh = false;
            Quaternion hand = arm.turn;

            Vector3 wrist = arm.hold.point - hand * arm.hold.localPoint + hand * back;
            float t = Mathf.SmoothStep(0f, 1f, arm.near);
            if (t < 1f)
            {
                float floor = WalkMap.HeightAt(game.player.BaseEye.x, game.player.BaseEye.z) - eye.position.y + 0.14f; // khuỵu xuống thì tay buông không chìm vào đất
                Vector3 hang = shoulder + new Vector3(-0.06f, -0.52f, 0.06f), path;
                if (item && !fromAbove)
                {
                    hang.y = Mathf.Max(hang.y, floor);
                    path = Vector3.Lerp(hang, wrist, t);
                    path.z += 0.10f * 4f * t * (1f - t); // tay đưa vòng ra trước, không quét qua người
                }
                else
                {
                    // Tới lấy bình hay món đồ trên đá: tay co lên cao rồi hạ xuống quai theo hướng lòng bàn tay, không quét ngang thân bình.
                    hang = shoulder + new Vector3(-0.06f, -0.34f, 0.10f);
                    hang.y = Mathf.Max(hang.y, floor);
                    Vector3 over = fromAbove ? wrist + new Vector3(0f, 0.20f, -0.06f) : wrist + hand * new Vector3(0f, 0.16f, -0.05f) + Vector3.up * 0.10f;
                    path = Vector3.Lerp(Vector3.Lerp(hang, over, t), Vector3.Lerp(over, wrist, t), t);
                }
                wrist = path;
                if (!fromAbove) hand = Quaternion.Slerp(HangTurn, hand, Mathf.Clamp01(t * 1.3f));
            }
            // Thò tay vào thùng thì khép khuỷu lại, cánh tay không cọ vào thành thùng.
            float wanted = 0f;
            if (!item && game.can != null && game.can.IsInBarrel)
            {
                float best = float.MaxValue;
                for (float k = -90f; k <= 90f; k += 6f)
                {
                    float b = Crowding(ArmSolver.Build(shoulder, wrist, hand, arm.swivel * t + k), eye.position) + Mathf.Abs(k) * 0.0004f;
                    if (b < best) { best = b; wanted = k; }
                }
            }
            arm.tuck += (wanted - arm.tuck) * (1f - Mathf.Exp(-14f * dt));
            arm.pose = ArmSolver.Build(shoulder, wrist, hand, arm.swivel * t + arm.tuck);
            if (t < 1f && !arm.touch.gameObject.activeSelf)
            {
                // Giữa đường thì bàn tay xuôi theo cẳng tay, gần tới nơi mới xoay vào thế nắm. Cổ tay không bẻ quá biên độ.
                Quaternion straight = Quaternion.FromToRotation(hand * Vector3.forward, arm.pose.fore) * hand;
                hand = Quaternion.Slerp(straight, hand, Mathf.SmoothStep(0f, 1f, (t - 0.55f) / 0.45f));
                float before = arm.pronated;
                arm.pose = ArmSolver.Build(shoulder, wrist, hand, arm.swivel * t + arm.tuck);
                if (fromAbove && (arm.pose.pronation > 82f || arm.pose.pronation < -78f))
                {
                    // Xoay cẳng tay quá biên độ thì trả về mép biên độ, bên nào gần dáng ở khung hình trước.
                    float to = Mathf.Abs(before - 82f) < Mathf.Abs(before + 78f) ? 82f : -78f, off = Mathf.DeltaAngle(arm.pose.pronation, to);
                    ArmPose a = ArmSolver.Build(shoulder, wrist, Quaternion.AngleAxis(off, hand * Vector3.forward) * hand, arm.swivel * t + arm.tuck);
                    ArmPose b = ArmSolver.Build(shoulder, wrist, Quaternion.AngleAxis(-off, hand * Vector3.forward) * hand, arm.swivel * t + arm.tuck);
                    arm.pose = Mathf.Abs(Mathf.DeltaAngle(a.pronation, to)) < Mathf.Abs(Mathf.DeltaAngle(b.pronation, to)) ? a : b;
                }
            }
            arm.pronated = arm.pose.pronation;
            Apply(arm, eye.position, size);
            // Quai bình cứng, thịt mềm: chỗ nào chạm quai thì ép theo mặt quai.
            bool rod = game.can != null && !item;
            bool hoop = job == Job.Basket || job == Job.Away && ofBasket;
            if (job != Job.Away && job != Job.None) ofBasket = job == Job.Basket;
            if (rod && hoop) game.table.basket.Pipe(arm.rig, arm.hand, arm.skin, RodIds);
            else if (rod) game.can.Pipe(arm.rig, arm.hand, arm.skin, RodIds);
            arm.skin.SetFloat(HasRodId, rod ? 1f : 0f);
        }

        private bool ofBasket; // việc vừa xong là xách rổ

        // Cánh tay lấn vào thành thùng bao nhiêu mét, cộng dồn ở vài điểm từ giữa bắp tay tới cổ tay.
        private float Crowding(ArmPose p, Vector3 eye)
        {
            Vector3 elbow = p.shoulder + p.upper * Vector3.forward * ArmSolver.Upper;
            float sum = 0f;
            for (int i = 0; i < 9; i++)
            {
                float t = i / 8f * 1.6f - 0.6f;
                Vector3 at = eye + Out(right, t < 0f ? Vector3.Lerp(elbow, p.shoulder, -t) : Vector3.Lerp(elbow, p.wrist, t));
                if (at.y > RainSpots.BarrelRim + 0.05f) continue;
                float r = new Vector2(at.x - RainSpots.BarrelX, at.z - RainSpots.BarrelZ).magnitude;
                sum += Mathf.Max(0f, r - 0.215f);
            }
            return sum;
        }

        private void Apply(Arm arm, Vector3 eye, float size)
        {
            ArmPose p = arm.pose;
            arm.rig.SetPositionAndRotation(eye, Body);
            arm.rig.localScale = new Vector3(arm.right ? -size : size, size, size);
            foreach (Transform h in new[] { arm.hand, arm.touch })
            {
                h.localPosition = p.wrist;
                h.localRotation = p.hand;
            }
            Vector4 turn = Pack(Quaternion.FromToRotation(BindFore, Quaternion.Inverse(p.hand) * p.fore));
            arm.skin.SetVector(TurnId, turn);
            arm.still.SetVector(TurnId, turn);

            Quaternion torso = Quaternion.Euler(stoop, 0f, 0f), bind = Quaternion.LookRotation(BindUpper, BindFront);
            arm.wool.SetVector(JointId, new Vector4(p.flex * Mathf.Deg2Rad, p.pronation * Mathf.Deg2Rad, arm.squeeze, arm.pull));
            arm.wool.SetVector(ShoulderId, p.shoulder);
            arm.wool.SetVector(UpperId, Pack(p.upper));
            arm.wool.SetVector(ChestId, Pack(Quaternion.Inverse(p.upper) * torso * bind));
        }

        private static Vector4 Pack(Quaternion q) { return new Vector4(q.x, q.y, q.z, q.w); }
    }
}
