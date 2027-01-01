"""Hai luong rau trong san trai va bon cay luc truong thanh: khoai tay, dau tay, dau Ha Lan, ly chua den.
python3 build_garden.py -- <thu muc .lmesh> <thu muc anh> [ten cay]
Moi cay la mot model rieng, goc o tam nua luong, y = 0 la mat san. Vi tri luong phai khop GardenBeds.cs."""
import math
import os
import random
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env
import solids

UP = np.array([0, 1.0, 0])
unit = env.unit_rows

# ---------------------------------------------------------------- Luong: x, z tam, nua rong, nua dai (tinh toi mep ngoai go)
BEDS = {"A": (-5.10, 2.00), "B": (-7.30, 2.00)}
HALF_X, HALF_Z = .60, 1.75
LOG_R = .068
SOIL = .205                     # mat dat trong luong cao hon san
IN_X, IN_Z = HALF_X - 2 * LOG_R, HALF_Z - 2 * LOG_R
PLOT_Z = .82                    # tam moi nua luong cach tam luong
PLOTS = {"strawberry": ("A", -1), "potato": ("A", 1), "currant": ("B", -1), "pea": ("B", 1)}


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def soil_y(kind, x, z):
    """Mat dat trong mot nua luong (toa do rieng cua nua luong do)."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    lump = .010 * np.sin(x * 13.1 + 2 * np.sin(z * 7.3)) * np.sin(z * 11.7 + 1.3 * np.sin(x * 9.1)) + .006 * np.sin(x * 31 + z * 23) * np.sin(z * 37 - x * 11)
    y = SOIL + lump
    if kind == "potato":        # hai luong vun cao, khoai tay moc tren dinh
        y = y - .03 + .125 * np.exp(-((np.abs(x) - .215) / .095) ** 2) * smooth(-.80, -.62, z) * smooth(.78, .60, z)
    if kind == "currant":       # vun nhe quanh hai goc
        y = y + .035 * sum(np.exp(-((x - a) ** 2 + (z - b) ** 2) / .03) for a, b in CURRANTS)
    if kind == "strawberry":
        y = y + .030 * np.exp(-((np.abs(x) - .20) / .13) ** 2)
    return y


CURRANTS = ((-.02, -.36), (.04, .40))


# Tam cac hoc trong cay, chep tu bang SPOTS in ra boi finish()
HOLES = {"strawberry": ((-.197, -.551), (.230, -.644), (-.222, -.138), (.214, -.191), (-.201, .336), (.198, .252), (-.227, .685), (.215, .664)),
         "potato": ((-.212, -.524), (-.213, -.031), (-.201, .495), (.230, -.417), (.198, .055), (.203, .588)), "currant": CURRANTS}
RELIEF = None


def old_log(b, rng, start, end, r, tone):
    """Than go cu: tho noi go, khe nut lom that, hai dau mon tron va sut."""
    global RELIEF
    if RELIEF is None:
        import cv2
        import build_bed_wood
        h = build_bed_wood.bark_side(None)
        RELIEF = cv2.GaussianBlur(np.tile(h, (3, 3)), (0, 0), 3.0)[h.shape[0]:2 * h.shape[0], h.shape[1]:2 * h.shape[1]]
    start, end = np.asarray(start, float), np.asarray(end, float)
    d = end - start; length = np.linalg.norm(d); d = d / length
    side = unit(np.cross(d, UP)); up = np.cross(side, d)
    sides, rings = 56, int(length / .024) + 5
    ph = [rng.uniform(0, 6.28) for _ in range(8)]
    along_ = np.concatenate([[0, .004, .011, .022], np.linspace(.04, length - .04, rings - 8), length - np.array([.022, .011, .004, 0])])
    S, A = np.meshgrid(along_, np.linspace(0, 2 * math.pi, sides + 1), indexing="ij")
    uv = np.stack([A / (2 * math.pi) + round(ph[0], 3), S / 1.7 + ph[1]], -1)
    hh, ww = RELIEF.shape
    px = (uv[..., 0] % 1) * ww; py = ((-uv[..., 1]) % 1) * hh       # hang dau cua anh la v = 1
    rough = np.clip(RELIEF[py.astype(int) % hh, px.astype(int) % ww], -9, 2.2)
    R = r * (1 + .045 * np.cos(A * 2 + ph[2]) + .035 * np.cos(A * 3 + ph[3] + S * 1.1) + .020 * np.cos(A * 5 + ph[4] - S * 1.7) + .022 * np.sin(S * 6 + ph[5]) * np.cos(A + ph[6]))
    R = R + rough * .0011
    e = np.minimum(S, length - S)
    chip = .0035 * np.sin(A * 4 + ph[6]) * np.sin(A * 9 + ph[7]) + .0025 * np.sin(A * 17 + ph[5])
    worn = np.clip(1 - e / .030, 0, 1)
    R = R - (.0085 * worn ** 2.2 + np.clip(chip, 0, 1) * worn * 1.6)
    bow = .005 * np.sin(S / length * math.pi * 1.7 + ph[7])
    radial = np.cos(A)[..., None] * side + np.sin(A)[..., None] * up
    P = start + S[..., None] * d + bow[..., None] * side + R[..., None] * radial
    P[:, -1] = P[:, 0]
    n, m = P.shape[:2]
    i = np.arange(n * m).reshape(n, m)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    p = P.reshape(-1, 3)
    if np.dot(np.cross(p[f[0][1]] - p[f[0][0]], p[f[0][2]] - p[f[0][0]]), radial.reshape(-1, 3)[f[0][0]]) < 0:
        f = f[:, [0, 2, 1]]
    g = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    N = np.zeros_like(p)
    for a in range(3):
        np.add.at(N, f[:, a], g)
    N = N.reshape(n, m, 3); N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]
    N = unit(N.reshape(-1, 3))
    tone = np.asarray(tone, float)
    c = np.repeat(tone[None], len(p), 0) * (.95 + .09 * np.sin(S * 3 + ph[5])).reshape(-1, 1)
    ao = (245 + np.clip(rough, -9, 0) * 11).reshape(-1, 1)
    wet = 1 - smooth(.0, .13, p[:, 1])[:, None]       # chan go hut nuoc tu dat: sam va xanh reu
    c = c * (1 - wet * np.array([.42, .34, .44]))
    b.add(p, N, np.concatenate([c, ao], 1), f, uv.reshape(-1, 2), "WoodBed")
    for k, nn in ((0, -d), (n - 1, d)):               # mat cua, hoi lom o giua vi go co lai
        ring = P[k, :-1]; mid = ring.mean(0)
        pts, tex = [mid - nn * .004], [[.5, .5]]
        ang = np.arange(sides) * 2 * math.pi / sides
        for s_ in (.5, 1.0):
            pts += list(mid + (ring - mid) * s_ - nn * .002 * (1 - s_)); tex += [[.5 + .49 * s_ * math.cos(a), .5 + .49 * s_ * math.sin(a)] for a in ang]
        g = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
        for j in range(sides):
            x, y = 1 + j, 1 + (j + 1) % sides
            g += [(x, x + sides, y + sides), (x, y + sides, y)]
        pts = np.array(pts)
        if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), nn) < 0:
            g = [(x, z, y) for x, y, z in g]
        wet = 1 - smooth(.0, .13, pts[:, 1])[:, None]
        b.add(pts, nn, np.concatenate([tone * (1 - wet * np.array([.42, .34, .44])), np.full((len(pts), 1), 235.)], 1), g, tex, "EndBed")


def bed(name):
    """Khung go tron hai lop, dau go gac cheo o goc nhu tuong nha, va mat dat."""
    b = env.Builder()
    rng = random.Random(51 if name == "A" else 52)
    cx, cz = BEDS[name]
    tones = [(130, 128, 124), (118, 116, 114), (140, 134, 126), (112, 112, 108)]   # mau that nam trong T_WoodBed
    x, z = HALF_X - LOG_R, HALF_Z - LOG_R
    for k in range(2):
        for s in (-1, 1):
            r = LOG_R * rng.uniform(.96, 1.04)
            y = .058 + k * .110
            old_log(b, rng, (cx + s * x, y, cz - HALF_Z - .07), (cx + s * x + rng.uniform(-.006, .006), y, cz + HALF_Z + .06), r, rng.choice(tones))
            y += .055
            r = LOG_R * rng.uniform(.95, 1.02)
            old_log(b, rng, (cx - HALF_X - .06, y, cz + s * z), (cx + HALF_X + .07, y, cz + s * z), r, rng.choice(tones))
    # Dat: luoi min, chia doi cho hai loai cay, mep dat ap sat go
    n, m = 96, 314
    gx, gz = np.linspace(-IN_X - .05, IN_X + .05, n), np.linspace(-IN_Z - .05, IN_Z + .05, m)
    X, Z = np.meshgrid(gx, gz, indexing="ij")
    low, high = [k for k, (q, _) in sorted(PLOTS.items(), key=lambda i: i[1][1]) if q == name]
    t = smooth(-.07, .07, Z)
    Y = soil_y(low, X, Z + PLOT_Z) * (1 - t) + soil_y(high, X, Z - PLOT_Z) * t
    nr = np.random.default_rng(7 if name == "A" else 8)
    import build_soil                       # nhap nho theo dung vun dat trong T_Soil (anh trai theo toa do that x 1,43)
    import cv2
    H = cv2.GaussianBlur(np.pad(build_soil.height(), 32, mode="wrap"), (0, 0), 9)[32:-32, 32:-32]
    s = H.shape[0]
    top = float(np.quantile(H, .97))
    # soil_y la dinh cac vun dat: rom, nga, qua dau nam tren do nen dat chi duoc lom xuong, khong doi len vui chung
    amp = np.where(np.array([low, high])[(Z > 0).astype(int)] == "strawberry", .32, .75)
    Y = Y + amp * -top + amp * H[((-(Z + cz) * 1.43 % 1) * s).astype(int) % s, (((X + cx) * 1.43 % 1) * s).astype(int) % s]
    edge = np.minimum(IN_X + .05 - np.abs(X), IN_Z + .05 - np.abs(Z))
    Y = Y - .018 * (1 - smooth(.03, .10, edge))
    ao = 175 + 80 * smooth(.02, .16, edge)
    ao = ao * (1 - .25 * smooth(SOIL + .02, SOIL - .03, Y))
    i = np.arange(n * m).reshape(n, m)
    f = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    P = np.stack([X + cx, Y, Z + cz], -1).reshape(-1, 3)
    g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    N = np.zeros_like(P)
    for a in range(3):
        np.add.at(N, f[:, a], g)
    N = unit(N)
    assert N[:, 1].mean() > 0
    # Mat dat la luoi rieng: trong game tay nguoi choi vun dat len lap hoc (GardenSoil.cs), luoi phai giu dung thu tu n x m
    b.ground = env.Builder()
    b.ground.add(P, N, np.concatenate([np.full((len(P), 3), 128.), ao.reshape(-1, 1)], 1), f, P[:, [0, 2]], "Soil")
    # Vach dat ben trong, de khe giua hai lop go khong nhin xuyen qua
    for sx, sz, l in ((1, 0, IN_Z), (-1, 0, IN_Z), (0, 1, IN_X), (0, -1, IN_X)):
        n = np.array([sx, 0, sz], float); a = np.array([sz, 0, sx], float)
        at = np.array([cx, 0, cz]) + n * ((IN_X if sx else IN_Z) + .045)
        q = np.array([at - a * (l + .05), at + a * (l + .05), at + a * (l + .05) + UP * (SOIL - .04), at - a * (l + .05) + UP * (SOIL - .04)])
        b.add(q, n, (92, 92, 92, 170), [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)], q[:, [0, 1]], "Soil")
    # Cuc dat to vo goc canh, vui mot phan
    nr = np.random.default_rng(17 if name == "A" else 18)
    for _ in range(170):
        px, pz = rng.uniform(-IN_X + .02, IN_X - .02), rng.uniform(-IN_Z + .02, IN_Z - .02)
        r = .006 + .016 * rng.random() ** 2.5
        kind = low if pz < 0 else high
        if kind == "strawberry":
            r = min(r, .008)
        lz = pz + (PLOT_Z if pz < 0 else -PLOT_Z)          # cho se dao hoc thi khong co cuc dat nao treo ben tren
        if kind == "pea" and abs(abs(px) - .095) < .085 + r or any(math.hypot(px - a, lz - c) < .135 + r for a, c in HOLES.get(kind, ())):
            continue
        py = float(soil_y(kind, px, pz + (PLOT_Z if pz < 0 else -PLOT_Z)))
        v, tri = env.ICO[2]
        cut = unit(nr.normal(0, 1, (9, 3)))                      # vat bang cac mat phang ngau nhien
        d = np.minimum(1.12, (nr.uniform(.62, .95, 9) / np.maximum(v @ cut.T, .05)).min(1))
        for k in (4, 9, 17):
            a = nr.normal(0, k, (3, 3))
            d = d * (1 + .34 / k ** .8 * np.sin(v @ a[0] + nr.uniform(0, 6)) * np.sin(v @ a[1] + nr.uniform(0, 6)))
        turn = env.rot((0, 1, 0), rng.uniform(0, 360)).T
        q = v * d[:, None] * np.array([1, rng.uniform(.55, .85), rng.uniform(.7, 1.05)]) * r @ turn
        t3 = np.asarray(tri)
        gn = np.cross(q[t3[:, 1]] - q[t3[:, 0]], q[t3[:, 2]] - q[t3[:, 0]])
        nn = np.zeros_like(q)
        for a in range(3):
            np.add.at(nn, t3[:, a], gn)
        nn = unit(nn)
        if (nn * (v @ turn)).sum() < 0:      # xoay ca huong, neu khong cuc dat se bi toi den
            nn = -nn
        shade = 150 + 90 * smooth(-.6, .4, q[:, 1] / r)
        b.add(q + np.array([cx + px, py + r * (-.35 if kind == "strawberry" else -.10), cz + pz]), nn, np.concatenate([np.full((len(q), 3), 128. * rng.uniform(.88, 1.10)), shade[:, None]], 1), tri, mat="Soil")
    return b


# ---------------------------------------------------------------- La, than, qua
TILE = {"currant": (0, 0, .5), "potato": (.5, 0, .25), "strawberry": (.75, 0, .25), "pea": (0, .5, .25), "stipule": (.25, .5, .25), "petal": (.5, .5, .25), "sepal": (.875, .5, .125)}
SKIN = {"berry": (0, .5), "currant": (.5, .5), "pod": (.5, 0)}      # goc cua tung loai vo qua trong T_CropFruit
FIBRE = (.76, .505)
GREY = np.array([128., 128, 128])


class GrowBuilder(env.Builder):
    """Nho them cho tung dinh: moc tu diem nao, sinh luc nao, rung luc nao. Shader LucentCrop lam cay lon lien tuc tu do, khong trao model."""
    LEAF, AXIS, BERRY, CURRANT, FLOWER, STATIC, POD, CALYX, OLD, SEED = range(10)   # OLD: la luc non xanh, gia moi nga vang

    def __init__(self):
        super().__init__()
        self.G1, self.G2 = [], []
        self.root = np.zeros(3)
        self.now = (None, 0.0, 9.0, self.STATIC)
        self.GR, self.soft, self.straw, self.group, self.PIVOT = [], [], [], -1, []     # nhom de go roi (untangle.py)

    def begin(self, pivot):
        self.PIVOT.append(np.array(pivot, float)); self.group = len(self.PIVOT) - 1

    @property
    def SOFT(self):
        return np.concatenate(self.soft)

    @property
    def STRAW(self):
        return np.concatenate(self.straw)

    def add(self, p, n, c, f, uv=None, mat="WoodOld", rings=None, flex=0.0):
        """flex: dau la rung may met khi gio; chi phien la co, than cuong hoa qua bang 0."""
        super().add(p, n, c, f, uv, mat)
        k = len(self.P[-1])
        pivot, birth, end, kind = self.now
        if rings is not None:           # than: moi khoanh co tam va ngay sinh rieng
            pivot, birth = rings
            kind = self.AXIS
        if mat == "Crop" and kind in (self.BERRY, self.CURRANT, self.POD):
            kind = self.CALYX           # dai hoa lon cung qua nhung khong doi mau
        pivot = np.zeros(3) if pivot is None else pivot
        g1 = np.zeros((k, 4)); g1[:, :3] = pivot; g1[:, 3] = birth + 10 * np.round(np.minimum(flex, .02) * 4000)
        g2 = np.zeros((k, 4)); g2[:, :3] = self.root; g2[:, 3] = end + 10 * kind
        self.G1.append(g1); self.G2.append(g2)
        self.GR.append(np.full(k, -1 if rings is not None or kind == self.STATIC else self.group))
        self.soft.append(np.full(k, bool(getattr(self, "limp", False)))); self.straw.append(np.full(k, bool(getattr(self, "is_straw", False))))

    def write(self, path):
        import struct
        P, N, C, U, G1, G2 = (np.concatenate(x) for x in (self.P, self.N, self.C, self.U, self.G1, self.G2))
        F = {m: np.concatenate(v) for m, v in self.F.items()}
        used = np.unique(np.concatenate([v.ravel() for v in F.values()]))
        back = np.zeros(len(P), int); back[used] = np.arange(len(used))
        with open(path, "wb") as f:
            f.write(b"LMSH" + struct.pack("<iii", 3, len(used), len(F)))
            for name, faces in F.items():
                f.write(struct.pack("<i", len(name)) + name.encode("ascii") + struct.pack("<i", faces.size))
            f.write(P[used].astype("<f4").tobytes() + N[used].astype("<f4").tobytes())
            f.write(np.clip(C[used] + .5, 0, 255).astype("u1").tobytes() + U[used].astype("<f4").tobytes())
            f.write(G1[used].astype("<f4").tobytes() + G2[used].astype("<f4").tobytes())
            for faces in F.values():
                f.write(back[faces].astype("<i4").tobytes())
        print("LUCENT %-24s %7d tam giac  %d dinh" % (os.path.basename(path), sum(len(v) for v in F.values()), len(used)))


class Plant:
    """Mot model cay. Nho tam cac la da dat de la moi khong nam chong len la cu."""

    def __init__(self, seed):
        self.b, self.rng, self.at, self.count = GrowBuilder(), random.Random(seed), [], 0
        self.gr = random.Random(seed + 1)    # rieng cho ngay sinh, de dang cay da duyet khong doi
        self.leaves, self.fruit = [], []     # de sau cung bo la nao dam vao qua

    def live(self, pivot, birth, end=9.0, kind=GrowBuilder.LEAF):
        """Moi thu ve sau dong nay thuoc cung mot la (hoa, qua) moc ra tu pivot."""
        self.b.now = (np.array(pivot, float), birth, end, kind)
        if kind in (GrowBuilder.LEAF, GrowBuilder.OLD):
            self.b.begin(pivot); self.open = False
        elif not getattr(self, "open", False):
            self.b.group = -1

    def unit(self, pivot):
        """Bat dau mot chum: cuong, hoa, qua ve sau dong nay di cung nhau khi go roi."""
        self.open = pivot is not None
        if self.open:
            self.b.begin(pivot)

    def still(self):
        self.b.now = (None, 0.0, 9.0, GrowBuilder.STATIC)

    def extra(self, draw):
        """Ve them ma khong lam lech day so ngau nhien cua cay da duyet."""
        keep = self.rng.getstate(); draw(); self.rng.setstate(keep)

    def room(self, p, r):
        return all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > (r + q[3]) ** 2 * .30 for q in self.at)

    def leaf(self, tile, base, d, up, length, width, droop=.5, fold=.25, wave=.0, tone=1.0, grid=(5, 4), ao=235, start=.045, mirror=False, soft=.45):
        """La cong: d huong song la, up phia mat tren. droop: goc cup dan ve ngon (rad); fold: hai nua gap len."""
        d = unit(np.asarray(d, float)); side = unit(np.cross(up, d)); n = np.cross(d, side)
        nu, nv = grid
        u, v = np.linspace(0, 1, nu + 1), np.linspace(-1, 1, nv + 1)
        ang = -droop * u ** 1.3
        step = length / nu
        mid = np.zeros((nu + 1, 3)); nn = np.zeros((nu + 1, 3))
        for k in range(nu + 1):
            t = d * math.cos(ang[k]) + n * math.sin(ang[k])
            nn[k] = n * math.cos(ang[k]) - d * math.sin(ang[k])
            if k:
                mid[k] = mid[k - 1] + (t + last) / 2 * step
            last = t
        mid = mid - mid[0] - (mid[1] - mid[0]) * start * nu
        ph = self.rng.uniform(0, 6.28)
        V, U_ = np.meshgrid(v, u)
        hw = width / 2
        lift = fold * np.abs(V) * hw * .9 + wave * length * np.sin(U_ * 7 + ph + V * 1.5) * np.abs(V)
        P = np.asarray(base) + mid[:, None] + side * (V * hw * math.cos(min(1.2, fold)))[..., None] + nn[:, None] * lift[..., None]
        x0, y0, w = TILE[tile]
        uv = np.stack([x0 + w * (.5 + (-.5 if mirror else .5) * V * .97), y0 + .004 + .492 * U_], -1)
        i = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        f = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        p = P.reshape(-1, 3)
        g = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        N = np.zeros_like(p)
        for a in range(3):
            np.add.at(N, f[:, a], g)
        N = unit(N)
        if (N @ n).mean() < 0:        # mat truoc cua tam giac luon la mat tren cua la
            N = -N
            f = f[:, [0, 2, 1]]
        N = unit(N * (1 - soft) + UP * soft)
        c = np.append(np.clip(GREY * np.asarray(tone), 0, 255), ao)
        bend_ = np.repeat(u ** 2, nv + 1) * length * .075 if length > .015 and tile not in ("petal", "sepal") else 0.0
        self.b.add(p, N, c, f, uv, "Crop", None, bend_)
        self.count += 1
        if length > .015 and tile not in ("petal", "sepal"):
            w = np.array([(i, j, 5 - i - j) for i in range(6) for j in range(6 - i)]) / 5
            self.leaves.append((len(self.b.F["Crop"]) - 1, (w @ p[f]).reshape(-1, 3), tile == "currant"))

    def stem(self, pts, r0, r1, color, sides=5, ao=235, mat="Crop", axis=None, flat=False):
        """axis=(sinh o goc, sinh o ngon): than dai dan ra; bo trong thi lon nhu mot phan cua la dang ve."""
        pts = np.asarray(pts, float)
        if axis is not None:       # chia min de dau than dang dai khong thanh mot cai gai nhon
            from scipy.interpolate import CubicSpline
            k = np.arange(len(pts)); q = np.linspace(0, len(pts) - 1, (len(pts) - 1) * 4 + 1)
            pts = CubicSpline(k, pts)(q)
            color = np.asarray(color, float)
            if color.ndim == 2:
                color = np.stack([np.interp(q, k, color[:, c]) for c in range(3)], 1)
        cap = sides >= 5 and not flat
        if cap:      # bit dau canh bang mot chop tu
            pts = np.concatenate([pts, [pts[-1] + unit(pts[-1] - pts[-2]) * r1 * 1.1]])
            color = np.asarray(color, float)
            if color.ndim == 2:
                color = np.concatenate([color, color[-1:]])
        n = len(pts)
        radii = np.concatenate([np.linspace(r0, r1, n - 1), [r1 * .12]]) if cap else np.linspace(r0, r1, n)
        t = unit(np.gradient(pts, axis=0))
        ref = np.array([.31, .17, .93]) if abs(t[0] @ np.array([.31, .17, .93])) < .9 else np.array([1., 0, 0])
        a = np.linspace(0, 2 * math.pi, sides + 1)
        u = unit(ref - t[0] * (ref @ t[0]))
        P, N = [], []
        for k in range(n):
            u = unit(u - t[k] * (u @ t[k]))
            v = np.cross(t[k], u)
            q = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
            P.append(pts[k] + q * radii[k]); N.append(q)
        i = np.arange(n * (sides + 1)).reshape(n, sides + 1)
        f = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
        A, K = np.meshgrid(np.linspace(0, .10, sides + 1), np.linspace(0, .05, n))
        color = np.asarray(color, float)
        c = np.broadcast_to(color if color.ndim == 1 else np.repeat(color, sides + 1, 0), (n * (sides + 1), 3))
        uv = np.stack([FIBRE[0] + A, FIBRE[1] + K], -1) if mat == "Crop" else np.stack([A * 10, np.repeat(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])[:, None] * 1.6, sides + 1, 1)], -1)
        rings = None
        if axis is not None:
            m = n - 1 if cap else n
            birth = np.interp(np.arange(n), np.arange(m), np.linspace(axis[0], axis[1], m))
            rings = (np.repeat(pts, sides + 1, 0), np.repeat(birth, sides + 1))
        self.b.add(np.array(P), np.array(N).reshape(-1, 3), np.concatenate([c, np.full((len(c), 1), float(ao))], 1), f, uv, mat, rings)

    def ball(self, at, r, color, level=1, shape=None, mat="Fruit", ao=235):
        v, f = env.ICO[level]
        q = v if shape is None else shape(v)
        c = np.asarray(color(v) if callable(color) else color, float)
        c = np.broadcast_to(c, (len(v), 3))
        self.b.add(np.asarray(at) + q * r, unit(v), np.concatenate([c, np.full((len(v), 1), float(ao))], 1), f, np.full((len(v), 2), FIBRE) if mat == "Crop" else None, mat)

    def round(self, at, axis, length, profile, tile, color, rings=12, sides=14, ao=240, mat="Fruit", lumps=None, repeat=1):
        """Khoi tron xoay quanh axis: profile(q) la ban kinh / length. Phap tuyen tinh tu hinh that."""
        ax = unit(np.asarray(axis, float)); a0 = unit(np.cross(ax, [.3, .1, .95])); b0 = np.cross(ax, a0)
        q = .5 - .5 * np.cos(np.linspace(0, math.pi, rings + 1)); th = np.linspace(0, 2 * math.pi, sides + 1)
        Q, TH = np.meshgrid(q, th, indexing="ij")
        rad = profile(Q) * (1 if lumps is None else lumps(Q, TH))
        P = np.asarray(at) + ax * (Q * length)[..., None] + (a0 * np.cos(TH)[..., None] + b0 * np.sin(TH)[..., None]) * (rad * length)[..., None]
        dq, dt = np.gradient(P, axis=0), np.gradient(P, axis=1)
        dt[:, 0] = dt[:, -1] = P[:, 1] - P[:, -2]
        N = np.cross(dt, dq); N[0], N[-1] = -ax, ax
        N = unit(N.reshape(-1, 3))
        out = (P - (np.asarray(at) + ax * (np.clip(Q, .2, .8) * length)[..., None])).reshape(-1, 3)
        N = np.where(((N * out).sum(1) < 0)[:, None], -N, N)
        i = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
        f = np.concatenate([np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3)])
        c = np.asarray(color(Q, TH) if callable(color) else color, float)
        c = np.broadcast_to(c, P.shape)
        if tile is None:
            uv = np.full(P.shape[:2] + (2,), .2) if mat == "Fruit" else np.full(P.shape[:2] + (2,), FIBRE)
        else:
            x0, y0 = SKIN[tile]
            uv = np.stack([x0 + .5 * (.01 + .98 * TH / (2 * math.pi)), y0 + .5 * (.01 + .98 * Q)], -1)
        self.b.add(P, N, np.concatenate([np.clip(c, 0, 255), np.full(P.shape[:2] + (1,), float(ao))], -1).reshape(-1, 4), f, uv.reshape(-1, 2), mat)
        return ax, a0, b0

    def petals(self, at, face, size, count, color, cup=.35, tile="petal", width=.8, grid=(3, 2), turn=0.0):
        face = unit(face)
        a0 = unit(np.cross(face, [.3, .1, .95])); b0 = np.cross(face, a0)
        for k in range(count):
            a = turn + 2 * math.pi * k / count + self.rng.uniform(-.08, .08)
            d = a0 * math.cos(a) + b0 * math.sin(a)
            self.leaf(tile, np.asarray(at) + d * size * .06, d + face * cup, face, size, size * width, .35, .12, 0, np.asarray(color, float) / 128, grid, 250, soft=.2)


def bend(p0, d0, length, sag, n=7, sway=(0, 0, 0)):
    """Duong cong tu p0 theo huong d0, trong luong keo xuong dan."""
    d = unit(np.asarray(d0, float)); p = np.asarray(p0, float); out = [p]
    for k in range(n - 1):
        d = unit(d - UP * sag / (n - 1) + np.asarray(sway) / (n - 1))
        p = p + d * length / (n - 1)
        out.append(p)
    return np.array(out)


def along(pts, t):
    pts = np.asarray(pts)
    q = t * (len(pts) - 1); i = min(int(q), len(pts) - 2)
    return pts[i] + (pts[i + 1] - pts[i]) * (q - i), unit(pts[i + 1] - pts[i])


# ---------------------------------------------------------------- Khoai tay
def potato():
    g = Plant(101); R = g.rng
    green, dark = np.array([118., 146, 78]), np.array([112., 104, 82])

    def compound(p, d, size, tone, ao):
        """La kep long chim: la chet to dan ve ngon, xen giua la nhung la chet ti hon."""
        rachis = bend(p, d, size, R.uniform(.9, 1.5), 8)
        g.stem(rachis, .0024, .0011, green * R.uniform(.9, 1.1), 4, ao)
        pairs = 3 if size < .17 else 4
        for k in range(pairs):
            t = .30 + .56 * k / (pairs - 1)
            q, w = along(rachis, t)
            side = unit(np.cross(UP, w))
            up = unit(np.cross(w, side))
            l = size * (.20 + .13 * (k + 1) / pairs) * R.uniform(.9, 1.1)
            for s in (-1, 1):
                e = unit(side * s + w * R.uniform(.25, .5) + up * R.uniform(-.05, .30))
                foot = q + e * l * .10
                g.stem([q, foot], .0011, .0009, green, 3, ao)
                g.leaf("potato", foot, e, up, l, l * .62, R.uniform(.3, .8), R.uniform(.15, .45), .03, tone * R.uniform(.9, 1.1), (4, 2), ao)
                if k < pairs - 1:
                    q2, _ = along(rachis, t + .28 / pairs)
                    e2 = unit(side * s + up * .3 + w * .2)
                    g.leaf("potato", q2, e2, up, l * .22, l * .17, .3, .2, 0, tone, (1, 1), ao)
        q, w = along(rachis, 1.0)
        side = unit(np.cross(UP, w))
        g.leaf("potato", q, w, np.cross(w, side), size * .40, size * .27, .6, .3, .03, tone, (5, 4), ao)

    def flower(p, face, r):
        """Trang nam canh dinh nhau thanh hinh sao nhan nep, nam bao phan vang cam chum thanh hinh non, voi nhuy xanh tho ra."""
        face = unit(face); p = np.asarray(p)
        a0 = unit(np.cross(face, [.3, .1, .95])); b0 = np.cross(face, a0)
        nq, nt = 9, 60
        q = np.linspace(.06, 1, nq + 1); th = np.linspace(0, 2 * math.pi, nt + 1)
        Q, TH = np.meshgrid(q, th, indexing="ij")
        c5 = np.abs(np.cos(TH * 2.5))
        star = .70 + .30 * c5 ** 1.3
        rad = r * Q * (1 - Q ** 2.5 * (1 - star))
        fold = .075 * np.cos(TH * 5) * Q - .035 * np.exp(-((c5 - 1) / .03) ** 2) * Q + .012 * np.sin(TH * 23) * Q ** 3
        P = p + (a0 * np.cos(TH)[..., None] + b0 * np.sin(TH)[..., None]) * rad[..., None] + face * (r * (.22 * Q ** 1.5 - .20 * Q ** 6 + fold))[..., None]
        i = np.arange((nq + 1) * (nt + 1)).reshape(nq + 1, nt + 1)
        f = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N = unit(N.reshape(-1, 3)).reshape(P.shape)
        N = np.where((N @ face < 0)[..., None], -N, N)
        N = unit((N * .75 + face * .25 + UP * .15).reshape(-1, 3))
        rib = np.exp(-((c5 - 1) / .05) ** 2)[..., None]
        near = np.exp(-(Q / .30) ** 2)[..., None]
        c = np.array([238., 232, 244]) * (1 - .10 * rib) * (.90 + .10 * Q[..., None]) * (1 - near) + np.array([190., 204, 96]) * near
        uv = np.stack([.755 + .10 * (TH * 5 / 6.2832 % 1), .51 + .30 * Q], -1)
        g.b.add(P, N, np.concatenate([np.clip(c, 0, 255), np.full(c.shape[:2] + (1,), 250.)], -1).reshape(-1, 4), f, uv.reshape(-1, 2), "Crop")
        for k in range(5):
            a = 2 * math.pi * (k + .5) / 5
            o = a0 * math.cos(a) + b0 * math.sin(a)
            g.round(p + o * r * .115 + face * r * .02, face - o * .16, r * .46, lambda q: .13 * np.sin(np.pi * np.clip(q, 0, 1) ** .8) ** .5 * (1.15 - .55 * q), None,
                    lambda Q, TH: np.array([236., 164, 34]) * (1 - .22 * (np.cos(TH) > .8))[..., None] * (1 - .25 * smooth(.88, 1, Q))[..., None], 6, 6, 245, "Crop")
        g.stem([p, p + face * r * .54], r * .022, r * .018, (150, 176, 84), 4)
        g.round(p + face * r * .53, face, r * .07, lambda q: .5 * np.sin(np.pi * np.clip(q, 0, 1)) ** .5, None, (128, 158, 70), 4, 6, 245, "Crop")
        for k in range(5):
            a = 2 * math.pi * k / 5
            o = a0 * math.cos(a) + b0 * math.sin(a)
            g.leaf("sepal", p - face * r * .05, o + face * .12, face, r * .62, r * .30, .1, .15, 0, np.array([.95, 1.0, .9]), (3, 2), 235, soft=.1)

    for z in (-.50, -.02, .46):
        for sx in (-1, 1):
            x0, z0 = sx * .215 + R.uniform(-.02, .02), z + R.uniform(-.04, .04) + (.10 if sx > 0 else 0)
            g.b.root = np.array([x0, float(soil_y("potato", x0, z0)) - .02, z0])
            for k in range(R.randint(4, 5)):
                b0 = .03 + .025 * k + g.gr.uniform(0, .02)
                born = lambda t: b0 + .48 * t
                yaw = 2 * math.pi * (k + R.uniform(-.25, .25)) / 4.5
                foot = np.array([x0 + math.cos(yaw) * .035, 0, z0 + math.sin(yaw) * .035])
                foot[1] = float(soil_y("potato", foot[0], foot[2])) - .02
                out = np.array([math.cos(yaw), 0, math.sin(yaw)])
                h = R.uniform(.38, .54)
                st = bend(foot, UP + out * R.uniform(.28, .55), h, R.uniform(-.1, .35), 9, out * .12)
                g.stem(st, .0056, .0032, np.linspace(dark, green, 9) * R.uniform(.92, 1.08), 6, 210, axis=(born(0), born(1)))
                nodes = R.randint(8, 10)
                for j in range(nodes):
                    t = .16 + .84 * j / (nodes - 1)
                    p, w = along(st, t)
                    a = yaw + j * 2.399 + R.uniform(-.3, .3)
                    size = (.10 + .13 * math.sin(math.pi * min(1, .25 + t * .72))) * R.uniform(.88, 1.12)
                    if j == nodes - 1:
                        size *= .75
                    for _ in range(7):
                        e = np.array([math.cos(a), 0, math.sin(a)])
                        tip = p + e * size * .7
                        if g.room(tip, size * .42):
                            break
                        a += R.uniform(.4, 1.1)
                    g.at.append((*tip, size * .42))
                    tone = np.array([.86, .88, .80]) * R.uniform(.84, 1.10) * (1.0 + .16 * smooth(.7, 1, t))
                    if t < .3 and R.random() < .16:
                        tone = np.array([1.40, 1.08, .75]) * R.uniform(.8, 1)   # la goc gia, ngả vang
                    g.live(p, born(t) + .03, kind=GrowBuilder.OLD if tone[0] > tone[1] * 1.2 else GrowBuilder.LEAF)
                    compound(p, e * R.uniform(.8, 1.0) + UP * R.uniform(.45, .85), size, tone, 165 + 80 * t)
                if k % 2 == 0:    # chum hoa vuot len khoi la
                    p, w = along(st, 1.0)
                    top = bend(p, w + UP * .8, R.uniform(.09, .13), 0, 5)
                    g.stem(top, .0024, .0016, green, 4, axis=(.56, .61))
                    for m in range(R.randint(4, 6)):
                        a = 2 * math.pi * m / 5 + R.uniform(-.3, .3)
                        e = np.array([math.cos(a), R.uniform(.3, .9), math.sin(a)])
                        ped = bend(top[-1], e, R.uniform(.028, .045), R.uniform(.6, 1.3), 5)
                        g.unit(top[-1])
                        g.live(top[-1], .62, kind=GrowBuilder.FLOWER)
                        g.stem(ped, .0011, .0010, green, 7)
                        g.live(ped[-1], .665 + .005 * m, .84 + g.gr.uniform(0, .05), GrowBuilder.FLOWER)
                        face = unit(ped[-1] - ped[-2]) + UP * .15
                        if m < 4:
                            flower(ped[-1], face, R.uniform(.0135, .0165))
                        else:
                            g.round(ped[-1], face, .0105, lambda q: .36 * np.sin(np.pi * np.clip(q, 0, 1) ** .8) ** .6, None, (206, 208, 190), 7, 9, 240, "Crop")
                            for q5 in range(5):
                                o = np.array([math.cos(1.2566 * q5), .9, math.sin(1.2566 * q5)])
                                g.leaf("sepal", ped[-1], o, UP, .0085, .0042, .7, .3, 0, np.array([.95, 1, .9]), (3, 2), 235, soft=.1)
    return g.b


# ---------------------------------------------------------------- Dau tay
def strawberry():
    g = Plant(202); R = g.rng
    stalk = np.array([146., 150, 92]); red = np.array([158., 92, 74])
    kind = "strawberry"

    def tri(p, d, size, tone, ao):
        """Ba la chet chung mot cuong, gan lom sau, mep rang cua."""
        d = unit(d); side = unit(np.cross(UP, d)); up = unit(np.cross(d, side))
        for a in (0, 1.75, -1.75):
            e = unit(d * math.cos(a) + side * math.sin(a) + up * (.10 if a else .16))
            l = size * (1.0 if a == 0 else .93) * R.uniform(.95, 1.05)
            g.leaf("strawberry", p + e * size * .02, e, up, l, l * .90, R.uniform(.45, .95), R.uniform(.28, .55), .02, tone * R.uniform(.93, 1.07), (7, 6), ao)

    import build_crop_textures as tex
    spots_ = tex.seed_spots()

    def berry(p, hang, size, ripe):
        """Qua hinh non co vai. Moi hat (qua be) nam trong mot ho rieng cua vo qua: vi tri hat va ho lay chung tu seed_spots()."""
        lob = g.gr.uniform(0, 6.28), g.gr.uniform(.03, .07), g.gr.uniform(.88, 1.0)
        lumps = lambda Q, TH: (1 + lob[1] * np.sin(TH * 3 + lob[0]) * np.sin(np.pi * Q) + .035 * np.sin(TH * 2 + Q * 5 + lob[0])) * (1 - (1 - lob[2]) * np.cos(TH + lob[0]) ** 2)
        full, neck = np.array([184., 20, 18]), np.array([206., 92, 62])

        def tint(Q, TH):
            k = smooth(.0, .20, Q + .04 * np.sin(TH * 4 + lob[0]))[..., None]
            return full * k + neck * (1 - k)
        ax, a0, b0 = g.round(p, hang, size, tex.berry_profile, "berry", tint, 22, 30, 245, "Fruit", lumps)
        for v in (.25, .5, .72):
            g.fruit.append((np.asarray(p) + ax * size * v, size * (.45 if v < .6 else .33)))
        now = g.b.now
        g.b.now = (*now[:3], GrowBuilder.SEED)
        big = .00068 + size * .011                       # hat that dai khoang 1,3 mm, qua non hat van gan bang vay
        P, N, C, F = [], [], [], []
        for u, v in spots_:
            u2 = (u - .01) / .98 if u > .01 else 0; q = (v - .01) / .98
            if not .03 < q < .985:
                continue
            a = u2 * 2 * math.pi
            rr = float(tex.berry_profile(q) * lumps(np.float64(q), np.float64(a)))
            o = a0 * math.cos(a) + b0 * math.sin(a)
            e = .01
            slope = float(tex.berry_profile(min(1, q + e)) - tex.berry_profile(max(0, q - e))) / (2 * e)
            t = unit(ax + o * slope); n = unit(o - ax * slope); s_ = np.cross(n, t)
            at = np.asarray(p) + ax * (q * size) + o * (rr * size) - n * big * .30
            k = len(P)
            ring = [t * 1.0, t * .45 + s_ * .50, -t * .35 + s_ * .55, -t * .85, -t * .35 - s_ * .55, t * .45 - s_ * .50]     # giot nuoc, nhon ve ngon
            for w in ring:
                P.append(at + w * big); N.append(unit(w * .8 + n * .6)); C.append((172, 118, 44, 235))
            P.append(at + n * big * .62); N.append(n); C.append((222, 176, 84, 250))
            F += [(k + m, k + 6, k + (m + 1) % 6) for m in range(6)]
        F = np.array(F); P = np.array(P)
        if np.dot(np.cross(P[F[0, 1]] - P[F[0, 0]], P[F[0, 2]] - P[F[0, 0]]), N[6]) < 0:
            F = F[:, [0, 2, 1]]
        g.b.add(P, np.array(N), np.array(C, float), F, np.full((len(P), 2), .2), "Fruit")
        g.b.now = now
        for s in range(10):                               # nam la dai va nam la dai phu xen ke, xoe tren vai qua
            a = 2 * math.pi * s / 10 + lob[0]
            o = a0 * math.cos(a) + b0 * math.sin(a)
            l = size * (.40 if s % 2 == 0 else .33)
            g.leaf("sepal", np.asarray(p) + ax * size * .012, o - ax * g.gr.uniform(.05, .30), -ax, l, l * (.44 if s % 2 == 0 else .32), g.gr.uniform(-.5, .5), .18, .015,
                   np.array([.92, 1.0, .80]) * g.gr.uniform(.9, 1.08), (4, 2), 240, soft=.1)

    def flower(p, face, r):
        """Nam canh tron, khoang hai muoi nhi vang, giua la de hoa phong len phu day nhuy."""
        face = unit(face); p = np.asarray(p)
        a0 = unit(np.cross(face, [.3, .1, .95])); b0 = np.cross(face, a0)
        for k in range(5):
            a = 2 * math.pi * k / 5 + g.gr.uniform(-.06, .06)
            d = a0 * math.cos(a) + b0 * math.sin(a)
            g.leaf("petal", p + d * r * .10 + face * r * .012 * (k % 2), d + face * .16, face, r * .95, r * 1.12, g.gr.uniform(-.5, .1), -.10, .022, np.array([1.95, 1.95, 1.90]), (6, 6), 250, soft=.2)
            d2 = a0 * math.cos(a + .628) + b0 * math.sin(a + .628)
            g.leaf("sepal", p - face * r * .05, d2 + face * .1, face, r * .85, r * .34, .1, .15, 0, np.array([.92, 1, .8]), (3, 2), 235, soft=.1)
        g.round(p - face * r * .02, face, r * .30, lambda q: .78 * np.sqrt(np.clip(1 - (q * 1.0) ** 2, 0, 1)), None, (150, 160, 60), 6, 12, 240, "Crop")
        n = 48
        for s in range(n):                                # nhuy xep xoan tren de hoa
            z = 1 - (s + .5) / n; a = s * 2.39996
            o = a0 * math.cos(a) + b0 * math.sin(a)
            d = unit(o * math.sqrt(1 - z * z) + face * z)
            q = p + o * r * .234 * math.sqrt(1 - z * z) + face * r * (.28 * z - .02)
            g.stem([q, q + d * r * .075], r * .016, r * .011, (208, 200, 92), 3, 245)
        for s in range(21):
            a = 2 * math.pi * s / 21 + g.gr.uniform(-.08, .08)
            o = a0 * math.cos(a) + b0 * math.sin(a)
            q = p + o * r * .25 + face * r * .02
            e = q + (o * g.gr.uniform(.14, .26) + face * g.gr.uniform(.18, .30)) * r
            g.stem([q, e], r * .012, r * .009, (222, 222, 160), 3)
            g.round(e - face * r * .035, o * .4 + face, r * .085, lambda q: .34 * np.sin(np.pi * np.clip(q, 0, 1)) ** .5, None, (232, 178, 46), 4, 6, 250, "Crop")

    spots = [(sx * .21, z) for z in (-.56, -.12, .32, .70) for sx in (-1, 1)]
    for n, (x0, z0) in enumerate(spots):
        x0 += R.uniform(-.025, .025); z0 += R.uniform(-.03, .03) - (.06 if x0 > 0 else 0)
        base = np.array([x0, float(soil_y(kind, x0, z0)), z0])
        g.b.root = base
        g.live(base, -.3)
        g.stem([base - UP * .01, base + UP * .022], .013, .010, (112, 92, 66), 7, 180)
        for j in range(R.randint(15, 19)):
            young = j < 3
            a = j * 2.399 + R.uniform(-.25, .25)
            l = R.uniform(.07, .10) if young else R.uniform(.10, .175)
            lean = .35 if young else R.uniform(.55, 1.25)
            size = R.uniform(.034, .046) if young else R.uniform(.062, .082)
            for _ in range(8):
                e = np.array([math.cos(a), 0, math.sin(a)])
                st = bend(base + e * .008 + UP * .018, UP + e * lean, l, .55, 6)
                if g.room(st[-1] + e * size * .3, size * .80):
                    break
                a += R.uniform(.3, .9); l *= R.uniform(.9, 1.1)
            low = float(soil_y(kind, *(st[-1] + e * size)[[0, 2]])) + .035
            if st[-1][1] < low:
                st = st + UP * np.linspace(0, low - st[-1][1], 6)[:, None]
            g.at.append((*(st[-1] + e * size * .3), size * .80))
            # La gia moc truoc o vong ngoai, la non o giua ra sau cung
            g.live(base + UP * .018, (.42 + .05 * j if young else -.2 if j < 6 else .05 + .038 * (j - 6)) + g.gr.uniform(0, .02))
            g.stem(st, .0017, .0013, stalk * R.uniform(.9, 1.1), 8, 200)
            tone = np.array([1.0, 1.0, .95]) * R.uniform(.88, 1.12) * (1.18 if young else 1)
            if not young and R.random() < .04:
                tone = np.array([1.35, .95, .75]) * R.uniform(.7, .9)          # la gia do dan
                g.b.now = (*g.b.now[:3], GrowBuilder.OLD)
            tri(st[-1], e + UP * .12, size, tone, 235 if young else 215)
        out = np.array([math.copysign(1, x0), 0, 0])
        for j in range(3):                                      # chum hoa va qua, nga ra mep luong
            a = (0 if x0 > 0 else math.pi) + (j - 1) * .75 + R.uniform(-.2, .2)
            e = np.array([math.cos(a), 0, math.sin(a)])
            st = bend(base + e * .012 + UP * .02, UP * .9 + e * 1.0, R.uniform(.17, .22), 1.0, 8)
            b0 = (.38, .56, .43)[j] + g.gr.uniform(0, .04)
            g.stem(st, .0015, .0011, stalk, 8, axis=(b0, b0 + .08))
            for m in range(3 if j != 1 else 2):
                t = .62 + .19 * m
                p, w = along(st, min(1, t))
                s = unit(np.cross(UP, w)) * (1 if m % 2 else -1)
                ped = bend(p, w * .6 + s * .7 + UP * (.6 if j == 1 else .1), R.uniform(.030, .045), .3 if j == 1 else 2.6, 6)
                tip = ped[-1]
                g.unit(p)
                if j == 1:
                    g.live(p, b0 + .12, kind=GrowBuilder.FLOWER)
                    g.stem(ped, .0010, .0009, stalk, 7)
                    g.live(tip, b0 + .165 + .02 * m, kind=GrowBuilder.FLOWER)
                    flower(tip, UP * .8 + e * .5, R.uniform(.0125, .0150))
                else:
                    ripe = [.95, .9, .5, .1][min(3, m + (R.random() < .35))]
                    size = {0: R.uniform(.028, .036), 1: .024, 2: .017}[0 if ripe > .7 else 1 if ripe > .3 else 2]
                    over = float(soil_y(kind, tip[0], tip[2])) + size + .004 - tip[1]
                    if over > 0:
                        ped = ped + UP * np.linspace(0, over, 6)[:, None]; tip = ped[-1]
                    late = 0 if ripe > .7 else .15 if ripe > .3 else .25
                    g.live(p, b0 + .10, kind=GrowBuilder.FLOWER)
                    g.stem(ped, .0010, .0009, stalk, 7)
                    g.live(tip, b0 + .145, b0 + .25 + late, GrowBuilder.FLOWER)
                    back = unit(ped[-1] - ped[-2])          # cuong ru xuong: hoa ngoanh ra ngoai, cuong luon o sau lung hoa
                    g.extra(lambda: flower(tip, back * .5 + e + UP * .25, .0135))
                    g.live(tip, b0 + .19 + late, kind=GrowBuilder.BERRY)
                    berry(tip, unit(ped[-1] - ped[-2]) * .4 - UP, size, ripe)
    # Nga bo: than do nau bo sat dat, giua va ngon co cay con ba la
    for n, (sx, z0, dz) in enumerate(((-1, -.12, .22), (1, .30, -.20), (1, -.56, .24), (-1, .66, -.18))):
        z = np.linspace(0, 1, 16)
        px = sx * (.21 - .21 * z * (.9 + .1 * np.sin(z * 9))) + .010 * np.sin(z * 11 + n)
        pz = z0 + dz * z + .012 * np.sin(z * 8 + n)
        y = soil_y(kind, px, pz) + .0028 + .012 * np.sin(np.pi * z) ** 2
        y[0] += .02
        st = np.stack([px, y, pz], 1)
        g.b.root = st[0]
        g.stem(st, .0016, .0014, red * R.uniform(.9, 1.1), 5, 225, axis=(.58, .76))
        p = st[-1]
        g.b.root = p
        g.unit(None)
        g.live(p, .78, kind=GrowBuilder.FLOWER)
        g.stem([p - UP * .004, p + UP * .010], .0045, .0035, red * .8, 6)
        for j in range(3):
            a = 2.1 * j + n
            e = np.array([math.cos(a), 0, math.sin(a)])
            s2 = bend(p + UP * .008, UP + e * .7, R.uniform(.025, .045), .5, 5)
            g.live(p + UP * .008, .80 + .03 * j)
            g.stem(s2, .0010, .0008, stalk, 4)
            tri(s2[-1], e + UP * .25, R.uniform(.018, .026), np.array([1.2, 1.2, 1.0]), 240)
    # Rom lot duoi goc cho qua khoi cham dat
    g.still()
    nr = random.Random(5); g.b.is_straw = True
    for _ in range(900):
        x, z = nr.uniform(-IN_X + .02, IN_X - .02), nr.uniform(-.74, .74)
        if any((x - a) ** 2 + (z - c) ** 2 < .0009 for a, c in spots):
            continue
        a, l = nr.uniform(0, math.pi), nr.uniform(.04, .13)
        t = np.linspace(-.5, .5, 4)
        px, pz = np.clip(x + math.cos(a) * l * t, -IN_X + .01, IN_X - .01), z + math.sin(a) * l * t
        y = soil_y(kind, px, pz) + .003 + nr.uniform(0, .007) + nr.uniform(-.004, .006) * t
        g.stem(np.stack([px, y, pz], 1), .0014, .0011, np.array([206., 178, 118]) * nr.uniform(.68, 1.08), 3, nr.randint(150, 235))
    return g.b


# ---------------------------------------------------------------- Ly chua den
def currant():
    g = Plant(303); R = g.rng
    bark, shoot, green = np.array([116., 98, 80]), np.array([150., 126, 90]), np.array([128., 146, 84])

    def leaf(p, e, size, t, ao):
        pet = bend(p, e, size * R.uniform(.50, .72), R.uniform(.3, .8), 5)
        w = unit(pet[-1] - pet[-2])
        d = unit(np.array([w[0], 0, w[2]]) + UP * R.uniform(-.55, .05))
        side = unit(np.cross(UP, d)); up = np.cross(d, side)
        up = unit(up + side * R.uniform(-.25, .25))
        g.stem(pet, .0011, .0009, green, 4, ao)
        tone = np.array([1.0, 1.0, .95]) * R.uniform(.85, 1.12) * (1 + .18 * t)
        if R.random() < .05:
            tone = np.array([1.35, 1.1, .75])
            g.b.now = (*g.b.now[:3], GrowBuilder.OLD)
        g.leaf("currant", pet[-1], d, up, size * 1.2, size * 1.2, R.uniform(.25, .7), R.uniform(.12, .35), .02, tone, (5, 6), ao, start=.20)

    def raceme(p, e, b0):
        g.unit(p)
        g.live(p, b0, kind=GrowBuilder.FLOWER)
        st = bend(p, e + UP * .1, R.uniform(.045, .075), 2.8, 8)
        g.stem(st, .0010, .0007, green, 6)
        n = R.randint(5, 8)
        for k in range(n):
            t = .25 + .75 * k / (n - 1)
            q, w = along(st, t)
            a = k * 2.4
            o = unit(np.cross(w, [math.cos(a), .2, math.sin(a)]))
            size = .0056 * (1.12 - .40 * t) * R.uniform(.92, 1.08)
            c = q + o * (size + .0032)
            g.live(p, b0, kind=GrowBuilder.FLOWER)
            g.stem([q, c], .0005, .0005, green, 3)
            late = t + R.uniform(-.1, .1)
            # Hoa la nhung chuong nho mau hong xanh, tan di thi qua lon len. Qua gan goc chum chin truoc.
            g.live(q + o * .0030, b0 + .045 + .01 * t, b0 + .17 + .03 * t, GrowBuilder.FLOWER)
            g.round(q + o * .0028, o, .0052, lambda x: .10 + .30 * np.sin(np.pi * np.clip(x, 0, 1) * .52) ** .8, None, (158, 158, 108), 5, 9, 240, "Crop")
            u1 = unit(np.cross(o, [.3, .2, .9])); u2 = np.cross(o, u1)
            for m5 in range(5):          # nam la dai mau hong xanh uon nguoc ra sau, nam canh con nho xiu o trong
                a5 = 2 * math.pi * m5 / 5
                d5 = u1 * math.cos(a5) + u2 * math.sin(a5)
                g.leaf("petal", q + o * .0074 + d5 * .0016, d5 * .8 + o * .6, o, .0040, .0032, 1.7, .1, 0, np.array([1.28, .98, .84]), (4, 2), 245, soft=.1)
                d6 = u1 * math.cos(a5 + .63) + u2 * math.sin(a5 + .63)
                g.leaf("petal", q + o * .0072 + d6 * .0010, d6 * .25 + o, o, .0018, .0013, .1, .1, 0, np.array([1.75, 1.72, 1.5]), (1, 1), 245, soft=.1)
            col = (24, 18, 30)
            g.live(q + o * .0032, b0 + .115 + .02 * t + (.05 if late > .85 else 0) + (.06 if late > .96 else 0), kind=GrowBuilder.CURRANT)
            g.round(c - o * size * .55 + UP * size * .82, o * .55 - UP * .82, size * 2, lambda x: np.sqrt(np.clip(x * (1 - x), 0, 1)) * .98, "currant", col, 10, 14, 245)
            tail = c + unit(o * .55 - UP * .82) * size * .97
            g.fruit.append((c, size + .0015))
            # Dai kho con dinh o day qua
            w5 = unit(o * .55 - UP * .82)
            g.stem([tail - w5 * .0004, tail + w5 * .0016], .0011, .0008, (84, 62, 46), 5)
            v1 = unit(np.cross(w5, [.3, .2, .9])); v2 = np.cross(w5, v1)
            for m5 in range(4):
                a5 = math.pi * .5 * m5 + k
                g.leaf("petal", tail + w5 * .0012, w5 + (v1 * math.cos(a5) + v2 * math.sin(a5)) * .38, v1, .0034, .0015, .4, .3, .06, np.array([.66, .50, .38]), (2, 1), 225, soft=.1)

    for cx, cz in CURRANTS:
        y0 = float(soil_y("currant", cx, cz))
        canes = 14
        g.b.root = np.array([cx, y0, cz])
        order = list(range(canes)); g.gr.shuffle(order)

        def cutting():
            """Doan canh giam: cam nghieng mot chut, chua lai hai mat choi tren mat dat."""
            top = np.array([cx + .012, y0 + .150, cz + .006])
            g.still()
            low = np.array([cx, y0 - .08, cz])
            t = np.linspace(0, 1, 14)[:, None]
            g.stem(low + (top - low) * t + np.array([.0009, 0, .0005]) * np.sin(t * 9), .0052, .0050, bark, 11, 225, "BarkTwig", flat=True)
            # Vet cat xeo: go non trang vang, loi nau, vien vo xanh
            w = unit(top - low); e1 = unit(np.cross(w, [0, 0, 1.0])); e2 = np.cross(w, e1)
            for rr, col, up in ((.0051, (120, 128, 74), .0001), (.0043, (214, 200, 152), .0003), (.0011, (150, 116, 76), .0005)):
                a = np.linspace(0, 2 * math.pi, 15)[:-1]
                ring = top + w * up + e1 * (np.cos(a) * rr)[:, None] + e2 * (np.sin(a) * rr)[:, None] + w * (np.cos(a) * rr * .12)[:, None]
                f = [(0, m, m + 1) for m in range(1, 13)]
                if np.dot(np.cross(ring[1] - ring[0], ring[2] - ring[0]), w) < 0:
                    f = [(x, z, y) for x, y, z in f]
                g.b.add(ring, w, (*col, 240), f, np.full((14, 2), FIBRE), "Crop")
            for j, (q, big) in enumerate(((.148, .034), (.118, .044), (.085, .038))):
                p = np.array([cx + .011 * q / .15, y0 + q, cz + .005 * q / .15])
                g.b.root = p
                a = 2.4 * j + cz
                g.live(p, -.01 + .035 * j, .42 + .04 * j)
                leaf(p, np.array([math.cos(a), .8, math.sin(a)]), big, 1.0, 235)
            g.b.root = np.array([cx, y0, cz])
        g.extra(cutting)
        for k in range(canes):
            yaw = 2 * math.pi * (k + R.uniform(-.3, .3)) / canes
            out = np.array([math.cos(yaw) * .85, 0, math.sin(yaw)])
            old = k % 3 != 0
            b0 = .05 + .38 * order[k] / (canes - 1)
            h = R.uniform(.62, .86) if old else R.uniform(.50, .74)
            foot = np.array([cx, y0 - .03, cz]) + out * R.uniform(.02, .055)
            st = bend(foot, UP + out * R.uniform(.12, .55), h, R.uniform(.0, .35), 11, out * .10)
            st[:, 0] = np.clip(st[:, 0], -.52, .52)
            g.stem(st, .0072 if old else .0052, .0024, np.linspace(bark if old else shoot, shoot, 11), 7, 215, "BarkTwig", axis=(b0, b0 + .30))
            twigs = [(st, 1.0, .34, b0, .30)]

            def low_leaves():        # la dau tien o doan goc, rung di khi canh da gia
                for j in range(5):
                    t = .07 + .055 * j
                    p, _ = along(st, t)
                    a = j * 2.399 + yaw + 1
                    g.live(p, b0 + .30 * t + .008, b0 + .30 * t + .24 + .02 * j)
                    leaf(p, np.array([math.cos(a), .7, math.sin(a)]), .036 + .003 * j, .8, 215)
            g.extra(low_leaves)
            if old:
                for j in range(R.randint(3, 4)):
                    p, w = along(st, .38 + .15 * j)
                    a = yaw + j * 2.4 + R.uniform(-.4, .4)
                    e = np.array([math.cos(a), R.uniform(.7, 1.2), math.sin(a)])
                    tw = bend(p, e, R.uniform(.12, .22), .2, 6)
                    g.stem(tw, .0030, .0018, shoot, 5, 220, "BarkTwig", axis=(b0 + .30 * (.38 + .15 * j) + .07, b0 + .30 * (.38 + .15 * j) + .19))
                    twigs.append((tw, .8, .12, b0 + .30 * (.38 + .15 * j) + .07, .12))
            for tw, big, start, tb, tl in twigs:
                length = np.linalg.norm(np.diff(tw, axis=0), axis=1).sum()
                n = max(4, int((1 - start) * length / .030))
                for j in range(n):
                    t = start + (1 - start) * (j + .5) / n
                    p, w = along(tw, t)
                    size = R.uniform(.054, .076) * big * (1 - .30 * smooth(.75, 1, t))
                    a = j * 2.399 + yaw
                    for _ in range(9):
                        e = np.array([math.cos(a), R.uniform(.05, .7), math.sin(a)])
                        c = p + unit(e) * size * 1.1
                        if g.room(c, size * .80) and abs(c[0]) < .66:
                            break
                        a += R.uniform(.5, 1.2)
                    else:
                        continue
                    g.at.append((*c, size * .80))
                    lb = tb + tl * t + .010
                    g.live(p, lb)
                    leaf(p, e, size, t, 150 + 95 * smooth(.45, 1.0, (p[1] - y0) / .8 * .6 + np.linalg.norm((p - [cx, 0, cz])[[0, 2]]) * 1.6))
                    if old and .15 < t < .85 and R.random() < .34 and p[1] > y0 + .16:
                        b2 = a + math.pi * R.uniform(.7, 1.3)
                        raceme(p, np.array([math.cos(b2), .1, math.sin(b2)]), max(.60 + g.gr.uniform(0, .10), lb + .10))
    return g.b


# ---------------------------------------------------------------- Dau Ha Lan
def pea():
    g = Plant(404); R = g.rng
    green, pale = np.array([140., 168, 112]), np.array([158., 184, 126])
    # Hang canh bach duong cam xuong dat cho dau leo
    sticks = []
    for k in range(13):
        z = -.70 + 1.40 * k / 12 + R.uniform(-.02, .02)
        x = R.uniform(-.025, .025)
        foot = np.array([x, SOIL - .10, z])
        st = bend(foot, UP + np.array([R.uniform(-.06, .06), 0, R.uniform(-.10, .10)]), R.uniform(1.22, 1.42), 0, 12, (R.uniform(-.1, .1), 0, R.uniform(-.1, .1)))
        g.stem(st, .0068, .0022, np.array([128., 104, 82]) * R.uniform(.85, 1.1), 7, 225, "BarkTwig")
        sticks.append(st)
        for j in range(7):
            p, w = along(st, .26 + .10 * j)
            a = (0 if j % 2 else math.pi) + math.pi / 2 + R.uniform(-.55, .55)
            e = np.array([math.cos(a) * .8, R.uniform(.9, 1.5), math.sin(a)])
            tw = bend(p, e, R.uniform(.14, .26), -.2, 6)
            g.stem(tw, .0028, .0009, np.array([124., 92, 72]) * R.uniform(.85, 1.1), 4, 225, "BarkTwig")
            sticks.append(tw)

    def tendril(p, d, size):
        """Tua cuon: ngon la bien thanh soi, cuon lo xo o dau."""
        q = np.linspace(0, 1, 22)
        side = unit(np.cross(d, [.2, 1, .1])); up = np.cross(side, d)
        a = 15 * np.clip(q - .45, 0, 1) ** 1.2
        r = size * .11 * smooth(.45, .75, q) * (1.15 - q * .6)
        pts = np.asarray(p) + d * (size * (q * .9 - .10 * smooth(.6, 1, q)))[:, None] + side * (np.sin(a) * r)[:, None] + up * ((1 - np.cos(a)) * r + .10 * size * q ** 2)[:, None]
        g.b.limp = True; g.stem(pts, .0008, .0004, pale, 3); g.b.limp = False

    def pod(p, size, fat):
        """Qua dau treo, thanh qua nhu theo tung hat ben trong."""
        n, m = 30, 17
        q = np.linspace(0, 1, n); th = np.linspace(0, 2 * math.pi, m)
        Q, TH = np.meshgrid(q, th, indexing="ij")
        a = R.uniform(0, 6.28)
        o, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        w = np.minimum(smooth(-.02, .13, Q), 1 - smooth(.80, 1.0, Q) ** 1.2 * .97) * .088 * size
        grain = np.exp(-(((Q * 7.6 - .6) % 1 - .5) / .30) ** 2) * smooth(.08, .16, Q) * smooth(.93, .84, Q)
        thick = w * (.26 + .34 * fat + .34 * fat * grain)
        line = lambda Q: (.10 * np.sin(np.pi * Q) - .13 * np.clip(Q - .86, 0, 1) ** 1.0 * 1.2) * size     # song lung cong, mo nhon hoi venh
        c = np.asarray(p) - UP * (Q * size)[..., None] + o * line(Q)[..., None]
        cs, sn = np.cos(TH), np.sin(TH)
        ridge = 1 + .07 * np.exp(-((np.abs(cs) - 1) / .02) ** 2)
        P = c + o * (np.sign(cs) * np.abs(cs) ** .85 * w * ridge)[..., None] + s * (np.sign(sn) * np.abs(sn) ** .9 * thick)[..., None]
        dq, dt = np.gradient(P, axis=0), np.gradient(P, axis=1); dt[:, 0] = dt[:, -1] = P[:, 1] - P[:, -2]
        N = unit(np.cross(dt, dq).reshape(-1, 3)); N = np.where(((N * (P - c).reshape(-1, 3)).sum(1) < 0)[:, None], -N, N)
        i = np.arange(n * m).reshape(n, m)
        f = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        seam = np.exp(-((np.abs(cs) - 1) / .03) ** 2)[..., None]
        col = np.array([122., 162, 74]) * R.uniform(.92, 1.1) * (1 + .15 * seam) * (.93 + .12 * grain * np.abs(sn))[..., None]
        x0, y0 = SKIN["pod"]
        uv = np.stack([x0 + .5 * (.01 + .98 * TH / 6.2832 * .5), y0 + .5 * (.01 + .98 * Q)], -1)
        g.b.add(P, N, np.concatenate([np.clip(col, 0, 255), np.full((n, m, 1), 240.)], -1).reshape(-1, 4), f, uv.reshape(-1, 2), "Fruit")
        for v in np.linspace(.1, .9, 9):
            g.fruit.append((np.asarray(p) - UP * v * size + o * .10 * size * math.sin(math.pi * v), size * .07))
        tip = P[-1].mean(0)                              # voi nhuy kho con dinh o mo qua
        g.stem([tip + UP * .0006, tip - UP * .0022 - o * .0010, tip - UP * .0036 - o * .0028], .00050, .00028, (142, 116, 72), 4)
        g.round(np.asarray(p) + UP * .0022, -UP, .0052, lambda x: .28 + .22 * x, None, (138, 166, 96), 4, 9, 240, "Crop")
        for k in range(5):
            b2 = 2 * math.pi * k / 5
            e = np.array([math.cos(b2), -1.0, math.sin(b2)])
            g.leaf("sepal", np.asarray(p) - UP * .0022 + e * [.0018, 0, .0018], e, UP, .0115, .0060, -.5, .25, 0, np.array([1.15, 1.18, 1.35]), (3, 2), 240, soft=.1)

    def flower(p, face, size):
        """Hoa canh buom trang: mot canh co rong dung sau, hai canh ben om canh long."""
        face = unit(face); side = unit(np.cross(UP, face)); up = np.cross(face, side)
        white = np.array([246., 246, 236]) / 128
        g.leaf("petal", p, up + face * .10, face, size, size * 1.25, -.55, -.35, .03, white, (8, 8), 250, soft=.15)
        for s in (-1, 1):
            g.leaf("petal", p + side * s * size * .07, face + up * .32 + side * s * .22, side * s, size * .66, size * .50, .5, .15, 0, white * .97, (5, 4), 250, soft=.15)
        g.leaf("petal", p, face + up * .05, side, size * .52, size * .30, .0, .1, 0, np.array([1.72, 1.85, 1.45]), (2, 2), 250, soft=.15)
        for k in range(5):
            b2 = 2 * math.pi * k / 5
            g.leaf("sepal", p - face * size * .10, face * .9 + (side * math.cos(b2) + up * math.sin(b2)) * .6, -(side * math.cos(b2) + up * math.sin(b2)), size * .50, size * .24, .2, .3, 0, np.array([1.15, 1.18, 1.35]), (3, 2), 245, soft=.1)
        g.round(p - face * size * .16, face, size * .22, lambda x: .12 + .42 * np.sin(np.pi * np.clip(x, 0, 1) * .55), None, (138, 166, 96), 5, 9, 240, "Crop")

    from scipy.spatial import cKDTree
    wood = cKDTree(np.concatenate([np.stack([along(s, t)[0] for t in np.linspace(0, 1, 24)]) for s in sticks]))
    for row in (-1, 1):
        for k in range(12):
            z0 = -.68 + 1.36 * k / 11 + R.uniform(-.02, .02)
            x0 = row * (.095 + R.uniform(-.012, .012))
            h = R.uniform(.88, 1.14)
            n = R.randint(16, 18)
            t = np.linspace(0, 1, n * 3)
            first = R.uniform(.02, .10)
            nodes = first + (1 - first) * np.cumsum([0] + [R.uniform(.7, 1.3) for _ in range(n - 1)]) / (n - 1) / 1.02
            nodes = np.clip(nodes / max(1, nodes[-1]), 0, 1)
            px = x0 * (1 - .42 * smooth(.05, .5, t)) + row * .016 * np.sin(t * 7 + k)
            pz = z0 + .035 * np.sin(t * 5 + k * 1.7)
            zig = np.where(np.arange(n * 3) // 3 % 2 == 0, 1, -1) * .0045
            y0 = float(soil_y("pea", x0, z0))
            st = np.stack([px, y0 - .03 + (h + .02) * t, pz + zig], 1)
            g.b.root = np.array([x0, y0 - .01, z0])
            b0 = .02 + g.gr.uniform(0, .05)
            g.stem(st, .0024, .0016, green * R.uniform(.93, 1.07), 5, 225, axis=(b0, b0 + .60))
            for j in range(n):
                u = float(nodes[j])
                p = along(st, u)[0]
                nb = b0 + .60 * u
                g.live(p, nb + .015)
                a = (0 if j % 2 else math.pi) + math.pi / 2 + (row > 0) * 0 + R.uniform(-.35, .35)
                e = np.array([row * abs(math.cos(a)) * .9 + row * R.uniform(.15, .75), 0, math.sin(a)])
                e = unit(e)
                big = (.55 + .45 * math.sin(math.pi * min(1, .22 + u * .72))) * R.uniform(.9, 1.08)
                tone = np.array([1.0, 1.0, 1.0]) * R.uniform(.90, 1.10) * (1 + .14 * smooth(.75, 1, u))
                tone = tone * [.88, .90, .80]
                if u < .13 and R.random() < .45:
                    tone = np.array([1.35, 1.02, .75]) * R.uniform(.75, 1)
                    g.b.now = (*g.b.now[:3], GrowBuilder.OLD)
                ao = 190 + 55 * u
                side = np.cross(UP, e)
                for s in (-1, 1):      # la kem to om quanh than
                    g.leaf("stipule", p, e * .65 + side * s * .75 + UP * .35, UP + e * -.2, R.uniform(.055, .066) * big, .040 * big, .45, .30, .02, tone, (3, 2), ao, mirror=s < 0)
                leafstalk = bend(p, e + UP * R.uniform(.15, 1.1), .095 * big + .02, R.uniform(.5, 1.6), 7)
                g.stem(leafstalk, .0013, .0008, pale, 4, ao)
                for q in (.42, .80):
                    c, w = along(leafstalk, q)
                    sd = unit(np.cross(UP, w)); up = np.cross(w, sd)
                    for s in (-1, 1):
                        d = unit(sd * s + w * .35 + up * R.uniform(-.35, .45))
                        l = .052 * big * R.uniform(.92, 1.08)
                        g.leaf("pea", c + d * .002, d, up, l, l * .58, R.uniform(.2, .6), R.uniform(.15, .4), .02, tone * R.uniform(.95, 1.05), (3, 2), ao)
                w = unit(leafstalk[-1] - leafstalk[-2])
                if u > .15:
                    tendril(leafstalk[-1], w, .075 * big)
                    if j % 2:
                        tendril(along(leafstalk, .95)[0], unit(w + np.cross(UP, w) * .8 + UP * .2), .055 * big)
                if .30 < u < .97 and (j + k) % 2 == 0:
                    b2 = unit(e * .8 + side * R.choice([-1, 1]) * .9 + UP * .5)
                    if u > .68:        # tren cao con hoa
                        ped = bend(p, b2, R.uniform(.045, .07), .2, 5)
                        g.unit(p)
                        g.live(p, nb + .08, kind=GrowBuilder.FLOWER)
                        g.stem(ped, .0012, .0009, pale, 7)
                        turns = u < .80              # hoa thap hon thi kip ket qua, hoa tren ngon con no
                        g.live(ped[-1], nb + .125, nb + .26 if turns else 9, GrowBuilder.FLOWER)
                        flower(ped[-1], b2 * [1, 0, 1] + UP * .1, R.uniform(.019, .023))
                        if turns:
                            g.live(ped[-1], nb + .20, kind=GrowBuilder.POD)
                            g.extra(lambda: pod(ped[-1], .062, .3))
                    else:              # duoi thap da ket qua, qua duoi cung to va cang nhat
                        ped = bend(p, b2, R.uniform(.035, .05), 1.6, 6)
                        g.unit(p)
                        g.live(p, nb + .08, kind=GrowBuilder.FLOWER)
                        g.stem(ped, .0013, .0011, pale, 7)
                        g.live(ped[-1], nb + .125, nb + .26, GrowBuilder.FLOWER)
                        g.extra(lambda: flower(ped[-1], b2 * [1, 0, 1] + UP * .1, .021))
                        g.live(ped[-1], nb + .20, kind=GrowBuilder.POD)
                        pod(ped[-1], R.uniform(.058, .074) * (1.08 - .5 * max(0, u - .45)), float(np.clip(1.15 - u * 1.3, .15, .85)))
    return g.b


def outside_logs(b, kind):
    """La, qua khong dam vao go khung luong; khong nhanh nao vuot xuong duoi mat dat."""
    solids.LOGS.clear(); solids.STONES.clear(); solids.TRUNKS.clear()
    s = PLOTS[kind][1]
    x, z = HALF_X - LOG_R, HALF_Z - LOG_R
    for y in (.058, .168):
        for q in (-1, 1):
            solids.LOGS.append((np.array([q * x, y, -HALF_Z - .07 - s * PLOT_Z]), np.array([q * x, y, HALF_Z + .06 - s * PLOT_Z]), LOG_R * 1.05, LOG_R * 1.05))
            solids.LOGS.append((np.array([-HALF_X - .06, y + .055, q * z - s * PLOT_Z]), np.array([HALF_X + .07, y + .055, q * z - s * PLOT_Z]), LOG_R * 1.05, LOG_R * 1.05))
    logs = [(a, c, r * 1.0) for a, c, r, _ in solids.LOGS]
    import cv2, untangle
    alpha = cv2.imread(os.path.join(TEXTURES, "T_FoliageCrops.png"), -1)[..., 3]
    b = untangle.untangle(b, lambda x, z: soil_y(kind, x, z), logs, kind, alpha=alpha, near=.022 if kind == "strawberry" else .013)
    return b


def number(kind, G2, order=None):
    """Danh so tung cho trong: cong 100 * so thu tu vao G2.w. Coc, rom luon co mat thi mang so 99. Tra ve (G2 moi, tam tung cho)."""
    G2 = G2.copy(); w = G2[:, 3] % 100
    G2[:, 3] = w; still = (np.floor(w * .1 + .001) == GrowBuilder.STATIC)
    keys, first, back = np.unique(np.round(G2[:, :3], 4), axis=0, return_index=True, return_inverse=True)
    back = back.ravel(); idx = np.zeros(len(keys), int); spots = {}
    if kind == "strawberry":            # cay con o dau ngo thuoc ve cay me: goc cua no ghi ngay sau goc cua ngo
        mothers = []
        seen = sorted((f, k) for k, f in enumerate(first) if not still[np.nonzero(back == k)[0]].all())
        last = 0
        for f, k in seen:
            x, _, z = keys[k]
            if abs(x) < .09:
                idx[k] = last; continue
            near = [m for m, (a, c) in enumerate(mothers) if math.hypot(a - x, c - z) < .13]
            if not near:
                mothers.append((x, z)); near = [len(mothers) - 1]; spots[near[0]] = keys[k]
            idx[k] = last = near[0]
    else:
        live = [k for k in range(len(keys)) if not still[back == k].all()]
        if kind == "currant":
            group = lambda x, z: int(z > 0)
        elif kind == "pea":
            group = lambda x, z: int(x > 0) * 3 + min(2, max(0, int((z + .72) / .48)))
        else:
            rows = sorted(live, key=lambda k: (keys[k][0] > 0, keys[k][2]))
            group = lambda x, z: min(range(len(rows)), key=lambda i: math.hypot(keys[rows[i]][0] - x, keys[rows[i]][2] - z))
        for k in live:
            idx[k] = group(keys[k][0], keys[k][2]); spots.setdefault(idx[k], []).append(keys[k])
        spots = {i: (np.mean(v, 0) if kind != "currant" else min(v, key=lambda q: q[1])) for i, v in spots.items()}
    n = idx[back]
    if kind == "currant":               # canh giam dung yen nhung chi co khi da cam xuong
        z = np.array([c[1] for c in CURRANTS])
        n = np.where(still, order, n) if order is not None else n
    else:
        n = np.where(still, 99, n)
    G2[:, 3] = w + 100 * n
    return G2, [spots[i] for i in sorted(spots)]


def finish(path, kind):
    """Danh so cac cho trong ngay tren file da ghi, in ra bang toa do cho GardenBeds.cs."""
    d = bytearray(open(path, "rb").read()); v, nv, ns = struct.unpack("<iii", d[4:16]); o = 16
    for _ in range(ns):
        o += 8 + struct.unpack("<i", d[o:o + 4])[0]
    P = np.frombuffer(bytes(d[o:o + nv * 12]), "<f4").reshape(-1, 3)
    at = o + nv * (12 + 12 + 4 + 8 + 16)
    G2 = np.frombuffer(bytes(d[at:at + nv * 16]), "<f4").reshape(-1, 4).astype(float)
    near = np.argmin([np.hypot(P[:, 0] - a, P[:, 2] - c) for a, c in CURRANTS], 0)
    G2, spots = number(kind, G2, near)
    if kind == "strawberry":            # rom sat goc chi phu len sau khi cay da xuong dat
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        F = np.frombuffer(bytes(d[at + nv * 16:]), "<i4").reshape(-1, 3)
        _, part = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(nv, nv)), directed=False)
        straw = G2[:, 3] > 9000; best = np.full(part.max() + 1, 9.0); whose = np.zeros(part.max() + 1, int)
        for i, (x, _, z) in enumerate(spots):
            r = np.full(part.max() + 1, 9.0); np.minimum.at(r, part, np.hypot(P[:, 0] - x, P[:, 2] - z))
            whose = np.where(r < best, i, whose); best = np.minimum(best, r)
        k = straw & (best[part] < .115)
        G2[k, 3] = G2[k, 3] % 100 + 100 * whose[part[k]]; G2[k, :3] = np.array(spots)[whose[part[k]]]
    if kind == "pea":
        w = G2[:, 3] % 100; live = (np.floor(w * .1 + .001) != GrowBuilder.STATIC)
        keys = np.unique(np.round(np.c_[np.floor(G2[live, 3] * .01 + 1e-4), G2[live, 2], G2[live, 0]], 3), axis=0)
        print("SEEDS", ", ".join("{ " + ", ".join("%.3ff, %.3ff" % (x, z) for q, z, x in keys if q == i) + " }" for i in range(6)))
    d[at:at + nv * 16] = G2.astype("<f4").tobytes(); open(path, "wb").write(d)
    print("SPOTS", kind, ", ".join("{ %.3ff, %.3ff, %.3ff }" % (x, float(soil_y(kind, x, z)), z) for x, _, z in spots))


def main():
    global TEXTURES
    args = sys.argv[sys.argv.index("--") + 1:]
    out, TEXTURES = args[0], args[1]
    only = args[2:]
    for n in BEDS if not only else ():
        b = bed(n)
        b.write(os.path.join(out, "garden_bed_%s.lmesh" % n.lower()))
        b.ground.write(os.path.join(out, "garden_soil_%s.lmesh" % n.lower()))
    for kind, build in (("potato", potato), ("strawberry", strawberry), ("currant", currant), ("pea", pea)):
        if only and kind not in only:
            continue
        path = os.path.join(out, "crop_%s.lmesh" % kind)
        outside_logs(build(), kind).write(path)
        finish(path, kind)
    for k, (q, s) in PLOTS.items():
        print(k, BEDS[q][0], BEDS[q][1] + s * PLOT_Z)
    print("LUCENT_GARDEN_OK")


if __name__ == "__main__":
    main()
