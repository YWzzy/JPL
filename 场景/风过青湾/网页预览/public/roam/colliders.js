// 碰撞：房屋、树干、石墙登记成带朝向的盒子和圆柱，地板、屋面、桥面登记成能站的三角面，按 8 米格子查找。
const CELL = 8, SEAM = .08 /* 可站的三角片往外放宽几厘米，片与片之间的细缝漏不下人 */, key = (i, j) => i * 73856093 ^ j * 19349663;

// 画出来有屋面、雨棚、招牌顶，资产里却没给可站面的地方：照模型量出每 25 厘米一格的顶面高度，补成能站的面。
// pieces：[{ parts, matrix }]，cols、walks 是同一坐标系里已有的碰撞；没有要补的返回 null。细杆、薄板不到 75 厘米宽的不补，草木、布帘不算屋面
const SOFT = /leaf|plant|moss|cloth|noren|water|snow|smoke|glass/i, RC = .25;
// walls：从这个高度往上，模型里的立墙（两层屋面之间的那截、阁楼墙）也量出来挡人，压在上层屋檐底下的那段下层屋面也补上（under）；楼上走得进去的房子不要给
export function roofGaps(pieces, cols, walks, { low = 1.8, walls = Infinity } = {}) {
  const tris = [], b = [1e9, 1e9, -1e9, -1e9]; let top = -1e9;
  for (const { parts, matrix } of pieces) { const e = matrix.elements; for (const { geometry: g, mat } of parts) { if (SOFT.test(mat)) continue; const p = g.attributes.position.array, ix = g.index.array, W = new Float32Array(p.length); for (let i = 0; i < p.length; i += 3) { const x = p[i], y = p[i + 1], z = p[i + 2]; W[i] = e[0] * x + e[4] * y + e[8] * z + e[12]; W[i + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; W[i + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; b[0] = Math.min(b[0], W[i]); b[1] = Math.min(b[1], W[i + 1]); b[2] = Math.max(b[2], W[i]); b[3] = Math.max(b[3], W[i + 1]); top = Math.max(top, W[i + 2]); } tris.push([W, ix]); } }
  if (top < low) return null; const x0 = b[0] - RC, y0 = b[1] - RC, nx = Math.ceil((b[2] - x0) / RC) + 2, ny = Math.ceil((b[3] - y0) / RC) + 2, N = nx * ny, ring = [-nx - 1, -nx, -nx + 1, -1, 0, 1, nx - 1, nx, nx + 1], inner = fn => { for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) fn(j * nx + i); };
  const layer = roof => { // roof：上面那层屋面的高度，只看它底下一米二以外的；第一层不给
  const seen = new Float32Array(N).fill(-1e4), have = new Float32Array(N).fill(-1e4), lay = (P, a, c, d, to) => { // 一片三角面盖到的格子记下高度，取最高
    const ax = (P[a] - x0) / RC, ay = (P[a + 1] - y0) / RC, bx = (P[c] - x0) / RC, by = (P[c + 1] - y0) / RC, cx = (P[d] - x0) / RC, cy = (P[d + 1] - y0) / RC, den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); if (roof && to === seen ? den < 1e-6 : Math.abs(den) < 1e-6) return;
    for (let j = Math.max(0, Math.ceil(Math.min(ay, by, cy))), j1 = Math.min(ny - 1, Math.floor(Math.max(ay, by, cy))); j <= j1; j++) for (let i = Math.max(0, Math.ceil(Math.min(ax, bx, cx))), i1 = Math.min(nx - 1, Math.floor(Math.max(ax, bx, cx))); i <= i1; i++) { const u = ((by - cy) * (i - cx) + (cx - bx) * (j - cy)) / den, v = ((cy - ay) * (i - cx) + (ax - cx) * (j - cy)) / den; if (u < -1e-3 || v < -1e-3 || u + v > 1.001) continue; const z = u * P[a + 2] + v * P[c + 2] + (1 - u - v) * P[d + 2], o = j * nx + i; if (z > to[o] && !(roof && z > roof[o] - 1.2)) to[o] = z; }
  };
  for (const [W, ix] of tris) for (let t = 0; t < ix.length; t += 3) lay(W, ix[t] * 3, ix[t + 1] * 3, ix[t + 2] * 3, seen); for (const { tri } of walks) for (let t = 0; t + 8 < tri.length; t += 9) lay(tri, t, t + 3, t + 6, have);
  for (const q of cols) { const c = Math.cos(q.yaw || 0), s = Math.sin(q.yaw || 0), r = Math.hypot(q.h[0], q.h[1]); for (let j = Math.max(0, Math.floor((q.c[1] - r - y0) / RC)); j <= Math.min(ny - 1, (q.c[1] + r - y0) / RC); j++) for (let i = Math.max(0, Math.floor((q.c[0] - r - x0) / RC)); i <= Math.min(nx - 1, (q.c[0] + r - x0) / RC); i++) { const dx = x0 + i * RC - q.c[0], dy = y0 + j * RC - q.c[1]; if (Math.abs(dx * c + dy * s) <= q.h[0] && Math.abs(-dx * s + dy * c) <= q.h[1] && !(roof && q.c[2] + q.h[2] > roof[j * nx + i] - 1.2)) have[j * nx + i] = Math.max(have[j * nx + i], q.c[2] + q.h[2]); } }
  const bare = new Uint8Array(N), core = new Uint8Array(N), on = new Uint8Array(N), h = new Float32Array(N).fill(-1e4);
  for (let o = 0; o < N; o++) bare[o] = seen[o] > low && have[o] < seen[o] - .35 ? 1 : 0; let n = 0;
  inner(o => { if (ring.every(d => bare[o + d])) core[o] = 1; }); inner(o => { if (bare[o] && ring.some(d => core[o + d])) { on[o] = 1; n++; } });
  // 屋脊、天沟、两片屋面的接缝：窄，但四周都是差不多高的屋面，人会从缝里掉下去，也补上
  for (let k = 0; k < 2; k++) { const add = []; for (let j = 2; j < ny - 2; j++) for (let i = 2; i < nx - 2; i++) { const o = j * nx + i; if (!bare[o] || on[o]) continue; let m = 0; for (let v = -2; v <= 2; v++) for (let u = -2; u <= 2; u++) { const q = o + v * nx + u, z = on[q] ? seen[q] : have[q]; if (z > low && Math.abs(z - seen[o]) < 1) m++; } if (m > 4) add.push(o); } for (const o of add) { on[o] = 1; n++; } }
  if (!n && !roof) return null;
  inner(o => { if (!on[o]) return; const l = ring.filter(d => on[o + d]).map(d => seen[o + d]).sort((a, c) => a - c); h[o] = Math.max(l[l.length >> 1], Math.min(seen[o], l[l.length >> 1] + .3)); }); // 取中位数，天线、脊饰这些尖儿不算
  for (let k = 0; k < 2; k++) { const add = []; inner(o => { if (h[o] > -1e3) return; const l = ring.filter(d => h[o + d] > -1e3); if (l.length) add.push([o, l.reduce((a, d) => a + h[o + d], 0) / l.length]); }); for (const [o, z] of add) h[o] = z; } // 边上往外延两格，插值时不会掉下去
  return { seen, on, h, n };
  };
  const A = layer(null); if (!A) return null; const span = { x0, y0, x1: x0 + (nx - 1) * RC, y1: y0 + (ny - 1) * RC, nx, ny }, more = []; if (walls < top) for (let L = A; more.length < 4 && (L = layer(L.seen)).n;) more.push(L); // 一层压一层的屋檐，逐层往下剥
  let lo = null, hi = null; if (walls < top) { // 每格一列小段，近乎竖直的面扫过的段打上记号，连着七十五厘米以上才算墙（椽头、封檐板不算）
    const nb = Math.ceil((top - walls) / RC) + 1, bit = new Uint8Array(N * nb), at = (W, a, k) => W[a * 3 + k]; lo = new Float32Array(N).fill(1e4); hi = new Float32Array(N).fill(-1e4);
    for (const [W, ix] of tris) for (let t = 0; t < ix.length; t += 3) {
      const [a, b, c] = [ix[t], ix[t + 1], ix[t + 2]], az = at(W, a, 2), bz = at(W, b, 2), cz = at(W, c, 2); if (Math.max(az, bz, cz) < walls) continue; const ux = at(W, b, 0) - at(W, a, 0), uy = at(W, b, 1) - at(W, a, 1), uz = bz - az, vx = at(W, c, 0) - at(W, a, 0), vy = at(W, c, 1) - at(W, a, 1), vz = cz - az, px = uy * vz - uz * vy, py = uz * vx - ux * vz, pz = ux * vy - uy * vx; if (Math.abs(pz) > .35 * Math.hypot(px, py, pz)) continue;
      const m = Math.max(1, Math.ceil(Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(ux - vx, uy - vy, uz - vz)) / (RC * .5))); for (let i = 0; i <= m; i++) for (let j = 0; i + j <= m; j++) { const u = i / m, v = j / m, k = Math.floor((az + uz * u + vz * v - walls) / RC); if (k >= 0) bit[(Math.round((at(W, a, 1) + uy * u + vy * v - y0) / RC) * nx + Math.round((at(W, a, 0) + ux * u + vx * v - x0) / RC)) * nb + k] = 1; }
    }
    for (let o = 0; o < N; o++) for (let k = 0, s = -1, e = -9; k <= nb + 1; k++) { if (k < nb && bit[o * nb + k]) { if (s < 0) s = k; e = k; } else if (s >= 0 && k - e > 1) { if (e - s >= 2 && (e - s + 1) * RC > hi[o] - lo[o]) { lo[o] = walls + s * RC; hi[o] = walls + (e + 1) * RC; } s = -1; } }
  }
  return { ...span, on: A.on, h: A.h, count: A.n, lo, hi, walls, under: more.map(L => ({ ...span, on: L.on, h: L.h })) };
}

export function makeColliders(terrain) {
  const solid = new Map(), decks = new Map(), all = { boxes: 0, cyls: 0, tris: 0 };
  const put = (map, x0, y0, x1, y1, o) => { for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(y0 / CELL); j <= Math.floor(y1 / CELL); j++) { const k = key(i, j); if (!map.has(k)) map.set(k, []); map.get(k).push(o); } };
  const cell = (map, x, y) => map.get(key(Math.floor(x / CELL), Math.floor(y / CELL)));
  // 会动的甲板（船）：每帧跟着船走，不进格子，走近了才查。layers 是 roofGaps 量出来的一层层面
  const movers = new Set(), afloat = (x, y) => { let l = cell(decks, x, y) || none; if (movers.size) for (const m of movers) if (Math.abs(x - m.x) < m.r && Math.abs(y - m.y) < m.r) l = l.concat(m.layers); return l; };
  const none = [], BLOCK = { box: true, x: 0, y: 0, hx: 9, hy: 9 }; let mark = 0;
  const near = (x, y, r, fn) => { // 半径 r 内登记过的固体，每个只回调一次
    mark++;
    for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let j = Math.floor((y - r) / CELL); j <= Math.floor((y + r) / CELL); j++) for (const s of solid.get(key(i, j)) || none) if (s.mark !== mark && s.enabled) { s.mark = mark; fn(s); }
  };
  // 可站面是三角片：over 看 (x, y) 在不在片内，plane 求片所在平面在 (x, y) 处的高度
  // 补出来的屋面（roof）是一张高度格子：on 说这一格有没有，h 是高度
  const roofAt = (d, x, y) => { const g = d.roof, c = g.rc || RC /* 景点自带的地面量得更细 */, dx = x - d.x, dy = y - d.y, u = Math.max(0, Math.min(g.nx - 1.001, (dx * d.cos + dy * d.sin - g.x0) / c)), v = Math.max(0, Math.min(g.ny - 1.001, (-dx * d.sin + dy * d.cos - g.y0) / c)), i = u | 0, j = v | 0, fu = u - i, fv = v - j, o = j * g.nx + i; return { g, fu, fv, o, near: o + (fu > .5 ? 1 : 0) + (fv > .5 ? g.nx : 0) }; };
  const plane = (d, x, y) => { if (d.roof) { const { g, fu, fv, o } = roofAt(d, x, y), { h, nx } = g; return d.z + (h[o] * (1 - fu) + h[o + 1] * fu) * (1 - fv) + (h[o + nx] * (1 - fu) + h[o + nx + 1] * fu) * fv; } const { t, den } = d, a = ((t[4] - t[7]) * (x - t[6]) + (t[6] - t[3]) * (y - t[7])) / den, b = ((t[7] - t[1]) * (x - t[6]) + (t[0] - t[6]) * (y - t[7])) / den; return a * t[2] + b * t[5] + (1 - a - b) * t[8]; };
  const over = (d, x, y) => { if (x < d.x0 || x > d.x1 || y < d.y0 || y > d.y1) return false; if (d.roof) { const q = roofAt(d, x, y); return q.g.on[q.near] === 1; } const { t, den } = d, a = ((t[4] - t[7]) * (x - t[6]) + (t[6] - t[3]) * (y - t[7])) / den, b = ((t[7] - t[1]) * (x - t[6]) + (t[0] - t[6]) * (y - t[7])) / den; return a >= -d.ea && b >= -d.eb && a + b <= 1 + d.ec; };
  // 墙的碰撞盒只到檐口，山墙上半截、阁楼是空的。墙顶贴着屋面的（capped），把墙一直算到头上那层屋面为止，不能从山墙钻进阁楼
  const roofOver = (x, y, z) => { let h = -Infinity; for (const d of afloat(x, y)) if (over(d, x, y)) { const q = plane(d, x, y); if (q > h && q > z - .3 && q < z + 9) h = q; } return h; };
  const capped = s => { if (s.capped === undefined) { let slab = 0; s.capped = false; if (s.box && !s.sheer && s.z1 - s.z0 > 1.2) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const u = i * s.hx * .94, v = j * s.hy * .94, x = s.x + u * s.cos - v * s.sin, y = s.y + u * s.sin + v * s.cos; let own = false, room = false; for (const d of afloat(x, y)) if (over(d, x, y)) { const h = plane(d, x, y) - s.z1; if (h > -.6 && h < .9) s.capped = true; if (Math.abs(h) < .2) own = true; else if (h > 1.5 && h < 9) room = true; } if (own && room) slab++; } if (slab > 2 && Math.min(s.hx, s.hy) > .5) s.capped = false; /* 门廊的石台：顶上是地面，隔着一人高才是屋檐，不能当成一直顶到屋檐的墙 */ } return s.capped; };
  const onRoof = (p, z) => { for (const d of afloat(p.x, p.y)) if (over(d, p.x, p.y)) { const h = plane(d, p.x, p.y); if (h > z - .8 && h < p.z + .25) return true; } return false; }; // 人已经在这堵墙头上的屋面之上
  // 从模型量出来的高处立墙：一格当一根 25 厘米见方的柱子，把人推开
  // 一格里有好几段的（at，沉船那样整件照模型量的）：第 o 格是 at[o] 到 at[o + 1] 那几段，box 是这一段在格子里占的地方，thin 是栏杆、缆绳这类细件
  const tier = (pos, r, height, step) => { for (const d of afloat(pos.x, pos.y)) { const g = d.roof, { at, box } = g || none; if (!g?.lo || pos.z < d.z + g.walls - 1) continue; const reach = at ? r + .09 : r; /* 照真轮廓量的，手脚比身子伸得远，多留一点 */
    const dx = pos.x - d.x, dy = pos.y - d.y, u = dx * d.cos + dy * d.sin, v = -dx * d.sin + dy * d.cos, i = Math.round((u - g.x0) / RC), j = Math.round((v - g.y0) / RC); let ex = 0, ey = 0, most = 0;
    for (let b = Math.max(0, j - 2); b <= Math.min(g.ny - 1, j + 2); b++) for (let a = Math.max(0, i - 2); a <= Math.min(g.nx - 1, i + 2); a++) { const o = b * g.nx + a; for (let s = at ? at[o] : o, e = at ? at[o + 1] : o + 1; s < e; s++) { if (pos.z + step + (at && g.hi[s] - g.lo[s] < .08 ? .16 : 0) /* 踏步这样的薄板，腿抬得过去 */ > d.z + g.hi[s] || pos.z + height - (at ? .03 : 0) < d.z + g.lo[s]) continue; const cx = u - g.x0 - a * RC, cy = v - g.y0 - b * RC, qx = cx - (at ? Math.max(box[s * 4], Math.min(box[s * 4 + 1], cx)) : Math.max(-RC / 2, Math.min(RC / 2, cx))), qy = cy - (at ? Math.max(box[s * 4 + 2], Math.min(box[s * 4 + 3], cy)) : Math.max(-RC / 2, Math.min(RC / 2, cy))), l = Math.hypot(qx, qy); if (l >= reach) continue; const k = reach - l, m = l > 1e-4 ? l : Math.hypot(cx, cy) || 1, wx = l > 1e-4 ? qx : cx, wy = l > 1e-4 ? qy : cy; ex += wx / m * k; ey += wy / m * k; most = Math.max(most, k); } }
    const l = Math.hypot(ex, ey); if (most > 0 && l > 1e-5) return { x: (ex * d.cos - ey * d.sin) / l, y: (ex * d.sin + ey * d.cos) / l, pen: most }; } return null; };
  // 这一点在不在（或贴着）照模型量出来的实心段里；细件不算
  const packed = (d, x, y, z, e = .12) => { const g = d.roof, { at, box, thin } = g, dx = x - d.x, dy = y - d.y, u = (dx * d.cos + dy * d.sin - g.x0) / RC, v = (-dx * d.sin + dy * d.cos - g.y0) / RC, i = Math.round(u), j = Math.round(v); for (let b = Math.max(0, j - 1); b <= Math.min(g.ny - 1, j + 1); b++) for (let a = Math.max(0, i - 1); a <= Math.min(g.nx - 1, i + 1); a++) for (let o = b * g.nx + a, s = at[o]; s < at[o + 1]; s++) { if (thin[s] || z < d.z + g.lo[s] - e || z > d.z + g.hi[s] + e) continue; const p = (u - a) * RC, q = (v - b) * RC; if (p > box[s * 4] - e && p < box[s * 4 + 1] + e && q > box[s * 4 + 2] - e && q < box[s * 4 + 3] + e) return true; } return false; };
  const api = {
    stats: all,
    addBox({ c, h, yaw = 0 }) {
      const s = { box: true, x: c[0], y: c[1], z0: c[2] - h[2], z1: c[2] + h[2], hx: h[0], hy: h[1], cos: Math.cos(yaw), sin: Math.sin(yaw), sheer: Math.max(h[0], h[1]) < .3 || (Math.min(h[0], h[1]) <= .1 && h[2] < .8), enabled: true, mark: 0 }, r = Math.hypot(h[0], h[1]);
      put(solid, s.x - r, s.y - r, s.x + r, s.y + r, s); all.boxes++; return s;
    },
    addCyl({ x, y, z0, z1, r }) { const s = { box: false, x, y, z0, z1, r, sheer: r < .3, enabled: true, mark: 0 }; put(solid, x - r, y - r, x + r, y + r, s); all.cyls++; return s; },
    addWalk({ tri }) { // 返回登记的片，拆房间时好拿掉
      const made = [];
      for (let i = 0; i + 8 < tri.length; i += 9) {
        const t = tri.slice(i, i + 9), den = (t[4] - t[7]) * (t[0] - t[6]) + (t[6] - t[3]) * (t[1] - t[7]); if (Math.abs(den) < 1e-6) continue;
        const e = (a, b) => Math.min(.5, SEAM * Math.hypot(t[a] - t[b], t[a + 1] - t[b + 1]) / Math.abs(den)), d = { t, den, ea: e(3, 6), eb: e(0, 6), ec: e(0, 3), x0: Math.min(t[0], t[3], t[6]) - SEAM, y0: Math.min(t[1], t[4], t[7]) - SEAM, x1: Math.max(t[0], t[3], t[6]) + SEAM, y1: Math.max(t[1], t[4], t[7]) + SEAM }; put(decks, d.x0, d.y0, d.x1, d.y1, d); all.tris++; made.push(d);
      }
      return made;
    },
    // 把 roofGaps 量出来的屋面摆到 (x, y, z)、朝向 yaw 处；同一种房子共用一张格子
    addRoof(roof, x, y, z, yaw = 0) {
      if (!roof) return null; const c = Math.cos(yaw), s = Math.sin(yaw), xs = [], ys = []; for (const u of [roof.x0, roof.x1]) for (const v of [roof.y0, roof.y1]) { xs.push(x + u * c - v * s); ys.push(y + u * s + v * c); }
      const d = { roof, x, y, z, cos: c, sin: s, x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) }; put(decks, d.x0, d.y0, d.x1, d.y1, d); all.roofs = (all.roofs || 0) + 1; d.below = (roof.under || []).map(u => api.addRoof(u, x, y, z, yaw)).filter(Boolean); /* 底下几层屋檐，拆的时候一起拆 */ return d;
    },
    // 登记一条船：roof 是 roofGaps 的结果，r 多大范围内要查它。之后每帧用 move 报位置
    addMover(roof, r) { if (!roof) return null; const span = { x0: -Infinity, y0: -Infinity, x1: Infinity, y1: Infinity }, m = { x: 1e9, y: 1e9, r, layers: [roof, ...(roof.under || [])].map(g => ({ roof: g, x: 1e9, y: 1e9, z: 0, cos: 1, sin: 0, ...span })), move(x, y, z, yaw) { m.x = x; m.y = y; const c = Math.cos(yaw), n = Math.sin(yaw); for (const d of m.layers) { d.x = x; d.y = y; d.z = z; d.cos = c; d.sin = n; } }, /* 人脚下踩的是不是它 */ under: p => m.layers.some(d => over(d, p.x, p.y) && Math.abs(plane(d, p.x, p.y) - p.z) < .35) }; movers.add(m); return m; },
    // 拿掉临时登记的东西（室内的墙和家具）
    remove(solids, tris) {
      const flat = [], dig = d => { flat.push(d); d.below?.forEach(dig); }; tris.forEach(dig); const gone = new Set([...solids, ...flat]), touch = (keys, x0, y0, x1, y1) => { for (let i = Math.floor(x0 / CELL); i <= Math.floor(x1 / CELL); i++) for (let j = Math.floor(y0 / CELL); j <= Math.floor(y1 / CELL); j++) keys.add(key(i, j)); }, A = new Set(), B = new Set(); // 只翻它们自己占着的格子，每格翻一次
      for (const s of solids) { const r = s.box ? Math.hypot(s.hx, s.hy) : s.r; touch(A, s.x - r, s.y - r, s.x + r, s.y + r); s.box ? all.boxes-- : all.cyls--; } for (const d of flat) { touch(B, d.x0, d.y0, d.x1, d.y1); d.roof ? all.roofs-- : all.tris--; }
      for (const [map, keys] of [[solid, A], [decks, B]]) for (const k of keys) { const l = map.get(k); if (!l) continue; const rest = l.filter(o => !gone.has(o)); if (rest.length === l.length) continue; rest.length ? map.set(k, rest) : map.delete(k); }
    },
    // 这一点脚下最高的可站面：不高于 z + step。没有就返回地形。out.deck 说明站在哪
    floor(x, y, z = 1e9, step = .5, out = null) {
      let best = terrain.height(x, y), deck = false;
      for (const d of afloat(x, y)) if (over(d, x, y)) { const h = plane(d, x, y); if (h > best && h <= z + step) { best = h; deck = true; } }
      for (const s of cell(solid, x, y) || none) { // 石墙、箱子的顶也能站
        if (!s.enabled || s.z1 > z + step || s.z1 <= best) continue;
        if (s.box) { const dx = x - s.x, dy = y - s.y; if (Math.abs(dx * s.cos + dy * s.sin) > s.hx || Math.abs(-dx * s.sin + dy * s.cos) > s.hy) continue; } else if (Math.hypot(x - s.x, y - s.y) > s.r) continue;
        best = s.z1; deck = true;
      }
      if (out) { out.deck = deck; } return best;
    },
    // 头顶最近的一层屋面或楼板（高于 z），没有就是无穷高。起跳、飞行时不从下面穿出去
    ceil(x, y, z) { let low = Infinity; for (const d of afloat(x, y)) if (over(d, x, y)) { const h = plane(d, x, y); if (h > z && h < low) low = h; } for (const d of afloat(x, y)) if (d.roof?.at) { const g = d.roof, o = roofAt(d, x, y).near; for (let s = g.at[o]; s < g.at[o + 1]; s++) if (!g.thin[s] && d.z + g.lo[s] > z) low = Math.min(low, d.z + g.lo[s]); } return low; },
    // 把一个竖直胶囊（半径 r，脚底 pos.z，高 height）推出固体。低于 step 的台沿不挡路。返回是否碰到，法线写进 hit。
    // from：这一步之前在哪。陷进墙里时推回原来那一侧；不给就推向近的一侧，薄墙会把人推到对面屋里去
    push(pos, r, height = 1.4, step = .42, hit = null, from = null) {
      let touched = false;
      for (let n = 0; n < 3; n++) {
        let moved = false;
        near(pos.x, pos.y, r + .1, s => {
          if (pos.z + height < s.z0 || (pos.z + step > s.z1 && !capped(s))) return;
          let nx, ny, pen;
          if (s.box) {
            const dx = pos.x - s.x, dy = pos.y - s.y, lx = dx * s.cos + dy * s.sin, ly = -dx * s.sin + dy * s.cos, qx = Math.max(-s.hx, Math.min(s.hx, lx)), qy = Math.max(-s.hy, Math.min(s.hy, ly)); let ex = lx - qx, ey = ly - qy, l = Math.hypot(ex, ey);
            if (l >= r) return;
            if (pos.z + step > s.z1) { const top = roofOver(s.x + qx * s.cos - qy * s.sin, s.y + qx * s.sin + qy * s.cos, s.z1); if (pos.z + step > top || (top < pos.z + .9 && onRoof(pos, s.z1) && api.ceil(pos.x, pos.y, pos.z + .3) === Infinity)) return; } // 站在这面屋顶上、只是坡面在墙那边高一点的不挡；头顶还有一层屋檐，说明站的是矮的那一截屋顶，照样挡
            if (l > 1e-5) { ex /= l; ey /= l; pen = r - l; } else if (from) { const ox = from.x - s.x, oy = from.y - s.y, fx = ox * s.cos + oy * s.sin, fy = -ox * s.sin + oy * s.cos; if (Math.abs(fx) - s.hx > Math.abs(fy) - s.hy) { ex = Math.sign(fx) || 1; ey = 0; pen = s.hx - lx * ex + r; } else { ex = 0; ey = Math.sign(fy) || 1; pen = s.hy - ly * ey + r; } } else { const px = s.hx - Math.abs(lx), py = s.hy - Math.abs(ly); if (px < py) { ex = Math.sign(lx) || 1; ey = 0; pen = px + r; } else { ex = 0; ey = Math.sign(ly) || 1; pen = py + r; } }
            nx = ex * s.cos - ey * s.sin; ny = ex * s.sin + ey * s.cos;
          } else { const dx = pos.x - s.x, dy = pos.y - s.y, l = Math.hypot(dx, dy); if (l >= r + s.r) return; nx = l > 1e-5 ? dx / l : 1; ny = l > 1e-5 ? dy / l : 0; pen = r + s.r - l; }
          pos.x += nx * pen; pos.y += ny * pen; moved = touched = true; if (hit) { hit.x = nx; hit.y = ny; hit.on = s; }
        });
        const t = tier(pos, r - .06, height, step); if (t) { pos.x += t.x * t.pen; pos.y += t.y * t.pen; moved = touched = true; if (hit) { hit.x = t.x; hit.y = t.y; hit.on = BLOCK; } }
        if (!moved) break;
      }
      return touched;
    },
    // 这一小步从 a 走到 p，有没有穿过屋面、楼板：从上面穿下去就托回面上（返回 1），从下面顶上去就压回面下（返回 -1）。
    // 只看终点脚下的高度不够：贴着陡屋面横着飞，一步之后屋面已经在头顶上了
    cover(a, p, head = 1.35) {
      let down = null, up = Infinity; const A = afloat(a.x, a.y), B = afloat(p.x, p.y);
      const test = d => { const hb = plane(d, p.x, p.y), db = p.z - hb, da = a.z - (d.roof && !over(d, a.x, a.y) ? hb : plane(d, a.x, a.y)); if (da >= -.2 && db < 0) { const t = da > 0 ? da / (da - db) : 0; if (over(d, p.x, p.y) || (!d.roof && over(d, a.x + (p.x - a.x) * t, a.y + (p.y - a.y) * t))) down = Math.max(down ?? -Infinity, hb); } else if (da < -.5 && db >= -.5 && over(d, p.x, p.y)) up = Math.min(up, hb); };
      for (const d of B) test(d); if (A !== B) for (const d of A) if (!B.includes(d)) test(d);
      if (down !== null) { const top = api.ceil(p.x, p.y, p.z); p.z = Math.max(p.z, top < down + .6 ? top : down); return 1; } if (up < Infinity) { p.z = Math.min(p.z, up - head); return -1; } return 0;
    },
    // 镜头和飞行预判用：从 a 看向 b，第一处被地形、固体、屋面或楼板挡住的比例（1 = 没挡）。
    // 细柱子、灯杆、小树干、矮栏杆（sheer）挡不住多少画面，不算；不然走过一排树，镜头会一伸一缩。trunks = false 时树干全都不算（飞行预判：树是绕开的，不是翻过去的）
    ray(a, b, r = .18, trunks = true) {
      const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, n = Math.max(4, Math.ceil(Math.hypot(dx, dy, dz) / .22));
      const shut = (t0, t1) => { // t0 处是通的，走到 t1 有没有碰上东西
        const x = a.x + dx * t1, y = a.y + dy * t1, z = a.z + dz * t1; let block = z < terrain.height(x, y) + .22; if (block) return true;
        near(x, y, r, s => { if (block || s.sheer || z < s.z0 - r || (z > s.z1 + r && !(capped(s) && z < roofOver(x, y, s.z1)))) return; if (s.box) { const px = x - s.x, py = y - s.y; block = Math.abs(px * s.cos + py * s.sin) < s.hx + r && Math.abs(-px * s.sin + py * s.cos) < s.hy + r; } else if (trunks) block = Math.hypot(x - s.x, y - s.y) < s.r + r * .5; });
        if (!block) for (const d of afloat(x, y)) if (over(d, x, y) && (z - plane(d, x, y)) * (a.z + dz * t0 - plane(d, a.x + dx * t0, a.y + dy * t0)) < 0) return true; /* 从屋面、楼板的一侧穿到了另一侧 */ if (!block) for (const d of afloat(x, y)) if (d.roof?.at && packed(d, x, y, z)) return true;
        return block;
      };
      for (let i = 1; i <= n; i++) if (shut((i - 1) / n, i / n)) { let lo = (i - 1) / n, hi = i / n; for (let k = 0; k < 5; k++) { const m = (lo + hi) / 2; if (shut(lo, m)) hi = m; else lo = m; } return lo; } // 折半找准位置，镜头才不会一格一格地跳
      return 1;
    },
  };
  return api;
}
