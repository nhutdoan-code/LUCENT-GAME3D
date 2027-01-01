"""Go that: dung mot than cay ao (tuy, vong nam, go som go muon, loi, giac, mat go moc tu canh) roi xe van qua do.
Chay: python3 build_wood.py -- <thu muc anh>. Moi tam anh phu 0,62 m ngang x 1,70 m doc, lap lai duoc.
  T_Pine    thong do (Pinus sylvestris): giac vang kem, loi hong nau, go muon nau do dam, mat go nau do
  T_Spruce  van sam (Picea abies): trang vang, vong hep, mat nho
  T_Birch   bach duong (Betula): kem hong, vong mo, lo mach li ti, dom tuy nau
Ba anh tren la mau that, dinh model de xam 128. T_WoodOld, T_Log, T_EndGrain la go ngoai troi, chuan hoa ve xam 128 de nhan mau dinh model."""
import math, os, sys
import numpy as np
import cv2

W, L, N = .62, 1.70, 2048
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/tex"


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise(su, sv, seed, n=N):
    """Nhieu lap lai, muot o co su x sv diem anh, lech chuan 1."""
    f = np.fft.rfft2(np.random.default_rng(seed).normal(size=(n, n)))
    ky, kx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]
    a = np.fft.irfft2(f * np.exp(-2 * math.pi ** 2 * ((kx * su) ** 2 + (ky * sv) ** 2)), (n, n)); return a / a.std()


def ringlut(seed, width, spread, juvenile):
    r = np.random.default_rng(seed); k = 260
    w = width * np.exp(r.normal(0, spread, k)) * (1 + juvenile * np.exp(-np.arange(k) / 9)); w = np.convolve(np.pad(w, 1, mode="edge"), [.25, .5, .25], "valid")
    return np.r_[0, np.cumsum(w)], np.clip(r.normal(1, .22, k + 1), .5, 1.5)


def tree(x, y, z, sp, seed, twigs=0, wide=9.0):
    """Mau va do cao tai cac diem (x ngang, y doc than, z xa tuy). Tra ve ti le go muon, loi, mat go, vien mat go."""
    r = np.random.default_rng(seed + twigs)
    lut, late_k = ringlut(seed + 1, sp["ring"], sp["spread"], sp["juvenile"])
    R = np.hypot(x, z); a = np.arctan2(x, z)
    R = R * (1 + .035 * np.cos(a * 2 + 1) + .018 * np.cos(a * 3 + 2))
    knot, rim, inner = np.zeros_like(R), np.zeros_like(R), np.full(R.shape, .5)
    step = L / max(1, round(L / sp["whorl"])); n = round(L / step)
    for w in range(n):
        y0 = (w + r.uniform(-.18, .18)) * step
        for b in range(sp["branches"]):
            th = 2 * math.pi * (b + r.uniform(-.35, .35)) / sp["branches"] + w * 1.3; big = sp["knot"] * r.uniform(.45, 1.25); reach = r.uniform(.07, .20); up = r.uniform(.12, .40)
            if math.cos(th) < .1 or abs(math.tan(th)) * np.abs(z).mean() > wide:       # canh se bi cat ngang o cho giap hai van thi bo
                continue
            d_ = np.array([math.sin(th), up, math.cos(th)]); d_ /= np.linalg.norm(d_)
            yy = (y - y0 + L / 2) % L - L / 2
            t = x * d_[0] + yy * d_[1] + z * d_[2]
            d = np.sqrt(np.maximum(x * x + yy * yy + z * z - t * t, 0)); rk = big * np.clip(t / .08, .05, 1.3) ** .6
            q = d / rk; live = t < reach
            R = R - 1.35 * rk * np.exp(-(d / (1.75 * rk)) ** 2) * smooth(0, .02, t) * (1 - smooth(reach, reach + .05, t))
            k = (1 - smooth(.88, 1.04, q)) * live
            inner = np.where(k > knot, (q * rk / .0013) % 1 * .5 + .35 * q, inner)
            knot = np.maximum(knot, k); dead = 1.0 if t.min() < reach * .5 and r.random() < sp["dead"] else .35
            rim = np.maximum(rim, np.exp(-((q - 1.0) / .10) ** 2) * live * dead)
    i = np.clip(np.searchsorted(lut, np.maximum(R, 0).ravel()) - 1, 0, len(lut) - 2).reshape(R.shape)
    f = (R - lut[i]) / (lut[i + 1] - lut[i])
    late = smooth(sp["start"], .90, f) * (1 - smooth(.965, 1.0, f)) * late_k[i]
    return late, 1 - smooth(sp["heart"] - .006, sp["heart"] + .006, R + .004 * np.sin(a * 5)), knot, rim, inner


PINE = dict(ring=.0030, spread=.30, juvenile=.9, whorl=.42, branches=5, knot=.0125, dead=.45, start=.42, heart=.085)
SPRUCE = dict(ring=.0021, spread=.26, juvenile=.8, whorl=.34, branches=6, knot=.0070, dead=.6, start=.55, heart=-1)
BIRCH = dict(ring=.0026, spread=.35, juvenile=.4, whorl=.85, branches=2, knot=.0070, dead=.3, start=.80, heart=-1)


def slab(sp, seed, depth=(.045, .078), wander=.020, warp=1.0):
    """Van xe suot: hai lan cat qua hai than cay, moi lan nua be ngang tam anh. Van hinh chop nui o giua, van soc o hai ben."""
    v, u = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing="ij")
    X = u * W + warp * (.0026 * noise(130, 260, seed + 20) + .0007 * noise(26, 110, seed + 21)); y = v * L
    X = X % W; half = X >= W / 2; r = np.random.default_rng(seed + 5); out = None
    for k in (0, 1):
        m = half == bool(k); p = r.uniform(0, 6.28, 6)
        z = depth[k] + wander * (np.sin(2 * math.pi * v + p[0]) + .38 * np.sin(4 * math.pi * v + p[1]) + .16 * np.sin(6 * math.pi * v + p[2]))
        x = X - W * (.25 + .5 * k) + .010 * np.sin(2 * math.pi * v + p[3])
        got = tree(x[m], y[m], z[m], sp, seed + 7 * k, 0, .105)
        if out is None:
            out = [np.zeros((N, N)) for _ in got]
        for o, g in zip(out, got):
            o[m] = g
    return out


def paint(late, heart, knot, rim, inner, c, seed, fibre=.05, stain=.03):
    a = lambda k: np.array(c[k], float) / 255
    base = a("sap") * (1 - heart[..., None]) + a("heart") * heart[..., None]
    dark = a("late") * (1 - heart[..., None]) + a("late_heart") * heart[..., None]
    rgb = base + (dark - base) * np.clip(late * c["contrast"], 0, 1)[..., None]
    fib = noise(1.1, 60, seed + 31) * .65 + noise(3.0, 150, seed + 32) * .5
    rgb = rgb * (1 + fibre * fib[..., None] + stain * noise(90, 200, seed + 33)[..., None])
    kn = a("knot") * (1 - inner[..., None]) + a("knot2") * inner[..., None]
    rgb = rgb * (1 - knot[..., None]) + kn * knot[..., None]
    return rgb * (1 - rim[..., None] * (1 - np.array([.34, .26, .22]))), fib


def cracks(seed, count, wide):
    """Vet nut kho doc tho, hep dan ve hai dau."""
    v, u = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing="ij"); r = np.random.default_rng(seed); c = np.zeros((N, N))
    w = .0045 * noise(400, 60, seed + 1) + .0015 * noise(300, 14, seed + 2)
    for _ in range(count):
        cu, cv, h = r.random(), r.random(), r.uniform(.03, .20); al = np.abs((v - cv + .5) % 1 - .5) / h; ac = np.abs((u + w - cu + .5) % 1 - .5)
        ww = r.uniform(.4, 1) * wide / W * np.sqrt(np.clip(1 - al, 0, 1)); c = np.maximum(c, (1 - smooth(.3, 1, ac / np.maximum(ww, 1e-7))) * (al < 1))
    return c


def save(name, rgb, height, relief, grey=False, size=(N, N)):
    if grey:                      # chuan hoa: trung binh tuyen tinh dung bang xam 128 cua anh cu
        for _ in range(6):
            rgb = np.clip(rgb * .5 / rgb.reshape(-1, 3).mean(0), 0, 1)
    h, w = rgb.shape[:2]
    # do cao tinh bang met -> phap tuyen, dung ti le doc ngang that
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * relief / (2 * W / w); dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * relief / (2 * L / h)
    n = np.stack([-dx, dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for nm, im in ((name, rgb), (name + "_N", n * .5 + .5)):
        im = cv2.resize(im.astype("f4"), size, interpolation=cv2.INTER_AREA) if size != (w, h) else im
        cv2.imwrite(os.path.join(OUT, nm + ".png"), (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype("u1"), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("LUCENT", name, size, "tb", (rgb.reshape(-1, 3).mean(0) * 255).round())


C_PINE = dict(sap=(214, 176, 122), heart=(190, 142, 88), late=(168, 110, 58), late_heart=(134, 82, 44), knot=(104, 56, 30), knot2=(146, 84, 44), contrast=.88)
C_SPRUCE = dict(sap=(222, 198, 156), heart=(222, 198, 156), late=(184, 142, 90), late_heart=(184, 142, 90), knot=(116, 74, 44), knot2=(152, 104, 64), contrast=.80)
C_BIRCH = dict(sap=(216, 184, 146), heart=(216, 184, 146), late=(192, 152, 112), late_heart=(192, 152, 112), knot=(120, 78, 54), knot2=(158, 112, 78), contrast=.42)
C_OLD = dict(sap=(168, 150, 126), heart=(154, 128, 102), late=(106, 82, 60), late_heart=(92, 66, 48), knot=(66, 46, 34), knot2=(98, 70, 50), contrast=.95)
C_LOG = dict(sap=(206, 170, 122), heart=(206, 170, 122), late=(156, 108, 66), late_heart=(156, 108, 66), knot=(84, 50, 32), knot2=(128, 82, 50), contrast=.52)


def main():
    g = slab(PINE, 11); rgb, fib = paint(*g, C_PINE, 11); save("T_Pine", rgb, .00007 * g[0] + .00002 * fib + .00008 * g[2], 1)
    g = slab(SPRUCE, 23, (.050, .085), .015); rgb, fib = paint(*g, C_SPRUCE, 23); save("T_Spruce", rgb, .00005 * g[0] + .00002 * fib + .00005 * g[2], 1)
    g = slab(BIRCH, 37, (.055, .080), .016); rgb, fib = paint(*g, C_BIRCH, 37, .030, .035)
    pore = np.clip(noise(.8, 7, 71) - 1.9, 0, 1); rgb = rgb * (1 - .30 * pore)[..., None]                       # lo mach: vet ngan 1-3 mm
    fleck = smooth(3.0, 3.6, noise(2.2, 12, 72)); rgb = rgb * (1 - fleck[..., None] * np.array([.38, .48, .55]))  # dom tuy
    curl = noise(60, 9, 73) * smooth(-.3, 1.2, noise(150, 170, 74)); rgb = rgb * (1 + .030 * curl)[..., None]       # song tho anh len ngang
    save("T_Birch", rgb, -.00006 * pore + .00001 * fib, 1)
    # Go ngoai troi: thong do da bac mau. Go som mon di truoc nen go muon noi thanh gan
    g = slab(PINE, 52, (.040, .066), .024); rgb, fib = paint(*g, C_OLD, 52, .085, .08); c = cracks(5, 24, .0016)
    grey = np.clip(.5 + .30 * noise(120, 240, 53), 0, 1)[..., None]; lum = rgb.mean(-1, keepdims=True)
    rgb = rgb * (1 - .55 * grey) + lum * np.array([1.02, 1.0, .97]) * .55 * grey
    save("T_WoodOld", rgb * (1 - .80 * c[..., None]), .00030 * g[0] + .00008 * fib - .0012 * c + .00025 * g[2], 1, True)
    # Than go da boc vo, deo nhe: mat cat luon sat mat ngoai than cay nen vong nam hien thanh nhung manh dai nhu ban do
    v, u = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing="ij"); R0 = W / (2 * math.pi)
    a = u * 2 * math.pi; r = R0 + .0036 * noise(70, 230, 90) + .0014 * noise(24, 90, 91)
    one = [tree(np.where(k, 1, 1) * r * np.sin(((a + k * math.pi / 2 * 1 + math.pi) % (2 * math.pi)) - math.pi), v * L, r * np.cos(((a + k * math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi), dict(SPRUCE, ring=.0026, knot=.0085, whorl=.55, branches=5), 95, k * 50) for k in (0, 2)]
    m = np.cos(a) >= 0; g = [np.where(m, p, q) for p, q in zip(*one)]
    rgb, fib = paint(*g, C_LOG, 96, .06, .06); c = cracks(8, 13, .0020)
    save("T_Log", rgb * (1 - .78 * c[..., None]), .00018 * g[0] + .00008 * fib - .0015 * c + .0005 * g[2], 1, True)
    # Dau khuc go: tuy lech tam, vong nam that, loi sam, vet nut toa tu tuy
    n = 1024; y, x = np.meshgrid((np.arange(n) + .5) / n - .5, (np.arange(n) + .5) / n - .5, indexing="ij"); x, y = x - .035, y + .022
    S = .26; th = np.arctan2(y, x); q = np.hypot(x, y) * S * (1 + .05 * np.cos(th * 2 + 1) + .025 * np.cos(th * 3 + 2) + .010 * np.cos(th * 7)) + .0006 * noise(40, 40, 97, n)
    lut, lk = ringlut(98, .0027, .34, .9); i = np.clip(np.searchsorted(lut, q.ravel()) - 1, 0, 255).reshape(q.shape); f = (q - lut[i]) / (lut[i + 1] - lut[i])
    late = smooth(.45, .92, f) * (1 - smooth(.95, 1, f)) * lk[i]; heart = 1 - smooth(.062, .068, q + .002 * np.sin(th * 6))
    ck = np.zeros_like(q); rr = np.random.default_rng(99)
    for k in range(9):
        t0 = rr.uniform(-3.1, 3.1); far = rr.uniform(.05, .13) if k else .14; d = np.abs((th - t0 - .10 * np.sin(q * 60 + k) + math.pi) % (2 * math.pi) - math.pi) * q
        ck = np.maximum(ck, (1 - smooth(0, .0004 + .010 * np.clip(q - .01, 0, 1), d)) * smooth(.004, .02, q) * (1 - smooth(far * .8, far, q)))
    c = dict(C_OLD, sap=(186, 160, 124), heart=(160, 118, 82), late=(120, 84, 54), late_heart=(100, 62, 40))
    b = np.array(c["sap"]) * (1 - heart[..., None]) + np.array(c["heart"]) * heart[..., None]; dk = np.array(c["late"]) * (1 - heart[..., None]) + np.array(c["late_heart"]) * heart[..., None]
    ray = noise(1.2, 1.2, 100, n); rgb = (b + (dk - b) * np.clip(late * .85, 0, 1)[..., None]) / 255 * (1 + .05 * ray[..., None]) * (1 - .8 * ck[..., None]); rgb *= (1 - .45 * np.exp(-(q / .0022) ** 2))[..., None]
    save("T_EndGrain", rgb, (.00012 * late - .0016 * ck) * 2, 1, True, (n, n))


if __name__ == "__main__":
    main()
