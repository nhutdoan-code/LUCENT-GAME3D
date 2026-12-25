using UnityEngine;

namespace Lucent
{
    /// <summary>
    /// Rừng có hai cụm cây chi tiết: quanh vườn và quanh trảng. Người chơi ở đâu thì cụm đó vẽ kỹ,
    /// cụm kia dùng bản nhẹ. Lúc đổi, cụm đang đổi luôn ở xa hơn 20 m.
    /// </summary>
    public class ForestDetail : MonoBehaviour
    {
        private const float GardenUntilZ = 40f;
        private const float GladeFromZ = 19f;
        private const float Slack = 1.5f; // đứng ngay ranh giới thì không đổi qua đổi lại

        [Header("Do menu Lucent > M4.3 gán")]
        public GameObject gardenNear, gardenFar, gladeNear, gladeFar;
        public GameObject creekPlants; // đá và cây bờ suối: đứng trong vườn không nhìn thấy

        private bool garden = true, glade;

        private void Awake() { Show(); }

        private void Update()
        {
            float z = Camera.main.transform.position.z;
            bool wantGarden = z < GardenUntilZ + (garden ? Slack : -Slack);
            bool wantGlade = z > GladeFromZ - (glade ? Slack : -Slack);
            if (wantGarden == garden && wantGlade == glade) return;
            garden = wantGarden;
            glade = wantGlade;
            Show();
        }

        private void Show()
        {
            gardenNear.SetActive(garden);
            gardenFar.SetActive(!garden);
            gladeNear.SetActive(glade);
            gladeFar.SetActive(!glade);
            if (creekPlants != null) creekPlants.SetActive(glade);
        }
    }
}
