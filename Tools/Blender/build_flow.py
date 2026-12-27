"""Dong chay quanh da: giai phuong trinh dong chay hai chieu tren dung long suoi va dung tung hon da.
Nuoc di nhieu hon o cho sau (dan nuoc ti le voi do sau mu 5/3, Manning), khong di xuyen qua da va bo.
Sau hon da co vung nuoc quan. Ghi ra hai anh, moi anh gom hai muc nuoc: tren la kho rao, duoi la nuoc lon.
T_BrookFlow: do van toc doc, luc van toc ngang (so voi toc do trung binh), xanh duong do cao mat nuoc, alpha khoang cach toi da.
T_BrookWake: do muc xoay roi, luc hon da co nho len mat nuoc khong."""
import math
import os

import cv2
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.ndimage import distance_transform_edt, gaussian_filter

LONG, WIDE, HALF = 3072, 176, 1.45
LEVELS = (.085, .135)  # muc nuoc so voi day trung binh, met


def grid(B):
    total = float(B.ways(B.FROM))
    a = (np.arange(LONG) + .5) / LONG * total
    s = ((np.arange(WIDE) + .5) / WIDE * 2 - 1) * HALF
    A, S = np.meshgrid(a, s)
    fine = np.linspace(B.TO, B.FROM, 8000)
    w = B.ways(fine)
    Z = np.interp(A, w, fine)
    for _ in range(12):
        Z = .5 * Z + .5 * np.interp(A - S * B.slope(Z), w, fine)
    return total, A, S, Z


def to_pixel(B, total, P):
    s = B.across(P[:, 0], P[:, 2])
    a = B.ways(P[:, 2]) + s * B.slope(P[:, 2])
    return np.stack([a / total * LONG - .5, (s / HALF + 1) / 2 * WIDE - .5], -1)


def bake(B, folder):
    total, A, S, Z = grid(B)
    da, ds = total / LONG, 2 * HALF / WIDE
    X = B.place(S, Z)
    ground = B.height(X, Z)
    fields = []
    flow, wake = np.zeros((2 * WIDE, LONG, 4), np.uint8), np.zeros((2 * WIDE, LONG, 3), np.uint8)
    for n, level in enumerate(LEVELS):
        surface = B.mean_bed(Z) + level
        depth = np.clip(surface - ground, 0, None)
        solid = np.zeros((WIDE, LONG), np.uint8)
        stones = []
        for P in B.SHAPES:
            size = np.ptp(P[:, 0])
            if size < .055:
                continue
            c = P.mean(0)
            if not B.TO < c[2] < B.FROM:
                continue
            y = float(B.mean_bed(c[2])) + level
            top, low = P[:, 1].max(), P[:, 1].min()
            if low > y:
                continue
            if top > y + .002:  # nho len khoi mat nuoc: lay dung vet cat o ngang mat nuoc
                near = P[np.abs(P[:, 1] - y) < max(.10 * (top - low), .004)]
                cut = near if len(near) > 5 else P[P[:, 1] > y - .02]
                hull = cv2.convexHull(np.round(to_pixel(B, total, cut) * 8).astype(np.int32))
                cv2.fillPoly(solid, [hull], 1, lineType=cv2.LINE_8, shift=3)
                q = hull[:, 0] / 8.0
                if float(depth[int(np.clip(q[:, 1].mean(), 0, WIDE - 1)), int(np.clip(q[:, 0].mean(), 0, LONG - 1))]) > .012:
                    stones.append((q[:, 0].mean() * da, (q[:, 1].mean() + .5) * ds - HALF, np.ptp(q[:, 1]) * ds / 2, np.ptp(q[:, 0]) * da / 2))
            else:  # chim: nuoc phai tran qua lung da nen can hon
                hull = cv2.convexHull(np.round(to_pixel(B, total, P[P[:, 1] > top - .5 * (top - low)]) * 8).astype(np.int32))
                cover = np.zeros_like(solid)
                cv2.fillPoly(cover, [hull], 1, lineType=cv2.LINE_8, shift=3)
                depth = np.where(cover > 0, np.minimum(depth, max(y - top, .004)), depth)
        solid = solid > 0
        K = np.where(solid, 0, np.maximum(depth, 0) ** (5 / 3)) + 1e-8
        # Bao toan luu luong: tong nuoc vao moi o bang tong nuoc ra
        idx = np.arange(WIDE * LONG).reshape(WIDE, LONG)
        h = lambda p, q: 2 * p * q / (p + q)
        Ka, Ks = h(K[:, 1:], K[:, :-1]) * ds / da, h(K[1:], K[:-1]) * da / ds
        i = np.concatenate([idx[:, 1:].ravel(), idx[1:].ravel()])
        j = np.concatenate([idx[:, :-1].ravel(), idx[:-1].ravel()])
        v = np.concatenate([Ka.ravel(), Ks.ravel()])
        diag = np.bincount(i, v, WIDE * LONG) + np.bincount(j, v, WIDE * LONG)
        ends = np.zeros((WIDE, LONG))
        ends[:, 0] = ends[:, -1] = 1
        end = 2 * K * ds / da * ends
        rhs = np.zeros((WIDE, LONG))
        rhs[:, -1] = end[:, -1] * total
        M = sparse.csr_matrix((np.concatenate([-v, -v, diag + end.ravel()]), (np.concatenate([i, j, idx.ravel()]), np.concatenate([j, i, idx.ravel()]))), (WIDE * LONG,) * 2)
        scale = 1 / np.sqrt(M.diagonal())
        N = sparse.diags(scale) @ M @ sparse.diags(scale)
        phi = (spsolve(N.tocsc(), rhs.ravel() * scale, permc_spec="COLAMD") * scale).reshape(WIDE, LONG)
        # Luu luong qua tung mat o, chia cho do sau ra van toc
        qa = np.zeros((WIDE, LONG + 1)); qa[:, 1:-1] = -Ka * (phi[:, 1:] - phi[:, :-1]) / ds
        qs = np.zeros((WIDE + 1, LONG)); qs[1:-1] = -Ks * (phi[1:] - phi[:-1]) / da
        through = -(qa * ds).sum(0)[2:-2]
        wet = np.maximum(depth, .012)
        ua, us = .5 * (qa[:, 1:] + qa[:, :-1]) / wet, .5 * (qs[1:] + qs[:-1]) / wet
        mean = np.hypot(ua, us)[(depth > .05) & ~solid].mean()
        ua, us = np.where(solid, 0, ua) / mean, np.where(solid, 0, us) / mean
        print("muc", level, "luu luong lech doc suoi %.2f%%" % (100 * np.ptp(through) / through.mean()), "da nho len", len(stones))

        fields.append((total, np.hypot(ua, us)))
        speed2 = ua ** 2 + us ** 2
        rise = np.clip(1 - speed2, -3, 1) * (~solid)  # Bernoulli: cho nuoc dung lai thi dang len, cho chay nhanh thi ha xuong
        fill = gaussian_filter((~solid).astype(float), 1.0) + 1e-3
        rise = gaussian_filter(rise, 1.0) / fill
        swirl = np.zeros_like(rise)
        for ca, cs, half, along in stones:
            # Trong khung cua hon da: d > 0 la ha nguon (nuoc chay ve phia a nho)
            r = max(half, .02)
            box = (np.abs(A - ca + 4 * r) < 9 * r + .2) & (np.abs(S - cs) < 4 * r + .1)
            d, e = (ca - A[box]) - along * .7, S[box] - cs
            behind = np.clip(d / r, 0, None)
            grown = r * (1 + .16 * behind)
            calm = np.exp(-(e / grown) ** 2 * 1.3) * np.exp(-behind / 4.5) * (d > -.3 * r) * np.clip((d + .3 * r) / (.5 * r), 0, 1)
            # Vung nuoc quan: toc do giam, ngay sau da nuoc chay nguoc lai thanh hai xoay nho
            ua[box] *= 1 - .95 * calm
            us[box] *= 1 - .6 * calm
            core = np.exp(-(e / r) ** 2 * 2.2) * np.exp(-((behind - 1.1) / .9) ** 2)
            ua[box] += .28 * core
            us[box] += -.30 * np.sign(e) * np.exp(-((np.abs(e) - .5 * r) / (.4 * r)) ** 2) * np.exp(-((behind - 1.9) / .7) ** 2)
            # Hai vet song xien toe ra hai ben, cang xa cang mo
            for k, gain in ((0, .70), (1, .28)):
                line = np.abs(e) - (r * 1.02 + .34 * np.clip(d + along, 0, None) ** .85 * (.5 * r + .02) ** .15) - k * .065 - .005 * np.sin(d * 17 + ca * 7)
                rise[box] += gain * np.exp(-(line / .021) ** 2) * np.exp(-np.clip(d + along, 0, None) / (2.6 * r + .03)) * (d > -along * 1.1)
            edge = np.exp(-((np.abs(e) - grown * .95) / (.45 * r)) ** 2) * np.exp(-behind / 5.5) * (d > 0)
            swirl[box] = np.maximum(swirl[box], np.clip(.55 * calm + .9 * edge, 0, 1))
        still = solid | (depth <= 0)
        ua, us = np.where(solid, 0, ua), np.where(solid, 0, us)
        away = distance_transform_edt(~solid, sampling=(ds, da))
        to8 = lambda q: np.clip(np.round(q * 255), 0, 255).astype(np.uint8)
        rows = slice(n * WIDE, (n + 1) * WIDE)
        flow[rows] = np.stack([to8(ua / 5 + .5), to8(us / 5 + .5), to8((rise + 3) / 5), to8(away / .30)], -1)
        solidsoft = gaussian_filter(solid.astype(float), .7)
        wake[rows] = np.stack([to8(swirl), to8(solidsoft), 0 * to8(swirl)], -1)
    # Hang duoi cua anh la v = 0
    cv2.imwrite(os.path.join(folder, "T_BrookFlow.png"), flow[::-1][..., [2, 1, 0, 3]])
    cv2.imwrite(os.path.join(folder, "T_BrookWake.png"), wake[::-1][..., ::-1])
    print("LUCENT_FLOW_OK", flow.shape)
    return fields


def outline(P, tri, y, middle, angles):
    """Vet cat cua hon da o do cao y: ban kinh theo tung huong tinh tu middle."""
    a, b = P[tri[:, [0, 1, 2]].ravel()], P[tri[:, [1, 2, 0]].ravel()]
    hit = (a[:, 1] - y) * (b[:, 1] - y) < 0
    a, b = a[hit], b[hit]
    if len(a) < 6:
        return None
    q = a + (b - a) * ((y - a[:, 1]) / (b[:, 1] - a[:, 1]))[:, None]
    dx, dz = q[:, 0] - middle[0], q[:, 2] - middle[1]
    t, r = np.arctan2(dz, dx), np.hypot(dx, dz)
    order = np.argsort(t)
    t, r = t[order], r[order]
    return np.interp(angles, np.concatenate([t - 2 * np.pi, t, t + 2 * np.pi]), np.concatenate([r, r, r]))


REACH = np.array([-.045, -.018, -.004, .004, .012, .022, .035, .052, .075, .105, .14])


def pillows(B, fields):
    """Go nuoc don o mat truoc moi hon da, va cac giot ban len khi nuoc dap vao.
    Vi tri la luc kho rao; phap tuyen giu do lech sang luc nuoc lon. Mau: do so ngau nhien cua hon da, luc khoang cach toi da,
    xanh duong va alpha: nuoc dap vao manh chung nao (toc do so voi trung binh) o hai muc nuoc."""
    rng = np.random.default_rng(5)
    pillow, spray = B.Builder(), B.Builder()
    N, count = 56, 0
    angles = (np.arange(N) + .5) / N * 2 * np.pi - np.pi
    for P, tri in zip(B.SHAPES, B.FACES):
        c = P.mean(0)
        if np.ptp(P[:, 0]) < .06 or not B.TO + .6 < c[2] < B.FROM - .6:
            continue
        rings, hits = [], []
        for level, (total, speed) in zip(LEVELS, fields):
            y = float(B.mean_bed(c[2])) + level
            low = P[np.abs(P[:, 1] - y) < .02]
            middle = (low if len(low) > 5 else P)[:, [0, 2]].mean(0)
            r = outline(P, tri, y, middle, angles) if P[:, 1].max() > y + .006 else None
            if r is None:
                rings.append(rings[0] if rings else None)
                hits.append(np.zeros(N))
                continue
            x, z = middle[0] + np.cos(angles) * r, middle[1] + np.sin(angles) * r
            # Huong nguoc dong tai day va nuoc truoc mat da sau bao nhieu, chay nhanh bao nhieu
            k = float(B.slope(middle[1]))
            up = np.array([k, 1]) / math.hypot(k, 1)
            facing = np.cos(angles) * up[0] + np.sin(angles) * up[1]
            ox, oz = x + np.cos(angles) * .04, z + np.sin(angles) * .04
            deep = B.mean_bed(oz) + level - B.height(ox, oz)
            half = r.mean()
            ahead = np.array([[middle[0] + up[0] * half * g + up[1] * half * e, 0, middle[1] + up[1] * half * g - up[0] * half * e] for g in (1.6, 2.2, 3.0) for e in (-.6, 0, .6)])
            at = np.round(to_pixel(B, total, ahead)).astype(int)
            fast = np.sort(speed[np.clip(at[:, 1], 0, WIDE - 1), np.clip(at[:, 0], 0, LONG - 1)])[-5:].mean()
            soft = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
            hits.append(fast * np.sqrt(soft(-.15, .85, facing)) * soft(.005, .045, deep))
            rings.append((middle, r))
        if rings[0] is None or max(h.max() for h in hits) < .15:
            continue
        count += 1
        seed = rng.uniform(0, 255)

        def spot(n, reach, t=angles, i=slice(None)):
            middle, r = rings[n]
            x, z = middle[0] + np.cos(t) * (r[i] + reach), middle[1] + np.sin(t) * (r[i] + reach)
            return np.stack([x, np.asarray(B.mean_bed(z), float), z], -1)

        loop = np.append(np.arange(N), 0)
        A0 = np.stack([spot(0, d) for d in REACH], 0)[:, loop]
        A1 = np.stack([spot(1, d) for d in REACH], 0)[:, loop]
        m, n = A0.shape[:2]
        C = np.stack([np.full((m, n), seed), np.repeat(((REACH + .045) / .185 * 255)[:, None], n, 1),
                      np.repeat(np.clip(hits[0] / 2.5 * 255, 0, 255)[loop][None], m, 0), np.repeat(np.clip(hits[1] / 2.5 * 255, 0, 255)[loop][None], m, 0)], -1)
        q = A0.reshape(-1, 3)
        s = B.across(q[:, 0], q[:, 2])
        U = np.stack([B.ways(q[:, 2]) + s * B.slope(q[:, 2]), s], -1)
        i = np.arange(m * n).reshape(m, n)
        f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        pillow.add(q, (A1 - A0).reshape(-1, 3), C.reshape(-1, 4), np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]), U, "Water")

        power = np.maximum(hits[0], hits[1])
        for _ in range(int(np.clip(46 * power.max() * (.5 + rings[0][1].mean() * 6), 24, 110))):
            i = rng.choice(N, p=power ** 2 / (power ** 2).sum())
            a0, a1 = spot(0, .004, angles[i], i), spot(1, .004, angles[i], i)
            col = (rng.uniform(0, 255), (angles[i] / (2 * np.pi) + .5) * 255, min(255, hits[0][i] / 2.5 * 255), min(255, hits[1][i] / 2.5 * 255))
            spray.add(np.tile(a0, (4, 1)), np.tile(a1 - a0, (4, 1)), np.tile(col, (4, 1)), np.array([[0, 2, 1], [1, 2, 3]]), np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float) + (2 * count, 0), "Water")  # uv.x giu ca so thu tu hon da
    print("go nuoc quanh", count, "hon da")
    return pillow, spray
