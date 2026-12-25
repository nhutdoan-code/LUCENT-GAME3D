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
            ApplyQuality();

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("Lucent M4.1: đã gắn bầu trời, sương xa và bóng đổ mềm.");
        }

        /// <summary>
        /// Chất lượng hình của URP. Bóng nét nhất trong 3 m quanh người chơi, xa 38 m thì hết.
        /// Tắt SSAO: nó bắt cả khu rừng vẽ thêm một lượt mà cỏ và lá không dùng tới.
        /// </summary>
        public static void ApplyQuality()
        {
            RenderPipelineAsset pipeline = GraphicsSettings.currentRenderPipeline;
            if (pipeline == null) { Debug.LogWarning("Lucent không tìm thấy cấu hình URP, bỏ qua phần chất lượng hình."); return; }

            SerializedObject so = new SerializedObject(pipeline);
            Set(so, "m_MainLightShadowmapResolution", 4096);
            Set(so, "m_ShadowCascadeCount", 3);
            Set(so, "m_SoftShadowQuality", 1); // mức nhẹ: tán lá dày nên phải lọc bóng rất nhiều lần
            Set(so, "m_MSAA", 4);
            SerializedProperty distance = so.FindProperty("m_ShadowDistance");
            if (distance != null) distance.floatValue = 38f;
            SerializedProperty split = so.FindProperty("m_Cascade3Split");
            if (split != null) split.vector2Value = new Vector2(0.08f, 0.30f);
            SerializedProperty soft = so.FindProperty("m_SoftShadowsSupported");
            if (soft != null) soft.boolValue = true;
            SetOff(so, "m_RequireDepthTexture");
            SetOff(so, "m_RequireOpaqueTexture");
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(pipeline);
            DisableAmbientOcclusion(so.FindProperty("m_RendererDataList"));
        }

        private static void DisableAmbientOcclusion(SerializedProperty renderers)
        {
            if (renderers == null) return;
            for (int i = 0; i < renderers.arraySize; i++)
            {
                Object data = renderers.GetArrayElementAtIndex(i).objectReferenceValue;
                if (data == null) continue;
                SerializedProperty features = new SerializedObject(data).FindProperty("m_RendererFeatures");
                if (features == null) continue;
                for (int k = 0; k < features.arraySize; k++)
                {
                    Object feature = features.GetArrayElementAtIndex(k).objectReferenceValue;
                    if (feature == null || feature.GetType().Name != "ScreenSpaceAmbientOcclusion") continue;
                    SerializedObject f = new SerializedObject(feature);
                    SetOff(f, "m_Active");
                    f.ApplyModifiedProperties();
                    EditorUtility.SetDirty(feature);
                    EditorUtility.SetDirty(data);
                    Debug.Log("Lucent: đã tắt SSAO trong " + data.name);
                }
            }
        }

        private static void SetOff(SerializedObject so, string name)
        {
            SerializedProperty p = so.FindProperty(name);
            if (p != null) p.boolValue = false;
        }

        private static void Set(SerializedObject so, string name, int value)
        {
            SerializedProperty p = so.FindProperty(name);
            if (p != null) p.intValue = value;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
