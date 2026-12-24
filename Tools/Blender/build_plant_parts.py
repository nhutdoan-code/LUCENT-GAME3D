"""Dung la, cuong va nu bo cong anh cho game (luoi + mau dinh), xuat .lmesh cho Unity.

blender --background --python build_plant_parts.py -- THU_MUC_RA

Hinh dang theo mo ta thuc vat hoc:
  Flora of New Zealand IV: la hinh mui mac nguoc, thuy ben tam giac cong nguoc ve goc, mep xa co rang,
    thuy dinh tam giac; cuong rong, cao 3-35 cm; dau hoa 3-5 cm.
  VicFlora: cuong la do; la bac ngoai 8-12 mm, cong nguoc.
  Cornell Weed Science: la mam dai 5-10 mm, bau duc, tron; la that dau tien hinh thia, mep luon rang thua,
    bat dau xe thuy tu la thu ba.
"""
import math
import os
import random
import struct
import sys

import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid_faces(rows, cols):
    f = []
    for j in range(rows - 1):
        for i in range(cols - 1):
            a = j * cols + i
            f += [(a, a + cols, a + cols + 1), (a, a + cols + 1, a + 1)]
    return f


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def noise(rng, t, waves, amp):
    out = np.zeros_like(t)
    for _ in range(waves):
        out += math.cos(rng.uniform(0, 6.28)) * np.sin(t * rng.uniform(4, 22) + rng.uniform(0, 6.28))
    return out * amp / waves


# --- La: truc giua doc +Z, mat tren huong +Y, dai 1 don vi. Toa do Unity. ---
def leaf(seed, lobes, depth):
    rng = random.Random(seed)
    rows, half = 220, 11
    t = np.linspace(0, 1, rows)
    s_abs = np.linspace(0, 1, half) ** 0.85

    # Duong bao: cuong hep, rong nhat o 2/3 la, thuy dinh lon hinh tam giac.
    envelope = 0.012 + 0.150 * smooth(0.10, 0.62, t) * (1 - 0.35 * smooth(0.72, 0.9, t))

    # Song la cong nhe sang mot ben, khong thang nhu thuoc ke.
    side_bend = rng.choice([-1, 1]) * rng.uniform(0.05, 0.12)

    P, C = [], []
    for side in (-1, 1):
        # Moi ben co vi tri thuy rieng, khoang cach khong deu.
        edges = np.cumsum([rng.uniform(0.6, 1.4) * (0.75 + 0.5 * k / lobes) for k in range(lobes)])
        edges = 0.13 + (0.80 - 0.13 + rng.uniform(-0.015, 0.015)) * np.concatenate([[0], edges / edges[-1]])
        width = np.zeros_like(t)
        lobe_pos = np.zeros_like(t)
        for k in range(lobes):
            a, b = edges[k], edges[k + 1]
            inside = (t >= a) & (t < b)
            u = np.clip((t - a) / (b - a), 0, 1)
            # Mep gan goc di len nhanh, mep xa thoai va cong loi: dau thuy lech ve goc la.
            peak = rng.uniform(0.24, 0.34)
            up = smooth(0, peak, u)
            down = 1 - np.clip((u - peak) / (1 - peak), 0, 1) ** 1.35
            teeth = 1 + rng.uniform(0.08, 0.26) * np.maximum(0, np.sin(u * math.pi * rng.uniform(4.5, 6.5))) * (u > peak)
            shape = np.where(u < peak, up, down) * teeth
            size = rng.uniform(0.58, 1.18)
            width = np.where(inside, shape * size, width)
            lobe_pos = np.where(inside, (u - peak), lobe_pos)
        # Thuy dinh: tam giac, day rong hoi vat nguoc.
        a = edges[-1]
        u = np.clip((t - a) / (1 - a), 0, 1)
        tip = smooth(0, 0.16, u) * (1 - np.clip((u - 0.16) / 0.84, 0, 1) ** 1.5)
        width = np.where(t >= a, tip * 1.12, width)

        sinus = 1 - depth
        blade = envelope * (sinus * smooth(0.08, 0.3, t) * (1 - smooth(0.93, 1, t)) + depth * width)
        blade = np.where(t < 0.14, np.maximum(blade, 0.012), blade)
        blade *= 1 - smooth(0.985, 1.0, t)
        lobe_strength = np.clip(width, 0, 1)

        S, T = np.meshgrid(s_abs, t)
        B = blade[:, None]
        X = S * B
        # Keo dau thuy nguoc ve goc la (runcinate).
        sweep = 0.38 * (lobe_strength[:, None] * B) * S ** 1.4 * smooth(0.12, 0.3, T)
        Z = T - sweep

        # Mat la: hai nua khep nhe hinh chu V, phong giua cac gan, mep luon song.
        wave = noise(rng, t, 5, 1.0)[:, None]
        Y = 0.22 * X + 0.010 * np.sin(S * math.pi) * lobe_strength[:, None]
        Y += 0.030 * wave * S ** 2 * smooth(0.15, 0.4, T)
        vein = np.exp(-(lobe_pos[:, None] / 0.10) ** 2) * (S < 0.93) * (T > 0.13)
        vein = np.where(T >= a, 0, vein)
        Y -= 0.0035 * vein * (1 - S)
        # Ca la vong len roi ru xuong o ngon.
        Y += 0.34 * T * (1 - T) - 0.10 * T ** 3

        midrib = np.exp(-(X / 0.0075) ** 2)
        Y -= 0.004 * midrib

        green = mix((62, 96, 34), (92, 124, 50), 0.5 + 0.5 * np.clip(wave + 0.35 * np.sin(T * 37 + S * 5), -1, 1))
        col = mix(green, (108, 138, 66), np.clip(vein * 0.45, 0, 1))
        col = mix(col, (50, 80, 30), 0.35 * S ** 6)
        rib = mix((150, 92, 88), (152, 172, 112), smooth(0.05, 0.42, T))
        col = mix(col, rib, np.clip(midrib * (1 - 0.5 * T), 0, 1))
        col = mix((158, 98, 92), col, smooth(0.04, 0.22, T))

        P.append(np.stack([side * X + side_bend * Z * Z, Y, Z], -1).reshape(-1, 3))
        C.append(col.reshape(-1, 3))

    F = grid_faces(rows, half)
    n = rows * half
    faces = [(a, c, b) for a, b, c in F] + [(a + n, b + n, c + n) for a, b, c in F]
    return np.concatenate(P), np.concatenate(C), faces


# --- La mam va la non: hinh thia, chua xe thuy. teeth = do sau rang mep. ---
def young_leaf(seed, half_width, teeth, petiole, light, dark):
    rng = random.Random(seed)
    rows, half = 90, 9
    t = np.linspace(0, 1, rows)
    u = np.clip((t - petiole) / (1 - petiole), 0, 1)
    # Trung nguoc: rong nhat gan ngon, ngon tron.
    blade = np.sin(math.pi * u ** 1.45) ** 0.62
    P, C = [], []
    bend = rng.uniform(-0.08, 0.08)
    for side in (-1, 1):
        phase = rng.uniform(0, 6.28)
        count = rng.uniform(4.2, 5.4)
        saw = np.maximum(0, np.sin(u * count * 2 * math.pi + phase)) ** 1.5
        width = 0.016 * (1 - smooth(0.9, 1, t)) + half_width * blade * (1 + teeth * saw * smooth(0.1, 0.35, u))
        S, T = np.meshgrid(np.linspace(0, 1, half), t)
        X = S * width[:, None]
        Z = T - 0.35 * teeth * saw[:, None] * X * S
        Y = 0.16 * X + 0.22 * T * (1 - T) - 0.05 * T ** 3 + 0.012 * np.sin(S * math.pi) * blade[:, None]
        midrib = np.exp(-(X / 0.012) ** 2)
        Y = Y - 0.006 * midrib
        col = mix(light, dark, 0.5 + 0.5 * np.sin(T * 9 + S * 3 + phase) * 0.6)
        col = mix(col, np.asarray(light) * 0.6 + 80, 0.55 * midrib * (1 - 0.6 * T))
        col = mix((158, 150, 104), col, smooth(0.0, petiole + 0.12, T))
        P.append(np.stack([side * X + bend * Z * Z, Y, Z], -1).reshape(-1, 3))
        C.append(col.reshape(-1, 3))
    F = grid_faces(rows, half)
    n = rows * half
    return np.concatenate(P), np.concatenate(C), [(a, c, b) for a, b, c in F] + [(a + n, b + n, c + n) for a, b, c in F]


# --- Cuong: cao 1 don vi theo Y, be ngang tinh bang met. ---
def scape():
    rows, sides = 48, 28
    v, a = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 2 * math.pi, sides), indexing="ij")
    radius = (0.0027 - 0.0007 * v) * (1 + 0.035 * np.cos(a * 9))
    radius = radius * (1 + 0.18 * smooth(0.96, 1, v))
    bend_x = 0.0050 * np.sin(v * math.pi) + 0.0016 * np.sin(v * 2 * math.pi)
    bend_z = -0.0040 * np.sin(v * math.pi)
    P = np.stack([np.cos(a) * radius + bend_x, v, np.sin(a) * radius + bend_z], -1)
    streak = 0.5 + 0.5 * np.cos(a * 9 + 0.6 * np.sin(v * 5))
    col = mix((132, 152, 88), (160, 176, 112), streak)
    rose = (1 - smooth(0.0, 0.55, v)) * 0.75 + 0.18 * (np.cos(a - 0.8) > 0.2)
    col = mix(col, (158, 104, 92), np.clip(rose, 0, 1) * (0.65 + 0.35 * streak))
    return P.reshape(-1, 3), col.reshape(-1, 3), [(x, z, y) for x, y, z in grid_faces(rows, sides)]


# --- Nu: than bau duc, la bac trong ap sat, la bac ngoai cong nguoc, chop vang he ra. ---
def bud(closed=False):
    # closed: dau hoa da tan, la bac khep lai quanh hat dang chin, long trang nho o chop.
    rng = random.Random(12 if closed else 11)
    P, C, F = [], [], []

    def add(p, c, f):
        off = sum(len(x) for x in P)
        P.append(p.reshape(-1, 3)); C.append(c.reshape(-1, 3))
        F.extend((i + off, j + off, k + off) for i, j, k in f)

    def profile(h):  # ban kinh theo do cao 0..1
        return 0.0068 * np.sin(np.clip(0.16 + h * 0.80, 0, 1) * math.pi) ** 0.62

    H = 0.0215 if closed else 0.0165
    tip = (232, 226, 206) if closed else (228, 186, 30)
    h, a = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 2 * math.pi, 24), indexing="ij")
    r = profile(h) * 0.93
    add(np.stack([np.cos(a) * r, h * H, np.sin(a) * r], -1), mix((86, 112, 52), tip, smooth(0.80, 0.92, h)),
        [(x, z, y) for x, y, z in grid_faces(16, 24)])

    def bract(yaw, length, width, inner):
        rows, cols = 14, 7
        v, s = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, cols), indexing="ij")
        w = width * (np.sin(np.clip(0.30 + 0.70 * v, 0, 1) * math.pi) ** 0.7)
        if inner:
            y = v * length
            rad = profile(np.clip(y / H, 0, 1)) + 0.0003 * (1 - s * s) + rng.uniform(0, 0.0003)
            ang = yaw + s * w / np.maximum(rad, 0.003)
            p = np.stack([np.cos(ang) * rad, y, np.sin(ang) * rad], -1)
            col = mix((104, 128, 72), (62, 88, 46), v)
            col = mix(col, (128, 146, 94), 0.5 * np.abs(s) ** 3)
            col = mix(col, (96, 70, 74), smooth(0.86, 1, v))
        else:
            curl = rng.uniform(2.3, 2.9)
            step = length / (rows - 1)
            direction = 0.9 - curl * np.linspace(0, 1, rows) ** 0.8
            out = 0.0040 + np.concatenate([[0], np.cumsum(np.cos(direction[:-1]) * step)])
            up = 0.0016 + np.concatenate([[0], np.cumsum(np.sin(direction[:-1]) * step)])
            tang = s * w
            o = out[:, None] + 0 * s
            p = np.stack([math.cos(yaw) * o - math.sin(yaw) * tang, up[:, None] + 0.0005 * s * s,
                          math.sin(yaw) * o + math.cos(yaw) * tang], -1)
            col = mix((122, 146, 86), (104, 122, 78), v)
            col = mix(col, (118, 88, 90), 0.8 * smooth(0.7, 1, v))
        add(p, col, grid_faces(rows, cols))

    if closed:  # tum long trang va canh kho sot lai
        for k in range(46):
            yaw, spread = rng.uniform(0, 6.28), rng.uniform(0.0, 0.0030)
            base = np.array([math.cos(yaw) * spread * 0.6, H * 0.90, math.sin(yaw) * spread * 0.6])
            end = np.array([math.cos(yaw) * spread * 1.5, H * rng.uniform(1.12, 1.30), math.sin(yaw) * spread * 1.5])
            w = np.array([-math.sin(yaw), 0, math.cos(yaw)]) * 0.00022
            c = (176, 132, 62) if k % 6 == 0 else (240, 238, 228)
            add(np.array([base - w, base + w, end - w * 0.4, end + w * 0.4]), np.array([c] * 4, float), [(0, 2, 3), (0, 3, 1)])
    for k in range(17):
        bract(k / 17 * 2 * math.pi + rng.uniform(-0.08, 0.08), H * rng.uniform(0.90, 0.98), 0.0016, True)
    for k in range(13):
        bract(k * 2.39996 + rng.uniform(-0.12, 0.12), rng.uniform(0.0075, 0.0105), rng.uniform(0.0011, 0.0015), False)
    return np.concatenate(P), np.concatenate(C), F


# --- Mot hat: goc o cho dinh vao de hoa, truc +Y huong ra ngoai, du long o dau. ---
def achene(hairs, hair_width):
    rng = random.Random(5)
    P, C, F = [], [], []

    def tube(ys, rs, sides, colors):
        off = sum(len(x) for x in P)
        a = np.linspace(0, 2 * math.pi, sides + 1)
        ys, rs = np.asarray(ys), np.asarray(rs)
        P.append(np.stack([np.outer(rs, np.cos(a)), np.repeat(ys[:, None], sides + 1, 1), np.outer(rs, np.sin(a))], -1).reshape(-1, 3))
        C.append(np.repeat(np.asarray(colors, float)[:, None], sides + 1, 1).reshape(-1, 3))
        F.extend((x + off, z + off, y + off) for x, y, z in grid_faces(len(ys), sides + 1))

    brown, dark, cream = (134, 104, 64), (104, 78, 48), (206, 196, 158)
    tube([0, 0.0010, 0.0024, 0.0034, 0.0040], [0.0002, 0.00055, 0.00075, 0.0005, 0.00018], 7, [dark, brown, brown, dark, cream])
    top = 0.0145
    tube([0.0040, top], [0.00014, 0.00011], 4, [cream, (232, 230, 214)])

    # Moi soi long la hai dai mong bat cheo, vong nhe len tren.
    for k in range(hairs):
        yaw = 2 * math.pi * k / hairs + rng.uniform(-0.07, 0.07)
        length = 0.0068 * rng.uniform(0.88, 1.06)
        pitch = math.radians(rng.uniform(14, 34))
        out = np.array([math.cos(yaw), 0, math.sin(yaw)])
        side = np.array([-math.sin(yaw), 0, math.cos(yaw)])
        base = np.array([0, top, 0.0])
        mid = base + (out * math.cos(pitch) + np.array([0, math.sin(pitch), 0])) * length * 0.55
        end = mid + (out * math.cos(pitch * 1.5) + np.array([0, math.sin(pitch * 1.5), 0])) * length * 0.45
        for across in (side, np.array([0, 1.0, 0])):
            off = sum(len(x) for x in P)
            w = across * hair_width / 2
            P.append(np.array([base - w * 0.6, base + w * 0.6, mid - w, mid + w, end - w * 0.35, end + w * 0.35]))
            C.append(np.array([(238, 238, 230)] * 4 + [(250, 250, 246)] * 2, float))
            F.extend((off + i, off + j, off + l) for i, j, l in ((0, 2, 3), (0, 3, 1), (2, 4, 5), (2, 5, 3)))
    return np.concatenate(P), np.concatenate(C), F


# --- De hoa sau khi hat bay: vom trang co vet lom, la bac cup xuong. ---
def receptacle():
    rng = random.Random(4)
    rows, sides = 22, 40
    v, a = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 2 * math.pi, sides), indexing="ij")
    ang = v * math.pi * 0.62
    pits = 0.5 + 0.5 * np.cos(a * 13) * np.cos(v * 26)
    r = 0.0052 * (1 - 0.04 * pits * np.sin(np.clip(v * 1.2, 0, 1) * math.pi))
    P = [np.stack([np.cos(a) * np.sin(ang) * r, 0.0022 + np.cos(ang) * r * 0.75, np.sin(a) * np.sin(ang) * r], -1).reshape(-1, 3)]
    C = [mix(mix((226, 222, 196), (172, 160, 120), pits), (150, 160, 104), smooth(0.75, 1, v)).reshape(-1, 3)]
    F = [(x, y, z) for x, y, z in grid_faces(rows, sides)]
    for k in range(15):
        yaw = 2 * math.pi * k / 15 + rng.uniform(-0.12, 0.12)
        n, length = 12, rng.uniform(0.011, 0.014)
        t, s = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, 5), indexing="ij")
        direction = 0.25 - (1.5 + rng.uniform(0, 0.35)) * np.linspace(0, 1, n) ** 0.6
        out = 0.0036 + np.concatenate([[0], np.cumsum(np.cos(direction[:-1]) * length / (n - 1))])
        up = 0.0010 + np.concatenate([[0], np.cumsum(np.sin(direction[:-1]) * length / (n - 1))])
        tang = s * 0.0012 * (1 - 0.85 * t ** 1.6)
        o = out[:, None] + 0 * s
        off = sum(len(x) for x in P)
        P.append(np.stack([math.cos(yaw) * o - math.sin(yaw) * tang, up[:, None] + 0.0004 * s * s,
                           math.sin(yaw) * o + math.cos(yaw) * tang], -1).reshape(-1, 3))
        C.append(mix((134, 150, 96), (116, 104, 78), t).reshape(-1, 3))
        F.extend((x + off, y + off, z + off) for x, y, z in grid_faces(n, 5))
    return np.concatenate(P), np.concatenate(C), F


def normals(P, F):
    F = np.asarray(F)
    # Dinh trung vi tri (duong noi) dung chung phap tuyen.
    g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    _, same = np.unique(np.round(P, 7), axis=0, return_inverse=True)
    same = same.reshape(-1)
    acc = np.zeros((same.max() + 1, 3))
    for k in range(3):
        np.add.at(acc, same[F[:, k]], g)
    n = acc[same]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def write(path, P, C, F, ao=None):
    P, F = np.asarray(P), np.asarray(F)
    N = normals(P, F)
    a = np.full((len(P), 1), 255.0) if ao is None else np.clip(ao, 0, 1).reshape(-1, 1) * 255
    col = np.clip(np.concatenate([C, a], 1) + 0.5, 0, 255).astype("u1")
    with open(path, "wb") as f:
        f.write(b"LMSH" + struct.pack("<iii", 1, len(P), F.size))
        f.write(P.astype("<f4").tobytes() + N.astype("<f4").tobytes() + col.tobytes() + F.astype("<i4").tobytes())
    print("LUCENT %-22s %6d tam giac" % (os.path.basename(path), len(F)))


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    for i, (seed, lobes, depth) in enumerate([(3, 6, 0.80), (8, 5, 0.72), (21, 7, 0.84), (34, 4, 0.52)]):
        P, C, F = leaf(seed, lobes, depth)
        # Goc la bi cac la khac che nen toi hon.
        write(os.path.join(out, "dandelion_leaf_%d.lmesh" % (i + 1)), P, C, F, ao=0.35 + 0.65 * smooth(0.0, 0.35, P[:, 2]))
    P, C, F = scape()
    write(os.path.join(out, "dandelion_stem.lmesh"), P, C, F, ao=0.45 + 0.55 * smooth(0, 0.15, P[:, 1]))
    P, C, F = bud()
    write(os.path.join(out, "dandelion_bud.lmesh"), P, C, F, ao=0.6 + 0.4 * smooth(0.0, 0.009, P[:, 1]))
    P, C, F = bud(closed=True)
    write(os.path.join(out, "dandelion_closed.lmesh"), P, C, F, ao=0.6 + 0.4 * smooth(0.0, 0.009, P[:, 1]))
    P, C, F = young_leaf(2, 0.19, 0.0, 0.22, (150, 176, 84), (134, 164, 72))
    write(os.path.join(out, "dandelion_cotyledon.lmesh"), P, C, F)
    P, C, F = young_leaf(5, 0.165, 0.10, 0.34, (122, 156, 72), (104, 140, 60))
    write(os.path.join(out, "dandelion_young_1.lmesh"), P, C, F)
    P, C, F = young_leaf(9, 0.140, 0.34, 0.30, (112, 148, 64), (92, 128, 52))
    write(os.path.join(out, "dandelion_young_2.lmesh"), P, C, F)
    P, C, F = leaf(13, 4, 0.40)
    write(os.path.join(out, "dandelion_young_3.lmesh"), P, C, F, ao=0.5 + 0.5 * smooth(0.0, 0.3, P[:, 2]))
    P, C, F = achene(30, 0.00022)
    write(os.path.join(out, "dandelion_seed.lmesh"), P, C, F)
    # Ban nhin xa: it soi, soi rong, de khong bi nhap nhay khi hat chi con vai pixel.
    P, C, F = achene(9, 0.0017)
    write(os.path.join(out, "dandelion_seed_far.lmesh"), P, C, F)
    P, C, F = receptacle()
    write(os.path.join(out, "dandelion_receptacle.lmesh"), P, C, F)
    print("LUCENT_PARTS_OK", out)


if __name__ == "__main__":
    main()
