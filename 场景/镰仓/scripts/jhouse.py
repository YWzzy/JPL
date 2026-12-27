"""湘南海边民居、店铺的通用构件：真有进深的窗、阳台、空调外机、落水管、换气罩、瓦楞屋面。
每栋在自己的局部坐标里搭（正面朝 +y 即朝海，原点在平面中心、地面），最后整体放到位。"""
import math

import bpy
import numpy as np

import mats  # noqa
from kit import *
from kit import G, R
from mats import concrete_like, grime, metal_rust


# ---------- 材质（网页端的细纹由着色器按材质名再画一遍，见 web_export.MATID） ----------
def lined(name, a, b, dark, pitch, axis, depth, rough=.7, streak=.35):
    """带平行缝的板材。axis: 'z' 横缝，'u' 竖缝"""
    g = G(name)
    x, y, z = g.xyz()
    c = g.mix(g.ss(g.noise(.8, 6, .62), .3, .7), a, b)
    v = z if axis == 'z' else g.add(x, y)
    f = g.m2('FRACT', g.m2('DIVIDE', v, pitch))
    lap = g.ss(f, .0, .10)
    c = g.mix(g.mul(g.inv(lap), .7), c, dark)
    c = grime(g, c, .22, .7, .15, streak, dark)
    return g.out(g.bsdf(c, rough, nrm=g.bump(g.mul(f if axis == 'z' else lap, depth), 1., .8)))


@mat
def clapboard(): return lined('米色木板', '#c9c1a6', '#d8d1b8', '#6d6753', .16, 'z', .014)


@mat
def clapboard_white(): return lined('白木板', '#cfd0cc', '#dedfda', '#74756f', .14, 'z', .012)


@mat
def clapboard_blue(): return lined('灰蓝木板', '#7f93a0', '#93a6b1', '#3e4a52', .15, 'z', .012)


@mat
def alc(): return concrete_like('白色外墙板', '#cdccc4', '#dcdbd3', '#8d7a5c', sc=.5, streak=.42, pores=.1)


@mat
def beige_alc(): return concrete_like('米色外墙板', '#cfc6b0', '#dcd4c0', '#8f8266', sc=.5, streak=.22, pores=.1)


@mat
def roof_green(): return lined('绿瓦', '#4f6f60', '#64857450'[:7], '#26362e', .30, 'u', .02, .55, .2)


@mat
def roof_dark(): return lined('深灰瓦', '#34373b', '#474b50', '#17181a', .27, 'u', .03, .5, .15)


@mat
def roof_brown(): return lined('褐瓦', '#55392c', '#6d4b3a', '#241812', .27, 'u', .03, .6, .15)


@mat
def roof_metal(): return lined('折板屋面', '#b9bdbd', '#cbcecd', '#73777a', .55, 'u', .05, .4, .3)


@mat
def sash_brown(): return metal_rust('褐铝窗框', '#3a2b22', .02, rough=.4, metal=.3)


@mat
def sash_silver(): return metal_rust('银铝窗框', '#a9adb0', .02, rough=.35, metal=.6)


@mat
def frame_blue(): return metal_rust('蓝漆门框', '#4f7488', .10, rough=.5, metal=.0)


@mat
def rust_white(): return metal_rust('锈白栏杆', '#d3d2cc', .40, rough=.45, metal=.0, sc=1.4)


@mat
def awning():
    g = G('旧雨篷')
    z, n = g.xyz()[2], g.noise(1, 5, .65, g.scale(None, (3.5, 3.5, 1.0)))
    c = g.mix(g.ss(n, .38, .62), '#c9c5b2', '#7c8353')
    return g.out(g.bsdf(c, .85))


@mat
def deck_gray(): return lined('旧露台木板', '#6c665e', '#857e74', '#2c2824', .14, 'u', .006, .85, .1)


@mat
def paver_gray(): return concrete_like('灰砌块', '#5f6266', '#74777b', '#35373a', sc=1.2, streak=0)


@mat
def asphalt_red(): return concrete_like('红色车道', '#6a3530', '#7c423a', '#3a1f1c', sc=1.6, streak=0, rough=.85)


@mat
def siding_gray(): return lined('灰色外墙板', '#7f8485', '#8f9494', '#44484a', .303, 'z', .008, .65, .25)


@mat
def siding_navy(): return lined('藏青外墙板', '#2c3947', '#374657', '#151c24', .303, 'z', .008, .6, .2)


@mat
def tile_beige(): return lined('米色面砖', '#b9a68a', '#cbb99d', '#6f6250', .075, 'z', .004, .5, .25)


@mat
def plaster_white(): return concrete_like('白色抹灰', '#d9d8d2', '#e6e5df', '#8f8d86', sc=.5, streak=.25, pores=.1)


def pane_mat(name, warm):
    """窗玻璃：第一个 BSDF 只给导出用，底色 = (窗内横, 窗内竖, 每扇随机)，网页端靠它画屋里；Blender 里看到的是第二个"""
    g = G(name, 'uv')
    u, v = g.xyz()[0], g.xyz()[1]
    r = g.isl()
    data = g.bsdf(g.vec(u, v, r), .1)
    side = g.m2('MINIMUM', u, g.inv(u))
    drawn = g.ss(side, g.add(g.mul(r, .42), .006), g.mul(r, .42))
    fold = g.add(.72, g.mul(g.m2('SINE', g.mul(u, 70)), .22))
    c = g.mix(g.mul(drawn, fold), '#0b0e12', '#a39c8d')
    if warm:
        real = g.bsdf('#0a0806', .1, em=g.mix(g.mul(drawn, fold), lin('#ffcb8c'), lin('#d99d62')), ems=g.ss(v, 0., 1., .9, 1.7), coat=.5)
    else:
        real = g.bsdf(c, .05, spec=.8, coat=.5)
    return g.out(g.n('ShaderNodeMixShader', {0: 1., 1: data, 2: real}).outputs[0])


@mat
def pane_dark(): return pane_mat('窗玻璃暗', False)


@mat
def pane_warm(): return pane_mat('窗玻璃暖', True)


PANE_OF = {'glass_dark': 'pane_dark', 'win_warm': 'pane_warm'}


@mat
def cream_wall(): return concrete_like('米黄抹灰', '#d6cba9', '#e2d9ba', '#9a8c68', sc=.5, streak=.2, pores=.1)


@mat
def stripe_sign(): return mats.sign('招牌橙', '#d8641d')


@mat
def store_glow(): return mats.lamp('店内灯', '#fff1d8', 1.5, '#d8d2c4')


@mat
def sign_glow(): return mats.lamp('灯箱白', '#fff6e6', .95, '#e4e0d6')


@mat
def sign_teal(): return mats.sign('招牌绿', '#0f6e58')


# ---------- 构件 ----------
FACE = {'s': (0, 1), 'n': (0, -1), 'w': (1, 0), 'e': (-1, 0)}                  # s 朝海；w 是 +x


class House:
    def __init__(s, name, w, d, wall, sash='sash_silver'):
        s.name, s.w, s.d, s.wall, s.sash = name, w, d, wall, sash
        use(name)
        s.had = set(coll(name).objects)

    def at(s, face, t, z, out=0.):
        """墙面坐标 → 局部坐标：t 沿墙，out 往外"""
        fx, fy = FACE[face]
        return (fx * (s.w / 2 + out) + (t if fy else 0), fy * (s.d / 2 + out) + (t if fx else 0), z)

    def bar(s, face, t, z, along, h, thick, m, out=0., bevel=.003):
        fx, _ = FACE[face]
        return box('条', (thick, along, h) if fx else (along, thick, h), s.at(face, t, z, out), m, bevel)

    def body(s, h, z0=0., m=None, base=True):
        box('墙体', (s.w, s.d, h), (0, 0, z0 + h / 2), m or s.wall, .012)
        if base:
            box('基础', (s.w + .06, s.d + .06, .42), (0, 0, z0 + .12), 'concrete', .015)
            box('地下', (s.w + .4, s.d + .4, 4.), (0, 0, z0 - 2.02), 'concrete_dark', .02)

    def pane(s, face, rects, m, out):
        """贴在墙面上的一组矩形 (t, z, 宽, 高)，只有朝外的一面，带 0–1 的面内坐标"""
        fx, fy = FACE[face]
        V, F, U = [], [], []
        flip = fy > 0 or fx < 0
        for t, z, w, h in rects:
            k = len(V)
            V += [s.at(face, t + a * w / 2, z + b * h / 2, out) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            U += [(0, 0), (1, 0), (1, 1), (0, 1)]
            F.append((k, k + 3, k + 2, k + 1) if flip else (k, k + 1, k + 2, k + 3))
        return obj('面', np_mesh('面', V, F, U, smooth=False), m)

    def win(s, face, t, z, w, h, lit='glass_dark', panes=2, sill=True, box_=False, grid=False):
        """推拉窗：外框挑出 9 cm，里面一前一后两扇窗扇，玻璃退在最里头；窗台水切、可选雨户箱"""
        m = s.sash
        s.pane(face, [(t, z, w - .04, h - .04)], PANE_OF.get(lit, lit), .012)
        for dz in (-1, 1):
            s.bar(face, t, z + dz * h / 2, w + .07, .055, .12, m, .035)
        for q in (-1, 1):
            s.bar(face, t + q * w / 2, z, .055, h, .12, m, .035)
        pw = w / max(panes, 1)
        for i in range(panes):                                                 # 每扇自己的细框，单双错开 2.5 cm
            c, o = t - w / 2 + pw * (i + .5), .030 if i % 2 else .052
            s.pane(face, [(c + q * (pw / 2 - .020), z, .045, h - .05) for q in (-1, 1)] + [(c, z + q * (h / 2 - .05), pw - .05, .05) for q in (-1, 1)], m, o)
        if grid:
            s.bar(face, t, z + h * .16, w, .03, .035, m, .03)
        if sill:
            s.bar(face, t, z - h / 2 - .045, w + .16, .035, .19, m, .06)
        if box_:
            s.bar(face, t, z + h / 2 + .13, w + .16, .20, .16, m, .06, .02)

    def door(s, face, t, m='sash_brown', w=.92, h=2.15, z=.18, canopy=True):
        s.bar(face, t, z + h / 2, w, h, .05, m, .03, .008)
        s.bar(face, t, z + h / 2, w + .14, h + .10, .04, s.sash, .012)
        s.bar(face, t + w * .33, z + 1.05, .035, .42, .05, 'chrome', .08)
        s.pane(face, [(t - w * .18, z + h * .55, .14, h * .66)], 'pane_dark', .064)
        s.bar(face, t, z / 2, w + .7, z, .9, 'concrete', .45, .015)
        if canopy:
            s.bar(face, t, z + h + .32, w + .9, .09, .95, 'sash_brown', .46, .012)
        s.bar(face, t + w * .5 + .28, z + 1.78, .11, .20, .12, 'warm_bulb', .08, .02)
        s.bar(face, t - w * .5 - .34, z + 1.22, .30, .34, .16, 'steel_black', .10, .015)

    def ac(s, face, t, z, stand=False):
        """空调外机 + 配管槽"""
        fx, fy = FACE[face]
        s.bar(face, t, z + .30, .80, .58, .29, 'cream_paint', .22, .02)
        c = s.at(face, t - .13, z + .30, .37)
        r = (-math.pi / 2, 0, 0) if fy > 0 else (math.pi / 2, 0, 0) if fy < 0 else (0, math.pi / 2 * fx, 0)
        for q in (.21, .15, .09, .035):
            lathe('风扇罩', [(q - .008, .0), (q - .008, .012), (q + .004, .012), (q + .004, 0)], 'gray_paint', c, r, 22)
        for k in (-.3, .3):
            s.bar(face, t + k, z - .02, .05, .05, .40, 'galv_dark', .22)
        s.bar(face, t + .50, z + 1.1, .085, 1.7, .07, s.wall if stand else 'cream_paint', .04, .01)

    def pipe(s, face, t, z0, z1, m='white_paint'):
        a, b = s.at(face, t, z0, .07), s.at(face, t, z1, .07)
        tube('落水管', [a, b], .036, m)
        for k in np.arange(z0 + .5, z1, 1.4):
            s.bar(face, t, k, .12, .03, .10, 'galv_dark', .04, 0)

    def vent(s, face, t, z):
        s.bar(face, t, z, .20, .20, .13, 'chrome', .07, .03)

    def balcony(s, face, t, z, w, dep=1.15, solid=None, m='white_paint'):
        """阳台：楼板、挑檐、栏杆（solid 给材质就是实心栏板）"""
        s.bar(face, t, z - .09, w, .18, dep, 'concrete', dep / 2, .015)
        if solid:
            s.bar(face, t, z + .50, w, 1.02, .10, solid, dep - .05, .012), s.bar(face, t, z + 1.04, w + .06, .06, .17, m, dep - .05, .01)
            for q in (-1, 1):
                fx, fy = FACE[face]
                p = s.at(face, t + q * (w / 2 - .05), z + .50, dep / 2)
                box('侧栏板', (dep, .10, 1.02) if fx else (.10, dep, 1.02), p, solid, .012)
        else:
            T = []
            for h in (.10, 1.05):
                a, b, c, d = s.at(face, t - w / 2, z + h, .02), s.at(face, t - w / 2, z + h, dep), s.at(face, t + w / 2, z + h, dep), s.at(face, t + w / 2, z + h, .02)
                T.append([a, b, c, d])
            obj('阳台扶手', tube_mesh('阳台扶手', [np.array(q) for q in T], .022, 8), m)
            V = [[s.at(face, t - w / 2 + k, z + .10, dep), s.at(face, t - w / 2 + k, z + 1.05, dep)] for k in np.arange(0, w + .01, .12)]
            obj('阳台栏条', tube_mesh('阳台栏条', V, .009, 6), m)
        s.bar(face, t + w * .28, z + 1.9, .03, .03, dep * .9, 'chrome', dep * .45, 0)      # 晾衣杆架

    def flat_roof(s, h, m='concrete', over=.0, rail=False):
        box('女儿墙', (s.w + over * 2, s.d + over * 2, .42), (0, 0, h + .18), s.wall, .012)
        box('屋面板', (s.w + over * 2 - .34, s.d + over * 2 - .34, .03), (0, 0, h + .40), 'concrete_dark', 0)
        box('压顶', (s.w + over * 2 + .10, s.d + over * 2 + .10, .055), (0, 0, h + .415), 'sash_silver', .008)
        box('压顶内', (s.w + over * 2 - .30, s.d + over * 2 - .30, .06), (0, 0, h + .419), 'concrete_dark', 0)

    def pitched(s, h, m, pitch=.38, over=.55, hip=False, ridge='x', rib=.30):
        """坡屋顶：屋面板 + 一条条瓦楞 + 屋脊 + 檐沟"""
        a, b = (s.d, s.w) if ridge == 'x' else (s.w, s.d)
        rise = (a / 2) * pitch
        hw, hl = a / 2 + over, b / 2 + over
        e = h - over * pitch
        rl = max(hl - (hw if hip else 0), .15)
        P = lambda x, y, z: (y, x, z) if ridge == 'x' else (x, y, z)
        top = e + hw * pitch
        V = [P(-hw, -hl, e), P(hw, -hl, e), P(hw, hl, e), P(-hw, hl, e), P(0, -rl, top), P(0, rl, top)]
        F = [(0, 4, 5, 3), (1, 2, 5, 4)] + ([(0, 1, 4), (2, 3, 5)] if hip else [])
        V2 = V + [(x, y, z - .10) for x, y, z in V]
        F2 = F + [tuple(i + 6 for i in f[::-1]) for f in F] + [(0, 1, 7, 6), (1, 2, 8, 7), (2, 3, 9, 8), (3, 0, 6, 9)]
        me = bpy.data.meshes.new('屋面')
        me.from_pydata(V2, [], F2)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me), bm.free()
        obj('屋面', me, m, smooth=False)
        L = []
        for y in np.arange(-hl + .1, hl, rib):
            t = 1. if abs(y) <= rl or not hip else max(0., (hl - abs(y)) / max(hl - rl, .01))
            for q in (-1, 1):
                if t > .05:
                    L.append([P(q * hw, y, e + .03), P(q * hw * (1 - t), y, e + hw * pitch * t + .03)])
        if hip:
            for x in np.arange(-hw + .1, hw, rib):
                t = 1 - abs(x) / hw
                for q in (-1, 1):
                    L.append([P(x, q * hl, e + .03), P(x, q * (hl - (hl - rl) * t), e + hw * pitch * t + .03)])
        obj('瓦楞', tube_mesh('瓦楞', [np.array(q) for q in L], .032, 6), m)
        ed = [[P(0, -rl, top + .05), P(0, rl, top + .05)]] + ([[P(sx * hw, sy * hl, e + .05), P(0, sy * rl, top + .05)] for sx in (-1, 1) for sy in (-1, 1)] if hip else [])
        obj('屋脊', tube_mesh('屋脊', [np.array(q) for q in ed], .085, 8), m)
        if not hip:                                                            # 山墙三角
            for q in (-1, 1):
                y = q * b / 2
                me = bpy.data.meshes.new('山墙')
                me.from_pydata([P(-a / 2, y, h - .01), P(a / 2, y, h - .01), P(0, y, h + rise)], [], [(0, 1, 2) if (q < 0) == (ridge != 'x') else (0, 2, 1)])
                obj('山墙', me, s.wall, smooth=False)
                for sx in (-1, 1):
                    A, B = np.array(P(sx * hw, q * hl, e)), np.array(P(0, q * hl, top))
                    c, ln = (A + B) / 2, np.linalg.norm(B - A)
                    r = math.atan2(top - e, hw)
                    o = box('博风板', (ln, .03, .20), tuple(c - (0, 0, .05)), 'white_paint', .004, (0, r * sx, 0) if ridge != 'x' else (0, r * sx, math.pi / 2))
        for q in (-1, 1):
            g = P(q * (hw + .05), 0, e - .03)
            box('檐沟', (.12, hl * 2, .10) if ridge != 'x' else (hl * 2, .12, .10), g, 'white_paint', .03)
        box('檐底', (s.w + over * 1.6, s.d + over * 1.6, .03), (0, 0, h - .06), 'white_paint', 0)
        return top

    def antenna(s, x, y, z):
        T = [[(x, y, z), (x, y, z + 2.2)], [(x - .5, y, z + 2.0), (x + .5, y, z + 2.0)]] + [[(x + k, y - .26, z + 2.0), (x + k, y + .26, z + 2.0)] for k in np.linspace(-.48, .48, 9)]
        obj('天线', tube_mesh('天线', [np.array(q) for q in T], .010, 6), 'galv_dark')

    def heater(s, face, t, z=.35):
        s.bar(face, t, z + .32, .48, .62, .24, 'cream_paint', .13, .02), s.bar(face, t, z + .55, .16, .10, .05, 'steel_black', .27, .01)
        for k in (-.12, 0, .12):
            s.bar(face, t + k, z - .12, .03, .28, .03, 'galv', .12, 0)

    def meter(s, face, t, z=1.5):
        s.bar(face, t, z, .26, .36, .16, 'gray_paint', .09, .02), s.bar(face, t, z + .06, .15, .10, .01, 'glass_dark', .175, 0), s.bar(face, t, z + 1.2, .04, 2.0, .04, 'gray_paint', .03, 0)

    def done(s, x, y, z, yaw=0.):
        o = join(s.name, [q for q in coll(s.name).objects if q not in s.had])
        o.location, o.rotation_euler = (x, y, z), (0, 0, yaw)
        return o


class FarHouse(House):
    """同一栋房子的远看版：尺寸、开窗、阳台位置都和 House 一样，只留 170 米外还看得出来的东西"""

    def bar(s, face, t, z, along, h, thick, m, out=0., bevel=0):
        return super().bar(face, t, z, along, h, thick, m, out, 0)

    def win(s, face, t, z, w, h, lit='glass_dark', panes=2, sill=True, box_=False, grid=False):
        s.pane(face, [(t, z, w - .05, h - .05)], PANE_OF.get(lit, lit), .03)
        s.pane(face, [(t, z + q * h / 2, w + .10, .06) for q in (-1, 1)] + [(t + q * w / 2, z, .06, h) for q in (-1, 1)] + [(t - w / 2 + w * i / panes, z, .05, h) for i in range(1, panes)], s.sash, .07)
        if sill:
            s.bar(face, t, z - h / 2 - .045, w + .16, .05, .17, s.sash, .05)

    def door(s, face, t, m='sash_brown', w=.92, h=2.15, z=.18, canopy=True):
        s.pane(face, [(t, z + h / 2, w + .14, h + .10)], m, .05)
        s.bar(face, t, z / 2, w + .7, z, .9, 'concrete', .45), s.bar(face, t, z + h + .32, w + .9, .09, .95, 'sash_brown', .46)

    def ac(s, face, t, z, stand=False):
        s.bar(face, t, z + .30, .80, .58, .29, 'cream_paint', .22)

    def heater(s, face, t, z=.35):
        s.bar(face, t, z + .32, .48, .62, .24, 'cream_paint', .13)

    def pipe(s, face, t, z0, z1, m='white_paint'):
        s.pane(face, [(t, (z0 + z1) / 2, .075, z1 - z0)], m, .09)

    def vent(s, *a): pass

    def meter(s, *a): pass

    def antenna(s, *a): pass

    def balcony(s, face, t, z, w, dep=1.15, solid=None, m='white_paint'):
        if solid:
            super().balcony(face, t, z, w, dep, solid, m)
            return
        s.bar(face, t, z - .09, w, .18, dep, 'concrete', dep / 2)             # 细栏条并成稀疏的立柱和两道横杆
        fx, _ = FACE[face]
        for h in (.10, 1.05):
            s.bar(face, t, z + h, w, .045, .045, m, dep)
            for q in (-1, 1):
                box('侧杆', (dep, .045, .045) if fx else (.045, dep, .045), s.at(face, t + q * w / 2, z + h, dep / 2), m, 0)
        n = max(2, round(w / .55))
        for i in range(n + 1):
            s.bar(face, t - w / 2 + w * i / n, z + .58, .035, .95, .035, m, dep)

    def pitched(s, *a, **k):
        top = super().pitched(*a, **k)
        for o in [q for q in coll(s.name).objects if q.name.startswith('瓦楞')]:
            bpy.data.objects.remove(o)
        return top


# ---------- 沿线民居：按占地、层数、种子长出来，每栋不同 ----------
FH = 2.82                                                                      # 层高
CLOTH = ('sign_white', 'cream_paint', 'frame_blue', 'sign_red', 'white_paint', 'gray_paint', 'yellow_paint', 'sign_blue')
TRIM = {'siding_navy': 'white_paint', 'siding_gray': 'white_paint', 'clapboard_blue': 'white_paint', 'clapboard': 'sash_brown', 'tile_beige': 'sash_brown'}
SECOND = {'alc': 'tile_beige', 'cream_wall': 'clapboard', 'clapboard': 'plaster_white', 'beige_alc': 'siding_gray', 'clapboard_white': 'clapboard_blue', 'clapboard_blue': 'plaster_white',
          'siding_gray': 'plaster_white', 'tile_beige': 'cream_wall', 'siding_navy': 'clapboard', 'plaster_white': 'siding_navy'}


class _Villa:
    def __init__(s, name, w, d, floors, wall, roof, seed, far):
        import random
        s.q, s.far, s.cls = random.Random(seed), far, FarHouse if far else House
        s.name, s.w, s.d, s.fl, s.wall, s.roof = name, w, d, floors, wall, roof
        s.sash = s.q.choice(('sash_silver', 'sash_brown', 'sash_silver', 'white_paint', 'steel_black'))
        s.trim = TRIM.get(wall, 'sash_silver')
        s.wall2 = SECOND[wall] if s.q.random() < .55 else wall
        s.main = s.cls(name, w, d, wall, s.sash)

    def vol(s, w, d, ox, oy, oz, wall, fn):
        """一个体块：在自己的原点搭完，再整体挪到 (ox, oy, oz)"""
        had = set(coll(s.name).objects)
        h = s.cls(s.name, w, d, wall, s.sash)
        fn(h)
        for o in coll(s.name).objects:
            if o not in had:
                o.location = (o.location[0] + ox, o.location[1] + oy, o.location[2] + oz)

    # —— 墙面
    def lit(s): return 'win_warm' if s.q.random() < .42 else 'glass_dark'

    def openings(s, h, face, L, f, z0, keep=(), front=False, big=False):
        """一面墙一层的窗：按宽度分格，每格挑一种；keep 是要让开的横向区间"""
        q = s.q
        n = max(1, min(int((L - .5) / (2.5 if front else 3.1)), 5 if not s.far else 3))
        for i in range(n):
            t = -L / 2 + L * (i + .5) / n + q.uniform(-.12, .12)
            if q.random() < (.06 if front else .30):
                continue
            cell = L / n - .45
            if front and big and cell > 1.5:
                k = ('full', 0)
            else:
                k = (q.choice(('mid', 'mid', 'mid', 'twin', 'slit', 'high') if front else ('mid', 'small', 'frost', 'high', 'small', 'slit')), 0)
            w, hh, c, lit, p = {'full': (min(cell, q.choice((1.7, 1.75, 2.55))), 2.02, 1.06, s.lit(), 2), 'mid': (min(cell, 1.65), 1.12, 1.48, s.lit(), 2), 'twin': (min(cell, 1.2), 1.30, 1.42, s.lit(), 2),
                                'slit': (.40, 1.45, 1.40, s.lit(), 1), 'high': (min(cell, 1.60), .50, 1.85, s.lit(), 2), 'small': (.62, .90, 1.55, s.lit(), 1), 'frost': (.72, .72, 1.62, 'frosted', 1)}[k[0]]
            if w < .35 or any(a - w / 2 - .1 < t < b + w / 2 + .1 for a, b in keep):
                continue
            if w > 2.3:
                p = 3 if q.random() < .4 else 2
            h.win(face, t, z0 + c, w, hh, lit, p, True, front and k[0] in ('full', 'mid') and q.random() < .55)
            if k[0] == 'slit' and cell > 1.2 and not s.far:
                h.win(face, t + .62, z0 + c, w, hh, lit, 1)
            if k[0] == 'frost' and not s.far:                                  # 浴室窗外的防盗格栅
                for a in (-.27, -.09, .09, .27):
                    h.bar(face, t + a, z0 + c, .018, hh + .06, .018, 'sash_silver', .13)

    def dress(s, h, H, floors, z0=.35, corner=True):
        """层间幕板、墙角收边、落水管、基础水切"""
        m = s.trim
        for f in range(1, floors):
            for face in 'snwe':
                L = h.w if face in 'sn' else h.d
                h.bar(face, 0, z0 + f * FH - .10, L + .05, .15, .035, m, .015)
        if corner and not s.far:
            for a in (-1, 1):
                for b in (-1, 1):
                    box('墙角', (.09, .09, H - .36), (a * (h.w / 2 - .028), b * (h.d / 2 - .028), .34 + (H - .36) / 2), m, 0)
        for face, t in (('s', h.w / 2 - .22), ('n', -h.w / 2 + .22)):
            h.pipe(face, t, .25, H - .05, 'white_paint' if m == 'sash_brown' else 'cream_paint')

    def top(s, h, H, roof, hip=None, over=None):
        """一个体块的屋顶"""
        q = s.q
        if roof is None:
            h.flat_roof(H)
            return H + .45
        if roof == 'roof_metal' or (h.w * h.d < 34 and q.random() < .5):
            return h.shed(H, roof, q.uniform(.12, .20), .35, q.choice((1, -1)))
        big = max(h.w, h.d)
        pit = q.uniform(.34, .46) if min(h.w, h.d) < 9 else q.uniform(.24, .32)
        return h.pitched(H, roof, pit, over or q.uniform(.38, .62), q.random() < .45 if hip is None else hip, 'x' if h.w >= h.d * q.choice((.8, 1.25)) else 'y', .30 if big < 11 else .45 if big < 18 else .8)

    # —— 零碎
    def porch(s, h, t):
        """门廊：两级台阶、雨篷、两根细柱、门灯、信报箱、门牌、对讲"""
        q = s.q
        h.door('s', t, q.choice(('sash_brown', 'wood_box', 'steel_black', 'frame_blue', 'sash_silver')), z=.34)
        h.bar('s', t, .08, 2.0, .16, 1.3, 'curbstone', .64)
        if s.far:
            return
        h.bar('s', t + .74, 1.36, .10, .16, .03, 'sash_silver', .02), h.pane('s', [(t + .74, 1.39, .05, .05)], 'steel_black', .04)      # 对讲
        h.bar('s', t + .80, 1.68, .26, .12, .02, q.choice(('sign_white', 'steel_black', 'sash_silver')), .015)                          # 门牌
        if q.random() < .5:
            for k in (-.85, .85):
                h.bar('s', t + k, 1.42, .08, 2.5, .08, s.trim, .88)
        s.pot(h, t - 1.05, .55), s.pot(h, t + 1.12, .45) if q.random() < .6 else None

    def pot(s, h, t, out, k=None):
        """盆栽：陶盆 + 一蓬叶子"""
        q = s.q
        x, y, _ = h.at('s', t, 0, out)
        r, k = q.uniform(.12, .18), k or q.uniform(.7, 1.3)
        lathe('花盆', [(0, .02), (r * .75, .02), (r, r * 1.7), (r * .86, r * 1.7), (r * .80, r * 1.45), (0, r * 1.45)], q.choice(('wood_box', 'gray_paint', 'cream_paint', 'steel_black')), (x, y, 0), n=9)
        rn = np.random.default_rng(q.randrange(1 << 30))
        V, F, U = [], [], []
        for i in range(34):
            a, e, L = rn.uniform(0, 6.283), rn.uniform(.25, 1.35), rn.uniform(.16, .34) * k
            d_, sd = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]), np.array([-math.sin(a), math.cos(a), 0]) * L * .22
            b = np.array([x, y, r * 1.5]) + d_ * rn.uniform(.02, .16) * k
            j = len(V)
            V += [b - sd * .4, b + sd * .4, b + d_ * L * .6 + sd, b + d_ * L * .6 - sd]
            V += [b + d_ * L - (0, 0, L * .25)]
            U += [(.4, 0), (.6, 0), (.95, .6), (.05, .6), (.5, 1)]
            F += [(j, j + 1, j + 2, j + 3), (j + 3, j + 2, j + 4, j + 4)]
        me = bpy.data.meshes.new('盆叶')
        me.from_pydata([tuple(v) for v in V], [], [f if f[2] != f[3] else f[:3] for f in F])
        uv = me.uv_layers.new(name='UV').data
        for l in me.loops:
            uv[l.index].uv = U[l.vertex_index]
        obj('盆叶', me, q.choice(('leaf_shrub', 'leaf_dark', 'leaf_hyd')), smooth=True)

    def laundry(s, h, face, t, z, w, out):
        """晒衣杆和衣物"""
        q = s.q
        a, b = h.at(face, t - w / 2, z, out), h.at(face, t + w / 2, z, out)
        tube('晒衣杆', [a, b], .014, 'chrome')
        u = -w / 2 + .2
        while u < w / 2 - .3:
            ww, hh = q.choice(((.42, .58), (.34, .75), (.62, .85), (.28, .40), (.55, .55)))
            if q.random() < .75:
                c, top = q.choice(CLOTH), z - .03 - (.07 if ww < .5 else 0)
                h.bar(face, t + u + ww / 2, top - hh / 2, ww, hh, .012, c, out - .006, 0)
                if ww == .42:                                                  # 上衣的袖子，稍稍垂着
                    for k in (-1, 1):
                        h.bar(face, t + u + ww / 2 + k * (ww / 2 + .05), top - .12, .10, .20, .012, c, out - .004, 0)
            u += ww + q.uniform(.10, .28)

    def utility(s, h, face, L, floors, z0=.35):
        """侧墙、背墙上的设备：外机、热水器或气瓶、电表、换气罩"""
        q = s.q
        h.ac(face, -L / 2 + .75, .06, True)
        if s.far:
            return
        if q.random() < .5:
            h.heater(face, L / 2 - .7, .55)
        else:
            for k in (0, .40):                                                 # LPG 气瓶一对
                x, y, _ = h.at(face, L / 2 - .9 + k, 0, .24)
                lathe('气瓶', [(0, .06), (.165, .08), (.165, .92), (.11, 1.04), (.075, 1.06), (.075, 1.16), (0, 1.16)], 'gray_paint', (x, y, 0), n=11)
            h.bar(face, L / 2 - .7, .72, .84, .03, .03, 'galv_dark', .42), h.bar(face, L / 2 - .7, .03, .95, .06, .45, 'concrete', .24)
        h.meter(face, L / 2 - 1.75 if L > 5 else 0, 1.65)
        for f in range(floors):
            h.vent(face, q.uniform(-L * .3, L * .3), z0 + f * FH + 2.25)
        if floors > 1 and q.random() < .6:                                     # 二层挂墙外机
            h.ac(face, q.uniform(-L * .25, L * .1), z0 + FH + .15)

    def dish(s, x, y, z):
        lathe('锅', [(0, .0), (.12, .015), (.20, .045), (.225, .062), (.20, .055), (.12, .025), (0, .010)], 'cream_paint', (x, y, z), (-1.0, 0, .55), n=14)
        tube('锅臂', [(x, y, z - .45), (x, y, z)], .018, 'galv_dark'), tube('馈源', [(x, y, z), (x - .08, y + .26, z + .10)], .010, 'galv_dark')

    def fence(s, W, y, gate):
        """沿地界：矮墙、铝栅栏或矮墙加栅栏；门口留空，边上门柱、信报箱、院门"""
        q, far = s.q, s.far
        kind, hh = q.choice(('wall', 'mix', 'alu', 'mix')), q.uniform(.55, 1.15)
        wm = q.choice(('paver_gray', 'concrete', s.wall if s.wall in ('tile_beige', 'plaster_white', 'cream_wall') else 'plaster_white'))
        g0, g1 = gate - .62, gate + .62
        for a, b in ((-W / 2, g0), (g1, W / 2)):
            L, c = b - a, (a + b) / 2
            if L < .3:
                continue
            if kind != 'alu':
                h1 = hh if kind == 'wall' else .52
                box('矮墙', (L, .13, h1 + 1.2), (c, y, h1 / 2 - .6), wm, .012), box('矮墙压顶', (L + .04, .18, .05), (c, y, h1 + .02), 'curbstone', .012)
            if kind != 'wall':
                z0, z1 = (.56, 1.18) if kind == 'mix' else (.06, 1.05)
                m = s.sash if s.sash != 'white_paint' else 'sash_silver'
                for z in (z0 + .06, z1):
                    box('栅栏杆', (L, .035, .045), (c, y, z), m, 0)
                step = .11 if not far else .6
                n = max(2, min(int(L / step), 60))
                for i in range(n + 1):
                    o = s.main.pane('s', [(0, 0, .035, z1 - z0)], m, 0)        # 栅条：前后两面
                    o.location = (a + L * i / n, y - s.main.d / 2 + .012, (z0 + z1) / 2)
                    o = s.main.pane('n', [(0, 0, .035, z1 - z0)], m, 0)
                    o.location = (a + L * i / n, y + s.main.d / 2 - .012, (z0 + z1) / 2)
        for k in (g0, g1):
            box('门柱', (.17, .17, 2.4), (k, y, .15), wm, .015)
        if far:
            return
        box('柱帽', (.21, .21, .05), (g0, y, 1.37), 'curbstone', .012), box('信报箱', (.34, .24, .30), (g0 - .02, y + .02, 1.55), q.choice(('sash_silver', 'sign_red', 'steel_black', 'white_paint')), .02)
        box('投信口', (.24, .01, .03), (g0 - .02, y + .145, 1.62), 'steel_black', 0), box('门牌', (.22, .02, .11), (g1, y + .095, 1.12), 'sign_white', 0), box('对讲', (.09, .03, .13), (g1, y + .10, .92), 'steel_black', 0)
        if q.random() < .6:                                                    # 院门：半开的铝门
            x0, a = g0 + .10, q.uniform(.3, 1.1)
            for i in range(9):
                r = .06 + i * .115
                box('院门条', (.022, .022, .95), (x0 + r * math.cos(a), y - r * math.sin(a), .58), s.sash, 0)
            for z in (.16, 1.0):
                box('院门框', (1.02, .035, .05), (x0 + .52 * math.cos(a), y - .52 * math.sin(a), z), s.sash, 0, (0, 0, -a))
        for i in range(q.randrange(1, 4)):
            s.pot(s.main, q.uniform(g1 + .4, max(g1 + .5, W / 2 - .3)), y - s.main.d / 2 - .38)


def _shed(s, h, m, pitch=.15, over=.35, hi=1):
    """单坡屋面：hi=1 前高后低。墙顶补成斜的，屋面是一块带檐口的薄板"""
    W, D = s.w / 2, s.d / 2
    r = s.d * pitch
    V = [(-W, -D * hi, h - .02), (W, -D * hi, h - .02), (W, D * hi, h - .02), (-W, D * hi, h - .02), (W, D * hi, h + r), (-W, D * hi, h + r)]
    me = bpy.data.meshes.new('坡墙')
    me.from_pydata(V, [], [(3, 2, 4, 5), (0, 3, 5), (1, 4, 2), (0, 5, 4, 1), (0, 1, 2, 3)])
    bm = bmesh.new()
    bm.from_mesh(me), bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]), bm.to_mesh(me), bm.free()
    obj('坡墙', me, s.wall, smooth=False)
    a, L = math.atan(pitch) * hi, (s.d + over * 2) / math.cos(math.atan(pitch))
    box('单坡屋面', (s.w + over * 2, L, .11), (0, 0, h + r / 2 + .07), m, .012, (a, 0, 0))
    if not isinstance(s, FarHouse):
        c, sn = math.cos(a), math.sin(a)
        for x in np.arange(-W - over + .12, W + over, .45 if s.w < 14 else .9):
            box('屋面筋', (.035, L, .035), (float(x), -sn * .07, h + r / 2 + .07 + c * .07), m, 0, (a, 0, 0))
    box('檐沟', (s.w + over * 2, .12, .10), (0, -(D + over + .05) * hi, h - over * pitch + .04), 'white_paint', .02)
    return h + r + .1


House.shed = _shed


def _stairs(s, h, floors, z0=.35):
    """外楼梯：贴着西侧墙一层一折，直到顶层；平台、踏步、梁、扶手"""
    L, n = min(h.d - 1.6, 4.3), 14 if not s.far else 7
    x = h.w / 2 + .56
    for f in range(floors - 1):
        up, za = (-1 if f % 2 == 0 else 1), (z0 if f else .05) + f * FH
        dz = z0 + (f + 1) * FH - za
        P = lambda k: (x, -up * L / 2 + up * L * k, za + dz * k)
        for i in range(n):
            _, y, z = P((i + 1) / n)
            box('踏步', (.96, L / n + .03, .05), (x, y - up * L / n / 2, z - .02), 'deck_gray', 0)
        a, ln = math.atan2(dz, L) * up, math.hypot(L, dz)
        for k in (-.48, .48):
            box('楼梯梁', (.05, ln, .22), (x + k, 0, za + dz / 2 - .10), 'gray_paint', 0, (a, 0, 0))
        T = [np.array([(x + .48, P(0)[1], za + .95 + q_), (x + .48, P(1)[1], za + dz + .95 + q_)]) for q_ in (0, -.42)]
        T += [np.array([(x + .48, P(k)[1], P(k)[2]), (x + .48, P(k)[1], P(k)[2] + .95)]) for k in np.linspace(0, 1, 9 if not s.far else 4)]
        y1, zt = up * (L / 2 + .55), za + dz
        box('平台', (1.04, 1.15, .12), (x, y1, zt - .06), 'concrete', 0)
        T += [np.array([(x + .48, up * L / 2, zt + e), (x + .48, up * (L / 2 + 1.1), zt + e), (x - .5, up * (L / 2 + 1.1), zt + e)]) for e in (.95, .5)]
        T += [np.array([(x + .48, up * (L / 2 + 1.1), zt), (x + .48, up * (L / 2 + 1.1), zt + .95)])]
        obj('楼梯扶手', tube_mesh('楼梯扶手', T, .022, 6), 'gray_paint')
        for k in (0, 1):
            box('楼梯柱', (.09, .09, zt + .6), (x + .44, up * (L / 2 + .1 + k * .95), zt / 2 - .35), 'gray_paint', 0)
        h.pane('w', [(up * (L / 2 + .45), zt + 1.05, .86, 2.05)], 'sash_brown', .03)
        h.bar('w', up * (L / 2 + .45), zt + 2.12, 1.0, .06, .10, s.sash, .03)


def villa(name, x, y, z, w, d, yaw, floors, wall, roof, seed, far=False, front='s'):
    """一栋海边民居。w×d 是占地，正面朝 front；同样的参数每次长得一样。roof=None 是平顶"""
    if front in 'we':
        w, d = d, w
    yaw += {'s': 0, 'n': math.pi, 'w': -math.pi / 2, 'e': math.pi / 2}[front]
    s = _Villa(name, w, d, floors, wall, roof, seed, far)
    q, z0 = s.q, .35
    yard = min(1.5, d * .16) if d > 6.5 and w > 5 else 0.                      # 正面留一条院子，围墙落在占地边上
    D, oy = d - yard, -yard / 2
    HT = lambda n: z0 + n * FH
    area = w * d

    if floors == 1 or area < 42:                                               # 平房、仓库
        def f(h):
            H = HT(1) - .25
            h.body(H)
            if area < 24 and q.random() < .6:
                h.bar('s', 0, 1.28, min(w - .7, 2.7), 2.3, .05, 'shutter', .02), h.bar('s', 0, 2.52, min(w - .5, 3.0), .22, .16, s.trim, .06)
                s.openings(h, 'w', D, 0, z0)
            else:
                t = q.choice((-1, 1)) * (w / 2 - 1.05)
                s.porch(h, t)
                s.openings(h, 's', w, 0, z0, [(t - 1.0, t + 1.0)], True, w > 5)
                for face, L in (('w', D), ('e', D), ('n', w)):
                    s.openings(h, face, L, 0, z0)
                s.utility(h, q.choice('we'), D, 1)
            s.dress(h, H, 1)
            tp = s.top(h, H, roof)
            if not far and q.random() < .6:
                h.antenna(w * .2, 0, tp - .15)
        s.vol(w, D, 0, oy, 0, wall, f)
        if yard:
            s.fence(w, d / 2 - .1, 0)
        return s.main.done(x, y, z, yaw)

    kind = 'apt' if floors >= 3 and w > 6.5 else q.choice(('step', 'plain', 'wing', 'cube', 'bay', 'wing', 'step')) if w > 6 else q.choice(('plain', 'step', 'bay'))
    side = q.choice((-1, 1))
    gate = side * (w / 2 - 1.5) * q.uniform(.5, 1.)

    if kind == 'apt':                                                          # 三层公寓：一侧外楼梯，每层通长阳台分户
        W = w - 1.15
        def f(h):
            H = HT(floors)
            h.body(H)
            n = max(1, round(W / 5.2))
            for fl in range(floors):
                for i in range(n):
                    t, u = -W / 2 + W * (i + .5) / n, W / n
                    if fl == 0 and i == 0:
                        s.porch(h, t)
                        continue
                    h.win('s', t - u * .17, HT(fl) + 1.06, min(u * .40, 2.4), 2.02, s.lit(), 2, False)
                    h.win('s', t + u * .27, HT(fl) + 1.45, min(u * .26, 1.3), 1.12, s.lit(), 2)
                    if fl:
                        h.balcony('s', t, HT(fl), u - .16, 1.10, (None, 'frosted', s.wall2)[seed % 3], 'white_paint' if seed % 2 else 'sash_brown')
                        if not far:
                            h.ac('s', t + u * .30, HT(fl) + .02)
                            if q.random() < .55:
                                s.laundry(h, 's', t - u * .1, HT(fl) + 1.92, u * .5, .75)
                s.openings(h, 'n', W, fl, HT(fl)), s.openings(h, 'e', D, fl, HT(fl))
            s.dress(h, H, floors), _stairs(s, h, floors), s.utility(h, 'e', D, floors)
            tp = s.top(h, H, roof)
            if not far:
                h.antenna(-W * .25, 0, H + .4), s.dish(W * .3, D * .3, H + .95)
                if roof is None:                                               # 屋顶水箱
                    box('水箱', (1.6, 1.3, 1.2), (0, -D * .2, H + 1.35), 'cream_paint', .03), box('水箱架', (1.7, 1.4, .30), (0, -D * .2, H + .60), 'galv_dark', 0)
        s.vol(W, D, -.57, oy, 0, wall, f)
        if yard:
            s.fence(w, d / 2 - .1, gate * .6)
        return s.main.done(x, y, z, yaw)

    # 两层（或三层窄楼）
    def ground(h, W, DD, door_t, top_h):
        h.body(top_h)
        s.porch(h, door_t)
        s.openings(h, 's', W, 0, z0, [(door_t - 1.05, door_t + 1.05)], True, q.random() < .7)
        for face, L in (('w', DD), ('e', DD), ('n', W)):
            s.openings(h, face, L, 0, z0)

    def upper(h, W, DD, a, b, big=True):
        for fl in range(a, b):
            for face, L in (('s', W), ('w', DD), ('e', DD), ('n', W)):
                s.openings(h, face, L, fl, HT(fl), (), face == 's', big)

    def roof_bits(h, tp, W, DD):
        if far:
            return
        r = q.random()
        if r < .55:
            h.antenna(-W * .22, 0, tp - .15)
        if r > .4:
            s.dish(W * .5 + .12, -DD * .2, HT(floors) - .5)

    H = HT(floors)
    if kind in ('plain', 'bay'):
        def f(h):
            t = side * (w / 2 - 1.25)
            ground(h, w, D, t, H), upper(h, w, D, 1, floors)
            s.dress(h, H, floors)
            bw = w * q.uniform(.45, .75)
            for fl in range(1, floors):
                if kind == 'plain' or fl > 1:
                    h.balcony('s', -side * (w - bw) / 2 * .9, HT(fl), bw, 1.0, q.choice((None, s.wall2, 'frosted', None)), q.choice(('white_paint', 'sash_silver', 'rust_white')))
                    if not far and q.random() < .6:
                        s.laundry(h, 's', -side * (w - bw) / 2 * .9, HT(fl) + 1.92, bw * .6, .70)
            s.utility(h, 'w' if side < 0 else 'e', D, floors), roof_bits(h, s.top(h, H, roof), w, D)
        s.vol(w, D, 0, oy, 0, wall, f)
        if kind == 'bay':                                                      # 二层凸窗：挑出的小体块，三面开窗、自己的小屋顶
            bw = min(2.7, w * .42)
            def g(h):
                box('凸窗', (h.w, h.d, 2.25), (0, 0, 1.12), h.wall, .012), box('凸窗底', (h.w + .08, h.d + .06, .10), (0, 0, -.02), s.trim, .012), box('凸窗顶', (h.w + .24, h.d + .20, .12), (0, .04, 2.30), roof or 'sash_silver', .015)
                h.win('s', 0, 1.22, h.w - .42, 1.35, s.lit(), 3)
                h.win('w', .06, 1.22, h.d - .36, 1.35, s.lit(), 1), h.win('e', .06, 1.22, h.d - .36, 1.35, s.lit(), 1)
            s.vol(bw, .85, -side * w * .22, oy + D / 2 + .36, HT(1) + .02, s.wall2, g)
    elif kind == 'step':                                                       # 退台：二层往后收，前面是露台
        back = min(D * .32, 2.6)
        D2, w2 = D - back, w if q.random() < .5 else w * .84
        def f(h):
            h1 = HT(floors - 1)
            ground(h, w, D, side * (w / 2 - 1.25), h1)
            upper(h, w, D, 1, floors - 1)
            s.dress(h, h1, floors - 1)
            h.flat_roof(h1 - .42 + .26)
            T = [np.array([h.at('w', D / 2 - back, h1 + e, -.09), h.at('s', w / 2 - .09, h1 + e, -.09), h.at('s', -w / 2 + .09, h1 + e, -.09), h.at('e', D / 2 - back, h1 + e, -.09)]) for e in (.98, .62)]
            T += [np.array([h.at('s', k, h1 + .2, -.09), h.at('s', k, h1 + .98, -.09)]) for k in np.arange(-w / 2 + .09, w / 2, .9 if not far else 1.8)]
            obj('露台栏杆', tube_mesh('露台栏杆', T, .020, 6), 'sash_silver')
            s.utility(h, 'w' if side < 0 else 'e', D, 1)
            if not far:
                s.laundry(h, 's', -side * w * .15, h1 + 1.85, min(w * .5, 3.2), -back * .55)
                for k in (-1, 1):
                    a = h.at('s', -side * w * .15 + k * min(w * .25, 1.6), h1, -back * .55)
                    tube('晒衣架', [a, (a[0], a[1], h1 + 1.9)], .018, 'galv_dark')
        s.vol(w, D, 0, oy, 0, wall, f)
        def g(h):
            box('二层', (h.w, h.d, FH + .02), (0, 0, FH / 2), h.wall, .012)
            for face, L in (('s', h.w), ('w', h.d), ('e', h.d), ('n', h.w)):
                s.openings(h, face, L, 1, 0, (), face == 's', True)
            h.pipe('s', h.w / 2 - .2, .1, FH - .05)
            s.top(h, FH, roof)
            if not far:
                h.ac('e', 0, .02)
        s.vol(w2, D2, -(w - w2) / 2 * side, oy - back / 2, HT(floors - 1), s.wall2, g)
    elif kind == 'wing':                                                       # 主楼 + 单层附属（车库或起居间），附属的墙和屋顶另选
        W1 = w * q.uniform(.60, .70)
        W2, D2 = w - W1 + .02, D * q.uniform(.62, .85)
        def f(h):
            ground(h, W1, D, side * (W1 / 2 - 1.2) * -1, H), upper(h, W1, D, 1, floors), s.dress(h, H, floors)
            bw = W1 * .7
            h.balcony('s', side * W1 * .1, HT(1), bw, 1.05, q.choice((None, s.wall2, None)), 'white_paint')
            if not far and q.random() < .6:
                s.laundry(h, 's', side * W1 * .1, HT(1) + 1.92, bw * .6, .70)
            s.utility(h, 'n', W1, floors), roof_bits(h, s.top(h, H, roof), W1, D)
        s.vol(W1, D, -side * (w - W1) / 2, oy, 0, wall, f)
        def g(h):
            hh = HT(1) - .15
            h.body(hh)
            if W2 > 2.9 and q.random() < .6:                                   # 车库卷帘
                h.bar('s', 0, 1.22, W2 - .6, 2.2, .05, 'shutter', .02), h.bar('s', 0, 2.42, W2 - .4, .24, .18, s.trim, .07)
            else:
                h.win('s', 0, z0 + 1.06, min(W2 - .6, 2.5), 2.02, s.lit(), 2, True, True)
            s.openings(h, 'w' if side > 0 else 'e', D2, 0, z0), h.pipe('n', 0, .2, hh)
            h.shed(hh, roof or 'roof_metal', .14, .25, -1) if roof else h.flat_roof(hh)
        s.vol(W2, D2, side * (w - W2) / 2, oy - (D - D2) / 2 * q.choice((1, .3)), 0, s.wall2, g)
    else:                                                                      # 方盒子：两个错开的体块，二层挑出盖住门口
        o1, o2 = min(1.1, D * .14), w * q.uniform(.10, .2)
        def f(h):
            ground(h, w - o2, D - o1, side * (w / 2 - 1.6), HT(floors - 1) + .02), s.dress(h, HT(floors - 1), floors - 1), s.utility(h, 'n', w - o2, 1), upper(h, w - o2, D - o1, 1, floors - 1)
            box('露台边', (h.w + .06, h.d + .06, .30), (0, 0, HT(floors - 1) + .02), s.trim, .012)
        s.vol(w - o2, D - o1, -side * o2 / 2, oy - o1 / 2, 0, wall, f)
        def g(h):
            box('二层', (h.w, h.d, FH), (0, 0, FH / 2), h.wall, .012), box('挑板底', (h.w - .1, h.d - .1, .04), (0, 0, -.02), 'white_paint', 0)
            for face, L in (('s', h.w), ('w', h.d), ('e', h.d), ('n', h.w)):
                s.openings(h, face, L, 1, 0, (), face == 's', True)
            h.balcony('s', -side * h.w * .18, .02, h.w * .5, .95, q.choice(('frosted', h.wall, None)), 'sash_silver')
            h.pipe('n', h.w / 2 - .2, .1, FH)
            s.top(h, FH, None if q.random() < .7 else roof)
            if not far:
                s.dish(-h.w * .3, 0, FH + .95)
        s.vol(w * .86, D, side * w * .07, oy, HT(floors - 1) + .04, s.wall2, g)
    if yard:
        s.fence(w, d / 2 - .1, gate)
    return s.main.done(x, y, z, yaw)
