"""Nhung mon nho nguoi choi nhat duoc trong rung, va thu khu rung tra lai tren chiec ghe. Them bong hoa duong xi va dau chan tren loi ve nha.
Dung: python3 build_keepsakes.py -- <thu muc xuat>
Hinh lay tu chinh cac model da ve trong so (render_details.py), dat nam tren mat phang: x ngang, y len, z doc."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env
import build_glade as glade
import render_details as rd

CAUGHT = []
rd.M.object = lambda self, name: CAUGHT.append(self)


def take(build, **patch):
    """Chay mot ham dung hinh cua so, lay luoi ra thay vi dua vao Blender."""
    old = {k: getattr(rd, k) for k in patch}
    for k, v in patch.items():
        setattr(rd, k, v)
    CAUGHT.clear()
    build()
    for k, v in old.items():
        setattr(rd, k, v)
    m = CAUGHT[0]
    return np.concatenate(m.P), np.concatenate(m.C), np.concatenate(m.F)


def lay(P, C, F, size, name, out, turn=0.0, squash=1.0, up="flat"):
    """size: chieu dai lon nhat, met. up='flat': nam ngua; 'stand': dung thang."""
    Q = np.stack([P[:, 0], -P[:, 1] * squash, P[:, 2]], 1) if up == "flat" else np.stack([P[:, 0], P[:, 2], P[:, 1]], 1)
    lo, hi = Q.min(0), Q.max(0)
    Q = (Q - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * (size / (hi - lo).max())
    c, s = math.cos(turn), math.sin(turn)
    Q = np.stack([Q[:, 0] * c + Q[:, 2] * s, Q[:, 1], -Q[:, 0] * s + Q[:, 2] * c], 1)
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    g = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
    keep = np.linalg.norm(g, axis=1) > 1e-13
    T, g = T[keep], g[keep]
    n = np.zeros_like(Q)
    for a in range(3):
        np.add.at(n, T[:, a], g)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    b = env.Builder()
    shade = np.clip(150 + 105 * Q[:, 1:2] / max(Q[:, 1].max(), 1e-6) * 1.4, 0, 255)
    b.add(Q, n, np.concatenate([np.clip(C, 0, 1) * 255, shade], 1), T, mat="Feather")
    b.write(os.path.join(out, "keep_%s.lmesh" % name))


def sprig(leaves, berries, seed=4):
    """Mot nhanh viet quat ngat tay. leaves, berries: ti le con lai."""
    m, rng = rd.M(), random.Random(seed)
    green = np.array([.38, .50, .25])

    def shoot(base, ang, length, r):
        q = np.linspace(0, 1, 14)
        a = ang + .25 * np.sin(q * 5 + ang)
        pts = np.asarray(base) + np.stack([np.cumsum(np.sin(a)) * length / 14, -.03 - .05 * np.sin(q * 3), np.cumsum(np.cos(a)) * length / 14], 1)
        m.tube(pts, r * (1 - .6 * q), (.44, .48, .24), 7)
        for k in range(3, 14):
            s = 1 if k % 2 else -1
            d = np.array([math.sin(a[k] + s * .95), -.15, math.cos(a[k] + s * .95)])
            if rng.random() < leaves:
                rd.blade(m, pts[k], d, np.array([math.cos(a[k]), .25 * s, -math.sin(a[k])]), rng.uniform(.13, .19), .58, green * rng.uniform(.85, 1.2), teeth=20, bend=.10)
            if k % 3 == 1:
                b = pts[k] + np.array([-d[0] * .09, -.05, -d[2] * .09])
                m.tube([pts[k], (pts[k] + b) / 2 + np.array([0, -.02, 0]), b], [.006, .005, .008], (.46, .46, .26), 6)
                if rng.random() < berries:
                    rd.ball(m, b, .046, lambda t, a_: np.stack([.20 + .14 * np.clip(np.cos(t), 0, 1), .23 + .15 * np.clip(np.cos(t), 0, 1), .40 + .16 * np.clip(np.cos(t), 0, 1)], -1))
        return pts, a
    pts, a = shoot((0, 0, 0), .1, 1.0, .020)
    for i, s in ((5, .75), (8, -.7), (10, .6)):
        shoot(pts[i], a[i] + s, .48, .012)
    m.object("sprig")


def gnawed():
    """Qua van sam bi gam tro loi, chi con mot dum vay o ngon."""
    m, rng = rd.M(), random.Random(3)
    s = np.linspace(0, 1, 26)
    m.tube(np.stack([.02 * np.sin(s * 5), 0 * s, 1.0 * s], 1), .052 - .018 * s, (.56, .36, .22), 12)
    for k in range(150):
        t = k / 150; a = k * 2.39996
        o = np.array([math.cos(a), math.sin(a), rng.uniform(-.2, .3)])
        p = np.array([.02 * math.sin(t * 5), 0, t]) + o * .045
        l = rng.uniform(.012, .040)
        m.tube([p, p + o * l], [.014, .005], np.array([.70, .48, .30]) * rng.uniform(.7, 1.15), 5)
    for k in range(20):
        a = k * 2.39996; o = np.array([math.cos(a), math.sin(a), 0]); t = .90 + .10 * k / 20
        rd.blade(m, np.array([0, 0, t]) + o * .03, o * .5 + np.array([0, 0, 1.0]), np.array([-o[1], o[0], 0]), .13, .8, np.array([.56, .37, .22]) * rng.uniform(.85, 1.1), vein=.05, rows=7, cols=5)
    m.object("gnawed")


def pine_seedling():
    """Cay thong con moi nay, con doi ca vo hat."""
    m, rng = rd.M(), random.Random(5)
    s = np.linspace(0, 1, 14)
    stem = np.stack([.05 * np.sin(s * 2), 0 * s, s], 1)
    m.tube(stem, .020 - .005 * s, np.stack([np.array([.62, .30, .26]) * (1 - k) + np.array([.46, .54, .30]) * k for k in s]).mean(0), 9)
    for k in range(9):
        a = 2 * math.pi * k / 9; q = np.linspace(0, 1, 12)
        o = np.array([math.cos(a), math.sin(a), 0])
        m.tube(stem[-1] + o * (.62 * np.sin(q * 1.35))[:, None] + np.array([0, 0, 1.0]) * (.42 * q - .22 * q * q)[:, None], .016 * np.clip(1.02 - q ** 4, .1, 1), np.array([.40, .56, .30]) * rng.uniform(.9, 1.1), 5)
    for k in range(12):
        a = k * 2.39996; o = np.array([math.cos(a) * .3, math.sin(a) * .3, 1.0]); q = np.linspace(0, 1, 6)
        m.tube(stem[-1] + o * (.22 * q)[:, None], .010 - .007 * q, (.52, .66, .36), 4)
    rd.ball(m, stem[-1] + np.array([.10, 0, .23]), .055, (.44, .31, .22), 1, (1, .7, 1.5), 10)
    for k in range(7):                       # re va chut dat bam
        q = np.linspace(0, 1, 8); a = rng.uniform(0, 6.28); l = rng.uniform(.10, .22)
        m.tube(np.stack([math.cos(a) * l * q, math.sin(a) * l * q, -.12 * q + .02], 1), .009 * (1 - .8 * q), (.62, .48, .34), 5)
    m.object("pine")


def fern_leaf():
    """Dung chiec la cua bui duong xi trong rung: cung anh, cung dang, chi khac la da ngat xuong."""
    b = env.Builder()
    q = np.linspace(0, 1, 13)
    # Bay chech sang ngang de nam gon tren mat ghe
    along, side = np.array([.93, 0, .36]), np.array([-.36, 0, .93])
    pts = along * ((q - .5) * .34)[:, None] + np.array([0, 1.0, 0]) * (.006 + .030 * np.sin(q * math.pi) * (1 - .4 * q))[:, None] + side * (.012 * np.sin(q * 2.6))[:, None]
    env.strip(b, "fern", pts, .235, side, (0, 1.0, 0), (1.0, 1.0, .95), 245)
    s = np.linspace(0, 1, 6)
    glade.tube(b, pts[0] - along * (.085 * s)[:, None] - np.array([0, .002, 0]) * s[:, None], .0021, (112, 96, 58), 7)
    return b


def pebble(m, at, r, tone, seed):
    rng = np.random.default_rng(seed)
    a, t = np.meshgrid(np.linspace(0, math.pi, 23), np.linspace(0, 2 * math.pi, 37), indexing="ij")
    d = np.stack([np.sin(a) * np.cos(t), np.sin(a) * np.sin(t), np.cos(a)], -1)
    k = rng.normal(0, 1, (5, 3))
    bump = 1 + .05 * np.sin((d @ k.T) * 2.3 + rng.uniform(0, 6, 5)).sum(-1)
    p = np.asarray(at, float) + d * np.asarray(r, float) * bump[..., None]
    g = rng.normal(0, 1, a.shape); g[:, -1] = g[:, 0]
    band = np.exp(-((d @ (k[0] / np.linalg.norm(k[0])) - .2) / .05) ** 2)[..., None]
    c = np.asarray(tone) * (1 + .09 * g)[..., None]
    m.grid(p, c * (1 - .55 * band) + np.array([.80, .78, .74]) * .55 * band)


def stones(n):
    m = rd.M()
    y = 0.0
    for k, (r, tone) in enumerate((((.50, .24, .40), (.42, .42, .41)), ((.36, .19, .30), (.50, .45, .39)), ((.23, .14, .20), (.36, .38, .41)))[:n]):
        y += r[1]
        pebble(m, (.04 * math.sin(k * 2.0), -y, .03 * math.cos(k * 3.0)), r, tone, 7 + k)
        y += r[1] * .93
    m.object("stones")


def fern_flower():
    """Bong hoa duong xi trong chuyen xua: sau canh mong nhat, nhuy vang. Goc o de hoa, mo len tren."""
    b = env.Builder()
    rng = random.Random(1)
    for ring, (n, l, w, lift) in enumerate(((6, .034, .015, .45), (6, .026, .012, .85))):
        for k in range(n):
            a = 2 * math.pi * (k + .5 * ring) / n
            o, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            x, y = np.meshgrid(np.linspace(0, 1, 11), np.linspace(-1, 1, 7), indexing="ij")
            half = w * .5 * np.sin(math.pi * np.clip(x * .9 + .06, 0, 1) ** .8) ** .8
            p = o * (l * x * math.cos(lift))[..., None] + s * (half * y)[..., None] + np.array([0, 1.0, 0]) * (l * (x * math.sin(lift) + .25 * np.sin(x * 2.8)) - .15 * half * y * y)[..., None]
            c = np.array([236.0, 238, 226]) - np.array([40.0, 22, 60]) * (1 - x[..., None]) - 12 * np.exp(-(y / .15) ** 2)[..., None]
            glade.grid(b, p, c)
    for k in range(16):
        a, l = k * 2.4, rng.uniform(.010, .016)
        d = np.array([math.cos(a) * .45, 1.0, math.sin(a) * .45])
        glade.tube(b, np.array([0, 0, 0]) + d * np.linspace(0, l, 4)[:, None], .00035, (222, 210, 150), 4)
        glade.tube(b, d * np.linspace(l, l + .0022, 3)[:, None], .0010, (236, 190, 70), 5)
    glade.tube(b, np.array([[0, -.16, 0], [.006, -.08, .002], [0, 0, 0]]), .0013, (120, 134, 72), 6)
    return b


def home_track(name, points, step, out, deck=False, end=None):
    """Dau chan hai mong di doc loi ve nha. points: (x, z). deck: ban bun in tren van go."""
    b = env.Builder()
    rng = random.Random(len(points) * 7 + int(step * 100))
    marks = [(p, d) for p, d in glade.along(np.array(points, float), step)]
    if end:
        marks = marks[:-1] + end
    m = 17 if not deck else 5
    u, v = np.meshgrid(np.linspace(-1, 1, m), np.linspace(-1, 1, m), indexing="ij")
    i = np.arange(m * m).reshape(m, m)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    prints = [glade.cv2.GaussianBlur(glade.hoof(k)[0], (0, 0), 3) for k in range(4)]
    for k, (p, d) in enumerate(marks):
        d = np.asarray(d, float)
        side = np.array([d[1], -d[0]]) * (.11 if k % 2 else -.11)
        c = np.asarray(p, float) + side + np.array([rng.gauss(0, .02), rng.gauss(0, .02)])
        yaw = math.atan2(d[0], d[1]) + rng.uniform(-.10, .10)
        kind, h = rng.randrange(4), glade.HOOF_HALF
        x = c[0] + (u * math.cos(yaw) + v * math.sin(yaw)) * h
        z = c[1] + (-u * math.sin(yaw) + v * math.cos(yaw)) * h
        lift = 0 * u if deck else glade.cv2.remap(prints[kind], ((u + 1) / 2 * 511).astype(np.float32), ((1 - v) / 2 * 511).astype(np.float32), glade.cv2.INTER_LINEAR)
        base = floor_at(c[0], c[1]) if deck else bed_at(x, z)
        G = np.stack([x, base + .005 + lift * 1.15, z], -1)
        n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
        n = n / np.linalg.norm(n, axis=-1, keepdims=True) * np.sign(n[..., 1:2])
        P = G.reshape(-1, 3)
        f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        if np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]])[1] < 0:
            f = f[:, [0, 2, 1]]
        tone = rng.uniform(205, 250) * (max(.45, .85 - .05 * k) if deck else 1)     # tren van go bun nhat dan
        tu, tv = ((u + 1) / 2 + kind % 2) / 2, ((v + 1) / 2 + kind // 2) / 2
        b.add(P, n.reshape(-1, 3), (math.sin(yaw) * 127 + 128, math.cos(yaw) * 127 + 128, 0, tone), f, np.stack([tu, tv], -1).reshape(-1, 2), "Track")
    b.write(os.path.join(out, name + ".lmesh"))


BED = {}


def bed_at(x, z):
    """Do cao u dat, xap xi PlantBed.HeightAt; dau chan chi dat o chan u nen sai vai mm khong sao."""
    d = np.hypot(x, z - 1.35)
    t = np.clip((d - .05) / .30, 0, 1)
    return .06 * (1 - t * t * (3 - 2 * t))


def floor_at(x, z):
    if z < -7.38:
        return .516
    return .456 if z < -7.10 else .306 if z < -6.82 else .156


def tracks_to_stone(out):
    """Dem dau: tu cong toi tang da lom (OfferingStone: -.42, 5.30), dung lai ben mep da roi quay ra. Dem sau moi di qua da, ve phia nha."""
    home_track("home_track_1", [(-2.0, 9.7), (-1.92, 8.3), (-1.72, 7.1), (-1.45, 6.2), (-1.33, 5.72), (-1.36, 5.45), (-1.55, 5.50), (-1.85, 6.05), (-2.20, 7.2), (-2.34, 8.4), (-2.30, 9.6)], .62, out)
    home_track("home_track_2", [(-1.40, 4.95), (-1.66, 4.3), (env.path_center(3.6), 3.6), (env.path_center(2.7), 2.7), (env.path_center(1.9), 1.9)], .74, out)


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    four = lambda m, at, normal, size, rng, count=3, green=(.36, .52, .24): TREFOIL(m, at, normal, size, rng, 4, green)
    TREFOIL = rd.trefoil
    gold = lambda C: np.where((C[:, 1:2] > C[:, 0:1]), np.array([.86, .66, .20]) * (C.mean(1, keepdims=True) / .43), C)
    lay(*take(rd.clover_leaf), .046, "clover", out, .3)
    lay(*take(rd.clover_leaf, trefoil=four), .046, "clover_back", out, .3)
    lay(*take(lambda: sprig(.95, 1)), .105, "bilberry", out, 1.2)
    lay(*take(lambda: sprig(.30, 0)), .105, "bilberry_back", out, 1.2)
    lay(*take(lambda: rd.cone("spruce")), .115, "spruce", out, 1.35)
    lay(*take(gnawed), .105, "spruce_back", out, 1.35)
    lay(*take(lambda: rd.cone("pine")), .056, "pine", out, 1.0)
    lay(*take(pine_seedling), .072, "pine_back", out, 0, up="stand")
    fern_leaf().write(os.path.join(out, "keep_fern.lmesh"))
    P, C, F = take(rd.crozier)
    lay(P, C, F, .11, "fern_back", out, 1.45)
    P, C, F = take(rd.birch_leaf)
    lay(P, C, F, .062, "birch", out, .9)
    lay(P, gold(C), F, .062, "birch_back", out, .9)
    lay(*take(rd.myosotis), .125, "forget", out, 1.35)
    lay(*take(rd.linnea), .120, "forget_back", out, .1)
    lay(*take(lambda: stones(1)), .050, "stone", out, .4)
    lay(*take(lambda: stones(3)), .056, "stone_back", out, .4)
    fern_flower().write(os.path.join(out, "keep_fern_flower.lmesh"))

    path = lambda z0, z1: [(env.path_center(z), z) for z in np.linspace(z0, z1, 9)]
    tracks_to_stone(out)
    home_track("home_track_3", path(1.4, -3.0), .78, out, end=None)
    home_track("home_track_4", path(-3.5, -6.3), .78, out)
    home_track("home_track_bed", [(-.33, 1.75), (-.27, 1.34)], .20, out)
    home_track("home_track_5", [(-2.0, -6.70), (-2.0, -7.7), (-1.5, -8.3), (-.6, -8.45), (.30, -8.62)], .56, out, deck=True)
    print("LUCENT_KEEP_OK")


if __name__ == "__main__":
    main()
