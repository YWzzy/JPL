import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { loadPack, build, instance } from './pack.js';
import { tile } from './paint.js';

// 沉船湾：搁浅的「布鲁威斯号」、岸边礁石、船身四周的碎浪。模型是 scripts/m12_wreck.py，船正着建，首尾倾和横倾在这里加。
// 位置、朝向只改 WRECK：head 船头朝向；fore / aft 首尾吃水（船头浅，球鼻露出半个）；list 往右舷歪多少。船底下的沙由 seatWreck 垫起来，所以挪到哪都坐得实。
const TAU = Math.PI * 2, clamp = THREE.MathUtils.clamp, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const WRECK = { x: 1710, y: 245, head: 184 * Math.PI / 180, fore: 4.9, aft: 10, list: 4 * Math.PI / 180, len: 189.8 };
const W = WRECK, YAW = W.head + Math.PI / 2, TRIM = Math.atan((W.aft - W.fore) / 180), DRAFT = (W.fore + W.aft) / 2, C = Math.cos(YAW), N = Math.sin(YAW), STAR = [Math.sin(W.head), -Math.cos(W.head)]; // STAR：右舷正横的方向，朝着岸
const TILT = new THREE.Matrix4().makeTranslation(0, 0, -DRAFT).multiply(new THREE.Matrix4().makeRotationX(-TRIM)).multiply(new THREE.Matrix4().makeRotationY(-W.list)), PLACE = new THREE.Matrix4().makeRotationZ(YAW).setPosition(W.x, W.y, 0).multiply(TILT);
export const wreckLocal = (x, y) => { const dx = x - W.x, dy = y - W.y; return [dx * C + dy * N, -dx * N + dy * C]; }; // → (左舷为正, 船尾为正)

// 船把沙推成一道埂：船底落在沙上，四周慢慢斜下去。建好地形就调一次，海底的画面、潜水、碰撞都认它
export function seatWreck(terrain) {
  const bare = terrain.height, R = 132 * 132, k = Math.tan(TRIM), l = Math.sin(W.list);
  terrain.height = (x, y) => { const h = bare(x, y), dx = x - W.x, dy = y - W.y; if (dx * dx + dy * dy > R) return h; const [u, v] = wreckLocal(x, y), w = 14 * (1 - .75 * sm(52, 92, Math.abs(v))), U = clamp(u, -w, w), V = clamp(v, -84, 82), out = Math.hypot(u - U, v - V); return Math.max(h, -DRAFT - V * k + U * l + .30 - out * .30 + .30 * Math.sin(x * .23 + y * .11) * Math.min(1, out * .2)); };
}
const shoreFrom = terrain => { let d = 30; while (d < 420 && terrain.height(W.x + STAR[0] * d, W.y + STAR[1] * d) < .25) d += .5; return d; };
// 看船的沙滩：正对右舷。地点页、出生地都用它
export function wreckSpot(terrain) {
  const d = shoreFrom(terrain), at = (out, side) => [W.x + STAR[0] * (d + out) + STAR[1] * side, W.y + STAR[1] * (d + out) - STAR[0] * side], [x, y] = at(17, 4), eye = at(30, -5);
  return { id: 'wreck', name: '沉船湾', note: '布鲁威斯号、海鸥', x, y, yaw: Math.atan2(W.y - y, W.x - x), intro: { eye: [...eye, terrain.height(...eye) + 3.6], look: [W.x, W.y, 8], fov: 52 } };
}

// —— 碰撞：照模型竖着一格格量 ——
// 每 25 厘米一格，记下这一格里从下到上有哪几段是实的：封得住的整块（船舱、舱盖、白楼、石头）填满，墙面、板面按它在格子里的位置，栏杆、缆绳、管子（thin）按本来的粗细。
// colliders 的 push / ray / ceil 认 at、lo、hi、box、thin；能站的面另外分成几层（on、h），同一层里相邻两格高差不超过 join，台沿、梯级不会被抹成斜坡
const RC = .25, THIN = .21;
function survey(pieces, join = .12) {
  const T = [], b = [1e9, 1e9, -1e9, -1e9], q = new THREE.Vector3();
  for (const { parts, matrix } of pieces) for (const { geometry: g } of parts) { const p = g.attributes.position, w = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { q.fromBufferAttribute(p, i).applyMatrix4(matrix).toArray(w, i * 3); b[0] = Math.min(b[0], q.x); b[1] = Math.min(b[1], q.y); b[2] = Math.max(b[2], q.x); b[3] = Math.max(b[3], q.y); } T.push([w, g.index.array]); }
  const x0 = b[0] - RC * 2, y0 = b[1] - RC * 2, nx = Math.ceil((b[2] - x0) / RC) + 3, ny = Math.ceil((b[3] - y0) / RC) + 3, N = nx * ny;
  // 每个三角面在每格里的那一小片：[下, 上, 左, 右, 前, 后]，kind：0 板底、1 墙面、2 细件、3 板面；另记它从格子正中穿过的高度，hits 朝上为正
  let cap = 1 << 18, n = 0, S = new Float32Array(cap * 6), kind = new Uint8Array(cap), next = new Int32Array(cap); const head = new Int32Array(N).fill(-1), hits = new Map();
  const put = (o, k, z0, z1, a0, a1, c0, c1) => { if (n === cap) { cap *= 2; const s = new Float32Array(cap * 6), t = new Uint8Array(cap), u = new Int32Array(cap); s.set(S); t.set(kind); u.set(next); S = s; kind = t; next = u; } S.set([z0, z1, a0, a1, c0, c1], n * 6); kind[n] = k; next[n] = head[o]; head[o] = n++; };
  const clip = (P, ax, lim, s) => { const R = []; for (let i = 0; i < P.length; i += 3) { const j = (i + 3) % P.length, da = (P[i + ax] - lim) * s, db = (P[j + ax] - lim) * s; if (da >= 0) R.push(P[i], P[i + 1], P[i + 2]); if (da * db < 0) { const t = da / (da - db); R.push(P[i] + (P[j] - P[i]) * t, P[i + 1] + (P[j + 1] - P[i + 1]) * t, P[i + 2] + (P[j + 2] - P[i + 2]) * t); } } return R; };
  const span = (P, k) => { let a = 1e9, c = -1e9; for (let i = k; i < P.length; i += 3) { a = Math.min(a, P[i]); c = Math.max(c, P[i]); } return [a, c]; };
  for (const [w, ix] of T) for (let t = 0; t < ix.length; t += 3) { // P：以格子为单位，格子 i 管 i ± 0.5
    const P = []; for (let k = 0; k < 3; k++) { const v = ix[t + k] * 3; P.push((w[v] - x0) / RC, (w[v + 1] - y0) / RC, w[v + 2]); }
    const ux = (P[3] - P[0]) * RC, uy = (P[4] - P[1]) * RC, uz = P[5] - P[2], vx = (P[6] - P[0]) * RC, vy = (P[7] - P[1]) * RC, vz = P[8] - P[2], px = uy * vz - uz * vy, py = uz * vx - ux * vz, pz = ux * vy - uy * vx, area = Math.hypot(px, py, pz); if (area < 1e-9) continue;
    const long = Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(ux - vx, uy - vy, uz - vz)), k = area / long < THIN ? 2 : pz > .7 * area ? 3 : pz < -.7 * area ? 0 : 1, [y1, y2] = span(P, 1);
    for (let j = Math.round(y1); j <= Math.round(y2); j++) { const A = y1 > j - .5 && y2 < j + .5 ? P : clip(clip(P, 1, j - .5, 1), 1, j + .5, -1); if (A.length < 6) continue; const [x1, x2] = span(A, 0); for (let i = Math.round(x1); i <= Math.round(x2); i++) { const B = x1 > i - .5 && x2 < i + .5 ? A : clip(clip(A, 0, i - .5, 1), 0, i + .5, -1); if (B.length < 3) continue; const [a0, a1] = span(B, 0), [c0, c1] = span(B, 1), [z0, z1] = span(B, 2); put(j * nx + i, k, z0, z1, (a0 - i) * RC, (a1 - i) * RC, (c0 - j) * RC, (c1 - j) * RC); } }
    if (Math.abs(pz) > 1e-7) { const den = (P[4] - P[7]) * (P[0] - P[6]) + (P[6] - P[3]) * (P[1] - P[7]), [x1, x2] = span(P, 0); for (let j = Math.ceil(y1 - .013); j <= y2 - .013; j++) for (let i = Math.ceil(x1 - .007); i <= x2 - .007; i++) { const X = i + .007, Y = j + .013, u = ((P[4] - P[7]) * (X - P[6]) + (P[6] - P[3]) * (Y - P[7])) / den, v = ((P[7] - P[1]) * (X - P[6]) + (P[0] - P[6]) * (Y - P[7])) / den; if (u < 0 || v < 0 || u + v > 1) continue; const o = j * nx + i, z = u * P[2] + v * P[5] + (1 - u - v) * P[8]; let l = hits.get(o); if (!l) hits.set(o, l = []); l.push([z, pz > 0 ? 1 : -1, Math.abs(pz) < .45 * area ? 4 : k]); } }
  }
  // 竖着数：从一段空隙往上看，先碰到的是没有底的朝上的面（背面），这段就在里头，填满。没封在里头、朝上又不太陡的面就是能站的面；细件的顶不能站，贴在板面上的矮筋、实心的滚筒除外
  const fill = new Map(), tops = []; for (const [o, l] of hits) { l.sort((p, r) => p[0] + p[1] * .006 - r[0] - r[1] * .006); let shut = 0, base = -1e3; const f = []; for (let i = l.length - 1; i > 0; i--) if ((shut = Math.max(0, l[i][1] + shut)) && l[i][0] - l[i - 1][0] > .004) f.unshift([l[i - 1][0], l[i][0]]);
    for (const [z, up, k] of l) { if (up < 0 || f.some(e => z > e[0] - .004 && z < e[1] - .02)) { if (up > 0 && k !== 2 && k !== 4) base = z; continue; } if (k === 4) { if (z - base < .5) tops.push([o, base]); continue; } if (k !== 2) base = z; if (z - base < .5 || f.some(e => Math.abs(e[1] - z) < .01 && z - e[0] > .2)) tops.push([o, z]); }
    for (let i = f.length - 1; i > 0; i--) if (f[i][0] - f[i - 1][1] < .02) { f[i - 1][1] = f[i][1]; f.splice(i, 1); } if (f.length) fill.set(o, f); }
  const aligned = (p, r) => Math.abs(p[2] - r[2]) < .07 && Math.abs(p[3] - r[3]) < .07 && Math.abs(p[4] - r[4]) < .07 && Math.abs(p[5] - r[5]) < .07, within = (p, r) => p[2] > r[2] - .03 && p[3] < r[3] + .03 && p[4] > r[4] - .03 && p[5] < r[5] + .03;
  const lid = [], at = new Uint32Array(N + 1), out = [], side = [[-1, 0], [1, 1], [-nx, 2], [nx, 3]], half = RC / 2;
  for (let o = 0; o < N; o++) { at[o] = out.length; if (head[o] < 0 && !fill.has(o)) continue; const mine = [[], [], []], full = [];
    for (const e of fill.get(o) || []) { const box = [0, 0, 0, 0]; for (const [d, k] of side) if ((fill.get(o + d) || []).some(m => m[0] < e[0] + .4 && m[1] > e[1] - .4)) box[k] = k % 2 ? half : -half; const m = [...e, ...box, 0]; full.push(m); out.push(m); }
    for (let s = head[o], q; s >= 0; s = next[s]) { q = s * 6; if (kind[s] === 3) lid.push([o, S[q + 1]]); if (full.some(e => S[q] > e[0] - .06 && S[q + 1] < e[1] + .06 && S[q + 2] > e[2] - .01 && S[q + 3] < e[3] + .01 && S[q + 4] > e[4] - .01 && S[q + 5] < e[5] + .01)) continue; mine[kind[s] % 3].push([S[q], S[q + 1], S[q + 2], S[q + 3], S[q + 4], S[q + 5], kind[s] === 2 ? 1 : 0]); } // 整个埋在实心里头的不用记
    for (let k = 0; k < 3; k++) { const l = mine[k].sort((p, r) => p[0] - r[0]), first = out.length; for (const m of l) { let e = null; for (let i = out.length - 1; i >= first && !e; i--) { const q = out[i]; if (m[0] - q[1] < (k === 2 ? .4 : .3) && (k === 1 ? within(m, q) || within(q, m) : aligned(m, q))) e = q; } /* 上下对得齐的才并成一段，不然扶手和踏步、上一级和下一级踏步会并成一堵墙 */ if (!e) { out.push(m); continue; } e[1] = Math.max(e[1], m[1]); e[2] = Math.min(e[2], m[2]); e[3] = Math.max(e[3], m[3]); e[4] = Math.min(e[4], m[4]); e[5] = Math.max(e[5], m[5]); } } }
  at[N] = out.length; const lo = new Float32Array(out.length), hi = new Float32Array(out.length), box = new Float32Array(out.length * 4), thin = new Uint8Array(out.length); out.forEach((e, i) => { lo[i] = e[0]; hi[i] = e[1]; box.set(e.slice(2, 6), i * 4); thin[i] = e[6]; });
  // 能站的面：盖到格子正中的都算；梯级之间的缝窄，两头都有梯级就补上。脚边不到一步高的细件踩着过去
  const on = new Map(), add = (o, z) => { const l = on.get(o); if (!l) on.set(o, [z]); else if (l.every(h => Math.abs(h - z) > .1)) l.push(z); }, by = (o, z, e) => (on.get(o) || []).some(h => Math.abs(h - z) < e); for (const [o, z] of tops) add(o, z); const edge = new Map(); for (const [o, z] of lid) { const l = edge.get(o); if (l) l.push(z); else edge.set(o, [z]); } const beside = (o, z) => by(o, z, .5) || (edge.get(o) || []).some(h => Math.abs(h - z) < .5);
  for (const [o, z] of lid.filter(([o, z]) => !by(o, z, .3) && !(fill.get(o) || []).some(f => z > f[0] && z < f[1] - .02) && (beside(o - 1, z) && beside(o + 1, z) || beside(o - nx, z) && beside(o + nx, z)))) add(o, z);
  for (const [o, l] of on) for (let i = 0; i < l.length; i++) for (let s = at[o]; s < at[o + 1]; s++) if (thin[s] && lo[s] < l[i] + .25 && hi[s] > l[i] + .12 && hi[s] <= l[i] + .46 && Math.min(box[s * 4 + 1] - box[s * 4], box[s * 4 + 3] - box[s * 4 + 2]) > .06) l[i] = hi[s];
  // 连成一片的归一组，大的先排；同一层里两组不能挨着，挨着就往下一层放。梯级、台子这些小块按十六米一片另外分层，裁成小格子，别处不用查它。边上往外延一圈，插值时不会掉下去
  const seen = new Map(), groups = [], ring = [-nx - 1, -nx, -nx + 1, -1, 1, nx - 1, nx, nx + 1]; for (const [o, l] of on) for (const z of l) { if (seen.get(o)?.has(z)) continue; const G = new Map([[o, z]]), todo = [[o, z]]; (seen.get(o) || seen.set(o, new Set()).get(o)).add(z); while (todo.length) { const [p, h] = todo.pop(); for (const d of [-1, 1, -nx, nx]) for (const g of on.get(p + d) || []) if (Math.abs(g - h) <= join && !G.has(p + d) && !seen.get(p + d)?.has(g)) { (seen.get(p + d) || seen.set(p + d, new Set()).get(p + d)).add(g); G.set(p + d, g); todo.push([p + d, g]); } } groups.push(G); }
  const big = new Map(); for (const G of groups) if (G.size > 7) for (const [o, z] of G) { const l = big.get(o); if (l) l.push([z, G]); else big.set(o, [[z, G]]); } // 零碎几格（压在甲板上的垫条、筋）并进旁边的大片
  for (const G of groups) if (G.size < 8) for (const [o, z] of G) for (const d of [-1, 1, -nx, nx]) { const near = (big.get(o + d) || []).find(([h, B]) => Math.abs(h - z) < .47 && !B.has(o)); if (near) { near[1].set(o, z); G.delete(o); break; } }
  const size = { x0, y0, x1: x0 + (nx - 1) * RC, y1: y0 + (ny - 1) * RC, nx, ny }, layers = []; groups.sort((p, r) => r.size - p.size); for (const G of groups) { if (!G.size) continue; const rim = new Map(); for (const [o, z] of G) for (const d of ring) if (!G.has(o + d)) { const r = rim.get(o + d); if (r) { r[0] += z; r[1]++; } else rim.set(o + d, [z, 1]); }
    const o0 = G.keys().next().value, tile = G.size > 600 ? -1 : Math.floor((o0 % nx) / 64) + Math.floor(o0 / nx / 64) * 99; let L = layers.find(L => { if (L.tile !== tile) return false; for (const o of G.keys()) if (L.on[o] || L.rim[o]) return false; for (const o of rim.keys()) if (L.on[o] || L.rim[o]) return false; return true; }); if (!L) layers.push(L = { ...size, tile, on: new Uint8Array(N), rim: new Uint8Array(N), h: new Float32Array(N).fill(-1e4) }); for (const [o, z] of G) { L.on[o] = 1; L.h[o] = z; } for (const [o, [z, k]] of rim) { L.rim[o] = 1; L.h[o] = z / k; } }
  const crop = ({ on, rim, h }) => { let a = nx, b = ny, c = 0, d = 0; for (let o = 0; o < N; o++) if (on[o] || rim[o]) { const i = o % nx, j = (o - i) / nx; a = Math.min(a, i); b = Math.min(b, j); c = Math.max(c, i); d = Math.max(d, j); } a = Math.max(0, a - 1); b = Math.max(0, b - 1); const m = Math.min(nx, c + 2) - a, n = Math.min(ny, d + 2) - b, r = { x0: x0 + a * RC, y0: y0 + b * RC, x1: x0 + (a + m - 1) * RC, y1: y0 + (b + n - 1) * RC, nx: m, ny: n, on: new Uint8Array(m * n), h: new Float32Array(m * n) }; for (let j = 0; j < n; j++) { const o = (b + j) * nx + a; r.on.set(on.subarray(o, o + m), j * m); r.h.set(h.subarray(o, o + m), j * m); } return r; };
  return { ...(layers[0] || { ...size, on: new Uint8Array(N), h: new Float32Array(N) }), at, lo, hi, box, thin, walls: -1e3, under: layers.slice(1).map(crop) };
}

export async function createWreck(ctx) {
  const { scene, terrain, camera, colliders } = ctx, pack = await loadPack('wreck'), group = new THREE.Group(); group.name = '沉船'; scene.add(group);
  const full = build(pack.objects.Blueways, { keep: false }), far = build(pack.objects.Blueways_far, { keep: false }); for (const g of [full, far]) { g.matrixAutoUpdate = false; g.matrix.copy(PLACE); group.add(g); }
  // 船身、甲板、吊机、栏杆、缆绳都照模型量：走、游、潜、飞都挡得住，能站的面都站得住
  const solid = survey([{ parts: pack.objects.Blueways.parts, matrix: TILT }]); colliders.addRoof(solid, W.x, W.y, 0, YAW);
  // 标记点旁边一格以内，高度最接近的那个顶面（栏杆、吊臂也算）。海鸥的脚落在这儿；一米之内没有就不要这个点
  const crest = p => { const g = solid, i = Math.round((p.x - g.x0) / RC), j = Math.round((p.y - g.y0) / RC); let best = 1, at = null; for (let b = j - 1; b <= j + 1; b++) for (let a = i - 1; a <= i + 1; a++) for (let o = b * g.nx + a, s = g.at[o]; s < g.at[o + 1]; s++) { const x = g.x0 + a * RC + clamp(p.x - g.x0 - a * RC, g.box[s * 4], g.box[s * 4 + 1]), y = g.y0 + b * RC + clamp(p.y - g.y0 - b * RC, g.box[s * 4 + 2], g.box[s * 4 + 3]), e = Math.hypot(x - p.x, y - p.y) + Math.abs(g.hi[s] - p.z); if (e < best) { best = e; at = new THREE.Vector3(x, y, g.hi[s]); } } return at; };

  // —— 礁石：退潮的石梁、沙滩上的一堆、水里零散的几块 ——
  const S = (i => () => { const v = Math.sin(++i * 127.1 + 3.7) * 43758.5453; return v - Math.floor(v); })(11), between = (a, b) => a + S() * (b - a), H = terrain.height, d0 = shoreFrom(terrain), foot = [W.x + STAR[0] * d0, W.y + STAR[1] * d0];
  const down = (x, y) => { const e = 7, gx = H(x + e, y) - H(x - e, y), gy = H(x, y + e) - H(x, y - e), l = Math.hypot(gx, gy) || 1; return [-gx / l, -gy / l]; }, sea = down(...foot), along = [sea[1], -sea[0]]; // sea 往深处，along 顺着岸、朝船头那边
  const toward = (x, y, h) => { const s = H(x, y) > h ? 1 : -1; for (let i = 0; i < 400 && (H(x, y) - h) * s > 0; i++) { x += sea[0] * .4 * s; y += sea[1] * .4 * s; } return [x, y]; };
  const kinds = [0, 1, 2, 3, 4].map(i => pack.objects['ROCK_' + i]), SZ = [1.7, 1.25, 1.35, .8, .48], put = kinds.map(() => []), tints = kinds.map(() => []), tops = [], taken = [];
  const Q = new THREE.Vector3(), topAt = ({ geometry: g }, m, x, y) => { const p = g.attributes.position, ix = g.index.array, w = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) Q.fromBufferAttribute(p, i).applyMatrix4(m).toArray(w, i * 3); let z = -99; for (let t = 0; t < ix.length; t += 3) { const a = ix[t] * 3, b = ix[t + 1] * 3, c = ix[t + 2] * 3, den = (w[b + 1] - w[c + 1]) * (w[a] - w[c]) + (w[c] - w[b]) * (w[a + 1] - w[c + 1]); if (Math.abs(den) < 1e-9) continue; const u = ((w[b + 1] - w[c + 1]) * (x - w[c]) + (w[c] - w[b]) * (y - w[c + 1])) / den, v = ((w[c + 1] - w[a + 1]) * (x - w[c]) + (w[a] - w[c]) * (y - w[c + 1])) / den; if (u < 0 || v < 0 || u + v > 1) continue; z = Math.max(z, u * w[a + 2] + v * w[b + 2] + (1 - u - v) * w[c + 2]); } return z; };
  const rock = (x, y, i, top) => { // top：露出水面（在岸上就是露出沙面）多高
    const h = H(x, y), base = h - .12, k = clamp((Math.max(h, 0) + top - base) / (.78 * SZ[i]), .45, 2.6), wide = Math.min(k, .55 + k * .42), r = [1.45, 1.15, 1.5, .68, .38][i] * wide; if (taken.some(q => Math.hypot(q[0] - x, q[1] - y) < (q[2] + r) * .56)) return;
    const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(between(-.16, .16), between(-.20, .20), between(0, TAU), 'ZYX')).scale(new THREE.Vector3(wide * between(.88, 1.12), wide * between(.88, 1.12), k)).setPosition(x, y, base); put[i].push(m); tints[i].push(new THREE.Color().setHSL(.065 + S() * .03, .16 * S(), .84 + S() * .16)); taken.push([x, y, r]);
    const z = topAt(kinds[i].parts[0], m, x, y); if (z > .18 && r > .34) tops.push([x, y, z - .01]); colliders.addRoof(survey([{ parts: kinds[i].parts, matrix: m }], .35), 0, 0, 0);
  };
  const bar = toward(foot[0] - along[0] * 52, foot[1] - along[1] * 52, -1.05); for (let n = 0; n < 64; n++) { const q = between(-19, 19), w = between(-3.4, 3.4) * (1 - Math.abs(q) / 26); rock(bar[0] + along[0] * q + sea[0] * w, bar[1] + along[1] * q + sea[1] * w, [0, 1, 2, 1, 3, 2, 3][n % 7], between(.35, 1.75) * (1 - Math.abs(w) / 6)); }
  const pile = toward(foot[0] + along[0] * 30, foot[1] + along[1] * 30, .35); for (let n = 0; n < 30; n++) { const a = between(0, TAU), q = Math.sqrt(S()) * 8.5; rock(pile[0] + Math.cos(a) * q * 1.4, pile[1] + Math.sin(a) * q, [2, 0, 1, 3, 4, 3][n % 6], between(.5, 1.9) * (1 - q / 14)); }
  for (let n = 0; n < 34; n++) { const q = between(-95, 85), p = toward(foot[0] + along[0] * q, foot[1] + along[1] * q, between(-1.5, .25)); rock(...p, 1 + n % 4, between(.15, .95)); }
  kinds.forEach((o, i) => { if (put[i].length) group.add(instance(o, put[i], { tints: tints[i] })); });

  // —— 船身四周的碎浪：拿船壳和海平面的交线围一圈，往外一阵阵地推 ——
  const hull = pack.objects.Blueways_far.parts.find(p => /Hull$/.test(p.mat)).geometry, P = hull.attributes.position, ix = hull.index.array, a = new THREE.Vector3(), b = new THREE.Vector3(), line = { 1: [], [-1]: [] };
  for (let t = 0; t < ix.length; t += 3) for (let k = 0; k < 3; k++) { a.fromBufferAttribute(P, ix[t + k]); b.fromBufferAttribute(P, ix[t + (k + 1) % 3]); const side = Math.sign(a.x + b.x); a.applyMatrix4(TILT); b.applyMatrix4(TILT); if (side && a.z * b.z < 0) { a.lerp(b, a.z / (a.z - b.z)); line[side].push([a.x, a.y]); } }
  const clean = l => l.sort((p, q) => p[1] - q[1]).filter((p, i, A) => !i || p[1] - A[i - 1][1] > .6), loop = [...clean(line[1]), ...clean(line[-1]).reverse()], pts = [], E = [], I = []; let run = 0; // 左舷从船头到船尾，再从右舷绕回来
  loop.forEach((p, i) => { const q = loop[(i + 1) % loop.length], o = loop[(i + loop.length - 1) % loop.length], tx = q[0] - o[0], ty = q[1] - o[1], l = Math.hypot(tx, ty) || 1, nx = ty / l, ny = -tx / l, s = nx * p[0] + ny * p[1] * .02 < 0 ? -1 : 1; if (i) run += Math.hypot(p[0] - o[0], p[1] - o[1]); for (const [k, w] of [[0, -.5], [1, 11.5]]) { pts.push(p[0] + nx * s * w, p[1] + ny * s * w, .05); E.push(k, run); } if (i < loop.length - 1) { const v = i * 2; I.push(v, v + 1, v + 2, v + 1, v + 3, v + 2); } });
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); fg.setAttribute('aE', new THREE.Float32BufferAttribute(E, 2)); fg.setIndex(I);
  const foam = new THREE.Mesh(fg, new THREE.ShaderMaterial({ name: '船边碎浪', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbBrush: { value: tile('TEX_M4_Stone_brk.jpg', false) }, wbDab: { value: tile('TEX_M4_Stonehouse_Water_brk.jpg', false) } }),
    vertexShader: 'attribute vec2 aE; varying vec2 vE; varying vec3 vP; void main() { vE = aE; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL} uniform sampler2D wbBrush, wbDab; varying vec2 vE; varying vec3 vP;
      void main() { float t = wbTime, s = vE.x * 12.0, d = distance(vP, cameraPosition), n = texture2D(wbDab, vec2(vE.y / 7.5 + t * .008, s / 6.0 - t * .04)).r, m = texture2D(wbBrush, vP.xy / 6.0 + t * .010).r, k = n * .55 + m * .45, I = 1.0 - smoothstep(.2, 1.3 + 1.6 * (.5 + .5 * sin(vE.y * .083 + t * .5)) * (.5 + .5 * sin(vE.y * .031 - t * .27)), s + (n - .5) * 1.6); // 贴着船壳的一圈一直在翻
        for (int j = 0; j < 2; j++) { float push = fract(t * .085 + float(j) * .5 + sin(vE.y * .041) * .22 + sin(vE.y * .017 + 2.0) * .30), edge = .6 + push * 9.0, live = pow(1.0 - push, .8) * smoothstep(0.0, .08, push), q = s - edge + (m - .5) * 2.4 + sin(vE.y * .37) * .3; // 浪从船壳弹出去，走远了散开；浪头后面拖一片渐渐稀的花边
          I = max(I, live * max(1.0 - smoothstep(.15, .9 + push * .8, abs(q)), .62 * step(q, 0.0) * smoothstep(-5.0, 0.0, q))); }
        float e = mix(.90, .20, I), a = smoothstep(e - .05, e + .05, k) * smoothstep(.02, .14, I) * (1.0 - smoothstep(9.5, 11.8, s));
        if (a < .02) discard; vec3 c = mix(mix(wbShade * 1.7, wbSkyLow * .62, .5), wbLight * vec3(.86, .92, .92), wbCloudShade(vP.xy)); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a * .88);
        #include <colorspace_fragment>
      }` })); foam.name = '船边碎浪'; foam.position.set(W.x, W.y, 0); foam.rotation.z = YAW; foam.renderOrder = 4; foam.layers.set(ctx.NO_MIRROR); foam.frustumCulled = false; group.add(foam);

  // 海鸥在船上落脚的地方
  const perches = pack.marks.filter(m => m.kind === 'perch').map(m => crest(new THREE.Vector3(...m.p).applyMatrix4(TILT))).filter(Boolean).map(p => [W.x + p.x * C - p.y * N, W.y + p.x * N + p.y * C, p.z]);
  // 船坐着的地方不长水草珊瑚（ctx.clear 是 sealife.js 撒种前问的，剧情也用它，接在后面）；鱼群绕的圈子整个挪到船外面
  const hold = (x, y) => { const [u, v] = wreckLocal(x, y), h = terrain.height(x, y), g = solid; if (Math.abs(u) > 18 || Math.abs(v) > 98) return false; for (const a of [-.6, 0, .6]) for (const b of [-.6, 0, .6]) { const i = Math.round((u + a - g.x0) / RC), j = Math.round((v + b - g.y0) / RC); if (i < 0 || j < 0 || i >= g.nx || j >= g.ny) continue; for (let o = j * g.nx + i, s = g.at[o]; s < g.at[o + 1]; s++) if (!g.thin[s] && g.lo[s] < 0 && g.lo[s] - h < 3.5) return true; } return false; };
  let clear = null; const moved = new WeakSet(), tend = () => {
    if (ctx.clear !== clear || !clear) { const rest = ctx.clear; ctx.clear = clear = (x, y) => hold(x, y) || !!rest?.(x, y); }
    for (const s of ctx.parts?.sealife?.schools.values() || []) if (s && !moved.has(s)) { moved.add(s); const [u, v] = wreckLocal(s.x, s.y), r = s.R * 1.6 + s.q.spread[1] + 1.2, out = 15.5 + r, k = u < 0 ? -out : out; if (Math.abs(u) < out && Math.abs(v) < 95 + r) { s.x = W.x + k * C - v * N; s.y = W.y + k * N + v * C; } }
  };
  const update = () => { tend(); // 离船身多远（按船的长条算），近处整船，远处换轮廓一样的粗模
    const [u, v] = wreckLocal(camera.position.x, camera.position.y), d = Math.hypot(Math.max(0, Math.abs(u) - 16), Math.max(0, Math.abs(v) - 95), camera.position.z); full.visible = d < (full.visible ? 720 : 680); far.visible = !full.visible; foam.visible = d < 1500;
  };
  update(); return { group, update, perches, rocks: tops, foot, sea, along };
}
