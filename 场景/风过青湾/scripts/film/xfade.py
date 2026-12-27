# 四季同路：同一机位的四季，从主角脚下一圈荡开换季，写成 hi/sx_帧号.jpg。blender -b --factory-startup -P xfade.py -- 段号 起 止；三段是 0 150 235、1 342 427、2 534 619，其余帧直接用 s04–s07 的原图改名
import sys, os, shutil, numpy as np, bpy
a = sys.argv[sys.argv.index('--') + 1:]; seg, k0, k1 = int(a[0]), int(a[1]), int(a[2]); src = ['s04', 's05', 's06', 's07']; mid = [192, 384, 576]; H = 42; cx = [.545, .49, .455][seg]; cy = .10
bpy.context.scene.render.image_settings.quality = 95
def load(f): im = bpy.data.images.load(os.path.abspath(f)); w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); bpy.data.images.remove(im); return p.reshape(h, w, 4)
W, Hh = 3840, 2160; yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); X = xx / W; Y = yy / W; dx = X - cx; dy = (Y - cy * Hh / W); d = np.sqrt(dx * dx + (dy * 1.45) ** 2); an = np.arctan2(dy, dx)
n = .5 * np.sin(an * 5 + 1.3) + .3 * np.sin(an * 11 + 4 * d * 9) + .28 * np.sin(X * 47 + 2.1 * np.sin(Y * 39)) + .2 * np.sin(Y * 83 + 1.7 * np.sin(X * 61)); d = d + n * .020 * np.minimum(1, d * 5)
R = 1.02; out = bpy.data.images.new('o', W, Hh)
for k in range(k0, k1):
    u = (k - (mid[seg] - H)) / (2 * H); e = u * u * (3 - 2 * u); r = -.06 + (R + .12) * (e * .75 + u * .25); w = .05 + .05 * u; m = np.clip((r - d) / w + .5, 0, 1); m = m * m * (3 - 2 * m); A = load(f'hi/{src[seg]}_{k:04d}.jpg'); B = load(f'hi/{src[seg + 1]}_{k:04d}.jpg'); rim = np.exp(-((r - d) / (w * .8)) ** 2) * .10 * np.sin(np.pi * min(1, max(0, u)))
    C = A + (B - A) * m[..., None]; C[..., :3] = np.minimum(1, C[..., :3] + (1 - C[..., :3]) * rim[..., None] * np.array([1, .96, .86], np.float32)); C[..., 3] = 1; out.pixels.foreach_set(C.ravel()); out.file_format = 'JPEG'; out.filepath_raw = os.path.abspath(f'hi/sx_{k:04d}.jpg'); out.save()
