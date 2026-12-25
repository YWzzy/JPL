import * as THREE from 'three';
import { light, addLamp, clock } from './light.js';
import { loadPack, build } from './pack.js';
import { loadPrefs } from './settings.js';

// 花火大会。每一颗星的位置都由着色器按“初速、空气阻力、下坠、风”从点火时刻直接算出来，CPU 只在开花那一刻写一行参数，所以满天几万颗星也不占帧时间。
// 会场在 VENUES，花型在 KIND（着色器）和 SHELL（配方），整场的编排在 PROGRAM。爆开的光记在 light.wbFire，所有材质共用：湖面、雪、房子、人脸都会跟着亮。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), { clamp, smoothstep: smooth } = THREE.MathUtils, TAU = Math.PI * 2;
const ROWS = 128, COLS = 8, RIB = 12, MAX_R = 15000, MAX_S = 30000;
const KIND = { ball: 0, dome: 1, ring: 2, senrin: 3, shape: 4, palm: 5, comet: 6, niagara: 7, bees: 8, cross: 9 }, SHAPE = { heart: 0, smile: 1, butterfly: 2, star: 3 };
const INK = { red: [1, .13, .07], orange: [1, .38, .08], gold: [1, .60, .20], lemon: [1, .84, .22], green: [.20, 1, .30], aqua: [.18, .92, 1], blue: [.20, .36, 1], violet: [.66, .24, 1], pink: [1, .30, .52], silver: [.92, .95, 1], white: [1, .94, .84], amber: [1, .47, .12] };

const core = `
  uniform highp sampler2D hbT; uniform float hbNow, hbPx, hbGain; uniform vec2 hbWind; uniform vec3 hbRight; float hbRow;
  vec4 hbG(int k) { return texelFetch(hbT, ivec2(k, int(hbRow + .5)), 0); }
  float hbH(float a, float b) { return fract(sin(a * 12.9898 + b * 78.233) * 43758.5453); }
  vec3 hbFib(float i, float n, float s) { float z = 1.0 - 2.0 * (i + .5) / n, a = i * 2.39996323 + s * 6.2832, q = sqrt(max(1.0 - z * z, 0.0)); return vec3(cos(a) * q, sin(a) * q, z); }
  vec2 hbShape(float u, float id) {
    float t = u * 6.2831853;
    if (id < .5) { float s = sin(t); return vec2(16.0 * s * s * s, 13.0 * cos(t) - 5.0 * cos(2.0 * t) - 2.0 * cos(3.0 * t) - cos(4.0 * t)) / 17.0; }
    if (id < 1.5) { if (u < .58) { t = u / .58 * 6.2832; return vec2(cos(t), sin(t)); } if (u < .82) { t = mix(3.50, 5.92, (u - .58) / .24); return vec2(cos(t), sin(t)) * .60; } float e = u < .91 ? -1.0 : 1.0, w = fract((u - .82) / .09) * 6.2832; return vec2(e * .34 + cos(w) * .09, .30 + sin(w) * .15); }
    if (id < 2.5) { float r = exp(sin(t)) - 2.0 * cos(4.0 * t) + pow(sin((2.0 * t - 3.14159) / 24.0), 5.0); return vec2(sin(t), cos(t)) * r / 3.4 + vec2(0.0, -.12); }
    float k = floor(u * 10.0), f = fract(u * 10.0), a = 1.5708 + k * .62832, b = a + .62832, ra = mod(k, 2.0) < .5 ? 1.0 : .42, rb = mod(k, 2.0) < .5 ? .42 : 1.0; return mix(vec2(cos(a), sin(a)) * ra, vec2(cos(b), sin(b)) * rb, f);
  }
  // 一行参数：0 中心、点火时刻；1 半径 R、阻力 k、下坠 g、寿命；2 颜色甲、花型；3 颜色乙、什么时候变色；4 拖尾秒数、粗细、点滅、种子；5 方向、附加数；6 星数、亮度、先后参差、延时；7 余烬色
  vec4 g0, g1, g2, g3, g4, g5, g6, g7; float hbI, hbJ, hbT0;
  void hbLoad(float row, float i) { hbRow = row; hbI = i; g0 = hbG(0); g1 = hbG(1); g2 = hbG(2); g3 = hbG(3); g4 = hbG(4); g5 = hbG(5); g6 = hbG(6); g7 = hbG(7); hbJ = hbH(i, g4.w); }
  float hbRun(float t) { return 1.0 - exp(-g1.y * t); }
  float hbSink(float t) { return g1.z / g1.y * (t - hbRun(t) / g1.y); }
  float hbOpen; // 这颗星这会儿亮不亮（千轮、尼亚加拉有先后）
  vec3 hbAt(float t) {
    float kind = g2.w, R = g1.x, n = g6.x, s = g4.w; vec3 c = g0.xyz; t = max(t, 0.0); hbOpen = 1.0; vec3 drift = vec3(hbWind * t * t * .5 / (1.0 + t * .4), 0.0);
    if (kind < .5) return c + hbFib(hbI, n, s) * R * (.965 + .07 * hbJ) * hbRun(t) - vec3(0.0, 0.0, hbSink(t)) + drift;
    if (kind < 1.5) { vec3 d = hbFib(hbI, n * 2.0, s); return c + d * R * (.93 + .12 * hbJ) * hbRun(t) - vec3(0.0, 0.0, hbSink(t)) + drift; }
    if (kind < 2.5) { vec3 a = normalize(g5.xyz), e1 = normalize(cross(a, vec3(.31, .17, .93))), e2 = cross(a, e1); float th = (hbI + .5) / n * 6.2831853; return c + (e1 * cos(th) + e2 * sin(th)) * R * hbRun(t) - vec3(0.0, 0.0, hbSink(t)) + drift; }
    if (kind < 3.5) { float m = g5.w, gr = floor(hbI / m), ng = n / m, h = hbH(gr, s + 3.1), td = g6.w + h * g6.z; vec3 d = hbFib(gr, ng, s) * R * (.30 + .70 * pow(hbH(gr, s + 7.7), .45)); hbOpen = step(td, t); vec3 o = c + d * hbRun(min(t, td + .4)) - vec3(0.0, 0.0, hbSink(t)) + drift; return o + hbFib(mod(hbI, m), m, h) * R * g5.x * (1.0 - exp(-3.4 * max(t - td, 0.0))); }
    if (kind < 4.5) { vec2 q = hbShape((hbI + .5) / n, g5.w); return c + (hbRight * q.x + vec3(0.0, 0.0, q.y)) * R * hbRun(t) - vec3(0.0, 0.0, hbSink(t)) + drift; }
    if (kind < 5.5) { float m = g5.w, br = floor(hbI / m), nb = n / m; float a = (br + .25 * hbH(br, s)) / nb * 6.2832 + s, el = mix(.10, 1.05, hbH(br, s + 1.7)); vec3 d = vec3(cos(a) * cos(el), sin(a) * cos(el), sin(el)); d = normalize(d + (vec3(hbH(hbI, 1.0), hbH(hbI, 2.0), hbH(hbI, 3.0)) - .5) * .10); return c + d * R * (.82 + .25 * hbJ) * hbRun(t) - vec3(0.0, 0.0, hbSink(t)) + drift; }
    if (kind < 6.5) { float u = min(t / g1.w, 1.0), e = 1.0 - (1.0 - u) * (1.0 - u); vec3 a = normalize(g5.xyz), e1 = normalize(cross(a, vec3(.31, .93, .17))), e2 = cross(a, e1); float ph = t * 11.0 + s * 40.0; vec3 fan = n > 1.5 ? (e1 * (hbJ - .5) + e2 * (hbH(hbI, s + 2.0) - .5)) * R * .10 * e : vec3(0.0); return c + a * R * e + fan + (e1 * cos(ph) + e2 * sin(ph)) * .9 * u; }
    if (kind < 7.5) { float per = 2.1 + .9 * hbJ, q = t / per + hbH(hbI, s + 5.0), cyc = floor(q), f = fract(q), x = (hbI + .5) / n + (hbH(hbI, cyc) - .5) * .012, sweep = t * .55; hbOpen = step(x, sweep) * step(cyc, floor((g6.w) / per + hbH(hbI, s + 5.0))); hbT0 = f; float fall = g1.x * (f * .75 + f * f * .30); return c + g5.xyz * (x - .5) + vec3(hbWind * f * f * 2.0, 0.0) + vec3((hbH(hbI, cyc + .3) - .5), (hbH(hbI, cyc + .7) - .5), 0.0) * 3.4 * f - vec3(0.0, 0.0, fall); }
    if (kind < 8.5) { vec3 d = hbFib(hbI, n, s); float a = t * (7.0 + 5.0 * hbJ) + hbJ * 40.0; vec3 e1 = normalize(cross(d, vec3(.2, .3, .93))), e2 = cross(d, e1); return c + d * R * hbRun(t) + (e1 * cos(a) + e2 * sin(a)) * R * .085 * min(t * 1.6, 1.5) - vec3(0.0, 0.0, hbSink(t)) + drift; }
    float gr = floor(hbI / 4.0), leg = mod(hbI, 4.0); vec3 d = hbFib(gr, n / 4.0, s), e1 = normalize(cross(d, vec3(.2, .3, .93))), e2 = cross(d, e1); float a = leg * 1.5708 + hbH(gr, s) * 6.0, ts = g6.w; return c + d * R * hbRun(t) + (e1 * cos(a) + e2 * sin(a)) * R * .46 * (1.0 - exp(-2.7 * max(t - ts, 0.0))) - vec3(0.0, 0.0, hbSink(t)) + drift;
  }`;

const starVS = `${core}
  uniform float hbAir; attribute vec2 iS; varying vec2 vQ; varying vec3 vC, vE; varying vec2 vK;
  void main() {
    hbLoad(iS.x, iS.y); float t = hbNow - g0.w, kind = g2.w, life = g1.w * (kind > 5.5 && kind < 7.5 ? 1.0 : .84 + .30 * hbJ), u = t / life; gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    if (t < 0.0 || (kind < 6.5 || kind > 7.5) && u > 1.0) { return; }
    float a = position.x, trail = g4.x, back = kind > 6.5 && kind < 7.5 ? 0.0 : a * min(trail, t); hbAt(t); float open = hbOpen; if (open < .5) return; /* 没点着的星整颗不画：只丢掉一部分顶点会拉出一道光柱 */ vec3 p = hbAt(t - back); float f0 = hbT0; vec3 q = hbAt(t - back - max(trail, .02) * .06); 
    if (kind > 6.5 && kind < 7.5) { float f = f0; p.z += a * trail * g1.x * .9 * (1.0 - f * .4); q = p + vec3(0.0, 0.0, 1.0); u = f; p.z = max(p.z, g7.w); }
    else p.z -= pow(max(back, 1e-4), 1.35) * 1.5 * step(6.5, trail * 10.0); // 长尾的余烬留在原处，慢慢往下落
    vec3 v = cameraPosition - p, dirn = q - p; float d = length(v), px = d * hbPx, w = g4.y * 1.5 * (1.0 - .5 * a), fine = clamp(w / (px * 1.7), .02, 1.0); w = max(w, px * 1.7);
    vec3 s = cross(dirn, v); float sl = length(s); s = sl > 1e-4 ? s / sl : vec3(0.0, 0.0, 1.0); p += s * position.y * w; if (a < .001) p -= normalize(dirn + vec3(1e-4)) * w * .9; // 头上圆一点
    float I = hbGain * (1.0 + 1.5 * exp(-t * 6.5)) * (1.0 - smoothstep(.70, 1.0, u)); if (kind > 5.5 && kind < 6.5) I = hbGain * (1.0 - smoothstep(.80, 1.0, u)) * smoothstep(0.0, .04, t); if (kind > 6.5 && kind < 7.5) I = hbGain * (1.0 - smoothstep(.45, 1.0, u));
    float tw = g4.z; if (tw > 0.0) I *= mix(1.0, step(.52, hbH(hbI, floor(hbNow * 12.0 + hbJ * 9.0))) * 2.1, tw * smoothstep(.38, .62, u));
    vec3 col = mix(g2.rgb, g3.rgb, smoothstep(g3.w - .035, g3.w + .035, u + (hbJ - .5) * .05)); col = mix(col, vec3(1.25, 1.12, .95), .62 * exp(-t * 5.0) * step(kind, 5.5));
    vC = col * I * g6.y * pow(fine, .72) * exp(-d * hbAir); vE = g7.rgb * I * g6.y * pow(fine, .72) * exp(-d * hbAir); vQ = position.xy; vK = vec2(hbJ * 61.0 + hbI, trail); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
  }`;
const starFS = `
  uniform float hbNow; varying vec2 vQ; varying vec3 vC, vE; varying vec2 vK;
  float hh(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  void main() {
    float a = clamp(vQ.x, 0.0, 1.0), y = min(abs(vQ.y), 1.0), e = (1.0 - y) * (1.0 - y) * .55 + (1.0 - smoothstep(.16, .55, y)), long1 = smoothstep(.3, 1.2, vK.y), fade = pow(max(1.0 - a, 1e-4), mix(1.1, 1.45, long1)), bits = mix(1.0, .35 + 1.9 * step(.55, hh(vec2(floor(a * 34.0 + vK.x), floor(hbNow * 15.0 + a * 5.0)))), long1 * smoothstep(.10, .45, a));
    vec3 c = mix(vC, vE, smoothstep(.03, .38, a)) * fade * bits + vC * (1.0 - smoothstep(0.0, .10, a)) * 1.1; gl_FragColor = vec4(max(c * e, 0.0), 1.0);
    #include <colorspace_fragment>
  }`;
const glowVS = `${core}
  uniform float hbAir; varying vec2 vQ; varying vec3 vC;
  void main() {
    hbLoad(float(gl_InstanceID), 0.0); float t = hbNow - g0.w, life = g1.w, u = t / life, kind = g2.w; gl_Position = vec4(2.0, 2.0, 2.0, 1.0); if (g6.x < .5 || t < 0.0 || u > 1.0) return;
    vec3 c = g0.xyz - vec3(0.0, 0.0, hbSink(t)); float size = g1.x * (.62 + .5 * hbRun(t)), I = (exp(-t * 7.5) * .26 + .008 * (1.0 - u) * smoothstep(0.0, .3, t)) * g7.w;
    if (kind > 5.5 && kind < 6.5) { c = hbAt(t); size = 7.0 + g4.y * 7.0; I = .34 * (1.0 - smoothstep(.8, 1.0, u)); } if (kind > 6.5 && kind < 7.5) { size = length(g5.xyz) * .55; c.z -= g1.x * .5; I = .10 * smoothstep(0.0, 1.5, t) * (1.0 - smoothstep(.9, 1.0, u)); }
    vec3 v = normalize(cameraPosition - c), s = normalize(cross(vec3(0.0, 0.0, 1.0), v)), up = cross(v, s); vQ = position.xy; vC = mix(g2.rgb, vec3(1.0, .93, .82), exp(-t * 9.0) * .45) * I * mix(1.0, hbGain, .7) * min(g6.y, 2.4) * exp(-distance(cameraPosition, c) * hbAir) * (kind > 5.5 ? 1.0 : clamp(g6.x / 160.0, .25, 1.0)); gl_Position = projectionMatrix * viewMatrix * vec4(c + (s * position.x + up * position.y) * size * 1.7, 1.0);
  }`;
const glowFS = `varying vec2 vQ; varying vec3 vC; void main() { float r = dot(vQ, vQ), k = exp(-r * 5.2) * .55 + exp(-r * 22.0) * .8 - .004; if (k <= 0.0) discard; gl_FragColor = vec4(vC * k, 1.0);
  #include <colorspace_fragment>
}`;
// 烟：每朵花开过留下几团，被后面的火光映亮，顺着风慢慢散
const smokeVS = `attribute vec4 iA, iB; uniform float hbNow; uniform vec2 hbWind; uniform vec4 wbFire; uniform vec3 wbFireCol, wbHazeCol; uniform float hbAir; varying vec2 vQ; varying vec4 vC; varying float vS;
  void main() { float t = hbNow - iA.w, u = t / iB.y; gl_Position = vec4(2.0, 2.0, 2.0, 1.0); if (t < 0.0 || u > 1.0) return; vec3 c = iA.xyz + vec3(hbWind * t * 2.6, -t * .7); float size = iB.x * (.55 + 1.15 * sqrt(u)); vec3 v = cameraPosition - c; float d = length(v); v /= d; vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), v)), up = cross(v, s); vQ = position.xy; vS = iB.z;
    vec3 q = wbFire.xyz - c; float f = wbFire.w / (1.0 + dot(q, q) / 16000.0); vC = vec4(wbHazeCol * .10 + vec3(.010, .011, .016) + wbFireCol * f * .075, smoothstep(0.0, .12, u) * pow(1.0 - u, 1.5) * .30 * exp(-d * hbAir)); gl_Position = projectionMatrix * viewMatrix * vec4(c + (s * position.x + up * position.y) * size, 1.0); }`;
const smokeFS = `varying vec2 vQ; varying vec4 vC; varying float vS; float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
  void main() { float k = n(vQ * 1.7 + vS) * .62 + n(vQ * 4.1 - vS) * .38, a = smoothstep(.12, .85, 1.0 - length(vQ) + (k - .5) * .9) * vC.a; if (a < .004) discard; gl_FragColor = vec4(vC.rgb * (.7 + .6 * k), a);
  #include <colorspace_fragment>
}`;

// —— 配方：一发由几层组成。r 半径，n 星数，k 阻力，g 下坠，life 寿命，trail 拖尾秒数，w 粗细 ——
const mix3 = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k), EMBER = [1, .42, .10];
const SHELL = {
  kiku: (o, R) => [{ kind: 'ball', r: R, n: 380, k: 1.75, g: 6, life: 3.5, trail: .62, w: .62, a: o.a, b: o.b, ch: o.b ? .46 : 2, e: mix3(o.a, EMBER, .55), tw: .5 }, ...(o.c ? [{ kind: 'ball', r: R * .44, n: 130, k: 2.0, g: 6, life: 2.9, trail: .30, w: .62, a: o.c, e: o.c, tw: .3 }] : [])],
  yae: (o, R) => [{ kind: 'ball', r: R, n: 460, k: 1.8, g: 6, life: 3.7, trail: .55, w: .62, a: o.a, b: o.b, ch: .5, e: mix3(o.a, EMBER, .5), tw: .6 }, { kind: 'ball', r: R * .66, n: 260, k: 2.0, g: 6, life: 3.2, trail: .10, w: .85, a: o.c, e: o.c }, { kind: 'ball', r: R * .38, n: 120, k: 2.1, g: 6, life: 3.0, trail: .10, w: .85, a: o.d || INK.white, e: o.d || INK.white }, { kind: 'ball', r: R * .16, n: 36, k: 2.2, g: 6, life: 2.7, trail: .08, w: .9, a: INK.silver, e: INK.silver, tw: 1 }],
  botan: (o, R) => [{ kind: 'ball', r: R, n: 360, k: 2.3, g: 6, life: 2.9, trail: .09, w: .95, a: o.a, b: o.b, ch: o.b ? .42 : 2, e: o.a }, ...(o.c ? [{ kind: 'ball', r: R * .5, n: 130, k: 2.4, g: 6, life: 2.6, trail: .08, w: .9, a: o.c, e: o.c }] : [])],
  kamuro: (o, R) => [{ kind: 'ball', r: R, n: o.n || 400, k: 1.15, g: 15, life: o.life || 6.6, trail: 3.1, w: .60, a: mix3(o.a || INK.gold, INK.white, .25), e: o.e || [1, .47, .13], tw: 1, amp: 1.5 }],
  yanagi: (o, R) => [{ kind: 'palm', r: R, n: 130, ex: 1, k: 1.0, g: 19, life: 6.2, trail: 2.7, w: .66, a: o.a || INK.gold, e: o.e || o.a || INK.gold, tw: .8, amp: 1.5 }],
  yashi: (o, R) => [{ kind: 'palm', r: R, n: 110, ex: 7, k: 1.5, g: 11, life: 3.9, trail: 1.25, w: 1.0, a: mix3(o.a, INK.white, .3), e: o.a, tw: .4, amp: 1.7 }],
  senrin: (o, R) => (o.set || [o.a]).map((a, i, l) => ({ kind: 'senrin', r: R, n: Math.round(60 / l.length) * 28, ex: 28, ax: [.215, 0, 0], k: 2.4, g: 5, life: 3.6, trail: .11, w: .66, a, b: INK.silver, ch: .72, e: a, spread: .85, delay: .55 + i * .12, tw: .7 })),
  ring: (o, R) => [{ kind: 'ball', r: R * .56, n: 200, k: 2.2, g: 6, life: 2.9, trail: .10, w: .9, a: o.a, e: o.a }, { kind: 'ring', r: R, n: 90, k: 2.0, g: 6, life: 3.1, trail: .16, w: .9, a: o.b || INK.silver, e: o.b || INK.silver, ax: o.ax || [.35, .25, .9] }],
  kata: (o, R) => [{ kind: 'shape', r: R, n: o.n || 92, ex: SHAPE[o.shape], k: 2.6, g: 5, life: 3.9, trail: .06, w: 1.15, a: o.a, b: o.b, ch: o.b ? .55 : 2, e: o.a, amp: 2.0 }],
  bees: (o, R) => [{ kind: 'bees', r: R, n: 130, k: 1.7, g: 5, life: 2.9, trail: .34, w: .55, a: o.a, e: mix3(o.a, INK.white, .4), amp: 1.9 }],
  cross: (o, R) => [{ kind: 'cross', r: R, n: 46 * 4, k: 1.7, g: 6, life: 3.0, trail: .42, w: .62, a: o.a, b: o.b, ch: .40, e: o.a, delay: .85 }],
  strobe: (o, R) => [{ kind: 'ball', r: R, n: 300, k: 2.1, g: 7, life: 4.6, trail: .05, w: .95, a: o.a || INK.white, e: INK.white, tw: 1, amp: 2.2 }],
  dome: (o, R) => [{ kind: 'dome', r: R, n: 280, amp: .95, k: 1.9, g: 7, life: 3.1, trail: .55, w: .75, a: o.a, b: o.b, ch: o.b ? .5 : 2, e: mix3(o.a, EMBER, .3), tw: .5 }, { kind: 'dome', r: R * .5, n: 120, amp: 1.0, k: 2.1, g: 7, life: 2.7, trail: .12, w: .9, a: o.c || INK.white, e: o.c || INK.white }],
};

// —— 编排。at(秒, 花型, 横向位置, 高度, 半径, 颜色…)，秒是开花的时刻，上升的时间往前算 ——
const PROGRAM = [
  { name: '开幕', say: '第一幕　开场。先数一数，从看见到听见隔了几秒？', len: 25, run({ at, tora }) {
    for (let i = 0; i < 7; i++) tora(1.2 + Math.abs(i - 3) * .22, (i - 3) * 26, (i - 3) * .10, 150 - Math.abs(i - 3) * 14, INK.silver); at(6.4, 'yae', 0, 270, 128, { a: INK.gold, b: INK.red, c: INK.aqua, d: INK.lemon }); at(11.4, 'botan', -84, 220, 92, { a: INK.red, c: INK.lemon }); at(12.6, 'botan', 86, 235, 96, { a: INK.blue, c: INK.silver }); at(17.0, 'yae', -20, 290, 138, { a: INK.violet, b: INK.green, c: INK.orange, d: INK.white }); at(21.2, 'kamuro', 30, 300, 150, {}); } },
  { name: '水上', say: '第二幕　水上花。半个圆在天上，半个圆在水里。', len: 25, run({ at, water, tora }) {
    const C = [INK.red, INK.orange, INK.lemon, INK.green, INK.aqua, INK.blue, INK.violet]; for (let i = 0; i < 7; i++) water(1.0 + i * .55, (i - 3) * 62, 70, { a: C[i], c: INK.white }); for (let i = 0; i < 7; i++) water(6.6 + i * .42, (3 - i) * 62, 76, { a: C[(i + 3) % 7], b: INK.silver, c: C[i] }); at(9.4, 'yashi', -70, 200, 104, { a: INK.gold }); at(10.3, 'yashi', 72, 210, 104, { a: INK.gold }); for (const x of [-124, -62, 0, 62, 124]) water(13.2, x, 92, { a: INK.gold, b: INK.pink, c: INK.aqua }); at(14.6, 'yashi', 0, 255, 128, { a: INK.silver });
    for (let i = 0; i < 9; i++) tora(17.4 + i * .16, (i - 4) * 28, (i - 4) * .12, 120, i % 2 ? INK.aqua : INK.pink); at(20.2, 'cross', -80, 230, 100, { a: INK.lemon, b: INK.pink }); at(20.8, 'cross', 82, 240, 100, { a: INK.aqua, b: INK.lemon }); } },
  { name: '千轮', say: '第三幕　千轮菊。一朵散成几十朵。', len: 26, run({ at }) {
    at(1.6, 'senrin', 0, 260, 118, { set: [INK.red, INK.lemon, INK.aqua] }); at(6.0, 'senrin', -98, 225, 104, { set: [INK.violet, INK.pink] }); at(6.8, 'senrin', 98, 240, 104, { set: [INK.green, INK.lemon] }); at(11.2, 'bees', -60, 210, 92, { a: INK.gold }); at(11.7, 'bees', 62, 225, 92, { a: INK.silver }); at(14.8, 'senrin', -120, 215, 92, { set: [INK.orange, INK.lemon] }); at(15.4, 'senrin', 0, 300, 126, { set: [INK.blue, INK.aqua, INK.silver] }); at(16.0, 'senrin', 122, 220, 92, { set: [INK.pink, INK.violet] }); at(20.6, 'strobe', -50, 265, 118, {}); at(21.4, 'strobe', 58, 245, 108, { a: INK.lemon }); } },
  { name: '型物', say: '第四幕　猜猜这是什么形状？', len: 23, run({ at }) {
    at(1.6, 'kata', 0, 240, 74, { shape: 'heart', a: INK.pink, b: INK.red }); at(6.0, 'kata', -92, 215, 62, { shape: 'smile', n: 120, a: INK.lemon }); at(6.9, 'kata', 92, 230, 62, { shape: 'butterfly', n: 170, a: INK.aqua, b: INK.violet }); at(11.4, 'kata', 0, 255, 72, { shape: 'star', n: 100, a: INK.lemon, b: INK.silver }); at(12.0, 'ring', -110, 230, 88, { a: INK.orange, b: INK.aqua, ax: [.5, .2, .85] }); at(12.5, 'ring', 110, 240, 88, { a: INK.violet, b: INK.lemon, ax: [-.4, .3, .86] }); for (let i = 0; i < 3; i++) at(17 + i * .7, 'kata', (i - 1) * 104, 225 + (i % 2) * 34, 56, { shape: 'heart', a: [INK.red, INK.pink, INK.violet][i] }); } },
  { name: '连发', say: '第五幕　连发。来了——', len: 36, run({ at, tora, R }) {
    const C = [INK.red, INK.lemon, INK.green, INK.aqua, INK.violet, INK.pink, INK.orange, INK.blue]; for (let k = 0; k < 4; k++) for (let i = 0; i < 9; i++) tora(1 + k * 1.7 + i * .085, 0, (k % 2 ? 4 - i : i - 4) * .20, 165, C[(k * 2 + (i & 1)) % 8]); for (let i = 0; i < 16; i++) at(3.2 + i * .42, 'botan', (i % 2 ? 1 : -1) * (30 + (i * 37) % 110), 170 + (i * 53) % 90, 52 + (i * 7) % 18, { a: C[i % 8], c: i % 3 ? null : INK.white });
    for (let i = 0; i < 11; i++) { tora(11.2 + i * .13, -150 + i * 30, 0, 130, INK.gold); tora(13.2 + i * .13, 150 - i * 30, 0, 130, INK.silver); } for (let i = 0; i < 12; i++) at(12.4 + i * .5, i % 3 === 2 ? 'cross' : 'kiku', -132 + (i * 91) % 265, 200 + (i * 41) % 100, 72 + (i * 11) % 24, { a: C[(i * 3) % 8], b: C[(i * 3 + 4) % 8] }); for (let k = 0; k < 3; k++) for (const s of [-1, 1]) for (let i = 0; i < 5; i++) tora(20 + k * .9 + i * .08, s * 140, -s * (.10 + i * .13), 210, C[(k + i) % 8]);
    for (let i = 0; i < 5; i++) at(23.4 + i * .28, 'yae', (i - 2) * 72, 250 + (i % 2) * 40, 96, { a: C[i], b: C[i + 3], c: C[(i + 5) % 8], d: INK.white }); for (let i = 0; i < 18; i++) at(25.6 + i * .24, 'botan', -150 + R() * 300, 150 + R() * 150, 44 + R() * 26, { a: C[i % 8] }); at(30.8, 'strobe', 0, 280, 150, {}); } },
  { name: '银瀑', say: '第六幕　尼亚加拉。光从半空一直流进水里。', len: 27, run({ at, niagara }) { niagara(1.2, 16); at(6.5, 'yanagi', -60, 270, 120, { a: INK.gold }); at(9.5, 'yanagi', 66, 285, 124, { a: INK.green, e: [.5, .9, .3] }); at(13.0, 'yanagi', 0, 300, 135, { a: INK.silver, e: [.8, .82, .9] }); at(20.6, 'kiku', 0, 250, 110, { a: INK.gold, b: INK.silver, c: INK.red }); } },
  { name: '锦冠', say: '终幕　锦冠菊。', len: 47, run({ at, tora, water, cheer, R }) {
    at(2.0, 'kamuro', 0, 290, 150, {}); at(6.4, 'kamuro', -96, 260, 134, {}); at(7.0, 'kamuro', 96, 270, 134, {}); for (let i = 0; i < 9; i++) tora(11 + i * .10, (i - 4) * 34, (i - 4) * .10, 170, INK.gold); for (let i = 0; i < 7; i++) at(12.6 + i * .62, 'kamuro', [-140, 120, -30, 160, -100, 60, 0][i], 230 + (i * 47) % 100, 118 + (i % 3) * 14, { n: 300 }); for (const x of [-124, -62, 0, 62, 124]) water(17.4, x, 90, { a: INK.gold, c: INK.white });
    for (let i = 0; i < 22; i++) at(19.2 + i * .22, i % 4 === 3 ? 'strobe' : 'botan', -170 + R() * 340, 150 + R() * 170, 50 + R() * 34, { a: [INK.red, INK.white, INK.gold, INK.lemon][i % 4], c: INK.white }); for (let i = 0; i < 12; i++) at(21.2 + i * .36, 'kamuro', -190 + (i * 119) % 380, 230 + (i * 61) % 150, 136, { n: 280 }); for (let k = 0; k < 3; k++) for (const s of [-1, 1]) for (let i = 0; i < 6; i++) tora(19.4 + k * 1.5 + i * .09, s * 170, -s * (.05 + i * .11), 240, k % 2 ? INK.silver : INK.gold); for (const x of [-186, -124, -62, 0, 62, 124, 186]) water(24.6, x, 84, { a: INK.gold, b: INK.silver, c: INK.white }); at(30.6, 'kamuro', 0, 400, 265, { n: 900, life: 9.5, big: true }); at(30.7, 'yae', 0, 400, 118, { a: INK.white, b: INK.red, c: INK.aqua, d: INK.lemon }); cheer(32.4, 1); cheer(35.5, .8); } },
];

// —— 会场 ——
// far：台船离看台大约多远；size：花的大小和高度乘多少；lift：不在水上放的，离地多高算起
const VENUES = [
  { id: 'yamanaka', name: '山中湖', note: '富士山正前方，湖面当镜子（推荐）', far: 440, size: 1 },
  { id: 'kawaguchi', name: '河口湖', note: '北岸看湖，富士山在后头', far: 480, size: .95 },
  { id: 'beach', name: '青湾海上', note: '老村子的海滩，花开在海面上', far: 470, size: 1.05 },
  { id: 'ginzan', name: '银山温泉', note: '雪谷上空，夹在两排旅馆当中看', far: 265, size: .62, lift: 52 },
];

export async function createHanabi(ctx) {
  const { scene, camera, terrain, fx, hero, body, view, colliders, interact } = ctx, R = (i => () => (i = (i * 48271) % 2147483647) / 2147483647)(20261224), group = new THREE.Group(); group.name = '花火'; group.visible = false; scene.add(group);
  // 台船停在哪：看台正前方那片水里，离岸最宽敞、又不太偏的一点
  const raft = (s, f, r, far) => { let best = null; for (let a = 150; a <= far + 100; a += 20) for (let b = -140; b <= 140; b += 20) { const p = V(s.x, s.y).addScaledVector(f, a).addScaledVector(r, b); let room = 0; for (const q of [0, 40, 80, 120, 160]) { let ok = true; for (const e of q ? [-q, q] : [0]) if (terrain.water(p.x + r.x * e, p.y + r.y * e) <= terrain.NONE + 1) ok = false; if (!ok) break; room += 40; } const cost = Math.abs(a - far) * .35 + Math.abs(b) * .55 - room; if (!best || cost < best[0]) best = [cost, p]; } return best[1]; };
  // 水上观礼台搭在哪：看台左右挪着找一段空岸，后沿搭在岸上，前面伸进水里
  const berth = (s, f, r) => {
    for (const b of [0, 9, -9, 18, -18, 27, -27, 36, -36, 48, -48]) {
      let a = -14; const at = (a1, b1) => V(s.x + f.x * a1 + r.x * b1, s.y + f.y * a1 + r.y * b1), wet = p => terrain.water(p.x, p.y) > terrain.NONE + 1 && terrain.water(p.x, p.y) - terrain.height(p.x, p.y) > .25; while (a < 70 && !wet(at(a, b))) a += .5; if (a >= 70) continue; const p = at(a - 1.6, b), w = terrain.water(at(a, b).x, at(a, b).y); let ok = true;
      for (let i = -9; i <= 9 && ok; i += 3) for (let j = -2; j <= 11; j += 2.5) { const q = at(a - 1.6 + j, b + i); if (colliders.floor(q.x, q.y, 1e9, 0) > Math.max(terrain.height(q.x, q.y), w - 9) + .14 || terrain.height(q.x, q.y) > w + 1.5) { ok = false; break; } } if (!ok || Object.values(terrain.fuji?.piers || {}).some(q => Math.hypot(q.x - p.x, q.y - p.y) < 15)) continue;
      p.z = Math.max(w + .80, terrain.height(p.x, p.y) + .12); return p;
    } return null;
  };
  // 从出生点推出每个会场的看台和台船位置；没有这个地方（例如 ?fuji=0）就不列
  const venues = VENUES.map(v => { const s = ctx.spots.find(q => q.id === v.id); if (!s) return null; const f = V(Math.cos(s.yaw), Math.sin(s.yaw)), r = V(f.y, -f.x), c = v.lift ? V(s.x, s.y).addScaledVector(f, v.far) : raft(s, f, r, v.far), w = terrain.water(c.x, c.y), wet = w > terrain.NONE + 1; c.z = wet ? w : Math.max(terrain.height(c.x, c.y), 0) + (v.lift || 0); const size = v.lift ? v.size : v.size * clamp(Math.hypot(c.x - s.x, c.y - s.y) / v.far, .5, 1.05); return { ...v, size, spot: s, f, r, c, wet, deck: wet && v.id !== 'beach' ? berth(s, f, r) : null }; }).filter(Boolean); /* 湖窄的地方台船离得近，花也按比例小一些 */ { const g = terrain.fuji?.ginzan, v = venues.find(q => q.id === 'ginzan'); if (g && v) { const p = g.at(-50.3, -1.2, .12); v.spot = { ...v.spot, x: p.x, y: p.y, z: p.z }; } } /* 银山站在第一座桥上看，正对河谷 */ for (const v of venues) if (v.deck) v.spot = { ...v.spot, x: v.deck.x + v.f.x * 6.7, y: v.deck.y + v.f.y * 6.7, z: v.deck.z + .01 }; if (!venues.length) return null;
  const saved = loadPrefs(); let venue = venues.find(v => v.id === saved.venue) || venues[0];

  // —— 画面 ——
  const data = new Float32Array(ROWS * COLS * 4), tex = new THREE.DataTexture(data, COLS, ROWS, THREE.RGBAFormat, THREE.FloatType); tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true;
  const U = { hbT: { value: tex }, hbNow: { value: 0 }, hbPx: { value: .001 }, hbGain: { value: 1 }, hbWind: { value: new THREE.Vector2() }, hbRight: { value: V(1, 0, 0) }, hbAir: { value: 1 / 5200 }, wbFire: light.wbFire, wbFireCol: light.wbFireCol, wbHazeCol: light.wbHazeCol }, add = { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending };
  const strip = (seg, max) => { const g = new THREE.InstancedBufferGeometry(), P = [], I = []; for (let i = 0; i <= seg; i++) { const a = (i / seg) ** 1.35; P.push(a, -1, 0, a, 1, 0); if (i < seg) { const o = i * 2; I.push(o, o + 1, o + 3, o, o + 3, o + 2); } } g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); const b = new THREE.InstancedBufferAttribute(new Float32Array(max * 2), 2).setUsage(THREE.DynamicDrawUsage); g.setAttribute('iS', b); g.instanceCount = 0; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '花火的星', ...add, uniforms: U, vertexShader: starVS, fragmentShader: starFS })); m.frustumCulled = false; m.renderOrder = 14; group.add(m); return { g, b, max, n: 0 }; };
  const ribs = strip(RIB, MAX_R), dots = strip(2, MAX_S);
  { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = ROWS; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '花火的光晕', ...add, uniforms: U, vertexShader: glowVS, fragmentShader: glowFS })); m.frustumCulled = false; m.renderOrder = 13; group.add(m); }
  const PUFF = 220, sa = new THREE.InstancedBufferAttribute(new Float32Array(PUFF * 4).fill(-1e4), 4), sb = new THREE.InstancedBufferAttribute(new Float32Array(PUFF * 4), 4); let sn = 0;
  { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iA', sa); g.setAttribute('iB', sb); g.instanceCount = PUFF; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '花火的烟', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: U, vertexShader: smokeVS, fragmentShader: smokeFS })); m.frustumCulled = false; m.renderOrder = 12; m.layers.set(ctx.NO_MIRROR); group.add(m); }

  // —— 点火：写一行参数 ——
  const rows = Array.from({ length: ROWS }, () => null), flashes = []; let now = 0, dirty = false, cursor = 0;
  const light1 = l => { // l：一层；c 是中心
    let i = -1; for (let k = 0; k < ROWS; k++) { const j = (cursor + k) % ROWS; if (!rows[j]) { i = j; break; } } if (i < 0) return; cursor = (i + 1) % ROWS; const o = i * COLS * 4, a = l.a, b = l.b || l.a, e = l.e || a, amp = (l.amp || 1.5) * 1.55;
    data.set([l.c.x, l.c.y, l.c.z, l.t, l.r, l.k || 2, l.g || 6, l.life, a[0], a[1], a[2], KIND[l.kind], b[0], b[1], b[2], l.ch ?? 2, l.trail, l.w, l.tw || 0, R() * 50, ...(l.ax || [0, 0, 1]), l.ex || 0, l.n, amp, l.spread || 0, l.delay || 0, e[0], e[1], e[2], l.floor ?? l.halo ?? 1], o); rows[i] = { end: l.t + l.life * 1.16, n: l.n, long: l.trail > .2, t: l.t, load: l.n * amp * (l.trail > .2 ? 1 : .45) / 600, fade: 1.5 / l.life }; dirty = true;
  };
  const list = () => { for (const s of [ribs, dots]) s.n = 0; for (let i = 0; i < ROWS; i++) { const q = rows[i]; if (!q) continue; const s = q.long ? ribs : dots, a = s.b.array; for (let k = 0; k < q.n && s.n < s.max; k++) { a[s.n * 2] = i; a[s.n * 2 + 1] = k; s.n++; } } for (const s of [ribs, dots]) { s.g.instanceCount = s.n; s.b.clearUpdateRanges(); if (s.n) { s.b.addUpdateRange(0, s.n * 2); s.b.needsUpdate = true; } } tex.needsUpdate = true; dirty = false; };
  const smoke = (c, r, k = 5) => { for (let i = 0; i < k; i++) { const j = sn++ % PUFF; sa.setXYZW(j, c.x + (R() - .5) * r * 1.1, c.y + (R() - .5) * r * 1.1, c.z + (R() - .4) * r * .8, now + .25 + R() * .3); sb.setXYZW(j, r * (.45 + R() * .4), 9 + R() * 7, R() * 60, 0); } sa.needsUpdate = sb.needsUpdate = true; };
  const flash = (c, a, power) => flashes.push({ x: c.x, y: c.y, z: c.z, a, p: power, t: now });

  // —— 时间表 ——
  let queue = [], live = false, act = null, over = 0, held = null, lastHour = clock.hour; const later = (t, fn) => { queue.push({ t, fn }); }, sound = (id, c, gain, far = 1600) => { const d = c.distanceTo(hero.pos); later(now + d / 340, () => { const q = V().subVectors(c, hero.pos).setLength(9).add(hero.pos); fx.emit('sound', { id, pos: q, gain: gain * clamp(1.15 - d / far, 0, 1), far: 60 }); }); };
  const from = x => V().copy(venue.c).addScaledVector(venue.r, x * venue.size).setZ(venue.c.z + 1.6);
  const burst = (type, c, r, o) => { SHELL[type](o, r).forEach((l, i) => light1({ ...l, c, t: now, halo: i ? .12 : 1 })); const p = r / 110; flash(c, type === 'kamuro' ? INK.gold : o.a || o.set?.[0] || INK.white, (type === 'kata' ? .6 : 1) * Math.min(2.4, p * p + .25)); smoke(c, r * .6, o.big ? 14 : type === 'botan' ? 2 : 4); sound(r > 86 ? 'boomBig' : 'boom', c, clamp(.35 + p * .55, .3, 1.25)); if (/kamuro|strobe|bees|yanagi/.test(type)) later(now + (type === 'bees' ? .4 : 2.2), () => sound('crackle', c, .55)); };
  const cue = (t0, t, fn) => later(t0 + t, fn);
  const stage = t0 => ({ R, cheer: (t, g) => cue(t0, t, () => clap(g)),
    at(t, type, x, h, r, o) { const z = venue.size, c = from(x + (R() - .5) * 8).add(V(0, 0, h * z * .80)), base = from(x * .55), up = V().subVectors(c, base), rise = 1.2 + h * z / 300, big = r > 80; cue(t0, t - rise, () => { light1({ kind: 'comet', c: base, t: now, r: up.length(), ax: up.toArray(), n: 1, k: 1, g: 0, life: rise, trail: big ? .75 : .42, w: big ? .95 : .60, a: [1, .74, .42], e: EMBER, amp: big ? 1.0 : .62 }); sound('lift', base, big ? .5 : .32); if (big) { sound('rise', base, .22); [.42, .60, .78, .92].forEach((u, i) => later(now + rise * (1 - Math.sqrt(1 - u)), () => light1({ kind: 'ball', c: V().copy(base).addScaledVector(up, u), t: now, r: 9 + i * 1.5, n: 18, k: 3.2, g: 5, life: 1.05, trail: .22, w: .5, a: (o.a || INK.gold), e: EMBER, amp: 1.2 }))); } }); /* 曲导：升上去的路上沿途开几朵小花 */ cue(t0, t, () => burst(type, c, r * z, o)); },
    water(t, x, r, o) { const z = venue.size, c = from(x); cue(t0, t, () => { SHELL.dome(o, r * z).forEach((l, i) => light1({ ...l, c, t: now, halo: i ? .1 : .55 })); flash(V(c.x, c.y, c.z + 22), o.a, .30); smoke(c, r * .4 * z, 2); sound('boom', c, .8); }); },
    tora(t, x, tilt, h, a) { const c = from(x), d = V().copy(venue.r).multiplyScalar(Math.sin(tilt)).add(V(0, 0, Math.cos(tilt))); cue(t0, t, () => { light1({ kind: 'comet', c, t: now, r: h * venue.size, ax: d.toArray(), n: 9, k: 1, g: 0, life: 2.1, trail: 1.15, w: .85, a: mix3(a, INK.white, .25), e: mix3(a, EMBER, .25), amp: 1.25 }); flash(V(c.x, c.y, c.z + 30), a, .16); sound('lift', c, .28); }); },
    niagara(t, dur) { cue(t0, t, () => { const z = venue.size, w = 300 * z, c = V().copy(venue.c).setZ(venue.c.z + 40 * z); for (let k = 0; k < 2; k++) light1({ kind: 'niagara', c, t: now + k * .2, r: 40 * z, ax: V().copy(venue.r).multiplyScalar(w).toArray(), n: 1500, k: 1, g: 0, life: dur + 3, trail: .20, w: .34, a: [1, .93, .78], e: [1, .70, .36], amp: 1.05, delay: dur, floor: venue.wet ? venue.c.z : -1e4 }); for (let i = 0; i < dur * 2; i++) later(now + 1 + i * .5, () => { flash(V().copy(venue.c).addScaledVector(venue.r, (R() - .5) * w * .7).add(V(0, 0, 22)), [1, .88, .66], .42); if (i % 2 === 0) sound('sizzle', V().copy(venue.c), .5); if (i % 3 === 0) smoke(V().copy(venue.c).addScaledVector(venue.r, (R() - .5) * w), 26, 1); }); }); },
  });
  const clap = g => fx.emit('sound', { id: 'cheer', pos: hero.pos, gain: g });
  const watching = () => light.wbNight.value > .25 && Math.hypot(hero.pos.x - venue.spot.x, hero.pos.y - venue.spot.y) < 1500; // 人在别处、天已经亮了，就不报幕
  let began = 0; const begin = (first = 0) => { began = now; queue = []; let t = now + 1.4; PROGRAM.slice(first).forEach((p, i) => { const at0 = t; later(at0 - .8, () => { act = p.name; fx.emit('hanabi', { act: p.name }); if (watching()) ctx.say(p.say, 5); }); p.run(stage(at0 + (i ? .4 : 0))); t += p.len; if (i) later(at0 - 1.6, () => clap(.45)); }); over = t + 9; live = true; group.visible = true; };

  // —— 开始、结束、换会场 ——
  const props = await grounds(ctx, () => venue, { V, R }).catch(e => { console.warn('花火大会的摊位没有摆出来：', e); return null; }); props?.move(venue);
  const dark = () => { if (held) return; held = { hold: clock.hold }; ctx.settle('night', 0); clock.hour = 20.35; clock.hold = true; }; // 天要黑透，又留着一点蓝，山的轮廓才看得见
  const face = () => { view.view.yaw = venue.spot.yaw; view.view.pitch = venue.id === 'ginzan' ? .24 : .25; view.view.idle = 0; body.state.yaw = venue.spot.yaw; };
  const api = {
    venues, group, get venue() { return venue; }, get on() { return live; }, get act() { return act; }, get now() { return now; }, PROGRAM, props, U,
    choose(id) { const v = venues.find(q => q.id === id); if (!v || v === venue) return; const was = live; if (was) api.stop(true); venue = v; props?.move(v); },
    // 去会场，天黑下来，开演
    go(first = 0) { ctx.veil(() => { ctx.putHero(venue.spot); dark(); face(); api.start(first); }); fx.emit('visit', { to: venue.spot }); },
    start(first = 0) { if (ctx.weather.rain > .05 || ctx.weather.gale > .7) ctx.weather.set('clear', true); /* 雨里、大风里放不了，放的时候总是好天 */ U.hbRight.value.copy(venue.r); begin(first); fx.emit('hanabi', { on: true }); },
    stop(quiet = false) { queue = []; live = false; act = null; over = 0; if (!quiet && watching()) ctx.say('烟散了，湖面又静下来。', 5); if (held) { clock.hold = held.hold; held = null; } fx.emit('hanabi', { on: false }); },
    toggle() { live ? api.stop() : api.go(); },
    fire(type = 'yae', o = { a: INK.gold, b: INK.red, c: INK.aqua }, x = 0, h = 270, r = 128) { group.visible = true; over = Math.max(over, now + 14); stage(now).at(2.4, type, x, h, r, o); }, // 控制台单独试一发
    skip(s) { for (let i = 0; i < s * 30; i++) api.update(1 / 30); return now; }, // 快进
    people: () => props?.people() || [],
    nightly: saved.nightly, // 每晚自动放：天黑以后，人离会场不远就自己开始
    update(dt) {
      const h = clock.hour; if (live && light.wbNight.value < .1 && now - began > 45) api.stop(true); /* 天亮了就收场 */ if (api.nightly && !live && ctx.weather.rain < .05 && ctx.weather.gale < .7 && lastHour < 20.5 && h >= 20.5 && h < 21 && !clock.hold && !ctx.parts.story?.busy && Math.hypot(hero.pos.x - venue.spot.x, hero.pos.y - venue.spot.y) < 3200) { api.start(); if (Math.hypot(hero.pos.x - venue.spot.x, hero.pos.y - venue.spot.y) > 300) ctx.say(`${venue.name}那边的花火大会开始了。按 G 直接过去。`, 7); } lastHour = h;
      if (!group.visible && !live) { props?.update(dt, false); return; } now += dt; U.hbNow.value = now; const w = ctx.wind; U.hbWind.value.set(1, 0); if (w.dir?.value) U.hbWind.value.copy(w.dir.value); U.hbWind.value.multiplyScalar(1.3);
      U.hbPx.value = 2 * Math.tan(camera.fov * Math.PI / 360) / 860; /* 最细也有八百六十分之一屏高：窗口多大、像素多密，看上去都一样粗 */ queue.sort((a, b) => a.t - b.t); while (queue.length && queue[0].t <= now) queue.shift().fn();
      for (let i = 0; i < ROWS; i++) if (rows[i] && rows[i].end < now) { rows[i] = null; data[i * COLS * 4 + 24] = 0; dirty = true; } if (dirty) list();
      // 自动曝光：同时亮着的越多，每颗收得越暗，满天锦冠也还看得清一丝一丝的金线
      let load = 0; for (const q of rows) if (q && q.t <= now) load += q.load * Math.exp(-(now - q.t) * q.fade); const want = Math.min(1, (2.9 / Math.max(load, 1e-3)) ** .56); U.hbGain.value += (want - U.hbGain.value) * (1 - Math.exp(-dt * (want < U.hbGain.value ? 14 : 2.2)));
      // 火光：把正在亮的几朵合成一盏大灯
      let s = 0, x = 0, y = 0, z = 0; const c = [0, 0, 0]; for (let i = flashes.length - 1; i >= 0; i--) { const q = flashes[i], t = now - q.t; if (t > 6) { flashes.splice(i, 1); continue; } const k = q.p * (Math.exp(-t * 4.2) + .30 * Math.exp(-t * .85)); s += k; x += q.x * k; y += q.y * k; z += q.z * k; for (let j = 0; j < 3; j++) c[j] += q.a[j] * k; }
      const F = light.wbFire.value, C = light.wbFireCol.value; if (s > .004) { F.set(x / s, y / s, z / s, Math.min(s, 2.6)); C.set(c[0] / s, c[1] / s, c[2] / s); } else F.w = 0; light.wbShow.value = live || s > .004 ? 1 : 0;
      props?.update(dt, live); if (live && now > over) api.stop(); if (!live && !rows.some(Boolean) && now > over + 16 && !queue.length) { group.visible = false; F.w = 0; light.wbShow.value = 0; }
    },
  };
  fx.on('visit', e => { if (live && e.to !== venue.spot) api.stop(true); });
  return api;
}

// —— 会场的布置：岸边一排摊位、灯笼串、红毯、太鼓櫓，湖上三条台船，还有来看花火的人 ——
async function grounds(ctx, venueNow, { V, R }) {
  const { scene, terrain, colliders, interact, fx, hero } = ctx, [pack, saj] = await Promise.all([loadPack('matsuri'), loadPack('sajiki')]), O = { ...pack.objects, ...saj.objects }, cols = [...pack.cols, ...saj.cols], marks = [...pack.marks, ...saj.marks], group = new THREE.Group(); group.name = '花火会场'; scene.add(group);
  const path = []; let crowd = [], solids = [], lamps = [], items = [], rocking = [], tris = [], snow = [], at = null;
  const clear = () => { for (const g of [...group.children]) { group.remove(g); } colliders.remove(solids, tris); for (const l of lamps) ctx.dropLamp(l); for (const i of items) interact.remove(i); crowd = []; solids = []; lamps = []; items = []; rocking = []; tris = []; snow = []; };
  const wet = (x, y) => terrain.water(x, y) > terrain.NONE + 1;
  const SAY = { s: ['「刚做好的，趁热！」', '「今晚没有风，烟散得慢一点，花看得更清楚。」', '「一年就这一晚，慢慢逛。」'] }, TALK = ['「你看你看，又上去一发！」', '「先看见光，过一会儿才听见响，我小时候总以为是两回事。」', '「最后那个金色的，会一直垂到水面上。」', '「占了一下午的位子，值了。」', '「声音打在胸口上，咚的一下。」', '「たーまやー！」'];
  const move = v => {
    clear(); at = v; const { f, r } = v, s = v.deck || v.spot, P = (a, b) => V(s.x + f.x * a + r.x * b, s.y + f.y * a + r.y * b), face = Math.atan2(f.y, f.x) + Math.PI / 2; // 物体的 −Y 朝着花火
    const put = (name, p, yaw, dz = 0) => { const o = O[name]; if (!o) return null; const g = build(o); g.position.copy(p); g.position.z = p.z + dz; g.rotation.z = yaw; g.traverse(m => m.layers.set(ctx.NO_MIRROR)); group.add(g); const tag = { YATAI: 'y' + name.slice(-1), LANTERNS: 'lan', MAT: 'mat', YAGURA: 'yag', SAJIKI: 'saj' }[name.replace(/_\d$/, '')], M = new THREE.Matrix4().makeRotationZ(yaw).setPosition(g.position); if (!tag) return g;
      for (const c of cols) if (c.name.startsWith(`COL_${tag}_`)) solids.push(colliders.addBox({ c: V(...c.c).applyMatrix4(M).toArray(), h: c.h, yaw: c.yaw + yaw }));
      for (const w of saj.walks) if (tag === 'saj') { const t = [], p1 = V(); for (let k = 0; k < w.tri.length; k += 3) { p1.set(w.tri[k], w.tri[k + 1], w.tri[k + 2]).applyMatrix4(M); t.push(p1.x, p1.y, p1.z); } tris.push(...colliders.addWalk({ tri: t })); }
      if (O['SNOW_' + name.toLowerCase()]) { const q = build(O['SNOW_' + name.toLowerCase()]); q.position.copy(g.position); q.rotation.z = yaw; group.add(q); snow.push(q); }
      for (const m of marks) if (m.props?.b === tag) { const q = V(...m.p).applyMatrix4(M), w = m.yaw + yaw; if (m.kind === 'lantern') lamps.push(ctx.addLamp({ pos: q, reach: +m.props.reach || 6 })); else if (m.kind === 'keeper') crowd.push({ kind: ['CookM', 'GrandmaF', 'FarmerM', 'Mother', 'GrandpaM'][+name.slice(-1) % 5], clip: 'work', x: q.x, y: q.y, z: colliders.floor(q.x, q.y, q.z + .5, .4), yaw: w + Math.PI / 2, say: SAY.s }); else if (m.kind === 'seat') items.push(interact.add({ label: '坐下看花火', pos: q, radius: 1.2, when: () => hero.state === 'ground', action: h => h.sit(q.clone().sub(V(0, 0, .42)), Math.atan2(f.y, f.x)) })); else if (m.kind === 'shop') { const w1 = ['刨冰', '炒面', '章鱼烧', '捞金鱼', '苹果糖'][+name.slice(-1)]; items.push(interact.add({ label: w1 === '捞金鱼' ? '捞金鱼' : `买一份${w1}`, pos: q, radius: 1.5, when: () => hero.state === 'ground', action: h => { h.act?.('touch', 1.6, q.clone().setZ(q.z + .95)); fx.emit('sound', { id: 'rustle', pos: q }); ctx.say({ 刨冰: '草莓味的刨冰，吃得太急，太阳穴一阵发麻。', 炒面: '铁板上滋啦滋啦，酱香飘出去老远。', 章鱼烧: '外面脆，里面烫，呼——呼——。', 捞金鱼: '纸网破了。老板还是笑着送了她一条红的。', 苹果糖: '糖壳咔嚓一声，里头的苹果又酸又脆。' }[w1], 5); } })); } else if (m.kind === 'drum') items.push(interact.add({ label: '敲一下太鼓', pos: q, radius: 2.6, when: () => hero.state === 'ground', action: h => { h.act?.('push', .8, q); fx.emit('sound', { id: 'boom', pos: q, gain: .6, far: 80 }); } })); }
      return g; };
    // 台船
    if (v.wet) for (const x of [-120, 0, 120]) { const p = V().copy(v.c).addScaledVector(r, x * v.size); if (!wet(p.x, p.y)) continue; const g = put('BARGE', p, Math.atan2(r.y, r.x)); if (g) { g.traverse(m => m.layers.set(0)); rocking.push({ g, z: p.z, ph: x, yaw: g.rotation.z }); } }
    if (v.id === 'ginzan') { // 镇上本来就热闹，只请几位抬头看的人
      for (let i = 0; i < 6; i++) { const p = terrain.fuji.ginzan.at(-45 + i * 2.3, (i % 2 ? 1 : -1) * (4.7 + (i % 3) * .45), .1); p.z = colliders.floor(p.x, p.y, terrain.fuji.ginzan ? terrain.fuji.ginzan.z + 1 : 1e9, .5); crowd.push({ kind: ['KimonoF', 'TouristM', 'Kid', 'Mother', 'TouristF', 'GrandpaM'][i], clip: i % 3 === 1 ? 'photo' : 'idle', x: p.x, y: p.y, z: p.z, yaw: Math.atan2(f.y, f.x), say: [TALK[i % TALK.length]] }); } return; }
    if (v.deck) { put('SAJIKI', V(v.deck.x, v.deck.y, v.deck.z), face); const seats = items.filter(i => i.label === '坐下看花火'), who = ['KimonoF', 'TouristF', 'GrandpaM', 'Mother', 'KimonoF', 'GrandmaF', 'StudentF', 'OfficeM']; seats.forEach((i, k) => { if (k % 5 > 2) return; crowd.push({ kind: who[k % who.length], clip: 'kneel', x: i.pos.x, y: i.pos.y, z: i.pos.z, yaw: Math.atan2(f.y, f.x) + (R() - .5) * .3, say: [TALK[k % TALK.length]] }); items.splice(items.indexOf(i), 1); interact.remove(i); }); for (const [a, b, kind, clip] of [[7.5, -1.9, 'Kid', 'wave'], [7.4, -2.7, 'Mother', 'idle'], [7.5, 2.4, 'TouristM', 'photo'], [1.4, 3.2, 'KimonoF', 'talk'], [1.4, 4.1, 'KimonoF', 'talk']]) { const p = P(a, b); crowd.push({ kind, clip: clip === 'wave' ? 'idle' : clip, x: p.x, y: p.y, z: v.deck.z, yaw: clip === 'talk' ? Math.atan2(r.y, r.x) + (b > 3.6 ? Math.PI : 0) : Math.atan2(f.y, f.x), say: [TALK[Math.floor(R() * TALK.length)]] }); } }
    // 岸上：沿着横向找干的、平的地方摆
    const flat = (a, b, w = 1.6) => { const p = P(a, b), h = terrain.height(p.x, p.y); if (wet(p.x, p.y)) return null; let lo = h, hi = h; for (const [dx, dy] of [[w, 0], [-w, 0], [0, w], [0, -w]]) { const q = terrain.height(p.x + dx, p.y + dy); if (wet(p.x + dx, p.y + dy)) return null; lo = Math.min(lo, q); hi = Math.max(hi, q); } if (hi - lo > .8 || colliders.floor(p.x, p.y, 1e9, 0) > h + .12) return null; p.z = lo; return p; };
    let k = 0; for (let i = 0; i < 12 && k < 8; i++) { const b = (i % 2 ? 1 : -1) * (5.4 + (i >> 1) * 4.0), p = flat(-13.5, b, 1.5) || flat(-17, b, 1.5); if (p) put('YATAI_' + (k++ % 5), p, face); }
    for (let i = -3; i < 3; i++) { const p = flat(-8.6, i * 8, .4); if (p) { put('LANTERNS', p, Math.atan2(r.y, r.x)); solids.push(colliders.addCyl({ x: p.x, y: p.y, z0: p.z - .5, z1: p.z + 3.9, r: .09 })); /* 灯笼串的柱子 */ } }
    path.length = 0; path.push([P(-10.5, 0).x, P(-10.5, 0).y, 17, 40, Math.atan2(f.y, f.x), 0, 0, 0, 1, 0]); // 摊位前的空地铺碎石，不长草
    { const p = flat(-15, 30, 2.4) || flat(-15, -30, 2.4) || flat(-24, 0, 2.4); if (p) put('YAGURA', p, face); }
    if (!v.deck) for (const [a, b] of [[-1.5, -7.5], [-1.2, 7.6], [-4.4, -12.5], [-4.6, 12.2]]) { const p = flat(a, b, 1.6); if (p) { put('MAT', p, face, .10); if (R() < .9) for (const e of [-1.05, 0]) { const q = P(a - .4, b + e); crowd.push({ kind: ['KimonoF', 'TouristF', 'Mother', 'GrandmaF'][Math.floor(R() * 4)], clip: 'kneel', x: q.x, y: q.y, z: p.z + .21, yaw: Math.atan2(f.y, f.x), say: [TALK[Math.floor(R() * TALK.length)]] }); } } }
    for (let i = 0; i < 24; i++) { const a = (v.deck ? -4 : -1.5) - R() * 5.5, b = (R() - .5) * 38; if (Math.abs(b) < 2.6) continue; const p = flat(a, b, .5); if (!p || crowd.some(c => Math.hypot(c.x - p.x, c.y - p.y) < 1.1)) continue; p.z = colliders.floor(p.x, p.y, p.z + .5, .4); crowd.push({ kind: ['KimonoF', 'TouristM', 'Kid', 'KimonoF', 'StudentF', 'Mother', 'TouristF', 'GrandpaM', 'OfficeM', 'StudentM'][i % 10], clip: ['idle', 'photo', 'idle', 'talk', 'idlePhone'][i % 5], x: p.x, y: p.y, z: p.z, yaw: Math.atan2(f.y, f.x) + (R() - .5) * .4, say: [TALK[i % TALK.length]] }); }
  };
  return { group, move, path, people: () => at && Math.hypot(hero.pos.x - at.spot.x, hero.pos.y - at.spot.y) < 260 ? crowd : [], get crowd() { return crowd; }, get solids() { return solids; },
    update(dt) { if (!at) return; const e = ctx.camera.position, d = Math.hypot(e.x - at.spot.x, e.y - at.spot.y); group.visible = d < 1500; if (d < 1500) { for (const q of snow) q.visible = light.wbSnow.value.x > .12; const t = ctx.wind.time.value; for (const b of rocking) { b.g.position.z = b.z + Math.sin(t * .8 + b.ph) * .06; b.g.rotation.set(Math.sin(t * .6 + b.ph) * .012, 0, b.yaw); } } } };
}
