"""Tang da lom (alvkvarn) ngoai san: da granit bang ha mang toi, mat tren kha phang, nam hom tron do nguoi xua mai.
Chay: python3 build_offering.py -- <thu muc .lmesh>
Goc toa do o giua tang da, y = 0 la mat dat. Vi tri, huong va bang CUPS phai khop voi OfferingStone.cs (chuong trinh in ra bang)."""
import math
import os
import sys

import numpy as np
from scipy.spatial import Delaunay

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env

HALF = np.array([.70, .61, .45])        # nua dai, he so cao, nua rong
LIFT = .035
# hom: x, z, ban kinh, sau (met). To nho khong deu, hoi lech, nhu hom that (3 toi 12 cm).
CUPS = [(-.245, .030, .080, .050), (.015, -.095, .066, .043), (.115, .105, .056, .036), (.285, -.035, .070, .044), (-.070, .175, .041, .025)]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


TABLE = np.random.default_rng(11).random(4096)


def noise(p, f, seed=0):
    """Nhieu gia tri 3 chieu, 0..1."""
    q = p * f + seed * 17.13
    i = np.floor(q).astype(np.int64); t = q - i; t = t * t * t * (t * (t * 6 - 15) + 10)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = ((i[..., 0] + a) * 73856093 ^ (i[..., 1] + b) * 19349663 ^ (i[..., 2] + c) * 83492791) & 4095
                out = out + TABLE[h] * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
    return out


def fbm(p, f, n, seed=0):
    return sum(noise(p, f * 2.07 ** k, seed + k) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))


rng = np.random.default_rng(6)
PLANES = [(unit(np.array([.045, 1.0, .055])), .62, .07)]
for k in range(8):                       # cac mat vo quanh hong, goc da mon tron
    a = 2 * math.pi * k / 8 + rng.uniform(-.28, .28)
    PLANES.append((unit(np.array([math.cos(a), rng.uniform(-.05, .42), math.sin(a)])), rng.uniform(.78, .93), rng.uniform(.04, .09)))


def crack(x, z):
    """Khe nut do bang gia, chay cheo qua mot goc: khoang cach toi khe."""
    t = x * .50 + z * .866
    s = x * .866 - z * .50
    way = .33 + .028 * np.sin(t * 9 + .6) + .010 * np.sin(t * 27) + .004 * np.sin(t * 71)
    return np.abs(s - way)


def surface(uv, bare=False):
    r = np.linalg.norm(uv, axis=1); th = np.arctan2(uv[:, 1], uv[:, 0])
    ph = np.radians(116) * r
    d = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], 1)
    p = d * (1 + .16 * (fbm(d, 1.3, 2, 3) - .5))[:, None]
    for n, limit, soft in PLANES:
        over = p @ n - limit
        cut = np.where(over > soft, over, np.where(over > -soft, (over + soft) ** 2 / (4 * soft), 0))
        p = p - np.outer(cut, n)
    p = p * HALF + np.array([0, LIFT, 0])
    n0 = unit(p / HALF ** 2 + np.array([0, .3, 0]))
    top = smooth(.72, .95, d[:, 1] * 1.25)
    p = p + n0 * ((fbm(p, 4.2, 3, 9) - .5) * .034 + (fbm(p, 26, 3, 14) - .5) * .0055)[:, None]
    # vet xuoc bang ha: song song, rat nong, chi o mat tren
    s = p[:, 0] * .34 + p[:, 2] * .94
    p[:, 1] -= top * .0011 * np.maximum(0, np.sin(s * 160 + 3 * noise(p, 3, 5))) ** 4 * noise(p * [1, 1, 1], 5, 31)
    if bare:
        return p
    c = crack(p[:, 0], p[:, 2])
    p[:, 1] -= .020 * np.exp(-(c / .0042) ** 2) * smooth(.12, .22, p[:, 1])
    for x, z, rad, deep in CUPS:
        e = np.hypot(p[:, 0] - x, p[:, 2] - z) / (rad * (1 + .05 * np.sin(3 * np.arctan2(p[:, 2] - z, p[:, 0] - x) + x * 40)))
        bowl = np.where(e < 1, np.clip(1 - e ** 2, 0, 1) ** 1.15, 0) * deep
        lip = .0022 * np.exp(-((e - 1.10) / .16) ** 2)      # mieng hom mon tron, hoi trung xuong
        p[:, 1] -= bowl + lip
    return p


def cup_near(p):
    return np.min([np.hypot(p[:, 0] - x, p[:, 2] - z) / r for x, z, r, _ in CUPS], 0)


def moss_mask(p, n):
    away = smooth(-.10, .55, p[:, 2] * .8 + p[:, 0] * .45)      # phia khuat nang am hon
    low = 1 - smooth(.02, .30, p[:, 1])
    m = fbm(p, 7.5, 4, 41) + .16 * away + .20 * low * smooth(-.2, .3, n[:, 1]) - .10
    m = m + .10 * np.exp(-(crack(p[:, 0], p[:, 2]) / .02) ** 2)
    m = m + .07 * (noise(p, 85, 47) - .5) + .05 * (noise(p, 190, 48) - .5)
    return smooth(.53, .66, m) * smooth(1.25, 1.75, cup_near(p)) * smooth(-.25, .15, n[:, 1])


def grid():
    g = .0086
    def lattice(step, seed):
        k = np.arange(-1.02, 1.02, step)
        a, b = np.meshgrid(k, k * .866)
        a = a + (np.arange(len(k)) % 2)[:, None] * step / 2
        q = np.stack([a.ravel(), b.ravel() * 1.0], 1)
        return q + np.random.default_rng(seed).uniform(-.18, .18, q.shape) * step
    big = lattice(g, 1); big = big[np.linalg.norm(big, axis=1) < 1 - g * .7]
    P = surface(big, True)
    close = lambda P: (cup_near(P) < 1.35) | (crack(P[:, 0], P[:, 2]) < .013) & (P[:, 1] > .10)
    keep = big[~(close(P) & (P[:, 1] > .1))]
    fine = lattice(g * .40, 2); fine = fine[np.linalg.norm(fine, axis=1) < .75]
    Pf = surface(fine, True); fine = fine[close(Pf) & (Pf[:, 1] > .1)]
    a = np.linspace(0, 2 * math.pi, int(2 * math.pi / g))[:-1]
    return np.concatenate([keep, fine, np.stack([np.cos(a), np.sin(a)], 1)])


def normals(uv, f):
    e = 6e-4
    du = f(uv + [e, 0]) - f(uv - [e, 0]); dv = f(uv + [0, e]) - f(uv - [0, e])
    n = unit(np.cross(dv, du))
    return n


def lichen(p, seed, count, size):
    """Dia y vo cung: tung vet tron mep luon song, giua sam hon vien."""
    r = np.random.default_rng(seed); out = np.zeros(len(p)); rim = np.zeros(len(p))
    pick = p[(p[:, 1] > .08)]
    for _ in range(count):
        c = pick[r.integers(len(pick))]; s = r.uniform(*size)
        d = np.linalg.norm(p - c, axis=1) / s + .55 * (fbm(p, 38, 2, seed + 3) - .5)
        out = np.maximum(out, 1 - smooth(.86, 1.0, d)); rim = np.maximum(rim, np.exp(-((d - .86) / .10) ** 2))
    return out, rim


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    uv = grid(); tri = Delaunay(uv).simplices
    n = normals(uv, surface); p = surface(uv)
    if (n[np.argmin(np.linalg.norm(uv, axis=1))][1]) < 0:
        n = -n
    m = moss_mask(p, n)


    def raised(q):
        s = surface(q); k = moss_mask(s, np.tile([0, 1.0, 0], (len(s), 1)) if len(s) != len(n) else n)
        h = k * (.0035 + .010 * fbm(s, 30, 3, 51) ** 1.5 + .0035 * noise(s, 150, 7))
        return s + n * h[:, None]
    P = raised(uv); N = normals(uv, raised); N = np.where(((N * n).sum(1) < 0)[:, None], -N, N)
    f = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    flip = (f * n[tri[:, 0]]).sum(1) < 0
    tri[flip] = tri[flip][:, [0, 2, 1]]
    tri = tri[P[tri][:, :, 1].max(1) > -.06]
    # mau da: xam am, vet sam vi mua, dia y
    c = np.array([140., 133, 122]) * (.78 + .40 * fbm(P, 5, 4, 61))[:, None]
    c = c * (1 - .20 * smooth(.50, .72, fbm(P * [3, .7, 3], 6, 3, 71)) * smooth(.75, .2, n[:, 1]))[:, None]   # vet nuoc chay tren hong
    stain = smooth(.40, .62, fbm(P, 9, 4, 43) + .22 * (1 - smooth(.0, .22, P[:, 1])) + .55 * m)          # tao luc va mun bam quanh dam reu, sat dat
    c = c * (1 - (np.array([.40, .22, .62]) * .8)[None] * (stain * .50 * smooth(1.05, 1.5, cup_near(P)))[:, None])
    vein = np.exp(-((P @ unit(np.array([.55, .30, .78])) - .07 + .012 * np.sin(P[:, 0] * 14)) / .0065) ** 2)
    c = c + (np.array([196, 188, 176]) - c) * (vein * .75)[:, None]
    dry = smooth(1.05, 1.35, cup_near(P))
    for seed, count, size, col, amount in ((81, 26, (.018, .065), (170, 176, 158), .80), (82, 16, (.012, .040), (146, 152, 84), .85), (83, 14, (.010, .034), (66, 66, 64), .75), (84, 7, (.006, .016), (188, 122, 46), .85)):
        k, rim = lichen(P, seed, count, size)
        grain = .70 + .45 * noise(P, 240, seed)
        c = c + (np.array(col, float) * grain[:, None] * (1 + .14 * rim)[:, None] - c) * (k * amount * dry)[:, None]
    e = cup_near(P)
    inside = 1 - smooth(.80, 1.10, e)
    c = c * (1 - inside * .10)[:, None] + np.array([10., 4, -4]) * inside[:, None]                              # long hom nhan, am mau
    c = c * (1 - .30 * np.exp(-((e - .62) / .10) ** 2) * inside * (.6 + .4 * noise(P, 60, 3)))[:, None]         # ngan nuoc can
    ao = 150 + 105 * smooth(-.02, .16, P[:, 1])
    ao = ao * (1 - .32 * (1 - smooth(0, .95, e))) * (1 - .55 * np.exp(-(crack(P[:, 0], P[:, 2]) / .005) ** 2) * (P[:, 1] > .1))
    green = np.array([112., 106, 104]) * (.72 + .55 * fbm(P, 16, 3, 91))[:, None] * np.where(noise(P, 6, 93)[:, None] > .62, [1.12, 1.04, .82], [1, 1, 1])
    b = env.Builder()
    mossy = m[tri].mean(1) > .34
    b.add(P, N, np.concatenate([np.clip(c, 0, 255), ao[:, None]], 1), tri[~mossy], P[:, [0, 2]], "Boulder")
    b.add(P, N, np.concatenate([np.clip(green, 0, 255), (ao * (.80 + .20 * noise(P, 90, 2)))[:, None]], 1), tri[mossy], P[:, [0, 2]], "Moss")
    # ngon reu: tung soi nho dung len, de mep dam reu khong phang li
    r = np.random.default_rng(5); T = tri[mossy]
    area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
    pick = r.choice(len(T), 18000, p=area / area.sum()); w = r.dirichlet((1, 1, 1), len(pick))
    at = np.einsum("nk,nkj->nj", w, P[T[pick]]); up = unit(np.einsum("nk,nkj->nj", w, N[T[pick]]) + r.normal(0, .38, (len(pick), 3)) + [0, .35, 0])
    side = unit(np.cross(up, r.normal(0, 1, (len(pick), 3)))); tall = r.uniform(.003, .0080, len(pick))[:, None]; wide = r.uniform(.0007, .0013, len(pick))[:, None]
    A = at - up * .001 - side * wide; B = at - up * .001 + side * wide; C = at + up * tall
    Q = np.stack([A, B, C], 1).reshape(-1, 3); k = np.arange(len(Q)).reshape(-1, 3)
    nn = np.repeat(unit(np.einsum("nk,nkj->nj", w, N[T[pick]]) + up * .5), 3, 0)
    col = np.repeat(np.array([128., 134, 112]) * r.uniform(.75, 1.25, len(pick))[:, None], 3, 0)
    al = np.tile([150., 150, 255], len(pick))[:, None]
    b.add(Q, nn, np.concatenate([np.clip(col, 0, 255), al], 1), np.concatenate([k, k[:, [0, 2, 1]]]), Q[:, [0, 2]], "Moss")
    b.write(os.path.join(out, "offering_stone.lmesh")) 
    # mat nuoc trong hom: dia ban kinh 1, mau xanh la la do sau
    d = env.Builder(); ring = 28
    a = np.linspace(0, 2 * math.pi, ring, endpoint=False)
    V = np.concatenate([[[0, 0, 0]], np.stack([np.cos(a), a * 0, np.sin(a)], 1) * .94, np.stack([np.cos(a), a * 0, np.sin(a)], 1)])
    F = [(0, 1 + (i + 1) % ring, 1 + i) for i in range(ring)]
    for i in range(ring):
        j = (i + 1) % ring; F += [(1 + i, 1 + j, 1 + ring + j), (1 + i, 1 + ring + j, 1 + ring + i)]
    deep = np.concatenate([[90], np.full(ring, 40), np.full(ring, 0)]).astype(float)
    d.add(V, [0, 1, 0], np.stack([deep * 0, deep, deep * 0, deep * 0 + 255], 1), np.array(F), V[:, [0, 2]] * .05, "Cup")
    d.write(os.path.join(out, "offering_water.lmesh")) 
    print("LUCENT_OFFERING tam giac %d, cao %.3f, dai %.2f rong %.2f (tren mat dat)" % (sum(len(x) for L in b.F.values() for x in L), P[:, 1].max(), *(np.ptp(P[P[:, 1] > 0][:, k]) for k in (0, 2))))
    for x, z, rad, dp in CUPS:
        near = np.hypot(P[:, 0] - x, P[:, 2] - z)
        bottom = P[np.argmin(near), 1]; lip = P[(near > rad * 1.0) & (near < rad * 1.12)][:, 1]
        print("    { %.3ff, %.3ff, %.3ff, %.4ff, %.4ff }, // day %.3f, mieng thap nhat %.3f, cao nhat %.3f" % (x, z, rad, bottom, lip.min() - bottom, bottom, lip.min(), lip.max()))
    print("reu %.0f%% dien tich" % (100 * area.sum() / np.linalg.norm(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]), axis=1).sum()))


if __name__ == "__main__":
    main()
