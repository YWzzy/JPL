"""《风过青湾》参道杉（日本柳杉）：树干笔直光洁，十来米以上才有枝叶 → 资产包 cedar。造型、树皮、叶图集全部沿用 m4_trees，只是换参数。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python scripts/m13_cedar.py
网页端 roam/woods.js 的 KINDS 里有 cedar；fuji.json 里标成 spruce、高过 20 米的树由 fujitown.js 换成它。
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


T, K = load("m4_trees"), load("m4_kit")
X = K.load("m4_export")
import bpy  # noqa: E402


def cedar(t):
    sk, _, tip, kw = T.spruce(t, H=27.0, R=3.0, z0=11.8, n=19, hue=0.34, droop=0.46)
    r = t.rng
    for z in (5.2, 6.9, 7.8, 8.8, 9.6, 10.3, 10.9, 11.4):                          # 树冠底下的枯枝桩
        a, L = r.uniform(0, T.TAU), r.uniform(0.55, 1.25)
        sk.reach(T.V(T.math.cos(a) * L, T.math.sin(a) * L, z + 0.10), r, z - 0.4, 0.1, only=(0,), wig=0.02, step=0.5, kind=1)
    return sk, 0.50, tip, {**kw, "flare": (0.85, 0.7, 6), "ridge": 0.05, "sides": (16, 7, 4)}


def main():
    K.stage(floor=None)
    coll = K.ensure_coll("AST_Cedar")
    c, b = K.tex("TEX_M4_Woods_PineBark")
    bark, base = K.mat_paint("MAT_M4_Woods_pinebark", c, b, (2.4, 1.2)), K.mean_hex(c)
    leaf = bpy.data.materials.new("MAT_M4_Woods_Leaf")
    leaf["wb_web"] = json.dumps(dict(side="double"))
    t = T.Tree("cedar", 141)
    t.coll = coll
    sk, r0, tip, kw = cedar(t)
    tris = [n for _, n in T.wood(K, t, sk, r0, tip, [bark], (K.tint_of("#8E6A54", base), K.tint_of("#85644F", base), K.tint_of("#75904A", base)), **kw)]
    for lod in range(3):
        ob = t.cards[lod].to_object("cedar_leaf%d" % lod, coll, leaf, 141 + lod)
        ob["h"], ob["r"] = float(t.h), float(t.r)
    st = X.export("cedar", coll)
    print("枝干三角", tris, "叶片卡", [len(q) for q in t.cards], st)


main()
