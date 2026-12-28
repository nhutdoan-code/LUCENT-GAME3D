"""Doi tay nguoi choi: ban tay lay tu than nguoi co so cua MakeHuman (CC0, 2020, Data Collection AB, Joel Palmius, Jonas Hauquier),
uon tung khop theo tu the, chia min, roi them nep gap, gan, mong. Ong tay ao len dung rieng.
python3 build_hands.py -- <thu muc co base.obj, default.mhskel, default_weights.mhw> <thu muc .lmesh> <thu muc anh>
He truc ban tay trai: goc o co tay, z huong ra dau ngon, y la phia mu ban tay, x la phia ngon cai. Tay phai la anh guong."""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env

SCALE = .1  # don vi cua MakeHuman la decimet


def load(folder):
    V, F, group = [], [], None
    for line in open(os.path.join(folder, "base.obj")):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(q) for q in p[1:4]])
        elif p[0] == "g":
            group = p[1]
        elif p[0] == "f" and group == "body":
            F.append([int(q.split("/")[0]) - 1 for q in p[1:5]])
    V, F = np.array(V) * SCALE, np.array(F)
    skeleton = json.load(open(os.path.join(folder, "default.mhskel")))
    weights = json.load(open(os.path.join(folder, "default_weights.mhw")))["weights"]
    joint = {k: V[ids].mean(0) for k, ids in skeleton["joints"].items()}
    bones = {k: (joint[b["head"]], joint[b["tail"]], b["parent"]) for k, b in skeleton["bones"].items()}
    names = [k for k in bones if k.endswith(".L") and (k.startswith("finger") or k.startswith("metacarpal") or k.startswith("wrist") or k.startswith("lowerarm"))]
    W = np.zeros((len(V), len(names)))
    for n, k in enumerate(names):
        for i, w in weights.get(k, []):
            W[i, n] = w
    keep = W.sum(1) > .5
    faces = F[keep[F].all(1)]
    used = np.unique(faces)
    back = np.full(len(V), -1)
    back[used] = np.arange(len(used))
    W = W[used] / W[used].sum(1, keepdims=True)
    # Khung ban tay: z tu co tay toi khop ngon giua, x sang phia ngon tro
    wrist = bones["wrist.L"][0]
    k2, k3, k5 = (bones["finger%d-1.L" % n][0] for n in (2, 3, 5))
    z = k3 - wrist
    z /= np.linalg.norm(z)
    x = k2 - k5
    x -= z * (x @ z)
    x /= np.linalg.norm(x)
    y = -np.cross(z, x)  # Unity dung he truc tay trai, nen doi mot truc cho dung ban tay trai
    R = np.stack([x, y, z])
    to = lambda p: (np.asarray(p) - wrist) @ R.T
    return to(V[used]), back[faces][:, ::-1], W, names, {k: (to(bones[k][0]), to(bones[k][1]), bones[k][2]) for k in names}


def turn(axis, degrees):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(degrees)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def pose(V, W, names, bones, bends):
    """bends: {xuong: ma tran xoay quanh dau xuong, trong khung ban tay}. Tra ve dinh da uon va ma tran tung xuong."""
    M = {}

    def world(k):
        if k in M:
            return M[k]
        head, _, parent = bones[k]
        up = world(parent) if parent in bones else np.eye(4)
        T = np.eye(4)
        R = bends.get(k, np.eye(3))
        T[:3, :3], T[:3, 3] = R, head - R @ head
        M[k] = up @ T
        return M[k]

    out = np.zeros_like(V)
    H = np.concatenate([V, np.ones((len(V), 1))], 1)
    for n, k in enumerate(names):
        out += W[:, n:n + 1] * (H @ world(k).T)[:, :3]
    return out, M


def subdivide(P, F):
    """Chia min Catmull - Clark. P gom ca vi tri lan cac so lieu kem theo."""
    n = len(P)
    face = P[F].mean(1)
    e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1)
    edges, which, count = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    which = which.ravel()
    owner = np.repeat(np.arange(len(F)), 4)
    around = np.zeros((len(edges), P.shape[1]))
    np.add.at(around, which, face[owner])
    middle = P[edges].mean(1)
    border = count == 1
    edge = np.where(border[:, None], middle, (P[edges].sum(1) + around) / 4)
    q, r, k = np.zeros_like(P), np.zeros_like(P), np.zeros(n)
    np.add.at(q, F.ravel(), np.repeat(face, 4, 0))
    np.add.at(k, F.ravel(), 1)
    ends = np.zeros(n)
    for s in (0, 1):
        np.add.at(r, edges[:, s], middle)
        np.add.at(ends, edges[:, s], 1)
    k = np.maximum(k, 1)[:, None]
    new = (q / k + 2 * r / np.maximum(ends, 1)[:, None] + (k - 3) * P) / k
    rim = np.zeros(n, bool)
    rim[edges[border]] = True
    acc = np.zeros_like(P)
    for s in (0, 1):
        np.add.at(acc, edges[border][:, s], P[edges[border][:, 1 - s]])
    new[rim] = .75 * P[rim] + .125 * acc[rim]
    a = F
    em = n + len(F) + which.reshape(-1, 4)
    c = n + np.arange(len(F))
    out = np.stack([np.stack([a[:, i], em[:, i], c, em[:, i - 1]], 1) for i in range(4)], 1).reshape(-1, 4)
    return np.concatenate([new, face, edge]), out


def normals(P, F):
    n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]])
    N = np.zeros_like(P)
    for i in range(4):
        np.add.at(N, F[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


FINGERS = (2, 3, 4, 5)


def flex(bones, finger, angles, spread=0.0, roll=0.0):
    """Gap mot ngon: goc o ba khop (do). spread: xoe sang phia ngon cai."""
    out = {}
    for j, degrees in enumerate(angles):
        head, tail, _ = bones["finger%d-%d.L" % (finger, j + 1)]
        d = (tail - head) / np.linalg.norm(tail - head)
        R = turn(np.cross(d, [0, -1.0, 0]), degrees)
        if j == 0:
            R = R @ turn([0, 1, 0], spread) @ turn(d, roll)
        out["finger%d-%d.L" % (finger, j + 1)] = R
    return out


def owned(W, names, finger, joint=None):
    keys = [n for n, k in enumerate(names) if k.startswith("finger%d-" % finger) and (joint is None or k.endswith("-%d.L" % joint))]
    return W[:, keys].sum(1) > .5


BAR = .0066           # ban kinh quai binh cong mot chut
BAR_AT = np.array([0, -.0235, .0860])  # mot diem tren tim quai, trong khung ban tay
BAR_WAY = np.array([1, 0, .20]) / math.hypot(1, .20)  # quai nam ngang long ban tay, chech theo goc cac ngon


def to_bar(P):
    """Khoang cach toi tim quai va goc quanh quai."""
    q = P - BAR_AT
    q = q - np.outer(q @ BAR_WAY, BAR_WAY)
    side = np.cross(BAR_WAY, [0, 1, 0])
    return np.linalg.norm(q, axis=1), np.arctan2(q[:, 1], q @ side)


def grip(V, F, W, names, bones):
    """Nam quai binh: moi ngon khep toi khi vua cham quai, dau ngon khong an vao long ban tay."""
    palm = ~np.any([owned(W, names, n) for n in (1, 2, 3, 4, 5)], 0) & (V[:, 2] > .02)
    bends = {}
    # Xuong ban tay khum nhe
    bends["metacarpal4.L"] = turn([1, 0, 0], 7) @ turn([0, 0, 1], -4)
    bends["metacarpal3.L"] = turn([1, 0, 0], 4)
    base, _ = pose(V, W, names, bones, bends)
    N = normals(base, F)
    from scipy.spatial import cKDTree
    tree = cKDTree(base[palm])
    for n, spread in zip(FINGERS, (-5, 0, 5, 11)):
        mine = owned(W, names, n)
        ends = owned(W, names, n, 2) | owned(W, names, n, 3)
        best = None
        for a in range(8, 66, 6):
            for b in range(50, 113, 4):
                for c in (18, 30, 42, 54, 66):
                    P, _ = pose(V, W, names, bones, {**bends, **flex(bones, n, (a, b, c), spread)})
                    q = P[mine]
                    away, around = to_bar(q)
                    if away.min() < BAR - .0008:  # thit dau ngon lun nhe
                        continue
                    d, i = tree.query(P[ends])
                    into = ((P[ends] - base[palm][i]) * N[palm][i]).sum(1)
                    if len(into) and (into[d < .012] < .0005).any():
                        continue
                    touch = np.exp(-((away - BAR) / .003) ** 2).sum()
                    round_ = np.unique(np.floor((around[away < BAR + .004] + np.pi) * 3)).size
                    score = touch + 6 * round_
                    if best is None or score > best[0]:
                        best = (score, (a, b, c))
        print("ngon", n, best)
        bends.update(flex(bones, n, best[1], spread))
    # Ngon cai vong qua, ap len ngon tro
    bends["finger1-1.L"] = turn([0, 1, 0], -18) @ turn([0, 0, 1], 38) @ turn([1, 0, 0], 10)
    d = bones["finger1-2.L"]
    e = bones["finger1-3.L"]
    bends["finger1-2.L"] = turn([.35, .75, .15], -26)
    bends["finger1-3.L"] = turn([.35, .75, .15], -34)
    return bends


def open_palm(bones):
    """Ngua tay do mot mon do: cac ngon hoi khum, ngon cai mo ra."""
    b = {"metacarpal4.L": turn([1, 0, 0], 5), "metacarpal3.L": turn([1, 0, 0], 2)}
    for n, a, s in ((2, (9, 13, 9), -4), (3, (12, 15, 10), 0), (4, (15, 18, 11), 5), (5, (19, 21, 13), 11)):
        b.update(flex(bones, n, a, s))
    b["finger1-1.L"] = turn([0, 1, 0], -4) @ turn([0, 0, 1], 26)
    b["finger1-2.L"] = turn([.35, .75, .15], -8)
    b["finger1-3.L"] = turn([.35, .75, .15], -12)
    return b


def touch(bones):
    """Dua hai dau ngon toi cham nhe vao cau hat."""
    b = {}
    for n, a, s in ((2, (24, 20, 12), -1), (3, (34, 30, 18), 0), (4, (46, 44, 24), 3), (5, (52, 48, 26), 8)):
        b.update(flex(bones, n, a, s))
    b["finger1-1.L"] = turn([0, 1, 0], -24) @ turn([0, 0, 1], 20) @ turn([1, 0, 0], 12)
    b["finger1-2.L"] = turn([.35, .75, .15], -14)
    b["finger1-3.L"] = turn([.35, .75, .15], -16)
    return b


SKIN = np.array([206, 160, 134.])


def near_line(P, points):
    """Khoang cach trong mat phang xz toi mot duong gap khuc, va vi tri 0..1 doc duong."""
    best, along = np.full(len(P), 9.0), np.zeros(len(P))
    q = np.asarray(points, float)
    for i, (a, b) in enumerate(zip(q[:-1], q[1:])):
        d = b - a
        t = np.clip(((P[:, [0, 2]] - a) @ d) / (d @ d), 0, 1)
        r = np.linalg.norm(P[:, [0, 2]] - a - t[:, None] * d, axis=1)
        m = r < best
        best[m], along[m] = r[m], (i + t[m]) / (len(q) - 1)
    return best, along


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def detail(P, N, rest, RN, W, names, bones, bends):
    """Nep khop, gan, mach mau, chi tay, mong tay. Tinh tren ban tay duoi thang roi chuyen sang tu the da uon."""
    lift, tint = np.zeros(len(P)), np.tile(SKIN, (len(P), 1))
    gloss = np.full(len(P), .30)
    back, palm = smooth(.15, .55, RN[:, 1]), smooth(.10, .55, -RN[:, 1])
    tint += palm[:, None] * np.array([12, 2, 2.]) + (back * .35)[:, None] * np.array([-10, -9, -8.])
    groove = np.zeros(len(P))
    mottle = sum(np.sin(rest @ np.array(k) + f) for k, f in (((190, 60, 140), 1), ((-120, 170, 210), 2), ((260, -90, -180), 4))) / 3
    tint += mottle[:, None] * np.array([5, -3, -3.])
    for n in (1, 2, 3, 4, 5):
        mine = np.clip(owned(W, names, n).astype(float), 0, 1)
        for j in (1, 2, 3):
            head, tail, _ = bones["finger%d-%d.L" % (n, j)]
            d = (tail - head) / np.linalg.norm(tail - head)
            s = (rest - head) @ d
            wide = np.linalg.norm(rest - head - s[:, None] * d, axis=1) < .017
            near = np.exp(-(s / .0085) ** 2) * wide
            if j == 1 and n > 1:  # khop dot: hong hon, da cang
                tint += (near * back)[:, None] * np.array([7, -7, -6.])
                continue
            if j == 1:
                continue
            straight = 1 - .75 * min(1, np.degrees(np.arccos(np.clip((np.trace(bends.get("finger%d-%d.L" % (n, j), np.eye(3))) - 1) / 2, -1, 1))) / 60)
            fold = np.exp(-(s / (.0042 if j == 2 else .0026)) ** 2) * wide * back * mine
            bow = s + 26 * ((rest - head) @ np.cross(d, [0, 1, 0])) ** 2 * np.sign(s) + .0005 * np.sin(rest[:, 0] * 700 + n * 2)  # nep cong hinh ngoac
            wave = smooth(.35, .95, .5 + .5 * np.cos(bow / (.0023 if j == 2 else .0018) * 2 * np.pi)) * (.6 + .4 * np.sin(s * 2900 + n))
            lift -= fold * wave * .00034 * straight
            groove += fold * wave * (.12 + .26 * straight)
            tint += (np.exp(-(s / .007) ** 2) * wide * back * mine)[:, None] * np.array([6, -8, -7.])
            line = (np.exp(-((s + .0006 * np.sin(rest[:, 0] * 500)) / .0008) ** 2) + .6 * np.exp(-((s - .0026) / .0006) ** 2)) * wide * palm * mine
            lift -= line * .00045
            groove += line * .55
        head, tail, _ = bones["finger%d-3.L" % n]
        length = np.linalg.norm(tail - head)
        d = (tail - head) / length
        a = (rest - head) @ d / length
        tint += (smooth(.35, 1.0, a) * mine * palm)[:, None] * np.array([12, -8, -6.])
        # Mong: phan mat lung dot cuoi
        up = RN[owned(W, names, n, 3) & (a > .55)]
        side = np.cross(d, [0, 1, 0]) if n > 1 else np.cross(d, NAIL_UP)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        up = up * np.sign(up @ (np.array([0, 1, 0]) if n > 1 else NAIL_UP))
        q = rest - head
        across, high = q @ side, RN @ up
        half = .0066 if n == 1 else .0056 if n < 5 else .0046
        # Goc mong tron, hai canh song song
        inside = smooth(.30, .42, high) * smooth(half + .0004, half - .0004, np.abs(across)) * smooth(-.03, .03, a - (.46 + .10 * (across / half) ** 2)) * mine
        edge = smooth(1.00, 1.05, a)
        plate = np.array([222, 172, 156.]) * (1 - edge[:, None]) + np.array([226, 214, 196.]) * edge[:, None]
        moon = smooth(.10, .0, a - (.53 + .06 * (across / half) ** 2))
        plate = plate + moon[:, None] * np.array([10, 14, 14.])
        rim = np.exp(-((np.abs(across) - half) / .0006) ** 2) * smooth(.25, .4, high) * (a > .45) * mine + np.exp(-((a - .46 - .10 * (across / half) ** 2) / .035) ** 2) * (np.abs(across) < half) * smooth(.3, .4, high) * mine
        tint = tint * (1 - inside[:, None]) + plate * inside[:, None]
        lift += inside * .00022 - rim * .00030
        groove += rim * .9
        gloss = gloss * (1 - inside) + .85 * inside
    k = {n: bones["finger%d-1.L" % n][0] for n in FINGERS}
    dorsum = back * smooth(.112, .085, rest[:, 2]) * smooth(-.09, -.03, rest[:, 2])
    for n in FINGERS:  # gan duoi ngon
        r, t = near_line(rest, [(-.002 + .15 * k[n][0], .004), (k[n][0] * .62, .05), (k[n][0], k[n][2] - .004)])
        lift += np.exp(-(r / .0024) ** 2) * dorsum * .00055 * smooth(0, .3, t)
    for path in ([(-.012, -.05), (-.020, .010), (-.026, .040), (-.022, .066), (-.028, .084)], [(-.022, .066), (-.012, .080), (-.010, .090)],
                 [(.010, -.04), (.012, .012), (.002, .040), (.010, .062), (.014, .084)], [(.002, .040), (-.026, .050)], [(.012, .012), (.027, .030), (.034, .044)]):
        r, t = near_line(rest, path)
        v = np.exp(-(r / .0019) ** 2) * dorsum * (.65 + .35 * np.sin(t * 9 + 1))
        lift += v * .00042
        tint += v[:, None] * np.array([-7, -2, 1.])
    inner = palm * smooth(.108, .096, rest[:, 2]) * smooth(.004, .014, rest[:, 2])
    for path, deep in (([(.032, .068), (.020, .060), (.008, .044), (.004, .024), (.006, .012)], 1.0), ([(.031, .072), (.012, .068), (-.012, .058), (-.030, .044)], .9),
                       ([(-.040, .070), (-.020, .076), (0, .084), (.012, .094)], .9), ([(-.004, .030), (-.004, .056), (-.006, .078)], .4)):
        r, t = near_line(rest, path)
        g = np.exp(-(r / .00085) ** 2) * inner * deep
        lift -= g * .0006
        groove += g * .45
    r = np.exp(-((rest[:, 2] - .002) / .0008) ** 2) + np.exp(-((rest[:, 2] + .004) / .0008) ** 2) * .7
    lift -= r * palm * .0004
    groove += r * palm * .3
    tint = tint * (1 - .30 * np.clip(groove, 0, 1.2))[:, None] + np.clip(groove, 0, 1)[:, None] * np.array([4, -4, -6.])
    # Tay lam vuon: chut dat bam o ke ngon va quanh mong
    tint -= (np.clip(groove - .5, 0, 1) * 34)[:, None] * np.array([.7, .8, .9])
    return P + N * lift[:, None], np.clip(tint, 0, 255), gloss


NAIL_UP = np.array([.55, .80, -.10])


def halfway(a, b):
    """Giua hai tu the, de luc nam lai cac ngon di theo vong cung chu khong bi co ngan."""
    from scipy.spatial.transform import Rotation as Rot
    out = {}
    for k in set(a) | set(b):
        p, q = a.get(k, np.eye(3)), b.get(k, np.eye(3))
        out[k] = p @ Rot.from_rotvec(.5 * Rot.from_matrix(p.T @ q).as_rotvec()).as_matrix()
    return out


def sleeve():
    """Ong tay ao len: ong thang, z la quang duong 0..1 tu co tay toi vai. Shader Lucent/Wool uon theo canh tay."""
    b = env.Builder()
    n, turnaround = 170, np.linspace(0, 2 * np.pi, 49)
    s = np.linspace(0, 1, n) ** 1.15
    m = s * SLEEVE
    r = np.interp(m, [0, .006, .038, .048, .085, .20, .28, .40, .55, .64], [.0325, .0340, .0345, .0360, .0410, .0455, .0495, .0525, .0580, .0560])
    A, S = np.meshgrid(turnaround, m)
    # Nep vai: don lai phia tren co ao va o khuyu
    fold = np.exp(-((S - .085) / .030) ** 2) * .0015 * np.sin(S * 330 + 2.2 * np.sin(A) + 1.3 * np.sin(2 * A + 1))
    fold += np.exp(-((S - .27) / .07) ** 2) * .0036 * np.sin(S * 150 + 2.6 * np.cos(A + .6)) * (.5 + .5 * np.cos(A + 1.5))
    fold += .0014 * np.sin(3 * A + S * 40) * smooth(.06, .12, S)
    R = r[:, None] + fold
    inner_m, inner_r = np.array([.045, .020, .003, .0005]), np.array([.0300, .0305, .0315, .0325])
    M = np.concatenate([np.repeat(inner_m[:, None], 49, 1), S])
    R = np.concatenate([np.repeat(inner_r[:, None], 49, 1), R])
    P = np.stack([np.cos(A[0])[None] * R, np.sin(A[0])[None] * R, M], -1)
    da, ds = np.gradient(P, axis=1), np.gradient(P, axis=0)
    da[:, 0] = da[:, -1] = P[:, 1] - P[:, -2]
    N = np.cross(da, ds)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    out = np.stack([np.cos(A[0]), np.sin(A[0]), 0 * A[0]], -1)
    if (N[20] * out).sum() < 0:
        N = -N
    P[..., 2] /= SLEEVE
    k = len(M)
    shade = np.concatenate([np.array([.25, .45, .8, .95]), np.ones(n)])[:, None] * (1 - np.clip(-np.concatenate([np.zeros((4, 49)), fold]) / .006, 0, .4))
    C = np.stack([np.full((k, 49), 255.)] * 3 + [shade * 255], -1)
    # 72 mui quanh ong tay. Qua khuyu thi lap lai doan cham thua, nen anh khong can dai het canh tay.
    v = np.concatenate([np.repeat(inner_m[:, None], 49, 1), S])
    jump = int(np.searchsorted(m, .36)) + 4
    uv = np.stack([np.repeat((A[0] / 2 / np.pi * 1.5)[None], k, 0), v / (ROWS * ROW)], -1)
    cut = lambda a: np.concatenate([a[:jump + 1], a[jump:]])
    P, N, C, uv = cut(P), cut(N), cut(C), cut(uv)
    k += 1
    uv[jump + 1:, :, 1] -= 72 / ROWS
    uv[..., 1] = 1 - uv[..., 1]
    i = np.arange(k * 49).reshape(k, 49)
    a, c, d, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    F = np.concatenate([np.stack([a, c, d], 1), np.stack([a, d, e], 1)])
    p, nn = P.reshape(-1, 3), N.reshape(-1, 3)
    # Chieu mat tam giac: Unity thay mat co (b-a)x(c-a) cung phia phap tuyen
    f = F[2000]
    if np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]]) @ nn[f[0]] < 0:
        F = F[:, [0, 2, 1]]
    b.add(p, nn, C.reshape(-1, 4), F, uv.reshape(-1, 2), "Wool")
    return b


SLEEVE = .64


def hand(kind, V, F, W, names, bones):
    bends = grip(V, F, W, names, bones) if kind in ("grip", "half") else open_palm(bones) if kind == "palm" else touch(bones)
    if kind == "half":
        bends = halfway(open_palm(bones), bends)
    bent, _ = pose(V, W, names, bones, bends)
    keep = (V[F][:, :, 2].min(1) > -.085)
    F = F[keep]
    used = np.unique(F)
    back = np.full(len(V), -1)
    back[used] = np.arange(len(used))
    Q = np.concatenate([bent[used], V[used], W[used]], 1)
    F = back[F]
    for _ in range(3):
        Q, F = subdivide(Q, F)
    P, rest, w = Q[:, :3], Q[:, 3:6], Q[:, 6:]
    P, tint, gloss = detail(P, normals(P, F), rest, normals(rest, F), w, names, bones, bends)
    N = normals(P, F)
    b = env.Builder()
    b.add(P, N, np.concatenate([tint, gloss[:, None] * 255], 1), np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), rest[:, [0, 2]], "Skin")
    return b, P, N


# ---------------------------------------------------------------- Anh da va anh len
def skin_texture(folder, n=1024, metres=.026):
    from build_gravel import noise, save
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(8)
    count = 1500
    p = rng.random((count, 2))
    for _ in range(3):  # cac o da deu hon mot chut
        tiled = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        g = rng.random((60000, 2))
        near = cKDTree(tiled).query(g)[1] % count
        c = np.zeros((count, 2))
        d = (g - p[near] + .5) % 1 - .5
        np.add.at(c, near, d)
        p = (p + .7 * c / np.maximum(np.bincount(near, minlength=count), 1)[:, None]) % 1
    tiled = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:n, 0:n] / n
    bend = np.stack([x + .012 * (noise(n, 7, 3) - .5), y + .012 * (noise(n, 7, 4) - .5)], -1)
    d, i = cKDTree(tiled).query(bend.reshape(-1, 2), k=2)
    cell = smooth(0, .009, d[:, 1] - d[:, 0]).reshape(n, n)  # ranh giua cac o da
    pore = np.exp(-(d[:, 0] / .0022) ** 2).reshape(n, n) * ((i[:, 0] % count) % 5 == 0).reshape(n, n)
    fine = noise(n, 200, 5, 2)
    h = .75 * cell + .25 * fine - .7 * pore + .3 * noise(n, 9, 6)
    v = .5 * (1 + .16 * (cell - .8) - .25 * pore + .16 * (noise(n, 11, 7) - .5) + .08 * (fine - .5))
    rgb = v[..., None] * (1 + (noise(n, 6, 9) - .5)[..., None] * np.array([.10, -.05, -.06]))
    save(folder, "T_Skin", rgb / rgb.mean() * .5, h, 1.5)


STITCHES, ROWS = 48, 136  # mui quanh ong tay, hang doc ong tay
ROW = .0030               # mot hang cao 3 mm


def chart():
    """Hoa van do minh ve: gau tay go noi, mot dai hinh thoi va hoa tuyet, roi cham thua kieu len Bac Au. 0 nen, 1 kem, 2 do gach."""
    m = np.zeros((ROWS, STITCHES), int)
    x = np.arange(STITCHES)
    c = x % 12
    start = 14
    m[start, :] = 1
    m[start + 1, c % 2 == 0] = 1
    for r in range(13):  # hinh thoi long nhau, mui 12
        d = np.abs(c - 5.5) + abs(r - 6)
        row = start + 3 + r
        m[row, (d > 5.6) & (d < 7.2)] = 1
        m[row, d < 1.7] = 2
        m[row, (d > 2.6) & (d < 3.7) & (r % 2 == 0)] = 1
    m[start + 17, c % 2 == 0] = 1
    m[start + 18, :] = 1
    for r in range(start + 24, ROWS):
        if (r - start) % 6 == 0:
            m[r, (x + (3 if (r - start) % 12 else 0)) % 6 == 0] = 1
    return m


def wool_texture(folder, w=1024, h=2048):
    from build_gravel import noise, save
    m = chart()
    tones = np.array([[72, 78, 84], [206, 196, 174], [140, 66, 50]], float) / 255
    y, x = np.mgrid[0:h, 0:w].astype(float)
    u, v = x / w * STITCHES, y / h * ROWS
    n1 = np.stack([noise(2048, f, s, 2)[:h, :w] for f, s in ((90, 1), (380, 2))])
    u, v = u + .10 * (n1[0] - .5), v + .16 * (noise(2048, 60, 3, 3)[:h, :w] - .5)
    H, C, S = np.full((h, w), -1.0), np.zeros((h, w, 3)), np.zeros((h, w))
    rib = np.floor(v) < 13
    for dv in (-1, 0, 1):  # moi mui la hai canh chum lai thanh chu V, chan nam duoi mui tren
        row, col = np.floor(v) + dv, np.floor(u)
        fx, fy = u - col - .5, v - row - .5
        tone = tones[m[np.clip(row, 0, ROWS - 1).astype(int), col.astype(int) % STITCHES]]
        for s in (-1, 1):
            cx = s * (.235 + .10 * fy)
            along = fy
            across = (fx - cx)
            r = np.sqrt((across / .245) ** 2 + (along / .86) ** 2)
            top = np.sqrt(np.clip(1 - r ** 2, 0, 1)) + .10 * fy
            strand = .5 + .5 * np.sin((across * 2.0 + s * along * .9) * 21)  # soi xe
            win = (top > H) & (r < 1)
            H[win], C[win], S[win] = top[win], tone[win], strand[win]
    purl = rib & (np.floor(u) % 4 >= 2)
    H = np.where(purl, H * .35 - .75, H)
    hidden = H < -.9
    C[hidden] = tones[0] * .5
    fuzz = noise(2048, 700, 5, 2)[:h, :w]
    light = .62 + .50 * np.clip(H, 0, 1) + .22 * (S - .5) + .30 * (fuzz - .5) + .16 * (n1[0] - .5)
    light = np.where(purl, light * .72, light)
    save(folder, "T_Wool", C * light[..., None], np.clip(H, -1, 1.2) * 5.5 + S * .9 + fuzz * 1.2, .55)


def main():
    source, out, tex = sys.argv[sys.argv.index("--") + 1:][:3]
    V, F, W, names, bones = load(source)
    for kind in ("grip", "half", "palm", "touch"):
        b, P, N = hand(kind, V, F, W, names, bones)
        b.write(os.path.join(out, "hand_%s.lmesh" % kind))
        if kind == "palm":
            m = (np.abs(P[:, 0]) < .036) & (P[:, 2] > .042) & (P[:, 2] < .098)
            print("PalmRest (0, %.4f, .0720)" % (P[m, 1].min() - .0010))
        if kind == "touch":
            tip = P[P[:, 2] > P[:, 2].max() - .004].mean(0)
            print("TouchTip (%.4f, %.4f, %.4f)" % tuple(tip))
    import build_rain as rain
    q = rain.curve([(0, rain.CAN_H - .002, .055), (0, .235, .045), (0, .262, -.030), (0, .225, -.115), (0, .130, -.118), (0, .070, -rain.CAN_R + .001)], 30)
    q = np.asarray(q)
    k = int(q[:, 1].argmax())
    d = q[k - 1] - q[k + 1]
    print("HandleAt", q[k].round(4), "HandleWay", (d / np.linalg.norm(d)).round(4), "BAR_AT", BAR_AT, "BAR_WAY", BAR_WAY.round(4))
    sleeve().write(os.path.join(out, "hand_sleeve.lmesh"))
    q = V[(V[:, 2] > -.075) & (V[:, 2] < -.015)]
    print("co tay: rong", q[:, 0].min().round(4), q[:, 0].max().round(4), "day", q[:, 1].min().round(4), q[:, 1].max().round(4))
    if "--khong-anh" not in sys.argv:
        skin_texture(tex)
        wool_texture(tex)
    print("LUCENT_HANDS_OK")


if __name__ == "__main__":
    main()
