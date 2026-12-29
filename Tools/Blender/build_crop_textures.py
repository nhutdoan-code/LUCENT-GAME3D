"""Anh la cua bon cay trong luong: khoai tay, dau tay, ly chua den, dau Ha Lan. Tu ve bang cong thuc, khong dung anh cua ai.
python3 build_crop_textures.py -- <thu muc anh>
T_FoliageCrops: hai hang o, goc la luon o day o (LucentFoliage dua vao do de dau la rung nhieu hon goc).
  hang duoi: ly chua den (2 cot), khoai tay, dau tay.  hang tren: dau Ha Lan la chet, la kem, canh hoa, soi than (xam 128, lay mau dinh)."""
import math
import os
import sys

import cv2
import numpy as np

W, H = 512, 1024
rng = np.random.default_rng(12)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(w, h, cells, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    out, amp = np.zeros((h, w), "f4"), 1.0
    for k in range(octaves):
        n = cells * 2 ** k
        g = r.random((max(2, int(n * h / w) + 2), n + 2)).astype("f4")
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        amp *= .55
    return (out - out.min()) / (out.max() - out.min())


def strokes(w, h, lines, soft):
    """Ve cac duong gan, tra ve do cao 0..1. lines: [(diem px, day dau, day cuoi)]."""
    s = 2
    im = np.zeros((h * s, w * s), "f4")
    for pts, a, b in lines:
        pts = np.asarray(pts, float) * s
        for i in range(len(pts) - 1):
            t = i / max(1, len(pts) - 2)
            cv2.line(im, tuple(int(q * 16) for q in pts[i]), tuple(int(q * 16) for q in pts[i + 1]), 1.0, max(1, int(round((a + (b - a) * t) * s))), cv2.LINE_AA, 4)
    im = cv2.GaussianBlur(im, (0, 0), soft * s)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)


def curve(p0, p1, bow, n=14):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    t = np.linspace(0, 1, n)[:, None]
    d = p1 - p0
    return p0 + d * t + np.array([-d[1], d[0]]) * bow * 4 * t * (1 - t)


def tangled(w, h, cell, seed):
    """Mang gan li ti: canh cua cac o Voronoi."""
    r = np.random.default_rng(seed)
    n = int(w * h / cell ** 2)
    p = np.stack([r.random(n) * w, r.random(n) * h], 1)
    from scipy.spatial import cKDTree
    y, x = np.mgrid[0:h, 0:w]
    d, _ = cKDTree(p).query(np.stack([x.ravel(), y.ravel()], 1), k=2)
    e = (d[:, 1] - d[:, 0]).reshape(h, w)
    return np.exp(-(e / 1.7) ** 2).astype("f4"), np.clip(e / cell * 1.6, 0, 1).astype("f4")


def paint(outline, main, side, tone, vein, bump, w=W, h=H, gloss_spots=0.0, seed=1, cell=17, light=.55):
    """outline: da giac px (y xuong). main, side: gan. Tra ve mau tuyen tinh, cao, alpha."""
    s = 4
    a = np.zeros((h * s, w * s), "u1")
    cv2.fillPoly(a, [np.round(np.asarray(outline) * s).astype(np.int32)], 255)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype("f4") / 255
    inner = cv2.distanceTransform((a > .5).astype("u1"), cv2.DIST_L2, 5)
    M, S = strokes(w, h, main, 1.2), strokes(w, h, side, .9)
    big = np.clip(M * 1.2 + S, 0, 1)
    valley = cv2.GaussianBlur(big, (0, 0), 9)
    valley /= max(valley.max(), 1e-6)
    net, puff = tangled(w, h, cell, seed)
    n1, n2 = noise(w, h, 5, 5, seed), noise(w, h, 40, 3, seed + 7)
    # Phien la phong len giua cac gan, gan chinh lun xuong o mat tren
    height = bump * (1.0 * (1 - valley) + .30 * puff - .55 * big) + .10 * n2
    c = np.array(tone)[None, None] * (.74 + .40 * n1 + .14 * n2)[..., None]
    c = c * (1 - .20 * valley[..., None]) * (1 + .10 * (puff[..., None] - .5))
    c = c * (1 - light * .32 * net[..., None]) + np.array(vein) * (light * .32 * net)[..., None]
    k = np.clip(M * 1.1 + S * .75, 0, 1)[..., None] * light * 1.35
    c = c * (1 - np.clip(k, 0, .9)) + np.array(vein) * np.clip(k, 0, .9)
    edge = np.exp(-inner / 5.0)[..., None]
    c = c * (1 - .30 * edge) + np.array([.20, .17, .05]) * .30 * edge
    old = smooth(.70, .92, noise(w, h, 7, 4, seed + 21))[..., None] * .35   # vai dam gia, vang nau
    c = c * (1 - old) + np.array([.20, .20, .045]) * old
    r = np.random.default_rng(seed + 3)
    for _ in range(int(gloss_spots)):   # vet sau can, dom nau nho
        x, y, q = r.uniform(.2, .8) * w, r.uniform(.15, .85) * h, r.uniform(2, 6)
        yy, xx = np.mgrid[0:h, 0:w]
        m = np.exp(-(((xx - x) / q) ** 2 + ((yy - y) / q) ** 2))[..., None] * .7
        c = c * (1 - m) + np.array([.13, .075, .03]) * m
    return c, height, a


def bottom(points, w=W, h=H, pad=14):
    """Toa do la: x ngang -1..1 theo nua be rong o, y 0 goc .. 1 ngon -> px."""
    p = np.asarray(points, float)
    return np.stack([w / 2 + p[:, 0] * (w / 2 - pad), h - pad - p[:, 1] * (h - 2 * pad)], 1)


def simple_leaf(width, teeth, depth, base, tipness, n=900):
    """Vien la don: width(t) tu goc toi ngon, rang cua huong ve ngon."""
    t = np.linspace(0, 1, n)
    w = width(t)
    if teeth:
        q = (t * teeth) % 1
        saw = np.where(q < .72, np.sin(q / .72 * np.pi / 2) ** .9, 1 - (q - .72) / .28)
        w = w * (1 - depth * (1 - saw) * smooth(base, base + .08, t) * (1 - smooth(tipness, 1.0, t) * .6))
        lean = depth * .22 * saw / teeth * 3 * smooth(base, base + .08, t)
    else:
        lean = 0
    y = np.clip(t + lean, 0, 1)
    return np.concatenate([np.stack([w, y], 1), np.stack([-w, y], 1)[::-1]])


def pinnate(count, reach, width, up, seed, start=.05, end=.92):
    """Gan giua va cac cap gan ben, cong ve ngon."""
    r = np.random.default_rng(seed)
    main = [(bottom(np.stack([.012 * np.sin(np.linspace(0, 5, 24)), np.linspace(0, .985, 24)], 1)), 9, 2)]
    side = []
    for k in range(count):
        y = start + (end - start) * (k + .5 * r.random() * .4) / count
        for s in (-1, 1):
            y0 = y + r.uniform(-.008, .008)
            y1 = min(.985, y0 + up * (1 - .35 * y))
            x1 = s * float(width(np.array([min(.99, (y0 + y1) / 2 + .02)]))[0]) * reach
            line = curve((0, y0), (x1, y1), .10 * s, 16)
            side.append((bottom(line), 4.5, 1.2))
            for q in (.35, .58, .78):      # gan cap ba
                i = int(q * 15)
                p = line[i]
                e = p + np.array([s * .20 * (1 - q) + s * .05, .055 + .02 * r.random()])
                side.append((bottom(curve(p, e, .12 * s, 7)), 1.8, .8))
    return main, side


def potato():
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .74) ** .72 * (1 - .22 * t) * .98 + .0
    return paint(bottom(simple_leaf(f, 0, 0, 0, 1)), *pinnate(7, .92, f, .20, 3), (.050, .115, .026), (.16, .23, .075), 1.0, seed=31, cell=20, gloss_spots=3)


def strawberry():
    f = lambda t: np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** 1.18), 0, 1) ** .52 * (.42 + .58 * smooth(0, .45, t)) * .99
    out = simple_leaf(f, 9, .17, .20, .97)
    main, side = pinnate(9, .97, f, .17, 4, .06, .88)
    return paint(bottom(out), main, side, (.060, .135, .028), (.17, .26, .085), 1.5, seed=41, cell=15, gloss_spots=2)


def pea():
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .82) ** .66 * .97
    return paint(bottom(simple_leaf(f, 0, 0, 0, 1)), *pinnate(6, .90, f, .22, 5), (.105, .195, .082), (.22, .31, .16), .5, seed=51, cell=24, light=.5)


def stipule():
    """La kem dau Ha Lan: nua hinh tim, goc tron rong om than, mep duoi co rang."""
    t = np.linspace(0, 1, 500)
    out = np.sin(np.pi * np.clip(t, 0, 1) ** .55) ** .75 * .96
    out = out * (1 - .12 * np.abs(np.sin(t * 24)) * (t < .42))
    p = np.concatenate([np.stack([out, t], 1), np.stack([-out * .80, t], 1)[::-1]])
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .55) ** .75 * .9
    return paint(bottom(p), *pinnate(5, .9, f, .30, 6), (.110, .200, .088), (.23, .32, .17), .5, seed=61, cell=24, light=.5)


def currant():
    """La chan vit 3 toi 5 thuy, goc hinh tim, rang cua tho khong deu."""
    w = 2 * W
    lobes = [(math.radians(90), .92, .66), (math.radians(28), .80, .60), (math.radians(152), .80, .60), (math.radians(-32), .60, .50), (math.radians(212), .60, .50)]
    c0 = np.array([0, .33])
    a = np.linspace(-math.pi / 2 + .20, 1.5 * math.pi - .20, 1500)
    r = np.zeros_like(a)
    for th, l, wd in lobes:
        d = np.abs(np.angle(np.exp(1j * (a - th))))
        r = np.maximum(r, l * .70 * np.exp(-(d / wd) ** 1.7 * .70))
    r = np.maximum(r, .24 * smooth(0, .5, np.minimum(a + math.pi / 2, 1.5 * math.pi - a)) + .06)
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r * np.cos(a)), np.diff(r * np.sin(a))))])
    q = (arc / arc[-1] * 50 + .25 * np.sin(arc * 9)) % 1
    r = r * (1 - .085 * np.where(q < .65, 1 - q / .65, (q - .65) / .35))
    p = np.stack([r * np.cos(a) / .5, c0[1] + r * np.sin(a)], 1)
    p[:, 1] = np.clip(p[:, 1], 0, 1)
    main, side = [], []
    g = np.random.default_rng(9)
    for th, l, _ in lobes:
        e = np.array([math.cos(th) / .5, math.sin(th)]) * l * .67
        base = c0 + np.array([0, -.13])
        tip = c0 + e
        line = curve(base, tip, .03 * np.sign(tip[0] + 1e-6), 24)
        main.append((bottom(line, w), 9, 2))
        for k in range(6):
            i = int((.22 + .12 * k) * 23)
            d = line[min(23, i + 1)] - line[i]
            d /= np.linalg.norm(d)
            for s in (-1, 1):
                nrm = np.array([-d[1], d[0]]) * s
                z = line[i] + (d * .75 + nrm) * l * (.20 - .022 * k) * g.uniform(.85, 1.1)
                side.append((bottom(curve(line[i], z, -.10 * s, 10), w), 4, 1.1))
    stalk = [(bottom(np.array([[0, 0], [0, .17]]), w), 7, 7)]
    col, hgt, al = paint(bottom(p, w), main, side, (.060, .128, .030), (.18, .25, .085), 1.1, w=w, seed=71, cell=17, gloss_spots=4)
    return col, hgt, al


def petal():
    t = np.linspace(0, 1, 300)
    f = np.sin(np.pi * np.clip(t * .97 + .02, 0, 1) ** 1.25) ** .5 * (.25 + .75 * smooth(0, .5, t)) * .96
    p = np.concatenate([np.stack([f, t], 1), np.stack([-f, t], 1)[::-1]])
    a = np.zeros((H * 2, W * 2), "u1")
    cv2.fillPoly(a, [np.round(bottom(p) * 2).astype(np.int32)], 255)
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype("f4") / 255
    fan = [(bottom(curve((0, .02), (x, .95 - .3 * x * x), .06 * np.sign(x), 12)), 2, 1) for x in np.linspace(-.75, .75, 11)]
    v = strokes(W, H, fan, 1.5)
    c = np.full((H, W, 3), .2159) * (1 - .18 * v + .05 * noise(W, H, 8, 3, 5))[..., None]
    return c, .4 * (1 - v), a


def fibre():
    """Soi doc than: xam trung binh, cho than, cuong, hoa, qua non."""
    x = noise(W, 8, 60, 3, 3).mean(0)[None].repeat(H, 0)
    n = noise(W, H, 30, 3, 4)
    g = .2159 * (1 + .30 * (x - x.mean()) + .22 * (n - n.mean()))
    return np.repeat(g[..., None], 3, 2), .5 * x + .2 * n, np.ones((H, W), "f4")


def bleed(c, a):
    known = (a > .3).astype("f4")
    acc, w = c * known[..., None], known.copy()
    for s in (2, 4, 8, 16, 32, 64):
        ga, gw = cv2.GaussianBlur(acc, (0, 0), s), cv2.GaussianBlur(w, (0, 0), s)
        fill = ga / np.maximum(gw, 1e-6)[..., None]
        m = (w < .5) & (gw > 1e-3)
        acc[m], w[m] = fill[m], 1
    return np.where(w[..., None] > 0, acc, c[a > .3].mean(0) if (a > .3).any() else c)


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    low = [currant(), potato(), strawberry()]
    high = [pea(), stipule(), petal(), fibre()]
    rows = []
    for row in (high, low):   # hang dau cua anh la v cao
        cols = []
        for c, h, a in row:
            h = cv2.GaussianBlur(h.astype("f4"), (0, 0), 1.0)
            gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
            n = np.stack([-gx * 13, gy * 13, np.ones_like(h)], -1)
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            n = np.where((a > .02)[..., None], n, np.array([0, 0, 1.]))
            c = np.clip(bleed(np.clip(c, 0, 1).astype("f4"), a), 0, 1)
            s = np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
            cols.append((s, n * .5 + .5, a))
        rows.append([np.concatenate([q[k] for q in cols], 1) for k in range(3)])
    C, N, A = (np.concatenate([rows[0][k], rows[1][k]], 0) for k in range(3))
    b8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype("u1")
    cv2.imwrite(os.path.join(out, "T_FoliageCrops.png"), np.dstack([b8(C[..., ::-1]), b8(A)]))
    cv2.imwrite(os.path.join(out, "T_FoliageCrops_N.png"), b8(N[..., ::-1]))
    print("LUCENT_CROP_TEXTURES_OK", C.shape)


if __name__ == "__main__":
    main()
