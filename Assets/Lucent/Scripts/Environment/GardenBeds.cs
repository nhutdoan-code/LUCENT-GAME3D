using System;

namespace Lucent
{
    /// <summary>Hai luống rau khung gỗ tròn ở sân trái. Số đo phải khớp với build_garden.py.</summary>
    public static class GardenBeds
    {
        public enum Crop { Strawberry, Potato, Currant, Pea }

        /// <summary>Tâm từng luống: x, z.</summary>
        public static readonly float[][] Centers = { new[] { -5.10f, 2.00f }, new[] { -7.30f, 2.00f } };

        public const float HalfX = 0.60f, HalfZ = 1.75f; // tới mép ngoài thân gỗ
        private const float LogEnd = 0.07f;              // đầu gỗ gác chéo thò ra ở bốn góc
        private const float PlotZ = 0.82f;

        /// <summary>Tâm nửa luống của mỗi loại cây.</summary>
        public static void Plot(Crop crop, out float x, out float z)
        {
            float[] bed = Centers[crop == Crop.Strawberry || crop == Crop.Potato ? 0 : 1];
            x = bed[0];
            z = bed[1] + (crop == Crop.Strawberry || crop == Crop.Currant ? -PlotZ : PlotZ);
        }

        /// <summary>Từng chỗ trồng: x, cao, z so với tâm nửa luống. In ra từ build_garden.py (dòng SPOTS).</summary>
        public static readonly float[][,] Spots =
        {
            new[,] { { -0.197f, 0.244f, -0.551f }, { 0.230f, 0.240f, -0.644f }, { -0.222f, 0.229f, -0.138f }, { 0.214f, 0.228f, -0.191f }, { -0.201f, 0.236f, 0.336f }, { 0.198f, 0.241f, 0.252f }, { -0.227f, 0.241f, 0.685f }, { 0.215f, 0.238f, 0.664f } },
            new[,] { { -0.212f, 0.310f, -0.524f }, { -0.213f, 0.294f, -0.031f }, { -0.201f, 0.288f, 0.495f }, { 0.230f, 0.296f, -0.417f }, { 0.198f, 0.293f, 0.055f }, { 0.203f, 0.308f, 0.588f } },
            new[,] { { -0.020f, 0.232f, -0.360f }, { 0.040f, 0.228f, 0.400f } },
            new[,] { { -0.097f, 0.201f, -0.502f }, { -0.101f, 0.214f, -0.003f }, { -0.093f, 0.216f, 0.496f }, { 0.093f, 0.215f, -0.490f }, { 0.092f, 0.210f, -0.003f }, { 0.092f, 0.201f, 0.486f } }
        };

        /// <summary>Bốn hạt đậu trong mỗi rãnh: x, z, x, z... In ra từ build_garden.py (dòng SEEDS).</summary>
        public static readonly float[,] Seeds =
        {
            { -0.106f, -0.677f, -0.091f, -0.574f, -0.086f, -0.429f, -0.106f, -0.327f }, { -0.093f, -0.177f, -0.106f, -0.067f, -0.105f, 0.050f, -0.102f, 0.184f },
            { -0.094f, 0.300f, -0.099f, 0.438f, -0.087f, 0.560f, -0.092f, 0.685f }, { 0.106f, -0.668f, 0.085f, -0.548f, 0.085f, -0.431f, 0.097f, -0.312f },
            { 0.098f, -0.168f, 0.086f, -0.074f, 0.084f, 0.065f, 0.099f, 0.167f }, { 0.097f, 0.295f, 0.092f, 0.417f, 0.087f, 0.537f, 0.092f, 0.693f }
        };

        /// <summary>Chỗ này nằm trong luống, tính cả đầu gỗ thò ra và thêm một khoảng margin.</summary>
        public static bool Covers(float x, float z, float margin)
        {
            foreach (float[] c in Centers)
                if (Math.Abs(x - c[0]) < HalfX + LogEnd + margin && Math.Abs(z - c[1]) < HalfZ + LogEnd + margin) return true;
            return false;
        }

        /// <summary>Đẩy một người có bán kính radius ra khỏi khung luống, trượt dọc theo cạnh gỗ.</summary>
        public static void PushOut(ref float x, ref float z, float radius)
        {
            foreach (float[] c in Centers)
            {
                float dx = x - c[0], dz = z - c[1];
                float inX = HalfX + LogEnd + radius - Math.Abs(dx), inZ = HalfZ + LogEnd + radius - Math.Abs(dz);
                if (inX <= 0f || inZ <= 0f) continue;
                if (inX < inZ) x += dx < 0f ? -inX : inX;
                else z += dz < 0f ? -inZ : inZ;
            }
        }
    }
}
