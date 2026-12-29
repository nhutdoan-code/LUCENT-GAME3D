"""Tinh cho nam cua 16 mon do trong nam hom da: tha roi thang xuong cho toi khi cham da, chon huong nam thap va vung nhat.
Chay sau build_offering.py va build_keepsakes.py: python3 build_rests.py -- <thu muc .lmesh>. Bang in ra chep vao OfferingStone.cs."""
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_offering as off

THINGS = ["clover", "bilberry", "spruce", "pine", "fern", "birch", "forget", "stone"]
THINGS = THINGS + [t + "_back" for t in THINGS]
CELL = .002


def load(path):
    d = open(path, "rb").read(); v, nv, ns = struct.unpack("<iii", d[4:16]); o = 16; count = 0
    for _ in range(ns):
        l = struct.unpack("<i", d[o:o + 4])[0]; count += struct.unpack("<i", d[o + 4 + l:o + 8 + l])[0]; o += 8 + l
    P = np.frombuffer(d, "<f4", nv * 3, o).reshape(-1, 3).astype(float); o += nv * (24 + 4 + 8)
    if v == 3:
        o += nv * 32
    return P, np.frombuffer(d, "<i4", count, o).reshape(-1, 3)


def samples(P, F, gap):
    """Diem rai deu tren mat luoi, day hon gap."""
    out = [P]
    e = np.max([np.linalg.norm(P[F[:, i]] - P[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
    for n in (2, 4, 8, 16):
        k = (e > gap * n / 2) & (e <= gap * n) if n < 16 else e > gap * 8
        for a in range(n + 1):
            for b in range(n + 1 - a):
                w = np.array([a, b, n - a - b]) / n
                out.append(np.einsum("j,njk->nk", w, P[F[k]]))
    return np.concatenate(out)


def height_map(folder):
    P, F = load(os.path.join(folder, "offering_stone.lmesh"))
    S = samples(P, F, CELL * .8)
    n = int(1.7 / CELL); H = np.full((n, n), -1.)
    i = ((S[:, [0, 2]] + .85) / CELL).astype(int); k = ((i >= 0) & (i < n)).all(1)
    np.maximum.at(H, (i[k, 0], i[k, 1]), S[k, 1])
    return H


def at(H, x, z):
    i, j = ((x + .85) / CELL).astype(int), ((z + .85) / CELL).astype(int); n = len(H)
    ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
    return np.where(ok, H[np.clip(i, 0, n - 1), np.clip(j, 0, n - 1)], -1)


def yaw(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def lean():
    """Nghieng theo mat phang tren cua tang da: tra ve (truc x, z) do."""
    n = off.PLANES[0][0] / off.HALF; n = n / np.linalg.norm(n)
    return n


def main():
    folder = sys.argv[sys.argv.index("--") + 1]
    H = height_map(folder); n = lean()
    up = np.array([0, 1., 0]); ax = np.cross(up, n); s = np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    T = np.eye(3) + K + K @ K * (1 / (1 + n[1]))
    cups = np.array(off.CUPS)
    rests, over = [], []
    for thing in THINGS:
        P, F = load(os.path.join(folder, "keep_%s.lmesh" % thing)); S = samples(P, F, .003)
        half = np.linalg.norm(P[:, [0, 2]], axis=1).max(); row, mask = [], []
        for c, (cx, cz, r, _) in enumerate(cups):
            best = None
            flat = half > r * .92
            big = half > .12
            for a in np.arange(0, 2 * math.pi, math.pi / 18):
                Q = (S @ yaw(a).T) @ (T.T if flat else np.eye(3))
                for d in (np.linspace(0, .22, 12) if big else (0,)):
                    for b in (np.arange(0, 2 * math.pi, math.pi / 9) if big and d else (0,)):
                        x, z = cx + d * math.cos(b), cz + d * math.sin(b)
                        h = at(H, Q[:, 0] + x, Q[:, 2] + z)
                        on = h > .30
                        if big and on.mean() < .72:
                            continue
                        gap = h - Q[:, 1]; y = gap[h > .1].max()
                        others = 0
                        for m, (ox, oz, rr, _) in enumerate(cups):
                            if m != c and (np.hypot(Q[:, 0] + x - ox, Q[:, 2] + z - oz) < max(rr * .8, .062)).any():
                                others |= 1 << m
                        near = (np.abs(gap - y) < .004).mean()          # cham duoc nhieu thi vung
                        cost = y + .02 * bin(others).count("1") - .01 * near + (.15 * d if big else 0)
                        if best is None or cost < best[0]:
                            best = (cost, x, y, z, math.degrees(a), others, flat)
            _, x, y, z, a, others, flat = best
            row.append("%.3ff, %.4ff, %.3ff, %.0ff, %df" % (x, y + .0005, z, a, flat)); mask.append(others)
        rests.append(row); over.append(mask)
        print("%-14s ban kinh %.3f" % (thing, half), ["y %s che %s" % (r.split(",")[1].strip(), bin(m)) for r, m in zip(row, mask)], flush=True)
    print("Up = (%.4f, %.4f, %.4f)" % tuple(n))
    print("RESTS"); print(",\n".join("            { " + ", ".join("{ " + r + " }" for r in row) + " }" for row in rests))
    print("OVER"); print(",\n".join("            { " + ", ".join(map(str, m)) + " }" for m in over))


if __name__ == "__main__":
    main()
