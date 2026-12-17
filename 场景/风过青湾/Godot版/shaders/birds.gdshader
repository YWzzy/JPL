// 远处盘旋的鸟群：每只鸟是一对会扇动的翅膀，位置在着色器里按时间算
shader_type spatial;
render_mode skip_vertex_transform, unshaded, cull_disabled;
#include "res://shaders/common.gdshaderinc"
uniform vec3 center = vec3(30.0, -20.0, 118.0); // 盘旋的圆心（数据坐标）
uniform float radius = 170.0;
varying vec3 wpos;

void vertex() {
	vec4 h = wb_hash4(vec2(float(INSTANCE_ID), 3.0));
	float r = radius * (.72 + .5 * h.x), speed = 9.0 + 3.0 * h.y;
	float a = wb_time * speed / r + h.z * 6.283;
	vec3 fwd = vec3(-sin(a), cos(a), 0.0), side = vec3(cos(a), sin(a), 0.0);
	vec3 p = center + side * r + vec3(0.0, 0.0, (h.w - .5) * 46.0 + sin(wb_time * .23 + h.x * 9.0) * 6.0);
	// 模型：x 是翼展方向（-1…1），y 是机身方向；翅尖随拍动上下，滑翔时停一会儿
	float beat = sin(wb_time * 6.5 + h.y * 20.0) * smoothstep(-.2, .5, sin(wb_time * .6 + h.w * 15.0));
	vec3 l = VERTEX * (1.5 + .7 * h.x);
	float lift = abs(l.x) * (.18 + .62 * beat);
	wpos = p + side * l.x * (1.0 - .18 * abs(beat)) - fwd * l.y + vec3(0.0, 0.0, lift) + side * (-.2 * l.x * abs(l.x));
	VERTEX = (VIEW_MATRIX * vec4(from_web(wpos), 1.0)).xyz;
}

void fragment() {
	ALBEDO = mix(vec3(0.0423, 0.0612, 0.0887), WB_HAZE, wb_haze(distance(to_web(CAMERA_POSITION_WORLD), wpos), 9000., .8));
}
