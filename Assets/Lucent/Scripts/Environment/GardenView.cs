using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Bốn cây trong luống: lớn, khát, héo, khô. Hình dáng từng lúc do LucentCrop.shader tính từ vài con số, không tráo model.
    /// Biết người chơi đang nhìn nửa luống nào và nên rót nước vào đâu.
    /// </summary>
    public class GardenView : MonoBehaviour
    {
        // Cỡ cây lúc mới mọc, lúc nào thì hết lớn về cỡ, lá có vàng đi cuối vụ không, thân mềm chừng nào, lá rũ xuống thấp nhất tới đâu.
        private static readonly float[] Small = { 0.45f, 0.18f, 0.30f, 0.35f }, Full = { 0.55f, 0.60f, 0.80f, 0.70f }, Aging = { 0f, 1f, 0f, 0f },
            Flat = { 0f, 0f, 0f, 1f }, Sag = { 0.5f, 1f, 0f, 0f }, Lie = { 0.030f, -0.06f, 0.02f, 0.022f }, Soft = { 0.15f, 1f, 1f, 1f };
        // Bông sen cao hơn mặt đất trong luống chừng này lúc tưới: đủ cao để vòi bình không chọc vào tán lá.
        private static readonly float[] RoseOver = { 0.34f, 0.60f, 0.46f, 0.46f };
        private static readonly string[] Names = { "Dâu tây", "Khoai tây", "Lý chua đen", "Đậu Hà Lan" };
        private const float SoilY = 0.215f, HalfAcross = 0.41f, HalfAlong = 0.70f, Reach = 2.1f;

        [Header("Do menu Lucent > M5.11 gán, thứ tự theo GardenBeds.Crop")]
        public MeshRenderer[] crops;
        public MeshRenderer[] beds;

        private static readonly int GrowthId = Shader.PropertyToID("_Growth"), DroopId = Shader.PropertyToID("_Droop"),
            FrontId = Shader.PropertyToID("_Front"), PeakId = Shader.PropertyToID("_Peak"), DampId = Shader.PropertyToID("_PlotDamp");

        private Material[][] skins, soils;
        private Vector4[] shown;
        private float[] damp;

        public GardenSim Sim { get; private set; }

        public void Restore(GardenState state)
        {
            Sim = new GardenSim(state, System.Environment.TickCount);
            if (skins == null)
            {
                skins = new Material[crops.Length][];
                soils = new Material[beds.Length][];
                shown = new Vector4[crops.Length];
                damp = new float[crops.Length];
                for (int i = 0; i < crops.Length; i++)
                {
                    skins[i] = crops[i].materials; // bản riêng cho từng cây, không đụng vào file vật liệu
                    foreach (Material m in skins[i])
                    {
                        m.SetFloat("_Small", Small[i]);
                        m.SetFloat("_Full", Full[i]);
                        m.SetFloat("_Aging", Aging[i]);
                        m.SetFloat("_Flat", Flat[i]);
                        m.SetFloat("_Sag", Sag[i]);
                        m.SetFloat("_Lie", Lie[i]);
                        m.SetFloat("_Soft", Soft[i]);
                    }
                }
                for (int i = 0; i < beds.Length; i++) soils[i] = beds[i].materials;
            }
            for (int i = 0; i < crops.Length; i++) { shown[i] = Vector4.one * 99f; damp[i] = Sim.State.water[i]; }
            Show(0f);
        }

        public void Tick(float dt, float sunlight, float rain)
        {
            if (Sim == null) return;
            Sim.Tick(dt, sunlight, rain);
            Show(dt);
        }

        /// <summary>Phím thử: lớn thêm một nấc, trưởng thành rồi thì trồng lại từ đầu.</summary>
        public float Skip()
        {
            float next = Sim.State.growth[0] > 0.999f ? 0f : Mathf.Min(1f, Mathf.Floor(Sim.State.growth[0] * 10f + 1.001f) / 10f);
            for (int i = 0; i < GardenSim.Count; i++)
            {
                if (next == 0f) Sim.Replant(i);
                Sim.State.growth[i] = next;
            }
            return next;
        }

        /// <summary>Phím thử: bỏ khát thêm một quãng.</summary>
        public void Parch(float seconds)
        {
            for (int i = 0; i < GardenSim.Count; i++) Sim.State.water[i] = 0f;
            Sim.Tick(seconds, 1f, 0f);
        }

        private void Show(float dt)
        {
            GardenState s = Sim.State;
            for (int i = 0; i < crops.Length; i++)
            {
                damp[i] = Mathf.MoveTowards(damp[i], s.water[i], dt * 0.35f); // nước ngấm vào đất chứ không sẫm lại ngay
                Vector4 now = new Vector4(s.growth[i], s.droop[i], s.front[i], s.peak[i]);
                if ((now - shown[i]).sqrMagnitude < 0.0000001f) continue;
                shown[i] = now;
                foreach (Material m in skins[i])
                {
                    m.SetFloat(GrowthId, now.x);
                    m.SetFloat(DroopId, Mathf.SmoothStep(0f, 1f, now.y));
                    m.SetFloat(FrontId, now.z);
                    m.SetFloat(PeakId, now.w);
                }
            }
            for (int b = 0; b < soils.Length; b++)
            {
                GardenBeds.Crop low = b == 0 ? GardenBeds.Crop.Strawberry : GardenBeds.Crop.Currant, high = b == 0 ? GardenBeds.Crop.Potato : GardenBeds.Crop.Pea;
                Vector4 v = new Vector4(damp[(int)low], damp[(int)high], GardenBeds.Centers[b][1], 1f);
                foreach (Material m in soils[b])
                    if (m.HasProperty("_Porous") && m.GetFloat("_Porous") > 0.5f) m.SetVector(DampId, v);
            }
        }

        /// <summary>Nửa luống người chơi đang đứng gần và nhìn vào, -1 nếu không có.</summary>
        public int Facing(PlayerWalk player)
        {
            if (Sim == null || player == null || player.IsSeated || player.IsNearPlant) return -1;
            Transform eye = Camera.main.transform;
            if (eye.forward.y > -0.12f) return -1;
            Vector3 look = Look(eye);
            int best = -1;
            float nearest = 0.45f;
            for (int i = 0; i < GardenSim.Count; i++)
            {
                float d = Level(Inside(i, look) - look).magnitude;
                if (d >= nearest || Level(Inside(i, player.BaseEye) - player.BaseEye).magnitude > Reach) continue;
                nearest = d;
                best = i;
            }
            return best;
        }

        // Chỗ mắt đang nhìn, ngang tầm lưng chừng cây.
        private static Vector3 Look(Transform eye)
        {
            return eye.position + eye.forward * Mathf.Clamp((eye.position.y - 0.35f) / Mathf.Max(0.12f, -eye.forward.y), 0f, 3f);
        }

        private static Vector3 Level(Vector3 v) { v.y = 0f; return v; }

        // Điểm gần p nhất trong nửa luống i.
        private static Vector3 Inside(int i, Vector3 p)
        {
            float x, z;
            GardenBeds.Plot((GardenBeds.Crop)i, out x, out z);
            return new Vector3(Mathf.Clamp(p.x, x - HalfAcross, x + HalfAcross), SoilY, Mathf.Clamp(p.z, z - HalfAlong, z + HalfAlong));
        }

        /// <summary>Rót vào chỗ nào: sát mép luống phía người đứng, vừa tầm tay với bình, gần chỗ đang nhìn.</summary>
        public Vector3 Spot(int i, Vector3 from, WalkMap map, out float rose)
        {
            rose = RoseOver[i];
            float x, z, best = float.MaxValue;
            GardenBeds.Plot((GardenBeds.Crop)i, out x, out z);
            Vector3 edge = Inside(i, from), at = edge, look = Look(Camera.main.transform), inward = Level(edge - from).normalized;
            for (int a = -4; a <= 4; a++)
            {
                for (int b = -8; b <= 8; b++)
                {
                    Vector3 p = new Vector3(x + HalfAcross * a / 4f, SoilY, z + HalfAlong * b / 8f);
                    float deep = Mathf.Max(0f, Vector3.Dot(p - edge, inward)); // thò vào giữa tán lá
                    // Đứng sát quá thì lùi lại một bước là được, trừ khi sau lưng có luống kia chắn.
                    Vector3 back = Level(from - p);
                    Vector3 stand = p + back.normalized * 1.12f;
                    bool free = map.CanStand(stand.x, stand.z);
                    float cost = Mathf.Abs(back.magnitude - 1.14f) * (free ? 0.4f : 6f) + Level(p - look).magnitude * 0.6f + deep * 5f;
                    if (cost < best) { best = cost; at = p; }
                }
            }
            return at;
        }

        public static string Name(int i) { return Names[i]; }

        /// <summary>Cây đang ra sao và cần làm gì.</summary>
        public string Hint(GameController game)
        {
            int i = Facing(game.player);
            if (i < 0 || game.can != null && game.can.IsBusy) return null;
            GardenState s = Sim.State;
            string name = Names[i];
            if (Sim.IsDead(i)) return name + " đã chết khô. Nhấn E để nhổ bỏ và trồng lại.";
            if (s.fate[i] == 1) return name + ": rễ đã hỏng, cây không gượng lại nữa.";
            if (s.water[i] >= 0.40f) return name + (s.droop[i] > 0.05f ? ": đất đã ẩm, lá đang tươi lại." : ": đất còn ẩm.");
            string how = Sim.Lost(i, false) > 0.08f && s.droop[i] > 0.5f ? ": lá gốc đang khô dần lên. " : s.droop[i] > 0.25f ? ": lá rũ xuống vì khát. " : ": đất đã khô. ";
            if (game.can == null || !game.can.IsCarried) return name + how + "Bình tưới để cạnh cây bồ công anh, nhấn C để xách.";
            return name + how + (game.Weather.State.can > 0 ? "Nhấn Q để tưới." : "Bình cạn rồi, đi múc nước.");
        }

        private void OnDestroy()
        {
            Clear(skins);
            Clear(soils);
        }

        private static void Clear(Material[][] all)
        {
            if (all == null) return;
            foreach (Material[] set in all)
                foreach (Material m in set) Destroy(m);
        }
    }
}
