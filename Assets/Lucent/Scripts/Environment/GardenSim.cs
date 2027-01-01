using System;

namespace Lucent
{
    /// <summary>Tình trạng bốn nửa luống, thứ tự theo GardenBeds.Crop. Được ghi vào file lưu.</summary>
    [Serializable]
    public class GardenState
    {
        public float[] growth = new float[0]; // gốc lớn nhất trong nửa luống: 0 vừa trồng, 1 trưởng thành
        public float[] plants = new float[0]; // tuổi từng gốc, mỗi nửa luống tám ô; âm là chỗ còn trống
        public float[] water = new float[0];  // độ ẩm đất, 0 khô cong, 1 vừa tưới đẫm
        public float[] droop = new float[0];  // lá rũ, tưới là đứng lại được
        public float[] front = new float[0];  // đợt khô đã lan tới lá mọc vào lúc nào
        public float[] peak = new float[0];   // lần khô nặng nhất từng trải qua
        public int[] fate = new int[0];       // 0 còn sống, 1 rễ đã hỏng, 2 chết khô
    }

    /// <summary>
    /// Luật của cây trong luống. Thiếu nước: lá rũ, rồi vàng, rồi khô nâu, từ lá gốc lên ngọn.
    /// Tưới kịp thì lá tươi lại; lá nào đã khô quá ngưỡng riêng của nó thì mất luôn (ngưỡng tính trong LucentCrop.shader).
    /// Mất quá nhiều lá thì có thể chết dù được tưới. Không phụ thuộc Unity nên có thể kiểm thử riêng.
    /// </summary>
    public class GardenSim
    {
        public const int Count = 4, Most = 8;
        /// <summary>Mỗi nửa luống có mấy chỗ trồng: dâu tây, khoai tây, lý chua đen, đậu Hà Lan (mỗi chỗ một nhúm hạt).</summary>
        public static readonly int[] Places = { 8, 6, 2, 6 };
        public const float Thirsty = 0.22f; // đất khô hơn mức này thì cây bắt đầu rũ
        // Giây có đủ nắng: từ lúc trồng tới trưởng thành, và từ lúc tưới đẫm tới khi đất khô cong.
        private static readonly float[] GrowSeconds = { 900f, 1000f, 1300f, 900f }, DrySeconds = { 380f, 460f, 600f, 350f };
        // Lá đầu tiên mọc lúc nào (dâu tây trồng bằng cây con nên đã có sẵn lá).
        public static readonly float[] First = { -0.32f, 0.0f, -0.02f, 0.02f };
        private static readonly float[] Last = { 0.60f, 0.56f, 0.86f, 0.66f }; // lá cuối cùng mọc lúc nào
        private const float WiltSeconds = 110f, PerkSeconds = 45f, ParchSeconds = 380f, EaseSeconds = 90f, RainSoaks = 110f;
        private const float Leafy = 0.12f, Beyond = 0.38f; // đợt khô qua khỏi lá non nhất chừng này thì thân cũng khô hết

        private readonly Random random;

        public GardenState State { get; private set; }

        public GardenSim(GardenState state, int seed)
        {
            random = new Random(seed);
            State = state ?? new GardenState();
            bool old = State.growth != null && State.growth.Length == Count && (State.plants == null || State.plants.Length != Count * Most);
            State.growth = Fit(State.growth, 0f);
            if (State.plants == null || State.plants.Length != Count * Most)
            {
                // Bản lưu trước khi có tay trồng cây: cả nửa luống cùng một tuổi. Vườn mới thì luống còn trống.
                State.plants = new float[Count * Most];
                for (int i = 0; i < State.plants.Length; i++) State.plants[i] = old && i % Most < Places[i / Most] ? State.growth[i / Most] : -1f;
            }
            State.water = Fit(State.water, 0.85f);
            State.droop = Fit(State.droop, 0f);
            if (State.front == null || State.front.Length != Count) State.front = (float[])First.Clone();
            if (State.peak == null || State.peak.Length != Count) State.peak = (float[])State.front.Clone();
            if (State.fate == null || State.fate.Length != Count) State.fate = new int[Count];
        }

        public bool IsDead(int i) { return State.fate[i] == 2; }

        public float Plant(int crop, int place) { return State.plants[crop * Most + place]; }

        /// <summary>Còn bao nhiêu chỗ chưa trồng.</summary>
        public int Free(int crop)
        {
            int n = 0;
            for (int k = 0; k < Places[crop]; k++) if (Plant(crop, k) < 0f) n++;
            return n;
        }

        public bool IsEmpty(int crop) { return Free(crop) == Places[crop]; }

        /// <summary>Trồng một gốc mới vào chỗ còn trống.</summary>
        public void Set(int crop, int place)
        {
            if (IsEmpty(crop)) Clear(crop);
            State.plants[crop * Most + place] = 0f;
        }

        /// <summary>Phần lá đã khô, 0..1: theo lần khô nặng nhất từng có (ever) hoặc theo đợt khô lúc này.</summary>
        public float Lost(int i, bool ever)
        {
            return Clamp01(((ever ? State.peak[i] : State.front[i]) - First[i]) / (Newest(i) + Leafy - First[i]));
        }

        private float Newest(int i) { return Math.Min(State.growth[i], Last[i]); }
        private float End(int i) { return Newest(i) + Beyond; }

        public void Tick(float dt, float sunlight, float rain)
        {
            while (dt > 0f)
            {
                float step = Math.Min(dt, 0.5f);
                for (int i = 0; i < Count; i++) Step(i, step, sunlight, rain);
                dt -= step;
            }
        }

        private void Step(int i, float dt, float sunlight, float rain)
        {
            GardenState s = State;
            // Cây càng lớn càng uống nhiều; trời nắng đất mau khô.
            s.water[i] = Clamp01(s.water[i] + rain * dt / RainSoaks - dt * (0.35f + 0.65f * sunlight) * (0.6f + 0.4f * s.growth[i]) / DrySeconds[i]);
            if (s.fate[i] == 2 || IsEmpty(i)) return;
            float want = s.fate[i] == 1 ? 1f : s.water[i] < Thirsty ? 1f - s.water[i] / Thirsty : 0f;
            s.droop[i] = Toward(s.droop[i], want, dt / (want > s.droop[i] ? WiltSeconds : PerkSeconds));
            float end = End(i), all = end - First[i];
            if (s.droop[i] > 0.8f)
            {
                s.front[i] = Math.Min(end, s.front[i] + all * dt / ParchSeconds);
                s.peak[i] = Math.Max(s.peak[i], s.front[i]);
                if (s.front[i] >= end - 0.001f) { s.fate[i] = 2; s.droop[i] = 1f; }
            }
            else if (s.droop[i] < 0.5f) s.front[i] = Math.Max(First[i], s.front[i] - all * dt / EaseSeconds);
            if (s.fate[i] == 0 && s.droop[i] < 0.35f)
            {
                float more = dt / GrowSeconds[i] * (0.45f + 0.55f * sunlight) * (1f - 0.7f * Lost(i, true));
                s.growth[i] = 0f;
                for (int k = i * Most; k < i * Most + Places[i]; k++)
                {
                    if (s.plants[k] < 0f) continue;
                    s.plants[k] = Math.Min(1f, s.plants[k] + more);
                    s.growth[i] = Math.Max(s.growth[i], s.plants[k]);
                }
            }
        }

        /// <summary>Tưới một bình. Cây đã mất hơn nửa số lá thì có khi không gượng lại được nữa.</summary>
        public void Water(int i)
        {
            State.water[i] = Clamp01(State.water[i] + 0.75f);
            float lost = Lost(i, false);
            if (State.fate[i] == 0 && lost > 0.55f && random.NextDouble() < (lost - 0.55f) / 0.45f * 0.75f) State.fate[i] = 1;
        }

        /// <summary>Nhổ hết, để lại luống trống.</summary>
        public void Clear(int i)
        {
            for (int k = i * Most; k < i * Most + Most; k++) State.plants[k] = -1f;
            State.growth[i] = State.droop[i] = 0f;
            State.front[i] = State.peak[i] = First[i];
            State.fate[i] = 0;
        }

        private static float[] Fit(float[] a, float fill)
        {
            if (a == null || a.Length != Count)
            {
                a = new float[Count];
                for (int i = 0; i < Count; i++) a[i] = fill;
            }
            for (int i = 0; i < Count; i++) a[i] = Clamp01(a[i]);
            return a;
        }

        private static float Toward(float from, float to, float step) { return from < to ? Math.Min(to, from + step) : Math.Max(to, from - step); }
        private static float Clamp01(float v) { return v < 0f ? 0f : v > 1f ? 1f : v; }
    }
}
