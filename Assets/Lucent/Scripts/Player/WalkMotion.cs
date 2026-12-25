using System;

namespace Lucent
{
    /// <summary>
    /// Nhịp đi bộ: lấy đà, dừng lại, và chuyển động nhẹ của đầu theo từng bước chân.
    /// Nhịp chân tính theo quãng đường đi được thật, nên chạm tường là đầu thôi nhấp nhô.
    /// </summary>
    public class WalkMotion
    {
        // Người lớn đi dạo khoảng 1.4 - 1.5 m/s, gần 2 bước mỗi giây.
        public const float WalkSpeed = 1.5f;
        public const float StepLength = 0.74f;
        // Chạy bộ nhẹ: nhanh gấp đôi, bước dài hơn, người nhún nhiều hơn một chút.
        public const float RunSpeed = 3.1f;
        private const float RunStepLength = 1.13f;
        private const float RunBob = 1.75f;
        private const float SidewaysFactor = 0.85f;
        private const float BackwardFactor = 0.72f;
        private const float Acceleration = 4.2f;
        private const float Braking = 6.0f;

        private const float BobHeight = 0.016f;
        private const float BobSide = 0.009f;
        private const float BobRoll = 0.22f;
        private const float BobPitch = 0.16f;

        private readonly Random random;
        private float steps;          // số bước đã đi, phần lẻ là vị trí trong bước hiện tại
        private float amount;         // 0 đứng yên, 1 đang đi đều
        private float before = 1f, after = 1f; // bước mạnh nhẹ hơi khác nhau
        private float breath;
        private float run;             // 0 đi bộ, 1 đang chạy

        public float VelocityX { get; private set; }
        public float VelocityZ { get; private set; }
        public float OffsetY { get; private set; }
        public float OffsetSide { get; private set; }
        public float Roll { get; private set; }
        public float Pitch { get; private set; }
        /// <summary>Tổng số bước chân, để sau này phát tiếng bước.</summary>
        public int StepCount { get { return (int)steps; } }

        public WalkMotion(int seed) { random = new Random(seed); }

        /// <param name="forward">-1..1</param>
        /// <param name="sideways">-1..1</param>
        /// <param name="yaw">Hướng nhìn, độ.</param>
        /// <param name="wantsRun">Giữ phím chạy. Chỉ chạy được khi tiến về phía trước.</param>
        public void Steer(float dt, float forward, float sideways, float yaw, bool wantsRun = false)
        {
            run += ((wantsRun && forward > 0.1f ? 1f : 0f) - run) * (1f - (float)Math.Exp(-dt / 0.28f));
            float speed = WalkSpeed + (RunSpeed - WalkSpeed) * run;
            float length = (float)Math.Sqrt(forward * forward + sideways * sideways);
            if (length > 1f) { forward /= length; sideways /= length; }
            forward *= forward < 0f ? BackwardFactor : 1f;
            sideways *= SidewaysFactor;

            // Mỗi bước có lúc đạp tới, lúc hãm lại, nên tốc độ không phẳng lì.
            float push = 1f + 0.055f * amount * (float)Math.Sin(2 * Math.PI * steps + 0.9);
            double a = yaw * Math.PI / 180;
            float s = (float)Math.Sin(a), c = (float)Math.Cos(a);
            float wantX = (forward * s + sideways * c) * speed * push;
            float wantZ = (forward * c - sideways * s) * speed * push;

            float dx = wantX - VelocityX, dz = wantZ - VelocityZ;
            float gap = (float)Math.Sqrt(dx * dx + dz * dz);
            float limit = (length > 0.01f ? Acceleration : Braking) * dt;
            if (gap <= limit) { VelocityX = wantX; VelocityZ = wantZ; }
            else { VelocityX += dx / gap * limit; VelocityZ += dz / gap * limit; }
        }

        /// <param name="moved">Quãng đường thật sự đi được trong khung hình này, mét.</param>
        public void Advance(float dt, float moved)
        {
            int whole = (int)steps;
            steps += moved / (StepLength + (RunStepLength - StepLength) * run);
            if ((int)steps != whole)
            {
                before = after;
                after = 0.82f + 0.36f * (float)random.NextDouble();
            }

            float speed = dt > 0f ? moved / dt : 0f;
            float target = Math.Min(1f, speed / (WalkSpeed * 0.9f));
            amount += (target - amount) * (1f - (float)Math.Exp(-dt / 0.16f));

            float inStep = steps - (int)steps;
            float strength = (before + (after - before) * inStep * inStep * (3f - 2f * inStep)) * amount * (1f + (RunBob - 1f) * run);
            double beat = 2 * Math.PI * steps;
            breath += dt;

            // Thành phần thứ hai làm lúc đặt chân gọn hơn lúc nhấc người lên.
            OffsetY = BobHeight * strength * (float)(Math.Sin(beat) + 0.20 * Math.Sin(2 * beat + 0.6))
                    + 0.0028f * (1f - amount) * (float)Math.Sin(breath * 1.5);
            OffsetSide = BobSide * strength * (float)Math.Sin(beat / 2);
            Roll = -BobRoll * strength * (float)Math.Sin(beat / 2);
            Pitch = BobPitch * strength * (float)Math.Sin(beat + 0.8);
        }

        public void Stop()
        {
            VelocityX = VelocityZ = 0f;
            amount = run = 0f;
        }
    }
}
