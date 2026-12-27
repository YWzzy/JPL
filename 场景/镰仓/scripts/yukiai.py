"""七里滨·行合桥路口：按实拍做的几家店。中心在道口东边，本地坐标 x = X0（地图比例 1:4 换算过来的位置）。
  便利店（米色板墙、灰蓝女儿墙、折板屋面、立柱招牌）、白色露台咖啡店（锈水、长霉雨篷、蓝框玻璃门、锈栏杆木露台）、
  米色木板的住宅、海边平台上的绿瓦四坡顶餐厅、134 号的左转红车道和行合桥路口。店名都是虚构的。
"""
import math

import bpy
import numpy as np

import crossing
import jhouse  # noqa
import land
import mats  # noqa
from jhouse import House
from kit import *
from kit import G, R, RN, WEB
from town import smooth
import route as rt

X0 = -262.0                                                                     # 搭的时候的坐标；真实位置在 770 米外，由 rt.B_SHIFT 整体平移过去（web_export.py、shot.py）
OPEN = ('便利店', '露台咖啡', '米色木板宅')                                        # 能走进去的三栋由 rooms.py 出，这里网页版不再搭
W = lambda x: X0 + x


@mat
def line_white():
    g = G('标线白')
    n = g.noise(24, 5, .7)
    return g.out(g.bsdf(g.mix(g.ss(n, .52, .66), '#c4c2ba', '#77746e'), .7))


@mat
def line_orange():
    g = G('标线橙')
    n = g.noise(24, 5, .7)
    return g.out(g.bsdf(g.mix(g.ss(n, .52, .66), '#c8701f', '#7a6350'), .7))


def gz(x, y):
    """这一带的地面高度（x 是相对 X0 的）：海侧平，陆侧缓升"""
    side = smooth(6, 9, x) * smooth(17, 14, x)                              # 往北的小路
    up = max(0, -y - 16)
    z = up * .10 + smooth(20, 46, -y) * 5.0
    return z * (1 - .35 * side) + .06 * smooth(0, -3, y)


def paint(pts, m='line_white', z=.012):
    V = [(W(x), y, gz(x, y) + z) for x, y in pts]
    me = bpy.data.meshes.new('标线')
    a = sum(V[i][0] * V[(i + 1) % len(V)][1] - V[(i + 1) % len(V)][0] * V[i][1] for i in range(len(V)))
    me.from_pydata(V, [], [tuple(range(len(V))) if a > 0 else tuple(range(len(V)))[::-1]])
    obj('标线', me, m, smooth=False)


def stripe(a, b, w, m='line_white'):
    a, b = np.array(a, float), np.array(b, float)
    n = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * w / 2
    paint([tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)], m)


def road():
    use('七里滨地面')
    z = lambda x, y: gz(x - X0, y) - .02 + .004 * math.sin(x * 1.7 + y)
    land.grid('路面七里滨', np.arange(W(-76), W(76.1), 1.0), np.arange(-62, 10.6, 1.0), z, 'asphalt_old')
    land.grid('路面行车道', np.arange(W(-76), W(76.1), 1.5), np.arange(2.4, 10.5, .9), lambda x, y: z(x, y) + .012, 'asphalt_plain')
    for a, b in ((-76, 7.6), (15.6, 76)):
        slab('海侧步道陆', [(W(a), 0.2), (W(b), 0.2), (W(b), 2.3), (W(a), 2.3)], .12, .35, 'seawalk', .015)
        land.curb('七里滨路沿', [(W(a), 2.34), (W(b), 2.34)], .13, .15, .8, lambda x, y: 0.)
    slab('海侧步道七里滨', [(W(-76), 10.4), (W(76), 10.4), (W(76), 13.0), (W(-76), 13.0)], .10, .4, 'seawalk', 0)
    land.curb('七里滨路沿', [(W(-72), 10.36), (W(72), 10.36)], .13, .16, .8, lambda x, y: 0.)
    # 标线：外侧线、橙中线、红色左转道、斑马线、停止线
    for a, b in ((-72, 5), (19, 72)):
        stripe((a, 2.95), (b, 2.95), .14), stripe((a, 9.95), (b, 9.95), .14)
    paint([(-34, 5.25), (-28, 4.75), (-1, 4.75), (-1, 7.4), (-28, 7.4), (-34, 6.6)], 'asphalt_red', .008)
    stripe((-34, 5.25), (-28, 4.75), .13), stripe((-28, 4.75), (-1, 4.75), .13), stripe((-34, 6.9), (-1, 7.5), .11, 'line_orange'), stripe((-72, 6.5), (-34, 6.5), .11, 'line_orange'), stripe((19, 6.5), (72, 6.5), .11, 'line_orange')
    for x in (-22, -12):
        stripe((x - 2.2, 6.05), (x + 1.2, 6.05), .16), paint([(x + 1.0, 5.65), (x + 2.2, 6.05), (x + 1.0, 6.45)]), stripe((x + .1, 6.05), (x + .9, 5.4), .16)
    stripe((-.6, 4.8), (-.6, 9.9), .32), stripe((19, 3.0), (19, 6.4), .32), stripe((8.2, -1.2), (11.6, -1.2), .32)
    for i in range(8):
        y = 2.75 + i * .92
        paint([(1.0, y), (4.6, y), (4.6, y + .45), (1.0, y + .45)])
    for i in range(7):
        x = 8.0 + i * 1.02
        paint([(x, -.9), (x + .48, -.9), (x + .48, 1.9), (x, 1.9)])
    for i in range(7):                                                        # 店前停车位
        stripe((-15.2 + i * 2.55, -1.9), (-15.2 + i * 2.55, -6.4), .10)
    stripe((11.8, -3), (11.8, -40), .11)
    for x in (7.9, 15.4):
        land.curb('七里滨路沿', [(W(x), -2.2), (W(x), -44)], .13, .15, .8, lambda x_, y: gz(x_ - X0, y))
    for x, y in ((-6, 3.9), (13, 4.4), (5.6, -9)):
        o = cyl('井盖七', .31, .012, (W(x), y, gz(x, y) - .002), 'steel_black', n=32)


def coast():
    use('七里滨海堤')
    for x in np.arange(-72, 72, 2.0):
        if not 27.5 < x + 1 < 46.5 and not .5 < x + 1 < 5:
            box('海堤压顶', (1.985, .36, .24), (W(x + 1), 13.15, .20), 'concrete_dark', .018)
    slab('海堤顶', [(W(-72), 12.9), (W(72), 12.9), (W(72), 13.42), (W(-72), 13.42)], .08, .3, 'concrete_dark', 0)
    foot = -7.45 - rt.B_SHIFT[2]                                               # 真实路面比道口低 3 米多，堤脚跟着沙面走
    land.seawall(W(-72), W(72), 13.36, 13.98, foot, joint=7.2)
    for x in np.arange(-71, 72, 2.4):                                          # 竖肋
        box('海堤肋', (.22, .30, 4.4), (W(x), 13.66, foot / 2), 'seawall_c', .02, (math.radians(8.2), 0, 0))
    base = join('钢索柱', [box('柱', (.20, .20, .86), (0, 0, .43), 'balustrade', .025)] + [box('索夹', (.05, .23, .035), (0, 0, z), 'galv', .006) for z in (.30, .45, .60, .75)])
    ps = [x for x in np.arange(-70.5, 72, 3.0) if not 27 < x < 47 and not 0 < x < 19]
    for x in ps:
        dup(base, (W(x), 12.8, .10))
    bpy.data.objects.remove(base)
    obj('钢索', tube_mesh('钢索', [np.array([(W(a), 12.7, .10 + h), (W(b), 12.7, .10 + h)]) for a, b in zip(ps, ps[1:]) if b - a < 3.2 for h in (.30, .45, .60, .75)], .008, 6), 'galv')
    # 行合桥的栏杆：褐色木框，嵌着彩条图案的板
    for i in range(6):
        x = 6.6 + i * 2.0
        box('桥栏柱', (.18, .18, 1.12), (W(x), 12.85, .62), 'wood_box', .015)
        if i < 5:
            for z in (.28, 1.06):
                box('桥栏横', (1.84, .10, .11), (W(x + 1), 12.85, z), 'wood_box', .012)
            for k in range(8):
                box('桥栏彩条', (.12, .04, .62), (W(x + .25 + k * .215), 12.85, .67), ('sign_blue', 'line_orange', 'sign_teal', 'line_white')[(k + i) % 4], .004)
    box('桥名石', (.9, .3, 1.25), (W(5.4), 12.85, .70), 'concrete', .03), text('桥名', ['行', '合', '橋'], .26, (W(5.4), 12.69, .72), 'sign_black', vertical=True)
    # 下海滩的台阶
    for i in range(12):
        box('台阶', (1.7, .34, .2), (W(2.6), 13.5 + i * .30, .02 - i * .325), 'concrete', .012)
    T = [[(W(x), 13.3, 1.0), (W(x), 16.9, -2.8)] for x in (1.7, 3.5)] + [[(W(x), 13.3 + k * .8, .1 - k * .845), (W(x), 13.3 + k * .8, 1.0 - k * .845)] for x in (1.7, 3.5) for k in range(5)]
    obj('台阶扶手', tube_mesh('台阶扶手', [np.array(q) for q in T], .022, 8), 'galv')
    zf = lambda x, y: float(rt.sand_z(x + rt.B_SHIFT[0], y + rt.B_SHIFT[1])) - rt.B_SHIFT[2]
    land.grid('沙滩七里滨', np.linspace(W(-90), W(90), 90), np.linspace(13.4, 110, 60), zf, 'sand')


def store():
    """便利店：单层，正面整排玻璃和灯箱，侧面米色板墙"""
    h = House('便利店', 17.0, 11.5, 'beige_alc', 'sash_silver')
    H = 3.75                                                                # 店里是空的：三面墙、地面、吊顶，正面敞开装玻璃
    for c, z in (((0, -5.65, H / 2), (17.0, .2, H)), ((-8.4, 0, H / 2), (.2, 11.5, H)), ((8.4, 0, H / 2), (.2, 11.5, H)), ((0, 5.65, 3.4), (17.0, .2, .7))):
        box('店墙', z, c, 'beige_alc', .01)
    box('店地面', (16.8, 11.3, .1), (0, 0, .06), 'cream_paint', 0), box('店吊顶', (16.8, 11.3, .06), (0, 0, 3.12), 'white_paint', 0), box('店屋顶', (17.0, 11.5, .1), (0, 0, H), 'concrete_dark', 0), box('地下', (17.4, 11.9, 4.), (0, 0, -2.02), 'concrete_dark', .02)
    # 正面（朝海）掏空：玻璃、店内、灯箱招牌
    y = 11.5 / 2
    box('冷柜', (13.5, .7, 2.2), (0, -5.1, 1.2), 'store_glow', .02), box('冷柜框', (13.7, .72, .22), (0, -5.09, 2.4), 'sign_teal', .01)
    for i in range(10):
        box('冷柜门', (.05, .06, 2.1), (-6.7 + i * 1.49, -4.72, 1.2), 'steel_black', 0)
        for k in range(4):
            for q in range(6):
                box('饮料', (.12, .10, .26), (-6.4 + i * 1.35 + q * .19, -4.70, .45 + k * .48), R.choice(('sign_red', 'sign_teal', 'line_orange', 'chrome', 'sign_blue', 'yellow_paint')), 0)
    box('收银台', (3.6, .7, 1.05), (5.6, 1.2, .6), 'cream_paint', .03), box('收银机', (.45, .4, .4), (5.2, 1.2, 1.32), 'steel_black', .03), box('热食柜', (.8, .55, .6), (6.5, 1.2, 1.42), 'store_glow', .03)
    for i in range(6):
        for k in range(4):
            box('货架', (2.1, .42, .05), (-6.2 + i * 2.5, y - 2.4, .55 + k * .42), 'white_paint', .004), box('货架后', (2.1, .42, .05), (-6.2 + i * 2.5, y - 5.6, .55 + k * .42), 'white_paint', .004)
            for q in range(9):
                s = R.choice(('sign_red', 'sign_teal', 'line_orange', 'sign_white', 'sign_blue', 'yellow_paint'))
                box('货', (.17, .20, R.uniform(.18, .32)), (-7.1 + i * 2.5 + q * .225, y - 2.36, .72 + k * .42), s, 0), box('货', (.17, .20, .26), (-7.1 + i * 2.5 + q * .225, y - 5.55, .72 + k * .42), R.choice(('sign_red', 'sign_teal', 'line_orange', 'sign_white', 'sign_blue', 'yellow_paint')), 0)
    for i in range(7):
        for yy in (y - 1.2, y - 4.2, y - 7.6):
            box('日光灯', (1.7, .16, .04), (-6.6 + i * 2.2, yy, 3.07), 'store_glow', 0)
    box('玻璃墙', (15.8, .02, 2.85), (0, y + .06, 1.55), 'shop_glass', 0)
    for x in np.arange(-7.9, 8, 1.58):
        box('玻璃竖框', (.06, .12, 2.9), (x, y + .07, 1.55), 'sash_silver', .006)
    for z in (.14, 2.35, 3.0):
        box('玻璃横框', (15.9, .12, .07), (0, y + .07, z), 'sash_silver', .006)
    for q, c in ((.24, 'line_orange'), (.34, 'sign_teal'), (.44, 'sign_red')):
        box('玻璃腰线', (15.8, .006, .06), (0, y + .078, .95 + q), c, 0)
    [box('自动门框', (.10, .20, 2.5), (1.6 + q, y + .12, 1.35), 'sash_silver', .01) for q in (-1.12, 1.12)], box('自动门楣', (2.34, .24, .22), (1.6, y + .12, 2.58), 'sash_silver', .01), box('自动门玻璃', (2.1, .03, 2.3), (1.6, y + .21, 1.3), 'shop_glass', 0), box('门缝', (.05, .05, 2.3), (1.6, y + .22, 1.3), 'sash_silver', 0)
    box('灯箱', (16.6, .32, .82), (0, y + .20, 3.42), 'sign_glow', .02)
    for q, c in ((-.27, 'line_orange'), (-.12, 'sign_teal'), (.03, 'sign_red')):
        box('灯箱彩条', (16.64, .01, .11), (0, y + .365, 3.42 + q), c, 0)
    text('店名', 'しおかぜマート', .34, (-4.4, y + .372, 3.66), 'sign_teal', (math.pi / 2, 0, math.pi)), text('店名二', '24H  コーヒー・おにぎり', .20, (4.2, y + .372, 3.66), 'sign_black', (math.pi / 2, 0, math.pi))
    # 灰蓝铁皮女儿墙、白折板屋面、檐沟（实拍侧面）
    box('铁皮围檐', (17.5, 12.0, .46), (0, 0, H + .28), 'parapet_blue', .02), box('围檐帽', (17.62, 12.12, .07), (0, 0, H + .53), 'sash_brown', .01)
    box('折板面', (17.0, 11.5, .04), (0, 0, H + .47), 'roof_metal', 0)
    for x in np.arange(-8.2, 8.3, .55):
        box('折板肋', (.16, 11.3, .15), (x, 0, H + .55), 'roof_metal', .03)
    for x in np.arange(-8.2, 8.3, 1.1):
        for yy in (-5.5, 5.5):
            box('折板堵头', (.20, .05, .14), (x, yy, H + .56), 'steel_black', .01)
    for x in (-6.5, -2.2, 2.6, 6.8):
        h.vent('n', x, 2.7)
    for i, x in enumerate((-5.6, -3.6, -1.6)):
        h.ac('n', x, .1 + .75 * (i == 1))
    h.pipe('w', -5.2, .1, 3.6), h.pipe('e', 5.2, .1, 3.6), h.door('n', 4.6, 'gray_paint'), h.vent('w', 2, 2.6), h.vent('e', -2, 2.6)
    for x, m in ((-7.3, 'sign_red'), (-6.25, 'sign_blue'), (-5.2, 'sign_white')):                    # 门口的贩卖机
        box('贩卖机', (.98, .75, 1.83), (x, y + .62, .95), m, .03), box('贩卖机窗', (.84, .02, .82), (x, y + 1.0, 1.32), 'store_glow', .01)
        for k in range(3):
            for q in range(6):
                cyl('罐', .032, .15, (x - .33 + q * .13, y + 1.03, 1.0 + k * .25), R.choice(('sign_red', 'sign_teal', 'line_orange', 'chrome', 'sign_blue')), n=10)
        box('出货口', (.55, .02, .20), (x, y + 1.0, .42), 'steel_black', .01), box('投币', (.14, .03, .30), (x + .33, y + 1.0, .74), 'chrome', .008)
    for x, m in ((4.6, 'sign_blue'), (5.25, 'line_orange'), (5.9, 'sign_teal')):
        box('垃圾箱', (.55, .5, .95), (x, y + .5, .52), 'white_paint', .03), box('箱口', (.34, .02, .16), (x, y + .76, .76), 'steel_black', .01), box('箱标', (.40, .01, .12), (x, y + .758, .56), m, 0)
    h.done(W(-5.5), -9.8, .06)
    # 立柱招牌
    use('立柱招牌')
    x, y = W(-13.5), -.6
    for q in (-.75, .75):
        cyl('招牌柱', .09, 5.9, (x + q, y, 0), 'white_paint', n=20)
    box('招牌箱', (2.35, .42, 2.5), (x, y, 4.75), 'sign_glow', .05)
    for s in (-1, 1):
        for q, c in ((.62, 'line_orange'), (.30, 'sign_teal'), (-.02, 'sign_red')):
            box('招牌条', (2.0, .01, .24), (x, y + s * .216, 4.95 + q), c, 0)
        r = (math.pi / 2, 0, 0 if s < 0 else math.pi)
        text('招牌字', 'しおかぜ', .42, (x, y + s * .222, 4.28), 'sign_teal', r), text('招牌字', 'MART', .30, (x, y + s * .222, 3.85), 'sign_black', r)
        box('小牌', (.68, .10, .46), (x - .75, y, 3.2), 'sign_red', .02), box('小牌', (.68, .10, .46), (x + .02, y, 3.2), 'sign_teal', .02), box('小牌', (.68, .10, .46), (x + .79, y, 3.2), 'sign_red', .02)
        for q, t in ((-.75, 'たばこ'), (.02, '酒'), (.79, 'ATM')):
            text('小牌字', t, .19, (x + (q if s < 0 else q), y + s * .056, 3.2), 'sign_white', r)


def cafe():
    """白色露台咖啡店：两侧二层塔体、中段退进去的露台、长霉雨篷、蓝框折叠门、锈白栏杆和旧木露台"""
    use('露台咖啡')
    had = set(coll('露台咖啡').objects)
    w, d = 19.5, 9.5
    box('一层', (w, d, 3.3), (0, 0, 1.65), 'alc', .012), box('基础', (w + .2, d + .2, 4), (0, 0, -1.95), 'concrete_dark', .02)
    y = d / 2
    box('二层腰墙', (w + .1, .26, 1.45), (0, y + .02, 3.95), 'alc', .015), box('腰墙防水', (w + .2, .36, .06), (0, y + .02, 4.70), 'concrete_dark', .012)   # 实拍里掉渣的黑色收口
    for x, ww in ((-7.4, 4.7), (6.2, 5.2)):                                    # 两座塔体，上部外挑
        box('塔体', (ww, 5.4, 3.1), (x, -.6, 4.85), 'alc', .012), box('塔帽', (ww + 1.5, 6.6, 1.25), (x, -.2, 6.75), 'alc', .02), box('塔帽底', (ww + 1.3, 6.4, .04), (x, -.2, 6.12), 'concrete', 0), box('塔帽压顶', (ww + 1.62, 6.72, .06), (x, -.2, 7.39), 'sash_brown', .01)
        yy = -.6 + 2.7
        box('二层窗', (2.7, .03, 1.45), (x + .2, yy + .01, 4.75), 'glass_dark' if x < 0 else 'win_warm', 0)
        for q in (-1.35, 0, 1.35):
            box('窗框', (.06, .10, 1.5), (x + .2 + q, yy + .03, 4.75), 'sash_silver', .005)
        for q in (-.74, .74):
            box('窗框', (2.8, .10, .06), (x + .2, yy + .03, 4.75 + q), 'sash_silver', .005)
        for q in (-1.4, .9):
            cyl('筒灯', .10, .03, (x + q, 2.0, 6.09), 'steel_black', n=16)
    box('中段檐', (9.6, 3.6, .9), (-.7, -1.6, 6.1), 'alc', .015), box('中段墙', (9.6, .2, 3.0), (-.7, -2.4, 4.8), 'alc', .01), box('中段檐压', (9.7, 3.7, .06), (-.7, -1.6, 6.56), 'sash_brown', .01)
    box('灯牌', (1.0, .18, .26), (5.9, 2.35, 5.85), 'sign_red', .02), text('灯牌字', 'OPEN', .16, (5.9, 2.45, 5.85), 'sign_white', (math.pi / 2, 0, math.pi))
    # 二层扶手（锈）和旗杆，晾着的冲浪衣
    T = [[(-w / 2, y - .1, 5.35), (w / 2, y - .1, 5.35)]] + [[(x, y - .1, 4.7), (x, y - .1, 5.35)] for x in np.linspace(-w / 2 + .2, w / 2 - .2, 9)]
    obj('二层扶手', tube_mesh('二层扶手', [np.array(q) for q in T], .024, 8), 'rust_white')
    box('立杆', (.09, .09, 6.2), (1.2, y + .1, 6.5), 'galv', .01), box('立杆板', (.42, .03, .42), (1.2, y + .16, 3.95), 'galv', .01)
    for x, m, hh in ((3.4, 'yellow_paint', .45), (4.5, 'steel_black', .95), (4.72, 'steel_black', .85)):
        box('晾着的衣服', (.42, .07, hh), (x, y - .06, 5.35 - hh / 2 + .05), m, .03)
    for x in (-3.4, -.4):
        cyl('收拢的伞', .10, 1.5, (x, y - .6, 4.7), 'steel_black', n=10, r2=.02)
    text('店名', 'BLUE DOORS', .74, (-.9 + 5.0, y + .17, 3.98), 'sign_black', (math.pi / 2, 0, math.pi), ext=.03)
    # 雨篷
    V = [(-w / 2 - .5, y + .1, 3.30), (w / 2 + .9, y + .1, 3.30), (w / 2 + .9, y + 2.1, 2.86), (-w / 2 - .5, y + 2.1, 2.86), (-w / 2 - .5, y + 2.12, 2.52), (w / 2 + .9, y + 2.12, 2.52)]
    V += [(a, b - .01, c - .03) for a, b, c in V]                            # 上下两层，从底下看也有
    obj('雨篷', np_mesh('雨篷', V, [(3, 2, 1, 0), (4, 5, 2, 3), (6, 7, 8, 9), (9, 8, 11, 10)], smooth=False), 'awning')
    for x in np.linspace(-w / 2, w / 2, 7):
        tube('篷架', [(x, y + .05, 2.6), (x, y + 2.0, 2.78)], .02, 'cream_rust')
    for i in range(24):
        x = -w / 2 + .5 + i * .84
        lathe('灯串泡', [(0, -.07), (.03, -.05), (.035, 0), (.018, .05), (0, .06)], 'warm_bulb', (x, y + 1.6 + .1 * math.sin(i), 2.62 - .05 * abs(math.sin(i * .8))), n=10)
    obj('灯串线', tube_mesh('灯串线', [np.array([(-w / 2 + .5 + i * .84, y + 1.6 + .1 * math.sin(i), 2.69 - .05 * abs(math.sin(i * .8))) for i in range(24)])], .006, 5), 'cable')
    # 蓝框折叠门：里面是暗的店堂和几盏暖灯
    for x0, ww, n in ((-8.6, 4.4, 3), (-2.6, 4.0, 3), (4.0, 3.6, 3)):
        box('门洞', (ww, .5, 2.4), (x0 + ww / 2, y - .18, 1.25), 'steel_black', 0), box('店堂光', (ww * .5, .02, .9), (x0 + ww * .55, y + .075, 1.7), 'win_warm', 0)
        box('蓝门玻璃', (ww, .02, 2.3), (x0 + ww / 2, y + .10, 1.25), 'shop_glass', 0)
        for i in range(n + 1):
            box('蓝框竖', (.13, .10, 2.45), (x0 + ww * i / n, y + .13, 1.25), 'frame_blue', .01)
        for z in (.10, 2.44):
            box('蓝框横', (ww + .13, .10, .15), (x0 + ww / 2, y + .13, z), 'frame_blue', .01)
        box('取暖灯', (1.3, .16, .10), (x0 + ww / 2, y + .30, 2.72), 'galv', .03)
    for x in (-3.6, 2.7, 8.6):
        tube('落水', [(x, y + .08, .1), (x, y + .08, 3.2)], .045, 'white_paint')
    for x in (-3.3, 3.1):
        lathe('防水壁灯', [(0, .0), (.09, .0), (.10, .08), (.07, .16), (0, .18)], 'warm_bulb', (x, y + .06, 2.45), (-math.pi / 2, 0, 0), 14)
    # 木露台 + 白矮墙 + 锈栏杆
    box('露台板', (w + 1.2, 3.8, .16), (.2, y + 2.0, .02), 'deck_gray', .01)
    for i in range(28):
        box('露台缝', (w + 1.2, .012, .004), (.2, y + .2 + i * .135, .103), 'steel_black', 0)
    box('露台矮墙', (w + 1.5, .22, 1.3), (.2, y + 3.95, -.42), 'alc', .02), box('露台侧墙', (.22, 3.9, 1.3), (w / 2 + .85, y + 2.0, -.42), 'alc', .02)
    for x in (-4.4, -1.6):
        box('木门板', (2.5, .05, .85), (x, y + 4.09, -.52), 'deck_gray', .01)
    xs = np.linspace(-w / 2 - .4, w / 2 + .8, 9)
    T = [[(xs[0], y + 3.9, z), (xs[-1], y + 3.9, z), (xs[-1], y + .3, z)] for z in (.55, .86, 1.17)] + [[(x, y + 3.9, .2), (x, y + 3.9, 1.17)] for x in xs]
    obj('露台锈栏杆', tube_mesh('露台锈栏杆', [np.array(q) for q in T], .032, 10), 'rust_white')
    for x in xs:
        box('栏杆脚', (.16, .14, .24), (x, y + 3.95, .26), 'rust_white', .01)
    for i, x in enumerate((-7.2, -4.6, -.6, 2.2, 5.6, 7.9)):
        box('木桌', (1.5, .66, .05), (x, y + 2.7, .80), 'deck_gray', .01)
        for a in (-.6, .6):
            box('桌腿', (.07, .55, .72), (x + a, y + 2.7, .44), 'deck_gray', .008)
        for a in (-.4, .4):
            box('帆布椅', (.52, .46, .05), (x + a, y + 1.75, .52), ('sign_teal', 'cream_paint', 'frame_blue')[i % 3], .015), box('椅背', (.52, .05, .42), (x + a, y + 1.50, .80), ('sign_teal', 'cream_paint', 'frame_blue')[i % 3], .015, (.18, 0, 0))
            for q in (-.22, .22):
                box('椅腿', (.03, .44, .46), (x + a + q, y + 1.75, .28), 'steel_black', .004)
    box('饮水机', (.34, .34, 1.0), (2.9, y + .45, .6), 'white_paint', .03), cyl('水桶', .14, .38, (2.9, y + .45, 1.12), 'frame_blue', n=20, bevel=.03)
    # 屋顶电杆支架、鱼骨天线
    cyl('屋顶杆', .11, 2.6, (7.6, -2.2, 7.3), 'pole', n=20)
    T = [[(7.0, -2.2, 8.3), (8.4, -2.2, 8.3)], [(7.1, -2.2, 7.4), (7.1, -2.2, 9.2)], [(-9.3, 2.6, 6.1), (-.4, 2.9, 5.1)]]
    obj('屋顶管架', tube_mesh('屋顶管架', [np.array(q) for q in T], .032, 8), 'cream_rust')
    o = join('露台咖啡', [q for q in coll('露台咖啡').objects if q not in had])
    o.location = (W(-37.5), -9.6, .62)


def neighbours():
    # 米色木板住宅：褐窗、换气罩、灰檐，前面是挡墙、镀锌栏杆和爬藤
    h = House('米色木板宅', 11.5, 9.5, 'clapboard', 'sash_brown')
    h.body(6.0, .9)
    h.pitched(6.9, 'roof_dark', .16, .7, False, 'x', .4)
    for t, z, w, m in ((-3.6, 5.3, 1.3, 'glass_dark'), (.4, 5.3, 3.4, 'glass_dark'), (-3.4, 2.5, 1.6, 'glass_dark'), (.2, 2.5, 2.4, 'win_warm'), (3.8, 2.5, 2.2, 'glass_dark')):
        h.win('s', t, z, w, 1.25, m, 2, grid=z < 4)
    h.vent('s', -2.4, 6.1), h.vent('s', 3.6, 6.1), h.vent('s', 5.2, 3.4), h.pipe('s', 5.55, .9, 6.7), h.pipe('w', -4.4, .9, 6.7), h.win('w', 1, 5.3, 1.6, 1.1, 'win_warm', 2), h.win('e', 0, 5.2, 1.6, 1.1, 'glass_dark', 2), h.ac('w', -1.6, 1.0), h.antenna(-2, 0, 8.2)
    h.done(W(-55.5), -13.2, .2)
    use('七里滨挡墙')
    for i in range(12):                                                        # 第三块空着：进木板宅的口子
        if i != 2:
            box('砌块挡墙', (1.99, .26, 1.5), (W(-64 + i * 2), -6.9, .72), 'tile_pink', .012)
    for x in (-61.1, -58.9):
        box('院门柱', (.30, .34, 1.75), (W(x), -6.9, .86), 'tile_pink', .012), box('院门柱帽', (.36, .40, .06), (W(x), -6.9, 1.76), 'concrete', .01)
    box('门前石板', (1.7, 3.0, .10), (W(-60), -7.0, .05), 'concrete', .015)
    T = [[(W(a), -6.9, z), (W(b), -6.9, z)] for a, b in ((-65, -61), (-59, -41)) for z in (1.95, 2.25, 2.55)] + [[(W(-65 + i * 2.0), -6.9, 1.45), (W(-65 + i * 2.0), -6.9, 2.55)] for i in range(13)]
    obj('挡墙栏杆', tube_mesh('挡墙栏杆', [np.array(q) for q in T], .026, 8), 'galv')
    box('禁停牌', (1.1, .02, .62), (W(-49.5), -6.75, .95), 'sign_white', .004), text('禁停字', '駐車禁止', .20, (W(-49.5), -6.735, 1.06), 'sign_red', (math.pi / 2, 0, math.pi)), text('禁停字', 'BLUE DOORS 専用', .10, (W(-49.5), -6.735, .82), 'sign_blue', (math.pi / 2, 0, math.pi))
    from plants import bush, tree, vine
    vine('挡墙藤', [(W(x), -6.74, 1.52) for x in np.arange(-58.6, -52, .10)], 1.1, seed=31, out=(0, 1, .1), dens=24, L=.07)
    for i, (x, y, r) in enumerate(((-52, -4.2, 1.0), (-55, -4.6, 1.15), (-57.4, -4.8, .85), (-63.2, -4.5, 1.0), (4.6, -4.6, 1.35), (6.0, -12, .9), (17.4, -5, 1.1), (18.6, -9, 1.0), (17.2, -14, 1.2))):
        bush('圆冠灌木', (W(x), y, r * .8), (r * 1.15, r, r * .95), 620, 9, .075, .030, 'leaf_shrub', 1700 + i, droop=.12, rough=.14, low=-.9)
    # 路口另一侧：白色现代小楼、米黄拱窗餐厅、坡上几栋（照实拍 1 的山坡）
    h = House('白楼', 12.5, 9.5, 'alc', 'sash_silver')
    h.body(6.6)
    h.flat_roof(6.6)
    h.win('s', -3, 1.7, 4.6, 2.3, 'win_warm', 3), h.win('s', 3.2, 1.7, 3.6, 2.3, 'glass_dark', 2), h.win('s', -2.4, 5.0, 5.6, 2.1, 'glass_dark', 4), h.win('s', 3.9, 5.0, 2.6, 2.1, 'win_warm', 2)
    h.balcony('s', -.6, 3.4, 10.8, 1.4, 'frosted', 'sash_silver'), h.win('e', 1, 4.9, 1.6, 1.1, 'win_warm', 2), h.pipe('e', -4.3, 0, 6.4), h.ac('e', -1.4, .15), h.door('n', 1)
    h.done(W(27), -8.4, .1)
    h = House('拱窗餐厅', 13, 9.0, 'cream_wall', 'sash_brown')
    h.body(6.0)
    h.flat_roof(6.0, over=.25)
    for f, zc in ((0, 1.7), (1, 4.6)):
        for i in range(5):
            t = -4.8 + i * 2.4
            m = 'win_warm' if (i + f) % 2 else 'glass_dark'
            h.win('s', t, zc, 1.2, 1.7, m, 2, sill=True)
            p = h.at('s', t, zc + .85, .01)
            cyl('拱', .60, .04, p, m, (-math.pi / 2, 0, 0), 28), lathe('拱框', [(.60, 0), (.70, 0), (.70, .09), (.60, .09)], 'sash_brown', p, (-math.pi / 2, 0, 0), 28)
    h.balcony('s', 0, 3.1, 11.8, 1.0), h.pipe('s', 6.2, 0, 5.8)
    h.done(W(43.5), -9.0, .1)
    for i, (x, y, w, d, wall, roof_, hip) in enumerate(((-30, -34, 10, 9, 'alc', None, False), (-14, -36, 9.5, 8.5, 'cream_wall', 'roof_brown', True), (2, -37, 9, 9, 'clapboard_white', 'roof_dark', False), (24, -31, 10, 8.5, 'clapboard_blue', 'roof_dark', True), (38, -34, 9.5, 9, 'alc', None, False), (52, -31, 9, 8.5, 'cream_wall', 'roof_green', True), (-48, -33, 9.5, 8.5, 'clapboard', 'roof_brown', False))):
        h = House(f'山坡房{i}', w, d, wall, ('sash_silver', 'sash_brown')[i % 2])
        h.body(5.8)
        h.pitched(5.8, roof_, .42, .55, hip) if roof_ else h.flat_roof(5.8)
        for t in (-w * .26, w * .25):
            h.win('s', t, 1.7, 2.6, 2.0, ('win_warm', 'glass_dark')[(i + (t > 0)) % 2], 2), h.win('s', t, 4.4, 2.2, 1.6, ('glass_dark', 'win_warm')[(i + (t > 0)) % 2], 2)
        h.balcony('s', 0, 3.05, w * .8, 1.2, ('frosted', None, 'alc')[i % 3]), h.win('w', 0, 4.4, 1.5, 1.0, 'win_warm', 2), h.pipe('s', w / 2 - .2, 0, 5.6), h.ac('w', -2, .15)
        h.done(W(x), y, gz(x, y) + .1, R.uniform(-.06, .06))
    for x, y, s in ((-20, -27, 1.2), (-40, -27, 1.1), (14.5, -30, 1.1), (31, -24, 1.0), (46, -24, 1.2), (-58, -28, 1.3), (60, -26, 1.2), (-6, -29, 1.0)):
        tree((W(x), y, gz(x, y) - .1), s, 300 + int(x))


def drivein():
    """海边平台上的绿瓦四坡顶餐厅"""
    use('海边平台')
    box('平台', (19.5, 14.5, .5), (W(37), 20.3, -.15), 'seawalk', .03)
    for x in np.arange(29, 46, 4.0):
        for y in (17, 22, 26.5):
            box('平台柱', (.6, .6, 9.4), (W(x), y, -5.0), 'concrete_dark', .03)
    h = House('绿瓦餐厅', 11.5, 9.0, 'deck_gray', 'sash_brown')
    h.body(3.0, base=False)
    h.pitched(3.0, 'roof_green', .62, 1.1, True, 'x', .30)
    for f, n, ww in (('s', 4, 2.3), ('n', 3, 2.2), ('e', 2, 2.4), ('w', 2, 2.4)):
        span = (11.5 if f in 'sn' else 9.0) - 1.6
        for i in range(n):
            h.win(f, -span / 2 + span * (i + .5) / n, 1.65, ww, 1.6, 'win_warm' if (i + (f == 'n')) % 2 == 0 else 'glass_dark', 2)
    h.done(W(38), 20.2, .1)
    use('海边平台')
    T = [[(W(27.4), y, z), (W(27.4), 27.3, z)] for y in (13.4,) for z in (.5, .85, 1.2)] + [[(W(27.4), 27.3, z), (W(46.6), 27.3, z), (W(46.6), 13.4, z)] for z in (.5, .85, 1.2)] + [[(W(x), 27.3, .1), (W(x), 27.3, 1.2)] for x in np.arange(27.4, 46.7, 1.6)] + [[(W(x), y, .1), (W(x), y, 1.2)] for x in (27.4, 46.6) for y in np.arange(13.6, 27.3, 1.7)]
    obj('平台栏杆', tube_mesh('平台栏杆', [np.array(q) for q in T], .028, 8), 'frame_blue')
    x, y = W(29.4), 14.6
    cyl('餐厅招牌柱', .09, 4.6, (x, y, .1), 'white_paint', n=18), cyl('餐厅招牌', 1.05, .34, (x, y - .17, 4.6), 'sign_glow', (-math.pi / 2, 0, 0), 40, bevel=.05)
    for s in (-1, 1):
        text('餐厅名', 'Seaside', .40, (x, y + s * .18, 4.72), 'sign_blue', (math.pi / 2, 0, 0 if s < 0 else math.pi)), text('餐厅名', 'DRIVE IN', .20, (x, y + s * .18, 4.30), 'sign_red', (math.pi / 2, 0, 0 if s < 0 else math.pi))
    for i in range(5):
        a, b = W(33.5 + (i % 3) * 3.4), 26.0 - (i // 3) * .1
        cyl('户外桌', .45, .04, (a, b, .82), 'white_paint', n=24), cyl('桌柱', .03, .75, (a, b, .1), 'white_paint', n=10)


def street():
    """路口：信号灯、行合桥名牌、电杆电线、路灯"""
    import street as st
    st.WIRES.clear()
    use('七里滨街道')
    for x, y, h in ((-18.5, 11.9, 8.6), (18.8, 11.9, 8.6), (50, 11.9, 8.6), (-52, 11.9, 8.6)):
        cyl('高杆灯', .075, h, (W(x), y, .1), 'steel_brown', n=22, r2=.05), box('高杆灯头', (.20, .85, .07), (W(x), y - .5, h + .1), 'steel_brown', .02), box('高杆灯面', (.14, .46, .01), (W(x), y - .6, h + .06), 'white_bulb', 0)
    for x, y, h in ((-21, 1.1, 8.8), (5.9, .8, 9.2), (17.0, 1.1, 8.9), (48, 1.1, 8.8), (-50, 1.1, 8.8)):
        cyl('街杆', .15, h, (W(x), y, .1), 'pole_dark', n=26, r2=.11)
        for k in np.arange(1.8, h, 1.05):
            cyl('抱箍', .155 - .04 * k / h, .045, (W(x), y, k), 'galv_dark', n=22)
        box('横担', (.08, 1.3, .08), (W(x), y, h - .3), 'galv_dark', .006)
        for q in (-.55, .55):
            st.insul(W(x), y + q, h - .26, 2)
    ps = [(-72, 1.1), (-50, 1.1), (-21, 1.1), (5.9, .8), (17, 1.1), (48, 1.1), (72, 1.1)]
    for (a, ya), (b, yb) in zip(ps, ps[1:]):
        for dy, z, r_ in ((-.55, 8.75, .010), (.55, 8.75, .010), (.12, 7.3, .014), (.12, 6.9, .016), (.12, 6.5, .012)):
            st.wire((W(a), ya + dy, z), (W(b), yb + dy, z), .35, r_)
    for a, b in (((5.9, .8, 7.6), (18.8, 11.9, 7.0)), ((-21, 1.1, 7.0), (-18.5, 11.9, 6.6)), ((5.9, .8, 6.2), (-5.5, -5, 4.4)), ((-21, 1.1, 6.6), (-31, -6, 6.4)), ((17, 1.1, 8.4), (14, -40, 13))):
        st.wire((W(a[0]), a[1], a[2]), (W(b[0]), b[1], b[2]), .35, .009)
    # 两组悬臂信号灯，横杆上挂着路口名
    for x, y, s, sg in ((-1.8, 11.7, -1, 1), (19.6, 1.6, 1, -1)):
        if s > 0:
            cyl('信号立柱', .11, 6.6, (W(x), y, .1), 'pole_dark', n=22)
        else:
            cyl('信号立柱', .11, 6.6, (W(x), y, .1), 'pole_dark', n=22)
        tube('信号横臂', [(W(x), y, 5.9), (W(x), y + s * 4.4, 6.0)], .045, 'galv')
        for q in (2.0, 3.9):
            box('信号箱', (.17, 1.16, .36), (W(x), y + s * q, 5.75), 'gray_paint', .08)
            for f in (-1, 1):
                for i, m in enumerate(('lens_dark', 'lens_dark', 'ped_red')):
                    yy = y + s * q + (i - 1) * .36
                    lathe('车灯镜', [(.135, 0), (.12, .02), (.06, .035), (0, .04)], m, (W(x) + f * .088, yy, 5.75), (0, f * math.pi / 2, 0), 20)
                    a = np.linspace(0, math.pi, 14)
                    V = [(W(x) + f * .09, yy + .15 * math.cos(t), 5.75 + .15 * math.sin(t)) for t in a] + [(W(x) + f * .29, yy + .155 * math.cos(t), 5.74 + .155 * math.sin(t)) for t in a]
                    obj('车灯檐', np_mesh('车灯檐', V, [(k, k + 1, 15 + k, 14 + k) for k in range(13)]), 'gray_paint')
            if q > 3:
                box('箭头灯', (.12, .34, .34), (W(x), y + s * q, 5.38), 'steel_black', .04)
                for f in (-1, 1):
                    box('绿箭', (.004, .05, .20), (W(x) + f * .063, y + s * q, 5.36), 'green_on', 0)
                    for k in (-1, 1):
                        box('绿箭翼', (.004, .05, .12), (W(x) + f * .063, y + s * q + k * .035, 5.45), 'green_on', 0, (k * math.radians(42), 0, 0))
        box('路口牌', (.02, 1.3, .44), (W(x), y + s * 2.9, 6.35), 'sign_white', .004)
        for f in (-1, 1):
            r = (math.pi / 2, 0, f * math.pi / 2)
            text('路口名', '行合橋', .20, (W(x) + f * .012, y + s * 2.9, 6.42), 'sign_blue', r), text('路口英', 'Yukiai Bridge', .10, (W(x) + f * .012, y + s * 2.9, 6.21), 'sign_blue', r)
    use('七里滨电线')
    for r_, q in st.WIRES.items():
        obj(f'电线七{r_}', tube_mesh('电线', q, r_, 6), 'cable')
    from plants import tufts
    use('七里滨草')
    T = tufts()
    for _ in range(420 if WEB else 1300):                                     # 咖啡店门前那片高草
        x, y = R.uniform(-62, -30), R.uniform(-1.6, -.1) if R.random() < .5 else R.uniform(-5.6, -3.8)
        if -61.2 < x < -58.8 or (-50.4 < x < -47.0):                          # 民房门口、咖啡店露台踏步前面留出走道
            continue
        dup(T[R.choice((1, 3, 3, 0))], (W(x), y, .06), (0, 0, R.uniform(0, 6)), R.uniform(1.1, 2.3))
    for q in T:
        bpy.data.objects.remove(q)


def lights():
    from lights import lamp
    use('灯')
    for x in (-18.5, 18.8, 50, -52):
        lamp('七里滨街灯', 'SPOT', (W(x), 11.2, 8.4), 480, '#ffcf9c', .15, (0, 0, 0), spot_size=math.radians(150), spot_blend=.8)
    for x in (-11, -5.5, 0):
        lamp('便利店光', 'AREA', (W(x), -8.6, 3.0), 260, '#fff0d8', 3.5, (0, 0, 0))
    for x in (-44, -37.5, -31):
        lamp('咖啡店光', 'POINT', (W(x), -3.4, 3.0), 30, '#ffc27c', .10)
    lamp('餐厅光', 'POINT', (W(38), 14.6, 2.4), 45, '#ffc88a', .12), lamp('招牌光', 'POINT', (W(-13.5), .6, 4.6), 22, '#fff2dc', .2)


@mat
def pole_dark():
    return mats.metal_rust('深褐电杆', '#2e2723', .08, rough=.6, metal=.1)


@mat
def parapet_blue(): return mats.metal_rust('灰蓝铁皮', '#7c8c98', .10, rough=.5, metal=.2)


@mat
def asphalt_plain():
    g = G('深沥青')
    v = g.n('ShaderNodeTexVoronoi', {0: g.P, 2: 150.}).outputs
    s = g.n('ShaderNodeSeparateColor', {0: v[1]}).outputs[0]
    c = g.mix(g.ss(g.noise(.6, 5), .3, .7), '#45444a', '#57555a')
    c = g.mix(g.mul(g.ss(s, .62, .95), .5), c, '#8e8a86')
    c = g.mix(g.mul(g.ss(g.noise(3, 6, .7), .55, .78), .45), c, '#2c2b2d')
    return g.out(g.bsdf(c, .7, nrm=g.bump(g.mul(g.inv(v[0]), .003), 1., .8)))


@mat
def shop_glass():
    g = G('店铺玻璃')
    f = g.n('ShaderNodeFresnel', {0: 1.5}).outputs[0]
    return g.out(g.n('ShaderNodeMixShader', {0: g.add(g.mul(f, .9), .04), 1: g.n('ShaderNodeBsdfTransparent', {0: '#e6ece8'}).outputs[0], 2: g.n('ShaderNodeBsdfGlossy', {0: (1., 1., 1.), 1: .02}).outputs[0]}).outputs[0])


def build():
    road()
    coast()
    store()
    cafe()
    neighbours()
    drivein()
    street()
    lights()
