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


PRESS = .0030  # luc siet: thit ngon tay lun vao chung nay, build xong thi ep phang theo mat quai
BAR = .0107 / 1.07    # ban kinh quai binh, tinh theo co ban tay goc (ban tay trong game to hon 1,07 lan)
BAR_AT = np.array([0, -.0232, .0880])  # mot diem tren tim quai, trong khung ban tay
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
    for n, spread in ((3, 0), (4, 5), (5, 11), (2, -5)):
        mine = owned(W, names, n)
        ends = owned(W, names, n, 2) | owned(W, names, n, 3)
        best = None
        root, middle = owned(W, names, n, 1), owned(W, names, n, 2)
        tip = owned(W, names, n, 3)
        for a in range(20, 88, 6):
            for b in range(62, 113, 5):
                for c in (30, 42, 54, 64, 74):
                    P, _ = pose(V, W, names, bones, {**bends, **flex(bones, n, (a, b, c), spread)})
                    away, around = to_bar(P[mine])
                    if away.min() < BAR - PRESS:  # thit ngon bi quai ep lun xuong
                        continue
                    d, i = tree.query(P[ends])
                    into = ((P[ends] - base[palm][i]) * N[palm][i]).sum(1)
                    if len(into) and (into[d < .012] < -.0012).any():
                        continue
                    # Nam chat: ca ba dot cung ap vao quai, dau ngon quap lai ve phia long ban tay
                    hug = [np.exp(-np.clip(to_bar(P[m])[0].min() - BAR + .0004, 0, None) / .0022) for m in (root, middle, tip)]
                    round_ = np.unique(np.floor((around[away < BAR + .003] + np.pi) * 3)).size
                    gap = np.linalg.norm(P[tip].mean(0) - base[palm], axis=1).min()
                    score = 34 * hug[0] + 34 * hug[1] + 20 * hug[2] + 3 * round_ - 2200 * max(0, gap - .009) - .25 * abs(c - 58) - .12 * abs(a - (58, 62, 66, 66)[n - 2])
                    if best is None or score > best[0]:
                        best = (score, (a, b, c), np.round(hug, 2), round_)
        print("ngon", n, best)
        # Siet tay thi cac ngon khit vao nhau: dua ngon nay sat ngon ben canh, khong ho, khong lan vao nhau
        if n != 3:
            beside = owned(W, names, 4 if n == 5 else 3)
            whole, _ = pose(V, W, names, bones, bends)
            M = normals(whole, F)[beside]
            by = cKDTree(whole[beside])
            fit = None
            for sp in range(-26, 31, 2):
                for ro in range(-16, 17, 4):
                    P, _ = pose(V, W, names, bones, {**bends, **flex(bones, n, best[1], sp, ro)})
                    d, i = by.query(P[ends])
                    inside = ((P[ends] - whole[beside][i]) * M[i]).sum(1)[d < .012]
                    bar = max(0, BAR - PRESS - .0008 - to_bar(P[mine])[0].min())
                    e = 1.0 * np.sort(d)[:len(d) // 4].mean() + 4 * max(0, -.0010 - (inside.min() if len(inside) else 0)) + 6 * bar + .00004 * (abs(sp - spread) + abs(ro))
                    if fit is None or e < fit[0]:
                        fit = (e, sp, ro)
            print("  khit", n, fit)
            bends.update(flex(bones, n, best[1], fit[1], fit[2]))
        else:
            bends.update(flex(bones, n, best[1], spread))
    # Ngon cai vong qua ben kia quai, de len mat ngoai dau ngon tro va ngon giua nhu mot cai khoa
    from scipy.optimize import differential_evolution
    base, _ = pose(V, W, names, bones, bends)
    N = normals(base, F)
    keys = [i for i, k in enumerate(names) if k.startswith("finger1")]
    thumb, last = owned(W, names, 1), W[:, names.index("finger1-3.L")] > .5
    ends = last | (W[:, names.index("finger1-2.L")] > .5)
    others = np.flatnonzero((W[:, keys].sum(1) < .05) & (V[:, 2] > .05))
    tree = cKDTree(base[others])
    tips = owned(W, names, 2, 3) | owned(W, names, 3, 3)
    nail = base[owned(W, names, 2, 3)].mean(0) * .5 + base[owned(W, names, 3, 3)].mean(0) * .5
    out = nail - BAR_AT - ((nail - BAR_AT) @ BAR_WAY) * BAR_WAY
    goal = nail + out / np.linalg.norm(out) * .0115

    def joints(q):
        return {"finger1-1.L": turn([0, 1, 0], q[0]) @ turn([0, 0, 1], q[1]) @ turn([1, 0, 0], q[2]),
                "finger1-2.L": turn([.35, .75, .15], q[3]), "finger1-3.L": turn([.35, .75, .15], q[4])}

    def cost(q):
        P, _ = pose(V, W, names, bones, {**bends, **joints(q)})
        bar = max(0, BAR - PRESS - to_bar(P[thumb])[0].min())
        d, i = tree.query(P[ends])
        inside = ((P[ends] - base[others][i]) * N[others][i]).sum(1)[d < .018]
        hit = max(0, -.0012 - inside.min()) if len(inside) else 0
        near = cKDTree(P[last]).query(base[tips])[0].min()
        rest = np.abs(q - np.array([-25, 20, 25, -30, -35])).sum()
        return 9 * (bar + hit) + 1.2 * np.linalg.norm(P[last].mean(0) - goal) + 1.5 * max(0, near - .001) + .00006 * rest

    r = differential_evolution(cost, [(-75, 15), (-30, 75), (-30, 70), (-60, 5), (-80, 10)], maxiter=60, popsize=14, seed=2)
    print("ngon cai", r.x.round(0), "%.4f" % r.fun)
    bends.update(joints(r.x))
    return bends


def tighten(bends, bones):
    """Siet manh hon tu the nam: moi ngon co them vai do, xuong ban tay ut khum vao, ngon cai de xuong."""
    b = dict(bends)
    for n, a in zip(FINGERS, ((4, 4, 0), (4, 9, 7), (5, 9, 7), (7, 10, 10))):
        for j, more in zip((1, 2, 3), a):
            head, tail, _ = bones["finger%d-%d.L" % (n, j)]
            k = "finger%d-%d.L" % (n, j)
            b[k] = b[k] @ turn(np.cross((tail - head) / np.linalg.norm(tail - head), [0, -1.0, 0]), more)
    b["metacarpal4.L"] = turn([1, 0, 0], 10) @ turn([0, 0, 1], -6)
    b["metacarpal3.L"] = turn([1, 0, 0], 6)
    b["finger1-3.L"] = b["finger1-3.L"] @ turn([.35, .75, .15], -5)
    return b


def flatten(P, skin):
    """Thit cham quai thi bet ra theo mat quai va phinh nhe o hai mep, khong chui vao trong kim loai."""
    away, _ = to_bar(P)
    q = P - BAR_AT
    along = q @ BAR_WAY
    out = (q - np.outer(along, BAR_WAY)) / np.maximum(away, 1e-5)[:, None]
    deep = np.clip(BAR + .0002 - away, 0, None)
    edge = np.exp(-((away - BAR - .0022) / .0014) ** 2) * .0005
    ok = (np.abs(along) < .06)
    return P + out * ((deep + edge * (deep <= 0)) * ok)[:, None], smooth(BAR + .0035, BAR + .0004, away) * ok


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


def detail(P, N, rest, RN, W, names, bones, bends, power=0.0, contact=None):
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
        lift += np.exp(-(r / .0024) ** 2) * dorsum * (.00055 + .00090 * power) * smooth(0, .3, t)
    for path in ([(-.012, -.05), (-.020, .010), (-.026, .040), (-.022, .066), (-.028, .084)], [(-.022, .066), (-.012, .080), (-.010, .090)],
                 [(.010, -.04), (.012, .012), (.002, .040), (.010, .062), (.014, .084)], [(.002, .040), (-.026, .050)], [(.012, .012), (.027, .030), (.034, .044)]):
        r, t = near_line(rest, path)
        v = np.exp(-(r / .0019) ** 2) * dorsum * (.65 + .35 * np.sin(t * 9 + 1))
        lift += v * (.00042 + .00012 * power)
        tint += v[:, None] * np.array([-7, -2, 1.])
    if power > 0:
        g = lambda x, z, sx, sz, lean=0.0: np.exp(-(((rest[:, 0] - x) * math.cos(lean) - (rest[:, 2] - z) * math.sin(lean)) / sx) ** 2 - (((rest[:, 2] - z) * math.cos(lean) + (rest[:, 0] - x) * math.sin(lean)) / sz) ** 2)
        for n in FINGERS:  # dot ban tay nho len, giua hai dot trung xuong; da cang nen nhat mau
            x, _, z = k[n]
            bone = g(x, z - .001, .0062, .0080) * smooth(.0, .4, RN[:, 1])
            lift += bone * .0019 * power
            tint += (bone * power)[:, None] * np.array([16, 20, 14.])
            if n < 5:
                x2, _, z2 = k[n + 1]
                valley = g((x + x2) / 2, (z + z2) / 2 + .002, .0036, .0100) * smooth(.0, .4, RN[:, 1])
                lift -= valley * .0014 * power
                tint -= (valley * power)[:, None] * np.array([10, 13, 12.])
            head = bones["finger%d-2.L" % n][0]  # khop giua ngon: xuong day len duoi da
            bone = np.exp(-(np.linalg.norm((rest - head) * [1, .35, 1], axis=1) / .0065) ** 2) * back
            lift += bone * .0008 * power
            tint += (bone * power)[:, None] * np.array([13, 17, 12.])
        # Co giua ngon cai va ngon tro phong len; mo ngon cai va mo ngon ut cung lai
        lift += g(.034, .062, .0100, .0190, -.25) * smooth(-.2, .5, RN[:, 1]) * .0034 * power
        lift += g(.026, .036, .0130, .0200, -.4) * palm * .0022 * power + g(-.030, .034, .0100, .0220) * palm * .0018 * power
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
    if contact is not None:  # cho ti vao quai: mau bi ep di nen tai, vong quanh hong len
        c = contact[:, None] * power
        tint += c * np.array([12, 22, 18.]) + (4 * c * (1 - c)) * np.array([5, -9, -7.])
        for n in (1, 2, 3, 4, 5):
            tint += (owned(W, names, n, 3) * (1 - contact) * power)[:, None] * np.array([5, -9, -7.])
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


# ---------------------------------------------------------------- Canh tay va ong tay ao
UPPER, FORE = .290, .250   # tam vai toi khuyu, khuyu toi co tay: nguoi cao khoang 1,73 m
HAND = 1.07                # ban tay dai khoang 18,5 cm


def spin(P, axis, degrees):
    """Xoay tung diem mot goc rieng quanh mot truc qua goc toa do."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = np.radians(np.broadcast_to(degrees, len(P)))[:, None]
    return P * np.cos(t) + np.cross(a, P) * np.sin(t) + np.outer(P @ a, a) * (1 - np.cos(t))


def arm(folder):
    """Canh tay trai duoi thang lay tu than nguoi that. z doc theo tay (0 o khuyu, am ve vai), y phia bap tay, x phia than nguoi.
    Tra ve luoi tu giac va vi tri."""
    V, F, group = [], [], None
    for line in open(os.path.join(folder, "base.obj")):
        p = line.split()
        if p and p[0] == "v":
            V.append([float(q) for q in p[1:4]])
        elif p and p[0] == "g":
            group = p[1]
        elif p and p[0] == "f" and group == "body":
            F.append([int(q.split("/")[0]) - 1 for q in p[1:5]])
    V, F = np.array(V) * SCALE * [-1, 1, 1], np.array(F)[:, ::-1]
    sk = json.load(open(os.path.join(folder, "default.mhskel")))
    J = {k: V[i].mean(0) for k, i in sk["joints"].items()}
    head = lambda k: J[sk["bones"][k]["head"]]
    S, E, H = head("upperarm01.L"), head("lowerarm01.L"), head("wrist.L")
    w = json.load(open(os.path.join(folder, "default_weights.mhw")))["weights"]
    mine = np.zeros(len(V))
    for k in ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "shoulder01.L", "wrist.L"):
        for i, q in w[k]:
            mine[i] += q
    F = F[(mine[F] > .30).all(1)]
    u, f = (E - S) / np.linalg.norm(E - S), (H - E) / np.linalg.norm(H - E)
    n = np.cross(u, f)
    n /= np.linalg.norm(n)
    bend = math.degrees(math.acos(u @ f))
    P = V - E
    q = (P @ f + P @ u) / 2 / math.cos(math.radians(bend / 2))
    P = spin(P, n, -bend * smooth(-.035, .035, q))
    y = np.cross(n, u)            # phia gap khuyu
    P = np.stack([-(P @ n), P @ y, P @ u], 1)
    lu, lf = np.linalg.norm(E - S), np.linalg.norm(H - E)
    z = P[:, 2]
    # Keo cho dung ti le nguoi lon; be ngang noi theo tung doan
    fat = np.interp(z, [-lu - .05, -lu * .5, 0, lf * .5, lf], [1.16, 1.18, 1.13, 1.12, HAND])
    P[:, :2] *= fat[:, None]
    P[:, 2] = np.where(z > 0, z * FORE / lf, np.maximum(z, -lu) * UPPER / lu + np.minimum(z + lu, 0) * 1.16)
    F = F[(P[F][:, :, 2] < FORE + .02).all(1) & (P[F][:, :, 2] > -UPPER - .085).all(1)]
    used = np.unique(F)
    back = np.full(len(V), -1)
    back[used] = np.arange(len(used))
    # Tu the goc cua than so voi canh tay, de shader biet vai lech bao nhieu
    print("BindUpper (%.4f, %.4f, %.4f) BindFront (%.4f, %.4f, %.4f)" % (*u, *y), "gap goc %.1f" % bend, "dai", lu.round(3), lf.round(3))
    return P[used], back[F]


def sleeve(folder):
    """Ao len may theo canh tay that: day vai, bap tay, khuyu, thon lai o co tay. Nep gap va co bap do shader Lucent/Wool lam."""
    P, F = arm(folder)
    P, F = subdivide(P, F)
    N = normals(P, F)
    if (N * (P * [1, 1, 0])).sum() < 0:
        F = F[:, ::-1]
    # Lay ban kinh theo goc va chieu dai tu luoi that, roi dung lai thanh ong co hang loi deu cho mui dan thang
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    from scipy.ndimage import gaussian_filter
    ring, rows = 73, np.concatenate([np.linspace(FORE - .014, FORE - .05, 14), np.linspace(FORE - .055, .06, 34), np.linspace(.056, -.056, 36), np.linspace(-.060, -UPPER - .040, 58), -UPPER - .040 - .058 * np.sin(np.linspace(.12, np.pi / 2, 12))])
    zc = np.linspace(-UPPER - .07, FORE + .01, 60)
    mid = np.stack([[(lambda q: (q.max(0) + q.min(0)) / 2)(P[np.abs(P[:, 2] - c) < .012][:, :2]) for c in zc]])[0]
    mid[zc < -UPPER + .05] = mid[np.argmin(np.abs(zc + UPPER - .05))]
    mid = gaussian_filter(mid, (3, 0))
    cx, cy = np.interp(P[:, 2], zc, mid[:, 0]), np.interp(P[:, 2], zc, mid[:, 1])
    a, r = np.arctan2(P[:, 1] - cy, P[:, 0] - cx), np.hypot(P[:, 0] - cx, P[:, 1] - cy)
    A3, Z3, R3 = np.concatenate([a - 2 * np.pi, a, a + 2 * np.pi]), np.tile(P[:, 2], 3), np.tile(r, 3)
    pts = np.stack([A3 * .045, Z3], 1)
    A, Z = np.meshgrid(np.linspace(-np.pi, np.pi, ring), rows)
    R = LinearNDInterpolator(pts, R3)(A * .045, Z)
    R = np.where(np.isfinite(R), R, NearestNDInterpolator(pts, R3)(A * .045, Z))
    R[:, :-1] = gaussian_filter(R[:, :-1], (1.2, 1.4), mode=("nearest", "wrap"))
    R[:, -1] = R[:, 0]
    # Do rong cua ao: sat co tay, rong hon o bap tay
    R += np.interp(Z, [-UPPER - .06, -UPPER, -.14, 0, .10, FORE - .055, FORE - .040, FORE - .006], [.010, .012, .013, .011, .011, .0085, .0045, .0038])
    # Dau tren khum lai thanh cau vai, nhin thang xuong khong thay ong ho
    round_ = np.clip((-UPPER - .040 - rows) / .0581, 0, 1)
    R *= np.sqrt(1 - round_ ** 2)[:, None]
    print("chu vi ao (cm): bap", (R[np.argmin(np.abs(rows + .14))].mean() * 200 * np.pi).round(1), "khuyu", (R[np.argmin(np.abs(rows))].mean() * 200 * np.pi).round(1), "cang", (R[np.argmin(np.abs(rows - .06))].mean() * 200 * np.pi).round(1), "co tay", (R[0].mean() * 200 * np.pi).round(1))
    # Mep trong cua co tay ao
    inner = [(FORE - .045, -.0040), (FORE - .026, -.0036), (FORE - .0115, -.0026), (FORE - .0122, -.0008)]
    Z = np.concatenate([np.repeat([[q] for q, _ in inner], ring, 1), Z])
    R = np.concatenate([np.stack([R[0 if q > FORE - .03 else 13] + d for q, d in inner]), R])
    A = np.concatenate([A[:4], A])
    G = np.stack([np.interp(Z, zc, mid[:, 0]) + np.cos(A) * R, np.interp(Z, zc, mid[:, 1]) + np.sin(A) * R, Z], -1)
    k = len(Z)
    da, ds = np.gradient(G, axis=1), np.gradient(G, axis=0)
    da[:, 0] = da[:, -1] = G[:, 1] - G[:, -2]
    N = np.cross(da, ds)
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    if (N[40] * np.stack([np.cos(A[40]), np.sin(A[40]), 0 * A[40]], -1)).sum() < 0:
        N = -N
    shade = np.ones((k, ring))
    shade[:4] = np.array([.25, .45, .8, .95])[:, None]
    C = np.stack([np.full((k, ring), 255.)] * 3 + [shade * 255], -1)
    m = FORE - .011 - Z                       # quang duong tu co tay ao
    row = m / ROW
    uv = np.stack([(A + np.pi) / 2 / np.pi * 1.5, row / ROWS], -1)
    # Qua khuyu thi lap lai doan cham thua (cu 12 hang mot lan)
    jump = 4 + int(np.argmax(row[4:, 0] > 124))
    cut = lambda q: np.concatenate([q[:jump + 1], q[jump:]])
    G, N, C, uv = cut(G), cut(N), cut(C), cut(uv)
    uv[jump + 1:, :, 1] -= 84 / ROWS
    row2 = 4 + int(np.argmax(uv[jump + 1:, 0, 1] * ROWS > 124)) + jump - 3
    if uv[-1, 0, 1] * ROWS > 134:
        cut = lambda q: np.concatenate([q[:row2 + 1], q[row2:]])
        G, N, C, uv = cut(G), cut(N), cut(C), cut(uv)
        uv[row2 + 1:, :, 1] -= 84 / ROWS
    uv[..., 1] = 1 - uv[..., 1]
    k = len(G)
    i = np.arange(k * ring).reshape(k, ring)
    a, c, d, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    skip = np.isin(np.arange((k - 1) * (ring - 1)) // (ring - 1), [jump] + ([row2] if k > len(Z) + 1 else []))
    T = np.concatenate([np.stack([a, c, d], 1)[~skip], np.stack([a, d, e], 1)[~skip]])
    p, nn = G.reshape(-1, 3), N.reshape(-1, 3)
    f = T[4000]
    if np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]]) @ nn[f[0]] < 0:
        T = T[:, [0, 2, 1]]
    b = env.Builder()
    b.add(p, nn, C.reshape(-1, 4), T, uv.reshape(-1, 2), "Wool")
    return b


GRIPS = {}


def hand(kind, V, F, W, names, bones):
    if kind in ("grip", "half", "clench") and not GRIPS:
        GRIPS.update(grip(V, F, W, names, bones))
    bends = dict(GRIPS) if kind in ("grip", "half", "clench") else open_palm(bones) if kind == "palm" else touch(bones)
    if kind == "half":
        bends = halfway(open_palm(bones), bends)
    if kind == "clench":
        bends = tighten(bends, bones)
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
    contact = None
    if kind in ("grip", "clench"):
        P, contact = flatten(P, w)
    P, tint, gloss = detail(P, normals(P, F), rest, normals(rest, F), w, names, bones, bends, 1.0 if kind == "clench" else 0.0, contact)
    if contact is not None:
        P, _ = flatten(P, w)
    N = normals(P, F)
    P = P * HAND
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
    for kind in ("grip", "clench", "half", "palm", "touch"):
        b, P, N = hand(kind, V, F, W, names, bones)
        b.write(os.path.join(out, "hand_%s.lmesh" % kind))
        if kind == "palm":
            m = (np.abs(P[:, 0]) < .036) & (P[:, 2] > .045) & (P[:, 2] < .105)
            print("PalmRest (0, %.4f, .0770)" % (P[m, 1].min() - .0010))
        if kind == "touch":
            tip = P[P[:, 2] > P[:, 2].max() - .004].mean(0)
            print("TouchTip (%.4f, %.4f, %.4f)" % tuple(tip))
    import build_rain as rain
    h = rain.handle()
    print("Handle:", ", ".join("new Vector3(0f, %.4ff, %.4ff)" % (y, z) for _, y, z in h[12:56:4]))
    print("BarAt", (BAR_AT * HAND).round(4), "BarWay", BAR_WAY.round(4))
    sleeve(source).write(os.path.join(out, "hand_sleeve.lmesh"))
    q = V[(V[:, 2] > -.075) & (V[:, 2] < -.015)]
    print("co tay: rong", q[:, 0].min().round(4), q[:, 0].max().round(4), "day", q[:, 1].min().round(4), q[:, 1].max().round(4))
    if "--khong-anh" not in sys.argv:
        skin_texture(tex)
        wool_texture(tex)
    print("LUCENT_HANDS_OK")


if __name__ == "__main__":
    main()
