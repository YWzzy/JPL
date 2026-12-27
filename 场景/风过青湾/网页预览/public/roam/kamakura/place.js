// 镰仓在大地图上的位置、地形和屏障的形状。只有算式，不碰画面。
// 大地图是真实距离的 1:4（250 米合 1 公里），高度 1 米合 0.28 米；镰仓高校前道口按经纬度落在这里，富士山就在它该在的方向上（方位 274.9°）。
// 道口周围是 1:1 的，本地坐标 (u, v, w)：u 沿铁轨向西，v 朝海（南偏西 7.7°），w 从轨面往上。海面和大地图同一个，都是 z = 0。
import * as THREE from 'three';
import { get } from '../../bin.js';

export const O = { x: 23125.3, y: 6903.0, z: 10.2 }, UX = [-.9770, -.2130], UY = [.2130, -.9770], YAW = Math.atan2(UX[1], UX[0]);
export const toLocal = (x, y) => { const a = x - O.x, b = y - O.y; return [a * UX[0] + b * UX[1], a * UY[0] + b * UY[1]]; };
export const toWorld = (u, v) => [O.x + u * UX[0] + v * UY[0], O.y + u * UX[1] + v * UY[1]];
export const yawOf = a => a + YAW; // 本地朝向（0 = 向西）→ 世界朝向
export const placed = (g, u = 0, v = 0, w = 0, turn = 0) => { const [x, y] = toWorld(u, v); g.position.set(x, y, O.z + w); g.rotation.z = YAW + turn; return g; };
// 经纬度 → 世界坐标，和 scripts/m5_fuji.py 的 world 同一式
const E0 = 138.7275, N0 = 35.36056, KE = 111.32 * Math.cos(35.4 * Math.PI / 180), KN = 110.95, C = Math.cos(Math.PI / 9), S = Math.sin(Math.PI / 9);
export const geo = (lat, lon) => { const e = (lon - E0) * KE, n = (lat - N0) * KN; return [6100 + 250 * (e * C - n * S), 2300 + 250 * (e * S + n * C)]; };

const lerp = THREE.MathUtils.lerp, smooth = THREE.MathUtils.smoothstep, clamp = THREE.MathUtils.clamp;
const hash = (i, j) => { let h = Math.imul(i, 374761393) + Math.imul(j, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967295; };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b); return lerp(lerp(hash(i, j), hash(i + 1, j), u), lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v); };
const steps = (x, X, Y) => { if (x <= X[0]) return Y[0]; for (let i = 1; i < X.length; i++) if (x < X[i]) return lerp(Y[i - 1], Y[i], (x - X[i - 1]) / (X[i] - X[i - 1])); return Y.at(-1); };

// 道口 → 行合桥的走向表和高程（scripts/route.py 导出，数据来自国土地理院），每 4 米一行：134 号中心、车道半宽、路面高、海堤、水边线、堤脚高、铁轨、轨面高
const R = await get('route.json', new URL('../../assets/kamakura/', import.meta.url)).then(r => r.json());
export const WAY = { u0: R.u0, s: R.s, n: R.t.length, data: Float32Array.from({ length: R.t.length * 8 }, (_, i) => R.t[i % (R.t.length * 4) / 4 | 0][(i / (R.t.length * 4) | 0) * 4 + i % 4]) }; // 两行 RGBA，着色器里也查它
export const way = u => { const x = clamp((u - R.u0) / R.s, 0, R.t.length - 1.001), i = x | 0, k = x - i, a = R.t[i], b = R.t[i + 1], q = c => a[c] + (b[c] - a[c]) * k; return { c: q(0), hw: q(1), z: q(2), wall: q(3), shore: q(4), foot: q(5), rail: q(6), railz: q(7) }; };
export const BUILT = R.foot; // 真实建筑轮廓：u, v, 宽, 深, 朝向, 种类
const table = (g, u, v) => { const x = clamp((u - g.u0) / g.s, 0, g.nu - 1.001), y = clamp((v - g.v0) / g.s, 0, g.nv - 1.001), i = x | 0, j = y | 0, a = x - i, b = y - j, o = j * g.nu + i, q = k => g.z[k] < -900 ? -95 : g.z[k]; return ((q(o) * (1 - a) + q(o + 1) * a) * (1 - b) + (q(o + g.nu) * (1 - a) + q(o + g.nu + 1) * a) * b) / 10; };

// 六段街区，从道口往东排到行合桥；各自一份资产，走近了才下载
export const SEGS = [{ id: 'a', name: '高校前道口' }, { id: 'c', name: '沿线一' }, { id: 'd', name: '沿线二' }, { id: 'e', name: '沿线三' }, { id: 'f', name: '沿线四' }, { id: 'b', name: '七里滨' }];
// 屏障：一条沿着 134 号的长泡泡，两头是半个椭球，中间跟着路往海边拐。shell < 0 在里面
export const CAP = { u: [-800, 5], v: [40, 25], bend: [-560, -400], r: [80, 97, 62], w: -8 };
const axis = u => { const a = clamp(u, ...CAP.u); return [a, lerp(...CAP.v, smooth(a, ...CAP.bend)), CAP.w]; };
export const shell = (u, v, w) => { const a = axis(u); return Math.hypot((u - a[0]) / CAP.r[0], (v - a[1]) / CAP.r[1], (w - a[2]) / CAP.r[2]) - 1; };
export const capGLSL = `float kmShell(vec3 l) { float a = clamp(l.x, ${CAP.u.map(x => x.toFixed(1))}); return length((l - vec3(a, mix(${CAP.v.map(x => x.toFixed(1))}, smoothstep(${CAP.bend.map(x => x.toFixed(1))}, a)), ${CAP.w.toFixed(1)})) / vec3(${CAP.r.map(x => x.toFixed(1))})) - 1.0; }`;
// 从泡泡的中轴往 (u, v, w) 看过去，壳上的那一点
export const onShell = (u, v, w) => { const a = axis(u), k = 1 / (shell(u, v, w) + 1); return [0, 1, 2].map(i => a[i] + ([u, v, w][i] - a[i]) * k); };
export function bubble() { // 壳的网格：一圈一圈扫过去
  const P = [], I = [], A = 72, L = [], T = 1.95; for (let i = 0; i <= 20; i++) L.push([CAP.u[1], Math.cos(i / 20 * Math.PI / 2)]); for (let i = 1; i < 60; i++) L.push([lerp(CAP.u[1], CAP.u[0], i / 60), 0]); for (let i = 0; i <= 20; i++) L.push([CAP.u[0], -Math.sin(i / 20 * Math.PI / 2)]);
  L.forEach(([a, x], j) => { const c = axis(a), q = Math.sqrt(1 - x * x); for (let i = 0; i <= A; i++) { const t = (i / A * 2 - 1) * T; P.push(a + x * CAP.r[0], c[1] + CAP.r[1] * q * Math.sin(t), c[2] + CAP.r[2] * q * Math.cos(t)); if (i && j) { const o = j * (A + 1) + i; I.push(o - A - 2, o - A - 1, o, o - A - 2, o, o - 1); } } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
}

// 没有单独模型的地方：沙滩、海堤、134 号照着走向表延过去，陆地一侧用实测高程，再远是随手起伏的坡
export const shore = (u, v) => {
  const a = way(u); if (v >= a.wall - .2) { const t = (v - a.wall) / (a.shore - a.wall); return v < a.wall + .5 ? lerp(a.z + .1, a.foot, smooth(v, a.wall - .2, a.wall + .5)) : t < 1 ? a.foot + (-10.1 - a.foot) * steps(t, [0, .06, .56, .93, 1], [0, 0, .286, .905, 1]) : -10.1 - Math.min((v - a.shore) * .055, 14); }
  const t = -v - 3, n = noise(u / 90 + 7, v / 90) * .6 + noise(u / 31, v / 31 + 5) * .4, hill = t < 0 ? 0 : smooth(t, 0, 34) * (5 + 9 * n) + smooth(t, 34, 330) * (16 + 26 * n), N = R.near, W = R.wide;
  const known = smooth(Math.min(u - W.u0, W.u0 + (W.nu - 1) * W.s - u, v - W.v0), 0, 160), fine = smooth(Math.min(u - N.u0, N.u0 + (N.nu - 1) * N.s - u, v - N.v0), 0, 24);
  let z = hill; if (known > 0) { z = table(W, u, v); if (fine > 0) z = lerp(z, table(N, u, v), fine); z = lerp(hill, z, known); }
  z = lerp(z, a.railz - .34, 1 - smooth(Math.abs(v - a.rail), 2.6, 5)); return lerp(z, a.z, smooth(v, a.c - a.hw - 7, a.c - a.hw - 3.2));
};

const GRIDS = []; // 两片街区量出来的高度格子（资产包里的 height_*.bin）；没到之前先用算式
export const addGrid = g => { GRIDS.push(g); };
const gridAt = (H, u, v, d = H.d) => { const { x0, y0, cell, nx, ny } = H, x = clamp((u - x0) / cell, 0, nx - 1.001), y = clamp((v - y0) / cell, 0, ny - 1.001), i = x | 0, j = y | 0, a = x - i, b = y - j, o = j * nx + i; return (d[o] * (1 - a) + d[o + 1] * a) * (1 - b) + (d[o + nx] * (1 - a) + d[o + nx + 1] * a) * b; };
const out = (H, u, v) => { const { x0, y0, cell, nx, ny } = H; return Math.max(x0 - u, u - x0 - (nx - 1) * cell, y0 - v, v - y0 - (ny - 1) * cell); };
export const drawn = (u, v) => { for (const H of GRIDS) if (out(H, u, v) <= 0) return gridAt(H, u, v, H.low); return land(u, v); }; // 画出来的地面：有单独模型的地方压在底下
export const land = (u, v) => { let best = null, d = 1e9; for (const H of GRIDS) { const q = out(H, u, v); if (q < d) { d = q; best = H; } } if (!best) return shore(u, v); return d <= 0 ? gridAt(best, u, v) : lerp(gridAt(best, u, v), shore(u, v), smooth(d, 0, v > way(u).c ? 6 : 30)); };

// 相模湾的岸线（真实经纬度，从伊东绕到三浦）。大地图东边原先是一片陆地，照它挖成海
const COAST = [[34.97, 139.10], [35.095, 139.078], [35.15, 139.14], [35.245, 139.155], [35.275, 139.21], [35.305, 139.315], [35.318, 139.35], [35.315, 139.405], [35.318, 139.45], [35.309, 139.482], [35.3072, 139.493], [35.30635, 139.5021], [35.3045, 139.512], [35.3015, 139.525], [35.309, 139.545], [35.3025, 139.555], [35.293, 139.575], [35.265, 139.572], [35.195, 139.60], [35.13, 139.615], [34.6, 139.8], [34.6, 139.05]].map(p => geo(...p));
export const EAST = 14300; // 大地图精细部分的东边
export function bay(x, y) { // 离岸多远（世界米），海里为正
  let d = 1e12, inn = false; for (let i = 0, j = COAST.length - 1; i < COAST.length; j = i++) {
    const [ax, ay] = COAST[j], [bx, by] = COAST[i], ex = bx - ax, ey = by - ay, t = clamp(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1), qx = x - ax - ex * t, qy = y - ay - ey * t; d = Math.min(d, qx * qx + qy * qy);
    if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) inn = !inn;
  } return Math.sqrt(d) * (inn ? 1 : -1);
}

// 白天也开着灯的店：店堂的中心和半边长（本地坐标）
export const SHOPS = [{ c: [-796.6, 21.7, -1.5], h: [8.4, 5.7, 1.62] }];

// 接进地形：之后走路、飞、游泳、镜头、雨雪都认得这里
export const NEAR = 1420, MID_U = -390, EDGE = 1340; // 外圈以路的中段为圆心
// 东边的地形：原来这里是随手堆的假山，会把富士山挡住。换成真实的山：纬度、经度、海拔（米）、铺开多远（公里）
const HILLS = [[35.487, 139.163, 1673, 9.5], [35.44, 139.23, 1252, 6], [35.52, 139.10, 1400, 8], [35.233, 139.021, 1438, 7.5], [35.29, 139.03, 1212, 5], [35.33, 139.29, 181, 3.4], [35.345, 139.545, 159, 2.6], [35.325, 139.575, 120, 2.2], [35.312, 139.51, 70, .75], [35.303, 139.527, 92, .5], [35.24, 139.63, 241, 4.2], [35.18, 139.64, 100, 5], [35.41, 139.58, 80, 6], [35.60, 139.25, 599, 8]].map(([a, b, h, r]) => [...geo(a, b), h * .28, r * 250]);
export const real = (x, y) => { let z = 3.2 + 3.4 * noise(x / 900, y / 900); for (const [a, b, h, r] of HILLS) { const q = ((x - a) ** 2 + (y - b) ** 2) / (r * r); if (q < 9) z += h * Math.exp(-q) * (.62 + .55 * noise(x / 420 + 3, y / 420) + .22 * (noise(x / 150, y / 150 + 9) - .5)); } return z; };
export function open(terrain, fuji) {
  const far = fuji.far, { x, y, cell, n } = far; // 远处的粗格子：湾里压到海面以下，岸边留一点高度
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const px = x + i * cell, py = y + j * cell; if (px < EAST - 100) continue; const d = bay(px, py), o = j * n + i, e = smooth(px, EAST, EAST + 1700); let z = lerp(far.H[o], real(px, py), e); if (d > -420) z = d > 0 ? lerp(z, -5 - Math.min(d * .03, 34), Math.max(e, smooth(d, 0, 300))) : lerp(z, lerp(2.5, z, smooth(-d, 0, 420)), e); far.H[o] = z; }
  const shown = Float32Array.from(far.H), farAt = far.height; far.shown = shown; // 画出来的远地形：镰仓近旁压到底下，由外圈那张细的来画
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const [u, v] = toLocal(x + i * cell, y + j * cell); if (Math.hypot(u - MID_U, v) < NEAR - 60) shown[j * n + i] = Math.min(shown[j * n + i], -60); }
  const old = { height: terrain.height, water: terrain.water, normal: terrain.normal, green: terrain.green }, MID = toWorld(MID_U, 0), near = (px, py) => Math.abs(px - MID[0]) < NEAR && Math.abs(py - MID[1]) < NEAR;
  const height = (px, py) => { const [u, v] = toLocal(px, py), r = Math.hypot(u - MID_U, v), k = smooth(r, 860, 1290); if (k >= 1) return old.height(px, py); const f = old.height(px, py), g = O.z + land(u, v); const a = way(u); return lerp(g, v > a.shore ? Math.min(f, -12) : v > a.wall ? g : lerp(Math.max(f, 6), g, smooth(v, a.wall - 73, a.wall)), k); }; // 两头照着这条海岸线过渡，不凹进去
  terrain.height = (px, py) => near(px, py) ? height(px, py) : old.height(px, py);
  terrain.water = (px, py) => px > EAST ? terrain.height(px, py) < 0 ? 0 : terrain.NONE : old.water(px, py);
  terrain.normal = (px, py, o) => { if (!near(px, py)) return old.normal(px, py, o); const e = .3; return o.set((height(px - e, py) - height(px + e, py)) / (2 * e), (height(px, py - e) - height(px, py + e)) / (2 * e), 1).normalize(); };
  terrain.green = (px, py) => near(px, py) ? 0 : old.green(px, py);
  terrain.lanes = [{ a: [EAST - 1200, 4600], b: [O.x, O.y], r: 1500 }]; // 飞过去的走廊，body.js 的边界认它
  return { near, height };
}
