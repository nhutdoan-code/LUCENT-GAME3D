using System.Collections.Generic;
using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Cuốn sổ mở ra trên màn hình. Hình và chữ đã vẽ sẵn trong ảnh (Tools/Blender/build_notebook.py).
    /// Mỗi vùng có một trang chung: loài chưa gặp là một bóng mực, gặp rồi thì bóng tan ra thành hình có màu.
    /// Mỗi loài có trang chính và trang ghi thêm.
    /// Dòng mực đỏ hiện chậm hơn phần còn lại: nó gợi chuyện, không chỉ đường.
    /// </summary>
    public class NotebookView : MonoBehaviour
    {
        // Cỡ của ảnh; mọi vị trí bên dưới tính theo cỡ này rồi phóng theo màn hình.
        private const float SpreadWidth = 2048f;
        private const float SpreadHeight = 1408f;
        private const float CardSize = 340f;
        private const float NameX = CardSize + 26f, NameY = 292f;
        private const float TabWidth = 320f, TabHeight = 120f;

        private const float InkSeconds = 0.9f;
        private const float RedAfter = 1.8f;
        private const float RedSeconds = 2.2f;
        private const float FreshAfter = 0.8f;
        private const float FreshSeconds = 1.8f;

        private static readonly Rect RedStrip = new Rect(1024f, 1140f, 1024f, 220f);

        private enum Kind { Zone, Species, More }

        private struct Sheet
        {
            public Kind kind;
            public int id; // vùng, hoặc NotebookPage
        }

        // Cùng thứ tự với NotebookPage. Loài chưa rõ thì không có tên.
        private static readonly string[] Names =
        {
            "Bồ công anh", "Bạch dương", "Vân sam Na Uy", "Thông châu Âu", "", "Linnea", "Lưu ly nước",
            "Cỏ ba lá trắng", "Việt quất đen", "Dương xỉ đực", "Rêu bậc thang", "Cói nước",
            "Sẻ thông vàng", "Ong nghệ đất", "Bướm vàng chanh"
        };

        [Header("Do menu Lucent > M5.3 gán")]
        public Texture2D spread;
        public Texture2D cards, guestCards, tabs;
        public Texture2D[] zoneInk, zoneRed;         // theo thứ tự trong NotebookZones
        public Texture2D[] ink, redInk, more;  // cùng thứ tự với NotebookPage
        public Font font;

        private readonly List<Sheet> sheets = new List<Sheet>();
        private StoryState state;
        private int current;
        private Sheet? next;
        private float openedAt;
        private int shownPages;   // loài đã được thấy bằng hình màu trên trang vùng
        private GUIStyle nameStyle, footer;

        public bool IsOpen { get; private set; }

        public static string NameOf(NotebookPage page) { return Names[(int)page]; }

        /// <summary>Lần mở sổ tới sẽ mở đúng trang này.</summary>
        public void ShowNext(NotebookPage page) { next = new Sheet { kind = Kind.Species, id = (int)page }; }

        public void ShowZone(int zone) { next = new Sheet { kind = Kind.Zone, id = zone }; }

        /// <summary>Vừa nạp game: những gì đã có trong sổ thì coi như đã xem.</summary>
        public void Forget(StoryState story)
        {
            state = story;
            shownPages = story.pages;
            current = 0;
            next = null;
            IsOpen = false;
        }

        public void Open(StoryState story)
        {
            state = story;
            Sheet? target = next ?? (current < sheets.Count ? sheets[current] : (Sheet?)null);
            next = null;
            FillSheets();
            current = target.HasValue ? Mathf.Max(0, sheets.IndexOf(target.Value)) : 0;
            openedAt = Time.unscaledTime;
            IsOpen = true;
        }

        private void FillSheets()
        {
            sheets.Clear();
            for (int zone = 0; zone < NotebookZones.Count; zone++)
            {
                if (!NotebookZones.IsOpen(zone, state)) continue;
                Add(Kind.Zone, zone);
                foreach (NotebookZones.Card card in NotebookZones.Cards[zone])
                {
                    if (!state.HasPage(card.page) || (int)card.page >= ink.Length) continue; // con vật chỉ có hình trên trang chung
                    Add(Kind.Species, (int)card.page);
                    Add(Kind.More, (int)card.page);
                }
                // Trang lạ nằm cuối phần quanh nhà. Tìm ra linnea rồi thì nó được thay bằng trang có tên.
                if (zone == NotebookZones.Home && state.HasPage(NotebookPage.Ring) && !state.HasPage(NotebookPage.Linnea))
                    Add(Kind.Species, (int)NotebookPage.Ring);
            }
        }

        private void Add(Kind kind, int id) { sheets.Add(new Sheet { kind = kind, id = id }); }

        public void Close()
        {
            if (IsOpen) MarkShown();
            IsOpen = false;
        }

        private void Update()
        {
            if (!IsOpen) return;
            if (Input.GetKeyDown(KeyCode.D) || Input.GetKeyDown(KeyCode.RightArrow)) GoTo(current + 1);
            if (Input.GetKeyDown(KeyCode.A) || Input.GetKeyDown(KeyCode.LeftArrow)) GoTo(current - 1);
            if (Input.GetKeyDown(KeyCode.S) || Input.GetKeyDown(KeyCode.DownArrow)) GoTo(FindZone(1));
            if (Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)) GoTo(FindZone(-1));
        }

        private void GoTo(int target)
        {
            target = Mathf.Max(0, Mathf.Min(target, sheets.Count - 1));
            if (target == current) return;
            MarkShown();
            current = target;
            openedAt = Time.unscaledTime;
        }

        // Trang đầu của vùng kế tiếp hoặc trước đó. Không còn vùng nào thì đứng yên.
        private int FindZone(int by)
        {
            for (int i = current + by; i >= 0 && i < sheets.Count; i += by)
                if (sheets[i].kind == Kind.Zone) return i;
            return current;
        }

        private int CurrentZone()
        {
            for (int i = current; i >= 0; i--)
                if (sheets[i].kind == Kind.Zone) return sheets[i].id;
            return 0;
        }

        // Chỉ tính là đã xem khi hình kịp hiện ra hết.
        private void MarkShown()
        {
            if (Time.unscaledTime - openedAt < FreshAfter + FreshSeconds * 0.6f) return;
            Sheet sheet = sheets[current];
            if (sheet.kind != Kind.Zone) return;
            foreach (NotebookZones.Card card in NotebookZones.Cards[sheet.id])
                if (state.HasPage(card.page)) shownPages |= 1 << (int)card.page;
        }

        private void OnGUI()
        {
            if (!IsOpen) return;
            GUI.depth = -10; // nằm trên bảng thông tin

            float k = Mathf.Min(Screen.height * 0.88f / SpreadHeight, Screen.width * 0.94f / SpreadWidth);
            Vector2 at = new Vector2((Screen.width - SpreadWidth * k) * 0.5f, (Screen.height - SpreadHeight * k) * 0.5f + 26f * k);
            Styles(k);

            GUI.color = new Color(0f, 0f, 0f, 0.6f);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture);
            GUI.color = Color.white;
            DrawTabs(at, k);
            Rect book = Place(at, k, 0f, 0f, SpreadWidth, SpreadHeight);
            GUI.DrawTexture(book, spread);

            float seconds = Time.unscaledTime - openedAt;
            float page = Appear(seconds, 0f, InkSeconds);
            Sheet sheet = sheets[current];
            SetAlpha(page);
            if (sheet.kind == Kind.Zone)
            {
                GUI.DrawTexture(book, zoneInk[sheet.id]);
                DrawCards(at, k, sheet.id, seconds, page);
                DrawRed(at, k, zoneRed[sheet.id], seconds);
            }
            else if (sheet.kind == Kind.Species)
            {
                GUI.DrawTexture(book, ink[sheet.id]);
                DrawRed(at, k, redInk[sheet.id], seconds);
            }
            else GUI.DrawTexture(book, more[sheet.id]);
            GUI.color = Color.white;

            string zones = NotebookZones.IsOpen(NotebookZones.Glade, state) ? "W, S: sang vùng khác      " : "";
            GUI.Label(Place(at, k, 150f, 1286f, 900f, 64f), "A, D: lật trang      " + zones + "N: gấp sổ", footer);
        }

        // Thẻ vải thò ra trên mép sổ, thẻ của vùng đang xem kéo lên cao hơn.
        private void DrawTabs(Vector2 at, float k)
        {
            int zone = CurrentZone();
            for (int i = 0, n = 0; i < NotebookZones.Count; i++)
            {
                if (!NotebookZones.IsOpen(i, state)) continue;
                Rect r = Place(at, k, 150f + 345f * n++, i == zone ? -100f : -84f, TabWidth, TabHeight);
                GUI.color = i == zone ? Color.white : new Color(0.72f, 0.70f, 0.68f);
                GUI.DrawTextureWithTexCoords(r, tabs, Part(tabs, 340f * i, 0f, TabWidth, TabHeight));
            }
            GUI.color = Color.white;
        }

        private void DrawCards(Vector2 at, float k, int zone, float seconds, float page)
        {
            foreach (NotebookZones.Card card in NotebookZones.Cards[zone])
            {
                int id = (int)card.page;
                bool found = state.HasPage(card.page);
                float color = !found ? 0f : (shownPages & (1 << id)) != 0 ? 1f : Appear(seconds, FreshAfter, FreshSeconds);
                Rect r = Place(at, k, card.x, card.y, CardSize, CardSize);
                bool guest = zone == NotebookZones.Guests;
                Texture2D sheet = guest ? guestCards : cards;
                float left = (guest ? id - (int)NotebookPage.Siskin : id % 6) * CardSize, top = guest ? 0f : id / 6 * CardSize;
                float colored = top + (guest ? 1f : 2f) * CardSize;
                SetAlpha(page * (1f - color));
                if (color < 1f) GUI.DrawTextureWithTexCoords(r, sheet, Part(sheet, left, top, CardSize, CardSize));
                SetAlpha(page * color);
                if (color <= 0f) continue;
                GUI.DrawTextureWithTexCoords(r, sheet, Part(sheet, left, colored, CardSize, CardSize));
                GUI.Label(Place(at, k, card.x + NameX, card.y + NameY - 96f, 500f, 100f), Names[id], nameStyle);
            }
        }

        private void DrawRed(Vector2 at, float k, Texture2D strip, float seconds)
        {
            if (strip == null) return;
            SetAlpha(Appear(seconds, RedAfter, RedSeconds));
            GUI.DrawTexture(Place(at, k, RedStrip.x, RedStrip.y, RedStrip.width, RedStrip.height), strip);
        }

        private static void SetAlpha(float a) { GUI.color = new Color(1f, 1f, 1f, a); }

        private static Rect Place(Vector2 at, float k, float x, float y, float width, float height)
        {
            return new Rect(at.x + x * k, at.y + y * k, width * k, height * k);
        }

        // Một phần của ảnh, tính từ góc trên bên trái theo điểm ảnh gốc.
        private static Rect Part(Texture2D image, float x, float y, float width, float height)
        {
            float w = image.width, h = image.height;
            return new Rect(x / w, 1f - (y + height) / h, width / w, height / h);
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
