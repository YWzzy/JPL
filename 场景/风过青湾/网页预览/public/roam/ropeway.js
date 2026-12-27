import * as THREE from 'three';
import { loadPack } from './pack.js';
import { paintMaterial } from './paint.js';
import { roofGaps } from './colliders.js';

// 天上山缆车：两台车厢对开，一上一下，两头减速停靠、开门等人。人走进去站着跟车走，跳不出去；山顶还有一架能坐的秋千。
// 钢索的形状、停靠点、尺寸都由 scripts/m16_rope.py 算好写在 ropecar 包的 MARK_ropeway 里；两站的位置取场地 rope_low、rope_top。
// 索道坐标：s 是从山麓站中心朝山顶站走的水平距离，y 是离中线多远，z 相对山麓地面。检查净空、停靠和站台边缝的脚本是 scripts/m16_rope_check.mjs。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 0, 1), clamp = THREE.MathUtils.clamp, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), LOAD = 1500, SEEN = 1000;
const SPEED = 3.0, PULL = .42, REST = 15, DOOR = 1.6; // 车速（米/秒，沿索）、起停加速度、停站秒数、门开合秒数

// —— 索道的几何和时刻，不碰画面，检查脚本也用它 ——
export function ropeLine(spec, low, top) {
  const P = JSON.parse(spec.rope), stops = JSON.parse(spec.stops), dx = top.x - low.x, dy = top.y - low.y, run = Math.hypot(dx, dy), c = dx / run, n = dy / run, s0 = P[0][0], h = P[1][0] - P[0][0];
  // 半米一个点，点与点之间用三次曲线，坡度才不会一折一折
  const z = s => { const t = clamp((s - s0) / h, 0, P.length - 1.0001), i = Math.floor(t), f = t - i, a = P[i][1], b = P[i + 1][1], p = P[Math.max(0, i - 1)][1], q = P[Math.min(P.length - 1, i + 2)][1], m = (b - p) / 2, k = (q - a) / 2; return a + f * (m + f * (3 * (b - a) - 2 * m - k + f * (2 * (a - b) + m + k))); }, slope = s => (z(s + .4) - z(s - .4)) / .8;
  // 沿索走了多少米 ↔ s：匀速是沿着索匀速，陡的地方水平走得慢
  const step = .1, arc = [0], N = Math.round((stops[1] - stops[0]) / step); for (let i = 1; i <= N; i++) { const a = stops[0] + (i - 1) * step; arc.push(arc[i - 1] + Math.hypot(step, z(a + step) - z(a))); } const len = arc[N];
  const at = q => { let lo = 0, hi = N; q = clamp(q, 0, len); while (hi - lo > 1) { const m = lo + hi >> 1; if (arc[m] <= q) lo = m; else hi = m; } return stops[0] + (lo + (q - arc[lo]) / Math.max(arc[hi] - arc[lo], 1e-6)) * step; };
  const ramp = SPEED / PULL, trip = len / SPEED + ramp, cycle = 2 * (trip + REST); // 梯形速度：起步、匀速、减速
  const pace = t => clamp(Math.min(t, trip - t) / ramp, 0, 1), gone = t => t <= 0 ? 0 : t >= trip ? len : t < ramp ? PULL * t * t / 2 : t > trip - ramp ? len - PULL * (trip - t) ** 2 / 2 : SPEED * ramp / 2 + SPEED * (t - ramp);
  // 第 k 台车（0 在 +y 那条索，1 在 −y）在 t 秒时：停着、往上、停着、往下。两台正好差半圈
  const pose = (k, t, o = {}) => { let u = ((t + k * cycle / 2) % cycle + cycle) % cycle, end = 0, q; if (u < REST) { q = 0; o.wait = u; end = 0; } else if (u < REST + trip) { q = gone(u - REST); o.wait = -1; end = 1; o.v = pace(u - REST); } else if (u < 2 * REST + trip) { q = len; o.wait = u - REST - trip; end = 1; } else { q = len - gone(u - 2 * REST - trip); o.wait = -1; end = 0; o.v = pace(u - 2 * REST - trip); }
    o.s = at(q); o.z = z(o.s); o.tilt = Math.atan(slope(o.s)); o.end = end; o.docked = o.wait >= 0; if (o.docked) o.v = 0; o.open = o.docked ? clamp(Math.min(o.wait - .6, REST - .8 - o.wait) / DOOR, 0, 1) : 0; return o; };
  const world = (s, y, zz, out = V()) => out.set(low.x + c * s - n * y, low.y + n * s + c * y, low.z + zz);
  return { z, slope, at, len, trip, cycle, pose, world, run, dir: Math.atan2(n, c), c, n, stops, gauge: +spec.gauge, hang: +spec.hang, size: JSON.parse(spec.size), floors: JSON.parse(spec.floors), rise: +spec.rise, wheel: +spec.wheel };
}

// 沿路量净空：车厢底（含底架 34 厘米）的四角和中点离地多高。返回最矮的一处，和要清掉树的走廊
export function clearance(line, height) {
  const [L, W] = line.size, low = { gap: 1e9 }; for (let s = line.stops[0]; s <= line.stops[1]; s += .25) for (const side of [1, -1]) for (const u of [-L / 2, 0, L / 2]) for (const v of [-W / 2, 0, W / 2]) { const p = line.world(s + u, side * line.gauge + v, line.z(s) - line.hang - .34), g = p.z - height(p.x, p.y); if (g < low.gap) Object.assign(low, { gap: g, s, x: p.x, y: p.y }); }
  const a = line.world(12, 0, 0), b = line.world(82, 0, 0); return { ...low, corridor: { from: [+a.x.toFixed(1), +a.y.toFixed(1)], to: [+b.x.toFixed(1), +b.y.toFixed(1)], half: 9 } };
}

export async function createRopeway(ctx) {
  const { scene, camera, terrain, colliders, interact, fx, hero } = ctx, f = terrain.fuji, S = ctx.parts.fujitown?.sights, low = f?.sights?.rope_low, top = f?.sights?.rope_top, movers = new THREE.Group(), still = new THREE.Group(); movers.name = '缆车'; still.name = '缆车钢索和支架'; scene.add(movers, still); if (!low || !top) return { movers, update() {} };
  const mid = V((low.x + top.x) / 2, (low.y + top.y) / 2, (low.z + top.z) / 2); let job = null, R = null, clock = 0;

  const raise = async () => {
    const pack = await loadPack('ropecar'), O = pack.objects, spec = pack.marks.find(m => m.name === 'MARK_ropeway').props, line = ropeLine(spec, low, top), base = new THREE.Matrix4().makeRotationZ(line.dir).setPosition(low.x, low.y, low.z);
    if (Math.abs(top.z - low.z - line.rise) > .1 || Math.abs(line.run - spec.run) > .3) console.warn(`缆车：两站相距 ${line.run.toFixed(1)} 米、高差 ${(top.z - low.z).toFixed(2)} 米，和模型里的 ${spec.run}、${line.rise} 对不上，要重跑 scripts/m16_rope.py`);
    const gap = clearance(line, (x, y) => f.height(x, y)); if (gap.gap < .6) console.warn(`缆车：s=${gap.s} 处车底离地只有 ${gap.gap.toFixed(2)} 米`);
    // 远了原地溶解着淡出，不缩小
    const faded = new Map(), fade = (m, far = SEEN) => { const k = m.uuid + far; if (!faded.has(k)) faded.set(k, paintMaterial({ ...m.userData.paint, name: m.name, fade: far })); return faded.get(k); }, build = (name, parent) => { const g = new THREE.Group(); g.name = name; for (const p of O[name].parts) { const m = new THREE.Mesh(p.geometry, fade(p.material)); m.name = `${name}/${p.mat}`; m.castShadow = true; g.add(m); } parent.add(g); return g; };
    // 不动的：支架、站口鞍座架、钢索
    for (const n of ['TOWER', 'PORTAL']) build(n, still).applyMatrix4(base); still.add(ropes(line, base));
    const wheel = build('WHEEL', still); line.world(line.wheel, 0, +spec.zf - .06, wheel.position); wheel.rotation.z = line.dir;
    // 支架的混凝土墩和柱脚挡路
    for (const s of [+spec.tower]) for (const a of [-1.55, 1.55]) for (const b of [-1.51, 1.51]) { const p = line.world(s + a, b, 0), g = f.height(p.x, p.y); colliders.addBox({ c: [p.x, p.y, g + .5], h: [.45, .45, 1.6], yaw: line.dir }); }
    // 车厢：一整件照模型量出地板、车壁登记成会动的甲板；门单独动，不算在里面
    const hull = roofGaps([{ parts: O.CAR.parts, matrix: new THREE.Matrix4() }], [], [], { low: -.2, walls: .14 }); { const [L, W] = line.size, r = .1, x0 = -L / 2 - .08, y0 = -W / 2 - .12, nx = Math.round(-2 * x0 / r) + 1, ny = Math.round(-2 * y0 / r) + 1, on = new Uint8Array(nx * ny); for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) on[j * nx + i] = 1; hull.under = [{ x0, y0, x1: -x0, y1: -y0, nx, ny, rc: r, on, h: new Float32Array(nx * ny) }]; } // 地板自己铺：平的一整块，两边各多出七厘米盖住和站台之间的缝，脚不会漏下去；最外一圈要空着，不然车外面也算有地板
    const [half, slide, face] = JSON.parse(spec.door), cars = [0, 1].map(k => {
      const g = new THREE.Group(); g.name = `缆车${k + 1}号`; movers.add(g); build('CAR', g); build('HANGER', g); const carriage = build('CARRIAGE', movers), doors = [1, -1].map(q => { const d = build('DOOR', g); d.rotation.z = q > 0 ? 0 : Math.PI; d.position.set(q * half, face, 0); return { d, q }; }); const lamp = V(0, 0, -1e4); ctx.addLamp({ pos: lamp, reach: 5 });
      return { k, g, carriage, doors, lamp, side: k ? -1 : 1, yaw: line.dir + (k ? Math.PI : 0), hull: colliders.addMover(hull, 6), p: {}, was: V(), aboard: false, first: false, rung: false };
    });
    // 秋千：坐上去朝富士山荡
    const [u, v, h, rope] = JSON.parse(spec.swing), c = Math.cos(top.yaw), n = Math.sin(top.yaw), seat = build('SWING', movers); seat.position.set(top.x + u * c - v * n, top.y + u * n + v * c, top.z + h); seat.rotation.z = top.yaw; const swing = { g: seat, rope, on: false, a: 0, w: 0, yaw: top.yaw + Math.PI / 2, foot: V(top.x + (u) * c - (v - 1.2) * n, top.y + (u) * n + (v - 1.2) * c, top.z + .05) };
    interact.add({ label: '荡秋千', pos: V(seat.position.x, seat.position.y, top.z + .6), radius: 1.7, when: () => hero.state === 'ground' && !swing.on, action: b => { swing.on = true; swing.w = .55; const q = swingSeat(swing); b.sit(q, swing.yaw, true); ctx.body?.riseAt?.(swing.foot); fx?.emit('sound', { id: 'rustle', pos: seat.position, gain: .35 }); } });
    // 镜头避开车厢：和路上的车同一套盒子
    const hulls = ctx.view?.hulls; if (ctx.view) ctx.view.hulls = (p, r) => { const l = hulls?.(p, r) || [], [L, W] = line.size; for (const b of cars) { const o = b.g.position; if (!b.aboard && Math.abs(o.x - p.x) < r + 3 && Math.abs(o.y - p.y) < r + 3) l.push({ x: o.x, y: o.y, z0: o.z - .34, z1: o.z + 2.5, c: Math.cos(b.yaw), s: Math.sin(b.yaw), u0: -L / 2, u1: L / 2, hw: W / 2, moving: !b.p.docked, lead: 0 }); } return l; };
    return { line, cars, wheel, swing, gap };
  };
  const get = () => job ||= raise().then(r => { R = r; run(0); }).catch(e => console.warn('缆车没有载入：', e));
  if (S?.ready) { const ready = S.ready; S.ready = (x, y) => Promise.all([ready(x, y), Math.hypot(x - mid.x, y - mid.y) < 420 ? get() : null]); } // 传送过来时一起等齐

  const q = V(), o = {}, swingSeat = w => { q.set(0, 0, -w.rope).applyAxisAngle(V(1, 0, 0), w.a); const c = Math.cos(w.g.rotation.z), n = Math.sin(w.g.rotation.z); return V(w.g.position.x + q.x * c - q.y * n, w.g.position.y + q.x * n + q.y * c, w.g.position.z + q.z - .42 + .035); }; // 坐标是座板面往下 42 厘米（sit 的约定）
  // 踩在车里的人跟着走：和船同一个做法，另外把人留在车厢里——开着的门以外，哪儿也出不去
  const ride = (b, line) => {
    const p = hero.pos, g = b.g.position, [L, W] = line.size, c = Math.cos(b.yaw), n = Math.sin(b.yaw), X = p.x - b.was.x, Y = p.y - b.was.y, u = X * c + Y * n, v = -X * n + Y * c, dz = p.z - b.was.z, inside = Math.abs(u) < L / 2 - .02 && Math.abs(v) < W / 2 - .02 && dz > -.45 && dz < 1.9 && (hero.state === 'ground' || hero.state === 'air');
    if (!inside) { if (b.aboard) leave(b); return; } if (!b.aboard) { b.aboard = true; if (ctx.view && !ctx.view.view.first) { b.first = true; ctx.view.setFirst(true); } /* 车厢小，跟在身后的镜头会卡在车外：上车换成第一视角，下车换回来 */ }
    const x0 = b.was.x, y0 = b.was.y, z0 = b.was.z, moved = Math.hypot(g.x - x0, g.y - y0) + Math.abs(g.z - z0) > 1e-6; if (moved) { p.x += g.x - x0; p.y += g.y - y0; p.z += g.z - z0; ctx.parts?.hero?.carry?.(x0, y0, z0, g.x, g.y, g.z, 0); }
    if (b.p.open < .85) { const mu = L / 2 - .40, mv = W / 2 - .42, uu = clamp(u, -mu, mu), vv = clamp(v, -mv, .40); /* +v 那侧靠窗是长凳 */ if (uu !== u || vv !== v) { p.x += (uu - u) * c - (vv - v) * n; p.y += (uu - u) * n + (vv - v) * c; } if (p.z < g.z - .02) { p.z = g.z; hero.vz = 0; } }
  };
  const leave = b => { b.aboard = false; if (b.first) { b.first = false; ctx.view?.setFirst(false); } };
  // 门没开时，外面的人也走不进车厢
  const block = (b, line) => { if (b.aboard || b.p.open > .6) return; const p = hero.pos, g = b.g.position, [L, W] = line.size, c = Math.cos(b.yaw), n = Math.sin(b.yaw), X = p.x - g.x, Y = p.y - g.y, u = X * c + Y * n, v = -X * n + Y * c, mu = L / 2 + .24, mv = W / 2 + .06; if (hero.state !== 'ground' || Math.abs(u) > mu || Math.abs(v) > mv || p.z > g.z + 2.4 || p.z + 1.4 < g.z - .34) return; const a = mv - Math.abs(v), e = mu - Math.abs(u); if (a < e) { const s = Math.sign(v) || 1; p.x -= n * a * s; p.y += c * a * s; } else { const s = Math.sign(u) || 1; p.x += c * e * s; p.y += n * e * s; } };

  const run = dt => {
    const { line, cars, wheel, swing } = R; clock += dt;
    for (const b of cars) {
      b.was.copy(b.g.position); line.pose(b.k, clock, b.p); const p = b.p, sway = Math.sin(clock * .9 + b.k * 2) * .007 * p.v; line.world(p.s, b.side * (line.gauge + line.hang * Math.sin(sway)), p.z - line.hang * Math.cos(sway), b.g.position); b.g.rotation.set(sway, 0, b.yaw, 'ZYX'); b.g.updateMatrixWorld(); // 绕着索轻轻晃，停稳了一点不晃
     
      line.world(p.s, b.side * line.gauge, p.z, b.carriage.position); b.carriage.rotation.set(0, -p.tilt * b.side, b.yaw, 'ZYX'); // 行走机构顺着索的坡，车厢始终垂着
      for (const { d, q } of b.doors) d.position.x = q * (.375 + .74 * p.open * p.open * (3 - 2 * p.open)); const near = b.g.position.distanceTo(hero.pos) < 26; b.lamp.set(b.g.position.x, b.g.position.y, b.g.position.z + 2.1); b.hull?.move(b.g.position.x, b.g.position.y, b.g.position.z, b.yaw);
      if (dt > 0) { ride(b, line); block(b, line); }
      const bell = p.docked && p.wait > REST - 3.2; if (bell && !b.rung && near) fx?.emit('sound', { id: 'chime', pos: b.g.position }); b.rung = bell; if (b.aboard && p.docked && p.wait < .2 && dt > 0 && !b.told) { b.told = true; ctx.say?.(p.end ? '山顶站到了。出站是观景台，屋顶上也能看富士山。' : '山麓站到了。', 4); } if (!p.docked) b.told = false;
    }
    wheel.rotation.z += (cars[0].p.end ? 1 : -1) * cars[0].p.v * SPEED / 1.8 * dt; // +y 那条往上走时，轮子跟着它转
    // 秋千：坐着时自己一下一下荡高，到三十来度为止；人走了慢慢停
    if (swing.on && hero.state !== 'sit') swing.on = false; const g = 9.8 / swing.rope, high = Math.sqrt(swing.a * swing.a + swing.w * swing.w / g); swing.w += (-g * Math.sin(swing.a) - (swing.on ? 0 : .35) * swing.w + (swing.on && high < .58 ? Math.sign(swing.w || 1) * .16 : 0)) * dt; swing.a += swing.w * dt; if (!swing.on && high < .01) swing.a = swing.w = 0; swing.g.rotation.set(swing.a, 0, top.yaw, 'ZYX'); if (swing.on && dt > 0) hero.pos.copy(swingSeat(swing));
  };
  return { movers, still, get line() { return R?.line; }, get cars() { return R?.cars; }, get gap() { return R?.gap; }, load: get, update(dt) {
    const d = camera.position.distanceTo(mid); if (d < LOAD) get(); if (!R) return; const on = d < SEEN + 120; movers.visible = still.visible = on; if (on || R.cars.some(b => b.aboard)) run(Math.min(dt, .1)); else clock += dt;
  } };
}

// 钢索：两条承载索、两条牵引索。远了按像素撑粗一点，不会断成一截一截；一公里外原地淡出
function ropes(line, base) {
  const P = [], N = [], I = [], sides = 6, s0 = -4.2, s1 = line.wheel, list = [[line.gauge, .026, 0], [-line.gauge, .026, 0], [line.gauge - .3, .013, -.06], [.3 - line.gauge, .013, -.06]], n = 110;
  for (const [y, r, d] of list) for (let i = 0; i <= n; i++) { const s = s0 + (s1 - s0) * i / n, z = line.z(s) + d, t = Math.atan(line.slope(s)), k = P.length / 3; for (let j = 0; j < sides; j++) { const a = j / sides * Math.PI * 2, b = Math.cos(a), e = Math.sin(a), nx = -Math.sin(t) * e, nz = Math.cos(t) * e; P.push(s + nx * r, y + b * r, z + nz * r); N.push(nx, b, nz); if (i < n) { const q = (j + 1) % sides; I.push(k + j, k + sides + j, k + sides + q, k + j, k + sides + q, k + q); } } }
  const g = new THREE.BufferGeometry(), v = P.length / 3; g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(v * 2), 2)); g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(v * 4).fill(128), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(v * 4), 4, true)); g.setIndex(I); g.applyMatrix4(base); g.computeBoundingSphere();
  const m = new THREE.Mesh(g, paintMaterial({ name: '缆车钢索', flat: '#3E4244', sway: false, cap: .2, vert: 'transformed += normal * clamp(distance(cameraPosition, position) * .00042 - .020, 0.0, .16);', tail: 'diffuseColor.a = wbDissolve(1.0 - smoothstep(780.0, 1000.0, d)); if (diffuseColor.a < .02) discard;' })); m.material.alphaToCoverage = true; m.name = '钢索'; m.castShadow = true; return m;
}
