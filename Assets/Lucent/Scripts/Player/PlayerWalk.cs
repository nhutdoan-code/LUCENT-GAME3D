using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Người chơi góc nhìn thứ nhất: ngồi ngắm cây hoặc đứng dậy đi dạo.
    /// WASD: đi. Giữ Shift: chạy. Chuột: nhìn. E: ngồi xuống cạnh cây hoặc đứng dậy.
    /// </summary>
    [RequireComponent(typeof(FreeLookCamera))]
    public class PlayerWalk : MonoBehaviour
    {
        private const float StandingEye = 1.62f;
        private const float SitDistance = 2.3f;
        private const float SitSeconds = 1.15f;

        [Header("Chỗ ngồi: vị trí mắt")]
        public Vector3 seat = new Vector3(0f, 0.95f, 0f);

        private FreeLookCamera look;
        private WalkMotion motion;
        private float x, z, ground;
        private Vector3 moveFrom;
        private float moving = 1f; // 0..1 khi đang ngồi xuống hoặc đứng lên
        private bool reading;
        private Vector3 lean, leanTo, leanSpeed; // người nghiêng tới hoặc khom xuống khi tay với một vật
        private int leanFrame = -9, heldFrame = -9, stepFrame = -9;
        private Vector3 stepTo;
        private int claimFrame = -9;

        public WalkMap Map { get; private set; }
        public FreeLookCamera Look { get { return look; } }
        public bool IsSeated { get; private set; }
        public bool HasStoodUp { get; private set; }

        /// <summary>Đang đi nhanh chừng nào, m/s.</summary>
        public float Speed { get; private set; }
        public bool IsAtLockedGate { get { return !IsSeated && !Map.IsUnlocked(WalkArea.Meadow) && WalkMap.IsAtGate(x, z); } }
        public bool IsAtMist { get { return !IsSeated && WalkMap.IsAtMist(x, z); } }

        public bool IsAtGladeEnd { get { return !IsSeated && WalkMap.IsAtGladeEnd(x, z); } }

        /// <summary>Mắt ở đâu nếu người không nghiêng, không khom.</summary>
        public Vector3 BaseEye { get { return transform.position - lean; } }

        /// <summary>Đang nghiêng tới, khom xuống chừng nào.</summary>
        public Vector3 Leaning { get { return lean; } }

        /// <summary>Đã đứng hẳn dậy hoặc ngồi hẳn xuống.</summary>
        public bool IsSettled { get { return moving >= 1f; } }

        /// <summary>Đang bận tay nên đứng yên tại chỗ, vẫn nhìn quanh được.</summary>
        public bool IsHeld { get { return Time.frameCount - heldFrame <= 1; } }

        /// <summary>Gọi mỗi khung hình khi tay đang với một vật. Thôi gọi thì người tự thẳng lại.</summary>
        public void LeanTo(Vector3 offset) { leanTo = offset; leanFrame = Time.frameCount; }

        /// <summary>Đang chỉ vào một món đồ dưới đất: phím E là để nhặt nó, không phải để ngồi xuống.</summary>
        public void ClaimE() { claimFrame = Time.frameCount; }

        /// <summary>Gọi mỗi khung hình trong lúc bận tay.</summary>
        public void Hold() { heldFrame = Time.frameCount; }

        /// <summary>Bước lại gần một điểm. Gọi mỗi khung hình.</summary>
        /// <returns>true khi đã đủ gần.</returns>
        public bool StepCloser(Vector3 point, float within)
        {
            if (IsSeated) return moving >= 1f;
            Vector3 to = new Vector3(point.x - x, 0f, point.z - z);
            if (moving >= 1f && to.magnitude <= within) return true;
            stepTo = to.normalized;
            stepFrame = Time.frameCount;
            return false;
        }

        /// <summary>Bước tới hoặc lùi ra để cách một điểm trong khoảng vừa tầm tay. Gọi mỗi khung hình.</summary>
        public void StepRing(Vector3 point, float from, float to)
        {
            if (IsSeated || moving < 1f) return;
            Vector3 v = new Vector3(point.x - x, 0f, point.z - z);
            float d = v.magnitude;
            if (d >= from && d <= to || d < 0.05f) return;
            stepTo = v / d * (d > to ? 0.7f : -0.7f);
            stepFrame = Time.frameCount;
        }

        /// <summary>Đủ gần để tưới, thả hạt hoặc ngồi xuống.</summary>
        public bool IsNearPlant
        {
            get { return IsSeated || (PlantBed.Distance(x, z) < SitDistance && ground < 0.2f); }
        }

        /// <summary>Đang đi dạo, không ở quanh ụ đất.</summary>
        public bool IsAwayFromPlant { get { return !IsSeated && PlantBed.Distance(x, z) > 5f; } }

        /// <summary>Đã ra khỏi cổng vườn.</summary>
        public bool IsOutsideGate { get { return !IsSeated && z > 10f; } }

        private void Awake()
        {
            GetComponent<Camera>().nearClipPlane = 0.05f; // đứng sát thân cây hay vách nhà không nhìn xuyên vào trong
            look = GetComponent<FreeLookCamera>();
            Map = new WalkMap();
            motion = new WalkMotion(System.Environment.TickCount);
            IsSeated = true;
            transform.position = seat;
        }

        private void Update()
        {
            if (reading) return;
            if (Input.GetKeyDown(KeyCode.E) && moving >= 1f && !IsHeld && Time.frameCount - claimFrame > 1)
            {
                if (IsSeated) StandUp();
                else if (IsNearPlant) SitDown();
            }

            // Esc trả lại con trỏ chuột, bấm vào màn hình để đi tiếp.
            if (!IsSeated && Input.GetMouseButtonDown(0)) SetCursorLocked(true);
            if (Input.GetKeyDown(KeyCode.Escape)) SetCursorLocked(false);
        }

        // Chạy sau khi camera đã xoay, để bước đi theo đúng hướng nhìn mới nhất.
        private void LateUpdate()
        {
            // Tua nhanh thời gian không làm người chơi đi nhanh hơn. Chặn khung hình quá dài để không nhảy xa.
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (dt > 0f) lean = Vector3.SmoothDamp(lean, Time.frameCount - leanFrame <= 1 ? leanTo : Vector3.zero, ref leanSpeed, 0.24f, 1.6f, dt);

            if (moving < 1f)
            {
                Speed = 0f;
                moving = Mathf.Min(1f, moving + dt / SitSeconds);
                float t = moving * moving * (3f - 2f * moving);
                Vector3 to = IsSeated ? seat : new Vector3(x, ground + StandingEye, z);
                Vector3 p = Vector3.Lerp(moveFrom, to, t);
                // Người hơi chúi tới lúc đứng lên hoặc ngồi xuống.
                p.y -= 0.035f * Mathf.Sin(Mathf.PI * t);
                transform.position = p + lean;
                return;
            }

            if (IsSeated)
            {
                Speed = 0f;
                motion.Advance(dt, 0f);
                transform.position = seat + Vector3.up * motion.OffsetY + lean;
                return;
            }

            bool active = Cursor.lockState == CursorLockMode.Locked && !IsHeld;
            motion.Steer(dt, active ? Axis(KeyCode.W, KeyCode.S) : 0f, active ? Axis(KeyCode.D, KeyCode.A) : 0f, look.Yaw,
                Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift));

            float oldX = x, oldZ = z;
            bool stepping = Time.frameCount - stepFrame <= 1;
            Map.Move(ref x, ref z, (motion.VelocityX + (stepping ? stepTo.x * 1.25f : 0f)) * dt, (motion.VelocityZ + (stepping ? stepTo.z * 1.25f : 0f)) * dt);
            float moved = Mathf.Sqrt((x - oldX) * (x - oldX) + (z - oldZ) * (z - oldZ));
            motion.Advance(dt, moved);
            if (dt > 0f) Speed = Mathf.Lerp(Speed, moved / dt, 0.25f);

            // Lên xuống bậc thang trong khoảng một phần tư giây, vừa đủ thấy từng bậc.
            ground = Mathf.Lerp(ground, WalkMap.HeightAt(x, z), 1f - Mathf.Exp(-dt / 0.09f));

            Vector3 right = Quaternion.Euler(0f, look.Yaw, 0f) * Vector3.right;
            transform.position = new Vector3(x, ground + StandingEye + motion.OffsetY, z) + right * motion.OffsetSide + lean;
            transform.rotation = look.Rotation * Quaternion.Euler(motion.Pitch, 0f, motion.Roll);
        }

        /// <summary>Đang đọc sổ: đứng yên, trả con trỏ chuột, không xoay nhìn.</summary>
        public void SetReading(bool on)
        {
            reading = on;
            look.enabled = !on;
            SetCursorLocked(!on && !IsSeated);
        }

        /// <summary>Đưa người chơi sang chỗ khác. Chỉ gọi khi màn hình đang bị sương che kín.</summary>
        public void MoveTo(float newX, float newZ, float yaw)
        {
            x = newX;
            z = newZ;
            ground = WalkMap.HeightAt(x, z);
            look.TurnTo(yaw);
        }

        /// <summary>Chơi lại từ đầu khi đang ở ngoài cổng thì đưa về chỗ ngồi.</summary>
        public void ReturnToGardenIfOutside()
        {
            if (IsSeated || Map.CanStand(x, z)) return;
            SitDown();
        }

        private void StandUp()
        {
            IsSeated = false;
            HasStoodUp = true;
            x = seat.x;
            z = seat.z;
            ground = WalkMap.HeightAt(x, z);
            BeginMove();
            look.SetFreeLook(true);
            SetCursorLocked(true);
        }

        private void SitDown()
        {
            IsSeated = true;
            BeginMove();
            look.SetFreeLook(false);
            SetCursorLocked(false);
        }

        private void BeginMove()
        {
            motion.Stop();
            moveFrom = transform.position;
            moving = 0f;
        }

        private void OnDisable() { SetCursorLocked(false); }

        private static float Axis(KeyCode plus, KeyCode minus)
        {
            return (Input.GetKey(plus) ? 1f : 0f) - (Input.GetKey(minus) ? 1f : 0f);
        }

        private static void SetCursorLocked(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }
    }
}
