"""Tao anh be mat cho nha, hang rao va rung: van go, vo cay, da, canh la. Tu dung, khong dung anh cua ai.

blender --background --python build_textures.py -- THU_MUC_RA

  T_*.png    mau chi tiet, xam trung binh (128) = giu nguyen mau dinh cua model
  T_*_N.png  do loi lom (normal map)
  T_Foliage  4 o: canh van sam, cum la thong, nhanh bach duong, la duong xi (mau that + do trong suot)
"""
import math
import os
import random
import sys

import bpy
import numpy as np

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)


def save(name, rgb, alpha=None):
    h, w = rgb.shape[:2]
    a = np.ones((h, w)) if alpha is None else alpha
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.clip(a, 0, 1)[..., None]], 2)[::-1].astype("f4").ravel())
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("LUCENT", name, w, h, flush=True)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Tile:
    """Nhieu lap lai duoc o moi mep. u: ngang, v: doc, deu trong 0..1."""

    def __init__(self, size, seed):
        self.n = size
        self.rng = np.random.default_rng(seed)
        g = (np.arange(size) + 0.5) / size
        self.v, self.u = np.meshgrid(g, g, indexing="ij")

    def noise(self, fu, fv, u=None, v=None):
        u, v = self.u if u is None else u, self.v if v is None else v
        g = self.rng.random((fv, fu))
        x, y = u * fu, v * fv
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        a, b = x - i, y - j
        a, b = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10)
        p = lambda di, dj: g[(j + dj) % fv, (i + di) % fu]
        return (p(0, 0) * (1 - a) + p(1, 0) * a) * (1 - b) + (p(0, 1) * (1 - a) + p(1, 1) * a) * b

    def fractal(self, fu, fv, octaves, u=None, v=None):
        s, amp, total = 0, 1.0, 0
        for k in range(octaves):
            s = s + amp * self.noise(fu * 2 ** k, fv * 2 ** k, u, v)
            total += amp
            amp *= 0.55
        return s / total

    def cells(self, fu, fv, jitter=0.9, u=None, v=None):
        """Voronoi: khoang cach gan nhat, gan nhi va ma so o."""
        u, v = self.u if u is None else u, self.v if v is None else v
        px, py, ids = self.rng.random((fv, fu)), self.rng.random((fv, fu)), self.rng.random((fv, fu))
        x, y = u * fu, v * fv
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        d1, d2, who = np.full(u.shape, 9.0), np.full(u.shape, 9.0), np.zeros(u.shape)
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                a, b = (i + di) % fu, (j + dj) % fv
                d = np.hypot(i + di + 0.5 + jitter * (px[b, a] - 0.5) - x, j + dj + 0.5 + jitter * (py[b, a] - 0.5) - y)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                who = np.where(closer, ids[b, a], who)
                d1 = np.where(closer, d, d1)
        return d1, d2, who


def normal_map(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength  # hang duoi len: v tang xuong duoi trong mang
    n = np.stack([-dx, dy, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def finish(name, tint, height, strength):
    tint = tint / tint.reshape(-1, 3).mean(0) * 0.5   # trung binh = xam 128
    save(name, tint)
    save(name + "_N", normal_map(height, strength))


def gray(x):
    return np.repeat(np.asarray(x)[..., None], 3, 2)


# ---------------------------------------------------------------- Go: van chay doc theo v
def wood(name, seed, weathered):
    t = Tile(1024, seed)
    warp = t.fractal(3, 2, 4) - 0.5
    knots = np.zeros_like(warp)
    bend = np.zeros_like(warp)
    for _ in range(5 if weathered else 7):  # mat go
        cu, cv, r = t.rng.random(), t.rng.random(), t.rng.uniform(0.012, 0.030)
        du = (t.u - cu + 0.5) % 1 - 0.5
        dv = ((t.v - cv + 0.5) % 1 - 0.5) * 0.55
        d = np.hypot(du, dv) / r
        knots = np.maximum(knots, 1 - smooth(0.75, 1.15, d))
        bend += du / r * np.exp(-(d / 2.6) ** 2) * 0.030
    u = t.u + warp * 0.030 - bend
    u = u % 1
    rings = t.noise(26, 1, u) * 0.6 + t.noise(60, 1, u) * 0.4
    fibre = t.fractal(150, 5, 3, u)
    pores = t.noise(420, 14, u)
    # Vet nut doc
    crack = np.zeros_like(u)
    wander = 0.010 * (t.fractal(2, 7, 3) - 0.5) * 2
    for _ in range(26 if weathered else 12):
        cu, cv, half = t.rng.random(), t.rng.random(), t.rng.uniform(0.05, 0.26)
        along = np.abs((t.v - cv + 0.5) % 1 - 0.5) / half
        across = np.abs((u + wander - cu + 0.5) % 1 - 0.5)
        width = t.rng.uniform(0.0012, 0.0040 if weathered else 0.0024) * np.sqrt(np.clip(1 - along, 0, 1))
        crack = np.maximum(crack, (1 - smooth(0.35, 1.0, across / np.maximum(width, 1e-6))) * (along < 1))
    stain = t.fractal(4, 5, 4)
    height = 0.45 * rings + 0.35 * fibre + 0.12 * pores - 1.6 * crack - 0.35 * knots
    if weathered:
        c = 0.80 + 0.34 * (rings - 0.5) + 0.42 * (fibre - 0.5) + 0.16 * (pores - 0.5) + 0.45 * (stain - 0.5)
        rgb = gray(c)
        rgb = rgb * (1 + (stain - 0.5)[..., None] * np.array([0.10, 0.0, -0.12]))
    else:
        c = 0.80 + 0.40 * (rings - 0.5) + 0.34 * (fibre - 0.5) + 0.10 * (pores - 0.5) + 0.30 * (stain - 0.5)
        rgb = gray(c) * (1 + (0.5 - rings)[..., None] * np.array([0.02, -0.03, -0.12]))
    rgb = rgb * (1 - 0.55 * knots)[..., None] * (1 - knots[..., None] * np.array([0.0, 0.14, 0.24]))
    rgb = rgb * (1 - 0.78 * np.clip(crack, 0, 1))[..., None]
    finish(name, np.clip(rgb, 0.02, 2), height, 5.5 if weathered else 4.0)


# ---------------------------------------------------------------- Dau khuc go: vong nam tuoi
def end_grain():
    t = Tile(512, 5)
    x, y = t.u - 0.5, t.v - 0.5
    a = np.arctan2(y, x)
    r = np.hypot(x, y) * (1 + 0.05 * np.sin(a * 2 + 1) + 0.03 * np.sin(a * 5)) + 0.012 * (t.fractal(6, 6, 3) - 0.5)
    ring = 0.5 + 0.5 * np.sin(r * 190 + 5 * t.noise(4, 4))
    crack = np.zeros_like(r)
    for k in range(6):
        d = np.abs((a - t.rng.uniform(-3.1, 3.1) + math.pi) % (2 * math.pi) - math.pi) * r
        crack = np.maximum(crack, (1 - smooth(0.0, 0.007, d)) * smooth(0.02, 0.10, r) * (r < t.rng.uniform(0.25, 0.5)))
    c = 0.80 + 0.22 * (ring - 0.5) + 0.25 * (t.fractal(40, 40, 2) - 0.5) - 0.12 * smooth(0.42, 0.5, r)
    rgb = gray(c * (1 - 0.7 * crack)) * (1 + (0.25 - r)[..., None] * np.array([0.25, 0.0, -0.3]))
    finish("T_EndGrain", rgb, 0.4 * ring - 1.4 * crack, 2.5)


# ---------------------------------------------------------------- Vo cay
def bark(name, seed, fu, fv, depth, flake):
    t = Tile(1024, seed)
    wu = (t.u + 0.05 * (t.fractal(9, 5, 5) - 0.5) * 1.6) % 1
    wv = (t.v + 0.035 * (t.fractal(5, 6, 4) - 0.5)) % 1
    d1, d2, who = t.cells(fu, fv, 1.0, wu, wv)
    edge = d2 - d1
    plate = smooth(0.0, 0.42, edge + 0.22 * (t.fractal(26, 20, 4) - 0.5))
    s1, s2, who2 = t.cells(fu * 3, fv * 3, 0.95, wu, wv)
    small = smooth(0.0, 0.30, s2 - s1)
    grain = t.fractal(50, 24, 4)
    layers = t.fractal(18, 60, 3)
    height = plate * (0.75 + 0.35 * who) + flake * (0.30 * small + 0.25 * layers) + 0.22 * grain
    c = 0.46 + 0.36 * plate * (0.85 + 0.3 * who) + 0.42 * (grain - 0.5) + 0.12 * flake * (small - 0.5) + 0.40 * (layers - 0.5) * plate
    rgb = gray(np.clip(c, 0.08, 2)) * (1 + (who - 0.5)[..., None] * np.array([0.05, 0.0, -0.05]))
    finish(name, rgb, height, depth)


def birch_bark():
    t = Tile(1024, 17)
    paper = t.fractal(4, 26, 4)
    fine = t.fractal(12, 150, 3)
    c = 0.92 + 0.10 * (paper - 0.5) + 0.10 * (fine - 0.5)
    height = 0.25 * fine + 0.2 * paper
    dark = np.zeros_like(c)
    for _ in range(150):  # vet ngang
        cu, cv, w, h = t.rng.random(), t.rng.random(), t.rng.uniform(0.015, 0.085), t.rng.uniform(0.0014, 0.0040)
        du, dv = ((t.u - cu + 0.5) % 1 - 0.5) / w, ((t.v - cv + 0.5) % 1 - 0.5) / h
        dark = np.maximum(dark, (1 - smooth(0.6, 1.0, np.sqrt(du ** 2 + dv ** 2))) * t.rng.uniform(0.5, 0.95))
    rough = t.fractal(22, 30, 3) - 0.5
    for _ in range(9):  # seo den lon
        cu, cv, w, h = t.rng.random(), t.rng.random(), t.rng.uniform(0.05, 0.13), t.rng.uniform(0.012, 0.034)
        du, dv = ((t.u - cu + 0.5) % 1 - 0.5) / w, ((t.v - cv + 0.5) % 1 - 0.5) / h
        dark = np.maximum(dark, 1 - smooth(0.55, 1.0, np.sqrt(du ** 2 + dv ** 2) + 1.3 * rough))
    rgb = gray(c) * (1 + (paper - 0.5)[..., None] * np.array([0.10, 0.0, -0.14]))
    rgb = rgb * (1 - 0.86 * dark)[..., None]
    finish("T_BarkBirch", rgb, height - 0.6 * dark + 0.4 * dark * (rough + 0.5), 4.0)


def stone():
    t = Tile(1024, 23)
    base = t.fractal(5, 5, 6)
    grain = t.fractal(110, 110, 3)
    d1, _, who = t.cells(70, 70)
    speck = (who > 0.80) * (1 - smooth(0.2, 0.5, d1))
    pale = (who < 0.14) * (1 - smooth(0.2, 0.5, d1))
    a1, a2, _ = t.cells(3, 3, 0.95, (t.u + 0.10 * (base - 0.5)) % 1, (t.v + 0.1 * (t.fractal(4, 4, 4) - 0.5)) % 1)
    crack = (1 - smooth(0.0, 0.020, a2 - a1)) * smooth(0.45, 0.6, t.fractal(4, 4, 2))
    lichen = smooth(0.60, 0.68, t.fractal(7, 7, 5))
    c = 0.80 + 0.55 * (base - 0.5) + 0.35 * (grain - 0.5) - 0.13 * speck + 0.09 * pale
    rgb = gray(c * (1 - 0.6 * crack)) * (1 + (base - 0.5)[..., None] * np.array([0.12, 0.02, -0.12]))
    rgb = rgb * (1 - 0.55 * lichen[..., None]) + lichen[..., None] * 0.55 * np.array([0.98, 1.00, 0.80])
    finish("T_Stone", rgb, 0.9 * base + 0.35 * grain - 0.9 * crack + 0.12 * lichen, 5.5)


# ---------------------------------------------------------------- Canh la: dung hinh that roi chup thang
class Leaves:
    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def add(self, verts, faces, color):
        verts = np.asarray(verts, float)
        self.v.append(verts)
        self.f += [tuple(i + self.n for i in f) for f in faces]
        self.c.append(np.tile(np.asarray(color, float), (len(verts), 1)))
        self.n += len(verts)

    def needle(self, a, d, length, width, color, tip_light=1.25):
        """La kim: thoi dai ba mat."""
        d = d / np.linalg.norm(d)
        s = np.cross(d, [0.1, 0.2, 1.0]); s /= np.linalg.norm(s)
        u = np.cross(s, d)
        w = width / 2
        p = [a, a + d * length * 0.35 + s * w, a + d * length * 0.35 - s * w * 0.5 + u * w * 0.87, a + d * length * 0.35 - s * w * 0.5 - u * w * 0.87, a + d * length]
        self.v.append(np.array(p))
        self.f += [tuple(i + self.n for i in f) for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3))]
        c = np.asarray(color, float)
        self.c.append(np.stack([c * 0.75, c, c, c, c * tip_light]))
        self.n += 5

    def stick(self, a, b, r0, r1, color, sides=6):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a; d /= np.linalg.norm(d)
        s = np.cross(d, [0.1, 0.2, 1.0]); s /= np.linalg.norm(s)
        u = np.cross(s, d)
        t = np.arange(sides) * 2 * math.pi / sides
        ring = np.cos(t)[:, None] * s + np.sin(t)[:, None] * u
        self.add(np.concatenate([a + ring * r0, b + ring * r1]), [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)], color)


def spruce_branch(rng):
    """Canh van sam nhin tu tren: truc giua, canh phu hai ben, la kim moc quanh."""
    L = Leaves()
    twig = (0.16, 0.10, 0.06)

    def clothe(a, b, n, length, droop=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a; size = np.linalg.norm(d); d /= size
        L.stick(a, b, 0.0045, 0.0022, twig)
        s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s)
        up = np.cross(s, d)
        for k in range(int(n * size)):
            t = rng.random() * 1.02
            w = rng.uniform(-0.6, math.pi + 0.6)
            out = s * math.cos(w) + up * math.sin(w) * 0.8
            tone = np.array([0.055, 0.120, 0.045]) * rng.uniform(0.7, 1.45)
            if t > 0.82 and rng.random() < 0.7:
                tone = np.array([0.120, 0.210, 0.060]) * rng.uniform(0.8, 1.25)
            L.needle(a + d * size * t, d * rng.uniform(0.75, 1.25) + out, length * rng.uniform(0.75, 1.15), 0.0036, tone)
    tip = np.array([0, 0.97, 0])
    clothe([0, 0.0, 0], tip, 900, 0.032)
    L.stick([0, 0, -0.002], [0, 0.7, -0.002], 0.011, 0.004, twig)
    for k in range(17):
        y = 0.05 + 0.86 * (k / 16) ** 0.92
        for side in (-1, 1):
            reach = 0.46 * (1 - y) ** 0.62 * smooth(-0.05, 0.22, y) * rng.uniform(0.78, 1.10) + 0.03
            ang = math.radians(rng.uniform(40, 58))
            base = np.array([0, y + rng.uniform(-0.015, 0.015), 0])
            end = base + np.array([side * math.sin(ang), math.cos(ang), rng.uniform(-0.12, 0.05)]) * reach
            clothe(base, end, 780, 0.028)
            for m in range(int(reach / 0.075)):
                q = base + (end - base) * (0.25 + 0.7 * (m + rng.random()) / max(1, int(reach / 0.075)))
                s2 = rng.choice([-1, 1])
                a2 = math.atan2((end - base)[0], (end - base)[1]) + s2 * math.radians(rng.uniform(32, 50))
                l2 = reach * rng.uniform(0.22, 0.40)
                clothe(q, q + np.array([math.sin(a2), math.cos(a2), rng.uniform(-0.2, 0.1)]) * l2, 780, 0.024)
    return L


def pine_cluster(rng):
    """Dau canh thong: nhieu chum la kim dai xoe ra."""
    L = Leaves()
    shoots = [((0, 0.0, 0), (0.0, 0.55, 0))]
    for k in range(9):
        y = 0.12 + 0.42 * k / 8
        side = -1 if k % 2 else 1
        a = math.radians(rng.uniform(28, 66)) * side
        l = rng.uniform(0.20, 0.36)
        shoots.append(((0, y, 0), (math.sin(a) * l, y + math.cos(a) * l, rng.uniform(-0.08, 0.08))))
    for a, b in shoots:
        a, b = np.array(a, float), np.array(b, float)
        L.stick(a, b, 0.0085, 0.0045, (0.22, 0.12, 0.06))
        d = (b - a) / np.linalg.norm(b - a)
        for k in range(330):
            t = 0.28 + 0.76 * rng.random()
            w = rng.uniform(0, 2 * math.pi)
            s = np.cross(d, [0.0, 0.0, 1.0]); s /= np.linalg.norm(s)
            out = s * math.cos(w) + np.cross(s, d) * math.sin(w)
            tone = np.array([0.085, 0.150, 0.065]) * rng.uniform(0.70, 1.45)
            if rng.random() < 0.05:
                tone = np.array([0.28, 0.20, 0.07])
            L.needle(a + (b - a) * t, d * rng.uniform(0.6, 1.6) + out, rng.uniform(0.11, 0.17), 0.0042, tone, 1.15)
    return L


def birch_twig(rng):
    """Nhanh bach duong ru, la hinh thoi rang cua."""
    L = Leaves()
    bark_ = (0.13, 0.08, 0.055)

    def leaf(p, d, size):
        d = d / np.linalg.norm(d)
        s = np.array([d[1], -d[0], rng.uniform(-0.5, 0.5)]); s /= np.linalg.norm(s)
        n = np.cross(s, d)
        tone = np.array([0.150, 0.235, 0.050]) * rng.uniform(0.72, 1.30)
        if rng.random() < 0.05:
            tone = np.array([0.42, 0.32, 0.05]) * rng.uniform(0.8, 1.1)
        stalk = p + d * size * 0.28
        L.stick(p, stalk, 0.0016, 0.0013, tone * 0.9, 4)
        m = 11
        fold = rng.uniform(0.10, 0.45)
        mid, left, right = [], [], []
        for k in range(m + 1):
            t = k / m
            w = 0.46 * size * (math.sin(math.pi * min(1, t ** 0.62)) ** 0.85) * (1 - 0.25 * t)
            w *= 1 + (0.10 if k % 2 else -0.06)
            c = stalk + d * size * t - n * size * 0.16 * t * t
            mid.append(c); left.append(c + s * w + n * w * fold); right.append(c - s * w + n * w * fold)
        v = np.array(mid + left + right)
        i = m + 1
        f = []
        for k in range(m):
            f += [(k, k + 1, i + k + 1, i + k), (k + 1, k, 2 * i + k, 2 * i + k + 1)]
        col = np.tile(tone, (len(v), 1))
        col[:i] *= 1.45
        L.v.append(v); L.c.append(col); L.f += [tuple(q + L.n for q in g) for g in f]; L.n += len(v)

    def spray(a, b, count, size):
        a, b = np.array(a, float), np.array(b, float)
        L.stick(a, b, 0.0034, 0.0014, bark_)
        d = (b - a) / np.linalg.norm(b - a)
        for k in range(count):
            t = (k + rng.uniform(0.2, 0.8)) / count
            side = 1 if k % 2 else -1
            out = np.array([d[1] * side, -d[0] * side, 0]) * rng.uniform(0.6, 1.3) + d * rng.uniform(0.3, 1.0) + np.array([0, 0, rng.uniform(-0.3, 0.3)])
            leaf(a + (b - a) * t, out, size * rng.uniform(0.72, 1.15))
    spray((0, 0, 0), (0.02, 0.93, 0), 17, 0.056)
    for k in range(11):
        y = 0.05 + 0.74 * k / 10
        side = -1 if k % 2 else 1
        a = math.radians(rng.uniform(26, 56)) * side
        l = rng.uniform(0.30, 0.52) * (1 - 0.40 * y)
        spray((0.02 * y, y, 0.01 * side), (math.sin(a) * l, y + math.cos(a) * l, rng.uniform(-0.06, 0.06)), 9, 0.054)
    return L


def fern(rng):
    L = Leaves()
    L.stick([0, 0, 0], [0, 0.96, 0], 0.009, 0.002, (0.20, 0.16, 0.06))
    n = 18
    for k in range(n):
        y = 0.10 + 0.85 * k / n
        for side in (-1, 1):
            reach = 0.36 * min(1, (y / 0.24) ** 0.8) * max(0, 1 - ((y - 0.22) / 0.78 if y > 0.22 else 0)) ** 0.8 + 0.012
            tone = np.array([0.105, 0.205, 0.045]) * rng.uniform(0.80, 1.22)
            d = np.array([side * math.cos(0.42), math.sin(0.42), 0.0])
            m = max(4, int(reach / 0.020))
            for j in range(m):  # la chet nho
                t = (j + 0.5) / m
                p = np.array([0, y, 0]) + d * reach * t
                l = 0.024 * (1 - t) ** 0.6 + 0.005
                for s2 in (-1, 1):
                    e = np.array([-d[1], d[0], 0]) * s2 * side + d * 0.45
                    e /= np.linalg.norm(e)
                    w = d * 0.0088
                    L.add([p - w, p + e * l * 0.55 - w * 0.9 + [0, 0, 0.004], p + e * l, p + e * l * 0.55 + w * 0.9 + [0, 0, 0.004], p + w],
                          [(0, 1, 2, 3, 4)], tone * rng.uniform(0.88, 1.12) * (0.85 + 0.3 * t))
    return L


def photograph(builder, seed, size):
    """Chup vuong goc: tra ve mau, normal, alpha."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    L = builder(random.Random(seed))
    v, c = np.concatenate(L.v), np.concatenate(L.c)
    mesh = bpy.data.meshes.new("leaf")
    mesh.from_pydata(v.tolist(), [], L.f)
    attr = mesh.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype("f4").ravel())
    obj = bpy.data.objects.new("leaf", mesh)
    scene.collection.objects.link(obj)
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale = "ORTHO", 1.0
    cobj = bpy.data.objects.new("cam", cam)
    cobj.location = (0, 0.5, 2)
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.cycles.filter_width = 1.1
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"
    scene.render.image_settings.color_mode = "RGBA"
    results = []
    for mode in ("color", "normal"):
        mat = bpy.data.materials.new(mode)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        out, emit = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
        links.new(emit.outputs[0], out.inputs[0])
        if mode == "color":  # mau x do khuat giua cac la
            a, ao, mul = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeAmbientOcclusion"), nodes.new("ShaderNodeMix")
            a.attribute_name = "c"
            ao.inputs["Distance"].default_value = 0.05
            mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
            mul.inputs[0].default_value = 0.75
            links.new(a.outputs["Color"], mul.inputs[6])
            links.new(ao.outputs["Color"], mul.inputs[7])
            links.new(mul.outputs[2], emit.inputs[0])
        else:
            geo, dot, sign = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeVectorMath")
            dot.operation, sign.operation = "MULTIPLY_ADD", "MULTIPLY"
            links.new(geo.outputs["Normal"], dot.inputs[0])
            dot.inputs[1].default_value = dot.inputs[2].default_value = (0.5, 0.5, 0.5)
            links.new(dot.outputs[0], emit.inputs[0])
        mesh.materials.clear()
        mesh.materials.append(mat)
        path = os.path.join(OUT, "_tmp.exr")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(size * size * 4, "f4")
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        results.append(px.reshape(size, size, 4)[::-1])
    os.remove(path)
    color, normal = results
    alpha = color[..., 3]
    # Lan mau ra ngoai mep la de khong bi vien den khi anh thu nho.
    def bleed(rgb, a):
        out = rgb / np.maximum(a, 1e-4)[..., None]
        known = a > 0.05
        out[~known] = 0
        w = known.astype("f4")
        acc, wacc = out * w[..., None], w
        for _ in range(9):
            for ax in (0, 1):
                acc = acc + np.roll(acc, 1, ax) + np.roll(acc, -1, ax)
                wacc = wacc + np.roll(wacc, 1, ax) + np.roll(wacc, -1, ax)
        fill = np.where(wacc[..., None] > 0, acc / np.maximum(wacc, 1e-6)[..., None], out[known].mean(0))
        return np.where(known[..., None], out, fill)
    rgb = np.clip(bleed(color[..., :3], alpha), 0, 1)
    srgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.maximum(rgb, 1e-6) ** (1 / 2.4) - 0.055)
    nrm = np.clip(bleed(normal[..., :3], alpha), 0, 1)
    print("LUCENT chup", builder.__name__, len(L.f), "mat", flush=True)
    return srgb, nrm, alpha


def main():
    wood("T_Log", 3, False)
    wood("T_WoodOld", 8, True)
    end_grain()
    bark("T_BarkSpruce", 11, 17, 11, 5.0, 0.8)
    bark("T_BarkPine", 12, 9, 4, 6.5, 0.9)
    birch_bark()
    stone()
    size = 1024
    tiles = [photograph(b, s, size) for b, s in ((spruce_branch, 1), (pine_cluster, 2), (birch_twig, 3), (fern, 4))]
    col, nrm, alpha = (np.concatenate([np.concatenate([tiles[0][k], tiles[1][k]], 1), np.concatenate([tiles[2][k], tiles[3][k]], 1)], 0) for k in range(3))
    save("T_Foliage", col, alpha)
    save("T_Foliage_N", nrm)
    print("LUCENT_TEXTURES_OK", OUT)


if __name__ == "__main__":
    main()
