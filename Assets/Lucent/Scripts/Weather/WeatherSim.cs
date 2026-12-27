using System;

namespace Lucent
{
    /// <summary>Thời tiết, thùng nước mưa và bình tưới. Được ghi vào file lưu.</summary>
    [Serializable]
    public class WeatherState
    {
        public float dryLeft = 150f;  // giây còn khô ráo trước cơn mưa tới
        public float rainLeft;        // giây còn mưa
        public float strength = 0.6f; // cơn này lớn chừng nào, 0..1
        public float overcast;        // trời u ám chừng nào
        public float rain;            // đang rơi chừng nào
        public float wet;             // mặt đất ướt chừng nào
        public float puddle;          // vũng nước đầy chừng nào
        public float runoff;          // nước chảy trong máng
        public float barrel = 0.55f;  // nước trong thùng
        public int can = WeatherSim.CanSize; // bình còn tưới được mấy lần
    }

    /// <summary>Luật của mưa. Không phụ thuộc Unity nên có thể kiểm thử riêng.</summary>
    public class WeatherSim
    {
        public const int CanSize = 3;
        public const float GatherSeconds = 26f; // mây kéo tới trước khi giọt đầu tiên rơi
        private const float FillCost = 0.12f;

        private readonly Random random;

        public WeatherState State { get; private set; }

        public WeatherSim(WeatherState state, int seed)
        {
            State = state ?? new WeatherState();
            random = new Random(seed);
            State.barrel = Clamp01(State.barrel);
            State.can = Math.Max(0, Math.Min(CanSize, State.can));
        }

        public bool IsRaining { get { return State.rain > 0.06f; } }

        /// <summary>Không khí còn đẫm nước: chùm lông của hạt bồ công anh khép lại, hạt không bay được.</summary>
        public bool IsDamp { get { return State.rain > 0.06f || State.wet > 0.78f; } }

        /// <param name="sunlight">Độ nắng 0..1, nắng thì mau khô.</param>
        /// <param name="hold">Đang có chuyện quan trọng: khoan đổ mưa.</param>
        public void Tick(float dt, float sunlight, bool hold)
        {
            // Tua nhanh hay khựng hình thì chia nhỏ để không bỏ lỡ lúc chuyển.
            while (dt > 0f)
            {
                float step = Math.Min(dt, 0.25f);
                Step(step, sunlight, hold);
                dt -= step;
            }
        }

        private void Step(float dt, float sunlight, bool hold)
        {
            WeatherState s = State;
            if (s.rainLeft > 0f)
            {
                s.rainLeft -= dt;
                if (s.rainLeft <= 0f) { s.rainLeft = 0f; s.dryLeft = Range(260f, 460f); }
            }
            else
            {
                if (hold) s.dryLeft = Math.Max(s.dryLeft, GatherSeconds + 6f);
                else if (s.barrel < 0.13f) s.dryLeft = Math.Min(s.dryLeft, 60f); // thùng cạn thì trời cũng sắp mưa
                s.dryLeft -= dt;
                if (s.dryLeft <= 0f) StartRain((float)random.NextDouble());
            }

            bool cloudy = s.rainLeft > 0f || s.dryLeft < GatherSeconds;
            s.overcast = Toward(s.overcast, cloudy ? 1f : 0f, dt / (cloudy ? GatherSeconds : 48f));
            // Mưa thưa dần rồi mới tạnh, không tắt phụt.
            float wanted = s.rainLeft > 0f && s.overcast > 0.8f ? s.strength * Clamp01(0.25f + s.rainLeft / 16f) : 0f;
            s.rain = Toward(s.rain, wanted, dt / 11f);

            float dry = 0.35f + 0.65f * sunlight;
            s.wet = Clamp01(s.wet + (s.rain > 0.03f ? (0.35f + s.rain) * dt / 16f : -dry * dt / 85f));
            s.puddle = Clamp01(s.puddle + (s.rain > 0.03f ? s.rain * dt / 48f : -dry * dt / 130f));
            s.runoff = Toward(s.runoff, s.rain > 0.05f ? 0.25f + 0.75f * s.rain : 0f, dt / (s.rain > 0.05f ? 9f : 26f));
            s.barrel = Clamp01(s.barrel + s.runoff * dt * 0.0062f);
        }

        private void StartRain(float pick)
        {
            // Phần lớn là mưa nhỏ, thỉnh thoảng một trận lớn.
            State.strength = pick < 0.35f ? 0.38f : pick < 0.80f ? 0.65f : 1f;
            State.rainLeft = Range(75f, 135f);
            State.dryLeft = 0f;
        }

        /// <summary>Phím thử: gọi mưa tới, hoặc cho tạnh nếu đang mưa.</summary>
        public void Toggle()
        {
            if (State.rainLeft > 0f) { State.rainLeft = 0f; State.dryLeft = Range(260f, 460f); return; }
            StartRain(1f);
            State.rainLeft += GatherSeconds;
        }

        public bool CanFill { get { return State.can < CanSize && State.barrel >= FillCost * 0.5f; } }

        public void Fill()
        {
            if (!CanFill) return;
            State.barrel = Clamp01(State.barrel - FillCost);
            State.can = CanSize;
        }

        /// <returns>false nếu bình đã cạn.</returns>
        public bool UseCan()
        {
            if (State.can <= 0) return false;
            State.can--;
            return true;
        }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }
        private static float Toward(float from, float to, float step) { return from < to ? Math.Min(to, from + step) : Math.Max(to, from - step); }
        private static float Clamp01(float v) { return v < 0f ? 0f : v > 1f ? 1f : v; }
    }
}
