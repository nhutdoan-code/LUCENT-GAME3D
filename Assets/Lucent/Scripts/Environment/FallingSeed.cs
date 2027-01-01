using UnityEngine;

namespace Lucent
{
    /// <summary>Một hạt vừa rời đầu ngón tay, rơi xuống đáy rãnh.</summary>
    public class FallingSeed : MonoBehaviour
    {
        public Vector3 land;
        private float speed;

        private void Update()
        {
            speed += 9.81f * Time.deltaTime;
            Vector3 p = transform.position;
            p.y = Mathf.Max(land.y, p.y - speed * Time.deltaTime);
            transform.position = p;
            if (p.y <= land.y) Destroy(this);
        }
    }
}
