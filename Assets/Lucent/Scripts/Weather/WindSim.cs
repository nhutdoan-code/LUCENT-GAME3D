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
        // Phần lớn đợt gió thổi ra vườn và bãi cỏ, ít khi thổi thẳng vào nhà ở sau lưng.
        private const float WidestYaw = 135f;

        private readonly Random random;
        private float targetYaw;
        private float holdSeconds;

        public float Yaw { get; private set; }

        public WindSim(int seed)
        {
            random = new Random(seed);
            PickTarget();
            Yaw = targetYaw;
        }

        public void Tick(float dt)
        {
            float delta = targetYaw - Yaw;
            float step = TurnDegreesPerSecond * dt;
            Yaw = Math.Abs(delta) <= step ? targetYaw : Yaw + Math.Sign(delta) * step;

            holdSeconds -= dt;
            if (holdSeconds <= 0f) PickTarget();
        }

        /// <summary>Gọi liên tục để gió quay về một hướng và giữ ở đó.</summary>
        public void TurnTo(float yaw)
        {
            targetYaw = yaw;
            holdSeconds = 12f;
        }

        /// <summary>Tên hướng gió thổi tới, gọi theo nơi chốn nên đúng cả khi người chơi đi lại. Mặt trời mọc ở phía đông.</summary>
        public string DirectionName()
        {
            float a = Math.Abs(Yaw);
            string side = Yaw < 0f ? "tây" : "đông";
            if (a < 22f) return "về phía cổng";
            if (a < 67f) return "về phía cổng, chếch " + side;
            if (a < 112f) return "về phía " + side;
            return "về phía nhà, chếch " + side;
        }

        private void PickTarget()
        {
            targetYaw = Range(-WidestYaw, WidestYaw);
            holdSeconds = Range(25f, 45f);
        }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }
    }
}
