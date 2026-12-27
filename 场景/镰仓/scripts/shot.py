"""总装 + 出图。
    Blender -b --factory-startup -P shot.py -- --mods land,sky --cam hero --res 960 --spp 64 --out x.png
"""
import argparse
import importlib
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import kit  # noqa

CAMS = {                                   # 位置, 看向, 焦距
    'hero': ((0, -28, 6.7), (0, 0, 4.15), 38),
    'gate': ((-1.2, -9.5, 2.0), (-3.2, 3, 1.4), 30),
    'eye': ((2.5, -17, 3.05), (.8, 4, 1.0), 28),
    'left': ((1.0, -16.5, 3.2), (-6.5, -8, 1.9), 32),
    'right': ((1.0, -14, 2.9), (8, -3, 1.0), 32),
    'pole': ((0, -24, 6), (8, 0, 6.5), 50),
    'sea': ((11.3, 1.5, 1.6), (11.3, 14, 1.0), 26),
    'west': ((17.5, -3.4, 1.75), (-2, 1.9, 1.75), 26),       # 照着实拍 7：站在广场栏杆边往东看
    'photo6': ((-3.2, -15.5, 3.0), (3.5, 2, 2.9), 26),    # 照着实拍 6：儿童过街牌旁
    'y1': ((-262 + 24, -15, 7.5), (-262 - 30, 9, 1.6), 30),       # 照着实拍 5：从便利店后面高处看路口
    'y2': ((-262 - 26, 3.0, 1.75), (-262 - 41, -8, 3.4), 24),      # 照着实拍 3：咖啡店
    'y3': ((-262 + 2, 8.5, 1.8), (-262 - 8, -8, 2.2), 26),
    'y4': ((-262 + 58, 40, 24), (-262 - 6, -8, 0), 30),
    'xhs': ((3.2, -31.5, 4.75), (-1.2, 0, 3.4), 34),       # 照着 2025 年 10 月那张：坡上往下看
    'air': ((38, 40, 34), (-22, -14, 3), 30),
    'row': ((-30, 9.5, 1.8), (-58, -14, 8), 26),
    'hos': ((14, -8, 2.2), (52, -20, 6), 26),
    'up': ((1, 11.6, 1.7), (3, -20, 3.6), 24),
    'train': ((1.5, -9, 1.7), (-1, 0, 1.6), 24),
}
ALL = ['land', 'sky', 'crossing', 'street', 'houses', 'plants', 'lights']


def scene(mods, train=None, quality=1.):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset()
    for m in mods:
        t = time.time()
        m, _, sec = m.partition(':')                                            # 'along:c' = 沿线的 c 段
        importlib.import_module(m).build(*([sec] if sec else []))
        print(f'[{m}] {time.time() - t:.1f}s', flush=True)


def setup(res, spp, ar=16 / 9, denoise=True):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.refresh_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', spp, True, .02
    c.use_denoising, c.denoiser, c.denoising_use_gpu = denoise, 'OPENIMAGEDENOISE', True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 7, 3, 4, 5, 8
    c.sample_clamp_indirect, c.sample_clamp_direct, c.use_light_tree = 6., 0., True
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = res, round(res / ar)
    s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'
    return s


def camera(spec):
    from mathutils import Vector
    pos, look, lens = CAMS[spec] if spec in CAMS else spec
    cd = bpy.data.cameras.new('cam')
    o = bpy.data.objects.new('cam', cd)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens, cd.clip_end, cd.clip_start = lens, 20000, .05
    bpy.context.scene.camera = o
    return o


def render(path):
    """存线性 EXR，再调色出 PNG/JPG"""
    import grade
    s = bpy.context.scene
    f = s.render.image_settings
    f.file_format, f.color_depth, f.exr_codec = 'OPEN_EXR', '16', 'ZIP'
    exr = os.path.splitext(path)[0] + '.exr'
    s.render.filepath = exr
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'[渲染] {time.time() - t:.1f}s', flush=True)
    grade.file(exr, path)


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--mods', default='all')
    a.add_argument('--cam', default='hero')
    a.add_argument('--res', type=int, default=960)
    a.add_argument('--spp', type=int, default=48)
    a.add_argument('--clay', action='store_true')
    a.add_argument('--train', type=float, default=None, help='车头所在 X；不给就没有车')
    a.add_argument('--out', required=True)
    a.add_argument('--blend')
    o = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene(ALL if o.mods == 'all' else o.mods.split(','))
    if o.train is not None:
        import train
        train.build(o.train)
    s = setup(o.res, o.spp)
    if o.clay:
        g = kit.G('素模')
        s.view_layers[0].material_override = g.out(g.bsdf('#a8a8a8', .8))
    if o.blend:
        bpy.ops.wm.save_as_mainfile(filepath=o.blend)
    for c in o.cam.split(','):
        camera(c)
        render(o.out.replace('%', c))
