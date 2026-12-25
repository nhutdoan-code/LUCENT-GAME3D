"""Tranh minh hoa va nen giay cho cuon so. Dau vao: anh dung nen trong suot cua cac model trong game.
Dung: python3 build_notebook.py <thu muc anh dung> <thu muc xuat>"""
import math
import os
import sys

import cv2
import numpy as np

W, H = 700, 900
rng = np.random.default_rng(5)


def noise(h, w, cell, octaves=4):
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))).astype(np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        total, amp, cell = total + amp, amp * 0.55, max(1.5, cell / 2)
    return out / total


def illustration(source):
    """Mau nuoc nhat phu tren net chi. Ket qua co nen trong suot de dat len trang giay."""
    im = cv2.imread(source, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    a = im[..., 3]
    rgb = im[..., :3] / np.maximum(a, 1e-3)[..., None] * (a > 0.02)[..., None]
    rgb = np.clip(rgb, 0, 1) ** 0.72
    grey = rgb @ np.array([0.11, 0.59, 0.30], np.float32)

    # Vet mau: lem ra ngoai net mot chut, dam nhat khong deu
    soft = cv2.GaussianBlur(rgb * a[..., None], (0, 0), 3.0) / np.maximum(cv2.GaussianBlur(a, (0, 0), 3.0), 0.02)[..., None]
    level = soft @ np.array([0.11, 0.59, 0.30], np.float32)
    soft = level[..., None] + (soft - level[..., None]) * 0.95
    soft = np.clip(0.36 + soft * 0.72, 0, 1)
    pool = noise(H, W, 60)
    wash = np.clip(cv2.GaussianBlur(a, (0, 0), 2.2) * (0.42 + 0.75 * (pool - 0.25)), 0, 0.72)

    # Net chi: vien ngoai va cho toi, gian doan theo tho giay
    tooth = noise(H, W, 3, 2)
    gx, gy = cv2.Sobel(cv2.GaussianBlur(grey * a, (0, 0), 0.9), cv2.CV_32F, 1, 0), cv2.Sobel(cv2.GaussianBlur(grey * a, (0, 0), 0.9), cv2.CV_32F, 0, 1)
    ax, ay = cv2.Sobel(cv2.GaussianBlur(a, (0, 0), 0.8), cv2.CV_32F, 1, 0), cv2.Sobel(cv2.GaussianBlur(a, (0, 0), 0.8), cv2.CV_32F, 0, 1)
    line = np.clip(np.hypot(gx, gy) * 0.85 - 0.10, 0, 1) * 0.7 + np.clip(np.hypot(ax, ay) * 0.5, 0, 1) * 0.75
    hatch = np.sin((np.mgrid[0:H, 0:W][0] + np.mgrid[0:H, 0:W][1] * 0.8) * 1.15) * 0.5 + 0.5
    line += np.clip(0.42 - grey, 0, 1) * a * hatch * 0.9
    line = np.clip(line, 0, 1) * np.clip(0.35 + 1.25 * tooth, 0, 1)
    pencil = np.array([52, 56, 62], np.float32) / 255

    alpha = 1 - (1 - wash) * (1 - line)
    color = (soft * (wash * (1 - line))[..., None] + pencil * line[..., None]) / np.maximum(alpha, 1e-3)[..., None]
    return np.dstack([color, alpha])


def unfinished_ring():
    """Trang khong ten: mot vong nhung cham nho, ve do. Khong giai thich gi them."""
    alpha = np.zeros((H, W), np.float32)
    cx, cy, r = W / 2, H / 2 - 10, 205
    for pas in range(3):
        pts = []
        for t in np.linspace(-0.35, 4.75 + 0.12 * pas, 220):
            q = r + 5 * math.sin(3 * t + pas) + rng.normal(0, 0.6) + pas * 2 - 2
            pts.append((cx + math.cos(t) * q, cy + math.sin(t) * q * 0.94))
        layer = np.zeros((H, W), np.uint8)
        cv2.polylines(layer, [np.round(np.array(pts) * 16).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4)
        alpha = np.maximum(alpha, layer.astype(np.float32) / 255 * (0.42 - 0.08 * pas))
    layer = np.zeros((H, W), np.uint8)
    for k in range(27):  # tung cap cham rui dau xuong
        t = -0.35 + 5.05 * (k + rng.uniform(-0.2, 0.2)) / 27
        x, y = cx + math.cos(t) * r, cy + math.sin(t) * r * 0.94
        up = rng.uniform(20, 34)
        cv2.line(layer, (int(x * 16), int(y * 16)), (int(x * 16), int((y - up) * 16)), 170, 1, cv2.LINE_AA, 4)
        for s in (-1, 1):
            tip = (x + s * rng.uniform(8, 12), y - up + rng.uniform(5, 9))
            cv2.line(layer, (int(x * 16), int((y - up) * 16)), (int(tip[0] * 16), int(tip[1] * 16)), 180, 1, cv2.LINE_AA, 4)
            cv2.circle(layer, (int(tip[0] * 16), int(tip[1] * 16)), int(rng.uniform(2.4, 3.8) * 16), 210, -1, cv2.LINE_AA, 4)
    alpha = np.maximum(alpha, layer.astype(np.float32) / 255 * 0.72)
    alpha *= np.clip(0.4 + 1.2 * noise(H, W, 3, 2), 0, 1)
    return np.dstack([np.full((H, W, 3), (62 / 255, 58 / 255, 58 / 255), np.float32), alpha])


def spread():
    """Hai trang so mo ra: giay nga vang, bong o gay, mep giay chong len nhau, vien bia da."""
    h, w = 1100, 1600
    paper = np.array([188, 217, 233], np.float32) / 255  # BGR
    n = noise(h, w, 260) * 0.10 + noise(h, w, 9, 3) * 0.045
    img = paper * (0.93 + n - 0.07)[..., None]
    fibre = cv2.GaussianBlur((rng.random((h, w)) > 0.9985).astype(np.float32), (0, 0), 1.1, sigmaY=0.6)
    img *= (1 - 0.5 * fibre)[..., None]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.abs(x - w / 2) / (w / 2)
    img *= (1 - 0.42 * np.exp(-d / 0.028) - 0.14 * np.exp(-d / 0.13))[..., None]
    inset = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + (noise(h, w, 40) - 0.5) * 9
    img = img * (0.80 + 0.20 * np.clip((inset - 34) / 90, 0, 1))[..., None] * np.array([0.985, 0.995, 1.0], np.float32)
    for k in range(3):  # mep cac to giay ben duoi
        e = np.abs(inset - (34 - 5 * k))
        img *= (1 - 0.30 * np.exp(-(e / 1.1) ** 2))[..., None]
    leather = np.array([38, 58, 92], np.float32) / 255 * (0.62 + 0.75 * noise(h, w, 14, 4))[..., None]
    k = np.clip((20 - inset) / 2.0, 0, 1)[..., None]
    img = img * (1 - k) + leather * k
    corner = np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)
    rad = 26.0
    cd = np.hypot(np.maximum(rad - corner[0], 0), np.maximum(rad - corner[1], 0))
    return np.dstack([img, np.clip(rad - cd, 0, 1)])


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    save = lambda n, im: cv2.imwrite(os.path.join(out, n + ".png"), np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8))
    for name in ("dandelion", "birch", "spruce", "pine"):
        save("N_" + name, illustration(os.path.join(src, name + ".png")))
    save("N_ring", unfinished_ring())
    save("N_spread", spread())
    print("LUCENT_NOTEBOOK_OK", out)


if __name__ == "__main__":
    main()
