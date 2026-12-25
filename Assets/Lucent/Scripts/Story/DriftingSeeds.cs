using UnityEngine;

namespace Lucent
{
    /// <summary>Vài hạt bồ công anh trôi trên mặt suối, ngược dòng nước. Game không giải thích.</summary>
    public class DriftingSeeds : MonoBehaviour
    {
        private const int Count = 7;
        private const float FromZ = 30f;
        private const float ToZ = 64f;
        private const float Speed = 0.30f; // nước chảy về phía z nhỏ, hạt đi về phía z lớn
        private const float Scale = 1.7f;

        private Transform[] bodies;
        private float clock;

        public void Show(bool on, Mesh mesh, Material material)
        {
            if (on && bodies == null) Create(mesh, material);
            gameObject.SetActive(on);
        }

        private void Update()
        {
            if (bodies == null) return;
            clock += Time.deltaTime;
            float length = ToZ - FromZ;
            for (int i = 0; i < Count; i++)
            {
                float along = Mathf.Repeat(clock * Speed * (0.85f + 0.05f * i) + i * length / Count, length);
                float z = FromZ + along;
                float side = 0.55f * Mathf.Sin(i * 2.1f + along * 0.35f);
                bodies[i].position = new Vector3(Creek.StreamX(z) + side, Creek.WaterLevel + 0.006f + 0.004f * Mathf.Sin(clock * 1.7f + i), z);
                bodies[i].rotation = Quaternion.Euler(9f * Mathf.Sin(clock * 0.9f + i), clock * (6f + i) + i * 50f, 9f * Mathf.Cos(clock * 0.7f + i * 2f));
                float edge = Mathf.Clamp01(Mathf.Min(along, length - along) / 2f);
                bodies[i].localScale = Vector3.one * Mathf.Max(0.001f, Scale * edge);
            }
        }

        private void Create(Mesh mesh, Material material)
        {
            bodies = new Transform[Count];
            for (int i = 0; i < Count; i++)
            {
                GameObject go = new GameObject("HatTroi_" + (i + 1));
                go.transform.SetParent(transform, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                MeshRenderer renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                bodies[i] = go.transform;
            }
        }
    }
}
