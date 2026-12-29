"""Go khung luong: phoi nang mua, nam sat dat am. Sam, moc rong, nut doc, reu va dia y. Tu ve bang cong thuc.
python3 build_bed_wood.py -- <thu muc anh>
T_WoodBed: ngang la vong quanh than (0,43 m), doc la 1,7 m chieu dai. T_EndBed: dau go cua, tam o giua."""
import math
import os
import sys

import cv2
import numpy as np

W, H = 1024, 2048
rng = np.random.default_rng(77)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(w, h, nx, ny, octaves, seed, gain=.55):
    """Nhieu lap lai duoc ca hai chieu."""
    r = np.random.default_rng(seed)
    out, amp, total = np.zeros((h, w), "f4"), 1.0, 0
    for k in range(octaves):
        a, b = min(w, nx * 2 ** k), min(h, ny * 2 ** k)
        g = np.tile(r.random((b, a)).astype("f4"), (3, 3))
        big = cv2.resize(g, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)[h:2 * h, w:2 * w]
        out += amp * big
        total += amp
        amp *= gain
    out /= total
    return (out - out.mean()) / out.std()


def wrap_line(im, pts, widths, value=1.0):
    for ox in (-W, 0, W):
        for oy in (-H, 0, H):
            q = pts + np.array([ox, oy])
            if q[:, 0].max() < -40 or q[:, 0].min() > W + 40 or q[:, 1].max() < -40 or q[:, 1].min() > H + 40:
                continue
            for i in range(len(q) - 1):
                cv2.line(im, tuple(int(v * 16) for v in q[i]), tuple(int(v * 16) for v in q[i + 1]), value, max(1, int(round(widths[i]))), cv2.LINE_AA, 4)


def save(folder, name, color, height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * .5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * .5
    n = np.stack([-dx * strength, dy * strength, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c = np.clip(color * np.array([1.95, 1.85, 1.72]), 0, 1)   # nau xam sam, chua toi muc go chay
    s = np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    cv2.imwrite(os.path.join(folder, name + ".png"), (s[..., ::-1] * 255 + .5).astype("u1"))
    cv2.imwrite(os.path.join(folder, name + "_N.png"), ((n * .5 + .5)[..., ::-1] * 255 + .5).astype("u1"))
    print("LUCENT", name, c.mean((0, 1)).round(3))


def bark_side(folder):
    y, x = np.mgrid[0:H, 0:W].astype("f4")
    warp = 9 * noise(W, H, 4, 3, 3, 1)
    knots = [(210, 380, 26, 44), (720, 1240, 32, 56), (450, 1760, 20, 34)]
    for kx, ky, a, b in knots:         # tho go lach quanh mat go
        dx, dy = (x - kx + W / 2) % W - W / 2, (y - ky + H / 2) % H - H / 2
        warp -= np.sign(dx) * a * 1.25 * np.exp(-(dx / (a * 2.2)) ** 2 - (dy / (b * 2.0)) ** 2)
    fine = noise(W, H, 170, 5, 3, 2)
    wide = noise(W, H, 46, 3, 3, 3)
    take = lambda im: cv2.remap(np.tile(im, (1, 3)), x + warp + W, y, cv2.INTER_LINEAR)
    fine, wide = take(fine), take(wide)
    ridge = .75 * fine + .60 * wide                       # tho cung nho len, tho mem bi mua bao mon
    crack = np.zeros((H, W), "f4")
    for i in range(36):
        big = i < 7
        l = rng.uniform(600, 1500) if big else rng.uniform(120, 520)
        n = max(12, int(l / 26))
        t = np.linspace(0, 1, n)
        px = rng.uniform(0, W) + np.cumsum(rng.normal(0, 2.0, n)) * .9
        py = rng.uniform(0, H) + t * l
        wd = (rng.uniform(8, 15) if big else rng.uniform(2, 5)) * np.sin(np.pi * t) ** .7 * rng.uniform(.75, 1.2, n)
        wrap_line(crack, np.stack([px, py], 1), wd)
    lip = cv2.GaussianBlur(crack, (0, 0), 7)
    crack = cv2.GaussianBlur(crack, (0, 0), 1.0)
    dark, brown, grey = np.array([.030, .024, .018]), np.array([.072, .055, .039]), np.array([.128, .117, .100])
    k = smooth(-1.6, 1.5, ridge)[..., None]
    c = brown * (.36 + .85 * k)
    silver = (smooth(-.2, 1.7, noise(W, H, 3, 4, 4, 5) + .35 * ridge) * .60)[..., None]    # nang lam bac mau tho nho len
    c = c * (1 - silver) + grey * (.42 + .80 * k) * silver
    stain = (smooth(.3, 1.7, noise(W, H, 3, 5, 4, 6)) * .62)[..., None]                    # vet am, moc den
    c = c * (1 - stain) + dark * (.8 + .5 * k) * stain
    kn = np.zeros((H, W), "f4")
    for kx, ky, a, b in knots:
        d = np.hypot((x - kx) / a, (y - ky) / b)
        m = smooth(1.05, .75, d)
        kn = np.maximum(kn, m)
        rings = .85 + .25 * np.sin(d * 17)
        c = c * (1 - m[..., None]) + np.array([.034, .024, .016]) * (rings * m)[..., None]
    algae = smooth(.7, 2.0, noise(W, H, 4, 6, 5, 7) - .25 * ridge)[..., None] * .50
    c = c * (1 - algae) + np.array([.050, .062, .024]) * (.7 + .5 * k) * algae
    lichen = np.zeros((H, W), "f4")
    for _ in range(34):                                   # dia y vo: mang tron le to nho, tung cum
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        for _ in range(rng.integers(2, 6)):
            r = rng.uniform(5, 19)
            ax, ay = cx + rng.normal(0, 26), cy + rng.normal(0, 40)
            a = np.linspace(0, 2 * math.pi, 26, endpoint=False)
            rr = r * (1 + .22 * np.sin(a * 3 + rng.uniform(0, 6)) + .12 * np.sin(a * 7 + rng.uniform(0, 6)))
            for ox in (-W, 0, W):
                for oy in (-H, 0, H):
                    cv2.fillPoly(lichen, [np.stack([ax + ox + rr * np.cos(a), ay + oy + rr * np.sin(a) * 1.15], 1).round().astype(np.int32)], float(rng.uniform(.6, 1)))
    grain = noise(W, H, 200, 400, 2, 9)
    lichen = cv2.GaussianBlur(lichen, (0, 0), 1.2) * smooth(-1.1, .1, grain)
    c = c * (1 - .80 * lichen[..., None]) + np.array([.125, .138, .105]) * (.85 + .12 * grain[..., None]) * .80 * lichen[..., None]
    c = c * (1 - .92 * np.clip(crack * 1.3, 0, 1))[..., None] * (1 - .30 * np.clip(lip, 0, 1))[..., None]
    c *= (1 + .06 * noise(W, H, 256, 512, 1, 10))[..., None]
    h = 1.3 * ridge - 9.0 * np.clip(crack, 0, 1) - 2.0 * lip + 1.0 * lichen - 2.2 * kn + .12 * grain
    if folder is None:      # build_garden.py lay do cao nay de duc tho va khe nut that tren than go
        return h.astype("f4")
    h = h + .55 * noise(W, H, 330, 12, 2, 11) + .35 * grain       # xo go li ti, mat ram
    save(folder, "T_WoodBed", c, h.astype("f4"), 1.25)


def end(folder):
    n = 1024
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    dx, dy = (x - n / 2) / (n / 2), (y - n / 2) / (n / 2)
    a = np.arctan2(dy, dx)
    r = np.hypot(dx * 1.05, dy * .96) * (1 + .035 * np.sin(a * 2 + 1) + .02 * np.sin(a * 5))
    r = r + .010 * noise(n, n, 6, 6, 3, 21)
    q = r * 21 + 1.2 * np.sin(r * 9)
    late = smooth(.45, .95, q % 1) * smooth(1.0, .97, q % 1)
    pores = noise(n, n, 150, 150, 2, 22)
    c = np.array([.082, .060, .041]) * (.72 + .22 * noise(n, n, 5, 5, 4, 23) * .5 + .10 * pores)[..., None]
    c = c * (1 - .42 * late[..., None])
    rim = smooth(.55, 1.0, r)[..., None]
    c = c * (1 - .5 * rim) + np.array([.055, .050, .040]) * .5 * rim
    crack = np.zeros((n, n), "f4")
    for i in range(15):                                   # nut hinh sao, rong dan ra vo
        t = np.linspace(rng.uniform(.03, .25), 1.02 if i < 5 else rng.uniform(.5, .95), 24)
        b = i * 2 * math.pi / 15 + rng.uniform(-.22, .22) + np.cumsum(rng.normal(0, .010, 24))
        p = np.stack([n / 2 + np.cos(b) * t * n / 2, n / 2 + np.sin(b) * t * n / 2], 1)
        w = (rng.uniform(13, 22) if i < 5 else rng.uniform(3, 7)) * (t if i < 5 else np.sin(np.pi * np.linspace(0, 1, 24)) + .05)
        for k in range(23):
            cv2.line(crack, tuple(int(v * 16) for v in p[k]), tuple(int(v * 16) for v in p[k + 1]), 1.0, max(1, int(round(w[k]))), cv2.LINE_AA, 4)
    crack = cv2.GaussianBlur(crack, (0, 0), 1.2)
    green = smooth(.5, 1.8, noise(n, n, 4, 4, 5, 25) + r - .4)[..., None] * .45
    c = c * (1 - green) + np.array([.046, .056, .024]) * green
    c = c * (1 - .92 * np.clip(crack, 0, 1))[..., None]
    save(folder, "T_EndBed", c, (1.1 * late - 8 * crack + .5 * pores).astype("f4"), 1.0)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    bark_side(out)
    end(out)
    print("LUCENT_BED_WOOD_OK")
