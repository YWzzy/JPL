// 河弯的植被和岸石共用一份着色：脚本在前面加 shader_type、render_mode 和 #define KIND_xxx 再包含本文件。
// 颜色 = 顶点色（CUSTOM2）× 实例色（COLOR），都是 Blender 里画好的；这里只负责随风摆动和"亮面/暗面"的分档。
#include "res://shaders/common.gdshaderinc"

uniform sampler2D paint_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

#ifdef RING
// 草圈：不读实例的位置，而是以相机所在的格子为中心铺一圈；每个格子的随机数只跟格子编号有关，
// 所以相机怎么动，同一个地方长的都是同一丛草，圈的边缘靠缩放淡入淡出，看不到"刷出来"。
uniform float ring_half = 14.0;                // 圈的半边长（米）
uniform int ring_grid = 64;                    // 每边多少格（实例数 = 格数²）
uniform vec2 ring_size = vec2(.9, 1.5);        // 大小范围
uniform vec2 ring_fade_in = vec2(-2.0, -1.0);  // 离相机多远开始出现
uniform float ring_seed = 0.0;
uniform float ring_water = 0.0;                // 1：只长在水边
uniform float ring_patch = 0.0;                // 1：成片出现（花）
uniform sampler2D height_map : filter_linear, repeat_disable; // R 地面高度 G 水面高度
uniform sampler2D land_map : source_color, filter_linear, repeat_disable;
vec2 height_uv(vec2 p) { return ((p + 1400.0) / 2.0 + .5) / 1401.0; }
#endif

varying vec3 wpos;
varying vec3 wnor;
varying vec3 v_local;
varying vec3 v_lnor;
varying vec3 v_surface; // 岩石、土：x 贴地暗角 y 冷暖/融入地面 z 苔藓
varying vec3 v_ground;  // 土：脚下草地的颜色
varying vec3 v_tint;
varying vec3 v_inst;    // 实例色：草毯是脚下地面的颜色
varying vec3 v_petal;   // 花瓣的染色
varying float v_gust;
varying vec3 f_color;
varying vec3 f_aux;
varying vec3 f_ground;
varying float f_ndl;
varying float f_shade;
varying float f_haze;

void vertex() {
	v_local = VERTEX; v_lnor = NORMAL; v_tint = CUSTOM2.rgb;
#ifdef HAS_SURFACE
	v_surface = CUSTOM0.rgb;
#endif
#ifdef HAS_GROUND
	v_ground = CUSTOM1.rgb;
#endif
	v_inst = COLOR.rgb; v_petal = vec3(1.0);
#ifdef RING
	float cell = 2.0 * ring_half / float(ring_grid);
	vec2 id = floor(wb_eye.xy / cell) + vec2(float(INSTANCE_ID % ring_grid), float(INSTANCE_ID / ring_grid)) - float(ring_grid) * .5;
	vec4 h = wb_hash4(id + ring_seed * 37.0);
	vec2 rxy = (id + h.xy) * cell;
	vec2 gw = textureLod(height_map, height_uv(rxy), 0.0).rg;
	vec3 root = vec3(rxy, gw.r);
	vec3 land = textureLod(land_map, rxy / 2800.0 + .5, 0.0).rgb;
	// 只长在绿地上、不长在水里；圈边和近处按距离缩放
	float keep = smoothstep(.02, .10, land.g - max(land.r, land.b)) * step(gw.g, gw.r - .03);
	keep *= 1.0 - smoothstep(ring_half * .78, ring_half * .98, distance(rxy, wb_eye.xy));
	keep *= smoothstep(ring_fade_in.x, ring_fade_in.y, distance(root, wb_eye));
	if (ring_water > .5) {
		float e = 2.6;
		float wl = max(max(textureLod(height_map, height_uv(rxy + vec2(e, 0.)), 0.0).g, textureLod(height_map, height_uv(rxy - vec2(e, 0.)), 0.0).g),
			max(textureLod(height_map, height_uv(rxy + vec2(0., e)), 0.0).g, textureLod(height_map, height_uv(rxy - vec2(0., e)), 0.0).g));
		keep *= step(-100.0, wl) * (1.0 - smoothstep(.5, 1.1, gw.r - wl)) * step(.45, h.z);
	}
	if (ring_patch > .5) { // 九米一格，四成的格子里有一片花，同一片是同一种颜色
		vec2 pc = floor(rxy / 9.0); vec4 ph = wb_hash4(pc + 3.1);
		float r = 2.2 + 2.8 * ph.w;
		keep *= step(.60, ph.x) * (1.0 - smoothstep(r * .7, r, distance(rxy, (pc + .5 + (ph.yz - .5) * .5) * 9.0)));
		float kind = floor(wb_hash4(pc + 11.3).x * 3.999);
		v_petal = kind < .5 ? vec3(1.0) : (kind < 1.5 ? vec3(1.0, .60, .74) : (kind < 2.5 ? vec3(1.0, .86, .32) : vec3(.58, .72, 1.0)));
	}
	float turn = h.w * 6.2832; mat2 spin = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
	vec3 lp = VERTEX * mix(ring_size.x, ring_size.y, h.z) * keep; lp.xy = spin * lp.xy;
	vec3 ln = NORMAL; ln.xy = spin * ln.xy;
	vec3 w = root + lp;
#ifdef KIND_CARPET
	v_inst = land * (.86 + .28 * fract(h.z * 57.3));
#else
	v_inst = vec3(.93 + .14 * fract(h.z * 57.3));
#endif
#else
	vec3 w = to_web((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	vec3 root = to_web(MODEL_MATRIX[3].xyz);
	vec3 ln = to_web(MODEL_NORMAL_MATRIX * NORMAL);
#endif
	float hgt = max(w.z - root.z, 0.0);
	vec2 sw = wb_sway(root.xy, fract(root.x * .37 + root.y * .61));
	v_gust = wb_gust(root.xy);
#ifdef KIND_CARPET
	float k = hgt * hgt / (hgt + .25); w.xy += sw * k * .55; w.z -= length(sw) * k * .18;
	// 贴到镜头跟前的草簇缩回地面，不挡画面（Blender 原图里这一段是被景深虚掉的）
	w = mix(root, w, smoothstep(.5, 1.7, distance(root, wb_eye)));
#endif
#ifdef KIND_MEADOW
	float k = hgt * hgt / (hgt + .25); w.xy += sw * k * .50; w.z -= length(sw) * k * .16;
#endif
#ifdef KIND_LEAF
	float away = length(w - root); vec2 limb = wb_sway(root.xy * .3, .3);
	w.xy += limb * .11 + sw * away * .06;
	w.z += sin(wb_time * 3.7 + root.x * 3.1 + root.y * 1.7 + away * 5.) * .035 * away * wb_wind_power;
#endif
#ifdef KIND_TWIG
	w.xy += wb_sway(root.xy * .3, .3) * .11;
#endif
#ifdef KIND_PETAL
	w.xy += wb_sway(w.xy, .5) * .05;
#endif
	wpos = w;
	wnor = ln;
	VERTEX = (VIEW_MATRIX * vec4(from_web(w), 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(from_web(ln), 0.0)).xyz);
}

void fragment() {
	WB_MIRROR_CLIP
	vec3 cam = to_web(CAMERA_POSITION_WORLD);
	float d = distance(cam, wpos);
	vec3 n = normalize(wnor);
#ifdef FOLIAGE
	if (dot(n, cam - wpos) < 0.0) n = -n; // 双面叶片：法线朝向看的人
#endif
	vec3 c = v_inst * v_tint;
#ifdef RING
	// 花瓣（顶点色里发白的部分）按这一片花的品种染色
	c = mix(c, c * v_petal, smoothstep(.45, .62, min(v_tint.r, min(v_tint.g, v_tint.b))));
#endif
#ifdef KIND_ROCK
	// 三向投影的手绘石纹，再按建模时刷的数据调冷暖、长苔藓
	vec3 tw = pow(abs(normalize(v_lnor)), vec3(5.0)); tw /= max(tw.x + tw.y + tw.z, .0001);
	vec3 rp = v_local / 1.2;
	vec3 tex = tw.x * texture(paint_map, rp.yz).rgb + tw.y * texture(paint_map, rp.xz).rgb + tw.z * texture(paint_map, rp.xy).rgb;
	c = tex * mix(vec3(.88, .93, 1.), vec3(1.05, 1., .93), v_surface.y);
	c = mix(c, vec3(.165, .25, .098), .68 * smoothstep(.46, .60, v_surface.z));
	// 石面上的细碎凿痕
	float chip = wb_stroke(v_local.xy * 9.0 + v_local.z * 6.0, fwidth(v_local.xy * 9.0 + v_local.z * 6.0));
	c *= 1.0 + smoothstep(.62, .65, chip) * .05 - (1.0 - smoothstep(.37, .40, chip)) * .07;
	f_aux = vec3(smoothstep(.055, .1, v_surface.x), 0.0, 0.0);
#endif
#ifdef KIND_SOIL
	c *= texture(paint_map, UV).rgb;
	f_aux = vec3(smoothstep(.055, .1, v_surface.x), v_surface.y, 0.0);
	f_ground = v_ground;
#endif
#ifdef KIND_BARK
	c *= texture(paint_map, UV).rgb;
	// 顺着树干的细木纹：贴近看时补一层硬边的细笔触
	float grain = wb_stroke(vec2(UV.x * 46.0, UV.y * 5.0), fwidth(vec2(UV.x * 46.0, UV.y * 5.0)));
	c *= 1.0 + smoothstep(.60, .63, grain) * .07 - (1.0 - smoothstep(.39, .42, grain)) * .09;
#endif
#ifdef KIND_CARPET
	// 远处的草簇明暗收拢，连成一片，不是一丛一丛的点
	c = mix(c, v_inst * vec3(.93, .98, .90), smoothstep(8., 40., d) * .65);
	// 阵风经过时草尖翻亮
	c *= 1.0 + wb_wind_power * ((v_gust - .5) * .15 + smoothstep(.80, .97, v_gust) * .06);
#endif
	f_color = c;
	f_ndl = max(dot(n, wb_sun), 0.0);
	f_shade = wb_cloud_shade(wpos.xy);
	f_haze = wb_haze(d, 11000., .9);
	ALBEDO = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0;
}

void light() {
	float vis = wb_vis(ATTENUATION) * f_shade, lit = f_ndl * vis;
	vec3 c = f_color;
#ifdef KIND_ROCK
	vec3 o = mix(c * vec3(.22, .33, .40), c * vec3(.88, .79, .56), smoothstep(.06, .47, lit));
	o = mix(o, c * vec3(1.24, 1.20, 1.15), smoothstep(.64, .94, lit));
	c = mix(c * vec3(.11, .16, .15), o, f_aux.x);
#elif defined(KIND_SOIL)
	vec3 o = c * mix(vec3(.20, .30, .28), vec3(.94, .90, .76), smoothstep(.06, .48, lit)) * mix(.70, 1.0, f_aux.x);
	c = mix(o, f_ground * mix(.66, 1., vis), f_aux.y);
#elif defined(KIND_BARK)
	vec3 o = mix(c * vec3(.29, .36, .34), c * vec3(.88, .82, .68), smoothstep(.07, .4, lit));
	c = mix(o, c * vec3(1.10, 1.05, .92), smoothstep(.53, .87, lit));
#elif defined(KIND_CORE)
	c = f_color;
#elif defined(KIND_LEAF)
	c *= mix(vec3(.62, .72, .67), vec3(1.), mix(.20, 1., vis));
#elif defined(KIND_CARPET)
	c = mix(c * vec3(.40, .42, .58) + vec3(.008, .011, .03), c, vis);
#else
	c = mix(c * vec3(.44, .50, .57) + .005, c, smoothstep(0., .78, .18 + lit * .82));
#endif
	DIFFUSE_LIGHT += mix(c, WB_HAZE, f_haze);
}
