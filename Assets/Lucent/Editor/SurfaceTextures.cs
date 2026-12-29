using UnityEditor;
using UnityEngine;

namespace Lucent.EditorTools
{
    /// <summary>Đặt đúng chế độ nhập cho ảnh bề mặt trong Art/Textures và gắn vào vật liệu.</summary>
    public static class SurfaceTextures
    {
        private const string Folder = "Assets/Lucent/Art/Textures/";

        public static bool Assign(Material material, string name)
        {
            return Assign(material, name, "_MainTex", "_NormalTex");
        }

        public static bool Assign(Material material, string name, string colorSlot, string normalSlot)
        {
            Texture2D color = Load(name, false);
            Texture2D normal = Load(name + "_N", true);
            if (color == null || normal == null) return false;
            material.SetTexture(colorSlot, color);
            material.SetTexture(normalSlot, normal);
            return true;
        }

        private static Texture2D Load(string name, bool isNormal)
        {
            string path = Folder + name + ".png";
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) { Debug.LogError("Lucent: thiếu ảnh " + path); return null; }

            bool foliage = name.StartsWith("T_Foliage"), decal = name.StartsWith("T_Track");
            int size = name.StartsWith("T_FoliageCrops") ? 4096 : 2048; // lá trong luống được nhìn sát mặt
            TextureImporterType type = isNormal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            if (importer.textureType != type || importer.anisoLevel != 8 || importer.maxTextureSize != size)
            {
                importer.textureType = type;
                importer.sRGBTexture = !isNormal;
                importer.anisoLevel = 8;
                importer.maxTextureSize = size;
                importer.mipmapEnabled = true;
                importer.wrapMode = foliage || decal ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                if (foliage && !isNormal)
                {
                    importer.alphaSource = TextureImporterAlphaSource.FromInput;
                    importer.alphaIsTransparency = false; // màu đã được loang sẵn ra ngoài mép lá
                    importer.mipMapsPreserveCoverage = true;
                    importer.alphaTestReferenceValue = 0.4f;
                }
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
    }
}
