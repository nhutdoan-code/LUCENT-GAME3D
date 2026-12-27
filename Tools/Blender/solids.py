"""Khong de vat nay xuyen qua vat khac.
Ghi lai moi vat cung (than cay, da, khuc go), roi bo di tung nhanh, tung la, tung ngon co dam vao chung."""
import math

import numpy as np

STONES = []        # (tam, ban kinh 3 truc)
LOGS = []          # (dau, cuoi, r dau, r cuoi)
TRUNKS = []        # (x, z, y goc, nghieng dx/dy, dz/dy, [ban kinh theo do cao moi 0.1 m])
STEP = 0.1


def trunk_profile(bark):
    """Ban kinh than do tu chinh model, tu mat dat len 2.4 m."""
    y = np.round(bark[:, 1] / .04).astype(int)
    r = np.hypot(bark[:, 0], bark[:, 2])
    rings = [(k * .04, np.percentile(r[y == k], 75)) for k in np.unique(y) if (y == k).sum() >= 5 and k * .04 < 4]
    h, q = np.array(rings).T
    return np.interp(np.arange(25) * STEP, h, q)


def inside(p, margin=0.0):
    """p: (n, 3). Tra ve mat na diem nam trong vat cung."""
    hit = np.zeros(len(p), bool)
    if not len(p):
        return hit
    lo, hi = p.min(0) - 1, p.max(0) + 1
    for x, z, y0, tx, tz, prof in TRUNKS:
        if not (lo[0] < x < hi[0] and lo[2] < z < hi[2]):
            continue
        h = p[:, 1] - y0
        r = np.interp(h, np.arange(len(prof)) * STEP, prof)
        hit |= (h > -.4) & (np.hypot(p[:, 0] - x - tx * h, p[:, 2] - z - tz * h) < r + margin)
    for c, r in STONES:
        if np.all(c > lo - r) and np.all(c < hi + r):
            hit |= (((p - c) / (r * .93 + margin)) ** 2).sum(1) < 1
    for a, b, r0, r1 in LOGS:
        d = b - a
        t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
        hit |= np.linalg.norm(p - a - t[:, None] * d, axis=1) < r0 + (r1 - r0) * t + margin
    return hit


def clear(b, mats, margin=0.004):
    """Bo nhung manh lien nhau (mot la, mot nhanh) co cham vat cung. Than, da, go giu nguyen."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    P = np.concatenate(b.P)
    gone = total = 0
    for mat in mats:
        if mat not in b.F:
            continue
        F = np.concatenate(b.F[mat])
        used = np.unique(F)
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
        n, part = connected_components(coo_matrix((np.ones(len(e), "u1"), (e[:, 0], e[:, 1])), (len(P), len(P))), False)
        bad = np.zeros(n, bool)
        # Thu ca dinh, trung diem canh va tam tam giac de manh dai khong lot qua
        for q, owner in ((P[used], part[used]), (P[F].mean(1), part[F[:, 0]]), ((P[F[:, 0]] + P[F[:, 2]]) / 2, part[F[:, 0]]), ((P[F[:, 0]] + P[F[:, 1]]) / 2, part[F[:, 0]])):
            for s in range(0, len(q), 60000):
                bad[owner[s:s + 60000][grid_hits(q[s:s + 60000], margin)]] = True
        keep = ~bad[part[F[:, 0]]]
        ids = np.unique(part[used])
        gone, total = gone + int(bad[ids].sum()), total + len(ids)
        b.F[mat] = [F[keep]]
    print("LUCENT don va cham: bo %d / %d manh" % (gone, total))
    return b


def grid_hits(p, margin):
    """Chia o 4 m de khong phai xet moi vat voi moi diem."""
    hit = np.zeros(len(p), bool)
    cell = np.floor(p[:, [0, 2]] / 4).astype(int)
    key = cell[:, 0] * 10007 + cell[:, 1]
    order = np.argsort(key)
    for group in np.split(order, np.nonzero(np.diff(key[order]))[0] + 1):
        hit[group] = inside(p[group], margin)
    return hit
