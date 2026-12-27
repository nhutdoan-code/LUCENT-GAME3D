"""Dung nha go tron, hang rao va rung Bac Au quanh vuon, xuat .lmesh cho Unity.

blender --background --python build_environment.py -- THU_MUC_RA

Toa do Unity (met, Y huong len, he truc tay trai). Nha va hang rao ghi san vi tri trong vuon.
Moi be mat co mot vat lieu (Log, WoodOld, Stone...) ung voi anh do build_textures.py tao ra.
Mau dinh nhan voi anh be mat; alpha la do thoang (AO). O tan cay, mau 128 la giu nguyen mau anh.
"""
import math
import os
import random
import struct
import sys

import numpy as np

import solids


class Builder:
    def __init__(self):
        self.P, self.N, self.C, self.U, self.F, self.count = [], [], [], [], {}, 0

    def add(self, p, n, c, f, uv=None, mat="WoodOld"):
        p = np.asarray(p, float).reshape(-1, 3)
        self.P.append(p)
        self.N.append(np.broadcast_to(np.asarray(n, float), p.shape))
        c = np.asarray(c, float).reshape(-1, np.asarray(c).shape[-1])
        if c.shape[1] == 3:
            c = np.concatenate([c, np.full((len(c), 1), 255.0)], 1)
        self.C.append(np.broadcast_to(c, (len(p), 4)))
        self.U.append(np.zeros((len(p), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2))
        self.F.setdefault(mat, []).append(np.asarray(f, int).reshape(-1, 3) + self.count)
        self.count += len(p)

    def quad_grid(self, origin, u, v, nu, nv, normal, color, uv=None, mat="WoodOld"):
        """Tam phang chia o; color la ham (diem Nx3, s, t) -> mau."""
        s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
        p = np.asarray(origin) + s[..., None] * np.asarray(u) + t[..., None] * np.asarray(v)
        i = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        f = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        if np.dot(np.cross(u, v), normal) < 0:
            f = f[:, [0, 2, 1]]
        n = np.asarray(normal, float) / np.linalg.norm(normal)
        self.add(p, n, color(p.reshape(-1, 3), s.ravel(), t.ravel()), f, None if uv is None else uv(s.ravel(), t.ravel()), mat)

    def box(self, center, size, color, R=None, along=None, cuts=1, mat="WoodOld"):
        """Hop; chia nho theo truc along de mau thay doi doc than go."""
        R = np.eye(3) if R is None else R
        half = np.asarray(size, float) / 2
        along = int(np.argmax(half)) if along is None else along  # van go chay theo chieu dai
        shift = np.random.default_rng(self.count + 7).random(2)
        for axis in range(3):
            for sign in (-1, 1):
                a, b = [k for k in range(3) if k != axis]
                o = np.zeros(3); o[axis] = sign * half[axis]; o[a] = -half[a]; o[b] = -half[b]
                u = np.zeros(3); u[a] = 2 * half[a]
                v = np.zeros(3); v[b] = 2 * half[b]
                n = np.zeros(3); n[axis] = sign
                nu, nv = (cuts if a == along else 1), (cuts if b == along else 1)
                la, lb = 2 * half[a], 2 * half[b]
                if a == along:
                    uv = lambda s, t, la=la, lb=lb: np.stack([shift[0] + t * lb / 0.62, shift[1] + s * la / 1.7], 1)
                else:
                    uv = lambda s, t, la=la, lb=lb: np.stack([shift[0] + s * la / 0.62, shift[1] + t * lb / 1.7], 1)
                self.quad_grid(np.asarray(center) + R @ o, R @ u, R @ v, nu, nv, R @ n, lambda p, s, t: color(p), uv, mat)

    def write(self, path):
        P, N, C, U = (np.concatenate(x) for x in (self.P, self.N, self.C, self.U))
        total = 0
        with open(path, "wb") as f:
            f.write(b"LMSH" + struct.pack("<iii", 2, len(P), len(self.F)))
            for name, faces in self.F.items():
                count = sum(len(x) for x in faces)
                total += count
                f.write(struct.pack("<i", len(name)) + name.encode("ascii") + struct.pack("<i", count * 3))
            f.write(P.astype("<f4").tobytes() + N.astype("<f4").tobytes())
            f.write(np.clip(C + 0.5, 0, 255).astype("u1").tobytes() + U.astype("<f4").tobytes())
            for faces in self.F.values():
                f.write(np.concatenate(faces).astype("<i4").tobytes())
        print("LUCENT %-22s %7d tam giac  %s" % (os.path.basename(path), total, " ".join(self.F)))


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
    if level > 1:
        reach = max(size[0], size[2])
        # Da de len goc cay thi bo han (van goi rng de cac hon sau khong doi cho)
        if any(math.hypot(center[0] - q[0], center[2] - q[1]) < reach * .9 + q[5][2] for q in solids.TRUNKS):
            b = Builder()
        else:
            solids.STONES.append((np.asarray(center, float), np.array([reach, size[1], reach], float)))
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
    b.add(p + np.asarray(center), n, col, tri, mat="Stone")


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
            su, sv, du = rng.random(), rng.random(), (x1 - x0) / 0.62
            uv = np.array([(su, sv), (su + du, sv), (su + du, sv + (end - head) / 1.2), (su, sv + (end - head) / 1.2)])
            b.add(p, normal, np.stack([tone, tone, tone * 0.92, tone * 0.92]), f, uv)
            q = np.array([at(x0, end, lift), at(x1, end, lift), at(x1, end, lift - 0.022), at(x0, end, lift - 0.022)])
            f = [(0, 1, 2), (0, 2, 3)]
            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), down) < 0:
                f = [(0, 2, 1), (0, 3, 2)]
            b.add(q, down, np.tile(tone * 0.62, (4, 1)), f, uv)


def house():
    rng = random.Random(7)
    b, glass = Builder(), Builder()
    UP = np.array([0, 1.0, 0])
    wood = [(168, 122, 76), (158, 112, 70), (176, 132, 86), (150, 106, 66), (162, 120, 80)]
    trim = lambda: flat_color(rng, (206, 196, 174), 0.05)
    dark = lambda: flat_color(rng, (98, 72, 50), 0.10)

    def round_log(a, c, r=LOG_R):
        length = np.linalg.norm(np.asarray(c) - np.asarray(a))
        log(b, rng, a, c, r * rng.uniform(0.97, 1.05), r * rng.uniform(0.95, 1.03), 14, max(4, int(length / 0.45) + 2), rng.choice(wood), 0.006, mat="Log")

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
        glass.quad_grid(c - u * w / 2 - UP * h / 2 + n * 0.03, u * w, UP * h, 1, 1, n, lambda p, s, t: np.tile([60.0, 66, 72], (len(p), 1)), None, "Glass")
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
    pole = lambda a, c, r: log(b, rng, a, c, r, r * 0.95, 8, max(3, int(np.linalg.norm(np.subtract(c, a)) / 0.6) + 2), rng.choice(wood), 0.004, mat="Log")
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
                rng.choice([(176, 146, 108), (150, 124, 96), (128, 108, 88)]), 0.0, mat="BarkSpruce")
    return b, glass


# ---------------------------------------------------------------- Hang rao
def log(b, rng, start, end, r0, r1, sides, rings, tone, wobble, cap=True, mat="WoodOld"):
    start, end = np.asarray(start, float), np.asarray(end, float)
    if r0 > 0.08 and mat.startswith("Bark"):
        solids.LOGS.append((start.copy(), end.copy(), r0, r1))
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
    col = np.asarray(tone, float) * (0.94 + 0.10 * np.sin(T * 5 + phase[5]) * np.cos(A + phase[4]))[..., None]
    moss = np.clip(1 - p[..., 1] / 0.22, 0, 1)[..., None] * 0.55
    col = col * (1 - moss) + np.array([84, 88, 54]) * moss
    i = np.arange(rings * (sides + 1)).reshape(rings, sides + 1)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    P = p.reshape(-1, 3)
    if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), radial.reshape(-1, 3)[f[0][0]]) < 0:
        f = f[:, [0, 2, 1]]
    around = max(1, round(2 * math.pi * r0 / 0.62)) if r0 > 0.05 else 0.5
    uv = np.stack([A / (2 * math.pi) * around + phase[0], T * length / 1.7 + phase[1]], -1)
    b.add(P, radial.reshape(-1, 3), col, f, uv, mat)
    if cap:
        for end_index, n in ((0, -d), (rings - 1, d)):
            ring = p[end_index, :-1]
            pts = np.concatenate([ring.mean(0, keepdims=True) + n * r1 * 0.18, ring])
            g = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
            if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), n) < 0:
                g = [(x, z, y) for x, y, z in g]
            ang = np.arange(sides) * 2 * math.pi / sides
            uv = np.concatenate([[[0.5, 0.5]], np.stack([0.5 + 0.49 * np.cos(ang), 0.5 + 0.49 * np.sin(ang)], 1)])
            b.add(pts, n, np.tile(np.asarray(tone, float) * 1.25, (len(pts), 1)), g, uv, "EndGrain")


PERCHES = []        # dinh cot rao, cho chim dau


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
            top = (x + rng.uniform(-0.035, 0.035), h, z + rng.uniform(-0.035, 0.035))
            PERCHES.append(top)
            log(b, rng, (x, -0.15, z), top, r * 1.08, r * 0.9, 14, 12, rng.choice(tones), 0.014)
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            dx, dz = (bx - ax) / 2 * 0.07, (bz - az) / 2 * 0.07
            for y in (0.45, 0.82):
                log(b, rng, (ax - dx, y + rng.uniform(-0.035, 0.035), az - dz), (bx + dx, y + rng.uniform(-0.035, 0.035), bz + dz),
                    rng.uniform(0.036, 0.046), rng.uniform(0.032, 0.042), 11, 16, rng.choice(tones), 0.034)
    return b


def gate():
    """Canh cong go dong kin loi vao rung. Goc ban le o (0, 0, 0), canh cong doc theo +X, dai 1.84 m."""
    rng = random.Random(41)
    b = Builder()
    tones = [(134, 116, 94), (122, 108, 92), (146, 126, 100)]
    log(b, rng, (0.02, 0.10, 0), (0.02, 1.14, 0), 0.040, 0.038, 11, 9, rng.choice(tones), 0.004)
    log(b, rng, (1.80, 0.10, 0), (1.80, 1.12, 0), 0.036, 0.034, 11, 9, rng.choice(tones), 0.004)
    for y in (0.28, 0.98):
        log(b, rng, (-0.02, y, 0.0), (1.84, y, 0.0), 0.034, 0.032, 11, 12, rng.choice(tones), 0.008)
    log(b, rng, (0.05, 0.26, 0.036), (1.76, 0.96, 0.036), 0.026, 0.025, 9, 10, rng.choice(tones), 0.006)
    for k in range(9):
        x = 0.21 + 0.172 * k + rng.uniform(-0.012, 0.012)
        log(b, rng, (x, 0.12 + rng.uniform(0, 0.03), -0.034), (x + rng.uniform(-0.012, 0.012), 1.10 + rng.uniform(-0.05, 0.06), -0.034),
            rng.uniform(0.022, 0.029), rng.uniform(0.019, 0.025), 9, 8, rng.choice(tones), 0.006)
    iron = flat_color(rng, (58, 52, 48))
    for y in (0.28, 0.98):  # ban le
        b.box((0.14, y, -0.040), (0.30, 0.045, 0.012), iron)
        b.box((-0.03, y, 0), (0.05, 0.07, 0.05), iron)
    for x in (1.44, 1.76):  # hai dai sat giu then
        b.box((x, 0.70, 0.088), (0.030, 0.105, 0.010), iron)
        for y in (0.642, 0.758):
            b.box((x, y, 0.062), (0.030, 0.012, 0.060), iron)
    return b


def gate_latch():
    """Then cai nam o phia rung. Cung goc voi canh cong; truot theo -X 0.26 m la mo."""
    rng = random.Random(42)
    b = Builder()
    b.box((1.74, 0.70, 0.062), (0.52, 0.055, 0.034), flat_color(rng, (112, 95, 76)), cuts=6)
    b.box((1.60, 0.745, 0.062), (0.026, 0.05, 0.026), flat_color(rng, (96, 80, 64)))
    return b


def stool():
    """Ghe dau go nho tren hien. Goc o san hien, mat ghe cao 0.42 m."""
    rng = random.Random(51)
    b = Builder()
    tone = (150, 124, 94)
    for k in range(3):  # ba tam van mat ghe
        b.box((rng.uniform(-0.006, 0.006), 0.400, -0.105 + 0.105 * k), (0.44 + rng.uniform(-0.008, 0.008), 0.034, 0.100), flat_color(rng, tone), cuts=8)
    for x in (-0.15, 0.15):
        b.box((x, 0.365, 0), (0.045, 0.038, 0.27), flat_color(rng, (128, 104, 80)), cuts=5)
        for z in (-0.11, 0.11):
            log(b, rng, (x * 1.18, 0.0, z * 1.18), (x, 0.375, z), 0.021, 0.018, 10, 6, (132, 108, 82), 0.004)
    log(b, rng, (-0.165, 0.15, 0), (0.165, 0.15, 0), 0.012, 0.012, 8, 4, (126, 104, 80), 0.003)
    return b


def notebook():
    """So bia da khep lai, day buoc quanh. Goc o mat duoi, gay so o phia -X, rong 0.15, cao 0.21 m."""
    rng = random.Random(61)
    b = Builder()
    leather = flat_color(rng, (96, 58, 38), spread=0.16)
    nx, nz = 12, 16
    W, H, T = 0.150, 0.210, 0.030

    def cover(y, up):
        """Bia da hoi vong, goc tron, mep vat."""
        P, F = [], []
        for side in (1, -1):
            for i in range(nx + 1):
                for j in range(nz + 1):
                    u, v = i / nx * 2 - 1, j / nz * 2 - 1
                    k = 0.10 * u * u * v * v * (1 if u > 0 else 0)
                    x, z = u * W / 2 * (1 - k), v * H / 2 * (1 - k * 0.7)
                    edge = max(abs(u), abs(v)) ** 14
                    bend = up * (0.0022 * (1 - u * u) + 0.0010 * math.sin(3.1 * u + 2.3 * v)) + (0.0016 * u * u * v * v * up)
                    P.append((x, y + bend + side * 0.0017 * (1 - 0.85 * edge), z))
        P = np.array(P)
        m = (nx + 1) * (nz + 1)
        for s in range(2):
            for i in range(nx):
                for j in range(nz):
                    a = s * m + i * (nz + 1) + j
                    q = (a, a + 1, a + nz + 2, a + nz + 1)
                    q = q if s == 0 else q[::-1]
                    F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        F = np.array(F)
        g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        N = np.zeros_like(P)
        for k in range(3):
            np.add.at(N, F[:, k], g)
        b.add(P, unit_rows(N), leather(P), F, P[:, [0, 2]] * 6, "Leather")
    cover(0.0025, -0.3)
    cover(T, 1)
    # Gay so bo tron
    a = np.linspace(-math.pi / 2, math.pi / 2, 9)
    P, N, F = [], [], []
    for i, t in enumerate(a):
        for j in range(nz + 1):
            z = (j / nz * 2 - 1) * H / 2
            rib = 0.0016 * sum(math.exp(-((z - q) / 0.006) ** 2) for q in (-0.06, 0.0, 0.06))
            n = np.array([-math.cos(t), math.sin(t), 0])
            P.append(np.array([-W / 2 + 0.002, T / 2 + 0.001, z]) + n * np.array([0.010 + rib, T / 2 + 0.0008 + rib, 0]))
            N.append(n)
    for i in range(len(a) - 1):
        for j in range(nz):
            q = i * (nz + 1) + j
            F += [(q, q + 1, q + nz + 2), (q, q + nz + 2, q + nz + 1)]
    P, N, F = np.array(P), np.array(N), np.array(F)
    if np.dot(np.cross(P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]]), N[F[0][0]]) < 0:
        F = F[:, [0, 2, 1]]
    b.add(P, N, leather(P), F, P[:, [2, 1]] * 6, "Leather")
    # Ruot giay: nhieu tap mong lech nhau mot chut
    for k in range(9):
        y = 0.0052 + 0.00245 * k
        b.box((0.001 + rng.uniform(-0.0016, 0.0016), y + 0.0011, rng.uniform(-0.001, 0.001)), (W - 0.012 + rng.uniform(-0.002, 0.002), 0.00215, H - 0.012 + rng.uniform(-0.002, 0.002)),
              flat_color(rng, (226, 208, 172), spread=0.06), mat="Paper")
    # Day da buoc ngang, but chi gai ben canh
    for x0, x1, y in ((-W / 2 - 0.009, W / 2 + 0.002, T + 0.0055),):
        for z in (0.018,):
            b.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.0022, 0.007), leather, cuts=6, mat="Leather")
            b.box((x1, T / 2 + 0.002, z), (0.0022, T + 0.008, 0.007), leather, mat="Leather")
    log(b, rng, (0.105, 0.0042, -0.075), (0.118, 0.0042, 0.085), 0.0038, 0.0038, 6, 2, (150, 96, 52), 0.0, mat="WoodOld")
    log(b, rng, (0.118, 0.0042, 0.085), (0.1192, 0.0042, 0.100), 0.0038, 0.0007, 6, 2, (206, 176, 130), 0.0, mat="WoodOld")
    return b


# ---------------------------------------------------------------- Rung Bac Au
def path_center(z):  # phai khop voi GrassGenerator.PathCenter
    return -2 + 0.10 * math.sin(z * 0.9) + 0.010 * max(z - 10, 0) ** 2


def in_clearing(x, z):
    """Khoang trong giua rung. Phai khop voi ForestClearing.Contains trong C#."""
    side = 12.6 + 1.2 * math.sin(z * 0.42) + 0.7 * math.sin(z * 1.13 + 1.0)
    if abs(x) < side and -19.5 < z < 13:
        return True
    dx, dz = x / (15.5 + 1.6 * math.sin(z * 0.5)), (z - 13) / (17.0 + 2.0 * math.sin(x * 0.45))
    if z >= 13 and dx * dx + dz * dz < 1:
        return True
    return 0 < z < 52 and abs(x - path_center(z)) < 2.6


def edge_distance(angle):
    s, c = math.sin(angle), math.cos(angle)
    r = 60.0
    while r > 8 and not in_clearing(s * r, c * r):
        r -= 0.25
    return r


def unit_rows(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


TILES = {"spruce": (0.0, 0.5), "pine": (0.5, 0.5), "birch": (0.0, 0.0), "fern": (0.5, 0.0)}


def strip(b, tile, points, width, side, normal, tint, ao):
    """Canh la: dai cong theo cac diem, dan anh mot canh (goc canh o day o anh)."""
    points, side, normal = np.asarray(points, float), np.asarray(side, float), np.asarray(normal, float)
    m = len(points)
    u0, v0 = TILES[tile]
    p, uv, col, nn = [], [], [], []
    for k in range(m):
        t = k / (m - 1)
        for s in (-0.5, 0.5):
            p.append(points[k] + side * width * s)
            uv.append((u0 + 0.004 + 0.492 * (s + 0.5), v0 + 0.004 + 0.492 * t))
            col.append((*(np.asarray(tint, float) * 128), ao * (0.55 + 0.45 * t)))
            nn.append(normal + side * s * 0.7)
    f = []
    for k in range(m - 1):
        f += [(2 * k, 2 * k + 1, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 2)]
    b.add(p, unit_rows(nn), col, f, uv, "Foliage")


def trunk(b, rng, height, r0, sides, rings, color, lean, mat, tile_u, tile_v, rough=0.0):
    t = np.linspace(0, 1, rings) ** 1.25
    a = np.linspace(0, 2 * math.pi, sides + 1)
    T, A = np.meshgrid(t, a, indexing="ij")
    ph = rng.uniform(0, 6)
    cx = lean * height * (np.sin(T * 2.2 + ph) - math.sin(ph))
    cz = lean * height * (np.cos(T * 1.9 + ph) - math.cos(ph))
    R = r0 * ((1 - T) ** 0.85 * 0.96 + 0.04)
    foot = np.exp(-T * height / 0.40)
    R = R * (1 + foot * (0.55 + 0.45 * np.cos(A * 5 + ph)) + rough * np.sin(A * 3 + T * 9))  # re noi o goc
    N = np.stack([np.cos(A), 0 * A, np.sin(A)], -1)
    P = (np.stack([cx, T * height - 0.1, cz], -1) + N * R[..., None]).reshape(-1, 3)
    i = np.arange(rings * (sides + 1)).reshape(rings, sides + 1)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    N = N.reshape(-1, 3)
    if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), N[f[0][0]]) < 0:
        f = f[:, [0, 2, 1]]
    b.add(P, N, color(T, A).reshape(-1, 3), f, np.stack([A / (2 * math.pi) * tile_u, T * height / tile_v], -1), mat)
    return lambda y: np.array([np.interp(y, t * height, cx[:, 0]), y, np.interp(y, t * height, cz[:, 0])])


UP = np.array([0, 1.0, 0])


def spruce(seed, height, whorls, per_whorl, segments, layers, widen):
    """Van sam: tang canh ru xuong, dau canh hoi vut len."""
    rng = random.Random(seed)
    b = Builder()
    near = layers > 1
    axis_at = trunk(b, rng, height, height * 0.0145, 12 if near else 6, 16 if near else 5,
                    lambda T, A: np.tile(np.array([120.0, 98, 82]), T.shape + (1,)), 0.004, "BarkSpruce", 2, 1.1)
    for k in range(whorls):
        t = min(0.985, max(0.0, (k + rng.uniform(-0.35, 0.35)) / whorls))
        y = height * (0.045 + 0.945 * t)
        reach = height * 0.215 * (1 - t) ** 0.80 * rng.uniform(0.88, 1.10) + 0.16
        n = max(4, round(per_whorl * (1 - 0.35 * t)))
        for j in range(n):
            a = 2 * math.pi * (j + rng.uniform(-0.3, 0.3)) / n + k * 1.17
            out = np.array([math.cos(a), 0, math.sin(a)])
            across = np.array([-math.sin(a), 0, math.cos(a)])
            r = reach * rng.uniform(0.74, 1.14)
            droop = rng.uniform(0.34, 0.60) * (1 - 0.95 * t)
            s = np.linspace(0, 1, segments + 1)
            pts = axis_at(y) + out * (s * r)[:, None] + UP * (r * (0.10 * s - droop * s ** 1.25 + 0.24 * s ** 3))[:, None]
            tint = rng.uniform(0.74, 1.16) * (0.86 + 0.22 * t) * np.array([rng.uniform(0.92, 1.10), 1, rng.uniform(0.9, 1.12)])
            up = unit_rows(out * 0.65 + UP * 0.75)
            for l in range(layers):
                roll = math.radians((rng.uniform(-14, 14), rng.uniform(48, 72), rng.uniform(-72, -48))[l])
                side = across * math.cos(roll) + UP * math.sin(roll)
                line = pts if l == 0 else pts[0] + (pts - pts[0]) * 0.86 - UP * 0.05 * r
                strip(b, "spruce", line, r * 0.98 * widen * (1 if l == 0 else 0.72), side, up, tint * (1 if l == 0 else 0.86), 235 if l == 0 else 190)
    top = axis_at(height * 0.93)
    for l in range(2):
        a = l * math.pi / 2 + 0.4
        strip(b, "spruce", [top, top + UP * height * 0.045, top + UP * height * 0.09], height * 0.05, (math.cos(a), 0, math.sin(a)), UP, (1.05, 1.08, 1.0), 235)
    return b


def pine(seed, height, limbs, per_limb, size, detail):
    """Thong Bac Au: than cao tro mau cam o nua tren, tan thua tung cum."""
    rng = random.Random(seed)
    b = Builder()

    def bark_tone(T, A):
        k = np.clip((T - 0.30) / 0.28, 0, 1)[..., None]
        return np.array([116.0, 96, 82]) * (1 - k) + np.array([196.0, 122, 74]) * k
    axis_at = trunk(b, rng, height, height * 0.0165, 14 if detail else 6, 20 if detail else 6, bark_tone, 0.012, "BarkPine", 1, 1.5, 0.03)
    for k in range(limbs):
        t = 0.50 + 0.485 * (k + rng.random()) / limbs
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        r = height * 0.185 * math.sin(math.pi * min(1, (t - 0.42) / 0.62) ** 0.8) * rng.uniform(0.6, 1.15) + 0.25
        out = np.array([math.cos(a), 0, math.sin(a)])
        start = axis_at(height * t)
        end = start + out * r + UP * r * rng.uniform(0.05, 0.40)
        if detail:
            log(b, rng, start, end, 0.055 * (1.35 - t) * height / 11, 0.014, 6, 5, (176, 116, 78), 0.05, cap=False, mat="BarkPine")
        for c in range(per_limb):
            base = start + (end - start) * rng.uniform(0.45, 1.0)
            d = unit_rows(out * rng.uniform(0.2, 1.0) + np.array([rng.gauss(0, 0.6), rng.uniform(0.0, 0.9), rng.gauss(0, 0.6)]))
            side = unit_rows(np.cross(d, [rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)]))
            l = size * rng.uniform(0.75, 1.25)
            strip(b, "pine", [base - d * l * 0.1, base + d * l * 0.45, base + d * l * 0.9 + UP * 0.06 * l], l * 0.95, side,
                  unit_rows(d * 0.6 + UP * 0.7), np.array([1.0, 1.02, 1.0]) * rng.uniform(0.78, 1.18), 150 + 85 * max(0, d[1]))
    return b


def birch(seed, height, limbs, per_limb, size, detail):
    """Bach duong: than trang, nhanh manh ru xuong."""
    rng = random.Random(seed)
    b = Builder()

    def bark_tone(T, A):
        k = np.clip(1 - T * height / 0.8, 0, 1)[..., None] * 0.75
        return np.array([226.0, 220, 210]) * (1 - k) + np.array([92.0, 84, 76]) * k
    axis_at = trunk(b, rng, height, height * 0.0115, 14 if detail else 6, 22 if detail else 6, bark_tone, 0.018, "BarkBirch", 1, 1.3)
    for k in range(limbs):
        t = 0.22 + 0.75 * (k + rng.random()) / limbs
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        r = height * 0.19 * max(0.15, 1 - ((t - 0.45) / 0.62) ** 2) * rng.uniform(0.7, 1.15)
        out = np.array([math.cos(a), 0, math.sin(a)])
        start = axis_at(height * t)
        end = start + out * r + UP * 0.80 * r
        if detail:
            log(b, rng, start, end, 0.034 * (1.25 - t) * height / 10 + 0.004, 0.006, 6, 6, (112, 96, 86), 0.06, cap=False, mat="BarkSpruce")
        for c in range(per_limb):
            s = 0.25 + 0.80 * (c + rng.random()) / per_limb
            base = start + (end - start) * min(s, 1.0)
            swing = unit_rows(out * rng.uniform(-0.2, 1.1) + np.array([rng.gauss(0, 0.6), 0, rng.gauss(0, 0.6)]))
            l = size * rng.uniform(0.75, 1.3)
            q = np.linspace(0, 1, 4)
            pts = base + swing * (l * 0.55 * np.sin(q * 1.4))[:, None] + UP * (l * (0.16 * q - 0.90 * q ** 1.6))[:, None]
            side = unit_rows(np.cross(pts[-1] - pts[0], [rng.gauss(0, 1), rng.gauss(0, 0.4), rng.gauss(0, 1)]))
            strip(b, "birch", pts, l * 0.92, side, unit_rows(swing * 0.7 + out * 0.4 + UP * 0.5),
                  np.array([rng.uniform(0.92, 1.14), 1.0, 0.95]) * rng.uniform(0.80, 1.16), 160 + 75 * min(1, s))
    return b


def shadow_of(tree, keep, rows, widen):
    """Ban nhe chi dung de do bong: giu nguyen than, bo canh go nho, bot canh la va lam canh con lai rong hon."""
    b = Builder()
    cards = 0
    names = {}
    for mat, faces in tree.F.items():
        for f in faces:
            names[int(f.min())] = (mat, f)
    start = 0
    trunk_done = False
    for P, N, C, U in zip(tree.P, tree.N, tree.C, tree.U):
        mat, f = names[start]
        if mat != "Foliage":
            if not trunk_done:
                b.add(P, N, C, f - start, U, mat)
                trunk_done = True
        else:
            if cards % keep == 0:
                pick = [r for r in rows if r < len(P) // 2]
                if pick[-1] != len(P) // 2 - 1:
                    pick.append(len(P) // 2 - 1)
                idx = np.array([[2 * r, 2 * r + 1] for r in pick]).ravel()
                q = P[idx].copy()
                mid = (q[0::2] + q[1::2]) / 2
                q[0::2] = mid + (q[0::2] - mid) * widen
                q[1::2] = mid + (q[1::2] - mid) * widen
                faces = []
                for k in range(len(pick) - 1):
                    faces += [(2 * k, 2 * k + 1, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 2)]
                b.add(q, N[idx], C[idx], faces, U[idx], "Foliage")
            cards += 1
        start += len(P)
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
            u = rng.random()
            at_edge = r - edge_distance(a) < 5
            kind = (2 if u < 0.30 else 1 if u < 0.46 else 0) if at_edge else (0 if u < 0.66 else 1 if u < 0.92 else 2)
            lod = 0 if r < 26 else 1 if r < 44 else 2
            scale = rng.uniform(0.62, 1.12) if kind == 0 else rng.uniform(0.85, 1.15)
            out.append((kind, lod, x, z, scale, rng.uniform(0, 360)))
    attempt(0.3, 9, 2.5, 5000)
    attempt(8, 24, 3.1, 6000)
    # Cay le trong khoang trong
    for kind, x, z, s in ((2, 6.6, 3.2, 0.72), (2, 7.5, 4.7, 0.60), (0, -10.4, 6.5, 0.42), (0, 10.6, -6.0, 0.50),
                          (0, 5.2, 21.0, 0.36), (0, -7.6, 17.5, 0.55), (2, 11.0, 17.0, 0.80), (1, -10.0, 23.0, 0.90)):
        out.append((kind, 0, x, z, s, rng.uniform(0, 360)))
    return out


def on_trail(x, z, margin):
    """Cho nay thuoc loi mon hoac trang cay cua chuong 2, khong dat da hay bui vao."""
    if z < 16 or z < 26 and x < 24:
        return False
    import build_glade
    return float(build_glade.open_land(x, z)) < margin or build_glade.in_stream(x, z)


def forest_floor():
    """Nen rung: reu, la kim, go ghe, bat dau tu mep khoang trong."""
    nrng = np.random.default_rng(3)
    b = Builder()
    na, nr = 300, 34
    import build_glade as glade
    P, C, U = [], [], []
    for i in range(na):
        a = 2 * math.pi * i / na
        e = edge_distance(a)
        for j in range(nr):
            d = (j / (nr - 1)) ** 1.7 * 42
            x, z = math.sin(a) * (e - 0.8 + d), math.cos(a) * (e - 0.8 + d)
            w = 0.5 + 0.25 * math.sin(x * 0.9 + 1.3 * math.sin(z * 0.6)) + 0.25 * math.sin(z * 1.1 + 1.7 * math.sin(x * 0.5))
            P.append((x, 0.005 + (0.06 + 0.16 * w) * float(glade.smooth(0.3, 3.2, d)), z))
            if z > 26 or x > 24 and z > 16:  # nhuong cho nen rieng cua loi mon va trang cay (build_glade.py)
                P[-1] = (x, P[-1][1] - 0.5 * float((1.0 if x > 24 else glade.smooth(28.5, 31, z)) * (1 - glade.smooth(5.5, 8.0, glade.open_land(x, z) - 6 * glade.smooth(22, 30, x)))), z)
            C.append(glade.weights(x, z, min(d, float(glade.open_land(x, z)) if z > 30 else d)))
            U.append((min(1.0, d / 2.6), 0))  # do phu: tu co chuyen dan sang nen rung
    P, C, U = np.array(P), np.array(C), np.array(U)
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
    b.add(P, unit_rows(n), C, f, U, "ForestGround")
    rng = random.Random(9)
    for _ in range(120):  # da tang phu reu
        a = rng.uniform(0, 6.2832)
        r = edge_distance(a) + rng.uniform(-0.6, 9)
        s = rng.uniform(0.18, 0.75) * (1.3 if rng.random() < 0.2 else 0.8)
        boulder(Builder() if on_trail(math.sin(a) * r, math.cos(a) * r, 1.0 + s) else b, rng, (math.sin(a) * r, s * 0.18, math.cos(a) * r), (s, s * rng.uniform(0.5, 0.8), s * rng.uniform(0.7, 1.0)), 3 if r < 22 else 2, moss=0.85)
    return b


def on_brook(x, z):
    """Goc bui nam trong long suoi cua san (build_brook.py)."""
    import build_brook as brook
    return brook.TO - 0.3 < z < brook.FROM + 0.3 and abs(float(brook.across(x, z))) < float(brook.bank(z, 1 if brook.across(x, z) > 0 else -1)) + 0.15


def undergrowth():
    """Duong xi va bui viet quat o mep rung."""
    rng = random.Random(13)
    whole = Builder()
    for _ in range(560):
        a = rng.uniform(0, 6.2832)
        r = edge_distance(a) + rng.uniform(-0.8, 1.2) + 8 * rng.random() ** 2
        b = Builder() if on_trail(math.sin(a) * r, math.cos(a) * r, 0.6) or on_brook(math.sin(a) * r, math.cos(a) * r) else whole
        c = np.array([math.sin(a) * r, 0.02, math.cos(a) * r])
        if rng.random() < 0.55:  # duong xi
            n, h = rng.randint(7, 11), rng.uniform(0.45, 0.85)
            tone = rng.uniform(0.80, 1.15)
            for k in range(n):
                yaw = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / n
                out = np.array([math.cos(yaw), 0, math.sin(yaw)])
                l = h * rng.uniform(0.8, 1.15)
                q = np.linspace(0, 1, 5)
                pts = c + out * (l * 0.85 * q ** 1.2)[:, None] + UP * (l * (1.05 * q - 0.95 * q ** 2.2))[:, None]
                strip(b, "fern", pts, l * 0.80, (-math.sin(yaw), 0, math.cos(yaw)), unit_rows(out * 0.35 + UP * 0.9),
                      np.array([1.0, 1.0, 0.95]) * tone * rng.uniform(0.9, 1.1), 235)
        else:  # viet quat
            h = rng.uniform(0.22, 0.42)
            tone = np.array(rng.choice([(0.62, 0.72, 0.62), (0.72, 0.76, 0.60), (0.86, 0.66, 0.50)])) * rng.uniform(0.85, 1.1)
            for k in range(13):
                yaw = rng.uniform(0, 6.2832)
                out = np.array([math.cos(yaw), 0, math.sin(yaw)])
                base = c + out * rng.uniform(0, 0.8) * h
                d = unit_rows(out * rng.uniform(0.1, 0.9) + UP)
                strip(b, "birch", [base, base + d * h * rng.uniform(0.8, 1.3)], h * 0.85,
                      unit_rows(np.cross(d, [rng.gauss(0, 1), 0.2, rng.gauss(0, 1)])), unit_rows(d + out * 0.3), tone, 235)
    return whole


# ---------------------------------------------------------------- Rung tren doi xa
HILLS = [((-45, 90), (55, 16, 25)), ((50, 100), (65, 21, 25)), ((110, 5), (25, 14, 65)), ((-110, -5), (25, 15, 65)), ((0, -110), (80, 17, 25))]


def far_forest():
    rng = random.Random(5)
    b = Builder()
    for (hx, hz), (rx, ry, rz) in HILLS:
        placed = 0
        while placed < 230:
            u, w = rng.uniform(-0.95, 0.95), rng.uniform(-0.95, 0.95)
            if u * u + w * w > 0.9:
                continue
            x, z = hx + u * rx, hz + w * rz
            if math.hypot(x, z) < 58:
                continue
            y = ry * math.sqrt(1 - u * u - w * w)
            slope = unit_rows([u / rx, y / (ry * ry), w / rz])
            if np.dot(slope, unit_rows([-x, 1.0 - y, -z])) < -0.12:  # suon khuat, khong bao gio thay
                continue
            conifer = rng.random() < 0.85
            h = rng.uniform(6.0, 10.0) if conifer else rng.uniform(4.5, 7.0)
            at = np.array([x, y - 0.4, z])
            tone = rng.uniform(0.72, 1.08)
            for k in range(13):
                a = k * 2.39996 + rng.uniform(-0.3, 0.3)
                out = np.array([math.cos(a), 0, math.sin(a)])
                if conifer:
                    t = k / 13
                    l = (1 - t) ** 0.8 * h * 0.27 + 0.3
                    base = at + UP * h * (0.06 + 0.90 * t)
                    strip(b, "spruce", [base - out * l * 0.4, base + out * l * 0.3 - UP * 0.12 * l, base + out * l - UP * 0.42 * l], l * 1.7,
                          (-math.sin(a), 0, math.cos(a)), unit_rows(out * 0.8 + UP * 0.6), np.array([1.0, 1.0, 1.05]) * tone, 160 + 75 * t)
                else:
                    v = unit_rows([rng.gauss(0, 1), rng.gauss(0.2, 0.8), rng.gauss(0, 1)])
                    c = at + UP * h * 0.62 + v * np.array([0.38, 0.32, 0.38]) * h * 0.75
                    l = h * 0.42
                    strip(b, "birch", [c + UP * l * 0.5, c - UP * l * 0.5], l, unit_rows(np.cross([0.1, 1, 0.1], v)),
                          unit_rows(v + UP * 0.45), np.array([1.0, 0.95, 0.9]) * tone, 190)
            placed += 1
    return b


# ---------------------------------------------------------------- Bo cong anh nho moc tu hat trong vuon
def meadow_dandelion():
    rng = random.Random(31)
    b = Builder()
    for k in range(10):
        a = k * 2.39996 + rng.uniform(-0.2, 0.2)
        out, side = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        l, lift = rng.uniform(0.085, 0.145), rng.uniform(0.10, 0.45)
        rows = 13
        p, c = [], []
        for j in range(rows):
            t = j / (rows - 1)
            w = 0.004 + 0.021 * math.sin(math.pi * min(1, t ** 1.5)) * (1.25 if j % 2 else 0.55)
            m = out * l * (t - (0.10 if j % 2 else 0)) + UP * (0.006 + l * (lift * t + 0.25 * t * (1 - t) - 0.22 * t * t))
            p += [m - side * w + UP * w * 0.25, m, m + side * w + UP * w * 0.25]
            g = np.array([96.0, 128, 52]) * rng.uniform(0.9, 1.1)
            c += [g, np.array([152.0, 160, 100]) if t > 0.25 else np.array([150.0, 100, 88]), g]
        f = []
        for j in range(rows - 1):
            q = 3 * j
            f += [(q, q + 1, q + 4), (q, q + 4, q + 3), (q + 1, q + 2, q + 5), (q + 1, q + 5, q + 4)]
        b.add(p, unit_rows(UP + out * 0.2), c, f, mat="Plant")
    h = 0.13
    ang = np.arange(6) * math.pi / 3
    ring = np.stack([np.cos(ang), 0 * ang, np.sin(ang)], 1)
    b.add(np.concatenate([ring * 0.0025, ring * 0.0020 + UP * h]), np.concatenate([ring, ring]), np.tile([150.0, 162, 100], (12, 1)),
          [x for i in range(6) for x in ((i, (i + 1) % 6, 6 + (i + 1) % 6), (i, 6 + (i + 1) % 6, 6 + i))], mat="Plant")
    for layer, (n, r, rise) in enumerate(((22, 0.023, 0.002), (18, 0.018, 0.007), (12, 0.011, 0.010))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.37 * layer + rng.uniform(-0.2, 0.2)) / n
            out, side = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            rr = r * rng.uniform(0.86, 1.08)
            base = UP * (h + 0.002)
            b.add([base, base + out * rr * 0.6 + UP * rise * 0.8 - side * 0.0021, base + out * rr + UP * rise, base + out * rr * 0.6 + UP * rise * 0.8 + side * 0.0021],
                  unit_rows(UP + out * 0.4), [(196, 140, 14), (232, 184, 22), (240, 200, 40), (232, 184, 22)], [(0, 1, 2), (0, 2, 3)], mat="Plant")
    return b


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    save = lambda b, n: b.write(os.path.join(out, n + ".lmesh"))
    walls, glass = house()
    save(walls, "env_house")
    save(glass, "env_house_glass")
    save(fence(), "env_fence")
    save(gate(), "env_gate")
    save(gate_latch(), "env_gate_latch")
    save(stool(), "env_stool")
    save(notebook(), "env_notebook")
    save(spruce(1, 13.0, 44, 8, 4, 3, 1.0), "env_spruce_0")
    save(spruce(2, 13.0, 30, 7, 2, 1, 1.25), "env_spruce_1")
    save(spruce(3, 13.0, 17, 6, 1, 1, 1.75), "env_spruce_2")
    save(pine(4, 13.5, 46, 13, 0.95, True), "env_pine_0")
    save(pine(5, 13.5, 30, 7, 1.35, True), "env_pine_1")
    save(pine(6, 13.5, 18, 4, 2.10, False), "env_pine_2")
    save(birch(7, 11.0, 78, 20, 0.70, True), "env_birch_0")
    save(birch(8, 11.0, 54, 12, 0.98, True), "env_birch_1")
    save(birch(9, 11.0, 30, 8, 1.40, False), "env_birch_2")
    # Ban do bong cua cac cay gan. Cung hat giong nen than trung khop voi cay nhin thay.
    save(shadow_of(spruce(1, 13.0, 44, 8, 4, 3, 1.0), 3, (0, 2, 4), 1.2), "env_spruce_0_shadow")
    save(shadow_of(pine(4, 13.5, 46, 13, 0.95, True), 2, (0, 2), 1.35), "env_pine_0_shadow")
    save(shadow_of(pine(5, 13.5, 30, 7, 1.35, True), 1, (0, 2), 1.0), "env_pine_1_shadow")
    save(shadow_of(birch(7, 11.0, 78, 20, 0.70, True), 2, (0, 2, 3), 1.35), "env_birch_0_shadow")
    save(shadow_of(birch(8, 11.0, 54, 12, 0.98, True), 2, (0, 2, 3), 1.35), "env_birch_1_shadow")
    import build_glade
    build_glade.register_trunks(out)
    save(solids.clear(forest_floor(), ("Foliage", "Plant")), "env_forest_floor")
    save(solids.clear(undergrowth(), ("Foliage", "Plant")), "env_undergrowth")
    save(far_forest(), "env_far_forest")
    save(meadow_dandelion(), "meadow_dandelion")
    trees = place_trees()  # build_glade.py se ghi lai danh sach nay, them rung quanh trang
    with open(os.path.join(out, "env_trees.txt"), "w") as f:
        for kind, lod, x, z, s, yaw in trees:
            f.write("env_%s_%d %.2f %.2f %.3f %.1f\n" % (KINDS[kind], lod, x, z, s, yaw))
    print("LUCENT %d cay, theo muc chi tiet: %s" % (len(trees), [sum(t[1] == k for t in trees) for k in range(3)]))
    print("LUCENT_ENVIRONMENT_OK", out)


if __name__ == "__main__":
    main()
