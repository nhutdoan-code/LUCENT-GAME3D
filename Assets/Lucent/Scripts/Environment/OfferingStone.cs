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

        /// <summary>
        /// Mỗi món đồ nằm ở đâu trong từng hõm: x, y, z, xoay quanh trục đứng (độ), 1 nếu nằm vắt ngang miệng hõm.
        /// Tính bằng build_rests.py: thả rơi trên đúng hình tảng đá nên không món nào lún hay lơ lửng. Thứ tự món như HomeRules.
        /// </summary>
        public static readonly float[,,] Rests =
        {
            {
                { -0.245f, 0.3719f, 0.030f, 90f, 0f },
                { 0.015f, 0.3874f, -0.095f, 200f, 0f },
                { 0.115f, 0.3751f, 0.105f, 170f, 0f },
                { 0.285f, 0.3611f, -0.035f, 110f, 0f },
                { -0.070f, 0.3979f, 0.175f, 50f, 0f }
            },
            {
                { -0.245f, 0.3914f, 0.030f, 110f, 0f },
                { 0.015f, 0.4099f, -0.095f, 130f, 0f },
                { 0.115f, 0.3984f, 0.105f, 240f, 1f },
                { 0.285f, 0.3831f, -0.035f, 150f, 0f },
                { -0.070f, 0.4082f, 0.175f, 40f, 1f }
            },
            {
                { -0.245f, 0.3856f, 0.030f, 60f, 0f },
                { 0.015f, 0.4035f, -0.095f, 130f, 0f },
                { 0.115f, 0.3914f, 0.105f, 270f, 1f },
                { 0.285f, 0.3772f, -0.035f, 190f, 0f },
                { -0.070f, 0.4049f, 0.175f, 50f, 1f }
            },
            {
                { -0.245f, 0.3684f, 0.030f, 240f, 0f },
                { 0.015f, 0.3840f, -0.095f, 210f, 0f },
                { 0.115f, 0.3705f, 0.105f, 40f, 0f },
                { 0.285f, 0.3568f, -0.035f, 230f, 0f },
                { -0.070f, 0.3929f, 0.175f, 310f, 0f }
            },
            {
                { -0.245f, 0.4222f, 0.030f, 100f, 1f },
                { -0.004f, 0.4179f, -0.088f, 20f, 1f },
                { 0.118f, 0.4020f, 0.125f, 300f, 1f },
                { 0.295f, 0.4026f, -0.018f, 180f, 1f },
                { -0.060f, 0.3986f, 0.234f, 0f, 1f }
            },
            {
                { -0.245f, 0.3770f, 0.030f, 240f, 0f },
                { 0.015f, 0.3934f, -0.095f, 340f, 0f },
                { 0.115f, 0.3829f, 0.105f, 300f, 0f },
                { 0.285f, 0.3679f, -0.035f, 250f, 0f },
                { -0.070f, 0.4050f, 0.175f, 260f, 0f }
            },
            {
                { -0.245f, 0.3965f, 0.030f, 220f, 0f },
                { 0.015f, 0.4140f, -0.095f, 320f, 1f },
                { 0.115f, 0.3990f, 0.105f, 240f, 1f },
                { 0.285f, 0.3879f, -0.035f, 160f, 1f },
                { -0.070f, 0.4075f, 0.175f, 50f, 1f }
            },
            {
                { -0.245f, 0.3699f, 0.030f, 200f, 0f },
                { 0.015f, 0.3847f, -0.095f, 260f, 0f },
                { 0.115f, 0.3729f, 0.105f, 70f, 0f },
                { 0.285f, 0.3584f, -0.035f, 30f, 0f },
                { -0.070f, 0.3949f, 0.175f, 170f, 0f }
            },
            {
                { -0.245f, 0.3716f, 0.030f, 90f, 0f },
                { 0.015f, 0.3872f, -0.095f, 350f, 0f },
                { 0.115f, 0.3758f, 0.105f, 330f, 0f },
                { 0.285f, 0.3609f, -0.035f, 260f, 0f },
                { -0.070f, 0.3976f, 0.175f, 50f, 0f }
            },
            {
                { -0.245f, 0.3930f, 0.030f, 130f, 0f },
                { 0.015f, 0.4118f, -0.095f, 120f, 0f },
                { 0.115f, 0.3983f, 0.105f, 250f, 1f },
                { 0.285f, 0.3833f, -0.035f, 170f, 0f },
                { -0.070f, 0.4076f, 0.175f, 20f, 1f }
            },
            {
                { -0.245f, 0.3909f, 0.030f, 230f, 0f },
                { 0.015f, 0.4090f, -0.095f, 310f, 0f },
                { 0.115f, 0.3994f, 0.105f, 20f, 1f },
                { 0.285f, 0.3834f, -0.035f, 10f, 0f },
                { -0.070f, 0.4097f, 0.175f, 240f, 1f }
            },
            {
                { -0.245f, 0.3696f, 0.030f, 140f, 0f },
                { 0.015f, 0.3849f, -0.095f, 190f, 0f },
                { 0.115f, 0.3717f, 0.105f, 160f, 0f },
                { 0.285f, 0.3577f, -0.035f, 120f, 0f },
                { -0.070f, 0.3940f, 0.175f, 110f, 0f }
            },
            {
                { -0.245f, 0.4002f, 0.030f, 80f, 0f },
                { 0.015f, 0.4184f, -0.095f, 290f, 1f },
                { 0.115f, 0.4013f, 0.105f, 270f, 1f },
                { 0.285f, 0.3937f, -0.035f, 200f, 1f },
                { -0.070f, 0.4125f, 0.175f, 250f, 1f }
            },
            {
                { -0.245f, 0.3770f, 0.030f, 240f, 0f },
                { 0.015f, 0.3934f, -0.095f, 340f, 0f },
                { 0.115f, 0.3829f, 0.105f, 300f, 0f },
                { 0.285f, 0.3679f, -0.035f, 250f, 0f },
                { -0.070f, 0.4050f, 0.175f, 260f, 0f }
            },
            {
                { -0.245f, 0.3972f, 0.030f, 210f, 0f },
                { 0.015f, 0.4114f, -0.095f, 300f, 1f },
                { 0.115f, 0.3998f, 0.105f, 280f, 1f },
                { 0.285f, 0.3870f, -0.035f, 150f, 1f },
                { -0.070f, 0.4112f, 0.175f, 230f, 1f }
            },
            {
                { -0.245f, 0.3698f, 0.030f, 190f, 0f },
                { 0.015f, 0.3846f, -0.095f, 250f, 0f },
                { 0.115f, 0.3726f, 0.105f, 240f, 0f },
                { 0.285f, 0.3584f, -0.035f, 180f, 0f },
                { -0.070f, 0.3948f, 0.175f, 160f, 0f }
            }
        };

        /// <summary>Pháp tuyến của mặt trên, đá hơi nghiêng để nước không đọng ngoài hõm.</summary>
        public const float UpX = 0.0391f, UpY = 0.9965f, UpZ = 0.0743f;

        private static readonly float Cos = (float)Math.Cos(Yaw * Math.PI / 180.0), Sin = (float)Math.Sin(Yaw * Math.PI / 180.0);

        /// <summary>Ba vòng tròn ôm lấy tảng đá để người đi vòng qua: x, z, bán kính.</summary>
        public static readonly float[][] Rounds = { Round(-0.28f, 0.36f), Round(0f, 0.40f), Round(0.28f, 0.36f) };

        private static float[] Round(float along, float radius) { return new[] { X + along * Cos, Z - along * Sin, radius }; }

        public const float Brim = 0.90f; // không đầy tới miệng: nước tràn ra chỗ mép thấp

        /// <summary>Mặt nước trong hõm i cao bao nhiêu khi nước đọng ở mức level (0..1).</summary>
        public static float WaterLine(int i, float level) { return Cups[i][3] + Cups[i][4] * level * Brim; }

        /// <summary>Điểm (x, z) trong hệ của tảng đá nằm ở đâu ngoài sân.</summary>
        public static void ToWorld(float x, float z, out float wx, out float wz)
        {
            wx = X + x * Cos + z * Sin;
            wz = Z - x * Sin + z * Cos;
        }

        /// <summary>Chỗ này nằm dưới tảng đá, nới thêm margin mét.</summary>
        public static bool Covers(float x, float z, float margin)
        {
            float dx = x - X, dz = z - Z;
            float a = (dx * Cos - dz * Sin) / (HalfLong + margin), b = (dx * Sin + dz * Cos) / (HalfWide + margin);
            return a * a + b * b < 1f;
        }
    }
}
