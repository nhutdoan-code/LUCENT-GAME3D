using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Rổ đan đựng cây giống: xách từ bàn ngoài hiên ra đặt cạnh luống, rồi lấy dần từng cây trong rổ.
    /// Quai là một vòng xoay quanh hai chốt ở miệng rổ. Rổ chỉ rời chỗ khi tay đã nắm quai.
    /// </summary>
    public class SeedBasket : MonoBehaviour
    {
        // Phải khớp với BASKET, BAIL trong build_table.py.
        private const float Pivot = 0.125f, BailRadius = 0.182f, Rod = 0.0095f;
        public const float Radius = 0.17f;
        private const float Folded = 18f; // quai ngả xuống gần miệng rổ, độ
        private static readonly Vector3 OnTablePlace = new Vector3(PlantingTable.X + 0.47f, PlantingTable.Y + 0.780f, PlantingTable.Z - 0.020f);
        private const float RaiseSeconds = 0.45f, MoveSeconds = 1.15f, LongestWait = 4f;

        private enum Doing { Resting, Lifting, Carried, Lowering }

        [Header("Do menu Lucent > M5.13 gán")]
        public GameController game;
        public Transform body, bail;

        private Doing doing;
        private float time, waited, angle = Folded, fall, sinceLeft = 9f;
        private bool waiting, toTable;
        private Vector3 rest;
        private Quaternion restTurn = Quaternion.identity;

        private StoryState State { get { return game.story.State; } }

        /// <summary>Tay phải đang ở trên quai rổ.</summary>
        public bool NeedsHand { get { return doing != Doing.Resting; } }
        public bool IsCarried { get { return doing == Doing.Carried; } }
        public bool IsBusy { get { return doing == Doing.Lifting || doing == Doing.Lowering; } }
        public bool IsOnTable { get { return !State.basketOut; } }
        public Vector3 WorkPoint { get { return rest; } }
        public Vector3 Position { get { return body.position; } }

        // Người đứng trước rổ, phía quai không ngả về. Quai xoay chéo một chút cho cổ tay nắm vào được thẳng.
        private const float Aslant = -10f;
        private Vector3 Front { get { return rest + restTurn * Quaternion.Euler(0f, -Aslant, 0f) * new Vector3(0f, 0f, 0.50f); } }

        /// <summary>Lấy đồ trong rổ từ phía trước, để cánh tay không quệt vào quai và mấy cành cắm bên kia. Đang đứng lệch quá thì trả về chỗ phải bước tới.</summary>
        public Vector3? StandToTake
        {
            get
            {
                Vector3 me = game.player.BaseEye - rest, front = Front - rest;
                me.y = front.y = 0f;
                return Vector3.Angle(me, front) > 32f || me.magnitude > 1.1f ? Front : (Vector3?)null;
            }
        }

        public void Restore()
        {
            doing = Doing.Resting;
            waiting = false;
            angle = Folded;
            fall = 0f;
            Settle(State.basketOut);
        }

        private void Settle(bool outside)
        {
            State.basketOut = outside;
            rest = outside ? new Vector3(State.basketX, WalkMap.HeightAt(State.basketX, State.basketZ), State.basketZ) : OnTablePlace;
            restTurn = Quaternion.Euler(0f, outside ? State.basketYaw : 180f + Aslant, 0f);
            game.player.Map.SetBasket(false, 0f, 0f);
            body.SetPositionAndRotation(rest, restTurn);
            Bend();
        }

        private void Bend() { bail.localRotation = Quaternion.Euler(angle - 90f, 0f, 0f); }

        /// <summary>Chỗ tay nắm trên quai và hướng ngón cái.</summary>
        public void Handle(out Vector3 at, out Vector3 thumb)
        {
            at = bail.TransformPoint(new Vector3(0f, BailRadius, 0f));
            thumb = bail.TransformDirection(Vector3.right);
        }

        /// <summary>Rổ đi theo bàn tay đang nắm nó.</summary>
        public void Follow(Vector3 by) { if (doing == Doing.Carried || doing == Doing.Lowering || !waiting && time > RaiseSeconds) body.position += by; }

        /// <summary>Tim quai quanh chỗ nắm, tính trong khung của bàn tay, xem WaterCan.Pipe.</summary>
        public void Pipe(Transform rig, Transform hand, Material skin, int[] ids)
        {
            Quaternion away = Quaternion.Inverse(hand.localRotation);
            for (int i = 0; i < ids.Length; i++)
            {
                float a = ((ids.Length - 1) * 0.5f - i) * 0.008f / BailRadius;
                Vector3 p = rig.InverseTransformPoint(bail.TransformPoint(new Vector3(Mathf.Sin(a) * BailRadius, Mathf.Cos(a) * BailRadius, 0f)));
                p = away * (p - hand.localPosition);
                skin.SetVector(ids[i], new Vector4(p.x, p.y, p.z, Rod));
            }
        }

        /// <summary>Người nghiêng tới theo chỗ tay sắp với.</summary>
        public bool LeansTo(Vector3 bar, out Vector3 at)
        {
            at = bar;
            if (doing == Doing.Lowering) { at = rest + Vector3.up * (Pivot + BailRadius); return true; }
            return doing == Doing.Lifting && (waiting || time < RaiseSeconds + MoveSeconds * 0.4f);
        }

        /// <summary>Xách rổ lên.</summary>
        public void Lift()
        {
            if (doing != Doing.Resting) return;
            doing = Doing.Lifting;
            waiting = true;
            time = waited = 0f;
        }

        /// <summary>Đặt rổ lên bàn nếu đang đứng ở bàn, không thì đặt xuống đất bên cạnh.</summary>
        public void Put(bool onTable)
        {
            if (doing != Doing.Carried) return;
            if (!onTable)
            {
                Vector3 at;
                if (!FindSpot(out at)) { game.Say("Chỗ này không đặt rổ xuống được. Thử bước sang bên một chút."); return; }
                Vector3 to = at - game.player.BaseEye;
                rest = at;
                restTurn = Quaternion.Euler(0f, Mathf.Atan2(-to.x, -to.z) * Mathf.Rad2Deg + Aslant, 0f);
            }
            else
            {
                rest = OnTablePlace;
                restTurn = Quaternion.Euler(0f, 180f + Aslant, 0f);
            }
            toTable = onTable;
            waiting = onTable;
            waited = 0f;
            doing = Doing.Lowering;
            time = 0f;
        }

        private bool FindSpot(out Vector3 at)
        {
            Vector3 e = game.player.BaseEye;
            float here = WalkMap.HeightAt(e.x, e.z), yaw = Camera.main.transform.eulerAngles.y;
            foreach (float far in new[] { 0.53f, 0.60f })
                foreach (float side in new[] { 62f, 48f, 78f, 92f, 30f, 110f, 10f, -15f, -40f, -65f, -90f })
                {
                    Vector3 p = e + Quaternion.Euler(0f, yaw + side, 0f) * Vector3.forward * far;
                    p.y = WalkMap.HeightAt(p.x, p.z);
                    bool wet = WalkMap.BrookFlows && Brook.Covers(p.x, p.z, 0.25f);
                    if (wet || Mathf.Abs(p.y - here) > 0.03f || !game.player.Map.CanStand(p.x, p.z)) continue;
                    if (State.laid.Exists(delegate(LaidThing t) { return (t.x - p.x) * (t.x - p.x) + (t.z - p.z) * (t.z - p.z) < 0.30f * 0.30f; })) continue;
                    at = p;
                    return true;
                }
            at = Vector3.zero;
            return false;
        }

        // Đi dạo thì vòng qua rổ. Đang trồng cây thì bước qua nó được, rổ thấp hơn đầu gối nhiều.
        private void Block()
        {
            Vector3 to = game.player.BaseEye - rest;
            to.y = 0f;
            bool working = game.table != null && game.table.IsWorking;
            if (working) game.player.Map.SetBasket(false, 0f, 0f);
            else if (State.basketOut && to.magnitude > Radius + 0.29f) game.player.Map.SetBasket(true, rest.x, rest.z);
        }

        private static float Smooth(float t) { return Mathf.SmoothStep(0f, 1f, t); }

        // Rổ xách bên tay phải, ngang đùi, lệch ra ngoài cho khỏi cọ vào chân.
        private Vector3 Hand(out Quaternion turn)
        {
            Transform eye = Camera.main.transform;
            Quaternion way = Quaternion.Euler(0f, eye.eulerAngles.y, 0f);
            turn = way * Quaternion.Euler(0f, -96f, 0f);
            float peek = Smooth(Mathf.InverseLerp(20f, 52f, Mathf.DeltaAngle(0f, eye.eulerAngles.x)));
            Vector3 stand = game.player.BaseEye, at = stand + way * new Vector3(0.325f, 0f, 0.02f + 0.17f * peek), lean = game.player.Leaning;
            at += new Vector3(lean.x, 0f, lean.z);
            at.y = Mathf.Max(stand.y - 1.62f + 0.485f + 0.08f * peek + lean.y, WalkMap.HeightAt(at.x, at.z) + 0.03f);
            return at;
        }

        // t = 0 là ở chỗ để, 1 là ở trên tay. Luôn nhấc thẳng lên trước, qua khỏi mép bàn rồi mới hạ xuống bên hông.
        private void Between(float t)
        {
            Quaternion turn;
            Vector3 hand = Hand(out turn);
            float across = Smooth((t - 0.15f) / 0.60f), up = rest.y + 0.10f * Smooth(t / 0.25f);
            Vector3 at = Vector3.Lerp(rest, hand, across);
            at.y = Mathf.Lerp(up, hand.y, hand.y > rest.y ? Smooth((t - 0.10f) / 0.75f) : Smooth((t - 0.50f) / 0.50f));
            body.SetPositionAndRotation(at, Quaternion.Slerp(restTurn, turn, Smooth((t - 0.05f) / 0.95f)));
        }

        private void LateUpdate()
        {
            if (game == null || game.Plant == null || body == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            time += dt;
            if (IsBusy) game.player.Hold();
            switch (doing)
            {
                case Doing.Resting:
                    // Buông tay rồi quai mới ngả xuống theo trọng lượng của nó.
                    sinceLeft += dt;
                    Block();
                    if (angle > Folded && sinceLeft > 0.22f)
                    {
                        fall += (1.5f * 9.81f / BailRadius * Mathf.Cos(angle * Mathf.Deg2Rad) + 6f) * Mathf.Rad2Deg * dt;
                        angle = Mathf.Max(Folded, angle - fall * dt);
                        if (angle <= Folded) fall = 0f;
                        Bend();
                    }
                    break;
                case Doing.Lifting:
                    if (waiting)
                    {
                        time = 0f;
                        waited += dt;
                        bool near = game.player.StepCloser(Front, 0.10f);
                        if (near && game.hands.HasBasket) { waiting = false; game.player.Map.SetBasket(false, 0f, 0f); }
                        else if (waited > LongestWait)
                        {
                            doing = Doing.Resting;
                            waiting = false;
                            sinceLeft = 0f;
                            game.Say("Chỗ này không với tới quai rổ. Thử đứng gần hơn một chút.");
                        }
                        break;
                    }
                    angle = Mathf.Lerp(Folded, 90f, Smooth(time / RaiseSeconds));
                    Bend();
                    body.SetPositionAndRotation(rest, restTurn);
                    if (time > RaiseSeconds) Between((time - RaiseSeconds) / MoveSeconds);
                    if (time >= RaiseSeconds + MoveSeconds) doing = Doing.Carried;
                    break;
                case Doing.Carried:
                    if (game.player.IsOutsideGate)
                    {
                        doing = Doing.Resting;
                        angle = Folded;
                        Settle(false);
                        game.Say("Rổ cây giống để lại trên bàn ngoài hiên.");
                        break;
                    }
                    Between(1f);
                    break;
                case Doing.Lowering:
                    if (waiting)
                    {
                        waited += dt;
                        if (game.player.StepCloser(Front, 0.12f) || waited > 2f) waiting = false;
                        time = 0f;
                    }
                    Between(1f - time / MoveSeconds);
                    if (time < MoveSeconds + 0.10f) break;
                    doing = Doing.Resting;
                    sinceLeft = 0f;
                    State.basketX = rest.x;
                    State.basketZ = rest.z;
                    State.basketYaw = restTurn.eulerAngles.y;
                    Settle(!toTable);
                    game.SaveNow();
                    break;
            }
        }
    }
}
