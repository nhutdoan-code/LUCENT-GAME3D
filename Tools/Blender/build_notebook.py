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


def page_dandelion():
    p, r = Layer(), Layer()
    x, y, w, h = draw(p, 100, 205, solid("dandelion", 1000))
    label(p, "cầu hạt", (720, 250), (x + w * .60, y + h * .055))
    label(p, "hoa khép, đang kết hạt", (118, 275), (x + w * .385, y + h * .275))
    label(p, "lá răng cưa", (770, 560), (x + w * .83, y + h * .475))
    label(p, "rễ cọc", (720, 1070), (x + w * .575, y + h * .82))
    stroke(p, [(130, y + h * .645), (360, y + h * .655), (430, y + h * .648)], INK, 2, .5)
    stroke(p, [(650, y + h * .648), (800, y + h * .655), (950, y + h * .647)], INK, 2, .5)
    heading(p, 1505, 205, "Bồ công anh")
    ink_text(p, 1310, 315, "Taraxacum officinale", 52, INK, .75)
    y = note(p, 1120, 410, 820, "I. Nơi mọc: chỗ nhiều nắng, đất gần nhà, ven lối đi. Đất nén chặt vẫn sống.", 60, indent=44)
    y = note(p, 1120, y + 16, 820, "II. Tưởng là một bông, thật ra là cả trăm hoa nhỏ chen nhau trên một đế.", 60, indent=44)
    note(p, 1120, y + 16, 500, "III. Hạt mang chùm lông. Gió đưa đi xa, gặp đất trống thì nảy mầm.", 60, indent=44)
    draw(p, 1660, 770, solid("seed", 400, 11))
    label(p, "hạt, phóng to", (1420, 1010), (1800, 1060), 46)
    note(r, 1130, 1235, 560, "Đếm lại hai lần. Vẫn thiếu chín hạt.", 60, RED, GRID * 1.3)
    return p, r


def page_birch():
    p, r = Layer(), Layer()
    ground(p, 170, 760, 1192)
    x, y, w, h = draw(p, 200, 150, tree("birch", 1040), pitch=5.0)
    label(p, "tán rủ, thưa", (690, 330), (x + w * .80, y + h * .32))
    label(p, "vỏ trắng, bong", (690, 1010), (x + w * .56, y + h * .90))
    ink_text(p, 690, 1062, "như giấy", 48)
    heading(p, 1505, 205, "Bạch dương")
    ink_text(p, 1355, 315, "Betula pendula", 52, INK, .75)
    y = note(p, 1120, 410, 820, "I. Nơi mọc: ưa sáng, đất hơi ẩm. Rừng có chỗ trống thì đến trước các loài khác.", 60, indent=44)
    draw(p, 1100, 700, branch("birch", 470, 24))
    draw(p, 1500, 735, solid("catkin", 400, -4))
    label(p, "đuôi sóc", (1700, 800), (1640, 850))
    note(p, 1690, 890, 260, "II. Hạt rất nhỏ, có cánh mỏng.", 56, leading=GRID * 1.35)
    note(r, 1130, 1225, 800, "Có một đám không mọc thẳng. Tất cả ngả về cùng một phía.", 60, RED, GRID * 1.3)
    return p, r


def page_spruce():
    p, r = Layer(), Layer()
    ground(p, 150, 800, 1192)
    x, y, w, h = draw(p, 210, 140, tree("spruce", 1050), pitch=5.0, tone_shift=-.08)
    label(p, "cành thấp rủ", (690, 900), (x + w * .86, y + h * .80))
    ink_text(p, 690, 952, "sát đất", 48)
    label(p, "ngọn nhọn", (640, 230), (x + w * .53, y + h * .05))
    heading(p, 1505, 205, "Vân sam Na Uy", 72)
    ink_text(p, 1400, 315, "Picea abies", 52, INK, .75)
    note(p, 1120, 410, 820, "I. Nơi mọc: chịu bóng, ưa đất mát và ẩm. Quanh gốc rêu lên dày.", 60, indent=44)
    draw(p, 1110, 650, branch("spruce", 500, 16), detail=.8, tone_shift=-.10)
    x, y, w, h = draw(p, 1560, 680, solid("spruce_cone", 470, -5))
    label(p, "quả nón", (1770, 780), (x + w * .72, y + h * .30))
    note(p, 1770, 860, 190, "treo chúc xuống, dài gần bằng bàn tay", 50, leading=GRID * 1.2)
    note(r, 1130, 1235, 800, "Dưới gốc già, chỗ rêu dày, có thứ gì bò sát đất.", 60, RED, GRID * 1.3)
    return p, r


def page_pine():
    p, r = Layer(), Layer()
    ground(p, 170, 780, 1192)
    x, y, w, h = draw(p, 190, 140, tree("pine", 1050), pitch=5.0)
    label(p, "vỏ cam", (690, 640), (x + w * .56, y + h * .47))
    label(p, "vỏ nâu, nứt sâu", (680, 1000), (x + w * .56, y + h * .86))
    heading(p, 1505, 205, "Thông châu Âu", 70)
    ink_text(p, 1360, 315, "Pinus sylvestris", 52, INK, .75)
    note(p, 1120, 410, 820, "I. Nơi mọc: đất cát, khô, đồi cao nhiều nắng. Rễ cọc đâm sâu tìm nước.", 60, indent=44)
    draw(p, 1100, 640, branch("pine", 500, 10), detail=.8)
    x, y, w, h = draw(p, 1600, 640, solid("pine_cone", 330, 6))
    label(p, "quả nón", (1730, 1030), (x + w * .55, y + h * .92))
    note(p, 1560, 1095, 390, "Lá kim mọc từng đôi.", 56)
    note(r, 1130, 1235, 800, "Đêm lặng gió, đứng dưới cây cao nhất thì nghe thấy nước.", 60, RED, GRID * 1.3)
    return p, r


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


def page_forget_me_not():
    p, r = Layer(), Layer()
    x, y, w, h = draw(p, 150, 150, solid("myosotis", 960), pitch=5.4)
    ripples(p, 130, 780, 1105)
    label(p, "nụ", (740, 400), (x + w * .955, y + h * .145))
    label(p, "mắt vàng", (700, 250), (x + w * .80, y + h * .075))
    label(p, "chân ngập nước", (640, 1060), (x + w * .47, y + h * .965))
    heading(p, 1505, 205, "Lưu ly nước")
    ink_text(p, 1310, 315, "Myosotis scorpioides", 52, INK, .75)
    yy = note(p, 1120, 410, 820, "I. Nơi mọc: sát mép nước, chân lúc nào cũng ướt. Nửa nắng nửa bóng.", 60, indent=44)
    yy = note(p, 1120, yy + 16, 820, "II. Chùm hoa cuộn lại như đuôi bọ cạp, nở tới đâu duỗi ra tới đó.", 60, indent=44)
    note(p, 1120, yy + 16, 820, "III. Hạt rơi xuống suối thì nổi, trôi theo dòng mà đi.", 60, indent=44)
    ripples(p, 1130, 1900, 1010, 4)
    for k in range(4):   # hat nho den bong, troi xuoi
        cx, cy = 1260 + 150 * k + rng.uniform(-20, 20), 985 + rng.uniform(-6, 6)
        m = np.zeros((H, W), np.uint8)
        cv2.ellipse(m, (int(cx), int(cy)), (15, 9), rng.uniform(-20, 20), 0, 360, 255, -1, cv2.LINE_AA)
        p.over(INK, m.astype(np.float32) / 255 * .85)
    stroke(p, [(1290, 940), (1460, 932), (1640, 940)], INK, 2, .7)
    stroke(p, [(1612, 922), (1642, 940), (1610, 956)], INK, 2, .7)
    note(r, 1130, 1215, 800, "Hạt này trôi xuôi. Có thứ khác thì không.", 60, RED)
    return p, r


def page_species(item, title, latin, notes, red, labels=(), at=(120, 190), title_size=76, base=None):
    """Khung chung cho cac loai them sau: ben trai la ca cay, ben phai la ten va ba doan ghi chep."""
    p, r = Layer(), Layer()
    if base == "ground":
        ground(p, 150, 850, 1180)
    x, y, w, h = draw(p, at[0], at[1], item, pitch=5.4)
    if base == "water":
        ripples(p, 130, 860, 1120)
    for text, tx, ty, u, v in labels:
        label(p, text, (tx, ty), (x + w * u, y + h * v))
    heading(p, 1505, 205, title, title_size)
    ink_text(p, 1505 - font(HAND, 52).getlength(latin) * .53, 315, latin, 52, INK, .75)
    yy = 410
    for k, text in enumerate(notes):
        yy = note(p, 1120, yy, 820, "I" * (k + 1) + ". " + text, 60, indent=44) + 16
    note(r, 1130, 1225, 800, red, 60, RED, GRID * 1.3)
    return p, r


def fern_item(height):
    return branch("fern", height, 0)


def page_clover():
    return page_species(solid("clover", 700), "Cỏ ba lá trắng", "Trifolium repens",
                        ("Nơi mọc: chỗ nhiều nắng, cỏ thấp, đất hay bị giẫm. Thân bò, tới đâu bén rễ tới đó.",
                         "Mỗi lá chét có một vệt nhạt hình chữ V. Không chiếc nào giống hẳn chiếc nào.",
                         "Rễ có nốt nhỏ như hạt vừng. Vi khuẩn sống trong đó lấy đạm từ không khí, nuôi cả đám cỏ chung quanh."),
                        "Đặt xuống một chiếc ba lá. Sáng ra thành bốn.",
                        (("hoa già gập xuống", 100, 250, .31, .27), ("vệt chữ V", 130, 1050, .20, .49)), (90, 230), 70)


def page_bilberry():
    return page_species(solid("bilberry", 900), "Việt quất đen", "Vaccinium myrtillus",
                        ("Nơi mọc: rừng thưa, đất chua, dưới thông, vân sam và bạch dương. Nắng lọt qua tán là vừa.",
                         "Quả mọc lẻ từng trái, không thành chùm. Thịt quả tím, dính tay cả ngày chưa sạch.",
                         "Cành non xanh và có cạnh. Mùa đông rụng hết lá, cành vẫn xanh."),
                        "Đêm qua bụi còn đầy quả. Sáng ra chỉ còn cuống.",
                        (("quả có phấn", 660, 1050, .74, .70), ("mép răng cưa nhỏ", 105, 1050, .20, .64)), (120, 170), 72, "ground")


def page_fern():
    p, r = page_species(fern_item(960), "Dương xỉ đực", "Dryopteris filix-mas",
                        ("Nơi mọc: rừng ẩm, nhiều bóng, đất có lá mục. Nắng gắt thì úa.",
                         "Không có hoa, không có hạt. Mặt dưới lá có những chấm nâu xếp hai hàng, trong đó là bào tử, mịn như bụi.",
                         "Lá non cuộn tròn như đầu cây đàn, duỗi dần ra."),
                        "Có một đêm nó nở hoa.", (("lá chét xẻ hai lần", 640, 1130, .70, .80),), (120, 170), 74, "ground")
    return p, r


def page_moss():
    return page_species(solid("moss", 720), "Rêu bậc thang", "Hylocomium splendens",
                        ("Nơi mọc: nền rừng mát và ẩm, dưới bóng. Trùm lên cả đá và thân cây đổ.",
                         "Mỗi năm mọc thêm một bậc, từ lưng bậc cũ. Đếm bậc thì biết tuổi.",
                         "Không có rễ thật. Uống nước mưa bằng cả thân và lá."),
                        "Có vết lún vừa một bàn chân. Đo thử thì đúng bằng chân mình.",
                        (("bậc năm nay", 560, 190, .84, .10), ("năm ngoái", 700, 760, .64, .42), ("bậc cũ, ngả nâu", 480, 960, .28, .82)), (90, 250), 72)


def page_sedge():
    return page_species(solid("sedge", 930), "Cói nước", "Carex acuta",
                        ("Nơi mọc: sát mép nước, đất bùn. Chân ngập cũng không sao.",
                         "Nhìn như cỏ mà không phải cỏ. Vê thân giữa hai ngón tay: có ba cạnh.",
                         "Rễ đan vào nhau thành tấm, giữ cho bờ suối khỏi lở."),
                        "Nước đứng lại một nhịp, rồi chảy tiếp.",
                        (("bông đực", 760, 215, .665, .10), ("bông cái", 760, 330, .635, .25)), (70, 170), 76, "water")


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
            5: solid("linnea", 190), 6: solid("myosotis", q), 7: solid("clover", 262), 8: solid("bilberry", 285), 9: fern_item(q), 10: solid("moss", 250), 11: solid("sedge", q)}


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


# ------------------------------------------------------------------ Trang ghi them
def art_dandelion(p):
    draw(p, 130, 215, solid("leaf", 640, 14))
    draw(p, 600, 330, solid("seed", 400, -9))
    label(p, "mép răng cưa", (190, 910), (330, 720))


def art_birch(p):
    draw(p, 120, 210, solid("birch_leaf", 600, 10))
    draw(p, 640, 250, solid("catkin", 540, -5))
    label(p, "mép răng hai cỡ", (150, 890), (300, 600))


def art_spruce(p):
    x, y, w, h = draw(p, 150, 220, solid("winged", 560, 0))
    label(p, "cánh mỏng, rơi thì xoay", (120, 890), (x + w * .36, y + h * .50))
    label(p, "lá kim mọc lẻ", (620, 870), (x + w * .74, y + h * .84))


def art_pine(p):
    x, y, w, h = draw(p, 170, 215, solid("needles", 600, 0))
    label(p, "từng đôi, chung một bẹ", (330, 905), (x + w * .20, y + h * .86))


def art_linnea(p):
    x, y, w, h = draw(p, 330, 200, solid("fruit", 610, 9))
    label(p, "đầu lông có chất dính", (160, 880), (x + w * .16, y + h * .66))


def art_forget(p):
    rgb, a, n = solid("myosotis", 1250)
    q = np.s_[:int(a.shape[0] * .50)]
    fade = step(a.shape[0] * .50, a.shape[0] * .40, np.arange(a.shape[0], dtype=np.float32))[q][:, None]
    draw(p, 110, 210, (rgb[q], a[q] * fade, n[q]))


def art_clover(p):
    x, y, w, h = draw(p, 230, 195, solid("clover_leaf", 660, 0))
    label(p, "đầu lá hơi lõm", (640, 880), (x + w * .72, y + h * .62))


def art_bilberry(p):
    x, y, w, h = draw(p, 270, 200, solid("berry", 600, 0))
    label(p, "bổ đôi, phóng to", (120, 880), (x + w * .24, y + h * .80))


def art_fern(p):
    x, y, w, h = draw(p, 210, 195, solid("crozier", 660, 0))
    label(p, "vảy nâu", (760, 420), (x + w * .585, y + h * .55))


def art_moss(p):
    x, y, w, h = draw(p, 220, 195, solid("moss_step", 660, 0))
    label(p, "một bậc, phóng to", (590, 880), (x + w * .60, y + h * .55))


def art_sedge(p):
    x, y, w, h = draw(p, 130, 300, solid("sedge_cut", 400, 0))
    label(p, "cói: ba cạnh, đặc", (130, 850), (x + w * .20, y + h * .82))
    label(p, "cỏ: tròn, rỗng", (620, 850), (x + w * .78, y + h * .88))


MORE = {
    "dandelion": (art_dandelion, ("Cao từ 5 đến 40 phân. Cuống rỗng, bẻ ra có nhựa trắng như sữa.",
                                  "Tên phương Tây nghĩa là răng sư tử, gọi theo mép lá.",
                                  "Tối trời hoa khép lại, sáng có nắng mới mở. Trời sắp mưa cũng khép.",
                                  "Lá non ăn được, hơi đắng. Rễ rang lên pha uống thay cà phê.")),
    "birch": (art_birch, ("Cao tới 25 mét, sống chừng trăm năm. Vỏ già ở gốc nứt đen.",
                          "Vỏ bóc thành lớp mỏng, ướt vẫn cháy. Người xưa lót dưới mái cỏ cho khỏi dột.",
                          "Mùa xuân khoan thân lấy nhựa, uống ngọt nhẹ.",
                          "Tán thưa, nắng lọt xuống tận đất, nên cỏ hoa mọc được ở dưới.")),
    "spruce": (art_spruce, ("Cao tới 40, 50 mét. Cây non chịu bóng hàng chục năm, chờ có chỗ trống mới vươn lên.",
                            "Tán dày. Giữa trưa, đứng ở dưới vẫn như chiều muộn.",
                            "Đọt non mùa xuân xanh nhạt, vị chua, ăn được.",
                            "Ở Thụy Điển có gốc mà bộ rễ đã sống hơn chín nghìn năm.")),
    "pine": (art_pine, ("Cao 25 đến 35 mét. Vỏ gốc dày, lửa cháy sát đất vẫn sống.",
                        "Lá kim hai ba năm mới rụng, nên mùa đông cây vẫn xanh.",
                        "Nhựa thơm. Xưa nấu thành hắc ín quét thuyền gỗ.",
                        "Quả nón hai năm mới chín.")),
    "linnea": (art_linnea, ("Cao chưa tới một gang, thân bò dài hơn một mét. Nở tháng Sáu, tháng Bảy.",
                            "Mang tên Linnaeus, người đặt tên cho muôn loài. Trong tranh, ông hay cầm một nhành.",
                            "Mùi thơm như hạnh nhân, chiều xuống mới rõ.",
                            "Ít khi kết hạt. Phần lớn lan ra bằng thân bò.")),
    "forget": (art_forget, ("Cao 15 đến 50 phân, nở từ tháng Năm tới tháng Chín.",
                            "Nụ màu hồng, nở ra thành xanh. Vẫn là một bông.",
                            "Lá có lông ngắn nằm rạp, sờ hơi ráp.",
                            "Chuyện xưa kể người hái hoa bên sông bị nước cuốn, chỉ kịp nói: xin đừng quên.")),
    "clover": (art_clover, ("Cao 5 đến 20 phân. Hoa nở từ tháng Năm tới mùa thu, ong nghệ rất thích.",
                            "Hoa đã có ong ghé thì gập xuống. Ong chỉ tìm những hoa còn đứng.",
                            "Lá và hoa ăn được. Bò, cừu và hươu đều thích.",
                            "Chiếc bốn lá hiếm lắm, hàng nghìn chiếc mới có một.")),
    "bilberry": (art_bilberry, ("Cao 10 đến 50 phân. Hoa hồng nhạt như chuông nhỏ, quả chín giữa hè.",
                                "Phấn mờ trên quả là một lớp sáp. Chùi đi thì quả thẫm lại.",
                                "Một bụi sống được vài chục năm, lan rộng bằng thân ngầm.",
                                "Gấu, cáo và gà rừng đều ăn. Ở Bắc Âu, ai cũng được vào rừng hái.")),
    "fern": (art_fern, ("Cao 60 đến 120 phân. Vảy nâu phủ kín cuống lá non.",
                        "Họ hàng của nó đã có mặt trước cả khủng long.",
                        "Một lá thả ra hàng triệu bào tử theo gió. Rất ít cái nảy mầm.",
                        "Chuyện xưa: đêm giữa hè dương xỉ nở hoa. Ai thấy thì tìm được của giấu. Chưa ai thấy.")),
    "moss": (art_moss, ("Mỗi bậc dài chừng hai phân.",
                        "Khô thì giòn, gặp mưa xanh lại.",
                        "Đá trơ cũng mọc được, miễn là ẩm.",
                        "Nhà gỗ xưa nhét rêu vào khe giữa các thân cây cho kín gió.")),
    "sedge": (art_sedge, ("Cao 40 đến 120 phân. Bông đực ở trên, bông cái ở dưới, nở đầu hè.",
                          "Thân cỏ thì tròn, rỗng và chia đốt. Thân cói đặc ruột, có ba cạnh.",
                          "Cá con và ấu trùng chuồn chuồn trốn giữa các gốc ngập nước.",
                          "Người phương Bắc phơi khô vài loài cói, lót trong giày cho ấm chân."))}


def page_more(key):
    """Ben trai: hinh phong to. Ben phai: ghi them ve loai do."""
    p, big = Layer(), Layer()
    art, facts = MORE[key]
    art(big)
    down = 130                       # hinh nam giua trang
    p.c[down:], p.a[down:] = big.c[:-down], big.a[:-down]
    y = 290
    for text in facts:
        stroke(p, [(1122, y - 18), (1150, y - 20)], INK, 3, .8)
        y = note(p, 1170, y, 770, text, 62, leading=GRID * 1.5) + 34
    return p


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
        return [(x0 + a, x0 + b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 118]
    y = y0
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
                    x += (f.getlength(part + " ")) * 1.06
                    line = line[n:]
                first = False
                if k >= len(words):
                    break
            y += leading
        y += leading * .32
    return y


def page_forget_full():
    """Mau: luu ly nuoc, hai mat giay."""
    p = Layer()
    draw(p, 100, 175, solid("forget_plant", 1010), pitch=4.6)
    draw(p, 1690, 330, solid("forget_flower", 230), pitch=4.4)
    draw(p, 1120, 520, solid("forget_bud", 300), pitch=4.4)
    draw(p, 1600, 760, solid("forget_seed", 235), pitch=4.4)
    draw(p, 1130, 965, solid("forget_cutting", 245), pitch=4.4)
    busy = p.a > .06
    busy[:, 985:1070] = True                   # gay so
    busy[1300:, :] = True
    ink_text(p, 1120, 200, "Lưu ly nước", 104)
    ink_text(p, 1126, 268, "Myosotis scorpioides", 50, INK, .72)
    # Moi doan nam gon mot ben than cay, mat khong phai nhay qua hinh
    flow(p, busy, (92, 172, 420, 420), [("Cả cây.", "Cao 15 đến 50 phân. Thân mềm, có lông nằm rạp.")], 39, 43, 14)
    flow(p, busy, (690, 172, 978, 480), [("Lá.", "Mọc so le, đầu tù, sờ ráp như lưỡi mèo.")], 39, 43, 14)
    flow(p, busy, (800, 640, 978, 1010), [("Rễ.", "Thân ngầm bò ngang trong bùn. Mỗi đốt lại đâm lên một cây mới.")], 39, 43, 14)
    flow(p, busy, (92, 1225, 978, 1290), [("Sống cùng", "cói, dương xỉ. Đất khô thì rũ ngay.")], 39, 43, 14)
    flow(p, busy, (1120, 336, 1962, 1190), [
        ("Hoa.", "Năm cánh tròn, giữa có vòng mắt vàng. Ong nhìn vòng vàng ấy mà tìm đường vào. Nở từ tháng Năm tới tháng Chín."),
        ("Ngọn hoa", "cuộn như đuôi bọ cạp, nở tới đâu duỗi ra tới đó. Nụ hồng, mới nở hơi tím, rồi mới xanh hẳn."),
        ("Hạt.", "Mỗi hoa cho bốn hạt, chưa đầy hai li, đen và bóng khi đã chín. Hạt nổi trên nước, theo dòng mà đi."),
        ("Nhân giống.", "Dễ nhất là cành: ngắt một nhánh, cắm xuống bùn ướt, chẳng bao lâu ra rễ trắng. Tách bụi vào mùa xuân cũng được. Gieo hạt thì chậm hơn.")], 39, 43, 14)
    flow(p, busy, (1340, 1060, 1900, 1200), [("Người xưa", "sắc lá uống khi ho. Nay biết trong cây có chất hại gan, không ai uống nữa.")], 39, 43, 14)
    r = Layer()
    note(r, 1130, 1262, 800, "Hạt này trôi xuôi. Có thứ khác thì không.", 58, RED, GRID * 1.3)
    return p, r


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
             "dandelion": page_dandelion, "birch": page_birch, "spruce": page_spruce, "pine": page_pine, "ring": lambda: page_ring(False), "linnea": lambda: page_ring(True),
             "forget": page_forget_me_not, "clover": page_clover, "bilberry": page_bilberry, "fern": page_fern, "moss": page_moss, "sedge": page_sedge}
    for name, build in pages.items():
        ink, red = build()
        ink.image().save(os.path.join(OUT, "N_%s.png" % name))
        if red.a.any():             # chi giu dai chua dong muc do; phai khop voi NotebookView.RedStrip
            assert red.a.sum() - red.a[1140:1360, 1024:].sum() < 1, name
            red.image().crop((1024, 1140, 2048, 1360)).save(os.path.join(OUT, "N_%s_red.png" % name))
    for name in MORE:
        page_more(name).image().save(os.path.join(OUT, "N_%s_more.png" % name))
    print("LUCENT_NOTEBOOK_OK", OUT)


if __name__ == "__main__":
    main()
