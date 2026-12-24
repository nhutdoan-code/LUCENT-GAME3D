"""Dung nha go tron, hang rao va rung Bac Au quanh vuon, xuat .lmesh cho Unity.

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


# ---------------------------------------------------------------- Nha go tron
# Nha chinh quay dau hoi ve phia vuon, mot canh thap ben trai, hien go phia truoc, ong khoi da cuoi ben phai.
FLOOR = 0.55
LOG_R, COURSE = 0.135, 0.245


def ico(level):
    phi = 1.6180340
    v = np.array([(-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0), (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi), (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1)], float)
    pts = [p / np.linalg.norm(p) for p in v]
    tri = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(level):
        mid, out = {}, []

        def m(a, c):
            key = (min(a, c), max(a, c))
            if key not in mid:
                q = pts[a] + pts[c]
                pts.append(q / np.linalg.norm(q))
                mid[key] = len(pts) - 1
            return mid[key]
        for a, c, d in tri:
            x, y, z = m(a, c), m(c, d), m(d, a)
            out += [(a, x, z), (c, y, x), (d, z, y), (x, y, z)]
        tri = out
    pts, tri = np.array(pts), np.array(tri)
    if np.dot(np.cross(pts[tri[0][1]] - pts[tri[0][0]], pts[tri[0][2]] - pts[tri[0][0]]), pts[tri[0][0]]) < 0:
        tri = tri[:, [0, 2, 1]]
    return pts, tri


ICO = [ico(k) for k in range(4)]


def boulder(b, rng, center, size, level, moss=0.0):
    """Hon da: khoi cau bi vat boi vai mat phang."""
    pts, tri = ICO[level]
    r = np.ones(len(pts))
    for _ in range(rng.randint(6, 10)):
        n = np.array([rng.gauss(0, 1) for _ in range(3)])
        n /= np.linalg.norm(n)
        along = pts @ n
        limit = rng.uniform(0.66, 0.92)
        hit = along * r > limit
        r[hit] = limit / along[hit]
    p = pts * r[:, None] * (1 + 0.05 * np.sin(pts @ np.array([5.1, 3.7, 6.3]) + rng.uniform(0, 6))[:, None])
    p = p * np.asarray(size) @ rot((0, 1.0, 0), rng.uniform(0, 360)).T if level > 1 else p * np.asarray(size)
    f = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, tri[:, k], f)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    tone = np.array(rng.choice([(142, 136, 124), (126, 121, 112), (158, 146, 124), (116, 110, 102), (150, 132, 114)]), float) * rng.uniform(0.88, 1.10)
    col = np.tile(tone, (len(p), 1)) * (0.92 + 0.16 * np.random.default_rng(rng.randint(0, 9999)).random((len(p), 1)))
    if moss:
        k = np.clip((n[:, 1:2] - 0.25) * 1.6, 0, 1) * moss
        col = col * (1 - k) + np.array([92, 108, 50]) * k
    b.add(p + np.asarray(center), n, col, tri)


def stone_face(b, rng, o, u, v, n, width, height, size):
    """Op da cuoi len mot mat phang."""
    rows = max(1, int(height / (size * 0.82)))
    for r in range(rows):
        x = rng.uniform(-0.3, 0.2) * size
        while x < width:
            w = size * rng.uniform(0.75, 1.45)
            h = size * rng.uniform(0.80, 1.10)
            c = np.asarray(o) + np.asarray(u) * min(x + w / 2, width) + np.asarray(v) * ((r + 0.5) * height / rows) + np.asarray(n) * rng.uniform(-0.01, 0.03)
            s = np.abs(np.asarray(u)) * w * 0.56 + np.abs(np.asarray(v)) * h * 0.56 + np.abs(np.asarray(n)) * 0.10
            boulder(b, rng, c, s, 1)
            x += w * 0.93


def shingles(b, rng, start, along, length, down, normal, slope, exposed=0.19):
    """Mai van go: tung tam xep so le."""
    R = np.stack([along, down, normal], 1)
    b.box(np.asarray(start) + along * length / 2 + down * slope / 2 - normal * 0.09, (length - 0.06, slope, 0.10), flat_color(rng, (70, 54, 42)), R)
    rows = int(slope / exposed) + 1
    for r in range(rows):
        x = -rng.uniform(0, 0.15)
        tail = min((r + 1) * exposed + 0.03, slope + 0.05)
        while x < length:
            w = rng.uniform(0.11, 0.21)
            x0, x1 = max(x, 0), min(x + w - 0.008, length)
            x += w
            if x1 - x0 < 0.03:
                continue
            end = tail + rng.uniform(-0.018, 0.018)
            head = max(end - exposed - 0.10, 0)
            lift = 0.030 + rng.uniform(0, 0.012)
            tone = np.array(rng.choice([(104, 86, 70), (92, 78, 66), (116, 96, 78), (86, 74, 64), (108, 98, 86)]), float) * rng.uniform(0.86, 1.12)
            if rng.random() < 0.16:
                tone = tone * 0.5 + np.array([88, 98, 52]) * 0.5
            at = lambda a, d, h: np.asarray(start) + along * a + down * d + normal * h
            p = np.array([at(x0, head, 0.004), at(x1, head, 0.004), at(x1, end, lift), at(x0, end, lift)])
            f = [(0, 1, 2), (0, 2, 3)]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), normal) < 0:
                f = [(0, 2, 1), (0, 3, 2)]
            b.add(p, normal, np.stack([tone, tone, tone * 0.92, tone * 0.92]), f)
            q = np.array([at(x0, end, lift), at(x1, end, lift), at(x1, end, lift - 0.022), at(x0, end, lift - 0.022)])
            f = [(0, 1, 2), (0, 2, 3)]
            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), down) < 0:
                f = [(0, 2, 1), (0, 3, 2)]
            b.add(q, down, np.tile(tone * 0.62, (4, 1)), f)


def house():
    rng = random.Random(7)
    b, glass = Builder(), Builder()
    UP = np.array([0, 1.0, 0])
    wood = [(168, 122, 76), (158, 112, 70), (176, 132, 86), (150, 106, 66), (162, 120, 80)]
    trim = lambda: flat_color(rng, (206, 196, 174), 0.05)
    dark = lambda: flat_color(rng, (98, 72, 50), 0.10)

    def round_log(a, c, r=LOG_R):
        length = np.linalg.norm(np.asarray(c) - np.asarray(a))
        log(b, rng, a, c, r * rng.uniform(0.97, 1.05), r * rng.uniform(0.95, 1.03), 10, max(3, int(length / 0.7) + 2), rng.choice(wood), 0.006)

    def wall(o, u, n, length, base, courses, offset, openings, over=0.34, taper=None):
        """Tuong go tron. openings: (x0, x1, y0, y1) tinh tu san. taper(y) -> (x trai, x phai) cho dau hoi."""
        o, u, n = np.asarray(o, float), np.asarray(u, float), np.asarray(n, float)
        for k in range(courses):
            y = base + offset + (k + 0.5) * COURSE
            left, right = (-over, length + over) if taper is None else taper(y)
            if right - left < 0.35:
                continue
            pieces = [(left, right)]
            for x0, x1, y0, y1 in openings:
                if y0 - 0.04 < y - FLOOR < y1 + 0.04:
                    pieces = [q for p0, p1 in pieces for q in ((p0, min(p1, x0)), (max(p0, x1), p1)) if q[1] - q[0] > 0.12]
            for p0, p1 in pieces:
                round_log(o + u * p0 + UP * y, o + u * p1 + UP * y)

    def backing(p, n):
        p = np.asarray(p, float)
        f = [(0, 1, 2), (0, 2, 3)] if len(p) == 4 else [(0, 1, 2)]
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), n) < 0:
            f = [(i, k, j) for i, j, k in f]
        b.add(p, n, np.tile(np.array([70.0, 50, 34]), (len(p), 1)), f)

    def window(o, u, n, x0, x1, y0, y1, bars=(1, 1)):
        o, u, n = np.asarray(o, float), np.asarray(u, float), np.asarray(n, float)
        c = o + u * (x0 + x1) / 2 + UP * (FLOOR + (y0 + y1) / 2)
        w, h = x1 - x0, y1 - y0
        glass.quad_grid(c - u * w / 2 - UP * h / 2 + n * 0.03, u * w, UP * h, 1, 1, n, lambda p, s, t: np.tile([60.0, 66, 72], (len(p), 1)))
        R = np.stack([u, UP, n], 1)
        for sx in (-1, 1):
            b.box(c + u * sx * w / 2 + n * 0.10, (0.11, h + 0.20, 0.16), trim(), R, along=1, cuts=4)
        for sy in (-1, 1):
            b.box(c + UP * sy * h / 2 + n * 0.10, (w + 0.20, 0.11, 0.17), trim(), R, along=0, cuts=4)
        for k in range(1, bars[0] + 1):
            b.box(c + u * (k / (bars[0] + 1) - 0.5) * w + n * 0.055, (0.045, h, 0.05), trim(), R)
        for k in range(1, bars[1] + 1):
            b.box(c + UP * (k / (bars[1] + 1) - 0.5) * h + n * 0.055, (w, 0.045, 0.05), trim(), R)
        b.box(c - UP * (h / 2 + 0.09) + n * 0.15, (w + 0.34, 0.05, 0.22), trim(), R)

    # ---- Nha chinh: x tu -5.5 den 1.5, z tu -17.5 den -9.5
    X0, X1, Z0, Z1 = -5.5, 1.5, -17.5, -9.5
    width, courses = X1 - X0, 10
    top = FLOOR + courses * COURSE + 0.10
    pitch = math.radians(41)
    half = width / 2
    front_open = [(3.0, 4.0, -0.1, 2.08), (0.85, 2.25, 0.72, 1.98), (4.75, 6.15, 0.72, 1.98)]
    gable_open = [(2.65, 4.35, 2.78, 3.92)]
    right_open = [(5.6, 6.9, 0.80, 1.95)]
    left_open = [(0.9, 2.2, 0.80, 1.95)]
    F, U = np.array([0, 0, 1.0]), np.array([1.0, 0, 0])

    def gable(o_y):
        def f(y):
            cut = max(0.0, (y + 0.10 - top)) / math.tan(pitch)
            return (cut + 0.02, width - cut - 0.02) if y > top - 0.05 else (-0.34, width + 0.34)
        return f
    rise = half * math.tan(pitch)
    wall((X0, 0, Z1), U, F, width, FLOOR, courses + int(rise / COURSE), 0, front_open + gable_open, taper=gable(0))
    wall((X0, 0, Z0), U, -F, width, FLOOR, courses + int(rise / COURSE), 0, [], taper=gable(0))
    wall((X1, 0, Z1), -F, U, Z1 - Z0, FLOOR - COURSE / 2, courses + 1, 0, right_open)
    wall((X0, 0, Z1), -F, -U, Z1 - Z0, FLOOR - COURSE / 2, courses + 1, 0, left_open)
    for z, n in ((Z1 - 0.03, F), (Z0 + 0.03, -F)):
        backing([(X0, FLOOR - 0.2, z), (X1, FLOOR - 0.2, z), (X1, top, z), (X0, top, z)], n)
        backing([(X0, top, z), (X1, top, z), (X0 + half, top + rise, z)], n)
    for x, n in ((X1 - 0.03, U), (X0 + 0.03, -U)):
        backing([(x, FLOOR - 0.2, Z0), (x, FLOOR - 0.2, Z1), (x, top + 0.1, Z1), (x, top + 0.1, Z0)], n)

    window((X0, 0, Z1), U, F, 0.85, 2.25, 0.72, 1.98, (2, 1))
    window((X0, 0, Z1), U, F, 4.75, 6.15, 0.72, 1.98, (2, 1))
    window((X0, 0, Z1), U, F, 2.65, 4.35, 2.78, 3.92, (3, 1))
    window((X1, 0, Z1), -F, U, 5.6, 6.9, 0.80, 1.95, (1, 1))
    window((X0, 0, Z1), -F, -U, 0.9, 2.2, 0.80, 1.95, (1, 1))

    # Cua go van dung
    for k in range(6):
        b.box((-2.42 + 0.168 * k, FLOOR + 1.02, Z1 + 0.05), (0.160, 2.04, 0.07), flat_color(rng, (104, 62, 48), 0.08), None, along=1, cuts=8)
    for sx in (-1, 1):
        b.box((-2 + sx * 0.55, FLOOR + 1.04, Z1 + 0.09), (0.12, 2.16, 0.18), trim(), None, along=1, cuts=6)
    b.box((-2, FLOOR + 2.14, Z1 + 0.09), (1.34, 0.13, 0.20), trim())
    for y in (0.45, 1.60):
        b.box((-2.12, FLOOR + y, Z1 + 0.092), (0.66, 0.05, 0.012), flat_color(rng, (46, 44, 44)))
    b.box((-1.60, FLOOR + 1.0, Z1 + 0.12), (0.035, 0.16, 0.05), flat_color(rng, (46, 44, 44)))

    # Mai chinh, hien dau hoi vuon ra phia truoc
    over, front_over = 0.65, 1.15
    slope = (half + over) / math.cos(pitch)
    ridge_y = top + rise + 0.20
    ridge = np.array([X0 + half, ridge_y, Z0 - 0.6])
    roof_len = Z1 + front_over - (Z0 - 0.6)
    for side in (-1, 1):
        down = np.array([side * math.cos(pitch), -math.sin(pitch), 0])
        normal = np.array([side * math.sin(pitch), math.cos(pitch), 0])
        shingles(b, rng, ridge, F, roof_len, down, normal, slope)
        for z in (Z0 - 0.62, Z1 + front_over + 0.02):
            b.box(np.array([X0 + half, ridge_y, z]) + down * slope / 2 - normal * 0.06, (slope + 0.08, 0.24, 0.06), trim(), np.stack([down, normal, F], 1), along=0, cuts=10)
    b.box((X0 + half, ridge_y + 0.03, Z0 - 0.6 + roof_len / 2), (0.24, 0.06, roof_len + 0.05), flat_color(rng, (84, 70, 58)), None, along=2, cuts=14)
    # Tam op che cho hai mai gap nhau o dinh dau hoi
    for z in (Z0 - 0.66, Z1 + front_over + 0.06):
        b.box((X0 + half, ridge_y - 0.10, z), (0.34, 0.34, 0.06), trim(), rot((0, 0, 1.0), 45))
    # Xa go do mai chia ra o dau hoi
    for dx in (-half * 0.98, -half * 0.5, 0, half * 0.5, half * 0.98):
        y = top + rise - abs(dx) * math.tan(pitch) + 0.02
        round_log((X0 + half + dx, y - 0.05, Z1 - 0.3), (X0 + half + dx, y - 0.05, Z1 + front_over - 0.06), 0.105)

    # ---- Canh ben trai, mai thap hon: x tu -9.5 den -5.5, z tu -15.5 den -10.5
    WX0, WZ0, WZ1, wc = -9.5, -15.5, -10.5, 8
    wl, wd = X0 - WX0, WZ1 - WZ0
    wtop = FLOOR + wc * COURSE + 0.10
    wrise = wd / 2 * math.tan(pitch)

    def wing_gable(y):
        cut = max(0.0, (y + 0.10 - wtop)) / math.tan(pitch)
        return (cut + 0.02, wd - cut - 0.02) if y > wtop - 0.05 else (-0.34, wd + 0.34)
    wall((WX0, 0, WZ1), U, F, wl, FLOOR, wc, 0, [(1.2, 2.7, 0.66, 1.72)])
    wall((WX0, 0, WZ0), U, -F, wl, FLOOR, wc, 0, [])
    wall((WX0, 0, WZ1), -F, -U, wd, FLOOR - COURSE / 2, wc + 1 + int(wrise / COURSE), 0, [(1.8, 3.2, 0.70, 1.72)], taper=wing_gable)
    backing([(WX0, FLOOR - 0.2, WZ1 - 0.03), (X0, FLOOR - 0.2, WZ1 - 0.03), (X0, wtop, WZ1 - 0.03), (WX0, wtop, WZ1 - 0.03)], F)
    backing([(WX0 + 0.03, FLOOR - 0.2, WZ0), (WX0 + 0.03, FLOOR - 0.2, WZ1), (WX0 + 0.03, wtop, WZ1), (WX0 + 0.03, wtop, WZ0)], -U)
    backing([(WX0 + 0.03, wtop, WZ0), (WX0 + 0.03, wtop, WZ1), (WX0 + 0.03, wtop + wrise, (WZ0 + WZ1) / 2)], -U)
    window((WX0, 0, WZ1), U, F, 1.2, 2.7, 0.66, 1.72, (2, 1))
    window((WX0, 0, WZ1), -F, -U, 1.8, 3.2, 0.70, 1.72, (1, 1))
    wslope = (wd / 2 + 0.55) / math.cos(pitch)
    wr = np.array([WX0 - 0.55, wtop + wrise + 0.20, (WZ0 + WZ1) / 2])
    for side in (-1, 1):
        down = np.array([0, -math.sin(pitch), side * math.cos(pitch)])
        normal = np.array([0, math.cos(pitch), side * math.sin(pitch)])
        shingles(b, rng, wr, U, wl + 2.6, down, normal, wslope)
        b.box(wr + down * wslope / 2 - normal * 0.06 - U * 0.02, (0.06, wslope + 0.08, 0.24), trim(), np.stack([U, down, normal], 1), along=1, cuts=8)
    b.box(wr + U * (wl + 1.6) / 2 + UP * 0.03, (wl + 1.6, 0.06, 0.24), flat_color(rng, (84, 70, 58)), None, along=0, cuts=8)

    # ---- Mong da cuoi
    for o, u, n, w in (((X0, 0, Z1), U, F, width), ((X1, 0, Z1), -F, U, Z1 - Z0), ((WX0, 0, WZ1), U, F, wl), ((WX0, 0, WZ1), -F, -U, wd)):
        stone_face(b, rng, o, u, UP, n, w, FLOOR - 0.10, 0.24)

    # ---- Ong khoi da cuoi ap vao vach phai
    cz, y1 = -12.6, ridge_y + 0.75
    for y0, yt, d, w in ((0.0, 2.7, 0.85, 1.55), (2.7, y1, 0.62, 1.02)):
        b.box((X1 + d / 2 + 0.05, (y0 + yt) / 2, cz), (d - 0.06, yt - y0, w - 0.06), flat_color(rng, (122, 114, 102)))
        stone_face(b, rng, (X1 + 0.08, y0, cz + w / 2), U, UP, F, d - 0.05, yt - y0, 0.25)
        stone_face(b, rng, (X1 + 0.08, y0, cz - w / 2), U, UP, -F, d - 0.05, yt - y0, 0.25)
        stone_face(b, rng, (X1 + 0.08 + d - 0.05, y0, cz - w / 2), F, UP, U, w, yt - y0, 0.25)
        if yt == y1:
            stone_face(b, rng, (X1 + 0.05, ridge_y - 2.4, cz - w / 2), F, UP, -U, w, yt - ridge_y + 2.4, 0.25)
    b.box((X1 + 0.05 + 0.31, y1 + 0.05, cz), (0.92, 0.10, 1.30), flat_color(rng, (128, 122, 112)))
    b.box((X1 + 0.05 + 0.31, y1 + 0.20, cz), (0.32, 0.22, 0.32), flat_color(rng, (52, 46, 42)))

    # ---- Hien go, lan can, bac thang
    DZ = Z1 + 2.1
    x = X0 - 0.1
    z = Z1 + 0.10
    while z < DZ:
        b.box((X0 + half, FLOOR - 0.06, z + 0.07), (width + 0.2, 0.05, 0.132), flat_color(rng, rng.choice([(150, 122, 92), (138, 112, 86), (158, 132, 102)]), 0.06), None, along=0, cuts=12)
        z += 0.142
    b.box((X0 + half, FLOOR - 0.17, DZ - 0.02), (width + 0.24, 0.20, 0.08), dark(), None, along=0, cuts=10)
    for sx in (X0 - 0.08, X1 + 0.08):
        b.box((sx, FLOOR - 0.17, (Z1 + DZ) / 2), (0.08, 0.20, DZ - Z1), dark(), None, along=2, cuts=4)
    stone_face(b, rng, (X0, 0, DZ - 0.18), U, UP, F, width, FLOOR - 0.26, 0.21)
    pole = lambda a, c, r: log(b, rng, a, c, r, r * 0.95, 8, max(3, int(np.linalg.norm(np.subtract(c, a)) / 0.6) + 2), rng.choice(wood), 0.004)
    gate = 0.80
    segments = [((X0 - 0.02, DZ - 0.08), (-2 - gate, DZ - 0.08)), ((-2 + gate, DZ - 0.08), (X1 + 0.02, DZ - 0.08)),
                ((X0 - 0.02, Z1 + 0.35), (X0 - 0.02, DZ - 0.08)), ((X1 + 0.02, Z1 + 0.35), (X1 + 0.02, DZ - 0.08))]
    posts = set()
    for (ax, az), (cx, cz2) in segments:
        n = max(1, round(math.hypot(cx - ax, cz2 - az) / 1.4))
        for k in range(n + 1):
            posts.add((round(ax + (cx - ax) * k / n, 3), round(az + (cz2 - az) * k / n, 3)))
        for y in (0.16, 0.92):
            pole((ax, FLOOR + y, az), (cx, FLOOR + y, cz2), 0.048)
        m = int(math.hypot(cx - ax, cz2 - az) / 0.155)
        for k in range(1, m):
            px, pz = ax + (cx - ax) * k / m, az + (cz2 - az) * k / m
            pole((px, FLOOR + 0.16, pz), (px, FLOOR + 0.92, pz), 0.024)
    for px, pz in posts:
        pole((px, FLOOR - 0.03, pz), (px, FLOOR + 1.06, pz), 0.070)
    for k in range(3):
        b.box((-2, FLOOR - 0.12 - 0.15 * k, DZ + 0.16 + 0.28 * k), (1.55, 0.055, 0.30), flat_color(rng, (146, 118, 88)), None, along=0, cuts=5)
        b.box((-2, FLOOR - 0.20 - 0.15 * k, DZ + 0.05 + 0.28 * k), (1.45, 0.12, 0.04), dark())

    # Dong cui duoi cua so trai
    for row in range(5):
        for k in range(12 - row % 2):
            cx = -5.05 + 0.125 * k + 0.0625 * (row % 2)
            log(b, rng, (cx, FLOOR + 0.03 + 0.062 + row * 0.108, Z1 + 0.20), (cx, FLOOR + 0.03 + 0.062 + row * 0.108, Z1 + 0.62), 0.058, 0.058, 7, 2,
                rng.choice([(176, 146, 108), (150, 124, 96), (128, 108, 88)]), 0.0)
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
    runs = [((-9, -10.4), (-9, 10)), ((9, -10), (9, 10)), ((-9, 10), (-3, 10)), ((-1, 10), (9, 10)), ((2.4, -10), (9, -10))]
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


# ---------------------------------------------------------------- Rung Bac Au
ZONES = [(14.0, 24.0), (-18.0, 20.0)]


def path_center(z):  # phai khop voi GrassGenerator.PathCenter
    return -2 + 0.10 * math.sin(z * 0.9) + 0.010 * max(z - 10, 0) ** 2


def in_clearing(x, z):
    """Khoang trong giua rung. Phai khop voi ForestClearing.Contains trong C#."""
    if abs(x) < 12.5 and -19.5 < z < 13:
        return True
    if -11 < x < 8 and 0 < z < 27:
        return True
    if 0 < z < 50 and abs(x - path_center(z)) < 3.2:
        return True
    for zx, zz in ZONES:
        if (x - zx) ** 2 + (z - zz) ** 2 < 11.0 ** 2:
            return True
        far = math.hypot(zx, zz)
        along = (x * zx + z * zz) / far
        aside = abs(x * zz - z * zx) / far
        if 0 < along < far and aside < 2.0 + along * 0.20:  # giu tam nhin tu cho nguoi choi toi go dat
            return True
    return False


def edge_distance(angle):
    s, c = math.sin(angle), math.cos(angle)
    r = 60.0
    while r > 8 and not in_clearing(s * r, c * r):
        r -= 0.25
    return r


def cards(b, base, axis, wide, length, width, normal, tone, ao):
    """Nhieu manh la hinh thoi."""
    n = len(base)
    L, W = np.asarray(length).reshape(-1, 1), np.asarray(width).reshape(-1, 1)
    p = np.stack([base, base + axis * L * 0.42 + wide * W * 0.5, base + axis * L, base + axis * L * 0.42 - wide * W * 0.5], 1)
    col = np.concatenate([tone, np.asarray(ao).reshape(-1, 1)], 1)
    i = np.arange(n)[:, None] * 4
    b.add(p.reshape(-1, 3), np.repeat(normal, 4, 0), np.repeat(col, 4, 0), np.concatenate([i + np.array([[0, 1, 2]]), i + np.array([[0, 2, 3]])]))


def unit_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def trunk(b, rng, height, r0, sides, rings, color, lean=0.02):
    t = np.linspace(0, 1, rings) ** 1.2
    a = np.linspace(0, 2 * math.pi, sides + 1)
    T, A = np.meshgrid(t, a, indexing="ij")
    ph = rng.uniform(0, 6)
    cx, cz = lean * height * np.sin(T * 2.2 + ph) - lean * height * math.sin(ph), lean * height * np.cos(T * 1.9 + ph) - lean * height * math.cos(ph)
    R = r0 * ((1 - T) ** 0.85 * 0.96 + 0.04) * (1 + 0.8 * np.exp(-T * height / 0.35))
    N = np.stack([np.cos(A), 0 * A, np.sin(A)], -1)
    p = np.stack([cx, T * height - 0.1, cz], -1) + N * R[..., None]
    i = np.arange(rings * (sides + 1)).reshape(rings, sides + 1)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    P = p.reshape(-1, 3)
    if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), N.reshape(-1, 3)[f[0][0]]) < 0:
        f = f[:, [0, 2, 1]]
    b.add(P, N.reshape(-1, 3), color(T, A).reshape(-1, 3), f)
    return lambda y: np.array([np.interp(y, t * height, cx[:, 0]), y, np.interp(y, t * height, cz[:, 0])])


def spruce(seed, height, whorls, per_whorl, twigs, scale):
    """Van sam: tan hinh thap, canh ru xuong, sat dat."""
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    b = Builder()
    bark = lambda T, A: np.array([98.0, 82, 68]) * (0.85 + 0.2 * np.cos(A * 6 + T * 30))[..., None]
    axis_at = trunk(b, rng, height, height * 0.016, 7 if twigs > 8 else 5, 8, bark, 0.004)
    B, D, L, W, N, T, O = [], [], [], [], [], [], []
    for k in range(whorls):
        t = (k + rng.uniform(-0.3, 0.3)) / whorls
        y = height * (0.05 + 0.93 * max(t, 0))
        reach = height * 0.225 * (1 - max(t, 0)) ** 0.82 * rng.uniform(0.86, 1.10) + 0.10
        for j in range(per_whorl):
            a = 6.2832 * (j + rng.uniform(-0.35, 0.35)) / per_whorl + k * 1.1
            out = np.array([math.cos(a), 0, math.sin(a)])
            r = reach * rng.uniform(0.72, 1.10)
            droop = rng.uniform(0.30, 0.52) * (1 - 0.75 * t)
            tone = np.array([50, 74, 50]) * rng.uniform(0.80, 1.18)
            s = (np.arange(twigs) + nrng.uniform(0, 1, twigs)) / twigs
            s = 0.10 + 0.92 * s
            pos = axis_at(y) + out * (s * r)[:, None] + np.array([0, 1.0, 0]) * (-droop * r * s ** 1.3 + 0.16 * r * s ** 3)[:, None]
            side = np.where(np.arange(twigs) % 2 == 0, 1.0, -1.0)[:, None] * np.array([-math.sin(a), 0, math.cos(a)])
            d = unit_rows(out * 0.75 + side * nrng.uniform(0.4, 1.0, (twigs, 1)) + np.array([0, -1.0, 0]) * nrng.uniform(0.15, 0.75, (twigs, 1)))
            B.append(pos); D.append(d)
            L.append(r * (0.36 - 0.16 * s) * nrng.uniform(0.75, 1.25, twigs) + 0.10 * scale)
            W.append(np.full(twigs, 0.050 * scale) + 0.022 * r * scale)
            N.append(unit_rows(np.tile(out * 0.8 + np.array([0, 0.62, 0]), (twigs, 1)) + 0.30 * nrng.normal(0, 1, (twigs, 3))))
            T.append(tone * (0.82 + 0.34 * s)[:, None] + np.array([8, 14, 4]) * (s > 0.85)[:, None])
            O.append(235 * (0.26 + 0.74 * s ** 1.2) * (0.72 + 0.28 * t))
    B, D, N, T = (np.concatenate(x) for x in (B, D, N, T))
    wide = unit_rows(np.cross(D, np.array([0.02, 1.0, 0.03]) + 0.55 * nrng.normal(0, 1, D.shape)))
    cards(b, B, D, wide, np.concatenate(L), np.concatenate(W), N, T, np.concatenate(O))
    return b


def pine(seed, height, clumps, per_clump, size, limbs):
    """Thong Bac Au: than cao tro, nua tren mau cam, tan thua o ngon."""
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    b = Builder()

    def bark(T, A):
        k = np.clip((T - 0.35) / 0.25, 0, 1)[..., None]
        c = np.array([104.0, 86, 72]) * (1 - k) + np.array([176.0, 110, 66]) * k
        return c * (0.84 + 0.22 * np.cos(A * 5 + T * 40))[..., None]
    axis_at = trunk(b, rng, height, height * 0.017, 9 if limbs else 5, 14 if limbs else 6, bark, 0.012)
    for k in range(clumps):
        t = 0.52 + 0.47 * (k + rng.random()) / clumps
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        r = height * 0.17 * math.sin(math.pi * min(1, (t - 0.45) / 0.58) ** 0.8) * rng.uniform(0.55, 1.1)
        c = axis_at(height * t) + np.array([math.cos(a) * r, 0.14 * r, math.sin(a) * r])
        if limbs:
            log(b, rng, axis_at(height * t - 0.25 * r), c, 0.045 * (1.3 - t) * height / 11, 0.012, 5, 4, (166, 106, 68), 0.05, cap=False)
        v = unit_rows(nrng.normal(0, 1, (per_clump, 3)))
        rad = height * 0.062 * rng.uniform(0.8, 1.25)
        base = c + v * np.array([1.25, 0.62, 1.25]) * rad * nrng.uniform(0.15, 0.95, (per_clump, 1))
        d = unit_rows(v + np.array([0, 0.45, 0]) + 0.3 * nrng.normal(0, 1, (per_clump, 3)))
        wide = unit_rows(np.cross(d, nrng.normal(0, 1, (per_clump, 3))))
        tone = np.array([72, 96, 62]) * rng.uniform(0.85, 1.15) * nrng.uniform(0.85, 1.15, (per_clump, 1))
        ao = 235 * np.clip(0.55 + 0.42 * v[:, 1], 0.25, 1)
        cards(b, base, d, wide, size * nrng.uniform(0.7, 1.3, per_clump), np.full(per_clump, size * 0.30), unit_rows(v + np.array([0, 0.5, 0])), tone, ao)
    return b


def birch(seed, height, branches, per_branch, size, rings):
    """Bach duong: vo trang van den, canh manh ru xuong."""
    rng, nrng = random.Random(seed), np.random.default_rng(seed)
    b = Builder()
    marks = nrng.random((rings, 13)) < 0.16

    def bark(T, A):
        c = np.tile(np.array([216.0, 212, 202]), T.shape + (1,)) * (0.94 + 0.06 * np.cos(A * 3 + T * 9))[..., None]
        m = marks[:T.shape[0], :T.shape[1]] | (nrng.random(T.shape) < 0.05)
        m[:, -1] = m[:, 0]
        c = np.where(m[..., None], np.array([62.0, 56, 52]), c)
        k = np.clip(1 - T * height / 0.7, 0, 1)[..., None]
        return c * (1 - k) + np.array([74.0, 66, 58]) * k
    axis_at = trunk(b, rng, height, height * 0.0125, 9 if rings > 20 else 5, rings, bark, 0.016)
    for k in range(branches):
        t = 0.24 + 0.74 * (k + rng.random()) / branches
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        r = height * 0.20 * (1 - ((t - 0.45) / 0.62) ** 2) * rng.uniform(0.7, 1.15)
        start = axis_at(height * t)
        out = np.array([math.cos(a), 0, math.sin(a)])
        end = start + out * r + np.array([0, 0.75 * r, 0])
        if rings > 20:
            log(b, rng, start, end, 0.030 * (1.25 - t) * height / 10 + 0.004, 0.005, 5, 5, (120, 104, 92), 0.05, cap=False)
        s = nrng.uniform(0.15, 1.12, per_branch)
        hang = nrng.random(per_branch) ** 1.5 * r * 0.95
        base = start + (end - start) * s[:, None] + nrng.normal(0, 0.13 * r + 0.05, (per_branch, 3)) - np.array([0, 1.0, 0]) * hang[:, None]
        d = unit_rows(nrng.normal(0, 1, (per_branch, 3)) + np.array([0, -1.1, 0]))
        wide = unit_rows(np.cross(d, nrng.normal(0, 1, (per_branch, 3))))
        tone = np.array([104, 134, 58]) * nrng.uniform(0.84, 1.16, (per_branch, 1)) + np.array([26, 14, 0]) * (nrng.random((per_branch, 1)) < 0.12)
        n = unit_rows((base - axis_at(height * t)) / max(r, 0.1) + np.array([0, 0.5, 0]) + 0.35 * nrng.normal(0, 1, (per_branch, 3)))
        cards(b, base, d, wide, size * nrng.uniform(0.7, 1.3, per_branch), np.full(per_branch, size * 0.72), n, tone, 235 * np.clip(0.42 + 0.5 * s, 0, 1))
    return b


KINDS = ["spruce", "pine", "birch"]


def place_trees():
    """Moi dong: loai, muc chi tiet (0 gan, 1 vua, 2 xa), x, z, ti le, goc xoay."""
    rng = random.Random(77)
    out = []

    def attempt(depth_from, depth_to, gap, tries):
        for _ in range(tries):
            a = rng.uniform(0, 2 * math.pi)
            r = edge_distance(a) + depth_from + (depth_to - depth_from) * rng.random() ** 1.15
            x, z = math.sin(a) * r, math.cos(a) * r
            if in_clearing(x, z) or any((x - q[2]) ** 2 + (z - q[3]) ** 2 < gap * gap for q in out):
                continue
            edge = r - edge_distance(a)
            u = rng.random()
            kind = (2 if u < 0.30 else 1 if u < 0.46 else 0) if edge < 5 else (0 if u < 0.66 else 1 if u < 0.92 else 2)
            lod = 0 if r < 20 else 1 if r < 38 else 2
            scale = rng.uniform(0.62, 1.12) if kind == 0 else rng.uniform(0.85, 1.15)
            out.append((kind, lod, x, z, scale, rng.uniform(0, 360)))
    attempt(0.3, 9, 2.5, 5000)
    attempt(8, 24, 3.1, 6000)
    # Cay le trong khoang trong
    for kind, x, z, s in ((2, 6.6, 3.2, 0.72), (2, 7.4, 4.6, 0.60), (0, -10.6, 6.5, 0.42), (0, 10.8, -6.0, 0.50), (1, -11.0, -4.0, 0.95)):
        out.append((kind, 0, x, z, s, rng.uniform(0, 360)))
    return out


def forest_floor():
    """Nen rung: reu, la kim, go ghe, bat dau tu mep khoang trong."""
    nrng = np.random.default_rng(3)
    b = Builder()
    na, nr = 300, 34
    P, C = [], []
    for i in range(na):
        a = 2 * math.pi * i / na
        e = edge_distance(a)
        for j in range(nr):
            d = (j / (nr - 1)) ** 1.7 * 42
            x, z = math.sin(a) * (e - 0.8 + d), math.cos(a) * (e - 0.8 + d)
            w = 0.5 + 0.25 * math.sin(x * 0.9 + 1.3 * math.sin(z * 0.6)) + 0.25 * math.sin(z * 1.1 + 1.7 * math.sin(x * 0.5))
            k = min(1.0, d / 3.0)
            y = -0.06 + 0.12 * k + 0.16 * w * k
            moss, litter, meadow = np.array([74, 92, 42.0]), np.array([92, 72, 50.0]), np.array([80, 94, 46.0])
            forest_ = moss * w + litter * (1 - w)
            P.append((x, y, z))
            C.append(np.append((meadow * (1 - k) + forest_ * k) * nrng.uniform(0.85, 1.12), 235 - 70 * k))
    P, C = np.array(P), np.array(C)
    f = []
    for i in range(na):
        for j in range(nr - 1):
            q, r = i * nr + j, ((i + 1) % na) * nr + j
            f += [(q, q + 1, r + 1), (q, r + 1, r)]
    f = np.array(f)
    if np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]])[1] < 0:
        f = f[:, [0, 2, 1]]
    g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    n = np.zeros_like(P)
    for k in range(3):
        np.add.at(n, f[:, k], g)
    b.add(P, unit_rows(n), C, f)
    # Da tang phu reu
    rng = random.Random(9)
    for _ in range(95):
        a = rng.uniform(0, 6.2832)
        r = edge_distance(a) + rng.uniform(-0.6, 9)
        s = rng.uniform(0.18, 0.75) * (1.3 if rng.random() < 0.2 else 0.8)
        boulder(b, rng, (math.sin(a) * r, s * 0.18, math.cos(a) * r), (s, s * rng.uniform(0.5, 0.8), s * rng.uniform(0.7, 1.0)), 3 if r < 22 else 2, moss=0.85)
    return b


def undergrowth():
    """Duong xi va bui viet quat o mep rung."""
    rng, nrng = random.Random(13), np.random.default_rng(13)
    b = Builder()
    for _ in range(620):
        a = rng.uniform(0, 6.2832)
        e = edge_distance(a)
        r = e + rng.uniform(-0.5, 1) * 1.2 + 8 * rng.random() ** 2
        c = np.array([math.sin(a) * r, 0.03, math.cos(a) * r])
        if rng.random() < 0.45:  # duong xi
            n, h = 13, rng.uniform(0.35, 0.65)
            yaw = nrng.uniform(0, 6.2832, n)
            out = np.stack([np.cos(yaw), np.zeros(n), np.sin(yaw)], 1)
            d = unit_rows(out + np.array([0, 1.0, 0]) * nrng.uniform(0.5, 1.1, (n, 1)))
            tone = np.array([88, 120, 48]) * rng.uniform(0.85, 1.12) * nrng.uniform(0.88, 1.12, (n, 1))
            mid = c + d * h
            wide = np.stack([-np.sin(yaw), np.zeros(n), np.cos(yaw)], 1)
            nn = unit_rows(out * 0.4 + np.array([0, 1.0, 0]))
            cards(b, np.tile(c, (n, 1)), d, wide, np.full(n, h * 1.2), np.full(n, h * 0.26), nn, tone * 0.85, np.full(n, 170))
            cards(b, mid - d * h * 0.25, unit_rows(out - np.array([0, 0.15, 0])), wide, np.full(n, h * 0.85), np.full(n, h * 0.24), nn, tone, np.full(n, 225))
        else:  # viet quat
            n, h = 46, rng.uniform(0.18, 0.40)
            v = unit_rows(nrng.normal(0, 1, (n, 3)))
            v[:, 1] = np.abs(v[:, 1])
            base = c + v * np.array([h * 1.3, h, h * 1.3]) * nrng.uniform(0.5, 1, (n, 1))
            d = unit_rows(v + 0.5 * nrng.normal(0, 1, (n, 3)))
            tone = np.array(rng.choice([(70, 94, 44), (82, 100, 46), (96, 92, 50)]), float) * nrng.uniform(0.85, 1.15, (n, 1))
            cards(b, base, d, unit_rows(np.cross(d, nrng.normal(0, 1, (n, 3)))), np.full(n, 0.10), np.full(n, 0.07), unit_rows(v + np.array([0, 0.5, 0])), tone, 235 * (0.45 + 0.55 * v[:, 1]))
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
        while placed < 210:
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
            conifer = rng.random() < 0.82
            h = rng.uniform(5.5, 9.0) if conifer else rng.uniform(3.4, 5.4)
            r = h * (rng.uniform(0.17, 0.22) if conifer else rng.uniform(0.32, 0.42))
            # Moi cay la mot dam la to ban, nhin tu xa thanh tan cay mem chu khong thanh khoi goc canh.
            n = 48 if conifer else 60
            v = nrng.normal(0, 1, (n, 3))
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            if conifer:
                t = nrng.random(n) ** 1.3
                a = nrng.uniform(0, 6.2832, n)
                rad = (1 - t) * r * nrng.uniform(0.55, 1.0, n)
                base = np.stack([np.cos(a) * rad, 0.4 + t * (h - 0.4), np.sin(a) * rad], 1)
                out_dir = np.stack([np.cos(a), np.full(n, -0.55), np.sin(a)], 1)
                size = (0.45 + 1.15 * (1 - t)) * h * 0.12
                soft = np.stack([np.cos(a), np.full(n, 0.55), np.sin(a)], 1)
                tone = np.array([54, 78, 50]) * rng.uniform(0.85, 1.15)
                depth = 0.55 + 0.45 * t
            else:
                lobes = nrng.normal(0, 0.42, (5, 3))
                c = lobes[nrng.integers(0, 5, n)]
                q = c + v * nrng.uniform(0.28, 0.60, (n, 1))
                base = np.stack([q[:, 0] * r, h * (0.56 + 0.40 * np.clip(q[:, 1], -1, 1.0)), q[:, 2] * r], 1)
                out_dir = v + np.array([0, 0.1, 0])
                size = np.full(n, h * 0.15)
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
    save(spruce(1, 13.0, 38, 10, 32, 1.0), "env_spruce_0")
    save(spruce(2, 13.0, 28, 8, 13, 1.8), "env_spruce_1")
    save(spruce(3, 13.0, 17, 6, 5, 3.8), "env_spruce_2")
    save(pine(4, 13.5, 46, 150, 0.36, True), "env_pine_0")
    save(pine(5, 13.5, 30, 60, 0.58, True), "env_pine_1")
    save(pine(6, 13.5, 18, 22, 1.00, False), "env_pine_2")
    save(birch(7, 11.0, 58, 190, 0.125, 90), "env_birch_0")
    save(birch(8, 11.0, 40, 62, 0.230, 40), "env_birch_1")
    save(birch(9, 11.0, 24, 26, 0.420, 12), "env_birch_2")
    save(forest_floor(), "env_forest_floor")
    save(undergrowth(), "env_undergrowth")
    save(far_forest(), "env_far_forest")
    trees = place_trees()
    with open(os.path.join(out, "env_trees.txt"), "w") as f:
        for kind, lod, x, z, s, yaw in trees:
            f.write("env_%s_%d %.2f %.2f %.3f %.1f\n" % (KINDS[kind], lod, x, z, s, yaw))
    print("LUCENT %d cay, theo muc chi tiet: %s" % (len(trees), [sum(t[1] == k for t in trees) for k in range(3)]))
    print("LUCENT_ENVIRONMENT_OK", out)


if __name__ == "__main__":
    main()
