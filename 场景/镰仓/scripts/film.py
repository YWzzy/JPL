"""短片：四个镜头，24 帧/秒，1080p。逐帧渲线性 EXR，已渲好的跳过，断了能接着跑。
    Blender -b --factory-startup -P film.py -- --dir 帧目录 [--shots s1,s2] [--res 1920] [--spp 128] [--step 1] [--range 0:96]
调色和合成见 cut.py。电车一律朝 +X（往藤泽方向）开，时速约 28 公里。
"""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import kit  # noqa
import shot  # noqa

FPS = 24
V = 7.8                                                       # 米/秒


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def hand(t, amp, seed=0.):
    """手持/云台的细微漂移，几个不成整数比的慢正弦叠加"""
    f = lambda p: sum(math.sin(t * w + p * (i + 1.7) + seed) / (i + 1) for i, w in enumerate((.9, 1.7, 3.1)))
    return amp * f(.3), amp * f(2.1), amp * f(4.4)


# 每个镜头：时长、相机(t)->(位置, 看向, 焦距)、车中点 x(t)、道口是否报警、遮断杆 down(t)、海浪起始时刻
SHOTS = {
    's1': dict(sec=4.0, cam=lambda t: (lerp((17.5, -3.40, 1.75), (16.9, -3.32, 1.72), ease(t / 4)), lerp((-2, 1.55, 1.85), (-2, 1.2, 1.85), ease(t / 4)), 28),
               train=lambda t: -47.5 + V * t, ring=True, down=lambda t: 1., sea=10., amp=.004),
    's2': dict(sec=3.5, cam=lambda t: (lerp((-2.2, -8.6, 1.55), (-1.7, -8.3, 1.55), t / 3.5), lerp((-2.6, 0, 1.75), (-1.6, 0, 1.75), t / 3.5), 26),
               train=lambda t: -21.5 + V * t, ring=True, down=lambda t: 1., sea=20., amp=.006),
    's3': dict(sec=6.5, cam=lambda t: (lerp((-.9, -30.2, 7.5), (0, -27.6, 6.55), ease(t / 6.5)), lerp((-.4, 0, 4.0), (.1, 0, 4.2), ease(t / 6.5)), 38),
               train=lambda t: -23.5 + V * t, ring=True, down=lambda t: 1., sea=30., amp=.003),
    's4': dict(sec=5.0, cam=lambda t: (lerp((.6, -8.4, 1.75), (1.2, -4.9, 1.72), ease(t / 5)), lerp((1.6, 14, 1.9), (3.4, 14, 2.1), ease(t / 5)), 30),
               train=None, ring=False, down=lambda t: 1 - ease((t - .3) / 3.0), sea=60., amp=.004),
}


def lamps(on):
    """on: 0/1 是哪一只亮，None 全灭"""
    import crossing
    for l in crossing.LAMPS:
        l.data.materials[0] = kit.M('red_on' if on is not None and l['slot'] == on else 'red_off')
    for n, x, s in (('红灯左', -5.14, 0), ('红灯右', 5.16, 1)):
        o = bpy.data.objects[n]
        o.location = (x, -2.22, 2.68 if on == 0 else 2.26)
        o.data.energy = 20 if on is not None else 0


def keys(ob, path, frames, f):
    """逐帧打关键帧，线性插值，运动模糊靠它"""
    for i in frames:
        setattr(ob, path, f(i))
        ob.keyframe_insert(path, frame=i)
    act = ob.animation_data.action
    cs = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
    for c in cs:
        for k in c.keyframe_points:
            k.interpolation = 'LINEAR'


def run(a):
    import crossing
    import sky
    import train
    from mathutils import Vector
    shot.scene(shot.ALL)
    root = train.build(-60)
    s = shot.setup(a.res, a.spp)
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5
    s.cycles.adaptive_threshold = .015
    s.render.fps = FPS
    f_ = s.render.image_settings
    f_.file_format, f_.color_depth, f_.exr_codec = 'OPEN_EXR', '16', 'DWAA'
    cam = shot.camera('hero')
    os.makedirs(a.dir, exist_ok=True)
    tr = [root] + list(root.children)
    for name in a.shots.split(','):
        S = SHOTS[name]
        n = round(S['sec'] * FPS)
        lo, hi = (int(x) for x in a.range.split(':')) if a.range else (0, n)
        fr = range(-1, n + 1)

        def pose(i):
            t = i / FPS
            p, l, lens = S['cam'](t)
            h = hand(t, S['amp'], len(name) + ord(name[1]))
            p = Vector(p) + Vector(h)
            l = Vector(l) + Vector(hand(t, S['amp'] * 2.2, 9.))
            return p, (l - p).to_track_quat('-Z', 'Y')
        for o in (cam, root):
            o.animation_data_clear()
        cam.rotation_mode = 'QUATERNION'
        cam.data.lens = S['cam'](0)[2]
        keys(cam, 'location', fr, lambda i: pose(i)[0])
        keys(cam, 'rotation_quaternion', fr, lambda i: pose(i)[1])
        for o in tr:
            o.hide_render = S['train'] is None
        if S['train']:
            keys(root, 'location', fr, lambda i: (S['train'](i / FPS), 0, 0))
        for i in range(lo, min(hi, n), a.step):
            out = os.path.join(a.dir, f'{name}_{i:04d}.exr')
            if os.path.exists(out) and os.path.getsize(out) > 10000:
                continue
            t = i / FPS
            s.frame_set(i)
            sky.sea_at(S['sea'] + t)
            lamps(int(t / .55) % 2 if S['ring'] else None)
            for g in crossing.GATES:
                crossing.set_gate(g, S['down'](t))
            s.cycles.seed = i
            s.render.filepath = out + '.part.exr'
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            os.replace(out + '.part.exr', out)
            print(f'[{name} {i}/{n}] {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--dir', required=True)
    p.add_argument('--shots', default='s1,s2,s3,s4')
    p.add_argument('--res', type=int, default=1920)
    p.add_argument('--spp', type=int, default=128)
    p.add_argument('--step', type=int, default=1)
    p.add_argument('--range', default='')
    run(p.parse_args(sys.argv[sys.argv.index('--') + 1:]))
