using System;

namespace Lucent
{
    /// <summary>
    /// Đường đi của nước mưa, tính theo số đo thật: mưa rơi trên mái, gom vào máng, chảy thành dòng, đổ xuống thùng.
    /// Không phụ thuộc Unity nên kiểm thử riêng được. Đơn vị: mét, giây, lít.
    /// </summary>
    public static class RainWater
    {
        public const float Gravity = 9.81f;

        // Máng dài 3,27 m nằm dưới mái, mỗi mét máng hứng 4,15 m bề ngang mái.
        public const float RoofArea = 3.27f * 4.15f;

        /// <summary>Một ngày trong game chỉ dài 4 phút, nên lượng nước vào thùng được dồn nhanh 12 lần. Dòng chảy nhìn thấy thì giữ đúng thật.</summary>
        public const float TimeSqueeze = 12f;

        public const float LipX = 2.27f, LipY = 2.452f, LipZ = -8.01f; // miệng máng, khớp với build_rain.py
        private const float WaterDensity = 1000f, SurfaceTension = 0.0728f;

        /// <summary>Cường độ mưa, mm mỗi giờ. Mưa nhỏ khoảng 6, mưa vừa 17, trận lớn 40.</summary>
        public static float MillimetresPerHour(float rain) { return 40f * rain * rain; }

        /// <summary>Lít nước mỗi giây rơi xuống phần mái có máng. 1 mm mưa trên 1 m2 là 1 lít.</summary>
        public static float RoofInflow(float rain) { return MillimetresPerHour(rain) * RoofArea / 3600f; }

        // ---------------------------------------------------------------- Thùng
        private const float Bottom = 0.107f, Brim = 0.886f;
        private const int Steps = 64;
        private static readonly float[] Litres = MeasureBarrel();

        private static float[] MeasureBarrel()
        {
            float[] table = new float[Steps + 1];
            float dy = (Brim - Bottom) / Steps;
            for (int i = 1; i <= Steps; i++)
            {
                float r = RainSpots.WaterRadius(Bottom + (i - 0.5f) * dy);
                table[i] = table[i - 1] + (float)Math.PI * r * r * dy * 1000f;
            }
            return table;
        }

        /// <summary>Thùng đầy tới miệng chứa bao nhiêu lít.</summary>
        public static float Capacity { get { return Litres[Steps]; } }

        /// <summary>Độ cao mặt nước khi trong thùng có chừng ấy lít.</summary>
        public static float SurfaceAt(float litres)
        {
            if (litres <= 0f) return Bottom;
            for (int i = 1; i <= Steps; i++)
                if (litres <= Litres[i])
                    return Bottom + (Brim - Bottom) / Steps * (i - 1 + (litres - Litres[i - 1]) / (Litres[i] - Litres[i - 1]));
            return Brim;
        }

        // ---------------------------------------------------------------- Dòng nước
        /// <summary>Nước ra khỏi máng: chảy nhiều thì vừa nhanh vừa dày.</summary>
        public static float LipSpeed(float litresPerSecond) { return Math.Max(0.10f, 0.52f * (float)Math.Pow(litresPerSecond / 0.15f, 0.3)); }

        /// <summary>Bán kính dòng ở miệng, từ lưu lượng = tiết diện x tốc độ. Rất ít nước thì chỉ còn từng giọt đọng ở mép.</summary>
        public static float LipRadius(float litresPerSecond, float speed)
        {
            return Math.Max(0.0015f, (float)Math.Sqrt(0.85f * litresPerSecond / 1000f / (Math.PI * speed)));
        }

        /// <summary>Số giọt mỗi giây khi dòng đứt ra: mỗi giọt gom nước của một đoạn dài 9 lần bán kính (Rayleigh).</summary>
        public static float DropsPerSecond(float litresPerSecond, float radius)
        {
            return 0.85f * litresPerSecond / 1000f / ((float)Math.PI * radius * radius * 9.01f * radius);
        }

        /// <summary>Sau bao lâu thì dòng đứt thành giọt.</summary>
        public static float BreakSeconds(float radius) { return 12f * (float)Math.Sqrt(WaterDensity * radius * radius * radius / SurfaceTension); }

        /// <summary>Thời gian rơi hết một độ cao, khi lúc đầu nước đi xuống với tốc độ down.</summary>
        public static float FallSeconds(float height, float down)
        {
            return height <= 0f ? 0f : ((float)Math.Sqrt(down * down + 2f * Gravity * height) - down) / Gravity;
        }

        /// <summary>Sức đập của dòng nước, 0..1: 1 là 0,15 lít mỗi giây rơi từ 1,7 m.</summary>
        public static float ImpactPower(float litresPerSecond, float speed) { return Math.Min(1f, litresPerSecond * speed * speed / 5f); }
    }
}
