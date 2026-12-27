import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; from timeline import *; from functools import lru_cache
T, N = table(SC, 48); B = .8; D = N / 60; at = {x['id']: x['at'] / 60 for x in T}; ln = {x['id']: x['n'] / 60 for x in T}; hd = {x['id']: x['head'] / 60 for x in T}; M = Mix(D); piano, pluck, strings, flute, bell = map(lru_cache(None), (piano, pluck, strings, flute, bell)); print(D, 'bars', N / 48 / 4)
CH = {'D': [50, 57, 62, 64, 66, 69], 'D/F#': [42, 57, 62, 64, 66, 69], 'G': [43, 55, 59, 62, 66, 69], 'A': [45, 57, 61, 64, 66, 69], 'Bm': [47, 54, 59, 62, 64, 66], 'F#m': [42, 54, 57, 61, 64, 69], 'Em': [40, 55, 59, 62, 66, 67], 'As': [45, 57, 62, 64, 67, 69]}
BAR = ['D', 'D/F#', 'G', 'A', 'Bm', 'G A', 'G', 'A', 'F#m', 'Bm', 'Em', 'A', 'D', 'D/F#', 'G', 'As A', 'Bm', 'F#m', 'G', 'D/F#', 'Em A', 'G', 'D/F#', 'Em', 'Bm', 'G', 'As A', 'Bm', 'G', 'D', 'A', 'G', 'As A', 'G', 'A', 'F#m Bm', 'G A', 'D']
hum = lambda s=.008: float(rng.normal(0, s))
for b, names in enumerate(BAR):
    cs = names.split(); L = 4 / len(cs); sec = 1 if b < 6 else 2 if b < 10 else 3 if b < 16 else 4 if b < 21 else 5 if b < 27 else 6 if b < 33 else 7
    for j, c in enumerate(cs):
        v = CH[c]; t0 = (b * 4 + j * L) * B; pad = {1: .26, 2: .42, 3: .48, 4: .36, 5: .34, 6: .46, 7: .85}[sec] * (1 + .3 * (b in (25, 26, 31, 32)))
        for i, m in enumerate(v[1:5]): M.add(strings(m, L * B, .5, .55, 1.1), t0, .5, .5, pad)
        if sec in (3, 6, 7): M.add(strings(v[0], L * B, .6, .35, .9, 900), t0, .5, .2, pad * 1.25)
        if sec == 7:
            for m in (v[2] + 12, v[4] + 12): M.add(strings(m, L * B, .5, .5, 1.2, 3600), t0, .5, .6, .42)
        if b == 37:
            for i, m in enumerate([38, 50, 57, 62, 66, 69, 74, 78]): M.add(piano(m, 5, .7), t0 + i * .055, .35 + .05 * i, .5, .8)
            continue
        M.add(piano(v[0], L * B, .62), t0 + hum(), .42, .35, .85)
        pat = {1: [1, 2, 4, 3, 5, 3, 4, 2], 2: [1, 3, 4, 5, 4, 3, 5, 4], 3: [1, 2, 3, 5, 4, 5, 3, 4], 4: [1, 3, 2, 4, 3, 5, 4, 2], 5: [1, None, 3, None, 5, None, 4, None], 6: [1, 3, 5, 3, 4, 3, 5, 4], 7: [1, 3, 5, 4, 5, 3, 4, 5]}[sec]
        for k in range(int(L * 2)):
            q = pat[(k + int(j * L * 2)) % 8]
            if q is None: continue
            m = v[q] + (12 if sec in (2, 5, 7) and k % 2 else 0); vv = .40 + .1 * (k % 4 == 0) + rng.uniform(-.04, .04)
            if sec in (4, 6): M.add(pluck(m + 12 * (sec == 6 and k % 4 == 3), 1.6, vv + .18, .45), t0 + k * .5 * B + hum(.005), .62, .35, .62)
            if sec != 4: M.add(piano(m, .5 * B + .35, vv), t0 + k * .5 * B + hum(), .4 + .04 * q, .4, .8)
TH = {'G': [(0, 74, .5), (.5, 76, .5), (1, 78, 1.5), (2.5, 74, .5), (3, 78, 1)], 'A': [(0, 76, 1.5), (1.5, 73, .5), (2, 76, 1), (3, 81, 1)], 'F': [(0, 78, 1.5), (1.5, 76, .5), (2, 73, 1), (3, 69, 1)], 'B': [(0, 74, 1), (1, 73, .5), (1.5, 71, .5), (2, 74, 2)]}
ML = {2: [(0, 74, 1.5), (1.5, 76, .5), (2, 78, 2)], 3: [(0, 76, 1.5), (1.5, 73, .5), (2, 69, 2)], 4: [(0, 71, 1), (1, 74, 1), (2, 78, 1.5), (3.5, 76, .5)], 5: [(0, 74, 2), (2, 76, 2)], 6: TH['G'], 7: TH['A'], 8: TH['F'], 9: TH['B'],
      10: [(0, 79, 1), (1, 78, .5), (1.5, 76, .5), (2, 71, 1), (3, 74, 1)], 11: [(0, 76, 2), (2, 73, 1), (3, 76, 1)], 12: [(0, 78, 1.5), (1.5, 81, .5), (2, 78, 1), (3, 74, 1)], 13: [(0, 69, 1), (1, 74, 1), (2, 78, 2)], 14: [(0, 79, 1), (1, 78, 1), (2, 74, 1), (3, 71, 1)], 15: [(0, 74, 2), (2, 73, 2)],
      16: [(0, 71, .5), (.5, 74, .5), (1, 78, 1), (2, 76, 2)], 17: [(0, 73, 1), (1, 76, .5), (1.5, 78, .5), (2, 73, 2)], 18: [(0, 74, 1), (1, 78, 1), (2, 79, 1), (3, 78, 1)], 19: [(0, 76, 1), (1, 74, 1), (2, 69, 2)], 20: [(0, 71, 1), (1, 74, 1), (2, 76, 2)],
      21: [(0, 78, 2), (2, 74, 2)], 22: [(0, 81, 3), (3, 78, 1)], 23: [(0, 79, 2), (2, 76, 2)], 24: [(0, 78, 2), (2, 74, 2)], 25: [(0, 71, 1), (1, 74, 1), (2, 78, 2)], 26: [(0, 76, 2), (2, 81, 2)],
      27: [(0, 78, 1), (1, 76, 1), (2, 74, 2)], 28: TH['G'], 29: [(0, 81, 1.5), (1.5, 78, .5), (2, 76, 1), (3, 74, 1)], 30: TH['A'], 31: [(0, 74, 1), (1, 78, 1), (2, 79, 1), (3, 81, 1)], 32: [(0, 81, 2), (2, 83, 1), (3, 85, 1)], 33: [(0, 86, 1.5), (1.5, 85, .5), (2, 83, 1), (3, 81, 1)], 34: [(0, 85, 1.5), (1.5, 81, .5), (2, 81, 1), (3, 83, 1)], 35: [(0, 81, 1), (1, 78, 1), (2, 78, 1), (3, 81, 1)], 36: [(0, 83, 2), (2, 85, 2)], 37: [(0, 86, 4)]}
for b, l in ML.items():
    for x, m, d in l:
        t0 = (b * 4 + x) * B + hum(.006)
        if 21 <= b < 27: M.add(bell(m, 3.2, .5), t0, .6, .7, .9); M.add(piano(m, d * B, .42), t0, .5, .5, .7); continue
        if 16 <= b < 21: M.add(pluck(m, 2.2, .85, .6), t0, .55, .45, 1.0); M.add(flute(m, d * B, .34), t0, .45, .6, .8); continue
        M.add(flute(m, d * B * .97, .6), t0, .46, .55, .95 if b < 27 else .8)
        if b >= 27: M.add(strings(m, d * B * .95, .5, .12, .5, 4200), t0, .55, .5, .7)
        if b >= 33 or 6 <= b < 10: M.add(piano(m + (0 if b < 33 else -12), d * B, .62), t0, .5, .4, .7)
for i in range(4): M.add(bell(86 + [0, 2, 1, 5][i] - 1 * (i == 2), 3, .32), (24 + i * 4) * B, .7, .8)   # 换季一声铃
for b in range(27, 33):
    for k, v in enumerate([.9, 0, .35, 0, .6, 0, .4, .3 + .3 * (b == 32)]):
        if v: M.add(taiko(v * (.42 + .07 * (b - 27)), 66), (b * 4 + k * .5) * B, .5, .35)
    for k in range(8): M.add(shaker(.10 + .015 * (b - 27)), (b * 4 + k * .5) * B, .7, .15)
M.add(swell(2 * B * 2, .32), 128 * B, .5, .3); M.add(swell(4 * B, .22), 23 * 4 * B + 8 * B, .5, .3)
for b in range(33, 38): M.add(taiko(1. if b == 33 else .75, 56), b * 4 * B, .5, .45); (b < 37) and M.add(taiko(.5, 64), (b * 4 + 2) * B, .5, .4)
# —— 环境声：跟着镜头
def amb(y, k, g=1, pre=.35): M.add(y, at[k] - pre, .5, .12, g)
for k in ('01', '02', '08'):
    for _ in range(int(ln[k] / 1.1)): M.add(bird(.11), at[k] + rng.uniform(0, ln[k]), rng.uniform(.1, .9), .45)
amb(stream(ln['06'] + .8, .38), '06'); amb(stream(ln['09'] + .7, .15), '09'); amb(waves(ln['07'] + .6, .10), '07'); amb(waves(ln['13'] + .9, .42), '13'); amb(waves(ln['12'] + .7, .14), '12'); amb(train(ln['12'] - .3, .34), '12', 1, -.3); amb(crossing(ln['12'] - .2, .11), '12', 1, 0)
for k in ('08', '10', '14', '17'): amb(wind(ln[k] + .8, .20), k)
for k in ('15', '16'): amb(wind(ln[k] + .8, .13), k); amb(stream(ln[k] + .8, .07), k)
for i, kd in enumerate(['stone', 'grass', 'stone', 'snow']):
    for s in range(8): M.add(step(kd, .22 if kd != 'snow' else .30), at['04'] + (i * 4 + s * .5) * B + hum(.012), .5 + .08 * (-1) ** s, .12)
for k, kd in [('05a', 'stone'), ('05b', 'grass'), ('05c', 'stone'), ('05h', 'stone'), ('05d', 'grass'), ('05e', 'stone'), ('05f', 'snow'), ('05g', 'snow')]:
    for s in range(int(ln[k] / (.5 * B) + .01)): M.add(step(kd, .24), at[k] + s * .5 * B + hum(.01), .5 + .08 * (-1) ** s, .12)
for k in ('18', '19'):
    for t, n, g in json.load(open(sys.argv[1])).get(k, []):
        if n in ('boom', 'boomBig'): M.add(boom(.36 * g * (1.6 if n == 'boomBig' else 1), .1), at[k] + t - hd[k], rng.uniform(.3, .7), .5)
print(M.out(sys.argv[2], 2.8, tail=3.2))
