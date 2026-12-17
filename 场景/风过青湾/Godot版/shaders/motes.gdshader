// 空气里的飞絮：一箱子小亮点跟着相机循环，顺风慢慢飘
shader_type spatial;
render_mode skip_vertex_transform, unshaded, cull_disabled, depth_draw_never;
#include "res://shaders/common.gdshaderinc"
varying float fade;

void vertex() {
	vec4 h = wb_hash4(vec2(float(INSTANCE_ID), 7.0)), g = wb_hash4(vec2(float(INSTANCE_ID), 19.0));
	vec3 box = vec3(38.0, 38.0, 9.0);
	vec3 p = h.xyz * box;
	p.xy += wb_wind_dir * wb_time * (1.1 + h.w * 1.5) * wb_wind_power;
	p.xy += vec2(sin(wb_time * .9 + g.y * 6.283), cos(wb_time * .7 + g.z * 6.283)) * .5;
	p.z += sin(wb_time * .5 + g.x * 6.283) * .6 - wb_time * .06;
	vec3 rel = mod(p - wb_eye + box * .5, box) - box * .5; // 以相机为中心循环
	vec3 e = 1.0 - smoothstep(vec3(.72), vec3(1.0), abs(rel) / (box * .5));
	fade = e.x * e.y * e.z * smoothstep(1.0, 3.5, length(rel)) * (.55 + .45 * sin(wb_time * (1.5 + g.w * 2.0) + h.w * 6.283));
	vec3 vp = (VIEW_MATRIX * vec4(from_web(wb_eye + rel), 1.0)).xyz;
	VERTEX = vp + vec3(VERTEX.xy * (.018 + .024 * g.w), 0.0);
}

void fragment() {
	float r = length(UV - .5) * 2.0;
	ALBEDO = vec3(1.0, .99, .93);
	ALPHA = (1.0 - smoothstep(.35, 1.0, r)) * fade * .7;
}
