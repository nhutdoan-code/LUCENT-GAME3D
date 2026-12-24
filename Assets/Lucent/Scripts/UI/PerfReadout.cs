using UnityEngine;

namespace Lucent
{
    /// <summary>Bảng đo tốc độ. F3: bật hoặc tắt. Cho biết card đồ họa nào đang chạy và phần nào chậm.</summary>
    public class PerfReadout : MonoBehaviour
    {
        private const float RefreshSeconds = 1f;

        private readonly FrameTiming[] timing = new FrameTiming[1];
        private bool visible;
        private int frames;
        private float elapsed, slowest;
        private double cpu, gpu;
        private int timed;
        private string text = "Đang đo...";

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.F3)) visible = !visible;
            if (!visible) return;

            FrameTimingManager.CaptureFrameTimings();
            if (FrameTimingManager.GetLatestTimings(1, timing) > 0)
            {
                cpu += timing[0].cpuFrameTime;
                gpu += timing[0].gpuFrameTime;
                timed++;
            }
            frames++;
            elapsed += Time.unscaledDeltaTime;
            slowest = Mathf.Max(slowest, Time.unscaledDeltaTime);
            if (elapsed < RefreshSeconds) return;

            text = (frames / elapsed).ToString("0") + " FPS, khung hình chậm nhất " + (slowest * 1000f).ToString("0") + " ms\n"
                 + (timed > 0 && gpu > 0
                     ? "CPU " + (cpu / timed).ToString("0.0") + " ms, GPU " + (gpu / timed).ToString("0.0") + " ms\n"
                     : "CPU, GPU: máy không cho đo riêng\n")
                 + SystemInfo.graphicsDeviceName + " (" + SystemInfo.graphicsMemorySize + " MB)\n"
                 + Screen.width + " x " + Screen.height;
            frames = timed = 0;
            elapsed = slowest = 0f;
            cpu = gpu = 0;
        }

        private void OnGUI()
        {
            if (!visible) return;
            float scale = Mathf.Max(1f, Screen.height / 720f);
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            GUI.Box(new Rect(Screen.width / scale - 376f, 16f, 360f, 84f), "");
            GUI.Label(new Rect(Screen.width / scale - 366f, 22f, 344f, 76f), text);
        }
    }
}
