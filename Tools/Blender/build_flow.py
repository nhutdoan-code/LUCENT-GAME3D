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
            for k, gain in ((0, .85), (1, .45), (2, .25)):
                line = np.abs(e) - (r * 1.02 + .30 * np.clip(d + along, 0, None)) - k * .045
                rise[box] += gain * np.exp(-(line / .011) ** 2) * np.exp(-np.clip(d + along, 0, None) / (5.5 * r)) * (d > -along * 1.1)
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
