using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 4: mưa, thùng hứng nước, máng gỗ và bình tưới. Menu: Lucent > M5.8. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5RainSetup
    {
        private const string RootName = "MuaVaNuoc";
        private const string Folder = "Assets/Lucent/Art/Environment/";

        [MenuItem("Lucent/M5.8 - Mưa, thùng hứng nước và bình tưới")]
        public static void Build()
        {
            if (EditorApplication.isPlaying) { Warn("Hãy tắt Play trước."); return; }

            var scene = EditorSceneManager.GetActiveScene();
            GameController game = Object.FindObjectOfType<GameController>();
            if (scene.name != "Garden" || game == null || game.player == null)
            {
                Warn("Hãy mở scene Garden và chạy menu M5.1 trước.");
                return;
            }

            M5HomeSetup.Build();
            if (game.home == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            RainSky rain = root.gameObject.AddComponent<RainSky>();
            WaterCan can = root.gameObject.AddComponent<WaterCan>();
            rain.game = can.game = game;

            bool ok = true;
            Transform barrel = Add(root, "ThungNuoc", "rain_barrel", true, ref ok);
            if (barrel != null) barrel.localPosition = new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ);
            Add(root, "MangNuoc", "rain_gutter", true, ref ok);
            rain.barrelWater = Add(root, "MatNuocThung", "rain_barrel_water", false, ref ok);
            Transform stream = Add(root, "NuocMang", "rain_gutter_stream", false, ref ok);
            can.can = Add(root, "BinhTuoi", "rain_can", true, ref ok);
            Transform spill = Add(root, "NuocTran", "rain_overflow", false, ref ok);
            Transform pour = Add(root, "TiaTuoi", "rain_can_stream", false, ref ok);
            if (stream != null)
            {
                stream.localPosition = new Vector3(RainWater.LipX, RainWater.LipY, RainWater.LipZ);
                rain.gutterStream = stream.GetComponent<MeshRenderer>();
            }
            if (spill != null)
            {
                spill.localPosition = new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ);
                rain.overflow = spill.GetComponent<MeshRenderer>();
            }
            if (pour != null) can.stream = pour.GetComponent<MeshRenderer>();
            if (can.can != null) can.can.localPosition = new Vector3(RainSpots.CanX, 0f, RainSpots.CanZ);

            rain.fallMaterial = GetMaterial("Lucent/RainFall", "M_RainFall", ref ok);
            rain.dropMaterial = GetMaterial("Lucent/Drops", "M_Drops", ref ok);
            rain.splashMaterial = GetMaterial("Lucent/RainSplash", "M_RainSplash", ref ok);
            if (rain.dropMaterial != null) rain.dropMaterial.enableInstancing = true;
            AssetDatabase.DeleteAsset(Folder + "M_Splash.mat"); // vòng nước vẽ sẵn của bản trước
            AssetDatabase.DeleteAsset("Assets/Lucent/Art/Shaders/LucentSplash.shader");
            rain.rainSound = Clip("A_Rain", ref ok);
            rain.roofSound = Clip("A_RainRoof", ref ok);
            rain.pourSound = can.pourSound = Clip("A_Pour", ref ok);

            game.rain = ok ? rain : null;
            game.can = ok ? can : null;
            if (!ok) Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.8: đã dựng mưa, thùng hứng nước và bình tưới.");
            else Warn("Thiếu file của phần mưa. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static Transform Add(Transform root, string name, string file, bool shadow, ref bool ok)
        {
            Transform t = M4HouseSetup.AddModel(root, name, file, shadow);
            ok &= t != null;
            return t;
        }

        private static Material GetMaterial(string shaderName, string name, ref bool ok)
        {
            Shader shader = Shader.Find(shaderName);
            if (shader == null) { Debug.LogError("Lucent: thiếu shader " + shaderName); ok = false; return null; }
            Material m = AssetDatabase.LoadAssetAtPath<Material>(Folder + name + ".mat");
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, Folder + name + ".mat");
            }
            m.shader = shader;
            EditorUtility.SetDirty(m);
            return m;
        }

        private static AudioClip Clip(string name, ref bool ok)
        {
            string path = "Assets/Lucent/Audio/" + name + ".wav";
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (clip == null) { Debug.LogError("Lucent: thiếu " + path); ok = false; }
            return clip;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
