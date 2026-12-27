"""网页端的草木：每株按骨架长枝，枝梢挂“枝片”（atlas.py 拍好的真枝叶），不再一片叶子一片叶子建面。
plants.py 的 bush / tree / vine 在 KAM_WEB=1 时转到这里；web_export.py 的 green 步骤把 CARDS 存成 green_*.bin。
单独跑：Blender -b --factory-startup -P green.py -- <输出目录>  → 外圈用的几种整树原型 trees.bin / trees.json"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

from kit import np_mesh, obj, spline, tube_mesh, use

CELL = {n: i for i, n in enumerate(['tobira0', 'tobira1', 'tobira2', 'tobira3', 'broad0', 'broad1', 'broad2', 'broad3', 'pine0', 'pine1', 'ivy', 'hyd', 'mop', 'lace', 'weed', 'susuki'])}
CARDS, SHADE = [], []                                                          # 枝片记录；给地面和墙烤遮蔽用的替身
UP = np.array([0, 0, 1.])
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def add(root, d, face, puff, L, W, cell, tint, depth, flex=.5):
    """root 枝条根部，d 向上长的方向，face 正面朝哪，puff 整株的蓬松法线，depth 0 在里头 1 在外面"""
    n = len(root)
    d = unit(np.asarray(d, float))
    face = np.asarray(face, float)
    face = unit(face - d * (face * d).sum(1, keepdims=True))
    b = lambda x, *s: np.broadcast_to(np.asarray(x, np.float32), (n, *s)).copy()
    CARDS.append(dict(root=b(root, 3), d=b(d, 3), face=b(face, 3), puff=b(unit(np.asarray(puff, float)), 3), L=b(L), W=b(W), cell=np.broadcast_to(np.asarray(cell, np.uint8), n).copy(), tint=b(tint, 3), depth=b(depth), flex=b(flex)))


def shade(loc, rad):
    SHADE.append((loc, rad))


def tone(r, n, base=(1, 1, 1), dv=.13, dh=.05):
    return np.asarray(base) * np.exp(r.normal(0, dv, (n, 1))) * np.exp(r.normal(0, dh, (n, 3)))


def pts(rad, n, r, rough, low):
    """团块表面均匀取点（按面积），带起伏"""
    v = unit(r.normal(size=(int(n * 3) + 40, 3)))
    v = v[v[:, 2] > low][:n]
    f, a = r.normal(size=(6, 3)) * 2.1, r.uniform(0, 6.28, 6)
    k = 1 + rough * np.sin(v @ f.T + a).sum(1) / 2.6
    R_ = np.asarray(rad, float)
    return v * R_ * k[:, None], unit(v / R_)


def bush(name, loc, rad, m, seed, rough=.3, low=-.6, kind=None):
    """灌木、绿篱：外层枝片贴着轮廓错落地盖，几根探头的长枝，里面一层暗的挡住视线"""
    r = np.random.default_rng(seed)
    rad = np.asarray(rad, float) * r.uniform(.94, 1.06, 3)
    kind = kind or ('tobira' if m == 'leaf_shrub' else 'mix')
    s = float(np.clip(.42 * np.mean(rad) ** .35, .30, .52))
    area = 4 * math.pi * ((rad[0] * rad[1]) ** 1.6 / 3 + (rad[1] * rad[2]) ** 1.6 / 3 + (rad[0] * rad[2]) ** 1.6 / 3) ** (1 / 1.6)
    n = max(14, int(area * 1.55 / (s * s * .62)))
    p, nn = pts(rad, n, r, rough * .8, low)
    n = len(p)
    loc = np.asarray(loc, float)
    base = tone(r, 1, (1, 1, 1), .10, .05)[0]                                   # 每丛自己的绿
    def cells(k):
        a = r.integers(0, 4, k) + CELL['tobira0']
        b = r.integers(0, 4, k) + CELL['broad0']
        return a if kind == 'tobira' else b if kind == 'broad' else np.where(r.random(k) < .35, a, b)
    face = unit(nn + r.normal(0, .42, (n, 3)) + UP * .12)
    t = UP - face * face[:, 2:3]
    d = unit(t + r.normal(0, .55, (n, 3)) + nn * .30)
    L = s * r.uniform(.82, 1.22, n)
    q = loc + p * r.uniform(.84, 1.0, (n, 1))
    add(q - d * L[:, None] * .5, d, face, nn + UP * .25, L, L * r.uniform(.9, 1.08, n), cells(n), base * tone(r, n), np.clip(.80 + p[:, 2] / rad[2] * .25, .45, 1), .45)
    k = n // 2                                                                 # 里层：大、暗
    i = r.permutation(n)[:k]
    f2 = unit(nn[i] + r.normal(0, .35, (k, 3)))
    d2 = unit(UP - f2 * f2[:, 2:3] + r.normal(0, .5, (k, 3)))
    L2 = s * r.uniform(1.15, 1.5, k)
    add(loc + p[i] * r.uniform(.50, .74, (k, 1)) - d2 * L2[:, None] * .5, d2, f2, nn[i] + UP * .2, L2, L2, cells(k), base * tone(r, k, (.62, .66, .60)), .18, .2)
    k = max(3, n // 9)                                                         # 探头的枝
    i = r.permutation(np.flatnonzero(nn[:, 2] > -.1))[:k]
    k = len(i)
    d3 = unit(nn[i] * .8 + UP * .7 + r.normal(0, .35, (k, 3)))
    L3 = s * r.uniform(.9, 1.35, k)
    add(loc + p[i] * .86, d3, np.cross(d3, r.normal(size=(k, 3))), nn[i] + UP * .4, L3, L3 * .92, cells(k), base * tone(r, k, (1.08, 1.10, .98)), 1., .9)
    shade(loc, rad * .78)


def branch(p, d, L, bend, r, n=5, wob=.05):
    """一根枝：从 p 沿 d 长 L，朝 bend 慢慢弯"""
    P, q, v = [p], np.array(p, float), unit(np.asarray(d, float))
    for i in range(n):
        v = unit(v + np.asarray(bend) / n + r.normal(0, wob, 3))
        q = q + v * L / n
        P.append(q.copy())
    return np.array(P)


def along(P, t):
    f = t * (len(P) - 1); i = min(int(f), len(P) - 2)
    return P[i] + (P[i + 1] - P[i]) * (f - i), unit(P[i + 1] - P[i])


def limb(par, t, ang, roll):
    """在父枝 t 处岔出去的方向：离父枝 ang 弧度，绕着转 roll"""
    p, a = along(par, t)
    b = unit(np.cross(a, (.13, .31, .94)))
    return p, a * math.cos(ang) + (b * math.cos(roll) + np.cross(a, b) * math.sin(roll)) * math.sin(ang)


def tree(loc, H, seed, kind='broad', full=1.):
    """整棵树：干、主枝、次枝都是真的弯管，梢头挂枝片。返回木头的管子"""
    r = np.random.default_rng(seed)
    loc = np.asarray(loc, float)
    T, W, tips, heads = [], [], [], []
    ga = 2.39996
    if kind == 'pine':                                                         # 黑松：干弯，枝平着伸，一层层托着针叶
        tr = branch((0, 0, 0), (r.normal(0, .25), r.normal(0, .25), 1), H * .55, (r.normal(0, .5), r.normal(0, .5), .5), r, 7, .10)
        tr = np.vstack([tr, branch(tr[-1], unit(tr[-1] - tr[-2]), H * .42, (r.normal(0, .5), r.normal(0, .5), .8), r, 6, .12)[1:]])
        T.append(tr), W.append(np.interp(np.linspace(0, 1, len(tr)), [0, .1, 1], [.040 * H, .028 * H, .007 * H]))
        for i in range(17):
            t = .34 + .62 * (i / 16) ** .9
            p, d = limb(tr, t, 1.35 - .5 * t, i * ga + r.uniform(-.4, .4))
            L = H * (.40 * (1 - t) ** .6 + .10) * r.uniform(.75, 1.15)
            b1 = branch(p, d, L, (0, 0, .45), r, 5, .09)
            T.append(b1), W.append(np.linspace(.011 * H, .004 * H, len(b1)))
            for j in range(7):
                q, e = limb(b1, .30 + .70 * j / 6, r.uniform(.5, .95), j * 3.14 + r.uniform(-.6, .6))
                e = unit(e * (1, 1, .35) + (0, 0, .28))
                tips.append((q, e, 1.))
        s = .098 * H ** .55 * 2.35
    else:
        lean = (r.normal(0, .16), r.normal(0, .16), 1)
        tr = branch((0, 0, 0), lean, H * .62, (r.normal(0, .3), r.normal(0, .3), .3), r, 7, .06)
        T.append(tr), W.append(np.interp(np.linspace(0, 1, len(tr)), [0, .08, 1], [.026 * H, .017 * H, .007 * H]))
        for i in range(9):
            t = .36 + .64 * i / 8
            p, d = limb(tr, t, 1.15 - .65 * t, i * ga + r.uniform(-.3, .3))
            L = H * (.46 - .20 * abs(t - .50) * 2) * r.uniform(.8, 1.12)
            b1 = branch(p, d, L, (0, 0, .55), r, 5, .10)
            T.append(b1), W.append(np.linspace(.0095 * H, .003 * H, len(b1)))
            heads.append((b1[-1] * .72 + b1[-3] * .28, L * .52))
            for j in range(6):
                q, e = limb(b1, .28 + .72 * j / 5, r.uniform(.55, 1.0), j * ga + r.uniform(-.4, .4))
                l2 = L * (.42 - .14 * j / 5) * r.uniform(.8, 1.15)
                b2 = branch(q, e, l2, (0, 0, .3), r, 3, .12)
                T.append(b2), W.append(np.linspace(.0042 * H, .0018 * H, len(b2)))
                for k in range(4):
                    a, b = limb(b2, .30 + .70 * k / 3, r.uniform(.4, .95), k * ga + r.uniform(-.5, .5))
                    tips.append((a, b, 1.))
        heads.append((tr[-1] + (0, 0, .03 * H), .20 * H))
        s = .70 * (H / 6) ** .4
    if full < 1:
        tips = [tips[i] for i in sorted(r.permutation(len(tips))[:int(len(tips) * full)])]
        s /= full ** .42 * .95
    P, D = np.array([t[0] for t in tips]), np.array([t[1] for t in tips])
    n = len(P)
    lo, hi = P.min(0), P.max(0)
    c, R_ = (lo + hi) / 2 - (0, 0, (hi[2] - lo[2]) * .12), (hi - lo) / 2 + 1e-3
    out = (P - c) / R_
    depth = np.clip(np.linalg.norm(out, axis=1) * 1.05 + .18 * out[:, 2], .12, 1)
    puff = unit(out / R_ + UP * .18)
    base = tone(r, 1, (.92, .96, .90) if kind == 'pine' else (.90, .97, .88), .12, .06)[0]
    if kind == 'pine':
        for a in range(2):
            d = unit(D + r.normal(0, .22, (n, 3)) + UP * (.10 + .35 * a))
            f = unit(UP * 1.0 + D * -.25 + r.normal(0, .35, (n, 3))) if a == 0 else np.cross(d, r.normal(size=(n, 3)))
            L = s * r.uniform(.8, 1.15, n)
            add(loc + P - d * L[:, None] * .22, d, f, puff, L, L, r.integers(0, 2, n) + CELL['pine0'], base * tone(r, n, (1, 1, 1), .12, .05), depth, .3)
    else:
        d = unit(D * .9 + puff * .5 + r.normal(0, .30, (n, 3)))
        f = unit(puff * .9 + r.normal(0, .55, (n, 3)) + UP * .25)
        L = s * r.uniform(.80, 1.2, n)
        add(loc + P - d * L[:, None] * .30, d, f, puff, L, L * r.uniform(.9, 1.1, n), r.integers(0, 4, n) + CELL['broad0'], base * tone(r, n, (1, 1, 1), .13, .06), depth, .55)
        for q, R0 in heads:                                                    # 每根主枝顶着一团叶子，团与团之间露得出天
            ra = np.array([R0, R0, R0 * .72]) * r.uniform(.88, 1.12, 3)
            m = max(7, int(4 * math.pi * R0 * R0 * .85 / (s * s * .55)))
            p, nn = pts(ra, m, r, .35, -.55)
            m = len(p)
            o2 = (q + p - c) / R_
            dp = np.clip(np.linalg.norm(o2, axis=1) + .30 * nn[:, 2], .12, 1)
            pf = unit(o2 / R_ * .5 + nn * .8 + UP * .25)
            f = unit(nn + r.normal(0, .45, (m, 3)))
            d = unit(UP - f * f[:, 2:3] + r.normal(0, .6, (m, 3)) + nn * .35)
            L = s * r.uniform(.82, 1.25, m)
            add(loc + q + p * r.uniform(.72, 1, (m, 1)) - d * L[:, None] * .5, d, f, pf, L, L, r.integers(0, 4, m) + CELL['broad0'], base * tone(r, m, (1, 1, 1), .13, .06), dp, .5)
    shade(loc + c, R_ * .72)
    return [t + loc for t in T], W


def wood(T, W, name='树干'):
    """粗细渐变的管子；远处的细枝边数少"""
    obs = [tube_mesh(name, [t], w, 8 if np.max(w) > .06 else 5 if np.max(w) > .02 else 3) for t, w in zip(T, W)]
    V, F, k = [], [], 0
    for me in obs:
        a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a)
        V.append(a.reshape(-1, 3)); F += [tuple(v + k for v in f.vertices) for f in me.polygons]; k += len(me.vertices)
        bpy.data.meshes.remove(me)
    return obj(name, np_mesh(name, np.concatenate(V), F), 'bark')


def vine(starts, down, seed, out, dens):
    """贴墙的常春藤：一片片叶丛交叠，下沿参差"""
    r = np.random.default_rng(seed)
    S = np.asarray(starts, float)
    if not len(S): return
    out = unit(np.asarray(out, float))
    n = max(8, int(len(S) * dens / 24 * 1.5 * max(down, .3)))
    p = S[r.integers(0, len(S), n)]
    fall = down * np.clip(np.abs(r.normal(0, .55, n)), 0, 1.35)
    side = unit(np.cross(out, UP))
    p = p + side * r.normal(0, .06, (n, 1)) - UP * fall[:, None] + out * r.uniform(.02, .10, (n, 1))
    L = r.uniform(.30, .62, n) * (1.1 - .35 * fall / (down * 1.35))
    a = r.normal(0, .45, n)
    d = UP * np.cos(a)[:, None] + side * np.sin(a)[:, None]
    f = out + r.normal(0, .20, (n, 3))
    add(p - d * L[:, None] * .5, d, f, out + UP * .25, L, L, CELL['ivy'], tone(r, n, (1, 1.02, .95), .14, .05), r.uniform(.55, 1, n), .12)


def hydrangea(loc, R0, seed, hue):
    """一丛绣球：大叶成层，花球朝外朝上，同一丛里颜色有深有浅"""
    r = np.random.default_rng(seed)
    loc = np.asarray(loc, float)
    rad = np.array([R0, R0 * .95, R0 * .78])
    n = int(62 * (R0 / .6) ** 1.6)
    p, nn = pts(rad, n, r, .18, -.35)
    n = len(p)
    f = unit(nn * .8 + UP * .55 + r.normal(0, .30, (n, 3)))
    d = unit(UP - f * f[:, 2:3] + nn * .45 + r.normal(0, .45, (n, 3)))
    L = r.uniform(.34, .50, n)
    add(loc + p * r.uniform(.72, .98, (n, 1)) - d * L[:, None] * .5, d, f, nn + UP * .4, L, L, CELL['hyd'], tone(r, n, (1, 1, 1), .13, .05), np.clip(.7 + p[:, 2] / rad[2] * .3, .35, 1), .5)
    k = n // 2
    add(loc + p[:k] * .55 - d[:k] * .3, d[:k], f[:k], nn[:k] + UP * .3, .58, .58, CELL['hyd'], tone(r, k, (.55, .60, .52)), .15, .2)
    m = int(24 * (R0 / .6) ** 1.7)
    q, nq = pts(rad * 1.04, m, r, .15, .0)
    m = len(q)
    COL = {'blue': (.34, .47, .98), 'violet': (.56, .42, .93), 'pink': (.95, .46, .72), 'white': (.93, .97, .94)}
    alt = {'blue': 'violet', 'violet': 'blue', 'pink': 'violet', 'white': 'blue'}[hue]
    k = r.random((m, 1)) * .65
    c = np.asarray(COL[hue]) * (1 - k) + np.asarray(COL[alt]) * k
    s = r.uniform(.19, .29, m)
    lace = r.random(m) < .14
    add(loc + q + nq * .05 - UP * s[:, None] * .5, np.tile(UP, (m, 1)), nq * (1, 1, .2) + (.01, .02, 0), nq + UP * .4, s, s, np.where(lace, CELL['lace'], CELL['mop']), c * np.exp(r.normal(0, .10, (m, 1))) * .92, 1., .8)
    shade(loc, rad * .8)


def clump(loc, h, seed, what='weed', n=3):
    """一丛野草或芒草：几片交叉立着"""
    r = np.random.default_rng(seed)
    a = r.uniform(0, 3.14) + np.arange(n) * math.pi / n + r.normal(0, .2, n)
    f = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    d = np.tile(UP, (n, 1)) + r.normal(0, .12, (n, 3))
    L = h * r.uniform(.85, 1.15, n)
    add(np.asarray(loc, float) + r.normal(0, .05, (n, 3)) * (1, 1, 0) - UP * .03, d, f, f * .3 + UP, L, L * r.uniform(.8, 1.0, n), CELL[what], tone(r, n, (1, 1, .95), .14, .06), .9, 1.)


def collect():
    return {k: np.concatenate([c[k] for c in CARDS]) for k in CARDS[0]}


def pack_cards(C, sky, lamp, order=None):
    """36 字节一条：根部 3×f32、方向+格号、正面+深度、蓬松法线+随机、长宽 2×u16（/8 米）、色+天光、灯光+柔软度"""
    n = len(C['L'])
    o = np.arange(n) if order is None else order
    i8 = lambda v: np.round(np.clip(v, -1, 1) * 127).astype(np.int8)
    u8 = lambda v: np.round(np.clip(v, 0, 1) * 255).astype(np.uint8)
    B = np.zeros(n, np.dtype([('p', '<f4', 3), ('d', 'i1', 3), ('cell', 'u1'), ('f', 'i1', 3), ('depth', 'u1'), ('puff', 'i1', 3), ('rnd', 'u1'), ('s', '<u2', 2), ('tint', 'u1', 3), ('sky', 'u1'), ('lamp', 'u1', 3), ('flex', 'u1')]))
    B['p'], B['d'], B['cell'], B['f'], B['depth'], B['puff'] = C['root'], i8(C['d']), C['cell'], i8(C['face']), u8(C['depth']), i8(C['puff'])
    B['rnd'] = np.random.default_rng(5).integers(0, 256, n)
    B['s'] = np.round(np.clip(np.stack([C['L'], C['W']], 1) / 8, 0, 1) * 65535)
    B['tint'], B['sky'], B['lamp'], B['flex'] = u8(C['tint'] / 2), u8(np.sqrt(np.clip(sky / 1.6, 0, 1))), u8(np.sqrt(np.clip(lamp / 6, 0, 1))), u8(C['flex'])
    return B[o]


if __name__ == '__main__':
    import kit
    import mats  # noqa
    out = sys.argv[sys.argv.index('--') + 1]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    kit.reset(), use('原型')
    meta, blob = [], b''
    for name, kind, H, seed, full in (('阔叶甲', 'broad', 6.8, 3, .30), ('阔叶乙', 'broad', 8.8, 8, .30), ('阔叶丙', 'broad', 5.4, 14, .30), ('黑松甲', 'pine', 7.6, 5, .62), ('黑松乙', 'pine', 9.4, 21, .62), ('灌丛', 'bush', 2.2, 9, 1)):
        CARDS.clear()
        V = np.zeros((0, 3), np.float32); F = np.zeros(0, np.uint16); N = V
        if kind == 'bush':
            bush('灌丛', (0, 0, .9), (1.7, 1.4, 1.1), 'leaf_dark', seed, .4, -.7)
        else:
            T, W = tree((0, 0, 0), H, seed, kind, full)
            keep = [i for i in range(len(T)) if np.max(W[i]) > .0105 * H]          # 次枝交给枝片，整树原型要省面
            me = wood([T[i] for i in keep], [W[i] for i in keep]).data
            me.calc_loop_triangles()
            V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
            N = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
            F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', F); F = F.astype(np.uint16)
        C = collect()
        if kind == 'bush':
            i = np.random.default_rng(2).permutation(len(C['L']))[:130]
            C = {k: v[i] for k, v in C.items()}; g = 1.7
            C['root'] -= C['d'] * C['L'][:, None] * (g - 1) * .5; C['L'] *= g; C['W'] *= g
        n = len(C['L'])
        rec = pack_cards(C, 1.0 * (.35 + .65 * C['depth']), np.zeros((n, 3)), np.random.default_rng(1).permutation(n)).tobytes()
        parts = [V.astype('<f4').tobytes(), N.astype('<f4').tobytes(), F.astype('<u2').tobytes(), rec]
        parts = [p + b'\0' * (-len(p) % 4) for p in parts]
        meta.append(dict(name=name, kind=kind, h=H, at=len(blob), nv=len(V), ni=len(F), nc=n)); blob += b''.join(parts)
        print(name, '枝片', n, '木头面', len(F) // 3)
    open(os.path.join(out, 'trees.bin'), 'wb').write(blob)
    json.dump(meta, open(os.path.join(out, 'trees.json'), 'w'), ensure_ascii=False)
    print('trees.bin', len(blob) // 1024, 'KB')
