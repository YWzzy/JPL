// 给烘好的模型配三套远处用的简化索引。墙面为了存烘焙的明暗被切得很碎，几百米外也照画就太费；这里把平的、颜色均匀的地方并起来，
// 只产生新的索引，顶点一个不动，近处照旧用原来那套。结果接在 .bin 末尾，.json 里每块多一项 lods: [[起点字节, 索引数], ×3]。
//   node lod.mjs <assets/kamakura 目录> [a,c,d,e,f,b,home,far,rooms,trees]
// 重复跑没有问题：先把上次接的尾巴去掉再算。web_export.py 导出之后要跑一次。
import fs from 'node:fs';
import path from 'node:path';

// 每一档：形状最多偏多少米、颜色最多差几成、法线最多偏多少（余弦）、多小的零件直接不要（包围盒最长两边的几何平均，米）。
// 对应网页端的切换距离 70 / 180 / 420 米，偏差都在一个像素以内
export const LEVELS = [{ err: .025, tau: .07, dot: .95, drop: .045 }, { err: .08, tau: .13, dot: .8, drop: .11 }, { err: .20, tau: .20, dot: .6, drop: .27 }];

function build(P, nor, alb, lamp, idx0, levels = LEVELS) {
  const nv = P.length / 3, ids = new Map(), pid = new Int32Array(nv); // 位置相同的顶点算一个点（硬边上同一点有几个法线不同的顶点）
  for (let v = 0; v < nv; v++) { const k = Math.round(P[v * 3] * 1000) * 4294967296 + Math.round(P[v * 3 + 1] * 1000) * 65536 * 4 + Math.round(P[v * 3 + 2] * 1000); let i = ids.get(k); if (i === undefined) ids.set(k, i = ids.size); pid[v] = i; }
  const n = ids.size, X = new Float64Array(n * 3); for (let v = 0; v < nv; v++) for (let c = 0; c < 3; c++) X[pid[v] * 3 + c] = P[v * 3 + c];
  const T = Int32Array.from(idx0), nt = T.length / 3, live = new Uint8Array(nt).fill(1);
  const dead = t => { const a = pid[T[t * 3]], b = pid[T[t * 3 + 1]], c = pid[T[t * 3 + 2]]; return a === b || b === c || a === c; }; for (let t = 0; t < nt; t++) if (dead(t)) live[t] = 0;
  // 零件
  const up = Int32Array.from({ length: n }, (_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let t = 0; t < nt; t++) { const a = find(pid[T[t * 3]]); for (const k of [1, 2]) { const b = find(pid[T[t * 3 + k]]); if (a !== b) up[b] = find(a); } }
  const lo = new Float64Array(n * 3).fill(1e9), hi = new Float64Array(n * 3).fill(-1e9); for (let i = 0; i < n; i++) { const r = find(i); for (let c = 0; c < 3; c++) { lo[r * 3 + c] = Math.min(lo[r * 3 + c], X[i * 3 + c]); hi[r * 3 + c] = Math.max(hi[r * 3 + c], X[i * 3 + c]); } }
  const size = t => { const r = find(pid[T[t * 3]]) * 3, d = [hi[r] - lo[r], hi[r + 1] - lo[r + 1], hi[r + 2] - lo[r + 2]].sort((a, b) => b - a); return Math.sqrt(Math.max(d[0], 1e-4) * Math.max(d[1], 1e-4)); }, S = Float32Array.from({ length: nt }, (_, t) => size(t));
  // 每个点挨着哪些三角形；每个点积累的平面误差
  const adj = Array.from({ length: n }, () => []); for (let t = 0; t < nt; t++) if (live[t]) for (let k = 0; k < 3; k++) adj[pid[T[t * 3 + k]]].push(t);
  const Q = new Float64Array(n * 10), plane = (p, a, b, c, d) => { const q = p * 10; Q[q] += a * a; Q[q + 1] += a * b; Q[q + 2] += a * c; Q[q + 3] += a * d; Q[q + 4] += b * b; Q[q + 5] += b * c; Q[q + 6] += b * d; Q[q + 7] += c * c; Q[q + 8] += c * d; Q[q + 9] += d * d; };
  const cost = (p, i) => { const x = X[i * 3], y = X[i * 3 + 1], z = X[i * 3 + 2], q = p * 10; return Q[q] * x * x + Q[q + 4] * y * y + Q[q + 7] * z * z + Q[q + 9] + 2 * (Q[q + 1] * x * y + Q[q + 2] * x * z + Q[q + 5] * y * z + Q[q + 3] * x + Q[q + 6] * y + Q[q + 8] * z); };
  const N = [0, 0, 0], face = (a, b, c) => { const ux = X[b * 3] - X[a * 3], uy = X[b * 3 + 1] - X[a * 3 + 1], uz = X[b * 3 + 2] - X[a * 3 + 2], wx = X[c * 3] - X[a * 3], wy = X[c * 3 + 1] - X[a * 3 + 1], wz = X[c * 3 + 2] - X[a * 3 + 2]; N[0] = uy * wz - uz * wy; N[1] = uz * wx - ux * wz; N[2] = ux * wy - uy * wx; const l = Math.hypot(...N); if (l > 0) { N[0] /= l; N[1] /= l; N[2] /= l; } return l; };
  const edges = new Map(); for (let t = 0; t < nt; t++) { if (!live[t]) continue; const v = [T[t * 3], T[t * 3 + 1], T[t * 3 + 2]], p = v.map(i => pid[i]); if (face(...p) <= 0) continue; const d = -(N[0] * X[p[0] * 3] + N[1] * X[p[0] * 3 + 1] + N[2] * X[p[0] * 3 + 2]); for (const i of p) plane(i, N[0], N[1], N[2], d);
    for (let k = 0; k < 3; k++) { const a = p[k], b = p[(k + 1) % 3], key = a < b ? a * n + b : b * n + a, e = edges.get(key), m = lamp ? lamp[v[k] * 4 + 3] : 0; if (!e) edges.set(key, [a, b, N[0], N[1], N[2], 1, m]); else { e[5]++; if (e[6] !== m) e[5] = -99; } } }
  for (const [a, b, x, y, z, c] of edges.values()) if (c === 1 || c < 0) { const ex = X[b * 3] - X[a * 3], ey = X[b * 3 + 1] - X[a * 3 + 1], ez = X[b * 3 + 2] - X[a * 3 + 2]; let i = ey * z - ez * y, j = ez * x - ex * z, k = ex * y - ey * x; const l = Math.hypot(i, j, k); if (l > 0) { i /= l; j /= l; k /= l; const d = -(i * X[a * 3] + j * X[a * 3 + 1] + k * X[a * 3 + 2]); plane(a, i, j, k, d); plane(b, i, j, k, d); } } // 敞开的边、两种材质的交界不能往里缩
  edges.clear();
  const drift = new Float32Array(nv), differ = (v, w) => { if (!alb) return 0; let d = Math.abs(alb[v * 4 + 3] - alb[w * 4 + 3]); if (lamp[v * 4 + 3] !== 23) for (let c = 0; c < 3; c++) d = Math.max(d, Math.abs(alb[v * 4 + c] - alb[w * 4 + c])); for (let c = 0; c < 3; c++) d = Math.max(d, Math.abs(lamp[v * 4 + c] - lamp[w * 4 + c]) * .7); return d / 255; }; // 23 号窗玻璃的颜色里存的是窗内坐标，沿平面是线性的，合并不会错
  const same = (v, w, dot) => (!lamp || lamp[v * 4 + 3] === lamp[w * 4 + 3]) && (!nor || (nor[v * 3] * nor[w * 3] + nor[v * 3 + 1] * nor[w * 3 + 1] + nor[v * 3 + 2] * nor[w * 3 + 2]) / (Math.hypot(nor[v * 3], nor[v * 3 + 1], nor[v * 3 + 2]) * Math.hypot(nor[w * 3], nor[w * 3 + 1], nor[w * 3 + 2]) + 1e-9) > dot);
  const out = [], map = new Map();
  // 把点 p 并到相邻的点 q 上，行不行；行的话 map 里是每个顶点换成哪一个
  const can = (p, q, L) => {
    map.clear(); const at = []; for (const t of adj[q]) if (live[t]) for (let k = 0; k < 3; k++) { const w = T[t * 3 + k]; if (pid[w] === q && !at.includes(w)) at.push(w); }
    let shared = 0; for (const t of adj[p]) { if (!live[t]) continue; const v = [T[t * 3], T[t * 3 + 1], T[t * 3 + 2]], ps = v.map(i => pid[i]), k = ps.indexOf(p); if (ps.includes(q)) shared++;
      if (!map.has(v[k])) { let best = -1, bd = 9; for (const w of at) if (same(v[k], w, L.dot)) { const d = differ(v[k], w); if (d < bd) { bd = d; best = w; } } if (best < 0 || bd + drift[v[k]] > L.tau) return false; map.set(v[k], best); }
      if (!ps.includes(q)) { if (face(...ps) <= 0) continue; const x = N[0], y = N[1], z = N[2]; ps[k] = q; if (face(...ps) <= 1e-7 || x * N[0] + y * N[1] + z * N[2] < .5) return false; } }
    if (shared > 2 || !shared) return false; const near = new Set(); for (const t of adj[p]) if (live[t]) for (let k = 0; k < 3; k++) near.add(pid[T[t * 3 + k]]); let common = 0; const seen = new Set(); for (const t of adj[q]) if (live[t]) for (let k = 0; k < 3; k++) { const i = pid[T[t * 3 + k]]; if (i !== p && i !== q && !seen.has(i)) { seen.add(i); if (near.has(i)) common++; } } return common <= shared; };
  for (const L of levels) {
    const max = L.err * L.err;
    for (let pass = 0; pass < 24; pass++) {
      const list = []; for (let p = 0; p < n; p++) { const a = adj[p]; if (!a.length) continue; let bq = -1, bc = max; for (const t of a) if (live[t]) for (let k = 0; k < 3; k++) { const q = pid[T[t * 3 + k]]; if (q === p) continue; const c = Math.max(cost(p, q), 0) + Math.max(cost(q, q), 0), l = (X[p * 3] - X[q * 3]) ** 2 + (X[p * 3 + 1] - X[q * 3 + 1]) ** 2 + (X[p * 3 + 2] - X[q * 3 + 2]) ** 2, g = c + l * 1e-7; if (c < max && g < bc) { bc = g; bq = q; } } if (bq >= 0) list.push([bc, p, bq]); }
      list.sort((a, b) => a[0] - b[0]); const lock = new Uint8Array(n); let did = 0;
      for (const [, p, q0] of list) { if (lock[p]) continue; let q = q0; if (lock[q] || !can(p, q, L)) { q = -1; const tried = new Set([q0]); let opts = []; for (const t of adj[p]) if (live[t]) for (let k = 0; k < 3; k++) { const i = pid[T[t * 3 + k]]; if (i !== p && !tried.has(i)) { tried.add(i); if (!lock[i]) { const c = Math.max(cost(p, i), 0) + Math.max(cost(i, i), 0); if (c < max) opts.push([c, i]); } } } opts.sort((a, b) => a[0] - b[0]); for (const [, i] of opts) if (can(p, i, L)) { q = i; break; } if (q < 0) continue; }
        for (const [v, w] of map) drift[w] = Math.max(drift[w], drift[v] + differ(v, w));
        for (const t of adj[p]) { if (!live[t]) continue; for (let k = 0; k < 3; k++) { const v = T[t * 3 + k]; if (pid[v] === p) T[t * 3 + k] = map.get(v); } if (dead(t)) live[t] = 0; else adj[q].push(t); }
        for (let i = 0; i < 10; i++) Q[q * 10 + i] += Q[p * 10 + i]; adj[p] = []; adj[q] = adj[q].filter(t => live[t]); for (const t of adj[q]) for (let k = 0; k < 3; k++) lock[pid[T[t * 3 + k]]] = 1; did++; }
      if (did < n * .002 + 1) break;
    }
    const I = []; for (let t = 0; t < nt; t++) if (live[t] && S[t] >= L.drop) I.push(T[t * 3], T[t * 3 + 1], T[t * 3 + 2]); out.push(I);
  }
  return out;
}

function run(D, job) {
  const street = d => [[d.parts, ['props', 'plants', 'wires', ...(d.lens || []).map((_, i) => 'lens' + i), ...(d.gates || []).map((_, i) => 'gate' + i), ...['pedman', 'shells'].filter(n => d.parts[n])], 0]], pre = s => d => [[d.parts, Object.keys(d.parts).filter(n => n.startsWith(s)), 0]];
  const [j, b, pick] = 'acdefb'.includes(job) ? [`kamakura_${job}.json`, `props_${job}.bin`, street] : { home: ['kamakura_h.json', 'homes.bin', pre('home')], far: ['kamakura_h.json', 'homes_far.bin', pre('far')], rooms: ['rooms.json', 'rooms.bin', d => d.houses.map(h => [h.parts, Object.keys(h.parts), h.at])] }[job];
  const doc = JSON.parse(fs.readFileSync(path.join(D, j))), raw = fs.readFileSync(path.join(D, b)), base = doc.lodBase?.[b] ?? raw.length, buf = raw.buffer.slice(raw.byteOffset, raw.byteOffset + base), tail = []; let end = base; const sum = [0, 0, 0, 0];
  for (const [parts, names, from] of pick(doc)) { let at = from; for (const name of names) for (const p of parts[name]) {
    const pos = new Uint16Array(buf, at, p.nv * 4), nr = new Int8Array(buf, at + p.nv * 8, p.nv * 4), alb = new Uint8Array(buf, at + p.nv * 12, p.nv * 4), lamp = new Uint8Array(buf, at + p.nv * 16, p.nv * 4), idx = new (p.wide ? Uint32Array : Uint16Array)(buf, at + p.nv * 20, p.ni); at += p.nv * 20 + Math.ceil(idx.byteLength / 4) * 4 + (p.k === 8 ? p.nv * 4 : 0); delete p.lods; sum[0] += p.ni / 3;
    if (p.k === 3 || p.k === 8 || p.ni < 180 || /^(lens|gate|ped|leaf)/.test(name)) { sum[1] += p.ni / 3; sum[2] += p.ni / 3; sum[3] += p.ni / 3; continue; } // 叶子有自己的分级；印刷品带贴图坐标，不动
    const P = new Float32Array(p.nv * 3), N = new Int8Array(p.nv * 3); for (let v = 0; v < p.nv; v++) for (let c = 0; c < 3; c++) { P[v * 3 + c] = pos[v * 4 + c] / 65535 * p.size[c]; N[v * 3 + c] = nr[v * 4 + c]; }
    p.lods = build(P, N, alb, lamp, idx).map((I, k) => { const a = new (p.wide ? Uint32Array : Uint16Array)(I), o = Buffer.alloc(Math.ceil(a.byteLength / 4) * 4); Buffer.from(a.buffer).copy(o); const e = [end, a.length]; end += o.length; tail.push(o); sum[k + 1] += a.length / 3; return e; });
  } }
  (doc.lodBase ||= {})[b] = base; fs.writeFileSync(path.join(D, b), Buffer.concat([Buffer.from(buf), ...tail])); fs.writeFileSync(path.join(D, j), JSON.stringify(doc)); console.log(b, '三角形', sum.map(x => Math.round(x / 1000) + 'k').join(' → '), '多出', Math.round((end - base) / 1024), 'KB');
}
const [D, jobs = 'a,c,d,e,f,b,home,far,rooms'] = process.argv.slice(2); for (const k of jobs.split(',')) run(D, k);
