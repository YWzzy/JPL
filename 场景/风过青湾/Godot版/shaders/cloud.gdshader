// 云：建模时烘好的明暗值分五档上色，档与档的交界带一点手抖
shader_type spatial;
render_mode world_vertex_coords, unshaded, cull_disabled;
#include "res://shaders/common.gdshaderinc"
varying vec3 wpos;
varying float tone;

void vertex() { wpos = to_web(VERTEX); tone = CUSTOM0.r; }

void fragment() {
	float t = tone + wb_noise(wpos.xz / 46.0 + wpos.y / 61.0) * .035;
	vec3 c = mix(vec3(0.3968, 0.4793, 0.5711), vec3(0.5647, 0.6308, 0.6939), clamp((t - .10) / .22, 0., 1.));
	c = mix(c, vec3(0.7305, 0.7835, 0.8070), clamp((t - .32) / .14, 0., 1.));
	c = mix(c, vec3(0.8714, 0.8796, 0.8308), clamp((t - .46) / .06, 0., 1.));
	c = mix(c, vec3(0.9734, 0.9560, 0.8796), clamp((t - .52) / .33, 0., 1.));
	ALBEDO = mix(c, WB_HAZE, wb_haze(distance(to_web(CAMERA_POSITION_WORLD), wpos), 16000., .8));
}
