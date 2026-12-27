"""Dung va chup cac chi tiet thuc vat de ve trong so: anh mau va anh phap tuyen, nen trong suot.
Dung: python3 render_details.py <thu muc parts .lmesh> <thu muc xuat> [ten ...]"""
import math
import random
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

PARTS, OUT, ONLY = (sys.argv[1], sys.argv[2], sys.argv[3:]) if __name__ == "__main__" else ("", "", [])


class M:
    def __init__(self):
        self.P, self.C, self.F, self.n = [], [], [], 0

    def add(self, p, c, f):
        p = np.asarray(p, float).reshape(-1, 3)
        self.P.append(p)
        self.C.append(np.broadcast_to(np.asarray(c, float), p.shape))
        self.F.append(np.asarray(f, int).reshape(-1, 4) + self.n)
        self.n += len(p)

    def grid(self, p, c):
        """p: mang (a, b, 3)"""
        a, b = p.shape[:2]
        i = np.arange(a * b).reshape(a, b)
        f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        self.add(p.reshape(-1, 3), np.asarray(c, float).reshape(-1, 3) if np.ndim(c) > 1 else c, f)

    def tube(self, pts, radii, color, sides=12):
        pts = np.asarray(pts, float)
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        ref = np.array([0.3, 1, 0.2])
        u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True)
        v = np.cross(t, u)
        a = np.linspace(0, 2 * math.pi, sides + 1)
        r = np.asarray(radii, float)[:, None, None]
        self.grid(pts[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]), color)

    def object(self, name):
        me = bpy.data.meshes.new(name)
        P, C, F = np.concatenate(self.P), np.concatenate(self.C), np.concatenate(self.F)
        me.from_pydata(P.tolist(), [], F.tolist())
        return finish(me, C)


def finish(me, C):
    ca = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1) ** 2.2, np.ones((len(C), 1))], 1).astype("f4").ravel())
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(COLOR)
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def part(name, matrix=None):
    d = open("%s/dandelion_%s.lmesh" % (PARTS, name), "rb").read()
    _, nv, ni = struct.unpack("<iii", d[4:16])
    P = np.frombuffer(d, "<f4", nv * 3, 16).reshape(-1, 3)
    C = np.frombuffer(d, "u1", nv * 4, 16 + nv * 24).reshape(-1, 4)[:, :3] / 255
    F = np.frombuffer(d, "<i4", ni, 16 + nv * 28).reshape(-1, 3)[:, ::-1]
    me = bpy.data.meshes.new(name)
    me.from_pydata(P[:, [0, 2, 1]].tolist(), [], F.tolist())
    o = finish(me, C)
    if matrix is not None:
        o.matrix_world = matrix
    return o


R = lambda deg, ax: Matrix.Rotation(math.radians(deg), 4, ax)
T = lambda x, y, z: Matrix.Translation((x, y, z))


def dandelion():
    rng = random.Random(3)
    L = [.112, .134, .15, .166, .152, .16, .142, .15, .128, .134, .112, .118, .096, .084, .068]
    for i, l in enumerate(L):
        part("leaf_%d" % (i % 4 + 1), R(-(i * 137.5 + rng.uniform(-14, 14)), "Z") @ R(8 + i * 3.4, "X") @ R(rng.uniform(-12, 12), "Y") @ Matrix.Scale(l, 4))
    for lean, az, h, ball in ((4, 20, .235, 1), (17, -78, .150, 0), (13, 95, .085, 2)):
        B = R(-az, "Z") @ R(-lean, "X")
        part("stem", B @ Matrix.Diagonal((1.1, 1.1, h, 1)))
        H = B @ T(0, 0, h)
        if ball != 1:
            part("closed" if ball == 0 else "bud", H @ Matrix.Scale(1.15, 4))
            continue
        part("receptacle", H)
        low = math.cos(math.radians(142))
        for k in range(120):
            if k % 17 in (3, 4) and k > 40:
                continue
            u = 1 - (k + .5) / 120 * (1 - low); a = k * 2.39996; r = math.sqrt(1 - u * u)
            d = Vector((math.cos(a) * r, math.sin(a) * r, u)).normalized()
            part("seed", H @ T(d.x * .005, d.y * .005, .0022 + d.z * .0038) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
    m = M()  # re coc an sau
    nrng = np.random.default_rng(4)
    s = np.linspace(0, 1, 40)
    main = np.stack([0.010 * np.sin(s * 5.1) * s, 0 * s, 0.003 - 0.135 * s], 1)
    m.tube(main, 0.0085 * (1 - s) ** 0.8 * (1 + 0.06 * np.sin(s * 60)) + 0.0004, (.52, .38, .25))
    for k in range(17):
        q = int(4 + k * 2.1)
        side = 1 if k % 2 else -1
        l = nrng.uniform(.016, .046) * (1.1 - q / 45)
        t = np.linspace(0, 1, 12)
        m.tube(main[q] + np.stack([side * l * t, nrng.uniform(-.3, .3) * l * t, -l * (0.35 * t + 0.5 * t * t) + 0.003 * np.sin(t * 9 + k)], 1), 0.0014 * (1 - t) + 0.00025, (.58, .44, .30), 6)
    m.object("root")
    return (0, 0, .055), .43, .17


def leaf():
    part("leaf_2", R(90, "X"))
    return (0, 0, .5), 1.12, 0


def seed():
    part("seed", T(0, 0, 0))
    return (0, 0, .0085), .0215, 0.05


def cone(kind):
    m = M()
    rng = random.Random(7)
    spruce = kind == "spruce"
    n = 170 if spruce else 74
    H, W = (1.0, 0.155) if spruce else (0.62, 0.21)
    for k in range(n):
        t = (k + .5) / n
        a = k * 2.39996 + rng.uniform(-.05, .05)
        if spruce:
            z = H * (1 - t) ** 1.0
            rad = W * math.sin(math.pi * min(1, 0.10 + 0.86 * t) ) ** 0.55
            l, w, flare = 0.115, 0.085, 0.16
        else:
            z = H * (1 - t)
            rad = W * (0.25 + 0.95 * math.sin(math.pi * (0.06 + 0.62 * (1 - t) ** 0.8 + 0.16))) * (1 - 0.72 * (1 - t) ** 3)
            l, w, flare = 0.155, 0.135, 0.62
        out = np.array([math.cos(a), math.sin(a), 0]); ac = np.array([-math.sin(a), math.cos(a), 0]); dn = np.array([0, 0, -1.0 if spruce else 1.0])
        u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 7), indexing="ij")
        wide = w * np.clip(np.sin(math.pi * (0.22 + 0.74 * u)) ** 0.8, 0.03, 1) * 0.5
        tip = (u ** 8) * (0.012 * np.cos(v * 9) if spruce else 0)
        lift = flare * l * u ** 2 - 0.10 * w * v ** 2 + (0 if spruce else 0.030 * np.exp(-((u - .80) / .10) ** 2 - (v / .5) ** 2))
        p = (out * rad * 0.72)[None, None] + out * (rad * 0.28 * np.clip(u * 3, 0, 1) + lift)[..., None] + ac * (v * wide)[..., None] + dn * (l * (u - 0.35) + tip)[..., None]
        p[..., 2] += z
        base = np.array([.60, .39, .22]) if spruce else np.array([.56, .43, .31])
        shade = (0.62 + 0.55 * u) * rng.uniform(.85, 1.12)
        m.grid(p, (base * shade[..., None]))
    m.tube([(0, 0, -0.02), (0, 0, H * .5), (0, 0, H * .98)], [W * .55, W * .6, W * .08], (.22, .14, .09))
    top = H if spruce else -0.0
    s = np.linspace(0, 1, 10)
    zz = H + .13 * s if spruce else -.02 - .11 * s
    m.tube(np.stack([.03 * s * s, 0 * s, zz], 1), .020 - .004 * s, (.40, .28, .19))
    m.object("cone")
    return (0, 0, (H + .08) / 2 if spruce else H / 2 + .02), H * (1.22 if spruce else 1.75), 0.05


def catkin():
    m = M()
    rng = random.Random(9)
    for cx, length, lean in ((0, 1.0, .03), (.23, .80, .07)):
        axis = lambda q: np.array([cx + lean * math.sin(q * 2.2), 0, 1.0 - length * q])
        for k in range(210):
            t = (k + .5) / 210
            a = k * 2.39996
            r = .062 * math.sin(math.pi * min(1, .12 + .84 * t)) ** .5
            out = np.array([math.cos(a), math.sin(a), 0]); ac = np.array([-math.sin(a), math.cos(a), 0])
            u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(-1, 1, 5), indexing="ij")
            p = axis(t) + out * (r * .7 + .034 * u ** 1.5)[..., None] + ac * (v * .020 * np.sin(math.pi * (.25 + .7 * u)))[..., None] + np.array([0, 0, -1.]) * (.046 * u)[..., None]
            c = np.array([.66, .60, .30]) * rng.uniform(.75, 1.15)
            m.grid(p, c * (0.6 + .5 * u)[..., None])
        m.tube([axis(q) for q in np.linspace(0, 1, 12)], [.045] * 12, (.35, .30, .14))
        m.tube([axis(0), axis(0) + np.array([(.10 - cx) * .5, 0, .09]), np.array([.10, 0, 1.16])], [.011, .012, .014], (.36, .24, .18))
    m.object("catkin")
    return (.1, 0, .57), 1.28, 0.05


def linnea():
    """Linnaea borealis: than bo sat reu, la tron moc doi, cuong manh che doi, hai chuong hong ru xuong. Don vi: m."""
    m = M()
    rng = random.Random(12)
    stem, green = (.50, .30, .22), np.array([.30, .43, .20])
    crawl = lambda q: np.array([-.085 + .17 * q, .006 * math.sin(q * 9), .004 + .003 * math.sin(q * 13)])
    m.tube([crawl(q) for q in np.linspace(0, 1, 50)], [.00065] * 50, stem, 8)

    def round_leaf(at, yaw, lift, size):
        u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 11), indexing="ij")
        width = np.sin(math.pi * np.clip(u * .96 + .02, 0, 1)) ** .62 * .43
        tooth = 1 + .055 * np.clip(u - .45, 0, 1) * 2 * np.cos(u * 34) * (np.abs(v) > .8)
        x, y = u, v * width * tooth
        z = .10 * np.sin(u * 2.6) - .16 * v ** 2 * width - .05 * np.exp(-(v / .12) ** 2) + .012 * np.cos(u * 26 + np.abs(v) * 5) * (1 - np.exp(-(v / .3) ** 2))
        p = np.stack([x, y, z], -1) * size
        cl, sl, cy, sy = math.cos(lift), math.sin(lift), math.cos(yaw), math.sin(yaw)
        q = np.stack([p[..., 0] * cl - p[..., 2] * sl, p[..., 1], p[..., 0] * sl + p[..., 2] * cl], -1)
        q = np.stack([q[..., 0] * cy - q[..., 1] * sy, q[..., 0] * sy + q[..., 1] * cy, q[..., 2]], -1) + at
        vein = np.exp(-(v / .09) ** 2)[..., None]
        m.grid(q, green * rng.uniform(.85, 1.2) * (1 - vein * .1) + vein * np.array([.18, .18, .10]) * .5)
    for k in range(8):
        q = .05 + .125 * k + rng.uniform(-.02, .02)
        for s in (-1, 1):
            round_leaf(crawl(q), s * math.radians(rng.uniform(55, 95)) + .2, math.radians(rng.uniform(18, 40)), rng.uniform(.012, .017))

    def bell(at, yaw, tilt, size):
        a = np.linspace(0, 2 * math.pi, 51)
        t = np.linspace(0, 1, 16)
        for inner in (0, 1):
            A, Q = np.meshgrid(a, t)
            lobe = (.5 + .5 * np.cos(5 * A)) ** .7
            r = (.10 + .10 * np.clip(Q * 5, 0, 1) + .32 * Q ** 1.9) * (1 + .22 * Q ** 6 * lobe) - inner * .012
            z = -Q * (1 + .20 * lobe * Q ** 3) + .10 * Q ** 7 * lobe
            p = np.stack([np.cos(A) * r, np.sin(A) * r, z], -1) * size
            ct, st, cy, sy = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
            p = np.stack([p[..., 0] * ct - p[..., 2] * st, p[..., 1], p[..., 0] * st + p[..., 2] * ct], -1)
            p = np.stack([p[..., 0] * cy - p[..., 1] * sy, p[..., 0] * sy + p[..., 1] * cy, p[..., 2]], -1) + at
            k = Q[..., None]
            outer = np.array([.97, .80, .84]) * (1 - k * .15) + np.array([.02, .05, .03]) * k
            deep = np.array([.80, .30, .46]) * (1 - k) + np.array([.95, .72, .80]) * k
            streak = (.5 + .5 * np.cos(10 * A))[..., None] ** 4
            m.grid(p, (deep if inner else outer) * (1 - .10 * streak))
        e = np.linspace(0, 1, 6)
        m.tube(np.asarray(at) + np.stack([0 * e, 0 * e, (.05 + .16 * (1 - e)) * size], 1), (.085 * np.sin(math.pi * (.2 + .7 * e))) * size, (.42, .46, .22), 10)
    for bx, h, bend in ((-.030, .066, -.006), (.040, .052, .007)):
        t = np.linspace(0, 1, 24)
        pts = np.stack([bx + bend * t ** 2, .002 * np.sin(t * 3), .004 + h * t], 1)
        m.tube(pts, [.00055] * 24, stem, 8)
        for s in (-1, 1):
            q = np.linspace(0, 1, 14)
            arm = pts[-1] + np.stack([s * .0125 * q, -.002 * q * s, .0075 * np.sin(q * 2.35)], 1)
            m.tube(arm, [.00042] * 14, stem, 8)
            bell(arm[-1] - np.array([0, 0, .0018]), 0 if s > 0 else math.pi, math.radians(-16), .0122)
            round_leaf(pts[-1], 0 if s > 0 else math.pi, math.radians(20), .0032)
        for s in (-1, 1):
            round_leaf(pts[4], (0 if s > 0 else math.pi) + rng.uniform(-.4, .4), math.radians(24), .0125)
    m.object("linnea")
    return (0, 0, .036), .100, .26


def fruit():
    """Qua linnea phong to: nho, co long dinh, bam vao long thu."""
    m = M()
    a, t = np.linspace(0, 2 * math.pi, 37), np.linspace(0, 1, 24)
    Q, A = np.meshgrid(t, a, indexing="ij")
    r = .30 * np.sin(math.pi * np.clip(Q * .97 + .015, 0, 1)) ** .75
    m.grid(np.stack([np.cos(A) * r, np.sin(A) * r, 1 - Q], -1), (.62, .48, .26))
    rng = random.Random(2)
    for k in range(230):
        q = rng.uniform(.05, .95); b = k * 2.39996; r0 = .30 * math.sin(math.pi * q) ** .75
        o = np.array([math.cos(b), math.sin(b), 0]); s = np.linspace(0, 1, 6); l = rng.uniform(.10, .17)
        m.tube(np.array([0, 0, 1 - q]) + o * r0 + o * (l * s)[:, None] + np.array([0, 0, 1.]) * (l * (.5 - q) * 1.2 * s)[:, None], .006 - .003 * s, (.50, .30, .20), 5)
        m.tube([np.array([0, 0, 1 - q + l * (.5 - q) * 1.2]) + o * (r0 + l) + d for d in (np.array([0, 0, -.009]), np.zeros(3), np.array([0, 0, .009]))], [.004, .013, .004], (.72, .38, .26), 6)
    s = np.linspace(0, 1, 8)
    m.tube(np.stack([.05 * s, 0 * s, 1 + .35 * s], 1), .018 - .004 * s, (.42, .30, .20))
    m.object("fruit")
    return (0, 0, .62), 1.62, 0.05


def myosotis():
    """Luu ly nuoc phong to: hai chum hoa cuon, nu hong, hoa no xanh mat vang."""
    m = M()
    rng = random.Random(15)
    green = np.array([.36, .48, .25])

    def flower(at, face, size, bud=False):
        up = np.array(face, float); up /= np.linalg.norm(up)
        u = np.cross(up, [.2, 1, .3]); u /= np.linalg.norm(u)
        v = np.cross(up, u)
        if bud:
            a, t = np.meshgrid(np.linspace(0, 2 * math.pi, 11), np.linspace(0, 1, 8))
            q = np.sin(math.pi * np.clip(t * .94 + .03, 0, 1)) ** .8 * .42
            p = at + size * (np.cos(a) * q)[..., None] * u + size * (np.sin(a) * q)[..., None] * v + (size * 1.5 * t)[..., None] * up
            k = t[..., None]
            m.grid(p, np.array([.42, .50, .30]) * (1 - k) + np.array([.88, .56, .72]) * k)
            return
        t0 = rng.uniform(0, 6.28)
        for k in range(5):
            a = t0 + k * 1.2566
            d, n = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
            x, y = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 9), indexing="ij")
            w = .10 + .46 * np.sin(math.pi * np.clip(x, 0, 1) ** .9 * .62) ** 1.1 * np.sqrt(np.clip(1 - np.clip((x - .62) / .40, 0, 1) ** 2, 0, 1)) + .0
            h = .10 * np.sin(x * 2.4) - .05 * y ** 2 + .015 * np.cos(y * 7) * x
            p = at + size * ((.14 + .92 * x)[..., None] * d + (y * w)[..., None] * n + h[..., None] * up)
            c = np.array([.46, .66, .92]) * (1 - .10 * np.abs(y))[..., None]
            white = np.exp(-((x - .06) / .10) ** 2)[..., None]
            m.grid(p, c * (1 - white) + np.array([.97, .95, .88]) * white)
        a, t = np.meshgrid(np.linspace(0, 2 * math.pi, 15), np.linspace(0, 1, 5))
        p = at + size * (.19 * np.cos(a) * (1 - .55 * t ** 2))[..., None] * u + size * (.19 * np.sin(a) * (1 - .55 * t ** 2))[..., None] * v + (size * .15 * t)[..., None] * up
        m.grid(p, (.92, .72, .18))

    def lance(at, yaw, length, up):
        x, y = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 7), indexing="ij")
        w = .150 * np.sin(math.pi * np.clip(x * .93 + .05, 0, 1)) ** .8
        d, n = np.array([math.cos(yaw), math.sin(yaw), 0]), np.array([-math.sin(yaw), math.cos(yaw), 0]) * .55 + np.array([-math.copysign(.45, math.cos(yaw)), 0, .80])
        p = at + length * (x[..., None] * d * math.cos(up) + (y * w)[..., None] * n + (x * math.sin(up) - .42 * x ** 2 - .05 * np.exp(-(y / .15) ** 2))[..., None] * np.array([0, 0, 1.]))
        m.grid(p, green * (1.0 + .22 * np.exp(-(y / .12) ** 2) - .12 * x)[..., None] * rng.uniform(.9, 1.1))
    t = np.linspace(0, 1, 30)
    stem = np.stack([.05 * np.sin(t * 2.4), 0 * t, t], 1)
    m.tube(stem, .013 - .005 * t, green, 12)
    for k, (q, yaw) in enumerate(((.05, .35), (.13, 2.9), (.24, -.15), (.36, 3.3), (.50, .25), (.63, 2.8), (.76, .1))):
        lance(stem[int(q * 29)], yaw, .36 - .022 * k, .75)
    for s, big in ((1, 1.0), (-1, .82)):
        q = np.linspace(0, 1, 40)
        ang = 1.15 - 3.9 * q ** 2.6
        step = .52 * big / 40
        x = np.cumsum(np.cos(ang) * step) * s
        z = np.cumsum(np.sin(ang) * step)
        cy = stem[-1] + np.stack([x, 0 * x, z], 1)
        m.tube(cy, .0075 - .004 * q, green * 1.05, 9)
        for k, f in enumerate((.16, .28, .40, .52, .64, .73, .81, .88, .94)):
            i = int(f * 39)
            side = (-1) ** k
            out = np.array([-math.sin(ang[i]) * s, -.55, math.cos(ang[i])]) + np.array([.25 * side, 0, 0])
            at = cy[i] + out / np.linalg.norm(out) * (.055 if k < 5 else .022)
            m.tube([cy[i], (cy[i] + at) / 2 + np.array([0, 0, .004]), at], [.004, .0035, .005], green, 7)
            if k < 5:
                flower(at, out + np.array([0, -.75, .25]), .060 - .003 * k)
            else:
                flower(at, out, .030 - .004 * (k - 5), True)
    m.object("myosotis")
    return (.06, 0, .62), 1.50, .05


def blade(m, at, along, across, length, wide, color, vein=.25, bend=.12, cup=.10, teeth=0, rows=17, cols=11, pw=.8, split=0):
    """Mot phien la: doc theo along, ngang theo across, co gan giua sang, gan phu va rang cua."""
    along, across = np.asarray(along, float), np.asarray(across, float)
    along = along / np.linalg.norm(along)
    across = across - along * (across @ along); across /= np.linalg.norm(across)
    up = np.cross(along, across)
    x, y = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, cols), indexing="ij")
    w = wide * .5 * np.sin(math.pi * np.clip(x * .95 + .03, 0, 1) ** pw) ** .85
    w = w * (1 + (.10 * np.abs(np.mod(x * teeth, 1) - .5) * 2 * (np.abs(y) > .8) if teeth else 0))
    side = np.exp(-((np.mod(x * 7 - np.abs(y) * 1.1, 1) - .5) / .13) ** 2) * (np.abs(y) > .08)
    p = np.asarray(at, float) + length * (x[..., None] * along + (y * w)[..., None] * across + (bend * np.sin(x * 2.6) - bend * x - cup * np.abs(y) ** 1.6 * w * 2 - .010 * side)[..., None] * up)
    mid = np.exp(-(y / .10) ** 2)
    m.grid(p, np.asarray(color, float) * (1 + vein * mid - .10 * side + .06 * np.abs(y))[..., None])


def ball(m, at, r, color, flat=1.0, stretch=(1, 1, 1), n=18):
    a, t = np.meshgrid(np.linspace(0, 2 * math.pi, n + 1), np.linspace(0, math.pi, n // 2 + 2))
    q = np.stack([np.cos(a) * np.sin(t), np.sin(a) * np.sin(t), np.cos(t) * flat], -1) * r * np.asarray(stretch, float)
    m.grid(q + np.asarray(at, float), np.broadcast_to(np.asarray(color, float), q.shape) if np.ndim(color) == 1 else color(t, a))


def trefoil(m, at, normal, size, rng, count=3, green=(.36, .52, .24)):
    """La co ba la: ba la chet tron, dau hoi lom, vet trang hinh chu V."""
    up = np.asarray(normal, float); up /= np.linalg.norm(up)
    u = np.cross(up, [.1, 1, .2]); u /= np.linalg.norm(u)
    v = np.cross(up, u)
    t0 = rng.uniform(0, 6.28)
    for k in range(count):
        a = t0 + k * 2 * math.pi / count
        d, n = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
        x, y = np.meshgrid(np.linspace(0, 1, 19), np.linspace(-1, 1, 15), indexing="ij")
        half = (.52 if count == 3 else .44) * np.sin(math.pi * np.clip(x * .80 + .02, 0, 1)) ** .8
        reach = x * (1 - .10 * np.exp(-(y / .28) ** 2) * x ** 4)
        lift = .16 * np.sin(x * 2.2) - .10 * np.exp(-(y / .10) ** 2) * (x < .97) + .08 * np.abs(y) * half
        p = np.asarray(at, float) + size * ((.03 + .97 * reach)[..., None] * d + (y * half)[..., None] * n + lift[..., None] * up)
        mark = np.exp(-((x - (.62 - .26 * np.abs(y))) / .055) ** 2) * (np.abs(y) < .92)
        vein = .5 + .5 * np.cos((x * 11 - np.abs(y) * 5) * 2.2)
        c = np.asarray(green) * (1 - .10 * vein)[..., None]
        m.grid(p, c * (1 - .75 * mark[..., None]) + np.array([.80, .86, .70]) * .75 * mark[..., None])


def clover():
    """Trifolium repens: than bo ben re, la ba chet, hoa trang hinh cau."""
    m, rng = M(), random.Random(5)
    q = np.linspace(0, 1, 50)
    runner = np.stack([-.62 + 1.24 * q, .04 * np.sin(q * 7), .035 + .02 * np.sin(q * 11)], 1)
    m.tube(runner, .012 - .003 * q, (.52, .46, .28), 9)
    for k in range(9):
        i = int(3 + k * 5.2)
        for r in range(2):
            t = np.linspace(0, 1, 9)
            m.tube(runner[i] + np.stack([.05 * rng.uniform(-1, 1) * t, 0 * t, -.13 * t * rng.uniform(.6, 1.2)], 1), .0035 * (1 - .8 * t), (.60, .48, .34), 5)
    for k, (x, h, lean, face) in enumerate(((-.52, .36, -.10, -.4), (-.34, .54, -.13, -.3), (-.16, .33, .06, .1), (-.02, .62, -.02, -.1), (.20, .40, .06, .3), (.36, .58, .12, .35), (.50, .34, .10, .5))):
        i = int((x + .62) / 1.24 * 49)
        t = np.linspace(0, 1, 20)
        st = runner[i] + np.stack([lean * t ** 1.5, -.03 * t, h * t], 1)
        m.tube(st, .0065 - .002 * t, (.44, .54, .30), 8)
        trefoil(m, st[-1], (face * .8, -.85, .75), .185 if k % 2 else .16, rng)
    for x, h, lean, old in ((-.24, .80, -.10, 0), (.16, .92, .06, 0), (.44, .72, .15, 1)):
        i = int((x + .62) / 1.24 * 49)
        t = np.linspace(0, 1, 20)
        st = runner[i] + np.stack([lean * t ** 1.4, 0 * t, h * t], 1)
        m.tube(st, .0075 - .002 * t, (.44, .52, .30), 8)
        top = st[-1] + np.array([0, 0, .055])
        for j in range(64):
            f = 1 - 1.75 * (j + .5) / 64
            a = j * 2.39996
            o = np.array([math.cos(a) * math.sqrt(1 - f * f), math.sin(a) * math.sqrt(1 - f * f), f])
            drop = f < -.25 or old and f < .35      # hoa da duoc thu phan thi gap xuong
            d = o + np.array([0, 0, -1.7 if drop else .75])
            d /= np.linalg.norm(d)
            c0, c1 = ((.62, .52, .38), (.74, .62, .50)) if drop else ((.84, .80, .66), (.97, .95, .90))
            s = np.linspace(0, 1, 6)
            r = .013 * np.sin(math.pi * (.2 + .66 * s))
            base = top + o * .030
            m.tube(base + d * (.082 * s)[:, None], r, tuple(np.array(c0) * .5 + np.array(c1) * .5), 6)
    m.object("clover")
    return (0, 0, .48), 1.42, .10


def clover_leaf():
    m, rng = M(), random.Random(2)
    t = np.linspace(0, 1, 16)
    m.tube(np.stack([.06 * np.sin(t * 2), 0 * t, -1.0 + 1.0 * t], 1), .022 - .004 * t, (.46, .56, .32), 10)
    rng.uniform = lambda a, b: math.pi / 2 + .02
    trefoil(m, (.055, 0, 0), (0, -1, .10), .80, rng)
    m.object("clover_leaf")
    return (.05, 0, .0), 2.05, 0


def bilberry():
    """Vaccinium myrtillus: canh xanh co canh, la nho rang cua min, qua le tung trai."""
    m, rng = M(), random.Random(21)
    green = np.array([.38, .50, .25])

    def shoot(base, yaw, lean, length, depth):
        q = np.linspace(0, 1, 16)
        d = np.array([math.sin(lean) * math.cos(yaw), math.sin(lean) * math.sin(yaw) * .6, math.cos(lean)])
        kink = np.array([math.cos(yaw + 1.5), 0, .2]) * .02
        pts = np.asarray(base) + d * (length * q)[:, None] + kink * np.sin(q * 9)[:, None] + np.array([0, 0, .10 * length]) * (q ** 2)[:, None]
        m.tube(pts, (.013 if depth == 0 else .008) * (1 - .55 * q), (.44, .50, .24) if depth else (.46, .40, .26), 5)
        for k in range(int(length / .085)):
            i = min(15, int(3 + k * 12 / max(1, length / .085)))
            s = 1 if k % 2 else -1
            a = np.array([math.cos(lean * s) * s, rng.uniform(-.5, .1), rng.uniform(.25, .7)])
            blade(m, pts[i], a, np.array([-a[2] * .7 * s, -.55, .9]), rng.uniform(.115, .160), .56, green * rng.uniform(.85, 1.2) * (np.array([1.25, .85, .75]) if rng.random() < .12 else 1), teeth=22, bend=.10)
            if depth and k % 3 == 1:
                b = pts[i] + np.array([.03 * s, -.05, -.055])
                m.tube([pts[i], pts[i] + np.array([.02 * s, -.03, -.005]), b + np.array([0, 0, .028])], [.0035, .003, .004], (.48, .50, .28), 6)
                ball(m, b, .036, lambda t, a: np.stack([.20 + .14 * np.clip(np.cos(t), 0, 1), .23 + .15 * np.clip(np.cos(t), 0, 1), .40 + .16 * np.clip(np.cos(t), 0, 1)], -1) * np.where(t > 2.75, .55, 1)[..., None], .94)
        return pts
    for yaw, lean, l in ((.2, .10, .62), (3.0, .42, .55), (0, .55, .55), (3.1, .16, .74)):
        main = shoot((0, 0, 0), yaw, lean, l, 0)
        for i, side in ((6, 1), (9, -1), (12, 1)):
            shoot(main[i], 0 if side > 0 else math.pi, .55 + rng.uniform(-.1, .15), l * rng.uniform(.42, .62), 1)
    m.object("bilberry")
    return (0, 0, .47), 1.16, .08


def berry():
    """Qua viet quat bo doi: vo xanh phan, thit tim, hat nho."""
    m = M()
    a, t = np.meshgrid(np.linspace(math.pi, 2 * math.pi, 31) - math.pi, np.linspace(0, math.pi, 21))
    p = np.stack([np.cos(a) * np.sin(t), np.sin(a) * np.sin(t), np.cos(t) * .92], -1)
    m.grid(p, (.24, .27, .44))
    r, b = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 2 * math.pi, 73), indexing="ij")
    q = np.stack([np.cos(b) * r, 0 * r - .004, np.sin(b) * r * .92], -1)
    skin = np.clip((r - .90) / .05, 0, 1)[..., None]
    cell = (.5 + .5 * np.cos(5 * b)) ** 6 * np.exp(-((r - .42) / .22) ** 2)
    m.grid(q, (np.array([.52, .20, .36]) * (1 - .35 * cell[..., None]) + np.array([.16, .10, .10]) * (np.exp(-(r / .10) ** 2))[..., None]) * (1 - skin) + np.array([.20, .20, .36]) * skin)
    rng = random.Random(4)
    for k in range(26):
        c = (k % 5) * 1.2566 + .628 + rng.uniform(-.34, .34); d = rng.uniform(.30, .66)
        ball(m, (math.cos(c) * d, -.03, math.sin(c) * d * .92), .048, (.80, .62, .40), 1, (.7, .5, 1.15), 8)
    for k in range(5):
        c = -math.pi / 2 + (k - 2) * .16
        m.tube([(math.cos(c) * .9, 0, math.sin(c) * .84), (math.cos(c) * 1.02 + .02 * (k - 2), 0, math.sin(c) * .96)], [.035, .012], (.22, .22, .34), 6)
    s = np.linspace(0, 1, 8)
    m.tube(np.stack([.18 * s ** 2, 0 * s, .90 + .42 * s], 1), .042 - .01 * s, (.48, .50, .28), 9)
    m.object("berry")
    return (.03, 0, .14), 2.55, 0


def crozier():
    """La non duong xi cuon nhu dau dan, phu vay nau."""
    m, rng = M(), random.Random(6)
    for x0, h, s, big in ((0, 1.0, 1, 1.0), (-.32, .60, -1, .72), (.30, .40, 1, .55)):
        q = np.linspace(0, 1, 90)
        ang = math.pi / 2 - .10 * s * 0 - np.where(q > .52, ((q - .52) / .48) ** 1.15 * 13.5, 0)
        step = (h * 1.55 / 90) * np.where(q > .52, (1 - (q - .52) / .48) ** .85 * .92 + .06, 1)
        pts = np.stack([x0 + np.cumsum(np.cos(ang) * step) * s + .03 * np.sin(q * 3), 0 * q, np.cumsum(np.sin(ang) * step)], 1)
        m.tube(pts, big * (.040 - .022 * q), np.array([.48, .56, .28]), 12)
        t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = np.stack([-t[:, 2], 0 * q, t[:, 0]], 1) * s
        for i in range(46, 88):          # la chet non cung cuon
            l = big * .105 * (1 - (i - 46) / 52)
            for y in (-1, 1):
                ball(m, pts[i] - out[i] * -l * .35 + np.array([0, y * big * .022, 0]), l * .34, np.array([.44, .56, .26]) * rng.uniform(.85, 1.15), 1, n=8)
        for k in range(int(95 * big)):   # vay nau
            i = int(rng.uniform(0, 60)); a = rng.uniform(-1.6, 1.6) - math.pi / 2
            o = np.array([math.cos(a), math.sin(a), 0]) * big * (.040 - .022 * q[i])
            l = big * rng.uniform(.05, .11)
            blade(m, pts[i] + o, np.array([o[0] * 9, -.1, rng.uniform(.3, 1.0)]), (0, 1, .3) if abs(o[0]) > .02 else (1, 0, 0), l, .34, np.array([.58, .38, .22]) * rng.uniform(.8, 1.15), rows=6, cols=3)
    m.object("crozier")
    return (0, 0, .60), 1.42, .05


def feather(m, rng, at, yaw, tilt, size, color):
    """Mot bac reu: la long chim hai lan phan nhanh."""
    d = np.array([math.cos(yaw) * math.cos(tilt), math.sin(yaw) * .35, math.sin(tilt)]); d /= np.linalg.norm(d)
    n = np.cross([0, -1.0, .25], d); n /= np.linalg.norm(n)
    q = np.linspace(0, 1, 18)
    axis = np.asarray(at) + d * (size * q)[:, None] + np.array([0, 0, .10 * size]) * np.sin(q * 3)[:, None]
    m.tube(axis, size * (.018 - .012 * q), (.66, .30, .20), 6)
    for i in range(1, 18):
        for s in (-1, 1):
            l = size * .46 * math.sin(math.pi * (.14 + .80 * q[i])) ** .9
            b = d * .62 + n * s
            b /= np.linalg.norm(b)
            u = np.linspace(0, 1, 9)
            br = axis[i] + b * (l * u)[:, None] - np.array([0, 0, .05 * size]) * (u ** 2)[:, None]
            m.tube(br, size * (.013 - .008 * u), np.array(color) * .9, 5)
            for j in range(2, 9):
                for z in (-1, 1):
                    e = b * .75 + (d if s > 0 else d) * .5 * z + n * .1
                    e /= np.linalg.norm(e)
                    c = np.array(color) * rng.uniform(.82, 1.22)
                    m.tube([br[j], br[j] + e * l * .20 * (1.15 - u[j] * .6)], [size * .011, size * .004], c, 4)


def moss():
    """Hylocomium splendens: moi nam moc them mot bac tu lung bac cu."""
    m, rng = M(), random.Random(3)
    old, new = np.array([.50, .46, .22]), np.array([.56, .66, .26])
    at = np.array([-.62, 0, 0.0])
    for k in range(4):
        stem = np.linspace(0, 1, 12)
        rise = at + np.stack([.16 * stem, 0 * stem, .26 * np.sin(stem * 1.5)], 1)
        m.tube(rise, .010 - .002 * stem, (.70, .30, .20), 7)
        feather(m, rng, rise[-1], .10, .10, .50 + .03 * k, old * (1 - k / 3) + new * k / 3)
        at = rise[-1] + np.array([.17, 0, .02])
    m.object("moss")
    return (.14, 0, .62), 1.75, .12


def moss_step():
    m, rng = M(), random.Random(8)
    s = np.linspace(0, 1, 10)
    m.tube(np.stack([-.10 + .10 * s, 0 * s, -.42 + .42 * s ** .7], 1), .020 - .004 * s, (.70, .30, .20), 8)
    feather(m, rng, (0, 0, 0), .0, .95, 1.0, (.56, .66, .26))
    m.object("moss_step")
    return (.28, 0, .25), 1.62, .05


def sedge():
    """Carex acuta: la dai co ranh giua, than ba canh, bong duc o tren, bong cai o duoi."""
    m, rng = M(), random.Random(14)
    green = np.array([.42, .53, .26])

    def ribbon(x0, lean, length, width, droop, tone):
        q = np.linspace(0, 1, 34)
        ang = math.pi / 2 - lean - droop * q ** 1.7 * np.sign(lean if lean else 1)
        pts = np.stack([x0 + np.cumsum(np.cos(ang)) * length / 34, rng.uniform(-.04, .04) + 0 * q, np.cumsum(np.sin(ang)) * length / 34], 1)
        w = width * np.clip(1.03 - q ** 2.4, .03, 1)
        n = np.stack([-np.sin(ang), 0 * q, np.cos(ang)], 1)
        v = np.linspace(-1, 1, 7)
        p = pts[:, None] + n[:, None] * (w[:, None] * v)[..., None] * -1 + np.array([0, -1.0, 0]) * (np.abs(v) * w[:, None] * .6)[..., None]
        m.grid(p, np.broadcast_to((green * tone * (1 - .22 * np.exp(-(v / .16) ** 2) + .05 * np.cos(v * 14))[:, None])[None], p.shape))
        return pts
    for k in range(17):
        s = 1 if k % 2 else -1
        ribbon(s * rng.uniform(0, .05), s * rng.uniform(.04, .40), rng.uniform(.75, 1.25), rng.uniform(.0085, .0130), rng.uniform(.5, 1.7), rng.uniform(.82, 1.18))
    for x0, lean, l in ((-.01, -.07, 1.22), (.02, .10, 1.10)):
        q = np.linspace(0, 1, 40)
        pts = np.stack([x0 + lean * 1.6 * q ** 1.6, 0 * q - .03, l * q - .05 * q ** 3], 1)
        m.tube(pts, .0085 - .004 * q, green * .95, 3)
        for k, (f, male) in enumerate(((.97, 1), (.90, 1), (.80, 0), (.69, 0), (.57, 0))):
            i = int(f * 39)
            s = 1 if k % 2 else -1
            d = np.array([.20 * s if not male else .10 * s * (k > 0), -.05, 1.0]); d /= np.linalg.norm(d)
            le, r = (.13, .0085) if male else (.155, .0125)
            for j in range(90):
                t = (j + .5) / 90; a = j * 2.39996
                o = np.array([math.cos(a), math.sin(a), 0])
                b = pts[i] + d * le * t + o * r * math.sin(math.pi * (.12 + .82 * t)) ** .5
                c = np.array([.62, .46, .28]) if male else (np.array([.28, .20, .14]) if j % 2 else np.array([.50, .60, .30]))
                m.tube([b, b + (o * .45 + d) * .013], [.0045, .0012], c * rng.uniform(.85, 1.15), 4)
            if not male:
                ribbon(pts[i][0], .28 * s, .26, .005, .6, 1.05)
    m.object("sedge")
    return (0, 0, .60), 1.36, .04


def sedge_cut():
    """Lat cat ngang: than coi ba canh dac ruot, than co tron rong ruot."""
    m = M()
    a = np.linspace(0, 2 * math.pi, 121)
    for cx, three in ((-1.12, True), (1.12, False)):
        rr = (.80 / np.maximum(np.cos((a + math.pi / 2 + math.pi / 3) % (2 * math.pi / 3) - math.pi / 3), .42)) * .62 if three else .78 + 0 * a
        r, A = np.meshgrid(np.linspace(0, 1, 34), a, indexing="ij")
        R1 = np.broadcast_to(rr, r.shape) * r
        dots = np.exp(-((r - .80) / .055) ** 2) * (np.cos(A * (15 if three else 14)) > .45)
        c = np.array([.76, .82, .56]) * (1 - .55 * dots[..., None]) * (1 - .55 * np.clip((r - .94) / .04, 0, 1))[..., None]
        if not three:
            hole = np.clip((.60 - r) / .04, 0, 1)[..., None]
            c = c * (1 - hole) + np.array([.16, .15, .12]) * hole
        else:
            c = c * (1 - .10 * (np.sin(R1 * 40) * np.cos(A * 9) > .5))[..., None]
        m.grid(np.stack([cx + np.cos(A) * R1, 0 * r, np.sin(A) * R1], -1), c)
        s = np.linspace(0, 1, 14)[:, None]
        m.grid(np.stack([cx + np.cos(a) * rr + .30 * s, 1.0 * s + 0 * a, np.sin(a) * rr - .62 * s], -1), np.array([.42, .53, .26]))
    m.object("cut")
    return (.05, 0, -.10), 2.30, .02


def birch_leaf():
    m = M()
    x, y = np.meshgrid(np.linspace(0, 1, 61), np.linspace(-1, 1, 33), indexing="ij")
    half = .44 * np.clip(x / .20, 0, 1) ** .55 * np.clip((1 - x) / .74, 0, 1) ** 1.05 * 1.05
    half = half * (1 + .09 * (1 - np.mod(x * 9, 1)) * (np.abs(y) > .85) + .05 * (1 - np.mod(x * 27, 1)) * (np.abs(y) > .92))
    phase = x * 7.5 - np.abs(y) * half * 7.5 * .95
    vein = np.exp(-((np.mod(phase, 1) - .5) / .09) ** 2) * (np.abs(y) > .05)
    mid = np.exp(-(y / .035) ** 2)
    p = np.stack([y * half, -.05 * np.abs(y) - .03 * np.sin(x * 3) + .012 * vein, 1 - x + .10 * np.abs(y) * half], -1)
    m.grid(p, np.array([.45, .58, .25]) * (1 + .10 * np.cos(phase * 6.28) - .24 * vein)[..., None] * (1 - mid[..., None]) + np.array([.78, .78, .48]) * mid[..., None])
    s = np.linspace(0, 1, 10)
    m.tube(np.stack([0 * s, 0 * s, 1 + .0 * s], 1) * [1, 1, 1] + np.stack([.10 * s ** 2, 0 * s, .34 * s], 1), .015 - .003 * s, (.62, .56, .32), 8)
    m.object("birch_leaf")
    return (0, 0, .64), 1.52, 0


def winged():
    """Hat van sam co canh mong, xoay khi roi; canh la hai la kim: mot chiec le va mot mat cat vuong."""
    m = M()
    x, y = np.meshgrid(np.linspace(0, 1, 41), np.linspace(-1, 1, 21), indexing="ij")
    half = .22 * np.sin(math.pi * np.clip(x * .895 + .10, 0, 1) ** 1.35) ** .7
    streak = .5 + .5 * np.cos(y * 17 + x * 4)
    m.grid(np.stack([y * half + .10 * np.sin(x * 2.4), .02 * np.sin(y * 3), .10 + 1.0 * x], -1), np.array([.84, .66, .42]) * (1 - .16 * streak)[..., None])
    ball(m, (0, -.03, .06), .115, (.42, .28, .19), 1.55, (1, .7, 1))
    for x0 in (.62, .86):
        s = np.linspace(0, 1, 24)
        m.tube(np.stack([x0 + .06 * np.sin(s * 2.4), 0 * s, .02 + .98 * s], 1), .034 * np.sin(math.pi * (.10 + .84 * s)) ** .4, (.32, .46, .25), 4)
    m.object("winged")
    return (.36, 0, .56), 1.36, .03


def needles():
    """La kim thong moc tung doi, chung mot be mong, hoi xoan."""
    m = M()
    s = np.linspace(0, 1, 60)
    for x0, tw in ((-.30, 1), (.22, -1)):
        for k in (-1, 1):
            u = k * (.02 + .12 * s ** 1.1)
            a = s * 3.0 * tw + (0 if k > 0 else 2.6)
            pts = np.stack([x0 + u + .035 * np.cos(a) * s, .03 * np.sin(a), .14 + 1.0 * s], 1)
            m.tube(pts, .021 * np.clip(1.02 - s ** 5, .05, 1), np.array([.36, .50, .32]), 5)
        m.tube(np.stack([x0 + 0 * s[:12], 0 * s[:12], .02 + .19 * s[:12] / s[11]], 1), .034 - .006 * s[:12] / s[11], (.52, .36, .24), 9)
        ball(m, (x0, 0, 0.0), .055, (.50, .34, .22))
    m.object("needles")
    return (-.02, 0, .58), 1.32, 0


def petal_flower(m, at, face, size, rng, blue=(.36, .56, .90), bud=0):
    """Hoa luu ly: nam canh tron, vong mat vang, tia trang tu mat ra."""
    f = np.asarray(face, float); f /= np.linalg.norm(f)
    u = np.cross(f, [.13, .1, 1.0]); u /= np.linalg.norm(u)
    v = np.cross(f, u); at = np.asarray(at, float); t0 = rng.uniform(0, 6.28)
    for k in range(5):
        a = t0 + k * 1.2566
        d, n = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
        x, y = np.meshgrid(np.linspace(0, 1, 11), np.linspace(-1, 1, 9), indexing="ij")
        half = .43 * np.clip(x * 1.5 + .22, 0, 1) * np.clip(1 - x ** 4, 0, 1) ** .5
        lift = .05 * x + .07 * np.abs(y) * half - .05 * x ** 3
        p = at + size * ((.13 + .87 * x * (1 - .05 * np.exp(-(y / .2) ** 2)))[..., None] * d + (y * half)[..., None] * n + lift[..., None] * f)
        ray = (np.exp(-(y / .16) ** 2) * np.clip(1 - x * 1.5, 0, 1))[..., None]
        c = np.asarray(blue) * (.90 + .16 * x)[..., None]
        m.grid(p, c * (1 - .8 * ray) + np.array([.97, .97, .98]) * .8 * ray)
    for k in range(5):
        a = t0 + k * 1.2566 + .628
        ball(m, at + size * (.16 * (u * math.cos(a) + v * math.sin(a)) + .06 * f), size * .085, (.95, .78, .22), 1, n=8)
    ball(m, at + size * .02 * f, size * .10, (.42, .30, .14), 1, n=8)


def forget_plant():
    """Ca cay luu ly nuoc: than ngam bo ngang ra re, ba than dung, ngu cuon nhu duoi bo cap."""
    m, rng = M(), random.Random(12)
    green = np.array([.40, .55, .28])
    q = np.linspace(0, 1, 60)
    base = np.stack([-.62 + 1.20 * q, 0 * q, -.02 + .035 * np.sin(q * 9)], 1)
    m.tube(base, .020 - .006 * q, (.60, .52, .34), 9)
    for k in range(9):                         # re moc tung chum o dot
        c = base[3 + k * 6]
        for r in range(6):
            s = np.linspace(0, 1, 16); l = rng.uniform(.16, .36); a = rng.uniform(-.6, .6); w = rng.uniform(-3, 3)
            m.tube(c + np.stack([l * a * s + .018 * np.sin(s * 7 + w), .03 * rng.uniform(-1, 1) * s, -l * s], 1), .0048 * (1 - .75 * s), (.74, .62, .44), 5)

    def cyme(at, ang, s, length, open_n):
        """Truc hoa: doan dau da no thang, ngon con cuon."""
        n = 46; t = np.linspace(0, 1, n)
        turn = ang + s * np.where(t > .52, ((t - .52) / .48) ** 1.5 * 6.6, .25 * t)
        step = length / n * np.where(t > .52, 1 - .62 * (t - .52) / .48, 1)
        pts = np.asarray(at) + np.stack([np.cumsum(np.sin(turn) * step), 0 * t - .02, np.cumsum(np.cos(turn) * step)], 1)
        m.tube(pts, .0075 - .005 * t, green * .95, 7)
        for k in range(17):
            i = int(3 + k * 4.2) if k < open_n else int(3 + open_n * 4.2 + (k - open_n) * 2.0)
            if i >= n: break
            tan = np.array([math.sin(turn[i]), 0, math.cos(turn[i])]); out = np.array([-tan[2], 0, tan[0]]) * s * -1
            side = 1 if k % 2 else -.85
            d = out * side + np.array([0, -.7 if k % 2 else -.25, 0]) + tan * .35; d /= np.linalg.norm(d)
            opened = k < open_n
            l = (.085 - .002 * k) if opened else .034 - .0010 * k
            tip = pts[i] + d * l
            m.tube([pts[i], (pts[i] + tip) / 2 + np.array([0, 0, .004]), tip], [.0036, .0032, .0040], green, 5)
            if opened:
                m.tube([tip - d * .012, tip + d * .012], [.0075, .0125], green * .9, 8)
                petal_flower(m, tip + d * .016, d + np.array([0, -1.5, .25]), rng.uniform(.047, .056), rng)
            else:
                m.tube([tip - d * .008, tip + d * .006, tip + d * .024], [.004, .0095, .003], green * 1.05, 7)
                ball(m, tip + d * .020, .0105 - .0003 * k, (.86, .52, .66), 1, (.85, .85, 1.15), 9)

    for x0, lean, h, seed in ((-.30, -.20, 1.02, 0), (.02, .04, 1.30, 1), (.34, .26, .92, 2)):
        t = np.linspace(0, 1, 44)
        i0 = int((x0 + .62) / 1.20 * 59)
        st = base[i0] + np.stack([lean * t ** 1.3 * h + .02 * np.sin(t * 8 + seed), 0 * t, h * t], 1)
        m.tube(st, .0165 - .008 * t, green * np.array([.95, .95, .9]), 6)
        for k in range(8):
            i = int(3 + k * 4.6); s = 1 if (k + seed) % 2 else -1
            l = .30 * math.sin(math.pi * (.30 + .52 * k / 8)) * rng.uniform(.9, 1.08) * (.8 + .2 * h)
            a = np.array([s, -.18, .62 + .06 * k])
            blade(m, st[i], a, np.array([-.62 * s, -.95, .35]) + np.array([0, 0, .3]), l, .27, green * rng.uniform(.88, 1.14), vein=.28, bend=.16, cup=.05, rows=23, pw=.95)
        top = st[-1]
        for s, l, n in ((-1, .56, 6), (1, .64, 7)):
            cyme(top, lean * .5 + s * .42, s, l * (.86 if seed != 1 else 1), n if seed != 0 else n - 1)
        if seed == 1:                          # canh hoa phu
            cyme(st[33], -.75, -1, .42, 5)
    m.object("forget_plant")
    return (0, 0, .58), 2.36, 0


def forget_flower():
    m, rng = M(), random.Random(3)
    rng.uniform = lambda a, b: math.pi / 2
    petal_flower(m, (0, 0, 0), (0, -1, .02), 1.0, rng)
    m.object("forget_flower")
    return (0, 0, 0), 2.12, 0


def forget_bud():
    """Mot nhanh ngon: nu hong cuon, hoa vua ngả tim, hoa xanh."""
    m, rng = M(), random.Random(9)
    n = 60; t = np.linspace(0, 1, n); green = np.array([.42, .56, .30])
    turn = .35 + np.where(t > .35, ((t - .35) / .65) ** 1.35 * 7.4, 0)
    step = 2.0 / n * (1 - .60 * t)
    pts = np.stack([np.cumsum(np.sin(turn) * step), 0 * t, np.cumsum(np.cos(turn) * step)], 1)
    m.tube(pts, .030 - .020 * t, green, 9)
    for k in range(15):
        i = 6 + int(k * 3.6)
        tan = np.array([math.sin(turn[i]), 0, math.cos(turn[i])]); out = np.array([-tan[2], 0, tan[0]])
        d = out + np.array([0, -.5 * (k % 2), 0]) + tan * .3; d /= np.linalg.norm(d)
        l = .20 - .010 * k; tip = pts[i] + d * l
        m.tube([pts[i], tip], [.013, .015], green, 6)
        size = .070 - .0026 * k
        for j in range(5):                     # dai co long
            a = j * 1.2566; o = np.cross(d, [0, 1.0, .1]); o /= np.linalg.norm(o); w = np.cross(d, o)
            e = o * math.cos(a) + w * math.sin(a)
            m.tube([tip - d * .01, tip + e * size * .8 + d * size * .5, tip + e * size * .55 + d * size * 1.7], [.010, .012, .003], green * .9, 5)
        if k < 3:
            petal_flower(m, tip + d * .07, d + np.array([0, -1.1, 0]), .20, rng, ((.38, .56, .90), (.52, .54, .88), (.74, .54, .82))[k])
        else:
            ball(m, tip + d * size * 1.25, size * .72, np.array([.88, .50, .64]) * (1 - .01 * k), 1, (.9, .9, 1.3), 12)
    m.object("forget_bud")
    return (.36, 0, .60), 1.75, .05


def forget_seed():
    """Dai mo, ben trong bon hat den bong; canh la mot hat phong to."""
    m, rng = M(), random.Random(2)
    green = np.array([.56, .56, .32])
    for k in range(5):
        a = k * 1.2566 + .3; o = np.array([math.cos(a), math.sin(a) * .9, 0])
        blade(m, o * .16 + np.array([-.55, 0, -.32]), o + np.array([0, 0, 1.15]), np.array([-o[1], o[0], 0]), .72, .46, green * rng.uniform(.9, 1.1), vein=.12, bend=-.25, rows=13)
    m.tube([(-.72, 0, -.95), (-.62, 0, -.60), (-.55, 0, -.34)], [.05, .055, .10], green * .9, 10)
    ink = lambda t, a: (np.array([.13, .10, .09]) + np.array([.55, .52, .48]) * (np.exp(-((t - .75) / .16) ** 2) * np.exp(-((np.mod(a, 6.2832) - 4.1) / .30) ** 2))[..., None])
    for k in range(4):
        a = k * 1.5708 + .5
        ball(m, (-.55 + .15 * math.cos(a), -.06 + .15 * math.sin(a), -.02 + .05 * (k % 2)), .135, ink, 1, (.78, .72, 1.25), 18)
    ball(m, (.62, 0, -.10), .40, ink, 1, (.74, .50, 1.22), 34)
    m.object("forget_seed")
    return (0, 0, -.10), 2.05, 0


def forget_cutting():
    """Nhanh cat cam xuong bun da ra re."""
    m, rng = M(), random.Random(7)
    green = np.array([.42, .56, .29]); t = np.linspace(0, 1, 26)
    st = np.stack([.10 * np.sin(t * 2.2), 0 * t, -.30 + 1.15 * t], 1)
    m.tube(st, .028 - .008 * t, green, 9)
    m.tube([st[0] - np.array([.012, 0, .012]), st[0] + np.array([.012, 0, .008])], [.030, .030], (.76, .80, .60), 9)
    for i, s, l in ((12, 1, .42), (15, -1, .46), (19, 1, .40), (22, -1, .30), (25, 1, .20)):
        blade(m, st[i], np.array([s, -.15, .8]), np.array([-.6 * s, -.95, .6]), l, .30, green * rng.uniform(.9, 1.12), vein=.28, bend=.15, cup=.05, rows=19)
    for k in range(15):
        s = np.linspace(0, 1, 18); l = rng.uniform(.18, .46); a = rng.uniform(-1.1, 1.1); i = rng.choice((0, 1, 2, 5, 6))
        m.tube(st[i] + np.stack([l * a * s + .03 * np.sin(s * 6 + k), .05 * rng.uniform(-1, 1) * s, -l * s ** 1.1], 1), .010 * (1 - .75 * s), (.80, .70, .52), 6)
    m.object("forget_cutting")
    return (.04, 0, .10), 1.75, 0


def spin(m, r, z, color, a0=0.0, a1=2 * math.pi, at=(0, 0, 0), sides=49, lobes=None):
    """Mat tron xoay quanh truc z. color: mau, hoac ham (t, a) -> (.., 3). lobes(t, a) -> he so ban kinh, do lech z."""
    t = np.linspace(0, 1, len(r))
    A, Q = np.meshgrid(np.linspace(a0, a1, sides), t)
    R0, Z0 = np.asarray(r, float)[:, None] * np.ones_like(A), np.asarray(z, float)[:, None] * np.ones_like(A)
    if lobes:
        k, dz = lobes(Q, A)
        R0, Z0 = R0 * k, Z0 + dz
    m.grid(np.stack([np.cos(A) * R0, np.sin(A) * R0, Z0], -1) + np.asarray(at, float), color(Q, A) if callable(color) else color)


def bend_tube(m, pts, r0, r1, color, sides=9, rows=26):
    """Ong cong tron di qua cac diem."""
    p = np.asarray(pts, float)
    q, t = np.linspace(0, len(p) - 1, rows), np.arange(len(p))
    c = np.stack([np.interp(q, t, p[:, k]) for k in range(3)], 1)
    for _ in range(3):
        c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    m.tube(c, np.linspace(r0, r1, rows), color, sides)
    return c


def rootlets(m, rng, at, n, length, r=.008, color=(.78, .68, .50), spread=1.0):
    for k in range(n):
        s = np.linspace(0, 1, 16); l = length * rng.uniform(.5, 1); a = rng.uniform(-spread, spread)
        m.tube(np.asarray(at) + np.stack([l * a * s + .03 * length * np.sin(s * 7 + k), .15 * l * rng.uniform(-1, 1) * s, -l * s ** 1.1], 1), r * (1 - .75 * s), color, 6)


def linnea_cut():
    """Hoa linnea bo doc: long trong dai hoa, bon nhi hai dai hai ngan, voi nhuy dai hon."""
    m, rng = M(), random.Random(5)
    t = np.linspace(0, 1, 30)
    r = .13 + .12 * np.clip(t * 5, 0, 1) + .42 * t ** 1.8
    lob = lambda Q, A: (1 + .20 * Q ** 6 * (.5 + .5 * np.cos(5 * A + .5 * math.pi)), -.20 * Q ** 4 * (.5 + .5 * np.cos(5 * A + .5 * math.pi)))
    inside = lambda Q, A: np.array([.97, .84, .87]) * np.ones(Q.shape + (1,)) - np.array([.10, .42, .28]) * ((.5 + .5 * np.cos(10 * A)) ** 5 * np.clip(1.15 - Q, 0, 1))[..., None]
    spin(m, r, 1 - 1.45 * t, inside, .02, math.pi - .02, lobes=lob, sides=61)
    for a in (.02, math.pi - .02):                                # mep cat
        k, dz = lob(t, np.full_like(t, a))
        m.tube(np.stack([np.cos(a) * r * k, np.sin(a) * r * k, 1 - 1.45 * t + dz], 1), np.full(30, .016), (.95, .72, .78), 7)
    for k in range(170):
        q, a = rng.uniform(.12, .74), rng.uniform(.1, math.pi - .1)
        b = np.interp(q, t, r); p = np.array([math.cos(a) * b, math.sin(a) * b, 1 - 1.45 * q]); l = rng.uniform(.06, .12)
        m.tube([p, p - np.array([math.cos(a) * l * .6, math.sin(a) * l, l * .5])], [.004, .002], (.99, .95, .93), 5)
    for x, l in ((-.17, .62), (.17, .62), (-.07, .38), (.08, .38)):
        c = bend_tube(m, [(x * .9, .06, .55), (x * 1.3, 0, .55 - l * .5), (x * 1.15, -.04, .55 - l)], .012, .010, (.96, .90, .86))
        ball(m, c[-1], .045, (.93, .80, .48), 1, (.7, .7, 1.5), 10)
    c = bend_tube(m, [(0, -.02, .98), (.03, -.05, .2), (.0, -.05, -.56)], .013, .012, (.93, .86, .80))
    ball(m, c[-1], .042, (.98, .96, .90), .8, n=10)
    ball(m, (0, .02, 1.16), .15, (.46, .52, .26), 1, (.85, .85, 1.15), 18)       # bau nhuy ha, co long tuyen
    for k in range(60):
        a, u = k * 2.39996, rng.uniform(-.8, .8); s = math.sqrt(1 - u * u); d = np.array([math.cos(a) * s, math.sin(a) * s, u])
        p = np.array([0, .02, 1.16]) + d * .14
        m.tube([p, p + d * .07], [.004, .004], (.62, .36, .24), 5); ball(m, p + d * .075, .010, (.70, .30, .24), n=5)
    for a in (-2.5, -1.9, -1.2, -.6, .6):
        blade(m, (math.cos(a) * .10, math.sin(a) * .1, 1.04), (math.cos(a), math.sin(a) * .5, -.35), (-math.sin(a), math.cos(a), .2), .20, .22, np.array([.50, .52, .28]), rows=9)
    bend_tube(m, [(0, .02, 1.28), (.03, .02, 1.45), (.13, .02, 1.60)], .020, .018, (.52, .32, .24))
    m.object("linnea_cut")
    return (0, 0, .47), 2.45, 0


def linnea_sprig():
    """Doan than bo da co re, de nhan giong."""
    m, rng = M(), random.Random(6)
    stem = bend_tube(m, [(-1.0, 0, .02), (-.5, 0, .07), (0, 0, 0), (.5, 0, .05), (1.0, 0, .16)], .020, .012, (.52, .32, .24), rows=40)
    green = np.array([.36, .50, .25])
    for i, l in ((4, .23), (13, .25), (22, .24), (31, .22), (39, .16)):
        for s in (-1, 1):
            blade(m, stem[i], (s * .88, -.25, .50), (-.50 * s, -.25, .85), l * rng.uniform(.9, 1.1), .80, green * rng.uniform(.88, 1.12), vein=.20, bend=.16, teeth=5, rows=21)
    for i in (13, 14, 22, 23, 24):
        rootlets(m, rng, stem[i], 5, .52, .008)
    m.object("linnea_sprig")
    return (0, 0, -.02), 1.26, 0


def clover_floret():
    """Mot hoa nho cua co ba la, nhin nghieng: dai hoa, canh co, hai canh ben, long thuyen."""
    m = M()
    white = np.array([.95, .93, .86])
    t = np.linspace(0, 1, 18)
    spin(m, .10 + .06 * t, -.62 + .42 * t, lambda Q, A: np.array([.66, .74, .48]) - np.array([.18, .16, .10]) * ((.5 + .5 * np.cos(10 * A)) ** 8)[..., None])
    for k in range(5):
        a = k * 1.2566 + .3; o = np.array([math.cos(a), math.sin(a), 0])
        blade(m, o * .15 + np.array([0, 0, -.22]), o * .35 + np.array([0, 0, 1.]), (-o[1], o[0], 0), .34 if k in (1, 2) else .26, .24, np.array([.52, .62, .36]), rows=9)
    bend_tube(m, [(0, 0, -.60), (.0, 0, -.78), (-.05, 0, -.95)], .035, .030, (.56, .64, .38))
    blade(m, (-.05, .02, -.22), (-.10, 0, 1.0), (.25, 1, 0), 1.42, .52, white, vein=.05, bend=.13, cup=-.40, rows=25)      # canh co
    for y in (-.09, .09):
        blade(m, (.05, y, -.20), (.15, y * .6, 1.0), (.9, -.4, -.1), 1.02, .40, white * np.array([1, .97, .95]), vein=.05, bend=-.06, rows=21)
    blade(m, (.08, 0, -.20), (.30, -.10, 1.0), (.9, -.4, -.2), .74, .42, white * np.array([.98, .90, .86]), vein=.08, bend=-.16, rows=19)
    m.object("clover_floret")
    return (-.06, 0, .14), 2.35, .05


def clover_nodule():
    """Doan re phong to voi not san hong, mot not bo doi."""
    m, rng = M(), random.Random(9)
    root = (.80, .68, .48)
    main = bend_tube(m, [(-.12, 0, 1.0), (0, 0, .55), (-.05, 0, .1), (.07, 0, -.45), (.0, 0, -1.0)], .060, .022, root, 12, 50)
    for i, s, l in ((6, 1, .55), (12, -1, .62), (19, 1, .72), (25, -1, .60), (31, 1, .52), (37, -1, .46), (43, 1, .34)):
        q = np.linspace(0, 1, 22)
        c = main[i] + np.stack([s * l * q, .05 * np.sin(q * 4 + i), -.55 * l * q ** 1.5 + .03 * np.sin(q * 11 + i)], 1)
        m.tube(c, .022 - .015 * q, root, 8)
        for j in (6, 11, 17):
            if rng.random() < .82:
                d = np.array([.2 * s, -.5, rng.choice((-1, 1)) * .9]); d /= np.linalg.norm(d); g = rng.uniform(.045, .075)
                ball(m, c[j] + d * g * 1.1, g, np.array([.86, .56, .50]) * rng.uniform(.92, 1.08), 1, (.85, .85, 1.35), 14)
    a, r = np.meshgrid(np.linspace(0, 2 * math.pi, 41), np.linspace(0, 1, 16))   # not bo doi, ruot do hong
    c = np.array([.62, -.30, .72])
    ball(m, c + np.array([0, .12, 0]), .20, (.86, .62, .52), 1, (.86, .5, 1.25), 24)
    core = np.clip((.80 - r) / .12, 0, 1)[..., None]
    m.grid(c + np.stack([np.cos(a) * r * .172, 0 * r, np.sin(a) * r * .25], -1), np.array([.80, .28, .30]) * core + np.array([.92, .80, .66]) * (1 - core))
    m.object("clover_nodule")
    return (.02, 0, 0), 2.15, 0


def clover_four():
    m, rng = M(), random.Random(2)
    t = np.linspace(0, 1, 16)
    m.tube(np.stack([.10 * np.sin(t * 2), 0 * t, -1.1 + 1.1 * t], 1), .022 - .004 * t, (.46, .56, .32), 10)
    rng.uniform = lambda a, b: math.pi / 4
    trefoil(m, (.09, 0, 0), (0, -1, .10), .74, rng, 4)
    m.object("clover_four")
    return (.09, 0, -.10), 2.05, 0


def bilberry_flower():
    """Hoa viet quat den: hu tron ru xuong, mieng nho, nhuy tho ra."""
    m = M()
    t = np.linspace(0, 1, 36)
    r = .50 * np.sin(math.pi * np.clip(t * .86 + .10, 0, 1)) ** .62
    r = np.where(t > .9, r[32] * (1 + (t - .9) * 1.6), r)
    col = lambda Q, A: np.array([.90, .62, .56]) * (1 - .55 * Q[..., None]) + np.array([.80, .82, .58]) * .55 * Q[..., None] - .05 * ((.5 + .5 * np.cos(5 * A)) ** 6)[..., None]
    spin(m, r, .42 - .86 * t, col, lobes=lambda Q, A: (1 + .03 * np.cos(5 * A) + .16 * np.clip(Q - .9, 0, 1) * 10 * (.5 + .5 * np.cos(5 * A)), 0 * Q))
    spin(m, np.linspace(.02, .27, 8), np.linspace(.52, .40, 8), (.50, .56, .32))
    spin(m, [.10, .15, .12, .05], [.50, .58, .66, .70], (.48, .56, .32))
    bend_tube(m, [(0, -.02, .2), (0, -.03, -.3), (.01, -.03, -.60)], .022, .020, (.62, .70, .42)); ball(m, (.01, -.03, -.61), .032, (.50, .58, .30), n=10)
    c = bend_tube(m, [(0, 0, .68), (.03, 0, .90), (.22, 0, 1.12), (.55, 0, 1.22)], .034, .032, (.52, .58, .32))
    bend_tube(m, [(.15, .02, 1.32), (.55, .02, 1.22), (1.1, .02, 1.02)], .050, .044, (.44, .52, .26), 5)
    blade(m, c[-1], (.50, -.2, -.85), (.8, -.55, .4), .95, .56, np.array([.44, .58, .28]), teeth=20, rows=41, bend=.12)
    m.object("bilberry_flower")
    return (.30, 0, .36), 2.12, 0


def bilberry_rhizome():
    """Than ngam lan duoi reu, moc re va dam choi moi."""
    m, rng = M(), random.Random(3)
    main = bend_tube(m, [(-1.15, 0, -.05), (-.6, 0, .02), (0, 0, -.05), (.6, 0, .03), (1.15, 0, -.06)], .045, .032, (.50, .36, .24), 10, 60)
    for i in range(3, 58, 5):
        m.tube(main[i] + np.array([[-.012, 0, 0], [.012, 0, 0]]), [.052, .052], (.40, .28, .18), 10)
        rootlets(m, rng, main[i], 2, .40, .007, (.62, .50, .34))
    green = np.array([.42, .56, .27])
    for i, h, n in ((9, .92, 7), (30, .60, 5), (48, .30, 3)):
        q = np.linspace(0, 1, 24); s = 1 if i % 2 else -1
        p = main[i] + np.stack([s * .12 * q ** 2 + .02 * np.sin(q * 9), 0 * q, h * q], 1)
        m.tube(p, .020 - .010 * q, lambda_c(q, (.52, .40, .26), (.46, .56, .28)), 6)
        for k in range(n):
            j = 23 - int(k * 15 / n); w = 1 if k % 2 else -1
            blade(m, p[j], (w * .85, -.35, .62), (-.5 * w, -.6, .8), rng.uniform(.20, .27), .56, green * rng.uniform(.9, 1.12), teeth=16, rows=25)
    m.object("bilberry_rhizome")
    return (0, 0, .29), 1.62, .03


def lambda_c(q, a, b):
    """Mau chuyen dan doc ong 6 canh."""
    k = np.repeat(np.asarray(q)[:, None], 7, 1)[..., None]
    return np.asarray(a) * (1 - k) + np.asarray(b) * k


def moss_capsule():
    """The bao tu: cuong do, nang nau cong ngang, mot nang roi nap thay rang."""
    m, rng = M(), random.Random(4)
    feather(m, rng, (-.55, .12, -.62), .0, .30, .95, (.54, .64, .26))
    red = (.66, .26, .18)
    for x, h, lean, lid in ((-.18, .92, -.10, True), (.24, 1.12, .12, False)):
        c = bend_tube(m, [(x, 0, -.50), (x + lean * .3, 0, -.5 + h * .5), (x + lean, 0, -.5 + h), (x + lean + .10, 0, -.5 + h + .07), (x + lean + .19, 0, -.5 + h + .03)], .016, .013, red, 8, 40)
        q = np.linspace(0, 1, 26); p0 = c[-1]
        ax = np.stack([p0[0] + .40 * q, 0 * q, p0[2] - .02 * q - .13 * q ** 2], 1)
        r = .095 * np.sin(math.pi * np.clip(.10 + .80 * q, 0, 1)) ** .7
        m.tube(ax, r, (.58, .36, .20), 18)
        d = ax[-1] - ax[-3]; d /= np.linalg.norm(d)
        if lid:
            s = np.linspace(0, 1, 10)
            m.tube(ax[-1] + d * (.13 * s)[:, None], .070 * (1 - s) ** .8 + .003, (.72, .46, .26), 14)
        else:
            for k in range(14):
                a = k * 2 * math.pi / 14; o = np.array([0, math.cos(a), math.sin(a)])
                m.tube([ax[-1] + o * .058, ax[-1] + o * .060 + d * .05, ax[-1] + o * .035 + d * .10], [.011, .008, .002], (.90, .76, .44), 5)
            for k in range(60):
                ball(m, ax[-1] + d * rng.uniform(.12, .42) + np.array([0, rng.uniform(-.1, .1), rng.uniform(-.13, .10)]), .0075, (.62, .60, .28), n=5)
    m.object("moss_capsule")
    return (.26, 0, -.02), 1.90, .04


def moss_wall():
    """Hai khuc go xep chong, reu nhet kin khe giua."""
    m, rng = M(), random.Random(11)
    for z, sd in ((.50, 1), (-.50, 2)):
        a, x = np.meshgrid(np.linspace(0, 2 * math.pi, 90), np.linspace(-.95, .95, 60))
        k = .40 + .012 * np.sin(a * 9 + sd) + .006 * np.sin(x * 5 + a * 4)
        g = .5 + .5 * np.sin(a * 46 + 1.3 * np.sin(x * 3 + a * 5 + sd))
        m.grid(np.stack([x, np.cos(a) * k, z + np.sin(a) * k], -1), np.array([.60, .42, .26]) * (1 - .28 * g ** 3)[..., None])
        a, r = np.meshgrid(np.linspace(0, 2 * math.pi, 90), np.linspace(0, 1, 60))
        ring = .5 + .5 * np.sin(r * 78 + .8 * np.sin(a * 3 + sd))
        m.grid(np.stack([.95 + .002 + 0 * r, np.cos(a) * r * .40, z + np.sin(a) * r * .40], -1), np.array([.84, .66, .42]) * (1 - .30 * ring ** 2)[..., None])
    for k in range(1500):
        x = rng.uniform(-.93, .95); y = -.17 - rng.uniform(0, .13); z = rng.gauss(0, .055)
        d = np.array([rng.uniform(-1, 1), -rng.uniform(.3, 1), rng.uniform(-.9, .7)]); d *= rng.uniform(.05, .13) / np.linalg.norm(d)
        p = np.array([x, y, z]); m.tube([p, p + d * .6, p + d + np.array([0, 0, -.015])], [.010, .011, .002], np.array([.46, .56, .22]) * rng.uniform(.65, 1.25), 5)
    m.object("moss_wall")
    return (.12, 0, 0), 2.02, .10


def sedge_fruit():
    """Qua coi: tui boc qua, hai dau nhuy, ben canh la vay nau."""
    m = M()
    t = np.linspace(0, 1, 34)
    r = .34 * np.sin(math.pi * np.clip(t * .93 + .02, 0, 1)) ** .75
    c = lambda Q, A: np.array([.60, .66, .38]) * (1 - .16 * (.5 + .5 * np.cos(14 * A))[..., None] ** 5) + np.array([.10, -.06, -.06]) * (np.clip(Q - .6, 0, 1) * 1.6)[..., None]
    spin(m, r, -.62 + 1.12 * t, c, at=(-.30, 0, 0), lobes=lambda Q, A: (1 - .28 * np.abs(np.sin(A)), 0 * Q))
    for s in (-1, 1):
        q = np.linspace(0, 1, 26); p = np.stack([-.30 + s * (.04 + .30 * q ** 1.4), -.02 + 0 * q, .47 + .50 * q - .16 * q ** 3], 1)
        m.tube(p, .016 - .008 * q, (.62, .40, .28), 7)
        for k in range(2, 25):
            for w in (-1, 1):
                m.tube([p[k], p[k] + np.array([.045 * w, -.02, .02])], [.005, .002], (.72, .52, .38), 4)
    blade(m, (.50, 0, -.62), (.04, -.05, 1), (1, .05, 0), 1.22, .40, np.array([.34, .22, .16]), vein=-.75, bend=.10, cup=-.18, rows=25)
    m.object("sedge_fruit")
    return (.05, 0, .16), 1.80, 0


def sedge_hay():
    """Bo coi kho, buoc giua."""
    m, rng = M(), random.Random(12)
    for k in range(230):
        a, r = rng.uniform(0, 6.283), .13 * math.sqrt(rng.random()); q = np.linspace(-1, 1, 20); f = rng.uniform(1.0, 2.6)
        l = rng.uniform(.80, 1.05); y, z = math.cos(a) * r, math.sin(a) * r
        w = 1 + (f - .3) * np.abs(q) ** 1.6
        m.tube(np.stack([q * l + rng.uniform(-.05, .05), y * w, z * w - .10 * q ** 2 + .015 * np.sin(q * 6 + k)], 1), .0085 * (1 - .7 * np.abs(q) ** 3), np.array([.76, .68, .40]) * rng.uniform(.70, 1.15), 5)
    for x in (-.035, 0, .035):
        a = np.linspace(0, 2 * math.pi, 40)
        m.tube(np.stack([x + .03 * np.sin(a), .150 * np.cos(a), .150 * np.sin(a)], 1), np.full(40, .022), (.60, .48, .28), 8)
    m.object("sedge_hay")
    return (0, 0, -.03), 1.16, .10


def fern_rhizome():
    """Than ngam duong xi duc: to, ngan, phu goc la cu va vay nau, dau la vong la non."""
    m, rng = M(), random.Random(13)
    ax = lambda q: np.array([-.80 + 1.30 * q, 0, -.22 + .42 * q ** 1.6])
    for k in range(95):
        q = (k + .5) / 95; a = k * 2.39996; o = np.array([-.25 * math.sin(a), math.cos(a), math.sin(a)])
        b = ax(q) + o * .11; d = o * .75 + np.array([.75, 0, .35]); d /= np.linalg.norm(d); l = .20 + .09 * q
        m.tube([b, b + d * l * .5, b + d * l + np.array([0, 0, .03])], [.050, .046, .026], np.array([.36, .24, .16]) * rng.uniform(.75, 1.25), 9)
        for j in range(5):
            p = b + d * l * rng.uniform(.2, 1); e = d + np.array([rng.uniform(-.7, .7), rng.uniform(-.7, .3), rng.uniform(-.7, .7)])
            blade(m, p, e, np.cross(e, [.2, 1, .3]), rng.uniform(.09, .15), .30, np.array([.68, .44, .24]) * rng.uniform(.8, 1.15), rows=5, cols=3)
    for k in range(34):
        q = rng.uniform(.02, .85); p = ax(q) + np.array([0, -.08, -.12]); s = np.linspace(0, 1, 14); l = rng.uniform(.30, .55)
        m.tube(p + np.stack([l * rng.uniform(-.7, .3) * s, -.05 * s, -l * s ** 1.2 + .02 * np.sin(s * 8 + k)], 1), .010 * (1 - .7 * s), (.22, .15, .11), 5)
    for a, h in ((-.5, .55), (.0, .70), (.45, .48)):
        s = np.linspace(0, 1, 60)
        c = ax(1) + np.array([.02 + a * .22, -.08, 0])
        up = np.stack([c[0] + a * .25 * s[:26] ** 1.3, c[1] + 0 * s[:26], c[2] + h * np.linspace(0, 1, 26)], 1)
        th = np.linspace(0, 2.6 * 2 * math.pi * .8, 60); rr = .115 * np.exp(-th * .13); sg = 1 if a >= 0 else -1
        cc = up[-1] + np.array([sg * .115, 0, 0]); coil = np.stack([cc[0] - sg * np.cos(th) * rr, cc[1] + 0 * th, cc[2] + np.sin(th) * rr], 1)
        m.tube(np.concatenate([up, coil[1:]]), np.concatenate([np.linspace(.040, .032, 26), np.linspace(.032, .012, 59)]), (.50, .60, .28), 10)
        for k in range(40):
            j = rng.randrange(0, 25); e = np.array([rng.uniform(-1, 1), rng.uniform(-1, -.1), rng.uniform(-.1, .9)])
            blade(m, up[j] + np.array([0, -.02, 0]), e, np.cross(e, [.2, 1, .3]), .085, .30, np.array([.70, .46, .24]) * rng.uniform(.85, 1.1), rows=5, cols=3)
    m.object("fern_rhizome")
    return (-.05, 0, .10), 1.92, 0


def dandelion_floret():
    """Mot trong hang tram hoa nho: luoi vang nam rang, ong nhi, hai dau nhuy cuon, chum long, qua non."""
    m, rng = M(), random.Random(14)
    yellow = np.array([.96, .78, .16])
    u, v = np.meshgrid(np.linspace(0, 1, 40), np.linspace(-1, 1, 31), indexing="ij")
    w = .055 + .13 * np.clip((u - .22) / .3, 0, 1) ** .8
    end = 1 - .055 * np.clip((u - .8) / .2, 0, 1) * (.5 - .5 * np.cos(v * 5 * math.pi))
    curl = np.clip((.40 - u) / .22, 0, 1)
    x, y = np.sin(v * (1 + 1.9 * curl)) * w / (1 + .5 * curl), .05 * v ** 2 - np.cos(v * 2.9) * .05 * curl + .05
    line = (.5 + .5 * np.cos(v * 4 * math.pi)) ** 6
    m.grid(np.stack([x - .24 * u ** 2, y - .06 * u, -.35 + 1.55 * u * end], -1), yellow * (1 - .16 * line)[..., None])
    c = bend_tube(m, [(0, -.02, .0), (.03, -.05, .30), (.10, -.06, .62)], .034, .036, (.90, .66, .14), 12)
    top = c[-1]
    bend_tube(m, [top, top + np.array([.02, 0, .12])], .017, .017, yellow)
    for s in (-1, 1):
        th = np.linspace(0, 4.6, 34); r = .085 * np.exp(-th * .10)
        p = top + np.array([.02 + s * .085, 0, .12]); m.tube(np.stack([p[0] - s * np.cos(th) * r, p[1] + 0 * th, p[2] + np.sin(th) * r], 1), .013 - .004 * th / 4.6, yellow * .96, 8)
    for k in range(70):
        a = k * 2.39996; o = np.array([math.cos(a), math.sin(a), 0]); l = rng.uniform(.62, .80); q = np.linspace(0, 1, 8)
        m.tube(np.array([0, 0, -.36]) + o * (.03 + .16 * q ** 1.4)[:, None] + np.array([0, 0, 1.]) * (l * q)[:, None], .0035 - .002 * q, (.96, .96, .93), 4)
    t = np.linspace(0, 1, 20)
    spin(m, .075 * np.sin(math.pi * np.clip(.12 + .80 * t, 0, 1)) ** .8, -.86 + .50 * t, (.78, .78, .52))
    m.object("dandelion_floret")
    return (-.06, 0, .20), 2.25, 0


def birch_seed():
    """Hat bach duong co hai canh va vay ba thuy cua duoi soc."""
    m = M()
    r, a = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 2 * math.pi, 81), indexing="ij")
    k = .62 * np.abs(np.cos(a)) ** .55 + .30
    vein = (.5 + .5 * np.cos(a * 22)) ** 4
    m.grid(np.stack([-.72 + np.cos(a) * r * k * .80, .02 * np.sin(a * 6) * r, np.sin(a) * r * k * 1.05 + .10 * r * np.abs(np.cos(a))], -1), np.array([.86, .72, .46]) * (1 - .16 * vein * r)[..., None])
    ball(m, (-.72, -.02, 0), .17, (.58, .38, .22), 1, (.78, .55, 1.65), 20)
    for s in (-1, 1):
        bend_tube(m, [(-.72, -.04, .26), (-.72 + s * .03, -.04, .38), (-.72 + s * .10, -.04, .48)], .012, .006, (.42, .28, .18), 6)
    brown = np.array([.62, .46, .28])
    blade(m, (.70, 0, -.62), (0, 0, 1), (1, 0, 0), 1.30, .30, brown, vein=.2, bend=.06, rows=21)
    for s in (-1, 1):
        blade(m, (.70 + s * .03, -.02, -.22), (s * .95, 0, .30), (-.3 * s, 0, 1), .56, .62, brown * 1.06, vein=.15, bend=.25, rows=17)
    m.object("birch_seed")
    return (-.03, 0, .02), 1.90, 0


def pine_bark():
    """Mieng than thong cat bac: vo ngoai day, lop vo trong an duoc, go."""
    m, rng = M(), random.Random(15)
    wood = lambda Q, A: np.array([.90, .76, .50]) * (1 - .10 * (.5 + .5 * np.sin(A * 60 + 2 * np.sin(Q * 9))) ** 3)[..., None]
    inner = lambda Q, A: np.array([.93, .80, .62]) * (1 - .12 * (.5 + .5 * np.sin(A * 90)) ** 4)[..., None]
    spin(m, np.full(40, .50), np.linspace(-.85, .95, 40), wood, math.pi, 2 * math.pi, sides=120)
    spin(m, np.full(30, .56), np.linspace(-.85, .42, 30), inner, math.pi, 2 * math.pi, sides=120)
    n = 260
    A, Z = np.meshgrid(np.linspace(math.pi, 2 * math.pi, n), np.linspace(-.85, .02, 190))
    g = np.zeros_like(A); pts = [(rng.uniform(3.0, 6.4), rng.uniform(-1, .2)) for _ in range(46)]
    D = np.sort(np.stack([np.hypot((A - a) * .62, (Z - z) * .55) for a, z in pts]), 0); edge = np.clip((D[1] - D[0]) / .07, 0, 1)
    r = .60 + .13 * edge ** .6 + .004 * np.sin(Z * 70 + 4 * np.sin(A * 5))
    m.grid(np.stack([np.cos(A) * r, np.sin(A) * r, Z], -1), np.array([.30, .20, .15]) * (1 - edge)[..., None] + np.array([.56, .38, .27]) * edge[..., None] * (1 - .12 * np.sin(Z * 70 + 4 * np.sin(A * 5)))[..., None])
    for r0, r1, z, c in ((.0, .50, .95, (.93, .80, .54)), (.50, .56, .42, (.96, .84, .68)), (.56, .70, .02, (.50, .32, .22))):
        a, r = np.meshgrid(np.linspace(math.pi, 2 * math.pi, 90), np.linspace(r0, r1, 40))
        m.grid(np.stack([np.cos(a) * r, np.sin(a) * r, z + 0 * r], -1), np.array(c) * (1 - (.22 * (.5 + .5 * np.sin(r * 120)) ** 3 if r0 == 0 else 0 * r))[..., None])
    m.object("pine_bark")
    return (0, 0, .02), 2.45, .32


def spruce_tip():
    """Dot non mua xuan: la kim mem, xanh nhat, con vay nau o goc, tren canh gia xanh sam."""
    m, rng = M(), random.Random(16)
    c = bend_tube(m, [(-1.0, 0, -.42), (-.4, 0, -.26), (.05, 0, -.10)], .040, .034, (.52, .36, .22), 8, 40)
    n = bend_tube(m, [(.05, 0, -.10), (.42, 0, .06), (.78, 0, .30)], .032, .016, (.66, .70, .36), 8, 40)
    def fur(line, count, l0, color, lean):
        for k in range(count):
            q = (k + .5) / count; i = min(38, int(q * 39)); d = line[i + 1] - line[i]; d /= np.linalg.norm(d)
            a = k * 2.39996; u = np.cross(d, [0, 1, 0]); v = np.cross(d, u); o = u * math.cos(a) + v * math.sin(a)
            e = o + d * lean; e /= np.linalg.norm(e); l = l0 * rng.uniform(.85, 1.1) * (1 - .35 * q ** 6)
            m.tube([line[i], line[i] + e * l * .5 + d * l * .04, line[i] + e * l + d * l * .14], [.0135, .0145, .003], np.asarray(color) * rng.uniform(.82, 1.15), 5)
    fur(c, 150, .30, (.20, .33, .17), .75)
    fur(n, 170, .25, (.60, .76, .32), 1.25)
    for k in range(16):
        a = k * 2.39996; e = np.array([.8, math.cos(a), math.sin(a)]); blade(m, (.02, 0, -.11), e, np.cross(e, [.2, 1, .3]), .12, .6, np.array([.66, .42, .22]), rows=7, cols=5)
    m.object("spruce_tip")
    return (-.05, 0, -.02), 1.42, .05


def fern_sori():
    """Mat duoi mot la chet: thuy tron, o bao tu hinh than xep hai hang doc gan giua."""
    m, rng = M(), random.Random(4)
    q = np.linspace(0, 1, 30)
    m.tube(np.stack([0 * q, 0 * q - .01, -1 + 2.0 * q], 1), .022 - .012 * q, (.60, .52, .32), 8)
    for k in range(12):
        z = -.92 + 1.80 * k / 11
        l = .60 * math.sin(math.pi * (.22 + .74 * k / 11)) ** .8
        for s in (-1, 1):
            d = np.array([s * .97, 0, .24]); n = np.array([-.24 * s, 0, .97])
            x, y = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 9), indexing="ij")
            half = .088 * np.clip((1 - x ** 5), 0, 1) ** .5 * (.86 + .14 * np.cos(x * 34))
            p = np.array([0, 0, z]) + (l * x)[..., None] * d + (y * half)[..., None] * n + (-.02 * np.abs(y) ** 2)[..., None] * np.array([0, -1.0, 0])
            m.grid(p, np.array([.55, .64, .36]) * (1 - .14 * np.exp(-(y / .12) ** 2))[..., None] * rng.uniform(.93, 1.06))
            count = max(1, int(l / .115))
            for j in range(count):
                for w in (-1, 1):
                    c = np.array([0, -.02, z]) + d * l * (.14 + .58 * (j + .5) / count) + n * w * .040
                    a, t = np.meshgrid(np.linspace(0, 2 * math.pi, 17), np.linspace(0, math.pi / 2, 5))
                    r = .030 * (1 - .42 * np.exp(-((np.cos(a - (1.5708 if w > 0 else -1.5708)) - 1) / .22) ** 2))
                    b = np.stack([np.cos(a) * np.sin(t) * r, -np.cos(t) * .014, np.sin(a) * np.sin(t) * r], -1) + c
                    m.grid(b, np.array([.52, .32, .18]) * rng.uniform(.85, 1.15) * (1 + .25 * np.cos(t))[..., None])
    m.object("fern_sori")
    return (0, 0, 0), 2.12, 0


ITEMS = {"dandelion": (dandelion, 1500, 1500), "leaf": (leaf, 500, 1300), "seed": (seed, 700, 1100), "spruce_cone": (lambda: cone("spruce"), 600, 1200),
         "pine_cone": (lambda: cone("pine"), 900, 1000), "catkin": (catkin, 600, 1200), "linnea": (linnea, 1700, 1000), "fruit": (fruit, 700, 900), "myosotis": (myosotis, 1300, 1500),
         "clover": (clover, 1550, 1400), "clover_leaf": (clover_leaf, 1100, 1100), "bilberry": (bilberry, 1400, 1200), "berry": (berry, 900, 1000),
         "crozier": (crozier, 1000, 1200), "moss": (moss, 1700, 1400), "moss_step": (moss_step, 1200, 1200), "sedge": (sedge, 1300, 1500), "sedge_cut": (sedge_cut, 1700, 900),
         "forget_plant": (forget_plant, 1900, 2100), "forget_flower": (forget_flower, 900, 900), "forget_bud": (forget_bud, 1000, 1000), "forget_seed": (forget_seed, 1200, 900),
         "forget_cutting": (forget_cutting, 800, 1200), "fern_sori": (fern_sori, 900, 1300), "birch_leaf": (birch_leaf, 900, 1200), "winged": (winged, 900, 1000), "needles": (needles, 800, 1100),
         "linnea_cut": (linnea_cut, 900, 1300), "linnea_sprig": (linnea_sprig, 1500, 760), "clover_floret": (clover_floret, 800, 1200), "clover_nodule": (clover_nodule, 1000, 1200),
         "clover_four": (clover_four, 1100, 1100), "bilberry_flower": (bilberry_flower, 1100, 1100), "bilberry_rhizome": (bilberry_rhizome, 1500, 950), "moss_capsule": (moss_capsule, 1200, 1100),
         "moss_wall": (moss_wall, 1300, 1150), "sedge_fruit": (sedge_fruit, 1000, 1100), "sedge_hay": (sedge_hay, 1500, 720), "fern_rhizome": (fern_rhizome, 1200, 1200),
         "dandelion_floret": (dandelion_floret, 700, 1300), "birch_seed": (birch_seed, 1400, 900), "pine_bark": (pine_bark, 1000, 1200), "spruce_tip": (spruce_tip, 1400, 900)}


def simple(name, normal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = [x for x in N if x.type == "OUTPUT_MATERIAL"][0]
    if normal:
        g, k, e = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeEmission")
        k.operation = "MULTIPLY_ADD"
        k.inputs[1].default_value = k.inputs[2].default_value = (.5, .5, .5)
        L.new(g.outputs["Normal"], k.inputs[0]); L.new(k.outputs[0], e.inputs[0]); L.new(e.outputs[0], out.inputs[0])
    else:
        a = N.new("ShaderNodeAttribute"); a.attribute_name = "c"
        b = [x for x in N if x.type == "BSDF_PRINCIPLED"][0]
        b.inputs["Roughness"].default_value = .8
        L.new(a.outputs[0], b.inputs["Base Color"])
    return m


def render():
    global COLOR, NORMAL
    for name in (ONLY or ITEMS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        S = bpy.context.scene
        COLOR, NORMAL = simple("color", False), simple("normal", True)
        build, W, H = ITEMS[name]
        c, size, tilt = build()
        cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.sensor_fit = "VERTICAL"; cam.ortho_scale = size; cam.clip_start = .0001
        co = bpy.data.objects.new("c", cam); S.collection.objects.link(co); S.camera = co
        co.location = Vector(c) + Vector((0, -math.cos(tilt), math.sin(tilt))) * size * 3
        co.rotation_euler = (Vector(c) - co.location).to_track_quat("-Z", "Y").to_euler()
        l = bpy.data.lights.new("s", "SUN"); l.energy = 4.2; l.angle = .15
        lo = bpy.data.objects.new("s", l); S.collection.objects.link(lo); lo.rotation_euler = Vector((-.75, -.75, .9)).to_track_quat("Z", "Y").to_euler()
        w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
        S.render.engine = "CYCLES"; S.render.film_transparent = True; S.cycles.max_bounces = 2
        S.view_settings.view_transform = "Standard"
        S.render.resolution_x, S.render.resolution_y = W, H
        for suffix, material, samples in (("", None, 24), ("_n", NORMAL, 12)):
            bpy.context.view_layer.material_override = material
            S.view_settings.view_transform = "Raw" if material else "Standard"
            S.cycles.samples = samples
            S.render.filepath = "%s/%s%s.png" % (OUT, name, suffix)
            bpy.ops.render.render(write_still=True)
        print("LUCENT_DETAIL", name)


if __name__ == "__main__":
    render()
