// 河：水色 + 透过浅水看见河床 + 整个场景的倒影（被水纹打碎）+ 横向亮纹 + 贴岸的水沫 + 迎光的碎光
shader_type spatial;
render_mode world_vertex_coords, ambient_light_disabled, specular_disabled, cull_disabled;
#include "res://shaders/common.gdshaderinc"

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D mirror_tex : source_color, filter_linear, repeat_disable;
uniform float mirror_amount = 0.0;
uniform sampler2D shadow_core : filter_linear, repeat_disable;

varying vec3 wpos;
varying vec4 river; // x 离岸程度（0 河心，1 岸边） y 陡急程度 z 入海混色
varying vec3 f_color;
varying vec3 f_spark;
varying float f_light;
varying float f_haze;

void vertex() { wpos = to_web(VERTEX); river = CUSTOM0; }

float scene_distance(vec2 uv, mat4 inv_proj) {
	vec4 p = inv_proj * vec4(uv * 2.0 - 1.0, texture(depth_tex, uv).r, 1.0);
	return length(p.xyz / p.w);
}

void fragment() {
	vec3 cam = to_web(CAMERA_POSITION_WORLD);
	float d = distance(cam, wpos), surf = length(VERTEX);
	vec3 V = normalize(cam - wpos);
	float edge = river.x, steep = river.y, flow = UV.y - wb_time * .06;
	float graze = pow(1.0 - max(V.z, 0.0), 3.0);
	// 水纹：两层反向流动的噪声当作水面的起伏
	vec2 rp = wpos.xy * 1.15;
	vec2 wob = vec2(wb_stroke(rp + wb_time * vec2(.5, .3), fwidth(rp + wb_time * vec2(.5, .3))) - .5, wb_stroke(rp.yx - wb_time * vec2(.4, .45), fwidth(rp.yx - wb_time * vec2(.4, .45))) - .5);

	// 水色
	vec3 c = mix(vec3(0.0685, 0.3467, 0.5972), vec3(0.0273, 0.1779, 0.1329), smoothstep(.35, 1., edge));
	float shallow = smoothstep(.56, .62, wb_stroke(vec2(UV.x * 2.2, (UV.y - wb_time * .02) * 1.1), fwidth(vec2(UV.x * 2.2, (UV.y - wb_time * .02) * 1.1)))) * smoothstep(.25, .8, edge);
	c = mix(c, vec3(0.1559, 0.3467, 0.2086), shallow * .7);

	// 透过浅水看河床：水越薄越清
	vec2 ruv = SCREEN_UV + wob * .05 / (1.0 + surf * .10);
	float behind = scene_distance(ruv, INV_PROJECTION_MATRIX);
	if (behind < surf) { ruv = SCREEN_UV; behind = scene_distance(ruv, INV_PROJECTION_MATRIX); }
	float thick = max(behind - surf, 0.0);
	vec3 bed = texture(screen_tex, ruv).rgb;
	c = mix(c, bed * vec3(.70, .93, .96), exp(-thick * 3.6) * .62);

	// 倒影：反着拍的一张画面，按水纹错开；离倒影所在的水面高度越远越不准，退回天色
	float near_plane = 1.0 - smoothstep(.6, 3.5, abs(wpos.z - wb_water_z));
	vec2 muv = vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + wob * vec2(.022, .055) / (1.0 + surf * .045);
	vec3 refl = mix(vec3(0.1620, 0.4452, 0.7758), texture(mirror_tex, clamp(muv, vec2(.002), vec2(.998))).rgb * vec3(.80, .90, .97), mirror_amount * near_plane);
	c = mix(c, mix(refl, c, .22), mix(.10, .74, graze)); // 倒影里掺两成水色，绿山的倒影不至于把河染绿

	// 成片的深色、顺流的细波纹、横向的亮纹
	float dark = smoothstep(.47, .56, wb_stroke(vec2(flow * .9, UV.x * 1.5 + sin(flow * 2.3) * .25), fwidth(vec2(flow * .9, UV.x * 1.5 + sin(flow * 2.3) * .25))));
	c *= mix(vec3(1.0), vec3(.70, .84, .92), dark * .32 * (1.0 - graze * .4));
	c = mix(c, vec3(0.0168, 0.1144, 0.1221), smoothstep(.55, .97, edge) * .38);
	float ripple = smoothstep(.70, .73, wb_stroke(vec2(flow * 6.5, UV.x * 30.0), fwidth(vec2(flow * 6.5, UV.x * 30.0)))) * (1.0 - smoothstep(.5, .95, edge));
	c = mix(c, vec3(0.6105, 0.8148, 0.9047), ripple * .36);
	float glint = smoothstep(.63, .66, wb_stroke(vec2(UV.x * 1.3, (UV.y - wb_time * .045) * 9.0), fwidth(vec2(UV.x * 1.3, (UV.y - wb_time * .045) * 9.0)))) * (1.0 - smoothstep(.4, .95, edge));
	c = mix(c, vec3(0.6939, 0.8632, 0.9216), glint * .72);
	// 贴着岸和石头的一圈水沫
	float foam_w = .05 + .09 * wb_stroke(wpos.xy * 2.1 + wb_time * vec2(.11, .07), fwidth(wpos.xy * 2.1 + wb_time * vec2(.11, .07)));
	float foam = (1.0 - smoothstep(foam_w * .5, foam_w, thick)) * step(.004, thick) * (1.0 - smoothstep(22., 55., d));
	c = mix(c, vec3(0.8469, 0.9047, 0.8879), foam * .78);
	// 陡处的白水、入海口的混色
	float white = smoothstep(.42, .52, wb_stroke(vec2(UV.x * 14., (UV.y - wb_time * .16) * 1.6), fwidth(vec2(UV.x * 14., (UV.y - wb_time * .16) * 1.6)))) * smoothstep(.09, .26, steep);
	c = mix(c, vec3(0.8469, 0.9047, 0.8879), white * .9);
	c = mix(c, vec3(0.1470, 0.5089, 0.4508), river.z);

	// 迎着太阳的碎光
	vec3 N = normalize(vec3(wob * .5, 1.0));
	float spark = smoothstep(.35, .7, pow(max(dot(reflect(-V, N), wb_sun), 0.0), 200.0)) * (1.0 - smoothstep(50., 180., d));
	f_spark = vec3(1.0, .97, .86) * spark * .75;
	f_color = c;
	f_light = texture(shadow_core, wpos.xy / 2800.0 + .5).r * wb_cloud_shade(wpos.xy);
	f_haze = wb_haze(d, 11000., .9);
	ALBEDO = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0;
}

void light() {
	float vis = f_light * wb_vis(ATTENUATION);
	vec3 c = mix(f_color * vec3(.55, .62, .80), f_color, vis) + f_spark * vis;
	DIFFUSE_LIGHT += mix(c, WB_HAZE, f_haze);
}
