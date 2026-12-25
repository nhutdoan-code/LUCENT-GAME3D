using System;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Chương 1: lần thả hạt đầu tiên, vài hạt đợi trước cổng, rồi cổng tự mở.
    /// Cuốn sổ trên hiên là chìa khóa: nó tả nơi mỗi loài ưa sống, người chơi tự đi tìm.
    /// Đến gần đúng cây thì trang của loài đó hiện ra.
    /// Game cố ý không giải thích vì sao.
    /// </summary>
    public class ChapterOne : MonoBehaviour
    {
        [Serializable]
        public struct SpeciesSpot
        {
            public NotebookPage page;
            public Vector3 position;
            public float radius;
        }

        private const float NoticeDistance = 3.4f;   // đến gần chừng này thì hạt bắt đầu bay đi
        private const float NoticeSeconds = 2.5f;
        private const float LookSeconds = 0.9f;
        private const float BookDistance = 1.5f;
        private const float NoteSeconds = 2.2f;      // phải đứng lại nhìn một lúc thì mới ghi được
        private const float NoteEvery = 14f;         // hai lần sổ có dòng mới cách nhau ít nhất chừng này
        private const float SmallPlant = 3f;         // bán kính nhỏ hơn chừng này là cây thấp, phải nhìn xuống mới thấy

        /// <summary>Hướng gió từ cây tới cổng.</summary>
        public const float GateYaw = -13f;

        [Header("Do menu Lucent > M5.3 gán")]
        public ForestGate gate;
        public GuideSeeds guides;
        public GameObject bookOnStool;
        public NotebookView notebook;
        public SpeciesSpot[] spots;
        [Header("Do menu Lucent > M5.4 gán")]
        public ChapterTwo next;

        private GameController game;
        private StoryState state = new StoryState();
        private float noticed, looked, gateDelay = -1f;
        private float quietUntil; // để các dòng chữ không đè lên nhau
        private float watched, noteAfter;
        private long watching;
        private SpeciesSpot[] places = new SpeciesSpot[0]; // spots và các đám cỏ ba lá do thảm cỏ mọc ra

        public StoryState State { get { return state; } }

        /// <summary>Lần thả hạt đầu tiên, khi cổng còn khóa.</summary>
        public bool IsFirstRelease { get { return !state.gateOpen && !state.seedsWaiting; } }

        public void Restore(GameController owner, StoryState saved)
        {
            game = owner;
            state = saved ?? new StoryState();
            noticed = looked = 0f;
            gateDelay = -1f;

            gate.SetOpen(state.gateOpen);
            game.player.Map.SetUnlocked(WalkArea.Meadow, state.gateOpen);
            if (!state.gateOpen) game.player.ReturnToGardenIfOutside();
            bookOnStool.SetActive(!state.hasNotebook);
            places = game.grass != null ? game.grass.AddClover(spots) : spots;
            Remember();
            notebook.Forget(state);
            watched = noteAfter = 0f;
            guides.Hide();
            if (state.seedsWaiting) guides.AppearWaiting(game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
            if (next != null) next.Restore(game, this);
        }

        /// <summary>Đang có dòng chữ của truyện trên màn hình, hoặc đang đọc sổ.</summary>
        public bool IsBusy { get { return notebook.IsOpen || Time.unscaledTime < quietUntil; } }

        public void OnSeedsReleased(Vector3 head)
        {
            if (!IsFirstRelease) return;
            state.seedsWaiting = true;
            guides.FlyFrom(head, game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
        }

        private void Update()
        {
            if (game == null || game.Plant == null) return;

            // Lần đầu hạt chín, gió chờ sẵn về phía cổng.
            if (IsFirstRelease && game.Plant.ReadyToRelease) game.Wind.TurnTo(GateYaw);

            UpdateGate();
            UpdateNotebook();
        }

        private void UpdateGate()
        {
            PlayerWalk player = game.player;
            if (guides.IsWaiting && !player.IsSeated)
            {
                Vector3 p = player.transform.position;
                float dx = p.x - GuideSeeds.WaitPoint.x, dz = p.z - GuideSeeds.WaitPoint.z;
                noticed = dx * dx + dz * dz < NoticeDistance * NoticeDistance ? noticed + Time.unscaledDeltaTime : 0f;
                if (noticed > NoticeSeconds)
                {
                    noticed = 0f;
                    game.SlowDown();
                    guides.Leave();
                    gateDelay = 3.2f;
                }
            }

            if (gateDelay >= 0f)
            {
                gateDelay -= Time.deltaTime;
                if (gateDelay < 0f) gate.Open();
            }

            if (gate.IsPassable && !state.gateOpen)
            {
                state.seedsWaiting = false;
                state.gateOpen = true;
                quietUntil = Time.unscaledTime + 4f;
                game.player.Map.SetUnlocked(WalkArea.Meadow, true);
                game.SaveNow();
            }
        }

        private void UpdateNotebook()
        {
            PlayerWalk player = game.player;
            if (!state.hasNotebook)
            {
                if (IsNearBook && Input.GetKeyDown(KeyCode.E))
                {
                    state.hasNotebook = true;
                    quietUntil = Time.unscaledTime + 6f;
                    bookOnStool.SetActive(false);
                    game.Say("Một cuốn sổ cũ. Có hình vẽ, nhưng chỗ ghi tên thì bỏ trống. Nhấn N để mở.");
                    game.SaveNow();
                }
                return;
            }

            if (Input.GetKeyDown(KeyCode.N) || notebook.IsOpen && Input.GetKeyDown(KeyCode.Escape)) ToggleNotebook();
            if (IsBusy) return;

            // Trang lạ: chỉ có sau khi cổng mở, không kèm lời nào.
            if (state.gateOpen && !guides.IsWaiting && state.AddPage(NotebookPage.Ring))
            {
                Announce(NotebookPage.Ring, "Trong sổ vừa có thêm một trang. Bạn không hề viết gì.");
                return;
            }

            NotebookPage seen;
            if (!FindSpecies(player, out seen))
            {
                looked = 0f;
                UpdateNotes(player);
                return;
            }
            looked += Time.unscaledDeltaTime;
            if (looked < LookSeconds) return;
            looked = 0f;
            if (state.AddPage(seen)) Announce(seen, "Sổ vừa hiện thêm một trang: " + NotebookView.NameOf(seen) + ". Nhấn N để xem.");
        }

        public void Announce(NotebookPage page, string text)
        {
            notebook.ShowNext(page);
            Tell(text);
        }

        /// <summary>Nói một câu và giữ yên một lúc cho người chơi đọc.</summary>
        public void Tell(string text)
        {
            quietUntil = Time.unscaledTime + 6f;
            game.Say(text);
            game.SaveNow();
        }

        // Game đã lưu từ trước khi sổ có phần "tự thấy": ghi lại những gì đã xảy ra, không báo từng dòng.
        private void Remember()
        {
            FieldNotes.Sight s = new FieldNotes.Sight { sproutSeen = state.sproutSeen, tracksSeen = state.tracksSeen, driftSeen = state.driftSeen };
            for (int i = 0; i < FieldNotes.Pages; i++)
                for (int slot = 0; slot < FieldNotes.Count((NotebookPage)i); slot++)
                    if (state.HasPage((NotebookPage)i) && FieldNotes.IsRemembered((NotebookPage)i, slot, s))
                        state.notes |= StoryState.NoteBit((NotebookPage)i, slot);
        }

        private void UpdateNotes(PlayerWalk player)
        {
            if (Time.unscaledTime < noteAfter) return;
            FieldNotes.Sight sight = Look(player);
            for (int i = 0; i < FieldNotes.Pages; i++)
            {
                NotebookPage page = (NotebookPage)i;
                if (!state.HasPage(page)) continue;
                for (int slot = 0; slot < FieldNotes.Count(page); slot++)
                {
                    if (state.HasNote(page, slot) || !FieldNotes.IsWitnessed(page, slot, sight)) continue;
                    long bit = StoryState.NoteBit(page, slot);
                    watched = watching == bit ? watched + Time.unscaledDeltaTime : 0f;
                    watching = bit;
                    if (watched < NoteSeconds) return;
                    watched = 0f;
                    state.notes |= bit;
                    noteAfter = Time.unscaledTime + NoteEvery;
                    notebook.ShowNotes(page);
                    Tell("Trang " + NotebookView.NameOf(page) + " vừa có thêm vài chữ. Nhấn N để xem.");
                    return;
                }
            }
            watching = 0;
        }

        private FieldNotes.Sight Look(PlayerWalk player)
        {
            Transform eye = player.transform;
            Vector3 e = eye.position;
            FieldNotes.Sight s = new FieldNotes.Sight
            {
                time = game.day.TimeOfDay,
                growth = game.Plant.Growth,
                ripe = game.Plant.ReadyToRelease,
                fading = game.Plant.IsFading,
                walking = !player.IsSeated,
                beyondFence = e.z > 11f,
                ring = Glade.RingDistance(e.x, e.z),
                stream = Creek.StreamDistance(e.x, e.z),
                bank = Creek.Signed(e.x, e.z),
                sproutSeen = state.sproutSeen,
                tracksSeen = state.tracksSeen,
                driftSeen = state.driftSeen
            };
            if (player.IsNearPlant) s.near |= 1 << (int)NotebookPage.Dandelion;
            foreach (SpeciesSpot spot in places)
            {
                float dx = spot.position.x - e.x, dz = spot.position.z - e.z, d = dx * dx + dz * dz;
                if (d > spot.radius * spot.radius) continue;
                s.near |= 1 << (int)spot.page;
                if (d < 1.3f * 1.3f && Vector3.Angle(eye.forward, spot.position - e) < 20f) s.close |= 1 << (int)spot.page;
            }
            if (game.grass != null && game.grass.HasFourLeaf)
            {
                Vector3 to = game.grass.FourLeaf - e;
                s.fourLeaf = to.x * to.x + to.z * to.z < 1.2f * 1.2f && Vector3.Angle(eye.forward, to) < 9f;
            }
            return s;
        }

        private void ToggleNotebook()
        {
            if (notebook.IsOpen) notebook.Close();
            else notebook.Open(state);
            game.player.SetReading(notebook.IsOpen);
        }

        private bool FindSpecies(PlayerWalk player, out NotebookPage page)
        {
            page = NotebookPage.Dandelion;
            Transform eye = player.transform;
            // Bồ công anh phải lớn thành cụm lá thì mới nhận ra được.
            if (!state.HasPage(page) && player.IsNearPlant && game.Plant.Growth >= 2f) return true;

            foreach (SpeciesSpot spot in places)
            {
                if (state.HasPage(spot.page) || spot.page == NotebookPage.ForgetMeNot) continue; // lưu ly thuộc chương 3
                Vector3 to = spot.position - eye.position;
                to.y = 0f;
                if (to.magnitude > spot.radius) continue;
                Vector3 ahead = eye.forward;
                if (spot.radius < SmallPlant)
                {
                    if (player.IsSeated || Vector3.Angle(ahead, spot.position - eye.position) > 17f) continue;
                }
                else
                {
                    ahead.y = 0f;
                    if (Vector3.Angle(ahead, to) > 38f) continue;
                }
                page = spot.page;
                return true;
            }
            return false;
        }

        private bool IsNearBook
        {
            get
            {
                if (state.hasNotebook || game.player.IsSeated) return false;
                Vector3 d = bookOnStool.transform.position - game.player.transform.position;
                d.y = 0f;
                return d.magnitude < BookDistance;
            }
        }

        /// <summary>Lời nhắc của truyện, null nếu không có gì để nhắc.</summary>
        public string Hint()
        {
            if (IsNearBook) return "Nhấn E để cầm cuốn sổ lên.";
            if (guides.IsWaiting && noticed <= 0f) return "Vài hạt không rơi xuống. Chúng lơ lửng trước cổng rừng.";
            if (next != null)
            {
                string told = next.Hint();
                if (told != null) return told;
                // Dải sương tự gợi lúc nào nên quay lại.
                if (!state.gladeOpen && game.player.IsAtMist && !next.IsEvening) return "Nắng còn cao, sương vẫn đặc.";
            }
            if (state.gateOpen && !state.gladeOpen && game.player.IsAtMist) return "Sương dày quá, chưa thấy lối đi tiếp. Những hạt trắng đã khuất vào trong đó.";
            return null;
        }
    }
}
