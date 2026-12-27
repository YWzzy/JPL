import * as THREE from 'three';
import { loadPack, build } from './pack.js';
import { paintMaterial } from './paint.js';
import { addLamp, season, light } from './light.js';

// 大淵笹場茶园（富士市）：茶垄、农道、石垣、农具小屋、采茶人。没有电线杆：灯是电池的，防霜风扇自带柴油机。
// 位置是 fuji.json 里的 late.chaen：地形没有压平，是朝富士山升高的自然山坡，所以这里全部按 terrain 的高度现场铺。
// 分四层：地皮（两千六百米内都在，近处是垄沟里的土，远处直接染成茶园的绿）→ 粗垄（四百米内）→ 细垄（一百三十米内换上）→ 垄顶的嫩叶和沟里踩实的土、落叶、野草（二十来米内）。都是原地溶解着出现和退场，大小不变。
// 小件是 scripts/m16_tea.py 的 tea 包，没载到只是少了石垣和小屋，茶垄照样在。
// 场地坐标：u 往右、v 朝富士山，原点在场地中心，单位米。
const TAU = Math.PI * 2, mix = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const rand = seed => { let s = seed >>> 0; return () => { s = s + 0x6D2B79F5 >>> 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

// ———————————————————————————————— 布局：只算平面，不碰三维库 ————————————————————————————————
export const BOX = [-75, 75, -55, 60], GAP = 1.8, HALF = .57, TALL = .88, STEP = 1.25; // 垄距、半宽、垄高、断面间隔。沟净宽 = GAP - 2 × HALF = 0.66
const ROADW = 1.4, WALLIN = .38; // 农道半宽；石垣的墙面离路边（或离石垣线）多远
// 过控制点的平滑曲线，约半米一个点
export function curve(P, step = .5) {
  const out = [], at = i => P[clamp(i, 0, P.length - 1)];
  for (let i = 0; i < P.length - 1; i++) { const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)], n = Math.max(1, Math.round(Math.hypot(c[0] - b[0], c[1] - b[1]) / step)); for (let k = 0; k < n; k++) { const t = k / n, f = q => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t); out.push([f(0), f(1)]); } }
  out.push(P.at(-1)); return out;
}
// 农道沿着等高线绕过整个山坳；二层石垣再高六七米；沟底一条排水的小路，正好在两边茶垄碰头的地方；山脊上一条小路分开两块地
export const ROAD = curve([[41, -58], [42, -44], [44, -30], [45, -16], [44.5, -2], [46, 11], [44.5, 22], [38, 30], [27, 33.5], [16, 33.5], [6, 31.5], [-3, 27], [-10, 20], [-16, 12.5], [-27, 7.2], [-39, 5], [-51, 4], [-63, 7.5], [-78, 14.5]]);
export const WALL = curve([[46.6, 42.8], [33, 42.5], [21, 43.8], [9, 45.5], [-3, 45.5], [-15, 42], [-27, 39], [-39, 36.5], [-51, 32.5], [-63, 28], [-78, 25.8]]);
export const DITCH = curve([[24, 33.6], [20.5, 20], [16.5, 6], [13.5, -7], [8, -17], [-2, -26], [-9.5, -36], [-15, -46], [-19.5, -58]]);
export const LANE = curve([[45.8, 20], [48.5, 34], [49.5, 46], [50, 62]]);
const RIDGE = curve([[34, -6.4], [44, -1.9], [56, .8], [68, .1], [80, -4.6]]);
// 让出来的空地：看山的平地、小屋、大树底下的茶席
export const ROOM = { view: [49.5, -50.6, 3.9], sign: [54.6, -48.2, 1.3], hut: [27, 52, 5.2], picnic: [61.5, -30, 3.7] };
export const HUT = { u: 27, v: 52.2, yaw: 0 }, PICNIC = { u: 61.5, v: -30, yaw: .25 }, SIGN = { u: 54.6, v: -48.2, yaw: -1.15 };
// 场地边上几棵树：[u, v, 树种, 高]。不挡从山脊和坡中间看富士山的那两条线
export const TREES = [[64.6, -27.2, 'oak', 9.5], [-75, 62.3, 'spruce', 8.6], [-70.8, 62.5, 'spruce', 9.4], [-66.2, 62, 'spruce2', 9.7], [-62.9, 62.7, 'spruce2', 8.9], [-59, 62.4, 'spruce2', 10.2], [-53.7, 62.9, 'spruce2', 11.2], [-51.1, 62.5, 'spruce', 11.3], [-46.8, 63.5, 'spruce', 11], [-41.7, 62.4, 'spruce2', 8.2], [-38.1, 62.7, 'spruce2', 9.4], [-33.2, 62.9, 'spruce2', 11.4], [-73.4, 66.1, 'spruce2', 11], [-69.4, 67, 'spruce2', 9], [-64.8, 65.6, 'spruce2', 9], [-62.1, 66.9, 'oak', 7.5], [-59, 66, 'spruce2', 8.4], [-54.1, 65.6, 'spruce', 8.9], [-50.4, 66.8, 'spruce', 8.9], [-46.3, 67.2, 'spruce', 11.3], [-42.3, 66.6, 'spruce', 10.6], [-36.6, 66.4, 'spruce2', 8.2], [-32.5, 66.4, 'spruce2', 11.4], [6.3, 62.2, 'spruce', 11], [9.5, 62.3, 'spruce2', 9.5], [13.4, 62.2, 'spruce', 11.1], [19.1, 62.9, 'spruce', 8.8], [22.6, 61.8, 'spruce2', 10.4], [26.6, 62.5, 'spruce2', 6.8], [29, 62.7, 'spruce', 7.7], [34, 62.8, 'spruce', 8.4], [38.5, 62.4, 'spruce2', 8], [43.5, 62, 'spruce2', 6.9], [47.3, 62.7, 'spruce2', 8.7], [51.5, 62, 'spruce', 8.5], [54.9, 62.8, 'spruce2', 8.2], [58.5, 62.1, 'spruce2', 8.3], [62.3, 62.9, 'spruce', 7.8], [67.4, 62.9, 'spruce', 10.3], [71.3, 62.8, 'spruce', 8.2], [75.5, 62.1, 'spruce2', 10.2], [7.6, 66, 'spruce', 7.5], [11.5, 65.8, 'spruce', 8.7], [16.1, 66.6, 'spruce2', 8.1], [21.2, 65.6, 'spruce', 9.3], [25.6, 66.2, 'spruce', 7.8], [28.9, 66.5, 'oak', 6.6], [33.8, 67.1, 'oak', 6.5], [37.2, 66.5, 'spruce', 6.8], [41.2, 66.2, 'spruce2', 7.6], [46.3, 67.1, 'spruce2', 7.5], [48.8, 66.7, 'spruce', 7.1], [54.3, 66, 'spruce', 7.5], [58.7, 67, 'spruce', 7.7], [61.1, 66, 'spruce', 8.6], [66.8, 66.1, 'oak', 7.5], [71.3, 66.1, 'spruce2', 10.6], [74.6, 66.1, 'oak', 7.5], [77.6, 20, 'oak', 9], [78.4, 31, 'linden', 9.5], [-77.6, -20, 'oak', 8.5], [-77.8, -32, 'linden', 8]];

// 采茶人站的地方，手边一段已经掐过；屋外的水龙头、板凳、竹匾：[u, v, 朝向]
const CAST = [['GrandmaF', 'work', 51.5, -33, ['「一心二叶，掐这儿。指甲别用力。」', '「八十八夜的茶，喝了一年不生病。」']], ['FarmerM', 'work', 56.8, -22, ['「垄顶修圆了，太阳才照得匀。」']], ['Mother', 'talk', 53.6, -34.8, ['「等会儿到树底下喝茶去，今天的头道最香。」']], ['GrandpaM', 'idle', 12, 38, ['「当年大家说好了，这一片不立电线杆，山才看得全。」']]];
const YARD = { TAP: [30.7, 50.5, .15], BENCH: [22.9, 51.2, .1], TRAYS: [29.1, 48.35, .32] }, chance = (a, b) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); };
// 这一截采过没有：采茶人手边三四米，别处隔三岔五有一小段。0 冒着新芽，1 掐光了
const plucked = (u, v, n, s) => Math.max(chance(n, Math.floor(s / 4.5)) < .11 ? 1 : 0, ...CAST.map(c => smooth(4.4, 3.0, Math.hypot(u - c[2], v - c[3]))));

// 曲线带一张粗表：点到曲线多远、在哪一侧（左正右负）、第几段
function field(C) {
  const n = C.length - 1, B = []; for (let i = 0; i < n; i += 16) { const e = C.slice(i, Math.min(i + 17, n + 1)), x = e.map(p => p[0]), y = e.map(p => p[1]); B.push([Math.min(...x), Math.max(...x), Math.min(...y), Math.max(...y), i, Math.min(i + 16, n)]); }
  return (x, y) => { let best = 1e9, side = 1, seg = 0, on = 0; for (const [a, b, c, d, i0, i1] of B) { const ex = Math.max(a - x, 0, x - b), ey = Math.max(c - y, 0, y - d); if (ex * ex + ey * ey >= best) continue; for (let i = i0; i < i1; i++) { const p = C[i], q = C[i + 1], dx = q[0] - p[0], dy = q[1] - p[1], l = dx * dx + dy * dy, t = clamp(((x - p[0]) * dx + (y - p[1]) * dy) / l, 0, 1), rx = x - p[0] - dx * t, ry = y - p[1] - dy * t, r = rx * rx + ry * ry; if (r < best) { best = r; seg = i; on = t; side = dx * (y - p[1]) - dy * (x - p[0]) >= 0 ? 1 : -1; } } } return { d: Math.sqrt(best), side, seg, on }; };
}
const normals = C => C.map((p, i) => { const a = C[Math.max(i - 1, 0)], b = C[Math.min(i + 1, C.length - 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; });
export const near = { road: field(ROAD), wall: field(WALL), ditch: field(DITCH), lane: field(LANE), ridge: field(RIDGE) };
// 曲线往一侧平移 d 米：折返重叠的地方（离原线不足 d）剪掉，再按 keep 裁，断成一条条，等距重排
function shifted(C, N, f, d, keep, step) {
  const runs = []; let run = []; const end = () => { if (run.length > 1) runs.push(run); run = []; };
  C.forEach((p, i) => { const x = p[0] + N[i][0] * d, y = p[1] + N[i][1] * d; if (f(x, y).d < Math.abs(d) - .04 || !keep(x, y)) end(); else { const q = run.at(-1); if (q && Math.hypot(q[0] - x, q[1] - y) > 2.4) end(); run.push([x, y]); } }); end();
  return runs.map(r => { const S = [0]; for (let i = 1; i < r.length; i++) S.push(S[i - 1] + Math.hypot(r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1])); const L = S.at(-1), n = Math.max(2, Math.round(L / step)), out = []; let j = 0; for (let k = 0; k <= n; k++) { const s = L * k / n; while (j < S.length - 2 && S[j + 1] < s) j++; const t = (s - S[j]) / Math.max(S[j + 1] - S[j], 1e-6); out.push([mix(r[j][0], r[j + 1][0], t), mix(r[j][1], r[j + 1][1], t)]); } return { p: out, len: L }; }).filter(r => r.len > 3.2);
}
// 全部茶垄的中线：[{ p: [[u, v]…], len, block }]
export function rows() {
  const inside = (x, y, m = 1.3) => x > BOX[0] + m && x < BOX[1] - m && y > BOX[2] + m && y < BOX[3] - m - 1.6, free = (x, y) => { for (const k in ROOM) { const [a, b, r] = ROOM[k]; if (Math.hypot(x - a, y - b) < r + HALF) return false; } return near.ditch(x, y).d > .72 + HALF && !(near.lane(x, y).d < .72 + HALF); };
  const out = [], add = (block, C, sign, from, to, keep) => { const N = normals(C), f = { road: near.road, terrace: near.road, upper: near.wall, ridge: near.ridge }[block]; for (let d = from; d <= to; d += GAP) for (const r of shifted(C, N, f, sign * d, keep, STEP)) out.push({ ...r, block }); };
  const bank = ROADW + WALLIN + .95 + .25 + HALF, west = (x, y) => { const l = near.lane(x, y); return l.side > 0 || y < LANE[0][1]; };
  add('road', ROAD, 1, ROADW + .45 + HALF, 62, (x, y) => inside(x, y) && free(x, y));
  add('terrace', ROAD, -1, bank, 30, (x, y) => { if (!inside(x, y) || !free(x, y) || !west(x, y) || x > 47 || y < 8) return false; const w = near.wall(x, y); return w.side > 0 && w.d > 1.0 + HALF; });
  add('upper', WALL, -1, WALLIN + .95 + .25 + HALF, 40, (x, y) => inside(x, y) && free(x, y) && west(x, y) && x < 50 && near.wall(x, y).side < 0);
  for (const s of [1, -1]) add('ridge', RIDGE, s, s > 0 ? 0 : GAP, 66, (x, y) => { if (!inside(x, y) || !free(x, y) || x < 40) return false; const r = near.road(x, y), l = near.lane(x, y); return r.side < 0 && r.d > bank - .55 && (y < LANE[0][1] || l.side < 0); });
  return apart(out);
}
// 曲线折返的地方，两条垄会挤到一起：后排的让开先排的，剩下不到三米的零头不要
function apart(list, least = GAP - .12) {
  const grid = new Map(), key = (x, y) => Math.floor(x / 3) * 4096 + Math.floor(y / 3), out = []; list.forEach((r, n) => {
    const ok = r.p.map(([x, y]) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [a, b, c, d, m] of grid.get(key(x + i * 3, y + j * 3)) || []) { if (m === n) continue; const dx = c - a, dy = d - b, t = clamp(((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy), 0, 1); if (Math.hypot(x - a - dx * t, y - b - dy * t) < least) return false; } return true; });
    let run = []; const end = () => { if (run.length > 3) { const len = run.reduce((a, p, i) => i ? a + Math.hypot(p[0] - run[i - 1][0], p[1] - run[i - 1][1]) : 0, 0); out.push({ p: run, len, block: r.block }); run.forEach((p, i) => { if (!i) return; const q = run[i - 1], k = key(p[0], p[1]); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([q[0], q[1], p[0], p[1], n]); }); } run = []; };
    r.p.forEach((p, i) => ok[i] ? run.push(p) : end()); end();
  }); return out;
}
// 石垣：农道靠山的一侧、二层台地的下沿，两米一块，留出几个上去的口
export function walls() {
  const out = [], lay = (C, d, keep) => { const N = normals(C), P = C.map((p, i) => [p[0] - N[i][0] * d, p[1] - N[i][1] * d]); let s = 0, a = P[0], n = 0; for (let i = 1; i < P.length; i++) { s = Math.hypot(P[i][0] - a[0], P[i][1] - a[1]); if (s < 1.96) continue; const x = (a[0] + P[i][0]) / 2, y = (a[1] + P[i][1]) / 2; if (keep(x, y, n++)) out.push({ u: x, v: y, yaw: Math.atan2(a[1] - P[i][1], a[0] - P[i][0]), len: s, end: 0 }); a = P[i]; } };
  const inner = (x, y) => x > BOX[0] + .6 && x < BOX[1] - .6 && y > BOX[2] + .6 && y < BOX[3] - .6;
  lay(ROAD, ROADW + .2, (x, y, n) => inner(x, y) && y > -43 && near.lane(x, y).d > 1.5 && ![31, 32, 58, 59].includes(n)); lay(WALL, 0, (x, y, n) => inner(x, y) && near.lane(x, y).d > 1.7 && ![9, 24, 25, 45].includes(n));
  return out;
}

// ———————————————————————————————— 网格 ————————————————————————————————
// 垄的断面：x 横向、z 高、t 从垄脚 0 到垄顶 1（决定嫩不嫩）、occ 遮蔽、法线
const PROFILE = [[-.50, -.42, 0, .85], [-.565, .24, .10, .62], [-.56, .55, .42, .26], [-.37, .79, .86, .05], [0, TALL, 1, 0], [.37, .79, .86, .05], [.56, .55, .42, .26], [.565, .24, .10, .62], [.50, -.42, 0, .85]].map((q, i, A) => { const a = A[Math.max(i - 1, 0)], b = A[Math.min(i + 1, A.length - 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [...q, -(b[1] - a[1]) / l, (b[0] - a[0]) / l]; });
const COARSE = [[-.54, -.30, .05, .60], [-.44, .68, .72, .16], [.44, .68, .72, .16], [.54, -.30, .05, .60]].map((q, i) => [...q, [-.96, -.42, .42, .96][i], [.28, .91, .91, .28][i]]);
for (const A of [PROFILE, COARSE]) { let s = 0; A.forEach((q, i) => { if (i) s += Math.hypot(q[0] - A[i - 1][0], q[1] - A[i - 1][1]); q.push(s); }); } // 顺着断面走了多远，当贴图的 v
class Soup {
  constructor() { this.P = []; this.N = []; this.U = []; this.C = []; this.A = []; this.I = []; }
  get n() { return this.P.length / 3; }
  add(x, y, z, nx, ny, nz, u, v, col, occ, wear, sway, crown) { const l = Math.hypot(nx, ny, nz) || 1; this.P.push(x, y, z); this.N.push(nx / l, ny / l, nz / l); this.U.push(u, v); for (const c of col) this.C.push(Math.round(Math.sqrt(clamp(c, 0, 4) / 4) * 255)); this.C.push(255); this.A.push(Math.round(occ * 255), Math.round(wear * 255), Math.round(sway * 255), Math.round(clamp(crown, 0, 1) * 255)); return this.n - 1; }
  geometry() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.N, q => Math.round(q * 127)), 3, true)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.U, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(Uint8Array.from(this.C), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(Uint8Array.from(this.A), 4, true)); g.setIndex(this.I); g.computeBoundingSphere(); g.computeBoundingBox(); return g; }
}
// 一段垄接进一锅：ring 是 [{ x, y, z, cs, sn, tilt }]（相对这一片的中心），两头收圆
function lay(soup, ring, profile, S0, seed, ends) {
  const m = profile.length, R = rand(seed), base = soup.n, tone = .93 + R() * .14, list = ring.map((r, i) => ({ ...r, k: 1, s: S0 + r.s }));
  if (ends[0]) { const a = list[0]; list.unshift({ ...a, x: a.x - a.cs * .24, y: a.y - a.sn * .24, s: a.s - .24, k: .72 }); } if (ends[1]) { const a = list.at(-1); list.push({ ...a, x: a.x + a.cs * .24, y: a.y + a.sn * .24, s: a.s + .24, k: .72 }); }
  list.forEach((r, i) => { const wob = profile === COARSE ? 0 : 1; for (const [x, z, t, occ, nx, nz, v] of profile) { const j = 1 + wob * (R() - .5) * .10, w = x * r.k * j, h = z > 0 ? z * mix(1, r.k, .8) * (1 + wob * (R() - .5) * .07) - .05 * (r.cut || 0) * smooth(.4, .8, z) + w * r.tilt * .55 : z + w * r.tilt * .9, tip = i === 0 && ends[0] ? -1 : i === list.length - 1 && ends[1] ? 1 : 0; soup.add(r.x - r.sn * w, r.y + r.cs * w, r.z + h, -r.sn * nx + r.cs * tip * 1.1 + wob * (R() - .5) * .16, r.cs * nx + r.sn * tip * 1.1 + wob * (R() - .5) * .16, nz + wob * (R() - .5) * .10, r.s, v, [tone, tone, tone], occ, 0, 0, t * (1 - .52 * (r.cut || 0)) + wob * (R() - .5) * .16); } });
  for (let i = 0; i < list.length - 1; i++) for (let j = 0; j < m - 1; j++) { const a = base + i * m + j, b = a + m; soup.I.push(a, b, b + 1, a, b + 1, a + 1); }
  // 两头的断面另起一圈点，贴图按横向和高度铺，不会拉成一条条
  for (const [on, i, tip] of [[ends[0], 0, -1], [ends[1], list.length - 1, 1]]) if (on) { const r = list[i], o = soup.n; for (let j = 0; j < m; j++) { const k = (base + i * m + j) * 3, [w, z, t, occ] = profile[j]; soup.add(soup.P[k], soup.P[k + 1], soup.P[k + 2], r.cs * tip, r.sn * tip, .35, w * r.k + 5, z, [tone, tone, tone], occ * .8, 0, 0, t * .9); } for (let j = 1; j < m - 1; j++) soup.I.push(o, tip > 0 ? o + j + 1 : o + j, tip > 0 ? o + j : o + j + 1); }
}

// ———————————————————————————————— 材质 ————————————————————————————————
// 茶色：春天的新芽最嫩，夏天、秋天越来越沉，冬天暗绿带一点褐。tip 垄顶，low 垄腰和垄脚。cr 是 0–1 的“多嫩”
const TEA = `vec3 teaTip(vec2 p) { vec3 c = vec3(.250, .440, .046) * wbYear.x + vec3(.115, .275, .036) * wbYear.y + vec3(.100, .215, .034) * wbYear.z + vec3(.078, .135, .032) * wbYear.w; float n = wbSnN(p / 9.0) * .6 + wbSnN(p / 2.7 + 7.0) * .4; return c * mix(vec3(.84, .90, .92), vec3(1.14, 1.08, 1.02), n); }
  vec3 teaLow() { return vec3(.050, .150, .026) * wbYear.x + vec3(.038, .122, .025) * wbYear.y + vec3(.036, .104, .024) * wbYear.z + vec3(.036, .076, .023) * wbYear.w; }
  vec3 teaAt(vec2 p, float cr) { return mix(teaLow(), teaTip(p), smoothstep(.34, .84, cr)); }`;
const LUMA = 'float lt = dot(tx.rgb, vec3(.2126, .7152, .0722)) / .229;'; // 贴图只取明暗，除以它自己的平均亮度
function materials() {
  const row = o => paintMaterial({ name: '茶垄', tex: 'TEX_M16_tea_Leaf', span: 1.4, sway: false, helpers: TEA, body: `${LUMA} float far1 = smoothstep(24.0, 90.0, d); base = teaAt(P.xy, wbAux.w + (brk - .5) * mix(.55, .20, far1)) * mix(lt, 1.0, far1 * .7) * wbTint; occ *= mix(1.0, .75, far1);`, ...o });
  const leaf = paintMaterial({ name: '茶芽', side: 'double', fade: 23, helpers: TEA, body: 'if (!gl_FrontFacing) N = -N; base = teaAt(P.xy, wbAux.w) * wbTint * 1.10; brk = .5;' });
  const sheet = paintMaterial({ name: '茶园地皮', tex: 'TEX_M17_Earth', span: 3, sway: false, helpers: TEA, body: `float edge = wbAux.w + (brk - .5) * .9 + (wbSnN(P.xy * 1.7) - .5) * .5, keep = clamp((edge - .42) / max(fwidth(edge), .02) + .5, 0.0, 1.0) * wbDissolve(1.0 - smoothstep(2100.0, 2600.0, d)); if (keep < .03) discard;
    float far1 = smoothstep(210.0, 400.0, d), straw = smoothstep(.52, .74, wbSnN(P.xy * vec2(1.3, 2.1)) * .6 + brk * .5); base = mix(base * vec3(.62, .56, .50), vec3(.300, .235, .120) * (.6 + .8 * brk), straw * .75); base = mix(base, base * vec3(.70, .95, .55), .25 * (1.0 - wbYear.w)); /* 沟里铺着割下来的干草 */
    base = mix(base, mix(teaLow() * .80, teaTip(P.xy), .62), far1 * wbAux.y * 4.0); occ = mix(occ, .10, far1); wear = 0.0;`, tail: 'diffuseColor.a = keep;' });
  const road = paintMaterial({ name: '茶园农道', tex: 'TEX_M17_Cement', span: 4, sway: false, helpers: TEA, body: `float q = wbAux.w + (brk - .5) * .10 + (wbSnN(P.xy * 1.9) - .5) * .16, mid = 1.0 - smoothstep(.02, .20, q), rim = smoothstep(.86, .97, q); base *= mix(vec3(.80, .77, .70), vec3(.97, .95, .90), smoothstep(.18, .34, q) * (1.0 - smoothstep(.60, .80, q))); /* 两道车辙磨得白 */
    float weed = max(mid * step(.52, wbSnN(P.xy * 3.1)), rim * step(.30, wbSnN(P.xy * 2.3 + 9.0))); base = mix(base, mix(vec3(.105, .235, .035), vec3(.215, .175, .085), wbYear.w * .8 + wbYear.z * .4) * (.7 + .6 * brk), weed * .9); if (q > 1.02) discard;` });
  // 沟底：踩实的一条发白，两边松；脚印一左一右，有的地方踩花了看不出来
  const furrow = paintMaterial({ name: '茶沟', tex: 'TEX_M17_Earth', span: 3, side: 'double', body: `if (!gl_FrontFacing) N = -N; float kind = wbAux.w, keep = wbDissolve(1.0 - smoothstep(16.5, 20.5, d));
    if (kind < .1) { vec2 q = wbUV; float n1 = wbSnN(P.xy * 1.3), n2 = wbSnN(P.xy * 7.0), rim = .285 - abs(q.y) + (brk - .5) * .15 + (n1 - .5) * .12, mid = 1.0 - smoothstep(.07, .19, abs(q.y) + (n2 - .5) * .07); keep *= clamp(rim / max(fwidth(rim), .004) + .5, 0.0, 1.0);
      base *= mix(vec3(.66, .60, .53), vec3(1.16, 1.06, .95), mid * (.55 + .45 * n1)); float c = floor(q.x / .40), sd = mod(c, 2.0) * 2.0 - 1.0; vec2 f = vec2(q.x - (c + .5) * .40, q.y - sd * .072); f.y += sd * f.x * .12; float wide = .040 + .011 * smoothstep(-.05, .08, f.x) - .008 * (1.0 - smoothstep(.0, .035, abs(f.x + .035))), sole = length(vec2(f.x / .128, f.y / wide)), on = step(.40, fract(sin(dot(floor(P.xy * .9) + c, vec2(12.9898, 78.233))) * 43758.5453)) * mid;
      float foot = 1.0 - smoothstep(.78, 1.0, sole), lip = smoothstep(.86, 1.0, sole) * (1.0 - smoothstep(1.0, 1.34, sole)), tread = step(.5, fract(f.x * 46.0)) * (1.0 - smoothstep(5.0, 9.0, d)); base *= 1.0 - on * foot * (.24 + .16 * tread); base *= 1.0 + on * lip * .20; }
    else { base = wbTint; brk = .5; if (kind > .9) base = wbGrassYear(base, P.xy); } if (keep < .03) discard;`, tail: 'diffuseColor.a = keep;' });
  furrow.alphaToCoverage = furrow.polygonOffset = true; furrow.polygonOffsetFactor = furrow.polygonOffsetUnits = -3;
  for (const m of [sheet, road]) { m.alphaToCoverage = m === sheet; m.polygonOffset = true; m.polygonOffsetFactor = m === sheet ? -1 : -2; m.polygonOffsetUnits = m === sheet ? -1 : -2; }
  return { fine: row({}), coarse: row({ name: '茶垄远', fade: 430 }), leaf, sheet, road, furrow };
}
// 两米一段的嫩叶：一片片贴着垄面朝外长，垄顶密、垄腰疏。style：1 冒着一心二叶的新芽，2 掐过的，剩老叶和齐刷刷的断梗
function tuft(seed, style = 0, n = [156, 128, 84][style]) {
  const S = new Soup(), R = rand(seed), at = t => { const q = (PROFILE.length - 3) * t + 1, i = Math.min(Math.floor(q), PROFILE.length - 3), k = q - i, a = PROFILE[i], b = PROFILE[i + 1]; return [0, 1, 2, 3, 4, 5].map(j => mix(a[j], b[j], k)); };
  for (let i = 0; i < n; i++) {
    const s = clamp(.5 + (R() + R() + R() - 1.5) * .62, .04, .96), [x, z, t, occ, nx, nz] = at(s), y = (R() - .5) * 2.06, d = new THREE.Vector3((R() - .5) * 1.1, nx + (R() - .5) * .9, nz * .8 + .35 + R() * .5).normalize(), side = new THREE.Vector3(R() - .5, R() - .5, (R() - .5) * .6).cross(d).normalize(), L = .046 + R() * .046, w = L * .24, o = [y, x * .985, z * .99 - .012 - (style === 2 ? .05 * smooth(.4, .8, z) : 0)], young = clamp((t * .9 + R() * .35 - .05) * (style === 2 ? .52 : 1), 0, 1), up = new THREE.Vector3(d.x * .4, nx * .7 + d.y * .3, nz * .7 + d.z * .4 + .15), tone = .82 + R() * .42, q = [];
    for (const [a, b, h] of [[-.25, 0, 0], [.38, 1, .10], [1, 0, -.10], [.38, -1, .10]]) q.push(S.add(o[0] + d.x * L * a + side.x * w * b, o[1] + d.y * L * a + side.y * w * b, o[2] + d.z * L * a + side.z * w * b + h * L, up.x, up.y, up.z, 0, 0, [tone, tone, tone * .95], occ * .5, 0, .010 + .012 * a, young + (a > .9 ? .12 : 0)));
    S.I.push(q[0], q[1], q[2], q[0], q[2], q[3]);
  }
  const blade = (x, y, z, dx, dy, dz, L, w, young, tone) => { const l = Math.hypot(dx, dy) || 1, sx = -dy / l * w, sy = dx / l * w, q = [[-.05, 0], [.45, 1], [1, 0], [.45, -1]].map(([a, b]) => S.add(x + dx * L * a + sx * b, y + dy * L * a + sy * b, z + dz * L * a, dx * .5, dy * .5, .8, 0, 0, [tone, tone, tone * .92], .05, 0, .012 + .02 * Math.max(a, 0), young)); S.I.push(q[0], q[1], q[2], q[0], q[2], q[3]); };
  for (let i = 0; style && i < (style === 1 ? 34 : 60); i++) {
    const s = clamp(.5 + (R() + R() - 1) * .30, .2, .8), [x, z] = at(s), y = (R() - .5) * 2.0, a = R() * TAU, lean = .25 + R() * .3;
    if (style === 2) { const L = .022 + R() * .03; blade(y, x, z - .055, Math.cos(a) * .2, Math.sin(a) * .2, 1, L + .03, .0035, .74, 1.25); continue; }
    const h = .035 + R() * .045, c = z - .01 + h; blade(y, x, z - .015, Math.cos(a) * .10, Math.sin(a) * .10, 1, h + .06, .0045, .95, 1.15); blade(y, x, c, Math.cos(a) * lean, Math.sin(a) * lean, 1, .050, .0075, 1, 1.34);
    for (const o of [1.9, 4.2]) blade(y, x, c - .008, Math.cos(a + o) * .85, Math.sin(a + o) * .85, .62, .058 + R() * .022, .015, 1, 1.12 + R() * .16);
  }
  return S.geometry();
}
// 两米一段的沟底：中间踩实发白、带脚印的土带，边上是落叶、割下来的干草、碎土块和几棵野草。aAux.w 分类：0 土带，.35 落叶和草茎，.6 土块，1 野草
function furrow(seed) {
  const S = new Soup(), R = rand(seed), one = [1, 1, 1], side = () => (R() < .5 ? -1 : 1) * (.30 - Math.abs(R() + R() - 1) * .17), pickOne = a => a[Math.floor(R() * a.length)], dim = (c, k) => c.map(q => q * k);
  for (let j = 0; j <= 4; j++) for (let i = 0; i <= 5; i++) S.add(-1.06 + i * .424, -.34 + j * .17, .010 - .012 * (1 - Math.abs(j - 2) / 2), 0, 0, 1, -1.06 + i * .424, -.34 + j * .17, one, .10 + .16 * Math.abs(j - 2) / 2, 0, 0, 0);
  for (let j = 0; j < 4; j++) for (let i = 0; i < 5; i++) { const a = j * 6 + i, b = a + 6; S.I.push(a, a + 1, b + 1, a, b + 1, b); }
  const flat = (x, y, z, a, L, w, tilt, c, kind) => { const cs = Math.cos(a), sn = Math.sin(a), q = [[-.5, 0, 0], [.05, .5, 1], [.5, 0, .4], [.05, -.5, .7]].map(([p, o, h]) => S.add(x + cs * L * p - sn * w * o, y + sn * L * p + cs * w * o, z + tilt * h, sn * .2, -cs * .2, 1, 0, 0, c, .12, 0, 0, kind)); S.I.push(q[0], q[3], q[2], q[0], q[2], q[1]); };
  for (let i = 0; i < 46; i++) { const L = .040 + R() * .042; flat((R() - .5) * 2, side(), .010 + R() * .010, R() * TAU, L, L * .46, R() * .016, dim(pickOne([[.215, .120, .048], [.300, .205, .085], [.130, .075, .036], [.165, .185, .055], [.340, .250, .120]]), .75 + R() * .5), .35); }
  for (let i = 0; i < 26; i++) flat((R() - .5) * 2, side(), .012 + R() * .012, (R() - .5) * 2.2, .08 + R() * .13, .0055, R() * .012, dim([.420, .330, .165], .7 + R() * .5), .35);
  for (let i = 0; i < 15; i++) { const x = (R() - .5) * 2, y = R() < .7 ? side() : (R() - .5) * .4, r = .010 + R() * R() * .034, a0 = R() * 6, c = dim([.150, .100, .056], .8 + R() * .5), top = S.add(x, y, r * 1.05, 0, 0, 1, 0, 0, dim(c, 1.25), 0, 0, 0, .6), rim = [0, 1, 2, 3, 4].map(k => { const a = a0 + k * TAU / 5, q = r * (.8 + R() * .5); return S.add(x + Math.cos(a) * q, y + Math.sin(a) * q, -.004, Math.cos(a), Math.sin(a), .5, 0, 0, c, .4, 0, 0, .6); }); for (let k = 0; k < 5; k++) S.I.push(top, rim[k], rim[(k + 1) % 5]); }
  for (let i = 0; i < 4; i++) { const x = (R() - .5) * 1.9, y = side() * 1.02, h = .05 + R() * .10; for (let k = 0; k < 6; k++) { const a = R() * TAU, l = .3 + R() * .6, L = h * (.7 + R() * .6), w = .004 + R() * .004, c = dim(pickOne([[.110, .250, .040], [.150, .300, .050], [.085, .200, .035]]), .8 + R() * .4), p = [[0, 1], [0, -1], [.55, .8], [.55, -.8], [1, 0]].map(([t, o]) => S.add(x + Math.cos(a) * l * L * t * t - Math.sin(a) * w * o, y + Math.sin(a) * l * L * t * t + Math.cos(a) * w * o, L * t, Math.cos(a) * .3, Math.sin(a) * .3, .9, 0, 0, dim(c, .6 + .5 * t), .3 * (1 - t), 0, .02 * t, 1)); S.I.push(p[0], p[1], p[3], p[0], p[3], p[2], p[2], p[3], p[4]); } }
  return S.geometry();
}

// ———————————————————————————————— 摆进世界 ————————————————————————————————
const LOAD = 1400, RUSH = 420, FINE = 130, SOLID = 64, FORGET = 170, CELL = 25; // 走多近开始铺、多近就一口气铺完、细垄画到多远、碰撞登记和收掉的距离、每片多大
export async function createTea(ctx) {
  const { scene, terrain, camera, colliders, interact, hero } = ctx, f = terrain.fuji, at = f?.late?.chaen; if (!at) return null;
  const cs = Math.cos(at.yaw), sn = Math.sin(at.yaw), X = (u, v) => at.x + u * cs - v * sn, Y = (u, v) => at.y + u * sn + v * cs, ground = f.height || terrain.height, H = (u, v) => ground(X(u, v), Y(u, v)), back = (x, y) => { const dx = x - at.x, dy = y - at.y; return [dx * cs + dy * sn, -dx * sn + dy * cs]; };
  const group = new THREE.Group(); group.name = '大淵笹場茶园'; scene.add(group);
  const inside = (x, y, m = 0) => { const [u, v] = back(x, y); return u > BOX[0] - m && u < BOX[1] + m && v > BOX[2] - m && v < BOX[3] + m; };
  // 看山的空地和茶席底下留着草：离草边多远，负的在草里
  const turf = (u, v) => Math.min(Math.hypot(u - ROOM.view[0], v - ROOM.view[1]) - ROOM.view[2] + .4, Math.hypot(u - ROOM.picnic[0], v - ROOM.picnic[1]) - ROOM.picnic[2] + .6);
  // 别处要问的两件事：草圈（fuji.js）和野树（fujitown.js）都别长进来
  f.lots?.push({ x: at.x, y: at.y, r: 100, at: (x, y) => inside(x, y, -.5) ? turf(...back(x, y)) < -.6 ? Infinity : NaN : null });
  f.noWild = (was => (x, y) => inside(x, y, 3) || !!was?.(x, y))(f.noWild);
  if (f.planted) TREES.forEach(([u, v, kind, h], i) => { const x = X(u, v), y = Y(u, v), key = Math.floor(x / 96) * 65536 + Math.floor(y / 96); if (!f.planted.has(key)) f.planted.set(key, []); f.planted.get(key).push({ kind, x, y, z: H(u, v) - .2, s: h / { spruce: 18, spruce2: 13.5, larch: 16.5, oak: 15, linden: 15.8, birch: 14 }[kind], yaw: i * 2.4 % TAU, tint: 1 + (i * .37 % 1 - .5) * .2 }); }); // 96 是 fujitown.js 的 TILE，树按这么大的格子生长

  const api = { group, at, people: () => [], chunks: [], ready: () => {}, update() {} }, pack = await loadPack('tea').catch(e => { console.warn('茶园的石垣、小屋没有载入，只铺茶垄：', e); return null; });
  const mat = materials(), chunks = new Map(), slot = (u, v) => { const i = Math.floor(u / CELL), j = Math.floor(v / CELL), k = i * 64 + j; if (!chunks.has(k)) { const cu = (i + .5) * CELL, cv = (j + .5) * CELL; chunks.set(k, { u: cu, v: cv, x: X(cu, cv), y: Y(cu, cv), z: H(cu, cv), pieces: [], tufts: [], furrows: [], boxes: [], made: null }); } return chunks.get(k); };
  let rowsN = 0, meters = 0; const lines = [];
  // 每条垄切成二十米一截，按中点归到各片；碰撞盒两米半一个，跟着地面高低走
  const plan = () => { rows().forEach((r, n) => {
    const S = [0], pts = r.p.map(([u, v], i) => { if (i) S.push(S[i - 1] + Math.hypot(u - r.p[i - 1][0], v - r.p[i - 1][1])); return { u, v, x: X(u, v), y: Y(u, v), z: H(u, v), s: 0 }; }); rowsN++; meters += r.len; lines.push({ block: r.block, pts });
    pts.forEach((p, i) => { const a = pts[Math.max(i - 1, 0)], b = pts[Math.min(i + 1, pts.length - 1)], l = Math.hypot(b.x - a.x, b.y - a.y) || 1; p.cs = (b.x - a.x) / l; p.sn = (b.y - a.y) / l; p.rise = (b.z - a.z) / l; p.s = S[i]; p.cut = plucked(p.u, p.v, n, S[i]); p.tilt = (ground(p.x - p.sn * .6, p.y + p.cs * .6) - ground(p.x + p.sn * .6, p.y - p.cs * .6)) / 1.2; });
    for (let i = 0; i < pts.length - 1; i += 16) { const e = Math.min(i + 16, pts.length - 1), m = pts[(i + e) >> 1]; slot(m.u, m.v).pieces.push({ pts: pts.slice(i, e + 1), ends: [i === 0, e === pts.length - 1], seed: n * 97 + i }); }
    for (let s = 1; s < r.len - .75; s += 2) { const i = clamp(Math.round(s / r.len * (pts.length - 1)), 0, pts.length - 1), p = pts[i], q = pts[Math.min(i + 1, pts.length - 1)], o = s - S[i]; slot(p.u, p.v).tufts.push({ x: p.x + p.cs * o, y: p.y + p.sn * o, z: p.z + p.rise * o, cs: p.cs, sn: p.sn, rise: p.rise, tilt: p.tilt, k: p.cut > .5 ? 4 : chance(n, i + 9) < .36 ? 3 : (n * 7 + i) % 3 }); }
    for (let i = 0; i < pts.length - 1; i += 2) { const a = pts[i], b = pts[Math.min(i + 2, pts.length - 1)], l = Math.hypot(b.x - a.x, b.y - a.y); slot(a.u, a.v).boxes.push({ c: [(a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2 + .20], h: [l / 2 + .06, .50, .60 + Math.abs(b.z - a.z) * .25], yaw: Math.atan2(b.y - a.y, b.x - a.x) }); }
  }); trench(); };
  // 沟段：每条垄两侧各找一遍，隔壁垄已经铺过的跳过；路上、石垣下、空地里不铺
  const trench = () => {
    const G = new Map(), D2 = new Map(), key = (x, y, c) => Math.floor(x / c) * 8192 + Math.floor(y / c), put = (m, x, y, c) => { const k = key(x, y, c); if (!m.has(k)) m.set(k, []); m.get(k).push([x, y]); }, close = (m, x, y, c, r) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const p of m.get(key(x + i * c, y + j * c, c)) || []) if (Math.hypot(p[0] - x, p[1] - y) < r) return true; return false; };
    for (const l of lines) l.pts.forEach((p, i) => { put(G, p.u, p.v, 1); const q = l.pts[i + 1]; if (q) put(G, (p.u + q.u) / 2, (p.v + q.v) / 2, 1); });
    for (const l of lines) { const L = l.pts.at(-1).s; for (const side of [1, -1]) for (let s = 1; s < L; s += 2) { const i = clamp(Math.round(s / L * (l.pts.length - 1)), 0, l.pts.length - 1), p = l.pts[i], o = s - p.s, x = p.x + p.cs * o - p.sn * GAP / 2 * side, y = p.y + p.sn * o + p.cs * GAP / 2 * side, [u, v] = back(x, y); if (close(G, u, v, 1, .70) || close(D2, u, v, 1.2, 1.05) || u < BOX[0] + 1 || u > BOX[1] - 1 || v < BOX[2] + 1 || v > BOX[3] - 1 || near.road(u, v).d < ROADW + .4 || near.wall(u, v).d < .7 || near.ditch(u, v).d < .8 || near.lane(u, v).d < .8 || Object.values(ROOM).some(([a, b, r]) => Math.hypot(u - a, v - b) < r - .2)) continue;
      put(D2, u, v, 1.2); slot(u, v).furrows.push({ x, y, z: ground(x, y) + .042, cs: p.cs, sn: p.sn, rise: (ground(x + p.cs * .9, y + p.sn * .9) - ground(x - p.cs * .9, y - p.sn * .9)) / 1.8, tilt: (ground(x - p.sn * .3, y + p.cs * .3) - ground(x + p.sn * .3, y - p.cs * .3)) / .6, k: Math.floor(chance(u, v) * 3) }); } }
  };
  const hush = o => { if (ctx.NO_MIRROR !== undefined) o.layers.set(ctx.NO_MIRROR); }; // 附近没有水面，不用进倒影
  const local = (c, p) => ({ x: p.x - c.x, y: p.y - c.y, z: p.z - c.z, cs: p.cs, sn: p.sn, tilt: clamp(p.tilt, -.6, .6), s: p.s, cut: p.cut });
  const mesh = (g, m, c, name) => { const o = new THREE.Mesh(g, m); o.name = name; if (c) o.position.set(c.x, c.y, c.z); o.matrixAutoUpdate = false; o.updateMatrix(); o.updateMatrixWorld(true); hush(o); group.add(o); ctx.warm?.add?.(o); return o; };
  function* raise() {
    plan(); yield;
    for (const c of chunks.values()) {
      if (!c.pieces.length) continue; const A = new Soup(), B = new Soup();
      for (const p of c.pieces) { const ring = p.pts.map(q => local(c, q)); lay(A, ring, PROFILE, 0, p.seed, p.ends); lay(B, ring.filter((_, i) => i % 4 === 0 || i === ring.length - 1), COARSE, 0, p.seed, [false, false]); }
      c.fine = mesh(A.geometry(), mat.fine, c, '茶垄'); c.coarse = mesh(B.geometry(), mat.coarse, c, '茶垄远'); c.fine.castShadow = true; c.fine.visible = false; yield;
    }
    yield* carpet(); lane(); yield; if (pack) { props(); yield; } pick();
  }
  // 地皮：和地形同一种剖分（六米一格切成四份，对角线从左下到右上），严丝合缝贴在上面三厘米
  function* carpet() {
    const g = f.cell / 4, R0 = 100, i0 = Math.floor((at.x - R0 - f.x0) / g), i1 = Math.ceil((at.x + R0 - f.x0) / g), j0 = Math.floor((at.y - R0 - f.y0) / g), j1 = Math.ceil((at.y + R0 - f.y0) / g), S = new Soup(), id = new Map(), base = H(0, 0);
    const edge = (x, y) => { const [u, v] = back(x, y), lawn = turf(u, v); return Math.min((Math.min(u - BOX[0], BOX[1] - u, v - BOX[2], BOX[3] - v) + 1.6) / 3.2, lawn / 1.8 + .5); };
    const dot = (i, j) => { const k = i * 1e5 + j; if (id.has(k)) return id.get(k); const x = f.x0 + i * g, y = f.y0 + j * g, [u, v] = back(x, y), e = edge(x, y), z = ground(x, y), nx = (ground(x - 2, y) - ground(x + 2, y)) / 4, ny = (ground(x, y - 2) - ground(x, y + 2)) / 4, bare = Math.min(near.road(u, v).d - ROADW, near.ditch(u, v).d - .5, near.lane(u, v).d - .5, ...Object.values(ROOM).map(([a, b, r]) => Math.hypot(u - a, v - b) - r)); const n = S.add(x - at.x, y - at.y, z - base + .03, nx, ny, 1, x, y, [1, 1, 1], bare > .4 ? .42 : .12, bare > .4 ? .25 : .10, 0, clamp(e, 0, 1)); id.set(k, n); return n; };
    for (let j = j0; j < j1; j++) { for (let i = i0; i < i1; i++) { if (edge(f.x0 + (i + .5) * g, f.y0 + (j + .5) * g) < -.15) continue; const a = dot(i, j), b = dot(i + 1, j), c = dot(i + 1, j + 1), d = dot(i, j + 1); S.I.push(a, b, c, a, c, d); } if (j % 24 === 0) yield; }
    const m = mesh(S.geometry(), mat.sheet, { x: at.x, y: at.y, z: base }, '茶园地皮'); m.renderOrder = 1; api.sheet = m;
  }
  // 农道：横着五格，每个点取周围最高的地面，不会被鼓起的地形顶穿；人踩的面照着它登记
  const top = (u, v) => { let z = -1e9; for (const [a, b] of [[0, 0], [.35, 0], [-.35, 0], [0, .35], [0, -.35]]) z = Math.max(z, H(u + a, v + b)); return z + .035; };
  let roadTri = null; const lane = () => {
    const C = ROAD.filter((p, i) => i % 2 === 0 && p[1] > BOX[2] - 1.2 && p[0] > BOX[0] - 1.2), N = normals(C), S = new Soup(), base = H(0, 0), W = [-1, -.62, -.2, .2, .62, 1], tri = []; let s = 0;
    C.forEach((p, i) => { if (i) s += Math.hypot(p[0] - C[i - 1][0], p[1] - C[i - 1][1]); for (const w of W) { const u = p[0] + N[i][0] * w * (ROADW + .12), v = p[1] + N[i][1] * w * (ROADW + .12); S.add(X(u, v) - at.x, Y(u, v) - at.y, top(u, v) - base + (Math.abs(w) < 1 ? .012 : -.05), 0, 0, 1, s, w * ROADW + 2, [1, 1, 1], .04, 0, 0, Math.abs(w) === 1 ? 1 : Math.abs(w) === .62 ? .62 : .10); } });
    for (let i = 0; i < C.length - 1; i++) for (let j = 0; j < 5; j++) { const a = i * 6 + j, b = a + 6; S.I.push(a, b, b + 1, a, b + 1, a + 1); }
    const g = S.geometry(); g.deleteAttribute('normal'); g.computeVertexNormals(); api.road = mesh(g, mat.road, { x: at.x, y: at.y, z: base }, '茶园农道'); const P = S.P; for (let k = 0; k < S.I.length; k++) { const o = S.I[k] * 3; tri.push(P[o] + at.x, P[o + 1] + at.y, P[o + 2] + base); } roadTri = tri;
  };

  // —— 小件 ——
  const Zup = new THREE.Vector3(0, 0, 1), stood = [], seats = []; let folk = [], rotor = null, whirl = 0, beat = 0;
  const props = () => {
    const O = pack.objects, M = (u, v, yaw, z = H(u, v), k = 1) => new THREE.Matrix4().compose(new THREE.Vector3(X(u, v), Y(u, v), z), new THREE.Quaternion().setFromAxisAngle(Zup, yaw + at.yaw), new THREE.Vector3(k, k, k));
    const swarm = (name, list, fade = 0) => { const o = O[name]; if (!o || !list.length) return; for (const p of o.parts) { const c = list.reduce((a, m) => a.add(new THREE.Vector3().setFromMatrixPosition(m)), new THREE.Vector3()).multiplyScalar(1 / list.length); const im = new THREE.InstancedMesh(p.geometry, p.material, list.length); im.name = '茶园/' + name; im.castShadow = true; list.forEach((m, i) => im.setMatrixAt(i, m)); im.computeBoundingSphere(); im.userData.far = fade; im.userData.c = c; group.add(im); stood.push(im); } };
    // 石垣：两米一块，顺着地面起伏错切，接头对得上
    const W = [[], [], []]; walls().forEach((w, i) => { const a = w.yaw + at.yaw, dx = Math.cos(w.yaw) * w.len / 2, dy = Math.sin(w.yaw) * w.len / 2, z0 = H(w.u - dx, w.v - dy), z1 = H(w.u + dx, w.v + dy), z = (z0 + z1) / 2, m = new THREE.Matrix4().makeBasis(new THREE.Vector3(Math.cos(a) * w.len / 2, Math.sin(a) * w.len / 2, (z1 - z0) / 2), new THREE.Vector3(-Math.sin(a), Math.cos(a), 0), Zup).setPosition(X(w.u, w.v), Y(w.u, w.v), z); W[i % 3].push(m);
      slot(w.u, w.v).boxes.push({ c: [X(w.u, w.v), Y(w.u, w.v), z + .05], h: [w.len / 2, .20, .50 + Math.abs(z1 - z0) * .3], yaw: a }); }); W.forEach((l, i) => swarm('WALL_' + i, l, 420));
    const one = (name, u, v, yaw, z) => { const o = O[name]; if (!o) return; const g = build(o, { keep: false }); g.applyMatrix4(M(u, v, yaw, z)); g.updateMatrixWorld(true); group.add(g); g.userData.far = 600; stood.push(g); const own = c => c.name.startsWith('COL_' + name + '_') || c.name.startsWith('WALK_' + name + '_'), b = M(u, v, yaw, z), q = new THREE.Vector3(), of = o.matrix.elements, to = (x, y, h) => q.set(x - of[12], y - of[13], h - of[14]).applyMatrix4(b);
      for (const c of pack.cols.filter(own)) { const p = to(...c.c); slot(u, v).boxes.push({ c: [p.x, p.y, p.z], h: c.h, yaw: c.yaw + yaw + at.yaw }); } for (const w of pack.walks.filter(own)) { const tri = []; for (let i = 0; i < w.tri.length; i += 3) { const p = to(w.tri[i], w.tri[i + 1], w.tri[i + 2]); tri.push(p.x, p.y, p.z); } (slot(u, v).tris ||= []).push(tri); }
      for (const k of pack.marks) { if (k.props?.of !== name) continue; const p = to(...k.p); if (k.kind === 'lantern') addLamp({ pos: p.clone(), reach: +k.props.reach || 6 }); else if (k.kind === 'seat') seats.push(interact.add({ label: '坐一会儿', pos: p.clone(), radius: 1.35, when: () => hero.state === 'ground', action: h => h.sit(p0(k, b, of).sub(new THREE.Vector3(0, 0, +k.props.high || .42)), k.yaw + yaw + at.yaw - Math.PI / 2) })); } };
    const p0 = (k, b, of) => new THREE.Vector3(k.p[0] - of[12], k.p[1] - of[13], k.p[2] - of[14]).applyMatrix4(b);
    const most = (u, v, w, d, yaw) => { let z = -1e9; for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) z = Math.max(z, H(u + a * w * Math.cos(yaw) - b * d * Math.sin(yaw), v + a * w * Math.sin(yaw) + b * d * Math.cos(yaw))); return z; };
    one('HUT', HUT.u, HUT.v, HUT.yaw, most(HUT.u, HUT.v, 2.3, 1.9, HUT.yaw) + .04); one('SEKI', PICNIC.u, PICNIC.v, PICNIC.yaw, most(PICNIC.u, PICNIC.v, 1.0, .7, PICNIC.yaw)); one('SIGN', SIGN.u, SIGN.v, SIGN.yaw);
    for (const k in YARD) one(k, ...YARD[k]);
    { const [u, v] = YARD.TAP; interact.add({ label: '拧开水龙头', pos: new THREE.Vector3(X(u, v), Y(u, v), H(u, v) + .75), radius: 1.5, when: () => hero.state === 'ground', action: h => { const p = new THREE.Vector3(X(u, v), Y(u, v), H(u, v) + .74), n = new THREE.Vector3(0, 0, 1), to = new THREE.Vector3(); h.act?.('touch', 1.8, p, () => ({ p, n, f: to.set(p.x - h.pos.x, p.y - h.pos.y, 0).normalize() })); ctx.say?.('山里引下来的水，冰得指尖发麻。', 4); } }); }
    // 防霜风扇：立在农道靠山一侧、石垣和头一排垄之间，不在看山的那条线上。冷天的夜里才转得快
    if (O.FAN) { const C = ROAD, i = C.reduce((b, p, k) => Math.abs(p[0] + 30) < Math.abs(C[b][0] + 30) ? k : b, 0), a = C[i - 1], b = C[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, u = C[i][0] - nx * 2.42, v = C[i][1] - ny * 2.42, yaw = Math.atan2(nx, -ny); one('FAN', u, v, yaw); api.fan = [u, v];
      if (O.BLADES) { const hub = new THREE.Group(); hub.applyMatrix4(M(u, v, yaw).multiply(new THREE.Matrix4().makeTranslation(0, 0, 6.10)).multiply(new THREE.Matrix4().makeRotationX(.14)).multiply(new THREE.Matrix4().makeTranslation(0, -.45, 0))); rotor = new THREE.Group(); rotor.add(build(O.BLADES, { keep: false })); hub.name = 'BLADES'; hub.add(rotor); hub.updateMatrixWorld(true); hub.userData.far = 600; group.add(hub); stood.push(hub); }
      interact.add({ label: '看防霜风扇', pos: new THREE.Vector3(X(u, v), Y(u, v), H(u, v) + 1.1), radius: 1.9, action: () => ctx.say?.('春天夜里怕霜，它把高处的暖空气往茶树上吹。自己带着柴油机，没拉电线。', 5) }); }
    // 垄头的标桩：靠路、靠小路的垄头隔四条立一根；喷灌头从垄里伸出来，隔二十来米一只
    const S2 = [[], []], heads = [], posts = lines.flatMap(l => l.pts); lines.forEach((l, n) => {
      for (const e of [0, 1]) { const p = e ? l.pts.at(-1) : l.pts[0], k = e ? 1 : -1, x = p.x + p.cs * k * .44, y = p.y + p.sn * k * .44, [u, v] = back(x, y), r = near.road(u, v).d, t = Math.min(r, near.lane(u, v).d, near.ditch(u, v).d); if ((n + e) % 5 || t > 4.5 || r < ROADW + .15 || near.wall(u, v).d < .45 || near.lane(u, v).d < .55 || near.ditch(u, v).d < .55 || u < BOX[0] + .5 || u > BOX[1] - .5 || posts.some(q => q !== p && Math.abs(q.x - x) < .72 && Math.abs(q.y - y) < .72 && Math.hypot(q.x - x, q.y - y) < .72)) continue; const yaw = Math.atan2(p.cs * k, -p.sn * k); S2[n % 2].push(M(u, v, yaw - at.yaw)); slot(u, v).boxes.push({ c: [x, y, H(u, v) + .3], h: [.04, .04, .5], yaw }); }
      if (n % 7 === 2) for (let i = 6 + n % 5; i < l.pts.length - 2; i += 17) { const p = l.pts[i]; if (Math.hypot(p.u - ROOM.view[0], p.v - ROOM.view[1]) > 13) heads.push(M(p.u, p.v, chance(n, i) * TAU)); } });
    swarm('STAKE_0', S2[0], 220); swarm('STAKE_1', S2[1], 220); swarm('SPRINK', heads, 220);
    interact.add({ label: '看木牌', pos: new THREE.Vector3(X(SIGN.u, SIGN.v), Y(SIGN.u, SIGN.v), H(SIGN.u, SIGN.v) + 1.2), radius: 1.8, action: () => ctx.say?.('「大淵笹場。这片茶园里一根电线杆也没有，请沿着沟走，别踩到茶树。」', 6) });
    // 采茶人：站在沟里，手边放着竹篓和剪子。位置从排好的垄里现找，垄形改了也不会站进茶树里
    const spot = (u, v) => { let best = null, far = 1e9; for (const l of lines) for (let i = 2; i < l.pts.length - 2; i++) { const p = l.pts[i], q = Math.hypot(p.u - u, p.v - v); if (q < far) { far = q; best = { p, a: Math.atan2(p.sn, p.cs) }; } } const { p, a } = best, k = GAP / 2; for (const s of [1, -1]) { const x = p.x - p.sn * k * s, y = p.y + p.cs * k * s, [a1, b1] = back(x, y); if (Math.min(near.road(a1, b1).d - ROADW, near.wall(a1, b1).d) > .5) return { x, y, z: ground(x, y), face: a - Math.PI / 2 * s, along: a, u: a1, v: b1 }; } return { x: p.x - p.sn * k, y: p.y + p.cs * k, z: p.z, face: a - Math.PI / 2, along: a, u: p.u, v: p.v }; };
    folk = CAST.map(([kind, clip, u, v, say]) => { const p = spot(u, v); return { kind, clip, x: p.x, y: p.y, z: p.z, yaw: p.face, say, spot: p }; });
    const by = (p, d, o = 0) => [p.x + Math.cos(p.along) * d - Math.sin(p.along) * o, p.y + Math.sin(p.along) * d + Math.cos(p.along) * o], thing = (name, x, y, yaw) => { const [u, v] = back(x, y); one(name, u, v, yaw - at.yaw); };
    folk.forEach(({ spot: p }, i) => { if (i === 2) return; thing('KAGO', ...by(p, .62, .06), i * 1.3); if (i < 2) thing('HASAMI', ...by(p, -.55), p.along + .3); });
    { const [u, v] = [PICNIC.u - 2.3, PICNIC.v + .9]; one('BAKO', u, v, .5); one('KAGO', u + .7, v - .5, 2.1); one('BAKO', HUT.u - 3.5, HUT.v - 2.9, .3); }
    folk.push({ kind: 'KimonoF', clip: 'sit', x: 0, y: 0, z: 0, yaw: 0, seat: 'SEKI', n: 0, say: ['「红毯子、红伞，再配一碗浓茶。山就在茶碗边上。」'] }, { kind: 'TouristM', clip: 'sit', x: 0, y: 0, z: 0, yaw: 0, seat: 'SEKI', n: 1, say: ['「照片里拍不出茶香，得自己来一趟。」'] });
    { const o = O.SEKI, L = pack.marks.filter(k => k.kind === 'guest' && k.props?.of === 'SEKI'), b = o && M(PICNIC.u, PICNIC.v, PICNIC.yaw, most(PICNIC.u, PICNIC.v, 1.0, .7, PICNIC.yaw)); folk = folk.filter(a => { if (!a.seat) return true; const k = L[a.n]; if (!k) return false; delete a.seat; delete a.n; const p = p0(k, b, o.matrix.elements); Object.assign(a, { x: p.x, y: p.y, z: p.z - .42, yaw: k.yaw + PICNIC.yaw + at.yaw - Math.PI / 2 }); return true; }); }
    api.people = () => Math.hypot(hero.pos.x - at.x, hero.pos.y - at.y) < 320 ? folk : []; ctx.town?.folk?.guests?.set('tea', api.people);
  };
  // 伸手掐一片茶芽，每季说的话不一样。整片茶园都能掐会满屏提示，只挑四处
  const pick = () => { for (const [u, v] of [[50, -42], [60, -14], [-20, 0], [-2, 36]]) { const l = lines.reduce((a, r) => { const p = r.pts[r.pts.length >> 1]; const q = r.pts.reduce((m, e) => Math.min(m, Math.hypot(e.u - u, e.v - v)), 1e9); return q < a[0] ? [q, r] : a; }, [1e9, null])[1], p = l?.pts.reduce((a, e) => Math.hypot(e.u - u, e.v - v) < Math.hypot(a.u - u, a.v - v) ? e : a); if (!p) continue; const pos = new THREE.Vector3(p.x, p.y, p.z + TALL); interact.add({ label: '掐一片茶芽', pos, radius: 1.5, when: () => hero.state === 'ground', action: h => { /* 手落在自己这一侧的垄肩上 */ const side = (h.pos.x - p.x) * -p.sn + (h.pos.y - p.y) * p.cs > 0 ? 1 : -1, tip = new THREE.Vector3(p.x - p.sn * .33 * side, p.y + p.cs * .33 * side, p.z + .82), n = new THREE.Vector3(-p.sn * side * .5, p.cs * side * .5, .85).normalize(), to = new THREE.Vector3(); h.act?.('touch', 2.2, tip, () => ({ p: tip, n, f: to.set(tip.x - h.pos.x, tip.y - h.pos.y, 0).normalize() })); ctx.say?.({ spring: '嫩芽一掐就断，指尖留着一股青草香。', summer: '二茬的叶子厚一些，揉开了有点涩。', autumn: '秋天的茶叶沉，垄边开着几朵小白花。', winter: '叶子硬邦邦的，正攒着劲等春天。' }[season.id], 4); } }); } };

  // —— 嫩叶：只有二十来米，走动一米半才重排一次 ——
  const MAX = 360, kinds = [0, 1, 2, 3, 4, 5, 6, 7].map(i => { const m = new THREE.InstancedMesh(i < 5 ? tuft(41 + i * 17, [0, 0, 0, 1, 2][i]) : furrow(7 + i * 31), i < 5 ? mat.leaf : mat.furrow, MAX); m.name = i < 5 ? '茶芽' : '茶沟'; if (i > 4) m.receiveShadow = true; m.count = 0; m.visible = false; m.frustumCulled = false; hush(m); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); group.add(m); return m; }), last = new THREE.Vector3(1e9, 0, 0), look = new THREE.Vector3(), seen = new THREE.Vector3(1, 0, 0), m4 = new THREE.Matrix4();
  const dress = e => { const n = kinds.map(() => 0), fresh = season.id === 'spring' || season.id === 'summer'; // 秋冬没有新芽，那几段换回普通的
    const lay1 = (t, k, tilt, far) => { const dx = t.x - e.x, dy = t.y - e.y, dz = t.z - e.z, d = dx * dx + dy * dy + dz * dz; if (d > far * far || n[k] >= MAX || d > 25 && dx * look.x + dy * look.y < -.35 * Math.sqrt(d)) return; m4.set(t.cs, -t.sn, 0, t.x, t.sn, t.cs, 0, t.y, t.rise, tilt, 1, t.z, 0, 0, 0, 1); kinds[k].setMatrixAt(n[k]++, m4); };
    for (const c of chunks.values()) { if (Math.hypot(c.x - e.x, c.y - e.y) > 23 + CELL) continue; for (const t of c.tufts) lay1(t, t.k === 3 && !fresh ? 0 : t.k, clamp(t.tilt, -.6, .6) * .55, 23.5); for (const t of c.furrows) lay1(t, 5 + t.k, t.tilt, 21); } kinds.forEach((m, i) => { m.count = n[i]; m.visible = n[i] > 0; if (n[i]) { m.instanceMatrix.clearUpdateRanges(); m.instanceMatrix.addUpdateRange(0, n[i] * 16); m.instanceMatrix.needsUpdate = true; } }); };
  const solids = p => { for (const c of chunks.values()) { const d = Math.hypot(c.x - p.x, c.y - p.y); if (c.made && d > FORGET) { colliders.remove(c.made.s, c.made.t); c.made = null; } else if (!c.made && d < SOLID && (c.boxes.length || c.tris)) c.made = { s: c.boxes.map(b => colliders.addBox(b)), t: (c.tris || []).flatMap(t => colliders.addWalk({ tri: t })) }; } };
  // 着色器开场前先编好：茶园要走近了才铺，先拿一小块代替
  { const S = new Soup(); for (const [x, y] of [[0, 0], [1, 0], [0, 1]]) S.add(x, y, 0, 0, 0, 1, x, y, [1, 1, 1], 0, 0, 0, 1); S.I.push(0, 1, 2); const g = S.geometry(); for (const k of ['fine', 'coarse', 'sheet', 'road']) { const o = new THREE.Mesh(g, mat[k]); hush(o); ctx.warm?.alt?.(o, mat[k]); } if (pack) { const had = new Set(); for (const o of Object.values(pack.objects)) for (const p of o.parts) { const wall = o.name.startsWith('WALL_'), k = p.mat + wall; if (had.has(k)) continue; had.add(k); ctx.warm?.alt?.(wall ? new THREE.InstancedMesh(p.geometry, p.material, 1) : new THREE.Mesh(p.geometry, p.material), p.material); } } }
  let job = null, done = false, tick = 0, roadOn = null, dressed = '';
  const go = ms => { job ||= raise(); const t0 = performance.now(); try { while (!done) { if (job.next().done) done = true; if (performance.now() - t0 > ms) return; } } catch (e) { done = true; api.bad = e; console.warn('茶园没有铺完：', e); } };
  return Object.assign(api, { chunks, lines, stats: () => ({ rows: rowsN, meters: Math.round(meters), chunks: chunks.size, boxes: [...chunks.values()].reduce((a, c) => a + c.boxes.length, 0), tufts: [...chunks.values()].reduce((a, c) => a + c.tufts.length, 0), fine: [...chunks.values()].reduce((a, c) => a + (c.fine ? c.fine.geometry.index.count / 3 : 0), 0), coarse: [...chunks.values()].reduce((a, c) => a + (c.coarse ? c.coarse.geometry.index.count / 3 : 0), 0) }), finish: () => go(1e9),
    update() {
      const e = camera.position, D = Math.hypot(e.x - at.x, e.y - at.y, (e.z - at.z) * .7); group.visible = D < 2750; if (!done && D < LOAD) go(D < RUSH ? 1e9 : 3); if (!group.visible || !job) return;
      for (const c of chunks.values()) { if (!c.fine) continue; const d = Math.hypot(c.x - e.x, c.y - e.y, c.z - e.z), on = d < FINE + (c.fine.visible ? 8 : 0); c.fine.visible = on; c.coarse.visible = !on && d < 430; }
      for (const o of stood) o.visible = D < o.userData.far + 80; if (api.road) api.road.visible = D < 900;
      if (rotor && D < 420) { const now = performance.now(), dt = Math.min((now - beat) / 1000, .1), cold = (season.id === 'spring' || season.id === 'winter') && light.wbNight.value > .5; beat = now; whirl += ((cold ? 10 : .5) - whirl) * Math.min(1, dt * .5); rotor.rotation.y += whirl * dt; }
      camera.getWorldDirection(look).setZ(0).normalize(); if (D < 150 && done) { if (last.distanceTo(e) > 1.5 || seen.dot(look) < .94 || dressed !== season.id) { dressed = season.id; last.copy(e); seen.copy(look); dress(e); } } else if (kinds[0].count) { last.set(1e9, 0, 0); for (const m of kinds) { m.count = 0; m.visible = false; } }
      if (tick++ % 12 === 0 && done) { const p = hero.pos, h = Math.hypot(p.x - at.x, p.y - at.y); if (h < 360 || roadOn) solids(p); if (roadTri && !roadOn && h < 220) roadOn = colliders.addWalk({ tri: roadTri }); else if (roadOn && h > 340) { colliders.remove([], roadOn); roadOn = null; } }
    } });
}
// 能直接去的地点：站在山脊下端的草地上，正对着山；开场镜头抬高一点，看得见沟里的人和左边的山坳
export function teaSpot(f) {
  const s = f?.late?.chaen; if (!s) return null; const c = Math.cos(s.yaw), n = Math.sin(s.yaw), at = (u, v, up) => { const x = s.x + u * c - v * n, y = s.y + u * n + v * c; return [x, y, f.height(x, y) + up]; }, p = at(49.5, -51, 0);
  return { id: 'chaen', name: '大淵笹場', note: '没有一根电线杆的茶园', x: p[0], y: p[1], z: undefined, yaw: s.yaw + Math.PI / 2, intro: { eye: at(50.2, -47.4, 2.7), look: at(45.5, 60, 4), fov: 41 } };
}
