"""Thung hung nuoc mua, mang go, binh tuoi, tia nuoc va tieng mua.
Dung: python3 build_rain.py -- <thu muc luoi> <thu muc am thanh>
Toa do thung va mang tinh theo mai nha trong build_environment.house(): mep mai phai o x = 2.15, y = 2.735, dau mai z = -8.35."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env
from build_guests import RATE, write_wav

BARREL = (2.30, -7.74)              # phai khop voi RainSpots.cs
BARREL_H, R_END, R_MID, WALL = .84, .275, .325, .022
GUTTER_X, GUTTER_BACK, GUTTER_FRONT = 2.27, (-11.62, 2.60), (-8.00, 2.52)


def barrel_r(h):
    return R_END + (R_MID - R_END) * np.sin(math.pi * np.clip(np.asarray(h, float) / BARREL_H, 0, 1)) ** .9


def sheet(b, P, col, uv, mat, out):
    """Luoi P (n, m, 3), phap tuyen tinh tu luoi, huong theo ham out(P)."""
    n, m = P.shape[:2]
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = np.cross(du, dv)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    flip = (N * out).sum(2).mean() < 0
    N = -N if flip else N
    i = np.arange(n * m).reshape(n, m)
    a, bb, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    f = np.concatenate([np.stack([a, bb, c], 1), np.stack([a, c, d], 1)])
    Q = P.reshape(-1, 3)
    g = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]])
    if (g * N.reshape(-1, 3)[f[:, 0]]).sum() < 0:
        f = f[:, [0, 2, 1]]
    b.add(Q, N.reshape(-1, 3), np.broadcast_to(np.asarray(col, float), P.shape[:2] + (np.asarray(col).shape[-1],)).reshape(n * m, -1), f, uv.reshape(-1, 2), mat)


def barrel():
    """Goc toa do o tam day thung, tren mat dat. Thung ngoi tren ba phien da det."""
    rng = random.Random(61)
    b = env.Builder()
    for k in range(3):
        a = .5 + k * 2.094
        env.boulder(b, rng, (math.sin(a) * .17, .012, math.cos(a) * .17), np.array([.115, .050, .10]), 2)
    base = .055
    staves = 19
    h = np.linspace(0, BARREL_H, 11)
    for k in range(staves):
        a0, a1 = (k + .035) / staves * 2 * math.pi, (k + .965) / staves * 2 * math.pi
        a = np.linspace(a0, a1, 4)
        H, A = np.meshgrid(h, a, indexing="ij")
        tone = np.array(rng.choice([(132, 106, 78), (120, 95, 70), (142, 116, 88), (112, 92, 70)]), float) * rng.uniform(.93, 1.07)
        low = np.clip(1 - H / .30, 0, 1)[..., None] * .45
        col = tone * (1 - low) + np.array([74, 72, 48.]) * low
        su, sv = rng.random(), rng.random()
        uv = np.stack([su + (A - a0) * .3 / .62, sv + H / 1.7], -1)
        edge = 1 - .010 * (np.abs(A - (a0 + a1) / 2) / (a1 - a0) * 2) ** 6          # mep van hoi lun xuong thanh ranh
        R = barrel_r(H) * edge
        up = np.zeros(H.shape + (3,)); up[..., 0], up[..., 2] = np.sin(A), np.cos(A)
        P = np.stack([np.sin(A) * R, base + H, np.cos(A) * R], -1)
        sheet(b, P, col, uv, "WoodOld", up)
        Ri = barrel_r(H) - WALL
        sheet(b, np.stack([np.sin(A) * Ri, base + H, np.cos(A) * Ri], -1), np.array([64, 52, 40.]), uv, "WoodOld", -up)
        top = np.stack([np.stack([np.sin(a) * r, np.full(4, base + BARREL_H), np.cos(a) * r], -1) for r in (float(barrel_r(BARREL_H)), float(barrel_r(BARREL_H)) - WALL)])
        sheet(b, top, tone * 1.05, np.stack([np.broadcast_to(su + (a - a0) * .48, (2, 4)), np.broadcast_to([[sv], [sv + .02]], (2, 4))], -1), "WoodOld", np.array([0, 1., 0]))
    a = np.linspace(0, 2 * math.pi, 41)
    H, A = np.meshgrid(h, a, indexing="ij")                                            # lop kin giua hai mat van, khe khong nhin xuyen qua
    R = barrel_r(H) - WALL * .45
    dirs = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
    for s in (1, -1):
        sheet(b, np.stack([np.sin(A) * R, base + H, np.cos(A) * R], -1), np.array([40, 31, 24.]), np.stack([A * .5, H], -1), "WoodOld", dirs * s)
    for r, y, up in ((float(barrel_r(.06)) - WALL + .004, base + .05, 1), (float(barrel_r(0.0)) - .002, base + .015, -1)):   # day thung, trong va ngoai
        disc = np.stack([np.stack([np.sin(a) * q, np.full(41, y), np.cos(a) * q], -1) for q in (.002, r)])
        sheet(b, disc, np.array([48, 42, 33.]), np.stack([disc[..., 0], disc[..., 2]], -1), "WoodOld", np.array([0, up, 0.]))
    for y in (.085, .27, .57, .755):                                                   # dai sat
        w = .034
        Y, A = np.meshgrid(np.array([y - w / 2, y - w / 2, y + w / 2, y + w / 2]), a, indexing="ij")
        out = np.array([0., .0055, .0055, 0.])[:, None]
        R = barrel_r(Y) + out - .001
        dirs = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
        sheet(b, np.stack([np.sin(A) * R, base + Y, np.cos(A) * R], -1), np.array([72, 62, 56.]), np.stack([A, Y * 5], -1), "Metal", dirs)
    return b


def barrel_water():
    """Mat nuoc, ban kinh 1 de C# co gian theo do cao. Mau dinh xanh la la do sau."""
    b = env.Builder()
    a = np.linspace(0, 2 * math.pi, 41)
    P = np.stack([np.stack([np.sin(a) * q, 0 * a, np.cos(a) * q], -1) for q in np.linspace(.0005, 1, 7)])
    sheet(b, P, np.array([0, 255, 0, 255.]), P[..., [0, 2]] * .27, "Still", np.array([0, 1., 0]))
    return b


def gutter():
    """Mang khoet tu nua than cay, hoi doc ve phia truoc; ba tay do vao tuong, mot cot chac o dau hoi."""
    rng = random.Random(62)
    b = env.Builder()
    z = np.linspace(GUTTER_BACK[0], GUTTER_FRONT[0], 22)
    y = np.interp(z, [GUTTER_BACK[0], GUTTER_FRONT[0]], [GUTTER_BACK[1], GUTTER_FRONT[1]])
    wob = .006 * np.sin(z * 2.1) + .003 * np.sin(z * 5.3)
    a = np.linspace(-math.pi / 2 - .12, math.pi / 2 + .12, 13)
    Z, A = np.meshgrid(z, a, indexing="ij")
    tone = np.array([116, 98, 78.])
    for r, sign, c in ((.098, 1, tone), (.068, -1, tone * .55)):
        X = GUTTER_X + wob[:, None] + np.sin(A) * r * (1 + .03 * np.sin(Z * 3 + A * 2) * (sign > 0))
        Y = y[:, None] - np.cos(A) * r * (1 + .03 * np.sin(Z * 4 + A * 3) * (sign > 0))
        o = np.stack([np.sin(A), -np.cos(A), 0 * A], -1) * sign
        sheet(b, np.stack([X, Y, Z], -1), c, np.stack([A * .16, Z / 1.7], -1), "WoodOld", o)
    for s in (0, -1):                                    # hai mep tren
        q = np.stack([np.stack([GUTTER_X + wob + math.sin(a[s]) * r, y - math.cos(a[s]) * r, z], -1) for r in (.098, .068)])
        sheet(b, q, tone * 1.1, np.stack([np.broadcast_to([[0.], [.05]], (2, 22)), np.broadcast_to(z / 1.7, (2, 22))], -1), "WoodOld", np.array([0, 1., 0]))
    for e, d in ((0, -1.), (-1, 1.)):                    # hai dau
        q = np.stack([np.stack([GUTTER_X + wob[e] + np.sin(a) * r, y[e] - np.cos(a) * r, np.full(13, z[e])], -1) for r in (.098, .068)])
        sheet(b, q, tone * 1.25, np.stack([q[..., 0] * 1.6, q[..., 1] * 1.6], -1), "EndGrain", np.array([0, 0, d]))
    disc = np.stack([np.stack([GUTTER_X + wob[0] + np.sin(a) * r, y[0] - np.cos(a) * r, np.full(13, z[0] + .03)], -1) for r in (.001, .070)])
    sheet(b, disc, tone, disc[..., [0, 1]], "EndGrain", np.array([0, 0, 1.]))
    for bz in (-11.35, -10.55, -9.78):
        by = float(np.interp(bz, z, y)) - .098
        env.log(b, rng, (1.60, by - .024, bz), (GUTTER_X + .12, by - .024, bz), .026, .022, 9, 5, (124, 98, 72), .003, mat="Log")
        env.log(b, rng, (1.61, by - .42, bz), (GUTTER_X - .10, by - .040, bz), .020, .018, 8, 5, (118, 94, 70), .003, mat="Log")
        env.log(b, rng, (GUTTER_X + .115, by - .03, bz), (GUTTER_X + .115, by + .065, bz), .014, .012, 7, 3, (124, 98, 72), .0, mat="Log")
    pz = -8.40
    py = float(np.interp(pz, z, y)) - .098
    env.log(b, rng, (GUTTER_X, -.05, pz), (GUTTER_X, py - .02, pz), .044, .036, 12, 12, (128, 104, 80), .010, mat="Log")
    env.log(b, rng, (GUTTER_X - .125, py - .018, pz), (GUTTER_X + .125, py - .018, pz), .024, .024, 8, 3, (118, 94, 70), 0, mat="Log")
    for s in (-1, 1):
        env.log(b, rng, (GUTTER_X + s * .112, py - .02, pz), (GUTTER_X + s * .112, py + .06, pz), .013, .011, 7, 3, (118, 94, 70), 0, mat="Log")
    return b


# Binh tuoi: goc o tam day, voi chi ve +z, cao 0.17 m
CAN_R, CAN_H = .078, .155
ROSE = np.array([0, .215, .275])


def pipe(b, pts, r, color, mat="Metal", sides=12):
    """Ong cong tron di qua cac diem."""
    p, r = np.asarray(pts, float), np.broadcast_to(r, len(pts)).astype(float)
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    ref = np.array([1., 0, 0]) if abs(t[:, 0]).max() < .9 else np.array([0, 0, 1.])
    u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(t, u)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    d = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    sheet(b, p[:, None] + d * r[:, None, None], np.asarray(color, float), np.stack(np.broadcast_arrays(a[None] * .1, l[:, None] * 4), -1), mat, d)


def curve(pts, n):
    p = np.asarray(pts, float)
    q, t = np.linspace(0, len(p) - 1, n), np.arange(len(p))
    c = np.stack([np.interp(q, t, p[:, k]) for k in range(3)], 1)
    for _ in range(6):
        c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    return c


HANDLE_R = .0105


def handle():
    """Tim quai, tu mieng truoc len dinh roi xuong lung binh. Hands.cs chep bang diem nay."""
    return np.asarray(curve([(0, CAN_H - .002, .060), (0, .228, .052), (0, .266, .000), (0, .263, -.072), (0, .230, -.140), (0, .170, -.140), (0, .112, -.112), (0, .070, -CAN_R + .001)], 60))


def can():
    b = env.Builder()
    zinc, rust = np.array([150, 156, 154.]), np.array([128, 96, 72.])
    a = np.linspace(0, 2 * math.pi, 37)
    ring = lambda r, y: np.stack([np.sin(a) * r, np.full(37, y), np.cos(a) * r], -1)
    prof = [(CAN_R * .97, .0), (CAN_R, .006), (CAN_R, .040), (CAN_R + .0025, .044), (CAN_R + .0025, .050), (CAN_R, .054), (CAN_R, .118), (CAN_R + .0025, .122), (CAN_R + .0025, .128), (CAN_R, .132), (CAN_R, CAN_H)]
    P = np.stack([ring(r, y) for r, y in prof])
    out = np.stack([np.sin(a), 0 * a, np.cos(a)], -1)[None]
    old = np.clip(1 - P[..., 1:2] / .05, 0, 1) * .75
    uv = np.stack(np.broadcast_arrays(a[None] * .3, P[..., 1] * 4), -1)
    sheet(b, P, zinc * (1 - old) + rust * old, uv, "Metal", out)
    inner = np.stack([ring(CAN_R - .003, y) for y in (.004, .05, .10, CAN_H)])
    sheet(b, inner, zinc * .42, uv[:4], "Metal", -out)
    rim = np.stack([ring(r, y) for r, y in ((CAN_R + .003, CAN_H - .004), (CAN_R + .003, CAN_H + .002), (CAN_R - .003, CAN_H + .002))])
    sheet(b, rim, zinc * 1.1, uv[:3], "Metal", out * .5 + np.array([0, 1., 0]))
    for y, up in ((.004, 1.), (.0, -1.)):
        d = np.stack([ring(.001, y), ring(CAN_R * .97, y)])
        sheet(b, d, zinc * .42, d[..., [0, 2]] * 4, "Metal", np.array([0, up, 0]))
    # Nua nap truoc, giu nuoc khoi sanh ra khi nghieng
    c = np.linspace(-math.pi / 2, math.pi / 2, 19)
    lid = np.stack([np.stack([np.sin(c) * r, np.full(19, CAN_H + .001 + .010 * (1 - r / CAN_R)), np.cos(c) * r], -1) for r in (.001, CAN_R * .5, CAN_R)])
    sheet(b, lid, zinc * 1.03, lid[..., [0, 2]] * 4, "Metal", np.array([0, 1., 0]))
    # Voi, thanh giang, bong sen
    spout = curve([(0, .030, CAN_R - .006), (0, .075, .130), (0, .150, .205), ROSE - np.array([0, .018, .022])], 18)
    pipe(b, spout, np.linspace(.0165, .0095, 18), zinc * .97)
    pipe(b, [(0, .140, CAN_R - .002), (0, .150, .200)], .0035, zinc * .9, sides=8)
    ax = np.array([0, .634, .773])
    base = ROSE - ax * .028
    pipe(b, np.stack([base, base + ax * .010, base + ax * .026, base + ax * .028]), np.array([.0100, .0120, .0270, .0270]), np.array([164, 142, 96.]), sides=20)
    u, v = np.array([1., 0, 0]), np.cross(ax, [1., 0, 0])
    e = np.linspace(0, 2 * math.pi, 21)
    face = np.stack([ROSE + ax * (.003 * (1 - (r / .027) ** 2)) + r * (np.cos(e)[:, None] * u + np.sin(e)[:, None] * v) for r in (.0005, .013, .027)])
    sheet(b, face, np.array([172, 150, 102.]), face[..., :2] * 6, "Metal", ax)
    for k in range(48):                                   # lo nuoc, trung voi can_stream()
        r, w = .0245 * math.sqrt((k + .5) / 48), k * 2.39996
        at = ROSE + ax * (.0034 * (1 - (r / .027) ** 2) + .0004) + r * (math.cos(w) * u + math.sin(w) * v)
        g = np.stack([at + q * (np.cos(e[::4])[:, None] * u + np.sin(e[::4])[:, None] * v) for q in (.0002, .0011)])
        sheet(b, g, np.array([38, 34, 30.]), g[..., :2], "Metal", ax)
    # Quai: vong tu mieng truoc ra lung binh
    # Ong tron 21 mm cho vua nam tay; phia tren de xach, doan dung phia sau de cam khi nghieng binh.
    h = handle()
    q = np.linspace(0, 1, len(h))
    pipe(b, h, np.interp(q, [0, .08, .20, .86, .95, 1], [.0070, .0078, HANDLE_R, HANDLE_R, .0078, .0070]), zinc * .92, sides=16)
    return b


def strands(starts, dirs, sizes, rows):
    """Dai mong cho LucentPour.shader. Cho dung la mieng tia, NORMAL la huong phun, mau do: co tia, xanh la: so rieng,
    uv.x: mep dai, uv.y: tuoi cua nuoc 0..1. Shader tu tinh duong roi."""
    b = env.Builder()
    rng = np.random.default_rng(8)
    q = np.linspace(0, 1, rows)
    i = np.arange(rows * 2).reshape(rows, 2)
    f = np.concatenate([np.stack([i[:-1, 0], i[1:, 0], i[1:, 1]], 1), np.stack([i[:-1, 0], i[1:, 1], i[:-1, 1]], 1)])
    for p, d, s in zip(starts, dirs, sizes):
        col = np.array([255 * s, 255 * rng.random(), 0, 255.])
        b.add(np.tile(np.asarray(p, float), (rows * 2, 1)), np.asarray(d, float), np.tile(col, (rows * 2, 1)), f, np.stack([np.tile([0., 1.], rows), np.repeat(q, 2)], 1), "Pour")
    return b


def gutter_stream():
    """Ba nhanh lon xoan vao nhau (tong tiet dien bang dong chinh) va vai tia nho tach ra o mep mang. Goc o mieng mang."""
    return strands([(0, 0, 0), (.007, .001, 0), (-.007, .001, 0), (.022, .004, 0), (-.019, .003, 0), (.013, .002, 0), (-.030, .010, 0), (.004, 0, 0), (-.011, .001, 0)],
                   [(0, 0, 1), (-.018, 0, 1.03), (.020, 0, .97), (.06, 0, .92), (-.05, 0, .86), (-.04, 0, 1.10), (-.09, 0, .72), (.07, 0, 1.16), (.03, 0, .78)],
                   [.66, .55, .47, .26, .22, .17, .15, .13, .11], 90)


def can_stream():
    """48 lo cua bong sen. Goc o bong sen, truc nhu binh: voi chi ve +z."""
    ax = np.array([0, .634, .773])
    u, v = np.array([1., 0, 0]), np.cross(ax, [1., 0, 0])
    P, D, S = [], [], []
    rng = np.random.default_rng(3)
    for k in range(48):                                   # xep deu tren mat hoi vong, tia ngoai loe ra
        r, a = .0245 * math.sqrt((k + .5) / 48), k * 2.39996
        o = math.cos(a) * u + math.sin(a) * v
        d = ax + o * (r / .0245) * .115 + rng.normal(0, .012, 3)
        P.append(o * r); D.append(d / np.linalg.norm(d) * rng.uniform(.95, 1.04)); S.append(rng.uniform(.80, 1.0))
    return strands(P, D, S, 22)


def overflow():
    """Vet nuoc tran doc thanh thung, nam sat go va vuot qua dai sat."""
    b = env.Builder()
    h = np.linspace(BARREL_H + .004, .0, 60)
    for k, a0 in enumerate((.25, .95, 1.75, 2.6, -.55, -1.5, 3.6)):
        a = a0 + np.linspace(-.13, .13, 7)
        H, A = np.meshgrid(h, a, indexing="ij")
        hoop = sum(np.exp(-((h - y) / .024) ** 4) for y in (.085, .27, .57, .755))
        R = barrel_r(H) + .0025 + .0060 * hoop[:, None]
        out = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
        P = np.stack([np.sin(A) * R, .055 + H, np.cos(A) * R], -1)
        uv = np.stack(np.broadcast_arrays(np.linspace(0, 1, 7)[None], (h[0] - h)[:, None]), -1)
        sheet(b, P, np.array([36. * k + 12, 0, 0, 255]), uv, "Trickle", out)
    return b


# ------------------------------------------------------------------ Tieng mua: tong hop, khong lay tu dau
def shaped(n, rng, f0, f1, slope):
    """Tieng xao xac co dai tan f0..f1, lap lai lien mach."""
    f = np.fft.rfftfreq(n, 1 / RATE)
    g = np.exp(-(np.clip(f0 - f, 0, None) / (f0 * .4)) ** 2) * np.exp(-(np.clip(f - f1, 0, None) / (f1 * .35)) ** 2) * (np.maximum(f, 40) / 1000) ** -slope
    x = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) * g, n)
    return x / x.std()


def drops(n, rng, rate, f0, f1, decay, power=2.2):
    """Tung giot roi: tieng 'tach' ngan, cao do va do lon ngau nhien."""
    out = np.zeros(n)
    m = int(.05 * RATE); t = np.arange(m) / RATE
    for _ in range(int(rate * n / RATE)):
        f = math.exp(rng.uniform(math.log(f0), math.log(f1)))
        d = np.sin(2 * math.pi * f * t * (1 + .10 * t / .05)) * np.exp(-t * decay * rng.uniform(.7, 1.6)) * rng.random() ** power
        out[(rng.integers(n) + np.arange(m)) % n] += d
    return out


def sounds(folder):
    rng = np.random.default_rng(71)
    n = 14 * RATE
    slow = lambda k: 1 + .10 * np.sin(2 * math.pi * k * np.arange(n) / n + k)
    rain = np.stack([.30 * shaped(n, rng, 900, 7500, .35) * slow(2) + .16 * shaped(n, rng, 250, 1400, .5) * slow(3) + 1.5 * drops(n, rng, 260, 1500, 7000, 260) for _ in range(2)])
    write_wav(os.path.join(folder, "A_Rain.wav"), rain * .8)
    roof = np.stack([.10 * shaped(n, rng, 160, 1300, .5) * slow(3) + 1.9 * drops(n, rng, 190, 240, 1500, 130, 2.6) for _ in range(2)])
    write_wav(os.path.join(folder, "A_RainRoof.wav"), roof)
    n = 9 * RATE
    pour = .16 * shaped(n, rng, 500, 3800, .5) * (1 + .35 * shaped(n, rng, 1.2, 5, 0)).clip(.2, 2) + 1.4 * drops(n, rng, 46, 380, 1500, 60, 1.6)
    write_wav(os.path.join(folder, "A_Pour.wav"), pour)


def metal(folder):
    """Kem cu: hoa kem mo, vai vet xuoc va dom oxi. Trung binh xam 128 nhu cac anh chi tiet khac."""
    import cv2
    n, rng = 512, np.random.default_rng(5)
    def soft(s):
        f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None] ** 2
        x = np.fft.ifft2(np.fft.fft2(rng.normal(0, 1, (n, n))) * np.exp(-f * (s * 4.4) ** 2)).real
        return x / x.std()
    pts = rng.integers(0, n, (420, 2)); tone = rng.normal(0, 1, 420)
    yy, xx = np.mgrid[:n, :n]
    best, pick = np.full((n, n), 1e9), np.zeros((n, n))
    for (py, px), t in zip(pts, tone):
        dy, dx = np.abs(yy - py), np.abs(xx - px)
        d = np.hypot(np.minimum(dy, n - dy), np.minimum(dx, n - dx))
        pick = np.where(d < best, t, pick); best = np.minimum(best, d)
    pick = cv2.GaussianBlur(pick, (0, 0), 1.2)
    h = .45 * pick + .55 * soft(18) + .5 * soft(4) + .35 * soft(1)
    spot = np.clip(soft(7) - 1.7, 0, 1)
    g = 128 + 9 * h
    img = np.stack([g * (1 - .16 * spot), g * (1 - .20 * spot), g * (1 - .30 * spot)], -1)
    img *= 128 / img.mean()
    cv2.imwrite(os.path.join(folder, "T_Metal.png"), np.clip(img, 0, 255).astype("u1")[..., ::-1])
    q = .25 * soft(18) + .3 * soft(4) - 1.0 * spot
    gx, gy = np.gradient(q, axis=1), np.gradient(q, axis=0)
    m = np.stack([-gx * 1.2, gy * 1.2, np.ones_like(q)], -1)
    m /= np.linalg.norm(m, axis=2, keepdims=True)
    cv2.imwrite(os.path.join(folder, "T_Metal_N.png"), ((m * .5 + .5) * 255).astype("u1")[..., ::-1])


def main():
    out, tex = sys.argv[sys.argv.index("--") + 1:][:2]
    for name, f in (("rain_barrel", barrel), ("rain_barrel_water", barrel_water), ("rain_gutter", gutter), ("rain_can", can), ("rain_gutter_stream", gutter_stream), ("rain_can_stream", can_stream), ("rain_overflow", overflow)):
        f().write(os.path.join(out, name + ".lmesh"))
    metal(tex)
    sounds(tex)
    print("LUCENT_RAIN_OK")


if __name__ == "__main__":
    main()
