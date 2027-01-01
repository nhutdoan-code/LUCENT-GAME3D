using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Xoay nhìn 360 độ. Vị trí do PlayerWalk quyết định.
    /// Khi ngồi: giữ chuột rồi kéo để nhìn quanh, R đặt lại, F ngắm gần cây. Khi đi bộ: rê chuột là nhìn.
    /// Lăn chuột: phóng to.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class FreeLookCamera : MonoBehaviour
    {
        [Header("Hướng nhìn ban đầu (độ)")]
        [SerializeField] private float startYaw = 0f;
        [SerializeField] private float startPitch = 12f;

        [Header("Xoay")]
        [SerializeField] private float sensitivity = 3f;
        [SerializeField] private float smoothing = 14f;
        [SerializeField] private float walkSensitivity = 1.8f;
        [SerializeField] private float walkSmoothing = 28f;
        [SerializeField] private float minPitch = -60f;
        [SerializeField] private float maxPitch = 75f;

        [Header("Phóng to (góc nhìn, độ)")]
        [SerializeField] private float normalFov = 60f;
        [SerializeField] private float closestFov = 25f;
        [SerializeField] private float zoomSpeed = 30f;
        [SerializeField] private float focusFov = 6f;

        private Camera cam;
        private float targetYaw, targetPitch, targetFov;
        private float yaw, pitch;
        private bool focused, freeLook;
        private float movedAt = -9f;

        public float Yaw { get { return yaw; } }
        public Quaternion Rotation { get { return Quaternion.Euler(pitch, yaw, 0f); } }

        private void Awake()
        {
            cam = GetComponent<Camera>();
            ResetView();
            yaw = targetYaw;
            pitch = targetPitch;
            cam.fieldOfView = targetFov;
            transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.R) && !freeLook) ResetView();

            bool turning = freeLook
                ? Cursor.lockState == CursorLockMode.Locked
                : Input.GetMouseButton(0) || Input.GetMouseButton(1);
            if (turning)
            {
                // Khi đang phóng to thì xoay chậm lại cho dễ ngắm.
                float zoomFactor = cam.fieldOfView / normalFov * (freeLook ? walkSensitivity / sensitivity : 1f);
                if (Mathf.Abs(Input.GetAxisRaw("Mouse X")) + Mathf.Abs(Input.GetAxisRaw("Mouse Y")) > 0.02f) movedAt = Time.unscaledTime;
                targetYaw += Input.GetAxisRaw("Mouse X") * sensitivity * zoomFactor;
                targetPitch -= Input.GetAxisRaw("Mouse Y") * sensitivity * zoomFactor;
                targetPitch = Mathf.Clamp(targetPitch, minPitch, maxPitch);
            }

            targetFov -= Input.GetAxisRaw("Mouse ScrollWheel") * zoomSpeed;
            targetFov = Mathf.Clamp(targetFov, Mathf.Min(closestFov, focusFov), normalFov);

            float t = 1f - Mathf.Exp(-(freeLook ? walkSmoothing : smoothing) * Time.unscaledDeltaTime);
            yaw = Mathf.Lerp(yaw, targetYaw, t);
            pitch = Mathf.Lerp(pitch, targetPitch, t);
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, targetFov, t);
            transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
        }

        /// <summary>Mắt tự liếc theo việc tay đang làm, chỉ vừa đủ để thấy nó. Người chơi rê chuột thì thôi ngay.</summary>
        public void Glance(Vector3 point, float within)
        {
            if (focused || cam.fieldOfView < 45f || Time.unscaledTime - movedAt < 0.6f) return;
            Vector3 to = point - transform.position;
            float away = Vector3.Angle(transform.forward, to);
            if (away <= within || to.sqrMagnitude < 0.01f) return;
            float step = (1f - within / away) * (1f - Mathf.Exp(-3.5f * Mathf.Min(Time.unscaledDeltaTime, 0.05f)));
            Vector3 angles = Quaternion.LookRotation(to).eulerAngles;
            // Vật ở ngay dưới chân thì chỉ cúi xuống, không xoay ngang, kẻo hình quay vòng.
            float flat = new Vector2(to.x, to.z).magnitude;
            targetYaw += Mathf.DeltaAngle(targetYaw, angles.y) * step * Mathf.Clamp01(flat * 2.5f - 0.5f);
            targetPitch = Mathf.Clamp(targetPitch + Mathf.DeltaAngle(targetPitch, Mathf.DeltaAngle(0f, angles.x)) * step, minPitch, maxPitch);
        }

        /// <summary>Tay sắp làm việc thì thôi phóng to: có thấy rộng thì người mới cúi và với tới được. Đang ngắm gần cây bằng phím F thì giữ nguyên.</summary>
        public void Widen() { if (!focused) targetFov = normalFov; }

        /// <summary>Quay ngay sang một hướng, giữ độ ngẩng cúi.</summary>
        public void TurnTo(float newYaw)
        {
            yaw = targetYaw = newYaw;
            transform.rotation = Rotation;
        }

        /// <param name="on">true khi đi bộ, false khi ngồi xuống cạnh cây.</param>
        public void SetFreeLook(bool on)
        {
            freeLook = on;
            if (!on)
            {
                ResetView();
                return;
            }
            focused = false;
            targetPitch = 4f;
            targetFov = normalFov;
        }

        /// <summary>Lần đầu: nhìn thẳng vào một điểm và phóng to. Lần sau: trở về góc nhìn thường.</summary>
        public void ToggleFocus(Vector3 worldPoint)
        {
            if (focused)
            {
                ResetView();
                return;
            }

            Vector3 angles = Quaternion.LookRotation(worldPoint - transform.position).eulerAngles;
            targetYaw = yaw + Mathf.DeltaAngle(yaw, angles.y);
            targetPitch = Mathf.Clamp(Mathf.DeltaAngle(0f, angles.x), minPitch, maxPitch);
            targetFov = focusFov;
            focused = true;
        }

        private void ResetView()
        {
            focused = false;
            // Quay về hướng ban đầu theo đường ngắn nhất, không quay nhiều vòng.
            targetYaw = yaw + Mathf.DeltaAngle(yaw, startYaw);
            targetPitch = startPitch;
            targetFov = normalFov;
        }
    }
}
