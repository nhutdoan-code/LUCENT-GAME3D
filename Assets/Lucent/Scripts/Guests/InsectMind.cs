using System;
using System.Collections.Generic;

namespace Lucent
{
    /// <summary>
    /// Ong nghệ và bướm. Ong đi từ hoa này sang hoa khác, càng nhiều hoa càng có nhiều ong.
    /// Bướm bay chập chờn quanh vườn, đậu là khép cánh. Trời tối thì cả hai về.
    /// </summary>
    public class InsectMind
    {
        public enum Doing { Away, Flying, Resting }

        private readonly Random random;
        private readonly bool isBee;
        private P3 target, velocity;
        private bool landing, leaving;
        private float timer, phase, lastX = float.NaN, lastZ;

        public Doing State { get; private set; }
        public P3 Position { get; private set; }
        public float Yaw { get; private set; }
        public float Pitch { get; private set; }
        public float Roll { get; private set; }

        /// <summary>Góc cánh so với mặt phẳng ngang, độ.</summary>
        public float WingAngle { get; private set; }

        public InsectMind(bool isBee, int seed)
        {
            this.isBee = isBee;
            random = new Random(seed);
            State = Doing.Away;
            timer = Range(1f, 9f);
        }

        /// <param name="flowers">Những bông đang nở quanh người chơi, điểm đậu là mặt trên bông hoa.</param>
        public void Tick(float dt, Surroundings s, List<P3> flowers)
        {
            phase += dt;
            if (State == Doing.Away)
            {
                timer -= dt;
                if (timer > 0f || !s.daylight || s.hush || isBee && flowers.Count == 0) return;
                P3 start = s.player + P3.Toward(s.lookYaw + Range(-70f, 70f)) * Range(8f, 12f);
                start.y = Range(2f, 4f);
                Position = start;
                velocity = new P3();
                leaving = false;
                State = Doing.Flying;
                Choose(s, flowers);
                return;
            }
            if (State == Doing.Resting) TickRest(dt, s);
            else TickFlight(dt, s, flowers);
        }

        private bool Alarmed(Surroundings s)
        {
            P3 d = s.player - Position;
            float near = isBee ? 0.25f + 0.75f * Math.Max(0f, s.Noise - 0.5f) * 2f : 0.30f + 2.0f * s.Noise;
            return d.Flat < near && s.Noise > 0f;
        }

        private void TickRest(float dt, Surroundings s)
        {
            if (!s.hush) timer -= dt;
            if (isBee)
            {
                // Bò quanh nhụy, cánh xếp dọc lưng.
                if (!s.hush) Yaw += (float)Math.Sin(phase * 1.7) * 55f * dt;
                Pitch = -8f + 5f * (float)Math.Sin(phase * 2.3);
                WingAngle = 14f;
            }
            else
            {
                // Khép cánh, thỉnh thoảng hé ra một chút.
                float open = (float)Math.Max(0, Math.Sin(phase * 0.9) - 0.86) / 0.14f;
                WingAngle = GuestMath.Lerp(86f, 58f, s.hush ? 0f : open);
                Pitch = 8f;
            }
            Roll = 0f;
            if (timer > 0f && !Alarmed(s) && s.daylight) return;
            State = Doing.Flying;
            velocity = new P3(Range(-0.3f, 0.3f), 0.9f, Range(-0.3f, 0.3f));
            timer = 0f;
            landing = false;
            target = Position + new P3(Range(-0.6f, 0.6f), Range(0.3f, 0.7f), Range(-0.6f, 0.6f));
        }

        private void TickFlight(float dt, Surroundings s, List<P3> flowers)
        {
            timer -= dt;
            if (!s.daylight && !leaving)
            {
                leaving = true;
                landing = false;
                target = Position + P3.Toward(Range(0f, 360f)) * 14f;
                target.y = 6f;
            }
            P3 d = target - Position;
            float left = d.Length;
            if (landing && left < 0.012f)
            {
                Position = target;
                State = Doing.Resting;
                timer = isBee ? Range(2.5f, 7f) : Range(6f, 14f);
                return;
            }
            if (leaving && left < 1f)
            {
                State = Doing.Away;
                timer = Range(6f, 14f);
                return;
            }
            if (!landing && !leaving && (left < 0.25f || timer < -6f)) Choose(s, flowers);

            float cruise = isBee ? 1.9f : 1.15f;
            float speed = landing ? Math.Min(cruise, 0.10f + left * (isBee ? 2.2f : 1.5f)) : cruise;
            P3 want = left > 0.0001f ? d * (speed / left) : new P3();
            // Đường bay không thẳng: ong lượn vòng, bướm chập chờn theo nhịp cánh.
            float loose = Math.Min(1f, left * (landing ? 1.4f : 3f));
            float a = (float)phase;
            if (isBee) want = want + new P3((float)Math.Sin(a * 3.1), (float)Math.Sin(a * 4.3 + 1) * 0.5f, (float)Math.Cos(a * 2.7)) * (0.45f * loose);
            else want = want + new P3((float)Math.Sin(a * 2.3) + 0.6f * (float)Math.Sin(a * 5.1), 1.1f * (float)Math.Sin(a * 6.2832 * 2.4), (float)Math.Cos(a * 1.9) + 0.6f * (float)Math.Cos(a * 4.3)) * (0.62f * loose);
            float quick = 1f - (float)Math.Exp(-dt * (isBee ? 7 : 6 + 10 * (1 - loose)));
            velocity = velocity + (want - velocity) * quick;
            P3 p = Position + velocity * dt;
            float ground = GuestMath.GroundAt(p.x, p.z);
            if (!landing && p.y < ground + 0.12f) p.y = ground + 0.12f;
            Position = p;

            if (velocity.Flat > 0.05f) Yaw = GuestMath.TurnTo(Yaw, velocity.Yaw, dt * 420f);
            if (isBee)
            {
                WingAngle = 28f + 48f * (float)Math.Sin(phase * 830);
                Pitch = 12f + 10f * Math.Min(1f, velocity.Flat);
                Roll = 8f * (float)Math.Sin(a * 3.1);
            }
            else
            {
                WingAngle = 26f + 52f * (float)Math.Sin(phase * 6.2832 * 7.2);
                Pitch = 22f + 14f * (float)Math.Sin(a * 6.2832 * 2.4);
                Roll = 16f * (float)Math.Sin(a * 2.3);
            }
        }

        private void Choose(Surroundings s, List<P3> flowers)
        {
            timer = 0f;
            landing = false;
            bool wantsFlower = flowers.Count > 0 && (isBee || random.NextDouble() < 0.45);
            if (wantsFlower)
            {
                for (int i = 0; i < 10; i++)
                {
                    P3 f = flowers[random.Next(flowers.Count)];
                    if ((f - Position).Length > (isBee ? 4.5f : 7f) && i < 7) continue;
                    if (Math.Abs(f.x - lastX) + Math.Abs(f.z - lastZ) < 0.05f) continue;
                    if ((f - s.player).Flat < 0.45f + 1.6f * s.Noise) continue;
                    lastX = f.x;
                    lastZ = f.z;
                    target = f;
                    landing = true;
                    return;
                }
            }
            for (int i = 0; i < 14; i++)
            {
                P3 p = s.player + P3.Toward(s.lookYaw + Range(-65f, 65f)) * Range(1.6f, 6.5f);
                if (GrassGenerator.IsHouse(p.x, p.z) || GrassGenerator.DistanceToWalkable(p.x, p.z) > 1.5f) continue;
                p.y = GuestMath.GroundAt(p.x, p.z) + (isBee ? Range(0.25f, 0.8f) : Range(0.3f, 1.5f));
                if (OfferingStone.Covers(p.x, p.z, 0.10f)) p.y += 0.50f;
                if (GardenBeds.Covers(p.x, p.z, 0.10f)) p.y += 1.45f; // bay trên ngọn đậu, không xuyên qua cây
                target = p;
                return;
            }
            target = Position + new P3(Range(-1f, 1f), 0.2f, Range(-1f, 1f));
        }

        private float Range(float a, float b) { return a + (b - a) * (float)random.NextDouble(); }
    }
}
