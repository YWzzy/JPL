import * as THREE from 'three';
import { wind } from '../wind.js';
import { light, bindLight, lightGLSL } from './light.js';
import { loadPack, build } from './pack.js';
import { tile } from './paint.js';
import { roofGaps } from './colliders.js';

// 冲浪：青湾海滩外的一片浪区。浪从外海一道道推来，近岸立起来，浪唇往前甩、罩成一条水管，往一侧依次塌成白水；没塌的那段浪面和管子里头就是能滑的地方。
// 每道浪都不一样：多大、从哪儿先碎、往南还是往北塌、来的方向、空不空心，在外海生成时就定下（breed），一路不变。大小看海况（SEA）：季节、下不下雪、慢慢起落的涌；几道大的成一组，组和组之间是小浪。
// 在哪儿碎由海底决定：水深和浪高差不多时站不住。大浪在外面碎，小浪一直推到岸边才碎。
// 浪面的高低只有一个公式，下面的 wave()、chop() 和 surfGLSL 里的 srCrest()、srSection()、srChop() 逐行对应，参数和水深也是同一份：画面、板子、游泳的人都用它，改一处要同时改另一处。悬空的浪唇只在顶点着色器里画，不影响踩水的高度。
// 局部坐标：u 从岸边往外海（米），v 沿岸往北。
export const BREAK = { x: 1178, y: -75, dx: .9206, dy: -.3905, wide: 128, out: 214, gap: 66, speed: 7.4, back: 13 };
const Z = BREAK, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const local = (x, y) => { const X = x - Z.x, Y = y - Z.y; return [X * Z.dx + Y * Z.dy, -X * Z.dy + Y * Z.dx]; }, world = (u, v) => [Z.x + u * Z.dx - v * Z.dy, Z.y + u * Z.dy + v * Z.dx];
// —— 海底：浪区里每 8 米量一次真实水深，存成一张小图，两边用同样的办法插值 ——
const BED = { u0: -30, v0: -132, step: 8, nu: 33, nv: 34 }, bed = new Float32Array(BED.nu * BED.nv).fill(9), WAVES = 5, KEEP = 8;
export const surfUniforms = { srA: { value: Array.from({ length: KEEP }, () => new THREE.Vector4(0, 0, 0, 1)) }, srB: { value: Array.from({ length: KEEP }, () => new THREE.Vector4(0, 0, 1, 1)) }, srRough: { value: .1 }, srBed: { value: null } };
export function soundings(terrain) {
  const half = new Uint16Array(bed.length); for (let j = 0; j < BED.nv; j++) for (let i = 0; i < BED.nu; i++) { const d = clamp(-terrain.height(...world(BED.u0 + i * BED.step, BED.v0 + j * BED.step)), -4, 40), k = j * BED.nu + i; bed[k] = d; half[k] = THREE.DataUtils.toHalfFloat(d); }
  const t = new THREE.DataTexture(half, BED.nu, BED.nv, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; surfUniforms.srBed.value = t;
}
const depth = (u, v) => { const a = clamp((u - BED.u0) / BED.step, 0, BED.nu - 1), b = clamp((v - BED.v0) / BED.step, 0, BED.nv - 1), i = Math.min(Math.floor(a), BED.nu - 2), j = Math.min(Math.floor(b), BED.nv - 2), x = a - i, y = b - j, k = j * BED.nu + i; return (bed[k] * (1 - x) + bed[k + 1] * x) * (1 - y) + (bed[k + BED.nu] * (1 - x) + bed[k + BED.nu + 1] * x) * y; };
// —— 海况：0 风平浪静，1 大浪天。秋天有台风涌，冬天次之，夏天最小；下雪起风时更大；再加几分钟一起落的涌 ——
const SEA = { fixed: null, get level() { const Y = light.wbYear.value, n = wind.time.value * Z.speed / Z.gap; return clamp(.54 * Y.x + .40 * Y.y + .80 * Y.z + .66 * Y.w + .20 * light.wbSnow.value.y + .12 * light.wbRain.value.y + .30 * clamp(wind.power.value - 1, 0, 1.4) + .19 * Math.sin(n * .083 + 1.3) + .11 * Math.sin(n * .211), .04, 1); } };
const rnd = (n, k) => { const v = Math.sin(n * 127.1 + k * 311.7 + 17.3) * 43758.5453; return v - Math.floor(v); }, slots = Array.from({ length: KEEP }, () => ({ n: null }));
// 第 n 道浪：size 多高，lag 比匀着来早到晚到几米，at 正中间那一段碎在离岸多远，slant 往一侧塌得多快（正：从南往北），tilt 来的方向偏多少，seed 浪峰怎么弯，hollow 空不空心，scale 塌的那一段有多长
function breed(n) {
  const k = ((n % KEEP) + KEEP) % KEEP, o = slots[k]; if (o.n === n) return o;
  const set = Math.floor(n / 7), j = n - set * 7, first = 1 + Math.floor(rnd(set, 1) * 3), big = j >= first && j < first + 2 + Math.floor(rnd(set, 2) * 2.99), shut = !big && rnd(n, 3) < .14; // shut：一整排同时塌的浪，滑不远
  o.n = n; o.size = SEA.fixed?.size ?? Math.max(.65, (1 + 5.2 * SEA.level) * (big ? lerp(.90, 1.14, rnd(n, 4)) : lerp(.26, .62, rnd(n, 4)))); o.scale = clamp(o.size / 4.6, .34, 1.12); const dir = SEA.fixed?.dir ?? (rnd(n, 5) < .66 ? 1 : -1);
  let at = -20; while (at < 90 && depth(at, 0) < o.size * .92) at += 1; o.at = at; o.slant = dir * (shut ? .5 : lerp(1.02, 1.42, rnd(n, 6))); o.dir = dir; o.lag = lerp(-7, 7, rnd(n, 7)); o.tilt = lerp(-.05, .05, rnd(n, 8)); o.seed = rnd(n, 9) * 6.283; o.hollow = lerp(o.size > 2.6 ? .74 : .35, 1, rnd(n, 10));
  surfUniforms.srA.value[k].set(o.size, o.lag, o.at, o.slant); surfUniforms.srB.value[k].set(o.tilt, o.seed, o.hollow, o.scale); return o;
}
const warp = (v, o) => 2.6 * Math.sin(v * .031 + o.seed) + 1.1 * Math.sin(v * .083 + o.seed * 1.7) + o.tilt * v; // 浪峰不是一条直线，前后有起伏，还带一点斜
// 浪和浪之间的碎波：风越大越颠
const chop = (u, v, t) => surfUniforms.srRough.value * (.5 + .26 * Math.sin(.34 * u + 1.7 * t + .11 * v) + .24 * Math.sin(.23 * v - .9 * t + .17 * u)) * (1 - sm(150, 196, u)) * (1 - sm(Z.wide - 40, Z.wide - 8, Math.abs(v))) * sm(1, 3, depth(u, v));
const W = { h: 0, x: 0, A: 0, front: 1, q: 0, fell: 0, curl: 0, size: 0, dir: 1, n: 0 };
function wave(u, v, t) { // 离这一点最要紧的那道浪：最高的；都是平水时取最近的
  const d = depth(u, v), n0 = Math.floor((u + Z.speed * t) / Z.gap), side = 1 - sm(Z.wide - 52, Z.wide - 4, Math.abs(v)); let best = -1e9;
  for (let n = n0 - 1; n <= n0 + 1; n++) {
    const o = breed(n), cu = (n + .5) * Z.gap - Z.speed * t + o.lag, x = u + warp(v, o) - cu; if (Math.abs(x) > 44) continue; // x > 0 在浪背后（靠外海）；cu 是这道浪的浪峰现在离岸多远
    const dc = depth(u - x, v), q = (o.at - o.slant * v - cu) / o.scale, fell = Math.max(sm(15, 32, q), 1 - sm(.55 * o.size, .74 * o.size, dc)); // dc：浪峰底下的水深；q > 0：浪唇已经甩出来；fell：管子塌了，剩白水
    const A = o.size * (1 - .14 * (.5 + .5 * Math.sin(v * .047 + o.seed * 2.3))) * (1 - sm(126, Z.out - 8, cu)) * sm(.30 * o.size + .15, .85 * o.size + .2, dc) * side * (1 - .62 * fell), F = 1.55 * A + 1.2, b = x / Z.back, curl = sm(-19, 9, q) * (1 - sm(19, 31, q)) * sm(1.3, 2.6, A) * o.hollow; let k = -x / F; if (curl > .01 && k > 0 && k < 1) { const c = .42 * curl * A, y = Math.PI; for (let i = 0; i < 5; i++) k = clamp(k - (F * k - c * Math.sin(y * k) * (1 - k) + x) / (F - c * (y * Math.cos(y * k) * (1 - k) - Math.sin(y * k))), 0, 1); } // 浪管的壁往里凹（srSection 里的 .42），照画面反解出这一点在浪面的哪儿
    const h = x < 0 ? (k < 1 ? A * (1 - k) * (1 - k) : 0) : A * Math.exp(-b * b), s = h - .001 * Math.abs(x);
    if (s <= best) continue; best = s; W.h = h; W.x = x; W.A = A; W.front = F; W.q = q; W.fell = fell; W.curl = curl; W.k = k; W.size = o.size; W.dir = o.dir; W.n = n;
  }
  W.depth = d; return W;
}
// 这一点的水面比平时高多少；不在浪区里是 0
const inside = (u, v) => u > -24 && u < Z.out + 12 && Math.abs(v) < Z.wide;
export const swell = (x, y) => { const [u, v] = local(x, y); return inside(u, v) ? wave(u, v, wind.time.value).h + chop(u, v, wind.time.value) : 0; };
const f = v => Number.isInteger(v) ? v + '.0' : String(v);
export const surfGLSL = `
  uniform vec4 srA[${KEEP}], srB[${KEEP}]; uniform float srRough; uniform sampler2D srBed;
  struct SrW { float h, x, A, front, q, fell, curl; };
  int srSlot(float n) { return int(mod(n, ${f(KEEP)}) + .5); }
  float srDepth(float u, float v) { return texture2D(srBed, (vec2(clamp((u - ${f(BED.u0)}) / ${f(BED.step)}, 0.0, ${f(BED.nu - 1)}), clamp((v - ${f(BED.v0)}) / ${f(BED.step)}, 0.0, ${f(BED.nv - 1)})) + .5) / vec2(${f(BED.nu)}, ${f(BED.nv)})).r; }
  float srWarp(float v, vec4 b) { return 2.6 * sin(v * .031 + b.y) + 1.1 * sin(v * .083 + b.y * 1.7) + b.x * v; }
  float srChop(float u, float v) { return srRough * (.5 + .26 * sin(.34 * u + 1.7 * wbTime + .11 * v) + .24 * sin(.23 * v - .9 * wbTime + .17 * u)) * (1.0 - smoothstep(150.0, 196.0, u)) * (1.0 - smoothstep(${f(Z.wide - 40)}, ${f(Z.wide - 8)}, abs(v))) * smoothstep(1.0, 3.0, srDepth(u, v)); }
  float srHead(float n, vec4 a) { return (n + .5) * ${f(Z.gap)} - ${f(Z.speed)} * wbTime + a.y; } // 第 n 道浪的浪峰离岸多远
  // 浪峰离岸 cu、沿岸 v、第 n 道浪 → 浪高、浪面多宽、碎到哪一步
  SrW srCrest(float cu, float v, float n) {
    SrW w; int k = srSlot(n); vec4 a = srA[k], b = srB[k]; float dc = srDepth(cu - srWarp(v, b), v); w.q = (a.z - a.w * v - cu) / b.w; w.fell = max(smoothstep(15.0, 32.0, w.q), 1.0 - smoothstep(.55 * a.x, .74 * a.x + .001, dc));
    w.A = a.x * (1.0 - .14 * (.5 + .5 * sin(v * .047 + b.y * 2.3))) * (1.0 - smoothstep(126.0, ${f(Z.out - 8)}, cu)) * smoothstep(.30 * a.x + .15, .85 * a.x + .2, dc) * (1.0 - smoothstep(${f(Z.wide - 52)}, ${f(Z.wide - 4)}, abs(v))) * (1.0 - .62 * w.fell); w.front = 1.55 * w.A + 1.2;
    w.curl = smoothstep(-19.0, 9.0, w.q) * (1.0 - smoothstep(19.0, 31.0, w.q)) * smoothstep(1.3, 2.6, w.A) * b.z; w.h = 0.0; w.x = 0.0; return w;
  }
  vec3 srWorld(float u, float v, float z) { return vec3(${f(Z.x)} + u * ${f(Z.dx)} - v * ${f(Z.dy)}, ${f(Z.y)} + u * ${f(Z.dy)} + v * ${f(Z.dx)}, z); }`;
// 一道浪的断面，从浪背走到浪前：背坡 → 浪唇外侧（往前甩出去再落下）→ 浪唇内侧（管子的顶）→ 管壁和浪面 → 前面的平水。p 从 0 到 1 走完这一圈，所以浪唇能悬空
const profileGLSL = `${surfGLSL}
  vec2 srSection(float p, SrW w, float rough) { // 返回（离浪峰多远，高度）
    float A = w.A, b = w.curl, T = b * (1.30 + .10 * rough) * A, D = b * b * (.76 + .10 * rough) * A, th = .13 * A * b, t0 = 1.0 - sqrt(max(1.0 - th / max(A, .01), 0.0));
    if (p < .28) { float x = ${f(Z.gap / 2)} * pow(1.0 - p / .28, 1.6), k = x / ${f(Z.back)}; return vec2(x, A * exp(-k * k)); }
    if (p < .44) { float s = (p - .28) / .16; return vec2(-T * s, A - D * s * s + b * .10 * A * sin(s * 3.1416) ); }
    if (p < .58) { float s = 1.0 - (p - .44) / .14; return vec2(-T * s * .985 - w.front * t0 * (1.0 - s), A - D * s * s + b * .10 * A * sin(s * 3.1416) - th * (1.0 - s * s)); }
    if (p < .92) { float k = t0 + (1.0 - t0) * (p - .58) / .34; return vec2(-w.front * k + b * .42 * A * sin(k * 3.1416) * (1.0 - k), A * (1.0 - k) * (1.0 - k)); }
    return vec2(mix(-w.front, -${f(Z.gap / 2)}, (p - .92) / .08), 0.0); }`;
// 海面着色器在浪区用的两段，变量名沿用 water.js 的海。position：(p, v)；iK：同时在场的第几道浪
export const surfVertex = `
  attribute float iK; varying vec3 vP, vSN; varying vec4 vW, vK; varying vec2 vUV; ${profileGLSL}
  vec3 srAt(float p, float v, float cu, float n, out SrW w) { float base = cu - srWarp(v, srB[srSlot(n)]); w = srCrest(cu, v, n); vec2 s = srSection(p, w, sin(v * .9 + n) * .5 + sin(v * 2.3 + n * 3.0) * .5); return srWorld(base + s.x, v, s.y + .05 + srChop(base + s.x, v)); }
  void main() { float p = position.x, v = position.y, head = ${f(Z.speed)} * wbTime / ${f(Z.gap)}, n = floor(head) + iK, cu = srHead(n, srA[srSlot(n)]);
    SrW w, w2; vP = srAt(p, v, cu, n, w); vec3 a = srAt(min(p + .004, 1.0), v, cu, n, w2) - srAt(max(p - .004, 0.0), v, cu, n, w2), b = srAt(p, v + .6, cu, n, w2) - srAt(p, v - .6, cu, n, w2), N = cross(a, b); float l = length(N); vSN = l > 1e-5 ? N / l : vec3(0.0, 0.0, 1.0);
    vec2 s = srSection(p, w, 0.0); vW = vec4(s.y, w.fell, s.x, w.A); vK = vec4(p, w.curl, w.q, n); vUV = vec2(cu + s.x, v); if (w.A < .05 && vP.z - s.y < .056) vP.z -= 1.0; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`; // 没有浪的地方沉到平水面下面
export const surfFragment = `
  { float p = vK.x, A = max(vW.w, .05), rel = clamp(vW.x / A, 0.0, 1.0), big = smoothstep(.3, 1.7, vW.w), v1 = vUV.y; vec3 SN = normalize(vSN); if (dot(SN, V) < 0.0) SN = -SN;
    float lipO = step(.28, p) * step(p, .44), lipI = step(.44, p) * step(p, .58), face = step(.58, p) * step(p, .92), flat0 = step(.92, p), climb = vK.x * 23.0 - t * .55; // climb：水沿着浪面往上爬
    // 浪面：底下深青、往上透亮；管子里头更深，靠近管口才亮
    vec3 deep = mix(vec3(.004, .115, .165), vec3(.006, .215, .285), smoothstep(.0, .35, rel)), mid = vec3(.010, .355, .430), glow = vec3(.055, .600, .620), wall = mix(mix(deep, mid, smoothstep(.12, .60, rel)), glow, smoothstep(.58, 1.0, rel)); wall = mix(wall, wall * vec3(.42, .58, .62), vK.y * (1.0 - rel) * .75); wall *= mul;
    float f1 = texture2D(wbDab, vec2(v1 / 2.3, climb / 3.2)).r, f2 = texture2D(wbDab, vec2(v1 / .95 + .3, climb / 1.5)).r, f3 = texture2D(wbDab, vec2(v1 / 7.5, climb / 4.6 + .2)).r; // 顺着浪面拉长的羽毛状水纹
    wall = mix(wall, wall * 1.22 + vec3(.0, .015, .02), wbCut2(f3, .60) * .55); wall = mix(wall, wall * vec3(.72, .82, .86), (1.0 - wbCut2(f1, .36)) * .45); wall = mix(wall, wall * 1.35 + .02, wbCut2(f2, .74) * .30 * nearK);
    // 浪脚：天光映在弧面上，和暗处交界是一排斜着的细笔
    float sheen = smoothstep(.34, .06, rel + (f2 - .5) * .22) * face; vec3 skyc = mix(wbSkyLow, wbSkyMid, .45) * vec3(.62, .84, .96); wall = mix(wall, skyc, wbCut2(sheen + (f1 - .5) * .25, .55) * .50 * (1.0 - vK.y * .6));
    c = mix(c, wall, max(face * smoothstep(.004, .075, rel + (f1 - .5) * .05), lipI) * big); // 浪脚渐渐并回平水
    c = mix(c, mix(c, mix(mid, glow, rel) * mul, .75), step(p, .28) * big * smoothstep(.15, .9, rel)); // 浪背越高越透亮
    // 浪唇：薄的地方透光发青，外侧挂着一道道往下拖的白水帘
    vec3 thin = vec3(.13, .80, .78) * mul; float s1 = clamp((p - .28) / .16, 0.0, 1.0), s2 = 1.0 - clamp((p - .44) / .14, 0.0, 1.0), veil = texture2D(wbDab, vec2(v1 / .8, s1 * .55 - t * .7)).r * .62 + texture2D(wbBrush, vec2(v1 / 1.3, s1 * .40 - t * .6)).r * .38;
    c = mix(c, thin, (lipI * s2 * .85 + lipO * .8) * big); c = mix(c, white, lipO * big * wbCut2(veil + s1 * .34, mix(.90, .66, smoothstep(-10.0, 12.0, vK.z))) * smoothstep(.02, .25, vK.y)); c = mix(c, white, lipI * smoothstep(.90, .985, s2) * step(.04, vK.y));
    // 浪尖上一排碎白，往上走开始翻
    float crest = smoothstep(.88, .99, rel) * step(.5, vW.w) * (1.0 - lipI); c = mix(c, white, wbCut2(f1 * .6 + n * .4, mix(.78, .50, smoothstep(-22.0, -4.0, vK.z))) * crest * big);
    // 塌下来的白水：厚、有起伏，后面拖着渐渐散开的泡沫花纹
    float run = vUV.x + ${f(Z.speed)} * t, lace = texture2D(wbDab, vec2(v1 / 8.0, run / 13.0)).r * .55 + texture2D(wbBrush, vec2(v1, run) / 3.3).r * .45, body = vW.y * (1.0 - smoothstep(4.0, 30.0, vW.z)) * smoothstep(-vW.w * 1.7 - 2.0, -vW.w * .9, vW.z) * smoothstep(.02, .25, vW.w); vec3 foam = white * mix(vec3(.74, .84, .90), vec3(1.0), smoothstep(-.1, .6, dot(SN, wbSunDir)));
    c = mix(c, foam, wbCut2(lace, mix(1.02, .22, body)) * step(.01, body));
    float tail = smoothstep(6.0, 30.0, vK.z) * step(p, .28) * smoothstep(33.0, 6.0, vW.z); c = mix(c, white, wbCut2(1.0 - abs(lace - .5) * 7.0, .55) * tail * .6); }`;
export function surfGrid() {
  const np = 112, nv = 104, P = [], I = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= np; i++) P.push(i / np, (j / nv * 2 - 1) * Z.wide, 0);
  for (let j = 0; j < nv; j++) for (let i = 0; i < np; i++) { const a = j * (np + 1) + i, b = a + np + 1; I.push(a, a + 1, b + 1, a, b + 1, b); }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.setAttribute('iK', new THREE.InstancedBufferAttribute(new Float32Array(WAVES).map((_, i) => i), 1)); g.instanceCount = WAVES; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...world(Z.out / 2, 0), 0), 190); return g;
}
// 水雾和白沫：浪尖被风往后吹起的一层水雾，浪唇砸下去溅起的一团团白沫。都从同一份浪算出位置，不用每帧传数据
function makeSpray(brush, dab) {
  const N = 460, g = new THREE.InstancedBufferGeometry(), a = new Float32Array(N * 4), h = i => { const v = Math.sin(i * 127.1 + 3.1) * 43758.5453; return v - Math.floor(v); }; g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (let i = 0; i < N; i++) a.set([i % WAVES, h(i), h(i + 500), h(i + 1000)], i * 4); g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = N;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '水雾', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbBrush: { value: brush }, wbDab: { value: dab }, ...surfUniforms }),
    vertexShader: `${lightGLSL} attribute vec4 iA; varying vec2 vQ; varying vec3 vP; varying float vA, vS, vF; ${profileGLSL}
      void main() { vQ = position.xy; vS = iA.w * 91.0 + iA.z * 37.0; float head = ${f(Z.speed)} * wbTime / ${f(Z.gap)}, n = floor(head) + iA.x, cu = srHead(n, srA[srSlot(n)]), life = fract(iA.w + wbTime * mix(.55, .8, iA.z)); vF = step(.42, iA.z);
        float q0 = vF > .5 ? mix(4.0, 40.0, iA.y) : mix(-20.0, 16.0, iA.y), v = (srA[srSlot(n)].z - q0 * srB[srSlot(n)].w - cu) / srA[srSlot(n)].w; SrW w = srCrest(cu, v, n); float base = cu - srWarp(v, srB[srSlot(n)]), A = w.A; vec3 c; float size;
        if (vF > .5) { float r = fract(iA.w * 7.3); c = srWorld(base - A * mix(.35, 1.25, r) - life * 1.2, v, A * (.10 + .75 * sin(life * 3.1416) * (.4 + .6 * r)) * mix(1.0, .55, w.fell)); size = (.7 + 1.25 * iA.w) * (.55 + life * .9) * smoothstep(.4, 2.5, A + w.fell * 2.0); vA = smoothstep(0.0, .12, life) * (1.0 - smoothstep(.55, 1.0, life)); }
        else { c = srWorld(base + .3 + life * 5.5, v, A + .15 + .9 * sin(life * 2.2) * (.4 + iA.w)); size = (.5 + .9 * iA.w) * (.6 + life * 1.5); vA = smoothstep(0.0, .15, life) * (1.0 - smoothstep(.35, 1.0, life)) * .55 * smoothstep(-20.0, -4.0, q0); }
        vA *= smoothstep(.7, 2.2, A + w.fell) * step(abs(v), ${f(Z.wide - 6)}) * smoothstep(5.0, 10.0, distance(c, cameraPosition)); /* 贴着镜头的不画，人在管里才看得清 */ vec3 to = normalize(cameraPosition - c), s = normalize(cross(vec3(0., 0., 1.), to)), u = cross(to, s); vP = c + (s * position.x * (vF > .5 ? 1.0 : 1.7) + u * position.y) * size; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (vA < .01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} uniform sampler2D wbBrush, wbDab; varying vec2 vQ; varying vec3 vP; varying float vA, vS, vF;
      void main() { float k = texture2D(wbBrush, vQ * .23 + vec2(vS, vS * .37)).r, e = 1.0 - length(vQ) + (k - .5) * 1.1, a = vF > .5 ? smoothstep(.30, .40, e) : smoothstep(.10, .75, e) * .8; if (a * vA < .015) discard;
        float lit = smoothstep(.35, .62, k + vQ.y * .30 + .10); vec3 c = mix(mix(wbShade * 1.9, wbSkyLow * .72, .6), wbLight * vec3(.86, .93, .94), lit); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a * vA);
        #include <colorspace_fragment>
      }` })); m.name = '水雾'; m.frustumCulled = false; m.renderOrder = 6; return m;
}

// 海滩上放东西的地方：a 离水边多远（往岸上为正），b 沿岸
export function beachSpot(terrain) {
  const shore = b => { let u = 30; while (u > -90 && terrain.height(...world(u, b)) < .25) u -= .5; return u; }, pt = (a, b) => world(shore(b) - a, b), [x, y] = pt(13, -4), sea = Math.atan2(Z.dy, Z.dx), eye = pt(30, -26), look = world(90, 30);
  return { pt, sea, spot: { id: 'beach', name: '青湾海滩', note: '冲浪、浮潜', x, y, yaw: sea, intro: { eye: [...eye, terrain.height(...eye) + 4.2], look: [...look, 1.5], fov: 50 } } };
}

export async function createSurf(ctx) {
  const { scene, terrain, fx, body, colliders, interact } = ctx, hero = ctx.hero, pack = await loadPack('surf'), { pt, sea } = beachSpot(terrain), group = new THREE.Group(); group.name = '冲浪'; scene.add(group);
  const put = (name, x, y, z, yaw) => {
    const o = pack.objects[name], g = build(o, { keep: false }), m = new THREE.Matrix4().makeRotationZ(yaw).setPosition(x, y, z), back = o.matrix.clone().invert(), c = new THREE.Vector3(), q = new THREE.Vector3(); g.position.set(x, y, z); g.rotation.z = yaw; group.add(g);
    for (const b of pack.cols) if (b.name?.includes('_' + name + '_')) { c.set(...b.c).applyMatrix4(back).applyMatrix4(m); q.set(...b.h); colliders.addBox({ c: c.toArray(), h: q.toArray(), yaw: (b.yaw || 0) + yaw }); } { const e = o.matrix.elements, cs = Math.cos(yaw), sn = Math.sin(yaw); colliders.addRoof(roofGaps([o], pack.cols.filter(b => b.name?.includes('_' + name + '_')), []), x - e[12] * cs + e[13] * sn, y - e[12] * sn - e[13] * cs, z - e[14], yaw); } return g;
  };
  const stand = (name, a, b, turn) => { const [x, y] = pt(a, b); return put(name, x, y, terrain.height(x, y), sea + Math.PI / 2 + turn); };
  stand('Rack', 15, 5, .25); const hut = stand('Hut', 20, -14, -.2), rack = new THREE.Vector3(...pt(13.4, 4.4), 0); rack.z = terrain.height(rack.x, rack.y) + .7; const desk = new THREE.Vector3(...pt(17.6, -13.2), 0); desk.z = terrain.height(desk.x, desk.y) + .7;
  const buoys = [[96, -136], [222, -90], [222, 90], [96, 136]].map(([u, v], i) => ({ g: put('Buoy', ...world(u, v), 0, 0), ph: i * 1.7 }));
  const board = build(pack.objects.Board, { keep: false }); board.visible = false; group.add(board);
  // 面镜和脚蹼直接挂在主角的骨头上，潜水时才戴
  const worn = [['Mask', 'head'], ['FinL', 'foot.L'], ['FinR', 'foot.R']].map(([n, b]) => { const bone = ctx.heroBones?.()?.[b]; if (!bone || !pack.objects[n]) return null; const g = build(pack.objects[n], { keep: false }); g.visible = false; bone.add(g); return g; }).filter(Boolean);

  // —— 板子 ——
  // 趴着划水（闲着就坐起来等浪，C 按板头从浪底下潜过去）→ 浪把人托起来时站上去，顺着浪面斜着走 → 起跳、转体、抓板、急转 → 滑完趴下，或者摔下去再爬回板上。
  // ride 是给 hero.js 摆姿势用的：plant 两脚踩着板子几成，quat 板子的朝向，其余都是 0–1（lean 是 −1–1，正数往右压）
  let carry = false, up = 0, standing = false, way = 0, skid = 0, v = 0, slow = 0, dist = 0, best = 0, pitch = 0, roll = 0, hint = 0, tube = 0, inTube = 0, beaten = 0, air = null, fall = 0, duck = 0, under = 0, idle = 0, deckV = 0, deck0 = null, swing = 0, crest = 1, rideSide = -1, count = null, hands = [null, null];
  const G = 9.8, FALL = 2.1, shoreward = Math.atan2(-Z.dy, -Z.dx), ride = hero.board = { plant: 0, loose: false, quat: new THREE.Quaternion(), at: new THREE.Vector3(), low: 0, lean: 0, stall: 0, air: 0, grab: 0, squat: 0, wait: 0, wipe: 0, wall: 0, spin: 0 }, eu = new THREE.Euler(0, 0, 0, 'ZYX'), rail = { p: new THREE.Vector3(), n: new THREE.Vector3(), f: new THREE.Vector3(), curl: 1.1 };
  const sound = (gain, id = 'splash') => fx.emit('sound', { id, pos: hero.pos, gain }), gush = (dir, power, n) => fx.emit('spray', { pos: hero.pos, dir, v: power, n });
  const here = () => { const [lu, lv] = local(hero.pos.x, hero.pos.y); return inside(lu, lv) ? { ...wave(lu, lv, wind.time.value) } : null; };
  const slopes = a => { const p = hero.pos, e = .7, c = Math.cos(a) * e, s = Math.sin(a) * e; return [(swell(p.x + c, p.y + s) - swell(p.x - c, p.y - s)) / (2 * e), (swell(p.x - s, p.y + c) - swell(p.x + s, p.y - c)) / (2 * e)]; }; // 往前多陡、左边比右边高多少
  // 板子浮多高：沿板长量几点，哪一点的水都不会漫过板面（浪尖是尖的，只量中间会从板子中段冒出来）
  const float = () => { const p = hero.pos, c = Math.cos(hero.yaw), s = Math.sin(hero.yaw), k = Math.tan(clamp(pitch, -.8, .8)); const h0 = swell(p.x, p.y); let h = h0; for (const d of [-.85, -.45, .45, .85]) h = Math.max(h, swell(p.x + c * d, p.y + s * d) - d * k - .07); return Math.min(h, h0 + .18); };
  const lie = () => {
    if (standing && dist > 12) { const did = [tube > .8 && `在浪管里待了 ${tube.toFixed(1)} 秒`, count.air && `起跳 ${count.air} 次`, count.turn && `急转 ${count.turn} 次`].filter(Boolean).join('，'); ctx.say(`这道浪滑了 ${dist.toFixed(0)} 米${did ? '，' + did : ''}${dist > best ? '，是今天最远的一次' : ''}。`, 4.5); best = Math.max(best, dist); }
    standing = false; air = null; slow = dist = tube = inTube = beaten = skid = swing = 0; hero.tube = 0; hero.line = null;
  };
  const popUp = w => { standing = true; air = null; way = hero.yaw; skid = slow = dist = tube = swing = 0; count = { air: 0, turn: 0 }; v = Math.max(v, Z.speed * .85); ride.squat = 1; const off = wrap(way - shoreward); rideSide = Math.abs(off) > .35 ? Math.sign(off) : -(w?.dir || 1); /* 正对着岸站起来时，往浪还没塌的那一侧走 */ sound(.4); };
  const wipe = why => { const h = hero.pos; fx.emit('splash', { pos: h, v: 7, z: hero.surfDeck }); gush(way, 7, 14); lie(); fall = FALL; if (why) ctx.say(why, 3); };
  // 起跳：平地一跳半米多；顺着浪面往上冲、在浪顶起跳，会被浪唇抛得更高
  const lipOut = w => 1.3 * w.curl * w.A; // 浪唇往前甩出多远（srSection 里的 T）
  const launch = w => {
    const top = w && w.x < 0 && -w.x / w.front < .34, lip = top ? Math.min(1.7, w.A * .32) : 0, s = w && w.curl > .15 && w.x < 0 ? -w.x / lipOut(w) : 9, room = inTube > .5 && !top ? Math.max(.1, w.A * (1 - .76 * w.curl * Math.min(s, 1) ** 2 - .13 * w.curl) - swell(hero.pos.x, hero.pos.y) - 1.35) : 99; // room：在浪管里，头顶离浪唇还有多少
    if (s < 1 && room > 9) for (let i = -1; i < 2; i++) gush(way + i * .9, 7, 12); // 从浪唇里冲出去，撞开一大片水
    air = { z: hero.surfDeck, vz: Math.min(4.1 + ride.low * .7 + clamp(deckV, 0, 6) * .62 + lip, Math.sqrt(17.2 * room)), vx: Math.cos(way) * v, vy: Math.sin(way) * v, rate: 0, spun: 0, held: 0, t: 0, top: 0 }; count.air++; skid = 0; sound(.3); gush(way + Math.PI, v, 9);
  };
  const land = surface => {
    const a = air, away = Math.atan2(a.vy, a.vx), off = wrap(hero.yaw - away), miss = Math.abs(off), hit = Math.max(0, deckV - a.vz), turns = Math.round(Math.abs(a.spun) / Math.PI) * 180; air = null; v = Math.hypot(a.vx, a.vy); way = away; skid = off; ride.squat = Math.min(1, .35 + hit * .09);
    fx.emit('splash', { pos: hero.pos, v: 2 + hit * .5, z: surface }); gush(way + Math.PI, 3 + hit * .5, 12); if (miss > 1.15 && miss < 2.2) { wipe('板子横着落水，翻了。松开方向键，板头会自己摆正。'); return; } if (miss >= 2.2) v *= .82; // 倒着落下来：板尾一甩转正，慢一点
    if (turns >= 180 || a.held > .25 || a.top > 1.3) ctx.say([`腾空 ${a.top.toFixed(1)} 米`, turns >= 180 && `转体 ${turns}°`, a.held > .25 && '抓板'].filter(Boolean).join('，') + '。', 2.6);
  };
  const paddle = (dt, w, { f, r, fast, jump, view }, low) => {
    const p = hero.pos, m = Math.hypot(f, r), z = swell(p.x, p.y), c = Math.cos(hero.yaw), s = Math.sin(hero.yaw), [slope] = slopes(hero.yaw), facing = -(c * Z.dx + s * Z.dy), foam = w ? w.fell * sm(.2, .9, w.h) : 0; if (m) hero.yaw = wrap(hero.yaw + clamp(wrap(view.yaw + Math.atan2(-r, f) - hero.yaw), -1, 1) * 2.4 * dt);
    const dive = low && under < 3.2; under = low ? under + dt : 0; if (dive !== duck > .25 && (dive ? duck < .05 : duck > .9)) { fx.emit('splash', { pos: p, v: 2, z: hero.surfDeck }); } duck = damp(duck, dive ? 1 : 0, dive ? 5 : 3.5, dt); idle = m || low || jump || foam > .1 ? 0 : idle + dt; // 按着 C：板头压下去，浪从身上过去；憋不过三秒
    const want = m ? (fast ? 3.0 : 2.1) : 0; v += ((want - v) * (want > v ? 1.5 : .45) - G * clamp(slope, -.9, .5) * .75 * (1 - duck)) * dt;
    const caught = w && w.A > .55 && w.x < .5 && w.x > -w.front * .95 && facing > .35 && duck < .3; if (caught && (m || v > 3.5 || w.q > -4)) { v += /* 没在划水、浪也还没要碎的时候，只是从身子底下过去 */ (Z.speed * 1.04 - v) * 3.2 * dt; idle = 0; }
    if (jump) { if (caught || (z > .3 && v > 3.2)) popUp(w); else ctx.say('掉头朝着岸边，等浪把板子托起来再按空格。', 3); }
    way = hero.yaw; skid = 0; return foam * (1 - .97 * duck) * Math.max(0, Z.speed * .8 - v * facing) * .7; // 被白水推着往岸上去
  };
  const surfOn = (dt, w, { f, r, fast, jump }, low) => {
    // 贴浪：浪以 speed 往岸边推，板子得斜着走才跟得上。不打方向时慢慢对准这个角度，并往浪面中段靠；打方向就全听玩家的
    const face = w && w.A > .5 && w.x < 2 && w.x > -w.front * 1.25, k = face ? clamp(-w.x / w.front, 0, 1.2) : 0, foam = w ? w.fell * sm(.2, .9, w.h) : 0, off = wrap(way - shoreward); if (r && Math.abs(off) > .25) rideSide = Math.sign(off);
    if (face && !r) { const line = Math.acos(clamp(Z.speed * (1 + (.50 - .06 * w.curl - k) * .75 * Math.min(1, w.front / 6)) / Math.max(v, Z.speed + .4), -1, 1)), want = shoreward + rideSide * clamp(line, .15, 1.15); way = wrap(way + clamp(wrap(want - way), -.8, .8) * 2.6 * dt); }
    const hard = fast && r ? clamp(v / 7, 0, 1) : 0, turn = -r * (1.9 + .8 * hard) * clamp(v / 8, .5, 1.1); way = wrap(way + turn * dt); skid = damp(skid, -r * .55 * hard, hard ? 7 : Math.abs(skid) > 1.5 ? 6 : 4, dt); // 急转：板尾甩出去
    const [slope] = slopes(way); v += (-G * clamp(slope, -1.1, .8) * (face ? .28 : .80) - v * (face ? .04 : .28) - 1.6 * hard + (face ? (Z.speed * (1.03 + .42 * sm(-4, 21, w.q) + .07 * ride.low + (f > 0 ? .16 : f < 0 ? -.10 : 0)) - v) * 1.9 : 0)) * dt; dist += Math.max(v, 0) * dt;
    if (hard) { swing += turn * dt; crest = Math.min(crest, face ? k : 1); if ((mount.fan = (mount.fan || 0) - dt) < 0) { mount.fan = .035; gush(way + Math.sign(r) * 1.9, v * .9, 5); } } else { if (Math.abs(swing) > 1) { count.turn++; sound(.25); if (crest < .3) gush(way + Math.PI * .6 * Math.sign(-swing), 9, 16); } swing = 0; crest = 1; } // 在浪顶掉头，甩出一扇水
    const side = -Math.cos(way) * Z.dy + Math.sin(way) * Z.dx; if (Math.abs(side) > .1 || !face) hero.line = face ? Math.atan2(Z.dx * Math.sign(side), -Z.dy * Math.sign(side)) + .16 * Math.sign(side) : null; // 镜头顺着浪管看，不跟板头：板头朝岸，跟着它镜头会落到浪背上
    inTube = damp(inTube, w && w.curl > .40 && w.x < 0 && w.x > -w.A * 1.25 * w.curl ? 1 : 0, 5, dt); if (inTube > .5) tube += dt; hero.tube = inTube; ride.wall = face ? Math.sign(wrap(Math.atan2(Z.dy, Z.dx) - way)) * sm(.8, 2, w.A) * (1 - k * .5) : 0; // 浪面在哪一侧：正数在左
    beaten = foam > .55 && w.size > 1.7 ? beaten + dt : Math.max(0, beaten - dt); slow = v < 2.2 ? slow + dt : 0; // 小浪的白水推着走就是，大浪的会把人打翻
    if (beaten > .8) wipe('被白水打翻了。早一点往前跑，别让它追上。'); else if (jump && v > 2.5) launch(w); else if (slow > .9) lie();
    const facing = -(Math.cos(way) * Z.dx + Math.sin(way) * Z.dy); return foam * Math.max(0, Z.speed * .8 - v * facing) * .7;
  };
  const flight = (dt, w, { r }, low) => {
    const a = air, p = hero.pos, surface = Math.max(terrain.water(p.x, p.y), 0) + swell(p.x, p.y) + .09, H = 8.6; a.t += dt; a.vz -= H * dt; a.z += a.vz * dt; a.top = Math.max(a.top, a.z - surface); if (low) a.held += dt;
    // 转体：按着 A D 转；松手、快落水时收住，按着的收到最近的整半圈（倒着落下来会甩尾转正），松手的收回正前方
    const left = (a.vz + Math.sqrt(Math.max(0, a.vz * a.vz + 2 * H * Math.max(0, a.z - surface)))) / H; if (r && left > .32) a.rate = damp(a.rate, -r * (low ? 8.6 : 7.8), 9, dt); else { const off = wrap(hero.yaw - Math.atan2(a.vy, a.vx)), step = r ? Math.PI : 2 * Math.PI, goal = Math.round((off + a.rate * Math.min(left, .35)) / step) * step; a.rate = damp(a.rate, clamp((goal - off) / Math.max(left * .8, .08), -11, 11), 18, dt); } hero.yaw = wrap(hero.yaw + a.rate * dt); a.spun += a.rate * dt;
    // 人在空中时浪还在往前走：横着带一点，让人落回浪面上、浪唇外边，而不是浪背后
    if (w && w.A > .6 && Math.abs(w.x) < w.front * 1.8) { const now = -(a.vx * Z.dx + a.vy * Z.dy), want = Z.speed + clamp((w.x + Math.min(w.front * .92, Math.max(w.front * .45, w.curl > .25 ? lipOut(w) + .7 : 0))) / Math.max(left, .3), -3, 7), add = (want - now) * Math.min(1, 3.5 * dt); a.vx -= Z.dx * add; a.vy -= Z.dy * add; }
    p.x += a.vx * dt; p.y += a.vy * dt; v = Math.hypot(a.vx, a.vy); way = Math.atan2(a.vy, a.vx); dist += v * dt; if (a.z > surface) return; if (a.vz > 0) a.z = surface; else land(surface); // 往上走的时候浪面还在抬，就被它托着一起上去
  };
  // 镜头避开浪唇：人在浪面上，镜头就留在浪峰靠岸这一侧，人在浪管里它也在里头，人在外头它也在外头；人腾空了，镜头也在浪唇上头。c 是镜头位置，直接改
  let slide = 0, press = 0; const roofAt = (u, v) => { const w = inside(u, v) && wave(u, v, wind.time.value), s = w && w.curl > .12 && w.x < 0 ? -w.x / lipOut(w) : 9; if (!w) return null; const top = s < 1.06 ? w.A * (1 - .76 * w.curl * s * s + .1 * w.curl * Math.sin(Math.min(s, 1) * Math.PI)) : 0; return { x: w.x, h: w.h, A: w.A, top, under: s < 1.06 ? top - .13 * w.A * w.curl * (1 - Math.min(s, 1) ** 2) : 99 }; };
  const dodge = (c, dt) => {
    const [u, v] = local(c.x, c.y), me = here(), high = air || !me || me.x > -.3, out = me && me.x < -lipOut(me); let want = 0; if (!high && me.A > 1.4) for (; want < 9; want += .5) { const r = roofAt(u - want, v); if (!r || r.A < 1 || r.x < -.8 && r.under - r.h > (out ? 50 : 1.2)) break; }
    slide = damp(slide, want, want > slide ? 7 : 2.5, dt); c.x -= Z.dx * slide; c.y -= Z.dy * slide; const r = roofAt(u - slide, v), z = !r ? 0 : high ? Math.max(0, r.top + .5 - c.z) : r.under < 50 ? Math.min(0, Math.max(r.under - .35, r.h + .25) - c.z) : 0; press = damp(press, z, Math.abs(z) > Math.abs(press) ? 12 : 4, dt); c.z += press;
  };
  const mount = { state: 'surf',
    start() { v = Math.min(hero.speed, 2); up = duck = under = idle = fall = 0; standing = false; air = null; way = hero.yaw; skid = slow = dist = tube = beaten = 0; deck0 = null; ride.at.copy(hero.pos); hero.hands = hands; hero.dodge = dodge; slide = press = 0; for (const k in ride) if (typeof ride[k] === 'number') ride[k] = 0; if (!hint) { hint = 1; const h = SEA.fixed?.size ?? (1 + 5.2 * SEA.level); ctx.say(`今天的浪大约 ${h.toFixed(0)} 米${h > 4.2 ? '，不小，' : h < 2.4 ? '，不大，' : '，'}几道大的一组，中间是小浪。按 W 往外划，掉头朝岸，浪托起板子就按空格站起来；站着再按空格是起跳。`, 9); } },
    update(dt, keys) {
      if (dt <= 0) return; const p = hero.pos, yaw0 = hero.yaw, low = keys.on('KeyC', 'ControlLeft'), was = p.clone(), w = here(); let push = 0;
      if (fall > 0) { fall -= dt; v = damp(v, 0, 1.2, dt); push = w ? w.fell * sm(.2, .9, w.h) * Z.speed * .5 : 0; } else if (air) flight(dt, w, keys, low); else push = standing ? surfOn(dt, w, keys, low) : paddle(dt, w, keys, low);
      v = clamp(v, -.8, 16); if (!air) { p.x += (Math.cos(way) * v - Z.dx * push) * dt; p.y += (Math.sin(way) * v - Z.dy * push) * dt; if (standing) hero.yaw = wrap(way + skid); }
      hero.vel.set((p.x - was.x) / dt, (p.y - was.y) / dt, 0); const lvl = Math.max(terrain.water(p.x, p.y), 0), h = float(), deck = air ? air.z : lvl + h * (1 - .75 * duck) - .95 * duck + .09; deckV = damp(deckV, deck0 === null ? 0 : (deck - deck0) / dt, 14, dt); deck0 = deck; hero.surfDeck = deck; hero.vz = air ? air.vz : 0;
      // 姿势的各个分量
      const to = (k, x, q) => { ride[k] = damp(ride[k], x, q, dt); }, t = 1 - Math.max(fall, 0) / FALL; up = damp(up, standing ? 1 : 0, fall > 0 ? 16 : 9, dt); to('low', standing && !air ? Math.max(low ? 1 : 0, inTube * .8) : 0, 9); to('lean', standing && !air ? clamp(keys.r * (keys.fast ? 1 : .62) * clamp(v / 7, .3, 1), -1, 1) : 0, 7); to('stall', standing && !air && keys.f < 0 ? 1 : 0, 7); to('air', air ? 1 : 0, 12); to('grab', air && low ? 1 : 0, 13); to('wait', idle > 2.2 && !standing ? 1 : 0, idle ? 4 : 9); to('wipe', fall > FALL * .22 ? 1 : 0, fall > 0 ? 14 : 5); ride.squat = damp(ride.squat, 0, 4.5, dt); ride.spin = air ? clamp(air.rate / 7, -1, 1) : damp(ride.spin, 0, 8, dt); ride.plant = sm(0, .4, up) * (1 - ride.wipe); /* 脚先踩上板，身子再抬起来，小腿才不会从板子里穿过去 */ ride.loose = ride.wait > .02 || fall > FALL * .22;
      const sink = fall > 0 ? Math.sin(Math.PI * clamp(t * 1.25, 0, 1)) : 0; p.z = deck + lerp(-.93, .055, 1 - (1 - up) ** 2) + .945 * ride.wait * (1 - up) - .55 * sink; hero.speed = Math.abs(v); hero.turn = wrap(hero.yaw - yaw0) / dt; hero.stance = -1.25 * up; hero.up = standing; hero.clearance = 0; hero.wade = 0;
      // 板子贴着水面；空中先抬头，落下去时再放平。摔下去时板子在旁边翻个身，漂回来
      const [slope, tilt] = slopes(hero.yaw), near = air ? sm(1.3, .1, air.z - lvl - h) : 1; pitch = damp(pitch, air ? lerp(clamp(air.vz * .10, -.25, .5), Math.atan(slope) * .8, near) : Math.atan(slope) * .92 + (standing ? .02 + .16 * ride.stall : .05) - .5 * duck * (under ? 1 : -1), air ? 8 : 11, dt); roll = damp(roll, air ? -ride.spin * .18 - ride.grab * .3 : -Math.atan(tilt) * .85 - ride.lean * .34, 10, dt); hero.pitch = pitch; hero.bank = clamp(roll, -.6, .6);
      eu.set(-pitch, roll + (fall > 0 ? 2 * Math.PI * sm(0, .8, t) : 0), hero.yaw + Math.PI / 2); ride.quat.setFromEuler(eu); ride.at.set(p.x - Math.sin(way) * sink * 1.3, p.y + Math.cos(way) * sink * 1.3, deck + .12 * sink); reachFor();
      if (!air && v > 2.4 && duck < .3 && (mount.spray = (mount.spray || 0) - dt) < 0) { mount.spray = .05; gush(way + Math.PI, v, standing ? 4 : 1); }
      if (!air && lvl + h - terrain.height(p.x, p.y) < .42) { lie(); fall = 0; body.leaveMount('ground'); }
    },
  };
  // 空中抓板：右手抓住两脚之间、脚尖那一侧的板沿
  const reachFor = () => { hands[1] = ride.grab > .3 ? rail : null; if (!hands[1]) return; rail.p.set(-.262, .06, .012).applyQuaternion(ride.quat).add(ride.at); rail.n.set(-.55, 0, .83).normalize().applyQuaternion(ride.quat); rail.f.set(-.8, 0, -.6).applyQuaternion(ride.quat); };
  // 板子划开的白线：记的是水面上的点，点不动、浪在动，所以那道线会沿着浪面往上爬，翻过浪尖
  const CUT = 72, cuts = Array.from({ length: CUT }, () => ({ x: 0, y: 0, nx: 0, ny: 0, t: 9, w: 0 })), cg = new THREE.BufferGeometry(), cp = new THREE.BufferAttribute(new Float32Array(CUT * 2 * 3), 3).setUsage(THREE.DynamicDrawUsage), ca = new THREE.BufferAttribute(new Float32Array(CUT * 2 * 3), 3).setUsage(THREE.DynamicDrawUsage), ci = []; for (let i = 0; i < CUT - 1; i++) { const a = i * 2; ci.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } cg.setAttribute('position', cp); cg.setAttribute('aL', ca); cg.setIndex(ci); let cutAt = 0;
  const brushT = tile('TEX_M4_Stone_brk.jpg', false), dabT = tile('TEX_M4_Stonehouse_Water_brk.jpg', false), carved = new THREE.Mesh(cg, new THREE.ShaderMaterial({ name: '划痕', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbDab: { value: dabT } }), vertexShader: 'attribute vec3 aL; varying vec3 vL, vP; void main() { vL = aL; vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `${lightGLSL} uniform sampler2D wbDab; varying vec3 vL, vP; void main() { float s = abs(vL.x), n = texture2D(wbDab, vec2(vL.x * .4, vL.y / 2.6)).r, m = texture2D(wbDab, vec2(vL.x * 1.1 + .3, vL.y / .9)).r, a = max(1.0 - smoothstep(.10, .30, s + (n - .5) * .3), smoothstep(.52, .70, m + (1.0 - s) * .25 - vL.z * .35)) * (1.0 - smoothstep(.45, 1.0, vL.z)) * (1.0 - smoothstep(.75, 1.0, s)) * smoothstep(3.6, 6.5, distance(vP, cameraPosition)); if (a < .02) discard; gl_FragColor = vec4(wbHaze(mix(mix(wbShade * 1.8, wbSkyLow * .7, .5), wbLight * vec3(.88, .95, .96), .85), vP, cameraPosition), a * .92);\n#include <colorspace_fragment>\n}` })); carved.frustumCulled = false; carved.renderOrder = 5;
  const mist = makeSpray(brushT, dabT), extra = new THREE.Group(); extra.name = '浪花'; for (const o of [carved, mist]) { o.layers.set(ctx.NO_MIRROR); extra.add(o); } scene.add(extra);
  const carve = dt => {
    let run = 0; if (hero.state === 'surf' && !air && fall <= 0 && duck < .3 && hero.speed > 2 && (cutAt += dt) > .035) { cutAt = 0; const o = cuts.pop(), c = Math.cos(hero.yaw), s = Math.sin(hero.yaw); Object.assign(o, { x: hero.pos.x - c * .8, y: hero.pos.y - s * .8, nx: -s, ny: c, t: 0, w: (hero.up ? .30 : .16) * Math.min(1, hero.speed / 6) }); cuts.unshift(o); }
    let end = null; cuts.forEach((o, i) => { o.t += dt; const L = Math.min(1, o.t / 2.4), wide = o.w * (1 + o.t * 1.9), on = o.t < 2.4 && !end && (!i || Math.hypot(o.x - cuts[i - 1].x, o.y - cuts[i - 1].y) < 3); if (!on) { end ||= cuts[Math.max(0, i - 1)]; for (const k of [0, 1]) { cp.setXYZ(i * 2 + k, end.x, end.y, -2); ca.setXYZ(i * 2 + k, 0, run, 1); } return; } if (i) run += Math.hypot(o.x - cuts[i - 1].x, o.y - cuts[i - 1].y); const lean = (swell(o.x + o.nx * .3, o.y + o.ny * .3) - swell(o.x - o.nx * .3, o.y - o.ny * .3)) / .6, half = wide / Math.hypot(1, lean); /* 浪面越陡，水平方向收得越窄，贴在斜面上才还是原来的宽度 */ for (const k of [0, 1]) { const e = k ? 1 : -1, x = o.x + o.nx * half * e, y = o.y + o.ny * half * e, j = i * 2 + k; cp.setXYZ(j, x, y, swell(x, y) + .13); ca.setXYZ(j, e, run, L); } }); cp.needsUpdate = ca.needsUpdate = true; carved.visible = cuts[0].t < 2.4;
  };
  // 外海等浪的人：坐在板上随浪起伏
  const LINE = [[176, -52, 'TouristM', .3], [184, -18, 'JoggerF', -.2], [170, 22, 'HikerM', .5]], floats = LINE.map(([u, v0, kind, turn]) => { const b = build(pack.objects.Board, { keep: false }); group.add(b); const [x, y] = world(u, v0); return { b, x, y, yaw: sea + turn, a: { kind, clip: 'sit', x, y, z: 0, yaw: sea + turn } }; });
  fx.on('state', e => {
    if (e.to === 'swim' && carry && e.from !== 'surf' && e.from !== 'dive') body.ride(mount); else if (e.from === 'surf') { lie(); fall = 0; hero.hands = hero.dodge = null; hero.stance = 0; hero.up = false; if (e.to === 'fly') carry = false; } else if (e.to === 'fly') carry = false;
  });
  interact.add({ label: () => carry ? '放回冲浪板' : '拿冲浪板', pos: rack, radius: 2.6, action: h => { carry = !carry; h.act?.('push', .7, rack); fx.emit('sound', { id: 'door', pos: rack, gain: .5 }); if (carry) ctx.say('抱着板子走进海里，水没过腰就会趴上去。', 5); } });
  interact.add({ label: '借面镜和脚蹼', pos: desk, radius: 2.6, action: h => { h.act?.('wave', 1); ctx.say('下水游到深一点的地方，按住 C 就能潜下去，空格往上浮。南边的珊瑚最密。', 7); } });
  const M = new THREE.Matrix4(), E = new THREE.Euler(0, 0, 0, 'ZYX'), Q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), A = new THREE.Vector3();
  return {
    group, mount, sea: SEA, breed, swells(size = null, dir) { SEA.fixed = size === null ? null : { size, dir }; for (const o of slots) o.n = null; }, /* 控制台试浪：swells(5) 之后都是五米，swells(1, -1) 一米、往南塌，swells() 恢复随机 */ get air() { return air; }, get fall() { return fall; }, get standing() { return standing; }, wave: (x, y) => { const [u, w] = local(x, y); return { ...wave(u, w, wind.time.value), u, v: w }; }, people: () => Math.hypot(ctx.camera.position.x - Z.x, ctx.camera.position.y - Z.y) < 420 ? floats.map(q => q.a) : [], get carry() { return carry; }, take() { carry = true; }, drop() { carry = false; }, leave() { body.leaveMount('swim'); },
    update(dt, t) {
      for (let i = 0, n = Math.floor(t * Z.speed / Z.gap); i < WAVES; i++) breed(n + i); surfUniforms.srRough.value = .06 + .22 * SEA.level; // 画面上在场的每道浪都要先有参数
      const far = Math.hypot(ctx.camera.position.x - Z.x, ctx.camera.position.y - Z.y) > 900; extra.visible = !far; if (!far) { carve(dt); for (const q of floats) { const h = swell(q.x, q.y) + Math.sin(t * 1.2 + q.x) * .05; q.b.position.set(q.x, q.y, h + .06); q.b.rotation.set((swell(q.x + Math.cos(q.yaw), q.y + Math.sin(q.yaw)) - swell(q.x - Math.cos(q.yaw), q.y - Math.sin(q.yaw))) * -.4, 0, q.yaw + Math.PI / 2); q.a.z = h - .28; } } for (const o of group.children) if (o !== board) o.visible = !far;
      for (const b of buoys) { const { x, y } = b.g.position; b.g.position.z = swell(x, y) + Math.sin(t * 1.3 + b.ph) * .06; b.g.rotation.set(Math.sin(t * 1.1 + b.ph) * .10, Math.cos(t * .9 + b.ph) * .10, 0); }
      for (const g of worn) g.visible = hero.state === 'dive'; board.visible = carry; if (!carry) return; const yaw = hero.yaw + Math.PI / 2;
      if (hero.state === 'surf') { board.position.copy(ride.at); board.quaternion.copy(ride.quat); }
      else { const k = hero.state === 'dive' || hero.state === 'swim' ? 0 : 1; E.set(-.05, 1.42, yaw); A.set(-.37, .10, .74).applyAxisAngle(THREE.Object3D.DEFAULT_UP, yaw); board.position.copy(hero.pos).add(A); board.quaternion.setFromEuler(E); board.visible = !!k; } // 夹在右臂下
    },
  };
}
