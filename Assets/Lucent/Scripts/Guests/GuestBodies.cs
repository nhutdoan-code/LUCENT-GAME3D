using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lucent
{
    /// <summary>Một phần thân: lưới và vật liệu.</summary>
    [Serializable]
    public struct GuestPart
    {
        public Mesh mesh;
        public Material[] materials;

        public Transform Place(Transform parent, string name, bool castShadow)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            renderer.shadowCastingMode = castShadow ? ShadowCastingMode.On : ShadowCastingMode.Off;
            return go.transform;
        }
    }

    /// <summary>Ghép các phần của con chim và đặt chúng theo ý BirdMind. Kích thước thật, chân ở gốc.</summary>
    public class BirdBody
    {
        private const float BodyHeight = 0.031f;

        private readonly Transform root, body, head, legs;
        private readonly GameObject folded, open;
        private readonly Transform[] wings = new Transform[2];

        public Transform Root { get { return root; } }

        public BirdBody(Transform parent, GuestPart bodyPart, GuestPart headPart, GuestPart foldedWing, GuestPart openWing, GuestPart legPart)
        {
            root = new GameObject("SeThongVang").transform;
            root.SetParent(parent, false);
            body = bodyPart.Place(root, "Than", true);
            head = headPart.Place(body, "Dau", true);
            head.localPosition = new Vector3(0f, 0.0042f, 0.0215f);
            legs = legPart.Place(root, "Chan", true);
            folded = new GameObject("CanhXep");
            folded.transform.SetParent(body, false);
            open = new GameObject("CanhMo");
            open.transform.SetParent(body, false);
            for (int i = 0; i < 2; i++)
            {
                Vector3 mirror = new Vector3(i == 0 ? 1f : -1f, 1f, 1f);
                foldedWing.Place(folded.transform, "Canh", true).localScale = mirror;
                Transform side = new GameObject("Ben").transform;
                side.SetParent(open.transform, false);
                side.localScale = mirror;
                wings[i] = openWing.Place(side, "Canh", true);
                wings[i].localPosition = new Vector3(0.008f, 0.009f, 0.011f);
            }
        }

        public void Show(BirdMind mind)
        {
            bool visible = mind.State != BirdMind.Doing.Away;
            if (root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);
            if (!visible) return;

            P3 p = mind.Position;
            root.position = new Vector3(p.x, p.y + mind.Bounce, p.z);
            root.rotation = Quaternion.Euler(0f, mind.Yaw, 0f);
            // Cúi xuống mổ thì thân hạ thấp theo.
            float bow = Mathf.Clamp01(-mind.Pitch / 26f);
            bool flying = mind.State == BirdMind.Doing.Flying;
            body.localPosition = new Vector3(0f, BodyHeight - (flying ? 0f : 0.007f * bow), 0f);
            body.localRotation = Quaternion.Euler(-mind.Pitch, 0f, 0f);
            head.localRotation = Quaternion.Euler(mind.Pitch * 0.85f - mind.HeadPitch, 0f, 0f) * Quaternion.Euler(0f, mind.HeadYaw, 0f);
            if (legs.gameObject.activeSelf == flying) legs.gameObject.SetActive(!flying);
            bool isOpen = mind.WingsOpen;
            if (open.activeSelf != isOpen) open.SetActive(isOpen);
            if (folded.activeSelf == isOpen) folded.SetActive(!isOpen);
            for (int i = 0; i < 2; i++) wings[i].localRotation = Quaternion.Euler(0f, 0f, mind.WingAngle);
        }
    }

    /// <summary>Ong hoặc bướm: một thân và hai bên cánh.</summary>
    public class InsectBody
    {
        private readonly bool isBee;
        private readonly Transform root, body;
        private readonly Transform[] wings = new Transform[2];

        public Transform Root { get { return root; } }

        public InsectBody(Transform parent, bool isBee, GuestPart bodyPart, GuestPart wing)
        {
            this.isBee = isBee;
            root = new GameObject(isBee ? "OngNghe" : "BuomVangChanh").transform;
            root.SetParent(parent, false);
            body = bodyPart.Place(root, "Than", !isBee);
            body.localPosition = new Vector3(0f, isBee ? 0.0068f : 0.0056f, 0f);
            for (int i = 0; i < 2; i++)
            {
                Transform side = new GameObject("Ben").transform;
                side.SetParent(body, false);
                side.localScale = new Vector3(i == 0 ? 1f : -1f, 1f, 1f);
                wings[i] = wing.Place(side, "Canh", !isBee);
                wings[i].localPosition = isBee ? new Vector3(0.0024f, 0.0032f, 0.0022f) : new Vector3(0.0010f, 0.0012f, 0.0020f);
            }
        }

        public void Show(InsectMind mind)
        {
            bool visible = mind.State != InsectMind.Doing.Away;
            if (root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);
            if (!visible) return;

            P3 p = mind.Position;
            root.position = new Vector3(p.x, p.y, p.z);
            root.rotation = Quaternion.Euler(-mind.Pitch, mind.Yaw, mind.Roll);
            // Ong đậu thì xếp cánh dọc lưng.
            float sweep = !isBee ? 0f : mind.State == InsectMind.Doing.Resting ? 62f : 14f;
            for (int i = 0; i < 2; i++) wings[i].localRotation = Quaternion.Euler(0f, sweep, 0f) * Quaternion.Euler(0f, 0f, mind.WingAngle);
        }
    }
}
