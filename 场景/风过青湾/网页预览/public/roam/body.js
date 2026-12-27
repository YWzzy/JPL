import * as THREE from 'three';

// 主角的身体：按键和镜头方向 → 走、跑、跳、游、飞。只算位置和状态，动作由 hero.js 表现。
const clamp = THREE.MathUtils.clamp, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const R = .27, HEIGHT = 1.35, STEP = .46, WALK = 1.9, RUN = 6.2, GRAVITY = 17, EDGE = 1290;
const FLY = { min: 3.2, cruise: 11.5, max: 34, sink: .55, ceil: 900 }, MOVES = ['KeyW', 'KeyS', 'KeyA', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'], smooth = THREE.MathUtils.smoothstep;

// swell(x, y)：浪把水面抬高多少
export function makeBody({ terrain, colliders, fx, wind, swell = () => 0 }) {
  const s = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), yaw: 0, speed: 0, vz: 0, turn: 0, state: 'ground', pitch: 0, bank: 0, flap: 0, wade: 0, action: null, lookAt: null, ground: null, height: 1.45, clearance: 0, deck: false, normal: new THREE.Vector3(0, 0, 1) };
  const keys = new Set(), on = (...c) => c.some(k => keys.has(k)), out = {}, hit = { x: 0, y: 0 }, n = new THREE.Vector3(), wish = new THREE.Vector3(), from = new THREE.Vector3(), eye = new THREE.Vector3(), ahead = new THREE.Vector3();
  let coyote = 0, jumpAt = -9, airTime = 0, fallFrom = 0, clock = 0, flyV = 0, flapBeat = 0, wantJump = false, slip = 0, launch = 0, over = false, gap = 9, braking = false, sunk = 0, mount = null, vault = null, stall = 0, markX = 0, markY = 0; const stand = { pos: null, yaw: 0 };
  s.ground = (x, y) => colliders.floor(x, y, s.pos.z, STEP);
  // 能走到哪：老村子一圈；有富士山时再加上中间的海湾和富士山那一整片。返回超出多少米（里面为负），home 是往回的方向
  const f0 = terrain.fuji, home = { x: 0, y: 0 }, rim = (x, y) => {
    let d = Math.hypot(x, y) - EDGE; home.x = -x; home.y = -y; const nearer = (e, hx, hy) => { if (e < d) { d = e; home.x = hx; home.y = hy; } };
    if (f0 && d > 0) { const qx = clamp(x, f0.x0, f0.x0 + f0.size - 420), qy = clamp(y, f0.y0 + 420, f0.y0 + f0.size - 420), e = Math.hypot(x - qx, y - qy), [sx, sy] = f0.summit, t = clamp((x * sx + y * sy) / (sx * sx + sy * sy), 0, 1); nearer(e || -1, qx - x, qy - y); nearer(Math.hypot(x - sx * t, y - sy * t) - 1500, sx * t - x, sy * t - y); }
    for (const { a, b, r } of terrain.lanes || []) { if (d <= 0) break; const ex = b[0] - a[0], ey = b[1] - a[1], t = clamp(((x - a[0]) * ex + (y - a[1]) * ey) / (ex * ex + ey * ey), 0, 1), qx = a[0] + ex * t, qy = a[1] + ey * t; nearer(Math.hypot(x - qx, y - qy) - r, qx - x, qy - y); } // 飞去镰仓的走廊
    return d;
  };
  // 摇杆（触屏、手柄）：有它的时候方向是连续的，不只八个方向。走、游、骑马前后左右都连续；飞、开车、冲浪只有左右连续，前后仍看按键。gas：手柄扳机踩了几成，正的是油门
  const stick = { x: 0, y: 0, gas: 0 }, soft = v => Math.sign(v) * Math.max(0, (Math.abs(v) - .12) / .88), axis = () => {
    let f = (on('KeyW', 'ArrowUp') ? 1 : 0) - (on('KeyS', 'ArrowDown') ? 1 : 0), r = (on('KeyD', 'ArrowRight') ? 1 : 0) - (on('KeyA', 'ArrowLeft') ? 1 : 0);
    if (stick.x || stick.y) { const steer = s.state === 'fly' || s.state === 'drive' || s.state === 'surf'; r = steer ? soft(stick.x) : stick.x; if (!steer) f = -stick.y; } if (stick.gas && s.state === 'drive') f = stick.gas; return { f, r };
  };
  const roomy = p => f0 ? smooth(Math.hypot(p.x, p.y), 1250, 2000) : 0; // 离开老村子以后天地大得多：飞高了可以快些，也能飞得更高
  const wet = (x, y, g) => { const w = terrain.water(x, y); return w > terrain.NONE + 1 ? Math.max(0, w + swell(x, y) - g) : 0; };
  const gale = { k: 0, v: 0, fast: 0, lift: 0 }; // 风带和上升气流，由 windband.js 每帧设：k 吃上几成风，v、fast 平飞和加速时能到的速度，lift 往上托
  const to = state => { if (s.state === state) return; const from = s.state; s.state = state; if (state !== 'air') s.brolly = false; fx.emit('state', { from, to: state }); };
  const takeoff = (boost = 0) => { mount = vault = null; to('fly'); s.action = null; launch = .9; over = false; flyV = Math.max(Math.hypot(s.vel.x, s.vel.y), 5.5) + boost; s.pitch = .5; s.vz = Math.max(s.vz, 5.2); flapBeat = 1; fx.emit('takeoff', { pos: s.pos }); fx.emit('flap', { pos: s.pos, power: 1 }); };

  const roofed = () => colliders.ceil(s.pos.x, s.pos.y, s.pos.z + .5) < s.pos.z + 8; // 屋里、檐下展不开翅膀：起飞改成跳一下，免得在屋顶下乱撞
  const skim = () => .25 - .6 * smooth(flyV, 6, 12); // 脚底离水面最低多少：悬停时脚是垂着的；飞快了人是平趴的，肚子比脚底高出七十多厘米，可以再低些

  // 潜水：看向哪就往哪游，空格往上、C 往下；离开水面不到一米三就浮上来。pos 仍是“脚底”，身体在它上方一米处躺平
  const dive = (dt, view, f, r, fast) => {
    const p = s.pos, up = on('Space'), down = on('KeyC', 'ControlLeft'), m = Math.min(1, Math.hypot(f, r)), yaw0 = s.yaw, aim = clamp((f ? (view.pitch + .08) * f : 0) + (up ? .95 : 0) - (down ? .95 : 0), -1.35, 1.35), go = m || up || down ? (fast ? 4.4 : 2.4) : 0; sunk = Math.max(0, sunk - dt); wantJump = false;
    if (m) s.yaw = wrap(s.yaw + wrap(view.yaw + Math.atan2(-r, f) - s.yaw) * (1 - Math.exp(-3.4 * dt))); const flat = m ? go * Math.cos(aim) : 0, vz = go ? go * Math.sin(aim) * (m ? 1 : .8) : .05;
    s.vel.x = damp(s.vel.x, Math.cos(s.yaw) * flat, 2.6, dt); s.vel.y = damp(s.vel.y, Math.sin(s.yaw) * flat, 2.6, dt); s.vz = damp(s.vz, sunk > 0 ? Math.min(vz, -1.5) : vz, 2.8, dt); p.x += s.vel.x * dt; p.y += s.vel.y * dt; p.z += s.vz * dt; colliders.push(p, R + .16, 1.3, STEP, hit);
    const past = rim(p.x, p.y); if (past > 0) { const l = Math.hypot(home.x, home.y) || 1; p.x += home.x / l * past; p.y += home.y / l * past; }
    const g = colliders.floor(p.x, p.y, p.z + .6, STEP, out), w = wet(p.x, p.y, g), top = g + w; if (p.z < g - .55) { p.z = g - .55; s.vz = Math.max(s.vz, 0); } s.depth = Math.max(0, top - p.z - 1); s.vel.z = s.vz; s.speed = Math.hypot(s.vel.x, s.vel.y, s.vz); s.wade = 0; s.clearance = 0; s.deck = false;
    s.pitch = damp(s.pitch, Math.atan2(s.vz, Math.max(Math.hypot(s.vel.x, s.vel.y), .8)), 4, dt); s.turn = wrap(s.yaw - yaw0) / Math.max(dt, 1e-4); s.bank = damp(s.bank, clamp(-s.turn * .3, -.5, .5), 4, dt); s.flap = 0;
    if (!sunk && (p.z > top - 1.30 && !down || w < 1.05)) { to('swim'); fx.emit('splash', { pos: p, v: 1.6 }); }
  };

  const api = {
    state: s, keys, stick, axis, clock: 0, gale, crowd: null /* crowd()：站着不动的人，走路不从他们身上穿过去 */, canOpen: false, // canOpen：有伞，空中按 C 能撑开
    place(x, y, yaw) { s.pos.set(x, y, colliders.floor(x, y, 1e9, 0)); s.pos.z = terrain.height(x, y); s.vel.set(0, 0, 0); s.vz = 0; s.yaw = yaw; s.speed = 0; s.action = null; stand.pos = null; mount = null; to('ground'); },
    press(code) { // 单次按键：空格起跳 / 空中展翼 / 飞行时振翅，F 起飞或收翼
      if (s.state === 'sit') { api.rise(); return; }
      if (mount?.press?.(code)) return;
      if (code === 'KeyC' && s.state === 'air' && api.canOpen) { s.brolly = !s.brolly; fx.emit('brolly', { open: s.brolly }); return; }
      if (code === 'Space') { if (s.state === 'air' && (clock - jumpAt > .12)) { if (!roofed()) takeoff(); } else if (s.state === 'fly') { flapBeat = 1; fx.emit('flap', { pos: s.pos, power: .8 }); } else wantJump = true; }
      if (code === 'KeyF') { if (s.state === 'fly') { to('air'); s.vz = Math.min(s.vz, 0); airTime = .3; fallFrom = s.pos.z; } else if (roofed()) wantJump = true; else takeoff(1.5); }
    },
    // touch(t)：手要碰到哪儿，返回 { p 落点, n 朝外的方向, f 手指方向, near 站多远，stand 指定站哪 }，还没准备好就返回 null。人会先走到够得着的地方
    act(name, dur, at = null, touch = null) { s.action = { name, t: 0, dur, at, touch, face: at ? Math.atan2(at.y - s.pos.y, at.x - s.pos.x) : null }; if (at) s.vel.multiplyScalar(Math.min(1, 2 / Math.max(s.speed, 2))); }, // 有对象的动作要停下来转向它；没有对象的（吹口哨）边跑边做
    // 座位离地不到二十厘米（坐垫、蒲团）就跪坐，s.low；这时 pos 改成坐垫的面
    sit(pos, yaw, vista = false) { const top = pos.z + .42; s.low = !vista && top - colliders.floor(pos.x + Math.cos(yaw) * .5, pos.y + Math.sin(yaw) * .5, top + .02, .02) < .2; s.vista = vista; stand.pos = s.pos.clone(); stand.yaw = s.yaw; s.pos.copy(pos); if (s.low) s.pos.z = top; s.yaw = yaw; s.vel.set(0, 0, 0); s.speed = 0; s.vz = 0; s.action = null; to('sit'); },
    riseAt(p) { stand.pos?.copy(p); }, // 坐着的东西自己会走（船）：起身时站到哪儿跟着换
    settle() { s.pos.z = colliders.floor(s.pos.x, s.pos.y, s.pos.z, STEP); }, // 被羊挤开之后重新踩稳
    // 骑上能自己动的东西（冲浪板、车）：之后每帧由 mount.update 摆放人，leaveMount 离开
    ride(m) { mount = m; s.action = null; to(m.state); m.start(); }, leaveMount(state) { if (!mount) return; mount = null; s.vel.set(0, 0, 0); s.speed = s.vz = s.pitch = s.bank = 0; if (state === 'ground') s.pos.z = terrain.height(s.pos.x, s.pos.y); to(state); },
    bound(p) { const past = rim(p.x, p.y); if (past > 0) { const l = Math.hypot(home.x, home.y) || 1; p.x += home.x / l * past; p.y += home.y / l * past; } }, // 不让走出天地的边
    rise() { if (s.state !== 'sit') return; s.pos.copy(stand.pos); to('ground'); s.pos.z = colliders.floor(s.pos.x, s.pos.y, s.pos.z + .6, STEP); },
    update(dt, view) { // view：{ yaw, pitch } 镜头看向哪
      clock += dt; api.clock = clock; const p = s.pos; if (s.action) { s.action.t += dt; if (s.action.t >= s.action.dur || (s.action.face !== null && s.action.t > .5 && on(...MOVES))) s.action = null; } const busy = !!s.action && s.action.face !== null; // 手刚伸出去那半秒站住，之后按方向键就能走开
      let { f, r } = axis(), fast = on('ShiftLeft', 'ShiftRight'), yaw0 = s.yaw;
      if (s.state === 'sit') { if (Math.hypot(f, r) > .5) api.rise(); s.clearance = 0; s.turn = 0; return; }
      if (mount) { mount.update(dt, { f, r, fast, jump: wantJump, view, on }); wantJump = false; return; }
      if (s.state === 'dive') { dive(dt, view, f, r, fast); return; }

      if (s.state === 'fly') {
        const dive = on('KeyC', 'ControlLeft'), up = on('Space');
        // 朝向跟着镜头走，A/D 额外压坡转弯；W 加速，S 减速到悬停，空格振翅爬升，C 俯冲
        // 镜头平时略微俯视（-.12），这时要的是平飞：补上这点俯角和自然下沉；特意抬头低头时，看向哪就飞向哪
        let aim = clamp(view.pitch + .17 * (1 - smooth(Math.abs(view.pitch + .12), .05, .35)), -1.2, 1.15) * (f >= 0 ? 1 : .3); if (launch > 0) { launch -= dt; aim = Math.max(aim, .55); } if (up) aim = Math.max(aim, .42); if (dive) aim = Math.min(aim, -.75);
        const steer = wrap(view.yaw - r * .85 - s.yaw), rate = clamp(steer * 2.3, -1.9, 1.9) * clamp(15 / Math.max(flyV, 6), .62, 1.5);
        s.yaw = wrap(s.yaw + rate * dt); s.bank = damp(s.bank, clamp(-rate * .62, -1.05, 1.05), 5, dt);
        // 前方地形、房屋预判：来不及爬升就自动抬头
        const cx = Math.cos(s.yaw), cy = Math.sin(s.yaw); let need = -9; for (const q of [.35, .8, 1.5]) { const x = p.x + cx * flyV * q, y = p.y + cy * flyV * q, g = terrain.height(x, y); if (terrain.water(x, y) < g + .1) need = Math.max(need, (g + 1.0 - p.z) / Math.max(flyV * q, 1)); } // 水面不用躲，靠近时自己会托住
        const reach = Math.max(6, flyV * 1.5); eye.set(p.x, p.y, p.z + .6); ahead.set(p.x + cx * reach, p.y + cy * reach, p.z + .6); const clear = colliders.ray(eye, ahead, .4, false);
        if (clear < 1) { const d = clear * reach; let top = -1e9; for (const k of [.6, 1.8, 3.2, 5]) top = Math.max(top, colliders.floor(p.x + cx * (d + k), p.y + cy * (d + k), 1e9, 0)); need = Math.max(need, (top + .9 - p.z) / Math.max(d, 1)); }
        const settling = flyV < 7.5 && view.pitch < .1 && !up; if (need > Math.sin(aim) && !settling) aim = Math.min(.95, Math.asin(clamp(need, -.9, .85)) + .10);
        if (over && gap < 3) aim = Math.max(aim, -(gap - skim()) * .24); // 贴近水面时自己改平
        const wide = roomy(p), ceil = FLY.ceil + 700 * wide, haste = 1 + 2.4 * wide * smooth(s.clearance, 25, 170); if (p.z > ceil) aim = Math.min(aim, -(p.z - ceil) * .02);
        s.pitch = damp(s.pitch, aim, 3.6, dt); const sp = Math.sin(s.pitch);
        const own = (f < 0 ? FLY.min * .35 : f > 0 ? (fast ? 25 : 16.5) : FLY.cruise) * (f < 0 ? 1 : haste), goal = f < 0 ? own : own + Math.max(0, (fast && f > 0 ? gale.fast : gale.v) - own) * gale.k;
        flyV += ((goal - flyV) * (flyV > goal ? .55 : 1.15) - 9.8 * sp * (sp > 0 ? .42 : 1.05) + (up ? 5.5 : 0)) * dt; flyV = clamp(flyV, FLY.min * .3, Math.max(FLY.max * haste, gale.fast * 1.25 * gale.k));
        const hover = 1 - smooth(flyV, 2.5, 7), h = Math.cos(s.pitch) * flyV;
        const lift = wind ? .5 * Math.max(0, wind.power.value) : 0; // 顺风坡上有一点托举
        const vz = sp * flyV - FLY.sink * (1 - hover) - hover * (up ? -2.6 : dive ? 4 : .75) + flapBeat * 1.6 + lift * .2 + gale.lift;
        s.vz = damp(s.vz, vz, 6, dt); if (over) s.vz = Math.max(s.vz, -(gap - skim()) * 3.2); s.vel.set(cx * h, cy * h, s.vz); s.speed = Math.hypot(s.vel.x, s.vel.y);
        // 一帧走得远就分几小步，薄墙也拦得住。撞上东西顺着墙面滑开：擦边几乎不减速，正面才刹住
        const z0 = p.z, steps = Math.max(1, Math.ceil(Math.max(s.speed, Math.abs(s.vz)) * dt / .3));
        for (let i = 0; i < steps; i++) { from.copy(p); p.addScaledVector(s.vel, dt / steps); const bump = colliders.push(p, R + .12, 1.0, .1, hit, from); if (colliders.cover(from, p, .95) < 0) s.vz = Math.min(s.vz, 0); if (!bump) continue; const into = -(cx * hit.x + cy * hit.y); if (into <= 0) continue; flyV *= Math.exp(-into * into * 7 * dt / steps); const side = Math.sign(cx * hit.y - cy * hit.x) || 1; s.yaw = wrap(s.yaw + wrap(Math.atan2(hit.y, hit.x) - side * 1.45 - s.yaw) * (1 - Math.exp(-into * 4 * dt / steps))); }
        flapBeat = Math.max(0, flapBeat - dt * 1.7); const work = clamp((up ? .95 : 0) + Math.max(0, sp) * 1.5 + (fast && f > 0 ? .55 : 0) + hover * .6 + flapBeat - Math.max(0, -sp) * 1.4, 0, 1); s.flap = damp(s.flap, work, 5, dt);
        const g = colliders.floor(p.x, p.y, Math.max(z0, p.z) + .25, STEP, out), lid = colliders.ceil(p.x, p.y, p.z + .5) - .95; if (p.z > lid) { p.z = Math.max(g, lid); s.vz = Math.min(s.vz, 0); } // 不从屋顶下面穿出去
        const w = wet(p.x, p.y, g); gap = p.z - (g + w); s.deck = out.deck; s.wade = 0;
        over = w > .5; if (over && gap < .6) { const low = g + w + skim(); if (p.z < low) { p.z = Math.min(low, Math.max(p.z, z0 + 5 * dt)); gap = p.z - (g + w); } /* 从水里起飞是冲出来的，不是一帧弹到水面上 */ fx.emit('skim', { pos: p, v: flyV }); }
        else if (!over && gap <= .06 && s.vz <= .2) { p.z = g; const hard = -s.vz; s.vel.z = 0; s.vz = 0; s.flap = 0; to('ground'); s.speed = Math.min(s.speed, 9); s.vel.set(Math.cos(s.yaw) * s.speed, Math.sin(s.yaw) * s.speed, 0); braking = f < 0; fx.emit('land', { pos: p, v: hard, soft: true }); }
        else if (!over && gap < .06) { p.z = g + .06; gap = .06; } // 贴着屋面、坡面往上飞，不陷进去
        s.clearance = Math.max(0, gap); const past = rim(p.x, p.y); if (past > 0) { s.yaw = wrap(s.yaw + wrap(Math.atan2(home.y, home.x) - s.yaw) * Math.min(1, past / 90) * dt * 2.4); if (past > 95) { const l = Math.hypot(home.x, home.y) || 1; p.x += home.x / l * (past - 95); p.y += home.y / l * (past - 95); } }
        s.turn = rate; return;
      }

      if (braking) { if (f < 0) f = 0; else braking = false; } // 按着 S 悬停落地：松开之前不算“往回走”
      const g0 = colliders.floor(p.x, p.y, p.z, STEP, out), depth = wet(p.x, p.y, g0); s.wade = clamp(depth / .95, 0, 1); const swim = s.state !== 'air' && depth > .98 && p.z < g0 + depth + .05; // 从码头走出去要先掉下来，不是站在半空就开始游
      if (swim) to('swim'); else if (s.state === 'swim') to('ground');
      if (swim && on('KeyC', 'ControlLeft') && depth <= 1.25) fx.emit('shallow', {}); else if (swim && on('KeyC', 'ControlLeft')) { sunk = .7; s.vz = -1.8; p.z -= .35; to('dive'); fx.emit('splash', { pos: p, v: 2 }); return; }
      // 想去的方向（相对镜头）
      const grab = busy && s.action.touch ? s.action.touch(s.action.t) : null; let gx = 0, gy = 0;
      if (busy && s.action.touch) { // 伸手的动作：走近或退开到手臂够得着的距离，人略侧一点，右手才好伸
        const q = grab?.p || s.action.at, to = grab?.stand; let dx = q.x - p.x, dy = q.y - p.y; s.action.face = Math.atan2(dy, dx) + .16; if (to) { dx = to.x - p.x; dy = to.y - p.y; } const d = Math.hypot(dx, dy) || 1, e = to ? d : d - (grab ? grab.near || .36 : .74); // stand：指定站在哪儿
        if (Math.abs(e) < .03) s.action.there = true; else if (Math.abs(e) > .12) s.action.there = false;
        if (!s.action.there && s.action.t < s.action.dur - .5) { const v = clamp(e * 5, -.8, 1.6); gx = dx / d * v; gy = dy / d * v; }
      }
      if (busy) s.yaw = wrap(s.yaw + wrap(s.action.face - s.yaw) * (1 - Math.exp(-11 * dt)));
      const m = Math.hypot(f, r); wish.set(0, 0, 0);
      if (m && !busy) { const a = view.yaw + Math.atan2(-r, f); wish.set(Math.cos(a), Math.sin(a), 0); }
      const top = swim ? (fast ? 2.3 : 1.5) : (fast ? RUN : WALK) * (1 - .55 * s.wade), air = s.state === 'air';
      s.speed = Math.hypot(s.vel.x, s.vel.y); const go = m && !busy ? top : 0;
      if (go) { const face = Math.atan2(wish.y, wish.x), k = air ? 3.5 : clamp(11 - s.speed * .7, 5.5, 11); s.yaw = wrap(s.yaw + wrap(face - s.yaw) * (1 - Math.exp(-k * dt))); }
      const gain = air ? 5 : go > s.speed ? 9.5 : swim ? 3 : 11, want = go * (air ? 1 : .35 + .65 * Math.max(0, Math.cos(wrap(Math.atan2(wish.y, wish.x) - s.yaw)))), next = go || !air ? s.speed + clamp(want - s.speed, -gain * dt * 1.4, gain * dt) : s.speed;
      if (air && !go) { s.vel.x *= Math.exp(-dt * .3); s.vel.y *= Math.exp(-dt * .3); } else { s.vel.x = Math.cos(s.yaw) * next; s.vel.y = Math.sin(s.yaw) * next; }
      if (gx || gy) { s.vel.x = gx; s.vel.y = gy; } if (!air) vault = null; if (vault) { s.vel.x = vault.x; s.vel.y = vault.y; }
      // 陡坡：走不上去，会往下滑
      if (!air && !out.deck && !swim) { terrain.normal(p.x, p.y, n); s.normal.copy(n); const up = s.vel.x * n.x + s.vel.y * n.y; if (n.z < .80 && up < 0) { const k = clamp((n.z - .62) / .18, 0, 1); s.vel.x -= n.x * up * (1 - k) / Math.max(n.x * n.x + n.y * n.y, .05); s.vel.y -= n.y * up * (1 - k) / Math.max(n.x * n.x + n.y * n.y, .05); } slip = n.z < .62 ? Math.min(slip + dt * 6, 5) : 0; if (slip) { const l = Math.hypot(n.x, n.y) || 1; s.vel.x += n.x / l * slip; s.vel.y += n.y / l * slip; } } else s.normal.set(0, 0, 1);
      // 空中先算好这一帧的升降，和水平位移一起分小步走：每一步都查墙、查有没有穿过屋面
      const z0 = p.z; if (air) { s.vz -= GRAVITY * (s.vz > 0 && !on('Space') ? 1.5 : 1) * dt; s.vz = s.brolly && s.vz < -1.2 ? damp(s.vz + GRAVITY * dt, -1.9, 5, dt) : Math.max(s.vz, -26); /* 撑着伞慢慢落 */ }
      const steps = Math.max(1, Math.ceil(Math.max(Math.hypot(s.vel.x, s.vel.y), air ? Math.abs(s.vz) * .5 : 0) * dt / .16)), h = dt / steps; let head = false, bump0 = false;
      for (let i = 0; i < steps; i++) {
        from.copy(p); p.x += s.vel.x * h; p.y += s.vel.y * h; if (air) p.z += s.vz * h; const bump = colliders.push(p, swim ? R + .16 : depth > .3 ? R + .1 : R /* 划水、蹚水时手伸得开 */, HEIGHT, STEP, hit, from);
        if (air) { if (colliders.cover(from, p, HEIGHT) < 0) head = true; } else if (!swim) p.z = Math.max(p.z, colliders.floor(p.x, p.y, p.z, STEP) - .16); // 冲上陡屋面时不能落后太多，否则会掉到屋面下面去
        if (bump) { bump0 = true; const into = s.vel.x * hit.x + s.vel.y * hit.y; if (into < 0) { s.vel.x -= hit.x * into; s.vel.y -= hit.y * into; const o = hit.on, wide = o.box ? Math.max(o.hx, o.hy) : o.r; if (go && wide < .7) { const lean = wish.y * hit.x - wish.x * hit.y, off = (p.y - o.y) * hit.x - (p.x - o.x) * hit.y, side = (Math.abs(lean) > .05 ? Math.sign(lean) : Math.abs(off) > .01 ? Math.sign(off) : 1) * Math.max(0, -(wish.x * hit.x + wish.y * hit.y)) * 1.5 * h; p.x -= hit.y * side; p.y += hit.x * side; } } } // 正对着灯杆、树干走：往偏的那一侧让过去，不会顶住不动
      }
      if (!busy && !swim) for (const q of api.crowd?.() || []) { const dx = p.x - q.x, dy = p.y - q.y; if (Math.abs(dx) > .44 || Math.abs(dy) > .44 || q.gone || Math.abs(q.z - p.z) > 1.3) continue; const d = Math.hypot(dx, dy) || .01; if (d < .44) { const k = Math.min(.44 - d, (s.speed + 1.5) * dt) / d; p.x += dx * k; p.y += dy * k; } }
      const past = rim(p.x, p.y); if (past > 0) { const l = Math.hypot(home.x, home.y) || 1; p.x += home.x / l * past; p.y += home.y / l * past; }

      const g = colliders.floor(p.x, p.y, air ? Math.max(z0, p.z) : p.z, STEP, out), w = wet(p.x, p.y, g); s.deck = out.deck;
      if (s.state === 'swim') { p.z = damp(p.z, g + w - 1.02, 6, dt); s.vz = 0; s.clearance = 0; if (wantJump) { wantJump = false; takeoff(); fx.emit('splash', { pos: p, v: 4 }); } }
      else if (air) {
        const lid = colliders.ceil(p.x, p.y, p.z + .5) - HEIGHT; airTime += dt; if (head) s.vz = Math.min(s.vz, 0); if (p.z > lid) { p.z = Math.max(g, lid); s.vz = Math.min(s.vz, 0); }
        const surf = w > 1.0 ? g + w - .6 : g; if (p.z < g) p.z = g; // 迎着坡跳，脚下的地比人升得快
        if (p.z <= surf && s.vz <= 0) { const v = -s.vz; p.z = surf; s.vz = 0; if (w > .15) fx.emit('splash', { pos: p, v }); to(w > 1.0 ? 'swim' : 'ground'); fx.emit('land', { pos: p, v }); airTime = 0; }
        s.clearance = Math.max(0, p.z - g - w); if (wantJump) wantJump = false;
      } else {
        if (p.z - g > .55) { coyote += dt; if (coyote > .06) { to('air'); s.vz = 0; airTime = 0; coyote = 0; jumpAt = clock - 1; } } else { coyote = 0; p.z = g < p.z ? Math.max(g, p.z - (6 + s.speed * 1.4) * dt) : Math.max(damp(p.z, g, 22, dt), g - .16); }
        s.clearance = 0;
        if (wantJump && !busy) { wantJump = false; if (w < .98) { s.vz = 6.1; p.z += .02; to('air'); airTime = 0; jumpAt = clock; fx.emit('jump', { pos: p }); } }
      }
      // 在水里往岸上走，被池壁、护岸石、矮码头挡住走不动了：岸不高过水面八十五厘米、上面站得下人，就自己撑上去；正前方不行就试斜前方
      const lvl = terrain.water(p.x, p.y); if (go && !air && lvl > terrain.NONE + 1 && p.z < lvl + .06 && Math.hypot(p.x - markX, p.y - markY) < .25) stall += dt; else { stall = 0; markX = p.x; markY = p.y; }
      if (stall > .4 && bump0 && s.state !== 'air') climb: for (const a of [0, .5, -.5, 1, -1, 1.5, -1.5]) {
        const c = Math.cos(a), n1 = Math.sin(a), ux = wish.x * c - wish.y * n1, uy = wish.x * n1 + wish.y * c, up = (k, o = 0) => colliders.floor(p.x + ux * k - uy * o, p.y + uy * k + ux * o, lvl + .39, STEP), shut = (k, z) => colliders.push(eye.set(p.x + ux * k, p.y + uy * k, z + .02), R - .05, HEIGHT, STEP);
        for (const k of [.6, .8, 1, .45, 1.2]) { const top = up(k); if (top < lvl - .12 || wet(p.x + ux * k, p.y + uy * k, top) > .1 || up(k + .15) > top + .18 /* 还在坎的斜面上 */ || shut(k, top)) continue; let peak = top, clear = true; for (let q = .1; q < k; q += .1) peak = Math.max(peak, up(q), up(q, .25), up(q, -.25)); if (peak < p.z + STEP) continue; for (let q = .2; q < k && clear; q += .2) clear = !shut(q, peak); if (!clear) continue;
          stall = 0; vault = { x: ux * 2.2, y: uy * 2.2 }; s.vz = Math.sqrt(2 * GRAVITY * (on('Space') ? 1 : 1.5) * (peak - p.z + .1)); to('air'); airTime = 0; jumpAt = clock; fx.emit('splash', { pos: p, v: 2.5 }); break climb; }
      }
      wantJump = false; s.vel.z = s.vz; s.speed = Math.hypot(s.vel.x, s.vel.y); s.turn = wrap(s.yaw - yaw0) / Math.max(dt, 1e-4); s.bank = damp(s.bank, 0, 6, dt); s.pitch = damp(s.pitch, 0, 6, dt); s.flap = damp(s.flap, 0, 6, dt);
    },
  };
  return api;
}

// 跟随镜头：鼠标转视角；不动鼠标时慢慢回到身后。会避开墙和地面，进屋自动拉近。
export function makeCamera({ camera, body, colliders, terrain, swell = () => 0 }) {
  const s = body.state, v = { yaw: 0, pitch: -.12, dist: 4.4, zoom: 1, idle: 9 }, focus = new THREE.Vector3(), at = new THREE.Vector3(), want = new THREE.Vector3(), dir = new THREE.Vector3(); let dist = 4.4, span = 4.4, first = true, near1 = 0, turning = false, pull = 0, shake = 0, roll = 0, fov = 52, was = 'ground', gentle = 0, rise = 0, rest = null, fov1 = 66;
  // 坐下以后镜头停在哪：从身后斜侧看出去，跟她看同一片风景；被墙挡住就换一边，尽量少转
  const seatView = () => { let best = null, low = 1e9; focus.set(s.pos.x, s.pos.y, s.pos.z + .85); for (const o of s.vista ? [.16, .34, .6, 1, 1.5, 2.1] : [.6, 1, 1.5, 2.1, 2.7, 3.1]) for (const k of [1, -1]) { const yaw = wrap(s.yaw + o * k); at.set(focus.x - Math.cos(yaw) * 5.2, focus.y - Math.sin(yaw) * 5.2, focus.z + .5); const cost = o + Math.abs(wrap(yaw - v.yaw)) * (s.vista ? .05 : .3) + (1 - colliders.ray(focus, at)) * 6; if (cost < low) { low = cost; best = yaw; } } return best; };
  const eyeAt = new THREE.Vector3(), eyeOff = new THREE.Vector3(0, 0, 1.3), eyeWant = new THREE.Vector3();
  // 车不在 colliders 里（它们会动），由 drive.js 每帧给身边的车身盒子。镜头从 focus 朝 yaw 的反方向退 len 米，最远能退到哪：
  // 停着的车和墙一样挡住（solid）；路上跑的车从中间一晃而过不管，只是镜头不能正好留在车里
  const clip = (hulls, yaw, len, solid) => {
    const cp = Math.cos(v.pitch), dx = -cp * Math.cos(yaw), dy = -cp * Math.sin(yaw), dz = -Math.sin(v.pitch); let out = len, was;
    do { was = out; for (const h of hulls) { // 收近以后可能又落进另一辆车，算到不再变为止
      const ox = focus.x - h.x, oy = focus.y - h.y, o = [ox * h.c + oy * h.s, -ox * h.s + oy * h.c, focus.z], d = [dx * h.c + dy * h.s, -dx * h.s + dy * h.c, dz];
      for (const pad of [.25, .02]) { // 离车身留二十五厘米；人自己就贴着车时按车身算。lead：跑着的车这一帧还要往前走多远（先算镜头、后挪车）
        const far = pad + (pad > .1 ? h.lead || 0 : 0), lo = [h.u0 - far, -h.hw - pad, h.z0 - pad], hi = [h.u1 + far, h.hw + pad, h.z1 + pad]; let a = -Infinity, b = Infinity; // a 进车、b 出车
        for (let i = 0; i < 3; i++) { if (Math.abs(d[i]) < 1e-6) { if (o[i] < lo[i] || o[i] > hi[i]) a = Infinity; continue; } const p = (lo[i] - o[i]) / d[i], q = (hi[i] - o[i]) / d[i]; a = Math.max(a, Math.min(p, q)); b = Math.min(b, Math.max(p, q)); }
        if (a >= b || b <= 0) break; if (a <= 0) continue; if (a < out && (solid && !h.moving || b > out)) out = a; break;
      }
    } } while (out < was); return out;
  };
  const api = {
    view: v, inside: false, eyes: null, onEye: null, hulls: null, // hulls(中心, 半径)：附近的车身盒子，由 drive.js 给；eyes(out)：眼睛在哪，由 hero.js 给；onEye(id)：滚轮推到头时换视角
    setFirst(on) { v.first = on; pull = 0; if (!on) v.zoom = Math.max(v.zoom, .75); },
    turn(dx, dy) { v.yaw = Math.atan2(Math.sin(v.yaw - dx), Math.cos(v.yaw - dx)); v.pitch = clamp(v.pitch - dy, -1.25, 1.2); v.idle = 0; rest = null; },
    zoom(k) { // 推到最近再往前推一截，就钻进眼睛里；在眼睛里往后拉，就退出来
      const out = k > 1; if (v.first ? out : !out && v.zoom <= .451) { if ((pull += Math.abs(k - 1)) > .30) { pull = 0; api.onEye?.(v.first ? 'third' : 'first'); } return; } pull = 0; if (!v.first) v.zoom = clamp(v.zoom * k, .45, 2.6); }, snap() { first = true; v.yaw = s.yaw; }, kick(a) { shake = Math.min(.2, shake + a); },
    update(dt, clock = 0) {
      const fly = s.state === 'fly', deep = s.state === 'dive', surf = s.state === 'surf', drive = s.state === 'drive', ride = s.state === 'ride', swim = s.state === 'swim' || deep || (surf && !s.up), sit = s.state === 'sit'; v.idle += dt; gentle = Math.max(0, gentle - dt);
      if (was !== s.state) { if (sit || was === 'sit') { gentle = first ? 0 : .8; if (sit) { want.copy(focus); rest = seatView(); focus.copy(want); } else rest = null; } was = s.state; }
      if (sit && rest !== null) { const k = 1 - Math.exp(-2 * dt); v.yaw = wrap(v.yaw + wrap(rest - v.yaw) * k); v.pitch += (-.1 - v.pitch) * k; }
      if (v.idle > (fly ? .5 : 1.6) && s.speed > 1.2 && !(v.first && !fly && !ride)) { const k = (fly ? 1.1 : .55) * Math.min(1, s.speed / 3.5) * Math.min(1, v.idle - (fly ? .5 : 1.6)); const d = wrap(s.yaw - v.yaw); if (Math.abs(d) < 2.6 && !(fly && Math.abs(d) < .02)) v.yaw = wrap(v.yaw + d * (1 - Math.exp(-k * dt * (fly ? .4 : 1)))); if (!fly) v.pitch = damp(v.pitch, -.12, .35, dt); }
      if (fly) { const { r } = body.axis(); v.yaw = wrap(v.yaw - r * dt * 1.05); }
      if (drive && s.rideKind !== 'bus' && v.idle > .6 && s.speed > .6) { v.yaw = wrap(v.yaw + wrap((s.heading ?? s.yaw) - v.yaw) * (1 - Math.exp(-2.4 * Math.min(1, s.speed / 5) * dt))); v.pitch = damp(v.pitch, s.cockpit ? -.13 : -.17, .9, dt); }
      if (ride && v.idle > 1.1 && s.speed > .8) { const d = wrap(s.yaw - v.yaw); if (Math.abs(d) < 2.4) v.yaw = wrap(v.yaw + d * (1 - Math.exp(-.9 * Math.min(1, s.speed / 5) * dt))); v.pitch = damp(v.pitch, -.15, .6, dt); }
      if (v.first && s.state === 'ground' && !s.action && s.speed < .15) { const d = wrap(v.yaw - s.yaw); if (Math.abs(d) > .7) turning = true; if (turning) s.yaw = wrap(s.yaw + d * (1 - Math.exp(-7 * dt))); if (Math.abs(d) < .06) turning = false; } else turning = false; // 第一视角站着转头，转多了身子跟过来
      const up = drive ? s.cam[1] + .35 : ride ? 1.05 : s.state === 'sit' ? .85 : fly ? .75 : swim ? 1.15 : 1.22; want.set(s.pos.x, s.pos.y, s.pos.z + up);
      if (fly) want.addScaledVector(s.vel, .06); if (first) focus.copy(want); else { const k = gentle ? 5 : 18; focus.x = damp(focus.x, want.x, k, dt); focus.y = damp(focus.y, want.y, k, dt); focus.z = damp(focus.z, want.z, gentle ? 5 : fly ? 12 : 9, dt); }
      if (surf && s.up && v.idle > .7) { v.yaw = wrap(v.yaw + wrap((s.line ?? s.yaw) - v.yaw) * (1 - Math.exp(-1.8 * dt))); v.pitch = damp(v.pitch, s.tube > .4 ? .02 : -.16, 1.8, dt); } // 站在板上时镜头跟在身后，抬高一些才不会被浪背挡住
      const goal = (fly ? 6.2 + s.speed * .075 : s.state === 'sit' ? 5.2 : drive ? s.cam[0] + s.speed * .05 : ride ? 4.7 + s.speed * .09 : surf ? (s.up ? (s.tube > .4 ? 4.2 : 5.8) : 5.6) + s.speed * .10 : 4.3 + s.speed * .12) * v.zoom; dir.set(Math.cos(v.pitch) * Math.cos(v.yaw), Math.cos(v.pitch) * Math.sin(v.yaw), Math.sin(v.pitch));
      span = first ? goal : damp(span, goal, 3, dt); // 想要的远近慢慢变（落地、收翼不猛地一冲）；被挡住则当帧就收进来，不让墙里的画面闪过
      at.copy(focus).addScaledVector(dir, -span); const free = colliders.ray(focus, at, .22), hulls = api.hulls?.(focus, span + 7) || [], solid = !fly && !drive, d = Math.max(.12, clip(hulls, v.yaw, free < 1 ? Math.max(.12, span * free - .1) : span, solid));
      // 两侧各探两条线：墙角快要挡过来时先慢慢收近，真挡住那一下就不会一跳
      let soft = d; if (!fly) for (const o of [-.4, -.2, .2, .4]) { at.set(Math.cos(v.pitch) * Math.cos(v.yaw + o), Math.cos(v.pitch) * Math.sin(v.yaw + o), dir.z).multiplyScalar(-span).add(focus); soft = Math.min(soft, span * colliders.ray(focus, at, .22, false) + Math.abs(o) * 5, clip(hulls, v.yaw + o, span, solid) + Math.abs(o) * 5); }
      // 飞的时候屋脊、山头一晃而过，不猛收，只慢慢靠近一点；镜头自己从屋顶上方抬过去
      const snapped = first; dist = first ? d : fly ? damp(dist, d, d < dist ? 2 : 3.2, dt) : Math.min(d, damp(dist, soft, soft < dist ? 9 : 3.2, dt)); first = false; if (hulls.length) dist = Math.max(.12, clip(hulls, v.yaw, dist, solid));
      if (drive && s.cockpit) { camera.position.set(s.pos.x - Math.cos(s.yaw) * .10, s.pos.y - Math.sin(s.yaw) * .10, s.pos.z + 1.02); camera.up.set(0, 0, 1); camera.lookAt(at.copy(camera.position).add(dir)); if (Math.abs(camera.fov - 70) > .02) { camera.fov = fov = 70; camera.updateProjectionMatrix(); } return 0; } // 车内视角：眼睛在驾驶座上
      camera.position.copy(focus).addScaledVector(dir, -dist); const c = camera.position, lid = colliders.ceil(c.x, c.y, c.z) - .24; rise = fly ? damp(rise, Math.max(0, colliders.floor(c.x, c.y, s.pos.z + 1.2, 0) + .4 - c.z), 9, dt) : 0; if (fly) c.z += rise; else if (c.z > lid && lid < focus.z) { for (let k = .95; k > .04; k -= .05) { c.copy(focus).addScaledVector(dir, -dist * k); if (colliders.ceil(c.x, c.y, c.z) - .24 >= c.z) break; } } /* 钻进了比人头还矮的石头底下：往前收，不往下压 */ else if (c.z > lid) c.z = lid; else { const g = colliders.floor(c.x, c.y, c.z, 0) + .16; if (c.z < g) c.z = g; } // 天花板下、楼板上各留一点空，不贴着面
      if (surf && s.up) s.dodge?.(c, dt); const w = terrain.water(c.x, c.y), sea = w > terrain.NONE + 1, low = Math.max(terrain.height(c.x, c.y) + .28, sea && !deep ? w + swell(c.x, c.y) + .22 : -1e9); if (deep && sea && c.z > w - .25) c.z = w - .25; if (c.z < low) c.z = low; // 潜水时镜头也留在水下，其余时候不沉进水里
      shake *= Math.exp(-dt * 6); camera.position.z += Math.sin(clock * 47) * shake * .25; at.copy(focus).addScaledVector(dir, 4); camera.up.set(0, 0, 1); camera.lookAt(at);
      roll = damp(roll, fly ? s.bank * .24 : 0, 4, dt); if (Math.abs(roll) > 1e-4) camera.rotateZ(-roll); fov = damp(fov, fly ? clamp(56 + (s.speed - 10) * .75, 54, 76) : 52 + (s.speed > 4 ? 4 : 0) + (drive ? (s.rush || 0) * 15 : 0), 3, dt); if (Math.abs(camera.fov - fov) > .02) { camera.fov = fov; camera.updateProjectionMatrix(); }
      // 第一视角：从身后滑进眼睛里。眼睛跟着头走，再抹掉一点颠簸，不晃得头晕
      const eyed = v.first && !drive && !(surf && !s.up) && api.eyes; near1 = snapped ? (eyed ? 1 : 0) : damp(near1, eyed ? 1.02 : -.02, 9, dt); near1 = clamp(near1, 0, 1); api.inside = near1 > .62;
      if (api.eyes) { eyeWant.copy(api.eyes(eyeWant)).sub(s.pos); if (snapped || eyeOff.distanceTo(eyeWant) > 1.6) eyeOff.copy(eyeWant); else eyeOff.lerp(eyeWant, 1 - Math.exp(-(ride || surf || fly ? 20 : 13) * dt)); }
      if (near1 > .001) {
        const k = near1 * near1 * (3 - 2 * near1); eyeAt.copy(s.pos).add(eyeOff); if (swim && !deep && sea) eyeAt.z = Math.max(eyeAt.z, w + swell(s.pos.x, s.pos.y) + .16); const lid1 = colliders.ceil(eyeAt.x, eyeAt.y, s.pos.z + .5) - .14; if (eyeAt.z > lid1) eyeAt.z = lid1;
        camera.position.lerp(eyeAt, k); at.copy(focus).lerp(eyeAt, k).addScaledVector(dir, 4); camera.up.set(0, 0, 1); camera.lookAt(at); if (fly) camera.rotateZ(-s.bank * (.24 + .22 * k) ); const wide = fly ? clamp(66 + (s.speed - 10) * .7, 64, 84) : 66 + (s.speed > 4 ? 5 : 0); fov1 = snapped ? wide : damp(fov1, wide, 4, dt); camera.fov = fov + (fov1 - fov) * k; camera.updateProjectionMatrix(); if (api.inside) return 9;
      }
      return dist;
    },
  };
  return api;
}
