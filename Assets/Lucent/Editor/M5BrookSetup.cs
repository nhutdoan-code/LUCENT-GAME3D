using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 5: dòng suối nhỏ chảy qua sân sau một đêm mưa lớn. Menu: Lucent > M5.9. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5BrookSetup
    {
        private const string RootName = "SuoiTrongSan";
        private const string Folder = "Assets/Lucent/Art/Environment/";
        private const string Meadow = "Assets/Lucent/Art/Ground/M_Meadow.mat";
        private const string BrookSound = "Assets/Lucent/Audio/A_Brook.wav";

        [MenuItem("Lucent/M5.9 - Dòng suối qua sân")]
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

            M5RainSetup.Build();
            if (game.rain == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);
            Transform root = new GameObject(RootName).transform;
            YardBrook brook = root.gameObject.AddComponent<YardBrook>();
            brook.game = game;

            bool ok = true;
            Transform parts = M5ChapterOneSetup.Child(root, "LongSuoi", Vector3.zero, 0f);
            brook.parts = parts.gameObject;
            Transform bed = Add(parts, "Long", "brook_bed", ref ok, true);
            Transform rocks = Add(parts, "DaTang", "brook_rocks", ref ok, true);
            Transform pebbles = Add(parts, "DaCuoi", "brook_pebbles", ref ok);
            AssetDatabase.DeleteAsset(Folder + "brook_stones.asset"); // đá của bản trước
            Add(parts, "CayVenBo", "brook_plants", ref ok);
            Add(parts, "DauChan", "brook_tracks", ref ok);
            brook.water = Add(root, "MatNuoc", "brook_water", ref ok);

            // Gờ nước dồn trước đá và giọt bắn: nằm dưới mặt nước để cùng dâng hạ.
            Transform pillow = brook.water == null ? null : Add(brook.water, "GoNuocQuanhDa", "brook_pillow", ref ok);
            Transform spray = brook.water == null ? null : Add(brook.water, "GiotBan", "brook_spray", ref ok);
            Shader sprayShader = Shader.Find("Lucent/Spray");
            if (sprayShader == null) { Debug.LogError("Lucent: thiếu shader Lucent/Spray"); ok = false; }

            Material meadow = AssetDatabase.LoadAssetAtPath<Material>(Meadow);
            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(BrookSound);
            if (meadow == null) { Debug.LogError("Lucent: thiếu " + Meadow); ok = false; }
            if (clip == null) { Debug.LogError("Lucent: thiếu " + BrookSound); ok = false; }
            if (ok)
            {
                // Lòng suối dùng đúng vật liệu của mặt cỏ, nên bờ và sân liền nhau không thấy đường ranh.
                Material soil = Copy(meadow, "M_BrookBed");
                soil.SetFloat("_BrookBed", 1f);
                ok &= SurfaceTextures.Assign(soil, "T_Gravel", "_GravelTex", "_GravelNormal");
                bed.GetComponent<MeshRenderer>().sharedMaterial = soil;
                // Đá suối có ảnh riêng: hạt khoáng li ti, mặt mài nhẵn, không có vết nứt như đá trên rừng.
                Material stone = Copy(rocks.GetComponent<MeshRenderer>().sharedMaterial, "M_RiverStone");
                ok &= SurfaceTextures.Assign(stone, "T_RiverStone");
                stone.SetFloat("_Triplanar", 1f);
                stone.SetFloat("_Tiling", 2.6f);
                stone.SetFloat("_NormalStrength", 0.8f);
                stone.SetFloat("_Smoothness", 0.20f);
                stone.SetFloat("_InBrook", 1f);
                rocks.GetComponent<MeshRenderer>().sharedMaterial = stone;
                pebbles.GetComponent<MeshRenderer>().sharedMaterial = stone;
                MeshRenderer surface = brook.water.GetComponent<MeshRenderer>();
                Material water = Copy(surface.sharedMaterial, "M_BrookWater");
                water.SetFloat("_Brook", 1f);
                water.SetFloat("_Wave", 1.3f);
                ok &= FlowMap(water, "T_BrookFlow", "_FlowTex") & FlowMap(water, "T_BrookWake", "_WakeTex");
                surface.sharedMaterial = water;
                Material pile = Copy(water, "M_BrookPillow");
                pile.SetFloat("_Pillow", 1f);
                pile.renderQueue = water.renderQueue + 1; // vẽ đè lên mặt suối
                pillow.GetComponent<MeshRenderer>().sharedMaterial = pile;
                Material drops = Copy(new Material(sprayShader), "M_BrookSpray");
                spray.GetComponent<MeshRenderer>().sharedMaterial = drops;

                AudioSource sound = M5ChapterOneSetup.Child(root, "TiengSuoiNho", new Vector3(4f, 0f, 0f), 0f).gameObject.AddComponent<AudioSource>();
                sound.clip = clip;
                sound.loop = true;
                sound.playOnAwake = false;
                sound.spatialBlend = 1f;
                sound.spread = 60f;
                sound.volume = 0f;
                sound.rolloffMode = AudioRolloffMode.Linear;
                sound.minDistance = 1.2f;
                sound.maxDistance = 14f;
                brook.sound = sound;
                parts.gameObject.SetActive(false);
                brook.water.gameObject.SetActive(false);
            }

            game.brook = ok ? brook : null;
            if (!ok) Object.DestroyImmediate(root.gameObject);
            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.9: đã dựng dòng suối qua sân. Bấm Play rồi nhấn F6 để xem ngay.");
            else Warn("Thiếu file của phần dòng suối. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static Transform Add(Transform root, string name, string file, ref bool ok, bool shadow = false)
        {
            Transform t = M4HouseSetup.AddModel(root, name, file, shadow);
            ok &= t != null;
            return t;
        }

        // Ảnh dòng chảy là số liệu chứ không phải màu: không nén, không đổi cỡ, không chỉnh gamma.
        private static bool FlowMap(Material material, string name, string slot)
        {
            string path = "Assets/Lucent/Art/Textures/" + name + ".png";
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) { Debug.LogError("Lucent: thiếu ảnh " + path); return false; }
            if (importer.sRGBTexture || importer.npotScale != TextureImporterNPOTScale.None || importer.mipmapEnabled)
            {
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = false;
                importer.alphaSource = TextureImporterAlphaSource.FromInput;
                importer.alphaIsTransparency = false;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.mipmapEnabled = false;
                importer.maxTextureSize = 4096;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.SaveAndReimport();
            }
            material.SetTexture(slot, AssetDatabase.LoadAssetAtPath<Texture2D>(path));
            return true;
        }

        private static Material Copy(Material source, string name)
        {
            Material m = AssetDatabase.LoadAssetAtPath<Material>(Folder + name + ".mat");
            if (m == null)
            {
                m = new Material(source);
                AssetDatabase.CreateAsset(m, Folder + name + ".mat");
            }
            m.shader = source.shader;
            m.CopyPropertiesFromMaterial(source);
            EditorUtility.SetDirty(m);
            return m;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
