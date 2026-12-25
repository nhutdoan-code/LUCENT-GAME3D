"""Cuon so ghi chep tu nhien hoc kieu cu: net muc, but chi mau, chu viet tay tren giay ke o.
Dung: python3 build_notebook.py <thu muc anh chi tiet> <T_Foliage.png> <thu muc font> <thu muc xuat>
Muoi hai anh dau vao do render_details.py va render_notebook_plants.py tao ra tu chinh model trong game."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DET, FOLIAGE, FONTS, OUT = sys.argv[1:5]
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
    r, c = {"spruce": (0, 0), "pine": (0, 1), "birch": (1, 0)}[name]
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


def page_index():
    p, r = Layer(), Layer()
    heading(p, 540, 205, "Cây quanh nhà", 70)
    draw(p, 128, 330, branch("birch", 400, 14))
    y = note(p, 520, 400, 440, "Ưa nắng. Thân trắng, trong đêm vẫn nhìn ra.", 60)
    draw(p, 150, 850, solid("seed", 400, -13))
    note(p, 520, 910, 440, "Ưa nắng, thích ở gần nhà, ven lối đi. Rễ sâu hơn vẻ ngoài.", 60)
    draw(p, 1190, 150, solid("spruce_cone", 430, 8))
    note(p, 1460, 235, 470, "Ưa bóng, đất mát. Quả treo chúc xuống. Cành thấp quét sát đất.", 60)
    draw(p, 1135, 680, solid("pine_cone", 330, -6))
    note(p, 1460, 740, 470, "Chịu khô, chịu gió. Chiều xuống, nửa thân trên đỏ như than.", 60)
    for x, yy in ((520, 640), (520, 1190), (1460, 560), (1460, 1040)):  # cho trong de ghi ten, game tu dien
        stroke(p, [(x, yy), (x + 400, yy + 2)], INK, 2, .6, True)
    note(r, 1150, 1235, 800, "Còn một loài nữa. Chưa thấy ban ngày.", 62, RED)
    return p, r


def page_dandelion():
    p, r = Layer(), Layer()
    x, y, w, h = draw(p, 100, 205, solid("dandelion", 1000))
    label(p, "cầu hạt", (720, 250), (x + w * .60, y + h * .055))
    label(p, "hoa khép, đang kết hạt", (118, 275), (x + w * .36, y + h * .20))
    label(p, "lá răng cưa", (770, 560), (x + w * .83, y + h * .475))
    label(p, "rễ cọc", (720, 1070), (x + w * .575, y + h * .82))
    stroke(p, [(130, y + h * .645), (360, y + h * .655), (430, y + h * .648)], INK, 2, .5)
    stroke(p, [(650, y + h * .648), (800, y + h * .655), (950, y + h * .647)], INK, 2, .5)
    heading(p, 1505, 205, "Bồ công anh")
    ink_text(p, 1310, 315, "Taraxacum officinale", 52, INK, .75)
    y = note(p, 1120, 410, 820, "I. Nơi mọc: chỗ nhiều nắng, đất gần nhà, ven lối đi. Đất nén chặt vẫn sống.", 60, indent=44)
    y = note(p, 1120, y + 16, 820, "II. Hoa mở buổi sáng, khép khi trời tối. Mỗi bông là cả trăm hoa nhỏ.", 60, indent=44)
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
    note(p, 1120, 410, 820, "I. Nơi mọc: chịu bóng, ưa đất mát và ẩm. Dưới tán, ban ngày vẫn tối, rêu lên dày.", 60, indent=44)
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
    label(p, "nụ hồng", (690, 400), (x + w * .955, y + h * .145))
    label(p, "nở ra thì xanh", (690, 250), (x + w * .88, y + h * .045))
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


def main():
    os.makedirs(OUT, exist_ok=True)
    paper().save(os.path.join(OUT, "N_spread.png"))
    pages = {"index": page_index, "dandelion": page_dandelion, "birch": page_birch, "spruce": page_spruce, "pine": page_pine,
             "ring": lambda: page_ring(False), "linnea": lambda: page_ring(True), "forget": page_forget_me_not}
    for name, build in pages.items():
        ink, red = build()
        ink.image().save(os.path.join(OUT, "N_%s.png" % name))
        red.image().save(os.path.join(OUT, "N_%s_red.png" % name))
    print("LUCENT_NOTEBOOK_OK", OUT)


if __name__ == "__main__":
    main()
