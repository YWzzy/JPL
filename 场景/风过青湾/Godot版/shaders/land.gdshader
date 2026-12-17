// 地表：烘焙色图 + 手绘草地/岩壁贴图 + 阵风扫过的明暗 + 分档光照
shader_type spatial;
render_mode world_vertex_coords, ambient_light_disabled, specular_disabled;
#include "res://shaders/common.gdshaderinc"

uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D shadow_core : filter_linear, repeat_disable;
uniform sampler2D shadow_outer : filter_linear, repeat_disable;
uniform sampler2D meadow_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 meadow_mean = vec3(.2);
uniform vec3 cliff_mean = vec3(.3);
uniform float haze_scale = 11000.0;
uniform float detail = 1.0;

varying vec3 wpos;
varying vec3 wnor;
varying vec3 f_color;
varying float f_light;
varying float f_haze;

void vertex() { wpos = to_web(VERTEX); wnor = to_web(NORMAL); }

void fragment() {
	WB_MIRROR_CLIP
	float d = distance(to_web(CAMERA_POSITION_WORLD), wpos);
	vec3 n = normalize(wnor);
	vec3 c = texture(color_map, UV).rgb;
	float green = smoothstep(.02, .10, c.g - max(c.r, c.b));
	// 近处的横向笔触
	float brush = wb_stroke(vec2(wpos.x * .50, wpos.y * 2.2), fwidth(vec2(wpos.x * .50, wpos.y * 2.2)));
	c *= 1.0 + (smoothstep(.36, .69, brush) - .5) * .11 * (1.0 - smoothstep(25., 140., d));
	// 手绘草地：近处两层叠加，远处只留大尺度一层，看不出重复
	vec3 m1 = texture(meadow_map, wpos.xy / 31.0).rgb / meadow_mean;
	vec3 m2 = texture(meadow_map, mat2(vec2(.8, .6), vec2(-.6, .8)) * wpos.xy / 211.0 + .31).rgb / meadow_mean;
	vec3 md = mix(m1 * mix(vec3(1.0), m2, .5), m2, smoothstep(25., 150., d));
	md = mix(md, vec3(1.0), smoothstep(1200., 3200., d) * .55);
	c *= mix(vec3(1.0), md, green * .80 * detail);
	// 细碎的草笔触：两层方向不同的短笔触，边缘是硬的；比像素还细的地方自动收掉
	float t1 = wb_stroke(vec2(dot(wpos.xy, vec2(.8, .6)) * 1.5, dot(wpos.xy, vec2(-.6, .8)) * 5.5), fwidth(vec2(dot(wpos.xy, vec2(.8, .6)) * 1.5, dot(wpos.xy, vec2(-.6, .8)) * 5.5)));
	float t2 = wb_stroke(vec2(wpos.x * 4.6 + 3.0, wpos.y * 1.2), fwidth(vec2(wpos.x * 4.6 + 3.0, wpos.y * 1.2)));
	c *= 1.0 + green * (smoothstep(.585, .615, t1) * .085 - (1.0 - smoothstep(.385, .415, t2)) * .095);
	// 再大一号的草团：几米一块的深浅色块，远到一两百米还看得见
	float t3 = wb_stroke(vec2(dot(wpos.xy, vec2(.8, .6)) * .40, dot(wpos.xy, vec2(-.6, .8)) * 1.05), fwidth(vec2(dot(wpos.xy, vec2(.8, .6)) * .40, dot(wpos.xy, vec2(-.6, .8)) * 1.05)));
	c *= 1.0 + green * (smoothstep(.60, .625, t3) * .06 - (1.0 - smoothstep(.40, .425, t3)) * .075);
	// 手绘岩壁：只压在不绿、不是雪的地方
	vec3 an = abs(n);
	vec2 cuv = an.x > an.y ? wpos.yz : wpos.xz;
	vec3 cl = texture(cliff_map, cuv / 58.0).rgb / cliff_mean;
	float lum = dot(c, vec3(.2126, .7152, .0722));
	c *= mix(vec3(1.0), cl, (1.0 - green) * .85 * detail * (1.0 - smoothstep(.55, .8, lum)));
	// 阵风扫过草坡：一道道亮带顺风推进
	float gust = wb_gust(wpos.xy);
	c *= 1.0 + green * (1.0 - smoothstep(1400., 3400., d)) * wb_wind_power * ((gust - .5) * .15 + smoothstep(.80, .97, gust) * .06);

	float ext = max(abs(wpos.x), abs(wpos.y));
	float sc = texture(shadow_core, wpos.xy / 2800.0 + .5).r, so = texture(shadow_outer, wpos.xy / 10400.0 + .5).r;
	float baked = ext > 5200.0 ? 1.0 : (ext < 1396.0 ? sc : so);
	f_color = c;
	f_light = max(dot(n, wb_sun), 0.0) * baked * wb_cloud_shade(wpos.xy);
	f_haze = wb_haze(d, haze_scale, .9);
	ALBEDO = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0;
}

// 不用引擎的漫反射：直射光只决定落在"亮面"还是"冷色暗面"，颜色是画出来的
void light() {
	float lit = smoothstep(.42, 1.30, .20 + 1.28 * f_light * wb_vis(ATTENUATION));
	vec3 c = mix(f_color * vec3(.40, .42, .58) + vec3(.008, .011, .03), f_color, lit);
	DIFFUSE_LIGHT += mix(c, WB_HAZE, f_haze);
}
