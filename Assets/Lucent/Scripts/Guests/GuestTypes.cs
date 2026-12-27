using System;

namespace Lucent
{
    /// <summary>Điểm trong không gian, không phụ thuộc Unity để phần suy nghĩ của các con vật chạy thử riêng được.</summary>
    [Serializable]
    public struct P3
    {
        public float x, y, z;

        public P3(float x, float y, float z)
        {
            this.x = x;
            this.y = y;
            this.z = z;
        }

        public static P3 operator +(P3 a, P3 b) { return new P3(a.x + b.x, a.y + b.y, a.z + b.z); }
        public static P3 operator -(P3 a, P3 b) { return new P3(a.x - b.x, a.y - b.y, a.z - b.z); }
        public static P3 operator *(P3 a, float k) { return new P3(a.x * k, a.y * k, a.z * k); }

        public float Flat { get { return (float)Math.Sqrt(x * x + z * z); } }
        public float Length { get { return (float)Math.Sqrt(x * x + y * y + z * z); } }

        /// <summary>Hướng trên mặt đất, độ. 0 là phía trước (z), 90 là bên phải.</summary>
        public float Yaw { get { return (float)(Math.Atan2(x, z) * 180 / Math.PI); } }

        public static P3 Toward(float yaw)
        {
            double a = yaw * Math.PI / 180;
            return new P3((float)Math.Sin(a), 0f, (float)Math.Cos(a));
        }
    }

    /// <summary>Những gì con vật cảm nhận được về người chơi và khu rừng.</summary>
    public struct Surroundings
    {
        public P3 player;
        public float lookYaw;    // người chơi đang nhìn về phía nào
        public bool seated;
        public float speed;      // m/s
        public float stillFor;   // giây người chơi đã ngồi yên
        public bool daylight;
        public bool hush;        // cả rừng đang im bặt
        public bool ripe;        // bồ công anh có hạt chín

        /// <summary>0 ngồi yên, 0.35 đứng yên, 0.6 đi bộ, 1 chạy.</summary>
        public float Noise { get { return seated ? 0f : 0.35f + 0.65f * Math.Min(1f, speed / 3f); } }
    }

    /// <summary>Các phép tính dùng chung.</summary>
    public static class GuestMath
    {
        public const float GateYaw = -8f; // hướng ra cổng rừng, nhìn từ giữa vườn

        public static float Clamp01(float v) { return v < 0f ? 0f : v > 1f ? 1f : v; }
        public static float Lerp(float a, float b, float t) { return a + (b - a) * t; }
        public static float Smooth(float t) { t = Clamp01(t); return t * t * (3f - 2f * t); }

        public static float TurnTo(float from, float to, float step)
        {
            float d = Difference(from, to);
            return from + Math.Max(-step, Math.Min(step, d));
        }

        public static float Difference(float from, float to)
        {
            float d = (to - from) % 360f;
            return d > 180f ? d - 360f : d < -180f ? d + 360f : d;
        }

        public static float GroundAt(float x, float z) { return PlantBed.HeightAt(x, z) + Glade.HeightAt(x, z); }
    }
}
