using System;

namespace Lucent
{
    public enum GrowthStage { Seed, Seedling, Rosette, Bud, Flower, SeedHead }

    /// <summary>Trạng thái của cây, được ghi thẳng vào file lưu.</summary>
    [Serializable]
    public class DandelionState
    {
        public int stage;          // 0..5, xem GrowthStage
        public float progress;     // 0..1 trong giai đoạn hiện tại
        public float water = 60f;  // 0..100
        public float light = 60f;  // 0..100
        public float health = 100f;// 0..100
        public int generation = 1;
        public float fadeLeft;     // số giây cây còn đứng lại sau khi hạt đã bay, 0 là bình thường
    }

    /// <summary>Luật lớn lên của cây. Không phụ thuộc Unity nên có thể kiểm thử riêng.</summary>
    public class DandelionSim
    {
        // Số giây để qua từng giai đoạn khi điều kiện hoàn hảo.
        // Chăm bình thường thì cả vòng khoảng 10 phút.
        private static readonly float[] StageSeconds = { 40f, 75f, 110f, 80f, 175f };

        public const float WaterPerClick = 35f;
        public const float ThirstyBelow = 30f;
        private const float DryBelow = 10f;
        private const float SecondsToDry = 170f;
        private const float SecondsToWilt = 120f;
        private const float SecondsToRecover = 60f;
        private const float LightLagSeconds = 30f;
        private const float MinHealthToGrow = 40f;
        private const float FadeSeconds = 24f;
        private const float AwayDrying = 0.25f;

        public DandelionState State { get; private set; }

        public DandelionSim(DandelionState state)
        {
            State = state ?? new DandelionState();
            State.stage = Clamp(State.stage, 0, 5);
            State.progress = Clamp(State.progress, 0f, 1f);
            State.water = Clamp(State.water, 0f, 100f);
            State.light = Clamp(State.light, 0f, 100f);
            State.health = Clamp(State.health, 0f, 100f);
            State.fadeLeft = Stage == GrowthStage.SeedHead ? Clamp(State.fadeLeft, 0f, FadeSeconds) : 0f;
        }

        public GrowthStage Stage { get { return (GrowthStage)State.stage; } }
        public bool ReadyToRelease { get { return Stage == GrowthStage.SeedHead && !IsFading; } }

        /// <summary>Hạt đã bay, cây cũ đang tàn dần.</summary>
        public bool IsFading { get { return State.fadeLeft > 0f; } }

        /// <summary>0 là vừa thả hạt, 1 là cây đã tàn hết.</summary>
        public float FadeAmount { get { return IsFading ? 1f - State.fadeLeft / FadeSeconds : 0f; } }

        /// <summary>0 đến 5, tăng liên tục. Dùng để vẽ cây.</summary>
        public float Growth { get { return Stage == GrowthStage.SeedHead ? 5f : State.stage + State.progress; } }

        /// <param name="sunlight">Độ nắng hiện tại, 0..1.</param>
        /// <param name="playerAway">Người chơi đang đi khám phá: đất khô chậm hơn nhiều để không bị phạt.</param>
        public void Tick(float dt, float sunlight, bool playerAway = false)
        {
            float drying = playerAway ? AwayDrying : 1f;
            State.water = Clamp(State.water - drying * 100f / SecondsToDry * (0.6f + 0.6f * sunlight) * dt, 0f, 100f);
            float lag = 1f - (float)Math.Exp(-dt / LightLagSeconds);
            State.light += (sunlight * 100f - State.light) * lag;

            if (State.water < DryBelow)
                State.health -= drying * 100f / SecondsToWilt * dt;
            else if (State.water >= ThirstyBelow)
                State.health += 100f / SecondsToRecover * dt;
            State.health = Clamp(State.health, 0f, 100f);

            if (IsFading)
            {
                State.fadeLeft -= dt;
                if (State.fadeLeft <= 0f) StartNextGeneration();
                return;
            }
            if (ReadyToRelease) return;

            State.progress += GrowthSpeed() * dt / StageSeconds[State.stage];
            while (State.progress >= 1f && !ReadyToRelease)
            {
                float extraSeconds = (State.progress - 1f) * StageSeconds[State.stage];
                State.stage++;
                State.progress = ReadyToRelease ? 0f : extraSeconds / StageSeconds[State.stage];
            }
        }

        /// <param name="amount">Độ lớn của mưa nhân với số giây.</param>
        public void Rain(float amount)
        {
            // Mưa thấm đất đến đủ ẩm rồi thôi, không làm úng cây.
            if (State.water < 85f) State.water = Math.Min(85f, State.water + amount * 2.4f);
        }

        public void Water()
        {
            State.water = Clamp(State.water + WaterPerClick, 0f, 100f);
        }

        /// <summary>Hạt bay đi. Cây còn đứng lại một lúc rồi mới sang vòng mới.</summary>
        public void ReleaseSeeds()
        {
            if (ReadyToRelease) State.fadeLeft = FadeSeconds;
        }

        private void StartNextGeneration()
        {
            State.fadeLeft = 0f;
            State.stage = 0;
            State.progress = 0f;
            State.generation++;
        }

        private float GrowthSpeed()
        {
            if (State.health < MinHealthToGrow) return 0f;
            float waterFactor = Clamp(State.water / ThirstyBelow, 0f, 1f);
            float lightFactor = 0.5f + 0.5f * State.light / 100f;
            return waterFactor * lightFactor * State.health / 100f;
        }

        private static float Clamp(float v, float min, float max) { return v < min ? min : v > max ? max : v; }
        private static int Clamp(int v, int min, int max) { return v < min ? min : v > max ? max : v; }
    }
}
