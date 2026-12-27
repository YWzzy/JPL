"""能走进去的三栋：便利店、BLUE DOORS 咖啡店、米色木板民房。每栋在自己的坐标里搭：原点是地面中心，+Y 朝海。
集合名就是角色：shell 外壳、inside 室内、pane 玻璃、leaf0… 会动的门扇、goods 印刷品。碰撞、门、灯、座位一起记在 B 里。"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import goods
import kit
import mats  # noqa
from jhouse import House
from kit import G, MATS, R, box, coll, cyl, lathe, mat, np_mesh, obj, text, tube_mesh, use
from lights import lamp

PI = math.pi
SEA = (PI / 2, 0, PI)                                                          # 字朝海
SHIFT = (-529.1, 31.5, -3.15)                                                  # 和 route.B_SHIFT 一致
B = {}
ATLAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../风过青湾/网页预览/public/assets/kamakura/goods_c.webp')


def flat(key, zh, a, b, rough, sc=3.):
    @mat
    def f():
        g = G(zh)
        return g.out(g.bsdf(g.mix(g.noise(sc, 3), a, b), rough))
    MATS[key] = f


for q in (('in_wall', '室内白墙', '#d9d5ca', '#e2dfd5', .8), ('in_cream', '室内米墙', '#cfc4ab', '#d9cfb8', .8), ('in_tile', '室内地砖', '#c9c7c0', '#d3d1ca', .25), ('in_floor', '木地板', '#8a6440', '#a47a50', .35), ('in_wood', '室内木纹', '#8f6a44', '#a98258', .45), ('in_dark', '室内深木', '#3d2a1c', '#523a28', .45),
          ('in_ceil', '吊顶板', '#dcdad3', '#e4e2dc', .9), ('sofa', '布面', '#6d7a80', '#7e8b90', .95), ('linen', '布面白', '#d9d3c6', '#e6e1d6', .95), ('denim', '布面蓝', '#34506c', '#43627f', .95), ('bath', '卫浴砖', '#d3dadb', '#dfe5e5', .25), ('tatami', '榻榻米', '#a8a066', '#bab27a', .85),
          ('in_blue', '室内蓝漆', '#1f4f8c', '#285c9c', .4), ('in_white', '室内白漆', '#d6d5d0', '#dfded9', .35), ('in_gray', '室内灰漆', '#6f7476', '#7c8183', .4), ('in_black', '室内黑漆', '#17181a', '#1f2022', .35), ('steel_in', '室内不锈钢', '#a3a7a9', '#b4b8ba', .25), ('surf1', '冲浪板黄', '#e8c25a', '#efcf72', .2), ('surf2', '冲浪板青', '#5aa8a8', '#6ab8b4', .2),
          ('plant', '盆栽叶', '#2f5a28', '#4c7c38', .5)):
    flat(*q)


@mat
def panel_on():
    g = G('天花灯')
    return g.out(g.bsdf('#ffffff', .5, em=kit.lin('#fff6e6'), ems=1.6))


@mat
def bulb_on():
    g = G('吊灯泡')
    return g.out(g.bsdf('#ffffff', .5, em=kit.lin('#ffcf8a'), ems=1.8))


@mat
def clear():
    g = G('清玻璃')
    return g.out(g.bsdf('#dfeae8', .05, alpha=.07))


@mat
def printed():
    """印刷：图集 × 每个零件自己的底色"""
    g = G('印刷')
    c = g.img(ATLAS, g.n('ShaderNodeUVMap').outputs[0], nc=False)[0]
    return g.out(g.bsdf(g.n('ShaderNodeVectorMath', {0: c, 1: g.n('ShaderNodeAttribute', attribute_name='tint').outputs[0]}, operation='MULTIPLY').outputs[0], .4))


class Goods:
    """印刷零件攒成一张网格：位置、uv、底色"""
    def __init__(s):
        s.V, s.F, s.U, s.T, s.n, s.cache, s.K = [], [], [], [], 0, {}, []

    def put(s, tpl, loc, yaw=0., tilt=0., sc=1., row=None):
        """row：架上第几排（0 最外）；给了它就只留看得见的面"""
        V, F, U, T = tpl
        c, q, ct, st = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)
        P = V * sc
        y, z = P[:, 1] * ct - P[:, 2] * st, P[:, 1] * st + P[:, 2] * ct        # 先绕 x 倾，再绕 z 转
        s.V.append(np.stack([P[:, 0] * c - y * q + loc[0], P[:, 0] * q + y * c + loc[1], z + loc[2]], 1))
        s.F.append(F + s.n), s.U.append(U), s.T.append(T)
        A_, B_, C_ = (s.V[-1][F[:, i]] for i in range(3))
        nr = np.cross(B_ - A_, C_ - A_)
        ln = np.linalg.norm(nr, axis=1)
        nr = nr / np.maximum(ln, 1e-12)[:, None]
        s.K.append((ln > 1e-9) & (row is None or ((nr[:, 2] > -.7) & (nr[:, 0] * -q + nr[:, 1] * c > -.35) & (row == 0))))
        s.n += len(V)

    def get(s, key, make):
        if key not in s.cache:
            s.cache[key] = make()
        return s.cache[key]

    def done(s):
        me = np_mesh('印刷品', np.concatenate(s.V), np.concatenate(s.F)[np.concatenate(s.K)], np.concatenate(s.U), smooth=True)
        me.set_sharp_from_angle(angle=math.radians(40))
        o = obj('印刷品', me, 'printed')
        a = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
        t = np.concatenate(s.T)
        a.data.foreach_set('color', np.concatenate([t, np.ones((len(t), 1))], 1).ravel())
        return o


GD = Goods()
TUBES = [(-6.9 + i * 2.75, y, .95, .12) for i in range(6) for y in (3.9, 1.35, -1.0, -3.35)]   # 便利店天花灯带，网页里地砖要映出来


def tpl(parts):
    """[(点, 四边面, uv, 底色)] → 三角网格模板"""
    V, F, U, T, n = [], [], [], [], 0
    for v, f, u, t in parts:
        f = np.asarray(f)
        f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) if f.shape[1] == 4 else f
        V.append(np.asarray(v, float)), F.append(f + n), U.append(np.asarray(u, float)), T.append(np.tile(kit.lin(t)[:3], (len(v), 1)))
        n += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(T)


def turn(prof, cell, z0, z1, body, cap='#e8e8e4', n=9, zc=None):
    """回转体：z0–z1 这段包标签，其余用底色；zc 以上是盖子"""
    out = []
    for (r0, a), (r1, b) in zip(prof, prof[1:]):
        lab = cell is not None and a >= z0 - 1e-6 and b <= z1 + 1e-6 and b > a
        an = np.linspace(0, math.tau, n + 1) + PI / 2
        v = [(r * math.cos(t), r * math.sin(t), z) for r, z in ((r0, a), (r1, b)) for t in an]
        u = [goods.uv(cell, k / n, (z - z0) / (z1 - z0)) if lab else goods.uv('白', .5, .5) for z in (a, b) for k in range(n + 1)]
        out.append((v, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], u, '#ffffff' if lab else cap if zc is not None and a >= zc else body))
    return tpl(out)


def crate(w, d, h, front=None, body='#ffffff', top=None, sides=None):
    """方盒：正面朝 +Y，各面可以各印各的"""
    x, y = w / 2, d / 2
    Q = {'f': [(x, y, 0), (-x, y, 0), (-x, y, h), (x, y, h)], 'b': [(-x, -y, 0), (x, -y, 0), (x, -y, h), (-x, -y, h)], 'l': [(-x, y, 0), (-x, -y, 0), (-x, -y, h), (-x, y, h)], 'r': [(x, -y, 0), (x, y, 0), (x, y, h), (x, -y, h)], 't': [(x, y, h), (-x, y, h), (-x, -y, h), (x, -y, h)]}
    out = []
    for k, v in Q.items():
        c = front if k == 'f' else top if k == 't' else sides
        c, sub = c if isinstance(c, tuple) else (c, (0, 0, 1, 1))
        u = [goods.uv(c, sub[0] + (sub[2] - sub[0]) * a, sub[1] + (sub[3] - sub[1]) * b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] if c else [goods.uv('白', .5, .5)] * 4
        out.append((v, [(0, 1, 2, 3)], u, '#ffffff' if c else body))
    return tpl(out)


def pillow(w, h, d, cell):
    """充气袋：正反面鼓起来，上下封边是平的"""
    n, m = 5, 6
    out = []
    for s in (1, -1):
        v, u = [], []
        for j in range(m):
            for i in range(n):
                a, b = i / (n - 1), j / (m - 1)
                e = (math.sin(PI * a) ** .6) * (math.sin(PI * b) ** .5)
                v.append(((.5 - a) * w * s * (1 - .05 * math.sin(PI * b)), s * d / 2 * e, b * h)), u.append(goods.uv(cell, a, b))
        out.append((v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)], u, '#ffffff'))
    return tpl(out)


def wedge(w, h, d, cell, side='#f2ead6', cut=.16):
    """三角的：饭团、三明治，正面朝 +Y"""
    P = [(-.5, .0), (.5, .0), (.5 - .02, cut), (cut * .55, 1.), (-cut * .55, 1.), (-.5 + .02, cut)]
    f = [((q[0]) * w, q[1] * h) for q in P]
    out = [([(x, d / 2, z) for x, z in f], [(0, 5, 4, 3), (0, 3, 2, 1)], [goods.uv(cell, .5 - q[0], q[1]) for q in P], '#ffffff'), ([(x, -d / 2, z) for x, z in f], [(1, 2, 3, 4), (1, 4, 5, 0)], [goods.uv(cell, .5 + q[0], q[1]) for q in P], '#ffffff')]
    for k in range(1, 6):
        a, b = f[k], f[(k + 1) % 6]
        out.append(([(a[0], d / 2, a[1]), (a[0], -d / 2, a[1]), (b[0], -d / 2, b[1]), (b[0], d / 2, b[1])], [(0, 1, 2, 3)], [goods.uv(cell, .04, .3)] * 4 if side is None else [goods.uv('白', .5, .5)] * 4, side or '#ffffff'))
    return tpl(out)


# 一样样货：名字 → 模板
def bottle(i):
    c = ('#7f9a4a', '#6a3a18', '#dff0f6', '#f3e58a', '#f6dcd2', '#bfe0f4', '#2c1a10', '#f0a03a', '#e4e2a8', '#1c1410')[i]
    return GD.get(f'b{i}', lambda: turn([(.0, 0), (.028, 0), (.033, .012), (.033, .06), (.0335, .062), (.0335, .15), (.031, .152), (.030, .165), (.014, .196), (.014, .200), (.0155, .200), (.0155, .218), (0, .219)], f'瓶{i}', .062, .15, c, ('#f4f4f0', '#e8a02a', '#3a8ad0', '#f2d23a')[i % 4], zc=.2))


def can(i, tall=1.):
    return GD.get(f'c{i}{tall}', lambda: turn([(0, .004), (.024, 0), (.033, .008), (.033, .112 * tall), (.027, .121 * tall), (.0265, .118 * tall), (0, .117 * tall)], f'罐{i}', .008, .112 * tall, '#b9bdc0'))


def cup(i):
    return GD.get(f'n{i}', lambda: turn([(0, 0), (.036, 0), (.048, .098), (.050, .100), (.050, .104), (0, .105)], f'杯面{i}', 0, .098, '#efe9dc', n=12))


def milk(i):
    def f():
        a, b, t, u = crate(.07, .07, .16, f'奶{i}', '#f4f2ec', None, f'奶{i}')
        r = tpl([([(.035, .035, .16), (-.035, .035, .16), (-.035, 0, .205), (.035, 0, .205)], [(0, 1, 2, 3)], [goods.uv('白', .5, .5)] * 4, '#e6e4dc'), ([(-.035, -.035, .16), (.035, -.035, .16), (.035, 0, .205), (-.035, 0, .205)], [(0, 1, 2, 3)], [goods.uv('白', .5, .5)] * 4, '#e6e4dc')])
        return np.concatenate([a, r[0]]), np.concatenate([b, r[1] + len(a)]), np.concatenate([t, r[2]]), np.concatenate([u, r[3]])
    return GD.get(f'm{i}', f)


bag = lambda i, k=1.: GD.get(f's{i}{k}', lambda: pillow(.17 * k, .22 * k, .07 * k, f'袋{i}'))
bread = lambda i: GD.get(f'p{i}', lambda: pillow(.15, .15, .075, f'面包{i}'))
rice = lambda i: GD.get(f'r{i}', lambda: wedge(.095, .088, .032, f'饭团{i}', '#1b211c', .2))
sand = lambda i: GD.get(f'w{i}', lambda: wedge(.12, .11, .062, f'三明治{i}'))
bento = lambda i: GD.get(f'o{i}', lambda: crate(.23, .17, .045, None, '#1c1a18', f'便当{i}'))
mag = lambda i: GD.get(f'g{i}', lambda: crate(.21, .010, .28, f'刊{i}', '#ece8dc'))
card = lambda cell, w, h, d=.006, body='#f0eee6': GD.get(f'k{cell}{w}{h}', lambda: crate(w, d, h, cell, body))


class Place:
    """一栋：当前角色、碰撞盒、门、灯、座位"""
    def __init__(s, id, name, at, lit, ink):
        s.id, s.m = id, dict(id=id, name=name, place=[round(at[k] + SHIFT[k], 3) for k in range(3)] + [0], lit=lit, doors=[], boxes=[], walks=[], rooms=[], seats=[], lamps=[], spots=[])
        B[id] = s
        s.leaf = 0

    def on(s, g):
        use(g)
        return s

    def hit(s, c, size):
        s.m['boxes'].append([round(float(v), 3) for v in (*c, *(max(q / 2, .01) for q in size))])

    def solid(s, name, size, loc, m, bevel=.0, g='inside', rot=(0, 0, 0)):
        use(g)
        o = box(name, size, loc, m, bevel, rot)
        s.hit(loc, size)
        return o

    def wall(s, axis, a0, a1, c, z0, z1, holes=(), out=None, inn='in_wall', side=1, t=.16):
        """沿 x 或 y 的一面墙，按洞口拆块：外层 out（算外壳），里层 inn；side 是外侧朝哪边。out=None 就是室内隔墙"""
        cut = sorted({a0, a1, *[min(max(q, a0), a1) for h in holes for q in h[:2]]})
        for p, q in zip(cut, cut[1:]):
            if q - p < .004:
                continue
            mid, z = (p + q) / 2, z0
            for lo, hi in sorted((h[2], h[3]) for h in holes if h[0] < mid < h[1]) + [(z1, z1)]:
                if lo - z > .01:
                    for th, off, m, g in (((t * .62, side * t * .19, out, 'shell'), (t * .38, -side * t * .31, inn, 'inside')) if out else ((t, 0, inn, 'inside'),)):
                        use(g)
                        sz, lc = (q - p, th, lo - z), (mid, c + off, (z + lo) / 2)
                        box('墙', sz if axis == 'x' else (sz[1], sz[0], sz[2]), lc if axis == 'x' else (lc[1], lc[0], lc[2]), m, 0)
                    sz, lc = (q - p, t, lo - z), (mid, c, (z + lo) / 2)
                    s.hit(lc if axis == 'x' else (lc[1], lc[0], lc[2]), sz if axis == 'x' else (sz[1], sz[0], sz[2]))
                z = max(z, hi)

    def window(s, axis, a, c, z0, z1, w, sash, n=2, t=.16, side=1, hit=True):
        """窗：框、错开的扇、真透明玻璃"""
        P = lambda u, v, z: (u, v, z) if axis == 'x' else (v, u, z)
        D = lambda u, v, z: (u, v, z) if axis == 'x' else (v, u, z)
        use('shell')
        for z in (z0, z1):
            box('窗框', D(w + .06, t + .05, .05), P(a, c + side * .01, z), sash, 0)
        for q in (-1, 1):
            box('窗框', D(.05, t + .05, z1 - z0), P(a + q * w / 2, c + side * .01, (z0 + z1) / 2), sash, 0)
        box('窗台', D(w + .16, .10, .03), P(a, c + side * (t / 2 + .05), z0 - .035), sash, 0)
        for i in range(n):
            x, o = a - w / 2 + w * (i + .5) / n, (.018 if i % 2 else -.018)
            for q in (-1, 1):
                box('扇框', D(.035, .028, z1 - z0 - .04), P(x + q * (w / n / 2 - .01), c + o, (z0 + z1) / 2), sash, 0)
            use('pane'), box('玻璃', D(w / n - .05, .006, z1 - z0 - .05), P(x, c + o, (z0 + z1) / 2), 'clear', 0), use('shell')
        if hit:
            s.hit(P(a, c, (z0 + z1) / 2), D(w, .06, z1 - z0))

    def door(s, x, y, w, h, z, n, how, leaves, say=None):
        s.m['doors'].append(dict(x=x, y=y, w=w, h=h, z=z, n=n, how=how, leaves=leaves))

    def light(s, loc, power, col='#fff3de', size=.8, kind='AREA', real=False):
        lamp('室内灯', kind, loc, power, col, size)
        s.m['lamps'].append([round(v, 2) for v in loc] + [power])

    def tubes(s, name, T, r, m, g='inside', n=8):
        use(g)
        obj(name, tube_mesh(name, [np.array(q, float) for q in T], r, n), m)

    def room(s, name, c, h, lit):
        s.m['rooms'].append(dict(name=name, c=[round(q, 3) for q in c], h=[round(q, 3) for q in h], lit=lit))

    def seat(s, x, y, z, yaw):
        s.m['seats'].append([round(x, 3), round(y, 3), round(z, 3), round(yaw, 3)])

    def spot(s, x, y, z, label, say, sound=None):
        s.m['spots'].append(dict(p=[x, y, z], label=label, say=say))


def shelf_fill(x0, x1, y, z, yaw, pick, step, dep=1, back=.09, jit=.004, show=0):
    """一层货（show：外面第几排以内要留，顶层从上面看得见后排）：沿 x（yaw=0/π）或 y（yaw=±π/2）排开，每样连着摆三四个"""
    x, i, t = x0 + step / 2, 0, None
    while x < x1 - step * .4:
        if i % 4 == 0 or t is None:
            t = pick()
        i += 1
        if R.random() < .95:
            for k in range(dep):
                q = k * back
                if abs(math.sin(yaw)) < .5:
                    GD.put(t, (x + R.uniform(-jit, jit), y - q * math.cos(yaw), z), yaw + R.uniform(-.06, .06), row=max(k - show, 0))
                else:
                    GD.put(t, (y + q * math.sin(yaw), x + R.uniform(-jit, jit), z), yaw + R.uniform(-.06, .06), row=max(k - show, 0))
        x += step


def vending(s, x, y, body, seed, hit=True):
    """贩卖机：机身、透明罩里三排真瓶罐、按钮、投币口、出货口"""
    use('shell')
    box('贩卖机背', (.98, .50, 1.83), (x, y - .12, .95), body, .02), box('贩卖机下', (.98, .26, .72), (x, y + .25, .395), body, .015), box('贩卖机顶', (.98, .26, .09), (x, y + .25, 1.82), body, .015)
    for q in (-.465, .465):
        box('贩卖机边', (.05, .26, 1.05), (x + q, y + .25, 1.27), body, .0)
    box('陈列背', (.88, .01, 1.0), (x, y + .135, 1.27), 'store_glow', 0)
    use('pane'), box('罩', (.88, .006, 1.02), (x, y + .365, 1.27), 'clear', 0), use('shell')
    for k in range(3):
        z = .80 + k * .34
        box('陈列板', (.88, .20, .02), (x, y + .25, z), 'white_paint', 0), box('按钮条', (.88, .02, .05), (x, y + .355, z - .005), 'steel_black', 0)
        for q in range(8):
            c = (bottle if (k + seed) % 3 else can)((q * 3 + k * 5 + seed) % 10)
            GD.put(c, (x - .37 + q * .106, y + .26, z + .01), 0)
            box('按钮', (.05, .01, .022), (x - .37 + q * .106, y + .37, z - .005), 'sign_blue' if (q + k) % 4 else 'sign_red', 0)
    GD.put(card('贩卖机', .60, .34), (x - .14, y + .385, .38)), box('投币', (.13, .03, .30), (x + .34, y + .385, .58), 'chrome', .0), box('纸币口', (.10, .035, .03), (x + .34, y + .39, .66), 'steel_black', 0)
    box('出货口', (.56, .02, .17), (x - .10, y + .385, .24), 'steel_black', 0), box('出货挡板', (.52, .012, .13), (x - .10, y + .398, .245), 'gray_paint', 0)
    s.hit((x, y, .95), (.98, .76, 1.83))


def gondola(s, x0, x1, y, pick, H=1.36, g=True):
    """双面货架：背板、底座、五层板、价签条，两面摆货"""
    c, L = (x0 + x1) / 2, x1 - x0
    use('inside')
    box('货架芯', (L, .04, H), (c, y, H / 2 + .1), 'in_white', 0), box('货架座', (L, .86, .12), (c, y, .17), 'in_gray', 0)
    for q in (x0, x1):
        box('货架端', (.03, .80, H - .02), (q, y, H / 2 + .1), 'in_white', 0)
    for k in range(4):
        z, d = .24 + k * .295, .40 - .035 * k
        for sd in (1, -1):
            yy = y + sd * (d / 2 + .02)
            box('层板', (L - .03, d, .018), (c, yy, z), 'in_white', 0)
            e = y + sd * (d + .022)
            n = max(1, int(L / .9))
            for i in range(n):
                GD.put(card('价签', .86, .040, .004), (x0 + L * (i + .5) / n, e, z - .022), 0 if sd > 0 else PI)
            fn, step, dep, bk = pick(sd, k)
            shelf_fill(x0 + .04, x1 - .04, y + sd * (d - .06), z + .010, 0 if sd > 0 else PI, fn, step, dep, bk, show=1 if k == 3 else 0)
    s.hit((c, y, H / 2 + .1), (L + .03, .86, H))


def store():
    s = Place('store', 'しおかぜマート', (-267.5, -9.8, .06), .92, None)
    H, y, F = 3.75, 5.75, .11
    BW = 'beige_alc'
    s.wall('x', -8.5, 8.5, -5.67, 0, H, [(4.14, 5.06, .11, 2.15)], BW, 'in_wall', -1, .18)
    s.wall('y', -5.6, 5.6, -8.41, 0, H, (), BW, 'in_wall', -1, .18), s.wall('y', -5.6, 5.6, 8.41, 0, H, (), BW, 'in_wall', 1, .18)
    s.wall('x', -8.5, 8.5, 5.67, 3.0, H, (), BW, 'in_wall', 1, .18), s.wall('x', -8.5, -7.9, 5.67, 0, 3.0, (), BW, 'in_wall', 1, .18), s.wall('x', 7.9, 8.5, 5.67, 0, 3.0, (), BW, 'in_wall', 1, .18)
    s.on('inside'), box('地砖', (16.7, 11.3, .10), (0, 0, .06), 'in_tile', 0), box('吊顶', (16.7, 11.3, .05), (0, 0, 3.05), 'in_ceil', 0), s.hit((0, 0, .06), (17., 11.6, .10)), s.hit((0, 0, H - .05), (17.4, 12, .3))
    s.on('shell'), box('地下', (17.3, 11.8, 4.), (0, 0, -1.995), 'concrete_dark', .02), box('屋顶板', (17., 11.5, .1), (0, 0, H), 'concrete_dark', 0)
    # 正面玻璃墙：真透明，腰线贴膜，自动门
    E = [-7.9, -6.32, -4.74, -3.16, -1.58, .48, 2.72, 4.30, 6.10, 7.9]
    for i, x in enumerate(E):
        box('玻璃竖框', (.06, .12, 2.9), (x, y - .05, 1.55), 'sash_silver', 0)
    for a, b in zip(E, E[1:]):
        w, c = b - a, (a + b) / 2
        if a == .48:
            continue
        s.on('pane'), box('玻璃', (w - .06, .008, 2.8), (c, y - .05, 1.56), 'clear', 0), s.on('shell')
        for q, m in ((1.17, 'line_orange'), (1.27, 'sign_teal'), (1.37, 'sign_red')):
            box('腰线膜', (w - .06, .003, .055), (c, y - .043, q), m, 0), box('腰线膜', (w - .06, .003, .055), (c, y - .057, q), 'in_white', 0)
        for z in (.14, 2.98):
            box('玻璃横框', (w, .10, .07), (c, y - .05, z), 'sash_silver', 0)
        s.hit((c, y - .05, 1.55), (w, .10, 2.9))
    box('自动门楣', (2.30, .26, .30), (1.6, y - .02, 2.60), 'sash_silver', .012), box('门楣玻', (2.2, .03, .24), (1.6, y - .05, 2.86), 'sash_silver', 0), box('感应器', (.22, .07, .06), (1.6, y + .13, 2.52), 'steel_black', .0), s.hit((1.6, y - .02, 2.7), (2.3, .26, .5))
    for i, sd in enumerate((-1, 1)):
        s.on(f'leaf{i}')
        x = 1.6 + sd * .535
        for q in (-1, 1):
            box('门扇竖', (.045, .035, 2.32), (x + q * .50, y + .02, 1.28), 'sash_silver', 0)
        for z in (.15, 2.42):
            box('门扇横', (1.04, .035, .07), (x, y + .02, z), 'sash_silver', 0)
        box('门扇玻璃', (.98, .008, 2.2), (x, y + .02, 1.28), 'clear', 0)
        for q, m in ((1.17, 'line_orange'), (1.27, 'sign_teal'), (1.37, 'sign_red')):
            box('门腰线', (.98, .003, .055), (x, y + .027, q), m, 0)
    s.door(1.6, y, 2.1, 2.3, .11, [0, 1], 'slide', [dict(g='leaf0', d=[-1.0, 0]), dict(g='leaf1', d=[1.0, 0])])
    # 灯箱招牌、围檐、折板屋面、背面设备
    s.on('shell')
    box('灯箱', (16.6, .32, .82), (0, y + .20, 3.42), 'sign_glow', .02)
    for q, c in ((-.27, 'line_orange'), (-.12, 'sign_teal'), (.03, 'sign_red')):
        box('灯箱彩条', (16.64, .01, .11), (0, y + .365, 3.42 + q), c, 0)
    text('店名', 'しおかぜマート', .34, (-4.4, y + .372, 3.66), 'sign_teal', SEA), text('店名二', '24H  コーヒー・おにぎり', .20, (4.2, y + .372, 3.66), 'sign_black', SEA)
    box('铁皮围檐', (17.5, 12.0, .46), (0, 0, H + .28), 'parapet_blue', .02), box('围檐帽', (17.62, 12.12, .07), (0, 0, H + .53), 'sash_brown', .01), box('折板面', (17.0, 11.5, .04), (0, 0, H + .56), 'roof_metal', 0)
    for x in np.arange(-8.2, 8.3, .55):
        box('折板肋', (.16, 11.3, .15), (x, 0, H + .62), 'roof_metal', .0)
    h = House('shell', 17., 11.5, BW, 'sash_silver')
    for x in (-6.5, -2.2, 2.6, 6.8):
        h.vent('n', x, 2.7)
    for i, x in enumerate((-5.6, -3.6, -1.6)):
        h.ac('n', x, .1 + .75 * (i == 1))
    h.pipe('w', -5.2, .1, 3.6), h.pipe('e', 5.2, .1, 3.6), h.door('n', 4.6, 'gray_paint'), h.vent('w', 2, 2.6), h.vent('e', -2, 2.6), h.ac('n', 1.0, 4.3)
    for i, (x, m) in enumerate(((-7.3, 'sign_red'), (-6.25, 'sign_white'), (-5.2, 'sign_blue'))):
        vending(s, x, y + .58, m, i * 2)
    for k, x in enumerate((4.6, 5.2, 5.8)):                                    # 垃圾箱：投口、分类标
        s.solid('垃圾箱', (.54, .48, .92), (x, y + .50, .50), 'white_paint', .02, 'shell'), box('箱顶', (.56, .50, .05), (x, y + .50, .98), 'gray_paint', .0), box('箱口框', (.36, .02, .20), (x, y + .745, .78), 'gray_paint', 0), box('箱口', (.30, .024, .14), (x, y + .747, .78), 'steel_black', 0)
        GD.put(GD.get(f'bin{k}', lambda: crate(.44, .006, .15, ('桶标', (0, k / 3, 1, (k + 1) / 3)))), (x, y + .748, .48))
    for x in (-3.4, -1.9, 3.5):                                               # U 形防撞杆
        s.tubes('防撞杆', [[(x - .35, y + 1.15, 0), (x - .35, y + 1.15, .68), (x - .28, y + 1.15, .78), (x + .28, y + 1.15, .78), (x + .35, y + 1.15, .68), (x + .35, y + 1.15, 0)]], .038, 'yellow_paint', 'shell', 10), s.hit((x, y + 1.15, .4), (.78, .08, .8))
    for i in range(4):                                                         # 车挡
        for q in (-.55, .55):
            box('车挡', (.55, .15, .12), (-6.4 + i * 2.7 + q, y + 2.05, .05), 'concrete', .02), box('车挡反光', (.10, .156, .05), (-6.4 + i * 2.7 + q, y + 2.05, .06), 'yellow_paint', 0)
    for i, x in enumerate((-8.2, 3.2, 7.4)):                                    # 旗
        lathe('旗座', [(0, 0), (.19, 0), (.20, .05), (.15, .12), (0, .13)], 'steel_black', (x, y + 1.5, 0), n=14), cyl('旗杆', .014, 2.35, (x, y + 1.5, .1), 'white_paint', n=8), box('旗横', (.50, .012, .012), (x - .23, y + 1.5, 2.40), 'white_paint', 0)
        GD.put(GD.get(f'flag{i}', lambda: crate(.46, .004, 1.55, (f'旗{i}', (.27, 0, .73, 1)), '#ffffff')), (x - .245, y + 1.5, .84), .12)
    for i, (x, c) in enumerate(((-6.9, 0), (-3.95, 1), (3.5, 2), (5.2, 3), (6.98, 4))):      # 玻璃里侧贴的海报朝外
        GD.put(card(f'招贴{c}', .62, .78), (x, y - .075, 1.55 if c != 4 else 1.5))
    GD.put(GD.get('mat', lambda: crate(1.9, 1.1, .012, None, '#2a3230', '地垫')), (1.6, y - .85, .112), PI)
    # —— 店里 ——
    s.on('inside')
    for x, yy, hx, hy in TUBES:
        box('灯带', (hx * 2, hy * 2, .03), (x, yy, 3.015), 'panel_on', 0), box('灯带框', (hx * 2 + .08, hy * 2 + .08, .02), (x, yy, 3.022), 'in_white', 0)
    s.m['tubes'], s.m['tubeZ'] = [[round(q, 3) for q in t] for t in TUBES], 3.0
    for x in (-5.5, 0, 5.5):
        for yy in (2.6, -2.2):
            s.light((x, yy, 2.98), 78, '#fff4e2', 2.4)
    for x, yy in ((-4, .2), (3.2, 2.6)):
        box('天花空调', (.85, .85, .03), (x, yy, 3.01), 'in_white', 0), box('空调格栅', (.45, .45, .035), (x, yy, 3.008), 'in_gray', 0)
    box('踢脚', (16.6, .02, .1), (0, -5.55, .16), 'in_gray', 0)
    # 冷柜墙：九扇玻璃门，里面五层饮料
    n, w0, x0 = 9, 1.12, -8.2
    box('冷柜背', (n * w0, .04, 2.2), (x0 + n * w0 / 2, -5.52, 1.25), 'in_white', 0), box('冷柜顶', (n * w0, .78, .34), (x0 + n * w0 / 2, -5.16, 2.42), 'in_blue', 0), box('冷柜底', (n * w0, .76, .22), (x0 + n * w0 / 2, -5.16, .22), 'in_black', 0)
    text('冷柜字', 'つめたい飲みもの', .20, (x0 + n * w0 / 2, -4.765, 2.42), 'sign_white', SEA)
    for i in range(n + 1):
        box('冷柜立框', (.05, .06, 2.0), (x0 + i * w0, -4.80, 1.29), 'in_black', 0), box('冷柜灯', (.03, .02, 1.8), (x0 + i * w0 + (.04 if i < n else -.04), -4.86, 1.29), 'panel_on', 0)
    for i in range(n):
        c = x0 + (i + .5) * w0
        s.on('pane'), box('冷柜玻璃', (w0 - .07, .008, 1.90), (c, -4.80, 1.29), 'clear', 0), s.on('inside'), box('把手', (.022, .04, .55), (c + (.45 if i % 2 else -.45), -4.755, 1.25), 'steel_in', 0)
        for k in range(5):
            z = .40 + k * .365
            box('冷柜层', (w0 - .06, .56, .014), (c, -5.15, z), 'in_white', 0), GD.put(card('价签', 1.0, .040, .004), (c, -4.868, z - .02))
            r0 = R.randrange(10)
            fn = (lambda: bottle(R.randrange(10))) if i < 5 and k < 4 else (lambda: can(R.randrange(16), 1.35)) if i > 5 else (lambda: milk(R.randrange(5)))
            shelf_fill(c - w0 / 2 + .05, c + w0 / 2 - .05, -4.94, z + .008, 0, fn, .078, 3, .085, .002)
    s.hit((x0 + n * w0 / 2, -5.16, 1.3), (n * w0, .80, 2.6))
    # 敞口冷藏柜：便当、饭团、三明治
    ya, yb = -3.9, 3.7
    box('柜背', (.05, yb - ya, 1.95), (-8.24, (ya + yb) / 2, 1.08), 'in_white', 0), box('柜座', (.86, yb - ya, .36), (-7.86, (ya + yb) / 2, .29), 'in_white', .01), box('柜檐', (.62, yb - ya, .16), (-7.98, (ya + yb) / 2, 2.12), 'in_white', 0), box('檐灯', (.10, yb - ya - .1, .02), (-7.74, (ya + yb) / 2, 2.03), 'panel_on', 0), box('彩边', (.012, yb - ya, .06), (-7.665, (ya + yb) / 2, 2.12), 'sign_teal', 0)
    for q in (ya, yb):
        box('柜侧', (.78, .04, 2.05), (-7.90, q, 1.13), 'in_white', 0)
    for k in range(4):
        z, d = .50 + k * .37, .74 - .11 * k
        box('冷藏层', (d, yb - ya - .06, .016), (-8.22 + d / 2, (ya + yb) / 2, z), 'in_white', 0)
        for i in range(8):
            GD.put(card('价签', .9, .040, .004), (-8.22 + d + .004, ya + .5 + i * .94, z - .022), -PI / 2)
        m = (ya + yb) / 2
        if k == 0:
            for yy in np.arange(ya + .18, yb - .1, .255):
                for q in range(3):
                    GD.put(bento(R.randrange(8)), (-7.62 - q * .20, yy, z + .01 + .0), -PI / 2 + R.uniform(-.03, .03)), GD.put(bento(R.randrange(8)), (-7.62 - q * .20, yy, z + .056), -PI / 2 + R.uniform(-.05, .05))
        elif k == 1:
            shelf_fill(ya + .1, m, -8.22 + d - .05, z + .01, -PI / 2, lambda: sand(R.randrange(4)), .135, 3, .08), shelf_fill(m, yb - .1, -8.22 + d - .10, z + .01, -PI / 2, lambda: bread(R.randrange(4)), .165, 2, .10)
        else:
            shelf_fill(ya + .1, yb - .1, -8.22 + d - .04, z + .01, -PI / 2, lambda: rice(R.randrange(8)), .108, 4, .05)
    s.hit((-7.88, (ya + yb) / 2, 1.1), (.90, yb - ya, 2.2))
    # 三条双面货架
    def pick(sd, k):
        return ((lambda: bag(R.randrange(16)), .185, 2, .09), (lambda: cup(R.randrange(8)), .108, 3, .11), (lambda: bag(R.randrange(16), .72), .135, 2, .08), (lambda: can(R.randrange(16)), .074, 4, .075))[(sd > 0) * 1 + k % 2 * 2 if k else (sd > 0) * 1]
    gondola(s, -5.9, -.1, 2.75, pick), gondola(s, -5.9, 2.0, .25, pick), gondola(s, -5.9, 2.0, -2.25, pick)
    # 临窗杂志架
    box('刊架座', (7.0, .42, .42), (-3.95, 5.28, .32), 'in_wood', 0), box('刊架背', (7.0, .02, .95), (-3.95, 5.46, .95), 'in_gray', 0), s.hit((-3.95, 5.28, .7), (7.0, .44, 1.3))
    for k in range(3):
        yy, z = 5.13 + k * .13, .54 + k * .27
        box('刊架挡', (7.0, .012, .07), (-3.95, yy - .045, z + .03), 'steel_in', 0), box('刊架板', (7.0, .12, .012), (-3.95, yy, z - .005), 'in_white', 0)
        for i in range(29):
            GD.put(mag(R.randrange(16)), (-7.32 + i * .24, yy, z), PI + R.uniform(-.04, .04), .20)
    # 收银台：两台收银机、热食柜、咖啡机、烟柜
    box('台身', (.62, 4.6, .86), (5.05, .55, .54), 'in_white', .0), box('台面', (.72, 4.7, .05), (5.05, .55, .99), 'in_wood', .0), box('台彩条', (.012, 4.6, .10), (4.735, .55, .80), 'sign_teal', 0), box('台彩条', (.012, 4.6, .05), (4.735, .55, .69), 'line_orange', 0), s.hit((5.05, .55, .56), (.74, 4.7, .92))
    for yy in (.55, 2.1):
        box('收银座', (.36, .40, .12), (5.10, yy, 1.075), 'in_black', .0), box('收银屏背', (.05, .40, .30), (5.12, yy, 1.32), 'in_black', 0), box('客屏', (.03, .26, .18), (4.84, yy + .05, 1.22), 'in_black', 0), GD.put(card('收银屏', .36, .26), (5.15, yy, 1.19), -PI / 2), GD.put(card('收银屏', .23, .15), (4.822, yy + .05, 1.145), PI / 2)
        box('读卡', (.10, .16, .05), (4.82, yy - .30, 1.04), 'in_gray', .0), box('托盘', (.16, .22, .015), (4.84, yy + .36, 1.022), 'in_blue', 0)
    box('热食座', (.44, .95, .10), (5.05, -.85, 1.065), 'steel_in', 0), box('热食顶', (.44, .95, .06), (5.05, -.85, 1.62), 'steel_in', 0), box('热食灯', (.06, .85, .015), (5.05, -.85, 1.585), 'bulb_on', 0)
    for k in range(3):
        z = 1.13 + k * .16
        box('热食盘', (.38, .88, .012), (5.05, -.85, z), 'steel_in', 0)
        for i in range(12):
            GD.put(GD.get('fry', lambda: turn([(0, 0), (.036, .004), (.044, .02), (.036, .042), (0, .05)], None, 0, 1, '#b56a22', n=7)), (4.95 + (i % 2) * .16, -1.22 + (i // 2) * .148, z + .006), R.uniform(0, 6), 0, R.uniform(.8, 1.15))
    s.on('pane'), box('热食玻', (.006, .92, .50), (4.835, -.85, 1.36), 'clear', 0), s.on('inside')
    for q in (-1.32, -.38):
        box('热食柱', (.44, .02, .50), (5.05, q, 1.36), 'steel_in', 0)
    s.solid('咖啡台', (1.7, .62, .88), (6.4, 5.15, .55), 'in_wood', .0), box('咖啡台面', (1.76, .68, .04), (6.4, 5.13, 1.01), 'in_dark', 0)
    for i in range(2):
        x = 6.02 + i * .66
        box('咖啡机', (.46, .46, .66), (x, 5.2, 1.36), 'in_black', .015), box('咖啡机屏', (.26, .012, .18), (x, 4.965, 1.52), 'panel_on', 0), box('咖啡嘴', (.14, .10, .07), (x, 4.94, 1.32), 'steel_in', 0), box('滴盘', (.30, .16, .03), (x, 4.93, 1.05), 'steel_in', 0), GD.put(cup(4), (x, 4.93, 1.066))
    text('咖啡字', 'COFFEE', .13, (6.4, 4.81, .62), 'sign_white', (PI / 2, 0, 0))
    s.solid('ATM', (.62, .66, 1.45), (3.35, 5.15, .84), 'in_white', .015), box('ATM斜台', (.54, .22, .05), (3.35, 4.76, 1.0), 'in_gray', 0, (.3, 0, 0)), GD.put(card('屏', .40, .32), (3.35, 4.812, 1.12), PI), box('ATM带', (.63, .02, .14), (3.35, 4.815, 1.50), 'sign_teal', 0), text('ATM字', 'ATM', .11, (3.35, 4.80, 1.50), 'sign_white', (PI / 2, 0, 0))
    GD.put(GD.get('cig', lambda: crate(2.6, .10, 1.25, ('烟柜', (0, 0, 1, 1)))), (8.24, .9, 1.35), PI / 2), box('后台', (.5, 4.2, .9), (8.02, .6, .56), 'in_white', 0), box('后台面', (.54, 4.3, .04), (8.0, .6, 1.03), 'in_dark', 0), s.hit((8.02, .6, .56), (.5, 4.2, .9))
    for i, yy in enumerate((3.6, 4.35)):
        GD.put(card(f'招贴{(2, 6)[i]}', .60, .78), (8.30, yy, 1.35), PI / 2)
    # 平卧冰柜
    box('冰柜身', (.86, 1.9, .74), (3.25, -.95, .50), 'in_white', .015), box('冰柜沿', (.90, 1.94, .06), (3.25, -.95, .88), 'in_gray', 0), box('冰面', (.76, 1.8, .02), (3.25, -.95, .70), 'in_ceil', 0), s.hit((3.25, -.95, .5), (.9, 1.94, .82))
    s.on('pane'), box('冰柜盖', (.80, 1.84, .008), (3.25, -.95, .915), 'clear', 0), s.on('inside')
    GD.put(GD.get('ice', lambda: crate(1.8, .006, .60, '冰柜')), (3.69, -.95, .19), -PI / 2), GD.put(GD.get('ice', None), (2.81, -.95, .19), PI / 2)
    for i in range(6):
        for j in range(12):
            GD.put(bag(R.randrange(16), .55), (2.95 + i * .12, -1.74 + j * .145, .72), R.uniform(-.2, .2), -1.1)
    s.solid('后场门', (.95, .05, 2.05), (6.6, -5.55, 1.13), 'in_gray', 0), text('后场字', 'STAFF ONLY', .08, (6.6, -5.515, 1.7), 'sign_white', SEA)
    for i, x in enumerate((3.1, 4.0)):
        GD.put(card(f'招贴{(7, 5)[i]}', .60, .78), (x, -5.565, 1.35))
    s.solid('篮架', (.42, .32, .10), (.0, 4.35, .16), 'in_gray')
    for k in range(6):
        box('购物篮', (.42 - .004 * k, .30, .045), (0, 4.35, .24 + k * .055), 'sign_teal' if k % 2 else 'in_blue', .0)
    s.room('便利店', (0, 0, 1.6), (8.3, 5.6, 1.6), .92)
    s.spot(4.5, 1.3, 1.1, '结账', 'いらっしゃいませ！两个饭团一共 276 日元。'), s.spot(6.35, 4.6, 1.2, '接一杯咖啡', '现磨的，杯口冒着热气。拿到海边喝刚好。'), s.spot(3.35, 4.7, 1.1, '看看 ATM', '屏幕上写着：请选择交易。'), s.spot(-7.5, 0, 1.2, '挑个饭团', '鲑鱼、梅子、金枪鱼蛋黄酱……拿了最后一个明太子。'), s.spot(-3.95, 4.9, 1., '翻翻杂志', '《湘南日和》八月号：坡道、电车和海。'), s.spot(3.25, -.95, .9, '看看冰柜', '一层白霜底下是苏打冰棍。')


def table(s, x, y, z, w, d, n=2, m='in_wood', chair='in_wood'):
    s.on('inside'), box('桌面', (w, d, .04), (x, y, z + .72), m, .0), s.hit((x, y, z + .37), (w, d, .74))
    for a in (-1, 1):
        for b in (-1, 1):
            box('桌腿', (.05, .05, .70), (x + a * (w / 2 - .06), y + b * (d / 2 - .06), z + .35), m, 0)
    for k in range(n):
        for b in (-1, 1):
            chair_(s, x + (k - (n - 1) / 2) * .62, y + b * (d / 2 + .20), z, -b * PI / 2, chair)


def chair_(s, x, y, z, yaw, m):
    """木椅：座、四腿、靠背两根横档；yaw 是坐下后面朝的方向"""
    c, q = math.cos(yaw), math.sin(yaw)
    P = lambda a, b: (x + a * c - b * q, y + a * q + b * c)
    box('椅座', (.42, .42, .035), (x, y, z + .43), m, .0, (0, 0, yaw))
    for a in (-.18, .18):
        for b in (-.18, .18):
            box('椅腿', (.034, .034, .43 if a > 0 else .84), (*P(a, b), z + (.215 if a > 0 else .42)), m, 0, (0, 0, yaw))
    for zz in (.62, .78):
        box('椅背', (.022, .38, .08), (*P(-.18, 0), z + zz), m, 0, (0, 0, yaw))
    s.seat(x, y, z, yaw)


def pendant(s, x, y, zc, z, power, col='#ffd9a0', m='in_black'):
    s.on('inside'), cyl('吊线', .005, zc - z - .1, (x, y, z + .1), 'in_black', n=6), lathe('灯罩', [(.03, .16), (.05, .13), (.17, .0), (.165, .0), (.045, .12), (.02, .13)], m, (x, y, z), n=22), lathe('灯泡', [(0, -.03), (.035, -.01), (.04, .03), (.02, .08), (0, .09)], 'bulb_on', (x, y, z), n=12)
    s.light((x, y, z - .06), power, col, .05, 'POINT')


def cafe():
    s = Place('cafe', 'BLUE DOORS', (-299.5, -9.6, .62), .62, None)
    w, d, y, F, C = 19.5, 9.5, 4.75, .10, 3.10
    OP = ((-8.6, 4.4, 3), (-2.6, 4.0, 3), (4.0, 3.6, 3))
    s.wall('x', -w / 2, w / 2, y - .09, 0, 3.3, [(a, a + b, .02, 2.48) for a, b, _ in OP], 'alc', 'in_cream', 1, .18)
    s.wall('x', -w / 2, w / 2, -y + .09, 0, 3.3, [(6.6, 7.55, F, 2.15)], 'alc', 'in_cream', -1, .18)
    s.wall('y', -y + .18, y - .18, -w / 2 + .09, 0, 3.3, [(-1.2, 1.4, 1.1, 2.3)], 'alc', 'in_cream', -1, .18), s.wall('y', -y + .18, y - .18, w / 2 - .09, 0, 3.3, (), 'alc', 'in_cream', 1, .18)
    s.window('y', .1, -w / 2 + .09, 1.1, 2.3, 2.6, 'frame_blue', 2, .18, -1)
    s.on('inside'), box('木地板', (w - .3, d - .3, .10), (0, 0, F - .05), 'in_floor', 0), box('吊顶', (w - .3, d - .3, .05), (0, 0, C + .02), 'in_ceil', 0), s.hit((0, 0, F - .05), (w, d, .10)), s.hit((0, 0, 3.3), (w, d, .3))
    for x in np.arange(-8.4, 8.6, 2.1):
        box('木梁', (.12, d - .4, .16), (x, 0, C - .08), 'in_dark', 0)
    s.on('shell')
    box('基础', (w + .2, d + .2, 4), (0, 0, -1.99), 'concrete_dark', .02), box('一层顶', (w, d, .12), (0, 0, 3.24), 'concrete', 0)
    box('二层腰墙', (w + .1, .26, 1.45), (0, y + .02, 3.95), 'alc', .015), box('腰墙防水', (w + .2, .36, .06), (0, y + .02, 4.70), 'concrete_dark', .012)
    for x, ww in ((-7.4, 4.7), (6.2, 5.2)):
        box('塔体', (ww, 5.4, 3.1), (x, -.6, 4.85), 'alc', .012), box('塔帽', (ww + 1.5, 6.6, 1.25), (x, -.2, 6.75), 'alc', .02), box('塔帽底', (ww + 1.3, 6.4, .04), (x, -.2, 6.12), 'concrete', 0), box('塔帽压顶', (ww + 1.62, 6.72, .06), (x, -.2, 7.39), 'sash_brown', .01)
        yy = 2.1
        box('二层窗', (2.7, .03, 1.45), (x + .2, yy + .01, 4.75), 'glass_dark' if x < 0 else 'win_warm', 0)
        for q in (-1.35, 0, 1.35):
            box('窗框', (.06, .10, 1.5), (x + .2 + q, yy + .03, 4.75), 'sash_silver', 0)
        for q in (-.74, .74):
            box('窗框', (2.8, .10, .06), (x + .2, yy + .03, 4.75 + q), 'sash_silver', 0)
    box('中段檐', (9.6, 3.6, .9), (-.7, -1.6, 6.1), 'alc', .015), box('中段墙', (9.6, .2, 3.0), (-.7, -2.4, 4.8), 'alc', .01), box('中段檐压', (9.7, 3.7, .06), (-.7, -1.6, 6.56), 'sash_brown', .01)
    box('灯牌', (1.0, .18, .26), (5.9, 2.35, 5.85), 'sign_red', .02), text('灯牌字', 'OPEN', .16, (5.9, 2.45, 5.85), 'sign_white', SEA)
    s.tubes('二层扶手', [[(-w / 2, y - .1, 5.35), (w / 2, y - .1, 5.35)]] + [[(x, y - .1, 4.7), (x, y - .1, 5.35)] for x in np.linspace(-w / 2 + .2, w / 2 - .2, 9)], .024, 'rust_white', 'shell')
    box('立杆', (.09, .09, 6.2), (1.75, y + .1, 6.5), 'galv', .01)
    for x, m, hh in ((3.4, 'yellow_paint', .45), (4.5, 'steel_black', .95), (4.72, 'steel_black', .85)):
        box('晾着的衣服', (.42, .07, hh), (x, y - .06, 5.4 - hh / 2), m, .03)
    text('店名', 'BLUE DOORS', .74, (4.1, y + .17, 3.98), 'sign_black', SEA, ext=.03)
    V = [(-w / 2 - .5, y + .1, 3.30), (w / 2 + .9, y + .1, 3.30), (w / 2 + .9, y + 2.1, 2.86), (-w / 2 - .5, y + 2.1, 2.86), (-w / 2 - .5, y + 2.12, 2.62), (w / 2 + .9, y + 2.12, 2.62)]
    V += [(a, b - .01, c - .03) for a, b, c in V]
    obj('雨篷', np_mesh('雨篷', V, [(3, 2, 1, 0), (4, 5, 2, 3), (6, 7, 8, 9), (9, 8, 11, 10)], smooth=False), 'awning')
    s.tubes('篷架', [[(x, y + .05, 2.7), (x, y + 2.0, 2.80)] for x in np.linspace(-w / 2, w / 2, 7)], .02, 'cream_rust', 'shell')
    for i in range(24):
        lathe('灯串泡', [(0, -.07), (.03, -.05), (.035, 0), (.018, .05), (0, .06)], 'warm_bulb', (-w / 2 + .5 + i * .84, y + 1.6 + .1 * math.sin(i), 2.66 - .05 * abs(math.sin(i * .8))), n=10)
    s.tubes('灯串线', [[(-w / 2 + .5 + i * .84, y + 1.6 + .1 * math.sin(i), 2.73 - .05 * abs(math.sin(i * .8))) for i in range(24)]], .006, 'cable', 'shell', 5)
    # 蓝框折叠门：两侧固定，中间那樘往一边拉开
    for j, (x0, ww, n) in enumerate(OP):
        for i in range(n):
            a = ww / n
            x, mv = x0 + a * (i + .5), j == 1 and i == 1
            s.on('leaf0' if mv else 'shell')
            yy = y + (.08 if mv else .0)
            for q in (-1, 1):
                box('蓝框竖', (.09, .05, 2.40), (x + q * (a / 2 - .045), yy, 1.24), 'frame_blue', 0)
            for z in (.11, .80, 2.40):
                box('蓝框横', (a - .10, .05, .10), (x, yy, z), 'frame_blue', 0)
            box('蓝裙板', (a - .12, .025, .60), (x, yy, .45), 'frame_blue', 0)
            s.on('leaf0' if mv else 'pane'), box('蓝门玻璃', (a - .16, .008, 1.52), (x, yy, 1.60), 'clear', 0)
            if mv:
                box('拉手', (.03, .05, .3), (x + a / 2 - .06, yy + .04, 1.15), 'chrome', 0)
            else:
                s.hit((x, y, 1.24), (a, .10, 2.44))
        s.on('shell'), box('蓝门楣', (ww + .1, .16, .10), (x0 + ww / 2, y + .02, 2.50), 'frame_blue', 0), box('取暖灯', (1.3, .16, .10), (x0 + ww / 2, y + .30, 2.66), 'galv', .02)
    s.door(-.6, y + .08, 1.22, 2.35, F, [0, 1], 'slide', [dict(g='leaf0', d=[-1.26, 0])])
    for x in (-3.6, 2.7, 8.6):
        s.tubes('落水', [[(x, y + .08, .1), (x, y + .08, 3.2)]], .045, 'white_paint', 'shell')
    for x in (-3.3, 3.1):
        lathe('防水壁灯', [(0, .0), (.09, .0), (.10, .08), (.07, .16), (0, .18)], 'warm_bulb', (x, y + .06, 2.45), (-PI / 2, 0, 0), 14)
    # 露台
    s.solid('露台板', (w + 1.2, 3.8, .16), (.2, y + 1.98, .02), 'deck_gray', .01, 'shell')
    s.solid('露台矮墙', (w + 1.5, .22, 1.3), (.2, y + 3.95, -.42), 'alc', .02, 'shell'), s.solid('露台侧墙', (.22, 3.9, 1.3), (w / 2 + .85, y + 2.0, -.42), 'alc', .02, 'shell')
    for i in range(4):                                                         # 上露台的踏步在 -X 端
        s.solid('露台踏步', (.32 if i else .60, 2.0, .17 * (4 - i)), (-10.56 - i * .32 if i else -10.42, y + 1.5, .10 - .17 - i * .17 - .17 * (4 - i) / 2 + .17 * 0), 'concrete', .015, 'shell')
    xs = np.linspace(-w / 2 - .4, w / 2 + .8, 9)
    s.tubes('露台锈栏杆', [[(xs[0], y + 3.9, z), (xs[-1], y + 3.9, z), (xs[-1], y + .3, z)] for z in (.55, .86, 1.17)] + [[(x, y + 3.9, .2), (x, y + 3.9, 1.17)] for x in xs], .032, 'rust_white', 'shell', 10)
    s.hit((.2, y + 3.9, .7), (w + 1.2, .08, 1.0)), s.hit((xs[-1], y + 2, .7), (.08, 3.8, 1.0))
    for i, x in enumerate((-7.2, -4.6, 2.2, 5.6, 7.9)):
        m = ('sign_teal', 'cream_paint', 'frame_blue')[i % 3]
        s.solid('木桌', (1.5, .66, .05), (x, y + 2.9, .80), 'deck_gray', .012, 'shell')
        for a in (-.6, .6):
            box('桌腿', (.07, .55, .72), (x + a, y + 2.9, .44), 'deck_gray', 0)
        for a in (-.4, .4):
            box('帆布椅', (.52, .46, .05), (x + a, y + 2.05, .52), m, .012), box('椅背', (.52, .05, .42), (x + a, y + 1.80, .80), m, .012, (.18, 0, 0)), s.seat(x + a, y + 2.05, F, PI / 2)
            for q in (-.22, .22):
                box('椅腿', (.03, .44, .46), (x + a + q, y + 2.05, .28), 'steel_black', 0)
    # —— 店里：吧台在后墙前，木桌椅靠窗 ——
    s.solid('吧台', (7.4, .62, .98), (-.4, -1.75, F + .49), 'in_dark'), box('吧台面', (7.6, .76, .05), (-.4, -1.73, F + 1.005), 'in_wood', 0)
    for i in range(37):
        box('吧台条', (.10, .02, .88), (-4.0 + i * .2, -1.43, F + .48), 'in_blue' if i % 2 else 'in_wood', 0)
    s.solid('后台', (7.4, .60, .90), (-.4, -4.25, F + .45), 'in_dark'), box('后台面', (7.5, .64, .04), (-.4, -4.23, F + .92), 'steel_in', 0)
    # 意式机：机身、三个冲煮头、手柄、杯架
    X, Z = 1.5, F + 1.03
    box('意式机', (.92, .50, .30), (X, -1.85, Z + .28), 'steel_in', .012), box('机座', (.92, .52, .10), (X, -1.85, Z + .05), 'in_black', 0), box('机顶栏', (.92, .50, .03), (X, -1.85, Z + .45), 'steel_in', 0), box('机背牌', (.80, .012, .16), (X, -1.595, Z + .30), 'in_blue', 0)
    for q in (-.28, 0, .28):
        cyl('冲煮头', .038, .07, (X + q, -2.14, Z + .14), 'steel_in', n=14), box('手柄', (.028, .16, .028), (X + q, -2.26, Z + .15), 'in_dark', 0)
    for i in range(12):
        lathe('杯', [(0, 0), (.024, 0), (.036, .055), (.033, .055), (.022, .006)], 'in_white', (X - .36 + (i % 6) * .14, -1.95 + (i // 6) * .14, Z + .465), n=10)
    cyl('磨豆机', .075, .30, (X + .72, -1.85, Z), 'in_black', n=16), lathe('豆仓', [(.03, 0), (.08, .06), (.09, .20), (0, .20)], 'in_dark', (X + .72, -1.85, Z + .30), n=16)
    box('点心柜底', (1.1, .44, .04), (-2.6, -1.75, Z + .02), 'in_wood', 0), box('点心柜顶', (1.1, .30, .02), (-2.6, -1.80, Z + .42), 'steel_in', 0), box('点心层', (1.06, .30, .012), (-2.6, -1.80, Z + .22), 'steel_in', 0), s.on('pane'), box('点心玻', (1.1, .006, .40), (-2.6, -1.54, Z + .22), 'clear', 0), s.on('inside')
    for k in range(2):
        for i in range(8):
            lathe('点心', [(0, 0), (.05, 0), (.055, .03), (.03, .055), (0, .06)], ('surf1', 'in_wood', 'linen')[(i + k) % 3], (-3.04 + i * .126, -1.75, Z + .04 + k * .19), n=11)
    box('收银平板', (.26, .02, .19), (-.4, -1.85, Z + .14), 'in_black', 0, (-.3, 0, 0))
    for i, cell in enumerate(('黑板', '黑板二')):
        GD.put(GD.get(cell, lambda: crate(1.5, .03, 1.15, cell, '#3d2a1c')), (-1.6 + i * 1.75, -4.54, 1.78)), box('黑板框', (1.6, .03, 1.25), (-1.6 + i * 1.75, -4.56, 2.355), 'in_wood', 0)
    for k in range(2):
        for x in (-3.3, 2.5):
            box('壁架', (1.6, .24, .03), (x, -4.44, 1.62 + k * .42), 'in_wood', 0)
            for i in range(9):
                q = R.random()
                (GD.put(milk(4), (x - .7 + i * .17, -4.44, 1.635 + k * .42)) if q < .25 else GD.put(bottle(R.randrange(10)), (x - .7 + i * .17, -4.44, 1.635 + k * .42)) if q < .5 else lathe('罐子', [(0, 0), (.045, 0), (.048, .12), (.03, .14), (0, .14)], ('in_white', 'surf2', 'in_dark')[i % 3], (x - .7 + i * .17, -4.44, 1.635 + k * .42), n=12))
    s.solid('冰箱', (.75, .7, 1.9), (4.0, -4.2, F + .95), 'steel_in', .012), box('冰箱缝', (.76, .01, .012), (4.0, -3.845, F + 1.2), 'in_black', 0), box('冰箱把', (.02, .04, .5), (3.70, -3.83, F + 1.5), 'in_gray', 0)
    for x in (-3.4, -2.2, -1.0, .2):                                            # 吧凳
        cyl('凳面', .17, .05, (x, -1.0, F + .68), 'in_wood', n=20), s.tubes('凳腿', [[(x + a * .10, -1.0 + b * .10, F + .68), (x + a * .19, -1.0 + b * .19, F)] for a in (-1, 1) for b in (-1, 1)] + [[(x + .16 * math.cos(t), -1.0 + .16 * math.sin(t), F + .25) for t in np.linspace(0, math.tau, 13)]], .011, 'in_black')
    for x in (-7.6, -5.2):
        table(s, x, 2.7, F, 1.3, .75), table(s, x, -.4, F, 1.3, .75)
    for x in (4.6, 7.2):
        table(s, x, 2.7, F, 1.3, .75), table(s, x, -.4, F, 1.3, .75)
    for x in (-7.6, -5.2, 4.6, 7.2):
        for yy in (2.7, -.4):
            pendant(s, x, yy, C, F + 1.75, 13)
            lathe('水杯', [(0, 0), (.028, 0), (.034, .10), (.031, .10), (.026, .006)], 'surf2', (x + .3, yy + .1, F + .74), n=10), GD.put(card(f'画{x > 0:d}', .12, .16), (x - .1, yy, F + .745), .3, -.3)
    for x in (-3.2, -.4, 2.4):
        pendant(s, x, -1.7, C, F + 1.95, 14, m='in_blue')
    for x in (-5.5, 0, 5.5):
        s.light((x, .5, C - .2), 26, '#ffe6c0', 2.)
    for i, (yy, m) in enumerate(((-2.6, 'surf1'), (-1.5, 'surf2'), (2.6, 'in_white'))):          # 西墙上的冲浪板
        P = [(math.sin(PI * t) ** .62 * .27, t * 2.2) for t in np.linspace(0, 1, 13)]
        o = lathe('冲浪板', [(max(r, .0), z) for r, z in P], m, (9.50, yy, F + .45), n=20)
        o.scale = (.13, 1, 1)
        box('板中线', (.01, .012, 2.0), (9.455, yy, F + 1.55), 'in_blue', 0), box('板架', (.16, .4, .03), (9.52, yy, F + .62), 'in_wood', 0)
    for i in range(4):
        GD.put(card(f'画{i % 2}', .5, .5, .02), (-9.50 if i < 2 else 9.52, (-3.6, 2.6, .9, 1.6)[i], 1.6 if i != 3 else 2.2), -PI / 2 if i < 2 else PI / 2)
    s.solid('书架', (.9, .30, 1.7), (-8.9, -4.4, F + .85), 'in_dark')
    for k in range(4):
        GD.put(GD.get(f'bk{k}', lambda: crate(.80, .2, .27, f'书脊{k}', '#e8e2d0')), (-8.9, -4.30, F + .12 + k * .40))
    for x, yy in ((-9.1, 4.1), (3.1, 4.0), (9.1, 4.1)):
        plant(s, x, yy, F)
    s.solid('后门', (.92, .05, 2.05), (7.07, -4.66, F + 1.02), 'in_blue', 0, 'shell')
    s.room('咖啡店', (0, 0, 1.6), (9.6, 4.66, 1.6), .62)
    s.spot(-.4, -1.3, 1.1, '点一杯', '手冲，480 日元。店员说靠窗的位置还空着。'), s.spot(-2.6, -1.3, 1.2, '看看点心', '柠檬挞、司康，还有刚出炉的可颂。'), s.spot(9.2, -2.0, 1.4, '摸摸冲浪板', '板面上还留着去年夏天的蜡。'), s.spot(-8.9, -4.0, 1.2, '抽本书', '《海辺の話》，夹着一张旧车票。')


def plant(s, x, y, z, k=1.):
    """盆栽：一圈弯叶"""
    s.on('inside'), lathe('花盆', [(0, 0), (.12 * k, 0), (.16 * k, .28 * k), (.145 * k, .28 * k), (.13 * k, .24 * k), (0, .24 * k)], 'in_white', (x, y, z), n=18), s.hit((x, y, z + .3 * k), (.3 * k, .3 * k, .6 * k))
    V, F = [], []
    for i in range(26):
        a, L, e = i * 2.4, R.uniform(.45, .85) * k, R.uniform(.35, 1.0)
        for j in range(6):
            t = j / 5
            r, zz, ww = L * t * e, .24 * k + L * (t - .55 * e * t * t), .045 * k * math.sin(PI * min(t * .9 + .1, 1)) + .002
            for q in (-1, 1):
                V.append((x + r * math.cos(a) - q * ww * math.sin(a), y + r * math.sin(a) + q * ww * math.cos(a), z + zz))
            if j:
                n = len(V)
                F += [(n - 4, n - 2, n - 1, n - 3), (n - 3, n - 1, n - 2, n - 4)]
    obj('叶', np_mesh('叶', V, F), 'plant')


def house():
    s = Place('house', '海边的民房', (-317.5, -13.2, .2), .55, None)
    w, d, F, F2, T = 11.5, 9.5, .95, 3.92, 6.55
    X, Y, W, Sa = w / 2, d / 2, 'clapboard', 'sash_brown'
    SW = ((-3.6, 5.3, 1.3), (.4, 5.3, 3.4), (-3.4, 2.5, 1.6), (.2, 2.5, 2.4), (3.8, 2.5, 2.2))
    s.wall('x', -X, X, Y - .08, .75, 6.9, [(t - ww / 2, t + ww / 2, z - .625, z + .625) for t, z, ww in SW] + [(-2.29, -1.31, F, F + 2.1)], W, 'in_wall', 1)
    s.wall('x', -X, X, -Y + .08, .75, 6.9, [(1.6, 3.2, 1.95, 2.85)], W, 'in_wall', -1)
    s.wall('y', -Y + .16, Y - .16, X - .08, .75, 6.9, [(.2, 1.8, 4.75, 5.85)], W, 'in_wall', 1), s.wall('y', -Y + .16, Y - .16, -X + .08, .75, 6.9, [(-.8, .8, 4.65, 5.75)], W, 'in_wall', -1)
    for t, z, ww in SW:
        s.window('x', t, Y - .08, z - .625, z + .625, ww, Sa, 2 if ww < 3 else 4)
    s.window('x', 2.4, -Y + .08, 1.95, 2.85, 1.6, Sa, 2, side=-1), s.window('y', 1.0, X - .08, 4.75, 5.85, 1.6, Sa), s.window('y', 0, -X + .08, 4.65, 5.75, 1.6, Sa, side=-1)
    h = House('shell', w, d, W, Sa)
    use('shell'), box('基础', (w + .06, d + .06, .42), (0, 0, .62), 'concrete', .015), box('地下', (w + .4, d + .4, 4.), (0, 0, -1.4), 'concrete_dark', .02), s.hit((0, 0, .4), (w + .06, d + .06, .86))
    h.pitched(6.9, 'roof_dark', .16, .7, False, 'x', .4)
    h.vent('s', -5.2, 6.1), h.vent('s', 3.6, 6.1), h.vent('s', 5.2, 3.4), h.pipe('s', 5.55, .9, 6.7), h.pipe('w', -4.4, .9, 6.7), h.ac('w', -1.6, 1.0), h.antenna(-2, 0, 8.2)
    # 门廊：平台、往 -X 下的台阶、雨篷、门灯、对讲
    s.solid('门廊', (1.5, 1.25, .92), (-1.8, Y + .625, F - .47), 'concrete', .015, 'shell')
    for i in range(4):
        z = F - .02 - .18 * (i + 1)
        s.solid('门阶', (.30, 1.25, z + .3), (-2.70 - i * .30, Y + .625, (z - .3) / 2), 'concrete', .012, 'shell')
    box('雨篷', (1.7, 1.1, .08), (-1.8, Y + .55, F + 2.42), Sa, .012), box('门灯', (.10, .12, .18), (-1.12, Y + .07, F + 1.8), 'warm_bulb', 0), box('对讲', (.10, .03, .18), (-1.12, Y + .02, F + 1.35), 'steel_black', 0), box('信箱', (.34, .16, .28), (-2.62, Y + .10, F + 1.25), 'steel_black', .012), text('门牌', '潮見', .09, (-1.12, Y + .025, F + 1.58), 'sign_black', SEA)
    s.on('leaf0'), box('入户门', (.94, .05, 2.06), (-1.8, Y - .06, F + 1.04), Sa, 0), box('门玻', (.12, .056, 1.4), (-1.98, Y - .06, F + 1.15), 'clear', 0), box('门把', (.03, .14, .42), (-1.42, Y - .06, F + 1.05), 'chrome', 0)
    s.door(-1.8, Y - .06, .94, 2.06, F, [0, 1], 'hinge', [dict(g='leaf0', pin=[-2.27, Y - .06], turn=-1.5)])
    # 楼板：一层地面、二层留楼梯口、顶
    HX, HY = (-3.55, -2.60), (-2.40, .90)
    use('inside')
    s.solid('一层地', (w - .3, d - .3, .06), (0, 0, F - .03), 'in_floor'), box('玄关砖', (1.44, 1.35, .012), (-1.82, 3.90, F + .004), 'bath', 0), box('玄关框', (1.44, .10, .05), (-1.82, 3.20, F + .02), 'in_wood', 0)
    for x0, x1, y0, y1 in ((-5.62, HX[0], -4.62, 4.62), (HX[1], 5.62, -4.62, 4.62), (*HX, -4.62, HY[0]), (*HX, HY[1], 4.62)):
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        s.solid('二层楼板', (x1 - x0, y1 - y0, .24), (*c, F2 - .13), 'in_ceil'), box('二层地', (x1 - x0, y1 - y0, .012), (*c, F2 - .006), 'in_floor', 0)
    box('二层顶', (w - .3, d - .3, .06), (0, 0, T), 'in_ceil', 0), s.hit((0, 0, 6.9), (w, d, .5))
    # 楼梯：13 级，碰撞用斜面
    n = 13
    for i in range(n):
        y1, z = HY[1] - (HY[1] - HY[0]) * (i + .5) / n, F + (F2 - F) * (i + 1) / n
        box('踏板', (.93, .285, .035), (-3.075, y1, z - .018), 'in_wood', 0), box('踢板', (.93, .018, (F2 - F) / n), (-3.075, y1 + .125, z - (F2 - F) / n / 2 - .02), 'in_white', 0)
    a, b, c, e = [HX[0], HY[1] + .25, F], [HX[1], HY[1] + .25, F], [HX[1], HY[0], F2], [HX[0], HY[0], F2]
    s.m['walks'] += [[*a, *b, *c], [*a, *c, *e]]
    s.tubes('扶手', [[(-2.66, HY[1], F + .85), (-2.66, HY[0], F2 + .85), (-2.66, HY[0], F2)], [(-2.66, HY[1], F + .85), (-2.66, HY[1], F)]] + [[(-2.66, HY[1] - (HY[1] - HY[0]) * k / 8, F + (F2 - F) * k / 8), (-2.66, HY[1] - (HY[1] - HY[0]) * k / 8, F + .85 + (F2 - F) * k / 8)] for k in range(1, 8)], .018, 'in_dark')
    s.tubes('楼口栏杆', [[(HX[1] + .04, HY[0], F2 + z), (HX[1] + .04, HY[1] + .04, F2 + z), (HX[0], HY[1] + .04, F2 + z)] for z in (.45, .9)] + [[(HX[1] + .04, yy, F2), (HX[1] + .04, yy, F2 + .9)] for yy in np.linspace(HY[0], HY[1] + .04, 9)], .018, 'in_dark'), s.hit((HX[1] + .04, -.75, F2 + .45), (.05, 3.3, .9)), s.hit((-3.07, HY[1] + .04, F2 + .45), (.95, .05, .9))
    # 隔墙（一层到楼板底，二层到顶）
    L, U = (F, F2 - .25), (F2, T - .03)
    DW = lambda c, z: (c - .48, c + .48, z, z + 2.05)
    s.wall('y', -4.59, 4.59, -1.02, *L, [DW(.6, F)], t=.10), s.wall('y', 1.12, 4.59, -2.62, *L, [DW(1.9, F)], t=.08), s.wall('x', -5.6, -2.6, 1.10, *L, t=.08), s.wall('y', -4.59, 1.1, -3.60, *L, [DW(-3.4, F)], t=.08)
    s.wall('y', -4.59, 4.59, -1.45, *U, [DW(.4, F2)], t=.10), s.wall('x', -5.6, -1.45, 1.55, *U, [DW(-2.05, F2)], t=.10), s.wall('x', -1.45, 5.6, -.95, *U, t=.10)
    for ax, u, v, z in (('y', .6, -1.02, F), ('y', 1.9, -2.62, F), ('y', -3.4, -3.60, F), ('y', .4, -1.45, F2), ('x', -2.05, 1.55, F2)):
        D = lambda p, q, r: (p, q, r) if ax == 'x' else (q, p, r)
        for q in (-.50, .50):
            box('门套', D(.05, .15, 2.08), D(u + q, v, z + 1.04), 'in_wood', 0)
        box('门套', D(1.05, .15, .05), D(u, v, z + 2.07), 'in_wood', 0)
    s.on('leaf1'), box('推拉门', (.035, .96, 2.02), (-.94, .6, F + 1.02), 'in_wood', 0), box('推拉门玻', (.040, .60, 1.2), (-.94, .6, F + 1.25), 'clear', 0), box('拉手', (.05, .03, .2), (-.94, .98, F + 1.0), 'in_black', 0)
    s.door(-.94, .6, .96, 2.02, F, [1, 0], 'slide', [dict(g='leaf1', d=[0, -.98])])
    # LDK：沙发、茶几、电视、餐桌、厨房、冰箱
    use('inside')
    box('地毯', (2.6, 2.0, .015), (3.0, 2.5, F + .008), 'linen', 0)
    s.solid('沙发座', (.88, 2.1, .38), (1.35, 2.5, F + .22), 'sofa', .03), box('沙发背', (.24, 2.1, .50), (1.00, 2.5, F + .62), 'sofa', .04)
    for q in (-1.0, 1.0):
        box('沙发扶手', (.88, .20, .52), (1.35, 2.5 + q, F + .32), 'sofa', .03)
    for q in (-.44, .44):
        box('坐垫', (.62, .84, .13), (1.44, 2.5 + q, F + .46), 'sofa', .035), box('靠枕', (.14, .42, .40), (1.18, 2.5 + q * 1.3, F + .72), ('denim', 'linen')[q > 0], .04, (0, -.25, 0)), s.seat(1.5, 2.5 + q, F, 0.)
    s.solid('茶几', (.60, 1.1, .05), (2.75, 2.5, F + .38), 'in_wood', .012), [box('几腿', (.05, .05, .36), (2.75 + a * .24, 2.5 + b * .48, F + .18), 'in_wood', 0) for a in (-1, 1) for b in (-1, 1)], GD.put(mag(6), (2.70, 2.35, F + .408), .3, -PI / 2), cyl('杯', .036, .085, (2.80, 2.8, F + .405), 'in_blue', n=14)
    s.solid('电视柜', (.42, 2.0, .42), (5.30, 2.5, F + .21), 'in_dark'), box('电视', (.05, 1.35, .78), (5.38, 2.5, F + .90), 'in_black', .012), GD.put(card('电视', 1.30, .73), (5.35, 2.5, F + .535), PI / 2), box('电视脚', (.2, .5, .03), (5.36, 2.5, F + .44), 'in_black', 0)
    table(s, 1.1, -1.1, F, 1.5, .85), pendant(s, 1.1, -1.1, F2 - .25, F + 1.55, 16)
    s.solid('灶台', (3.2, .64, .82), (3.95, -4.24, F + .41), 'in_white'), box('台面', (3.24, .68, .04), (3.95, -4.23, F + .84), 'steel_in', 0), box('水槽', (.70, .42, .02), (2.95, -4.2, F + .858), 'in_gray', 0), s.tubes('龙头', [[(2.95, -4.46, F + .86), (2.95, -4.46, F + 1.12), (2.95, -4.38, F + 1.19), (2.95, -4.24, F + 1.17)]], .014, 'steel_in'), box('灶', (.60, .46, .02), (4.6, -4.2, F + .868), 'in_black', 0), box('吊柜', (2.0, .36, .62), (4.5, -4.40, F + 1.95), 'in_white', 0), box('烟机', (.62, .46, .24), (4.6, -4.34, F + 1.52), 'steel_in', 0), box('墙砖', (3.2, .012, .7), (3.95, -4.585, F + 1.2), 'bath', 0)
    for i in range(5):
        box('柜缝', (.008, .01, .74), (2.35 + i * .8 + .4 - .4, -3.918, F + .43), 'in_gray', 0)
    for i, x in enumerate((4.44, 4.76)):
        s.tubes('灶圈', [[(x + .09 * math.cos(t), -4.2 + .09 * math.sin(t), F + .89) for t in np.linspace(0, math.tau, 15)]], .008, 'in_gray')
    lathe('锅', [(0, 0), (.10, 0), (.11, .02), (.11, .11), (.10, .12), (0, .13)], 'surf1', (4.44, -4.2, F + .90), n=20)
    s.solid('冰箱', (.68, .68, 1.8), (1.75, -4.22, F + .90), 'in_white', .02), box('冰箱缝', (.69, .01, .012), (1.75, -3.876, F + .75), 'in_gray', 0), box('冰箱把', (.02, .03, .6), (1.48, -3.86, F + 1.15), 'steel_in', 0), GD.put(card('日历', .26, .34, .004), (1.85, -3.876, F + 1.15))
    s.solid('书柜', (.30, 1.5, 1.6), (-.80, -2.9, F + .80), 'in_wood')
    for k in range(4):
        for q in range(2):
            GD.put(GD.get(f'bs{k}', lambda: crate(.66, .05, .27, f'书脊{k}', '#e8e2d0')), (-.63, -3.26 + q * .72, F + .10 + k * .38), -PI / 2)
    for i, (x, yy, yaw) in enumerate(((5.555, -.6, PI / 2), (-.955, 2.9, -PI / 2))):
        GD.put(card(f'画{i}', .62, .62, .02), (x, yy, F + 1.25), yaw)
    plant(s, 5.2, 4.2, F, .95), plant(s, -.6, 4.25, F, .8)
    def curtain(x, z, ww, m='linen'):
        for q in (-1, 1):
            c = x + q * (ww / 2 + .02)
            P = [(c + (i / 16 - .5) * .46, 4.50 + .035 * math.sin(i / 16 * math.tau * 4)) for i in range(17)]
            v = [(a, b, zz) for zz in (z - .85, z + .78) for a, b in P]
            f = [(i, i + 1, 18 + i, 17 + i) for i in range(16)]
            obj('窗帘', np_mesh('窗帘', v, f + [t[::-1] for t in f]), m)
        s.tubes('帘杆', [[(x - ww / 2 - .3, 4.50, z + .80), (x + ww / 2 + .3, 4.50, z + .80)]], .014, 'in_black')
    for t, z, ww in SW:
        curtain(t, z, ww, 'denim' if z > 4 and t < 0 else 'linen')
    # 玄关、和室、卫浴
    s.solid('鞋柜', (.34, 1.1, .95), (-1.26, 3.95, F + .48), 'in_wood'), [box('鞋', (.09, .25, .08), (-2.2 + k * .12 + (k // 2) * .1, 3.75, F + .05), ('in_dark', 'in_white')[k // 2], .012) for k in range(4)], box('伞筒', (.2, .2, .45), (-2.42, 4.4, F + .22), 'in_gray', 0), GD.put(card('画1', .4, .4, .02), (-1.075, 2.6, F + 1.3), PI / 2)
    box('榻榻米', (2.9, 3.4, .03), (-4.13, 2.86, F + .015), 'tatami', 0), [box('席边', (.05, 3.4, .004), (-5.1 + k * .97, 2.86, F + .032), 'in_dark', 0) for k in range(3)], s.solid('矮桌', (1.1, .7, .05), (-4.2, 2.8, F + .33), 'in_dark', .012), [box('坐垫', (.52, .52, .06), (-4.2 + q, 2.8, F + .06), 'denim', .02) for q in (-.85, .85)], s.solid('衣柜', (.5, 1.6, 1.9), (-5.32, 2.2, F + .95), 'in_wood')
    box('浴地', (2.0, 5.6, .012), (-4.62, -1.77, F + .006), 'bath', 0), box('浴墙', (.012, 5.6, 2.0), (-5.58, -1.77, F + 1.0), 'bath', 0), s.solid('浴缸', (.80, 1.6, .55), (-5.15, -.05, F + .28), 'in_white', .03), box('浴水', (.62, 1.4, .02), (-5.15, -.05, F + .50), 'surf2', 0), box('洗手柜', (.5, .8, .78), (-5.32, -2.2, F + .39), 'in_white', 0), s.hit((-5.32, -2.2, F + .4), (.5, .8, .8)), box('镜', (.02, .7, .9), (-5.56, -2.2, F + 1.5), 'steel_in', 0), lathe('洗手盆', [(0, .0), (.12, .0), (.20, .10), (.185, .10), (.11, .02)], 'in_white', (-5.30, -2.2, F + .78), n=22)
    lathe('马桶', [(0, 0), (.13, 0), (.12, .2), (.19, .38), (.20, .41), (0, .42)], 'in_white', (-5.0, -3.9, F), n=20), box('水箱', (.20, .42, .38), (-5.42, -3.9, F + .58), 'in_white', .02), s.hit((-5.15, -3.9, F + .3), (.7, .42, .6))
    # 二楼两间卧室
    def bed(x, yy, ww, m):
        s.solid('床架', (ww, 2.05, .28), (x, yy, F2 + .16), 'in_wood'), box('床垫', (ww - .06, 1.98, .20), (x, yy, F2 + .40), 'linen', .04), box('被子', (ww, 1.35, .13), (x, yy + .32, F2 + .53), m, .05), box('床头', (ww + .06, .05, .85), (x, yy - 1.04, F2 + .45), 'in_wood', 0)
        for q in ((-.36, .36) if ww > 1.2 else (0,)):
            box('枕头', (.52, .34, .13), (x + q, yy - .72, F2 + .56), 'linen', .045)
        s.seat(x + ww / 2 - .12, yy + .4, F2 + .06, 0.)
    bed(2.6, .25, 1.5, 'denim'), bed(-4.7, 3.35, .98, 'surf2')
    s.solid('衣橱', (1.8, .55, 2.0), (4.6, -.62, F2 + 1.0), 'in_white'), box('橱缝', (.01, .01, 1.9), (4.6, -.34, F2 + 1.), 'in_gray', 0), s.solid('床头柜', (.42, .38, .48), (1.45, -.55, F2 + .24), 'in_wood'), lathe('台灯', [(0, 0), (.07, 0), (.015, .03), (.015, .22), (.12, .22), (.08, .40), (0, .40)], 'bulb_on', (1.45, -.55, F2 + .48), n=16)
    s.solid('书桌', (.55, 1.2, .04), (-1.80, 3.5, F2 + .72), 'in_wood'), [box('桌腿', (.04, .04, .70), (-1.80 + a * .24, 3.5 + b * .55, F2 + .35), 'in_wood', 0) for a in (-1, 1) for b in (-1, 1)], chair_(s, -2.35, 3.5, F2, 0., 'in_wood'), GD.put(GD.get('bs1', None), (-1.58, 3.5, F2 + .745), PI / 2, 0, .8), box('笔记本', (.24, .33, .015), (-1.85, 3.5, F2 + .75), 'in_gray', 0)
    for i, (x, yy, yaw) in enumerate(((5.555, 2.6, PI / 2), (-5.555, 2.2, -PI / 2))):
        GD.put(card(f'招贴{(5, 3)[i]}', .55, .75, .01), (x, yy, F2 + 1.1), yaw)
    for nm, x, yy, z, p, hx, hy in (('客厅', 3.0, 2.4, F, 30, 0, 0), ('厨房', 3.6, -2.7, F, 24, 0, 0), ('玄关', -1.8, 2.6, F, 9, 0, 0), ('走廊', -1.8, -2.6, F, 8, 0, 0), ('和室', -4.1, 2.8, F, 16, 0, 0), ('卫浴', -4.6, -1.8, F, 14, 0, 0), ('主卧', 2.2, 1.8, F2, 24, 0, 0), ('次卧', -3.5, 3.0, F2, 15, 0, 0), ('楼道', -2.2, -1.5, F2, 9, 0, 0)):
        zc = (F2 - .25) if z == F else T - .03
        s.on('inside'), lathe('吸顶灯', [(0, -.08), (.16, -.07), (.24, -.02), (.25, 0), (0, 0)], 'panel_on', (x, yy, zc), n=24), s.light((x, yy, zc - .12), p, '#ffe9c8', .5)
    s.room('一层', (0, 0, F + 1.35), (5.6, 4.6, 1.35), .55), s.room('二层', (0, 0, F2 + 1.3), (5.6, 4.6, 1.3), .55)
    s.spot(5.0, 2.5, F + .8, '看会儿电视', '地方台在播《湘南のいま》：今天江之岛能看到富士山。'), s.spot(1.75, -3.7, F + 1.1, '开冰箱', '麦茶、半个西瓜、一盒没吃完的炸鸡。'), s.spot(-.55, -2.9, F + 1.1, '看看书架', '《坡道と電車》《海街》……书脊都晒褪色了。'), s.spot(-4.9, -2.2, F + 1.1, '洗把脸', '水很凉，带一点铁的味道。')


BUILD = dict(store=store, cafe=cafe, house=house)


def build(which):
    global GD
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    kit.reset()
    B.clear()
    GD.__init__()
    R.seed(41)
    BUILD[which]()
    use('goods')
    GD.done()
    return B[which]
