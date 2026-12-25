using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Chương 3: con suối. Đi thẳng vào sương thì tiếng nước lùi ra xa và người chơi lại thấy mình ở chỗ cũ.
    /// Sổ ghi quả linnea bám lông thú mà đi: lần theo dấu chân và mầm linnea thì tới suối.
    /// Dấu chân chỉ có sau khi người chơi đã thấy mầm lạ ở nhà.
    /// </summary>
    public class ChapterThree : MonoBehaviour
    {
        // Lối mòn trong sương: từ đây màn hình mờ dần, tới cuối thì quay về đầu.
        private const float FogFromZ = 60.5f;
        private const float FogFullZ = 64f;
        private const float BackAtZ = 62.4f;
        private const float ThinMist = 0.10f;

        private static readonly Vector3 BrookPlace = new Vector3(38.2f, 0.4f, 47f);
        private const float BrookVolume = 0.75f;

        [Header("Do menu Lucent > M5.5 gán")]
        public MistBank trackMist;
        public GameObject tracks;     // dấu chân và mầm linnea dọc lối thú
        public GameObject creekParts; // nước, hoa: chỉ vẽ khi ở gần
        public DriftingSeeds drifting;
        public Vector3[] flowers;

        private GameController game;
        private ChapterOne story;
        private AudioSource brook;
        private float looked, watched;
        private float veil;      // độ dày của màn sương phủ lên màn hình, 0..1
        private float veilHold;  // giữ kín một nhịp sau khi quay về chỗ cũ

        private StoryState State { get { return story.State; } }
        private bool IsOpen { get { return State.gladeOpen && State.sproutSeen; } }

        public void Restore(GameController owner, ChapterOne chapterOne, AudioSource brookSource)
        {
            game = owner;
            story = chapterOne;
            brook = brookSource;
            looked = watched = veil = veilHold = 0f;
            ApplyOpen();
        }

        private void ApplyOpen()
        {
            trackMist.SetAmount(IsOpen ? ThinMist : 1f);
            tracks.SetActive(IsOpen);
            game.player.Map.SetUnlocked(WalkArea.Creek, IsOpen);
            drifting.Show(IsOpen, game.plantView.realSeedMesh, game.plantView.realSeedMaterial);
        }

        private void Update()
        {
            if (game == null || story == null || !State.gladeOpen) return;
            Vector3 eye = Camera.main.transform.position;

            // Mầm ở nhà vừa được thấy: trong rừng đổi khác, nhưng lúc này người chơi đang ở vườn nên không thấy lúc đổi.
            if (IsOpen != tracks.activeSelf) ApplyOpen();
            creekParts.SetActive(eye.z > 24f);

            UpdateLoop(eye);
            UpdateBrook(eye);
            if (!IsOpen) return;

            if (!State.tracksSeen && !story.IsBusy && !game.player.IsSeated && Glade.RingDistance(eye.x, eye.z) < 6.5f)
            {
                State.tracksSeen = true;
                story.Tell("Trên đất ẩm có dấu chân. Lúc trước chưa có.");
            }
            UpdateFlowers(eye);
            UpdateDrift(eye);
        }

        private void UpdateLoop(Vector3 eye)
        {
            bool onTrail = !game.player.IsSeated && Glade.TrailDistance(eye.x, eye.z) < 3f;
            float wanted = onTrail ? Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(FogFromZ, FogFullZ, eye.z)) : 0f;
            if (veilHold > 0f)
            {
                veilHold -= Time.unscaledDeltaTime;
                wanted = 1f;
            }
            float speed = wanted > veil ? 2.5f : 0.45f;
            veil = Mathf.MoveTowards(veil, wanted, Time.unscaledDeltaTime * speed);

            if (!onTrail || eye.z < FogFullZ || veil < 0.98f) return;
            // Vẫn đi thẳng, nhưng lối mòn lại dẫn ra trảng.
            float x = GrassGenerator.PathCenter(BackAtZ), ahead = GrassGenerator.PathCenter(BackAtZ - 2f);
            game.player.MoveTo(x, BackAtZ, Mathf.Atan2(ahead - x, -2f) * Mathf.Rad2Deg);
            veilHold = 0.8f;
            if (!State.mistLooped)
            {
                State.mistLooped = true;
                story.Tell("Bạn đi thẳng, mà lại ra đúng chỗ cũ. Tiếng nước vẫn ở xa.");
            }
        }

        // Trên lối mòn, tiếng nước luôn ở phía trước và càng đi tới càng nhỏ. Ở chỗ khác thì nó ở đúng con suối.
        private void UpdateBrook(Vector3 eye)
        {
            bool chasing = eye.z > 56f && Glade.TrailDistance(eye.x, eye.z) < 3f;
            float into = Mathf.InverseLerp(56f, FogFullZ, eye.z);
            Vector3 place = chasing ? new Vector3(eye.x + 8f, 0f, eye.z + Mathf.Lerp(17f, 30f, into)) : BrookPlace;
            float volume = !IsOpen || chasing ? Mathf.Lerp(0.55f, 0.22f, chasing ? into : 0f) : BrookVolume;
            float k = 1f - Mathf.Exp(-Time.unscaledDeltaTime / 1.2f);
            brook.transform.position = Vector3.Lerp(brook.transform.position, place, k);
            brook.volume = Mathf.Lerp(brook.volume, volume, k);
        }

        private void UpdateFlowers(Vector3 eye)
        {
            if (!State.forgetMeNotFound)
            {
                looked = LooksAtFlower(eye) ? looked + Time.unscaledDeltaTime : 0f;
                if (looked < 0.9f || story.IsBusy) return;
                State.forgetMeNotFound = true;
                game.SaveNow();
            }
            if (State.hasNotebook && !State.HasPage(NotebookPage.ForgetMeNot) && !story.IsBusy)
            {
                State.AddPage(NotebookPage.ForgetMeNot);
                story.Announce(NotebookPage.ForgetMeNot, "Sổ vừa hiện thêm một trang: Lưu ly nước. Nhấn N để xem.");
            }
        }

        private bool LooksAtFlower(Vector3 eye)
        {
            if (game.player.IsSeated) return false;
            Vector3 ahead = Camera.main.transform.forward;
            ahead.y = 0f;
            foreach (Vector3 f in flowers)
            {
                Vector3 to = new Vector3(f.x - eye.x, 0f, f.z - eye.z);
                if (to.sqrMagnitude < 2.2f * 2.2f && Vector3.Angle(ahead, to) < 40f) return true;
            }
            return false;
        }

        private void UpdateDrift(Vector3 eye)
        {
            if (State.driftSeen || !State.forgetMeNotFound || story.IsBusy) { watched = 0f; return; }
            Vector3 ahead = Camera.main.transform.forward;
            bool watching = Creek.StreamDistance(eye.x, eye.z) < 3.5f && Creek.Signed(eye.x, eye.z) < 1f && ahead.x > 0.2f;
            watched = watching ? watched + Time.unscaledDeltaTime : 0f;
            if (watched < 3.5f) return;
            State.driftSeen = true;
            story.Tell("Vài hạt trắng trôi trên mặt suối. Chúng đi ngược dòng.");
        }

        private void OnGUI()
        {
            if (veil <= 0.001f || story == null) return;
            GUI.depth = 5; // nằm dưới bảng thông tin và cuốn sổ
            Color c = Color.Lerp(RenderSettings.fogColor, RenderSettings.ambientSkyColor, 0.45f);
            c.a = veil;
            GUI.color = c;
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }
    }
}
