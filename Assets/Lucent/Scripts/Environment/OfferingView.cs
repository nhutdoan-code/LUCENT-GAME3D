using UnityEngine;

namespace Lucent
{
    /// <summary>Nước mưa đọng trong các hõm của tảng đá: mưa thì đầy dần, nắng thì cạn dần, cùng nhịp với các vũng nước trong sân.</summary>
    public class OfferingView : MonoBehaviour
    {
        [Header("Do menu Lucent > M5.12 gán")]
        public GameController game;
        public Transform[] pools; // theo thứ tự OfferingStone.Cups

        private const float Brim = 0.90f; // không đầy tới miệng: nước tràn ra chỗ mép thấp
        private float shown = -1f;

        private void Update()
        {
            if (game == null || game.Weather == null) return;
            float level = game.Weather.State.puddle;
            if (Mathf.Abs(level - shown) < 0.002f) return;
            shown = level;
            for (int i = 0; i < pools.Length; i++)
            {
                float[] cup = OfferingStone.Cups[i];
                pools[i].gameObject.SetActive(level > 0.03f);
                float r = cup[2] * Mathf.Sqrt(level * Brim);
                pools[i].localPosition = new Vector3(cup[0], cup[3] + cup[4] * level * Brim, cup[1]);
                pools[i].localScale = new Vector3(r, 1f, r);
            }
        }
    }
}
