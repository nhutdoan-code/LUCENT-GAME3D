"""Anh mat dat that: dung tham co ngan, dat, soi bang hinh khoi roi chup thang tu tren xuong, lap lai duoc.
python3 build_ground_textures.py -- THU_MUC_RA [turf] [path] [soil]
Kem anh do loi lom (_N). Khong dung anh cua ai."""
import math
import os
import sys

import bpy
import cv2
import numpy as np
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT, ONLY = ARGS[0], ARGS[1:] or ["turf", "path", "soil"]
N = 2048


def tile_noise(n, f, seed, octaves=4):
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


class Mesh:
    def __init__(self):
        self.P, self.C, self.F, self.n = [], [], [], 0

    def add(self, p, c, f):
        p = np.asarray(p, np.float32).reshape(-1, 3)
        self.P.append(p)
        self.C.append(np.broadcast_to(np.asarray(c, np.float32), p.shape))
        self.F.append(np.asarray(f, np.int32) + self.n)
        self.n += len(p)

    def link(self, name, material):
        P, C, F = np.concatenate(self.P), np.concatenate(self.C), np.concatenate(self.F)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1]))
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.update(calc_edges=True)
        ca = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1) ** 2.2, np.ones((len(C), 1))], 1).astype("f4").ravel())
        me.materials.append(material)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def wrapped(x, y, size, margin):
    """Vi tri ban goc va cac ban sao qua mep, de anh lap lai duoc."""
    for ox in (-size, 0, size):
        for oy in (-size, 0, size):
            if -margin < x + ox < size + margin and -margin < y + oy < size + margin:
                yield x + ox, y + oy


def floor(m, size, rough, seed, tones):
    """Mat dat sần. tones: hai mau dat."""
    k = 700
    h = tile_noise(k, 5, seed, 7) * rough + tile_noise(k, 90, seed + 1, 3) * rough * 0.35
    q = np.arange(-20, k + 21)
    X, Y = np.meshgrid(q / k * size, q / k * size, indexing="ij")
    H = h[np.ix_(q % k, q % k)]
    t = (tile_noise(k, 7, seed + 2, 6) * 0.6 + tile_noise(k, 160, seed + 3, 2) * 0.4)[np.ix_(q % k, q % k)][..., None]
    col = np.array(tones[0]) * (1 - t) + np.array(tones[1]) * t
    n = len(q)
    i = np.arange(n * n).reshape(n, n)
    m.add(np.stack([X, Y, H], -1), col.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))
    return lambda x, y: h[int(x / size * k) % k, int(y / size * k) % k]


def blade(m, x, y, z, yaw, length, width, up, curl, color, tip, seg=4):
    s = np.linspace(0, 1, seg + 1)
    ang = up - curl * s
    step = length / seg
    r = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * step)])
    h = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * step)])
    w = width * 0.5 * np.clip(1.05 - s ** 2.2, 0.03, 1)
    d, n = (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))
    L = np.stack([x + d[0] * r + n[0] * w, y + d[1] * r + n[1] * w, np.maximum(z + h, z + 0.0008)], -1)
    R = np.stack([x + d[0] * r - n[0] * w, y + d[1] * r - n[1] * w, np.maximum(z + h, z + 0.0008)], -1)
    M_ = (L + R) / 2 - np.array([0, 0, 1]) * (w * 0.35)[:, None]
    p = np.stack([L, M_, R], 1).reshape(-1, 3)
    k = s[:, None]
    c = np.asarray(color) * (0.62 + 0.38 * np.minimum(1, k * 2.5)) * (1 - k ** 3) + np.asarray(tip) * k ** 3
    f = []
    for j in range(seg):
        a = 3 * j
        f += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    m.add(p, np.repeat(c, 3, 0), f)


def clover(m, rng, x, y, z, size, tone):
    a0 = rng.uniform(0, 6.28)
    for j in range(3):
        a = a0 + j * 2.0944
        d, n = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 5), indexing="ij")
        w = np.sin(math.pi * np.clip(0.12 + 0.76 * u, 0, 1)) ** 0.8 * 0.46
        p = np.array([x, y, z]) + (d * u[..., None] + n * (v * w)[..., None]) * size
        p[..., 2] += size * (0.12 * u + 0.16 * np.abs(v) * w)
        band = np.exp(-((u - 0.55 - 0.1 * np.abs(v)) / 0.09) ** 2)[..., None] * 0.32
        c = np.asarray(tone) * (0.85 + 0.2 * u[..., None]) * (1 - band) + np.array([0.66, 0.74, 0.55]) * band
        i = np.arange(30).reshape(6, 5)
        m.add(p, c.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))


def pebble(m, rng, x, y, z, r, tone):
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 13), np.linspace(0.02, math.pi - 0.02, 8), indexing="ij")
    k = 1 + 0.10 * np.sin(u * 2 + rng.uniform(0, 6)) * np.sin(v) + 0.07 * np.sin(u * 3 + v * 2 + rng.uniform(0, 6))
    p = np.stack([np.cos(u) * np.sin(v) * rng.uniform(0.7, 1), np.sin(u) * np.sin(v), np.cos(v) * rng.uniform(0.45, 0.75)], -1) * (r * k)[..., None]
    a = rng.uniform(0, 6.28)
    p = np.stack([p[..., 0] * math.cos(a) - p[..., 1] * math.sin(a), p[..., 0] * math.sin(a) + p[..., 1] * math.cos(a), p[..., 2]], -1) + np.array([x, y, z])
    i = np.arange(13 * 8).reshape(13, 8)
    grain = rng.uniform(0.9, 1.1, (13, 8, 1))
    m.add(p, (np.asarray(tone) * grain).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))


def turf(m, size):
    rng = np.random.default_rng(8)
    at = floor(m, size, 0.010, 3, ((0.20, 0.145, 0.10), (0.36, 0.27, 0.185)))
    patch, damp = tile_noise(512, 5, 20, 4), tile_noise(512, 9, 21, 3)
    look = lambda f, x, y: float(f[int(x / size * 512) % 512, int(y / size * 512) % 512])
    # Co chet, rom kho nam bet
    for _ in range(15000):
        x, y = rng.uniform(0, size, 2)
        yaw, l, w = rng.uniform(0, 6.28), rng.uniform(0.018, 0.055), rng.uniform(0.0010, 0.0024)
        c = np.array([[0.62, 0.52, 0.34], [0.50, 0.40, 0.25], [0.70, 0.62, 0.44], [0.40, 0.31, 0.20]][rng.integers(4)]) * rng.uniform(0.75, 1.1)
        for a, b in wrapped(x, y, size, 0.06):
            blade(m, a, b, at(x, y) + rng.uniform(0.001, 0.006), yaw, l, w, rng.uniform(-0.05, 0.16), rng.uniform(-0.1, 0.3), c, c * 0.9, 2)
    # Bui co: moi bui nhieu la toa ra tu mot goc
    for _ in range(6400):
        x, y = rng.uniform(0, size, 2)
        k = look(patch, x, y)
        if rng.random() > 0.22 + 1.35 * (k - 0.25):
            continue
        hue = look(damp, x, y)
        base = np.array([0.285, 0.375, 0.135]) * (1 - hue) + np.array([0.385, 0.415, 0.165]) * hue
        base = base * rng.uniform(0.78, 1.22)
        lean = rng.uniform(0, 6.28)
        for _ in range(rng.integers(6, 15)):
            yaw, l, w = lean + rng.normal(0, 1.5), rng.uniform(0.016, 0.046), rng.uniform(0.0013, 0.0027)
            c = base * rng.uniform(0.82, 1.2)
            tip = c if rng.random() > 0.22 else np.array([0.62, 0.54, 0.32])
            ox, oy = rng.normal(0, 0.0028, 2)
            u, q = rng.uniform(0.35, 1.25), rng.uniform(0.3, 1.5)
            for a, b in wrapped(x, y, size, 0.06):
                blade(m, a + ox, b + oy, at(x, y), yaw, l, w, u, q, c, tip)
    # Vai dam co ba la
    for _ in range(7):
        cx, cy, r = *rng.uniform(0, size, 2), rng.uniform(0.04, 0.10)
        for _ in range(int(r * r * 5200)):
            q, a = r * math.sqrt(rng.random()), rng.uniform(0, 6.28)
            x, y = cx + q * math.cos(a), cy + q * math.sin(a)
            s, z, tone = rng.uniform(0.0055, 0.0105), rng.uniform(0.012, 0.026), np.array([0.29, 0.375, 0.165]) * rng.uniform(0.8, 1.2)
            for e, f in wrapped(x % size, y % size, size, 0.03):
                clover(m, rng, e, f, z, s, tone)
    for _ in range(150):
        x, y, r = *rng.uniform(0, size, 2), rng.uniform(0.002, 0.006)
        for a, b in wrapped(x, y, size, 0.02):
            pebble(m, rng, a, b, at(x, y) + r * 0.3, r, np.array([0.48, 0.45, 0.41]) * rng.uniform(0.7, 1.2))


def path(m, size):
    rng = np.random.default_rng(19)
    at = floor(m, size, 0.007, 13, ((0.33, 0.255, 0.185), (0.55, 0.45, 0.345)))
    for _ in range(6800):
        x, y = rng.uniform(0, size, 2)
        r = 0.0012 + 0.0105 * rng.random() ** 7
        tone = np.array([[0.56, 0.52, 0.47], [0.46, 0.43, 0.40], [0.60, 0.51, 0.41], [0.50, 0.40, 0.33]][rng.integers(4)]) * rng.uniform(0.75, 1.15)
        for a, b in wrapped(x, y, size, 0.02):
            pebble(m, rng, a, b, at(x, y) + r * rng.uniform(-0.25, 0.3), r, tone)
    for _ in range(1300):
        x, y = rng.uniform(0, size, 2)
        yaw, l, c = rng.uniform(0, 6.28), rng.uniform(0.010, 0.040), np.array([0.56, 0.45, 0.29]) * rng.uniform(0.6, 1.1)
        for a, b in wrapped(x, y, size, 0.05):
            blade(m, a, b, at(x, y) + 0.0025, yaw, l, rng.uniform(0.0008, 0.0018), 0.04, 0.05, c, c, 2)


def crumb(m, rng, x, y, z, r, tone):
    """Vien dat vo: be mat lon nhon, khong tron nhan nhu soi."""
    k = (6, 5) if r < 0.0022 else (11, 8)
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, k[0] + 1), np.linspace(0.05, math.pi - 0.05, k[1]), indexing="ij")
    d = rng.uniform(0.70, 1.22, u.shape)
    d[-1] = d[0]
    d[:, 0], d[:, -1] = d[0, 0], d[0, -1]
    p = np.stack([np.cos(u) * np.sin(v) * rng.uniform(0.7, 1), np.sin(u) * np.sin(v), np.cos(v) * rng.uniform(0.6, 0.9)], -1) * (r * d)[..., None]
    a = rng.uniform(0, 6.28)
    p = np.stack([p[..., 0] * math.cos(a) - p[..., 1] * math.sin(a), p[..., 0] * math.sin(a) + p[..., 1] * math.cos(a), p[..., 2]], -1) + np.array([x, y, z])
    i = np.arange((k[0] + 1) * k[1]).reshape(k[0] + 1, k[1])
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    m.add(p, (np.asarray(tone) * rng.uniform(0.82, 1.15, u.shape + (1,))).reshape(-1, 3), f)


def soil(m, size):
    """Dat vuon da xoi: mun nau den, vien dat vun lan voi it soi rom."""
    rng = np.random.default_rng(29)
    at = floor(m, size, 0.020, 23, ((0.30, 0.225, 0.165), (0.42, 0.32, 0.235)))
    for _ in range(26000):
        x, y = rng.uniform(0, size, 2)
        r = 0.0008 + 0.0085 * rng.random() ** 8
        tone = np.array([[0.39, 0.295, 0.215], [0.31, 0.235, 0.175], [0.45, 0.345, 0.255], [0.35, 0.270, 0.205]][rng.integers(4)]) * rng.uniform(0.8, 1.15)
        for a, b in wrapped(x, y, size, 0.02):
            crumb(m, rng, a, b, at(x, y) + r * rng.uniform(-0.3, 0.4), r, tone)
    for _ in range(14):
        x, y, r = *rng.uniform(0, size, 2), rng.uniform(0.002, 0.005)
        for a, b in wrapped(x, y, size, 0.02):
            pebble(m, rng, a, b, at(x, y) + r * 0.3, r, np.array([0.47, 0.42, 0.36]) * rng.uniform(0.7, 1.0))
    for _ in range(500):
        x, y = rng.uniform(0, size, 2)
        yaw, l, c = rng.uniform(0, 6.28), rng.uniform(0.006, 0.028), np.array([0.52, 0.42, 0.28]) * rng.uniform(0.6, 1.05)
        for a, b in wrapped(x, y, size, 0.05):
            blade(m, a, b, at(x, y) + 0.003, yaw, l, rng.uniform(0.0006, 0.0014), 0.04, 0.05, c, c, 2)


def material(name, normal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N_, L = m.node_tree.nodes, m.node_tree.links
    out = [n for n in N_ if n.type == "OUTPUT_MATERIAL"][0]
    if normal:
        g, k, e = N_.new("ShaderNodeNewGeometry"), N_.new("ShaderNodeVectorMath"), N_.new("ShaderNodeEmission")
        k.operation = "MULTIPLY_ADD"
        k.inputs[1].default_value = k.inputs[2].default_value = (0.5, 0.5, 0.5)
        L.new(g.outputs["Normal"], k.inputs[0]); L.new(k.outputs[0], e.inputs[0]); L.new(e.outputs[0], out.inputs[0])
    else:
        a, d = N_.new("ShaderNodeAttribute"), N_.new("ShaderNodeBsdfDiffuse")
        a.attribute_name = "c"
        L.new(a.outputs[0], d.inputs[0]); L.new(d.outputs[0], out.inputs[0])
    return m


for name, build, size in (("turf", turf, 1.1), ("path", path, 1.0), ("soil", soil, 0.7)):
    if name not in ONLY:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    color, normal = material("color", False), material("normal", True)
    m = Mesh()
    tri = Mesh()
    build(m, size)
    m.link(name, color)
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = size
    co = bpy.data.objects.new("c", cam); co.location = (size / 2, size / 2, 1); S.collection.objects.link(co); S.camera = co
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    S.render.engine = "CYCLES"; S.cycles.max_bounces = 3
    S.render.resolution_x = S.render.resolution_y = N
    for suffix, override, samples in (("", None, 40), ("_N", normal, 10)):
        bpy.context.view_layer.material_override = override
        S.view_settings.view_transform = "Raw" if override else "Standard"
        S.cycles.samples = samples
        S.render.filepath = os.path.join(OUT, "T_%s%s.png" % (name.capitalize(), suffix))
        bpy.ops.render.render(write_still=True)
    f = os.path.join(OUT, "T_%s_N.png" % name.capitalize())
    im = cv2.imread(f).astype(np.float32)[..., ::-1] / 255 * 2 - 1
    im = cv2.GaussianBlur(im, (0, 0), 0.8)
    im[..., 2] = np.maximum(np.abs(im[..., 2]), 0.35)
    im /= np.linalg.norm(im, axis=-1, keepdims=True)
    cv2.imwrite(f, ((im * 0.5 + 0.5)[..., ::-1] * 255 + 0.5).astype(np.uint8))
    if name == "soil":   # dat vuon kho rao: nang do sang trung binh len dung muc, giu tuong phan
        f = os.path.join(OUT, "T_Soil.png")
        im = (cv2.imread(f).astype(np.float32) / 255) ** 2.2
        im *= np.array([.034, .050, .074]) / im.mean((0, 1))
        cv2.imwrite(f, (np.clip(im, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8))
    print("LUCENT_GROUND", name, m.n, flush=True)
