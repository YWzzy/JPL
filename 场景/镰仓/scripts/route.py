"""道口 → 行合桥这一路的走向和高程。数据来自 data/（国土地理院 DEM1A/5A、矢量瓦片，见参考说明），这里只做取样和拼接。
坐标同全局：u 向西、v 朝海、z 从道口轨顶算起。a（高校前）保留原来按实拍搭的样子，往东 60 多米内过渡到地图上的真实走向。"""
import json
import math
import os

import numpy as np

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
DEM, MAP = json.load(open(os.path.join(D, 'dem.json'))), json.load(open(os.path.join(D, 'map.json')))
SEA = -10.1
B_SHIFT = (-529.1, 31.5, -3.15)                                                # 七里滨那片（yukiai.py）原来搭在 u=-262，整体平移到真实位置：路口对行合橋
A_END, B_END = -84., -715.                                                    # 中间这段从 a 的东边到 b 的西边


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def table(pts, w=0):
    """折线 → 函数；w 是抹圆转折的半宽"""
    p = np.array(sorted(pts), float)
    if not w:
        return lambda u: np.interp(u, p[:, 0], p[:, 1])
    k = np.linspace(-1, 1, 9)
    g = (1 - k * k); g /= g.sum()
    return lambda u: sum(gi * np.interp(np.asarray(u, float) + ki * w, p[:, 0], p[:, 1]) for ki, gi in zip(k, g))


_c = table([p for p in MAP['road134'] if p[0] < 60], 22)
_near = lambda u: smooth(-150, A_END, u)                                       # 1 在 a，0 在真实走向
_east = lambda u: smooth(-640, B_END, u)                                       # 1 在 b
_hw = table([(-920, 3.6), (-745, 3.6), (-700, 3.4), (-480, 3.4), (-400, 3.1), (160, 3.1)], 20)
_rz = table([(160, 0), (-84, 0), (-180, -.3), (-260, -.5), (-300, -.7), (-370, -.9), (-410, -1.1), (-440, -1.3), (-470, -1.6), (-510, -2.2), (-550, -2.7), (-590, -3.05), (-650, -3.2), (-715, -3.15), (-920, -3.15)], 14)
RAIL = [(160, 0), (-84, 0), (-150, -2.1), (-207, -2.9), (-225, -3.0), (-257, -4.2), (-280, -9.5), (-300, -15.3), (-311, -15.3), (-334.6, -10.6), (-355, -2.9), (-365, -1.4), (-399, 1.0), (-440, -.4), (-490, -4.2), (-567, -12.6), (-605, -18.6), (-643, -23.8), (-668, -31.2), (-694, -44.4), (-713, -56), (-736, -71.4), (-759, -83), (-784, -81.3)]
RAIL2 = [(-222, -3.0), (-240, -5.6), (-257, -7.9), (-280, -14.0), (-300, -18.5), (-317, -17.2), (-330, -12.6), (-338, -9.4)]      # 会车区的第二股
_rv, _rv2 = table(RAIL, 9), table(RAIL2, 6)
_rlz = table([(160, 0), (-120, 0), (-160, -.15), (-220, -.35), (-300, -.5), (-345, -.45), (-380, -.2), (-440, .05), (-480, .45), (-520, .8), (-560, .95), (-600, .85), (-660, .6), (-690, .25), (-720, -.5), (-800, -1.2)], 12)
_sh = table([(160, 61.4), (-84, 61.4), (-160, 58), (-250, 58), (-350, 63), (-450, 73), (-500, 78), (-600, 82.5), (-650, 85), (-715, 92.9), (-920, 92.9)], 16)
_ft = table([(160, -8.0), (-84, -8.0), (-150, -7.1), (-480, -7.0), (-715, -6.75), (-920, -6.75)], 16)

road_c = lambda u: _c(u) * (1 - _near(u)) * (1 - _east(u)) + 6.9 * _near(u) + 38.4 * _east(u)      # 134 号中心线
road_hw = _hw                                                                                      # 车道半宽
road_z = _rz
wall_v = lambda u: road_c(u) + road_hw(u) + 3.12                               # 海堤外皮；步道就在它和车道之间
shore_v = _sh                                                                  # 平均水边线
rail_v, rail2_v, rail_z = _rv, _rv2, _rlz
lane_v = table(MAP['lane'], 10)                                                # 铁路边通往七里ヶ浜駅的小巷


def sand_z(u, v):
    """沙滩：堤脚往外先缓后陡，过了水边线继续往下"""
    w, s = wall_v(u), shore_v(u)
    t = (np.asarray(v, float) - w) / (s - w)
    z = _ft(u) + (SEA - _ft(u)) * np.interp(t, [0, .06, .56, .93, 1.], [0, 0, .286, .905, 1.])
    return np.where(t > 1, SEA - np.maximum(np.asarray(v, float) - s, 0) * .055, z) + .07 * np.sin(np.asarray(u) * .21 + np.asarray(v) * .13)


def grid(g, u, v):
    a = np.array(g['z'], float).reshape(g['nv'], g['nu']) / 10
    x, y = np.clip((np.asarray(u, float) - g['u0']) / g['s'], 0, g['nu'] - 1.001), np.clip((np.asarray(v, float) - g['v0']) / g['s'], 0, g['nv'] - 1.001)
    i, j = x.astype(int), y.astype(int)
    p, q = x - i, y - j
    a = np.where(a < -90, -9.5, a)
    return (a[j, i] * (1 - p) + a[j, i + 1] * p) * (1 - q) + (a[j + 1, i] * (1 - p) + a[j + 1, i + 1] * p) * q


def dem(u, v):
    """实测地面；-90 以里用 4 米一格的，再往山里用 20 米的"""
    k = smooth(-88, -80, v)
    return grid(DEM['near'], u, v) * k + grid(DEM['wide'], u, v) * (1 - k)


def buildings(u0, u1, v0=-64., v1=60.):
    return [b for b in MAP['buildings'] if u0 <= b[0] < u1 and v0 < b[1] < v1]


def dump(path):
    """给网页端：每 4 米一行的走向表 + 高程 + 建筑轮廓"""
    U = np.arange(-1000, 201, 4.)
    T = np.stack([road_c(U), road_hw(U), road_z(U), wall_v(U), shore_v(U), _ft(U), rail_v(U), rail_z(U)], 1)
    B = [[b[0], b[1], b[2], b[3], b[4], b[6]] for b in MAP['buildings'] if b[2] * b[3] > 24]
    json.dump(dict(note=DEM['note'], u0=-1000, s=4, cols=['c', 'hw', 'z', 'wall', 'shore', 'foot', 'rail', 'railz'], t=[[round(float(x), 2) for x in r] for r in T], near=DEM['near'], wide=DEM['wide'], foot=B), open(path, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    import sys
    for u in (-84, -120, -200, -300, -400, -500, -600, -700, -780):
        print(u, 'c %.1f hw %.1f z %.2f wall %.1f shore %.1f rail %.1f z %.2f' % tuple(float(f(u)) for f in (road_c, road_hw, road_z, wall_v, shore_v, rail_v, rail_z)), 'dem -12:%.1f -30:%.1f' % (dem(u, -12), dem(u, -30)))
    if len(sys.argv) > 1:
        dump(sys.argv[1]); print(os.path.getsize(sys.argv[1]) // 1024, 'KB')
