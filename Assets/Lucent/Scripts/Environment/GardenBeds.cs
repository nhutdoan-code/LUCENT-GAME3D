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
