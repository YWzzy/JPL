"""量画面色：对一张图的若干矩形区域做聚类，输出每类的十六进制 sRGB、L* 和占比（由暗到亮）。
用于核对 M2 方案里的明度闸门，也可用来给参考原图取色。系统 Python 没有 PIL，所以借 Blender 读图：
  Blender -b --factory-startup --python scripts/probes/sample_palette.py -- <图片路径> <名称:x0,y0,x1,y1[:k]> ...
坐标是左上为原点的归一化值；k 是聚类数，默认 5。
"""
import sys

import bpy
import numpy as np


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3]          # 翻成左上原点；8 位图的像素值就是 sRGB 编码值


def hexc(c):
    return "#%02X%02X%02X" % tuple(int(round(float(v) * 255)) for v in c)


def lstar(c):
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = float(0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2])
    return 116.0 * y ** (1.0 / 3.0) - 16.0 if y > 0.008856 else 903.3 * y


def kmeans(px, k, rounds=25):
    rng = np.random.default_rng(1)
    c = px[rng.choice(len(px), k, replace=False)].copy()
    for _ in range(rounds):
        lab = ((px[:, None, :] - c[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any():
                c[j] = np.median(px[lab == j], 0)
    return c, np.bincount(lab, minlength=k) / len(px)


def region(img, name, x0, y0, x1, y1, k=5):
    h, w, _ = img.shape
    px = img[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3)
    if len(px) > 20000:
        px = px[np.random.default_rng(0).choice(len(px), 20000, replace=False)]
    c, share = kmeans(px, k)
    order = np.argsort([lstar(x) for x in c])
    print("%-16s" % name, "  ".join("%s L%02.0f %2.0f%%" % (hexc(c[i]), lstar(c[i]), share[i] * 100) for i in order))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    image = load(argv[0])
    print(argv[0], "%dx%d" % (image.shape[1], image.shape[0]))
    for spec in argv[1:]:
        parts = spec.split(":")
        box = [float(v) for v in parts[1].split(",")]
        region(image, parts[0], *box, k=int(parts[2]) if len(parts) > 2 else 5)
