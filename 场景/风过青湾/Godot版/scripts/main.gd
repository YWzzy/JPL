extends Node
## 《风过青湾》河弯样区：把 Blender 里做好的地形、河、植被搬进 Godot 实时渲染。
## 数据沿用 Blender 的坐标（Z 朝上，下称"数据坐标"），挂在一个转了 -90° 的根节点下面，
## 所以相机、风、太阳都可以直接用 Blender 里的数值。

const DATA := "res://data/"
const SUN := Vector3(-0.51917, -0.51917, 0.67891) # 数据坐标，指向太阳
const CAST := ["leaf", "core", "bark", "twig", "petal", "rock", "soil", "meadow"] # 投影子的种类
const FOLIAGE := ["leaf", "carpet", "meadow", "petal"]                   # 双面的种类
const CORE_N := 1401   # 高度图：1401×1401，每格 2 m，从 -1400 m 起
const NO_WATER := -9000.0
## Blender 里按主镜头远近撒的草（只在主镜头附近有）。这里不用它们的位置，改由草圈跟着相机铺满各处。
const SCATTER := ["Carpet", "Clump", "Far"]
## 草圈：用 Blender 里做好的草簇原型。half 半边长（米），grid 每边格数，size 大小范围，fade 离相机多远开始出现，
## cast 投影子，mirror 进倒影（这两项都要多画几遍，只给数量少、看得出差别的）
const RINGS := [
	{"protos": "VEG_Proto_Carpet_", "half": 14.0, "grid": 64, "size": Vector2(0.9, 1.5)},
	{"protos": "VEG_Proto_Carpet_", "half": 46.0, "grid": 72, "size": Vector2(1.9, 3.0), "fade": Vector2(9, 13)},
	{"protos": "VEG_Proto_Carpet_", "half": 150.0, "grid": 72, "size": Vector2(4.0, 7.0), "fade": Vector2(30, 42)},
	{"protos": "VEG_Proto_Blade_", "half": 40.0, "grid": 18, "size": Vector2(0.8, 1.25), "cast": true, "mirror": true},
	{"protos": "VEG_Proto_Fine_", "half": 40.0, "grid": 18, "size": Vector2(0.8, 1.3), "cast": true, "mirror": true},
	{"protos": "VEG_Proto_Sedge_", "half": 26.0, "grid": 22, "size": Vector2(0.8, 1.25), "water": 1.0, "cast": true, "mirror": true},
	{"protos": "VEG_Proto_Flower_", "half": 36.0, "grid": 32, "size": Vector2(0.75, 1.2), "patch": 1.0},
]
const TOUR := ["BankDetail", "BankDetailShift", "TexTrunk", "TexStone", "RiverLow", "BankReverse"]

var root: Node3D
var cam: Camera3D
var mirror_vp: SubViewport
var mirror_cam: Camera3D
var river_mat: ShaderMaterial
var hud: Control
var hud_name: Label
var hud_stat: Label

var height_tex: ImageTexture
var land_tex: ImageTexture
var ground := PackedFloat32Array()
var water := PackedFloat32Array()
var shots: Array = []

var pos := Vector3(75.12, -91.21, 23.38) # 相机位置（数据坐标）
var look := Basis.IDENTITY               # 相机朝向（数据坐标；-Z 是视线，Y 是上）
var lens := 26.0                         # 等效焦距，36 mm 片幅宽
var home := Vector3.ZERO  # 当前机位的原位
var pending := ""         # 淡出以后要切过去的机位
var veil: ColorRect       # 切机位时盖在画面上的一层
var veil_to := 0.0
var tour := false         # 自动巡游：每个机位停 9 秒，缓缓推或移
var tour_clock := 0.0
var tour_index := 0
var drift := 0.0
var clock := 40.0     # 风的时间
var water_z := 21.0
var dragging := false
var args := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if args.has("shot") or args.has("bench") or args.has("film"): _offscreen_window()
	var t0 := Time.get_ticks_msec()
	root = Node3D.new(); root.name = "World"; root.rotation = Vector3(-PI / 2, 0, 0); add_child(root)
	_build_sky_and_sun()
	_load_heights()
	_load_world()
	_load_plants()
	_build_life()
	_build_cameras()
	_build_hud()
	shots = JSON.parse_string(FileAccess.get_file_as_string(DATA + "cameras.json"))
	go("BankDetail", true)
	print("载入用时 %d ms" % (Time.get_ticks_msec() - t0))
	get_viewport().size_changed.connect(_fit_mirror)
	if args.has("shot"): _run_shots()
	elif args.has("bench"): _run_bench()
	elif not args.has("still"): start_tour()


## 出图、测速、录片时用：窗口缩成屏幕角上的一小块并保持在最前（macOS 上窗口被别的窗口盖住就不再出帧），
## 画面仍按 --size=宽x高（默认 1600x900）渲染，不占用正在用电脑的人的屏幕。
func _offscreen_window() -> void:
	var size := Vector2i(1600, 900)
	if args.has("size"):
		var wh := String(args.size).split("x"); size = Vector2i(int(wh[0]), int(wh[1]))
	var w := get_window()
	w.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	w.content_scale_size = size
	w.unfocusable = true; w.always_on_top = true
	w.size = Vector2i(384, 216)
	var screen := DisplayServer.screen_get_usable_rect()
	w.position = screen.position + screen.size - w.size - Vector2i(24, 24)


# ---------- 资源 ----------

func _texture(file: String, mipmaps := true) -> ImageTexture:
	var img := Image.load_from_file(ProjectSettings.globalize_path(DATA + file))
	img.flip_y() # 数据里的 UV 以图的左下角为原点
	if mipmaps: img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


## 贴图的平均色（线性）：着色器里用"贴图 ÷ 平均色"当明暗纹理，不改变原来的色相
func _mean_color(file: String) -> Vector3:
	var img := Image.load_from_file(ProjectSettings.globalize_path(DATA + file))
	var sum := Vector3.ZERO
	for y in 24:
		for x in 24:
			var c := img.get_pixel(x * img.get_width() / 24, y * img.get_height() / 24).srgb_to_linear()
			sum += Vector3(c.r, c.g, c.b)
	return sum / 576.0


func _material(shader: String, params := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	for k in params: m.set_shader_parameter(k, params[k])
	return m


static func _floats(bin: PackedByteArray, spec: Array) -> PackedFloat32Array:
	return bin.slice(int(spec[0]), int(spec[0]) + int(spec[1]) * 4).to_float32_array()


static func _vec3s(f: PackedFloat32Array) -> PackedVector3Array:
	var out := PackedVector3Array(); out.resize(f.size() / 3)
	for i in out.size(): out[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
	return out


static func _vec2s(f: PackedFloat32Array) -> PackedVector2Array:
	var out := PackedVector2Array(); out.resize(f.size() / 2)
	for i in out.size(): out[i] = Vector2(f[i * 2], f[i * 2 + 1])
	return out


# ---------- 天空和太阳 ----------

func _build_sky_and_sun() -> void:
	var sun_g := Vector3(SUN.x, SUN.z, -SUN.y)
	RenderingServer.global_shader_parameter_set("wb_sun", SUN)
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = _material("sky", {"sun_dir": sun_g})
	# 颜色全是画出来的：不要环境光和反射，色调映射保持线性
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.BLACK
	env.ambient_light_energy = 0.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)

	var sun := DirectionalLight3D.new()
	sun.basis = Basis.looking_at(-sun_g, Vector3.UP)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 260.0
	sun.directional_shadow_split_1 = 0.06
	sun.directional_shadow_split_2 = 0.18
	sun.directional_shadow_split_3 = 0.45
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 0.6
	add_child(sun)


# ---------- 高度 ----------

func _load_heights() -> void:
	var f := FileAccess.open(DATA + "height.bin", FileAccess.READ)
	ground = f.get_buffer(CORE_N * CORE_N * 4).to_float32_array()
	water = f.get_buffer(CORE_N * CORE_N * 4).to_float32_array()
	# 同一份高度再交给显卡：每个像素两个浮点数（地面高度、水面高度），草圈在顶点着色器里查它落地
	f.seek(f.get_length() - CORE_N * CORE_N * 8)
	height_tex = ImageTexture.create_from_image(Image.create_from_data(CORE_N, CORE_N, false, Image.FORMAT_RGF, f.get_buffer(CORE_N * CORE_N * 8)))


func ground_at(x: float, y: float) -> float:
	var gx := clampf((x + 1400.0) / 2.0, 0.0, CORE_N - 1.001)
	var gy := clampf((y + 1400.0) / 2.0, 0.0, CORE_N - 1.001)
	var ix := int(gx); var iy := int(gy); var fx := gx - ix; var fy := gy - iy; var i := iy * CORE_N + ix
	return lerpf(lerpf(ground[i], ground[i + 1], fx), lerpf(ground[i + CORE_N], ground[i + CORE_N + 1], fx), fy)


func water_at(x: float, y: float) -> float:
	var ix := clampi(roundi((x + 1400.0) / 2.0), 0, CORE_N - 1)
	var iy := clampi(roundi((y + 1400.0) / 2.0), 0, CORE_N - 1)
	return water[iy * CORE_N + ix]


# ---------- 地形、河、海、云 ----------

func _load_world() -> void:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA + "world.json"))
	var bin := FileAccess.get_file_as_bytes(DATA + "world.bin")
	var shadow_core := _texture("world-shadow-core.png", false)
	var shadow_outer := _texture("world-shadow-outer.png", false)
	var land := {
		"shadow_core": shadow_core, "shadow_outer": shadow_outer,
		"meadow_map": _texture("TEX_Ground_Meadow.png"), "cliff_map": _texture("TEX_Cliff.png"),
		"meadow_mean": _mean_color("TEX_Ground_Meadow.png"), "cliff_mean": _mean_color("TEX_Cliff.png"),
	}
	land_tex = _texture("world-land-core.png")
	var land_core := _material("land", land.merged({"color_map": land_tex, "haze_scale": 11000.0}))
	var land_outer := _material("land", land.merged({"color_map": _texture("world-land-outer.png"), "haze_scale": 6000.0}))
	river_mat = _material("river", {"shadow_core": shadow_core})
	var mats := {
		"landCore": land_core, "landOuter": land_outer, "river": river_mat, "cloud": _material("cloud"),
		"sea": _material("sea", {
			"depth_core": _texture("world-depth-core.png", false), "depth_outer": _texture("world-depth-outer.png", false),
			"shadow_core": shadow_core, "shadow_outer": shadow_outer}),
	}
	for m: Dictionary in doc.meshes:
		var arr := []; arr.resize(Mesh.ARRAY_MAX)
		var fmt := 0
		arr[Mesh.ARRAY_VERTEX] = _vec3s(_floats(bin, m.position))
		if m.kind != "cloud": arr[Mesh.ARRAY_NORMAL] = _vec3s(_floats(bin, m.normal))
		if m.has("uv"): arr[Mesh.ARRAY_TEX_UV] = _vec2s(_floats(bin, m.uv))
		if m.has("fields"): # 河：每个顶点 4 个数（离岸、陡急、入海、备用）
			arr[Mesh.ARRAY_CUSTOM0] = _floats(bin, m.fields)
			fmt = Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		if m.has("tone"):   # 云：每个顶点 1 个明暗值
			arr[Mesh.ARRAY_CUSTOM0] = _floats(bin, m.tone)
			fmt = Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		arr[Mesh.ARRAY_INDEX] = bin.slice(int(m.index[0]), int(m.index[0]) + int(m.index[1]) * 4).to_int32_array()
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, fmt)
		var mi := MeshInstance3D.new()
		mi.name = m.name; mi.mesh = mesh; mi.material_override = mats[m.kind]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF # 山和云的影子是烘焙好的
		if m.kind == "river": mi.layers = 2 # 倒影相机不拍河面自己
		root.add_child(mi)


# ---------- 河弯的植被和岸石 ----------

func _load_plants() -> void:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA + "plants.json"))
	var bin := FileAccess.get_file_as_bytes(DATA + "plants.bin")
	var maps := {}
	for kind: String in doc.textures: maps[kind] = _texture(doc.textures[kind])
	var meshes: Array[ArrayMesh] = []
	var by_name := {}
	for g: Dictionary in doc.geometries:
		var arr := []; arr.resize(Mesh.ARRAY_MAX)
		var fmt := 0
		var at: Dictionary = g.attrs
		arr[Mesh.ARRAY_VERTEX] = _vec3s(_floats(bin, at.position))
		arr[Mesh.ARRAY_NORMAL] = _vec3s(_floats(bin, at.normal))
		# 顶点色有大于 1 的提亮值，Godot 自带的顶点色只有 8 位会被截断，所以放进自定义通道
		arr[Mesh.ARRAY_CUSTOM2] = _floats(bin, at.color)
		fmt |= Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT
		if at.has("uv"): arr[Mesh.ARRAY_TEX_UV] = _vec2s(_floats(bin, at.uv))
		if at.has("surface"):
			arr[Mesh.ARRAY_CUSTOM0] = _floats(bin, at.surface)
			fmt |= Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		if at.has("ground"):
			arr[Mesh.ARRAY_CUSTOM1] = _floats(bin, at.ground)
			fmt |= Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT
		var o := int(g.indices[0]); var n := int(g.indices[1])
		var idx := PackedInt32Array(); idx.resize(n)
		for i in range(0, n, 3): # 三角形换个绕向：Godot 的正面是顺时针
			idx[i] = bin.decode_u16(o + i * 2); idx[i + 1] = bin.decode_u16(o + i * 2 + 4); idx[i + 2] = bin.decode_u16(o + i * 2 + 2)
		arr[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, fmt)
		meshes.append(mesh); by_name[g.name] = mesh

	var mats := {}
	for d: Dictionary in doc.draws:
		var g: Dictionary = doc.geometries[int(d.geometry)]
		if d.layer in SCATTER: continue
		var kind: String = g.material
		if not mats.has(kind):
			var defines: Array[String] = []
			if g.attrs.has("surface"): defines.append("HAS_SURFACE")
			if g.attrs.has("ground"): defines.append("HAS_GROUND")
			var mat := ShaderMaterial.new(); mat.shader = _plant_shader(kind, defines)
			if maps.has(kind): mat.set_shader_parameter("paint_map", maps[kind])
			mats[kind] = mat
		var count := int(d.count)
		var src := _floats(bin, d.instances) # 每个实例 15 个数：3×4 变换 + 颜色
		var buf := PackedFloat32Array(); buf.resize(count * 16)
		for i in count:
			var a := i * 15; var b := i * 16
			for k in 15: buf[b + k] = src[a + k]
			buf[b + 15] = 1.0
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true
		mm.mesh = meshes[int(d.geometry)]; mm.instance_count = count; mm.buffer = buf
		var mi := MultiMeshInstance3D.new()
		mi.name = "%s_%s" % [d.layer, g.name]; mi.multimesh = mm; mi.material_override = mats[kind]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if kind in CAST else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
	_build_rings(doc, by_name)


func _plant_shader(kind: String, defines: Array[String]) -> Shader:
	var code := "shader_type spatial;\nrender_mode skip_vertex_transform, ambient_light_disabled, specular_disabled%s;\n" % (", cull_disabled" if kind in FOLIAGE else "")
	code += "#define KIND_%s\n" % kind.to_upper()
	if kind in FOLIAGE: code += "#define FOLIAGE\n"
	for d in defines: code += "#define %s\n" % d
	var sh := Shader.new(); sh.code = code + "#include \"res://shaders/plant.gdshaderinc\"\n"
	return sh


## 草圈：每个原型一组实例，位置全在着色器里按相机所在的格子算（见 plant.gdshaderinc 的 RING 一段）
func _build_rings(doc: Dictionary, by_name: Dictionary) -> void:
	var shaders := {}
	var seed := 0
	for ring: Dictionary in RINGS:
		for g: Dictionary in doc.geometries:
			if not String(g.name).begins_with(ring.protos): continue
			var kind: String = g.material
			if not shaders.has(kind): shaders[kind] = _plant_shader(kind, ["RING"])
			var mat := ShaderMaterial.new(); mat.shader = shaders[kind]
			seed += 1
			var grid: int = ring.grid
			mat.set_shader_parameter("ring_half", ring.half); mat.set_shader_parameter("ring_grid", grid)
			mat.set_shader_parameter("ring_size", ring.size); mat.set_shader_parameter("ring_seed", float(seed))
			mat.set_shader_parameter("ring_fade_in", ring.get("fade", Vector2(-2, -1)))
			mat.set_shader_parameter("ring_water", ring.get("water", 0.0)); mat.set_shader_parameter("ring_patch", ring.get("patch", 0.0))
			mat.set_shader_parameter("height_map", height_tex); mat.set_shader_parameter("land_map", land_tex)
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = by_name[g.name]; mm.instance_count = grid * grid
			var mi := MultiMeshInstance3D.new()
			mi.name = "Ring_%s_%d" % [g.name, int(ring.half)]; mi.multimesh = mm; mi.material_override = mat
			mi.custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5)) # 位置在着色器里算，引擎不知道，别裁掉
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if ring.get("cast", false) else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.layers = 1 if ring.get("mirror", false) else 4 # 第 3 层不进倒影
			root.add_child(mi)


# ---------- 飞絮和鸟 ----------

func _build_life() -> void:
	var far := AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
	var motes := MultiMesh.new(); motes.transform_format = MultiMesh.TRANSFORM_3D
	motes.mesh = QuadMesh.new(); motes.instance_count = 320
	var mi := MultiMeshInstance3D.new(); mi.name = "Motes"; mi.multimesh = motes; mi.material_override = _material("motes")
	mi.custom_aabb = far; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.layers = 4
	root.add_child(mi)
	# 一只鸟：左右各两段翅膀，共 5 个点（x 翼展，y 前后）
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, 0.10, 0), Vector3(-0.45, -0.16, 0), Vector3(0, 0.05, 0), Vector3(0, -0.30, 0), Vector3(0.45, -0.16, 0), Vector3(1, 0.10, 0)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 1, 3, 2, 2, 3, 4, 2, 4, 5])
	var bird := ArrayMesh.new(); bird.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var birds := MultiMesh.new(); birds.transform_format = MultiMesh.TRANSFORM_3D; birds.mesh = bird; birds.instance_count = 11
	var bi := MultiMeshInstance3D.new(); bi.name = "Birds"; bi.multimesh = birds; bi.material_override = _material("birds")
	bi.custom_aabb = far; bi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(bi)


# ---------- 相机 ----------

func _build_cameras() -> void:
	cam = Camera3D.new(); cam.near = 0.12; cam.far = 80000.0; cam.keep_aspect = Camera3D.KEEP_WIDTH
	root.add_child(cam); cam.make_current()
	# 倒影：把相机沿水面翻到水下再拍一张，河面按屏幕位置去取
	mirror_vp = SubViewport.new(); mirror_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(mirror_vp)
	mirror_cam = Camera3D.new(); mirror_cam.near = 0.12; mirror_cam.far = 80000.0; mirror_cam.keep_aspect = Camera3D.KEEP_WIDTH
	mirror_cam.cull_mask = 1
	mirror_vp.add_child(mirror_cam); mirror_cam.make_current()
	river_mat.set_shader_parameter("mirror_tex", mirror_vp.get_texture())
	river_mat.set_shader_parameter("mirror_amount", 0.0 if args.has("nomirror") else 1.0)
	_fit_mirror()
	if args.has("nomirror"): mirror_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED


func _fit_mirror() -> void:
	var s := get_viewport().get_visible_rect().size
	mirror_vp.size = Vector2i(maxi(int(s.x * 0.6), 16), maxi(int(s.y * 0.6), 16)) # 倒影会被水纹打碎，不需要满分辨率


## 切到某个机位。画面先淡出再切，不穿树穿山地飞过去
func go(id: String, instant := false) -> void:
	if not instant:
		pending = id; veil_to = 1.0; return
	for s: Dictionary in shots:
		if s.id != id: continue
		pos = Vector3(s.position[0], s.position[1], s.position[2]); home = pos
		# Blender 的 XYZ 欧拉角：先绕 X，再绕 Y，最后绕 Z
		look = Basis.from_euler(Vector3(s.euler[0], s.euler[1], s.euler[2]), EULER_ORDER_ZYX)
		lens = s.lens; drift = 0.0
		hud_name.text = s.name


func start_tour() -> void:
	tour = true; tour_clock = 0.0; tour_index = 0


func _step_camera(dt: float) -> void:
	veil.color.a = move_toward(veil.color.a, veil_to, dt / 0.45)
	if pending != "" and veil.color.a >= 1.0:
		go(pending, true); pending = ""; veil_to = 0.0
	if tour:
		drift += dt; tour_clock += dt
		# 单数机位往前推，双数机位横移，都带一点呼吸感
		var dolly := -look.z if tour_index % 2 == 0 else look.x
		pos = home + dolly * (0.11 * drift) + look.x * sin(drift * 0.35) * 0.05 + look.y * sin(drift * 0.27 + 1.0) * 0.03
		if tour_clock > 9.0 and pending == "":
			tour_clock = 0.0; tour_index = (tour_index + 1) % TOUR.size(); go(TOUR[tour_index])
	else:
		var move := Vector3.ZERO
		var f := -look.z; var flat := Vector3(f.x, f.y, 0).normalized(); var side := Vector3(flat.y, -flat.x, 0)
		if Input.is_physical_key_pressed(KEY_W): move += flat
		if Input.is_physical_key_pressed(KEY_S): move -= flat
		if Input.is_physical_key_pressed(KEY_D): move += side
		if Input.is_physical_key_pressed(KEY_A): move -= side
		if Input.is_physical_key_pressed(KEY_E): move.z += 1.0
		if Input.is_physical_key_pressed(KEY_Q): move.z -= 1.0
		if move != Vector3.ZERO:
			pos += move.normalized() * (38.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 7.0) * dt
	# 不钻地、不下水
	pos.z = maxf(pos.z, maxf(ground_at(pos.x, pos.y), water_at(pos.x, pos.y)) + 0.35)
	cam.transform = Transform3D(look, pos)
	cam.fov = rad_to_deg(2.0 * atan(18.0 / lens))


func _turn(dx: float, dy: float) -> void:
	var f := -look.z
	var yaw := atan2(f.y, f.x) - dx; var pitch := clampf(asin(clampf(f.z, -1.0, 1.0)) - dy, -1.45, 1.45)
	look = Basis.looking_at(Vector3(cos(pitch) * cos(yaw), cos(pitch) * sin(yaw), sin(pitch)), Vector3(0, 0, 1))


## 倒影所在的水面高度：取视线前方最近的一处河面
func _find_water() -> void:
	var f := -look.z; var flat := Vector3(f.x, f.y, 0)
	if flat.length() < 0.01: flat = Vector3(look.y.x, look.y.y, 0)
	flat = flat.normalized()
	for dist: float in [0.0, 4.0, 8.0, 14.0, 22.0, 32.0, 46.0, 64.0, 90.0, 130.0]:
		var w := water_at(pos.x + flat.x * dist, pos.y + flat.y * dist)
		if w > NO_WATER and w < pos.z:
			water_z = w; return


func _step_mirror() -> void:
	_find_water()
	RenderingServer.global_shader_parameter_set("wb_water_z", water_z)
	var x := look.x; var y := look.y; var z := look.z
	var b := Basis(Vector3(x.x, x.y, -x.z), -Vector3(y.x, y.y, -y.z), Vector3(z.x, z.y, -z.z))
	mirror_cam.global_transform = root.global_transform * Transform3D(b, Vector3(pos.x, pos.y, 2.0 * water_z - pos.z))
	mirror_cam.fov = cam.fov


func _process(dt: float) -> void:
	if not args.has("shot"): clock += dt
	RenderingServer.global_shader_parameter_set("wb_time", clock)
	_step_camera(dt)
	RenderingServer.global_shader_parameter_set("wb_eye", pos)
	_step_mirror()
	if hud.visible:
		hud_stat.text = "%d 帧/秒" % Engine.get_frames_per_second()


# ---------- 操作 ----------

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT or e.button_index == MOUSE_BUTTON_RIGHT:
			dragging = e.pressed
			if e.pressed: tour = false
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP: lens = minf(lens * 1.06, 135.0)
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN: lens = maxf(lens / 1.06, 14.0)
	elif e is InputEventMouseMotion and dragging:
		_turn(e.relative.x * 0.0032, e.relative.y * 0.0032)
	elif e is InputEventKey and e.pressed and not e.echo:
		var k: int = e.physical_keycode
		if k >= KEY_1 and k <= KEY_9 and k - KEY_1 < shots.size():
			tour = false; go(shots[k - KEY_1].id)
		elif k == KEY_SPACE:
			if tour: tour = false; home = pos
			else: start_tour(); go(TOUR[0])
		elif k == KEY_H: hud.visible = not hud.visible
		elif k == KEY_F:
			var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
		elif k == KEY_P: _save_screenshot()
		elif k == KEY_BRACKETRIGHT or k == KEY_BRACKETLEFT:
			var p: float = clampf(RenderingServer.global_shader_parameter_get("wb_wind_power") + (0.25 if k == KEY_BRACKETRIGHT else -0.25), 0.0, 3.0)
			RenderingServer.global_shader_parameter_set("wb_wind_power", p)
		elif k == KEY_ESCAPE: get_tree().quit()
		elif k in [KEY_W, KEY_A, KEY_S, KEY_D, KEY_Q, KEY_E]: tour = false


func _save_screenshot() -> void:
	var was := hud.visible; hud.visible = false
	await RenderingServer.frame_post_draw
	var dir := ProjectSettings.globalize_path("res://截图")
	DirAccess.make_dir_recursive_absolute(dir)
	get_viewport().get_texture().get_image().save_png("%s/风过青湾_%s.png" % [dir, Time.get_datetime_string_from_system().replace(":", "-")])
	hud.visible = was


# ---------- 界面 ----------

func _build_hud() -> void:
	var font := SystemFont.new()
	font.font_names = PackedStringArray(["Hiragino Sans GB", "STHeiti", "PingFang SC"])
	var layer := CanvasLayer.new(); add_child(layer)
	hud = Control.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT); hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(hud)
	var make := func(text: String, size: int, alpha: float) -> Label:
		var l := Label.new(); l.text = text
		l.add_theme_font_override("font", font); l.add_theme_font_size_override("font_size", size)
		l.add_theme_color_override("font_color", Color(1, 1, 1, alpha))
		l.add_theme_color_override("font_shadow_color", Color(0.05, 0.15, 0.2, 0.55))
		l.add_theme_constant_override("shadow_offset_x", 0); l.add_theme_constant_override("shadow_offset_y", 2)
		l.add_theme_constant_override("shadow_outline_size", 6)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hud.add_child(l); return l
	var title: Label = make.call("风过青湾", 30, 0.96); title.position = Vector2(36, 26)
	hud_name = make.call("", 17, 0.9); hud_name.position = Vector2(38, 70)
	var keys: Label = make.call("1–7 机位　空格 自动巡游　拖动 转视角　W A S D Q E 移动（Shift 加速）　滚轮 变焦　[ ] 风力　P 截图　F 全屏　H 隐藏文字", 14, 0.82)
	keys.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); keys.position = Vector2(38, -44)
	hud_stat = make.call("", 13, 0.7); hud_stat.set_anchors_preset(Control.PRESET_TOP_RIGHT); hud_stat.position = Vector2(-110, 30)
	if args.has("film"): keys.visible = false; hud_stat.visible = false # 录片子时只留片名和机位名
	if args.has("shot"): hud.visible = false
	veil = ColorRect.new(); veil.color = Color(0.93, 0.97, 0.98, 0.0); veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE; layer.add_child(veil)
	if not args.has("shot"): veil.color.a = 1.0 # 开场从白里淡入


# ---------- 出图自查：--shot=机位,机位 --out=目录 [--time=秒] ----------

func _run_shots() -> void:
	var out: String = args.get("out", ProjectSettings.globalize_path("res://截图"))
	DirAccess.make_dir_recursive_absolute(out)
	if args.has("time"): clock = float(args.time)
	if args.has("wind"): RenderingServer.global_shader_parameter_set("wb_wind_power", float(args.wind))
	if args.has("cloud"): RenderingServer.global_shader_parameter_set("wb_cloud", float(args.cloud))
	if args.has("hud"): hud.visible = true
	for id: String in String(args.shot).split(","):
		go(id, true)
		for i in int(args.get("frames", "12")): await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		if args.has("crop"): # 局部放大检查：--crop=x,y,宽,高
			var r := String(args.crop).split(",")
			img = img.get_region(Rect2i(int(r[0]), int(r[1]), int(r[2]), int(r[3])))
		img.save_png("%s/%s.png" % [out, id])
	get_tree().quit()


## 测帧耗时：--bench=机位 配合引擎参数 --disable-vsync，连跑 240 帧取平均
func _run_bench() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 0
	go(String(args.bench), true)
	for i in 30: await get_tree().process_frame
	var t0 := Time.get_ticks_usec()
	for i in 240: await get_tree().process_frame
	print("%s 平均每帧 %.2f ms（画面 %s，已画 %d 帧）" % [args.bench, (Time.get_ticks_usec() - t0) / 240000.0, get_viewport().get_visible_rect().size, Engine.get_frames_drawn()])
	get_tree().quit()
