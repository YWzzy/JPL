"""蓝调时刻的天空、远岛、海。海面是两层频谱海浪叠加，网格按镜头远近疏密分布。"""
import math

import bpy
import numpy as np

import kit
from kit import *
from kit import G

GR = 9.81


class W(G):
    def __init__(s, world):
        s.t, s.cache = world.node_tree, {}
        s.t.nodes.clear()
        s.P = s.n('ShaderNodeTexCoord').outputs[0]


def build_world(strength=1.0):
    w = bpy.data.worlds.new('天空')
    bpy.context.scene.world = w
    w.use_nodes = True
    g = W(w)
    x, y, z = g.xyz()
    az = g.mul(g.m2('ARCTAN2', x, y), 57.2958)                       # 0 = 正对海，正 = 往西
    el = g.mul(g.m2('ARCSINE', z), 57.2958)
    lp = g.n('ShaderNodeLightPath').outputs
    el = g.add(el, g.mul(lp[3], 13.))                                # 浪尖都斜着，倒影取的是更高处的天
    e = g.m2('DIVIDE', g.m2('SQRT', g.m2('MAXIMUM', el, 0.)), 9.4868)   # 开方，低空给足分辨率
    p = lambda d: math.sqrt(d) / 9.4868
    west = g.ramp(e, [(0, '#d79a8a'), (p(.7), '#cf9494'), (p(1.8), '#b793a8'), (p(3.6), '#a29fc0'), (p(7), '#98acd2'), (p(12), '#84a2d3'), (p(25), '#6388c6'), (p(50), '#3f66ab'), (1, '#2c4f94')])
    east = g.ramp(e, [(0, '#846583'), (p(.7), '#7c678d'), (p(1.8), '#6f6ea0'), (p(3.6), '#5674b0'), (p(7), '#3c68b5'), (p(12), '#3463b4'), (p(25), '#2f5cad'), (p(50), '#28509c'), (1, '#24478c')])
    f = g.ss(g.m2('COSINE', g.mul(g.sub(az, 58.), .0174533)), .12, .93)
    c = g.mix(f, east, west)
    # 高空薄云：顺风拉长的亮丝
    hz = g.m2('SQRT', g.add(g.add(g.mul(x, x), g.mul(y, y)), 1e-6))
    ux, uy = g.m2('DIVIDE', x, hz), g.m2('DIVIDE', y, hz)          # 水平方向单位向量，绕一圈没有接缝
    v = g.vec(g.mul(ux, 2.6), g.add(g.mul(uy, 2.6), 3.7), g.mul(el, .22))
    th = g.noise(1., 8, .58, v, .6)
    c = g.mix(g.mul(g.ss(th, .46, .74), g.mul(g.ss(el, 3.5, 8.), .42)), c, g.mix(f, '#6f93d2', '#b9c6e2'))
    c = g.mix(g.mul(g.ss(th, .50, .30), g.mul(g.ss(el, 3., 8.), .22)), c, '#2b4f9c')
    # 低空云带：贴着海平线上方 1.5–6 度的深蓝云
    v = g.vec(g.add(g.mul(ux, 4.9), 1.9), g.add(g.mul(uy, 4.9), 5.2), g.mul(el, .62))
    n = g.noise(1., 9, .57, v, .35)
    band = g.mul(g.ss(el, .9, 2.2), g.ss(el, 6.6, 3.2))
    side = g.ss(az, -24., 2., .72, 1.)
    d = g.ss(g.add(g.mul(n, side), g.mul(band, .19)), .545, .66)
    d = g.mul(d, band)
    cc = g.mix(g.ss(g.sub(n, .1), .40, .62), g.mix(f, '#4d5688', '#7a7199'), g.mix(f, '#1d3a72', '#223f76'))
    c = g.mix(g.mul(d, .96), c, cc)
    c = g.mix(g.ss(el, -.02, -.6), c, '#143a72')
    c = g.mix(lp[2], c, g.mix(1., c, (.90, .70, .72), 'MULTIPLY'))
    c = g.mix(lp[3], c, g.mix(1., c, (.36, .62, .80), 'MULTIPLY'))      # 倒影比天空本身暗、偏蓝（对着原片量的）
    s = g.n('ShaderNodeBackground', {0: c, 1: g.mf(lp[2], strength, strength * 3.5)}).outputs[0]
    g.n('ShaderNodeOutputWorld', {0: s})
    w.cycles.sampling_method = 'MANUAL'
    w.cycles.sample_map_resolution = 1024
    return w


# ---------- 海浪 ----------
class Waves:
    def __init__(s, L, N, hs, wind, seed, lo=0.):
        s.L, s.N = L, N
        r = np.random.default_rng(seed)
        k = 2 * np.pi * np.fft.fftfreq(N, L / N)
        s.kx, s.ky = np.meshgrid(k, k)
        s.k = np.hypot(s.kx, s.ky)
        s.k[0, 0] = 1e-6
        Lw = wind * wind / GR
        cosf = (s.kx * .30 - s.ky * .954) / s.k                       # 浪从外海往岸边推
        ph = np.exp(-1 / (s.k * Lw) ** 2) / s.k ** 4 * (.18 + .82 * np.clip(cosf, 0, 1) ** 2) * np.exp(-(s.k * .02) ** 2)
        ph[s.k < lo] = 0
        ph[0, 0] = 0
        s.h0 = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * np.sqrt(ph)
        s.w = np.sqrt(GR * s.k)
        s.h0 *= hs / 4 / np.real(np.fft.ifft2(s.h0)).std() * .7071

    def at(s, t, chop=1.):
        ji = np.roll(np.flip(s.h0, (0, 1)), 1, (0, 1))
        h = s.h0 * np.exp(1j * s.w * t) + np.conj(ji) * np.exp(-1j * s.w * t)
        f = lambda q: np.real(np.fft.ifft2(q)).astype(np.float32)
        return f(h), f(1j * s.kx / s.k * h) * -chop, f(1j * s.ky / s.k * h) * -chop

    def sample(s, F, x, y):
        u, v = x / s.L * s.N, y / s.L * s.N
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = (u - i).astype(np.float32), (v - j).astype(np.float32)
        i0, i1, j0, j1 = i % s.N, (i + 1) % s.N, j % s.N, (j + 1) % s.N
        return [(q[j0, i0] * (1 - a) + q[j0, i1] * a) * (1 - b) + (q[j1, i0] * (1 - a) + q[j1, i1] * a) * b for q in F]


SEA_ = {}


def build_sea(cam=(0, -28), rows=900, cols=1000, half=34.):
    use('海')
    d = np.geomspace(66, 9000, rows)
    a = np.radians(np.interp(np.linspace(0, 1, cols), [0, .13, .87, 1], [-78, -half, half, 78]))
    D, A = np.meshgrid(d, a, indexing='ij')
    X, Y = cam[0] + D * np.tan(A), cam[1] + D
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing='ij')
    F = np.stack([i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j], -1).reshape(-1, 4)
    me = np_mesh('海面', np.stack([X, Y, np.full_like(X, SEA)], -1).reshape(-1, 3), F)
    me.attributes.new('foam', 'FLOAT', 'POINT')
    o = obj('海面', me, water())
    SEA_.update(o=o, X=X, Y=Y, D=D, W=[(Waves(210., 512, .40, 6.5, 3), 900., 3500.), (Waves(43., 512, .12, 4., 5, .5), 220., 900.)])
    sea_at(0.)
    return o


def sea_at(t):
    if not SEA_:
        return
    X, Y, D = SEA_['X'], SEA_['Y'], SEA_['D']
    H, DX, DY = np.full_like(X, SEA), np.zeros_like(X), np.zeros_like(X)
    for w, n0, n1 in SEA_['W']:
        k = np.clip((n1 - D) / (n1 - n0), 0, 1)
        h, dx, dy = w.sample(w.at(t), X, Y)
        H += h * k
        DX += dx * k
        DY += dy * k
    # 近岸卷浪：每 9 秒一道，走到水浅处抬高、破碎
    s = Y + 3.5 * np.sin(X * .045) + 2 * np.sin(X * .11 + 1.3)
    foam = np.zeros_like(X)
    for q in range(4):
        c = 62 + (q * 21 - t * 2.6) % 84
        near = np.clip((112 - c) / 40, 0, 1)
        g = np.exp(-((s - c) / 2.1) ** 2)
        H += g * near * .75
        foam += np.clip((80 - c) / 16, 0, 1) * np.exp(-np.clip(s - c + 1, 0, None) / 6.) * (s > c - 1.6)
    crest = np.gradient(DX, axis=1) / np.maximum(np.gradient(X, axis=1), 1e-3)
    me = SEA_['o'].data
    me.vertices.foreach_set('co', np.stack([X + DX, Y + DY, H], -1).astype(np.float32).ravel())
    me.attributes['foam'].data.foreach_set('value', np.clip(foam + np.clip(-crest * 2 - .75, 0, .5), 0, 1).astype(np.float32).ravel())
    me.update()


def water():
    g = G('海水')
    fo = g.n('ShaderNodeAttribute', attribute_name='foam').outputs[2]
    ds = g.n('ShaderNodeCameraData').outputs[2]
    far = g.ss(ds, 80., 1500.)
    r1 = g.noise(1.15, 5, .62, g.scale(None, (.55, 1.25, 1)), .4)
    r2 = g.noise(.085, 5, .6, g.scale(None, (.4, 1.2, 1)), .3)
    r3 = g.noise(.011, 4, .55, g.scale(None, (.30, 1.6, 1)))        # 风带：一条条深浅
    h = g.add(g.mul(r1, g.mf(far, .16, .0)), g.mul(r2, g.mf(far, .40, 1.1)))
    nr = g.bump(h, 1., .85)
    c = g.mix(g.ss(r3, .35, .68), '#062c5c', '#093b74')
    lace = g.ss(g.vor(.9, g.vec(g.xyz()[0], g.mul(g.xyz()[1], 1.6), g.mul(g.noise(.8, 4), 1.2)), 'DISTANCE_TO_EDGE'), .16, .02)
    f = g.mul(fo, g.mf(g.ss(fo, .35, .9), lace, g.ss(g.noise(2.5, 6, .7), .28, .5)))
    c = g.mix(f, c, '#d2cdc6')
    ro = g.mf(f, g.add(g.mf(far, .07, .24), g.mul(r3, .08)), .75)
    s = g.bsdf(c, ro, nrm=nr, ior=1.333, spec=.5)
    g.put(s.node.inputs[15], g.mix(f, (.10, .50, .86), (.6, .6, .6)))
    return g.out(s)


def island():
    """伊豆大岛的剪影，放在 7 公里处按视角缩放：宽约 10.7 度，高出海平线约 0.8 度"""
    d = 7000.
    cx, w, hh = d * math.tan(math.radians(6.2)), d * .188, d * .0148
    u = np.linspace(0, 1, 220)
    base = np.interp(u, [0, .03, .12, .24, .30, .40, .50, .57, .66, .74, .83, .91, .97, 1], [0, .16, .24, .36, .62, .88, .92, 1., .95, .84, .76, .60, .22, 0])
    r = np.random.default_rng(5)
    nz = sum(np.interp(u, np.linspace(0, 1, 9 * 2 ** k), r.uniform(-1, 1, 9 * 2 ** k)) * .045 / 1.7 ** k for k in range(5))
    top = SEA + np.clip(base + nz * (base > .05), 0, None) * hh
    V = [(cx + (q - .5) * w, d, z) for q, z in zip(u, top)] + [(cx + (q - .5) * w, d, SEA - 30) for q in u]
    n = len(u)
    obj('远岛', np_mesh('远岛', V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), 'far_land')
    # 海平线上的货轮
    X, Y = -3500 * math.tan(math.radians(2.3)), 3500
    box('货轮船身', (46, 6, 5), (X, Y, SEA + 3), 'steel_black', 0)
    box('货轮船楼', (7, 5, 7), (X + 17, Y, SEA + 8), 'steel_black', 0)
    box('货轮桅', (1.2, 1, 6), (X - 6, Y, SEA + 7), 'steel_black', 0)


def ridge(name, az0, az1, d, prof, m, seed, rough=.10):
    """远处山体剪影。prof: [(0..1, 高度米)…]"""
    n = 260
    u = np.linspace(0, 1, n)
    h = np.interp(u, *zip(*prof))
    r = np.random.default_rng(seed)
    h = h * (1 + sum(np.interp(u, np.linspace(0, 1, 12 * 2 ** k), r.uniform(-1, 1, 12 * 2 ** k)) * rough / 1.6 ** k for k in range(5)))
    a = np.radians(az0 + (az1 - az0) * u)
    P = [(d * math.sin(t), d * math.cos(t)) for t in a]
    V = [(x, y, SEA + max(q, 0)) for (x, y), q in zip(P, h)] + [(x, y, SEA - 25) for x, y in P]
    obj(name, np_mesh(name, V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), m)
    return P, h


def coast():
    use('远岸')
    r = np.random.default_rng(21)
    P, h = ridge('江之岛', 57, 75, 2150, [(0, 0), (.04, 14), (.10, 44), (.22, 58), (.40, 60), (.55, 57), (.68, 52), (.76, 26), (.80, 9), (.84, 26), (.92, 20), (.97, 7), (1, 3)], 'far_near', 3, .07)
    k = 118                                                                   # 灯塔（海蜡烛）
    x, y = P[k]
    lathe('海蜡烛', [(3.2, 0), (2.6, 22), (2.4, 34), (6.2, 38), (6.0, 44), (3.0, 46), (2.2, 52), (0, 58)], 'far_near', (x, y, SEA + h[k] - 6), n=20)
    ridge('江之岛桥', 75, 88, 1900, [(0, 6), (.5, 7), (1, 6)], 'far_near', 4, .02)
    ridge('小动岬', 80, 90, 900, [(0, 0), (.1, 16), (.5, 26), (.9, 24), (1, 20)], 'far_near', 5, .15)
    ridge('箱根', 78, 100, 30000, [(0, 0), (.15, 350), (.35, 800), (.55, 1100), (.8, 900), (1, 700)], 'far_land', 6, .08)
    ridge('稻村崎', -90, -71, 2300, [(0, 90), (.35, 75), (.6, 62), (.85, 48), (.95, 30), (1, 0)], 'far_near', 7, .12)
    ridge('三浦', -84, -42, 15000, [(0, 200), (.2, 230), (.45, 160), (.7, 120), (.9, 60), (1, 0)], 'far_land', 8, .10)
    V = []                                                                    # 岸边零星灯火
    for (a0, a1, d, hh, n) in ((60, 74, 2140, 9, 60), (-89, -73, 2280, 14, 70), (-82, -50, 14900, 30, 60), (82, 90, 890, 8, 24)):
        for _ in range(n):
            t = math.radians(r.uniform(a0, a1))
            z = SEA + abs(r.normal(2.5, hh * .4)) * (6 if d > 9000 else 1)
            V.append((d * .995 * math.sin(t), d * .995 * math.cos(t), z, d / 2200 * r.uniform(.5, 1.1)))
    vv, ff = [], []
    for x, y, z, s in V:
        b = len(vv)
        t = math.atan2(x, y)
        for q, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vv.append((x + q * s * math.cos(t), y - q * s * math.sin(t), z + w * s))
        ff.append((b, b + 1, b + 2, b + 3))
    obj('岸灯', np_mesh('岸灯', vv, ff, smooth=False), 'far_light')


def build(cam=(0, -28), quality=1.):
    build_world()
    build_sea(cam, int(900 * quality), int(1000 * quality))
    island()
    coast()
