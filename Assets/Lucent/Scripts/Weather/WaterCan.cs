using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Bình tưới: múc nước ở thùng, xách về, nghiêng tưới cho cây rồi đặt xuống cạnh ụ đất.
    /// </summary>
    public class WaterCan : MonoBehaviour
    {
        private const float ReachBarrel = 1.55f;
        private const float CarryHeight = 0.492f;
        private const float PourSeconds = 3.0f, FillSeconds = 3.5f;
        private const float DipFrom = 1.05f, DipAt = 1.75f, DipEnd = 2.55f; // đưa tới nơi, nhúng xong, nhấc lên xong
        private static readonly Vector3 Rose = new Vector3(0f, 0.215f, 0.275f); // bông sen, khớp với ROSE trong build_rain.py

        // Bông sen có 48 lỗ, mỗi lỗ rộng 2,2 mm; nước trong bình cao hơn bông sen chừng 7 phân nên phun ra 1,15 m/s.
        private const float HoleRadius = 0.0011f, JetSpeed = 1.15f;
        private const float SeatedRose = 0.25f, StandingRose = 0.50f; // bông sen cách mặt đất

        // Tim quai từ đỉnh vòng xuống đoạn đứng phía sau, in ra từ build_hands.py. Xách thì nắm trên đỉnh, nghiêng tưới thì nắm phía sau.
        private static readonly Vector3[] Grip =
        {
            new Vector3(0f, 0.2570f, 0.0112f), new Vector3(0f, 0.2648f, -0.0185f), new Vector3(0f, 0.2635f, -0.0524f), new Vector3(0f, 0.2558f, -0.0858f),
            new Vector3(0f, 0.2405f, -0.1178f), new Vector3(0f, 0.2201f, -0.1381f), new Vector3(0f, 0.1924f, -0.1399f), new Vector3(0f, 0.1642f, -0.1360f)
        };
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
        private float dipYaw; // vòi bình hướng ra xa người khi múc ở thùng
        private Vector3 fromPosition, dip;
        private Quaternion fromRotation;
        private Material streamMaterial;
        private AudioSource sound;

        private WeatherSim Weather { get { return game.Weather; } }

        /// <summary>Bình đang được cầm: tay phải ở trên quai.</summary>
        public bool NeedsHand { get { return doing == Doing.Pouring ? forBed || time < SetDownAt : doing != Doing.Resting; } }

        private const float Upright = 0.85f; // dựng bình lên rồi mới đưa về chỗ

        // Bình đầy thì nhấc chậm hơn bình cạn.
        private float moveSeconds = 0.9f;
        private float SetDownAt { get { return moveSeconds + PourSeconds + Upright + moveSeconds; } }
        private const float LongestWait = 3.4f; // đợi người bước tới và tay nắm quai; quá lâu thì thôi, khỏi kẹt

        /// <summary>Đang thò bình vào thùng: người phải đứng sát, tay thả thẳng xuống.</summary>
        public bool IsInBarrel { get { return doing == Doing.Filling && !atBrook && !waiting && time > DipFrom * 0.4f && time < DipEnd; } }

        /// <summary>Tay sắp phải với tới đâu, để người nghiêng tới từ trước.</summary>
        /// <returns>false nếu cứ đứng thẳng là được.</returns>
        public bool LeansTo(Vector3 grip, out Vector3 at)
        {
            at = grip;
            if (waiting && doing != Doing.Filling && !fromCarry) return true;
            switch (doing)
            {
                case Doing.Pouring:
                    if (time > moveSeconds * 0.35f && time < moveSeconds + PourSeconds + Upright) at = pourGrip;
                    else if (time >= moveSeconds + PourSeconds + Upright && !forBed) at = RestPosition + Vector3.up * 0.26f;
                    return true;
                case Doing.PuttingDown: at = RestPosition + Vector3.up * 0.26f; return true;
                case Doing.Filling:
                    if (waiting || time > DipEnd) return false;
                    if (atBrook) { at = dip + Vector3.up * (time > DipFrom * 0.9f && time < DipAt + 0.15f ? 0.12f : 0.46f); return true; }
                    // Đưa bình qua miệng thùng trước, rồi mới cúi xuống theo mực nước.
                    bool deep = time > DipFrom * 0.85f && time < DipAt + 0.1f;
                    float low = Mathf.Max(0.18f, RainSpots.WaterHeight(Weather.State.barrel) - 0.17f);
                    at = new Vector3(RainSpots.BarrelX, (deep ? low : RainSpots.BarrelRim + 0.05f) + 0.26f, RainSpots.BarrelZ);
                    return true;
                default: return time < moveSeconds * 0.3f;
            }
        }

        private Vector3 pourGrip;

        /// <summary>Người quay nghiêng so với chỗ làm việc bao nhiêu độ. Ở suối thì quỳ nghiêng, tay phải thò xuống nước.</summary>
        public float SideOn { get { return IsAtWaterLevel && !waiting ? -5f : 0f; } }

        public bool IsPouring { get { return doing == Doing.Pouring; } }

        /// <summary>Đang múc ở suối: quỳ xuống, người gần nước hơn.</summary>
        public bool IsAtWaterLevel { get { return doing == Doing.Filling && atBrook; } }

        /// <summary>0 là nắm trên đỉnh quai, 1 là nắm đoạn đứng phía sau.</summary>
        private float slide;

        /// <summary>Tay đang trượt dọc quai.</summary>
        public float Slipping { get { return 4f * slide * (1f - slide); } }

        /// <summary>Bình nặng chừng nào: 0 là nhấc nhẹ tênh, 1 là đầy nước.</summary>
        public float Load { get { return waiting ? 0f : 0.3f + 0.7f * Weather.State.can / WeatherSim.CanSize; } }

        /// <summary>Chỗ người đang hướng tới.</summary>
        public Vector3 WorkPoint
        {
            get
            {
                if (doing == Doing.Filling) return atBrook ? dip : new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ);
                return doing == Doing.Pouring && !waiting && (forBed || time < moveSeconds + PourSeconds + Upright) ? Target : RestPosition;
            }
        }

        /// <summary>Chỗ tay nắm trên quai và hướng ngón cái.</summary>
        public void Handle(out Vector3 at, out Vector3 thumb)
        {
            float s = Mathf.Lerp(1f, 5.6f, slide);
            int i = Mathf.Min((int)s, Grip.Length - 2);
            Vector3 p = Vector3.Lerp(Grip[i], Grip[i + 1], s - i);
            // Hướng quai lấy trên cả bề rộng bàn tay, vì quai cong.
            Vector3 way = Along(s - 1.1f) - Along(s + 1.1f);
            at = can.TransformPoint(p);
            thumb = can.TransformDirection(way.normalized);
        }

        /// <summary>Bình đi theo bàn tay đang nắm nó.</summary>
        public void Follow(Vector3 by) { can.position += by; }

        /// <summary>Tim quai quanh chỗ nắm, tính trong khung của bàn tay. Shader da dựa vào đây để thịt ép quanh quai, không bao giờ xuyên qua.</summary>
        public void Pipe(Transform rig, Transform hand, Material skin, int[] ids)
        {
            float s = Mathf.Lerp(1f, 5.6f, slide), nearest = 9f;
            Vector3 grip = Along(s);
            int mid = 0;
            for (int i = 0; i < Rod.Length / 2; i++)
            {
                float d = (Rod[2 * i] - grip.y) * (Rod[2 * i] - grip.y) + (Rod[2 * i + 1] - grip.z) * (Rod[2 * i + 1] - grip.z);
                if (d < nearest) { nearest = d; mid = i; }
            }
            int first = Mathf.Max(0, Mathf.Min(mid - ids.Length / 2, Rod.Length / 2 - ids.Length));
            Quaternion away = Quaternion.Inverse(hand.localRotation); // rig soi gương cho tay phải, nên đi qua rig trước
            for (int i = 0; i < ids.Length; i++)
            {
                Vector3 p = rig.InverseTransformPoint(can.TransformPoint(new Vector3(0f, Rod[2 * (first + i)], Rod[2 * (first + i) + 1])));
                p = away * (p - hand.localPosition);
                skin.SetVector(ids[i], new Vector4(p.x, p.y, p.z, RodRadius));
            }
        }

        // Tim quai từ gần miệng trước, lên đỉnh, xuống lưng bình: y, z. Chép từ handle() trong build_rain.py, cách nhau 8 mm.
        private const float RodRadius = 0.0105f;
        private static readonly float[] Rod =
        {
            0.2150f, 0.0521f, 0.2225f, 0.0494f, 0.2294f, 0.0454f, 0.2354f, 0.0401f, 0.2407f, 0.0341f, 0.2456f, 0.0278f,
            0.2503f, 0.0213f, 0.2548f, 0.0147f, 0.2588f, 0.0078f, 0.2619f, 0.0004f, 0.2638f, -0.0073f, 0.2646f, -0.0153f,
            0.2648f, -0.0233f, 0.2646f, -0.0313f, 0.2643f, -0.0393f, 0.2639f, -0.0472f, 0.2632f, -0.0552f, 0.2622f, -0.0631f,
            0.2606f, -0.0710f, 0.2584f, -0.0787f, 0.2556f, -0.0861f, 0.2524f, -0.0935f, 0.2490f, -0.1007f, 0.2455f, -0.1079f,
            0.2419f, -0.1151f, 0.2380f, -0.1220f, 0.2334f, -0.1286f, 0.2277f, -0.1341f, 0.2207f, -0.1378f, 0.2129f, -0.1394f,
            0.2049f, -0.1399f, 0.1969f, -0.1400f, 0.1889f, -0.1398f, 0.1809f, -0.1394f, 0.1730f, -0.1382f, 0.1652f, -0.1363f,
            0.1577f, -0.1336f, 0.1504f, -0.1304f, 0.1431f, -0.1270f, 0.1359f, -0.1235f, 0.1288f, -0.1200f, 0.1217f, -0.1163f,
            0.1148f, -0.1122f, 0.1081f, -0.1079f, 0.1016f, -0.1031f, 0.0954f, -0.0981f
        };

        private static Vector3 Along(float s)
        {
            s = Mathf.Clamp(s, 0f, Grip.Length - 1.001f);
            int i = (int)s;
            return Vector3.Lerp(Grip[i], Grip[i + 1], s - i);
        }

        private bool waiting;
        private float waited;

        public bool IsBusy { get { return doing == Doing.Pouring || doing == Doing.Filling; } }

        private static Vector3 RestPosition { get { return new Vector3(RainSpots.CanX, WalkMap.HeightAt(RainSpots.CanX, RainSpots.CanZ), RainSpots.CanZ); } }

        // Bình đặt xuống thì vòi quay về phía cây, quai quay về phía người.
        private static float HomeYaw { get { return Mathf.Atan2(PlantBed.CenterX - RainSpots.CanX, PlantBed.CenterZ - RainSpots.CanZ) * Mathf.Rad2Deg - 15f; } }
        private float restYaw = float.NaN;
        private Quaternion RestRotation { get { return Quaternion.Euler(0f, float.IsNaN(restYaw) ? HomeYaw : restYaw, 0f); } }

        private void AimRest()
        {
            Vector3 to = RestPosition - game.player.BaseEye;
            restYaw = HomeYaw + Mathf.Clamp(Mathf.DeltaAngle(HomeYaw, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg - 95f), -80f, 80f);
        }

        // Đang tưới cho luống trồng: chỗ rót, bông sen cao chừng nào, và việc phải làm khi nước đã chạm đất.
        private bool forBed;
        private Vector3 bedAt;
        private float bedRose;
        private System.Action soaked;

        private Vector3 Target { get { return forBed ? new Vector3(bedAt.x, 0f, bedAt.z) : new Vector3(PlantBed.CenterX, 0f, PlantBed.CenterZ); } }

        // Tưới: vòi chỉ từ vai phải của người tới gốc cây.
        private Quaternion pourLevel;
        private float roseHeight = SeatedRose, tilt = 40f;

        private void AimPour()
        {
            bool seated = game.player.IsSeated;
            Vector3 to = Target - game.player.BaseEye;
            to.y = 0f;
            Vector3 right = Vector3.Cross(Vector3.up, to.normalized);
            pourLevel = Quaternion.LookRotation((to - right * 0.16f).normalized);
            roseHeight = forBed ? bedRose : seated ? SeatedRose : StandingRose;
            // Nước càng vơi thì càng phải nghiêng bình thêm.
            tilt = 32f + 5f * (WeatherSim.CanSize - 1 - Weather.State.can);
        }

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
            restYaw = float.NaN;
            Rest();
        }

        private void Rest()
        {
            doing = Doing.Resting;
            slide = 0f;
            can.SetPositionAndRotation(RestPosition, RestRotation);
            game.player.Map.SetCan(true);
        }

        /// <returns>false nếu chưa tưới được.</returns>
        public bool Pour()
        {
            if (IsBusy || game.hands != null && game.hands.IsLaying) return false;
            if (doing == Doing.Resting && !IsNearSpot(1.75f))
            {
                game.Say("Bình tưới nằm bên phải chỗ ngồi. Lại gần nó rồi nhấn Q.");
                return false;
            }
            if (!Weather.UseCan())
            {
                game.Say("Bình tưới đã cạn. Có thùng hứng nước mưa ở góc phải nhà.");
                return false;
            }
            forBed = false;
            Begin(Doing.Pouring);
            return true;
        }

        public bool IsCarried { get { return doing == Doing.Carried && !waiting; } }

        /// <summary>Tưới một chỗ trong luống trồng, bình phải đang ở trên tay. Tưới xong vẫn xách bình.</summary>
        public void PourAt(Vector3 at, float rose, System.Action done)
        {
            if (!IsCarried) return;
            if (!Weather.UseCan())
            {
                game.Say("Bình tưới đã cạn. Múc nước ở thùng góc phải nhà hoặc ở suối.");
                return;
            }
            forBed = true;
            bedAt = at;
            bedRose = rose;
            soaked = done;
            Begin(Doing.Pouring);
        }

        private bool keep; // vừa chủ động xách bình đầy lên: đừng tự đặt xuống khi còn đứng cạnh chỗ để bình

        /// <summary>Phím C: xách bình lên, hoặc đặt nó lại cạnh cây.</summary>
        public void PickOrPut()
        {
            if (IsBusy || game.player.IsSeated || game.player.IsOutsideGate || game.hands != null && game.hands.IsLaying) return;
            if (doing == Doing.Resting)
            {
                if (!IsNearSpot(1.75f)) { game.Say("Bình tưới để cạnh cây bồ công anh."); return; }
                keep = true;
                Begin(Doing.Carried);
            }
            else if (IsCarried)
            {
                if (IsNearSpot(2.2f)) Begin(Doing.PuttingDown);
                else game.Say("Chỗ để bình ở cạnh cây bồ công anh.");
            }
        }

        private void Begin(Doing next)
        {
            bool resting = doing == Doing.Resting;
            if (next != Doing.Pouring) forBed = false;
            doing = next;
            time = 0f;
            given = false;
            fromPosition = can.position;
            fromRotation = can.rotation;
            Quaternion held;
            offHand = next == Doing.PuttingDown || next == Doing.Filling ? can.position - Hand(out held) : Vector3.zero;
            waited = 0f;
            fromCarry = !resting && next == Doing.Pouring;
            waiting = game.hands != null && (next == Doing.Pouring || next == Doing.Filling || next == Doing.Carried && resting);
            moveSeconds = 0.80f + 0.25f * Weather.State.can / WeatherSim.CanSize;
            if (next == Doing.PuttingDown) AimRest();
            AimPour();
            if (next != Doing.Pouring) game.player.Map.SetCan(false);
        }

        // Đứng cạnh bình, bình ở phía tay phải.
        private Vector3 BehindCan
        {
            get
            {
                // Vòi chỉ sang trái người: tay úp xuống nắm đỉnh quai mà cổ tay không phải vặn.
                Quaternion turn = RestRotation * Quaternion.Euler(0f, 95f, 0f);
                return RestPosition - turn * new Vector3(0.12f, 0f, 0.54f);
            }
        }

        private Vector3 offHand; // bình đang lệch chỗ xách bao nhiêu lúc bắt đầu, để chuyển tiếp không giật
        private bool fromCarry;
        private float tryAgain;

        // Bước tới, khom xuống, nắm lấy quai rồi bình mới rời chỗ.
        private void Wait(float dt)
        {
            bool near = true;
            if (doing == Doing.Pouring) near = forBed ? game.player.StepCloser(Target, 1.24f) : fromCarry || game.player.StepCloser(BehindCan, 0.10f); // tới luống rồi mới nghiêng bình
            else if (doing == Doing.Carried) near = game.player.StepCloser(RestPosition, 0.62f); // cách xa quá tầm tay thì bước thêm một bước
            else if (doing == Doing.Filling) near = game.player.StepCloser(atBrook ? dip : new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ), atBrook ? 0.80f : 0.76f);
            waited += dt;
            if (waited > LongestWait && !game.hands.HasCan && doing != Doing.Filling && !fromCarry)
            {
                // Tay không với tới: để yên bình ở đó, bình không tự bay lên.
                waiting = false;
                if (doing == Doing.Pouring) { Weather.KeepWater(); game.Say("Chỗ này không với tới bình tưới. Bước lại gần nó rồi nhấn Q."); }
                tryAgain = Time.unscaledTime + 3f;
                Rest();
                return;
            }
            if (near && game.hands.HasCan || waited > LongestWait) { waiting = false; time = 0f; AimPour(); return; }
            time = 0f;
            if (doing == Doing.Filling || fromCarry) // bình đang ở trên tay: đi theo người
            {
                can.SetPositionAndRotation(Hand(out fromRotation), fromRotation);
                fromPosition = can.position;
            }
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
            return toLook.magnitude < 1.7f && toEye.magnitude < 2.3f;
        }

        public string Hint()
        {
            // Bình còn ở cạnh cây thì phải lại đó xách nó, bình không tự tới tay.
            if (Weather != null && doing == Doing.Resting && Weather.State.can < WeatherSim.CanSize && (IsAtBarrel ? Weather.CanFill : IsAtBrook && Weather.CanFillAtBrook))
                return Weather.State.can > 0 ? "Bình tưới để cạnh cây, trong bình vẫn còn nước." : "Bình tưới để cạnh cây. Lại đó xách nó ra đây.";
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
            if (waiting) Wait(dt);
            if (IsBusy) game.player.Hold();
            if (!game.story.notebook.IsOpen && Input.GetKeyDown(KeyCode.E) && !IsBusy
                && doing == Doing.Carried && (IsAtBarrel ? Weather.CanFill : IsAtBrook && Weather.CanFillAtBrook))
            {
                Vector3 ahead = new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ) - game.player.BaseEye;
                dipYaw = Mathf.Atan2(ahead.x, ahead.z) * Mathf.Rad2Deg - 85f;
                atBrook = !IsAtBarrel && FindDip(Camera.main.transform, out dip);
                Begin(Doing.Filling);
            }

            switch (doing)
            {
                case Doing.Resting:
                    // Đứng dậy với chiếc bình cạn thì xách nó theo.
                    if (!game.player.IsSeated && Weather.State.can == 0 && !game.player.IsOutsideGate && game.player.IsSettled && Time.unscaledTime > tryAgain && !(game.hands != null && game.hands.IsLaying) && game.Basket == null && IsNearSpot(1.0f)) Begin(Doing.Carried);
                    break;
                case Doing.Pouring: Pouring(); break;
                case Doing.Filling: if (atBrook) Dipping(); else Filling(); break;
                case Doing.Carried: Carry(); break;
                case Doing.PuttingDown:
                    game.player.StepCloser(BehindCan, 0.20f);
                    fromPosition = Hand(out fromRotation) + offHand * (1f - Smooth(time / 0.35f)); // bình đi theo người trong lúc bước tới
                    Fly(fromPosition, fromRotation, RestPosition, RestRotation, time / (moveSeconds + 0.35f), 0.02f);
                    if (time >= moveSeconds + 0.45f) Rest();
                    break;
            }
        }

        private bool IsNearSpot(float distance)
        {
            Vector3 to = game.player.BaseEye - RestPosition;
            to.y = 0f;
            return to.magnitude < distance;
        }

        private void Carry()
        {
            if (game.player.IsOutsideGate) { Rest(); return; } // ra khỏi cổng thì để bình lại chỗ cây
            bool full = Weather.State.can > 0;
            if (keep && !IsNearSpot(2.2f)) keep = false;
            if (full && (game.player.IsSeated || !keep && IsNearSpot(1.25f))) { Begin(Doing.PuttingDown); return; }
            Quaternion turn;
            Vector3 at = Hand(out turn);
            Fly(fromPosition, fromRotation, at, turn, time / moveSeconds, 0.05f);
        }

        // Bình xách bên tay phải, ngang đùi: nhìn xuống mới thấy.
        private Vector3 Hand(out Quaternion turn)
        {
            Transform eye = Camera.main.transform;
            Quaternion body = Quaternion.Euler(0f, eye.eulerAngles.y, 0f);
            turn = body * Quaternion.Euler(0f, -6f, 0f);
            // Cúi nhìn cái bình thì tay đưa nó ra trước và nhấc lên một chút, như người ta vẫn làm khi xem trong bình còn nước không.
            float peek = Smooth(Mathf.InverseLerp(20f, 52f, Mathf.DeltaAngle(0f, eye.eulerAngles.x)));
            Vector3 stand = game.player.BaseEye, at = stand + body * new Vector3(0.265f, 0f, 0.01f + 0.17f * peek);
            // Khom xuống thì bình hạ theo, nhưng không chìm vào đất.
            Vector3 lean = game.player.Leaning;
            at += new Vector3(lean.x, 0f, lean.z);
            at.y = Mathf.Max(stand.y - 1.62f + CarryHeight + 0.10f * peek + lean.y, WalkMap.HeightAt(at.x, at.z) + 0.03f);
            return at;
        }

        private void Pouring()
        {
            // Nghiêng về phía gốc cây, nước rơi xuống đất cạnh cuống chứ không dội vào hoa.
            // Cây đã xòe lá thì nước đập vào lá, không lọt xuyên xuống đất.
            float leaves = 0.028f * Mathf.InverseLerp(1.4f, 2.6f, game.Plant.Growth);
            Vector3 soil = new Vector3(PlantBed.CenterX + 0.07f, 0.05f + leaves, PlantBed.CenterZ - 0.05f);
            if (forBed) // đưa vòi qua lại cho nước ngấm đều
                soil = bedAt + pourLevel * Vector3.right * (0.13f * Mathf.Sin(Mathf.Clamp01((time - moveSeconds) / PourSeconds) * 6.2832f));
            Quaternion level = pourLevel;
            float start = moveSeconds, end = start + PourSeconds;
            // Nghiêng dần vào lúc bắt đầu, thêm một chút khi nước vơi, rồi dựng lại.
            float lean = Smooth((time - start * 0.45f) / 0.65f) * (1f - Smooth((time - end) / 0.80f));
            Quaternion tilted = level * Quaternion.Euler(tilt + 4f * Mathf.Clamp01((time - start) / PourSeconds), 0f, 0f);
            // Tia nước bay theo đường cong, nên bông sen phải lùi lại đúng bằng quãng nước bay tới trước.
            Vector3 jet = tilted * Face * JetSpeed;
            float falls = RainWater.FallSeconds(roseHeight, -jet.y);
            Vector3 rose = soil - new Vector3(jet.x, 0f, jet.z) * falls + Vector3.up * roseHeight;
            Vector3 above = rose - tilted * Rose;

            // Xoay vòi về phía cây đúng lúc tay trượt ra sau quai: cẳng tay chỉ việc lật lại, cổ tay không bị bẻ.
            Quaternion rest = forBed ? level : RestRotation, now = Quaternion.Slerp(time < end ? fromRotation : rest, tilted, lean);
            pourGrip = above + tilted * Grip[5];
            // Nhấc bình lên bằng đỉnh quai, rồi tay trượt ra đoạn quai phía sau để nghiêng; đặt xuống thì ngược lại.
            slide = Smooth((time - start * 0.40f) / 0.60f) * (1f - Smooth((time - end) / 0.80f));
            if (time < start)
            {
                Fly(fromPosition, fromRotation, above, level, time / start, 0.03f);
                can.rotation = now;
            }
            else if (time < end) can.SetPositionAndRotation(above, now);
            else
            {
                float t = (time - end - Upright) / start;
                if (forBed)
                {
                    Quaternion held;
                    Vector3 hand = Hand(out held);
                    Fly(above, now, hand, held, t, 0.03f);
                }
                else
                {
                    Fly(above, now, RestPosition, rest, t, 0.03f);
                    can.rotation = now;
                }
            }
            // Đứng tưới thì lùi hoặc tiến cho vừa tầm, bình ở giữa người và cây.
            // Đang bước lại lấy bình thì chưa chỉnh khoảng cách với cây: hai lệnh bước cùng lúc sẽ giằng nhau.
            if (time < end && (!waiting || fromCarry)) game.player.StepRing(Target, 1.06f, 1.24f);
            else if (time > end + Upright && !forBed) game.player.StepCloser(BehindCan, 0.25f);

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
                int drops = (int)hits;
                hits -= drops;
                game.rain.WetSoil(soil, 0.075f, drops);
            }
            bool heard = time > start + 0.2f && time < end + 0.2f;
            sound.volume = 0.30f;
            if (heard && !sound.isPlaying) sound.Play();
            if (!heard && sound.isPlaying) sound.Stop();

            if (!given && time > start + 0.5f)
            {
                given = true;
                if (forBed) { if (soaked != null) soaked(); }
                else game.OnWatered();
            }
            if (time < end + Upright + start + 0.1f) return;
            if (!forBed) { Rest(); return; }
            Begin(Doing.Carried);
            time = moveSeconds;
        }

        private void Filling()
        {
            float water = RainSpots.WaterHeight(Weather.State.barrel);
            Quaternion turn = Quaternion.Euler(0f, dipYaw, 0f);
            // Bình dài hơn thân: lùi lại một chút để cả vòi lẫn quai lọt lòng thùng.
            Vector3 center = new Vector3(RainSpots.BarrelX, 0f, RainSpots.BarrelZ) - turn * Vector3.forward * 0.09f;
            Vector3 above = center + Vector3.up * (RainSpots.BarrelRim + 0.05f), dipped = center + Vector3.up * Mathf.Max(0.18f, water - 0.17f);
            const float a = DipFrom, b = DipAt, c = DipEnd;
            if (time < a) fromPosition = Hand(out fromRotation) + offHand * (1f - Smooth(time / 0.35f));
            if (time < a) Fly(fromPosition, fromRotation, above, turn, time / a, 0.10f);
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
                Fly(above, turn, hand, held, (time - c) / (FillSeconds - c), 0.10f);
            }
            if (time < FillSeconds) return;
            Begin(Doing.Carried);
            time = moveSeconds;
        }

        // Suối nông hơn chiều cao bình, nên phải ngả bình nằm xuống, miệng quay ngược dòng cho nước tràn vào.
        private void Dipping()
        {
            float slope = Brook.Slope(dip.z);
            Vector3 upstream = new Vector3(slope, 0f, 1f).normalized, side = Vector3.Cross(Vector3.up, upstream);
            if (Vector3.Dot(side, dip - game.player.BaseEye) > 0f) side = -side; // người quỳ nghiêng bên bờ, vòi hướng về phía mình
            Quaternion level = Quaternion.LookRotation(side), lying = Quaternion.AngleAxis(74f, side) * level;
            if (Vector3.Dot(lying * Vector3.up, upstream) < 0f) lying = Quaternion.AngleAxis(-74f, side) * level;
            Vector3 low = dip + Vector3.up * DipHeight - lying * Vector3.up * 0.10f, high = low + Vector3.up * 0.27f;
            const float a = DipFrom, b = DipAt, c = DipEnd;
            if (time < a) fromPosition = Hand(out fromRotation) + offHand * (1f - Smooth(time / 0.35f));
            if (time < a)
            {
                Fly(fromPosition, fromRotation, high, level, time / a, 0.05f);
                can.rotation = TurnInward(fromRotation, level, Smooth(time / a));
            }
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
                Fly(high, level, hand, held, (time - c) / (FillSeconds - c), 0.05f);
                can.rotation = TurnInward(held, level, 1f - Smooth((time - c) / (FillSeconds - c)));
            }
            if (time < FillSeconds) return;
            Begin(Doing.Carried);
            time = moveSeconds;
        }

        // Vòi quay vào phía trong người (ngược chiều kim đồng hồ), là chiều cổ tay phải xoay được.
        private static Quaternion TurnInward(Quaternion from, Quaternion to, float t)
        {
            float a = from.eulerAngles.y, d = Mathf.DeltaAngle(a, to.eulerAngles.y);
            if (d > 30f) d -= 360f;
            return Quaternion.Euler(0f, a + d * t, 0f);
        }

        private const float DipHeight = 0.120f; // tâm bình cách đáy suối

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
