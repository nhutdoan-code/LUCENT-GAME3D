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
        public float runoff;          // nước đang chảy trong máng, lít mỗi giây
        public float barrel = 0.55f;  // nước trong thùng, 0 cạn, 1 đầy tới miệng
        public float storm;           // nước mưa từ rừng đang dồn về suối, lít mỗi giây
        public int can = WeatherSim.CanSize; // bình còn tưới được mấy lần
    }

    /// <summary>Luật của mưa. Không phụ thuộc Unity nên có thể kiểm thử riêng.</summary>
    public class WeatherSim
    {
        public const int CanSize = 3;
        public const float GatherSeconds = 26f; // mây kéo tới trước khi giọt đầu tiên rơi
        public const float CanLitres = 2f; // một bình
        private const float RoofSoaks = 7f, RoofDrains = 13f; // giây: ván lợp thấm rồi nước mới chảy, tạnh rồi máng còn rỏ rất lâu

        private const float ForestSoaks = 34f, ForestDrains = 120f; // rừng nhả nước chậm hơn mái nhà nhiều: suối lên sau mưa và rút rất từ từ

        private readonly Random random;

        public WeatherState State { get; private set; }

        public WeatherSim(WeatherState state, int seed)
        {
            State = state ?? new WeatherState();
            random = new Random(seed);
            State.barrel = Clamp01(State.barrel);
            State.storm = Math.Max(0f, Math.Min(Brook.StormInflow(1f), State.storm));
            State.runoff = Math.Max(0f, Math.Min(RainWater.RoofInflow(1f), State.runoff));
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
                else if (s.barrel < 0.06f) s.dryLeft = Math.Min(s.dryLeft, 60f); // thùng cạn thì trời cũng sắp mưa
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
            // Nước trên mái dồn xuống máng chậm hơn mưa một nhịp, và rút đi từ từ như mọi lưu vực thật.
            float inflow = RainWater.RoofInflow(s.rain) * Clamp01(s.wet * 2.5f - 0.2f);
            s.runoff += (inflow - s.runoff) * (1f - (float)Math.Exp(-dt / (inflow > s.runoff ? RoofSoaks : RoofDrains)));
            if (s.runoff < 0.00006f) s.runoff = 0f;
            float fromForest = Brook.StormInflow(s.rain) * Clamp01(s.wet * 1.6f - 0.3f);
            s.storm += (fromForest - s.storm) * (1f - (float)Math.Exp(-dt / (fromForest > s.storm ? ForestSoaks : ForestDrains)));
            float level = s.barrel + s.runoff * dt * RainWater.TimeSqueeze / RainWater.Capacity;
            s.barrel = Clamp01(level);
            Overflow = level > 1f ? s.runoff : 0f;
        }

        private void StartRain(float pick)
        {
            // Phần lớn là mưa nhỏ, thỉnh thoảng một trận lớn.
            State.strength = pick < 0.35f ? 0.38f : pick < 0.80f ? 0.65f : 1f;
            State.rainLeft = Range(75f, 135f);
            State.dryLeft = 0f;
        }

        /// <summary>Suối trong sân đang chảy bao nhiêu lít mỗi giây.</summary>
        public float BrookFlow { get { return Brook.BaseFlow + State.storm; } }

        /// <summary>Nước đục chừng nào: chỉ khi nước đang lớn mới cuốn theo bùn.</summary>
        public float BrookMurk { get { return Clamp01((State.storm - 5.5f) / 39f); } }

        public bool IsHeavyRain { get { return State.rain > 0.75f; } }

        /// <summary>Một trận mưa lớn kéo tới, đổ suốt đêm.</summary>
        public void StartStorm(float seconds)
        {
            State.strength = 1f;
            State.rainLeft = seconds + GatherSeconds;
            State.dryLeft = 0f;
        }

        /// <summary>Phím thử: gọi mưa tới, hoặc cho tạnh nếu đang mưa.</summary>
        public void Toggle()
        {
            if (State.rainLeft > 0f) { State.rainLeft = 0f; State.dryLeft = Range(260f, 460f); return; }
            StartRain(1f);
            State.rainLeft += GatherSeconds;
        }

        /// <summary>Thùng đầy thì nước chảy vào bao nhiêu tràn ra bấy nhiêu, lít mỗi giây.</summary>
        public float Overflow { get; private set; }

        public float BarrelLitres { get { return State.barrel * RainWater.Capacity; } }

        public bool CanFill { get { return State.can < CanSize && BarrelLitres >= CanLitres * 2f; } }

        public void Fill()
        {
            if (!CanFill) return;
            State.barrel = Clamp01(State.barrel - CanLitres * (CanSize - State.can) / CanSize / RainWater.Capacity);
            State.can = CanSize;
        }

        public bool CanFillAtBrook { get { return State.can < CanSize; } }
        public void FillAtBrook() { State.can = CanSize; }

        /// <returns>false nếu bình đã cạn.</returns>
        public bool UseCan()
        {
            if (State.can <= 0) return false;
            State.can--;
            return true;
        }

        /// <summary>Chưa tưới được giọt nào thì nước vẫn còn trong bình.</summary>
        public void KeepWater() { State.can++; }

        private float Range(float min, float max) { return min + (float)random.NextDouble() * (max - min); }
        private static float Toward(float from, float to, float step) { return from < to ? Math.Min(to, from + step) : Math.Max(to, from - step); }
        private static float Clamp01(float v) { return v < 0f ? 0f : v > 1f ? 1f : v; }
    }
}
