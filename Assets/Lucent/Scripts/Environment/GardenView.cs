using System;
using UnityEngine;

namespace Lucent
{
    [Serializable]
    public class GardenState
    {
        public float[] growth = new float[0]; // 0 vừa trồng, 1 trưởng thành; thứ tự theo GardenBeds.Crop
    }

    /// <summary>Bốn cây trong luống lớn dần theo thời gian. Hình dáng từng lúc do shader LucentCrop tính, ở đây chỉ giữ một con số cho mỗi cây.</summary>
    public class GardenView : MonoBehaviour
    {
        // Số giây có đủ nắng để từ lúc trồng tới trưởng thành: dâu tây, khoai tây, lý chua đen, đậu Hà Lan.
        private static readonly float[] Seconds = { 900f, 1000f, 1300f, 900f };
        // Cỡ cây lúc mới mọc, lúc nào thì hết lớn về cỡ, lá có vàng đi cuối vụ không.
        private static readonly float[] Small = { 0.45f, 0.18f, 0.30f, 0.35f }, Full = { 0.55f, 0.60f, 0.80f, 0.70f }, Aging = { 0f, 1f, 0f, 0f }, Flat = { 0f, 0f, 0f, 1f };

        [Header("Do menu Lucent > M5.11 gán, thứ tự theo GardenBeds.Crop")]
        public MeshRenderer[] crops;

        private static readonly int GrowthId = Shader.PropertyToID("_Growth"), SmallId = Shader.PropertyToID("_Small"),
            FullId = Shader.PropertyToID("_Full"), AgingId = Shader.PropertyToID("_Aging"), FlatId = Shader.PropertyToID("_Flat");

        private Material[][] skins;
        private float[] shown;

        public GardenState State { get; private set; }

        public void Restore(GardenState state)
        {
            State = state ?? new GardenState();
            if (State.growth == null || State.growth.Length != crops.Length) State.growth = new float[crops.Length];
            if (skins == null)
            {
                skins = new Material[crops.Length][];
                shown = new float[crops.Length];
                for (int i = 0; i < crops.Length; i++)
                {
                    skins[i] = crops[i].materials; // bản riêng cho từng cây, không đụng vào file vật liệu
                    foreach (Material m in skins[i])
                    {
                        m.SetFloat(SmallId, Small[i]);
                        m.SetFloat(FullId, Full[i]);
                        m.SetFloat(AgingId, Aging[i]);
                        m.SetFloat(FlatId, Flat[i]);
                    }
                }
            }
            for (int i = 0; i < crops.Length; i++) { State.growth[i] = Mathf.Clamp01(State.growth[i]); shown[i] = -1f; }
            Show();
        }

        public void Tick(float dt, float sunlight)
        {
            if (State == null) return;
            for (int i = 0; i < crops.Length; i++)
                State.growth[i] = Mathf.Min(1f, State.growth[i] + dt / Seconds[i] * (0.45f + 0.55f * sunlight));
            Show();
        }

        /// <summary>Phím thử: mỗi lần nhấn lớn thêm một nấc, trưởng thành rồi thì về lại lúc mới trồng.</summary>
        public float Skip()
        {
            float next = State.growth[0] > 0.999f ? 0f : Mathf.Min(1f, Mathf.Floor(State.growth[0] * 10f + 1.001f) / 10f);
            for (int i = 0; i < crops.Length; i++) State.growth[i] = next;
            Show();
            return next;
        }

        private void Show()
        {
            for (int i = 0; i < crops.Length; i++)
            {
                if (Mathf.Abs(State.growth[i] - shown[i]) < 0.0002f) continue;
                shown[i] = State.growth[i];
                foreach (Material m in skins[i]) m.SetFloat(GrowthId, shown[i]);
            }
        }

        private void OnDestroy()
        {
            if (skins == null) return;
            foreach (Material[] set in skins)
                foreach (Material m in set) Destroy(m);
        }
    }
}
