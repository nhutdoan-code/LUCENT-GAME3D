using System;

namespace Lucent
{
    /// <summary>
    /// Con sẻ thông vàng nghĩ gì. Nó bay từ rừng tới đậu trên cột rào, thấy người ngồi yên thì xuống đất kiếm ăn.
    /// Mỗi lần được yên ổn nó lại quen thêm một chút, và lần sau tới gần hơn. Chạy lại gần thì nó bay mất.
    /// </summary>
    public class BirdMind
    {
        public enum Doing { Away, Flying, Perched, Foraging }

        private const float FlySpeed = 6.2f;
        private const float SecondsToTrust = 200f; // tổng số giây kiếm ăn cạnh người chơi để quen hẳn

        private readonly P3[] perches;
        private readonly Random random;
        private readonly float shyness; // con thứ hai nhát hơn một chút

        private P3 from, to;
        private float flown, flightSeconds, arc;
        private bool landsOnGround, leaving;
        private float wait, hopTime = 1f, forageLeft, headLeft;
        private P3 hopFrom, hopTo;
        private int perch = -1, visits;

        public Doing State { get; private set; }
        public P3 Position { get; private set; }
        public float Yaw { get; private set; }
        public float Pitch { get; private set; }      // độ, dương là ngẩng lên
        public float HeadYaw { get; private set; }
        public float HeadPitch { get; private set; }
        public float WingAngle { get; private set; }  // độ, chỉ dùng khi bay
        public float Bounce { get; private set; }     // độ cao của cú nhảy, mét
        public bool Sings { get; private set; }       // true đúng một lần mỗi khi cất tiếng
        public bool WingsOpen { get { return State == Doing.Flying && flap < 0.62f; } }

        /// <summary>0 là lạ, 1 là quen hẳn.</summary>
        public float Trust { get; set; }

        /// <summary>Nó vừa rỉa một hạt bồ công anh rồi bay đi: chỗ đậu mà hạt sẽ rơi xuống. Đọc xong thì tự xóa.</summary>
        public P3? DroppedSeed { get; private set; }

        private bool carriesSeed;
        private float flap;

        public BirdMind(P3[] fenceTops, int seed, float shyness)
        {
            perches = fenceTops;
            random = new Random(seed);
            this.shyness = shyness;
            State = Doing.Away;
            wait = Range(6f, 14f);
        }

        public P3? TakeSeed()
        {
            P3? s = DroppedSeed;
            DroppedSeed = null;
            return s;
        }

        /// <summary>Ai tới gần hơn chừng này thì nó bay.</summary>
        public float AlarmDistance(Surroundings s)
        {
            float n = s.Noise;
            if (n <= 0f) return GuestMath.Lerp(2.5f, 0.5f, Trust) + shyness * 0.4f;
            return GuestMath.Lerp(GuestMath.Lerp(4.0f, 2.4f, Trust), 9f, GuestMath.Clamp01((n - 0.35f) / 0.65f)) + shyness;
        }

        /// <summary>Khoảng cách nó thấy dễ chịu khi xuống đất.</summary>
        public float ComfortDistance { get { return GuestMath.Lerp(3.3f, 0.95f, Trust) + shyness * 0.5f; } }

        public void Tick(float dt, Surroundings s)
        {
            Sings = false;
            if (State != Doing.Flying && State != Doing.Away)
            {
                if (s.hush) { Freeze(dt); return; }
                P3 d = s.player - Position;
                if (d.Flat < AlarmDistance(s)) { Startle(s); return; }
            }
            switch (State)
            {
                case Doing.Away: TickAway(dt, s); break;
                case Doing.Flying: TickFlight(dt); break;
                case Doing.Perched: TickPerch(dt, s); break;
                default: TickForage(dt, s); break;
            }
        }

        // Cả rừng im bặt: nó đứng sững, từ từ quay đầu về phía cổng rừng.
        private void Freeze(float dt)
        {
            Bounce = Math.Max(0f, Bounce - dt * 0.4f);
            float turn = GuestMath.Difference(Yaw, GuestMath.GateYaw);
            HeadYaw = GuestMath.TurnTo(HeadYaw, Math.Max(-85f, Math.Min(85f, turn)), dt * 70f);
            if (Math.Abs(turn) > 85f) Yaw = GuestMath.TurnTo(Yaw, GuestMath.GateYaw, dt * 60f);
            HeadPitch = GuestMath.TurnTo(HeadPitch, 6f, dt * 40f);
            Pitch = GuestMath.TurnTo(Pitch, 36f, dt * 40f);
        }

        private void TickAway(float dt, Surroundings s)
        {
            wait -= dt;
            if (wait > 0f || s.hush) return;
            // Chỉ tới khi trời sáng, người chơi ở vườn hoặc ngay ngoài cổng, và không chạy.
            int spot = s.daylight && s.player.z < 14f && s.Noise < 0.7f ? ChoosePerch(s, s.seated) : -1;
            if (spot < 0) { wait = 4f; return; }
            P3 at = perches[spot];
            P3 outward = new P3(at.x, 0f, at.z);
            float far = Math.Max(1f, outward.Flat);
            Position = new P3(at.x + outward.x / far * 13f, 8f + Range(0f, 3f), at.z + outward.z / far * 13f);
            perch = spot;
            visits = 0;
            FlyTo(at, false);
        }

        private int ChoosePerch(Surroundings s, bool inView)
        {
            int best = -1;
            float bestScore = 0f;
            float safe = AlarmDistance(s) + 1.2f;
            for (int i = 0; i < perches.Length; i++)
            {
                if (i == perch) continue;
                P3 d = perches[i] - s.player;
                float away = d.Flat;
                if (away < safe || away > 18f) continue;
                if (State != Doing.Away && CrossesHouse(Position, perches[i])) continue;
                // Ưa cột gần, và khi người chơi đang ngồi thì ưa cột nằm trong tầm nhìn.
                float score = 1f / (3f + away) * Range(0.5f, 1f);
                if (inView && Math.Abs(GuestMath.Difference(s.lookYaw, d.Yaw)) > 42f) score *= 0.12f;
                if (score <= bestScore) continue;
                bestScore = score;
                best = i;
            }
            return best;
        }

        // Không bay xuyên qua nhà.
        private static bool CrossesHouse(P3 a, P3 b)
        {
            for (int i = 1; i < 16; i++)
            {
                P3 p = a + (b - a) * (i / 16f);
                if (p.y < 8.5f && GrassGenerator.IsHouse(p.x, p.z)) return true;
            }
            return false;
        }

        private void FlyTo(P3 target, bool ground)
        {
            from = Position;
            to = target;
            landsOnGround = ground;
            float distance = (to - from).Length;
            flightSeconds = Math.Max(0.45f, distance / FlySpeed);
            arc = Math.Min(1.4f, distance * 0.13f);
            flown = 0f;
            flap = 0f;
            Bounce = 0f;
            HeadYaw = 0f;
            State = Doing.Flying;
        }

        private void Startle(Surroundings s)
        {
            if (s.Noise > 0.6f) Trust = Math.Max(0f, Trust - 0.05f);
            Leave(s.player);
        }

        private void Leave(P3 awayFrom)
        {
            P3 d = Position - awayFrom;
            float l = Math.Max(0.01f, d.Flat);
            // Bay lên ngọn cây ngoài rào, chếch sang một bên.
            P3 target = Position;
            for (int i = 0; i < 12; i++)
            {
                float yaw = d.Yaw + Range(-35f, 35f) * (1f + i * 0.4f);
                target = Position + P3.Toward(yaw) * (l < 0.02f ? 14f : Range(13f, 18f));
                target.y = Range(7f, 11f);
                if (!CrossesHouse(Position, target)) break;
            }
            FlyTo(target, false);
            leaving = true;
        }

        private void TickFlight(float dt)
        {
            flown = Math.Min(1f, flown + dt / flightSeconds);
            float t = flown * flown * (3f - 2f * flown) * 0.35f + flown * 0.65f;
            // Kiểu bay của sẻ: vỗ cánh mấy nhịp thì vọt lên, khép cánh thì chúi xuống.
            flap = (flap + dt / 0.55f) % 1f;
            float near = Math.Min(1f, Math.Min(flown, 1f - flown) * 5f);
            P3 before = Position;
            P3 p = from + (to - from) * t;
            p.y += arc * 4f * t * (1f - t) + 0.16f * near * (float)Math.Sin(flap * 6.2832);
            Position = p;
            WingAngle = 12f + 52f * (float)Math.Sin(flown * flightSeconds * 6.2832 * 13);
            // Gần đậu thì xòe cánh hãm lại, thân dựng lên.
            bool braking = !leaving && flown > 0.86f;
            if (braking) flap = 0f;
            P3 v = Position - before;
            if (v.Flat > 0.0001f) Yaw = GuestMath.TurnTo(Yaw, v.Yaw, dt * 900f);
            float climb = v.Length > 0.0001f ? v.y / v.Length * 45f : 0f;
            Pitch = GuestMath.Lerp(Pitch, braking ? 48f : climb, 1f - (float)Math.Exp(-dt * 14));
            HeadPitch = 0f;
            if (flown < 1f) return;

            if (leaving)
            {
                leaving = false;
                State = Doing.Away;
                wait = Range(16f, 34f);
                return;
            }
            Position = to;
            Pitch = 32f;
            if (landsOnGround)
            {
                State = Doing.Foraging;
                forageLeft = Range(16f, 30f);
                hopTime = 1f;
                wait = 0.5f;
            }
            else
            {
                State = Doing.Perched;
                wait = Range(4f, 9f);
                headLeft = 0f;
                if (carriesSeed)
                {
                    carriesSeed = false;
                    DroppedSeed = to;
                }
            }
        }

        private void TickPerch(float dt, Surroundings s)
        {
            LookAround(dt, s, 75f);
            Pitch = GuestMath.TurnTo(Pitch, 34f, dt * 60f);
            wait -= dt;
            if (wait > 0f) return;
            if (!s.daylight || visits >= 4) { Leave(s.player); return; }
            visits++;
            if (s.seated && s.stillFor > 3f && TryLand(s)) return;
            int next = ChoosePerch(s, s.seated);
            if (next < 0) { Leave(s.player); return; }
            perch = next;
            FlyTo(perches[next], false);
        }

        // Xuống đất trước mặt người đang ngồi, cách một quãng nó thấy yên tâm.
        private bool TryLand(Surroundings s)
        {
            for (int i = 0; i < 24; i++)
            {
                P3 p = s.player + P3.Toward(s.lookYaw + Range(-38f, 38f)) * (ComfortDistance + Range(0.3f, 1.2f));
                p.y = GuestMath.GroundAt(p.x, p.z);
                if (!CanStand(p.x, p.z)) continue;
                FlyTo(p, true);
                return true;
            }
            return false;
        }

        private static bool CanStand(float x, float z)
        {
            return Math.Abs(x) < 8.4f && z > -6.5f && z < 9.3f && !GrassGenerator.IsHouse(x, z) && PlantBed.Distance(x, z) > 0.30f && !Brook.Covers(x, z, 0.10f) && !GardenBeds.Covers(x, z, 0.12f) && !OfferingStone.Covers(x, z, 0.12f);
        }

        private void TickForage(float dt, Surroundings s)
        {
            forageLeft -= dt;
            if (s.seated) Trust = Math.Min(1f, Trust + dt / SecondsToTrust);

            if (hopTime < 1f)
            {
                hopTime = Math.Min(1f, hopTime + dt / 0.17f);
                P3 p = hopFrom + (hopTo - hopFrom) * hopTime;
                p.y = GuestMath.GroundAt(p.x, p.z);
                Position = p;
                Bounce = 0.035f * 4f * hopTime * (1f - hopTime);
                Yaw = GuestMath.TurnTo(Yaw, (hopTo - hopFrom).Yaw, dt * 900f);
                Pitch = GuestMath.TurnTo(Pitch, 26f, dt * 260f);
                HeadPitch = GuestMath.TurnTo(HeadPitch, 0f, dt * 400f);
                return;
            }
            Bounce = 0f;
            wait -= dt;
            if (peck > 0f)
            {
                // Mổ hai ba cái liền rồi mới ngẩng lên.
                peck -= dt;
                float k = 0.5f + 0.5f * (float)Math.Sin(peck * 6.2832 * 3.2);
                Pitch = GuestMath.Lerp(4f, -26f, k);
                HeadPitch = GuestMath.Lerp(-14f, -48f, k);
                HeadYaw = GuestMath.TurnTo(HeadYaw, 0f, dt * 300f);
                return;
            }
            Pitch = GuestMath.TurnTo(Pitch, 34f, dt * 170f);
            LookAround(dt, s, 60f);
            if (wait > 0f) return;

            if (forageLeft <= 0f || !s.daylight) { EndForage(s); return; }
            if (random.NextDouble() < 0.45) { peck = Range(0.5f, 1.1f); wait = peck + Range(0.2f, 0.8f); return; }
            Hop(s);
        }

        private float peck;

        private void Hop(Surroundings s)
        {
            // Đã quen hẳn mà cây đang có hạt thì nó nhảy tới tận gốc bồ công anh.
            bool wantsSeed = Trust >= 0.98f && s.ripe && s.seated;
            for (int i = 0; i < 12; i++)
            {
                float yaw;
                if (wantsSeed) yaw = (new P3(PlantBed.CenterX, 0f, PlantBed.CenterZ) - Position).Yaw + Range(-25f, 25f);
                else
                {
                    P3 toPlayer = s.player - Position;
                    // Nhảy quanh quẩn, hơi có xu hướng về đúng khoảng cách dễ chịu.
                    float pull = toPlayer.Flat - ComfortDistance;
                    yaw = pull > 0.25f ? toPlayer.Yaw + Range(-75f, 75f) : pull < -0.1f ? toPlayer.Yaw + 180f + Range(-60f, 60f) : Yaw + Range(-110f, 110f);
                }
                P3 p = Position + P3.Toward(yaw) * Range(0.07f, 0.16f);
                if (!CanStand(p.x, p.z)) continue;
                if ((s.player - p).Flat < AlarmDistance(s) + 0.12f) continue;
                hopFrom = Position;
                hopTo = p;
                hopTime = 0f;
                wait = random.NextDouble() < 0.6 ? 0.05f : Range(0.3f, 1.3f);
                return;
            }
            if (wantsSeed && PlantBed.Distance(Position.x, Position.z) < 0.55f)
            {
                carriesSeed = true;
                peck = 1.2f;
                forageLeft = 0f;
                wait = 1.4f;
                return;
            }
            wait = 0.4f;
            Yaw += Range(-60f, 60f);
        }

        private void EndForage(Surroundings s)
        {
            int next = ChoosePerch(s, true);
            if (next < 0) { carriesSeed = false; Leave(s.player); return; }
            perch = next;
            FlyTo(perches[next], false);
        }

        // Chim quay đầu từng nhịp dứt khoát chứ không xoay đều.
        private void LookAround(float dt, Surroundings s, float range)
        {
            headLeft -= dt;
            if (headLeft <= 0f)
            {
                headLeft = Range(0.35f, 1.7f);
                headTarget = random.NextDouble() < 0.4
                    ? Math.Max(-range, Math.Min(range, GuestMath.Difference(Yaw, (s.player - Position).Yaw)))
                    : Range(-range, range);
                tiltTarget = Range(-10f, 14f);
                if (State == Doing.Perched && random.NextDouble() < 0.22) Sings = true;
            }
            HeadYaw = GuestMath.TurnTo(HeadYaw, headTarget, dt * 620f);
            HeadPitch = GuestMath.TurnTo(HeadPitch, tiltTarget, dt * 260f);
        }

        private float headTarget, tiltTarget;

        private float Range(float a, float b) { return a + (b - a) * (float)random.NextDouble(); }
    }
}
