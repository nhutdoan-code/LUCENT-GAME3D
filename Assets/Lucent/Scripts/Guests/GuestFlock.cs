using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Những vị khách của khu vườn: hai con sẻ thông vàng, đàn ong nghệ, hai con bướm vàng chanh, cùng tiếng chim xa.
    /// Mỗi ngày có một lúc cả rừng im bặt vài giây. Game cố ý không giải thích.
    /// </summary>
    public class GuestFlock : MonoBehaviour
    {
        private const int MaxBees = 6;
        private const float SongVolume = 0.30f;
        private const float HushSeconds = 6.5f;
        private const float InsectsUntilZ = 28f; // qua cửa rừng thì ong bướm không theo nữa

        [Header("Do menu Lucent > M5.6 gán")]
        public GameController game;
        public GuestPart birdBody, birdHead, birdFolded, birdOpen, birdLegs;
        public GuestPart beeBody, beeWing, butterflyBody, butterflyWing;
        public Vector3[] perches;
        public AudioClip songs, twitter, buzz;

        private readonly List<P3> flowers = new List<P3>();
        private BirdMind[] birds;
        private BirdBody[] birdBodies;
        private InsectMind[] bees, butterflies;
        private InsectBody[] beeBodies, butterflyBodies;
        private AudioSource song, bee;
        private AudioSource[] calls;
        private float flowersAge = 99f, stillFor;
        private float hushAt, hushLeft, lastTime;
        private float looked;
        private NotebookPage lookingAt;

        /// <summary>1 là bình thường, 0 là cả bãi cỏ cũng đứng lại.</summary>
        public float Breath { get; private set; }

        private StoryState State { get { return game.story.State; } }

        private void Awake()
        {
            Breath = 1f;
            P3[] tops = new P3[perches.Length];
            for (int i = 0; i < tops.Length; i++) tops[i] = ToP3(perches[i]);
            int seed = System.Environment.TickCount;

            birds = new[] { new BirdMind(tops, seed, 0f), new BirdMind(tops, seed + 1, 1f) };
            birdBodies = new BirdBody[birds.Length];
            calls = new AudioSource[birds.Length];
            for (int i = 0; i < birds.Length; i++)
            {
                birdBodies[i] = new BirdBody(transform, birdBody, birdHead, birdFolded, birdOpen, birdLegs);
                calls[i] = Source(birdBodies[i].Root, null, 2f, 26f);
            }

            bees = new InsectMind[MaxBees];
            beeBodies = new InsectBody[MaxBees];
            for (int i = 0; i < MaxBees; i++)
            {
                bees[i] = new InsectMind(true, seed + 10 + i);
                beeBodies[i] = new InsectBody(transform, true, beeBody, beeWing);
            }
            butterflies = new InsectMind[2];
            butterflyBodies = new InsectBody[2];
            for (int i = 0; i < 2; i++)
            {
                butterflies[i] = new InsectMind(false, seed + 30 + i);
                butterflyBodies[i] = new InsectBody(transform, false, butterflyBody, butterflyWing);
            }

            song = Source(transform, songs, 1f, 500f);
            song.spatialBlend = 0f;
            song.loop = true;
            song.volume = 0f;
            song.Play();
            bee = Source(new GameObject("TiengOng").transform, buzz, 0.35f, 5f);
            bee.transform.SetParent(transform, false);
            bee.loop = true;
            bee.volume = 0f;
            bee.Play();
        }

        private static AudioSource Source(Transform at, AudioClip clip, float near, float far)
        {
            AudioSource s = at.gameObject.AddComponent<AudioSource>();
            s.clip = clip;
            s.playOnAwake = false;
            s.spatialBlend = 1f;
            s.rolloffMode = AudioRolloffMode.Linear;
            s.minDistance = near;
            s.maxDistance = far;
            return s;
        }

        /// <summary>Vừa nạp game hoặc chơi lại từ đầu.</summary>
        public void Restore()
        {
            birds[0].Trust = State.birdTrust;
            birds[1].Trust = State.birdTrust * 0.8f;
            hushLeft = 0f;
            lastTime = game.day.TimeOfDay;
            PickHush();
        }

        private void PickHush() { hushAt = Random.Range(0.36f, 0.62f); }

        private void Update()
        {
            if (game == null || game.Plant == null || game.story == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Transform eye = Camera.main.transform;
            bool reading = game.story.notebook.IsOpen;

            bool raining = game.Weather.IsRaining; // mưa thì chim, ong, bướm đi trú cả
            stillFor = game.player.IsSeated ? stillFor + dt : 0f;
            UpdateHush(dt, eye.position);
            Surroundings s = new Surroundings
            {
                player = new P3(eye.position.x, 0f, eye.position.z),
                lookYaw = eye.eulerAngles.y,
                seated = game.player.IsSeated,
                speed = reading ? 0f : game.player.Speed,
                stillFor = stillFor,
                daylight = game.day.Sunlight > 0.12f && !raining,
                hush = hushLeft > 0f
            };

            flowersAge += dt;
            if (flowersAge > 1f) FindFlowers(eye.position);

            for (int i = 0; i < birds.Length; i++)
            {
                // Mỗi đời cây, con chim quen chỉ mang đi một hạt.
                s.ripe = i == 0 && game.Plant.ReadyToRelease && State.birdSeedGeneration != game.Plant.State.generation;
                birds[i].Tick(dt, s);
                birdBodies[i].Show(birds[i]);
                if (birds[i].Sings && !s.hush)
                {
                    calls[i].pitch = Random.Range(0.94f, 1.08f);
                    calls[i].PlayOneShot(twitter, 0.55f);
                }
                if (s.hush && calls[i].isPlaying) calls[i].Stop();
            }
            State.birdTrust = birds[0].Trust;
            birds[1].Trust = Mathf.Max(birds[1].Trust, birds[0].Trust * 0.8f);
            SowDroppedSeed();

            Surroundings forInsects = s;
            forInsects.daylight = s.daylight && eye.position.z < InsectsUntilZ;
            int wanted = Mathf.Min(MaxBees, 2 + game.meadow.Count / 3);
            for (int i = 0; i < MaxBees; i++)
            {
                Surroundings b = forInsects;
                b.daylight &= i < wanted;
                bees[i].Tick(dt, b, flowers);
                beeBodies[i].Show(bees[i]);
            }
            for (int i = 0; i < butterflies.Length; i++)
            {
                butterflies[i].Tick(dt, forInsects, flowers);
                butterflyBodies[i].Show(butterflies[i]);
            }

            UpdateSound(dt, eye.position, s.daylight);
            if (!reading) Notice(dt, eye);
        }

        // Mỗi ngày một lần, khi người chơi đang ở vườn: tiếng chim tắt, cỏ đứng lại, con chim quay đầu về phía cổng rừng.
        private void UpdateHush(float dt, Vector3 eye)
        {
            float now = game.day.TimeOfDay;
            if (now < lastTime - 0.5f) PickHush();
            bool due = lastTime < hushAt && now >= hushAt;
            lastTime = now;
            if (due)
            {
                bool fits = State.gateOpen && !game.Weather.IsRaining && eye.z < InsectsUntilZ && !game.FastForward && !game.story.IsBusy;
                if (fits) hushLeft = HushSeconds;
                else if (hushAt < 0.62f) hushAt += 0.03f; // chưa tiện thì chờ thêm một lát
            }
            if (hushLeft > 0f)
            {
                hushLeft -= dt;
                Breath = Mathf.MoveTowards(Breath, 0f, dt * 1.6f);
            }
            else Breath = Mathf.MoveTowards(Breath, 1f, dt * 0.45f);
        }

        private void FindFlowers(Vector3 eye)
        {
            flowersAge = 0f;
            flowers.Clear();
            game.meadow.CollectBlooms(flowers, eye.x, eye.z, 11f);
            if (game.grass != null) game.grass.CollectClover(flowers, eye.x, eye.z, 4.5f);
            if (game.Plant.Stage == GrowthStage.Flower && game.Plant.Growth > 4.1f && game.Plant.Growth < 4.4f)
            {
                Vector3 head = game.plantView.HeadPosition;
                flowers.Add(new P3(head.x, head.y + 0.010f, head.z));
            }
        }

        // Con chim đã quen tha một hạt đi rồi đánh rơi ở chân cột rào: ít lâu sau chỗ đó có một bông mới.
        private void SowDroppedSeed()
        {
            P3? seed = birds[0].TakeSeed();
            if (!seed.HasValue) return;
            State.birdSeedGeneration = game.Plant.State.generation;
            for (int i = 0; i < 16; i++)
            {
                float a = Random.Range(0f, 6.2832f), r = Random.Range(0.16f, 0.60f);
                if (game.meadow.Sow(seed.Value.x + Mathf.Sin(a) * r, seed.Value.z + Mathf.Cos(a) * r, 2f)) break;
            }
            game.SaveNow();
        }

        private void UpdateSound(float dt, Vector3 eye, bool daylight)
        {
            bool hush = hushLeft > 0f;
            // Cây héo thì rừng cũng im đi, chăm lại thì tiếng chim trở lại.
            float care = Mathf.Lerp(0.3f, 1f, game.Plant.State.health / 60f);
            float day = daylight ? care * SongVolume * Mathf.Lerp(0.6f, 1f, 1f - Mathf.Clamp01((game.day.TimeOfDay - 0.05f) / 0.35f)) : 0f;
            // Tắt gần như ngay lập tức, rồi mới dè dặt trở lại.
            song.volume = Mathf.MoveTowards(song.volume, hush ? 0f : day, dt * (hush ? 1.6f : 0.06f));

            InsectMind nearest = null;
            float best = 25f;
            foreach (InsectMind b in bees)
            {
                if (b.State == InsectMind.Doing.Away) continue;
                float d = (b.Position - ToP3(eye)).Length;
                if (d >= best) continue;
                best = d;
                nearest = b;
            }
            float loud = nearest == null || hush ? 0f : nearest.State == InsectMind.Doing.Flying ? 0.34f : 0.05f;
            bee.volume = Mathf.MoveTowards(bee.volume, loud, dt * 1.2f);
            if (nearest == null) return;
            bee.transform.position = new Vector3(nearest.Position.x, nearest.Position.y, nearest.Position.z);
            bee.pitch = 0.96f + 0.10f * Mathf.Sin(Time.unscaledTime * 1.9f);
        }

        // Nhìn thấy vị khách nào ở đủ gần thì trong sổ có thêm hình của nó.
        private void Notice(float dt, Transform eye)
        {
            if (!State.hasNotebook || game.story.IsBusy) return;
            NotebookPage page = NotebookPage.Siskin;
            bool seen = false;
            foreach (BirdMind b in birds)
                if (b.State == BirdMind.Doing.Perched || b.State == BirdMind.Doing.Foraging) seen |= Sees(eye, b.Position, 6f, 9f, page);
            if (!seen)
            {
                page = NotebookPage.Butterfly;
                foreach (InsectMind b in butterflies) if (b.State == InsectMind.Doing.Resting) seen |= Sees(eye, b.Position, 3.2f, 9f, page);
            }
            if (!seen)
            {
                page = NotebookPage.Bumblebee;
                foreach (InsectMind b in bees) if (b.State == InsectMind.Doing.Resting) seen |= Sees(eye, b.Position, 2.4f, 9f, page);
            }
            looked = seen && page == lookingAt ? looked + dt : 0f;
            lookingAt = page;
            if (looked < 0.8f) return;
            looked = 0f;
            State.AddPage(page);
            game.story.AnnounceGuest("Sổ vừa có thêm một vị khách. Nhấn N để xem.");
        }

        private bool Sees(Transform eye, P3 at, float distance, float angle, NotebookPage page)
        {
            if (State.HasPage(page)) return false;
            Vector3 to = new Vector3(at.x, at.y + 0.02f, at.z) - eye.position;
            return to.magnitude < distance && Vector3.Angle(eye.forward, to) < angle;
        }

        private static P3 ToP3(Vector3 v) { return new P3(v.x, v.y, v.z); }
    }
}
