"""短片后期：EXR 调色 → JPG 序列；合成现场声；用 Blender 的视频序列编辑器压 MP4（本机没有 ffmpeg）。
    Blender -b --factory-startup -P cut.py -- grade <EXR 目录> <JPG 目录> [份数 第几份]
    Blender -b --factory-startup -P cut.py -- sound <输出.wav>
    Blender -b --factory-startup -P cut.py -- movie <JPG 目录> <wav> <输出.mp4>
"""
import glob
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import film  # noqa
import grade  # noqa

ORDER = ['s1', 's2', 's3', 's4']
SR = 48000
CUT = {k: round(film.SHOTS[k]['sec'] * film.FPS) for k in ORDER}


def do_grade(src, dst, n=1, k=0):
    os.makedirs(dst, exist_ok=True)
    fs = sorted(glob.glob(os.path.join(src, 's?_????.exr')))
    base = {}
    c = 0
    for s in ORDER:
        base[s] = c
        c += CUT[s]
    for f in fs[k::n]:
        s, i = os.path.basename(f)[:-4].split('_')
        out = os.path.join(dst, f'{base[s] + int(i) + 1:05d}.jpg')
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f):
            continue
        fade = 1.
        t, T = base[s] + int(i), c
        fade = min(1, (t + 1) / 10, (T - t) / 20)                              # 片头片尾淡入淡出
        im = grade.look(grade.load(f) * fade ** 2, seed=t)
        grade.save(im, out, 97)


# ---------- 声音：全部合成，没有采样 ----------
def shaped(n, lo, hi, r, tilt=.5):
    f = np.fft.rfftfreq(n, 1 / SR)
    X = (r.normal(size=len(f)) + 1j * r.normal(size=len(f))) / np.maximum(f, 20) ** tilt
    X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    x = np.fft.irfft(X, n)
    return x / (np.abs(x).max() + 1e-9)


def bell(n, on, off):
    """电子警报音：两只相差几十赫兹的音交替敲"""
    x = np.zeros(n)
    L = int(.60 * SR)
    t = np.arange(L) / SR
    k = 0
    at = on
    while at < off:
        a, b = (712, 748) if k % 2 == 0 else (698, 735)
        h = np.exp(-t * 7.5) * (np.sin(2 * math.pi * a * t) + .8 * np.sin(2 * math.pi * b * t) + .22 * np.sin(2 * math.pi * 2.01 * a * t) * np.exp(-t * 14))
        h *= np.minimum(1, t / .0015)
        i = int(at * SR)
        m = min(L, n - i)
        if m > 0:
            x[i:i + m] += h[:m]
        at += .46
        k += 1
    return x / 2


def do_sound(out):
    r = np.random.default_rng(4)
    total = sum(film.SHOTS[s]['sec'] for s in ORDER)
    N = int(total * SR)
    mix = np.zeros((N, 2))
    t = np.arange(N) / SR
    swell = .55 + .45 * np.sin(2 * math.pi * t / 7.3 + .6) * np.sin(2 * math.pi * t / 11.9 + 2)
    for c in (0, 1):
        mix[:, c] += shaped(N, 90, 1400, r, .55) * swell * .16 + shaped(N, 1500, 7000, r, .1) * np.clip(swell - .5, 0, 1) * .07
    t0 = 0.
    for s in ORDER:
        S = film.SHOTS[s]
        i0, n = int(t0 * SR), int(S['sec'] * SR)
        n = min(n, N - i0)
        q = np.arange(n) / SR
        (cx, cy, cz), _, _ = S['cam'](S['sec'] / 2)
        if S['ring']:
            d = math.hypot(cx + 4.9, cy + 1.9)
            g = .30 / (1 + d / 11)
            b = bell(n, 0., S['sec'])
            mix[i0:i0 + n] += np.stack([b * g * 1.05, b * g * .9], 1)
        if S['train']:
            x = np.array([S['train'](v) for v in q[::480]])
            x = np.interp(q, q[::480], x)
            side = cx                                                       # 镜头横坐标，算左右声像
            near = np.maximum(np.abs(x - side) - 12.7, 0)
            d = np.hypot(near, abs(cy) + 1.)
            g = 1 / (1 + (d / 7.5) ** 1.5)
            rum = shaped(n, 40, 260, r, .9) * .75 + shaped(n, 300, 2400, r, .45) * .28
            motor = sum(np.sin(2 * math.pi * f * q + .4 * np.sin(2 * math.pi * 5.1 * q)) / (k + 1) for k, f in enumerate((168, 337, 505))) * .055
            clack = np.zeros(n)                                             # 每 25 米一道轨缝，三台转向架依次压过
            L = int(.12 * SR)
            e = np.exp(-np.arange(L) / SR * 55) * shaped(L, 120, 1800, r, .3)
            for j in range(-6, 7):
                for off in (-10.32, -8.68, -.82, .82, 8.68, 10.32):
                    tt = (j * 25. + 3 - off - S['train'](0)) / film.V
                    a = int(tt * SR)
                    if 0 <= a < n - L:
                        w = 1 / (1 + (math.hypot(j * 25. + 3 - cx, cy) / 9) ** 1.6)
                        clack[a:a + L] += e * w * .9
            y = (rum + motor) * g * .55 + clack * .5
            pan = np.clip((x - side) / 26, -.8, .8) if s != 's1' else np.zeros(n)
            mix[i0:i0 + n] += np.stack([y * np.sqrt((1 - pan) / 2), y * np.sqrt((1 + pan) / 2)], 1) * 1.3
        if s == 's4':                                                        # 遮断杆升起的电机声
            m = np.sin(2 * math.pi * 96 * q) * .5 + shaped(n, 200, 900, r, .4) * .5
            env = np.clip(q / .3 - 1, 0, 1) * np.clip((3.4 - q) / .3, 0, 1)
            mix[i0:i0 + n] += (m * env * .05)[:, None]
        t0 += S['sec']
    f = np.minimum(1, np.minimum(t / .5, (total - t) / 1.2))[:, None]
    mix *= np.clip(f, 0, 1)
    mix = np.tanh(mix * 1.5) * .82
    w = wave.open(out, 'wb')
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
    w.close()
    print('声音', out, round(total, 2), '秒，峰值', round(float(np.abs(mix).max()), 2))


def do_movie(src, wav, out):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    fs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(src, '?????.jpg')))
    im = bpy.data.images.load(os.path.join(src, fs[0]))
    s.render.resolution_x, s.render.resolution_y = im.size
    s.render.fps = film.FPS
    s.view_settings.view_transform = 'Standard'
    e = s.sequence_editor_create()
    st = e.strips if hasattr(e, 'strips') else e.sequences
    q = st.new_image('v', os.path.join(src, fs[0]), 1, 1)
    for f in fs[1:]:
        q.elements.append(f)
    if os.path.exists(wav):
        st.new_sound('a', wav, 2, 1)
    s.frame_start, s.frame_end = 1, len(fs)
    r = s.render
    if hasattr(r.image_settings, 'media_type'):
        r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format, r.ffmpeg.codec = 'MPEG4', 'H264'
    r.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.gopsize = film.FPS
    r.ffmpeg.audio_codec, r.ffmpeg.audio_bitrate = 'AAC', 256
    r.filepath = out
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    print('成片', out, os.path.getsize(out) // 1024, 'KB', len(fs), '帧')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'grade':
        do_grade(a[1], a[2], *(int(x) for x in a[3:5]))
    elif a[0] == 'sound':
        do_sound(a[1])
    else:
        do_movie(*a[1:4])
