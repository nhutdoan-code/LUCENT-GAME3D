using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent.EditorTools
{
    /// <summary>
    /// M5 bước 4, phần 6: đôi tay hiện ra khi làm việc. Menu: Lucent > M5.10. Chạy lại được.
    /// Tự dựng lại mọi phần trước, nên chỉ cần chạy một menu này.
    /// </summary>
    public static class M5HandSetup
    {
        private const string RootName = "DoiTay";
        private const string Source = "SourceArt/Export/";
        private const string Folder = "Assets/Lucent/Art/Environment/";

        [MenuItem("Lucent/M5.10 - Đôi tay")]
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

            M5BrookSetup.Build();
            if (game.brook == null) return; // các menu trước đã báo thiếu gì

            GameObject old = GameObject.Find(RootName);
            if (old != null) Object.DestroyImmediate(old);

            Mesh reach = ReachMesh(), touch = Import("hand_touch"), sleeve = Import("hand_sleeve");
            Material skin = Make("M_Skin", "Lucent/Skin", "T_Skin"), wool = Make("M_Wool", "Lucent/Wool", "T_Wool");
            bool ok = reach != null && touch != null && sleeve != null && skin != null && wool != null;
            if (ok)
            {
                Material still = AssetDatabase.LoadAssetAtPath<Material>(Folder + "M_SkinTouch.mat");
                if (still == null)
                {
                    still = new Material(skin);
                    AssetDatabase.CreateAsset(still, Folder + "M_SkinTouch.mat");
                }
                still.shader = skin.shader;
                still.CopyPropertiesFromMaterial(skin);
                still.SetFloat("_Morph", 0f); // tư thế chạm không có dáng nắm lại
                EditorUtility.SetDirty(still);

                Transform root = new GameObject(RootName).transform;
                Hands hands = root.gameObject.AddComponent<Hands>();
                hands.game = game;
                hands.left = Arm(root, "Trai", reach, touch, sleeve, skin, still, wool);
                hands.right = Arm(root, "Phai", reach, touch, sleeve, skin, still, wool);
                game.hands = hands;
            }
            else game.hands = null;

            EditorUtility.SetDirty(game);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (ok) Debug.Log("Lucent M5.10: đã gắn đôi tay. Bấm Play rồi nhấn Q để tưới cây.");
            else Warn("Thiếu file của phần đôi tay. Hãy giải nén lại gói rồi xem Console để biết file nào.");
        }

        private static Hands.Arm Arm(Transform root, string side, Mesh reach, Mesh touch, Mesh sleeve, Material skin, Material still, Material wool)
        {
            Transform rig = new GameObject("CanhTay" + side).transform;
            rig.SetParent(root, false);
            return new Hands.Arm
            {
                rig = rig,
                hand = Part(rig, "BanTay", reach, skin),
                touch = Part(rig, "BanTayCham", touch, still),
                sleeve = Part(rig, "OngTay", sleeve, wool)
            };
        }

        // Chưa có thân người, nên cánh tay không đổ bóng: một cánh tay bay lơ lửng dưới đất sẽ rất lạ.
        private static Transform Part(Transform root, string name, Mesh mesh, Material material)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go.transform;
        }

        private static Mesh Import(string file) { return LMeshImporter.Import(Source + file + ".lmesh", Folder + file + ".asset"); }

        // Gộp ba tư thế mở, giữa chừng, nắm vào một mesh để shader chuyển qua lại.
        private static Mesh ReachMesh()
        {
            Mesh open = LMeshImporter.Import(Source + "hand_palm.lmesh", Folder + "hand_reach.asset");
            Mesh half = Import("hand_half"), grip = Import("hand_grip"), clench = Import("hand_clench");
            if (open == null || half == null || grip == null || clench == null) return null;
            if (half.vertexCount != open.vertexCount || grip.vertexCount != open.vertexCount || clench.vertexCount != open.vertexCount)
            {
                Debug.LogError("Lucent: ba tư thế bàn tay không khớp số đỉnh.");
                return null;
            }
            open.SetUVs(1, new List<Vector3>(half.vertices));
            open.SetUVs(2, new List<Vector3>(half.normals));
            open.SetUVs(3, new List<Vector3>(grip.vertices));
            open.SetUVs(4, new List<Vector3>(grip.normals));
            open.SetUVs(5, new List<Vector3>(clench.vertices));
            open.SetUVs(6, new List<Vector3>(clench.normals));
            List<Vector3> strained = new List<Vector3>(clench.vertexCount);
            foreach (Color c in clench.colors) strained.Add(new Vector3(c.r, c.g, c.b));
            open.SetUVs(7, strained);
            EditorUtility.SetDirty(open);
            // Hai mesh phụ đã chép xong, giữ lại chỉ tốn chỗ.
            AssetDatabase.DeleteAsset(Folder + "hand_half.asset");
            AssetDatabase.DeleteAsset(Folder + "hand_grip.asset");
            AssetDatabase.DeleteAsset(Folder + "hand_clench.asset");
            return open;
        }

        private static Material Make(string name, string shaderName, string texture)
        {
            Shader shader = Shader.Find(shaderName);
            if (shader == null) { Debug.LogError("Lucent: thiếu shader " + shaderName); return null; }
            Material m = AssetDatabase.LoadAssetAtPath<Material>(Folder + name + ".mat");
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, Folder + name + ".mat");
            }
            m.shader = shader;
            if (!SurfaceTextures.Assign(m, texture)) return null;
            EditorUtility.SetDirty(m);
            return m;
        }

        private static void Warn(string text) { EditorUtility.DisplayDialog("Lucent", text, "OK"); }
    }
}
