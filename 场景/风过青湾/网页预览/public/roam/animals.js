import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { paintMaterial, outlineMaterial } from './paint.js';
import { loadPack } from './pack.js';

// 羊群、牧羊人、牧羊犬、猫、母鸡、蝴蝶、小鸟。模型来自 scripts/m4_animals.py。
// 同一种动物的所有个体共用几何：每帧在这里把各自的骨头矩阵算好，写进一张小贴图，显卡按“第几行”取。
// 脚是真的踩在世界坐标上的：落地后不动，身体往前走，腿用两段反解跟上，所以不打滑、自然贴坡。
const TAU = Math.PI * 2, { sin, cos, min, max, abs, hypot, atan2, acos, sqrt, exp, PI } = Math;
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, lerp = (a, b, t) => a + (b - a) * t, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const wrap = a => atan2(sin(a), cos(a)), fract = x => x - Math.floor(x), damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt));
export const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// ---------------------------------------------------------------- 显卡蒙皮
const rigHead = `uniform highp sampler2D wbRig; uniform float wbTintAt; attribute vec4 skinIndex, skinWeight; attribute float aSlot;\n`, lineHead = 'attribute vec4 aAux;\n';
const rigBody = `
  int hY = int(aSlot + .5); ivec4 hB = ivec4(skinIndex + .5) * 3; vec4 h0 = vec4(0.0), h1 = h0, h2 = h0;
  for (int k = 0; k < 4; k++) { float w = skinWeight[k]; if (w > 0.0) { h0 += w * texelFetch(wbRig, ivec2(hB[k], hY), 0); h1 += w * texelFetch(wbRig, ivec2(hB[k] + 1, hY), 0); h2 += w * texelFetch(wbRig, ivec2(hB[k] + 2, hY), 0); } }
  vec4 hP = vec4(position, 1.0); transformed = vec3(dot(h0, hP), dot(h1, hP), dot(h2, hP)); vec3 hN = vec3(dot(h0.xyz, normal), dot(h1.xyz, normal), dot(h2.xyz, normal));
`;
// 在现成材质外面再包一层：先跑它自己的改写，再插入蒙皮
const patch = (mat, key, uniforms, fn) => {
  const own = mat.onBeforeCompile, k0 = mat.customProgramCacheKey(); mat.customProgramCacheKey = () => k0 + '|' + key;
  mat.onBeforeCompile = (s, gl) => { own.call(mat, s, gl); Object.assign(s.uniforms, uniforms); s.vertexShader = fn(s.vertexShader.replace('#include <common>', '#include <common>\n' + rigHead)); }; return mat;
};
const paintLook = {
  // 羊毛：亮部铺平、暗部是一整块冷灰，交界线由毛团法线和破边啃成扇贝边（手绘羊的画法）；毛会透光，暗部比石头木头亮
  wool: { tail: `float hv = wbVis(P, N), nl = dot(N, wbSunDir), lit = smoothstep(.05, .18, nl + (brk - .5) * .40) * hv;
    vec3 dark = base * mix(wbShade * vec3(1.64, 1.57, 1.46), wbBounce * 1.42, smoothstep(.0, -.8, N.z)) * (1.0 + .10 * N.z), sunny = base * mix(wbMid, wbLight, .55 + .45 * smoothstep(.24, .40, nl + (brk - .5) * .2));
    c = mix(dark, sunny, lit) * mix(vec3(1.0), vec3(.58, .60, .70), occ * mix(.55, smoothstep(.60, .42, brk) * .8, lit));` },
  // wear 通道：≥.75 眼睛，不吃明暗；0.36 皮肤，帽檐影子里也透点暖；0.5 固定色，不被毛色染
  hide: { body: 'float eye = step(.75, wear), flesh = step(.3, wear) * step(wear, .42); base = mix(base, wbTint, eye); wear = 0.0;',
    tail: 'c = mix(c, max(c, base * mix(wbShade * vec3(1.45, 1.15, .95), wbMid, .28)), flesh); c = mix(c, base * mix(vec3(1.0), vec3(.62, .70, .92), wbNight), eye);' },
};
const skinned = (spec, uniforms, look) => patch(paintMaterial({ ...spec, ...look, sway: false, vert: rigBody + 'vNormal = normalize(normalMatrix * hN);' }), 'rig', uniforms, v =>
  v.replace('wbUV = uv;', 'wbUV = uv; if (aAux.y < .25) wbTint *= texelFetch(wbRig, ivec2(int(wbTintAt + .5), hY), 0).rgb;'));
// back：把描线壳往镜头远处推多少米。推开以后，身上毛团之间那些前后只差几厘米的线就不会出现，只剩真正的外轮廓
const skinnedLine = (width, back, uniforms) => patch(outlineMaterial({ width }), 'rig' + back, uniforms, v => lineHead + v.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + rigBody).replace('vec3 on = normal;', 'vec3 on = hN * (1.0 - aAux.z);') // aAux.z = 1 的件（胡须、草刺）不描边
  .replace('wbP = (wbM', `transformed += normalize(transformed - cameraPosition) * ${back.toFixed(3)}; wbP = (wbM`));
const skinnedDepth = uniforms => patch(new THREE.MeshDepthMaterial(), 'rig-depth', uniforms, v => v.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + rigBody));

// 一种动物的全部个体。lods：[{ name 物体名, far 用到多远 }]，从细到粗；cap 最细一级最多画几只
export class Kin {
  constructor(pack, skin, n, { lods, cast, line = 1.3, woolBack = .07, cap = 99, group, tints = [] }) {
    const bones = pack.skins[skin].bones, nb = this.nb = bones.length; this.n = n; this.id = Object.fromEntries(bones.map((b, i) => [b.name, i]));
    this.parent = Int8Array.from(bones, b => b.parent); this.off = new Float32Array(nb * 3); this.bind = new Float32Array(nb * 3);
    bones.forEach((b, i) => { for (let k = 0; k < 3; k++) { this.off[i * 3 + k] = b.rest[12 + k]; this.bind[i * 3 + k] = b.rest[12 + k] + (b.parent < 0 ? 0 : this.bind[b.parent * 3 + k]); } });
    this.cols = nb * 3 + 2; this.data = new Float32Array(this.cols * 4 * n); this.tex = new THREE.DataTexture(this.data, this.cols, n, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true;
    this.W = new Float64Array(nb * 12); this.root = new Float64Array(12); this.leg = new Int8Array(nb).fill(-1); this.legs = [];
    this.at = new Float32Array(n * 3); this.size = new Float32Array(n).fill(1); this.shown = new Uint8Array(n).fill(1); this.lod = new Uint8Array(n); this.sphere = new THREE.Sphere(); this.girth = max(...pack.objects[lods[0].name].parts.map(p => p.geometry.boundingBox.min.distanceTo(p.geometry.boundingBox.max))) * .62; this.near = new Float32Array(n);
    this.skinOf = pack.objects[lods[0].name].parts; for (let i = 0; i < n; i++) for (let k = 0; k < 2; k++) this.tint(i, k, tints[i]?.[k]);
    this.order = Array.from({ length: n }, (_, i) => i); this.cap = cap; this.lods = lods.map(l => this.level(pack, l, line, woolBack, group)); this.shadow(pack, { name: cast || lods[lods.length - 1].name }, group);
  }
  uniforms(k) { return { wbRig: { value: this.tex }, wbTintAt: { value: this.nb * 3 + k } }; }
  geometry(src, slot) { const g = new THREE.InstancedBufferGeometry(); for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a); g.setIndex(src.index); g.setAttribute('aSlot', slot); g.instanceCount = 0; g.boundingSphere = this.sphere; return g; }
  level(pack, { name, far }, line, woolBack, group) {
    const slot = new THREE.InstancedBufferAttribute(new Float32Array(this.n), 1); slot.setUsage(THREE.DynamicDrawUsage); const L = { far, slot, meshes: [], count: 0 };
    this.mats ||= {};
    for (const p of pack.objects[name].parts) {
      const wool = /Wool/.test(p.mat), g = this.geometry(p.geometry, slot), mat = this.mats[p.mat] ||= skinned({ name: p.mat, ...pack.doc.materials[p.mat] }, this.uniforms(wool ? 0 : 1), wool ? paintLook.wool : paintLook.hide);
      const m = new THREE.Mesh(g, mat), o = new THREE.Mesh(g, this.mats[wool ? 'lineW' : 'lineH'] ||= skinnedLine(line, wool ? woolBack : .012, this.uniforms(0))); m.name = name + '/' + p.mat; o.name = m.name + '/轮廓'; for (const q of [m, o]) { q.matrixAutoUpdate = false; group.add(q); L.meshes.push(q); }
    }
    return L;
  }
  // 投影用粗一级的网格，只在画影子时出现，画正片时数量归零
  shadow(pack, { name }, group) {
    const slot = this.slotAll = new THREE.InstancedBufferAttribute(new Float32Array(this.n), 1); slot.setUsage(THREE.DynamicDrawUsage); this.casters = []; const depth = skinnedDepth(this.uniforms(0));
    for (const p of pack.objects[name].parts) {
      const g = this.geometry(p.geometry, slot), m = new THREE.Mesh(g, this.mats[p.mat]); m.name = name + '/影子'; m.matrixAutoUpdate = false; m.castShadow = true; m.customDepthMaterial = depth;
      m.onBeforeShadow = () => { g.instanceCount = this.alive; }; m.onAfterShadow = () => { g.instanceCount = 0; }; g.instanceCount = 0; group.add(m); this.casters.push(m);
    }
  }
  tint(i, k, c) { const o = (i * this.cols + this.nb * 3 + k) * 4, d = this.data; d[o] = c ? c[0] : 1; d[o + 1] = c ? c[1] : 1; d[o + 2] = c ? c[2] : 1; d[o + 3] = 1; }
  // 登记一条腿：a 髋/肩，b 膝/跗，c 球节。fwd = -1 膝往前弯（前腿），+1 往后弯（后腿）
  addLeg(a, b, c, fwd) {
    const A = this.id[a], B = this.id[b], C = this.id[c], y = i => this.bind[i * 3 + 1], z = i => this.bind[i * 3 + 2], k = this.legs.length; this.leg[A] = this.leg[B] = this.leg[C] = k;
    this.legs.push({ A, B, C, fwd, x: this.bind[A * 3], y: y(C), h: z(C), hip: z(A), L1: hypot(y(B) - y(A), z(B) - z(A)), L2: hypot(y(C) - y(B), z(C) - z(B)), u0: atan2(y(B) - y(A), z(A) - z(B)), l0: atan2(y(C) - y(B), z(B) - z(C)), a: 0, b: 0, c: 0, slide: (z(A) - z(C)) * .24 });
  }
  // 个体 i：根的位置朝向 + 每根骨头的 (俯仰x, 侧倾y, 偏转z) + 平移 + 缩放 + 四只脚的世界坐标 → 写进贴图
  pose(i, x, y, z, yaw, pitch, roll, scale, rot, shift, scl, feet) {
    const { nb, W, root: R, parent, off, bind, data, leg, legs } = this; let o = i * this.cols * 4;
    R[0] = R[4] = R[8] = scale; R[1] = R[2] = R[3] = R[5] = R[6] = R[7] = 0; turnZ(R, 0, yaw); if (pitch) turnX(R, 0, pitch); if (roll) turnY(R, 0, roll); R[9] = x; R[10] = y; R[11] = z;
    this.at[i * 3] = x; this.at[i * 3 + 1] = y; this.at[i * 3 + 2] = z; this.size[i] = scale;
    for (let b = 0; b < nb; b++, o += 12) {
      const p = parent[b], P = p < 0 ? R : W, q = p < 0 ? 0 : p * 12, w = b * 12, k = b * 3, ox = off[k] + shift[k], oy = off[k + 1] + shift[k + 1], oz = off[k + 2] + shift[k + 2];
      for (let j = 0; j < 9; j++) W[w + j] = P[q + j];
      let tx = W[w + 9] = P[q + 9] + P[q] * ox + P[q + 1] * oy + P[q + 2] * oz, ty = W[w + 10] = P[q + 10] + P[q + 3] * ox + P[q + 4] * oy + P[q + 5] * oz, tz = W[w + 11] = P[q + 11] + P[q + 6] * ox + P[q + 7] * oy + P[q + 8] * oz;
      const l = leg[b];
      if (l >= 0 && feet) {
        const G = legs[l];
        if (b === G.A) {
          // 脚的目标换到父骨空间，先侧摆让腿平面对准，再在平面里解两段
          const f = l * 4, s2 = scale * scale; let wx = feet[f] - tx, wy = feet[f + 1] - ty, wz = feet[f + 2] + G.h * scale - tz;
          // 步子迈大了够不着：让髋、肩在毛里朝脚的方向滑一点（真羊的肩胛也这么动），脚就能踩实
          const wl = hypot(wx, wy, wz), over = min(wl - (G.L1 + G.L2 - .001) * scale, G.slide * scale); if (over > 0) { const k = over / wl; W[w + 9] += wx * k; W[w + 10] += wy * k; W[w + 11] += wz * k; tx += wx * k; ty += wy * k; tz += wz * k; wx -= wx * k; wy -= wy * k; wz -= wz * k; }
          const dx = (P[q] * wx + P[q + 3] * wy + P[q + 6] * wz) / s2, dy = (P[q + 1] * wx + P[q + 4] * wy + P[q + 7] * wz) / s2, dz = (P[q + 2] * wx + P[q + 5] * wy + P[q + 8] * wz) / s2;
          const side = atan2(-dx, max(-dz, G.low || .02)), r = hypot(dx, dz), D = clamp(hypot(r, dy), abs(G.L1 - G.L2) + .004, G.L1 + G.L2 - .0005), fd = atan2(dy, r), A = acos(clamp((G.L1 * G.L1 + D * D - G.L2 * G.L2) / (2 * G.L1 * D), -1, 1));
          const up = fd + G.fwd * A, lo = atan2(D * sin(fd) - G.L1 * sin(up), D * cos(fd) - G.L1 * cos(up)); G.a = up - G.u0; G.b = lo - G.l0 - G.a; G.c = -(G.a + G.b) + feet[f + 3];
          turnY(W, w, side); turnX(W, w, G.a);
        } else turnX(W, w, b === G.B ? G.b : G.c);
      } else { const rx = rot[k], ry = rot[k + 1], rz = rot[k + 2]; if (rz) turnZ(W, w, rz); if (rx) turnX(W, w, rx); if (ry) turnY(W, w, ry); }
      const sx = scl[k], sy = scl[k + 1], sz = scl[k + 2], bx = bind[k], by = bind[k + 1], bz = bind[k + 2];
      for (let r = 0; r < 3; r++) { const a = W[w + r * 3] * sx, c = W[w + r * 3 + 1] * sy, d = W[w + r * 3 + 2] * sz; data[o + r * 4] = a; data[o + r * 4 + 1] = c; data[o + r * 4 + 2] = d; data[o + r * 4 + 3] = (r === 0 ? tx : r === 1 ? ty : tz) - a * bx - c * by - d * bz; }
    }
  }
  // —— 摸得到的地方 ——
  // 从身体里面朝外打一条线，取静止模型最外层的落点：位置、朝外的方向、跟着哪几根骨头走。之后不管它怎么动，feel 都能说出这一点现在在哪
  probe(o, d) {
    let best = null, far = -1; const l = hypot(...d), [dx, dy, dz] = d.map(v => v / l), id = [0, 0, 0];
    for (const { geometry: g } of this.skinOf) {
      const P = g.attributes.position.array, ix = g.index.array, si = g.attributes.skinIndex, sw = g.attributes.skinWeight;
      for (let t = 0; t < ix.length; t += 3) {
        for (let k = 0; k < 3; k++) id[k] = ix[t + k]; const [a, b, c] = id.map(i => i * 3), ax = P[a] - o[0], ay = P[a + 1] - o[1], az = P[a + 2] - o[2], e1x = P[b] - P[a], e1y = P[b + 1] - P[a + 1], e1z = P[b + 2] - P[a + 2], e2x = P[c] - P[a], e2y = P[c + 1] - P[a + 1], e2z = P[c + 2] - P[a + 2];
        const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x, q = nx * dx + ny * dy + nz * dz; if (abs(q) < 1e-12) continue; const r = (ax * nx + ay * ny + az * nz) / q; if (r <= far || r < 0) continue;
        const px = dx * r - ax, py = dy * r - ay, pz = dz * r - az, d11 = e1x * e1x + e1y * e1y + e1z * e1z, d12 = e1x * e2x + e1y * e2y + e1z * e2z, d22 = e2x * e2x + e2y * e2y + e2z * e2z, p1 = px * e1x + py * e1y + pz * e1z, p2 = px * e2x + py * e2y + pz * e2z, D = d11 * d22 - d12 * d12, u = (d22 * p1 - d12 * p2) / D, v = (d11 * p2 - d12 * p1) / D; if (u < -.001 || v < -.001 || u + v > 1.001) continue;
        far = r; const s = q < 0 ? -1 : 1, m = hypot(nx, ny, nz) * s, near = u > v ? (u > .5 ? 1 : 0) : v > .5 ? 2 : 0; best = { p: [o[0] + dx * r, o[1] + dy * r, o[2] + dz * r], n: [nx / m, ny / m, nz / m], b: [0, 1, 2, 3].map(k => si.getComponent(id[near], k)), w: [0, 1, 2, 3].map(k => sw.getComponent(id[near], k)) };
      }
    }
    return best;
  }
  // 骨头 b 上的静止点 p 现在的世界坐标
  spot(i, b, p, out) { const D = this.data, o = (i * this.cols + b * 3) * 4; return out.set(D[o] * p[0] + D[o + 1] * p[1] + D[o + 2] * p[2] + D[o + 3], D[o + 4] * p[0] + D[o + 5] * p[1] + D[o + 6] * p[2] + D[o + 7], D[o + 8] * p[0] + D[o + 9] * p[1] + D[o + 10] * p[2] + D[o + 11]); }
  feel(i, h, P, N) {
    const D = this.data; let x = 0, y = 0, z = 0, a = 0, b = 0, c = 0; const [px, py, pz] = h.p, [nx, ny, nz] = h.n;
    for (let k = 0; k < 4; k++) { const w = h.w[k]; if (!w) continue; const o = (i * this.cols + h.b[k] * 3) * 4; x += w * (D[o] * px + D[o + 1] * py + D[o + 2] * pz + D[o + 3]); y += w * (D[o + 4] * px + D[o + 5] * py + D[o + 6] * pz + D[o + 7]); z += w * (D[o + 8] * px + D[o + 9] * py + D[o + 10] * pz + D[o + 11]); a += w * (D[o] * nx + D[o + 1] * ny + D[o + 2] * nz); b += w * (D[o + 4] * nx + D[o + 5] * ny + D[o + 6] * nz); c += w * (D[o + 8] * nx + D[o + 9] * ny + D[o + 10] * nz); }
    P.set(x, y, z); N.set(a, b, c).normalize();
  }
  // strokes：{ 名字: [起点, 终点, 朝外的方向, 偏好] }，沿线取五个落点，手就顺着这条线来回抚
  petting(strokes) { this.pats = Object.entries(strokes).map(([name, [a, b, d, like = 0]]) => ({ name, like, at: [0, .25, .5, .75, 1].map(t => this.probe(a.map((v, k) => lerp(v, b[k], t)), d)).filter(Boolean) })).filter(s => s.at.length > 1); return this; }
  // 给主角一只手的去处：挑离她最近、朝着她的那条线。sink 手陷进毛里多深，pace 一秒来回几次
  stroke(i, from, { sink = .012, pace = .55 } = {}) {
    const P = new THREE.Vector3(), N = new THREE.Vector3(), P2 = new THREE.Vector3(), N2 = new THREE.Vector3(); let best = null, low = 1e9;
    for (const s of this.pats || []) { this.feel(i, s.at[s.at.length >> 1], P, N); const dx = from.x - P.x, dy = from.y - P.y, d = hypot(dx, dy), away = N.z > .75 ? 0 : max(0, .25 - (dx * N.x + dy * N.y) / max(d, .01)), cost = d + away - s.like; if (cost < low) { low = cost; best = s; } }
    if (!best) return null; const at = best.at, n = at.length - 1, out = { p: new THREE.Vector3(), n: new THREE.Vector3(), curl: .12, name: best.name };
    return t => { const u = (.5 - .5 * cos(t * TAU * pace)) * n, k = min(n - 1, Math.floor(u)), f = u - k; this.feel(i, at[k], P, N); this.feel(i, at[k + 1], P2, N2); out.n.copy(N).lerp(N2, f).normalize(); out.p.copy(P).lerp(P2, f).addScaledVector(out.n, -sink); return out; };
  }
  // 按离镜头远近分级，出画的单只不画（影子照画）；同时更新整群的包围球（整群出画就整批跳过）
  sort(eye, view = null) {
    const { n, at, near, lod, lods, sphere, order } = this; let cx = 0, cy = 0, cz = 0, m = 0;
    for (let i = 0; i < n; i++) { near[i] = hypot(at[i * 3] - eye.x, at[i * 3 + 1] - eye.y, at[i * 3 + 2] - eye.z); if (this.shown[i]) { cx += at[i * 3]; cy += at[i * 3 + 1]; cz += at[i * 3 + 2]; m++; } }
    this.alive = 0; for (const l of lods) l.count = 0; if (!m) { for (const l of lods) for (const q of l.meshes) q.geometry.instanceCount = 0; return; }
    sphere.center.set(cx / m, cy / m, cz / m + .4); let r = 0; order.sort((a, b) => near[a] - near[b]);
    for (const i of order) {
      if (!this.shown[i]) continue; r = max(r, hypot(at[i * 3] - sphere.center.x, at[i * 3 + 1] - sphere.center.y, at[i * 3 + 2] - sphere.center.z));
      this.slotAll.array[this.alive++] = i; if (view) { one.center.set(at[i * 3], at[i * 3 + 1], at[i * 3 + 2] + this.girth * .5); one.radius = this.girth * this.size[i]; if (!view.intersectsSphere(one)) continue; }
      let k = 0; while (k < lods.length - 1 && near[i] > lods[k].far * (lod[i] > k ? .92 : 1)) k++; if (k === 0 && lods.length > 1 && lods[0].count >= this.cap) k = 1;
      lod[i] = k; lods[k].slot.array[lods[k].count++] = i;
    }
    sphere.radius = r + 1.6; this.slotAll.needsUpdate = true;
    for (const l of lods) { l.slot.needsUpdate = true; for (const q of l.meshes) q.geometry.instanceCount = l.count; }
    this.tex.needsUpdate = true;
  }
}
// 右乘一个绕局部轴的旋转（只动两列）
function turnX(M, o, a) { const s = sin(a), c = cos(a); for (let r = o; r < o + 9; r += 3) { const y = M[r + 1], z = M[r + 2]; M[r + 1] = y * c + z * s; M[r + 2] = z * c - y * s; } }
function turnY(M, o, a) { const s = sin(a), c = cos(a); for (let r = o; r < o + 9; r += 3) { const x = M[r], z = M[r + 2]; M[r] = x * c - z * s; M[r + 2] = z * c + x * s; } }
function turnZ(M, o, a) { const s = sin(a), c = cos(a); for (let r = o; r < o + 9; r += 3) { const x = M[r], y = M[r + 1]; M[r] = x * c + y * s; M[r + 1] = y * c - x * s; } }

// ---------------------------------------------------------------- 四足动物的步子
// o：左前、右前、左后、右后在一个步周里的先后；duty：脚踩地的时间占比；s0/s1：步幅随速度变化；lift：抬脚高度（占腿长）
const TWO = [{ o: [0, .5], duty: .60, s0: 1.0, s1: 1.4, lift: .30, up: .8 }, { o: [0, .5], duty: .44, s0: 1.1, s1: 1.4, lift: .42, up: 99 }];
const GAITS = [
  { name: '走', o: [.25, .75, 0, .5], duty: .64, s0: .85, s1: 1.25, lift: .13, up: .55 },
  { name: '小跑', o: [0, .5, .5, 0], duty: .46, s0: .85, s1: 1.25, lift: .20, up: 1.45 },
  { name: '奔跑', o: [.46, .60, 0, .13], duty: .32, s0: .8, s1: 1.2, lift: .30, up: 99 },
];
class Beast {
  constructor(kin, i, { scale = 1, x = 0, y = 0, yaw = 0, ground, spread = 1, accel = 3.2, soft = 1 }) {
    Object.assign(this, { kin, i, scale, x, y, yaw, ground, spread, accel, soft, v: 0, turn: 0, phase: i * .37 % 1, gait: 0, act: 0, z: ground(x, y), pitch: 0, roll: 0, hop: 0, hopH: 0, hopT: .5, lie: 0, bob: 0, nod: 0, rock: 0 });
    const n = kin.nb * 3; this.rot = new Float32Array(n); this.shift = new Float32Array(n); this.scl = new Float32Array(n).fill(1);
    this.foot = new Float32Array(16); this.from = new Float32Array(12); this.to = new Float32Array(12); this.up = new Uint8Array(4); this.s = new Float32Array(4); this.out = new Float32Array(16); this.plant();
  }
  // 四只脚直接放到身下（出生、瞬移、落地）
  plant() { const c = cos(this.yaw), n = sin(this.yaw), k = this.scale; this.kin.legs.forEach((l, j) => { const a = l.x * this.spread * k, b = l.y * k, f = j * 4; this.foot[f] = this.x + c * a - n * b; this.foot[f + 1] = this.y + n * a + c * b; this.foot[f + 2] = this.to[j * 3 + 2] = this.ground(this.foot[f], this.foot[f + 1]); this.up[j] = 0; }); this.level(1); }
  // 身体的高低、前后倾、左右倾都由四只脚踩的高度决定
  level(k) {
    const f = this.foot, t = this.to, z = j => this.up[j] ? t[j * 3 + 2] : f[j * 4 + 2], L = this.kin.legs; if (L.length < 4) { this.z += ((z(0) + z(1)) / 2 - this.z) * k; return; }
    const a = (z(0) + z(1)) / 2, b = (z(2) + z(3)) / 2, len = (L[2].y - L[0].y) * this.scale, w = L[0].x * 2 * this.scale;
    this.z += ((a * L[2].y - b * L[0].y) / (L[2].y - L[0].y) - this.z) * k; this.pitch += (atan2(b - a, len) - this.pitch) * k; this.roll += (atan2(z(1) + z(3) - z(0) - z(2), w * 2) * .45 - this.roll) * k;
  }
  jump(h = .3, T = .46) { if (this.hop > 0 || this.lie > .1) return; this.hop = 1e-4; this.hopH = h; this.hopT = T; }
  // 走一步：want 目标速度（米/秒），face 目标朝向，rate 最快转身（弧度/秒）
  move(dt, want, face, rate = 2.2) {
    const { kin, foot, from, to, up, s, out, scale: k } = this, legs = kin.legs, N = legs.length, GS = this.gaits || (N < 4 ? TWO : GAITS), H = legs[0].hip * k;
    this.v += clamp(want - this.v, -this.accel * 1.4 * dt, this.accel * dt); if (this.v < .02 && want < .02) this.v = 0;
    this.turn = damp(this.turn, clamp(wrap(face - this.yaw) * 3.2, -rate, rate), 9, dt); if (abs(this.turn) < .01) this.turn = 0; this.yaw = wrap(this.yaw + this.turn * dt);
    const c = cos(this.yaw), n = sin(this.yaw), vx = n * this.v, vy = -c * this.v; this.x += vx * dt; this.y += vy * dt;
    const root = sqrt(9.8 * H), pace = max(this.v, abs(this.turn) * .22 * k), vh = pace / root, moving = pace > .05;
    while (vh > GS[this.gait].up * 1.06) this.gait++; while (this.gait > 0 && vh < GS[this.gait - 1].up * .88) this.gait--;
    const G = GS[this.gait], T = H * (G.s0 + G.s1 * vh) / max(pace, .05), duty = G.duty; if (moving) this.phase = fract(this.phase + dt / T); this.act = damp(this.act, moving ? 1 : 0, 7, dt);
    if (this.hop > 0) this.hop += dt / this.hopT; const air = this.hop > 0 && this.hop < 1 ? this.hop : 0; if (this.hop >= 1) { this.hop = 0; this.plant(); this.landed = 1; }
    let busy = 0; for (let j = 0; j < N; j++) busy += up[j];
    for (let j = 0; j < N; j++) {
      const l = legs[j], f = j * 4, g = j * 3, rx = c * l.x * this.spread * k - n * l.y * k, ry = n * l.x * this.spread * k + c * l.y * k, u = fract(this.phase + G.o[j]); let flex = 0, z = foot[f + 2], px = foot[f], py = foot[f + 1];
      if (air) { // 腾空：四脚收在身下跟着走
        px = foot[f] = this.x + rx; py = foot[f + 1] = this.y + ry; z = foot[f + 2] + 4 * this.hopH * air * (1 - air) + sin(PI * air) * .10 * k; flex = sin(PI * air) * (j < 2 ? 1.1 : .7); up[j] = 0;
      } else {
        if (!up[j]) {
          const far = hypot(foot[f] - this.x - rx, foot[f + 1] - this.y - ry), q = (u - duty) / (1 - duty);
          if (moving ? (q > 0 && q < .6) || far > H * (this.stretch || .55) : !busy && far > .05 * k) { up[j] = 1; busy++; s[j] = 0; from[g] = foot[f]; from[g + 1] = foot[f + 1]; from[g + 2] = foot[f + 2]; }
          else if (moving && this.gait < GS.length - 1 && u < duty) { const e = clamp((u / duty - .68) / .32, 0, 1); z += e * e * .035 * k; flex = e * .55; } // 支撑末尾脚跟先离地，像把身体蹬出去
        }
        if (up[j]) {
          const q = moving && u >= duty ? (u - duty) / (1 - duty) : 1; s[j] = max(s[j], min(q, s[j] + dt * (moving ? max(5, 1.7 / (T * (1 - duty))) : 3.4)));
          const lead = moving ? ((1 - s[j]) * (1 - duty) + duty * .5) * T : 0, w = this.turn * lead, tx = this.x + rx + vx * lead - w * ry, ty = this.y + ry + vy * lead + w * rx, e = s[j] * s[j] * (3 - 2 * s[j]);
          to[g] = tx; to[g + 1] = ty; if (s[j] < .12 || s[j] >= 1 || (s[j] > .6 && !(kin.tick & 1))) to[g + 2] = this.ground(tx, ty);
          px = lerp(from[g], tx, e); py = lerp(from[g + 1], ty, e); const h = sin(PI * min(1, s[j] * 1.04)); z = lerp(from[g + 2], to[g + 2], e) + h * G.lift * H * (moving ? 1 : .5); flex = h * (j < 2 ? 1.15 : .8) * (moving ? 1 : .5);
          if (s[j] >= 1) { up[j] = 0; px = tx; py = ty; z = to[g + 2]; flex = 0; } foot[f] = px; foot[f + 1] = py; foot[f + 2] = z;
        }
      }
      out[f] = px; out[f + 1] = py; out[f + 2] = z; out[f + 3] = flex;
    }
    this.level(1 - exp(-9 * dt)); const a = this.phase * TAU, m = this.act * k * this.soft;
    if (air) { this.bob = 4 * this.hopH * air * (1 - air); this.rock = cos(PI * air) * -.30; }
    else if (this.gait === 0) { this.bob = (-.022 + cos(a * 2) * .007) * m; this.rock = damp(this.rock, 0, 12, dt); this.nod = sin(a * 2 + .6) * .035 * this.act; }
    else if (this.gait === 1) { this.bob = (-.022 + cos(a * 2 + .5) * .022) * m; this.rock = damp(this.rock, 0, 12, dt); this.nod = sin(a * 2) * .04 * this.act; }
    else { this.bob = (-.012 + sin(a + 2.4) * .050) * m; this.rock = sin(a + .9) * .13 * this.soft; this.nod = -this.rock * .7; }
  }
  // 腿折起来卧下、坐下：front/hind 0 站 → 1 收拢。F 是收拢后脚的位置（左前、左后，身体坐标 x, y, 离地高, 蹄的转角）
  fold(front, hind, F) {
    if (front < .002 && hind < .002) return; const c = cos(this.yaw), n = sin(this.yaw), k = this.scale;
    for (let j = 0; j < 4; j++) { const q = F[j >> 1], a = q[0] * (j & 1 ? -1 : 1) * k, b = q[1] * k, f = j * 4, e = j < 2 ? sm(0, .7, front) : sm(.25, 1, hind); if (!e) continue; this.out[f] = lerp(this.out[f], this.x + c * a - n * b, e); this.out[f + 1] = lerp(this.out[f + 1], this.y + n * a + c * b, e); this.out[f + 2] = lerp(this.out[f + 2], this.z + q[2] * k + b * sin(this.pitch), e); this.out[f + 3] = lerp(this.out[f + 3], q[3], e); }
  }
  write(drop = 0, pitch = 0) { this.kin.pose(this.i, this.x, this.y, this.z + this.bob - drop, this.yaw, this.pitch + this.rock + pitch, this.roll, this.scale, this.rot, this.shift, this.scl, this.out); }
}
// 每只羊的毛色、脸色：大多奶白配褐脸，少数脸更深、更浅，或整只偏灰褐
const dye = (n, seed, lamb) => { const r = seeded(seed), F = lamb ? [[1, 1, 1], [1, 1, 1], [.36, .30, .26]] : FACES; return Array.from({ length: n }, () => [WOOLS[r() < .92 ? r() * 4 | 0 : 4], F[lamb ? r() * 3 | 0 : r() < .5 ? 0 : 1 + (r() * 4 | 0)]]); };
const one = new THREE.Sphere();
const yawTo = (dx, dy) => atan2(dx, -dy); // 模型朝 -Y 为 0

// ---------------------------------------------------------------- 羊
const WOOLS = [[1, 1, 1], [1.02, .99, .94], [.96, .97, 1], [1.03, 1.02, .99], [.95, .91, .83]], FACES = [[1, 1, 1], [.72, .70, .70], [1.32, 1.28, 1.22], [.88, .84, .80], [2.15, 2.35, 2.6]];
const FOLD = { sheep: [[.115, -.335, .010, .9], [.215, .135, .012, 0]], lamb: [[.050, -.150, .008, .9], [.092, .050, .008, 0]] };
class Sheep extends Beast {
  constructor(kin, i, o) {
    super(kin, i, o); this.lamb = !!o.lamb; this.r = o.rnd; const id = kin.id, b = kin.bind, P = n => [b[id[n] * 3 + 1], b[id[n] * 3 + 2]];
    this.b = { chest: id.chest * 3, neck: id.neck * 3, head: id.head * 3, jaw: id.jaw * 3, eye: id.eye * 3, glint: id.glint * 3, earL: id.earL * 3, earR: id.earR * 3, tail: id.tail * 3, body: id.body * 3, faL: id.faL * 3, faR: id.faR * 3 };
    const C = P('chest'), N = P('neck'), H = P('head'); this.g = { C, N: [N[0] - C[0], N[1] - C[1]], Q: hypot(H[0] - N[0], H[1] - N[1]), q0: atan2(N[0] - H[0], H[1] - N[1]), M: o.lamb ? [-.155, -.030] : [-.262, -.088] };
    Object.assign(this, { graze: 0, wantGraze: 0, lookY: 0, lookP: 0, wantY: 0, wantP: 0, wantLie: 0, tilt: 0, eye: 1, shut: 0, blink: 0, blinkAt: 0, earAt: 0, ear: 0, earSide: 0, chewing: 0, wag: 0, wagAt: 0, clock: this.r() * 50, rub: 0, ahead: 0, aheadZ: 0, aheadAt: 0, open: 0, fear: 0 }); this.blinkAt = this.clock + 1 + this.r() * 4; this.earAt = this.clock + this.r() * 4; this.wagAt = this.clock + 2 + this.r() * 9;
  }
  // 头要朝世界里某一点看
  lookAt(x, y, z) { const dx = x - this.x, dy = y - this.y, d = hypot(dx, dy); this.wantY = clamp(wrap(yawTo(dx, dy) - this.yaw), -1.75, 1.75); this.wantP = clamp(-atan2(z - this.z - this.g.C[1] * 1.5 * this.scale, max(d, .4)), -.55, .5); }
  lookOff() { this.wantY = 0; this.wantP = 0; }
  show(dt) {
    const { rot: R, b, g, scale: k } = this, t = this.clock += dt, r = this.r, soft = this.lamb ? 1.35 : 1;
    this.graze = damp(this.graze, this.wantGraze, 3.2 * soft, dt); this.lookY = damp(this.lookY, this.wantY, 4 * soft, dt); this.lookP = damp(this.lookP, this.wantP, 4 * soft, dt); const lieV = this.wantLie - this.lie; this.lie += clamp(lieV, -dt / 1.5, dt / 1.8);
    if (t > this.blinkAt) { this.blinkAt = t + 1.6 + r() * 4.5; this.blink = .15; } this.blink = max(0, this.blink - dt); this.eye = damp(this.eye, this.blink > 0 ? .06 : 1 - this.shut * .93, 26, dt);
    if (t > this.earAt) { this.earAt = t + (this.lamb ? 1 : 1.6) + r() * 5; this.ear = .5; this.earSide = r() < .3 ? 0 : r() < .5 ? 1 : -1; } this.ear = max(0, this.ear - dt); const flick = sin(this.ear * 38) * min(1, this.ear * 5) * .55;
    if (t > this.wagAt) { this.wagAt = t + (this.lamb ? 3 : 7) + r() * 10; this.wag = this.lamb ? 1.4 : .8; } this.wag = max(0, this.wag - dt);
    const L = sm(0, 1, this.lie), G = this.graze * (1 - L), up = 1 - G;
    // 低头吃草：先压低前胸，再解出脖子要转多少，嘴才刚好碰到草
    const c = .24 * G, long = .20 * G, drop = (.012 * G + .008) * (this.lamb ? .6 : 1), tear = G > .8 ? max(0, sin(t * 2.1 + this.i)) ** 8 * .07 : 0, face = 1.02 + tear * 2;
    if (G > .01 && (t > this.aheadAt)) { this.aheadAt = t + .35 + (this.v > .05 ? 0 : 1.2); const d = (g.Q + .32) * k; this.aheadZ = this.ground(this.x + sin(this.yaw) * d, this.y - cos(this.yaw) * d) - this.z + sin(this.pitch) * d; }
    this.ahead = damp(this.ahead, this.aheadZ, 5, dt);
    const Nz = g.C[1] - drop + g.N[0] * sin(c) + g.N[1] * cos(c), vz = g.M[0] * sin(face) + g.M[1] * cos(face), need = clamp(((this.lamb ? .022 : .045) + this.ahead / k - Nz - vz) / (g.Q * (1 + long)), -.985, .9), dip = acos(need) - g.q0 - c;
    this.shift[b.head + 1] = -sin(g.q0) * g.Q * long; this.shift[b.head + 2] = cos(g.q0) * g.Q * long; // 够草时脖子会抻长一截
    this.shift[b.faL + 2] = this.shift[b.faR + 2] = (this.lamb ? .035 : .058) * G; // 前胸压低时肩膀在毛里往上滑，前腿仍然站直
    const lift = -.10 * this.act * up, neck = lift + this.nod * up + this.lookP * .35 * up + L * .05, yaw = this.lookY * (1 - .75 * G);
    R[b.chest] = c; R[b.chest + 2] = yaw * .10 + this.turn * .10; R[b.neck] = lerp(neck, dip, sm(0, 1, G)); R[b.neck + 2] = yaw * .42 * up + sin(t * .9 + this.i) * .10 * G; R[b.neck + 1] = yaw * -.10 * up;
    R[b.head] = lerp(this.lookP * .65 - this.nod * .5 + this.rub * .10 * sin(t * 5.2), face - c - dip, sm(.0, 1, G)); R[b.head + 2] = yaw * .48 + sin(t * 4.3) * .05 * G * tear * 8 + this.rub * .16 * sin(t * 2.6); R[b.head + 1] = this.tilt + this.rub * .20 * sin(t * 2.6 + .8);
    const chew = this.chewing * (.5 + .5 * sin(t * 9.4)); R[b.jaw] = chew * .16 + this.open * .38; R[b.jaw + 2] = this.chewing * sin(t * 9.4 + 1) * .09; this.open = max(0, this.open - dt * 1.6);
    const ef = (this.earSide >= 0 ? flick : 0), eg = (this.earSide <= 0 ? flick : 0), back = this.fear; R[b.earL + 1] = ef + .10 + this.shut * .25 + back * .25; R[b.earR + 1] = -eg - .10 - this.shut * .25 - back * .25; R[b.earL + 2] = back * .55 + ef * .4; R[b.earR + 2] = -back * .55 - eg * .4;
    R[b.tail + 2] = sin(t * 26) * min(1, this.wag * 3) * (this.lamb ? .55 : .3); R[b.tail] = this.act * -.08; this.scl[b.eye + 2] = this.eye; this.scl[b.eye] = 1 + (1 - this.eye) * .12; this.scl[b.glint] = this.scl[b.glint + 1] = this.scl[b.glint + 2] = this.eye > .45 ? 1 : 0;
    const breath = sin(t * 1.9 + this.i * 2) * .006; this.scl[b.body] = 1 + breath; this.scl[b.body + 2] = 1 + breath * .6;
    this.fold(this.lie, this.lie, this.lamb ? FOLD.lamb : FOLD.sheep); this.write((drop + (this.lamb ? .222 : .262) * L) * k, sin(PI * this.lie) * .20 * (1 - this.lie * .4));
  }
}

// ---------------------------------------------------------------- 周围环境：哪里能走
export function makeWorld(ctx, site) {
  const T = ctx.terrain, C = ctx.colliders || {}, n = new THREE.Vector3(), p = { x: 0, y: 0, z: 0 };
  const block = [...(site?.buildings || []).map(b => ({ x: b.x, y: b.y, r: hypot(b.w, b.d) / 2 + .9 })), ...(site?.cherries || []).map(c => ({ x: c.x, y: c.y, r: .75 * (c.s || 1) }))];
  const wet = (x, y) => T.water(x, y) > T.NONE + 1;
  return {
    ground: (x, y) => T.height(x, y), floor: (x, y, z, step = .5) => C.floor ? C.floor(x, y, z, step) : T.height(x, y), wet, block,
    // 能不能待在这里：不在水里、不太陡、不贴着房子和树干
    free(x, y, pad = .6) { for (const b of block) { const dx = x - b.x, dy = y - b.y, r = b.r + pad; if (dx * dx + dy * dy < r * r) return false; } if (wet(x, y) || wet(x + 1, y) || wet(x - 1, y) || wet(x, y + 1) || wet(x, y - 1)) return false; T.normal(x, y, n); if (n.z < .80) return false; if (!C.push) return true; p.x = x; p.y = y; p.z = T.height(x, y); return !C.push(p, .3 + pad * .4, .8, .25); },
    // 被固体挡住就推开（羊、狗走动时用）
    push(b, r) { if (!C.push) return false; p.x = b.x; p.y = b.y; p.z = b.z; if (!C.push(p, r, .8, .25)) return false; b.x = p.x; b.y = p.y; return true; },
    floorNear: (x, y) => C.floor ? C.floor(x, y, T.height(x, y) + .35, 0) : T.height(x, y), // 台阶、石板也算地面
  };
}

// ---------------------------------------------------------------- 羊群
class Flock {
  constructor(ctx, world, spot, adults, lambs, seed = 11) {
    const r = this.r = seeded(seed); Object.assign(this, { ctx, world, spot, adults, lambs, all: [], cx: spot.x, cy: spot.y, clock: 0, pet: null, resting: 0, others: [] });
    const put = (kin, i, lamb, near) => {
      let x, y, k = 0; do { const a = r() * TAU, d = sqrt(r()); x = near ? near.x + cos(a) * (.9 + r()) : spot.x + cos(a) * d * spot.rx; y = near ? near.y + sin(a) * (.9 + r()) : spot.y + sin(a) * d * spot.ry; } while (++k < 60 && (!world.free(x, y) || (!near && this.all.some(o => hypot(o.x - x, o.y - y) < 1.7 - k * .015))));
      const s = new Sheep(kin, i, { x, y, yaw: .9 + (r() - .5) * 2.6, lamb, scale: lamb ? .95 + r() * .18 : .93 + r() * .16, ground: world.ground, rnd: seeded(seed * 977 + this.all.length * 31) });
      Object.assign(s, { st: 'graze', tm: 2 + r() * 10, tx: x, ty: y, notice: 0, noticeCd: r() * 6, delay: 0, acc: 0, sx: 0, sy: 0, mom: near || null, wantGraze: r() < .8 ? 1 : 0, len: lamb ? .30 : .60, wid: lamb ? .17 : .36, hopAt: 0 }); s.graze = s.wantGraze;
      if (!near && r() < .16) { s.st = 'lie'; s.lie = s.wantLie = 1; s.wantGraze = s.graze = 0; s.tm = 12 + r() * 40; } this.all.push(s); return s;
    };
    for (let i = 0; i < adults.n; i++) put(adults, i, false); const moms = this.all.filter(s => s.st !== 'lie'); for (let i = 0; i < lambs.n; i++) put(lambs, i, true, moms[(i * 4 + 1) % moms.length]);
    ctx.fx?.on('call', d => this.call(d?.pos || ctx.hero.pos)); ctx.fx?.on('land', d => { if (d && d.v > 7) this.scare(d.pos || ctx.hero.pos, 6); });
  }
  say(s, id, gain = .6) { this.ctx.fx?.emit('sound', { id, pos: new THREE.Vector3(s.x, s.y, s.z + .7), gain }); if (id === 'baa' || id === 'lamb') s.open = 1; }
  // 吹口哨：近处的羊抬头应一声，陆续跟过来
  call(p) { const near = this.all.map(s => [hypot(s.x - p.x, s.y - p.y), s]).filter(a => a[0] < 34).sort((a, b) => a[0] - b[0]).slice(0, 15); near.forEach(([d, s], i) => { s.st = 'follow'; s.tm = 22 + this.r() * 6; s.delay = .5 + d * .05 + this.r() * 1.3; s.ring = i; s.wantLie = 0; s.answer = i < 5 ? .7 + i * .45 + this.r() * .3 : 0; }); return near.length; }
  scare(p, R) { for (const s of this.all) { const d = hypot(s.x - p.x, s.y - p.y); if (d < R && s.st !== 'flee') this.bolt(s, p, d); } }
  bolt(s, p, d) { const a = atan2(s.y - p.y, s.x - p.x) + (this.r() - .5) * .9; Object.assign(s, { st: 'flee', tm: 1.6 + this.r() * 1.2, delay: this.r() * .22 + d * .02, tx: cos(a), ty: sin(a), wantGraze: 0, wantLie: 0, hopped: this.r() < (s.lamb ? .8 : .35) ? 0 : 1 }); if (this.r() < .18) this.say(s, s.lamb ? 'lamb' : 'baa', .8); }
  spotNear(s, x, y, a, b) { for (let k = 0; k < 14; k++) { const q = this.r() * TAU, d = lerp(a, b, sqrt(this.r())), u = x + cos(q) * d, v = y + sin(q) * d; if (this.inside(u, v, k > 9 ? 1.5 : 1) && this.world.free(u, v) && !this.all.some(o => o !== s && hypot(o.x - u, o.y - v) < (o.lamb || s.lamb ? .8 : 1.35))) { s.tx = u; s.ty = v; return true; } } s.tx = this.cx + (this.r() - .5) * this.spot.rx; s.ty = this.cy + (this.r() - .5) * this.spot.ry; return this.world.free(s.tx, s.ty); }
  inside(x, y, k = 1) { return ((x - this.cx) / this.spot.rx) ** 2 + ((y - this.cy) / this.spot.ry) ** 2 < k; }
  rest(s) { // 吃够一阵，决定接下来干什么
    const q = this.r(), night = this.ctx.light?.wbNight.value > .6 || this.ctx.weather?.rain > .4; // 下雨时和夜里一样，多半卧着挤在一起
    if (s.mom) { if (q < (night ? .1 : .42)) { s.st = 'play'; s.tm = 2.5 + this.r() * 3.5; this.spotNear(s, s.mom.x, s.mom.y, 2, 5.5); } else if (q < .60 || night) { s.st = 'lie'; s.tm = 10 + this.r() * 16; } else { s.st = 'walk'; s.tm = 6; this.spotNear(s, s.mom.x, s.mom.y, .8, 1.8); } }
    else if (q < (night ? .75 : .13) && this.resting < this.all.length * (night ? .85 : .28)) { s.st = 'lie'; s.tm = (night ? 60 : 24) + this.r() * 40; }
    else if (q < .30) { s.st = 'look'; s.tm = 1.8 + this.r() * 3; const o = this.all[this.r() * this.all.length | 0]; s.gazeX = o.x; s.gazeY = o.y; if (this.r() < .25) this.say(s, 'baa', .45); }
    else { s.st = 'walk'; s.tm = 9; this.spotNear(s, s.x, s.y, .9, 3.8); }
  }
  steer(s, dt, tx, ty, v, rate) {
    let dx = tx - s.x, dy = ty - s.y; const d = hypot(dx, dy) || 1, k = clamp(v, .3, 1.4); dx = dx / d + s.sx * k; dy = dy / d + s.sy * k;
    if (v > .1 && (s.peek = (s.peek || 0) - dt) < 0) { s.peek = .25; const l = hypot(dx, dy) || 1, a = .9 + v * .3; s.bad = this.world.free(s.x + dx / l * a, s.y + dy / l * a, .25) ? 0 : 1; }
    if (s.bad) { const bx = this.cx - s.x, by = this.cy - s.y, l = hypot(bx, by) || 1; dx = dx * .2 + bx / l; dy = dy * .2 + by / l; if (s.st === 'walk' && this.r() < dt) s.tm = 0; }
    const face = yawTo(dx, dy), e = abs(wrap(face - s.yaw)); s.move(dt, v * (e > 1.9 ? .15 : max(.25, cos(e * .8))), face, rate); return d;
  }
  update(dt, t, eye, seen) {
    const { ctx, world, all, r } = this, H = ctx.hero, hp = H.pos, hv = hypot(H.vel.x, H.vel.y, H.vel.z), high = hp.z - world.ground(hp.x, hp.y); this.clock += dt;
    this.cx = this.spot.x + sin(this.clock * .011) * this.spot.rx * .3; this.cy = this.spot.y + sin(this.clock * .0083 + 1) * this.spot.ry * .3;
    const fear = high > .8 ? (high < 7 && hv > 5 ? 9 : 0) : hv > 4.4 ? 5.2 : 0; this.resting = 0; this.pet = null; let best = 1.9;
    this.space(dt);
    for (const s of all) {
      if (s.st === 'lie') this.resting++; const dx = hp.x - s.x, dy = hp.y - s.y, d = hypot(dx, dy); if (d < best && high < .9 && s.st !== 'flee' && s.st !== 'pet' && hv < 3) { best = d; this.pet = s; }
      s.acc += dt; const every = !seen ? 6 : s.kin.near[s.i] < 22 ? 1 : s.kin.near[s.i] < 45 ? 2 : 4; if ((s.kin.tick + s.i) % every) continue; const h = min(s.acc, .12); s.acc = 0; this.think(s, h, d, fear && d < fear && H.vel.x * -dx + H.vel.y * -dy > 0 && !(s.st === 'follow' && high < .8), hp, hv);
    }
  }
  think(s, dt, d, threat, hp, hv) {
    const { r } = this; s.tm -= dt; s.noticeCd -= dt; s.notice -= dt; s.fear = damp(s.fear, s.st === 'flee' ? 1 : 0, 5, dt); s.chewing = 0; s.shut = damp(s.shut, 0, 3, dt); s.rub = damp(s.rub, 0, 4, dt); s.tilt = damp(s.tilt, 0, 4, dt);
    if (threat && s.st !== 'flee') this.bolt(s, hp, d); if (s.answer > 0 && (s.answer -= dt) <= 0) this.say(s, s.lamb ? 'lamb' : 'baa', .7);
    let v = 0; const cruise = s.lamb ? .55 : .62;
    // 主角走近：停嘴抬头看一会儿
    if (d < 4.6 && s.noticeCd < 0 && (s.st === 'graze' || s.st === 'lie' || s.st === 'look')) { s.notice = 1.8 + r() * 2.4; s.noticeCd = 6 + r() * 9; }
    switch (s.st) {
      case 'graze': s.wantGraze = s.notice > 0 ? 0 : 1; s.chewing = s.notice > 0 ? 0 : 1; if (s.notice > 0) s.lookAt(hp.x, hp.y, hp.z + 1.1); else s.lookOff();
        if (s.notice <= 0 && (s.bite = (s.bite ?? r() * 4) - dt) < 0) { v = .26; if (s.bite < -.9 - s.i % 3 * .3) s.bite = 2.5 + r() * 5; } // 啃几口，往前挪小半步
        if (s.tm < 0) this.rest(s); if (s.mom && hypot(s.mom.x - s.x, s.mom.y - s.y) > 3.2) { s.st = 'come'; s.tm = 9; }
        this.steer(s, dt, s.x + sin(s.yaw), s.y - cos(s.yaw), v, .7); break;
      case 'walk': { s.wantGraze = s.mom ? 0 : .35; s.lookOff(); const e = this.steer(s, dt, s.tx, s.ty, cruise, 1.8); if (e < .35 || s.tm < 0) { s.st = 'graze'; s.tm = 6 + r() * 11; } break; }
      case 'look': s.wantGraze = 0; s.lookAt(s.notice > 0 ? hp.x : s.gazeX, s.notice > 0 ? hp.y : s.gazeY, s.z + .7); s.chewing = 1; this.steer(s, dt, s.x + sin(s.yaw), s.y - cos(s.yaw), 0, .5); if (s.tm < 0) { s.st = 'graze'; s.tm = 5 + r() * 9; } break;
      case 'lie': { s.wantGraze = 0; s.wantLie = 1; const night = this.ctx.light?.wbNight.value > .6, doze = night || (s.i % 3 === 0 && s.notice <= 0); s.shut = damp(s.shut, doze && s.notice <= 0 ? 1 : 0, 2, dt); s.chewing = doze ? 0 : .8; if (s.notice > 0) s.lookAt(hp.x, hp.y, hp.z + 1); else { s.wantY = sin(s.clock * .13 + s.i) * .5; s.wantP = doze ? .28 : 0; }
        s.move(dt, 0, s.yaw); if (s.tm < 0 || (d < .75 && hv > .6)) { s.wantLie = 0; if (s.lie < .05) { s.st = 'graze'; s.tm = 4 + r() * 8; } } break; }
      case 'flee': { s.wantGraze = 0; s.wantLie = 0; s.lookOff(); if ((s.delay -= dt) > 0 || s.lie > .5) { s.move(dt, 0, s.yaw); break; } if (!s.hopped && s.v > 1.5) { s.hopped = 1; s.jump(s.lamb ? .26 : .30, .44); }
        if (s.lamb && s.v > 2 && (s.hopAt -= dt) < 0) { s.hopAt = .7 + r() * .8; s.jump(.2, .36); }
        const calm = s.tm < 0, out = !this.inside(s.x, s.y, 3.2) ? 1.2 : .25, bx = this.cx - s.x, by = this.cy - s.y, l = hypot(bx, by) || 1; this.steer(s, dt, s.x + s.tx + bx / l * out, s.y + s.ty + by / l * out, (s.lamb ? 3.4 : 3.9) * (calm ? .5 : 1), 4.2);
        if (calm && (d > 8 || s.tm < -1.5)) { s.st = 'alert'; s.tm = 1.2 + r() * 2.2; } break; }
      case 'alert': s.wantGraze = 0; s.lookAt(hp.x, hp.y, hp.z + .8); s.move(dt, 0, s.yaw); if (s.tm < 0) { s.st = 'back'; s.tm = 26; this.spotNear(s, this.cx, this.cy, 0, max(this.spot.rx, this.spot.ry) * .9); if (r() < .3) this.say(s, s.lamb ? 'lamb' : 'baa', .5); } break;
      case 'back': { s.lookOff(); s.wantGraze = 0; const far = hypot(s.tx - s.x, s.ty - s.y), e = this.steer(s, dt, s.tx, s.ty, far > 7 ? 1.7 : .75, 2.2); if (e < .6 || s.tm < 0) { s.st = 'graze'; s.tm = 6 + r() * 12; } break; }
      case 'follow': { s.wantLie = 0; s.wantGraze = 0; s.lookAt(hp.x, hp.y, hp.z + 1); if ((s.delay -= dt) > 0 || s.lie > .4) { s.move(dt, 0, s.yaw); break; } const a = s.ring * 2.4 + 1, R = 1.7 + s.ring * .16, gx = hp.x + cos(a) * R, gy = hp.y + sin(a) * R, e = hypot(gx - s.x, gy - s.y);
        if (e < .5 || d < 1.5) this.steer(s, dt, hp.x, hp.y, 0, 1.4); else this.steer(s, dt, gx, gy, e > 7 ? 2.6 : e > 3 ? 1.7 : .8, 2.6); if (s.lamb && s.v > 1.2 && (s.hopAt -= dt) < 0) { s.hopAt = 1 + r() * 1.4; s.jump(.17, .36); }
        if (s.tm < 0) { s.st = this.inside(s.x, s.y, 1.6) ? 'graze' : 'back'; s.tm = 14 + r() * 10; if (s.st === 'back') this.spotNear(s, this.cx, this.cy, 0, this.spot.rx * .8); } break; }
      case 'pet': { s.wantGraze = 0; s.lookAt(hp.x, hp.y, hp.z + .8); s.wantP += .10; const on = s.tm < 3.7 && s.tm > .5; s.shut = damp(s.shut, on ? 1 : 0, 7, dt); s.rub = damp(s.rub, on ? 1 : 0, 5, dt); s.tilt = damp(s.tilt, on ? (s.wantY > 0 ? -.16 : .16) : 0, 5, dt); s.move(dt, 0, s.lie > .3 ? s.yaw : s.yaw + clamp(s.wantY, -.5, .5) * (abs(s.wantY) > .9 ? 1 : 0), .8); if (on && !s.loved) { s.loved = 1; s.wag = 1.2; this.love?.(s); this.say(s, s.lamb ? 'lamb' : 'baa', .7); } if (s.tm < 0) { s.loved = 0; s.st = s.was || 'graze'; s.tm = 4 + r() * 6; s.noticeCd = 6; } break; }
      case 'led': s.led(dt, hp); break; // 剧情里走散的那只，由 story.js 带路
      case 'play': case 'come': { const M = s.mom, home = s.st === 'come'; if (home) { s.tx = M.x - sin(M.yaw) * .1 + cos(M.yaw) * .75; s.ty = M.y + cos(M.yaw) * .1 + sin(M.yaw) * .75; } s.wantGraze = 0; s.lookOff(); const e = this.steer(s, dt, s.tx, s.ty, e2v(hypot(s.tx - s.x, s.ty - s.y)), 4); if (s.v > 1 && (s.hopAt -= dt) < 0) { s.hopAt = .45 + r() * .7; s.jump(.15 + r() * .12, .38); }
        if (home ? e < .45 || s.tm < 0 : s.tm < 0) { s.st = home ? 'graze' : 'come'; s.tm = home ? 4 + r() * 7 : 9; s.wag = home ? 1.5 : 0; if (!home && r() < .4) this.say(s, 'lamb', .5); } else if (!home && e < .6) this.spotNear(s, M.x, M.y, 1.5, 5); break; }
    }
    if (s.v > .1) this.world.push(s, s.wid + .06); s.show(dt);
  }
  // 羊和羊、羊和人之间留出身位：身体是长的，前后方向占的地方比左右大
  space(dt) {
    const { all, others } = this, n = all.length, reach = (s, ux, uy) => lerp(s.wid, s.len, abs(ux * sin(s.yaw) - uy * cos(s.yaw))); for (const s of all) { s.sx *= .6; s.sy *= .6; }
    for (let i = 0; i < n; i++) {
      const a = all[i];
      for (let j = i + 1; j < n; j++) {
        const b = all[j], dx = a.x - b.x, dy = a.y - b.y; if (abs(dx) > 1.9 || abs(dy) > 1.9) continue; const d = hypot(dx, dy) || .01, ux = dx / d, uy = dy / d, R = reach(a, ux, uy) + reach(b, ux, uy), g = 1 - (d - R) / .55; if (g <= 0) continue;
        const w = min(g, 1.4) * .5; a.sx += ux * w; a.sy += uy * w; b.sx -= ux * w; b.sy -= uy * w; if (d < R) { const p = min(R - d, 1.1 * dt) * .5, la = a.lie > .5 ? 0 : 1, lb = b.lie > .5 ? 0 : 1; a.x += ux * p * la * (1 + (1 - lb)); a.y += uy * p * la * (1 + (1 - lb)); b.x -= ux * p * lb * (1 + (1 - la)); b.y -= uy * p * lb * (1 + (1 - la)); }
      }
      for (const o of others) { if (o.pos && a.st === 'pet') continue; /* 正被摸着的这只不躲她 */ const p = o.pos || o, dx = a.x - p.x, dy = a.y - p.y; if (abs(dx) > 1.8 || abs(dy) > 1.8 || (o.pos && o.pos.z > a.z + 1.2)) continue; const d = hypot(dx, dy) || .01, R = reach(a, dx / d, dy / d) + (o.rad || .3), g = 1 - (d - R) / .5; if (g <= 0) continue; a.sx += dx / d * g; a.sy += dy / d * g; if (d < R && a.lie < .5) { const q = min(R - d, 1.6 * dt); a.x += dx / d * q; a.y += dy / d * q; } }
    }
  }
}
const e2v = d => d > 1.6 ? 2.9 : d > .6 ? 1.4 : .5;


// ---------------------------------------------------------------- 狗和猫：同一套四足步子，加坐、卧、伸懒腰、摇尾巴
export const HABIT = {
  dog: { fold: [[.080, -.330, .0, 0], [.120, .150, .0, 0]], sitHind: [[0, 0, 0, 0], [.105, .110, .0, 0]], lieDrop: .272, sitPitch: -.55, sitBack: -.165, sitDrop: .150, tails: ['tail1', 'tail2', 'tail3'], tailUp: .35 },
  cat: { fold: [[.030, -.120, .0, .4], [.052, .110, .0, 0]], sitHind: [[0, 0, 0, 0], [.050, .060, .0, 0]], lieDrop: .112, sitPitch: -.50, sitBack: -.060, sitDrop: .063, tails: ['tail1', 'tail2', 'tail3', 'tail4'], tailUp: .9 },
};
export class Pet extends Beast {
  constructor(kin, i, o) {
    super(kin, i, o); this.h = HABIT[o.kind]; this.kind = o.kind; this.r = o.rnd; const id = kin.id; this.b = Object.fromEntries(Object.keys(id).map(k => [k, id[k] * 3])); this.headZ = kin.bind[id.head * 3 + 2];
    Object.assign(this, { clock: 0, sit: 0, wantSit: 0, wantLie: 0, bow: 0, wantBow: 0, lookY: 0, lookP: 0, wantY: 0, wantP: 0, eye: 1, shut: 0, blinkAt: 2, blink: 0, open: 0, fear: 0, tailUp: 0, wag: 0, wantWag: 0, pant: 0, wantPant: 0, tilt: 0, wantTilt: 0, curl: 0, wantCurl: 0, rub: 0, st: '', tm: 0, acc: 0, earAt: 2, ear: 0 });
  }
  lookAt(x, y, z) { const dx = x - this.x, dy = y - this.y, d = hypot(dx, dy); this.wantY = clamp(wrap(yawTo(dx, dy) - this.yaw), -1.5, 1.5); this.wantP = clamp(-atan2(z - this.z - this.headZ * this.scale * (1 - .4 * this.lie), max(d, .3)), -.75, .6); }
  lookOff() { this.wantY = this.wantP = 0; }
  // 目标点走法：到了返回 true
  go(dt, x, y, v, rate = 3, stop = .3) { const dx = x - this.x, dy = y - this.y, d = hypot(dx, dy), e = abs(wrap(yawTo(dx, dy) - this.yaw)); if (d < stop) { this.move(dt, 0, this.yaw, rate); return true; } this.move(dt, min(v, .35 + d * 1.8) * (e > 1.8 ? .25 : max(.3, cos(e * .7))), yawTo(dx, dy), rate); return false; }
  show(dt) {
    const { rot: R, scl: S, shift: M, b, h, r } = this, cat = this.kind === 'cat', t = this.clock += dt, ease = (k, w, q) => { this[k] = damp(this[k], this[w], q, dt); };
    ease('sit', 'wantSit', 4.5); ease('bow', 'wantBow', 3.2); ease('lookY', 'wantY', 5); ease('lookP', 'wantP', 5); ease('wag', 'wantWag', 5); ease('pant', 'wantPant', 4); ease('tilt', 'wantTilt', 5); ease('curl', 'wantCurl', 2.5); this.lie += clamp(this.wantLie - this.lie, -dt / .8, dt / .9);
    if (t > this.blinkAt) { this.blinkAt = t + 1.5 + r() * 4; this.blink = .13; } this.blink = max(0, this.blink - dt); this.eye = damp(this.eye, this.blink > 0 ? .06 : 1 - this.shut * .93, 26, dt);
    if (t > this.earAt) { this.earAt = t + 1.5 + r() * 5; this.ear = .4; } this.ear = max(0, this.ear - dt);
    const L = sm(0, 1, this.lie), s = this.sit * (1 - L), w = this.bow * (1 - L), run = this.gait === 2 ? this.act : 0, breath = sin(t * (2 + this.pant * 9)) * (.008 + .010 * this.pant), nap = this.curl * L;
    M[b.body + 1] = h.sitBack * s + (cat ? .02 : .05) * w; S[b.body] = 1 + breath + (cat ? .20 * L : 0); S[b.chest] = 1 + breath + (cat ? .14 * L : 0); // 猫揣起手来会摊成一团
    R[b.chest + 2] = this.turn * .10 + this.lookY * .10; R[b.body + 2] = -this.turn * .05 + sin(t * this.wagHz()) * .05 * this.wag; R[b.chest] = run * this.rock * -.9 + w * .10;
    R[b.neck] = this.nod - .10 * this.act + s * .34 + w * (cat ? -.75 : -.55) + nap * .50 + run * .22 - this.lookP * -.30; R[b.neck + 2] = this.lookY * .38 + nap * .22;
    R[b.head] = this.lookP * .7 + s * .26 + w * (cat ? -.20 : -.10) - nap * .34 - run * .12 + this.pant * sin(t * 11) * .012 + this.rub * sin(t * 4.4) * .12; R[b.head + 2] = this.lookY * .55 + nap * .18 + this.rub * sin(t * 2.7) * .20; R[b.head + 1] = this.tilt + this.rub * sin(t * 2.7 + .9) * .22 + nap * .16;
    const flick = sin(this.ear * 40) * min(1, this.ear * 6) * .35, back = run * .5 + this.rub * .3 + this.fear * .6; R[b.earL + 1] = -flick + back * .5; R[b.earR + 1] = -back * .5; R[b.earL + 2] = back * .5; R[b.earR + 2] = -back * .5;
    if (b.jaw !== undefined) { R[b.jaw] = this.pant * .24 + this.open * .38; S[b.tongue + 1] = S[b.tongue] = S[b.tongue + 2] = this.pant > .15 ? 1 : .01; R[b.tongue] = .22 * this.pant + sin(t * 11) * .06 * this.pant; this.open = max(0, this.open - dt * 4); }
    S[b.eye + 2] = this.eye; S[b.glint] = S[b.glint + 1] = S[b.glint + 2] = this.eye > .45 ? 1 : 0;
    const T = h.tails, wv = sin(t * this.wagHz()), slow = sin(t * 1.3), n = T.length, up = cat ? .55 * this.act + .95 * w + 1.15 * this.tailUp : .30 + .45 * this.wag + .25 * w - .30 * run; // 尾巴：狗摇，猫慢慢卷
    for (let k = 0; k < n; k++) { const q = b[T[k]], f = k / (n - 1); R[q] = up * (k ? (cat ? .30 : .12) : 1) * (1 - L) * (1 - s * .7) - (cat ? s * (k ? -.05 : .10) + L * (k ? -.04 : .22) : s * (k ? -.14 : -.42) + L * (k ? -.10 : .15)); R[q + 2] = wv * this.wag * (.42 + .12 * k) + (cat ? (L + s) * [1.55, .62, .42, .30][k] + slow * .08 * (k + 1) * (1 - nap * .7) : L * .25) + this.turn * -.12; }
    const hf = max(L, 0), hh = max(L, s); if (L > .002) this.fold(hf, 0, h.fold); this.fold(0, hh, L > s ? h.fold : h.sitHind);
    if (w > .01) { const c = cos(this.yaw), z = sin(this.yaw), d = (cat ? .085 : .17) * w * this.scale; for (const f of [0, 4]) { this.out[f] += z * d; this.out[f + 1] -= c * d; } }
    this.write((h.lieDrop * L + h.sitDrop * s + (cat ? .022 : .05) * w) * this.scale, h.sitPitch * s + (cat ? .40 : .34) * w);
  }
  wagHz() { return this.kind === 'dog' ? 13 : 2; }
}

class Dog {
  constructor(ctx, world, flock, spot, kin) { Object.assign(this, { ctx, world, flock, kin, spot, r: seeded(71), a: 0, cool: 14, back: null }); const p = this.p = new Pet(kin, 0, { kind: 'dog', x: spot[0], y: spot[1], yaw: 1, scale: 1.04, ground: world.ground, rnd: seeded(72), accel: 6 }); p.rad = .34; p.st = 'watch'; p.tm = 4; this.a = atan2(p.y - flock.spot.y, p.x - flock.spot.x); }
  say(id, gain = .7) { this.p.open = 1; this.ctx.fx?.emit('sound', { id, pos: new THREE.Vector3(this.p.x, this.p.y, this.p.z + .5), gain }); }
  ring(a, k = 1) { const s = this.flock.spot; return [this.flock.cx + cos(a) * (s.rx + 2.6) * k, this.flock.cy + sin(a) * (s.ry + 2.6) * k]; }
  petted(at) { const p = this.p; p.st = 'pet'; p.tm = 5; p.lookAt(at.x, at.y, at.z + 1); this.loved = 0; }
  update(dt) {
    const p = this.p, { r, flock: F } = this, H = this.ctx.hero.pos, hv = hypot(this.ctx.hero.vel.x, this.ctx.hero.vel.y), d = hypot(H.x - p.x, H.y - p.y), low = H.z - this.world.ground(H.x, H.y) < 1.4; p.tm -= dt; this.cool -= dt; p.wantSit = p.wantLie = p.wantBow = p.wantTilt = 0; p.shut = damp(p.shut, 0, 5, dt); p.rub = damp(p.rub, 0, 4, dt); p.wantWag = 0; p.wantPant = 0;
    // 有羊跑散了：绕到最远那只的外侧把它往回赶
    let stray = null, far = 0; for (const s of F.all) if (s.st === 'back' || s.st === 'alert') { const q = hypot(s.x - F.cx, s.y - F.cy); if (q > far) { far = q; stray = s; } }
    if (stray && far > max(F.spot.rx, F.spot.ry) * .95 && p.st !== 'pet' && p.st !== 'herd' && p.st !== 'led') { p.st = 'herd'; p.tm = 12; if (r() < .7) this.say('bark'); }
    switch (p.st) {
      case 'led': this.led(dt); break; // 由 story.js 指路
      case 'patrol': { const q = this.ring(this.a, .98 + .06 * sin(this.a * 3)); p.lookAt(F.cx, F.cy, p.z + .4); p.wantY *= .5; p.wantP = 0; if (!this.world.free(q[0], q[1], .1)) this.a += this.dir * dt * .8; if (p.go(dt, q[0], q[1], 1.9, 2.6, 1.0)) this.a += this.dir * .16; if (p.tm < 0) { p.st = 'watch'; p.tm = 5 + r() * 8; this.how = r() < .45 ? 'sit' : r() < .7 ? 'lie' : 'stand'; } break; }
      case 'watch': { const q = d < 7 && low ? H : { x: F.cx, y: F.cy, z: p.z - .6 }; p.lookAt(q.x, q.y, (q.z ?? p.z) + .9); const turn = abs(p.wantY) > .7 ? yawTo(q.x - p.x, q.y - p.y) : p.yaw, still = abs(wrap(turn - p.yaw)) < .1; p.wantSit = still && this.how === 'sit' ? 1 : 0; p.wantLie = still && this.how === 'lie' ? 1 : 0; p.wantPant = .8; p.wantWag = d < 6 && low ? .7 : .1; p.move(dt, 0, p.lie > .2 ? p.yaw : turn, 2.4);
        if (this.cool < 0 && d < 16 && low && hv < 7) { p.st = 'greet'; p.tm = 14; this.cool = 45 + r() * 30; this.say('bark', .6); } else if (p.tm < 0) { p.st = 'patrol'; p.tm = 10 + r() * 12; this.dir = r() < .5 ? 1 : -1; this.a = atan2((p.y - F.cy) / F.spot.ry, (p.x - F.cx) / F.spot.rx); } break; }
      case 'greet': { p.lookAt(H.x, H.y, H.z + 1.1); p.wantWag = 1; p.wantPant = 1; const near = p.go(dt, H.x, H.y, d > 5 ? 5.4 : 2.6, 4.5, 1.15); if (near) { p.st = 'heel'; p.tm = 16 + r() * 8; this.wait = 0; } if (p.tm < 0 || !low) { p.st = 'patrol'; p.tm = 12; this.dir ||= 1; } break; }
      case 'heel': { // 跟在脚边：人停它坐下摇尾巴，人走它在侧后方跟着
        p.lookAt(H.x, H.y, H.z + 1.1); p.wantWag = 1; p.wantPant = .8; const vx = this.ctx.hero.vel.x, vy = this.ctx.hero.vel.y, v = hypot(vx, vy); if (v > .5) { this.wait = 0; p.go(dt, H.x - vx / v * .5 - vy / v * .9, H.y - vy / v * .5 + vx / v * .9, clamp(v * 1.15 + (d - 1) * .8, .8, 6.4), 4, .35); } else { this.wait += dt; if (d > 1.7) p.go(dt, H.x, H.y, 1.8, 4, 1.1); else { p.move(dt, 0, d > .3 ? yawTo(H.x - p.x, H.y - p.y) : p.yaw, 3); p.wantSit = this.wait > 1.3 ? 1 : 0; p.wantBow = this.wait > .2 && this.wait < 1.1 ? .8 : 0; } }
        if (p.tm < 0 || !low || d > 20) { p.st = 'patrol'; p.tm = 14; this.dir = r() < .5 ? 1 : -1; } break; }
      case 'pet': p.lookAt(H.x, H.y, H.z + .9); p.move(dt, 0, p.yaw + clamp(p.wantY, -1, 1) * .8, 2.4); p.wantSit = 1; p.wantWag = 1.25; p.wantPant = 1; if (p.tm < 4.3 && p.tm > 1) { p.shut = damp(p.shut, 1, 8, dt); p.rub = damp(p.rub, .6, 5, dt); p.wantTilt = .14; if (!this.loved) { this.loved = 1; this.love?.(p, .75); } } if (p.tm < 0) { p.st = 'heel'; p.tm = 9; this.wait = 1.5; } break;
      case 'herd': { p.lookOff(); if (!stray || p.tm < 0) { p.st = 'patrol'; p.tm = 8; this.dir ||= 1; break; } const bx = stray.x - F.cx, by = stray.y - F.cy, l = hypot(bx, by) || 1; p.go(dt, stray.x + bx / l * 2.4, stray.y + by / l * 2.4, 5.6, 4.4, .5); if (r() < dt * .22) this.say('bark', .7); break; }
    }
    if (p.v > .1) this.world.push(p, .26); p.show(dt);
  }
}

// ---------------------------------------------------------------- 猫
class Cat {
  constructor(ctx, world, spots, kin) { Object.assign(this, { ctx, world, spots, kin, k: 0, r: seeded(81), next: 0 }); const [x, y, yaw] = spots[0]; const p = this.p = new Pet(kin, 0, { kind: 'cat', x, y, yaw, scale: 1.12, ground: world.floorNear, rnd: seeded(82), accel: 2.4 }); p.st = 'nap'; p.tm = 30; p.lie = p.wantLie = 1; p.shut = 1; p.curl = p.wantCurl = 1; p.rad = .2; }
  say(id, gain = .6) { this.ctx.fx?.emit('sound', { id, pos: new THREE.Vector3(this.p.x, this.p.y, this.p.z + .3), gain }); }
  petted() { const p = this.p; this.was = p.st === 'nap' ? 'nap' : 'sit'; p.st = 'pet'; p.tm = 5; this.loved = 0; }
  update(dt) {
    const p = this.p, r = this.r, H = this.ctx.hero.pos, d = hypot(H.x - p.x, H.y - p.y), hv = hypot(this.ctx.hero.vel.x, this.ctx.hero.vel.y); p.tm -= dt; p.wantSit = p.wantLie = p.wantBow = p.wantTilt = 0; p.tailUp = damp(p.tailUp, 0, 3, dt); let shut = 0; p.rub = damp(p.rub, 0, 4, dt);
    switch (p.st) {
      case 'nap': { p.wantLie = 1; const near = d < 4.5 && hv > .3 || d < 1.8; this.stir = max(0, (this.stir || 0) - dt); if (near) this.stir = 3; p.wantCurl = this.stir > 0 ? .15 : 1; shut = this.stir > 0 ? .25 : 1; if (this.stir > 0) p.lookAt(H.x, H.y, H.z + 1); else p.lookOff(); p.move(dt, 0, p.yaw); if ((this.stand = (this.stand || 0) - dt) < 0) { this.stand = 2; p.plant(); } if (p.tm < 0) { p.st = 'stretch'; p.tm = 3.4; this.after = this.spots.length > 1 ? 'walk' : 'sit'; } break; }
      case 'stretch': p.wantCurl = 0; p.lookOff(); p.move(dt, 0, p.yaw); p.wantBow = p.tm < 2.7 && p.tm > .7 ? 1 : 0; p.tailUp = p.wantBow; shut = p.wantBow; if (p.tm < 0) { p.st = this.after; p.tm = 9 + r() * 8; if (p.st === 'walk') { p.tm = 25; this.k = (this.k + 1) % this.spots.length; } } break;
      case 'sit': p.wantSit = 1; if (d < 6) p.lookAt(H.x, H.y, H.z + 1); else { p.wantY = sin(p.clock * .35) * .9; p.wantP = 0; } shut = .25; p.move(dt, 0, p.yaw); if (p.tm < 0) { p.st = 'nap'; p.tm = 40 + r() * 50; p.curl = 0; } break;
      case 'walk': { p.lookOff(); p.tailUp = .8; const [x, y, yaw] = this.spots[this.k]; if (p.go(dt, x, y, .55, 2.4, .12)) { if (abs(wrap(yaw - p.yaw)) > .15) p.move(dt, 0, yaw, 1.6); else { p.st = 'sit'; p.tm = 6 + r() * 8; } } if (p.tm < 0) { p.st = 'sit'; p.tm = 8; } break; }
      case 'pet': if (this.was === 'nap') { p.wantLie = 1; p.wantCurl = .1; } else p.wantSit = 1; p.lookAt(H.x, H.y, H.z + .7); p.move(dt, 0, p.yaw); if (p.tm < 4.2 && p.tm > .8) { shut = 1; p.rub = damp(p.rub, 1, 5, dt); p.wantTilt = p.wantY > 0 ? -.2 : .2; if (!this.loved) { this.loved = 1; this.love?.(p, .45); this.say('purr'); } } if (p.tm < 0) { p.st = 'stretch'; p.tm = 3.4; this.after = 'sit'; this.say('meow', .5); } break;
    }
    p.shut = damp(p.shut, shut, 6, dt); p.show(dt);
  }
}

// ---------------------------------------------------------------- 母鸡
const HENS = [[1, 1, 1], [.60, .27, .12], [.86, .55, .30], [.30, .26, .27]];
class Hen extends Beast {
  constructor(kin, i, o) { super(kin, i, o); this.r = o.rnd; const id = kin.id; this.b = Object.fromEntries(Object.keys(id).map(k => [k, id[k] * 3])); this.home = o.home; Object.assign(this, { st: 'peck', tm: 1 + this.r() * 4, clock: this.r() * 9, peck: 0, dip: 0, wing: 0, look: 0, wantLook: 0, tx: this.x, ty: this.y, acc: 0, bobP: 0 }); }
  update(dt, world, hero, fx, all) {
    const r = this.r, H = hero.pos, dx = this.x - H.x, dy = this.y - H.y, d = hypot(dx, dy) || .01, hv = hypot(hero.vel.x, hero.vel.y), t = this.clock += dt; this.tm -= dt; let v = 0, face = this.yaw, dip = 0, rate = 4, flap = 0;
    if (this.st !== 'flee' && ((d < 2.6 && hv > 3.2) || (d < .8 && hv > .8))) { this.st = 'flee'; this.tm = 1.1 + r() * .8; this.wild = hv > 3.2 ? 1 : .4; const a = atan2(dy, dx) + (r() - .5) * 1.1; this.tx = cos(a); this.ty = sin(a); fx?.emit('sound', { id: 'cluck', pos: new THREE.Vector3(this.x, this.y, this.z + .3), gain: .8 }); if (this.wild === 1) this.jump(.42 + r() * .2, .62); }
    switch (this.st) {
      case 'peck': { const q = t * 1.35 % 1; dip = q < .62 ? 1 - .28 * max(0, sin(q * 30)) : 0; if (this.tm < 0) { const c = r(); this.st = c < .55 ? 'walk' : c < .8 ? 'look' : 'scratch'; this.tm = this.st === 'walk' ? 5 : 1.4 + r() * 2; for (let k = 0; k < 8; k++) { const a = r() * TAU, e = .4 + r() * 1.6; this.tx = this.x + cos(a) * e; this.ty = this.y + sin(a) * e; if (hypot(this.tx - this.home.x, this.ty - this.home.y) < this.home.r && !world.wet(this.tx, this.ty)) break; } if (hypot(this.x - this.home.x, this.y - this.home.y) > this.home.r) { this.tx = this.home.x; this.ty = this.home.y; this.tm = 14; this.st = 'walk'; } if (r() < .12) fx?.emit('sound', { id: 'cluck', pos: new THREE.Vector3(this.x, this.y, this.z + .3), gain: .35 }); } break; }
      case 'walk': { const ax = this.tx - this.x, ay = this.ty - this.y; face = yawTo(ax, ay); v = .42; if (hypot(ax, ay) < .15 || this.tm < 0) { this.st = 'peck'; this.tm = 2.5 + r() * 5; } break; }
      case 'look': if ((this.lookAtT = (this.lookAtT || 0) - dt) < 0) { this.lookAtT = .4 + r() * .9; this.wantLook = (r() - .5) * 2; } if (this.tm < 0) { this.st = 'peck'; this.tm = 2 + r() * 4; this.wantLook = 0; } break;
      case 'scratch': face = this.yaw + sin(t * 9) * .25; dip = .35; rate = 5; if (this.tm < 0) { this.st = 'peck'; this.tm = 2 + r() * 4; } break;
      case 'flee': face = yawTo(this.tx, this.ty); v = 2.5; flap = this.wild; rate = 9; if (this.tm < 0) { this.st = 'look'; this.tm = 1.6; } break;
    }
    for (const o of all) if (o !== this) { const ax = this.x - o.x, ay = this.y - o.y, e = hypot(ax, ay); if (e < .34 && e > .001) { this.x += ax / e * (.34 - e) * min(1, dt * 6); this.y += ay / e * (.34 - e) * min(1, dt * 6); } }
    this.move(dt, v, face, rate); if (this.v > .1) world.push(this, .14);
    this.dip = damp(this.dip, dip, 22, dt); this.wing = damp(this.wing, flap, 14, dt); this.look = damp(this.look, this.wantLook, 26, dt);
    const { rot: R, shift: M, b } = this, q = fract(this.phase * 2), jerk = (q < .3 ? sm(0, .3, q) : 1 - (q - .3) / .7) * .032 * this.act, lean = .95 * this.dip, w = this.wing, beat = sin(t * 44);  // 走路时头先探出去再等身子跟上
    M[b.neck + 1] = -jerk; R[b.body] = lean * .52 - w * .25; R[b.neck] = lean * 1.05 - w * .2; R[b.head] = -lean * .42 + w * .2; R[b.head + 2] = this.look; R[b.head + 1] = this.look * .3; R[b.tail] = -lean * .30 + sin(t * 2.3) * .04; R[b.tail + 2] = sin(t * 7) * .06;
    R[b.wingL + 1] = -w * (.95 + beat * .75); R[b.wingR + 1] = w * (.95 + beat * .75); R[b.wingL + 2] = w * -.55; R[b.wingR + 2] = w * .55; this.write(0, 0);
  }
}

// ---------------------------------------------------------------- 小鸟：一小群，人走近就扑棱棱飞起，绕一圈再落到别处
class Birds {
  constructor(ctx, world, kin, spots) {
    const r = this.r = seeded(91), n = kin.n; Object.assign(this, { ctx, world, kin, spots, b: Object.fromEntries(Object.keys(kin.id).map(k => [k, kin.id[k] * 3])) }); this.rot = new Float32Array(kin.nb * 3); this.shift = new Float32Array(kin.nb * 3); this.scl = new Float32Array(kin.nb * 3).fill(1);
    this.teams = Array.from({ length: Math.ceil(n / 5) }, (_, k) => ({ spot: k % spots.length, calm: 4 + r() * 8, scared: 0 }));
    this.all = Array.from({ length: n }, (_, i) => { const team = this.teams[i / 5 | 0], q = this.place(team.spot); return { i, team, p: q, v: new THREE.Vector3(), to: q.clone(), st: 'sit', yaw: r() * TAU, tm: r() * 2, w: 0, bank: 0, pitch: 0, hop: 0, seed: r() * 9, wait: 0, flown: 0, size: 1.12 + r() * .25, peck: 0, turn: 0 }; });
  }
  place(k) { const s = this.spots[k], r = this.r; if (s.perch) for (let j = 0; ; j++) { const [a, b] = s.perch, t = .06 + r() * .88, q = new THREE.Vector3(lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t) + .02); if (j > 7 || !this.world.push(q.clone(), .08)) return q; } /* 避开烟囱 */ for (let j = 0; j < 9; j++) { const a = r() * TAU, d = s.r * sqrt(r()), x = s.x + cos(a) * d, y = s.y + sin(a) * d; if (!this.world.wet(x, y) || j === 8) return new THREE.Vector3(x, y, this.world.ground(x, y)); } }
  update(dt, t) {
    const { ctx, r, kin, b, rot: R, scl: S, shift: M } = this, H = ctx.hero.pos, d3 = this.d3 ||= new THREE.Vector3();
    for (const T of this.teams) { T.scared -= dt; if ((T.calm -= dt) < 0) { T.calm = 30 + r() * 45; T.go = 1; } }
    for (const o of this.all) {
      const d = hypot(o.p.x - H.x, o.p.y - H.y, (o.p.z - H.z) * .7), T = o.team; o.tm -= dt;
      if (o.st === 'sit') {
        if (d < 6 && T.scared <= 0) T.go = 1; if (T.go === 1) { T.go = 0; T.scared = 5; let k = T.spot; for (let j = 0; j < 12; j++) { const c = r() * this.spots.length | 0, s = this.spots[c], x = s.perch ? s.perch[0][0] : s.x, y = s.perch ? s.perch[0][1] : s.y; if (c !== T.spot && hypot(x - H.x, y - H.y) > 11) { k = c; break; } } T.spot = k; const a = atan2(o.p.y - H.y, o.p.x - H.x); T.cx = o.p.x + cos(a) * 7; T.cy = o.p.y + sin(a) * 7; T.cz = o.p.z + 5 + r() * 3; T.spin = r() < .5 ? 1 : -1; for (const m of this.all) if (m.team === T) { m.st = 'wait'; m.wait = r() * .45 + hypot(m.p.x - o.p.x, m.p.y - o.p.y) * .05; } ctx.fx?.emit('sound', { id: 'flutter', pos: o.p.clone(), gain: clamp(1.2 - d * .04, .2, 1) }); }
        // 地上：蹦两步、啄一口、歪头
        if (o.tm < 0) { o.tm = .5 + r() * 2.2; const c = r(); if (c < .45 && !this.spots[T.spot].perch) { o.hop = 1; o.yaw += (r() - .5) * 1.6; } else if (c < .8) o.peck = .5; else o.turn = (r() - .5) * 1.8; }
        if (o.hop > 0) { o.hop -= dt / .16; const x = o.p.x + sin(o.yaw) * dt * .8, y = o.p.y - cos(o.yaw) * dt * .8; o.p.set(x, y, this.world.ground(x, y)); } o.peck = max(0, o.peck - dt); o.w = damp(o.w, 0, 14, dt); o.bank = o.pitch = 0;
      } else if (o.st === 'wait') { if ((o.wait -= dt) < 0) { o.st = 'fly'; o.flown = 0; o.v.set(sin(o.yaw) * 1.5, -cos(o.yaw) * 1.5, 4.2); o.to = this.place(T.spot); } }
      else {
        o.flown += dt; o.w = damp(o.w, 1, 16, dt); const loop = 3.2 + o.seed * .25, land = o.flown > loop; // 先绕圈，再滑向新落点
        if (!land) { const a = o.flown * 1.5 * T.spin + o.seed * .22; d3.set(T.cx + cos(a) * (6.5 + sin(o.seed * 7) * 1.2) - o.p.x, T.cy + sin(a) * (6.5 + cos(o.seed * 5) * 1.2) - o.p.y, T.cz + sin(o.flown * 2.3 + o.seed) * .7 - o.p.z).multiplyScalar(1.5); d3.clampLength(0, 9.5); }
        else { d3.copy(o.to).sub(o.p); const e = d3.length(); if (e < .16) { o.st = 'sit'; o.p.copy(o.to); o.tm = .6 + r(); o.v.set(0, 0, 0); } else { const flat = hypot(d3.x, d3.y); d3.z += min(flat * .22, 3.5); d3.setLength(clamp(e * 1.6, 1.3, 9.5)); } }
        if (o.st === 'fly') { const px = o.v.x, py = o.v.y; o.v.lerp(d3, 1 - exp(-3.4 * dt)); o.p.addScaledVector(o.v, dt); const g = this.world.ground(o.p.x, o.p.y) + (land ? 0 : .6); if (o.p.z < g) o.p.z = g; const s = hypot(o.v.x, o.v.y); if (s > .4) { const y = yawTo(o.v.x, o.v.y); o.bank = damp(o.bank, clamp(wrap(y - o.yaw) / max(dt, .001) * -.10, -.9, .9), 6, dt); o.yaw += wrap(y - o.yaw) * (1 - exp(-9 * dt)); } o.pitch = damp(o.pitch, clamp(-atan2(o.v.z, max(s, 1)) * .7, -.9, .6), 7, dt); }
      }
      if (this.quiet && (kin.tick + o.i) % 4) continue;
      // 收翅：往后掠、贴住身侧；飞行：扑几下、滑一下
      const w = o.w, glide = sm(.35, .75, sin(t * 2.1 + o.seed * 3)) * (o.v.z < .8 ? 1 : 0), beat = sin(t * 62 + o.seed) * (1 - glide * .92), up = beat * .95 + .10 + glide * .12, fold = 1 - w;
      R[b.wingL] = R[b.wingR] = -1.10 * fold; R[b.wingL + 1] = lerp(.10, -up, w); R[b.wingR + 1] = -R[b.wingL + 1]; R[b.wingL + 2] = 1.40 * fold; R[b.wingR + 2] = -1.40 * fold; R[b.tipL + 1] = -cos(t * 62 + o.seed) * .55 * w * (1 - glide); R[b.tipR + 1] = -R[b.tipL + 1]; R[b.tipL + 2] = .10 * fold; R[b.tipR + 2] = -.10 * fold;
      const k = lerp(.62, 1, w); for (const q of ['wingL', 'wingR', 'tipL', 'tipR']) { S[b[q]] = k; S[b[q] + 1] = lerp(.8, 1, w); } M[b.tipL] = -.048 * (1 - k); M[b.tipR] = .048 * (1 - k); S[b.legs] = S[b.legs + 1] = S[b.legs + 2] = w > .5 ? .01 : 1;
      const nod = o.peck > 0 ? sin(o.peck / .5 * PI) : 0; R[b.body] = nod * .75 - .18 * fold; R[b.head] = nod * .4 + .10 * fold; o.look = damp(o.look || 0, o.turn, 24, dt); R[b.head + 2] = o.look * fold; R[b.tail] = nod * -.3 + .1 * w;
      kin.pose(o.i, o.p.x, o.p.y, o.p.z + (o.hop > 0 ? sin(o.hop * PI) * .035 : 0), o.yaw, o.pitch, o.bank, o.size, R, M, S, null);
    }
  }
}

// ---------------------------------------------------------------- 蝴蝶：整群在显卡里飞，处理器不花时间
function butterflies(pack, homes, ctx, group) {
  const src = pack.objects.BUTTERFLY.parts[0], g = new THREE.InstancedBufferGeometry(), n = homes.length, r = seeded(101), A = new Float32Array(n * 4), C = new Float32Array(n * 3), hero = { value: ctx.hero.pos };
  const DYE = [[1, .98, .90], [1, .80, .30], [.52, .72, .98], [1, .62, .70], [.98, .55, .28], [.86, .90, .58]]; for (const [k, a] of Object.entries(src.geometry.attributes)) g.setAttribute(k, a); g.setIndex(src.geometry.index);
  homes.forEach((h, i) => { A.set([h[0], h[1], h[2], r()], i * 4); C.set(DYE[r() * DYE.length | 0], i * 3); }); g.setAttribute('aHome', new THREE.InstancedBufferAttribute(A, 4)); g.setAttribute('aDye', new THREE.InstancedBufferAttribute(C, 3)); g.instanceCount = n;
  const vert = `
    float bs = aHome.w * 97.0, bt = wbTime * (.8 + aHome.w * .4) + bs; vec3 p0 = bPath(bt, bs), p1 = bPath(bt + .12, bs), bd = p1 - p0; vec2 bf = normalize(bd.xy + vec2(1e-4, 0.0));
    vec2 away = aHome.xy + p0.xy - bHero.xy; float al = length(away), sc = smoothstep(2.6, .3, al) * step(abs(aHome.z - bHero.z), 3.0); p0.xy += away / max(al, .05) * sc * 1.1; p0.z += sc * .8; // 有人经过就让开
    float rest = smoothstep(.55, .8, sin(bt * .37 + bs)), beat = mix(abs(sin(bt * 15.0)) * 1.25 - .12, .55 + .5 * sin(bt * 2.0), rest); p0.z = mix(p0.z, .34, rest * .85);
    float bx = position.x, sd = sign(bx), cw = cos(beat), sw = sin(beat), bk = 1.75; vec3 q = vec3(sd * abs(bx) * cw, position.y, position.z + abs(bx) * sw) * bk; vec3 bn = normalize(vec3(-sd * sw, 0.0, cw));
    float tl = mix(-.35, .15, rest); q = vec3(q.x, q.y * cos(tl) - q.z * sin(tl), q.y * sin(tl) + q.z * cos(tl)); mat2 bm = mat2(-bf.y, bf.x, -bf.x, -bf.y); transformed = vec3(bm * q.xy, q.z) + aHome.xyz + p0; vNormal = normalize(normalMatrix * vec3(bm * bn.xy, bn.z));
  `;
  const m = paintMaterial({ name: '蝴蝶', ...pack.doc.materials[src.mat], side: 'double', sway: false, vert, body: 'wear = 0.0; N = normalize(mix(N, vec3(0.0, 0.0, 1.0), .5));', tail: 'c = mix(c, base * wbLight, .35 * (1.0 - wbNight));' }), own = m.onBeforeCompile, key = m.customProgramCacheKey(); m.customProgramCacheKey = () => key + '|fly';
  m.onBeforeCompile = (s, gl) => { own.call(m, s, gl); s.uniforms.bHero = hero; s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
    attribute vec4 aHome; attribute vec3 aDye; uniform vec3 bHero;
    vec3 bPath(float t, float s) { return vec3(sin(t * .53 + s) * 1.5 + sin(t * 1.31 + s * 2.1) * .55, cos(t * .47 + s * 1.7) * 1.4 + sin(t * 1.13 + s) * .5, .75 + sin(t * .71 + s * 3.0) * .35 + sin(t * 3.7) * .10); }`).replace('wbUV = uv;', 'wbUV = uv; if (aAux.y < .25) wbTint *= aDye;'); };
  const mesh = new THREE.Mesh(g, m); mesh.name = '蝴蝶×' + n; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; group.add(mesh); return mesh;
}

// ---------------------------------------------------------------- 小爱心：摸摸之后冒出来，慢慢升起、摇一摇、淡掉（缩小，不用透明）
export function makeHearts(group, n = 14) {
  const s = new THREE.Shape(); s.moveTo(0, -.9); s.bezierCurveTo(-1.35, .1, -.95, 1.05, -.42, .92); s.bezierCurveTo(-.18, .86, -.04, .66, 0, .46); s.bezierCurveTo(.04, .66, .18, .86, .42, .92); s.bezierCurveTo(.95, 1.05, 1.35, .1, 0, -.9);
  const face = new THREE.ShapeGeometry(s, 10), P = [], C = [], add = (k, z, c) => { const p = face.attributes.position, ix = face.index; for (let i = 0; i < ix.count; i++) { const j = ix.getX(i); P.push(p.getX(j) * k, p.getY(j) * k, z); C.push(...c); } }; add(1.16, 0, [.33, .10, .10]); add(1, .02, [.86, .20, .24]); add(.30, .04, [1, .62, .60]);
  for (let i = P.length - face.index.count * 3; i < P.length; i += 3) { P[i] -= .40; P[i + 1] += .46; } // 高光小瓣挪到左上
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new THREE.Float32BufferAttribute(C, 3)); const at = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); at.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aAt', at); g.instanceCount = n;
  const m = new THREE.ShaderMaterial({ name: '爱心', side: THREE.DoubleSide, uniforms: bindLight({}), vertexShader: `attribute vec3 aC; attribute vec4 aAt; varying vec3 vC, vP; void main() { vC = aC; vP = aAt.xyz; float a = sin(aAt.w * 9.0) * .22, c = cos(a), s = sin(a); vec3 q = position * aAt.w; vec4 v = viewMatrix * vec4(aAt.xyz, 1.0); v.xyz += vec3(q.x * c - q.y * s, q.x * s + q.y * c, position.z * .12 * aAt.w); gl_Position = projectionMatrix * v; }`,
    fragmentShader: lightGLSL + `varying vec3 vC, vP; void main() { gl_FragColor = vec4(wbHaze(vC * mix(vec3(1.0), wbLight * 1.6, wbNight), vP, cameraPosition), 1.0);\n#include <colorspace_fragment>\n}` });
  const mesh = new THREE.Mesh(g, m); mesh.name = '爱心'; mesh.frustumCulled = false; mesh.visible = false; group.add(mesh); const live = Array.from({ length: n }, () => ({ t: 9, d: 1 })); let k = 0;
  return { mesh, burst(x, y, z, count = 3, size = .06) { for (let i = 0; i < count; i++) { const o = live[k++ % n]; Object.assign(o, { t: -i * .28, d: 1.7, x: x + sin(k * 2.4) * .14, y: y + cos(k * 2.4) * .14, z, s: size * (1 - i * .16), w: k }); } },
    update(dt) { let on = 0; const a = at.array; live.forEach((o, i) => { o.t += dt; const q = o.t / o.d; if (q <= 0 || q >= 1) { a[i * 4 + 3] = 0; return; } on++; a[i * 4] = o.x + sin(o.t * 3 + o.w) * .05; a[i * 4 + 1] = o.y; a[i * 4 + 2] = o.z + q * .62; a[i * 4 + 3] = o.s * sm(0, .16, q) * (1 - sm(.74, 1, q)); }); if (mesh.visible = on > 0) at.needsUpdate = true; } };
}

// ---------------------------------------------------------------- 牧羊人
const TALK = ['风从河湾那边来，今天的草闻着是甜的。', '小羊听得懂口哨。吹一声，等一等，它们就来了。', '慢慢走。你不急，羊就不躲你。', '那排樱花还没我腰高的时候，我就在这儿放羊了。', '飞累了就下来坐坐。天空不会走，草坡也不会走。', '它叫豆苗。它觉得这整面山坡都归它管。', '夜里把灯点上，山谷就像一碗盛着星星的水。', '云往东走，明天是个晴天。……多半是。'];
const FIVE = [-.82, .50, -1.33, .27, .67, -.34, -.55, -1.69]; // 举手等击掌：上臂前抬、外张，小臂前抬、外张、扭转，手掌三个方向。掌心朝前、手指朝上，高度正好是主角够得着的地方
class Shepherd {
  constructor(ctx, world, spot, flock, kin) {
    Object.assign(this, { ctx, kin, flock, x: spot[0], y: spot[1], z: world.ground(spot[0], spot[1]), r: seeded(61), clock: 0, line: 0, wave: 0, waveT: 0, lookY: 0, lookP: 0, smile: 0, blinkAt: 2, blink: 0, eye: 1, pickAt: 0, gx: flock.spot.x, gy: flock.spot.y, acc: 0, bell: 0 }); this.yaw = this.face = yawTo(flock.spot.x - this.x, flock.spot.y - this.y); this.b = Object.fromEntries(Object.keys(kin.id).map(k => [k, kin.id[k] * 3]));
    this.rot = new Float32Array(kin.nb * 3); this.shift = new Float32Array(kin.nb * 3); this.scl = new Float32Array(kin.nb * 3).fill(1); this.rad = .45;
  }
  // 击掌：掌心现在在哪、朝哪。手还没举稳时返回 null
  palm() { if (!(this.five > .9)) return null; const k = this.kin, P = this.palmAt ||= { p: new THREE.Vector3(), n: new THREE.Vector3(), f: new THREE.Vector3(), curl: .05, near: .27 }, b = k.id.handL, o = b * 3, x = k.bind[o], y = k.bind[o + 1], z = k.bind[o + 2]; k.spot(0, b, [x, y, z], P.f); k.spot(0, b, [x, y - .015, z - .043], P.p); k.spot(0, b, [x - .1, y - .015, z - .043], P.n); P.f.subVectors(P.p, P.f).normalize(); P.n.sub(P.p).normalize(); P.p.addScaledVector(P.n, .022); return P; }
  greet() { this.waveT = 4.2; this.offer = 1; this.bell = 1; this.ctx.say?.(TALK[this.line++ % TALK.length]); this.ctx.fx?.emit('sound', { id: 'chime', pos: new THREE.Vector3(this.x, this.y, this.z + 1.5), gain: .4 }); }
  update(dt, t) {
    const { rot: R, b, r, ctx } = this, H = ctx.hero.pos, dx = H.x - this.x, dy = H.y - this.y, d = hypot(dx, dy); this.clock += dt; const near = d < 6.5, T = this.clock;
    if (T > this.pickAt) { this.pickAt = T + 4 + r() * 6; const o = this.flock.all[r() * this.flock.all.length | 0]; this.gx = o.x; this.gy = o.y; this.gz = r() < .15 ? 9 : 0; } // 平时轮流看着不同的羊，偶尔望望天
    const gx = near ? H.x : this.gx, gy = near ? H.y : this.gy, gz = near ? H.z + 1.25 : this.world_(gx, gy) + .5 + (this.gz || 0), want = yawTo(gx - this.x, gy - this.y); let rel = wrap(want - this.yaw);
    if (abs(rel) > (this.waveT > 0 ? .5 : 1.05)) this.face = want - Math.sign(rel) * .3; this.yaw += clamp(wrap(this.face - this.yaw), -dt * .8, dt * .8); rel = wrap(want - this.yaw);
    this.lookY = damp(this.lookY, clamp(rel, -1.25, 1.25), 3, dt); this.lookP = damp(this.lookP, clamp(-atan2(gz - this.z - 1.56, max(hypot(gx - this.x, gy - this.y), .6)), -.5, .45), 3, dt);
    this.waveT = max(0, this.waveT - dt); this.wave = damp(this.wave, this.waveT > .35 ? 1 : 0, 6, dt); this.smile = damp(this.smile, this.waveT > 0 || (near && d < 3) ? 1 : 0, 4, dt); if (T > this.blinkAt) { this.blinkAt = T + 2 + r() * 4; this.blink = .15; } this.blink = max(0, this.blink - dt); this.eye = damp(this.eye, this.blink > 0 ? .08 : 1 - .72 * this.smile, 22, dt);
    const S = this.scl, w = this.wave, br = sin(T * 1.5), sway = sin(T * .42) * .012; R[b.hips + 1] = sway; R[b.chest] = .035 + br * .010; R[b.chest + 2] = this.lookY * .10; R[b.chest + 1] = -sway * .8; S[b.chest] = 1 + br * .005; S[b.chest + 1] = 1 + br * .010;
    R[b.neck] = .03 + this.lookP * .3; R[b.neck + 2] = this.lookY * .32; R[b.head] = this.lookP * .6 + sin(T * 3) * .05 * w; R[b.head + 2] = this.lookY * .55; R[b.head + 1] = -.05 * w + sin(T * .5) * .02; R[b.beard] = br * .03; S[b.eye + 2] = this.eye; S[b.glint] = S[b.glint + 1] = S[b.glint + 2] = this.eye > .5 ? 1 : 0; this.shift[b.brow + 2] = .005 * this.smile;
    // 抬左手打招呼：上臂往前抬，小臂立起来左右摆
    if (this.offer > 0) this.offer -= dt / 2; const five = this.five = damp(this.five || 0, this.offer > 0 ? 1 : 0, 9, dt), wag = sin(T * 7.5) * w * (1 - five), mix = (a, i) => lerp(a, FIVE[i], five); R[b.armL] = mix(-.92 * w, 0) + br * .01; R[b.armL + 1] = mix(-.62 * w, 1); R[b.foreL] = mix(-.10 - 1.62 * w, 2); R[b.foreL + 1] = mix(-.12 * w + wag * .30, 3); R[b.foreL + 2] = mix(0, 4); R[b.handL] = mix(.15 - .25 * w, 5); R[b.handL + 1] = mix(wag * .22, 6); R[b.handL + 2] = mix(1.45 * w, 7); // five：手举在身前，等她来击掌
    // 斗篷下摆被风掀动；铜铃晃
    const W = ctx.wind, wx = W ? W.dir.value.x : .8, wy = W ? W.dir.value.y : .6, pw = (W ? W.power.value : 1) * (.45 + .55 * sin(t * .9 - (this.x * wx + this.y * wy) * .045)), c = cos(this.yaw), s = sin(this.yaw), side = wx * c + wy * s, fore = -wx * s + wy * c, fl = sin(t * 3.1) * .5 + sin(t * 5.3 + 1) * .3; // side/fore：风吹向身体右手系的左、后分量
    for (const [k, a] of [['cloakB', 1], ['cloakL', .8], ['cloakR', .8]]) { R[b[k]] = (max(0, fore) * .16 + fl * .020) * pw * a; R[b[k] + 1] = -side * .09 * pw * a; } R[b.hemB] = (max(0, fore) * .30 + fl * .06) * pw; R[b.hemB + 1] = -side * .16 * pw; R[b.hemL] = (fore * .14 + fl * .05) * pw; R[b.hemL + 1] = -max(0, side) * .32 * pw; R[b.hemR] = (fore * .14 - fl * .05) * pw; R[b.hemR + 1] = -min(0, side) * .32 * pw; R[b.skirt] = fl * .012 * pw; R[b.skirt + 1] = -side * .025 * pw;
    this.bell = damp(this.bell, 0, 1.1, dt); R[b.bell + 1] = sin(T * 6.2) * (.05 * pw + .55 * this.bell); R[b.bell] = sin(T * 5.1 + 1) * (.04 * pw + .25 * this.bell);
    this.kin.pose(0, this.x, this.y, this.z, this.yaw, 0, 0, 1, R, this.shift, S, null);
  }
  world_(x, y) { return this.ctx.terrain.height(x, y); }
}
// ---------------------------------------------------------------- 组装
// 摸哪儿：静止模型里的线段（起点、终点）和往外打的方向，最后一个数是偏好
const both = (a, b, d) => ({ L: [a, b, d], R: [a, b, [-d[0], d[1], d[2]]] });
const PATS = {
  SHEEP: { crown: [[0, -.40, .80], [0, -.53, .80], [0, -.1, 1], .25], rump: [[0, .26, .57], [0, .42, .55], [0, .45, 1]], ...both([0, -.08, .56], [0, .22, .56], [.75, 0, .8]) }, LAMB: { crown: [[0, -.17, .54], [0, -.235, .54], [0, -.1, 1], .2], rump: [[0, .10, .37], [0, .17, .36], [0, .45, 1]], ...both([0, -.02, .36], [0, .12, .36], [.5, 0, 1]) },
  dog: { crown: [[0, -.335, .64], [0, -.42, .64], [0, -.1, 1], .25], ...both([0, -.10, .44], [0, .12, .44], [.6, 0, 1]) }, cat: { crown: [[0, -.185, .28], [0, -.235, .28], [0, -.1, 1], .1], spine: [[0, -.06, .20], [0, .12, .20], [0, 0, 1], .1] },
};
// 谁住在哪：按资产包里的门口标记定位，(dx, dy) 是门口坐标系里的偏移（-Y 朝外）
const HOMES = { cat: { pack: 'cottage', mark: 'door', at: [[-2.1, -.78, -.55], [-2.5, -2.7, .5]] }, hens: { pack: 'barn', mark: 'door', at: [[.6, -3.4, 0]], r: 3.8 } };
const herdOf = async (name, n, group, opt = {}) => {
  const pack = await loadPack('sheep'), k = new Kin(pack, 'RIG_' + name, n, { lods: [{ name: name + '_L0', far: 4.4 }, { name: name + '_L1', far: 10 }, { name: name + '_L2', far: 34 }, { name: name + '_L3', far: 1e9 }], cast: name + '_S', cap: 4, group, ...opt });
  k.addLeg('faL', 'fbL', 'fcL', -1); k.addLeg('faR', 'fbR', 'fcR', -1); k.addLeg('haL', 'hbL', 'hcL', 1); k.addLeg('haR', 'hbR', 'hcR', 1); return k.petting(PATS[name]);
};
const kinOf = async (kind, n, group, opt = {}) => {
  const up = kind.toUpperCase(), pack = await loadPack(kind === 'shepherd' ? kind : 'critters'), far = { dog: 9, cat: 6, hen: 6, shepherd: 11, bird: 5 }[kind], lods = [{ name: up + '_L0', far }, { name: up + '_L1', far: 1e9 }];
  const k = new Kin(pack, 'RIG_' + up, n, { lods, group, woolBack: .02, line: kind === 'bird' ? .8 : 1.15, ...opt });
  if (kind === 'dog' || kind === 'cat') { k.addLeg('faL', 'fbL', 'fcL', 1); k.addLeg('faR', 'fbR', 'fcR', 1); k.addLeg('haL', 'hbL', 'hcL', 1); k.addLeg('haR', 'hbR', 'hcR', 1); } if (kind === 'hen') { k.addLeg('laL', 'lbL', 'lcL', 1); k.addLeg('laR', 'lbR', 'lcR', 1); } return PATS[kind] ? k.petting(PATS[kind]) : k;
};
async function homeSpots(site, h) {
  const b = site?.buildings?.find(q => q.pack === h.pack); if (!b) return null; let m = null; try { m = (await loadPack(h.pack)).marks.find(k => k.kind === h.mark); } catch { /* 房子没有就按墙边估一个位置 */ }
  const o = m ? m.p : [0, -b.d / 2, 0], c = cos(b.yaw), n = sin(b.yaw); return h.at.map(([dx, dy, turn]) => { const x = o[0] + dx, y = o[1] + dy; return [b.x + c * x - n * y, b.y + n * x + c * y, b.yaw + turn]; });
}
// 屋脊：从房子的可站面里找最高的那条棱，小鸟会停上去
async function ridge(b) { try { const w = (await loadPack(b.pack)).walks, top = []; let z = -1e9; for (const k of w) for (let i = 2; i < k.tri.length; i += 3) z = max(z, k.tri[i]); if (z < 2.6) return null; for (const k of w) for (let i = 0; i < k.tri.length; i += 3) if (k.tri[i + 2] > z - .06) top.push([k.tri[i], k.tri[i + 1], k.tri[i + 2]]); let best = null, far = .8; for (const p of top) for (const q of top) { const d = hypot(p[0] - q[0], p[1] - q[1]); if (d > far) { far = d; best = [p, q]; } } if (!best) return null; const c = cos(b.yaw), n = sin(b.yaw); return { x: b.x, y: b.y, perch: best.map(p => [b.x + c * p[0] - n * p[1], b.y + n * p[0] + c * p[1], b.z + p[2]]) }; } catch { return null; } }

export async function createAnimals(ctx) {
  const { site, scene, terrain, hero, fx } = ctx, S = site.flock, group = new THREE.Group(); group.name = '动物'; scene.add(group); const world = makeWorld(ctx, site), r = seeded(17);
  const lambN = 6, sheepN = max(1, (S.n || 34) - lambN), [A, B, dogKin, catKin, henKin, birdKin, manKin, crit] = await Promise.all([herdOf('SHEEP', sheepN, group, { tints: dye(sheepN, 3) }), herdOf('LAMB', lambN, group, { tints: dye(lambN, 4, true) }), kinOf('dog', 1, group), kinOf('cat', 1, group), kinOf('hen', 4, group, { tints: HENS.map(c => [, c]) }), kinOf('bird', 15, group, { tints: Array.from({ length: 15 }, () => [, [[1, 1, 1], [.96, .90, .86], [1.05, .98, .90]][r() * 3 | 0]]) }), kinOf('shepherd', 1, group), loadPack('critters')]);
  const flock = new Flock(ctx, world, S, A, B), man = new Shepherd(ctx, world, S.shepherd || [S.x - 8, S.y + 2], flock, manKin), dog = new Dog(ctx, world, flock, S.dog || [S.x, S.y - S.ry - 2], dogKin), hearts = makeHearts(group);
  flock.others.push({ pos: hero.pos, rad: .40 }, man, dog.p); const [cats, coop] = await Promise.all([homeSpots(site, HOMES.cat), homeSpots(site, HOMES.hens)]);
  const cat = cats && new Cat(ctx, world, cats, catKin), hens = coop ? Array.from({ length: 4 }, (_, i) => new Hen(henKin, i, { x: coop[0][0] + cos(i * 1.9) * 1.3, y: coop[0][1] + sin(i * 1.9) * 1.0, yaw: i * 1.7, scale: .98 + (i % 3) * .06, ground: world.floorNear, rnd: seeded(500 + i), accel: 9, home: { x: coop[0][0], y: coop[0][1], r: HOMES.hens.r } })) : []; if (!cat) catKin.shown.fill(0); if (!hens.length) henKin.shown.fill(0);
  // 小鸟落脚的草地：羊群边、路边、樱花树下；再加几条屋脊
  const spots = [{ x: S.x + S.rx * .5, y: S.y - S.ry - 5, r: 2.2 }, { x: S.x - S.rx - 3, y: S.y + 4, r: 2 }]; for (const p of (site.paths || []).slice(0, 4)) { const q = p.p[p.p.length >> 1]; spots.push({ x: q[0] + 3, y: q[1] + 2.5, r: 2 }); } for (const c of (site.cherries || []).filter((_, i) => i % 6 === 0)) spots.push({ x: c.x + 2.4, y: c.y - 2, r: 1.8 });
  const birds = new Birds(ctx, world, birdKin, spots.filter(q => !world.wet(q.x, q.y))); Promise.all((site.buildings || []).slice(0, 5).map(ridge)).then(l => { for (const q of l) if (q) birds.spots.push(q); });
  // 蝴蝶：樱花树下、羊群边、房前花丛
  const homes = [], drop = (x, y, w) => { for (let k = 0; k < 5; k++) { const a = r() * TAU, d = sqrt(r()) * w, u = x + cos(a) * d, v = y + sin(a) * d; if (!world.wet(u, v)) { homes.push([u, v, terrain.height(u, v)]); return; } } };
  for (const c of site.cherries || []) if (r() < .72) drop(c.x, c.y, 3.6); for (let i = 0; i < 14; i++) drop(S.x, S.y, max(S.rx, S.ry) + 3); for (const b of site.buildings || []) for (let i = 0; i < 2; i++) drop(b.x + sin(b.yaw) * b.d, b.y - cos(b.yaw) * b.d, 3.4); butterflies(crit, homes, ctx, group); const flutter = group.children.at(-1); // 雪天没有蝴蝶

  // —— 互动 ——
  const V = (x, y, z) => new THREE.Vector3(x, y, z), at = V(0, 0, 0), dogAt = V(0, 0, 0), catAt = V(0, 0, 0), manAt = V(man.x, man.y, man.z + 1.3), grounded = () => hero.state === undefined || hero.state === 'ground' || hero.state === 'idle', near = (p, d) => hypot(hero.pos.x - p.x, hero.pos.y - p.y) < d;
  ctx.fx?.on('touch', e => { if (e.action.name === 'five' && man.offer > 0 && e.action.at === manAt) { man.offer = .16; fx.emit('sound', { id: 'clap', pos: e.pos.clone(), gain: .8 }); } });
  const love = (b, h, n = 3, size = .062) => { hearts.burst(b.x + sin(b.yaw) * h * .4, b.y - cos(b.yaw) * h * .4, b.z + h, n, size); fx?.emit('sound', { id: 'heart', pos: V(b.x, b.y, b.z + h), gain: .8 }); fx?.emit('petals', { pos: V(b.x, b.y, b.z + h), n: 5, v: null }); };
  flock.love = s => love(s, (s.lamb ? .72 : 1.12) * s.scale); dog.love = p => love(p, .8, 3, .055); if (cat) cat.love = p => love(p, .5, 2, .045);
  const pick = () => { const s = flock.pet; return s && at.set(s.x + sin(s.yaw) * .35 * s.scale, s.y - cos(s.yaw) * .35 * s.scale, s.z + (s.lamb ? .5 : .8)); };
  ctx.interact?.add({ label: () => flock.pet?.lamb ? '摸摸小羊羔' : '摸摸小羊', pos: pick, radius: 1.9, when: grounded, action: h => { const s = flock.pet; if (!s) return; h?.act?.('touch', 3.6, pick(), s.kin.stroke(s.i, hero.pos, { sink: s.lamb ? .015 : .03 })); s.was = s.st === 'lie' ? 'lie' : 'graze'; s.st = 'pet'; s.tm = 4.4; s.loved = 0; } });
  ctx.interact?.add({ label: '摸摸狗', pos: () => dog.p.st !== 'herd' && dog.p.st !== 'greet' ? dogAt.set(dog.p.x, dog.p.y, dog.p.z + .6) : null, radius: 1.6, when: grounded, action: h => { h?.act?.('touch', 3.8, dogAt, dogKin.stroke(0, hero.pos)); dog.petted(hero.pos); } });
  if (cat) ctx.interact?.add({ label: '摸摸猫', pos: () => cat.p.st === 'pet' ? null : catAt.set(cat.p.x, cat.p.y, cat.p.z + .25), radius: 1.5, when: grounded, action: h => { h?.act?.('touch', 3.8, catAt, catKin.stroke(0, hero.pos, { sink: .008 })); cat.petted(); } });
  ctx.interact?.add({ label: '打招呼', pos: manAt, radius: 2.8, when: () => grounded() && !(man.waveT > 0), action: h => { h?.act?.('five', 2.4, manAt, () => man.palm()); man.greet(); } });

  // —— 每帧 ——
  const kins = [A, B, dogKin, catKin, henKin, birdKin, manKin], view = new THREE.Frustum(), M = new THREE.Matrix4(), eye = ctx.camera.position, lagged = (o, kin, dt, near, run) => { o.acc = (o.acc || 0) + dt; const d = kin.near[0], n = !kin.seen ? 6 : d < near ? 1 : d < near * 2.5 ? 2 : 4; if (kin.tick % n === 0) { run(min(o.acc, .12)); o.acc = 0; } }; let cost = 0;
  const update = (dt, t) => {
    const t0 = performance.now(); dt = min(dt, .1); ctx.camera.updateMatrixWorld(); view.setFromProjectionMatrix(M.multiplyMatrices(ctx.camera.projectionMatrix, ctx.camera.matrixWorldInverse), ctx.camera.coordinateSystem, ctx.camera.reversedDepth);
    for (const k of kins) { k.tick = (k.tick | 0) + 1; k.seen = k.sphere.radius < 0 || k.tick < 4 || view.intersectsSphere(k.sphere); }
    flock.update(dt, t, eye, A.seen || B.seen); lagged(man, manKin, dt, 18, h => man.update(h, t)); lagged(dog, dogKin, dt, 26, h => dog.update(h)); if (cat) lagged(cat, catKin, dt, 14, h => cat.update(h)); if (hens.length) lagged(henKin, henKin, dt, 16, h => { for (const q of hens) q.update(h, world, hero, fx, hens); });
    if (ctx.tracks) { const pad = (o, q, kind, stride, wide) => { if (o.trkX !== undefined) { const m = hypot(q.x - o.trkX, q.y - o.trkY); if (m > 0 && m < 1) ctx.tracks.walk(o, q.x, q.y, q.yaw, m, kind, stride, wide); } o.trkX = q.x; o.trkY = q.y; }; for (const s of flock.all) pad(s, s, 'hoof', .21, .09); pad(dog, dog.p, 'paw', .20, .07); if (cat) pad(cat, cat.p, 'paw', .15, .035); for (const h of hens) pad(h, h, 'bird', .10, .03); pad(man, man, 'shoe', .62, .08); } // 羊蹄、狗爪、鸡爪的印子
    flutter.visible = !(ctx.weather?.lie > .15 || ctx.weather?.rain > .08 || ctx.weather?.gale > .8); // 雨里、大风里也没有
    birds.quiet = birdKin.near[0] > 60; birds.update(dt, t); hearts.update(dt); for (const k of kins) if (k.seen || !(k.tick % 8)) k.sort(eye, view); cost += (performance.now() - t0 - cost) * .05; api.ms = cost;
  };
  // 主角别从羊身上穿过去：需要时由 body 调用，把 pos 推到动物身体之外
  const push = (pos, rad = .27) => { let hit = false; const one = (b, len, wid) => { const dx = pos.x - b.x, dy = pos.y - b.y; if (abs(dx) > 1.5 || abs(dy) > 1.5 || pos.z > b.z + 1) return; const d = hypot(dx, dy) || .01, R = lerp(wid, len, abs(dx / d * sin(b.yaw) - dy / d * cos(b.yaw))) + rad; if (d < R) { pos.x += dx / d * (R - d); pos.y += dy / d * (R - d); hit = true; } }; for (const s of flock.all) one(s, s.len * .92, s.wid * .92); one(dog.p, .42, .18); one(man, .3, .3); return hit; };
  const api = { group, update, push, count: sheepN + lambN + 1 + 1 + hens.length + birds.all.length + (cat ? 1 : 0) + homes.length, ms: 0, flock, dog, cat, hens, birds, man, hearts, homes, kins };
  ctx.colliders?.addCyl?.({ x: man.x, y: man.y, z0: man.z - .5, z1: man.z + 1.7, r: .32 }); update(0, 0); return api;
}

// ---------------------------------------------------------------- 测试台：?mod=animals&who=…&pose=…&n=…，或 flock=1
export async function bench(ctx) {
  const q = ctx.params, who = q.get('who') || 'sheep', pose = q.get('pose') || 'stand', n = +(q.get('n') || 1), group = new THREE.Group(), slope = +(q.get('slope') || 0); ctx.scene.add(group);
  const ground = (x, y) => slope * (x * .6 - y * .8), lamb = who === 'lamb', gap = lamb ? .9 : 1.75, kin = await herdOf(lamb ? 'LAMB' : 'SHEEP', n, group, q.get('lod') ? { lods: [{ name: (lamb ? 'LAMB_L' : 'SHEEP_L') + q.get('lod'), far: 1e9 }], cap: 99 } : { cap: 99 });
  if (slope) { ctx.scene.getObjectByName('测试台地面').visible = false; const f = ctx.scene.getObjectByName('测试台地面').clone(); f.visible = true; f.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(-slope * .6, slope * .8, 1).normalize()); ctx.scene.add(f); }
  const all = Array.from({ length: n }, (_, i) => { const a = new Sheep(kin, i, { y: (i - (n - 1) / 2) * gap, ground, lamb, rnd: seeded(i + 5), spread: 1 }); a.phase = i / n; a.lie = a.wantLie = pose === 'lie' ? 1 : 0; a.wantGraze = a.graze = pose === 'graze' ? 1 : 0; return a; });
  if (!['sheep', 'lamb'].includes(who) && q.get('rest') !== '1' || q.get('zoo') === '1') { // 整套行为：平地 + 假的场地数据；镜头对准 who
    group.clear(); const fake = { flock: { x: 0, y: 0, rx: 13, ry: 7, n: 34, shepherd: [-9, 3], dog: [-5, -8] }, buildings: [{ pack: 'cottage', x: -16, y: 14, z: 0, yaw: .14, w: 8.4, d: 5.2 }, { pack: 'barn', x: 4, y: 20, z: 0, yaw: .07, w: 6, d: 4.4 }], cherries: [{ x: 12, y: -8, s: 1 }, { x: -14, y: -6, s: 1 }], paths: [] };
    const api = await createAnimals({ ...ctx, site: fake, terrain: { ...ctx.terrain, height: ground } }); window.__ani = api;
    const b = { dog: api.dog.p, cat: api.cat.p, hen: api.hens[0], bird: api.birds.all[0].p, shepherd: api.man, butterfly: { x: api.homes[0][0], y: api.homes[0][1] } }[who], [d, h] = { dog: [2.4, .4], cat: [1.5, .15], hen: [1.4, .2], bird: [.8, .06], shepherd: [3.6, .95], butterfly: [4.4, .9] }[who] || []; if (b && !q.get('eye')) { ctx.orbit.target.set(b.x, b.y, h); ctx.camera.position.set(b.x - d * .55, b.y - d * .8, h + d * .28); ctx.orbit.update(); }
    return api;
  }
  if (q.get('flock') === '1') {
    group.clear(); const world = makeWorld({ ...ctx, terrain: { ...ctx.terrain, height: ground } }, null), A = await herdOf('SHEEP', 28, group, { tints: dye(28, 3) }), B = await herdOf('LAMB', 6, group, { tints: dye(6, 4, true) }), F = new Flock(ctx, world, { x: 0, y: 0, rx: 13, ry: 7 }, A, B); F.others.push(ctx.hero); window.__ani = { F, all: F.all };
    return { update(dt, t) { A.tick = B.tick = (A.tick | 0) + 1; F.update(dt, t, ctx.camera.position, true); A.sort(ctx.camera.position); B.sort(ctx.camera.position); } };
  }
  if (q.get('rest') === '1') {
    group.clear(); const pk = await loadPack(who === 'shepherd' ? who : 'critters'), N = who === 'butterfly' ? 'BUTTERFLY' : who.toUpperCase() + '_L' + (q.get('lod') || 0), k = new Kin(pk, who === 'butterfly' ? 'RIG_FLY' : 'RIG_' + who.toUpperCase(), 1, { lods: [{ name: N, far: 1e9 }], group }), z0 = new Float32Array(k.nb * 3), z1 = new Float32Array(k.nb * 3).fill(1);
    return { update() { k.pose(0, 0, 0, +(q.get('up') || 0), 0, 0, 0, 1, z0, z0, z1, null); k.sort(ctx.camera.position); } };
  }
  const speed = { walk: lamb ? .5 : .7, trot: lamb ? 1.4 : 2, run: lamb ? 3 : 4.4 }[pose] || 0;
  window.__ani = { all, kin, center: () => [all.reduce((s, a) => s + a.x, 0) / n, all.reduce((s, a) => s + a.y, 0) / n] };
  return { update(dt) { kin.tick = (kin.tick | 0) + 1; for (const a of all) { if (pose === 'hop' && !a.hop) a.jump(.34, .5); if (pose === 'pet') { a.shut = 1; a.rub = 1; a.wantY = .6; } if (pose === 'look') a.wantY = 1.2 * (a.i - (n - 1) / 2) / max(1, n / 2); a.chewing = pose === 'graze' || pose === 'lie' ? 1 : 0; a.move(dt, speed, a.yaw); a.show(dt); } kin.sort(ctx.camera.position); } };
}
