using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Chương 2: rừng bạch dương. Sương đầu lối mòn chỉ loãng ra lúc chiều xuống, đúng như sổ ghi về loài chưa có tên.
    /// Chín hạt dẫn tới vòng hoa linnea rồi nằm xuống giữa vòng. Lúc về, cạnh cây bồ công anh có một mầm lạ.
    /// Game không giải thích điều nào trong số đó.
    /// </summary>
    public class ChapterTwo : MonoBehaviour
    {
        // 0,7 là lúc mặt trời lặn. Sương tan từ chiều muộn tới gần sáng.
        private const float EveningFrom = 0.58f;
        private const float EveningTo = 0.93f;
        private const float WaitSeconds = 2.5f;
        private const float MistSeconds = 9f;
        private const float WalkableBelow = 0.55f; // sương loãng tới mức này thì đi vào được
        private const float ThinMist = 0.14f;
        private const float EveningMist = 0.72f;   // chiều xuống thì sương mỏng đi thấy được từ xa
        private const float HomeYaw = -160f;       // hướng từ trảng về vườn

        [Header("Do menu Lucent > M5.4 gán")]
        public MistBank entryMist;
        public GameObject linneaRing;
        public GameObject sprout;
        public AudioSource brook;
        [Tooltip("x, z: gốc cây; y: bán kính thân")]
        public Vector3[] trunks;
        [Header("Do menu Lucent > M5.5 gán")]
        public ChapterThree next;

        private GameController game;
        private ChapterOne story;
        private bool trunksAdded;
        private float waited, looked, glanced;
        private bool windTold;

        private StoryState State { get { return story.State; } }

        public void Restore(GameController owner, ChapterOne chapterOne)
        {
            game = owner;
            story = chapterOne;
            waited = looked = glanced = 0f;
            windTold = false;
            if (!trunksAdded)
            {
                foreach (Vector3 t in trunks) game.player.Map.AddTrunk(t.x, t.z, t.y);
                trunksAdded = true;
            }

            entryMist.SetAmount(State.gladeOpen ? ThinMist : 1f);
            game.player.Map.SetUnlocked(WalkArea.Glade, State.gladeOpen);
            if (!State.gladeOpen) game.player.ReturnToGardenIfOutside();
            sprout.SetActive(State.linneaFound);
            if (State.seedsHome) story.guides.Rest(game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
            else if (State.gladeOpen) story.guides.Lead(game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
            SetBrook();
            if (next != null) next.Restore(game, story, brook);
        }

        private void Update()
        {
            if (game == null || story == null || !State.gateOpen) return;
            Vector3 eye = Camera.main.transform.position;
            linneaRing.SetActive(eye.z > 24f);

            UpdateMist();
            if (State.gladeOpen && !State.seedsHome && story.guides.IsResting)
            {
                State.seedsHome = true;
                game.SaveNow();
            }
            UpdateLinnea(eye);
            UpdateSprout();
            UpdateWind(eye);
        }

        // Tìm ra linnea rồi thì gió trong rừng thổi về phía vườn, cùng hướng những thân cây nghiêng.
        private void UpdateWind(Vector3 eye)
        {
            if (!State.linneaFound || State.sproutSeen || eye.z < 24f) return;
            game.Wind.TurnTo(HomeYaw);
            if (windTold || story.IsBusy || State.hasNotebook && !State.HasPage(NotebookPage.Linnea)) return;
            glanced += Time.unscaledDeltaTime;
            if (glanced < 2.5f) return;
            windTold = true;
            story.Tell("Gió vừa đổi. Cả trảng cây cùng ngả theo một phía.");
        }

        public bool IsEvening { get { return game.day.TimeOfDay > EveningFrom && game.day.TimeOfDay < EveningTo; } }

        private void UpdateMist()
        {
            if (!State.gladeOpen)
            {
                entryMist.FadeTo(IsEvening ? EveningMist : 1f, 12f);
                bool ready = IsEvening && game.player.IsAtMist && story.guides.IsIdle && !story.IsBusy;
                waited = ready ? waited + Time.unscaledDeltaTime : 0f;
                if (waited < WaitSeconds) return;
                State.gladeOpen = true;
                game.SlowDown();
                entryMist.FadeTo(ThinMist, MistSeconds);
                story.guides.Lead(game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
                story.Tell("Sương đang loãng ra.");
                SetBrook();
            }
            if (entryMist.Amount < WalkableBelow) game.player.Map.SetUnlocked(WalkArea.Glade, true);
        }

        private void UpdateLinnea(Vector3 eye)
        {
            if (!State.linneaFound)
            {
                // Để các hạt nằm yên đã, rồi mới tới lượt cuốn sổ.
                Vector3 to = new Vector3(Glade.CenterX - eye.x, 0f, Glade.CenterZ - eye.z);
                Vector3 ahead = Camera.main.transform.forward;
                ahead.y = 0f;
                bool looking = State.seedsHome && !game.player.IsSeated && to.magnitude < Glade.RingRadius + 2.2f
                    && (to.magnitude < Glade.RingRadius || Vector3.Angle(ahead, to) < 45f);
                looked = looking ? looked + Time.unscaledDeltaTime : 0f;
                if (looked < 1.2f || story.IsBusy) return;
                State.linneaFound = true;
                sprout.SetActive(true);
                game.SaveNow();
            }
            // Chưa cầm sổ thì trang này đợi tới lúc cầm.
            if (State.hasNotebook && !State.HasPage(NotebookPage.Linnea) && !story.IsBusy)
            {
                State.AddPage(NotebookPage.Ring);
                State.AddPage(NotebookPage.Linnea);
                story.Announce(NotebookPage.Linnea, "Trong sổ, khung bỏ trống vừa có tên. Nhấn N để xem.");
            }
        }

        private void UpdateSprout()
        {
            if (!State.linneaFound || State.sproutSeen || !game.player.IsNearPlant || story.IsBusy) return;
            State.sproutSeen = true;
            story.Tell("Cạnh cây bồ công anh có một mầm lạ. Bạn chưa từng gieo nó.");
        }

        private void SetBrook()
        {
            if (State.gladeOpen && !brook.isPlaying) brook.Play();
            if (!State.gladeOpen) brook.Stop();
        }

        public string Hint()
        {
            if (story == null || !State.gladeOpen || !game.player.IsAtGladeEnd || State.mistLooped) return null;
            return "Lối mòn còn đi tiếp, nhưng sương che kín. Có tiếng nước, nghe không rõ ở phía nào.";
        }
    }
}
