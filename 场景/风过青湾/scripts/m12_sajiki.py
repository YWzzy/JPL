"""《风过青湾》M12 花火大会的会场：摊位灯笼台船（m12_ginzan 的 build_matsuri）和水上观礼台（桟敷），导出资产包 matsuri、sajiki。

    nice -n 10 /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m12_sajiki.py
原点在台面靠岸一边的正中，台面 z=0，朝 −Y 伸进水里 8.4 米；背后五级木阶下到岸上（z=−1.0）。灯笼、材质借 m12_ginzan。
"""
import importlib.util
import json
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m12_ginzan", S + "/m12_ginzan.py")
G = importlib.util.module_from_spec(spec)
sys.modules["m12_ginzan"] = G
spec.loader.exec_module(G)
Y, R, T, K, X, PG, np = G.Y, G.R, G.T, G.K, G.X, G.PG, G.np
sin, cos, pi, A3, SIDES = G.sin, G.cos, G.pi, G.A3, G.SIDES
W, D = 7.6, 8.4                                                                  # 半宽、进深
WOOD, POST = "#A98058", "#5A4030"


# 会场到处挂着灯，页面同时只亮最近的六盏，照不过来。所以这层暖光直接写进材质：朝下、朝侧面的亮些，朝天的暗些
WARM = "{ float gw = wbNight * mix(.78, .34, smoothstep(.3, .9, N.z)) * (1.0 - occ * .6) / max(wbLampMul(P).r, 1.0); c += mix(base, vec3(.62, .60, .56), wbWhite * .8) * vec3(1.02, .60, .25) * gw; }"


def mats():
    T.M = G.Mats(False)
    for m in T.M.list:
        if not m.name.endswith(("Lit", "Light", "Snow", "Water")) and "wb_web" in m:
            w = json.loads(m["wb_web"])
            w["tail"] = (w.get("tail") or "") + WARM
            m["wb_web"] = json.dumps(w)


def zabuton(a, x, y, c, yaw=0.0):
    with a.at((x, y, .030), yaw):
        a.puff(-.29, .29, -.29, .29, 0, .10, c, "cloth")
        a.orb(0, 0, .092, .018, col="#EBD9B4", mat="cloth", n=5, m=3)
    a.mark("seat", (x, y, .13), yaw)


def tray(a, x, y, r):
    """矮几：酒壶、毛豆、团子、西瓜。"""
    a.B(x - .42, x + .42, y - .28, y + .28, .26, .30, "#8E3A2C", "paint", b=.01)
    for sx in SIDES:
        for sy in SIDES:
            a.b(x + sx * .36 - .02, x + sx * .36 + .02, y + sy * .22 - .02, y + sy * .22 + .02, .03, .26, "#3A2622", "paint", "tb")
    R.bottle(a, x - .28, y + .10, .30, .036, .20, "#E9E4D6")
    for q in (-.14, .30):
        R.cup(a, x + q, y - .14, .30, .030, .05)
    R.dish(a, x + .06, y + .08, .30, .10, "#5E8A8E")
    for k in range(14):
        a.orb(x + .06 + r.normal(0, .035), y + .08 + r.normal(0, .03), .325 + .006 * (k % 3), .020, .010, .008, "#7DA648", "paint", 5, 3)
    R.dish(a, x + .30, y + .10, .30, .09, "#F1ECDF")
    for k in range(3):
        a.orb(x + .27 + k * .035, y + .10, .345, .020, col=["#E9A3B0", "#F4F1E6", "#8FB36A"][k], mat="paint", n=6, m=4)


def main():
    K.stage(floor=None)
    mats()
    G.reset()
    coll = K.ensure_coll("AST_M12_matsuri")
    G.build_matsuri(coll)
    X.export("matsuri", coll)
    G.reset()
    coll = K.ensure_coll("AST_M12_sajiki")
    a = G.Asm("SAJIKI", 1901)
    r = a.rng
    n = 40
    for i in range(n):                                                            # 台面：一条条长板，板头错开
        y0, y1 = -D * i / n, -D * (i + 1) / n
        x = -W
        while x < W - .05:
            w = min(r.uniform(2.6, 4.2), W - x)
            w = W - x if W - x - w < 1.0 else w
            a.B(x + .004, x + w - .004, y1 + .004, y0 - .004, -.06 + r.normal(0, .0015), r.normal(0, .0015), K.srgb(WOOD) * r.uniform(.86, 1.10), b=.007, wear=.6)
            x += w
    for x in np.linspace(-W + .3, W - .3, 6):                                    # 桩、梁
        a.beam((x, .1, -.18), (x, -D - .1, -.18), .16, .22, POST, segs=3, b=.014)
        for y in np.linspace(-.3, -D + .3, 5):
            a.turn([(.13, -4.6), (.125, -.28)], x, y, 0, "#6B5140", "dark", 9)
    for y in (-.05, -D + .05):
        a.beam((-W, y, -.10), (W, y, -.10), .10, .20, POST, segs=4, b=.012)
    for k in range(5):                                                            # 背后的台阶
        z = -.20 * (k + 1)
        a.B(-1.8, 1.8, .06 + k * .30, .40 + k * .30, z - .05, z, K.srgb(WOOD) * r.uniform(.9, 1.06), b=.010)
        Y.walk("st", Y.rect(-1.8, 1.8, .05 + k * .30, .37 + k * .30, z))
    for s in SIDES:
        a.beam((s * 1.72, .02, -.12), (s * 1.72, 1.56, -1.12), .07, .24, POST, b=.010)
    Y.walk("deck", Y.rect(-W, W, -D, .06, 0))
    # 矮栏：坐着看不挡视线，走着不会掉下去
    def low(p0, p1, posts):
        p0, p1 = A3(*p0), A3(*p1)
        for t in np.linspace(0, 1, posts):
            p = p0 + (p1 - p0) * t
            a.B(p[0] - .045, p[0] + .045, p[1] - .045, p[1] + .045, -.02, .50, POST, b=.012)
        for z, w in ((.47, .075), (.22, .045)):
            a.beam(p0 + A3(0, 0, z), p1 + A3(0, 0, z), w, w, POST, segs=3, b=.010)
    low((-W + .06, -D + .06, 0), (W - .06, -D + .06, 0), 9)
    for s in SIDES:
        low((s * (W - .06), -D + .06, 0), (s * (W - .06), -.10, 0), 6)
        low((s * (W - .06), -.10, 0), (s * 2.0, -.10, 0), 4)
        Y.col(*sorted((s * (W - .14), s * W)), -D, 0, -.3, .56)
        Y.col(*sorted((s * 2.0, s * W)), -.16, -.02, -.3, .56)
    Y.col(-W, W, -D, -D + .12, -.3, .56)
    # 四角灯柱，之间牵灯笼
    P = [(-W + .06, -D + .06), (W - .06, -D + .06), (W - .06, -.10), (-W + .06, -.10)]
    for x, y in P:
        a.turn([(.065, 0), (.050, 3.3), (.075, 3.32), (.002, 3.42)], x, y, 0, POST, "wood", 8)
    for (x0, y0), (x1, y1), m, inner in ((P[1], P[2], 7, 1), (P[2], P[3], 12, 1), (P[3], P[0], 7, 1)):
        t = np.linspace(0, 1, 15)
        sag = .62
        a.tube(np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 3.28 - sag * 4 * t * (1 - t)], 1), .011, G.IRON, "metal", 4, False)
        for k in range(m):
            u = (k + .5) / m
            G.chochin(a, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 3.28 - sag * 4 * u * (1 - u) - .02, .92, "#D8483A" if k % 2 else "#F8EED6")
    for x, y, reach in ((-W, -D / 2, 6.0), (W, -D / 2, 6.0), (0, -.2, 6.5)):
        a.mark("lantern", (x, y, 2.6), 0, reach=reach)
    # 红毡、坐垫、矮几。正前方中间空出来给人站
    C = ["#3E5E86", "#D9A441", "#8E9A5A", "#B5544A", "#6C5A86"]
    for s in SIDES:
        for y in (-6.6, -4.1):
            a.b(s * 2.0, s * 7.0, y - .95, y + .95, .004, .026, "#B5352B", "cloth", "b", wear=0)
            tray(a, s * 4.5, y + .02, r)
            for k, (dx, dy) in enumerate(((-1.35, .1), (1.35, .1), (-1.35, .72), (1.35, .72))):
                zabuton(a, s * 4.5 + dx, y + dy - .35, C[(k + int(-y)) % 5], r.uniform(-.12, .12))
    for x in (-1.6, 1.6):                                                          # 行灯
        a.B(x - .13, x + .13, -D + .32, -D + .58, 0, .05, "#3A2B26", b=.008)
        a.b(x - .105, x + .105, -D + .345, -D + .555, .05, .42, "#FBF1D8", "lamp", "tb", 0)
        for sx in SIDES:
            for sy in SIDES:
                a.b(x + sx * .11 - .010, x + sx * .11 + .010, -D + .45 + sy * .11 - .010, -D + .45 + sy * .11 + .010, .05, .44, "#3A2B26", skip="tb")
    ob = a.done(coll)
    K.bake_occ(ob, dist=.8, rays=24, floor=False)
    G.helpers(coll, "saj")
    X.export("sajiki", coll)


if __name__ == "__main__":
    main()
