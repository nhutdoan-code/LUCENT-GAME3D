using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    /// <summary>Cuốn sổ mở ra trên màn hình: tranh bên trái, chữ bên phải.</summary>
    public class NotebookView : MonoBehaviour
    {
        // Cỡ của ảnh nền; mọi vị trí bên dưới tính theo cỡ này rồi phóng theo màn hình.
        private const float SpreadWidth = 1600f;
        private const float SpreadHeight = 1100f;

        private struct Entry
        {
            public string name, latin, text;
        }

        private static readonly Entry[] Entries =
        {
            new Entry
            {
                name = "Bồ công anh", latin = "Taraxacum officinale",
                text = "Hoa mở buổi sáng, khép lại khi trời tối. Mỗi bông là cả trăm hoa nhỏ chung một đế.\n\nHạt bay được nhờ chùm lông xòe ra như chiếc dù."
            },
            new Entry
            {
                name = "Bạch dương", latin = "Betula pendula",
                text = "Vỏ trắng, bong ra thành lớp mỏng như giấy. Cành non rủ xuống và lay động dù gió rất nhẹ.\n\nCây ưa sáng, thường mọc trước tiên ở khoảng đất trống."
            },
            new Entry
            {
                name = "Vân sam Na Uy", latin = "Picea abies",
                text = "Lá kim ngắn, mọc quanh cành. Quả nón dài, treo chúc xuống.\n\nCành thấp rủ gần chạm đất. Dưới tán, ban ngày vẫn tối."
            },
            new Entry
            {
                name = "Thông đỏ châu Âu", latin = "Pinus sylvestris",
                text = "Lá kim mọc từng đôi. Nửa trên thân cây có màu cam, sáng lên lúc chiều muộn.\n\nCây già chỉ còn tán ở trên cao."
            },
            new Entry { name = "", latin = "", text = "" }
        };

        [Header("Do menu Lucent > M5.3 gán")]
        public Texture2D spread;
        public Texture2D[] drawings; // cùng thứ tự với NotebookPage
        public Font font;

        private readonly List<NotebookPage> pages = new List<NotebookPage>();
        private int current;
        private NotebookPage? next;
        private float openedAt;
        private GUIStyle title, latin, body, footer;

        public bool IsOpen { get; private set; }

        public static string NameOf(NotebookPage page) { return Entries[(int)page].name; }

        /// <summary>Lần mở sổ tới sẽ mở đúng trang này.</summary>
        public void ShowNext(NotebookPage page) { next = page; }

        public void Open(StoryState state)
        {
            pages.Clear();
            for (int i = 0; i < Entries.Length; i++)
                if (state.HasPage((NotebookPage)i)) pages.Add((NotebookPage)i);
            if (next.HasValue) current = pages.IndexOf(next.Value);
            next = null;
            current = Mathf.Max(0, Mathf.Min(current, pages.Count - 1));
            openedAt = Time.unscaledTime;
            IsOpen = true;
        }

        public void Close() { IsOpen = false; }

        private void Update()
        {
            if (!IsOpen) return;
            if (Input.GetKeyDown(KeyCode.D) || Input.GetKeyDown(KeyCode.RightArrow)) Turn(1);
            if (Input.GetKeyDown(KeyCode.A) || Input.GetKeyDown(KeyCode.LeftArrow)) Turn(-1);
        }

        private void Turn(int by)
        {
            int target = Mathf.Max(0, Mathf.Min(current + by, pages.Count - 1));
            if (target == current) return;
            current = target;
            openedAt = Time.unscaledTime;
        }

        private void OnGUI()
        {
            if (!IsOpen) return;
            GUI.depth = -10; // nằm trên bảng thông tin

            float k = Mathf.Min(Screen.height * 0.86f / SpreadHeight, Screen.width * 0.92f / SpreadWidth);
            float left = (Screen.width - SpreadWidth * k) * 0.5f, top = (Screen.height - SpreadHeight * k) * 0.5f;
            Styles(k);

            GUI.color = new Color(0f, 0f, 0f, 0.55f);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture);
            GUI.color = Color.white;
            GUI.DrawTexture(new Rect(left, top, SpreadWidth * k, SpreadHeight * k), spread);

            if (pages.Count == 0)
            {
                GUI.Label(Area(left, top, k, 880f, 380f, 600f, 200f), "Chưa có trang nào.", latin);
            }
            else
            {
                // Mực và màu hiện dần lên mặt giấy.
                float ink = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((Time.unscaledTime - openedAt) / 0.9f));
                NotebookPage page = pages[current];
                Entry e = Entries[(int)page];
                GUI.color = new Color(1f, 1f, 1f, ink);
                GUI.DrawTexture(Area(left, top, k, 85f, 140f, 640f, 823f), drawings[(int)page]);
                GUI.Label(Area(left, top, k, 880f, 180f, 640f, 100f), e.name, title);
                GUI.Label(Area(left, top, k, 880f, 275f, 640f, 60f), e.latin, latin);
                GUI.Label(Area(left, top, k, 880f, 380f, 590f, 520f), e.text, body);
                GUI.color = Color.white;
            }

            string turn = pages.Count > 1 ? "A, D: lật trang      " + (current + 1) + " / " + pages.Count + "      " : "";
            GUI.Label(Area(left, top, k, 880f, 960f, 640f, 60f), turn + "N: gấp sổ", footer);
        }

        private static Rect Area(float left, float top, float k, float x, float y, float w, float h)
        {
            return new Rect(left + x * k, top + y * k, w * k, h * k);
        }

        private void Styles(float k)
        {
            if (title == null)
            {
                title = Style(new Color(0.20f, 0.16f, 0.14f));
                latin = Style(new Color(0.43f, 0.36f, 0.30f));
                body = Style(new Color(0.24f, 0.20f, 0.17f));
                footer = Style(new Color(0.43f, 0.36f, 0.30f, 0.85f));
            }
            title.fontSize = Mathf.RoundToInt(74f * k);
            latin.fontSize = Mathf.RoundToInt(40f * k);
            body.fontSize = Mathf.RoundToInt(38f * k);
            footer.fontSize = Mathf.RoundToInt(28f * k);
        }

        private GUIStyle Style(Color color)
        {
            GUIStyle s = new GUIStyle(GUI.skin.label) { font = font, wordWrap = true };
            s.normal.textColor = color;
            s.hover.textColor = color;
            return s;
        }
    }
}
