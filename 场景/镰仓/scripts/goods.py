"""商品、招贴、书脊、菜单的印刷图集：排好版用正交相机一次拍下来，给能走进去的店和屋子用。品牌全是编的。
Blender -b --factory-startup -P goods.py -- <输出目录>   → goods_c.webp（16×8 格，每格 256；第 0 格纯白，给没有印刷的零件用）
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KAM_WEB', '1')
import bpy

import kit

NX, NY, PX = 16, 8, 256
KINDS = ['白', *[f'瓶{i}' for i in range(10)], *[f'奶{i}' for i in range(5)],                       # 第 0 行：瓶标、纸盒奶
         *[f'罐{i}' for i in range(16)],                                                           # 1
         *[f'饭团{i}' for i in range(8)], *[f'便当{i}' for i in range(8)],                          # 2
         *[f'三明治{i}' for i in range(4)], *[f'面包{i}' for i in range(4)], *[f'杯面{i}' for i in range(8)],   # 3
         *[f'袋{i}' for i in range(16)],                                                           # 4
         *[f'刊{i}' for i in range(16)],                                                           # 5
         *[f'招贴{i}' for i in range(8)], '价签', '黑板', '黑板二', '贩卖机', '屏', '收银屏', '热食', '地垫',      # 6
         '书脊0', '书脊1', '书脊2', '书脊3', '电视', '画0', '画1', '日历', '旗0', '旗1', '旗2', '烟柜', '冰柜', '桶标', '橱灯', '木纹']   # 7
CELL = {k: i for i, k in enumerate(KINDS)}


def uv(cell, u, v, pad=.012):
    """格子里的 0–1 坐标 → 图集坐标（v 向上）"""
    i = CELL[cell] if isinstance(cell, str) else cell
    q = lambda t: pad + min(max(t, 0.), 1.) * (1 - 2 * pad)
    return ((i % NX + q(u)) / NX, 1 - (i // NX + 1 - q(v)) / NY)


_E, Z = {}, [0.]
RR = random.Random(5)


def ink(col):
    if col not in _E:
        g = kit.G('墨' + col)
        _E[col] = g.out(g.bsdf('#000000', 1., em=kit.lin(col), ems=1.))
    return _E[col]


class Card:
    """一格版面：坐标 0–1，左下角起"""
    def __init__(s, name):
        i = CELL[name]
        s.x, s.y = i % NX, -(i // NX) - 1

    def r(s, x0, y0, x1, y1, c):
        Z[0] += .0002
        kit.obj('块', kit.np_mesh('块', [(s.x + a, s.y + b, Z[0]) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], smooth=False), ink(c))

    def poly(s, P, c):
        Z[0] += .0002
        n = len(P)
        kit.obj('形', kit.np_mesh('形', [(s.x + a, s.y + b, Z[0]) for a, b in P], [tuple(range(n))], smooth=False), ink(c))

    def o(s, x, y, r, c, ry=None, n=28):
        s.poly([(x + r * math.cos(k / n * math.tau), y + (ry or r) * math.sin(k / n * math.tau)) for k in range(n)], c)

    def t(s, txt, x, y, size, c, vert=False, rot=0., sx=1.):
        Z[0] += .0002
        kit.text('字', txt, size, (s.x + x, s.y + y, Z[0]), ink(c), (0, 0, rot), ext=0, vertical=vert, sx=sx)

    def wave(s, y, amp, c, k=2., base=0.):
        P = [(i / 24, y + amp * math.sin(i / 24 * math.tau * k)) for i in range(25)]
        for a, b in zip(P, P[1:]):
            s.poly([(a[0], base), (b[0], base), b, a], c)

    def lines(s, x0, x1, y0, n, dy, c, h=.012):
        for i in range(n):
            s.r(x0, y0 - i * dy, x0 + (x1 - x0) * RR.uniform(.6, 1.), y0 - i * dy + h, c)

    def code(s, x, y, w=.16, h=.09):
        s.r(x - .01, y - .01, x + w + .01, y + h + .01, '#f4f4f0')
        for i in range(14):
            if RR.random() < .62:
                s.r(x + w * i / 14, y, x + w * (i + RR.uniform(.35, .9)) / 14, y + h, '#15151a')


def food(c, x, y, r, kind):
    """俯视的一样吃食"""
    if kind == 'rice':
        c.r(x - r, y - r, x + r, y + r, '#efece2')
        for _ in range(70):
            c.o(x + RR.uniform(-r, r) * .95, y + RR.uniform(-r, r) * .95, .007, RR.choice(('#fffdf6', '#dcd7c8', '#f8f5ea')), .012, 6)
        for _ in range(16):
            c.o(x + RR.uniform(-r, r) * .4, y + RR.uniform(-r, r) * .4, .005, '#2b2320', n=5)
    elif kind == 'fry':
        for _ in range(4):
            a, b = x + RR.uniform(-r, r) * .5, y + RR.uniform(-r, r) * .5
            c.o(a, b, r * .52, '#8c4a18', r * .42), c.o(a - .006, b + .008, r * .44, '#c27a2c', r * .34)
            for _ in range(16):
                c.o(a + RR.uniform(-1, 1) * r * .4, b + RR.uniform(-1, 1) * r * .3, .008, RR.choice(('#dc9a48', '#a65f20')), n=5)
    elif kind == 'egg':
        c.o(x, y, r * .9, '#f3c437', r * .55), c.o(x, y + .01, r * .7, '#ffd85e', r * .36)
    elif kind == 'green':
        for _ in range(26):
            c.o(x + RR.uniform(-r, r) * .8, y + RR.uniform(-r, r) * .7, r * .22, RR.choice(('#3f8a35', '#62ab46', '#2c6b2a', '#8cc665')), r * .12, 7)
    elif kind == 'red':
        c.o(x, y, r * .55, '#c32e22'), c.o(x - r * .15, y + r * .15, r * .22, '#e8604c')
    elif kind == 'noodle':
        c.o(x, y, r, '#7a3f1c')
        for k in range(26):
            a = RR.uniform(0, math.tau)
            c.poly([(x + math.cos(a + q) * r * .8 * w, y + math.sin(a + q) * r * .8 * w) for q, w in ((0, 1), (.09, 1), (2.4, .92), (2.3, .9))], RR.choice(('#e8c069', '#d6a648', '#f2d38a')))
    elif kind == 'fish':
        c.o(x, y, r, '#d9743f', r * .5), c.o(x, y + r * .1, r * .9, '#ef9560', r * .3)
        for k in range(5):
            c.r(x - r * .7 + k * r * .33, y - r * .25, x - r * .7 + k * r * .33 + .008, y + r * .32, '#f8c7a2')


def draw():
    W, K = '#ffffff', '#1a1a1e'
    Card('白').r(0, 0, 1, 1, W)
    # 瓶标：绕瓶一圈，左右各印一遍
    for i, (nm, sub, a, b, tx) in enumerate((('潮茶', '緑茶', '#2f7d3a', '#cfe3a8', W), ('麦の風', '麦茶', '#8a4b1d', '#f0c878', W), ('うみの水', '天然水', '#dcf0fa', '#3a94d0', '#12397c'), ('レモンの日', 'LEMON', '#ffd72e', '#f7f1b0', '#1c6e3a'), ('白桃水', 'PEACH', '#fbd3d3', '#ee7f8c', '#a8283c'),
                                               ('波ソーダ', 'SODA', '#1f5fb8', '#8ccaf2', W), ('烏龍', '黒', '#2a1d18', '#b5762e', '#f2d49a'), ('蜜柑', 'ORANGE', '#f58220', '#ffd49a', W), ('ジャスミン', 'JASMINE', '#f4f1dc', '#8fbf6a', '#2f6b3a'), ('朝の珈琲', 'BLACK', '#17171a', '#c49a56', W))):
        c = Card(f'瓶{i}')
        c.r(0, 0, 1, 1, a), c.wave(.26, .05, b, 2), c.r(0, .92, 1, .96, b)
        for x in (.25, .75):
            c.t(nm, x, .62, .115 if len(nm) < 4 else .078, tx), c.t(sub, x, .42, .06, tx), c.o(x, .82, .045, b)
        c.code(.42, .08)
    for i, (nm, a, b) in enumerate((('牧場牛乳', '#ffffff', '#1f6fc0'), ('いちご', '#f9c9d2', '#d23a55'), ('カフェオレ', '#d9b48a', '#6a3b1c'), ('野菜 1日', '#5a9c3a', '#f27a1c'), ('豆乳', '#efe6c8', '#3f7a3a'))):
        c = Card(f'奶{i}')
        c.r(0, 0, 1, 1, a), c.r(0, .0, 1, .30, b), c.o(.5, .52, .20, b), c.o(.5, .52, .17, a), c.t(nm, .5, .52, .10 if len(nm) < 5 else .075, b), c.t('200ml', .5, .15, .10, a), c.t(nm, .5, .84, .11, b)
    for i in range(16):
        a, b, d = (('#b81d24', '#f4e2c0', W), ('#0e4f9e', '#c9d6df', W), ('#c9ccd0', '#1d5fae', '#12397c'), ('#d6a62c', '#7b1f1a', K), ('#1a1a1e', '#c8a35a', '#e8d7a8'), ('#3c9a48', '#e8f2c0', W), ('#f08a1e', '#fff0c8', W), ('#7a3a8c', '#e4c8ec', W))[i % 8]
        nm = ('潮ビール', 'SODA波', '湘風 DRY', '金の麦酒', '深煎り', 'ライム', 'みかん酒', 'ぶどう', 'コーラル', '無糖炭酸', '白波 DRY', '琥珀', '微糖', '青りんご', 'マンゴー', '巨峰')[i]
        c = Card(f'罐{i}')
        a, b = (a, b) if i < 8 else (b, a)
        c.r(0, 0, 1, 1, a)
        for x in (.25, .75):
            if i % 3 == 0:
                c.o(x, .55, .20, b, .26), c.t(nm, x, .55, .075, a)
            elif i % 3 == 1:
                c.poly([(x - .22, .2), (x + .06, .2), (x + .22, .9), (x - .06, .9)], b), c.t(nm, x, .55, .08, a, rot=.25)
            else:
                c.r(x - .23, .40, x + .23, .70, b), c.t(nm, x, .55, .085, a), c.o(x, .82, .06, b)
        c.r(0, .06, 1, .10, b), c.lines(.02, .2, .30, 3, .05, b)
    for i, (nm, a) in enumerate((('鮭', '#e8743c'), ('梅', '#c0283c'), ('昆布', '#3a5a3a'), ('ツナマヨ', '#2c74c0'), ('明太子', '#d8443a'), ('おかか', '#9a5a24'), ('いくら', '#e85a1c'), ('高菜', '#4a8c3a'))):
        c = Card(f'饭团{i}')
        c.r(0, 0, 1, 1, '#1b211c')
        for _ in range(90):
            c.o(RR.random(), RR.random(), .012, RR.choice(('#253026', '#121613', '#2d3a2e')), .006, 5)
        c.r(.22, 0, .78, 1, '#f4f1e6'), c.r(.22, .60, .78, .86, a), c.t(nm, .5, .73, .15 if len(nm) < 3 else .10, W), c.t('手巻おにぎり', .5, .49, .065, K), c.lines(.28, .7, .38, 3, .05, '#8a8a84'), c.code(.40, .08), c.r(.485, .9, .515, 1, '#d02a2a')
    sets = (('rice', 'fry', 'egg', 'green'), ('rice', 'fish', 'green', 'egg'), ('noodle', 'noodle', 'green', 'red'), ('rice', 'fry', 'red', 'green'), ('rice', 'egg', 'fish', 'green'), ('noodle', 'fry', 'green', 'egg'), ('rice', 'fish', 'red', 'egg'), ('green', 'red', 'egg', 'green'))
    for i, (nm, S) in enumerate(zip(('唐揚げ弁当', '鮭弁当', '焼きそば', 'のり弁', '幕の内', '冷やし中華', '海鮮丼', 'サラダ'), sets)):
        c = Card(f'便当{i}')
        c.r(0, 0, 1, 1, '#1a1816'), c.r(.04, .06, .96, .94, '#2c2622')
        food(c, .27, .52, .19, S[0]), food(c, .68, .70, .17, S[1]), food(c, .60, .30, .12, S[2]), food(c, .84, .30, .10, S[3])
        c.r(.0, .42, 1, .56, '#f2ede0'), c.t(nm, .40, .49, .095, '#a8201c'), c.r(.76, .43, .98, .55, '#ffe04a'), c.t(str(RR.choice((398, 450, 498, 540))) + '円', .87, .49, .062, '#c01818')
    for i, (nm, col) in enumerate((('たまごサンド', '#f6cf4a'), ('ハムレタス', '#e58a86'), ('ツナ', '#d8bf94'), ('カツサンド', '#8a4a1c'))):
        c = Card(f'三明治{i}')
        c.r(0, 0, 1, 1, '#f3e6c6'), c.r(0, .30, 1, .70, col)
        for _ in range(60):
            c.o(RR.random(), RR.uniform(.32, .68), .03, RR.choice(('#fff2b0', '#6fae48', col, '#8cc05a' if i else '#ffe27a')), .018, 7)
        for y in (.27, .71):
            c.r(0, y, 1, y + .02, '#d9b87a')
        c.r(.30, .0, .70, .26, W), c.t(nm, .5, .14, .062, '#2c5a2c'), c.r(.0, .92, 1, 1, '#4f9a46')
    for i, (nm, a, b) in enumerate((('メロンパン', '#cfe08a', '#4a8a2c'), ('あんぱん', '#a8622a', '#c22a2a'), ('カレーパン', '#c8842c', '#7a3a14'), ('クリーム', '#e6b866', '#2a5aa8'))):
        c = Card(f'面包{i}')
        c.r(0, 0, 1, 1, '#f4efe2'), c.o(.5, .40, .36, '#6a3a16', .28), c.o(.5, .42, .34, a, .26), c.o(.42, .52, .14, '#ffffff', .06), c.o(.42, .515, .15, a, .055)
        c.r(0, .74, 1, 1, b), c.t(nm, .5, .87, .13 if len(nm) < 5 else .11, W), c.code(.76, .04)
    for i, (nm, a, b) in enumerate((('しょうゆ', '#c4231d', '#f7e4b8'), ('みそ', '#c9772a', '#fff0d0'), ('カレー', '#e0a020', '#5a2a10'), ('しお', '#2f86b8', '#ffffff'), ('とんこつ', '#f0e0c0', '#a02018'), ('海鮮', '#1c6a78', '#f2e6c4'), ('天ぷらそば', '#2f6b3a', '#f6e08a'), ('担々麺', '#7a1512', '#f2b03a'))):
        c = Card(f'杯面{i}')
        c.r(0, 0, 1, 1, a), c.r(0, .0, 1, .16, b), c.r(0, .84, 1, .90, b)
        for x in (.25, .75):
            c.o(x, .50, .20, b, .27), c.t(nm, x, .58, .085 if len(nm) < 5 else .062, a), c.t('湘南麺房', x, .42, .05, a), c.t('3分', x, .08, .07, a)
    for i in range(16):
        nm = ('うすしお', 'のり塩', 'コンソメ', '枝豆', 'えびせん', 'ポップコーン', 'チョコ', 'グミ ぶどう', 'のど飴', 'クッキー', '柿の種', 'せんべい', 'おこめ', 'ナッツ', 'キャラメル', 'いか天')[i]
        a, b, d = (('#f2c21e', '#d8261c', W), ('#1f7a48', '#f4e28a', W), ('#c8501c', '#ffdf8a', W), ('#5aa03c', '#f0f4c8', W), ('#e0402a', '#ffe9c0', W), ('#d8d8de', '#c01c30', '#c01c30'), ('#4a2414', '#e2b45a', '#f6e0a0'), ('#6c3a94', '#dcb8ee', W))[(i * 3) % 8]
        c = Card(f'袋{i}')
        c.r(0, 0, 1, 1, a), c.r(0, .95, 1, 1, '#d8d4c8'), c.r(0, 0, 1, .05, '#d8d4c8'), c.o(.5, .36, .32, b, .22)
        for _ in range(7):
            x, y = RR.uniform(.26, .74), RR.uniform(.22, .46)
            c.o(x, y, .10, '#b8791e', .07), c.o(x, y + .01, .09, RR.choice(('#f0c860', '#e8b848', '#f6d880')), .06)
        c.poly([(.04, .62), (.96, .70), (.96, .90), (.04, .84)], b), c.t(nm, .5, .765, .15 if len(nm) < 5 else .105, a, rot=.07), c.t('しおかぜ製菓', .5, .60, .05, d), c.code(.74, .07)
    for i in range(16):
        nm = ('湘南日和', '波乗り通信', '江ノ島線の旅', 'カフェ時間', '週刊 海風', '釣り手帖', '猫と坂道', 'NAMI', '暮らしの本', '自転車', '古都を歩く', '夏の台所', '写真の友', '庭しごと', '鉄道画報', '星と灯台')[i]
        s1, s2, s3 = (('#8cc6e8', '#2a78b0', '#e8d6a4'), ('#f6b26a', '#d8543a', '#3a3048'), ('#cfe0d0', '#5a8c5a', '#e8e4d0'), ('#e8d8c4', '#8a5a34', '#f8f0e4'), ('#283a5c', '#4a7ab0', '#f0c060'))[i % 5]
        c = Card(f'刊{i}')
        c.r(0, 0, 1, 1, s1), c.o(.70, .66, .11, '#fff4d8'), c.wave(.44, .03, s2, 1.5), c.wave(.22, .04, s3, 1)
        if i % 3 == 0:
            c.poly([(.30, .42), (.52, .42), (.42, .70)], W), c.r(.28, .39, .56, .42, K)
        elif i % 3 == 1:
            c.r(.18, .28, .72, .46, '#2f6b52'), c.r(.18, .38, .72, .42, '#f2e4b8'), [c.r(.22 + k * .12, .37, .31 + k * .12, .44, '#24343c') for k in range(4)]
        else:
            c.o(.42, .40, .15, K, .20), c.o(.42, .62, .08, '#e6b48c'), c.o(.42, .66, .085, '#3a2418', .06)
        c.r(0, .82, 1, 1, W if i % 2 else s2), c.t(nm, .5, .91, .15 if len(nm) < 5 else .115, s2 if i % 2 else W), c.lines(.06, .40, .20, 3, .05, W, .022), c.t(('8月号', '特集', '保存版')[i % 3], .84, .76, .06, '#c01c1c'), c.code(.78, .03, .16, .07)
    P = (('夏の\nおにぎり', '100円セール', '#f6d33a', '#c8201c'), ('淹れたて\nコーヒー', 'S 110円', '#3a2016', '#f2dcb0'), ('からあげ', '揚げたて', '#d8341c', '#ffe27a'), ('冷やし麺', 'はじめました', '#bfe4f4', '#0f4f9a'), ('アルバイト\n募集', '時給 1,180円', '#ffffff', '#1c7a3c'), ('花火大会', '7月 江の島', '#141c3c', '#ffd070'), ('ソフト\nクリーム', '塩バニラ', '#f8d4dc', '#a02848'), ('宅配便\n受付', '24時間', '#1c6a3c', '#ffffff'))
    for i, (a, b, bg, fg) in enumerate(P):
        c = Card(f'招贴{i}')
        c.r(0, 0, 1, 1, bg), c.r(.0, 0, 1, .22, fg), c.t(b, .5, .11, .11 if len(b) < 7 else .09, bg)
        for k, q in enumerate(a.split('\n')):
            c.t(q, .5, .82 - k * .17, .17 if len(q) < 5 else .14, fg)
        if i in (0,):
            [c.poly([(x - .13, .30), (x + .13, .30), (x, .52)], W) or c.r(x - .05, .30, x + .05, .39, '#1b211c') for x in (.28, .60, .84)]
        elif i == 5:
            for x, y, r in ((.3, .46, .16), (.7, .40, .12)):
                [c.o(x + r * q * math.cos(k * .524), y + r * q * math.sin(k * .524), .014, RR.choice(('#ff6a4a', '#ffe08a', '#8ad0ff')), n=6) for k in range(12) for q in (.4, .7, 1)]
        elif i in (1, 6):
            c.poly([(.38, .28), (.62, .28), (.68, .52), (.32, .52)], W), c.o(.5, .54, .19, '#f4ead8', .06), c.o(.5, .55, .15, '#5a3018' if i == 1 else '#fffaf0', .045)
        else:
            food(c, .5, .42, .13, ('fry', 'noodle')[i % 2]) if i in (2, 3) else c.lines(.2, .8, .5, 4, .06, fg, .02)
    c = Card('价签')                                                              # 一条价签：横着排六张
    c.r(0, 0, 1, 1, '#e9e7de')
    for i in range(4):
        for j in range(4):
            c.r(.01 + i * .25, .02 + j * .25, .24 + i * .25, .23 + j * .25, W if (i + j) % 3 else '#ffe04a'), c.t(str(RR.choice((108, 128, 138, 148, 158, 178, 198, 216, 248))), .15 + i * .25, .10 + j * .25, .10, '#c01818'), c.r(.02 + i * .25, .19 + j * .25, .18 + i * .25, .215 + j * .25, K)
    for nm, head, rows in (('黑板', 'BLUE DOORS', (('Drip Coffee', '480'), ('Cafe Latte', '560'), ('Lemonade', '520'), ('Cold Brew', '580'), ('Iced Tea', '480'))), ('黑板二', 'FOOD', (('Fish Burger', '1,180'), ('Shirasu Toast', '880'), ('Pancake', '980'), ('Curry Rice', '1,080'), ('Gelato', '450')))):
        c = Card(nm)
        c.r(0, 0, 1, 1, '#1d2421')
        for _ in range(26):
            c.o(RR.uniform(.13, .87), RR.uniform(.05, .95), .12, RR.choice(('#1f2724', '#212926', '#1b2220')), .04)
        c.t(head, .5, .87, .115, '#f2efe2'), c.r(.12, .775, .88, .782, '#e8c86a')
        for k, (a, b) in enumerate(rows):
            c.t(a, .36, .67 - k * .125, .072, '#e9e6da'), c.t(b, .82, .67 - k * .125, .072, '#f0cf78')
        c.t('~ since 1987 ~', .5, .05, .045, '#9fc4c8')
    c = Card('贩卖机')                                                             # 机身正面下半截和侧面的印刷
    c.r(0, 0, 1, 1, W), c.wave(.5, .06, '#2a86c8', 1), c.wave(.34, .05, '#12509a', 1.5), c.t('SHIO', .5, .82, .22, '#12509a'), c.t('つめたーい', .5, .62, .10, '#1c6ab8'), c.t('あったかーい', .5, .12, .10, '#ffffff')
    c = Card('屏')
    c.r(0, 0, 1, 1, '#0f4c8a'), c.r(.05, .80, .95, .95, '#e8f0f6'), c.t('お取引を選んでください', .5, .875, .07, '#0f4c8a'), [c.r(.07 + (k % 2) * .45, .56 - (k // 2) * .24, .48 + (k % 2) * .45, .75 - (k // 2) * .24, '#f2b84a' if k % 3 else '#6ac08a') or c.t(('お引出し', 'お預入れ', '残高照会', 'お振込', '通帳', '取消')[k], .275 + (k % 2) * .45, .655 - (k // 2) * .24, .075, K) for k in range(6)]
    c = Card('收银屏')
    c.r(0, 0, 1, 1, '#f0f2f0'), c.r(0, .86, 1, 1, '#1c7a4c'), c.t('いらっしゃいませ', .5, .93, .08, W), c.lines(.06, .5, .76, 6, .08, '#68707a', .025), c.r(.56, .40, .95, .80, '#ffe9a8'), c.t('¥648', .755, .60, .13, '#c01818'), [c.r(.06 + k * .23, .08, .26 + k * .23, .24, ('#e85a3a', '#3a8ad0', '#4aa85a', '#e8b03a')[k]) for k in range(4)]
    c = Card('热食')
    c.r(0, 0, 1, 1, '#e8ddc4'), [food(c, .17 + (k % 3) * .33, .75 - (k // 3) * .5, .15, 'fry') for k in range(6)]
    c = Card('地垫')
    c.r(0, 0, 1, 1, '#2a3230'), [c.r(k / 26, 0, k / 26 + .012, 1, '#1c2221') for k in range(26)], c.t('しおかぜマート', .5, .5, .10, '#8fd0b8')
    for i in range(4):
        c = Card(f'书脊{i}')
        c.r(0, 0, 1, 1, '#151210')
        x = .0
        while x < .97:
            w, h = RR.uniform(.035, .075), RR.uniform(.80, 1.)
            col = RR.choice(('#e8e0cc', '#a83a2c', '#28506e', '#d8a83c', '#3f6a4a', '#f4f0e6', '#5c3a58', '#c86a3a', '#8a9aa4', '#23262c'))
            c.r(x, 0, min(x + w - .003, 1), h, col), c.r(x, h * .12, min(x + w - .003, 1), h * .14, W), c.t(RR.choice(('海辺の話', '湘南歩き', '珈琲帖', '波と風', '旅の本', '花図鑑', '夏の終り')), x + w / 2, h * .60, w * .62, K if col in ('#e8e0cc', '#f4f0e6', '#d8a83c') else W, vert=True)
            x += w
    c = Card('电视')
    c.r(0, 0, 1, 1, '#9fd0ea'), c.o(.72, .80, .07, '#fff6da'), c.poly([(.30, .46), (.55, .76), (.60, .75), (.84, .46)], '#5a7492'), c.poly([(.45, .64), (.55, .76), (.60, .75), (.70, .63), (.62, .66), (.56, .62), (.51, .66)], W), c.wave(.46, .008, '#2f7ca8', 3), c.wave(.24, .02, '#e4d2a4', 1), c.r(.03, .04, .42, .13, '#c8201c'), c.t('湘南のいま', .225, .085, .06, W)
    for i in range(2):
        c = Card(f'画{i}')
        c.r(0, 0, 1, 1, '#f6f2e8'), c.r(.08, .08, .92, .92, '#c8dfe8' if i else '#f2cfa0'), c.o(.60, .62, .13, '#f6e8c0' if i else '#e05a34'), [c.wave(.42 - k * .09, .025, ('#2a5a84', '#3f7ca6', '#6aa4c4')[k] if i else ('#b8482c', '#7a2c34', '#38243c')[k], 1.5 + k, .08) for k in range(3)], c.r(0, 0, .08, 1, '#f6f2e8'), c.r(.92, 0, 1, 1, '#f6f2e8')
    c = Card('日历')
    c.r(0, 0, 1, 1, '#fbfaf6'), c.r(0, .55, 1, 1, '#7ab4d4'), c.wave(.70, .02, '#2f6c94', 2, .55), c.t('8', .12, .48, .12, '#c01c1c'), [c.t(str(k + 1), .09 + (k % 7) * .137, .36 - (k // 7) * .075, .05, '#c01c1c' if k % 7 == 0 else K) for k in range(31)]
    for i, (a, bg, fg) in enumerate((('おにぎり', '#d8281c', W), ('珈琲', '#1c7a5c', '#fff4d0'), ('からあげ', '#f2b01c', '#8a1a10'))):   # 旗：文字竖着，占格子中间半宽
        c = Card(f'旗{i}')
        c.r(0, 0, 1, 1, bg), c.r(0, .90, 1, 1, fg), c.r(0, 0, 1, .07, fg), c.t(a, .5, .48, .21, fg, vert=True, sx=2.4)
    c = Card('烟柜')
    c.r(0, 0, 1, 1, '#d8d8d4')
    for j in range(5):
        for i in range(9):
            col = RR.choice(('#c01c1c', '#f0f0ec', '#1c3c7a', '#1c6a4a', '#c8a84a', '#2a2a2e'))
            c.r(.02 + i * .108, .05 + j * .19, .115 + i * .108, .20 + j * .19, col), c.r(.03 + i * .108, .11 + j * .19, .105 + i * .108, .14 + j * .19, W if col != '#f0f0ec' else '#c01c1c'), c.t(str(j * 9 + i + 1), .067 + i * .108, .032 + j * .19, .026, K)
    c = Card('冰柜')
    c.r(0, 0, 1, 1, '#5cb8e4'), c.wave(.4, .06, '#e8f6fc', 2), c.t('ICE', .5, .74, .28, W), c.t('アイスクリーム', .5, .20, .10, '#1c5a9a')
    c = Card('桶标')                                                              # 三种垃圾的分类标
    for k, (a, col) in enumerate((('燃えるゴミ', '#d8542c'), ('ペットボトル', '#2c74c0'), ('カン・ビン', '#3c9a5a'))):
        c.r(0, k / 3, 1, (k + 1) / 3, col), c.t(a, .5, k / 3 + .17, .13, W)
    c = Card('橱灯')
    c.r(0, 0, 1, 1, '#fff6e4')
    c = Card('木纹')
    c.r(0, 0, 1, 1, '#a07448'), [c.r(0, y, 1, y + RR.uniform(.004, .016), RR.choice(('#8a6038', '#b08454', '#946a40', '#7c5632'))) for y in [RR.random() for _ in range(70)]]


def shoot(path):
    s = bpy.context.scene
    cd = bpy.data.cameras.new('拍')
    cd.type, cd.ortho_scale, cd.clip_end = 'ORTHO', NX, 50
    s.camera = bpy.data.objects.new('拍', cd)
    s.collection.objects.link(s.camera)
    s.camera.location = (NX / 2, -NY / 2, 20)
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, False, 0
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = NX * PX, NY * PX, 100
    s.view_settings.view_transform, s.view_settings.look = 'Standard', 'None'
    s.render.image_settings.file_format, s.render.image_settings.quality = 'WEBP', 88
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    kit.reset()
    kit.use('版')
    draw()
    shoot(os.path.join(out, 'goods_c.webp'))
