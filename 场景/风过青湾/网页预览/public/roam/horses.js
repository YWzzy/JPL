import * as THREE from 'three';
import { loadPack, build } from './pack.js';
import { paintMaterial } from './paint.js';
import { Kin, Pet, makeWorld, makeHearts, seeded } from './animals.js';
import { swell } from './surf.js';

// 老村子的马：在马场里吃草、溜达，能摸、能骑、能吹口哨叫过来。模型来自 scripts/m11_horse.py，骨架步法沿用 animals.js 的 Kin / Pet。
// 骑马走 body.ride 那条路（和开车、冲浪一样）：这里每帧先走马，再把人放到鞍上，并告诉 hero.js 手该握在哪、脚该踩在哪。
const TAU = Math.PI * 2, { sin, cos, atan2, hypot, abs, min, max, exp, PI, sqrt, acos } = Math, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), wrap = a => atan2(sin(a), cos(a)), yawTo = (dx, dy) => atan2(dx, -dy), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

// 四匹马。kind 是资产包里的名字；scale 大小；at 在马场里站哪儿（相对中心）
const HERD = [
  { kind: 'CHESTNUT', name: '阿栗', scale: 1.00, at: [2.6, -2.4, .7] }, { kind: 'BAY', name: '枣儿', scale: 1.03, at: [-3.6, 2.8, -2.2] },
  { kind: 'GREY', name: '霜降', scale: .97, at: [3.4, 3.6, 2.6] }, { kind: 'DARK', name: '小炭', scale: 1.05, at: [-2.4, -4.2, -.6] },
];
// 资产里的几个点（静止骨架坐标，米），改了 m11_horse.py 的尺寸要一起改：鞍面、马镫踏面、嚼环、骑着时手握缰的地方、没人骑时缰绳搭在哪
const AT = { seat: [0, .02, 1.332], stirrup: [.303, -.055, .742], bit: [.062, -1.005, 1.364], grip: [.050, -.300, 1.560], rest: [.030, -.330, 1.345], horn: [.05, -.205, 1.470], cantle: [.06, .205, 1.425] };
const SEAT = .42, GO = { walk: 1.8, trot: 4.4, run: 10.4 }, RIDEUP = 1.15; // SEAT：坐姿里坐面比 pos 高多少；速度米/秒；上马用几秒
const PATS = { neckL: [[0, -.47, 1.22], [0, -.64, 1.47], [1, 0, .1]], neckR: [[0, -.47, 1.20], [0, -.60, 1.38], [-1, 0, -.15]], face: [[0, -.895, 1.515], [0, -.985, 1.425], [0, -.7, .72], .12], rumpL: [[0, .36, 1.08], [0, .56, 1.10], [1, 0, .8]], rumpR: [[0, .36, 1.08], [0, .56, 1.10], [-1, 0, .8]] };

// 马的步子：慢走、小跑、奔跑。奔跑时步幅大、蹄子踩地的时间短，中间有一瞬四蹄腾空
const GAITS = [{ o: [.25, .75, 0, .5], duty: .62, s0: .85, s1: 1.25, lift: .12, up: .62 }, { o: [0, .5, .5, 0], duty: .38, s0: .95, s1: 1.12, lift: .20, up: 1.85 }, { o: [.50, .64, 0, .14], duty: .20, s0: 1.0, s1: 1.05, lift: .32, up: 99 }], LONG = .26, HANG = .56;
const FORE = -.40, HIND = .60, CORE = .95, FLOAT = 1.10; // 前后腿离身子中心多远；身子中心多高（跳起来绕它俯仰）；浮在水里时脚底在水面下多少
// 跳：a 从 0 起跳到 1 落地。pitch 前后仰（负是抬头），neck 脖子；前蹄、后蹄在身子坐标里的前后 y、离地 z、蹄子勾起 f。
// 先抬前身、后腿蹬直，腾空时前腿收在胸下、后腿跟着收起，落地前前腿先伸出去接地，后腿再跟到身下
const LEAP = { a: [0, .18, .44, .74, 1], pitch: [-.16, -.36, -.06, .30, .10], neck: [-.12, -.22, .20, .26, .06], front: { y: [-.46, -.50, -.54, -.84, -.70], z: [.05, .38, .50, .20, 0], f: [.4, 1.1, 1.5, .5, 0] }, hind: { y: [.84, 1.04, 1.04, .66, .40], z: [0, .03, .36, .34, .08], f: [0, .5, 1.3, 1.0, .3] } };
const keyed = (K, a) => { const T = LEAP.a; let i = 0; while (i < T.length - 2 && a > T[i + 1]) i++; const u = clamp((a - T[i]) / (T[i + 1] - T[i]), 0, 1), s = j => j <= 0 || j >= T.length - 1 ? 0 : (K[j + 1] - K[j - 1]) / (T[j + 1] - T[j - 1]), h = T[i + 1] - T[i], p = s(i) * h, q = s(i + 1) * h, d = K[i + 1] - K[i]; return K[i] + u * (p + u * (3 * d - 2 * p - q + u * (p + q - 2 * d))); };
class Horse extends Pet {
  constructor(kin, o) { super(kin, 0, { kind: 'horse', accel: 3.2, soft: .85, ...o }); Object.assign(this, { gaits: GAITS, stretch: .80, graze: 1, wantGraze: 1, dipA: 1.5, ground0: 0, wind: 0, chew: 0, earBack: 0, st: 'graze', tm: 2 + this.r() * 8, tx: this.x, ty: this.y, swat: 0, swatAt: 2, was: new Uint8Array(4), leap: null, prep: 0, crouch: 0, squat: 0, afloat: false, swim: 0, lift: 0 }); }
  // 换个地方站：脚下的高度重新取
  moveTo(x, y, yaw = this.yaw) { Object.assign(this, { x, y, yaw, v: 0, turn: 0, leap: null, prep: 0, afloat: false, swim: 0, lift: 0, bob: 0, rock: 0 }); this.base = undefined; this.base = this.z = this.ground(x, y); this.plant(); }
  // 身子的高低、前后仰直接量肩和胯底下的地，不等蹄子落稳：跑上拱桥、陡坡时身子跟得上
  level(k) {
    const c = cos(this.yaw), n = sin(this.yaw), m = this.scale, at = (a, b) => this.ground(this.x + (c * a - n * b) * m, this.y + (n * a + c * b) * m), F = at(0, FORE), B = at(0, HIND), q = k >= 1 ? 1 : 1 - (1 - k) ** (1.6 + this.v * .30), p = k >= 1 ? 1 : 1 - (1 - k) ** (1.1 + this.v * .12);
    this.z += (lerp(F, B, FORE / (FORE - HIND)) - this.z) * q; this.pitch += (atan2(B - F, (HIND - FORE) * m) - this.pitch) * p; this.roll += (atan2(at(-.2, .1) - at(.2, .1), .4 * m) * .45 - this.roll) * p;
  }
  jump() { if (this.leap || this.prep > 0 || this.afloat) return false; this.prep = .13; return true; }
  // 走一步，并报告哪只蹄子刚落地。水深过胸就改成游，起跳以后交给 soar
  move(dt, want, face, rate = 2.2) {
    this.crouch = damp(this.crouch, this.prep > 0 ? 1 : 0, 18, dt); this.squat = damp(this.squat, 0, 6, dt); if (this.leap) { this.soar(dt, face); return; }
    if (this.prep > 0 && (this.prep -= dt) <= 0) { this.prep = 0; const h = .52 + min(.42, this.v * .045); this.leap = { a: 0, h, T: .80 * sqrt(h), z0: this.z }; this.soar(dt, face); return; }
    const w = this.waterAt(this.x, this.y), deep = w - this.ground(this.x, this.y); if (this.afloat ? deep > (FLOAT - .06) * this.scale : deep > FLOAT * this.scale) { this.paddle(dt, want, face, rate, w); return; } if (this.afloat) { this.afloat = false; this.base = this.ground(this.x, this.y); this.plant(); } this.swim = damp(this.swim, 0, 5, dt);
    this.was.set(this.up); super.move(dt, want, face, rate); this.settle(); this.tidy(); for (let j = 0; j < 4; j++) if (this.was[j] && !this.up[j]) this.onStep?.(j);
  }
  settle() { this.base = this.ground(this.x, this.y); } // 记下身子正底下的高度，四周的地都从这里一小步一小步量过去
  // 每条腿守住自己那一侧：左腿不越过右腿，前腿不插到后腿中间
  tidy() { const c = cos(this.yaw), n = sin(this.yaw), k = this.scale, { out, foot, up } = this; this.kin.legs.forEach((l, j) => { const f = j * 4, dx = out[f] - this.x, dy = out[f + 1] - this.y, e = j & 1 ? -1 : 1, a = dx * c + dy * n, b = dy * c - dx * n, a1 = e * clamp(e * a, .085 * k, .22 * k), b1 = clamp(b, (l.y - .50) * k, (l.y + .45) * k); if (abs(a1 - a) + abs(b1 - b) < 1e-4) return; out[f] = this.x + c * a1 - n * b1; out[f + 1] = this.y + n * a1 + c * b1; if (!up[j]) { foot[f] = out[f]; foot[f + 1] = out[f + 1]; } }); }
  steerBy(dt, face, rate) { this.turn = damp(this.turn, clamp(wrap(face - this.yaw) * 3, -rate, rate), 7, dt); this.yaw = wrap(this.yaw + this.turn * dt); this.x += sin(this.yaw) * this.v * dt; this.y -= cos(this.yaw) * this.v * dt; }
  // 腾空：身子绕中心俯仰，四条腿照 LEAP 收放；落点的高低提前接上，落地不会一顿
  soar(dt, face) {
    const L = this.leap, k = this.scale; L.a = min(1, L.a + dt / L.T); const a = L.a; this.steerBy(dt, face, .7); const arc = 4 * L.h * a * (1 - a), g = this.drop(this.x, this.y, this.z + arc + .2); this.base = g; this.z = lerp(L.z0, g, sm(.30, 1, a)); this.pitch *= exp(-6 * dt); this.roll *= exp(-6 * dt); this.lift = this.bob = arc; this.rock = keyed(LEAP.pitch, a); this.nod = 0; this.act = 1;
    const c = cos(this.yaw), n = sin(this.yaw), sp = sin(this.rock), cp = cos(this.rock); this.kin.legs.forEach((l, j) => { const f = j * 4, K = j < 2 ? LEAP.front : LEAP.hind, t = clamp(a + (j & 1 ? -.035 : .035) * sin(PI * a), 0, 1), y0 = keyed(K.y, t), z0 = keyed(K.z, t) - CORE, y = (y0 * cp - z0 * sp) * k, z = (CORE + y0 * sp + z0 * cp) * k, x = l.x * k; this.out[f] = this.foot[f] = this.x + c * x - n * y; this.out[f + 1] = this.foot[f + 1] = this.y + n * x + c * y; const gz = this.drop(this.out[f], this.out[f + 1], this.z + arc + .2); this.out[f + 2] = this.foot[f + 2] = max(gz, this.z + arc + z); this.out[f + 3] = keyed(K.f, t); });
    if (a < 1) return; this.leap = null; this.lift = 0; this.bob = 0; this.squat = 1; this.phase = .52; for (let j = 0; j < 4; j++) { const f = j * 4, g3 = j * 3, sw = j > 1 ? 1 : 0; this.up[j] = sw; this.s[j] = sw * .35; for (let i = 0; i < 3; i++) this.from[g3 + i] = this.to[g3 + i] = this.foot[f + i]; if (!sw) { this.foot[f + 2] = this.ground(this.foot[f], this.foot[f + 1]); this.onStep?.(j, true); } } // 前蹄先着地，后腿接着往前跟，直接续上跑的步子
  }
  // 游：背和脖子露在水面上，四条腿在水下轮流划
  paddle(dt, want, face, rate, w) {
    if (!this.afloat) { this.afloat = true; this.stroke = 0; } this.swim = damp(this.swim, 1, 4, dt); this.v += clamp(min(want, 3.4) - this.v, -3 * dt, 1.8 * dt); if (this.v < .02 && want < .02) this.v = 0; this.steerBy(dt, face, min(rate, 1.3)); this.gait = 0; this.act = 1; this.up.fill(0); const k = this.scale, was = this.phase; this.phase = (this.phase + dt * (.55 + this.v * .20)) % 1; const a = this.phase * TAU, c = cos(this.yaw), n = sin(this.yaw);
    this.z = damp(this.z, w - FLOAT * k, 6, dt); this.base = this.z; this.pitch = damp(this.pitch, -.09 - this.v * .02, 3, dt); this.roll = damp(this.roll, sin(a) * .03, 4, dt); this.bob = sin(a * 2) * .025; this.rock = sin(a * 2 + .8) * .02; this.nod = sin(a * 2) * .04;
    this.kin.legs.forEach((l, j) => { const f = j * 4, u = a + GAITS[0].o[j] * TAU, x = l.x * k, y = (l.y + .24 * cos(u) + (j < 2 ? -.06 : .10)) * k; this.out[f] = this.foot[f] = this.x + c * x - n * y; this.out[f + 1] = this.foot[f + 1] = this.y + n * x + c * y; this.out[f + 2] = this.foot[f + 2] = this.z + (.16 + .20 * max(0, -sin(u))) * k; this.out[f + 3] = .5 + .6 * max(0, -sin(u)); });
    if ((was < .5) !== (this.phase < .5)) this.onStroke?.(w);
  }
  // 俯仰分两份：坡度那份绕脚底转，起伏、腾空那份绕身子中心转，人坐在鞍上才不会被前后甩
  write(drop = 0, pitch = 0) { const p = this.rock + pitch, h = CORE * this.scale * sin(p), x = this.x, y = this.y; this.x -= sin(this.yaw) * h; this.y += cos(this.yaw) * h; super.write(drop - CORE * this.scale * (1 - cos(p)), pitch); this.x = x; this.y = y; }
  // 嘴离地多高：给定脖子弯的角度，顺着 前胸 → 颈下 → 颈上 → 头 四节算过去。够草时前胸压低、脖子抻长一截，头接近竖直
  muzzle(a) { const g = this.graze, c0 = .30 * g, l = 1 + LONG * g, seg = [[-.230, .130, c0], [-.185 * l, .255 * l, c0 + a], [-.150 * l, .215 * l, c0 + a], [-.325, -.318, HANG * g]]; let z = 1.0 - .062 * g, y = -.20; for (const [dy, dz, t] of seg) { z += dy * sin(t) + dz * cos(t); y += dy * cos(t) - dz * sin(t); } return [y, z]; }
  show(dt) {
    const { rot: R, scl: S, shift: M, b, r } = this, t = this.clock += dt, leap = this.leap ? this.leap.a : -1, crane = leap >= 0 ? keyed(LEAP.neck, leap) : 0, wet = this.swim, run = this.gait === 2 ? this.act : leap >= 0 ? 1 : 0, trot = this.gait === 1 ? this.act : 0, breath = sin(t * (1.5 + run * 5)) * (.006 + run * .008);
    this.graze = damp(this.graze, this.wantGraze, 2.2, dt); this.lookY = damp(this.lookY, this.wantY, 3.6, dt); this.lookP = damp(this.lookP, this.wantP, 3.6, dt); this.tilt = damp(this.tilt, this.wantTilt, 4, dt);
    if (t > this.blinkAt) { this.blinkAt = t + 1.8 + r() * 4; this.blink = .16; } this.blink = max(0, this.blink - dt); this.eye = damp(this.eye, this.blink > 0 ? .06 : 1 - this.shut * .90, 24, dt);
    if (t > this.earAt) { this.earAt = t + 1.2 + r() * 4; this.ear = .45; this.earSide = r() < .5 ? 1 : -1; } this.ear = max(0, this.ear - dt); if (t > this.swatAt) { this.swatAt = t + 3 + r() * 7; this.swat = 1.4; } this.swat = max(0, this.swat - dt);
    const G = sm(0, 1, this.graze), up = 1 - G, k = this.scale;
    // 低头吃草：每隔一会儿量一下嘴前面的地有多高，再解出脖子弯多少，嘴刚好碰到草
    if (G > .02 && (this.probeAt = (this.probeAt || 0) - dt) < 0) { this.probeAt = .3; const d = 1.12 * k; this.groundTo = (this.ground(this.x + sin(this.yaw) * d, this.y - cos(this.yaw) * d) - this.z) / k + sin(this.pitch) * 1.1; }
    this.ground0 = damp(this.ground0, this.groundTo || 0, 4, dt); if (G > .02) { let lo = .4, hi = 2.1; for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2; if (this.muzzle(m)[1] > this.ground0 + .05) lo = m; else hi = m; } this.dipA = lo; }
    M[b.chest + 2] = -.05 * G; M[b.faL + 2] = M[b.faR + 2] = .045 * G; M[b.neck2 + 1] = -.185 * LONG * G; M[b.neck2 + 2] = .255 * LONG * G; M[b.head + 1] = -.150 * LONG * G; M[b.head + 2] = .215 * LONG * G;
    const tear = G > .85 ? max(0, sin(t * 1.9 + this.seed)) ** 6 * .05 : 0, a = this.dipA * G, chew = this.chew * (.5 + .5 * sin(t * 8.2)), nod = this.nod * (1.7 + run * .8), y = this.lookY * (1 - .7 * G), rub = this.rub;
    R[b.chest] = .30 * G + (run ? this.rock * -.35 : 0); R[b.chest + 2] = this.turn * .07 + y * .06; R[b.body + 2] = -this.turn * .05;
    R[b.neck1] = a + up * (nod * .8 + this.lookP * .25 + run * .42 * (1 - this.crouch * .6) + trot * .05 - .04 + crane - wet * .06 - this.crouch * .16); R[b.neck1 + 2] = y * .36 + this.turn * .10; R[b.neck2] = up * (this.lookP * .30 + run * .10 - trot * .04); R[b.neck2 + 2] = y * .32; R[b.neck1 + 1] = -y * .10 * up;
    R[b.head] = (HANG - .30) * G - a + tear + up * (this.lookP * .5 - nod * .6 - run * .34 - crane * .7 - wet * .16) + rub * sin(t * 2.4) * .07; R[b.head + 2] = y * .40 + rub * sin(t * 1.7) * .08; R[b.head + 1] = this.tilt + rub * .08 * sin(t * 1.7 + .7); R[b.jaw] = chew * .13 + this.open * .30; this.open = max(0, this.open - dt * 1.1);
    const flick = sin(this.ear * 34) * min(1, this.ear * 5) * .5, back = this.earBack = damp(this.earBack, max(run * .8, this.shut * .35), 5, dt); R[b.earL] = -back * .55; R[b.earR] = -back * .55; R[b.earL + 2] = back * .35 + (this.earSide > 0 ? flick : 0) + y * .15; R[b.earR + 2] = -back * .35 + (this.earSide < 0 ? -flick : 0) + y * .15; R[b.earL + 1] = .06; R[b.earR + 1] = -.06;
    S[b.eye + 2] = this.eye; S[b.glint] = S[b.glint + 1] = S[b.glint + 2] = this.eye > .45 ? 1 : 0; S[b.body] = 1 + breath; S[b.body + 2] = 1 + breath * .5;
    // 鬃毛搭在右边，跑起来往后飘；尾巴垂着轻摆，隔一阵甩一下赶虫，奔跑时扬起来
    const w = this.wind, flap = sin(t * (6 + this.v * .7)) * (.05 + .10 * run + .04 * trot), lift = .06 * w + .10 * trot + .34 * run; R[b.mane1 + 1] = lift + flap; R[b.mane2 + 1] = lift + sin(t * (6 + this.v * .7) - .8) * (.05 + .10 * run); R[b.mane1] = run * .22 - a * .42; R[b.mane2] = run * .30 - a * .42;
    const sw = sin(this.swat * 9) * min(1, this.swat * 2) * .36, slow = sin(t * 1.1 + this.seed) * .06 * (1 + w); R[b.tail1] = .06 + .12 * trot + .62 * run + abs(sw) * .25; R[b.tail1 + 1] = sw * .6 + slow - this.turn * .06; R[b.tail2] = .04 + .10 * run + sin(t * 5.2) * .05 * run; R[b.tail2 + 1] = sw * .9 + slow * 1.4; R[b.tail3] = -.10 * run + sin(t * 5.2 - .9) * .10 * run; R[b.tail3 + 1] = sin(this.swat * 9 - .9) * min(1, this.swat * 2) * .7 + slow * 1.8;
    this.write((.012 * G + .055 * run * (leap >= 0 ? 0 : 1) + .012 * trot + .10 * this.crouch + .085 * this.squat) * k, .07 * this.squat - .10 * this.crouch); // 跑起来身子压低一点，腿才伸得开；起跳前蹲一下，落地再沉一下
  }
}

export async function createHorses(ctx) {
  const { scene, terrain, hero, body, fx, site, colliders, wind, camera } = ctx, F = site.horses; if (!F) return null;
  const pack = await loadPack('horse'), group = new THREE.Group(); group.name = '马'; scene.add(group); const world = makeWorld(ctx, site), hearts = makeHearts(group), hit = { x: 0, y: 0 }, P = V(), Q = V(), n3 = V(), rnd = seeded(1207);
  // 从身子正底下往外，每三十厘米量一次，每次最多上三十几厘米：拱桥、台阶跟得上，栅栏顶、墙头踩不上去
  const tread = q => (x, y) => { if (!colliders.floor) return terrain.height(x, y); if (q.base === undefined) return colliders.floor(x, y, terrain.height(x, y), .1); let z = q.base; const dx = x - q.x, dy = y - q.y, n = clamp(Math.ceil(hypot(dx, dy) / .3), 1, 6); for (let i = 1; i <= n; i++) z = colliders.floor(q.x + dx * i / n, q.y + dy * i / n, z, .34); return z; };
  const waterAt = (x, y) => { const w = terrain.water(x, y); return w > terrain.NONE + 1 ? w + swell(x, y) : -1e4; };

  // —— 四匹马各自一份骨架贴图（花色不同，几何也不同） ——
  const all = HERD.filter(h => pack.objects[h.kind + '_L0']).map((h, i) => {
    const kin = new Kin(pack, 'RIG_HORSE', 1, { lods: [{ name: h.kind + '_L0', far: 15 }, { name: h.kind + '_L1', far: 1e9 }], group, woolBack: .02, line: 1.2 }); for (const s of 'LR') kin.addLeg('fa' + s, 'fb' + s, 'fc' + s, -1); for (const s of 'LR') kin.addLeg('ha' + s, 'hb' + s, 'hc' + s, 1); kin.petting(PATS); for (const l of kin.legs) l.low = l.hip * .5; // 蹄子抬得高时腿也不往里撇
    const x = F.x + h.at[0], y = F.y + h.at[1], q = new Horse(kin, { x, y, yaw: h.at[2], scale: h.scale, ground: (u, v) => terrain.height(u, v), rnd: seeded(400 + i) }); q.ground = tread(q); q.waterAt = waterAt; q.drop = (u, v, z) => colliders.floor ? colliders.floor(u, v, z, .1) : terrain.height(u, v); q.moveTo(x, y); q.name = h.name; q.kindName = h.kind; q.rad = .60; q.seed = i * 1.7; q.home = [x, y]; q.neck = [1, -1].map(s => kin.probe([0, -.62, 1.36], [s, 0, -.1]));
    q.onStroke = w => { if (hypot(q.x - hero.pos.x, q.y - hero.pos.y) < 50) { fx.emit('stroke', { pos: V(q.x + sin(q.yaw) * .3, q.y - cos(q.yaw) * .3, w), yaw: q.yaw - PI / 2, kind: 'pull', v: q.v }); if (q === own) fx.emit('sound', { id: 'wade', pos: hero.pos, gain: .4 }); } };
    // 蹄声、蹄印、踩水
    q.onStep = (j, hard) => {
      const fx0 = q.foot[j * 4], fy0 = q.foot[j * 4 + 1], fz = q.foot[j * 4 + 2], d = hypot(fx0 - hero.pos.x, fy0 - hero.pos.y); if (d > 60) return; const w = terrain.water(fx0, fy0), deep = w > terrain.NONE + 1 ? w - fz : 0, own_ = q === own, gain = (own_ ? .75 : .5) * (.5 + .5 * min(1, q.v / 5)) * (hard ? 1.2 : 1);
      if (deep > .06) { if (own_ && (q.wetAt = q.wetAt || 0) < q.clock - .16) { q.wetAt = q.clock; fx.emit('splash', { pos: P.set(fx0, fy0, fz), v: .4 + q.v * .22 }); } return; }
      const on = ctx.tracks?.surface(fx0, fy0, fz, fz > terrain.height(fx0, fy0) + .05) || 'grass', hardG = on === 'stone' || on === 'asphalt' || on === 'deck'; ctx.tracks?.step(fx0, fy0, q.yaw - PI / 2, 'horse', j & 1 ? -1 : 1, .75 + .25 * min(1, q.v / 6)); fx.emit('sound', { id: hardG ? 'clop' : 'thud', pos: V(fx0, fy0, fz), gain: gain * (q.v < 2.4 ? .6 : 1) }); if (own_ && q.v > 5 && (on === 'snow' || on === 'sand' || on === 'dirt')) fx.emit('puff', { pos: P.set(fx0, fy0, fz), run: true, yaw: q.yaw - PI / 2 });
    };
    q.graze = q.wantGraze = i % 2 ? 1 : 0; q.show(0); return q;
  });

  // —— 缰绳：每匹马两根，一头在嚼环，一头在人手里；没人骑就搭在脖子上 ——
  const RN = 12, RS = 5, reinMat = paintMaterial({ name: '缰绳', ...pack.doc.materials.MAT_AN_Hide, box: false, sway: false }), reins = all.map(q => {
    const g = new THREE.BufferGeometry(), n = 2 * RN * RS, pos = new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage), nor = new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage), col = new Uint8Array(n * 4), aux = new Uint8Array(n * 4), uv = new Float32Array(n * 2), ix = [];
    for (let i = 0; i < n; i++) { col.set([104, 80, 62, 255], i * 4); uv[i * 2] = (i / RS | 0) * .1; uv[i * 2 + 1] = i % RS * .02; } for (let s = 0; s < 2; s++) for (let i = 0; i < RN - 1; i++) for (let j = 0; j < RS; j++) { const o = s * RN * RS, a = o + i * RS + j, b = o + i * RS + (j + 1) % RS; ix.push(a, b, b + RS, a, b + RS, a + RS); }
    g.setAttribute('position', pos); g.setAttribute('normal', nor); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(col, 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(aux, 4, true)); g.setIndex(ix); const m = new THREE.Mesh(g, reinMat); m.name = '缰绳/' + q.name; m.frustumCulled = false; m.castShadow = true; group.add(m); return { m, pos, nor };
  });
  const A = V(), B = V(), C = V(), T = V(), N = V(), U = V(), W = V(), pull = [V(), V()], lay = (q, k) => {
    const { pos, nor } = reins[k], kin = q.kin, id = kin.id; for (let s = 0; s < 2; s++) {
      const e = s ? -1 : 1; kin.spot(0, id.head, [AT.bit[0] * e, AT.bit[1], AT.bit[2]], A); if (q === own && own.up1 > .75) C.copy(pull[s]); else kin.spot(0, id.chest, [AT.rest[0] * e, AT.rest[1], AT.rest[2]], C); kin.feel(0, q.neck[s], B, N); B.addScaledVector(N, .022); // 中间那一点贴着脖子外侧，绳子才不会穿过脖子
      const slack = q === own ? .02 : .05; for (let i = 0; i < RN; i++) { const t = i / (RN - 1), a = 1 - t, m = .46, w0 = a * (1 - t / m), w1 = t * a / (m * (1 - m)), w2 = t * (t - m) / (1 - m); U.set(0, 0, 0).addScaledVector(A, w0).addScaledVector(B, w1).addScaledVector(C, w2); U.z -= slack * sin(PI * t); T.set(0, 0, 0).addScaledVector(A, -1 / m - 1 + 2 * t / m).addScaledVector(B, (1 - 2 * t) / (m * (1 - m))).addScaledVector(C, (2 * t - m) / (1 - m)).normalize(); W.set(-T.y, T.x, 0).normalize(); N.crossVectors(T, W);
        for (let j = 0; j < RS; j++) { const an = j / RS * TAU, c = cos(an), z = sin(an), o = (s * RN + i) * RS + j; pos.setXYZ(o, U.x + (W.x * c + N.x * z) * .0085, U.y + (W.y * c + N.y * z) * .0085, U.z + (W.z * c + N.z * z) * .0085); nor.setXYZ(o, W.x * c + N.x * z, W.y * c + N.y * z, W.z * c + N.z * z); } }
    } pos.needsUpdate = nor.needsUpdate = true;
  };

  // —— 马场里的水槽、拴马桩 ——
  const still = new THREE.Group(); still.name = '马场'; group.add(still); for (const [name, x, y, yaw] of F.items || []) { const o = pack.objects[name]; if (!o) continue; const z = terrain.height(x, y), g = build(o); g.position.set(x, y, z); g.rotation.z = yaw; still.add(g); for (const c of pack.cols) if (c.name.startsWith('COL_' + name)) { const cs = cos(yaw), sn = sin(yaw); colliders.addBox?.({ c: [x + c.c[0] * cs - c.c[1] * sn, y + c.c[0] * sn + c.c[1] * cs, z + c.c[2]], h: c.h, yaw }); } }

  // ———————————————————————————————— 平时在做什么 ————————————————————————————————
  const say = (q, id, gain = .7) => { q.open = id === 'neigh' ? 1 : .5; fx.emit('sound', { id, pos: V(q.x, q.y, q.z + 1.5), gain }); }, inside = (x, y, k = 1) => ((x - F.x) / F.rx) ** 2 + ((y - F.y) / F.ry) ** 2 < k;
  const spot = (q, cx, cy, a, b) => { for (let k = 0; k < 16; k++) { const w = rnd() * TAU, d = lerp(a, b, sqrt(rnd())), x = cx + cos(w) * d, y = cy + sin(w) * d; if (world.free(x, y, 1) && !all.some(o => o !== q && hypot(o.x - x, o.y - y) < 2.4)) { q.tx = x; q.ty = y; return true; } } return false; };
  let own = null, mine = null, cand = null, hint = 0;
  const think = (q, dt) => {
    const H = hero.pos, d = hypot(H.x - q.x, H.y - q.y), low = H.z - q.z < 2.2, hv = hero.speed || 0; q.tm -= dt; q.wantGraze = 0; q.chew = 0; q.wantTilt = 0; q.shut = damp(q.shut, 0, 4, dt); q.rub = damp(q.rub, 0, 4, dt); q.wind = (wind.power.value || 1) * (.6 + .4 * sin(wind.time.value * .9 + q.seed));
    if (q.st !== 'call' && q.st !== 'shore' && waterAt(q.x, q.y) - q.ground(q.x, q.y) > .55) { q.st = 'shore'; q.tm = 40; let best = null; for (let R0 = 3; R0 < 90 && !best; R0 += 3) for (let k = 0; k < 16; k++) { const a = k * TAU / 16 + R0, x = q.x + cos(a) * R0, y = q.y + sin(a) * R0; if (world.free(x, y, .4)) { best = [x, y]; break; } } [q.tx, q.ty] = best || q.home; } // 被留在水里：自己游上岸
    switch (q.st) {
      case 'shore': q.lookOff(); if (q.go(dt, q.tx, q.ty, 2.6, 1.4, .8) || q.tm < 0) { q.st = 'wait'; q.tm = 14; } break;
      case 'graze': q.notice = max(0, (q.notice || 0) - dt); if (d < 5 && low && !q.noticed) { q.noticed = 1; q.notice = 2 + rnd() * 2; } if (d > 9) q.noticed = 0; q.wantGraze = q.notice > 0 ? 0 : 1; q.chew = 1; if (q.notice > 0) q.lookAt(H.x, H.y, H.z + 1.1); else q.lookOff(); q.move(dt, 0, q.yaw); if (q.tm < 0) { const u = rnd(), near = inside(q.x, q.y, 1.3) ? [F.x, F.y, 0, min(F.rx, F.ry) * .85] : [q.x, q.y, 2, 7]; if (u < .3) { q.st = 'look'; q.tm = 2.5 + rnd() * 4; q.gaze = rnd() * TAU; if (rnd() < .22) say(q, 'snort', .5); } else if (spot(q, ...near)) { q.st = 'walk'; q.tm = 16; } else q.tm = 4; } break;
      case 'look': if (d < 9 && low) q.lookAt(H.x, H.y, H.z + 1.1); else { q.wantY = clamp(wrap(q.gaze - q.yaw), -1.1, 1.1); q.wantP = 0; } q.move(dt, 0, q.yaw); if (q.tm < 0) { q.st = 'graze'; q.tm = 7 + rnd() * 14; } break;
      case 'walk': q.lookOff(); if (q.go(dt, q.tx, q.ty, 1.05, 1.1, .5) || q.tm < 0) { q.st = 'graze'; q.tm = 8 + rnd() * 16; } break;
      case 'pet': q.lookAt(H.x, H.y, H.z + 1.1); q.wantY *= .45; q.wantP = .62; /* 低下头凑过来，她才摸得到脸 */ q.move(dt, 0, q.yaw); if (q.tm < 3.3 && q.tm > .6) { q.shut = damp(q.shut, 1, 6, dt); q.rub = damp(q.rub, 1, 5, dt); q.wantTilt = q.wantY > 0 ? -.10 : .10; if (!q.loved) { q.loved = 1; hearts.burst(q.x + sin(q.yaw) * .8, q.y - cos(q.yaw) * .8, q.z + 1.85 * q.scale, 3, .07); fx.emit('sound', { id: 'heart', pos: V(q.x, q.y, q.z + 1.6), gain: .8 }); say(q, 'snort', .5); } } if (q.tm < 0) { q.st = 'wait'; q.tm = 6; } break;
      case 'wait': if (d < 7) q.lookAt(H.x, H.y, H.z + 1.1); else q.lookOff(); q.move(dt, 0, q.yaw); if (q.tm < 0) { q.st = 'graze'; q.tm = 14 + rnd() * 12; } break; // 等人：站着不走远
      case 'call': { q.lookAt(H.x, H.y, H.z + 1.1); if (hero.state === 'fly' && H.z - q.z > 6) { q.st = 'wait'; q.tm = 12; break; } if (q.go(dt, H.x, H.y, clamp(d * .75, 1.2, 9), 2.6, 1.7) || q.tm < 0) { q.st = 'wait'; q.tm = 24; if (d < 4) say(q, 'snort', .7); } break; }
    }
    if (q.v > .1) { shove(q, 0); for (const o of all) if (o !== q) { const ax = q.x - o.x, ay = q.y - o.y, e = hypot(ax, ay); if (e < 1.5 && e > .01) { q.x += ax / e * (1.5 - e) * min(1, dt * 3); q.y += ay / e * (1.5 - e) * min(1, dt * 3); } } }
    q.show(dt);
  };
  // 身子不穿墙：前胸、后臀各一个圆推一次，头前面再探一个小的。返回被挡得多正（0–1）
  const shove = (q, lift) => { const c = sin(q.yaw), s = -cos(q.yaw); let into = 0; for (const [e, r, z, h, step] of [[.42, .32, .05, 1.5, .42], [-.46, .32, .05, 1.2, .42], [1.02, .16, 1.05, .7, .1]]) { P.set(q.x + c * e * q.scale, q.y + s * e * q.scale, q.z + lift + z); const x0 = P.x, y0 = P.y; if (colliders.push && colliders.push(P, r * q.scale, h, step, hit)) { q.x += P.x - x0; q.y += P.y - y0; into = max(into, -(c * hit.x + s * hit.y)); } } return into; };

  // ———————————————————————————————— 骑 ————————————————————————————————
  const hands = [0, 1].map(() => ({ p: V(), n: V(), f: V(), curl: 1.05 })), feet = [0, 1].map(() => ({ p: V(), k: 0 })), R = { phase: 0, walk: 0, trot: 0, run: 0, pitch: 0, up: 1, side: 1 }, from = V(), G = { up: 0, off: 0, swam: 0 };
  // 把人放到鞍上；上马、下马途中从马旁边的站位划过去
  const place = (q, dt) => {
    const kin = q.kin, id = kin.id, u = G.up, sd = R.side, c = cos(q.yaw), s = sin(q.yaw); kin.spot(0, id.body, AT.seat, A); q.up1 = u; const side = (a, b) => [q.x + c * a * q.scale - s * b * q.scale, q.y + s * a * q.scale + c * b * q.scale]; // a 往马的左手边，b 往马尾
    const pos = hero.pos, head = q.yaw - PI / 2; if (u >= 1) { pos.set(A.x, A.y, A.z - SEAT); hero.yaw = wrap(head); } else {
      const [sx, sy] = side(sd * .58, -.02), g = colliders.floor(sx, sy, q.z + .6, .5), near = sm(0, .26, u), rise = sm(.24, .66, u), over = sm(.52, .94, u), bump = .10 * sin(PI * clamp((u - .3) / .6, 0, 1)); B.set(lerp(from.x, sx, near), lerp(from.y, sy, near), lerp(from.z, g, near)); pos.set(lerp(B.x, A.x, over), lerp(B.y, A.y, over), lerp(B.z, A.z - SEAT, rise) + bump);
      const facing = head + sd * -PI / 2 * (1 - sm(.35, .9, u)); hero.yaw = wrap(hero.yaw + wrap(facing - hero.yaw) * (1 - exp(-14 * dt)));
    }
    // 两手：上马时按着鞍头和鞍尾，坐稳了收到缰绳上
    const k = sm(.72, .98, u), fwd = [sin(q.yaw), -cos(q.yaw)]; for (let i = 0; i < 2; i++) { const e = i ? -1 : 1, h = hands[i], rein = AT.grip; kin.spot(0, id.body, [rein[0] * e, rein[1] - .06 * R.run - .09 * (R.leap || 0), rein[2] + .015 * R.run], T); const front = (i === 0) === (sd > 0); kin.spot(0, id.body, front ? [AT.horn[0] * sd, AT.horn[1], AT.horn[2]] : [AT.cantle[0] * sd, AT.cantle[1], AT.cantle[2]], W); h.p.copy(W).lerp(T, k); h.n.set(c * e * k, s * e * k, 1 - k * .75).normalize(); h.f.set(fwd[0], fwd[1], -.25 * k); if (k < .5) h.f.set(-c * sd, -s * sd, -.1); h.f.normalize(); h.curl = lerp(.6, 1.15, k); pull[i].copy(h.p).addScaledVector(h.n, -.02); kin.spot(0, id.body, [AT.stirrup[0] * e, AT.stirrup[1], AT.stirrup[2]], feet[i].p); feet[i].k = e === sd ? sm(.30, .48, u) : sm(.84, 1, u); }
    hero.speed = u < 1 ? 0 : q.v; hero.vel.set(sin(q.yaw) * q.v, -cos(q.yaw) * q.v, 0); hero.vz = 0; hero.turn = u < 1 ? 0 : q.turn; hero.pitch = -q.pitch; hero.bank = 0; hero.wade = 0; hero.clearance = 0; hero.flap = 0; hero.deck = false; hero.action = null;
    R.phase = q.phase; R.walk = q.gait === 0 ? q.act : 0; R.trot = damp(R.trot, q.gait === 1 ? q.act : 0, 6, dt); R.run = damp(R.run, q.gait === 2 ? q.act : 0, 5, dt); R.pitch = q.pitch + q.rock * .5; R.leap = q.leap ? sin(PI * clamp(q.leap.a * .92 + .08, 0, 1)) : damp(R.leap || 0, q.crouch * .5, 12, dt); R.up = u;
  };
  const mount = { state: 'ride', start() {}, press: () => false,
    update(dt, { f, r, fast, jump, view, on }) {
      const q = own; if (!q) return; q.wind = wind.power.value || 1; q.wantGraze = 0; q.shut = damp(q.shut, 0, 5, dt); q.rub = damp(q.rub, 0, 5, dt); q.lookOff();
      if (G.off) { // 下马：先停稳，再按上马的路倒着走一遍
        if (G.up >= 1) { q.accel = 7; q.move(dt, 0, q.yaw, 1); if (q.v < .25) { G.up = .999; const c = cos(q.yaw), s = sin(q.yaw), free = e => { P.set(q.x + c * e * .7, q.y + s * e * .7, q.z + .1); const wet = terrain.water(P.x, P.y); return !(colliders.push?.(P, .28, 1.3, .4, hit)) && !(wet > terrain.NONE + 1 && wet - terrain.height(P.x, P.y) > .7); }; R.side = free(1) || !free(-1) ? 1 : -1; const g = colliders.floor(q.x + c * R.side * .62, q.y + s * R.side * .62, q.z + .6, .5); from.set(q.x + c * R.side * .62, q.y + s * R.side * .62, g); } }
        else { q.move(dt, 0, q.yaw, 1); G.up = max(.10, G.up - dt / .95); if (G.up <= .11) { q.show(dt); place(q, dt); leaveNow(); return; } }
        q.show(dt); place(q, dt); return;
      }
      if (G.up < 1) { q.move(dt, 0, q.yaw, 1); G.up = min(1, G.up + dt / RIDEUP); { const v = ctx.view?.view; if (v) v.yaw = wrap(v.yaw + wrap(q.yaw - PI / 2 - v.yaw) * (1 - exp(-3.2 * dt))); } /* 镜头转到马头朝的方向，坐稳了一按 W 就是往前 */ if (G.up >= 1) fx.emit('sound', { id: 'cloth', pos: hero.pos, gain: .4 }); q.show(dt); place(q, dt); return; }
      // 朝镜头方向跑，和走路一个手感；马身子长，转弯比人慢，越快弯越大
      const m = min(1, hypot(f, r)); let want = 0, face = q.yaw; if (m) { face = view.yaw + atan2(-r, f) + PI / 2; const off = abs(wrap(face - q.yaw)); want = (on('KeyC', 'ControlLeft') ? GO.walk : fast ? GO.run : GO.trot) * (off > 1.9 ? .30 : max(.42, cos(off * .7))); }
      // 陡坎上不去；蹚水走得慢，水深过胸就游起来
      const c = sin(q.yaw), s = -cos(q.yaw), ahead = .9 + q.v * .20, ax = q.x + c * ahead, ay = q.y + s * ahead, g1 = q.ground(ax, ay), deep = waterAt(q.x, q.y) - q.ground(q.x, q.y), climb = (g1 - q.z) / ahead; if (deep > .25 && !q.afloat) want *= .62; if (deep < .3 && !q.leap) { if (climb > .85) want = 0; else if (climb > .45) want *= 1 - (climb - .45) * 1.4; }
      if (q.afloat && !G.swam) { G.swam = 1; ctx.say(`${q.name}会游泳，抓稳缰绳就行。`, 3); fx.emit('splash', { pos: P.set(q.x, q.y, q.z), v: 5 }); }
      q.accel = fast ? 5.2 : 3.6; if (jump) { if (q.v > 1.6) { if (q.jump()) say(q, 'snort', .4); } else if (q.clock > (q.rearAt || 0)) { q.rearAt = q.clock + 2.5; say(q, 'neigh', .8); } }
      q.move(dt, want, face, lerp(2.3, 1.35, min(1, q.v / 9))); const into = shove(q, q.lift); if (into > .25) q.v *= exp(-into * into * 9 * dt);
      P.set(q.x, q.y, 0); body.bound(P); q.x = P.x; q.y = P.y; q.show(dt); place(q, dt);
    } };
  const enter = q => { own = mine = q; q.st = 'ridden'; Object.assign(G, { up: 0, off: 0 }); const c = cos(q.yaw), s = sin(q.yaw), lat = (hero.pos.x - q.x) * c + (hero.pos.y - q.y) * s; R.side = lat >= 0 ? 1 : -1; Object.assign(R, { trot: 0, run: 0, walk: 0 }); from.copy(hero.pos); hero.ride = R; hero.hands = hands; hero.feet = feet; hero.brolly = false; body.ride(mount); place(q, .016); fx.emit('sound', { id: 'cloth', pos: hero.pos, gain: .5 }); if (!hint) { hint = 1; ctx.say('W A S D 往哪看往哪跑，Shift 奔跑，C 慢走，空格跳，F 从马背上起飞，E 下马。', 8); } };
  const drop = () => { const q = own; if (!q) return; own = null; q.up1 = 0; q.st = 'wait'; q.tm = 26; q.accel = 3.2; hero.ride = hero.hands = hero.feet = null; }; // 人不在马上了（下马、起飞、去了别处）
  const leaveNow = () => { const p = hero.pos.clone(); body.leaveMount('ground'); hero.pos.set(p.x, p.y, max(colliders.floor(p.x, p.y, p.z + .5, .5), waterAt(p.x, p.y) - 1.02)); };
  const leave = () => { if (own && G.up >= 1) G.off = 1; }; fx.on('state', e => { if (e.from === 'ride') drop(); });

  // —— 吹口哨：骑过的那匹从附近跑过来；没骑过就叫最近的一匹 ——
  fx.on('call', d => { if (own) return; const p = d?.pos || hero.pos, far = q => hypot(q.x - p.x, q.y - p.y), q = mine || all.slice().sort((a, b) => far(a) - far(b))[0]; if (!q || (!mine && far(q) > 60) || (hero.state !== 'ground' && hero.state !== 'air')) return;
    if (far(q) > 90) { camera.getWorldDirection(n3); const a0 = atan2(-n3.y, -n3.x); for (let k = 0; k < 24; k++) { const a = a0 + (rnd() - .5) * 1.4, r = 26 + rnd() * 22, x = p.x + cos(a) * r, y = p.y + sin(a) * r; if (world.free(x, y, .6) && abs(terrain.height(x, y) - p.z) < 14) { q.moveTo(x, y, yawTo(p.x - x, p.y - y)); break; } } if (far(q) > 90) return; } // 离得太远：从身后不远处跑出来
    q.st = 'call'; q.tm = 24; setTimeout(() => say(q, 'neigh', .9), 500); });
  fx.on('land', d => { if (d?.v > 8 && !own) for (const q of all) if (hypot(q.x - d.pos.x, q.y - d.pos.y) < 6) { q.st = 'look'; q.tm = 3; q.gaze = q.yaw; say(q, 'snort', .6); } });

  // —— 互动：站在马头边是摸，站在鞍旁边是骑 ——
  const headAt = V(), sideAt = V(), calm = () => hero.state === 'ground' && cand && cand.st !== 'call' && cand.st !== 'ridden';
  ctx.interact?.add({ label: () => '骑上' + cand.name, pos: () => { if (!cand) return null; const q = cand, c = cos(q.yaw), s = sin(q.yaw), e = ((hero.pos.x - q.x) * c + (hero.pos.y - q.y) * s >= 0 ? 1 : -1) * .30; return sideAt.set(q.x + c * e, q.y + s * e, q.z + 1.1); }, radius: 1.75, when: calm, action: () => enter(cand) });
  ctx.interact?.add({ label: () => '摸摸' + cand.name, pos: () => cand && headAt.set(cand.x + sin(cand.yaw) * .88 * cand.scale, cand.y - cos(cand.yaw) * .88 * cand.scale, cand.z + (cand.graze > .5 ? .9 : 1.35)), radius: 1.6, when: calm, action: h => { const q = cand; q.st = 'pet'; q.tm = 4.6; q.loved = 0; q.noticed = 1; h?.act?.('touch', 4.2, headAt.clone(), q.kin.stroke(0, hero.pos, { sink: .006, pace: .5 })); } });

  // ———————————————————————————————— 每帧 ————————————————————————————————
  let mirrored = false; // 有人骑着的时候马也进倒影，不然水里只映出一个悬空的人
  const view = new THREE.Frustum(), M = new THREE.Matrix4(), eye = camera.position; group.traverse(o => { if (o.isMesh && ctx.NO_MIRROR !== undefined) o.layers.set(ctx.NO_MIRROR); });
  const api = { group, all, reins, AT, enter, leave, get own() { return own; }, get mine() { return mine; }, get cand() { return cand; }, find: name => all.find(q => q.name === name || q.kindName === name), G, R,
    // 人不从马身上穿过去
    push(pos, rad = .27) { let was = false; for (const q of all) { if (q === own) continue; const dx = pos.x - q.x, dy = pos.y - q.y; if (abs(dx) > 2 || abs(dy) > 2 || pos.z > q.z + 1.7) continue; const c = sin(q.yaw), s = -cos(q.yaw), a = clamp(dx * c + dy * s, -.52 * q.scale, .50 * q.scale), ex = dx - c * a, ey = dy - s * a, d = hypot(ex, ey) || .01, W0 = .25 * q.scale + rad; if (d < W0) { pos.x += ex / d * (W0 - d); pos.y += ey / d * (W0 - d); was = true; } } return was; },
    update(dt, t) {
      dt = min(dt, .1); view.setFromProjectionMatrix(M.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth); let low = 3.2; cand = null; if (mirrored !== !!own) { mirrored = !!own; group.traverse(o => { if (o.isMesh) mirrored ? o.layers.enable(0) : o.layers.disable(0); }); }
      all.forEach((q, k) => {
        const kin = q.kin, d = hypot(q.x - hero.pos.x, q.y - hero.pos.y), e = hypot(q.x - eye.x, q.y - eye.y, q.z - eye.z); kin.tick = (kin.tick | 0) + 1; if (q !== own && d < low && abs(hero.pos.z - q.z) < 1.5) { low = d; cand = q; }
        if (q !== own) { const every = e < 30 ? 1 : e < 80 ? 2 : 5; q.acc = (q.acc || 0) + dt; if (kin.tick % every === 0) { think(q, min(q.acc, .12)); q.acc = 0; } if (d > 240 && !inside(q.x, q.y, 1.6) && !(kin.tick % 60)) { q.moveTo(...q.home); q.st = 'graze'; q.tm = 10; } } // 人走远了，马自己回马场
        const on = e < 420; kin.shown[0] = on ? 1 : 0; kin.sort(eye, view); reins[k].m.visible = e < 26; if (e < 26) lay(q, k);
      });
      hearts.update(dt);
    } };
  api.update(0, 0); return api;
}

// 测试台：?mod=horses&who=CHESTNUT&pose=stand|graze|walk|trot|run|look
export async function bench(ctx) {
  const q = ctx.params, api = await createHorses({ ...ctx, NO_MIRROR: undefined, site: { buildings: [], cherries: [], horses: { x: 0, y: 0, rx: 9, ry: 8, items: [['TROUGH', 5, 4, 0], ['HITCH', -5, 4, 0]] } }, body: { ride() {}, bound() {}, leaveMount() {} }, say() {} }), h = api.find(q.get('who') || 'CHESTNUT'), pose = q.get('pose') || 'stand', v = { walk: 1.6, trot: 4.2, run: 9.5 }[pose] || 0; window.__horse = { api, h };
  for (const o of api.all) if (o !== h) o.kin.shown[0] = 0; h.moveTo(0, 0, +(q.get('yaw') || 0)); h.graze = h.wantGraze = pose === 'graze' ? 1 : 0; let k = api.all.indexOf(h);
  return { update(dt, t) { h.wantGraze = pose === 'graze' ? 1 : 0; h.chew = h.wantGraze; h.wantY = pose === 'look' ? .9 : 0; h.move(dt, v, h.yaw); const dx = h.x, dy = h.y; ctx.orbit.target.x += dx - (h.px || 0); ctx.orbit.target.y += dy - (h.py || 0); ctx.camera.position.x += dx - (h.px || 0); ctx.camera.position.y += dy - (h.py || 0); h.px = dx; h.py = dy; h.show(dt); h.kin.sort(ctx.camera.position); api.reins.forEach((r, i) => { r.m.visible = i === k; }); } };
}
