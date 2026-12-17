// 天空：地平线发白、往上变深的蓝，几笔高处的卷云，加一圈太阳的暖光
shader_type sky;
#include "res://shaders/common.gdshaderinc"
uniform vec3 sun_dir = vec3(-.519, .679, .519); // Godot 坐标

void sky() {
	float h = EYEDIR.y;
	vec3 c = mix(vec3(0.0497, 0.3231, 0.6724), vec3(0.0137, 0.1746, 0.5395), smoothstep(.06, .70, h));
	c = mix(vec3(0.3813, 0.6584, 0.7913), c, smoothstep(-.03, .20, h));
	// 卷云：把视线投到一张很高的平面上取噪声，顺风拉长
	vec2 p = EYEDIR.xz / (max(h, 0.0) + .22);
	vec2 q = vec2(dot(p, vec2(.8, -.6)) * .9, dot(p, vec2(.6, .8)) * 3.4);
	float wisp = wb_noise(q) * .6 + wb_noise(q * 2.7 + 9.1) * .3 + wb_noise(p * .7 + 2.0) * .5;
	c = mix(c, vec3(0.7758, 0.8714, 0.9047), smoothstep(.22, .62, wisp) * smoothstep(.04, .30, h) * .42);
	float s = max(dot(EYEDIR, normalize(sun_dir)), 0.0);
	c += vec3(1.0, .93, .78) * (smoothstep(.9994, .9997, s) * 1.6 + pow(s, 28.0) * .16);
	COLOR = c;
}
