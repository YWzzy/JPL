import * as THREE from 'three';
import { ground, groundGLSL } from './ground.js';
import { bindLight, lightGLSL } from './light.js';
import { siteGLSL, bloomGLSL } from './land.js';
import { tile } from './paint.js';
import { loadTile, meanColor } from '../flora.js';
import { fetchBin, get } from '../bin.js';
import { approaches, makeMounds } from './mounds.js';
import { bind as bindReal, skyGLSL } from './kamakura/look.js';

// 富士山及周边的地形：接在旧地图东北，隔着一片海湾。数据由 scripts/m5_fuji.py 生成（assets/fuji/）。
// 这里做三件事：把 terrain 的高度、水面、坡向扩到新区域（走路、飞行、倒影、碰撞都读它，不用各自改）；画山和原野；画湖。
// 塔、城镇、树在 fujitown.js。坐标与旧地图相同：米，Z 朝上。
const base = new URL('../assets/fuji/', import.meta.url), CHUNK = 64, clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep;
export const inBox = (f, x, y, m = 0) => x >= f.x0 - m && y >= f.y0 - m && x <= f.x0 + f.size + m && y <= f.y0 + f.size + m;

export async function loadFuji({ terrain, site, world }) {
  const doc = await get('fuji.json', base).then(r => r.json()), { n, cell, x0, y0, zmin, zmax } = doc;
  const [hb, cb, fb] = await Promise.all([fetchBin(doc.height, base), fetchBin(doc.cover, base), fetchBin(doc.far.file, base)]);
  const q = new Uint16Array(hb), H = new Float32Array(n * n), k = (zmax - zmin) / 65535; for (let i = 0; i < H.length; i++) H[i] = zmin + q[i] * k;
  const cover = new Uint8Array(cb), f = { ...doc, H, coverData: cover, size: cell * (n - 1) };
  await import('./ginzan.js').then(m => m.carve(f)).catch(e => console.warn('银山温泉的山谷没有刻出来：', e)); // 要赶在高度图算坡度、传显卡之前
  // 高度：和画出来的三角面同一种剖分（对角线从左下到右上），脚底才不会悬空或陷进去
  // 自带地面、往下挖过的景点（池子、冰穴）：场地里的地形一律当作在最底下，免得边上的斜坡伸进洞里
  const pits = Object.values(doc.sights || {}).filter(s => s.dig).map(s => ({ ...s, c: Math.cos(s.yaw), n: Math.sin(s.yaw), r: Math.max(...s.box.map(Math.abs)) * 1.5, low: s.z - s.dig })), sunk = (x, y) => { for (const s of pits) { const dx = x - s.x, dy = y - s.y; if (Math.abs(dx) > s.r || Math.abs(dy) > s.r) continue; const u = dx * s.c + dy * s.n, v = -dx * s.n + dy * s.c, b = s.box; if (u > b[0] + .5 && u < b[1] - .5 && v > b[2] + .5 && v < b[3] - .5) return s.low; } return Infinity; };
  let mounds = null; // 隧道口背后的土丘，等路网齐了再算
  const bare = (x, y) => Math.min(sunk(x, y), ground(x, y)), height = (x, y) => { const g = bare(x, y); return mounds && !mounds.inside(x, y) ? mounds.raise(x, y, g) : g; }, ground = (x, y) => {
    const gx = clamp((x - x0) / cell, 0, n - 1.001), gy = clamp((y - y0) / cell, 0, n - 1.001), i = gx | 0, j = gy | 0, u = gx - i, v = gy - j, o = j * n + i, a = H[o], d = H[o + n + 1];
    return u >= v ? a + (H[o + 1] - a) * u + (d - H[o + 1]) * v : a + (d - H[o + n]) * u + (H[o + n] - a) * v;
  };
  if (doc.tunnels?.length) approaches(f, bare);
  // 湖面：从湖岸一圈低于水面的格子往里漫（湖心可能是半岛），漫到岸坎为止。记下每一格属于哪个湖
  const lakeOf = new Uint8Array(n * n);
  doc.lakes.forEach((L, id) => {
    const todo = L.shape.map(p => Math.round((p[1] - y0) / cell) * n + Math.round((p[0] - x0) / cell)).filter(o => H[o] < L.level); for (const o of todo) lakeOf[o] = id + 1;
    while (todo.length) { const o = todo.pop(); for (const s of [1, -1, n, -n]) { const p = o + s, px = x0 + p % n * cell, py = y0 + Math.floor(p / n) * cell; if (!lakeOf[p] && H[p] < L.level + .1 && px > L.box[0] - 20 && px < L.box[2] + 20 && py > L.box[1] - 20 && py < L.box[3] + 20) { lakeOf[p] = id + 1; todo.push(p); } } }
  });
  const NONE = terrain.NONE, water = (x, y) => {
    const gx = clamp((x - x0) / cell, 0, n - 1.001), gy = clamp((y - y0) / cell, 0, n - 1.001), i = gx | 0, j = gy | 0, o = j * n + i, id = lakeOf[o] || lakeOf[o + 1] || lakeOf[o + n] || lakeOf[o + n + 1];
    if (id) { const w = doc.lakes[id - 1].level; return height(x, y) < w ? w : NONE; } return height(x, y) < 0 ? 0 : NONE;
  };
  const at = (x, y, c) => { const m = n - 1, i = clamp(Math.floor((x - x0) / f.size * m), 0, m - 1), j = clamp(Math.floor((y - y0) / f.size * m), 0, m - 1); return cover[(j * m + i) * 4 + c] / 255; };
  Object.assign(f, { height, water, cover: at, urban: (x, y) => height(x, y) < 1300 * doc.zs ? at(x, y, 0) : 0, inside: (x, y, m) => inBox(f, x, y, m) });

  // —— 接到旧地形上 ——
  const old = { height: terrain.height, water: terrain.water, green: terrain.green }, far = farGrid(doc, fb, zmin, k);
  terrain.height = (x, y) => f.inside(x, y) ? height(x, y) : Math.abs(x) < 5199 && Math.abs(y) < 5199 ? old.height(x, y) : far.height(x, y);
  terrain.water = (x, y) => f.inside(x, y) ? water(x, y) : old.water(x, y);
  terrain.green = (x, y) => f.inside(x, y) ? (at(x, y, 0) > .42 || at(x, y, 1) > .6 || at(x, y, 2) > .5 ? 0 : .2) : old.green(x, y);
  const normal = terrain.normal; terrain.normal = (x, y, out) => { if (!f.inside(x, y)) return normal(x, y, out); const e = 3; return out.set((height(x - e, y) - height(x + e, y)) / (2 * e), (height(x, y - e) - height(x, y + e)) / (2 * e), 1).normalize(); };
  terrain.fuji = f; f.far = far;
  // 旧外圈低模里被新地形盖住的那一角不画
  const outer = world.children.find(m => m.name === 'TER_Outer'); if (outer) { const g = outer.geometry, p = g.attributes.position.array, idx = g.index.array, keep = []; for (let t = 0; t < idx.length; t += 3) { const x = (p[idx[t] * 3] + p[idx[t + 1] * 3] + p[idx[t + 2] * 3]) / 3, y = (p[idx[t] * 3 + 1] + p[idx[t + 1] * 3 + 1] + p[idx[t + 2] * 3 + 1]) / 3; if (!f.inside(x, y)) keep.push(idx[t], idx[t + 1], idx[t + 2]); } g.setIndex(new THREE.BufferAttribute(new idx.constructor(keep), 1)); }

  // —— 显卡用的图 ——
  const hTex = new THREE.DataTexture(H, n, n, THREE.RedFormat, THREE.FloatType); hTex.minFilter = hTex.magFilter = THREE.NearestFilter; hTex.needsUpdate = true;
  const half = THREE.DataUtils.toHalfFloat, S = new Uint16Array(n * n * 2), table = new Uint16Array(4097); for (let i = 0; i < 4097; i++) table[i] = half((i - 2048) / 512); // 坡度 ±4，查表转半精度
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = j * n + i, a = H[i ? o - 1 : o], b = H[i < n - 1 ? o + 1 : o], c = H[j ? o - n : o], d = H[j < n - 1 ? o + n : o]; S[o * 2] = table[clamp(Math.round((b - a) / (2 * cell) * 512) + 2048, 0, 4096)]; S[o * 2 + 1] = table[clamp(Math.round((d - c) / (2 * cell) * 512) + 2048, 0, 4096)]; }
  const sTex = new THREE.DataTexture(S, n, n, THREE.RGFormat, THREE.HalfFloatType); Object.assign(sTex, { minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
  const cTex = new THREE.DataTexture(cover, n - 1, n - 1, THREE.RGBAFormat, THREE.UnsignedByteType); Object.assign(cTex, { minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
  f.uniforms = { fjH: { value: hTex }, fjSlope: { value: sTex }, fjCover: { value: cTex }, fjBox: { value: new THREE.Vector4(x0, y0, cell, n) }, fjTop: { value: new THREE.Vector3(...doc.summit) }, fjPit: { value: new THREE.Vector4() }, fjPitBox: { value: new THREE.Vector4() }, fjBore: { value: [0, 1, 2].map(() => new THREE.Vector4(1e9, 0, 1, 0)) }, fjBoreSize: { value: [0, 1, 2].map(() => new THREE.Vector4(1, 0, 0, 0)) } };
  const inTown = new Set(doc.big); for (const r of f.roads) r.walk = r.w > 6.9 && inTown.has(r.town) ? (r.main ? 3 : 1.8) : 0; // 大路两边带人行道
  if (f.tunnels?.length) f.mounds = mounds = makeMounds(f, bare); f.bare = bare;
  f.grass = grassWindow(f, terrain, old, world.userData.textures);
  return f;
}

function farGrid(doc, buf, zmin, k) {
  const { x, y, cell, n } = doc.far, q = new Uint16Array(buf), H = Float32Array.from(q, v => zmin + v * k);
  return { x, y, cell, n, H, height(px, py) { const gx = clamp((px - x) / cell, 0, n - 1.001), gy = clamp((py - y) / cell, 0, n - 1.001), i = gx | 0, j = gy | 0, u = gx - i, v = gy - j, o = j * n + i; return (H[o] * (1 - u) + H[o + 1] * u) * (1 - v) + (H[o + n] * (1 - u) + H[o + n + 1] * u) * v; } };
}

// 草圈读的高度图和地色图只有 2.8 公里见方，原来钉在老村子。走出老村子以后，换成脚下这一带的：
// 富士山这边、旧地图外圈都一样长草。图分几十帧慢慢算好再换上，飞着穿过去不顿；路面上记成“有水”，草就不往上长
function grassWindow(f, terrain, old, T) {
  const uniforms = { wbHeight: { value: terrain.texture }, wbGroundAt: { value: new THREE.Vector2() } }, N = 1401, M = 1024, SPAN = 2800, home = terrain.texture, NONE = terrain.NONE;
  const read = (img, S) => { const cx = Object.assign(document.createElement('canvas'), { width: S, height: S }).getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, S, S); return cx.getImageData(0, 0, S, S).data; };
  const core = read(T.TEX_Terrain_Core.image, 1024), outer = read(T.TEX_Terrain_Outer.image, 1040), tone = (x, y) => { const inn = Math.abs(x) < 1398 && Math.abs(y) < 1398, S = inn ? 1024 : 1040, W = inn ? 2800 : 10400, i = clamp((x / W + .5) * S | 0, 0, S - 1), j = clamp((.5 - y / W) * S | 0, 0, S - 1); return [inn ? core : outer, (j * S + i) * 4]; };
  f.oldGreen = (x, y) => { const [p, i] = tone(x, y); return (p[i + 1] - Math.max(p[i], p[i + 2])) / 255; };
  // 路段按 280 米格子存好，铺路面时只翻附近的
  const near = new Map(); for (const r of f.roads) { const w = r.w / 2 + (r.walk || 0) - .5; for (let i = 0; i < r.p.length - 1; i++) { const a = r.p[i], b = r.p[i + 1], k = Math.floor(a[0] / 280) * 4096 + Math.floor(a[1] / 280); if (!near.has(k)) near.set(k, []); near.get(k).push([a[0], a[1], b[0], b[1], w]); } }
  const pads = ['登山公路', '富士宫口登山公路'].map(n => f.roads.find(r => r.town === n)).filter(Boolean).map(r => [...r.p.at(-1), 23]); f.bald = pads; // 后来的模块（shores.js）也能往里加不长草的圈
  for (const { x, y, yaw: a, w } of f.mounds?.all || []) for (let u = -1; u < 1.5; u += 1.2) for (let v = -w / 2 - 1.4; v <= w / 2 + 1.4; v += 1.8) pads.push([x + Math.cos(a) * u - Math.sin(a) * v, y + Math.sin(a) * u + Math.cos(a) * v, 2.0]); // 隧道洞里不长草
  // 新仓山的铺地、观景台、山脚停车场（m5_pagoda.py 的 pagoda_ground）下面不长草。坐标同塔：x 向东、y 背着富士山
  for (const [o, x0, x1, y0, y1] of [[f.pagoda, -10, 33, -15, 13], [f.pagoda, -27, 47, 18, 27.5], [f.parking, -12.5, 14.5, -8, 8]]) if (o) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw); for (let a = x0 + 2; a < x1; a += 2) for (let b = y0 + 2; b < y1; b += 2) pads.push([o.x + a * c - b * s, o.y + a * s + b * c, 2.2]); }
  // 景点：场地里只有草坪长草。lawn 是半米一格的位图；自带地面的场地（池子、瀑布）草面高度也从它来，不跟着藏在底下的地形
  const lots = Object.values(f.sights || {}).map(o => { const L = o.lawn, bits = L && Uint8Array.from(atob(L.bits), q => q.charCodeAt(0)), c = Math.cos(o.yaw), n = Math.sin(o.yaw), [x0, x1, y0, y1] = o.box; return { x: o.x, y: o.y, r: Math.hypot(x1 - x0, y1 - y0) / 2 + Math.hypot(x0 + x1, y0 + y1) / 2 + 3, at(x, y) { const u = (x - o.x) * c + (y - o.y) * n - x0, v = -(x - o.x) * n + (y - o.y) * c - y0; if (u < -.5 || v < -.5 || u > x1 - x0 + .5 || v > y1 - y0 + .5) return null; if (!L) return NaN; const i = Math.floor(u * 2), j = Math.floor(v * 2); for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) { const I = i + a, J = j + b; if (I < 0 || J < 0 || I >= L.nu || J >= L.nv) return NaN; const k = J * L.nu + I; if (!(bits[k >> 3] >> (k & 7) & 1)) return NaN; } if (!L.z) return Infinity; const z = L.z[Math.min(j >> 2, (L.nv >> 2) - 1) * (L.nu >> 2) + Math.min(i >> 2, (L.nu >> 2) - 1)]; return z === null ? NaN : o.z + z; } }; }); f.lots = lots;
  const make = () => { const data = new Float32Array(N * N * 2), land = new Uint8Array(M * M * 4).fill(255), tex = new THREE.DataTexture(data, N, N, THREE.RGFormat, THREE.FloatType), ltex = new THREE.DataTexture(land, M, M); tex.minFilter = tex.magFilter = THREE.NearestFilter; Object.assign(ltex, { colorSpace: THREE.SRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true }); return { data, land, tex, ltex }; };
  let front = null, back = null, at = null, homeLand = null, job = null, gl = null;
  // 高度图十六兆，一口气传给显卡会顿一下：每帧传几十行，传齐了再换上
  const send = (tex, y, rows) => { const c = gl.getContext(), h = gl.properties.get(tex).__webglTexture, keep = [c.UNPACK_FLIP_Y_WEBGL, c.UNPACK_PREMULTIPLY_ALPHA_WEBGL].map(k => [k, c.getParameter(k)]), align = c.getParameter(c.UNPACK_ALIGNMENT); gl.state.activeTexture(c.TEXTURE0); gl.state.bindTexture(c.TEXTURE_2D, h); for (const [k] of keep) c.pixelStorei(k, false); c.pixelStorei(c.UNPACK_ALIGNMENT, 4); c.texSubImage2D(c.TEXTURE_2D, 0, 0, y, N, rows, c.RG, c.FLOAT, tex.image.data, y * N * 2); for (const [k, v] of keep) c.pixelStorei(k, v); c.pixelStorei(c.UNPACK_ALIGNMENT, align); gl.state.unbindTexture(); };

  const row = (B, X0, Y0, j) => { // 一行高度和水面
    const { H, n, cell, x0, y0 } = f, y = Y0 + j * 2, data = B.data, inY = y >= y0 && y <= y0 + f.size, gy = clamp((y - y0) / cell, 0, n - 1.001), b = gy | 0, v = gy - b; let w = j * N * 2;
    for (let i = 0; i < N; i++, w += 2) {
      const x = X0 + i * 2;
      if (inY && x >= x0 && x <= x0 + f.size) { const gx = clamp((x - x0) / cell, 0, n - 1.001), a = gx | 0, u = gx - a, o = b * n + a, p = H[o], d = H[o + n + 1], z = u >= v ? p + (H[o + 1] - p) * u + (d - H[o + 1]) * v : p + (d - H[o + n]) * u + (H[o + n] - p) * v; data[w] = z; data[w + 1] = z < 0 ? 0 : -1e4; }
      else { data[w] = terrain.height(x, y); data[w + 1] = old.water(x, y); }
    }
  };
  const extras = (B, X0, Y0) => { // 湖面、路面
    const { data } = B;
    for (const L of f.lakes) { const i0 = Math.max(0, Math.floor((L.box[0] - X0) / 2)), i1 = Math.min(N - 1, Math.ceil((L.box[2] - X0) / 2)), j0 = Math.max(0, Math.floor((L.box[1] - Y0) / 2)), j1 = Math.min(N - 1, Math.ceil((L.box[3] - Y0) / 2)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const w = (j * N + i) * 2; if (data[w] < L.level && f.water(X0 + i * 2, Y0 + j * 2) > NONE + 1) data[w + 1] = L.level; } }
    const stamp = (x, y, hit) => { const i = Math.round((x - X0) / 2), j = Math.round((y - Y0) / 2), r = Math.ceil(hit / 2); for (let v = Math.max(0, j - r); v <= Math.min(N - 1, j + r); v++) for (let u = Math.max(0, i - r); u <= Math.min(N - 1, i + r); u++) if (Math.hypot(X0 + u * 2 - x, Y0 + v * 2 - y) < hit) data[(v * N + u) * 2 + 1] = 1e4; };
    for (let i = Math.floor((X0 - 20) / 280); i <= Math.floor((X0 + SPAN + 20) / 280); i++) for (let j = Math.floor((Y0 - 20) / 280); j <= Math.floor((Y0 + SPAN + 20) / 280); j++) for (const [ax, ay, bx, by, w] of near.get(i * 4096 + j) || []) { const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 2)); for (let k = 0; k <= n; k++) stamp(ax + (bx - ax) * k / n, ay + (by - ay) * k / n, w); }
    for (const o of lots) { const i0 = Math.max(0, Math.floor((o.x - o.r - X0) / 2)), i1 = Math.min(N - 1, Math.ceil((o.x + o.r - X0) / 2)), j0 = Math.max(0, Math.floor((o.y - o.r - Y0) / 2)), j1 = Math.min(N - 1, Math.ceil((o.y + o.r - Y0) / 2)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const h = o.at(X0 + i * 2, Y0 + j * 2); if (h === null) continue; const w = (j * N + i) * 2; if (Number.isNaN(h)) data[w + 1] = 1e4; else { data[w + 1] = -1e4; if (h !== Infinity) data[w] = h; } } }
    for (const m of f.mounds?.all || []) { if (m.x + m.r < X0 || m.x - m.r > X0 + SPAN || m.y + m.r < Y0 || m.y - m.r > Y0 + SPAN) continue; const i0 = Math.max(0, Math.floor((m.x - m.r - X0) / 2)), i1 = Math.min(N - 1, Math.ceil((m.x + m.r - X0) / 2)), j0 = Math.max(0, Math.floor((m.y - m.r - Y0) / 2)), j1 = Math.min(N - 1, Math.ceil((m.y + m.r - Y0) / 2)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const w = (j * N + i) * 2; if (data[w + 1] > 1e3) continue; const z = f.mounds.one(m, X0 + i * 2, Y0 + j * 2, data[w]); if (z > data[w]) data[w] = z; } } // 土丘上照样长草
    for (const [x, y, r] of pads) if (x > X0 - 30 && x < X0 + SPAN + 30 && y > Y0 - 30 && y < Y0 + SPAN + 30) stamp(x, y, r);
  };
  const paint = (B, X0, Y0, j) => { // 一行草色：草地绿、草原金绿；雪、火山砾、街区不长草；旧地图沿用原来的颜色图
    const { land, data } = B, y = Y0 + (j + .5) * SPAN / M, m = f.n - 1, s = f.size, c = f.coverData, jy = Math.min(N - 1, Math.round((j + .5) * (N - 1) / M)) * N; let w = j * M * 4;
    for (let i = 0; i < M; i++, w += 4) {
      const x = X0 + (i + .5) * SPAN / M;
      if (!f.inside(x, y)) { const [p, k] = tone(x, y); land[w] = p[k]; land[w + 1] = p[k + 1]; land[w + 2] = p[k + 2]; continue; }
      const a = clamp(Math.floor((x - f.x0) / s * m), 0, m - 1), b = clamp(Math.floor((y - f.y0) / s * m), 0, m - 1), o = (b * m + a) * 4, z = data[(jy + Math.min(N - 1, Math.round((i + .5) * (N - 1) / M))) * 2], moor = c[o + 2] / 255;
      land[w + 3] = z < 1300 * f.zs ? 255 - Math.min(254, Math.max(0, (c[o] - 60) * 2)) : 255; if ((c[o] > 104 && z > 1300 * f.zs) || z > 2050 * f.zs || z < 2.4) land[w] = land[w + 1] = land[w + 2] = 128; else { land[w] = 89 + moor * 72; land[w + 1] = 160 + moor * 8; land[w + 2] = 42; }
    }
  };
  const run = (ms) => { // 接着算；ms 用完就停。算完换上
    const { B, X0, Y0 } = job, t = performance.now();
    while (job.j < N) { row(B, X0, Y0, job.j++); if (performance.now() - t > ms) return; } if (!job.x) { extras(B, X0, Y0); job.x = true; if (performance.now() - t > ms) return; }
    while (job.k < M) { paint(B, X0, Y0, job.k++); if (performance.now() - t > ms) return; }
    if (gl && gl.properties.get(B.tex).__webglTexture && ms < 1e6) { if (job.up === undefined) job.up = 0; while (job.up < N) { const r = Math.min(56, N - job.up); send(B.tex, job.up, r); job.up += r; if (performance.now() - t > ms * .6) return; } if (!job.land) { B.ltex.needsUpdate = true; gl.initTexture(B.ltex); job.land = true; return; } } else B.tex.needsUpdate = B.ltex.needsUpdate = true;
    uniforms.wbHeight.value = B.tex; uniforms.wbLand.value = B.ltex; uniforms.wbGroundAt.value.set(X0 + 1400, Y0 + 1400); at = [X0 + 1400, Y0 + 1400]; back = front; front = B; job = null;
  };
  return {
    uniforms,
    // 两份图先在显卡上占好位置，头一回走出村子时就不用现开
    ready(renderer) { gl = renderer; front ||= make(); back ||= make(); for (const B of [front, back]) { B.tex.needsUpdate = B.ltex.needsUpdate = true; gl.initTexture(B.tex); gl.initTexture(B.ltex); } },
    bindLand(t) { homeLand = t; uniforms.wbLand = { value: t }; },
    update(x, y, agl) {
      const far = Math.max(Math.abs(x), Math.abs(y));
      if (far < (at ? 1000 : 1130)) { if (at) { at = job = null; uniforms.wbHeight.value = home; uniforms.wbLand.value = homeLand; uniforms.wbGroundAt.value.set(0, 0); } return; }
      if (agl > 520 && !job) return; const off = at ? Math.max(Math.abs(x - at[0]), Math.abs(y - at[1])) : 1e9, jump = off > 1150; if (off < 520 && !job) return;
      if (!job || jump && Math.max(Math.abs(x - job.X0 - 1400), Math.abs(y - job.Y0 - 1400)) > 700) { back ||= make(); job = { B: back, X0: Math.round(x / 128) * 128 - 1400, Y0: Math.round(y / 128) * 128 - 1400, j: 0, k: 0, x: false }; }
      run(jump ? 1e9 : 2.2);
    },
  };
}

export const fujiGLSL = `
  uniform highp sampler2D fjH; uniform sampler2D fjSlope, fjCover; uniform vec4 fjBox; uniform vec3 fjTop;
  float fjHeight(vec2 p) { vec2 g = clamp((p - fjBox.xy) / fjBox.z, vec2(0.0), vec2(fjBox.w - 1.01)), f = fract(g); ivec2 i = ivec2(g); return mix(mix(texelFetch(fjH, i, 0).r, texelFetch(fjH, i + ivec2(1, 0), 0).r, f.x), mix(texelFetch(fjH, i + ivec2(0, 1), 0).r, texelFetch(fjH, i + ivec2(1, 1), 0).r, f.x), f.y); }
  bool fjInside(vec2 p) { vec2 q = (p - fjBox.xy) / (fjBox.z * (fjBox.w - 1.0)); return q.x > 0.0 && q.y > 0.0 && q.x < 1.0 && q.y < 1.0; }
`;
export const fujiHazeGLSL = `
  // 山高的地方空气薄：越往上雾越淡，雪顶在远处仍然利落，山脚化进蓝灰里。靠近旧地图和远山的边上与它们用同样的雾，不露接缝
  vec3 fjHaze(vec3 c, vec3 p, vec3 eye) { vec2 q = p.xy - fjBox.xy, s = vec2(fjBox.z * (fjBox.w - 1.0)); float in1 = smoothstep(0.0, 1700.0, min(min(q.x, s.x - q.x), min(q.y, s.y - q.y))); float k = mix(mix(1.0, mix(.80, 1.12, smoothstep(230.0, 400.0, p.z)), in1), .42, smoothstep(520.0, 900.0, p.z)), low = smoothstep(.10, .25, wbNight) * (1.0 - smoothstep(.55, .90, wbNight)) * in1;
    if (low > .01) { float d = distance(p, eye); c = mix(c, c * vec3(.34, .36, .60), low * (1.0 - smoothstep(280.0, 620.0, p.z)) * smoothstep(700.0, 1700.0, d)); // 暮色先落到平地上，远处的城沉下去，灯才亮得出来
      c = mix(c, vec3(.130, .125, .300), (1.0 - exp(-distance(p, eye) / 5200.0)) * low * .78); k *= 1.0 - .62 * low; } // 黄昏逆光：山体先沉成蓝紫，不让金色的雾整个盖住
    return wbHaze(c, eye + (p - eye) * k, eye); }
`;

// 山、原野和地图以外远山的着色。笔触贴图、三档明暗、空气透视都沿用旧地表那一套
function landMaterials(f, T) {
  const uniforms = bindReal({ ...f.uniforms, wbGround: ground, wbStone: { value: T.stone }, wbCliff: { value: T.cliff }, wbCliffMean: { value: T.cliffMean }, wbMeadow: { value: T.meadow }, wbMeadowMean: { value: T.meadowMean }, ...T.site });
  const common = `
    #define WB_POOLS
    ${lightGLSL}${siteGLSL}${groundGLSL}${fujiGLSL}${fujiHazeGLSL}${skyGLSL}
    // 镜头在镰仓的屏障里（kmIn）：远山不再手绘，压暗成林子的颜色，按写实的空气透视褪进天色
    vec3 kmFar(vec3 c, vec3 painted, vec3 p) { if (kmIn < .001) return painted; vec3 v = p - cameraPosition; float d = length(v), hi = smoothstep(160.0, 520.0, p.z); vec3 b = mix(vec3(dot(c, vec3(.3, .59, .11))) * vec3(.84, .96, 1.0), c, .34) * mix(.26, .62, hi); return mix(painted, mix(b, kmBase(normalize(vec3(v.xy, abs(v.z) * .3 + .01)), .8), (1.0 - exp(-d / mix(4600.0, 12500.0, hi))) * mix(1.0, .97, kmGrey)), kmIn); }
    uniform sampler2D wbStone, wbCliff, wbMeadow; uniform vec3 wbCliffMean, wbMeadowMean; varying vec3 vP; ${bloomGLSL}
    float cut(float v, float e) { float w = max(fwidth(v) * .8, .004); return smoothstep(e - w, e + w, v); }
    const mat2 turn = mat2(.78, .62, -.62, .78);
    // 林冠：一团一团的叶簇，深、中、浅三档；针叶偏青，落叶偏黄绿，零星几片新叶
    vec3 canopy(vec2 p, float d, out float bump) {
      float a = texture2D(wbStone, p / 41.0).r, b = texture2D(wbStone, turn * p / 113.0 + .3).r, e = texture2D(wbStone, p / 330.0 + .6).r, v = mix(mix(a, b, smoothstep(300.0, 1400.0, d)), e, smoothstep(1500.0, 5200.0, d) * .6);
      float kind = wbN2(p / 190.0) * .6 + wbN2(p / 57.0) * .4; vec3 dark = mix(vec3(.017, .070, .052), vec3(.034, .100, .038), smoothstep(.40, .62, kind)), mid = mix(vec3(.034, .125, .075), vec3(.085, .205, .048), smoothstep(.40, .62, kind)), pale = mix(vec3(.075, .205, .092), vec3(.205, .315, .070), smoothstep(.40, .62, kind));
      mid = mix(mid, vec3(.200, .165, .070), smoothstep(.66, .74, wbN2(p / 83.0 + 9.0)) * .55); bump = v - .5; vec3 c = mix(mix(dark, mid, cut(v, .43)), pale, cut(v, .60));
      if (wbYear.x < .999) { // 落叶树一片片地换：秋天红、橙、金掺着，冬天只剩灰褐的枝子；针叶常青
        float turn1 = smoothstep(.36, .56, kind + (a - .5) * .5), n = wbN2(p / 71.0 + 2.0) * .6 + wbN2(p / 19.0) * .4, h = wbN2(p / 33.0 + 21.0) * .55 + wbN2(p / 9.0 + 4.0) * .45, l = dot(c, vec3(.2126, .7152, .0722));
        c = mix(c, c * vec3(.70, .84, .90), wbTurn(wbYear.y, n)); c = mix(c, l * mix(mix(vec3(2.9, .74, .26), vec3(2.5, 1.12, .20), smoothstep(.38, .46, h)), vec3(2.15, 1.42, .24), smoothstep(.56, .64, h)), wbTurn(wbYear.z, n) * turn1 * .92); c = mix(c, (l * .55 + .035) * mix(vec3(1.30, 1.02, .84), vec3(1.10, .98, .98), h), wbTurn(wbYear.w, n) * turn1 * .92);
      } return c;
    }
  `;
  const land = new THREE.ShaderMaterial({
    name: '地表/富士山', uniforms,
    vertexShader: `${fujiGLSL} attribute vec4 iAt; varying vec3 vP;
      void main() { ivec2 c = min(ivec2(position.xy * iAt.z + iAt.xy), ivec2(int(fjBox.w) - 1)); vP = vec3(fjBox.xy + vec2(c) * fjBox.z, texelFetch(fjH, c, 0).r - position.z * iAt.z * 3.0); gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `${common}
      #ifdef BORE
      uniform vec4 fjBore[3], fjBoreSize[3]; // 隧道洞身：洞口位置和朝向；净宽一半、净高、地面高、洞长
      #endif
      #ifdef PIT
        uniform vec4 fjPit, fjPitBox;
      #endif
      void main() {
        #ifdef BORE
        for (int i = 0; i < 3; i++) { vec2 o = vP.xy - fjBore[i].xy, q = vec2(o.x * fjBore[i].z + o.y * fjBore[i].w, -o.x * fjBore[i].w + o.y * fjBore[i].z); vec4 b = fjBoreSize[i]; float k = clamp(abs(q.y) / b.x, 0.0, 1.0); if (q.x > -.4 && q.x < b.w && k < 1.0 && vP.z > b.z - 1.5 && vP.z < b.z + b.y * (1.0 - .45 * k * k * k)) discard; }
        #endif
        #ifdef PIT
          { vec2 q = vP.xy - fjPit.xy, l = vec2(q.x * fjPit.z + q.y * fjPit.w, -q.x * fjPit.w + q.y * fjPit.z); if (l.x > fjPitBox.x && l.y > fjPitBox.y && l.x < fjPitBox.z && l.y < fjPitBox.w) discard; } // 人在屋里：坡上的地面会从地板下冒出来，这栋房子底下挖空
        #endif
        vec2 p = vP.xy; float d = distance(cameraPosition, vP), nearK = 1.0 - smoothstep(30.0, 130.0, d), z = vP.z;
        vec2 guv = ((p - fjBox.xy) / fjBox.z + .5) / fjBox.w; vec4 cv = texture2D(fjCover, (p - fjBox.xy) / (fjBox.z * (fjBox.w - 1.0))); vec2 sl = texture2D(fjSlope, guv).rg; vec3 N = normalize(vec3(-sl, 1.0));
        float big = texture2D(wbStone, p / 61.0).r - .5, tooth = (texture2D(wbStone, p / 12.7 + .4).r - .5) * (1.0 - smoothstep(260.0, 900.0, d)), brush = (texture2D(wbStone, p / 5.3).r - .5) * nearK, wide = texture2D(wbStone, p / 170.0 + .2).r - .5;
        float zr = z / fjTop.z * 3776.0, high = smoothstep(1270.0, 1330.0, zr), town = smoothstep(.25, .75, cv.r * (1.0 - high)), moor = cv.b, cav = cv.a; cv.r *= high;
        // 顺坡的坐标：绕山一圈铺整数遍，接缝处的导数要折回来
        vec2 q = p - fjTop.xy; float r = length(q), ang = atan(q.y, q.x) / 6.2831853; vec2 gx = dFdx(vec2(ang, r)), gy = dFdy(vec2(ang, r)); gx.x -= floor(gx.x + .5); gy.x -= floor(gy.x + .5);
        #define RAD(tex, n, len) textureGrad(tex, vec2(ang * n, r / len), gx * vec2(n, 1.0 / len), gy * vec2(n, 1.0 / len)).r

        // —— 草地、田、草原 ——
        vec3 g = wbMeadowTone(vec3(.098, .350, .024), p); vec4 turf = wbTurf(p, d); float tf = 1.0 + (turf.x - .52) * 1.1; g = wbTurfOn(g, turf, d); g *= mix(vec3(1.0), clamp(texture2D(wbMeadow, mat2(.8, .6, -.6, .8) * p / 173.0 + .31).rgb / wbMeadowMean, .6, 1.5), .45);
        g = mix(g, mix(vec3(.150, .150, .050), vec3(.215, .165, .075), smoothstep(.42, .60, wbN2(p / 60.0))), smoothstep(1250.0, 1900.0, zr)); g = mix(g, wbTurfOn(g, turf, d), smoothstep(1250.0, 1900.0, zr) * .8); // 林线往上是矮灌木和枯草，不是鲜绿草坪
        float flatK = smoothstep(.17, .10, length(sl)), farm = flatK * smoothstep(900.0, 760.0, zr) * smoothstep(5.0, 9.0, z) * smoothstep(.40, .47, wbN2(p / 610.0 + 4.0) * .7 + wbN2(p / 170.0) * .3) * (1.0 - moor) * smoothstep(300.0, 1300.0, p.x - fjBox.x);
        if (farm > .01) { // 田块：长短不一的格子，带田埂
          float face = floor(wbN2(p / 830.0 + 1.7) * 4.0) * .55; vec2 a = mat2(cos(face), sin(face), -sin(face), cos(face)) * p / vec2(84.0, 50.0); a.x += floor(a.y) * .37; vec2 id = floor(a), fr = abs(fract(a) - .5); float h1 = wbH2(id), row = texture2D(wbStone, (turn * p) * vec2(.02, .22)).r;
          vec3 c = h1 < .30 ? vec3(.150, .370, .045) : h1 < .52 ? vec3(.260, .400, .062) : h1 < .60 ? vec3(.390, .380, .110) : h1 < .92 ? vec3(.080, .250, .050) : vec3(.270, .215, .100);
          if (wbYear.x < .999) { bool rice = h1 < .60; c = mix(c, rice ? vec3(.085, .300, .040) : c * vec3(.75, .86, .85), wbYear.y); c = mix(c, h1 < .52 ? vec3(.560, .400, .085) : h1 < .60 ? vec3(.420, .310, .130) : c * vec3(1.35, .92, .75), wbYear.z); c = mix(c, h1 < .60 ? vec3(.330, .255, .155) : h1 < .92 ? vec3(.150, .200, .080) : vec3(.250, .185, .115), wbYear.w); } // 水稻夏绿秋黄，割了剩稻茬；菜地冬天还有些绿
          c *= mix(1.0, .82 + .36 * cut(row, .5), (1.0 - smoothstep(400.0, 1600.0, d))); c = mix(c, wbTurfOn(c, turf, d), .75); float bankK = max(cut(fr.x + tooth * .02, .478), cut(fr.y + tooth * .02, .462)); c = mix(c, wbGrassYear(vec3(.215, .290, .080), p), bankK); g = mix(g, c, cut(farm + big * .15, .5));
        }
        vec3 dry = mix(vec3(.440, .305, .098), vec3(.560, .420, .165), smoothstep(.40, .62, wbN2(p / 120.0) + wide * .4)); dry = wbTurfOn(dry, turf, d); dry = mix(dry, wbGrassYear(vec3(.245, .300, .070), p), smoothstep(.60, .68, wbN2(p / 47.0 + 2.0) + big * .3) * .7); dry = mix(dry, g, wbYear.y * .62); g = mix(g, dry, cut(moor + big * .5 + tooth * .25, .5));
        g = wbBloomFar(g, p, d, wbSiteAt(p).g, (1.0 - town) * smoothstep(1300.0, 1000.0, zr) * smoothstep(2.6, 4.0, z));
        vec3 street = mix(vec3(.300, .285, .262), vec3(.400, .375, .330), cut(texture2D(wbStone, p / 23.0).r, .5)) * (1.0 + brush * .25); if (town > .02 && d < 520.0) { vec3 gt = d < 60.0 ? wbG2(4.0, p, 4.2) : wbG(3.0, wbGB * p / 23.0) * vec3(.5, 1.0, 1.0) + vec3(.30, 0.0, 0.0); street = mix(street, wbStoneFace(street, vec3(gt.x, .2, .5)), 1.0 - smoothstep(260.0, 520.0, d)); } { vec3 mud = vec3(.300, .225, .140); if (d < 260.0) mud = mix(wbSoilOn(mud, mix(wbG2(1.0, p, 3.0), wbG(1.0, wbGB * p / 12.0), smoothstep(14.0, 70.0, d))), mud, smoothstep(140.0, 260.0, d)); street = mix(street, mud, cut(wbN2(p / 13.0 + 8.0) + big * .3 + tooth * .2, .60)); } street = mix(street, g * vec3(.95, .93, .95), cut(wbN2(p / 15.0 + 3.0) * .66 + wbN2(p / 5.0) * .24 + wbN2(p / 1.9) * .10 + big * .3 + (turf.z - .54) * .25, .455));
        float townK = cut(town + big * .3 + (wbN2(p / 8.3) - .5) * .34 + (wbN2(p / 2.6) - .5) * .16, .57); vec3 meadow = g; float paveK = 0.0, lawnK = 1.0 - townK; g = mix(g, street, townK);
        if (d < 340.0 && zr < 1300.0 && wbYardBox.w > .5) { // 近处看庭院图：石板、碎石、草坪、泥土各有各的画法，交界用笔触打碎
          vec2 wob = vec2(wbN2(p * 1.7) - .5, wbN2(p * 1.7 + 9.0) - .5) * .34; vec4 y = wbYardAt(p + wob); float fine = 1.0 - smoothstep(16.0, 70.0, d), s5 = texture2D(wbStone, p / 5.3).r, s2 = texture2D(wbStone, p / 1.9 + .3).r, s1 = texture2D(wbStone, p / .74 + .6).r, wildK = step(.93, y.y);
          vec3 lawn = wbTurfOn(wbMeadowTone(vec3(.110, .380, .030), p), vec4(mix(vec3(.52), turf.rgb, .85), turf.w), d) * mix(.93, 1.07, step(.5, fract(p.x * .31 + p.y * .12))); // 草坪推过的一道道
          vec3 peb = wbStoneOn(vec3(.400, .388, .360) * (1.0 + big * .3), mix(vec3(.42, .45, .5), wbG2(3.0, p, 1.7), fine)); // 碎石：一颗颗画出来的
          vec3 mudT = mix(vec3(.5, .5, .45), wbG2(1.0, p, 2.6), fine), soil = wbSoilOn(mix(vec3(.150, .100, .056), vec3(.225, .155, .092), s5), mudT), faceT = mix(vec3(.51, .2, .5), wbG2(4.0, p, 2.4), fine);
          vec2 q2 = mat2(.96, .28, -.28, .96) * p, cell = q2 / vec2(.92, .62); cell.x += floor(cell.y) * .43; vec2 id2 = floor(cell), fr2 = abs(fract(cell) - .5); float tone = wbH2(id2), joint = max(cut(fr2.x + (s1 - .5) * .10, .468), cut(fr2.y + (s1 - .5) * .10, .455)) * fine;
          vec3 slab = mix(vec3(.330, .325, .310), vec3(.480, .455, .410), tone * .55 + s5 * .45); slab = wbStoneFace(slab, faceT); slab = mix(slab, mix(vec3(.170, .165, .140), meadow * .6, cut(wbN2(p / 2.3), .55)), joint * .85); slab = mix(slab, meadow * vec3(.72, .66, .70), cut(wbN2(p / 1.3 + 5.0) * .6 + s2 * .4, .70) * .55);
          // 野地：草、踩秃的土、碎石一片片混着，靠近路的边上有扫不干净的砂
          float wild = wbWildAt(p); vec3 bare = mix(wbSoilOn(mix(vec3(.340, .285, .205), vec3(.420, .362, .270), s5), mudT), peb * .92, cut(wbN2(p / 6.0 + 7.0) + (mudT.x - .5) * .4, .56)); vec3 rough = mix(bare, meadow * vec3(.95, .93, .95), cut(wild + (turf.z - .54) * .45, .42)); // 草尖压着泥边
          vec3 lot = lawn; lot = mix(lot, peb, cut(y.z + (s2 - .5) * .35, .5)); lot = mix(lot, soil, cut(y.w - (turf.z - .54) * .5, .45)); lot = mix(lot, slab, cut(y.x + (s1 - .5) * .12, .40)); if (y.y < .02 && y.x + y.z + y.w < .1) lot = peb; vec3 near2 = mix(lot, rough, wildK * townK + 0.0); near2 = mix(near2, meadow, wildK * (1.0 - townK));
          float fadeY = 1.0 - smoothstep(250.0, 340.0, d); g = mix(g, near2, fadeY); paveK = fadeY * (1.0 - wildK) * cut(y.x + y.z + y.w, .45); lawnK = mix(lawnK, max(1.0 - paveK, 0.0) * mix(1.0, wild, townK * wildK), fadeY); town *= 1.0 - .8 * lawnK * fadeY;
        }
        float sand = 1.0 - cut(z + big * 3.0 + tooth * 1.2, 2.7); if (sand > 0.0) { vec3 st5 = d < 420.0 ? mix(wbG2(5.0, p, 3.0), wbG(5.0, wbGA * p / 19.0), smoothstep(16.0, 90.0, d)) : vec3(.52, .5, .5); g = mix(g, wbSandOn(vec3(.665, .568, .395) * (1.0 + big * .16 + brush * .10), mix(st5, vec3(.52, .5, .5), smoothstep(180.0, 420.0, d))), sand * (1.0 - town)); }

        // —— 火山砾：紫灰底，高处和宝永火口翻出赭红，顺坡一道道冲痕 ——
        float s1 = RAD(wbStone, 34.0, 420.0), s2 = RAD(wbStone, 96.0, 170.0), s3 = texture2D(wbStone, p / 21.0).r, st = mix(s3, s2, smoothstep(60.0, 260.0, d)) * .6 + s1 * .4, red = smoothstep(.44, .60, wbN2(p / 260.0 + 8.0) * .75 + s1 * .35 + .10 * smoothstep(2300.0, 3000.0, zr)); vec2 ho = (p - fjTop.xy - vec2(${(250 * (1.75 * .9397 + 1.55 * .3420)).toFixed(1)}, ${(250 * (1.75 * .3420 - 1.55 * .9397)).toFixed(1)})) / 230.0; red = max(red, smoothstep(1.2, .5, length(ho)));
        vec3 scoria = mix(vec3(.128, .108, .128), vec3(.262, .140, .104), red * .85) * mix(mix(.86, .70, smoothstep(30.0, 160.0, d)), mix(1.18, 1.42, smoothstep(30.0, 160.0, d)), smoothstep(.36, .64, st)) * mix(1.0, .72, smoothstep(.62, .9, cav)); float rocky = cut(zr + 560.0 * (s1 - .5) + 220.0 * big + 150.0 * wide, 2060.0);
        rocky = max(rocky, 1.0 - cut(N.z + big * .12 + tooth * .08, .70)); scoria = mix(vec3(.27, .27, .28) * mix(.7, 1.35, cut(s3, .52)), scoria, smoothstep(1300.0, 1700.0, zr));
        if (rocky > 0.0 && d < 300.0) { float rk = 1.0 - smoothstep(110.0, 300.0, d); vec3 w3 = pow(abs(N), vec3(4.0)); w3 /= w3.x + w3.y + w3.z; float lowR = 1.0 - smoothstep(1300.0, 1700.0, zr); vec3 gr = mix(wbG2(3.0, p, 1.9), wbG(3.0, wbGB * p / 9.0), smoothstep(8.0, 46.0, d)); scoria = mix(scoria, mix(wbStoneOn(scoria, mix(gr, vec3(gr.x, .5, .5), .6)), wbRockOn(scoria, mix(wbG3(7.0, vP, w3, 3.4), wbG3(7.0, vP.yxz, w3.yxz, 15.0), smoothstep(10.0, 70.0, d))), lowR), rk); } // 走近了：火山砾一颗颗，低处的岩壁是斑驳的岩面
        vec3 col = mix(g, scoria, rocky);

        // —— 树林 ——
        float lump, wood = cut(cv.g + big * .55 + tooth * .20 + (s1 - .5) * .35 * smoothstep(1500.0, 2100.0, zr), .50); vec3 leaf = canopy(p, d, lump); leaf = mix(leaf, mix(g * vec3(.70, .80, .84), (d < 175.0 ? wbLitterOn(wbGrassYear(vec3(.085, .185, .042), p), mix(wbG2(6.0, p, 2.4), wbG(6.0, wbGB * p / 9.0), smoothstep(12.0, 60.0, d))) : vec3(.12, .13, .05)), smoothstep(.55, .92, cv.g) * mix(.16, .92, cut(wbN2(p / 11.0 + 6.0) * .55 + wbN2(p / 3.7) * .30 + big * .3 - (turf.z - .54) * .30, .47))), 1.0 - smoothstep(60.0, 170.0, d)); /* 林子边上还是草，越往里越是落叶和苔 */ // 走进林子里看到的是林下的地
        col = mix(col, leaf, wood);

        // —— 雪：边缘被顺坡的笔触咬成一绺一绺的指头 ——
        float w1 = RAD(wbStone, 150.0, 260.0), snowV = cv.r - smoothstep(.02, .3, cv.r) * (.66 * wbYear.y + .30 * wbYear.z - .20 * wbYear.w) + (s2 - .5) * .13 + (w1 - .5) * .10 + tooth * .05, snow = cut(snowV, .5) * step(1100.0, zr) * step(.42, N.z + .1 * big);
        float vein = cut(w1 * .55 + s2 * .45 + (cav - .5) * .5, .60); vec3 white = mix(vec3(.93, .955, .99), vec3(.74, .81, .91), vein * .42 * smoothstep(.95, .55, cv.r)); float seam = snow * (1.0 - cut(snowV, .535)); white = mix(white, vec3(.70, .78, .90), seam * .5);
        { float n1 = 1.0 - smoothstep(60.0, 420.0, d), ru = texture2D(wbStone, turn * p * vec2(.085, .27)).r, rv = texture2D(wbStone, turn * p * vec2(.31, .92) + .4).r; white = mix(white, vec3(.70, .80, .94), n1 * (.42 * cut(ru, .55) + .20 * cut(rv, .58))); white = mix(white, vec3(1.06, 1.07, 1.06), n1 * .7 * (1.0 - cut(ru, .40))); } // 走在雪上：风吹出来的雪纹
        if (snow > 0.0 && d < 160.0) { float rx = mix(wbG2(5.0, wbGA * p, 4.4).x, wbG(5.0, wbGB * p / 15.0).x, smoothstep(12.0, 60.0, d)); white *= mix(vec3(1.0), mix(vec3(.80, .87, .97), vec3(1.04, 1.03, 1.01), smoothstep(.38, .62, rx)), 1.0 - smoothstep(60.0, 160.0, d)); } // 风刮出来的雪浪
        col = mix(col, white, snow);

        float solid0 = max(max(rocky, wood), snow);
        // —— 上光 ——
        float vis = wbVis(vP, N), dentOcc = 0.0, lay = 0.0; vec3 Ns = N; if (d < 150.0) wbPrintOn(vP, (1.0 - solid0) * max(mix(.32, .45, town), .85 * sand) * (1.0 - smoothstep(.2, .6, wbCap)), col, Ns, dentOcc); if (snow < .5) wbWetLay(vP, N, (1.0 - solid0) * (1.0 - sand) * mix(.12, .84, max(paveK, townK * (1.0 - lawnK))), col);
        if (wbCap > .002 && snow < .99) { vec3 Nw = N; lay = wbSnowLay(vP, wbCap * mix(1.0, .55, wood * smoothstep(120.0, 400.0, d)), .5 + tooth * .7 + big * .4, col, Nw) * mix(1.0, .62, wood * smoothstep(160.0, 420.0, d)); Ns = normalize(mix(Ns, Nw, lay)); } wbCap = 0.0;
        float raw = .354 + 1.2136 * wbNdl(Ns) * vis, solid = max(max(rocky, wood), snow); vec3 bend = vec3(big, wide, 0.0);
        float b1 = mix(mix(clamp(.5 + lump * 1.5, 0.0, 1.0), st, rocky), .5 + (s2 - .5) * .7, snow); vec3 Nr = normalize(N + bend * mix(.5, .22, snow));
        float m1 = smoothstep(.46, 1.02, raw + (tf - 1.0) * .7 * .28); vec3 soft = mix(col * vec3(.36, .45, .56) + vec3(.004, .012, .020), col * 1.06, m1) * wbMoodMul(m1), hard = wbPaint(col, Nr, vis, clamp(b1, 0.0, 1.0), 0.0, 0.0);
        vec3 c = mix(soft * (1.0 - .4 * dentOcc), hard, solid); if (lay > 0.0) c = mix(c, wbPaint(col, Ns, vis, .5 + tooth * .5, 0.0, 0.0), lay * (1.0 - snow)); c = mix(c, c * vec3(.80, .85, .95), snow * smoothstep(.55, .85, cav) * .5);
        c *= 1.0 + (1.0 - lay) * (1.0 - solid) * (1.0 - town) * (1.0 - smoothstep(1400.0, 3400.0, d)) * wbWindPower * vis * smoothstep(.62, .95, wbGust(p)) * vec3(.20, .17, .07);
        // 城里的灯把地面映暖
        c += town * wbNight * vec3(.085, .052, .020) * (.6 + .8 * cut(texture2D(wbStone, p / 47.0).r, .55));
        gl_FragColor = vec4(kmFar(c, fjHaze(c, vP, cameraPosition), vP), 1.0);
        #include <colorspace_fragment>
      }` });
  const far = new THREE.ShaderMaterial({
    name: '地表/远山', uniforms,
    vertexShader: 'varying vec3 vP, vN; void main() { vP = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `${common} varying vec3 vN;
      void main() {
        vec2 p = vP.xy; float d = distance(cameraPosition, vP), lump; vec3 N = normalize(vN), leaf = canopy(p, max(d, 1600.0), lump), g = wbMeadowTone(vec3(.098, .350, .024), p); { float df = max(d, 1300.0); g = wbTurfOn(g, wbTurf(p, df), df); }
        vec3 col = mix(g, leaf, cut(wbN2(p / 900.0) * .6 + wbN2(p / 260.0) * .4 + smoothstep(60.0, 320.0, vP.z) * .35, .52)); col = mix(col, vec3(.90, .94, .98), cut(vP.z + 240.0 * (texture2D(wbStone, p / 420.0).r - .5), 640.0 + 420.0 * wbYear.y + 120.0 * wbYear.z - 210.0 * wbYear.w));
        vec3 pc = wbPaint(col, N, 1.0, clamp(.5 + lump, 0.0, 1.0), 0.0, 0.0); gl_FragColor = vec4(kmFar(pc, wbHaze(pc, vP, cameraPosition), vP), 1.0);
        #include <colorspace_fragment>
      }` });
  const pit = new THREE.ShaderMaterial({ name: '地表/富士山/屋里', uniforms, defines: { PIT: 1 }, vertexShader: land.vertexShader, fragmentShader: land.fragmentShader }); // 只在屋里换上：平时不带 discard，省得拖慢
  const bore = new THREE.ShaderMaterial({ name: '地表/富士山/隧道', uniforms, defines: { BORE: 1 }, vertexShader: land.vertexShader, fragmentShader: land.fragmentShader }); // 走近隧道口才换上：洞身范围里的山坡不画
  const both = new THREE.ShaderMaterial({ name: '地表/富士山/屋里和隧道', uniforms, defines: { PIT: 1, BORE: 1 }, vertexShader: land.vertexShader, fragmentShader: land.fragmentShader }); // 隧道口旁边的人家：两样都要挖
  // 隧道口背后的土丘：同一套地表画法，只是坡向取网格自己的
  const swap = (t, a, b) => { if (!t.includes(a)) throw new Error('土丘材质没接上：' + a); return t.replace(a, b); };
  const mound = new THREE.ShaderMaterial({ name: '地表/富士山/土丘', uniforms, defines: { BORE: 1 }, vertexShader: 'varying vec3 vP, vN; void main() { vP = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec3 vN;\n' + swap(swap(land.fragmentShader, 'vec2 sl = texture2D(fjSlope, guv).rg;', 'vec2 sl = -vN.xy / max(vN.z, .2);'), 'vec3 N = normalize(vec3(-sl, 1.0));', 'vec3 N = normalize(vN);') });
  return { land, far, uniforms, pit, bore, both, mound };
}

// 地形分块：32×32 块，每块按距离取五级精度之一；同一级的一次画完。高度在顶点着色器里从图上取
function makeChunks(f, mat) {
  const group = new THREE.Group(), side = (f.n - 1) / CHUNK, steps = [1, 2, 4, 8, 16], far = [520, 1250, 2900, 6400, 1e9], lods = []; group.name = '富士山地形';
  for (const s of steps) {
    const m = CHUNK / s, P = [], I = [], id = (i, j) => j * (m + 1) + i; for (let j = 0; j <= m; j++) for (let i = 0; i <= m; i++) P.push(i, j, 0);
    for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) I.push(id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j), id(i + 1, j + 1), id(i, j + 1));
    const rim = []; for (let i = 0; i < m; i++) rim.push([i, 0]); for (let j = 0; j < m; j++) rim.push([m, j]); for (let i = m; i > 0; i--) rim.push([i, m]); for (let j = m; j > 0; j--) rim.push([0, j]); // 四边垂一圈裙边，盖住不同精度之间的缝
    const b = P.length / 3; rim.forEach(([i, j]) => P.push(i, j, 1)); rim.forEach(([i, j], k) => { const e = (k + 1) % rim.length, [u, v] = rim[e]; I.push(id(i, j), b + k, id(u, v), id(u, v), b + k, b + e); });
    const g = new THREE.InstancedBufferGeometry(), a = new THREE.InstancedBufferAttribute(new Float32Array(side * side * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('iAt', a); g.setIndex(I); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
    const mesh = new THREE.Mesh(g, mat); mesh.name = '富士山/' + s; mesh.frustumCulled = false; mesh.renderOrder = 2; group.add(mesh); lods.push({ s, g, a, n: 0 });
  }
  const boxes = []; for (let j = 0; j < side; j++) for (let i = 0; i < side; i++) {
    let lo = 1e9, hi = -1e9; for (let v = 0; v <= CHUNK; v += 2) for (let u = 0; u <= CHUNK; u += 2) { const h = f.H[(j * CHUNK + v) * f.n + i * CHUNK + u]; if (h < lo) lo = h; if (h > hi) hi = h; }
    if (hi < -6) continue; const w = CHUNK * f.cell, x = f.x0 + i * w, y = f.y0 + j * w; boxes.push({ i: i * CHUNK, j: j * CHUNK, b: new THREE.Box3(new THREE.Vector3(x, y, lo - 60), new THREE.Vector3(x + w, y + w, hi + 2)), top: Math.hypot(x + w / 2 - f.summit[0], y + w / 2 - f.summit[1]) < 900 });
  }
  const M = new THREE.Matrix4(), F = new THREE.Frustum(), S = new THREE.Sphere(), last = { p: new THREE.Vector3(1e9, 0, 0), q: new THREE.Quaternion(), fov: 0 };
  return { group, stats: () => lods.map(l => l.n), update(cam) {
    if (last.p.distanceToSquared(cam.position) < 4 && Math.abs(last.q.dot(cam.quaternion)) > .99995 && last.fov === cam.fov) return; last.p.copy(cam.position); last.q.copy(cam.quaternion); last.fov = cam.fov;
    F.setFromProjectionMatrix(M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), THREE.WebGLCoordinateSystem, cam.reversedDepth); for (const l of lods) l.n = 0; const zoom = Math.tan(cam.fov * Math.PI / 360) / .4877;
    for (const c of boxes) { // 倒影要用到镜头上下翻过去的那一半，所以只看左右，不看上下：把盒子换成一个很高的球
      c.b.getBoundingSphere(S); const dz = Math.abs(S.center.z - cam.position.z); S.radius += Math.min(dz, 260) * .5 + 40; if (!F.intersectsSphere(S)) continue;
      const d = c.b.distanceToPoint(cam.position) * zoom * (c.top ? .45 : 1); let k = 0; while (d > far[k]) k++; const l = lods[k]; l.a.array.set([c.i, c.j, l.s, 0], l.n++ * 4);
    }
    for (const l of lods) { l.g.instanceCount = l.n; if (l.n) { l.a.clearUpdateRanges(); l.a.addUpdateRange(0, l.n * 4); l.a.needsUpdate = true; } }
  } };
}

function farMesh(f, mat) {
  const { x, y, cell, n } = f.far, H = f.far.shown || f.far.H, P = new Float32Array(n * n * 3), I = []; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) P.set([x + i * cell, y + j * cell, H[j * n + i]], (j * n + i) * 3);
  const x1 = f.x0 + f.size, y1 = f.y0 + f.size, hid = (a, b) => (a >= f.x0 - 1 && a + cell <= x1 + 1 && b >= f.y0 - 1 && b + cell <= y1 + 1) || (a > -5200 && a + cell < 5200 && b > -5200 && b + cell < 5200);
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const o = j * n + i; if (hid(x + i * cell, y + j * cell) || Math.max(H[o], H[o + 1], H[o + n], H[o + n + 1]) < -1) continue; I.push(o, o + 1, o + n + 1, o, o + n + 1, o + n); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.name = '远山'; m.renderOrder = 2; m.frustumCulled = false; return m;
}

// 湖：和河用同一份倒影；没有流向，只有风吹出来的一片片横纹
function makeLakes(f, water) {
  const mat = new THREE.ShaderMaterial({
    name: '湖', transparent: true, uniforms: bindLight({ ...water.shared, ...f.uniforms }),
    vertexShader: 'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `${lightGLSL}${siteGLSL}${water.glsl}${fujiGLSL} varying vec3 vP;
      void main() {
        vec2 p = vP.xy; vec3 V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime, depth = clamp(vP.z - fjHeight(p), 0.0, 6.0), vis = wbVis(vP, vec3(0.0, 0.0, 1.0));
        vec2 f = normalize(cameraPosition.xy - p + 1e-3), m = vec2(dot(p, vec2(-.62, .78)), dot(p, vec2(.78, .62))); // m.y 顺风
        float t1 = texture2D(wbDab, vec2(m.x / 26.0, (m.y - t * .35) / 74.0)).r, t2 = texture2D(wbDab, vec2(m.x / 7.6 + .37, (m.y - t * .5) / 24.0 + .2)).r, t3 = texture2D(wbDab, vec2(m.x / 90.0 + .1, (m.y - t * .8) / 260.0)).r, b = texture2D(wbBrush, p / 3.7 + vec2(t * .010, -t * .016)).r;
        float graze = pow(1.0 - max(V.z, 0.0), 2.6), farK = smoothstep(60.0, 420.0, d), nearK = 1.0 - smoothstep(24.0, 90.0, d), breeze = smoothstep(.42, .66, wbN2(p / 240.0 + t * .012) * .65 + wbN2(p / 75.0 - t * .01) * .35); // breeze：起风的一片水面碎，没风的一片像镜子
        float w1 = floor((mix(mix(t1, t2, nearK * .6), t3, farK) - .5) * 9.0 + .5) / 9.0; vec2 wob = vec2(w1 * .008, abs(w1) * .026) * (.35 + .9 * breeze) * (1.0 - .6 * farK);
        vec3 sky = mix(mix(wbSkyLow, wbSkyMid, smoothstep(.02, .30, V.z)), wbSkyTop, smoothstep(.25, .85, V.z) * .8), refl = abs(vP.z - wbMirrorZ) < 1.5 ? wbReflect(vP, V, vec3(0.0, 0.0, 1.0), wob) : sky, bed = mix(vec3(.24, .23, .13), vec3(.075, .25, .23), smoothstep(.1, 1.1, depth)) * (.84 + .32 * wbCut2(b, .53)), body = mix(bed, vec3(.030, .175, .270), smoothstep(.5, 3.6, depth));
        body = mix(body * vec3(.42, .52, .66), body, vis) * wbMoodMul(vis);
        vec3 c = mix(body, refl, clamp(.42 + graze * .62, 0.0, .96)); float tw = mix(mix(t1, t2, nearK * .5), t3, farK * .7);
        float near01 = 1.0 - smoothstep(900.0, 2600.0, d); c = mix(c, c * vec3(.66, .79, .87), (1.0 - wbCut2(tw, .36)) * (.18 + .42 * breeze) * near01); c = mix(c, c * 1.08 + wbSkyLow * .11, near01 * wbCut2(tw, .72) * (.10 + .40 * breeze) * smoothstep(.6, 2.4, cameraPosition.z - vP.z));
        vec3 white = mix(mix(wbShade * 1.7, wbSkyLow * .62, .5), wbLight * vec3(.86, .92, .92), vis); c = mix(c, white, wbCut2(t2, .93) * breeze * smoothstep(14.0, 45.0, d) * (1.0 - smoothstep(120.0, 320.0, d)) * .32);
        float shore = 1.0 - smoothstep(.02, .24, depth + (b - .5) * .16 + sin(t * .8 + p.x * .13) * .04); c = mix(c, white, shore * wbCut2(b + sin(t * .7 + p.y * .2) * .06, .47) * .66); c = mix(c, white, max(wbRingLines(p) * .62, wbBathe(p)) * .85);
        vec3 N = normalize(vec3((texture2D(wbBrush, p * .22 + t * .02).r - .5) * .5, (texture2D(wbBrush, p.yx * .22 - t * .025).r - .5) * .5, 1.0)); c += wbSunCol * smoothstep(.55, .75, pow(max(dot(reflect(-V, N), wbSunDir), 0.0), 140.0)) * vis * (1.0 - smoothstep(300.0, 1500.0, d)) * .8;
        c += wbFireGlint(vP, V, N, 30.0) * (.25 + 1.2 * wbCut2(t2, .66)) * .28; // 花火的碎光
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), mix(wbCut2(depth + (b - .5) * .10 * nearK, .035), 1.0, smoothstep(60.0, 200.0, d)));
        #include <colorspace_fragment>
      }` });
  const group = new THREE.Group(); group.name = '富士诸湖';
  for (const L of f.lakes) { // 轮廓往外放 9 米，钻进岸坎下面
    const S = L.shape, c = S.reduce((a, p) => [a[0] + p[0] / S.length, a[1] + p[1] / S.length], [0, 0]), out = S.map((p, i) => { const a = S[(i + S.length - 1) % S.length], b = S[(i + 1) % S.length], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, s = THREE.ShapeUtils.area(S.map(q => new THREE.Vector2(...q))) > 0 ? 1 : -1; return new THREE.Vector2(p[0] + dy / l * 13 * s, p[1] - dx / l * 13 * s); });
    const g = new THREE.ShapeGeometry(new THREE.Shape(out)); g.translate(0, 0, L.level); g.deleteAttribute('uv'); if (g.index) { const a = g.index.array, p = g.attributes.position.array, [i, j, k] = a; if ((p[j * 3] - p[i * 3]) * (p[k * 3 + 1] - p[i * 3 + 1]) - (p[j * 3 + 1] - p[i * 3 + 1]) * (p[k * 3] - p[i * 3]) < 0) a.reverse(); }
    const m = new THREE.Mesh(g, mat); m.name = L.name; m.renderOrder = 3; m.layers.set(1); group.add(m);
  }
  return group;
}

// 山顶的雪烟：风从火口沿刮起积雪，贴着背风坡拖成一道，边走边散（图 3）
function makePlume(f, T) {
  const N = 46, g = new THREE.InstancedBufferGeometry(), a = new Float32Array(N * 4), h = i => { const v = Math.sin(i * 127.1) * 43758.5453; return v - Math.floor(v); }; g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (let i = 0; i < N; i++) { const t = h(i + 1) * 6.283, r = 92; a.set([f.summit[0] + Math.cos(t) * r, f.summit[1] + Math.sin(t) * r, 0, i / N], i * 4); a[i * 4 + 2] = f.height(a[i * 4], a[i * 4 + 1]) + 3; } g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = N;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '雪烟', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbStone: { value: T }, fjBox: f.uniforms.fjBox, fjTop: f.uniforms.fjTop }),
    vertexShader: `${lightGLSL} attribute vec4 iA; varying vec2 vQ; varying vec3 vP; varying float vL, vS;
      void main() { float life = fract(iA.w + wbTime * .021); vL = life; vS = iA.w * 91.0; vQ = position.xy; float run = life * 520.0; vec3 c = iA.xyz + vec3(wbWindDir * run + vec2(-wbWindDir.y, wbWindDir.x) * sin(vS) * 60.0 * life, 34.0 * sin(life * 3.1416) - run * .10 + 8.0);
        vec3 to = normalize(cameraPosition - c), s = normalize(cross(vec3(0., 0., 1.), to)), u = cross(to, s), w = normalize(vec3(wbWindDir, -.10)); vec3 ax = normalize(s * (dot(s, w) + .25 * sign(dot(s, w) + 1e-4)) + u * dot(u, w)), ay = cross(to, ax); float size = mix(16.0, 92.0, pow(life, .7));
        vP = c + ax * position.x * size * 1.9 + ay * position.y * size * .62; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `${lightGLSL} uniform vec4 fjBox; uniform vec3 fjTop; uniform sampler2D wbStone; varying vec2 vQ; varying vec3 vP; varying float vL, vS; ${fujiHazeGLSL}
      void main() { float k = texture2D(wbStone, vQ * vec2(.16, .30) + vec2(vS - wbTime * .015, vS * .37)).r, e = 1.0 - length(vQ) + (k - .5) * 1.3, a = smoothstep(.22, .62, e) * smoothstep(0.0, .10, vL) * (1.0 - smoothstep(.35, 1.0, vL)) * .34 * (.4 + .6 * wbWindPower) * smoothstep(110.0, 620.0, distance(vP, cameraPosition)); if (a < .01) discard;
        vec3 c = mix(wbMid * vec3(.86, .92, 1.02), wbLight * vec3(.92, .93, .92), smoothstep(.35, .60, k + vQ.y * .25)); gl_FragColor = vec4(fjHaze(c, vP, cameraPosition), a);
        #include <colorspace_fragment>
      }` })); m.name = '雪烟'; m.frustumCulled = false; m.renderOrder = 4; return m;
}

export async function createFujiLand(ctx) {
  const { scene, terrain, camera, water, land } = ctx, f = terrain.fuji, [cliff, meadow] = await Promise.all([loadTile('TEX_Cliff'), loadTile('TEX_Ground_Meadow')]);
  const mats = landMaterials(f, { stone: tile('TEX_M4_Stone_brk.jpg', false), cliff, cliffMean: meanColor(cliff.image), meadow, meadowMean: meanColor(meadow.image), site: land.uniforms });
  f.moundMat = mats.mound; const chunks = makeChunks(f, mats.land), lakes = makeLakes(f, water), group = new THREE.Group(); group.name = '富士山'; f.grass.ready(ctx.gl); ctx.warm?.alt(chunks.group.children[0], mats.pit); ctx.warm?.alt(chunks.group.children[0], mats.bore); ctx.warm?.alt(chunks.group.children[0], mats.both); group.add(chunks.group, farMesh(f, mats.far), lakes, makePlume(f, tile('TEX_M4_Stone_brk.jpg', false))); scene.add(group);
  // 挖空一栋房子底下的地：at = { x, y, yaw, x0, y0, x1, y1 }，房子自己的坐标；给空值填回去
  const lots0 = Object.values(f.sights || {}).filter(s => s.dig).map(s => { const [a, b, c, d] = s.box, u = (a + b) / 2, v = c + .7, q = Math.cos(s.yaw), n = Math.sin(s.yaw); return { x: s.x + u * q - v * n, y: s.y + u * n + v * q, z: s.z - 14, yaw: s.yaw + Math.PI / 2, half: (b - a) / 2 - .3, high: 60, long: d - c - 1 }; }); // 挖过的景点整块不画地形
  let dug = false, holes = false; const dress = () => { const m = dug ? holes ? mats.both : mats.pit : holes ? mats.bore : mats.land; for (const c of chunks.group.children) c.material = m; };
  // 隧道口登记在 f.bores（ways.js）：离镜头最近的三个写进着色器
  const bore = eye => { const near = [...(f.bores || []), ...lots0].map(b => [Math.hypot(b.x - eye.x, b.y - eye.y), b]).filter(b => b[0] < 420).sort((a, b) => a[0] - b[0]).slice(0, 3), U = f.uniforms; for (let i = 0; i < 3; i++) { const b = near[i]?.[1]; if (b) { U.fjBore.value[i].set(b.x, b.y, Math.cos(b.yaw), Math.sin(b.yaw)); U.fjBoreSize.value[i].set(b.half, b.high, b.z, b.long); } else U.fjBore.value[i].set(1e9, 0, 1, 0); } if (holes !== near.length > 0) { holes = near.length > 0; dress(); } };
  let turn = 0; const pit = at => { const U = f.uniforms; if (at) { U.fjPit.value.set(at.x, at.y, Math.cos(at.yaw), Math.sin(at.yaw)); U.fjPitBox.value.set(at.x0, at.y0, at.x1, at.y1); } dug = !!at; dress(); };
  return { group, f, mats, chunks, pit, update() { chunks.update(camera); const p = camera.position; if (turn++ % 12 === 0) bore(p); f.grass.update(p.x, p.y, p.z - Math.max(terrain.height(p.x, p.y), 0)); } };
}
