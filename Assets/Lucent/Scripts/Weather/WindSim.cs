using System;

namespace Lucent
{
    /// <summary>
    /// Gió đổi hướng theo từng đợt. Hướng tính bằng độ: 0 là phía trước (+Z), 90 là bên phải.
    /// Đây là hướng gió thổi TỚI, không phải hướng gió đến từ đâu.
    /// </summary>
    public class WindSim
    {
        private const float TurnDegreesPerSecond = 15f;
        private const float AimToleranceDegrees = 14f;

        private readonly float[] zoneYaws;
        private readonly Random random;
        private float targetYaw;
        private float holdSeconds;
        private int nextZone;
        private bool lastWasRandom;

        public float Yaw { get; private set; }

        public WindSim(float[] zoneYaws, int seed)
        {
            this.zoneYaws = zoneYaws;
            random = new Random(seed);
            if (zoneYaws.Length > 0) nextZone = random.Next(zoneYaws.Length);
            PickTarget();
            Yaw = targetYaw;
        }

        public void Tick(float dt)
        {
            float delta = DeltaAngle(Yaw, targetYaw);
            float step = TurnDegreesPerSecond * dt;
            Yaw = Math.Abs(delta) <= step ? targetYaw : Normalize(Yaw + Math.Sign(delta) * step);

            holdSeconds -= dt;
            if (holdSeconds <= 0f) PickTarget();
        }

        /// <summary>Vùng gió đang thổi tới, hoặc -1 nếu không có.</summary>
        public int ZoneAhead()
        {
            for (int i = 0; i < zoneYaws.Length; i++)
                if (Math.Abs(DeltaAngle(Yaw, zoneYaws[i])) <= AimToleranceDegrees) return i;
            return -1;
        }

        public static float DeltaAngle(float from, float to)
        {
            return Normalize(to - from);
        }

        private static float Normalize(float a)
        {
            a %= 360f;
            if (a > 180f) a -= 360f;
            if (a < -180f) a += 360f;
            return a;
        }

        private void PickTarget()
        {
            // Lần lượt thổi về từng vùng, thỉnh thoảng xen một hướng bất kỳ.
            // Không bao giờ có hai đợt bất kỳ liền nhau, để người chơi không phải chờ quá lâu.
            bool aimAtZone = zoneYaws.Length > 0 && (lastWasRandom || random.NextDouble() < 0.7);
            lastWasRandom = !aimAtZone;
            if (aimAtZone)
            {
                targetYaw = zoneYaws[nextZone] + Range(-6f, 6f);
                nextZone = (nextZone + 1) % zoneYaws.Length;
            }
            else
            {
                targetYaw = Range(-180f, 180f);
            }
            targetYaw = Normalize(targetYaw);
            holdSeconds = Range(25f, 45f);
        }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }
    }
}
