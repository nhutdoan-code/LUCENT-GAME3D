using System.Collections.Generic;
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
        public MeshRenderer[] grounds; // mặt đất riêng của từng luống, tay vun được

        private static readonly int GrowAId = Shader.PropertyToID("_GrowA"), GrowBId = Shader.PropertyToID("_GrowB"), DroopId = Shader.PropertyToID("_Droop"),
            FrontId = Shader.PropertyToID("_Front"), PeakId = Shader.PropertyToID("_Peak"), DampId = Shader.PropertyToID("_PlotDamp");

        private Material[][] skins, soils;
        private GardenSoil[] soil;
        // Cây vừa trồng: vẫn là chính vật người chơi đã cầm, tới khi không ai nhìn thì mới nhường chỗ cho cây biết lớn.
        private readonly Transform[] loose = new Transform[GardenSim.Count * GardenSim.Most];
        private bool dirty;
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
                for (int i = 0; i < beds.Length; i++)
                {
                    List<Material> all = new List<Material>(beds[i].materials);
                    if (grounds != null && i < grounds.Length) all.AddRange(grounds[i].materials);
                    soils[i] = all.ToArray();
                }
                soil = new GardenSoil[grounds != null ? grounds.Length : 0];
                for (int i = 0; i < soil.Length; i++) soil[i] = new GardenSoil(grounds[i].GetComponent<MeshFilter>().mesh, i == 0 ? 0 : 2, i == 0 ? 1 : 3);
            }
            for (int i = 0; i < loose.Length; i++)
            {
                if (loose[i] != null) Destroy(loose[i].gameObject);
                loose[i] = null;
            }
            for (int i = 0; i < GardenSim.Count; i++) LevelSoil(i);
            for (int i = 0; i < crops.Length; i++) { shown[i] = Vector4.one * 99f; damp[i] = Sim.State.water[i]; }
            Show(0f);
        }

        public void Tick(float dt, float sunlight, float rain)
        {
            if (Sim == null) return;
            Sim.Tick(dt, sunlight, rain);
            Settle();
            Show(dt);
        }

        private GardenSoil SoilOf(int crop) { return soil != null && soil.Length > crop / 2 ? soil[crop / 2] : null; }

        /// <summary>Hốc nào đã trồng thì đất phẳng, chưa trồng thì còn mở.</summary>
        private void LevelSoil(int crop)
        {
            GardenSoil s = SoilOf(crop);
            if (s == null) return;
            for (int k = 0; k < GardenSim.Places[crop]; k++) s.Set(crop, k, Sim.Plant(crop, k) >= 0f);
            s.Flush();
        }

        /// <summary>Nhổ hết cây trong nửa luống, hốc trống trở lại.</summary>
        public void Clear(int crop)
        {
            for (int k = 0; k < GardenSim.Most; k++)
            {
                int i = crop * GardenSim.Most + k;
                if (loose[i] != null) Destroy(loose[i].gameObject);
                loose[i] = null;
            }
            Sim.Clear(crop);
            LevelSoil(crop);
        }

        /// <summary>Tay vừa đặt cây xuống hốc: từ đây nó đứng yên ở đó.</summary>
        public void Drop(int crop, int place, Transform thing)
        {
            int i = crop * GardenSim.Most + place;
            if (loose[i] != null) thing.SetParent(loose[i], true);
            else loose[i] = thing;
        }

        /// <summary>Các ngón tay đang vun đất ở điểm tip.</summary>
        public void Push(int crop, int place, Vector3 tip, float dt)
        {
            GardenSoil s = SoilOf(crop);
            if (s == null) return;
            s.Push(crop, place, tip, dt);
            s.Flush();
        }

        public float SoilHeight(int crop, int place, Vector3 at)
        {
            GardenSoil s = SoilOf(crop);
            return s != null ? s.HeightAt(crop, place, at) : at.y;
        }

        /// <summary>Đã lấp xong: từ giờ cây bắt đầu lớn. Củ và hạt nằm dưới đất nên không cần giữ hình nữa.</summary>
        public void Planted(int crop, int place)
        {
            GardenSoil s = SoilOf(crop);
            if (s != null) { s.Set(crop, place, true); s.Flush(); }
            Sim.Set(crop, place);
            int i = crop * GardenSim.Most + place;
            if (loose[i] != null && (crop == (int)GardenBeds.Crop.Potato || crop == (int)GardenBeds.Crop.Pea)) { Destroy(loose[i].gameObject); loose[i] = null; }
            dirty = true;
        }

        /// <summary>Bỏ dở giữa chừng: cây chưa lấp đất thì coi như chưa trồng.</summary>
        public void Abandon(int crop, int place)
        {
            int i = crop * GardenSim.Most + place;
            if (loose[i] != null) Destroy(loose[i].gameObject);
            loose[i] = null;
            LevelSoil(crop);
        }

        private void Settle()
        {
            Transform eye = null;
            for (int i = 0; i < loose.Length; i++)
            {
                if (loose[i] == null || Sim.State.plants[i] < 0f) continue;
                if (eye == null) eye = Camera.main.transform;
                Vector3 to = loose[i].position - eye.position;
                if (to.magnitude < 14f && Vector3.Angle(eye.forward, to) < 62f) continue;
                Destroy(loose[i].gameObject);
                loose[i] = null;
                dirty = true;
            }
        }

        private Vector4 Ages(int crop, int from)
        {
            return new Vector4(Age(crop, from), Age(crop, from + 1), Age(crop, from + 2), Age(crop, from + 3));
        }

        private float Age(int crop, int place) { return loose[crop * GardenSim.Most + place] != null ? -1f : Sim.Plant(crop, place); }

        /// <summary>Phím thử: lớn thêm một nấc, luống trống thì trồng kín, trưởng thành rồi thì về lại luống trống.</summary>
        public float Skip()
        {
            float oldest = 0f, next;
            bool empty = true;
            for (int i = 0; i < GardenSim.Count; i++) { oldest = Mathf.Max(oldest, Sim.State.growth[i]); empty &= Sim.IsEmpty(i); }
            next = empty ? 0f : oldest > 0.999f ? -1f : Mathf.Min(1f, Mathf.Floor(oldest * 10f + 1.001f) / 10f);
            for (int i = 0; i < GardenSim.Count; i++)
            {
                if (next <= 0f) Clear(i);
                for (int k = 0; next >= 0f && k < GardenSim.Places[i]; k++) Sim.State.plants[i * GardenSim.Most + k] = next;
                Sim.State.growth[i] = Mathf.Max(0f, next);
                LevelSoil(i);
            }
            dirty = true;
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
                Vector4 now = new Vector4(s.growth[i] + 10f * Sim.Free(i), s.droop[i], s.front[i], s.peak[i]);
                if (!dirty && (now - shown[i]).sqrMagnitude < 0.0000001f) continue;
                shown[i] = now;
                foreach (Material m in skins[i])
                {
                    m.SetVector(GrowAId, Ages(i, 0));
                    m.SetVector(GrowBId, Ages(i, 4));
                    m.SetFloat(DroopId, Mathf.SmoothStep(0f, 1f, now.y));
                    m.SetFloat(FrontId, now.z);
                    m.SetFloat(PeakId, now.w);
                }
            }
            dirty = false;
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
            if (Sim.IsDead(i)) return name + " đã chết khô. Nhấn E để nhổ bỏ.";
            if (Sim.IsEmpty(i)) return "Chỗ trồng " + name.ToLower() + " còn trống. Xách rổ cây giống ra đặt cạnh luống.";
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
