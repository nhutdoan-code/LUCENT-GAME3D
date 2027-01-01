"""Ban go dai tren hien va giong cay: khay cay con dau tay, khoai giong nhu mam, canh giam ly chua den, hat dau Ha Lan.
Chay: python3 build_table.py -- <thu muc .lmesh> <thu muc anh>. Phai chay sau build_garden.py (cay con lay tu chinh crop_*.lmesh luc 0 ngay tuoi).
Goc ban o san hien, giua ban; +Z la phia lan can."""
import math, os, random, struct, sys
import numpy as np
import build_environment as env
import build_garden as G

UP = np.array([0, 1.0, 0])
TOP = .780                       # mat ban
HX, HZ = .71, .21
SMALL, FULL = dict(strawberry=.45, currant=.30), dict(strawberry=.55, currant=.80)
TRAY = (-.44, -.02, .205, .135)      # tam x, z, nua rong, nua sau
CRATE = (-.03, -.03, .135, .098)
BOWL = (.215, -.085, .078)
JUG = (.365, .015, .046)
BASKET = (.56, -.01, .125)
JARS = ((.225, .125, .043, .115), (.115, .150, .036, .092))
STAND = .012                     # day khay, day binh day chung nay


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(p, seed, f):
    r = np.random.default_rng(seed); v = 0
    for k in range(5):
        a = r.normal(0, f * 1.7 ** k, (2, 3)); v = v + np.sin(p @ a[0] + r.uniform(0, 6)) * np.sin(p @ a[1] + r.uniform(0, 6)) / 1.5 ** k
    return v / 2


class Table(G.GrowBuilder):
    def surf(self, X, col, mat="Feather", uv=None, wrap=True, flip=False, ao=235):
        """Luoi n x m diem; phap tuyen tinh tu luoi."""
        n, m = X.shape[:2]; i = np.arange(n * m).reshape(n, m)
        a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        f = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        if flip:
            f = f[:, [0, 2, 1]]
        p = X.reshape(-1, 3); g = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); N = np.zeros_like(p)
        for k in range(3):
            np.add.at(N, f[:, k], g)
        N = N.reshape(n, m, 3)
        if wrap:
            N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
        f = f[np.linalg.norm(g, axis=1) > 1e-14]
        col = np.broadcast_to(np.asarray(col, float), (n, m, 3)); ao = np.broadcast_to(np.asarray(ao, float), (n, m))
        self.add(p, N.reshape(-1, 3), np.concatenate([col, ao[..., None]], 2).reshape(-1, 4), f, None if uv is None else uv.reshape(-1, 2), mat)

    def turned(self, at, prof, col, mat="Feather", m=40, rough=0.0, seed=1, ao=None, uv=None):
        """Vat tien tron: prof la day (ban kinh, cao), di tu ngoai day len mieng roi vao trong."""
        prof = np.asarray(prof, float); th = np.linspace(0, 2 * math.pi, m + 1); th[-1] = 0
        X = np.stack([prof[:, :1] * np.cos(th), np.repeat(prof[:, 1:2], m + 1, 1), prof[:, :1] * np.sin(th)], -1)
        if rough:
            k = noise(X.reshape(-1, 3), seed, 60).reshape(X.shape[:2]); X[..., [0, 2]] *= 1 + (rough * k)[..., None] * (X[..., :1] ** 2 + X[..., 2:] ** 2 > 1e-7)
        X = X + np.asarray(at, float)
        if uv is not None:
            uv = np.stack([X[..., 2] / .62 + uv[0], X[..., 0] / 1.7 + X[..., 1] * .3 + uv[1]], -1)      # tien tu mot khuc go: tho go chay ngang qua
        self.surf(X, col(X) if callable(col) else col, mat, uv, True, False, 235 if ao is None else ao[:, None])

    def tube(self, pts, r, col, sides=6, mat="Feather", ao=235):
        pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(np.asarray(r, float), n)
        T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        s = np.cross(T, [.13, .31, .94]); s /= np.linalg.norm(s, axis=1, keepdims=True); u = np.cross(s, T)
        th = np.linspace(0, 2 * math.pi, sides + 1); th[-1] = 0
        X = pts[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * s[:, None] + np.sin(th)[None, :, None] * u[:, None])
        c = np.asarray(col, float); c = np.broadcast_to(c if c.ndim == 1 else c[:, None], (n, sides + 1, 3))
        uv = np.broadcast_to(np.array(G.FIBRE), (n, sides + 1, 2)) if mat == "Crop" else None
        self.surf(X, c, mat, uv, True, False, ao)


def fresh():
    b = Table(); b.now = (None, 0.0, 9.0, G.GrowBuilder.STATIC); return b


# ---------------------------------------------------------------- Cay con lay tu chinh cay trong luong luc 0 ngay tuoi
def load3(path):
    d = open(path, "rb").read(); v, nv, ns = struct.unpack("<iii", d[4:16]); o = 16; sub = []
    for _ in range(ns):
        l = struct.unpack("<i", d[o:o + 4])[0]; sub.append((d[o + 4:o + 4 + l].decode(), struct.unpack("<i", d[o + 4 + l:o + 8 + l])[0])); o += 8 + l
    out = []
    for t, c, k in (("<f4", nv, 3), ("<f4", nv, 3), ("u1", nv, 4), ("<f4", nv, 2), ("<f4", nv, 4), ("<f4", nv, 4)):
        a = np.frombuffer(d, t, c * k, o).reshape(-1, k); o += a.nbytes; out.append(a.astype(float))
    F = []
    for m, c in sub:
        F.append((m, np.frombuffer(d, "<i4", c, o).reshape(-1, 3))); o += c * 4
    return out, F


def bake(b, src, crop, place, origin, sticks=False):
    """Chep mot cay o tuoi 0 vao b, dung phep tinh cua Grow() trong LucentCrop.shader."""
    (P, N, C, U, A, B), subs = src
    plant = np.floor(B[:, 3] * .01 + 1e-4); tag = B[:, 3] - plant * 100; kind = np.floor(tag * .1 + .001)
    birth = A[:, 3] - np.floor((A[:, 3] + 1) * .1) * 10; age = -birth; end = tag - kind * 10
    blade, stalk, still = (kind == 0) | (kind == 8), kind == 1, kind == 5
    span = np.where(blade, .14, np.where(stalk, .018, np.where(kind == 4, .05, .22)))
    for m, f in subs:
        own = smooth(0, 1, age / span) * (1 - smooth(0, 1, (0 - end + .04) / .04))
        own = np.where(stalk, own * ((.38 if m == "BarkTwig" else .80) * (1 - smooth(0, .35, age)) + smooth(0, .35, age)), own)
        Q = A[:, :3] + (P - A[:, :3]) * own[:, None]
        Q = np.where(still[:, None], P, B[:, :3] + (Q - B[:, :3]) * SMALL[crop])
        own = np.where(still, 1, own)
        f = f[(plant[f] == place).all(1) & (own[f] > .12).all(1) & (sticks | ~still[f].any(1))]      # rom lot thi de lai trong luong
        if not len(f):
            continue
        ids, f = np.unique(f, return_inverse=True); f = f.reshape(-1, 3)
        col = C[ids].copy(); k = stalk[ids]
        young = 1 - smooth(.02, .16, age[ids])[:, None]
        col[k, :3] = np.clip(col[k, :3] * (1 + (np.array([.80, 1.25, .55]) ** (1 / 2.2) - 1) * young[k]), 0, 255)
        b.add(Q[ids] - origin, N[ids], col, f, U[ids], m)


def strawberry(src, place):
    x, z = G.HOLES["strawberry"][place]
    b = fresh(); (P, N, C, U, A, B), _ = src
    k = (np.floor(B[:, 3] * .01 + 1e-4) == place) & (np.hypot(B[:, 0] - x, B[:, 2] - z) < .004)
    root = B[k, :3].mean(0)
    deep = .050; o = root - UP * deep
    bake(b, src, "strawberry", place, o)
    r = random.Random(90 + place)
    crown = UP * deep
    for j in range(34):          # re chum: soi nau, re moi trang nga
        a, l = j * 2.399, r.uniform(.6, 1.0)
        q = np.linspace(0, 1, 7)[:, None]; e = np.array([math.cos(a), 0, math.sin(a)])
        w = r.uniform(.008, .021)
        pts = crown - UP * .012 + e * (.004 + w * np.sin(q * 1.9)) - UP * (deep - .013) * l * q + np.array([math.sin(j), 0, math.cos(j * 2.0)]) * .003 * np.sin(q * 7 + j)
        young = j % 3 == 0
        b.tube(pts, np.linspace(.0008, .0003, 7), (214, 196, 160) if young else np.array([104., 78, 54]) * r.uniform(.8, 1.2), 4, "Crop", 220)
    v, tri = env.ICO[2]
    for j in range(26):          # dat con bam vao re
        a, h = r.uniform(0, 6.28), r.uniform(.006, deep - .010); w = r.uniform(.002, .012); s = r.uniform(.0018, .0042)
        d = v * (1 + .30 * noise(v, j, 2.2))[:, None] * s
        b.add(d + [math.cos(a) * w, h, math.sin(a) * w], v, (*(np.array([70., 52, 38]) * r.uniform(.8, 1.15)), 210), tri, np.broadcast_to(np.array(G.FIBRE), (len(v), 2)), "Crop")
    return b


def cutting(src):
    b = fresh(); x, z = G.CURRANTS[0]; o = np.array([x, float(G.soil_y("currant", x, z)) - .08, z])
    bake(b, src, "currant", 0, o, True)
    return b


def potato(seed=3):
    """Khoai giong de noi sang cho nhu mam: dau nhieu mat quay len."""
    b = fresh(); n, m = 44, 53
    t, th = np.meshgrid(np.linspace(0, math.pi, n), np.linspace(0, 2 * math.pi, m), indexing="ij")
    D = np.stack([np.sin(t) * np.cos(th), -np.cos(t), np.sin(t) * np.sin(th)], -1); D[:, -1] = D[:, 0]
    sh = D.shape[:2]; f = D.reshape(-1, 3)
    R = 1 + .050 * noise(f, seed, 1.3) + .012 * noise(f, seed + 1, 4)
    eyes = []
    for k in range(11):
        h = 1 - 1.55 * (k / 10) ** 1.25; a = k * 2.399 + .4; q = math.sqrt(max(0, 1 - h * h)); eyes.append(np.array([q * math.cos(a), h, q * math.sin(a)]))
    dent = np.zeros(len(f)); brow = np.zeros(len(f))
    for e in eyes:
        d = np.linalg.norm(f - e, axis=1); s = f @ np.cross(np.cross(e, UP + [.01, 0, 0]), e)
        dent = np.maximum(dent, np.exp(-(d / .13) ** 2)); brow = np.maximum(brow, np.exp(-((d - .20) / .05) ** 2) * (s < -.02))
    R = R - .055 * dent + .018 * brow
    X = f * R[:, None] * np.array([.0255, .0335, .0235]); low = X[:, 1].min(); X[:, 1] -= low
    big, fine, spots = noise(f, 5, 2.0), noise(f, 6, 14), noise(f, 7, 34)
    c = np.array([176., 138, 92]) * (1 + .10 * big + .10 * fine)[:, None]
    c = c * (1 - .28 * np.clip(spots - .35, 0, 1) * 2.2)[:, None]                       # lo vo li ti
    dirt = np.clip(noise(f, 9, 3.2) * 1.3 + noise(f, 10, 9) * .8 - .25, 0, .8)[:, None]
    c = c * (1 - dirt) + np.array([92., 70, 50]) * dirt
    c = c * (1 - .42 * dent[:, None]) + np.array([110., 62, 86]) * .16 * dent[:, None]
    X = X.reshape(*sh, 3); b.surf(X, c.reshape(*sh, 3), flip=False)
    r = random.Random(4); v, tri = env.ICO[2]
    for k, e in enumerate(eyes[:5]):       # mam ngan, map, tim o goc, xanh o ngon
        l = (.012, .010, .009, .006, .004)[k]; at = e * R[np.linalg.norm(f - e, axis=1).argmin()] * np.array([.0255, .0335, .0235]) - UP * low
        d = e * .55 + UP * .8; d /= np.linalg.norm(d); q = np.linspace(0, 1, 8)
        b.tube(at + d * (l * q)[:, None] - d * .001, .0032 * (1 - .15 * q) * (1 - .75 * smooth(.75, 1, q)), np.array([136., 76, 116]) * (1 - q[:, None]) + np.array([128., 140, 84]) * q[:, None], 9)
        for j in range(6):
            a = j * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); o -= d * (o @ d)
            p = at + d * l * (.45 + .09 * j); b.add(p + o * .0028 + v * .0011 * np.array([1, 1.5, 1]), v, (118 + 6 * j, 96 + 8 * j, 98 - 4 * j, 235), tri, mat="Feather")
    return b


def pea(b, at, seed, fine=2):
    """Mot hat dau kho: tron hoi det canh, vo nhan nhe, ron hat sam."""
    v, tri = env.ICO[fine]
    r = random.Random(seed); s = .0040 * r.uniform(.92, 1.08)
    d = v * (1 + .07 * noise(v, seed, 2.0) - .05 * np.abs(noise(v, seed + 50, 3.5)))[:, None]
    R = env.rot((r.random(), r.random(), r.random() + .1), r.uniform(0, 360))
    n = v; hil = np.exp(-(np.linalg.norm(v - np.array([1., 0, 0]), axis=1) / .30) ** 2)[:, None]
    c = np.array([172., 170, 104]) * r.uniform(.9, 1.1) * (1 + .10 * noise(v, seed + 9, 3))[:, None]
    if r.random() < .3:
        c = c * [1.08, .98, .86]
    c = c * (1 - hil * .55)
    b.add(np.asarray(at) + d * s @ R.T, n @ R.T, np.concatenate([c, np.full((len(v), 1), 235.)], 1), tri, mat="Feather")


PEAS = ((-.0045, .0040, -.0040), (.0046, .0040, -.0035), (.0002, .0040, .0046), (.0003, .0108, -.0008))


ENDS = dict(Pine=(206, 150, 96), Spruce=(222, 190, 142))


def plank(b, rng, center, size, along, mat, tone=1.0):
    """Thanh go xe tu T_<mat>: tam vong nam nam giua mat van, canh lien voi mat, hai dau thay vong nam cua chinh thanh do."""
    c, h = np.asarray(center, float), np.asarray(size, float) / 2
    other = [k for k in range(3) if k != along]; wide, thin = sorted(other, key=lambda k: -h[k])
    lane, off, v0, up = rng.choice((.25, .75)), rng.uniform(-.022, .022), rng.random(), rng.choice((-1, 1))
    col = 128 * tone * rng.uniform(.93, 1.06); n = 10
    bevel = min(.0016, h[thin] * .25)
    # Tiet dien tam goc: mep van vat nhe cho bat sang
    q = [(-h[wide] + bevel, h[thin]), (h[wide] - bevel, h[thin]), (h[wide], h[thin] - bevel), (h[wide], -h[thin] + bevel), (h[wide] - bevel, -h[thin]), (-h[wide] + bevel, -h[thin]), (-h[wide], -h[thin] + bevel), (-h[wide], h[thin] - bevel)]
    s = 0
    for i in range(8):
        p0, p1 = np.array(q[i]), np.array(q[(i + 1) % 8]); d = p1 - p0; l = np.linalg.norm(d); m = np.array([d[1], -d[0]]) / l * -1
        if m @ (p0 + p1) < 0:
            m = -m
        t = np.linspace(-h[along], h[along], n); P = np.zeros((n, 2, 3)); P[..., along] = t[:, None]
        for j, p in enumerate((p0, p1)):
            P[:, j, wide], P[:, j, thin] = p
        mid = (p0 + p1) / 2; edge = abs(m[0]) > .9
        uu = lane + off + np.array([p0[0], p1[0]]) / .62 + (np.array([p0[1], p1[1]]) / .62 if edge else 0)
        uv = np.stack(np.broadcast_arrays(uu[None], v0 + up * t[:, None] / 1.70), -1)
        N = np.zeros(3); N[wide], N[thin] = m; k = np.arange(n * 2).reshape(n, 2)
        f = np.concatenate([np.stack([k[:-1, 0], k[1:, 0], k[1:, 1]], -1), np.stack([k[:-1, 0], k[1:, 1], k[:-1, 1]], -1)]); X = P.reshape(-1, 3)
        if np.cross(X[f[0][1]] - X[f[0][0]], X[f[0][2]] - X[f[0][0]]) @ N < 0:
            f = f[:, ::-1]
        b.add(X + c, N, (col, col, col, 238), f, uv.reshape(-1, 2), mat)
    for e in (-1, 1):
        X = np.zeros((8, 3)); X[:, along] = e * h[along]; X[:, wide], X[:, thin] = np.array(q).T; N = np.zeros(3); N[along] = e
        f = np.array([(0, i, i + 1) for i in range(1, 7)])
        if np.cross(X[1] - X[0], X[2] - X[0]) @ N < 0:
            f = f[:, ::-1]
        b.add(X + c, N, (*(np.array(ENDS[mat]) * tone * .86), 225), f, np.array(q) / .26 + [.635, .50 + .22 * up], "EndGrain")


def boards(b, rng):
    w = 2 * HZ / 4
    for k in range(4):
        plank(b, rng, (rng.uniform(-.006, .006), TOP - .017, -HZ + w * (k + .5)), (2 * HX + rng.uniform(-.014, .010), .034, w - .003), 0, "Pine", .90)
        for s in (-1, 1):
            for z in (-.022, .022):        # dau dinh sat
                v, tri = env.ICO[2]; b.add(v * [.0045, .0012, .0045] + [s * .60, TOP - .0002, -HZ + w * (k + .5) + z], v, (58, 52, 48, 230), tri, mat="Feather")
    for x in (-.60, .60):
        plank(b, rng, (x, TOP - .055, 0), (.055, .042, 2 * HZ - .03), 2, "Pine", .84)
        for z in (-.155, .155):
            env.log(b, rng, (x * 1.03, 0, z * 1.08), (x, TOP - .045, z), .028, .025, 18, 8, (112, 110, 106), .003, False, "Pine")
        env.log(b, rng, (x * 1.015, .17, -.160), (x * 1.015, .17, .160), .015, .015, 12, 5, (108, 106, 102), .002, False, "Pine")
    env.log(b, rng, (-.61, .17, 0), (.61, .17, 0), .017, .016, 12, 8, (112, 110, 106), .004, False, "Pine")
    for z in (-.180, .180):
        plank(b, rng, (0, TOP - .055, z), (1.17, .040, .022), 0, "Pine", .84)


def crate(b, rng, x, z, hx, hz, h, slats, tone):      # van sam xe mong
    """Khay go dong bang thanh: day kin, thanh vach hai lop."""
    y = TOP
    n = max(3, round(2 * hz / .055))
    for k in range(n):
        plank(b, rng, (x, y + STAND / 2, z - hz + (k + .5) * 2 * hz / n), (2 * hx, STAND, 2 * hz / n - .002), 0, "Spruce", tone)
    e = (h - STAND) / slats
    for k in range(slats):
        yy = y + STAND + e * (k + .5)
        for s in (-1, 1):
            plank(b, rng, (x, yy, z + s * (hz + .005)), (2 * hx + .020, e - .002, .010), 0, "Spruce", tone)
            plank(b, rng, (x + s * (hx + .005), yy, z), (.010, e - .002, 2 * hz), 2, "Spruce", tone)
    for sx in (-1, 1):
        for sz in (-1, 1):
            plank(b, rng, (x + sx * (hx - .007), y + h / 2 + .002, z + sz * (hz - .007)), (.014, h, .014), 1, "Spruce", tone * .92)


def basket(b, rng):
    x, z, R = BASKET; y = TOP; H = .115; ribs = 26
    rad = lambda h: R * (.74 + .26 * np.sin(np.clip(h / H, 0, 1) * 1.45))
    tone = lambda: np.array([158., 118, 74]) * rng.uniform(.72, 1.12)
    for k in range(ribs):
        a = 2 * math.pi * k / ribs; h = np.linspace(.002, H + .004, 14)
        b.tube(np.stack([x + rad(h) * math.cos(a), y + h, z + rad(h) * math.sin(a)], 1), .0021, np.array([126., 90, 56]) * rng.uniform(.85, 1.15), 6)
    rows = 17
    for j in range(rows):        # soi dan luon trong luon ngoai tung nan
        th = np.linspace(0, 2 * math.pi, ribs * 6 + 1); h = .007 + (H - .010) * j / (rows - 1)
        w = np.cos(th * ribs / 2 + math.pi * (j % 2)) * .0040
        q = rad(h) + w; c = tone(); cc = c * (1 + .10 * np.sin(th * 5 + j) + .06 * np.sin(th * 23 + 2 * j))[:, None]
        b.tube(np.stack([x + q * np.cos(th), y + h + .0006 * np.sin(th * 3 + j), z + q * np.sin(th)], 1), .0032, cc, 6, ao=215 + 30 * j / rows)
    for s in (0, 1):             # vien mieng xoan hai soi
        th = np.linspace(0, 2 * math.pi, 145); ph = th * 24 + s * math.pi; q = rad(H) + .0036 * np.cos(ph)
        b.tube(np.stack([x + q * np.cos(th), y + H + .004 + .0036 * np.sin(ph), z + q * np.sin(th)], 1), .0036, tone(), 6)
    q = np.linspace(0, R * .76, 15)
    for k in range(9):           # day nan cheo
        o = (k - 4) * R * .165; l = math.sqrt(max(.0001, (R * .745) ** 2 - o * o)); t = np.linspace(-l, l, 20); wv = .0022 * np.cos(t * 150 + k * math.pi)
        b.tube(np.stack([x + t, y + .005 + wv, np.full(20, z + o)], 1), .0034, tone(), 5, ao=190); b.tube(np.stack([np.full(20, x + o), y + .005 - wv, z + t], 1), .0034, tone(), 5, ao=190)
    for s in (-1, 1):
        t = np.linspace(0, math.pi, 22); b.tube(np.stack([x + s * (rad(H) + .004 + .010 * np.sin(t)), y + H + .032 * np.sin(t), z + .040 * np.cos(t)], 1), .0042, tone(), 8)


def clay(X, base, seed):
    p = X.reshape(-1, 3); y = (p[:, 1] - TOP)
    c = np.asarray(base, float) * (1 + .07 * noise(p, seed, 30))[:, None]
    return (c * (1 - .16 * smooth(.05, .0, y))[:, None]).reshape(X.shape)          # chan sam hon vi men chay khong toi


def jar(b, x, z, r, h, seed, base, lid):
    y = TOP; w = .0055
    prof = [(0, 0), (r * .80, 0), (r * .84, .003)] + [(r * (.84 + .16 * math.sin(math.pi * min(1, t * 1.15 + .02) * .9)), .003 + (h - .018) * t) for t in np.linspace(.04, .93, 16)]
    neck = r * .80
    prof += [(neck, h - .012), (neck, h - .006), (neck + .004, h - .003), (neck + .003, h), (neck - w + .002, h), (neck - w, h - .006), (r * .86, h * .72), (r * .86, h * .30), (r * .74, .010), (0, .010)]
    ao = np.r_[np.full(len(prof) - 6, 235), 230, 190, 130, 90, 70, 70]
    b.turned((x, y, z), prof, lambda X: clay(X, base, seed), m=48, rough=.004, seed=seed, ao=ao, mat="Boulder")
    if lid:
        prof = [(0, h - .004), (neck - w - .001, h - .004), (neck - w - .001, h + .001), (neck + .006, h + .001), (neck + .007, h + .004), (neck + .005, h + .010), (.010, h + .011), (.008, h + .017), (.011, h + .024), (.007, h + .029), (0, h + .030)]
        b.turned((x, y, z), prof, (122, 120, 116), "Birch", 40, uv=(.5, .6))


def table():
    b = fresh(); rng = random.Random(77)
    boards(b, rng)
    x, z, hx, hz = TRAY
    crate(b, rng, x, z, hx, hz, .062, 2, .84)
    # Dat am trong khay, cho moi cay con lom xuong mot chut
    n, m = 60, 40; X, Z = np.meshgrid(np.linspace(-hx, hx, n), np.linspace(-hz, hz, m), indexing="ij")
    f = np.stack([X.ravel(), np.zeros(n * m), Z.ravel()], 1)
    Y = TOP + .0555 + .0030 * noise(f, 21, 55).reshape(n, m) + .0022 * noise(f, 22, 170).reshape(n, m)
    for px, pz in plants():
        Y -= .003 * np.exp(-((X + x - px) ** 2 + (Z + z - pz) ** 2) / .00030)
    P = np.stack([X + x, Y, Z + z], -1); b.surf(P, (104, 100, 96), "Soil", P[..., [0, 2]], False, True, 225)
    x, z, hx, hz = CRATE
    crate(b, rng, x, z, hx, hz, .052, 1, .92)
    for k in range(70):          # rom lot
        a, l = rng.uniform(0, 3.14), rng.uniform(.03, .08); t = np.linspace(-.5, .5, 5)
        px = np.clip(rng.uniform(-hx, hx) + math.cos(a) * l * t, -hx + .003, hx - .003); pz = np.clip(rng.uniform(-hz, hz) + math.sin(a) * l * t, -hz + .003, hz - .003)
        b.tube(np.stack([x + px, TOP + STAND + .0018 + rng.uniform(0, .004) + .002 * np.sin(t * 5 + k), z + pz], 1), .0011, np.array([206., 178, 118]) * rng.uniform(.70, 1.05), 4, ao=200)
    x, z, r = BOWL               # to go tien
    out = [(0, .000), (.030, 0), (.034, .003), (.030, .007)] + [(.030 + (r - .030) * math.sin(t * math.pi / 2) ** .8, .007 + .043 * (1 - math.cos(t * math.pi / 2)) ** .9) for t in np.linspace(.1, 1, 12)]
    inn = [(r - .002, .0525), (r - .006, .050)] + [((r - .006) * math.cos(t * math.pi / 2) ** .75, .050 - .040 * math.sin(t * math.pi / 2)) for t in np.linspace(.08, 1, 12)]
    b.turned((x, TOP, z), out + inn, (124, 122, 118), "Birch", 56, uv=(.7, 1.6), ao=np.r_[np.full(len(out) + 2, 235), np.linspace(225, 165, 12)])
    for y, R, fine in ((.0145, .040, 1), (.0205, .050, 2)):         # hat con lai trong to
        for i in range(-8, 9):
            for j in range(-8, 9):
                px, pz = (i + .5 * (j % 2)) * .0088 + rng.uniform(-.0008, .0008), j * .0077 + rng.uniform(-.0008, .0008)
                if math.hypot(px, pz) < R:
                    pea(b, (x + px, TOP + y + .010 * (math.hypot(px, pz) / R) ** 2 + rng.uniform(-.001, .001), z + pz), 600 + i * 40 + j, fine)
    basket(b, rng)
    jar(b, *JUG[:2], JUG[2], .098, 31, (150, 128, 104), False)
    k = np.linspace(0, 1, 7)[:, None] * JUG[2] * .83; th = np.linspace(0, 2 * math.pi, 33); th[-1] = 0      # mat nuoc toi trong binh
    b.surf(np.stack([JUG[0] + k * np.cos(th), np.full((7, 33), TOP + .066), JUG[1] + k * np.sin(th)], -1), (52, 54, 46), "Feather", None, True, True, 150)
    jar(b, *JARS[0], 41, (178, 134, 96), True)
    jar(b, *JARS[1], 43, (138, 132, 124), True)
    return b


def plants():
    x, z, hx, hz = TRAY
    return [(x + (i - 1.5) * .098, z + (j - .5) * .125) for j in range(2) for i in range(4)]


def turns(out):
    """Xoay tung cay con trong khay sao cho la khong cham vach khay, khong chui xuong dat, khong dan vao cay ben canh."""
    from scipy.spatial import cKDTree
    x, z, hx, hz = TRAY; pts = []
    for k in range(8):
        (P, N, C, U, A, B), F = load3(os.path.join(out, "seed_strawberry_%d.lmesh" % (k + 1)))
        pts.append(P[P[:, 1] > .056])
    best, keep = 1e9, None; r = random.Random(5)

    def place(k, yaw):
        a = math.radians(yaw); c, s_ = math.cos(a), math.sin(a); p = pts[k]; px, pz = plants()[k]
        return np.stack([px + p[:, 0] * c + p[:, 2] * s_, TOP + STAND - .007 + p[:, 1], pz - p[:, 0] * s_ + p[:, 2] * c], 1)
    def wall(q):
        ox, oz = np.abs(q[:, 0] - x), np.abs(q[:, 2] - z)
        return int((((ox > hx - .016) & (ox < hx + .013) | (oz > hz - .003) & (oz < hz + .013)) & (ox < hx + .016) & (oz < hz + .016) & (q[:, 1] < TOP + .066)).sum())
    grid_ = {(k, y): place(k, y) for k in range(8) for y in range(0, 360, 12)}
    W = {q: wall(v) for q, v in grid_.items()}; T = {q: cKDTree(v) for q, v in grid_.items()}
    memo = {}
    def clash(a, b):
        if (a, b) not in memo:
            memo[a, b] = int((T[a].query(grid_[b], distance_upper_bound=.0035)[0] < .0035).sum())
        return memo[a, b]
    for start in range(6):
        yaw = [r.randrange(30) * 12 for _ in range(8)]
        for _ in range(4):
            for k in range(8):
                cost = lambda y: 4 * W[k, y] + sum(clash((min(k, j), y if k < j else yaw[j]), (max(k, j), yaw[j] if k < j else y)) for j in range(8) if j != k)
                yaw[k] = min(range(0, 360, 12), key=cost)
        c = sum(4 * W[k, yaw[k]] for k in range(8)) + sum(clash((i, yaw[i]), (j, yaw[j])) for i in range(8) for j in range(i + 1, 8))
        if c < best:
            best, keep = c, list(yaw)
    print("khay dau: con cham", best)
    return keep


def spots(out="/tmp/env"):
    """Cho de giong tren ban, toa do so voi goc ban: x, y, z, xoay. Theo thu tu GardenBeds.Crop."""
    P = [(px, TOP + STAND - .008 + .001, pz, w) for (px, pz), w in zip(plants(), turns(out))]
    x, z, _, _ = CRATE
    K = [(x + (i - 1) * .083, TOP + STAND + .004, z + (j - .5) * .088, 47 * (i * 2 + j)) for j in range(2) for i in range(3)]
    C = [(JUG[0] + s * .013, TOP + .0125, JUG[1] + s * .004, 0 if s < 0 else 150) for s in (-1, 1)]
    r = random.Random(12); x, z, R = BOWL
    B = [(x + math.cos(a) * q, TOP + .0255, z + math.sin(a) * q, a * 57) for a, q in ((0.3, .026), (1.35, .027), (2.4, .026), (3.45, .027), (4.5, .026), (5.55, .027))]
    return P, K, C, B


def main():
    out, G.TEXTURES = sys.argv[sys.argv.index("--") + 1:][:2]
    s = load3(os.path.join(out, "crop_strawberry.lmesh"))
    for k in range(8):
        strawberry(s, k).write(os.path.join(out, "seed_strawberry_%d.lmesh" % (k + 1)))
    potato().write(os.path.join(out, "seed_potato.lmesh"))
    cutting(load3(os.path.join(out, "crop_currant.lmesh"))).write(os.path.join(out, "seed_currant.lmesh"))
    for n in range(1, 5):
        b = fresh()
        for k in range(n):
            pea(b, PEAS[k], 60 + k)
        b.write(os.path.join(out, "seed_pea_%d.lmesh" % n))
    table().write(os.path.join(out, "porch_table.lmesh"))
    for row in spots(out):
        print("CHO { " + ", ".join("%.4ff, %.4ff, %.4ff, %.0ff" % q for q in row) + " },")
    print("LUCENT_TABLE_OK")


if __name__ == "__main__":
    main()
