"""调色：线性 EXR → 成片观感。镜头光晕、柔和高光、轻微颗粒和暗角；中间调基本不动，方便对着原片量数。"""
import numpy as np

P = dict(exposure=1.04, glow=.075, halo=.018, grain=.0045, vignette=.20, contrast=1.17, sat=1.05, lift=.0006)
LUM = np.array([.2126, .7152, .0722], np.float32)


def blur(a, s):
    """频域高斯模糊，四周镜像"""
    p = int(min(max(a.shape[:2]) // 4, s * 3)) + 1
    q = np.pad(a, ((p, p), (p, p), (0, 0)), mode='reflect' if p < min(a.shape[:2]) else 'edge')
    fy, fx = np.fft.fftfreq(q.shape[0])[:, None], np.fft.rfftfreq(q.shape[1])[None]
    g = np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy))[..., None]
    return np.fft.irfft2(np.fft.rfft2(q, axes=(0, 1)) * g, s=q.shape[:2], axes=(0, 1))[p:-p, p:-p].astype(np.float32)


def curve(x):
    """0.55 以下保持线性，往上柔和收口"""
    k = .55
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))))


def look(a, seed=0, **kw):
    p = {**P, **kw}
    h, w = a.shape[:2]
    a = np.nan_to_num(np.clip(a, 0, 400)) * p['exposure']
    src = np.minimum(a, 24)
    hot = src * np.clip((src.max(-1, keepdims=True) - .9) / 1.5, 0, 1)
    k = w / 1920
    a = a * (1 - p['halo']) + blur(src, 26 * k) * p['halo']
    a += p['glow'] * (blur(hot, 2.2 * k) * .9 + blur(hot, 9 * k) * 1.1 + blur(hot, 34 * k) * 1.4 + blur(hot, 110 * k) * 1.2)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((x / w - .5) ** 2 * 1.2 + (y / h - .5) ** 2) * 2
    a *= (1 - p['vignette'] * r2 ** 1.2)[..., None]
    l = a @ LUM
    a = l[..., None] + (a - l[..., None]) * p['sat']
    a = np.clip(a, 0, None)
    a = .18 * (a / .18) ** p['contrast'] + p['lift']
    a = curve(a)
    s = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, None) ** (1 / 2.4) - .055)
    g = np.random.default_rng(seed).normal(size=(h, w)).astype(np.float32)
    g = (blur(g[..., None], .6)[..., 0]) * 2.2
    s += (g * p['grain'] * (1.15 - s @ LUM))[..., None]
    return np.clip(s, 0, 1)


def load(path):
    import bpy
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    q = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(q)
    bpy.data.images.remove(im)
    return q.reshape(h, w, 4)[::-1, :, :3].copy()


def save(s, path, q=95):
    import bpy
    h, w = s.shape[:2]
    im = bpy.data.images.new('o', w, h)
    im.pixels.foreach_set(np.dstack([s, np.ones((h, w), np.float32)])[::-1].astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'JPEG' if path.endswith('jpg') else 'PNG'
    im.save(quality=q)
    bpy.data.images.remove(im)


def file(exr, out, **kw):
    save(look(load(exr), **kw), out)
