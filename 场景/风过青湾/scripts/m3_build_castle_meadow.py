"""JPL M3｜乡间小屋 + 羊群 + 移动城堡（Blender MCP / execute_code 可整文件跑）

画风：手绘动画背景色块，参考 R08 牧场小屋与机械城堡、临水石屋。
1 BU = 1 m。只写入场景 JPL_CastleMeadow，不改其他场景。
"""
import bpy
import math
from mathutils import Vector, Matrix, Euler

SCENE = "JPL_CastleMeadow"


def sc():
    return bpy.data.scenes[SCENE]


def ensure_col(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    target = parent if parent is not None else sc().collection
    names = [c.name for c in target.children]
    if col.name not in names:
        try:
            target.children.link(col)
        except RuntimeError:
            pass
    return col


def link(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def mat(name, color, rough=0.85):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def assign(obj, material):
    if obj.data and hasattr(obj.data, "materials"):
        if material.name not in obj.data.materials:
            obj.data.materials.append(material)
        # single-slot override for simple meshes
        if len(obj.data.materials) == 1:
            obj.data.materials[0] = material
        else:
            obj.data.materials.clear()
            obj.data.materials.append(material)


def clear_collection_objects(col):
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for child in list(col.children):
        clear_collection_objects(child)


def add_cube(name, size, loc, col, material, scale=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    sx, sy, sz = size if isinstance(size, (tuple, list)) else (size, size, size)
    obj.scale = scale or (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    link(obj, col)
    assign(obj, material)
    return obj


def add_cylinder(name, radius, depth, loc, col, material, vertices=16, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, location=loc, vertices=vertices, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    link(obj, col)
    assign(obj, material)
    return obj


def add_uv_sphere(name, radius, loc, col, material, segments=16, ring_count=10):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=loc, segments=segments, ring_count=ring_count
    )
    obj = bpy.context.active_object
    obj.name = name
    link(obj, col)
    assign(obj, material)
    return obj


def add_cone(name, radius1, depth, loc, col, material, vertices=8):
    bpy.ops.mesh.primitive_cone_add(
        radius1=radius1, radius2=0.0, depth=depth, location=loc, vertices=vertices
    )
    obj = bpy.context.active_object
    obj.name = name
    link(obj, col)
    assign(obj, material)
    return obj


# ---------- materials ----------
M_Grass = mat("MAT_Grass", (0.42, 0.67, 0.15), 0.92)
M_GrassDark = mat("MAT_GrassDark", (0.29, 0.36, 0.23), 0.92)
M_Thatch = mat("MAT_Thatch", (0.85, 0.72, 0.50), 0.9)
M_Shingle = mat("MAT_Shingle", (0.35, 0.34, 0.33), 0.88)
M_Wall = mat("MAT_WallCream", (0.92, 0.90, 0.84), 0.8)
M_Wood = mat("MAT_Wood", (0.54, 0.38, 0.31), 0.82)
M_WoodDark = mat("MAT_WoodDark", (0.28, 0.20, 0.16), 0.85)
M_Stone = mat("MAT_Stone", (0.55, 0.54, 0.50), 0.9)
M_Window = mat("MAT_Window", (0.23, 0.40, 0.36), 0.55)
M_Iron = mat("MAT_Iron", (0.17, 0.24, 0.27), 0.72)
M_Rust = mat("MAT_Rust", (0.54, 0.38, 0.31), 0.78)
M_TileRed = mat("MAT_TileRed", (0.55, 0.22, 0.16), 0.8)
M_Wool = mat("MAT_Wool", (0.93, 0.91, 0.85), 0.95)
M_SheepFace = mat("MAT_SheepFace", (0.18, 0.14, 0.12), 0.7)
M_Foliage = mat("MAT_Foliage", (0.25, 0.48, 0.18), 0.9)
M_SkyHint = mat("MAT_SkyHint", (0.0, 0.51, 0.70), 1.0)


def build_env(col):
    clear_collection_objects(col)
    ground = add_cube("AST_Meadow_Ground", (48, 36, 0.2), (0, 0, -0.1), col, M_Grass)
    # gentle ridge bump via shape — keep flat for clarity
    ridge = add_cube("AST_Meadow_Ridge", (18, 10, 1.2), (-8, 6, 0.4), col, M_GrassDark)
    # sun
    light_data = bpy.data.lights.new("SUN_M3", type="SUN")
    light_data.energy = 3.2
    light_data.angle = math.radians(4)
    light = bpy.data.objects.new("SUN_M3", light_data)
    light.rotation_euler = Euler((math.radians(48), math.radians(15), math.radians(-35)), "XYZ")
    link(light, col)
    # camera overview
    cam_data = bpy.data.cameras.new("CAM_M3_Overview")
    cam_data.lens = 40
    cam_data.sensor_width = 36
    cam = bpy.data.objects.new("CAM_M3_Overview", cam_data)
    cam.location = (18, -22, 10)
    cam.rotation_euler = Euler((math.radians(68), 0, math.radians(38)), "XYZ")
    link(cam, col)
    sc().camera = cam
    # world
    world = bpy.data.worlds.get("World_M3") or bpy.data.worlds.new("World_M3")
    sc().world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.45, 0.72, 0.90, 1.0)
        bg.inputs[1].default_value = 0.85
    return ground


def build_cabin(name, loc, col, *, roof="thatch", width=5.2, depth=4.2, wall_h=2.4, yaw=0.0, porch=False, wood_walls=False):
    """Simple readable cottage: foundation, walls, pitched roof, chimney, door, windows."""
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_size = 0.5
    empty.location = loc
    empty.rotation_euler = Euler((0, 0, yaw), "XYZ")
    link(empty, col)

    wall_mat = M_Wood if wood_walls else M_Wall
    roof_mat = M_Thatch if roof == "thatch" else (M_TileRed if roof == "tile" else M_Shingle)

    # foundation
    found = add_cube(f"{name}_Found", (width + 0.3, depth + 0.3, 0.35), (0, 0, 0.175), col, M_Stone)
    found.parent = empty

    # walls
    walls = add_cube(f"{name}_Walls", (width, depth, wall_h), (0, 0, 0.35 + wall_h / 2), col, wall_mat)
    walls.parent = empty

    # pitched roof: two slabs
    roof_z = 0.35 + wall_h + 0.15
    for side, sx in (("L", -1), ("R", 1)):
        slab = add_cube(f"{name}_Roof_{side}", (width * 0.62, depth + 0.45, 0.18), (sx * width * 0.22, 0, roof_z + 0.55), col, roof_mat)
        slab.rotation_euler = Euler((0, math.radians(sx * -32), 0), "XYZ")
        slab.parent = empty

    # ridge fill
    ridge = add_cube(f"{name}_Ridge", (0.35, depth + 0.2, 0.9), (0, 0, roof_z + 0.85), col, roof_mat)
    ridge.parent = empty

    # chimney
    chim = add_cube(f"{name}_Chimney", (0.55, 0.55, 1.4), (width * 0.28, -depth * 0.15, roof_z + 1.5), col, M_Stone)
    chim.parent = empty

    # door
    door = add_cube(f"{name}_Door", (0.95, 0.12, 1.9), (0, depth / 2 + 0.02, 0.35 + 0.95), col, M_WoodDark)
    door.parent = empty

    # windows
    for wx in (-width * 0.28, width * 0.28):
        win = add_cube(f"{name}_Win_{wx:.1f}", (0.7, 0.1, 0.7), (wx, depth / 2 + 0.02, 0.35 + 1.55), col, M_Window)
        win.parent = empty
        frame = add_cube(f"{name}_Frame_{wx:.1f}", (0.82, 0.08, 0.82), (wx, depth / 2 + 0.05, 0.35 + 1.55), col, M_Wood)
        frame.parent = empty

    if porch:
        porch_deck = add_cube(f"{name}_Porch", (width * 0.55, 1.4, 0.12), (0, depth / 2 + 0.75, 0.4), col, M_Wood)
        porch_deck.parent = empty
        for px in (-0.9, 0.9):
            post = add_cylinder(f"{name}_Post_{px}", 0.07, 1.8, (px, depth / 2 + 1.2, 1.25), col, M_Wood, vertices=8)
            post.parent = empty

    # grass tuft near door
    tuft = add_cube(f"{name}_Bush", (0.9, 0.6, 0.55), (width * 0.35, depth / 2 + 0.55, 0.35), col, M_Foliage)
    tuft.parent = empty
    return empty


def build_sheep(name, loc, col, *, scale=1.0, yaw=0.0, head_down=False, lying=False):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_size = 0.3
    empty.location = loc
    empty.rotation_euler = Euler((0, 0, yaw), "XYZ")
    empty.scale = (scale, scale, scale)
    link(empty, col)

    if lying:
        body = add_uv_sphere(f"{name}_Body", 0.55, (0, 0, 0.35), col, M_Wool, 14, 10)
        body.scale = (1.35, 0.95, 0.7)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.transform_apply(scale=True)
        body.parent = empty
        head = add_uv_sphere(f"{name}_Head", 0.22, (0.55, 0, 0.38), col, M_SheepFace, 12, 8)
        head.parent = empty
        return empty

    body = add_uv_sphere(f"{name}_Body", 0.48, (0, 0, 0.72), col, M_Wool, 14, 10)
    body.scale = (1.25, 0.95, 1.05)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(scale=True)
    body.parent = empty

    # wool clumps
    for i, offset in enumerate(((0.25, 0.15, 0.2), (-0.2, -0.1, 0.25), (0.05, 0.25, 0.15), (-0.15, 0.2, -0.05))):
        clump = add_uv_sphere(f"{name}_Wool{i}", 0.22, (offset[0], offset[1], 0.72 + offset[2]), col, M_Wool, 10, 8)
        clump.parent = empty

    head_z = 0.55 if head_down else 0.85
    head_x = 0.62
    head = add_uv_sphere(f"{name}_Head", 0.2, (head_x, 0, head_z), col, M_SheepFace, 12, 8)
    if head_down:
        head.rotation_euler = Euler((0, math.radians(35), 0), "XYZ")
    head.parent = empty

    # ears
    for ey in (-0.12, 0.12):
        ear = add_cube(f"{name}_Ear_{ey}", (0.08, 0.05, 0.12), (head_x + 0.05, ey, head_z + 0.12), col, M_SheepFace)
        ear.parent = empty

    # legs
    for lx, ly in ((0.25, 0.18), (0.25, -0.18), (-0.28, 0.18), (-0.28, -0.18)):
        leg = add_cylinder(f"{name}_Leg_{lx}_{ly}", 0.055, 0.55, (lx, ly, 0.28), col, M_SheepFace, vertices=8)
        leg.parent = empty

    return empty


def build_moving_castle(col, origin=(0, 8, 0)):
    clear_collection_objects(col)
    root = bpy.data.objects.new("AST_MovingCastle", None)
    root.empty_display_size = 2.0
    root.location = origin
    link(root, col)

    # main dark metal hull — asymmetrical bulk
    hull = add_cube("AST_Castle_Hull", (10.5, 7.5, 5.5), (0, 0, 4.2), col, M_Iron)
    hull.parent = root

    belly = add_cube("AST_Castle_Belly", (8.5, 6.2, 3.2), (-0.8, 0.4, 2.0), col, M_Rust)
    belly.parent = root

    # snout / face
    snout = add_cube("AST_Castle_Snout", (3.2, 2.4, 2.0), (6.2, 0, 3.2), col, M_Iron)
    snout.parent = root
    for ey, ex in ((0.7, 5.3), (-0.7, 5.3)):
        eye = add_cylinder(f"AST_Castle_Eye_{ey}", 0.55, 0.35, (ex, ey, 4.6), col, M_Window, vertices=16, rotation=(0, math.radians(90), 0))
        eye.parent = root

    # bird-like legs
    leg_specs = [
        ("FL", (2.5, 2.2, 0), 18, -12),
        ("FR", (2.5, -2.2, 0), 18, 12),
        ("BL", (-2.8, 2.4, 0), -8, -15),
        ("BR", (-2.8, -2.4, 0), -8, 15),
    ]
    for tag, (lx, ly, _), pitch, roll in leg_specs:
        hip = add_cylinder(f"AST_Castle_Hip_{tag}", 0.35, 1.2, (lx, ly, 1.6), col, M_Iron, 10)
        hip.parent = root
        thigh = add_cylinder(f"AST_Castle_Thigh_{tag}", 0.22, 2.4, (lx + 0.3, ly, 0.5), col, M_Iron, 10)
        thigh.rotation_euler = Euler((math.radians(roll * 0.3), math.radians(pitch), 0), "XYZ")
        thigh.parent = root
        shin = add_cylinder(f"AST_Castle_Shin_{tag}", 0.16, 2.0, (lx + 0.9, ly * 1.05, -0.7), col, M_Rust, 8)
        shin.rotation_euler = Euler((math.radians(roll * 0.2), math.radians(pitch * 0.5), 0), "XYZ")
        shin.parent = root
        foot = add_cube(f"AST_Castle_Foot_{tag}", (0.9, 0.45, 0.2), (lx + 1.3, ly * 1.1, -1.55), col, M_Iron)
        foot.parent = root

    # fins / wings
    for side, sy in (("L", 1), ("R", -1)):
        fin = add_cube(f"AST_Castle_Fin_{side}", (3.5, 0.25, 2.2), (-3.5, sy * 4.2, 3.5), col, M_Iron)
        fin.rotation_euler = Euler((math.radians(sy * 25), math.radians(-15), math.radians(sy * 8)), "XYZ")
        fin.parent = root

    # chimneys / pipes
    for i, (cx, cy, h, r) in enumerate(((-1.5, 1.2, 3.2, 0.28), (0.8, -1.5, 4.0, 0.35), (-3.2, 0.2, 2.6, 0.22), (2.0, 1.8, 2.2, 0.18))):
        pipe = add_cylinder(f"AST_Castle_Pipe_{i}", r, h, (cx, cy, 6.5 + h / 2), col, M_Rust if i % 2 else M_Iron, 10)
        pipe.parent = root
        cap = add_cylinder(f"AST_Castle_Cap_{i}", r * 1.35, 0.2, (cx, cy, 6.5 + h + 0.1), col, M_Iron, 10)
        cap.parent = root

    # bent pipe
    bent = add_cylinder("AST_Castle_BentPipe", 0.2, 3.5, (4.5, -2.5, 5.5), col, M_Rust, 10, rotation=(0, math.radians(55), math.radians(20)))
    bent.parent = root

    # houses grafted on hull
    house_defs = [
        ("H1", (-2.2, 1.5, 7.0), 2.6, 2.2, 2.0, math.radians(12), "tile"),
        ("H2", (0.6, 2.0, 7.2), 2.2, 2.0, 1.8, math.radians(-8), "tile"),
        ("H3", (2.8, 0.6, 7.4), 2.4, 2.1, 1.9, math.radians(20), "tile"),
        ("H4", (-0.5, -1.8, 6.9), 2.0, 1.8, 1.7, math.radians(5), "shingle"),
    ]
    for tag, (hx, hy, hz), w, d, hh, yaw, roof in house_defs:
        local = build_cabin(
            f"AST_CastleHouse_{tag}",
            (0, 0, 0),
            col,
            roof=roof,
            width=w,
            depth=d,
            wall_h=hh,
            yaw=0,
            porch=False,
            wood_walls=False,
        )
        # re-parent cabin empty under castle and place
        local.parent = root
        local.location = (hx, hy, hz)
        local.rotation_euler = Euler((0, 0, yaw), "XYZ")
        local.scale = (0.55, 0.55, 0.55)

    # balcony
    balc = add_cube("AST_Castle_Balcony", (1.6, 0.7, 0.12), (3.8, 2.6, 6.6), col, M_Wood)
    balc.parent = root
    rail = add_cube("AST_Castle_Rail", (1.6, 0.08, 0.55), (3.8, 2.9, 6.9), col, M_Iron)
    rail.parent = root

    # foliage clumps between houses
    for i, (fx, fy, fz) in enumerate(((-1.0, 2.6, 7.3), (1.8, 2.4, 7.5), (0.2, -2.5, 7.0), (-3.0, -0.5, 6.8))):
        bush = add_uv_sphere(f"AST_Castle_Bush_{i}", 0.7, (fx, fy, fz), col, M_Foliage, 12, 8)
        bush.scale = (1.2, 1.0, 0.85)
        bpy.context.view_layer.objects.active = bush
        bpy.ops.object.transform_apply(scale=True)
        bush.parent = root

    # laundry / flags strip
    for i in range(5):
        flag = add_cube(f"AST_Castle_Flag_{i}", (0.08, 0.35, 0.45), (4.2 + i * 0.15, -3.2, 6.2 + (i % 2) * 0.15), col, [M_TileRed, M_Thatch, M_Window, M_Wool, M_Foliage][i])
        flag.parent = root

    # turret
    turret = add_cylinder("AST_Castle_Turret", 0.7, 2.2, (-4.0, -2.0, 8.0), col, M_Iron, 12)
    turret.parent = root
    dome = add_uv_sphere("AST_Castle_Dome", 0.75, (-4.0, -2.0, 9.2), col, M_Rust, 12, 8)
    dome.parent = root

    return root


def build_all():
    bpy.context.window.scene = sc()
    root = ensure_col("JPL_M3_Props")
    col_env = ensure_col("COL_Env", root)
    col_cabin = ensure_col("COL_Cabins", root)
    col_sheep = ensure_col("COL_Sheep", root)
    col_castle = ensure_col("COL_MovingCastle", root)

    build_env(col_env)

    clear_collection_objects(col_cabin)
    build_cabin("AST_Cabin_ThatchA", (-12, -4, 0), col_cabin, roof="thatch", yaw=math.radians(18), porch=False)
    build_cabin("AST_Cabin_ThatchB", (-7, -6.5, 0), col_cabin, roof="thatch", width=4.4, depth=3.6, yaw=math.radians(-12), wood_walls=True)
    build_cabin("AST_Cabin_ShinglePond", (-14, 2, 0), col_cabin, roof="shingle", width=5.5, depth=4.5, wall_h=2.5, yaw=math.radians(35), porch=True)
    build_cabin("AST_Cabin_Shed", (-9.5, -1.5, 0), col_cabin, roof="shingle", width=3.2, depth=2.6, wall_h=2.0, yaw=math.radians(5), wood_walls=True)

    clear_collection_objects(col_sheep)
    flock = [
        ("AST_Sheep_01", (-3.5, -3.0, 0), 1.0, 0.4, True, False),
        ("AST_Sheep_02", (-2.2, -2.2, 0), 1.05, -0.8, False, False),
        ("AST_Sheep_03", (-1.0, -3.4, 0), 0.95, 2.2, False, False),
        ("AST_Sheep_04", (-0.2, -1.8, 0), 1.1, 1.1, True, False),
        ("AST_Sheep_05", (0.8, -2.8, 0), 0.72, -0.3, False, False),  # lamb
        ("AST_Sheep_06", (1.6, -1.5, 0), 1.0, 2.8, False, False),
        ("AST_Sheep_07", (-2.8, -4.2, 0), 1.0, 0.2, False, True),
        ("AST_Sheep_08", (0.2, -4.0, 0), 0.98, -1.6, False, False),
    ]
    for name, loc, scl, yaw, head_down, lying in flock:
        build_sheep(name, loc, col_sheep, scale=scl, yaw=yaw, head_down=head_down, lying=lying)

    build_moving_castle(col_castle, origin=(2, 10, 1.6))

    # EEVEE-ish preview settings
    sc().render.engine = "BLENDER_EEVEE"
    sc().render.resolution_x = 1600
    sc().render.resolution_y = 900

    n = len(sc().objects)
    print(f"BUILD_OK objects={n} cabins={len(col_cabin.objects)} sheep={len(col_sheep.objects)} castle={len(col_castle.objects)}")
    return n


if __name__ == "__main__":
    build_all()
