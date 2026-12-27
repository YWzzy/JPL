import { scheme, brandOf, BRANDS } from './keys.js';

// 手柄。动作和触屏一样走键盘那条路：按下手柄的键就发一个键盘事件，动作只写一遍；摇杆和扳机另外给 body.stick 连续的量。
// 用哪种操作由设置里的 input 定：auto 最后碰的是哪个就用哪个，keys 不理手柄，pad 提示一直写手柄的键（键鼠仍然能用）。
// 只认浏览器给出标准键位的手柄（Xbox、PlayStation、Switch Pro 都是）；方向盘、摇杆板这类键位对不上，认了反而会自己乱动。
const DEAD = .16, RIM = .92, REPEAT = [.38, .12], HOLD = new Set(['Space', 'KeyC', 'ShiftLeft']);
// 按钮编号按标准键位：0 A，1 B，2 X，3 Y，4 LB，5 RB，6 LT，7 RT，8 视图，9 菜单，11 右摇杆，12–15 十字键上下左右。改键位要和 keys.js 的 PAD 一起改
const GAME = { 0: 'Space', 1: 'KeyC', 2: 'KeyE', 3: 'KeyF', 4: 'KeyQ', 5: 'ShiftLeft', 8: 'KeyT', 9: 'Escape', 11: 'KeyV', 14: 'KeyG', 15: 'KeyP' };
const $ = id => document.getElementById(id), tap = code => dispatchEvent(new KeyboardEvent('keydown', { code })), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
// 摇杆：中间留一圈死区，推出死区从零开始算
const dead = (x = 0, y = 0) => { const m = Math.hypot(x, y); if (m < DEAD) return { x: 0, y: 0, m: 0 }; const k = Math.min(1, (m - DEAD) / (1 - DEAD - .04)); return { x: x / m * k, y: y / m * k, m: k }; };

export function createGamepad({ stage, body, view, turn, hud, settings, prefs, fx }) {
  const hero = body.state, held = new Map(), was = []; let mine = new Set(), pad = null, dir = '', again = 0, last = null;
  const release = () => { held.clear(); for (const c of mine) body.keys.delete(c); mine = new Set(); Object.assign(body.stick, { x: 0, y: 0, gas: 0 }); };
  const leave = (mode, redraw = true) => { if (scheme.id !== 'pad' || prefs.input === 'pad') return; release(); hud.setMode(mode); if (redraw) settings.sync('control'); };
  const enter = () => { if (scheme.id === 'pad' && scheme.brand === brandOf(pad?.id || '')) return; hud.setMode('pad', brandOf(pad?.id || '')); settings.sync('control'); };

  // 碰了键盘、鼠标就换回键鼠。手柄自己发的键盘事件不是真的按键（isTrusted 为假），不算
  addEventListener('keydown', e => { if (e.isTrusted) leave('keys'); }, true);
  addEventListener('pointerdown', e => { if (e.isTrusted && e.pointerType !== 'touch') leave('keys', false); }, true); // 这时重画，正要点的按钮就没了
  addEventListener('pointermove', e => { if (e.isTrusted && e.pointerType === 'mouse' && Math.hypot(e.movementX, e.movementY) > 6) leave('keys'); }, true);
  addEventListener('gamepadconnected', () => settings.sync('control')); addEventListener('blur', () => { release(); was.fill(true); });

  // 同时插着几个手柄：谁有动静听谁的
  const find = () => {
    const all = [...(navigator.getGamepads?.() || [])].filter(p => p?.connected && p.mapping === 'standard'), busy = p => p.buttons.some(b => b.pressed) || Math.max(...p.axes.map(Math.abs)) > .5;
    const next = all.find(busy) || all.find(p => p.index === pad?.index) || all[0] || null;
    if (pad && !next) { release(); was.length = 0; pad = null; if (prefs.input !== 'pad') leave('keys'); if (stage.classList.contains('playing')) hud.say('手柄断开了。', 3); settings.sync('control'); }
    if (next && next.index !== pad?.index) { was.length = 0; pad = next; settings.sync('control'); } return pad = next;
  };

  // —— 菜单：在按钮之间按方向挪 ——
  const shown = list => [...list].filter(e => e.offsetParent && !e.disabled);
  const nearest = (list, cur, dx, dy) => { const a = cur.getBoundingClientRect(), cx = (a.left + a.right) / 2, cy = (a.top + a.bottom) / 2; let best = null, low = 1e9; for (const e of list) { if (e === cur) continue; const b = e.getBoundingClientRect(), x = (b.left + b.right) / 2 - cx, y = (b.top + b.bottom) / 2 - cy, ahead = dx ? x * dx : y * dy; if (ahead < 6 || (dx && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) < 4)) continue; const off = dx ? Math.abs(y) : Math.max(0, b.left - a.right, a.left - b.right) + Math.abs(x) * .05, cost = ahead + off * 2.5; if (cost < low) { low = cost; best = e; } } return best; };
  const nameOf = e => e.getAttribute('aria-label') || e.textContent;
  // 点了选项以后那一页会重画，按名字把焦点找回来
  const focused = (box, page) => { const e = document.activeElement; if (e && box.contains(e) && e !== box && e !== page) return e; const all = shown(page.querySelectorAll('button, input')), back = last && all.find(q => nameOf(q) === last) || box.querySelector('[role=tab][aria-selected=true]'); back?.focus(); return back; };
  const go = e => { e.focus({ preventScroll: true }); e.scrollIntoView({ block: 'nearest' }); last = nameOf(e); };
  const moveIn = (dx, dy) => {
    const box = $('settings'), page = $('set-page'), cur = focused(box, page), tabs = shown(box.querySelectorAll('[role=tab]')), items = shown(box.querySelectorAll('.page button, .page input, header button')); if (!cur) return;
    if (cur.type === 'range' && dx) { dx > 0 ? cur.stepUp() : cur.stepDown(); cur.dispatchEvent(new Event('input')); return; }
    if (tabs.includes(cur)) { if (dy) { const t = tabs[clamp(tabs.indexOf(cur) + dy, 0, tabs.length - 1)]; t.click(); t.focus(); } else if (dx > 0) { const first = shown(page.querySelectorAll('button, input'))[0]; if (first) go(first); } return; }
    const to = nearest(items, cur, dx, dy); if (to) go(to); else if (dx < 0) box.querySelector('[role=tab][aria-selected=true]').focus(); else if (dy) page.scrollBy({ top: dy * 130 });
  };
  const flip = by => { const tabs = shown($('settings').querySelectorAll('[role=tab]')), t = tabs[(tabs.findIndex(q => q.getAttribute('aria-selected') === 'true') + by + tabs.length) % tabs.length]; t.click(); t.focus(); };
  const pick = (dx, dy) => { const all = shown($('from').children), i = all.findIndex(b => b.getAttribute('aria-checked') === 'true'); if (i < 0) return; const to = nearest(all, all[i], dx, dy) || (dx ? all[(i + dx + all.length) % all.length] : null); if (to) { to.click(); to.focus(); } else if (dy) { const areas = shown($('area').children), j = areas.findIndex(b => b.getAttribute('aria-pressed') === 'true'), go = areas[j + dy]; if (go) { go.click(); const first = shown($('from').children)[0]; first?.click(); first?.focus(); } } };

  // 每种场合里各个键做什么；没写的键不做事
  const MENU = {
    intro: { 0: () => $('start').click(), 9: () => $('start').click(), 1: () => $('quit')?.click(), move: pick },
    settings: { 0: () => { const e = focused($('settings'), $('set-page')); if (e?.type !== 'range') { last = e && nameOf(e); e?.click(); } }, 1: () => settings.close(), 9: () => settings.close(), 4: () => flip(-1), 5: () => flip(1), move: moveIn },
    reading: { 0: () => tap('KeyE'), 2: () => tap('KeyE'), 1: () => tap('Escape'), 9: () => tap('Escape'), move() {} },
  };
  const where = () => stage.classList.contains('intro') ? 'intro' : settings.isOpen ? 'settings' : stage.classList.contains('reading') ? 'reading' : 'game';

  const play = (dt, L, R, lt, rt) => {
    const st = hero.state, car = st === 'drive' && hero.rideKind !== 'bus', fly = st === 'fly', want = new Set(held.values()), gas = Math.abs(rt - lt) > .05 ? rt - lt : 0, T = L.m ? .38 * L.m : 9, stick = body.stick;
    stick.x = L.x; stick.y = L.y; stick.gas = car ? gas : 0; if (L.x < -T) want.add('KeyA'); if (L.x > T) want.add('KeyD');
    // 开车和飞：扳机管快慢。飞的时候左摇杆上下是抬头低头，一根摇杆就能飞；按住 RB 冲刺不用再扣扳机。其余时候：左摇杆推到底、或者扣右扳机，就是跑
    if (car || fly) { if (gas > .08 || (fly && want.has('ShiftLeft'))) want.add('KeyW'); if (gas < -.08) want.add('KeyS'); } else { if (L.y < -T) want.add('KeyW'); if (L.y > T) want.add('KeyS'); if (L.m > RIM || rt > .4) want.add('ShiftLeft'); }
    for (const c of mine) if (!want.has(c)) body.keys.delete(c); for (const c of want) body.keys.add(c); mine = want;
    const inv = prefs.flip ? -1 : 1, k = R.m ** .7 * prefs.padSense * dt; if (R.m) { turn(R.x * k * 2.9, R.y * k * 2.0 * inv); hud.looked(); } if (fly && L.y) turn(0, L.y * Math.abs(L.y) * 1.3 * prefs.padSense * dt * inv);
    if (pad.buttons[12]?.pressed) view.zoom(Math.exp(-1.3 * dt)); if (pad.buttons[13]?.pressed) view.zoom(Math.exp(1.3 * dt));
  };

  // 撞车、重重落地、落水时震一下
  const shake = (power, ms) => { if (scheme.id === 'pad' && prefs.rumble) pad?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: clamp(power, 0, 1), weakMagnitude: clamp(power * .6, 0, 1) })?.catch?.(() => {}); }, close = p => !p || Math.hypot(p.x - hero.pos.x, p.y - hero.pos.y) < 6;
  fx.on('crash', e => { if (hero.state === 'drive' && close(e.pos)) shake(e.v / 13, 120 + Math.min(e.v * 14, 260)); }); fx.on('land', e => { if (e.v > 6) shake(e.v / 26, 130); }); fx.on('splash', e => { if (e.v >= 4 && close(e.pos)) shake(e.v / 18, 160); });

  return {
    get name() { return pad ? BRANDS[brandOf(pad.id)] : ''; },
    choose() { hud.fixed = prefs.input === 'pad'; if (hud.fixed) enter(); else if (prefs.input === 'keys') { release(); if (scheme.id === 'pad') hud.setMode('keys'); } settings.sync('control'); },
    update(dt) {
      const p = find(); if (!p || prefs.input === 'keys') return;
      const L = dead(p.axes[0], p.axes[1]), R = dead(p.axes[2], p.axes[3]), on = i => p.buttons[i]?.pressed || p.buttons[i]?.value > .4, at = where(), menu = MENU[at];
      if (p.buttons.some((_, i) => on(i) && !was[i]) || L.m > .3 || R.m > .3) enter(); if (scheme.id !== 'pad') { p.buttons.forEach((_, i) => { was[i] = on(i); }); return; }
      for (let i = 0; i < p.buttons.length; i++) {
        const down = !!on(i), code = GAME[i]; if (down === !!was[i]) continue; was[i] = down; if (!down) { held.delete(i); continue; }
        if (menu) menu[i]?.(); else if (code) { if (HOLD.has(code)) held.set(i, code); tap(code); }
        if (where() !== at) { was.fill(true); break; } // 换了场合：还按着的键要松开再按才算，关掉设置那一下不会变成蹲下
      }
      if (where() !== at || menu) { if (mine.size || held.size || body.stick.x || body.stick.y || body.stick.gas) release(); } else play(dt, L, R, p.buttons[6]?.value || 0, p.buttons[7]?.value || 0);
      if (!menu || where() !== at) { dir = ''; return; }
      const dx = on(15) || L.x > .55 ? 1 : on(14) || L.x < -.55 ? -1 : 0, dy = on(13) || L.y > .55 ? 1 : on(12) || L.y < -.55 ? -1 : 0, now = dx && (!dy || Math.abs(L.x) >= Math.abs(L.y)) ? `${dx},0` : dy ? `0,${dy}` : '';
      again -= dt; if (now && (now !== dir || again <= 0)) { again = REPEAT[now === dir ? 1 : 0]; const [x, y] = now.split(','); menu.move(+x, +y); } dir = now;
      if (at === 'settings' && R.y) $('set-page').scrollTop += R.y * Math.abs(R.y) * 1100 * dt;
    },
  };
}
