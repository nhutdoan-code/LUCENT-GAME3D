"""Chuong 2: loi mon trong rung, trang bach duong nghieng, vong hoa linnea.
Dung sau build_environment.py:  python3 build_glade.py -- THU_MUC_LMESH THU_MUC_ANH
Cac ham signed() va height() phai khop voi Glade.cs."""
import math
import os
import random
import sys
import wave

import cv2
import numpy as np

import build_environment as env
import solids
from build_environment import UP, Builder, boulder, flat_color, log, strip, unit_rows

GX, GZ, RADIUS, RING = 14.9, 51.0, 8.0, 2.3
HOME = np.array([-14.9, 0, 1.35 - 51.0]) / math.hypot(14.9, 49.65)
Z0, Z1 = 27.0, 66.0

# Chuong 3: loi thu di tu trang sang bo suoi. Phai khop voi Creek.cs
TRACK = np.array([(19.6, 44.6), (24.0, 42.5), (28.5, 44.5), (32.0, 43.0), (35.2, 45.2)])
BANK = np.array([(35.2, 40.0), (35.2, 52.0)])
WATER = 0.36


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def path_x(z):
    z = np.asarray(z, float)
    return -2 + 0.10 * np.sin(z * 0.9) + 0.010 * np.maximum(z - 10, 0) ** 2


def trail(x, z):
    """Khoang cach toi giua loi mon."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    c = np.clip(z, Z0, Z1)
    k = 0.02 * (c - 10)
    return np.abs(x - path_x(c)) / np.sqrt(1 + k * k) + np.abs(z - c)


def ring(x, z):
    return np.hypot(np.asarray(x, float) - GX, np.asarray(z, float) - GZ)


def signed(x, z):
    """Am la trong loi mon hoac trang cay, duong la da vao rung (met)."""
    return np.minimum(trail(x, z) - 1.3, ring(x, z) - RADIUS)


def line_distance(x, z, points):
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.full(np.broadcast(x, z).shape, 1e9)
    for (ax, az), (bx, bz) in zip(points[:-1], points[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - dx * t, z - az - dz * t))
    return best


def creek(x, z):
    """Am la tren loi thu hoac bo suoi."""
    return np.minimum(line_distance(x, z, TRACK) - 0.9, line_distance(x, z, BANK) - 3.0)


def stream_x(z):
    z = np.asarray(z, float)
    return 38.6 + 1.5 * np.sin(z * 0.22) + 0.5 * np.sin(z * 0.55 + 1)


def stream_width(z):
    return 1.15 + 0.2 * np.sin(np.asarray(z, float) * 0.7)


def stream(x, z):
    """Khoang cach toi giua dong suoi."""
    z = np.asarray(z, float)
    k = 0.33 * np.cos(z * 0.22) + 0.275 * np.cos(z * 0.55 + 1)
    return np.abs(np.asarray(x, float) - stream_x(z)) / np.sqrt(1 + k * k)


def open_land(x, z):
    """Khoang cach toi moi cho di duoc trong rung: loi mon, trang, loi thu, bo suoi."""
    return np.minimum(signed(x, z), creek(x, z))


def wave_at(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return 0.5 + 0.25 * np.sin(x * 0.9 + 1.3 * np.sin(z * 0.6)) + 0.25 * np.sin(z * 1.1 + 1.7 * np.sin(x * 0.5))


def height(x, z):
    s, w = open_land(x, z), wave_at(x, z)
    h = 0.035 + w * (0.03 + 0.17 * smooth(-1, 3, s))
    y = 0.006 + (h - 0.006) * smooth(27, 30.5, z)      # nam sat mat co o cua rung roi moi cao dan
    d, half = stream(x, z), stream_width(z)
    y = y + 0.42 * (1 - smooth(2.5, 10, d))
    bed = 0.08 + 0.10 * wave_at(np.asarray(x, float) * 2.3, np.asarray(z, float) * 2.3)
    y = bed + (y - bed) * smooth(half * 0.5, half + 0.6, d)
    end = 7.5 + 6 * smooth(22, 30, x)
    return -0.25 + (y + 0.25) * (1 - smooth(end, end + 2, s))


def weights(x, z, depth):
    """Ti le loi mon, reu, do sang, do che khuat. Dung chung cho nen loi mon va nen rung quanh vuon nen khong lo mep."""
    r, t = ring(x, z), trail(x, z)
    wob = 0.16 * np.sin(x * 2.1 + z) + 0.12 * np.sin(z * 3.3 - x * 1.4)
    onpath = (1 - smooth(0.42, 0.95, t + wob)) * smooth(5.5, 8.0, r)
    moss = smooth(0.42, 0.72, wave_at(x * 0.83 + 5, z * 0.83)) * 0.85
    moss = np.maximum(moss, 1 - smooth(0.35, 1.0, np.abs(r - RING) + wob * 0.4))         # reu day duoi vong hoa
    bare = 1 - smooth(1.55, 1.95, r + wob * 0.35)                                       # giua vong khong moc gi
    moss = moss * (1 - bare) * (1 - onpath)
    tone = 0.55 + 0.45 * wave_at(x * 2.7, z * 2.7 + 3) - 0.30 * bare
    hoof = 0.62 * (1 - smooth(0.10, 0.42, line_distance(x, z, TRACK) + wob * 0.5))        # loi thu hep, dat am
    d, half = stream(x, z), stream_width(z)
    wet = 1 - smooth(half + 0.1, half + 0.8, d + wob)                                     # long suoi: soi va dat uot
    onpath = np.maximum(np.maximum(onpath, hoof), wet)
    moss = np.maximum(moss, 0.95 * smooth(half + 0.3, half + 0.9, d) * (1 - smooth(half + 1.4, half + 3.0, d + wob * 2))) * (1 - onpath)
    tone = np.where(wet > 0.01, tone * (1 - 0.65 * wet), tone - 0.25 * hoof)
    return np.stack([onpath, moss, tone, 0.95 - 0.28 * smooth(0, 6, depth)], -1) * 255


def ground():
    step = 0.3
    xs, zs = np.arange(-9, 56, step), np.arange(18, 80, step)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    Y = height(X, Z)
    e = 0.05
    n = unit_rows(np.stack([-(height(X + e, Z) - height(X - e, Z)) / (2 * e), np.ones_like(X), -(height(X, Z + e) - height(X, Z - e)) / (2 * e)], -1).reshape(-1, 3))
    s = open_land(X, Z)
    C = weights(X, Z, s).reshape(-1, 4)
    cover = np.where(X > 24, 1.0, np.clip((Z - 26.4) / 4.2, 0, 1))  # do phu: 0 la con co, 1 la nen rung hoan toan
    UV = np.stack([cover, 0 * cover], -1).reshape(-1, 2)
    i = np.arange(X.size).reshape(X.shape)
    keep = (s < 9.6 + 6 * smooth(22, 30, X)) & (Z > 26.1 - 9 * (X > 24))
    keep = keep[:-1, :-1] | keep[1:, 1:]
    a, b_, c, d = i[:-1, :-1][keep], i[1:, :-1][keep], i[1:, 1:][keep], i[:-1, 1:][keep]
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    f = np.concatenate([np.stack([a, c, b_], 1), np.stack([a, d, c], 1)])
    used = np.unique(f)
    remap = np.zeros(X.size, int)
    remap[used] = np.arange(len(used))
    b = Builder()
    f = remap[f]
    P = P[used]
    if np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]])[1] < 0:
        f = f[:, [0, 2, 1]]
    b.add(P, n[used], C[used], f, UV[used], "ForestGround")
    return b


# ---------------------------------------------------------------- Linnea
def grid(b, p, c, mat="Plant"):
    """p: (a, b, 3), mau theo diem 0..255. Phap tuyen tinh tu mat."""
    m, k = p.shape[:2]
    i = np.arange(m * k).reshape(m, k)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    P = p.reshape(-1, 3)
    g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    n = np.zeros_like(P)
    for a in range(3):
        np.add.at(n, f[:, a], g)
    b.add(P, unit_rows(n), np.broadcast_to(np.asarray(c, float), p.shape).reshape(-1, 3), f, mat=mat)


def tube(b, pts, r, color, sides=4):
    pts = np.asarray(pts, float)
    t = unit_rows(np.gradient(pts, axis=0))
    u = unit_rows(np.cross(t, [0.3, 0.2, 1]))
    v = np.cross(t, u)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    grid(b, pts[:, None] + r * (np.cos(a)[None, :, None] * v[:, None] + np.sin(a)[None, :, None] * u[:, None]), color)


STEM = np.array([134.0, 84, 62])


def turn(p, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.stack([p[..., 0] * c - p[..., 2] * s, p[..., 1], p[..., 0] * s + p[..., 2] * c], -1)


def leaf(b, rng, at, yaw, lift, size, fresh=1.0):
    u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 5), indexing="ij")
    w = np.sin(math.pi * np.clip(u * 0.94 + 0.03, 0, 1)) ** 0.62 * 0.43
    p = np.stack([u, 0.10 * np.sin(u * 2.6) - 0.16 * v ** 2 * w, v * w], -1) * size
    c, s = math.cos(lift), math.sin(lift)
    p = np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)
    tone = np.array([78.0, 112, 54]) * rng.uniform(0.82, 1.22) * fresh
    vein = (v == 0)[..., None] * 0.22
    grid(b, turn(p, yaw)[:, ::-1] + at, tone * (1 + vein))


def bell(b, rng, at, yaw, tilt, size):
    A, Q = np.meshgrid(np.linspace(0, 2 * math.pi, 16), np.linspace(0, 1, 6))
    lobe = 0.5 + 0.5 * np.cos(5 * A)
    pale = rng.uniform(0.94, 1.03)
    for inner in (0, 1):
        r = (0.10 + 0.10 * np.clip(Q * 5, 0, 1) + 0.32 * Q ** 1.9) * (1 + 0.24 * Q ** 6 * lobe) - inner * 0.012
        y = -Q * (1 + 0.16 * lobe * Q ** 3)
        p = np.stack([np.cos(A) * r, y, np.sin(A) * r], -1) * size
        c, s = math.cos(tilt), math.sin(tilt)
        p = np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)
        k = Q[..., None]
        color = np.array([238.0, 178, 196]) * (1 - k) + np.array([250.0, 224, 230]) * k
        deep = np.array([206.0, 86, 124]) * (1 - k) + np.array([244.0, 194, 208]) * k
        p = turn(p, yaw) + at
        grid(b, p[:, ::-1] if inner else p, np.clip((deep if inner else color) * pale, 0, 255))


def linnea(b, rng, at, yaw, scale, flowers=2):
    """Mot doan than bo tren reu, la tron moc doi, cuong che doi mang hai chuong ru."""
    at = np.asarray(at, float)
    put = lambda p: turn(np.asarray(p, float) * scale, yaw) + at
    crawl = lambda q: np.array([-0.05 + 0.10 * q, 0.005 + 0.003 * math.sin(q * 9 + yaw), 0.010 * math.sin(q * 5 + yaw * 3)])
    tube(b, [put(crawl(q)) for q in np.linspace(0, 1, 8)], 0.0009 * scale, STEM, 3)
    for k in range(4):
        q = 0.08 + 0.27 * k + rng.uniform(-0.04, 0.04)
        for s in (-1, 1):
            leaf(b, rng, put(crawl(q)), yaw + s * math.radians(rng.uniform(55, 100)), math.radians(rng.uniform(14, 38)), scale * rng.uniform(0.012, 0.017))
    for j in range(flowers):
        bx, h = -0.022 + 0.045 * j + rng.uniform(-0.008, 0.008), rng.uniform(0.050, 0.072)
        bend, side = rng.uniform(-0.010, 0.010), rng.uniform(-0.010, 0.010)
        t = np.linspace(0, 1, 6)
        stem = np.stack([bx + bend * t ** 2, 0.004 + h * t, side * t ** 2], 1)
        tube(b, put(stem), 0.00075 * scale, STEM, 4)
        face = rng.uniform(0, math.pi)
        for s in (0, math.pi):
            q = np.linspace(0, 1, 6)
            d = np.array([math.cos(face + s), 0, math.sin(face + s)])
            arm = stem[-1] + d * (0.0125 * q)[:, None] + UP * (0.0075 * np.sin(q * 2.35))[:, None]
            tube(b, put(arm), 0.0006 * scale, STEM, 3)
            bell(b, rng, put(arm[-1] - UP * 0.001), yaw + face + s, math.radians(16), 0.0125 * scale)


GAP = math.radians(34)


def linnea_ring():
    """Vong chua khep, phia ho quay ve vuon nha."""
    rng = random.Random(21)
    b = Builder()
    home = math.atan2(HOME[0], HOME[2])
    n = 132
    for k in range(n):
        a = home + GAP + (2 * math.pi - 2 * GAP) * (k + rng.uniform(-0.4, 0.4)) / (n - 1)
        r = RING + rng.gauss(0, 0.11)
        x, z = GX + math.sin(a) * r, GZ + math.cos(a) * r
        linnea(b, rng, (x, float(height(x, z)) + 0.004, z), -a + math.pi * rng.randint(0, 1) + rng.uniform(-0.5, 0.5), rng.uniform(1.55, 2.0), 2 if rng.random() < 0.72 else 1)
    return b


def sprout():
    """Mam linnea canh cay bo cong anh: than ngan, ba cap la, chua co hoa."""
    rng = random.Random(6)
    b = Builder()
    s = 1.9
    pts = [np.array([0, 0, 0]), np.array([0.010, 0.012, 0.002]), np.array([0.024, 0.020, 0.004]), np.array([0.040, 0.022, 0.002]), np.array([0.052, 0.027, 0.0])]
    tube(b, [p * s for p in pts], 0.0011 * s, STEM, 5)
    for k, (p, size) in enumerate(((pts[1], 0.012), (pts[2], 0.015), (pts[4], 0.010))):
        for d in (-1, 1):
            leaf(b, rng, p * s, d * math.radians(78 - 14 * k), math.radians(24 + 8 * k), size * s, 1.0 + 0.12 * k)
    return b


# ---------------------------------------------------------------- Cay co, da, go muc
LOG = ((19.3, 47.2), (21.6, 51.6))  # hai dau than cay do, phai khop voi Glade.cs


def plants():
    rng = random.Random(41)
    b = Builder()

    def fern(c, h):
        n, tone = rng.randint(7, 11), rng.uniform(0.80, 1.15)
        for k in range(n):
            yaw = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / n
            out = np.array([math.cos(yaw), 0, math.sin(yaw)])
            l = h * rng.uniform(0.8, 1.15)
            q = np.linspace(0, 1, 5)
            pts = c + out * (l * 0.85 * q ** 1.2)[:, None] + UP * (l * (1.05 * q - 0.95 * q ** 2.2))[:, None]
            strip(b, "fern", pts, l * 0.80, (-math.sin(yaw), 0, math.cos(yaw)), unit_rows(out * 0.35 + UP * 0.9), np.array([1.0, 1.0, 0.95]) * tone * rng.uniform(0.9, 1.1), 235)

    def bilberry(c, h):
        tone = np.array(rng.choice([(0.62, 0.72, 0.62), (0.72, 0.76, 0.60), (0.86, 0.66, 0.50)])) * rng.uniform(0.85, 1.1)
        twigs = []
        for k in range(12):
            yaw = rng.uniform(0, 6.2832)
            out = np.array([math.cos(yaw), 0, math.sin(yaw)])
            base = c + out * rng.uniform(0, 0.8) * h
            d = unit_rows(out * rng.uniform(0.1, 0.9) + UP)
            twigs.append((base, base + d * h * rng.uniform(0.8, 1.3)))
            strip(b, "birch", list(twigs[-1]), h * 0.85, unit_rows(np.cross(d, [rng.gauss(0, 1), 0.2, rng.gauss(0, 1)])), unit_rows(d + out * 0.3), tone, 235)
        return twigs
    fruit = random.Random(77)

    def berries(twigs):      # qua tim xanh, chi co o bui gan loi di nen khong ton may
        for _ in range(fruit.randint(7, 11)):
            base, tip = fruit.choice(twigs)
            at = base + (tip - base) * fruit.uniform(0.35, 0.95) + np.array([fruit.gauss(0, 0.010), -0.012, fruit.gauss(0, 0.010)])
            t, q = np.meshgrid(np.linspace(0, math.pi, 4), np.linspace(0, -2 * math.pi, 6), indexing="ij")
            s = fruit.uniform(0.0062, 0.0085)
            n = np.stack([np.sin(t) * np.cos(q), np.cos(t), np.sin(t) * np.sin(q)], -1)
            bloom = np.array([44.0, 50, 92]) + np.array([34.0, 38, 44]) * np.clip(n[..., 1:2], 0, 1)
            grid(b, at + n * s, bloom * fruit.uniform(0.8, 1.15))
    placed = 0
    while placed < 430:
        x, z = rng.uniform(-6, 34), rng.uniform(28, 68)
        s = float(signed(x, z))
        if s < 0.35 or s > 7.5 or float(creek(x, z)) < 0.3 or rng.random() > math.exp(-(s - 0.35) / 3.2):
            continue
        c = np.array([x, float(height(x, z)), z])
        if rng.random() < 0.52:
            fern(c, rng.uniform(0.40, 0.85))
            if s < 2.6:
                SPOTS.append(("fern", *c))
        else:
            h = rng.uniform(0.20, 0.40)
            twigs = bilberry(c, h)
            if s < 1.9:
                berries(twigs)
                SPOTS.append(("bilberry", *c))
        placed += 1
    for _ in range(46):  # da phu reu
        x, z = rng.uniform(-4, 32), rng.uniform(29, 66)
        s = float(signed(x, z))
        r = rng.uniform(0.16, 0.62)
        if s < 0.5 + r or s > 6 or float(creek(x, z)) < 0.5 + r:
            continue
        boulder(b, rng, (x, float(height(x, z)) + r * 0.15, z), (r, r * rng.uniform(0.5, 0.8), r * rng.uniform(0.7, 1.0)), 3, moss=0.9)
    # Than bach duong do, va mot goc cay gay
    (x0, z0), (x1, z1) = LOG
    y0, y1 = float(height(x0, z0)), float(height(x1, z1))
    log(b, rng, (x0, y0 + 0.13, z0), (x1, y1 + 0.10, z1), 0.17, 0.12, 14, 18, (200, 192, 180), 0.03, mat="BarkBirch")
    d = unit_rows(np.array([x1 - x0, 0, z1 - z0]))
    side = np.array([-d[2], 0, d[0]])
    for k in range(3):
        t = (0.25, 0.55, 0.82)[k]
        at = np.array([x0, y0 + 0.13, z0]) * (1 - t) + np.array([x1, y1 + 0.10, z1]) * t
        log(b, rng, at, at + side * rng.choice([-1, 1]) * 0.32 + UP * 0.34 + d * 0.1, 0.035, 0.014, 7, 5, (170, 160, 150), 0.02, mat="BarkBirch")
    sx, sz = x0 - d[0] * 0.7, z0 - d[2] * 0.7
    log(b, rng, (sx, float(height(sx, sz)) - 0.1, sz), (sx + 0.03, float(height(sx, sz)) + 0.46, sz), 0.21, 0.165, 14, 6, (196, 188, 176), 0.04, mat="BarkBirch")
    for k in range(70):  # canh rung tren nen
        x, z = rng.uniform(-3, 30), rng.uniform(29, 62)
        s = float(signed(x, z))
        if s > 4 or ring(x, z) < 3.2 or trail(x, z) < 0.7:
            continue
        a, l = rng.uniform(0, 6.28), rng.uniform(0.25, 0.9)
        p = np.array([x, 0, z]); q = p + np.array([math.cos(a), 0, math.sin(a)]) * l
        p[1], q[1] = float(height(*p[[0, 2]])) + 0.012, float(height(*q[[0, 2]])) + 0.016
        log(b, rng, p, q, 0.011, 0.005, 5, 5, (118, 100, 86), 0.02, cap=False, mat="BarkSpruce")
    return b


# ---------------------------------------------------------------- Cay rung
def in_stream(x, z):
    return x > 28 and 14 < z < 84 and float(stream(x, z)) < 2.4


def trees(lines):
    """Bo cay dung chan loi, them bach duong nghieng ve vuon va lap rung quanh trang."""
    rng = random.Random(90)
    out = []
    for t in lines:
        name, x, z, s, yaw = t.split()
        x, z, s = float(x), float(z), float(s)
        q = float(open_land(x, z))
        reach = 1.0 + (1.7 * s if "spruce" in name else 0.3)
        if z > 24 and q < reach or in_stream(x, z):
            continue
        out.append([name, x, z, s, float(yaw), 0.0])
    far = lambda x, z, gap: all((x - q[1]) ** 2 + (z - q[2]) ** 2 > gap * gap for q in out)
    lean = 0
    for _ in range(4000):
        if lean >= 27:
            break
        a, r = rng.uniform(0, 6.2832), RADIUS + 0.7 + 4.6 * rng.random() ** 1.2
        x, z = GX + math.sin(a) * r, GZ + math.cos(a) * r
        if float(trail(x, z)) < 2.0 or float(creek(x, z)) < 0.5 or not far(x, z, 1.75):
            continue
        out.append(["env_birch_0", x, z, rng.uniform(0.62, 0.98), rng.uniform(0, 360), rng.uniform(9, 16)])
        lean += 1
    for _ in range(38000):
        x, z = rng.uniform(-18, 64), rng.uniform(20, 84)
        s = float(open_land(x, z))
        if s > 21 or s < 1.4 or (z < 28 and x < 24) or in_stream(x, z) or not far(x, z, 2.5 if s < 9 else 2.3):
            continue
        near = float(ring(x, z)) < 16
        u = rng.random()
        kind = ("birch" if u < 0.34 else "spruce" if u < 0.80 else "pine") if near else ("spruce" if u < 0.64 else "pine" if u < 0.86 else "birch")
        size = rng.uniform(0.55, 1.10) if kind == "spruce" else rng.uniform(0.85, 1.15)
        if kind == "spruce" and s < 1.0 + 1.7 * size:
            continue
        out.append(["env_%s_0" % kind, x, z, size, rng.uniform(0, 360), 0.0])
    text = []
    for name, x, z, s, yaw, tilt in out:
        q = float(open_land(x, z))
        kind = name[4:-2]
        if (z > 26 or x > 24) and q < 21:           # rung quanh loi mon: muc chi tiet theo khoang cach toi loi
            lod, group = (0 if q < 5.5 else 1 if q < 11 else 2), "T" if z > 38 or x > 22 else "C"  # gan cua rung thi khong doi muc, tranh thay cay nhay
        else:
            lod, group = int(name[-1]), "V" if z < 18 else "C"
        text.append("env_%s_%d %.2f %.2f %.3f %.1f %.1f %s" % (kind, lod, x, z, s, yaw, tilt, group))
    return text


# ---------------------------------------------------------------- Con suoi
def water():
    b = Builder()
    zs, u = np.arange(24, 74, 0.4), np.linspace(-1, 1, 11)
    Z, U = np.meshgrid(zs, u, indexing="ij")
    half = stream_width(Z) + 0.75
    X = stream_x(Z) + U * half
    depth = np.clip((WATER - height(X, Z)) / 0.24, 0, 1)
    P = np.stack([X, np.full_like(X, WATER), Z], -1)
    i = np.arange(X.size).reshape(X.shape)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    p = P.reshape(-1, 3)
    if np.cross(p[f[0][1]] - p[f[0][0]], p[f[0][2]] - p[f[0][0]])[1] < 0:
        f = f[:, [0, 2, 1]]
    foam = np.zeros_like(X)
    for (sx, sz, r) in STONES:  # bot trang phia sau da, nuoc chay ve phia z nho
        dx, dz = X - sx, sz - Z
        foam = np.maximum(foam, np.exp(-(dx / (r * 0.9)) ** 2) * np.exp(-((dz - r * 0.9) / (r * 1.6)) ** 2))
        foam = np.maximum(foam, np.exp(-((np.hypot(dx, dz) - r * 1.05) / 0.10) ** 2) * 0.8)
    C = np.stack([foam, depth, 0 * X, np.ones_like(X)], -1).reshape(-1, 4) * 255
    b.add(p, (0, 1, 0), C, f, np.stack([Z, X - stream_x(Z)], -1).reshape(-1, 2), "Water")
    return b


def make_stones():
    rng = random.Random(77)
    out = []
    for _ in range(400):
        z = rng.uniform(24, 72)
        x = float(stream_x(z)) + rng.uniform(-1.5, 1.5)
        r = rng.uniform(0.14, 0.50) * (1.2 if rng.random() < 0.15 else 0.8)
        if all(math.hypot(x - a, z - c) > r + q + 0.12 for a, c, q in out) and len(out) < 58:
            out.append((x, z, r))
    return out


STONES = make_stones()


def blade_strip(b, base, yaw, length, width, up, curl, color, seg=4):
    t = np.linspace(0, 1, seg + 1)
    ang = up - curl * t
    fl = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]))]) * length / seg
    hi = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]))]) * length / seg
    d, n = np.array([math.sin(yaw), 0, math.cos(yaw)]), np.array([math.cos(yaw), 0, -math.sin(yaw)])
    w = width * 0.5 * np.clip(1.02 - t ** 2, 0.04, 1)
    mid = np.asarray(base) + d * fl[:, None] + UP * hi[:, None]
    p = np.stack([mid - n * w[:, None], mid + n * w[:, None]], 1)
    c = np.asarray(color) * (0.62 + 0.45 * t)[:, None]
    grid(b, p, np.repeat(c[:, None], 2, 1))


def creek_plants():
    """Da phu reu, cay do bac ngang, duong xi, co lach o bo suoi."""
    rng = random.Random(52)
    b = Builder()
    for x, z, r in STONES:
        y = float(height(x, z))
        boulder(b, rng, (x, y + r * 0.30, z), (r, r * rng.uniform(0.55, 0.85), r * rng.uniform(0.75, 1.05)), 3, moss=0.55)
    n = 0
    while n < 40:
        z = rng.uniform(30, 64)
        x = float(stream_x(z)) + rng.choice([-1, 1]) * rng.uniform(1.6, 4.2)
        r = rng.uniform(0.12, 0.55)
        if float(creek(x, z)) < 0.2 and r > 0.2 and float(stream(x, z)) > 2.0:
            continue
        boulder(b, rng, (x, float(height(x, z)) + r * 0.18, z), (r, r * rng.uniform(0.5, 0.8), r * rng.uniform(0.7, 1.0)), 3, moss=0.95)
        n += 1
    # Van sam do bac ngang suoi, goc be bat len
    a, c = np.array([34.3, 0, 53.6]), np.array([43.6, 0, 56.4])
    a[1], c[1] = float(height(a[0], a[2])) + 0.30, float(height(c[0], c[2])) + 0.42
    log(b, rng, a, c, 0.24, 0.13, 14, 26, (118, 98, 82), 0.05, mat="BarkSpruce")
    d = unit_rows(c - a)
    side = unit_rows(np.cross(UP, d))
    for k in range(11):
        t = 0.30 + 0.62 * k / 10
        at = a + (c - a) * t
        q = side * rng.choice([-1, 1]) * rng.uniform(0.3, 0.8) + UP * rng.uniform(-0.1, 0.6) + d * 0.25
        log(b, rng, at, at + q * rng.uniform(0.5, 1.0), 0.028, 0.008, 6, 5, (112, 94, 80), 0.03, cap=False, mat="BarkSpruce")

    def fern(c, h):
        n, tone = rng.randint(7, 11), rng.uniform(0.80, 1.15)
        for k in range(n):
            yaw = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / n
            out = np.array([math.cos(yaw), 0, math.sin(yaw)])
            l = h * rng.uniform(0.8, 1.15)
            q = np.linspace(0, 1, 5)
            pts = c + out * (l * 0.85 * q ** 1.2)[:, None] + UP * (l * (1.05 * q - 0.95 * q ** 2.2))[:, None]
            strip(b, "fern", pts, l * 0.80, (-math.sin(yaw), 0, math.cos(yaw)), unit_rows(out * 0.35 + UP * 0.9), np.array([1.0, 1.0, 0.95]) * tone * rng.uniform(0.9, 1.1), 235)
    n = 0
    while n < 210:
        x, z = rng.uniform(19, 48), rng.uniform(30, 64)
        s, w = float(open_land(x, z)), float(stream(x, z))
        bank = 1.75 < w < 4.5
        if s < 0.25 or w < 1.75 or s > 9 or rng.random() > (0.55 if bank else math.exp(-s / 2.8)):
            continue
        fern(np.array([x, float(height(x, z)), z]), rng.uniform(0.35, 0.85))
        if float(creek(x, z)) < 2.2:
            SPOTS.append(("fern", x, float(height(x, z)), z))
        n += 1
    n = 0
    while n < 150:  # co lach thanh bui sat mep nuoc
        z = rng.uniform(30, 64)
        half = float(stream_width(z))
        x = float(stream_x(z)) + rng.choice([-1, 1]) * (half + rng.uniform(0.10, 1.1))
        y = float(height(x, z))
        if y < WATER - 0.10:
            continue
        tone = np.array([88.0, 112, 48]) * rng.uniform(0.8, 1.2)
        if x < float(stream_x(z)) and float(creek(x, z)) < 1.5:
            SPOTS.append(("sedge", x, y, z))
        for k in range(rng.randint(12, 20)):
            yaw = rng.uniform(0, 6.283)
            blade_strip(b, (x + math.sin(yaw) * 0.03, y - 0.01, z + math.cos(yaw) * 0.03), yaw, rng.uniform(0.22, 0.52), rng.uniform(0.004, 0.007),
                        rng.uniform(1.1, 1.5), rng.uniform(0.6, 1.7), tone * rng.uniform(0.85, 1.15))
        n += 1
    return b


FLOWERS = []
SPOTS = []      # cho cac loai de so nhan ra: ten, x, y, z


def forget_me_not():
    """Luu ly nuoc: than mem, la thuon, chum hoa cuon nhu duoi bo cap, nu hong no ra xanh."""
    rng = random.Random(33)
    b = Builder()

    def flower(at, face, size, blue):
        up = unit_rows(face)
        u = unit_rows(np.cross(up, [0.3, 0.1, 1.0]))
        v = np.cross(up, u)
        turn_ = rng.uniform(0, 6.28)
        for k in range(5):
            a = turn_ + k * 1.2566
            d, n = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
            pts = np.array([[d * .12 - n * .08, d * .12 + n * .08], [d * .62 - n * .34, d * .62 + n * .34], [d * 1.0 - n * .20, d * 1.0 + n * .20]]) * size
            pts = pts + up * np.array([0.02, 0.10, 0.06])[:, None, None] * size + at
            c = np.array([[250.0, 240, 215], blue, blue * 0.97])
            grid(b, pts, np.repeat(c[:, None], 2, 1))
        r = np.array([[u * math.cos(t) + v * math.sin(t) for t in np.linspace(0, 6.2832, 7)]])[0] * size * 0.17 + at + up * size * 0.09
        grid(b, np.stack([r, np.repeat((at + up * size * 0.12)[None], 7, 0)]), (236, 190, 52))
    n = 0
    while n < 78:
        z = rng.uniform(38.5, 53.0) if n < 60 else rng.uniform(32, 60)
        half = float(stream_width(z))
        x = float(stream_x(z)) - (half + rng.uniform(0.12, 0.62)) * (1 if n < 60 else -1)
        y = float(height(x, z))
        if y < WATER - 0.08 or any(math.hypot(x - q[0], z - q[1]) < q[2] + 0.05 for q in STONES):
            continue
        FLOWERS.append((x, y, z))
        for _ in range(rng.randint(2, 4)):
            at = np.array([x + rng.uniform(-.06, .06), y - 0.01, z + rng.uniform(-.06, .06)])
            h, lean = rng.uniform(0.17, 0.30), unit_rows([rng.gauss(0, 1), 0, rng.gauss(0, 1)]) * rng.uniform(0.03, 0.10)
            t = np.linspace(0, 1, 6)
            stem = at + UP * (h * t)[:, None] + lean * (t ** 1.7)[:, None]
            tube(b, stem, 0.0021, (96, 120, 62), 4)
            for k in range(6):
                yaw = k * 2.4 + rng.uniform(-.4, .4)
                q = at + (stem[-1] - at) * (0.10 + 0.13 * k)
                blade_strip(b, q, yaw, rng.uniform(0.045, 0.075), 0.015, rng.uniform(0.4, 0.9), 0.9, np.array([92.0, 124, 60]) * rng.uniform(0.85, 1.15), 3)
            for s in (-1, 1):
                d = unit_rows(np.cross(UP, lean + 0.01) * s + UP * 0.9)
                q = np.linspace(0, 1, 7)
                curl = stem[-1] + d * (0.045 * np.sin(q * 1.7))[:, None] + UP * (0.030 * q - 0.022 * q ** 3)[:, None]
                tube(b, curl, 0.0011, (104, 124, 70), 3)
                for k in range(6):
                    p = curl[k + 1] + unit_rows([rng.gauss(0, 1), 1.2, rng.gauss(0, 1)]) * 0.005
                    if k < 4:
                        flower(p, unit_rows([rng.gauss(0, .5), 1, rng.gauss(0, .5)]), rng.uniform(0.0068, 0.0090), np.array([112.0, 164, 232]) * rng.uniform(0.92, 1.06))
                    else:
                        flower(p, UP, 0.0034, np.array([226.0, 150, 188]))
        n += 1
    return b


HOOFS = np.array([(16.3, 50.6), (17.8, 47.2), (19.6, 44.6), (24.0, 42.5), (28.5, 44.5), (32.0, 43.0), (35.2, 45.2), (36.2, 46.6)])


def along(points, step):
    seg = np.hypot(*np.diff(points, axis=0).T)
    total = np.concatenate([[0], np.cumsum(seg)])
    for d in np.arange(0.3, total[-1], step):
        k = min(np.searchsorted(total, d, side="right") - 1, len(seg) - 1)
        t = (d - total[k]) / seg[k]
        yield points[k] * (1 - t) + points[k + 1] * t, (points[k + 1] - points[k]) / seg[k]


HOOF_HALF = 0.17      # nua canh cua mot o dau chan (m)


def hoof(variant, n=512):
    """Mot dau mong nai sung tam in tren dat mem. Tra ve do cao (m), mau, do trong va do uot.

    Hai nua mong ban rong hinh giot nuoc, mui nhon huong toi truoc, khe giua hep, phia sau la
    hai vet mong phu. Dat bi day len thanh go quanh mep, la kim bi gat ra."""
    rng = np.random.RandomState(40 + variant)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    X, V = ((x + .5) / n * 2 - 1) * HOOF_HALF, (1 - (y + .5) / n * 2) * HOOF_HALF
    noise = lambda f, k: np.roll(tile_noise(n, f, 5 + variant, k), tuple(rng.randint(0, n, 2)), (0, 1)) - .5
    X, V = X + noise(5, 3) * .008, V + noise(6, 3) * .008
    splay = (.05, .10, .02, .14)[variant]
    toes, claws = np.zeros((n, n), bool), np.zeros((n, n), bool)
    for s in (-1, 1):
        lead = rng.uniform(-.004, .004)
        ox, a = s * X, splay
        q, w = (V - lead) * math.cos(a) + ox * math.sin(a), ox * math.cos(a) - (V - lead) * math.sin(a) - splay * .02
        t = np.clip((q + .072) / .152, 0, 1)
        outer = .006 + .057 * (1 - (1 - np.clip(t / .45, 0, 1)) ** 2.4) ** .5 * np.clip(1 - t ** 2.7, 0, 1) ** .62
        inner = .0055 + .004 * t
        toes |= (w > inner) & (w < outer) & (q > -.072) & (q < .080)
        claws |= ((ox - .043) / .012) ** 2 + ((V + .118 + lead) / .016) ** 2 < 1
    m = toes | claws
    inside = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) * (2 * HOOF_HALF / n)
    away = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) * (2 * HOOF_HALF / n)
    wall = smooth(0, .007, inside)
    front = .75 + .45 * smooth(-.05, .10, V)
    crumb = np.clip(1 + noise(14, 4) * 1.5, .3, 1.8)
    rim = smooth(-.004, .005, away) * np.exp(-(away / .014) ** 2) * front * crumb
    edge = 1 - smooth(.80, .98, np.maximum(np.abs(x / n * 2 - 1), np.abs(y / n * 2 - 1)))
    z = (.0115 * rim * (1 - wall) + .003 * (1 - wall) * np.exp(-(away / .03) ** 2) * crumb + .0015 * noise(40, 3) * (1 - .6 * wall)) * edge
    z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 1.6)
    # Che khuat: day dau chan toi hon khi vach dat cao hon vung quanh no.
    deep = np.clip((cv2.GaussianBlur(z, (0, 0), 14) - z) / .006, 0, 1)
    soil = np.array([98, 73, 51], np.float32) / 255
    mud = np.array([44, 31, 22], np.float32) / 255
    grain = (.78 + .9 * (noise(50, 3) + .5) * .5 + .5 * noise(9, 4))[..., None]
    col = soil * grain * (1 - .15 * rim[..., None])
    col = col * (1 - wall[..., None]) + mud * (.8 + .5 * (noise(22, 4) + .5))[..., None] * wall[..., None]
    col = col * (1 - .45 * (deep * wall)[..., None])
    alpha = np.clip((.046 + .030 * noise(7, 4) + .050 * noise(30, 3) - away) / .042, 0, 1) * edge
    return z, np.clip(col, 0, 1), np.maximum(alpha, wall * edge)


def tracks():
    """Dau chan nai sung tam: mong che doi, trai phai so le, go dat noi that quanh mep."""
    rng = random.Random(8)
    b = Builder()
    prints = [cv2.GaussianBlur(hoof(k)[0], (0, 0), 3) for k in range(4)]
    m = 29
    u, v = np.meshgrid(np.linspace(-1, 1, m), np.linspace(-1, 1, m), indexing="ij")
    i = np.arange(m * m).reshape(m, m)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    for k, (p, d) in enumerate(along(HOOFS, 0.78)):
        side = np.array([d[1], -d[0]]) * (0.13 if k % 2 else -0.13)
        c = p + side + np.array([rng.gauss(0, .03), rng.gauss(0, .03)])
        yaw = math.atan2(d[0], d[1]) + rng.uniform(-.12, .12) + (0.08 if k % 2 else -0.08)
        kind = rng.randrange(4)
        x = c[0] + (u * math.cos(yaw) + v * math.sin(yaw)) * HOOF_HALF
        z = c[1] + (-u * math.sin(yaw) + v * math.cos(yaw)) * HOOF_HALF
        n = prints[kind].shape[0]
        px, py = ((u + 1) / 2 * (n - 1)).astype(np.float32), ((1 - v) / 2 * (n - 1)).astype(np.float32)
        lift = cv2.remap(prints[kind], px, py, cv2.INTER_LINEAR)
        G = np.stack([x, height(x, z) + 0.005 + lift * 1.15, z], -1)
        N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
        N = N / np.linalg.norm(N, axis=-1, keepdims=True) * np.sign(N[..., 1:2])
        P = G.reshape(-1, 3)
        f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        if np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]])[1] < 0:
            f = f[:, [0, 2, 1]]
        tu, tv = ((u + 1) / 2 + kind % 2) / 2, ((v + 1) / 2 + kind // 2) / 2
        b.add(P, N.reshape(-1, 3), (math.sin(yaw) * 127 + 128, math.cos(yaw) * 127 + 128, 0, rng.uniform(215, 255)), f, np.stack([tu, tv], -1).reshape(-1, 2), "Track")
    return b


def track_linnea():
    """Mam linnea lac dac doc loi thu, dau voi ay rung tu long thu xuong."""
    rng = random.Random(27)
    b = Builder()
    for k, (p, d) in enumerate(along(HOOFS[1:], 1.9)):
        side = np.array([d[1], -d[0]]) * rng.choice([-1, 1]) * rng.uniform(0.35, 0.75)
        for _ in range(rng.randint(1, 3)):
            x, z = p + side + np.array([rng.gauss(0, .10), rng.gauss(0, .10)])
            linnea(b, rng, (x, float(height(x, z)) + 0.004, z), rng.uniform(0, 6.28), rng.uniform(1.5, 1.9), 1 if k % 3 == 2 else 0)
    return b


def track_texture(folder, n=512):
    """Bon kieu dau mong trong mot anh 2 x 2: mau, do trong va phap tuyen dung tu do cao that."""
    color, normal = np.zeros((2 * n, 2 * n, 4), np.float32), np.zeros((2 * n, 2 * n, 3), np.float32)
    for k in range(4):
        z, col, alpha = hoof(k, n)
        step = 2 * HOOF_HALF / n
        dx, dy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * step), (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / (2 * step)
        nn = np.stack([-dx, dy, np.ones_like(z)], -1)
        r, c = (1 - k // 2) * n, (k % 2) * n          # v tang len tren, hang anh tang xuong duoi
        color[r:r + n, c:c + n] = np.dstack([col[..., ::-1], alpha])
        normal[r:r + n, c:c + n] = (nn / np.linalg.norm(nn, axis=-1, keepdims=True) * .5 + .5)[..., ::-1]
    cv2.imwrite(os.path.join(folder, "T_Track.png"), (np.clip(color, 0, 1) * 255 + .5).astype(np.uint8))
    cv2.imwrite(os.path.join(folder, "T_Track_N.png"), (np.clip(normal, 0, 1) * 255 + .5).astype(np.uint8))


# ---------------------------------------------------------------- Anh nen rung
def tile_noise(n, f, seed, octaves=4):
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((n, n), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((f, f)).astype(np.float32)
        g = np.pad(g, 2, mode="wrap")
        k = n // f if n % f == 0 else n / f
        big = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        o = int(round(2 * k))
        out += amp * big[o:o + n, o:o + n]
        total, amp, f = total + amp, amp * 0.55, f * 2
    return out / total


def save_pair(folder, name, rgb, h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5
    for suffix, im in (("", rgb), ("_N", n)):
        cv2.imwrite(os.path.join(folder, name + suffix + ".png"), (np.clip(im, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8))


def litter(folder, n=1024):
    """La kim kho, la bach duong rung, que nho, manh vo cay tren dat mun. O anh rong 1.6 m."""
    rng = np.random.default_rng(14)
    soil = tile_noise(n, 8, 3, 6)
    img = np.array([64, 48, 35], np.float32) / 255 * (0.55 + 0.9 * soil)[..., None]
    h = soil * 0.35

    def stamp(draw, color, lift, box):
        """Ve mot hinh nho, lap qua mep anh."""
        cx, cy = rng.uniform(0, n, 2)
        s = 4
        m = np.zeros((box * s, box * s), np.uint8)
        draw(m, box * s / 2, s)
        a = cv2.resize(m, (box, box), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        ys, xs = (np.arange(box) + int(cy)) % n, (np.arange(box) + int(cx)) % n
        g = np.ix_(ys, xs)
        shade = np.roll(a, (2, 2), (0, 1)) * (1 - a) * 0.45
        img[g] = (img[g] * (1 - shade)[..., None]) * (1 - a)[..., None] + np.asarray(color, np.float32) * a[..., None]
        h[g] = np.maximum(h[g] * (1 - a) + (h[g] * 0.6 + lift) * a, 0)

    def needle(m, c, s):
        t, l = rng.uniform(0, math.pi), rng.uniform(7, 13) * s
        bend = rng.uniform(-0.25, 0.25)
        p = [(c + math.cos(t + bend * k) * l * k, c + math.sin(t + bend * k) * l * k) for k in np.linspace(-1, 1, 6)]
        cv2.polylines(m, [np.round(p).astype(np.int32)], False, 255, int(1.25 * s), cv2.LINE_AA)
    for k in range(9500):
        v = rng.uniform(0.6, 1.25)
        stamp(needle, np.array([[142, 96, 54], [118, 78, 46], [160, 120, 72], [92, 66, 44]][rng.integers(4)]) / 255 * v, 0.10 + 0.10 * k / 9500, 32)

    def birch_leaf(m, c, s):
        t, l = rng.uniform(0, 6.28), rng.uniform(15, 23) * s
        q = np.linspace(0, 1, 14)
        w = np.sin(math.pi * q ** 0.75) ** 0.9 * 0.42 * rng.uniform(0.6, 1.0) * (1 + 0.10 * np.cos(q * 40))
        pts = [(u - 0.5, a) for u, a in zip(q, w)] + [(u - 0.5, -a) for u, a in zip(q[::-1], w[::-1])]
        p = [(c + (u * math.cos(t) - v * math.sin(t)) * l * 1.6, c + (u * math.sin(t) + v * math.cos(t)) * l * 1.6) for u, v in pts]
        cv2.fillPoly(m, [np.round(p).astype(np.int32)], 255, cv2.LINE_AA)
        cv2.line(m, (int(c - math.cos(t) * l * 1.15), int(c - math.sin(t) * l * 1.15)), (int(c + math.cos(t) * l * 0.7), int(c + math.sin(t) * l * 0.7)), 190, s, cv2.LINE_AA)
    for _ in range(190):
        v = rng.uniform(0.65, 1.1)
        stamp(birch_leaf, np.array([[176, 134, 58], [150, 104, 52], [120, 84, 50], [186, 156, 84]][rng.integers(4)]) / 255 * v, 0.30, 84)

    def twig(m, c, s):
        t, l = rng.uniform(0, math.pi), rng.uniform(28, 62) * s
        p = [(c + math.cos(t) * l * k + rng.normal(0, 2) * s, c + math.sin(t) * l * k + rng.normal(0, 2) * s) for k in np.linspace(-1, 1, 6)]
        cv2.polylines(m, [np.round(p).astype(np.int32)], False, 255, int(rng.uniform(2.4, 4.4) * s), cv2.LINE_AA)
    for _ in range(34):
        stamp(twig, np.array([104, 86, 72]) / 255 * rng.uniform(0.7, 1.15), 0.42, 140)
    img *= (0.90 + 0.35 * (tile_noise(n, 5, 8, 3) - 0.5) + 0.25 * (tile_noise(n, 256, 9, 2) - 0.5))[..., None]
    save_pair(folder, "T_Litter", img, cv2.GaussianBlur(h, (0, 0), 0.7, borderType=cv2.BORDER_REFLECT), 5.0)


def moss(folder, n=1024):
    """Dem reu: nhieu mo tron phong, tren mo la vo so canh nho hinh sao. O anh rong 1.25 m."""
    rng = np.random.default_rng(22)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    h = tile_noise(n, 4, 30, 3) * 0.5
    pads = np.zeros((n, n), np.float32)
    wx, wy = (tile_noise(n, 12, 41, 4) - 0.5) * 95, (tile_noise(n, 12, 42, 4) - 0.5) * 95
    x, y = x + wx, y + wy
    for _ in range(420):
        cx, cy, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(16, 52)
        dx, dy = (x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2
        pads = np.maximum(pads, np.clip(1 - (dx * dx + dy * dy) / (r * r), 0, 1) ** 0.75 * (0.62 + r / 150))
    tips = np.zeros((n, n), np.float32)
    big = np.zeros((n + 40, n + 40), np.float32)
    for k in range(34000):
        cx, cy, l, v = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(2.4, 5.0), float(rng.uniform(0.45, 1.0))
        a0 = rng.uniform(0, 6.28)
        for ox in (0, n) if cx < 20 else (0,):
            for oy in (0, n) if cy < 20 else (0,):
                for j in range(6):
                    a = a0 + j * 1.047
                    p = (int((cx + ox + 10) * 16), int((cy + oy + 10) * 16))
                    q = (int((cx + ox + 10 + math.cos(a) * l) * 16), int((cy + oy + 10 + math.sin(a) * l) * 16))
                    cv2.line(big, p, q, v, 1, cv2.LINE_AA, 4)
    tips = big[10:10 + n, 10:10 + n]
    hue = tile_noise(n, 6, 33, 4)
    dark, light = np.array([38, 48, 22], np.float32) / 255, np.array([126, 138, 62], np.float32) / 255
    k = np.clip(0.10 + 0.42 * pads + 0.50 * tips * (0.4 + 0.7 * pads) + 0.45 * (hue - 0.5), 0, 1)
    img = dark + (light - dark) * k[..., None]
    img *= 1 + (hue - 0.5)[..., None] * np.array([0.30, 0.06, -0.10])
    save_pair(folder, "T_Moss", img, 0.75 * pads + 0.22 * tips + 0.2 * h, 6.5)


# ---------------------------------------------------------------- Tieng suoi xa
def brook(path, seconds=17, rate=44100):
    """Nuoc chay qua da: nen rao tram cong hang nghin bong khi nho vo ra. Lap lai khong lo cho noi."""
    rng = np.random.default_rng(3)
    n = seconds * rate
    f = np.fft.rfftfreq(n, 1 / rate)
    spec = np.fft.rfft(rng.normal(0, 1, n))
    hiss = np.fft.irfft(spec * np.exp(-((np.log(np.maximum(f, 1) / 420) / 0.85) ** 2)), n)
    hiss /= np.abs(hiss).max()
    slow = np.interp(np.arange(n), np.linspace(0, n, 41), np.append(v := rng.uniform(0.6, 1.0, 40), v[0]))
    out = hiss * 0.40 * slow
    for _ in range(3600):
        l = int(rng.uniform(0.018, 0.075) * rate)
        t = np.arange(l) / rate
        hz = 380 * 2 ** rng.uniform(0, 2.1)
        drop = np.sin(2 * math.pi * (hz * t + hz * rng.uniform(0.5, 2.5) * t * t)) * np.exp(-t * rng.uniform(45, 130)) * np.minimum(1, t * 900)
        i = (rng.integers(0, n) + np.arange(l)) % n
        out[i] += drop * rng.uniform(0.02, 0.17) ** 1.2
    out = np.tanh(out / np.abs(out).max() * 1.3) * 0.7
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((out * 32767).astype("<i2").tobytes())


def register_trunks(out):
    """Doc than cay tu model da ghi, dat vao danh sach vat cung."""
    if solids.TRUNKS:
        return
    import struct
    profile = {}
    for kind in env.KINDS:
        for lod in range(3):
            d = open(os.path.join(out, "env_%s_%d.lmesh" % (kind, lod)), "rb").read()
            _, nv, ns = struct.unpack("<iii", d[4:16])
            o, subs = 16, []
            for _ in range(ns):
                l = struct.unpack("<i", d[o:o + 4])[0]
                subs.append((d[o + 4:o + 4 + l].decode(), struct.unpack("<i", d[o + 4 + l:o + 8 + l])[0]))
                o += 8 + l
            P = np.frombuffer(d, "<f4", nv * 3, o).reshape(-1, 3)
            o += nv * 36
            for name, count in subs:
                if name.startswith("Bark") and (kind, lod) not in profile:   # lop vo dau tien la than, sau do la canh
                    ids = np.unique(np.frombuffer(d, "<i4", count, o))
                    v = P[ids]
                    # chi lay than, khong lay canh: canh nam xa truc
                    v = v[np.hypot(v[:, 0], v[:, 2]) < .45]
                    profile[kind, lod] = solids.trunk_profile(v)
                o += count * 4
    base = [("env_%s_%d %.2f %.2f %.3f %.1f" % (env.KINDS[k], lod, x, z, s, yaw)) for k, lod, x, z, s, yaw in env.place_trees()]
    for t in trees(base):
        name, x, z, s, yaw, tilt, _ = t.split()
        x, z, s, tilt = float(x), float(z), float(s), math.radians(float(tilt))
        kind, lod = name[4:-2], int(name[-1])
        to = np.array([-x, -z]) / max(1e-6, math.hypot(x, z))
        prof = np.interp(np.arange(25) * solids.STEP / s, np.arange(25) * solids.STEP, profile[kind, lod]) * s
        solids.TRUNKS.append((x, z, 0.0, to[0] * math.tan(tilt), to[1] * math.tan(tilt), prof))


def main():
    out, tex = sys.argv[sys.argv.index("--") + 1:][:2]
    save = lambda b, n: b.write(os.path.join(out, n + ".lmesh"))
    save(ground(), "env_glade_ground")
    register_trunks(out)
    leaves = ("Foliage", "Plant")
    save(solids.clear(plants(), leaves), "env_glade_plants")
    save(solids.clear(linnea_ring(), leaves), "env_linnea_ring")
    save(sprout(), "env_linnea_sprout")
    save(water(), "env_creek_water")
    save(solids.clear(creek_plants(), leaves), "env_creek_plants")
    save(solids.clear(forget_me_not(), leaves), "env_forget_me_not")
    save(tracks(), "env_tracks")
    save(solids.clear(track_linnea(), leaves), "env_track_linnea")
    with open(os.path.join(out, "env_creek_flowers.txt"), "w") as f:
        f.write("\n".join("%.2f %.2f %.2f" % q for q in FLOWERS) + "\n")
    for x in np.arange(4, 40, 0.8):       # cho reu day, ngay canh loi di
        for z in np.arange(31, 62, 0.8):
            if min(float(signed(x, z)), float(creek(x, z))) < 0.2 and float(ring(x, z)) > 3.4 and weights(np.array([x]), np.array([z]), np.array([0.0]))[0, 1] > 200:
                SPOTS.append(("moss", x, float(height(x, z)), z))
    with open(os.path.join(out, "env_plant_spots.txt"), "w") as f:
        f.write("\n".join("%s %.2f %.2f %.2f" % q for q in SPOTS) + "\n")
    track_texture(tex)
    path = os.path.join(out, "env_trees.txt")
    base = [("env_%s_%d %.2f %.2f %.3f %.1f" % (env.KINDS[k], lod, x, z, s, yaw)) for k, lod, x, z, s, yaw in env.place_trees()]
    text = trees(base)
    with open(path, "w") as f:
        f.write("\n".join(text) + "\n")
    print("LUCENT trees", len(base), "->", len(text), {g: [sum(t.endswith(g) and "_%d " % l in t for t in text) for l in range(3)] for g in "VCT"})
    if "--mesh-only" not in sys.argv:
        litter(tex); moss(tex)
        brook(os.path.join(tex, "A_Brook.wav"))
    print("LUCENT_GLADE_OK")


if __name__ == "__main__":
    main()
