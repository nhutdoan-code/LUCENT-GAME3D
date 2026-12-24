using UnityEngine;

namespace Lucent
{
    /// <summary>Bảng thông tin tạm cho M2. Giao diện thật sẽ làm sau.</summary>
    public class GameHud : MonoBehaviour
    {
        private const float PanelWidth = 270f;
        private const float PanelHeight = 285f;
        private const float Margin = 10f;

        public GameController game;

        private GUIStyle label, title, message;
        private float resetConfirmUntil;

        // Chỉ phóng theo số nguyên để chữ không bị nhòe.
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
            return new Rect(Margin, Margin, PanelWidth, PanelHeight).Contains(new Vector2(x, y));
        }

        private void OnGUI()
        {
            if (game.Plant == null) return;
            CreateStyles();
            GUI.matrix = Matrix4x4.Scale(new Vector3(Scale, Scale, 1f));

            DandelionState s = game.Plant.State;
            float x = Margin + 12f;
            float width = PanelWidth - 24f;
            float y = Margin + 8f;

            Fill(new Rect(Margin, Margin, PanelWidth, PanelHeight), new Color(0f, 0f, 0f, 0.6f));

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
            GUI.Label(new Rect(x, y, width, 20f), ZoneText(), label);
            y += 26f;

            if (GUI.Button(new Rect(x, y, 119f, 26f), "Tưới nước (W)")) game.WaterPlant();
            GUI.enabled = game.Plant.ReadyToRelease;
            if (GUI.Button(new Rect(x + 127f, y, 119f, 26f), "Thả hạt (Space)")) game.ReleaseSeeds();
            GUI.enabled = true;
            y += 31f;
            if (GUI.Button(new Rect(x, y, 119f, 26f), game.FastForward ? "Tắt tua (T)" : "Tua x10 (T)")) game.ToggleFastForward();
            DrawResetButton(new Rect(x + 127f, y, 119f, 26f));
            y += 31f;
            if (GUI.Button(new Rect(x, y, width, 26f), "Ngắm gần cây (F)")) game.ToggleCloseLook();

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
            if (s.water < DandelionSim.ThirstyBelow) return "Cây đang khát. Bấm vào cây hoặc nhấn W để tưới.";
            if (!game.Plant.ReadyToRelease) return null;
            int zone = game.Wind.ZoneAhead();
            return zone < 0
                ? "Hạt đã chín. Chờ gió thổi về một trong hai gò đất."
                : "Gió đang thổi về phía " + game.zones[zone].displayName + ". Bấm vào cây hoặc nhấn Space để thả hạt.";
        }

        private void DrawWind(float x, float y, float width)
        {
            int zone = game.Wind.ZoneAhead();
            string where = zone < 0 ? "ra cánh đồng" : "về " + game.zones[zone].displayName;
            GUI.Label(new Rect(x + 30f, y + 3f, width - 30f, 20f), "Gió thổi " + where, label);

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

        private string ZoneText()
        {
            string text = "";
            for (int i = 0; i < game.zones.Length; i++)
            {
                if (i > 0) text += "   ";
                text += game.zones[i].displayName + ": " + (game.ZoneProgress(i) >= 1f ? "đã xanh" : "đất trống");
            }
            return text;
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
