import * as THREE from 'three';

// 城里房屋的门。门画在房屋网格里，这里按门洞的位置把门扇的三角片从网格里分出来：外壳和门扇用的还是原来那些顶点，关着时和没拆过一模一样，一开就能动。
// 坐标：房子自己的，正面朝 −Y。u 是离门洞中线的横向距离，v 是从外墙面往屋里的深度。
// how：pair 引违门（两扇一前一后，一扇滑到另一扇跟前），double 对开，hinge 单开（铰链在 +u 一侧），barn 吊轨大门（整扇顺着轨道滑开）
const REACH = [-.075, .125], SOFT = /cloth|plant|leaf|print|sign|goods|lamp|lit|glass|pane|snow/i;
const MORE = { // rooms.json 里没登记正门的房型。leaf：门扇横向占哪一段（缺省就是门洞）；band：门扇在哪一层深度；sill：门槛有多高（缺省是门洞下沿）
  Flat5: { x: 11.4, y: -3.3, w: 1.1, z: .2, h: 2.1, how: 'double' },
  Barnlet: { x: -.19, y: -1.7, w: 1.52, z: .2, h: 1.95, how: 'barn', leaf: [-.98, .81], band: [-.22, -.056], top: .2, sill: .3, slide: 1.1 },
};

// 一种房型的正门：位置、尺寸、怎么开，开了以后人从哪一段走（gaps：[中线, 半宽]）
export function doorOf(kind, open = []) {
  const o = open.find(q => q[0] !== 'win' && Math.abs(q[3] + Math.PI / 2) < .3), d = MORE[kind] || (o && { x: o[1], y: o[2], w: o[4], z: o[5], h: o[6], how: o[0] === 'lattice' ? 'pair' : 'hinge' }); if (!d) return null;
  const e = d.w / 2, D = { kind, leaf: [-e, e], band: REACH, clear: /^(Shop|Hon|Flat)/.test(kind) /* 透明玻璃：从屋里看得见街上；民家的是磨砂的 */, top: 0, sill: d.z, slide: e - .02, ...d, e };
  D.gaps = D.how === 'pair' ? [[-e / 2 - .01, e / 2 - .01], [e / 2 + .01, e / 2 - .01]] : D.how === 'barn' ? [[(D.leaf[0] + D.slide - e) / 2, (D.leaf[0] + D.slide + e) / 2]] : [[D.how === 'hinge' ? -.03 : 0, e - .05]]; return D;
}

// 门口台阶：正前方朝上的石面，由外往里一级级量出来。返回 [u0, u1, v0, v1, z]
export function stepsOf(parts, d) {
  const S = .05, nu = Math.ceil((d.w + 1.2) / S), nv = 38, H = new Float32Array(nu * nv).fill(-9), u0 = -nu * S / 2, v0 = -1.82;
  for (const { geometry: g, mat } of parts) { if (SOFT.test(mat)) continue; const p = g.attributes.position.array, ix = g.index.array, b = g.boundingBox; if (b && (b.min.x > d.x - u0 || b.max.x < d.x + u0 || b.min.y > d.y + .1 || b.max.y < d.y + v0)) continue;
    for (let t = 0; t < ix.length; t += 3) { const a = ix[t] * 3, c = ix[t + 1] * 3, e = ix[t + 2] * 3, z = Math.max(p[a + 2], p[c + 2], p[e + 2]); if (z > d.sill + .02 || z < .03) continue; const ax = (p[a] - d.x - u0) / S, ay = (p[a + 1] - d.y - v0) / S, bx = (p[c] - d.x - u0) / S, by = (p[c + 1] - d.y - v0) / S, cx = (p[e] - d.x - u0) / S, cy = (p[e + 1] - d.y - v0) / S, den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); if (den < 1e-3 || Math.abs(z - Math.min(p[a + 2], p[c + 2], p[e + 2])) > .06) continue; // 只要朝上的平面
      for (let j = Math.max(0, Math.ceil(Math.min(ay, by, cy) - .5)); j <= Math.min(nv - 1, Math.max(ay, by, cy) - .5); j++) for (let i = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - .5)); i <= Math.min(nu - 1, Math.max(ax, bx, cx) - .5); i++) { const x = i + .5, y = j + .5, q = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den, w = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den; if (q >= -.01 && w >= -.01 && q + w <= 1.02) H[j * nu + i] = Math.max(H[j * nu + i], z); } } }
  const rows = []; for (let j = 0; j < nv; j++) { const m = []; for (let i = 0; i < nu; i++) if (Math.abs(u0 + (i + .5) * S) < d.e) m.push(H[j * nu + i]); m.sort((a, b) => a - b); const z = m[m.length >> 1]; if (z < 0) { rows.push(null); continue; } let a = nu >> 1, b = a; const on = i => i >= 0 && i < nu && Math.abs(H[j * nu + i] - z) < .05; for (let k = 0; k < nu / 2; k++) { if (on(a - 1) || on(a - 2)) a--; if (on(b + 1) || on(b + 2)) b++; } rows.push([u0 + a * S, u0 + (b + 1) * S, z]); }
  const out = []; for (let j = 0; j < nv; j++) { const r = rows[j]; if (!r) continue; const l = out.at(-1), v = v0 + j * S; if (l && Math.abs(l[4] - r[2]) < .035 && Math.abs(l[3] - v) < .11) { l[3] = v + S; l[0] = Math.min(l[0], r[0]); l[1] = Math.max(l[1], r[1]); l[4] = Math.max(l[4], r[2]); } else out.push([r[0], r[1], v, v + S, r[2]]); } return out.filter(q => q[3] - q[2] > .08);
}

// 把门扇从一栋房子的网格里拆出来。分步做（每个零件之间交还一次控制权），每种房型只拆一回。返回 { shell, leaves }，零件是 { geometry, material, name, cast }
export function* cutDoor(parts, d) {
  const [l0, l1] = d.leaf, [b0, b1] = d.band, z0 = d.z, z1 = d.z + d.h, two = d.how === 'pair' || d.how === 'double', shell = [], pieces = [], cands = [];
  for (const part of parts) {
    const { geometry: g } = part, p = g.attributes.position.array, ix = g.index.array, b = g.boundingBox || (g.computeBoundingBox(), g.boundingBox);
    if (b.min.x > d.x + l1 || b.max.x < d.x + l0 || b.min.y > d.y + .2 || b.max.y < d.y - .3 || b.min.z > z1) { shell.push(part); continue; }
    const keep = new (ix.constructor)(ix.length), take = [], spare = [[], [], []]; let n = 0; // spare：跨出门洞的大片沿门洞边裁开，[留在外壳上的, 左扇, 右扇]
    for (let t = 0; t < ix.length; t += 3) {
      const a = ix[t] * 3, c = ix[t + 1] * 3, e = ix[t + 2] * 3, U0 = Math.min(p[a], p[c], p[e]) - d.x, U1 = Math.max(p[a], p[c], p[e]) - d.x, V0 = Math.min(p[a + 1], p[c + 1], p[e + 1]) - d.y, V1 = Math.max(p[a + 1], p[c + 1], p[e + 1]) - d.y, Z0 = Math.min(p[a + 2], p[c + 2], p[e + 2]), Z1 = Math.max(p[a + 2], p[c + 2], p[e + 2]); let go = false;
      if (U1 > l0 && U0 < l1 && V1 > b0 && V0 < .16 && Z1 > z0 && Z0 < z1 + d.top) {
        const ux = p[c] - p[a], uy = p[c + 1] - p[a + 1], uz = p[c + 2] - p[a + 2], wx = p[e] - p[a], wy = p[e + 1] - p[a + 1], wz = p[e + 2] - p[a + 2], nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, m = Math.hypot(nx, ny, nz) || 1, cu = (p[a] + p[c] + p[e]) / 3 - d.x, cz = (p[a + 2] + p[c + 2] + p[e + 2]) / 3;
        if (U0 > l0 - .045 && U1 < l1 + .045 && V0 > b0 && V1 < b1 && Z0 > z0 - .03 && Z1 < z1 + .045 + d.top) { // 房子建的时候略微扭过，边上放宽几厘米 // 整片都在门洞里：除了门套的内侧面、门楣底面、门槛顶面，都是门扇
          const frame = !d.top && (Math.abs(cu) > d.e - .004 || (Math.abs(cu) > d.e - .03 && nx / m * Math.sign(cu) < -.5) || cz > z1 || (cz > z1 - .03 && nz / m < -.5) || (cz < z0 + .012 && nz / m > .5)); if (!frame) { take.push(t); go = true; }
        } else if (Math.abs(ny) / m > .8 && V0 > -.04 && V1 < .15 && U1 > -d.e + .05 && U0 < d.e - .05 && Z1 > z0 + .05 && Z0 < z1 - .05 && (U0 < -d.e - .025 || U1 > d.e + .025 || Z1 > z1 + .02 || Z0 < z0 - .015 || (two && U0 < -.1 && U1 > .1))) { clip(g, [ix[t], ix[t + 1], ix[t + 2]], d, spare, (V0 + V1) / 2 < b1 && V0 > b0 && !d.top, two); go = true; }
      }
      if (!go) { keep[n++] = ix[t]; keep[n++] = ix[t + 1]; keep[n++] = ix[t + 2]; }
    }
    if (n === ix.length) { shell.push(part); yield; continue; } const like = (geometry, more = {}) => ({ ...part, geometry, ...more });
    if (n) shell.push(like(share(g, keep.slice(0, n)))); if (spare[0].length) shell.push(like(soup(g, spare[0]))); for (const s of [1, 2]) if (spare[s].length) pieces.push([s - 1, like(soup(g, spare[s]))]); if (take.length) cands.push({ part, g, take }); yield;
  }
  // 门扇的三角片按连在一起的小块分到两扇：看它在中线哪一边；正好压在中缝上的小件（引手），看它和哪一扇的门面更近
  const main = [[0, 0], [0, 0]], todo = []; for (const c of cands) { for (const k of islands(c.g, c.take)) { if (k.top < z0 + .025 || (two && k.wide > d.e * 1.3)) { const ix = c.g.index.array; shell.push({ ...c.part, geometry: share(c.g, new (ix.constructor)(k.t.flatMap(t => [ix[t], ix[t + 1], ix[t + 2]]))) }); continue; } /* 横贯两扇的是滑轨、门槛石，留在原地 */ k.u -= d.x; k.v -= d.y; k.s = !two ? 0 : k.u < 0 ? 0 : 1; k.c = c; if (two && Math.abs(k.u) < .045) todo.push(k); else if (k.size > main[k.s][0]) main[k.s] = [k.size, k.v]; (c.list ||= []).push(k); } c.list ||= []; yield; }
  for (const k of todo) k.s = Math.abs(k.v - main[0][1]) <= Math.abs(k.v - main[1][1]) ? 0 : 1;
  const leaves = (two ? [0, 1] : [0]).map(() => ({ parts: [], back: -9, rim: null })); for (const [s, part] of pieces) leaves[two ? s : 0].parts.push(part);
  for (const c of cands) leaves.forEach((L, s) => { const ids = c.list.filter(k => k.s === s).flatMap(k => k.t); if (!ids.length) return; const ix = c.g.index.array, out = new (ix.constructor)(ids.length * 3); ids.forEach((t, i) => { out[i * 3] = ix[t]; out[i * 3 + 1] = ix[t + 1]; out[i * 3 + 2] = ix[t + 2]; }); L.parts.push({ ...c.part, geometry: share(c.g, out) }); }); yield;
  for (const L of leaves) { let far = -9, near = 9, a = 1e9, b = -1e9; for (const { geometry: g } of L.parts) { const p = g.attributes.position.array; for (const i of g.index.array) { far = Math.max(far, p[i * 3 + 1]); near = Math.min(near, p[i * 3 + 1]); a = Math.min(a, p[i * 3]); b = Math.max(b, p[i * 3]); } } L.back = far; L.u0 = a - d.x; L.u1 = b - d.x; L.v0 = near - d.y; L.v1 = far - d.y; L.flip = far * 1.6; if (d.how === 'hinge') L.rim = rim(L, d); } // back 门背在哪；flip 是把门面翻到里侧时的位移（y → flip − 0.6y）
  return { shell, leaves };
}
const share = (g, index) => { const q = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) q.setAttribute(k, a); q.setIndex(new THREE.BufferAttribute(index, 1)); q.boundingBox = g.boundingBox; q.boundingSphere = g.boundingSphere; return q; };
// 顶点按位置并起来，分成一块块
function islands(g, take) {
  const p = g.attributes.position.array, ix = g.index.array, up = [], at = new Map(), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, id = i => { const k = Math.round(p[i * 3] * 2000) * 17179869184 + Math.round(p[i * 3 + 1] * 2000) * 131072 + Math.round(p[i * 3 + 2] * 2000); let q = at.get(k); if (q === undefined) at.set(k, up.push(q = up.length) - 1); return q; };
  const T = take.map(t => { const a = find(id(ix[t])), b = find(id(ix[t + 1])); up[b] = a; const c = find(id(ix[t + 2])); up[c] = find(a); return a; }), m = new Map();
  take.forEach((t, k) => { const r = find(T[k]); let o = m.get(r); if (!o) m.set(r, o = { t: [], b: [1e9, -1e9, 1e9, 1e9, -1e9] }); o.t.push(t, t + 1, t + 2); for (let e = 0; e < 3; e++) { const i = ix[t + e] * 3, b = o.b; b[0] = Math.min(b[0], p[i]); b[1] = Math.max(b[1], p[i]); b[2] = Math.min(b[2], p[i + 1]); b[3] = Math.min(b[3], p[i + 2]); b[4] = Math.max(b[4], p[i + 2]); } });
  return [...m.values()].map(o => ({ t: o.t.filter((_, i) => i % 3 === 0), u: (o.b[0] + o.b[1]) / 2, v: o.b[2], size: (o.b[1] - o.b[0]) * (o.b[4] - o.b[3]), wide: o.b[1] - o.b[0], top: o.b[4] }));
}
// 一片三角沿门洞四边（对开的再沿中线）裁开；裁出来的顶点按比例插值。inner：门洞里的那块归门扇，不然就是门后面的挡板，拿掉
function clip(g, tri, d, spare, inner, two) {
  const names = Object.keys(g.attributes), get = i => names.flatMap(n => { const a = g.attributes[n]; return Array.from({ length: a.itemSize }, (_, k) => a.getComponent(i, k)); }), off = names.indexOf('position') < 0 ? 0 : names.slice(0, names.indexOf('position')).reduce((s, n) => s + g.attributes[n].itemSize, 0);
  const cut = (poly, axis, at, sign) => { const A = [], B = [], f = q => (q[off + axis] - at) * sign; poly.forEach((q, i) => { const r = poly[(i + 1) % poly.length], a = f(q), b = f(r); (a >= 0 ? A : B).push(q); if (a * b < 0) { const t = a / (a - b), m = q.map((v, k) => v + (r[k] - v) * t); A.push(m); B.push(m); } }); return [A, B]; }, fan = (poly, to) => { for (let i = 1; i + 1 < poly.length; i++) spare[to].push(poly[0], poly[i], poly[i + 1]); };
  let P = tri.map(get); for (const [axis, at, sign] of [[0, d.x - d.e, 1], [0, d.x + d.e, -1], [2, d.z, 1], [2, d.z + d.h, -1]]) { if (P.length < 3) return; const [A, B] = cut(P, axis, at, sign); fan(B, 0); P = A; }
  if (P.length < 3 || !inner) return; if (!two) { fan(P, 1); return; } const [R, L] = cut(P, 0, d.x, 1); fan(L, 1); fan(R, 2);
}
const soup = (g, rows) => { const q = new THREE.BufferGeometry(); let o = 0; for (const [k, a] of Object.entries(g.attributes)) { const w = a.itemSize, out = new Float32Array(rows.length * w); rows.forEach((r, i) => { for (let e = 0; e < w; e++) out[i * w + e] = r[o + e]; }); q.setAttribute(k, new THREE.BufferAttribute(out, w)); o += w; } q.setIndex(rows.map((_, i) => i)); q.computeBoundingBox(); q.computeBoundingSphere(); return q; };
// 平开门转开以后看得见门边：补一圈三厘米半厚的边，颜色、木纹取门板自己的
function rim(L, d) {
  let best = null, area = 0; for (const p of L.parts) { const { position: q } = p.geometry.attributes, ix = p.geometry.index.array; for (let t = 0; t < ix.length; t += 3) { const a = ix[t], b = ix[t + 1], c = ix[t + 2], s = Math.abs((q.getX(b) - q.getX(a)) * (q.getZ(c) - q.getZ(a)) - (q.getZ(b) - q.getZ(a)) * (q.getX(c) - q.getX(a))); if (s > area) { area = s; best = { p, a }; } } } if (!best) return null;
  const { attributes: A } = best.p.geometry, y0 = A.position.getY(best.a), y1 = y0 + .035, x0 = d.x + L.u0, x1 = d.x + L.u1, z0 = d.z + .006, z1 = d.z + d.h - .004, P = [], N = [], I = [], add = (pts, n) => { const o = P.length / 3; for (const q of pts) { P.push(...q); N.push(...n); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); };
  add([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]].reverse(), [-1, 0, 0]); add([[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], [1, 0, 0]); add([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1]);
  const g = new THREE.BufferGeometry(), n = P.length / 3; g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); for (const k of Object.keys(A)) if (k !== 'position' && k !== 'normal') { const w = A[k].itemSize, out = new Float32Array(n * w); for (let i = 0; i < n; i++) for (let e = 0; e < w; e++) out[i * w + e] = A[k].getComponent(best.a, e); g.setAttribute(k, new THREE.BufferAttribute(out, w)); } g.setIndex(I); g.computeBoundingBox(); g.computeBoundingSphere(); L.back = y1; L.v1 = y1 - d.y; L.flip = y1 + y0 * .6; return { ...best.p, geometry: g };
}
