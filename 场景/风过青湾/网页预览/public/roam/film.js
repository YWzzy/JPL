import * as THREE from 'three';
import { clock, setSeason } from './light.js';
import { wind } from '../wind.js';

// 宣传片：一分钟，十四个镜头。平时不载入；控制台 `const film = await __roam.film()` 才拿来用，导出办法见 网页预览/使用说明.md。
// 改片子只动下面的 SHOTS：
//   dur 正片几秒，lead 开拍前先跑几秒（人、车、积雪、水洼、贴图都到位），at 主角从哪开始 [x, y, 朝向]
//   season 季节，weather 天气，hour 几点（太阳、天色跟着它），flow 时间往前走的快慢（默认停住）
//   go(s) 摆好人和车；act(t, s) 每帧怎么走（t 从 -lead 到 dur）；cam(t, u, s) 返回 { eye, look, fov, roll }，u 是正片里的进度 0–1
//   fade 和上一个镜头叠化几秒（默认直切）
// 主角走的都是游戏里真实的动作和物理，镜头在人动完之后再摆，所以跟得稳、脚不打滑。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), TAU = Math.PI * 2, { clamp, lerp } = THREE.MathUtils, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const ease = (t, k = .5) => { t = clamp(t, 0, 1); const s = t * t * t * (t * (t * 6 - 15) + 10); return t + (s - t) * k; }; // k 越小越接近匀速，首尾不会急停
const mix3 = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), polar = (p, yaw, r, z) => [p.x + Math.cos(yaw) * r, p.y + Math.sin(yaw) * r, p.z + z];

export async function createFilm(R, name = 'v002') {
  const LIST = name === 'v002' ? SHOTS : (await (name === 'scenery' ? import('./film-scenery.js') : import('./film-play.js'))).SHOTS;
  const { ctx, body, view, parts } = R, hero = body.state, { terrain, colliders, site } = ctx, f = terrain.fuji;
  const ground = (x, y) => Math.max(terrain.height(x, y), terrain.water(x, y) > terrain.NONE + 1 ? terrain.water(x, y) : -1e9);
  // —— 路线：一串点，按弧长取位置；跟着走时盯着前面 ahead 米 ——
  const route = (pts, closed = false) => {
    const c = new THREE.CatmullRomCurve3(pts.map(p => V(p[0], p[1], p[2] ?? 0)), closed, 'centripetal'), n = Math.max(40, pts.length * 12), P = c.getSpacedPoints(n), len = c.getLength(), step = len / n; let i = 0;
    return { len, at: s => { const k = clamp(s / step, 0, n - 1e-6), j = Math.floor(k); return V().lerpVectors(P[j], P[j + 1], k - j); }, reset() { i = 0; }, near(p) { let b = i, d = 1e18; for (let j = Math.max(0, i - 3); j <= Math.min(n, i + 40); j++) { const e = (P[j].x - p.x) ** 2 + (P[j].y - p.y) ** 2; if (e < d) { d = e; b = j; } } i = b; return b * step; } };
  };
  const keys = (...k) => { body.keys.clear(); for (const q of k) body.keys.add(q); };
  const toward = (r, ahead) => { const p = r.at(r.near(hero.pos) + ahead); return { p, yaw: Math.atan2(p.y - hero.pos.y, p.x - hero.pos.x), dist: Math.hypot(p.x - hero.pos.x, p.y - hero.pos.y) }; };
  // 走、跑、骑马：朝路线前方走。飞：再加上俯仰，跟着路线的高度
  const walk = (r, ahead = 2.4, ...more) => { view.view.yaw = toward(r, ahead).yaw; view.view.pitch = -.12; keys('KeyW', ...more); };
  const fly = (r, ahead = 14, ...more) => { const q = toward(r, ahead); view.view.yaw = q.yaw; view.view.pitch = clamp(Math.atan2(q.p.z - hero.pos.z, q.dist), -.9, .9); keys('KeyW', ...more); };
  const drive = (r, ahead, want, ...more) => { const q = toward(r, ahead), e = wrap(q.yaw - (parts.drive.own?.yaw ?? hero.yaw)); body.stick.x = clamp(-e * 2.6, -1, 1); body.stick.gas = clamp((want - hero.speed) * .5, -1, 1); keys(...more); };
  const airborne = z => { body.press('KeyF'); hero.pos.z = z; };
  const made = []; // 为拍片摆出来的车，换镜头时收走
  const board = (kind, x, y, yaw, tone = 0) => { const D = parts.drive, c = { k: kind, x, y, z: terrain.height(x, y), yaw, pitch: 0, roll: 0, tone, moved: true }; D.parked.push(c); D.enter(c); made.push(c); return c; };
  const saddle = (name, x, y, yaw) => { const q = parts.horses.find(name) || parts.horses.all[0]; q.x = x; q.y = y; q.z = terrain.height(x, y); q.yaw = yaw + Math.PI / 2; body.place(x - Math.sin(yaw) * .8, y + Math.cos(yaw) * .8, yaw); parts.horses.enter(q); return q; };
  // 主体的位置：前后左右照实跟，上下颠簸滤掉
  const soft = { z: 0, on: false, yaw: 0 }, subject = V(), track = dt => { const k = 1 - Math.exp(-3.2 * dt), y = 1 - Math.exp(-2.4 * dt); if (!soft.on) { soft.z = hero.pos.z; soft.yaw = hero.yaw; soft.on = true; } soft.z += (hero.pos.z - soft.z) * k; soft.yaw += wrap(hero.yaw - soft.yaw) * y; subject.set(hero.pos.x, hero.pos.y, soft.z); };
  const road = i => f.roads[i].p, S = LIST({ THREE, V, ease, lerp, clamp, wrap, mix3, polar, route, walk, fly, drive, airborne, board, saddle, keys, ground, road, subject, soft, hero, body, parts, ctx, f, site, view, terrain, R });

  // —— 播放 ——
  let shot = null, state = {}, now = 0, step0 = 1 / 60; const rig = { film: true, now: null, get eye() { track(step0); this.now = shot.cam(now, clamp(now / shot.dur, 0, 1), state); const e = this.now.eye; if (!this.now.free) e[2] = Math.max(e[2], ground(e[0], e[1]) + .14); return e; }, get look() { return this.now.look; }, get fov() { return this.now.fov || 45; }, get roll() { return this.now.roll || 0; }, get focus() { return this.now.focus || (this.now.wide ? this.now.look : subject.toArray()); } };
  const look = s => { setSeason(s.season, 0); clock.hour = s.hour; clock.hold = !s.flow; clock.speed = s.flow || 1; R.setWeather(s.weather, true); };
  const settle = async () => { let n = -1; for (let i = 0; i < 60; i++) { const m = performance.getEntriesByType('resource').length; if (m === n && i > 2) break; n = m; for (let j = 0; j < 4; j++) R.step(0); await new Promise(r => setTimeout(r, 120)); } }; // 等这一带的模型、贴图下载完
  // 示意用的白色风线和翼尖拖线，片子里不要
  const tidy = on => parts.fx?.group.traverse(o => { if (/风线|翼尖尾迹/.test(o.material?.name || '')) o.material.visible = !on; });
  // 坐在车里时，收着的风翼和围巾尾巴会从椅背后面穿出来，隔着后窗看得见：只在片子里收起来
  let stowed = false; const stow = on => { if (!on && !stowed) return; stowed = on; for (const m of parts.hero.meshes || []) if (/HERO_(bamboo|bundle)/.test(m.name)) m.visible = !on; for (const [n, b] of Object.entries(parts.hero.bones || {})) if (/^sc[A-Z]2$/.test(n)) b.scale.setScalar(on ? .02 : 1); };
  const veiled = []; // 这个镜头里藏起来的东西（带字的路牌之类）
  const film = {
    shots: S, look, tidy, total: S.reduce((a, s) => a + s.dur - (s.fade || 0), 0), hero, get shot() { return shot; }, state: () => state,
    // 摆好第 i 个镜头并预跑到开拍前一刻
    async cue(i, dt = 1 / 60) {
      R.start(); R.freeze(true); tidy(true); performance.setResourceTimingBufferSize?.(20000); R.rig(null); if (parts.hanabi?.on) parts.hanabi.stop(); if (hero.state === 'drive' || hero.state === 'ride' || hero.state === 'surf') body.leaveMount('ground'); for (const c of made.splice(0)) parts.drive.drop(c); body.keys.clear(); Object.assign(body.stick, { x: 0, y: 0, gas: 0 }); parts.surf?.drop(); parts.surf?.swells(); if (parts.storm) parts.storm.auto = true; clock.hold = true; view.setFirst(false);
      shot = S[i]; parts.hero.group.visible = true; if (ctx.wearing?.() && ctx.wearing() !== 'own') ctx.wear?.('own'); /* 上一镜换的浴衣要换回来 */ for (const o of veiled.splice(0)) o.visible = true; if (shot.hide) ctx.scene.traverse(o => { if (o.visible && shot.hide.test(o.name)) { o.visible = false; veiled.push(o); } }); state = {}; soft.on = false; now = -shot.lead; look(shot); const [x, y, yaw] = shot.at; body.place(x, y, yaw); ctx.fx.emit('visit', { to: { x, y, yaw } }); await parts.fujitown?.sights?.ready(x, y); { const K = parts.kamakura; if (K && Math.hypot(x - 23500, y - 6980) < 1500) { R.cam([x, y, hero.pos.z + 5], [x + 8, y, hero.pos.z + 4], 50); for (let i = 0; i < 1200 && !(K.SITES.every(q => q.state === 'ready' || q.state === 'failed') && K.rooms?.on && K.cars?.on); i++) { R.step(0); await new Promise(r => setTimeout(r, 100)); } for (let i = 0; i < 260; i++) R.step(0); } } R.rig(null); /* 镰仓按镜头远近载入：先把镜头挪过去，六段都载完、分批露面也走完再拍 */ await shot.go?.(state); R.rig(rig); for (let k = 0; k < 3; k++) { parts.fujitown?.update(0, wind.time.value, true); R.step(0); } R.draw(); await settle(); R.draw();
      const n = Math.round(shot.lead / dt); for (let k = 0; k < n; k++) { film.frame(-shot.lead + k * dt, dt); if (k % 20 === 0) R.draw(); if (k % 60 === 0) await new Promise(r => setTimeout(r)); } await settle(); R.draw(); return n;
    },
    // 主角的脸朝不朝镜头：-1 正背后，1 正对着；离得远（像素上看不清脸）不算
    face() { const c = ctx.camera, p = hero.pos, dx = c.position.x - p.x, dy = c.position.y - p.y, d = Math.hypot(dx, dy, c.position.z - p.z - 1.2); const q = V(p.x, p.y, p.z + 1.2).project(c); if (!parts.hero.group.visible || d < .3 || Math.abs(q.x) > 1.05 || Math.abs(q.y) > 1.25 || q.z > 1) return { d, k: -1, px: 0 }; const px = .24 / (d * Math.tan(c.fov * Math.PI / 360) * 2) * 2160; return { d: +d.toFixed(1), k: +((dx * Math.cos(hero.yaw) + dy * Math.sin(hero.yaw)) / Math.hypot(dx, dy)).toFixed(2), px: Math.round(px) }; },
    frame(t, dt = 1 / 60) {
      now = t; step0 = dt; if (shot.turns && t >= 0) { const i = Math.min(shot.turns.length - 1, Math.floor(t / shot.dur * shot.turns.length + 1e-6)); if (state.turn !== i) { state.turn = i; look(shot.turns[i]); for (let k = 0; k < 60; k++) R.step(1 / 20); } } // 同机位换季：换一次，原地跑三秒，雪、叶色、灯火都到位
      if (shot.sweep) clock.hour = lerp(shot.sweep[0], shot.sweep[1], clamp(t / shot.dur, 0, 1)); /* 延时：一个镜头里让太阳走一段 */ shot.act?.(t, state, dt); R.step(dt); stow(hero.state === 'drive'); if (shot.solo) parts.hero.group.visible = false; // 空镜：主角不入画，影子也没有
    },
  };
  return film;
}

// ———————————————————————————————— 镜头表 ————————————————————————————————
const SHOTS = ({ route, walk, fly, drive, airborne, board, saddle, keys, ground, road, subject, soft, hero, body, parts, ctx, f, site, view, terrain, R }) => {
  const FUJI = [f.summit[0], f.summit[1], f.summit[2]], fujiFrom = (x, y) => Math.atan2(FUJI[1] - y, FUJI[0] - x);
  const list = [
    { id: '01 老村晨光', dur: 4.5, lead: 3, at: [-27.2, -43.2, 2.04], season: 'spring', weather: 'clear', hour: 5.5,
      cam(t, u) { const k = ease(u, .7); return { eye: mix3([-128, -34, ground(-128, -34) + 7], [-206, -46, ground(-206, -46) + 24], k), look: mix3([-20, 18, 36], [200, 100, 26], k), fov: lerp(46, 42, k), wide: true, focus: mix3([-100, -15, 36], [-130, -5, 40], k) }; } },
    { id: '02 春日小路', dur: 4, lead: 4, at: [-8, -66, 2.2], season: 'spring', weather: 'clear', hour: 10,
      go(s) { s.r = route([[-4, -74], [-12, -58], [-24, -46], [-40, -36], [-54, -28], [-66, -27]]); }, act(t, s) { walk(s.r, 3); },
      cam(t, u) { const a = soft.yaw + lerp(.30, .62, u); return { eye: polar(subject, a, lerp(4.4, 3.4, u), lerp(1.15, 1.35, u)), look: [subject.x, subject.y, subject.z + .98], fov: 42 }; } },
    { id: '03 骑马过桥', dur: 4, lead: 5.2, at: [-60, 62, .5], season: 'spring', weather: 'clear', hour: 14.5,
      go(s) { const b = site.bridge, c = Math.cos(b.yaw), n = Math.sin(b.yaw); s.r = route([[-80, 60], [-58, 78], [-38, 93.2], [b.x - c * 7, b.y - n * 7], [b.x, b.y], [b.x + c * 8, b.y + n * 8], [b.x + c * 26, b.y + n * 26], [b.x + c * 60, b.y + n * 40]]); saddle('枣儿', -62, 74, .6); }, act(t, s) { walk(s.r, 5, 'ShiftLeft'); },
      cam(t, u) { const b = site.bridge, k = ease(u, .3); return { eye: [b.x + lerp(5, 10, k), b.y - lerp(10, 8, k), b.water + lerp(.7, 1.6, k)], look: [subject.x, subject.y, subject.z + 1.2], fov: lerp(44, 40, k) }; } },
    { id: '04 穿过鸟居', dur: 4, lead: 3, at: [5095, -1712, 1.33], season: 'spring', weather: 'clear', hour: 9,
      go(s) { const q = R.spots.find(p => p.id === 'hongu'), c = Math.cos(q.yaw), n = Math.sin(q.yaw), z = terrain.height(q.x, q.y); s.r = route([[-46, 4.6], [-30, 4.4], [-14, 5.4], [2, 8.4], [18, 10.8], [34, 13.5], [52, 20], [74, 29], [112, 46]].map(([a, h]) => [q.x + c * a, q.y + n * a, z + h])); body.place(q.x - c * 44, q.y - n * 44, q.yaw); airborne(z + 5); }, act(t, s) { fly(s.r, 9); },
      cam(t, u) { return { eye: polar(subject, soft.yaw + Math.PI, 5.6, lerp(.25, -.1, u)), look: [subject.x + Math.cos(soft.yaw) * 5, subject.y + Math.sin(soft.yaw) * 5, subject.z + lerp(.5, 2.5, u)], fov: 54, roll: -hero.bank * .2 }; } },
    { id: '05 夏日冲浪', dur: 3.5, lead: 0, at: [1152, -68, -.4], season: 'summer', weather: 'clear', hour: 11,
      go(s) { // 等一道正要卷起来的大浪，人从浪面中段站起来，钻进浪管再开拍
        const Q = parts.surf, a = -.4, c = Math.cos(a), n = Math.sin(a), local = (u, v) => [1152 + c * u - n * v, -68 + n * u + c * v]; body.place(...local(120, 0), a + Math.PI); Q.swells(5, 1); Q.take(); for (let i = 0; i < 60; i++) R.step(1 / 60);
        let b = null; for (let k = 0; k < 60 * 30 && !b; k++) { R.step(1 / 60); if (k % 6) continue; for (let u = 90; u < 200 && !b; u += 2) for (let v = -45; v <= -15 && !b; v += 5) { const [x, y] = local(u, v), w = Q.wave(x, y); if (w && w.A > 4 && w.q > -9 && w.q < -6 && w.x < -w.front * .4 && w.x > -w.front * .55) b = [x, y]; } }
        hero.pos.x = b[0]; hero.pos.y = b[1]; hero.yaw = a + Math.PI; hero.speed = 9; body.press('Space'); for (let i = 0; i < 60 * 2.6; i++) R.step(1 / 60); },
      act() { keys(); }, cam(t, u) { const a = hero.line ?? hero.yaw, c = Math.cos(a), n = Math.sin(a), sx = -Math.cos(-.4), sy = -Math.sin(-.4), r = lerp(5.2, 6.4, u), o = lerp(1.6, 2.8, u); return { eye: [subject.x + c * r + sx * o, subject.y + n * r + sy * o, subject.z + lerp(.55, .9, u)], look: [subject.x, subject.y, subject.z + .95], fov: 54, free: true }; } },
    { id: '06 掠海望富士', dur: 4, lead: 4, at: [1690, 60, .42], season: 'summer', weather: 'clear', hour: 15.5,
      go(s) { s.r = route([[1560, 196, 9], [1650, 206, 5], [1740, 214, 3], [1820, 230, 2.2], [1900, 262, 2], [2010, 312, 5], [2200, 400, 18]]); body.place(1628, 202, .1); airborne(8); }, act(t, s) { fly(s.r, 14, 'ShiftLeft'); },
      cam(t, u) { return { eye: polar(subject, soft.yaw + Math.PI + lerp(.95, .1, ease(u, .6)), lerp(6.5, 7.5, u), lerp(.5, 1.6, u)), look: [subject.x + Math.cos(soft.yaw) * 4, subject.y + Math.sin(soft.yaw) * 4, subject.z + lerp(1.8, 1.0, u)], fov: 52, roll: -hero.bank * .2 }; } },
    { id: '07 雨夜街灯', dur: 4, lead: 12, at: [6384, 6034, 1.6], season: 'summer', weather: 'rain', hour: 21,
      go(s) { const H = parts.fujitown.houses.D, i = 2963 * 6, X = H[i], Y = H[i + 1], w = H[i + 3]; s.q = [X, Y, H[i + 2], w]; const at = (u, v) => [X + u * Math.cos(w) - v * Math.sin(w), Y + u * Math.sin(w) + v * Math.cos(w)]; s.at = at; s.r = route([at(-36, -8), at(-20, -8), at(-8, -7.8), at(0, -7.8), at(12, -7.8), at(26, -7.8)]); body.place(...at(-25.5, -8), w); }, act(t, s) { walk(s.r, 3); },
      cam(t, u, s) { const k = ease(u, .4), a = s.at(lerp(2.5, 5.5, k), lerp(-13.6, -12.4, k)); return { eye: [...a, s.q[2] + lerp(.75, .95, k)], look: [subject.x, subject.y, subject.z + lerp(1.75, 1.5, k)], fov: 44 }; } },
    { id: '08 秋风牧马', dur: 4, lead: 7.15, at: [9180, 5090, -2.2], season: 'autumn', weather: 'wind', hour: 17.9,
      go(s) { s.r = route([[9176, 5110], [9176, 5082], [9164, 5046], [9152, 5015], [9134, 4995], [9110, 4972], [9083, 4945], [9052, 4899], [9024, 4856], [9000, 4817]]); saddle('枣儿', 9176, 5096, -1.7); }, act(t, s) { walk(s.r, 7, 'ShiftLeft'); },
      cam(t, u) { return { eye: polar(subject, soft.yaw + Math.PI - lerp(.35, 1.0, ease(u)), 6.2, lerp(.9, 1.4, u)), look: [subject.x + Math.cos(soft.yaw) * 2, subject.y + Math.sin(soft.yaw) * 2, subject.z + 1.6], fov: 48 }; } },
    { id: '09 山道漂移', dur: 4, lead: 3, at: [5729, 4120, -1.5], season: 'autumn', weather: 'clear', hour: 16.4,
      // 车头甩向弯心、车身横着滑过去：位置和角度照弯道给定，轮胎烟、胎印、反打方向由车自己的物理算出来
      go(s) { const p = road(0).slice(112, 142); s.r = route(p); s.mid = 0; { let L = 0; for (let i = 1; i <= 16; i++) L += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); s.mid = L; } const a = s.r.at(s.mid - 75), b = s.r.at(s.mid - 70); s.c = board('Hachi', a.x, a.y, Math.atan2(b.y - a.y, b.x - a.x)); s.v = 14; },
      act(t, s) { const c = parts.drive.own, S = s.mid + (t - 1.75) * s.v, a = s.r.at(S - 5), b = s.r.at(S + 5), p = s.r.at(S), way = Math.atan2(b.y - a.y, b.x - a.x), k = THREE.MathUtils.smoothstep(S, s.mid - 20, s.mid - 4) * (1 - THREE.MathUtils.smoothstep(S, s.mid + 14, s.mid + 34)), d = -.70 * k; c.x = p.x; c.y = p.y; c.yaw = way + d; c.v = s.v * Math.cos(d); c.side = s.v * Math.sin(d); c.spinV = s.was === undefined ? 0 : wrap(c.yaw - s.was) * 60; s.was = c.yaw; body.stick.gas = 1; body.stick.x = .35 * k; keys(); },
      cam(t, u, s) { const p = s.r.at(s.mid + 13), q = s.r.at(s.mid + 17), w = Math.atan2(q.y - p.y, q.x - p.x) + Math.PI / 2, x = p.x + Math.cos(w) * 5.2, y = p.y + Math.sin(w) * 5.2; return { eye: [x, y, ground(x, y) + lerp(.55, .8, u)], look: [subject.x, subject.y, subject.z + .75], fov: lerp(25, 50, ease(u)) }; } },
    { id: '10 五重塔四季', dur: 5, lead: 2, at: [6324, 6638, -1.62], season: 'spring', weather: 'clear', hour: 9.5,
      turns: [{ season: 'spring', weather: 'clear', hour: 9.5 }, { season: 'summer', weather: 'clear', hour: 13 }, { season: 'autumn', weather: 'clear', hour: 17.4 }, { season: 'winter', weather: 'after', hour: 18.95 }],
      cam(t, u) { const q = R.spots.find(p => p.id === 'pagoda'), k = u; return { eye: [q.x + lerp(-2, 1, k), q.y + lerp(6, 3.4, k), lerp(277.2, 278.4, k)], look: [6222, 6100, 285], fov: lerp(54, 51, k), wide: true, focus: [q.x, q.y - 20, 268] }; } },
    { id: '11 银山雪夜', dur: 4.5, lead: 6, at: [10999, 5771, .04], season: 'winter', weather: 'snow', hour: 20.6,
      go(s) { const q = R.spots.find(p => p.id === 'ginzan'); s.q = q; s.r = route([[q.x - 10, q.y - .4], [q.x, q.y], [q.x + 12, q.y + .4], [q.x + 30, q.y + 1]]); body.place(q.x - 5, q.y - .2, q.yaw); hero.pos.z = q.z; }, act(t, s) { walk(s.r, 3); },
      cam(t, u) { const k = ease(u, .5); return { eye: polar(subject, soft.yaw + Math.PI + lerp(.05, .54, k), lerp(3.2, 7.2, k), lerp(1.2, 4.4, k)), look: [subject.x + Math.cos(soft.yaw) * lerp(4, 14, k), subject.y + Math.sin(soft.yaw) * lerp(4, 14, k), subject.z + lerp(1.6, .6, k)], fov: 50 }; } },
    { id: '12 雪后大桥', dur: 4, lead: 4, at: [5478, 6596, -1.87], season: 'winter', weather: 'after', hour: 9.2,
      go(s) { const d = f.decks.find(q => q.kind === 'bridge').p.slice().reverse(), p = d.map((q, i) => { const a = d[Math.max(0, i - 1)], b = d[Math.min(d.length - 1, i + 1)], w = Math.atan2(b[1] - a[1], b[0] - a[0]); return [q[0] - Math.sin(w) * .55, q[1] + Math.cos(w) * .55, q[2]]; }); s.r = route(p); const a = s.r.at(2), b = s.r.at(8); board('KeiWagon', a.x, a.y, Math.atan2(b.y - a.y, b.x - a.x), 4); }, act(t, s) { drive(s.r, 9, 13); },
      cam(t, u) { return { eye: polar(subject, soft.yaw + Math.PI + lerp(.80, .42, u), lerp(7.5, 9, u), lerp(1.5, 2.6, u)), look: [subject.x + Math.cos(soft.yaw) * 4, subject.y + Math.sin(soft.yaw) * 4, subject.z + 1.7], fov: 48 }; } },
    { id: '13 富士山顶日出', dur: 4, lead: 5, at: [5800, 2280, .1], season: 'winter', weather: 'after', hour: 5.35,
      go(s) { const [x, y, z] = FUJI; s.r = route([[x - 430, y - 30, z - 26], [x - 260, y - 20, z + 6], [x - 130, y - 12, z + 14], [x, y, z + 18], [x + 200, y + 12, z + 26], [x + 420, y + 20, z + 30]]); body.place(x - 420, y - 30, .06); airborne(z - 20); }, act(t, s) { fly(s.r, 24); },
      cam(t, u) { return { eye: polar(subject, soft.yaw + Math.PI + lerp(.75, -.15, ease(u, .6)), lerp(4.6, 6.8, u), lerp(.4, 1.5, u)), look: [subject.x + Math.cos(soft.yaw) * lerp(1.5, 4, u), subject.y + Math.sin(soft.yaw) * lerp(1.5, 4, u), subject.z + .7], fov: 52, roll: -hero.bank * .2 }; } },
    { id: '14 湖上花火', dur: 7, lead: 6.3, at: [9191, 5119, -2.4], fade: .5, season: 'summer', weather: 'clear', hour: 20.8,
      go(s) { const h = parts.hanabi; h.choose?.('yamanaka'); ctx.putHero(h.venue.spot); h.start(6); h.skip(22.6); }, // 终幕二十六秒起：连发接一朵最大的锦冠
      cam(t, u) { const k = ease(u, .8); return { eye: polar(subject, .74 + .185 * (1 - k) /* 偏一点，从两只灯笼中间退出去 */, lerp(3.6, 30, k), lerp(1.4, 10, k)), look: [subject.x - lerp(40, 37.6, k), subject.y - lerp(37, 39.4, k), subject.z + lerp(9.5, 37, k)], fov: lerp(52, 74, k), wide: true, focus: [subject.x, subject.y, subject.z] }; } },
  ];
  return list;
};
