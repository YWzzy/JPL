// 镰仓的草木：枝片（atlas.py 用真叶片拍的枝条）按骨架挂在灌木、树、藤上；近处草地是一根根立着的草。
// 数据：green_*.bin（两片街区，每片枝叶 36 字节）、trees.bin（外圈整树原型）、green_c / green_n.webp（图集：颜色+镂空、法线+遮蔽）。
import * as THREE from 'three';
import { bind, litGLSL } from './look.js';
import { capGLSL } from './place.js';

const REC = 36, eye = { value: new THREE.Vector3() }, atlas = { tC: { value: null }, tN: { value: null } };
// 远处少画几片、每片放大：越靠后的片越先收掉
const share = d => Math.min(1, Math.max(.10, (22 / Math.max(d, 1)) ** .85));

export async function loadAtlas(get, base, gl) {
  const [c, n] = await Promise.all(['green_c.webp', 'green_n.webp'].map(f => get(f, base).then(r => r.blob()).then(b => createImageBitmap(b, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))));
  for (const [k, b] of [['tC', c], ['tN', n]]) { const t = new THREE.Texture(b); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = k === 'tC' ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy()); t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; atlas[k].value = t; }
}

// 一条记录 → 6 个顶点 4 个面，沿枝条方向微微弯下去。12、13 号格是花球，永远朝着镜头
export function cards(buf, start, n) {
  const D = new DataView(buf, start, n * REC), V = n * 6, P = new Float32Array(V * 3), O = new Float32Array(V * 3), dir = new Int8Array(V * 4), face = new Int8Array(V * 4), puff = new Int8Array(V * 4), uv = new Uint16Array(V * 2), tint = new Uint8Array(V * 4), lamp = new Uint8Array(V * 4), I = new (V > 65535 ? Uint32Array : Uint16Array)(n * 12), box = new THREE.Box3(), q = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    const o = i * REC, f = k => D.getFloat32(o + k * 4, true), b = k => D.getInt8(o + k), u = k => D.getUint8(o + k), cell = u(15), ball = cell === 12 || cell === 13, L = D.getUint16(o + 24, true) / 65535 * 8, W = D.getUint16(o + 26, true) / 65535 * 8, d = [b(12) / 127, b(13) / 127, b(14) / 127], c = [b(16) / 127, b(17) / 127, b(18) / 127], s = [d[1] * c[2] - d[2] * c[1], d[2] * c[0] - d[0] * c[2], d[0] * c[1] - d[1] * c[0]], rank = Math.round((i + .5) / n * 125) + 1, cx = cell % 4, cy = 3 - (cell >> 2);
    box.expandByPoint(q.set(f(0) + d[0] * L * .5, f(1) + d[1] * L * .5, f(2) + d[2] * L * .5));
    for (let r = 0; r < 3; r++) for (let e = 0; e < 2; e++) {
      const v = i * 6 + r * 2 + e, t = r / 2, x = e - .5;
      for (let k = 0; k < 3; k++) { P[v * 3 + k] = f(k) + (ball ? d[k] * L * .5 : 0); O[v * 3 + k] = ball ? [x * W, (t - .5) * L, 0][k] : d[k] * L * t + s[k] * W * x - c[k] * L * .13 * t * t; }
      dir.set([b(12), b(13), b(14), ball ? -rank : rank], v * 4); face.set([b(16), b(17), b(18), u(19) >> 1], v * 4); puff.set([b(20), b(21), b(22), D.getUint8(o + 23) >> 1], v * 4); uv.set([(cx + .004 + .992 * e) / 4 * 65535, (cy + .004 + .992 * t) / 4 * 65535], v * 2); tint.set([u(28), u(29), u(30), u(31)], v * 4); lamp.set([u(32), u(33), u(34), u(35)], v * 4);
    }
    for (let r = 0; r < 2; r++) { const a = i * 6 + r * 2; I.set([a, a + 1, a + 3, a, a + 3, a + 2], i * 12 + r * 6); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('aOff', new THREE.BufferAttribute(O, 3)); g.setAttribute('aDir', new THREE.BufferAttribute(dir, 4, true)); g.setAttribute('aFace', new THREE.BufferAttribute(face, 4, true)); g.setAttribute('aPuff', new THREE.BufferAttribute(puff, 4, true)); g.setAttribute('aUv', new THREE.BufferAttribute(uv, 2, true)); g.setAttribute('aTint', new THREE.BufferAttribute(tint, 4, true)); g.setAttribute('aLamp', new THREE.BufferAttribute(lamp, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
  g.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += 1; g.userData.n = n; return g;
}

const vertex = depth => `attribute vec3 aOff; attribute vec4 aDir, aFace, aPuff, aTint, aLamp; attribute vec2 aUv; uniform vec3 uEye; varying vec2 vUv; varying vec3 vP; ${depth ? '' : 'varying vec3 vT, vB, vF, vPuff, vTint, vLamp; varying vec4 vK;'} uniform float wbTime; uniform vec4 wbRain;
  void main() {
    mat4 M = modelMatrix;
    #ifdef USE_INSTANCING
      M = M * instanceMatrix;
    #endif
    vec4 c = M * vec4(position, 1.0); mat3 R = mat3(M); float size = length(R[0]), rank = abs(aDir.w), d = distance(uEye, c.xyz) / max(size, .3), k = clamp(pow(22.0 / max(d, 1.0), .85), .10, 1.0), in1 = clamp((k - rank) * 14.0 + 1.0, 0.0, 1.0), grow = min(1.0 / sqrt(k), 2.7) * in1; bool ball = aDir.w < 0.0;
    vec3 B = normalize(R * aDir.xyz), F = normalize(R * aFace.xyz), T = normalize(cross(B, F)), off;
    if (ball) { vec3 f = normalize(uEye - c.xyz); T = normalize(cross(vec3(0.0, 0.0, 1.0), f)); B = cross(f, T); F = f; off = (T * aOff.x + B * aOff.y) * size; } else off = R * aOff;
    float v = clamp(fract(aUv.y * 4.0 + .002), 0.0, 1.0), ph = dot(c.xy, vec2(.61, .43)) + aPuff.w * 5.0, gust = .55 + .45 * sin(wbTime * .37 + dot(c.xy, vec2(.045, .03))), s = (sin(wbTime * 1.35 + ph) * .6 + sin(wbTime * 3.3 + ph * 2.7) * .4) * gust * (1.0 + 2.6 * wbRain.y);
    vec3 w = c.xyz + off * grow + (vec3(.80, .60, -.12) * s * .030 + F * sin(wbTime * 5.1 + ph * 4.0) * .008) * aLamp.a * (.35 + v) * min(size, 2.0); vP = w; vUv = aUv;
    ${depth ? '' : 'vT = T; vB = B; vF = F; vPuff = normalize(R * aPuff.xyz); vTint = aTint.rgb * 2.0; vLamp = aLamp.rgb * aLamp.rgb * 6.0; vK = vec4(aTint.a * aTint.a * 1.6, max(aFace.w * 2.0, 0.0), aPuff.w * 2.0, ball ? 1.0 : 0.0);'}
    gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
  }`;
// 缩小以后镂空会越来越稀，按缩小的级数补回来；再用屏幕导数把边收紧，交给多重采样去抗锯齿
const cut = `uniform sampler2D tC, tN; varying vec2 vUv; float leafA(out vec4 t) { t = texture2D(tC, vUv); vec2 dx = dFdx(vUv * 2048.0), dy = dFdy(vUv * 2048.0); float mip = max(0.0, .5 * log2(max(dot(dx, dx), dot(dy, dy)))); float a = t.a * (1.0 + mip * .22); return clamp((a - .42) / max(fwidth(a), .02) + .5, 0.0, 1.0); }`;

const leafGLSL = `
  vec3 kmLeaf(vec3 a, vec3 N, vec3 puff, vec3 p, vec3 l, float sky, vec3 lamp, float gl, float thin, float vis) {
    vec3 V = normalize(cameraPosition - p), L = wbSunDir; float open = wbOpenAt(p), wet = wbRain.x * open; a *= mix(1.0, .72, wet); gl = mix(gl, .9, wet);
    if (wbSnow.x > .002) { float k = smoothstep(.45, .85, wbSnow.x * open * smoothstep(-.1, .7, puff.z) + (kmN(p * 5.0) - .5) * .5) * smoothstep(.2, .7, N.z); a = mix(a, vec3(.80, .84, .90), k); thin *= 1.0 - k; }
    float nl = dot(N, L), ndl = max(nl, 0.0) * .78 + max(dot(puff, L), 0.0) * .22, back = max(-nl, 0.0) * .50 + pow(max(dot(-V, L), 0.0), 5.0) * .55, nv = max(dot(N, V), 0.0);
    vec3 c = a * (kmAmb * sky * mix(.72, 1.18, N.z * .5 + .5) + kmSun * vis * ndl + lamp * kmLamp * 1.15 + kmGlow(l, N)); c += a * vec3(1.35, 1.45, .55) * kmSun * vis * back * thin;
    vec3 R = reflect(-V, N); float F = .035 + .965 * pow(1.0 - nv, 5.0); vec3 r = kmMirror(R); r = mix(r, vec3(dot(r, vec3(.3, .59, .11))), .45); c = mix(c, r * min(sky, 1.0), min(F * gl, .16 + .3 * wet)); c += kmSun * vis * pow(max(dot(R, L), 0.0), 26.0) * gl * .16;
    if (wbFire.w > .002) c = wbFireLit(c, p); return c;
  }`;

// where: 'in' 屏障里的街区；'out' 外圈——镜头在里面时写实，镜头在外面时跟着手绘的世界走
const pair = where => {
  const uniforms = bind({ ...atlas, uEye: eye }), side = THREE.DoubleSide, keep = where === 'in' ? '0.0' : '1e9' /* 外圈的位置本来就避开了街区 */;
  const mat = new THREE.ShaderMaterial({ name: '镰仓/枝片/' + where, uniforms, side, alphaToCoverage: true, vertexShader: vertex(false), fragmentShader: litGLSL + cut + leafGLSL + `varying vec3 vP, vT, vB, vF, vPuff, vTint, vLamp; varying vec4 vK;
    void main() {
      vec4 t; float al = leafA(t); vec3 V = normalize(cameraPosition - vP); if (vK.w < .5) al *= smoothstep(.05, .24, abs(dot(normalize(vF), V))); /* 侧着看的片子收掉，不露出纸片边 */ if (al < .04) discard;
      vec3 l = kmLocal(vP); if (kmShell(l) > ${keep}) discard;
      vec3 q = texture2D(tN, vUv).rgb; vec2 e = q.xy * 2.0 - 1.0; vec3 n = vec3(e, sqrt(max(1.0 - dot(e, e), .05))), F = normalize(vF); if (dot(F, V) < 0.0) { F = -F; } vec3 N = normalize(normalize(vT) * n.x + normalize(vB) * n.y + F * n.z), P = normalize(vPuff); N = normalize(mix(N, P, vK.w > .5 ? .15 : .42));
      vec3 a = t.rgb * vTint * .82; float r = vK.z, ao = mix(1.0, q.z, .85) * mix(.50, 1.0, vK.y); a = mix(a, a * vec3(1.18, 1.05, .62), step(.86, r) * .5); a = mix(a, wbLeafYear(a, r, .30), .55 * (1.0 - vK.w));
      float vis = wbSunVis(vP, P) * mix(.55, 1.0, vK.y); vec3 c = kmLeaf(a, N, P, vP, l, vK.x * ao, vLamp, mix(.55, .08, vK.w), mix(.62, .30, vK.w), vis); c = kmAir(c, vP);
      ${where === 'out' ? 'if (kmIn < .999) { float brk = kmN(vP * 1.9); vec3 h = wbHaze(wbPaint(a * 1.15, normalize(mix(N, P, .7)), wbVis(vP, P), brk, (1.0 - ao) * .5, 0.0), vP, cameraPosition); c = mix(h, c, kmIn); }' : ''}
      gl_FragColor = vec4(c, al);
    }` });
  const depth = new THREE.ShaderMaterial({ name: '镰仓/枝片影/' + where, uniforms, side, vertexShader: vertex(true), fragmentShader: cut + `varying vec3 vP; uniform vec3 kmO; uniform vec2 kmUX, kmUY; ${capGLSL} void main() { vec4 t; if (leafA(t) < .5) discard; vec3 d = vP - kmO, l = vec3(dot(d.xy, kmUX), dot(d.xy, kmUY), d.z); if (kmShell(l) > ${keep}) discard; gl_FragColor = vec4(1.0); }` }); // 被屏障裁掉的那半也不投影
  return { mat, depth };
};
let kinds = null; export const leafMats = () => kinds ||= { in: pair('in'), out: pair('out') };

// 街区里的草木：按 16 米一块切开
export function planted(buf, chunks) {
  const { mat, depth } = leafMats().in, g = new THREE.Group(); g.name = '草木';
  for (const [at, n] of chunks) { const m = new THREE.Mesh(cards(buf, at * REC, n), mat); m.name = '枝片'; m.renderOrder = 2.4; /* 等墙、路、坡都画完再画：被挡住的叶子就不用上色了 */ m.castShadow = true; m.customDepthMaterial = depth; m.userData.far = m.geometry.boundingSphere; g.add(m); }
  return g;
}

// 外圈整树：同一种原型按 180 米一格分堆，离得远的堆少画
export function forest(buf, meta, list, paint) {
  const { mat, depth } = leafMats().out, group = new THREE.Group(); group.name = '外圈树';
  const proto = meta.map(m => { let at = m.at; const V = new Float32Array(buf, at, m.nv * 3); at += m.nv * 12; const N = new Float32Array(buf, at, m.nv * 3); at += m.nv * 12; const I = new Uint16Array(buf, at, m.ni); at += Math.ceil(m.ni / 2) * 4; let wood = null; if (m.nv) { wood = new THREE.BufferGeometry(); wood.setAttribute('position', new THREE.BufferAttribute(V, 3)); wood.setAttribute('normal', new THREE.BufferAttribute(N, 3)); wood.setAttribute('color', new THREE.BufferAttribute(new Float32Array(m.nv * 3).fill(0).map((_, i) => [.115, .090, .068][i % 3]), 3)); wood.setIndex(new THREE.BufferAttribute(I, 1)); } return { leaf: cards(buf, at, m.nc), wood }; });
  const heaps = new Map(); for (const t of list) { const k = `${t.kind}|${Math.floor(t.u / 180)}|${Math.floor(t.v / 180)}`; if (!heaps.has(k)) heaps.set(k, []); heaps.get(k).push(t); }
  for (const h of heaps.values()) { const p = proto[h[0].kind], leaf = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(p.leaf.attributes)) leaf.setAttribute(k, a); leaf.setIndex(p.leaf.index); leaf.userData.n = p.leaf.userData.n;
    const c = h.reduce((a, t) => [a[0] + t.u / h.length, a[1] + t.v / h.length, a[2] + t.w / h.length], [0, 0, 0]), S = new THREE.Sphere(new THREE.Vector3(...c), Math.max(...h.map(t => Math.hypot(t.u - c[0], t.v - c[1]))) + 14);
    for (const [g, material] of [[leaf, mat], [p.wood, paint]]) { if (!g) continue; const m = new THREE.InstancedMesh(g, material, h.length); h.forEach((t, i) => { m.setMatrixAt(i, t.m); if (material === paint) m.setColorAt(i, white); }); m.name = material === mat ? '外圈树/叶' : '外圈树/干'; m.renderOrder = material === mat ? 2.5 : 2.2; m.castShadow = true; m.boundingSphere = S; if (material === mat) { m.customDepthMaterial = depth; m.userData.far = S; } group.add(m); } }
  return group;
}
const white = new THREE.Color(1, 1, 1);

// —— 近处的草：跟着镜头走的一片格子，每格一小丛，颜色和高低都从地面贴图里读，落在草皮上才长 ——
const N = 150, STEP = .25, TILES = 5, SIDE = N / TILES; // 分成 5×5 块，只画视野里的、地上真有草皮的
export function lawn(H, W, tW) {
  const g = new THREE.InstancedBufferGeometry(), P = [], I = []; let a = 5; const rnd = () => (a = a * 16807 % 2147483647) / 2147483647;
  for (let b = 0; b < 6; b++) { const o = P.length / 3; for (const [y, x] of [[0, -1], [0, 1], [.5, -.8], [.5, .8], [1, 0]]) P.push(x, y, b); I.push(o, o + 1, o + 3, o, o + 3, o + 2, o + 2, o + 3, o + 4); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.instanceCount = SIDE * SIDE;
  const h = new THREE.DataTexture(Float32Array.from(H.low), H.nx, H.ny, THREE.RedFormat, THREE.FloatType); h.minFilter = h.magFilter = THREE.NearestFilter; h.needsUpdate = true;
  const tile = { value: new THREE.Vector2() }, mat = new THREE.ShaderMaterial({ name: '镰仓/草叶', side: THREE.DoubleSide, uniforms: bind({ uTile: tile, tH: { value: h }, tG: { value: tW }, bH: { value: new THREE.Vector4(H.x0, H.y0, H.cell, 0) }, nH: { value: new THREE.Vector2(H.nx, H.ny) }, bW: { value: new THREE.Vector4(W[0], W[1], W[2] - W[0], W[3] - W[1]) }, uEye: eye }),
    vertexShader: litGLSL + `uniform sampler2D tH, tG; uniform vec4 bH, bW; uniform vec2 nH, uTile; uniform vec3 uEye; varying vec3 vP, vN, vC; varying float vY;
      float hs(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float hh(vec2 l) { vec2 q = clamp((l - bH.xy) / bH.z, vec2(0.0), nH - 1.001), i = floor(q), f = q - i; ivec2 o = ivec2(i); return mix(mix(texelFetch(tH, o, 0).r, texelFetch(tH, o + ivec2(1, 0), 0).r, f.x), mix(texelFetch(tH, o + ivec2(0, 1), 0).r, texelFetch(tH, o + ivec2(1, 1), 0).r, f.x), f.y); }
      void main() {
        vec3 e = kmLocal(uEye); vec2 id = vec2(float(gl_InstanceID % ${SIDE}), float(gl_InstanceID / ${SIDE})) + uTile * ${SIDE}.0, cell = floor(e.xy / ${STEP}) + id - ${N / 2}.0; float a = hs(cell), b = hs(cell + 71.3), c = hs(cell + 13.7); vec2 l = (cell + vec2(a, b)) * ${STEP}, uv = (l - bW.xy) / bW.zw; float d = distance(l, e.xy), z = hh(l);
        vec3 g = texture2D(tG, uv).rgb; float green = smoothstep(.006, .03, g.g - max(g.r, g.b)); vP = vec3(0.0); vN = vec3(0.0, 0.0, 1.0); vC = g; vY = 0.0;
        if (green < .5 || any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0))) || d > ${(N / 2 * STEP).toFixed(1)} || abs(hh(l + vec2(.25, 0.0)) - z) > .30 || kmShell(vec3(l, z)) > 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        float k = position.z, r = hs(cell * 1.7 + k * 9.1), q = hs(cell * 2.3 + k * 5.7), ang = (k + r) * 1.0472 + a * 6.28, patchy = .55 + .9 * smoothstep(.3, .75, kmN(vec3(l * .55, 2.0))), H = mix(.05, .15, r * r) * patchy * (1.0 - smoothstep(${(N / 2 * STEP * .62).toFixed(1)}, ${(N / 2 * STEP).toFixed(1)}, d)), y = position.y, lean = mix(.25, 1.1, q); vec2 o = vec2(cos(ang), sin(ang));
        float w = .0042 * (1.0 + d * .16), s = sin(wbTime * 2.1 + dot(l, vec2(.9, .6)) + k) * .5 + sin(wbTime * 5.3 + l.x * 3.0) * .2; vec2 at = l + o * (.02 + .05 * r) + o * lean * H * y * y + vec2(-o.y, o.x) * position.x * w + vec2(.8, .6) * s * H * .22 * y * y * (1.0 + 2.5 * wbRain.y);
        vec3 lo = vec3(at, z + H * y * (1.0 - .25 * lean * y) - .008); vP = kmO + vec3(kmUX * lo.x + kmUY * lo.y, lo.z); vec3 n = normalize(vec3(o * (.6 * y + .2) + vec2(-o.y, o.x) * position.x * .5, .85)); vN = vec3(kmUX * n.x + kmUY * n.y, n.z); vY = y; float dry = step(.80, hs(cell * .7 + k)); vC = mix(g * mix(vec3(.85, .95, .80), vec3(1.35, 1.30, .95), r), vec3(.30, .25, .12), dry * .75);
        gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
      }`,
    fragmentShader: litGLSL + leafGLSL + `varying vec3 vP, vN, vC; varying float vY; void main() { vec3 N = normalize(vN), V = normalize(cameraPosition - vP); float ao = mix(.45, 1.12, vY); vec3 c = kmLeaf(vC * mix(.72, 1.25, vY), N, vec3(0.0, 0.0, 1.0), vP, kmLocal(vP), ao, vec3(0.0), .12, .7 * vY, wbSunVis(vP, vec3(0.0, 0.0, 1.0)) * mix(.6, 1.0, vY)); gl_FragColor = vec4(kmAir(c, vP), 1.0); }` });
  // 哪儿有草皮：把地面贴图缩到每米四个点，按着色器里同一条“绿不绿”的线判断，记成一米一格
  const w = Math.round(W[2] - W[0]), h_ = Math.round(W[3] - W[1]), cv = new OffscreenCanvas(w * 4, h_ * 4), c2 = cv.getContext('2d', { willReadFrequently: true }), turf = new Uint8Array(w * h_), lin = Float32Array.from({ length: 256 }, (_, i) => (i / 255) ** 2.2); c2.drawImage(tW.image, 0, 0, w * 4, h_ * 4); const D = c2.getImageData(0, 0, w * 4, h_ * 4).data;
  for (let y = 0; y < h_ * 4; y++) for (let x = 0; x < w * 4; x++) { const o = (y * w * 4 + x) * 4; if (lin[D[o + 1]] - Math.max(lin[D[o]], lin[D[o + 2]]) > .004) turf[(y >> 2) * w + (x >> 2)] = 1; }
  const group = new THREE.Group(), last = [1e9, 1e9]; group.name = '草叶'; for (let j = 0; j < TILES; j++) for (let i = 0; i < TILES; i++) { const m = new THREE.Mesh(g, mat); m.name = '草叶'; m.castShadow = false; m.renderOrder = 3; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), SIDE * STEP * .75 + .4); m.onBeforeRender = () => { tile.value.set(i, j); mat.uniformsNeedUpdate = true; }; m.userData.ij = [i, j]; group.add(m); }
  group.userData.step = (u, v) => { const cu = Math.floor(u / STEP), cv_ = Math.floor(v / STEP); if (cu === last[0] && cv_ === last[1]) return; last[0] = cu; last[1] = cv_;
    for (const m of group.children) { const [i, j] = m.userData.ij, x0 = (cu + i * SIDE - N / 2) * STEP, y0 = (cv_ + j * SIDE - N / 2) * STEP, s = SIDE * STEP; let any = false, lo = 1e9, hi = -1e9; for (let y = Math.floor(y0 - W[1]) - 1; y <= y0 + s - W[1] + 1; y++) for (let x = Math.floor(x0 - W[0]) - 1; x <= x0 + s - W[0] + 1; x++) if (x >= 0 && y >= 0 && x < w && y < h_ && turf[y * w + x]) { any = true; const q = H.low[clampI((y + W[1] - H.y0) / H.cell, H.ny) * H.nx + clampI((x + W[0] - H.x0) / H.cell, H.nx)]; lo = Math.min(lo, q); hi = Math.max(hi, q); }
      m.visible = any; if (any) { m.boundingSphere.center.set(x0 + s / 2, y0 + s / 2, (lo + hi) / 2); m.boundingSphere.radius = Math.hypot(s * .75, (hi - lo) / 2 + 1) + .3; } } };
  return group;
}
const clampI = (x, n) => Math.min(Math.max(Math.round(x), 0), n - 1);

const at = new THREE.Vector3();
export function stepGreen(camera, groups, toLocal, z0) {
  eye.value.copy(camera.position); const [u, v] = toLocal(camera.position.x, camera.position.y); at.set(u, v, camera.position.z - z0);
  for (const g of groups) if (g) for (const m of g.children) { if (m.name === '外圈树/干') m.visible = at.distanceTo(m.boundingSphere.center) - m.boundingSphere.radius < 240; /* 再远就全在树冠底下，不到两个像素宽 */ const S = m.userData.far; if (!S) continue; const n = m.geometry.userData.n, k = Math.min(n, Math.ceil(n * Math.min(1, share(Math.max(at.distanceTo(S.center) - S.radius, 0)) + .08))) * 12; if (m.geometry.drawRange.count !== k) m.geometry.setDrawRange(0, k); }
}
