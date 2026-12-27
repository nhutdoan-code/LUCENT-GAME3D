"""Dung cac loai vat ghe tham: se thong vang (Spinus spinus), ong nghe dat (Bombus terrestris), buom vang chanh (Gonepteryx rhamni).
Dung: python3 build_guests.py -- <thu muc xuat> <thu muc am thanh>
Moi con la vai phan roi, game tu ghep va cu dong: than, dau, canh, chan. Truc: x phai, y len, z toi truoc. Don vi trong file nay la mm."""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_environment as env

Builder, unit = env.Builder, env.unit_rows
MM = 0.001


def grid(b, p, c, out=None, mat="Feather", ao=255.0, center=None):
    """p: (a, b, 3) mm. Phap tuyen quay theo huong out, hoac quay ra xa center (mot diem hay moi hang mot diem)."""
    a, k = p.shape[:2]
    i = np.arange(a * k).reshape(a, k)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    P = p.reshape(-1, 3)
    g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    n = np.zeros_like(P)
    for j in range(3):
        np.add.at(n, f[:, j], g)
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    ref = np.asarray(out, float) if center is None else (p - np.asarray(center, float)).reshape(-1, 3)
    if (n * ref).sum() < 0:
        n, f = -n, f[:, [0, 2, 1]]
    c = np.broadcast_to(np.asarray(c, float), p.shape).reshape(-1, 3)
    a4 = np.broadcast_to(np.asarray(ao, float), (a, k)).reshape(-1, 1)
    b.add(P * MM, n, np.concatenate([c, a4], 1), f, mat=mat)


def tube(b, pts, r, color, sides=7, mat="Feather"):
    pts = np.asarray(pts, float)
    r = np.broadcast_to(np.asarray(r, float), (len(pts),))
    t = np.gradient(pts, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross(t, [0.31, 0.2, 0.93] if abs(t[0][2]) < .9 else [1, .1, 0]); u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(t, u)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    p = pts[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])
    c = np.asarray(color, float)
    grid(b, p, c if c.ndim == 1 else np.repeat(c[:, None], sides + 1, 1), mat=mat, center=pts[:, None])


def feather(b, root, tail, normal, length, width, base, tip=None, edge=None, shaft=.18, lift=.10, rows=5, cols=5, point=1.0, ao=(150, 255), curve=0.0):
    """Mot chiec long vu: goc o root, ngon huong ve tail, mat ngoai theo normal."""
    tail, normal = np.asarray(tail, float), np.asarray(normal, float)
    tail = tail - normal * (tail @ normal) / (normal @ normal)
    tail /= np.linalg.norm(tail)
    normal = normal / np.linalg.norm(normal)
    side = np.cross(normal, tail)
    x, y = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, cols), indexing="ij")
    w = width * .5 * np.clip(.45 + 1.5 * x, 0, 1) * np.sqrt(np.clip(1 - np.clip((x - .62) / .385, 0, 1) ** (2 * point), 0, 1))
    p = np.asarray(root, float) + (length * x)[..., None] * tail + (y * w)[..., None] * side + (length * (lift * x - .18 * lift * x * x) - .10 * width * y * y - curve * length * x * x)[..., None] * normal
    base = np.asarray(base, float)
    c = np.broadcast_to(base, p.shape).copy()
    if tip is not None:
        k = np.clip((x - .52) / .22, 0, 1)[..., None]
        c = c * (1 - k) + np.asarray(tip, float) * k
    if edge is not None:
        k = (np.clip((np.abs(y) - .55) / .3, 0, 1) * np.clip(x * 2, 0, 1))[..., None]
        c = c * (1 - k) + np.asarray(edge, float) * k
    c = c * (1 - shaft * np.exp(-(y / .22) ** 2) * (1 - .4 * x))[..., None] * (.90 + .14 * x)[..., None]
    grid(b, p, c, normal, ao=ao[0] + (ao[1] - ao[0]) * np.clip(x * 1.5, 0, 1))


mix = lambda a, c, k: np.asarray(a, float) * (1 - k) + np.asarray(c, float) * k
step = lambda a, c, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
OLIVE, YELLOW, LEMON, WHITE, BLACK = (108, 116, 56), (212, 190, 58), (224, 208, 88), (234, 230, 212), (30, 28, 27)

# ------------------------------------------------------------------ Than chim
BZ = np.array([-31, -25, -15, -3, 8, 17, 24, 31.0])
BR = np.array([4.5, 9.0, 14.8, 18.0, 18.0, 16.0, 13.4, 9.6])
BY = np.array([3.5, 2.5, .5, -1.0, -.4, 2.2, 5.0, 8.0])


def smooth_interp(z, X, Y):
    t = np.clip(np.interp(z, X, np.arange(len(X))), 0, len(X) - 1.0001)
    i = np.floor(t).astype(int); f = t - i
    g = lambda k: Y[np.clip(k, 0, len(X) - 1)]
    a, b_, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b_ + (c - a) * f + (2 * a - 5 * b_ + 4 * c - d) * f ** 2 + (3 * b_ - a - 3 * c + d) * f ** 3)


def body_at(z, th, puff=0.0):
    """th: 0 tren lung, pi duoi bung, dau duong la ben phai."""
    r, y0 = smooth_interp(z, BZ, BR) + puff, smooth_interp(z, BZ, BY)
    return np.stack([np.sin(th) * r * .94, y0 + np.cos(th) * r * 1.04, z + 0 * th], -1)


def body_color(z, th, rng):
    a = abs(math.degrees(math.atan2(math.sin(th), math.cos(th))))
    streak = 0.0
    if a < 72:
        c = mix(YELLOW, OLIVE, float(step(-21, -12, z)))
        c = mix(c, OLIVE, .15)
        streak = .62 if z > -13 and rng.random() < .55 else .1
    elif a < 118:
        k = float(step(-6, 10, z))
        c = mix(mix(WHITE, LEMON, .30), mix(YELLOW, OLIVE, .35 * (1 - (a - 72) / 46)), k)
        streak = .72 if z < 8 and rng.random() < .55 else .05
    else:
        c = mix(WHITE, YELLOW, float(step(-7, 7, z)))
        streak = .45 if z < -12 and rng.random() < .5 else 0
    return c * rng.uniform(.93, 1.06), streak


def bird_body():
    rng = random.Random(3)
    b = Builder()
    z, th = np.meshgrid(np.linspace(-30, 30.5, 26), np.linspace(-math.pi, math.pi, 29), indexing="ij")
    a = np.abs(np.degrees(th))
    under = np.where((a < 75)[..., None], np.array([78.0, 84, 40]), np.where((a < 118)[..., None], np.array([170.0, 160, 90]), np.array([196.0, 188, 140])))
    grid(b, body_at(z, th, -.5), under, ao=170, center=np.stack([0 * z, smooth_interp(z, BZ, BY), z], -1))
    row = 0
    for zz in np.arange(-27, 31, 2.3):         # hang sau nam duoi, hang truoc de len
        r = float(smooth_interp(zz, BZ, BR))
        n = max(9, int(2 * math.pi * r / 3.9))
        for k in range(n):
            t = 2 * math.pi * (k + .5 * (row % 2) + rng.uniform(-.13, .13)) / n
            z1 = zz + rng.uniform(-.5, .5)
            p = body_at(np.float64(z1), np.float64(t), .15)
            q = body_at(np.float64(z1 - 2), np.float64(t), .15)
            along = body_at(np.float64(z1 + 1), np.float64(t)) - body_at(np.float64(z1 - 1), np.float64(t))
            nrm = np.cross(body_at(np.float64(z1), np.float64(t + .02)) - body_at(np.float64(z1), np.float64(t - .02)), along)
            nrm = nrm / np.linalg.norm(nrm) * (1 if nrm @ np.array([math.sin(t), math.cos(t), 0]) > 0 else -1)
            c, s = body_color(z1, t, rng)
            feather(b, p, q - p, nrm, rng.uniform(7.0, 8.6), rng.uniform(5.0, 6.0), c, edge=mix(c, (255, 250, 215), .10), shaft=s, lift=.022, rows=4, cols=5, ao=(205, 255))
        row += 1
    # Duoi: 12 long, xe doi, long ngoai vang o goc
    for k in range(12):
        s = (k - 5.5) / 5.5
        yaw = s * .13
        l = 41 + 5 * abs(s)
        d = np.array([math.sin(yaw), -.04, -math.cos(yaw)])
        yel = abs(s) > .25
        feather(b, (s * 4.6, 4.6 - .42 * abs(k - 5.5), -25), d, (0.12 * s, 1, 0), l, 7.6, YELLOW if yel else BLACK, tip=BLACK, edge=None if yel else (150, 146, 60), shaft=.25, lift=0, rows=8, point=.8, ao=(190, 255))
    for k in range(9):                         # long phu goc duoi
        s = (k - 4) / 4
        feather(b, (s * 5.5, 7.2 - 2.2 * abs(s), -22), (s * .25, -.10, -1), (s * .5, 1, 0), 13, 6, mix(YELLOW, OLIVE, .22), edge=LEMON, lift=.02)
        feather(b, (s * 5.5, -3.4 + 1.6 * abs(s), -22), (s * .22, .12, -1), (s * .5, -1, 0), 14, 6.4, WHITE, shaft=.4, lift=.02)
    return b


# ------------------------------------------------------------------ Dau: goc o co, tam so o (0, 6, 5)
HC = np.array([0, 5.5, 5.0])


def head_at(a, t, puff=0.0):
    """a: 0 dinh dau, pi cam; t: 0 phia truoc, pi sau gay."""
    r = 11.0 + puff
    d = np.stack([np.sin(a) * np.sin(t), np.cos(a), np.sin(a) * np.cos(t)], -1)
    k = np.array([.90, .96, 1.06])
    return HC + d * r * k, d


def head_color(d, rng):
    x, y, z = abs(d[0]), d[1], d[2]
    if y > .50 + .22 * max(0, -z) + .10 * x and z > -.62 or z > .78 and y > .12:
        return np.array(BLACK, float), .0                                   # chop den
    if y < -.50 and z > .42 and x < .42:
        return np.array(BLACK, float), .0                                   # cam den
    ear = math.hypot((z + .02) / .46, (y + .02) / .36)
    if ear < 1 and x > .5:
        return mix((128, 128, 48), YELLOW, .25 + .35 * ear), .1             # ma xanh o liu
    if y > .10 and z < -.35:
        return mix(OLIVE, YELLOW, .25), .35
    return mix(YELLOW, LEMON, rng.uniform(0, .5)), .02


def bird_head():
    rng = random.Random(5)
    b = Builder()
    a, t = np.meshgrid(np.linspace(0, math.pi, 17), np.linspace(-math.pi, math.pi, 25), indexing="ij")
    p, d = head_at(a, t, -.4)
    c = np.array([[head_color(d[i, j], random.Random(1))[0] for j in range(25)] for i in range(17)]) * .8
    grid(b, p, c, ao=200, center=HC)
    items = []
    for i in range(620):                       # long nho, tu mo ve sau gay
        y = 1 - 2 * (i + .5) / 620
        ang = i * 2.39996
        d = np.array([math.sqrt(1 - y * y) * math.sin(ang), y, math.sqrt(1 - y * y) * math.cos(ang)])
        front = d @ np.array([0, -.10, .995])
        eye = math.hypot((d[2] - .50) / .19, (d[1] - .22) / .19)
        if front > .90 or eye < 1 and abs(d[0]) > .5:
            continue
        items.append((front, d))
    for front, d in sorted(items, key=lambda q: q[0]):
        c, s = head_color(d, rng)
        p = HC + d * 11.0 * np.array([.90, .96, 1.06])
        away = np.array([d[0] * .2, -.25 + .25 * d[1], -1.0])
        feather(b, p, away, d, rng.uniform(3.2, 4.2), rng.uniform(2.4, 3.0), c * rng.uniform(.93, 1.06), shaft=s, lift=.02, rows=4, cols=4, ao=(210, 255))
    for s in (-1, 1):                          # mat: bong den, vien mi
        e = HC + np.array([s * 8.7, 2.3, 5.4])
        a, t = np.meshgrid(np.linspace(0, math.pi, 9), np.linspace(0, 2 * math.pi, 13), indexing="ij")
        ball = np.stack([np.sin(a) * np.cos(t), np.cos(a), np.sin(a) * np.sin(t)], -1)
        glint = np.exp(-(((ball - np.array([s * .55, .72, .42])) ** 2).sum(-1)) / .035)[..., None]
        grid(b, e + ball * np.array([1.3, 1.75, 1.75]), np.array([20.0, 15, 13]) * (1 - glint) + 245 * glint, ao=255, center=e)
        t = np.linspace(0, 2 * math.pi, 17)
        tube(b, e + np.stack([0 * t + s * .55, np.cos(t) * 1.95, np.sin(t) * 1.95], 1), .36, (150, 140, 74), 5)
    # Mo: nhon, thang, mau sung
    for up in (1, -1):
        s, t = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, math.pi, 9), indexing="ij")
        r = (3.0 if up > 0 else 2.4) * (1 - s) ** .80 + .06
        y0 = up * .12 + (.3 - 1.3 * s if up > 0 else -.35 - .4 * s)
        p = np.stack([np.cos(t) * r * .84, y0 + up * np.sin(t) * r * (1 - .1 * s), 9.6 + 9.4 * s * (1 if up > 0 else .93)], -1) + HC + np.array([0, -1.2, 0])
        grid(b, p, mix((176, 146, 122), (74, 60, 54), step(.35, 1, s)[..., None]), ao=235, center=HC + np.array([0, -1.2 - up * 2, 12]))
    return b


# ------------------------------------------------------------------ Canh xep: ben phai; ben trai la anh guong
def side_at(s, q, puff):
    """s: 0 vai, 1 ngon canh; q: 0 mep tren, 1 mep duoi."""
    z = 19 - 62 * s
    th = math.radians(34 + (66 - 34 * s) * q)
    r = max(float(smooth_interp(max(z, -24.0), BZ, BR)), 8.8 - 5.0 * max(0, s - .7) / .3) + .5 + puff * .45
    y0 = float(smooth_interp(max(z, -24.0), BZ, BY)) + 1.0
    p = np.array([math.sin(th) * r * .95, y0 + math.cos(th) * r, z])
    return p, np.array([math.sin(th), math.cos(th), 0.05])


def bird_wing_folded():
    rng = random.Random(9)
    b = Builder()
    dark, pale = np.array([38.0, 35, 32]), (188, 178, 92)
    def lay(s, q, length, width, puff, base, slope=0.0, **k):
        p, n = side_at(s, q, puff)
        e, _ = side_at(min(1, s + .12), q + slope * .12, puff)
        feather(b, p, e - p, n, length, width, base, **k)
    for k in range(7):                         # long canh so cap, dai toi tren duoi
        lay(.42 + .010 * k, .92 - .10 * k, 38 - 2.4 * k, 5.4, 1.2 + .16 * k, dark, edge=pale if k % 2 else (120, 116, 60), shaft=.1, lift=-.01, rows=9, slope=-.6, point=.8)
    for k in range(6):                         # mang vang o goc long so cap
        lay(.40 + .008 * k, .90 - .11 * k, 10.5, 5.2, 2.3 + .16 * k, YELLOW, edge=LEMON, shaft=.06, lift=0, slope=-.5)
    for k in range(6):                         # long tam cap
        lay(.36 + .02 * k, .42 - .075 * k, 24 - 1.5 * k, 7.0, 2.6 + .30 * k, dark, edge=(206, 198, 128), shaft=.1, lift=0, rows=7, slope=-.1)
    for k in range(10):                        # long phu lon: den, ngon vang -> vach canh
        lay(.25 + .004 * k, .97 - .098 * k, 12.5, 6.2, 3.3 + .06 * k, dark, tip=YELLOW, shaft=.08, lift=.01, slope=-.12)
    for k in range(9):                         # long phu giua: den, ngon trang vang
        lay(.155 + .004 * k, .96 - .105 * k, 9.0, 5.8, 3.9, dark, tip=mix(LEMON, WHITE, .35), shaft=.08, lift=.01)
    for r in range(3):                         # long phu nho mau o liu
        for k in range(9):
            lay(.02 + .045 * (2 - r) , .98 - .108 * k - .05 * (r % 2), 7.6, 5.6, 4.0 + .15 * r, mix(OLIVE, YELLOW, .12) * rng.uniform(.88, 1.08), shaft=.35, lift=.02)
    return b


# ------------------------------------------------------------------ Canh dang rong: ben phai, ban le o goc toa do
def bird_wing_open():
    rng = random.Random(12)
    b = Builder()
    up = np.array([0, 1.0, 0])
    dark = np.array([42.0, 39, 36])
    lead = lambda s: np.array([92 * s, 3.0 * math.sin(s * 3.1), 9 * math.sin(min(1, s * 1.9) * math.pi / 2) - 13 * s ** 2.2])
    for k in range(18):                        # 9 long thu cap, 9 long so cap xoe quat
        s = (k + .5) / 18
        outer = max(0.0, (s - .48) / .52)
        base = lead(.04 + .80 * s) + np.array([0, -.10 * k * .2, -4.0])
        ang = .02 + 1.18 * outer ** 1.15
        l = 33 + 22 * math.sin(min(1, outer * 1.25) * math.pi / 2) - 9 * outer ** 5
        d = np.array([math.sin(ang), -.05, -math.cos(ang)])
        for yellow in (0, 1):
            if yellow:
                feather(b, base + up * .25, d, up, l * .46, 8.0, YELLOW, tip=mix(YELLOW, dark, .4), shaft=.10, lift=.0, rows=5, ao=(210, 255))
            else:
                feather(b, base, d, up, l, 8.4, dark, edge=(128, 122, 72), shaft=.2, lift=.03, rows=8, point=.85, ao=(200, 255), curve=.05)
    for row, (n, l, off, c, tip) in enumerate(((17, 14, -1.5, dark, YELLOW), (15, 10, 1.0, dark, mix(LEMON, WHITE, .3)), (15, 7.5, 3.2, mix(OLIVE, YELLOW, .15), None), (15, 6, 5.2, mix(OLIVE, YELLOW, .15), None))):
        for k in range(n):
            s = (k + .5) / n * (.90 if row == 0 else .74)
            ang = .02 + .8 * max(0.0, (s - .5) / .5)
            feather(b, lead(s) + np.array([0, .6 + .35 * row, off - 1.0]), (math.sin(ang), 0, -math.cos(ang)), up, l, 7.6, np.asarray(c) * rng.uniform(.9, 1.08), tip=tip, shaft=.15, lift=.02, ao=(200, 255))
    tube(b, [lead(s) + np.array([0, .3, 3.2 * (1 - s)]) for s in np.linspace(0, .95, 14)], np.linspace(2.6, .5, 14), (98, 104, 46), 7)
    return b


def bird_legs():
    """Goc o giua hai ban chan, cao 24 mm toi bung."""
    b = Builder()
    skin = (92, 68, 60)
    for s in (-1, 1):
        x = s * 6.5
        tube(b, [(x * .8, 27, -4), (x, 17, -7.5), (x, 15.6, -7.8)], (2.8, 1.5, .9), mix(WHITE, YELLOW, .3), 8)
        tube(b, [(x, 16.4, -7.8), (x, 9, -4), (x, 1.2, 0)], (.85, .62, .70), skin, 7)
        for yaw, l in ((-.42, 8.5), (0, 10.5), (.42, 8.5), (math.pi, 8.0)):
            q = np.linspace(0, 1, 6)
            d = np.array([math.sin(yaw), 0, math.cos(yaw)])
            tube(b, np.array([x, 1.0, 0]) + d * (l * q)[:, None] + np.array([0, 1.0, 0]) * (.7 * np.sin(q * 6) * (1 - q) - .4 * q)[:, None], .62 - .28 * q, skin, 6)
            tube(b, [np.array([x, .8, 0]) + d * l, np.array([x, .9, 0]) + d * (l + 1.6), np.array([x, -.3, 0]) + d * (l + 2.8)], (.30, .22, .05), (46, 38, 36), 5)
    return b


# ------------------------------------------------------------------ Ong nghe dat
def fuzz(b, rng, center, radii, n, color, length, back=.5, keep=lambda d: True, bald=None):
    """Long to: moi soi la mot tam giac manh."""
    c0, R = np.asarray(center, float), np.asarray(radii, float)
    P, N, C, F = [], [], [], []
    for i in range(n):
        y = 1 - 2 * (i + .5) / n; a = i * 2.39996
        d = np.array([math.sqrt(1 - y * y) * math.sin(a), y, math.sqrt(1 - y * y) * math.cos(a)])
        if not keep(d):
            continue
        nrm = d / R; nrm /= np.linalg.norm(nrm)
        o = nrm + np.array([rng.gauss(0, .22), rng.gauss(0, .22), rng.gauss(0, .22) - back]); o /= np.linalg.norm(o)
        side = np.cross(o, [rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)]); side /= np.linalg.norm(side)
        l, p = length * rng.uniform(.7, 1.25), c0 + d * R
        c = np.asarray(color(d), float) * rng.uniform(.82, 1.12)
        k = len(P)
        P += [p - side * .13, p + side * .13, p + o * l]
        N += [nrm, nrm, nrm]
        C += [np.append(c * .62, 170), np.append(c * .62, 170), np.append(c, 255)]
        F.append((k, k + 1, k + 2))
    b.add(np.array(P) * MM, np.array(N), np.array(C), np.array(F), mat="Feather")


def blob(b, center, radii, color, n=14, mat="Feather"):
    a, t = np.meshgrid(np.linspace(0, math.pi, n), np.linspace(0, 2 * math.pi, n + 5), indexing="ij")
    d = np.stack([np.sin(a) * np.cos(t), np.cos(a), np.sin(a) * np.sin(t)], -1)
    c = color(d) if callable(color) else color
    grid(b, np.asarray(center, float) + d * np.asarray(radii, float), c, mat=mat, ao=220, center=center)


def bee_body():
    rng = random.Random(2)
    b = Builder()
    ink, gold, white = (30, 26, 24), (226, 172, 40), (236, 230, 214)
    blob(b, (0, 0, 2), (4.0, 3.7, 4.2), lambda d: np.where(((d[..., 2] > .30) & (d[..., 1] > -.6))[..., None], np.array(gold) * .7, np.array(ink, float)), 22)
    collar = lambda d: gold if d[2] > .30 and d[1] > -.60 else ink
    fuzz(b, rng, (0, 0, 2), (4.0, 3.7, 4.2), 2300, collar, 1.8, .15)
    def band(d):
        z = d[2]
        return ink if z > .52 else gold if z > .12 else ink if z > -.28 else white
    blob(b, (0, -.8, -7.6), (4.5, 4.0, 6.6), lambda d: np.array([[np.asarray(band(q), float) * .72 for q in r] for r in d]), 26)
    fuzz(b, rng, (0, -.8, -7.6), (4.5, 4.0, 6.6), 3000, band, 1.35, .85)
    blob(b, (0, -.6, 7.0), (2.3, 2.5, 1.7), ink)
    fuzz(b, rng, (0, -.6, 7.0), (2.3, 2.5, 1.7), 320, lambda d: ink, 1.0, .1, lambda d: abs(d[0]) < .7)
    for s in (-1, 1):
        blob(b, (s * 1.95, -.5, 7.2), (.75, 1.7, 1.05), (44, 34, 30), 8)
        t = np.linspace(0, 1, 8)
        tube(b, np.stack([s * (.7 + 1.5 * t), .6 + 1.4 * np.sin(t * 2.2), 8.4 + 3.4 * t], 1), .20, ink, 5)
        for z, l, basket in ((4.2, 5.0, 0), (2.0, 5.8, 0), (-.6, 7.6, 1)):
            q = np.array([[s * 2.2, -2.6, z], [s * (2.2 + l * .55), -2.4, z - (1.6 if basket else -.6)], [s * (2.2 + l * .62), -5.0, z - (3.6 if basket else -.9)], [s * (2.0 + l * .60), -6.8, z - (4.8 if basket else -2.0)]])
            tube(b, q, (.55, .55, .42, .18), ink, 6)
            if basket:                         # gio phan hoa mau cam
                blob(b, q[2] + np.array([s * .35, .4, .3]), (.85, 1.35, 1.0), (222, 150, 40), 9)
    tube(b, [(0, -2.2, 7.8), (0, -3.6, 8.2), (0, -5.0, 7.7)], (.32, .24, .14), (70, 46, 34), 5)
    return b


def outline(points, n):
    """Duong cong kin muot di qua cac diem."""
    p = np.asarray(points, float)
    t = np.linspace(0, len(p), n, endpoint=False)
    i = np.floor(t).astype(int); f = (t - i)[:, None]
    g = lambda k: p[(i + k) % len(p)]
    return .5 * (2 * g(0) + (g(1) - g(-1)) * f + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * f ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * f ** 3)


def membrane(b, pts, color, mat, y0=0.0, rings=9, n=64, bulge=.4, alpha=None):
    """Tam canh mong: to tu goc (0, 0) ra vien. pts: (x, z)."""
    o = outline(pts, n)
    o = np.concatenate([o, o[:1]])
    r = np.linspace(0, 1, rings)[:, None, None]
    root = np.asarray(pts[0], float)
    q = root + (o[None] - root) * r
    d = np.linalg.norm(q, axis=-1)
    p = np.stack([q[..., 0], y0 + bulge * np.sin(d * .12), q[..., 1]], -1)
    ang = np.arctan2(q[..., 1], q[..., 0])
    c = color(q[..., 0], q[..., 1], np.broadcast_to(r[..., 0], d.shape), ang)
    grid(b, p, c, (0, 1.0, 0), mat, 255 if alpha is None else alpha(r[..., 0] + 0 * d, ang))


def bee_wing():
    b = Builder()
    vein = lambda a, n: np.exp(-((np.mod(a * n, 1) - .5) / .10) ** 2)
    col = lambda x, z, r, a: np.stack([96 - 40 * vein(a, 3), 84 - 38 * vein(a, 3), 70 - 34 * vein(a, 3)], -1)
    alp = lambda r, a: np.clip(70 + 120 * vein(a, 3) + 110 * np.clip((r - .93) / .05, 0, 1), 0, 220)
    membrane(b, [(0, 0), (5, 2.6), (11.5, 2.8), (15.4, .8), (15.2, -2.0), (10.5, -3.4), (4, -1.8)], col, "InsectWing", 0, alpha=alp)
    membrane(b, [(0, -1), (4, -1.6), (9.2, -3.2), (10.2, -5.2), (7.2, -6.6), (2.5, -4.6)], col, "InsectWing", -.3, alpha=alp)
    return b


# ------------------------------------------------------------------ Buom vang chanh
def butterfly_wing():
    b = Builder()
    fore = [(0, 1), (5, 8), (13, 17), (22, 24.5), (28.5, 28), (28.2, 24.5), (26.8, 18), (26, 11), (25, 4.5), (16, 1.0), (6, -1)]
    hind = [(0, -1), (9, 1.5), (18, 1.5), (23.5, -2.5), (24, -8), (22.6, -12.6), (24.6, -17.4), (19.2, -17.6), (13, -17.4), (6, -14.5), (1.5, -8)]

    def paint(spot, veins):
        def f(x, z, r, a):
            c = np.array([216.0, 218, 74]) * (1 - .10 * (1 - r)[..., None]) + np.array([10.0, 14, 34]) * (1 - r)[..., None] * .5
            v = np.zeros_like(x)
            for q in veins:
                v = np.maximum(v, np.exp(-((a - q) / .022) ** 2) * np.clip(r * 3 - .3, 0, 1))
            c = c * (1 - .20 * v)[..., None] + np.array([150.0, 170, 90]) * .10 * v[..., None]
            d = np.hypot(x - spot[0], z - spot[1])
            k = np.clip(1.6 - d / 1.0, 0, 1)[..., None]
            c = c * (1 - k) + np.array([226.0, 120, 34]) * k
            e = (np.clip((r - .965) / .03, 0, 1) * (.35 + .65 * (np.cos(a * 60) > .3)))[..., None]
            return c * (1 - .55 * e) + np.array([150.0, 96, 60]) * .55 * e
        return f
    membrane(b, fore, paint((14.5, 14.0), (.22, .42, .62, .80, .96, 1.12)), "Wing", .15, 16, 110, 1.0)
    membrane(b, hind, paint((13.0, -7.0), (-.05, -.28, -.50, -.72, -.95, -1.2)), "Wing", 0, 16, 110, .8)
    return b


def butterfly_body():
    rng = random.Random(6)
    b = Builder()
    blob(b, (0, 0, 2), (1.7, 1.8, 3.4), (96, 92, 70))
    fuzz(b, rng, (0, 0, 2), (1.7, 1.8, 3.4), 700, lambda d: (214, 210, 176) if d[1] > -.2 else (190, 190, 140), 1.9, .5)
    q = np.linspace(0, 1, 14)
    tube(b, np.stack([0 * q, -.2 - 1.6 * q ** 1.6, -1 - 13.5 * q], 1), 1.45 * np.sin(math.pi * (.30 + .66 * q)) ** .7 + .1, np.stack([mix((104, 98, 74), (196, 196, 110), .5 + .5 * math.sin(k * 26)) for k in q]), 9)
    blob(b, (0, .1, 6.0), (1.25, 1.2, 1.2), (120, 90, 74), 9)
    for s in (-1, 1):
        blob(b, (s * .95, .2, 6.3), (.55, .75, .7), (52, 60, 40), 8)
        t = np.linspace(0, 1, 9)
        tube(b, np.stack([s * (.5 + 3.4 * t), .8 + 2.0 * t, 7 + 8.0 * t], 1), .13 + .20 * t ** 6, (150, 72, 66), 5)
        for z in (3.6, 2.0, .4):
            tube(b, [(s * .8, -1.2, z), (s * 2.6, -2.6, z + .4), (s * 3.0, -5.6, z + 1.0)], (.22, .18, .10), (150, 140, 104), 5)
    tube(b, [(0, -.6, 7), (0, -1.2, 7.6), (0, -.9, 8.0), (0, -.5, 7.6)], .14, (70, 50, 40), 5)
    return b


# ------------------------------------------------------------------ Tieng: tu tong hop, khong lay tu dau
RATE = 44100


def note(freqs, seconds, trill=0.0, rate=0.0, air=.02):
    """Mot tieng hot: cao do di qua cac moc freqs (Hz), rung them neu co."""
    n = int(seconds * RATE)
    t = np.linspace(0, 1, n)
    f = np.interp(t, np.linspace(0, 1, len(freqs)), freqs) * (1 + trill * np.sin(2 * math.pi * rate * t * seconds))
    ph = 2 * math.pi * np.cumsum(f) / RATE
    env_ = np.sin(math.pi * np.clip(t, 0, 1)) ** .7 * np.minimum(1, t * 14)
    return (np.sin(ph) + .10 * np.sin(2 * ph) + air * np.random.default_rng(n).normal(0, 1, n)) * env_


def write_wav(path, x):
    import wave
    x = np.atleast_2d(x)
    x = x / np.abs(x).max() * .75
    with wave.open(path, "wb") as w:
        w.setnchannels(len(x)); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((x.T * 32767).astype("<i2").tobytes())


def phrase(kind, rng):
    q = []
    if kind == "finch":                       # di xuong nhanh dan roi hat ngoac mot cai
        for k in range(rng.randint(9, 13)):
            f = 5200 - 210 * k
            q += [(note([f * 1.12, f, f * .84], .085 - .003 * k), .022)]
        q += [(note([3300, 4700, 2700], .11), .01), (note([2600, 3900, 3000], .16), 0)]
    elif kind == "tit":                       # hai not, lap lai deu
        a, c = rng.uniform(4300, 4700), rng.uniform(3300, 3600)
        for _ in range(rng.randint(4, 7)):
            q += [(note([a, a * .98], .11), .05), (note([c, c * 1.01], .15), .09)]
    elif kind == "warbler":                   # em, xuong dan
        for k in range(rng.randint(10, 15)):
            f = 4600 * (1 - .035 * k) * rng.uniform(.97, 1.03)
            q += [(note([f * .95, f, f * .82], rng.uniform(.08, .13)) * (.5 + .5 * math.sin(math.pi * (k + 1) / 15)), rng.uniform(.03, .06))]
    elif kind == "cuckoo":
        for _ in range(rng.randint(3, 6)):
            q += [(note([655, 660, 640], .17, air=0), .11), (note([525, 520, 505], .30, air=0), .78)]
    else:                                     # se thong: liu riu lien hoi, xen tieng re
        for _ in range(rng.randint(10, 18)):
            f = rng.uniform(3000, 6200)
            if rng.random() < .15:
                q += [(note([f * .8, f * .72], .22, .12, 95), .03)]
            else:
                q += [(note([f, f * rng.uniform(.75, 1.3), f * rng.uniform(.8, 1.2)], rng.uniform(.04, .11)), rng.uniform(.012, .05))]
    return np.concatenate([np.concatenate([a, np.zeros(int(g * RATE))]) for a, g in q])


def far(x, distance):
    """O xa: mat tieng cao, vang trong rung."""
    f = np.fft.rfftfreq(len(x) + RATE, 1 / RATE)
    r = np.random.default_rng(len(x))
    n = int(.9 * RATE)
    tail = r.normal(0, 1, n) * np.exp(-np.arange(n) / RATE * 6.5)
    tail[:int(.012 * RATE)] = 0
    ir = np.zeros(RATE); ir[0] = 1; ir[:n] += tail * .0048 * distance
    y = np.fft.irfft(np.fft.rfft(x, len(x) + RATE) * np.fft.rfft(ir, len(x) + RATE) * np.exp(-(f / (9000 / (1 + .5 * distance))) ** 2), len(x) + RATE)
    return y / (1 + distance)


def voices(folder):
    rng = random.Random(44)
    n = 64 * RATE
    mixdown = np.zeros((2, n))
    for kind, times, d0, d1 in (("finch", 7, 1.0, 2.6), ("tit", 6, .9, 2.4), ("warbler", 8, .8, 2.2), ("cuckoo", 3, 2.4, 3.4), ("siskin", 3, 1.4, 2.4)):
        for k in range(times):
            y = far(phrase(kind, rng), rng.uniform(d0, d1))
            at = int((k + rng.uniform(.05, .85)) / times * n)
            pan = rng.uniform(.15, .85)
            i = (at + np.arange(len(y))) % n
            mixdown[0, i] += y * math.cos(pan * math.pi / 2); mixdown[1, i] += y * math.sin(pan * math.pi / 2)
    write_wav(os.path.join(folder, "A_Birds.wav"), mixdown)
    write_wav(os.path.join(folder, "A_Siskin.wav"), far(phrase("siskin", rng), .25)[: int(2.6 * RATE)])
    n = 3 * RATE
    t = np.arange(n) / RATE
    ph = 2 * math.pi * 172 * t + 1.1 * np.sin(2 * math.pi * 2 / 3 * t) + .22 * np.sin(2 * math.pi * 7 * t)
    buzz = sum(np.sin(k * ph + k * k * .7) / k ** .85 for k in range(1, 15)) * (.82 + .18 * np.sin(2 * math.pi * 5 * t + 1))
    write_wav(os.path.join(folder, "A_Bee.wav"), buzz)


def main():
    out, tex = sys.argv[sys.argv.index("--") + 1:][:2]
    for name, f in (("bird_body", bird_body), ("bird_head", bird_head), ("bird_wing_folded", bird_wing_folded), ("bird_wing_open", bird_wing_open), ("bird_legs", bird_legs),
                    ("bee_body", bee_body), ("bee_wing", bee_wing), ("butterfly_body", butterfly_body), ("butterfly_wing", butterfly_wing)):
        f().write(os.path.join(out, "guest_%s.lmesh" % name))
    env.fence()
    with open(os.path.join(out, "env_perches.txt"), "w") as f:
        f.write("\n".join("%.3f %.3f %.3f" % q for q in env.PERCHES) + "\n")
    voices(tex)
    print("LUCENT_GUESTS_OK", len(env.PERCHES))


if __name__ == "__main__":
    main()
