using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Bình tưới: múc nước ở thùng, xách về, nghiêng tưới cho cây rồi đặt xuống cạnh ụ đất.
    /// </summary>
    public class WaterCan : MonoBehaviour
    {
        private const float ReachBarrel = 1.55f;
        private const float CarryHeight = 0.48f;
        private const float MoveSeconds = 0.65f, PourSeconds = 3.0f, FillSeconds = 2.1f;
        private static readonly Vector3 Rose = new Vector3(0f, 0.215f, 0.275f); // bông sen, khớp với ROSE trong build_rain.py
        private const float Tilt = 50f;

        // Bông sen có 48 lỗ, mỗi lỗ rộng 2,2 mm; nước trong bình cao hơn bông sen chừng 7 phân nên phun ra 1,15 m/s.
        private const float HoleRadius = 0.0011f, JetSpeed = 1.15f;
        private const float RoseHeight = 0.42f; // bông sen cách mặt đất
        private static readonly Vector3 Face = new Vector3(0f, 0.634f, 0.773f); // hướng mặt bông sen khi bình đứng thẳng

        private static readonly int BeatId = Shader.PropertyToID("_Beat");
        private static readonly int SinceId = Shader.PropertyToID("_Since");
        private static readonly int StoppedId = Shader.PropertyToID("_Stopped");

        private enum Doing { Resting, Pouring, Carried, Filling, PuttingDown }

        [Header("Do menu Lucent > M5.8 gán")]
        public GameController game;
        public Transform can;
        public MeshRenderer stream;
        public AudioClip pourSound;

        private Doing doing;
        private float time;
        private bool given;
        private float beat, hits;
        private bool atBrook;
        private Vector3 fromPosition, dip;
        private Quaternion fromRotation;
        private Material streamMaterial;
        private AudioSource sound;

        private WeatherSim Weather { get { return game.Weather; } }

        public bool IsBusy { get { return doing == Doing.Pouring || doing == Doing.Filling; } }

        private static Vector3 RestPosition { get { return new Vector3(RainSpots.CanX, WalkMap.HeightAt(RainSpots.CanX, RainSpots.CanZ), RainSpots.CanZ); } }
        private static Quaternion RestRotation { get { return Quaternion.Euler(0f, 128f, 0f); } }

        private void Awake()
        {
            streamMaterial = stream.material;
            float rate = JetSpeed / (9.01f * HoleRadius);
            streamMaterial.SetFloat("_Radius", HoleRadius);
            streamMaterial.SetFloat("_Speed", JetSpeed);
            streamMaterial.SetFloat("_Rate", rate);
            streamMaterial.SetFloat("_Rough", 0.12f);
            streamMaterial.SetFloat("_Last", 0.42f);
            stream.enabled = false;
            // Shader tự tính chỗ nước bay tới, nên báo khung rộng để dòng nước không bị bỏ vẽ.
            stream.GetComponent<MeshFilter>().mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 4f);
            sound = can.gameObject.AddComponent<AudioSource>();
            sound.clip = pourSound;
            sound.loop = true;
            sound.playOnAwake = false;
            sound.spatialBlend = 1f;
            sound.rolloffMode = AudioRolloffMode.Linear;
            sound.minDistance = 0.6f;
            sound.maxDistance = 9f;
            sound.pitch = 1.35f;
        }

        private void OnDestroy() { if (streamMaterial != null) Destroy(streamMaterial); }

        /// <summary>Vừa nạp game hoặc chơi lại: bình đứng cạnh cây.</summary>
        public void Restore()
        {
            stream.enabled = false;
            if (sound != null) sound.Stop();
            Rest();
        }

        private void Rest()
        {
            doing = Doing.Resting;
            can.SetPositionAndRotation(RestPosition, RestRotation);
            game.player.Map.SetCan(true);
        }

        /// <returns>false nếu chưa tưới được.</returns>
        public bool Pour()
        {
            if (IsBusy) return false;
            if (!Weather.UseCan())
            {
                game.Say("Bình tưới đã cạn. Có thùng hứng nước mưa ở góc phải nhà.");
                return false;
            }
            Begin(Doing.Pouring);
            return true;
        }

        private void Begin(Doing next)
        {
            doing = next;
            time = 0f;
            given = false;
            fromPosition = can.position;
            fromRotation = can.rotation;
            if (next != Doing.Pouring) game.player.Map.SetCan(false);
        }

        public bool IsAtBarrel
        {
            get
            {
                if (game.player.IsSeated) return false;
                Transform eye = Camera.main.transform;
                Vector3 to = new Vector3(RainSpots.BarrelX, 0.75f, RainSpots.BarrelZ) - eye.position;
                float angle = Vector3.Angle(eye.forward, to);
                to.y = 0f;
                return to.magnitude < ReachBarrel && angle < 38f && eye.position.y < 1.9f;
            }
        }

        /// <summary>Đứng ở bờ suối trong sân và nhìn xuống nước.</summary>
        public bool IsAtBrook
        {
            get
            {
                if (game.player.IsSeated || !WalkMap.BrookFlows || game.player.IsNearPlant) return false;
                Transform eye = Camera.main.transform;
                Vector3 at;
                return eye.forward.y < -0.45f && FindDip(eye, out at);
            }
        }

        public bool IsAtWater { get { return IsAtBarrel || IsAtBrook; } }

        // Chỗ nhúng bình: tim suối, ngang tầm chỗ đang nhìn.
        private static bool FindDip(Transform eye, out Vector3 at)
        {
            Vector3 look = eye.position + eye.forward * (eye.position.y / Mathf.Max(0.2f, -eye.forward.y));
            // Cứ hai mét có một chỗ lòng suối trống đá cuội, xem cobbles() trong build_brook.py.
            float z = 2f * Mathf.Round(Mathf.Clamp(look.z, -7f, 20f) / 2f);
            at = new Vector3(Brook.CenterX(z), Brook.BedY(z), z);
            Vector3 toLook = at - look, toEye = at - eye.position;
            toLook.y = toEye.y = 0f;
            return toLook.magnitude < 1.5f && toEye.magnitude < 1.9f;
        }

        public string Hint()
        {
            if (Weather != null && !IsBusy && !IsAtBarrel && IsAtBrook)
                return Weather.CanFillAtBrook ? "Nhấn E để múc nước suối." : null;
            if (Weather == null || IsBusy || !IsAtBarrel) return null;
            string left = "Trong thùng có khoảng " + Mathf.RoundToInt(Weather.BarrelLitres) + " lít nước mưa.";
            if (Weather.State.can >= WeatherSim.CanSize) return left + " Bình tưới đang đầy.";
            return Weather.CanFill ? left + " Nhấn E để múc đầy bình." : "Thùng cạn rồi. Đợi trời mưa.";
        }

        private void LateUpdate()
        {
            if (game == null || Weather == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            time += dt;
            if (!game.story.notebook.IsOpen && Input.GetKeyDown(KeyCode.E) && !IsBusy
                && (IsAtBarrel ? Weather.CanFill : IsAtBrook && Weather.CanFillAtBrook))
            {
                atBrook = !IsAtBarrel && FindDip(Camera.main.transform, out dip);
                if (doing == Doing.Resting)
                {
                    Quaternion turn;
                    Vector3 hand = Hand(out turn);
                    can.SetPositionAndRotation(hand, turn);
                }
                Begin(Doing.Filling);
            }

            switch (doing)
            {
                case Doing.Resting:
                    // Đứng dậy với chiếc bình cạn thì xách nó theo.
                    if (!game.player.IsSeated && Weather.State.can == 0 && !game.player.IsOutsideGate && !IsNearSpot(1.6f) && IsNearSpot(3f)) Begin(Doing.Carried);
                    break;
                case Doing.Pouring: Pouring(); break;
                case Doing.Filling: if (atBrook) Dipping(); else Filling(); break;
                case Doing.Carried: Carry(); break;
                case Doing.PuttingDown:
                    Fly(fromPosition, fromRotation, RestPosition, RestRotation, time / MoveSeconds, 0.30f);
                    if (time >= MoveSeconds) Rest();
                    break;
            }
        }

        private bool IsNearSpot(float distance)
        {
            Vector3 to = Camera.main.transform.position - RestPosition;
            to.y = 0f;
            return to.magnitude < distance;
        }

        private void Carry()
        {
            if (game.player.IsOutsideGate) { Rest(); return; } // ra khỏi cổng thì để bình lại chỗ cây
            bool full = Weather.State.can > 0;
            if (full && (game.player.IsSeated || IsNearSpot(1.5f))) { Begin(Doing.PuttingDown); return; }
            Quaternion turn;
            Vector3 at = Hand(out turn);
            Fly(fromPosition, fromRotation, at, turn, time / MoveSeconds, 0.12f);
        }

        // Bình xách bên tay trái, ngang đùi: nhìn xuống mới thấy.
        private Vector3 Hand(out Quaternion turn)
        {
            Transform eye = Camera.main.transform;
            Quaternion body = Quaternion.Euler(0f, eye.eulerAngles.y, 0f);
            turn = body * Quaternion.Euler(0f, -20f, 0f);
            Vector3 at = eye.position + body * new Vector3(-0.24f, 0f, 0.05f);
            at.y = eye.position.y - 1.62f + CarryHeight;
            return at;
        }

        private void Pouring()
        {
            // Nghiêng về phía gốc cây, nước rơi xuống đất cạnh cuống chứ không dội vào hoa.
            // Cây đã xòe lá thì nước đập vào lá, không lọt xuyên xuống đất.
            float leaves = 0.028f * Mathf.InverseLerp(1.4f, 2.6f, game.Plant.Growth);
            Vector3 soil = new Vector3(PlantBed.CenterX + 0.07f, 0.05f + leaves, PlantBed.CenterZ - 0.05f);
            Vector3 toward = new Vector3(PlantBed.CenterX - RainSpots.CanX, 0f, PlantBed.CenterZ - RainSpots.CanZ).normalized;
            Quaternion level = Quaternion.LookRotation(toward), tilted = level * Quaternion.Euler(Tilt, 0f, 0f);
            // Tia nước bay theo đường cong, nên bông sen phải lùi lại đúng bằng quãng nước bay tới trước.
            Vector3 jet = tilted * Face * JetSpeed;
            float falls = RainWater.FallSeconds(RoseHeight, -jet.y);
            Vector3 rose = soil - new Vector3(jet.x, 0f, jet.z) * falls + Vector3.up * RoseHeight;
            Vector3 above = rose - tilted * Rose;

            float start = MoveSeconds, end = start + PourSeconds;
            if (time < start)
                Fly(fromPosition, fromRotation, above, Quaternion.Slerp(level, tilted, Mathf.SmoothStep(0f, 1f, time / start * 2f - 1f)), time / start, 0.16f);
            else if (time < end) can.SetPositionAndRotation(above, tilted);
            else Fly(above, tilted, RestPosition, RestRotation, (time - end) / MoveSeconds, 0.16f);

            stream.transform.SetPositionAndRotation(rose, tilted);
            stream.enabled = time > start && time < end + 0.45f;
            beat = Mathf.Repeat(beat + JetSpeed / (9.01f * HoleRadius) * Mathf.Min(Time.unscaledDeltaTime, 0.05f), 4096f);
            streamMaterial.SetFloat(BeatId, beat);
            streamMaterial.SetFloat("_Floor", soil.y);
            streamMaterial.SetFloat(SinceId, time - start);
            streamMaterial.SetFloat(StoppedId, time - end);
            if (time > start + falls && time < end + falls && game.rain != null)
            {
                hits += Mathf.Min(Time.unscaledDeltaTime, 0.05f) * 260f;
                int now = (int)hits;
                hits -= now;
                game.rain.WetSoil(soil, 0.075f, now);
            }
            bool heard = time > start + 0.2f && time < end + 0.2f;
            sound.volume = 0.30f;
            if (heard && !sound.isPlaying) sound.Play();
            if (!heard && sound.isPlaying) sound.Stop();

            if (!given && time > start + 0.5f)
            {
                given = true;
                game.OnWatered();
            }
            if (time >= end + MoveSeconds) Rest();
        }

        private void Filling()
        {
            float water = RainSpots.WaterHeight(Weather.State.barrel);
            Quaternion turn = Quaternion.Euler(0f, 60f, 0f);
            // Bình dài hơn thân: lùi lại một chút để cả vòi lẫn quai lọt lòng thùng.
            Vector3 center = new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ) - turn * Vector3.forward * 0.09f;
            Vector3 above = center + Vector3.up * (RainSpots.BarrelRim + 0.05f), dipped = center + Vector3.up * Mathf.Max(0.12f, water - 0.17f);
            const float a = 0.65f, b = 1.05f, c = 1.45f;
            if (time < a) Fly(fromPosition, fromRotation, above, turn, time / a, 0.35f);
            else if (time < b) can.SetPositionAndRotation(Vector3.Lerp(above, dipped, Smooth((time - a) / (b - a))), turn);
            else if (time < c)
            {
                if (!given) { given = true; Weather.Fill(); game.SaveNow(); game.Say("Bình tưới đã đầy."); }
                can.SetPositionAndRotation(Vector3.Lerp(dipped, above, Smooth((time - b) / (c - b))), turn);
            }
            else
            {
                Quaternion held;
                Vector3 hand = Hand(out held);
                Fly(above, turn, hand, held, (time - c) / (FillSeconds - c), 0.35f);
            }
            if (time < FillSeconds) return;
            Begin(Doing.Carried);
            time = MoveSeconds;
        }

        // Suối nông hơn chiều cao bình, nên phải ngả bình nằm xuống, miệng quay ngược dòng cho nước tràn vào.
        private void Dipping()
        {
            float slope = Brook.Slope(dip.z);
            Vector3 upstream = new Vector3(slope, 0f, 1f).normalized, side = Vector3.Cross(Vector3.up, upstream);
            Quaternion level = Quaternion.LookRotation(side), lying = Quaternion.AngleAxis(74f, side) * level;
            if (Vector3.Dot(lying * Vector3.up, upstream) < 0f) lying = Quaternion.AngleAxis(-74f, side) * level;
            Vector3 low = dip + Vector3.up * DipHeight - lying * Vector3.up * 0.10f, high = low + Vector3.up * 0.42f;
            const float a = 0.65f, b = 1.05f, c = 1.60f;
            if (time < a) Fly(fromPosition, fromRotation, high, level, time / a, 0.20f);
            else if (time < b) can.SetPositionAndRotation(Vector3.Lerp(high, low, Smooth((time - a) / (b - a))), Quaternion.Slerp(level, lying, Smooth((time - a) / (b - a))));
            else if (time < c)
            {
                if (!given) { given = true; Weather.FillAtBrook(); game.SaveNow(); game.Say("Bình tưới đã đầy."); }
                float t = Smooth((time - b - 0.15f) / (c - b - 0.15f));
                can.SetPositionAndRotation(Vector3.Lerp(low, high, t), Quaternion.Slerp(lying, level, t));
            }
            else
            {
                Quaternion held;
                Vector3 hand = Hand(out held);
                Fly(high, level, hand, held, (time - c) / (FillSeconds - c), 0.12f);
            }
            if (time < FillSeconds) return;
            Begin(Doing.Carried);
            time = MoveSeconds;
        }

        private const float DipHeight = 0.130f; // tâm bình cách đáy suối

        // Nhấc lên rồi mới đưa sang, để bình không quệt vào cây hay thành thùng.
        private void Fly(Vector3 from, Quaternion turnFrom, Vector3 to, Quaternion turnTo, float t, float lift)
        {
            t = Smooth(t);
            Vector3 p = Vector3.Lerp(from, to, t);
            p.y += lift * 4f * t * (1f - t);
            can.SetPositionAndRotation(p, Quaternion.Slerp(turnFrom, turnTo, t));
        }

        private static float Smooth(float t) { return Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t)); }
    }
}
