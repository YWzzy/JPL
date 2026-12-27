# 按 timeline.py 出清单：python3 cut.py 在工作目录写 keep.json（每镜要渲哪些帧）、scenery.txt / play.txt（成片逐帧清单）、ev_s.json / ev_p.json（花火等声音的时刻，配乐对画面用）
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from timeline import *
keep = {'s04': [0, 246], 's05': [138, 438], 's06': [330, 630], 's07': [522, 768]}  # 四季同路：每季各渲一段，前后多留出转场
for nm, L, bf, out in (('s', SC, 48, 'scenery'), ('p', PL, 32, 'play')):
    T, N = table(L, bf); fs, ev = [], {}
    for i, x in enumerate(T):
        t, a, b = tag(nm, i), x['head'], x['head'] + x['n']; fs += [f'hi/{t}_{k:04d}.jpg' for k in range(a, b)]; ev[x['id']] = []
        if t != 'sx': keep[t] = [a, b]
        if os.path.exists(f'hi/{t}.json'): ev[x['id']] = [e for e in json.load(open(f'hi/{t}.json')).get('snd', []) if a / 60 <= e[0] < b / 60]
    open(out + '.txt', 'w').write('\n'.join(fs)); json.dump(ev, open(f'ev_{nm}.json', 'w')); print(out, N, '帧', round(N / 60, 1), '秒，还缺', sum(not os.path.exists(f) for f in fs))
json.dump(keep, open('keep.json', 'w'))
