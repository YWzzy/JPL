"""道口设备：警报机、遮断机、标志、凸面镜、防护桩。尺寸按日本第一种道口的常见规格。"""
import math

import bpy
import numpy as np

import mats  # noqa
from kit import *
from kit import R

GATES = []           # 遮断杆对象，短片里要动
LAMPS = []           # (灯对象, 第几只)


def crossbuck(z, face):
    """叉形牌：两块 1.2 米黄黑斜板"""
    for a in (1, -1):
        box('叉牌', (1.16, .022, .165), (0, face * (.075 + .012 * a), z), 'stripe_board', .003, (0, math.radians(a * 40), 0))
    cyl('叉牌螺栓', .02, .02, (0, face * .10, z), 'galv', (math.pi / 2, 0, 0), 10)


def signal_lamp(x, z, face, on):
    """警报灯：黑背板圆盘 + 深遮光罩 + 红镜片"""
    y = face * .10
    rot = (math.pi / 2 if face < 0 else -math.pi / 2, 0, 0)
    lathe('灯壳', [(0, -.09), (.07, -.085), (.105, -.03), (.108, .0), (.135, .002), (.135, .014), (.100, .016)], 'black_paint', (x, y, z), rot, 28)
    n = 26
    a = np.linspace(math.radians(-15), math.radians(195), n)              # 半筒形的遮光罩
    L = .17 + .05 * np.sin(np.clip(a, 0, math.pi))
    V = [(x + .112 * math.cos(t), y + face * .012, z + .112 * math.sin(t)) for t in a] + [(x + .116 * math.cos(t), y + face * (.012 + l), z + .116 * math.sin(t) - .012) for t, l in zip(a, L)]
    o = obj('遮光罩', np_mesh('遮光罩', V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), 'black_paint')
    o.modifiers.new('t', 'SOLIDIFY').thickness = .004
    l = lathe('镜片', [(.100, .0), (.086, .018), (.055, .032), (.02, .039), (0, .040)], 'red_on' if on else 'red_off', (x, y + face * .014, z), rot, 28)
    LAMPS.append(l)
    tube('灯臂', [(x, y - face * .07, z), (x, y - face * .10, z + .05), (0, 0, z + .09)], .016, 'black_paint')


def signal(x, y, face, on, sgn, z0=.02):
    """一根警报机。face -1 朝坡上（镜头），+1 朝海；灯竖排，上下交替亮"""
    use('警报机')
    c = coll('警报机')
    had = set(c.objects)
    cyl('基座', .20, .10, (0, 0, -.02), 'concrete', n=4)
    lathe('柱脚', [(.12, 0), (.12, .03), (.075, .04), (.075, .30), (.056, .33)], 'black_paint', (0, 0, .06), n=20)
    cyl('柱', .0505, 3.55, (0, 0, .1), 'stripe_post', n=24)
    cyl('柱帽', .058, .04, (0, 0, 3.64), 'black_paint', n=20, bevel=.01)
    crossbuck(3.32, face)
    crossbuck(3.32, -face)
    for f in (face, -face):
        signal_lamp(sgn * .19, 2.66, f, on == 0)
        signal_lamp(sgn * .19, 2.24, f, on == 1)
    # 列车方向指示器 + 扬声器
    box('指示器', (.40, .15, .30), (0, 0, 1.44), 'black_paint', .012)
    for i, s in enumerate(('ふみきり', 'ちゅうい')):
        text('字屏', s, .075, (0, face * .078, 1.50 - i * .11), 'led_red' if i == 0 else 'red_off', (math.pi / 2, 0, 0 if face < 0 else math.pi))
    lathe('喇叭', [(.035, 0), (.04, .08), (.06, .13), (.12, .20), (.125, .205), (.11, .20), (.03, .10)], 'gray_paint', (-sgn * .10, 0, 3.05), (math.radians(60), 0, math.radians(30)), 20)
    box('继电器箱', (.24, .16, .34), (-sgn * .02, -face * .13, 1.05), 'gray_paint', .012)
    tube('柱上线管', [(.03, -face * .06, .1), (.03, -face * .06, 3.2)], .013, 'cable')
    for z in (.9, 1.8, 2.45, 2.95):
        cyl('抱箍', .060, .035, (0, 0, z), 'galv', n=18)
    o = join('警报机', [q for q in c.objects if q not in had and q not in LAMPS])
    o.location = (x, y, z0)
    for i, l in enumerate(LAMPS[-4:]):
        l.location += Vector((x, y, z0))
        l['slot'] = i % 2
    return o


def gate(x, y, sgn, L, down=1., z0=.02, face=-1, sagk=1.):
    """遮断机：黄黑机箱 + 配重 + FRP 杆。杆绕箱轴转，down=1 放平"""
    use('遮断机')
    c = coll('遮断机')
    had = set(c.objects)
    lathe('机座', [(.17, 0), (.17, .025), (.085, .035), (.085, .52), (.12, .54)], 'black_paint', (0, 0, 0), n=20)
    box('机箱', (.36, .42, .40), (0, 0, .76), 'stripe_box', .02)
    box('机箱盖', (.40, .46, .035), (0, 0, .975), 'yellow_paint', .012)
    box('检修门', (.30, .012, .30), (0, face * .212, .75), 'yellow_paint', .004)
    text('编号', '2', .09, (.0, face * .222, .74), 'sign_black')
    cyl('转轴', .06, .60, (0, .30, .86), 'steel_black', (math.pi / 2, 0, 0), 20)
    b = join('遮断机', [q for q in c.objects if q not in had])
    b.location = (x, y, z0)
    had = set(c.objects)
    # 杆：沿局部 +X 伸出，软杆自重下垂
    n = 40
    X = np.linspace(.12, L, n)
    dz = -.045 * sagk * (X / 4.) ** 2
    P = np.stack([X, np.zeros(n), dz], 1)
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    rr = np.linspace(.032, .017, n)[:, None]
    V = np.stack([np.repeat(P[:, :1], 12, 1), rr * np.cos(a)[None], P[:, 2:3] + rr * np.sin(a)[None]], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(12), indexing='ij')
    F = np.stack([i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j], -1).reshape(-1, 4)
    obj('杆', np_mesh('杆', V, F[:, ::-1]), 'stripe_arm')
    zz = lambda u: float(np.interp(u, X, dz))
    for u in np.arange(.9, L - .2, 1.05):
        for k, m in ((-.045, 'reflect_red'), (0, 'reflect_white'), (.045, 'reflect_red')):
            cyl('反光带', float(np.interp(u, X, rr[:, 0])) + .003, .038, (u + k - .019, 0, zz(u)), m, (0, math.pi / 2, 0), 12)
    box('杆座', (.42, .09, .10), (.08, 0, 0), 'black_paint', .015)
    box('配重臂', (.62, .05, .09), (-.30, .0, 0), 'black_paint', .01)
    box('配重', (.20, .14, .26), (-.55, .0, -.02), 'stripe_box', .02)
    for u in (1.35, 2.25):
        tube('警示软管', [(u, 0, zz(u) - .02), (u + .03, .01, zz(u) - .2), (u - .02, .02, zz(u) - .46)], .009, 'plastic_yellow', smooth_pts=5)
    arm = join('遮断杆', [q for q in c.objects if q not in had])
    if sgn < 0:                                             # 朝 -X 伸的杆：绕 z 转 180
        arm.rotation_mode = 'ZXY'
    arm.location = (x, y + .33 * (1 if face < 0 else -1), z0 + .86)
    arm['sgn'] = sgn
    GATES.append(arm)
    set_gate(arm, down)
    return arm


def set_gate(o, down):
    """down 1 放平，0 竖起 82 度"""
    a = math.radians(82) * (1 - down)
    s = o['sgn']
    o.matrix_basis = Matrix.Translation(o.location) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, 'Z') @ Matrix.Rotation(-a, 4, 'Y')


def disc(name, r, m, loc, face=-1, d=.003, n=48):
    return cyl(name, r, d, loc, m, (math.pi / 2 if face < 0 else -math.pi / 2, 0, 0), n)


def post(x, y, h, r=.030, m='galv', z=None, foot=True):
    z = ground(x, y) if z is None else z
    cyl('杆', r, h, (x, y, z), m, n=18)
    cyl('杆帽', r + .003, .012, (x, y, z + h), m, n=18)
    if foot:
        cyl('反光脚套', r + .006, .13, (x, y, z + .10), 'reflect_yellow' if 'reflect_yellow' in MATS else 'yellow_paint', n=18)
        cyl('脚套黑', r + .012, .10, (x, y, z), 'steel_black', n=18)
    return z


def no_parking(x, y, h, z=None):
    z = post(x, y, h + .32, .030, z=z)
    c = z + h
    disc('底', .300, 'sign_red', (x, y - .036, c))
    disc('蓝', .232, 'sign_blue', (x, y - .0395, c), d=.0012)
    box('斜杠', (.50, .0012, .066), (x, y - .0415, c), 'sign_red', 0, (0, math.radians(45), 0))
    disc('背', .302, 'sign_back', (x, y - .033, c), d=.002)


def tri(name, r, m, loc, d, face=-1, up=True):
    a = [math.pi / 2 + i * 2 * math.pi / 3 for i in range(3)]
    P = []
    for t in a:                                            # 圆角三角
        c = np.array([math.cos(t), math.sin(t)]) * (r - .09 * r)
        for k in np.linspace(-1.05, 1.05, 7):
            P.append(c + .09 * r * np.array([math.cos(t + k), math.sin(t + k)]))
    n = len(P)
    V = [(p[0], 0, p[1]) for p in P] + [(p[0], d, p[1]) for p in P]
    F = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.update()
    return obj(name, me, m, loc, smooth=False)


def walker(x, y, z, s, m):
    """标志上的行人"""
    disc('头', .034 * s, m, (x, y, z + .155 * s), d=.0008, n=20)
    for a, b, w in (((0, .115), (0, -.01), .052), ((0, -.01), (.055, -.14), .030), ((0, -.01), (-.055, -.14), .030), ((0, .10), (.072, .0), .022), ((0, .10), (-.072, .0), .022)):
        p, q = np.array(a) * s, np.array(b) * s
        d = q - p
        box('肢', (float(np.linalg.norm(d)) + w * s * .6, .0008, w * s), (x + (p[0] + q[0]) / 2, y, z + (p[1] + q[1]) / 2), m, 0, (0, -math.atan2(d[1], d[0]), 0))


def crosswalk_sign(x, y, h, z=None):
    z = post(x, y, h + .16, .030, z=z)
    c = z + h
    tri('牌底', .40, 'sign_white', (x, y - .036, c - .05), .004)
    tri('牌蓝', .375, 'sign_blue', (x, y - .038, c - .05), .002)
    walker(x, y - .0392, c - .02, .85, 'sign_white')
    for i in range(5):
        box('斑马', (.045, .0008, .045), (x - .16 + i * .08, y - .0392, c - .20), 'sign_white', 0)


def children_sign(x, y, h):
    """五边形蓝底“学童横断步道”牌"""
    from train import plate
    z = ground(x, y)
    cyl('牌柱', .038, h + .55, (x, y, z), 'cream_rust', n=22)
    cyl('脚套', .046, .26, (x, y, z), 'yellow_paint', n=22)
    had = set(coll(CUR[0]).objects)
    pent = lambda k: [(-.30 * k, -.36 * k), (.30 * k, -.36 * k), (.30 * k, .02 * k), (.03, .44 * k), (-.03, .44 * k), (-.30 * k, .02 * k)]
    plate('牌', pent(1.), [], .003, 'sign_white').location.z = 0
    plate('牌蓝', pent(.945), [], .002, 'sign_blue').location.z = .0024
    boy = [(-.10, .165), (-.075, .205), (-.035, .205), (-.012, .172), (.012, .165), (-.012, .152), (-.018, .125), (-.035, .110), (-.030, .060), (.012, .012), (.004, .000), (-.036, .028), (-.040, -.020), (-.030, -.090), (-.016, -.190), (-.040, -.190), (-.060, -.080), (-.090, -.180), (-.114, -.176), (-.090, -.060), (-.096, .010), (-.118, .020), (-.120, .075), (-.098, .105), (-.090, .125)]
    girl = [(.040, .085), (.046, .118), (.030, .135), (.062, .122), (.094, .138), (.082, .115), (.092, .085), (.076, .055), (.096, .030), (.116, -.030), (.102, -.036), (.090, -.010), (.104, -.062), (.092, -.066), (.106, -.180), (.084, -.180), (.072, -.078), (.052, -.176), (.030, -.172), (.048, -.068), (.036, -.064), (.044, .012), (.008, .000), (.012, .014), (.046, .046)]
    for p in (boy, girl):
        plate('童', [(a, b + .02) for a, b in p], [], .0014, 'sign_white').location.z = .0040
    for p in ([(-.215, -.035), (-.145, -.045), (-.142, .005), (-.212, .015)], [(.150, -.075), (.205, -.082), (.205, -.030), (.150, -.024)], [(-.235, -.290), (.235, -.290), (.235, -.225), (-.235, -.225)]):
        plate('格', p, [], .0014, 'sign_white').location.z = .0040
    o = join('学童牌', [q for q in coll(CUR[0]).objects if q not in had])
    o.location, o.rotation_euler = (x, y - .045, z + h), (math.pi / 2, 0, .10)
    for dz in (-.16, .10):
        cyl('牌箍', .046, .035, (x, y, z + h + dz), 'galv', n=20)


def bicycle(x, y, lean, m):
    """停在栏杆边的通勤自行车，车头朝 +X"""
    c = coll(CUR[0])
    had = set(c.objects)
    r = .325
    ring = lambda cx, rr, n=44: [(cx + rr * math.cos(t), 0, r + .02 + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n)]
    obj('车胎', tube_mesh('车胎', [ring(-.54, r), ring(.54, r)], .017, 8), 'steel_black')
    obj('轮圈', tube_mesh('轮圈', [ring(-.54, r - .026), ring(.54, r - .026)], .008, 6), 'chrome')
    sp = [[(cx, .03 * (-1) ** i, r + .02), (cx + (r - .03) * math.cos(a), 0, r + .02 + (r - .03) * math.sin(a))] for cx in (-.54, .54) for i, a in enumerate(np.linspace(0, 2 * math.pi, 28, endpoint=False))]
    obj('辐条', tube_mesh('辐条', sp, .0012, 4), 'chrome')
    B, S, H1, H2 = (-.10, 0, .30), (-.24, 0, .78), (.36, 0, .74), (.40, 0, .60)
    T = [[S, B], [B, (.20, 0, .42), H2], [(-.21, 0, .66), (.12, 0, .52), H1], [(-.54, .05, .345), B], [(-.54, -.05, .345), B], [(-.54, .05, .345), (-.23, .0, .72)], [(-.54, -.05, .345), (-.23, 0, .72)], [(.34, 0, .80), H2, (.45, .05, .46), (.54, .05, .345)], [H2, (.45, -.05, .46), (.54, -.05, .345)]]
    obj('车架', tube_mesh('车架', [np.array(t) for t in T], .015, 10), m)
    tube('车把', [(.24, .28, .98), (.33, .20, 1.0), (.33, 0, .97), (.33, -.20, 1.0), (.24, -.28, .98)], .011, 'chrome', smooth_pts=5)
    for s in (-1, 1):
        cyl('把套', .016, .11, (.19, s * .28, .975), 'steel_black', (0, math.pi / 2, 0), 10)
    tube('立管', [(.345, 0, .78), (.33, 0, .97)], .013, 'chrome'), tube('座管', [S, (-.27, 0, .90)], .013, 'chrome')
    box('车座', (.25, .17, .07), (-.28, 0, .93), 'steel_black', .03)
    for cx, a0, a1 in ((-.54, 20, 190), (.54, 10, 170)):
        P = [(cx + (r + .03) * math.cos(math.radians(t)), 0, r + .02 + (r + .03) * math.sin(math.radians(t))) for t in np.linspace(a0, a1, 22)]
        obj('挡泥板', tube_mesh('挡泥板', [np.array(P)], .018, 6), m)
    W_ = [[(.42 + i * .053, s * .14, .72), (.41 + i * .062, s * .17, .94)] for i in range(6) for s in (-1, 1)] + [[(.41 + k * .32, -.17 + i * .057, .94), (.42 + k * .27, -.14 + i * .047, .72)] for i in range(7) for k in (0, 1)]
    for zz, w, a, b in ((.72, .14, .42, .69), (.79, .15, .417, .70), (.87, .16, .413, .715), (.94, .17, .41, .73)):
        W_.append([(a, -w, zz), (b, -w, zz), (b, w, zz), (a, w, zz), (a, -w, zz)])
    obj('车筐', tube_mesh('车筐', [np.array(q) for q in W_], .0028, 5), 'galv_dark')
    tube('脚撑', [(-.54, .06, .34), (-.60, .16, .01)], .008, 'chrome')
    cyl('牙盘', .085, .008, (-.10, -.05, .30), 'chrome', (math.pi / 2, 0, 0), 28)
    tube('曲柄', [(-.10, -.07, .30), (-.02, -.08, .16)], .009, 'chrome'), box('脚踏', (.09, .07, .02), (-.02, -.12, .16), 'steel_black', .005)
    lathe('车灯', [(.0, 0), (.028, .01), (.032, .05), (0, .055)], 'chrome', (.60, 0, .62), (0, math.pi / 2, 0), 16)
    o = join('自行车', [q for q in c.objects if q not in had])
    o.location, o.rotation_euler = (x, y, right_ground(x, y) + .005), (lean, 0, R.gauss(0, .05))


def curve_mirror(x, y, h, r, yaw, z=None, tilt=8.):
    """道路凸面镜：橘色立柱和罩檐"""
    z = ground(x, y) if z is None else z
    use('凸面镜')
    c = coll('凸面镜')
    had = set(c.objects)
    cyl('镜柱', .038, h + r * .4, (0, .09, 0), 'orange_paint', n=20)
    Rr = r * 2.6                                           # 球面半径
    pr = [(r * t, -(Rr - math.sqrt(Rr * Rr - (r * t) ** 2))) for t in np.linspace(1, .0, 18)]
    lathe('镜面', pr, 'mirror', (0, 0, h), (math.pi / 2, 0, 0), 64)
    lathe('镜框', [(r - .012, .006), (r + .012, .012), (r + .026, -.004), (r + .02, -.03), (r * .6, -.06), (0, -.07)], 'orange_paint', (0, 0, h), (math.pi / 2, 0, 0), 64)
    n = 40
    a = np.linspace(math.radians(8), math.radians(172), n)
    dep = .20 * r / .3 * np.sin((a - a[0]) / (a[-1] - a[0]) * math.pi) ** .55
    V = [((r + .024) * math.cos(t), 0, h + (r + .024) * math.sin(t)) for t in a] + [((r + .03) * math.cos(t), -d, h + (r + .03) * math.sin(t)) for t, d in zip(a, dep)]
    q = obj('罩檐', np_mesh('罩檐', V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), 'orange_paint')
    q.modifiers.new('t', 'SOLIDIFY').thickness = .004
    for dz in (-.12, .12):
        tube('镜撑', [(0, .09, h + dz), (0, .02, h + dz)], .014, 'galv')
    for ob in [o for o in c.objects if o not in had]:
        if ob.modifiers:
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            ob.modifiers.clear()
            ob.data = me
    o = join('凸面镜', [ob for ob in c.objects if ob not in had])
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(yaw))
    cyl('柱脚套', .046, .28, (x - .09 * math.sin(math.radians(yaw)), y + .09 * math.cos(math.radians(yaw)), z + .0), 'galv', n=20)
    use('道口设备')


def bollard(x, y, h=.92, z=None):
    z = right_ground(x, y) if z is None else z
    lathe('隔离桩', [(.068, 0), (.066, h - .06), (.05, h - .01), (0, h)], 'galv_dark', (x, y, z), n=20)
    cyl('反光圈', .069, .05, (x, y, z + h - .16), 'yellow_paint', n=20)


def right_ground(x, y):
    import land
    return land.right_z(x, y)


def notice(x, y, z, w, h, title, lines, yaw=0., m='sign_white'):
    """小告示牌：标题 + 几行字"""
    had = set(coll(CUR[0]).objects)
    box('告示板', (w, .006, h), (0, 0, 0), m, .002)
    if title:
        text('告示标题', title, h * .15, (0, -.0042, h * .36), 'sign_red')
    for i, s in enumerate(lines):
        text('告示字', s, h * .085, (0, -.0042, h * (.18 - i * .125)), 'sign_black')
    o = join('告示', [q for q in coll(CUR[0]).objects if q not in had])
    o.location, o.rotation_euler = (x, y, z), (0, 0, yaw)


def build():
    GATES.clear(), LAMPS.clear()
    use('道口设备')
    # 警报机：左右近侧各一根朝坡上，海侧各一根朝海
    signal(-4.95, -1.95, -1, 0, -1)
    signal(5.35, -1.95, -1, 1, -1)
    # 遮断机四台：近侧一对、海侧一对，杆头在路中间几乎碰上
    gate(-4.55, -1.62, 1, 5.0)
    gate(5.05, -1.62, -1, 4.5)
    gate(-5.0, 1.95, 1, 3.7, sagk=.6)
    gate(5.15, 1.95, -1, 6.1, sagk=.5)
    use('道口设备')
    # 紧急按钮、告示
    for x, s in ((-5.45, 1), (5.75, -1)):
        cyl('告示柱', .03, 1.75, (x, -2.2, .02), 'galv', n=14)
        box('按钮箱', (.24, .15, .30), (x, -2.29, 1.38), 'sign_white', .015)
        disc('红按钮', .062, 'sign_red', (x, -2.366, 1.39), d=.02, n=28)
        disc('按钮芯', .038, 'reflect_white', (x, -2.386, 1.39), d=.008, n=24)
        text('非常', '非常ボタン', .034, (x, -2.368, 1.27), 'sign_red')
        notice(x, -2.25, .93, .36, .50, '非常の際は', ('このボタンを', '押してください', '列車に異常を', '知らせます'))
    notice(5.62, -2.55, .52, .30, 1.0, '', ())
    disc('立入禁止圈', .11, 'sign_red', (5.62, -2.555, .84), d=.002)
    disc('立入禁止底', .085, 'sign_white', (5.62, -2.557, .84), d=.001)
    box('禁杠', (.18, .001, .022), (5.62, -2.559, .84), 'sign_red', 0, (0, math.radians(45), 0))
    text('立入', ['線', '路', '内', '立', '入', '禁', '止'], .075, (5.62, -2.556, .38), 'sign_black', vertical=True, space=.95)
    # 白色护栏（右侧机房旁）
    T = [[(5.55, -1.5, h), (7.0, -1.5, h)] for h in (.45, .85, 1.2)] + [[(x, -1.5, .1), (x, -1.5, 1.22)] for x in (5.55, 6.27, 7.0)]
    obj('白护栏', tube_mesh('白护栏', T, .024, 10), 'white_paint')
    # 左侧海侧的机器房矮台
    box('机器箱基', (1.9, 1.0, .5), (-6.3, 2.75, .30), 'concrete', .03)
    box('机器箱', (.9, .55, 1.1), (-6.6, 2.8, 1.05), 'cream_paint', .02)
    box('机器箱2', (.6, .5, .8), (-5.75, 2.8, .95), 'gray_paint', .02)
    # 橙白软杆和黑黄桩
    for x, y, t in ((-3.05, 3.15, .16), (-2.72, 3.0, 0), (4.42, 3.05, .02), (4.72, 3.2, -.12)):
        cyl('软杆', .040, .80, (x, y, .11), 'orange_paint', (0, -t, 0), 16)
        for k in range(3):
            cyl('软杆反光', .0415, .07, (x - math.sin(t) * (.42 + k * .13), y, .11 + math.cos(t) * (.42 + k * .13)), 'reflect_white', (0, -t, 0), 16)
        cyl('软杆座', .10, .03, (x, y, .10), 'orange_paint', n=20, r2=.07)
    cyl('黑黄桩', .05, .95, (-4.0, 3.45, .10), 'stripe_post', n=18)
    # 标志：近处是儿童过街牌，后面依次是禁停和人行横道
    children_sign(-3.42, -14.0, 2.42)
    no_parking(-4.42, -6.9, 2.25)
    crosswalk_sign(-4.95, -4.4, 2.25)
    # 大电杆脚下的褐木箱和奶油色设备柜，旁边停着自行车
    z = right_ground(7, -2.7)
    box('褐木箱', (1.15, .62, .86), (6.55, -2.72, z + .45), 'wood_box', .015)
    for k in range(5):
        box('木箱缝', (1.156, .626, .008), (6.55, -2.72, z + .14 + k * .16), 'steel_black', 0)
    box('设备柜', (.98, .52, 1.42), (8.55, -2.62, z + .75), 'cream_paint', .015)
    box('设备柜檐', (1.06, .60, .05), (8.55, -2.62, z + 1.48), 'cream_paint', .012)
    box('柜门缝', (.010, .01, 1.25), (8.55, -2.884, z + .75), 'steel_black', 0)
    box('柜门把', (.03, .03, .14), (8.62, -2.89, z + .80), 'chrome', .008)
    bicycle(10.6, -2.62, .06, 'sign_black')
    bicycle(12.7, -2.70, -.05, 'cream_paint')
    for x, y in ((8.55, -8.9), (9.0, -12.9), (10.6, -8.3)):
        bollard(x, y)
