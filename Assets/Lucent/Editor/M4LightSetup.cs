using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>M4 bước 1: bầu trời, sương xa và chất lượng bóng đổ. Menu: Lucent > M4.1.</summary>
    public static class M4LightSetup
    {
        private const string SkyPath = "Assets/Lucent/Art/M_Sky.mat";

        [MenuItem("Lucent/M4.1 - Ánh sáng và bầu trời")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            DayCycle day = Object.FindObjectOfType<DayCycle>();
            if (scene.name != "Garden" || day == null || day.sun == null) { Warn("Hãy mở scene Garden và chạy menu M2 trước."); return; }

            Shader shader = Shader.Find("Lucent/Sky");
            if (shader == null) { Warn("Không tìm thấy shader Lucent/Sky."); return; }
            Material sky = AssetDatabase.LoadAssetAtPath<Material>(SkyPath);
            if (sky == null)
            {
                sky = new Material(shader);
                AssetDatabase.CreateAsset(sky, SkyPath);
            }

            day.skyMaterial = sky;
            EditorUtility.SetDirty(day);

            RenderSettings.skybox = sky;
            RenderSettings.sun = day.sun;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = 0.0065f;
            RenderSettings.fogColor = new Color(0.72f, 0.83f, 0.91f);

            day.sun.shadows = LightShadows.Soft;
            EditorUtility.SetDirty(day.sun);
            ImproveShadows();

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.1: đã gắn bầu trời, sương xa và bóng đổ mềm.");
        }

        // Khu vườn nhỏ nên dồn độ nét của bóng vào 45 m gần nhất.
        private static void ImproveShadows()
        {
            RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
            if (pipeline == null) { Debug.LogWarning("Lucent M4.1: không tìm thấy cấu hình URP, bỏ qua phần bóng đổ."); return; }

            SerializedObject so = new SerializedObject(pipeline);
            Set(so, "m_MainLightShadowmapResolution", 4096);
            Set(so, "m_ShadowCascadeCount", 4);
            Set(so, "m_MSAA", 4);
            SerializedProperty distance = so.FindProperty("m_ShadowDistance");
            if (distance != null) distance.floatValue = 45f;
            SerializedProperty soft = so.FindProperty("m_SoftShadowsSupported");
            if (soft != null) soft.boolValue = true;
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(pipeline);
        }

        private static void Set(SerializedObject so, string name, int value)
        {
            SerializedProperty p = so.FindProperty(name);
            if (p != null) p.intValue = value;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
