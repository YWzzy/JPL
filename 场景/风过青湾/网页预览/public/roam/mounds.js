// 隧道口背后的土丘。平面缩到四分之一以后，好些山矮得盖不住洞身，洞口像一只立在草地上的水泥盒子。
// 这里照洞口的尺寸算一座土坡：洞顶是平的，两边顺着翼墙往下落，后面慢慢接回原来的地面；碰到别的路、铁轨、房子就让开。
// 高度并进 f.height（走路、种树、长草都认它），看得见的面由 ways.js 用地表的材质画。尺寸和 scripts/m13_ways.py 的 portal、wing 一致。
const KIND = { PortalS: { w: 7.0, h: 5.2, pad: 3.0 }, PortalM: { w: 9.2, h: 6.1, pad: 3.2 }, PortalL: { w: 12.0, h: 6.5, pad: 3.4, ln: 6.4, fl: .42 }, PortalR: { w: 12.6, h: 7.7, pad: 3.6, ln: 6.2, fl: .40, line: 1.35, top: 2.06 } };
const LONG = 14.4, CELL = 60, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), hash = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (hash(i, j) * (1 - a) + hash(i + 1, j) * a) * (1 - b) + (hash(i, j + 1) * (1 - a) + hash(i + 1, j + 1) * a) * b - .5; };
const segment = (x, y, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0, 1); return Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t); };

// 哪些洞口要摆、摆哪一种、路面多高。没有路通到的不摆：图上缩短以后，两条隧道之间那段路有时短到没画
export function portals(f, ground) {
  const lanes = [...f.roads, ...f.rails], ends = lanes.flatMap(r => [r.p[0], r.p.at(-1)]);
  return f.tunnels.flatMap(([x, y, yaw, w]) => {
    let z = ground(x, y), deck = null; for (const d of f.decks) for (const p of [d.p[0], d.p.at(-1)]) if (Math.hypot(p[0] - x, p[1] - y) < 14) { z = p[2]; deck = d; }
    if (!deck && !ends.some(p => Math.hypot(p[0] - x, p[1] - y) < 9)) return [];
    const kind = deck?.kind === 'shinkansen' ? 'PortalR' : w > 9 ? 'PortalL' : w > 6.9 ? 'PortalM' : 'PortalS'; const q = KIND[kind], c = Math.cos(yaw), n = Math.sin(yaw);
    if (lanes.some(r => r.p.some((p, i) => { const b = r.p[i + 1] || p; for (let t = 0; t < 1; t += .25) { const dx = p[0] + (b[0] - p[0]) * t - x, dy = p[1] + (b[1] - p[1]) * t - y, u = dx * c + dy * n; if (u > 1.5 && u < 14.4 && Math.abs(-dx * n + dy * c) < q.w / 2 + 1.5 + (r.w || 3) / 2) return true; } return false; }))) return []; // 洞身正好压在另一条路上：路接着往前走，就不该有洞口
    return [{ x, y, z, yaw, kind, ...q }];
  });
}

// 洞口前面的地比洞口高时，沿着路削出一段引道。改的是高度图，要赶在算坡度、传显卡之前
export function approaches(f, ground) {
  const { H, n, cell, x0, y0 } = f; for (const p of portals(f, ground)) {
    const c = Math.cos(p.yaw), s = Math.sin(p.yaw), R = 60, i0 = Math.max(0, Math.floor((p.x - R - x0) / cell)), i1 = Math.min(n - 1, Math.ceil((p.x + R - x0) / cell)), j0 = Math.max(0, Math.floor((p.y - R - y0) / cell)), j1 = Math.min(n - 1, Math.ceil((p.y + R - y0) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const dx = x0 + i * cell - p.x, dy = y0 + j * cell - p.y, u = dx * c + dy * s, v = Math.abs(-dx * s + dy * c); if (u > 4.5 || u < -50) continue; const z = p.z - .04 + Math.max(0, -u - 7) * .16 + Math.max(0, v - p.w / 2 - 6) * .85, o = j * n + i; if (H[o] > z) H[o] = z; }
  }
}

export function makeMounds(f, ground) {
  const all = portals(f, ground).map(p => { const X = p.w / 2 + p.pad, line = p.h + (p.line || 1.02), top = p.h + (p.top || 2.42); return { ...p, X, line, crest: top - .22, ln: p.ln || 7.2, fl: p.fl || .5, c: Math.cos(p.yaw), n: Math.sin(p.yaw) }; });
  for (const m of all) {
    const low = Math.min(...[[LONG, 0], [6, 14], [6, -14], [LONG + 8, 0]].map(([u, v]) => ground(m.x + u * m.c - v * m.n, m.y + u * m.n + v * m.c) - m.z)); m.slope = clamp(.60 + Math.max(0, -low - 2) * .025, .60, .95); m.r = m.X + (m.crest - Math.min(low, 0) + 3) / m.slope + LONG;
    m.keep = []; const local = q => [(q[0] - m.x) * m.c + (q[1] - m.y) * m.n, -(q[0] - m.x) * m.n + (q[1] - m.y) * m.c], own = q => { const [u, v] = local(q); return u > -22 && u < 1.5 && Math.abs(v) < m.w / 2 + 1.2; };
    const lane = (p, half) => { for (let i = 1; i < p.length; i++) { const a = p[i - 1], b = p[i]; if (Math.hypot(a[0] - m.x, a[1] - m.y) > m.r + 40 || (own(a) && own(b))) continue; m.keep.push([a, b, half]); } };
    for (const r of f.roads) lane(r.p, r.w / 2 + (r.walk || 0) + .6); for (const r of f.rails) lane(r.p, 3.0); for (const [x, y, dir] of f.tunnels) if (Math.hypot(x - m.x, y - m.y) > 3 && Math.hypot(x - m.x, y - m.y) < m.r + 30) { const q = all.find(o => o.x === x && o.y === y); if (q) m.keep.push([[x - Math.cos(dir) * 1, y - Math.sin(dir) * 1], [x - Math.cos(dir) * 16, y - Math.sin(dir) * 16], q.w / 2 + 2.4]); }
    for (const o of Object.values(f.sights || {})) { const c = Math.cos(o.yaw), n = Math.sin(o.yaw), [a, b, d, e] = o.box, P = [[a, d], [b, d], [b, e], [a, e]].map(([u, v]) => [o.x + u * c - v * n, o.y + u * n + v * c]); if (Math.hypot(o.x - m.x, o.y - m.y) < m.r + 140) P.forEach((p, i) => m.keep.push([p, P[(i + 1) % 4], 1])); }
    m.houses = []; m.next = all.filter(q => q !== m && Math.hypot(q.x - m.x, q.y - m.y) < m.r + 30);
  }
  const cells = new Map(), key = (i, j) => i * 65536 + j; for (const m of all) for (let i = Math.floor((m.x - m.r) / CELL); i <= Math.floor((m.x + m.r) / CELL); i++) for (let j = Math.floor((m.y - m.r) / CELL); j <= Math.floor((m.y + m.r) / CELL); j++) { const k = key(i, j); cells.has(k) ? cells.get(k).push(m) : cells.set(k, [m]); }
  // 土丘自己的高度；不在土丘上返回 -Infinity。g 是这里原来的地面
  const one = (m, x, y, g) => {
    for (const q of m.next) { const dx = x - q.x, dy = y - q.y, u = dx * q.c + dy * q.n; if (u > -17 && u < LONG && Math.abs(-dx * q.n + dy * q.c) < (u > 0 ? q.X : q.w / 2 + 1)) return -Infinity; } // 别的洞口的洞身和门前
    const dx = x - m.x, dy = y - m.y; if (dx * dx + dy * dy > m.r * m.r) return -Infinity; const u = dx * m.c + dy * m.n, v = -dx * m.n + dy * m.c, a = Math.abs(v), cut = m.ln * Math.cos(m.fl); if (u < -cut + .3) return -Infinity;
    let h, s; if (u >= 0) { s = a - m.X - .02; if (s <= 0) { if (u < 1.49) return -Infinity; if (u < LONG) return Math.max(m.z + m.crest, g + .03); h = m.crest; } /* 洞身正上方一定盖满 */ else h = Math.min(m.crest, m.line - .30 + .75 * Math.max(0, u - .2)); }
    else { s = a - m.X - .52 + u * Math.tan(m.fl); if (s < 0) return -Infinity; h = 1.0 + (m.line - 1.35) * (1 + u / cut); }
    const back = Math.max(0, u - LONG); s = Math.max(0, s); const far = Math.hypot(s, back); h -= m.slope * far - .9 * noise(x / 5.5 + 7, y / 5.5) * clamp(far / 4, 0, 1); let z = m.z + h; if (z <= g) return -Infinity;
    for (const [p, q, half] of m.keep) { const d = segment(x, y, p, q) - half; if (d < 14) z = Math.min(z, g + Math.max(0, d) * .75); } for (const [hx, hy, hr] of m.houses) { const d = Math.hypot(x - hx, y - hy) - hr; if (d < 14) z = Math.min(z, g + Math.max(0, d) * .75); }
    return z > g + .02 ? z : -Infinity;
  };
  const raise = (x, y, g) => { const list = cells.get(key(Math.floor(x / CELL), Math.floor(y / CELL))); if (!list) return g; let z = g; for (const m of list) z = Math.max(z, one(m, x, y, g)); return z; };
  // 站人用：洞口往里几步还是路面，不能被抬到洞顶上去
  const inside = (x, y) => { const list = cells.get(key(Math.floor(x / CELL), Math.floor(y / CELL))); if (list) for (const m of list) { const dx = x - m.x, dy = y - m.y, u = dx * m.c + dy * m.n, v = -dx * m.n + dy * m.c; if (u > -1 && u < 3.7 && Math.abs(v) < m.w / 2 + .05) return true; } return false; };
  return { all, raise, inside, one };
}
