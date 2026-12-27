"""Cuon so ghi chep tu nhien hoc kieu cu: net muc, but chi mau, chu viet tay tren giay ke o.
Dung: python3 build_notebook.py <thu muc anh chi tiet> <T_Foliage.png> <thu muc font> <thu muc xuat> <thu muc anh phong canh>
Muoi hai anh dau vao do render_details.py va render_notebook_plants.py tao ra tu chinh model trong game."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DET, FOLIAGE, FONTS, OUT, VIEWS = sys.argv[1:6]
W, H = 2048, 1408
GRID = 46
INK = np.array([46, 42, 58], np.float32) / 255       # muc xanh den da phai
RED = np.array([150, 48, 38], np.float32) / 255      # muc do nau
GRAPHITE = np.array([84, 80, 80], np.float32) / 255
rng = np.random.default_rng(5)


def noise(h, w, cx, cy=None, octaves=4):
    cy = cy or cx
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((max(2, int(h / cy) + 2), max(2, int(w / cx) + 2))).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        total, amp, cx, cy = total + amp, amp * 0.55, max(1.2, cx / 2), max(1.2, cy / 2)
    return out / total


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Layer:
    """Lop muc trong suot, mau nhan san voi do dac."""

    def __init__(self):
        self.c, self.a = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)

    def over(self, color, alpha, x=0, y=0):
        h, w = alpha.shape
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        s = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
        d = np.s_[y0:y1, x0:x1]
        a = alpha[s]
        col = color[s] if np.ndim(color) == 3 else color
        self.c[d] = col * a[..., None] + self.c[d] * (1 - a[..., None])
        self.a[d] = a + self.a[d] * (1 - a)

    def image(self):
        rgb = self.c / np.maximum(self.a, 1e-4)[..., None]
        rgb = np.where(self.a[..., None] > 0.003, rgb, INK)
        return Image.fromarray((np.clip(np.dstack([rgb, self.a]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ Tranh
def load(path):
    im = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255
    return im[..., :3], im[..., 3]


def fit(rgb, a, height, rotate=0.0, flip=False, normal=None):
    ys, xs = np.where(a > 0.03)
    cut = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    layers = [np.dstack([rgb, a])[cut]] + ([normal[cut]] if normal is not None else [])
    out = []
    for q in layers:
        if flip:
            q = q[:, ::-1]
        q = q.copy()
        if rotate:
            h, w = q.shape[:2]
            c, s = abs(math.cos(math.radians(rotate))), abs(math.sin(math.radians(rotate)))
            nw, nh = int(w * c + h * s) + 4, int(h * c + w * s) + 4
            m = cv2.getRotationMatrix2D((w / 2, h / 2), rotate, 1)
            m[:, 2] += (nw - w) / 2, (nh - h) / 2
            q = cv2.warpAffine(q, m, (nw, nh), flags=cv2.INTER_AREA)
        k = height / q.shape[0]
        out.append(cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))
    p = np.pad(out[0], ((14, 14), (14, 14), (0, 0)))
    n = np.pad(out[1], ((14, 14), (14, 14), (0, 0))) if len(out) > 1 else None
    a = np.clip(p[..., 3], 0, 1)
    return np.clip(p[..., :3] / np.maximum(a, 1e-3)[..., None], 0, 1) * (a > 0.02)[..., None], a, n


def draw(layer, x, y, item, color=1.0, ink=INK, pitch=5.6, hatch=1.0, tone_shift=0.0, line=1.0, detail=1.0):
    """Net muc dam nhat theo bong nhu khac kem, phu but chi mau."""
    rgb, a, n = item
    h, w = a.shape
    light = rgb @ np.array([.30, .59, .11], np.float32)
    inside = a > .5
    lo, hi = np.percentile(light[inside], (3, 97))
    tone = 1 - np.clip((light - lo) / max(hi - lo, .05), 0, 1)
    tone = cv2.GaussianBlur(tone * a, (0, 0), 1.2) / np.maximum(cv2.GaussianBlur(a, (0, 0), 1.2), .05) + tone_shift

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wob = (noise(h, w, 46) - .5) * 9
    marks = np.zeros((h, w), np.float32)
    for deg, start, gain in ((38, .34, .62), (-32, .64, .60), (82, .86, .5)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        u = (xx * c + yy * s + wob) / pitch
        d = np.abs(u - np.round(u)) * pitch
        width = np.clip((tone - start) * gain * pitch, 0, pitch * .46)
        broken = np.clip(noise(h, w, 30, 9) * 2.6 - .45, 0, 1)
        marks = np.maximum(marks, np.clip(width - d + .55, 0, 1) * (width > .05) * (.45 + .55 * broken))
    marks *= step(.45, .9, a) * hatch

    def edges(q):
        return np.hypot(cv2.Sobel(q, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(q, cv2.CV_32F, 0, 1, ksize=3)) / 4
    soft = cv2.GaussianBlur(a, (0, 0), .9)
    outline = step(.10, .36, edges(soft))
    inner = np.zeros_like(a)
    if n is not None:
        q = cv2.GaussianBlur(n[..., :3] * a[..., None], (0, 0), .7)
        inner = step(.10, .30, sum(edges(q[..., k]) for k in range(3)) / 1.6) * step(.5, .95, soft)
    else:
        inner = step(.045, .17, edges(cv2.GaussianBlur(light * a, (0, 0), .8))) * step(.4, .9, soft) * .85
    press = .55 + .75 * noise(h, w, 34)
    lines = np.clip(np.maximum(outline * (.72 + .4 * tone), inner * detail) * press * line, 0, 1)

    if color > 0:
        grey = light[..., None]
        tint = np.clip(grey + (rgb - grey) * 1.28, 0, 1) ** .88
        tint = np.clip(tint * .92 + .05, 0, 1)
        # Vet chi mau nghieng mot chieu, chua lai cho giay o noi sang
        c, s = math.cos(math.radians(52)), math.sin(math.radians(52))
        big = noise(h + w, h + w, 2.6, 60, 3)
        streak = big[np.clip((xx * s + yy * c * .2 + w * .1).astype(int), 0, h + w - 1) * 0 + np.clip((xx * c + yy * s).astype(int), 0, h + w - 1),
                     np.clip((xx * s - yy * c + h).astype(int), 0, h + w - 1)]
        grain = noise(h, w, 2.2, octaves=2)
        cover = np.clip(.30 + .62 * tone + .95 * (streak - .5) + .75 * (grain - .5), 0, .88) * color
        layer.over(tint, cover * cv2.GaussianBlur(a, (0, 0), 1.4) * step(.15, .6, a), x, y)
    layer.over(ink, np.clip(np.maximum(lines, marks * .85), 0, 1) * .93, x, y)
    return x, y, w, h


# ------------------------------------------------------------------ Chu viet tay
HAND, CAPS = os.path.join(FONTS, "SquarePeg-Regular.ttf"), os.path.join(FONTS, "AlegreyaSC-Bold.ttf")
_cache = {}


def font(path, size):
    return _cache.setdefault((path, size), ImageFont.truetype(path, size))


def ink_text(layer, x, y, text, size=60, color=INK, strength=.95, path=HAND, tilt=0.0, spacing=0):
    """y la duong ke. Moi chu lech nhe, muc luc dam luc nhat."""
    f = font(path, size)
    for word in text.split(" "):
        w = int(f.getlength(word)) + size
        im = Image.new("L", (w + size, size * 2 + 20), 0)
        ImageDraw.Draw(im).text((size // 2, int(size * 1.35)), word, font=f, fill=255, anchor="ls")
        im = im.rotate(tilt + rng.normal(0, .45), resample=Image.BICUBIC, center=(size // 2, int(size * 1.35)))
        a = np.asarray(im).astype(np.float32) / 255
        h2, w2 = a.shape
        gx, gy = np.meshgrid(np.arange(w2, dtype=np.float32), np.arange(h2, dtype=np.float32))
        a = cv2.remap(a, gx + (noise(h2, w2, 22) - .5) * 3.2, gy + (noise(h2, w2, 26) - .5) * 3.2, cv2.INTER_LINEAR)
        a = np.clip(a * 1.12, 0, 1) * (.66 + .55 * noise(h2, w2, 60, 40))
        layer.over(color, np.clip(a, 0, 1) * strength, int(round(x)) - size // 2, int(round(y + rng.normal(0, 1.0))) - int(size * 1.35))
        x += f.getlength(word) + f.getlength(" ") * 1.12 + spacing
        y -= math.tan(math.radians(tilt)) * (f.getlength(word) + f.getlength(" "))
    return x


def note(layer, x, y, width, text, size=60, color=INK, leading=GRID * 1.5, strength=.95, indent=0):
    """Viet mot doan, tu xuong dong theo be rong. width co the la ham theo y de chay quanh hinh."""
    f = font(HAND, size)
    space = f.getlength(" ") * 1.12
    line, used, first = [], 0.0, True
    for word in text.split(" ") + [None]:
        room = (width(y) if callable(width) else width) - (0 if first else indent)
        if word is None or used + f.getlength(word) > room and line:
            ink_text(layer, x + (0 if first else indent) + rng.normal(0, 2), y, " ".join(line), size, color, strength)
            y += leading
            line, used, first = [], 0.0, False
        if word is not None:
            line.append(word)
            used += f.getlength(word) + space
    return y


def stroke(layer, pts, color=INK, width=2.0, alpha=.8, dotted=False):
    pts = np.asarray(pts, np.float32)
    t = np.linspace(0, len(pts) - 1, max(2, int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() / 5)))
    p = np.stack([np.interp(t, np.arange(len(pts)), pts[:, k]) for k in (0, 1)], 1)
    p += np.cumsum(rng.normal(0, .10, p.shape), 0) * np.minimum(1, np.minimum(np.arange(len(p)), np.arange(len(p))[::-1]) / 8)[:, None]
    m = np.zeros((H, W), np.uint8)
    for i in range(len(p) - 1):
        if dotted and i % 3 == 2:
            continue
        cv2.line(m, tuple(int(v * 16) for v in p[i]), tuple(int(v * 16) for v in p[i + 1]), 255, max(1, int(width)), cv2.LINE_AA, 4)
    layer.over(color, m.astype(np.float32) / 255 * alpha)


def label(layer, text, at, to, size=48, color=INK):
    """Chu chu thich co duong cham dan toi bo phan. at: goc trai duong ke cua chu."""
    w = font(HAND, size).getlength(text) * 1.03
    left = to[0] > at[0] + w / 2
    start = (at[0] + w + 12, at[1] - size * .22) if left else (at[0] - 12, at[1] - size * .22)
    stroke(layer, [start, to], color, 2, .75, True)
    ink_text(layer, at[0], at[1], text, size, color)


def heading(layer, cx, y, text, size=76, blank=0):
    """Ten loai trong khung ke tay, hai ben co nan ngang nhu vo hoc sinh ngay truoc."""
    f = font(CAPS, size)
    w = blank or f.getlength(text)
    x0, x1, y0, y1 = cx - w / 2 - 34, cx + w / 2 + 34, y - size * .98, y + size * .34
    for o, a in ((0, .9), (7, .55)):
        stroke(layer, [(x0 - o, y0 - o), (x1 + o, y0 - o)], INK, 3 - o // 4, a)
        stroke(layer, [(x1 + o, y0 - o), (x1 + o, y1 + o)], INK, 3 - o // 4, a)
        stroke(layer, [(x1 + o, y1 + o), (x0 - o, y1 + o)], INK, 3 - o // 4, a)
        stroke(layer, [(x0 - o, y1 + o), (x0 - o, y0 - o)], INK, 3 - o // 4, a)
    for k in range(7):
        q = y0 + 10 + (y1 - y0 - 20) * k / 6
        stroke(layer, [(x0 - 62, q), (x0 - 16, q)], INK, 2, .7)
        stroke(layer, [(x1 + 16, q), (x1 + 62, q)], INK, 2, .7)
    if not blank:
        ink_text(layer, cx - w / 2, y, text, size, INK, 1, CAPS)


# ------------------------------------------------------------------ Giay
def paper():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array([228, 208, 172], np.float32) / 255
    img = base * (1 + (noise(H, W, 420) - .5) * .20 + (noise(H, W, 9, octaves=3) - .5) * .07)[..., None]
    img *= np.where((noise(H, W, 260) > .60)[..., None], [.985, .97, .94], [1, 1, 1])
    # O vuong in san, phai mau khong deu, moi trang lech nhau chut
    fade = .30 + .55 * noise(H, W, 180)
    for side in (0, 1):
        m = (x >= W / 2) if side else (x < W / 2)
        ang = math.radians(.22 if side else -.16)
        gx, gy = x * math.cos(ang) + y * math.sin(ang), y * math.cos(ang) - x * math.sin(ang)
        d = np.minimum(np.abs((gx + 11 * side) % GRID - GRID / 2), np.abs((gy - 12) % GRID - GRID / 2))
        k = np.clip(1.25 - d, 0, 1) * fade * m * .42
        img = img * (1 - k[..., None]) + np.array([.50, .57, .64]) * k[..., None]
    # O nuoc, vet ngon tay, dom nau
    for cx, cy, r, s in ((1770, 1180, 175, .10), (300, 170, 120, .06), (1540, 210, 70, .05)):
        d = np.hypot(x - cx, (y - cy) * 1.1) + (noise(H, W, 90) - .5) * 60
        img *= (1 - s * np.exp(-((d - r) / 5) ** 2) - s * .35 * step(r, r - 40, d))[..., None] * np.array([1, .985, .95]) ** (d < r)[..., None]
    spots = np.zeros((H, W), np.float32)
    for _ in range(150):
        cv2.circle(spots, (int(rng.uniform(0, W)), int(rng.uniform(0, H))), int(rng.exponential(1.8) + 1), float(rng.uniform(.1, .5)), -1, cv2.LINE_AA)
    img *= 1 - cv2.GaussianBlur(spots, (0, 0), 1.2)[..., None] * np.array([.35, .50, .65])
    # Gay so: bong, chi khau, lo kim
    d = np.abs(x - W / 2)
    img *= (1 - .55 * np.exp(-d / 13) - .20 * np.exp(-d / 95) + .05 * np.exp(-((d - 190) / 90) ** 2))[..., None]
    for cy in (230, 262, 560, 592, 830, 862, 1150, 1182):
        k = np.exp(-(np.hypot(x - W / 2, y - cy) / 5) ** 2)
        img = img * (1 - k[..., None]) + np.array([.20, .13, .09]) * k[..., None]
    for y0, y1 in ((230, 262), (560, 592), (830, 862), (1150, 1182)):
        k = np.clip(2.6 - np.abs(x - W / 2 + 1.5 * np.sin(y * .5)), 0, 1) * (y > y0) * (y < y1)
        img = img * (1 - k[..., None]) + np.array([.52, .20, .15]) * k[..., None]
    # Mep giay sam, son; goc cong; bia da
    inset = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) + (noise(H, W, 60) - .5) * 16 + (noise(H, W, 7) - .5) * 4
    img *= (.66 + .34 * step(34, 190, inset))[..., None] ** np.array([.8, 1.0, 1.3])
    for k in range(4):
        img *= (1 - .34 * np.exp(-((inset - 40 + 5 * k) / 1.2) ** 2))[..., None]
    leather = np.array([86, 52, 34], np.float32) / 255 * (.55 + .9 * noise(H, W, 16))[..., None]
    k = step(27, 23, inset)[..., None]
    img = img * (1 - k) + leather * k
    rx, ry = np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)
    a = np.clip(34 - np.hypot(np.maximum(34 - rx, 0), np.maximum(34 - ry, 0)), 0, 1)
    return Image.fromarray((np.clip(np.dstack([img, a]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ Cac trang
def solid(name, height, rotate=0.0, flip=False):
    rgb, a = load(os.path.join(DET, name + ".png"))
    n, _ = load(os.path.join(DET, name + "_n.png"))
    return fit(rgb, a, height, rotate, flip, n)


def tree(name, height):
    rgb, a = load(os.path.join(DET, "tree_%s.png" % name))
    return fit(np.clip(rgb, 0, 1) ** .8, a, height)


def branch(name, height, rotate=0.0, flip=False):
    im = np.asarray(Image.open(FOLIAGE).convert("RGBA")).astype(np.float32) / 255
    s = im.shape[0] // 2
    r, c = {"spruce": (0, 0), "pine": (0, 1), "birch": (1, 0), "fern": (1, 1)}[name]
    q = im[r * s:(r + 1) * s, c * s:(c + 1) * s]
    return fit(q[..., :3], (q[..., 3] > .4).astype(np.float32), height, rotate, flip)


def ground(layer, x0, x1, y, blades=26):
    """Vai net dat va co duoi goc."""
    for k in range(5):
        a = x0 + (x1 - x0) * rng.uniform(0, .5)
        stroke(layer, [(a, y + k * 7 + rng.uniform(-2, 2)), (a + (x1 - x0) * rng.uniform(.25, .5), y + k * 7 + rng.uniform(-3, 3))], INK, 2, .55)
    for _ in range(blades):
        x, h = rng.uniform(x0, x1), rng.uniform(12, 34)
        stroke(layer, [(x, y + 6), (x + rng.uniform(-4, 4), y - h * .5), (x + rng.uniform(-14, 14), y - h)], np.array([.32, .35, .24]), 2, .7)


def page_ring(found):
    """Loai chua biet: chi co net muc. Khi nguoi choi tim ra thi moi co mau va ten."""
    p, r = Layer(), Layer()
    cx, cy, rad = 540, 640, 330
    for k in range(3):
        t = np.linspace(-.45, 4.75 + .1 * k, 90)
        q = rad + 6 * np.sin(3 * t + k) + 3 * k
        stroke(p, np.stack([cx + np.cos(t) * q, cy + np.sin(t) * q * .92], 1), GRAPHITE, 2, .38)
    plant = solid("linnea", 122)
    plant[1][int(plant[1].shape[0] * .86):] = 0  # chi lay cuong hoa, bo than bo
    for k in range(12):
        t = -.40 + 5.1 * k / 11.5
        px, py = cx + math.cos(t) * rad, cy + math.sin(t) * rad * .92
        item = (plant[0][:, k % 2 * (plant[1].shape[1] // 2):][:, :plant[1].shape[1] // 2], plant[1][:, k % 2 * (plant[1].shape[1] // 2):][:, :plant[1].shape[1] // 2],
                plant[2][:, k % 2 * (plant[1].shape[1] // 2):][:, :plant[1].shape[1] // 2])
        draw(p, int(px - 55), int(py - 112), item, color=.8 if found else 0, hatch=.5, ink=INK if found else GRAPHITE)
    note(p, 330, 640, 450, "bên trong không mọc gì", 54, GRAPHITE)
    note(p, 190, 1130, 760, "Vòng chưa khép. Phía hở quay về đâu?", 60, indent=0)
    heading(p, 1505, 205, "Linnea" if found else "", 76, 0 if found else 430)
    if found:
        ink_text(p, 1370, 315, "Linnaea borealis", 52, INK, .75)
    x, y, w, h = draw(p, 1098, 385, solid("linnea", 372), color=1 if found else 0, pitch=6)
    label(p, "hai chuông một cuống", (1380, 385), (x + w * .73, y + h * .20), 48)
    y = note(p, 1120, 865, 820, "I. Nơi mọc: ưa bóng, rêu ẩm, gần bạch dương. Nắng trưa không chạm tới.", 60, indent=44)
    note(p, 1120, y + 12, 560, "II. Quả có lông dính, bám vào lông thú mà đi.", 60, indent=44)
    draw(p, 1735, 990, solid("fruit", 230, 10), color=.9 if found else 0)
    note(r, 1130, 1255, 600, "Có tiếng nước. Đến gần thì lại xa hơn." if found else "Thơm nhất khi chiều xuống.", 60, RED, GRID * 1.2)
    return p, r


def ripples(layer, x0, x1, y, rows=5):
    """Mat nuoc ve bang net luon."""
    for k in range(rows):
        yy = y + k * 17
        x = x0 + rng.uniform(0, 60)
        while x < x1 - 40:
            l = rng.uniform(50, 190)
            t = np.linspace(0, 1, 9)
            stroke(layer, np.stack([x + t * l, yy + 3.5 * np.sin(t * 6.3 + k)], 1), np.array([.24, .33, .42]), 2, .55 - .06 * k)
            x += l + rng.uniform(25, 90)


# ------------------------------------------------------------------ Trang vung
def view(name, width):
    """Phong canh ve but muc, mep mo dan nhu ve do."""
    rgb = np.asarray(Image.open(os.path.join(VIEWS, name)).convert("RGB")).astype(np.float32) / 255
    k = width / rgb.shape[1]
    rgb = cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    grey = rgb @ np.array([.30, .59, .11], np.float32)
    lift = (np.argsort(np.argsort(cv2.GaussianBlur(grey, (0, 0), 1).ravel())).reshape(grey.shape) / grey.size).astype(np.float32)
    rgb = np.clip(rgb / np.maximum(grey, .03)[..., None] * (.25 + .70 * (.55 * lift + .45 * np.clip(grey * 1.8, 0, 1)))[..., None], 0, 1)
    h, w = grey.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Mep la nhung vet but chi nghieng dai ngan khac nhau
    d = 1 - (np.abs(x / w * 2 - 1) ** 3.2 + np.abs(y / h * 2 - 1) ** 3.0) ** .5
    u, v = (x * .79 + y * .62).astype(int), np.clip((x * .62 - y * .79 + h).astype(int), 0, h + w - 1)
    streak = noise(h + w, h + w, 3.0, 120, 3)[v, np.clip(u, 0, h + w - 1)]
    a = step(.0, .30, d + (streak - .5) * .55 + (noise(h, w, 90) - .5) * .30) * step(0, .07, d)
    return rgb, a, None


CARD = 340


def card_items():
    q = 300
    return {0: solid("dandelion", q), 1: branch("birch", q, 14), 2: solid("spruce_cone", q, 8), 3: solid("pine_cone", q - 30, -6),
            5: solid("linnea", 190), 6: solid("myosotis", q), 7: solid("clover", 262), 8: solid("bilberry", 285), 9: branch("fern", q, 0), 10: solid("moss", 250), 11: solid("sedge", q)}


def guest_cards():
    """Ba vi khach: hang tren la bong muc, hang duoi da to mau."""
    items = {}
    for k, (name, size) in enumerate((("guest_bird", 235), ("guest_bee", 250), ("guest_butterfly", 262))):
        items[k] = fit(*load(os.path.join(DET, name + ".png")), size)
    return cards(items, 1020, 680, 3)


def cards(items=None, width=2048, height=1408, columns=6):
    """Anh nho cho trang vung: hai hang dau la bong muc cua loai chua gap, hai hang sau la hinh da to mau."""
    global W, H
    keep, sheet = (W, H), np.zeros((height, width, 4), np.float32)
    rows = 1 if items else 2
    for k, item in (items or card_items()).items():
        rgb, a, n = item
        if a.shape[1] > CARD - 10:
            f = (CARD - 10) / a.shape[1]
            rgb, a = cv2.resize(rgb, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            n = None if n is None else cv2.resize(n, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        h, w = a.shape
        for row, colored in ((0, False), (rows, True)):
            W = H = CARD
            l = Layer()
            x, y = (CARD - w) // 2, (CARD - h) // 2
            if colored:
                draw(l, x, y, (rgb, a, n), pitch=4.6)
            else:                       # vet muc loang: than dam, mep hoi nhoe va xom
                big = np.zeros((CARD, CARD), np.float32)
                big[max(y, 0):max(y, 0) + h, max(x, 0):max(x, 0) + w] = a[:CARD, :CARD]
                soft = cv2.GaussianBlur(big, (0, 0), 1.0)
                body = step(.30, .62, soft + (noise(CARD, CARD, 12) - .5) * .22)
                bleed = cv2.GaussianBlur(body, (0, 0), 7) * .30 * noise(CARD, CARD, 40)
                l.over(INK * .55, np.clip(body * (.80 + .22 * noise(CARD, CARD, 70)) + bleed, 0, .97))
            sheet[(row + k // columns) * CARD:(row + k // columns + 1) * CARD, (k % columns) * CARD:(k % columns + 1) * CARD] = np.asarray(l.image()).astype(np.float32) / 255
    W, H = keep
    return Image.fromarray((sheet * 255 + .5).astype(np.uint8), "RGBA")


# Phai khop voi NotebookZones.Cards trong NotebookZones.cs: loai, goc trai tren cua hinh.
ZONES = {
    "home": ("Quanh nhà", ((0, 110, 265), (7, 110, 590), (1, 110, 915), (2, 1100, 150), (3, 1100, 560))),
    "glade": ("Trảng bạch dương", ((5, 110, 265), (8, 110, 590), (10, 110, 915), (9, 1100, 780))),
    "creek": ("Bên suối", ((6, 110, 330), (11, 110, 760))),
    "guest": ("Ghé thăm", ((12, 110, 330), (13, 110, 760), (14, 1100, 330)))}
TRAITS = {0: "Ưa nắng, thích ở gần nhà, ven lối đi. Rễ sâu hơn vẻ ngoài.",
          7: "Nằm sát đất giữa đám cỏ thấp. Càng bị giẫm càng dày.",
          1: "Ưa nắng. Thân trắng, trong đêm vẫn nhìn ra.",
          2: "Ưa bóng, đất mát. Cành thấp quét sát đất.",
          3: "Chịu khô, chịu gió. Chiều xuống, thân đỏ như than.",
          5: "Ưa bóng, bò trên rêu ẩm. Thơm nhất khi chiều xuống.",
          8: "Bụi thấp, dưới tán thưa. Quả giấu sau lá.",
          10: "Không hoa, không rễ. Mỗi năm lên một bậc.",
          9: "Chỗ ẩm và khuất nắng. Lá non cuộn tròn.",
          6: "Chân lúc nào cũng ướt. Hoa nhỏ, mắt vàng.",
          11: "Nhìn như cỏ. Vê thân thì thấy có cạnh.",
          12: "Ai chạy tới thì nó bay. Ai ngồi yên thì nó lại gần.",
          13: "Hoa càng nhiều càng đông. Trời tối là về.",
          14: "Đậu xuống thì khép cánh, trông như chiếc lá."}


def page_zone(key):
    p, r = Layer(), Layer()
    title, slots = ZONES[key]
    heading(p, 540, 190, title, 70)
    for page, x, y in slots:
        end = note(p, x + CARD + 26, y + 92, 462 if x < 1000 else 470, TRAITS[page], 58, leading=GRID * 1.36)
        assert end < y + 230, TRAITS[page]     # qua hai dong thi de len cho ghi ten
        stroke(p, [(x + CARD + 26, y + 292), (x + CARD + 420, y + 294)], INK, 2, .6, True)
    if key == "home":
        note(r, 1130, 1235, 800, "Còn một loài nữa. Chưa thấy ban ngày.", 62, RED)
    if key == "guest":
        note(r, 1130, 1215, 800, "Có lúc tất cả cùng im. Rồi cùng quay đầu về một phía.", 60, RED, GRID * 1.3)
    if key == "glade":
        draw(p, 1085, 120, view("v_glade.png", 870), color=.9, pitch=4.4, detail=.75)
    if key == "creek":
        draw(p, 1085, 250, view("k2.png", 870), color=.9, pitch=4.4, detail=.75)
        ripples(p, 1150, 1880, 860, 4)
    return p, r


# ------------------------------------------------------------------ Kieu trang moi: cay lon, chu len vao khoang trong
def flow(layer, busy, box, paragraphs, size=39, leading=46, gap=20):
    """Viet chu vao cho trong quanh hinh. busy: mat na cho da co hinh. paragraphs: (tieu de, noi dung). Tra ve y cuoi."""
    x0, y0, x1, y1 = box
    f = font(HAND, size)
    space = f.getlength(" ") * 1.06
    solid = cv2.dilate(busy.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (gap * 2 + 1, gap * 2 + 1)))

    def spans(y):
        row = solid[max(0, int(y - size * .62)):int(y + size * .22), x0:x1].any(0)
        edges = np.flatnonzero(np.diff(np.concatenate([[1], row.astype(int), [1]])))
        free = [(x0 + a, x0 + b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 150]
        return [max(free, key=lambda q: q[1] - q[0])] if free else []
    y = y0
    seen = []
    for head, text in paragraphs:
        words = [(w, True) for w in head.split()] + [(w, False) for w in text.split()]
        k, first = 0, True
        while k < len(words):
            if y > y1:
                raise ValueError("het cho: " + " ".join(w for w, _ in words[k:]))
            for a, b in spans(y):
                x = a + (rng.uniform(2, 14) if not first else 0)
                line, start = [], x
                while k < len(words):
                    w = f.getlength(words[k][0]) * 1.06
                    if x + w > b:
                        break
                    line.append(words[k]); x += w + space; k += 1
                # Gop cac chu lien nhau cung muc mau de net viet lien mach
                x = start
                while line:
                    red = line[0][1]; n = 1
                    while n < len(line) and line[n][1] == red:
                        n += 1
                    part = " ".join(w for w, _ in line[:n])
                    ink_text(layer, x, y, part, size, RED if red else INK, .95 if red else .88)
                    if red:
                        stroke(layer, [(x, y + 9), (x + f.getlength(part) * 1.06, y + 8)], RED, 2, .55)
                    if seen and seen[-1][2] == y:
                        seen[-1][1] = x + f.getlength(part) * 1.06
                    else:
                        seen.append([x, x + f.getlength(part) * 1.06, y])
                    x += (f.getlength(part + " ")) * 1.06
                    line = line[n:]
                first = False
                if k >= len(words):
                    break
            y += leading
        y += leading * .32
    return y, seen


def leader(layer, seen, to, text, art, color=INK):
    """Duong noi tu doan chu toi dung bo phan tren hinh, dau kia co cham tron.
    text: mat na cua moi chu tren trang. Thu nhieu diem dat dau va do cong, lay duong khong cat chu."""
    to = np.asarray(to, float)
    starts = [(x, y - 12) for a, b, y in seen for x in (a - 14, b + 14)]
    a, b, y = seen[-1]
    if to[1] > y + 60:
        starts += [(x, y + 20) for x in np.linspace(a + 10, b - 10, 7)]
    a, b, y = seen[0]
    if to[1] < y - 60:
        starts += [(x, y - 42) for x in np.linspace(a + 10, b - 10, 7)]
    t = np.linspace(0, 1, 60)[:, None]
    best = None
    for q in starts:
        q = np.array(q)
        d = to - q
        for bend in (0, .06, -.06, .16, -.16, .28, -.28):
            c = q + d * t + np.array([-d[1], d[0]]) * bend * np.sin(t * math.pi)
            ix, iy = c[:, 0].astype(int).clip(0, W - 1), c[:, 1].astype(int).clip(0, H - 1)
            cost = np.linalg.norm(d) * (1 + abs(bend)) + 900 * text[iy, ix].sum() + 9 * art[iy, ix].sum() + (1e5 if c[:, 0].min() < 60 or c[:, 0].max() > 1985 else 0)
            if best is None or cost < best[0]:
                best = (cost, c, text[iy, ix].sum())
    stroke(layer, best[1], color, 2, .8)
    a = np.linspace(0, 2 * math.pi, 18)
    for k in (3, 7):
        stroke(layer, np.stack([to[0] + np.cos(a) * k, to[1] + np.sin(a) * k], 1), color, 3, .95)
    return int(best[2])


def stamp(layer, text, color, cx, cy):
    """Dau dong go: an duoc, khong an, co doc. Moi trang deu co, o cung mot cho."""
    f = font(CAPS, 46)
    w = f.getlength(text)
    t = Layer()
    for o, k in ((0, 5), (11, 2)):
        x0, x1, y0, y1 = cx - w / 2 - 30 + o, cx + w / 2 + 30 - o, cy - 40 + o, cy + 40 - o
        for u, v in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            stroke(t, [u, v], color, k, .9)
    ink_text(t, cx - w / 2, cy + 15, text, 46, color, 1, CAPS)
    M = cv2.getRotationMatrix2D((cx, cy), 4, 1)
    a = cv2.warpAffine(t.a, M, (W, H))
    a = a * (.55 + .75 * noise(H, W, 9)).clip(0, 1)
    layer.over(color, a * .9)


EDIBLE = {"yes": ("Ăn được", np.array([.20, .38, .20])), "some": ("Ăn một phần", np.array([.42, .38, .14])),
          "no": ("Không ăn", np.array([.38, .30, .24])), "toxic": ("Có độc", np.array([.66, .16, .13]))}


def museum(title, latin, edible, art, left, right, red, source, base=None):
    """Mot loai, hai mat giay. art: (hinh, x, y). left: (tieu de, chu, (x0, y0, x1), (hinh so, u, v)).
    right: cung vay nhung khong co khung: chu chay lien tu tren xuong, len quanh hinh."""
    p, busy = Layer(), None
    if base == "ground":
        ground(p, 160, 900, 1192)
    if base == "water":
        ripples(p, 130, 900, 1110)
    boxes, masks, marks = [], [], Layer()
    for item, x, y in art:
        one = Layer()
        boxes.append(draw(one, x, y, item, pitch=4.7))
        masks.append(one.a > .3)
        ix = np.nonzero(masks[-1].any(0))[0]        # hinh khong duoc tran mep giay
        assert ix[0] >= 80 and ix[-1] <= 1985, (title, len(boxes), ix[0], ix[-1])
        marks.over(one.c, one.a)
    busy = marks.a > .06
    p.over(marks.c, marks.a)
    busy[:, 985:1070] = True                    # gay so
    word, color = EDIBLE[edible]
    size, room = 104, 1920 - font(CAPS, 46).getlength(word) - 30 - 1120 - 45
    while font(HAND, size).getlength(title) * 1.06 > room:
        size -= 4
    ink_text(p, 1120, 200, title, size)
    ink_text(p, 1126, 268, latin, 50, INK, .72)
    stamp(p, word, color, 1920 - font(CAPS, 46).getlength(word) / 2, 185)
    lines, words = [], Layer()

    def link(seen, spot):
        if spot is not None:
            x, y, w, h = boxes[spot[0]]
            iy, ix = np.nonzero(masks[spot[0]])     # bat vao dung net ve gan nhat, khong cham vao khoang trong
            k = np.argmin((ix - x - w * spot[1]) ** 2 + (iy - y - h * spot[2]) ** 2)
            lines.append((seen, (ix[k], iy[k])))
    for head, text, (x0, y0, x1), spot in left:
        link(flow(words, busy, (x0, y0, x1, 1302), [(head, text)], 39, 43, 14)[1], spot)
    y = 338
    for head, text, spot in right:
        if spot is not None and spot[0] > 0:        # chu di canh hinh cua no
            y = max(y, boxes[spot[0]][1] + 26)
        y, seen = flow(words, busy, (1120, int(y), 1962, 1206), [(head, text)], 39, 43, 14)
        link(seen, spot)
    p.over(words.c, words.a)
    block = cv2.dilate((words.a > .2).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    for seen, to in lines:
        cut = leader(p, seen, to, block, busy)
        if cut:
            print("DUONG_NOI_CAT_CHU", title, to, cut)
    foot, small = "Nguồn: " + source + ". Để học, không tự dùng làm thuốc.", 33
    while font(HAND, small).getlength(foot) * 1.06 > 845:
        small -= 1
    assert small >= 28, (title, small)
    ink_text(p, 1124, 1342, foot, small, INK, .72)
    r = Layer()
    note(r, 1130, 1262 if font(HAND, 56).getlength(red) * 1.03 < 800 else 1232, 830, red, 56, RED, 58)
    near = cv2.dilate((r.a > .2).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    hit = int((near & ((words.a > .3) | (marks.a > .3))).sum())      # dong muc do khong duoc de len chu hay hinh
    if hit:
        print("DONG_DO_CHAM", title, hit)
    return p, r


# Noi dung da doi chieu ngay 2026-12-27. Moi trang ghi nguon chinh; chi tiet:
#   Bo cong anh: EMA/HMPC/475726/2020 (re), EMA/HMPC/212895/2008 (re va la), chong chi dinh trong cung tai lieu.
#   Bach duong: EMA, Betulae folium. Viet quat: EMA, Myrtilli fructus siccus.
#   Van sam: Jokinen & Sipponen 2016, Adv Wound Care 5(5):198; Sipponen 2012, Int J Dermatol 51(6):726 (thu tren 23 nguoi).
#   Thong: Ostlund 2009, J Ethnobiology 29(1):94; Zackrisson 2000 (nguoi Sami dung vo trong 1450-1890).
#   Linnea: Thiem & Buk-Berge 2017, Herba Polonica 63(3):56; Oxford Plants 400. Co ba la: NC State Extension; RCP London.
#   Duong xi duc: Royal College of Physicians, London (vuon thuoc); WebMD. Reu: Univ. of Bergen; US Forest Service FEIS.
#   Coi: Kew POWO; RHS. Luu ly: NC State Extension; J Plant Research 2024 (alkaloid trong hoa Myosotis scorpioides); RxList.
def book():
    s, t = solid, tree
    return {
        "dandelion": lambda: museum("Bồ công anh", "Taraxacum officinale", "yes", [(s("dandelion", 960), 175, 205), (s("leaf", 330, 12), 1740, 330), (s("seed", 330, 9), 1130, 850), (s("dandelion_floret", 400), 1770, 800)], [
            ("Cầu hạt.", "Mỗi quả nhỏ mang một chùm lông. Gió nhẹ là bay.", (700, 172, 975), (0, .60, .05)),
            ("Hoa khép.", "Tối trời hoa cụp lại, sáng có nắng mới mở.", (92, 172, 400), (0, .385, .27)),
            ("Lá.", "Mọc sát đất thành vòng. Dài 5 đến 25 phân.", (92, 470, 330), (0, .10, .545)),
            ("Cuống.", "Rỗng, bẻ ra có nhựa trắng.", (730, 440, 975), (0, .575, .33)),
            ("Rễ cọc.", "Đâm thẳng xuống sâu. Nhổ sót một mẩu là mọc lại.", (650, 985, 975), (0, .60, .80)),
            ("Cả cây.", "Cao 5 đến 40 phân, sống nhiều năm.", (92, 985, 380), None)], [
            ("Nơi mọc.", "Chỗ nhiều nắng, đất nén, ven lối đi, quanh nhà.", None),
            ("Ăn được.", "Lá non trộn như rau, hơi đắng. Rễ rang lên, pha uống thay cà phê.", (1, .30, .55)),
            ("Y học.", "Châu Âu ghi nhận cách dùng lâu đời: rễ giúp bớt đầy bụng, khó tiêu nhẹ; rễ và lá làm tăng lượng nước tiểu. Người có sỏi mật, tắc ống mật thì không được dùng.", None),
            ("Tên gọi.", "Tiếng Pháp xưa gọi là răng sư tử, vì mép lá.", None),
            ("Một hoa nhỏ.", "Bông vàng là hàng trăm hoa thế này chen nhau. Mỗi hoa một cánh, năm răng, một hạt.", (3, .20, .25)),
            ("Nhân giống.", "Rắc hạt lên mặt đất ẩm, đừng lấp sâu. Một khúc rễ vùi xuống cũng đâm chồi.", (2, .66, .92))],
            "Đếm lại hai lần. Vẫn thiếu chín hạt.", "EMA/HMPC 2008, 2020"),
        "birch": lambda: museum("Bạch dương", "Betula pendula", "some", [(t("birch", 1030), 250, 150), (s("birch_leaf", 300, 8), 1680, 330), (s("catkin", 370, -4), 1130, 720), (s("birch_seed", 150), 1630, 915)], [
            ("Tán.", "Thưa và rủ, nắng lọt xuống tận đất.", (92, 172, 330), (0, .20, .25)),
            ("Cả cây.", "Cao tới 25 mét, sống chừng trăm năm.", (760, 172, 975), None),
            ("Cành non.", "Mảnh, sần những nốt nhỏ như hạt cát.", (770, 520, 975), (0, .88, .52)),
            ("Vỏ.", "Trắng vì chất betulin. Bóc thành lớp mỏng, ướt vẫn cháy.", (640, 960, 975), (0, .56, .88)),
            ("Gốc già.", "Vỏ nứt đen, sần như đá.", (92, 990, 350), (0, .47, .975))], [
            ("Nơi mọc.", "Ưa sáng, đất hơi ẩm. Rừng có chỗ trống thì nó đến trước.", None),
            ("Lá.", "Hình tam giác, mép răng hai cỡ, mùa thu vàng rực.", (1, .30, .55)),
            ("Ăn được:", "nhựa cây. Đầu xuân khoan một lỗ nhỏ, hứng nước ngọt nhẹ, rồi bịt lại.", None),
            ("Y học.", "Trà lá bạch dương được châu Âu ghi nhận: làm tăng nước tiểu khi đường tiểu khó chịu nhẹ. Bằng chứng là cách dùng lâu đời, chưa đủ thử nghiệm.", None),
            ("Đuôi sóc.", "Hoa đực và hoa cái thành từng dải. Chín thì vỡ vụn, bay đầy mặt đất.", (2, .72, .35)),
            ("Hạt", "nhỏ 2, 3 li, hai cánh mỏng. Bên cạnh là chiếc vảy ba thùy rụng cùng.", (3, .10, .30)),
            ("Nhân giống", "bằng hạt, rắc trên đất trống và ẩm.", None)],
            "Có một đám không mọc thẳng. Tất cả ngả về cùng một phía.", "EMA, Betulae folium", "ground"),
        "spruce": lambda: museum("Vân sam Na Uy", "Picea abies", "some", [(t("spruce", 1040), 265, 145), (s("spruce_cone", 430, -5), 1770, 330), (s("winged", 250), 1130, 750), (s("spruce_tip", 170), 1600, 965)], [
            ("Ngọn", "nhọn hoắt, tuyết không đọng lại được.", (700, 172, 975), (0, .52, .03)),
            ("Cả cây.", "Cao tới 40, 50 mét.", (92, 172, 330), None),
            ("Tán.", "Dày kín. Giữa trưa, đứng ở dưới vẫn như chiều muộn.", (92, 430, 330), (0, .22, .50)),
            ("Cành thấp", "rủ sát đất. Chạm đất lâu ngày thì bén rễ, thành cây mới.", (770, 800, 975), (0, .92, .86)),
            ("Rễ", "lan nông. Thụy Điển có gốc sống hơn chín nghìn năm.", (92, 1258, 975), None)], [
            ("Nơi mọc.", "Chịu bóng, ưa đất mát và ẩm. Cây con đợi hàng chục năm dưới tán.", None),
            ("Quả nón", "treo chúc xuống, dài 10 đến 18 phân. Quả rụng còn lõi là sóc đã ăn.", (1, .20, .45)),
            ("Y học.", "Người Phần Lan bao đời nấu nhựa vân sam thành cao bôi vết thương. Nay thử lại trên người: 23 vết mổ khó lành đều khép miệng. Nhóm thử còn nhỏ, chưa phải kết luận.", None),
            ("Hạt", "có cánh mỏng, vừa rơi vừa xoay.", (2, .25, .35)),
            ("Lá kim", "mọc lẻ từng chiếc, có bốn cạnh, lăn được giữa hai ngón tay.", (2, .98, .50)),
            ("Ăn được:", "đọt non mùa xuân, xanh nhạt, mềm, vị chua như chanh.", (3, .86, .22)),
            ("Nhân giống", "bằng hạt, hoặc bằng cành thấp chạm đất.", None)],
            "Dưới gốc già, chỗ rêu dày, có thứ gì bò sát đất.", "Adv. Wound Care 2016; Int. J. Dermatol. 2012", "ground"),
        "pine": lambda: museum("Thông châu Âu", "Pinus sylvestris", "some", [(t("pine", 1040), 270, 145), (s("pine_cone", 290, 5), 1690, 330), (s("needles", 230), 1130, 925), (s("pine_bark", 330), 1700, 715)], [
            ("Tán", "cao và thưa, nắng xuống được tới gốc.", (92, 172, 330), (0, .15, .22)),
            ("Cả cây.", "Cao 25 đến 35 mét, có cây sống hơn bốn trăm năm.", (730, 172, 975), None),
            ("Vỏ cam.", "Nửa trên mỏng như giấy, chiều xuống đỏ như than.", (680, 600, 975), (0, .54, .55)),
            ("Vỏ gốc", "dày và nứt sâu. Lửa cháy sát đất vẫn sống.", (680, 960, 975), (0, .55, .88)),
            ("Rễ cọc", "đâm sâu tìm nước.", (92, 1010, 400), (0, .47, .985))], [
            ("Nơi mọc.", "Đất cát, khô, đồi cao nhiều nắng.", None),
            ("Quả nón", "hai năm mới chín. Trời khô thì xòe, trời ẩm thì khép.", (1, .15, .50)),
            ("Y học.", "Người Sami cũng dùng lớp vỏ trong làm thuốc. Nó có vitamin C, quý vào cuối đông.", None),
            ("Nhựa", "chưng thành hắc ín, xưa quét thuyền gỗ và mái nhà.", None),
            ("Ăn được:", "lớp vỏ trong, trắng ngà. Người Sami bóc vào mùa xuân, rang hoặc phơi rồi nghiền thành bột, dùng suốt từ năm 1450 tới 1890. Họ chỉ bóc một dải để cây sống tiếp.", (3, .14, .34)),
            ("Lá kim", "mọc từng đôi, chung một bẹ, hai ba năm mới rụng.", (2, .985, .35)),
            ("Nhân giống", "bằng hạt, cần đất trống và nhiều nắng.", None)],
            "Đêm lặng gió, đứng dưới cây cao nhất thì nghe thấy nước.", "J. Ethnobiology 29(1), 2009", "ground"),
        "linnea": lambda: museum("Linnea", "Linnaea borealis", "no", [(s("linnea", 400), 95, 420), (s("fruit", 215, 9), 1790, 330), (s("linnea_cut", 420), 1120, 545), (s("linnea_sprig", 150), 1520, 1010)], [
            ("Hai chuông một cuống.", "Hoa hồng nhạt, dài chừng một phân. Thơm nhẹ, chiều xuống mới rõ.", (92, 172, 640), (0, .30, .10)),
            ("Cuống hoa", "mảnh như chỉ, cao 4 đến 8 phân.", (700, 172, 975), (0, .755, .56)),
            ("Lá", "tròn, nhỏ bằng móng tay, xanh cả mùa đông.", (92, 960, 420), (0, .05, .85)),
            ("Thân bò", "trên rêu, dài vài chục phân, tới đâu bén rễ tới đó.", (560, 960, 975), (0, .62, .955)),
            ("Tên gọi.", "Linnaeus gặp nó ở Lapland năm 1732 và yêu nó hơn mọi loài cây. Người bạn lấy tên ông đặt cho hoa.", (92, 1170, 975), None)], [
            ("Nơi mọc.", "Rừng già, ưa bóng, trên rêu ẩm. Nắng trưa không chạm tới.", None),
            ("Quả", "nhỏ 3 li, có lông dính, bám vào lông thú mà đi.", (1, .12, .60)),
            ("Trong hoa.", "Bốn nhị, hai dài hai ngắn. Lòng hoa có lông mềm. Hoa không tự thụ phấn được, cả thảm có khi chỉ là một cây, nên ít khi có quả.", (2, .60, .62)),
            ("Ăn được không?", "Không dùng làm món ăn.", None),
            ("Y học.", "Ở Na Uy, từ thế kỷ mười tám người ta dùng nó chữa giời leo, chàm, ghẻ và đau khớp. Tới nay chưa ai thử nghiệm đầy đủ.", None),
            ("Nhân giống", "bằng một đoạn thân bò đã có rễ, đặt lên rêu ẩm. Có nơi cây được bảo vệ, không được hái.", (3, .30, .50))],
            "Có tiếng nước. Đến gần thì lại xa hơn.", "Herba Polonica 63(3), 2017; Oxford Plants 400"),
        "forget": lambda: museum("Lưu ly nước", "Myosotis scorpioides", "toxic", [(s("forget_plant", 960), 125, 215), (s("forget_flower", 225), 1700, 330), (s("forget_bud", 270), 1120, 560), (s("forget_seed", 220), 1610, 850), (s("forget_cutting", 215), 1130, 990)], [
            ("Cả cây.", "Cao 15 đến 50 phân, sống nhiều năm.", (92, 172, 400), None),
            ("Lá.", "Mọc so le, đầu tù, sờ ráp vì có lông nằm rạp.", (800, 640, 975), (0, .85, .42)),
            ("Rễ.", "Thân ngầm bò trong bùn. Mỗi đốt lại đâm lên một cây mới.", (790, 945, 975), (0, .955, .815)),
            ("Mép nước.", "Chân ngập chừng 7 phân vẫn sống khỏe.", (92, 1235, 975), None)], [
            ("Hoa.", "Năm cánh, rộng 8 li, giữa có vòng mắt vàng chỉ đường cho ong. Nở từ tháng Năm tới tháng Chín.", (1, .10, .62)),
            ("Ngọn hoa", "cuộn như đuôi bọ cạp, nở tới đâu duỗi ra tới đó. Nụ hồng, hoa xanh.", (2, .70, .16)),
            ("Có độc.", "Trong cây có chất hại gan, ăn uống lâu ngày thì nguy hiểm.", None),
            ("Y học.", "Xưa người ta dùng các cây lưu ly cho bệnh phổi và chảy máu cam. Chưa có bằng chứng, nay khuyên không dùng.", None),
            ("Hạt.", "Mỗi hoa bốn hạt, chưa đầy 2 li, chín thì đen bóng.", (3, .10, .40)),
            ("Nhân giống.", "Mùa hè ngắt một nhánh, cắm xuống bùn ướt. Đầu xuân thì tách bụi.", (4, .62, .45))],
            "Hạt này trôi xuôi. Có thứ khác thì không.", "NC State Extension; J. Plant Research 2024"),
        "clover": lambda: museum("Cỏ ba lá trắng", "Trifolium repens", "some", [(s("clover", 640), 95, 330), (s("clover_leaf", 235), 1720, 330), (s("clover_floret", 330), 1120, 560), (s("clover_nodule", 330), 1690, 800), (s("clover_four", 225), 1130, 985)], [
            ("Hoa.", "Quả cầu trắng, gồm vài chục hoa nhỏ.", (92, 172, 420), (0, .655, .06)),
            ("Hoa gập xuống", "là đã có ong ghé. Ong chỉ tìm hoa còn đứng.", (610, 172, 975), (0, .905, .20)),
            ("Thân bò", "sát đất, cứ mỗi đốt lại bén rễ.", (92, 1040, 400), (0, .20, .87)),
            ("Nhân giống", "bằng hạt, hoặc bằng một đoạn thân bò có rễ.", (520, 1040, 975), (0, .62, .89)),
            ("Cho đất.", "Gieo phủ luống trống để đất tốt lên. Ong rất thích, trâu bò cũng thích.", (92, 1180, 975), None)], [
            ("Nơi mọc.", "Chỗ nhiều nắng, cỏ thấp, đất hay bị giẫm. Cao 10 đến 15 phân.", None),
            ("Lá", "có ba lá chét, mỗi chiếc một vệt nhạt hình chữ V.", (1, .12, .32)),
            ("Một hoa nhỏ.", "Giống hoa đậu: cánh cờ ở sau, hai cánh bên ôm lấy nhị. Mỗi hoa cho một quả đậu tí hon, 3 hoặc 4 hạt.", (2, .80, .30)),
            ("Ăn được:", "lá non trộn hoặc nấu như rau, hoa khô pha trà. Nhưng chỉ ăn ít: lá nhai ra có một lượng nhỏ chất sinh xyanua.", None),
            ("Nốt rễ.", "Vi khuẩn sống trong này lấy đạm từ không khí nuôi cây. Bổ ra ruột hồng là nốt đang làm việc.", (3, .20, .36)),
            ("Bốn lá.", "Hàng nghìn chiếc mới có một.", (4, .90, .45)),
            ("Y học.", "Người bản địa Bắc Mỹ hãm uống khi sốt, cảm, hen. Kinh nghiệm dân gian, chưa có thử nghiệm chắc chắn.", None)],
            "Đặt xuống một chiếc ba lá. Sáng ra thành bốn.", "NC State Extension; Royal College of Physicians; Ohio State Univ."),
        "bilberry": lambda: museum("Việt quất đen", "Vaccinium myrtillus", "yes", [(s("bilberry", 860), 135, 290), (s("berry", 250), 1715, 330), (s("bilberry_flower", 280), 1120, 640), (s("bilberry_rhizome", 235), 1550, 960)], [
            ("Lá", "nhỏ, mép răng cưa li ti, mùa thu đỏ rực.", (92, 172, 400), (0, .06, .155)),
            ("Quả", "mọc lẻ từng trái, giấu sau lá. Ngoài phủ một lớp phấn mờ.", (640, 172, 975), (0, .88, .515)),
            ("Cành non", "xanh và có cạnh. Lá rụng hết, cành vẫn quang hợp suốt mùa đông.", (92, 985, 375), (0, .43, .615)),
            ("Cả cây.", "Cao 10 đến 50 phân. Một bụi sống vài chục năm.", (670, 1050, 975), None)], [
            ("Nơi mọc.", "Rừng thưa, đất chua, dưới thông, vân sam, bạch dương.", None),
            ("Thịt quả", "tím sẫm, dính tay cả ngày. Việt quất ngoài chợ ruột trắng là loài khác.", (1, .12, .60)),
            ("Ăn được:", "ăn tươi, làm mứt, làm bánh. Gấu, cáo và gà rừng cũng ăn. Ở Na Uy, Thụy Điển, Phần Lan, ai cũng được vào rừng hái.", None),
            ("Hoa", "nở tháng Năm, như cái hũ úp ngược. Ong nghệ bám vào, rung cánh cho phấn rơi ra.", (2, .55, .72)),
            ("Y học.", "Quả phơi khô được châu Âu ghi nhận theo cách dùng lâu đời: đỡ tiêu chảy nhẹ, súc miệng khi viêm miệng nhẹ. Dành cho người trên 12 tuổi. Quá ba ngày không đỡ thì đi khám.", None),
            ("Nhân giống", "bằng đoạn thân ngầm có rễ và chồi. Đất phải chua.", (3, .04, .62))],
            "Đêm qua bụi còn đầy quả. Sáng ra chỉ còn cuống.", "EMA, Myrtilli fructus siccus; J. Pollination Ecology 2025"),
        "fern": lambda: museum("Dương xỉ đực", "Dryopteris filix-mas", "toxic", [(branch("fern", 900, 0), 150, 250), (s("crozier", 400), 1610, 330), (s("fern_sori", 270), 1130, 850), (s("fern_rhizome", 330), 1650, 860)], [
            ("Lá", "xẻ hai lần, dài 60 đến 120 phân, mọc xòe thành phễu.", (92, 172, 420), (0, .25, .30)),
            ("Lá chét", "lại chia thành nhiều thùy tròn.", (690, 172, 975), (0, .80, .42)),
            ("Cuống", "phủ vảy nâu.", (640, 1040, 975), (0, .51, .955)),
            ("Cả cây", "cao cỡ ngang hông người lớn.", (92, 1040, 390), None)], [
            ("Nơi mọc.", "Rừng ẩm, nhiều bóng, đất có lá mục. Nắng gắt thì úa.", None),
            ("Lá non", "cuộn tròn như đầu cây đàn. Có loài dương xỉ khác ăn được lúc này, loài này thì không.", (1, .30, .20)),
            ("Có độc.", "Ăn nhầm có thể mù mắt, nặng thì chết người. Bò ăn phải thân ngầm cũng bị mù.", None),
            ("Y học.", "Xưa là thuốc tẩy sán dây nổi tiếng khắp châu Âu. Liều chữa quá sát liều độc nên nay đã bỏ.", None),
            ("Bào tử.", "Không hoa, không hạt. Mặt dưới lá có hai hàng ổ tròn, trong chứa bào tử mịn như bụi.", (2, .62, .40)),
            ("Thân ngầm", "ngắn và to, nằm ngay dưới gốc lá. Phần độc nhất.", (3, .05, .60)),
            ("Nhân giống.", "Tách bụi vào mùa xuân, hoặc rắc bào tử lên đất ẩm rồi đợi rất lâu.", None)],
            "Có một đêm nó nở hoa.", "Vườn thuốc Royal College of Physicians, London"),
        "moss": lambda: museum("Rêu bậc thang", "Hylocomium splendens", "no", [(s("moss", 690), 95, 330), (s("moss_step", 280), 1690, 330), (s("moss_capsule", 320), 1120, 620), (s("moss_wall", 260), 1660, 890)], [
            ("Bậc năm nay", "xanh vàng, mọc từ lưng bậc cũ.", (390, 172, 720), (0, .84, .10)),
            ("Đếm bậc", "thì biết ít nhất nó bao nhiêu tuổi. Mỗi năm một bậc.", (92, 300, 400), (0, .50, .46)),
            ("Bậc cũ", "ngả nâu, chết dần ở dưới mà vẫn đỡ phần trên.", (620, 940, 975), (0, .33, .80)),
            ("Thân", "đỏ, không có rễ thật.", (92, 1130, 400), (0, .04, .93)),
            ("Uống nước", "mưa bằng cả thân và lá. Khô thì giòn, gặp mưa xanh lại.", (520, 1130, 975), None)], [
            ("Nơi mọc.", "Nền rừng mát và ẩm, dưới bóng. Trùm lên cả đá và thân cây đổ.", None),
            ("Một bậc", "chia nhánh hai ba lần như lông chim, dài chừng 2 đến 5 phân.", (1, .20, .45)),
            ("Ăn được không?", "Người không ăn. Hươu và tuần lộc thỉnh thoảng gặm.", None),
            ("Nang bào tử", "cong ngang trên cuống đỏ. Nắp rơi thì bào tử bay ra. Rất ít khi gặp, vì cây đực và cây cái mọc riêng.", (2, .80, .10)),
            ("Y học.", "Chưa có cách dùng làm thuốc nào được ghi nhận chắc chắn.", None),
            ("Dựng nhà.", "Ở Bergen, Na Uy, người ta nhét rêu này vào khe giữa các thân gỗ cho kín gió. Nhà gỗ của bạn cũng vậy.", (3, .06, .52)),
            ("Nhân giống.", "Đặt một mảng rêu lên chỗ ẩm và râm, ấn nhẹ, giữ ướt. Rất chậm.", None)],
            "Có vết lún vừa một bàn chân. Đo thử thì đúng bằng chân mình.", "Đại học Bergen; US Forest Service; Đại học Lund"),
        "sedge": lambda: museum("Cói nước", "Carex acuta", "no", [(s("sedge", 880), 105, 260), (s("sedge_cut", 195), 1590, 365), (s("sedge_fruit", 290), 1120, 650), (s("sedge_hay", 135), 1570, 990)], [
            ("Bông đực", "ở trên cùng, mảnh và nâu.", (92, 172, 380), (0, .415, .06)),
            ("Bông cái", "ở dưới, mập hơn. Gió đưa phấn.", (700, 172, 975), (0, .57, .46)),
            ("Lá", "dài, mép ráp, vuốt ngược thì đứt tay.", (92, 1010, 370), (0, .10, .52)),
            ("Rễ", "đan thành tấm, giữ cho bờ suối khỏi lở.", (640, 1190, 975), (0, .53, .99)),
            ("Nhân giống.", "Tách bụi đầu xuân, cắm xuống bùn sát mép nước.", (92, 1215, 440), None)], [
            ("Nơi mọc.", "Sát mép nước, đất bùn. Cao 50 đến 120 phân.", None),
            ("Thân cỏ", "thường tròn và rỗng.", (1, .70, .12)),
            ("Thân cói", "ba cạnh, đặc ruột. Vê giữa hai ngón tay là biết ngay.", (1, .14, .45)),
            ("Ăn được không?", "Người không ăn. Trâu bò gặm lúc còn non.", None),
            ("Quả", "nằm trong một cái túi nhỏ 2 đến 3 li, đầu túi thò ra hai sợi nhụy. Cạnh nó là chiếc vảy nâu che ngoài.", (2, .46, .42)),
            ("Y học.", "Loài này chưa có cách dùng làm thuốc nào được ghi nhận.", None),
            ("Đi giày.", "Người Sami phơi khô vài loài cói, vò mềm rồi lót đầy trong giày thay tất. Ướt chân mà vẫn ấm.", (3, .06, .40))],
            "Nước đứng lại một nhịp, rồi chảy tiếp.", "Kew; Royal Horticultural Society", "water")}


def tabs():
    """Bon the vai danh dau vung, tho ra tren mep so."""
    global W, H
    keep = (W, H)
    W, H = 1400, 128
    l = Layer()
    for k, (text, color) in enumerate((("Quanh nhà", (.58, .47, .28)), ("Trảng cây", (.42, .47, .33)), ("Bên suối", (.33, .43, .48)), ("Ghé thăm", (.55, .36, .27)))):
        x0 = k * 340
        y, x = np.mgrid[0:120, 0:320].astype(np.float32)
        weave = .5 + .25 * np.sin(x * 2.1) + .25 * np.sin(y * 2.1)
        cloth = np.array(color, np.float32) * (.72 + .22 * weave + .30 * noise(120, 320, 40))[..., None]
        edge = np.minimum(np.minimum(x - 6, 314 - x), y - 8 - 2 * noise(120, 320, 14))
        stitch = (np.abs(edge - 11) < 1.3) * (np.mod(x + y, 13) < 8)
        cloth = cloth * (1 - .5 * np.exp(-np.clip(edge, 0, 99) / 5))[..., None] * (1 - stitch[..., None]) + np.array([.86, .78, .62]) * stitch[..., None]
        l.over(cloth, np.clip(edge + .5, 0, 1), x0, 0)
        ink_text(l, x0 + 160 - font(HAND, 54).getlength(text) * .52, 62, text, 54, np.array([.14, .11, .09]))
    im = l.image()
    W, H = keep
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    paper().save(os.path.join(OUT, "N_spread.png"))
    cards().save(os.path.join(OUT, "N_cards.png"))
    guest_cards().save(os.path.join(OUT, "N_guest_cards.png"))
    tabs().save(os.path.join(OUT, "N_tabs.png"))
    pages = {"zone_home": lambda: page_zone("home"), "zone_glade": lambda: page_zone("glade"), "zone_creek": lambda: page_zone("creek"), "zone_guest": lambda: page_zone("guest"),
             "ring": lambda: page_ring(False), **book()}
    for name, build in pages.items():
        ink, red = build()
        ink.image().save(os.path.join(OUT, "N_%s.png" % name))
        if red.a.any():             # chi giu dai chua dong muc do; phai khop voi NotebookView.RedStrip
            assert red.a.sum() - red.a[1140:1360, 1024:].sum() < 1, name
            red.image().crop((1024, 1140, 2048, 1360)).save(os.path.join(OUT, "N_%s_red.png" % name))
    print("LUCENT_NOTEBOOK_OK", OUT)


if __name__ == "__main__":
    main()
