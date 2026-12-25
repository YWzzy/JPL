import * as THREE from 'three';
import { light } from './light.js';
import { loadPack } from './pack.js';
import { Kin, seeded } from './animals.js';
import { beachSpot, swell } from './surf.js';

// 海鸥（黑尾鸥）：沙滩水线边站成一小群一小群，礁石和沉船上落着，近岸水面上漂着，天上绕着滑翔。人跑近、低空掠过，一片全惊起来，绕一圈再落回去。
// 每处海滩是一块栖息地（colony），只有离镜头最近的两处有鸟；模型是 scripts/m12_gull.py，骨架和分级沿用 animals.js 的 Kin。加一处海滩就在 places 里加一个点。
const TAU = Math.PI * 2, { sin, cos, atan2, hypot, abs, min, max, exp, PI, sqrt } = Math, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), wrap = a => atan2(sin(a), cos(a)), yawTo = (dx, dy) => atan2(dx, -dy);
// 收翅时各节怎么摆：w 上臂、t 翅尖；x y z 是绕哪根轴转，s 缩放，p 平移
const FOLD = { wz: 1.52, wx: .62, wy: .12, tz: .24, tx: -.40, wsx: .72, wsy: .48, tsx: .74, tsy: .20, tpx: -.062, px: .014, py: 0, pz: -.026 };
const EACH = 150, SEE = 900, FLOAT = -.105; // 每处多少只；多远以内才放鸟；浮在水上时脚底比水面低多少

export async function createGulls(ctx) {
  const { scene, terrain, camera, hero, fx, wind } = ctx, pack = await loadPack('gull'), group = new THREE.Group(); group.name = '海鸥'; scene.add(group);
  const K = new Kin(pack, 'RIG_GULL', EACH * 2, { lods: [{ name: 'GULL_L0', far: 9 }, { name: 'GULL_L1', far: 42 }, { name: 'GULL_L2', far: 1e9 }], cast: 'GULL_L1', group, woolBack: .012, line: .8, cap: 10 }); K.shown.fill(0);
  K.lods[2].meshes[1].visible = false; // 几个像素大的鸟不描边，不然白鸟远看是黑的
  const r = seeded(20260919), H = (x, y) => terrain.height(x, y), wreck = ctx.parts?.wreck, C = ctx.colliders, V = new THREE.Vector3(), A = new THREE.Vector3(), P = new THREE.Vector3(), hit = { x: 0, y: 0 };
  const free = (x, y, z, r) => !C.push(P.set(x, y, z), r, .4, .02); // 这儿没有礁石、桩子挡着

  // —— 一处海滩：从给的点往水边找，沿岸每 4 米记一个水线点 ——
  const survey = (x, y, extra = {}) => {
    const e = 8; let gx = H(x + e, y) - H(x - e, y), gy = H(x, y + e) - H(x, y - e), l = hypot(gx, gy) || 1; const sea = extra.sea || [-gx / l, -gy / l], along = [sea[1], -sea[0]], line = [];
    for (let q = -84; q <= 84; q += 4) { let X = x + along[0] * q, Y = y + along[1] * q; const s = H(X, Y) > .12 ? 1 : -1; let n = 0; while (n++ < 160 && (H(X, Y) - .12) * s > 0) { X += sea[0] * .5 * s; Y += sea[1] * .5 * s; } if (n < 160) line.push([X, Y]); }
    return line.length > 8 ? { x, y, sea, along, line, rocks: [], perches: [], ...extra } : null;
  };
  const f = terrain.fuji, shoreOf = ([x, y]) => { for (let d = 10; d < 700; d += 10) for (let k = 0; k < 16; k++) { const X = x + cos(k / 16 * TAU) * d, Y = y + sin(k / 16 * TAU) * d; if (H(X, Y) < 0 && H(X, Y) > -3 && terrain.water(X, Y) > -1 && terrain.water(X, Y) < 1) return [X, Y]; } return null; };
  const beach = beachSpot(terrain).spot, places = [[beach.x, beach.y, {}], ...(wreck ? [[...wreck.foot, { sea: wreck.sea, rocks: wreck.rocks, perches: wreck.perches, ship: true }]] : []), ...(f ? ['松原村', '矶边村', '富士市'].map(n => f.towns[n] && shoreOf(f.towns[n])).filter(Boolean).map(p => [...p, {}]) : [])], colonies = places.map(p => survey(...p)).filter(Boolean);
  // 水线边落脚的点：in 往岸上几米；水面上的点：out 往海里几米
  const floorOf = Math.floor, sandAt = c => { let x, y; for (let k = 0; k < 8; k++) { const i = min(c.line.length - 1, max(0, floorOf((c.group ?? c.line.length / 2) + (r() + r() - 1) * 2.2))), p = c.line[i], q = -(.3 + r() * r() * 5.5); x = p[0] + c.sea[0] * q + c.along[0] * (r() - .5) * 4; y = p[1] + c.sea[1] * q + c.along[1] * (r() - .5) * 4; if (free(x, y, H(x, y), .2)) break; } return [x, y, H(x, y)]; };
  const waterAt = c => { const p = c.line[floorOf(clamp(.5 + (r() + r() - 1) * .7, 0, .99) * c.line.length)]; for (let k = 0; k < 8; k++) { const q = 5 + r() * r() * 60, x = p[0] + c.sea[0] * q, y = p[1] + c.sea[1] * q; if (H(x, y) < -.55 && free(x, y, -.2, .7)) return [x, y, 0]; } return null; };
  const wetTo = (x, y) => max(H(x, y), 0);

  // —— 飞的路线：绕着岸边、海面、船打转的椭圆，高低不一 ——
  const orbit = (c, b) => { const ship = c.ship && r() < .36, p = c.line[floorOf(clamp(.5 + (r() + r() - 1) * .6, 0, .99) * c.line.length)], q = ship ? 0 : r() < .62 ? 4 + r() * 30 : 34 + r() * 55; b.o = ship ? { x: W_.x, y: W_.y, rx: 122 + r() * 40, ry: 40 + r() * 42, z: 20 + r() * 34, a: W_.head } : { x: p[0] + c.sea[0] * q, y: p[1] + c.sea[1] * q, rx: 12 + r() * 34, ry: 8 + r() * 16, z: 3 + r() * r() * 26, a: r() * PI }; b.th = r() * TAU; b.dir = r() < .5 ? 1 : -1; b.cruise = 7.5 + r() * 3; };
  const W_ = wreck ? (await import('./wreck.js')).WRECK : { x: 0, y: 0, head: 0 };
  const orbitAt = (o, th, z, out) => { const u = cos(th) * o.rx, v = sin(th) * o.ry, c = cos(o.a), s = sin(o.a); return out.set(o.x + u * c - v * s, o.y + u * s + v * c, max(o.z + z, 0)); };

  const birds = Array.from({ length: EACH * 2 }, (_, i) => ({ i, slot: i < EACH ? 0 : 1, p: new THREE.Vector3(), v: new THREE.Vector3(), yaw: 0, pitch: 0, bank: 0, w: 0, st: 'off', tm: 0, look: 0, lookTo: 0, peck: 0, preen: 0, call: 0, step: 0, seed: (i * .618) % 1 * 40, size: 1.08 + r() * .22, legs: 0 })), slots = [null, null];
  const settle = (b, c, kind, at) => { b.st = kind; b.p.set(...at); b.home = at; b.v.set(0, 0, 0); b.pitch = b.bank = 0; b.w = kind === 'fly' ? 1 : 0; b.legs = kind === 'fly' ? 1 : 0; b.tm = r() * 8; b.yaw = yawTo(-wind.dir.value.x, -wind.dir.value.y) + (r() - .5) * 1.3; b.act = 'idle'; }; // 站着都迎着风
  const people = (s, c) => { // 把一处海滩住满
    const mine = birds.filter(b => b.slot === s), rocks = [...c.rocks].sort(() => r() - .5), perches = [...c.perches].sort(() => r() - .5); slots[s] = c; let n = 0;
    for (const b of mine) { b.c = c; const k = n++ / mine.length; if (k < .38) { orbit(c, b); settle(b, c, 'fly', [0, 0, 0]); orbitAt(b.o, b.th, 0, b.p); b.v.set(1, 0, 0); } else if (k < .50) { const w = waterAt(c); b.spot = 'float'; w ? settle(b, c, 'float', w) : settle(b, c, 'stand', sandAt(c)); } else if (k < .61 && rocks.length) { const q = rocks.pop(); b.spot = 'rock'; settle(b, c, 'stand', q); } else if (k < .72 && perches.length) { b.spot = 'perch'; settle(b, c, 'stand', perches.pop()); } else { if (--c.left > 0 && c.group !== undefined); else { c.group = clamp((.5 + (r() + r() - 1) * .42) * c.line.length, 1, c.line.length - 2); c.left = 3 + r() * r() * 14; } /* 一群三五只到十几只，中间多、两头少 */ b.spot = 'sand'; settle(b, c, 'stand', sandAt(c)); } K.shown[b.i] = 1; }
  };
  const census = () => { const e = camera.position, near = colonies.map(c => [hypot(c.x - e.x, c.y - e.y), c]).filter(q => q[0] < SEE).sort((a, b) => a[0] - b[0]).slice(0, 2).map(q => q[1]); for (let s = 0; s < 2; s++) if (slots[s] && !near.includes(slots[s])) { for (const b of birds) if (b.slot === s) { K.shown[b.i] = 0; b.st = 'off'; } slots[s] = null; } for (const c of near) if (!slots.includes(c)) people(slots.indexOf(null), c); };

  // —— 姿势 ——
  const B = Object.fromEntries(Object.keys(K.id).map(k => [k, K.id[k] * 3])), rot = new Float32Array(K.nb * 3), shift = new Float32Array(K.nb * 3), scl = new Float32Array(K.nb * 3).fill(1);
  const pose = (b, t) => { // w：翅膀张开几成；飞的时候多半在滑翔，隔一阵扇几下，起飞降落扇得急
    const w = b.w, fold = 1 - w, fly = b.st === 'fly' || b.st === 'land', hard = b.st === 'land' || b.up > 0 ? 1 : 0, glide = fly ? sm(-.25, .25, sin(t * .7 + b.seed * 2.1)) * (1 - hard) * (1 - sm(.4, 1.6, b.v.z)) : 0, s = t * lerp(12.5, 17, hard) + b.seed * 3, beat = fly ? sin(s) * (1 - glide) : 0, up = beat * lerp(.50, .85, hard) + .10 + glide * .05, hand = -cos(s - .5) * .45 * (1 - glide) - .20 * glide;
    rot.fill(0); rot[B.wingL + 1] = -up * w; rot[B.wingR + 1] = up * w; rot[B.tipL + 1] = -(hand * w); rot[B.tipR + 1] = hand * w; const sweep = (.10 + .10 * glide) * w; // 收翅：往后掠，羽面竖起来贴住身侧，黑翅尖叠在尾巴上
    const F = FOLD; rot[B.wingL + 2] = F.wz * fold; rot[B.wingR + 2] = -F.wz * fold; rot[B.wingL] = rot[B.wingR] = F.wx * fold; rot[B.wingL + 1] += F.wy * fold; rot[B.wingR + 1] -= F.wy * fold; rot[B.tipL + 2] = F.tz * fold + sweep; rot[B.tipR + 2] = -F.tz * fold - sweep; rot[B.tipL] = rot[B.tipR] = F.tx * fold;
    for (const q of ['wingL', 'wingR']) { scl[B[q]] = lerp(F.wsx, 1, w); scl[B[q] + 1] = lerp(F.wsy, 1, w); } for (const q of ['tipL', 'tipR']) { scl[B[q]] = lerp(F.tsx, 1, w); scl[B[q] + 1] = lerp(F.tsy, 1, w); } shift[B.tipL] = F.tpx * fold; shift[B.tipR] = -F.tpx * fold; shift[B.wingL] = F.px * fold; shift[B.wingR] = -F.px * fold; shift[B.wingL + 1] = shift[B.wingR + 1] = F.py * fold; shift[B.wingL + 2] = shift[B.wingR + 2] = F.pz * fold;
    const air = fly ? w : 0, pk = b.peck, pr = b.preen, cry = b.call; rot[B.body] = pk * .50 - cry * .12; rot[B.neck] = pk * .85 + air * .85 - pr * .3 - cry * .35; rot[B.head] = pk * .30 - air * .80 + pr * .7 - cry * .50; rot[B.neck + 2] = b.look * .45 + pr * 1.2; rot[B.head + 2] = b.look * .75 + pr * 1.1; rot[B.tail] = (fly ? hard * .35 : 0) + .05 * sin(t * .8 + b.seed);
    const tuck = b.legs * 1.45, k = sin(b.step) * .5; rot[B.laL] = -tuck + k * (1 - b.legs) - pk * .5; rot[B.laR] = -tuck - k * (1 - b.legs) - pk * .5; rot[B.lbL] = -rot[B.laL] * .8 - pk * .4; rot[B.lbR] = -rot[B.laR] * .8 - pk * .4;
    K.pose(b.i, b.p.x, b.p.y, b.p.z, b.yaw, b.pitch, b.bank, b.size, rot, shift, scl, null);
  };

  // —— 动作 ——
  const flush = (b, lag) => { if (b.st !== 'stand' && b.st !== 'float') return; b.st = 'wait'; b.tm = lag; b.fat = .3; }, cry = (b, gain = .5) => { b.call = 1; fx.emit('sound', { id: 'gull', pos: b.p.clone(), gain }); };
  // 船、礁石、码头、人：前头一秒多的路被挡住就先拔高；真挨上了顺着滑开，不从里头穿过去。near：离落脚点多远，快落下时不躲落脚的那根栏杆
  const dodge = (b, dt, near) => {
    b.fat = damp(b.fat ?? .3, near > 5 ? .62 : .3, 2, dt); const busy = b.p.z < 5 || hypot(b.p.x - W_.x, b.p.y - W_.y) < 125; /* 空旷的地方不用查 */ if (!busy) b.over = false; else if ((tick + b.i) % 4 === 0) b.over = near > 5 && b.v.lengthSq() > 1 && C.ray(b.p, V.copy(b.v).multiplyScalar(1.3).add(b.p), .3) < 1; if (b.over) { b.v.z += 16 * dt; b.v.x *= 1 - .8 * dt; b.v.y *= 1 - .8 * dt; }
    P.copy(b.p); b.p.addScaledVector(b.v, dt); if (busy && C.push(b.p, b.fat, .35, .05, hit, P)) { const into = b.v.x * hit.x + b.v.y * hit.y; if (into < 0) { b.v.x -= hit.x * into; b.v.y -= hit.y * into; } if (near > 5) b.v.z += 6 * dt; } if (busy && near > .6) C.cover(P, b.p, .4);
    const h = hero.pos, dx = b.p.x - h.x, dy = b.p.y - h.y, dz = b.p.z - h.z - .6, d = hypot(dx, dy, dz * .7); if (d < 2.6 && d > .01) { const k = (2.6 - d) * 14 * dt / d; b.v.x += dx * k; b.v.y += dy * k; b.v.z += abs(dz) * k * .5; }
  };
  const steer = (b, to, v, dt, turn, near = 99) => { V.copy(to).sub(b.p); const e = V.length(); V.setLength(v); b.v.lerp(V, 1 - exp(-turn * dt)); dodge(b, dt, near); const s = hypot(b.v.x, b.v.y); if (s > .4) { const y = yawTo(b.v.x, b.v.y), d = wrap(y - b.yaw); b.bank = damp(b.bank, clamp(d / max(dt, .001) * -.35, -.75, .75), 2.5, dt); b.yaw += d * (1 - exp(-7 * dt)); } b.pitch = damp(b.pitch, clamp(-atan2(b.v.z, max(s, 1)) * .8, -.6, .5), 4, dt); return e; };
  const landing = b => { const c = b.c, at = b.spot === 'rock' || b.spot === 'perch' ? b.home : b.spot === 'float' ? waterAt(c) : sandAt(c); if (!at) return false; b.home = at; b.st = 'land'; b.tm = 20; return true; };
  const live = (b, dt, t, danger) => {
    b.tm -= dt; b.up = max(0, (b.up || 0) - dt); b.call = max(0, b.call - dt * 1.4); let pk = 0, pr = 0, w = 0, legs = 0, look = b.look; const c = b.c;
    if (b.st === 'wait') { if (b.tm < 0) { b.st = 'fly'; b.up = 1.5; b.rest = 9 + r() * 22; orbit(c, b); if (!(c.ship && b.o.rx > 100)) b.o.z = 6 + r() * 16; const away = atan2(b.p.y - hero.pos.y, b.p.x - hero.pos.x) + (r() - .5); b.v.set(cos(away) * 3, sin(away) * 3, 3.2); b.th = atan2(b.p.y - b.o.y, b.p.x - b.o.x) - b.o.a; if (r() < .30) cry(b, .6); } w = b.tm < .15 ? 1 : 0; }
    else if (b.st === 'fly') { w = 1; legs = 1; const o = b.o; orbitAt(o, b.th, sin(t * .23 + b.seed) * min(5, o.z * .3), A); if (A.distanceToSquared(b.p) < 90) b.th += b.dir * b.cruise / sqrt((o.rx * sin(b.th)) ** 2 + (o.ry * cos(b.th)) ** 2) * dt * 1.15; const lee = 1 + .14 * (b.v.x * wind.dir.value.x + b.v.y * wind.dir.value.y) / 9; steer(b, A, b.cruise * lee, dt, b.up > 0 ? 1.4 : 2.1); const g = wetTo(b.p.x, b.p.y) + 1.1; if (b.p.z < g) { b.p.z = g; b.v.z = max(b.v.z, .8); } if (b.rest !== undefined && (b.rest -= dt) < 0 && !danger(b.home || [b.p.x, b.p.y], 13)) { if (landing(b)) b.rest = undefined; else b.rest = 5; } }
    else if (b.st === 'land') { w = 1; const [x, y] = b.home, flat = hypot(x - b.p.x, y - b.p.y), z = b.home[2] + (b.spot === 'float' ? FLOAT : 0); legs = sm(7, 16, flat); A.set(x, y, z + min(flat * .30, 14) + (flat > .8 ? .25 : 0)); const e = steer(b, A, clamp(flat * .9, 1.3, b.cruise), dt, 2.6 + 3 / max(flat, .6), flat); if (flat < 5) b.pitch = damp(b.pitch, -.45, 5, dt); if (e < .32 || flat < .25) { b.p.set(x, y, z); b.st = b.spot === 'float' ? 'float' : 'stand'; b.tm = 2 + r() * 5; b.v.set(0, 0, 0); b.act = 'idle'; } else if (b.tm < 0) { b.st = 'fly'; b.rest = 6; } if (danger(b.home, 9)) { b.st = 'fly'; b.rest = 10 + r() * 8; } }
    else { // 站着、漂着
      b.bank = damp(b.bank, 0, 6, dt); b.pitch = damp(b.pitch, 0, 6, dt); const wet = b.st === 'float';
      if (wet) { legs = .9; b.p.x += sin(t * .21 + b.seed) * .06 * dt; b.p.y += cos(t * .17 + b.seed) * .06 * dt; const z = swell(b.p.x, b.p.y); if (z > 1.1) flush(b, 0); b.p.z = FLOAT * b.size + z + sin(t * 1.25 + b.seed) * .035; b.bank = sin(t * 1.1 + b.seed * 2) * .07; b.yaw += sin(t * .13 + b.seed) * .05 * dt; }
      if (b.tm < 0) { const q = r(); b.act = q < .30 ? 'look' : q < .46 ? 'preen' : q < .60 && !b.spotHigh ? 'peck' : q < .74 && b.spot === 'sand' && !wet ? 'walk' : 'idle'; b.tm = 1.5 + r() * 5; b.lookTo = b.act === 'look' ? (r() - .5) * 2.4 : (r() - .5) * .5; if (b.act === 'walk') { const a = r() * TAU; b.to = [b.p.x + cos(a) * 1.6, b.p.y + sin(a) * 1.6]; } if (r() < .035) { b.rest = 12 + r() * 25; b.st = 'wait'; b.tm = 0; } } // 隔一阵总有一只自己飞起来转一圈
      if (b.act === 'peck' && b.spot !== 'perch') pk = sm(.1, .6, sin(t * 2.2 + b.seed)); else if (b.act === 'preen') pr = 1;
      if (b.act === 'walk' && b.st === 'stand') { const dx = b.to[0] - b.p.x, dy = b.to[1] - b.p.y, g = H(b.to[0], b.to[1]); if (hypot(dx, dy) > .15 && g > .02 && g < 1.6 && free(b.p.x + dx * .3, b.p.y + dy * .3, b.p.z, .12)) { b.yaw += wrap(yawTo(dx, dy) - b.yaw) * (1 - exp(-6 * dt)); b.p.x += sin(b.yaw) * .32 * dt; b.p.y -= cos(b.yaw) * .32 * dt; b.p.z = H(b.p.x, b.p.y); b.step += dt * 11; b.home = [b.p.x, b.p.y, b.p.z]; } else b.act = 'idle'; } else b.step = damp(b.step, Math.round(b.step / PI) * PI, 8, dt);
    }
    b.w = damp(b.w, w, w ? 9 : 5, dt); b.legs = damp(b.legs, legs, 4, dt); b.peck = damp(b.peck, pk, 9, dt); b.preen = damp(b.preen, pr, 4, dt); b.look = damp(look, pr || pk ? 0 : b.lookTo || 0, 5, dt);
  };

  const view = new THREE.Frustum(), M = new THREE.Matrix4(); let scan = 0, callAt = 2, tick = 0; census(); fx.on('visit', () => { scan = 0; });
  const update = (dt, t) => {
    dt = min(dt, .1); tick++; if ((scan -= dt) < 0) { scan = .8; census(); } if (!slots[0] && !slots[1]) { if (K.alive) K.sort(camera.position); return; }
    const p = hero.pos, e = camera.position, low = p.z - wetTo(p.x, p.y) < 16, v = hero.speed || 0, reach = !low ? 0 : hero.state === 'fly' || hero.state === 'air' ? 15 : hero.state === 'drive' ? 16 : v > 3.4 ? 11 : v > .4 ? 4.6 : 1.7, danger = (q, R) => reach > 0 && hypot(q[0] - p.x, q[1] - p.y) < R;
    if (reach) for (const b of birds) if ((b.st === 'stand' || b.st === 'float') && abs(b.p.x - p.x) < reach && abs(b.p.y - p.y) < reach && b.p.distanceTo(p) < reach) { // 一只起飞，旁边的跟着起，由近到远
      flush(b, r() * .12); let any = 0; for (const o of birds) if (o !== b && (o.st === 'stand' || o.st === 'float')) { const d = o.p.distanceTo(b.p); if (d < 7) { flush(o, .1 + d * .09 + r() * .25); any++; } } if (any > 2) fx.emit('sound', { id: 'flutter', pos: b.p.clone(), gain: 1 }); }
    for (const b of birds) { if (b.st === 'off') continue; const d = hypot(b.p.x - e.x, b.p.y - e.y), skip = d > 260 ? 4 : d > 110 ? 2 : 1; b.acc = (b.acc || 0) + dt; if ((tick + b.i) % skip) continue; const q = min(b.acc, .16); b.acc = 0; live(b, q, t, danger); pose(b, t); }
    if ((callAt -= dt) < 0) { const near = birds.filter(b => b.st !== 'off' && b.p.distanceTo(e) < 130); callAt = near.length ? (1.2 + r() * 4.5) * (1 + 6 * light.wbNight.value) * (near.length < 12 ? 2 : 1) : 4; if (near.length) cry(near[floorOf(r() * near.length)], .35 + r() * .35); }
    view.setFromProjectionMatrix(M.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth); K.sort(e, view);
  };
  return { group, update, birds, colonies, slots, K, pose, FOLD };
}
