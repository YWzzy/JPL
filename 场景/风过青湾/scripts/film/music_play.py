import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; from timeline import *; from functools import lru_cache
T, N = table(PL, 32); B = 32 / 60; D = N / 60; at = {x['id']: x['at'] / 60 for x in T}; ln = {x['id']: x['n'] / 60 for x in T}; hd = {x['id']: x['head'] / 60 for x in T}; M = Mix(D); EV = json.load(open(sys.argv[1]))
marimba, pluck, strings, flute, bass, bell, piano = map(lru_cache(None), (marimba, pluck, strings, flute, bass, bell, piano)); hum = lambda s=.005: float(rng.normal(0, s)); print(D, 'bars', N / 128)
CH = {'C': [36, 60, 64, 67, 71, 74], 'D': [38, 62, 66, 69, 72, 74], 'Bm': [35, 59, 62, 66, 69, 74], 'Em': [40, 59, 64, 67, 71, 74], 'G': [43, 59, 62, 67, 71, 74], 'Am': [45, 60, 64, 67, 69, 72], 'G/B': [35, 62, 67, 71, 74, 79]}
A = ['C', 'D', 'Bm', 'Em', 'C', 'D', 'G', 'G/B']; BB = ['Am', 'Bm', 'C', 'D', 'Em', 'D', 'C', 'D']
prog = (['G', 'C', 'G', 'D'] + A + A[:4] + BB[:4] + ['Em', 'C', 'G', 'D', 'Am', 'C', 'D', 'D'] + A + ['C', 'D', 'G', 'G'])[:40]
# 段落：0-3 引子，4-11 主歌，12-19 加鼓，20-27 收下来（便利店、电车、屏障），28-35 副歌，36-39 尾声
for b, c in enumerate(prog):
    v = CH[c]; t0 = b * 4 * B; s = 0 if b < 4 else 1 if b < 12 else 2 if b < 20 else 3 if b < 28 else 4 if b < 36 else 5
    if b == 39:
        for i, m in enumerate([31, 43, 55, 62, 67, 71, 74, 79]): M.add(piano(m, 4, .8), t0 + i * .05, .3 + .06 * i, .5, .8)
        M.add(taiko(1.1, 56), t0, .5, .5); M.add(strings(67, 2, .6, .1, 1.6), t0, .5, .6, .8); M.add(strings(74, 2, .6, .1, 1.6), t0, .5, .6, .7); continue
    pat = [1, 3, 5, 3, 4, 2, 5, 3] if b % 2 == 0 else [1, 4, 3, 5, 2, 4, 5, 4]
    for k in range(8):
        g = {0: .55, 1: .5, 2: .5, 3: .42, 4: .55, 5: .5}[s] * (1.25 if k in (0, 3, 6) else .8); M.add(marimba(v[pat[k]] + 12, .8, g), t0 + k * .5 * B + hum(), .32 + .05 * (k % 3), .28, .95)
        if s in (2, 4) and k % 2: M.add(marimba(v[pat[k - 1]] + 24, .5, .22), t0 + (k * .5 + .25) * B, .7, .35)
    if s >= 1:
        for x, d, g in ([(0, .9, 1), (1.5, .45, .8), (2, .9, .9), (3.5, .45, .7)] if s != 3 else [(0, 3.6, .8)]): M.add(bass(v[0] if v[0] > 34 else v[0] + 12, d * B, .85 * g), t0 + x * B, .5, .05, .95)
    if s in (1, 2, 4, 5):
        for x in ([0, 2] if s == 1 else [0, 1.5, 2, 3.5] if b % 2 else [0, 2, 2.5]): M.add(kick(.75), t0 + x * B, .5, .04)
        for x in (1, 3): M.add(clap(.34 if s > 1 else .22), t0 + x * B, .5, .22)
        for k in range(8): M.add(shaker(.17 if k % 2 else .10), t0 + k * .5 * B + hum(.003), .66, .08)
        if s in (2, 4):
            for k in (3, 6, 11, 14): M.add(rim(.22), t0 + k * .25 * B, .28, .2)
    if s == 3:
        for k in range(4): M.add(shaker(.07 + .012 * (b - 20)), t0 + k * B, .66, .15)
        if b >= 26:
            for k in range(4 if b == 26 else 8): M.add(taiko(.22 + .05 * k * (1 if b == 27 else .5), 70), t0 + k * (1 if b == 26 else .5) * B, .5, .3)
    for i, m in enumerate(v[1:5]): M.add(strings(m, 4 * B, .5, .3, .5), t0, .5, .4, {0: .22, 1: .26, 2: .34, 3: .42, 4: .52, 5: .6}[s])
HK = [[(0, 79, .5), (.5, 83, .5), (1, 86, 1), (2, 83, .5), (2.5, 81, .5), (3, 79, 1)], [(0, 81, 1), (1, 78, .5), (1.5, 81, .5), (2, 86, 1.5), (3.5, 83, .5)], [(0, 81, .5), (.5, 78, .5), (1, 74, 1), (2, 78, 1), (3, 81, 1)], [(0, 79, 1.5), (1.5, 78, .5), (2, 76, 1), (3, 74, .5), (3.5, 76, .5)],
      [(0, 79, .5), (.5, 83, .5), (1, 86, 1), (2, 88, 1), (3, 86, 1)], [(0, 81, 1), (1, 86, .5), (1.5, 85 - 1, .5), (2, 81, 1), (3, 78, 1)], [(0, 79, 2.5), (2.5, 74, .5), (3, 76, .5), (3.5, 78, .5)], [(0, 79, 3)]]
BR = [[(0, 76, 2), (2, 79, 2)], [(0, 78, 1), (1, 74, 3)], [(0, 76, 1), (1, 79, 1), (2, 83, 2)], [(0, 81, 3), (3, 78, 1)]]
def lead(b, l, f, g):
    for x, m, d in l:
        t0 = (b * 4 + x) * B + hum(.004); M.add(pluck(m, 1.5, .9 * g, .65), t0, .58, .35, 1)
        if f: M.add(flute(m, d * B * .93, .5 * g), t0, .44, .45, .8)
for i in range(8): lead(4 + i, HK[i], i >= 4, .85)
for i in range(4): lead(12 + i, HK[i], True, .95); lead(16 + i, BR[i], True, .95)
for i in range(4): lead(20 + i, BR[(i + 2) % 4], i % 2 == 1, .62)
for i in range(8): lead(28 + i, HK[i], True, 1.); [M.add(strings(m, d * B * .9, .5, .08, .3, 4200), (112 + i * 4 + x) * B, .5, .4, .55) for x, m, d in HK[i]]
for i in range(3): lead(36 + i, [HK[4], HK[5], [(0, 86, 2), (2, 91 - 5, 1), (3, 83, 1)]][i], True, 1.)
for b in (4, 12, 28, 36): M.add(swell(2 * B, .28), (b * 4 - 2) * B, .5, .3); M.add(bell(91, 2.4, .25), b * 4 * B, .65, .6)
# —— 环境声 ——
def amb(y, k, g=1, pre=.12): M.add(y, at[k] - pre, .5, .12, g)
amb(stream(ln['01'], .2), '01')
for _ in range(4): M.add(bird(.13), at['01'] + rng.uniform(0, 3), rng.uniform(.1, .9), .4)
for i in range(int(ln['01'] / .36)): M.add(step('stone', .22), at['01'] + i * .36, .5 + .06 * (-1) ** i, .1)
for i in range(int(ln['02'] / .5)): M.add(step('grass' if i < 5 else 'wood', .2), at['02'] + i * .5, .5 + .06 * (-1) ** i, .1)
for i in range(int(ln['04'] / .42)):
    for o in (0, .10, .22): M.add(step('grass', .32), at['04'] + i * .42 + o, .5, .15); M.add(taiko(.13, 90), at['04'] + i * .42 + o, .5, .05)
for k in ('05', '06', '09'): amb(wind(ln[k] + .3, .3), k)
amb(engine(ln['07'] + .2, .22, 62, 104), '07'); amb(engine(ln['08'] + .2, .28, 118, 92), '08'); amb(screech(ln['08'] * .8, .20), '08', 1, -.3); amb(noise(ln['11'] + .2, 80, 900, True) * .03, '11')
for i in range(int(ln['12'] / .5)): M.add(step('stone', .16), at['12'] + i * .5, .5, .1)
for i, m in enumerate((88, 84, 86, 79)): M.add(bell(m, 1.4, .22), at['12'] + 1.1 + i * .27, .5, .3)   # 进店的门铃
amb(crossing(2.9, .15), '13', 1, 0); amb(train(2.7, .55), '13', 1, .5); amb(waves(ln['13'], .12), '13'); amb(waves(ln['14'] + .3, .26), '14'); M.add(swell(1.2, .25), at['14'] + .5, .5, .5)
for i, m in enumerate((81, 86, 90, 93)): M.add(bell(m, 3, .3), at['14'] + 1.62 + i * .07, .3 + .13 * i, .8)   # 碰到屏障
amb(waves(ln['15'] + .2, .62), '15'); amb(stream(ln['15'], .34), '15'); amb(waves(ln['16'], .10), '16'); amb(wind(ln['17'] + .2, .16), '17'); amb(stream(ln['19'] + .2, .14), '19')
for i in range(18): M.add(taiko(.16 * (1.3 if i % 4 == 0 else .7), 78), at['20'] + i * B * .5, .3, .6)
for k in ('20', '21', '22'):
    for t, n, g in EV.get(k, []):
        if n in ('boom', 'boomBig'): M.add(boom(.34 * g * (1.5 if n == 'boomBig' else 1), .1), at[k] + t - hd[k], rng.uniform(.3, .7), .5)
print(M.out(sys.argv[2], 2.0, tail=2.6))
