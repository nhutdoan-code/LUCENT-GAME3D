using UnityEngine;

namespace Lucent
{
    /// <summary>Bảng thông tin tạm cho M2. Giao diện thật sẽ làm sau.</summary>
    public class GameHud : MonoBehaviour
    {
        private const float PanelWidth = 270f;
        private const float SeatedHeight = 338f;
        private const float Margin = 10f;

        public GameController game;

        private GUIStyle label, title, message;
        private float resetConfirmUntil;

        // Chỉ phóng theo số nguyên để chữ không bị nhòe.
        private bool HasNotebook { get { return game.story != null && game.story.State.hasNotebook; } }
        private float WalkingHeight { get { return (HasNotebook ? 206f : 184f) + (CanPutDown ? 44f : 22f); } }
        private bool CanPutDown { get { return game.home != null && game.home.CanPutDown; } }
        private bool IsWalking { get { return game.player != null && !game.player.IsSeated; } }
        private static float Scale { get { return Mathf.Max(1f, Mathf.RoundToInt(Screen.height / 1000f)); } }

        public static string StageName(GrowthStage stage)
        {
            switch (stage)
            {
                case GrowthStage.Seed: return "Hạt";
                case GrowthStage.Seedling: return "Cây con";
                case GrowthStage.Rosette: return "Cụm lá";
                case GrowthStage.Bud: return "Nụ";
                case GrowthStage.Flower: return "Hoa vàng";
                default: return "Cầu hạt trắng";
            }
        }

        public bool IsPointerOverPanel()
        {
            float x = Input.mousePosition.x / Scale;
            float y = (Screen.height - Input.mousePosition.y) / Scale;
            return !IsWalking && new Rect(Margin, Margin, PanelWidth, SeatedHeight).Contains(new Vector2(x, y));
        }

        private void OnGUI()
        {
            if (game.Plant == null || game.story != null && game.story.notebook.IsOpen) return;
            CreateStyles();
            GUI.matrix = Matrix4x4.Scale(new Vector3(Scale, Scale, 1f));

            DandelionState s = game.Plant.State;
            float x = Margin + 12f;
            float width = PanelWidth - 24f;
            float y = Margin + 8f;

            Fill(new Rect(Margin, Margin, PanelWidth, IsWalking ? WalkingHeight : SeatedHeight), new Color(0f, 0f, 0f, 0.6f));

            bool settingSeed = game.Plant.Growth >= 4.5f && !game.Plant.ReadyToRelease && !game.Plant.IsFading;
            GUI.Label(new Rect(x, y, width, 24f), (settingSeed ? "Hoa khép, đang kết hạt" : game.Plant.IsFading ? "Hạt đã bay" : StageName(game.Plant.Stage)) + "  (đời " + s.generation + ")", title);
            y += 26f;
            string growth = game.Plant.IsFading ? "Cây tàn dần" : game.Plant.ReadyToRelease ? "Sẵn sàng thả hạt" : "Lớn lên";
            float amount = game.Plant.IsFading ? 1f - game.Plant.FadeAmount : game.Plant.ReadyToRelease ? 1f : s.progress;
            Bar(x, ref y, width, growth, amount, new Color(0.55f, 0.78f, 0.35f));
            Bar(x, ref y, width, "Nước", s.water / 100f, new Color(0.35f, 0.62f, 0.90f));
            Bar(x, ref y, width, "Nắng", s.light / 100f, new Color(0.95f, 0.78f, 0.30f));
            Bar(x, ref y, width, "Sức khỏe", s.health / 100f, new Color(0.88f, 0.42f, 0.38f));

            DrawWind(x, y, width);
            y += 30f;
            GUI.Label(new Rect(x, y, width, 20f), "Bồ công anh mới trong vườn: " + game.meadow.Count, label);
            y += 26f;

            if (IsWalking)
            {
                y -= 4f;
                if (HasNotebook) { GUI.Label(new Rect(x, y, width, 22f), "N: mở sổ", label); y += 22f; }
                if (CanPutDown) { GUI.Label(new Rect(x, y, width, 22f), "G: đặt món đang cầm xuống", label); y += 22f; }
                GUI.Label(new Rect(x, y, width, 22f), "H: xem tất cả các phím", label);
            }
            if (IsWalking) DrawAimDot();
            else DrawButtons(x, y, width);

            DrawMessage(s);
            if (showKeys) DrawKeys();
        }

        private void DrawButtons(float x, float y, float width)
        {
            if (GUI.Button(new Rect(x, y, 119f, 26f), game.can != null ? "Tưới (Q)  còn " + game.Weather.State.can : "Tưới nước (Q)")) game.WaterPlant();
            GUI.enabled = game.Plant.ReadyToRelease;
            if (GUI.Button(new Rect(x + 127f, y, 119f, 26f), "Thả hạt (Space)")) game.ReleaseSeeds();
            GUI.enabled = true;
            y += 31f;
            if (GUI.Button(new Rect(x, y, 119f, 26f), game.FastForward ? "Tắt tua (T)" : "Tua x10 (T)")) game.ToggleFastForward();
            DrawResetButton(new Rect(x + 127f, y, 119f, 26f));
            y += 31f;
            if (GUI.Button(new Rect(x, y, width, 26f), "Ngắm gần cây (F)")) game.ToggleCloseLook();
            y += 31f;
            GUI.Label(new Rect(x, y, width, 22f), HasNotebook ? "E: đứng dậy đi dạo      N: mở sổ" : "Nhấn E để đứng dậy đi dạo", label);
            GUI.Label(new Rect(x, y + 22f, width, 22f), "H: xem tất cả các phím", label);
        }

        // ---------------------------------------------------------------- Bảng phím
        private bool showKeys;

        // Phím, việc. Dòng chỉ có vế đầu là tên nhóm.
        private static readonly string[,] Keys =
        {
            { "ĐI LẠI", null },
            { "W A S D", "Đi" }, { "Shift (giữ)", "Chạy" }, { "Chuột", "Nhìn quanh; khi ngồi thì giữ chuột và kéo" },
            { "E", "Ngồi xuống hoặc đứng dậy, khi ở cạnh cây" },
            { "Esc", "Hiện con trỏ chuột; bấm vào màn hình để đi tiếp" },
            { "CHĂM CÂY", null },
            { "Q", "Tưới bồ công anh, hoặc luống đang nhìn vào" }, { "C", "Xách bình tưới lên, hoặc đặt lại chỗ cũ" }, { "Space", "Thả hạt, khi cầu hạt đã trắng và trời khô" },
            { "F", "Ngắm gần cây" }, { "R", "Nhìn thẳng lại về phía cây, khi đang ngồi" }, { "T", "Tua nhanh thời gian" },
            { "ĐỒ VẬT", null },
            { "E", "Nhặt lên; đặt vào hõm đá, lên bậu cửa sổ" }, { "G", "Đặt món đang cầm, hoặc rổ, xuống" },
            { "E", "Xách rổ cây giống; ở luống thì trồng, giữ E để trồng liên tiếp" },
            { "E", "Múc nước đầy bình, khi đứng ở thùng hoặc suối" },
            { "CUỐN SỔ", null },
            { "N", "Mở hoặc đóng sổ" }, { "A D", "Lật trang" }, { "W S", "Sang vùng khác" },
            { "KHÁC", null },
            { "H", "Mở hoặc đóng bảng này" }, { "F3", "Số khung hình mỗi giây" }, { "F4  F6", "Phím thử: mưa, dòng suối" }, { "F7  F8", "Phím thử: luống lớn thêm 10%, bỏ khát 90 giây" }
        };

        private void Update()
        {
            bool reading = game.story != null && game.story.notebook.IsOpen;
            if (reading) showKeys = false;
            else if (Input.GetKeyDown(KeyCode.H)) showKeys = !showKeys;
            else if (showKeys && Input.GetKeyDown(KeyCode.Escape)) showKeys = false;
        }

        private void DrawKeys()
        {
            const float w = 560f, line = 23f;
            int rows = Keys.GetLength(0);
            float h = rows * line + 5f * 8f + 28f;
            Rect r = new Rect((Screen.width / Scale - w) * 0.5f, Mathf.Max(8f, (Screen.height / Scale - h) * 0.5f), w, h);
            Fill(r, new Color(0.04f, 0.05f, 0.05f, 0.88f));
            float y = r.y + 10f;
            for (int i = 0; i < rows; i++)
            {
                if (Keys[i, 1] == null)
                {
                    y += 8f;
                    GUI.Label(new Rect(r.x + 24f, y, w - 48f, line), Keys[i, 0], title);
                }
                else
                {
                    GUI.Label(new Rect(r.x + 24f, y, 110f, line), Keys[i, 0], label);
                    GUI.Label(new Rect(r.x + 140f, y, w - 160f, line), Keys[i, 1], label);
                }
                y += line;
            }
        }

        private static void DrawAimDot()
        {
            Fill(new Rect(Screen.width / Scale * 0.5f - 1.5f, Screen.height / Scale * 0.5f - 1.5f, 3f, 3f), new Color(1f, 1f, 1f, 0.55f));
        }

        private void DrawMessage(DandelionState s)
        {
            string text = game.HasMessage ? game.Message : Hint(s);
            if (!string.IsNullOrEmpty(text))
            {
                float w = Mathf.Min(620f, Screen.width / Scale - 40f);
                Rect r = new Rect((Screen.width / Scale - w) * 0.5f, Screen.height / Scale - 58f, w, 44f);
                Fill(r, new Color(0f, 0f, 0f, 0.6f));
                GUI.Label(r, text, message);
            }
        }

        private string Hint(DandelionState s)
        {
            bool near = game.player == null || game.player.IsNearPlant;
            if (IsWalking && Cursor.lockState != CursorLockMode.Locked) return "Bấm vào màn hình để đi tiếp.";
            string told = game.story != null ? game.story.Hint() : null;
            if (told != null) return told;
            if (IsWalking && game.player.IsAtLockedGate) return "Cổng cài then từ phía bên kia. Trong rừng im ắng lạ thường.";
            if (game.player != null && game.player.IsOutsideGate) return null; // đang khám phá thì để yên
            if (s.water < DandelionSim.ThirstyBelow)
                return near ? game.can != null && game.Weather.State.can == 0 ? "Cây đang khát mà bình đã cạn. Thùng nước mưa ở góc phải nhà." : "Cây đang khát. Nhấn Q để tưới." : "Cây bồ công anh đang khát. Hãy quay lại chỗ cây.";
            if (game.Plant.ReadyToRelease && game.Weather.IsDamp) return near ? "Trời ẩm, chùm lông của hạt khép lại. Đợi khô rồi hạt mới bay." : null;
            if (game.Plant.ReadyToRelease)
                return near
                    ? "Hạt đã chín, gió đang thổi " + game.Wind.DirectionName() + ". Nhấn Space để thả hạt."
                    : "Hạt đã chín. Hãy quay lại chỗ cây.";
            if (IsWalking && near) return "Nhấn E để ngồi xuống ngắm cây.";
            if (game.player != null && !game.player.HasStoodUp) return "Nhấn E để đứng dậy. Đi bằng W A S D, giữ Shift để chạy, nhìn bằng chuột.";
            return null;
        }

        private void DrawWind(float x, float y, float width)
        {
            GUI.Label(new Rect(x + 30f, y + 3f, width - 30f, 20f), "Gió thổi " + game.Wind.DirectionName(), label);

            // Mũi tên hướng lên nghĩa là gió thổi đúng về phía bạn đang nhìn.
            Matrix4x4 saved = GUI.matrix;
            float angle = game.Wind.Yaw - Camera.main.transform.eulerAngles.y;
            Vector2 center = new Vector2(x + 12f, y + 13f);
            GUI.matrix = saved * Matrix4x4.Translate(center) * Matrix4x4.Rotate(Quaternion.Euler(0f, 0f, angle));
            Fill(new Rect(-1.5f, -6f, 3f, 16f), Color.white);
            Fill(new Rect(-3.5f, -8f, 7f, 3f), Color.white);
            Fill(new Rect(-1.5f, -11f, 3f, 3f), Color.white);
            GUI.matrix = saved;
        }

        private void DrawResetButton(Rect r)
        {
            bool confirming = Time.unscaledTime < resetConfirmUntil;
            if (!GUI.Button(r, confirming ? "Chắc chắn?" : "Chơi lại")) return;
            if (confirming)
            {
                resetConfirmUntil = 0f;
                game.ResetGame();
            }
            else resetConfirmUntil = Time.unscaledTime + 4f;
        }

        private void Bar(float x, ref float y, float width, string name, float value, Color color)
        {
            GUI.Label(new Rect(x, y, 115f, 20f), name, label);
            Rect r = new Rect(x + 118f, y + 5f, width - 118f, 10f);
            Fill(r, new Color(1f, 1f, 1f, 0.18f));
            r.width *= Mathf.Clamp01(value);
            Fill(r, color);
            y += 23f;
        }

        private static void Fill(Rect r, Color color)
        {
            Color saved = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = saved;
        }

        private void CreateStyles()
        {
            if (label != null) return;
            label = new GUIStyle(GUI.skin.label) { fontSize = 13 };
            label.normal.textColor = Color.white;
            title = new GUIStyle(label) { fontSize = 16, fontStyle = FontStyle.Bold };
            message = new GUIStyle(label) { fontSize = 15, alignment = TextAnchor.MiddleCenter, wordWrap = true };
        }
    }
}
