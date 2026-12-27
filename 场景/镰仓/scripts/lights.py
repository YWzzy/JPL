"""人工光：街灯、壁灯、警报灯、窗光。功率按画面校过，不是真实瓦数。"""
import math

import bpy

from kit import *


def lamp(name, kind, loc, power, col, size=.1, rot=(0, 0, 0), **kw):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = power, lin(col)
    if kind == 'AREA':
        l.size = size
    else:
        l.shadow_soft_size = size
    for k, v in kw.items():
        setattr(l, k, v)
    o = bpy.data.objects.new(name, l)
    o.location, o.rotation_euler = loc, rot
    return link(o)


def build():
    use('灯')
    lamp('街灯', 'SPOT', (4.80, 1.80, 5.82), 420, '#ffcf9f', .12, (math.radians(-10), math.radians(-6), 0), spot_size=math.radians(150), spot_blend=.8)
    lamp('壁灯', 'SPOT', (-7.72, -6.68, 3.98), 34, '#ffb974', .05, (0, 0, 0), spot_size=math.radians(150), spot_blend=.7)
    lamp('门灯', 'POINT', (-8.35, -6.6, 3.18), 3.5, '#ffbe82', .06)
    lamp('红灯左', 'POINT', (-5.14, -2.22, 2.68), 20, '#ff2010', .08)
    lamp('红灯右', 'POINT', (5.16, -2.22, 2.26), 20, '#ff2010', .08)
    lamp('行人灯', 'POINT', (11.6, 10.6, 3.33), 3, '#ff3a22', .08)
    # 坡上街灯（镜头身后右侧），给近处路面和标志一点暖色
    lamp('坡上街灯', 'SPOT', (10.2, -21, 8.2), 520, '#ffcf9c', .15, (math.radians(8), math.radians(18), 0), spot_size=math.radians(140), spot_blend=.8)
    lamp('134街灯二', 'SPOT', (21.5, 11.3, 8.2), 460, '#ffcf9c', .15, (0, 0, 0), spot_size=math.radians(145), spot_blend=.8)
    lamp('134街灯', 'SPOT', (-16.5, 11.3, 8.2), 460, '#ffcf9c', .15, (0, 0, 0), spot_size=math.radians(145), spot_blend=.8)
