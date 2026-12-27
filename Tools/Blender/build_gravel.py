"""Anh soi suoi (T_Gravel) va anh mat da suoi (T_RiverStone), tu dung, lap lai duoc. Khong dung anh cua ai.
python3 build_gravel.py -- <thu muc ra>"""
import math
import os
import sys

import cv2
import numpy as np

N = 2048
# Mau da suoi Bac Au: gonai xam, granit hong, bazan toi, thach anh trang, da phien nau, da gi sat
TONES = [((118, 116, 112), 24), ((96, 97, 98), 20), ((141, 134, 122), 14), ((72, 72, 74), 12), ((128, 108, 88), 11),
         ((138, 118, 106), 6), ((104, 88, 72), 7), ((172, 167, 156), 3), ((112, 80, 64), 3), ((92, 102, 92), 5)]


def noise(n, f, seed, octaves=4):
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((n, n), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = np.pad(rng.random((f, f)).astype(np.float32), 3, mode="wrap")
        k = n / f
        big = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        o = int(round(3 * k))
        out += amp * big[o:o + n, o:o + n]
        total, amp, f = total + amp, amp * 0.55, f * 2
    return out / total


def save(folder, name, rgb, h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    to8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(folder, name + ".png"), to8(rgb)[..., ::-1])
    cv2.imwrite(os.path.join(folder, name + "_N.png"), to8(n * 0.5 + 0.5)[..., ::-1])


def gravel(folder, metres=1.3):
    rng = np.random.default_rng(12)
    px = N / metres
    H = (0.0030 * noise(N, 60, 1, 4) + 0.0015 * noise(N, 400, 2, 2)).astype(np.float32) - 0.003
    sand = np.array([118, 102, 80], np.float32) / 255
    C = sand * (0.55 + 0.75 * noise(N, 500, 3, 2) + 0.25 * noise(N, 8, 4, 4))[..., None]
    grain, band = noise(N, 300, 5, 3), noise(N, 24, 6, 4)
    weights = np.array([w for _, w in TONES], float)
    weights /= weights.sum()
    # Nhieu soi nho, it soi to; soi to nam sau cung nen de len soi nho.
    sizes = np.concatenate([rng.uniform(.0022, .0045, 9000), rng.uniform(.0045, .009, 4200), rng.uniform(.009, .017, 1050), rng.uniform(.017, .032, 150)])
    for a in sizes:
        cx, cy = rng.random(2) * N
        flat, turn = rng.uniform(.52, .95), rng.uniform(0, math.pi)
        R = int(a * px * 1.35) + 2
        ix, iy = int(cx), int(cy)
        y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        x, y = x - (cx - ix), y - (cy - iy)
        u, v = (x * math.cos(turn) + y * math.sin(turn)) / (a * px), (-x * math.sin(turn) + y * math.cos(turn)) / (a * px * flat)
        t = np.arctan2(v, u)
        # Vien soi khong tron deu: vai canh bi mai, vai goc con nho ra.
        edge = 1 + sum(rng.normal(0, .075 / k) * np.cos(k * t + rng.uniform(0, 6.28)) for k in (2, 3, 4, 5))
        p = rng.uniform(1.9, 3.0)
        d = (np.abs(u) ** p + np.abs(v) ** p) ** (1 / p) / edge
        inside = d < 1
        rise = a * flat * rng.uniform(.32, .62)
        dome = np.sqrt(np.clip(1 - np.minimum(d, 1) ** rng.uniform(2.2, 3.6), 0, 1)) * rise + a * rng.uniform(-.10, .16) + (u * rng.normal(0, .12) + v * rng.normal(0, .12)) * rise
        yy, xx = (np.arange(-R, R + 1) + iy) % N, (np.arange(-R, R + 1) + ix) % N
        at = np.ix_(yy, xx)
        show = inside & (dome > H[at])
        if not show.any():
            continue
        tone = np.array(TONES[rng.choice(len(TONES), p=weights)][0], np.float32) / 255 * rng.uniform(.72, 1.22)
        look = .80 + .55 * (grain[at] - .5) + .35 * (band[at] - .5) + .20
        if rng.random() < .12:  # van lop cua gonai
            look = look + .06 * np.sin((v * rng.uniform(4, 9) + .9 * np.sin(u * 2 + rng.uniform(0, 6))) * 2)
        look = look * (1 - .35 * np.clip((d - .72) / .28, 0, 1))
        h, c = H[at], C[at]
        h[show] = dome[show]
        c[show] = (tone * look[..., None])[show]
        H[at], C[at] = h, c
    shade = np.clip(1 + (H - cv2.blur(np.tile(H, (3, 3)), (61, 61))[N:2 * N, N:2 * N]) / .0085, .38, 1.12)
    save(folder, "T_Gravel", C * shade[..., None] * .92, H * px, .55)


def river_stone(folder, n=1024):
    """Mat da suoi mai nhan: hat khoang li ti, van mo, vai vet ro; khong co vet nut."""
    fine, coarse, wide, warp = noise(n, 256, 21, 3), noise(n, 90, 22, 3), noise(n, 4, 23, 5), noise(n, 5, 24, 4)
    y, _ = np.mgrid[0:n, 0:n].astype(np.float32) / n
    bands = np.sin((y * 9 + (warp - .5) * 3.2) * 2 * math.pi) * np.clip((wide - .42) * 4, 0, 1)
    dark, pale = np.clip((noise(n, 170, 25, 2) - .66) * 9, 0, 1), np.clip((noise(n, 140, 26, 2) - .69) * 9, 0, 1)
    pits = np.clip((noise(n, 120, 27, 2) - .70) * 8, 0, 1)
    v = 1 + .55 * (fine - .5) + .35 * (coarse - .5) + .42 * (wide - .5) + .07 * bands - .24 * dark + .26 * pale - .16 * pits
    rgb = v[..., None] * (1 + (warp - .5)[..., None] * np.array([.16, .03, -.14]))
    rgb = rgb / rgb.mean() * .5
    save(folder, "T_RiverStone", rgb, .7 * wide + .30 * coarse + .16 * fine - .35 * pits, 3.2)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    gravel(out)
    river_stone(out)
    print("LUCENT_GRAVEL_OK")
