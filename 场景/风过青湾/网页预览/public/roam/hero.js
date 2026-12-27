import * as THREE from 'three';
import { loadPack, buildSkinned } from './pack.js';
import { paintMaterial, outlineMaterial } from './paint.js';
import { bather, batherDir } from './water.js';

// 主角的表现层：给我位置、速度和状态，我负责让她走、跑、跳、飞、游、坐。不处理按键和碰撞。
// 坐标：组内坐标与 Blender 一致（正面 -Y，她的左手边 +X，Z 朝上）；group.rotation.z = yaw + 90°。
// 做法：每种状态各写一套“通道”（关节角度，见 CH），按权重混合成一套，再求骨骼旋转；
//       双脚另走一条路：踩地时把落点锁在世界坐标里，用两段式反解求腿，所以脚不打滑、能踩斜坡。
//       裙摆、围巾、头发是质点弹簧，跟着身体、重力和共用风场走。
const { clamp, lerp } = THREE.MathUtils, PI = Math.PI, TAU = PI * 2;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
const sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const AX = V(1, 0, 0), AY = V(0, 1, 0), AZ = V(0, 0, 1);

// ---------------------------------------------------------------- 脸与衣服的上色
// 主角不接收自己的投影：把取影点朝太阳推出去，脸上、裙上只留一条干净的明暗交界；树荫、屋檐的影子照常落在她身上。
// 三档明暗用的是全场同一组光（wbLight / wbMid / wbShade），只是交界收得更利落，像赛璐珞；暗部提亮、染暖，站在树荫里也看得清是谁。
const TONE = (r, g, b, rim = .20, edge = .05) => `
  { float vis = wbVis(P + wbSunDir * .9, N), nl = dot(N, wbSunDir), off = (brk - .5) * .24, raw = (.354 + 1.2136 * max(nl, 0.0) * vis + .05 * N.z) * (1.0 - occ * .42) + off;
    float s1 = smoothstep(.66 - ${edge}, .66 + ${edge}, raw), s2 = smoothstep(1.17 - ${edge}, 1.17 + ${edge}, raw + wear * .15); vec3 E = normalize(cameraPosition - P);
    vec3 dark = base * mix(wbShade, wbBounce, smoothstep(.05, -.65, N.z) * .7) * vec3(${r}, ${g}, ${b});
    c = mix(mix(dark, base * wbMid * 1.07, s1), base * wbLight, s2); c = mix(c, c * vec3(.60, .54, .58), occ * .62);
    c += base * wbLight * smoothstep(.66, .80, 1.0 - max(dot(N, E), 0.0)) * smoothstep(-.30, .30, nl) * (1.0 - occ) * vis * ${rim.toFixed(2)}; }`;
// 五官全部在脸部坐标（米，u 向她的左、v 向上，原点为头心）里用曲线画出来：任何距离都清楚，眨眼、眼神、口型都是参数。
const FACE = `
  if (abs(uv.x) < 1.0) {
    vec2 f = uv; float sd = f.x < 0.0 ? -1.0 : 1.0, aa = max(length(fwidth(f)), 1e-5), op = sd > 0.0 ? hOpen.x : hOpen.y; vec3 lash = vec3(.034, .010, .008), tone = base;
    // 腮红：一团淡色加三笔斜线
    vec2 k = (vec2(abs(f.x), f.y) - vec2(.0580, -.0440)) / vec2(.0205, .0098); float bl = 1.0 - smoothstep(.10, 1.0, length(k));
    tone = mix(tone, tone * vec3(1.02, .66, .60), bl * hBlush);
    for (int i = 0; i < 3; i++) { vec2 q = vec2(abs(f.x), f.y) - vec2(.0515 + float(i) * .0066, -.0425); q.x -= q.y * .45; tone = mix(tone, tone * vec3(.92, .50, .44), (1.0 - smoothstep(.0005, .0005 + aa, abs(q.x))) * (1.0 - smoothstep(.0030, .0030 + aa, abs(q.y))) * .45 * hBlush); }
    // 眼睛：横长的杏眼，上睫毛压住一点虹膜，外眼角略垂。虹膜从上到下由深褐到琥珀再到亮金
    vec2 S = vec2(.0272, .0150), e = (vec2(abs(f.x) - .0450, f.y + .0150)) / S; float ae = aa / S.y;
    float cu = mix(-.42 + .42 * e.x * e.x, .30 - .85 * e.x * e.x, hJoy), up = mix(cu, .94 - .66 * e.x * e.x - .16 * e.x, op), lo = mix(cu, -.96 + .66 * e.x * e.x - .06 * e.x, sqrt(op));
    float in_ = smoothstep(-ae, ae, up - e.y) * smoothstep(-ae, ae, e.y - lo) * (1.0 - smoothstep(1.02, 1.02 + ae, abs(e.x))) * smoothstep(.05, .16, op);
    vec2 g = vec2(e.x * sd, e.y - .02) - hGaze; float ir = length(g / vec2(.565, 1.05)), an = atan(g.y, g.x * 1.2);
    vec3 white = vec3(.95, .92, .88) * mix(vec3(.66, .60, .70), vec3(1.0), smoothstep(.02, .50, up - e.y));
    vec3 iris = mix(vec3(.90, .52, .095), mix(vec3(.62, .205, .016), vec3(.105, .024, .010), smoothstep(-.05, .72, g.y)), smoothstep(-.82, -.12, g.y));
    iris = mix(iris, vec3(1.0, .72, .26), smoothstep(.55, 1.0, sin(an * 13.0 + 2.0 * sin(an * 5.0))) * smoothstep(.40, .62, ir) * smoothstep(.96, .74, ir) * smoothstep(.35, -.35, g.y) * .55 * smoothstep(.10, .03, ae));
    iris = mix(iris, vec3(1.0, .80, .36), (1.0 - smoothstep(.0, .34, length((g - vec2(.0, -.60)) / vec2(1.3, .8)))) * .55);
    iris = mix(iris, vec3(.022, .006, .006), 1.0 - smoothstep(.36, .36 + ae * 1.5, length((g - vec2(.0, .03)) / vec2(.565, .98)))); iris = mix(iris, vec3(.060, .013, .008), smoothstep(.84, .95, ir));
    vec3 eye = mix(iris, white, smoothstep(1.0, 1.0 + ae * 1.4, ir));
    tone = mix(tone, eye, in_);
    hSpark = in_ * max(1.0 - smoothstep(1.0 - ae * 3.0, 1.0 + ae * 3.0, length((g - vec2(.145, .36)) / vec2(.140, .255))), .85 * (1.0 - smoothstep(1.0 - ae * 5.0, 1.0 + ae * 5.0, length((g - vec2(-.225, -.48)) / vec2(.074, .130)))));
    float w = .235 * smoothstep(-1.15, -.10, e.x) * smoothstep(1.32, .50, e.x) * mix(.7, 1.0, op) + .012, tipk = smoothstep(1.24, 1.14, e.x) * smoothstep(-1.12, -1.0, e.x);
    float lw = 1.0 - smoothstep(w, w + ae * 1.6, abs(e.y - max(up, mix(cu, .12, op)) - w * .50));
    tone = mix(tone, mix(vec3(.30, .075, .035), lash, smoothstep(-1.0, -.55, e.x)), lw * tipk);
    tone = mix(tone, vec3(.30, .090, .050), (1.0 - smoothstep(.030, .030 + ae * 1.6, abs(e.y - lo))) * smoothstep(-.55, .25, e.x) * smoothstep(1.02, .80, e.x) * .75 * op);
    tone = mix(tone, vec3(.46, .17, .10), (1.0 - smoothstep(.026, .026 + ae * 1.6, abs(e.y - (1.62 - .60 * e.x * e.x - .12 * e.x) + (1.0 - op) * .85))) * smoothstep(-.85, -.45, e.x) * smoothstep(1.02, .60, e.x) * .60);
    // 眉、鼻、嘴：眉细长、内侧略粗；鼻只点一笔；嘴是一道收着的笑，嘴角加重
    vec2 b = vec2(abs(f.x) - .0450, f.y - .0222 - hBrow.x * .0065); b.y -= b.x * (hBrow.y * .34 - .06) - b.x * b.x * 5.5; float bw = .00210 * smoothstep(.0350, .0080, abs(b.x + .0070)) * smoothstep(-.0265, -.0160, b.x);
    tone = mix(tone, mix(vec3(.36, .165, .075), vec3(.225, .085, .040), smoothstep(.0010, -.0012, b.y)), (1.0 - smoothstep(bw, bw + aa, abs(b.y))) * smoothstep(.0285, .0262, abs(b.x)));
    vec2 n = f - vec2(.0008, -.0500); float nw = .00080 * smoothstep(.0046, .0012, abs(n.x)); tone = mix(tone, tone * vec3(.98, .72, .64), (1.0 - smoothstep(.2, 1.0, length((n - vec2(.0, .0012)) / vec2(.0075, .0040)))) * .55); tone = mix(tone, vec3(.52, .20, .13), (1.0 - smoothstep(nw, nw + aa, abs(n.y + n.x * n.x * 50.0))) * step(abs(n.x), .0046) * .75);
    vec2 m = f - vec2(.0, -.0795); float mw = mix(.0190, .0168, hMouth.y), x = m.x / mw, mu = hMouth.x * .0048 * (x * x - .55), ml = mu - hMouth.y * .0118 * (1.0 - x * x), mt = .00088 * smoothstep(1.06, .85, abs(x)) + .00050 * smoothstep(.70, .96, abs(x)) * smoothstep(1.06, 1.0, abs(x));
    float mi = smoothstep(-aa, aa, mu - m.y) * smoothstep(-aa, aa, m.y - ml) * step(abs(x), 1.0) * step(.04, hMouth.y);
    tone = mix(tone, mix(vec3(.30, .045, .035), vec3(.74, .20, .15), smoothstep(.0008, -.0008, length(m - vec2(0.0, ml * 1.05 - .0045 * hMouth.y)) - .0062 * hMouth.y)), mi);
    tone = mix(tone, vec3(.34, .080, .055), max((1.0 - smoothstep(mt, mt + aa, abs(m.y - mu))), (1.0 - smoothstep(mt, mt + aa, abs(m.y - ml))) * step(.04, hMouth.y)) * step(abs(x), 1.06));
    base = tone;
  }`;
// 头相对原始尺寸收小的比例，和 m4_hero.py 的 HEAD 一致；收缩的中心在颌下 (0, .010, 1.178)
const HEAD = [.855, .915, .900];
// 头发的高光：一圈锯齿状的亮带，按静止时的位置画在头顶偏下，背光时没有
const SHINE = `
  { vec3 q = (wbO - vec3(0.0, .010, 1.178)) / vec3(${HEAD}) - vec3(0.0, .002, .122); float az = atan(q.x, -q.y), n1 = wbSnN(vec2(az * 13.0, 3.0)), n2 = wbSnN(vec2(az * 38.0, 9.0)), h = q.z - .084 - .010 * sin(az * 2.0 + .6) - .006 * n1, w = .003 + .026 * n1 * n1 + .010 * n2;
    float band = (1.0 - smoothstep(w * .55, w, abs(h))) * step(.0, dot(wbON, q)) * smoothstep(.34, .62, wbSnN(vec2(az * 3.1, 17.0))); c = mix(c, vec3(1.0, .985, .92) * max(wbMid, wbLight), band * .60 * (1.0 - occ) * smoothstep(.0, .35, dot(N, wbSunDir) + .15) * mix(.35, 1.0, wbVis(P + wbSunDir * .9, N))); }`;
const LOOKS = { // 眼睑张开、笑眼、嘴角、张口、眉高、眉梢斜度、腮红
  calm: [.96, 0, .72, 0, 0, 0, .55], smile: [1, 0, 1, 0, .15, .05, .65], happy: [1, 0, 1, .75, .35, .1, .8], joy: [.02, 1, 1, .9, .5, .1, .95], soft: [.62, 0, .8, 0, .1, .1, .75], closed: [.02, .15, .5, 0, .1, 0, .6],
  focus: [.80, 0, .1, 0, -.35, -.25, .5], effort: [.55, 0, -.25, .25, -.6, -.45, .7], surprise: [1.12, 0, .1, .8, 1, .25, .5], awe: [1.08, 0, .55, .35, .8, .2, .65],
};
// 帆布的抖动：后缘按 sway 权重起伏，飞得越快抖得越急；描边材质用同一段，线和面不会错开
const RIPPLE = 'transformed.y += (sin(position.x * 8.0 - hTime * hFlut.y + position.z * 6.0) * .6 + sin(position.x * 17.0 + hTime * hFlut.y * 1.7) * .4) * aAux.z * hFlut.x;';

// 裙子里的腿：深度往后让几厘米（sway 里存的分米数），贴着裙面时由裙子遮住，不会零星冒出来
const YIELD = 'if (aAux.z > .002) { vec4 q = mvPosition; q.xyz += normalize(q.xyz) * aAux.z * .1; q = projectionMatrix * q; gl_Position.z = q.z / q.w * gl_Position.w; }';
// 收起的布束：按 sway 里存的离轴距离（分米）往主杆里瘪
const ROLL = 'transformed -= normal * aAux.z * .1 * (1.0 - hRoll);';

// ---------------------------------------------------------------- 姿势通道
// 角度全是弧度，正方向：th/as 腿、臂向前摆；to/ao 向外张；kn/el 弯曲；an 脚尖上勾；cl 耸肩；*rx 前倾、*ry 向她的左侧倾、*rz 向左转。
const BODY = ['tilt', 'roll', 'pvz', 'hx', 'hy', 'hz', 'hrx', 'hry', 'hrz', 'srx', 'sry', 'srz', 'crx', 'cry', 'crz', 'nrx', 'nry', 'nrz', 'erx', 'ery', 'erz'];
const LIMB = ['cl', 'cf', 'as', 'ao', 'at', 'el', 'ft', 'wf', 'ws', 'fc', 'th', 'to', 'tw', 'kn', 'an', 'tb', 'hl', 'sp'];
const WING = ['fold', 'f1', 'f2', 'f3', 's1', 's2', 's3', 'wt', 'lag'];
const CH = [...BODY, ...LIMB.map(k => k + 'L'), ...LIMB.map(k => k + 'R'), ...WING], I = Object.fromEntries(CH.map((k, i) => [k, i])), NC = CH.length;
const UPPER = new Float32Array(NC); for (const k of CH) if (!['tilt', 'roll', 'pvz', 'hx', 'hy', 'hz', 'hrx', 'hry', 'hrz', ...WING].includes(k) && !/^(th|to|tw|kn|an|tb|hl|sp)/.test(k)) UPPER[I[k]] = 1;
// 姿势表：不带 L/R 的肢体通道左右都用
const REST = { pvz: .84, fold: 1, ao: .29, as: .02, el: .30, fc: .35, wf: .08, at: .12, kn: .05, ft: .1 };
const pose = (o, base = REST) => { const p = new Float32Array(NC); for (const src of [base, o]) if (src instanceof Float32Array) p.set(src); else for (const [k, v] of Object.entries(src)) { if (k in I) p[I[k]] = v; else if (k + 'L' in I) p[I[k + 'L']] = p[I[k + 'R']] = v; else throw new Error('没有这个动作通道：' + k); } return p; };
const mixIn = (p, q, w, mask) => { if (w <= 0) return; if (mask) for (let i = 0; i < NC; i++) p[i] += (q[i] - p[i]) * w * mask[i]; else for (let i = 0; i < NC; i++) p[i] += (q[i] - p[i]) * w; };
// 周期关键姿势：k 是一圈里等距的关键值，过点的平滑曲线
const cyc = (k, p) => { const n = k.length, x = (p - Math.floor(p)) * n, i = Math.floor(x) % n, f = x - Math.floor(x), a = k[(i + n - 1) % n], b = k[i], c = k[(i + 1) % n], d = k[(i + 2) % n]; return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a))); };
// 过点曲线（不等距）：关键动作的时间轴
const key = (T, K, t) => { const n = T.length; if (t <= T[0]) return K[0]; if (t >= T[n - 1]) return K[n - 1]; let i = 0; while (t > T[i + 1]) i++; const h = T[i + 1] - T[i], u = (t - T[i]) / h, s = j => j <= 0 || j >= n - 1 ? 0 : (K[j + 1] - K[j - 1]) / (T[j + 1] - T[j - 1]), a = s(i) * h, b = s(i + 1) * h, d = K[i + 1] - K[i]; return K[i] + u * (a + u * (3 * d - 2 * a - b + u * (a + b - 2 * d))); };

// 步态关键姿势。八格一圈，从左脚触地开始：触地、下沉、经过、蹬起，右脚再来一遍；手臂写左臂，右臂差半圈。
const WALK = { hz: [-.008, -.024, -.002, .014], lean: .045, hip: .13, chest: .13, drop: .055, side: .016, as: [-.46, -.40, -.12, .22, .46, .40, .10, -.26], el: [.24, .20, .28, .42, .56, .52, .40, .30], at: [-.05, -.05, 0, .10, .18, .16, .06, -.02], ao: .25, wf: [.05, .12, .2, .1, -.1, -.12, -.05, 0] };
const JOG = { hz: [-.012, -.048, .000, .036], lean: .17, hip: .18, chest: .22, drop: .045, side: .008, as: [-.72, -.78, -.36, .22, .66, .62, .20, -.36], el: [1.18, 1.20, 1.35, 1.58, 1.78, 1.74, 1.52, 1.30], at: [.0, .0, .10, .20, .30, .28, .18, .06], ao: .20, wf: [0, .1, .2, .1, -.1, -.1, 0, 0] };
const DASH = { hz: [-.014, -.056, .002, .046], lean: .33, hip: .23, chest: .30, drop: .05, side: .004, as: [-1.02, -1.10, -.55, .28, .95, .92, .32, -.50], el: [1.05, 1.15, 1.42, 1.72, 1.98, 1.95, 1.66, 1.28], at: [-.05, -.05, .08, .20, .30, .28, .16, .02], ao: .22, wf: [0, .1, .2, .1, -.1, -.1, 0, 0] };
const SPEEDS = [0, .6, 1.0, 1.7, 2.5, 3.5, 5, 6.2, 9], CADENCE = [1.7, 2.0, 2.4, 2.98, 3.08, 3.18, 3.5, 3.9, 4.6], DUTY = [.66, .64, .60, .545, .44, .34, .26, .225, .19]; // 每秒步数、一圈里脚踩地的比例
const tab = (T, K, x) => { let i = 0; while (i < T.length - 2 && x > T[i + 1]) i++; return lerp(K[i], K[i + 1], clamp((x - T[i]) / (T[i + 1] - T[i]), 0, 1)); };

const P0 = {
  idle: pose({}),
  // 起跳与下落
  crouch: pose({ hz: -.15, hrx: .30, srx: .18, crx: .14, erx: -.34, as: -.75, ao: .3, el: .5, th: 1.05, kn: 1.75, an: .55 }),
  rise: pose({ hrx: -.05, srx: -.06, crx: -.08, erx: -.14, nrx: -.06, asL: 2.15, asR: 1.55, ao: .50, el: .45, cl: .22, fc: .1, thL: .62, knL: 1.05, thR: -.18, knR: .35, an: -.62 }),
  apex: pose({ hrx: .04, srx: .04, crx: .02, erx: -.05, asL: .62, asR: .38, ao: 1.38, el: .34, cl: .16, fc: .1, thL: .85, knL: 1.35, thR: .18, knR: .85, an: -.35, to: .06 }),
  fall: pose({ hrx: .10, srx: .10, crx: .06, nrx: .10, erx: .10, asL: .55, asR: .78, ao: 1.62, el: .42, cl: .28, fc: .05, thL: .52, knL: .72, thR: .22, knR: .42, an: -.10, to: .10 }),
  leap: pose({ hrx: .10, srx: .10, crx: .04, erx: -.12, asL: -.85, asR: 1.35, aoL: .75, aoR: .55, el: .55, cl: .1, fc: .15, thL: 1.12, knL: .85, thR: -.62, knR: .75, anL: -.2, anR: -.75, crz: .25, hrz: -.18 }),
  // 飞行
  glide: pose({ tilt: 1.47, pvz: .92, hrx: -.04, srx: -.07, crx: -.08, nrx: -.50, erx: -.66, as: -.06, ao: .82, el: .20, wf: -.15, cl: .05, fc: .08, th: -.10, kn: .16, to: .035, an: -.95, tb: -.15, fold: 0, f1: .13, f2: -.03, f3: -.10, s1: -.04, s2: -.02, s3: .10, wt: .13 }),
  dive: pose({ tilt: 1.50, pvz: .92, hrx: -.02, srx: -.02, crx: -.04, nrx: -.38, erx: -.48, as: -.28, ao: .22, el: .10, wf: -.1, fc: .15, th: -.06, kn: .06, to: .01, an: -1.05, tb: -.2, fold: .20, f1: .10, f2: .02, f3: .02, s1: .62, s2: -.18, s3: .58, wt: .10 }),
  hover: pose({ tilt: .36, pvz: .90, hrx: -.14, srx: -.06, crx: .02, nrx: -.06, erx: -.12, asL: .50, asR: .42, ao: .72, el: .55, wf: -.25, cl: .06, fc: .08, thL: .34, knL: .62, thR: .08, knR: .44, to: .07, an: -.62, fold: 0, f1: .10, f2: -.05, f3: -.08, s1: 0, s2: 0, s3: .04, wt: .92 }),
  flare: pose({ tilt: -.12, pvz: .84, hrx: -.02, srx: .06, crx: -.02, erx: .16, as: .9, ao: .85, el: .4, fc: .05, cl: .2, thL: .85, knL: .62, thR: .55, knR: .45, an: .15, fold: 0, f1: .62, f2: .16, f3: .10, s1: .05, s2: 0, s3: .1, wt: .55 }),
  // 水里：身体绕胸口躺平，头留在水面上
  tread: pose({ tilt: .16, pvz: 1.06, hrx: .06, srx: .05, erx: -.12, as: .62, ao: .85, el: .85, wf: .3, fc: .1, th: .55, kn: .95, to: .20, an: -.3 }),
  swim: pose({ tilt: 1.08, pvz: 1.08, hrx: -.10, srx: -.12, crx: -.10, nrx: -.38, erx: -.42, as: 2.6, ao: .10, el: .1, wf: 0, fc: .06, th: -.05, kn: .15, to: .05, an: -.8 }),
  // 站在冲浪板上：左脚在前，身子朝右，脸转向板头。两脚由 plank 踩实，这里管髋多高、上身和手臂。髋绕脚底摆（pvz 0），人才会整个往弯里压
  surf: pose({ pvz: 0, hz: -.245, hrx: .24, srx: .14, crx: .08, erx: -.12, srz: .10, crz: .28, nrz: .34, erz: .44, asL: .30, aoL: 1.12, elL: .32, asR: .05, aoR: .92, elR: .62, wf: -.1, cl: .05, fc: .08 }),
  surfLow: pose({ pvz: 0, hz: -.37, hrx: .52, srx: .24, crx: .14, nrx: -.12, erx: -.34, srz: .10, crz: .26, nrz: .36, erz: .44, asL: .85, aoL: .98, elL: .30, asR: .62, aoR: .62, elR: .62, cl: .08, fc: .08 }),
  surfToe: pose({ pvz: 0, hz: -.27, hrx: .26, srx: .16, crx: .10, erx: -.16, srz: .02, crz: .12, nrz: .32, erz: .44, asL: .62, aoL: 1.02, elL: .22, asR: 1.02, aoR: .46, elR: .18, wf: -.15, cl: .08, fc: .05 }), // 往脚尖那边压弯：后手探向水面
  surfHeel: pose({ pvz: 0, hz: -.30, hrx: .44, srx: .10, crx: -.02, erx: -.06, srz: .22, crz: .40, nrz: .32, erz: .38, asL: .62, aoL: .80, elL: .42, asR: -.12, aoR: 1.38, elR: .25, cl: .10, fc: .05 }), // 往脚跟那边压弯：坐下去，后手甩开
  surfAir: pose({ pvz: 0, hz: -.33, hrx: .34, srx: .16, crx: .04, erx: -.10, srz: .10, crz: .24, nrz: .32, erz: .42, asL: .25, aoL: 1.72, elL: .30, asR: .10, aoR: 1.52, elR: .42, cl: .20, fc: .05 }),
  surfGrab: pose({ pvz: 0, hz: -.47, hy: -.05, hrx: 1.02, srx: .46, crx: .22, nrx: -.34, erx: -.62, srz: -.10, crz: -.04, nrz: .30, erz: .44, asL: .55, aoL: 1.85, elL: .18, asR: 1.45, aoR: .10, elR: .20, cl: .15, fc: .08 }),
  surfProne: pose({ tilt: 1.46, pvz: 1.08, hrx: -.06, srx: -.14, crx: -.16, nrx: -.40, erx: -.44, as: 1.30, ao: .66, el: .28, wf: 0, cl: .06, fc: .06, th: -.06, kn: .08, to: .04, an: -1.05, tb: -.1 }), // 趴在板上，两手垂在板子两侧的水里
  surfWait: pose({ pvz: 0, hz: -.505, hrx: .14, srx: .08, crx: .03, erx: -.10, as: .46, ao: .20, el: .92, at: .55, wf: -.10, fc: .2, th: 1.14, kn: 2.66, to: .07, tw: .03, an: -1.15, tb: 0 }), // 跪坐在板上等浪
  surfFall: pose({ tilt: .85, pvz: .55, roll: .4, hrx: -.10, srx: -.12, crx: -.16, erx: -.25, asL: 2.3, asR: 1.5, ao: 1.05, el: .45, fc: .02, cl: .25, thL: .95, knL: .55, thR: -.25, knR: 1.05, to: .32, an: -.3 }),
  // 开车：坐姿，两手扶着方向盘；骑车时腿放低
  drive: pose({ hz: -.232, hrx: -.14, srx: .04, crx: .04, erx: .02, as: 1.02, ao: .16, el: .62, wf: -.1, fc: .55, thL: 1.32, thR: 1.22, kn: 1.05, to: .06, an: -.1 }),
  bike: pose({ hz: -.232, hrx: .10, srx: .10, crx: .05, erx: -.10, as: .98, ao: .22, el: .42, wf: -.1, fc: .55, th: .98, kn: 1.22, to: .10, an: .1 }),
  // 坐面高 0.42：髋落在坐面上方 0.065
  // 骑马：跨在鞍上，两腿分开垂到马镫，两手拢着缰绳；上马时一条腿先甩过去
  ride: pose({ hz: -.232, pvz: .54, hrx: -.04, srx: .06, crx: .05, erx: -.02, as: .60, ao: .14, el: .92, wf: -.05, fc: 1.05, th: 1.02, to: .66, tw: .12, kn: .98, an: .12 }),
  vault: pose({ hz: -.10, pvz: .54, hrx: .34, srx: .22, crx: .12, erx: -.10, as: 1.05, ao: .30, el: .55, fc: .5, th: .15, to: .10, kn: .35, an: -.25 }),
  kneel: pose({ hz: -.520, hrx: .02, srx: .03, crx: .03, erx: .02, as: .40, ao: .20, el: .98, at: .55, wf: -.10, fc: .2, th: 1.14, kn: 2.66, to: .07, tw: .03, an: -1.15, tb: 0 }),
  sit: pose({ hz: -.232, hrx: -.10, srx: .08, crx: .05, erx: .02, asL: .24, asR: .06, aoL: .54, aoR: .34, elL: 1.34, elR: .36, atL: .86, atR: 0, ftL: .8, wfL: -.41, wfR: -.35, fc: .2, th: 1.42, kn: 1.36, to: .07, tw: .05, an: .02 }),
};
// 动作与待机小动作：给一条时间轴（0–1），写进姿势；mask 缺省只动上半身。need=1 表示要站定才做全身部分
const osc = (t, f) => Math.sin(t * TAU * f);
const ACTS = {
  wave: { dur: 1.8, look: 'happy', p: pose({ asR: 2.80, aoR: 1.10, elR: .57, atR: 1.22, ftR: .1, wfR: -.07, fcR: .02, clR: .18, crz: .10, cry: .05, erz: -.10, ery: .10, asL: -.08 }), f: (p, t, T) => { const w = osc(T, 1.9); p[I.elR] += .34 * w; p[I.wsR] += .30 * osc(T - .07, 1.9); p[I.aoR] += .05 * w; p[I.sry] += .03 * w; } },
  cheer: { dur: 1.6, look: 'joy', full: 1, p: pose({ as: -.04, ao: 2.23, at: -1.31, el: .57, ft: -.22, wf: -.2, cl: .30, fc: .03, srx: -.12, crx: -.14, nrx: -.08, erx: -.12 }), f: (p, t, T) => { const h = Math.abs(osc(T, 1.15)); p[I.hz] += h * .055 - .03; p[I.hlL] = p[I.hlR] = -.75 * h; p[I.elL] += .25 * (1 - h); p[I.elR] += .25 * (1 - h); p[I.cry] += .06 * osc(T, 1.15); } },
  pet: { dur: 2.6, look: 'soft', full: 1, p: pose({ hz: -.36, hy: .07, hrx: .42, srx: .26, crx: .16, nrx: -.10, erx: -.06, asR: 1.18, aoR: .12, elR: .42, wfR: .30, ftR: .8, fcR: .15, asL: .62, aoL: .10, elL: 1.35, atL: .5, hlL: -.75, hlR: -.55, spR: .09, spL: -.07 }), f: (p, t, T) => { const w = osc(T, .85); p[I.asR] += .16 * w; p[I.elR] -= .20 * w; p[I.wfR] += .14 * osc(T - .12, .85); p[I.ery] += .08 * osc(T, .3); p[I.crz] += .05 * w; } },
  pick: { dur: 1.7, look: 'smile', full: 1, p: pose({ hz: -.17, hy: .10, hrx: .78, srx: .42, crx: .26, nrx: -.10, erx: .02, asR: 1.10, aoR: .06, elR: .16, wfR: .2, ftR: .5, asL: -.25, aoL: .34, elL: .5, spR: .07, spL: -.06, hlL: -.35 }), env: [[0, .30, .52, .60, 1], [0, 1, 1, .95, 0]], f: (p, t) => { const g = sm(.38, .50, t); p[I.fcR] = lerp(.05, 1.15, g); const up = sm(.58, .78, t) * (1 - sm(.92, 1, t)); p[I.asR] += .72 * up; p[I.elR] += 1.05 * up; p[I.erx] += .12 * up; } },
  // 掀门帘：右手抬到额前，往外一拨，头微微低一下
  part: { dur: .95, look: 'focus', p: pose({ asR: 1.95, aoR: .10, elR: .66, atR: .5, ftR: .9, wfR: -.35, fcR: .05, clR: .16, srx: .05, erx: .14, asL: -.05 }), env: [[0, .22, .70, 1], [0, 1, .92, 0]], f: (p, t) => { const g = sm(.26, .70, t); p[I.aoR] += .66 * g; p[I.asR] += .16 * g; p[I.elR] -= .34 * g; p[I.crz] -= .06 * g; } },
  push: { dur: .9, look: 'focus', p: pose({ as: .82, ao: .40, el: 1.16, at: .61, ft: 1.07, wf: -1.2, fc: .02, cl: .06, srx: .10, crx: .08, erx: -.10 }), env: [[0, .28, .62, 1], [0, 1, .95, 0]], f: (p, t) => { const g = sm(.22, .60, t); for (const a of 'LR') { p[I['as' + a]] += .50 * g; p[I['ao' + a]] -= .31 * g; p[I['at' + a]] += .28 * g; p[I['el' + a]] -= .90 * g; p[I['ft' + a]] -= .4 * g; } p[I.srx] += .12 * g; p[I.crx] += .08 * g; p[I.cfL] = p[I.cfR] = .18 * g; } },
  shake: { dur: 1.3, look: 'effort', full: 1, p: pose({ hz: -.055, hrx: .12, srx: .10, crx: .06, erx: -.26, as: 1.26, ao: .42, el: 1.20, at: .91, ft: -.1, wf: -.60, fc: .75, spR: -.12, spL: .10 }), f: (p, t, T) => { const w = osc(T, 3.6), e = sm(0, .12, t) * (1 - sm(.86, 1, t)); p[I.asL] += .13 * w * e; p[I.asR] += .13 * w * e; p[I.elL] -= .30 * w * e; p[I.elR] -= .30 * w * e; p[I.srx] += .06 * w * e; p[I.crx] += .07 * osc(T - .04, 3.6) * e; p[I.hy] += -.025 * w * e; p[I.erz] += .06 * osc(T - .08, 3.6) * e; } },
  ring: { dur: 1.1, look: 'awe', p: pose({ asR: 2.60, aoR: .32, elR: .38, atR: .96, ftR: .56, wfR: -.14, fcR: .65, clR: .34, crx: -.06, cry: .05, nrx: -.10, erx: -.20, asL: -.06 }), f: (p, t) => { const g = key([0, .30, .42, .56, .70, 1], [0, 0, 1, .1, .8, 0], t); p[I.asR] -= .26 * g; p[I.elR] += .55 * g; p[I.clR] -= .2 * g; } },
  sky: { dur: 4.6, idle: 1, look: 'awe', p: pose({ hrx: -.03, srx: -.08, crx: -.12, nrx: -.20, erx: -.30, crz: .10, erz: .16, asR: 2.42, aoR: .64, elR: 1.24, atR: 1.28, ftR: -.85, wfR: .6, fcR: .12, clR: .10, asL: -.22, aoL: .12, elL: .7, atL: .2 }), f: (p, t, T) => { p[I.erz] += .10 * osc(T, .16); p[I.erx] += .03 * osc(T, .23); } },
  hair: { dur: 3.2, idle: 1, look: 'soft', p: pose({ asR: 1.93, aoR: .92, elR: 1.94, atR: .15, ftR: -.83, wfR: -.30, fcR: .35, clR: .10, cry: -.05, ery: -.16, erz: -.10, erx: .06, asL: .30, aoL: .12, elL: 1.25, atL: .55 }), f: (p, t, T) => { const g = osc(T, .7); p[I.asR] += .10 * g; p[I.elR] += .10 * g; p[I.wfR] += .15 * osc(T - .15, .7); p[I.ery] += .04 * g; } },
  stretch: { dur: 3.6, idle: 1, full: 1, look: 'closed', p: pose({ hz: .040, hrx: -.05, srx: -.12, crx: -.18, nrx: -.10, erx: -.18, as: 2.98, ao: .25, el: .60, at: 1.29, ft: 1.74, wf: -.72, fc: .55, cl: .40, hl: -.72 }), env: [[0, .22, .55, .80, 1], [0, .9, 1, .85, 0]], f: (p, t, T) => { const s = sm(.25, .55, t); p[I.elL] -= .22 * s; p[I.elR] -= .22 * s; p[I.cry] += .10 * osc(t - .3, 1) * s; p[I.sry] += .05 * osc(t - .3, 1) * s; } },
  flower: { dur: 4.2, idle: 1, full: 1, look: 'smile', p: pose({ hz: -.035, hy: .10, hrx: .52, srx: .24, crx: .14, nrx: -.08, erx: -.02, erz: .10, as: -.62, ao: .10, el: .95, at: .95, wf: .2, fc: .5 }), f: (p, t, T) => { p[I.erz] += .16 * osc(T, .22); p[I.ery] += .08 * osc(T, .17); } },
};
// 手要碰到的东西有多高，人就摆多低的架势：抱膝蹲下 → 半蹲 → 站着略前倾 → 站直 → 踮脚。手臂不在这里管，由 reach 反解到落点上
const LADDER = [[.24, pose({ hz: -.43, hy: .09, hrx: .66, srx: .40, crx: .24, nrx: -.16, erx: -.10, asL: .55, aoL: .14, elL: 1.30, atL: .5, hlL: -.80, hlR: -.60, spR: .10, spL: -.09 })], [.66, pose({ hz: -.30, hy: .07, hrx: .44, srx: .26, crx: .16, nrx: -.12, erx: -.08, asL: .60, aoL: .10, elL: 1.35, atL: .5, hlL: -.70, hlR: -.40, spR: .09, spL: -.07 })],
  [.95, pose({ hz: -.05, hy: .03, hrx: .20, srx: .13, crx: .08, nrx: -.04, erx: .02, asL: -.12, aoL: .30, elL: .45, spR: .08, spL: -.06, hlL: -.18 })], [1.30, pose({ hrx: .05, srx: .04, crx: .03, erx: -.10, asL: -.06, aoL: .28, spR: .05, spL: -.04 })], [1.70, pose({ hz: .03, hrx: -.02, srx: -.04, crx: -.06, nrx: -.08, erx: -.18, clR: .30, asL: -.10, aoL: .30, hl: -.62 })]];
let aimZ = .9; const stance = p => { let i = 0; while (i < LADDER.length - 2 && aimZ > LADDER[i + 1][0]) i++; const [z0, a] = LADDER[i], [z1, b] = LADDER[i + 1], k = sm(z0, z1, aimZ); for (let j = 0; j < NC; j++) p[j] = a[j] + (b[j] - a[j]) * k; };
Object.assign(ACTS, { touch: { dur: 3.6, look: 'soft', full: 1, p: P0.idle, f: stance }, shake: { dur: 2.8, look: 'happy', full: 1, p: P0.idle, f: stance }, five: { dur: 2, look: 'joy', full: 1, p: P0.idle, f: stance } });
const IDLES = Object.keys(ACTS).filter(k => ACTS[k].idle);

// ---------------------------------------------------------------- 质点链：围巾、裙摆、头发共用
// rest 为静止点（骨架坐标，首点为挂点）；hold 每段回到静止形状的力度（1/s²，0 = 自由垂挂）；cone 离静止方向的最大角
class Strand {
  constructor(o) { Object.assign(this, { drag: 4, damp: 1.2, cone: 9, grav: 9.8, ...o }); const n = this.n = o.rest.length; this.p = o.rest.map(q => q.clone()); this.v = o.rest.map(() => V()); this.len = o.rest.map((q, i) => i ? q.distanceTo(o.rest[i - 1]) : 0); this.dir = o.rest.map((q, i) => i ? q.clone().sub(o.rest[i - 1]).normalize() : V()); this.goal = o.rest.map(q => q.clone()); this.lag = V(); this.ax = V(); this.ay = V(); this.az = V(); this.q = o.bones.map(() => Q()); }
  reset(M) { for (let i = 0; i < this.n; i++) { this.p[i].copy(this.rest[i]).applyMatrix4(M); this.v[i].set(0, 0, 0); } }
}
const _a = V(), _b = V(), _c = V(), _d = V(), _n = V(), _x = V(), _y = V(), _z = V(), _q = Q(), _r = Q(), _s = Q(), _m = new THREE.Matrix4();
const turnTo = (out, from, to, base) => out.setFromUnitVectors(from, to).multiply(base); // 从 base 转到“from 指向 to”的最短旋转

const L1 = .325, L2 = .320, ANK = .075, HEEL = -.058, BALL = .070, JOINT = .022, TOE = .0602, HIPZ = .770, TH = V(.054, 0, -.050); // 大腿、小腿、踝高、脚跟脚掌到踝的前后距离、脚趾弯折处的高度、弯折处到靴尖的长度、髋骨高、髋关节相对髋骨

export async function createHero(ctx) {
  const pack = await loadPack('hero'), sk = buildSkinned(pack), B = sk.bones, group = new THREE.Group(); group.name = '主角'; group.add(sk.group); ctx.scene.add(group);
  const wind = ctx.wind, floorAt = (x, y) => S.ground ? S.ground(x, y) : ctx.terrain.height(x, y);

  // 材质：在资产自带参数上加主角专用的上色
  const U = { hOpen: { value: new THREE.Vector2(1, 1) }, hJoy: { value: 0 }, hGaze: { value: new THREE.Vector2() }, hMouth: { value: new THREE.Vector2(.45, 0) }, hBrow: { value: new THREE.Vector2() }, hBlush: { value: .55 } }, R = { hTime: { value: 0 }, hFlut: { value: new THREE.Vector2(.006, 7) }, hRoll: { value: 1 } };
  const SKIN = { MAT_Hero_Skin: { body: 'float hSpark = 0.0;' + FACE, tail: TONE('1.72', '1.25', '1.08', .12, .035) + 'c = mix(c, vec3(1.0, .985, .95) * max(wbMid, wbLight * .85), hSpark);', uniforms: U }, MAT_Hero_Hair: { tail: TONE('1.62', '1.24', '1.06', .26) + SHINE }, MAT_Hero_Cloth: { tail: TONE('1.40', '1.22', '1.08'), sway: false, project: YIELD },
    MAT_Hero_Sail: { tail: TONE('1.66', '1.44', '1.22', .10) + 'c += tx.rgb * wbTint * wbLight * vec3(.34, .26, .16) * smoothstep(.10, .60, dot(N, -wbSunDir)) * wbVis(P + wbSunDir * .9, -N);', vert: RIPPLE, uniforms: R, sway: false }, MAT_Hero_Bamboo: { tail: TONE('1.40', '1.20', '1.05') } }; // 帆布背光面透一层暖光
  const piece = n => sk.meshes.filter(m => m.name.startsWith(n + '/')), ribs = piece('HERO_rib'), sails = piece('HERO_sail'), bundle = piece('HERO_bundle');
  const LINE = { MAT_Hero_Skin: .75, MAT_Hero_Hair: .85, MAT_Hero_Cloth: .95, MAT_Hero_Sail: .9, MAT_Hero_Bamboo: .7 }, lines = {};
  // 顶点着色器里的附加段：vert 改静止形状，project 改投影后的深度。描边用同一段，线和面不会错开
  const extend = (mat, own, id) => { if (!own.vert && !own.project) return; const f = mat.onBeforeCompile, key = id + '|' + (own.vert || '') + '|' + (own.project || ''); mat.customProgramCacheKey = () => key;
    mat.onBeforeCompile = s => { f(s); Object.assign(s.uniforms, R); let v = s.vertexShader; if (!/attribute vec4 [^;]*aAux/.test(v)) v = v.replace('#include <common>', '#include <common>\nattribute vec4 aAux;'); v = v.replace('#include <common>', '#include <common>\nuniform float hTime, hRoll; uniform vec2 hFlut;');
      if (own.vert && !v.includes(own.vert)) v = v.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + own.vert); if (own.project) v = v.replace('#include <project_vertex>', '#include <project_vertex>\n' + own.project); s.vertexShader = v; }; };
  for (const m of sk.meshes) {
    const id = m.name.split('/').pop(), own = { ...SKIN[id], ...(bundle.includes(m) ? { vert: ROLL } : {}) }; m.material = paintMaterial({ name: id, ...pack.doc.materials[id], ...own }); extend(m.material, own, 'wb-hero-' + id);
    const line = lines[own.vert || id] = outlineMaterial({ width: LINE[id] || .9, color: { MAT_Hero_Skin: '#6A3A2C', MAT_Hero_Hair: '#7A4A34' }[id] || '#3A2620' }); extend(line, own.project ? { ...own, project: YIELD.replace('if (aAux.z > .002)', '').replace('aAux.z * .1', '(aAux.z * .1 + .03)') } : own, 'wb-hero-line'); // 布料的描边整体往后让 3 厘米：坐下时裙子折得急，里衬的描边会从裙面透出来，成一块块黑斑
    const o = new THREE.SkinnedMesh(m.geometry, line); o.bind(m.skeleton, m.bindMatrix); o.name = m.name + '/轮廓'; o.frustumCulled = false; o.castShadow = false; m.add(o);
  }

  // —— 水面以下的身子 ——
  // 水面是画实的，会把泡在水里的那半截盖掉。所以另画一遍：每个顶点沿视线挪到水面跟前，水面以上的不画，越深越淡、越偏水色。先只写深度再上色，里外几层衣服才不会互相透
  const wetZ = { value: 0 }, soaked = [], SOAK = `{ vec3 e = cameraPosition, q = wbP; float low = clamp(wbWetZ - q.z, 0.0, 1.4); q.xy += vec2(sin(wbTime * 2.6 + q.z * 6.0), cos(wbTime * 2.1 + q.z * 5.0)) * .030 * low; float gap = e.z - q.z; if (gap > .05) q = mix(e, q, (e.z - wbWetZ) / gap * (.982 + clamp((distance(e, q) - distance(e, vec3(wbBathAt, wbWetZ))) / 5.0, -.5, .5) * .02)); gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.0); }`, bathAt = { value: new THREE.Vector2() };
  const soak = m => {
    const src = m.material, layer = seen => { const mat = new THREE.MeshLambertMaterial({ name: src.name + '/水下', side: src.side, fog: false, color: src.color, transparent: true, depthWrite: !seen, colorWrite: seen }); mat.customProgramCacheKey = () => src.customProgramCacheKey() + '|soak';
      mat.onBeforeCompile = s => { src.onBeforeCompile(s); Object.assign(s.uniforms, { wbWetZ: wetZ, wbBathAt: bathAt }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float wbWetZ; uniform vec2 wbBathAt;').replace('#include <fog_vertex>', '#include <fog_vertex>\n' + SOAK);
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float wbWetZ;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (wbP.z > wbWetZ - .01) discard;').replace('#include <opaque_fragment>', 'float low = wbWetZ - wbP.z; outgoingLight = mix(outgoingLight, vec3(.040, .285, .315) * wbMoodMul(.8), 1.0 - exp(-low * 1.15)); diffuseColor.a = .90 * exp(-low * .80);\n#include <opaque_fragment>'); }; return mat; };
    for (const seen of [false, true]) { const o = new THREE.SkinnedMesh(m.geometry, layer(seen)); o.bind(m.skeleton, m.bindMatrix); o.name = m.name + '/水下'; o.frustumCulled = false; o.castShadow = false; o.visible = false; o.layers.set(ctx.NO_MIRROR ?? 1); o.renderOrder = seen ? 5.6 : 5.5; m.add(o); soaked.push(o); }
  };
  for (const m of sk.meshes) soak(m);
  let wetK = 0; const soakStep = dt => { // 每帧：人泡在多深的水里
    const T = ctx.terrain, w = T?.water ? T.water(S.pos.x, S.pos.y) : -1e4, deep = w > -9e3 ? w - S.pos.z : 0, up = deep > .10 && S.state !== 'dive' && S.state !== 'fly' && ctx.camera.position.z > w + .06; if (up) { wetZ.value = w; bathAt.value.set(S.pos.x, S.pos.y); }
    for (const o of soaked) o.visible = up; wetK = damp(wetK, up && deep > .3 ? 1 : 0, 7, dt); bather.value.set(S.pos.x, S.pos.y, wetK, damp(bather.value.w, S.speed, 5, dt)); if (S.speed > .2) batherDir.value.set(Math.cos(S.yaw), Math.sin(S.yaw));
  };

  // —— 换装：温泉旅馆的浴衣、入浴的短袍。新衣服绑在同一副骨架上，穿上时收起原来的衣服和翅膀 ——
  let own = true, worn = 'own'; const DRESS = { yukata: /^YUKATA_/, bath: /^BATH_/ }, SOLE = { own: 'boot', yukata: 'geta', bath: 'bare' }, spare = [];
  if (ctx.terrain?.fuji?.onsen) loadPack('hero_yukata').then(p => {
    for (const o of Object.values(p.objects)) for (const q of o.parts) { const m = new THREE.SkinnedMesh(q.geometry, paintMaterial({ name: q.mat, ...p.doc.materials[q.mat], tail: TONE('1.40', '1.22', '1.08'), sway: false })); m.name = o.name + '/' + q.mat; m.castShadow = true; m.frustumCulled = false; m.visible = false; m.bind(sk.skeleton, sk.meshes[0].bindMatrix); sk.group.add(m); const l = new THREE.SkinnedMesh(q.geometry, outlineMaterial({ width: .9, color: '#3A2620' })); l.bind(sk.skeleton, m.bindMatrix); l.name = m.name + '/轮廓'; l.frustumCulled = false; m.add(l); spare.push(m); soak(m); }
    ctx.wearing = () => worn; ctx.wear = id => { worn = id; own = id === 'own'; for (const m of sk.meshes) if (/HERO_(cloth|bamboo|bundle|rib|sail)/.test(m.name)) m.visible = own; for (const m of spare) m.visible = !own && DRESS[id].test(m.name); if (ctx.hero) ctx.hero.sole = SOLE[id]; };
  }).catch(e => console.warn('浴衣没有载入，泡汤时穿自己的衣服：', e));

  // 静止骨架上每根骨头的位置（骨架坐标）
  const at = {}; for (const b of sk.skeleton.bones) { at[b.name] = b.position.clone(); if (b.parent && at[b.parent.name]) at[b.name].add(at[b.parent.name]); }
  const armDir = at['fore.L'].clone().sub(at['arm.L']).normalize(), aRest = Math.atan2(armDir.x, -armDir.z), shut0 = lines[RIPPLE].userData.uniforms.wbLine;
  const SIDES = ['L', 'R'].map((k, i) => { const s = i ? -1 : 1, C = Q().setFromAxisAngle(AY, s * aRest); return { k, s, i, C, Ci: C.clone().invert(), clav: B['clav.' + k], arm: B['arm.' + k], fore: B['fore.' + k], hand: B['hand.' + k], fing: B['fing.' + k], thigh: B['thigh.' + k], shin: B['shin.' + k], foot: B['foot.' + k], toe: B['toe.' + k], w: [1, 2, 3].map(j => B[`w${j}.${k}`]), sa: [1, 2, 3].map(j => B[`s${j}a.${k}`]), sb: [1, 2, 3].map(j => B[`s${j}b.${k}`]), hip: V(TH.x * s, TH.y, TH.z), ank: V(), qf: Q(), toeBend: 0 }; });

  // 挂在身上的软件
  const scarf = SIDES.map(({ k, s }) => { const r = [1, 2, 3, 4, 5].map(j => at[`sc${k}${j}`].clone()); r.push(r[4].clone().add(V(0, 0, -.14))); return new Strand({ frame: B.chest, bones: [1, 2, 3, 4, 5].map(j => B[`sc${k}${j}`]), rest: r, hold: [0, 60, 8, 0, 0, 0], drag: 2.3, damp: 5.2, side: s }); });
  const skirt = Array.from({ length: 8 }, (_, i) => { const a = at[`sk${i}a`], b = at[`sk${i}b`], d = b.clone().sub(a), h = b.clone().add(V(d.x * .98, d.y * .98, -.205)); return new Strand({ frame: B.hips, bones: [B[`sk${i}a`], B[`sk${i}b`]], rest: [a.clone(), b.clone(), h], hold: [0, 230, 120], drag: 1.9, damp: 6.0, cone: 1.35, lift: 1 }); });
  const hair = [['hairB', V(0, .03, -.13), 190], ['hairL', V(.02, .01, -.13), 190], ['hairR', V(-.02, .01, -.13), 190], ['ahoge', V(.02, .015, .075), 260]].map(([n, d, h]) => new Strand({ frame: B.head, bones: [B[n]], rest: [at[n].clone(), at[n].clone().add(d)], hold: [0, h], drag: 5.5, damp: 6.5, cone: n === 'ahoge' ? .8 : .42, lift: 1 }));
  const strands = [...skirt, ...scarf, ...hair]; for (const q of strands) q.rest.forEach((r, i) => { const o = r.clone(); r.sub(at[q.frame.name]); q.p[i].copy(o); }); // 静止点改记成相对所挂骨头的位置

  // ---------------------------------------------------------------- 状态
  let S = { pos: V(), yaw: -PI / 2, speed: 0, vz: 0, turn: 0, state: 'ground', pitch: 0, bank: 0, flap: 0, wade: 0, action: null, lookAt: null, ground: null };
  const w = { ground: 1, air: 0, fly: 0, swim: 0, sit: 0, surf: 0, drive: 0, ride: 0 }, posing = s => s.state === 'dive' || (s.state === 'surf' && !s.up && !s.board?.loose) ? 'swim' : s.state, // 潜水、趴在板上都用游泳的身体
    cur = pose({}), tmp = pose({}), part = pose({});
  const feet = SIDES.map(({ s }) => ({ s, mode: 'hold', wx: 0, wy: 0, yaw: 0, z: 0, u0: 0, err: V(), errP: 0, errY: 0, q: 0, dur: .22, ank: V(), pitch: 0, yawL: 0, from: V(), fp: 0, n: V(0, 0, 1), first: true }));
  let ph = 0, moving = false, dip = 0, dipV = 0, leanA = 0, leanV = 0, v0 = 0, tAir = 0, tFly = 0, tOff = 9, clock = 0, zoff = 0, lastZ = null, lastYaw = null, yOff = 0, flapPh = 0, flapK = 0, foldX = 1, foldV = 0, rolled = 1, steep = 0, swimPh = 0, grounded = 1, prev = 'ground', fallV = 0, blinkAt = 2.2, blink = 0, idleT = 0, idleNext = 5, idle = null, act = null, actW = 0, face = null, mood = LOOKS.calm.slice(), lookY = 0, lookP = 0, gazeAt = 0, gx = 0, gy = 0, seed = 7, still = 1, turnS = 0, spd = 0; const last = V(1e9), off = V();
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const qH = Q(), hips = V(), qG = Q(), qT = Q(), qK = Q(), qF = Q(), H = V(), A = V(), K = V(), pole = V(), air = V(), M = new THREE.Matrix4();
  const euler = (out, x, y, z) => out.setFromAxisAngle(AZ, z).multiply(_q.setFromAxisAngle(AX, x)).multiply(_q.setFromAxisAngle(AY, y));

  // 世界 ↔ 组内（只差平移和绕 Z 的转动）
  let co = 1, si = 0; const toL = (x, y, o) => { const dx = x - S.pos.x, dy = y - S.pos.y; o.x = dx * co + dy * si; o.y = -dx * si + dy * co; return o; }, toW = (x, y, o) => { o.x = S.pos.x + x * co - y * si; o.y = S.pos.y + x * si + y * co; return o; };

  // 脚滚动：俯仰角 p（脚尖上为正）绕脚跟或前脚掌转，得到踝的前后、高低
  const roll = (p, o) => { const c = Math.cos(p), n = Math.sin(p), px = p > 0 ? HEEL : BALL, dx = -px; o.f = px + dx * c - ANK * n; o.u = dx * n + ANK * c + (p < 0 ? JOINT * (1 - c) : 0); return o; }, ro = { f: 0, u: 0 }, ro2 = { f: 0, u: 0 };
  const stancePitch = (s, r) => lerp(key([0, .13, .56, .80, 1], [.30, 0, 0, -.34, -.92], s), key([0, .16, .42, .72, 1], [.06, 0, 0, -.42, -1.08], s), r);
  const TS = [0, .30, .58, .82, 1], KF = [0, 0, 0, 0, 0], KU = [0, 0, 0, 0, 0], KP = [0, 0, 0, 0, 0];

  function gaitFeet(dt, v, r, fast, duty, S_) {
    const xc = lerp(.52, .44, r) * S_, lat = lerp(lerp(.050, .042, sm(.5, 1.7, v)), .034, r);
    for (const f of feet) {
      const p = (ph + (f.s > 0 ? 0 : .5)) % 1;
      if (p < duty) {
        const s = p / duty;
        if (f.mode !== 'plant' || f.first) { if (f.mode === 'swing' || f.first) { toW(f.s * lat, -(xc - S_ * s), _a); f.wx = _a.x; f.wy = _a.y; f.yaw = S.yaw; } f.mode = 'plant'; f.first = false; f.z = floorAt(f.wx, f.wy); if (w.ground > .5) emitStep(f, r > .5); }
        f.pitch = stancePitch(s, r); toL(f.wx, f.wy, _a); f.yawL = wrap(f.yaw - S.yaw) + f.s * .06; roll(f.pitch, ro);
        f.ank.set(_a.x + Math.sin(f.yawL) * ro.f, _a.y - Math.cos(f.yawL) * ro.f, f.z - S.pos.z + ro.u); f.near = 1;
      } else {
        const u = (p - duty) / (1 - duty); f.last = f.mode;
        // 摆动腿的理想路径：离地点 → 后勾 → 收膝经过 → 前送 → 触地点
        const p0 = stancePitch(1, r), p1 = stancePitch(0, r); roll(p0, ro); roll(p1, ro2); const f0 = xc - S_ + ro.f, f1 = xc + ro2.f, lift = 1 + S.wade * .9;
        KF[0] = f0; KF[1] = lerp(f0, f1, lerp(.20, .10, r)); KF[2] = lerp(f0, f1, lerp(.62, .56, r)); KF[3] = lerp(f0, f1, lerp(.96, .99, r)); KF[4] = f1;
        KU[0] = ro.u; KU[1] = lerp(.140, .315 + .175 * fast, r) * lift; KU[2] = lerp(.112, .355 + .115 * fast, r) * lift; KU[3] = lerp(.108, .205 + .070 * fast, r) * lift; KU[4] = ro2.u;
        KP[0] = p0; KP[1] = lerp(-.98, -1.75, r); KP[2] = lerp(-.22, -1.05, r); KP[3] = lerp(.30, -.02, r); KP[4] = p1;
        const x = key(TS, KF, u), z = key(TS, KU, u), pt = key(TS, KP, u); _b.set(f.s * lat, -x, 0); toW(_b.x, _b.y, _c); const g = floorAt(_c.x, _c.y) - S.pos.z; f.gz = f.mode === 'swing' ? damp(f.gz, g, 18, dt) : g; _b.z = z + clamp(f.gz, -.5, .5);
        if (f.mode !== 'swing') { f.u0 = u; f.err.copy(f.ank).sub(_b); f.errP = f.pitch - pt; f.errY = f.yawL; f.mode = 'swing'; f.first = false; if (f.err.lengthSq() > .6) f.err.set(0, 0, 0); }
        const k = 1 - sm(f.u0, lerp(f.u0, 1, .72), u); f.ank.copy(_b).addScaledVector(f.err, k); f.pitch = pt + f.errP * k; f.yawL = f.errY * k + f.s * .06 * (1 - k); f.near = Math.max(1 - sm(f.u0, f.u0 + .16, u) * 1, sm(.86, 1, u));
      }
    }
  }
  // 站定：脚钉在原地；离开舒服的位置太远，就抬脚挪一小步
  function idleFeet(dt) {
    feet.forEach((f, i) => {
      const other = feet[1 - i], wide = f.s * .060 + f.s * 0, back = cur[I['sp' + SIDES[i].k]]; _c.set(wide, -back, 0);
      if (f.mode === 'swing' || f.first) { if (f.first) { toW(_c.x, _c.y, _a); f.wx = _a.x; f.wy = _a.y; f.yaw = S.yaw; f.mode = 'hold'; f.first = false; f.z = floorAt(f.wx, f.wy); f.pitch = 0; } else begin(f, .20); } else if (f.mode === 'plant') f.mode = 'hold';
      if (f.mode === 'hold') { toL(f.wx, f.wy, _a); const d = Math.hypot(_a.x - _c.x, _a.y - _c.y), y = Math.abs(wrap(f.yaw - S.yaw)); if ((d > .055 || y > .42) && other.mode !== 'step') begin(f, .24); }
      if (f.mode === 'step') {
        f.q = Math.min(1, f.q + dt / f.dur); const q = sm(0, 1, f.q), up = Math.sin(PI * f.q); toW(_c.x, _c.y, _a); f.wx = lerp(f.from.x, _a.x, q); f.wy = lerp(f.from.y, _a.y, q); f.yaw = f.yaw + wrap(S.yaw - f.yaw) * Math.min(1, dt * 14); f.z = lerp(f.from.z, floorAt(f.wx, f.wy), q); f.pitch = f.fp * (1 - q) - .30 * up * (1 - f.q);
        if (f.q >= 1) { f.mode = 'hold'; f.pitch = 0; emitStep(f, false); } f.hop = .055 * up;
      } else { f.hop = 0; f.pitch = damp(f.pitch, 0, 16, dt); f.z = damp(f.z, floorAt(f.wx, f.wy), 16, dt); }
      const p = f.pitch + cur[I['hl' + SIDES[i].k]]; toL(f.wx, f.wy, _a); f.yawL = wrap(f.yaw - S.yaw) + f.s * .16; roll(p, ro); f.show = p;
      f.ank.set(_a.x + Math.sin(f.yawL) * ro.f, _a.y - Math.cos(f.yawL) * ro.f, f.z - S.pos.z + ro.u + f.hop); if (f.k < 1) { f.k = Math.min(1, f.k + dt / .14); f.ank.lerp(_b.copy(f.keep), 1 - sm(0, 1, f.k)); } f.near = f.mode === 'step' ? .6 : 1;
    });
  }
  const begin = (f, dur) => { toW(f.ank.x, f.ank.y, _b); const y = f.yawL + S.yaw; roll(f.pitch, ro); f.from.set(_b.x - Math.cos(y) * ro.f, _b.y - Math.sin(y) * ro.f, S.pos.z + f.ank.z - ro.u); f.wx = f.from.x; f.wy = f.from.y; f.yaw = y; f.z = f.from.z; f.fp = f.pitch; f.q = 0; f.dur = dur; f.mode = 'step'; };
  const stepAt = V(), stepData = { pos: stepAt, surface: '', run: false }, emitStep = (f, run) => { stepAt.set(f.wx, f.wy, f.z); stepData.run = run; stepData.yaw = f.yaw + f.s * .1; stepData.side = f.s; ctx.fx?.emit('step', stepData); };

  // 走跑的上身：三组关键姿势按速度混合
  const g3 = (a, b, c) => a * gw[0] + b * gw[1] + c * gw[2], gw = [1, 0, 0];
  function gaitPose(p, v) {
    const j = sm(1.9, 3.1, v), d = sm(3.6, 6.0, v); gw[0] = 1 - j; gw[1] = j * (1 - d); gw[2] = j * d; const amp = v < 1.7 ? lerp(.35, 1, sm(.1, 1.6, v)) : 1, c1 = Math.cos(TAU * ph), s1 = Math.sin(TAU * ph);
    const G = k => g3(WALK[k], JOG[k], DASH[k]), C = (k, x) => g3(cyc(WALK[k], x), cyc(JOG[k], x), cyc(DASH[k], x)), hip = G('hip') * amp, ch = G('chest') * amp, lean = G('lean') * lerp(.5, 1, amp), drop = G('drop') * amp;
    p.set(P0.idle); p[I.hz] = C('hz', ph * 2) * amp; p[I.hx] = G('side') * s1 * amp; p[I.hy] = -lean * .06; p[I.hrx] = lean * .42; p[I.srx] = lean * .34; p[I.crx] = lean * .24 + .02 * Math.sin(TAU * 2 * ph + .6) * amp; p[I.nrx] = -lean * .38; p[I.erx] = -lean * .42 - .018 * Math.sin(TAU * 2 * ph) * amp;
    p[I.hrz] = -hip * c1; p[I.srz] = (hip + ch) * .42 * c1; p[I.crz] = (hip + ch) * .58 * c1; p[I.nrz] = -ch * .45 * c1; p[I.erz] = -ch * .5 * c1; p[I.hry] = -drop * s1; p[I.sry] = drop * .7 * s1; p[I.cry] = drop * .6 * s1; p[I.ery] = -drop * .3 * s1;
    for (const { k, i } of SIDES) { const x = ph + i * .5; p[I['as' + k]] = C('as', x) * amp; p[I['el' + k]] = lerp(.24, C('el', x), amp); p[I['at' + k]] = C('at', x); p[I['ao' + k]] = G('ao'); p[I['wf' + k]] = C('wf', x); p[I['fc' + k]] = lerp(.35, .95, j); p[I['cf' + k]] = C('as', x) * .16 * amp; p[I['cl' + k]] = .05 * j; }
    if (S.wade > .02) { const k = sm(.05, .7, S.wade); for (const a of 'LR') { p[I['ao' + a]] += .55 * k; p[I['el' + a]] = lerp(p[I['el' + a]], .8, k); p[I['cl' + a]] += .12 * k; } p[I.hrx] += .05 * k; }
  }

  // 飞：悬停、滑翔、俯冲三套姿势按速度和俯仰混合，再叠拍翅
  function flyPose(p, dt) {
    const v = S.speed, V3 = Math.hypot(v, S.vz), hov = 1 - sm(1.8, 6.5, v), dv = sm(.30, .85, -S.pitch) * sm(7, 13, V3) * (1 - S.flap), g = sm(1.5, 7, v);
    p.set(P0.glide); mixIn(p, P0.dive, dv); mixIn(p, P0.hover, hov);
    p[I.tilt] = lerp(p[I.tilt], p[I.tilt] - S.pitch, g); p[I.roll] = -S.bank * lerp(.35, 1, g);
    const down = clamp(S.pitch, -1.1, .9) * g; p[I.nrx] += down * .22; p[I.erx] += down * .26; const steer = clamp(-S.bank * .5, -.5, .5); p[I.nrz] += steer * .3; p[I.erz] += steer * .4; p[I.srz] += steer * .15; p[I.sry] += steer * .20;
    // 外侧腿伸、内侧腿微收，像用身体压弯
    p[I.knL] += Math.max(0, -S.bank) * .35; p[I.knR] += Math.max(0, S.bank) * .35; p[I.aoL] += Math.max(0, S.bank) * .25; p[I.aoR] += Math.max(0, -S.bank) * .25;
    // 拍翅：下压快、上提慢；肩先动，翼中、翼尖依次跟上。上提时翼中内收，省力
    const k = Math.max(flapK, hov * .72), rate = lerp(5.6, 10.8, flapK) * lerp(1, .92, hov); flapPh += dt * rate * (k > .03 ? 1 : 0); const th = flapPh + .42 * Math.sin(flapPh), amp = (.10 + .70 * k) * sm(.02, .12, k);
    const a = Math.sin(th), b = Math.sin(th - .75), c = Math.sin(th - 1.45), rising = Math.max(0, Math.cos(th));
    p[I.f1] += a * amp * .92 + amp * .10; p[I.f2] += b * amp * .62; p[I.f3] += c * amp * .72; p[I.s1] += rising * amp * .16; p[I.s2] -= rising * amp * .34; p[I.s3] += rising * amp * .42; p[I.lag] = -Math.cos(th - .5) * amp * .10; p[I.wt] += -Math.cos(th) * amp * .16;
    // 身体跟着翅膀起伏，腿像尾羽一样反向轻摆；滑翔时也有呼吸般的小晃
    p[I.hz] += -b * amp * .055; p[I.crx] += a * amp * .10; p[I.hrx] += -b * amp * .10; p[I.thL] += b * amp * .22; p[I.thR] += Math.sin(th - 1.0) * amp * .22; p[I.knL] += (1 - c) * amp * .16; p[I.knR] += (1 - Math.sin(th - 1.8)) * amp * .16; p[I.asL] += -a * amp * .30; p[I.asR] += -a * amp * .30;
    const o = clock; p[I.f1] += Math.sin(o * 1.3) * .018; p[I.f3] += Math.sin(o * 2.9 + 1) * .022; p[I.thL] += Math.sin(o * 1.7) * .025; p[I.thR] += Math.sin(o * 1.7 + 2) * .025; p[I.roll] += Math.sin(o * .9) * .018 * g;
  }

  function airPose(p) {
    const vz = S.vz, run = sm(2.2, 4.5, S.speed); p.set(P0.apex); mixIn(p, P0.rise, sm(.6, 4.2, vz)); mixIn(p, P0.fall, sm(-1.5, -6.5, vz)); mixIn(p, P0.leap, run * (1 - sm(-3, -8, vz)) * .85);
    if (tAir < .17 && vz > 1) mixIn(p, P0.crouch, 1 - sm(.035, .17, tAir)); // 起跳头两三帧先蹲一下，再弹开
    const f = sm(-8, -18, vz); if (f > 0) { p[I.asL] += Math.sin(clock * 13) * .22 * f; p[I.asR] += Math.sin(clock * 13 + 2) * .22 * f; p[I.thL] += Math.sin(clock * 9) * .2 * f; p[I.thR] -= Math.sin(clock * 9) * .2 * f; }
    p[I.roll] = clamp(S.turn * .05, -.2, .2);
  }

  // 蛙泳一圈：滑行、分水、收手、蹬腿；停住时踩水
  const SW = { as: [2.70, 2.35, 1.15, .75, 1.55, 2.55], ao: [.06, .62, .78, .22, .08, .05], el: [.05, .12, .95, 1.75, 1.05, .20], th: [-.05, -.02, .10, .78, .62, .02], to: [.03, .03, .06, .40, .52, .10], kn: [.10, .12, .45, 1.75, .85, .12], an: [-.85, -.8, -.6, .35, .1, -.75], tilt: [1.16, 1.12, .92, .90, 1.02, 1.14], hz: [-.03, -.01, .05, .055, .01, -.03] };
  function swimPose(p, dt) {
    if (S.state === 'surf') { pronePose(p, dt); return; }
    const m = sm(.25, 1.0, S.speed), t = clock, was = swimPh; swimPh += dt * lerp(.55, .92, sm(.8, 2.3, S.speed)); p.set(P0.tread); if (S.state === 'swim') for (const [at, kind] of [[.27, 'pull'], [.68, 'kick']]) if (Math.floor(swimPh - at) > Math.floor(was - at)) ctx.fx?.emit('stroke', { pos: S.pos, yaw: S.yaw, kind: m > .5 ? kind : 'tread', v: S.speed }); // 划水、蹬腿的那一下带起水花
    const a = Math.sin(t * 3.4), b = Math.cos(t * 3.4);
    p[I.asL] += .22 * a; p[I.asR] += .22 * a; p[I.aoL] += .30 * b; p[I.aoR] += .30 * b; p[I.wfL] += .3 * a; p[I.wfR] += .3 * a; p[I.thL] += .32 * a; p[I.thR] -= .32 * a; p[I.knL] += .40 * b; p[I.knR] -= .40 * b; p[I.hz] += .018 * Math.sin(t * 1.9);
    if (m > 0) { tmp.set(P0.swim); for (const k in SW) { const v = cyc(SW[k], swimPh); if (k in I) tmp[I[k]] = v; else tmp[I[k + 'L']] = tmp[I[k + 'R']] = v; } const up = 1.14 - tmp[I.tilt]; tmp[I.nrx] += up * .5; tmp[I.erx] += up * .5; mixIn(p, tmp, m); }
    if (S.state === 'dive') { const k = 1.52 - p[I.tilt]; p[I.tilt] += k * .9 - S.pitch * .95; p[I.nrx] += k * .3; p[I.erx] += k * .3; } // 水下完全放平，头尾跟着上潜下潜的方向
  }
  // 趴在冲浪板上划水：两臂轮流，从前面插进水里往后推，再从水面上收回来
  let oarPh = 0;
  function pronePose(p, dt) {
    const m = sm(.35, 1.3, S.speed) * (1 - sm(4, 6, S.speed)), was = oarPh; oarPh += dt * (.62 + .16 * S.speed) * (m > .02 ? 1 : 0); p.set(P0.surfProne); p[I.tilt] -= S.pitch; p[I.hz] += .006 * Math.sin(clock * 1.7);
    for (const { k, i, s: sg } of SIDES) { const u = (oarPh + i * .5) % 1, back = u < .58 ? sm(0, .58, u) : 1 - sm(.58, 1, u), over = u < .58 ? 0 : Math.sin(PI * (u - .58) / .42); p[I['as' + k]] = lerp(p[I['as' + k]], lerp(2.55, .35, back), m); p[I['ao' + k]] += (.05 + .55 * over) * m; p[I['el' + k]] = lerp(p[I['el' + k]], .18 + .75 * over, m); p[I.crz] += sg * .10 * Math.cos(TAU * u) * m; if (m > .4 && Math.floor(oarPh + i * .5) > Math.floor(was + i * .5)) ctx.fx?.emit('stroke', { pos: S.pos, yaw: S.yaw, kind: 'pull', v: S.speed }); }
  }
  let bikePh = 0;
  // 冲浪。S.board 由 surf.js 每帧给：板子的朝向 quat、位置 at，两脚踩着几成 plant，其余是各个动作做到几成
  function surfPose(p) {
    const R = S.board, t = clock; p.set(P0.surf); if (!R) return; mixIn(p, P0.surfToe, Math.max(0, R.lean)); mixIn(p, P0.surfHeel, Math.max(0, -R.lean)); mixIn(p, P0.surfLow, Math.max(R.low, R.squat * .8)); mixIn(p, P0.surfAir, R.air); mixIn(p, P0.surfGrab, R.grab); if (R.low > .01 && R.wall < 0) { const q = -R.wall * R.low; p[I.asR] += .42 * q; p[I.aoR] += .10 * q; p[I.elR] -= .42 * q; } // 管里蹲着，后手朝浪面伸开
    const calm = 1 - Math.max(R.air, Math.abs(R.lean)), b = S.bank || 0; p[I.aoL] += (.13 * Math.sin(t * 2.3) - b * .5) * calm; p[I.aoR] += (.12 * Math.sin(t * 1.9 + 1) + b * .5) * calm; p[I.hz] += .012 * Math.sin(t * 3.1); p[I.hx] -= .11 * R.stall; p[I.sry] -= .12 * R.stall; p[I.aoL] += .30 * R.stall; p[I.erz] += R.spin * .25;
    mixIn(p, P0.surfWait, R.wait); if (R.wait > .01) { p[I.erz] += .5 * Math.sin(t * .31) * R.wait; p[I.sry] += .03 * Math.sin(t * .9) * R.wait; }
    // 身子往哪边倒：站着一半随板面、一半往弯里压，跪坐着就跟着板子晃
    _a.copy(AZ).applyQuaternion(R.quat); const x = _a.x * co + _a.y * si, y = -_a.x * si + _a.y * co, k = .5 * R.plant + .9 * R.wait * (1 - R.plant); p[I.tilt] = Math.atan2(-y, _a.z) * k + .30 * R.lean * (1 - R.air); p[I.roll] = Math.atan2(x, _a.z) * k;
    mixIn(p, P0.surfFall, R.wipe); if (R.wipe > .01) { p[I.roll] += Math.sin(t * 5) * .5 * R.wipe; p[I.asL] += Math.sin(t * 9) * .4 * R.wipe; p[I.asR] += Math.sin(t * 9 + 2) * .4 * R.wipe; }
  }
  // 两脚踩在板子的什么地方（板子坐标：板头朝 −Y，脚尖朝 −X），脚尖往板头偏多少
  const PLANK = [{ p: V(.045, -.30, .004), a: -1.02 }, { p: V(.045, .33, .004), a: -1.50 }], plankFoot = (i, out) => { const q = PLANK[i]; out.copy(q.p); out.z += ANK; out.applyQuaternion(S.board.quat).add(S.board.at).sub(group.position); return out.set(out.x * co + out.y * si, -out.x * si + out.y * co, out.z); };

  // 骑马。S.ride 由 horses.js 每帧给：phase 步子走到哪，trot、run 小跑和奔跑各占几成，up 上马的进度（1 是坐稳了），side 从哪一侧上
  function ridePose(p) {
    const R = S.ride; p.set(P0.ride); if (!R) return; const a = R.phase * TAU, sway = Math.sin(a) * R.walk;
    p[I.hz] += R.trot * .026 * Math.max(0, Math.sin(a * 2)) + R.run * (.014 + .012 * Math.sin(a + 2.4)); // 小跑随着步子起坐，奔跑时略离鞍
    p[I.hrx] += R.run * .30 - R.pitch * .55 + R.trot * .06; p[I.srx] += R.run * .16; p[I.crx] += R.run * .08 + .03 * Math.sin(a * 2) * R.trot; p[I.nrx] -= R.run * .16; p[I.erx] -= R.run * .24 - R.pitch * .3; p[I.hry] = sway * .05; p[I.sry] = -sway * .06; p[I.roll] = clamp(-S.turn * .06 * Math.min(1, S.speed / 5), -.16, .16);
    { const j = R.leap || 0; p[I.hz] += .065 * j; p[I.hrx] += .34 * j; p[I.srx] += .14 * j; p[I.nrx] -= .14 * j; p[I.erx] -= .24 * j; } // 腾空时离鞍前倾，跟着马走
    p[I.crz] += clamp(S.turn * .10, -.2, .2); p[I.erz] += clamp(S.turn * .20, -.45, .45);
    if (R.up < 1) { const k = 1 - sm(.62, 1, R.up), far = R.side > 0 ? 'R' : 'L', swing = Math.sin(PI * clamp((R.up - .34) / .56, 0, 1)); mixIn(p, P0.vault, k); p[I['to' + far]] += 1.05 * swing; p[I['th' + far]] -= .55 * swing; p[I['kn' + far]] += .25 * swing; }
  }

  function sitPose(p) {
    p.set(S.low ? P0.kneel : P0.sit); const t = clock; p[I.sry] += Math.sin(t * .37) * .025; p[I.cry] += Math.sin(t * .37 + .4) * .02; p[I.erz] += .24 * Math.sin(t * .29) * sm(-.2, .7, Math.sin(t * .113)); p[I.erx] += .05 * Math.sin(t * .41);
    if (S.low) return; const k = sm(.1, .8, Math.sin(t * .21 + 1)); p[I.knL] -= (.16 + .16 * Math.sin(t * 2.6)) * k; p[I.knR] -= (.16 - .16 * Math.sin(t * 2.6)) * k; // 不时晃晃腿
  }

  // ---------------------------------------------------------------- 每帧
  function update(dt, s) {
    if (s) S = s; dt = Math.min(Math.max(dt, 0), .1); clock += dt; R.hTime.value += dt; soakStep(dt);
    const { pos } = S, v = Math.abs(S.speed), spin = wrap(S.yaw - (lastYaw ?? S.yaw)); lastYaw = S.yaw; if (Math.abs(spin) > .5) yOff -= spin; /* 坐下时朝向突然换了：转过去，不是一帧跳过去 */ yOff = wrap(yOff) * Math.exp(-dt * 8.5); const moved = last.distanceTo(pos), jump = moved > 3; if (!jump && moved > .45 + Math.hypot(v, S.vz) * dt * 2.5) off.add(last).sub(pos); last.copy(pos); if (jump) { off.set(0, 0, 0); for (const f of feet) f.first = true; moving = false; yOff = 0; } /* 整个人换了地方，脚也要重新落地：留在旧处的脚会把髋拽到地下，高差大时算出 NaN，裙子头发从此不见 */ off.multiplyScalar(Math.exp(-dt * 8.5)); // 坐下、起身时位置会突然挪一截：先留在原地，再滑过去
    // 状态权重
    if (S.state !== prev) {
      if (S.state === 'air') { tAir = 0; } if (S.state === 'fly') { tFly = 0; } if (prev === 'fly') tOff = 0;
      if (S.state === 'ground' && (prev === 'air' || prev === 'fly')) { const k = clamp(Math.max(-fallV, 0), 0, 12); dipV -= .30 + k * .48; for (const f of feet) { f.first = true; } moving = false; }
      if (prev === 'sit' || S.state === 'sit') for (const f of feet) f.first = true; prev = S.state;
    }
    fallV = S.vz; tAir += dt; tFly += dt; tOff += dt; const rate = { ground: tOff < .5 ? 9 : 16, air: 15, fly: 8.5, swim: 6, sit: 7, surf: 9, drive: 8, ride: 9 }, now = posing(S); let sum = 0;
    for (const k in w) { w[k] = damp(w[k], now === k ? 1 : 0, rate[now] || 10, dt); sum += w[k]; } for (const k in w) w[k] /= sum;
    grounded = damp(grounded, S.state === 'ground' ? 1 : 0, S.state === 'ground' ? 20 : S.state === 'air' && tAir < .10 ? 4 : 15, dt); if (jump) for (const k in w) w[k] = now === k ? 1 : 0;

    // 上下台阶：身体高度缓一缓，脚照样踩实
    if (lastZ !== null && S.state === 'ground' && !jump) { const dz = pos.z - lastZ; if (Math.abs(dz) > .02 + v * dt * .5) zoff -= dz; } lastZ = pos.z; zoff = clamp(damp(zoff, 0, 11, dt), -.32, .32);
    // 加减速的惯性：起步前倾、急停后仰；落地下沉再弹回
    if (dt > 0) { const a = clamp((v - v0) / dt, -22, 22); v0 = v; leanV += ((S.state === 'ground' ? a * .0155 : 0) - leanA) * 170 * dt - leanV * 15 * dt; leanA = clamp(leanA + leanV * dt, -.30, .30); dipV += (-dip * 165 - dipV * 16) * dt; dip = clamp(dip + dipV * dt, -.27, .05); }
    turnS = damp(turnS, clamp(S.turn, -4, 4), 7, dt); spd = damp(spd, v, 9, dt); flapK = damp(flapK, S.state === 'fly' ? Math.max(S.flap, tFly < .7 ? 1 - sm(.35, .7, tFly) : 0) : 0, 7, dt);

    group.position.copy(pos).add(off); group.position.z += Math.min(.16, off.length() * .35); group.rotation.z = S.yaw + PI / 2 + yOff + (S.stance || 0); co = Math.cos(group.rotation.z); si = Math.sin(group.rotation.z);
    // 步态相位；坡越陡步子越碎
    if (S.state === 'ground' && v > .5) { const e = .35, hx_ = Math.cos(S.yaw) * e, hy_ = Math.sin(S.yaw) * e, g_ = clamp(Math.abs(floorAt(pos.x + hx_, pos.y + hy_) - floorAt(pos.x - hx_, pos.y - hy_)) / (2 * e), 0, .7); steep = damp(steep, g_, 6, dt); } else steep = damp(steep, 0, 6, dt);
    const go = S.state === 'ground' && v > .14, gv = Math.max(v, .25), cad = tab(SPEEDS, CADENCE, gv) * lerp(1, .8, S.wade) * (1 + .55 * steep), duty = tab(SPEEDS, DUTY, gv), r = sm(1.9, 3.1, v), T = 2 / cad, ST = gv * duty * T;
    if (go && !moving) { const run = feet.some(f => f.first), back = toL(feet[0].wx, feet[0].wy, _a).y > toL(feet[1].wx, feet[1].wy, _b).y ? 0 : 1; const base = run ? 0 : .5 + .5 * duty; ph = (base + (back ? .5 : 0)) % 1; moving = true; } if (!go) moving = false;
    if (go) ph = (ph + dt / T) % 1;

    // 1) 各状态的姿势
    still = damp(still, go || S.state !== 'ground' ? 0 : 1, go ? 13 : 7, dt); cur.fill(0); let used = 0; const add = (q, k) => { for (let i = 0; i < NC; i++) cur[i] += q[i] * k; used += k; };
    if (w.ground > .002) { gaitPose(part, Math.max(v, lerp(0, spd, .8))); idlePose(tmp); mixIn(part, tmp, still); add(part, w.ground); }
    if (w.air > .002) { airPose(part); add(part, w.air); } if (w.fly > .002) { flyPose(part, dt); add(part, w.fly); } if (w.swim > .002) { swimPose(part, dt); add(part, w.swim); } if (w.sit > .002) { sitPose(part); add(part, w.sit); } if (w.surf > .002) { surfPose(part); add(part, w.surf); } if (w.drive > .002 && S.rideKind === 'bus') { sitPose(part); add(part, w.drive); } /* 坐公交：手放在腿上 */ else if (w.drive > .002) { part.set(S.rideKind === 'bike' ? P0.bike : P0.drive); const k = clamp(S.turn, -1.2, 1.2) * .16; part[I.asL] -= k; part[I.asR] += k; part[I.crz] += k * .3; if (S.rideKind === 'bike' && S.engine === 0 && S.speed > .3) { bikePh += dt * S.speed * 1.5; const u = Math.sin(bikePh) * .34; part[I.thL] += u; part[I.thR] -= u; part[I.knL] += u * 1.1; part[I.knR] -= u * 1.1; } add(part, w.drive); } if (w.ride > .002) { ridePose(part); add(part, w.ride); }
    if (used > 0) for (let i = 0; i < NC; i++) cur[i] /= used;
    if (tOff < .5 && w.ground + w.air > .2) mixIn(cur, P0.flare, sm(0, .10, tOff) * (1 - sm(.20, .5, tOff)) * (S.state === 'ground' ? .75 : .25)); // 收翼前先把翅膀向后上方一兜
    seek(dt); actions(dt, v); if (strain > .001) { const tall = sm(1.08, 1.28, aimZ), k = strain * w.ground * (1 - .85 * tall), t = strain * w.ground * tall; /* 够不着：低处、平处往前探，高处踮脚、送肩 */ cur[I.hz] += .055 * t; cur[I.hlL] -= .75 * t; cur[I.hlR] -= .75 * t; cur[I.clR] += .45 * t; cur[I.cry] += .10 * t; cur[I.hrx] += .55 * k; cur[I.srx] += .45 * k; cur[I.crx] += .30 * k; cur[I.nrx] -= .35 * k; cur[I.erx] -= .30 * k; }
    // 呼吸、惯性、转弯内倾
    const br = Math.sin(clock * lerp(1.9, 3.6, sm(1, 5, spd))), gk = w.ground; cur[I.crx] -= .016 * br; cur[I.clL] += .014 * br; cur[I.clR] += .014 * br; cur[I.hz] += .0022 * br * still + zoff * gk + dip * gk; cur[I.hrx] += (leanA * .55 - dip * 1.15) * gk; cur[I.srx] += (leanA * .40 - dip * .75) * gk; cur[I.crx] += leanA * .15 * gk; cur[I.erx] -= (leanA * .5 - dip * 1.1) * gk; cur[I.asL] += (leanA * .9 + dip * 1.4) * gk; cur[I.asR] += (leanA * .9 + dip * 1.4) * gk; cur[I.aoL] -= dip * 1.5 * gk; cur[I.aoR] -= dip * 1.5 * gk;
    const bend = clamp(turnS * (.018 + .024 * Math.min(spd, 6)), -.30, .30) * gk; cur[I.roll] += bend; cur[I.erz] += clamp(turnS * .09, -.30, .30) * gk; cur[I.crz] += clamp(turnS * .04, -.14, .14) * gk; cur[I.ery] -= bend * .5;
    look(dt); wings(dt);

    // 2) 躯干
    const c = cur; qT.setFromAxisAngle(AY, c[I.roll]).multiply(_q.setFromAxisAngle(AX, c[I.tilt])); euler(_r, c[I.hrx], c[I.hry], c[I.hrz]); qH.copy(qT).multiply(_r);
    const rollGround = w.ground, pv = c[I.pvz] * (1 - rollGround); hips.set(c[I.hx], c[I.hy], HIPZ + c[I.hz] - pv).applyQuaternion(qT); hips.z += pv;

    // 3) 双脚：先定落点，再决定髋能抬多高，最后反解膝盖
    if (S.state === 'ground') { if (go) gaitFeet(dt, gv, r, sm(3.5, 6.2, v), duty, ST); else idleFeet(dt); } else for (const f of feet) f.first = true;
    let top = 1e9;
    if (grounded > .02) for (const { hip, i } of SIDES) { const f = feet[i]; _a.copy(hip).applyQuaternion(qH); const dx = f.ank.x - (hips.x + _a.x), dy = f.ank.y - (hips.y + _a.y), L = (L1 + L2) * lerp(.991, .9968, still), h = f.ank.z + Math.sqrt(Math.max(L * L - dx * dx - dy * dy, .02)) - _a.z; if (f.near > .01) { const m = lerp(hips.z + .1, h, f.near); top = top > 1e8 ? m : -Math.log(Math.exp(-m * 60) + Math.exp(-top * 60)) / 60; } }
    if (top < 1e8) { let drop = Math.max(0, Math.log(1 + Math.exp((hips.z - top) * 70)) / 70); if (drop > .055) drop = .055 + (drop - .055) * .30; hips.z -= drop * grounded; } // 坡上后腿会把髋拽得很低：超出的部分只跟三成，后脚提前离地，身体不颠
    const plank = S.board && S.state === 'surf' ? w.surf * S.board.plant : 0; if (plank > .01) for (const { hip, i } of SIDES) { _a.copy(hip).applyQuaternion(qH); plankFoot(i, _b); const dx = _b.x - hips.x - _a.x, dy = _b.y - hips.y - _a.y, L = (L1 + L2) * .985, h = _b.z + Math.sqrt(Math.max(L * L - dx * dx - dy * dy, .01)) - _a.z; if (hips.z > h) hips.z = lerp(hips.z, h, plank); } // 板子斜的时候，髋低到两条腿都够得着
    B.hips.position.copy(hips); B.hips.quaternion.copy(qH);
    for (const L of SIDES) {
      const { k, s: sg, i } = L, f = feet[i]; H.copy(L.hip).applyQuaternion(qH).add(hips);
      qK.setFromAxisAngle(AX, -c[I['th' + k]]).multiply(_q.setFromAxisAngle(AY, -sg * c[I['to' + k]])).multiply(_q.setFromAxisAngle(AZ, sg * c[I['tw' + k]])).premultiply(qH);
      pole.copy(AY).negate().applyQuaternion(qK); A.set(0, 0, -L1).applyQuaternion(qK).add(H); qK.multiply(_q.setFromAxisAngle(AX, c[I['kn' + k]])); A.add(_a.set(0, 0, -L2).applyQuaternion(qK)); qF.copy(qK).multiply(_q.setFromAxisAngle(AX, -c[I['an' + k]])); let toe = c[I['tb' + k]];
      if (grounded > .001) {
        const y = f.yawL, p = f.mode === 'hold' || f.mode === 'step' ? f.show : f.pitch; slope(f, dt); _r.setFromAxisAngle(AZ, y).multiply(_q.setFromAxisAngle(AX, -p)).premultiply(_s.setFromUnitVectors(AZ, f.n));
        A.lerp(f.ank, grounded); qF.slerp(_r, grounded); _b.set(Math.sin(y * .6) + sg * .05, -Math.cos(y * .6), 0).lerp(_c.copy(AY).negate().applyQuaternion(qH), .45); pole.lerp(_b.normalize(), grounded); const J = f.ank.z - (f.mode === 'swing' ? clamp(f.gz, -.5, .5) : f.z - S.pos.z) + (JOINT - ANK) * Math.cos(p) + BALL * Math.sin(p), flex = .374 - Math.asin(clamp(J / TOE, -1, 1)) - p; /* 脚趾至少弯这么多，靴尖才不会戳进地里 */ toe = lerp(toe, clamp(Math.max(flex, f.mode === 'swing' ? Math.min(.25, -p * .2) : -p), 0, 1.15), grounded);
      }
      if (S.feet && w.ride > .01) { const q = S.feet[i], k = w.ride * q.k; toL(q.p.x, q.p.y, _a); _a.z = q.p.z - S.pos.z + ANK; A.lerp(_a, k); qF.slerp(_r.setFromAxisAngle(AZ, sg * .22).multiply(_q.setFromAxisAngle(AX, -.16)), k); pole.lerp(_b.set(sg * .55, -.85, .15).normalize(), k); toe *= 1 - k; }
      if (plank > .01) { plankFoot(i, _a); A.lerp(_a, plank); _r.setFromAxisAngle(AZ, -group.rotation.z).multiply(S.board.quat).multiply(_q.setFromAxisAngle(AZ, PLANK[i].a)); qF.slerp(_r, plank); pole.lerp(_b.set(0, -1, 0).applyQuaternion(_r).addScaledVector(AX, sg * .35).normalize(), plank); toe *= 1 - plank; }
      _n.copy(A).sub(H); const d = clamp(_n.length(), .13, L1 + L2 - .0015); _n.normalize(); pole.addScaledVector(_n, -pole.dot(_n)).normalize(); const ca = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1), sa = Math.sqrt(1 - ca * ca);
      _z.copy(_n).multiplyScalar(-ca).addScaledVector(pole, -sa); _y.copy(pole).multiplyScalar(-ca).addScaledVector(_n, sa); _x.crossVectors(_y, _z); qT.setFromRotationMatrix(_m.makeBasis(_x, _y, _z)); K.copy(H).addScaledVector(_z, -L1); // 大腿：Z 轴沿骨头向上，Y 轴朝后
      _a.copy(_n).multiplyScalar(d).add(H); _z.copy(K).sub(_a).normalize(); _y.crossVectors(_z, _x); qK.setFromRotationMatrix(_m.makeBasis(_x, _y, _z));
      L.thigh.quaternion.copy(_q.copy(qH).invert().multiply(qT)); L.shin.quaternion.copy(_q.copy(qT).invert().multiply(qK)); L.foot.quaternion.copy(_q.copy(qK).invert().multiply(qF)); L.toe.quaternion.setFromAxisAngle(AX, -toe); L.knee = (L.knee || V()).copy(K); L.ank.copy(_a); L.H = (L.H || V()).copy(H);
    }

    // 4) 脊柱、头、手臂、翅膀
    euler(B.spine.quaternion, c[I.srx], c[I.sry], c[I.srz]); euler(B.chest.quaternion, c[I.crx], c[I.cry], c[I.crz]); euler(B.neck.quaternion, c[I.nrx], c[I.nry], c[I.nrz]); euler(B.head.quaternion, c[I.erx], c[I.ery], c[I.erz]);
    for (const { k, s: sg, C, Ci, clav, arm, fore, hand, fing } of SIDES) {
      const g = n => c[I[n + k]]; clav.quaternion.setFromAxisAngle(AY, -sg * (g('cl') + Math.max(0, g('as') - 1.5) * .16 + Math.max(0, g('ao') - .9) * .2)).multiply(_q.setFromAxisAngle(AZ, -sg * g('cf')));
      arm.quaternion.setFromAxisAngle(AX, -g('as')).multiply(_q.setFromAxisAngle(AY, -sg * g('ao'))).multiply(_q.setFromAxisAngle(AZ, -sg * g('at'))).multiply(C);
      fore.quaternion.copy(Ci).multiply(_q.setFromAxisAngle(AX, -g('el'))).multiply(_q.setFromAxisAngle(AZ, -sg * g('ft'))).multiply(C); hand.quaternion.copy(Ci).multiply(_q.setFromAxisAngle(AY, sg * g('wf'))).multiply(_q.setFromAxisAngle(AX, -g('ws'))).multiply(C); fing.quaternion.copy(Ci).multiply(_q.setFromAxisAngle(AY, sg * g('fc'))).multiply(C);
    }
    sk.group.updateMatrixWorld(true); group.updateMatrixWorld(true); let held = false; for (const L of SIDES) if (grips[L.i].w > .004) { reach(L, grips[L.i]); held = true; } if (held) sk.group.updateMatrixWorld(true); // 手落到实处
    soft(dt, jump);
    emotion(dt);
  }

  // 坡面法线：脚跟、脚掌两处高差定俯仰，左右定侧倾；抬脚时回平
  function slope(f, dt) {
    let gx_ = 0, gy_ = 0; if (f.mode !== 'swing' && f.mode !== 'step') { const y = f.yaw, cx = Math.cos(y), cy = Math.sin(y), e = .07; gx_ = (floorAt(f.wx + cx * e, f.wy + cy * e) - floorAt(f.wx - cx * e, f.wy - cy * e)) / (2 * e); gy_ = (floorAt(f.wx - cy * .04, f.wy + cx * .04) - floorAt(f.wx + cy * .04, f.wy - cx * .04)) / .08; gx_ = clamp(gx_, -.7, .7); gy_ = clamp(gy_, -.5, .5); }
    const y = f.yawL, fx = Math.sin(y), fy = -Math.cos(y), lx = Math.cos(y), ly = Math.sin(y); _a.set(-(fx * gx_ + lx * gy_), -(fy * gx_ + ly * gy_), 1).normalize(); f.n.lerp(_a, 1 - Math.exp(-22 * dt)).normalize();
  }

  function idlePose(p) { p.set(P0.idle); const t = clock; p[I.hx] = .010 * Math.sin(t * .43); p[I.hry] = -.030 * Math.sin(t * .43); p[I.sry] = .034 * Math.sin(t * .43); p[I.crz] = .02 * Math.sin(t * .31); p[I.erz] = .05 * Math.sin(t * .27 + 1); p[I.erx] = .02 * Math.sin(t * .39); p[I.asL] += .02 * Math.sin(t * .9); p[I.asR] += .02 * Math.sin(t * .9 + 1); p[I.elL] += .03 * Math.sin(t * .7); }

  // ---------------------------------------------------------------- 手落到实处
  // 每只手一个去处：p 手掌要贴住的点，n 那块表面朝外的方向，f 手指指向，curl 手指弯多少，w 伸出去几成。来源有两个：S.action.touch（摸、握、击掌）和 S.hands（牵着缰绳、抓板沿）
  const grips = SIDES.map(() => ({ w: 0, p: V(), n: V(0, 0, 1), f: V(0, -1, 0), curl: .2, on: false, err: 0 })), ARM1 = at['fore.L'].distanceTo(at['arm.L']), ARM2 = at['hand.L'].distanceTo(at['fore.L']), PALM = .052, THICK = .016;
  let strain = 0, told = null; const gS = V(), gW = V(), gD = V(), gE = V(), gP = V(), gX = V(), gZ = V(), gN = V(), q1 = Q(), q2 = Q(), q3 = Q(), q4 = Q(), q5 = Q(), frameOf = (out, X, Z) => { _y.crossVectors(Z, X); return out.setFromRotationMatrix(_m.makeBasis(X, _y, Z)); };
  function seek(dt) {
    const A_ = S.state === 'ground' && S.action?.touch ? S.action : null, t = A_ && A_.touch(A_.t); if (t) aimZ = lerp(aimZ, t.p.z - S.pos.z, told === A_ ? 1 - Math.exp(-8 * dt) : 1); else if (A_ && told !== A_) aimZ = A_.at.z - S.pos.z; if (A_) told = A_;
    for (const L of SIDES) {
      const g = grips[L.i], q = S.state === 'ride' || S.state === 'surf' ? S.hands?.[L.i] : L.i === 1 ? t : null; let on = false;
      if (q) { on = S.state === 'ride' || S.state === 'surf' || (A_.t < A_.dur - .34 && gS.setFromMatrixPosition(L.arm.matrixWorld).distanceTo(q.p) < ARM1 + ARM2 + .26); if (on) { g.p.copy(q.p); g.n.copy(q.n); if (q.f) g.f.copy(q.f); else g.f.set(q.p.x - S.pos.x, q.p.y - S.pos.y, 0).normalize(); g.curl = q.curl ?? .2; } }
      g.w = damp(g.w, on ? 1 : 0, on ? 9 : 7, dt); if (!on && g.w < .01) g.w = 0; const firm = on && g.w > .86; if (firm && !g.on && A_) ctx.fx?.emit('touch', { action: A_, pos: g.p }); g.on = firm;
    }
    const g = grips[1]; strain = A_ && g.w > .2 ? clamp(strain + (g.over > 0 ? g.over * 14 : -.35) * dt, 0, 1) : damp(strain, 0, 6, dt);
  }
  // 两段反解：肩 → 肘 → 腕。先由掌心推回手腕，再解肘，手腕的扭转分一多半给小臂
  function reach({ s: sg, C, Ci, clav, arm, fore, hand, fing }, g) {
    gS.setFromMatrixPosition(arm.matrixWorld); gZ.copy(g.f).addScaledVector(g.n, -g.f.dot(g.n)); if (gZ.lengthSq() < 1e-4) gZ.set(0, 0, 1).addScaledVector(g.n, -g.n.z); gZ.normalize();
    gW.copy(g.p).addScaledVector(g.n, THICK).addScaledVector(gZ, -PALM); gD.copy(gW).sub(gS); const len = gD.length(), most = ARM1 + ARM2 - .003, d = clamp(len, .10, most); g.over = len - most; gD.divideScalar(len || 1);
    gP.set(co * sg * .55 - si * .35, si * sg * .55 + co * .35, -1); gP.addScaledVector(gD, -gP.dot(gD)); if (gP.lengthSq() < 1e-4) gP.set(co * sg, si * sg, 0); gP.normalize(); // 肘往下、往外、略往后
    const ca = clamp((ARM1 * ARM1 + d * d - ARM2 * ARM2) / (2 * ARM1 * d), -1, 1), sa = Math.sqrt(1 - ca * ca); gX.crossVectors(gD, gP); gE.copy(gD).multiplyScalar(ca).addScaledVector(gP, sa); gN.copy(gD).multiplyScalar(d).addScaledVector(gE, -ARM1).normalize();
    frameOf(q1, gX, gE.negate()); frameOf(q2, gX, gN.negate()); frameOf(q3, _a.copy(g.n).multiplyScalar(sg), _b.copy(gZ).negate());
    q4.copy(q2).invert().multiply(q3); q2.multiply(q5.setFromAxisAngle(AZ, clamp(wrap(2 * Math.atan2(q4.z, q4.w)) * .6, -1.3, 1.3))); q1.multiply(C); q2.multiply(C); q3.multiply(C);
    clav.getWorldQuaternion(q4); const k = sm(0, 1, g.w); arm.quaternion.slerp(q4.invert().multiply(q1), k); fore.quaternion.slerp(q4.copy(q1).invert().multiply(q2), k); hand.quaternion.slerp(q4.copy(q2).invert().multiply(q3), k); fing.quaternion.slerp(q4.copy(Ci).multiply(q5.setFromAxisAngle(AY, sg * g.curl)).multiply(C), k);
  }

  // 交互动作与待机小动作
  function actions(dt, v) {
    let a = S.action && ACTS[S.action.name] ? S.action : null;
    if (a) { if (!act || act.src !== a) act = { src: a, def: ACTS[a.name], t: a.t || 0, dur: a.dur || ACTS[a.name].dur, w: act ? act.w : 0 }; act.t = a.t ?? act.t + dt; act.dur = a.dur || act.def.dur; idle = null; idleT = 0; }
    else if (act && act.src) { act.t += dt; if (act.t >= act.dur || !S.action) act.src = null; }
    // 站着没事做，过几秒来一个小动作；一动就收
    const free = S.state === 'ground' && v < .12 && !act?.src && S.wade < .2; idleT = free ? idleT + dt : 0; if (free && !idle && idleT > idleNext && !S.lookAt) { idle = { def: ACTS[IDLES[Math.floor(rnd() * IDLES.length)]], t: 0 }; idleNext = 5 + rnd() * 5; } if (idle) { idle.t += dt; if (!free) idle.out = (idle.out || 0) + dt / .22; if (idle.t >= idle.def.dur || idle.out >= 1) { idle = null; idleT = 0; } }
    for (const q of [idle, act]) { if (!q) continue; const { def } = q, D = q === act ? q.dur : def.dur, u = clamp(q.t / D, 0, 1), fade = Math.min(.30, D * .28) / D; let e = def.env ? key(def.env[0], def.env[1], u) : sm(0, fade, u) * (1 - sm(1 - fade, 1, u)); if (q.out) e *= 1 - sm(0, 1, q.out); if (q === act) { q.w = damp(q.w, q.src ? 1 : 0, q.src ? 30 : 12, dt); e = clamp(e, 0, 1.05) * (q.src || q.w > .02 ? Math.max(q.w, q.src ? 1 : 0) : 0); }
      tmp.set(def.p); def.f(tmp, u, q.t); const st = S.state === 'ground' ? 1 : 0, body = def.full ? e * (1 - sm(.3, 1.2, v)) * st : 0; for (let i = 0; i < NC; i++) if (UPPER[i]) cur[i] += (tmp[i] - cur[i]) * e; else if (body > 0 && i !== I.pvz && !(i >= I.fold)) cur[i] += (tmp[i] - cur[i]) * body; }
    if (act && !act.src && act.w < .02) act = null; actW = act ? act.w : 0;
  }

  // 头颈跟着目标看；没有目标时目光偶尔游移
  function look(dt) {
    const eye = S.lookAt || (S.action?.touch && S.action.at); let y = 0, p = 0; if (eye && w.fly < .5) { toL(eye.x, eye.y, _a); const d = Math.hypot(_a.x, _a.y), a = Math.atan2(_a.x, -_a.y); if (Math.abs(a) < 2.0) { y = clamp(a, -1.15, 1.15); p = clamp(-Math.atan2(eye.z - S.pos.z - 1.26, Math.max(d, .3)), -.55, .60); } }
    lookY = damp(lookY, y, 6, dt); lookP = damp(lookP, p, 6, dt); const c = cur, k = 1 - .6 * actW; c[I.nrz] += lookY * .38 * k; c[I.erz] += lookY * .50 * k; c[I.crz] += lookY * .10 * k; c[I.nrx] += lookP * .35 * k; c[I.erx] += lookP * .55 * k; c[I.erz] = clamp(c[I.erz], -.85, .85); c[I.nrz] = clamp(c[I.nrz], -.6, .6);
    gazeAt -= dt; if (gazeAt < 0) { gazeAt = .8 + rnd() * 2.6; gx = (rnd() - .5) * .34; gy = (rnd() - .5) * .16; if (rnd() < .45) gx = gy = 0; } U.hGaze.value.x = damp(U.hGaze.value.x, gx + lookY * .22 + clamp(turnS * .06, -.2, .2), 18, dt); U.hGaze.value.y = damp(U.hGaze.value.y, gy - lookP * .2, 18, dt);
  }

  // 风翼。fold 用弹簧推：弹开约 0.35 秒并略微过冲，收起慢一点、不回弹
  function wings(dt) {
    const want = S.state === 'fly' ? 0 : tOff < .16 ? 0 : 1, open = want < .5; if (dt > 0) { const n = Math.ceil(dt / .008), h = dt / n, k = open ? 260 : 120, d = open ? 20 : 21; for (let i = 0; i < n; i++) { foldV += ((want - foldX) * k - foldV * d) * h; foldX += foldV * h; } } if (foldX > 1.02) { foldX = 1.02; foldV = 0; }
    const c = cur, f0 = clamp(foldX + (S.state === 'fly' ? c[I.fold] : 0) * (1 - foldX), -.08, 1.02), e1 = clamp(f0 * 1.15 - .15, -.05, 1), e2 = clamp(f0 * 1.05, -.06, 1), e3 = clamp(f0 * 1.0, -.08, 1), o = 1 - clamp(f0, 0, 1), bob = clamp(-dipV * .05, -.10, .16) * (1 - o), shut = sm(.25, .95, f0);
    for (const { s, w: [a, b, d], sa, sb } of SIDES) {
      const bank = S.state === 'fly' ? clamp(S.bank * s, -1, 1) : 0, sweep = Math.max(0, bank) * .16; // 压弯时内侧翼略收
      a.quaternion.setFromAxisAngle(AX, c[I.wt] * o + .10 * shut).multiply(_q.setFromAxisAngle(AZ, s * ((c[I.f1]) * o + .10 * shut + bob))).multiply(_q.setFromAxisAngle(AY, s * ((c[I.s1] + sweep) * o + e1 * 1.80)));
      b.quaternion.setFromAxisAngle(AZ, s * c[I.f2] * o).multiply(_q.setFromAxisAngle(AY, s * ((c[I.s2] - sweep * .5) * o - e2 * 3.24))); d.quaternion.setFromAxisAngle(AZ, s * c[I.f3] * o).multiply(_q.setFromAxisAngle(AY, s * (c[I.s3] * o + e3 * 2.81)));
      a.position.copy(a.userData.rest.p); a.position.x += s * .012 * shut; a.position.y += .012 * shut; b.position.copy(b.userData.rest.p); b.position.y += .030 * shut; d.position.copy(d.userData.rest.p); d.position.y += .030 * shut;
for (let j = 0; j < 3; j++) for (const [bone, z] of [[sa[j], 1], [sb[j], -1]]) { const { p, q } = bone.userData.rest; bone.position.copy(p); bone.position.y += z * .006 * Math.sin(PI * shut) + z * .002 * shut; bone.scale.set(1, 1, lerp(1, .03, shut)); bone.quaternion.copy(q).multiply(_q.setFromAxisAngle(AX, -(c[I.lag] * (1 + j * .5) * 2.4 + .05 * sm(4, 14, S.speed)) * o)); }
    }
    const roll_ = rolled = sm(.55, .96, shut); shut0.value = lerp(.9, .1, roll_); R.hRoll.value = roll_; for (const m of ribs) m.visible = own && shut < .9; for (const m of sails) m.visible = own && shut < .985; for (const m of bundle) m.visible = own && roll_ > .01; const fast = Math.hypot(S.speed, S.vz) * w.fly; R.hFlut.value.set((.004 + .010 * sm(6, 26, fast) + .008 * flapK) * o, 7); R.hTime.value += dt * sm(3, 25, fast) * 3.2;
  }

  // ---------------------------------------------------------------- 软件：每个质点受重力、相对风、回形力，再做长度约束和碰撞
  const Mi = new THREE.Matrix4(), hc = V(), kL = V(), kR = V(), aL = V(), aR = V(), hL = V(), hR = V();
  function soft(dt, jump) {
    if (jump) for (const q of strands) q.reset(q.frame.matrixWorld);
    const a = S.pos.x * wind.dir.value.x + S.pos.y * wind.dir.value.y, t = wind.time.value, gust = .5 + .5 * Math.sin(a * .045 - t * .9), pw = (ctx.parts?.indoor?.now ? .3 : wind.power.value) /* 屋里没有风，围巾和头发只微微动 */ * (.35 + 1.45 * gust) * (w.swim > .5 ? .3 : 1); air.set(wind.dir.value.x * pw, wind.dir.value.y * pw, 0);
    const seat = w.sit > .5 ? S.pos.z + (S.low ? .10 : .432) : S.state === 'surf' && S.board && S.board.wipe < .3 && !S.up ? S.board.at.z + (S.board.wait > .5 ? .12 : .035) : -1e9, floor = S.pos.z + .02; for (const [L, h, k, n] of [[SIDES[0], hL, kL, aL], [SIDES[1], hR, kR, aR]]) { h.copy(L.H).applyMatrix4(group.matrixWorld); k.copy(L.knee).applyMatrix4(group.matrixWorld); n.copy(L.ank).applyMatrix4(group.matrixWorld); }
    B.hips.getWorldQuaternion(qW); const n = Math.max(1, Math.ceil(dt / .0085)), h = dt / n;
    for (const q of strands) { q.from = (q.from || V()).copy(q.p[0]); q.to = (q.to || V()).copy(q.rest[0]).applyMatrix4(q.frame.matrixWorld); for (let i = 1; i < q.n; i++) q.goal[i].copy(q.rest[i]).applyMatrix4(q.frame.matrixWorld).sub(q.to); _d.setFromMatrixColumn(q.frame.matrixWorld, 2); (q.up = q.up || V()).copy(_d); }
    if (dt > 0) for (let it = 0; it < n; it++) {
      const f = (it + 1) / n;
      for (const q of strands) {
        q.p[0].copy(q.from).lerp(q.to, f); q.lag.copy(q.to).sub(q.p[0]);
        for (let i = 1; i < q.n; i++) {
          const p = q.p[i], v = q.v[i], prev_ = q.old || (q.old = q.p.map(() => V())); prev_[i].copy(p); _a.copy(air).sub(v); const sp = _a.length(); // 相对风
          v.addScaledVector(_a, Math.min(1, q.drag * (1 + sp * .035) * h)); v.z -= q.grav * h; if (q.lift) v.addScaledVector(q.up, q.grav * Math.max(0, q.up.z) * h); // 有静止形状的件，直立时自重已含在形状里；身体越倾斜，重力越显出来
          if (q.hold[i]) v.addScaledVector(_b.copy(q.goal[i]).add(q.p[0]).sub(p), q.hold[i] * h); v.addScaledVector(_b.copy(q.to).sub(q.from).divideScalar(Math.max(dt, 1e-4)).sub(v), Math.min(1, q.damp * h));
          if (q.side && sp > .5) { const k = Math.sin(clock * (5 + sp * .9) - i * 1.25 + q.side) * Math.min(sp, 14) * .24 * i / 5; _c.set(-_a.y, _a.x, 0).normalize(); v.addScaledVector(_c, k * h * 3); v.z += Math.cos(clock * (4.3 + sp * .8) - i * 1.1 + q.side * 2) * Math.min(sp, 14) * .42 * h * i / 5; }
          p.addScaledVector(v, h);
        }
        for (let k = 0; k < (q.n > 3 ? 4 : 2); k++) { for (let i = 1; i < q.n; i++) { _a.copy(q.p[i]).sub(q.p[i - 1]); const l = _a.length() || 1e-6, e = (l - q.len[i]) / l; if (i === 1) q.p[i].addScaledVector(_a, -e); else { q.p[i].addScaledVector(_a, -e * .6); q.p[i - 1].addScaledVector(_a, e * .4); } } if (q.side) drape(q, floor); }
        for (let i = 1; i < q.n; i++) { _a.copy(q.p[i]).sub(q.p[i - 1]).normalize(); if (q.side && i > 1) { _b.copy(q.p[i - 1]).sub(q.p[i - 2]).normalize(); const g = _a.angleTo(_b), lim = i === 2 ? 1.25 : .55; if (g > lim) _a.lerp(_b, 1 - lim / g).normalize(); else if (i > 2) _a.addScaledVector(_b, .012).normalize(); } if (q.cone < 3) { _b.copy(q.goal[i]); if (i > 1) _b.sub(q.goal[i - 1]); _b.normalize(); const g = _a.angleTo(_b); if (g > q.cone) { _a.lerp(_b, 1 - q.cone / g).normalize(); } } q.p[i].copy(q.p[i - 1]).addScaledVector(_a, q.len[i]); q.v[i].copy(q.p[i]).sub(q.old[i]).divideScalar(h); if (q.v[i].lengthSq() > 1600) q.v[i].setLength(40); }
      }
      legs(seat, floor); // 推出去的部分留在位置里，下一子步的速度由它算出，布就被腿“踢”起来
      // 裙摆相邻两片互相牵着，不会各飞各的
      for (let i = 0; i < 8; i++) { const a_ = skirt[i], b_ = skirt[(i + 1) % 8]; for (const j of [1, 2]) { const r0 = a_.rest[j].distanceTo(b_.rest[j]); _a.copy(b_.p[j]).sub(a_.p[j]); const l = _a.length() || 1e-6, g = l > r0 * 1.22 ? (l - r0 * 1.22) / l : l < r0 * .62 ? (l - r0 * .62) / l : 0; if (g) { a_.p[j].addScaledVector(_a, g * .35); b_.p[j].addScaledVector(_a, -g * .35); } } }
    }
    legs(seat, floor);
    // 质点位置 → 骨骼旋转
    group.getWorldQuaternion(qG);
    for (const q of strands) { q.frame.getWorldQuaternion(_r); let base = _r; for (let i = 1; i < q.n; i++) { _a.copy(q.dir[i]).applyQuaternion(_r); _b.copy(q.p[i]).sub(q.p[i - 1]).normalize(); if (_b.lengthSq() < .5) _b.copy(_a); turnTo(q.q[i - 1], _a, _b, _r); q.bones[i - 1].quaternion.copy(_s.copy(i > 1 ? q.q[i - 2] : base).invert().multiply(q.q[i - 1])); } }
  }
  // 围巾：不穿背包、后背、头和地面。在胸骨坐标里用一条“背后轮廓线”挡住
  const BACK = [[.30, .185], [.55, .215], [.70, .215], [.755, .232], [1.06, .240], [1.10, .200], [1.125, .115], [1.16, .100]]; // (z, 最小 y)，静止骨架坐标
  const back = z => { if (z <= BACK[0][0]) return BACK[0][1]; for (let i = 1; i < BACK.length; i++) if (z < BACK[i][0]) return lerp(BACK[i - 1][1], BACK[i][1], (z - BACK[i - 1][0]) / (BACK[i][0] - BACK[i - 1][0])); return -9; };
  function drape(q, floor) {
    const Mw = B.chest.matrixWorld; Mi.copy(Mw).invert(); const c0 = at.chest; hc.set(0, .01, 1.30).sub(at.head).applyMatrix4(B.head.matrixWorld);
    for (let i = 1; i < q.n; i++) { const p = q.p[i]; p.add(q.lag); _a.copy(p).sub(hc); const l = _a.length(); if (l < .175 && i > 1) p.addScaledVector(_a, (.175 - l) / (l || 1)); _b.copy(p).applyMatrix4(Mi).add(c0); const y = back(_b.z) + .012 + .058 * rolled * sm(1.10, 1.02, _b.z) * sm(.50, .62, _b.z), x0 = q.rest[i].x; let hit = false; if (_b.y < y && Math.abs(_b.x) < .19 && _b.y > -.06 && _b.z < 1.16) { _b.y = y; hit = true; } if (i > 1 && _b.y < .17) { _b.y = lerp(_b.y, .17, .5); hit = true; } if (i > 1 && Math.abs(_b.x - x0) > .06 && _b.z > .55 && _b.y < .34) { _b.x = lerp(_b.x, x0 + Math.sign(_b.x - x0) * .06, .35); hit = true; } if (hit) p.copy(_b.sub(c0).applyMatrix4(Mw)); if (p.z < floor) p.z = floor; p.sub(q.lag); }
  }
  // 裙摆：每条裙骨只在自己的竖直面里管“往外张多少”。腿伸到哪，布就得在它外侧——按角度算，所以腿再快也不会穿过去或弹到反面
  const legR = [.098, .102, .102, .098, .074, .062, .060], legT = [.18, .45, .72, 1, .30, .62, .95];
  // 从挂点看过去，绕开圆心 (o 向外, d 向下)、半径 w 的腿截面所需的张角 = 圆心方向 + 切线角
  const around = (o, d, w) => { const m = Math.hypot(o, d); return m < 1e-4 ? 0 : Math.atan2(o, d) + Math.asin(Math.min(1, w / m)); };
  function legNeed(q, i) {
    const a = i * PI / 4, l1 = q.len[1], l2 = q.len[2]; q.ax.set(Math.sin(a), -Math.cos(a), 0).applyQuaternion(qW); q.az.set(0, 0, -1).applyQuaternion(qW); q.ay.crossVectors(q.az, q.ax); let a1 = -9, a2 = -9;
    for (let s = 0; s < 14; s++) { const k = s % 7, L = s > 6; LM[s] = 0; if (k < 4) _a.copy(L ? hR : hL).lerp(L ? kR : kL, legT[k]); else _a.copy(L ? kR : kL).lerp(L ? aR : aL, legT[k]); _a.sub(q.to); const R0 = legR[k], lat = _a.dot(q.ay); if (Math.abs(lat) >= R0) continue; const w = Math.sqrt(R0 * R0 - lat * lat), o = _a.dot(q.ax), d = _a.dot(q.az), t = around(o, d, w); LG[s * 2] = o; LG[s * 2 + 1] = d; LM[s] = w; if (Math.sqrt(Math.max(o * o + d * d - w * w, 0)) < l1 * 1.05) a1 = Math.max(a1, t); }
    _a.copy(q.p[1]).sub(q.p[0]); let g = Math.max(Math.atan2(_a.dot(q.ax), _a.dot(q.az)), a1 = Math.min(a1, 1.9));
    for (let pass = 0; pass < 3; pass++) { // 下节要张得比上节多太多时，把上节也抬起来：弯分给两节，布面不会折出裂口
      const o = Math.sin(g) * l1, d = Math.cos(g) * l1; a2 = -9; for (let s = 0; s < 14; s++) if (LM[s]) { const x = LG[s * 2] - o, y = LG[s * 2 + 1] - d, far = LG[s * 2] * Math.sin(g) + LG[s * 2 + 1] * Math.cos(g); if (far > l1 * .92 && Math.sqrt(Math.max(x * x + y * y - LM[s] * LM[s], 0)) < l2 * 1.05) a2 = Math.max(a2, around(x, y, LM[s])); }
      if (a2 - g < .32) break; g = a1 = Math.min(1.9, g + (a2 - g - .26) * .6);
    }
    q.a1 = a1; q.a2 = Math.min(a2, 1.7);
  }
  const push = (p, from, q, need) => { _a.copy(p).sub(from); const o = _a.dot(q.ax), d = _a.dot(q.az), t = _a.dot(q.ay); if (Math.atan2(o, d) >= need || d < -.8 * Math.abs(o)) return; const m = Math.hypot(o, d); p.copy(from).addScaledVector(q.ax, Math.sin(need) * m).addScaledVector(q.az, Math.cos(need) * m).addScaledVector(q.ay, t); };
  // 上下两节的夹角有限度：下节外翻太多就把上节也带起来；不是被腿顶着的裙片，掀起的高度也有上限
  const aim = (p, from, q, g) => { _a.copy(p).sub(from); const t = _a.dot(q.ay), m = Math.hypot(_a.dot(q.ax), _a.dot(q.az)); p.copy(from).addScaledVector(q.ax, Math.sin(g) * m).addScaledVector(q.az, Math.cos(g) * m).addScaledVector(q.ay, t); };
  function smooth(q) {
    _a.copy(q.p[1]).sub(q.p[0]); let g1 = Math.atan2(_a.dot(q.ax), _a.dot(q.az)); _a.copy(q.p[2]).sub(q.p[1]); let g2 = Math.atan2(_a.dot(q.ax), _a.dot(q.az)); const a = g1, b = g2, cap = Math.max(1.0, q.b1), cap2 = Math.max(1.2, q.b2);
    g1 = Math.min(g1, cap); g2 = Math.min(g2, cap2); if (g2 > g1 + .42) { g1 += (g2 - g1 - .42) * .6; g2 = Math.min(g2, g1 + .42); } if (g2 < g1 - .75) g2 = g1 - .75;
    if (Math.abs(g1 - a) > 1e-4) { _b.copy(q.p[2]).sub(q.p[1]); aim(q.p[1], q.p[0], q, g1); q.p[2].copy(q.p[1]).add(_b); } if (Math.abs(g2 - b) > 1e-4) aim(q.p[2], q.p[1], q, g2);
  }
  function legs(seat, floor) {
    skirt.forEach(legNeed);
    skirt.forEach((q, i) => { const a = skirt[(i + 1) % 8], b = skirt[(i + 7) % 8]; q.b1 = Math.max(q.a1, a.a1 - .40, b.a1 - .40); q.b1 = Math.max(q.b1, Math.min(q.a2, 1.9) - .42); q.b2 = Math.min(Math.max(q.a2, a.a2 - .50, b.a2 - .50), Math.max(q.b1, 0) + .5); });
    for (const q of skirt) { push(q.p[1], q.p[0], q, q.b1); push(q.p[2], q.p[1], q, q.b2); smooth(q); if (seat > -1e8) for (let k = 1; k < 3; k++) { const p = q.p[k]; toL(p.x, p.y, _a); if (_a.y > -.30 && p.z < seat) p.z = seat; } if (w.ride > .5) for (let k = 1; k < 3; k++) { const p = q.p[k], r = .30; toL(p.x, p.y, _a); const dz = p.z - (S.pos.z + .442 - r), m = Math.hypot(_a.x, dz); if (m < r && dz > -r * .8) { const e = r / Math.max(m, .02); toW(_a.x * e, _a.y, _b); p.x = _b.x; p.y = _b.y; p.z += dz * (e - 1); } } /* 裙子搭在马背上，不陷进鞍里 */ if (q.p[2].z < floor) q.p[2].z = floor; }
  }
  const LG = new Float32Array(28), LM = new Float32Array(14), qW = Q();

  // 表情：手动指定优先，其次动作，再其次由状态推断
  function emotion(dt) {
    const st = S.state, auto = act?.src ? act.def.look : idle ? idle.def.look : st === 'fly' ? (S.pitch < -.45 ? 'focus' : S.flap > .55 ? 'happy' : 'smile') : st === 'air' ? (S.vz < -9 ? 'surprise' : 'happy') : st === 'swim' ? 'calm' : st === 'sit' ? 'soft' : v0 > 4.6 ? 'happy' : v0 > 2.6 ? 'smile' : 'calm', m = LOOKS[face || auto] || LOOKS.calm; for (let i = 0; i < 7; i++) mood[i] = damp(mood[i], m[i], 10, dt);
    blinkAt -= dt; if (blinkAt < 0) { blink = 1; blinkAt = rnd() < .16 ? .28 : 1.8 + rnd() * 3.6; } blink = Math.max(0, blink - dt / .17); const b = 1 - Math.sin(PI * clamp(blink, 0, 1)) ** .8; U.hOpen.value.setScalar(clamp(mood[0] * b, 0, 1.12)); U.hJoy.value = mood[1]; U.hMouth.value.set(mood[2], mood[3]); U.hBrow.value.set(mood[4], mood[5]); U.hBlush.value = mood[6];
  }

  update(0, null); for (const q of strands) q.reset(q.frame.matrixWorld);
  // 脚下的东西（船）自己动了：从 (x0, y0, z0) 挪到 (x1, y1, z1)、转了 turn。踩实的脚、上一帧的位置都跟着挪，不然脚留在原处，一路倒小碎步
  const carry = (x0, y0, z0, x1, y1, z1, turn) => {
    const c = Math.cos(turn), n = Math.sin(turn), dz = z1 - z0, on = (o, i, j) => { const dx = o[i] - x0, dy = o[j] - y0; o[i] = x1 + dx * c - dy * n; o[j] = y1 + dx * n + dy * c; };
    for (const f of feet) { on(f, 'wx', 'wy'); on(f.from, 'x', 'y'); f.z += dz; f.from.z += dz; f.yaw += turn; } on(last, 'x', 'y'); last.z += dz; if (lastYaw !== null) lastYaw = wrap(lastYaw + turn); if (lastZ !== null) lastZ += dz;
  };
  // 第一视角：主画面里把头和头发收成脖子里的一个点，身子、手、翅膀照常看得见；影子和水里的倒影还是整个人
  const hush = { on: false, frame: -1 }, inHead = sk.skeleton.bones.map((b, i) => { for (let q = b; q; q = q.parent) if (q === B.head) return i; return -1; }).filter(i => i >= 0), neck = V(), e1 = V(), e2 = V();
  const tuck = (r, s, cam) => { if (!hush.on || cam !== ctx.camera || hush.frame === r.info.render.frame) return; hush.frame = r.info.render.frame; neck.setFromMatrixPosition(B.head.matrixWorld); const m = sk.skeleton.boneMatrices; for (const i of inHead) { m.fill(0, i * 16, i * 16 + 16); m[i * 16 + 12] = neck.x; m[i * 16 + 13] = neck.y; m[i * 16 + 14] = neck.z - .06; m[i * 16 + 15] = 1; } if (sk.skeleton.boneTexture) sk.skeleton.boneTexture.needsUpdate = true; };
  // 头上戴的东西（面镜）是按原来的头做的，挂在这里就跟着头一起收小
  const crown = new THREE.Object3D(); crown.name = 'crown'; crown.scale.set(...HEAD); crown.position.set(0, 0, -.002 * (1 - HEAD[2])); B.head.add(crown);
  return {
    peek(on) { if (on === hush.on) return; hush.on = on; if (on) group.traverse(o => { if (o.isSkinnedMesh) o.onBeforeRender = tuck; else if (o.isMesh && !o.userData.seen) { let q = o; while (q && q !== B.head && q !== B.chest) q = q.parent; if (q) o.userData.tucked = o.layers.mask; o.userData.seen = true; } }); group.traverse(o => { if (o.userData.tucked !== undefined) { if (on) o.layers.set(2); else o.layers.mask = o.userData.tucked; } }); }, // 面镜，还有插在背后的花枝、伞：扭头时会怼到眼前，一起收起来
    eyes: (out = V()) => { const e = B.head.matrixWorld.elements; return out.set(e[12], e[13], e[14]).addScaledVector(e1.set(-e[4], -e[5], -e[6]).normalize(), .085).addScaledVector(e2.set(e[8], e[9], e[10]).normalize(), .13); },
    group, height: 1.45, update, carry, bones: { ...B, head: crown }, meshes: sk.meshes, expressions: Object.keys(LOOKS), actions: Object.keys(ACTS),
    setExpression(name) { if (name && !LOOKS[name]) throw new Error('没有这个表情：' + name); face = name || null; },
    debug: () => ({ ph, w: { ...w }, feet, cur, I, hips: hips.clone(), strands, foldX, grips, strain, aimZ }), palm: (i, out = V()) => { const g = grips[i], L = SIDES[i]; L.hand.getWorldQuaternion(q4); return out.set(0, 0, -1).applyQuaternion(q4.multiply(q5.copy(L.C).invert())).multiplyScalar(PALM).add(gW.setFromMatrixPosition(L.hand.matrixWorld)); },
  };
}

// 测试台：?mod=hero&state=ground|air|fly|swim|sit&speed=3.5&action=wave&loop=0&yaw=-1.57&t=1.5&pitch=&bank=&flap=&turn=&wade=&z=飞行高度&slope=坡度&grid=1（地面画格子）
// 人物真的往前走，镜头跟着平移，所以脚滑不滑一眼看得出
export async function bench(ctx) {
  const q = ctx.params, num = (k, d) => q.has(k) ? +q.get(k) : d, slope = num('slope', 0), g = (x, y) => slope ? x * slope : 0, h = await createHero(ctx);
  const s = { pos: V(0, 0, 0), yaw: num('yaw', -PI / 2), speed: num('speed', 0), vz: 0, turn: num('turn', 0), state: q.get('state') || 'ground', pitch: num('pitch', 0), bank: num('bank', 0), flap: num('flap', 0), wade: num('wade', 0), action: null, lookAt: null, ground: (x, y) => g(x, y) };
  if (s.state === 'fly') s.pos.z = num('z', 2); const cam = V();
  const act = (name, dur = ACTS[name].dur) => { s.action = { name, t: 0, dur }; }; if (q.get('action')) act(q.get('action'));
  const update = dt => {
    cam.copy(s.pos); if (s.action) { s.action.t += dt; if (s.action.t >= s.action.dur) { if (q.get('loop') === '0') s.action = null; else s.action = { ...s.action, t: 0 }; } }
    s.yaw += s.turn * dt; s.pos.x += Math.cos(s.yaw) * s.speed * dt; s.pos.y += Math.sin(s.yaw) * s.speed * dt;
    if (s.state === 'air') { s.vz -= 17 * dt; s.pos.z += s.vz * dt; if (s.pos.z <= g(s.pos.x, s.pos.y) && s.vz < 0) { s.pos.z = g(s.pos.x, s.pos.y); s.state = 'ground'; h.update(dt, s); s.vz = 0; } } else if (s.state === 'ground') s.pos.z = g(s.pos.x, s.pos.y); else if (s.state === 'fly') { s.vz = Math.sin(s.pitch) * s.speed; }
    h.update(dt, s); cam.sub(s.pos).negate(); ctx.camera.position.add(cam); ctx.orbit.target.add(cam); ctx.camera.updateMatrixWorld();
  };
  if (q.get('grid') === '1') { const m = new THREE.GridHelper(80, 160, '#ffffff', '#d8f0b0'); m.rotation.x = PI / 2; m.position.z = .004; ctx.scene.add(m); }
  const back = { p: ctx.camera.position.clone(), t: ctx.orbit.target.clone() }; for (let i = 0, n = Math.round(num('t', 1) * 60); i < n; i++) update(1 / 60); ctx.camera.position.copy(back.p).add(s.pos); ctx.orbit.target.copy(back.t).add(s.pos);
  window.__hero = { h, s, act, V, jump: (vz = 6.1) => { s.state = 'air'; s.vz = vz; s.pos.z += .02; }, set: o => Object.assign(s, o) };
  return { group: h.group, update };
}
