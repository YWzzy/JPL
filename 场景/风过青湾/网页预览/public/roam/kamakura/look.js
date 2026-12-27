// 镰仓的画面：写实的天空、日光、天光、灯光、湿地和雪。颜色对着实拍和参考视频量过（蓝调时刻以视频为准）。
// 天气、季节、昼夜、太阳方向、投影、雨点都读全场共用的 light，所以时间和天气一变，两边一起变。
import * as THREE from 'three';
import { light, bindLight, lightGLSL, clock } from '../light.js';
import { UX, UY, O, WAY, capGLSL } from './place.js';

const lin = h => new THREE.Color(h), v3 = (...a) => new THREE.Vector3(...a);
// 每个时段：天空从海平线到天顶五段（0、1.8、7、25、90 度），西边一列、东边一列；天光和日光照在物体上的颜色
const M = {
  night: { w: ['#1d2b49', '#19274a', '#132243', '#0c1836', '#070e24'], e: ['#16223d', '#141f3e', '#101c3a', '#0b1631', '#070e24'], amb: [.080, .112, .215], sun: [.12, .165, .29] },
  dawn: { w: ['#d8cdd2', '#c3c9dc', '#a5c0e0', '#6fa3d8', '#3c74bb'], e: ['#ffd9a8', '#f6cdb0', '#cfd0d8', '#8fb8de', '#4f86c4'], amb: [.33, .36, .47], sun: [1.15, .84, .55] },
  day: { w: ['#cfe0ea', '#b9d4e8', '#8fbce4', '#5595d6', '#2a62b4'], e: ['#cfe0ea', '#b9d4e8', '#8fbce4', '#5595d6', '#2a62b4'], amb: [.32, .40, .53], sun: [1.30, 1.18, .98] },
  dusk: { w: ['#ffbf78', '#f6b088', '#d9b6ae', '#8dadd6', '#4775b6'], e: ['#d6a498', '#c6a6b2', '#a0b1d2', '#6c98ce', '#3c6cb0'], amb: [.30, .30, .44], sun: [1.32, .70, .31] },
  blue: { w: ['#d79a8a', '#b793a8', '#98acd2', '#6388c6', '#2c4f94'], e: ['#846583', '#6f6ea0', '#3c68b5', '#2f5cad', '#24478c'], amb: [.36, .43, .98], sun: [.02, .02, .03] },
};
for (const m of Object.values(M)) { m.ramp = [...m.w, ...m.e].map(lin); m.amb = v3(...m.amb); m.sun = v3(...m.sun); }
const DIAL = [[0, 'night'], [4.0, 'night'], [5.9, 'dawn'], [7.2, 'dawn'], [9.8, 'day'], [15.6, 'day'], [17.2, 'dusk'], [17.8, 'dusk'], [18.7, 'blue'], [19.2, 'blue'], [20.6, 'night'], [24.01, 'night']]; // 与 light.js 的 DIAL 同一张表

export const km = {
  kmRamp: { value: Array.from({ length: 10 }, () => new THREE.Color()) }, kmAmb: { value: v3() }, kmSun: { value: v3() }, kmLamp: { value: 0 }, kmGrey: { value: 0 },
  kmUX: { value: new THREE.Vector2(...UX) }, kmUY: { value: new THREE.Vector2(...UY) }, kmO: { value: v3(O.x, O.y, O.z) },
  kmWay: { value: Object.assign(new THREE.DataTexture(WAY.data, WAY.n, 2, THREE.RGBAFormat, THREE.FloatType), { needsUpdate: true }) },
  kmRed: { value: [new THREE.Vector4(), new THREE.Vector4()] }, kmTrain: { value: new THREE.Vector4(0, 0, 1, 0) }, // 电车：u、亮度、朝向、车头灯
  kmIn: { value: 0 }, // 镜头在屏障里面几成
  kmEye: { value: 1 }, // 进屋以后眼睛适应暗处，把画面提亮几倍（rooms.js 调）
};
export const bind = u => Object.assign(bindLight(u), km);

const target = Object.fromEntries(Object.entries(M).map(([k]) => [k, M[k]])), g = new THREE.Color();
export function stepLook() {
  const h = clock.hour; let i = 0; while (i < DIAL.length - 2 && h > DIAL[i + 1][0]) i++;
  const [h0, a] = DIAL[i], [h1, b] = DIAL[i + 1], A = target[a], B = target[b], t = THREE.MathUtils.smoothstep(h, h0, h1), wet = Math.max(light.wbRain.value.y, light.wbSnow.value.y * .85);
  const lum = c => c.r * .2126 + c.g * .7152 + c.b * .0722, flat = [0, 5].map(o => { g.copy(A.ramp[o + 2]).lerp(B.ramp[o + 2], t); return lum(g); });
  km.kmRamp.value.forEach((c, k) => { c.copy(A.ramp[k]).lerp(B.ramp[k], t); if (wet > 0) { const l = (flat[0] + flat[1]) / 2 * [1.12, 1.02, .92, .82, .72][k % 5]; g.setRGB(l * .94, l, l * 1.08); c.lerp(g, wet * .92); } });
  km.kmAmb.value.copy(A.amb).lerp(B.amb, t); km.kmSun.value.copy(A.sun).lerp(B.sun, t);
  if (wet > 0) { const e = km.kmAmb.value, l = (e.x * .2126 + e.y * .7152 + e.z * .0722 + .10 * (1 - light.wbNight.value)) * .98; e.lerp(v3(l * .95, l, l * 1.10), wet * .85); km.kmSun.value.multiplyScalar(1 - .93 * wet); }
  km.kmGrey.value = wet; km.kmLamp.value = THREE.MathUtils.clamp(light.wbNight.value * 1.9, 0, 1);
}

export const skyGLSL = `
  uniform vec3 kmRamp[10], kmAmb, kmSun, kmO; uniform sampler2D kmWay; uniform vec2 kmUX, kmUY; uniform float kmLamp, kmGrey, kmIn; uniform vec4 kmRed[2], kmTrain;
  vec3 kmLocal(vec3 p) { vec3 d = p - kmO; return vec3(dot(d.xy, kmUX), dot(d.xy, kmUY), d.z); }
  ${capGLSL}
  vec4 kmWayAt(float u, int row) { float x = clamp((u - (${WAY.u0.toFixed(1)})) / ${WAY.s.toFixed(1)}, 0.0, ${(WAY.n - 1.01).toFixed(2)}); int i = int(x); return mix(texelFetch(kmWay, ivec2(i, row), 0), texelFetch(kmWay, ivec2(i + 1, row), 0), x - float(i)); } // 0：路中心、半宽、路面高、海堤；1：水边线、堤脚、铁轨、轨面高
  float kmH(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float kmN(vec3 p) { vec3 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(kmH(i), kmH(i + vec3(1,0,0)), f.x), mix(kmH(i + vec3(0,1,0)), kmH(i + vec3(1,1,0)), f.x), f.y), mix(mix(kmH(i + vec3(0,0,1)), kmH(i + vec3(1,0,1)), f.x), mix(kmH(i + vec3(0,1,1)), kmH(i + vec3(1,1,1)), f.x), f.y), f.z); }
  float kmF(vec3 p) { float s = 0.0, a = .5; for (int i = 0; i < 6; i++) { s += a * kmN(p); p = p * 2.03 + 11.7; a *= .56; } return s / 1.05; }
  vec3 kmBase(vec3 d, float lift) { // 不带云的天色
    float el = degrees(asin(clamp(d.z, -1.0, 1.0))) + lift, h = max(el, 0.0), f = smoothstep(.12, .93, dot(vec2(dot(d.xy, kmUX), dot(d.xy, kmUY)), vec2(0.8480529, 0.5299116)) / max(length(d.xy), 1e-5)); /* 离日落方位（1.0123 弧度）多近，等于夹角的余弦 */ vec3 c = mix(kmRamp[5], kmRamp[0], f);
    c = mix(c, mix(kmRamp[6], kmRamp[1], f), smoothstep(0.0, 1.9, h)); c = mix(c, mix(kmRamp[7], kmRamp[2], f), smoothstep(1.4, 7.5, h)); c = mix(c, mix(kmRamp[8], kmRamp[3], f), smoothstep(6.0, 27.0, h)); return mix(c, mix(kmRamp[9], kmRamp[4], f), smoothstep(22.0, 90.0, h));
  }
  vec3 kmSky(vec3 d) {
    vec3 c = kmBase(d, 0.0); float el = degrees(asin(clamp(d.z, -1.0, 1.0))), hz = max(length(d.xy), 1e-3); vec2 q = vec2(dot(d.xy, kmUX), dot(d.xy, kmUY)) / hz; float t = wbTime * .0035, day = 1.0 - smoothstep(.2, .8, wbNight), f = smoothstep(.12, .93, dot(q, vec2(0.8480529, 0.5299116))), clear_ = 1.0 - kmGrey;
    // 云是逐像素现算的，占半屏的时候很费：每一层只在看得见的仰角、天气里才算
    if (el > 3.0 && clear_ > 0.0) { float th = kmF(vec3(q * 2.6 + vec2(t, 3.7), el * .20)); vec3 lit = mix(c, mix(mix(vec3(1.0), kmRamp[1] / max(dot(kmRamp[1], vec3(.33)), .02), .55), c / max(dot(c, vec3(.33)), .02), .35) * (dot(c, vec3(.33)) * 1.45 + .03), .85);
    c = mix(c, lit, smoothstep(.46, .74, th) * smoothstep(3.0, 9.0, el) * .55 * clear_); } // 高空一丝丝的薄云
    float band = smoothstep(.9, 2.4, el) * smoothstep(8.5, 3.6, el); if (band * clear_ > 0.0) { float n = kmF(vec3(q * 4.9 + vec2(1.9 + t * 1.6, 5.2), el * .55)), k = smoothstep(.50, .64, n + band * .10) * band * (1.0 - kmGrey);
    vec3 dark = mix(c * vec3(.34, .42, .56), kmRamp[8] * .42, .5), edge = mix(c, mix(kmRamp[6], kmRamp[1], f), .5) * mix(.78, 1.06, day); c = mix(c, mix(edge, mix(dark, c * .82, day), smoothstep(.55, .72, n)), k * .94); } // 贴着海平线的低云带
    float s = max(dot(d, wbSunDir), 0.0); c += kmSun * (pow(s, 900.0) * 9.0 + pow(s, 60.0) * .22 + pow(s, 8.0) * .07) * (1.0 - .95 * kmGrey);
    if (wbNight > .6) { vec3 q3 = d * 210.0, g = floor(q3); float r = kmH(g); c += step(.9972, r) * (r - .9972) * 300.0 * smoothstep(.34, .06, length(q3 - g - .5)) * smoothstep(4.0, 20.0, el) * smoothstep(.6, 1.0, wbNight) * (1.0 - kmGrey) * vec3(.8, .9, 1.0) * .5; }
    if (kmGrey > 0.0) c = mix(c, c * (.90 + .22 * kmF(vec3(q * 2.2, el * .08 + t))), kmGrey);
    return c;
  }
  vec3 kmMirror(vec3 d) { return kmBase(normalize(vec3(d.xy, max(d.z, .004))), 9.0) * mix(vec3(.62, .78, .90), vec3(1.0), smoothstep(.5, .0, wbNight) * .6); } // 倒影取高一点的天
`;

// 上光。alb 固有色，N 法线，sky 天光能照进来几成，lamp 烤好的灯光，gl 光滑度 0–1，wetK 存得住水的程度
export const litGLSL = lightGLSL + skyGLSL + `
  vec3 kmGlow(vec3 l, vec3 N) { // 会变的灯：两只警报灯、开过的电车
    vec3 c = vec3(0.0); for (int i = 0; i < 2; i++) { vec4 r = kmRed[i]; if (r.w > .001) { vec3 d = r.xyz - l; float q = dot(d, d); c += vec3(1.0, .055, .03) * r.w * max(dot(N, d / sqrt(q)) * .75 + .25, 0.0) / (.35 + q); } }
    if (kmTrain.y > .001 && abs(l.x - kmTrain.x) < 60.0) { vec4 rl = kmWayAt(l.x, 1); l.yz -= rl.zw; float dx = abs(l.x - kmTrain.x), side = abs(l.y) - 1.2; if (side > -.2) { float w = smoothstep(14.0, 11.0, dx) * (.62 + .38 * smoothstep(.25, .75, abs(fract((l.x - kmTrain.x) / 1.07) - .5) * 2.0)); c += vec3(1.0, .80, .52) * kmTrain.y * w * .55 / (1.0 + side * side * .34) * exp(-max(l.z - 2.0, 0.0) * .7); }
      float a = (l.x - kmTrain.x) * kmTrain.z - 12.5; if (a > .0) { float b = length(vec2(l.y, l.z - .8)) / (1.1 + a * .30); c += vec3(1.0, .86, .62) * kmTrain.y * 2.6 * exp(-b * b * 1.6) / (1.0 + a * a * .012); } }
    return c;
  }
  float kmBare = 0.0; // 这一点不积雪的程度（浪冲得到的沙）
  vec3 kmShade(vec3 alb, vec3 N, vec3 p, vec3 l, float sky, vec3 lamp, float gl, float wetK, float occ) {
    vec3 V = normalize(cameraPosition - p); float open = wbOpenAt(p), up = smoothstep(.55, .95, N.z), wet = wbRain.x * mix(.35, 1.0, up) * open * wetK, d = distance(cameraPosition, p);
    alb *= mix(1.0, .56, wet); gl = mix(gl, .86, wet * up); float pool = 0.0; vec3 M_ = N;
    if (wbRain.z > .002 && N.z > .97) { pool = smoothstep(.0, .05, wbLow(p.xy) - (.95 - .30 * wbRain.z)) * wetK * open; M_ = normalize(mix(N, vec3(0.0, 0.0, 1.0), pool)); }
    if (wbRain.y > .01 && N.z > .9) M_ = normalize(M_ + vec3(wbDrops(p.xy, d).xy * .22 * (pool + wet * .3), 0.0));
    if (wbSnow.x > .002) { float n = kmN(p * 2.3) * .6 + kmN(p * 9.0) * .4, k = smoothstep(.62, .80, wbSnow.x * open * smoothstep(.25, .85, N.z + (n - .5) * .5) + (n - .5) * .3) * (1.0 - kmBare); alb = mix(alb, vec3(.80, .84, .90), k); gl *= 1.0 - k; }
    float vis = wbSunVis(p, N), ndl = max(dot(N, wbSunDir), 0.0); vec3 c = alb * (kmAmb * sky * occ * mix(vec3(1.0), vec3(1.05, 1.0, .92), clamp(-N.z, 0.0, 1.0)) + kmSun * ndl * vis + lamp * kmLamp * 1.15 + kmGlow(l, N));
    if (gl + pool > .02) { float f0 = .04, nv = max(dot(M_, V), 0.0), F = f0 + (1.0 - f0) * pow(1.0 - nv, 5.0); vec3 R = reflect(-V, M_); vec3 r = kmMirror(R) * min(sky * 1.1, 1.0); float k = clamp(F * mix(gl * gl, 1.0, pool) * mix(1.0, 1.8, gl), 0.0, mix(mix(.9, .30, wet * up), .66, pool)); /* 湿路面只映出一层天光，标线还看得见；真正积了水的地方才像镜子 */ c = mix(c, r, k);
      c += kmSun * vis * pow(max(dot(R, wbSunDir), 0.0), mix(12.0, 220.0, gl)) * gl * 1.4; c += (lamp * kmLamp + kmGlow(l + vec3(0.0, 0.0, .4), normalize(R + N))) * k * .9; }
    if (wbFire.w > .002) c = wbFireLit(c, p); return c;
  }
  vec3 kmAir(vec3 c, vec3 p) { if (wbDive.y > .5) return wbUnder(c, p, cameraPosition); vec3 v = p - cameraPosition; float d = length(v); return mix(c, kmBase(normalize(vec3(v.xy, abs(v.z) * .2 + .01)), 1.0), 1.0 - exp(-d * mix(1.0 / 7000.0, 1.0 / 900.0, kmGrey))); }
`;
// 材质细纹：砖缝、板缝、瓦楞、模板印、锈水。按本地坐标现画，远近都清楚；h 是凹凸高度（米），由屏幕导数换成法线
export const detailGLSL = `
  float kmLine(float x, float p, float w) { float f = abs(fract(x / p + .5) - .5) * p, a = max(fwidth(x), 1e-4); return (1.0 - smoothstep(w, w + a, f)) * min(1.0, p / (a * 3.0)); }
  float kmH2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  void kmBricks(vec2 q, vec2 s, float gap, out float m, out float id) { float row = floor(q.y / s.y); q.x += mod(row, 2.0) * s.x * .5; m = max(kmLine(q.x, s.x, gap), kmLine(q.y, s.y, gap)); id = kmH2(vec2(floor(q.x / s.x + .5), row)); }
  // 返回凹凸高度；a 固有色会被改写
  float kmDetail(int id, vec3 l, vec3 n, float d, inout vec3 a) {
    float h = 0.0, m, k, far = 1.0 - smoothstep(26.0, 60.0, d); bool side = abs(n.z) < .6; float u = abs(n.x) > abs(n.y) ? l.y : l.x; vec2 q = side ? vec2(u, l.z) : l.xy; float lu = dot(a, vec3(.3, .59, .11));
    if (id == 1) { kmBricks(q, vec2(.23, .075), .006, m, k); a = mix(a * mix(.62, 1.34, k) * mix(vec3(1.0), vec3(1.08, .98, .90), k), vec3(.13, .115, .10), m); h = -m * .010 + k * .006; }
    else if (id == 2) { kmBricks(q, vec2(.40, .20), .006, m, k); float r = side ? .5 + .5 * sin(u * 6.2832 / .05) : .5; a = a * mix(.80, 1.16, k) * mix(1.0, .72 + .42 * r, far); a = mix(a, a * .45, m); h = r * .006 - m * .008; }
    else if (id == 3) { float w = .34 + .30 * kmH2(vec2(floor(q.y / .21), 3.0)); kmBricks(q, vec2(w, .21), .009, m, k); float r = kmN(vec3(q * 7.0, k * 9.0)); a = mix(a * mix(.74, 1.22, k) * (.82 + .36 * r), a * vec3(.42, .38, .32), m); h = r * .022 - m * .016; }
    else if (id == 4) { float f = fract(l.z / .155); if (side) { a *= mix(.50, 1.0, smoothstep(0.0, .10 + fwidth(l.z) * 3.0, f)) * (.95 + .10 * kmH2(vec2(floor(l.z / .155), 1.0))); h = -f * .013; } }
    else if (id == 5) { m = side ? max(kmLine(u, .91, .004), kmLine(l.z + .1, 3.02, .006)) : 0.0; float s = smoothstep(.60, .86, kmN(vec3(u * 5.0, l.z * .55, 2.0))) * smoothstep(.35, .7, kmN(vec3(u * .8, l.z * .3, 7.0))); if (side) a = mix(a, vec3(.42, .22, .09) * (lu * 1.4 + .15), s * .20); a = mix(a, a * .42, m); h = -m * .006 + kmN(vec3(q * 55.0, 1.0)) * .0012 * far; }
    else if (id == 6) { float s = sin(l.z * 6.2832 / .078); a *= .80 + .24 * s; h = s * .010; }
    else if (id == 7) { float r = kmN(vec3(l.xy * 1.7, 3.0)); a *= .84 + .30 * r; }
    else if (id == 8) { m = side ? max(kmLine(u, 1.82, .005), kmLine(l.z + .3, .91, .005)) : 0.0; vec2 g = vec2(fract(u / .91 + .5) - .5, fract((l.z + .755) / .91) - .5) * .91; float hole = side ? 1.0 - smoothstep(.014, .020, length(g)) : 0.0; float s = side ? smoothstep(.52, .85, kmN(vec3(u * 3.2, l.z * .35, 5.0))) : 0.0; a *= 1.0 - .30 * s; a = mix(a, a * .55, max(m, hole)); float p = smoothstep(.72, .80, kmN(vec3(q * 38.0, 4.0))) * far; a *= 1.0 - .35 * p; h = -max(m * .004, hole * .02) - p * .003 + kmN(vec3(q * 21.0, 1.0)) * .003 * far; }
    else if (id == 9) { float p = smoothstep(.70, .80, kmN(l * 46.0)) * far, r = kmN(l * 9.0); a *= (.86 + .26 * r) * (1.0 - .34 * p); h = -p * .003 + r * .004; }
    else if (id == 10) { float w = side ? l.z : l.y, i = floor(w / .14); m = kmLine(w, .14, .005); float g = kmN(vec3(l.xy * vec2(1.6, 40.0), i)) * far; a = mix(a * (.72 + .34 * kmH2(vec2(i, 5.0)) + .30 * g), a * .22, m); h = -m * .010 + g * .002; }
    else if (id == 11) { float r = kmN(l * 6.0), s = kmN(l * vec3(17.0, 17.0, 26.0)), t = kmN(l * 48.0); a *= .62 + .42 * r + .26 * s + .18 * (t - .5) * far; a = mix(a, a * vec3(.72, .86, .52), smoothstep(.62, .80, kmN(l * 1.3)) * smoothstep(-.2, .6, n.z) * .7); h = (r * .030 + s * .016 + t * .005) * far; }
    else if (id == 12) { float r = kmN(l * 34.0), s = side ? smoothstep(.62, .88, kmN(vec3(u * 4.0, l.z * .4, 8.0))) : 0.0; a *= .93 + .12 * r * far; a *= 1.0 - .20 * s; h = r * .0035 * far; }
    else if (id == 13) { kmBricks(l.xy, vec2(.21, .105), .004, m, k); a = mix(a * mix(.78, 1.16, k), a * .40, m); h = -m * .005 + k * .002; }
    else if (id == 14) { float s = smoothstep(.40, .66, kmN(vec3(l.x * 2.6, l.y * 2.6, l.z * .7))); a = mix(a, vec3(.20, .23, .10), s * .55); h = kmN(l * 6.0) * .01; }
    else if (id == 15) { float s = smoothstep(.50, .80, kmN(vec3(l.xy * 14.0, l.z * .55))); a *= 1.0 - .26 * s; a *= .90 + .18 * kmN(l * 24.0) * far; h = kmN(l * 30.0) * .002 * far; }
    else if (id == 16) { float r = kmN(vec3(l.xy * 2.2, 1.0)), s = kmN(vec3(l.xy * vec2(13.0, 11.0), l.z * 7.0)), t = kmN(vec3(l.xy * 42.0, l.z * 20.0)); a *= .50 + .52 * r + .46 * s + .40 * (t - .5) * far; a = mix(a, a * vec3(1.55, 1.30, .72), smoothstep(.58, .78, kmN(l * .8 + 4.0)) * .6); h = (s * .05 + t * .02) * far; }
    else { float r = kmN(l * 23.0), s = kmN(l * 85.0); a *= mix(1.0, .78 + .28 * r + .16 * s, far); h = r * .003 * far; }
    return h;
  }
  vec3 kmBump(vec3 N, vec3 l, float h, float d) { // 用屏幕导数把高度变成法线，远处自己收掉。l 是街区本地坐标：世界坐标有两万多米，精度只剩 2 毫米，近看全是噪点
    vec3 ex = dFdx(l), ey = dFdy(l), sx = vec3(kmUX * ex.x + kmUY * ex.y, ex.z), sy = vec3(kmUX * ey.x + kmUY * ey.y, ey.z), r1 = cross(sy, N), r2 = cross(N, sx); float det = dot(sx, r1); vec3 g = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2); return normalize(abs(det) * N - g * (1.0 - smoothstep(12.0, 34.0, d))); }
`;
// 屏障里的成片调子（post.js 用）：中间调不动，高光柔和收口，灯有一圈光晕
export const gradeGLSL = `
  vec3 kmGrade(vec3 c, vec3 glow, vec2 q) { c = c * .985 + glow * .55; c *= 1.0 - .20 * pow(dot(q, q) * 2.0, 1.2); float l = dot(c, vec3(.2126, .7152, .0722)); c = max(mix(vec3(l), c, 1.05), 0.0); c = .18 * pow(c / .18 + 1e-5, vec3(1.14)); vec3 s = .55 + .45 * (1.0 - exp(-(c - .55) / .45)); return mix(c, s, step(.55, c)); }
`;
