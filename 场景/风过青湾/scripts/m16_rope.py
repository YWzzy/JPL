"""《风过青湾》M16 天上山缆车：rope_low 山麓站、rope_top 山顶站（各带 _far），ropecar 会动的件（车厢、行走机构、车门、支架、站口鞍座架、大绞轮、秋千）。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_rope.py -- ropecar rope_low rope_low_far rope_top rope_top_far

坐标：Z 朝上、米；两个站各用自己的场地坐标（原点在场地中心，−Y 是游客来的方向，+Y 朝富士山）。
索道另有一套坐标：s 是从山麓站中心沿水平方向往山顶站走了多少米，两条索道在 s 轴左右各 2.1 米；高度一律相对山麓站地面。两站的位置、朝向抄自 m5_fuji.py 的 LATE（LOW、TOP），改了要一起改。
钢索的形状只在这里算（rope_z）：山麓地锚 → 支架 → 站口鞍座 → 平着进站，跨间按悬链线（用抛物线近似，垂度只有跨度的 2%，差不到一厘米）下垂。算好的折线、停靠点写进 ropecar 的 MARK_ropeway，
网页 roam/ropeway.js 和检查脚本 scripts/m16_rope_check.mjs 都读它，不另写一份。
调试：M16_SHOT=<目录> 出检查图；M16_VIEWS=a,b 只出这几张；M16_DRAFT=1 不烘遮蔽、不导出。

尺寸：真实的索道全长 460 米、高差 219 米、约三分钟，山顶的公园标高 1,075 米（山梨观光、国土交通省多语言解说资料）；这里两站水平相距 96 米、高差 50 米，坡度差不多，其余按参考照片里的人估：车厢 3.4 × 2.2 × 2.5 米。
“カチカチ山”是民间故事（公有领域），兔子和狸猫的样子是自己画的；茶屋、商品、字号都是虚构的。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m13_waters", S + "/m13_waters.py")
W = importlib.util.module_from_spec(spec)
sys.modules["m13_waters"] = W
spec.loader.exec_module(W)
BA, T, K, X, PG, SH = W.BA, W.T, W.K, W.X, W.PG, W.SH

spec = importlib.util.spec_from_file_location("m16_bits", S + "/m16_bits.py")
BT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BT)
BT.setup(W)
BT.SHADE = "shade"

import bpy
import numpy as np
from mathutils import Matrix, Vector

pi, cos, sin, TAU, A3, UP = math.pi, math.cos, math.sin, 2 * math.pi, W.A3, W.UP
unit, mix, nz, ss, SIDES = W.unit, W.mix, W.nz, W.ss, W.SIDES
solid, mark, deck, words = W.solid, W.mark, W.deck, W.words
SHOT, DRAFT = os.environ.get("M16_SHOT", ""), bool(os.environ.get("M16_DRAFT"))
W.DRAFT = DRAFT

# ============================================================================ 索道：两站的位置和钢索
LOW, TOP = (5695.0, 6435.0, 239.47, -3.044), (5790.0, 6450.0, 289.55, -3.067)               # x, y, z, 朝向（m5_fuji.py 的 LATE）
RUN, RISE = math.hypot(TOP[0] - LOW[0], TOP[1] - LOW[1]), TOP[2] - LOW[2]
HEAD = math.atan2(TOP[1] - LOW[1], TOP[0] - LOW[0])
GAUGE, HANG = 2.1, 4.5                                                          # 索道离中线、车厢地板离钢索
CL, CW, CH = 3.4, 2.2, 2.5                                                      # 车厢长宽高
STOP = (4.0, 86.0)                                                              # 两头停靠点的 s（车厢中心）
FLOOR = (1.20, RISE + 1.50)                                                     # 两头站台的高
ANCHOR, TOWER, BEND, BR = -4.2, 38.0, 73.0, 9.0                                 # 地锚、支架、站口鞍座的收尾、弯曲半径
SAG = (.90, .45)
GAP = .08                                                                       # 车厢和站台边的缝
WHEEL_S = 92.4                                                                  # 山顶大绞轮


def _solve():
    zf = FLOOR[1] + HANG
    zt, phi = 0.0, .62
    z4 = FLOOR[0] + HANG
    for _ in range(200):                                                         # 弯道起点的坡和第二跨末端的坡要一致；支架比两头的连线高 0.9 米
        s1, z1 = BEND - BR * sin(phi), zf - BR * (1 - cos(phi))
        zt = z4 + (z1 - z4) * (TOWER - STOP[0]) / (s1 - STOP[0]) + .9
        phi = .5 * phi + .5 * math.atan((z1 - zt) / (s1 - TOWER) + 4 * SAG[1] / (s1 - TOWER))
    za = z4
    for _ in range(200):                                                         # 地锚的高度：让第一跨在停靠点正好离地板 HANG
        t = (STOP[0] - ANCHOR) / (TOWER - ANCHOR)
        za += (z4 - (za + (zt - za) * t - 4 * SAG[0] * t * (1 - t))) / (1 - t)
    return zf, zt, za, s1, z1, phi


ZF, ZT, ZA, S1, Z1, PHI = _solve()


def _raw(s):
    s = np.asarray(s, float)
    t1, t2 = (s - ANCHOR) / (TOWER - ANCHOR), (s - TOWER) / (S1 - TOWER)
    a = ZA + (ZT - ZA) * t1 - 4 * SAG[0] * t1 * (1 - t1)
    b = ZT + (Z1 - ZT) * t2 - 4 * SAG[1] * t2 * (1 - t2)
    c = ZF - BR * (1 - np.sqrt(np.maximum(0, 1 - ((BEND - s) / BR) ** 2)))
    return np.where(s < TOWER, a, np.where(s < S1, b, np.where(s < BEND, c, ZF)))


def rope_z(s):
    """钢索在 s 处的高（相对山麓地面）。支架鞍座那一米半抹圆。"""
    s = np.asarray(s, float)
    k = np.linspace(-.8, .8, 17)
    return np.where(np.abs(s - TOWER) < 1.6, _raw(s[..., None] + k * np.clip((1.6 - np.abs(s - TOWER)) / 1.0, 0, 1)[..., None]).mean(-1), _raw(s))


def rope_slope(s):
    return (rope_z(np.asarray(s) + .05) - rope_z(np.asarray(s) - .05)) / .1


def yaw_in(site):
    """某个站的场地坐标里，索道方向（s 增大）朝哪。"""
    return HEAD - site[3]


# ============================================================================ 材质
RED, REDD, WHITE, IVORY, BLACK, STEEL = "#C2352B", "#A62C25", "#F1EDE2", "#E9E2D0", "#2A2A2C", "#8F9694"


def tex_wall():
    """站房的白墙：一格 3 m。刷子横竖抹过的乳白涂料，没有裂纹（裂纹只在墙上单画几道）。"""
    def paint():
        p = K.Painter("TEX_M16_rope_Wall", 512, 3.0, "#E9E4D8", seed=1801)
        t = ["#EAE5DA", "#E8E3D7", "#EBE6DB", "#E6E1D5"]
        p.strokes(70, (.8, 1.8), (.4, .9), t, ang=(.2, .9), brush="wash", alpha=.8, brk=(.35, .65))
        p.strokes(140, (.5, 1.2), (.12, .30), t, ang=(pi / 2, .16), brush="wash", alpha=.6, brk=(.40, .60))
        p.strokes(60, (.30, .80), (.03, .07), ["#EEE9DF", "#E3DDD0"], ang=(pi / 2, .10), brush="dry", grain=.10, brk=(.42, .58))
        return p.render()
    return K.tex("TEX_M16_rope_Wall", paint)


# 白墙的旧：檐下、窗下往下淌的淡水痕，墙脚返潮；不带裂纹。墙面材质名字不进 aging.js 的分类，痕迹都在这里
WALL = """if (abs(wbON.z) < .5 && d < 420.0) { float al = dot(wbO.xy, vec2(-wbON.y, wbON.x)), hh = wbO.z, s1 = wbSnN(vec2(al * 2.7, hh * .16 + 3.0)), s2 = wbSnN(vec2(al * 7.3, hh * .34 + 11.0)), big = wbSnN(vec2(al * .33, hh * .42));
  base *= mix(vec3(1.0), vec3(.86, .85, .80), smoothstep(.58, .80, s1 * .62 + s2 * .38) * .75 * (.4 + .6 * big)); base *= mix(vec3(1.0), vec3(1.05, 1.02, .95), smoothstep(.45, .70, big)); base = mix(base, base * vec3(.74, .73, .64), (1.0 - smoothstep(.05, .85, hh + (brk - .5) * .7)) * .55); }"""
# 自己发亮的件旁边要是还有灯，后面会再乘一遍灯光：先除掉，免得招牌、窗帘过曝
EASE = "c /= mix(1.0, max(wbLampMul(P).r, 1.0), .88 * wbNight);"
# 窗玻璃：正看透、斜看映天，斜斜两三道反光；夜里从远处看是一扇扇暖黄的窗，走近了才看得清里面。透明度按采样点分四档，不用排序
GLASS = """{ vec3 V = normalize(cameraPosition - P); float outer = gl_FrontFacing ? 1.0 : 0.0; if (dot(N, V) < 0.0) N = -N; float f = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 2.4), al = dot(wbO.xy, vec2(-wbON.y, wbON.x)), id = fract(sin(dot(floor(wbO.xy / 2.6) + floor(wbO.z / 2.4), vec2(12.9898, 78.233))) * 43758.5453), q = al * 1.15 - wbO.z * .85, band = smoothstep(.60, .63, wbSnN(vec2(q * 1.05, 4.0))) * (1.0 - wbNight * .7); vec3 R = reflect(-V, N); vec3 sky = mix(wbSkyLow, wbSkyMid, clamp(R.z * 1.5 + .15, 0.0, 1.0));
  float far = outer * wbNight * mix(.30, 1.0, smoothstep(9.0, 42.0, d)), a = .10 + f * .62 + band * .26 + smoothstep(30.0, 120.0, d) * .35 * (1.0 - wbNight); c = mix(sky * .92 + band * .10, vec3(1.18, .76, .33) * (.55 + .62 * id), min(far * 2.0, 1.0)); a = mix(a, max(far * .92, .26), far > .01 ? 1.0 : 0.0); diffuseColor.a = clamp(floor(a * 4.0 + .5) / 4.0, 0.0, 1.0); if (diffuseColor.a < .05) discard; }"""


class Mats(W.Mats):
    def __init__(self):
        super().__init__()
        w = tex_wall()
        self.put("white", K.mat_paint("MAT_M16_rope_Wall", *w, 3.0), K.mean_hex(w[0]), dict(body=WALL))
        self.idx["plaster"], self.base["plaster"] = self.idx["white"], self.base["white"]
        self.put("glassy", PG.mat_vcol("MAT_M16_rope_Glass"), np.ones(3), dict(side="double", alphaTest=.01, tail=GLASS, sway=False))
        tin = K.tex("TEX_M13_Shrine_Tin")
        self.put("tin", K.mat_paint("MAT_M16_rope_Tin", *tin, 1.2), K.mean_hex(tin[0]))
        cl = K.tex("TEX_M4_Stonehouse_Cloth")
        self.put("shade", K.mat_paint("MAT_M16_rope_ShadeLight", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=.20, glowColor="#E2A862", side="double", tail=EASE))
        self.put("signlit", K.mat_paint("MAT_M16_rope_SignLight", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=.62, glowColor="#FFE2AE", tail=EASE))
        self.put("green", BA.mat_leaf("MAT_M16_rope_Green"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
        self.put("cab", K.mat_paint("MAT_M16_rope_Cabin", *K.tex("TEX_M4_Props_Metal"), 1.6), K.mean_hex(K.tex("TEX_M4_Props_Metal")[0]))


def use_mats():
    T.M = PG.M = SH.M = Mats()
    for m in T.M.list:
        m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
    T.LIT = ("lamp", "cold")


class Asm(W.Asm):
    pass


def ball(q, n=8, m=5, sz=1.0):
    t = np.linspace(-pi / 2, pi / 2, m)
    return K.lathe([(max(q * cos(k), .001), q * sz * sin(k)) for k in t], n)


def tube(a, P, r_, col, mat="iron", n=7, caps=True, j=.03):
    a.put(K.tube(P, r_, n, caps=caps), mat, col, j, smooth=True)


def ibeam(a, p0, p1, h, w, col, mat="iron", up=(0, 0, 1), t=.022):
    """工字钢：上下翼缘加腹板。"""
    p0, p1 = A3(*p0), A3(*p1)
    R = K.frame(p1 - p0, up)
    L = float(np.linalg.norm(p1 - p0))
    for y0, y1, z0, z1 in ((-w / 2, w / 2, h / 2 - t, h / 2), (-w / 2, w / 2, -h / 2, -h / 2 + t), (-t / 2, t / 2, -h / 2 + t, h / 2 - t)):
        q = T.box(0, L, y0, y1, z0, z1, "", .3, a.rng)
        a.put(q.turn(R).move(*p0), mat, col, .03)


def rail_(a, coll, P, h=1.0, col="#E9E4D8", mat="iron", step=1.5, bars=2, tag="rail", closed=False, wire=False, block=True, r_=.022):
    """钢管栏杆，P 三维折线（可以是斜的）。"""
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    for p, q in zip(P[:-1], P[1:]):
        L = float(np.linalg.norm((q - p)[:2]))
        n = max(1, int(round(L / step)))
        for i in range(n + 1):
            c = p + (q - p) * i / n
            if i < n or (q == P[-1]).all():
                tube(a, [c - UP * .04, c + UP * h], r_ * 1.05, col, mat, 7)
                a.put(K.lathe([(r_ * 2.6, 0), (r_ * 2.5, .012), (r_, .02)], 8).move(*c), mat, col, .03)
        tube(a, [p + UP * h, q + UP * h], r_ * 1.15, col, mat, 7)
        for k in range(1, bars + 1):
            tube(a, [p + UP * h * k / (bars + 1), q + UP * h * k / (bars + 1)], r_ * .62, col, mat, 5, False)
        if block:
            m = (p + q) / 2
            dz = abs(q[2] - p[2])
            k = max(1, int(math.ceil(dz / .5)))
            for i in range(k):                                                   # 斜的栏杆分几截，碰撞盒才贴得住
                u, v = p + (q - p) * i / k, p + (q - p) * (i + 1) / k
                c = (u + v) / 2
                solid(a, coll, tag, (c[0], c[1], c[2] + h / 2 + .06), (L / k + .05, .09, h + .18 + dz / k), math.atan2(q[1] - p[1], q[0] - p[0]))


def holes_xy(holes):
    return [tuple(h[:4]) for h in holes]


def wall(a, coll, p0, p1, z0, z1, holes=(), out=WHITE, inn="#EDE6D6", th=.18, base="#8E8A80", tag="wall", inside=True, mat="white", top=None, dirt=1.0, block=True):
    """一面墙：外皮朝 p0→p1 的右手边，里皮、门窗洞的侧面、勒脚都有。holes = (u0, u1, v0, v1[, 'door'])，v 从 z0 量起。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    r = a.rng
    H = z1 - z0
    with a.at((p0[0], p0[1], z0), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        sd = int(r.integers(1000))
        def shade(u, v):                                                          # 墙脚返潮、窗下和檐下的水痕
            k = 1 - dirt * (.16 * np.exp(-np.maximum(v, 0) / .30) + .07 * np.clip(nz(u * 3 + sd, v * .4, 1.0, 21) + .1, 0, 1) + .05 * np.clip(nz(u, v, .8, 22), -1, 1))
            return k[:, None] * np.array([1, .995, .975])
        SH.panel(a, r, 0, L, 0, H, out, mat, step=.55, holes=holes_xy(holes), shade=shade, wob=.002, top=top)
        if inside:
            with a.at((L, th, 0), yaw=pi):
                SH.panel(a, r, 0, L, 0, H, inn, mat, step=.9, holes=[(L - h[1], L - h[0], h[2], h[3]) for h in holes], wob=.002, top=None if top is None else lambda u: top(L - u))
        for h in holes:
            u0, u1, v0, v1 = h[:4]
            for V in ([(u0, 0, v0), (u0, th, v0), (u0, th, v1), (u0, 0, v1)], [(u1, th, v0), (u1, 0, v0), (u1, 0, v1), (u1, th, v1)], [(u0, 0, v1), (u0, th, v1), (u1, th, v1), (u1, 0, v1)], [(u0, 0, v0), (u1, 0, v0), (u1, th, v0), (u0, th, v0)]):
                a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(r), mat, "#D9D2C2", .02)
        if base:                                                                  # 勒脚
            e = [0.0] + sorted(q for h in holes if h[2] < .3 for q in h[:2]) + [L]
            for u0, u1 in zip(e[::2], e[1::2]):
                if u1 - u0 > .05:
                    a.b(u0, u1, -.022, .02, -.05, .24, base, "step", skip="kb")
        if block:
            e = [0.0] + sorted(q for h in holes if len(h) > 4 for q in h[:2]) + [L]
            for u0, u1 in zip(e[::2], e[1::2]):
                if u1 - u0 > .05:
                    solid(a, coll, tag, ((u0 + u1) / 2, th / 2, H / 2), (u1 - u0, th, H))
            for h in holes:
                if len(h) > 4 and H - h[3] > .1:
                    solid(a, coll, tag, ((h[0] + h[1]) / 2, th / 2, (h[3] + H) / 2), (h[1] - h[0], th, H - h[3]))


def frame_(a, p0, p1, z0, h, nx=2, nz=1, col=BLACK, th=.18, w=.05, dress=None, sill=0, box=False):
    """窗：框、棂、透得过去的玻璃。h 和 wall 的洞一样，局部 −Y 朝外。dress =（"blind"|"curtain"|"half", 颜色, 拉下几成）挂在玻璃里侧；sill 在里窗台上摆几样小东西；box 外窗台加花槽。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    u0, u1, v0, v1 = h[:4]
    r = a.rng
    with a.at((p0[0], p0[1], z0), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        y = th * .30
        a.put(K.Piece([(u0 + w * .8, y, v0 + w * .8), (u1 - w * .8, y, v0 + w * .8), (u1 - w * .8, y, v1 - w * .8), (u0 + w * .8, y, v1 - w * .8)], [(0, 1, 2, 3)]).box_uv(r), "glassy", "#FFFFFF", 0, occ=0)
        for x0, x1, zz0, zz1 in ((u0, u1, v0, v0 + w), (u0, u1, v1 - w, v1), (u0, u0 + w, v0 + w, v1 - w), (u1 - w, u1, v0 + w, v1 - w)):
            a.b(x0, x1, y - .035, y + .040, zz0, zz1, col, "iron")
        for i in range(1, nx):
            x = u0 + (u1 - u0) * i / nx
            a.b(x - w * .4, x + w * .4, y - .025, y + .030, v0 + w, v1 - w, col, "iron", skip="tb")
            a.b(x + w * .5, x + w * .5 + .02, y - .036, y - .025, (v0 + v1) / 2 - .06, (v0 + v1) / 2 + .06, "#8F9694", "iron", skip="k")      # 窗把手
        for i in range(1, nz):
            z = v0 + (v1 - v0) * i / nz
            a.b(u0 + w, u1 - w, y - .022, y + .028, z - w * .35, z + w * .35, col, "iron", skip="lr")
        # 外窗台：出挑、下缘滴水；里窗台一条木板；洞口外一圈窄线脚
        PG.bar(a, r, (u0 - .08, -.045, v0 - .035), (u1 + .08, -.045, v0 - .035), .15, .07, ["#D3CCBC", "#CAC3B3"], "step", bevel=.012)
        a.b(u0 - .03, u1 + .03, th - .02, th + .07, v0 - .03, v0 + .004, "#B08E66", "wood", skip="")
        for x0, x1, zz0, zz1 in ((u0 - .07, u0, v0, v1 + .07), (u1, u1 + .07, v0, v1 + .07), (u0, u1, v1, v1 + .07)):
            a.b(x0, x1, -.018, .004, zz0, zz1, "#DDD6C7", "white", skip="k", j=0)
        yi = th + .035
        if dress:
            kind, c, k = dress
            if kind == "blind":
                e = u0 + .02
                for i in range(nx):                                               # 一格一幅，拉得高低不一
                    g = (u1 - u0 - .04) / nx
                    BT.blind(a, e + g * i + .01, e + g * (i + 1) - .01, v0, v1 + .03, yi, float(np.clip(k + .10 * math.sin(i * 2.4 + u0 * 5), .08, .95)), c)
            elif kind == "slat":                                                  # 百叶
                n = int((v1 - v0) * k / .055)
                for i in range(n):
                    z = v1 - .03 - .055 * i
                    a.put(K.Piece([(u0 + .03, yi - .016, z - .012), (u1 - .03, yi - .016, z - .012), (u1 - .03, yi + .016, z + .012), (u0 + .03, yi + .016, z + .012)], [(0, 1, 2, 3)]).box_uv(r), "shade", c, .02, occ=.2)
                for x in (u0 + .25, u1 - .25):
                    tube(a, [(x, yi - .018, v1 - .02), (x, yi - .018, v1 - .055 * n)], .003, "#D9D2C2", "cloth", 3, False)
            else:
                BT.curtain(a, u0 - .02, u1 + .02, v0 - .10, v1 + .03, yi + .02, c, k)
        for i in range(sill):
            x = u0 + .16 + (u1 - u0 - .32) * (i + .5) / sill
            q = (i * 2 + int(u0 * 10)) % 4
            if q == 0:
                BT.turned(a, [(.030, 0), (.042, .06), (.038, .06), (.002, .05)], x, th + .03, v0 + .004, "#B5653F", "glaze", 9)
                t = np.arange(9) * 2.4
                D = np.column_stack([np.cos(t) * .6, np.sin(t) * .35, np.linspace(1.4, .3, 9)])
                with BT.indoor():
                    BA.leaves(a, np.tile([x, th + .03, v0 + .05], (9, 1)), D, .12, .045, BA.shades_of(r, ("#5E8F48", "#79A657", "#4C7C40"), 9), nrm=D, sway=.004, fold=.2)
            elif q == 1:
                BT.turned(a, [(.028, 0), (.032, .05), (.020, .07)], x, th + .03, v0 + .004, RED, "glaze", 8)
                a.put(ball(.028, 8, 5).move(x, th + .03, v0 + .100), "glaze", "#F6F1E4", .02, smooth=True)
                for e in SIDES:
                    a.put(ball(.009, 5, 4, 3.2).move(x + e * .012, th + .03, v0 + .145), "glaze", "#F6F1E4", 0, smooth=True)
            elif q == 2:
                for j in range(4):
                    a.b(x - .05 + .026 * j, x - .028 + .026 * j, th - .01, th + .065, v0 + .004, v0 + .12 + .02 * (j % 3), BT.GOODS[(j * 3 + i) % 10], "paper", skip="b", j=.03)
            else:
                BT.bottle(a, x, th + .03, v0 + .004, .028, .16, "#7FA6A0", "#F1EDE2")
        if box:
            BT.windowbox(a, (u0 + u1) / 2, v0 - .10, (u1 - u0) * .92, -.02)


def metal_roof(a, P, col=RED, rib=.42, th=.10, fascia=True, under="#D8D0C0", mat="tin", ribs=True):
    """一片坡屋面：P 四角（檐左、檐右、脊右、脊左），红漆铁皮、立缝、檐口封板，底下是板。"""
    r = a.rng
    P = [A3(*p) for p in P]
    n = unit(np.cross(P[1] - P[0], P[3] - P[0]))
    m = max(2, int(round(np.linalg.norm(P[1] - P[0]) / 1.4)))
    q = max(1, int(round(np.linalg.norm(P[3] - P[0]) / 1.4)))
    def fn(u, v):
        u, v = np.asarray(u)[..., None], np.asarray(v)[..., None]
        return (P[0] * (1 - u) + P[1] * u) * (1 - v) + (P[3] * (1 - u) + P[2] * u) * v
    p = K.sheet(fn, m, q, float(np.linalg.norm(P[1] - P[0])), float(np.linalg.norm(P[3] - P[0])))
    v = np.clip(np.linalg.norm(p.V - fn(np.full(len(p.V), .5), np.zeros(len(p.V))), axis=1), 0, 99)
    k = 1 + .10 * nz(p.V[:, 0] + p.V[:, 1], p.V[:, 2], .5, 31) - .06 * np.clip(nz(p.V[:, 0] * 2 + p.V[:, 1] * 2, p.V[:, 2] * .3, 1.0, 32), 0, 1)
    a.put(p, mat, col, 0, k=k, smooth=False)
    a.put(K.Piece([P[3] - n * th, P[2] - n * th, P[1] - n * th, P[0] - n * th], [(0, 1, 2, 3)]).box_uv(r), "wood", under, 0)
    if ribs:
        L = float(np.linalg.norm(P[1] - P[0]))
        c = int(round(L / rib))
        for i in range(c + 1):
            t = i / c
            q0, q1 = P[0] * (1 - t) + P[1] * t + n * .018, P[3] * (1 - t) + P[2] * t + n * .018
            PG.bar(a, r, q0, q1, .035, .045, [col], mat, up=n, lite=True)
    if fascia:
        for u, w in ((P[0], P[1]), (P[1], P[2]), (P[2], P[3]), (P[3], P[0])):
            a.put(K.Piece([u - n * (th + .02), w - n * (th + .02), w + n * .012, u + n * .012], [(0, 1, 2, 3)]).box_uv(r), "cab", K.srgb(col) * .86, .02)


def steps_(a, coll, x0, x1, y0, z0, n, rise, tread, col=("#A8A296", "#B4AE9F", "#9C968A"), tag="steps", solid_=True, closed=True, walk=True):
    """顺着 +Y 往上走的台阶，局部坐标。每级一整块带防滑条；closed 时底下砌实。"""
    r = a.rng
    for i in range(n):
        z, y = z0 + rise * (i + 1), y0 + tread * i
        a.put(W.stub(r, x1 - x0, tread + .02, rise + .02, .012, .002).move((x0 + x1) / 2, y + tread / 2, z - rise / 2 - .01), "step", col[int(r.integers(3))], .03)
        a.b(x0 + .04, x1 - .04, y + .012, y + .055, z - .002, z + .004, "#6E6A60", "iron", skip="b")
        if closed:
            for s, x in ((-1, x0), (1, x1)):
                q = [(x, y, z0 - .02), (x, y + tread, z0 - .02), (x, y + tread, z - .02), (x, y, z - .02)]
                a.put(K.Piece(q if s > 0 else q[::-1], [(0, 1, 2, 3)]).box_uv(r), "step", "#9C968A", .02)
    if walk:                                                                     # 走的是一道斜坡，上下不颠
        deck(a, coll, tag, [[(x0, y0 - .30, z0 + .01), (x1, y0 - .30, z0 + .01)], [(x0, y0, z0 + rise), (x1, y0, z0 + rise)], [(x0, y0 + tread * (n - 1), z0 + rise * n), (x1, y0 + tread * (n - 1), z0 + rise * n)], [(x0, y0 + tread * n + .05, z0 + rise * n), (x1, y0 + tread * n + .05, z0 + rise * n)]])


def paving(a, x0, x1, y0, y1, z=.045, size=(.6, .6), col=("#B9B2A2", "#C3BCAC", "#AEA798", "#BFB6A2"), skip=None, th=.09):
    """地砖：一块块带倒角，缝里露暗。"""
    r = a.rng
    nx, ny = max(1, int(round((x1 - x0) / size[0]))), max(1, int(round((y1 - y0) / size[1])))
    a.put(K.Piece([(x0, y0, z - .022), (x1, y0, z - .022), (x1, y1, z - .022), (x0, y1, z - .022)], [(0, 1, 2, 3)]).box_uv(r), "step", "#6F6A60", 0)
    for j in range(ny):
        for i in range(nx):
            u0, u1, v0, v1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            if skip is not None and skip((u0 + u1) / 2, (v0 + v1) / 2):
                continue
            g, zz = .006, z + r.normal(0, .0016)
            q = [(u0 + g, v0 + g, zz), (u1 - g, v0 + g, zz), (u1 - g, v1 - g, zz), (u0 + g, v1 - g, zz)]
            a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(r), "step", col[int(r.integers(len(col)))], .035, k=np.repeat(1 + .05 * float(nz((u0 + u1) / 2, (v0 + v1) / 2, .35, 41)), 4))
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a.put(K.Piece([(*p, z - th), (*q, z - th), (*q, z), (*p, z)], [(0, 1, 2, 3)]).box_uv(r), "step", "#8E887B", .02)


# ---------------------------------------------------------------------------- 兔子和狸猫
def disc(a, c, rx, rz, col, y, n=18, tilt=0.0, mat="glaze", half=None):
    t = np.arange(n) * TAU / n if half is None else np.linspace(half[0], half[1], n)
    u, v = rx * np.cos(t), rz * np.sin(t)
    a.put(K.Piece(np.column_stack([c[0] + u * cos(tilt) - v * sin(tilt), np.full(n, y), c[1] + u * sin(tilt) + v * cos(tilt)]), [tuple(range(n))]).box_uv(), mat, col, 0, occ=0)


def poly(a, P, col, y, mat="glaze"):
    P = np.asarray(P, float)
    x, z = P.T
    if (x * np.roll(z, -1) - np.roll(x, -1) * z).sum() < 0:
        P = P[::-1]
    a.put(K.Piece(np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]), [tuple(range(len(P)))]).box_uv(), mat, col, 0, occ=0)


def rabbit(a, x, z, s, y, lite=False):
    """看板上的兔子：竖耳朵、红法被、背着打火石。朝 −Y 的一层层平面。"""
    d = -.004
    at = lambda u, v: (x + u * s, z + v * s)
    INKC = "#4A3B36"
    for e in SIDES:                                                               # 耳朵、脚
        disc(a, at(e * .11, 1.02), .078 * s, .26 * s, INKC, y, 14, -e * .16)
        disc(a, at(e * .11, 1.02), .066 * s, .245 * s, "#F8F3EA", y + d, 14, -e * .16)
        disc(a, at(e * .11, 1.00), .034 * s, .18 * s, "#EDB3B0", y + 2 * d, 12, -e * .16)
        disc(a, at(e * .14, .03), .13 * s, .06 * s, INKC, y, 12)
        disc(a, at(e * .14, .03), .118 * s, .05 * s, "#F8F3EA", y + d, 12)
    poly(a, [at(-.25, .06), at(.25, .06), at(.20, .52), at(-.20, .52)], INKC, y + d)
    poly(a, [at(-.235, .075), at(.235, .075), at(.188, .52), at(-.188, .52)], "#D9402F", y + 2 * d)
    poly(a, [at(-.04, .075), at(.04, .075), at(.05, .50), at(-.05, .50)], "#F8F3EA", y + 3 * d)
    poly(a, [at(-.225, .22), at(.225, .22), at(.218, .28), at(-.218, .28)], "#2F4E7A", y + 4 * d)
    disc(a, at(0, .68), .245 * s, .215 * s, INKC, y + 4 * d, 20)
    disc(a, at(0, .68), .232 * s, .202 * s, "#FBF7EF", y + 5 * d, 20)
    for e in SIDES:
        disc(a, at(e * .092, .70), .026 * s, .036 * s, "#3A2A28", y + 6 * d, 10)
        disc(a, at(e * .085, .713), .009 * s, .011 * s, "#FFFFFF", y + 7 * d, 6)
        disc(a, at(e * .150, .635), .036 * s, .022 * s, "#F2B5AE", y + 6 * d, 10)
        disc(a, at(e * .235, .36), .062 * s, .062 * s, "#FBF7EF", y + 5 * d, 10)
    poly(a, [at(-.018, .655), at(.018, .655), at(0, .635)], "#D9706A", y + 6 * d)
    poly(a, [at(-.05, .615), at(0, .598), at(.05, .615), at(0, .608)], "#8E4A44", y + 6 * d)


def tanuki(a, x, z, s, y):
    """看板上的狸猫：黑眼圈、草帽，背上一捆柴正冒着小火苗（カチカチ山 的那一段）。"""
    d = -.004
    at = lambda u, v: (x + u * s, z + v * s)
    INKC = "#4A3B36"
    for i in range(6):                                                           # 背后的柴和火
        poly(a, [at(-.40, .36 + .055 * i), at(.40, .345 + .055 * i), at(.40, .385 + .055 * i), at(-.40, .40 + .055 * i)], ["#A97B4C", "#8E653E", "#B98A58"][i % 3], y + d * (i % 2))
    for k, (r_, c) in enumerate(((1.0, "#E8562E"), (.66, "#F6A63C"), (.36, "#FBE28A"))):
        poly(a, [at(.20 + .13 * r_ * u, .68 + .30 * r_ * v) for u, v in ((-1, 0), (-1.05, .45), (-.55, .75), (-.45, 1.2), (.05, .8), (.45, 1.45), (.60, .8), (1.05, .5), (.9, 0))], c, y + d * (2 + k))
    for e in SIDES:
        disc(a, at(e * .15, .04), .14 * s, .065 * s, INKC, y + 2 * d, 12)
        disc(a, at(e * .15, .04), .128 * s, .054 * s, "#7A5236", y + 3 * d, 12)
        disc(a, at(e * .185, .845), .070 * s, .075 * s, INKC, y + 3 * d, 12)
        disc(a, at(e * .185, .845), .056 * s, .060 * s, "#9A6B45", y + 4 * d, 12)
    disc(a, at(0, .30), .262 * s, .275 * s, INKC, y + 3 * d, 20)
    disc(a, at(0, .30), .250 * s, .262 * s, "#9A6B45", y + 4 * d, 20)
    disc(a, at(0, .27), .180 * s, .200 * s, "#EBD8B4", y + 5 * d, 18)
    disc(a, at(0, .69), .262 * s, .205 * s, INKC, y + 5 * d, 20)
    disc(a, at(0, .69), .249 * s, .192 * s, "#A5744C", y + 6 * d, 20)
    disc(a, at(0, .635), .130 * s, .100 * s, "#EBD8B4", y + 7 * d, 14)
    for e in SIDES:
        disc(a, at(e * .115, .705), .082 * s, .062 * s, "#5A3B29", y + 8 * d, 14, -e * .35)
        disc(a, at(e * .105, .712), .026 * s, .032 * s, "#201816", y + 9 * d, 10)
        disc(a, at(e * .097, .724), .009 * s, .011 * s, "#FFFFFF", y + 10 * d, 6)
        disc(a, at(e * .262, .36), .066 * s, .066 * s, "#7A5236", y + 6 * d, 10)
    disc(a, at(0, .662), .034 * s, .024 * s, "#2E2220", y + 9 * d, 10)
    poly(a, [at(-.055, .610), at(0, .588), at(.055, .610), at(0, .600)], "#6B3A34", y + 9 * d)
    poly(a, [at(-.31, .835), at(.31, .835), at(.10, 1.00), at(-.10, 1.00)], "#D9B46A", y + 9 * d)
    poly(a, [at(-.31, .835), at(.31, .835), at(.29, .855), at(-.29, .855)], "#B08A48", y + 10 * d)


def hills(a, x0, x1, z0, z1, y, seed=0):
    """看板的底：天、富士山、湖、近山。"""
    poly(a, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], "#A9D3E2", y)
    d, m, L, H = -.0035, (x0 + x1) / 2, x1 - x0, z1 - z0
    poly(a, [(m - L * .46, z0 + H * .34), (m - L * .16, z0 + H * .70), (m - L * .05, z0 + H * .86), (m + L * .05, z0 + H * .86), (m + L * .16, z0 + H * .70), (m + L * .46, z0 + H * .34)], "#6F8FB8", y + d)
    poly(a, [(m - L * .16, z0 + H * .70), (m - L * .05, z0 + H * .86), (m + L * .05, z0 + H * .86), (m + L * .16, z0 + H * .70), (m + L * .10, z0 + H * .665), (m + L * .055, z0 + H * .72), (m, z0 + H * .64), (m - L * .05, z0 + H * .73), (m - L * .10, z0 + H * .66)], "#F8F6F0", y + 2 * d)
    poly(a, [(x0, z0), (x1, z0), (x1, z0 + H * .36), (x0, z0 + H * .36)], "#7FB6C9", y + 3 * d)
    poly(a, [(x0, z0), (x1, z0), (x1, z0 + H * .26), (m + L * .20, z0 + H * .20), (m, z0 + H * .24), (m - L * .25, z0 + H * .18), (x0, z0 + H * .27)], "#6F9A4A", y + 4 * d)
    return y + 5 * d


def figure(a, kind, at, yaw, s=1.0, col=None):
    """石像：几团椭球融成一体。兔子坐着、两耳竖起、捧着石头；狸猫腆着肚子、背着柴。"""
    r = a.rng
    e0 = (0, 0, 0)
    if kind == "rabbit":
        b = [((0, .03, .30), (.19, .20, .28), e0), ((0, -.02, .16), (.23, .24, .17), e0), ((0, -.05, .68), (.165, .165, .150), e0), ((0, -.17, .64), (.095, .075, .065), e0)]
        for q in SIDES:
            b += PG.limb((q * .065, -.01, .80), (q * .095, .06, 1.14), .054, .042, 14) + [((q * .15, -.17, .045), (.075, .13, .045), e0)] + PG.limb((q * .17, -.08, .44), (q * .07, -.21, .38), .058, .046, 4)
        b += [((0, .25, .20), (.075, .065, .075), e0), ((0, -.23, .37), (.085, .055, .060), e0)]
        face = [((q * .072, -.175, .715), .020) for q in SIDES]
    else:
        b = [((0, .02, .30), (.25, .24, .29), e0), ((0, -.07, .27), (.21, .20, .22), e0), ((0, -.03, .70), (.200, .180, .155), e0), ((0, -.18, .655), (.095, .090, .065), e0)]
        for q in SIDES:
            b += [((q * .145, .0, .845), (.052, .035, .058), e0), ((q * .15, -.18, .045), (.085, .13, .050), e0)] + PG.limb((q * .22, -.04, .46), (q * .13, -.23, .34), .064, .050, 4)
        b += PG.limb((0, .24, .16), (.20, .40, .30), .10, .07, 5)
        b += [((0, -.02, .86), (.235, .225, .035), e0), ((0, 0, .90), (.12, .12, .05), e0)]
        for k in range(3):
            b += [((0, .24 + .02 * k, .42 + .085 * k), (.26, .055, .050), e0)]
        face = [((q * .078, -.195, .735), .021) for q in SIDES]
    c = col or ("#BDB9AC" if kind == "rabbit" else "#A29C8F")
    with a.at(at, yaw=yaw):
        p = PG.blob([(tuple(np.array(q[0]) * s), tuple(np.array(q[1]) * s), q[2]) for q in b], .024 * s, 1500, 2).box_uv(r)
        z = p.V[:, 2] / s
        k = mix(np.tile(K.srgb(c), (len(p.V), 1)), "#7D8558", .50 * np.clip(.15 + nz(p.V[:, 0] * 3, z * 2, 1.0, 51) + .5 * (1 - ss(0, .3, z)), 0, 1))
        a.paint(p, k * (.84 + .16 * ss(0, .8, z))[:, None], "step", smooth=True, occ=.9)
        for (u, v, w), q in face:
            a.put(ball(q * s, 7, 4).move(u * s, v * s, w * s), "step", "#4B463F", 0, smooth=True)
        if kind == "rabbit":                                                     # 红围兜
            t = np.linspace(-1, 1, 7)
            V = [(.145 * s * sin(q * 1.2), (-.05 - .165 * cos(q * 1.2)) * s, .565 * s) for q in t] + [(.115 * s * q, (-.225 - .02 * (1 - q * q)) * s, (.44 + .05 * q * q) * s) for q in t]
            F = [(i + 7, i + 8, i + 1, i) for i in range(6)]
            a.put(K.Piece(V, F).box_uv(), "cloth", "#C8382E", .02, smooth=True)
        else:
            V = [(.17 * s * sin(q * 1.2), (-.04 - .185 * cos(q * 1.2)) * s, .575 * s) for q in np.linspace(-1, 1, 7)] + [(.13 * s * q, (-.275 - .02 * (1 - q * q)) * s, (.43 + .05 * q * q) * s) for q in np.linspace(-1, 1, 7)]
            a.put(K.Piece(V, [(i + 7, i + 8, i + 1, i) for i in range(6)]).box_uv(), "cloth", "#C8382E", .02, smooth=True)


# ============================================================================ 会动的件（ropecar）
def car(coll):
    """车厢。原点在地板正中，X 顺着索道，门开在 −Y 那一侧（两台车都把门朝中间的站台，另一台转 180 度用同一份）。吊臂往 +Y 绕出去，让开支架伸过来托索的鞍座。"""
    a = Asm("CAR", 1801)
    r = a.rng
    x1, y1, zb, zw, zt, zr = CL / 2, CW / 2, -.16, .92, 1.98, 2.26
    dw = .76                                                                     # 门洞半宽
    red = lambda k=0: [RED, "#BA3029", "#C93B30"][int(r.integers(3))]
    # 底架、缓冲、地板
    a.B(-x1 + .10, x1 - .10, -y1 + .12, y1 - .12, -.34, -.12, "#3B3D3F", "iron", b=.02)
    for s in SIDES:
        a.B(s * x1 - .05, s * x1 + .05, -y1 + .10, y1 - .10, -.30, -.12, "#2C2C2E", "iron", b=.02)
        for k in range(7):
            y = -y1 + .16 + (2 * y1 - .32) * k / 7
            a.b(s * (x1 + .052), s * (x1 + .056), y, y + (2 * y1 - .32) / 14, -.28, -.14, "#E3B437", "tone", j=0)
        tube(a, [(s * .9, -y1 + .2, -.38), (s * .9, y1 - .2, -.38)], .035, "#55595A", n=6)
    a.b(-x1 + .04, x1 - .04, -y1 + .03, y1 - .03, -.12, 0, "#6A6E6E", "iron", skip="b")
    V, F = [], []                                                                # 花纹钢板：一颗颗斜着的菱形凸点，两个方向交错
    for i in range(24):
        for j in range(13):
            x, y, q = -x1 + .20 + (CL - .40) * i / 23, -y1 + .16 + (CW - .32) * j / 12, (1 if (i + j) % 2 else -1) * pi / 4
            c, e = cos(q), sin(q)
            b_ = len(V)
            V += [(x + c * u - e * v, y + e * u + c * v, .0045) for u, v in ((-.042, 0), (0, -.011), (.042, 0), (0, .011))]
            F.append((b_, b_ + 1, b_ + 2, b_ + 3))
    a.put(K.Piece(V, F).box_uv(), "iron", "#989D9B", .04, occ=.2)
    a.b(-dw + .02, dw - .02, -y1 + .02, -y1 + .13, -.002, .008, "#B4B9B6", "iron", skip="b")                      # 门槛的亮铁皮、黄线、一对脚印
    a.b(-dw + .02, dw - .02, -y1 + .15, -y1 + .20, .002, .006, "#E3B437", "glaze", skip="b", j=0)
    for u in (-.30, .30):
        for e in SIDES:
            t = np.arange(12) * TAU / 12
            a.put(K.Piece([(u + e * .055 + .034 * np.cos(q), -y1 + .40 + .10 * np.sin(q) + (.02 if np.sin(q) > .5 else 0), .007) for q in t], [tuple(range(12))]).box_uv(), "glaze", "#E3B437", 0, occ=0)
    # 下半截车身：外红里象牙白，中间一道白线
    def side(y, u0, u1, s):
        a.b(u0, u1, y - .025, y + .025, zb, zw, red(), "cab", skip="", j=.02)
        o = y + s * .027
        for z0, z1, c in ((.62, .70, "#F3EEE0"), (.735, .755, "#F3EEE0"), (zb + .02, zb + .07, "#7E221D")):
            a.b(u0, u1, min(o, o + s * .003), max(o, o + s * .003), z0, z1, c, "glaze", skip="", j=0)
        i = y - s * .027
        a.b(u0 + .02, u1 - .02, min(i, i - s * .012), max(i, i - s * .012), .02, zw - .03, IVORY, "glaze", skip="", j=.01)
    side(y1 - .025, -x1, x1, 1)
    side(-y1 + .025, -x1, -dw, -1)
    side(-y1 + .025, dw, x1, -1)
    for s in SIDES:
        with a.at((s * (x1 - .025), 0, 0), yaw=s * pi / 2):                       # 两头：局部 −Y 朝外
            w = y1
            a.b(-w, w, -.025, .025, zb, zw, red(), "cab", skip="", j=.02)
            for z0, z1, c in ((.62, .70, "#F3EEE0"), (.735, .755, "#F3EEE0"), (zb + .02, zb + .07, "#7E221D")):
                a.b(-w, w, -.030, -.027, z0, z1, c, "glaze", j=0)
            a.b(-w + .04, w - .04, .027, .039, .02, zw - .03, IVORY, "glaze", j=.01)
            (rabbit if s > 0 else tanuki)(a, -.62, .02, .50, -.034)
            words(a, "天上山", (.34, .30), .24, "#F6F0DF", y=-.032)
            # 窗：两扇，黑框；上面一条红楣写字
            for u0, u1 in ((-w + .055, -.03), (.03, w - .055)):
                for p, q, z0, z1 in ((u0, u1, zw, zw + .055), (u0, u1, zt - .055, zt), (u0, u0 + .05, zw + .05, zt - .05), (u1 - .05, u1, zw + .05, zt - .05)):
                    a.b(p, q, -.030, .030, z0, z1, BLACK, "iron")
            a.b(-w, w, -.030, .028, zt, zr, red(), "cab", j=.02)
            words(a, "カチカチ山", (0, (zt + zr) / 2), .17, "#F6F0DF", y=-.034)
            a.b(-.035, .035, -.032, .030, zw, zt, BLACK, "iron")
            tube(a, [(-w + .14, .10, 1.02), (w - .14, .10, 1.02)], .016, "#C9CCC9", "iron", 6)          # 窗边扶手
            for u in (-w + .22, 0, w - .22):
                tube(a, [(u, .10, 1.02), (u, .03, .90)], .010, "#C9CCC9", "iron", 5)
            for u0, u1 in ((-w + .055, -.03), (.03, w - .055)):                    # 窗洞里一圈黑胶条，里口压一道铝边
                for p, q, z0, z1 in ((u0 + .05, u1 - .05, zw + .055, zw + .070), (u0 + .05, u1 - .05, zt - .070, zt - .055), (u0 + .05, u0 + .065, zw + .07, zt - .07), (u1 - .065, u1 - .05, zw + .07, zt - .07)):
                    a.b(p, q, -.014, .014, z0, z1, "#121213", "glaze", skip="", j=0)
                for p, q, z0, z1 in ((u0, u1, zw + .040, zw + .052), (u0, u1, zt - .052, zt - .040)):
                    a.b(p, q, .030, .036, z0, z1, "#B4B9B6", "iron", skip="k")
            for u in (-w + .24, w - .24):                                        # 灯
                a.put(K.lathe([(.05, 0), (.05, .02), (.002, .03)], 10).turn(pi / 2, 0, 0).move(u, -.03, .46), "lamp", "#FFF3D2", 0)
    for s in SIDES:                                                              # 四根角柱
        for t in SIDES:
            a.B(s * (x1 - .035) - .045, s * (x1 - .035) + .045, t * (y1 - .035) - .045, t * (y1 - .035) + .045, zb, zr, "#262628", "iron", b=.018)
    # 长边的窗
    def panes(y, cuts, s):
        for u0, u1 in zip(cuts[:-1], cuts[1:]):
            for p, q, z0, z1 in ((u0, u1, zw, zw + .055), (u0, u1, zt - .055, zt), (u0, u0 + .05, zw + .05, zt - .05), (u1 - .05, u1, zw + .05, zt - .05)):
                a.b(p, q, y - .030, y + .030, z0, z1, BLACK, "iron")
            for p, q, z0, z1 in ((u0 + .05, u1 - .05, zw + .055, zw + .070), (u0 + .05, u1 - .05, zt - .070, zt - .055), (u0 + .05, u0 + .065, zw + .07, zt - .07), (u1 - .065, u1 - .05, zw + .07, zt - .07)):
                a.b(p, q, y - .014, y + .014, z0, z1, "#121213", "glaze", skip="", j=0)          # 黑胶条
            for z0 in (zw + .040, zt - .052):
                i = y - s * .033
                a.b(u0, u1, i - .003, i + .003, z0, z0 + .012, "#B4B9B6", "iron", skip="")
        a.b(cuts[0], cuts[-1], y - .030, y + .030, zt, zr, red(), "cab", j=.02)
    panes(y1 - .025, [-x1 + .06, -.56, .56, x1 - .06], 1)
    panes(-y1 + .025, [-x1 + .06, -dw], -1)
    panes(-y1 + .025, [dw, x1 - .06], -1)
    a.b(-dw, dw, -y1, -y1 + .055, zt + .02, zr, red(), "cab", j=.02)
    a.b(-dw - .02, dw + .02, -y1 + .10, -y1 + .16, zt - .03, zt + .10, "#55595A", "iron")                     # 门轨
    with a.at((0, y1 - .025, 0), yaw=pi):
        words(a, "天上山ロープウェイ", (0, (zt + zr) / 2), .165, "#F6F0DF", y=-.034)
        words(a, "1号車", (1.30, .34), .13, "#F6F0DF", y=-.032)
    with a.at((0, -y1 + .025, 0)):
        words(a, "天上山ロープウェイ", (0, (zt + zr) / 2), .165, "#F6F0DF", y=-.034)
    # 顶：奶白的浅拱，四边红檐，检修走道、天窗、通风帽
    n = 7
    t = np.linspace(-1, 1, n)
    P = [(x, (y1 + .05) * q, zr + .02 + .15 * (1 - q * q)) for x in (-x1 - .05, x1 + .05) for q in t]
    a.put(K.Piece(P, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)]).box_uv(r), "cab", "#E9E4D6", 0, smooth=True, k=np.tile([.86, .95, 1, 1.02, 1, .95, .86], 2))
    a.b(-x1 + .05, x1 - .05, -y1 + .05, y1 - .05, zr - .045, zr - .02, "#EFEADC", "glaze", skip="t")               # 天花板
    for s in SIDES:
        a.b(-x1 - .06, x1 + .06, s * (y1 + .02) - .035, s * (y1 + .02) + .035, zr - .02, zr + .05, REDD, "cab")
        q = [(s * (x1 + .05), (y1 + .05) * v, zr + .02 + .15 * (1 - v * v)) for v in t]
        base = [(s * (x1 + .05), (y1 + .05) * v, zr - .02) for v in t]
        V = base + q
        a.put(K.Piece(V, [((i, i + 1, n + i + 1, n + i) if s > 0 else (i + 1, i, n + i, n + i + 1)) for i in range(n - 1)]).box_uv(r), "cab", REDD, .02)
        for x in (-1.1, -.35, .35, 1.1):                                          # 顶上的加劲
            a.put(K.tube([(x, (y1 + .04) * v * s, zr + .035 + .15 * (1 - v * v)) for v in (1, .7, .35, 0)], .014, 5, caps=False), "cab", "#D5CFC0", .02)
        a.b(-.55 + s * .95, .55 + s * .95 - .3, -.16, .16, zr - .058, zr - .046, "#FFF6DC", "lamp", skip="t", j=0)     # 顶灯
    a.put(K.lathe([(.13, 0), (.13, .07), (.16, .09), (.10, .15), (.002, .16)], 12).move(1.15, -.5, zr + .10), "cab", "#D5CFC0", .02, smooth=True)
    a.put(K.lathe([(.13, 0), (.13, .07), (.16, .09), (.10, .15), (.002, .16)], 12).move(-1.15, -.5, zr + .10), "cab", "#D5CFC0", .02, smooth=True)
    # 车内：中间一道长扶手、立杆、吊环，靠外侧一条窄长凳
    for x in (-1.05, 1.05):
        tube(a, [(x, .12, 0), (x, .12, zr - .04)], .019, "#C9CCC9", "iron", 7)
        a.put(K.lathe([(.045, 0), (.04, .015), (.02, .02)], 8).move(x, .12, 0), "iron", "#9DA2A0", 0)
    tube(a, [(-1.45, .12, 1.86), (1.45, .12, 1.86)], .016, "#C9CCC9", "iron", 6)
    for k in range(7):
        x = -.90 + .30 * k
        tube(a, [(x, .12, 1.86), (x, .12, 1.66)], .008, "#D9CDB0", "cloth", 4, False)
        g = np.linspace(0, TAU, 9)
        a.put(K.tube(np.stack([x + .045 * np.cos(g), 0 * g + .12, 1.615 + .045 * np.sin(g)], 1), .009, 4, caps=False, up=(0, 1, 0)), "glaze", "#F1EDE2", 0, smooth=True)
    a.B(-.95, .95, y1 - .42, y1 - .10, .38, .44, "#B5543C", "cloth", b=.015)
    for x in (-.8, 0, .8):
        a.b(x - .025, x + .025, y1 - .38, y1 - .12, 0, .38, "#8F9694", "iron", skip="tb")
    for x in np.linspace(-.72, .72, 4):                                           # 凳面的扣子和缝线
        a.b(x - .003, x + .003, y1 - .418, y1 - .102, .439, .4425, "#8E3F2C", "cloth", skip="b", j=0)
    # 门对面那道楣板里侧：线路图条；两头：册子夹、告示贴
    with a.at((0, y1 - .058, 0)):                                                  # 局部 −Y 朝车里
        a.b(-1.10, 1.10, -.008, 0, zt + .035, zr - .055, "#F6F1E4", "glaze", skip="k", j=0)
        zc_ = (zt + zr) / 2 - .012
        for d, c, o in ((.010, "#C2352B", .010),):
            a.put(K.Piece([(-.78, -o, zc_ - .040), (.78, -o, zc_ + .020), (.78, -o, zc_ + .020 + d), (-.78, -o, zc_ - .040 + d)], [(0, 1, 2, 3)]).box_uv(), "tone", c, 0, occ=0)
        for u, v, t in ((-.78, -.036, "山麓駅"), (.78, .024, "山頂駅")):
            disc(a, (u, zc_ + v), .020, .020, "#C2352B", -.012, 12)
            disc(a, (u, zc_ + v), .011, .011, "#F6F1E4", -.014, 12)
            words(a, t, (u + (.13 if u > 0 else -.13), zc_ + v), .052, "#2E2622", y=-.012)
        for u, t, c in ((-.30, "天上山", "#5C7F55"), (.22, "河口湖", "#2F6E9E")):
            words(a, t, (u, zc_ + .034 if u < 0 else zc_ - .050), .044, c, y=-.012)
        words(a, "約3分", (-.03, zc_ - .056), .040, "#3A332E", y=-.012)
    for s in SIDES:
        with a.at((s * (x1 - .064), 0, 0), yaw=-s * pi / 2):                       # 两头的内壁：局部 −Y 朝车里
            BT.rack(a, -s * .62, .50, .46, .30, 0, 3, 1)
            a.b(-.20, .20, -.004, 0, .56, .80, "#F6F1E4", "glaze", skip="k", j=0)
            words(a, "窓から手を", (0, .735), .052, "#B3271F", y=-.008)
            words(a, "出さないで", (0, .665), .052, "#B3271F", y=-.008)
            words(a, "ゆれます ご注意", (0, .595), .036, "#3A332E", y=-.008)
            a.b(s * .52, s * .52 + .16, -.05, 0, .58, .80, "#C2352B", "glaze", skip="k")              # 呼叫器
            a.b(s * .52 + .03, s * .52 + .13, -.054, -.05, .70, .77, "#F1EDE2", "glaze", skip="k", j=0)
    body = a.close(coll, occ=.5)
    # 吊臂另成一件：页面照车身量地板和墙时不算它。两根弯臂从车顶两头出来，绕到外侧（+Y），在索下面收到一根销轴上
    a = Asm("HANGER", 1808)
    r = a.rng
    zp = HANG - .20
    for s in SIDES:
        a.B(s * .82 - .12, s * .82 + .12, -.42, .42, zr + .14, zr + .23, "#7E2A22", "cab", b=.012)
        PA = [A3(s * .82, .02, zr + .22), A3(s * .72, .34, zr + .50), A3(s * .50, .50, zr + .90), A3(s * .15, .50, zp - .05)]
        for p, q in zip(PA[:-1], PA[1:]):
            PG.bar(a, r, p, q, .13, .10, ["#9A2F27", "#8E2B24"], "cab", up=(0, 1, 0), bevel=.012)
        for p in PA[1:3]:
            a.put(ball(.085, 9, 5).move(*p), "cab", "#8E2B24", .02, smooth=True)
        a.B(s * .82 - .07, s * .82 + .07, -.36, -.22, zr + .02, zr + .16, "#55595A", "iron", b=.01)
    a.B(-.62, .62, .44, .56, zr + .62, zr + .72, "#8E2B24", "cab", b=.012)
    a.B(-.20, .20, .42, .58, zp - .14, zp + .12, "#9A2F27", "cab", b=.02)
    a.put(K.lathe([(.055, 0), (.055, .42), (.075, .42), (.075, .47), (.002, .475)], 12).turn(-pi / 2, 0, 0).move(0, .13, zp), "iron", "#6B7070", .02, smooth=True)
    a.close(coll, occ=0)
    return body


def door_(coll):
    """一扇推拉门：原点在门底正中。"""
    a = Asm("DOOR", 1802)
    w, h = .375, 1.96
    a.b(-w, w, -.018, .018, .02, .86, RED, "cab", skip="")
    for z0, z1 in ((.62, .70), (.735, .755)):
        a.b(-w, w, -.022, -.018, z0, z1, "#F3EEE0", "glaze", skip="k", j=0)
    for p, q, z0, z1 in ((-w, w, .86, .92), (-w, w, h - .06, h), (-w, -w + .05, .92, h - .06), (w - .05, w, .92, h - .06)):
        a.b(p, q, -.020, .020, z0, z1, BLACK, "iron")
    for s in SIDES:
        tube(a, [(w - .12, s * .045, .95), (w - .12, s * .045, 1.25)], .010, "#C9CCC9", "iron", 5)
    return a.close(coll, occ=0)


def carriage(coll):
    """行走机构：原点在钢索上，X 顺着索。四对轮子骑在索上；朝里那一侧（−Y）索以下全空着，让鞍座从下面过去。"""
    a = Asm("CARRIAGE", 1803)
    r = a.rng
    for x in (-.92, -.36, .36, .92):
        for y0, y1_ in ((-.035, .035),):
            a.put(K.lathe([(.05, -.034), (.135, -.034), (.135, -.022), (.105, -.012), (.105, .012), (.135, .022), (.135, .034), (.05, .034)], 16).turn(pi / 2, 0, 0).move(x, 0, .118), "iron", "#4A4D4E", .03, smooth=False)
        a.put(K.lathe([(.024, -.12), (.024, .12), (.001, .121)], 8).turn(pi / 2, 0, 0).move(x, 0, .118), "iron", "#A9ADAB", .02, smooth=True)
    for s in SIDES:
        for x in (-.64, .64):                                                    # 两轮一组的小摇臂
            a.B(x - .40, x + .40, s * .075 - .012, s * .075 + .012, .06, .20, "#8E2B24", "cab", b=.006)
            a.put(K.lathe([(.05, -.02), (.05, .02), (.002, .021)], 10).turn(pi / 2, 0, 0).move(x, s * .095, .20), "iron", "#6B7070", .02)
        a.B(-.78, .78, s * .105 - .014, s * .105 + .014, .16, .29, "#9A2F27", "cab", b=.008)
    a.B(-.25, .25, -.11, .13, .29, .33, "#8E2B24", "cab", b=.008)
    a.B(-.17, .17, .105, .15, -.30, .25, "#9A2F27", "cab", b=.012)                   # 外侧垂下来吊销轴的耳板
    a.b(-.05, .05, -.32, -.08, .10, .14, "#6B7070", "iron")                         # 夹住牵引索的小臂
    a.B(-.12, .12, -.345, -.255, -.02, .10, "#55595A", "iron", b=.01)
    return a.close(coll, occ=0)


def groove(a, s0, s1, y, inner, n, w=.13, col="#55595A"):
    """托着钢索的弧形鞍座：顺着索的曲线，从朝里那侧（inner = ∓1）托上来。"""
    ss_ = np.linspace(s0, s1, n)
    z = rope_z(ss_)
    for (u0, v0), (u1, v1) in zip(zip(ss_[:-1], z[:-1]), zip(ss_[1:], z[1:])):
        for y0, y1_, d0, d1, c in ((y - .055, y + .045, -.075, -.022, "#7B8080"), (y + inner * .055 - .012, y + inner * .055 + .012, -.075, -.004, "#7B8080"), (y + inner * .16 - .07, y + inner * .16 + .07, -.34, -.075, col)):
            V = [(u, yy, zz + d) for u, zz in ((u0, v0), (u1, v1)) for yy, d in ((y0, d0), (y1_, d0), (y1_, d1), (y0, d1))]
            a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]).box_uv(a.rng), "iron", c, .02)
    for i in range(0, n, max(2, n // 6)):                                          # 牵引索的托轮
        a.put(K.lathe([(.03, -.03), (.075, -.03), (.055, 0), (.075, .03), (.03, .03)], 10).turn(pi / 2, 0, 0).move(ss_[i], y + inner * .30, z[i] - .135), "iron", "#4A4D4E", .02)
        a.b(ss_[i] - .02, ss_[i] + .02, y + inner * .30 - .05, y + inner * .30 + .05, z[i] - .30, z[i] - .13, "#6B7070", "iron")


def lattice_(a, sec, col, diag=.045, leg=.09):
    """四角格构：sec = [(z, 半宽x, 半宽y, 中心x)] 从上到下。"""
    r = a.rng
    P = [[A3(cx + sx * hx, sy * hy, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, hx, hy, cx in sec]
    for i in range(len(P) - 1):
        for k in range(4):
            PG.bar(a, r, P[i][k], P[i + 1][k], leg, leg, [col], "iron", up=(1, 0, 0), lite=True)
            q = (k + 1) % 4
            for u, v in ((P[i][k], P[i + 1][q]), (P[i][q], P[i + 1][k])):
                PG.bar(a, r, u, v, diag, diag * .5, [col], "iron", up=(0, 0, 1), lite=True)
            PG.bar(a, r, P[i + 1][k], P[i + 1][q], diag * 1.2, diag, [col], "iron", up=(0, 0, 1), lite=True)


# 支架和站口架脚下的地面（相对山麓站地面；量自 2026-12-25 的高程，roam/ropeway.js 会核对，差太多就在控制台提醒）
GROUND = {34.0: 15.6, 36.0: 17.4, 38.0: 19.0, 40.0: 20.5, 42.0: 22.0, 66.0: 44.2, 68.0: 46.4, 70.0: 47.6, 72.0: 48.7, 74.0: 49.4, 76.0: 49.9}
gnd = lambda s: float(np.interp(s, list(GROUND), list(GROUND.values())))


def tower(coll):
    """中间的支架：正中一根格构柱，车厢从两边过；顶上一根横担，两头托索。坐标直接用索道坐标（x = s）。"""
    a = Asm("TOWER", 1804)
    r = a.rng
    s0, zt = TOWER, float(rope_z(TOWER))
    c = "#A9B1AD"
    zg = gnd(s0)
    za, zb = zt - .60, zt - 5.4                                                   # 车厢经过的那一段柱子要窄
    sec = [(za, .52, .42, s0), (za - 1.2, .52, .42, s0), (za - 2.4, .54, .43, s0), (za - 3.6, .56, .44, s0), (zb - .4, .60, .46, s0)]
    k = int(np.ceil((zb - .4 - zg - .2) / 1.5))
    for i in range(1, k + 1):
        t = i / k
        sec.append((zb - .4 + (zg + .1 - zb + .4) * t, .60 + .95 * t, .46 + 1.05 * t, s0))
    lattice_(a, sec, c)
    for sx in SIDES:                                                             # 混凝土墩，跟着坡一高一低
        for sy in SIDES:
            x, y = s0 + sx * 1.55, sy * 1.51
            zz = gnd(x)
            a.put(W.stub(r, .85, .85, 3.4, .04, .01).move(x, y, max(zz + .35, zg + .22) - 1.7), "step", "#B2ACA0", .03)
            tube(a, [(x, y, zg - .1), (x, y, max(zz + .4, zg + .3))], .07, c, "iron", 6)
    # 坡陡，车厢开过去以后，车尾的顶棚会扫到横担底下：横担、鞍座都要在索下 0.5 米以内，更低的东西只能放在 y = 0.95 以里
    ibeam(a, (s0, -1.94, zt - .40), (s0, 1.94, zt - .40), .20, .30, RED, "cab")      # 横担
    for s in SIDES:
        groove(a, s0 - .95, s0 + .95, s * GAUGE, -s, 10)
        for d in (-.42, .42):                                                     # 横担两侧顺着索的坡各加一根
            z = float(rope_z(s0 + d)) - .42
            PG.bar(a, r, (s0 + d, s * .45, z - .08), (s0 + d, s * 1.92, z), .10, .12, [REDD], "cab", up=(0, 0, 1), lite=True)
        PG.bar(a, r, (s0, s * .44, zt - 1.35), (s0, s * .93, zt - .52), .10, .08, [RED], "cab", up=(1, 0, 0), lite=True)
        a.b(s0 - .52, s0 + .52, min(s * .5, s * .94), max(s * .5, s * .94), zt - .60, zt - .575, "#7B8080", "iron")             # 检修踏板和矮栏
        rail_(a, coll, [(s0 - .50, s * .52, zt - .57), (s0 - .50, s * .92, zt - .57)], .30, "#D9D5C6", step=1.0, bars=1, block=False, r_=.014)
    z = zt - .9
    while z > zg + .8:                                                            # 爬梯
        a.b(s0 + .60, s0 + .63, -.18, .18, z - .012, z + .012, "#D9D5C6", "iron", skip="")
        z -= .36
    for y in (-.18, .18):
        tube(a, [(s0 + .615, y, zt - .5), (s0 + .64, y, zt - 5.8), (s0 + 1.45, y * 1.2, zg + .3)], .016, "#D9D5C6", "iron", 5)
    a.b(s0 - .64, s0 - .60, -.30, .30, zg + 2.0, zg + 2.45, "#F1EDE2", "glaze", skip="")
    with a.at((s0 - .645, 0, zg + 2.22), yaw=-pi / 2):
        words(a, "1", (0, 0), .30, "#A62C25", y=-.004)
    return a.close(coll, occ=.5)


def portal(coll):
    """山顶站口的鞍座架：索从坡上弯平的那一段，两排柱子、弧形托梁一直接到站里。"""
    a = Asm("PORTAL", 1805)
    r = a.rng
    c = "#A9B1AD"
    e = RUN - 15.7                                                               # 站房前沿
    for s in SIDES:
        groove(a, S1 - .35, BEND + .4, s * GAUGE, -s, 22)
        n = 6
        ss_ = np.linspace(BEND + .4, e + .3, n)
        groove(a, BEND + .4, e + .3, s * GAUGE, -s, n)
    for s0 in (S1 + .75, BEND - .35, e - 2.9):
        zt, zg = float(rope_z(s0)), gnd(min(s0, 76.0))
        zg = zg if s0 < 76 else 50.0
        for y in SIDES:
            a.B(s0 - .13, s0 + .13, y * .34 - .11, y * .34 + .11, zg - 1.6, zt - .52, c, "iron", b=.012)
        a.put(W.stub(r, 1.3, 1.5, 2.2, .04, .01).move(s0, 0, zg + .22 - 1.1), "step", "#B2ACA0", .03)
        ibeam(a, (s0, -1.95, zt - .42), (s0, 1.95, zt - .42), .20, .28, RED, "cab")
        z = zg + .6
        while z < zt - 1.2:
            q = min(z + 1.3, zt - .7)
            PG.bar(a, r, (s0, -.34, z), (s0, .34, q), .06, .04, [c], "iron", up=(1, 0, 0), lite=True)
            PG.bar(a, r, (s0, .34, z), (s0, -.34, q), .06, .04, [c], "iron", up=(1, 0, 0), lite=True)
            z += 1.3
        for y in SIDES:
            PG.bar(a, r, (s0, y * .42, zt - 1.35), (s0, y * .93, zt - .54), .09, .07, [RED], "cab", up=(1, 0, 0), lite=True)
    q = [S1 + .75, BEND - .35, e - 2.9, e + .2]
    for u, v in zip(q[:-1], q[1:]):                                              # 中间的检修走道
        z0, z1 = float(rope_z(u)) - .34, float(rope_z(v)) - .34
        PG.bar(a, r, (u, 0, z0), (v, 0, z1), .62, .04, ["#7B8080"], "iron", up=(0, 0, 1), lite=True)
        for y in SIDES:
            tube(a, [(u, y * .32, z0 + .85), (v, y * .32, z1 + .85)], .018, "#D9D5C6", "iron", 5)
            for t in np.linspace(0, 1, 4)[:-1]:
                p = A3(u + (v - u) * t, y * .32, z0 + (z1 - z0) * t)
                tube(a, [p, p + UP * .85], .014, "#D9D5C6", "iron", 5, False)
    return a.close(coll, occ=.5)


def wheel(coll):
    """山顶站的大绞轮：平着转，两条牵引索绕过它。原点在轮心。"""
    a = Asm("WHEEL", 1806)
    R_ = GAUGE - .30
    a.put(K.lathe([(R_ - .16, -.07), (R_ + .03, -.07), (R_ - .02, -.02), (R_ - .02, .02), (R_ + .03, .07), (R_ - .16, .07), (R_ - .16, -.07)], 40), "cab", RED, .01)
    a.put(K.lathe([(.05, -.24), (.24, -.22), (.26, .0), (.24, .22), (.10, .30), (.002, .30)], 16), "iron", "#6B7070", .02, smooth=True)
    for k in range(8):
        t = k * TAU / 8
        PG.bar(a, a.rng, (.2 * cos(t), .2 * sin(t), 0), ((R_ - .12) * cos(t), (R_ - .12) * sin(t), 0), .13, .09, [RED, "#B5302A"], "cab", bevel=.01)
    ob = a.close(coll, occ=0)
    return ob


SWING = (11.6, 9.4, 3.46, 2.92)                                                  # 秋千：山顶站场地坐标 (u, v)、横梁高、绳长


def swing(coll):
    """秋千的座板和绳：原点在横梁下的转轴，绕 X 荡。"""
    a = Asm("SWING", 1807)
    L = SWING[3]
    a.B(-.34, .34, -.17, .17, -L - .02, -L + .035, "#B08256", "wood", b=.014)
    a.b(-.34, .34, .13, .16, -L + .30, -L + .42, "#A07448", "wood", skip="")
    for s in SIDES:
        t = np.linspace(0, 1, 6)
        for y in (-.12, .14):
            tube(a, [(s * .36, 0, -.02), (s * .345, y * .25, -L * .72), (s * .33, y, -L)], .013, "#C9B384", "straw", 6)
        a.put(K.lathe([(.022, 0), (.03, .03), (.022, .06)], 7).move(s * .345, 0, -L * .72 - .03), "straw", "#B09A70", .02)
        a.put(K.lathe([(.035, -.05), (.035, .03), (.015, .04)], 8).move(s * .36, 0, -.0), "iron", "#4A4D4E", .02)
    return a.close(coll, occ=0)


def ropecar(coll):
    car(coll), door_(coll), carriage(coll), tower(coll), portal(coll), wheel(coll), swing(coll)
    s = np.r_[np.arange(ANCHOR, 95.01, .5)]
    A = Asm("TMP", 1)
    B = bpy.data.objects.new("MARK_ropeway", None)
    for k, v in dict(rope=json.dumps([[round(float(q), 2), round(float(rope_z(q)), 3)] for q in s], separators=(",", ":")), stops=json.dumps(STOP), floors=json.dumps([round(f, 3) for f in FLOOR]), gauge=GAUGE, hang=HANG, size=json.dumps([CL, CW, CH]), gap=GAP, wheel=WHEEL_S, zf=round(ZF, 3), run=round(RUN, 3), rise=round(RISE, 3),
                     low=json.dumps([LOW[0], LOW[1], LOW[2]]), top=json.dumps([TOP[0], TOP[1], TOP[2]]), tower=TOWER, ends=json.dumps([ANCHOR, WHEEL_S]), door=json.dumps([.375, .74, -(CW / 2 - .085)]), ground=json.dumps(sorted(GROUND.items())), swing=json.dumps(SWING)).items():
        B[k] = v
    coll.objects.link(B)
    print("   索：山麓地锚高 %.2f，支架顶 %.2f（离地 %.1f），鞍座从 s=%.1f 高 %.2f 弯到 %.2f；最陡 %.1f 度" % (ZA, float(rope_z(TOWER)), float(rope_z(TOWER)) - gnd(TOWER), S1, Z1, ZF, math.degrees(math.atan(float(np.max(rope_slope(np.linspace(-4, 95, 400))))))), flush=True)


# ============================================================================ 两站共用的小件
def buffers(a, s_, y, z):
    """车停到头时顶着的缓冲器。"""
    a.b(s_ - .14, s_ + .02, y - .10, y + .10, .02, z + .14, "#E3B437", "cab", skip="b")
    a.put(K.lathe([(.07, 0), (.07, .12), (.095, .13), (.095, .19), (.002, .20)], 12).turn(0, pi / 2, 0).move(s_ + .02, y, z), "iron", "#2C2C2E", .02, smooth=True)


def island(a, pv, coll, s0, s1, z, stop, zg, end=1):
    """两条索道中间的站台：混凝土墩、黄黑边、盲道砖、开了门口的护栏。end 是顺着 s 哪一头封住。"""
    r = a.rng
    w = GAUGE - CW / 2 - GAP
    for s in SIDES:
        with a.at(((s0 + s1) / 2, 0, 0), yaw=0 if s < 0 else pi):
            SH.panel(a, r, -(s1 - s0) / 2, (s1 - s0) / 2, zg, z - .10, "#BDB6A8", "step", step=.6, d=w - .02, wob=.002, shade=lambda u, v: (1 - .16 * np.exp(-np.maximum(v - zg, 0) / .3))[:, None] * np.ones((1, 3)))
            n = int((s1 - s0) / .22)
            for i in range(n):                                                    # 站台边：黄黑相间
                u0 = -(s1 - s0) / 2 + (s1 - s0) * i / n
                a.b(u0, u0 + (s1 - s0) / n, -w, -w + .03, z - .10, z - .002, "#E3B437" if i % 2 else "#2E2E30", "glaze", skip="kb", j=0)
            for i in range(int((s1 - s0) / .30)):                                  # 盲道砖
                u = -(s1 - s0) / 2 + .15 + .30 * i
                pv.put(T.box(u - .14, u + .14, -.60, -.32, z, z + .008, "b", .2, r).turn(0, 0, 0 if s < 0 else pi).move((s0 + s1) / 2, 0, 0), "glaze", "#E0B63C", .03)
    pv.put(T.box(s0, s1, -w, w, z - .12, z, "b", .3, r), "step", "#C4BDAE", 0)
    e = s1 if end > 0 else s0
    for s in SIDES:
        y = s * (w - .09)
        for u0, u1 in ((s0 + .02, stop - .80), (stop + .80, s1 - .02)):
            if u1 - u0 > .3:
                rail_(a, coll, [(u0, y, z), (u1, y, z)], 1.0, "#F1EDE2", step=1.1, tag="platrail")
        for k in range(2):                                                        # 门口两侧的提示牌
            a.b(stop + (-1) ** k * .86 - .10, stop + (-1) ** k * .86 + .10, y - .012 - .02 * s, y + .012 - .02 * s, z + .55, z + .80, "#E3B437", "glaze", skip="", j=0)
    rail_(a, coll, [(e - end * .04, -w + .09, z), (e - end * .04, w - .09, z)], 1.0, "#F1EDE2", step=.9, tag="platrail")
    with a.at((e, 0, 0), yaw=end * pi / 2):                                       # 站台尽头那一面
        SH.panel(a, r, -w, w, zg, z, "#BDB6A8", "step", step=.6, wob=.002, shade=lambda u, v: (1 - .16 * np.exp(-np.maximum(v - zg, 0) / .3))[:, None] * np.ones((1, 3)))
    deck(a, coll, "island", [[(s0, -w, z), (s0, w, z)], [(s1, -w, z), (s1, w, z)]])


def tube_lamp(a, coll, p, L=1.2, yaw=0.0, lit=6.0):
    with a.at(p, yaw=yaw):
        a.b(-L / 2, L / 2, -.06, .06, 0, .05, "#E8E3D6", "glaze", skip="t")
        a.b(-L / 2 + .04, L / 2 - .04, -.035, .035, -.035, .0, "#FFF8E4", "lamp", skip="t", j=0)
        mark(a, coll, "lantern", (0, 0, -.3), 0, reach=lit)


def poster(a, u, z, w, h, k, y=0.0):
    """告示、海报：小画一张。"""
    a.b(u - w / 2 - .025, u + w / 2 + .025, y - .025, y, z - h / 2 - .025, z + h / 2 + .025, "#6B5442", "wood", skip="k")
    if k == 0:
        q = hills(a, u - w / 2, u + w / 2, z - h / 2, z + h / 2, y - .028)
        words(a, "天上山公園", (u, z + h * .38), w * .13, "#A62C25", y=q - .002)
    elif k == 1:
        a.b(u - w / 2, u + w / 2, y - .030, y - .026, z - h / 2, z + h / 2, "#F4EFE1", "tone", skip="k", j=0)
        words(a, "運賃", (u, z + h * .36), w * .20, "#A62C25", y=y - .034)
        for i, t in enumerate(("おとな往復 千円", "こども往復 五百円", "かたみち 半額")):
            words(a, t, (u, z + h * (.12 - .20 * i)), w * .085, "#3A332E", y=y - .034)
    elif k == 2:
        a.b(u - w / 2, u + w / 2, y - .030, y - .026, z - h / 2, z + h / 2, "#F7E8C8", "tone", skip="k", j=0)
        rabbit(a, u - w * .22, z - h * .36, w * .46, y - .032)
        tanuki(a, u + w * .24, z - h * .36, w * .46, y - .032)
        words(a, "カチカチ山", (u, z + h * .38), w * .13, "#A62C25", y=y - .034)
    else:
        a.b(u - w / 2, u + w / 2, y - .030, y - .026, z - h / 2, z + h / 2, ["#E6EEF0", "#F4EFE1", "#EFE6D2"][k % 3], "tone", skip="k", j=0)
        words(a, ["のりば", "ご案内", "お知らせ"][k % 3], (u, z + h * .34), w * .17, "#2F4E7A", y=y - .034)
        for i in range(5):
            a.b(u - w * .38, u + w * (.38 if i % 2 else .22), y - .034, y - .031, z + h * (.14 - .12 * i) - .008, z + h * (.14 - .12 * i) + .008, "#8E877A", "tone", skip="k", j=0)


def vending(a, coll, x, y, yaw, col, z=0.0):
    """饮料贩卖机（没有牌子）。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.50, .50, -.36, .36, .04, 1.83, col, "glaze", b=.02)
        a.b(-.45, .45, -.372, -.36, .78, 1.74, "#EDF1EF", "lamp", skip="k", j=0)
        for j in range(3):
            a.b(-.43, .43, -.385, -.372, .80 + .30 * j, .82 + .30 * j, "#9DA2A0", "iron", skip="k")
            for i in range(8):
                c = ["#C23A2B", "#2F6E9E", "#E3A94C", "#4F8A5A", "#F1EDE2", "#7A4632", "#D9702E", "#5B7C8E"][(i * 3 + j * 5) % 8]
                a.put(K.lathe([(.033, 0), (.036, .02), (.036, .15), (.020, .185), (.020, .20)], 7).move(-.36 + .103 * i, -.392, .825 + .30 * j), "glaze", c, .03, smooth=True)
        a.b(-.42, .42, -.374, -.36, .60, .74, "#3A3C3E", "iron", skip="k")
        words(a, "のみもの", (-.08, .67), .085, "#F6F0DF", y=-.378)
        a.b(-.34, .34, -.378, -.36, .16, .38, "#2A2B2D", "iron", skip="k")
        a.b(.24, .36, -.380, -.36, .46, .56, "#C9CCC9", "iron", skip="k")
        solid(a, coll, "vending", (0, 0, .92), (1.02, .74, 1.86))
        mark(a, coll, "lantern", (0, -.7, 1.3), 0, reach=4.0)


def bins(a, coll, x, y, yaw, z=0.0):
    with a.at((x, y, z), yaw=yaw):
        for u, c, t in ((-.29, "#5C7F55", "もえる"), (.29, "#5A7C96", "びん・缶")):
            a.B(u - .25, u + .25, -.22, .22, .05, .88, c, "glaze", b=.02)
            a.b(u - .14, u + .14, -.232, -.22, .70, .79, "#2A2B2D", "iron", skip="k")
            words(a, t, (u, .56), .085, "#F6F0DF", y=-.226)
        solid(a, coll, "bin", (0, 0, .46), (1.15, .48, .92))


def bench_(a, coll, x, y, z, yaw, L=1.6, seat=True, col=("#A9835C", "#9C764F")):
    """铸铁脚、木条面、带靠背的长凳。"""
    with a.at((x, y, z), yaw=yaw):
        for v in (-.17, -.04, .09):
            PG.bar(a, a.rng, (-L / 2, v, .43), (L / 2, v, .43), .11, .035, col, "wood", bevel=.008)
        for q in (.58, .72):
            PG.bar(a, a.rng, (-L / 2, .21 + (q - .58) * .3, q), (L / 2, .21 + (q - .58) * .3, q), .03, .10, col, "wood", bevel=.008)
        for u in (-L * .38, L * .38):
            tube(a, [(u, -.20, 0), (u, -.17, .40), (u, .16, .40), (u, .20, .0)], .020, "#35383A", "iron", 6)
            tube(a, [(u, .16, .40), (u, .27, .82)], .018, "#35383A", "iron", 6)
        solid(a, coll, "bench", (0, .03, .24), (L, .48, .46))
        solid(a, coll, "bench", (0, .25, .62), (L, .08, .42))
        if seat:
            mark(a, coll, "seat", (0, -.05, .45), 0, high=.44)


def shrubs(a, pts):
    for x, y, rx, ry, h, z in pts:
        W.shrub(a, x, y, z - .05, rx, ry, h, n=40)


# ============================================================================ 山麓站
HALL = (-10.6, -4.8, -4.2, 4.6)                                                  # 站房（索道坐标）：s0 s1 y0 y1，+y 是游客来的一侧


def rope_low(coll):
    a, pv = Asm("LOW_station", 1811), Asm("LOW_floor", 1812)
    r = pv.rng = a.rng
    yw = yaw_in(LOW)
    x0, x1, y0, y1 = HALL
    zf, zh = .12, 3.42
    with a.at((0, 0, 0), yaw=yw), pv.at((0, 0, 0), yaw=yw):
        # ---- 站房四面墙
        w0 = [(.9, 2.3, .95, 2.35), (3.3, 4.9, .95, 2.35)]
        wall(a, coll, (x0, y0), (x1, y0), 0, zh, w0, tag="hall")
        for h, q in zip(w0, (("curtain", "#C8806A", .58), ("blind", "#EFE6CF", .34))):
            frame_(a, (x0, y0), (x1, y0), 0, h, 3, dress=q, sill=3, box=True)
        w1 = [(.55, 2.35, 1.0, 2.45), (3.20, 5.20, zf, 2.62, "door"), (6.2, 8.2, 1.0, 2.45)]
        wall(a, coll, (x1, y0), (x1, y1), 0, zh, w1, tag="hall")
        for h in (w1[0], w1[2]):
            frame_(a, (x1, y0), (x1, y1), 0, h, 3, dress=("blind", "#EFE6CF", .22), sill=2)
        w2 = [(.55, 2.65, zf, 2.55, "door"), (3.45, 5.15, 1.02, 2.10)]
        wall(a, coll, (x1, y1), (x0, y1), 0, zh, w2, tag="hall")
        w3 = [(1.0, 2.9, .95, 2.35), (4.6, 6.6, .95, 2.35)]
        wall(a, coll, (x0, y1), (x0, y0), 0, zh, w3, tag="hall")
        for h, q in zip(w3, (("slat", "#E9E2D0", .55), ("curtain", "#C8806A", .62))):
            frame_(a, (x0, y1), (x0, y0), 0, h, 3, dress=q, sill=0 if q[0] == "slat" else 4, box=True)
        # ---- 屋顶：红铁皮两坡，屋脊顺着索道
        yr, zr, ze = .2, 5.10, 3.40
        for P in ([(x0 - .8, y0 - .85, ze - .22), (x1 + .5, y0 - .85, ze - .22), (x1 + .5, yr, zr), (x0 - .8, yr, zr)], [(x1 + .5, y1 + .85, ze - .22), (x0 - .8, y1 + .85, ze - .22), (x0 - .8, yr, zr), (x1 + .5, yr, zr)]):
            metal_roof(a, P)
        PG.bar(a, r, (x0 - .84, yr, zr + .05), (x1 + .54, yr, zr + .05), .22, .10, [REDD], "tin", bevel=.02)
        for x, s in ((x0, -1), (x1, 1)):                                          # 山墙
            q = [(x, y0, zh - .02), (x, y1, zh - .02), (x, yr, zr - .16)]
            for d, f in ((0, 1), (-s * .16, -1)):
                V = [(p[0] + d, p[1], p[2]) for p in q]
                a.put(K.Piece(V, [(0, 1, 2) if s * f > 0 else (2, 1, 0)]).box_uv(r), "white", WHITE, .01)
        for u in (-.5, 0, .5):
            a.b(x0 - .03, x0 - .005, yr + u - .035, yr + u + .035, 3.75, 4.35, "#6B5442", "wood")
        a.b(x0 + .16, x1 - .16, y0 + .16, y1 - .16, zh - .10, zh - .05, "#EFE9DB", "white", skip="t", j=0)            # 天花板
        # ---- 门厅地面、斜坡、站台
        paving(pv, x0 + .16, x1 + .02, y0 + .16, y1 - .02, zf, (.45, .45), ("#C9BFA9", "#BDB29B", "#D3CAB5", "#C4B9A2"), th=.12)
        w = GAUGE - CW / 2 - GAP
        sa, sb, zp = x1 + .02, 1.0, FLOOR[0]
        n = 12
        for i in range(n):                                                        # 等候坡道：混凝土面，每半米一道防滑槽
            u0, u1 = sa + (sb - sa) * i / n, sa + (sb - sa) * (i + 1) / n
            z0, z1 = zf + (zp - zf) * i / n, zf + (zp - zf) * (i + 1) / n
            pv.put(K.Piece([(u0 + .008, -w, z0), (u1 - .008, -w, z1), (u1 - .008, w, z1), (u0 + .008, w, z0)], [(0, 1, 2, 3)]).box_uv(r), "step", ["#B9B2A3", "#C2BBAC", "#B2AB9C"][i % 3], .03)
            a.put(K.Piece([(u0 - .01, -w, z0 - .012), (u0 + .01, -w, z0 - .012), (u0 + .01, w, z0 - .012), (u0 - .01, w, z0 - .012)], [(0, 1, 2, 3)]).box_uv(r), "step", "#6F6A60", 0)
            for s in SIDES:
                q = [(u0, s * w, -.05), (u1, s * w, -.05), (u1, s * w, z1), (u0, s * w, z0)]
                a.put(K.Piece(q if s < 0 else q[::-1], [(0, 1, 2, 3)]).box_uv(r), "step", "#BDB6A8", .02)
        deck(a, coll, "ramp", [[(sa - .4, -w, zf), (sa - .4, w, zf)], [(sa, -w, zf), (sa, w, zf)], [(sb, -w, zp), (sb, w, zp)], [(sb + .1, -w, zp), (sb + .1, w, zp)]])
        for s in SIDES:
            rail_(a, coll, [(sa + .06, s * (w - .09), zf), (sb, s * (w - .09), zp)], 1.0, "#F1EDE2", step=1.2, tag="ramprail")
        island(a, pv, coll, sb, 6.65, zp, STOP[0], 0.0)
        for i in range(4):                                                        # 坡道上的排队提示
            s = sa + .9 + i * 1.25
            zz = zf + (zp - zf) * (s - sa) / (sb - sa)
            pv.put(K.Piece([(s - .06, -.5, zz + .006), (s + .06, -.5, zz + .018), (s + .06, .5, zz + .018), (s - .06, .5, zz + .006)], [(0, 1, 2, 3)]).box_uv(r), "glaze", "#E0B63C", .02)
        # ---- 索道棚：红顶顺着索往上抬，两侧白柱、矮墙
        cx0, cx1, rz = x1 + .15, 7.9, lambda s: 5.62 + (s - (x1 + .15)) * .462
        ey, dz = 4.55, 1.42
        for P in ([(cx0, -ey, rz(cx0) - dz), (cx1, -ey, rz(cx1) - dz), (cx1, 0, rz(cx1)), (cx0, 0, rz(cx0))], [(cx1, ey, rz(cx1) - dz), (cx0, ey, rz(cx0) - dz), (cx0, 0, rz(cx0)), (cx1, 0, rz(cx1))]):
            metal_roof(a, P, rib=.44)
        PG.bar(a, r, (cx0 - .04, 0, rz(cx0) + .05), (cx1 + .04, 0, rz(cx1) + .05), .24, .10, [REDD], "tin", bevel=.02)
        for V in ([(cx0 + .02, ey - .2, rz(cx0) - dz), (cx0 + .02, -ey + .2, rz(cx0) - dz), (cx0 + .02, 0, rz(cx0) - .1)],):          # 两层屋顶之间的小山墙
            a.put(K.Piece(V, [(0, 1, 2), (2, 1, 0)]).box_uv(r), "white", WHITE, 0)
        for s in SIDES:
            yy = s * 4.12
            zt = lambda q: rz(q) - dz * (4.12 / ey) - .13
            PG.bar(a, r, (cx0 + .1, yy, zt(cx0 + .1) - .10), (cx1 - .15, yy, zt(cx1 - .15) - .10), .16, .22, [WHITE], "white", bevel=.012)
            for q in (-4.55, -1.0, 2.6, 6.5):
                a.B(q - .11, q + .11, yy - .11, yy + .11, 0, zt(q) - .1, WHITE, "white", b=.012)
                a.b(q - .14, q + .14, yy - .14, yy + .14, -.05, .30, "#8E8A80", "step", skip="b")
                for d in (-1, 1):
                    if q + d * .7 < 7.6 and q + d * .7 > -4.6:
                        PG.bar(a, r, (q + d * .08, yy, zt(q) - .85), (q + d * .75, yy, zt(q + d * .75) - .18), .09, .09, [WHITE], "white", lite=True)
                PG.bar(a, r, (q, yy, zt(q) - .22), (q, 0, rz(q) - .24), .12, .20, [WHITE], "white", up=(0, 0, 1), bevel=.01)
                solid(a, coll, "post", (q, yy, 1.8), (.24, .24, 3.7))
            with a.at((1.0, yy, 0), yaw=0 if s < 0 else pi):                       # 矮墙、红压顶
                for d in (0, .14):
                    with a.at((0, d, 0), yaw=0 if d == 0 else pi):
                        SH.panel(a, r, -5.6, 5.5 if s < 0 else 5.6, 0, 1.05, WHITE, "white", step=.9, wob=.002, shade=lambda u, v: (1 - .14 * np.exp(-np.maximum(v, 0) / .28))[:, None] * np.ones((1, 3)))
                a.b(-5.7, 5.7, -.04, .18, 1.05, 1.13, RED, "cab", skip="b")
                solid(a, coll, "lowwall", (0, .07, .6), (11.3, .20, 1.25))
        # ---- 坑里：混凝土地、缓冲、地锚
        for u0, u1, v0, v1 in ((x1 + .02, 7.7, w + .02, 4.02), (x1 + .02, 7.7, -4.02, -w - .02), (6.67, 7.7, -w, w)):
            paving(pv, u0, u1, v0, v1, .035, (1.5, 1.5), ("#A9A396", "#B1AB9E", "#A19B8E"), th=.08)
        for s in SIDES:
            buffers(a, STOP[0] - CL / 2 - .31, s * (GAUGE - .55), FLOOR[0] - .21)
            buffers(a, STOP[0] - CL / 2 - .31, s * (GAUGE + .55), FLOOR[0] - .21)
            a.put(W.stub(r, 1.15, 1.25, 1.0, .05, .008).move(ANCHOR - .05, s * (GAUGE - .12), .42), "step", "#AFA99C", .02)
            zz = float(rope_z(ANCHOR + .62))
            for y, q in ((s * GAUGE, .075), (s * (GAUGE - .30), .050)):             # 索从钢套筒里钻进地锚
                tube(a, [(ANCHOR + .30, y, float(rope_z(ANCHOR + .30))), (ANCHOR + .95, y, float(rope_z(ANCHOR + .95)))], q, "#5C6162", n=10)
            solid(a, coll, "anchor", (ANCHOR - .05, s * (GAUGE - .12), .5), (1.2, 1.3, 1.0))
        # ---- 门脸：入口的红雨棚、大字招牌、售票窗
        with a.at((0, y1, 0), yaw=pi):                                             # 局部 −Y 朝游客，u = −s
            ue = -x1 + 1.60                                                       # 入口正中
            for P in ([(ue - 1.75, -1.55, 2.86), (ue + 1.75, -1.55, 2.86), (ue + 1.75, 0, 3.22), (ue - 1.75, 0, 3.22)],):
                metal_roof(a, P, rib=.36, th=.07)
            for s in SIDES:
                PG.bar(a, r, (ue + s * 1.6, -.02, 2.30), (ue + s * 1.6, -1.35, 2.86), .07, .07, [REDD], "cab", lite=True)
            for u0, u1 in ((ue - 1.05, ue - .98), (ue + .98, ue + 1.05)):
                a.b(u0, u1, -.03, .20, zf, 2.56, REDD, "cab", skip="b")
            a.b(ue - 1.05, ue + 1.05, -.03, .20, 2.55, 2.63, REDD, "cab", skip="")
            for s in SIDES:                                                       # 推拉玻璃门敞着，叠在两边
                u = ue + s * 1.45
                a.put(K.Piece([(u - .45, .217, zf + .09), (u + .45, .217, zf + .09), (u + .45, .217, 2.40), (u - .45, .217, 2.40)], [(0, 1, 2, 3)]).box_uv(r), "glassy", "#FFFFFF", 0, occ=0)
                a.b(u - .44, u + .44, .208, .226, 1.10, 1.16, "#C2352B", "glaze", skip="", j=0)            # 防撞条、把手、“营业中”
                tube(a, [(u - s * .36, .18, .95), (u - s * .36, .18, 1.45)], .012, "#C9CCC9", "iron", 6)
                for p, q, z0, z1 in ((u - .50, u + .50, zf, zf + .10), (u - .50, u + .50, 2.38, 2.48), (u - .50, u - .44, zf, 2.45), (u + .44, u + .50, zf, 2.45)):
                    a.b(p, q, .19, .245, z0, z1, BLACK, "iron")
            # 站名大招牌立在檐口上：铁架、白板、红字，下面一条灯槽
            c0, c1 = -x1 + .25, -x0 - .15
            for u in np.linspace(c0 + .3, c1 - .3, 4):
                tube(a, [(u, -.62, 3.18), (u, -.62, 4.42)], .028, "#5C6162", n=6)
                tube(a, [(u, .10, 3.52), (u, -.60, 4.25)], .020, "#5C6162", n=5)
            a.B(c0, c1, -.72, -.65, 3.52, 4.40, "#F6F1E4", "signlit", b=.015)
            for p, q, z0, z1 in ((c0 - .04, c1 + .04, 4.38, 4.46), (c0 - .04, c1 + .04, 3.46, 3.54), (c0 - .04, c0 + .03, 3.5, 4.42), (c1 - .03, c1 + .04, 3.5, 4.42)):
                a.b(p, q, -.76, -.62, z0, z1, RED, "cab")
            words(a, "天上山ロープウェイ", ((c0 + c1) / 2 - .35, 3.97), .50, "#B3271F", y=-.735)
            words(a, "山麓駅", (c1 - .42, 3.97), .20, "#3A332E", y=-.735, vert=True)
            a.b(c0 + .1, c1 - .1, -.86, -.78, 3.40, 3.45, "#FFF6DC", "lamp", j=0)
            for u in (c0 + .2, c1 - .2):
                a.b(u - .015, u + .015, -.84, -.62, 3.42, 3.48, "#5C6162", "iron")
            # 售票窗：木台、玻璃、票价牌
            t0, t1 = -x1 + 3.45, -x1 + 5.15
            for u in np.linspace(t0, t1, 4):
                a.b(u - .03, u + .03, .04, .10, 1.02, 2.10, "#6B5442", "wood")
            for z in (1.02, 1.32, 2.06):
                a.b(t0, t1, .035, .105, z, z + .05, "#6B5442", "wood")
            a.put(K.Piece([(t0 + .03, .080, 1.36), (t1 - .03, .080, 1.36), (t1 - .03, .080, 2.07), (t0 + .03, .080, 2.07)], [(0, 1, 2, 3)]).box_uv(r), "glassy", "#FFFFFF", 0, occ=0)
            BT.tray(a, (t0 + t1) / 2, -.14, 1.012)                                     # 窗台上：零钱盘、册子、一盆花
            BT.bags(a, t0 + .22, -.10, 1.012, 4, "#F1EDE2", "#C2352B", .10, .15)
            for k in range(3):
                a.b(t1 - .42 + .11 * k, t1 - .34 + .11 * k, -.16, -.06, 1.012, 1.13, ["#2F6E9E", "#C23A2B", "#5C7F55"][k], "paper", skip="b", j=.02)
            BT.blind(a, t0 + .04, t1 - .04, 1.36, 2.06, .13, .26, "#EFE6CF")
            PG.bar(a, r, (t0 - .10, -.16, .98), (t1 + .10, -.16, .98), .36, .06, ["#A07C55"], "wood", bevel=.012)
            for u in (t0 + .15, t1 - .15):
                PG.bar(a, r, (u, -.02, .70), (u, -.28, .94), .05, .05, ["#8A6A4C"], "wood", lite=True)
            words(a, "きっぷうりば", ((t0 + t1) / 2, 2.225), .165, "#B3271F", y=-.012)
            poster(a, t1 + .42, 1.55, .52, .78, 1, -.005)
            metal_roof(a, [(t0 - .15, -.60, 2.36), (t1 + .15, -.60, 2.36), (t1 + .15, -.0, 2.62), (t0 - .15, -.0, 2.62)], rib=.30, th=.05)
            mark(a, coll, "window", ((t0 + t1) / 2, -.6, 1.7), 0, reach=5.0)
            mark(a, coll, "lantern", (ue, -1.0, 2.5), 0, reach=7.0)
            a.b(ue - .5, ue + .5, -.90, -.60, 2.76, 2.80, "#FFF6DC", "lamp", skip="t", j=0)
        # ---- 门厅里
        hall_in(a, coll, zf, zh)
        for s in (-2.9, 1.2, 5.2):                                                 # 棚里的灯，吊在两条索外侧
            for y in SIDES:
                zz = rz(s) - dz * (3.35 / ey) - .55
                a.b(s - .55, s + .55, y * 3.35 - .05, y * 3.35 + .05, zz, zz + .07, "#FFF8E4", "lamp", j=0)
                tube(a, [(s, y * 3.35, zz + .05), (s, y * 3.35, zz + .45)], .012, "#8F9694", n=5)
            mark(a, coll, "lantern", (s, 0, FLOOR[0] + 2.6), 0, reach=6.5)
        # 侧面的大字：棚的矮墙上、棚檐下
        with a.at((1.2, 4.27, 0), yaw=pi):
            words(a, "カチカチ山", (0, .56), .46, "#B3271F", y=-.004)
        low_yard(a, pv, coll)
    st = a.close(coll, occ=.9)
    st["roof"] = 3.0
    fl = pv.close(coll, occ=.7, others=[st])
    W.walkable(fl, 1.6)
    b = Asm("LOW_plants", 1813)
    low_plants(b, coll)
    b.close(coll, occ=.6)


def dado(a, p0, p1, z0, gaps=(), h=.86, col="#B9966C"):
    """门厅里的护墙板：竖条木板、压顶、踢脚。局部 −Y 朝屋里；gaps 让开门洞、家具。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    with a.at((p0[0], p0[1], z0), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0])):
        e = [0.0] + sorted(q for g in gaps for q in g) + [L]
        for u0, u1 in zip(e[::2], e[1::2]):
            if u1 - u0 < .1:
                continue
            a.b(u0, u1, -.018, 0, 0, h, col, "wood", skip="kb")
            a.b(u0, u1, -.040, 0, h, h + .045, "#8E6C4A", "wood", skip="k")
            a.b(u0, u1, -.030, 0, 0, .10, "#7A5C44", "wood", skip="kb")
            for k in range(int((u1 - u0) / .30)):
                u = u0 + .15 + .30 * k
                a.b(u - .006, u + .006, -.021, -.018, .10, h, "#8A6B4A", "wood", skip="kb", j=0)


def hall_in(a, coll, zf, zh):
    """山麓站的候车厅：售票间和窗口、售票机、大线路图、纪念品架、观光册架、排队栏、长凳坐垫、绿植、挂钟、吊灯。"""
    r = a.rng
    x0, x1, y0, y1 = HALL
    xi, xe, yi, ye = x0 + .18, x1 - .18, y0 + .18, y1 - .18                        # 里皮
    dado(a, (xi, y0 + .2), (xi, y1 - 1.8), zf, [(5.05, 6.8)])
    dado(a, (xe, yi), (xi, yi), zf)
    dado(a, (xe, y0 + 3.10), (xe, yi), zf)
    # 西墙：大幅线路图；底下长凳
    with a.at((xi, 0, 0), yaw=pi / 2):                                             # 局部 +X 是 +y，−Y 朝屋里
        BT.routemap(a, -3.02, 1.72, 1.70, 1.10, -.004)
    with a.at((0, yi, 0), yaw=pi):
        poster(a, 7.80, 1.66, .56, .80, 5, -.005)
        poster(a, 5.32, 1.66, .46, .66, 2, -.005)
    for y in (-3.05, -1.05):
        bench_(a, coll, x0 + .72, y, zf, pi / 2, 1.5)
        with a.at((x0 + .72, y, zf + .45), yaw=pi / 2):
            for k, c in enumerate(("#B5543C", "#4E7186", "#C9A24E")):
                BT.cushion(a, -.48 + .48 * k, -.05, 0, .42, .36, c, r.normal(0, .06))
    with a.at((x0 + .62, 1.35, zf), yaw=pi / 2):                                   # 自动售票机两台
        for u in (-.42, .42):
            a.B(u - .36, u + .36, -.30, .30, 0, 1.62, "#E7E2D4", "glaze", b=.015)
            a.b(u - .30, u + .30, -.312, -.30, .92, 1.46, "#A62C25", "glaze", skip="k", j=0)
            a.b(u - .24, u + .10, -.318, -.312, 1.10, 1.40, "#BFD6DA", "lamp", skip="k", j=0)
            for i in range(6):
                a.b(u + .14 + .06 * (i % 2), u + .18 + .06 * (i % 2), -.322, -.312, 1.12 + .10 * (i // 2), 1.18 + .10 * (i // 2), "#F6E3A8", "glaze", skip="k", j=0)
            a.b(u - .22, u + .22, -.318, -.30, .50, .66, "#2A2B2D", "iron", skip="k")
            a.b(u - .28, u - .10, -.316, -.30, .72, .84, "#C9CCC9", "iron", skip="k")
            a.b(u + .06, u + .20, -.316, -.30, .74, .80, "#2A2B2D", "iron", skip="k")
            words(a, "きっぷ", (u, 1.535), .075, "#A62C25", y=-.304)
        a.B(-.62, .62, -.26, -.20, 1.70, 1.92, "#A62C25", "glaze", b=.01)
        for e in SIDES:
            tube(a, [(e * .5, -.23, 1.62), (e * .5, -.23, 1.71)], .012, "#5C6162", "iron", 5)
        words(a, "自動券売機", (0, 1.81), .13, "#F6F0DF", y=-.266)
        solid(a, coll, "ticket", (0, 0, .85), (1.6, .62, 1.7))
    # 售票间：木隔断、玻璃，朝大厅开一个窗口，里面坐着人
    bx, by = x0 + 2.75, y1 - 1.75                                                  # 隔断的外角
    c0, c1 = x0 + .95, x0 + 2.05                                                   # 窗口
    a.B(x0 + .2, bx, by, by + .10, zf, 1.02, "#A9835C", "wood", b=.012)
    a.B(bx - .10, bx, by + .08, y1 - .2, zf, 1.02, "#A9835C", "wood", b=.012)
    for k in range(6):                                                           # 隔断上的镶板
        a.b(x0 + .30 + .41 * k, x0 + .64 + .41 * k, by - .008, by, .28, .90, "#97734F", "wood", skip="k")
    for u0, u1, z0, z1 in ((x0 + .2, bx, 1.02, 1.09), (x0 + .2, bx, 2.10, 2.34), (x0 + .2, x0 + .26, 1.09, 2.10), (bx - .10, bx, 1.09, 2.34), (c0 - .05, c0, 1.09, 2.10), (c1, c1 + .05, 1.09, 2.10)):
        a.b(u0, u1, by - .015, by + .10, z0, z1, "#8E6C4A", "wood", skip="")
    for z0, z1 in ((1.02, 1.09), (2.10, 2.34)):
        a.b(bx - .10, bx + .015, by + .10, y1 - .2, z0, z1, "#8E6C4A", "wood", skip="")
    for V in ([(x0 + .26, by + .04, 1.09), (c0 - .05, by + .04, 1.09), (c0 - .05, by + .04, 2.10), (x0 + .26, by + .04, 2.10)], [(c1 + .05, by + .04, 1.09), (bx - .10, by + .04, 1.09), (bx - .10, by + .04, 2.10), (c1 + .05, by + .04, 2.10)],
              [(c0, by + .04, 1.42), (c1, by + .04, 1.42), (c1, by + .04, 2.10), (c0, by + .04, 2.10)], [(bx - .05, by + .10, 1.09), (bx - .05, y1 - .2, 1.09), (bx - .05, y1 - .2, 2.10), (bx - .05, by + .10, 2.10)]):
        a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(r), "glassy", "#FFFFFF", 0, occ=0)
    PG.bar(a, r, (c0 - .15, by - .10, 1.06), (c1 + .15, by - .10, 1.06), .34, .05, ["#B08A60"], "wood", bevel=.010)
    BT.tray(a, (c0 + c1) / 2 - .15, by - .14, 1.085)
    a.b(c1 - .24, c1 - .04, by - .20, by - .08, 1.085, 1.10, "#F6F1E4", "paper", skip="b", j=0)
    words(a, "きっぷうりば", ((x0 + .2 + bx) / 2, 2.22), .165, "#F6EFDC", y=by - .020)
    with a.at((0, by + .035, 0)):
        BT.blind(a, x0 + .28, c0 - .07, 1.09, 2.09, .05, .30)
    BT.rack(a, x0 + 2.42, .34, .56, .62, by - .010, 4, 2)                           # 隔断外挂的观光册
    solid(a, coll, "booth", ((x0 + bx) / 2, by + .03, 1.2), (bx - x0, .30, 2.4))
    solid(a, coll, "booth", (bx - .05, (by + y1) / 2, 1.2), (.16, y1 - by, 2.4))
    a.B(x0 + .3, bx - .3, y1 - .72, y1 - .24, .92, .97, "#B08E66", "wood", b=.01)      # 靠外窗的长桌
    for x in (x0 + .4, bx - .4):
        a.b(x - .03, x + .03, y1 - .68, y1 - .28, zf, .92, "#8A6A4C", "wood", skip="tb")
    BT.till(a, x0 + 1.05, y1 - .46, .97, pi)
    BT.papers(a, x0 + 1.75, y1 - .46, .97, 9, .30, .22, "#E9E4D6")
    BT.cups(a, x0 + 2.12, y1 - .42, .97, 1, tall=1)
    BT.person(a, x0 + 1.42, y1 - 1.12, zf, pi, "#2F4E7A", "#2E2622", 1.60)
    # 纪念品：南墙一长排矮架、东窗下一排，拐角一只高架；头上吊着牌子
    with a.at((0, yi, zf), yaw=pi):                                                # 局部 −Y 朝屋里（+y），局部 x = −s
        BT.shelf(a, 5.35, 6.72, -.36, 0, 0, .74, 2, 21)
        BT.souvenirs(a, 5.40, 6.68, -.18, .74, .30, 22)
        BT.shelf(a, 6.78, 8.15, -.36, 0, 0, .74, 2, 23)
        BT.souvenirs(a, 6.82, 8.10, -.18, .74, .30, 24)
        solid(a, coll, "shop", (6.75, -.18, .5), (2.86, .38, 1.0))
    with a.at((xe, 0, zf), yaw=-pi / 2):                                            # 东墙：局部 x = −y
        BT.shelf(a, 1.95, 3.52, -.34, 0, 0, .74, 2, 25)
        BT.souvenirs(a, 2.0, 3.48, -.17, .74, .30, 26)
        solid(a, coll, "shop", (2.74, -.17, .5), (1.60, .36, 1.0))
    with a.at((-6.55, -2.55, 0), yaw=0):                                            # 吊牌
        for e in SIDES:
            tube(a, [(e * .55, 0, 2.72), (e * .55, 0, zh - .06)], .008, "#5C6162", "iron", 4, False)
        a.B(-.72, .72, -.025, .025, 2.42, 2.74, "#8E6C4A", "wood", b=.01)
        for e in SIDES:
            with a.at((0, 0, 0), yaw=0 if e < 0 else pi):
                words(a, "おみやげ", (0, 2.58), .22, "#F6EFDC", y=-.030)
    # 排队栏：售票机前一道，上坡道的口子两侧
    BT.belts(a, coll, [(-7.80, 2.35), (-7.80, .95), (-7.80, -.45)], zf)
    for (p, q) in (((-6.1, -1.22), (-5.05, -1.22)), ((-6.1, 1.22), (-5.05, 1.22))):
        rail_(a, coll, [(*p, zf), (*q, zf)], .95, "#C9CCC9", step=1.05, bars=1, tag="queue")
    with a.at((-6.1, 1.22, zf), yaw=-pi / 2):                                       # 栏头上的“のりば”牌
        tube(a, [(0, 0, .95), (0, 0, 1.45)], .014, "#C9CCC9", "iron", 6)
        a.B(-.20, .20, -.014, .014, 1.40, 1.72, "#C2352B", "glaze", b=.008)
        for e in SIDES:
            with a.at((0, 0, 0), yaw=0 if e < 0 else pi):
                words(a, "のりば", (0, 1.61), .105, "#F6F0DF", y=-.018)
                poly(a, [(-.05, 1.51), (.05, 1.51), (0, 1.44)], "#F6F0DF", -.018)
    BT.plant(a, -5.16, 3.98, zf, 1.25)
    BT.plant(a, x0 + .50, .12, zf, .95, .14, "#B5653F")
    BT.plant(a, -5.2, -1.62, zf, .85, .13)
    BT.extinguisher(a, -7.72, y1 - .32, zf, pi)
    BT.turned(a, [(.13, 0), (.14, .02), (.15, .52), (.145, .54), (.12, .50)], -9.95, -.05, zf, "#7F9A9E", "iron", 12)      # 伞桶
    for k, c in enumerate(("#C2352B", "#2F4E7A", "#F1EDE2")):
        t = k * 2.1
        tube(a, [(-9.95 + .05 * cos(t), -.05 + .05 * sin(t), zf + .06), (-9.95 + .10 * cos(t), -.05 + .10 * sin(t), zf + .78)], .022, c, "cloth", 6)
        tube(a, [(-9.95 + .10 * cos(t), -.05 + .10 * sin(t), zf + .78), (-9.95 + .12 * cos(t), -.05 + .12 * sin(t), zf + .90)], .010, "#6B5442", "wood", 5)
    for x, y in ((-9.0, .2), (-6.6, .2)):
        tube_lamp(a, coll, (x, y, zh - .16), 1.2, 0, 6.5)
    for x, y in ((-7.8, -2.8), (-7.8, 2.8)):
        a.b(x - .6, x + .6, y - .05, y + .05, zh - .19, zh - .12, "#FFF8E4", "lamp", j=0)
    for x in (-9.2, -7.0):                                                         # 吊旗：一串小三角旗横过大厅
        BT.bunting(a, (x, yi + .02, zh - .30), (x, ye - 1.7 if x < -8 else ye - .02, zh - .30), 14, .28)
    with a.at((xe, 0, 0), yaw=-pi / 2):                                            # 朝站台的口子上方：圆钟、站台牌
        BT.clock(a, 0, 3.02, .215, -.004)
        a.B(-1.95, -1.15, -.022, 0, 2.58, 2.86, "#C2352B", "glaze", b=.008)
        words(a, "のりば", (-1.55, 2.72), .15, "#F6F0DF", y=-.026)


def low_yard(a, pv, coll):
    """站前：铺地、看板、贩卖机、花坛、垃圾箱、站名牌（索道坐标，+y 朝游客）。"""
    r = a.rng
    paving(pv, -11.0, 7.6, 4.72, 9.4, .05, (.62, .62))
    paving(pv, -8.2, -4.9, 4.60, 4.74, .10, (.62, .14), th=.12)
    # 兔子和狸猫的大看板
    with a.at((1.6, 5.35, .05), yaw=pi):
        for u in (-1.75, 1.75):
            a.B(u - .07, u + .07, -.02, .12, -.1, 2.55, "#7A5C44", "wood", b=.012)
        a.B(-1.72, 1.72, .0, .06, .42, 2.42, "#8E6C4A", "wood", b=.012)
        q = hills(a, -1.66, 1.66, .48, 2.36, -.004)
        rabbit(a, -.92, .56, 1.12, q)
        tanuki(a, .92, .56, 1.20, q)
        words(a, "カチカチ山", (0, 2.18), .27, "#A62C25", y=q - .045)
        words(a, "むかしばなしの里", (0, 1.90), .115, "#3A332E", y=q - .045)
        metal_roof(a, [(-2.0, -.36, 2.50), (2.0, -.36, 2.50), (2.0, .08, 2.76), (-2.0, .08, 2.76)], rib=.34, th=.05)
        metal_roof(a, [(2.0, .52, 2.50), (-2.0, .52, 2.50), (-2.0, .08, 2.76), (2.0, .08, 2.76)], rib=.34, th=.05)
        solid(a, coll, "panel", (0, .05, 1.3), (3.7, .20, 2.6))
    vending(a, coll, 5.35, 5.0, pi, "#C23A2B", .05)
    vending(a, coll, 6.45, 5.0, pi, "#EDE8DA", .05)
    bins(a, coll, 4.05, 5.05, pi, .05)
    bench_(a, coll, -2.6, 5.15, .05, pi, 1.7)
    # 竖着的站名灯箱
    with a.at((-10.6, 7.6, 0), yaw=pi - .35):
        a.B(-.42, .42, -.13, .13, .04, .30, "#8E8A80", "step", b=.02)
        a.B(-.36, .36, -.10, .10, .30, 2.62, RED, "cab", b=.015)
        for s in (0, pi):
            with a.at(yaw=s):
                a.b(-.31, .31, -.108, -.10, .40, 2.54, "#FFF6E4", "lamp", skip="k", j=0)
                words(a, "天上山公園", (0, 1.72), .29, "#B3271F", y=-.112, vert=True)
                words(a, "ロープウェイのりば", (0, .58), .058, "#3A332E", y=-.112)
        solid(a, coll, "sign", (0, 0, 1.3), (.76, .28, 2.7))
        mark(a, coll, "lantern", (0, -.8, 1.6), 0, reach=5.0)
    # 时刻、注意事项的立牌
    with a.at((-3.95, 6.9, .05), yaw=pi + .25):
        tube(a, [(-.30, .10, 0), (-.30, 0, 1.25)], .018, "#6B5442", "wood", 6)
        tube(a, [(.30, .10, 0), (.30, 0, 1.25)], .018, "#6B5442", "wood", 6)
        poster(a, 0, .92, .66, .62, 4, -.01)
        solid(a, coll, "stand", (0, .05, .6), (.7, .25, 1.3))
    for x in (-9.6, -.4, 3.6):                                                    # 花箱
        a.B(x - .55, x + .55, 8.75, 9.15, .05, .48, "#9C7A56", "wood", b=.015)
        a.b(x - .50, x + .50, 8.80, 9.10, .44, .455, "#5A4632", "step", skip="b")
        solid(a, coll, "box", (x, 8.95, .3), (1.1, .42, .6))
    for x in (-7.0, 1.8, 6.9):                                                    # 路灯：矮柱、乳白灯罩
        tube(a, [(x, 9.15, 0), (x, 9.15, 2.7)], .045, "#35383A", "iron", 9)
        a.put(K.lathe([(.10, 0), (.10, .10), (.05, .14)], 10).move(x, 9.15, 0), "iron", "#35383A", .02)
        a.put(K.lathe([(.05, 0), (.15, .06), (.17, .20), (.13, .32), (.002, .37)], 12).move(x, 9.15, 2.70), "lamp", "#FFF3D2", 0, smooth=True)
        solid(a, coll, "lamp", (x, 9.15, 1.5), (.14, .14, 3.0))
        mark(a, coll, "lantern", (x, 9.15, 2.85), 0, reach=7.0)
    with a.at((-9.15, 5.02, .05), yaw=pi):                                        # 邮筒
        a.put(K.lathe([(.21, 0), (.21, .10), (.185, .12), (.185, 1.08), (.225, 1.10), (.225, 1.16), (.16, 1.25), (.002, 1.30)], 16), "cab", "#C2352B", .02, smooth=True)
        a.b(-.11, .11, -.20, -.17, .86, .92, "#2A2B2D", "iron", skip="k")
        a.b(-.12, .12, -.195, -.17, .55, .78, "#F1EDE2", "glaze", skip="k", j=0)
        words(a, "郵便", (0, .665), .085, "#A62C25", y=-.199)
        solid(a, coll, "post", (0, 0, .65), (.46, .46, 1.3))
    for x, y in ((-10.72, 4.72), (-4.9, 4.72)):                                    # 落水管
        tube(a, [(x + .12, 5.3, 3.16), (x + .12, 4.9, 3.0), (x + .12, 4.72, 2.8), (x + .12, 4.72, .12)], .035, "#D9D2C2", "iron", 7)
        for z in (.8, 2.1):
            a.b(x + .06, x + .18, 4.60, 4.77, z - .02, z + .02, "#B9B2A3", "iron")
    for i, (x, t, c) in enumerate(((-4.5, "ロープウェイ", "#C8402F"), (7.2, "絶景富士山", "#2F6E9E"))):      # 幡旗
        a.put(K.lathe([(.16, -.03), (.155, .03), (.05, .06), (.03, .16)], 10).move(x, 8.9, .06), "step", "#8E8A80", .03, smooth=True)
        with a.at((x, 8.9, .05), yaw=pi + .2 - .4 * i):
            tube(a, [(0, 0, .02), (0, 0, 2.5)], .013, "#D9D6CC", "iron", 6)
            tube(a, [(-.02, 0, 2.42), (.50, 0, 2.42)], .009, "#D9D6CC", "iron", 5)
            p = K.sheet(lambda u, v: np.stack([.02 + .46 * u, .03 * np.sin(u * 5 + v * 4 + i) * u, 2.41 - 1.75 * v], 1), 3, 7, .46, 1.75, flip=True)
            a.put(p, "cloth", c, .02, smooth=True, occ=.2)
            for k, ch in enumerate(t):
                words(a, ch, (.25, 2.41 - 1.75 * (k + .5) / len(t)), min(.24, 1.5 / len(t)), "#FBF3E0", "tone", y=-.045)
    # 井盖
    pv.put(K.lathe([(.34, -.02), (.34, .010), (.30, .012), (.002, .008)], 18).move(-1.0, 7.9, .052), "iron", "#6B675F", .03)
    for k in range(6):                                                           # 站房墙脚的雨水沟盖
        for j in range(4):
            pv.put(T.box(-10.4 + .95 * k + .22 * j, -10.4 + .95 * k + .22 * j + .19, 4.70 + .16, 4.70 + .42, .045, .062, "b", .2, r), "iron", "#77726A", .03) if -10.4 + .95 * k < -8.4 or -10.4 + .95 * k > -5.0 else None


def low_plants(a, coll):
    """朝富士山那一侧的小园子，和花箱里的花。场地坐标。"""
    r = a.rng
    c, s = cos(yaw_in(LOW)), sin(yaw_in(LOW))
    to = lambda x, y: (x * c - y * s, x * s + y * c)
    for x in (-9.6, -.4, 3.6):
        for k in range(9):
            u, v = to(x - .44 + .11 * k, 8.95 + .05 * (-1) ** k)
            W.reeds(a, u, v, .44, 5, .26, .05, pal=("#6B9A45", "#7FA64A", "#5C8A3C"), w=.03, flower=["#E9596A", "#F6D65C", "#F1EDE2"][k % 3])
    shrubs(a, [(*to(x, y), rx, ry, h, 0) for x, y, rx, ry, h in ((-9.8, -5.2, .7, .55, .62), (-8.2, -5.25, .8, .55, .7), (-6.4, -5.2, .7, .5, .6), (-2.6, -5.15, .8, .5, .6), (.6, -5.2, .7, .5, .55), (4.4, -5.2, .8, .55, .65), (7.4, 3.0, .5, .7, .6), (-11.2, 2.4, .5, .8, .7), (-11.2, -1.8, .5, .9, .7))])
    t = Asm("TMP", 1814)
    for x, y, k, h in ((-9.0, -10.6, "oak", 7.5), (-3.4, -12.4, "sakura", 6.0), (3.6, -11.6, "oak", 7.0)):
        u, v = to(x, y)
        W.tree(t, coll, k, u, v, 0.0, h)
    W.bench(a, coll, *to(-6.4, -8.6), 0.0, yaw_in(LOW) - pi + pi, 1.7)
    BA.tufts(a, [(*to(r.uniform(-11, 7), r.uniform(-13, -5.6)), 0.0, r.uniform(.8, 1.5)) for _ in range(46)], .20, ("#5F8E38", "#78A446", "#93B858"), 6)
    for x, y, w, kw in ((-6.8, 6.4, 0, dict(pose="walk")), (-7.6, 6.7, .3, {}), (-9.2, 5.5, pi, {}), (1.2, 6.9, pi, dict(pose="photo")), (2.0, 7.1, pi - .3, dict(pose="photo")), (5.6, 6.2, pi, {}), (-8.6, .6, 1.2, {}), (-8.4, 1.6, -1.6, {})):
        u, v = to(x, y)
        mark(t, coll, "folk", (u, v, .12 if y < 4 else .05), w + yaw_in(LOW), **kw)


# ============================================================================ 山顶站
SX = lambda s: s - RUN                                                          # 索道坐标 s → 以山顶站中心为原点
TR = (SX(80.4), SX(95.2), 4.4)                                                   # 站房 x0 x1 半宽
DECKZ = 6.95                                                                     # 屋顶展望台


def mural(a, u0, u1, z0, z1):
    """山顶站朝广场那面墙上的大壁画：富士山、湖、缆车、兔子和狸猫。直接画在墙上，边上留一圈剥旧的白。"""
    y = -.004
    y = hills(a, u0, u1, z0, z1, y)
    W_, H = u1 - u0, z1 - z0
    for i, (x, z, q) in enumerate(((.13, .88, .30), (.22, .80, .22), (.80, .90, .34), (.90, .80, .24), (.66, .93, .18))):      # 云
        for k in range(4):
            disc(a, (u0 + W_ * x + (k - 1.5) * q * .8, z0 + H * z + .05 * (k % 2)), q * (.62 + .2 * (k in (1, 2))), q * .36, "#F8FAF8", y - .0006 * k, 12)
    r = np.random.default_rng(5)
    for i in range(24):                                                          # 草地上的花
        x, z = u0 + W_ * r.uniform(.02, .98), z0 + H * r.uniform(.02, .15)
        disc(a, (x, z), .045, .045, ["#E9596A", "#F6D65C", "#F6F1E4", "#E48A3C"][i % 4], y - .003, 7)
        disc(a, (x, z), .016, .016, "#C98B45", y - .005, 5)
    for i in range(9):                                                           # 近处的一排树
        x = u0 + W_ * (.36 + .045 * i)
        poly(a, [(x - .13, z0 + H * .20), (x + .13, z0 + H * .20), (x, z0 + H * (.33 + .03 * (i % 3)))], ["#4F7F3C", "#5E8F48"][i % 2], y - .002)
    x = lambda t: u0 + W_ * t
    zz = lambda t: z0 + H * t
    poly(a, [(x(.60), zz(.30)), (x(.97), zz(.735)), (x(.97), zz(.745)), (x(.60), zz(.31))], "#3A332E", y - .002)                 # 索道和红车厢
    cx, cz = x(.80), zz(.40)
    poly(a, [(cx - .30, cz - .17), (cx + .30, cz - .17), (cx + .30, cz + .17), (cx - .30, cz + .17)], RED, y - .004)
    for k in (-1, 0, 1):
        poly(a, [(cx + k * .19 - .075, cz), (cx + k * .19 + .075, cz), (cx + k * .19 + .075, cz + .12), (cx + k * .19 - .075, cz + .12)], "#EAF2F2", y - .006)
    poly(a, [(cx - .02, cz + .17), (cx + .02, cz + .17), (cx + .02, zz(.535)), (cx - .02, zz(.535))], "#3A332E", y - .004)
    rabbit(a, x(.12), zz(.06), 1.25, y - .008)
    tanuki(a, x(.265), zz(.05), 1.18, y - .008)
    words(a, "カチカチ山", (x(.52), zz(.90)), .42, "#B3271F", y=y - .008)
    for p, q, v0, v1 in ((u0, u1, z0 - .05, z0), (u0, u1, z1, z1 + .05), (u0 - .05, u0, z0 - .05, z1 + .05), (u1, u1 + .05, z0 - .05, z1 + .05)):
        a.b(p, q, -.022, .0, v0, v1, "#8E6C4A", "wood", skip="k")


def shop_window(a, coll, u0, u1, v0, v1):
    """小卖店朝广场的外卖窗口：木框、台板、暖帘、条纹布棚、招牌、灯笼、窗台上的货。局部 −Y 朝外。"""
    r = a.rng
    for p, q, z0, z1 in ((u0 - .06, u1 + .06, v0 - .08, v0), (u0 - .06, u1 + .06, v1, v1 + .08), (u0 - .06, u0, v0, v1), (u1, u1 + .06, v0, v1)):
        a.b(p, q, -.05, .20, z0, z1, "#7A5C44", "wood")
    PG.bar(a, r, (u0 - .14, -.20, v0 - .01), (u1 + .14, -.20, v0 - .01), .48, .05, ["#B08A60"], "wood", bevel=.012)
    for u in np.linspace(u0 + .2, u1 - .2, 3):
        PG.bar(a, r, (u, -.02, v0 - .40), (u, -.38, v0 - .06), .05, .06, ["#8A6A4C"], "wood", lite=True)
    W.noren(a, u0, u1, -.06, v1 + .02, 5, .36, "#A8322A", None)
    # 布棚：一条红一条白，往外挑，前沿波浪边
    n = 9
    for j in range(n):
        e0, e1 = u0 - .25 + (u1 - u0 + .5) * j / n, u0 - .25 + (u1 - u0 + .5) * (j + 1) / n
        c = RED if j % 2 == 0 else "#F1EADA"
        V = [(e0, -.02, v1 + .62), (e1, -.02, v1 + .62), (e1, -1.05, v1 + .20), (e0, -1.05, v1 + .20)]
        a.put(K.Piece(V, [(3, 2, 1, 0)]).box_uv(r), "cloth", c, .02, occ=.2)
        P = [(e0, -1.05, v1 + .20), (e1, -1.05, v1 + .20)] + [(e0 + (e1 - e0) * t, -1.06, v1 + .07 - .07 * math.sin(pi * t)) for t in np.linspace(1, 0, 6)]
        a.put(K.Piece(P, [tuple(range(7, -1, -1))]).box_uv(r), "cloth", c, .02, sway=np.array([0, 0] + [.01] * 6), occ=.2)
    for u in (u0 - .22, u1 + .22):
        tube(a, [(u, -.02, v1 + .02), (u, -1.02, v1 + .19)], .014, "#5C6162", "iron", 5)
    a.B(u0 + .1, u1 - .1, -.10, -.03, v1 + .64, v1 + 1.02, "#7A5C44", "wood", b=.012)
    words(a, "売店 うさぎ屋", ((u0 + u1) / 2, v1 + .83), .26, "#F6EFDC", y=-.108)
    for u, c in ((u0 - .38, "#C8402F"), (u1 + .32, "#F3E6C8")):
        W.paperlamp(a, coll, u, -.52, v1 - .28, .14, .36, c, None, lit=5.0)
        tube(a, [(u, -.02, v1 - .04), (u, -.52, v1 - .02)], .010, "#5C6162", "iron", 5)
    # 台面上的货
    BT.souvenirs(a, u0 + .06, u0 + .95, -.20, v0 + .02, .28, 41)
    BT.cooler(a, u0 + 1.32, -.21, v0 + .02, 0, "#4E86A6", .46, .32, .16, True)
    BT.tray(a, u0 + 1.78, -.28, v0 + .02)
    for k in range(3):                                                           # 冰淇淋模型
        x = u1 - .52 + .17 * k
        BT.turned(a, [(.008, 0), (.045, .14), (.050, .15), (.002, .15)], x, -.24, v0 + .04, "#D9A869", "wood", 9)
        for j, q in enumerate((.052, .040, .024)):
            a.put(ball(q, 9, 5, .7).move(x, -.24, v0 + .20 + .042 * j), "glaze", ["#F6F1E4", "#B8CF8C", "#E9A9B4"][k], .02, smooth=True)
    for i, (t, q_) in enumerate((("ソフト", "350"), ("みたらし", "300"), ("ラムネ", "200"), ("お守り鈴", "500"))):
        a.b(u0 - .66, u0 - .10, -.014, 0, v1 - .55 - .24 * i, v1 - .35 - .24 * i, ["#E9D9B4", "#EFE2C2"][i % 2], "wood", skip="k")
        words(a, t, (u0 - .47, v1 - .45 - .24 * i), .078, "#2E2622", y=-.018)
        words(a, q_, (u0 - .19, v1 - .45 - .24 * i), .062, "#B3271F", y=-.018, gap=.8)
    solid(a, coll, "sill", ((u0 + u1) / 2, -.20, v0 / 2), (u1 - u0 + .28, .50, v0))


def shop_in(a, coll, xp, x1, y0, y1, z):
    """山顶站一楼的小卖店：后墙木隔断、三面货架、冷柜、冰淇淋柜、朝外窗口里坐着店员；门厅那一侧敞着。xp 后墙，y0 外墙里皮，y1 台阶边。"""
    r = a.rng
    a.b(xp - .06, xp + .02, y0, y1, 0, 2.70, "#A9835C", "wood", skip="b")              # 后墙：竖板、压顶
    for k in range(int((y1 - y0) / .28)):
        a.b(xp + .02, xp + .026, y0 + .14 + .28 * k - .006, y0 + .14 + .28 * k + .006, z, 2.70, "#86684A", "wood", skip="b", j=0)
        a.b(xp - .066, xp - .06, y0 + .14 + .28 * k - .006, y0 + .14 + .28 * k + .006, .04, 2.70, "#86684A", "wood", skip="b", j=0)
    a.b(xp - .09, xp + .05, y0, y1, 2.70, 2.80, "#7A5C44", "wood")
    solid(a, coll, "shopwall", (xp - .02, (y0 + y1) / 2, 1.4), (.12, y1 - y0, 2.8))
    with a.at((xp + .03, 0, z), yaw=pi / 2):                                        # 后墙货架：局部 x = y，−Y 朝 +x
        BT.shelf(a, y0 + .10, y0 + 1.62, -.36, 0, 0, 2.02, 5, 31, lit=True)
        BT.shelf(a, y0 + 1.66, y1 - .06, -.36, 0, 0, 2.02, 5, 32, lit=True)
        solid(a, coll, "shelf", ((y0 + y1) / 2, -.18, 1.0), (y1 - y0 - .1, .38, 2.0))
    # 靠台阶一侧：饮料冷柜、冰淇淋柜，背后一道木隔板挡着柜子背面
    a.b(xp, xp + 2.46, y1 - .015, y1 + .012, z, 2.02, "#A9835C", "wood", skip="b")
    a.b(xp - .02, xp + 2.49, y1 - .03, y1 + .025, 2.02, 2.07, "#7A5C44", "wood", skip="")
    for k in range(8):
        a.b(xp + .16 + .30 * k, xp + .172 + .30 * k, y1 + .012, y1 + .016, z, 2.02, "#86684A", "wood", skip="kb", j=0)
    with a.at((0, y1 - .02, z), yaw=0):                                             # 局部 −Y 朝店里
        BT.fridge(a, xp + .84, -.34, 0, 0, .78, 1.90)
        BT.icebox(a, xp + 1.86, -.34, 0, 0)
        solid(a, coll, "fridge", (xp + .84, -.33, .95), (.82, .66, 1.9))
        solid(a, coll, "icebox", (xp + 1.86, -.34, .45), (1.10, .66, .9))
    # 外卖窗口里的操作台和店员
    a.B(xp + .62, xp + 3.20, y0 + .02, y0 + .50, z + .84, z + .89, "#B08E66", "wood", b=.01)
    for x in (xp + .70, xp + 1.90, xp + 3.12):
        a.b(x - .03, x + .03, y0 + .06, y0 + .46, z, z + .84, "#8A6A4C", "wood", skip="tb")
    a.b(xp + .66, xp + 3.16, y0 + .06, y0 + .46, z + .34, z + .37, "#97795A", "wood")
    for k, t in enumerate(("紙袋", None, "カップ")):
        BT.carton(a, xp + 1.0 + .82 * k, y0 + .26, z + .37, pi, .44, .32, .28, t)
    solid(a, coll, "bench", (xp + 1.91, y0 + .26, .5), (2.6, .50, 1.0))
    BT.till(a, xp + 1.02, y0 + .26, z + .89, pi)
    BT.cups(a, xp + 2.72, y0 + .30, z + .89, 3)
    BT.steamer(a, xp + 2.30, y0 + .28, z + .89, .14, 2)
    BT.bags(a, xp + 1.42, y0 + .36, z + .89, 5, yaw=pi)
    BT.person(a, xp + 1.72, y0 + .84, z, 0, "#B5543C", "#3A2A24", 1.56, "#F1EADA")
    # 靠门那面墙的窗下：矮架；头上一盏盏小吊灯、吊牌
    with a.at((x1, 0, z), yaw=-pi / 2):                                             # 局部 x = −y，−Y 朝 −x
        BT.shelf(a, -y0 - 1.70, -y0 - .30, -.32, 0, 0, .80, 2, 33)
        BT.souvenirs(a, -y0 - 1.66, -y0 - .34, -.16, .80, .26, 34)
        solid(a, coll, "shelf", (-y0 - 1.0, -.16, .5), (1.42, .34, 1.0))
    for x, y in ((xp + 1.3, y0 + 1.7), (xp + 2.9, y0 + 1.7), (xp + 1.9, y0 + .70)):
        tube(a, [(x, y, 2.62), (x, y, 3.30)], .005, "#2E2C2A", "iron", 4, False)
        BT.turned(a, [(.16, 2.44), (.13, 2.52), (.04, 2.60), (.03, 2.64)], x, y, 0, "#3E6A58", "glaze", 14)
        a.put(K.lathe([(.002, 2.39), (.05, 2.41), (.055, 2.46), (.03, 2.52)], 9).move(x, y, 0), "lamp", "#FFF3D2", 0, smooth=True)
    for y in (y0 + .70, y0 + 1.7):
        PG.bar(a, r, (xp, y, 3.32), (x1, y, 3.32), .08, .10, ["#8E6C4A"], "wood", bevel=.008)
    with a.at((x1 - .95, (y0 + y1) / 2 + .55, 0), yaw=pi / 2):
        for e in SIDES:
            tube(a, [(e * .52, 0, 2.62), (e * .52, 0, 3.32)], .006, "#5C6162", "iron", 4, False)
        a.B(-.70, .70, -.025, .025, 2.34, 2.64, "#8E6C4A", "wood", b=.01)
        for e in SIDES:
            with a.at((0, 0, 0), yaw=0 if e < 0 else pi):
                words(a, "売店 おみやげ", (0, 2.49), .17, "#F6EFDC", y=-.030)
    mark(a, coll, "window", (xp + 2.0, y0 + 1.5, 2.3), 0, reach=4.6)


def photoframe(a, coll, x, y, z):
    """合影框：立在栏杆前的大木框，站进去背后就是富士山。四角一圈小花、字牌、踩的脚印。"""
    r = a.rng
    with a.at((x, y, z)):
        w, h0, h1 = .98, .42, 2.12
        for p, q in (((-w, 0, h0), (w, 0, h0)), ((-w, 0, h1), (w, 0, h1))):
            PG.bar(a, r, p, q, .07, .16, [RED], "cab", bevel=.015)
        for s in SIDES:
            PG.bar(a, r, (s * w, 0, 0), (s * w, 0, h1 + .08), .07, .16, [RED], "cab", up=(1, 0, 0), bevel=.015)
            PG.bar(a, r, (s * w, -.36, .03), (s * w, .36, .03), .10, .06, ["#8E6C4A"], "wood", bevel=.01)
            solid(a, coll, "frame", (s * w, 0, 1.05), (.18, .50, 2.1))
        for e in SIDES:                                                          # 两面都有字
            with a.at((0, 0, 0), yaw=0 if e < 0 else pi):
                a.B(-.80, .80, -.062, -.036, h1 + .06, h1 + .40, "#F6F1E4", "glaze", b=.01)
                words(a, "天上山", (-.36, h1 + .23), .20, "#B3271F", y=-.068)
                words(a, "1,075m", (.38, h1 + .23), .20, "#B3271F", y=-.068, gap=.62)
                words(a, "富士山と一緒に", (0, h0), .10, "#F6F0DF", y=-.040)
                for cx in SIDES:
                    for cz in (h0 + .02, h1 - .02):
                        for k in range(5):
                            t = k * 2.4
                            c_ = (cx * (w - .02) + .085 * math.sqrt(k) * cos(t), cz + .085 * math.sqrt(k) * sin(t))
                            for j in range(5):
                                disc(a, (c_[0] + .026 * cos(j * TAU / 5), c_[1] + .026 * sin(j * TAU / 5)), .022, .022, ["#E9596A", "#F6D65C", "#F1EDE2", "#8E7FC8"][k % 4], -.044 - .001 * k, 6)
        for u in (-.28, .28):
            for e in SIDES:
                disc_ = [(u + e * .06 + .038 * cos(t), .62 + .10 * sin(t), .006) for t in np.arange(12) * TAU / 12]
                a.put(K.Piece(disc_, [tuple(range(12))]).box_uv(), "glaze", "#E3B437", 0, occ=0)


def rope_top(coll):
    a, pv = Asm("TOP_station", 1821), Asm("TOP_floor", 1822)
    r = pv.rng = a.rng
    x0, x1, hw = TR
    zp, zc = 1.50, DECKZ - .30
    with a.at((0, 0, 0), yaw=yaw_in(TOP)), pv.at((0, 0, 0), yaw=yaw_in(TOP)):
        L = x1 - x0
        # ---- 墙：两侧大窗，背面开门，朝山谷整面敞开
        side = [(u0, u1, v0, v1) for v0, v1 in ((1.5, 3.3), (4.3, 5.6)) for u0, u1 in ((.9, 3.5), (4.3, 6.9), (7.7, 10.3), (11.4, 13.4))]
        for p, q in (((x0, -hw), (x1, -hw)), ((x1, hw), (x0, hw))):
            front = p[1] < 0                                                      # −y 一侧朝着广场和观景台：前两扇窗的位置画壁画，最靠门的那扇是小卖店的外卖窗口
            hs = [(11.2, 13.7, 1.02, 2.45)] + side[2:3] + side[4:] if front else [(L - h[1], L - h[0], h[2], h[3]) for h in side]
            wall(a, coll, p, q, 0, zc, hs, tag="top", base="#8E8A80")
            for i, h in enumerate(hs):
                if front and i == 0:
                    continue
                up_ = h[2] > 4
                q_ = [("blind", "#EFE6CF", .30), ("curtain", "#C8806A", .66), ("blind", "#E6D3A8", .52), ("slat", "#E9E2D0", .40), ("curtain", "#7F9A8E", .66), ("blind", "#EFE6CF", .18)][(i * 2 + front) % 6]
                frame_(a, p, q, 0, h, 3 if h[1] - h[0] > 2.2 else 2, dress=q_, sill=0 if up_ or q_[0] == "slat" else 3, box=front and up_)
            with a.at((p[0], p[1], 0), yaw=0 if p[1] < 0 else pi):                  # 红腰线、壁柱
                a.b(-.03, L + .03, -.05, .0, 3.62, 3.86, RED, "cab", skip="k")
                for u in (.35, L - .35):                                           # 雨落管，两头各一根
                    BT.downpipe(a, u, .0, zc, -.02)
                if p[1] < 0:
                    mural(a, .32, 7.10, .62, 3.42)
                    shop_window(a, coll, 11.2, 13.7, 1.02, 2.45)
                for P in ([(3.72, 5.98), (3.86, 5.72), (3.80, 5.50), (3.95, 5.24)], [(10.95, 4.22), (11.12, 4.05), (11.08, 3.90)]) if p[1] < 0 else ([(1.0, 5.9), (1.16, 5.66), (1.10, 5.42)], [(7.2, 1.30), (7.36, 1.08), (7.31, .82), (7.46, .60)]):
                    BT.crack(a, P)                                                # 零星几道细裂
                for u in (.0, 7.3, 10.85, L) if p[1] < 0 else (.0, 3.9, 7.3, 10.85, L):
                    a.b(max(u - .14, -.02), min(u + .14, L + .02), -.07, .0, .22, 3.62, "#E7E1D3", "white", skip="kt")
                    a.b(max(u - .14, -.02), min(u + .14, L + .02), -.07, .0, 3.86, zc, "#E7E1D3", "white", skip="kb")
        back = [(1.1, 2.6, 1.0, 2.5), (hw - .95, hw + .95, .10, 2.55, "door"), (6.2, 7.7, 1.0, 2.5), (1.1, 2.6, 4.4, 5.6), (hw - .75, hw + .75, 4.4, 5.6), (6.2, 7.7, 4.4, 5.6)]
        wall(a, coll, (x1, -hw), (x1, hw), 0, zc, back, tag="top")
        for h, q_ in zip([h for h in back if len(h) < 5], (("half", None, 0), ("curtain", "#C8806A", .60), ("blind", "#EFE6CF", .42), ("slat", "#E9E2D0", .35), ("blind", "#E6D3A8", .25))):
            frame_(a, (x1, -hw), (x1, hw), 0, h, 2, dress=None if q_[1] is None else q_, sill=0 if h[2] > 4 else 4, box=h[2] < 4 and q_[1] is not None)
        with a.at((x1, 0, 0), yaw=pi / 2):                                          # 背面的门：红框、雨棚、站名
            a.b(-hw - .03, hw + .03, -.05, 0, 3.62, 3.86, RED, "cab", skip="k")
            metal_roof(a, [(-1.7, -1.5, 2.78), (1.7, -1.5, 2.78), (1.7, 0, 3.14), (-1.7, 0, 3.14)], rib=.36, th=.07)
            for s in SIDES:
                PG.bar(a, r, (s * 1.55, -.02, 2.24), (s * 1.55, -1.3, 2.78), .07, .07, [REDD], "cab", lite=True)
                a.b(s * .985 - .035, s * .985 + .035, -.03, .20, .10, 2.58, REDD, "cab", skip="b")
            a.b(-1.02, 1.02, -.03, .20, 2.55, 2.63, REDD, "cab")
            a.B(-2.35, 2.35, -.16, -.10, 3.36, 4.22, "#F6F1E4", "signlit", b=.015)                  # 站名招牌：白板红框、灯槽、托架
            for p, q, z0, z1 in ((-2.40, 2.40, 4.20, 4.28), (-2.40, 2.40, 3.30, 3.38), (-2.40, -2.32, 3.34, 4.24), (2.32, 2.40, 3.34, 4.24)):
                a.b(p, q, -.20, -.08, z0, z1, RED, "cab")
            for u in (-1.8, 0, 1.8):
                a.b(u - .03, u + .03, -.10, 0, 3.44, 3.52, "#5C6162", "iron")
                a.b(u - .03, u + .03, -.10, 0, 4.06, 4.14, "#5C6162", "iron")
            words(a, "天上山ロープウェイ", (0, 3.88), .43, "#B3271F", y=-.168)
            words(a, "山 頂 駅", (-.95, 3.51), .19, "#3A332E", y=-.168)
            words(a, "標高", (.42, 3.51), .18, "#2F4E7A", y=-.168)
            words(a, "1,075m", (1.05, 3.51), .20, "#2F4E7A", y=-.168, gap=.62)
            a.b(-2.2, 2.2, -.34, -.27, 4.32, 4.36, "#FFF6DC", "lamp", j=0)
            for u in (-2.0, 0, 2.0):
                tube(a, [(u, -.10, 4.25), (u, -.30, 4.36)], .012, "#5C6162", "iron", 5)
            for u, t, c in ((-3.98, "売店", "#C2352B"), (3.98, "展望台", "#2F4E7A")):                  # 两边伸出来的竖招牌，两面有字
                a.B(u - .045, u + .045, -.72, -.14, 2.62, 3.50, c, "glaze", b=.012)
                for z in (2.80, 3.34):
                    a.b(u - .012, u + .012, -.14, 0, z - .012, z + .012, "#5C6162", "iron")
                for e in SIDES:
                    with a.at((u, -.43, 0), yaw=e * pi / 2):
                        words(a, t, (0, 3.06), .25 if len(t) > 2 else .34, "#F6F0DF", y=-.050, vert=True)
            BT.bunting(a, (-hw + .1, -.10, 3.24), (-1.72, -1.46, 2.80), 11, .22)
            BT.bunting(a, (1.72, -1.46, 2.80), (hw - .1, -.10, 3.24), 11, .22)
            for u in (-hw + .22, hw - .22):
                BT.downpipe(a, u, .0, zc, -.02)
            BT.crack(a, [(-3.45, 5.95), (-3.30, 5.70), (-3.38, 5.52)])
            for u, c, t in ((-2.9, "#C2352B", "アイス"), (2.9, "#2F6E9E", "絶景")):                    # 门两边的幡旗
                BT.nobori(a, u - .24, -1.75, .05, 0, t, c, h=2.1, w=.42, seed=int(u * 3))
                solid(a, coll, "nobori", (u - .24, -1.75, .6), (.36, .30, 1.2))
            mark(a, coll, "lantern", (0, -.9, 2.45), 0, reach=6.5)
            a.b(-.5, .5, -.9, -.6, 2.68, 2.72, "#FFF6DC", "lamp", skip="t", j=0)
        # 朝山谷的口：两边短墙、下面矮墙、上面一道梁
        for s in SIDES:
            a.B(x0 - .02, x0 + .22, s * 3.95 - .45, s * 3.95 + .45, 0, zc, WHITE, "white", b=.015)
            solid(a, coll, "jamb", (x0 + .1, s * 3.95, 3), (.24, .92, 6))
            a.b(x0 - .03, x0 + .0, s * 3.95 - .47, s * 3.95 + .47, 3.62, 3.86, RED, "cab", skip="")
        a.B(x0 - .06, x0 + .24, -hw, hw, zc - .02, zc + .02, WHITE, "white", b=.004)
        a.B(x0 + .02, x0 + .20, -.95, .95, 0, 1.05, "#BDB6A8", "step", b=.02)
        # ---- 屋顶平台：板、红檐、白栏杆
        ex = .55
        a.B(x0 - ex, x1 + ex, -hw - ex, hw + ex, zc, DECKZ - .055, "#E3DDCF", "white", b=.02)
        a.b(x0 - ex - .03, x1 + ex + .03, -hw - ex - .03, hw + ex + .03, zc + .02, zc + .24, RED, "cab", skip="tb")
        inn = [(x0 - ex, -hw - ex), (x1 + ex, -hw - ex), (x1 + ex, hw + ex), (x0 - ex, hw + ex)]                   # 一圈披檐，转角斜接
        oute = [(x0 - ex - .30, -hw - ex - .30), (x1 + ex + .30, -hw - ex - .30), (x1 + ex + .30, hw + ex + .30), (x0 - ex - .30, hw + ex + .30)]
        for k in range(4):
            i, j = k, (k + 1) % 4
            V = [(*oute[i], zc - .06), (*oute[j], zc - .06), (*inn[j], zc + .23), (*inn[i], zc + .23)]
            a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(r), "tin", RED, .02)
            a.put(K.Piece([(*oute[i], zc - .13), (*oute[j], zc - .13), V[1], V[0]], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(r), "cab", REDD, .02)
        paving(pv, x0 - ex + .05, x1 + ex - .05, -hw - ex + .05, hw + ex - .05, DECKZ, (.74, .74), ("#B79B7C", "#C2A788", "#AC9070", "#BBA080"), th=.05)
        rx0, rx1, ry = x0 - ex + .16, x1 + ex - .16, hw + ex - .16
        gate = (x0 + .15, x0 + 1.45)                                                # 楼梯上来的口子（+y 边上）
        rail_(a, coll, [(rx1, ry, DECKZ), (rx1, -ry, DECKZ)], 1.12, "#F1EDE2", step=1.5, bars=4, tag="roofrail")
        rail_(a, coll, [(rx1, -ry, DECKZ), (rx0, -ry, DECKZ)], 1.12, "#F1EDE2", step=1.5, bars=4, tag="roofrail")
        rail_(a, coll, [(rx0, -ry, DECKZ), (rx0, ry, DECKZ), (gate[0] - .02, ry, DECKZ)], 1.12, "#F1EDE2", step=1.5, bars=4, tag="roofrail")
        rail_(a, coll, [(gate[1] + .02, ry, DECKZ), (rx1, ry, DECKZ)], 1.12, "#F1EDE2", step=1.5, bars=4, tag="roofrail")
        deck(a, coll, "roof", [[(x0 - ex, -hw - ex, DECKZ), (x0 - ex, hw + ex, DECKZ)], [(x1 + ex, -hw - ex, DECKZ), (x1 + ex, hw + ex, DECKZ)]])
        # ---- 外楼梯：贴着 +y 墙上到屋顶
        n1, n2, tr = 20, 21, .30
        rs = DECKZ / (n1 + n2)
        yc = hw + 1.30
        q0 = gate[1] - .05 + n2 * tr + 1.2 + n1 * tr                               # 第一级从哪儿起：最后一级正好到栏杆口子的一头
        with a.at((q0, yc, 0), yaw=pi / 2):
            steps_(a, coll, -.62, .62, 0, 0, n1, rs, tr, ("#9DA2A0", "#A6ABA9", "#949997"), closed=False)
            z1 = rs * n1
            a.B(-.64, .64, n1 * tr, n1 * tr + 1.22, z1 - .10, z1, "#A6ABA9", "step", b=.01)
            deck(a, coll, "landing", [[(-.64, n1 * tr, z1), (.64, n1 * tr, z1)], [(-.64, n1 * tr + 1.25, z1), (.64, n1 * tr + 1.25, z1)]])
            steps_(a, coll, -.62, .62, n1 * tr + 1.2, z1, n2, rs, tr, ("#9DA2A0", "#A6ABA9", "#949997"), closed=False)
            ye = n1 * tr + 1.2 + n2 * tr
            a.B(-.79, .64, ye, ye + 1.22, DECKZ - .10, DECKZ, "#A6ABA9", "step", b=.01)
            deck(a, coll, "landing", [[(-.95, ye, DECKZ), (.64, ye, DECKZ)], [(-.95, ye + 1.25, DECKZ), (.64, ye + 1.25, DECKZ)]])
            for s in SIDES:                                                       # 梁和扶手
                for (ya, za), (yb, zb) in (((-.02, -.02), (n1 * tr, z1 - .06)), ((n1 * tr + 1.2, z1 - .06), (ye, DECKZ - .06))):
                    PG.bar(a, r, (s * .64, ya, za), (s * .64, yb, zb), .05, .26, ["#7F8684"], "iron", up=(0, 0, 1), lite=True)
                P = [(s * .60, .1, rs), (s * .60, n1 * tr, z1), (s * .60, n1 * tr + 1.2, z1), (s * .60, ye, DECKZ)]
                if s < 0:                                                         # 靠墙一侧只要一根扶手，用托架撑在墙上
                    for p, q in zip(P[:-1], P[1:]):
                        tube(a, [A3(*p) + UP * .9, A3(*q) + UP * .9], .022, "#F1EDE2", "iron", 6)
                        for k in (.15, .55, .95):
                            m = A3(*p) + (A3(*q) - A3(*p)) * k + UP * .9
                            tube(a, [m, m - UP * .08, (-1.28 if m[2] < DECKZ else -.62, m[1], m[2] - .08)], .012, "#F1EDE2", "iron", 5, False)
                else:
                    rail_(a, coll, P + [(s * .60, ye + 1.18, DECKZ)], 1.02, "#F1EDE2", step=1.4, bars=3, tag="stairrail")
            rail_(a, coll, [(-.74, ye + 1.18, DECKZ), (.60, ye + 1.18, DECKZ)], 1.02, "#F1EDE2", step=1.3, bars=3, tag="stairrail")
            for ya, zz in ((n1 * tr + .6, z1), (ye - .3, DECKZ - .2), (n1 * tr * .55, z1 * .55), (n1 * tr + 1.2 + n2 * tr * .45, z1 + (DECKZ - z1) * .45)):
                for s in SIDES:
                    a.b(s * .55 - .05, s * .55 + .05, ya - .05, ya + .05, 0, zz - .12, "#8F9694", "iron", skip="tb")
                PG.bar(a, r, (-.55, ya, .3), (.55, ya, min(zz - .3, 2.2)), .05, .04, ["#8F9694"], "iron", lite=True)
            solid(a, coll, "stairwall", (.0, n1 * tr + .62, z1 / 2 - .1), (1.2, .16, z1 - .3))
            solid(a, coll, "under", (0, n1 * tr * .80, .9), (1.2, 2.0, 1.6))
        # ---- 里面：门口到站台的台阶、站台、大绞轮的架子、坑底
        w = GAUGE - CW / 2 - GAP
        sp0, sp1 = SX(83.4), SX(90.6)
        n, tr = 9, .33
        zg = .10
        xs = sp1 + n * tr
        paving(pv, xs - .02, x1 + .02, -hw + .2, hw - .2, zg, (.5, .5), ("#C9BFA9", "#BDB29B", "#D3CAB5"), th=.12)
        paving(pv, x0 + .2, xs - .02, w + .02, hw - .2, .04, (1.4, 1.4), ("#A9A396", "#B1AB9E", "#A19B8E"), th=.08)
        xp = x0 + 10.55                                                          # 小卖店的后墙
        paving(pv, x0 + .2, xp, -hw + .2, -w - .02, .04, (1.4, 1.4), ("#A9A396", "#B1AB9E", "#A19B8E"), th=.08)
        paving(pv, xp, xs - .02, -hw + .2, -w - .02, zg, (.5, .5), ("#C9BFA9", "#BDB29B", "#D3CAB5"), th=.12)
        shop_in(a, coll, xp, x1 - .18, -hw + .18, -w - .02, zg)
        paving(pv, x0 + .2, sp0, -w, w, .04, (1.4, .95), ("#A9A396", "#B1AB9E"), th=.08)
        with a.at((xs, 0, 0), yaw=pi / 2):
            steps_(a, coll, -w, w, 0, zg, n, (zp - zg) / n, tr)
        for s in SIDES:
            rail_(a, coll, [(xs - .05, s * (w - .07), zg + .15), (sp1 + .02, s * (w - .07), zp)], 1.0, "#F1EDE2", step=1.1, tag="insteps")
        island(a, pv, coll, sp0, sp1, zp, SX(STOP[1]), 0.0, end=-1)
        for s in SIDES:                                                          # 门厅和坑之间的栏杆
            if s > 0:
                rail_(a, coll, [(xs, s * w, zg), (xs, s * (hw - .22), zg)], 1.0, "#F1EDE2", step=1.2, tag="pit")
            for y in (s * (GAUGE - .55), s * (GAUGE + .55)):
                a.b(SX(STOP[1]) + CL / 2 + .28, SX(STOP[1]) + CL / 2 + .44, y - .10, y + .10, .02, zp - .07, "#E3B437", "cab", skip="b")
                a.put(K.lathe([(.07, 0), (.07, .12), (.095, .13), (.095, .17), (.002, .18)], 12).turn(0, -pi / 2, 0).move(SX(STOP[1]) + CL / 2 + .28, y, zp - .21), "iron", "#2C2C2E", .02, smooth=True)
        zr = ZF - (TOP[2] - LOW[2])                                              # 索在站里的高（相对山顶地面）
        for s in SIDES:                                                          # 站里的弧轨接着托到绞轮前
            for d0, d1, u0, u1, c in ((-.075, -.022, -.055, .045, "#7B8080"), (-.34, -.075, -s * .16 - .07, -s * .16 + .07, "#55595A")):
                a.b(x0 - .1, SX(90.9), s * GAUGE + u0, s * GAUGE + u1, zr + d0, zr + d1, c, "iron")
            for x in np.linspace(x0 + .5, SX(90.6), 6):                            # 从顶板吊下来，吊杆在朝里那侧
                PG.bar(a, r, (x, s * (GAUGE - .10), zr - .27), (x, s * (GAUGE - .66), zr - .27), .09, .10, ["#6B7070"], "iron", up=(0, 0, 1), lite=True)          # 横着伸进来，让开夹索臂
                PG.bar(a, r, (x, s * (GAUGE - .62), zr - .32), (x, s * (GAUGE - .62), zc), .08, .08, ["#6B7070"], "iron", up=(1, 0, 0), lite=True)
        xw = SX(WHEEL_S)
        ibeam(a, (xw, -hw + .1, zc - .16), (xw, hw - .1, zc - .16), .30, .26, "#7F8684")
        tube(a, [(xw, 0, zr - .30), (xw, 0, zc - .05)], .09, "#6B7070", n=12)
        for s in SIDES:
            PG.bar(a, r, (xw - .9, s * 1.1, zc), (xw - .1, s * .1, zr + .12), .09, .07, ["#7F8684"], "iron", lite=True)
        for x in (x0 + 2.2, x0 + 6.2, x0 + 10.2):                                  # 灯
            for s in SIDES:
                a.b(x - .55, x + .55, s * 3.35 - .05, s * 3.35 + .05, zc - .30, zc - .23, "#FFF8E4", "lamp", j=0)
                tube(a, [(x, s * 3.35, zc - .24), (x, s * 3.35, zc)], .012, "#8F9694", n=5)
            mark(a, coll, "lantern", (x, 0, zp + 2.5), 0, reach=8.5)
        with a.at((xs + .06, hw - .60, zg), yaw=pi / 2):                            # 出站口靠坑的栏杆上挂运价、册架
            BT.rack(a, 0, .30, .56, .62, 0, 4, 2)
        with a.at((x1 - .18, 0, 0), yaw=-pi / 2):                                   # 门里面的墙：局部 x = −y
            poster(a, -1.28, 1.70, .46, .66, 1, -.005)
            BT.clock(a, 0, 2.86, .20, -.004, 10, 40)
        BT.plant(a, x1 - .45, hw - .50, zg, 1.15)
        # ---- 屋顶上：望远镜、长凳、方向牌、小屋檐
        for x in (x0 + 1.4, x0 + 5.6, x0 + 10.6):
            scope(a, coll, x, -ry + .42, DECKZ, 0.0)
        for x in (x0 + 3.5, x0 + 8.1):
            bench_(a, coll, x, -1.6, DECKZ, 0.0, 1.7)
        bench_(a, coll, x0 + 3.0, 2.6, DECKZ, pi, 1.7)
        for i, x in enumerate((x0 + 1.4, x0 + 5.6, x0 + 10.6)):                       # 望远镜旁的说明牌
            with a.at((x + .52, -ry + .34, DECKZ)):
                tube(a, [(0, 0, 0), (0, 0, .92)], .018, "#6B7070", "iron", 6)
                BT.turned(a, [(.09, 0), (.085, .015), (.02, .03)], 0, 0, 0, "#6B7070", "iron", 10)
                with a.at((0, 0, .98), R=K.rot(-.55, 0, 0)):
                    for e in SIDES:                                               # 牌子朝着站在望远镜后面的人（+y）
                        with a.at((0, 0, 0), yaw=0 if e < 0 else pi):
                            a.b(-.17, .17, -.012, 0, -.12, .12, "#3E6A78", "glaze", skip="k", j=0)
                            words(a, "望遠鏡", (0, .055), .075, "#F6F0DF", y=-.016)
                            words(a, "100円", (0, -.05), .060, "#F6D65C", y=-.016)
        photoframe(a, coll, x0 + 8.1, -ry + .42, DECKZ)
        with a.at((x0 + 3.0, -.10, DECKZ)):                                          # 地上画的方位盘
            for q, c in ((.62, "#F1EDE2"), (.56, "#8E6C4A")):
                t = np.arange(24) * TAU / 24
                a.put(K.Piece([(q * cos(k), q * sin(k), .004 if q > .6 else .006) for k in t], [tuple(range(24))]).box_uv(r), "glaze", c, 0, occ=.1)
            for k in range(8):
                t = k * pi / 4
                o = .50 if k % 2 == 0 else .32
                V = [(o * cos(t), o * sin(t), .009), (.09 * cos(t + .5), .09 * sin(t + .5), .009), (0, 0, .009), (.09 * cos(t - .5), .09 * sin(t - .5), .009)]
                a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(), "glaze", "#F1EDE2" if k % 2 else "#C2352B" if k == 6 else "#E3A94C", 0, occ=0)
        for x in (x0 + 1.9, x0 + 5.0, x0 + 9.2, x0 + 13.6):                            # 栏杆上挂的花槽
            with a.at((x, ry - .02, DECKZ)):
                BT.windowbox(a, 0, .78, 1.05, -.03)
        BT.bunting(a, (x0 - .30, -1.6, DECKZ + 1.12), (x0 - .30, 1.6, DECKZ + 1.12), 12, .10)
        for x, y in ((x0 + 6.0, 3.9), (x0 + 11.2, 3.9), (x1 - .3, -3.4), (x0 + 4.6, .9), (x0 + 13.2, 2.4)):            # 花箱
            a.B(x - .60, x + .60, y - .22, y + .22, DECKZ, DECKZ + .46, "#9C7A56", "wood", b=.015)
            a.b(x - .54, x + .54, y - .17, y + .17, DECKZ + .42, DECKZ + .435, "#5A4632", "step", skip="b")
            for k in range(8):
                W.reeds(a, x - .46 + .13 * k, y + .05 * (-1) ** k, DECKZ + .42, 5, .26, .05, pal=("#6B9A45", "#7FA64A", "#5C8A3C"), w=.03, flower=["#E9596A", "#F6D65C", "#F1EDE2", "#8E7FC8"][k % 4])
            solid(a, coll, "box", (x, y, DECKZ + .25), (1.2, .45, .55))
        for x in (x0 + 8.6, x0 + 11.0):                                            # 两张圆桌，各配三只圆凳，桌心插大遮阳伞
            BT.sunshade(a, x, 1.4, DECKZ, 1.40, 2.42, (RED, "#F1EADA") if x < x0 + 10 else ("#2F6E9E", "#F1EADA"))
            a.put(K.lathe([(.26, 0), (.25, .03), (.05, .06), (.045, .66), (.10, .69), (.42, .70), (.43, .735), (.002, .74)], 16).move(x, 1.4, DECKZ), "cab", "#F1EDE2", .02, smooth=False)
            solid(a, coll, "table", (x, 1.4, DECKZ + .38), (.62, .62, .76))
            for k in range(3):
                t = k * TAU / 3 + .5
                px_, py_ = x + .72 * cos(t), 1.4 + .72 * sin(t)
                a.put(K.lathe([(.16, 0), (.15, .02), (.04, .04), (.04, .40), (.17, .42), (.175, .45), (.002, .455)], 12).move(px_, py_, DECKZ), "cab", RED, .03)
                solid(a, coll, "stool", (px_, py_, DECKZ + .22), (.30, .30, .45))
        with a.at((x0 + 12.6, -ry + .30, DECKZ)):                                   # 山景说明牌：斜面
            for s in SIDES:
                tube(a, [(s * .55, 0, 0), (s * .55, 0, .86)], .025, "#6B7070", "iron", 6)
            q = [(-.72, -.20, 1.05), (.72, -.20, 1.05), (.72, .20, .80), (-.72, .20, .80)]
            a.put(K.Piece([(u, v + .02, z - .05) for u, v, z in q] + q, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(r), "wood", "#7A5C44", .02)
            with a.at((0, 0, .932), R=K.rot(-pi / 2 + .56, 0, 0)):
                hills(a, -.66, .66, -.19, .19, -.006)
                words(a, "富士山", (0, .145), .06, "#2F4E7A", y=-.045)
            solid(a, coll, "guide", (0, 0, .5), (1.4, .45, 1.0))
        tube(a, [(x1 - .3, 3.9, DECKZ), (x1 - .3, 3.9, DECKZ + 3.4)], .035, "#D9D5C6", "iron", 8)
        a.put(ball(.07, 9, 6).move(x1 - .3, 3.9, DECKZ + 3.44), "iron", "#D9B45E", 0, smooth=True)
        p = K.sheet(lambda u, v: np.stack([x1 - .3 + 1.15 * u, 3.9 + .10 * np.sin(u * 5 + v * 2) * u, DECKZ + 3.32 - .72 * v - .08 * u * u], 1), 6, 3, 1.15, .72, flip=True)
        a.put(p, "cloth", "#F1EDE2", 0, smooth=True, sway=np.tile(np.linspace(0, .07, 7), 4), occ=.2)
        mark(a, coll, "lantern", (x0 + 4, 0, DECKZ + 2.2), 0, reach=5.0)
        for x in (x0 + .2, x0 + 7.4, x1 - .1):                                     # 栏杆上的小灯
            a.put(K.lathe([(.05, 0), (.075, .05), (.065, .15), (.002, .19)], 9).move(x, -ry, DECKZ + 1.14), "lamp", "#FFF3D2", 0, smooth=True)
            a.put(K.lathe([(.05, 0), (.075, .05), (.065, .15), (.002, .19)], 9).move(max(x, gate[1] + .2), ry, DECKZ + 1.14), "lamp", "#FFF3D2", 0, smooth=True)
    st = a.close(coll, occ=.9)
    st["roof"] = 90.0                                                            # 只登记最上面那层屋面：墙另有碰撞盒，里面走得进去
    fl = pv.close(coll, occ=.7, others=[st])
    top_park(coll, [st])
    W.walkable(fl, 1.7)


def scope(a, coll, x, y, z, yaw):
    """投币望远镜：铸铁座、双筒，朝富士山微微抬头。局部 −Y 是看出去的方向。"""
    with a.at((x, y, z), yaw=yaw):
        a.put(K.lathe([(.20, 0), (.19, .04), (.09, .07), (.055, .16), (.05, .92), (.08, .96), (.08, 1.02), (.03, 1.04)], 12), "iron", "#3E6A78", .02, smooth=True)
        with a.at((0, 0, 1.20), R=K.rot(-.10, 0, 0)):
            a.B(-.17, .17, -.16, .20, -.13, .13, "#4A7C8B", "cab", b=.03)
            for s in SIDES:
                a.put(K.lathe([(.070, 0), (.078, .30), (.088, .31), (.088, .38), (.070, .38), (.066, .34)], 12).turn(pi / 2, 0, 0).move(s * .085, -.14, .0), "cab", "#3E6A78", .02, smooth=True)
                a.put(K.lathe([(.066, 0), (.002, .002)], 12).turn(pi / 2, 0, 0).move(s * .085, -.49, 0), "glaze", "#26343A", 0)
                a.put(K.lathe([(.045, 0), (.05, .08), (.035, .10), (.002, .095)], 10).turn(-pi / 2, 0, 0).move(s * .075, .19, .01), "iron", "#2A2B2D", 0, smooth=True)
            a.b(-.09, .09, .20, .215, -.12, -.03, "#C9CCC9", "iron")
        solid(a, coll, "scope", (0, 0, .7), (.34, .34, 1.4))


def heart(a, coll, x, y, z):
    """心形木架，里面挂一口小钟。朝 ±Y 都能看。"""
    r = a.rng
    with a.at((x, y, z)):
        t = np.linspace(0, TAU, 33)
        hx, hz = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
        S_ = 1.16 / 16
        P = np.stack([hx * S_, 0 * t, 1.62 + hz * S_], 1)
        P = P[:-1]
        n = len(P)
        for i in range(n):                                                        # 一段段方料拼成的心
            p, q = P[i], P[(i + 1) % n]
            if np.linalg.norm(q - p) > .02:
                e = unit(q - p) * .035
                PG.bar(a, r, p - e, q + e, .17, .15, ["#A9774F", "#9C6A44", "#B08158"], "wood", up=(0, 1, 0), bevel=.012)
        for s in SIDES:                                                          # 两根撑脚和底座
            PG.bar(a, r, (s * .92, 0, -.05), (s * .74, 0, 1.12), .14, .14, ["#8E6243"], "wood", up=(0, 1, 0), bevel=.012)
            PG.bar(a, r, (s * .92, -.45, .06), (s * .92, .45, .06), .14, .12, ["#8E6243"], "wood", bevel=.012)
            solid(a, coll, "heart", (s * .86, 0, .7), (.30, .24, 1.5))
        PG.bar(a, r, (-1.1, 0, .12), (1.1, 0, .12), .16, .14, ["#8E6243"], "wood", bevel=.012)
        zb = 1.62 + float(hz.max()) * S_ - .42
        tube(a, [(0, 0, zb + .30), (0, 0, zb)], .012, "#4A4D4E", n=5)
        a.put(K.lathe([(.002, .02), (.05, .015), (.075, -.03), (.088, -.14), (.115, -.235), (.120, -.26), (.105, -.26), (.080, -.16), (.002, -.05)], 16).move(0, 0, zb), "bronze", "#D9A93E", .02, smooth=True)
        a.put(ball(.028, 8, 5).move(0, 0, zb - .25), "iron", "#4A4D4E", 0, smooth=True)
        tube(a, [(0, 0, zb - .26), (.02, -.01, zb - .55), (0, 0, zb - .95)], .013, "#C8382E", "cloth", 5)
        a.put(ball(.035, 8, 5).move(0, 0, zb - .97), "cloth", "#C8382E", 0, smooth=True)
        a.b(-.44, .44, -.02, .02, .46, .74, "#F1EDE2", "wood", skip="")
        words(a, "天上の鐘", (0, .61), .145, "#A62C25", y=-.026)
        with a.at(yaw=pi):
            words(a, "天上の鐘", (0, .61), .145, "#A62C25", y=-.026)
        mark(a, coll, "bell", (0, -.2, zb - .95), 0)


def gate(a, coll, x, y, z):
    """通往观景台的门：朱红方柱、横梁，两边各挂一只写着“河口湖”的白灯笼，灯笼上头扣一顶小屋檐。"""
    r = a.rng
    with a.at((x, y, z)):
        w, H = 1.42, 2.95
        for s in SIDES:
            a.B(s * w - .13, s * w + .13, -.13, .13, -.1, H, "#8E2B26", "wood", b=.018)
            a.B(s * w - .17, s * w + .17, -.17, .17, -.1, .30, "#4A3B34", "iron", b=.015)
            solid(a, coll, "gate", (s * w, 0, 1.4), (.28, .28, 3.0))
            a.B(s * w - .16, s * w + .16, -.16, .16, H, H + .06, "#3A302C", "tin", b=.01)
            with a.at((s * w, -.40, 0)):                                            # 灯笼
                PG.bar(a, r, (0, .36, 2.36), (0, -.10, 2.36), .07, .08, ["#8E2B26"], "wood", bevel=.008)
                zc = 1.86
                pr = [(.105, -.40), (.175, -.36), (.205, -.20), (.212, 0), (.205, .20), (.175, .36), (.105, .40)]
                a.put(K.lathe(pr, 16).move(0, 0, zc), "lamp", "#FBF6E8", 0, smooth=True)
                for k in range(-6, 7):
                    q = np.interp(k * .058, [p[1] for p in pr], [p[0] for p in pr]) + .003
                    a.put(K.lathe([(q, -.004), (q + .004, 0), (q, .004)], 16).move(0, 0, zc + k * .058), "lamp", "#D9D2C0", 0)
                for v in (-.42, .42):
                    a.put(K.lathe([(.002, -.03), (.125, -.03), (.125, .03), (.002, .03)], 14).move(0, 0, zc + v), "glaze", "#262424", 0)
                for d in (0, pi):
                    with a.at((0, 0, zc), yaw=d):
                        words(a, "河口湖", (0, 0), .215, "#1E1C1C", y=-.222, vert=True, gap=1.04)
                tube(a, [(0, 0, zc + .44), (0, 0, 2.34)], .008, "#2E2C2A", n=4)
                for d in SIDES:                                                    # 小屋檐：两坡，暗红的瓦棒
                    P = [(d * .46, -.42 * d, 2.40), (d * .46, .42 * d, 2.40), (0, .42 * d, 2.60), (0, -.42 * d, 2.60)]
                    metal_roof(a, P, "#7A2D28", rib=.14, th=.04)
                PG.bar(a, r, (0, -.45, 2.615), (0, .45, 2.615), .07, .05, ["#5F2420"], "tin", lite=True)
                mark(a, coll, "lantern", (0, 0, zc), 0, reach=6.0)
                solid(a, coll, "gatelamp", (0, 0, 2.0), (.44, .44, .95))
        PG.bar(a, r, (-w - .62, 0, H - .26), (w + .62, 0, H - .26), .20, .26, ["#8E2B26"], "wood", bevel=.016)
        PG.bar(a, r, (-w, 0, H - .78), (w, 0, H - .78), .12, .16, ["#8E2B26"], "wood", bevel=.012)


def teahouse(a, pv, coll, x, y, yaw):
    """团子茶屋：白墙红檐的小店，朝富士山开着一条长柜台；炭火上烤着团子，门口红毡床几和大红伞。"""
    r = a.rng
    with a.at((x, y, 0), yaw=yaw), pv.at((x, y, 0), yaw=yaw):                      # 局部 −Y 是门脸
        hx, hy, H = 3.0, 1.9, 2.75
        front = [(.55, 3.75, .98, 2.10), (4.35, 5.45, .06, 2.15, "door")]
        wall(a, coll, (-hx, -hy), (hx, -hy), 0, H, front, tag="tea")
        for p, q, hs in (((hx, -hy), (hx, hy), [(1.0, 2.6, 1.0, 2.0)]), ((hx, hy), (-hx, hy), []), ((-hx, hy), (-hx, -hy), [(1.2, 2.8, 1.0, 2.0)])):
            wall(a, coll, p, q, 0, H, hs, tag="tea")
            for h in hs:
                frame_(a, p, q, 0, h, 3, col="#6B5442", dress=("curtain", "#8FA88A", .60) if p[0] > 0 else ("blind", "#E6D3A8", .30), sill=3, box=True)
        ze, zr = 2.66, 4.05
        for P in ([(-hx - .6, -hy - 1.0, ze - .28), (hx + .6, -hy - 1.0, ze - .28), (hx + .6, 0, zr), (-hx - .6, 0, zr)], [(hx + .6, hy + .7, ze - .12), (-hx - .6, hy + .7, ze - .12), (-hx - .6, 0, zr), (hx + .6, 0, zr)]):
            metal_roof(a, P)
        PG.bar(a, r, (-hx - .64, 0, zr + .05), (hx + .64, 0, zr + .05), .22, .10, [REDD], "tin", bevel=.02)
        for s in SIDES:
            V = [(s * hx, -hy, H - .02), (s * hx, hy, H - .02), (s * hx, 0, zr - .14)]
            a.put(K.Piece(V, [(0, 1, 2) if s > 0 else (2, 1, 0)]).box_uv(r), "white", WHITE, .01)
            for k in (-.3, 0, .3):
                a.b(s * (hx + .02) - .012, s * (hx + .02) + .012, k - .03, k + .03, 3.0, 3.5, "#6B5442", "wood")
        a.b(-hx + .16, hx - .16, -hy + .16, hy - .16, H - .12, H - .06, "#E9E0CC", "white", skip="t", j=0)
        paving(pv, -hx + .16, hx - .16, -hy, hy - .16, .06, (.5, .5), ("#B79B7C", "#C2A788", "#AC9070"), th=.08)
        # 柜台口：木框、台板、暖帘、灯
        u0, u1 = -hx + .55, -hx + 3.75
        for p, q, z0, z1 in ((u0 - .06, u1 + .06, .90, .98), (u0 - .06, u1 + .06, 2.10, 2.18), (u0 - .06, u0, .98, 2.10), (u1, u1 + .06, .98, 2.10)):
            a.b(p, q, -hy - .04, -hy + .20, z0, z1, "#7A5C44", "wood")
        PG.bar(a, r, (u0 - .12, -hy - .22, .99), (u1 + .12, -hy - .22, .99), .46, .05, ["#B08A60"], "wood", bevel=.012)
        for u in np.linspace(u0 + .2, u1 - .2, 4):
            PG.bar(a, r, (u, -hy - .02, .62), (u, -hy - .38, .95), .05, .06, ["#8A6A4C"], "wood", lite=True)
        W.noren(a, u0, u1, -hy - .08, 2.10, 6, .42, "#A8322A", None)
        W.noren(a, hx - 1.65, hx - .55, -hy - .08, 2.13, 3, .50, "#2F4E7A", None)
        y0 = -hy - .22
        a.b(u0 + .15, u0 + 1.35, y0 - .16, y0 + .16, 1.015, 1.13, "#3A3734", "iron", skip="b")                  # 烤炉
        a.b(u0 + .19, u0 + 1.31, y0 - .12, y0 + .12, 1.12, 1.135, "#7A2E1C", "lamp", skip="b", j=0)
        for k in range(10):
            u = u0 + .24 + .112 * k
            tube(a, [(u, y0 - .26, 1.17), (u, y0 + .12, 1.17)], .005, "#D9C08E", "wood", 4)
            for j in range(3):
                a.put(ball(.032, 7, 4).move(u, y0 - .08 + .07 * j, 1.175), "glaze", ["#E8D7B0", "#C98B45", "#B5713A"][(k + j) % 3], .04, smooth=True)
        for k in range(4):                                                        # 盘子、茶碗
            a.put(K.lathe([(.05, 0), (.13, .012), (.14, .028), (.002, .014)], 12).move(u0 + 1.65 + .34 * k, y0, 1.015), "glaze", ["#6E8E92", "#EFE8D8", "#8A5A44", "#4E6A58"][k], .02, smooth=True)
            for j in range(3):
                a.put(ball(.030, 7, 4).move(u0 + 1.60 + .34 * k + .05 * j, y0, 1.06), "glaze", ["#E9A9B4", "#F3EEDD", "#93B36A"][j], .02, smooth=True)
        for k in range(5):
            a.put(K.lathe([(.03, 0), (.042, .06), (.037, .06), (.002, .045)], 9).move(u1 - .12, y0 - .15 + .075 * k, 1.015), "glaze", "#7E9A6A", .03, smooth=True)
        yb = -hy - 1.06                                                          # 檐口上的木招牌
        PG.bar(a, r, (-1.9, yb, 2.98), (1.9, yb, 2.98), .06, .62, ["#8E6C4A"], "wood", bevel=.012)
        for z in (2.66, 3.30):
            PG.bar(a, r, (-1.98, yb - .01, z), (1.98, yb - .01, z), .10, .06, ["#5F4936"], "wood", bevel=.008)
        for u in (-1.5, 1.5):
            tube(a, [(u, yb + .04, 2.5), (u, yb + .04, 3.2)], .025, "#4A4D4E", n=6)
            tube(a, [(u, yb + .05, 3.12), (u, yb + .75, 2.98)], .016, "#4A4D4E", n=5)
        words(a, "だんご", (-1.12, 2.98), .40, "#F6EFDC", y=yb - .042)
        words(a, "茶屋 うさぎ月", (.72, 2.98), .27, "#F6EFDC", y=yb - .042)
        for i, t in enumerate(("みたらし", "よもぎ", "あまざけ", "ところてん")):              # 挂着的品名木牌
            u = u1 + .26 + (i % 2) * .0
            a.b(-hx + .10, -hx + .32, -hy - .03, -hy - .008, 1.98 - .30 * i - .12, 1.98 - .30 * i + .12, "#E9D9B4", "wood", skip="k")
            words(a, t, (-hx + .21, 1.98 - .30 * i), .052 if len(t) < 5 else .042, "#3A332E", y=-hy - .034)
        for i, u in enumerate((-hx - .15, hx + .15)):
            W.paperlamp(a, coll, u, -hy - .55, 2.02, .16, .42, "#C8382E" if i else "#FBF3E0", "だんご", 5.5)
        # 店里：后墙的架子、灶、酒瓶
        for z in (1.0, 1.45, 1.9):
            a.b(-hx + .4, hx - 1.4, hy - .50, hy - .18, z, z + .03, "#A9835C", "wood")
            for k in range(13):
                a.put(K.lathe([(.045, 0), (.05, .10), (.02, .16), (.02, .20)], 7).move(-hx + .6 + .29 * k, hy - .34, z + .03), "glaze", ["#8A5A44", "#4E6A58", "#EFE8D8", "#6E8E92", "#C8A24E"][(k * 2 + int(z * 10)) % 5], .05, smooth=True)
        a.B(-hx + .4, hx - 1.6, hy - .75, hy - .18, .06, .86, "#8E6C4A", "wood", b=.012)
        solid(a, coll, "counter", (-.6, hy - .46, .5), (4.0, .6, .9))
        solid(a, coll, "sill", ((u0 + u1) / 2, -hy - .15, .55), (u1 - u0 + .2, .5, 1.1))
        a.b(-1.2, 1.2, -.05, .05, H - .20, H - .13, "#FFF6DC", "lamp", j=0)
        mark(a, coll, "window", (0, -hy - .8, 1.8), 0, reach=6.0)
        # 门口的床几和伞
        px_, py_ = -.6, -hy - 3.05
    c, s = cos(yaw), sin(yaw)
    to = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    p = to(-.9, -hy - 3.0)
    BA.parasol(a, *p, .05, 1.45, 2.65)
    solid(a, coll, "parasol", (*p, 1.2), (.16, .16, 2.4))
    for (u, v), w in (((-.9, -hy - 1.98), 0.0), ((-.9, -hy - 4.05), pi), ((1.9, -hy - 2.6), pi / 2)):
        q = to(u, v)
        with a.at((*q, .05), yaw=yaw + w):
            a.put(K.stone(r, 1.72, .62, .09, n=2, corner=.20, rough=.003, cuts=0, wear=0, skew=.004).move(0, 0, .415), "cloth", "#C8382E", .01, smooth=True)
            for e in SIDES:
                a.b(-.86, .86, e * .31 - .006, e * .31 + .006, .22, .42, "#B8322A", "cloth", skip="tb")
                a.b(e * .86 - .006, e * .86 + .006, -.31, .31, .22, .42, "#B8322A", "cloth", skip="tb")
                for t in SIDES:
                    a.b(e * .74 - .035, e * .74 + .035, t * .22 - .035, t * .22 + .035, -.05, .38, "#6E5440", "wood", skip="t")
            solid(a, coll, "bench", (0, 0, .22), (1.75, .64, .46))
            mark(a, coll, "seat", (-.3, -.02, .46), pi if w != pi / 2 else 0, high=.44)
            a.put(K.lathe([(.11, 0), (.13, .015), (.12, .02)], 12).move(.35, .04, .462), "glaze", "#3A2A24", 0, smooth=True)
            for k in range(3):
                a.put(ball(.018, 7, 4).move(.33 + .03 * k, .03, .492), "glaze", ["#E9A9B4", "#F3EEDD", "#93B36A"][k], 0, smooth=True)


DK = (-12.4, 8.2, 6.7, 15.1, .42)                                                # 木观景台：u0 u1 v0 v1 高


def top_park(coll, others):
    """山顶公园：木观景台、心形钟架、红柱白灯笼门、秋千、石像、茶屋、指示牌（场地坐标，+Y 朝富士山）。"""
    a, pv = Asm("TOP_park", 1831), Asm("TOP_deck", 1832)
    r = pv.rng = a.rng
    u0, u1, v0, v1, zd = DK
    # ---- 铺地：站房门口到观景台，再到茶屋
    skip = lambda x, y: (x > .7 - .08 * y and abs(y) < 5.2) or (x < -12.0 and y > 2.5)
    paving(pv, -13.6, -5.4, -11.62, -8.72, .05, (.74, .74), ("#B9B2A2", "#C3BCAC", "#AEA798", "#B9A78E"))
    paving(pv, -13.6, 2.2, -8.7, 6.08, .05, (.74, .74), ("#B9B2A2", "#C3BCAC", "#AEA798", "#B9A78E"), skip)
    # ---- 木平台：一条条长板，板头错开；边上一圈封板，下面有柱
    n = int((v1 - v0) / .145)
    for i in range(n):
        y0, y1 = v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n
        x = u0
        while x < u1 - .05:
            w = min(r.uniform(2.6, 4.4), u1 - x)
            w = u1 - x if u1 - x - w < 1.0 else w
            c = K.srgb(["#9C7A5A", "#A98767", "#8F6E50", "#B09070"][int(r.integers(4))])
            pv.put(T.box(x + .004, x + w - .004, y0 + .004, y1 - .004, zd - .045, zd + r.normal(0, .0015), "b", .25, r), "wood", c, .05)
            x += w
    pv.put(K.Piece([(u0 + .05, v0 + .05, zd - .05), (u1 - .05, v0 + .05, zd - .05), (u1 - .05, v1 - .05, zd - .05), (u0 + .05, v1 - .05, zd - .05)], [(0, 1, 2, 3)]).box_uv(), "wood", "#4A382A", 0)
    for p, q in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
        PG.bar(a, r, (*p, zd - .17), (*q, zd - .17), .06, .26, ["#7A5C44"], "wood", bevel=.01)
    for x in np.linspace(u0 + .3, u1 - .3, 9):
        for y in (v0 + .15, v1 - .15):
            a.b(x - .07, x + .07, y - .07, y + .07, -2.4 if y > 10 else -.3, zd - .1, "#6E5440", "wood", skip="tb")
    gx = -4.2                                                                    # 门、钟都在这条线上
    for i in range(2):
        z = .05 + (zd - .05) * (i + 1) / 3
        pv.put(T.box(gx - 1.7, gx + 1.7, v0 - .64 + .32 * i, v0 - .30 + .32 * i, z - .13, z, "b", .3, r), "wood", ["#9C7A5A", "#A98767"][i], .03)
    # ---- 木护栏：立柱、扶手、斜十字（照片里门后面那一段）
    def fence(p, q):
        L = math.dist(p, q)
        m = max(1, int(round(L / 1.6)))
        with a.at((*p, zd), yaw=math.atan2(q[1] - p[1], q[0] - p[0])):
            for i in range(m + 1):
                x = L * i / m
                a.B(x - .06, x + .06, -.06, .06, -.35, 1.10, "#6B4E3A", "wood", b=.012)
                a.b(x - .075, x + .075, -.075, .075, 1.10, 1.14, "#4A382E", "wood", skip="b")
                if i < m:
                    x1_ = L * (i + 1) / m
                    PG.bar(a, r, (x + .06, 0, .14), (x1_ - .06, 0, .94), .04, .06, ["#7A5C44"], "wood", up=(0, -1, 0), lite=True)
                    PG.bar(a, r, (x + .06, .03, .94), (x1_ - .06, .03, .14), .04, .06, ["#7A5C44"], "wood", up=(0, -1, 0), lite=True)
            for z, h in ((1.02, .09), (.10, .07)):
                PG.bar(a, r, (0, 0, z), (L, 0, z), .08, h, ["#6B4E3A"], "wood", up=(0, 0, 1), bevel=.01)
            solid(a, coll, "fence", (L / 2, 0, .55), (L, .12, 1.25))
    fence((u0 + .1, v1 - .1), (u1 - .1, v1 - .1))
    fence((u0 + .1, v0 + .1), (u0 + .1, v1 - .1))
    fence((u1 - .1, v0 + .1), (u1 - .1, v1 - .1))
    fence((u0 + .1, v0 + .1), (gx - 1.75, v0 + .1))
    fence((gx + 1.75, v0 + .1), (u1 - .1, v0 + .1))
    gate(a, coll, gx, v0 - .75, .05)
    heart(a, coll, gx, v1 - 1.5, zd)
    for x in (-10.6, -7.6, 1.4, 5.8):
        scope(a, coll, x, v1 - .52, zd, pi)
    for x in (-9.2, -.8, 3.6):
        bench_(a, coll, x, v0 + 2.6, zd, pi, 1.8)
    with a.at((7.2, v0 + .9, zd), yaw=0):                                         # 海拔牌
        a.B(-.55, .55, -.04, .04, .55, 1.25, "#8E6C4A", "wood", b=.012)
        for s in SIDES:
            a.b(s * .42 - .04, s * .42 + .04, -.03, .05, 0, 1.3, "#6B5442", "wood", skip="b")
        words(a, "天上山公園", (0, 1.05), .17, "#F6F0DF", y=-.046)
        words(a, "標高 1,075m", (0, .76), .115, "#F6F0DF", y=-.046)
        solid(a, coll, "alt", (0, 0, .7), (1.1, .16, 1.4))
    # ---- 秋千架：两副人字木架，朝富士山荡出去
    sx, sy, sh, _ = SWING
    for s in SIDES:
        for t in SIDES:
            a.put(K.tube([(sx + s * 1.28, sy + t * 1.25, -.45), (sx + s * 1.14, sy + t * .10, sh + .16)], [.095, .080], 9, r, .02), "bark", "#A5512F", .04, smooth=True)
            solid(a, coll, "swingpost", (sx + s * 1.25, sy + t * .95, .7), (.26, .55, 1.5))
        a.put(K.tube([(sx + s * 1.21, sy - .72, 1.35), (sx + s * 1.21, sy + .72, 1.35)], .055, 8, r, .02), "bark", "#A5512F", .04, smooth=True)
    a.put(K.tube([(sx - 1.5, sy, sh + .06), (sx + 1.5, sy, sh + .06)], .095, 10, r, .02), "bark", "#A5512F", .04, smooth=True)
    for s in SIDES:
        a.put(K.lathe([(.105, -.05), (.105, .05)], 10).turn(0, pi / 2, 0).move(sx + s * .36, sy, sh + .06), "iron", "#4A4D4E", .02)
        a.b(sx + s * .36 - .025, sx + s * .36 + .025, sy - .02, sy + .02, sh - .06, sh + .0, "#4A4D4E", "iron")
    with a.at((sx - 1.0, sy - 2.15, 0)):
        a.b(-.05, .05, -.05, .05, -.2, 1.15, "#6B5442", "wood", skip="b")
        a.b(-.42, .42, -.075, -.05, .72, 1.12, "#E9D9B4", "wood", skip="")
        words(a, "天上のブランコ", (0, .98), .085, "#A62C25", y=-.080)
        words(a, "ひとりずつ", (0, .82), .070, "#3A332E", y=-.080)
        solid(a, coll, "swingsign", (0, 0, .5), (.8, .16, 1.2))
    pv.put(T.box(sx - 1.0, sx + 1.0, sy - 2.0, sy + 1.4, -.02, .035, "b", .1, r), "earth", "#A38E6E", 0)
    # ---- 兔子和狸猫石像
    for x, k, w in ((-10.9, "rabbit", .12), (-9.6, "tanuki", -.14)):
        a.put(W.stub(r, 1.0, 1.0, .50, .05, .01).move(x, 3.5, .20), "step", "#ADA799", .03)
        a.put(W.stub(r, .82, .82, .12, .03, .008).move(x, 3.5, .50), "step", "#BDB7A8", .03)
        figure(a, k, (x, 3.5, .56), w, 1.02)
        solid(a, coll, "statue", (x, 3.5, .9), (.95, .95, 1.8))
    with a.at((-10.25, 2.82, .05)):
        a.b(-.50, .50, -.03, .03, .22, .52, "#E9D9B4", "wood", skip="")
        for s in SIDES:
            a.b(s * .40 - .03, s * .40 + .03, .0, .06, 0, .40, "#6B5442", "wood", skip="b")
        words(a, "うさぎと たぬき", (0, .37), .115, "#A62C25", y=-.036)
        solid(a, coll, "plate", (0, 0, .3), (1.0, .12, .6))
    teahouse(a, pv, coll, -9.6, -13.6, pi)
    # ---- 指示牌、导览图、贩卖机、垃圾箱、灯
    W.signpost(a, coll, -1.6, 5.2, .05, [("展望台", -1), ("ロープウェイ", 1), ("茶屋", -1)], 0, 2.5)
    W.signpost(a, coll, 1.2, -13.4, 0, [("ハイキングコース", 1), ("富士吉田", 1)], 0, 2.2)
    with a.at((-2.6, -8.2, .05), yaw=pi):
        for s in SIDES:
            a.b(s * .80 - .05, s * .80 + .05, -.02, .08, -.1, 1.85, "#6B5442", "wood", skip="b")
        a.b(-.86, .86, -.03, .02, .70, 1.72, "#8E6C4A", "wood", skip="")
        q = hills(a, -.80, .80, .76, 1.66, -.034)
        words(a, "天上山公園 案内図", (0, 1.56), .105, "#A62C25", y=q - .003)
        solid(a, coll, "map", (0, .02, .9), (1.8, .16, 1.9))
    vending(a, coll, -13.0, -4.4, pi / 2, "#C23A2B", .05)
    vending(a, coll, -13.0, -3.3, pi / 2, "#EDE8DA", .05)
    bins(a, coll, -13.05, -1.9, pi / 2, .05)
    for x, y in ((-6.4, 5.4), (-13.2, 1.2), (-.4, -6.6), (-6.6, -8.4), (-12.0, 14.6), (7.8, 14.6), (9.4, 6.4)):
        z = zd if y > 7 and x < 8 else .05
        tube(a, [(x, y, z - .3), (x, y, z + 2.55)], .042, "#35383A", "iron", 9)
        a.put(K.lathe([(.10, 0), (.10, .10), (.05, .14)], 10).move(x, y, z), "iron", "#35383A", .02)
        a.put(K.lathe([(.05, 0), (.15, .06), (.17, .20), (.13, .32), (.002, .37)], 12).move(x, y, z + 2.55), "lamp", "#FFF3D2", 0, smooth=True)
        solid(a, coll, "lamp", (x, y, z + 1.4), (.14, .14, 3.0))
        mark(a, coll, "lantern", (x, y, z + 2.7), 0, reach=7.0)
    shrubs(a, [(x, y, rx, ry, h, 0) for x, y, rx, ry, h in ((-13.9, 4.6, .6, .8, .75), (-13.9, 6.2, .6, .8, .7), (-14.6, -7.6, .6, .8, .7), (-4.4, -11.6, .8, .6, .7), (-3.0, -12.0, .8, .6, .75), (-1.2, -10.4, .8, .7, .7), (4.6, -8.6, .9, .6, .7), (7.4, -8.4, .9, .6, .75), (10.4, -8.2, .9, .6, .7), (13.6, -8.0, .8, .6, .7), (14.4, 7.6, .6, .8, .7), (9.4, 7.8, .6, .6, .6), (14.6, 12.4, .6, .8, .7))])
    BA.tufts(a, [(r.uniform(2.5, 15), r.uniform(-16.5, -8.8), 0.0, r.uniform(.8, 1.5)) for _ in range(40)] + [(r.uniform(9, 15.4), r.uniform(6.8, 15.2), 0.0, r.uniform(.8, 1.4)) for _ in range(26)], .20, ("#5F8E38", "#78A446", "#93B858"), 6)
    ob = a.close(coll, occ=.8, others=others)
    ob["roof"] = 90.0                                                            # 茶屋的屋顶站得住
    W.walkable(pv.close(coll, occ=.6, others=[ob, *others]), 1.7)
    t = Asm("TMP", 1833)
    for x, y, k, h in ((13.4, -13.6, "oak", 7.5), (6.4, -14.6, "larch", 8.5), (-14.4, -10.4, "oak", 6.0), (3.4, -16.4, "birch", 7.0)):
        W.tree(t, coll, k, x, y, 0.0, h)
    for x, y, z, w, kw in ((-4.9, 12.2, zd, pi, dict(pose="photo")), (-3.6, 12.0, zd, pi - .2, dict(pose="photo")), (-7.9, 13.9, zd, pi, {}), (2.6, 13.6, zd, pi + .2, dict(pose="photo")), (4.2, 11.4, zd, pi, {}), (-1.2, 1.0, .05, 1.8, dict(pose="walk")), (-6.4, -1.2, .05, pi - .4, dict(pose="walk")),
                           (-10.2, 1.4, .05, pi, dict(pose="photo")), (-8.2, -9.6, .05, 0, {}), (-9.8, -10.0, .05, .2, {}), (-9.4, -13.4, .06, pi, dict(role="keeper")), (-3.2, -6.4, .05, 0, {})):
        mark(t, coll, "folk", (x, y, z), w, **kw)


# ============================================================================ 远景剪影
def slab_(a, P, h, col):
    P = [A3(*p) for p in P]
    V = P + [p + UP * h for p in P]
    n = len(P)
    a.put(K.Piece(V, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]).box_uv(), "tone", col, .02, occ=0)


def gable_(a, x0, x1, y0, y1, ze, zr, col=RED, dx=0.0):
    ym = (y0 + y1) / 2
    V = [(x0, y0, ze), (x1, y0, ze + dx), (x1, y1, ze + dx), (x0, y1, ze), (x0, ym, zr), (x1, ym, zr + dx)]
    a.put(K.Piece(V, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)]).box_uv(), "tone", col, .02, occ=0)


def rope_low_far(coll):
    a = Asm("LOW_far", 1841)
    with a.at((0, 0, 0), yaw=yaw_in(LOW)):
        x0, x1, y0, y1 = HALL
        slab_(a, [(x0, y0, -1), (x1, y0, -1), (x1, y1, -1), (x0, y1, -1)], 4.4, WHITE)
        gable_(a, x0 - .8, x1 + .5, y0 - .85, y1 + .85, 3.18, 5.1)
        for s in SIDES:
            slab_(a, [(x1, s * 4.1 - .1, -.5), (6.6, s * 4.1 - .1, -.5), (6.6, s * 4.1 + .1, -.5), (x1, s * 4.1 + .1, -.5)], 1.6, WHITE)
            for q in (-1, 2.6, 6.5):
                slab_(a, [(q - .12, s * 4.1 - .12, 0), (q + .12, s * 4.1 - .12, 0), (q + .12, s * 4.1 + .12, 0), (q - .12, s * 4.1 + .12, 0)], 4.2 + (q + 4.6) * .46, WHITE)
        gable_(a, x1 + .15, 7.9, -4.55, 4.55, 4.2, 5.62, dx=12.55 * .462)
        slab_(a, [(-11, 4.7, -.4), (7.6, 4.7, -.4), (7.6, 9.4, -.4), (-11, 9.4, -.4)], .44, "#B9B2A2")
        slab_(a, [(-.1, 5.3, 0), (3.3, 5.3, 0), (3.3, 5.45, 0), (-.1, 5.45, 0)], 2.6, "#8FB6C4")
        slab_(a, [(x1, -.92, 0), (6.6, -.92, 0), (6.6, .92, 0), (x1, .92, 0)], 1.1, "#BDB6A8")
    a.close(coll, occ=0)


def rope_top_far(coll):
    a = Asm("TOP_far", 1842)
    x0, x1, hw = TR
    with a.at((0, 0, 0), yaw=yaw_in(TOP)):
        for y in SIDES:
            slab_(a, [(x0, y * hw - .15, -1), (x1, y * hw - .15, -1), (x1, y * hw + .15, -1), (x0, y * hw + .15, -1)], DECKZ + .7, WHITE)
            for z in (1.5, 4.2):
                a.b(x0 + 1, x1 - 1, y * (hw + .17) - .02, y * (hw + .17) + .02, z, z + 1.3, "#7F979D", "tone", j=0)
        slab_(a, [(x1 - .3, -hw, -1), (x1, -hw, -1), (x1, hw, -1), (x1 - .3, hw, -1)], DECKZ + .7, WHITE)
        a.b(x0 - .8, x1 + .8, -hw - .8, hw + .8, DECKZ - .35, DECKZ - .02, RED, "tone", j=0)
        for y in SIDES:
            a.b(x0 - .5, x1 + .5, y * (hw + .4) - .02, y * (hw + .4) + .02, DECKZ + .2, DECKZ + 1.1, "#E9E4D8", "tone", j=0)
        a.b(-14.5, -1.4, hw + .7, hw + 1.9, 0, DECKZ * .5, "#A6ABA9", "tone", j=0)
    u0, u1, v0, v1, zd = DK
    a.b(u0, u1, v0, v1, -1.0, zd, "#8F6E50", "tone", j=0)
    a.b(u0, u1, v1 - .15, v1 - .05, zd, zd + 1.1, "#6B4E3A", "tone", j=0)
    a.b(-13.6, 1.0, -8.7, 6.0, -.5, .03, "#B9B2A2", "tone", j=0)
    for s in SIDES:
        a.b(-4.2 + s * 1.42 - .15, -4.2 + s * 1.42 + .15, v0 - .9, v0 - .6, 0, 3.0, "#8E2B26", "tone", j=0)
        a.b(-4.2 + s * 1.42 - .2, -4.2 + s * 1.42 + .2, v0 - 1.35, v0 - .95, 1.45, 2.3, "#FBF6E8", "tone", j=0)
    a.b(-6.2, -2.2, v0 - .9, v0 - .6, 2.6, 2.85, "#8E2B26", "tone", j=0)
    with a.at((-9.6, -13.6, 0), yaw=pi):
        slab_(a, [(-3, -1.9, -.5), (3, -1.9, -.5), (3, 1.9, -.5), (-3, 1.9, -.5)], 3.2, WHITE)
        gable_(a, -3.6, 3.6, -2.9, 2.6, 2.45, 4.05)
    a.close(coll, occ=0)


# ============================================================================ 检查图与入口
VIEWS = {
    "ropecar": {"car": ((-5.2, -5.4, 2.6), (0, 0, 1.7), 34, (1200, 1000)), "carin": ((-1.35, -.55, 1.55), (1.7, .3, 1.35), 18, (1200, 900)), "carb": ((4.8, 5.2, 1.0), (0, 0, 1.6), 34, (1200, 1000)), "tower": ((22, -16, 24), (38, 0, 26), 28, (1000, 1200)), "portal": ((57, -15, 53), (71, 0, 52), 30, (1200, 1000)), "saddle": ((40.5, 5.5, 31.6), (38, 1.6, 30.2), 40, (1100, 900))},
    "rope_low": {"front": ((2.6, -17.5, 3.4), (1.6, 0, 3.0), 26, (1300, 900)), "photo": ((-9.0, -14.5, 1.8), (1.5, -1, 3.6), 24, (1300, 900)), "hall": ((5.3, 3.5, 1.7), (9.2, -2.4, 1.3), 18, (1300, 900)), "plat": ((3.6, .2, 2.0), (-6, -.2, 3.2), 18, (1300, 900)), "gate": ((6.2, -9.0, 1.65), (6.4, -4, 1.9), 26, (1200, 900)), "panel": ((-1.6, -9.4, 1.6), (-1.8, -5, 1.5), 30, (1200, 900)),
                 "back": ((6, 17, 6), (0, 0, 3), 28, (1300, 850)), "up": ((-17, -9, 9), (0, 0, 4.5), 30, (1300, 900)), "top": ((0, -1, 42), (0, 0, 0), 38, (1100, 1100)), "side": ((-4.0, -9.4, 2.4), (-3.0, 0, 4.4), 20, (1200, 1000))},
    "rope_top": {"front": ((-4.2, -1.8, 1.65), (-4.2, 14, 2.5), 26, (1300, 900)), "gate": ((-4.2, 2.6, 1.6), (-4.2, 9, 1.9), 30, (1000, 1200)), "bell": ((-6.6, 10.0, 1.9), (-4.2, 13.8, 1.8), 30, (1100, 1000)), "exit": ((-7.5, -4.5, 1.65), (3, 0, 3.0), 24, (1300, 900)), "tea": ((-6.2, -5.6, 1.65), (-9.8, -12, 1.5), 26, (1300, 900)), "statue": ((-8.4, .3, 1.5), (-10.2, 3.6, 1.0), 32, (1100, 900)),
                 "plat": ((3.2, .4, 1.75), (12, .9, 3.6), 18, (1300, 900)), "roof": ((12.5, -2.6, 8.4), (2.5, 6, 7.0), 22, (1300, 900)), "swing": ((8.8, 14.6, 2.0), (11.8, 9.2, 1.9), 24, (1100, 1000)), "stair": ((-2.4, -11.0, 2.2), (8, -5, 3.4), 24, (1300, 900)), "valley": ((30, -9, 3), (12, 0, 4), 34, (1300, 900)),
                 "air": ((-30, -30, 24), (0, 2, 1), 34, (1300, 900)), "back": ((-6, 34, 9), (0, 6, 2), 32, (1300, 850)), "top": ((0, -1, 56), (0, 0, 0), 36, (1100, 1100))},
}


def stage_line(site):
    """检查图：把钢索和停着的车厢也摆上（只在图里）。site 的场地坐标。"""
    tmp = K.ensure_coll("STAGE_line")
    yw = yaw_in(site)
    a = Asm("STAGE_rope", 5)
    off = 0.0 if site is LOW else RUN
    dz = 0.0 if site is LOW else -(TOP[2] - LOW[2])
    with a.at((0, 0, dz), yaw=yw):
        with a.at((-off, 0, 0)):
            s = np.linspace(ANCHOR, WHEEL_S, 120)
            for y in SIDES:
                for v, q, d in ((GAUGE, .025, 0), (GAUGE - .30, .013, -.06)):
                    a.put(K.tube(np.column_stack([s, np.full(120, y * v), rope_z(s) + d]), q, 6, caps=False), "iron", "#3E4244", 0, smooth=True)
    a.done(tmp, occ=0)
    A = K.ensure_coll("STAGE_car")
    car(A), door_(A), carriage(A)
    M0 = Matrix.Translation((0, 0, dz)) @ Matrix.Rotation(yw, 4, "Z")
    k = 0 if site is LOW else 1
    for y, turn in ((GAUGE, 0), (-GAUGE, pi)):
        st = STOP[k] if (y > 0) == (k == 0) else (20.0 if k == 0 else 70.0)
        zz = float(rope_z(st))
        M = M0 @ Matrix.Translation((st - off, y, 0)) @ Matrix.Rotation(turn, 4, "Z")
        for nm, T_ in (("CAR", Matrix.Translation((0, 0, zz - HANG))), ("HANGER", Matrix.Translation((0, 0, zz - HANG))), ("CARRIAGE", Matrix.Translation((0, 0, zz)) @ Matrix.Rotation(-math.atan(float(rope_slope(st))) * (1 if turn == 0 else -1), 4, "Y"))):
            o = bpy.data.objects.new("ST_" + nm, bpy.data.objects[nm].data)
            o.matrix_world = M @ T_
            tmp.objects.link(o)
        for s in SIDES:
            o = bpy.data.objects.new("ST_door", bpy.data.objects["DOOR"].data)
            o.matrix_world = M @ Matrix.Translation((s * (.375 + (.74 if st in STOP else 0)), -(CW / 2 - .085), zz - HANG)) @ Matrix.Rotation(0 if s > 0 else pi, 4, "Z")
            tmp.objects.link(o)
    if site is TOP:
        portal(A), wheel(A), swing(A)
        for nm, T_ in (("PORTAL", M0 @ Matrix.Translation((-off, 0, 0))), ("WHEEL", M0 @ Matrix.Translation((WHEEL_S - off, 0, ZF - .06))), ("SWING", Matrix.Translation((SWING[0], SWING[1], SWING[2])))):
            o = bpy.data.objects.new("ST_" + nm, bpy.data.objects[nm].data)
            o.matrix_world = T_
            tmp.objects.link(o)
    for o in list(A.objects):
        bpy.data.objects.remove(o)


def shots(n, coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    base = n.replace("_far", "")
    if base in ("rope_low", "rope_top"):
        W.SITES[base] = (0, 0, 0, (lambda x, y: -.02 - .5 * max(0, x - 16) * (base == "rope_top") - .3 * max(0, y - 16) * (base == "rope_top") + .75 * max(0, -x - 13) * (base == "rope_low")))
        W.backdrop(base)
        if base == n:
            W.stand_trees(coll)
            stage_line(LOW if base == "rope_low" else TOP)
        g = K.Geo()
        r = np.random.default_rng(3)
        for m in [o for o in coll.objects if o.name.startswith("MARK_folk")]:
            x, y, z = m.location
            g.add(K.lathe([(.18, 0), (.22, .6), (.19, 1.2), (.22, 1.36), (.08, 1.42)], 8).move(x, y, z), K.to_lin(["#E9E2D2", "#3F5F78", "#C98A52", "#4A4A48", "#8E3A34"][int(r.integers(5))]), 0, True)
            g.add(K.lathe([(.01, 1.40), (.11, 1.46), (.12, 1.56), (.01, 1.66)], 8).move(x, y, z), K.to_lin("#4A3A32"), 0, True)
        if g.n:
            g.to_object("STAGE_folk", K.ensure_coll("STAGE_line"), [PG.mat_vcol("MAT_STAGE_Prop")])
    only = [q for q in os.environ.get("M16_VIEWS", "").split(",") if q]
    for v, (eye, look, lens, res) in VIEWS[base].items():
        if (only and v not in only) or (not only and base != n and v not in ("front", "air", "up")):
            continue
        if n == "ropecar":
            for ob in coll.objects:
                ob.hide_render = {"car": 0, "carin": 0, "carb": 0}.get(v, 1) == (ob.name in ("CAR", "HANGER", "CARRIAGE", "DOOR")) if ob.type == "MESH" else True
            c = bpy.data.objects.get("CARRIAGE")
            c.location = (0, 0, HANG) if v.startswith("car") else (TOWER, GAUGE, float(rope_z(TOWER)))
            bpy.data.objects["DOOR"].location = (.375, -(CW / 2 - .085), 0) if v.startswith("car") else (0, 0, -99)
        k = float(os.environ.get("M16_SCALE", ".7"))
        K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, v)), eye, look, lens, tuple(int(q * k) for q in res), samples=int(os.environ.get("M16_SAMPLES", "10")))


def check(n, coll):
    """M16_CHECK=1：走一遍主要路线；量车厢、行走机构、索和棚顶之间的净空。"""
    c = lambda s, y, site: (lambda w: (s * cos(w) - y * sin(w), s * sin(w) + y * cos(w)))(yaw_in(site))
    if n == "rope_low":
        L = lambda s, y: c(s, y, LOW)
        W.ROUTES[n] = [("进站上车", 0, [L(-6.45, 8.8), L(-6.45, 1.6), L(-6.7, 0), L(-4.6, 0), L(1.0, 0), L(4.0, 0), L(4.0, .8)]), ("站前", 0, [L(-10, 6.2), L(-5, 6.0), L(-2, 7.6), L(6.8, 7.0)])]
    elif n == "rope_top":
        L = lambda x, y: c(x, y, TOP)
        q0 = TR[0] + 1.40 + 21 * .3 + 1.2 + 20 * .3
        W.ROUTES[n] = [("下车出站", 1.5, [L(SX(86), .8), L(SX(86), 0), L(SX(90.8), 0), L(-2.2, 0), L(1.0, 0), (-4.2, 2.0), (-4.2, 8.0), (-4.2, 11.8), (-1.6, 13.0), (6.8, 13.4)]), ("上屋顶", 0, [(-2, -6), L(q0 + 1.2, 5.7), L(q0, 5.7), L(TR[0] + .9, 5.7), L(TR[0] + .8, 3.8), L(TR[0] + 1.6, -3.0), L(TR[1], -3.0)]), ("茶屋", 0, [(-3, -4), (-6.2, -9.2), (-13.2, -10.9)]), ("石像秋千", 0, [(-6, 1.5), (-10.2, 1.9), (-3, .5), (-1.0, 5.6)])]
    else:
        return
    g = SH.helper("WALK", "check_ground", coll, V=[(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], F=[(0, 1, 2, 3)])          # 场地外沿和草地就是地形，这里垫一张平地代替
    W.verify(n, coll)
    bpy.data.objects.remove(g)


LIMIT = 170000


def main():
    names = K.argv() or ["ropecar", "rope_low", "rope_low_far", "rope_top", "rope_top_far"]
    K.stage(floor=None)
    use_mats()
    for n in names:
        coll = K.ensure_coll("AST_M16_" + n)
        globals()[n](coll)
        bpy.context.view_layer.update()
        for o in coll.objects:
            if o.type == "MESH":
                q = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", q)
                if not np.isfinite(q).all():
                    raise SystemExit("%s 有坏点" % o.name)
        if DRAFT:
            print("【%s】草稿 三角 %d" % (n, sum(K.tris_of(o) for o in coll.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_")))), flush=True)
        else:
            st = X.export(n, coll)
            print("【%s】三角 %d，bin %.2f MB" % (n, st["tris"], st["bytes"] / 1e6), flush=True)
            if st["bytes"] > (7e4 if n.endswith("_far") else 5e6):
                raise SystemExit("超了")
        if os.environ.get("M16_CHECK"):
            check(n, coll)
        if SHOT:
            shots(n, coll)
        for ob in list(coll.objects) + [o for o in bpy.data.objects if o.name.startswith(("STAGE_", "ST_"))]:
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
