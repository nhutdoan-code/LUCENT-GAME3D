"""Dat vuon toi xop: vun dat meo mo du co, tu bot min toi cuc 2 cm, lan re kho va mun. Tu tinh bang cong thuc, lap lai duoc.
python3 build_soil.py -- <thu muc anh>
Anh phu 0,70 m. height() cung duoc build_garden.py dung de lam mat dat loi lom that."""
import math
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

N = 2048
SIZE = .70                      # met
PX = SIZE / N


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(cells, octaves, seed, gain=.55):
    r = np.random.default_rng(seed)
    out, amp = np.zeros((N, N), "f4"), 1.0
    for k in range(octaves):
        n = min(N, cells * 2 ** k)
        g = np.pad(r.random((n, n)).astype("f4"), 2, mode="wrap")
        s = N / n
        m = np.array([[s, 0, (.5 - 2.0) * s - .5 + 0 * s], [0, s, (.5 - 2.0) * s - .5]], "f4")
        out += amp * cv2.warpAffine(g, m, (N, N), flags=cv2.INTER_CUBIC)
        amp *= gain
    return (out - out.mean()) / out.std()


def crumbs(radius, spacing, cover, seed, rough):
    """Mot lop vun dat co ban kinh ~radius (m). Duong vien bi be cong bang nhieu nen khong vien nao tron."""
    r = np.random.default_rng(seed)
    n = int((SIZE / spacing) ** 2 * cover)
    p = r.random((n, 2)) * SIZE
    size = radius * np.exp(r.normal(0, .32, n))
    lift = r.uniform(-.55, .25, n)
    c = max(4, int(SIZE / radius * 1.6))
    wx, wy = fbm(c, 5, seed + 1, .62), fbm(c, 5, seed + 2, .62)
    y, x = np.mgrid[0:N, 0:N].astype("f4") * PX
    q = np.stack([(x + wx * radius * rough) % SIZE, (y + wy * radius * rough) % SIZE], -1).reshape(-1, 2)
    q = np.where(q >= SIZE, 0, q)
    d, i = cKDTree(p, boxsize=SIZE).query(q, k=5, workers=2)
    # Moi cuc co dang goc canh rieng: ban kinh doi theo huong, cong vai mat vat
    v = q[:, None] - p[i]
    v -= np.round(v / SIZE) * SIZE
    th = np.arctan2(v[..., 1], v[..., 0]).astype("f4")
    ph, am = r.uniform(0, 6.28, (n, 4)).astype("f4"), r.uniform(.4, 1.0, (n, 4)).astype("f4")
    k = 1.0
    for m, a in ((2, .24), (3, .15), (5, .10), (8, .06)):
        c_ = {2: 0, 3: 1, 5: 2, 8: 3}[m]
        k = k + a * am[i, c_] * np.cos(m * th + ph[i, c_])
    d = d * k
    tilt = (np.cos(th - ph[i, 0]) * d * .35).astype("f4")       # mat tren nghieng moi cuc mot huong
    s = size[i]
    # Dinh hoi bet, suon doc: cuc dat vo chu khong phai hon bi
    prof = np.clip(1 - (d / s) ** 2.6, 0, None) ** .55
    h = np.where(d < s, s * (.85 * prof + lift[i]) + tilt, -1)
    best = h.argmax(1)
    pick = np.arange(len(h))
    return h[pick, best].reshape(N, N).astype("f4"), i[pick, best].reshape(N, N), n


_cache = {}


def build():
    if _cache:
        return _cache["h"], _cache["tint"], _cache["fibre"]
    base = .0016 * fbm(9, 4, 1)
    grit = .00016 * fbm(260, 3, 2, .8)                    # bot min phu khap
    h = base + grit
    tint = fbm(5, 5, 3) * .10
    for k, (rad, sp, cov, rough) in enumerate(((.0010, .0019, 1.1, .14), (.0018, .0034, 1.0, .14), (.0032, .0066, .95, .13), (.0056, .0140, .85, .12), (.0092, .034, .80, .11), (.0150, .095, .75, .09))):
        c, i, n = crumbs(rad, sp, cov, 10 + 7 * k, rough)
        shade = np.random.default_rng(90 + k).normal(0, .16 if k < 4 else .10, n)
        skin = rad * .10 * fbm(int(SIZE / rad * 2.0), 3, 60 + k, .5)
        c = np.where(c > -.5, base * .7 + c + skin, -1)
        over = c > h
        tint = np.where(over, shade[i], tint)
        h = np.where(over, c, h)
    h = h + .00007 * fbm(420, 2, 5, .9)
    # Re kho, soi mun: manh, cong, nua vui nua lo
    r = np.random.default_rng(6)
    f = np.zeros((N, N), "f4")
    for _ in range(230):
        n = 14
        a = r.uniform(0, 6.28) + np.cumsum(r.normal(0, .22, n))
        l = r.uniform(.006, .034) / PX / n
        p = r.random(2) * N + np.stack([np.cumsum(np.cos(a)), np.cumsum(np.sin(a))], 1) * l
        v = float(r.uniform(.35, 1))
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                cv2.polylines(f, [((p + [ox, oy]) * 16).astype(np.int32)], False, v, int(r.choice([1, 1, 2, 3])), cv2.LINE_AA, 4)
    local = cv2.GaussianBlur(np.tile(h, (3, 3))[N - 200:2 * N + 200, N - 200:2 * N + 200], (0, 0), 14)[200:-200, 200:-200]
    f = f * smooth(-.0010, .0006, h - local)
    h = h + f * .0006
    _cache.update(h=h.astype("f4"), tint=tint.astype("f4"), fibre=f)
    return _cache["h"], _cache["tint"], _cache["fibre"]


def height():
    """Do cao (m), hang dau la v = 1 cua anh."""
    return build()[0]


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    h, tint, f = build()
    wrap = lambda im, s: cv2.GaussianBlur(np.tile(im, (3, 3))[N - 200:2 * N + 200, N - 200:2 * N + 200], (0, 0), s)[200:-200, 200:-200]
    ao = np.ones_like(h)
    for s, k in ((4, .10), (11, .16), (32, .20)):         # khe giua cac vun dat toi va am hon
        ao -= k * np.clip((wrap(h, s) - h) / (s * PX * .42), -.35, 1.4)
    ao = np.clip(ao, .30, 1.10)
    c = np.array([.058, .0415, .0295]) * (1 + tint)[..., None]
    dry = smooth(.0, 1.6, (h - wrap(h, 26)) / .0032 + .4 * fbm(6, 4, 8))[..., None] * .55     # dinh cuc kho nhat mau
    c = c * (1 - dry) + np.array([.098, .076, .056]) * (1 + tint)[..., None] * dry
    humus = smooth(.9, 2.2, fbm(120, 3, 9))[..., None] * .55
    c = c * (1 - humus) + np.array([.022, .016, .012]) * humus
    c = c * (1 - .85 * f[..., None]) + np.array([.150, .110, .066]) * .85 * f[..., None]
    c = np.clip(c * ao[..., None] * (1 + .07 * fbm(700, 1, 12))[..., None], 0, 1)
    h = wrap(h, 1.3)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * PX)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * PX)
    k = .75
    n = np.stack([-dx * k, dy * k, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    cv2.imwrite(os.path.join(out, "T_Soil.png"), (s[..., ::-1] * 255 + .5).astype("u1"))
    cv2.imwrite(os.path.join(out, "T_Soil_N.png"), ((n * .5 + .5)[..., ::-1] * 255 + .5).astype("u1"))
    print("LUCENT_SOIL_OK", c.mean((0, 1)).round(3), "doc", np.abs(dx).mean().round(2), "cao", h.min().round(4), h.max().round(4))


if __name__ == "__main__":
    main()
