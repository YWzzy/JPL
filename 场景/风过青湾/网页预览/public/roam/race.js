import * as THREE from 'three';
import { bindLight, lightGLSL, light } from './light.js';

// 开车的手感和玩法：轮胎抓地与打滑、漂移、氮气加速、撞击的冲量、车身凹陷。drive.js 管上下车、碰撞检测和画，这里管“车怎么动”和“撞了会怎样”。
// 每种车的脾气在 TUNE：grip 抓地，tail 车尾比车头滑多少（越小越爱甩），auto 反打方向帮多少，loose 踩油门时后轮让出多少侧向力，drift 能不能漂、有没有氮气，mass 多重。没写的按普通车。
const TUNE = {
  Hachi: { drift: 1, grip: 1.02, tail: .86, auto: .62, loose: 1.00, mass: .94 }, Nana: { drift: 1, grip: 1.16, tail: .88, auto: .58, loose: .96, mass: 1.25 }, Soyoku: { drift: 1, grip: 1.20, tail: .95, auto: .52, loose: .70, mass: 1.25, awd: 1 }, Coupe: { drift: 1, grip: 1.06, tail: .90, auto: .58, loose: .88, mass: 1.1 },
  KeiTruck: { grip: .88, mass: .72 }, KeiWagon: { grip: .90, mass: .85 }, KeiJeep: { grip: .90, mass: 1.0 }, Hatch: { grip: 1.0, mass: 1.35 }, Taxi: { grip: .96, mass: 1.45 }, Van: { grip: .88, mass: 1.7 }, BoxTruck: { grip: .84, mass: 2.9 }, RouteBus: { grip: .82, mass: 8.5 }, RetroBus: { grip: .80, mass: 5.2 }, Cub: { grip: 1.1, mass: .22 }, Bike: { grip: 1.1, mass: .10 },
};
const G = 9.8, PLAIN = { grip: .95, tail: 1.06, auto: .25, loose: .30, mass: 1.2 }, clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export const tune = k => TUNE[k]?.full || (TUNE[k] ||= {}, TUNE[k].full = { ...PLAIN, ...TUNE[k] });
export const canDrift = k => !!tune(k).drift;

// 往前走一步。c：车（v 前进速度，side 往右滑的速度，spinV 转得多快，steer 前轮角度），s：车的尺寸，put：{ f 油门刹车（−1 到 1）, r 方向, hand 手刹, boost 氮气 }，env：{ hold 地面抓地几成, top 极速, acc 推力, slope 坡 }
export function roll(c, s, dt, put, env) {
  const T = tune(c.k), L = s.base, a = L / 2, b = L / 2, mu = T.grip * env.hold, H = G / 2, push = c.nitroOn ? 1.75 : 1, top = env.top * (c.nitroOn ? 1.24 : c.surge > 0 ? 1.12 : 1), n = Math.max(1, Math.ceil(dt / .008)), h = dt / n; let u = c.v, w = -(c.side || 0), q = c.spinV || 0;
  // 方向盘：车越快能打的角越小；车尾甩出去时，前轮自己往车滑的方向偏一点（反打），好救回来
  const lock = s.lock * (1 - .66 * clamp(Math.abs(u) / 30, 0, 1)), beta = Math.abs(u) > 2 ? Math.atan2(w, Math.abs(u)) : 0, want = clamp(-put.r * lock + (Math.abs(beta) > .06 ? beta * T.auto : 0), -s.lock * 1.1, s.lock * 1.1); c.steer = damp(c.steer, want, T.drift ? 10 : 7, dt);
  for (let i = 0; i < n; i++) {
    let drive = 0; if (put.f > 0) drive = put.f * (u < -.3 ? 9 * env.hold : env.acc * push * (c.surge > 0 ? 1.35 : 1) * Math.max(0, 1 - (Math.max(u, 0) / top) ** 2.2)); else if (put.f < 0) drive = put.f * (u > .4 ? Math.min(9.8, 11 * env.hold) : env.acc * .7 * Math.max(0, 1 - Math.abs(u) / 6)); // put.f 不到 1：手柄的扳机只踩了一部分
    const speed = Math.abs(u), slow = smooth(speed, 1.6, 4.2), den = Math.max(speed, 1.5), sg = u < 0 ? -1 : 1; let ax = drive - G * Math.sin(env.slope) * .85 - Math.sign(u) * Math.min(speed * 6, (put.f ? .15 : .75) + env.drag) - u * .010 - u * speed * .0009; if (put.hand) ax -= sg * Math.min(speed * 6, 4.6 * env.hold);
    // 前后轮各自的侧偏角 → 侧向力；到顶以后略微往下掉，才滑得起来
    const af = Math.atan2(w + a * q, den) - c.steer * sg, ar = Math.atan2(w - b * q, den), tire = (x, k, m) => -m * Math.sin(1.42 * Math.atan(k * x)); let rear = mu * H * T.tail; const pull = Math.abs(drive) * (T.awd ? .55 : 1) * T.loose / Math.max(mu * H, .5); if (put.hand) rear *= .34; else if (put.f > 0 && speed > 3) rear *= Math.sqrt(1 - clamp(pull * pull, 0, .72)) * .5 + .5; if (put.f < 0 && u > 4) rear *= .88; /* 收油、点刹时重心往前，车尾变轻 */
    const Ff = tire(af, 9.5, mu * H * (put.f < 0 && u > 4 ? 1.10 : 1)), Fr = tire(ar, 10.5, rear), cs = Math.cos(c.steer), sn = Math.sin(c.steer); let dw = Ff * cs + Fr - u * q, dq = (a * Ff * cs - b * Fr) / (a * b * 1.12); ax += -Ff * sn * .55 + w * q; dq -= q * (T.drift ? put.r || put.hand ? 1.1 : 2.6 : 1.8);
    const be = Math.atan2(w, Math.max(speed, .1)), lim = T.drift ? .78 : .55; if (speed > 3 && Math.abs(be) > lim) dq += (be - Math.sign(be) * lim) * (T.drift ? 42 : 16) * sg; // 甩过头了往回扳，不打转
    // 漂起来以后：方向往弯里打，角度就大一些；松开就慢慢收正；反打收得快。踩着油门能顺着滑的方向保住速度
    if (T.drift && speed > 3.5 && Math.abs(be) > .09) { const way = Math.sign(be), into = put.r * way, goal = put.hand ? .85 : into > 0 ? (.16 + .52 * into) * (put.f > 0 ? 1 : .6) : 0; dq += way * (Math.abs(be) - goal) * (into < 0 ? 20 : into > 0 ? 10 : 17) * sg * smooth(Math.abs(be), .09, .2); if (put.f > 0) { const go = env.acc * push * .62 * Math.min(1, Math.abs(be) * 2.2) * Math.max(0, 1 - speed / top), V = Math.hypot(u, w); ax += go * u / V; dw += go * w / V; } }
    // 很慢的时候轮胎不打滑，按几何转弯
    const kin = u * Math.tan(c.steer) / L; q += dq * h * slow; q += (kin - q) * (1 - slow) * Math.min(1, h * 14); w += dw * h * slow; w -= w * (1 - slow) * Math.min(1, h * 12); u += ax * h; if (put.f <= 0 && !(put.f < 0 && u < .4) && Math.abs(u) < .14) u = 0; if (u > top) u = damp(u, top, 1.3, h);
  }
  c.v = u; c.side = -w; c.spinV = clamp(q, -3.4, 3.4); c.beta = Math.abs(u) > 2 ? Math.atan2(w, Math.abs(u)) : 0; return c.spinV;
}

// 两车相撞：按质量和撞的位置算冲量。A、B：{ x, y, vx, vy, w, m, i }（世界坐标），n：从 B 指向 A，p：撞的那一点。返回撞得多重（米/秒）
export function strike(A, B, nx, ny, px, py, bounce = .22, rub = .28) {
  const ax = px - A.x, ay = py - A.y, bx = px - B.x, by = py - B.y, vx = A.vx - A.w * ay - B.vx + B.w * by, vy = A.vy + A.w * ax - B.vy - B.w * bx, vn = vx * nx + vy * ny; if (vn >= 0) return 0;
  const can = ax * ny - ay * nx, cbn = bx * ny - by * nx, j = -(1 + bounce) * vn / (1 / A.m + 1 / B.m + can * can / A.i + cbn * cbn / B.i), tx = -ny, ty = nx, vt = vx * tx + vy * ty, cat = ax * ty - ay * tx, cbt = bx * ty - by * tx, jt = clamp(-vt / (1 / A.m + 1 / B.m + cat * cat / A.i + cbt * cbt / B.i), -rub * j, rub * j), X = nx * j + tx * jt, Y = ny * j + ty * jt;
  A.vx += X / A.m; A.vy += Y / A.m; A.w += (ax * Y - ay * X) / A.i; B.vx -= X / B.m; B.vy -= Y / B.m; B.w -= (bx * Y - by * X) / B.i; return -vn;
}

export function createRace(ctx) {
  const { scene, fx, terrain, camera, colliders } = ctx, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), rnd = Math.random;

  // —— 凹陷：撞到哪儿，那一片的铁皮就往里陷。第一次撞时才把这辆车的网格复制一份 ——
  const inv = new THREE.Matrix4(), P = V(), D = V(), Q = V();
  // root：这辆车单独的那组网格；at：撞击点，dir：往车里推的方向（世界坐标）；hard：多重，零到一
  const dent = (root, at, dir, hard) => { root.updateMatrixWorld(true); const deep = .05 + .30 * hard, R = .42 + .62 * hard, seed = rnd() * 40; root.traverse(o => { if (!o.isMesh || o.userData.tire) return; inv.copy(o.matrixWorld).invert(); P.copy(at).applyMatrix4(inv); D.copy(dir).transformDirection(inv); const g0 = o.geometry; if (!g0.boundingSphere) g0.computeBoundingSphere(); if (P.distanceTo(g0.boundingSphere.center) > g0.boundingSphere.radius + R * 1.4) return;
      if (!o.userData.bent) { const g = new THREE.BufferGeometry(); for (const k in g0.attributes) g.setAttribute(k, k === 'position' || k === 'normal' || k === 'aAux' || k === 'aCol' ? g0.attributes[k].clone() : g0.attributes[k]); g.setIndex(g0.index); g.boundingSphere = g0.boundingSphere.clone(); o.geometry = g; o.userData.bent = { rest: g0 }; }
      const g = o.geometry, p = g.attributes.position, nn = g.attributes.normal, r0 = o.userData.bent.rest.attributes.position, aux = g.attributes.aAux, col = g.attributes.aCol; let hit = 0; for (let i = 0; i < p.count; i++) { Q.fromBufferAttribute(p, i); const dx = Q.x - P.x, dy = Q.y - P.y, dz = (Q.z - P.z) * .8, l = Math.sqrt(dx * dx + dy * dy + dz * dz) / R; if (l > 1.35) continue; const fold = .72 + .50 * Math.sin(Q.x * 9.1 + seed) * Math.sin(Q.y * 7.3 + Q.z * 8.7 + seed * 1.7), k = Math.exp(-l * l * 2.2) * deep * fold; Q.addScaledVector(D, k); const ox = Q.x - r0.getX(i), oy = Q.y - r0.getY(i), oz = Q.z - r0.getZ(i), m = Math.sqrt(ox * ox + oy * oy + oz * oz); if (m > .42) { const f = .42 / m; Q.set(r0.getX(i) + ox * f, r0.getY(i) + oy * f, r0.getZ(i) + oz * f); } p.setXYZ(i, Q.x, Q.y, Q.z); hit++;
        const c = Math.sin(Q.x * 9.1 + seed) * .5, e = Math.cos(Q.y * 7.3 + Q.z * 8.7) * .5, z = Math.exp(-l * l * 2.2) * hard; nn.setXYZ(i, nn.getX(i) + c * z, nn.getY(i) + e * z, nn.getZ(i) + (c - e) * z * .6); if (aux && l < .8) aux.setX(i, Math.min(1, aux.getX(i) + .30 * (1 - l) * hard)); if (col && l < .62 && fold > .95) { const q = 1 - .38 * hard; col.setXYZ(i, col.getX(i) * q, col.getY(i) * q, col.getZ(i) * q); } }
      if (hit) { p.needsUpdate = nn.needsUpdate = true; if (aux) aux.needsUpdate = true; if (col) col.needsUpdate = true; } }); };
  const mend = root => root.traverse(o => { if (o.userData.bent) { o.geometry.dispose(); o.geometry = o.userData.bent.rest; o.userData.bent = null; } });

  // —— 烟、火星、尾焰：一批面向镜头的小片 ——
  const N = 420, A = new Float32Array(N * 4), C = new Float32Array(N * 4), list = Array.from({ length: N }, () => ({ t: 9, life: 1, v: V(), p: V(), kind: 0, r: .3 })); let head = 0; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const ia = new THREE.InstancedBufferAttribute(A, 4).setUsage(THREE.DynamicDrawUsage), ic = new THREE.InstancedBufferAttribute(C, 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', ia); g.setAttribute('iC', ic); // iA：位置、大小；iC：过了几成、哪一种、随机数
  const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '车的烟和火星', transparent: true, depthWrite: false, uniforms: bindLight({}), vertexShader: `${lightGLSL} attribute vec4 iA, iC; varying vec2 vQ; varying vec4 vC; varying vec3 vP; void main() { vQ = position.xy; vC = iC; vec3 to = normalize(cameraPosition - iA.xyz), s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); float a = iC.z * 6.28 + iC.x * (iC.z - .5) * 2.0; vec2 q = mat2(cos(a), sin(a), -sin(a), cos(a)) * position.xy; vP = iA.xyz + (s * q.x + u * q.y) * iA.w; gl_Position = iC.x < 1.0 ? projectionMatrix * viewMatrix * vec4(vP, 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec4 vC; varying vec3 vP; float nz(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.9, 78.2)), dot(i + vec2(1.0, 0.0), vec2(12.9, 78.2)), dot(i + vec2(0.0, 1.0), vec2(12.9, 78.2)), dot(i + 1.0, vec2(12.9, 78.2)))) * 43758.5); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
      void main() { float r = length(vQ), t = vC.x; if (vC.y < .5 || vC.y > 2.5) { float n = nz(vQ * 1.7 + vC.z * 37.0) * .65 + nz(vQ * 4.1 + vC.z * 71.0) * .35, e = smoothstep(1.0, .35, r + (n - .5) * .9), a = e * (1.0 - t) * smoothstep(0.0, .08, t) * (vC.y > 2.5 ? .55 : .62); if (a < .02) discard; vec3 c = vC.y > 2.5 ? mix(wbShade, wbMid, .3) * vec3(.10, .10, .11) : mix(wbMid * vec3(.86, .88, .92), wbLight * vec3(.98), smoothstep(-.4, .7, vQ.y + (n - .5))); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a); } /* 白烟、黑烟，手绘的团块边 */
        else { float a = smoothstep(1.0, .1, r) * (1.0 - t * t); vec3 c = vC.y > 1.5 ? mix(vec3(.55, .80, 1.0), vec3(1.0, .52, .16), smoothstep(.1, .7, r + t * .4)) : mix(vec3(1.0, .93, .70), vec3(1.0, .42, .10), t); if (a < .03) discard; gl_FragColor = vec4(c * 1.6, a); } /* 火星、氮气尾焰 */
        #include <colorspace_fragment>
      }` })); mesh.name = '车的烟和火星'; mesh.frustumCulled = false; mesh.renderOrder = 7; mesh.layers.set(ctx.NO_MIRROR); mesh.visible = false; scene.add(mesh);
  const puff = (kind, x, y, z, vx, vy, vz, r, life) => { const q = list[head]; head = (head + 1) % N; q.kind = kind; q.p.set(x, y, z); q.v.set(vx, vy, vz); q.r = r; q.life = life; q.t = 0; q.h = rnd(); };
  const sparks = (x, y, z, dx, dy, n) => { for (let i = 0; i < n; i++) puff(1, x, y, z + rnd() * .3, dx * (1 + rnd() * 4) + (rnd() - .5) * 5, dy * (1 + rnd() * 4) + (rnd() - .5) * 5, 1.2 + rnd() * 3.4, .018 + rnd() * .026, .25 + rnd() * .45); };

  // —— 仪表：时速、氮气、漂移得分。只在开车时出现，小小一块 ——
  const el = document.createElement('div'); el.id = 'dash'; el.hidden = true; el.innerHTML = '<b></b><i>km/h</i><u><s></s></u><p></p>'; (document.getElementById('stage') || document.body).append(el); const [eV, , eN, eP] = el.children, eS = eN.firstChild; let shownV = -1, shownP = '';

  // —— 发动机和胎噪：两只振荡器加一段噪声，转速跟着车速和挡位走 ——
  let snd = null; const voice = () => { if (snd) return snd; const A0 = ctx.parts.audio?.mix; if (!A0) return null; const { ac, out } = A0, gain = ac.createGain(), o1 = ac.createOscillator(), o2 = ac.createOscillator(), o3 = ac.createOscillator(), f = ac.createBiquadFilter(), sk = ac.createGain(), sf = ac.createBiquadFilter(), buf = ac.createBuffer(1, ac.sampleRate * 1.5, ac.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = rnd() * 2 - 1; const nz = ac.createBufferSource(); nz.buffer = buf; nz.loop = true; o1.type = 'sawtooth'; o2.type = 'square'; o3.type = 'triangle'; f.type = 'lowpass'; f.Q.value = 2.2; sf.type = 'bandpass'; sf.Q.value = 6; gain.gain.value = sk.gain.value = 0; const m1 = ac.createGain(), m2 = ac.createGain(), m3 = ac.createGain(); m1.gain.value = .5; m2.gain.value = .16; m3.gain.value = .6; o1.connect(m1).connect(f); o2.connect(m2).connect(f); o3.connect(m3).connect(f); f.connect(gain).connect(out); nz.connect(sf).connect(sk).connect(out); for (const o of [o1, o2, o3, nz]) o.start(); return snd = { ac, gain, o1, o2, o3, f, sk, sf }; };
  const GEAR = [0, .17, .32, .50, .72, 1.01]; let gear = 1, revs = .2, blip = 0;

  const api = { dent, mend, sparks, puff, el,
    // 开车时每帧：漂移计分、氮气、烟和胎印、声音、仪表。put 同 roll；wheels：四个轮子的世界坐标
    drive(c, s, dt, put, env, wheels, exhaust) {
      const T = tune(c.k), be = Math.abs(c.beta || 0), sp = Math.abs(c.v), slide = sp > 4.5 && (be > .16 || put.hand && sp > 7), hard = env.hold > .7; c.nitro ??= T.drift ? .35 : 0; c.surge = Math.max(0, (c.surge || 0) - dt);
      if (T.drift) { if (slide && be > .16) { c.driftT = (c.driftT || 0) + dt; c.score = (c.score || 0) + be * sp * dt * 26; c.nitro = Math.min(1, c.nitro + be * sp * dt * .030); c.driftGap = 0; } else if (c.driftT > 0) { c.driftGap = (c.driftGap || 0) + dt; if (c.driftGap > .55) { if (c.driftT > 1.1) { c.surge = Math.min(1.3, .35 + c.driftT * .22); c.last = Math.round(c.score); c.lastT = 2.2; c.best = Math.max(c.best || 0, c.last); } c.driftT = 0; c.score = 0; } } if (c.hurt) { c.driftT = 0; c.score = 0; c.hurt = false; } }
      const wantN = !!T.drift && put.boost && put.f > 0 && c.nitro > (c.nitroOn ? 0 : .06); if (wantN && !c.nitroOn) fx.emit('sound', { id: 'gust', pos: P.set(c.x, c.y, c.z), gain: .5 }); c.nitroOn = wantN; if (wantN) c.nitro = Math.max(0, c.nitro - dt / 3.4); c.lastT = Math.max(0, (c.lastT || 0) - dt);
      // 后轮打滑：白烟、胎印；土路上是尘
      const smoke = slide ? clamp((be - .10) * 1.8 + (put.hand ? .35 : 0), 0, 1) : put.f > 0 && sp < 5 && T.drift && env.acc > 5 && hard ? .45 : 0; if (smoke > .05 && !env.wet) { c.puffT = (c.puffT || 0) + dt * (18 + 46 * smoke); while (c.puffT > 1) { c.puffT--; const w = wheels[2 + (rnd() * 2 | 0)] || wheels[0]; puff(0, w.x + (rnd() - .5) * .3, w.y + (rnd() - .5) * .3, w.z + .12, env.vx * .25 + (rnd() - .5) * 1.4, env.vy * .25 + (rnd() - .5) * 1.4, .5 + rnd() * .9, .22 + rnd() * .16, .8 + rnd() * .9 + smoke * .5); } }
      if (slide && ctx.tracks && wheels.length === 4) for (const j of [2, 3]) ctx.tracks.wheel(c, 20 + j, wheels[j].x, wheels[j].y, 'bus');
      if (c.nitroOn && exhaust) for (let i = 0; i < 5; i++) { const w = 5 + rnd() * 8; puff(2, exhaust.x, exhaust.y, exhaust.z, env.vx - Math.cos(c.yaw) * w, env.vy - Math.sin(c.yaw) * w, (rnd() - .4) * .5, .045 + rnd() * .045, .04 + rnd() * .07); }
      if ((c.dmg || 0) > .62) { c.fume = (c.fume || 0) + dt * 14 * (c.dmg - .4); while (c.fume > 1) { c.fume--; const k = -s.y0 - .5; puff(3, c.x + Math.cos(c.yaw) * k, c.y + Math.sin(c.yaw) * k, c.z + .95, env.vx * .4 + (rnd() - .5) * .5, env.vy * .4 + (rnd() - .5) * .5, 1.0 + rnd() * .8, .16 + rnd() * .14, 1.1 + rnd() * .9); } }
      // 声音
      if (!s.quiet) { const r0 = clamp(sp / env.top, 0, 1.15); while (gear < 5 && r0 > GEAR[gear] * .98) { gear++; blip = .14; } while (gear > 1 && r0 < GEAR[gear - 1] * .82) gear--; const lo = GEAR[gear - 1] * .72, up = clamp((r0 - lo) / Math.max(GEAR[gear] - lo, .05), .05, 1); blip = Math.max(0, blip - dt); revs = damp(revs, blip > 0 ? .35 : clamp(.18 + .82 * up + (slide && put.f > 0 ? .22 : 0), .16, 1.08), 9, dt); const a = voice(); if (a) { const at = a.ac.currentTime, base = (T.drift ? 46 : s.lean ? 58 : 34) * (1 + revs * (T.drift ? 3.6 : 2.4)), set = (p, v) => p.setTargetAtTime(v, at, .035); set(a.o1.frequency, base); set(a.o2.frequency, base * 2.005); set(a.o3.frequency, base * .5); set(a.f.frequency, 260 + revs * (put.f > 0 ? 2400 : 900)); set(a.gain.gain, (T.drift ? .060 : .030) * (.45 + .55 * revs) * (put.f > 0 ? 1 : .55)); set(a.sf.frequency, 900 + sp * 26); set(a.sk.gain, slide && hard && !env.wet ? clamp((be - .12) * .55, 0, .16) : 0); } }
      // 仪表
      const kmh = Math.round(sp * 3.6 * (T.drift ? 1.35 : 1.15)); el.hidden = false; if (kmh !== shownV) eV.textContent = shownV = kmh; eN.hidden = !T.drift; if (T.drift) { eS.style.transform = `scaleX(${c.nitro.toFixed(3)})`; el.classList.toggle('hot', !!c.nitroOn); } const txt = c.driftT > .35 ? `漂移 ${Math.round(c.score)}` : c.lastT > 0 ? `漂移 ${c.last}${c.last >= (c.best || 0) && c.last > 60 ? ' · 最好一次' : ''}` : ''; if (txt !== shownP) eP.textContent = shownP = txt;
    },
    quiet() { el.hidden = true; if (snd) { const at = snd.ac.currentTime; snd.gain.gain.setTargetAtTime(0, at, .06); snd.sk.gain.setTargetAtTime(0, at, .04); } },
    update(dt) { let live = 0; for (const [i, q] of list.entries()) { if (q.t < q.life) { q.t += dt; live++; if (q.kind === 1) q.v.z -= 9.8 * dt; else { const k = Math.exp(-(q.kind === 2 ? 1 : 1.6) * dt); q.v.x *= k; q.v.y *= k; if (q.kind !== 2) { q.v.x += ctx.wind.dir.value.x * dt * .8; q.v.y += ctx.wind.dir.value.y * dt * .8; } } q.p.addScaledVector(q.v, dt); if (q.kind === 1 && q.v.z < 0 && q.t > .1) { const h = q.g ??= terrain.height(q.p.x, q.p.y); if (q.p.z < h + .02) { q.p.z = h + .02; q.v.z *= -.4; } } } else q.g = undefined; const t = Math.min(1, q.t / q.life); A.set([q.p.x, q.p.y, q.p.z, q.kind === 1 ? q.r : q.r * (q.kind === 2 ? 1.25 - t * .8 : 1 + t * 4.2)], i * 4); C.set([t, q.kind, q.h || 0, 0], i * 4); } mesh.visible = live > 0; if (live) ia.needsUpdate = ic.needsUpdate = true; } };
  return api;
}
