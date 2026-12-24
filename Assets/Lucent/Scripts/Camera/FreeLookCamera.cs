using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Camera đứng tại chỗ, xoay nhìn 360 độ.
    /// Giữ chuột trái hoặc phải rồi kéo: nhìn quanh. Lăn chuột: phóng to. R: đặt lại. F: ngắm gần cây.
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
        private bool focused;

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
            if (Input.GetKeyDown(KeyCode.R)) ResetView();

            if (Input.GetMouseButton(0) || Input.GetMouseButton(1))
            {
                // Khi đang phóng to thì xoay chậm lại cho dễ ngắm.
                float zoomFactor = cam.fieldOfView / normalFov;
                targetYaw += Input.GetAxisRaw("Mouse X") * sensitivity * zoomFactor;
                targetPitch -= Input.GetAxisRaw("Mouse Y") * sensitivity * zoomFactor;
                targetPitch = Mathf.Clamp(targetPitch, minPitch, maxPitch);
            }

            targetFov -= Input.GetAxisRaw("Mouse ScrollWheel") * zoomSpeed;
            targetFov = Mathf.Clamp(targetFov, Mathf.Min(closestFov, focusFov), normalFov);

            float t = 1f - Mathf.Exp(-smoothing * Time.unscaledDeltaTime);
            yaw = Mathf.Lerp(yaw, targetYaw, t);
            pitch = Mathf.Lerp(pitch, targetPitch, t);
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, targetFov, t);
            transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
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
