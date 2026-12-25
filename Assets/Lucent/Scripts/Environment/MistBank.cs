using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>Dải sương che lối vào vùng rừng chưa mở. Mỗi cụm là một tấm luôn quay về phía người chơi.</summary>
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public class MistBank : MonoBehaviour
    {
        private const int Puffs = 60;
        private static readonly int DensityId = Shader.PropertyToID("_Density");

        [Header("Dải sương nằm dọc lối mòn, từ đâu tới đâu")]
        public float fromZ = 28.5f;
        public float toZ = 40f;

        private Mesh mesh;
        private MeshRenderer target;
        private MaterialPropertyBlock block;
        private float full, amount = 1f, wanted = 1f, seconds = 1f;

        /// <summary>1 là đặc như ban đầu, 0 là tan hết.</summary>
        public float Amount { get { return amount; } }

        public void SetAmount(float value)
        {
            amount = wanted = value;
            Show();
        }

        public void FadeTo(float value, float duration)
        {
            wanted = value;
            seconds = Mathf.Max(0.1f, duration);
        }

        private void Update()
        {
            if (Mathf.Approximately(amount, wanted)) return;
            amount = Mathf.MoveTowards(amount, wanted, Time.deltaTime / seconds);
            Show();
        }

        private void Show()
        {
            if (target == null) return;
            block.SetFloat(DensityId, full * amount);
            target.SetPropertyBlock(block);
            target.enabled = amount > 0.01f;
        }

        private void Awake()
        {
            System.Random random = new System.Random(8);
            Vector3[] centers = new Vector3[Puffs * 4];
            Vector2[] corners = new Vector2[Puffs * 4];
            Color[] data = new Color[Puffs * 4];
            int[] indices = new int[Puffs * 6];
            for (int i = 0; i < Puffs; i++)
            {
                // Xếp từ xa đến gần để các lớp trong suốt chồng đúng thứ tự khi nhìn từ vườn.
                float t = 1f - (i + (float)random.NextDouble()) / Puffs;
                float z = Mathf.Lerp(fromZ, toZ, t);
                float big = (float)random.NextDouble();
                float size = 3f + 4.5f * big;
                float side = ((float)random.NextDouble() * 2f - 1f) * (6.5f + 3f * t);
                Vector3 c = new Vector3(GrassGenerator.PathCenter(z) + side, 0.5f + 1.1f * (float)random.NextDouble() + 1.6f * big * (float)random.NextDouble(), z);
                Color d = new Color(size / 8f, (float)random.NextDouble(), 0.55f + 0.45f * (float)random.NextDouble(), 1f);
                for (int k = 0; k < 4; k++)
                {
                    centers[i * 4 + k] = c;
                    corners[i * 4 + k] = new Vector2(k == 0 || k == 3 ? -1f : 1f, k < 2 ? -1f : 1f);
                    data[i * 4 + k] = d;
                }
                int v = i * 4, q = i * 6;
                indices[q] = v; indices[q + 1] = v + 2; indices[q + 2] = v + 1;
                indices[q + 3] = v; indices[q + 4] = v + 3; indices[q + 5] = v + 2;
            }

            mesh = new Mesh { name = "Suong" };
            mesh.vertices = centers;
            mesh.uv = corners;
            mesh.colors = data;
            mesh.SetTriangles(indices, 0);
            mesh.RecalculateBounds();
            Bounds b = mesh.bounds;
            b.Expand(10f);
            mesh.bounds = b;
            GetComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = GetComponent<MeshRenderer>();
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            target = renderer;
            block = new MaterialPropertyBlock();
            full = renderer.sharedMaterial.GetFloat(DensityId);
            Show();
        }

        private void OnDestroy()
        {
            if (mesh != null) Destroy(mesh);
        }
    }
}
