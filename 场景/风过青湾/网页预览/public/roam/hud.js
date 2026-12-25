import * as THREE from 'three';
import { cap, padName, scheme, setScheme, words } from './keys.js';

// 界面与互动提示：靠近能互动的东西，身旁出现“E 做什么”；对话气泡；一步一步的上手提示；操作说明；触屏操作。
const $ = id => document.getElementById(id), el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; }, clamp = THREE.MathUtils.clamp;
const HELP = [['在地上', [['W A S D', '走'], ['Shift', '跑'], ['空格', '跳，空中再按一次就展翼'], ['F', '直接起飞'], ['E', '进屋、上车、上船、搭话'], ['Q', '吹口哨，小羊会跟过来，骑过的马会跑过来'], ['C', '有伞的时候，落下来的途中撑开']]],
  ['在天上', [['鼠标', '看向哪，就飞向哪'], ['W', '加速，按住 Shift 更快'], ['S', '减速，慢慢悬停'], ['A D', '压翼转弯'], ['空格', '振翅爬升'], ['C', '俯冲'], ['F', '收翼']]],
  ['在水里', [['W A S D', '游，看向哪就游向哪'], ['C', '下潜'], ['空格', '上浮，浮在水面时飞起来']]],
  ['冲浪', [['W A S D', '趴着划水；掉头朝岸等浪来托'], ['空格', '站起来；站着时起跳，浪顶上跳得最高'], ['A D', '转向；腾空时转体'], ['Shift', '和 A D 一起按，急转甩尾'], ['W S', '往前压，跑得快；压板尾，等浪管罩过来'], ['C', '趴着是从浪下潜过去，站着蹲低，腾空抓板'], ['E', '离开冲浪板']]],
  ['骑马', [['E', '站在鞍旁骑上去，再按一次下马'], ['W A S D', '往哪看往哪跑'], ['Shift', '奔跑'], ['C', '慢慢走'], ['空格', '跳，跑起来能跳过栅栏'], ['F', '从马背上直接起飞']]],
  ['开车', [['E', '走到车旁上车，停稳后下车'], ['W S', '油门，刹车和倒车'], ['A D', '打方向'], ['空格', '手刹'], ['F', '车灯'], ['Q', '喇叭'], ['V', '车内视角']]],
  ['漂移', [['空格', '高速打方向时点一下手刹，车尾就甩出去；八六、七号、苍翼、小跑车能漂'], ['A D', '往车滑的方向反打，稳住角度'], ['Shift', '漂着攒下的氮气，按住加速'], ['E', '撞瘪了，下车走到车头修一修']]],
  ['坐公交', [['E', '车停在站台、门开着时上车；车上按是按铃，到站下车'], ['C', '换座位'], ['V', '车里、车外看'], ['站牌', '走近按 E，看几号线、还要多久']]],
  ['其他', [['鼠标', '点一下画面转视角，滚轮调远近'], ['1 – 5', '晨、昼、暮、蓝、夜'], ['6 7 8', '晴天、下雪、雪停'], ['- =', '雨天、大风'], ['9', '换下一个季节'], ['0', '时间停住、继续走'], ['P', '拍照'], ['M', '开关声音'], ['V', '第一视角、第三视角'], ['G', '去看花火大会，再按一次停'], ['O', '设置，按 Esc 也能打开'], ['T', '去别的地方'], ['J', '翻看信件'], ['H', '看这张说明'], ['R', '回到出生地']]]];
const HELP_TOUCH = [['在地上', [['左边拖动', '走，推到底是跑'], ['右边拖动', '转视角，两指捏合调远近'], ['跳', '空中再点一次就展翼'], ['起飞', '直接飞起来'], ['口哨', '小羊会跟过来，骑过的马会跑过来']]],
  ['骑马', [['左边拖动', '往哪推往哪跑，推到底是奔跑'], ['跳', '跑起来能跳过栅栏'], ['起飞', '从马背上飞起来']]],
  ['在水里', [['左边拖动', '游，看向哪就游向哪'], ['下潜', '按住往下潜'], ['上浮', '往上浮']]],
  ['冲浪', [['左边拖动', '划水、转向；腾空时转体，推到底是急转'], ['站起', '浪托起板子时站起来；站着时是起跳'], ['蹲低', '按住蹲低，腾空抓板；趴着是从浪下潜过去']]],
  ['在天上', [['右边拖动', '看向哪，就飞向哪'], ['左边拖动', '上推加速，下拉悬停，左右转弯'], ['振翅', '按住往上飞'], ['收翼', '落回地面']]]];
// 手柄：按 Xbox 的叫法写，显示时换成手上这个手柄印的字（keys.js）
const HELP_PAD = [['在地上', [['左摇杆', '走，推到底是跑'], ['右摇杆', '转视角'], ['A', '跳，空中再按一次就展翼'], ['Y', '直接起飞'], ['X', '进屋、上车、上船、搭话'], ['LB', '吹口哨，小羊会跟过来，骑过的马会跑过来'], ['B', '有伞的时候，落下来的途中撑开']]],
  ['在天上', [['左摇杆', '左右转弯，上下抬头低头'], ['右摇杆', '看向哪，就飞向哪'], ['RT', '加速'], ['LT', '减速，慢慢悬停'], ['RB', '按住冲刺'], ['A', '振翅爬升'], ['B', '俯冲'], ['Y', '收翼']]],
  ['在水里', [['左摇杆', '游，看向哪就游向哪'], ['B', '下潜'], ['A', '上浮，浮在水面时飞起来']]],
  ['冲浪', [['左摇杆', '趴着划水；站着时转向、前后压板，腾空时转体'], ['A', '站起来；站着时起跳，浪顶上跳得最高'], ['RB', '按住再转向，急转甩尾'], ['B', '趴着是从浪下潜过去，站着蹲低，腾空抓板'], ['X', '离开冲浪板']]],
  ['骑马', [['X', '站在鞍旁骑上去，再按一次下马'], ['左摇杆', '往哪推往哪跑，推到底是奔跑'], ['B', '慢慢走'], ['A', '跳，跑起来能跳过栅栏'], ['Y', '从马背上直接起飞']]],
  ['开车', [['X', '走到车旁上车，停稳后下车'], ['RT', '油门，踩多深走多快'], ['LT', '刹车和倒车'], ['左摇杆', '打方向'], ['A', '手刹'], ['Y', '车灯'], ['LB', '喇叭'], ['R3', '车内视角']]],
  ['漂移', [['A', '高速打方向时点一下手刹，车尾就甩出去；八六、七号、苍翼、小跑车能漂'], ['左摇杆', '往车滑的方向反打，稳住角度'], ['RB', '漂着攒下的氮气，按住加速'], ['X', '撞瘪了，下车走到车头修一修']]],
  ['坐公交', [['X', '车停在站台、门开着时上车；车上按是按铃，到站下车'], ['B', '换座位'], ['R3', '车里、车外看']]],
  ['其他', [['十字键上 十字键下', '镜头拉近、拉远'], ['十字键左', '去看花火大会，再按一次停'], ['十字键右', '拍照'], ['R3', '把右摇杆按下去：第一视角、第三视角'], ['Menu', '设置'], ['View', '去别的地方']]],
  ['在设置里', [['左摇杆', '挪动，也可以用十字键'], ['A', '选中'], ['B', '返回'], ['LB RB', '换一页'], ['右摇杆', '上下翻看']]]];
// 上手提示：一次只教一件事，做到了（done）或看够了（秒）就换下一条。d 是进门以来的累计：走了多远、飞了多久、看过没有
const TIPS = [
  { key: 'W A S D', text: '走一走，按住 Shift 会跑起来', touch: '左边按住拖动，走一走', pad: ['左摇杆', '走一走，推到底会跑起来'], done: d => d.walk > 7, secs: 25 },
  { key: '鼠标', text: '点一下画面，就能四处看；按 Esc 放开', touch: '右边拖动，四处看看', pad: ['右摇杆', '四处看看'], done: d => d.look, secs: 12 },
  { key: '空格', text: '跳起来，空中再按一次就展翼', touch: '点“跳”，空中再点一次就展翼', pad: ['A', '跳起来，空中再按一次就展翼'], done: d => d.fly > .2, secs: 25 },
  { key: 'W S', text: '加速、减速；看向哪就飞向哪，按 F 收翼', touch: '看向哪，就飞向哪；点“收翼”落地', pad: ['RT LT', '加速、减速；左摇杆转弯、抬头低头'], when: d => d.fly > 0, done: d => d.fly > 9, secs: 12 },
  { key: 'H', text: '随时打开操作说明', touch: '忘了怎么操作，点右上角“设置”', pad: ['Menu', '打开设置，里面有操作说明'], secs: 6 },
];
const caps = s => s.split(' ').map(k => el('kbd', { textContent: k })), padCaps = s => caps(s).map(k => { k.textContent = padName(k.textContent); return k; });

export function makeHud({ body, camera, view }) {
  const stage = $('stage'), items = [], hero = body.state, look = new THREE.Vector3(), pt = new THREE.Vector3(), right = new THREE.Vector3(), say = $('say'), prompt = $('prompt'), label = prompt.querySelector('span'), tip = $('tip'); let near = null, sayUntil = 0, shown = '', pinned = null, side = 1, px = 0, py = 0, touching = false, said = '', fixed = false; prompt.querySelector('kbd').replaceWith(cap('E'));
  const actor = { state: 'ground', act: body.act, sit: body.sit, get pos() { return hero.pos; }, get yaw() { return hero.yaw; } };
  const busy = () => stage.classList.contains('paused') || stage.classList.contains('reading'); // 设置页或信纸开着
  const place = i => typeof i.pos === 'function' ? i.pos() : i.pos, tap = code => dispatchEvent(new KeyboardEvent('keydown', { code })); // 触屏和点击走键盘同一条路，动作只写一遍

  // 触屏、键鼠还是手柄（gamepad.js 来切）：主指针是手指就算触屏；带触摸屏的电脑按最后用的那种切换
  const setMode = (id, brand) => { touching = id === 'touch'; setScheme(id, brand); stage.classList.toggle('touch', touching); stage.classList.toggle('pad', id === 'pad'); stage.classList.toggle('bare', id === 'pad' && !fixed); tip.hidden = true; if (!say.hidden) say.textContent = words(said); $('hint').textContent = touching ? '左边拖动走路，右边拖动看风景' : id === 'pad' ? words('按空格走进山谷。左摇杆走路，空格跳起来，再按一次就飞') : 'W A S D 走路，空格跳起来，再按一次就飞'; }, setTouch = v => { if (!(fixed && !v)) setMode(v ? 'touch' : 'keys'); };
  const coarse = matchMedia('(pointer: coarse)'); setTouch(coarse.matches); coarse.addEventListener('change', () => setTouch(coarse.matches)); addEventListener('pointerdown', e => { const v = e.pointerType === 'touch' || (coarse.matches && e.pointerType !== 'mouse'); if (v !== touching) setTouch(v); }, true);
  const pad = view && makePad({ stage, body, view, tap });

  prompt.onclick = () => tap('KeyE');
  // 开场时回车或空格也能进门；拦下这一次按键，免得一进去就跳
  addEventListener('keydown', e => { const s = $('start'); if (stage.classList.contains('intro') && !s.disabled && (e.code === 'Enter' || e.code === 'Space')) { e.preventDefault(); e.stopImmediatePropagation(); s.click(); } });
  document.addEventListener('pointerlockchange', () => { const on = !!document.pointerLockElement; stage.classList.toggle('locked', on); if (on) seen.look = true; });
  document.addEventListener('webglcontextlost', () => { $('error').textContent = '显卡暂时收回了画面，刷新页面就能继续。'; $('error').hidden = false; }, true);

  // —— 上手提示 ——
  const seen = { walk: 0, fly: 0, look: false }; let step = 0, held = -1.5;
  const teach = dt => {
    const t = TIPS[step]; if (!t || !stage.classList.contains('playing')) { if (!tip.hidden) tip.hidden = true; return; }
    if (hero.state === 'fly') seen.fly += dt; else if (hero.state === 'ground') seen.walk += hero.speed * dt; if (pad?.looked) seen.look = true;
    if (t.done?.(seen) || held > t.secs) { step++; held = -.8; tip.hidden = true; return; }
    const quiet = busy() || !say.hidden || (hero.state !== 'ground' && hero.state !== 'fly') || (t.when && !t.when(seen)); if (!quiet) held += dt; // 有对话或说明开着时先让开
    const on = !quiet && held > 0; if (on === tip.hidden) { tip.hidden = !on; if (on) tip.replaceChildren(...(touching ? [t.touch] : scheme.id === 'pad' ? [...padCaps(t.pad[0]), t.pad[1]] : [...caps(t.key), t.text])); }
  };
  // 提示站在主角身旁、靠东西的那一侧：不挡人，也不挡要看的东西；触屏时归到右下角按钮那一组
  const pin = (at, dt) => {
    if (touching) { if (prompt.style.transform) prompt.style.transform = ''; return; }
    const W = innerWidth, H = innerHeight; pt.copy(hero.pos); pt.z += hero.state === 'sit' ? .5 : 1; const eye1 = view?.view.first && at; if (eye1) pt.copy(at); /* 第一视角看不见自己，提示贴着东西放 */ const perM = H / (2 * Math.tan(camera.fov * Math.PI / 360) * Math.max(pt.distanceTo(camera.position), .5));
    const k = pinned === near ? 1 - Math.exp(-dt * 16) : 1; if (k === 1) { pinned = near; if (at) { look.copy(at).sub(hero.pos); const r = look.dot(right.setFromMatrixColumn(camera.matrixWorld, 0)); if (Math.abs(r) > .12) side = Math.sign(r); } } // 同一件东西不来回换边
    pt.project(camera); const off = clamp(perM * .40 + 14, 46, 220), x = clamp((pt.x * .5 + .5) * W + side * off, 150, W - 150), y = clamp((.5 - pt.y * .5) * H, H * .2, H * .78); px += (x - px) * k; py += (y - py) * k; prompt.style.transform = `translate(${px.toFixed(1)}px,${py.toFixed(1)}px) translate(${side < 0 ? '-100%' : '0'},-50%)`;
  };

  return {
    interact: { items, add(i) { i.radius ??= 1.6; items.push(i); return i; /* 存的就是传进来的这一个，remove 才删得掉 */ }, remove(i) { const k = items.indexOf(i); if (k >= 0) items.splice(k, 1); } },
    say(text, seconds) { said = text; say.textContent = words(text); say.hidden = false; sayUntil = performance.now() + (seconds || 2.2 + text.length * .16) * 1000; },
    help: () => touching ? HELP_TOUCH : scheme.id === 'pad' ? HELP_PAD.map(([h, rows]) => [h, rows.map(([k, t]) => [k.split(' ').map(padName).join(' '), t])]) : HELP,
    setMode, looked() { seen.look = true; }, set fixed(v) { fixed = v; }, get fixed() { return fixed; }, // fixed：设置里选定了一直用手柄
    use() { if (!near || (hero.action && hero.action.t < hero.action.dur)) return false; const at = place(near); if (at && hero.state === 'ground') hero.lookAt = at; actor.state = hero.state; near.action(actor); return true; },
    update(dt = .016) {
      const now = performance.now(); if (!say.hidden && now > sayUntil) say.hidden = true;
      // 选最近、又大致在镜头前方的一个；飞行和坐着时不提示
      near = null; let best = 1e9;
      if ((hero.state === 'ground' || hero.state === 'swim' || hero.state === 'dive') && !busy() && !(hero.action && hero.action.t < hero.action.dur)) {
        camera.getWorldDirection(look); const lx = look.x, ly = look.y;
        for (const i of items) { if (hero.state === 'dive' && !i.deep) continue; const at = place(i); if (!at) continue; const dx = at.x - hero.pos.x, dy = at.y - hero.pos.y, d = Math.hypot(dx, dy); if (d > i.radius || Math.abs(at.z - hero.pos.z - .7) > 2.2 || (i.when && !i.when())) continue; const score = d - .5 * (dx * lx + dy * ly) / Math.max(d, .1) - (i.first ? 9 : 0); /* first：剧情要做的事排在前面；deep：潜在水下也能做 */ if (score < best) { best = score; near = i; } }
      }
      const text = near ? (typeof near.label === 'function' ? near.label() : near.label) : busy() ? '' : hero.state === 'sit' ? '站起来' : hero.state === 'surf' && !hero.up ? '离开冲浪板' : hero.state === 'drive' && hero.speed < 2.5 ? '下车' : hero.state === 'ride' && hero.speed < 2.5 ? '下马' : '';
      if (text !== shown) { shown = text; prompt.hidden = !text; label.textContent = text; }
      const at = near ? place(near) : null; if (text) pin(at, dt); hero.lookAt = at; teach(dt); pad?.update(hero.state === 'surf' && hero.up ? 'board' : hero.state);
    },
    get near() { return near; }, get touch() { return touching; },
  };
}

// 触屏：左半边按下的地方就是摇杆中心，右半边拖动转视角、两指捏合调远近，右下角几个按钮。样式里只在触屏时显示
function makePad({ stage, body, view, tap }) {
  const R = 54, knob = el('b'), ring = el('i', { id: 'stick', hidden: true }, knob), btn = (id, text) => el('button', { id, type: 'button', textContent: text }), jump = btn('pad-jump', '跳'), fly = btn('pad-fly', '起飞'), call = btn('pad-call', '口哨'), layer = el('div', { id: 'pad' }, ring); layer.setAttribute('aria-hidden', 'true');
  stage.querySelector('canvas, .top').after(layer); stage.append(el('div', { id: 'pad-acts' }, call, fly, jump)); $('pad-acts').prepend($('prompt'));
  const api = { looked: false }, looks = new Map(); let stick = null, state = '', wet = false;
  // 摇杆 → 方向键；推到底加 Shift。body.stick 存在时再给它连续的方向，走起来不只八个方向
  const steer = (x, y) => { const m = Math.hypot(x, y), T = m > .22 ? .38 * m : 9, on = { KeyW: y < -T, KeyS: y > T, KeyA: x < -T, KeyD: x > T, ShiftLeft: m > .92 }; for (const k in on) on[k] ? body.keys.add(k) : body.keys.delete(k); if (body.stick) { body.stick.x = m > .22 ? x : 0; body.stick.y = m > .22 ? y : 0; } };
  const spread = () => { const [a, b] = [...looks.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  layer.addEventListener('pointerdown', e => {
    e.preventDefault(); layer.setPointerCapture(e.pointerId);
    if (!stick && e.clientX < innerWidth * .45) { stick = { id: e.pointerId, x: e.clientX, y: e.clientY }; ring.hidden = false; ring.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; knob.style.transform = ''; } else looks.set(e.pointerId, { x: e.clientX, y: e.clientY });
  });
  layer.addEventListener('pointermove', e => {
    if (stick?.id === e.pointerId) { let x = (e.clientX - stick.x) / R, y = (e.clientY - stick.y) / R; const m = Math.max(1, Math.hypot(x, y)); x /= m; y /= m; knob.style.transform = `translate(${x * R}px,${y * R}px)`; steer(x, y); return; }
    const l = looks.get(e.pointerId); if (!l) return; const two = looks.size > 1, d0 = two && spread(), dx = e.clientX - l.x, dy = e.clientY - l.y; l.x = e.clientX; l.y = e.clientY;
    if (two) view.zoom(clamp(d0 / Math.max(spread(), 20), .8, 1.25)); else { view.turn(dx * .0058, dy * .0050); api.looked = true; }
  });
  const lift = e => { if (stick?.id === e.pointerId) { stick = null; ring.hidden = true; steer(0, 0); } looks.delete(e.pointerId); }; for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) layer.addEventListener(k, lift);
  // 按住“跳”＝按住空格：跳得更高，飞行时持续振翅
  jump.addEventListener('pointerdown', e => { e.preventDefault(); jump.setPointerCapture(e.pointerId); body.keys.add('Space'); body.press('Space'); }); for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) jump.addEventListener(k, () => body.keys.delete('Space'));
  // 在水里这个按钮管下潜：按住往下，松开就停
  fly.addEventListener('pointerdown', e => { e.preventDefault(); if (wet) { fly.setPointerCapture(e.pointerId); body.keys.add('KeyC'); } else body.press('KeyF'); }); for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) fly.addEventListener(k, () => body.keys.delete('KeyC')); call.addEventListener('pointerdown', e => { e.preventDefault(); if (state === 'air') body.press('KeyC'); else tap('KeyQ'); });
  for (const n of [layer, $('pad-acts')]) n.addEventListener('contextmenu', e => e.preventDefault());
  api.update = s => { if (s === state) return; state = s; const up = s === 'fly'; wet = s === 'swim' || s === 'dive' || s === 'surf' || s === 'board'; jump.textContent = up ? '振翅' : s === 'dive' ? '上浮' : s === 'surf' ? '站起' : s === 'board' ? '起跳' : s === 'drive' ? '手刹' : '跳'; fly.textContent = up ? '收翼' : s === 'board' ? '蹲低' : wet ? '下潜' : s === 'drive' ? '车灯' : '起飞'; call.hidden = up || wet || (s === 'air' && !body.canOpen); call.textContent = s === 'air' ? '撑伞' : '口哨'; };
  return api;
}
