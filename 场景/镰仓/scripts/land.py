"""地面：日坂、134 号、铁轨、道砟、道口板、路沿、海侧步道、海堤、沙滩。"""
import math

import bpy
import numpy as np

from kit import *
from kit import R, RN, WEB

EAST = -84 if WEB else -97                                                     # 网页版再往东由 along.py 接着铺
import mats  # noqa

DECK = (-4.75, 5.35)          # 道口板的 X 范围


def right_z(x, y):
    """右侧步道和广场：贴着坡道，往右降到广场的平地"""
    w = min(1, max(0, (x - curb_r(y) - 1.6) / 5))
    w = w * w * (3 - 2 * w)
    return ground(curb_r(y), y) * (1 - .82 * w) + curb_h(y) - .02


def curb_h(y):
    """右路沿高度：坡上 15 厘米，到道口前降平（实拍里广场和路面几乎是平的）"""
    return .025 + .125 * min(1, max(0, (-y - 7.5) / 3))


def grid(name, xs, ys, zf, m, hole=None):
    X, Y = np.meshgrid(xs, ys)
    Z = np.vectorize(zf)(X, Y)
    n, k = X.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing='ij')
    F = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], -1).reshape(-1, 4)
    if hole is not None:
        c = np.stack([X, Y], -1).reshape(-1, 2)[F].mean(1)
        F = F[~np.array([hole(*p) for p in c])]
    return obj(name, np_mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3), F), m)


def road_z(x, y):
    z = ground(x, y)
    if abs(y) < 1.72 and not DECK[0] + .02 < x < DECK[1] - .02:
        z = min(z, -.42)
    elif abs(y) < 1.42:
        z = -.12
    crown = .05 * max(0, 1 - ((y - 7) / 3.2) ** 2) if 3.8 < y < 10 else 0
    return z + crown + .006 * math.sin(x * 1.7 + y * .9) + .005 * math.sin(x * .8 - y * 2.1)


def curb(name, pts, h=.15, w=.15, step=.6, zf=ground, m='curbstone'):
    """一块一块的路沿石，块与块有缝、略微错位"""
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    o = None
    base = box(name, (step - .012, w, h + .25), (0, 0, 0), m, bevel=.014)
    obs = []
    for s in np.arange(step / 2, d[-1], step):
        a, b = [np.array([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]) for t in (s - step / 2, s + step / 2)]
        c, u = (a + b) / 2, b - a
        za, zb = zf(*a), zf(*b)
        obs.append(dup(base, (c[0] + R.gauss(0, .004), c[1] + R.gauss(0, .004), (za + zb) / 2 + h - (h + .25) / 2 + R.gauss(0, .003)),
                       (R.gauss(0, .008), -math.atan2(zb - za, step), math.atan2(u[1], u[0]) + R.gauss(0, .006))))
    bpy.data.objects.remove(base)
    return obs


def track():
    prof = np.array([(-.061, -.153), (.061, -.153), (.061, -.142), (.012, -.126), (.008, -.05), (.0325, -.036), (.0325, -.006), (.026, 0), (-.026, 0), (-.0325, -.006), (-.0325, -.036), (-.008, -.05), (-.012, -.126), (-.061, -.142)])
    n = len(prof)
    for s in (-1, 1):
        y = s * (.5335 + .0325)
        V = np.array([[x, y + p[0], p[1]] for x in (EAST, 97) for p in prof])
        F = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        o = obj('钢轨', np_mesh('钢轨', V, F, smooth=False, mat_idx=[1 if 5 <= i <= 8 else 0 for i in range(n)]), ['rail_side', 'rail_top'])
    sl = box('枕木', (.21, 2.05, .15), (0, 0, 0), 'sleeper', .012)
    for x in np.arange(max(EAST, -92), 92, .62):
        if not DECK[0] - .1 < x < DECK[1] + .1:
            dup(sl, (x, R.gauss(0, .02), -.235), (0, 0, R.gauss(0, .012)))
    bpy.data.objects.remove(sl)
    # 道砟：5 种一米见方的石子块，随机转向铺开
    import bmesh as bm_
    b = bm_.new()
    bm_.ops.create_icosphere(b, subdivisions=1, radius=1)
    sv = np.array([v.co[:] for v in b.verts])
    sf = np.array([[v.index for v in f.verts] for f in b.faces])
    b.free()
    P = []
    for k in range(5):
        N = 1050
        c = np.stack([RN.uniform(-.52, .52, N), RN.uniform(-1.62, 1.62, N), np.zeros(N)], 1)
        c[:, 2] = -.24 + RN.uniform(-.05, .055, N) - np.clip(np.abs(c[:, 1]) - 1.15, 0, 1) * .42
        r = RN.uniform(.022, .042, (N, 1, 1)) * RN.uniform(.6, 1.25, (N, 1, 3)) * RN.uniform(.78, 1.2, (N, len(sv), 1))
        q = RN.normal(size=(N, 4))
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        w, x, y, z = q.T
        Q = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
        V = np.einsum('nij,nvj->nvi', Q, sv[None] * r) + c[:, None]
        F = (sf[None] + np.arange(N)[:, None, None] * len(sv)).reshape(-1, 3)
        P.append(obj('道砟', np_mesh('道砟', V.reshape(-1, 3), F, smooth=False), 'ballast', (0, 0, -99)))
    for x in np.arange(-92, 92, 1.):
        if not DECK[0] - .45 < x < DECK[1] + .45:
            dup(R.choice(P), (x + .5, 0, 0), (0, 0, math.pi * R.randint(0, 1)))
    for p in P:
        bpy.data.objects.remove(p)
    # 道口板：轨间一条、两侧各一条，留轮缘槽
    k = 0
    x = DECK[0]
    while x < DECK[1] - .1:
        w = min(1.83, DECK[1] - x)
        for y, d in ((0, .90), (.99, .78), (-.99, .78)):
            box('道口板', (w - .012, d, .13), (x + w / 2, y, -.069 + R.gauss(0, .0025)), 'deck', .01, (R.gauss(0, .002), 0, 0))
            for ex in (.12, w - .12):
                for ey in (-.3, .3):
                    cyl('板螺栓', .022, .006, (x + ex, y + ey, -.006), 'steel_black', n=10)
        x += w
        k += 1


def spikes():
    """道口两端的黄色防闯入齿垫"""
    use('铁轨')
    V, F = [], []
    for i in range(7):
        for j in range(5):
            x, y, w, d, h = i * .085, j * .115, .036, .046, .085
            b = len(V)
            V += [(x - w, y - d, 0), (x + w, y - d, 0), (x + w, y + d, 0), (x - w, y + d, 0), (x, y - d * .75, h), (x, y + d * .75, h)]
            F += [(b, b + 1, b + 4), (b + 1, b + 2, b + 5, b + 4), (b + 2, b + 3, b + 5), (b + 3, b, b + 4, b + 5)]
    b = len(V)
    V += [(-.05, -.07, 0), (.57, -.07, 0), (.57, .54, 0), (-.05, .54, 0)]
    F += [(b, b + 1, b + 2, b + 3)]
    me = bpy.data.meshes.new('齿垫')
    me.from_pydata(V, [], F)
    q = obj('齿垫', me, 'spike_yellow', (0, 0, -99), smooth=False)
    for x0 in (DECK[0] - 1.32, DECK[0] - .68, DECK[1] + .10, DECK[1] + .74):
        for y0, z in ((-.40, -.115), (.06, -.115), (.72, -.13), (1.14, -.17), (-1.12, -.13), (-1.60, -.17)):
            dup(q, (x0 + R.gauss(0, .006), y0, z), (R.gauss(0, .02), R.gauss(0, .02), R.gauss(0, .015)))
    bpy.data.objects.remove(q)


def bar_fence(x0, x1, y):
    """铁轨靠陆一侧：奶白竖条锈栏杆，银色圆扶手，坐在混凝土矮沿上"""
    use('奶白栏杆')
    for x in np.arange(x0, x1, 2.0):
        box('栏杆矮沿', (1.995, .30, .42), (x + 1, y, .02 + R.gauss(0, .004)), 'curbstone', .018)
    P = [[(x, y, .22), (x, y, 1.20)] for x in np.arange(x0 + .12, x1, .118)]
    obj('竖条', tube_mesh('竖条', P, .0125, 8), 'cream_rust')
    obj('下横杆', tube_mesh('下横杆', [[(x0, y, .33), (x1, y, .33)], [(x0, y, 1.17), (x1, y, 1.17)]], .017, 8), 'cream_rust')
    obj('圆扶手', tube_mesh('圆扶手', [[(x0, y, 1.245), (x1, y, 1.245)]], .038, 16), 'rail_silver')
    for x in np.arange(x0, x1 + .1, 2.0):
        cyl('栏杆柱', .036, 1.12, (x, y, .2), 'cream_rust', n=16)
        cyl('柱头', .046, .05, (x, y, 1.225), 'yellow_paint', n=16, bevel=.012)


def rc_fence(x0, x1, y):
    """铁轨靠海一侧：混凝土柱 + 压顶梁 + 两道横杆"""
    use('混凝土栏杆')
    for x in np.arange(x0, x1, 2.0):
        box('底梁', (1.996, .34, .46), (x + 1, y - .02, -.10), 'balustrade', .015)
        box('压顶梁', (1.992, .27, .15), (x + 1, y, .95 + R.gauss(0, .003)), 'balustrade', .02)
        for z in (.36, .62):
            box('横杆', (1.8, .07, .11), (x + 1, y, z), 'balustrade_bar', .012)
        box('栏柱', (.21, .21, .86), (x + .02, y, .49), 'balustrade', .02)


def drain(y, xa, xb):
    """横贯坡道的排水格栅"""
    use('地面')
    z = lambda x: road_z(x, y) + .008
    n = int((xb - xa) / .99)
    base = [box('格栅框', (.985, .02, .03), (0, s * .165, -.012), 'galv_dark', .002) for s in (-1, 1)]
    base += [box('格栅条', (.006, .31, .03), (-.48 + i * .032, 0, -.012), 'galv_dark', 0) for i in range(31)]
    base += [box('格栅底', (.985, .33, .01), (0, 0, -.10), 'steel_black', 0)]
    q = join('排水格栅', base)
    for i in range(n):
        dup(q, (xa + .5 + i * .99, y, z(xa + .5 + i * .99)), (math.atan2(ground(0, y + .2) - ground(0, y - .2), .4), 0, 0))
    bpy.data.objects.remove(q)


def manhole(x, y, r=.31):
    z = road_z(x, y)
    a = (math.atan2(ground(x, y + .2) - ground(x, y - .2), .4), 0, R.uniform(0, 3))
    bs = [lathe('井圈', [(r, .0), (r + .035, .004), (r + .04, 0)], 'galv_dark', n=48), lathe('井盖', [(0, .004), (r - .012, .004), (r - .008, 0)], 'steel_black', n=48)]
    for i in range(-6, 7):
        for j in range(-6, 7):
            px, py = i * .044 + (j % 2) * .022, j * .040
            if math.hypot(px, py) < r - .03:
                bs.append(box('井盖纹', (.026, .012, .004), (px, py, .005), 'galv_dark', 0, (0, 0, .785 * (1 if (i + j) % 2 else -1))))
    o = join('井盖', bs)
    o.location, o.rotation_euler = (x, y, z + .003), a


def islands():
    arc = lambda cx, cy, r, a, b, n=9: [(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]
    for pts, nm in ((arc(-3.55, 2.75, .95, -80, 60) + [(-5.0, 3.7), (-96, 3.75), (-96, 1.85)], '左安全岛'), ([(96, 1.85), (96, 4.45), (9.4, 4.42), (7.0, 3.85), (5.2, 3.7)] + arc(4.95, 2.75, .92, 110, 262), '右安全岛')):
        slab(nm, pts, .10, .3, 'seawalk', .03)
        curb(nm + '路沿', pts + pts[:1] if 0 else pts, .125, .13, .5, lambda x, y: -.02)
    for x0, s in ((-3.9, 1), (5.25, -1)):
        for i in range(4):
            for j in range(2):
                tactile_tile(x0 + s * i * .30, 2.25 + j * .30 + abs(i - 1.5) * .05, .112, .18 * s * (i - 1.5))


_T = []


def tactile_tile(x, y, z, rot=0.):
    if not _T:
        bs = [box('盲道', (.295, .295, .02), (0, 0, 0), 'tactile', .004)]
        bs += [cyl('点', .013, .006, (-.11 + i * .055, -.11 + j * .055, .009), 'tactile', n=8, r2=.009) for i in range(5) for j in range(5)]
        _T.append(join('盲道砖', bs))
        _T[0].location = (0, 0, -99)
    try:
        dup(_T[0], (x, y, z), (0, 0, rot))
    except ReferenceError:
        _T.clear()
        tactile_tile(x, y, z, rot)


def seawall(x0, x1, top, foot, zb, zt=.06, joint=6.):
    """海堤朝海的一面：top / foot 是墙顶、墙脚的 y。分格够密，水渍才烤得进顶点色；每隔几米一道伸缩缝，两排泄水孔"""
    xs, k = np.linspace(x0, x1, int((x1 - x0) / .55) + 1), np.linspace(0, 1, 18)
    n, m = len(xs), len(k)
    V = [(x, top + (foot - top) * t, zt + (zb - zt) * t) for x in xs for t in k]
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]    # 法线朝海
    obj('海堤面', np_mesh('海堤面', V, F, smooth=False), 'seawall_c')
    lean, at = math.atan2(foot - top, zt - zb), lambda z: top + (foot - top) * (zt - z) / (zt - zb)
    for x in np.arange(x0 + joint / 2, x1, joint):
        box('海堤缝', (.035, .02, (zt - zb) / math.cos(lean)), (x, at((zt + zb) / 2), (zt + zb) / 2), 'steel_black', 0, (lean, 0, 0))
    for i, x in enumerate(np.arange(x0 + 1.5, x1, 3.)):
        z = zb + (3.4 if i % 2 else 5.6)
        cyl('海堤孔', .045, .05, (x, at(z) - .01, z), 'steel_black', (-math.pi / 2, 0, 0), n=10)


def seaside():
    slab('海侧步道', [(-97, 10.05), (97, 10.05), (97, 12.65), (-97, 12.65)], .10, .4, 'seawalk', 0)
    curb('134 路沿', [(max(EAST, -90), 10.0), (90, 10.0)], .17, .16, .6, lambda x, y: -.09)
    for x in np.arange(max(EAST, -90), 90, 2.0):
        if not 9.3 < x + 1 < 13.2:
            box('海堤压顶', (1.985, .36, .24), (x + 1, 12.82, .20 + R.gauss(0, .003)), 'concrete_dark', .018)
    slab('海堤顶', [(EAST, 12.62), (97, 12.62), (97, 13.6), (EAST, 13.6)], .08, .5, 'concrete_dark', 0)
    seawall(EAST, 97, 13.12, 13.36, -8.7)
    # 立柱和链条
    ps = [x for x in np.arange(-90.4, 90, 3.0) if x > EAST and not 8.0 < x < 14.4]
    base = join('钢索柱', [box('柱', (.20, .20, .86), (0, 0, .43), 'balustrade', .025), box('柱帽', (.17, .17, .05), (0, 0, .87), 'balustrade', .02)] + [box('索夹', (.05, .23, .035), (0, 0, z), 'galv', .006) for z in (.30, .45, .60, .75)])
    for x in ps:
        dup(base, (x, 12.45, .10), (R.gauss(0, .01), R.gauss(0, .01), R.gauss(0, .02)))
    bpy.data.objects.remove(base)
    ch = [sag((a, 12.35, .10 + h), (b, 12.35, .10 + h), .012, 8) for a, b in zip(ps, ps[1:]) if b - a < 3.2 for h in (.30, .45, .60, .75)]
    obj('钢索', tube_mesh('钢索', ch, .008, 6), 'galv')
    # 下沙滩的平台和栏杆（正对斑马线）
    use('海侧栏杆')
    slab('观海平台', [(9.2, 12.6), (13.4, 12.6), (13.4, 14.6), (9.2, 14.6)], .10, .35, 'seawalk', .02)
    box('平台柱墩', (4.56, 2.1, 8.7), (11.3, 13.75, -4.37), 'concrete', .03)                  # 平台底下的实心墩子
    box('平台挡边', (4.2, .16, .22), (11.3, 14.55, .2), 'concrete_dark', .015)
    T = []
    rail = lambda a, b, zs: [T.append([(a[0], a[1], z), (b[0], b[1], z)]) for z in zs]
    rail((9.45, 14.5), (13.15, 14.5), (.42, 1.02)), T.append([(9.45, 14.5, 1.25), (13.15, 14.5, 1.25)])
    for a, b in (((9.45, 14.5), (9.2, 12.7)), ((13.15, 14.5), (13.4, 12.7))):
        rail(a, b, (.42, .72, 1.02, 1.25))
    obj('栏杆横', tube_mesh('栏杆横', T, .021, 10), 'galv')
    V = [[(x, 14.5, .42), (x, 14.5, 1.02)] for x in np.arange(9.62, 13.1, .185)]
    obj('栏杆竖', tube_mesh('栏杆竖', V, .009, 8), 'galv')
    V = [[(x, y, .1), (x, y, 1.27)] for x, y in ((9.45, 14.5), (10.68, 14.5), (11.92, 14.5), (13.15, 14.5), (9.2, 12.7), (13.4, 12.7))]
    obj('栏杆柱', tube_mesh('栏杆柱', V, .030, 12), 'galv')
    # 两侧通往沙滩的扶手
    V = []
    for s, x0 in ((-1, 9.2), (1, 13.4)):
        for h in (.45, .85, 1.2):
            V.append([(x0, 13.1, h), (x0 + s * 12, 13.42, h - 8.14)])
        for k in range(1, 13):
            V.append([(x0 + s * k, 13.1 + k * .0267, .1 - k * .678), (x0 + s * k, 13.1 + k * .0267, 1.2 - k * .678)])
    obj('下海扶手', tube_mesh('下海扶手', V, .021, 8), 'galv')
    for i in range(43):                                                         # 一直修到沙面；每级底下是实心的
        for s, x0 in ((-1, 9.2), (1, 13.4)):
            x, z = x0 + s * (.15 + i * .28), .0 - i * .19
            box('台阶', (.30, 1.35, .18), (x, 13.95, z), 'concrete', .012)
            if z > -8.1:
                box('梯身', (.285, 1.27, z + 8.5), (x, 13.94, (z - 8.66) / 2), 'seawall_c', 0)
    for i in range(8):
        tactile_tile(10.1 + i * .3, 10.62, .11), tactile_tile(10.1 + i * .3, 10.92, .11)
    use('地面')
    # 沙滩和近岸
    zf = lambda x, y: float(np.interp(y, [13, 16, 40, 58, 75, 120], [-8.1, -8.0, -8.6, -9.9, -10.9, -13])) + .10 * math.sin(x * .21 + y * .13) + .06 * math.sin(x * .55 - y * .3)
    grid('沙滩', np.linspace(-160, 160, 160), np.linspace(13.2, 120, 90), zf, 'sand')


def build():
    use('地面')
    # 路面：近处密，远处疏
    grid('路面', np.arange(-16, 16.01, .25), np.r_[np.arange(-44, 10.01, .25)], road_z, 'asphalt')
    for nm, a, b in (('路面左', -97, -16), ('路面右', 16, 97)):
        grid(nm, np.linspace(a, b, 90), np.arange(-3.4, 10.01, .5), road_z, 'asphalt')
    grid('日坂上段', np.linspace(-34, 34, 90), np.linspace(-120, -44, 70), ground, 'asphalt')
    grid('岔路', np.linspace(-34, -16, 40), np.linspace(-44, -11, 60), ground, 'asphalt')
    # 右侧步道 + 广场
    ys = np.arange(-43, -1.85, .25)
    U = np.linspace(0, 1, 40) ** 1.4
    V = np.array([[(curb_r(y) + .1) + u * (30 - curb_r(y)), y, right_z((curb_r(y) + .1) + u * (30 - curb_r(y)), y)] for y in ys for u in U])
    i, j = np.meshgrid(np.arange(len(ys) - 1), np.arange(39), indexing='ij')
    F = np.stack([i * 40 + j, i * 40 + j + 1, (i + 1) * 40 + j + 1, (i + 1) * 40 + j], -1).reshape(-1, 4)
    c = V[F].mean(1)
    obj('右侧步道', np_mesh('右侧步道', V, F), 'asphalt_old')
    curb('右路沿', [(curb_r(y), y) for y in np.r_[np.arange(-43, -7.0, .3), [-7.0]]][::-1], .15, .17, zf=lambda x, y: ground(x, y) - .15 + curb_h(y))
    # 左侧窄步道：路沿 + 侧沟盖板
    ys = np.arange(-9.2, -1.9, .25)
    V = np.array([[x, y, ground(curb_l(y), y) + .10 * min(1, max(0, (y + 9.2) / .8)) + (.02 if k == 0 else 0)] for y in ys for k, x in enumerate((curb_l(y) - .2 - 2.4 * min(1, max(0, (y + 9.2) / 1.6)), curb_l(y) - .18))])
    F = np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(ys) - 1)])
    obj('左侧步道', np_mesh('左侧步道', V, F), 'pavement')
    for y in np.arange(-8.6, -4.1, .5):
        x = curb_l(y) - .02
        z = ground(x, y)
        box('侧沟盖', (.34, .488, .12), (x - .06, y + .25, z + .03 + R.gauss(0, .003)), 'curbstone', .01, (math.atan2(ground(x, y + .5) - z, .5), 0, .19 + R.gauss(0, .006)))
    use('铁轨')
    track()
    spikes()
    bar_fence(7.6, 91.6, -1.98)
    rc_fence(6.5, 90.5, 1.98), rc_fence(-90.6, -6.6, 1.98)
    drain(-5.35, -4.3, 5.4), manhole(-2.2, -6.9), manhole(2.6, 5.7, .33), manhole(-6.5, 8.2)
    use('地面')
    islands()
    seaside()
