using System;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Đôi tay của người chơi. Chỉ hiện khi đang làm việc: xách, tưới, múc nước, cầm món đồ, chạm vào cầu hạt.
    /// Thêm việc mới sau này: thêm một tư thế trong build_hands.py rồi gọi Grip, Hold hoặc Touch.
    /// </summary>
    [DefaultExecutionOrder(200)] // sau khi camera, bình tưới và món đồ đã đứng yên chỗ
    public class Hands : MonoBehaviour
    {
        // Số đo in ra từ build_hands.py, tính theo tay trái: gốc ở cổ tay, z dọc ngón, y phía mu, x phía ngón cái.
        private static readonly Vector3 BarAt = new Vector3(0f, -0.0235f, 0.0860f);
        private static readonly Vector3 BarWay = new Vector3(0.9806f, 0f, 0.1961f);
        private static readonly Vector3 PalmRest = new Vector3(0f, -0.0290f, 0.0720f);
        private static readonly Vector3 TouchTip = new Vector3(0.0278f, -0.0439f, 0.1375f);
        private static readonly Vector3 Wrist = new Vector3(0.0015f, -0.0135f, -0.0300f);
        private static readonly Vector3 WristBack = new Vector3(0.04f, -0.215f, -0.976f);

        // Quai bình tưới, tính theo bình; khớp với can() trong build_rain.py.
        private static readonly Vector3 HandleAt = new Vector3(0f, 0.2543f, -0.0230f);
        private static readonly Vector3 HandleWay = new Vector3(0f, -0.0396f, 0.9992f);

        private const float Forearm = 0.255f, UpperArm = 0.30f, Comfort = 0.70f, Longest = 1.02f;
        private const float ReachSeconds = 0.38f, CloseSeconds = 0.14f;

        private static readonly int CloseId = Shader.PropertyToID("_Close");
        private static readonly int WristId = Shader.PropertyToID("_Wrist");
        private static readonly int ElbowId = Shader.PropertyToID("_Elbow");
        private static readonly int ShoulderId = Shader.PropertyToID("_Shoulder");
        private static readonly int NeckId = Shader.PropertyToID("_Neck");
        private static readonly int BackId = Shader.PropertyToID("_Back");
        private static readonly int UpId = Shader.PropertyToID("_Dorsal");
        private static readonly int SizeId = Shader.PropertyToID("_Size");

        /// <summary>Một bên tay: bàn tay có thể nắm lại, bàn tay chạm, và ống tay áo.</summary>
        [Serializable]
        public class Arm
        {
            public Transform hand, touch, sleeve;
            [NonSerialized] public bool right, wanted;
            [NonSerialized] public float near, close, size = 1f;
            [NonSerialized] public Vector3 position;
            [NonSerialized] public Quaternion rotation = Quaternion.identity;
            [NonSerialized] public Material skin, wool;

            public Vector3 Mirror(Vector3 v) { return right ? new Vector3(-v.x, v.y, v.z) : v; }

            public void Prepare(bool isRight)
            {
                right = isRight;
                skin = hand.GetComponent<MeshRenderer>().material;
                wool = sleeve.GetComponent<MeshRenderer>().material;
                // Shader tự uốn ống tay theo cánh tay, nên báo khung rộng để không bị bỏ vẽ.
                sleeve.GetComponent<MeshFilter>().mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 4f);
                Hide();
            }

            public void Hide()
            {
                near = close = 0f;
                wanted = false;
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

        [Header("Do menu Lucent > M5.10 gán")]
        public GameController game;
        public Arm left, right;

        private Arm onCan;         // tay đang lo chiếc bình
        private float thumbWay = 1f; // ngón cái hướng về vòi bình, hoặc ngược lại nếu người đứng phía bên kia
        private float bodyYaw;
        private Quaternion view = Quaternion.identity; // hướng dùng để đặt khuỷu và gốc vai
        private Vector3 sink = new Vector3(0.18f, -0.25f, -0.05f);
        private float hang; // bàn tay buông thõng chừng nào
        private Vector3 touchAt;
        private float touchTime = -1f;
        private bool touchPose; // tay phải đang ở tư thế chạm, kể cả lúc rút về
        private Action touched;

        private const float TouchReach = 0.42f, TouchHold = 0.30f;

        public bool IsTouching { get { return touchTime >= 0f; } }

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
                if (arm.wool != null) Destroy(arm.wool);
            }
        }

        /// <summary>Vừa nạp game hoặc chơi lại.</summary>
        public void Restore()
        {
            left.Hide();
            right.Hide();
            onCan = null;
            touchTime = -1f;
            touchPose = false;
            touched = null;
        }

        // ---------------------------------------------------------------- Bình tưới
        /// <summary>Tay đã nắm chắc quai chưa.</summary>
        public bool HasCan { get { return onCan != null && onCan.close >= 1f; } }

        /// <summary>Chọn tay cho lần cầm bình này. Đang xách thì giữ nguyên tay trái.</summary>
        public void TakeCan(bool carried)
        {
            if (onCan != null && onCan.wanted) return;
            Arm next = carried || HoldsItem ? left : right;
            if (next != onCan && onCan != null) onCan.near = onCan.close = 0f;
            onCan = next;
            Vector3 way = game.can.can.forward, to = game.can.can.position - game.player.BaseEye;
            to.y = way.y = 0f;
            thumbWay = !carried && Vector3.Dot(way.normalized, to.normalized) < -0.35f ? -1f : 1f;
        }

        private bool HoldsItem { get { return game.home != null && game.home.HeldItem != null; } }

        // ---------------------------------------------------------------- Chạm vào cầu hạt
        /// <returns>false nếu đứng xa quá, tay không với tới.</returns>
        public bool Touch(Vector3 at, Action then)
        {
            if (IsTouching) return true;
            if (right.near > 0f) return false; // tay phải đang bận
            Vector3 to = at - game.player.BaseEye;
            to.y = 0f;
            if (to.magnitude > 1.75f) return false;
            touchAt = at;
            touchTime = 0f;
            touchPose = true;
            touched = then;
            return true;
        }

        // ---------------------------------------------------------------- Mỗi khung hình
        private void LateUpdate()
        {
            if (game == null || game.Plant == null || game.player == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Transform eye = Camera.main.transform;
            bool reading = game.story != null && game.story.notebook.IsOpen;
            TurnBody(eye, dt);
            view = Quaternion.Euler(0f, bodyYaw, 0f);

            left.wanted = right.wanted = false;
            bool leftBusy = CanArm(eye, left, dt, reading), rightBusy = CanArm(eye, right, dt, reading);
            if (!rightBusy) rightBusy = TouchArm(eye, dt);
            if (!rightBusy) rightBusy = ItemArm(eye, dt, reading);
            if (!leftBusy) left.Show(false, false);
            if (!rightBusy) right.Show(false, false);
        }

        // Thân người quay theo mắt nhưng chậm hơn, và không vặn quá một phần sáu vòng khi tay đang giữ thứ gì.
        private void TurnBody(Transform eye, float dt)
        {
            // Ngồi tưới thì vai hạ thấp hơn, cánh tay vươn chếch lên nên nhìn thấy rõ bàn tay.
            Vector3 low = game.player.IsSeated && game.can != null && game.can.IsTipping ? new Vector3(0.24f, -0.42f, -0.05f) : new Vector3(0.18f, -0.25f, -0.05f);
            sink = Vector3.Lerp(sink, low, 1f - Mathf.Exp(-7f * dt));
            float yaw = eye.eulerAngles.y;
            bool still = game.player.IsHeld || IsTouching;
            bodyYaw = still
                ? bodyYaw + Mathf.DeltaAngle(bodyYaw, Mathf.LerpAngle(bodyYaw, yaw, 1f - Mathf.Exp(-3f * dt)))
                : yaw;
            Vector3 focus = IsTouching ? touchAt : game.can != null ? game.can.can.position : eye.position + eye.forward;
            Vector3 to = focus - eye.position;
            to.y = 0f;
            if (!still || to.sqrMagnitude < 0.04f) return;
            float facing = Quaternion.LookRotation(to).eulerAngles.y;
            bodyYaw = facing + Mathf.Clamp(Mathf.DeltaAngle(facing, bodyYaw), -45f, 45f);
        }

        // Đang phóng to thì đừng nghiêng người, kẻo thứ đang ngắm trôi khỏi khung hình.
        private static bool Zoomed { get { return Camera.main.fieldOfView < 45f; } }

        private Vector3 Shoulder(Vector3 eye, Arm arm)
        {
            return eye + Quaternion.Euler(0f, bodyYaw, 0f) * (arm.right ? sink : new Vector3(-sink.x, sink.y, sink.z));
        }

        // Tay buông: nằm dưới khung hình, từ đó đưa lên.
        private Vector3 Lowered(Vector3 eye, Arm arm)
        {
            return eye + Quaternion.Euler(0f, bodyYaw, 0f) * new Vector3(arm.right ? 0.26f : -0.26f, -0.62f, 0.10f);
        }

        private bool CanArm(Transform eye, Arm arm, float dt, bool reading)
        {
            WaterCan can = game.can;
            if (can == null || arm != onCan || arm.right && touchPose) return false;
            Vector3 bar = can.can.TransformPoint(HandleAt), way = can.can.TransformDirection(HandleWay) * thumbWay;
            Vector3 shoulder = Shoulder(eye.position, arm);
            if ((bar - shoulder).magnitude > 1.8f) { arm.near = arm.close = 0f; return false; } // bình ở xa hoặc vừa được dời chỗ
            bool reachable = (bar - shoulder).magnitude < Longest + 0.08f;
            if (can.NeedsHand && !reading && !Zoomed) game.player.LeanTo(LeanFor(Shoulder(game.player.BaseEye, arm), bar, can.IsInBarrel ? 0f : 0.48f));
            arm.wanted = can.NeedsHand && reachable && !reading;

            // Xoay quanh quai cho cẳng tay hướng về vai: xách thì tay buông thẳng, tưới thì tay đặt trên quai.
            // Tay co lại gần người thì bàn tay móc xuống, tay vươn xa thì bàn tay duỗi theo cẳng tay.
            hang = Mathf.MoveTowards(hang, can.IsInBarrel ? 3.5f : 0.45f * (1f - Mathf.InverseLerp(0.45f, 0.70f, (bar - shoulder).magnitude)), dt * 9f);
            Vector3 along = (bar - shoulder).normalized + Vector3.down * hang;
            along -= way * Vector3.Dot(along, way);
            if (along.sqrMagnitude < 0.0004f) along = -can.can.up;
            along.Normalize();
            // Cẳng tay phải ở phía trên hoặc bên hông quai; phía dưới quai là thân bình.
            float under = Vector3.Dot(along, can.can.up);
            if (under > -0.06f)
            {
                Vector3 side = along - can.can.up * under;
                side = side.sqrMagnitude > 0.0004f ? side.normalized : can.can.rotation * Vector3.left * (arm.right ? 1f : -1f);
                along = side - can.can.up * 0.06f;
            }
            Vector3 x = arm.right ? -way : way;
            Vector3 localBar = arm.Mirror(BarWay), localX = arm.right ? -localBar : localBar;
            Vector3 localZ = (Vector3.forward - BarWay.z * arm.Mirror(BarWay)).normalized;
            Quaternion turn = Quaternion.LookRotation(along.normalized, Vector3.Cross(along, x))
                * Quaternion.Inverse(Quaternion.LookRotation(localZ, Vector3.Cross(localZ, localX)));
            Vector3 at = bar - turn * arm.Mirror(BarAt);

            Advance(arm, dt);
            if (arm.near <= 0f) return false;
            // Lúc đưa tới, tay còn mở và ở phía trên quai một chút, rồi mới hạ xuống nắm lại.
            at += turn * new Vector3(0f, 0.035f, -0.015f) * (1f - arm.close);
            Place(arm, eye.position, shoulder, at, turn, 1f);
            arm.skin.SetFloat(CloseId, arm.close);
            arm.Show(true, false);
            return true;
        }

        private static void Advance(Arm arm, float dt)
        {
            if (arm.wanted)
            {
                arm.near = Mathf.MoveTowards(arm.near, 1f, dt / ReachSeconds);
                if (arm.near >= 1f) arm.close = Mathf.MoveTowards(arm.close, 1f, dt / CloseSeconds);
            }
            else
            {
                arm.close = Mathf.MoveTowards(arm.close, 0f, dt / CloseSeconds);
                if (arm.close < 0.3f) arm.near = Mathf.MoveTowards(arm.near, 0f, dt / ReachSeconds);
            }
        }

        private bool TouchArm(Transform eye, float dt)
        {
            if (!touchPose) return false;
            if (IsTouching)
            {
                touchTime += dt;
                right.near = Mathf.MoveTowards(right.near, 1f, dt / TouchReach);
                touchAt = Vector3.Lerp(touchAt, game.plantView.HeadPosition, 0.2f);
                if (!Zoomed) game.player.LeanTo(LeanFor(Shoulder(game.player.BaseEye, right), touchAt, 0.48f));
                if (touchTime > TouchReach + 0.12f && touched != null)
                {
                    Action now = touched;
                    touched = null;
                    now();
                }
                if (touchTime > TouchReach + TouchHold) touchTime = -1f;
            }
            else
            {
                right.near = Mathf.MoveTowards(right.near, 0f, dt / ReachSeconds);
                if (right.near <= 0f) { touchPose = false; return false; }
            }

            // Tay đưa ngang tầm cầu hạt, lòng bàn tay úp nghiêng vào trong, hai đầu ngón chạm mép gần nhất.
            Vector3 shoulder = Shoulder(eye.position, right), to = touchAt - shoulder;
            to.y *= 0.45f;
            to.Normalize();
            Quaternion turn = Quaternion.LookRotation(to) * Quaternion.Euler(0f, 0f, -24f);
            float nudge = 0.012f * Mathf.Clamp01((touchTime - TouchReach) / 0.12f);
            Vector3 at = touchAt - to * (HeadRadius - nudge) - turn * right.Mirror(TouchTip);
            Place(right, eye.position, shoulder, at, turn, 1f);
            right.Show(true, true);
            return true;
        }

        private const float HeadRadius = 0.027f;

        // Món đồ nằm trên lòng bàn tay ngửa. Món đồ được vẽ thu nhỏ sát mắt để không cắm vào tường, tay cũng làm y như vậy.
        private bool ItemArm(Transform eye, float dt, bool reading)
        {
            Transform item = HoldsItem ? game.home.HeldItem : null;
            if (item == null || reading) { right.near = 0f; return false; }
            game.home.FollowEye(eye);
            const float size = HomeSigns.HandScale;
            Vector3 rest = eye.position + (item.position - eye.position) / size;
            Vector3 up = item.up, fingers = item.rotation * new Vector3(-0.53f, 0f, 0.85f);
            Quaternion turn = Quaternion.LookRotation(fingers, -up);
            Vector3 at = rest - turn * right.Mirror(PalmRest);
            right.near = 1f;
            // Món đồ đi theo khung hình, nên cả cánh tay cũng tính theo hướng mắt: cúi nhìn xuống tay áo không che mất món đồ.
            view = eye.rotation;
            Place(right, eye.position, eye.position + view * new Vector3(0.20f, -0.30f, 0f), at, turn, size);
            right.near = 0f; // cất món đồ là tay hạ theo ngay
            right.skin.SetFloat(CloseId, 0f);
            right.Show(true, false);
            return true;
        }

        // ---------------------------------------------------------------- Đặt tay và ống tay áo
        private void Place(Arm arm, Vector3 eye, Vector3 shoulder, Vector3 at, Quaternion turn, float size)
        {
            float t = Mathf.SmoothStep(0f, 1f, arm.near);
            Quaternion lowered = Quaternion.Euler(30f, bodyYaw, 0f);
            arm.position = Vector3.Lerp(Lowered(eye, arm), at, t);
            arm.rotation = Quaternion.Slerp(lowered, turn, Mathf.Clamp01(t * 1.25f));

            Vector3 wrist = arm.position + arm.rotation * arm.Mirror(Wrist);
            Vector3 back = arm.rotation * arm.Mirror(WristBack);
            Vector3 elbow = Elbow(wrist, back, shoulder, arm.right);

            Vector3 mirrored = new Vector3(arm.right ? -size : size, size, size);
            foreach (Transform h in new[] { arm.hand, arm.touch })
            {
                h.SetPositionAndRotation(Shrink(eye, arm.position, size), arm.rotation);
                h.localScale = mirrored;
            }
            arm.sleeve.position = eye;
            Vector3 w = Shrink(eye, wrist, size), e = Shrink(eye, elbow, size), s = Shrink(eye, shoulder, size);
            arm.wool.SetVector(WristId, w);
            arm.wool.SetVector(ElbowId, e);
            arm.wool.SetVector(ShoulderId, s);
            // Ống tay đi tiếp về phía cổ, ra ngoài khung hình, để nhìn thẳng xuống không thấy đầu ống hở.
            Vector3 neck = eye + view * new Vector3(arm.right ? 0.04f : -0.04f, -0.19f, -0.16f);
            arm.wool.SetVector(NeckId, Shrink(eye, neck, size));
            arm.wool.SetVector(BackId, back);
            arm.wool.SetVector(UpId, arm.rotation * Vector3.up);
            arm.wool.SetFloat(SizeId, size);
        }

        private static Vector3 Shrink(Vector3 eye, Vector3 p, float size) { return eye + (p - eye) * size; }

        // Khuỷu tay: hai đoạn xương dài cố định, khuỷu chùng xuống và hơi ra ngoài. Cổ tay không gập quá 50 độ.
        private Vector3 Elbow(Vector3 wrist, Vector3 back, Vector3 shoulder, bool isRight)
        {
            float lift = game.can != null && game.can.IsTipping && !game.player.IsSeated ? 0.35f : -1f;
            Vector3 d = shoulder - wrist;
            float far = Mathf.Max(d.magnitude, 0.05f);
            Vector3 dir = d / far;
            float foot = Mathf.Clamp((Forearm * Forearm - UpperArm * UpperArm + far * far) / (2f * far), -Forearm, Forearm);
            float drop = Mathf.Sqrt(Mathf.Max(0f, Forearm * Forearm - foot * foot));
            Vector3 hint = view * new Vector3(isRight ? 0.55f : -0.55f, lift, 0f);
            hint -= dir * Vector3.Dot(hint, dir);
            Vector3 to = (dir * foot + hint.normalized * drop).normalized;
            to = Vector3.RotateTowards(back, to, 50f * Mathf.Deg2Rad, 0f);
            return wrist + to * Forearm;
        }

        // Với không tới thì nghiêng người trước, còn thiếu thì khom xuống.
        private Vector3 LeanFor(Vector3 shoulder, Vector3 point, float over)
        {
            bool seated = game.player.IsSeated;
            Vector3 v = point - shoulder, flat = new Vector3(v.x, 0f, v.z);
            float across = flat.magnitude, most = seated ? 0.42f : 0.50f;
            float lean = Mathf.Clamp(across - over, 0f, most);
            float left = Mathf.Max(0f, across - lean);
            float tall = Mathf.Sqrt(Mathf.Max(0.02f, Comfort * Comfort - left * left));
            float drop = Mathf.Clamp(-v.y - tall, 0f, seated ? 0.16f : 0.80f);
            return (across > 0.01f ? flat / across * lean : Vector3.zero) + Vector3.down * drop;
        }
    }
}
