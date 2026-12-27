using System;

namespace Lucent
{
    /// <summary>
    /// Giọt nước văng và bong bóng nổi. Giọt bay theo đường ném xiên thật, chạm nước, thành thùng hay mặt đất thì hết.
    /// Văng cao bao nhiêu, bao nhiêu bọt là do lưu lượng và tốc độ lúc nước đập xuống. Không phụ thuộc Unity.
    /// </summary>
    public class SplashSim
    {
        public struct Drop
        {
            public float x, y, z, vx, vy, vz, radius, floor;
            public bool pool; // đang bay trong lòng thùng
        }

        public struct Bubble
        {
            public float x, z, radius, age, life;
        }

        public const int MaxDrops = 620, MaxBubbles = 150;
        private const float PopSeconds = 0.05f;

        public readonly Drop[] drops = new Drop[MaxDrops];
        public readonly Bubble[] bubbles = new Bubble[MaxBubbles];
        public int dropCount, bubbleCount;

        private readonly Random random;
        private float dropDebt, bubbleDebt;

        public SplashSim(int seed) { random = new Random(seed); }

        public void Clear() { dropCount = bubbleCount = 0; }

        /// <summary>Dòng nước đập xuống mặt nước trong thùng.</summary>
        public void StrikePool(float x, float y, float z, float litresPerSecond, float speed, float dt)
        {
            float power = RainWater.ImpactPower(litresPerSecond, speed);
            if (power < 0.0005f) return;
            // Dòng to thì nhiều giọt văng, đập mạnh thì văng cao.
            dropDebt += dt * 620f * (float)Math.Pow(power, 0.75);
            float mean = 0.010f + 0.052f * (float)Math.Sqrt(power);
            for (; dropDebt >= 1f; dropDebt--) Throw(x, y, z, mean, 0.010f + 0.014f * power, 0.0008f, 0.0034f, y, true);
            // Dòng rơi nhanh kéo không khí xuống theo, không khí trồi lên thành bong bóng.
            float entrained = speed > 1.2f ? power : 0f;
            bubbleDebt += dt * 85f * (float)Math.Pow(entrained, 0.6);
            for (; bubbleDebt >= 1f; bubbleDebt--) Blow(x, z, 0.014f + 0.030f * power, 1f);
        }

        /// <summary>Một giọt lẻ rơi xuống mặt nước: vài hạt văng lên, có khi để lại một bong bóng.</summary>
        public void Plop(float x, float y, float z, float strength, bool pool)
        {
            int count = 2 + (int)(3f * strength * Next());
            for (int i = 0; i < count; i++) Throw(x, y, z, 0.008f + 0.022f * strength, 0.003f, 0.0004f, 0.0011f + 0.0006f * strength, y, pool);
            if (pool && Next() < 0.35f * strength) Blow(x, z, 0.004f, 0.6f);
        }

        /// <summary>Nước tưới xuống đất: hạt nhỏ, văng thấp, không có bọt.</summary>
        public void StrikeSoil(float x, float y, float z, float spread, int count)
        {
            for (int i = 0; i < count; i++)
                Throw(x + Spread(spread), y, z + Spread(spread), 0.009f, 0.002f, 0.0005f, 0.0013f, y - 0.01f, false);
        }

        private void Throw(float x, float y, float z, float meanHeight, float width, float minRadius, float maxRadius, float floor, bool pool)
        {
            if (dropCount >= MaxDrops) return;
            // Phần lớn văng thấp, lâu lâu mới có hạt vọt cao: phân bố mũ. Hạt nhỏ mới bay cao được.
            float height = Math.Min(meanHeight * 4.5f, -meanHeight * (float)Math.Log(1f - 0.995f * Next()));
            float up = (float)Math.Sqrt(2f * RainWater.Gravity * Math.Max(height, 0.002f));
            float a = Next() * 6.2832f, lean = 0.12f + 0.42f * Next();
            float size = Next();
            float radius = minRadius + (maxRadius - minRadius) * size * size * Math.Max(0.35f, 1f - height / (meanHeight * 5f));
            drops[dropCount++] = new Drop
            {
                x = x + (float)Math.Sin(a) * width * Next(), y = y + 0.001f, z = z + (float)Math.Cos(a) * width * Next(),
                vx = (float)Math.Sin(a) * up * lean, vy = up, vz = (float)Math.Cos(a) * up * lean, radius = radius, floor = floor, pool = pool
            };
        }

        private void Blow(float x, float z, float width, float sizeScale)
        {
            if (bubbleCount >= MaxBubbles) return;
            float a = Next() * 6.2832f, d = width * (0.4f + 0.8f * Next()), s = Next();
            bubbles[bubbleCount++] = new Bubble
            {
                x = x + (float)Math.Sin(a) * d, z = z + (float)Math.Cos(a) * d,
                radius = (0.0016f + 0.0075f * s * s * s) * sizeScale,
                // Bong bóng to màng mỏng, vỡ sớm hơn.
                life = (0.25f + 1.9f * Next() * Next()) * (1.25f - 0.6f * s)
            };
        }

        /// <param name="surface">Độ cao mặt nước trong thùng.</param>
        /// <param name="sourceX">Chỗ nước đổ, bong bóng bị đẩy dạt ra từ đây.</param>
        /// <param name="push">Dòng đổ mạnh chừng nào, 0..1.</param>
        public void Tick(float dt, float surface, float sourceX, float sourceZ, float push)
        {
            for (int i = 0; i < dropCount; i++)
            {
                Drop d = drops[i];
                d.vy -= RainWater.Gravity * dt;
                // Sức cản không khí hãm hạt nhỏ rõ hơn hạt to.
                float drag = Math.Max(0f, 1f - dt * 0.0011f / d.radius);
                d.vx *= drag; d.vz *= drag;
                d.x += d.vx * dt; d.y += d.vy * dt; d.z += d.vz * dt;
                bool gone = d.y <= d.floor;
                if (d.pool)
                {
                    float dx = d.x - RainSpots.BarrelX, dz = d.z - RainSpots.BarrelZ, r = (float)Math.Sqrt(dx * dx + dz * dz);
                    if (d.y < RainSpots.BarrelRim) gone |= r > RainSpots.WaterRadius(d.y) - d.radius;
                    else if (r > RainSpots.BarrelRadius) { d.pool = false; d.floor = 0f; } // văng ra ngoài miệng thùng, rơi tới đất
                }
                if (gone) drops[i--] = drops[--dropCount];
                else drops[i] = d;
            }

            float wall = RainSpots.WaterRadius(surface);
            for (int i = 0; i < bubbleCount; i++)
            {
                Bubble b = bubbles[i];
                b.age += dt;
                if (b.age >= b.life + PopSeconds) { bubbles[i--] = bubbles[--bubbleCount]; continue; }
                float dx = b.x - sourceX, dz = b.z - sourceZ, d = Math.Max(0.004f, (float)Math.Sqrt(dx * dx + dz * dz));
                float v = push * 0.16f * (float)Math.Exp(-d / 0.09f) + 0.006f;
                b.x += dx / d * v * dt; b.z += dz / d * v * dt;
                float cx = b.x - RainSpots.BarrelX, cz = b.z - RainSpots.BarrelZ, c = (float)Math.Sqrt(cx * cx + cz * cz), most = wall - b.radius - 0.002f;
                if (c > most) { b.x = RainSpots.BarrelX + cx / c * most; b.z = RainSpots.BarrelZ + cz / c * most; }
                bubbles[i] = b;
            }
        }

        /// <summary>Lúc vỡ, bong bóng phồng nhẹ rồi biến mất trong một phần hai mươi giây.</summary>
        public static void Look(Bubble b, out float radius, out float clear)
        {
            float pop = Math.Max(0f, (b.age - b.life) / PopSeconds), born = Math.Min(1f, b.age / 0.06f);
            radius = b.radius * (0.4f + 0.6f * born) * (1f + 0.25f * pop);
            clear = 1f - pop;
        }

        private float Next() { return (float)random.NextDouble(); }
        private float Spread(float r) { return (Next() + Next() - 1f) * r; }
    }
}
