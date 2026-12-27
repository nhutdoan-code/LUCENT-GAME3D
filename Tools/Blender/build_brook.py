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
from build_environment import Builder, boulder, strip, unit_rows, UP

FROM, TO = 22.4, -9.7
POSTS = [(1, 10), (3, 10), (5, 10), (7, 10), (9, -8), (9, -6), (9, -4)]


def center(z):
    z = np.asarray(z, float)
    return 4 + .24 * np.sin(z * .62 + .8) + .12 * np.sin(z * 1.31) + .060 * np.maximum(z - 9, 0) ** 2 + .10 * np.maximum(-z, 0) ** 2


def slope(z):
    z = np.asarray(z, float)
    return .1488 * np.cos(z * .62 + .8) + .1572 * np.cos(z * 1.31) + .12 * np.maximum(z - 9, 0) - .20 * np.maximum(-z, 0)


def across(x, z):
    return (np.asarray(x, float) - center(z)) / np.sqrt(1 + slope(z) ** 2)


def place(s, z):
    """Diem cach tim suoi s met, tai hang z."""
    return center(z) + np.asarray(s, float) * np.sqrt(1 + slope(z) ** 2)


def bed(z):
    return -.15 - .0034 * (FROM - np.asarray(z, float))


def bank(z):
    return .62 + .09 * np.sin(np.asarray(z) * 1.3) + .06 * np.sin(np.asarray(z) * 2.9 + 1)


def height(x, z):
    d = np.abs(across(x, z))
    inside = (np.asarray(z) < FROM) & (np.asarray(z) > TO)
    ends = glade.smooth(0, 1.1, FROM - np.asarray(z, float)) * glade.smooth(0, 1.1, np.asarray(z, float) - TO)
    return np.where(inside, bed(z) * ends * (1 - glade.smooth(.15, bank(z), d)), 0.0)


def mud(z, s):
    return glade.smooth(.15, .45, np.sin(z * .9 + .6)) * glade.smooth(.35, .55, s) * (1 - glade.smooth(1.05, 1.22, s))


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
    zs = np.linspace(TO + .001, FROM - .001, 560)
    half = np.array([0, .07, .15, .21, .27, .33, .39, .45, .51, .57, .63, .70, .77, .83, .88])
    s = np.concatenate([-half[:0:-1], half])
    Z, S = np.meshgrid(zs, s, indexing="ij")
    X = place(S, Z)
    Y = height(X, Z)
    lumps = .5 * np.sin(X * 9 + 2 * np.sin(Z * 5)) * np.sin(Z * 11 + 1.5 * np.sin(X * 6)) + .5 * np.sin(X * 23 + Z * 7) * np.sin(Z * 19 - X * 5)
    Y = Y + .014 * lumps * glade.smooth(.05, .14, -Y)
    Y[:, 0] = Y[:, -1] = -.012
    sheet(b, np.stack([X, Y, Z], -1), np.full(X.shape + (4,), 255.0), np.stack([X, Z], -1), "Stone")
    return b


def water():
    b = Builder()
    zs = np.linspace(TO + .001, FROM - .001, 620)
    s = np.linspace(-.66, .66, 33)
    Z, S = np.meshgrid(zs, s, indexing="ij")
    X = place(S, Z)
    Y = bed(Z)
    raised = np.clip((height(X, Z) - Y) / .4, 0, 1)
    foam = np.zeros_like(X)
    for x, z, r in COBBLES:
        if float(height(x, z)) + r * .9 < bed(z) + .045:
            continue  # chim han duoi nuoc thi khong lam mat nuoc xao dong
        dx, dz = X - x, z - Z  # nuoc chay ve phia z nho
        foam = np.maximum(foam, .42 * np.exp(-(dx / (r * .55)) ** 2) * np.exp(-((dz - r) / (r * 1.1)) ** 2))
        foam = np.maximum(foam, .34 * np.exp(-((np.hypot(dx, dz) - r * 1.05) / .016) ** 2))
    way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs), np.diff(center(zs))))])
    C = np.stack([foam, 0 * X, raised, 0 * X + 1], -1) * 255
    sheet(b, np.stack([X, Y, Z], -1), C, np.stack([np.broadcast_to(way[:, None], X.shape), S], -1), "Water")
    return b


def cobbles():
    """Vi tri da cuoi: phan lon nho, nam duoi nuoc; vai hon nho len mat nuoc."""
    rng = random.Random(311)
    out = []
    for _ in range(5200):
        z, s = rng.uniform(TO + .3, FROM - .3), rng.gauss(0, .24)
        r = rng.choice([.015, .024, .03, .03, .04, .05, .07, .095]) * rng.uniform(.8, 1.25)
        x = float(place(s, z))
        # Cu hai met chua mot cho trong da de nhung binh tuoi, khop voi WaterCan.FindDip
        dip = abs(z - 2 * round(z / 2)) * math.sqrt(1 + float(slope(z)) ** 2)
        if dip < .30 + r and abs(s) < .38 + r and r > .017:
            continue
        if abs(s) > .56 or len(out) > 780 or any(math.hypot(x - a, z - c) < (r + q) * .92 for a, c, q in out):
            continue
        out.append((x, z, r))
    return out


COBBLES = cobbles()


def stones():
    rng = random.Random(9)
    b = Builder()
    for x, z, r in COBBLES:
        flat = rng.uniform(.5, .8)
        boulder(b, rng, (x, float(height(x, z)) + r * flat * .35, z), (r, r * flat, r * rng.uniform(.75, 1.05)), 1 if r < .045 else 2, moss=.25 if r > .06 else 0)
    # Hai dau: nuoc chui vao giua da phu reu o mep rung.
    for z0, way in ((FROM, -1), (TO, 1)):
        for s, back, r in ((-1.05, .1, .42), (1.10, .3, .36), (-.72, -.55, .24), (.74, -.35, .22), (-1.5, 1.1, .3), (1.6, 1.2, .26), (.05, -.62, .34)):
            z = z0 + way * back
            x = float(place(s, z)) if TO < z < FROM else float(place(s, z0) + (z - z0) * slope(z0))
            boulder(b, rng, (x, r * .22, z), (r, r * rng.uniform(.6, .8), r * rng.uniform(.8, 1)), 3, moss=.9)
    return b


def plants():
    """Co lach tung bui o mep nuoc, duong xi che hai dau suoi."""
    rng = random.Random(44)
    b = Builder()
    n = 0
    while n < 105:
        z, side = rng.uniform(TO + .5, FROM - .4), rng.choice([-1, 1])
        s = side * float(bank(z)) * rng.uniform(.72, 1.08)
        x = float(place(s, z))
        if mud(z, s) > .1 or math.sin(z * 1.9 + side) < -.25 or min(math.hypot(x - a, z - c) for a, c in POSTS) < .22:
            continue
        y = float(height(x, z))
        tone = np.array([88.0, 112, 48]) * rng.uniform(.8, 1.2)
        size = rng.uniform(.55, 1.0)
        for _ in range(rng.randint(11, 18)):
            yaw = rng.uniform(0, 6.283)
            glade.blade_strip(b, (x + math.sin(yaw) * .025, y - .01, z + math.cos(yaw) * .025), yaw, rng.uniform(.18, .38) * size, rng.uniform(.0032, .0055),
                              rng.uniform(1.1, 1.5), rng.uniform(.6, 1.7), tone * rng.uniform(.85, 1.15))
        n += 1
    for z0, way in ((FROM, -1), (TO, 1)):
        for _ in range(9):
            z = z0 + way * rng.uniform(-1.6, .7)
            s = rng.choice([-1, 1]) * rng.uniform(.75, 1.7)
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


def tracks():
    """Dau hai mong tren cac bai bun ben bo phai, di nguoc dong (ve phia z lon)."""
    zs = np.arange(-6.5, 21.5, .25)
    glade.HOOFS = np.stack([place(.80, zs), zs], -1)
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
    save(water(), "brook_water")
    solids.STONES.clear()
    save(stones(), "brook_stones")
    save(solids.clear(plants(), ("Foliage", "Plant")), "brook_plants")
    save(tracks(), "brook_tracks")
    print("LUCENT_BROOK_OK")


if __name__ == "__main__":
    main()
