"""《风过青湾》M4 共用贴图：石、木、灰泥、茅草、瓦。全部用 m4_kit.Painter 一笔一笔画，四边可平铺。

每个函数返回 (颜色图, 破边图)，画过一次就落盘到 贴图_M4/，之后直接读取。
颜色图画的是「中性光下的固有色」，偏中灰，具体木色、瓦色由每块板、每片瓦的顶点色去乘。
"""
import sys

import numpy as np

K = sys.modules["m4_kit"]


def stone():
    """暖灰石面：一格 1.6 m。软晕铺大面，几笔宽枯笔压在上面，色差收得很窄，只留零星暗坑和亮边。"""
    def paint():
        p = K.Painter("TEX_M4_Stone", 1024, 1.6, "#C9BFA9", seed=21)
        big = ["#D3C9B3", "#C9BFA9", "#BFB5A0", "#CEC3A8", "#C4C0B1", "#BCB4A3"]
        near = ["#CFC5AF", "#C6BCA6", "#C1B8A4", "#CDC4AD", "#C5C1B3"]
        p.strokes(90, (0.4, 1.0), (0.25, 0.55), big, ang=(0.1, 0.5), brush="wash", alpha=0.9, brk=(0.15, 0.85))
        p.strokes(260, (0.18, 0.46), (0.06, 0.15), near, ang=(0.1, 0.3), brush="dry", brk=(0.05, 0.95), grain=0.07, jit=0.02)
        p.strokes(220, (0.10, 0.28), (0.03, 0.07), near + ["#D9D0BB", "#B8AF9D"], ang=(0.1, 0.45), brush="dry", grain=0.08, jit=0.02)
        p.strokes(60, (0.05, 0.14), (0.020, 0.045), ["#B3AA97", "#AFA79A"], ang=(0.1, 0.6), brush="leaf", brk=(0.0, 0.3))
        p.strokes(70, (0.012, 0.030), (0.008, 0.016), ["#9C9382", "#A39A89"], ang=(0, 2), brush="dab", brk=(0, 0.2))
        p.strokes(12, (0.10, 0.26), (0.005, 0.009), ["#9F9684", "#A69D8B"], ang=(0.2, 0.5), brush="line", brk=(0, 0.2))
        p.strokes(46, (0.06, 0.18), (0.012, 0.026), ["#DFD7C4", "#DCD4C2"], ang=(0.1, 0.4), brush="dry", brk=(0.8, 1.0))
        return p.render()
    return K.tex("TEX_M4_Stone", paint)


def wood():
    """旧木板：一格 2.0 m（沿纹理）× 1.0 m。长笔顺纹，深浅木筋，少量节疤。"""
    def paint():
        p = K.Painter("TEX_M4_Wood", (2048, 1024), (2.0, 1.0), "#B9AFA0", seed=31)
        t = ["#C4BAAA", "#B9AFA0", "#AEA393", "#BFB29C", "#A79C8E", "#B5AFA6"]
        p.strokes(50, (0.8, 1.6), (0.10, 0.24), t, ang=(0, 0.02), brush="wash", alpha=0.9, brk=(0.25, 0.75))
        p.strokes(420, (0.45, 1.20), (0.025, 0.070), t, ang=(0, 0.015), brush="flat", grain=0.16)
        p.strokes(520, (0.30, 0.90), (0.010, 0.028), t + ["#D0C7B8", "#9A8F81"], ang=(0, 0.02), brush="dry", grain=0.2)
        p.strokes(260, (0.25, 0.80), (0.004, 0.008), ["#85796B", "#7B6F62", "#908475"], ang=(0, 0.02), brush="line", brk=(0, 0.2))
        p.strokes(90, (0.20, 0.60), (0.004, 0.009), ["#D9D1C3", "#D2C8B6"], ang=(0, 0.02), brush="line", brk=(0.8, 1))
        r = np.random.default_rng(8)
        k = np.stack([r.uniform(0, 2, 7), r.uniform(0, 1, 7)], 1)                     # 节疤：绕眼的弯纹 + 深心
        for a, s, c in ((1.0, 1.0, "#9D9283"), (0.72, 0.8, "#8C8071"), (0.40, 0.6, "#74685B")):
            p.strokes(7, (0.10 * a, 0.13 * a), (0.040 * s, 0.050 * s), [c], ang=(0, 0.05), brush="dab", xy=k, brk=(0.1, 0.4))
        return p.render()
    return K.tex("TEX_M4_Wood", paint)


def plaster():
    """旧灰泥：一格 3 m。大片软晕叠出深浅水渍，横向抹痕很淡，少量剥蚀点。颜色接近中性暖白，由顶点色定色。"""
    def paint():
        p = K.Painter("TEX_M4_Plaster", 1024, 3.0, "#DDD2BC", seed=41)
        t = ["#E4DAC6", "#DDD2BC", "#D5C9B1", "#E0D4BA", "#D9D1C1"]
        p.strokes(110, (0.7, 1.9), (0.4, 1.0), t, ang=(0, 0.6), brush="wash", alpha=0.85, brk=(0.15, 0.85))
        p.strokes(60, (0.25, 0.8), (0.15, 0.5), ["#C9BB9F", "#CDBFA2", "#C6B89B"], ang=(1.3, 0.5), brush="wash", alpha=0.55, brk=(0.1, 0.5))
        p.strokes(320, (0.30, 0.90), (0.06, 0.16), t, ang=(0, 0.25), brush="dry", grain=0.05, jit=0.015)
        p.strokes(120, (0.10, 0.30), (0.04, 0.10), ["#CFC2A8", "#E9E1D0"], ang=(0, 0.5), brush="dry", grain=0.06)
        p.strokes(90, (0.02, 0.06), (0.012, 0.03), ["#B9AC92", "#B3A58A"], ang=(0, 2), brush="dab", brk=(0, 0.2))
        p.strokes(16, (0.20, 0.60), (0.006, 0.010), ["#B5A78C", "#AFA188"], ang=(1.2, 0.5), brush="line", brk=(0, 0.2))
        return p.render()
    return K.tex("TEX_M4_Plaster", paint)


def thatch():
    """茅草：一格 1.6 m，草束沿 u 方向（檐口 → 屋脊）。细长叶形笔层层压下来，暗缝在束与束之间。中性麦秆色。"""
    def paint():
        p = K.Painter("TEX_M4_Thatch", 1024, 1.6, "#A88A58", seed=51)
        t = ["#C6A56C", "#B9965C", "#CDB07A", "#AC8850", "#BFA066", "#B08F58"]
        p.strokes(60, (0.6, 1.2), (0.15, 0.35), t, ang=(0, 0.05), brush="wash", alpha=0.7, brk=(0.2, 0.8))
        p.strokes(900, (0.30, 0.70), (0.018, 0.045), ["#8F6F40", "#99794A", "#866839"], ang=(0, 0.05), brush="leaf", brk=(0.0, 0.4))
        p.strokes(1700, (0.25, 0.65), (0.014, 0.034), t, ang=(0, 0.06), brush="leaf", brk=(0.1, 0.95))
        p.strokes(420, (0.20, 0.55), (0.008, 0.018), ["#DCC38F", "#E2CB99", "#D3B67E"], ang=(0, 0.07), brush="leaf", brk=(0.7, 1.0))
        p.strokes(300, (0.15, 0.50), (0.005, 0.010), ["#765930", "#6E5430"], ang=(0, 0.06), brush="line", brk=(0.0, 0.2))
        return p.render()
    return K.tex("TEX_M4_Thatch", paint)
