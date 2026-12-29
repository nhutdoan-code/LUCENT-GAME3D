"""Go cac bo phan cay dang xuyen qua nhau. Moi nhom (mot la ca cuong, mot chum qua ca cuong) chi duoc xoay quanh diem moc cua no,
nen khong bao gio roi khoi canh. Xoay khong du thi thu nho, van khong duoc thi bo ca nhom. Can: pip install python-fcl opencv-python scipy"""
import math
import os

import fcl
import numpy as np

UP = np.array([0, 1.0, 0])


def turn(axis, deg):
    a = np.asarray(axis, float); a = a / max(np.linalg.norm(a), 1e-9)
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) * c + s * K + (1 - c) * np.outer(a, a)


def solid(P, U, F, alpha):
    """Tam giac that su nhin thay: bo phan anh trong suot quanh la."""
    F = np.asarray(F)
    p, u = P[F], U[F]
    if alpha is None or u[..., 1].max() - u[..., 1].min() < .15 and u[..., 0].max() - u[..., 0].min() < .15:
        return p
    for _ in range(2):
        m = lambda x: np.stack([x[:, [0, 1, 2]][:, 0], (x[:, 0] + x[:, 1]) / 2, (x[:, 0] + x[:, 2]) / 2,
                                (x[:, 0] + x[:, 1]) / 2, x[:, 1], (x[:, 1] + x[:, 2]) / 2,
                                (x[:, 0] + x[:, 2]) / 2, (x[:, 1] + x[:, 2]) / 2, x[:, 2],
                                (x[:, 0] + x[:, 1]) / 2, (x[:, 1] + x[:, 2]) / 2, (x[:, 0] + x[:, 2]) / 2], 1).reshape(-1, 3, x.shape[-1])
        p, u = m(p), m(u)
    c = u.mean(1); h, w = alpha.shape
    return p[alpha[np.clip(((1 - c[:, 1]) * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w).astype(int), 0, w - 1)] > 102]


class Group:
    dead = False


def untangle(b, soil, logs, name, floor=.004, near=.013, sweeps=4, alpha=None):
    P = np.concatenate(b.P); U = np.concatenate(b.U); G1 = np.concatenate(b.G1); G2 = np.concatenate(b.G2); GR = np.concatenate(b.GR)
    N = np.concatenate(b.N).copy(); P = P.copy(); G1 = G1.copy()
    birth = G1[:, 3] - 10 * np.floor((G1[:, 3] + 1) * .1); end = G2[:, 3] % 10
    pieces = {}
    for mat, L in b.F.items():
        for i, f in enumerate(L):
            if len(f) and not b.SOFT[f[0, 0]]:
                pieces.setdefault(int(GR[f[0, 0]]), []).append((mat, i))
    groups = {}

    def body(tri):
        m = fcl.BVHModel(); t = tri.reshape(-1, 3)
        m.beginModel(len(t), len(tri)); m.addSubModel(t, np.arange(len(t)).reshape(-1, 3)); m.endModel()
        return m

    def add(gid, tri, pivot, life, fixed):
        g = Group(); g.id, g.pivot, g.life, g.fixed = gid, pivot, life, fixed
        g.R, g.s, g.tri = np.eye(3), 1.0, tri - (0 if pivot is None else pivot)
        g.pts = np.unique(np.round(g.tri.reshape(-1, 3), 4), axis=0)
        g.model = body(g.tri)
        g.obj = fcl.CollisionObject(g.model, fcl.Transform(np.eye(3), np.zeros(3) if pivot is None else pivot))
        groups[len(groups)] = g
        return g
    for gid, L in pieces.items():
        if gid < 0:                       # than, canh, coc: dung yen, moi khuc mot vat
            for mat, i in L:
                f = b.F[mat][i]
                if b.STRAW[f[0, 0]]:
                    continue
                add(-1, P[f], None, (birth[f].min(), 9), True)
        else:
            f0 = b.F[L[0][0]][L[0][1]]
            tri = np.concatenate([solid(P, U, b.F[m][i], alpha if m == "Crop" else None) for m, i in L])
            allv = np.unique(np.concatenate([b.F[m][i].ravel() for m, i in L]))
            if len(tri):
                add(gid, tri, b.PIVOT[gid], (birth[allv].min(), end[allv].max()), False)
    for p0, p1, r in logs:
        d = p1 - p0; l = np.linalg.norm(d); z = d / l
        x = np.cross(z, [.3, .9, .1]); x /= np.linalg.norm(x)
        g = Group(); g.id, g.pivot, g.life, g.fixed = -2, None, (-9, 9), True
        g.model = fcl.Cylinder(r, l); g.obj = fcl.CollisionObject(g.model, fcl.Transform(np.stack([x, np.cross(z, x), z], 1), (p0 + p1) / 2)); g.a, g.b = p0, p1
        groups[len(groups)] = g
    everyone = list(groups.values())
    lo, hi = np.zeros((len(everyone), 3)), np.zeros((len(everyone), 3))

    def box(g):
        if g.id == -2:
            r = g.model.radius
            lo[g.k], hi[g.k] = np.minimum(g.a, g.b) - r, np.maximum(g.a, g.b) + r
        else:
            q = g.pts @ g.R.T + (0 if g.pivot is None else g.pivot)
            lo[g.k], hi[g.k] = q.min(0), q.max(0)
    for k, g in enumerate(everyone):
        g.k = k; box(g)
    ask = fcl.CollisionRequest(num_max_contacts=40, enable_contact=True)

    def hits(g, stop=10 ** 9):
        count = 0
        for k in np.nonzero(((lo <= hi[g.k]) & (hi >= lo[g.k])).all(1))[0]:
            h = everyone[k]
            if h is g or h.dead or h.life[1] < g.life[0] + .02 or g.life[1] < h.life[0] + .02:
                continue
            res = fcl.CollisionResult()
            fcl.collide(g.obj, h.obj, ask, res)
            for c in res.contacts:
                if np.linalg.norm(c.pos - g.pivot) < near or h.pivot is not None and np.linalg.norm(c.pos - h.pivot) < near:
                    continue
                count += 1 if h.id != -2 else 3
            if count >= stop:
                return count
        q = g.pts @ g.R.T * 1.0 + g.pivot
        far = np.linalg.norm(q - g.pivot, axis=1) > near * 1.5
        low = (q[:, 1] - soil(q[:, 0], q[:, 2]) < floor) & far
        return count + int(low.sum())

    def place(g, R):
        g.R = R
        g.obj.setTransform(fcl.Transform(R, g.pivot)); box(g)
    move = [g for g in groups.values() if not g.fixed]
    start = sum(hits(g) > 0 for g in move)
    rng = np.random.default_rng(3)

    def options(g):
        d = g.pts.mean(0) @ g.R.T; d[1] = 0
        side = np.cross(UP, d if np.linalg.norm(d) > 1e-6 else [1, 0, 0.])
        out = []
        for y in (0, 6, -6, 13, -13, 22, -22, 33, -33, 46, -46, 62, -62):
            for p in (0, 6, -6, 13, -13, 21, -21, 30):
                if y or p:
                    out.append((abs(y) * .8 + abs(p), y, p))
        out.sort()
        return [turn(UP, y) @ turn(side, p) @ g.R for _, y, p in out]
    for sweep in range(sweeps):
        bad = sorted(((hits(g), k) for k, g in enumerate(move)), reverse=True)
        bad = [move[k] for n, k in bad if n > 0]
        print("LUCENT %s go roi vong %d: %d / %d nhom dang cham" % (name, sweep + 1, len(bad), len(move)), flush=True)
        if not bad:
            break
        for g in bad:
            best, keep = hits(g), g.R
            if best == 0:
                continue
            if sweep >= 2 and g.s > .60:
                g.s *= .84
                g.tri = g.tri * .84; g.pts = g.pts * .84; g.model = body(g.tri)
                g.obj = fcl.CollisionObject(g.model, fcl.Transform(g.R, g.pivot)); box(g)
                best = hits(g)
            for R in options(g):
                place(g, R); n = hits(g, best)
                if n < best:
                    best, keep = n, R
                    if n == 0:
                        break
            place(g, keep)
    gone = 0
    for g in sorted(move, key=lambda g: -hits(g)):
        if hits(g) > 0:
            gone += 1; g.dead = True
            for m, i in pieces[g.id]:
                b.F[m][i] = np.zeros((0, 3), int)
    left = sum(hits(g) > 0 for g in move if not g.dead)
    for g in move:
        v = GR == g.id
        if g.dead:
            for m in b.F:
                b.F[m] = [np.zeros((0, 3), int) if len(f) and GR[f[0, 0]] == g.id else f for f in b.F[m]]
            continue
        P[v] = (P[v] - g.pivot) * g.s @ g.R.T + g.pivot
        G1[v, :3] = (G1[v, :3] - g.pivot) * g.s @ g.R.T + g.pivot
        N[v] = N[v] @ g.R.T
    # rom nao dam vao cay thi bo
    straw = 0
    for m in b.F:
        for i, f in enumerate(b.F[m]):
            if len(f) and b.STRAW[f[0, 0]]:
                o = fcl.CollisionObject(body(P[f])); a, c = P[f].reshape(-1, 3).min(0), P[f].reshape(-1, 3).max(0)
                near_ = np.nonzero(((lo <= c) & (hi >= a)).all(1))[0]
                if any(fcl.collide(o, everyone[k].obj, fcl.CollisionRequest(), fcl.CollisionResult()) for k in near_ if not everyone[k].dead):
                    b.F[m][i] = np.zeros((0, 3), int); straw += 1
    b.P, b.N, b.G1 = [P], [N], [G1]
    b.C, b.U, b.G2, b.GR = [np.concatenate(b.C)], [U], [G2], [GR]
    small = sum(g.s < .99 for g in move)
    print("LUCENT %s: %d nhom, luc dau %d nhom xuyen nhau -> con %d; thu nho %d, bo %d, bo %d cong rom" % (name, len(move), start, left, small, gone, straw), flush=True)
    return b
