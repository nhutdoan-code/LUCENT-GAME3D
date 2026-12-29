using System;

namespace Lucent
{
    /// <summary>
    /// Tảng đá lõm cạnh lối đi, giữa ụ bồ công anh và cổng. Chỉ có số đo, không phụ thuộc Unity.
    /// Hình dáng và bảng hõm phải khớp với build_offering.py (chương trình in ra bảng này).
    /// </summary>
    public static class OfferingStone
    {
        public const float X = -0.42f, Z = 5.30f, Yaw = 24f; // độ, xoay như Quaternion.Euler(0, Yaw, 0)
        public const float HalfLong = 0.65f, HalfWide = 0.385f, Top = 0.41f;

        /// <summary>Từng hõm trên mặt đá, tính trong hệ của tảng đá: x, z, bán kính miệng, độ cao đáy, sâu tới chỗ mép thấp nhất.</summary>
        public static readonly float[][] Cups =
        {
            new[] { -0.245f, 0.030f, 0.080f, 0.3675f, 0.0401f },
            new[] { 0.015f, -0.095f, 0.066f, 0.3836f, 0.0292f },
            new[] { 0.115f, 0.105f, 0.056f, 0.3698f, 0.0249f },
            new[] { 0.285f, -0.035f, 0.070f, 0.3560f, 0.0363f },
            new[] { -0.070f, 0.175f, 0.041f, 0.3913f, 0.0138f }
        };

        private static readonly float Cos = (float)Math.Cos(Yaw * Math.PI / 180.0), Sin = (float)Math.Sin(Yaw * Math.PI / 180.0);

        /// <summary>Ba vòng tròn ôm lấy tảng đá để người đi vòng qua: x, z, bán kính.</summary>
        public static readonly float[][] Rounds = { Round(-0.28f, 0.36f), Round(0f, 0.40f), Round(0.28f, 0.36f) };

        private static float[] Round(float along, float radius) { return new[] { X + along * Cos, Z - along * Sin, radius }; }

        /// <summary>Chỗ này nằm dưới tảng đá, nới thêm margin mét.</summary>
        public static bool Covers(float x, float z, float margin)
        {
            float dx = x - X, dz = z - Z;
            float a = (dx * Cos - dz * Sin) / (HalfLong + margin), b = (dx * Sin + dz * Cos) / (HalfWide + margin);
            return a * a + b * b < 1f;
        }
    }
}
