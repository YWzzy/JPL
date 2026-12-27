"""全部材质。都是按世界坐标算出来的程序纹理，不用外部贴图；颜色宁灰勿艳，每种都有斑驳、积灰和粗糙度起伏。"""
import kit
import roadmap
from kit import G, lin, mat


def grime(g, col, amt=.35, sc=1.3, ao=.12, streak=.0, tint='#1c1a17'):
    """大块深浅 + 凹角积灰 + 竖向雨痕"""
    n = g.ss(g.noise(sc, 6, .62), .35, .72)
    c = g.mix(g.mul(n, amt), col, tint)
    if streak:
        st = g.ss(g.noise(1, 4, .6, g.scale(None, (9, 9, .45))), .48, .75)
        c = g.mix(g.mul(st, streak), c, tint)
    if ao:
        c = g.mix(g.mul(g.inv(g.ss(g.ao(ao), .35, .95)), .75), c, tint)
    return c


def roadmaps(g):
    x, y = g.xyz()[0], g.xyz()[1]
    uv = g.vec(g.m2('DIVIDE', g.sub(x, roadmap.X0), roadmap.X1 - roadmap.X0), g.m2('DIVIDE', g.sub(y, roadmap.Y0), roadmap.Y1 - roadmap.Y0), 0.)
    fp, fw = roadmap.build()
    a, b = g.img(fp, uv, nc=False, ext='CLIP'), g.img(fw, uv, ext='CLIP')
    s = g.n('ShaderNodeSeparateColor', {0: b[0]}).outputs
    return a[0], a[1], s[0], s[1], s[2]


@mat
def asphalt():
    g = G('沥青')
    paint, pa, crack, patch, track = roadmaps(g)
    big = g.noise(.55, 5, .6)
    mid = g.noise(5.5, 4, .6)
    st = g.vor(165, out=0)                                       # 骨料
    stc = g.vor(165, out=1)
    fine = g.noise(420, 2, .6)
    c = g.mix(g.ss(big, .32, .7), '#55514f', '#6d6863')
    c = g.mix(g.mul(patch, .75), c, '#37373a')
    sr = g.n('ShaderNodeSeparateColor', {0: stc}).outputs[0]
    c = g.mix(g.mul(g.ss(sr, .60, .95), .62), c, '#a39d94')
    c = g.mix(g.mul(g.ss(sr, .35, .05), .45), c, '#2c2b2b')
    c = g.mix(g.mul(track, .30), c, '#3a393a')
    c = g.mix(g.mul(g.ss(mid, .58, .8), .32), c, '#2b2927')      # 油污
    c = g.mix(g.mul(crack, .9), c, '#121212')
    wear = g.mul(g.ss(g.add(g.mul(g.noise(26, 5, .7), .65), g.mul(g.noise(2.1, 3, .6), .35)), .38, .56), g.sub(1., g.mul(track, .35)))
    pk = g.mul(pa, g.mul(wear, g.ss(st, .62, .30, .55, 1.)))
    c = g.mix(pk, c, g.mix(g.mul(g.ss(mid, .4, .75), .4), paint, '#5b5954'))
    # 傍晚刚下过一阵小雨：低处和轮迹里留着湿痕
    damp = g.ss(g.add(g.mul(g.noise(.42, 7, .62), .8), g.mul(track, .16)), .34, .60)
    c = g.mix(g.mul(damp, .42), c, g.mix(1., c, '#8b8b90', 'MULTIPLY'))
    ro = g.mf(damp, g.mf(pk, .76, .58), .25)
    ro = g.add(ro, g.mul(g.sub(fine, .5), .16))
    h = g.add(g.mul(g.inv(st), g.mf(pk, .0028, .0014)), g.add(g.mul(fine, .0006), g.add(g.mul(crack, -.009), g.mul(pk, .0016))))
    h = g.add(h, g.mul(mid, .004))
    return g.out(g.bsdf(c, ro, nrm=g.bump(h, 1., .75), spec=.45))


def concrete_like(name, a, b, dark, sc=1., rough=.86, streak=.35, coord='world', pores=1., bumpk=1.):
    g = G(name, coord)
    n1, n2 = g.noise(1.1 * sc, 6, .65), g.noise(9 * sc, 5, .62)
    c = g.mix(g.ss(n1, .32, .7), a, b)
    c = g.mix(g.mul(g.ss(n2, .5, .78), .35), c, dark)
    c = grime(g, c, .32, .7 * sc, .10, streak, dark)
    po = g.ss(g.vor(75), .16, .05)
    c = g.mix(g.mul(po, .55 * pores), c, dark)
    h = g.add(g.mul(n2, .004), g.add(g.mul(g.noise(160, 3, .6), .0012), g.mul(po, -.003 * pores)))
    return g.out(g.bsdf(c, g.add(rough - .08, g.mul(n2, .16)), nrm=g.bump(h, 1., .8 * bumpk)))


@mat
def concrete(): return concrete_like('旧混凝土', '#8d8a83', '#a19d94', '#3b3833')


@mat
def seawall_c(): return concrete_like('海堤混凝土', '#85827a', '#a09c91', '#4a463e', streak=.55)


@mat
def concrete_dark(): return concrete_like('发黑混凝土', '#5b5955', '#716e68', '#24221f', streak=.6)


@mat
def curbstone(): return concrete_like('路沿石', '#7d7b76', '#928f88', '#33312d', sc=2.2, streak=0)


@mat
def pavement():
    """人行道：带红褐的旧透水沥青"""
    g = G('人行道')
    st, c0 = g.vor(130), g.noise(.8, 5, .6)
    c = g.mix(g.ss(c0, .3, .7), '#5d4a43', '#6f5a50')
    c = g.mix(g.mul(g.ss(g.noise(6, 5, .65), .5, .78), .5), c, '#322b28')
    c = grime(g, c, .3, .5, .15)
    ro = g.mf(g.ss(g.noise(.5, 4), .45, .6), .84, .5)
    return g.out(g.bsdf(c, ro, nrm=g.bump(g.add(g.mul(g.inv(st), .0025), g.mul(c0, .01)), 1., .7)))


@mat
def asphalt_old():
    """广场和步道的旧沥青：比车道浅，骨料粗，有修补"""
    g = G('旧沥青')
    v = g.n('ShaderNodeTexVoronoi', {0: g.P, 2: 140.}).outputs
    s = g.n('ShaderNodeSeparateColor', {0: v[1]}).outputs[0]
    big = g.noise(.5, 6, .62)
    c = g.mix(g.ss(big, .3, .7), '#5e5a56', '#7a756e')
    c = g.mix(g.mul(g.ss(s, .6, .95), .6), c, '#a9a299')
    c = g.mix(g.mul(g.ss(s, .3, .05), .45), c, '#2f2d2c')
    c = g.mix(g.mul(g.ss(g.noise(3.2, 6, .7), .54, .76), .5), c, '#3b3733')
    wet = g.ss(g.noise(.4, 7, .62), .42, .62)
    c = g.mix(g.mul(wet, .30), c, '#2b2a2b')
    return g.out(g.bsdf(c, g.mf(wet, .84, .40), nrm=g.bump(g.add(g.mul(g.inv(v[0]), .003), g.mul(g.noise(5, 4), .005)), 1., .8)))


@mat
def seawalk(): return concrete_like('海侧步道', '#96918b', '#aaa49c', '#55504b', sc=.8, streak=0, rough=.8)


@mat
def paver():
    """广场的长条砌块"""
    g = G('砌块')
    b = g.n('ShaderNodeTexBrick', {0: g.P, 1: (.0,) * 3, 2: (1.,) * 3, 3: (.5,) * 3, 4: 1., 5: .004, 6: .4, 8: .20, 9: .10})
    c = g.mix(b.outputs[0], '#5c5a5c', '#77716e')
    c = g.mix(g.mul(g.ss(g.noise(3, 5, .6), .45, .75), .5), c, '#35322f')
    c = g.mix(g.mul(b.outputs[1], .8), c, '#1f1d1a')
    h = g.add(g.mul(b.outputs[1], -.004), g.add(g.mul(g.noise(140, 3), .001), g.mul(g.noise(3), .006)))
    return g.out(g.bsdf(c, g.mf(g.ss(g.noise(.6, 4), .42, .6), .8, .42), nrm=g.bump(h, 1., .8)))


@mat
def tactile(): return concrete_like('盲道砖', '#a97a1e', '#c08d2a', '#4a3a1c', sc=3, streak=0)


@mat
def deck():
    """道口铺板：旧橡胶板，边上刷橙色"""
    g = G('道口板')
    y = g.xyz()[1]
    n = g.noise(4, 6, .65)
    e = g.m2('ABSOLUTE', y)
    c = g.mix(g.ss(n, .3, .7), '#a87a34', '#cf9c48')                          # 实拍：整块刷成黄色，磨得发白
    edge = g.mul(g.ss(e, 1.18, 1.20), g.ss(e, 1.40, 1.38))
    c = g.mix(edge, c, '#b8601f')
    c = g.mix(g.mul(g.ss(g.noise(18, 5, .7), .50, .70), .55), c, '#6d5f4d')
    tr = g.add(g.ss(g.m2('ABSOLUTE', g.sub(g.xyz()[0], -1.6)), .5, .1), g.ss(g.m2('ABSOLUTE', g.sub(g.xyz()[0], 2.1)), .5, .1), clamp=True)
    c = g.mix(g.mul(tr, .35), c, '#5a5048')
    h = g.add(g.mul(n, .004), g.mul(g.noise(120, 3), .0012))
    return g.out(g.bsdf(c, g.mf(n, .50, .76), nrm=g.bump(h, 1., .7)))


@mat
def rail_top():
    g = G('轨面', 'object')
    return g.out(g.bsdf('#a9abb0', g.mf(g.noise(1, 4, .6, g.scale(None, (.6, 60, 60))), .16, .34), 1.))


def metal_rust(name, base, rustamt, coord='world', rough=.5, metal=.6, sc=1.):
    g = G(name, coord)
    n = g.add(g.mul(g.noise(3.5 * sc, 6, .7), .7), g.mul(g.noise(24 * sc, 4, .7), .3))
    r = g.ss(n, .74 - rustamt * .42, .82 - rustamt * .42)
    rust = g.mix(g.noise(30 * sc, 4), '#3a1c10', '#7a4022')
    c = g.mix(r, grime(g, base, .3, 2 * sc, .05, .3), rust)
    return g.out(g.bsdf(c, g.mf(r, rough, .88), g.mf(r, metal, .1), nrm=g.bump(g.add(g.mul(r, .0012), g.mul(n, .0006)), 1., .7)))


@mat
def rail_side(): return metal_rust('轨腰', '#4a3327', .95, sc=2)


@mat
def galv(): return metal_rust('镀锌钢', '#8f9499', .18, rough=.46, metal=.75)


@mat
def galv_dark(): return metal_rust('旧镀锌', '#6c7075', .32, rough=.55, metal=.6)


@mat
def steel_brown(): return metal_rust('茶色钢管', '#2c211c', .12, rough=.38, metal=.3)


@mat
def steel_black(): return metal_rust('黑铁', '#17181a', .1, rough=.45, metal=.4)


@mat
def white_paint(): return metal_rust('白漆铁', '#c6c4bb', .22, rough=.42, metal=.0)


@mat
def orange_paint(): return metal_rust('橘漆', '#c1430f', .10, rough=.36, metal=.0)


@mat
def gray_paint(): return metal_rust('灰漆', '#8d9190', .10, rough=.45, metal=.0)


@mat
def cream_paint(): return metal_rust('奶白漆', '#b9b39c', .14, rough=.45, metal=.0)


@mat
def yellow_paint(): return metal_rust('黄漆', '#d08a08', .10, rough=.38, metal=.0)


@mat
def black_paint(): return metal_rust('黑漆', '#141414', .06, rough=.4, metal=.0)


def stripes(name, axis, period, phase=0., coord='object', diag=0.):
    g = G(name, coord)
    p = g.xyz()
    v = p[axis] if not diag else g.add(p[axis], g.mul(p[0 if axis else 1], diag))
    k = g.m2('GREATER_THAN', g.m2('FRACT', g.add(g.m2('DIVIDE', v, period), phase)), .5)
    w = g.mul(g.ss(g.noise(38, 5, .7), .60, .72), .6)
    c = g.mix(k, '#161514', '#d3900c')
    c = g.mix(w, c, '#4a3a22')
    c = grime(g, c, .28, 3, 0, .25)
    return g.out(g.bsdf(c, g.mf(k, .42, .34), nrm=g.bump(g.noise(60, 4), .0006, .6), coat=.15))


@mat
def stripe_post(): return stripes('斑马杆', 2, .44)


@mat
def stripe_arm(): return stripes('遮断杆', 0, .50)


@mat
def stripe_board(): return stripes('叉形牌', 0, .36, .25)


@mat
def stripe_box(): return stripes('遮断机箱', 2, .30, .1, diag=.8)


@mat
def reflect_red():
    g = G('红反光带')
    return g.out(g.bsdf('#a01512', .25, coat=.6))


@mat
def reflect_white():
    g = G('白反光带')
    return g.out(g.bsdf('#c9c9c4', .25, coat=.6))


def lamp(name, col, em, base='#200404'):
    g = G(name)
    return g.out(g.bsdf(base, .12, em=lin(col), ems=em, coat=.8))


@mat
def red_on():
    """点亮的警报灯：中间发白，边上饱和红"""
    g = G('红灯亮', 'object')
    x, y = g.xyz()[0], g.xyz()[1]
    r = g.m2('SQRT', g.add(g.mul(x, x), g.mul(y, y)))
    k = g.ss(r, .080, .012)
    c = g.mix(k, (1., .016, .012), (1., .42, .32))
    return g.out(g.bsdf('#200202', .15, em=c, ems=g.mf(k, 9., 110.), coat=.8))


@mat
def red_off(): return lamp('红灯灭', '#ff1a10', .10, '#3a0605')


@mat
def ped_red(): return lamp('行人红灯', '#ff2a1a', 26)


@mat
def green_on(): return lamp('绿灯', '#3affc0', 18, '#03201a')


@mat
def led_red(): return lamp('红字屏', '#ff3010', 9)


@mat
def warm_bulb(): return lamp('暖灯', '#ffc27a', 55, '#fff0d8')


@mat
def white_bulb(): return lamp('街灯面', '#ffe6c0', 42, '#fff4e2')


@mat
def lens_dark():
    g = G('暗镜片')
    return g.out(g.bsdf('#0b0c0d', .12, coat=.7))


@mat
def pole():
    """混凝土电杆：离心成型的灰，竖向水痕，下段发黑"""
    g = G('电杆')
    n = g.noise(1, 6, .65, g.scale(None, (7, 7, .5)))
    c = g.mix(g.ss(n, .3, .72), '#6f6c68', '#8b8781')
    c = g.mix(g.mul(g.ss(g.noise(34, 4, .7), .55, .8), .4), c, '#3a3733')
    c = grime(g, c, .3, .6, .08, .3)
    return g.out(g.bsdf(c, .82, nrm=g.bump(g.add(g.mul(g.noise(90, 4), .0016), g.mul(n, .002)), 1., .8)))


@mat
def pole_old():
    """跨线大电杆：实拍是晒黄的旧水泥，带灰斑和锈水"""
    g = G('旧黄电杆')
    n = g.noise(1, 6, .68, g.scale(None, (6, 6, .55)))
    c = g.mix(g.ss(n, .3, .7), '#8f7752', '#b59c74')
    c = g.mix(g.mul(g.ss(g.noise(3.2, 6, .7), .52, .72), .6), c, '#7d766b')
    c = g.mix(g.mul(g.ss(g.noise(1, 4, .7, g.scale(None, (16, 16, .7))), .56, .74), .5), c, '#5b3b20')
    return g.out(g.bsdf(c, .84, nrm=g.bump(g.add(g.mul(g.noise(90, 4), .0016), g.mul(n, .003)), 1., .8)))


@mat
def cream_rust(): return metal_rust('奶白锈栏杆', '#cbb892', .52, rough=.5, metal=.0, sc=1.6)


@mat
def rail_silver(): return metal_rust('扶手银', '#b9b3a8', .16, rough=.34, metal=.8)


@mat
def balustrade(): return concrete_like('混凝土栏杆', '#7f7a70', '#979184', '#33302b', sc=1.4, streak=.45)


@mat
def balustrade_bar(): return concrete_like('混凝土横杆', '#a3967c', '#b5a88e', '#5b5140', sc=2, streak=.2)


@mat
def stucco(): return concrete_like('奶油外墙', '#c4b594', '#d3c6a8', '#8c7d60', sc=.6, streak=.25, pores=.2)


@mat
def brick():
    g = G('砖柱')
    x, y, z = g.xyz()
    b = g.n('ShaderNodeTexBrick', {0: g.vec(g.add(x, y), z, 0.), 1: (0.,) * 3, 2: (1.,) * 3, 3: (.5,) * 3, 4: 1., 5: .007, 6: .3, 8: .22, 9: .07})
    c = g.mix(g.add(g.mul(b.outputs[0], .6), g.mul(g.noise(7, 4), .4)), '#5b3a2c', '#9a7258')
    c = g.mix(b.outputs[1], c, '#4a3f37')
    return g.out(g.bsdf(c, .85, nrm=g.bump(g.add(g.mul(b.outputs[1], -.012), g.mul(g.noise(14, 5), .010)), 1., .9)))


@mat
def ashlar():
    """岔路口那面黄石墙"""
    g = G('黄石墙')
    x, y, z = g.xyz()
    b = g.n('ShaderNodeTexBrick', {0: g.vec(g.add(g.add(x, y), g.mul(g.noise(1.3), .3)), z, 0.), 1: (0.,) * 3, 2: (1.,) * 3, 3: (.5,) * 3, 4: 1., 5: .010, 6: .3, 8: .46, 9: .21})
    c = g.mix(g.add(g.mul(b.outputs[0], .6), g.mul(g.noise(5, 5), .4)), '#a07c42', '#cfae74')
    c = grime(g, g.mix(b.outputs[1], c, '#6d5836'), .3, .8, .1, .4)
    return g.out(g.bsdf(c, .86, nrm=g.bump(g.add(g.mul(b.outputs[1], -.012), g.mul(g.noise(12, 6, .7), .012)), 1., .9)))


@mat
def spike_yellow():
    g = G('黄齿垫')
    return g.out(g.bsdf(grime(g, '#c9930f', .35, 4, .05), .5))


@mat
def wood_box(): return concrete_like('褐木箱', '#4e3423', '#6a4a33', '#24170f', sc=2.5, streak=.5, pores=0.)


@mat
def wood_pole():
    g = G('木杆')
    n = g.noise(1, 6, .7, g.scale(None, (30, 30, 1.1)))
    c = g.mix(g.ss(n, .3, .7), '#3d352e', '#6b6056')
    return g.out(g.bsdf(grime(g, c, .3, 1, .08, .4), .85, nrm=g.bump(n, .006, .8)))


@mat
def cable():
    g = G('电缆')
    return g.out(g.bsdf('#0c0c0e', .55))


@mat
def copper():
    g = G('接触线')
    return g.out(g.bsdf('#2a211c', .35, .8))


@mat
def insulator():
    g = G('瓷瓶')
    return g.out(g.bsdf('#8c8f92', .18, coat=.6))


@mat
def transformer(): return metal_rust('变压器', '#4c5358', .10, rough=.45, metal=.1)


@mat
def mirror():
    g = G('凸面镜')
    return g.out(g.bsdf('#cfd3d6', g.mf(g.ss(g.noise(9, 5, .7), .5, .75), .015, .10), 1.))


@mat
def rock():
    """左侧毛石灰浆护坡：斜向凿痕"""
    g = G('毛石护坡')
    P = g.n('ShaderNodeMapping', {0: g.P, 2: (.85, .2, .1), 3: (2.2, 1.2, 5.2)}).outputs[0]
    a, b = g.noise(1.5, 10, .74, P, .3), g.noise(9, 9, .78, P, .2)
    v = g.vor(2.6, P, 'DISTANCE_TO_EDGE')
    c = g.mix(g.ss(a, .34, .66), '#4f423a', '#a8937f')
    c = g.mix(g.mul(g.ss(b, .50, .68), .75), c, '#29221e')
    ed, rd = [g.n('ShaderNodeAttribute', attribute_name=k).outputs[2] for k in ('edge', 'cell')]
    c = g.mix(.55, c, g.mix(rd, '#5a4838', '#a58d72'))
    c = g.mix(g.ss(ed, .16, .05, 0., .85), c, g.mix(a, '#5d574e', '#837b6e'))
    c = g.mix(g.mul(g.ss(v, .05, .0), .35), c, '#1f1a17')
    c = g.mix(g.mul(g.ss(g.noise(.7, 4), .55, .75), .35), c, '#4a4f3c')
    c = grime(g, c, .3, .5, .35)
    h = g.add(g.mul(a, .10), g.add(g.mul(b, .045), g.mul(g.ss(v, .0, .10), .02)))
    return g.out(g.bsdf(c, .9, nrm=g.bump(h, 1., 1.)))


@mat
def stone():
    """间知石块面"""
    g = G('间知石')
    q = g.vec(g.xyz()[0], g.xyz()[1], g.add(g.xyz()[2], g.mul(g.isl(), 40)))
    n, f = g.noise(2.3, 7, .66, q), g.noise(16, 6, .68, q)
    c = g.mix(g.isl(), '#55514f', '#8a8276')
    c = g.mix(g.mul(g.ss(n, .45, .75), .6), c, '#2d2b2b')
    c = g.mix(g.mul(g.ss(f, .52, .70), .55), c, '#a39b8d')
    c = g.mix(g.mul(g.ss(g.vor(34, q), .16, .06), g.ss(n, .4, .6)), c, '#b3ac9c')     # 地衣白点
    c = g.mix(g.mul(g.ss(g.noise(1.2, 5), .50, .68), .65), c, '#3d4430')
    c = grime(g, c, .25, .8, .10, .35)
    return g.out(g.bsdf(c, .84, nrm=g.bump(g.add(g.mul(n, .05), g.mul(f, .020)), 1., 1.)))


@mat
def mortar(): return concrete_like('勾缝', '#4a4640', '#5c574f', '#211e1b', sc=3)


@mat
def tile_pink():
    """二丁挂外墙砖"""
    g = G('赭红面砖')
    x, y, z = g.xyz()
    v = g.vec(g.add(x, y), z, 0.)
    b = g.n('ShaderNodeTexBrick', {0: v, 1: (0.,) * 3, 2: (1.,) * 3, 3: (.5,) * 3, 4: 1., 5: .004, 6: .3, 8: .115, 9: .064}, offset=0.)
    c = g.mix(b.outputs[0], '#7a6255', '#927666')
    c = g.mix(b.outputs[1], c, '#4a403b')
    c = grime(g, c, .35, .9, .15, .55)
    return g.out(g.bsdf(c, .62, nrm=g.bump(g.add(g.mul(b.outputs[1], -.003), g.mul(g.noise(40, 4), .001)), 1., .8)))


@mat
def siding():
    """竖纹木板外墙"""
    g = G('外墙板')
    x, y, z = g.xyz()
    u = g.add(x, y)
    n = g.noise(1, 6, .7, g.vec(g.mul(u, 28), g.mul(u, 28), g.mul(z, .9)))
    j = g.m2('ABSOLUTE', g.sub(g.m2('FRACT', g.m2('DIVIDE', u, .15)), .5))
    jo = g.ss(j, .475, .498)
    c = g.mix(g.ss(n, .3, .7), '#837d76', '#aaa49b')
    c = g.mix(g.mul(jo, .85), c, '#2b2724')
    c = grime(g, c, .3, .6, .25, .45)
    return g.out(g.bsdf(c, .75, nrm=g.bump(g.add(g.mul(n, .003), g.mul(jo, -.008)), 1., .8)))


@mat
def roof():
    g = G('屋面')
    n = g.noise(2, 5, .6)
    return g.out(g.bsdf(grime(g, g.mix(n, '#3a3b40', '#55565b'), .3), .6, nrm=g.bump(g.noise(50, 3), .002, .6)))


@mat
def shutter():
    g = G('卷帘门')
    z = g.xyz()[2]
    w = g.m2('SINE', g.mul(z, 2 * 3.14159 / .075))
    c = grime(g, '#7c7f80', .4, 1.2, .1, .55)
    return g.out(g.bsdf(c, .5, .3, nrm=g.bump(w, .009, .9)))


@mat
def frosted():
    """磨砂阳台板"""
    g = G('磨砂板')
    n = g.noise(1.5, 4)
    a = g.bsdf(g.mix(n, '#b9b4ba', '#d6cfd2'), .22, spec=.5)
    t = g.n('ShaderNodeBsdfTransparent', {0: '#c9c4d0'}).outputs[0]
    d = g.n('ShaderNodeBsdfTranslucent', {0: '#c4bcc4'}).outputs[0]
    return g.out(g.n('ShaderNodeMixShader', {0: g.mf(n, .45, .62), 1: g.n('ShaderNodeMixShader', {0: .5, 1: a, 2: d}).outputs[0], 2: t}).outputs[0])


@mat
def glass_dark():
    g = G('暗窗玻璃')
    return g.out(g.bsdf('#0a0d12', .04, spec=.8, coat=.5))


def window(name, col, em, seed=0.):
    """亮着灯的窗：窗帘的褶子、上亮下暗"""
    g = G(name)
    x, y, z = g.xyz()
    u = g.add(g.add(x, y), seed)
    f = g.add(g.mul(g.m2('SINE', g.add(g.mul(u, 38), g.mul(g.noise(1.4), 9))), .025), g.mul(g.noise(1, 4, .6, g.vec(g.mul(u, 1.6), 0., g.mul(z, .7))), 1.))
    c = g.mix(g.ss(f, .2, .8), lin('#dba066'), lin(col))
    return g.out(g.bsdf('#0a0806', .1, em=c, ems=g.mul(g.ss(f, .15, .85, .45, 1.), em), coat=.5))


@mat
def win_warm(): return window('暖窗', '#ffc783', 2.6)


@mat
def win_cool(): return window('冷窗', '#e6efff', 1.6, 3.3)


def leaf(name, a, b, back, rough=.42, sss=.0, trans=.25, var=.5, vein=1.):
    """叶片：叶脉、每片不同、背面浅、透光"""
    g = G(name, 'uv')
    x, y = g.xyz()[0], g.xyz()[1]
    cx = g.m2('ABSOLUTE', g.sub(x, .5))
    rib = g.ss(cx, .045, .012)
    sv = g.ss(g.m2('ABSOLUTE', g.sub(g.m2('FRACT', g.add(g.mul(y, 8), g.mul(cx, -5))), .5)), .06, .0)
    r = g.isl()
    c = g.mix(r, a, b)
    c = g.mix(g.mul(g.ss(g.noise(3, 3, v=g.geo('Position')), .4, .7), var * .5), c, a)
    c = g.mix(g.mul(g.add(rib, g.mul(sv, .45), clamp=True), .35 * vein), c, back)
    c = g.mix(g.mul(g.m2('GREATER_THAN', r, .955), .75), c, '#6d5a22')             # 少量黄叶
    c = g.mix(g.geo('Backfacing'), c, back)
    h = g.add(g.mul(rib, -.5), g.add(g.mul(sv, -.35), g.mul(g.noise(14, 3), .3)))
    front = g.bsdf(c, rough, nrm=g.bump(h, .0016, .7), spec=.45)
    tr = g.n('ShaderNodeBsdfTranslucent', {0: g.mix(.5, c, back, 'MIX')}).outputs[0]
    return g.out(g.n('ShaderNodeMixShader', {0: trans, 1: front, 2: tr}).outputs[0])


@mat
def leaf_shrub(): return leaf('海桐叶', '#2a4720', '#4c6e2d', '#668049', .28)


@mat
def leaf_dark(): return leaf('暗树叶', '#24401b', '#446028', '#5c7340', .34)


@mat
def leaf_ivy(): return leaf('常春藤', '#24401c', '#47632a', '#5d7443', .38)


@mat
def leaf_hyd(): return leaf('绣球叶', '#2a4f1f', '#4d7a30', '#6d9148', .46, vein=1.3)


@mat
def leaf_dead():
    g = G('落叶', 'uv')
    c = g.mix(g.isl(), '#4a3018', '#9a6f2c')
    return g.out(g.bsdf(c, .6))


@mat
def grass():
    g = G('草', 'uv')
    y, r = g.xyz()[1], g.isl()
    c = g.mix(r, '#3f5a24', '#76863a')
    c = g.mix(g.mul(g.ss(r, .46, .56), .9), c, '#b8a562')                          # 一半左右是枯黄的
    c = g.mix(g.ss(y, .55, 1.), c, g.mix(.5, c, '#a08f55'))
    c = g.mix(g.ss(y, .35, .0), c, '#1f2412')
    f = g.bsdf(c, .55)
    return g.out(g.n('ShaderNodeMixShader', {0: .3, 1: f, 2: g.n('ShaderNodeBsdfTranslucent', {0: c}).outputs[0]}).outputs[0])


@mat
def soil():
    g = G('土')
    n = g.noise(3, 7, .7)
    c = g.mix(n, '#2a2119', '#4b3d2e')
    return g.out(g.bsdf(c, .95, nrm=g.bump(g.add(g.mul(n, .05), g.mul(g.noise(40, 5, .7), .01)), 1., .9)))


@mat
def bark():
    g = G('树皮')
    n = g.noise(1, 7, .7, g.scale(None, (22, 22, 4)))
    return g.out(g.bsdf(g.mix(n, '#2a221b', '#5c4e40'), .9, nrm=g.bump(n, .012, .9)))


@mat
def ballast():
    g = G('道砟', 'object')
    r = g.isl()
    c = g.mix(r, '#5c4a3b', '#97846f')
    c = g.mix(g.mul(g.noise(9, 4), .6), c, '#6b442a')
    return g.out(g.bsdf(c, .88, nrm=g.bump(g.noise(60, 4), .003, .8)))


@mat
def sleeper(): return concrete_like('枕木', '#7a6248', '#94795a', '#3f3022', sc=3)


@mat
def sand():
    g = G('沙滩')
    x, y, z = g.xyz()
    wet = g.ss(z, -9.1, -9.75)
    n = g.noise(.7, 6, .6)
    c = g.mix(n, '#5b524a', '#756a5f')
    c = g.mix(g.mul(wet, .75), c, '#2c2826')
    h = g.add(g.mul(g.noise(1.6, 6, .6), .05), g.mul(g.noise(90, 3), .002))
    return g.out(g.bsdf(c, g.mf(wet, .9, .22), nrm=g.bump(h, 1., .7)))


def sign(name, col, rough=.35):
    g = G(name)
    return g.out(g.bsdf(grime(g, col, .25, 5, 0, .3), rough, coat=.25, nrm=g.bump(g.noise(7, 3), .001, .4)))


@mat
def sign_white(): return sign('牌白', '#c9c8c2')


@mat
def sign_blue(): return sign('牌蓝', '#12397c')


@mat
def sign_red(): return sign('牌红', '#a81a1c')


@mat
def sign_black(): return sign('牌黑', '#15151a')


@mat
def sign_green(): return sign('牌绿', '#0f5a3a')


@mat
def sign_back(): return metal_rust('牌背', '#7d8287', .10, rough=.42, metal=.6)


@mat
def chrome():
    g = G('亮铝')
    return g.out(g.bsdf('#b3b6b9', .28, 1.))


@mat
def plastic_yellow():
    g = G('黄绿软管')
    return g.out(g.bsdf('#b7c71c', .4, em=lin('#b7c71c'), ems=.05))


@mat
def far_land():
    """远处的岛：几乎全被空气吃掉"""
    g = G('远岛')
    z = g.xyz()[2]
    c = g.mix(g.noise(.012, 5, .6), '#1d3d75', '#26477f')
    return g.out(g.n('ShaderNodeEmission', {0: c, 1: 1.}).outputs[0])


@mat
def far_near():
    """两公里外的岬角：深一点的蓝绿剪影"""
    g = G('近岬')
    c = g.mix(g.noise(.03, 6, .65), '#14233f', '#1f3354')
    return g.out(g.n('ShaderNodeEmission', {0: c, 1: 1.}).outputs[0])


@mat
def far_light():
    g = G('岸灯')
    return g.out(g.n('ShaderNodeEmission', {0: g.mix(g.isl(), '#ffb978', '#ffe9c8'), 1: g.mf(g.isl(), 1., 5.)}).outputs[0])
