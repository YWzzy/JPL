import * as THREE from 'three';
import { MOODS, bindLight, lightGLSL } from './light.js';
import { loadPack } from './pack.js';

// 阔叶树、白杨、针叶林、灌木、蕨与大叶草、倒木。造型来自 scripts/m4_trees.py（资产包 woods），这里负责上色、摆动、三级精度和落点。
// 叶簇图集只存形状：每片叶子的深浅偏移、叶心位置、叶形距离场。分亮中暗时按“叶心那一点”算，整片叶子一起变色，
// 所以明暗交界沿着叶形走，同色的叶子并成一整块。颜色按树种给晴昼的目标色，再除以晴昼倍率得到固有色，换时段时跟全场一起变。
const texURL = new URL('../assets/m4/tex/', import.meta.url);
const hex = c => new THREE.Color(c), clamp = THREE.MathUtils.clamp, smooth = (x, a, b) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const rng32 = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// ———————————————————————————————— 树种 ————————————————————————————————
// pal：最深（树冠里）、暗、中、亮、最亮，晴昼下的画面色。trunk：碰撞圆柱（半径、中心偏移、高）。bend：受光阈值整体偏移，越大越亮。
const G = {
  broad: ['#2A4C36', '#366945', '#578A3B', '#A6C84F', '#CFE27F'], fresh: ['#2A4A2E', '#3C6E3E', '#6C9C3C', '#B9D257', '#DDE98C'], cool: ['#1F3F36', '#2C5B46', '#4B8045', '#93BB55', '#C2DA82'],
  silver: ['#2C4C3A', '#41704D', '#729A50', '#B4CB6E', '#DAE69B'], spruce: ['#17342F', '#214A3F', '#37694A', '#6F9A4F', '#A6C169'], larch: ['#2F5034', '#46713C', '#739B40', '#AEC250', '#D3DB7C'], sage: ['#2B4A3A', '#427050', '#6F9852', '#A6C269', '#CEDD96'], pine: ['#1C3A30', '#2A5540', '#477747', '#85A84C', '#BACB6C'],
};
export const KINDS = {
  // turn：秋天变色多少（1 全变，0 常青），gold：只变金黄不变红，bare：冬天落掉多少叶子
  oak: { pal: G.broad, trunk: [.62, 0, 0, 5.2], vary: .62 }, linden: { pal: G.cool, trunk: [.46, 0, 0, 5], vary: .60 }, leaner: { pal: G.fresh, trunk: [.42, .55, 0, 3.4], vary: .62 },
  poplar: { pal: G.fresh, trunk: [.32, 0, 0, 5], vary: .60, gold: 1 }, birch: { pal: G.silver, trunk: [.25, .05, 0, 5], vary: .64, gold: 1 },
  spruce: { pal: G.spruce, trunk: [.30, 0, 0, 5], vary: .50, needle: 1 }, spruce2: { pal: G.spruce, trunk: [.26, 0, 0, 5], vary: .50, needle: 1 }, cedar: { pal: G.spruce, trunk: [.62, 0, 0, 11], vary: .44, needle: 1 } /* 参道杉：资产在 cedar 包 */, larch: { pal: G.larch, trunk: [.27, .06, 0, 5], vary: .60, needle: 1, turn: 1, gold: 1, bare: 1 }, pine: { pal: G.pine, trunk: [.40, .3, .05, 5], vary: .56, needle: 1 },
  bush: { pal: G.broad, low: 1, vary: .62 }, bloom: { pal: G.cool, low: 1, vary: .55, petal: 1 }, osier: { pal: G.sage, low: 1, vary: .70 },
  fern: { pal: G.fresh, herb: 1, vary: .55 }, fern2: { pal: G.cool, herb: 1, vary: .55 }, butterbur: { pal: G.broad, herb: 1, vary: .1 }, broadgrass: { pal: G.fresh, herb: 1, vary: .1 },
  log: { pal: G.cool, dead: 1, vary: .5 }, stump: { pal: G.cool, dead: 1, vary: .5 },
};
// 三级精度的交接距离（米，按 50° 视角算）：[开始出现, 完全出现, 开始消失, 完全消失]。每张卡片在区间里各有先后，一张张换，不整棵跳
const FADE = { tree: [[-30, -20, 42, 62], [28, 45, 160, 212], [126, 172, 1e8, 2e8]], low: [[-30, -20, 40, 58], [26, 42, 110, 150], [88, 118, 900, 1300]], herb: [[-30, -20, 26, 38], [18, 27, 60, 84], [52, 66, 120, 175]] };
const WOOD = { tree: [42, 190, 700], low: [48, 130, 0], herb: [32, 0, 0], dead: [60, 160, 420] };
const fadeOf = k => k.herb || k.dead ? FADE.herb : k.low ? FADE.low : FADE.tree, woodOf = k => k.dead ? WOOD.dead : k.herb ? WOOD.herb : k.low ? WOOD.low : WOOD.tree;

// ———————————————————————————————— 叶卡片着色 ————————————————————————————————
const cardGLSL = `
  attribute vec4 aUp, aSide, aN, aK; attribute vec2 aSize; attribute vec4 iA, iB;
  uniform vec4 uFade, uHero, uYear; uniform vec3 uEye; uniform float uLodK, uFlat, uCull; // uYear：x 秋天变色多少，y 只变金黄，z 冬天落叶多少
  float wbSeed() { return fract(sin(dot(iA.xy, vec2(12.9898, 78.233))) * 43758.5453); } // 每棵树一个数：先变后变、变成什么颜色
  // 卡片的世界位置。view：从卡片指向镜头（画投影时指向太阳），卡片整张或绕轴转过去
  bool wbCard(vec3 eye, bool sunPass, out vec3 P, out vec3 C, out vec3 N, out vec3 S, out vec3 T) {
    float d = distance(iA.xyz, uEye) * uLodK, r = aK.y;
    float inn = mix(uFade.x, uFade.y, r), outt = mix(uFade.z, uFade.w, r), wi = max(2.0, (uFade.y - uFade.x) * .22) * .5, wo = max(2.0, (uFade.w - uFade.z) * .22) * .5;
    float k = smoothstep(inn - wi, inn + wi, d) * (1.0 - smoothstep(outt - wo, outt + wo, d));
    if (uYear.z > 0.0 && wbYear.w > 0.0) k *= 1.0 - step(mix(.06, .55, smoothstep(45.0, 190.0, d)), fract(r * 37.7 + aK.x * 3.1)) * wbTurn(wbYear.w, wbSeed()) * uYear.z; // 冬天落叶：近处露出枝子，只挂着零星几簇；远处留一半当作细枝
    P = C = N = S = T = vec3(0.0); if (k < .02) return false;
    mat2 R = mat2(iB.x, iB.y, -iB.y, iB.x); float s = iA.w;
    C = position * s; C.xy = R * C.xy; C += iA.xyz;
    if (!sunPass) { // 贴到镜头上的、挡在镜头和主角中间的叶簇收小，走进树丛也看得见人
      vec3 e = C - eye, l = uHero.xyz - eye; float L = length(l), q = clamp(dot(e, l) / max(L * L, .01), 0.0, 1.0);
      k *= smoothstep(.25, 1.7, length(e) - .3 * s * abs(aSize.x)); if (L < 13.0 && q < .97) k *= mix(.18, 1.0, smoothstep(.45, 1.5, length(e - l * q))); if (k < .02) return false;
    }
    N = aN.xyz; N.xy = R * N.xy; T = aUp.xyz; T.xy = R * T.xy; S = aSide.xyz; S.xy = R * S.xy;
    vec3 V = sunPass ? wbSunDir : normalize(eye - C); float face = aUp.w, fixd = aSide.w;
    if (fixd < .5) {
      if (face > .5 && dot(N, V) < uCull) return false;                        // 叶团背面的卡片被前面挡住，不画
      vec3 F = normalize(V + N * .55 * face); vec3 t = T - F * dot(T, F) * step(.5, face); t = length(t) < .05 ? S : normalize(t);
      vec3 q = cross(t, F); S = length(q) < .05 ? S : normalize(q); T = t;
    }
    // 摆动：整枝跟着大风走（和枝干同一个式子），卡片自己再轻轻翻
    float sw = aK.z; vec2 g = wbSway(C.xy, .3); float f = sin(wbTime * 5.3 + C.x * 2.1 + C.z * 3.7) * .25;
    C += vec3(g * sw + vec2(-wbWindDir.y, wbWindDir.x) * f * sw * wbWindPower, -length(g) * sw * .22);
    float roll = (sin(wbTime * (2.3 + r * 1.9) + r * 40.0 + dot(C.xy, wbWindDir) * .5) * (.03 + .09 * length(g)) + length(g) * .05) * (1.0 - fixd) * wbWindPower;
    vec3 S2 = S * cos(roll) + T * sin(roll); T = T * cos(roll) - S * sin(roll); S = S2;
    // 人走过、飞过时枝叶往旁边让
    vec3 h = C - uHero.xyz; float near = 1.0 - smoothstep(uHero.w * .25, uHero.w, length(h * vec3(1.0, 1.0, .7))); C += normalize(h + vec3(.001, 0.0, .02)) * vec3(1.0, 1.0, .3) * near * .38 * min(1.0, uHero.w * .7);
    P = C + (S * aSize.x + T * aSize.y) * s * k; return true;
  }
`;
const leafVertex = `
  ${lightGLSL} ${cardGLSL}
  varying vec3 wbP; varying vec2 vUv, vQ; varying vec4 vL, vM; // vL：卡片中心受光、左右、上下的变化、遮蔽；vM：直射、背光、冷暖、近景细节
  uniform float uBias, uCurve; varying float vSn; flat varying vec4 vYr; // vSn：这一簇顶上能积多少雪；vYr：这棵树夏、秋、冬各走到几分，w 变成什么颜色
  // 一张卡片只问一次“晒不晒得到”，整簇一起亮或一起暗；一次取样就够，比逐像素柔化省得多
  float leafSun(vec3 p) {
    if (wbShadowOn < .5) return 1.0; vec3 a = (wbShadowMN * vec4(p, 1.0)).xyz; vec2 e = abs(a.xy - .5);
    if (max(e.x, e.y) < .47 && a.z > 0.0 && a.z < 1.0) return smoothstep(.2, .8, texture(wbShadowN, a));
    a = (wbShadowMF * vec4(p, 1.0)).xyz; e = abs(a.xy - .5); return max(e.x, e.y) < .49 && a.z > 0.0 && a.z < 1.0 ? smoothstep(.2, .8, texture(wbShadowF, a)) : 1.0;
  }
  void main() {
    vec3 P, C, N, S, T;
    if (!wbCard(cameraPosition, false, P, C, N, S, T)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
    wbP = P; vUv = uv; vQ = sign(aSize);
    float ao = aK.x, hang = iB.z;
    vL = vec4(dot(N, wbSunDir) + uBias + hang, dot(S, wbSunDir) * uCurve, dot(T, wbSunDir) * uCurve, ao);
    float vis = wbCloudShade(C.xy); if (uFlat < 1.5) vis *= leafSun(C + wbSunDir * (.55 + .85 * iA.w * abs(aSize.x)));
    vec3 V = normalize(P - cameraPosition); float back = pow(max(dot(V, wbSunDir), 0.0), 3.0);
    float thru = vis * (1.0 - ao) * smoothstep(.15, -.55, vL.x) * .95;                          // 阳光从背面打透的叶簇：暗处冒出一小团亮黄绿
    vL.x += thru; vM = vec4(vis, back * (1.0 - ao), aN.w, 1.0 - smoothstep(14.0, 46.0, distance(P, cameraPosition)));
    { float sd = wbSeed(); vYr = vec4(wbTurn(wbYear.y, sd), wbTurn(wbYear.z, fract(sd * .7 + aK.y * .3)) * uYear.x, wbTurn(wbYear.w, sd) * uYear.z, uYear.y > .5 ? .8 + .2 * sd : fract(sd * 7.31)); } vSn = wbSnow.x > .002 ? wbSnow.x * (1.0 - .8 * ao) * smoothstep(-.35, .75, N.z) : 0.0; gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0);
  }`;
const leafFragment = `
  ${lightGLSL}
  uniform sampler2D tId, tSdf; uniform vec3 uPal[5]; uniform vec3 uPetal[4]; uniform float uVary, uBloom, uSoft;
  varying vec3 wbP; varying vec2 vUv, vQ; varying vec4 vL, vM; varying vec4 vTint; varying float vSn; flat varying vec4 vYr;
  vec3 pal(int i) { // 这一档颜色按季节换：深浅还是原来的，换的是色相
    vec3 c = uPal[i]; float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(c, c * vec3(.70, .85, .86), vYr.x);
    vec3 hue = vYr.w < .30 ? vec3(2.70, .62, .34) : vYr.w < .62 ? vec3(2.35, 1.00, .20) : vec3(1.92, 1.26, .20); c = mix(c, l * hue * (i < 2 ? .86 : 1.0), vYr.y * .94); return mix(c, l * vec3(1.32, 1.04, .84) * .72, vYr.z * .9);
  }
  void main() {
    
    vec3 sd = texture2D(tSdf, vUv).rgb; float a = (sd.r - .5) / max(fwidth(sd.r) * 1.1, .012) + .5; if (a < .08) discard;
    vec3 id = texture2D(tId, vUv).rgb; vec2 q = vQ + (id.gb - .5) * 2.0;                       // 这片叶子的叶心在卡片上的位置
    float raw = vL.x + dot(vL.yz, q) + (id.r - .5) * uVary * 2.0 - vL.w * .95;
    float t = mix(min(raw * .40 - .22 + (vM.z - .5) * 1.15, .02) + (id.r - .5) * .24, raw, vM.x);                    // 晒不到的地方只剩两档暗色，叶形还看得见
    t += vM.y * vM.x * (.35 + (id.r - .35) * 1.5);                                              // 迎着太阳看：薄叶透光
    float w = uSoft, b1 = smoothstep(-.60 - w, -.60 + w, t), b2 = smoothstep(-.12 - w, -.12 + w, t), b3 = smoothstep(.36 - w, .36 + w, t), b4 = smoothstep(.98 - w, .98 + w, t);
    vec3 warm = mix(vec3(.88, .98, 1.10), vec3(1.13, 1.03, .80), vM.z);
    float petal = uBloom * smoothstep(.45, .58, sd.b) * step(.35, wbYear.x + wbYear.y * .8), heart = uBloom * smoothstep(.84, .93, sd.b), twig = (1.0 - uBloom) * smoothstep(.2, .3, sd.b);
    vec3 c = mix(pal(0) * wbShade, pal(1) * wbShade, b1); c = mix(c, pal(2) * wbMid, b2); c = mix(c, pal(3) * wbLight, b3); c = mix(c, pal(4) * wbLight, b4); c *= warm * vTint.rgb;
    c = mix(c, vec3(.22, .13, .075) * mix(wbShade, wbLight, b2), twig * .85);
    vec3 p0 = mix(uPetal[0], uPetal[2], vTint.w), p1 = mix(uPetal[1], uPetal[3], vTint.w), pc = mix(mix(p1 * wbShade, p1 * wbMid, b1), p0 * wbLight, smoothstep(-.10 - w, -.10 + w, t)); // 花瓣：白株或粉株
    c = mix(c, mix(pc, vec3(.80, .52, .07) * mix(wbShade, wbLight, b2), heart), petal);
    c *= 1.0 + (sd.g - .5) * .30 * vM.w;
    if (vSn > .01) { float sn = smoothstep(.40, .54, vSn + (id.r - .5) * .62 + q.y * .13); c = mix(c, mix(mix(vec3(.80, .86, .95) * wbShade * 1.25, vec3(.90, .94, .99) * wbMid, b2), vec3(.97, .98, 1.0) * wbLight, b3), sn); } // 枝头压着雪
    gl_FragColor = vec4(wbHaze(c, wbP, cameraPosition), clamp(a, 0.0, 1.0));
    #include <colorspace_fragment>
  }`;
const leafVertexFull = leafVertex.replace('varying vec4 vL, vM;', 'varying vec4 vL, vM; varying vec4 vTint; attribute vec3 iC;').replace('wbP = P; vUv = uv;', 'wbP = P; vUv = uv; vTint = vec4(iC, iB.w);');
const depthVertex = `
  ${lightGLSL} ${cardGLSL}
  varying vec2 vUv; varying vec3 vP;
  void main() { vec3 P, C, N, S, T; if (!wbCard(cameraPosition, true, P, C, N, S, T)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } vUv = uv; P = C + (P - C) * 1.10; vP = P; gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0); }`;
// 树影里的光斑：沿阳光方向给树冠打一批贯通的小孔，斑点落在树干、草地和人身上都对得上
const depthFragment = `
  uniform sampler2D tSdf; uniform vec3 wbSunDir; uniform float uDapple; varying vec2 vUv; varying vec3 vP;
  vec3 h3(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
  float spots(vec2 p, float cell, float keep) { vec2 g = floor(p / cell); vec3 r = h3(g + cell * 17.0); if (r.z > keep) return 0.0; vec2 o = (fract(p / cell) - .5 - (r.xy - .5) * .45) * cell; float a = atan(o.y, o.x); return step(length(o), cell * (.13 + .15 * r.x) * (1.0 + .28 * sin(a * 3.0 + r.y * 6.3) + .16 * sin(a * 5.0 + r.x * 9.0))); }
  void main() {
    if (texture2D(tSdf, vUv).r < .5) discard;
    vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), wbSunDir)), u = cross(wbSunDir, s); vec2 q = vec2(dot(vP, s), dot(vP, u)); if (uDapple > .5 && spots(q, 1.05, .50) + spots(q + 7.3, 2.3, .42) > 0.0) discard;
    gl_FragColor = vec4(1.0);
  }`;

// 资产里每张卡片是一个真四边形：在这里拆成“中心 + 两根轴 + 半宽高”，好让着色器把它转向镜头
function cardGeometry(part) {
  const g = part.geometry, P = g.attributes.position.array, U = g.attributes.uv.array, N = g.attributes.normal.array, col = g.attributes.aCol.array, aux = g.attributes.aAux.array, ix = g.index.array, n = ix.length / 6;
  const pos = new Float32Array(n * 12), uv = new Float32Array(n * 8), size = new Float32Array(n * 8), up = new Int8Array(n * 16), side = new Int8Array(n * 16), nor = new Int8Array(n * 16), k = new Uint8Array(n * 16), idx = new Uint32Array(n * 6);
  const c = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    const v = [...new Set([0, 1, 2, 3, 4, 5].map(j => ix[i * 6 + j]))]; if (v.length !== 4) throw new Error('叶卡片不是四边形：' + g.name);
    const mu = v.reduce((s, j) => s + U[j * 2], 0) / 4, mv = v.reduce((s, j) => s + U[j * 2 + 1], 0) / 4; c.set(0, 0, 0); a.set(0, 0, 0); b.set(0, 0, 0);
    const sx = v.map(j => U[j * 2] > mu ? 1 : -1), sy = v.map(j => U[j * 2 + 1] > mv ? 1 : -1);
    v.forEach((j, q) => { for (let m = 0; m < 3; m++) { const x = P[j * 3 + m] / 4; c.setComponent(m, c.getComponent(m) + x); a.setComponent(m, a.getComponent(m) + x * sx[q]); b.setComponent(m, b.getComponent(m) + x * sy[q]); } });
    const hw = a.length(), hh = b.length(); a.divideScalar(hw || 1); b.divideScalar(hh || 1);
    v.forEach((w, q) => { // 除了角的位置，四个顶点的数据一律取第一个顶点的：差一点点就会有的角被剔掉、有的没有，拉出长条
      const o = i * 4 + q, j = v[0]; pos.set([c.x, c.y, c.z], o * 3); uv.set([U[w * 2], U[w * 2 + 1]], o * 2); size.set([hw * sx[q], hh * sy[q]], o * 2);
      up.set([b.x * 127, b.y * 127, b.z * 127, col[j * 4] / 2], o * 4); side.set([a.x * 127, a.y * 127, a.z * 127, col[j * 4 + 2] / 2], o * 4); nor.set([N[j * 3] * 127, N[j * 3 + 1] * 127, N[j * 3 + 2] * 127, col[j * 4 + 1] / 2], o * 4); k.set([aux[j * 4], aux[j * 4 + 1], aux[j * 4 + 2], 0], o * 4);
    });
    const at = (x, y) => i * 4 + v.findIndex((_, q) => sx[q] === x && sy[q] === y); idx.set([at(-1, -1), at(1, -1), at(1, 1), at(-1, -1), at(1, 1), at(-1, 1)], i * 6);
  }
  const o = new THREE.InstancedBufferGeometry(); o.setAttribute('position', new THREE.BufferAttribute(pos, 3)); o.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); o.setAttribute('aSize', new THREE.BufferAttribute(size, 2));
  for (const [key, arr] of [['aUp', up], ['aSide', side], ['aN', nor]]) o.setAttribute(key, new THREE.BufferAttribute(arr, 4, true)); o.setAttribute('aK', new THREE.BufferAttribute(k, 4, true)); o.setIndex(new THREE.BufferAttribute(idx, 1)); o.userData.cards = n; return o;
}

const leafTex = {};
async function loadLeaf(gl) {
  if (leafTex.id) return leafTex; const L = new THREE.TextureLoader();
  const [id, sdf] = await Promise.all(['TEX_M4_Woods_Leaf_id.png', 'TEX_M4_Woods_Leaf_sdf.png'].map(f => L.loadAsync(new URL(f, texURL).href)));
  for (const t of [id, sdf]) { t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 4; } return Object.assign(leafTex, { id, sdf });
}
const day = MOODS.day, over = (c, m) => { const v = hex(c); return new THREE.Vector3(v.r / m.x, v.g / m.y, v.b / m.z); };
const shared = { uEye: { value: new THREE.Vector3() }, uHero: { value: new THREE.Vector4(0, 0, -1e4, 0) }, uLodK: { value: 1 } };

function leafMaterials(kind, lod, tex, solid) {
  const k = KINDS[kind], f = fadeOf(k)[lod], own = bindLight({ ...shared, tId: { value: tex.id }, tSdf: { value: tex.sdf }, uFade: { value: new THREE.Vector4(...f) }, uFlat: { value: lod }, uCull: { value: lod === 2 ? -2 : k.needle ? -.72 : -.30 }, // 针叶的裙片朝上，从坡下仰看时不能当成背面丢掉
   
    uPal: { value: [over(k.pal[0], day.shade), over(k.pal[1], day.shade), over(k.pal[2], day.mid), over(k.pal[3], day.light), over(k.pal[4], day.light)] }, uPetal: { value: [over('#FFFBF0', day.light), over('#CFCBE6', day.mid), over('#FFC4CF', day.light), over('#E18CA9', day.mid)] },
    uYear: { value: new THREE.Vector4(k.turn ?? (k.needle || k.dead ? 0 : 1), k.gold || 0, k.bare ?? (k.needle || k.dead ? 0 : k.low ? .8 : 1), 0) }, uVary: { value: k.vary * (lod === 2 ? 1.15 : 1) }, uBloom: { value: k.petal ? 1 : 0 }, uDapple: { value: k.low || k.herb || k.dead ? 0 : 1 }, uBias: { value: k.herb ? -.14 : k.low ? -.02 : k.needle ? .06 : .10 }, uCurve: { value: k.herb ? .10 : [.42, .50, .55][lod] }, uSoft: { value: [.035, .05, .08][lod] } });
  const mat = new THREE.ShaderMaterial({ name: `叶/${kind}/${lod}`, uniforms: own, vertexShader: leafVertexFull, fragmentShader: leafFragment, side: THREE.DoubleSide, alphaToCoverage: true });
  if (solid) Object.assign(mat, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  const depth = new THREE.ShaderMaterial({ name: `叶影/${kind}/${lod}`, uniforms: own, vertexShader: depthVertex, fragmentShader: depthFragment, side: THREE.DoubleSide });
  return { mat, depth };
}

// ———————————————————————————————— 一片林子：按距离把每棵树分到三级里 ————————————————————————————————
// plants：[{ kind, x, y, z, s 缩放, yaw, hang 受光偏移（林子里面暗一些）, tint [r,g,b], pink 0/1 }]
const copy = (to, i, from, j, w) => { for (let k = 0; k < w; k++) to[i * w + k] = from[j * w + k]; }, push = (attr, n) => { attr.clearUpdateRanges(); attr.addUpdateRange(0, n); attr.needsUpdate = true; };
// solid：直接画到画布上时别让半透明的边把画布的 alpha 写穿（测试台用；正式场景先画到离屏画布，不需要）
export async function buildForest(ctx, plants, { blobs = true, solid = false } = {}) {
  const [base, extra, tex] = await Promise.all([loadPack('woods'), plants.some(p => p.kind === 'cedar') ? loadPack('cedar') : { objects: {} }, loadLeaf(ctx.gl)]), pack = { ...base, objects: { ...base.objects, ...extra.objects } }, group = new THREE.Group(); group.name = '树林';
  const sets = [], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), zAxis = new THREE.Vector3(0, 0, 1), v = new THREE.Vector3(), sc = new THREE.Vector3();
  // 这张投影图的范围里，有没有离镜头远到已经换成中景卡片的树
  const ray = new THREE.Vector3(), axis = new THREE.Vector3(), wide = sc => { const e = sc.matrixWorld.elements; axis.set(e[8], e[9], e[10]); ray.set(shared.uEye.value.x - e[12], shared.uEye.value.y - e[13], shared.uEye.value.z - e[14]); return ray.addScaledVector(axis, -ray.dot(axis)).length() + sc.right > 48; };
  for (const kind of Object.keys(KINDS)) {
    const list = plants.filter(p => p.kind === kind); if (!list.length) continue;
    const k = KINDS[kind], n = list.length, A = new Float32Array(n * 4), B = new Float32Array(n * 4), C = new Float32Array(n * 3), M = new Float32Array(n * 16), h = [];
    list.forEach((p, i) => { A.set([p.x, p.y, p.z, p.s], i * 4); B.set([Math.cos(p.yaw), Math.sin(p.yaw), p.hang || 0, p.pink || 0], i * 4); C.set(p.tint || [1, 1, 1], i * 3); m4.compose(v.set(p.x, p.y, p.z), q.setFromAxisAngle(zAxis, p.yaw), sc.setScalar(p.s)); m4.toArray(M, i * 16); });
    const leaf = [0, 1, 2].map(l => pack.objects[`${kind}_leaf${l}`]), wood = ['', '1', '2'].map(l => pack.objects[`${kind}_wood${l}`]), props = leaf.find(Boolean)?.props || {}; k.h = props.h; k.r = props.r;
    const set = { kind, k, list, n, A, B, C, M, D: new Float32Array(n), O: Uint16Array.from({ length: n }, (_, i) => i), reach: (props.r || 1) * 1.2, leaves: [], woods: [] };
    leaf.forEach((o, l) => {
      if (!o) return; const g = cardGeometry(o.parts[0]), { mat, depth } = leafMaterials(kind, l, tex, solid), at = (d, w) => new THREE.InstancedBufferAttribute(new Float32Array(d.length), w).setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('iA', at(A, 4)); g.setAttribute('iB', at(B, 4)); g.setAttribute('iC', at(C, 3)); g.instanceCount = 0;
      const mesh = new THREE.Mesh(g, mat); mesh.name = `${kind}/叶${l}`; mesh.frustumCulled = false; mesh.customDepthMaterial = depth; mesh.castShadow = l < 2 && !k.herb; mesh.renderOrder = l - 3; group.add(mesh);
      const part = Math.ceil(g.userData.cards * .55) * 6, some = Math.ceil(g.userData.cards * .40) * 6, rec = { mesh, g, f: fadeOf(k)[l], l, c: 0, v: 0, a: g.attributes.iA.array, b: g.attributes.iB.array, t: g.attributes.iC.array }; set.leaves.push(rec);
      // 卡片是乱序的：画影子只用前一半；近处那张细投影图一般够不到中景的树，够得到时才画
      mesh.onBeforeShadow = (r, o, c, sc) => { g.instanceCount = rec.c; g.setDrawRange(0, sc.right < 60 ? (l && !wide(sc) ? 0 : part) : some); }; mesh.onAfterShadow = () => { g.instanceCount = rec.v; g.setDrawRange(0, Infinity); };
    });
    wood.forEach((o, l) => {
      const far = woodOf(k)[l]; if (!o || !far) return;
      const mesh = new THREE.InstancedMesh(o.parts[0].geometry, o.parts[0].material, n); mesh.name = `${kind}/干${l}`; mesh.frustumCulled = false; mesh.castShadow = l < 2; mesh.count = 0; mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); group.add(mesh); const rec = { mesh, c: 0, v: 0, m: mesh.instanceMatrix.array, near: l ? woodOf(k)[l - 1] : -1, far }; set.woods.push(rec); mesh.onBeforeShadow = () => { mesh.count = rec.c; }; mesh.onAfterShadow = () => { mesh.count = rec.v; };
    });
    sets.push(set);
  }
  const cam = ctx.camera, dir = new THREE.Vector3(), eye = new THREE.Vector3(), lastE = new THREE.Vector3(1e9, 0, 0), lastD = new THREE.Vector3(), stats = { drawn: [0, 0, 0] };
  const place = force => {
    cam.getWorldPosition(eye); cam.getWorldDirection(dir); const half = Math.tan(cam.fov * Math.PI / 360); shared.uLodK.value = half / .4663; shared.uEye.value.copy(eye);
    if (!force && eye.distanceToSquared(lastE) < .36 && dir.dot(lastD) > .9998) return; lastE.copy(eye); lastD.copy(dir);
    const kd = half / .4663, cone = Math.atan(half * Math.hypot(1, cam.aspect)) + .10, cc = Math.cos(Math.min(cone, 3)), cs = Math.sin(Math.min(cone, 3)); stats.drawn.fill(0);
    for (const s of sets) {
      for (const l of s.leaves) l.c = 0; for (const w of s.woods) w.c = 0;
      // 由近到远排：近的先画，后面被挡住的叶子就不用再算颜色。上一帧的次序基本没变，插入排序很快
      for (let i = 0; i < s.n; i++) { const x = s.A[i * 4] - eye.x, y = s.A[i * 4 + 1] - eye.y; s.D[i] = x * x + y * y; }
      for (let i = 1; i < s.n; i++) { const o = s.O[i], v = s.D[o]; let j = i - 1; while (j >= 0 && s.D[s.O[j]] > v) { s.O[j + 1] = s.O[j]; j--; } s.O[j + 1] = o; }
      // 两遍：先放画面里看得见的，再放画面外、但影子可能落进来的近树。画颜色时只画前一段，画影子时全画
      for (let pass = 0; pass < 2; pass++) {
        for (let q = 0; q < s.n; q++) {
          const i = s.O[q], x = s.A[i * 4] - eye.x, y = s.A[i * 4 + 1] - eye.y, z0 = s.A[i * 4 + 2], sz = s.A[i * 4 + 3], z = z0 - eye.z, d3 = Math.sqrt(x * x + y * y + z * z), d = d3 * kd, tall = (s.k.h || 1) * sz;
          let seen = d3 < tall * 1.5 || !api.cull;
          if (!seen) { // 镜头的视锥按圆锥算；水面倒影要画镜像画面，所以把翻到水下的镜头也算上
            const flat = x * dir.x + y * dir.y, zc = z + tall * .5, along = flat + zc * dir.z, zm = zc + 2 * eye.z - 2 * z0, low = flat - zm * dir.z, h2 = x * x + y * y, m = tall * 1.2;
            seen = Math.sqrt(Math.max(0, h2 + zc * zc - along * along)) * cc - along * cs < m || (d3 < 500 && Math.sqrt(Math.max(0, h2 + zm * zm - low * low)) * cc - low * cs < m);
          }
          if (pass ? seen || d3 > 90 : !seen) continue;
          for (const l of s.leaves) if ((!pass || l.mesh.castShadow) && d > l.f[0] - 6 && d < l.f[3] + 6) { copy(l.a, l.c, s.A, i, 4); copy(l.b, l.c, s.B, i, 4); copy(l.t, l.c, s.C, i, 3); l.c++; if (!pass) stats.drawn[l.l]++; }
          for (const w of s.woods) if ((!pass || w.mesh.castShadow) && d >= w.near && d < w.far) { copy(w.m, w.c, s.M, i, 16); w.c++; }
        }
        if (!pass) { for (const l of s.leaves) l.v = l.c; for (const w of s.woods) w.v = w.c; }
      }
      for (const l of s.leaves) { l.g.instanceCount = l.v; l.mesh.visible = l.c > 0; if (l.c) { const t = l.g.attributes; push(t.iA, l.c * 4); push(t.iB, l.c * 4); push(t.iC, l.c * 3); } }
      for (const w of s.woods) { w.mesh.count = w.v; w.mesh.visible = w.c > 0; if (w.c) push(w.mesh.instanceMatrix, w.c * 16); }
    }
  };
  const api = { group, place, sets, stats, cull: true }; return api;
}

// ———————————————————————————————— 落点 ————————————————————————————————
// 全部参数在这里：想挪林子、改疏密、加造型树，只改这张表。坐标为世界米；角度为度。
export const LAYOUT = {
  seed: 20261224, edge: 1385,
  // 村子附近不撒随机树，只种下面 solo 里点名的几棵
  village: { x: -82, y: 22, rx: 92, ry: 92 },
  // 主镜头的视线走廊：以机位为圆心，朝看点左右各 half 度、reach 米以内不种会挡住远山的树
  sight: { hero: { half: 27, reach: 260 }, village: { half: 24, reach: 190 }, aerial: { half: 16, reach: 130 } },
  // 造型树：[树种, x, y, 缩放, 朝向]
  solo: [['oak', -27.5, -60.5, 1.0, 40], ['oak', -140, 68, 1.12, 200], ['linden', -114, 4, 1.0, 90], ['linden', -148, 44, .95, 10], ['oak', -52, 98, .95, 120], ['birch', -104, 60, .92, 0], ['birch', -100, 64.5, .78, 200], ['leaner', 46, -40, 1.0, 200], ['linden', 52, 26, 1.02, 30], ['birch', 40, 62, .95, 80], ['birch', 45, 66, .8, 300], ['oak', 66, 78, 1.05, 260], ['leaner', -152, -52, .95, 330], ['larch', -178, -20, .9, 0]],
  // 成排的钻天杨：[x0, y0, x1, y1, 棵数]
  rows: [[-158, -8, -160, 30, 7], [18, -92, 74, -128, 9], [96, 60, 150, 128, 10], [-232, -150, -150, -190, 11]],
  // 山脚针叶林带：中心、沿等高线的半长、垂直方向半宽、棵数；up 越大往上坡稀得越快
  belts: [{ x: -330, y: 330, a: 138, b: 58, n: 235, up: .75 }, { x: -430, y: 250, a: 118, b: 54, n: 180, up: .75 }, { x: -180, y: 330, a: 104, b: 46, n: 150, up: .7 }, { x: -640, y: 60, a: 130, b: 44, n: 100, up: .7 }, { x: 60, y: 520, a: 140, b: 46, n: 115, up: .5 }],
  // 阔叶林：在格子里撒林子中心，沿等高线拉长成带
  // fixed：点名的林子 [x, y, 半长, 半宽, 类型, 冷暖, 深浅]，给主镜头两侧的山坡铺出层次；其余随机撒
  groves: { fixed: [[34, 226, 62, 17, 'broad', -.3, -.08], [-268, 82, 74, 19, 'broad', .1, -.06], [-214, 182, 66, 16, 'broad', -.5, -.12], [150, 250, 80, 20, 'broad', .3, 0], [-300, -60, 70, 22, 'birch', .2, 0], [96, -210, 78, 24, 'broad', -.2, -.05], [230, 60, 60, 20, 'broad', -.55, -.10], [-120, -250, 84, 24, 'broad', .1, -.04]], cell: 215, keep: .74, a: [42, 104], b: [15, 30], gap: 5.8, max: 1180, near: 950 },
  lone: { n: 120, gap: 46 }, river: { osier: 150, trees: 46 }, edgeShrub: .62, floor: .85, logs: 16, stumps: 16,
  mix: { broad: { linden: .46, oak: .24, birch: .12, leaner: .06, poplar: .04, larch: .08 }, birch: { birch: .74, linden: .16, spruce2: .10 }, high: { spruce: .34, spruce2: .22, larch: .24, birch: .12, pine: .08 }, conifer: { spruce: .52, spruce2: .28, larch: .14, pine: .06 } },
};
const TREES = new Set(['oak', 'linden', 'leaner', 'poplar', 'birch', 'spruce', 'spruce2', 'larch', 'pine']);
function noise2(x, y) {
  const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); }, ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  return (h(ix, iy) * (1 - u) + h(ix + 1, iy) * u) * (1 - v) + (h(ix, iy + 1) * (1 - u) + h(ix + 1, iy + 1) * u) * v;
}
const segDist = (x, y, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0, 1); return Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t); };

export function scatter({ terrain, site }, L = LAYOUT) {
  const rnd = rng32(L.seed), R = (a, b) => a + (b - a) * rnd(), out = [], n = new THREE.Vector3(), CELL = 12, grid = new Map(), gk = (x, y) => Math.floor(x / CELL) * 4096 + Math.floor(y / CELL);
  const crowd = (x, y, gap) => { const c = Math.ceil(gap / CELL); for (let i = -c; i <= c; i++) for (let j = -c; j <= c; j++) for (const p of grid.get(gk(x + i * CELL, y + j * CELL)) || []) if (Math.hypot(p.x - x, p.y - y) < gap * .5 * (1 + p.room)) return true; return false; };
  const wet = (x, y, r) => { if (terrain.water(x, y) > terrain.NONE + 1) return true; for (let i = 0; i < 8; i++) if (terrain.water(x + r * Math.cos(i * .785), y + r * Math.sin(i * .785)) > terrain.NONE + 1) return true; return false; };
  const cams = Object.entries(L.sight).map(([k, v]) => { const c = site?.cams?.[k]; return c && { ...v, x: c.eye[0], y: c.eye[1], az: Math.atan2(c.look[1] - c.eye[1], c.look[0] - c.eye[0]) }; }).filter(Boolean);
  // 离场景里别的东西够不够远。tall：会挡视线的树；solo：造型树，允许进村、允许在走廊边上
  const clear = (x, y, { tall = true, solo = false, pad = 0 } = {}) => {
    if (!site) return true;
    for (const b of site.buildings) { const c = Math.cos(b.yaw), s = Math.sin(b.yaw), dx = x - b.x, dy = y - b.y, u = Math.max(0, Math.abs(dx * c + dy * s) - b.w / 2), v = Math.max(0, Math.abs(-dx * s + dy * c) - b.d / 2); if (Math.hypot(u, v) < (tall ? 9 : 4) + pad) return false; }
    for (const p of site.paths) for (let i = 1; i < p.p.length; i++) if (segDist(x, y, p.p[i - 1], p.p[i]) < p.w / 2 + (tall ? 3 : 1.4)) return false;
    for (const c of site.cherries) if (Math.hypot(x - c.x, y - c.y) < (c.kind === 0 ? 15 : 9) * (tall ? 1 : .55)) return false;
    const f = site.flock; if (((x - f.x) / (f.rx + 9)) ** 2 + ((y - f.y) / (f.ry + 9)) ** 2 < 1) return false;
    for (const [o, r] of [[site.plaza, site.plaza.r + 6], [site.pier, 9], [site.bridge, 15], [site.spawn, tall ? 9 : 4], ...site.protect.map(p => [p, p.r + 5])]) if (Math.hypot(x - o.x, y - o.y) < r) return false;
    if (solo) return true;
    const w = L.village; if (((x - w.x) / w.rx) ** 2 + ((y - w.y) / w.ry) ** 2 < 1) return false;
    if (tall) for (const c of cams) { const dx = x - c.x, dy = y - c.y, d = Math.hypot(dx, dy); if (d > c.reach) continue; if (d < 22 || Math.abs(Math.atan2(Math.sin(Math.atan2(dy, dx) - c.az), Math.cos(Math.atan2(dy, dx) - c.az))) < c.half * Math.PI / 180) return false; }
    return true;
  };
  const ground = (x, y, { steep = .80, green = .06, low = 3, bank = 3.5 } = {}) => {
    if (Math.abs(x) > L.edge || Math.abs(y) > L.edge) return null; const z = terrain.height(x, y); if (z < low || z > 330 || terrain.green(x, y) < green || terrain.normal(x, y, n).z < steep || wet(x, y, bank)) return null; return z;
  };
  const put = (kind, x, y, z, s, room, o = {}) => { const p = { kind, x, y, z: z - (TREES.has(kind) ? .10 : .04), s, yaw: rnd() * 6.283, room, hang: 0, tint: [1, 1, 1], pink: 0, ...o }; const k = gk(x, y); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(p); out.push(p); return p; };
  const pick = m => { let r = rnd(), last; for (const [k, v] of Object.entries(m)) { last = k; if ((r -= v) <= 0) return k; } return last; };
  const tintOf = (h, v) => [1 + .16 * h + v, 1 + .03 * h + v, 1 - .20 * h + v], own = g => { const h = g[0] + R(-.35, .35), v = g[1] + R(-.05, .05); return tintOf(h, v); };
  const contour = (x, y) => { const e = 9, dx = terrain.height(x + e, y) - terrain.height(x - e, y), dy = terrain.height(x, y + e) - terrain.height(x, y - e), l = Math.hypot(dx, dy); return l < .05 ? [1, 0] : [-dy / l, dx / l]; }; // 沿等高线的方向；它左手边（逆时针 90°）是下坡

  // 1) 造型树和成排的杨树
  for (const [kind, x, y, s, deg] of L.solo) { const z = ground(x, y, { steep: .7, green: -1 }); if (z !== null && clear(x, y, { solo: true })) { put(kind, x, y, z, s, 1, { yaw: deg * Math.PI / 180, tint: own([0, 0]) }); for (let i = 0, a = rnd() * 6; i < 4; i++) { a += R(1, 2); const r = R(1.3, 3.2), u = x + r * Math.cos(a), v = y + r * Math.sin(a), zz = ground(u, v, { green: -1 }); if (zz !== null && clear(u, v, { tall: false, solo: true })) put(['butterbur', 'fern', 'broadgrass', 'fern2'][i], u, v, zz, R(.8, 1.15), .1, { hang: -.1 }); } } }
  for (const [x0, y0, x1, y1, m] of L.rows) for (let i = 0; i < m; i++) { const t = i / (m - 1), x = x0 + (x1 - x0) * t + R(-.5, .5), y = y0 + (y1 - y0) * t + R(-.5, .5), z = ground(x, y, { steep: .7 }); if (z !== null && clear(x, y, { solo: true }) && !crowd(x, y, 4.5)) put('poplar', x, y, z, R(.84, 1.08), .55, { tint: own([.1, 0]) }); }

  // 2) 一片林子：椭圆，沿等高线拉长；外圈灌木、林下蕨草。返回种下多少棵
  const grove = (cx, cy, a, b, want, mix, { up = 0, gap = 7.4, steep = .80, green = .06, tint = [0, 0], shrubs = true } = {}) => {
    const [ux, uy] = contour(cx, cy); let got = 0;
    for (let i = 0; i < want * 7 && got < want; i++) {
      const q = rnd() ** .62 * 1.06, th = rnd() * 6.283, p = q * Math.cos(th) * a, r = q * Math.sin(th) * b, bend = (p / a) ** 2 * b * .55; // 带子略弯，不是标准椭圆
      const x = cx + ux * p - uy * (r + bend), y = cy + uy * p + ux * (r + bend), edge = q + (noise2(x / 21, y / 21) - .5) * .55; if (edge > 1) continue;
      if (up && r < 0 && rnd() < up * (-r / b)) continue;                                                             // 负的一侧是上坡：越往上越稀
      const kind = pick(edge > .78 && mix.linden ? L.mix.birch : mix), room = kind === 'oak' ? 1.35 : kind === 'linden' ? 1.08 : kind === 'poplar' ? .55 : kind === 'birch' ? .72 : .78;
      const g = gap * (up ? 1 + .5 * Math.max(0, -r / b) : 1); if (crowd(x, y, g * .5 * (1 + room)) || !clear(x, y)) continue; const z = ground(x, y, { steep, green }); if (z === null) continue;
      put(kind, x, y, z, R(.76, 1.12) * (1.04 - .22 * smooth(edge, .6, 1)), room, { hang: -.16 * (1 - smooth(edge, .35, .85)), tint: own(tint) }); got++;
      if (rnd() < L.floor * .5) { const u = x + R(-3.4, 3.4), v = y + R(-3.4, 3.4), zz = ground(u, v, { steep }); if (zz !== null && clear(u, v, { tall: false })) put(pick({ fern: .5, fern2: .25, butterbur: .13, broadgrass: .12 }), u, v, zz, R(.8, 1.35), .1, { hang: -.12 }); }
      if (shrubs && edge > .62 && rnd() < L.edgeShrub) { const o = R(3.0, 5.4), dx = ux * Math.cos(th) * b - uy * Math.sin(th) * a, dy = uy * Math.cos(th) * b + ux * Math.sin(th) * a, l = Math.hypot(dx, dy) || 1, u = x + dx / l * o, v = y + dy / l * o, zz = ground(u, v, { steep }); if (zz !== null && clear(u, v, { tall: false }) && !crowd(u, v, 2.6)) put(rnd() < .72 ? 'bush' : 'bloom', u, v, zz, R(.8, 1.45), .2, { pink: +(noise2(u / 60, v / 60) > .5), tint: own(tint) }); }
    }
    return got;
  };
  for (const b of L.belts) grove(b.x, b.y, b.a, b.b, b.n, L.mix.conifer, { up: b.up, gap: 5.6, steep: .66, green: .015, tint: [R(-.35, .1), R(-.10, .02)], shrubs: false });
  const G2 = L.groves, seeds = []; for (let gy = -L.edge; gy < L.edge; gy += G2.cell) for (let gx = -L.edge; gx < L.edge; gx += G2.cell) seeds.push([gx + R(.1, .9) * G2.cell, gy + R(.1, .9) * G2.cell]);
  const v0 = L.village; seeds.sort((p, q) => Math.hypot(p[0] - v0.x, p[1] - v0.y) - Math.hypot(q[0] - v0.x, q[1] - v0.y)); let total = 0; // 从村子往外种，名额先给看得见的地方
  for (const [x, y, a, b, type, hue, v] of G2.fixed) total += grove(x, y, a, b, Math.round(a * b * Math.PI / 46), L.mix[type], { tint: [hue, v], gap: G2.gap });
  for (const [x, y] of seeds) {
    if (total >= G2.max) break; if (rnd() > G2.keep || noise2(x / 420 + 5, y / 420 + 2) < .30) continue; const z = ground(x, y, { steep: .74, green: .05 }); if (z === null) continue;
    const far = Math.hypot(x - v0.x, y - v0.y), a = R(...G2.a), b = R(...G2.b), high = z > 120, type = high ? 'high' : rnd() < .2 ? 'birch' : 'broad'; total += grove(x, y, a, b, Math.round(a * b * Math.PI / 47 * (far > G2.near ? .60 : .84)), L.mix[type], { tint: [R(-.75, .55), R(-.17, .05)], gap: far > G2.near ? 8.0 : G2.gap });
  }
  // 3) 孤立木：草坡上单独一棵，脚下几丛灌木
  for (let i = 0, got = 0; i < L.lone.n * 14 && got < L.lone.n; i++) { const a = rnd() * 6.283, r = 60 + 1240 * rnd() ** .8, x = v0.x + r * Math.cos(a), y = v0.y + r * Math.sin(a), z = ground(x, y); if (z === null || crowd(x, y, L.lone.gap) || !clear(x, y)) continue; put(pick({ oak: .44, linden: .22, leaner: .16, birch: .10, pine: .08 }), x, y, z, R(.86, 1.16), 1, { tint: own([R(-.3, .4), 0]) }); got++; for (let k = 0; k < 2; k++) { const u = x + R(-6, 6), v = y + R(-6, 6), zz = ground(u, v); if (zz !== null && rnd() < .55 && clear(u, v, { tall: false })) put(rnd() < .5 ? 'bush' : 'bloom', u, v, zz, R(.7, 1.2), .2, { pink: +(rnd() < .5) }); } }
  // 4) 河岸：离水 2–7 米的河柳、大叶草，隔一段一棵树
  for (let i = 0, a = 0, b = 0; i < 26000 && (a < L.river.osier || b < L.river.trees); i++) {
    const x = R(-760, 860), y = R(-620, 660); if (terrain.water(x, y) > terrain.NONE + 1 || !wet(x, y, 7.5)) continue;
    const dry = !wet(x, y, 4.6); if (dry && b < L.river.trees && !crowd(x, y, 26) && clear(x, y)) { const z = ground(x, y, { steep: .72, bank: 4.4, low: 1.5 }); if (z !== null) { put(pick({ leaner: .34, birch: .40, linden: .26 }), x, y, z, R(.8, 1.05), 1, { tint: own([.1, 0]) }); b++; continue; } }
    if (a < L.river.osier && !wet(x, y, 1.6) && noise2(x / 34, y / 34) > .42 && !crowd(x, y, 5) && clear(x, y, { tall: false })) { const z = ground(x, y, { steep: .60, bank: 1.5, low: 1 }); if (z === null) continue; put('osier', x, y, z, R(.62, 1.1), .3, { tint: own([-.45, -.05]) }); a++; for (let k = 0; k < 2; k++) { const u = x + R(-3, 3), v = y + R(-3, 3), zz = ground(u, v, { steep: .6, bank: .7, low: 1 }); if (zz !== null && clear(u, v, { tall: false })) put(rnd() < .5 ? 'butterbur' : 'broadgrass', u, v, zz, R(.9, 1.35), .1); } }
  }
  // 5) 倒木、树桩：林子边上
  const inWood = out.filter(p => TREES.has(p.kind) && p.hang < -.02); for (const [kind, m] of [['log', L.logs], ['stump', L.stumps]]) for (let i = 0, got = 0; i < m * 30 && got < m && inWood.length; i++) { const t = inWood[Math.floor(rnd() * inWood.length)], a = rnd() * 6.283, x = t.x + 4.2 * Math.cos(a), y = t.y + 4.2 * Math.sin(a), z = ground(x, y, { steep: .93 }); if (z === null || crowd(x, y, 3.2) || !clear(x, y, { tall: false })) continue; const c = contour(x, y); put(kind, x, y, z, R(.85, 1.15), .3, kind === 'log' ? { yaw: Math.atan2(c[1], c[0]) } : {}); got++; } // 倒木顺着等高线躺，两头不悬空
  return out;
}

// ———————————————————————————————— 远处的树影 ————————————————————————————————
// 实时投影只到一百多米；再远的地方每棵树脚下贴一块顺坡的暗草色，边缘是叶形，太阳转了它跟着转
function makeBlobs(plants) {
  const list = plants.filter(p => TREES.has(p.kind)), g = new THREE.InstancedBufferGeometry(), A = new Float32Array(list.length * 4), B = new Float32Array(list.length * 4);
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  list.forEach((p, i) => { A.set([p.x, p.y, p.z, (KINDS[p.kind].r || 4) * p.s * .92], i * 4); B.set([p.gx || 0, p.gy || 0, (KINDS[p.kind].h || 12) * p.s, i * .37 % 1], i * 4); });
  g.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(B, 4)); g.instanceCount = list.length;
  const mat = new THREE.ShaderMaterial({ name: '远处树影', transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: bindLight({ ...shared, uGrass: { value: over('#2E6A2A', day.shade) } }),
    vertexShader: `${lightGLSL} attribute vec4 iA, iB; uniform vec3 uEye; uniform float uLodK; varying vec3 vP; varying vec3 vQ;
      void main() {
        float d = distance(iA.xyz, uEye); vec2 s = -wbSunDir.xy / max(wbSunDir.z, .22), u = normalize(s), v = vec2(-u.y, u.x); float tall = iB.z * .5 * length(s), len = iA.w + tall * .55;
        vec2 q = u * (position.x * len + tall * .75) + v * position.y * iA.w; vec3 p = vec3(iA.xy + q, iA.z + dot(q, iB.xy) + .45); vP = p; vQ = vec3(position.xy * 1.0, iB.w * 40.0);
        gl_Position = d < 95.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `${lightGLSL} uniform vec3 uGrass; varying vec3 vP; varying vec3 vQ;
      void main() {
        float a = atan(vQ.y, vQ.x), r = length(vQ.xy) * (1.0 + .07 * sin(a * 5.0 + vQ.z) + .05 * sin(a * 11.0 - vQ.z)); float d = distance(vP, cameraPosition);
        float k = (1.0 - smoothstep(.80, .92, r)) * smoothstep(100.0, 150.0, d) * mix(.35, 1.0, wbCloudShade(vP.xy)); if (k < .01) discard;
        gl_FragColor = vec4(wbHaze(uGrass * wbShade, vP, cameraPosition), k * .82);
        #include <colorspace_fragment>
      }` });
  const m = new THREE.Mesh(g, mat); m.name = '远处树影'; m.frustumCulled = false; m.renderOrder = 1; return m;
}

// ———————————————————————————————— 正式场景 ————————————————————————————————
export async function createWoods(ctx) {
  const plants = scatter(ctx), n = new THREE.Vector3(); for (const p of plants) { ctx.terrain.normal(p.x, p.y, n); p.gx = -n.x / n.z; p.gy = -n.y / n.z; }
  const F = await buildForest(ctx, plants, { solid: ctx.solid }), trees = plants.filter(p => TREES.has(p.kind)).map(p => ({ kind: p.kind, x: p.x, y: p.y, z: p.z, s: p.s, h: KINDS[p.kind].h * p.s, r: KINDS[p.kind].r * p.s }));
  F.group.name = '林木'; F.group.add(makeBlobs(plants)); ctx.scene.add(F.group);
  // 树干挡路；倒木按盒子，能站上去
  for (const p of plants) {
    const t = KINDS[p.kind].trunk, c = Math.cos(p.yaw), s = Math.sin(p.yaw);
    if (t) ctx.colliders.addCyl({ x: p.x + (t[1] * c - t[2] * s) * p.s * .5, y: p.y + (t[1] * s + t[2] * c) * p.s * .5, z0: p.z - 1, z1: p.z + t[3] * p.s, r: t[0] * p.s });
    else if (p.kind === 'log') ctx.colliders.addBox({ c: [p.x, p.y, p.z + .36 * p.s], h: [2.6 * p.s, .36 * p.s, .36 * p.s], yaw: p.yaw }); else if (p.kind === 'stump') ctx.colliders.addCyl({ x: p.x, y: p.y, z0: p.z - .5, z1: p.z + .58 * p.s, r: .44 * p.s });
  }
  // 穿过灌木、树冠时枝叶沙沙响
  const soft = new Map(), key = (x, y) => Math.floor(x / 10) * 8192 + Math.floor(y / 10); for (const p of plants) if (!KINDS[p.kind].dead) { const k = key(p.x, p.y); if (!soft.has(k)) soft.set(k, []); soft.get(k).push(p); }
  let quiet = 0; const at = new THREE.Vector3();
  const rustle = dt => {
    const h = ctx.hero; if (!h) return; at.copy(h.pos).z += (h.height || 1.5) * .5; const fly = h.state === 'fly', sp = h.speed || 0; shared.uHero.value.set(at.x, at.y, at.z, fly ? 2.4 + Math.min(1.6, sp * .06) : 1.25);
    if ((quiet -= dt) > 0 || sp < 1) return;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const p of soft.get(key(at.x + i * 10, at.y + j * 10)) || []) { const k = KINDS[p.kind], r = k.r * p.s, H = k.h * p.s, dz = at.z - p.z, inn = TREES.has(p.kind) ? dz > H * .34 && dz < H && Math.hypot(at.x - p.x, at.y - p.y) < r * .9 : dz < H && Math.hypot(at.x - p.x, at.y - p.y) < r * .85; if (inn) { quiet = fly ? .35 : .45; ctx.fx?.emit('sound', { id: 'rustle', pos: at, gain: Math.min(1, .25 + sp * .05) }); return; } }
  };
  F.place(true); return { group: F.group, trees, plants, forest: F, update(dt) { rustle(dt); F.place(); } };
}

// ———————————————————————————————— 测试台 ————————————————————————————————
//   kind=oak 单株；all=1 混合小林子；row=1 全部树种排开；force=0|1|2 只看某一级；world=1 载入真实地形和正式落点
export async function bench(ctx) {
  if (ctx.params.get('world')) {
    const [{ loadWorld }, { buildTerrain }, { loadTile, meanColor }] = await Promise.all([import('../world.js'), import('../terrain.js'), import('../flora.js')]), [meadow, cliff] = await Promise.all([loadTile('TEX_Ground_Meadow'), loadTile('TEX_Cliff')]);
    const world = await loadWorld(ctx.scene, { fly: { meadow, cliff, meadowMean: meanColor(meadow.image), cliffMean: meanColor(cliff.image) } }); ctx.terrain = buildTerrain(world, world.userData.textures.TEX_Terrain_Core.image); ctx.solid = true;
    for (const b of ctx.site.buildings) { const m = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.d, 5), new THREE.MeshBasicMaterial({ color: '#C9A877' })); m.position.set(b.x, b.y, b.z + 2.5); m.rotation.z = b.yaw; ctx.scene.add(m); } // 房子先用盒子占位
    for (const c of ctx.site.cherries) { const m = new THREE.Mesh(new THREE.SphereGeometry(c.kind ? 3.4 : 8, 10, 8), new THREE.MeshBasicMaterial({ color: '#F3B9C8' })); m.position.set(c.x, c.y, c.z + (c.kind ? 5 : 11)); ctx.scene.add(m); }
    const t = performance.now(), W = await createWoods(ctx); ctx.woods = W.forest; ctx.woodsApi = W; const count = {}; for (const p of W.plants) count[p.kind] = (count[p.kind] || 0) + 1; W.count = count; W.took = performance.now() - t; return W;
  }
  const p = ctx.params, plants = [], rnd = rng32(5), put = (kind, x, y, s = 1, o = {}) => plants.push({ kind, x, y, z: ctx.terrain.height(x, y), s, yaw: rnd() * 6.28, ...o });
  if (p.get('kind')) p.get('kind').split(',').forEach((k, i) => put(k, i * 14, 0, 1, { yaw: +(p.get('yaw') || 0) }));
  else if (p.get('row')) Object.keys(KINDS).slice(0, 9).forEach((k, i) => put(k, (i - 4) * 13, 0, 1, { yaw: 0 }));
  else for (let i = 0; i < 34; i++) { const a = i * 2.4, r = 5.4 * Math.sqrt(i + 1.5); put(['oak', 'linden', 'birch', 'linden', 'leaner', 'poplar', 'spruce', 'bush', 'bloom', 'osier', 'larch', 'pine'][Math.floor(rnd() * 12)], r * Math.cos(a), r * Math.sin(a), .8 + rnd() * .35, { pink: +(rnd() < .5), hang: -.12 * rnd() }); }
  if (p.get('low')) ['bush', 'bloom', 'osier', 'fern', 'fern2', 'butterbur', 'broadgrass', 'log', 'stump'].forEach((k, i) => put(k, (i - 4) * 3.4, -2, 1, { yaw: 0, pink: i & 1 }));
  if (p.get('force')) { const l = +p.get('force'), on = [-30, -20, 1e8, 2e8], off = [1e8, 2e8, 1e9, 2e9]; for (const f of Object.values(FADE)) for (let i = 0; i < 3; i++) f[i] = i === l ? on : off; for (const w of Object.values(WOOD)) for (let i = 0; i < 3; i++) w[i] = i < l ? -1 : 1e9; }
  const F = await buildForest(ctx, plants, { solid: true }); ctx.scene.add(F.group); F.place(true); ctx.woods = F;
  return { update() { F.place(); } };
}
