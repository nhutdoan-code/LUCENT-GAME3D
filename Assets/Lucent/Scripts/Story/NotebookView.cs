using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Cuốn sổ mở ra trên màn hình. Hình và chữ đã vẽ sẵn trong ảnh (Tools/Blender/build_notebook.py).
    /// Trang đầu luôn có, tên loài chỉ được điền khi người chơi tìm ra cây.
    /// Dòng mực đỏ hiện chậm hơn phần còn lại: nó gợi chuyện, không chỉ đường.
    /// </summary>
    public class NotebookView : MonoBehaviour
    {
        // Cỡ của ảnh; mọi vị trí bên dưới tính theo cỡ này rồi phóng theo màn hình.
        private const float SpreadWidth = 2048f;
        private const float SpreadHeight = 1408f;
        private const int IndexPage = 0;

        private const float InkSeconds = 0.9f;
        private const float RedAfter = 1.8f;
        private const float RedSeconds = 2.2f;

        private struct NameLine
        {
            public NotebookPage page;
            public float x, y;
        }

        // Cùng thứ tự với NotebookPage. Loài chưa rõ thì không có tên.
        private static readonly string[] Names = { "Bồ công anh", "Bạch dương", "Vân sam Na Uy", "Thông châu Âu", "", "Linnea", "Lưu ly nước" };

        // Đường chấm để trống trên trang đầu.
        private static readonly NameLine[] Lines =
        {
            new NameLine { page = NotebookPage.Birch, x = 520f, y = 640f },
            new NameLine { page = NotebookPage.Dandelion, x = 520f, y = 1190f },
            new NameLine { page = NotebookPage.Spruce, x = 1460f, y = 560f },
            new NameLine { page = NotebookPage.Pine, x = 1460f, y = 1040f }
        };

        [Header("Do menu Lucent > M5.3 gán")]
        public Texture2D spread;
        public Texture2D[] ink;    // 0 là trang đầu, sau đó cùng thứ tự với NotebookPage
        public Texture2D[] redInk;
        public Font font;

        private readonly List<int> pages = new List<int>();
        private StoryState state;
        private int current;
        private int? next;
        private float openedAt;
        private GUIStyle nameStyle, footer;

        public bool IsOpen { get; private set; }

        public static string NameOf(NotebookPage page) { return Names[(int)page]; }

        /// <summary>Lần mở sổ tới sẽ mở đúng trang này.</summary>
        public void ShowNext(NotebookPage page) { next = (int)page + 1; }

        public void Open(StoryState story)
        {
            state = story;
            pages.Clear();
            pages.Add(IndexPage);
            for (int i = 0; i < Names.Length; i++)
            {
                NotebookPage page = (NotebookPage)i;
                // Tìm ra linnea rồi thì trang chưa có tên được thay bằng chính nó, đã tô màu.
                if (page == NotebookPage.Ring && state.HasPage(NotebookPage.Linnea)) continue;
                if (state.HasPage(page)) pages.Add(i + 1);
            }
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

            float k = Mathf.Min(Screen.height * 0.90f / SpreadHeight, Screen.width * 0.94f / SpreadWidth);
            Rect book = new Rect((Screen.width - SpreadWidth * k) * 0.5f, (Screen.height - SpreadHeight * k) * 0.5f, SpreadWidth * k, SpreadHeight * k);
            Styles(k);

            GUI.color = new Color(0f, 0f, 0f, 0.6f);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture);
            GUI.color = Color.white;
            GUI.DrawTexture(book, spread);

            float seconds = Time.unscaledTime - openedAt;
            int page = pages[current];
            GUI.color = new Color(1f, 1f, 1f, Appear(seconds, 0f, InkSeconds));
            GUI.DrawTexture(book, ink[page]);
            if (page == IndexPage)
                foreach (NameLine line in Lines)
                    if (state.HasPage(line.page))
                        GUI.Label(new Rect(book.x + line.x * k, book.y + (line.y - 96f) * k, 480f * k, 100f * k), NameOf(line.page), nameStyle);
            GUI.color = new Color(1f, 1f, 1f, Appear(seconds, RedAfter, RedSeconds));
            GUI.DrawTexture(book, redInk[page]);
            GUI.color = Color.white;

            string turn = pages.Count > 1 ? "A, D: lật trang        " : "";
            GUI.Label(new Rect(book.x + 150f * k, book.y + 1286f * k, 700f * k, 64f * k), turn + "N: gấp sổ", footer);
        }

        private static float Appear(float seconds, float after, float duration)
        {
            return Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((seconds - after) / duration));
        }

        private void Styles(float k)
        {
            if (nameStyle == null)
            {
                nameStyle = Style(new Color(0.18f, 0.16f, 0.23f), TextAnchor.LowerLeft);
                footer = Style(new Color(0.36f, 0.30f, 0.24f, 0.8f), TextAnchor.MiddleLeft);
            }
            nameStyle.fontSize = Mathf.RoundToInt(78f * k);
            footer.fontSize = Mathf.RoundToInt(44f * k);
        }

        private GUIStyle Style(Color color, TextAnchor anchor)
        {
            GUIStyle s = new GUIStyle(GUI.skin.label) { font = font, alignment = anchor };
            s.normal.textColor = color;
            s.hover.textColor = color;
            return s;
        }
    }
}
