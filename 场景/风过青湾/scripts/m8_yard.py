"""《风过青湾》M8 山脚城镇的院子：围墙院门、花木、杂物、冬天的雪人雪灯。导出资产包 jyard。

    nice -n 10 /Applications/Blender.app/Contents/MacOS/Blender -b -t 2 --factory-startup --python-exit-code 1 --python m8_yard.py -- jyard
调试：M8_ONLY=BlockWall,TileWall 只建这几件（不导出）；M8_SHOT=<目录> 出检查图；M8_SCENE=spring,winter 摆一座院子看整体；M4_REPAINT=<贴图名> 重画贴图。

约定：1 单位 = 1 米；每件原点在底面中心、贴地，正面朝 -Y；自定义属性 w、d、h（米），solid=1 挡路。各件错开摆放，页面按物体名取用。
分段件（墙、篱、小径）沿 X 严格 2 米，两端截面逐点相同，可以首尾相接；<名>_end 是收头柱，摆在一溜墙的端点上。墙脚往地下多做 0.2 米，坡地上不露缝。
<名>_snow 是同原点的厚雪盖，WINTER_* 只在雪天出现；雪一律用 MAT_M8_Snow。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m7_rooms", S + "/m7_rooms.py")
R7 = importlib.util.module_from_spec(spec)
sys.modules["m7_rooms"] = R7
spec.loader.exec_module(R7)
T, K, X, PG = R7.T, R7.K, R7.X, R7.PG

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE, UP, SIDES = "TEX_M8_Yard_", A3(0, 0, 1), (-1, 1)
SHOT, WHITE = os.environ.get("M8_SHOT", ""), "#FFFFFF"
lin = lambda hexes: np.array([K.to_lin(h) for h in ([hexes] if isinstance(hexes, str) else hexes)])
smooth = K.smoothstep
noise = lambda x, y, s=0: K.perlin(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)), s)


# ============================================================================ 贴图
def tex_granite():
    """花岗岩与混凝土：一格 1.2 m。大片冷暖软晕，中笔横抹，密密的深浅晶点，几处小坑和竖着淌下来的水痕。"""
    def paint():
        p = K.Painter(PRE + "Granite", 1024, 1.2, "#C6C3B9", seed=801)
        t = ["#CDCAC0", "#C6C3B9", "#BDBAB0", "#CBC6B8", "#C0C0BA"]
        p.strokes(90, (.35, .9), (.18, .45), t, ang=(0, .6), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(260, (.10, .34), (.03, .08), t, ang=(.1, .5), brush="dry", grain=.06, jit=.014, brk=(.1, .9))
        p.strokes(36, (.16, .5), (.02, .05), ["#B3B1A6", "#B9B5A6", "#D5D2C8"], ang=(pi / 2, .03), brush="dry", grain=.05, brk=(.15, .6))
        p.strokes(1100, (.004, .010), (.003, .007), ["#AFADA5", "#D9D6CD", "#A9A69E", "#DFDCD3", "#B8B4A9"], ang=(0, 2), brush="dab", brk=(.05, .95))
        p.strokes(200, (.03, .09), (.006, .014), ["#D3D0C6", "#B4B1A7"], ang=(.1, .5), brush="leaf", brk=(.1, .9))
        p.strokes(46, (.007, .015), (.005, .010), ["#99968D", "#A09C91"], ang=(0, 2), brush="dab", brk=(0, .2))
        p.strokes(16, (.06, .16), (.04, .09), ["#B7B9A2", "#BDBEA9"], ang=(0, 1.5), brush="wash", alpha=.6, brk=(.1, .4))
        return p.render()
    return K.tex(PRE + "Granite", paint)


def tex_leaf():
    """叶丛：一格 1 m。暗底上一簇簇五片叶往四周张开，由暗到亮叠三层，缝里留着深影。篱和灌木的芯用它，叶簇之间透出来的也是叶子。"""
    def paint():
        p = K.Painter(PRE + "Leaf", 1024, 1.0, "#3F5C2F", seed=811)
        p.strokes(70, (.18, .45), (.12, .28), ["#38532B", "#466635", "#314A27"], ang=(0, 1.5), brush="wash", alpha=.9, brk=(.1, .6))
        for n, k, L, W, cols, brk in ((95, 5, (.075, .115), (.034, .050), ["#446632", "#4D7238", "#3B5A2D"], (.1, .6)), (80, 5, (.070, .110), (.032, .048), ["#5A8240", "#658F47", "#507639"], (.2, .8)), (34, 5, (.060, .095), (.028, .042), ["#7AA452", "#88B25B", "#6E974A"], (.4, .95))):
            c = np.repeat(p.rng.uniform(0, 1, (n, 2)), k, 0)
            t = (np.tile(np.arange(k), n) + p.rng.uniform(-.25, .25, n * k)) * TAU / k + np.repeat(p.rng.uniform(0, TAU, n), k)
            p.strokes(n * k, L, W, cols, xy=c + .042 * np.stack([np.cos(t), np.sin(t)], 1), ang=lambda x, y, t=t: t, flip=False, brush="leaf", grain=.10, jit=.05, brk=brk)
            p.strokes(n, (.012, .022), (.010, .018), ["#2C4222", "#334D28"], brush="dab", ang=(0, 2), xy=c[::k], brk=(0, .2))
        return p.render()
    return K.tex(PRE + "Leaf", paint)


# 印花图集 4 × 4 m：左、下、右、上
PR = dict(koi=(.05, 3.10, 2.05, 3.95), sheet=(2.15, 2.65, 3.95, 3.95), towel1=(.05, 1.95, .75, 3.0), towel2=(.85, 1.95, 1.55, 3.0), quilt=(1.65, 1.45, 2.85, 2.55), melon=(2.95, 1.65, 3.95, 2.55),
          plate1=(.05, 1.50, .85, 1.85), plate2=(.95, .85, 1.25, 1.85), news=(.05, .60, .85, 1.40), foam=(1.65, .95, 2.85, 1.35), can=(2.95, 1.10, 3.40, 1.55), bottle=(3.50, 1.10, 3.95, 1.55),
          seed1=(.05, .05, .35, .50), seed2=(.45, .05, .75, .50), seed3=(.85, .05, 1.15, .50), seed4=(1.25, .05, 1.55, .50), fan=(1.65, .05, 2.45, .85), paw=(2.55, .55, 3.35, .85), crate=(2.55, .05, 3.35, .45), radio=(3.45, .05, 3.95, .95))


def pr_uv(n, st, m=.012):
    x0, y0, x1, y1 = PR[n]
    return [(x0 + m + s * (x1 - x0 - 2 * m), y0 + m + t * (y1 - y0 - 2 * m)) for s, t in st]


def tex_print():
    """布纹、名牌、菜籽袋、报纸、西瓜断面：都是原创图案，字用 m5_town 的笔画。鲤鱼旗只画鳞，颜色由顶点给。"""
    def paint():
        p, r = K.Painter(PRE + "Print", 2048, 4.0, "#E2DCCD", tile=False, seed=802), np.random.default_rng(82)
        at, dot, write = R7.at, R7.dot, R7.write
        bg = lambda n, cols, k=6, horiz=True: R7.fill(p, *PR[n], cols, k, horiz, over=1.0)
        # 鲤鱼鳞：一排排半圆，近白，暗弧加亮边
        bg("koi", ["#F4F1EA", "#ECE8DF", "#F0ECE3"], 6)
        x0, y0, x1, y1 = PR["koi"]
        q = .125
        for i in range(int((x1 - x0 - .16) / q * 1.18)):
            for j in range(-1, 7):
                x, y = x1 - .10 - i * q / 1.18, y0 + (j + .5 * (i % 2) + .5) * q
                if y0 + .05 < y < y1 - .05:
                    dot(p, x, y, q * 1.16, "#8E8B84")
                    dot(p, x + .013, y, q * 1.02, ("#FBF9F3", "#EFECE4", "#F6F3EB")[(i + j) % 3])
                    at(p, [(x - .02, y)], q * .62, q * .20, "#DAD6CB", 0, "leaf")
        # 床单：白底上几枝蓝印草花
        bg("sheet", ["#F6F3EA", "#F1EDE2", "#F8F5EE"], 9)
        x0, y0, x1, y1 = PR["sheet"]
        for i in range(5):
            for j in range(4):
                x, y = x0 + .20 + i * .35 + .16 * (j % 2), y0 + .18 + j * .32
                if x > x1 - .10:
                    continue
                at(p, [(x, y - .06)], .12, .010, "#7E9FB4", 1.4, "line")
                at(p, [(x - .045, y - .05), (x + .045, y - .07)], .070, .026, "#8FAEBB", [.6, -.6][j % 2], "leaf")
                R7.petals(p, r, x, y + .02, .085, ("#6F93B4", "#C98F9C")[(i + j) % 2])
        for y in (y0 + .035, y1 - .035):
            at(p, [((x0 + x1) / 2, y)], x1 - x0 - .06, .022, "#7E9FB4", 0)
        # 毛巾两条
        bg("towel1", ["#F2EEE2", "#ECE7DA"], 6)
        x0, y0, x1, y1 = PR["towel1"]
        for k, (y, w, c) in enumerate(((.10, .07, "#4E7FA3"), (.20, .025, "#4E7FA3"), (.86, .025, "#D9785C"), (.95, .07, "#D9785C"))):
            at(p, [((x0 + x1) / 2, y0 + y)], x1 - x0 - .03, w, c, 0, da=0)
        for k in range(7):
            at(p, [(x0 + .10 + k * .083, (y0 + y1) / 2)], .48, .016, "#B9CBD3", pi / 2, da=.004)
        bg("towel2", ["#F3D9A2", "#EFD094", "#F6E0B0"], 6)
        x0, y0, x1, y1 = PR["towel2"]
        for i in range(4):
            for j in range(6):
                dot(p, x0 + .11 + i * .16, y0 + .12 + j * .165, .075, "#FBF5E6")
                dot(p, x0 + .11 + i * .16, y0 + .12 + j * .165, .034, "#E08A4A")
        # 被面：红地白格里开花
        bg("quilt", ["#C65A50", "#BC5048", "#CE655A"], 7)
        x0, y0, x1, y1 = PR["quilt"]
        for k in range(1, 4):
            at(p, [(x0 + k * .30, (y0 + y1) / 2)], y1 - y0 - .04, .022, "#F0DCC4", pi / 2, da=0)
        for k in range(1, 4):
            at(p, [((x0 + x1) / 2, y0 + k * .275)], x1 - x0 - .04, .022, "#F0DCC4", 0, da=0)
        for i in range(4):
            for j in range(4):
                R7.petals(p, r, x0 + .15 + i * .30, y0 + .137 + j * .275, .15, ("#F6E6D2", "#F0C978", "#E9A9A2")[(i * 2 + j) % 3], "#8E3B36")
        # 西瓜断面
        bg("melon", ["#4E7F42", "#477639"], 6)
        x0, y0, x1, y1 = PR["melon"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for d, c in ((.88, "#3F6E38"), (.84, "#E9EFCB"), (.77, "#F0B9A0"), (.73, "#E0564A"), (.50, "#E8655A"), (.26, "#EF7C6C")):
            dot(p, cx, cy, d, c)
        for k in range(22):
            a, q = k * 2.4, .12 + .20 * ((k * 7) % 11) / 11
            at(p, [(cx + q * cos(a), cy + q * sin(a))], .036, .018, "#3A2A24", a, "leaf")
        # 门牌
        bg("plate1", ["#F1ECDF", "#EAE4D5"], 4)
        x0, y0, x1, y1 = PR["plate1"]
        write(p, r, "青山", x0 + .13, y0 + .055, .25, "#2E2A28", 1.16)
        bg("plate2", ["#C79C68", "#BC9160", "#D0A672"], 4, False)
        x0, y0, x1, y1 = PR["plate2"]
        write(p, r, "花山", x0 + .055, y0 + .60, .20, "#2E2522", 1.75, True)
        # 报纸
        bg("news", ["#E3DECF", "#DBD5C5", "#E8E3D6"], 5)
        x0, y0, x1, y1 = PR["news"]
        at(p, [(x0 + .30, y1 - .09)], .46, .085, "#4A4844", 0, da=0)
        R7.fill(p, x0 + .06, y0 + .30, x0 + .36, y0 + .56, ["#8E9CA0", "#7D8D93", "#A7B1B1"], 4)
        for k in range(12):
            at(p, [(x0 + .57, y0 + .06 + k * .045)], .36, .011, "#8C887E", 0, "dry", da=.004)
        for k in range(5):
            at(p, [(x0 + .21, y0 + .05 + k * .045)], .28, .011, "#8C887E", 0, "dry", da=.004)
        # 泡沫箱、易拉罐、瓶子
        bg("foam", ["#F2F1EC", "#EAE9E3"], 4)
        x0, y0, x1, y1 = PR["foam"]
        at(p, [((x0 + x1) / 2, y0 + .05), ((x0 + x1) / 2, y1 - .05)], x1 - x0 - .02, .035, "#5C8FB6", 0, da=0)
        at(p, [(x0 + .60, y0 + .20)], .46, .15, "#4E7FA8", 0, "leaf")
        at(p, [(x0 + .34, y0 + .24), (x0 + .34, y0 + .16)], .11, .05, "#4E7FA8", .5, "leaf")
        dot(p, x0 + .74, y0 + .215, .022, "#F4F2EA")
        for n, c in (("can", "#D9B24A"), ("bottle", "#5F96B4")):
            bg(n, [c, c], 4)
            x0, y0, x1, y1 = PR[n]
            cx = (x0 + x1) / 2
            if n == "can":
                R7.fill(p, cx - .085, y0 + .09, cx + .085, y0 + .36, ["#F5F1E4"], 3)
                at(p, [(cx, y0 + .36), (cx, y0 + .09)], .16, .03, "#C9C3B2", 0)
            else:
                R7.fill(p, cx - .070, y0 + .07, cx + .070, y0 + .26, ["#F5F1E4"], 3)
                at(p, [(cx, y0 + .32)], .13, .06, "#F5F1E4", pi / 2)
        # 菜籽袋：萝卜、白菜、葱、花
        for n, c in (("seed1", "#E9DDB4"), ("seed2", "#DCE3BE"), ("seed3", "#E6E2C6"), ("seed4", "#F0DDC8")):
            bg(n, [c, c], 4)
            x0, y0, x1, y1 = PR[n]
            cx = (x0 + x1) / 2
            at(p, [(cx, y1 - .045)], .27, .055, {"seed1": "#C2574A", "seed2": "#4E7F42", "seed3": "#5F96B4", "seed4": "#D9785C"}[n], 0, da=0)
            if n == "seed1":
                at(p, [(cx, y0 + .15)], .20, .085, "#FBF8EF", pi / 2, "leaf")
                at(p, [(cx - .03, y0 + .31), (cx, y0 + .33), (cx + .03, y0 + .31)], .12, .03, "#5E9440", 1.5, "leaf", da=.3)
            elif n == "seed2":
                dot(p, cx, y0 + .18, .19, "#F4F2D8")
                at(p, [(cx - .05, y0 + .22), (cx + .05, y0 + .22), (cx, y0 + .25)], .15, .07, "#8DBB55", 1.5, "leaf", da=.3)
            elif n == "seed3":
                at(p, [(cx - .03, y0 + .14), (cx, y0 + .14), (cx + .03, y0 + .14)], .16, .018, "#FBF8EF", 1.57)
                at(p, [(cx - .035, y0 + .28), (cx, y0 + .29), (cx + .035, y0 + .28)], .17, .020, "#4E8A4A", 1.57, da=.08)
            else:
                R7.petals(p, r, cx, y0 + .20, .19, "#E0564A")
        # 团扇：金鱼
        bg("fan", ["#EAF0EA", "#DFE9E6"], 6)
        x0, y0, x1, y1 = PR["fan"]
        for cx, cy, a, c in ((x0 + .30, y0 + .50, .5, "#E0564A"), (x0 + .52, y0 + .28, -.6, "#E8894A")):
            at(p, [(cx, cy)], .20, .105, c, a, "leaf")
            for e in (-.5, .5):
                at(p, [(cx - .13 * cos(a), cy - .13 * sin(a))], .15, .05, c, a + e, "leaf")
        for k in range(3):
            R7.ring(p, x0 + .56 - k * .02, y0 + .60, .05 + k * .05, .06 + k * .05, "#9CBFC6")
        # 狗窝名牌、木箱、收音机
        bg("paw", ["#F0E6CF", "#EADFC5"], 3)
        x0, y0, x1, y1 = PR["paw"]
        for cx in (x0 + .20, x0 + .58):
            dot(p, cx, y0 + .115, .105, "#B0563F", .85)
            for k in range(4):
                dot(p, cx + (-.063, -.022, .022, .063)[k], y0 + (.185, .215, .215, .185)[k], .040, "#B0563F")
        bg("crate", ["#B98F5C", "#C49A66", "#AE8553"], 4)
        x0, y0, x1, y1 = PR["crate"]
        write(p, r, "山花", x0 + .20, y0 + .09, .20, "#8E3B30", 1.15)
        bg("radio", ["#8E4A3A", "#9A5342"], 4)
        return p.render()
    return K.tex(PRE + "Print", paint)


# ============================================================================ 材质
class Mats(T.Mats):
    """14 种。植物颜色全在顶点上；poly 是车棚的波纹板，背面按透光画，不用真半透明。"""
    POLY = "if (!gl_FrontFacing) c = mix(c, base * vec3(1.02, 1.06, 1.04) * mix(1.0, .22, wbNight), .75);"

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        two = dict(side="double")
        for k, tx, span, web in (("stone", tex_granite(), 1.2, {}), ("rock", K.tex("TEX_M4_Stone"), 1.6, {}), ("plaster", K.tex("TEX_M4_Cottage_Plaster"), 2.4, {}), ("paint", K.tex("TEX_M7_Room_Glaze"), 1.0, {}),
                                 ("wood", K.tex("TEX_M4_Props_Wood"), (2.0, 1.0), {}), ("bark", K.tex("TEX_M4_Woods_PineBark"), (1.2, .6), {}), ("metal", K.tex("TEX_M7_Room_Metal"), .8, {}),
                                 ("cloth", K.tex("TEX_M7_Room_Cloth"), .8, two), ("leaf", tex_leaf(), 1.0, {}), ("poly", K.tex("TEX_M7_Room_Glaze"), 1.0, dict(tail=self.POLY, **two))):
            self.put(k, K.mat_paint("MAT_M8_Yard_" + k.capitalize(), *tx, span), K.mean_hex(tx[0]), web)
        self.put("print", K.mat_paint("MAT_M8_Yard_Print", *tex_print(), 4.0), np.ones(3), two)
        self.put("plant", K.mat_plant("MAT_M8_Yard_Plant"), np.ones(3), dict(two, body="if (!gl_FrontFacing) N = -N;"))
        nt = self.list[-1].node_tree                                                # 背面不翻法线，和网页那句 body 一致，检查图才作数
        nd = {k: nt.nodes.new(t) for k, t in (("g", "ShaderNodeNewGeometry"), ("m", "ShaderNodeMath"), ("v", "ShaderNodeVectorMath"))}
        nd["m"].operation, nd["v"].operation = "MULTIPLY_ADD", "SCALE"
        nd["m"].inputs[1].default_value, nd["m"].inputs[2].default_value = -2.0, 1.0
        nt.links.new(nd["g"].outputs["Backfacing"], nd["m"].inputs[0])
        nt.links.new(nd["g"].outputs["Normal"], nd["v"].inputs[0])
        nt.links.new(nd["m"].outputs[0], nd["v"].inputs["Scale"])
        for q in [q for q in nt.nodes if q.type == "BSDF_DIFFUSE"]:
            nt.links.new(nd["v"].outputs[0], q.inputs["Normal"])
        self.put("lamp", K.mat_flat("MAT_M8_Yard_Lamp", "#F6E2B2"), np.ones(3), dict(glow=1, glowColor="#FFC97A"))
        self.put("snow", K.mat_flat("MAT_M8_Snow", "#F4F7FA"), np.ones(3), two)
        for a, b in (("trim", "paint"), ("pane", "paint"), ("glass", "paint"), ("signcloth", "print"), ("atlas", "print"), ("dark", "wood")):      # 旧件里的小工具按这些名字取材质
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


def vnormal(p):
    """按面积加权的顶点法线。"""
    N = np.zeros_like(p.V)
    for f in p.F:
        q = p.V[list(f)]
        n = np.cross(q[1] - q[0], q[2] - q[0]) if len(f) == 3 else np.cross(q[2] - q[0], q[3] - q[1])
        for i in f:
            N[i] += n
    return unit(N + 1e-12)


GRIMY = ("stone", "rock", "plaster", "paint", "wood", "metal", "bark")


class Asm(R7.Asm):
    """攒一件。cols / marks / walks 一并记下，由 build 落成物体。"""

    def __init__(self, name, seed):
        super().__init__(name, seed)
        self.cols, self.walks, self.grime = [], [], .30

    def put(self, p, mat="wood", col=WHITE, j=0.02, **k):
        if len(p.wear) < len(p.F):                                               # 后补的封口面
            p.wear = np.r_[p.wear, np.zeros(len(p.F) - len(p.wear))]
        if p.uv is None:
            p.uv = np.zeros((sum(map(len, p.F)), 2)) if mat in ("plant", "snow", "lamp") else p.box_uv(self.rng).uv
        if mat == "snow":                                                       # 雪一律整面光滑，不按夹角断边
            k, col, j = dict(k, occ=0.0), WHITE, 0
            if k.get("nrm") is None:
                k["nrm"] = vnormal(p)
        return T.Asm.put(self, p, mat, col, j, **k)

    def paint(self, p, rgb, mat="plant", **k):
        """rgb：逐顶点线性目标色 (n,3)。"""
        rgb = np.broadcast_to(np.asarray(rgb, float), (len(p.V), 3))
        return self.put(p, mat, WHITE, 0, k=rgb if mat == "plant" else rgb / K.to_lin(WHITE), **{"occ": .5 if mat == "plant" else .8, **k})

    def pic(self, cell, P, rect=(0, 0, 1, 1), col=WHITE, mat="print", **k):
        a, b, c, d = rect
        return self.put(T.quad(*[tuple(q) for q in P], pr_uv(cell, [(a, b), (c, b), (c, d), (a, d)])), mat, col, 0, **k)

    def disc(self, cell, c, r, n=16, axis="y", **k):
        t = np.arange(n) * TAU / n + pi / n
        V = [(c[0] + r * cos(q), c[1], c[2] + r * sin(q)) if axis == "y" else (c[0] + r * cos(q), c[1] + r * sin(q), c[2]) for q in t]
        return self.put(K.Piece(V, [tuple(range(n))], None, np.array(pr_uv(cell, np.stack([.5 + .47 * np.cos(t), .5 + .47 * np.sin(t)], 1)))), "print", WHITE, 0, **k)

    def col(self, x0, x1, y0, y1, z1, z0=0.0, yaw=0.0):
        self.cols.append((x0, x1, y0, y1, z0, z1, yaw))

    def mark(self, kind, p, yaw=0.0, **kw):
        self.marks.append((kind, p, yaw, kw))

    def finish(self, coll, at, occ=.55):
        """离地近的地方泛潮、溅泥：越低越暗越青，带一点不匀。"""
        keys = {M.idx[q] for q in GRIMY}
        for i, V in enumerate(self.V):
            if self.grime and self.m[i][0] in keys and V[:, 2].min() < .5:
                q = np.clip(1 - V[:, 2] / .42, 0, 1) ** 1.3 * np.clip(.75 + 1.1 * noise(V[:, 0] * 2.1 + 3, V[:, 1] * 2.1 + V[:, 2] * 3, 9), .2, 1.2) * self.grime
                self.c[i] = self.c[i] * (1 - q[:, None] * A3(1.0, .86, 1.15))
        return self.done(coll, at, None, occ)


M = None

# ============================================================================ 曲面小工具
def skin(R, wrap=True, cap0=False, cap1=False, flip=False, uv=True):
    """(m, n, 3) 截面放样：每圈逆时针、自下而上时法线朝外。"""
    R = np.asarray(R, float)
    m, n = R.shape[:2]
    e = n if wrap else n - 1
    i, j = np.meshgrid(np.arange(m - 1), np.arange(e), indexing="ij")
    j2 = (j + 1) % n
    F = np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4)
    seg = np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1)
    per = np.linalg.norm(np.roll(R, -1, 1) - R, axis=2).mean(0)
    u, v = np.r_[0, np.cumsum(seg)], np.r_[0, np.cumsum(per)]
    uv = np.stack([np.stack([v[j], u[i]], -1), np.stack([v[j + 1], u[i]], -1), np.stack([v[j + 1], u[i + 1]], -1), np.stack([v[j], u[i + 1]], -1)], 2).reshape(-1, 2)
    F = [tuple(f) for f in F.tolist()]
    ex = []
    if cap0:
        F.append(tuple(range(n - 1, -1, -1)))
        ex.append(R[0][::-1, :2])
    if cap1:
        F.append(tuple((m - 1) * n + q for q in range(n)))
        ex.append(R[-1][:, :2])
    p = K.Piece(R.reshape(-1, 3), F, None, np.concatenate([uv, *ex]))
    if flip:
        p.F = [f[::-1] for f in p.F]
        k = 0
        for f in p.F:
            p.uv[k:k + len(f)] = p.uv[k:k + len(f)][::-1].copy()
            k += len(f)
    return p


def grid_normal(G, wrapx=False):
    """(nv, nu, 3) 网格的光滑法线；wrapx 时左右两边当成相接的（分段件接缝处不出折痕）。"""
    if wrapx:
        w = G[:, -1:] - G[:, :1]
        E = np.concatenate([G[:, -2:-1] - w, G, G[:, 1:2] + w], 1)
        du = E[:, 2:] - E[:, :-2]
    else:
        du = np.gradient(G, axis=1)
    return unit(np.cross(du, np.gradient(G, axis=0)))


def sweep(pts, r, n=6, mat_v=1.0):
    return K.tube(np.asarray(pts, float), r, n, caps=False)


def bend(p0, p1, k=6, sag=0.0, wig=0.0, rng=None, up=0.0):
    """两点之间的弯枝：sag 往下坠，up 末端上翘，wig 左右扭。"""
    p0, p1 = A3(*p0), A3(*p1)
    t = np.linspace(0, 1, k + 1)[:, None]
    P = p0 + (p1 - p0) * t
    L = float(np.linalg.norm(p1 - p0))
    P[:, 2] += (-sag * 4 * t * (1 - t) + up * (t ** 3 - t))[:, 0] * L
    if rng is not None and wig:
        w = rng.normal(0, wig * L, (k + 1, 3)) * np.sin(np.linspace(0, pi, k + 1))[:, None] ** .5
        P = P + w
    return P


# ============================================================================ 草木：颜色全在顶点上，叶片朝着叶团外面，法线按整团取，明暗才成片
GREEN = ["#5C8F33", "#6FA63A", "#4C7C34", "#86B848", "#3F6B36"]
LEAF = dict(
    dia=([(-.5, 0, 0), (-.06, -.5, .06), (.5, 0, -.08), (-.06, .5, .06)], [(0, 1, 2), (0, 2, 3)], [.80, .98, 1.12, .98]),
    leaf=([(-.5, 0, 0), (-.14, -.5, .06), (.24, -.36, .02), (.5, 0, -.10), (.24, .36, .02), (-.14, .5, .06)], [(0, 1, 2, 3), (0, 3, 4, 5)], [.78, .96, 1.04, 1.14, 1.04, .96]),
    star=([(-.20, 0, 0)] + [(q * cos(a), q * sin(a), z) for a, q, z in ((-1.95, .42, -.05), (-1.30, .17, .03), (-.85, .56, -.06), (-.42, .20, .03), (0, .62, -.08), (.42, .20, .03), (.85, .56, -.06), (1.30, .17, .03), (1.95, .42, -.05))],
          [(0, i, i + 1) for i in range(1, 9)], [.80, 1.05, .90, 1.10, .90, 1.14, .90, 1.10, .90, 1.05]),
    cross=([(q * cos(a), q * sin(a), z) for a, q, z in ((k * pi / 4, (.52, .37)[k % 2], (0, .05)[k % 2]) for k in range(8))], [tuple(range(8))], [1.08, .86] * 4),
    five=([(q * cos(a), q * sin(a), z) for a, q, z in ((k * pi / 5, (.52, .345)[k % 2], (.15, .03)[k % 2]) for k in range(10))], [tuple(range(10))], [1.10, .80] * 5),
    petal=([(-.5, 0, 0), (.15, -.42, .10), (.5, 0, .04), (.15, .42, .10)], [(0, 1, 2, 3)], [.80, 1.0, 1.08, 1.0]))


def pick(rng, hexes, n, jit=.08):
    return lin(hexes)[rng.integers(0, len(lin(hexes)), n)] * rng.normal(1, jit, (n, 1))


def leaves(a, C, N, size, rgb, wide=.62, droop=.35, soft=.62, shape="dia", sway=.02, occ=.45, ax=None, face=.55, nrm=None):
    """一批叶片。N 是所在叶团的外法线；ax 指定叶尖方向；soft 越大整团越像一块面；nrm 直接给受光法线。"""
    n = len(C)
    if not n:
        return
    C, N = np.asarray(C, float), unit(np.broadcast_to(np.asarray(N, float), (n, 3)))
    size = np.broadcast_to(np.asarray(size, float), (n,))[:, None]
    r = unit(a.rng.normal(0, 1, (n, 3)))
    nf = unit(N + face * r)
    x = unit(np.cross(N, r) + UP * -droop) if ax is None else unit(np.asarray(ax, float) + .25 * r)
    x = unit(x - nf * (x * nf).sum(1, keepdims=True))
    y = np.cross(nf, x)
    P, F, tone = LEAF[shape]
    V = np.stack([C + x * size * q[0] + y * size * wide * q[1] + nf * size * q[2] for q in P], 1)
    m = len(P)
    fa = [tuple(q + i * m for q in f) for i in range(n) for f in F]
    c = np.repeat(np.asarray(rgb, float), m, 0) * np.tile(tone, n)[:, None]
    ln = nf * (1 - soft) + (N if nrm is None else unit(np.broadcast_to(nrm, (n, 3)))) * soft + UP * .10
    a.paint(K.Piece(V.reshape(-1, 3), fa), c, smooth=True, nrm=np.repeat(unit(ln), m, 0), sway=np.repeat(np.broadcast_to(np.asarray(sway, float), (n,)), m), occ=np.repeat(np.broadcast_to(np.asarray(occ, float), (n,)), m))


def blossoms(a, C, N, R, rgb, eye="#E8B93E", petals=5, cup=.18, sway=.02, tilt=.28, wide=.46):
    """一批花：花瓣一片片（每片一个四边形），中间一点花心。"""
    n = len(C)
    if not n:
        return
    C, N = np.asarray(C, float), np.broadcast_to(np.asarray(N, float), (n, 3))
    R = np.broadcast_to(np.asarray(R, float), (n,))[:, None]
    N = unit(unit(N) + a.rng.normal(0, tilt, (n, 3)))
    u = unit(np.cross(N, unit(a.rng.normal(0, 1, (n, 3)))))
    w = np.cross(N, u)
    V, c = [], []
    for k in range(petals):
        t0 = TAU * k / petals
        for t, q, z, s in ((t0, .10, 0, .80), (t0 - wide, .78, cup, 1.0), (t0, 1.05, cup * .8, 1.06), (t0 + wide, .78, cup, 1.0)):
            V.append(C + (u * cos(t) + w * sin(t)) * R * q + N * R * z)
            c.append(rgb * s)
    F = [(4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3) for k in range(petals)]
    if eye:
        e = 4 * petals
        for k in range(4):
            V.append(C + (u * cos(TAU * k / 4) + w * sin(TAU * k / 4)) * R * .27 + N * R * (cup * .6 + .06))
            c.append(np.repeat(lin(eye), n, 0))
        F.append((e, e + 1, e + 2, e + 3))
    m = len(V)
    fa = [tuple(q + i * m for q in f) for i in range(n) for f in F]
    a.paint(K.Piece(np.stack(V, 1).reshape(-1, 3), fa), np.stack(c, 1).reshape(-1, 3), smooth=True, nrm=np.repeat(unit(N + .25 * UP), m, 0), sway=np.repeat(np.broadcast_to(np.asarray(sway, float), (n,)), m), occ=.3)


def grass(a, B, H, W, rgb, lean=.35, sway=.05, dr=None, segs=((0, 1.0), (.4, .92), (.75, .58), (1.0, 0)), droop=.18, tone=(.60, 1.08)):
    """一批草叶、葱叶：从根部弯出去收尖。dr 指定倒向。"""
    n = len(B)
    B = np.asarray(B, float)
    H, W = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (H, W))
    t0 = a.rng.uniform(0, TAU, n)
    dr = np.stack([np.cos(t0), np.sin(t0), 0 * t0], 1) if dr is None else unit(np.asarray(dr, float) + 1e-6)
    sd = np.cross(UP, dr)
    ln = a.rng.uniform(.3, 1.0, n) * lean
    V, c, sw = [], [], []
    for t, w in segs:
        p = B + UP * (H * (t - droop * ln * t * t))[:, None] + dr * (H * ln * t ** 1.8)[:, None]
        for s in (SIDES if w else (0,)):
            V.append(p + sd * (s * w * W / 2)[:, None])
            c.append(rgb * (tone[0] + (tone[1] - tone[0]) * t))
            sw.append(sway * t ** 1.5 * H / .4)
    m, k = len(V), len(segs)
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(k - 2)] + [(2 * k - 4, 2 * k - 3, 2 * k - 2)]
    fa = [tuple(q + i * m for q in f) for i in range(n) for f in F]
    a.paint(K.Piece(np.stack(V, 1).reshape(-1, 3), fa), np.stack(c, 1).reshape(-1, 3), smooth=True, nrm=np.repeat(unit(UP * .9 + dr * .35), m, 0), sway=np.stack(sw, 1).ravel(), occ=.45)


def orb(a, c, r, col, n=8, m=5, lump=.10, mat="plant", low=-1.0, shade=.45, **k):
    """一团：低面椭球带起伏，丛的芯、果子都用它。shade 底下压暗多少。"""
    r = A3(*np.broadcast_to(r, 3))
    ph = np.linspace(math.asin(max(low, -.985)), 1.50, m)
    th = np.arange(n) * TAU / n + a.rng.uniform(0, 6)
    D = np.stack([np.stack([np.cos(p) * np.cos(th), np.cos(p) * np.sin(th), np.full(n, np.sin(p))], 1) for p in ph])
    q = 1 + lump * a.rng.normal(0, .55, D.shape[:2])
    p = skin(A3(*c) + D * q[..., None] * r, cap1=True, cap0=low > -.98)
    N = unit(D / r).reshape(-1, 3)
    if mat in ("plant", "leaf"):
        rgb = lin(col) * (1 - shade * np.clip(.55 - .75 * D[..., 2].reshape(-1), 0, 1))[:, None]
        return a.paint(p, rgb, mat, smooth=True, nrm=N, **k)
    return a.put(p, mat, col, .03, smooth=True, nrm=N, **k)


def ball_dirs(rng, n, low=-.25, up=.45):
    d = unit(rng.normal(0, 1, (n, 3)) * A3(1, 1, .9) + A3(0, 0, up))
    d[:, 2] = np.maximum(d[:, 2], low)
    return unit(d)


def clump(a, c, r, n, size, pal=GREEN, core=None, low=-.25, up=.45, shape="dia", wide=.62, droop=.35, sway=.03, crown=None, mix=.35, dark=.50, soft=.66, k=(.80, 1.06), occ=.40, **kw):
    """一团叶：芯是暗色矮椭球，外面铺叶。crown = 整冠中心，受光法线往整冠方向靠，团与团之间连得起来。"""
    c, r = A3(*c), A3(*np.broadcast_to(r, 3))
    if core:
        orb(a, c - UP * r[2] * .06, r * .80, core, 8, 4, .10, sway=sway * .5, occ=.4)
    d = ball_dirs(a.rng, n, low, up)
    q = a.rng.uniform(*k, n)[:, None]
    P = c + d * r * q
    h = d[:, 2] * q[:, 0]
    N = unit(d / r)
    if crown is not None:
        N = unit(N * (1 - mix) + unit(P - A3(*crown)) * mix)
    rgb = pick(a.rng, pal, n) * (dark + (1.12 - dark) * smooth(-.25, .85, h))[:, None]
    leaves(a, P, N, a.rng.uniform(*size, n), rgb, wide, droop, soft, shape, sway * (.4 + .6 * np.clip(h, 0, 1)), occ, **kw)
    return P, d


def whorls(a, C, N, size, k, rgb, wide=.60, lift=.50, soft=.55, sway=.01, occ=.35, shape="dia", young=None):
    """一簇簇的叶：每个中心 k 片叶往四周张开，中间一点嫩色。灌木篱用它，铺得匀又立体。"""
    n = len(C)
    N = unit(np.asarray(N, float))
    u = unit(np.cross(N, unit(a.rng.normal(0, 1, (n, 3)))))
    v = np.cross(N, u)
    t = (np.arange(k)[None] + a.rng.uniform(-.28, .28, (n, k))) * TAU / k
    d = u[:, None] * np.cos(t)[..., None] + v[:, None] * np.sin(t)[..., None]
    ax = unit(d + N[:, None] * a.rng.uniform(.4, 1.5, (n, k, 1)) * lift)
    L = (np.broadcast_to(np.asarray(size, float), (n,))[:, None] * a.rng.uniform(.80, 1.18, (n, k)))
    P = np.asarray(C, float)[:, None] + ax * (L * .52)[..., None]
    c = np.repeat(rgb[:, None], k, 1) * a.rng.normal(1, .07, (n, k, 1))
    M_ = np.repeat(N[:, None], k, 1)
    q = lambda e: e.reshape(-1, *e.shape[2:])
    leaves(a, q(P), q(unit(M_ + d * .45)), q(L), q(c), wide, 0, soft, shape, np.repeat(np.broadcast_to(sway, n), k), np.repeat(np.broadcast_to(occ, n), k), ax=q(ax), face=.18)


def frond(a, p, d, L, rgb, pairs=7, el=1.05, curl=1.3, wide=.30, sway=.04):
    """一片蕨叶：弓出去的中轴，两侧成对的羽片，梢头往下卷。"""
    d = unit(A3(d[0], d[1], 0))
    s = np.cross(UP, d)
    t = np.linspace(0, 1, pairs + 2)
    e = el - curl * t
    st = np.stack([np.cos(e), np.sin(e)], 1) * L / (pairs + 1)
    q = np.vstack([[0, 0], np.cumsum(st[:-1], 0)])
    P = A3(*p) + q[:, :1] * d + q[:, 1:] * UP
    V, F, c, N, sw = [], [], [], [], []
    nn = unit(np.cross(s, unit(np.gradient(P, axis=0))) * -1)
    for i in range(1, pairs + 2):
        w = L * wide * math.sin(pi * (.10 + .86 * (i / (pairs + 1.6))) ** .75) * a.rng.uniform(.9, 1.1)
        b, ax = L / (pairs + 1) * .55, unit(P[i] - P[i - 1])
        for e_ in SIDES:
            k = len(V)
            V += [P[i] - ax * b, P[i] + s * e_ * w * .55 - ax * b * .3 - nn[i] * w * .06, P[i] + s * e_ * w + ax * b * .8 - nn[i] * w * .22, P[i] + ax * b * .35]
            F.append((k, k + 1, k + 2, k + 3) if e_ < 0 else (k + 3, k + 2, k + 1, k))
            c += [rgb * (.62 + .4 * t[i]) * z for z in (.86, 1.0, 1.10, .92)]
            N += [nn[i] + s * e_ * .35 + UP * .5] * 4
            sw += [sway * t[i] ** 1.4] * 4
    a.paint(K.Piece(np.array(V), F), np.array(c), smooth=True, nrm=unit(np.array(N)), sway=np.array(sw), occ=.4)


def ferns(a, x, y, z, n=8, L=.42, pal=("#5E9440", "#77AC48", "#4B8038"), arc=TAU, a0=0.0, pairs=7):
    for i in range(n):
        t = a0 + arc * (i + .5) / n + a.rng.normal(0, .12)
        frond(a, (x + .02 * cos(t), y + .02 * sin(t), z), (cos(t), sin(t)), L * a.rng.uniform(.78, 1.12), pick(a.rng, pal, 1)[0], pairs, a.rng.uniform(.95, 1.30))


def tuft(a, x, y, z=0.0, r=.08, n=12, h=(.10, .26), w=.018, pal=("#6FA63A", "#86B848", "#5C8F33"), lean=.6, sway=.04):
    t, q = a.rng.uniform(0, TAU, n), np.sqrt(a.rng.random(n)) * r
    d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
    grass(a, A3(x, y, z - .01) + d * q[:, None], a.rng.uniform(*h, n), w, pick(a.rng, pal, n), lean, sway, d + a.rng.normal(0, .3, (n, 3)) * A3(1, 1, 0))


def daisies(a, x, y, z, r, n, R, pal, h=(.05, .14), eye="#E8B93E", petals=5, stem="#6B9440", leafpal=None):
    """贴地的小花：细茎顶着花。"""
    t, q = a.rng.uniform(0, TAU, n), np.sqrt(a.rng.random(n)) * r
    B = A3(x, y, z) + np.stack([q * np.cos(t), q * np.sin(t), 0 * t], 1)
    H = a.rng.uniform(*h, n)
    grass(a, B, H, .006, np.repeat(lin(stem), n, 0), .15, .03, segs=((0, 1.0), (1.0, 0)))
    blossoms(a, B + UP * H[:, None], UP + a.rng.normal(0, .25, (n, 3)) - A3(0, .25, 0), R, pick(a.rng, pal, n, .05), eye, petals, sway=.03)


def moss(a, pts, r, col="#7F9A48", mat="plant", h=.30):
    """苔：贴着面的小鼓包。pts 逐个 (x, y, z)，r 半径或区间。"""
    pts = np.asarray(pts, float).reshape(-1, 3)
    for p in pts:
        q = a.rng.uniform(*r) if np.ndim(r) else r
        t = np.arange(7) * TAU / 7 + a.rng.uniform(0, 6)
        e = q * a.rng.uniform(.75, 1.15, 7)
        V = np.vstack([np.stack([p[0] + e * np.cos(t), p[1] + e * np.sin(t), np.full(7, p[2] - .004)], 1), [p + UP * q * h]])
        c = pick(a.rng, [col], 1)[0] * np.r_[np.full(7, .80), 1.18][:, None]
        a.paint(K.Piece(V, [(i, (i + 1) % 7, 7) for i in range(7)]), c, smooth=True, occ=.4)


def rock(a, c, s, col="#B9AE98", n=2, mossy=.5, yaw=None, mat="rock", mcol="#7F9444", rough=.055, corner=.36, tilt=.06):
    """石头：顶上长苔，按法线把顶点色推向苔绿。"""
    r = a.rng
    p = K.stone(r, *s, n=n, corner=corner, rough=rough, cuts=2, wear=.7).turn(r.normal(0, tilt), r.normal(0, tilt), r.uniform(0, 6) if yaw is None else yaw).move(*c)
    N = vnormal(p)
    k = (np.clip((N[:, 2] - .35) * 2.2, 0, 1) * np.clip(mossy * 1.5 + 1.5 * noise(p.V[:, 0] * 3.1 + c[0] * 5, p.V[:, 1] * 3.1 + 3, 11), 0, 1) if mossy else 0 * N[:, 2])[:, None]
    return a.paint(p, (lin(col) * r.normal(1, .06)) * (1 - k) + lin(mcol) * r.normal(1, .08) * k, mat, smooth=True)


def boulder(a, c, s, col="#B9AE98", mossy=.7, yaw=None, mcol="#86A04C", n=3, **k):
    """庭石：圆浑一点的石头，顶上一层苔。"""
    return rock(a, c, s, col, n, mossy, yaw, "rock", mcol, k.pop("rough", .085), k.pop("corner", .74), .05)


def shard(a, P, n, h, col, mat="stone", bev=.010, j=.05, wear=.7, occ=.7, sm=False, lite=False):
    """一片石：平面轮廓 P (k,3) 逆时针（从法线 n 看），沿 n 抬起 h，边上一圈斜棱。lite 省掉立边，只留斜棱。"""
    P, n = np.asarray(P, float), unit(A3(*n))
    c = P.mean(0)
    k = len(P)
    q = P - c
    L = np.linalg.norm(q, axis=1, keepdims=True)
    I = c + q * np.maximum(1 - bev * 1.3 / np.maximum(L, 1e-4), .4)
    if lite:
        F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(k + i for i in range(k))]
        return a.put(K.Piece(np.vstack([P, I + n * h]), F, np.r_[np.full(k, wear) * a.rng.uniform(.3, .9, k), 0]).box_uv(a.rng), mat, col, j, occ=occ, smooth=sm)
    V = np.vstack([P, P + n * (h - bev * .6), I + n * h])
    F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i) for i in range(k)] + [tuple(2 * k + i for i in range(k))]
    w = np.r_[np.zeros(k), np.full(k, wear) * a.rng.uniform(.4, 1, k), 0]
    return a.put(K.Piece(V, F, w).box_uv(a.rng), mat, col, j, occ=occ, smooth=sm)


def blot(rng, x, z, w, h, k=9, rough=.18):
    """墙面上一块斑（剥落、修补、水渍）的轮廓，(k,2) 逆时针。"""
    t = np.arange(k) * TAU / k + rng.uniform(0, 1)
    q = 1 + rng.normal(0, rough, k)
    return np.stack([x + w / 2 * q * np.cos(t), z + h / 2 * q * np.sin(t)], 1)


def crack(a, x, z, L, y, ang=-pi / 2, w=.007, col="#6E6A60", mat="stone", back=False):
    """一道裂缝：贴在竖墙上的细折线。"""
    q, k = [(x, z)], max(4, int(L / .09))
    for i in range(k):
        ang2 = ang + a.rng.normal(0, .55)
        q.append((q[-1][0] + L / k * cos(ang2), q[-1][1] + L / k * sin(ang2)))
    q = np.array(q)
    d = unit(np.gradient(q, axis=0))
    nn = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2 * np.linspace(1, .25, k + 1))[:, None]
    A, B = q + nn, q - nn
    V = np.array([(p[0], y, p[1]) for p in np.vstack([A, B])])
    F = [(i, i + 1, k + 2 + i, k + 1 + i) for i in range(k)]
    n = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[1]
    if (n > 0) != back:
        F = [f[::-1] for f in F]
    a.put(K.Piece(V, F).box_uv(a.rng), mat, col, 0, occ=.2)


def ivy(a, stems, y, n, size=(.05, .10), pal=GREEN, spread=.10, out=-1, bark="#6E5842", deep=.07):
    """爬墙藤：stems 是墙面上的折线 [(x, z), ...]，墙面在 y，out 是朝外的方向。"""
    A, w = [], []
    for st in stems:
        st = np.asarray(st, float)
        t = np.linspace(0, len(st) - 1, 9)
        q = np.stack([np.interp(t, np.arange(len(st)), st[:, k]) for k in (0, 1)], 1)
        q[1:-1] += a.rng.normal(0, .015, (7, 2))
        P = np.stack([q[:, 0], np.full(9, y + out * .012), q[:, 1]], 1)
        a.paint(K.tube(P, np.linspace(.010, .003, 9), 4, caps=False), lin(bark)[0], smooth=True)
        A.append(q)
        w.append(np.linspace(.35, 1, 9))
    A, w = np.concatenate(A), np.concatenate(w)
    i = a.rng.choice(len(A), n, p=w / w.sum())
    q = A[i] + a.rng.normal(0, spread * .6, (n, 2))
    d = a.rng.uniform(.018, deep, n)
    leaves(a, np.stack([q[:, 0], y + out * d, q[:, 1]], 1), np.stack([a.rng.normal(0, .25, n), np.full(n, out * 1.0), np.full(n, .45)], 1), a.rng.uniform(*size, n), pick(a.rng, pal, n) * (.62 + .55 * d / deep)[:, None],
           wide=.85, droop=.9, shape="leaf", sway=.010, occ=.4, face=.35)


def bamboo(a, p0, p1, r, col="#B9A764", node=.24, n=6, dark=.72, j=.06, mat="wood", caps=True, r1=None):
    """一根竹竿：竹节鼓一圈，节下发暗。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    ts, rs, ks = [0], [1.0], [1.0]
    x = node * a.rng.uniform(.3, .9)
    while x < L - .04:
        ts += [x - .012, x + .004]
        rs += [1.0, 1.14]
        ks += [dark, 1.04]
        x += node * a.rng.uniform(.9, 1.12)
    ts, rs, ks = ts + [L], rs + [1.0], ks + [1.0]
    q = np.array(ts)[:, None] / L
    rr = np.array(rs) * (r + ((r1 or r) - r) * q[:, 0])
    p = K.tube(p0 + (p1 - p0) * q, rr, n, caps=caps)
    a.put(p, mat, col, j, smooth=True, k=np.repeat(ks, n))


def knot(a, c, r, axis=(1, 0, 0), col="#4A3A2C", n=3, w=.007, tail=.05, cross=True):
    """棕绳结：在竹竿交叉处绕几道，垂两根绳头。"""
    R = K.frame(axis)
    t = np.linspace(0, TAU, 7)
    for i in range(n):
        q = np.stack([np.full(7, (i - (n - 1) / 2) * w * 1.9), np.cos(t) * r, np.sin(t) * r], 1)
        a.put(K.tube(q @ R.T + A3(*c), w, 3, caps=False), "wood", col, .06, smooth=True)
    if tail:
        for s in SIDES:
            a.put(K.tube([A3(*c) + A3(0, -r - w, 0), A3(*c) + A3(s * .02, -r - .014, -tail * .5), A3(*c) + A3(s * .028, -r - .006, -tail)], w * .8, 3, caps=False), "wood", col, .06)


# ============================================================================ 雪
def snow_strip(s, P, half, t, droop=.05, out=.035, wrapx=False, seed=1, lump=.16, round_=(True, True), z=None):
    """沿折线 P 铺一条雪：横断面圆鼓、两边微微垂下来。half 半宽（可逐点）；wrapx 时两端截面相同，能和下一节接上。"""
    P = np.asarray(P, float)
    m = len(P)
    half, t = np.broadcast_to(half, m).astype(float), np.broadcast_to(t, m).astype(float)
    x = np.linspace(0, 1, m)
    f = np.random.default_rng(seed)
    a, b, c = f.uniform(0, TAU, 3)
    k = 1 + lump * (.6 * np.sin(TAU * 2 * x + a) + .4 * np.sin(TAU * 3 * x + b))
    e = 1 + lump * .5 * np.sin(TAU * 2 * x + c)
    dz = np.zeros(m)
    if not wrapx:                                                    # 两头收圆
        q = np.minimum(x, 1 - x) if all(round_) else x if round_[0] else 1 - x if round_[1] else np.ones(m)
        L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        g = np.sqrt(np.clip(1 - np.clip(1 - q * L / (t.mean() * 1.1), 0, 1) ** 2, 0, 1))
        k, e, dz = k * (.12 + .88 * g), e * (.72 + .28 * g), -droop * .6 * (1 - g)
    tan = unit(np.gradient(P, axis=0) * A3(1, 1, 0) + 1e-9)
    sd = np.cross(UP, tan)
    sec = ((-1, .9, -1), (-1, 1.15, .34), (-1, .5, .80), (-.42, -.1, .98), (.42, -.1, 1.0), (1, .5, .78), (1, 1.15, .34), (1, .9, -1))
    G = np.stack([P + sd * (np.sign(u) * (abs(u) * half * e + o * out * (abs(u) == 1)))[:, None] + UP * ((t * k * h) if h > 0 else -droop * (1 + .45 * np.sin(TAU * 2 * x + a + u) + .35 * np.sin(TAU * 3 * x + b)))[:, None] + UP * dz[:, None] for u, o, h in sec], 0)
    if not wrapx:
        for i, on in ((0, round_[0]), (-1, round_[1])):
            if on:
                G[:, i] += -np.sign(i + .5) * tan[i] * out
    p = skin(G.transpose(1, 0, 2), wrap=False, flip=True)
    N = grid_normal(G, wrapx).transpose(1, 0, 2).reshape(-1, 3)
    N = N * np.sign((N * (G.transpose(1, 0, 2).reshape(-1, 3) - np.repeat(P - UP * .3, 8, 0))).sum(1, keepdims=True) + 1e-9)
    if not wrapx:
        for i, on in ((0, round_[0]), (m - 1, round_[1])):
            if on:
                f_ = tuple(i * 8 + q for q in range(8))
                p.F.append(f_ if i == 0 else f_[::-1])
        p.uv = None
    s.put(p, "snow", smooth=True, nrm=N if wrapx else None)
    if wrapx:
        snow_ends(s, G)


def snow_ends(s, G):
    """分段雪条的两个断面封上：接起来看不见，落单时也不露空心。G：(截面点, 沿 X, 3)。"""
    for i, sg in ((0, -1), (-1, 1)):
        V = G[:, i]
        n = sum(np.cross(V[k] - V[0], V[k + 1] - V[0]) for k in range(1, len(V) - 1))
        f = tuple(range(len(V)))
        s.put(K.Piece(V, [f if n[0] * sg > 0 else f[::-1]]), "snow")


def ring_offset(P, d):
    """平面轮廓 (n,2) 逆时针，往外推 d。"""
    e = np.roll(P, -1, 0) - P
    n = unit(np.stack([e[:, 1], -e[:, 0]], 1))
    m = unit(n + np.roll(n, 1, 0))
    c = np.maximum((m * n).sum(1), .5)
    return P + m * (np.broadcast_to(d, len(P)) / c)[:, None]


def resample(P, step):
    """把折线轮廓按 step 细分，角点保留。"""
    out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        k = max(1, int(round(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * i / k for i in range(k)]
    return np.array(out)


def snow_pad(s, P, z=0.0, t=.10, out=.035, droop=.04, hf=None, lump=.14, inner=(.62,), step=.16, seed=0, flat=.93):
    """一块雪垫：轮廓 P (n,2) 逆时针，底面高度 z 或 hf(x, y)。边缘鼓起、垂过檐口，中间微微起伏。"""
    P = resample(np.asarray(P, float), step) if step else np.asarray(P, float)
    c = P.mean(0)
    hf = hf or (lambda x, y: np.full(np.shape(x), float(z)))
    in_ = min(t * .9, .45 * float(np.linalg.norm(P - c, axis=1).min()))
    I = c + (P - c) * (1 - in_ / np.linalg.norm(P - c, axis=1, keepdims=True))
    rs = [(ring_offset(P, out * .75), None, -droop), (ring_offset(P, out * 1.15), None, t * .34), (ring_offset(P, out * .55), None, t * .74), (I, None, t * flat)]
    rs += [(c + (I - c) * k, None, t) for k in inner]
    G = []
    for i, (Q, _, h) in enumerate(rs):
        w = 1 + lump * 1.7 * noise(Q[:, 0] * 2.6 + seed * 3.7, Q[:, 1] * 2.6 + 1.3, 21) if h > 0 else 1 + 1.8 * noise(P[:, 0] * 2.2 + seed, P[:, 1] * 2.2, 5)
        B = Q if i > 2 else P + (Q - P) * .3
        G.append(np.column_stack([Q, hf(B[:, 0], B[:, 1]) + h * w]))
    G = np.array(G)
    p = skin(G)
    k, n = len(p.V), len(P)
    p.V = np.vstack([p.V, [[*c, float(np.ravel(hf(c[:1], c[1:]))[0]) + t * 1.02]]])
    p.F += [((len(G) - 1) * n + i, (len(G) - 1) * n + (i + 1) % n, k) for i in range(n)]
    p.uv = None
    s.put(p, "snow", smooth=True)


def rect(x0, x1, y0, y1, r=0.0):
    if not r:
        return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
    return np.array([(x + sx * r * k, y + sy * r * (1 - k)) for x, y, sx, sy, o in ((x0, y0, 1, 1, 0), (x1, y0, -1, 1, 1), (x1, y1, -1, -1, 0), (x0, y1, 1, -1, 1)) for k in ((0, 1) if o == 0 else (1, 0))], float)


def oval(x, y, rx, ry=None, n=12, a0=0.0):
    t = np.arange(n) * TAU / n + a0
    return np.stack([x + rx * np.cos(t), y + (ry or rx) * np.sin(t)], 1)


def snow_dome(s, c, r, t=.10, cover=1.15, n=12, rings=(1.0, .97, .72, .38), ragged=.16, seed=0, tip=0.0):
    """扣在椭球上的雪：从顶盖到 cover 弧度，下沿参差，边缘鼓起。"""
    f = np.random.default_rng(seed + 77)
    c, r = A3(*c), A3(*np.broadcast_to(r, 3))
    th = np.arange(n) * TAU / n + f.uniform(0, 1)
    ph = cover * (1 + f.normal(0, ragged, n))
    G = []
    for k, (q, h) in enumerate(((rings[0], -.25), (rings[1] * 1.0, .45), (rings[2] * 1.12, .92), (rings[3] * 1.1, 1.0))):
        e = ph * q
        d = np.stack([np.sin(e) * np.cos(th), np.sin(e) * np.sin(th), np.cos(e)], 1)
        G.append(c + d * r + unit(d / r) * (t * h * f.uniform(.85, 1.15, n))[:, None] * (A3(1, 1, 1) if k < 2 else A3(.7, .7, 1.0)))
    G = np.array(G)
    p = skin(G)
    m = len(p.V)
    p.V = np.vstack([p.V, [c + UP * (r[2] + t * 1.02 + tip)]])
    p.F += [(3 * n + i, 3 * n + (i + 1) % n, m) for i in range(n)]
    p.uv = None
    s.put(p, "snow", smooth=True)


def snow_bough(s, P, r, t=.05, seed=0, steep=.80):
    """枝上积的雪：只留平缓的一段，太陡就断开。"""
    P = np.asarray(P, float)
    r = np.broadcast_to(r, len(P)).astype(float)
    d = unit(np.gradient(P, axis=0))
    ok = np.abs(d[:, 2]) < steep
    i = 0
    while i < len(P):
        j = i
        while j < len(P) and ok[j]:
            j += 1
        if j - i >= 2:
            snow_strip(s, P[i:j] + UP * (r[i:j] * .55)[:, None], r[i:j] * 1.0, t * np.clip(r[i:j] / max(r[i:j].max(), 1e-6), .55, 1), .4 * float(r[i:j].min()), .012, seed=seed + i, lump=.2)
        i = j + 1


def icicles(s, pts, L=(.06, .20), r=.012, prob=.8, seed=0):
    f = np.random.default_rng(seed + 5)
    for p in np.asarray(pts, float):
        if f.random() < prob:
            l, q = f.uniform(*L), r * f.uniform(.7, 1.3)
            t = np.arange(4) * TAU / 4 + f.uniform(0, 1)
            V = np.vstack([np.stack([p[0] + q * np.cos(t), p[1] + q * np.sin(t), np.full(4, p[2])], 1), [p - UP * l]])
            s.put(K.Piece(V, [((i + 1) % 4, i, 4) for i in range(4)]), "snow", smooth=True)


# ============================================================================ 登记
ITEMS = {}


def item(w=None, d=None, solid=1, name=None, **kw):
    def deco(fn):
        ITEMS[name or fn.__name__] = (fn, dict(w=w, d=d, solid=solid, **kw))
        return fn
    return deco


# ============================================================================ 一、围墙与门
CONCS = ("#C3BFB3", "#BAB6AA", "#CBC7BB", "#B5B2A7", "#C0BBAC")
KAWARA = ("#6F7F8C", "#667683", "#7A8995", "#5F6F7C", "#74808A")


def panel(a, x0, x1, z0, z1, y, d=.014, bev=.010, col="#C3BFB3", mat="stone", back=False, j=.0, tone=None, wear=.6, occ=.6, uv=True):
    """墙面上凸出来的一块：四道斜棱加正面，10 面。y 是底面，朝 -y（back 朝 +y）凸 d。"""
    s = 1 if back else -1
    q = lambda e, yy: [(x0 + e, yy, z0 + e), (x1 - e, yy, z0 + e), (x1 - e, yy, z1 - e), (x0 + e, yy, z1 - e)]
    V = np.array(q(0, y) + q(bev, y + s * d)) + a.rng.normal(0, .0012, (8, 3)) * A3(1, 1, 1)
    F = [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    if back:
        F = [f[::-1] for f in F]
    a.put(K.Piece(V, F, [0] + [wear * a.rng.uniform(.3, 1) for _ in range(4)]).box_uv(a.rng), mat, col, j, k=tone, occ=occ)


def streaks(a, z, zt, k=1.0):
    """压顶往下淌的水痕，竖向一道深一道浅；分段件用周期函数，两端接得上。"""
    x, zz = z[:, 0], z[:, 2]
    w = .5 + .5 * np.sin(x * pi * 5 + 1.1) * np.sin(x * pi * 8 + .4)
    return 1 - k * .20 * np.clip(1 - (zt - zz) / .55, 0, 1) * smooth(.45, .95, w)


def kawara(a, x0, x1, eave, top, n, rows, cols=KAWARA, disc=True, lip=.016):
    """小瓦坡面：eave、top 是檐口和脊边的 (y, z)。每片瓦一个波形截面、一个深浅，下沿压着下一片。"""
    pw, front = (x1 - x0) / n, eave[0] < top[0]
    sc = pw / .25
    U = np.array([0, .16, .42, 1.0])
    H = np.array([.022, .036, .003, .022]) * sc
    e, t = A3(0, *eave), A3(0, *top)
    v = t - e
    nr = unit(A3(0, -v[2], v[1]) * (1 if front else -1))
    for r in range(rows):
        lo, hi = r / rows - (.06 if r else 0), min(1.0, (r + 1) / rows + .03)
        for i in range(n):
            x = x0 + (i + U) * pw
            tilt, col = a.rng.normal(0, .0015), cols[int(a.rng.integers(len(cols)))]
            g = lambda s, up: np.stack([x, np.full(4, 0.0), np.zeros(4)], 1) + e + v * s + nr * (H + up + tilt)[:, None]
            V = np.concatenate([g(lo, -lip * .2), g(lo, lip * 1.35), g(hi, 0)])
            F = [(k * 4 + q, k * 4 + q + 1, k * 4 + q + 5, k * 4 + q + 4) for k in range(2) for q in range(3)]
            if not front:
                F = [f[::-1] for f in F]
            a.put(K.Piece(V, F, np.r_[np.full(3, .25), np.zeros(3)]).box_uv(a.rng), "paint", col, .05, k=np.repeat([.66, 1.08, .88], 4), occ=.7, smooth=True)
        if disc and r == 0:
            for i in range(n):
                c = e + A3(x0 + (i + .16) * pw, 0, 0) + nr * (.012 * sc) + A3(0, -.004 if front else .004, 0)
                p = T.disc((0, 0, 0), .035 * sc, 7)
                p = p.move(*c) if front else p.turn(0, 0, pi).move(*c)
                a.put(p, "paint", cols[int(a.rng.integers(len(cols)))], .05, occ=.4)


def ridge_cap(a, x0, x1, z, n, cols=KAWARA, w=.15, h=.05, r=.055, y=0.0, ends=False):
    """脊：两层熨斗瓦，上面一溜半圆瓦。"""
    L = (x1 - x0) / n
    for k, (ww, hh) in enumerate(((w, z), (w * .78, z + h * .5))):
        for i in range(max(2, n // 2)):
            q = (x1 - x0) / max(2, n // 2)
            a.put(T.box(x0 + i * q + .002, x0 + (i + 1) * q - .002, y - ww / 2, y + ww / 2, hh, hh + h * .5 - .004, "b" + ("lr" if not ends else ""), .3, a.rng), "paint", cols[int(a.rng.integers(len(cols)))], .05, occ=.6)
    t = np.linspace(-.15, pi + .15, 5)
    for i in range(n):
        xa, xb = x0 + i * L, x0 + (i + 1) * L
        G = np.array([np.stack([np.full(5, x), y + q * np.cos(t), z + h - .012 + q * .92 * np.sin(t)], 1) for x, q in ((xa, r * .94), (xa, r * 1.12), (xb, r * .97))])
        a.put(skin(G, wrap=False), "paint", cols[int(a.rng.integers(len(cols)))], .05, smooth=True, occ=.6)
    if ends:
        for s, x in ((-1, x0), (1, x1)):
            p = PG.loft([[(x + s * .012, y + r * 1.5 * cos(q), z + .03 + r * 1.5 * sin(q)) for q in np.arange(8) * TAU / 8], [(x + s * .04, y + r * 1.35 * cos(q), z + .03 + r * 1.35 * sin(q)) for q in np.arange(8) * TAU / 8]])
            p.uv = None
            a.put(p, "paint", cols[1], .03, occ=.5)


def block_face(a, x0, x1, z0, z1, y, back, zt=1.14, special=0):
    col = CONCS[int(a.rng.integers(len(CONCS)))] if not special else "#D8D4C8"
    zz = np.array([z0, z0, z1, z1] * 2)
    xx = np.array([x0, x1, x1, x0] * 2)
    tone = streaks(a, np.stack([xx, 0 * xx, zz], 1), zt) * a.rng.normal(1, .035)
    tone = tone[:, None] * (1 - np.clip(1 - zz / .42, 0, 1)[:, None] * (.16 + .16 * np.clip(noise(xx * 2.2 + 1, zz * 0 + (4 if back else 1), 8), -.5, 1)[:, None]) * A3(1.15, .75, 1.25))
    panel(a, x0, x1, z0, z1, y, .012, .009, col, "stone", back, 0, tone)


@item(2.0, .17, name="BlockWall")
def BlockWall(a, s):
    """混凝土砌块墙：六皮，第五皮嵌两块镂空花砖，压顶，裂缝，苔，一角爬藤。"""
    r, P, H = a.rng, .4, .19
    holes = ((4, 1), (4, 3))
    a.grime = 0
    for z0, z1, x0, x1 in ((-.20, 4 * H, -1, 1), (5 * H, 6 * H, -1, 1)) + tuple((4 * H, 5 * H, -1 + P * i, -1 + P * (i + 1)) for i in (0, 2, 4)):
        a.put(T.box(x0, x1, -.047, .047, z0, z1, "b" if x1 - x0 > 1 else "tb", 0, r), "stone", "#8F8B80", 0, occ=.3)
    for j in range(6):
        for i in range(5):
            x0, z0 = -1 + i * P + .005, j * H + .005 - (.2 if j == 0 else 0)
            x1, z1 = x0 + P - .010, (j + 1) * H - .005
            if (j, i) in holes:
                cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                t = np.arange(12) * TAU / 12
                ox, oz = [1, 1, .5, 0, -.5, -1, -1, -1, -.5, 0, .5, 1], [0, 1, 1, 1, 1, 1, 0, -1, -1, -1, -1, -1]
                o = np.stack([cx + np.array(ox) * (P / 2 - .004), cz + np.array(oz) * (H / 2 - .004)], 1)
                n = np.stack([cx + .152 * np.cos(t), cz + .068 * np.sin(t)], 1)
                V = np.array([(p[0], y, p[1]) for q, y in ((o, -.058), (n, -.058), (n, .058), (o, .058)) for p in q])
                F = [(k * 12 + i_, k * 12 + (i_ + 1) % 12, k * 12 + 12 + (i_ + 1) % 12, k * 12 + 12 + i_) for k in range(3) for i_ in range(12)]
                a.put(K.Piece(V, F, np.r_[np.zeros(12), np.full(12, .4), np.zeros(12)]).box_uv(r), "stone", "#D2CEC2", .02, occ=.6)
                for q in (-.075, 0, .075):
                    T.bar(a, (cx + q * .3, 0, cz - .066), (cx + q * 1.35, 0, cz + (.062 if q == 0 else .054)), .014, .085, "stone", "#CBC7BA", up=(0, 1, 0), caps=False)
                T.bar(a, (cx - .10, 0, cz - .004), (cx + .10, 0, cz - .004), .012, .07, "stone", "#CBC7BA", up=(0, 1, 0), caps=False)
                continue
            sp = (j, i) == (2, 3)
            block_face(a, x0, x1, z0, z1, -.047, False, special=sp)
            block_face(a, x0, x1, z0, z1, .047, True)
    for i in range(5):
        a.put(T.cbox(r, -1 + i * P + .002, -1 + (i + 1) * P - .002, -.085, .085, 6 * H - .002, 1.20, .012, .001, .9), "stone", CONCS[(i * 2) % 5], .05, occ=.5)
    for y, b in ((-.0615, False), (.0615, True)):
        crack(a, -.62 if not b else .35, 1.12, .62, y, w=.009, back=b)
        crack(a, .12, .56, .34, y, -1.1, .007, back=b)
    moss(a, [(x, y * r.uniform(.055, .07), z) for x, z, y in zip(r.uniform(-.95, .95, 12), np.abs(r.normal(0, .07, 12)), r.choice(SIDES, 12))], (.02, .05), "#7E9550", h=.6)
    moss(a, [(x, r.uniform(-.05, .05), 1.198) for x in r.uniform(-.95, .95, 8)], (.02, .045), "#8CA257", h=.25)
    ivy(a, [[(.98, -.02), (.80, .35), (.86, .72), (.62, 1.05), (.55, 1.20)], [(.80, .30), (.55, .55), (.36, .66)], [(.98, .0), (.95, .5), (.99, .95)]], -.060, 62, (.055, .10))
    leaves(a, np.stack([r.uniform(.40, .92, 12), r.uniform(-.10, .10, 12), r.uniform(1.20, 1.25, 12)], 1), UP, r.uniform(.06, .10, 12), pick(r, GREEN, 12), .85, .2, shape="leaf")
    for x, y in ((-.72, -.09), (.18, -.08), (-.30, .09)):
        tuft(a, x, y, 0, .06, 6, (.07, .17))
    a.col(-1, 1, -.085, .085, 1.2)
    snow_strip(s, [(x, 0, 1.196) for x in np.linspace(-1, 1, 11)], .085, .115, .05, wrapx=True, seed=2)
    snow_strip(s, [(x, -.075, 0) for x in np.linspace(-1, 1, 7)], .05, .055, .02, .05, True, 5, .3)


@item(.24, .24, name="BlockWall_end")
def BlockWall_end(a, s):
    """墙头柱：六块砌块叠起，四面坡的压顶。"""
    for j in range(6):
        z0 = j * .195 - (.2 if j == 0 else 0)
        a.put(T.cbox(a.rng, -.095, .095, -.095, .095, z0 + .003, (j + 1) * .195 - .003, .010, .0015, .8), "stone", CONCS[j % 5], .05, occ=.6)
    p = K.lathe([(.170, 1.17), (.170, 1.205), (.150, 1.225), (.004, 1.265)], 4).turn(0, 0, pi / 4)
    a.put(p.box_uv(a.rng), "stone", "#CBC7BB", .03)
    moss(a, [(-.09, -.09, .02), (.08, -.10, .0), (.10, .04, .05), (.03, .02, 1.255)], (.03, .05), "#7E9550", h=.5)
    a.col(-.11, .11, -.11, .11, 1.22)
    snow_pad(s, rect(-.12, .12, -.12, .12, .03), 0, .13, .03, .03, lambda x, y: 1.262 - .33 * np.maximum(np.abs(x), np.abs(y)), step=0, inner=(.5,))


def rubble(a, x0, x1, z0, z1, y, out, size=(.34, .19), pal=("#B9AE98", "#A9A08E", "#C6BAA0", "#9FA097", "#B3A48A"), d=.05, seed=3):
    """墙脚的乱石：每块是多边形面石，缝留 1 厘米。out=-1 朝前。"""
    f = np.random.default_rng(seed)
    for cx, cz, w, h in K.courses(f, x1 - x0, z1 - z0, size, .30):
        w, h = w - .012, h - .012
        e = lambda: f.uniform(.10, .26)
        Q = np.array([(-w / 2 + w * e() * .5, -h / 2), (w / 2 - w * e() * .5, -h / 2), (w / 2, h * f.uniform(-.25, .25)), (w / 2 - w * e() * .7, h / 2), (-w / 2 + w * e() * .7, h / 2), (-w / 2, h * f.uniform(-.25, .25))])
        V = np.stack([x0 + cx + Q[:, 0], np.full(6, y), z0 + cz + Q[:, 1]], 1)
        if out > 0:
            V = V[::-1]
        shard(a, V, (0, out, 0), d * f.uniform(.6, 1.15), pal[int(f.integers(len(pal)))], "rock", .024, .06, occ=.7, lite=True)


@item(2.0, .62, name="TileWall")
def TileWall(a, s):
    """和风泥土墙：乱石脚、白灰墙身（剥了一块露出黄土底）、出椽、两坡小瓦。"""
    r = a.rng
    a.put(T.box(-1, 1, -.13, .13, -.20, .40, "tb", 0, r), "rock", "#6E675A", 0, occ=.3)
    for q in SIDES:                                                           # 两头的断面，落单时不露空
        V = [(q * .999, y, z) for y, z in ((-.31, 1.415), (.31, 1.415), (.02, 1.57), (-.02, 1.57))]
        a.put(K.Piece(V, [(0, 1, 2, 3) if q > 0 else (3, 2, 1, 0)]).box_uv(r), "wood", "#7B6048", 0, occ=.3)
        V = [(q, y, z) for y, z in ((-.1155, .39), (.1155, .39), (.1035, 1.42), (-.1035, 1.42))]
        a.put(K.Piece(V, [(0, 1, 2, 3) if q > 0 else (3, 2, 1, 0)]).box_uv(r), "plaster", "#E9E0CB", 0, occ=.3)
    for out in SIDES:
        rubble(a, -1, 1, -.05, .42, .128 * out, out, seed=3 + out)
        nx, nz = 6, 3
        X_, Z = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(.40, 1.36, nz + 1))
        y = .115 - .012 * (Z - .4) + .005 * np.sin(X_ * pi * 3 + out) * np.sin(Z * 6)
        V = np.stack([X_, out * y, Z], 2).reshape(-1, 3)
        F = [(k * (nx + 1) + i, k * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i) for k in range(nz) for i in range(nx)]
        tone = (streaks(a, V, 1.36, .9) - .12 * np.clip(1 - (V[:, 2] - .40) / .25, 0, 1) + .02 * np.sin(V[:, 0] * pi * 4) * np.sin(V[:, 2] * 7))[:, None] * A3(1, 1, 1)
        p = K.Piece(V, F if out < 0 else [f[::-1] for f in F]).box_uv(r)
        q = V[np.concatenate([np.array(f) for f in p.F])]                        # 灰面贴图一格 2.4 m，压成两米一轮，段与段接得上
        p.uv = np.stack([q[:, 0] * 1.2 * -out, q[:, 2] + .7 * out], 1)
        a.put(p, "plaster", "#F2EBDA", 0, k=tone, occ=.55, smooth=True)
        for x, z, w, h in (((.38, .51, .40, .13),) if out < 0 else ((-.30, .56, .42, .20), (.62, .98, .16, .10))):
            B = blot(r, x, z, w, h, 11, .24)
            for k_, (sc, col) in enumerate(((1.0, "#E8DFCA"), (.74, "#DCC9A6"))):
                q = (B - [x, z]) * sc + [x, z]
                V = np.array([(p[0], out * (.1185 - .012 * (p[1] - .4) + .0035 * (k_ + 1)), p[1]) for p in q])
                a.put(K.Piece(V, [tuple(range(11)) if out < 0 else tuple(range(10, -1, -1))]).box_uv(r), "plaster", col, .02, occ=.3)
            for i in range(4):
                q = B[int(r.integers(11))] * .35 + np.array([x, z]) * .65
                T.bar(a, (q[0] - .05, out * .127, q[1]), (q[0] + .05, out * .127, q[1] + r.normal(0, .02)), .005, .003, "wood", "#CDB487", caps=False)
        crack(a, -.18 * out - .3, 1.32, .5, out * .1215, w=.007, col="#A89C84", mat="plaster", back=out > 0)
        T.beam(a, (-1, out * .125, 1.385), (1, out * .125, 1.385), .05, .07, "wood", "#7B6048", segs=1, warp=0, chip=0)
        for i in range(6):
            x = -1 + (i + .5) / 3
            T.bar(a, (x, out * .08, 1.505), (x, out * .30, 1.405), .042, .042, "wood", "#8C6E52", wear=.5)
        a.put(T.quad(*[(x, y_, z) for x, y_, z in (((-1, -.30, 1.425), (-1, -.02, 1.555), (1, -.02, 1.555), (1, -.30, 1.425)) if out < 0 else ((-1, .02, 1.555), (-1, .30, 1.425), (1, .30, 1.425), (1, .02, 1.555)))]).box_uv(r), "wood", "#7B6048", 0, occ=.5)
        kawara(a, -1, 1, (out * .31, 1.428), (out * .02, 1.572), 8, 2)
    ridge_cap(a, -1, 1, 1.575, 8)
    q = r.uniform(-.92, .92, 9)
    moss(a, [(x, y, 1.60 - abs(y) * .49) for x, y in zip(q, r.uniform(.10, .27, 9) * r.choice(SIDES, 9))], (.02, .042), "#83994F", h=.35)
    for x, y in ((-.84, -.19), (.66, -.19), (.30, .19)):
        tuft(a, x, y, 0, .07, 5, (.08, .20))
    ferns(a, .22, -.18, .0, 3, .24, arc=pi, a0=pi, pairs=5)
    a.col(-1, 1, -.17, .17, 1.68)
    snow_strip(s, [(x, 0, 1.635) for x in np.linspace(-1, 1, 11)], .07, .10, .06, .02, True, 3)
    for out in SIDES:
        xs = np.linspace(-1, 1, 11)
        prof = ((.075, 0, .02), (.13, .085, 0), (.22, .10, 0), (.30, .095, 0), (.345, .045, 0), (.335, -.045, 0))
        w = 1 + .16 * np.sin(xs * pi * 2 + out) + .10 * np.sin(xs * pi * 3 + 1)
        G = np.array([np.stack([xs, np.full(11, out * y_ * 1.0) + out * .012 * np.sin(xs * pi * 3 + out) * (y_ > .3), 1.612 - .49 * y_ + h * (w if h > 0 else 1 + .5 * np.sin(xs * pi * 5 + out) + .3 * np.sin(xs * pi * 8))], 1) for y_, h, _ in prof])
        N = grid_normal(G, True) * -out
        s.put(skin(G, wrap=False, flip=out > 0), "snow", smooth=True, nrm=N.reshape(-1, 3))
        snow_ends(s, G)
        icicles(s, [(x, out * .325, 1.42) for x in np.linspace(-.93, .93, 13) + r.normal(0, .02, 13)], (.05, .17), .010, .55, seed=int(out + 3))


@item(.34, .34, name="TileWall_end")
def TileWall_end(a, s):
    """泥土墙的收头：方木柱立在础石上，顶一个小小的四坡瓦帽。"""
    rock(a, (0, 0, .0), (.40, .40, .30), "#B9AE98", 1, .4, yaw=.1, corner=.25)
    T.beam(a, (0, 0, .10), (0, 0, 1.58), .20, .20, "wood", "#80644A", up=(0, 1, 0), segs=2)
    for z in (.46, 1.36):
        T.beam(a, (-.12, 0, z), (.12, 0, z), .23, .05, "wood", "#6E553F")
    for k in range(4):
        with a.at(yaw=k * pi / 2):
            V = [(-.30, -.30, 1.50), (.30, -.30, 1.50), (.03, -.03, 1.74), (-.03, -.03, 1.74)]
            a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(a.rng), "paint", KAWARA[k], .04, occ=.5)
            a.put(K.Piece([(-.30, -.30, 1.50), (-.12, -.12, 1.50), (.12, -.12, 1.50), (.30, -.30, 1.50)], [(0, 1, 2, 3)]).box_uv(a.rng), "wood", "#7B6048", 0)
            for x in (-.18, -.06, .06, .18):
                q = (.30 - abs(x)) / .27
                a.put(K.tube([(x, -.31, 1.518), (x, -.31 + min(.27, q * .27), 1.518 + min(.24, q * .24))], .022, 5, caps=True), "paint", KAWARA[(k + int(x * 20)) % 5], .05, smooth=True)
            a.put(K.tube([(-.305, -.305, 1.522), (0, 0, 1.775)], .026, 5), "paint", KAWARA[(k + 2) % 5], .05, smooth=True)
    a.turn([(.055, 1.74), (.075, 1.77), (.03, 1.80), (.045, 1.84), (.002, 1.89)], 0, 0, 0, KAWARA[2], n=8)
    a.col(-.15, .15, -.15, .15, 1.7)
    snow_pad(s, rect(-.31, .31, -.31, .31, .04), 0, .11, .035, .05, lambda x, y: 1.775 - .89 * np.maximum(np.abs(x), np.abs(y)), step=.21, inner=(.55,))
    snow_dome(s, (0, 0, 1.84), .05, .05, 1.3, 6)


BAMB = ("#C2AE66", "#B7A35E", "#CBB973", "#AFA062", "#BFA85A")


@item(2.0, .20, name="BambooFence")
def BambooFence(a, s):
    """建仁寺垣：竖劈竹密排，四道横押条，棕绳十字结，顶上一根玉缘大竹。"""
    r = a.rng
    n = 30
    for i in range(n):
        x = -1 + (i + .5) * 2 / n
        h, z1 = 1.20 + r.normal(0, .008), r.uniform(.24, .46)
        p = K.tube([(x + r.normal(0, .002), r.normal(0, .003), z) for z in (-.12, z1, h)], .0345, 5, caps=False, up=(0, 1, 0))
        a.put(p, "wood", BAMB[int(r.integers(5))], .07, k=np.repeat([.70, 1.02, .97], 5), smooth=True, occ=.7)
        for z in (z1, r.uniform(.60, .80), r.uniform(.90, 1.06))[i % 3:][:2]:      # 竹节：前面半圈
            t = np.linspace(pi * 1.02, pi * 1.98, 4)
            G = np.array([np.stack([x + q * np.cos(t), q * np.sin(t), np.full(4, zz)], 1) for zz, q in ((z - .008, .036), (z + .007, .0385))])
            a.put(skin(G, wrap=False), "wood", "#8E7C48", .06, smooth=True, occ=.6)
    t = np.linspace(-.1, pi + .1, 4)
    for z in (.17, .50, .83, 1.12):
        for out in SIDES:
            for x0, x1 in (((-1, z - .7), (z - .7, 1)) if out < 0 else ((-1, 1),)):
                G = np.array([np.stack([np.full(4, x), out * (.030 + .024 * np.sin(t)), z - out * .029 * np.cos(t)], 1) for x in ((x0, x0 + .014, x1) if out < 0 else (x0, x1))])
                a.put(skin(G, wrap=False, flip=out > 0), "wood", ("#A8934F", "#B39E58", "#9E8B4C")[int(r.integers(3))], .05, smooth=True, k=np.repeat([.58, 1.05, .98][:len(G)], 4), occ=.5)
        for x in (-.67, 0, .67) if z not in (.50,) else (-.34, .33):
            for out in SIDES:
                y = out * .061
                for q in SIDES:
                    w = .0075
                    P = [(x - .030 - w, y, z - q * .036), (x - .030 + w, y, z - q * .036), (x + .030 + w, y, z + q * .036), (x + .030 - w, y, z + q * .036)]
                    a.put(T.quad(*(P if (out < 0) else P[::-1])).box_uv(r), "wood", "#3F3228", .05, occ=.2)
            for q in SIDES:
                T.bar(a, (x + q * .004, -.060, z), (x + q * .020, -.066, z - .085 - .012 * q), .010, .007, "wood", "#3F3228", up=(0, 1, 0), caps=False)
    G, ks = [], []
    t = np.arange(6) * TAU / 6
    for x, q, k in ((-1, .050, 1), (-.62, .049, 1), (-.61, .057, .62), (-.59, .050, 1.05), (.10, .049, 1), (.11, .057, .62), (.13, .050, 1.05), (1, .050, 1)):
        G.append(np.stack([np.full(6, x), -q * np.cos(t), 1.235 + q * np.sin(t)], 1))
        ks += [k] * 6
    a.put(skin(np.array(G), flip=True), "wood", "#BCA75E", .03, smooth=True, k=ks, occ=.5)
    for x in (-.67, 0, .67):
        knot(a, (x, 0, 1.235), .060, col="#3F3228", n=2, w=.009, tail=0)
    leaves(a, np.stack([r.uniform(-.9, .9, 14), r.uniform(-.12, -.06, 14), r.uniform(.004, .03, 14)], 1), UP, r.uniform(.06, .10, 14), pick(r, ["#C2A765", "#A8914F", "#D3BD7C"], 14), .20, 0)
    for x, y in ((-.85, -.07), (.42, -.08)):
        tuft(a, x, y, 0, .06, 7, (.08, .20))
    a.col(-1, 1, -.07, .07, 1.29)
    snow_strip(s, [(x, 0, 1.262) for x in np.linspace(-1, 1, 11)], .044, .085, .05, .022, True, 4)
    for z in (.83, .50):
        snow_strip(s, [(x, -.044, z + .026) for x in np.linspace(-1, 1, 9)], .012, .020, .008, .010, True, 7, .35)


@item(.14, .14, name="BambooFence_end")
def BambooFence_end(a, s):
    """竹篱的柱：火烧过的杉木圆柱，绕两道棕绳。"""
    a.put(K.tube([(0, 0, -.2), (.004, 0, .45), (-.003, .002, .95), (0, 0, 1.36)], [.066, .063, .061, .060], 10, a.rng, .015), "wood", "#5E4636", .02, smooth=True, k=np.repeat([.7, 1, 1, 1.05], 10))
    a.put(K.lathe([(.060, 1.355), (.045, 1.375), (.002, 1.382)], 10), "wood", "#A98A64", .03)
    for z in (.17, .83, 1.235):
        knot(a, (0, 0, z), .068, (0, 0, 1), "#3F3228", 3, tail=0)
    tuft(a, .05, -.08, 0, .05, 7, (.08, .18))
    a.col(-.07, .07, -.07, .07, 1.36)
    snow_dome(s, (0, 0, 1.33), (.075, .075, .05), .09, 1.35, 9, ragged=.08)


def hedge(a, hx, hy, z0, H, step, size, k, pal, young, core, wide=.60, ends=False, lump=.045, lift=.50):
    """修剪过的篱：起伏的暗芯，外面匀匀地铺一簇簇叶子，顶上和棱上是新芽。ends 连两头也铺。返回簇心和法线。"""
    r = a.rng
    per = 1.0 if not ends else 2.3
    lp = lambda x, z: lump * (.6 * np.sin(x * pi * 3 * per + 1.2) * np.sin(z * 7 + .5) + .4 * np.sin(x * pi * 5 * per + z * 9))
    hx_, hy_ = hx - (.05 if ends else 0), hy - .045
    prof = [(hy_ * .86, z0), (hy_, z0 + .28 * (H - z0)), (hy_, z0 + .72 * (H - z0)), (hy_ * .90, H - .09), (hy_ * .55, H - .035), (0, H - .03)]
    prof = [(-y, z) for y, z in prof] + [(y, z) for y, z in prof[-2::-1]]
    if ends:
        q = np.arange(10) * TAU / 10
        G = np.array([np.stack([hx_ * (y / hy_) ** .8 * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .6, y * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .6, np.full(10, z)], 1) for y, z in [(-p[0], p[1]) for p in prof[:5]]])
        p = skin(G, cap1=True)
        nn = unit(p.V * A3(1, 1, 0) + A3(0, 0, 1e-6)) * .9 + UP * .3
    else:
        xs = np.linspace(-hx, hx, 11)
        G = np.array([np.stack([xs, y + np.sign(y) * lp(xs, z), z + (0 if z < H - .1 else 1) * .012 * np.sin(xs * pi * 4)], 1) for y, z in prof])
        p = skin(G, wrap=False)
        nn = np.stack([0 * p.V[:, 0], np.sign(p.V[:, 1]) * (np.abs(p.V[:, 1]) > .5 * hy), .25 + 1.0 * (p.V[:, 2] > H - .06)], 1)
    h = (p.V[:, 2] - z0) / (H - z0)
    if not ends:                                                             # 贴图横向按 x 走，两米正好两格，接缝看不出
        p.uv[:, 0] = p.V[np.concatenate([np.array(f) for f in p.F]), 0]
    a.paint(p, lin(core) * ((.52 + .60 * h) * (1 + .10 * np.sin(p.V[:, 0] * 23) * np.sin(p.V[:, 2] * 19)))[:, None], "leaf", smooth=True, nrm=unit(nn), occ=.6)
    C, N = [], []
    faces = [((-1, 0), hx, "y"), ((1, 0), hx, "y")] + ([((-1, 0), hy, "x"), ((1, 0), hy, "x")] if ends else [])
    for (sg, _), half, ax in faces:
        nu, nv = max(1, round(2 * half / step)), max(1, round((H - z0) / step))
        for j in range(nv):
            for i in range(nu):
                u = -half + (i + .5 + .5 * (j % 2) - .25 + r.uniform(-.28, .28)) * 2 * half / nu
                z = z0 + (j + .5 + r.uniform(-.28, .28)) * (H - z0) / nv
                o = (hy if ax == "y" else hx) * (1 - .08 * (z > H - .12)) + (lp(np.array([u]), np.array([z]))[0] if ax == "y" else 0) - .02
                C.append((u, sg * o, z) if ax == "y" else (sg * o, u, z))
                e = .22 + .9 * smooth(.80, 1.0, (z - z0) / (H - z0))
                N.append((0, sg, e) if ax == "y" else (sg, 0, e))
    nu, nv = max(1, round(2 * hx / step)), max(1, round(2 * hy * .8 / step))
    for j in range(nv):
        for i in range(nu):
            C.append((-hx + (i + .5 + .5 * (j % 2) - .25 + r.uniform(-.28, .28)) * 2 * hx / nu, (-hy + (j + .5 + r.uniform(-.25, .25)) * 2 * hy / nv) * .92, H - .02 + r.normal(0, .008)))
            N.append((0, C[-1][1] / hy * .4, 1))
    C, N = np.array(C, float), unit(np.array(N, float))
    h = (C[:, 2] - z0) / (H - z0)
    new = r.random(len(C)) < .08 + .45 * smooth(.90, 1.0, h)
    tone = .60 + .48 * smooth(0, .95, h) + .10 * noise(C[:, 0] * 2.5, C[:, 2] * 3 + C[:, 1], 4)
    rgb = np.where(new[:, None], pick(r, young, len(C)), pick(r, pal, len(C), .10)) * tone[:, None]
    whorls(a, C, N, r.uniform(*size, len(C)), k, rgb, wide, lift, sway=.012 * h, occ=.15 + .45 * (1 - smooth(.1, .9, h)))
    return C, N


HGREEN, HYOUNG = ["#5A9238", "#67A03C", "#4F8735", "#72AA42"], ["#98C74C", "#A9D25A", "#86BA46"]
CGREEN, CYOUNG = ["#33733C", "#3F8242", "#2B663C", "#4C8E4A"], ["#74B45E", "#62A654"]


@item(2.0, .62, name="HedgeBox")
def HedgeBox(a, s):
    """修剪整齐的小叶篱，底下露出一排细干。"""
    r = a.rng
    for i in range(6):
        x = -1 + (i + .5) * 2 / 6 + r.normal(0, .02)
        a.put(K.tube(bend((x, r.normal(0, .03), -.1), (x + r.normal(0, .06), r.normal(0, .05), .26), 2, wig=.05, rng=r), .019, 4, caps=False), "bark", "#8E7A64", .05, smooth=True)
    hedge(a, 1.0, .28, .12, 1.10, .185, (.100, .130), 5, HGREEN, HYOUNG, "#3F7431")
    q = r.uniform(-.95, .95, (16, 2)) * [1, .28]
    leaves(a, np.column_stack([q, np.full(16, .012)]), UP, r.uniform(.05, .08, 16), pick(r, ["#8FA24E", "#B59A55", "#6E8F42"], 16), .6, 0)
    tuft(a, -.55, -.24, 0, .08, 7)
    tuft(a, .62, -.25, 0, .08, 7)
    a.col(-1, 1, -.25, .25, 1.1)
    xs = np.linspace(-1, 1, 12)
    ys = np.array([-.33, -.335, -.25, -.12, .03, .16, .26, .335, .33])
    G = np.array([np.stack([xs, y * 1.06 + .02 * np.sin(xs * pi * 3 + y * 9), 1.10 + h * (1 if h > 0 else 1 + .7 * np.sin(xs * pi * 3 + y * 3)) + (0 if h < 0 else 1) * .028 * (np.sin(xs * pi * 2 + y * 5) + np.sin(xs * pi * 4 + 2 + y * 8))], 1) for y, h in zip(ys, (-.06, .05, .105, .125, .13, .125, .10, .045, -.06))])
    s.put(skin(G, wrap=False), "snow", smooth=True, nrm=grid_normal(G, True).reshape(-1, 3))
    snow_ends(s, G)
    for i in range(5):
        x, z = -.82 + i * .4, (.45, .72, .36, .62, .80)[i]
        snow_dome(s, (x, -.285, z), (.11, .06, .05), .04, 1.4, 7, seed=i)


@item(.62, .66, name="HedgeBox_end")
def HedgeBox_end(a, s):
    """篱的收头：修成圆角的一团。"""
    a.put(K.tube(bend((0, 0, -.1), (.02, 0, .4), 3), .025, 5, caps=False), "bark", "#8E7A64", .05, smooth=True)
    hedge(a, .27, .28, .12, 1.10, .185, (.100, .130), 5, HGREEN, HYOUNG, "#3F7431", ends=True)
    a.col(-.26, .26, -.27, .27, 1.12)
    snow_pad(s, rect(-.30, .30, -.31, .31, .10), 1.07, .13, .035, .07, step=.24, inner=(.55,), seed=4)


@item(2.0, .74, name="HedgeCamellia")
def HedgeCamellia(a, s):
    """山茶篱：深绿亮叶，红花黄蕊，地上落着整朵的花。"""
    r = a.rng
    for i in range(4):
        x = -1 + (i + .5) * .5 + r.normal(0, .03)
        a.put(K.tube(bend((x, r.normal(0, .03), -.1), (x + r.normal(0, .08), r.normal(0, .06), .38), 3, wig=.04, rng=r), np.linspace(.032, .020, 4), 5, caps=False), "bark", "#A3917C", .05, smooth=True)
    C, N = hedge(a, 1.0, .31, .22, 1.50, .235, (.135, .170), 5, CGREEN, CYOUNG, "#2A5C38", .50, lump=.055)
    k = r.permutation(len(C))[:13]
    red = pick(r, ["#D8384A", "#E04E58", "#C42C40"], 13, .05)
    blossoms(a, C[k] + unit(N[k]) * .085, N[k] + UP * .1, r.uniform(.062, .082, 13), red, "#F2C445", 6, .42, .012, wide=.55)
    q = r.permutation(len(C))[:9]                                             # 花苞
    leaves(a, C[q] + N[q] * .09, N[q], .05, pick(r, ["#D8384A", "#E8606C"], 9), .75, 0, shape="petal", ax=N[q] + UP * .4)
    q = np.column_stack([r.uniform(-.95, .95, 6), r.uniform(-.44, -.24, 6), np.full(6, .018)])
    blossoms(a, q, UP, r.uniform(.05, .066, 6), pick(r, ["#D8384A", "#C42C40"], 6, .05), "#F2C445", 6, .30, 0, wide=.55)
    n = 22
    q = np.column_stack([r.uniform(-.98, .98, n), r.normal(0, .26, n).clip(-.42, .42), np.full(n, .010)])
    leaves(a, q, UP, r.uniform(.035, .055, n), pick(r, ["#D8384A", "#E8707A", "#B8574A"], n), .85, 0, face=.2, shape="petal", sway=0)
    a.col(-1, 1, -.27, .27, 1.5)
    xs = np.linspace(-1, 1, 12)
    ys = np.array([-.36, -.365, -.27, -.13, .03, .17, .28, .365, .36])
    G = np.array([np.stack([xs, y * 1.08 + .025 * np.sin(xs * pi * 3 + y * 7), 1.50 + h * (1 if h > 0 else 1 + .7 * np.sin(xs * pi * 3 + y * 3)) + (0 if h < 0 else 1) * .034 * (np.sin(xs * pi * 2 + y * 4 + 1) + np.sin(xs * pi * 4 + y * 8))], 1) for y, h in zip(ys, (-.06, .05, .11, .13, .135, .13, .10, .045, -.06))])
    s.put(skin(G, wrap=False), "snow", smooth=True, nrm=grid_normal(G, True).reshape(-1, 3))
    snow_ends(s, G)
    for i in range(6):
        x, z = -.85 + i * .34, (.62, 1.02, .48, .86, 1.15, .70)[i]
        snow_dome(s, (x, -.335, z), (.13, .07, .05), .045, 1.4, 7, seed=i + 10)


@item(.70, .74, name="HedgeCamellia_end")
def HedgeCamellia_end(a, s):
    r = a.rng
    a.put(K.tube(bend((0, 0, -.1), (.03, .01, .6), 3), .032, 5, caps=False), "bark", "#A3917C", .05, smooth=True)
    P, d = hedge(a, .30, .31, .22, 1.50, .235, (.135, .170), 5, CGREEN, CYOUNG, "#2A5C38", .50, ends=True)
    k = r.permutation(len(P))[:6]
    blossoms(a, P[k] + d[k] * .085, d[k], r.uniform(.058, .072, len(k)), pick(r, ["#D8384A", "#E04E58"], len(k), .05), "#F2C445", 6, .42, wide=.55)
    a.col(-.29, .29, -.30, .30, 1.5)
    snow_pad(s, rect(-.33, .33, -.34, .34, .12), 1.47, .14, .035, .08, step=.26, inner=(.55,), seed=6)


@item(2.0, .46, name="StoneLow")
def StoneLow(a, s):
    """低石垣：乱石垒两三层，石缝里长蕨、小紫花和草。"""
    r = a.rng
    f = np.random.default_rng(12)
    a.put(T.box(-1, 1, -.13, .13, -.2, .44, "b", 0, r), "rock", "#5E574A", 0, occ=.3)
    pal = ("#B9AE98", "#A9A08E", "#C6BAA0", "#9FA097", "#AFA187")
    for x, z, w, h in K.courses(f, 2.0, .55, (.40, .20), .28):
        rock(a, (-1 + x, f.normal(0, .010), z), (w * 1.02, .40 - .10 * z, h * 1.05), pal[int(f.integers(5))], 1, .9 if z > .38 else .25, yaw=(0, pi)[int(f.integers(2))], corner=.30, tilt=.02, rough=.04)
    for x, z in ((-.62, .20), (.30, .36), (.74, .19)):
        ferns(a, x, -.19, z, 5, .20, arc=pi, a0=pi, pairs=5)
    for x, z in ((-.20, .19), (.52, .37), (-.88, .38)):
        P = A3(x, -.205, z) + r.normal(0, 1, (12, 3)) * A3(.055, .012, .030)
        leaves(a, P, (0, -1, .5), .035, pick(r, ["#7FA84C", "#93BC58"], 12), .8, .3)
        blossoms(a, P[:7] + A3(0, -.02, .015), (0, -1, .6), .018, pick(r, ["#A88BC8", "#C7A9DC", "#8E74B8"], 7), "#F2D77A", wide=.5)
    q = r.uniform(-.92, .92, 9)
    moss(a, [(x, r.uniform(-.12, .12), .54) for x in q], (.03, .07), "#86A04C", h=.22)
    for x in (-.75, .05, .60):
        tuft(a, x, r.uniform(-.08, .08), .54, .05, 7, (.06, .15))
    for x, y in ((-.42, -.25), (.12, -.24), (.92, -.22), (-.3, .23)):
        tuft(a, x, y, 0, .06, 6)
    a.col(-1, 1, -.20, .20, .55)
    snow_strip(s, [(x, 0, .535 + .012 * sin(x * pi * 3)) for x in np.linspace(-1, 1, 12)], .17, .11, .05, .035, True, 9, .2)
    snow_strip(s, [(x, -.20, 0) for x in np.linspace(-1, 1, 7)], .06, .06, .02, .05, True, 11, .3)


@item(.46, .46, name="StoneLow_end")
def StoneLow_end(a, s):
    rock(a, (0, 0, .14), (.48, .46, .36), "#B9AE98", 2, .2, yaw=.2, corner=.3)
    rock(a, (.01, 0, .45), (.42, .42, .30), "#A9A08E", 2, .9, yaw=1.7, corner=.34)
    ferns(a, .02, -.22, .18, 4, .17, arc=pi, a0=pi, pairs=5)
    tuft(a, -.16, -.24, 0, .06, 7)
    a.col(-.21, .21, -.21, .21, .60)
    snow_dome(s, (.01, 0, .45), (.21, .21, .15), .11, 1.15, 10, seed=2)


@item(2.0, .16, name="WoodFence")
def WoodFence(a, s):
    """旧木板墙：宽窄不一的竖板，换过一块新的，掉了个节疤，横料和小披水。"""
    r = a.rng
    x, i = -1.0, 0
    ws = r.uniform(.15, .20, 11)
    ws = ws / ws.sum() * 2.0
    for w in ws:
        new = i == 7
        col = "#A88C68" if new else ("#8F7A64", "#9A8468", "#857362", "#A08A6C", "#8B7F70")[int(r.integers(5))]
        top = 1.20 + r.normal(0, .006)
        p = K.plank(r, top + .10, w - .010, .022, bevel=.005, segs=2, warp=.0025, chip=.004).turn(0, -pi / 2, 0).turn(0, 0, pi / 2)
        p.move(x + w / 2, r.normal(0, .003) - .02, -.10)
        a.put(p, "wood", col, .06, k=(1 - .30 * np.clip(1 - p.V[:, 2] / .35, 0, 1) * (0 if new else 1)))
        for z in (.28, .98):
            for q in (-.03, .03):
                a.put(T.disc((x + w / 2 + q, -.0345, z), .006, 5).turn(0, 0, 0), "metal", "#5E5450", 0, occ=.2)
        if i in (2, 9):
            z = (.70, .52)[i == 9]
            a.put(T.disc((x + w * .55, -.0338, z), .020, 8, ry=.028), "wood", "#4A3A2E", 0, occ=.2)
        x += w
        i += 1
    for z in (.28, .98):
        T.beam(a, (-1, .025, z), (1, .025, z), .05, .075, "wood", "#83705C", segs=2, warp=0, chip=0)
    T.beam(a, (0, .07, -.2), (0, .07, 1.20), .10, .10, "wood", "#75624F", up=(0, 1, 0), segs=2)
    V = [(-1, -.085, 1.215), (1, -.085, 1.215), (1, .0, 1.27), (-1, .0, 1.27), (-1, .115, 1.225), (1, .115, 1.225)]
    for yy0, z0, yy1, z1 in ((-.09, 1.212, .02, 1.275), (.115, 1.222, .02, 1.275)):
        for xa, xb in ((-1, -.05), (-.05, 1)):
            T.beam(a, (xa, (yy0 + yy1) / 2, (z0 + z1) / 2), (xb, (yy0 + yy1) / 2, (z0 + z1) / 2), math.hypot(yy1 - yy0, z1 - z0), .020, "wood", ("#7E6A56", "#8A745C")[xa < -.5], up=unit(A3(0, -(z1 - z0) * np.sign(yy1 - yy0), abs(yy1 - yy0))), warp=0, chip=0)
    moss(a, [(x_, r.uniform(-.07, .09), 1.262 - .02) for x_ in r.uniform(-.9, .9, 7)], (.02, .045), "#87994E", h=.45)
    moss(a, [(x_, -.04, z_) for x_, z_ in zip(r.uniform(-.95, .95, 9), np.abs(r.normal(0, .05, 9)))], (.02, .04), "#7E9550", h=.5)
    for x_ in (-.80, -.25, .35, .85):
        tuft(a, x_, -.06, 0, .06, 7, (.09, .22))
    daisies(a, .12, -.10, 0, .10, 7, .020, ["#F6F0DE", "#F2C445"])
    a.col(-1, 1, -.05, .12, 1.27)
    snow_strip(s, [(x_, .012, 1.262) for x_ in np.linspace(-1, 1, 11)], .098, .105, .055, .025, True, 13)


@item(.18, .18, name="WoodFence_end")
def WoodFence_end(a, s):
    T.beam(a, (0, 0, -.2), (0, 0, 1.34), .13, .13, "wood", "#7B6853", up=(0, 1, 0), segs=2)
    p = K.lathe([(.120, 1.33), (.120, 1.355), (.004, 1.42)], 4).turn(0, 0, pi / 4)
    a.put(p.box_uv(a.rng), "wood", "#6E5C4A", .02)
    moss(a, [(.05, -.06, .02), (-.06, -.06, .05), (.02, .02, 1.40)], (.03, .045), "#7E9550", h=.5)
    tuft(a, .06, -.09, 0, .05, 7)
    a.col(-.07, .07, -.07, .07, 1.36)
    snow_pad(s, rect(-.085, .085, -.085, .085, .02), 0, .11, .03, .03, lambda x, y: 1.415 - .72 * np.maximum(np.abs(x), np.abs(y)), step=0, inner=(.5,))


@item(2.0, 1.30, name="GateWood")
def GateWood(a, s):
    """带小瓦顶的木院门：方柱、冠木、出椽、两扇板门半开，两侧各一小段袖墙。净宽 1.1 米。"""
    r = a.rng
    DKW, MDW = "#6E5340", "#8A6A4C"
    for q in SIDES:
        x = q * .625
        a.put(T.cbox(r, x - .13, x + .13, -.13, .13, -.2, .09, .025, .003), "rock", "#B9AE98", .04)
        T.beam(a, (x, 0, .08), (x, 0, 2.02), .15, .15, "wood", DKW, up=(0, 1, 0), segs=2)
        T.beam(a, (x, .52, -.1), (x, .52, 1.62), .10, .10, "wood", DKW, up=(0, 1, 0))
        for z in (.55, 1.50):
            T.beam(a, (x, 0, z), (x, .58, z), .045, .09, "wood", MDW)
        # 袖墙：木框、下半竖板、上半白灰
        x0, x1 = sorted((q * .70, q * 1.0))
        a.put(T.cbox(r, x0, x1, -.09, .09, -.2, .14, .015, .002), "rock", "#A9A08E", .04)
        for i in range(3):
            w = (x1 - x0) / 3
            for y in (0,):
                T.beam(a, (x0 + (i + .5) * w, y, .14), (x0 + (i + .5) * w, y, .92), w - .006, .070, "wood", ("#8F7156", "#9A7B5C", "#84684E")[i], up=(0, 1, 0), bevel=.004)
        a.put(T.box(x0, x1, -.034, .034, .98, 1.56, "tblr", 0, r), "plaster", "#F0E8D6", .01, occ=.5)
        for z in (.94, 1.58):
            T.beam(a, (x0, 0, z), (x1, 0, z), .12, .07, "wood", DKW)
        T.beam(a, (q * .985, 0, .10), (q * .985, 0, 1.60), .030, .12, "wood", DKW, up=(1, 0, 0), chip=0)
        kawara(a, x0, x1, (-.17, 1.61), (0, 1.70), 2, 1)
        kawara(a, x0, x1, (.17, 1.61), (0, 1.70), 2, 1)
        T.beam(a, (x0, 0, 1.715), (x1, 0, 1.715), .10, .05, "paint", KAWARA[1])
        a.col(min(q * .55, q * 1.0), max(q * .55, q * 1.0), -.10, .10, 2.0)
        a.col(x - .06, x + .06, .46, .58, 1.7)
    T.beam(a, (-.98, 0, 1.96), (.98, 0, 1.96), .16, .15, "wood", MDW, segs=2)            # 冠木
    for q in SIDES:
        a.put(T.box(*sorted((q * .98, q * .986)), -.07, .07, 1.90, 2.03, "", 0, r), "wood", "#C9A77E", 0)
    for y in (-.40, .40):
        T.beam(a, (-1.08, y, 2.115), (1.08, y, 2.115), .08, .09, "wood", MDW, segs=2)
        for q in SIDES:
            T.beam(a, (q * .625, 0, 2.03), (q * .625, y * 1.18, 2.055), .09, .08, "wood", DKW)
    T.beam(a, (-1.08, 0, 2.34), (1.08, 0, 2.34), .09, .10, "wood", MDW, segs=2)
    for q in (-.625, 0, .625):
        T.beam(a, (q, 0, 2.02), (q, 0, 2.31), .08, .08, "wood", DKW, up=(0, 1, 0))
    for y in SIDES:
        for i in range(7):
            T.bar(a, (-1.02 + i * .34, 0, 2.415), (-1.02 + i * .34, y * .62, 2.135), .045, .05, "wood", "#9A7A58", wear=.6)
        a.put(T.quad(*(((-1.14, -.64, 2.155), (-1.14, 0, 2.445), (1.14, 0, 2.445), (1.14, -.64, 2.155)) if y < 0 else ((-1.14, 0, 2.445), (-1.14, .64, 2.155), (1.14, .64, 2.155), (1.14, 0, 2.445)))).box_uv(r), "wood", "#A98A66", 0, occ=.5)
        kawara(a, -1.15, 1.15, (y * .66, 2.160), (y * .03, 2.455), 8, 3, disc=y < 0)
        for q in SIDES:                                                       # 博风板
            T.beam(a, (q * 1.145, y * .02, 2.425), (q * 1.145, y * .655, 2.135), .03, .11, "wood", DKW, up=(0, 0, 1), chip=0)
    ridge_cap(a, -1.16, 1.16, 2.455, 6, ends=True, w=.17, h=.06, r=.06)
    T.beam(a, (-.56, 0, .045), (.56, 0, .045), .12, .09, "wood", "#7B6048")                 # 地栿
    # 两扇门：左扇大开，右扇虚掩
    for q, ang in ((-1, 1.25), (1, -.42)):
        with a.at((q * .545, .03, .10), yaw=ang):
            w = .535
            L = lambda u: -q * u
            for i in range(4):
                u = w * (i + .5) / 4
                T.beam(a, (L(u), 0, .02), (L(u), 0, 1.68), w / 4 - .005, .022, "wood", ("#9C7A56", "#A78560", "#93724F", "#A07E5A")[i], up=(0, 1, 0), bevel=.004)
            for z in (.14, .86, 1.56):
                T.beam(a, (L(.01), 0, z), (L(w - .01), 0, z), .062, .075, "wood", DKW, bevel=.006)
                for u in (.09, .27, .45):
                    a.put(T.disc((0, 0, 0), .014, 6).move(L(u), -.0325, z), "metal", "#4E4A48", 0, occ=.2)
            for u in (.012, w - .012):
                T.beam(a, (L(u), 0, 0), (L(u), 0, 1.70), .035, .040, "wood", DKW, up=(0, 1, 0))
            for y in SIDES:
                a.tube([(L(w - .075) + .028 * cos(t), y * .042, .90 + .028 * sin(t)) for t in np.linspace(0, TAU, 7)], .006, "#4E4A48", n=3, caps=False)
    with a.at((.625, -.076, 1.42)):                                               # 门牌、檐下灯、信箱
        a.B(-.055, .055, -.014, 0, -.17, .13, "#C79C68", b=.003)
        a.pic("plate2", [(-.048, -.0155, -.165), (.048, -.0155, -.165), (.048, -.0155, .125), (-.048, -.0155, .125)])
    with a.at((-.625, -.075, 1.05)):
        a.B(-.085, .085, -.10, 0, -.12, .10, "#A8563F", "paint", b=.012)
        a.B(-.095, .095, -.115, .005, .10, .118, "#8E4735", "paint", b=.005)
        a.b(-.055, .055, -.103, -.099, .035, .055, "#3A2F2A", "paint")
    a.tube([(0, -.30, 2.16), (0, -.30, 2.02)], .006, "#3E3A38", n=4)
    a.turn([(.070, 2.02), (.012, 2.045)], 0, -.30, 0, "#4A4644", "metal", 8)
    a.turn([(.050, 1.86), (.058, 1.90), (.058, 1.99), (.048, 2.02)], 0, -.30, 0, WHITE, "lamp", 8)
    a.turn([(.030, 1.845), (.052, 1.862)], 0, -.30, 0, "#4A4644", "metal", 8)
    for t in np.arange(4) * TAU / 4:
        a.bar((.058 * cos(t), -.30 + .058 * sin(t), 1.86), (.058 * cos(t), -.30 + .058 * sin(t), 2.02), .006, col="#4A4644", mat="metal")
    a.mark("lantern", (0, -.30, 1.94))
    a.mark("door", (0, 0, 0))
    for q in SIDES:
        tuft(a, q * .82, -.14, 0, .09, 8)
    ferns(a, -.80, -.13, 0, 4, .24, arc=pi, a0=pi, pairs=5)
    moss(a, [(x, y, 2.47 - abs(y) * .47) for x, y in zip(r.uniform(-1, 1, 10), r.uniform(.12, .6, 10) * r.choice(SIDES, 10))], (.025, .05), "#83994F", h=.35)
    for y in SIDES:
        snow_pad(s, [(-1.17, -.67), (1.17, -.67), (1.17, .02), (-1.17, .02)] if y < 0 else [(-1.17, -.02), (1.17, -.02), (1.17, .67), (-1.17, .67)], 0, .135, .04, .06, lambda x, y_: 2.495 - np.abs(y_) * .47, step=.29, inner=(.5,), seed=y)
        icicles(s, [(x, y * .69, 2.135) for x in np.linspace(-1.08, 1.08, 17) + r.normal(0, .02, 17)], (.06, .24), .012, .7, seed=y + 4)
    snow_strip(s, [(x, 0, 2.565) for x in np.linspace(-1.20, 1.20, 9)], .06, .10, .06, .03, seed=6)
    for q in SIDES:
        snow_pad(s, rect(*sorted((q * .715, q * .985)), -.18, .18, .02), 0, .10, .02, .03, lambda x, y: 1.735 - .53 * np.abs(y), step=.18, inner=(.55,), seed=8 + q)


@item(2.0, .40, name="GatePost")
def GatePost(a, s):
    """一对石门柱：左柱嵌信箱、门牌、对讲机，右柱顶一盏门灯。净宽 1.4 米。"""
    r = a.rng
    pal = ("#C9BEA8", "#B9AE98", "#D3C8B2", "#ADA590", "#BFB19A", "#C6BCAA")
    for q in SIDES:
        x = q * .85
        with a.at((x, 0, 0)):
            a.put(T.box(-.132, .132, -.132, .132, -.2, 1.36, "tb", 0, r), "stone", "#8A857A", 0, occ=.3)
            for side in range(4):
                with a.at(yaw=side * pi / 2):
                    z, j = -.2, 0
                    while z < 1.34:
                        h = min((.20, .15, .18, .13, .17, .15, .19, .14, .16, .13)[j % 10], 1.36 - z)
                        if 1.36 - z - h < .08:
                            h = 1.36 - z
                        cut = (.0,) if (j + side) % 3 == 0 else ((-.03, .05, .02, -.06)[(j + side) % 4],)
                        xs = [-.150] + ([] if cut == (.0,) else [cut[0]]) + [.150]
                        for xa, xb in zip(xs[:-1], xs[1:]):
                            if q < 0 and side == 0 and .80 < z + h / 2 < 1.24:
                                continue                                     # 正面这一截留给信箱面板
                            zz = np.array([z, z, z + h, z + h] * 2)
                            panel(a, xa + .004, xb - .004, z + .004, z + h - .004, -.132, .022 * r.uniform(.7, 1.1), .010, pal[int(r.integers(6))], "rock", j=.05, tone=1 - .16 * np.clip(1 - zz / .4, 0, 1))
                        z, j = z + h, j + 1
            a.put(T.cbox(r, -.185, .185, -.185, .185, 1.355, 1.425, .015, .001, .9), "stone", "#D2CDBF", .02)
            a.col(-.16, .16, -.16, .16, 1.42)
            tuft(a, -.10, -.19, 0, .06, 7)
            tuft(a, .14, -.12, 0, .05, 6)
    with a.at((-.85, 0, 0)):
        a.B(-.135, .135, -.150, -.12, .81, 1.23, "#6E655C", "paint", b=.006)
        a.slab(-.110, .110, -.166, -.148, 1.10, 1.19, "#F1ECDF", "paint", b=.004)
        a.pic("plate1", [(-.100, -.1675, 1.105), (.100, -.1675, 1.105), (.100, -.1675, 1.185), (-.100, -.1675, 1.185)])
        a.slab(-.110, .110, -.172, -.148, .86, 1.02, "#A8563F", "paint", b=.008)            # 投信口
        a.b(-.080, .080, -.175, -.171, .965, .990, "#2E2826", "paint")
        a.slab(-.085, .085, -.180, -.171, .982, 1.004, "#C27A5F", "paint", b=.003)
        a.turn([(.012, 0), (.008, .010), (.001, .012)], 0, 0, 0, "#D9B45C", "metal", 6, rot=(pi / 2, 0, 0))
        a.V[-1] = a.V[-1] + A3(-.0, -.172, .905)
        a.slab(.035, .105, -.170, -.148, 1.035, 1.085, "#4A4A4C", "paint", b=.004)           # 对讲机
        a.b(.045, .070, -.1725, -.169, 1.048, 1.073, "#9FB8BE", "paint")
        a.turn([(.009, 0), (.001, .004)], 0, 0, 0, "#E9E2CF", "paint", 6, rot=(pi / 2, 0, 0))
        a.V[-1] = a.V[-1] + A3(.088, -.170, 1.060)
        a.slab(-.105, .015, -.168, -.148, 1.035, 1.085, "#5F7E86", "paint", b=.003)          # 门牌号
        for i, ch in enumerate("37"):
            for st in T.GLYPH[ch]:
                P = np.array(st) * .036 + [-.085 + i * .042, 1.042]
                for u, v in zip(P[:-1], P[1:]):
                    T.bar(a, (u[0], -.169, u[1]), (v[0], -.169, v[1]), .0055, .003, "paint", "#F4F0E4", up=(0, 1, 0), caps=False)
        with a.at((.04, .03, 1.425)):                                              # 柱顶一只小花盆
            a.turn([(.045, 0), (.062, .075), (.072, .075), (.072, .092), (.050, .092), (.045, .070)], 0, 0, 0, "#BF7350", n=9)
        clump(a, (.04, .03, 1.56), (.085, .085, .06), 26, (.035, .055), ["#7FAE4E", "#93C05A"], "#4F7F38", .0)
        blossoms(a, A3(.04, .03, 1.565) + ball_dirs(r, 12, .1, .5) * A3(.10, .10, .075), UP, .022, pick(r, ["#E88BA0", "#F2A9B5", "#F6DCE0"], 12))
    with a.at((.85, 0, 1.425)):
        a.B(-.060, .060, -.060, .060, 0, .020, "#4A4644", "metal", b=.005)
        a.b(-.048, .048, -.048, .048, .020, .170, WHITE, "lamp", skip="b")
        for u in SIDES:
            for v in SIDES:
                a.bar((u * .050, v * .050, .015), (u * .050, v * .050, .175), .010, col="#4A4644", mat="metal")
        for z in (.095,):
            a.b(-.054, .054, -.054, .054, z, z + .006, "#4A4644", "metal", skip="tb")
        a.put(K.lathe([(.105, .172), (.105, .184), (.030, .232), (.012, .250), (.002, .252)], 4).turn(0, 0, pi / 4).box_uv(r), "metal", "#4A4644", 0)
    a.mark("lantern", (.85, 0, 1.52))
    a.mark("door", (0, 0, 0))
    snow_pad(s, rect(.665, 1.035, -.185, .185, .03), 1.425, .10, .03, .035, step=.19, inner=(.5,), seed=1)
    snow_pad(s, rect(-1.035, -.665, -.185, .185, .03), 1.425, .085, .03, .035, step=.19, inner=(.5,), seed=2)
    snow_pad(s, rect(.775, .925, -.075, .075, .02), 0, .075, .02, .02, lambda x, y: 1.672 - .55 * np.maximum(np.abs(x - .85), np.abs(y)), step=0, inner=(.5,))
    snow_dome(s, (-.81, .03, 1.57), (.09, .09, .06), .06, 1.2, 8)


# ============================================================================ 二、花木
def limb(a, P, r0, r1, col, sides=6, k0=.72, mat="bark"):
    """一段枝干：越往根越粗越暗。"""
    P = np.asarray(P, float)
    m = len(P)
    t = np.linspace(0, 1, m)
    R = r0 + (r1 - r0) * t ** .8
    a.put(K.tube(P, R, sides, a.rng if r0 > .03 else None, .05, caps=False), mat, col, .05, smooth=True, k=np.repeat(k0 + (1.05 - k0) * t ** .6, sides), occ=.6)
    return P, R


def spray(a, P, n, pal, L=.10, w=.022, k=5, sway=.02, N=None, tone=1.0, spread=.75):
    """松针：每簇 k 根细尖片从一点散开。"""
    r = a.rng
    m = len(P)
    N = unit(np.asarray(N, float))
    u = unit(np.cross(N, unit(r.normal(0, 1, (m, 3)))))
    v = np.cross(N, u)
    t = (np.arange(k)[None] + r.uniform(-.3, .3, (m, k))) * TAU / k
    d = unit(N[:, None] * r.uniform(.35, 1.0, (m, k, 1)) + (u[:, None] * np.cos(t)[..., None] + v[:, None] * np.sin(t)[..., None]) * spread)
    s = unit(np.cross(d, N[:, None])) * w / 2
    l = L * r.uniform(.75, 1.2, (m, k, 1))
    b = np.asarray(P, float)[:, None]
    V = np.stack([b - s, b + d * l, b + s], 2).reshape(-1, 3)
    c = (pick(r, pal, m) * np.broadcast_to(tone, m)[:, None])[:, None, None] * np.array([.72, 1.22, .72])[None, None, :, None] * np.ones((1, k, 1, 1))
    nn = np.repeat(unit(N[:, None] + d * .45), 3, 1).reshape(-1, 3)
    F = [(3 * i, 3 * i + 2, 3 * i + 1) for i in range(m * k)]
    a.paint(K.Piece(V, F), c.reshape(-1, 3), smooth=True, nrm=nn, sway=np.tile([.3, 1, .3], m * k) * sway, occ=.35)


PINE_PADS = [((.05, 0, 3.10), (.50, .46, .27)), ((-.58, .10, 2.70), (.45, .40, .20)), ((.60, -.08, 2.46), (.50, .42, .21)), ((-.22, -.50, 2.26), (.42, .38, .19)), ((.12, .58, 2.12), (.46, .40, .19)),
             ((-.92, .02, 1.88), (.54, .46, .21)), ((.96, .14, 1.66), (.54, .46, .21)), ((.16, -.78, 1.50), (.52, .44, .20)), ((-.52, .70, 1.46), (.46, .40, .19)), ((1.52, -.14, 1.18), (.56, .42, .19)), ((-1.12, -.42, 1.12), (.50, .42, .19))]
PINE_TRUNK = [(0, 0, -.15), (.03, 0, .18), (.02, .01, .45), (-.14, .03, .82), (-.10, .02, 1.12), (.14, -.02, 1.42), (.16, 0, 1.70), (-.04, .03, 2.02), (-.16, .02, 2.32), (-.08, 0, 2.64), (.04, 0, 2.98)]


@item(solid=1, name="PineNiwaki")
def PineNiwaki(a, s):
    """庭院松：树干几道弯，枝子托着一层层修平的云片；最长的一枝用竹竿撑着。"""
    r = a.rng
    TR = np.array(PINE_TRUNK, float)
    t = np.linspace(0, len(TR) - 1, 17)
    P = np.stack([np.interp(t, np.arange(len(TR)), TR[:, k]) for k in range(3)], 1)
    P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    R = np.interp(np.linspace(0, 1, 17), [0, .06, .14, .5, 1], [.27, .19, .145, .105, .038])
    a.put(K.tube(P, R, 9, r, .07, caps=False), "bark", "#8A6A58", .03, smooth=True, k=np.repeat(np.linspace(.78, 1.05, 17), 9), occ=.6)
    for k in range(5):                                                       # 露在地面上的根
        q = k * TAU / 5 + r.normal(0, .2)
        limb(a, [(.10 * cos(q), .10 * sin(q), .16), (.25 * cos(q), .25 * sin(q), .05), (.42 * cos(q + .2), .42 * sin(q + .2), -.05)], .075, .025, "#7E6050", 5)
    for i, (c, q) in enumerate(PINE_PADS):
        c, q = A3(*c), A3(*q)
        if i:
            z0 = c[2] - .30 - .22 * np.hypot(c[0], c[1])
            j = int(np.argmin(np.abs(P[:, 2] - max(z0, .55))))
            B = bend(P[j], c - UP * q[2] * .45, 5, .04, .035, r, .0)
            limb(a, B, max(.028, R[j] * .52), .016, "#86675A", 5)
            for e in (-1, 1):                                                 # 托着云片的小枝
                d = unit(A3(c[1], -c[0], 0)) * e
                limb(a, bend(B[3], c + d * q[0] * .55 - UP * q[2] * .35, 2, 0, .03, r), .014, .006, "#7E6050", 3)
        n = int(40 + 82 * q[0])
        orb(a, c, q * A3(.86, .86, .74), "#4C7E42", 9, 4, .07, "leaf", low=-.12, shade=.50, occ=.35, sway=.01)
        e, w = np.linspace(-.22, .98, n), np.arange(n) * 2.39996 + i
        d = unit(np.stack([np.cos(w) * np.sqrt(1 - e ** 2), np.sin(w) * np.sqrt(1 - e ** 2), e], 1) + r.normal(0, .08, (n, 3)))
        lump = 1 + .10 * np.sin(np.arctan2(d[:, 1], d[:, 0]) * 5 + i)
        X_ = c + d * q * r.uniform(.78, .98, n)[:, None] * lump[:, None]
        h = d[:, 2]
        spray(a, X_, n, ["#689E48", "#7AB053", "#568C42", "#92C05E"], .130, .036, 4, .020, unit(d * A3(1, 1, .6) + UP * (.75 * smooth(-.15, .55, h) - .10)[:, None]), .62 + .50 * h.clip(0, 1))
        m = 14                                                                # 新芽
        k = r.permutation(n)[:m]
        spray(a, X_[k] + UP * .02, m, ["#B4D26A", "#A3C85E"], .100, .034, 3, .02, np.tile(UP, (m, 1)), 1.05, .30)
    bamboo(a, (1.50, -.36, -.12), (1.46, -.10, 1.06), .024, "#B9A764", n=5)
    bamboo(a, (1.46, .16, -.12), (1.47, -.16, 1.06), .024, "#AFA062", n=5)
    knot(a, (1.465, -.13, 1.02), .040, (0, 0, 1), "#4A3A2C", 3, tail=.09)
    a.put(K.tube([(.02, 0, .52), (.0, 0, .66)], [.150, .142], 9, caps=False), "wood", "#C2A56C", .04, smooth=True)       # 干上缠的草席
    knot(a, (.02, 0, .55), .155, (0, 0, 1), "#6B5136", 1, w=.009, tail=0)
    knot(a, (-.01, 0, .63), .150, (0, 0, 1), "#6B5136", 1, w=.009, tail=0)
    moss(a, [(q * cos(e), q * sin(e), .0) for q, e in zip(r.uniform(.15, .55, 9), r.uniform(0, TAU, 9))], (.05, .12), "#86A04C", h=.3)
    a.col(-.20, .20, -.20, .20, 2.2)
    for i, (c, q) in enumerate(PINE_PADS):
        snow_dome(s, A3(*c) + UP * .02, A3(*q) * A3(1.02, 1.02, 1.0), .13, 1.22, 12, seed=i, ragged=.13)


@item(solid=1, name="Persimmon")
def Persimmon(a, s):
    """柿子树：拐来拐去的枝条，大片的叶子有绿有橙，挂满柿子。"""
    r = a.rng
    H = 4.0
    P, R = limb(a, [(0, 0, -.15), (.02, 0, .15), (.05, .02, .60), (-.02, 0, 1.05), (.03, -.02, 1.45)], .17, .10, "#8C7A6C", 9, .75)
    ends, mids = [], []
    tips = [(-1.05, .15, 2.55), (1.10, -.10, 2.65), (-.45, -.75, 2.90), (.50, .80, 2.85), (.05, .05, 3.55), (-.75, .60, 3.25), (.78, -.55, 3.30), (-1.35, -.35, 1.95), (1.30, .45, 2.05)]
    for i, e in enumerate(tips):
        b = P[-1] if i < 7 else P[-2]
        B = bend(b, e, 6, -.05, .08, r)
        B[1:-1] = (B[:-2] + 2 * B[1:-1] + B[2:]) / 4                                # 顺一遍，拐弯是圆的
        limb(a, B, .062 if i < 7 else .045, .016, "#8C7A6C", 6, .85)
        mids.append(B)
        for j in (3, 4, 5):
            d = unit(r.normal(0, 1, 3) * A3(1, 1, .5) + A3(0, 0, .15) + unit(A3(*e) * A3(1, 1, 0)) * .5)
            C = bend(B[j], B[j] + d * r.uniform(.35, .60), 3, .05, .08, r)
            limb(a, C, .016, .005, "#8C7A6C", 3, .9)
            ends.append(C)
    cen = A3(0, 0, 2.55)
    pal = ["#6E9C3E", "#83AE48", "#5C8C3A", "#B3B04A", "#D9A244", "#D8803C"]
    for i, e in enumerate(tips):
        n = 25
        d = ball_dirs(r, n, -.6, .35)
        X_ = A3(*e) - UP * .06 + d * A3(.52, .52, .38) * r.uniform(.45, 1.0, n)[:, None]
        rgb = pick(r, pal[:5] if i % 3 else pal[1:], n) * (.70 + .40 * smooth(-.4, .8, d[:, 2]))[:, None]
        whorls(a, X_, unit(unit(X_ - cen) * .6 + UP * .6), .185, 4, rgb, .70, .10, .6, .05, .2)
    Q = np.concatenate([c[1:] for c in ends])
    k = r.integers(0, len(Q), 34)
    X_ = Q[k] + r.normal(0, .05, (34, 3))
    whorls(a, X_, unit(unit(X_ - cen) * .5 + UP * .7), .155, 4, pick(r, pal, 34) * .92, .66, .10, .6, .05, .25)
    k = r.permutation(len(Q))[:34]
    for p in Q[k]:                                                            # 柿子：扁圆，四片萼
        c = p - UP * r.uniform(.07, .12) + r.normal(0, .03, 3) * A3(1, 1, 0)
        R0 = r.uniform(.070, .086)
        L = K.lathe([(.55 * R0, -.76 * R0), (R0, -.05 * R0), (.62 * R0, .66 * R0)], 7)
        L.F += [tuple(range(14, 21)), tuple(range(6, -1, -1))]
        col = lin(("#E8812E", "#EE9438", "#DE6E28")[int(r.integers(3))])
        a.paint(K.Piece(L.V + c, L.F), col * np.repeat([.74, 1.05, 1.06], 7)[:, None], smooth=True, nrm=unit(L.V + UP * .01), sway=.045, occ=.2)
        a.paint(K.Piece([c + A3(q * cos(w) * R0, q * sin(w) * R0, (.70, .60)[j % 2] * R0) for j, (w, q) in enumerate((j * pi / 4, (.80, .28)[j % 2]) for j in range(8))] , [tuple(range(8))]), lin("#7E8E3E"), sway=.045, occ=.2)
    n = 16                                                                    # 落叶
    q, e = r.uniform(.2, 1.3, n), r.uniform(0, TAU, n)
    leaves(a, np.stack([q * np.cos(e), q * np.sin(e), np.full(n, .012)], 1), UP, r.uniform(.11, .15, n), pick(r, ["#D8803C", "#D9A244", "#B5563A"], n), .62, 0, sway=0, face=.15)
    tuft(a, .15, -.12, 0, .10, 8)
    tuft(a, -.17, .06, 0, .08, 7)
    a.col(-.15, .15, -.15, .15, 1.6)
    for i, B in enumerate(mids):
        snow_bough(s, B, np.linspace(.062, .018, len(B)), .055, seed=i)
        snow_dome(s, A3(*tips[i]) - UP * .10, (.36, .36, .24), .06, 1.05, 10, seed=i, ragged=.22)


def bloom_twigs(a, base, d, L, r0, col, rng, k=3):
    P = bend(base, A3(*base) + unit(A3(*d)) * L, k, -.03, .04, rng)
    limb(a, P, r0, .004, col, 3, .9)
    return P


@item(solid=1, name="PlumTree")
def PlumTree(a, s):
    """老梅：树皮发黑、枝子曲折，直直的新枝上缀满红梅。"""
    r = a.rng
    BK = "#5E4A46"
    P, R = limb(a, [(-.05, 0, -.15), (0, 0, .12), (.10, .02, .42), (-.02, .04, .78), (-.18, 0, 1.08), (-.10, -.03, 1.36)], .185, .115, BK, 9, .75)
    orb(a, (.09, -.09, .46), (.07, .05, .06), BK, 6, 3, .15, "bark")               # 瘤疤
    big = [(3, [(-.02, .04, .78), (.36, .02, 1.02), (.62, -.10, 1.40), (1.02, -.06, 1.58), (1.30, .08, 1.95)], .080), (5, [(-.10, -.03, 1.36), (.12, -.14, 1.72), (.02, -.24, 2.08), (.34, -.30, 2.46), (.42, -.22, 2.80)], .078),
           (5, [(-.10, -.03, 1.36), (-.48, .06, 1.58), (-.70, .02, 1.98), (-1.10, .12, 2.12), (-1.28, .04, 2.46)], .078), (5, [(-.10, -.03, 1.36), (-.16, .30, 1.66), (-.02, .58, 1.92), (-.22, .80, 2.28), (-.12, .88, 2.62)], .066),
           (4, [(-.18, 0, 1.08), (-.52, -.26, 1.28), (-.70, -.62, 1.38), (-.98, -.78, 1.72)], .058), (4, [(.62, -.10, 1.40), (.70, .28, 1.70), (.62, .60, 1.98), (.86, .74, 2.30)], .050)]
    twigs, bones = [], []
    for _, Q, w in big:
        Q = np.array(Q, float)
        t = np.linspace(0, len(Q) - 1, 2 * len(Q) - 1)
        B = np.stack([np.interp(t, np.arange(len(Q)), Q[:, k]) for k in range(3)], 1)
        B[1:-1] += r.normal(0, .025, (len(B) - 2, 3))
        limb(a, B, w, .020, BK, 6, .88)
        bones.append((B, w))
        for j in range(2, len(B)):
            for _ in range(2 if j > 2 else 1):
                d = unit(r.normal(0, 1, 3) * A3(1, 1, .4) + UP * r.uniform(.4, 1.6) + unit(B[j] * A3(1, 1, 0)) * .6)
                twigs.append(bloom_twigs(a, B[j], d, r.uniform(.30, .62), .010, "#6E5248", r, 2))
    C, N = [], []
    for T_ in twigs:
        m = 6
        t = np.linspace(.12, 1.02, m) + r.normal(0, .05, m)
        t = t.clip(0, 1.05) * (len(T_) - 1)
        q = np.stack([np.interp(t, np.arange(len(T_)), T_[:, k]) for k in range(3)], 1)
        e = unit(r.normal(0, 1, (m, 3)) + A3(0, -.1, .25))
        C.append(q + e * .040)
        N.append(e)
    for B, w in bones:                                                        # 老枝上直接开的几朵
        q = B[r.integers(1, len(B), 5)]
        e = unit(r.normal(0, 1, (5, 3)) + UP * .4)
        C.append(q + e * (w * .55 + .02))
        N.append(e)
    C, N = np.concatenate(C), np.concatenate(N)
    n = len(C)
    pal = ["#E2627F", "#EC86A0", "#D64B6E", "#F2A5B6"]
    cen = A3(0, 0, 1.9)
    N = unit(N * .7 + unit(C - cen) * .5)
    rgb = pick(r, pal, n, .06) * (.84 + .22 * smooth(-.4, .9, N[:, 2]))[:, None]
    big_ = r.random(n) < .24
    blossoms(a, C[big_], N[big_], r.uniform(.062, .078, big_.sum()), rgb[big_], "#F4D264", 5, .30, .035, wide=.52)
    k = ~big_
    leaves(a, C[k], N[k], r.uniform(.115, .150, k.sum()), rgb[k], 1.0, 0, .7, "five", .035, .15)
    m = 330                                                                   # 花苞和远处填色的小瓣
    k = r.integers(0, n, m)
    leaves(a, C[k] + r.normal(0, .06, (m, 3)), N[k], r.uniform(.060, .095, m), pick(r, ["#D24A6C", "#E2627F", "#EC86A0", "#F2A5B6"], m), .85, 0, .75, "petal", .035, .2)
    n = 34
    q, e = r.uniform(.1, 1.5, n), r.uniform(0, TAU, n)
    leaves(a, np.stack([q * np.cos(e), q * np.sin(e), np.full(n, .010)], 1), UP, .045, pick(r, pal, n), .8, 0, sway=0, face=.12, shape="petal")
    moss(a, [(.10, -.15, .25), (-.10, -.13, .60), (.16, .10, .12), (-.16, .10, .02), (.02, -.20, .02)], (.05, .08), "#86A04C", h=.35)
    tuft(a, .18, -.10, 0, .09, 8)
    a.col(-.17, .15, -.16, .16, 1.5)
    for i, (B, w) in enumerate(bones):
        snow_bough(s, B, np.linspace(w, .022, len(B)), .060, seed=i, steep=.86)
    for i, T_ in enumerate(twigs[::3]):
        snow_bough(s, T_[1:], .012, .032, seed=i + 20, steep=.80)


@item(solid=1, name="MapleSmall")
def MapleSmall(a, s):
    """红枫：几根细干分出来，叶子一层层平展，像一片片红云。"""
    r = a.rng
    BK = "#8E7B70"
    P, _ = limb(a, [(0, 0, -.12), (.02, 0, .14), (-.03, .01, .42), (.02, 0, .66)], .115, .078, BK, 8, .75)
    pads = [((0, 0, 2.72), .60), ((-.62, .15, 2.40), .58), ((.62, -.12, 2.34), .60), ((-.20, -.62, 2.12), .56), ((.16, .66, 2.08), .56), ((-1.02, -.18, 1.86), .56), ((1.06, .22, 1.80), .58), ((.46, -.80, 1.66), .52), ((-.62, .74, 1.62), .50)]
    pal = ["#CC4030", "#D9573A", "#B5302C", "#E37A42", "#C23A34"]
    cen, bones = A3(0, 0, 1.7), []
    stems = [bend(P[-1], (x, y, z), 4, -.04, .05, r) for x, y, z in ((-.30, .06, 1.55), (.34, -.04, 1.50), (.02, .20, 1.75))]
    for q in stems:
        limb(a, q, .058, .032, BK, 6, .9)
    for i, (c, q) in enumerate(pads):
        c = A3(*c)
        b = stems[int(np.argmin([np.linalg.norm((S_[-1] - c) * A3(1, 1, .3)) for S_ in stems]))]
        B = bend(b[-1 if c[2] > 2 else -2], c - UP * .05, 5, -.03, .05, r)
        limb(a, B, .030, .008, BK, 5, .95)
        bones.append(B)
        for e in range(3):
            d = A3(cos(e * 2.1 + i), sin(e * 2.1 + i), .02) * q * .7
            limb(a, bend(B[3], c + d, 2, 0, .04, r), .010, .004, BK, 3, .95)
        n = 40
        t, k = r.uniform(0, TAU, n), np.sqrt(r.uniform(.02, 1, n))
        z = .10 * (1 - k ** 2) + r.normal(0, .035, n)
        C = c + np.stack([k * q * np.cos(t), k * q * .88 * np.sin(t), z], 1)
        N = unit(np.stack([k * .55 * np.cos(t), k * .55 * np.sin(t), np.ones(n)], 1) * .6 + unit(C - cen) * .5)
        rgb = pick(r, pal, n) * (.80 + .30 * smooth(-.05, .12, z))[:, None]
        leaves(a, C, N, r.uniform(.17, .22, n), rgb, 1.0, 0, .55, "star", .045, .18, ax=np.stack([np.cos(t), np.sin(t), np.full(n, -.25)], 1), face=.30)
        n = 54                                                                # 底下和里面用简叶垫厚
        t, k = r.uniform(0, TAU, n), np.sqrt(r.uniform(.0, 1.05, n))
        C = c + np.stack([k * q * np.cos(t), k * q * .88 * np.sin(t), .04 * (1 - k ** 2) - .06 + r.normal(0, .035, n)], 1)
        leaves(a, C, UP + r.normal(0, .3, (n, 3)), r.uniform(.12, .17, n), pick(r, ["#A82C2C", "#BE3A32", "#942428"], n), .72, .1, .5, "dia", .04, .35)
    n = 26
    q, e = r.uniform(.2, 1.4, n), r.uniform(0, TAU, n)
    leaves(a, np.stack([q * np.cos(e), q * np.sin(e), np.full(n, .012)], 1), UP, r.uniform(.11, .15, n), pick(r, pal, n), 1.0, 0, sway=0, face=.12, shape="star")
    moss(a, [(.12 * cos(q), .12 * sin(q), .0) for q in np.arange(5) * 1.3], (.06, .11), "#86A04C", h=.35)
    a.col(-.13, .13, -.13, .13, 1.5)
    for i, ((c, q), B) in enumerate(zip(pads, bones)):
        snow_dome(s, A3(*c) - UP * .03, (q * .86, q * .76, .15), .085, 1.2, 11, seed=i, ragged=.20)


def azalea(a, s, flower):
    r = a.rng
    for i in range(5):
        q = i * 1.26
        limb(a, bend((.06 * cos(q), .06 * sin(q), -.05), (.28 * cos(q), .28 * sin(q), .26), 2, 0, .05, r), .018, .010, "#8E7A64", 4)
    c, R = A3(0, 0, .30), A3(.58, .54, .36)
    orb(a, c, R * .86, "#3B6A33", 11, 5, .05, "leaf", low=-.75, shade=.55, occ=.5)
    n = 122 if flower else 178
    d = unit(np.stack([np.cos(np.arange(n) * 2.39996) * np.sqrt(1 - (q := np.linspace(-.80, .985, n)) ** 2), np.sin(np.arange(n) * 2.39996) * np.sqrt(1 - q ** 2), q], 1) + r.normal(0, .05, (n, 3)))
    lump = 1 + .035 * np.sin(np.arctan2(d[:, 1], d[:, 0]) * 6) * np.sin(d[:, 2] * 7)
    N = unit(d / R)
    tone = .58 + .50 * smooth(-.4, .8, d[:, 2])
    new = r.random(n) < .30
    rgb = np.where(new[:, None], pick(r, ["#93C24C", "#A5CE5A"], n), pick(r, ["#558C36", "#63993E", "#4B8034"], n)) * tone[:, None]
    whorls(a, c + d * R * .92 * lump[:, None], N, .092, 5, rgb, .55, .55, sway=.008, occ=.2 + .3 * (d[:, 2] < 0))
    if flower:
        m = 104
        q = np.linspace(-.45, .98, m)
        t = np.arange(m) * 2.39996 + 1
        d = unit(np.stack([np.cos(t) * np.sqrt(1 - q ** 2), np.sin(t) * np.sqrt(1 - q ** 2), q], 1) + r.normal(0, .07, (m, 3)))
        P = c + d * R * r.uniform(1.03, 1.10, m)[:, None]
        rgb = pick(r, ["#E4568E", "#EE7AA6", "#D8437C", "#F29CBC"], m, .05)
        leaves(a, P, unit(d / R), r.uniform(.105, .135, m), rgb, 1.0, 0, .55, "five", .010, .12, face=.35)
        leaves(a, P + unit(d / R) * .012, unit(d / R), .034, pick(r, ["#B8265E"], m), 1.0, 0, .7, "petal", .010, .1, face=.2)
        n = 26
        q, e = r.uniform(.45, .85, n), r.uniform(0, TAU, n)
        leaves(a, np.stack([q * np.cos(e), q * np.sin(e), np.full(n, .010)], 1), UP, .06, pick(r, ["#E4568E", "#EE7AA6"], n), .8, 0, sway=0, face=.12, shape="petal")
    for q in (.6, 2.4, 4.4, 5.4):
        tuft(a, .52 * cos(q), .50 * sin(q), 0, .07, 6, (.06, .16))
    a.col(-.42, .42, -.40, .40, .55)
    snow_dome(s, c, R * 1.02, .11, 1.02, 14, seed=3, ragged=.12)


@item(solid=1, name="AzaleaMound")
def AzaleaMound(a, s):
    """修成球的杜鹃，满树桃红。"""
    azalea(a, s, True)


@item(solid=1, name="AzaleaGreen")
def AzaleaGreen(a, s):
    azalea(a, s, False)


@item(solid=1, name="Hydrangea")
def Hydrangea(a, s):
    """绣球：大叶子上顶着一团团花球，从蓝渐到紫。"""
    r = a.rng
    heads = []
    m = 11
    for i in range(m):
        q, t = math.sqrt((i + .4) / m), i * 2.39996 + .5
        heads.append(A3(.60 * q * cos(t), .52 * q * sin(t), .60 + .34 * math.sqrt(1 - .82 * q * q) + r.normal(0, .02)))
    for h in heads:
        limb(a, bend(h * A3(.25, .25, 0), h, 2, 0, .04, r), .012, .008, "#7E9A52", 4, mat="bark")
    orb(a, (0, 0, .42), (.44, .38, .32), "#4A7F38", 10, 4, .08, "leaf", low=-.85, shade=.6, occ=.4)
    n = 140
    q, t = np.linspace(-.85, .9, n), np.arange(n) * 2.39996
    d = unit(np.stack([np.cos(t) * np.sqrt(1 - q ** 2), np.sin(t) * np.sqrt(1 - q ** 2), q], 1) + r.normal(0, .08, (n, 3)))
    P = A3(0, 0, .42) + d * A3(.64, .57, .42) * r.uniform(.78, 1.02, n)[:, None]
    leaves(a, P, unit(d + UP * .35), r.uniform(.19, .26, n), pick(r, ["#5E9A3E", "#70AA48", "#4C8636", "#83B852"], n) * (.62 + .46 * smooth(-.6, .8, d[:, 2]))[:, None], .72, .45, .5, "leaf", .02, .3)
    cols = lin(["#6C8FD8", "#8A84D6", "#A67FCE", "#C48CCB", "#7FA6E0"])
    for i, h in enumerate(heads):
        R = r.uniform(.120, .150)
        k = np.clip((h[0] + .6) / 1.2 * 3.2 + r.normal(0, .3), 0, 3)
        c0 = cols[int(k)] * (1 - k % 1) + cols[min(int(k) + 1, 3)] * (k % 1)
        orb(a, h, R * .90, WHITE, 6, 4, .0, shade=0, occ=.2, sway=.02)
        a.c[-1] = a.c[-1] * c0 * .80
        n = 19
        e = np.linspace(-.45, .97, n)
        t = np.arange(n) * 2.39996 + i
        d = unit(np.stack([np.cos(t) * np.sqrt(1 - e ** 2), np.sin(t) * np.sqrt(1 - e ** 2), e], 1) + r.normal(0, .06, (n, 3)))
        leaves(a, h + d * R, d, r.uniform(.096, .112, n), c0 * (.78 + .34 * smooth(-.5, .8, e))[:, None] * r.normal(1, .06, (n, 1)), 1.0, 0, .75, "cross", .02, .12, face=.18)
    tuft(a, .35, -.42, 0, .08, 7)
    tuft(a, -.42, -.32, 0, .08, 7)
    a.col(-.45, .45, -.40, .40, .85)
    for i, h in enumerate(heads):
        snow_dome(s, h, .135, .055, 1.05, 8, seed=i, ragged=.1)


@item(solid=1, name="Nandina")
def Nandina(a, s):
    """南天竹：直立的细秆，层层羽叶带点红，垂着几串红果。"""
    r = a.rng
    tops = []
    for i in range(7):
        t, q = i * 2.39996, .05 + .11 * (i / 7)
        B = A3(q * cos(t), q * sin(t), -.05)
        E = A3(q * 2.6 * cos(t), q * 2.6 * sin(t), r.uniform(.70, 1.18))
        S_ = bend(B, E, 3, 0, .02, r)
        limb(a, S_, .013, .008, "#9A7A5A", 4)
        tops.append(E)
        for z in (.45, .72, 1.0):
            c = B + (E - B) * z
            for k in range(3):
                e = t + k * 2.1 + z * 5
                d = unit(A3(cos(e), sin(e), .42))
                L = r.uniform(.24, .34) * (1.15 - .25 * z)
                u = np.repeat(np.linspace(.35, 1.05, 5), 2)
                sd = np.cross(UP, d)
                C = c + d * (L * u)[:, None] - UP * (.16 * u ** 2 * L / .3)[:, None] + sd * (np.tile([-1, 1], 5) * .045)[:, None]
                ax = unit(d * .7 + sd * np.tile([-1, 1], 5)[:, None] * .9 - UP * .15)
                rgb = np.where(r.random((10, 1)) < .34 * z, pick(r, ["#C8583C", "#D97A4A", "#B34438"], 10), pick(r, ["#6BA04A", "#58903E", "#7FB155"], 10)) * (.66 + .40 * z)
                leaves(a, C, UP + d * .5, r.uniform(.115, .150, 10), rgb, .44, 0, .5, "dia", .03 * z, .25, ax=ax, face=.35)
    for i in range(6):
        E = tops[i]
        d = A3(cos(i * 2.4 + 1), sin(i * 2.4 + 1) - .2, 0)
        t = np.linspace(0, 1, 11)
        P = E + d * (.10 + .13 * t)[:, None] + UP * (.05 - .24 * t ** 1.6)[:, None]
        a.paint(K.tube(P[::5], .004, 3, caps=False), lin("#A8683E")[0], sway=.02)
        Q = P + r.normal(0, .024, (11, 3))
        O = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
        F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
        V = (Q[:, None] + O[None] * .0235).reshape(-1, 3)
        c = pick(r, ["#D8322E", "#E24A38", "#C22A2C"], 11, .05)[:, None] * np.array([.95, .95, .95, .95, 1.25, .65])[None, :, None]
        a.paint(K.Piece(V, [tuple(q + 6 * j for q in f) for j in range(11) for f in F]), c.reshape(-1, 3), smooth=True, nrm=np.tile(O, (11, 1)), sway=.02, occ=.15)
    tuft(a, .10, -.12, 0, .10, 8)
    moss(a, [(.12, .05, 0), (-.12, -.06, 0), (.02, .14, 0)], (.06, .09), "#86A04C", h=.3)
    a.col(-.18, .18, -.18, .18, 1.0)
    for i, E in enumerate(tops):
        snow_dome(s, E - UP * .07, (.12, .12, .07), .045, 1.15, 8, seed=i, ragged=.12)


FERN = ("#74AC4A", "#8CC056", "#5F9A44")


@item(solid=1, name="FernRock")
def FernRock(a, s):
    """蕨与石组：一立一卧一伏三块石头，石缝里蕨叶弓出来。"""
    r = a.rng
    boulder(a, (.05, .14, .24), (.62, .46, .84), "#B2AB9C", .75, .5, rough=.05)
    boulder(a, (-.44, -.05, .12), (.72, .50, .48), "#B5AA94", .9, .1)
    boulder(a, (.46, -.18, .06), (.50, .42, .30), "#9FA097", .9, 1.0, n=2)
    ferns(a, -.10, -.24, .0, 9, .52, pairs=7, pal=FERN)
    ferns(a, .36, .12, .0, 7, .42, pairs=6, a0=.4, pal=FERN)
    ferns(a, -.62, .20, .0, 6, .38, pairs=6, a0=1.5, pal=FERN)
    moss(a, [(.62 * q * cos(t), .42 * q * sin(t), 0) for q, t in zip(r.uniform(.7, 1.1, 12), r.uniform(0, TAU, 12))], (.05, .11), "#86A04C", h=.3)
    daisies(a, .20, -.40, 0, .13, 9, .022, ["#F6F0DE", "#FBF6E8"], (.05, .12))
    P = A3(-.30, -.34, .03) + r.normal(0, 1, (14, 3)) * A3(.09, .05, .015)
    leaves(a, P, UP, .06, pick(r, ["#6E9F48", "#86B455"], 14), .9, .1)
    a.col(-.72, .66, -.28, .32, .55)
    snow_dome(s, (.05, .14, .24), (.31, .23, .41), .11, .85, 11, seed=1, ragged=.07)
    snow_dome(s, (-.44, -.05, .12), (.35, .25, .23), .10, 1.0, 11, seed=2, ragged=.08)
    snow_dome(s, (.46, -.18, .06), (.24, .21, .14), .09, 1.05, 10, seed=3, ragged=.08)


@item(1.9, .95, solid=0, name="BedFlower")
def BedFlower(a, s):
    """花圃：旧木板围边，后排飞燕草，中间郁金香和雏菊，前沿一溜三色堇和垂下来的小蓝花。"""
    r = a.rng
    hx, hy = .92, .44
    for y, q in ((-hy, 1), (hy, 1)):
        for k in range(2):
            T.beam(a, (-hx - .02, y, .05 + k * .095), (hx + .02, y, .05 + k * .095), .032, .090, "wood", ("#94785A", "#A4876A", "#836A50", "#9B7F62")[k + (y > 0) * 2], segs=2, warp=.003)
    for x in (-hx, hx):
        for k in range(2):
            T.beam(a, (x, -hy, .05 + k * .095), (x, hy, .05 + k * .095), .032, .090, "wood", ("#8E7356", "#A08366")[k])
    for x in (-hx, 0, hx):
        for y in (-hy, hy):
            T.beam(a, (x, y * 1.05, -.15), (x, y * 1.05, .22), .045, .045, "wood", "#75604A", up=(0, 1, 0))
    G = K.sheet(lambda u, v: np.stack([(-1 + 2 * u) * (hx - .01), (-1 + 2 * v) * (hy - .01), .155 + .025 * np.sin(u * 17) * np.sin(v * 9) + .02 * np.sin(pi * v)], 1), 8, 4)
    a.put(G, "rock", "#5E4634", .02, smooth=True, k=1 + .15 * np.sin(G.V[:, 0] * 31) * np.sin(G.V[:, 1] * 27), occ=.4)
    for i in range(6):                                                        # 飞燕草
        p = A3(-.76 + i * .30 + r.normal(0, .03), .26 + r.normal(0, .04), .15)
        H = r.uniform(.58, .80)
        limb(a, bend(p, p + A3(r.normal(0, .04), r.normal(0, .03), H), 2, 0, .01, r), .008, .004, "#7FA04A", 3)
        n = 15
        z = np.linspace(.32, 1.0, n)
        t = np.arange(n) * 2.4
        d = np.stack([np.cos(t), np.sin(t) - .3, .15 + 0 * t], 1)
        pal = (["#6F7FD6", "#8C92E2"], ["#B07FCB", "#C79BDA"], ["#E88BA8", "#F2ABC0"])[i % 3]
        leaves(a, p + UP * (H * z)[:, None] + unit(d) * (.048 * (1.25 - .8 * z))[:, None], d, .098 * (1.25 - .62 * z), pick(r, pal, n), 1.0, 0, .6, "five", .05 * z, .15, face=.25)
        t = r.uniform(0, TAU, 7)
        leaves(a, p + UP * (H * r.uniform(.04, .30, 7))[:, None] + np.stack([np.cos(t), np.sin(t), 0 * t], 1) * .06, np.stack([np.cos(t), np.sin(t), .8 + 0 * t], 1), r.uniform(.12, .17, 7), pick(r, GREEN, 7), .55, .3, sway=.02)
    for i in range(11):                                                       # 郁金香
        p = A3(-.80 + i * .16 + r.normal(0, .02), .02 + .07 * (i % 2) + r.normal(0, .02), .15)
        H = r.uniform(.26, .36)
        a.paint(K.tube([p, p + A3(.01, 0, H)], .006, 3, caps=False), lin("#7FA850")[0], sway=[0, 0, 0, .03, .03, .03])
        c = pick(r, [("#E2504A", "#F2B83E", "#F0879E", "#F6F0DC")[i % 4]], 1)[0]
        L = K.lathe([(.010, 0), (.030, .022), (.030, .048), (.019, .074)], 6)
        L.V[18:, 2] += np.tile([.012, -.012], 3)
        a.paint(K.Piece(L.V + p + A3(.01, 0, H), L.F), c * np.repeat([.72, .95, 1.08, 1.12], 6)[:, None], smooth=True, sway=.03, occ=.2)
        grass(a, np.tile(p, (2, 1)), r.uniform(.18, .26, 2), .040, pick(r, ["#6FA054", "#82B060"], 2), .55, .02, np.stack([np.cos(q := r.uniform(0, TAU, 2)), np.sin(q), 0 * q], 1))
    daisies(a, -.05, .13, .16, .30, 12, .036, ["#FBF6E8", "#F6EED8"], (.24, .36), petals=6)
    x = r.uniform(-.86, .86, 60)
    P = np.stack([x, r.uniform(-.40, .20, 60), .17 + r.uniform(0, .05, 60)], 1)
    leaves(a, P, UP + r.normal(0, .4, (60, 3)), r.uniform(.07, .11, 60), pick(r, GREEN, 60) * .92, .7, .2, sway=.012)
    n = 26                                                                    # 三色堇
    P = np.stack([np.linspace(-.84, .84, n) + r.normal(0, .02, n), -.31 + r.normal(0, .045, n), .235 + r.normal(0, .015, n)], 1)
    c = pick(r, ["#8E5FC0", "#F2C445", "#C24A78", "#F6F0DC", "#7B6FD0"], n)
    leaves(a, P, (0, -.7, 1), .085, c, 1.0, 0, .6, "five", .012, .12, face=.22)
    leaves(a, P + A3(0, -.010, .012), (0, -.7, 1), .036, pick(r, ["#4E2E5E", "#5A3A2E"], n), .9, 0, .6, "petal", .012, .1, face=.1)
    n = 46                                                                    # 垂过木边的小蓝花
    x = np.concatenate([r.normal(-.55, .16, 24), r.normal(.42, .16, 22)])
    P = np.stack([x, -.455 - r.uniform(0, .04, n), .20 - r.uniform(0, .13, n)], 1)
    leaves(a, P, (0, -1, .6), r.uniform(.045, .065, n), pick(r, ["#6FA24A", "#86B455"], n), .7, .6, sway=.015)
    leaves(a, P[::2] + A3(0, -.022, .008), (0, -1, .7), .046, pick(r, ["#7FA0E0", "#A9BEEC", "#6F8AD6"], n // 2), 1.0, 0, .6, "five", .015, .1, face=.2)
    with a.at((.70, -.46, .10), yaw=.12):                                          # 木签
        T.beam(a, (0, 0, -.05), (0, 0, .24), .05, .010, "wood", "#D2B488", up=(0, 1, 0), bevel=.002)
        a.pic("seed4", [(-.036, -.0075, .135), (.036, -.0075, .135), (.036, -.0075, .235), (-.036, -.0075, .235)], (.1, .1, .9, .95))
    a.col(-.95, .95, -.47, .47, .22)
    snow_pad(s, rect(-hx + .02, hx - .02, -hy + .02, hy - .02, .05), .17, .10, .0, .0, lump=.35, step=.30, inner=(.6,), seed=2)
    for y in (-hy, hy):
        snow_strip(s, [(x, y, .195) for x in np.linspace(-hx - .02, hx + .02, 8)], .018, .055, .02, .018, seed=3)
    for i in range(6):
        snow_dome(s, (-.76 + i * .30, .26, .22 + .03 * (i % 2)), (.11, .10, .08), .06, 1.3, 7, seed=i)


@item(2.1, 1.25, solid=0, name="BedVeg")
def BedVeg(a, s):
    """小菜畦：一垄萝卜、一垄白菜、一垄葱，插着菜籽袋的签子，竹架上爬豆蔓。"""
    r = a.rng
    fn = lambda u, v: np.stack([(-1 + 2 * u) * (1.0 + .02 * np.sin(v * 23)), (-1 + 2 * v) * .58, -.02 + .115 * np.abs(np.sin(pi * 3 * v)) ** .7 * np.minimum(1, np.minimum(u, 1 - u) * 14) ** .5 * (1 + .10 * np.sin(u * 19 + v * 5))], 1)
    G = K.sheet(fn, 12, 15)
    a.put(G, "rock", "#6B4E38", .02, smooth=True, k=.86 + 2.0 * G.V[:, 2].clip(0, .12) + .10 * np.sin(G.V[:, 0] * 37) * np.sin(G.V[:, 1] * 41), occ=.4)
    rows = (-.387, 0, .387)
    for i in range(7):                                                        # 萝卜：白肩膀露出地面
        p = A3(-.82 + i * .27 + r.normal(0, .015), rows[0] + r.normal(0, .015), .06)
        L = K.lathe([(.040, 0), (.042, .05), (.032, .078), (.012, .086)], 7)
        a.paint(K.Piece(L.V + p, L.F), lin("#F6F3E6") * np.repeat([.80, 1.0, 1.0, .9], 7)[:, None] * np.repeat([[1, 1, 1], [1, 1, 1], [.80, .98, .62], [.70, .95, .5]], 7, 0), smooth=True, occ=.3)
        n = 7
        t = np.arange(n) * TAU / n + r.uniform(0, 1)
        d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
        grass(a, p + UP * .08 + d * .012, r.uniform(.24, .32, n), .080, pick(r, ["#5E9A3E", "#70AA48", "#4F8A38"], n), .85, .03, d, segs=((0, .22), (.35, .75), (.70, 1.0), (1.0, 0)), droop=.45)
    for i in range(5):                                                        # 白菜
        p = A3(-.76 + i * .38 + r.normal(0, .015), rows[1] + r.normal(0, .015), .07)
        orb(a, p + UP * .10, (.085, .085, .115), "#E6EBB4", 7, 4, .04, shade=.35, occ=.3)
        for ring, (n, L, lean, w) in enumerate(((5, .22, .34, .17), (7, .23, .75, .20))):
            t = np.arange(n) * TAU / n + ring * .4 + r.normal(0, .08, n)
            d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
            c = pick(r, (["#C2DA82", "#B2D072"], ["#7DB04C", "#6CA243"])[ring], n)
            grass(a, p + d * (.045 + .02 * ring), np.full(n, L), w, c, lean, .012, d, segs=((0, .55), (.35, .95), (.70, 1.0), (.96, .42), (1.0, 0)), droop=.35 + .2 * ring, tone=(1.15 if ring == 0 else .95, 1.0))
    for i in range(17):                                                       # 葱
        p = A3(-.90 + i * .112 + r.normal(0, .010), rows[2] + r.normal(0, .015), .06)
        q = A3(r.normal(0, .03), r.normal(0, .03), 0)
        L = K.tube([p, p + UP * .10 + q * .2, p + UP * r.uniform(.28, .36) + q], [.013, .012, .010], 4, caps=False)
        a.paint(L, np.repeat(lin(["#F6F4E4", "#CFE3B4", "#4E8E58"]), 4, 0), smooth=True, sway=np.repeat([0, 0, .02], 4))
        t = r.uniform(0, TAU)
        grass(a, np.tile(p + UP * .26 + q * .8, (3, 1)), r.uniform(.16, .24, 3), .026, pick(r, ["#4E8E58", "#5E9E60", "#3F7C50"], 3), .75, .04, np.stack([np.cos(t + np.arange(3) * 2.1), np.sin(t + np.arange(3) * 2.1), 0 * np.arange(3)], 1), segs=((0, 1.0), (.5, 1.0), (1.0, 0)))
    for i, (y, n) in enumerate(zip(rows, ("seed1", "seed2", "seed3"))):
        with a.at((1.0, y, .06), yaw=.25 - .2 * i):
            T.beam(a, (0, 0, -.12), (0, 0, .30), .022, .012, "wood", "#CDB084", up=(0, 1, 0), bevel=.002)
            a.pic(n, [(-.055, -.010, .15), (.055, -.010, .15), (.055, -.010, .315), (-.055, -.010, .315)])
            a.pic(n, [(.055, .010, .15), (-.055, .010, .15), (-.055, .010, .315), (.055, .010, .315)], col="#D8CBB0")
    for x in (-1.02, -.68, -.34):                                              # 人字竹架和豆蔓
        bamboo(a, (x, .64, -.1), (x + .02, .52, 1.10), .011, "#B9A764", .30, 4, caps=False)
        bamboo(a, (x + .02, .40, -.1), (x, .54, 1.10), .011, "#AFA062", .30, 4, caps=False)
    bamboo(a, (-1.10, .535, 1.03), (-.24, .535, 1.05), .012, "#B9A764", .28, 4)
    n = 46
    z = r.uniform(.08, 1.12, n)
    P = np.stack([np.array([-1.02, -.68, -.34])[r.integers(0, 3, n)] + r.normal(0, .06, n), .52 + (1 - z) * .09 * r.choice(SIDES, n) + r.normal(0, .03, n), z], 1)
    leaves(a, P, np.stack([r.normal(0, .5, n), r.choice(SIDES, n), .5 + 0 * z], 1), r.uniform(.10, .14, n), pick(r, GREEN, n), .80, .4, shape="dia", sway=.02)
    leaves(a, P[:9] - UP * .06 + A3(0, -.02, 0), (0, -1, 0), .11, pick(r, ["#8DBB55"], 9), .16, 3, ax=np.tile(A3(.1, 0, -1), (9, 1)), sway=.02)
    leaves(a, P[9:16] + A3(0, -.05, 0), (0, -1, .3), .06, pick(r, ["#C99AD8", "#F3E6F4"], 7), .9, 0, shape="petal", sway=.02)
    a.col(-1.0, 1.0, .50, .60, 1.0)
    snow_pad(s, rect(-1.0, 1.0, -.58, .58, .10), 0, .085, .03, .05, lambda x, y: -.01 + .075 * np.abs(np.sin(pi * 3 * (y / 1.16 + .5))) ** .7, lump=.2, step=.34, inner=(.78, .52, .26), seed=5)
    for i in range(5):
        snow_dome(s, (-.76 + i * .38, 0, .17), (.13, .13, .09), .06, 1.25, 8, seed=i)


def potted(a, x, y, z, r, h, kind, col, seed=0):
    """一盆花草。盆七边、有厚边，花草有十来种长法。返回植株顶高。"""
    g = a.rng
    mat = "paint"
    prof = [(r * .70, 0), (r * .96, h * .84), (r * 1.10, h * .84), (r * 1.08, h), (r * .86, h * .94)]
    a.put(K.lathe(prof, 8, g, .012).move(x, y, z), mat, col, .05, smooth=True, k=np.repeat([.80, 1.0, 1.02, 1.08, .7], 8), occ=.6)
    a.put(K.Piece([(x + r * .84 * cos(t), y + r * .84 * sin(t), z + h * .90) for t in np.arange(8) * TAU / 8], [tuple(range(8))]).box_uv(g), "rock", "#5A4433", 0, occ=.5)
    c, q = A3(x, y, z + h), r / .10
    if kind == "gera":                                                        # 天竺葵
        clump(a, c + UP * .07 * q, A3(.13, .13, .08) * q, 22, (.06 * q, .09 * q), ["#6BA046", "#7FB155", "#58903E"], "#3F6F34", .0, wide=.95)
        P = c + ball_dirs(g, 8, .15, .7) * A3(.12, .12, .15) * q + UP * .06 * q
        leaves(a, P, P - c, .072 * q, pick(g, [("#E2504A", "#F0879E", "#F6F0DC", "#E8834A")[seed % 4]], 8), 1, 0, .6, "five", .02, .1)
        return .22 * q
    if kind == "fern":
        ferns(a, *c, 6, .25 * q, pairs=4)
        return .2 * q
    if kind == "spike":                                                       # 虎尾兰
        n = 7
        t = np.arange(n) * 2.4
        grass(a, c + np.stack([.03 * q * np.cos(t), .03 * q * np.sin(t), 0 * t - .02], 1), g.uniform(.20, .32, n) * q, .046 * q, pick(g, ["#5E8F4E", "#7FA95A"], n), .22, .01, segs=((0, .8), (.5, 1), (1, 0)))
        return .3 * q
    if kind == "succ":                                                        # 多肉
        whorls(a, c + A3([-.03, .035, 0], [0, .02, -.04], [.01, .015, .012]).T * q, np.tile(UP, (3, 1)), .055 * q, 7, pick(g, ["#8FBBA0", "#A9C98A", "#C99AA8"], 3), .7, .9, sway=0)
        return .07 * q
    if kind == "pansy":
        clump(a, c + UP * .02 * q, A3(.12, .12, .05) * q, 16, (.05 * q, .07 * q), GREEN, None, 0)
        n = 9
        P = c + np.stack([np.cos(np.arange(n) * 2.4), np.sin(np.arange(n) * 2.4), 0 * np.arange(n)], 1) * (.10 * np.sqrt(np.arange(n) / n))[:, None] * q + UP * .075 * q
        leaves(a, P, (0, -.5, 1), .066 * q, pick(g, [["#8E5FC0", "#F2C445"], ["#C24A78", "#F6F0DC"], ["#7B6FD0", "#A9BEEC"]][seed % 3], n), 1, 0, .6, "five", .012, .1, face=.25)
        return .09 * q
    if kind == "ball":                                                        # 修圆的小树
        limb(a, [c - UP * .02, c + UP * .16 * q], .010 * q, .008 * q, "#8E7A64", 4)
        clump(a, c + UP * .24 * q, .105 * q, 36, (.052 * q, .070 * q), ["#5A9238", "#72AA42", "#86BA46"], "#3F7431", -.8, .2)
        return .34 * q
    if kind == "trail":                                                       # 垂下来的
        n = 22
        t = g.uniform(0, TAU, n)
        k = g.uniform(0, 1, n)
        P = c + np.stack([np.cos(t), np.sin(t), 0 * t], 1) * (r * (.5 + .75 * k))[:, None] + UP * (.05 - .20 * np.maximum(k - .35, 0) * 1.5)[:, None] * q
        leaves(a, P, np.stack([np.cos(t), np.sin(t), .8 + 0 * t], 1), .060 * q, pick(g, ["#86B455", "#9CC765", "#6FA24A"], n), .75, .5, sway=.015)
        leaves(a, P[::4] + UP * .015, UP, .048 * q, pick(g, ["#A9BEEC", "#F2A9B5"], len(P[::4])), 1, 0, .6, "five", .015, .1)
        return .08 * q
    if kind == "bonsai":                                                      # 小盆景
        limb(a, bend(c - UP * .02, c + A3(.05, 0, .17) * q, 3, 0, .10, g), .018 * q, .008 * q, "#7E6050", 5)
        for d, e in (((.06, 0, .20), .085), ((-.055, .01, .13), .065), ((.10, -.02, .11), .055)):
            p = c + A3(*d) * q
            orb(a, p, A3(e, e, e * .42) * q, "#3F7431", 7, 3, .08, low=-.6)
            D = ball_dirs(g, 9, .05, .8)
            spray(a, p + D * A3(e, e, e * .45) * q * .9, 9, ["#5F9848", "#76AB50"], .045 * q, .016 * q, 4, .005, D + UP)
        return .25 * q
    n = 13                                                                    # tall：长叶的
    t = np.arange(n) * 2.4
    d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
    grass(a, c + d * .015 * q, g.uniform(.20, .34, n) * q, .034 * q, pick(g, ["#79AB54", "#8BBB5C", "#68994C"], n), .8, .04, d, droop=.35)
    return .3 * q


GLAZES = ("#B96F4E", "#C98F62", "#6F93A0", "#D9CDB4", "#8E9A94", "#A8563F", "#7E9C78", "#4F6F86")


@item(solid=1, name="PotShelf")
def PotShelf(a, s):
    """三级花架，十三盆，盆和花都不一样。"""
    r = a.rng
    W = .72
    steps = ((-.30, .20), (-.02, .46), (.26, .72))
    for i, (y, z) in enumerate(steps):
        for k in range(2):
            T.beam(a, (-W, y - .062 + k * .124, z - .012), (W, y - .062 + k * .124, z - .012), .115, .024, "wood", ("#A98A64", "#9A7C5A", "#B39670")[(i + k) % 3], segs=2, warp=.002)
    for x in (-W + .10, W - .10):
        T.beam(a, (x, -.42, -.02), (x, .36, .70), .035, .055, "wood", "#80674C")
        T.beam(a, (x, .33, -.02), (x, .33, .70), .045, .045, "wood", "#80674C", up=(0, 1, 0))
        T.beam(a, (x, -.36, .165), (x, .34, .165), .030, .045, "wood", "#80674C")
        T.beam(a, (x, -.08, .425), (x, .34, .425), .030, .045, "wood", "#80674C")
    lay = ((("pansy", -.54, .085, .12), ("succ", -.26, .065, .07), ("trail", .02, .085, .13), ("gera", .30, .080, .13), ("pansy", .57, .085, .12)), (("fern", -.52, .085, .13), ("gera", -.18, .090, .14), ("spike", .16, .080, .15), ("gera", .50, .090, .14)), (("ball", -.52, .095, .15), ("tall", -.16, .090, .15), ("bonsai", .20, .110, .07), ("fern", .54, .085, .13)))
    n = 0
    for (y, z), row in zip(steps, lay):
        for kind, x, q, h in row:
            top = potted(a, x + r.normal(0, .01), y + r.normal(0, .012), z, q, h, kind, GLAZES[(n * 3) % 8], n)
            snow_dome(s, (x, y, z + h + (.02 if kind in ("spike", "tall", "fern") else top * .45)), (q * 1.15, q * 1.15, max(.02, top * .45)), .045, 1.2, 7, seed=n)
            n += 1
    potted(a, .92, -.16, 0, .13, .20, "tall", "#6F93A0", 3)
    a.col(-.76, .76, -.40, .38, .75)
    a.col(.80, 1.04, -.28, -.04, .3)
    for i, (y, z) in enumerate(steps):
        snow_strip(s, [(x, y - .07, z) for x in np.linspace(-W, W, 9)], .055, .050, .02, .02, seed=i)


@item(solid=1, name="PotRow")
def PotRow(a, s):
    """墙根一溜盆：陶盆、旧铁皮罐、泡沫箱里种的葱，边上搁着喷壶。"""
    r = a.rng
    x = -1.02
    for i, (kind, q, h, col) in enumerate((("tall", .13, .22, "#B96F4E"), ("gera", .115, .18, "#D9CDB4"), ("ball", .14, .22, "#4F6F86"), ("pansy", .12, .13, "#C98F62"))):
        x += q
        top = potted(a, x, r.normal(0, .03), 0, q, h, kind, col, i + 1)
        snow_dome(s, (x, 0, h + top * .42), (q * 1.2, q * 1.2, max(.03, top * .42)), .055, 1.2, 8, seed=i)
        x += q + .045
    with a.at((.36, .02, 0), yaw=-.05):                                            # 泡沫箱种葱
        for x0, x1, y0, y1 in ((-.30, .30, -.17, -.135), (-.30, .30, .135, .17), (-.30, -.265, -.135, .135), (.265, .30, -.135, .135)):
            a.put(T.cbox(r, x0, x1, y0, y1, 0, .20, .008, .001, .3), "paint", "#F1F0EA", .01, occ=.6)
        a.pic("foam", [(-.22, -.1715, .035), (.22, -.1715, .035), (.22, -.1715, .175), (-.22, -.1715, .175)])
        a.put(T.quad((-.27, -.14, .165), (.27, -.14, .165), (.27, .14, .165), (-.27, .14, .165)).box_uv(r), "rock", "#5A4433", 0, occ=.5)
        for i in range(13):
            p = A3(-.23 + (i % 7) * .077 + r.normal(0, .01), (-.06, .06)[i // 7] + r.normal(0, .01), .16)
            grass(a, np.tile(p, (3, 1)), r.uniform(.20, .32, 3), .020, pick(r, ["#4E8E58", "#5E9E60", "#6FAE66"], 3), .35, .04, segs=((0, 1.0), (.5, 1.0), (1.0, 0)))
    a.turn([(.075, 0), (.075, .16), (.070, .165), (.066, .150)], .80, -.02, 0, "#9FAAA6", "metal", n=9)
    clump(a, (.80, -.02, .22), (.12, .12, .09), 26, (.05, .075), ["#86B455", "#A3C660"], "#4F7F38", 0)
    leaves(a, A3(.80, -.02, .23) + ball_dirs(r, 8, .1, .6) * A3(.12, .12, .10), UP, .055, pick(r, ["#F2C445", "#F6E08A"], 8), 1, 0, .6, "five", .015, .1)
    with a.at((1.06, -.16, 0), yaw=2.6):                                            # 喷壶
        a.turn([(.085, 0), (.092, .02), (.080, .16), (.060, .185), (.054, .18)], 0, 0, 0, "#5E9AA8", "paint", n=10)
        a.tube([(.075, 0, .05), (.16, 0, .13), (.225, 0, .215)], [.016, .012, .010], "#5E9AA8", "paint", n=5)
        a.turn([(.010, 0), (.032, .030), (.028, .034)], .222, 0, .205, "#8FBAC0", "paint", n=7, rot=(0, .9, 0))
        a.tube([(-.07, 0, .06), (-.15, 0, .11), (-.13, 0, .20), (-.04, 0, .20), (.03, 0, .185)], .009, "#4C8390", "paint", n=4)
    for x, y in ((-.80, -.16), (-.2, -.15), (.70, -.14)):
        tuft(a, x, y, 0, .06, 6)
    a.col(-1.03, .92, -.17, .17, .32)
    snow_strip(s, [(x, .02, .20) for x in np.linspace(.08, .64, 6)], .14, .05, .02, .02, seed=9)


@item(2.4, 1.7, solid=0, name="TrellisGoya")
def TrellisGoya(a, s):
    """竹架凉棚：四根竹柱、横竹成格，苦瓜藤爬满棚顶和一侧，垂着青绿的苦瓜，开小黄花。底下能走人。"""
    r = a.rng
    hx, hy, H = 1.10, .75, 2.10
    cs = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    for x, y in cs:
        bamboo(a, (x, y, -.2), (x * .98, y * .98, H + .06), .036, "#A9A25C", .46, 6)
        a.col(x - .05, x + .05, y - .05, y + .05, H)
    for y in (-hy, hy):
        bamboo(a, (-hx - .22, y, H), (hx + .22, y, H), .027, "#B9A764", .62, 5)
    for i, x in enumerate(np.linspace(-hx - .06, hx + .06, 6)):
        bamboo(a, (x, -hy - .18, H + .045), (x, hy + .18, H + .045), .018, BAMB[i % 5], 1.1, 4)
    for y in np.linspace(-.5, .5, 3):
        bamboo(a, (-hx - .16, y, H + .075), (hx + .16, y, H + .075), .014, "#AFA062", 9, 4, caps=False)
    for z in (.62, 1.30):
        bamboo(a, (-hx, -hy, z), (-hx, hy, z), .016, "#B9A764", .62, 4)
    for x, y in cs:
        knot(a, (x, y, H), .046, (0, 0, 1), "#4A3A2C", 1, w=.013, tail=0)
    stems = [bend((-hx + .06, y, 0), (-hx + .02, y * .9, H), 5, 0, .03, r) for y in (-.55, -.10, .40)]
    for S_ in stems:
        limb(a, S_, .013, .008, "#7E9A52", 4)
        e = A3(r.uniform(.2, .9), S_[-1][1] + r.normal(0, .2), H + .10)
        limb(a, bend(S_[-1], e, 4, 0, .04, r), .009, .004, "#7E9A52", 3)
    pal = ["#6BA840", "#7DB84C", "#5A9638", "#93C858"]
    nu, nv = 11, 7
    C = np.array([(-hx - .16 + (i + .5 + .5 * (j % 2) - .25) * 2.52 / nu + r.normal(0, .04), -hy - .12 + (j + .5) * 1.74 / nv + r.normal(0, .04), H + .11 + r.normal(0, .03)) for i in range(nu) for j in range(nv)])
    keep = r.random(len(C)) < 1.02 - .42 * smooth(.2, 1.1, C[:, 0])
    C = C[keep]
    whorls(a, C, UP + r.normal(0, .18, (len(C), 3)), .180, 5, pick(r, pal, len(C)), .82, .28, sway=.025, occ=.15)
    n = 38
    C = np.stack([np.full(n, -hx - .02) + r.normal(0, .03, n), r.uniform(-.80, .72, n), .25 + 1.85 * r.uniform(0, 1, n) ** .8], 1)
    whorls(a, C, np.stack([-np.ones(n), r.normal(0, .3, n), .35 + 0 * C[:, 0]], 1), .145, 4, pick(r, pal, n) * (.72 + .13 * C[:, 2])[:, None], .82, .4, sway=.02, occ=.25)
    for i in range(9):                                                        # 苦瓜
        p = A3(r.uniform(-.95, .85), r.uniform(-.65, .60), H - .02)
        L = r.uniform(.17, .25)
        q = K.lathe([(.004, -L), (.030, -L * .66), (.031, -L * .30), (.008, 0)], 6, r, .14).move(*(p - UP * .08))
        a.paint(q, lin(("#7FB04A", "#94C158", "#6CA040")[i % 3]) * np.tile([.82, 1.14], 12)[:, None], smooth=True, sway=.03, occ=.2)
        a.paint(K.tube([p, p - UP * .09], .004, 3, caps=False), lin("#7E9A52")[0], sway=.02)
    n = 18
    P = np.stack([r.uniform(-1.15, 1.0, n), r.uniform(-.85, .75, n), H + .19 + r.uniform(0, .04, n)], 1)
    leaves(a, P, UP + r.normal(0, .3, (n, 3)), .085, pick(r, ["#F2C93E", "#F6DA6A"], n), 1, 0, .6, "five", .025, .1)
    leaves(a, np.stack([np.full(8, -hx - .12), r.uniform(-.7, .6, 8), r.uniform(.6, 1.9, 8)], 1), (-1, 0, .4), .08, pick(r, ["#F2C93E"], 8), 1, 0, .6, "five", .02, .1)
    for x, y in cs[::2]:
        tuft(a, x, y - .05, 0, .10, 8)
    potted(a, -hx - .20, -.42, 0, .14, .20, "none", "#B96F4E")
    for i, (x, y, q) in enumerate(((-.62, -.30, .62), (.50, -.32, .60), (-.55, .42, .58), (.55, .40, .60))):
        snow_pad(s, oval(x, y, q, .44, 12), H + .12, .10, .03, .06, step=0, inner=(.6,), seed=i, lump=.3)


def dandelion(a, x, y, h, clock=False):
    a.paint(K.tube([(x, y, 0), (x + .01, y, h * .5), (x + .004, y - .01, h)], .0035, 3, caps=False), lin("#8FAE5A")[0], sway=np.repeat([0, .01, .03], 3))
    if clock:
        orb(a, (x + .004, y - .01, h + .014), .021, "#F2F0E6", 7, 4, .05, shade=.2, sway=.03, occ=.1)
    else:
        blossoms(a, A3([x + .004], [y - .01], [h]).T, UP + A3(0, -.25, 0), .030, lin("#F4C430"), "#E8A020", 7, .25, .03, .1, .36)


@item(solid=0, name="WeedTuftA")
def WeedTuftA(a, s):
    """蒲公英带几茎草：墙根、路缝用。"""
    r = a.rng
    n = 8
    t = np.arange(n) * TAU / n + r.normal(0, .1, n)
    d = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
    grass(a, d * .01, np.full(n, .13), .036, pick(r, ["#6FA63A", "#86B848", "#5C8F33"], n), 1.5, .01, d, segs=((0, .4), (.45, .9), (.72, 1.0), (1, 0)), droop=.55)
    tuft(a, .02, .03, 0, .06, 9, (.08, .20), .013)
    dandelion(a, -.03, -.02, .15)
    dandelion(a, .05, -.04, .11)
    dandelion(a, .02, .05, .19, True)


@item(solid=0, name="WeedTuftB")
def WeedTuftB(a, s):
    """三叶草和小紫花，贴地一片。"""
    r = a.rng
    n = 15
    q, t = .15 * np.sqrt(r.random(n)), r.uniform(0, TAU, n)
    C = np.stack([q * np.cos(t), q * .8 * np.sin(t), r.uniform(.03, .075, n)], 1)
    whorls(a, C, np.tile(UP, (n, 1)) + r.normal(0, .15, (n, 3)), .036, 3, pick(r, ["#6FA63A", "#86B848", "#5C8F33", "#7BB24A"], n), .95, .05, sway=.008)
    tuft(a, 0, .02, 0, .12, 9, (.06, .15), .012)
    k = 7
    q, t = .14 * np.sqrt(r.random(k)), r.uniform(0, TAU, k)
    C = np.stack([q * np.cos(t), q * .8 * np.sin(t), r.uniform(.085, .12, k)], 1)
    grass(a, C * A3(1, 1, 0), C[:, 2], .005, np.repeat(lin("#7E9A52"), k, 0), 0, .015, segs=((0, 1.0), (1.0, 0)))
    leaves(a, C, UP + A3(0, -.4, 0), .030, pick(r, ["#A88BC8", "#C7A9DC", "#F3EAF6"], k), 1, 0, .6, "five", .015, .1)


@item(solid=0, name="WeedTuftC")
def WeedTuftC(a, s):
    """狗尾草和一年蓬，高一点的一丛。"""
    r = a.rng
    tuft(a, 0, 0, 0, .06, 15, (.12, .34), .015, ("#6FA63A", "#93BC58", "#A9B85A"))
    for i in range(4):                                                        # 狗尾草穗
        t = i * 1.7 + .4
        h = r.uniform(.28, .40)
        d = A3(cos(t), sin(t), 0)
        P = np.array([d * .02, d * .05 + UP * h * .7, d * .09 + UP * h, d * .14 + UP * (h + .045), d * .185 + UP * (h + .05)])
        a.paint(K.tube(P[:3], .003, 3, caps=False), lin("#93A850")[0], sway=np.repeat([0, .02, .04], 3))
        a.paint(K.tube(P[2:], [.007, .013, .004], 4, caps=False), np.repeat(lin(["#9FB85C", "#C3CF7E", "#D9DC9A"]), 4, 0), smooth=True, sway=.05)
    daisies(a, .01, -.02, 0, .10, 6, .022, ["#FBF6E8", "#F3E6F0"], (.18, .30), petals=6)


@item(solid=0, name="LeafPile")
def LeafPile(a, s):
    """扫拢的一堆落叶，竹扫帚斜插在上面，还有一只竹簸箕。"""
    r = a.rng
    pal = ["#C8562E", "#DE8A3A", "#E2B044", "#A8502E", "#B9793A", "#D96A3C", "#8E6A3A"]
    orb(a, (0, 0, 0), (.44, .38, .26), "#9A5A2E", 10, 4, .10, low=-.1, shade=.4, occ=.4)
    n = 210
    d = ball_dirs(r, n, .02, .35)
    P = d * A3(.48, .42, .30) * r.uniform(.90, 1.05, n)[:, None]
    leaves(a, P, d * A3(.6, .6, 1), r.uniform(.09, .145, n), pick(r, pal, n) * (.72 + .36 * d[:, 2:3]), .66, .1, .45, "dia", .004, .2, face=.7)
    n = 34
    leaves(a, P[:n] * A3(1.02, 1.02, 1.03) + UP * .012, d[:n] + UP * .4, r.uniform(.12, .16, n), pick(r, pal[:3], n), 1, 0, .5, "star", .004, .1, face=.4)
    n = 34
    q, t = r.uniform(.46, .95, n), r.uniform(0, TAU, n)
    leaves(a, np.stack([q * np.cos(t), q * .85 * np.sin(t), np.full(n, .012)], 1), UP, r.uniform(.08, .13, n), pick(r, pal, n), .66, 0, sway=0, face=.2)
    broom(a, (.34, -.22, .16), (.86, -.60, 1.22), .13)
    with a.at((-.62, -.24, 0), yaw=.5):                                             # 簸箕
        G = K.sheet(lambda u, v: np.stack([(-1 + 2 * u) * (.17 - .02 * v), -.14 + .26 * v, .010 + .10 * v ** 2 + .06 * np.abs(2 * u - 1) ** 4 * (.35 + .65 * v)], 1), 6, 3)
        a.put(G, "cloth", "#C2A25E", 0, smooth=True, occ=.5)
        a.tube([(-.155, .11, .155), (0, .135, .175), (.155, .11, .155)], .011, "#9A7E48", "wood", n=4)
        leaves(a, np.stack([r.uniform(-.10, .10, 8), r.uniform(-.10, .05, 8), .035 + r.uniform(0, .02, 8)], 1), UP, .09, pick(r, pal, 8), .66, 0, sway=0)
    snow_dome(s, (0, 0, 0), (.47, .41, .29), .09, 1.25, 13, seed=5)


def broom(a, foot, head, R=.12, col=("#B99A56", "#A2843F", "#CBAE6C")):
    """竹枝大扫帚：细枝散开，两道绳扎住，竹竿把。foot 是扫帚头落点。"""
    foot, head = A3(*foot), A3(*head)
    d = unit(head - foot)
    L = float(np.linalg.norm(head - foot))
    h = min(.46, L * .42)
    bamboo(a, foot + d * h * .82, head, .013, "#B9A764", .22, 5)
    n = 44
    M_ = K.frame(d)
    t = a.rng.uniform(0, TAU, n)
    e = M_[:, 1] * np.cos(t)[:, None] + M_[:, 2] * np.sin(t)[:, None] * .62
    q = np.sqrt(a.rng.random(n))[:, None]
    top, mid, bot = foot + d * h * 1.02 + e * .014 * q, foot + d * h * .62 + e * .034 * q, foot + e * R * q + a.rng.normal(0, .012, (n, 3)) + d * a.rng.uniform(-.02, .05, (n, 1))
    s = unit(np.cross(d, e)) * .0085
    V = np.stack([top - s, top + s, mid - s, mid + s, bot - s * .6, bot + s * .6], 1).reshape(-1, 3)
    F = [tuple(6 * i + k for k in f) for i in range(n) for f in ((0, 1, 3, 2), (2, 3, 5, 4))]
    a.paint(K.Piece(V, F), np.repeat(pick(a.rng, col, n, .12), 6, 0) * np.tile([.8, .8, .9, .9, 1.1, 1.1], n)[:, None], smooth=True, nrm=np.repeat(unit(e + UP * .3), 6, 0), occ=.3)
    for k in (.66, .84):
        c = foot + d * h * k
        a.tube([c + (M_[:, 1] * cos(w) + M_[:, 2] * sin(w) * .8) * (.034 if k < .7 else .024) for w in np.linspace(0, TAU, 8)], .006, "#A84A34", "wood", n=3, caps=False)


# ============================================================================ 三、院里的东西
def stoneprof(a, prof, n, c=(0, 0, 0), ph=0.0, col="#BDB8AC", sq=1.0, cap=True, j=.04, mossk=0.0, rough=.006, k=None):
    """石灯笼一类的棱柱件：n 边形逐层，顶上可长苔。"""
    p = K.lathe(prof, n, a.rng, rough).turn(0, 0, ph)
    p.V[:, 1] *= sq
    if cap:
        p.F.append(tuple((len(prof) - 1) * n + i for i in range(n)))
    p.move(*c)
    p.uv = None
    base = lin(col) * a.rng.normal(1, j)
    if mossk:
        sl = np.gradient(np.array([q[0] for q in prof]))
        up = np.repeat(np.clip(-sl / max(1e-6, np.abs(sl).max()), 0, 1), n)
        m = (up * np.clip(mossk + 1.6 * noise(p.V[:, 0] * 4 + 2, p.V[:, 1] * 4 + 5, 7), 0, 1))[:, None]
        base = base * (1 - m) + lin("#86A04C") * m
    a.put(p, "stone", WHITE, 0, k=np.broadcast_to(base, (len(p.V), 3)) / 1.0 * (np.repeat(k, n)[:, None] if k is not None else 1), occ=.7)
    return p


@item(solid=1, name="StoneLantern")
def StoneLantern(a, s):
    """雪见灯笼：四条外撇的弯腿、六角中台、开窗的火袋、大伞盖、宝珠顶。"""
    r = a.rng
    for k in range(4):
        t = pi / 4 + k * pi / 2
        d = A3(cos(t), sin(t), 0)
        sd = A3(-sin(t), cos(t), 0)
        G = []
        for q, z, w, h in ((.40, -.05, .080, .070), (.40, .08, .075, .070), (.36, .24, .070, .072), (.26, .37, .080, .080), (.13, .42, .10, .080)):
            c = d * q + UP * z
            G.append([c + sd * w - d * h, c + sd * w + d * h, c - sd * w + d * h, c - sd * w - d * h])
        p = PG.loft(np.array(G), caps=True)
        p.uv = None
        a.put(p, "stone", "#B5B0A3", .05, occ=.6)
    stoneprof(a, [(.23, .40), (.30, .43), (.335, .47), (.335, .525), (.27, .545)], 6, col="#BEB9AD", mossk=.5)
    for k in range(6):                                                        # 火袋六面：石框夹着一块亮窗
        with a.at((0, 0, 0), yaw=k * pi / 3 + pi / 6):
            y = -.185
            w = .107
            a.b(-w, -w + .034, y - .012, y + .03, .545, .745, "#BDB8AC", "stone", skip="tb")
            a.b(w - .034, w, y - .012, y + .03, .545, .745, "#BDB8AC", "stone", skip="tb")
            a.b(-w, w, y - .012, y + .03, .705, .745, "#BDB8AC", "stone", skip="t")
            a.b(-w, w, y - .012, y + .03, .545, .575, "#BDB8AC", "stone", skip="b")
            a.put(T.quad((-w + .03, y + .012, .57), (w - .03, y + .012, .57), (w - .03, y + .012, .71), (-w + .03, y + .012, .71)), "lamp", WHITE, 0, occ=.1)
            if k % 2:
                a.b(-.008, .008, y - .004, y + .014, .57, .71, "#B5B0A3", "stone", skip="tbk")
                a.b(-w + .03, w - .03, y - .004, y + .014, .632, .646, "#B5B0A3", "stone", skip="lrk")
    stoneprof(a, [(.22, .742), (.50, .755), (.53, .790), (.40, .845), (.24, .905), (.10, .945)], 6, col="#B9B4A7", mossk=.75, k=[.7, .85, 1.05, 1.05, 1.0, .95])
    for k in range(6):                                                        # 伞盖的六条棱、微翘的檐角
        t = k * pi / 3
        d = A3(cos(t), sin(t), 0)
        a.tube([d * .10 + UP * .945, d * .27 + UP * .902, d * .43 + UP * .842, d * .56 + UP * .812, d * .575 + UP * .835], [.016, .020, .022, .026, .016], "#BDB8AC", "stone", n=4)
    stoneprof(a, [(.085, .940), (.10, .960), (.06, .985), (.085, 1.02), (.080, 1.055), (.035, 1.085), (.004, 1.115)], 8, col="#BEB9AD", cap=False)
    rock(a, (.52, -.22, .02), (.26, .20, .14), "#A9A396", 1, .9)
    ferns(a, -.42, -.18, 0, 5, .24, pairs=5, pal=FERN)
    moss(a, [(.4 * cos(t), .4 * sin(t), 0) for t in np.arange(7) * .9], (.05, .10), "#86A04C", h=.3)
    a.mark("lantern", (0, 0, .64))
    a.col(-.42, .42, -.42, .42, 1.0)
    snow_pad(s, oval(0, 0, .53, .53, 12, .26), 0, .125, .035, .045, lambda x, y: .955 - .335 * np.hypot(x, y), step=0, inner=(.55,), seed=1)
    snow_dome(s, (0, 0, 1.04), (.09, .09, .075), .055, 1.2, 8, seed=2)
    snow_strip(s, [(.325 * cos(t), .325 * sin(t), .52) for t in np.linspace(-2.6, -.5, 7)], .022, .035, .01, .015, seed=3)


@item(solid=1, name="Tsukubai")
def Tsukubai(a, s):
    """蹲踞：天然石挖的水钵，竹筧淌水，竹勺搁在上面；前面一块踏石，周围碎石和蕨。"""
    r = a.rng
    n = 12
    t = np.arange(n) * TAU / n
    wob = 1 + .07 * np.sin(2 * t + .6) + .05 * np.sin(3 * t + 2)
    G = [np.stack([q * wob * np.cos(t), q * .88 * wob * np.sin(t), np.full(n, z) + dz * np.sin(t * 2 + 1)], 1) for q, z, dz in ((.27, -.08, 0), (.33, .08, 0), (.335, .28, .01), (.30, .42, .012), (.265, .465, .010))]
    p = skin(np.array(G))
    p.uv = None
    N = p.V[:, 2] / .46
    m = np.clip(1.6 * noise(p.V[:, 0] * 3 + 1, p.V[:, 1] * 3, 5) + .35, 0, 1) * np.clip(1.1 - N * .5, 0, 1)
    a.paint(p, lin("#ADA798") * (1 - .7 * m[:, None]) + lin("#7F9444") * .7 * m[:, None], "rock", smooth=True)
    in_ = np.stack([.175 * np.cos(t), .165 * np.sin(t), np.full(n, .468)], 1)
    a.paint(skin(np.array([G[-1], in_])), lin("#BFB9AB"), "rock", smooth=True)
    a.paint(skin(np.array([in_, in_ * A3(.93, .93, 1) - UP * .05])), lin("#6F6A60"), "rock", smooth=True)
    w = in_ * A3(.945, .945, 1) - UP * .035
    a.put(K.Piece(w, [tuple(range(n))]).box_uv(r), "paint", "#6FA3AE", 0, occ=.2)
    for q, x, y in ((.055, .03, .04), (.10, .03, .04)):                       # 水纹
        c = A3(x, y, .4355)
        o = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
        a.put(skin(np.array([c + o * (q + .006), c + o * q])), "paint", "#CFE6E6", 0, occ=.1)
    bamboo(a, (.30, .34, -.1), (.30, .34, .74), .030, "#8FA050", .30, 7)               # 竹筧
    bamboo(a, (.36, .40, .69), (.045, .06, .585), .022, "#A5B05C", .24, 7)
    a.put(T.disc((0, 0, 0), .017, 7).turn(K.rot(0, 0, 0)).turn(0, 0, 0).turn(K.frame((-.68, -.72, -.2)) @ K.rot(0, 0, pi / 2)).move(.0435, .0585, .5845), "paint", "#4A4630", 0)
    knot(a, (.30, .34, .655), .034, (0, 0, 1), "#3F3228", 2, w=.007, tail=.06)
    a.paint(K.tube([(.040, .055, .578), (.030, .045, .54), (.028, .042, .437)], [.007, .006, .008], 4, caps=False), lin("#D6ECEC"), sway=0, occ=.1)
    with a.at((-.04, -.05, .487), yaw=-.35):                                       # 竹勺
        a.tube([(-.30, 0, .010), (.12, 0, .016)], .009, "#C2AE66", "wood", n=5)
        a.turn([(.036, -.030), (.040, .034), (.034, .034), (.031, -.018)], .155, 0, 0, "#B7A35E", "wood", n=8)
        a.tube([(-.34, -.06, .0), (-.30, .10, .0)], .008, "#A8934F", "wood", n=4)
        a.tube([(.05, -.10, .0), (.06, .10, .0)], .008, "#A8934F", "wood", n=4)
    boulder(a, (0, -.66, .0), (.52, .34, .18), "#B5AF9F", .3, .1, n=2)                  # 前石
    boulder(a, (-.50, -.10, .08), (.34, .32, .32), "#A9A396", .8, n=2)
    boulder(a, (.56, -.14, .06), (.32, .36, .26), "#B9AE98", .7, n=2)
    boulder(a, (-.36, .38, .14), (.40, .32, .46), "#9FA097", .8, n=2)
    for i in range(18):                                                       # 中间一洼小石子
        q, e = .43 * math.sqrt(r.random()), r.uniform(0, TAU)
        c = A3(q * cos(e), -.36 + .13 * math.sqrt(r.random()) * sin(e * 3), .012)
        k = r.uniform(.028, .050)
        orb(a, c, (k * 1.2, k, k * .55), ("#D9D3C6", "#B9B4A8", "#CBC2AE", "#A3A096")[i % 4], 5, 3, .08, "rock", low=0)
    ferns(a, .42, .22, 0, 6, .36, pairs=6, pal=FERN)
    ferns(a, -.62, .18, 0, 5, .30, pairs=6, pal=FERN)
    moss(a, [(.62 * cos(e), .52 * sin(e), .0) for e in np.linspace(-.5, 3.6, 9)], (.06, .12), "#86A04C", h=.3)
    a.mark("water", (.03, .04, .44))
    a.col(-.36, .36, -.34, .40, .48)
    snow_strip(s, [(.225 * cos(e), .205 * sin(e), .462) for e in np.linspace(.9, 5.3, 12)], .045, .060, .02, .02, seed=1)
    snow_dome(s, (-.50, -.10, .08), (.17, .16, .16), .08, 1.1, 9, seed=2, ragged=.08)
    snow_dome(s, (.56, -.14, .06), (.16, .18, .13), .08, 1.1, 9, seed=3, ragged=.08)
    snow_dome(s, (-.36, .38, .14), (.20, .16, .23), .09, 1.0, 9, seed=4, ragged=.08)
    snow_dome(s, (.30, .34, .74), (.035, .035, .02), .045, 1.3, 6, seed=5)


def flat_stone(a, x, y, rx, ry, h, col, rng, k=11, mossy=.4):
    """贴地的踏石：不规则的扁石，边缘圆一圈，露出地面 h。"""
    t = np.arange(k) * TAU / k + rng.uniform(0, 1)
    q = 1 + rng.normal(0, .07, k) + .06 * np.sin(2 * t + rng.uniform(0, 6))
    O = np.stack([rx * q * np.cos(t), ry * q * np.sin(t)], 1)
    G = [np.column_stack([O * s_ + [x, y], np.full(k, z)]) for s_, z in ((1.04, -.10), (1.0, h * .45), (.93, h * .92), (.80, h))]
    p = skin(np.array(G), cap1=True)
    p.uv = None
    m = np.clip(.15 + mossy * 1.5 * noise(p.V[:, 0] * 4 + 3, p.V[:, 1] * 4, 13) + np.repeat([.6, .3, 0, 0], k), 0, .8)[:, None]
    a.paint(p, lin(col) * rng.normal(1, .05) * (1 - m) + lin("#7F9A48") * m, "rock", smooth=True)


@item(2.0, .70, solid=0, name="SteppingStones")
def SteppingStones(a, s):
    """汀步：六块踏石左右错着走，缝边长苔和小草。沿 X 2 米一段，前后可接。"""
    r = a.rng
    f = np.random.default_rng(4)
    for i in range(6):
        x = -1 + (i + .5) / 3
        flat_stone(a, x, (.13, -.13)[i % 2] + f.normal(0, .015), f.uniform(.150, .168), f.uniform(.135, .165), .040, ("#B9B2A2", "#A9A498", "#C2B9A6", "#9FA097")[i % 4], f)
    moss(a, [(x, y, 0) for x, y in zip(r.uniform(-.98, .98, 16), r.uniform(-.32, .32, 16))], (.03, .07), "#86A04C", h=.22)
    for x, y in ((-.86, -.12), (-.30, .14), (.02, -.31), (.36, .10), (.88, .14)):
        tuft(a, x, y, 0, .05, 6, (.04, .11))
    daisies(a, .52, .06, 0, .07, 5, .016, ["#F6F0DE"], (.03, .06))


@item(2.0, 1.0, solid=0, name="PavingSlab")
def PavingSlab(a, s):
    """石板小径：大小不一的方整石板，边角有崩口，缝里长苔。"""
    r = a.rng
    f = np.random.default_rng(21)
    G = K.sheet(lambda u, v: np.stack([-1 + 2 * u, -.49 + .98 * v, .012 + 0 * u], 1), 6, 3)
    a.put(G, "rock", "#7E8A52", 0, k=1 + .22 * noise(G.V[:, 0] * 5, G.V[:, 1] * 5, 3), occ=.3)
    for cx, cy, w, h in K.courses(f, 2.0, 1.0, (.52, .34), .24):
        w, h = w - .024, h - .024
        c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        Q = []
        for i in range(4):
            p, q, n_ = np.array(c[i]), np.array(c[i - 1]), np.array(c[(i + 1) % 4])
            e = f.uniform(.03, .10)
            Q += [p + (q - p) * e, p + (n_ - p) * e * f.uniform(.6, 1.4)]
        z = .036 + f.normal(0, .003)
        shard(a, [(-1 + cx + q[0], -.5 + cy + q[1], 0) for q in Q], UP, z, ("#C2BDB0", "#B5B0A4", "#CFC9BA", "#ABA79C", "#BDB49F")[int(f.integers(5))], "stone", .012, .05, occ=.6)
    q = r.uniform(-.96, .96, 14)
    moss(a, [(x, y, .012) for x, y in zip(q, r.choice([-.49, .49, -.16, .17], 14) + r.normal(0, .02, 14))], (.03, .055), "#8CA652", h=.35)
    for x, y in ((-.70, -.50), (.15, .50), (.80, -.50), (-.25, .49)):
        tuft(a, x, y, 0, .05, 6, (.04, .12))
    daisies(a, -.45, -.52, 0, .07, 5, .016, ["#F6F0DE", "#F2C445"], (.03, .07))


def drape(a, x, w, z, L, cell=None, col=WHITE, y=0.0, sway=.10, back=.0, folds=3.0, amp=.030, nu=9, nv=4, rect=(0, 0, 1, 1), dy=0.02):
    """搭在竿上的布：前后两幅，褶子越往下越开，下沿随风。"""
    f = a.rng.uniform(0, 6)
    for side, LL in ((-1, L), (1, L * back)):
        if LL <= 0:
            continue

        def fn(u, v):
            return np.stack([x + (u - .5) * w * (1 + .03 * v), y + side * (dy * np.minimum(1, v * 8) + .012 * v) + amp * v ** .7 * np.sin(u * folds * TAU + f) + .02 * v * np.sin(u * 3 + f), z + .012 - LL * v + .012 * v * np.sin(u * folds * TAU + f + 1)], 1)
        p = K.sheet(fn, nu, nv, w, LL, flip=side < 0)
        u, v = p.V[:, 0], (z + .012 - p.V[:, 2]) / LL
        shade = 1 + .16 * np.cos((p.V[:, 0] - x) / w * folds * TAU + pi * folds + f) * np.clip(v, 0, 1) ** .6 * -side
        sw = sway * np.clip(v, 0, 1) ** 1.3
        if cell:
            q = p.uv / [w, LL]
            q[:, 1] = 1 - q[:, 1]
            p.uv = np.array(pr_uv(cell, q * [rect[2] - rect[0], rect[3] - rect[1]] + [rect[0], rect[1]]))
        a.put(p, "print" if cell else "cloth", col, 0, smooth=True, k=shade, sway=sw, occ=.3)


def peg(a, x, z, y=0.0, col="#E0A94A"):
    a.b(x - .007, x + .007, y - .020, y + .020, z - .035, z + .030, col, "paint")


def tee(a, x, z, w, L, col, y=0.0, sway=.08, sleeve=.20, trim=None, long=False):
    """挂在竿上的上衣：两层布鼓起来一点，袖子垂着。"""
    f = a.rng.uniform(0, 6)
    P = [(-.5, .0), (-.17, .02), (0, .055), (.17, .02), (.5, .0)]
    rows = []
    for v in np.linspace(0, 1, 5):
        xs = np.array([q[0] for q in P]) * (1.0 if v == 0 else .92 + .10 * v)
        zs = np.array([q[1] for q in P]) * (1 - min(1, v * 3))
        rows.append(np.stack([x + xs * w, np.full(5, y) + .016 * np.sin(xs * 9 + f) * v, z - zs - L * v], 1))
    G = np.array(rows)
    for side in SIDES:
        H = G + A3(0, side, 0) * (.022 * np.sin(np.linspace(0, pi, 5)) + .006)[None, :, None]
        p = skin(H, wrap=False, flip=side > 0)
        v = np.repeat(np.linspace(0, 1, 5), 5)
        a.put(p, "cloth", col, 0, smooth=True, k=1 + .08 * np.sin(p.V[:, 0] * 40 + f), sway=sway * v, occ=.3)
    for e in SIDES:
        ls = (.42 if long else sleeve)
        c0, c1 = A3(x + e * w * .49, y, z - .055), A3(x + e * (w * .5 + ls * (.35 if long else .55)), y + .01, z - .06 - ls * .95)
        p = K.tube([c0, (c0 + c1) / 2 + A3(e * .02, 0, .0), c1], [.062, .058, .054], 6, caps=False)
        p.V[:, 1] = y + (p.V[:, 1] - y) * .45
        a.put(p, "cloth", trim or col, 0, smooth=True, sway=np.repeat([.02, .05, .08], 6), occ=.3)


@item(2.9, .9, name="LaundryPole")
def LaundryPole(a, s):
    """晾衣架：两根水泥墩铁架，两道竹竿，晾着印花床单、被面、衣服、毛巾和袜子。"""
    r = a.rng
    for q in SIDES:
        x = q * 1.30
        a.put(K.lathe([(.17, -.05), (.18, .05), (.155, .13), (.05, .145)], 10, r, .015).move(x, 0, 0), "stone", "#BDB9AF", .04, smooth=True)
        a.tube([(x, 0, .1), (x, 0, 1.92)], .021, "#9FB0AE", "metal", n=6)
        for z, w in ((1.52, .30), (1.86, .34)):
            a.tube([(x, -w, z + .035), (x, -w + .012, z), (x, w - .012, z), (x, w, z + .035)], .013, "#9FB0AE", "metal", n=5)
        a.tube([(x, -.20, 1.525), (x, 0, 1.72), (x, .20, 1.525)], .009, "#9FB0AE", "metal", n=4)
    for y, z in ((-.24, 1.885), (.24, 1.545)):
        bamboo(a, (-1.45, y, z), (1.45, y, z), .017, "#BFAE66", .36, 5)
    drape(a, -.52, 1.36, 1.90, 1.18, "sheet", y=-.24, sway=.20, back=.55, folds=3.5, nu=16, nv=5)
    for x in (-1.10, -.52, .08):
        peg(a, x, 1.90, -.24, ("#E0A94A", "#D9785C", "#5F96B4")[int((x + 1.1) * 2) % 3])
    tee(a, .56, 1.880, .42, .56, "#D9785C", -.24)
    tee(a, 1.02, 1.880, .34, .46, "#8FB0A0", -.24, trim="#F1EDE2")
    drape(a, -.82, .62, 1.56, .82, "quilt", y=.24, sway=.09, back=.75, folds=1.5, amp=.018, nu=7, nv=4, rect=(0, 0, 1, 1))
    drape(a, -.20, .32, 1.56, .52, "towel1", y=.24, sway=.09, back=.35, folds=1.2, amp=.015, nu=4, nv=3)
    drape(a, .18, .32, 1.56, .46, "towel2", y=.24, sway=.09, back=.35, folds=1.2, amp=.015, nu=4, nv=3)
    a.tube([(.70, .24, 1.53), (.70, .24, 1.47)], .006, "#5F96B4", "paint", n=4)            # 八爪衣架上的袜子手绢
    a.tube([(.70 + .15 * cos(t), .24 + .11 * sin(t), 1.45) for t in np.linspace(0, TAU, 9)], .007, "#5F96B4", "paint", n=4, caps=False)
    for t in (0, pi / 2):
        a.bar((.70 - .15 * cos(t), .24 - .11 * sin(t), 1.45), (.70 + .15 * cos(t), .24 + .11 * sin(t), 1.45), .008, col="#5F96B4", mat="paint")
    for i in range(7):
        t = i * TAU / 7
        x, y = .70 + .15 * cos(t), .24 + .11 * sin(t)
        c = ("#F1EDE2", "#5B7FA6", "#D9785C", "#F1EDE2", "#8FA889", "#E8C46C", "#5B7FA6")[i]
        if i % 3 == 2:
            drape(a, x, .15, 1.44, .18, None, c, y, .06, 0, 1, .008, 2, 2)
        else:                                                                 # 袜子
            P = np.array([(-.022, 0), (.022, 0), (.022, -.13), (.060, -.155), (.055, -.185), (-.010, -.180), (-.024, -.14)])
            a.put(K.Piece([(x + q[0], y, 1.44 + q[1]) for q in P], [tuple(range(7))]).box_uv(r), "cloth", c, 0, sway=.05 * -P[:, 1] / .18, occ=.2)
    tee(a, 1.10, 1.545, .40, .52, "#EFE9DA", .24, long=True)
    with a.at((.30, -.52, 0), yaw=.2):                                              # 藤编洗衣筐
        a.turn([(.15, 0), (.19, .20), (.20, .21), (.185, .21), (.16, .04)], 0, 0, 0, "#C49A62", "cloth", n=11, sq=.78)
        a.puff(-.13, .13, -.09, .09, .10, .25, "#F1EDE2", "cloth", n=2)
        a.puff(-.02, .15, -.08, .06, .16, .28, "#A9C3CC", "cloth", n=1)
    a.col(-1.42, 1.42, -.32, .32, 1.6)
    for y, z in ((-.24, 1.90), (.24, 1.56)):
        for x0, x1 in ((-1.45, -1.22), (1.22, 1.45)):
            snow_strip(s, [(x, y, z) for x in np.linspace(x0, x1, 4)], .015, .035, .01, .010, seed=int(z * 10))
    for q in SIDES:
        snow_dome(s, (q * 1.30, 0, .06), (.17, .17, .09), .06, 1.2, 9, seed=q + 3)


@item(3.0, 5.0, solid=0, name="CarPort")
def CarPort(a, s):
    """单车位车棚 3 × 5：一侧三根铝柱，弯梁挑出去，乳白波纹板透着光；柱脚有水泥墩，里头靠墙搁着旧轮胎。车头朝 -Y。"""
    r = a.rng
    AL = "#B9BEBC"
    X0, X1 = 1.32, -1.42
    xs = np.linspace(X0, X1, 8)
    zc = lambda x: 2.12 + .36 * np.sin(np.clip((X0 - np.asarray(x)) / (X0 - X1), 0, 1) * pi * .62) + .02
    for y in (-2.05, 0, 2.05):
        a.put(T.cbox(r, X0 - .14, X0 + .14, y - .14, y + .14, -.15, .06, .015, .002), "stone", "#BDB9AF", .04)
        a.B(X0 - .045, X0 + .045, y - .05, y + .05, .04, 2.12, AL, "metal", b=.010)
        P = np.array([(x, y, float(zc(x)) - .055) for x in xs])
        G = PG.along(P, (0, 0, 1), np.array([(-.030, -.045), (.030, -.045), (.030, .045), (-.030, .045)]))
        p = PG.loft(G)
        a.put(p, "metal", AL, .02, occ=.5)
        a.beam((X0 - .02, y, 1.62), (X0 - .50, y, float(zc(X0 - .50)) - .09), .04, .05, AL, "metal")
    for x in (X0 + .02, X1, -.10):
        z = float(zc(x))
        a.B(x - .03, x + .03, -2.46, 2.46, z - .06, z + .02, AL, "metal", b=.008)
    m = 32
    for i, (y0, y1) in enumerate(((-2.44, -.83), (-.83, .82), (.82, 2.44))):          # 三张波纹板，搭接处压条
        n = 11
        ys = np.linspace(y0 + .01, y1 - .01, 2 * n + 1)
        Q = np.linspace(X0 + .05, X1 - .05, 6)
        G = np.array([np.stack([np.full(2 * n + 1, x), ys, zc(x) + .034 + .016 * np.cos(np.arange(2 * n + 1) * pi)], 1) for x in Q])
        tone = (.96 + .06 * np.cos(np.arange(2 * n + 1) * pi))[None] * (1 - .10 * smooth(.6, 1, np.linspace(1, 0, 6)))[:, None]
        a.put(skin(G, wrap=False, flip=True), "poly", ("#CFE0DC", "#D6E4DE", "#C9DCDA")[i], 0, k=tone.ravel(), occ=.25)
    for y in (-.83, .82):
        P = np.array([(x, y, float(zc(x)) + .058) for x in np.linspace(X0 + .04, X1 - .04, 6)])
        a.put(PG.loft(PG.along(P, (0, 0, 1), np.array([(-.025, -.006), (.025, -.006), (.025, .008), (-.025, .008)]))), "metal", AL, .02)
    a.tube([(X0 + .09, -2.40, 2.16), (X0 + .09, 2.40, 2.13)], .038, AL, "metal", n=6)              # 檐沟与落水管
    a.tube([(X0 + .09, 2.30, 2.12), (X0 + .07, 2.12, 2.02), (X0 + .07, 2.12, .10)], .026, AL, "metal", n=6)
    for x in (-.55, .45):                                                     # 车挡
        a.put(T.cbox(r, x - .28, x + .28, 1.62, 1.76, -.02, .10, .02, .002), "stone", "#C9C5BA", .03)
    with a.at((.98, 2.12, 0)):                                                    # 两只旧轮胎叠着，上面搁水桶
        for i in range(2):
            a.turn([(.17, .0), (.27, .01), (.305, .06), (.305, .13), (.27, .18), (.17, .19), (.165, .10)], .015 * i, 0, .19 * i, "#4A4A4C", "paint", n=14)
        a.turn([(.10, 0), (.13, .22), (.138, .225), (.125, .225), (.10, .03)], 0, 0, .38, "#5F96B4", "paint", n=10)
    a.tube([(X0 - .06, 1.0 + .13 * cos(t), 1.10 + .13 * sin(t)) for t in np.linspace(0, 2 * TAU, 19)], .012, "#6FA05A", "paint", n=4)      # 柱上挂着水管
    for y in (-2.05, 0, 2.05):
        a.col(X0 - .10, X0 + .10, y - .10, y + .10, 2.1)
        tuft(a, X0 - .05, y - .17, 0, .07, 7)
    a.col(.70, 1.26, 1.86, 2.40, .6)
    a.walks.append([[(xa, -2.44, float(zc(xa)) + .06), (xa, 2.44, float(zc(xa)) + .06), (xb, 2.44, float(zc(xb)) + .06), (xb, -2.44, float(zc(xb)) + .06)] for xa, xb in zip(xs[:-1], xs[1:])])
    snow_pad(s, [(X1 - .06, -2.47), (X0 + .06, -2.47), (X0 + .06, 2.47), (X1 - .06, 2.47)], 0, .16, .05, .06, lambda x, y: zc(x) + .045, lump=.12, step=.56, inner=(.72, .40), seed=2)
    icicles(s, [(X1 - .07, y, float(zc(X1)) + .01) for y in np.linspace(-2.3, 2.3, 22) + r.normal(0, .04, 22)], (.07, .26), .014, .75, seed=1)


@item(1.85, .95, name="ShedSmall")
def ShedSmall(a, s):
    """铁皮储物间：压筋铁皮、两扇推拉门（一扇拉开一条缝），垫在水泥块上；侧面靠着竹耙，顶上压着旧花盆。"""
    r = a.rng
    W, D, H = .86, .42, 1.86
    CR, GR = "#D9D2BF", "#6E8E86"
    for x in (-.72, 0, .72):
        for y in (-.30, .30):
            a.put(T.cbox(r, x - .10, x + .10, y - .09, y + .09, -.12, .10, .012, .002), "stone", "#BDB9AF", .05)
    a.B(-W - .01, W + .01, -D - .01, D + .01, .09, .15, "#8E8A80", "metal", b=.008)
    for t, yaw, L in (((W, -D, 0), pi / 2, 2 * D), ((W, D, 0), pi, 2 * W), ((-W, D, 0), -pi / 2, 2 * D)):
        with a.at(t, yaw):
            n = int(L / .14)
            X_ = np.repeat(np.linspace(0, L, n + 1), 2)[1:-1]
            Y = np.tile([0, 0, -.020, -.020], n)[:2 * n]
            G = np.array([np.stack([X_, Y, np.full(2 * n, z)], 1) for z in (.14, .55, H)])
            tone = np.repeat([.84, 1.0, .96], 2 * n) * (1 - .10 * np.clip(noise(np.tile(X_, 3) * 3, np.repeat([0, 1, 2], 2 * n) * .9, 4), 0, 1))
            p = skin(G, wrap=False)
            tone = tone * np.tile(np.tile([.86, .86, 1.0, 1.0], n)[:2 * n], 3)
            a.put(p, "paint", CR, 0, k=tone, occ=.6)
            for x, z, w, h in ((L * .3, .22, .16, .10), (L * .8, .30, .10, .16)):         # 锈
                B = blot(r, x, z, w, h, 7, .25)
                a.put(K.Piece([(q[0], -.0225, q[1]) for q in B], [tuple(range(7))]).box_uv(r), "metal", "#B07A52", .05, occ=.3)
    for x in SIDES:
        a.B(x * W - .025, x * W + .025, -D - .02, -D + .03, .14, H, "#B9B2A0", "metal", b=.006)
    a.B(-W, W, -D - .025, -D + .03, H - .09, H, "#B9B2A0", "metal", b=.006)
    a.b(-W, W, -D + .035, -D + .05, .15, H - .08, "#2F3230", "paint", skip="btlrk")
    for i, (x0, x1, y) in enumerate(((-W + .03, .02, -D + .012), (.10, W - .03, -D - .008))):         # 门
        n = 6
        X_ = np.repeat(np.linspace(x0, x1, n + 1), 2)[1:-1]
        Y = np.tile([0, 0, .014, .014], n)[:2 * n] + y
        G = np.array([np.stack([X_, Y, np.full(2 * n, z)], 1) for z in (.16, .55, H - .09)])
        a.put(skin(G, wrap=False), "paint", GR, 0, k=np.repeat([.80, 1.0, .97], 2 * n) * np.tile(np.tile([1.0, 1.0, .84, .84], n)[:2 * n], 3), occ=.5)
        a.slab(x0 + .02, x1 - .02, y - .012, y + .005, .95 - .16 * i, 1.01 - .16 * i, "#87A79E", "paint", b=.004) if i else None
        q = x1 - .07 if i == 0 else x0 + .07
        a.B(q - .016, q + .016, y - .022, y, .92, 1.12, "#4A4E4C", "metal", b=.004)
        for x, z, w, h in ((x0 + .20, .20, .13, .07), (x1 - .22, .19, .09, .10)):         # 门脚的锈
            B = blot(r, x, z, w, h, 7, .25)
            a.put(K.Piece([(e[0], y - .003, e[1]) for e in B], [tuple(range(7))]).box_uv(r), "metal", "#A8764F", .05, occ=.3)
    a.b(.02, .10, -D - .002, -D + .006, .16, H - .09, "#262826", "paint", skip="btlrk")
    G = [[(-W - .06, -D - .10, H + .015), (W + .06, -D - .10, H + .015), (W + .06, D + .05, H + .085), (-W - .06, D + .05, H + .085)], [(-W - .06, -D - .10, H + .055), (W + .06, -D - .10, H + .055), (W + .06, D + .05, H + .125), (-W - .06, D + .05, H + .125)]]
    p = PG.loft(np.array(G))
    p.uv = None
    a.put(p, "metal", "#8FA39C", .02, occ=.6)
    V = [(x, y, z) for z0, z1 in ((H - .02, H - .02), (H + .025, H + .088)) for y, z in ((-D, z0), (D, z1)) for x in (-W, W)]
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]), "metal", "#B9B2A0", .02, occ=.5)
    for i in range(7):
        x = -W + .02 + i * (2 * W - .04) / 6
        a.bar((x, -D - .10, H + .064), (x, D + .05, H + .134), .030, .018, "#8FA39C", "metal")
    a.turn([(.075, 0), (.10, .14), (.115, .14), (.112, .165), (.09, .165)], -.52, .05, H + .10, "#B96F4E", "paint", n=8)
    a.turn([(.06, 0), (.085, .11), (.095, .11), (.092, .13)], -.28, .10, H + .105, "#C98F62", "paint", n=8, rot=(0, 1.35, .6))
    bamboo(a, (W + .16, -.18, 0), (W + .05, -.02, 1.62), .013, "#B9A764", .28, 5)                 # 竹耙
    for i in range(7):
        q = (i - 3) / 3
        a.tube([(W + .150, -.165, .20), (W + .165 + .015 * abs(q), -.18 + q * .13, .06), (W + .125, -.20 + q * .17, .015)], .005, "#A8934F", "wood", n=3, caps=False)
    a.bar((W + .160, -.27, .10), (W + .160, -.09, .10), .010, col="#A8934F")
    with a.at((-W - .02, .05, 1.42), yaw=-pi / 2):                                  # 侧面挂着草帽和一把镰刀
        a.turn([(.17, 0), (.165, .012), (.085, .022), (.075, .085), (.03, .10), (.001, .102)], 0, -.005, 0, "#D3B26A", "cloth", n=12, rot=(pi / 2, 0, 0))
        a.turn([(.090, .022), (.080, .045)], 0, -.005, 0, "#B0563F", "cloth", n=12, rot=(pi / 2, 0, 0))
        a.tube([(.26, -.02, .12), (.27, -.02, -.22)], .012, "#A67F55", "wood", n=5)
        a.put(PG.loft([[(.26 + .20 * sin(u) * 1.0, y, .12 + .10 * cos(u) - .10 + w * cos(u)) for y, w in ((-.028, 0), (-.012, 0), (-.018, .028))] for u in np.linspace(0, 1.7, 6)]), "metal", "#8E9694", 0)
    for x, y in ((-.80, -.50), (.45, -.50), (-.95, .2), (.3, .48)):
        tuft(a, x, y, 0, .08, 8)
    a.col(-W, W, -D, D, H)
    snow_pad(s, rect(-W - .06, W + .06, -D - .10, D + .05, .04), 0, .14, .04, .05, lambda x, y: H + .062 + .47 * .15 * (y + D + .10) / (2 * D + .15) * 1.9 * .53, step=.32, inner=(.6,), seed=3)
    icicles(s, [(x, -D - .13, H + .02) for x in np.linspace(-.82, .82, 11) + r.normal(0, .02, 11)], (.05, .20), .012, .7, seed=3)
    snow_dome(s, (-.52, .05, H + .24), (.10, .10, .03), .07, 1.3, 8, seed=6)


def wheel(a, c, R, col="#4B4B4D", rim="#B9BDBA", n=18, r=.017, spokes=9, axis="x"):
    """自行车轮：轮胎、轮圈、辐条、花鼓。轮面在 YZ 平面（axis=x）。"""
    t = np.linspace(0, TAU, n + 1)
    P = lambda q: np.stack([np.zeros(n + 1), q * np.cos(t), q * np.sin(t)], 1) + A3(*c)
    a.put(K.tube(P(R - r), r, 5, caps=False, up=(1, 0, 0)), "paint", col, 0, smooth=True, occ=.5)
    a.put(K.tube(P(R - 2.3 * r), r * .55, 3, caps=False, up=(1, 0, 0)), "metal", rim, 0, smooth=True, occ=.4)
    for i in range(spokes):
        q = i * pi / spokes
        d = A3(0, cos(q), sin(q)) * (R - 2.4 * r)
        a.put(K.tube([A3(*c) - d, A3(*c) + d], .0022, 3, caps=False), "metal", "#D3D6D2", 0, occ=.3)
    a.put(K.lathe([(.001, -.035), (.020, -.034), (.020, .034), (.001, .035)], 7).turn(0, pi / 2, 0).move(*c), "metal", rim, 0, smooth=True)


@item(.62, 1.75, name="BikeLady", bw=1.2)
def BikeLady(a, s):
    """买菜车：弯梁、前筐里露出大葱、萝卜和面包，后架绑着木箱，支着撑脚。车头朝 -Y，微微靠着右边。"""
    r = a.rng
    CO = "#5E9AA0"
    tilt = K.rot(0, .055, 0)
    with a.at((-.02, 0, 0), R=tilt):
        F, B, R = A3(0, -.55, .31), A3(0, .52, .31), .31
        wheel(a, F, R)
        wheel(a, B, R)
        BB, ST, HD, HT = A3(0, .12, .29), A3(0, .245, .74), A3(0, -.36, .66), A3(0, -.315, .88)
        tb = lambda pts, q, col=CO, mat="paint", n=6: a.tube(pts, q, col, mat, n=n)
        tb([HD + (HT - HD) * .25, A3(0, -.22, .50), A3(0, -.05, .345), BB], .019)                       # 弯梁
        tb([HD + (HT - HD) * .55, A3(0, -.17, .60), A3(0, .02, .44), BB + (ST - BB) * .32], .013)
        tb([BB, ST], .016)
        tb([HD, HT], .021)
        for q in SIDES:
            tb([BB + A3(q * .03, 0, 0), B + A3(q * .055, 0, 0)], .009, n=5)
            tb([ST + A3(q * .015, .0, -.06), B + A3(q * .055, 0, 0)], .008, n=5)
            tb([HD + A3(q * .020, 0, -.01), HD + A3(q * .045, -.03, -.05), F + A3(q * .045, 0, 0)], .011, n=5)
        tb([ST, ST + A3(0, .035, .12)], .012, "#C5C9C8", "metal")
        a.put(PG.loft([[(w * cos(t), .28 + y, .875 + z + h * sin(t)) for t in np.arange(8) * TAU / 8] for y, w, h, z in ((-.15, .018, .014, .010), (-.10, .030, .022, .012), (.0, .055, .026, .008), (.09, .095, .034, .012), (.14, .080, .026, .018))]), "paint", "#6B4A38", 0, smooth=True)
        tb([HT, HT + A3(0, .015, .12)], .012, "#C5C9C8", "metal")
        H0 = HT + A3(0, .015, .12)
        for q in SIDES:                                                       # 弯把
            tb([H0, H0 + A3(q * .09, -.03, .03), H0 + A3(q * .21, .02, .045), H0 + A3(q * .25, .14, .02)], .010, "#C5C9C8", "metal", 5)
            tb([H0 + A3(q * .238, .075, .035), H0 + A3(q * .262, .20, .008)], .016, "#6B4A38", "paint", 6)
        a.orb(-.12, H0[1] - .03, H0[2] + .055, .026, .026, .020, "#D3D6D2", "metal", n=7, m=4)                # 车铃
        for c, a0, a1 in ((F, -.2, 2.5), (B, .3, 3.05)):                                        # 挡泥板
            t = np.linspace(a0, a1, 9)
            G = np.array([[(w * e, c[1] + q * cos(u), c[2] + q * sin(u)) for w, q in ((-.030, R + .014), (-.014, R + .026), (.014, R + .026), (.030, R + .014))] for u in t for e in (1,)])
            a.put(skin(G, wrap=False), "paint", CO, 0, smooth=True, occ=.4)
            a.put(skin(G, wrap=False, flip=True), "paint", "#3E5E62", 0, smooth=True, occ=.4)
        a.put(PG.loft([[(x, y, z) for y, z in ((.10, .36), (.02, .29), (.12, .22), (.54, .27), (.57, .32), (.53, .36))] for x in (.040, .062)]), "paint", "#4C7C82", 0)     # 链罩
        for q, w in ((1, .5), (-1, .5 + pi)):                                                      # 脚踏
            e = BB + A3(q * .075, .13 * cos(w), .13 * sin(w))
            tb([BB + A3(q * .070, 0, 0), e], .009, "#B9BDBA", "metal", 4)
            a.b(e[0] + (0 if q > 0 else -.085), e[0] + (.085 if q > 0 else 0), e[1] - .035, e[1] + .035, e[2] - .012, e[2] + .012, "#4B4B4D", "paint")
        for q in SIDES:                                                       # 后架和撑脚
            tb([A3(q * .055, .30, .66), A3(q * .060, .76, .66)], .007, "#B9BDBA", "metal", 4)
            tb([A3(q * .058, .70, .66), B + A3(q * .062, 0, 0)], .006, "#B9BDBA", "metal", 4)
        for y in (.36, .50, .64, .75):
            a.bar((-.06, y, .665), (.06, y, .665), .010, col="#B9BDBA", mat="metal")
        tb([A3(-.05, .54, .30), A3(-.13, .56, .012), A3(-.10, .60, .008)], .010, "#B9BDBA", "metal", 4)
        for y0, y1, x0, x1 in ((.34, .355, -.15, .15), (.745, .76, -.15, .15), (.34, .76, -.15, -.137), (.34, .76, .137, .15)):       # 后架木箱
            for k in range(2):
                a.b(x0, x1, y0, y1, .678 + k * .085, .752 + k * .085, ("#C49A66", "#B98F5C")[k], j=.05, wear=.5)
        a.b(-.14, .14, .35, .75, .674, .684, "#A98250")
        a.puff(-.12, .05, .38, .60, .68, .86, "#D9CDB4", "cloth", n=2)
        a.puff(-.02, .12, .54, .73, .68, .84, "#B96F4E", "cloth", n=1)
        a.b(-.045, .045, .785, .795, .52, .60, "#C23B34", "paint")                                     # 尾灯
        x0, x1, y0, y1, z0, z1 = -.17, .17, -.76, -.49, .70, .94                                # 前筐
        a.b(x0 + .03, x1 - .03, y0 + .03, y1 - .02, z0, z0 + .010, "#B08A5A", "wood")
        ring = lambda z, e: [(x0 + e, y0 + e, z), (x1 - e, y0 + e, z), (x1 - e, y1 - e * .6, z), (x0 + e, y1 - e * .6, z), (x0 + e, y0 + e, z)]
        for z, e, q in ((z1, 0, .010), (z0 + .16, .009, .006), (z0 + .08, .018, .006), (z0, .028, .008)):
            for u, v in zip(ring(z, e)[:-1], ring(z, e)[1:]):
                a.bar(u, v, q * 1.7, col="#C49A62", mat="wood")
        for i in range(24):
            u = i / 24 * 4
            k, f = int(u), u % 1
            p1 = A3(*ring(z1, 0)[k]) * (1 - f) + A3(*ring(z1, 0)[k + 1]) * f
            p0 = A3(*ring(z0, .028)[k]) * (1 - f) + A3(*ring(z0, .028)[k + 1]) * f
            a.put(K.tube([p0, p1], .0055, 3, caps=False), "wood", ("#C49A62", "#B58A54")[i % 2], 0, occ=.4)
        tb([A3(0, -.50, .80), HD + (HT - HD) * .6], .008, "#B9BDBA", "metal", 4)
        for i in range(4):                                                    # 大葱
            p, q = A3(-.09 + i * .022, -.56 - .02 * (i % 2), .72), A3(-.20 + i * .03, -.68 - .02 * i, 1.12)
            L = K.tube([p, p + (q - p) * .55, q], [.014, .013, .012], 5, caps=False)
            a.paint(L, np.repeat(lin(["#F6F4E4", "#DDE8C4", "#5E9A5E"]), 5, 0), smooth=True)
            grass(a, np.tile(q - UP * .02, (3, 1)), r.uniform(.18, .28, 3), .026, pick(r, ["#4E8E58", "#5E9E60"], 3), .8, .02, A3(-1, -.5, 0) + r.normal(0, .5, (3, 3)) * A3(1, 1, 0), segs=((0, 1.0), (.5, 1.0), (1.0, 0)))
        L = K.tube([(.10, -.62, .72), (.11, -.64, .90), (.115, -.65, .99)], [.034, .040, .018], 7)
        a.paint(L, np.repeat(lin(["#F6F3E6", "#F6F3E6", "#C6DC9A"]), 7, 0), smooth=True)
        grass(a, np.tile(A3(.115, -.65, .98), (5, 1)), .20, .055, pick(r, ["#5E9A3E", "#70AA48"], 5), .8, .02, segs=((0, .3), (.6, 1.0), (1.0, 0)))
        for y in (-.60, -.66):                                                  # 纸袋里的长面包
            a.tube([(.02, y, .74), (.045, y - .02, 1.06)], [.026, .024], "#D9A25E", "paint", n=6)
        a.b(-.02, .075, -.70, -.56, .71, .92, "#C9A878", "paint")
    a.col(-.22, .26, -.85, .80, .95)
    snow_dome(s, (.045, .29, .87), (.085, .14, .035), .05, 1.3, 8, seed=1)
    snow_pad(s, rect(-.12, .22, -.77, -.48, .05), .93, .08, .02, .03, step=0, inner=(.5,), seed=2)
    snow_pad(s, rect(-.12, .20, .33, .77, .04), .84, .08, .02, .03, step=0, inner=(.5,), seed=3)
    for c, q in ((-.55, 1), (.52, 2)):
        snow_strip(s, [(.0 + .055 * (.31 + .335 * sin(t)), c + .335 * cos(t), .31 + .335 * sin(t)) for t in np.linspace(.9, 2.2, 6)], .026, .035, .008, .010, seed=q)


@item(solid=0, name="KidsTrike")
def KidsTrike(a, s):
    """儿童三轮车：红架子、黄座、车把垂着彩条，旁边一只花皮球和小铲子。"""
    r = a.rng
    RD, YL = "#D8503E", "#F0BE48"
    def fat(c, R, w, hub):
        a.put(K.lathe([(R * .55, -w), (R * .92, -w), (R, -w * .5), (R, w * .5), (R * .92, w), (R * .55, w)], 14).turn(0, pi / 2, 0).move(*c), "paint", "#4B4B4D", 0, smooth=True, occ=.5)
        for q in SIDES:
            p = T.disc((0, 0, 0), R * .60, 10, axis="x").move(c[0] + q * w * .92, c[1], c[2])
            if q < 0:
                p.F = [f[::-1] for f in p.F]
            a.put(p, "paint", hub, 0, occ=.3)
            a.put(K.lathe([(.022, 0), (.018, .014), (.001, .018)], 7).turn(0, q * pi / 2, 0).move(c[0] + q * w * .92, c[1], c[2]), "metal", "#D3D6D2", 0)
    fat((0, -.28, .155), .155, .022, YL)
    for q in SIDES:
        fat((q * .19, .25, .11), .11, .024, YL)
    a.tube([(-.19, .25, .11), (.19, .25, .11)], .012, "#B9BDBA", "metal", n=5)
    a.tube([(0, -.25, .36), (0, -.10, .32), (0, .06, .24), (0, .25, .15)], .020, RD, "paint", n=7)
    a.tube([(0, .03, .25), (0, .10, .33)], .016, RD, "paint", n=6)
    a.put(PG.loft([[(w * cos(t), y, .355 + z + h * sin(t)) for t in np.arange(8) * TAU / 8] for y, w, h, z in ((.0, .035, .016, 0), (.06, .070, .022, 0), (.14, .105, .024, .004), (.20, .095, .022, .020), (.225, .06, .02, .045))]), "paint", YL, 0, smooth=True)
    a.b(-.16, .16, .28, .42, .175, .195, RD, "paint")                                   # 后踏板
    for q in SIDES:
        a.tube([(q * .030, -.28, .155), (q * .034, -.27, .34), (0, -.255, .38)], .010, RD, "paint", n=5)
        a.tube([(q * .024, -.28, .155), (q * .060, -.28 - q * .05, .155 - q * .03)], .007, "#B9BDBA", "metal", n=4)
        a.b(q * .06 - (0 if q > 0 else .06), q * .06 + (.06 if q > 0 else 0), -.28 - q * .05 - .025, -.28 - q * .05 + .025, .143 - q * .03, .160 - q * .03, "#5F96B4", "paint")
        a.tube([(0, -.245, .47), (q * .10, -.235, .50), (q * .155, -.17, .50)], .010, "#D3D6D2", "metal", n=5)
        a.tube([(q * .145, -.185, .50), (q * .175, -.115, .497)], .016, "#5F96B4", "paint", n=6)
        n = 7
        grass(a, np.tile(A3(q * .178, -.112, .497), (n, 1)), -.15, .010, pick(r, ["#E88BA0", "#F2C445", "#8FC0D6", "#F6F0DC"], n), .5, -.05, A3(q, .6, 0) + r.normal(0, .3, (n, 3)) * A3(1, 1, 0), droop=0, tone=(1, 1))
    a.tube([(0, -.255, .36), (0, -.245, .48)], .015, RD, "paint", n=6)
    a.orb(0, -.262, .505, .026, .026, .020, "#D3D6D2", "metal", n=7, m=4)
    # 皮球：六瓣两色
    c, R = A3(.48, -.20, .125), .125
    ph, th = np.linspace(-pi / 2 + .12, pi / 2 - .12, 7), np.arange(12) * TAU / 12
    M_ = K.rot(.5, .3, 0)
    for k in range(6):
        t = np.linspace(k, k + 1, 3) * TAU / 6
        G = np.array([[M_ @ (A3(cos(p) * cos(q), cos(p) * sin(q), sin(p)) * R) + c for q in t] for p in np.r_[-pi / 2 + 1e-3, ph[1:-1], pi / 2 - 1e-3]])
        N = unit(G.reshape(-1, 3) - c)
        a.put(skin(G, wrap=False), "paint", ("#E2504A", "#F6F0DC", "#4E8FB0", "#F6F0DC", "#F0BE48", "#F6F0DC")[k], 0, smooth=True, nrm=N, occ=.4)
    with a.at((-.44, -.16, 0), yaw=.7):                                            # 小桶小铲
        a.turn([(.055, 0), (.075, .11), (.082, .112), (.070, .112), (.052, .01)], 0, 0, 0, "#5F96B4", "paint", n=9)
        a.tube([(-.076, 0, .105), (-.06, 0, .17), (0, 0, .20), (.06, 0, .17), (.076, 0, .105)], .005, "#F6F0DC", "paint", n=4)
        a.tube([(.02, -.13, .012), (.15, -.16, .014)], .010, YL, "paint", n=5)
        a.B(-.07, .02, -.165, -.095, .004, .014, YL, "paint", b=.003)
    a.col(-.22, .22, -.42, .38, .5)
    snow_dome(s, (0, .13, .36), (.10, .11, .03), .05, 1.3, 8, seed=1)
    snow_dome(s, c, R, .05, .95, 9, seed=2)
    snow_pad(s, rect(-.15, .15, .28, .42, .02), .195, .05, .015, .02, step=0, inner=(.5,))


def fur(a, parts, voxel, faces, paint, smooth_=3, mat="plant"):
    """融成一体的小动物身子：paint(V) → 逐顶点颜色。"""
    p = PG.blob(parts, voxel, faces, smooth_)
    from mathutils.bvhtree import BVHTree
    a.paint(p, paint(p.V), mat, smooth=True, nrm=vnormal(p), occ=.9)
    tree = BVHTree.FromPolygons(p.V.tolist(), p.F)

    def hit(o, d):
        """从 o 沿 d 打到身子表面的点，贴眼睛鼻子用。"""
        h = tree.ray_cast(K.Vector(o), K.Vector(d))[0]
        return A3(*(h if h is not None else o))
    return hit


E0 = (0, 0, 0)


@item(1.0, 1.35, name="DogHouse")
def DogHouse(a, s):
    """木板狗窝，柴犬趴在门口睡着，下巴搁在前爪上；名牌、食盆、磨牙的骨头。"""
    r = a.rng
    W, D0, D1, H = .36, -.02, .62, .56
    cols = ("#C49A6A", "#B98D5C", "#CDA678", "#AE8353")
    a.B(-W - .03, W + .03, D0 - .06, D1 + .03, .02, .07, "#8E7256", b=.010)
    for x in (-W, W):
        for i in range(5):
            y0 = D0 + i * (D1 - D0) / 5
            a.B(x - .012, x + .012, y0 + .003, y0 + (D1 - D0) / 5 - .003, .07, H, cols[int(r.integers(4))], b=.005, j=.06)
    for i in range(5):
        x0 = -W + i * 2 * W / 5
        top = H + (.30 - abs(x0 + W / 5) * .84) * .98
        a.B(x0 + .003, x0 + 2 * W / 5 - .003, D1 - .012, D1 + .012, .07, top, cols[int(r.integers(4))], b=.005, j=.06)
    t = np.linspace(0, pi, 7)                                                   # 前脸：拱门洞
    out = [(-W, .07), (-W, H), (0, H + .30), (W, H), (W, .07)]
    arch = [(-.19, .07)] + [(-.19 * cos(q), .34 + .17 * sin(q)) for q in t] + [(.19, .07)]
    m = [(-W, .07), (-W, .34), (-W, H - .02), (-.18, H + .15), (0, H + .30), (.18, H + .15), (W, H - .02), (W, .34), (W, .07)]
    for y, fl in ((D0 - .012, 0), (D0 + .012, 1)):
        G = np.array([[(x, y, z) for x, z in arch], [(x, y, z) for x, z in m]])
        a.put(skin(G, wrap=False, flip=bool(fl)), "wood", "#C49A6A", 0, k=np.tile([.88, 1, 1, 1.02, 1.04, 1.0, .98, .96, .86], 2), occ=.6)
    G = np.array([[(x, D0 - .012, z) for x, z in arch], [(x, D0 + .012, z) for x, z in arch]])
    a.put(skin(G, wrap=False), "wood", "#E0BE8E", 0, occ=.4)
    a.b(-W + .02, W - .02, D0 + .02, D1 - .02, .072, .076, "#7E654A", skip="blrfk")
    for q in SIDES:                                                           # 屋面板
        for i in range(4):
            u0, u1 = i / 4, (i + 1) / 4
            p = lambda u, dz=0: (q * (.47 * u), H + .345 - .40 * u + dz)
            (xa, za), (xb, zb) = p(u0), p(u1 + .06)
            a.beam(((xa + xb) / 2, D0 - .12, (za + zb) / 2 + .012 * (4 - i) * .3), ((xa + xb) / 2, D1 + .09, (za + zb) / 2 + .012 * (4 - i) * .3), math.hypot(xb - xa, zb - za), .022, ("#B5563F", "#A84C38", "#C0614A", "#B25240")[(i + (q > 0)) % 4], b=.005, up=unit(A3(q * .40, 0, .47)))
    a.beam((0, D0 - .13, H + .375), (0, D1 + .10, H + .375), .07, .030, "#9A4634", b=.006)
    with a.at((0, D0 - .03, .60)):
        a.B(-.17, .17, -.012, .004, -.055, .055, "#8E7256", b=.004)
        a.pic("paw", [(-.155, -.0135, -.045), (.155, -.0135, -.045), (.155, -.0135, .045), (-.155, -.0135, .045)])
    # 柴犬：身子在窝里，头和前爪伸在外面
    TAN, CRM = lin("#D9954E")[0], lin("#F8EBD2")[0]

    def coat(V):
        k = np.clip((.17 - V[:, 2]) / .07, 0, 1) * np.clip((-.02 - V[:, 1]) / .08 + .5, .25, 1)
        muzzle = np.clip(1 - np.linalg.norm((V - A3(.02, -.42, .155)) / A3(.10, .13, .075), axis=1), 0, 1) * 2.2
        k = np.clip(np.maximum(k, muzzle), 0, 1)[:, None]
        return (TAN * (1 - k) + CRM * k) * (.92 + .10 * smooth(.05, .3, V[:, 2]))[:, None]
    body = [((0, .22, .20), (.165, .27, .135), E0), ((0, .02, .19), (.145, .16, .125), E0), ((0, -.14, .205), (.110, .13, .105), E0)]
    head = [((.02, -.275, .235), (.112, .110, .098), E0), ((.02, -.355, .195), (.082, .070, .062), E0), ((.02, -.415, .180), (.048, .058, .040), E0), ((-.055, -.300, .190), (.050, .060, .050), E0), ((.095, -.300, .190), (.050, .060, .050), E0)]
    paws = PG.limb((-.095, -.06, .11), (-.095, -.36, .105), .046, .036) + PG.limb((.115, -.06, .11), (.125, -.34, .105), .046, .036) + [((-.095, -.40, .100), (.040, .052, .030), E0), ((.125, -.385, .100), (.040, .052, .030), E0)]
    hit = fur(a, body + head + paws, .018, 1000, coat)
    for q in SIDES:                                                           # 立耳
        c = hit((.02 + q * .066, -.285, .6), (0, 0, -1)) - UP * .012
        V = [c + A3(-.044, -.018, 0), c + A3(.044, -.018, 0), c + A3(0, .030, 0), c + A3(q * .016, -.010, .098)]
        a.paint(K.Piece(V, [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), TAN * .90, smooth=False)
        a.paint(K.Piece([c + A3(-.026, -.0195, .008), c + A3(.026, -.0195, .008), c + A3(q * .012, -.0145, .068)], [(0, 1, 2)]), lin("#F2C9B0"))
    a.orb(*(hit((.02, -1, .196), (0, 1, 0)) + A3(0, .004, .004)), .021, .014, .015, "#3A2C28", "paint", n=7, m=4)
    P = [hit((.02 + u, -1, .172 - abs(u) * .25), (0, 1, 0)) - A3(0, .002, 0) for u in (-.030, -.015, 0, .015, .030)]
    a.tube(P, .0035, "#5A3E34", "paint", n=3, caps=False)
    for q in SIDES:                                                           # 睡着的眼缝、眉点
        P = [hit((.02 + q * u, -1, z), (0, 1, 0)) - A3(0, .003, 0) for u, z in ((.086, .246), (.070, .234), (.054, .232), (.040, .240))]
        a.tube(P, .0052, "#3A2C28", "paint", n=3, caps=False)
        orb(a, hit((.02 + q * .050, -1, .276), (0, 1, 0)), (.017, .007, .010), "#F8EBD2", 6, 3, 0, shade=0)
    a.tube([(-.105, -.205, .15), (-.095, -.215, .25), (.02, -.185, .315), (.135, -.215, .25), (.145, -.205, .15)], .013, "#C23B34", "paint", n=5)
    with a.at((-.44, -.36, 0)):                                                 # 食盆
        a.turn([(.10, 0), (.085, .05), (.072, .05), (.060, .022)], 0, 0, 0, "#5F96B4", "paint", n=11)
        a.put(K.Piece([(.066 * cos(q), .066 * sin(q), .034) for q in np.arange(10) * TAU / 10], [tuple(range(10))]).box_uv(r), "rock", "#A0703E", 0)
    with a.at((.42, -.42, .018), yaw=.6):                                          # 骨头
        a.tube([(-.055, 0, 0), (.055, 0, 0)], .012, "#F3ECDC", "paint", n=5)
        for x in SIDES:
            for y in SIDES:
                a.orb(x * .062, y * .014, 0, .017, col="#F3ECDC", mat="paint", n=5, m=3)
    for x, y in ((-.44, .20), (.44, .55), (-.40, .64)):
        tuft(a, x, y, 0, .08, 8)
    a.col(-.40, .40, -.05, .65, .85)
    a.col(-.18, .20, -.48, -.05, .30)
    a.mark("dog", (.02, -.42, .20))
    for q in SIDES:
        snow_pad(s, [(0, -.16), (.49, -.16), (.49, .73), (0, .73)] if q > 0 else [(-.49, -.16), (0, -.16), (0, .73), (-.49, .73)], 0, .11, .035, .05, lambda x, y: H + .40 - .845 * np.abs(x), step=.30, inner=(.55,), seed=q + 2)


@item(solid=0, name="CatSun")
def CatSun(a, s):
    """晒太阳的两只猫：三花猫揣着手坐成一团，橘猫四脚摊开侧躺着。"""
    r = a.rng
    W_, O_, B_ = lin("#FBF4E6")[0], lin("#E29A4C")[0], lin("#4E4440")[0]

    def calico(V):
        c = np.broadcast_to(W_, V.shape).copy()
        n1 = noise(V[:, 0] * 5.2 + 3.1, V[:, 1] * 5.2 + V[:, 2] * 3 + .7, 3)
        n2 = noise(V[:, 0] * 5.0 + 8.4, V[:, 1] * 5.0 - V[:, 2] * 3 + 2.2, 8)
        up = V[:, 2] > .10
        c[(n1 > .10) & up] = O_
        c[(n2 > .14) & up] = B_
        return c * (.88 + .14 * smooth(0, .25, V[:, 2]))[:, None]
    P = [((0, .06, .115), (.125, .175, .115), E0), ((0, -.04, .125), (.108, .115, .115), E0), ((0, -.125, .235), (.078, .070, .066), E0), ((0, -.180, .218), (.040, .030, .028), E0), ((-.055, .15, .07), (.075, .10, .07), E0), ((.055, .15, .07), (.075, .10, .07), E0),
         ((-.045, -.115, .035), (.038, .055, .030), E0), ((.045, -.115, .035), (.038, .055, .030), E0)]
    tail = [(A3(.12 * cos(t) + .02, .10 + .16 * sin(t), .030), (.026,) * 3, E0) for t in np.linspace(1.4, -.9, 9)]
    with a.at((-.36, .06, 0), yaw=.25):
        fur(a, P + tail, .014, 640, calico)
        cat_face(a, A3(0, -.125, .235), WHITE, ("#E29A4C", "#4E4440"), True)
    def ginger(V):
        t = np.sin(V[:, 0] * 46 + 3 * np.sin(V[:, 1] * 12)) > .35
        belly = np.clip((-V[:, 1] - .01) / .06, 0, 1) * (V[:, 0] > -.16)
        c = np.where(t[:, None], O_ * .74, O_)
        c = c * (1 - belly[:, None]) + W_ * belly[:, None]
        return c * (.88 + .14 * smooth(0, .12, V[:, 2]))[:, None]
    with a.at((.34, -.04, 0), yaw=-.35):                                           # 侧躺：身子沿 x，肚皮朝 -y
        P = [((.10, .02, .075), (.17, .090, .078), E0), ((-.06, .015, .078), (.12, .085, .080), E0), ((-.235, -.01, .075), (.070, .066, .062), E0), ((-.262, -.062, .062), (.034, .030, .026), E0)]
        P += PG.limb((-.10, -.05, .045), (-.13, -.20, .028), .030, .020) + PG.limb((-.04, -.05, .07), (-.02, -.19, .050), .030, .020) + PG.limb((.18, -.04, .045), (.20, -.19, .026), .042, .020) + PG.limb((.22, -.03, .07), (.29, -.17, .040), .042, .020)
        P += [(A3(.26 + .20 * t, .04 + .07 * sin(t * 4), .028), (.024,) * 3, E0) for t in np.linspace(0, 1, 8)]
        fur(a, P, .014, 640, ginger)
        with a.at((-.235, -.01, .075), R=K.rot(0, 0, -.2) @ K.rot(.15, -.9, 0)):
            cat_face(a, A3(0, 0, 0), None, ("#E29A4C", "#E29A4C"), True)
    a.mark("cat", (-.36, -.05, .24))
    a.mark("cat", (.34, -.04, .10))


def cat_face(a, c, base, ears, asleep):
    """猫脸：耳朵、眯着的眼、粉鼻子、胡子。脸朝 -Y。"""
    for q, e in zip(SIDES, ears):
        o = c + A3(q * .046, .004, .046)
        V = [o + A3(-.026, -.012, 0), o + A3(.026, -.012, 0), o + A3(0, .018, 0), o + A3(q * .012, -.002, .050)]
        a.paint(K.Piece(V, [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), lin(e)[0])
        a.paint(K.Piece([o + A3(-.014, -.0135, .004), o + A3(.014, -.0135, .004), o + A3(q * .009, -.0065, .034)], [(0, 1, 2)]), lin("#F2BFB2"))
        a.tube([c + A3(q * .050, -.062, .012), c + A3(q * .032, -.0715, .004), c + A3(q * .016, -.072, .013)], .0032, "#3A2C28", "paint", n=3, caps=False)
        for k in range(2):
            a.paint(K.Piece([c + A3(q * .026, -.078, -.012 - k * .006), c + A3(q * .026, -.078, -.015 - k * .006), c + A3(q * .100, -.066, -.004 - k * .018)], [(0, 1, 2)]), lin("#F6F2EA"), sway=.004)
    o = c + A3(0, -.0855, -.008)
    a.paint(K.Piece([o + A3(-.008, 0, .005), o + A3(.008, 0, .005), o + A3(0, -.002, -.006)], [(0, 2, 1)]), lin("#E08A84"))


@item(solid=1, name="WaterTap")
def WaterTap(a, s):
    """立式水龙头：洗石子的小柱、铜龙头、水磨石小池；铝桶、喷头和一盘绿水管。"""
    r = a.rng
    a.put(T.cbox(r, -.085, .085, .06, .22, -.15, .86, .012, .002), "stone", "#C2BDB0", .03)
    a.put(T.cbox(r, -.105, .105, .04, .24, .855, .90, .012, .001), "stone", "#D2CDBF", .03)
    a.tube([(0, .07, .72), (0, -.02, .72), (0, -.055, .705), (0, -.060, .655)], [.017, .016, .015, .013], "#C9A24E", "metal", n=7)
    a.turn([(.022, .0), (.018, .035), (.010, .05)], 0, .015, .725, "#C9A24E", "metal", n=7)
    a.bar((-.045, .015, .782), (.045, .015, .782), .014, .010, "#C9A24E", "metal")
    a.tube([(0, .02, .775), (0, .02, .79)], .010, "#C9A24E", "metal", n=5)
    for x0, x1, y0, y1 in ((-.27, .27, -.40, -.35), (-.27, -.22, -.35, .10), (.22, .27, -.35, .10), (-.27, .27, .06, .11)):       # 池边
        a.put(T.cbox(r, x0, x1, y0, y1, -.1, .13, .012, .002), "stone", "#BDB8AC", .04)
    a.b(-.23, .23, -.36, .07, .02, .035, "#8E9A96", "stone", skip="blrfk")
    a.turn([(.034, 0), (.030, .004), (.001, .004)], .10, -.12, .035, "#6E7472", "metal", n=8)
    with a.at((-.05, -.13, .035)):                                               # 桶，盛了半桶水
        a.turn([(.095, 0), (.125, .22), (.132, .222), (.120, .222), (.110, .12)], 0, 0, 0, "#B4BAB8", "metal", n=12)
        a.put(K.Piece([(.113 * cos(t), .113 * sin(t), .150) for t in np.arange(12) * TAU / 12], [tuple(range(12))]).box_uv(r), "paint", "#7FB4BE", 0, occ=.2)
        for z in (.07, .15):
            a.tube([((.104 + z * .14) * cos(t), (.104 + z * .14) * sin(t), z) for t in np.linspace(0, TAU, 11)], .004, "#9FA6A4", "metal", n=3, caps=False)
        a.tube([(-.128, 0, .21), (-.135, .05, .20), (0, .13, .13), (.135, .05, .20), (.128, 0, .21)], .005, "#8E9694", "metal", n=4)
    a.tube([(0, -.060, .655), (0, -.062, .56), (-.01, -.075, .40), (-.03, -.10, .20)], [.006, .005, .006, .008], "#CDE6E6", "paint", n=4, caps=False)
    GN = "#5E9A54"
    P = []
    for i in range(4):                                                        # 盘着的水管
        for t in np.linspace(0, TAU, 13)[:-1]:
            q = .215 - .012 * (i % 2)
            P.append((.60 + q * cos(t), -.06 + q * sin(t), .020 + .034 * (i + t / TAU)))
    P += [(.80, -.28, .02), (.70, -.42, .016), (.50, -.47, .016)]
    a.tube(P, .016, GN, "paint", n=5)
    a.tube([(.095, .15, .60), (.20, .12, .46), (.42, .06, .10), (.44, .06, .04)], .016, GN, "paint", n=5)
    a.tube([(.50, -.47, .016), (.40, -.485, .020), (.36, -.49, .035)], [.018, .022, .030], "#E0A33E", "paint", n=7)
    a.bar((.085, .14, .60), (.13, .14, .60), .040, col="#8E9694", mat="metal")
    for x, y in ((-.22, .16), (.30, .10), (-.30, -.20)):
        tuft(a, x, y, 0, .07, 8)
    moss(a, [(-.28, -.30, 0), (.10, -.42, 0), (.28, -.05, 0), (-.09, .03, .13), (.24, -.30, .13)], (.04, .07), "#86A04C", h=.4)
    a.mark("water", (0, -.06, .64))
    a.col(-.27, .27, -.40, .24, .9)
    snow_pad(s, rect(-.108, .108, .037, .243, .02), .90, .10, .03, .03, step=0, inner=(.5,))
    snow_strip(s, [(x, -.375, .13) for x in np.linspace(-.27, .27, 5)], .022, .045, .02, .015, seed=2)
    for q in SIDES:
        snow_strip(s, [(q * .245, y, .13) for y in np.linspace(-.35, .08, 4)], .022, .045, .02, .015, seed=3 + q)
    P = [(.60 + .21 * cos(t), -.06 + .21 * sin(t), .150) for t in np.linspace(0, TAU * .96, 12)]
    snow_strip(s, P, .025, .045, .015, .012, seed=6)


@item(1.75, .62, name="WoodStack")
def WoodStack(a, s):
    """劈柴垛：四根柱、码得密密的劈柴，斜顶铺旧铁皮压着石头，柴墩上砍着一把斧头。"""
    r = a.rng
    for x in (-.80, .80):
        for y, h in ((-.20, 1.32), (.20, 1.16)):
            a.beam((x, y, -.1), (x, y, h), .065, .065, "#8A7058", up=(0, 1, 0))
        a.beam((x, -.24, .11), (x, .24, .11), .05, .06, "#7E654E")
    for y in (-.13, .13):
        a.beam((-.80, y, .16), (.80, y, .16), .06, .06, "#8A7058")
    z, row = .19, 0
    while z < 1.02:
        x = -.755 + (.045 if row % 2 else 0)
        while x < .70:
            q = r.uniform(.050, .072)
            split = r.random() < .55
            n = 5 if split else 6
            t = (np.linspace(0, pi, n) if split else np.arange(n) * TAU / n) + r.uniform(0, 6)
            c = A3(min(x + q, .765 - q), 0, z + .058)
            y0, y1 = -.20 + r.normal(0, .018), .20 + r.normal(0, .015)
            sec = np.stack([q * np.cos(t), 0 * t, q * np.sin(t)], 1) * r.uniform(.90, 1.08, (n, 1)) - (A3(q * .4 * np.mean(np.cos(t)), 0, q * .4 * np.mean(np.sin(t))) if split else 0)
            V = np.vstack([c + sec + A3(0, y0, 0), c + sec + A3(0, y1, 0)] * 2)
            F = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + [tuple(2 * n + i for i in range(n)), tuple(3 * n + i for i in range(n))[::-1]]
            bark, heart = lin(("#8E745A", "#7C6550", "#9A8066")[int(r.integers(3))])[0], lin(("#E2BF8C", "#D6AE78", "#E8CB9C", "#CFA46C")[int(r.integers(4))])[0]
            col = np.vstack([np.repeat([bark], 2 * n, 0), np.repeat([heart], 2 * n, 0)]) * r.normal(1, .06)
            if split:
                col[[0, n - 1, n, 2 * n - 1]] = heart * .92
            p = K.Piece(V, F)
            vol = sum(np.dot(V[f[0]] - c, np.cross(V[f[1]] - c, V[f[2]] - c)) for f in F[:n])
            if vol < 0:
                p.F = [f[::-1] for f in F]
            p.box_uv(r)
            a.paint(p, col, "wood", occ=.8)
            x += 2 * q * .97
        z += .112
        row += 1
    for i in range(5):                                                        # 顶板
        x = -.90 + (i + .5) * .36
        a.beam((x, -.36, 1.375), (x, .33, 1.185), .352, .020, ("#A08A70", "#8E7A64", "#AA957A", "#94806A", "#9C866C")[i], b=.004, up=(0, .26, 1))
    for y, z in ((-.20, 1.30), (.20, 1.15)):
        a.beam((-.86, y, z), (.86, y, z), .05, .055, "#7E654E")
    boulder(a, (-.45, .02, 1.33), (.20, .15, .11), "#A9A396", .3, n=1)
    boulder(a, (.40, -.10, 1.36), (.17, .15, .10), "#B9AE98", .3, n=1)
    with a.at((1.06, -.22, 0)):                                                  # 柴墩和斧头
        t = np.arange(9) * TAU / 9
        G = np.array([np.stack([q * np.cos(t), q * np.sin(t), np.full(9, z)], 1) for q, z in ((.175, -.02), (.155, .06), (.150, .30))])
        a.put(skin(G), "bark", "#8E745A", .03, smooth=True)
        a.put(K.Piece(G[-1], [tuple(range(9))]).box_uv(r), "wood", "#E2BF8C", .03)
        a.tube([(-.02, .02, .37), (.10, -.04, .52), (.26, -.12, .70)], [.013, .012, .016], "#C49A66", n=6)
        a.put(PG.loft([[(x - .01, y * w + .02, z) for y, z in ((-1, .30), (1, .30), (1.15, .40), (-1.15, .40))] for x, w in ((-.085, .004), (.0, .020), (.045, .022))]), "metal", "#8E9694", 0)
        for i in range(3):
            c = A3(.05 + .10 * i, -.26 - .05 * (i % 2), .035)
            a.tube([c, c + A3(.16, -.12 + .1 * i, .0)], .036, "#D6AE78", n=4)
    n = 16
    leaves(a, np.stack([r.uniform(.75, 1.4, n), r.uniform(-.55, .05, n), np.full(n, .010)], 1), UP, r.uniform(.03, .055, n), pick(r, ["#E2BF8C", "#D6AE78"], n), .5, 0, sway=0, face=.2)
    for x, y in ((-.86, -.24), (-.3, -.26), (.84, .26)):
        tuft(a, x, y, 0, .07, 8)
    a.col(-.86, .86, -.24, .24, 1.35)
    a.col(.90, 1.22, -.38, -.06, .32)
    snow_pad(s, rect(-.92, .92, -.38, .35, .03), 0, .13, .035, .05, lambda x, y: 1.282 - .275 * y, step=.36, inner=(.6,), seed=1, lump=.2)
    icicles(s, [(x, -.40, 1.37) for x in np.linspace(-.85, .85, 12) + r.normal(0, .02, 12)], (.05, .18), .012, .65, seed=2)
    snow_dome(s, (1.06, -.22, .24), (.15, .15, .06), .07, 1.2, 9, seed=3)


@item(1.6, .5, name="BenchEn")
def BenchEn(a, s):
    """木长凳：铺一方红毡，摆着茶盘、切开的西瓜、团扇，凳下点着小猪蚊香炉。"""
    r = a.rng
    for i, y in enumerate((-.145, 0, .145)):
        a.beam((-.78, y, .415), (.78, y, .415), .138, .042, ("#B08A60", "#A67F55", "#BA946A")[i], b=.010, segs=3)
    for x in (-.58, .58):
        a.beam((x, -.19, .372), (x, .19, .372), .07, .045, "#8E6D4B")
        for q in SIDES:
            a.beam((x, q * .14, .36), (x + .05 * np.sign(x), q * .185, -.02), .055, .055, "#8E6D4B", up=(0, 1, 0))
    a.beam((-.60, 0, .14), (.60, 0, .14), .035, .055, "#8E6D4B")
    G = K.sheet(lambda u, v: np.stack([-.12 + .62 * u, -.245 + .49 * v, .440 - .10 * smooth(.42, .5, np.abs(v - .5)) - .012 * (np.abs(v - .5) > .4) * np.sin(u * 20)], 1), 5, 10)
    a.put(G, "cloth", "#C2453A", 0, smooth=True, occ=.4)
    with a.at((.20, .02, .442), yaw=.12):                                          # 茶盘
        a.turn([(.150, 0), (.165, .018), (.158, .020), (.146, .008), (.001, .008)], 0, 0, 0, "#7E4A34", "paint", n=14)
        R7.teapot(a, -.045, .03, .010, .92, "#6E8E7E", "paint")
        for x, y in ((.070, -.055), (.085, .040)):
            R7.cup(a, x, y, .010, .030, .055)
    with a.at((-.42, -.02, .437), yaw=-.10):                                       # 西瓜
        a.turn([(.10, 0), (.165, .018), (.172, .024), (.150, .020), (.001, .012)], 0, 0, 0, "#E9E4D6", "paint", n=14)
        for i in range(3):
            th, q = .042, .125
            with a.at((-.055 + i * .055, .0, .022), yaw=.10 * (i - 1)):
                t = np.linspace(pi, TAU, 9)
                for y, fl in ((-th / 2, 0), (th / 2, 1)):
                    rr = .47
                    st = [(.5 + rr * cos(u), .5 - rr * sin(u)) for u in t]
                    V = [(q * cos(u), y, .125 + q * sin(u)) for u in t]
                    f = tuple(range(9))
                    a.put(K.Piece(V, [f if not fl else f[::-1]], None, np.array(pr_uv("melon", st if not fl else st[::-1]))), "print", WHITE, 0, occ=.3)
                G = np.array([[(q * cos(u), y, .125 + q * sin(u)) for y in (-th / 2, th / 2)] for u in t])
                p = skin(G, wrap=False)
                a.paint(p, np.tile(lin(["#3F6E38", "#6A9A4E"]), (5, 1))[:9].repeat(2, 0), smooth=True, occ=.3)
                a.pic("melon", [(-q, -th / 2, .125), (q, -th / 2, .125), (q, th / 2, .125), (-q, th / 2, .125)], (.14, .44, .86, .56))
    c = A3(-.70, .05, .437)                                                      # 半个西瓜
    t, ph = np.arange(12) * TAU / 12, np.linspace(-pi / 2 + .25, 0, 4)
    R = .105
    M_ = K.rot(.0, .0, 0)
    G = np.array([[c + A3(R * cos(p) * cos(u), R * cos(p) * sin(u), R + R * sin(p)) for u in t] for p in ph])
    a.paint(skin(G, cap0=True), np.tile(np.repeat(lin(["#3F6E38", "#7FAE58"]), 1, 0), (24, 1)), smooth=True, nrm=unit(G.reshape(-1, 3) - c - UP * R), occ=.3)
    a.disc("melon", c + UP * R, R * 1.0, 12, axis="z")
    with a.at((.60, -.03, .439), R=K.rot(0, 0, .9)):                               # 团扇
        t = np.arange(12) * TAU / 12
        a.put(K.Piece([(.095 * cos(u), .11 + .085 * sin(u), .008) for u in t], [tuple(range(12))], None, np.array(pr_uv("fan", [(.5 + .48 * cos(u), .5 + .48 * sin(u)) for u in t]))), "print", WHITE, 0, occ=.2)
        a.b(-.007, .007, -.13, .06, .002, .009, "#C2A25E")
    with a.at((-.10, -.10, 0), yaw=-.5):                                            # 小猪蚊香炉
        t = np.arange(10) * TAU / 10
        G = np.array([np.stack([q * np.cos(t), np.full(10, y), .085 + q * .92 * np.sin(t)], 1) for y, q in ((-.115, .058), (-.110, .070), (-.05, .088), (.03, .090), (.085, .070), (.105, .030))])
        a.put(skin(G, cap1=True, flip=True), "paint", "#F0E6D2", 0, smooth=True)
        a.put(K.Piece(G[0] * A3(.98, 1, 1) + A3(0, .004, 0), [tuple(range(10))]).box_uv(r), "paint", "#5A3E36", 0, occ=.2)
        a.tube([(.040 * cos(u) * (1 - u / 22), -.108, .080 + .040 * sin(u) * (1 - u / 22)) for u in np.linspace(0, 11, 16)], .005, "#5E9A54", "paint", n=3)
        for q in SIDES:
            a.put(K.Piece([(q * .022, -.062, .164), (q * .070, -.062, .148), (q * .045, -.030, .160), (q * .058, -.075, .196)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)] if q > 0 else [(1, 0, 3), (2, 1, 3), (0, 2, 3)]), "paint", "#E8D8C0", 0)
            a.orb(q * .048, -.088, .140, .008, col="#3A2C28", mat="paint", n=5, m=3)
            for y in (-.06, .05):
                a.turn([(.020, 0), (.018, .03)], q * .045, y, 0, "#F0E6D2", "paint", n=6)
    a.mark("seat", (.62, -.02, .44))
    a.mark("seat", (-.02, -.05, .44))
    a.mark("smoke", (-.13, -.21, .12))
    tuft(a, .52, .16, 0, .08, 8)
    tuft(a, -.62, -.16, 0, .07, 7)
    a.col(-.78, .78, -.21, .21, .45)
    snow_pad(s, rect(-.79, .79, -.22, .22, .04), .436, .11, .03, .035, step=.32, inner=(.6,), seed=1, lump=.25)
    snow_dome(s, (-.42, -.02, .52), (.13, .11, .06), .07, 1.2, 9, seed=2)
    snow_dome(s, (.18, .04, .52), (.11, .11, .06), .06, 1.2, 9, seed=3)


@item(1.75, .75, name="BinSet")
def BinSet(a, s):
    """分类垃圾：一蓝一灰两只带盖桶、装瓶罐的回收筐、捆好的报纸纸箱，边上一把铁簸箕。"""
    r = a.rng
    for x, y, col, lid, h in ((-.58, .06, "#5F8FA6", "#4F7A90", .62), (-.14, .10, "#8E9A94", "#76827C", .56)):
        a.turn([(.165, 0), (.180, .04), (.205, h - .05), (.222, h - .045), (.222, h)], x, y, 0, col, "paint", n=12, k=np.repeat([.80, .9, 1, 1.02, 1.05], 12))
        a.turn([(.232, h - .012), (.235, h + .025), (.200, h + .060), (.07, h + .085), (.001, h + .088)], x, y, 0, lid, "paint", n=12, rot=(0, 0, .1))
        a.tube([(x - .06, y, h + .075), (x - .05, y, h + .115), (x + .05, y, h + .115), (x + .06, y, h + .075)], .010, lid, "paint", n=5)
        for q in SIDES:
            a.B(x + q * .225 - .018, x + q * .225 + .018, y - .05, y + .05, h - .13, h - .085, lid, "paint", b=.005)
        a.slab(x - .07, x + .07, y - .212, y - .19, h * .42, h * .42 + .11, "#F1ECDF", "paint", b=.003)
        a.pic(("can", "bottle")[x > -.3], [(x - .05, y - .2135, h * .42 + .008), (x + .05, y - .2135, h * .42 + .008), (x + .05, y - .2135, h * .42 + .102), (x - .05, y - .2135, h * .42 + .102)])
    with a.at((.32, .02, 0), yaw=.06):                                             # 黄色回收筐
        CO = "#E2B23E"
        X, Y, H = .21, .16, .26
        for x0, x1, y0, y1 in ((-X, X, -Y, -Y + .014), (-X, X, Y - .014, Y), (-X, -X + .014, -Y, Y), (X - .014, X, -Y, Y)):
            a.b(x0, x1, y0, y1, 0, .09, CO, "paint", wear=.4)
            a.B(x0, x1, y0, y1, H - .055, H, CO, "paint", b=.004)
            a.b(x0, x1, y0, y1, .125, .160, CO, "paint", wear=.3)
        for x in np.linspace(-X + .008, X - .008, 6):
            for y in (-Y + .007, Y - .007):
                a.b(x - .010, x + .010, y - .007, y + .007, .08, H - .04, CO, "paint", skip="tb")
        a.b(-X, X, -Y, Y, .004, .012, "#B98F30", "paint", skip="b")
        for i in range(8):
            x, y = -.14 + (i % 4) * .092, -.07 + .135 * (i // 4)
            R7.bottle(a, x, y, .012, .032, r.uniform(.27, .33), ("#6E8F62", "#A9683E", "#8FB7BC", "#6E8F62", "#D9D3C2", "#A9683E")[i % 6], n=6)
    with a.at((.70, .04, 0), yaw=-.12):                                             # 捆好的报纸
        z = 0
        for i in range(4):
            h = .052 + .012 * (i % 2)
            dx = r.normal(0, .008)
            a.B(-.150 + dx, .150 + dx, -.105, .105, z, z + h - .003, ("#D9D3C2", "#CFC8B5", "#E0DBCC", "#C9C2AE")[i], "paint", b=.004, j=.03)
            z += h
        a.pic("news", [(-.148, -.104, z + .001), (.148, -.104, z + .001), (.148, .104, z + .001), (-.148, .104, z + .001)])
        for p0, p1 in (((-.155, 0), (.155, 0)), ((0, -.110), (0, .110))):
            (x0, y0), (x1, y1) = p0, p1
            a.tube([(x0, y0, 0), (x0, y0, z + .004), (x1, y1, z + .004), (x1, y1, 0)], .0055, "#F6F0DC", "paint", n=4, caps=False)
        for q in SIDES:
            a.tube([(0, 0, z + .006), (q * .045, .025, z + .030), (q * .055, -.02, z + .012), (0, 0, z + .008)], .0045, "#F6F0DC", "paint", n=3, caps=False)
    with a.at((.70, .27, 0), R=K.rot(-.12, 0, -.05)):                               # 压扁的纸箱靠着
        for i in range(2):
            a.B(-.22 + .03 * i, .20 + .03 * i, -.02 + i * .022, -.004 + i * .022, 0, .42 + .05 * i, ("#C49A66", "#B88E5A")[i], "paint", b=.003)
        a.pic("crate", [(-.14, -.0215, .14), (.12, -.0215, .14), (.12, -.0215, .28), (-.14, -.0215, .28)])
    for x, y in ((-.78, -.14), (.08, -.14), (.52, -.16)):
        tuft(a, x, y, 0, .06, 7)
    a.col(-.80, .10, -.16, .32, .66)
    a.col(.10, .88, -.16, .30, .32)
    for x, y, h in ((-.58, .06, .62), (-.14, .10, .56)):
        snow_dome(s, (x, y, h + .01), (.235, .235, .08), .095, 1.40, 12, seed=int(h * 100), ragged=.05)
    snow_pad(s, rect(.10, .54, -.13, .17, .05), .245, .085, .015, .02, step=0, inner=(.5,), seed=4, lump=.3)
    snow_pad(s, rect(.545, .855, -.075, .150, .03), .235, .07, .02, .025, step=0, inner=(.5,), seed=5)


def carp(a, x, z, L, R, back, belly, fin, eye="#F2C445"):
    """鲤鱼旗一条：口圈挂在杆上，身子鼓着风往 +X 飘，尾巴分叉。鳞在贴图里，颜色在顶点上。"""
    n, m = 10, 9
    u = np.linspace(0, 1, m)
    w = R * np.interp(u, [0, .12, .35, .65, .85, .93, 1.0], [.92, 1.12, 1.18, .84, .46, .56, .80])
    fl = np.interp(u, [0, .75, .88, 1.0], [1.0, .92, .40, .16])
    t = np.arange(n + 1) * TAU / n - pi / 2
    cx, cz = L * u, -.10 * L * u ** 1.4 + .055 * L * np.sin(u * 5.5)
    cy = .05 * L * np.sin(u * 4.2 + 1) * u
    G = np.array([np.stack([np.full(n + 1, x + q), cy_ + ww * f * np.cos(t), z + zz + ww * np.sin(t)], 1) for q, zz, cy_, ww, f in zip(cx, cz, cy, w, fl)])
    p = skin(G, wrap=False)
    U, V_ = np.meshgrid(u, np.abs(np.linspace(-1, 1, n + 1)), indexing="ij")
    st = np.stack([.02 + .96 * (1 - U.ravel()), .04 + .92 * V_.ravel()], 1)
    p.uv = np.array(pr_uv("koi", [st[i] for f in p.F for i in f]))
    h = (np.sin(t)[None] * np.ones((m, 1))).ravel()
    k = smooth(-.55, .05, h)[:, None]
    c = lin(belly) * (1 - k) + lin(back) * k
    uu = np.repeat(u, n + 1)
    c = np.where((uu < .16)[:, None], lin("#F6F0DC") * .4 + c * .6, c)
    sw = np.clip(.10 + .55 * uu ** 1.3, 0, .8) * (uu > .01)
    a.put(p, "print", WHITE, 0, k=c, smooth=True, sway=sw, occ=.25)
    N = np.linalg.norm
    for q in SIDES:                                                           # 眼睛和胸鳍
        i = 1
        c0 = A3(x + cx[i] + .02 * L, cy[i] + q * w[i] * fl[i] * .93, z + cz[i] + w[i] * .34)
        for rr, col, d in ((.36, "#FBF8EF", .006), (.26, eye, .010), (.17, "#2E2A28", .014)):
            t2 = np.arange(9) * TAU / 9
            V = np.stack([c0[0] + rr * w[i] * np.cos(t2), np.full(9, c0[1] + q * d), c0[2] + rr * w[i] * np.sin(t2)], 1)
            a.paint(K.Piece(V, [tuple(range(9)) if q < 0 else tuple(range(8, -1, -1))]), lin(col), "cloth", sway=.16, occ=.1)
        b = A3(x + .30 * L, cy[2] + q * w[2] * fl[2] * .98, z - .03 * L - w[2] * .25)
        V = [b, b + A3(.10 * L, q * .02, -.02 * L), b + A3(.16 * L, q * .10 * L, -.13 * L), b + A3(.03 * L, q * .06 * L, -.07 * L)]
        a.paint(K.Piece(V, [(0, 1, 2, 3)]), lin(fin), "cloth", sway=[.2, .24, .32, .26], occ=.1)
    e = G[-1]
    c1, wd = e.mean(0), w[-1]
    for q in SIDES:                                                           # 尾鳍两叉
        V = [c1 + A3(-.02 * L, 0, 0), c1 + A3(0, 0, q * wd), c1 + A3(.15 * L, .02, q * wd * 1.9), c1 + A3(.07 * L, 0, 0)]
        a.paint(K.Piece(V, [(0, 1, 2, 3)]), lin(back) * A3(.9, .9, .9), "cloth", sway=[.60, .62, .78, .64], occ=.1)
    b = A3(x + .34 * L, cy[3], z + cz[3] + w[3] * .95)
    V = [b, b + A3(.22 * L, 0, -.02 * L), b + A3(.19 * L, .01, .06 * L), b + A3(.04 * L, 0, .07 * L)]
    a.paint(K.Piece(V, [(0, 1, 2, 3)]), lin(fin), "cloth", sway=[.24, .36, .38, .28], occ=.1)
    a.tube([(0, 0, z + R * .9 + .10), (x * .5, 0, z + R * .5 + .03), (x, 0, z + R * .85)], .006, "#F6F0DC", "paint", n=3, caps=False)
    a.tube([(0, 0, z + R * .9 + .10), (x * .6, 0, z - R * .2), (x, 0, z - R * .85)], .006, "#F6F0DC", "paint", n=3, caps=False)


@item(3.8, .8, solid=0, name="Koinobori")
def Koinobori(a, s):
    """鲤鱼旗：七米杆，顶上金球和风车，五色吹流，黑、红、蓝三条鲤鱼。旗朝 +X 飘。"""
    r = a.rng
    a.put(T.cbox(r, -.20, .20, -.20, .20, -.15, .16, .02, .003), "stone", "#BDB9AF", .03)
    a.tube([(0, 0, .1), (0, 0, 3.5), (0, 0, 6.72)], [.050, .042, .030], "#D9DCD6", "metal", n=8)
    for z in (1.0, 3.5):
        a.turn([(.052, 0), (.056, .02), (.052, .06)], 0, 0, z, "#9FA6A4", "metal", n=8)
    a.put(R7.ball(.085, None, None, 9, 6).move(0, 0, 6.90), "paint", "#E8B83C", 0, smooth=True)
    for k in range(8):                                                        # 矢车
        t = k * TAU / 8
        d = A3(0, cos(t), sin(t))
        e = A3(0, -sin(t), cos(t))
        c = A3(.05, 0, 6.72)
        a.bar(c, c + d * .26, .010, col="#E8E2D2", mat="paint")
        V = [c + d * .13, c + d * .28 + e * .055, c + d * .24, c + d * .28 - e * .055]
        a.paint(K.Piece(V, [(0, 1, 2), (0, 2, 3)]), lin(("#D8503E", "#E8B83C")[k % 2]), "cloth", occ=.1)
    a.tube([(.02, 0, 6.72), (.09, 0, 6.72)], .022, "#E8B83C", "paint", n=7)
    # 吹流：五色飘带
    n = 10
    t = np.arange(n + 1) * TAU / n
    G = np.array([np.stack([np.full(n + 1, .22 + q), .17 * np.cos(t), 6.28 + .17 * np.sin(t) + dz], 1) for q, dz in ((0, 0), (.24, .015), (.46, .01))])
    a.put(skin(G, wrap=False), "cloth", "#F6F0DC", 0, smooth=True, sway=np.repeat([.02, .10, .16], n + 1), occ=.3)
    for i in range(10):
        t0 = (i + .5) * TAU / 10
        P = []
        for q in np.linspace(0, 1, 5):
            c = A3(.68 + 1.25 * q, .17 * cos(t0) * (1 - .3 * q) + .06 * sin(q * 6 + i), 6.29 + .17 * sin(t0) * (1 - .2 * q) - .16 * q ** 1.4 + .05 * sin(q * 5 + i * 1.3))
            e = A3(0, -sin(t0), cos(t0)) * .050
            P.append([c - e, c + e])
        a.put(skin(np.array(P), wrap=False), "cloth", ("#D8503E", "#F0BE48", "#5E9A54", "#4E7FB0", "#F6F0DC")[i % 5], 0, smooth=True, sway=np.repeat(np.linspace(.16, .75, 5), 2), occ=.2)
    a.tube([(0, 0, 6.50), (.22, 0, 6.44)], .006, "#F6F0DC", "paint", n=3, caps=False)
    a.tube([(0, 0, 6.50), (.22, 0, 6.12)], .006, "#F6F0DC", "paint", n=3, caps=False)
    carp(a, .22, 5.36, 3.00, .290, "#45464E", "#F6F0E2", "#8E8E98")
    carp(a, .20, 4.42, 2.50, .245, "#D24A3C", "#FBF0E2", "#F0BE48")
    carp(a, .18, 3.64, 2.00, .205, "#4A7FB8", "#F4F4EE", "#A9C9E0")
    a.tube([(.035, -.02, 6.6), (.05, -.05, 3.4), (.04, -.055, 1.2)], .006, "#E8E2D2", "paint", n=3, caps=False)
    a.bar((.02, -.075, 1.12), (.08, -.075, 1.28), .022, col="#8E9694", mat="metal")
    tuft(a, .20, -.22, 0, .08, 8)
    tuft(a, -.22, .12, 0, .08, 7)
    a.col(-.12, .12, -.12, .12, 6.7)
    snow_pad(s, rect(-.20, .20, -.20, .20, .03), .158, .09, .03, .03, step=0, inner=(.5,))


@item(1.35, .6, name="ToolLean")
def ToolLean(a, s):
    """靠墙的一溜家什：木梯、铁锹、锄头、竹扫帚，地上一双雨靴。背后（+Y 0.28 米处）要有墙。"""
    r = a.rng
    Y1 = .24
    ln = lambda x0, z, H, x1=None, y0=-.12: A3(x0 + ((x1 if x1 is not None else x0) - x0) * z / H, y0 + (Y1 - y0) * z / H, z)
    for q in (0, 1):                                                          # 梯子
        a.beam(ln(-.58 + q * .34, 0, 2.15, -.54 + q * .27, -.28), ln(-.58 + q * .34, 2.15, 2.15, -.54 + q * .27, -.28), .035, .060, "#B08A60", b=.008, up=(0, 1, .2))
    for i in range(6):
        z = .28 + i * .34
        a.tube([ln(-.58, z, 2.15, -.54, -.28), ln(-.24, z, 2.15, -.27, -.28)], .016, ("#A67F55", "#BA946A")[i % 2], "wood", n=6)
    p0, p1 = ln(.02, .30, 1.35, .06), ln(.02, 1.22, 1.35, .06)                     # 铁锹
    a.tube([p0, p1], .015, "#B98F5C", "wood", n=6)
    a.tube([p1 + A3(-.055, .005, .07), p1 + A3(-.05, 0, .01), p1 + A3(.05, 0, .01), p1 + A3(.055, .005, .07)], .010, "#A67F55", "wood", n=5)
    a.bar(p1 + A3(-.06, .006, .072), p1 + A3(.06, .006, .072), .022, col="#A67F55")
    G = K.sheet(lambda u, v: np.stack([.02 + (u - .5) * .20 * np.interp(v, [0, .3, 1], [.25, .92, 1.0]), -.125 + .085 * v + .030 * (2 * u - 1) ** 2 - .02, .01 + .30 * v], 1), 4, 4)
    a.put(G, "metal", "#8E9694", 0, smooth=True, k=np.repeat([1.25, 1.1, .95, .9, .85], 5), occ=.4)
    a.put(K.Piece(G.V + A3(0, .004, 0), [f[::-1] for f in G.F], None, G.uv), "metal", "#7E8684", 0, smooth=True, occ=.4)
    p0, p1 = ln(.28, .03, 1.45, .24), ln(.28, 1.45, 1.45, .24)                      # 锄头
    a.tube([p0, p1], .014, "#C49A66", "wood", n=6)
    a.put(PG.loft([[(x, y, z) for x, z in ((.215, .02), (.345, .02), (.32, .10), (.24, .10))] for y in (-.215, -.205)]), "metal", "#8E9694", 0)
    a.tube([p0 + A3(0, 0, .03), (.28, -.19, .08)], .012, "#7E8684", "metal", n=5)
    broom(a, (.52, -.14, .015), (.50, .235, 1.42), .12)
    for q, yaw in ((-.055, .10), (.055, -.12)):                                     # 雨靴
        with a.at((-.41 + q, -.02, 0), yaw=yaw):
            t = np.arange(8) * TAU / 8
            G = np.array([np.stack([w * np.cos(t), y + d * np.sin(t), np.full(8, z)], 1) for w, d, y, z in ((.040, .085, -.03, 0), (.043, .088, -.03, .03), (.040, .070, -.012, .07), (.038, .042, .020, .12), (.044, .050, .022, .25))])
            a.put(skin(G), "paint", "#E0B040", 0, smooth=True)
            a.put(skin(np.array([G[-1], G[-1] * A3(.85, 1, 1) - A3(0, 0, .04)])), "paint", "#7E6228", 0, smooth=True)
            a.put(skin(np.array([G[0] * A3(1.10, 1.0, 1), G[1] * A3(1.10, 1.02, 1) - A3(0, 0, .012)])), "paint", "#8E5A34", 0)
    for x in (-.66, .12, .62):
        tuft(a, x, -.10, 0, .07, 8)
    a.col(-.62, .62, -.18, .28, 1.4)
    for i in range(6):
        z = .28 + i * .34
        p, q = ln(-.56, z, 2.15, -.525, -.28), ln(-.26, z, 2.15, -.285, -.28)
        snow_strip(s, [p + (q - p) * t + UP * .010 for t in np.linspace(0, 1, 4)], .014, .030, .008, .008, seed=i)


# ============================================================================ 四、冬天的东西
def snowball(s, c, r, n=12, m=7, lump=.035, low=-1.45, seed=0, sq=1.0):
    """一只滚出来的雪球：不太圆，底下压扁一点。"""
    f = np.random.default_rng(seed + 31)
    c, r = A3(*c), A3(*np.broadcast_to(r, 3))
    ph, th = np.linspace(low, 1.42, m), np.arange(n) * TAU / n + f.uniform(0, 1)
    D = np.stack([np.stack([np.cos(p) * np.cos(th), np.cos(p) * np.sin(th), np.full(n, np.sin(p))], 1) for p in ph])
    q = 1 + lump * (np.sin(D[..., 0] * 5 + f.uniform(0, 6)) * np.sin(D[..., 2] * 4 + f.uniform(0, 6)) + .6 * np.sin(D[..., 1] * 7 + f.uniform(0, 6))) + f.normal(0, lump * .25, D.shape[:2])
    p = skin(c + D * q[..., None] * r)
    k = len(p.V)
    p.V = np.vstack([p.V, [c + UP * r[2] * 1.01]])
    p.F += [((m - 1) * n + i, (m - 1) * n + (i + 1) % n, k) for i in range(n)]
    p.uv = None
    s.put(p, "snow", smooth=True, sway=0)


def on_ball(c, r, dx, dz, out=0.0):
    """雪球正面（-Y）上的点。"""
    return A3(c[0] + dx, c[1] - math.sqrt(max(r * r - dx * dx - dz * dz, 0)) - out, c[2] + dz)


def carrot(a, p, d, L=.20, r=.028):
    p, d = A3(*p), unit(A3(*d))
    a.paint(K.tube([p - d * .02, p + d * L * .35, p + d * L * .75, p + d * L], [r, r * .86, r * .45, .003], 7, caps=False), np.repeat(lin(["#D9722E", "#EE8A3C", "#F09A48", "#E8812E"]), 7, 0), smooth=True)


@item(solid=1, name="WINTER_Snowman")
def WINTER_Snowman(a, s):
    """两球雪人：胡萝卜鼻、木炭眼、红围巾、铁皮桶当帽子，树枝手套着毛线手套。"""
    r = a.rng
    s = a
    snowball(s, (0, 0, .42), (.50, .48, .45), 15, 7, seed=1)
    snowball(s, (.01, -.02, 1.06), (.345, .335, .33), 13, 7, seed=2)
    snow_pad(s, oval(0, 0, .60, .57, 14), -.01, .13, .06, .02, step=0, inner=(.6,), seed=4, lump=.4)
    carrot(a, (.01, -.335, 1.06), (.05, -1, -.06), .25, .034)
    hc, bc = (.01, -.02, 1.06), (0, 0, .42)
    for q in SIDES:
        a.orb(*on_ball(hc, .337, q * .115, .09), .034, .020, .038, "#3A3634", "paint", n=8, m=5)
    for i in range(7):                                                        # 弯弯的嘴
        t = -pi / 2 + (i - 3) * .27
        a.orb(*on_ball(hc, .336, .175 * cos(t), -.005 + .135 * sin(t)), .017, .012, .017, "#3A3634", "paint", n=6, m=3)
    for z, c in ((.21, "#4E7FB0"), (.03, "#E8B83C"), (-.15, "#C2453A")):
        a.orb(*on_ball(bc, .475, 0, z), .034, .016, .034, c, "paint", n=8, m=4)
    t = np.linspace(0, TAU, 17)                                                # 围巾
    G = np.array([[(.01 + (.285 + w) * cos(u), -.01 + (.275 + w) * sin(u), .775 + h + .012 * sin(u * 3)) for w, h in ((.0, -.055), (.035, -.045), (.045, .0), (.035, .050), (.0, .058))] for u in t])
    st = np.repeat(np.where((np.arange(17) // 2) % 2, 1.0, .0), 5)[:, None]
    a.paint(skin(G, wrap=False, flip=True), lin("#C2453A") * (1 - st * .0) + 0 * st, "cloth", smooth=True)
    for q, L, y in ((.10, .40, -.335), (.18, .32, -.325)):
        G = np.array([[(q + w + .02 * sin(v * 5), y - .05 - .03 * sin(v * 3) - .04 * min(1, v * 3) * (1 - v), .76 - L * v) for w in (-.055, .055)] for v in np.linspace(0, 1, 7)])
        c = np.repeat(np.where(np.arange(7)[:, None] % 6 < 4, lin("#C2453A"), lin("#F4EBD8")), 2, 0)
        a.paint(skin(G, wrap=False, flip=True), c, "cloth", smooth=True, sway=np.repeat(np.linspace(0, .10, 7), 2))
        for k in range(5):
            x = q - .045 + k * .0225 + .02 * sin(5)
            a.bar((x, y - .05 - .03 * sin(3), .76 - L), (x, y - .055 - .03 * sin(3), .71 - L), .010, col="#F4EBD8", mat="cloth", caps=False, sway=.12)
    with a.at((.03, .0, 1.345), R=K.rot(.05, .16, .3)):                            # 桶帽
        a.turn([(.225, 0), (.228, .012), (.205, .014), (.165, .235), (.158, .240), (.001, .238)], 0, 0, 0, "#8FA9AE", "metal", n=14)
        for z in (.05, .19):
            a.tube([((.200 - z * .17) * cos(u), (.200 - z * .17) * sin(u), z) for u in np.linspace(0, TAU, 13)], .006, "#7E989E", "metal", n=3, caps=False)
        a.tube([(-.205, 0, .03), (-.16, -.16, -.02), (0, -.245, -.05), (.16, -.16, -.02), (.205, 0, .03)], .006, "#6E8288", "metal", n=4)
        snow_dome(s, (0, 0, .225), (.15, .15, .02), .05, 1.35, 9, seed=5)
    for q in SIDES:                                                           # 树枝手
        P = [(q * .36, -.05, .74), (q * .60, -.12, .86), (q * .80, -.16, 1.04 if q > 0 else .92)]
        limb(a, P, .020, .012, "#7E6050", 5)
        limb(a, [P[1], A3(*P[1]) + A3(q * .10, .02, .14)], .010, .004, "#7E6050", 4)
        e = A3(*P[-1])
        a.orb(*(e + A3(q * .03, 0, .045)), .058, .038, .070, "#4E7FB0", "cloth", n=8, m=5)
        a.orb(*(e + A3(-q * .035, -.01, .025)), .022, .020, .032, "#4E7FB0", "cloth", n=6, m=4)
        a.tube([e + A3(-q * .015, 0, -.015), e + A3(q * .005, 0, .008)], [.040, .044], "#F4EBD8", "cloth", n=7)
    a.col(-.46, .46, -.44, .44, 1.45)


@item(solid=1, name="WINTER_SnowmanS")
def WINTER_SnowmanS(a, s):
    """小雪人一家三口，排在木台上：南天竹叶、栗子壳帽、毛线帽。"""
    r = a.rng
    s = a
    for y in (-.11, .11):
        a.beam((-.52, y, .285), (.52, y, .285), .20, .035, ("#A88B69", "#9A7E5E")[y > 0], segs=2)
    for x in (-.40, .40):
        a.beam((x, -.19, .245), (x, .19, .245), .06, .045, "#80674C")
        for y in (-.15, .15):
            a.beam((x, y, .24), (x, y, -.02), .055, .055, "#80674C", up=(0, 1, 0))
    snow_pad(s, rect(-.52, .52, -.21, .21, .04), .302, .045, .025, .03, step=.26, inner=(.6,), seed=1, lump=.3)
    for i, (x, k) in enumerate(((-.30, 1.18), (.03, 1.0), (.31, .74))):
        z = .33
        with a.at((x, -.01, z)):
            snowball(s, (0, 0, .105 * k), (.130 * k, .125 * k, .115 * k), 10, 5, seed=10 + i)
            snowball(s, (0, -.005, .285 * k), (.093 * k, .090 * k, .088 * k), 9, 5, seed=20 + i)
            carrot(a, (0, -.086 * k, .285 * k), (.1, -1, 0), .065 * k, .012 * k)
            for q in SIDES:
                a.orb(q * .032 * k, -.082 * k, .313 * k, .009 * k, col="#3A3634", mat="paint", n=5, m=3)
                limb(a, [(q * .10 * k, -.02, .15 * k), (q * .17 * k, -.03, .20 * k), (q * .215 * k, -.03, .27 * k)], .006, .003, "#7E6050", 3)
            for j in range(2):
                a.orb(0, -.122 * k + .006 * j, (.15 - .06 * j) * k, .009 * k, col=("#C2453A", "#4E7FB0", "#E8B83C")[i], mat="paint", n=5, m=3)
            if i == 0:                                                         # 爸爸：斗笠
                a.turn([(.125 * k, 0), (.122 * k, .006), (.06 * k, .050 * k), (.002, .078 * k)], 0, 0, .335 * k, "#C9A45A", "wood", n=10)
                snow_dome(s, (0, 0, .345 * k), (.10 * k, .10 * k, .06 * k), .022, 1.1, 8, seed=3)
            elif i == 1:                                                       # 妈妈：毛线帽
                a.put(K.lathe([(.082, .0), (.088, .022), (.074, .055), (.040, .085), (.004, .096)], 9).move(0, 0, .325), "cloth", "#C2453A", 0, smooth=True)
                a.tube([(.088 * cos(u), .088 * sin(u), .334) for u in np.linspace(0, TAU, 11)], .013, "#F4EBD8", "cloth", n=5, caps=False)
                a.orb(0, 0, .430, .022, col="#F4EBD8", mat="cloth", n=7, m=4)
            else:                                                             # 孩子：两片叶子
                leaves(a, np.array([(-.022, 0, .372 * k), (.022, 0, .372 * k)]), (0, -1, .3), .075, pick(r, ["#6BA046", "#86B455"], 2), .5, 0, ax=np.array([(-.6, 0, 1), (.6, 0, 1)]), shape="leaf", face=.05)
            t = np.linspace(0, TAU, 11)
            a.tube([(.080 * k * cos(u), -.004 + .078 * k * sin(u), .203 * k) for u in t], .015 * k, ("#4E7FB0", "#F0BE48", "#5E9A54")[i], "cloth", n=4, caps=False)
            a.tube([(.03 * k, -.080 * k, .20 * k), (.045 * k, -.115 * k, .16 * k), (.05 * k, -.120 * k, .10 * k)], .013 * k, ("#4E7FB0", "#F0BE48", "#5E9A54")[i], "cloth", n=5)
    a.col(-.54, .54, -.21, .21, .72)


@item(solid=0, name="WINTER_SnowRabbit")
def WINTER_SnowRabbit(a, s):
    """雪兔一大一小：叶子当耳朵，南天竹红果当眼睛，蹲在朱漆圆盘上。"""
    r = a.rng
    s = a
    a.turn([(.150, 0), (.170, .012), (.205, .030), (.212, .034), (.200, .036), (.150, .020), (.001, .020)], 0, 0, 0, "#B0332C", "paint", n=16)
    for x, y, k, yaw, sd in ((-.045, .025, 1.0, .35, 1), (.095, -.055, .62, -.25, 2)):
        with a.at((x, y, .018), yaw=yaw):
            f = np.random.default_rng(sd)
            n = 14
            t = np.arange(n) * TAU / n
            G = []
            for ph in np.linspace(0, 1.35, 6):
                e = cos(ph)
                q = np.stack([.085 * e * np.cos(t) * (1 - .10 * np.sin(t)), (.125 * e) * np.sin(t) - .012 * sin(ph), .100 * sin(ph) * (1 + .10 * np.sin(-t)) + 0 * t], 1)
                G.append(q * k)
            p = skin(np.array(G))
            p.V = np.vstack([p.V, [A3(0, -.012, .1005) * k]])
            p.F += [(5 * n + i, 5 * n + (i + 1) % n, len(p.V) - 1) for i in range(n)]
            p.uv = None
            s.put(p, "snow", smooth=True)
            for q in SIDES:
                b = A3(q * .024, -.035, .096) * k
                leaves(a, (b + A3(q * .020, .036, .040) * k)[None], (0, -1, .6), .125 * k, lin("#6BA046"), .44, 0, ax=A3(q * .40, .72, .85)[None], shape="leaf", face=.02)
                a.orb(*(A3(q * .052, -.082, .052) * k), .0105 * k, col="#D8322E", mat="paint", n=6, m=4)
    leaves(a, np.array([(.12, .09, .032), (.15, .06, .034), (-.15, -.07, .034)]), UP, .06, pick(r, ["#6BA046", "#C8583C"], 3), .42, 0, face=.1)
    for x, y in ((.135, .085), (.150, .092), (.142, .072)):
        a.orb(x, y, .040, .009, col="#D8322E", mat="paint", n=5, m=3)


@item(3.0, 3.1, name="WINTER_Kamakura")
def WINTER_Kamakura(a, s):
    """雪屋：外径 3 米，门洞能弯腰走进去。里头铺草席和坐垫，小炉上烤着年糕，壁龛里点着蜡烛。门朝 -Y。"""
    r = a.rng
    s = a
    n = 16
    t = np.linspace(0, pi, n + 1)

    def arch(y, W, H, e=1.0, lump=0.0, sd=0):
        x = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e
        z = np.sin(t) ** e
        q = 1 + lump * (np.sin(t * 5 + y * 4 + sd) * .6 + np.sin(t * 9 - y * 7 + sd) * .4)
        return np.stack([W * q * x, np.full(n + 1, y), H * q * z - .02], 1)
    outer = [arch(-1.42, .43, 1.20, .72), arch(-1.52, .52, 1.30, .76), arch(-1.50, .66, 1.42, .82), arch(-1.32, .88, 1.52, .92, .02), arch(-.95, 1.22, 1.66, 1, .025), arch(-.45, 1.45, 1.78, 1, .025), arch(.10, 1.52, 1.80, 1, .025),
             arch(.62, 1.39, 1.70, 1, .025), arch(1.05, 1.08, 1.42, 1, .025), arch(1.36, .68, .98, 1, .02), arch(1.52, .26, .40)]
    s.put(skin(np.array(outer), wrap=False, flip=False), "snow", smooth=True)
    s.put(K.Piece(outer[-1], [tuple(range(n + 1))[::-1]]), "snow", smooth=True)
    inner = [arch(-1.42, .43, 1.20, .72), arch(-1.02, .45, 1.20, .74), arch(-.86, .74, 1.30, .85), arch(-.40, 1.04, 1.44, 1), arch(.15, 1.10, 1.48, 1), arch(.65, .92, 1.34, 1), arch(.98, .55, .92, 1), arch(1.08, .16, .3)]
    s.put(skin(np.array(inner), wrap=False, flip=True), "snow", smooth=True)
    s.put(K.Piece(inner[-1], [tuple(range(n + 1))]), "snow", smooth=True)
    for i in range(15):                                                       # 屋脚堆的雪团
        u = -1.05 + (i + .5) * (TAU - .95) / 15
        k = r.uniform(.13, .24)
        snowball(s, (1.50 * cos(u), 1.50 * sin(u), .03), (k * 1.25, k, k * .72), 7, 3, .06, -.2, seed=i)
    s.put(K.Piece([(1.16 * cos(u), .06 + 1.06 * sin(u), .010) for u in np.arange(14) * TAU / 14], [tuple(range(14))]), "snow")      # 踩实的雪地
    s.put(K.Piece([(-.46, -1.50, .008), (.46, -1.50, .008), (.46, -.80, .008), (-.46, -.80, .008)], [(0, 1, 2, 3)]), "snow")
    G = K.sheet(lambda u, v: np.stack([(u - .5) * 1.62, -.62 + 1.42 * v, .022 + .004 * np.sin(u * 40)], 1), 6, 6)       # 草席
    a.put(G, "cloth", "#C9B878", 0, smooth=True, k=1 + .06 * np.sin(G.V[:, 1] * 31), occ=.3)
    for x, y, c, yaw in ((-.50, .02, "#B5483C", .2), (.50, .06, "#4A6E92", -.15)):       # 坐垫
        with a.at((x, y, .02), yaw=yaw):
            a.puff(-.23, .23, -.23, .23, 0, .085, c, "cloth", n=2, corner=.5)
        a.mark("seat", (x, y, .10), pi / 2 * (1 if x < 0 else -1))
    with a.at((0, .12, .02)):                                                   # 七轮小炉，铁网上两块年糕
        a.turn([(.105, 0), (.125, .03), (.140, .20), (.146, .215), (.120, .215), (.105, .16), (.001, .15)], 0, 0, 0, "#C9A184", "paint", n=14)
        a.put(K.Piece([(.108 * cos(u), .108 * sin(u), .175) for u in np.arange(10) * TAU / 10], [tuple(range(10))]), "lamp", WHITE, 0)
        for i in range(5):
            y = -.10 + i * .05
            w = math.sqrt(max(.148 ** 2 - y * y, 0))
            a.bar((-w, y, .222), (w, y, .222), .006, col="#4E4A48", mat="metal")
            a.bar((y, -w, .222), (y, w, .222), .006, col="#4E4A48", mat="metal")
        a.puff(-.075, -.015, -.045, .030, .226, .262, "#F8F2E2", "paint", n=1, corner=.4)
        a.puff(.010, .072, -.020, .055, .226, .272, "#F4E6C8", "paint", n=1, corner=.45)
    with a.at((.34, .52, .02)):                                                 # 小几：热茶和橘子
        a.B(-.17, .17, -.12, .12, .13, .155, "#8E5A3C", b=.006)
        for x in SIDES:
            a.B(x * .13 - .014, x * .13 + .014, -.10, .10, 0, .13, "#7E4E34", b=.004)
        R7.cup(a, -.09, -.03, .155, .030, .055, "#E9E4D6")
        for x, y, z in ((.05, .02, .155), (.105, .0, .155), (.078, .045, .155), (.078, .02, .195)):
            a.orb(x, y, z + .024, .029, .029, .024, "#EE8A3C", "paint", n=7, m=4)
    for x, y, z in ((-.80, .52, .62), (.80, .50, .62), (0, .985, .72)):               # 壁龛里的蜡烛
        d = unit(A3(-x, -(y - .2), 0))
        c = A3(x, y, z)
        snowball(s, c - UP * .055 + d * .02, (.15, .15, .055), 8, 3, .03, -1.2, seed=int(abs(x) * 10 + 3))
        a.turn([(.030, 0), (.030, .085), (.012, .092), (.001, .088)], *(c + d * .05), "#F4ECD8", "paint", n=8)
        a.turn([(.004, 0), (.016, .018), (.012, .040), (.001, .070)], *(c + d * .05 + UP * .092), WHITE, "lamp", n=6)
    a.mark("lantern", (0, .30, .85))
    a.mark("lantern", (0, .12, .30))
    a.mark("smoke", (0, .12, .30))
    a.mark("door", (0, -1.45, 0))
    # 门口一双雪靴
    for x, yaw, c in ((.60, .2, "#5A4438"), (.74, .05, "#5A4438")):
        with a.at((x, -1.74, 0), yaw=yaw):
            u = np.arange(8) * TAU / 8
            G = np.array([np.stack([w * np.cos(u), y + d * np.sin(u), np.full(8, z)], 1) for w, d, y, z in ((.045, .095, -.03, 0), (.047, .097, -.03, .04), (.043, .072, -.008, .09), (.043, .048, .020, .13), (.050, .056, .022, .24))])
            a.put(skin(G), "paint", c, 0, smooth=True)
            a.tube([(.052 * cos(q), .022 + .058 * sin(q), .235) for q in np.linspace(0, TAU, 9)], .016, "#EFE6D2", "cloth", n=5, caps=False)
    for q in SIDES:
        a.col(*sorted((q * 1.06, q * 1.52)), -.62, .72, 1.5)
        a.col(q * 1.10 - .40, q * 1.10 + .40, .98 - .19, .98 + .19, 1.3, yaw=-q * pi / 4)
        a.col(q * .92 - .42, q * .92 + .42, -1.06 - .20, -1.06 + .20, 1.5, yaw=q * .62)
    a.col(-.70, .70, 1.08, 1.50, 1.2)
    a.walks.append([[(-.42, -1.45, .02), (.42, -1.45, .02), (.42, -.86, .02), (-.42, -.86, .02)], [(-.95, -.86, .02), (.95, -.86, .02), (.95, .70, .02), (-.95, .70, .02)]])


@item(solid=1, name="WINTER_SnowLantern")
def WINTER_SnowLantern(a, s):
    """雪灯笼：雪球一圈圈往里收垒成小塔，缝里透出烛光。"""
    r = a.rng
    s = a
    z = .075
    for j, (n, R, k) in enumerate(((9, .285, .105), (8, .235, .098), (7, .180, .092), (5, .115, .088))):
        for i in range(n):
            t = (i + .5 * (j % 2)) * TAU / n + r.normal(0, .04)
            snowball(s, (R * cos(t), R * sin(t), z), (k, k, k * .94), 7, 4, .04, -1.1, seed=j * 10 + i)
        z += k * 1.50
    snowball(s, (0, 0, z + .005), (.095, .095, .090), 8, 5, .04, seed=77)
    snow_pad(s, oval(0, 0, .36, .35, 12), -.01, .07, .05, .02, step=0, inner=(.5,), seed=2)
    a.turn([(.075, 0), (.072, .16), (.030, .17), (.001, .165)], 0, 0, .05, "#F4ECD8", "paint", n=9)
    a.turn([(.06, 0), (.095, .06), (.085, .16), (.03, .25), (.001, .28)], 0, 0, .20, WHITE, "lamp", n=9)
    a.mark("lantern", (0, 0, .34))
    a.col(-.36, .36, -.36, .36, .7)


@item(solid=1, name="WINTER_ShovelPile")
def WINTER_ShovelPile(a, s):
    """路边铲起来的雪堆：大小雪团摞着，斜插一把铝雪铲。"""
    r = a.rng
    s = a
    for c, q, sd in (((-.18, .05, .02), (.72, .50, .56), 1), ((.42, -.04, .0), (.52, .42, .40), 2), ((-.62, -.06, -.02), (.40, .36, .32), 3), ((.10, -.22, .0), (.44, .30, .34), 4)):
        snowball(s, c, q, 13, 5, .055, -.12, seed=sd)
    for i in range(13):
        t = r.uniform(0, TAU)
        k = r.uniform(.055, .120)
        q = r.uniform(.55, 1.02)
        x, y = .90 * q * cos(t), .52 * q * sin(t)
        z = max(0, .50 * (1 - (x / .95) ** 2 - (y / .60) ** 2)) + k * .25
        snowball(s, (x, y, z), (k * 1.15, k, k * .82), 6, 4, .10, -.9, seed=i)
    d = unit(A3(.20, -.34, 1.0))                                                # 雪铲
    b = A3(.12, -.06, .42)
    with a.at(tuple(b), R=K.frame(d, (0, -1, .2)) @ K.rot(0, pi / 2, 0) @ K.rot(0, 0, pi)):
        G = K.sheet(lambda u, v: np.stack([(u - .5) * .40, .035 - .055 * (2 * u - 1) ** 2 * (.4 + .6 * (1 - v)) - .02 * np.cos(v * 2), -.24 + .42 * v], 1), 6, 4)
        a.put(G, "metal", "#B9C2C4", 0, smooth=True, occ=.4)
        a.put(K.Piece(G.V + A3(0, .006, 0), [f[::-1] for f in G.F], None, G.uv), "metal", "#A6B0B2", 0, smooth=True, occ=.4)
        a.b(-.20, .20, .0, .022, -.250, -.225, "#D8503E", "paint")
        a.tube([(0, .035, .02), (0, .040, .30), (0, .040, 1.02)], [.022, .017, .016], "#C49A66", "wood", n=6)
        a.tube([(0, .040, 1.0), (-.055, .040, 1.05), (-.06, .040, 1.115), (.06, .040, 1.115), (.055, .040, 1.05), (0, .040, 1.0)], .013, "#D8503E", "paint", n=5)
    a.col(-.85, .85, -.45, .48, .5)


@item(.55, 1.15, solid=0, name="WINTER_Sled")
def WINTER_Sled(a, s):
    """木雪橇：两根前端翘起的滑板包着铁皮，横条座面，红垫子，拖绳搭在雪上。前端朝 -Y。"""
    r = a.rng
    for q in SIDES:
        P = np.array([(q * .19, .52, .020), (q * .19, .10, .016), (q * .19, -.30, .018), (q * .19, -.45, .055), (q * .19, -.545, .150), (q * .19, -.560, .260), (q * .19, -.510, .320)])
        a.put(PG.loft(PG.along(P, (1, 0, 0), np.array([(-.016, -.016), (.016, -.016), (.016, .016), (-.016, .016)]))), "wood", "#B5814E", .03)
        a.put(PG.loft(PG.along(P[:5] - np.array([0, 0, .017]), (1, 0, 0), np.array([(-.003, -.018), (.003, -.018), (.003, .018), (-.003, .018)]))), "metal", "#9AA3A4", 0)
        for y in (.38, .02, -.30):
            a.beam((q * .19, y, .03), (q * .165, y, .205), .032, .028, "#A8764A", up=(0, 1, 0), b=.004)
        a.beam((q * .165, -.42, .215), (q * .165, .50, .215), .032, .030, "#A8764A", b=.005)
    for y in (.38, .02, -.30):
        a.beam((-.18, y, .195), (.18, y, .195), .035, .024, "#9A6C44", b=.004)
    for i in range(5):
        x = -.144 + i * .072
        a.beam((x, -.40, .241), (x, .50, .241), .056, .018, ("#C99A62", "#BD8D56", "#D3A66E")[i % 3], b=.004, segs=2)
    a.tube([(-.20, -.525, .305), (.20, -.525, .305)], .016, "#A8764A", "wood", n=6)
    a.puff(-.155, .155, .02, .46, .245, .325, "#B5483C", "cloth", n=2, corner=.42)
    for y in (.10, .38):
        a.tube([(-.165, y, .235), (-.158, y, .305), (0, y, .332), (.158, y, .305), (.165, y, .235)], .007, "#EFE3C8", "wood", n=4, caps=False)
    a.tube([(-.17, -.53, .305), (-.16, -.66, .18), (-.05, -.84, .035), (.10, -.90, .022), (.22, -.80, .022), (.20, -.64, .16), (.17, -.53, .305)], .009, "#C9AE7A", "wood", n=5, caps=False)
    a.tube([(-.04, -.850, .034), (.08, -.905, .034)], .019, "#B5483C", "paint", n=6)
    snow_dome(s, (0, .24, .305), (.13, .18, .02), .035, 1.35, 9, seed=1)
    for x in (-.144, .072):
        snow_strip(s, [(x, y, .250) for y in np.linspace(-.38, -.02, 4)], .024, .022, .005, .006, seed=2)


@item(solid=0, name="WINTER_Yukitsuri", bw=4.0, bd=3.0)
def WINTER_Yukitsuri(a, s):
    """雪吊：和 PineNiwaki 同原点套上。松树后面立一根高杆，草绳从杆顶伞骨一样放下来，系住每一层枝；杆顶扎着草结。"""
    r = a.rng
    top = A3(-.02, .10, 4.42)
    bamboo(a, (-.10, .16, -.1), (-.02, .10, 4.36), .036, "#C2AE66", .46, 7, r1=.026)
    for z, sx in ((.70, 0), (2.20, 0)):
        knot(a, (-.09 + z * .018, .15 - z * .014, z), .050, (0, 0, 1), "#7E5E3C", 2, w=.010, tail=.10)
    pads = [(A3(*c), A3(*q)) for c, q in PINE_PADS]
    ends = []
    for c, q in pads:                                                         # 每片云的外沿系两三根
        out = math.atan2(c[1], c[0]) if np.hypot(c[0], c[1]) > .2 else None
        for e in ((-.75, .0, .75) if out is not None else (0, 2.1, 4.2)):
            t = (out or 0) + e
            ends.append(c + A3(cos(t) * q[0] * .96, sin(t) * q[1] * .96, .02))
    for i in range(9):                                                        # 几根放到底，系在低处的竹圈上
        t = i * TAU / 9 + .2
        ends.append(A3(.12 + 1.62 * cos(t), 1.18 * sin(t), .62))
    for p in ends:
        q = p + (top - p) * .5 - UP * .015
        a.put(K.tube([top - UP * .05, q, p], [.0085, .0075, .0075], 3, caps=False), "wood", ("#D9BC80", "#CDAE70", "#E0C68E")[int(r.integers(3))], 0, smooth=True, occ=.3)
        a.bar(p - UP * .014, p + UP * .014, .026, col="#B08A50", mat="wood", caps=False)
    t = np.linspace(0, TAU, 28)
    a.put(K.tube(np.stack([.12 + 1.62 * np.cos(t), 1.18 * np.sin(t), np.full(28, .62)], 1), .014, 4, caps=False), "wood", "#B9A764", 0, smooth=True)
    for i in range(3):                                                        # 竹圈的脚
        u = i * TAU / 3 + .9
        a.tube([(.12 + 1.62 * cos(u), 1.18 * sin(u), .62), (.12 + 1.66 * cos(u), 1.21 * sin(u), -.08)], .013, "#AFA062", "wood", n=4)
    G = [(.050, -.16), (.075, -.08), (.040, .0), (.062, .07), (.085, .14), (.030, .20), (.010, .30), (.002, .34)]         # 草结顶饰
    a.turn(G, *top, "#D3B26A", "wood", n=9)
    for z, q in ((-.01, .046), (.0, .046), (.185, .040)):
        a.tube([(top[0] + q * cos(u), top[1] + q * sin(u), top[2] + z) for u in np.linspace(0, TAU, 9)], .008, "#8E3B30", "wood", n=4, caps=False)
    n = 14
    u = r.uniform(0, TAU, n)
    grass(a, top + UP * .13 + np.stack([.05 * np.cos(u), .05 * np.sin(u), 0 * u], 1), r.uniform(.14, .22, n), .012, pick(r, ["#D9BC80", "#C9A45A"], n), .9, .01, np.stack([np.cos(u), np.sin(u), 0 * u], 1), tone=(.9, 1.1))
    snow_dome(s, top + UP * .10, (.09, .09, .05), .07, 1.2, 8, seed=1)


# ============================================================================ 检查：摆一座院子
def frost(mats):
    """检查图里假装页面的积雪着色：朝上的面变白。只改 Blender 里的节点，不影响导出。"""
    for m in mats:
        if m.name == "MAT_M8_Snow" or not m.use_nodes:
            continue
        t = m.node_tree
        em = [q for q in t.nodes if q.type == "EMISSION"]
        if not em:
            continue
        nt, en = K.B.NT.__new__(K.B.NT), em[0].name                             # 不走构造函数：它会把节点清空
        nt.t, nt.x = t, 0
        src = em[0].inputs["Color"].links[0].from_socket if em[0].inputs["Color"].links else None
        if src is None:
            continue
        g = nt.node("ShaderNodeSeparateXYZ")
        nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
        lit = nt.mix(nt.smooth(K.raw_light(nt), .42, 1.30), (.52, .60, .76, 1), (.93, .95, .98, 1))
        nt.link(nt.mix(nt.math("MULTIPLY", nt.smooth(g.outputs[2], .45, .80), .92), src, lit), t.nodes[en].inputs["Color"])


def yard_scene(kind, coll):
    """HouseB 配一圈围墙、院门、小径、松树、花圃、晾衣架。"""
    global M
    snow = kind == "winter"
    keep = T.M, T.LIT
    T.M, T.LIT = T.Mats(), ("glass", "signlit", "lamp", "head", "tail", "sigR", "sigY", "sigG", "pane", "sign")
    town = K.ensure_coll("CHK_House")
    T.jtown(town, ["HouseB"])
    house = bpy.data.objects["HouseB"]
    house.location = (0, 1.6, 0)
    T.M, T.LIT = keep
    src = {o.name: o for o in coll.objects if o.type == "MESH"}
    for o in coll.objects:
        o.hide_render = True
    for o in town.objects:
        o.hide_render = o != house
    sc = K.ensure_coll("CHK_Yard")

    def put(n, x, y, yaw=0.0, z=0.0, k=1.0):
        for q in (n, n + "_snow") if snow else (n,):
            if q in src:
                o = bpy.data.objects.new("CHK_" + q, src[q].data)
                o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, yaw), (k, k, k)
                sc.objects.link(o)
    h = pi / 2
    F, XL, XR = -6.6, -7.2, 7.0
    for x in (-6.2, -4.2, -2.2, -.2):
        put("TileWall", x + .15, F)
    put("GateWood", 1.95, F)
    for x in (3.95, 5.95):
        put("TileWall", x, F)
    put("TileWall_end", XL + .1, F)
    put("TileWall_end", XR, F)
    for i in range(6):
        put("BambooFence", XL, F + 1.2 + 2 * i, -h)
        put(("HedgeCamellia", "HedgeBox")[i > 2], XR, F + 1.2 + 2 * i, h)
    for y in (-5.35, -3.35):
        put("PavingSlab", 1.95, y, h)
    for i, (x, y, w) in enumerate(((.05, -3.95, .15), (-1.95, -3.75, .05))):
        put("SteppingStones", x - .15, y, w)
    put("PineNiwaki", -4.35, -3.75, .2)
    put("StoneLantern", -2.35, -5.05, .3)
    put("Tsukubai", -1.35, -4.85, -.2)
    put("FernRock", -5.9, -5.35, .4)
    for x, y, n, k in ((-3.3, -5.5, "AzaleaMound", 1), (-4.35, -5.6, "AzaleaGreen", .9), (-5.75, -2.2, "AzaleaMound", .85), (.45, -5.75, "AzaleaGreen", .85), (3.35, -5.7, "AzaleaMound", .8)):
        put(n, x, y, x, 0, k)
    put("BedFlower", -1.95, -2.55)
    put("Hydrangea", 3.45, -2.95, 1)
    put("MapleSmall", 5.55, -5.0, .7)
    put("LaundryPole", 5.35, -.6, h - .1)
    put("PotRow", 4.35, -1.25, h)
    put("BenchEn", -4.6, -1.0, h * .0 + .1)
    put("CatSun", .35, -2.75, .4)
    put("BikeLady", 3.15, -4.6, .35)
    put("Nandina", -6.4, -3.8)
    put("KidsTrike", -.35, -3.1 if not snow else 40, -.5)
    put("PlumTree", -5.6, 3.6)
    put("Persimmon", 5.6, 4.4)
    put("StoneLow", -1.2, F - 40)
    f = np.random.default_rng(3)
    for i in range(46):
        x, y = [(f.uniform(XL + .3, XR - .3), F + f.choice([-.28, .30])), (XL + .25, f.uniform(F, 5)), (XR - .5, f.uniform(F, 5)), (f.uniform(-3.8, 3.8), -2.05), (1.95 + f.choice([-.62, .62]), f.uniform(-6.2, -2.5))][i % 5]
        if not snow:
            put("WeedTuft" + "ABC"[i % 3], x, y, f.uniform(0, 6), 0, f.uniform(.8, 1.3))
    if snow:
        put("WINTER_Yukitsuri", -4.35, -3.75, .2)
        put("WINTER_Snowman", .35, -7.75, -.25)
        put("WINTER_SnowmanS", -2.2, -7.35, .1)
        put("WINTER_SnowRabbit", -4.15, -1.0, 0, .55)
        put("WINTER_SnowLantern", -.75, -7.30, 0, 0, .9)
        put("WINTER_SnowLantern", 3.30, -7.35)
        put("WINTER_ShovelPile", 5.2, -7.65)
        put("WINTER_Sled", 1.35, -8.4, .7)
        put("WINTER_Kamakura", 4.9, -3.1 + 40)
    # 门前的路
    me = bpy.data.meshes.new("CHK_Road")
    me.from_pydata([(-60, -14, .012), (60, -14, .012), (60, -8.6, .012), (-60, -8.6, .012)], [], [(0, 1, 2, 3)])
    me.materials.append(K.mat_flat("CHK_Road", "#A9A79F"))
    o = bpy.data.objects.new("CHK_Road", me)
    sc.objects.link(o)
    cull()
    if snow:
        frost(list(bpy.data.materials))
    views = dict(a=((-3.2, -15.2, 5.4), (.1, -2.2, 1.35), 34), b=((1.95, -10.6, 1.65), (1.2, 0, 1.75), 26), c=((-.6, -6.0, 1.75), (-3.9, -3.0, 1.15), 24), d=((9.5, -13.5, 7.5), (.3, -2.0, .8), 34), e=((.9, -5.6, 1.65), (5.2, -1.2, .95), 24))
    if snow:
        views["f"] = ((-.4, -10.4, 1.7), (.8, -5.5, 1.0), 28)
    for n, (eye, look, lens) in views.items():
        if n in os.environ.get("M8_SV", "abcdef"):
            K.shoot("%s/yard_%s_%s.png" % (SHOT, kind, n), eye, look, lens, (1600, 1000), 32)
    for o in list(sc.objects):
        bpy.data.objects.remove(o)


# ============================================================================ 建造
def place():
    """各件错开：一排排摆，间距按占地留。"""
    out, x, y, row = {}, 0.0, 0.0, 0.0
    for n, (_, p) in ITEMS.items():
        w, d = p.get("bw") or p["w"] or 3.0, p.get("bd") or p["d"] or 3.0
        if x + w > 36:
            x, y, row = 0.0, y - row - 2.0, 0.0
        out[n] = (x + w / 2, y - d / 2, 0.0)
        x, row = x + w + 1.2, max(row, d)
    return out


def build(coll, only=()):
    total, caps = 0, 0
    for i, ((n, (fn, p)), at) in enumerate(zip(ITEMS.items(), place().values())):
        if only and n not in only:
            continue
        a, s = Asm(n, 8100 + 17 * i), Asm(n + "_snow", 8101 + 17 * i)
        fn(a, s)
        ob = a.finish(coll, at, p.get("occ", .55))
        V = np.concatenate(a.V)
        lo, hi = V.min(0), V.max(0)
        w, d, h = p["w"] or round(float(hi[0] - lo[0]), 2), p["d"] or round(float(hi[1] - lo[1]), 2), round(float(hi[2]), 2)
        for k, v in dict(w=w, d=d, h=h, solid=p["solid"], **{k: v for k, v in p.items() if k not in ("w", "d", "solid", "occ", "bw", "bd")}).items():
            ob[k] = v
        for j, (x0, x1, y0, y1, z0, z1, yaw) in enumerate(a.cols):
            T.put_col(coll, n, j + 1, at, x0, x1, y0, y1, z0, z1)
            if yaw:
                bpy.data.objects["COL_%s_%d" % (n, j + 1)].rotation_euler = (0, 0, yaw)
        for j, q in enumerate(a.walks):
            T.put_walk(coll, n, j + 1, at, q)
        cnt = {}
        for kind, q, yaw, kw in a.marks:
            cnt[kind] = cnt.get(kind, 0) + 1
            T.mark(coll, "%s_%s_%d" % (kind, n, cnt[kind]), A3(*at) + A3(*q), yaw, of=n, **kw)
        st = 0
        if s.n:
            so = s.finish(coll, at, .22)
            v = np.empty(len(so.data.vertices), np.float32)
            so.data.attributes["occ"].data.foreach_get("value", v)
            so.data.attributes["occ"].data.foreach_set("value", v * 0)
            q = np.concatenate(s.V)
            for k, v in dict(of=n, snow=1, w=w, d=d, h=round(float(q[:, 2].max()), 2), solid=0).items():
                so[k] = v
            st = s.tris
        total, caps = total + a.tris, caps + st
        print("  %-18s 三角 %5d  雪 %4d  实际 %.2f × %.2f × 高 %.2f（底 %.2f）材质 %d  碰撞 %d 标记 %d" % (n, a.tris, st, *(hi[:2] - lo[:2]), hi[2], lo[2], len(ob.data.materials), len(a.cols), len(a.marks)), flush=True)
    print("合计：本体 %d，雪盖 %d" % (total, caps), flush=True)


def cull():
    for m in bpy.data.materials:                                              # 和网页一样剔掉背面，绕反的面在这里就能看出来
        m.use_backface_culling = "double" not in m.get("wb_web", "double")


def shots(coll):
    """逐件：正侧、背侧、近景、盖雪，四张拼一条。"""
    cull()
    obs = [q for q in coll.objects if q.type == "MESH"]
    vis = [q for q in obs if not q.name.startswith(("COL_", "WALK_")) and "of" not in q]
    want = os.environ.get("M8_VIEWS", "abcd")
    for ob in vis:
        cap = bpy.data.objects.get(ob.name + "_snow")
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        lo[2] = max(lo[2], 0)
        c, s = np.array(ob.location) + (lo + hi) / 2, float(np.linalg.norm(hi - lo))
        s *= 1.22 if hi[2] - lo[2] > 1.2 * max(hi[0] - lo[0], hi[1] - lo[1]) else 1.0
        fs = []
        for tag, dv, k, snow in (("a", (-.55, -1.0, .36), 1.50, 0), ("b", (.70, .90, .50), 1.50, 0), ("c", (.42, -1.0, .16), .85, 0), ("d", (-.55, -1.0, .52), 1.45, 1)):
            if tag not in want:
                continue
            for q in obs:
                q.hide_render = not (q == ob or snow and q == cap)
            f = "%s/one/%s_%s.png" % (SHOT, ob.name, tag)
            K.shoot(f, tuple(c + unit(A3(*dv)) * s * k), tuple(c - A3(0, 0, .04 * s)), 42, (900, 700), 12)
            fs.append(f)
        K.montage("%s/%s.png" % (SHOT, ob.name), fs, min(2, len(fs)), (900, 700))


def main():
    global M
    only = [q for q in os.environ.get("M8_ONLY", "").split(",") if q]
    if only:
        only = [n for n in ITEMS if any(n == q or q.endswith("*") and n.startswith(q[:-1]) for q in only)]
    scenes = [q for q in os.environ.get("M8_SCENE", "").split(",") if q]
    K.stage(floor="#6BAC27" if SHOT else None)
    M = T.M = Mats()
    coll = K.ensure_coll("AST_M8_jyard")
    build(coll, only)
    if not only and not scenes:
        X.export("jyard", coll)
    if SHOT and not scenes:
        shots(coll)
    for q in scenes:
        yard_scene(q, coll)


if __name__ == "__main__":
    main()
