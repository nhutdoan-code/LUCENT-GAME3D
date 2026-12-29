"""Anh la cua bon cay trong luong: khoai tay, dau tay, ly chua den, dau Ha Lan. Tu ve bang cong thuc, khong dung anh cua ai.
python3 build_crop_textures.py -- <thu muc anh>
T_FoliageCrops: hai hang o, goc la luon o day o (LucentFoliage dua vao do de dau la rung nhieu hon goc).
  hang duoi: ly chua den (2 cot), khoai tay, dau tay.  hang tren: dau Ha Lan la chet, la kem, canh hoa, soi than va la dai.
T_CropFruit: vo qua. goc duoi trai: xam tron, duoi phai: qua dau Ha Lan, tren trai: dau tay (ho hat), tren phai: ly chua den."""
import math
import os
import sys

import cv2
import numpy as np

K = 2                      # 1 don vi net = K diem anh; anh la 4096 x 4096
W, H = 512 * K, 1024 * K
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
    s = 1
    im = np.zeros((h * s, w * s), "f4")
    for pts, a, b in lines:
        pts = np.asarray(pts, float) * s
        for i in range(len(pts) - 1):
            t = i / max(1, len(pts) - 2)
            cv2.line(im, tuple(int(q * 16) for q in pts[i]), tuple(int(q * 16) for q in pts[i + 1]), 1.0, max(1, int(round((a + (b - a) * t) * s * K))), cv2.LINE_AA, 4)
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
    cell = cell * K
    n = int(w * h / cell ** 2)
    p = np.stack([r.random(n) * w, r.random(n) * h], 1)
    from scipy.spatial import cKDTree
    y, x = np.mgrid[0:h, 0:w]
    d, _ = cKDTree(p).query(np.stack([x.ravel(), y.ravel()], 1), k=2)
    e = (d[:, 1] - d[:, 0]).reshape(h, w)
    return np.exp(-(e / (1.5 * K)) ** 2).astype("f4"), np.clip(e / cell * 1.6, 0, 1).astype("f4")


def paint(outline, main, side, tone, vein, bump, w=W, h=H, gloss_spots=0.0, seed=1, cell=17, light=.55):
    """outline: da giac px (y xuong). main, side: gan. Tra ve mau tuyen tinh, cao, alpha."""
    s = 2
    a = np.zeros((h * s, w * s), "u1")
    cv2.fillPoly(a, [np.round(np.asarray(outline) * s).astype(np.int32)], 255)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype("f4") / 255
    inner = cv2.distanceTransform((a > .5).astype("u1"), cv2.DIST_L2, 5)
    M, S = strokes(w, h, main, 1.2 * K), strokes(w, h, side, .9 * K)
    big = np.clip(M * 1.2 + S, 0, 1)
    valley = cv2.GaussianBlur(big, (0, 0), 9 * K)
    valley /= max(valley.max(), 1e-6)
    net, puff = tangled(w, h, cell, seed)
    n1, n2 = noise(w, h, 5, 5, seed), noise(w, h, 40, 3, seed + 7)
    # Phien la phong len giua cac gan, gan chinh lun xuong o mat tren
    hair = noise(w, h, 260, 2, seed + 11)            # mat la lam tam long va te bao
    height = bump * (1.0 * (1 - valley) + .30 * puff - .55 * big) + .10 * n2 + .05 * hair
    c = np.array(tone)[None, None] * (.72 + .34 * n1 + .14 * n2 + .10 * hair)[..., None]
    c = c * (1 - .20 * valley[..., None]) * (1 + .10 * (puff[..., None] - .5))
    c = c * (1 - light * .32 * net[..., None]) + np.array(vein) * (light * .32 * net)[..., None]
    k = np.clip(M * 1.1 + S * .75, 0, 1)[..., None] * light * 1.35
    c = c * (1 - np.clip(k, 0, .9)) + np.array(vein) * np.clip(k, 0, .9)
    edge = np.exp(-inner / (3.5 * K))[..., None]
    c = c * (1 - .30 * edge) + np.array([.20, .17, .05]) * .30 * edge
    old = smooth(.74, .98, noise(w, h, 9, 5, seed + 21))[..., None] * .10   # hoi loang mau, khong thanh vet benh
    c = c * (1 - old) + np.array([.20, .20, .045]) * old
    r = np.random.default_rng(seed + 3)
    for _ in range(int(gloss_spots)):   # vet sau can, dom nau nho
        x, y, q = r.uniform(.2, .8) * w, r.uniform(.15, .85) * h, r.uniform(1.2, 3) * K
        yy, xx = np.mgrid[0:h, 0:w]
        m = np.exp(-(((xx - x) / q) ** 2 + ((yy - y) / q) ** 2))[..., None] * .7
        c = c * (1 - m) + np.array([.13, .075, .03]) * m
    return c, height, a


def bottom(points, w=W, h=H, pad=14 * K):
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


def toothed(f, asp, teeth, depth, first):
    """Vien rang cua that: rang chia deu theo chieu dai mep, chuc ve ngon. Tra ve da giac va cac dinh rang."""
    t = np.linspace(0, 1, 6000)
    p = np.stack([f(t) * asp, t], 1)
    d = np.gradient(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    out = np.stack([d[:, 1], -d[:, 0]], 1)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); arc /= arc[-1]
    q = np.clip((arc - first) / (1 - first), 0, 1) * (teeth + .5)
    k = q % 1
    saw = np.where(k < .80, np.sin(k / .80 * np.pi / 2) ** 1.2, ((1 - k) / .20) ** .8)
    size = depth * smooth(0, 1.2, q) * (1 - .45 * smooth(teeth - 2.0, teeth + .5, q))
    e = p + (out * .62 + d * .42) * (saw * size)[:, None] - out * (size * .35)[:, None]
    e[:, 0] = np.maximum(e[:, 0], 0)
    top = max(1.0, e[:, 1].max()); e[:, 1] /= top
    tips = [e[np.argmin(np.abs(q - (n + .80)))] for n in range(teeth)]
    x = e[:, 0] / asp; wide = max(1.0, x.max()); x = x / wide
    return np.concatenate([np.stack([x, e[:, 1]], 1), np.stack([-x, e[:, 1]], 1)[::-1]]), [(a / asp / wide, b) for a, b in tips]


def potato():
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .66) ** .92 * .97 * (1 + .012 * np.sin(np.asarray(t) * 31))
    return paint(bottom(simple_leaf(f, 0, 0, 0, 1)), *pinnate(7, .93, f, .19, 3), (.050, .112, .026), (.14, .21, .070), 1.5, seed=31, cell=11, gloss_spots=2)


def strawberry():
    f = lambda t: np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** 1.30), 0, 1) ** .62 * .95
    asp = .44
    out, tips = toothed(f, asp, 9, .075, .17)
    main = [(bottom(np.array([[0, 0], [0, .5], [0, .985]])), 8, 2)]
    side = []
    r = np.random.default_rng(4)
    for x, y in tips:                    # moi gan ben chay thang toi mot dinh rang
        y0 = max(.03, y - .62 * x * asp - .12 * y)
        for s_ in (-1, 1):
            line = curve((0, y0), (s_ * x * .985, y - .004), .035 * s_, 18)
            side.append((bottom(line), 5, 1.6))
            for q in (.30, .5, .68, .84):
                p = line[int(q * 17)]
                e = p + np.array([s_ * (.05 + .10 * (1 - q)), .040 + .022 * r.random()])
                side.append((bottom(curve(p, e, .10 * s_, 7)), 1.5, .6))
    return paint(bottom(out), main, side, (.056, .132, .027), (.15, .235, .078), 2.6, seed=41, cell=9, gloss_spots=1)


def pea():
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .82) ** .66 * .97
    return paint(bottom(simple_leaf(f, 0, 0, 0, 1)), *pinnate(6, .90, f, .22, 5), (.105, .195, .082), (.22, .31, .16), .5, seed=51, cell=24, light=.5)


def stipule():
    """La kem dau Ha Lan: nua hinh tim, goc tron rong om than, mep duoi co rang."""
    t = np.linspace(0, 1, 500)
    out = np.sin(np.pi * np.clip(t, 0, 1) ** .55) ** .75 * .96
    out = out * (1 - .13 * np.abs(np.sin(t * 26)) ** .7 * (1 - smooth(.30, .42, t)))
    p = np.concatenate([np.stack([out, t], 1), np.stack([-out * .80, t], 1)[::-1]])
    f = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .55) ** .75 * .9
    return paint(bottom(p), *pinnate(5, .9, f, .30, 6), (.110, .200, .088), (.23, .32, .17), .5, seed=61, cell=24, light=.5)


def currant():
    """La chan vit 3 toi 5 thuy, goc hinh tim, rang cua tho khong deu."""
    w = 2 * W
    lobes = [(math.radians(90), .92, .66), (math.radians(28), .80, .60), (math.radians(152), .80, .60), (math.radians(-32), .60, .50), (math.radians(212), .60, .50)]
    c0 = np.array([0, .33])
    a = np.linspace(-math.pi / 2 + .42, 1.5 * math.pi - .42, 1500)
    r = np.zeros_like(a)
    for th, l, wd in lobes:
        d = np.abs(np.angle(np.exp(1j * (a - th))))
        r = np.maximum(r, l * .70 * np.exp(-(d / wd) ** 1.9 * .40))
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
    """Canh hoa: mong co hep, phien tron hoi nhan, gan toa quat chia nhanh rat mo."""
    t = np.linspace(0, 1, 900)
    f = np.sin(np.pi * np.clip(t * .985 + .012, 0, 1) ** 1.12) ** .56 * (.30 + .70 * smooth(0, .42, t)) * .97
    p = np.concatenate([np.stack([f * (1 + .012 * np.sin(t * 37)), t], 1), np.stack([-f * (1 + .012 * np.sin(t * 29 + 1)), t], 1)[::-1]])
    a = np.zeros((H, W), "u1")
    cv2.fillPoly(a, [np.round(bottom(p)).astype(np.int32)], 255, cv2.LINE_AA)
    a = cv2.GaussianBlur(a.astype("f4") / 255, (0, 0), 1.2)
    fan = []
    for x in np.linspace(-.82, .82, 13):
        line = curve((0, .02), (x, .95 - .36 * x * x), .07 * np.sign(x), 16)
        fan.append((bottom(line), 1.8, .7))
        for s_ in (-1, 1):
            fan.append((bottom(curve(line[9], line[9] + np.array([s_ * .06 + x * .25, .26]), .05 * s_, 8)), 1, .5))
    v = strokes(W, H, fan, 1.4 * K)
    crumple = noise(W, H, 9, 4, 15)
    y = np.linspace(1, 0, H)[:, None]
    g = .2159 * (1 - .13 * v + .10 * (crumple - .5) + .04 * (noise(W, H, 200, 2, 6) - .5))
    c = np.repeat(g[..., None], 3, 2)
    base = np.exp(-y / .10)[..., None]                       # mong canh ngả xanh vang
    c = c * (1 - base * np.array([.28, .10, .55]))
    return c, .9 * crumple + .7 * (1 - v), a


def fibre():
    """Nua trai: soi doc than, xam trung binh. Nua phai: la dai hinh mui mac co long to o mep."""
    x = noise(W, 8, 60, 3, 3).mean(0)[None].repeat(H, 0)
    n = noise(W, H, 30, 3, 4)
    g = .2159 * (1 + .30 * (x - x.mean()) + .22 * (n - n.mean()))
    c, h, a = np.repeat(g[..., None], 3, 2), .5 * x + .2 * n, np.ones((H, W), "f4")
    w = W // 2
    t = np.linspace(0, 1, 500)
    f = np.sin(np.pi * np.clip(t * .90 + .10, 0, 1) ** .80) ** .95 * .74
    out = np.concatenate([np.stack([f, t], 1), np.stack([-f, t], 1)[::-1]])
    veins = [(bottom(np.stack([np.interp(np.linspace(0, .97 - .22 * abs(q), 14), t, f) * q, np.linspace(0, .97 - .22 * abs(q), 14)], 1), w, H, 10), 4 - 2 * abs(q), 1) for q in (-.62, -.32, 0, .32, .62)]
    c2, h2, a2 = paint(bottom(out, w, H, 10), veins[2:3], veins[:2] + veins[3:], (.10, .155, .045), (.19, .25, .10), .8, w=w, seed=81, cell=10)
    r = np.random.default_rng(82)
    fur = np.zeros((H, w), "u1")
    for _ in range(520):
        q = r.uniform(.04, .97); s_ = r.choice([-1, 1]); x0 = np.interp(q, t, f)
        p = bottom(np.array([[s_ * x0 * .96, q], [s_ * (x0 + r.uniform(.05, .16)), min(1, q + r.uniform(.008, .03))]]), w, H, 10).astype(int)
        cv2.line(fur, tuple(int(v) for v in p[0]), tuple(int(v) for v in p[1]), 255, 2, cv2.LINE_AA)
    fur = fur.astype("f4") / 255
    c2 = np.where((a2 < .5)[..., None], np.array([.22, .27, .15]), c2)
    c[:, w:], h[:, w:], a[:, w:] = c2, h2, np.maximum(a2, fur)
    return c, h, a


# ---------------------------------------------------------------- Vo qua
SEEDS = 150


def berry_profile(q):
    """Nua be day qua dau theo chieu dai (0 cuong .. 1 ngon), tinh theo chieu dai qua."""
    q = np.clip(q, 0, 1)
    return .43 * np.sin(np.pi * np.clip(q, 0, 1) ** .60) ** .60 * (1 - .30 * q) / .86


def seed_spots():
    """Hat dau tay xep xoan oc, cach deu theo dien tich vo qua: (goc 0..1, vi tri doc 0..1)."""
    q = np.linspace(0, 1, 2000)
    area = np.cumsum(berry_profile(q) + .015); area /= area[-1]
    n = np.arange(SEEDS)
    return np.stack([(n * .381966) % 1, np.interp((n + .8) / (SEEDS + .6), area, q)], 1)


def fruit_tiles():
    n = 1024
    v, u = np.mgrid[0:n, 0:n].astype("f4") / n          # v = 0 la cuong
    dots = noise(n, n, 150, 3, 91); soft = noise(n, n, 8, 4, 92)
    ring = lambda x: x * .5 + np.roll(x, n // 2, 1) * .5
    # dau tay: moi hat nam trong mot ho, thit phong giua cac ho
    from scipy.spatial import cKDTree
    R = np.maximum(berry_profile(v), .03) * 2 * np.pi
    near = np.full((n, n), 9., "f4")
    for a, q in seed_spots():
        du = np.abs(u - a); du = np.minimum(du, 1 - du)
        near = np.minimum(near, np.hypot(du * R * 1.15, (v - q) * .95))
    d = near / .034
    pit = np.exp(-d ** 2.4)
    h = -13 * pit + 5.5 * smooth(.6, 2.0, d) + .5 * dots
    k = 1.06 - .42 * pit + .10 * smooth(.8, 1.3, d) * (1 - smooth(1.3, 2.0, d)) + .10 * (dots - .5) + .16 * (ring(soft) - .5)
    straw = (np.repeat((.2159 * k)[..., None], 3, 2), h)
    # ly chua: gan kinh tuyen mo duoi vo trong, tuyen dau vang li ti, phan mo
    mer = .5 + .5 * np.cos(u * 2 * np.pi * 11 + 1.2 * np.sin(v * 5 + u * 12.566))
    mer = mer ** 14 * smooth(.02, .2, v) * smooth(.98, .8, v)
    r = np.random.default_rng(95); gl = np.zeros((n, n), "f4")
    for _ in range(420):
        cv2.circle(gl, (int(r.integers(n)), int(r.integers(n))), int(r.integers(2, 4)), 1., -1, cv2.LINE_AA)
    k = 1.0 + .75 * mer + .9 * gl + .35 * (ring(soft) - .5) + .10 * (dots - .5)
    curr = (np.repeat((.2159 * k)[..., None], 3, 2), 1.0 * gl + .4 * mer + .25 * dots)
    # qua dau Ha Lan: mang soi cheo, hai song lung va bung
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    net = np.maximum(np.abs(np.sin((x * 2 + y * .55 + 50 * soft) * .049)), 0) ** 22 + np.abs(np.sin((x * 2 - y * .55 + 50 * soft) * .049)) ** 22
    k = 1.0 + .10 * net + .12 * (dots - .5) + .22 * (ring(soft) - .5)
    podt = (np.repeat((.2159 * k)[..., None], 3, 2), .8 * net + .5 * dots)
    return straw, curr, podt


def save(out, name, C, N, A=None):
    b8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype("u1")
    s = np.where(C <= .0031308, 12.92 * C, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - .055)
    cv2.imwrite(os.path.join(out, name + ".png"), b8(s[..., ::-1]) if A is None else np.dstack([b8(s[..., ::-1]), b8(A)]))
    cv2.imwrite(os.path.join(out, name + "_N.png"), b8(N[..., ::-1]))


def fruit(out):
    n = 1024
    C, N = np.full((2 * n, 2 * n, 3), .2159, "f4"), np.zeros((2 * n, 2 * n, 3), "f4") + np.array([.5, .5, 1], "f4")
    straw, curr, podt = fruit_tiles()
    for (c, h), x, y in ((straw, 0, 1), (curr, 1, 1), (podt, 1, 0)):   # x, y theo uv
        c, h = c[::-1], h[::-1].astype("f4")                          # hang dau cua anh la v cao
        g = cv2.GaussianBlur(np.pad(h, 16, mode="wrap"), (0, 0), 1.6)
        gx, gy = (cv2.Sobel(g, cv2.CV_32F, *k, ksize=3)[16:-16, 16:-16] / 8 for k in ((1, 0), (0, 1)))
        m = np.stack([-gx * 1.6, gy * 1.6, np.ones_like(gx)], -1); m /= np.linalg.norm(m, axis=-1, keepdims=True)
        r0 = 0 if y else n
        C[r0:r0 + n, x * n:x * n + n], N[r0:r0 + n, x * n:x * n + n] = c, m * .5 + .5
    save(out, "T_CropFruit", C, N)


def bleed(c, a):
    known = (a > .3).astype("f4")
    acc, w = c * known[..., None], known.copy()
    for s in (3, 8, 24, 64):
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
            h = cv2.GaussianBlur(h.astype("f4"), (0, 0), .7 * K)
            gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
            n = np.stack([-gx * 13 * K, gy * 13 * K, np.ones_like(h)], -1)
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            n = np.where((a > .02)[..., None], n, np.array([0, 0, 1.]))
            c = np.clip(bleed(np.clip(c, 0, 1).astype("f4"), a), 0, 1)
            cols.append((c, n * .5 + .5, a))
        rows.append([np.concatenate([q[k] for q in cols], 1) for k in range(3)])
    C, N, A = (np.concatenate([rows[0][k], rows[1][k]], 0) for k in range(3))
    save(out, "T_FoliageCrops", C, N, A)
    fruit(out)
    print("LUCENT_CROP_TEXTURES_OK", C.shape)


if __name__ == "__main__":
    main()
