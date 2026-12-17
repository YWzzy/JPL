// 《风过青湾》所有材质共用：坐标换算、风、笔触噪声、云影、空气感。
// 数据沿用 Blender 的坐标（Z 朝上，单位米），下面统称"数据坐标"；Godot 世界坐标 = (x, z, -y)。
global uniform float wb_time;        // 秒
global uniform vec2 wb_wind_dir;     // 风向（数据坐标的水平方向，单位向量）
global uniform float wb_wind_power;  // 风力，1 为正常
global uniform vec3 wb_sun;          // 指向太阳的方向（数据坐标）
global uniform vec3 wb_eye;          // 主相机位置（数据坐标）。草圈跟着它铺，画影子和倒影时也用它，位置才一致
global uniform float wb_water_z;     // 倒影用的水面高度
global uniform float wb_cloud;       // 云影深浅，0 关

const vec3 WB_HAZE = vec3(0.6514, 0.7605, 0.8070);

vec3 to_web(vec3 g) { return vec3(g.x, -g.z, g.y); }
vec3 from_web(vec3 w) { return vec3(w.x, w.z, -w.y); }

// 沿风向推进的大阵风（波长约 140 m），0–1
float wb_gust(vec2 p) {
	float a = dot(p, wb_wind_dir), c = dot(p, vec2(-wb_wind_dir.y, wb_wind_dir.x));
	return .5 + .5 * sin(a * .045 - wb_time * .9 + sin(c * .031 + wb_time * .13) * 1.7 + sin(a * .011 + c * .017) * 2.3);
}
// 某一点的水平摆动量，单位是"每米高度的位移"，调用方再乘高度
vec2 wb_sway(vec2 p, float seed) {
	float a = dot(p, wb_wind_dir), c = dot(p, vec2(-wb_wind_dir.y, wb_wind_dir.x));
	float s = .22 + .78 * wb_gust(p);
	float w1 = sin(a * .9 - wb_time * 3.1 + seed * 6.283), w2 = sin(c * 1.7 + wb_time * 4.3 + seed * 12.1);
	return (wb_wind_dir * (s * (.62 + .38 * w1)) + vec2(-wb_wind_dir.y, wb_wind_dir.x) * w2 * .16 * s) * wb_wind_power;
}
vec2 wb_grad(vec2 p) {
	vec2 q = fract(p * vec2(.1031, .11369)); q += dot(q, q.yx + 19.19);
	float a = fract((q.x + q.y) * q.x) * 6.2831853;
	return vec2(cos(a), sin(a));
}
float wb_noise(vec2 p) {
	vec2 i = floor(p), f = fract(p), w = f * f * (3.0 - 2.0 * f);
	float a = dot(wb_grad(i), f), b = dot(wb_grad(i + vec2(1, 0)), f - vec2(1, 0));
	float c = dot(wb_grad(i + vec2(0, 1)), f - vec2(0, 1)), e = dot(wb_grad(i + 1.0), f - 1.0);
	return mix(mix(a, b, w.x), mix(c, e, w.x), w.y);
}
vec4 wb_hash4(vec2 p) {
	vec4 q = fract(vec4(p.xyxy) * vec4(.1031, .1030, .0973, .1099)); q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}
// 手绘笔触噪声，约 0.5 上下。fw 传 fwidth(p)：笔触比像素还细时收成均值，远处不闪
float wb_stroke(vec2 p, vec2 fw) {
	float detail = wb_noise(p) * .48 + wb_noise(p * 2.03 + 5.27) * .21;
	return .5 + detail * (1.0 - smoothstep(.38, 1.60, max(fw.x, fw.y)));
}
// 慢慢飘过的云影，1 为没有影子
float wb_cloud_shade(vec2 p) {
	vec2 q = (p - wb_wind_dir * wb_time * 6.0) / 460.0;
	float n = wb_noise(q) + wb_noise(q * 2.3 + 4.1) * .40;
	return 1.0 - wb_cloud * smoothstep(.12, .34, n);
}
// 实时阴影收成赛璐珞式的硬边
float wb_vis(float attenuation) { return smoothstep(.30, .70, attenuation); }
float wb_haze(float d, float scale, float cap) { return (1.0 - exp(-d / scale)) * cap; }
// 画水面倒影时相机在水面以下，把水面以下的东西丢掉
#define WB_MIRROR_CLIP if (CAMERA_POSITION_WORLD.y < wb_water_z - .001 && wpos.z < wb_water_z - .04) discard;
