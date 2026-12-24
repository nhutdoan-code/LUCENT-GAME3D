"""Dung nha khung go, hang rao, cay to va rung xa cho khu vuon, xuat .lmesh cho Unity.

blender --background --python build_environment.py -- THU_MUC_RA

Toa do Unity (met, Y huong len, he truc tay trai). Nha va hang rao ghi san vi tri trong vuon.
Kenh alpha cua mau: do thoang (AO). Voi cay, alpha = 255 danh rieng cho than va canh, la luon nho hon.
"""
import math
import os
import random
import struct
import sys

import numpy as np


class Builder:
    def __init__(self):
        self.P, self.N, self.C, self.F, self.count = [], [], [], [], 0

    def add(self, p, n, c, f):
        p = np.asarray(p, float).reshape(-1, 3)
        self.P.append(p)
        self.N.append(np.broadcast_to(np.asarray(n, float), p.shape))
        c = np.asarray(c, float).reshape(-1, np.asarray(c).shape[-1])
        if c.shape[1] == 3:
            c = np.concatenate([c, np.full((len(c), 1), 255.0)], 1)
        self.C.append(np.broadcast_to(c, (len(p), 4)))
        self.F.append(np.asarray(f, int).reshape(-1, 3) + self.count)
        self.count += len(p)

    def quad_grid(self, origin, u, v, nu, nv, normal, color):
        """Tam phang chia o; color la ham (diem Nx3, s, t) -> mau."""
        s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
        p = np.asarray(origin) + s[..., None] * np.asarray(u) + t[..., None] * np.asarray(v)
        i = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        f = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        if np.dot(np.cross(u, v), normal) < 0:
            f = f[:, [0, 2, 1]]
        n = np.asarray(normal, float) / np.linalg.norm(normal)
        self.add(p, n, color(p.reshape(-1, 3), s.ravel(), t.ravel()), f)

    def box(self, center, size, color, R=None, along=0, cuts=1):
        """Hop; chia nho theo truc along de mau thay doi doc than go."""
        R = np.eye(3) if R is None else R
        half = np.asarray(size, float) / 2
        for axis in range(3):
            for sign in (-1, 1):
                a, b = [k for k in range(3) if k != axis]
                o = np.zeros(3); o[axis] = sign * half[axis]; o[a] = -half[a]; o[b] = -half[b]
                u = np.zeros(3); u[a] = 2 * half[a]
                v = np.zeros(3); v[b] = 2 * half[b]
                n = np.zeros(3); n[axis] = sign
                nu, nv = (cuts if a == along else 1), (cuts if b == along else 1)
                self.quad_grid(np.asarray(center) + R @ o, R @ u, R @ v, nu, nv, R @ n, lambda p, s, t: color(p))

    def write(self, path):
        P, N, C, F = (np.concatenate(x) for x in (self.P, self.N, self.C, self.F))
        with open(path, "wb") as f:
            f.write(b"LMSH" + struct.pack("<iii", 1, len(P), F.size))
            f.write(P.astype("<f4").tobytes() + N.astype("<f4").tobytes())
            f.write(np.clip(C + 0.5, 0, 255).astype("u1").tobytes() + F.astype("<i4").tobytes())
        print("LUCENT %-24s %7d tam giac" % (os.path.basename(path), len(F)))


def rot(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def flat_color(rng, base, spread=0.10, low_dirt=None):
    base = np.asarray(base, float) * rng.uniform(1 - spread, 1 + spread)

    def f(p):
        c = base * (1 + 0.05 * np.sin(p @ np.array([31.0, 17.0, 23.0])))[:, None]
        if low_dirt is not None:
            k = np.clip(1 - (p[:, 1] - low_dirt[0]) / low_dirt[1], 0, 1)[:, None] * 0.45
            c = c * (1 - k) + np.array([92, 84, 58]) * k
        return c
    return f


# ---------------------------------------------------------------- Nha
HX, HZ = 3.0, 2.5            # nua chieu ngang, nua chieu sau
BASE, WALL = 0.48, 2.80      # chan da, dinh tuong
CENTER = np.array([-2.0, 0.0, -10.5])


def house():
    rng = random.Random(7)
    b, glass = Builder(), Builder()
    timber = lambda: flat_color(rng, (86, 64, 48), 0.12)

    def plaster(p, s, t):
        c = np.tile(np.array([222.0, 212.0, 190.0]), (len(p), 1))
        c *= (0.965 + 0.035 * np.sin(p[:, 0] * 3.1 + p[:, 2] * 2.3 + 1.7 * np.sin(p[:, 1] * 2.9)))[:, None]
        under = np.clip((p[:, 1] - 2.35) / 0.5, 0, 1) * (p[:, 1] < 2.95)
        low = np.clip(1 - (p[:, 1] - BASE) / 0.5, 0, 1)
        return c * (1 - 0.16 * under - 0.14 * low)[:, None]

    # Bon mat tuong: goc, huong ngang, phap tuyen, chieu dai
    sides = [
        (np.array([-HX, 0, HZ]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), 2 * HX),
        (np.array([HX, 0, -HZ]), np.array([-1.0, 0, 0]), np.array([0, 0, -1.0]), 2 * HX),
        (np.array([HX, 0, HZ]), np.array([0, 0, -1.0]), np.array([1.0, 0, 0]), 2 * HZ),
        (np.array([-HX, 0, -HZ]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0]), 2 * HZ),
    ]

    def beam(o, u, n, x0, y0, x1, y1, width, out=0.035):
        """Thanh go op len mat tuong tu (x0, y0) toi (x1, y1)."""
        a, c = o + u * x0 + np.array([0, y0, 0]), o + u * x1 + np.array([0, y1, 0])
        d = c - a
        length = np.linalg.norm(d)
        d = d / length
        R = np.stack([d, np.cross(n, d), n], 1)
        j = rng.uniform(-0.6, 0.6)
        R = rot(n, j) @ R
        b.box((a + c) / 2 + n * (out - 0.05), (length, width * rng.uniform(0.92, 1.08), 0.10), timber(), R, along=0, cuts=max(2, int(length * 4)))

    def window(o, u, n, x, y, w, h, shutters):
        c = o + u * x + np.array([0, y, 0])
        glass.quad_grid(c - u * w / 2 - np.array([0, h / 2, 0]) + n * 0.02, u * w, np.array([0, h, 0]), 1, 1, n,
                        lambda p, s, t: np.stack([60 + 0 * s, 66 + 0 * s, 72 + 0 * s], 1))
        R = np.stack([u, np.array([0, 1.0, 0]), n], 1)
        frame = lambda: flat_color(rng, (196, 186, 164), 0.05)
        for dx in (-w / 2, 0, w / 2):
            b.box(c + u * dx + n * 0.045, (0.055 if dx else 0.035, h + 0.05, 0.06), frame(), R)
        for dy in (-h / 2, h * 0.12, h / 2):
            b.box(c + np.array([0, dy, 0]) + n * 0.045, (w + 0.05, 0.055 if abs(dy) > 0.2 else 0.035, 0.06), frame(), R)
        b.box(c - np.array([0, h / 2 + 0.06, 0]) + n * 0.08, (w + 0.24, 0.06, 0.20), timber(), R)
        if shutters:
            for sign in (-1, 1):
                sw = w * 0.52
                m = c + u * sign * (w / 2 + sw / 2 + 0.06) + n * 0.075
                for k in range(4):
                    b.box(m + u * (k - 1.5) * sw / 4, (sw / 4 - 0.008, h + 0.04, 0.03), flat_color(rng, (84, 104, 86), 0.08), R, along=1, cuts=4)
                for dy in (-h * 0.32, h * 0.32):
                    b.box(m + np.array([0, dy, 0]) + n * 0.022, (sw * 0.94, 0.07, 0.022), flat_color(rng, (74, 94, 78), 0.06), R)

    for index, (o, u, n, length) in enumerate(sides):
        b.quad_grid(o + np.array([0, BASE - 0.05, 0]), u * length, np.array([0, WALL - BASE + 0.05, 0]), int(length * 4), 10, n, plaster)

        # Chan nha bang da xep tung hang
        y = 0.0
        while y < BASE - 0.02:
            h = 0.16
            x = -0.07
            while x < length + 0.05:
                w = min(rng.uniform(0.22, 0.46), length + 0.07 - x)
                if w > 0.05:
                    tone = rng.choice([(140, 134, 122), (124, 118, 108), (150, 138, 118), (112, 110, 104)])
                    b.box(o + u * (x + w / 2) + np.array([0, y + h / 2, 0]) + n * rng.uniform(0.00, 0.03),
                          (w - 0.014, h - 0.014, 0.16), flat_color(rng, tone, 0.10, (0.0, 0.30)), np.stack([u, np.array([0, 1.0, 0]), n], 1))
                x += w
            y += h

        # Khung go
        beam(o, u, n, -0.03, BASE + 0.07, length + 0.03, BASE + 0.07, 0.17)
        beam(o, u, n, -0.03, WALL - 0.08, length + 0.03, WALL - 0.08, 0.18)
        front = index == 0
        posts = [0.08, 1.95, 2.42, 3.58, 4.05, length - 0.08] if front else ([0.08, 1.5, 3.0, 4.5, length - 0.08] if index == 1 else [0.08, 1.25, 2.5, 3.75, length - 0.08])
        for x in posts:
            beam(o, u, n, x, BASE + 0.12, x, WALL - 0.14, 0.16)
        if front:
            for x0, x1 in ((0.16, 1.87), (4.13, length - 0.16)):
                beam(o, u, n, x0, 1.02, x1, 1.02, 0.12)
            window(o, u, n, 1.02, 1.62, 0.72, 0.92, True)
            window(o, u, n, length - 1.02, 1.62, 0.72, 0.92, True)
        else:
            mid = 1.62
            for x0, x1 in zip(posts[:-1], posts[1:]):
                beam(o, u, n, x0 + 0.08, mid, x1 - 0.08, mid, 0.12)
            beam(o, u, n, posts[0] + 0.1, BASE + 0.16, posts[1] - 0.08, mid - 0.06, 0.12)
            beam(o, u, n, posts[-1] - 0.1, BASE + 0.16, posts[-2] + 0.08, mid - 0.06, 0.12)
            beam(o, u, n, posts[1] + 0.08, mid + 0.06, posts[0] + 0.1, WALL - 0.2, 0.12)
            beam(o, u, n, posts[-2] - 0.08, mid + 0.06, posts[-1] - 0.1, WALL - 0.2, 0.12)

    # Hai dau hoi
    for sign in (-1, 1):
        x = sign * HX
        n = np.array([sign, 0.0, 0.0])
        rows = 12
        for k in range(rows):
            y0, y1 = k / rows * HZ, (k + 1) / rows * HZ
            w0, w1 = HZ - y0, HZ - y1
            p = np.array([[x, WALL + y0, -w0], [x, WALL + y0, w0], [x, WALL + y1, w1], [x, WALL + y1, -w1]])
            f = [(0, 1, 2), (0, 2, 3)] if sign < 0 else [(0, 2, 1), (0, 3, 2)]
            if np.dot(np.cross(p[f[0][1]] - p[f[0][0]], p[f[0][2]] - p[f[0][0]]), n) < 0:
                f = [(i, l, j) for i, j, l in f]
            b.add(p, n, plaster(p, None, None), f)
        o, u = np.array([x, 0, HZ * -sign * -1.0]), np.array([0, 0, -1.0 * sign])
        o = np.array([x, 0, sign * HZ])
        beam(o, u, n, HZ, WALL, HZ, WALL + HZ - 0.1, 0.15)
        beam(o, u, n, 1.15, WALL + 1.05, 2 * HZ - 1.15, WALL + 1.05, 0.13)
        for x0, x1 in ((1.45, 1.45), (2 * HZ - 1.45, 2 * HZ - 1.45)):
            beam(o, u, n, x0, WALL, x1, WALL + 1.0, 0.13)
        window(o, u, n, HZ - 0.0, WALL + 0.52, 0.44, 0.56, False)

    # Mai ngoi: tung vien ngoi duoi tron, xep so le
    over, slope = 0.42, math.radians(45)
    length = (HZ + over) / math.cos(slope)
    ridge = WALL + HZ + 0.10
    x_half = HX + 0.40
    for side in (-1, 1):
        down = np.array([0, -math.sin(slope), side * math.cos(slope)])
        normal = np.array([0, math.cos(slope), side * math.sin(slope)])
        across = np.array([1.0, 0, 0])
        top = np.array([0, ridge, 0])
        b.box(top + down * length / 2 - normal * 0.07, (2 * x_half - 0.05, length, 0.06), flat_color(rng, (72, 54, 42)), np.stack([across, down, normal], 1))
        exposed, width = 0.165, 0.178
        rows = int(length / exposed)
        columns = int(2 * x_half / width)
        for r in range(rows + 1):
            for c in range(columns + 1):
                x = -x_half + (c + (0.5 if r % 2 else 0.0)) * width
                if x > x_half:
                    continue
                w = width * 0.485
                tail = min(r * exposed + 0.20, length + 0.05)
                head = tail - 0.30 if r else 0.0
                lift = 0.020 + rng.uniform(0, 0.007)
                tone = np.array(rng.choice([(150, 84, 62), (138, 74, 56), (160, 96, 70), (124, 70, 56), (142, 90, 72)]), float)
                tone *= rng.uniform(0.88, 1.10)
                if rng.random() < 0.10:
                    tone = tone * 0.6 + np.array([96, 100, 66]) * 0.4  # reu
                outline = [(-w, head), (w, head), (w, tail - 0.055), (w * 0.62, tail - 0.012), (0, tail), (-w * 0.62, tail - 0.012), (-w, tail - 0.055)]
                sk = rng.uniform(-0.004, 0.004)
                upper = np.array([top + across * (x + a + sk * (d - head) * 10) + down * d + normal * (0.002 + lift * (d - head) / 0.30) for a, d in outline])
                f = [(0, i, i + 1) for i in range(1, 6)]
                if np.dot(np.cross(upper[1] - upper[0], upper[2] - upper[0]), normal) < 0:
                    f = [(i, k, j) for i, j, k in f]
                b.add(upper, normal, np.tile(tone, (7, 1)), f)
                for i in range(2, 6):  # mep duoi day 14 mm
                    e = upper[[i, i + 1]]
                    q = np.concatenate([e, e[::-1] - normal * 0.016])
                    n = down
                    g = [(0, 1, 2), (0, 2, 3)]
                    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
                        g = [(0, 2, 1), (0, 3, 2)]
                    b.add(q, n, np.tile(tone * 0.72, (4, 1)), g)
        # Van dien hai dau hoi
        for sx in (-1, 1):
            b.box(top + across * sx * (x_half + 0.01) + down * length / 2 - normal * 0.05, (0.045, length + 0.06, 0.20), timber(), np.stack([across, down, normal], 1), along=1, cuts=10)
    # Ngoi noc
    n_ridge = int(2 * x_half / 0.30)
    for k in range(n_ridge + 1):
        x0 = -x_half + k * 0.30
        a = np.linspace(-1.25, 1.25, 7)
        tone = np.array([140, 78, 58]) * rng.uniform(0.86, 1.10)
        ring = lambda x, r: np.stack([np.full(7, x), ridge - 0.045 + np.cos(a) * r, np.sin(a) * r], 1)
        p = np.concatenate([ring(x0, 0.115), ring(min(x0 + 0.34, x_half + 0.06), 0.098)])
        nn = np.concatenate([np.stack([0 * a, np.cos(a), np.sin(a)], 1)] * 2)
        f = []
        for i in range(6):
            f += [(i, i + 1, i + 8), (i, i + 8, i + 7)]
        if np.dot(np.cross(p[1] - p[0], p[8] - p[0]), nn[0]) < 0:
            f = [(i, k2, j) for i, j, k2 in f]
        b.add(p, nn, np.tile(tone, (14, 1)), f)

    # Ong khoi gach
    y = 3.6
    while y < 6.05:
        for (ux, uz, w) in ((1, 0, 0.62), (0, 1, 0.62)):
            for s2 in (-1, 1):
                x, shift = -0.31, (0.08 if int(round((y - 3.6) / 0.085)) % 2 else 0.0)
                x -= shift
                while x < 0.31:
                    x1 = min(x + 0.20, 0.31)
                    xs = max(x, -0.31)
                    if x1 - xs > 0.03:
                        c = np.array([1.9, y + 0.0425, -0.9]) + np.array([ux, 0, uz]) * (xs + x1) / 2 + np.array([uz, 0, ux]) * s2 * 0.27
                        size = (x1 - xs - 0.010, 0.074, 0.09) if ux else (0.09, 0.074, x1 - xs - 0.010)
                        b.box(c, size, flat_color(rng, rng.choice([(150, 92, 72), (134, 80, 64), (160, 106, 84)]), 0.10))
                    x += 0.20
        y += 0.085
    b.box((1.9, 4.85, -0.9), (0.58, 2.5, 0.58), flat_color(rng, (170, 160, 142)))
    b.box((1.9, 6.09, -0.9), (0.78, 0.09, 0.78), flat_color(rng, (134, 128, 118)))
    b.box((1.9, 6.17, -0.9), (0.34, 0.12, 0.34), flat_color(rng, (60, 50, 44)))

    # Cua go van dung va bac da
    for k in range(6):
        b.box((-0.44 + 0.176 * k, 1.36, HZ + 0.015), (0.170, 1.86, 0.05), flat_color(rng, (116, 82, 54), 0.10), None, along=1, cuts=10)
    for y in (0.86, 1.86):
        b.box((-0.10, y, HZ + 0.046), (0.72, 0.045, 0.012), flat_color(rng, (48, 46, 46)))
    b.box((0.40, 1.34, HZ + 0.075), (0.035, 0.15, 0.05), flat_color(rng, (52, 48, 44)))
    b.box((0, 2.36, HZ + 0.03), (1.34, 0.15, 0.13), timber(), None, along=0, cuts=6)
    b.box((0, 0.36, HZ + 0.20), (1.25, 0.17, 0.44), flat_color(rng, (142, 136, 124)))
    b.box((0, 0.13, HZ + 0.42), (1.60, 0.27, 0.80), flat_color(rng, (134, 128, 116), 0.05, (0.0, 0.2)))

    for x in (b, glass):
        x.P = [p + CENTER for p in x.P]
    return b, glass


# ---------------------------------------------------------------- Hang rao
def log(b, rng, start, end, r0, r1, sides, rings, tone, wobble, cap=True):
    start, end = np.asarray(start, float), np.asarray(end, float)
    d = end - start
    length = np.linalg.norm(d)
    d /= length
    side = np.cross(d, [0, 1.0, 0] if abs(d[1]) < 0.9 else [1.0, 0, 0])
    side /= np.linalg.norm(side)
    up = np.cross(side, d)
    phase = [rng.uniform(0, 6.28) for _ in range(6)]
    t = np.linspace(0, 1, rings)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    T, A = np.meshgrid(t, a, indexing="ij")
    bx = wobble * (np.sin(T * 3.3 + phase[0]) - math.sin(phase[0]) * (1 - T) - math.sin(3.3 + phase[0]) * T)
    by = wobble * (np.sin(T * 4.1 + phase[1]) - math.sin(phase[1]) * (1 - T) - math.sin(4.1 + phase[1]) * T)
    R = (r0 + (r1 - r0) * T) * (1 + 0.10 * np.cos(A * 2 + phase[2]) + 0.06 * np.cos(A * 3 + phase[3] + T * 2) + 0.04 * np.cos(A * 7 + phase[4]))
    radial = np.cos(A)[..., None] * side + np.sin(A)[..., None] * up
    p = start + (T * length)[..., None] * d + bx[..., None] * side + by[..., None] * up + R[..., None] * radial
    streak = 0.90 + 0.14 * np.cos(A * 7 + phase[4]) + 0.05 * np.sin(T * 23 + A * 3 + phase[5])
    col = np.asarray(tone, float) * streak[..., None]
    moss = np.clip(1 - p[..., 1] / 0.22, 0, 1)[..., None] * 0.55
    col = col * (1 - moss) + np.array([84, 88, 54]) * moss
    i = np.arange(rings * (sides + 1)).reshape(rings, sides + 1)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    P = p.reshape(-1, 3)
    if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), radial.reshape(-1, 3)[f[0][0]]) < 0:
        f = f[:, [0, 2, 1]]
    b.add(P, radial.reshape(-1, 3), col, f)
    if cap:
        for end_index, n in ((0, -d), (rings - 1, d)):
            ring = p[end_index, :-1]
            pts = np.concatenate([ring.mean(0, keepdims=True) + n * r1 * 0.18, ring])
            g = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
            if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), n) < 0:
                g = [(x, z, y) for x, y, z in g]
            b.add(pts, n, np.tile(np.asarray(tone, float) * 1.18, (len(pts), 1)), g)


def fence():
    rng = random.Random(21)
    b = Builder()
    tones = [(134, 116, 94), (122, 108, 92), (146, 126, 100), (112, 100, 86)]
    runs = [((-9, -8), (-9, 10)), ((9, -8), (9, 10)), ((-9, 10), (-3, 10)), ((-1, 10), (9, 10)), ((-9, -8), (-5.15, -8)), ((1.15, -8), (9, -8))]
    done = set()
    for (x0, z0), (x1, z1) in runs:
        spans = max(1, round(math.hypot(x1 - x0, z1 - z0) / 2))
        pts = [(x0 + (x1 - x0) * k / spans, z0 + (z1 - z0) * k / spans) for k in range(spans + 1)]
        for x, z in pts:
            key = (round(x, 1), round(z, 1))
            if key in done:
                continue
            done.add(key)
            gate = z == 10 and x in (-3, -1)
            h = 1.32 if gate else rng.uniform(1.0, 1.12)
            r = 0.085 if gate else rng.uniform(0.058, 0.070)
            log(b, rng, (x, -0.15, z), (x + rng.uniform(-0.035, 0.035), h, z + rng.uniform(-0.035, 0.035)), r * 1.08, r * 0.9, 12, 9, rng.choice(tones), 0.010)
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            dx, dz = (bx - ax) / 2 * 0.07, (bz - az) / 2 * 0.07
            for y in (0.45, 0.82):
                log(b, rng, (ax - dx, y + rng.uniform(-0.035, 0.035), az - dz), (bx + dx, y + rng.uniform(-0.035, 0.035), bz + dz),
                    rng.uniform(0.036, 0.046), rng.uniform(0.032, 0.042), 9, 12, rng.choice(tones), 0.030)
    return b


# ---------------------------------------------------------------- Cay to
def tree(seed, height, trunk_part, spread, limbs, leaf_size, leaves_per_twig, scatter, green, bark):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    b = Builder()
    twigs = []

    def unit(v):
        return v / max(np.linalg.norm(v), 1e-9)

    def grow(pos, direction, length, radius, level):
        steps = (9, 7, 5, 3)[level]
        sides = (12, 8, 5, 4)[level]
        points, radii, dirs = [pos], [radius], [direction]
        for k in range(steps):
            jitter = np.array([rng.gauss(0, 1) for _ in range(3)]) * (0.07, 0.13, 0.17, 0.2)[level]
            direction = unit(direction + jitter + np.array([0, (0.10, 0.10, 0.05, 0.0)[level], 0]))
            pos = pos + direction * length / steps
            points.append(pos)
            dirs.append(direction)
            radii.append(radius * (1 - (0.90 if level == 0 else 0.78) * (k + 1) / steps))
        a = np.linspace(0, 2 * math.pi, sides + 1)
        rings, normals_, cols = [], [], []
        side = unit(np.cross(dirs[0], [0.31, 0.2, 0.93]))
        for k, (p, r, d) in enumerate(zip(points, radii, dirs)):
            side = unit(side - d * np.dot(side, d))
            up = np.cross(d, side)
            flare = 1 + (0.9 * math.exp(-p[1] / (0.05 * height)) if level == 0 else 0)
            rough = 1 + (0.09 * np.cos(a * 5 + k) if level == 0 else 0)
            n = np.cos(a)[:, None] * side + np.sin(a)[:, None] * up
            rings.append(p + n * (r * flare * rough)[:, None] if level == 0 else p + n * r)
            normals_.append(n)
            cols.append(np.asarray(bark, float) * (0.88 + 0.16 * np.cos(a * 5 + k * 0.8))[:, None])
        i = np.arange((steps + 1) * (sides + 1)).reshape(steps + 1, sides + 1)
        q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        P, N = np.concatenate(rings), np.concatenate(normals_)
        if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), N[f[0][0]]) < 0:
            f = f[:, [0, 2, 1]]
        b.add(P, N, np.concatenate(cols), f)

        if level == 3:
            twigs.append(np.array(points))
            return
        children = (limbs, 6, 5)[level]
        for c in range(children):
            t = (trunk_part + (1 - trunk_part) * (c + rng.uniform(0.2, 0.8)) / children) if level == 0 else rng.uniform(0.30, 1.0)
            k = min(int(t * steps), steps - 1)
            w = t * steps - k
            start = points[k] * (1 - w) + points[k + 1] * w
            d = dirs[k + 1]
            around = c * 2.39996 + rng.uniform(-0.5, 0.5)
            s = unit(np.cross(d, [0.31, 0.2, 0.93]))
            out = math.cos(around) * s + math.sin(around) * np.cross(d, s)
            lean = math.radians(rng.uniform(42, 66) if level == 0 else rng.uniform(32, 62))
            nd = unit(d * math.cos(lean) + out * math.sin(lean))
            if level == 0:
                rel = (t - trunk_part) / (1 - trunk_part)
                l = height * spread * (1.0 - 0.62 * rel ** 1.4) * rng.uniform(0.85, 1.12)
            else:
                l = length * rng.uniform(0.42, 0.62) * (1.15 - 0.4 * t)
            grow(start, nd, l, max(radii[k] * (0.52, 0.55, 0.6)[level], 0.004), level + 1)

    trunk_length = height * 0.86
    grow(np.array([0, -0.05, 0.0]), np.array([0, 1.0, 0]), trunk_length, height * 0.025, 0)

    # La: moi la la mot hinh thoi gap nhe, moc quanh canh nho.
    T = np.array(twigs)
    n = len(T) * leaves_per_twig
    pick = nrng.integers(0, len(T), n)
    w = nrng.uniform(0.0, 1.05, n) * (T.shape[1] - 1)
    k = np.minimum(w.astype(int), T.shape[1] - 2)
    base = T[pick, k] + (T[pick, k + 1] - T[pick, k]) * (w - k)[:, None]
    base = base + nrng.normal(0, scatter, (n, 3))
    center = base.mean(0)
    extent = np.abs(base - center).max(0) + 1e-6
    rel = (base - center) / extent
    depth = np.clip(np.linalg.norm(rel, axis=1), 0, 1)

    axis = nrng.normal(0, 1, (n, 3)) + rel * 1.2 - np.array([0, 0.5, 0])
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    wide = np.cross(axis, nrng.normal(0, 1, (n, 3)))
    wide /= np.linalg.norm(wide, axis=1, keepdims=True)
    face = np.cross(axis, wide)
    size = leaf_size * nrng.uniform(0.7, 1.25, n)[:, None]
    p = np.stack([base, base + axis * size * 0.45 + wide * size * 0.33 + face * size * 0.08,
                  base + axis * size, base + axis * size * 0.45 - wide * size * 0.33 + face * size * 0.08], 1)
    # Phap tuyen huong ra khoi tan cay cho anh sang mem, khong lom dom.
    soft = rel + np.array([0, 0.35, 0]) + 0.35 * nrng.normal(0, 1, (n, 3))
    soft /= np.linalg.norm(soft, axis=1, keepdims=True)
    tone = np.asarray(green, float) * nrng.uniform(0.82, 1.18, (n, 1))
    tone = tone + np.array([20, 10, 0]) * (nrng.random((n, 1)) < 0.18) + np.array([8, 10, 2]) * np.clip(rel[:, 1:2], 0, 1)
    ao = 235 * (0.28 + 0.72 * np.clip(depth * 1.05, 0, 1) ** 1.5) * (0.86 + 0.14 * np.clip(rel[:, 1] + 0.6, 0, 1))
    col = np.concatenate([tone, ao[:, None]], 1)
    i = np.arange(n)[:, None] * 4
    f = np.concatenate([i + np.array([[0, 1, 2]]), i + np.array([[0, 2, 3]])])
    b.add(p.reshape(-1, 3), np.repeat(soft, 4, 0), np.repeat(col, 4, 0), f)
    return b


# ---------------------------------------------------------------- Rung tren doi xa
HILLS = [((-45, 90), (55, 16, 25)), ((50, 100), (65, 21, 25)), ((110, 5), (25, 14, 65)), ((-110, -5), (25, 15, 65)), ((0, -110), (80, 17, 25))]


def far_forest():
    rng = random.Random(5)
    nrng = np.random.default_rng(5)
    b = Builder()
    for (hx, hz), (rx, ry, rz) in HILLS:
        clumps = [(rng.uniform(-0.75, 0.75), rng.uniform(-0.75, 0.75), rng.uniform(0.14, 0.34)) for _ in range(16)]
        placed = 0
        while placed < 300:
            if rng.random() < 0.86:
                cx, cz, cr = rng.choice(clumps)
                u, w = cx + rng.gauss(0, cr * 0.5), cz + rng.gauss(0, cr * 0.5)
            else:
                u, w = rng.uniform(-0.95, 0.95), rng.uniform(-0.95, 0.95)
            if u * u + w * w > 0.9:
                continue
            x, z = hx + u * rx, hz + w * rz
            if math.hypot(x, z) < 58:
                continue
            y = ry * math.sqrt(1 - u * u - w * w)
            # Bo cay o suon khuat phia sau doi, nguoi choi khong bao gio thay.
            slope = np.array([u / rx, y / (ry * ry), w / rz])
            to_player = np.array([-x, 1.0 - y, -z])
            if np.dot(slope, to_player) / np.linalg.norm(slope) / np.linalg.norm(to_player) < -0.12:
                continue
            conifer = rng.random() < 0.35
            h = rng.uniform(4.6, 7.0) if conifer else rng.uniform(3.4, 5.4)
            r = h * (rng.uniform(0.17, 0.22) if conifer else rng.uniform(0.32, 0.42))
            # Moi cay la mot dam la to ban, nhin tu xa thanh tan cay mem chu khong thanh khoi goc canh.
            n = 80 if conifer else 105
            v = nrng.normal(0, 1, (n, 3))
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            if conifer:
                t = nrng.random(n) ** 1.3
                a = nrng.uniform(0, 6.2832, n)
                rad = (1 - t) * r * nrng.uniform(0.55, 1.0, n)
                base = np.stack([np.cos(a) * rad, 0.4 + t * (h - 0.4), np.sin(a) * rad], 1)
                out_dir = np.stack([np.cos(a), np.full(n, -0.55), np.sin(a)], 1)
                size = (0.45 + 1.15 * (1 - t)) * h * 0.095
                soft = np.stack([np.cos(a), np.full(n, 0.55), np.sin(a)], 1)
                tone = np.array([54, 78, 50]) * rng.uniform(0.85, 1.15)
                depth = 0.55 + 0.45 * t
            else:
                lobes = nrng.normal(0, 0.42, (5, 3))
                c = lobes[nrng.integers(0, 5, n)]
                q = c + v * nrng.uniform(0.28, 0.60, (n, 1))
                base = np.stack([q[:, 0] * r, h * (0.56 + 0.40 * np.clip(q[:, 1], -1, 1.0)), q[:, 2] * r], 1)
                out_dir = v + np.array([0, 0.1, 0])
                size = np.full(n, h * 0.115)
                soft = q + np.array([0, 0.45, 0])
                tone = np.array(rng.choice([(78, 102, 50), (88, 112, 54), (66, 92, 46), (98, 112, 58)]), float) * rng.uniform(0.88, 1.12)
                depth = np.clip(0.62 + 0.38 * q[:, 1], 0.35, 1)
            out_dir = out_dir / np.linalg.norm(out_dir, axis=1, keepdims=True)
            soft = soft / np.maximum(np.linalg.norm(soft, axis=1, keepdims=True), 1e-6)
            wide = np.cross(out_dir, nrng.normal(0, 1, (n, 3)))
            wide /= np.linalg.norm(wide, axis=1, keepdims=True)
            size = (size * nrng.uniform(0.7, 1.3, n))[:, None]
            quad = np.stack([base - out_dir * size * 0.5, base + wide * size * 0.42, base + out_dir * size * 0.7, base - wide * size * 0.42], 1)
            col = np.concatenate([tone * nrng.uniform(0.86, 1.14, (n, 1)), (235 * depth)[:, None]], 1)
            i = np.arange(n)[:, None] * 4
            faces = np.concatenate([i + np.array([[0, 1, 2]]), i + np.array([[0, 2, 3]])])
            b.add(quad.reshape(-1, 3) + np.array([x, y - 0.4, z]), np.repeat(soft, 4, 0), np.repeat(col, 4, 0), faces)
            placed += 1
    return b


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    save = lambda b, n: b.write(os.path.join(out, n + ".lmesh"))
    walls, glass = house()
    save(walls, "env_house")
    save(glass, "env_house_glass")
    save(fence(), "env_fence")
    save(tree(3, 4.6, 0.30, 0.44, 10, 0.082, 95, 0.13, (84, 116, 50), (112, 98, 82)), "env_tree_apple")
    save(tree(11, 8.0, 0.24, 0.36, 15, 0.150, 58, 0.24, (74, 104, 44), (104, 92, 78)), "env_tree_linden_1")
    save(tree(29, 8.0, 0.22, 0.38, 14, 0.150, 60, 0.24, (82, 110, 48), (98, 88, 76)), "env_tree_linden_2")
    save(far_forest(), "env_far_forest")
    print("LUCENT_ENVIRONMENT_OK", out)


if __name__ == "__main__":
    main()
