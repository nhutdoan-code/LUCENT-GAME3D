"""Dong suoi nho trong san: long suoi khoet that, mat nuoc, da cuoi, cay ven bo, dau chan doc bo.
Chay: blender -b --python build_brook.py -- <thu muc .lmesh>
Phai khop voi Brook.cs va LucentBrook.hlsl."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env
import build_glade as glade
import solids
from build_environment import Builder, strip, unit_rows, UP

FROM, TO = 22.4, -9.7
POSTS = [(1, 10), (3, 10), (5, 10), (7, 10), (9, -8), (9, -6), (9, -4)]


def center(z):
    z = np.asarray(z, float)
    return 4.12 + .34 * np.sin(z * .50 + 1.1) + .10 * np.sin(z * 1.17) + .060 * np.maximum(z - 9, 0) ** 2 + .105 * np.maximum(-z, 0) ** 2


def slope(z):
    z = np.asarray(z, float)
    return .170 * np.cos(z * .50 + 1.1) + .117 * np.cos(z * 1.17) + .12 * np.maximum(z - 9, 0) - .21 * np.maximum(-z, 0)


def across(x, z):
    return (np.asarray(x, float) - center(z)) / np.sqrt(1 + slope(z) ** 2)


def place(s, z):
    """Diem cach tim suoi s met, tai hang z."""
    return center(z) + np.asarray(s, float) * np.sqrt(1 + slope(z) ** 2)


def mean_bed(z):
    return -.25 - .0034 * (FROM - np.asarray(z, float))


def bed(z):
    """Day that o giua dong: cho vung sau, cho go soi nong."""
    return mean_bed(z) - .045 * np.sin(np.asarray(z, float) * .9 + .4)


def narrow(z):
    z = np.asarray(z, float)
    return 1 - .30 * np.exp(-((z - 10) / 1.4) ** 2) - .34 * glade.smooth(5.0, 6.6, -z) - .20 * glade.smooth(7.3, 8.1, -z) - .15 * glade.smooth(19.5, 21, z)


def bank(z, side):
    """Tu tim suoi ra toi mep co. Hai bo khong song song."""
    z, side = np.asarray(z, float), np.asarray(side, float)
    return (1.26 + .20 * np.sin(z * .83 + 1 + side * 1.3) + .09 * np.sin(z * 2.3 + side * 2) + .04 * np.sin(z * 5.3 + side)) * narrow(z)


def height(x, z):
    s, z = across(x, z), np.asarray(z, float)
    inside = (z < FROM) & (z > TO)
    ends = glade.smooth(0, 1.1, FROM - z) * glade.smooth(0, 1.1, z - TO)
    w = bank(z, np.where(s < 0, -1, 1))
    return np.where(inside, bed(z) * ends * (1 - glade.smooth(.40 * w, w, np.abs(s))), 0.0)


def lumps(x, z):
    """Go ghe nho cua day va vach bo, chi co trong mo hinh, khong anh huong cho dung."""
    y = height(x, z)
    a = .5 * np.sin(x * 9 + 2 * np.sin(z * 5)) * np.sin(z * 11 + 1.5 * np.sin(x * 6)) + .5 * np.sin(x * 23 + z * 7) * np.sin(z * 19 - x * 5)
    return y + (.012 + .016 * glade.smooth(.10, .16, -y)) * a * glade.smooth(.02, .10, -y)


def mud(z, s):
    o = s - bank(z, 1)
    return glade.smooth(.15, .45, np.sin(z * .9 + .6)) * glade.smooth(-.40, -.20, o) * (1 - glade.smooth(.42, .62, o))


def sheet(b, P, C, U, mat):
    m, k = P.shape[:2]
    i = np.arange(m * k).reshape(m, k)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    N *= np.sign(N[..., 1:2])
    p = P.reshape(-1, 3)
    if np.cross(p[f[0][1]] - p[f[0][0]], p[f[0][2]] - p[f[0][0]])[1] < 0:
        f = f[:, [0, 2, 1]]
    b.add(p, N.reshape(-1, 3), np.asarray(C, float).reshape(-1, C.shape[-1]), f, U.reshape(-1, 2), mat)


def channel():
    b = Builder()
    zs = np.linspace(TO + .001, FROM - .001, 540)
    s = np.concatenate([[-1.90], np.linspace(-1.86, 1.86, 63), [1.90]])
    Z, S = np.meshgrid(zs, s, indexing="ij")
    X = place(S, Z)
    Y = lumps(X, Z)
    Y[:, 0] = Y[:, -1] = -.012
    sheet(b, np.stack([X, Y, Z], -1), np.full(X.shape + (4,), 255.0), np.stack([X, Z], -1), "Stone")
    return b


def ways(zs):
    """Quang duong doc theo tim suoi, tinh tu dau ha nguon."""
    fine = np.arange(TO, FROM + .004, .004)
    w = np.concatenate([[0], np.cumsum(np.sqrt(1 + slope(fine[:-1] + .002) ** 2) * .004)])
    return np.interp(zs, fine, w)


def water():
    """Mat nuoc. uv.x la toa do doc dong (cong them phan lech cua hang ngang de khung vuong goc), uv.y la ngang dong.
    Mau: luc la do doc cua tim suoi, xanh duong la do cao long suoi."""
    b = Builder()
    zs, s = np.linspace(TO + .001, FROM - .001, 620), np.linspace(-1.45, 1.45, 47)
    Z, S = np.meshgrid(zs, s, indexing="ij")
    X = place(S, Z)
    Y = mean_bed(Z)
    raised = np.clip((height(X, Z) - Y + .06) / .5, 0, 1)
    C = np.stack([0 * X, np.clip((slope(Z) + 2.5) / 5, 0, 1), raised, 0 * X + 1], -1) * 255
    sheet(b, np.stack([X, Y, Z], -1), C, np.stack([ways(Z) + S * slope(Z), S], -1), "Water")
    return b


# ---------------------------------------------------------------- Da suoi
TONES = [((122, 119, 114), 24), ((98, 99, 101), 20), ((146, 138, 125), 14), ((76, 76, 79), 11), ((132, 114, 95), 11),
         ((146, 126, 114), 6), ((108, 93, 78), 7), ((176, 171, 160), 3), ((116, 86, 70), 2), ((97, 106, 98), 4)]
SPHERES = {k: env.ico(k) for k in range(5)}


def river_stone(b, rng, at, size, level, kind, yaw, tilt, moss=0.0):
    """Mot hon da: khoi cau bien dang bang vai song lon, mot so bi be goc roi nuoc mai mon.
    kind: 'tron' da mai nhan, 'det' da phien det, 'goc' da con canh."""
    pts, tri = SPHERES[level]
    v = lambda: unit_rows(np.array([rng.gauss(0, 1) for _ in range(3)]))
    r = np.ones(len(pts))
    for _ in range(5):
        r += rng.uniform(.03, .10) * np.sin(pts @ v() * rng.uniform(1.4, 3.2) + rng.uniform(0, 6.28))
    p = pts * r[:, None]
    cuts, soft = {"tron": (2, .16), "det": (4, .10), "goc": (8, .045)}[kind]
    for _ in range(cuts):
        n, limit = v(), rng.uniform(.62, .92)
        over = p @ n - limit
        p = p - np.outer(np.where(over > soft, over, np.where(over > -soft, (over + soft) ** 2 / (4 * soft), 0)), n)
    p = p / np.abs(p).max(0)
    if level > 2:  # ro nhe
        p = p * (1 + .012 * np.sin(p @ v() * 17 + 2 * np.sin(p @ v() * 9)) + .008 * np.sin(p @ v() * 31))[:, None]
    p = p * np.asarray(size) @ env.rot((1, 0, 0), tilt[0]).T @ env.rot((0, 0, 1), tilt[1]).T @ env.rot((0, 1, 0), yaw).T
    f = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, tri[:, k], f)
    n = unit_rows(n)
    tone = np.array(rng.choices([t for t, _ in TONES], [w for _, w in TONES])[0], float) * rng.uniform(.66, .98)
    if size[0] > .13:
        tone = np.minimum(tone, 104) * rng.uniform(.85, 1.0)  # da tang phoi mua nang lau nam nen xam sam
    c = np.tile(tone, (len(p), 1))
    if level > 1:
        q = p / max(size)
        c = c * (1 + .13 * np.sin(q @ v() * 4 + rng.uniform(0, 6)))[:, None]
        if rng.random() < .22:  # van lop
            d = v()
            c = c * (1 + .12 * np.sin(q @ d * rng.uniform(9, 16) + 1.2 * np.sin(q @ v() * 4)))[:, None]
        if level > 2 and rng.random() < .3:  # mach thach anh trang bang ngang
            d, o = v(), rng.uniform(-.3, .3)
            c = c + (np.array([182, 177, 166]) - c) * (np.exp(-((q @ d - o + .05 * np.sin(q @ v() * 7)) / .035) ** 2) * .8)[:, None]
    if moss:
        q = p / max(size)  # reu loang tung dam, bam cho ngua len
        loose = sum(np.sin(q @ v() * f + rng.uniform(0, 6)) for f in (3.1, 5.3, 8.7, 13.0)) / 4
        m = glade.smooth(.45, .80, n[:, 1] * .8 + .55 * loose) * moss
        c = c + (np.array([70, 88, 38]) * rng.uniform(.85, 1.15) - c) * m[:, None]
    low = (p[:, 1] - p[:, 1].min()) / max(1e-6, np.ptp(p[:, 1]))
    P = p + np.asarray(at, float)
    SHAPES.append(P)
    FACES.append(tri)
    b.add(P, n, np.concatenate([np.clip(c, 0, 255), (120 + 135 * glade.smooth(0, .55, low))[:, None]], 1), tri, P[:, [0, 2]], "Stone")
    return float(P[:, 1].max())


def lay():
    """Cho nam cua tung hon: it da tang, da cuoi tu thanh dam o go nong, soi rai day khap long suoi va bai bo."""
    rng = random.Random(1207)
    out, cells = [], {}

    def free(x, z, r, gap):
        k = int(1 + (r + .4) / .4)
        cx, cz = int(x // .4), int(z // .4)
        for a in range(cx - k, cx + k + 1):
            for c in range(cz - k, cz + k + 1):
                for q in cells.get((a, c), ()):
                    if math.hypot(x - q[0], z - q[1]) < (r + q[2]) * gap:
                        return False
        return True

    def dip(s, z, r):
        """Cu hai met chua mot cho trong da de nhung binh tuoi, khop voi WaterCan.FindDip."""
        return r > .018 and abs(z - 2 * round(z / 2)) * math.sqrt(1 + float(slope(z)) ** 2) < .30 + r and abs(s) < .40 + r

    def put(want, low, high, spread, gap, crowd):
        n = tries = 0
        while n < want and tries < want * 60:
            tries += 1
            z = rng.uniform(TO + .5, FROM - .5)
            side = rng.choice([-1, 1])
            w = float(bank(z, side))
            r = low * (high / low) ** (rng.random() ** 1.7)
            s = side * w * min(1.02 if r < .10 else .80, abs(rng.gauss(0, spread)))
            x = float(place(s, z))
            shoal = .5 - .5 * math.sin(z * .9 + .4)
            patch = .5 + .5 * math.sin(x * 2.1 + 1.7 * math.sin(z * 1.3)) * math.sin(z * 1.7 + 1.2 * math.sin(x * 1.9))
            if rng.random() > (.18 + .82 * shoal * patch) ** crowd or dip(s, z, r) or not free(x, z, r, gap):
                continue
            if r > .05 and (float(mud(z, s)) > .3 or min(math.hypot(x - a, z - c) for a, c in POSTS) < r + .14):
                continue
            if r > .16 and (min(abs(q[1] - z) for q in out) < 1.3 if out else False):
                continue
            out.append((x, z, r, s))
            cells.setdefault((int(x // .4), int(z // .4)), []).append((x, z, r))
            n += 1
        return n

    print("da:", [put(13, .20, .34, .62, 1.0, 0), put(60, .10, .19, .50, .86, .7), put(420, .045, .10, .52, .84, 1.0), put(2300, .013, .040, .50, .80, .8)])
    return out


def stones():
    rng = random.Random(9)
    big, small = Builder(), Builder()
    for x, z, r, s in LAID:
        kind = rng.choices(["tron", "det", "goc"], [1, 4, 6] if r > .13 else [5, 3, 3 if r > .05 else 1])[0]
        tall = {"tron": rng.uniform(.55, .82), "det": rng.uniform(.26, .42), "goc": rng.uniform(.50, .85)}[kind]
        size = (r, r * tall, r * rng.uniform(.58, .95))
        lean = 16 if r < .1 else 9
        level = 4 if r > .19 else 3 if r > .075 else 2 if r > .045 else 1
        sunk = rng.uniform(.05, .45) if r < .19 else rng.uniform(.26, .42)  # hon nao cung lun mot phan trong soi
        if abs(s) > .72 * float(bank(z, 1 if s > 0 else -1)):
            sunk = max(sunk, rng.uniform(.36, .55))  # tren bo thi vui sau trong dat, khong nam choi voi tren co
        # Da nam xuoi dong: canh dai huong theo dong chay
        yaw = math.degrees(math.atan2(1, float(slope(z)))) + rng.gauss(0, 38) if r > .04 else rng.uniform(0, 360)
        y = float(lumps(x, z)) + size[1] * (1 - 2 * sunk) * .9
        top = river_stone(small if r < .045 else big, rng, (x, y, z), size, level, kind, yaw, (rng.gauss(0, lean), rng.gauss(0, lean)),
                          moss=rng.uniform(.4, .9) if r > .13 and rng.random() < .65 else 0)
        ROCKS.append((x, z, r, top))
    # Hai dau: nuoc chui vao giua da phu reu o mep rung.
    for z0, way in ((FROM, -1), (TO, 1)):
        for s, back, r in ((-1.30, .1, .46), (1.35, .3, .40), (-.80, -.35, .30), (.86, -.25, .27), (-1.7, 1.1, .3), (1.8, 1.2, .28), (.05, -.45, .38), (-.35, .2, .22)):
            z = z0 + way * back
            x = float(place(s, z)) if TO < z < FROM else float(place(s, z0) + (z - z0) * slope(z0))
            river_stone(big, rng, (x, r * .16, z), (r, r * rng.uniform(.55, .8), r * rng.uniform(.7, .95)), 3, rng.choice(["tron", "goc"]), rng.uniform(0, 360), (rng.gauss(0, 8), rng.gauss(0, 8)), moss=.9)
    return big, small


def plants():
    """Co lach tung bui o mep nuoc, duong xi che hai dau suoi."""
    rng = random.Random(44)
    b = Builder()
    n = 0
    while n < 210:
        z, side = rng.uniform(TO + .5, FROM - .4), rng.choice([-1, 1])
        s = side * float(bank(z, side)) * rng.uniform(.66, 1.05)
        x = float(place(s, z))
        if mud(z, s) > .1 or math.sin(z * 1.9 + side * 2) + .5 * math.sin(z * 4.3) < -.1 or min(math.hypot(x - a, z - c) for a, c in POSTS) < .42:
            continue
        y = float(lumps(x, z))
        tone = np.array([88.0, 112, 48]) * rng.uniform(.8, 1.2)
        size = rng.uniform(.6, 1.25)
        for _ in range(rng.randint(12, 22)):
            yaw = rng.uniform(0, 6.283)
            glade.blade_strip(b, (x + math.sin(yaw) * .03, y - .01, z + math.cos(yaw) * .03), yaw, rng.uniform(.18, .40) * size, rng.uniform(.0032, .0060),
                              rng.uniform(1.1, 1.5), rng.uniform(.6, 1.7), tone * rng.uniform(.85, 1.15))
        n += 1
    for z0, way in ((FROM, -1), (TO, 1)):
        for _ in range(12):
            z = z0 + way * rng.uniform(-1.6, .9)
            s = rng.choice([-1, 1]) * rng.uniform(1.05, 2.1)
            x = float(place(s, z)) if TO < z < FROM else float(place(s, z0) + (z - z0) * slope(z0))
            h, tone, k = rng.uniform(.45, .8), rng.uniform(.8, 1.15), rng.randint(7, 11)
            c = np.array([x, .03, z])
            for q in range(k):
                yaw = 2 * math.pi * (q + rng.uniform(-.3, .3)) / k
                out = np.array([math.cos(yaw), 0, math.sin(yaw)])
                l, t = h * rng.uniform(.8, 1.15), np.linspace(0, 1, 5)
                pts = c + out * (l * .85 * t ** 1.2)[:, None] + UP * (l * (1.05 * t - .95 * t ** 2.2))[:, None]
                strip(b, "fern", pts, l * .8, (-math.sin(yaw), 0, math.cos(yaw)), unit_rows(out * .35 + UP * .9), np.array([1, 1, .95]) * tone * rng.uniform(.9, 1.1), 235)
    return b


LAID, ROCKS, SHAPES, FACES = [], [], [], []


def tracks():
    """Dau hai mong tren cac bai bun ben bo phai, di nguoc dong (ve phia z lon)."""
    zs = np.arange(-6.5, 21.5, .25)
    glade.HOOFS = np.stack([place(bank(zs, 1) + .10, zs), zs], -1)
    glade.height = height
    whole = glade.along

    def on_mud(points, step):
        for p, d in whole(points, step):
            s = float(across(p[0], p[1]))
            n = np.array([d[1], -d[0]])
            if all(float(mud(p[1] + e, s)) > .6 for e in (-.17, 0, .17)) and min(math.hypot(p[0] - a, p[1] - c) for a, c in POSTS) > .45:
                yield p, d
            else:
                yield None
    k = [q for q in on_mud(glade.HOOFS, .78)]
    print("dau chan:", sum(q is not None for q in k))
    glade.along = lambda points, step: (q for q in k if q is not None)
    b = glade.tracks()
    glade.along = whole
    return b


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    save = lambda b, n: b.write(os.path.join(out, n + ".lmesh"))
    save(channel(), "brook_bed")
    LAID.extend(lay())
    big, small = stones()
    save(big, "brook_rocks")
    save(small, "brook_pebbles")
    save(water(), "brook_water")
    solids.STONES.clear()
    for x, z, r, top in ROCKS:
        if r > .06:
            solids.STONES.append((np.array([x, top - r * .6, z]), np.array([r, r * .7, r])))
    save(solids.clear(plants(), ("Foliage", "Plant")), "brook_plants")
    save(tracks(), "brook_tracks")
    print("BOULDERS", ", ".join("new[] { %.2ff, %.2ff, %.2ff }" % (x, z, r * .85) for x, z, r, _ in ROCKS if r > .19))
    if len(sys.argv) > sys.argv.index("--") + 2:
        import build_flow
        fields = build_flow.bake(sys.modules[__name__], sys.argv[sys.argv.index("--") + 2])
        pillow, spray = build_flow.pillows(sys.modules[__name__], fields)
        save(pillow, "brook_pillow")
        save(spray, "brook_spray")
    print("LUCENT_BROOK_OK")


if __name__ == "__main__":
    main()
