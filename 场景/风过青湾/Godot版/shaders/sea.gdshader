// 海：按水深分层的颜色 + 涌浪 + 浪花 + 天色
shader_type spatial;
render_mode world_vertex_coords, unshaded;
#include "res://shaders/common.gdshaderinc"

uniform sampler2D depth_core : filter_linear, repeat_disable;
uniform sampler2D depth_outer : filter_linear, repeat_disable;
uniform sampler2D shadow_core : filter_linear, repeat_disable;
uniform sampler2D shadow_outer : filter_linear, repeat_disable;
varying vec3 wpos;

void vertex() { wpos = to_web(VERTEX); }

void fragment() {
	WB_MIRROR_CLIP
	vec3 cam = to_web(CAMERA_POSITION_WORLD);
	float d = distance(cam, wpos), ext = max(abs(wpos.x), abs(wpos.y));
	float dc = texture(depth_core, wpos.xy / 2800.0 + .5).r, dq = texture(depth_outer, wpos.xy / 10400.0 + .5).r;
	float sc = texture(shadow_core, wpos.xy / 2800.0 + .5).r, so = texture(shadow_outer, wpos.xy / 10400.0 + .5).r;
	float depth = ext > 5200.0 ? 1.0 : (ext < 1396.0 ? dc : dq);
	float shadow = (ext > 5200.0 ? 1.0 : (ext < 1396.0 ? sc : so)) * wb_cloud_shade(wpos.xy);
	float far_water = smoothstep(250., 1700., d);
	vec3 c = mix(vec3(0.2016, 0.5647, 0.4793), vec3(0.0497, 0.3864, 0.3515), clamp(depth / .10, 0., 1.));
	c = mix(c, vec3(0.0262, 0.3050, 0.2918), clamp((depth - .10) / .24, 0., 1.));
	c = mix(c, vec3(0.0137, 0.2122, 0.3095), clamp((depth - .34) / .66, 0., 1.));
	c = mix(c, vec3(0.0116, 0.1845, 0.2918), far_water * .8);
	float wave = wb_stroke(mat2(vec2(.7071, .7071), vec2(-.7071, .7071)) * (wpos.xy * vec2(.03, .22)) + vec2(wb_time * .035, wb_time * .10), fwidth(mat2(vec2(.7071, .7071), vec2(-.7071, .7071)) * (wpos.xy * vec2(.03, .22)) + vec2(wb_time * .035, wb_time * .10)));
	c = mix(c, vec3(0.0086, 0.1441, 0.2423), (1. - smoothstep(.33, .37, wave)) * .22);
	c = mix(c, vec3(0.2384, 0.5647, 0.6038), smoothstep(.685, .70, wave) * (1. - smoothstep(.25, 1., far_water)) * .6);
	float foam = (1. - smoothstep(.03, .14, depth)) * smoothstep(.45, .55, wb_stroke(wpos.xy * .07 + wb_wind_dir * wb_time * .05, fwidth(wpos.xy * .07 + wb_wind_dir * wb_time * .05)));
	c = mix(c, vec3(0.6867, 0.8070, 0.7011), foam * .85);
	vec3 V = normalize(cam - wpos);
	float graze = pow(1.0 - max(V.z, 0.0), 4.0);
	c = mix(c, vec3(0.2747, 0.5841, 0.7305), graze * .50);
	float swell = wb_stroke(mat2(vec2(.94, .34), vec2(-.34, .94)) * (wpos.xy * vec2(.012, .075)) + vec2(wb_time * .02, wb_time * .05), fwidth(mat2(vec2(.94, .34), vec2(-.34, .94)) * (wpos.xy * vec2(.012, .075)) + vec2(wb_time * .02, wb_time * .05)));
	c = mix(c, vec3(0.0091, 0.1384, 0.2384), smoothstep(.52, .60, swell) * .30 * (1.0 - graze * .6));
	c = mix(c * vec3(.62, .68, .82), c, shadow);
	ALBEDO = mix(c, WB_HAZE, wb_haze(d, 14000., .92));
}
