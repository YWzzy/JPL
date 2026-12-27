import { MOODS } from './light.js';
import { cap, scheme, words } from './keys.js';

// 设置页：时段天气、地点、声音画面、操作、六封信，都收在这一处。右上角只留一个「设置」按钮；快捷键照旧，T / H / J 直接翻到对应那一页。
// 页面开着时主角原地不动，天色、雪、水照常变，改了马上看得见。声音、画面、操作的选择记在浏览器里。
const KEEP = 'windbay-settings', DEFAULTS = { sound: true, volume: 1, music: 1, sharp: 'auto', time: 'flow', year: 'auto', sense: 1, flip: false, eye: 'third', venue: 'yamanaka', nightly: true, weather: 'auto', pace: 'flow', brolly: true, input: 'auto', padSense: 1, rumble: true };
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); for (const [k, v] of Object.entries(props.attr || {})) e.setAttribute(k, v); e.append(...kids.filter(k => k !== null && k !== undefined)); return e; };
export function loadPrefs() { let kept = {}; try { kept = JSON.parse(localStorage.getItem(KEEP)) || {}; } catch { /* 读不出来就用默认的 */ } return Object.fromEntries(Object.entries(DEFAULTS).map(([k, v]) => [k, typeof kept[k] === typeof v ? kept[k] : v])); }

// 桌面版（Windows版/preload.js）才有：窗口全屏、退出。网页里没有这个对象，相应的按钮就不出现
const desk = globalThis.windbay;
export const quitButton = props => { const text = el('span', { textContent: '退出游戏' }), b = el('button', { type: 'button', ...props }, text, ...(props ? [cap('', 'B')] : [])); let sure = 0; b.onclick = () => { if (sure) { desk.quit(); return; } text.textContent = '再按一次退出'; sure = setTimeout(() => { sure = 0; text.textContent = '退出游戏'; }, 3000); }; return b; };

// act：入口页给的动作。{ prefs, apply(键), mood(id), moodNow(), weatherNow(), spots, visit, birth(), setBirth, shoot, book(), restart(), help(), focus() }
export function createSettings({ stage, act }) {
  const { prefs } = act, save = () => { try { localStorage.setItem(KEEP, JSON.stringify(prefs)); } catch { /* 不让存就只管这一次 */ } }, set = (k, v) => { prefs[k] = v; save(); act.apply(k); };
  const kbd = (...keys) => el('span', { className: 'keys' }, ...keys.map(k => cap(k))), row = (name, control, note) => el('div', { className: 'row' }, el('div', { className: 'name' }, name, note ? el('small', { textContent: words(note) }) : null), control);
  const choose = (label, list, now, pick) => { const g = el('div', { className: 'choose', attr: { role: 'group', 'aria-label': label } }), sync = () => [...g.children].forEach((b, i) => b.setAttribute('aria-pressed', String(list[i][0] === now()))); g.append(...list.map(([id, name, title]) => el('button', { type: 'button', textContent: name, title: title || '', onclick: () => { pick(id); sync(); } }))); sync(); return g; };
  const toggle = (label, k) => { const b = el('button', { type: 'button', className: 'switch', attr: { role: 'switch', 'aria-label': label } }), sync = () => b.setAttribute('aria-checked', String(prefs[k])); b.onclick = () => { set(k, !prefs[k]); sync(); }; sync(); return b; };
  const slider = (label, k, min, max, step) => { const out = el('output'), i = el('input', { type: 'range', min, max, step, attr: { 'aria-label': label } }), show = () => { out.textContent = Math.round(prefs[k] * 100) + '%'; i.style.setProperty('--at', (prefs[k] - min) / (max - min) * 100 + '%'); }; i.value = prefs[k]; i.oninput = () => { set(k, +i.value); show(); }; show(); return el('div', { className: 'slide' }, i, out); };

  // —— 各页 ——
  const sky = () => {
    const css = c => c.getStyle(), card = id => { const m = MOODS[id], b = el('button', { type: 'button', className: 'sky', onclick: () => act.mood(id), attr: { 'data-id': id, 'aria-pressed': String(act.moodNow() === id) } }, el('i'), el('span', { textContent: m.name })); b.firstChild.style.background = `linear-gradient(${css(m.top)}, ${css(m.mid2)} 55%, ${css(m.low)})`; return b; };
    return [el('h3', { textContent: '时段' }, kbd('1', '–', '5')), el('div', { className: 'skies' }, ...['dawn', 'day', 'dusk', 'blue', 'night'].map(card)), row('时间', choose('时间', [['slow', '慢'], ['flow', '正常'], ['fast', '快'], ['hold', '停住']], () => prefs.time, v => set('time', v)), '正常大约二十分钟一昼夜' + (scheme.id === 'pad' ? '' : '；按 0 停住或继续')),
      el('h3', { textContent: '季节' }, kbd('9')), choose('季节', [['auto', '自动', '每过一夜换一季'], ['spring', '春'], ['summer', '夏'], ['autumn', '秋'], ['winter', '冬']], () => prefs.year, v => set('year', v)), prefs.year === 'auto' ? el('p', { className: 'note', textContent: `现在是${{ spring: '春', summer: '夏', autumn: '秋', winter: '冬' }[act.seasonNow()]}天，每过一夜换一季。` }) : null,
      el('h3', { textContent: '天气' }, kbd('6', '7', '8', '-', '=')), choose('天气', [['auto', '自动', '晴、雨、大风自己换，冬天下雪'], ['clear', '晴天'], ['rain', '雨天'], ['wind', '大风'], ['snow', '下雪'], ['after', '雪停']], () => prefs.weather, v => { set('weather', v); show('sky'); }), el('p', { className: 'note', textContent: prefs.weather === 'auto' ? `现在是${{ clear: '晴天', rain: '雨天', wind: '大风天', snow: '下雪天', after: '雪停了的天' }[act.weatherNow()]}，过一阵会自己变。` : { clear: '一直是晴天。', rain: '一直下雨。路面慢慢积水，雨停以后再慢慢干。', wind: '一直刮大风。飞起来顺风快、逆风慢。', snow: '一直下雪。雪会慢慢积起来。', after: '雪停了，积雪留在地上。' }[prefs.weather] }),
      prefs.weather === 'auto' ? row('多久变一次', choose('多久变一次', [['slow', '少变'], ['flow', '正常'], ['fast', '多变']], () => prefs.pace, v => set('pace', v)), '正常大约三到六分钟；时间走得快，天气也变得快') : null];
  };
  const places = () => [el('h3', { textContent: '去别的地方' }, kbd('T')), el('div', { className: 'spots' }, ...act.spots.flatMap((to, i) => { const on = act.birth() === to, pin = el('button', { type: 'button', className: 'pin', textContent: on ? '出生地' : '设为出生地', title: on ? '按 R 回到这里' : '以后从这里开始，按 R 也回到这里', onclick: () => { act.setBirth(to); show('places'); }, attr: { 'aria-pressed': String(on) } }); return [to.area && to.area !== act.spots[i - 1]?.area ? el('h4', { textContent: to.area }) : null, el('div', { className: 'spot' + (on ? ' birth' : '') }, el('button', { type: 'button', onclick: () => { close(); act.visit(to); } }, to.name, el('small', { textContent: to.note })), pin)].filter(Boolean); })), ...(act.credit ? [el('p', { className: 'note', textContent: '富士山周边的地理数据：' + act.credit + '。' })] : [])];
  const media = () => {
    const full = el('button', { type: 'button', textContent: (desk ? desk.isFull() : document.fullscreenElement) ? '退出全屏' : '进入全屏', onclick: async () => { if (desk) { desk.fullscreen(); return; } try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); } catch { /* 浏览器不允许全屏时忽略 */ } } });
    return [el('h3', { textContent: '声音' }, kbd('M')), row('开启声音', toggle('开启声音', 'sound')), row('总音量', slider('总音量', 'volume', 0, 1.2, .05)), row('音乐', slider('音乐', 'music', 0, 1.6, .05), '只调曲子，不影响风声和水声'),
      el('h3', { textContent: '画面' }), row('清晰度', choose('清晰度', [['auto', '自动'], ['low', '流畅'], ['high', '清晰']], () => prefs.sharp, v => set('sharp', v)), '自动会按这台电脑的帧率调'), document.fullscreenEnabled ? row('全屏', full, desk ? 'F11 也行' : '') : null, row('拍一张照片', el('button', { type: 'button', textContent: '拍照', onclick: () => { close(); act.shoot(); } }), (desk ? '存到「图片」里的「风过青湾」文件夹' : '存成图片') + '，不带界面；随时按 P 也行')];
  };
  const fire = () => {
    const h = act.hanabi?.(); if (!h) return [el('p', { className: 'note', textContent: '花火大会没有载入，刷新页面可以补上。' })];
    const run = el('button', { type: 'button', textContent: h.on ? '停下来' : '去看花火', onclick: () => { if (h.on) { h.stop(); show('hanabi'); } else { close(); h.go(); } } });
    return [el('h3', { textContent: '花火大会' }, kbd('G')), row(h.on ? `正在放：${h.act || '开场'}` : '整场', run, `七幕，大约${['零', '一', '两', '三', '四', '五'][Math.round(h.PROGRAM.reduce((s, p) => s + p.len, 0) / 60)]}分半钟；会直接到会场，天也会黑下来`),
      el('h3', { textContent: '会场' }), choose('会场', h.venues.map(v => [v.id, v.name, v.note]), () => h.venue.id, id => { set('venue', id); show('hanabi'); }), el('p', { className: 'note', textContent: h.venue.note + '。摊位和灯笼会跟着搬过去。' }),
      el('h3', { textContent: '从哪一幕看起' }), choose('从哪一幕看起', h.PROGRAM.map((p, i) => [i, p.name, p.say]), () => h.on ? h.PROGRAM.findIndex(p => p.name === h.act) : -1, i => { close(); h.go(i); }),
      row('每晚自动放', toggle('每晚自动放', 'nightly'), '天黑以后，离会场三公里以内会自己开始')];
  };
  const control = () => [el('h3', { textContent: '操作方式' }), row('用什么操作', choose('用什么操作', [['auto', '自动', '最后碰的是哪个就用哪个'], ['keys', '键盘鼠标', '不理会手柄'], ['pad', '手柄', '提示一直写手柄的键']], () => prefs.input, v => { set('input', v); show('control'); }), act.pad() ? `已连上 ${act.pad()}` : '没有检测到手柄。插上或配对好以后，按一下手柄上的任意键'),
    ...(act.pad() || prefs.input === 'pad' ? [row('手柄视角灵敏度', slider('手柄视角灵敏度', 'padSense', .3, 2, .05)), row('手柄震动', toggle('手柄震动', 'rumble'), '撞车、重重落地、摔进水里时震一下')] : []),
    el('h3', { textContent: '视角' }), row('第几视角', choose('第几视角', [['third', '第三视角', '镜头跟在身后'], ['first', '第一视角', '从主角的眼睛看出去']], () => prefs.eye, v => set('eye', v)), '随时按 V 切换；滚轮推到最近也会进第一视角'), row('鼠标灵敏度', slider('鼠标灵敏度', 'sense', .3, 2, .05)), row('上下反转', toggle('上下反转', 'flip')), row('下雨时自动撑伞', toggle('下雨时自动撑伞', 'brolly'), '走路和站着时撑开；飞起来、进屋、手里有东西时收起'), el('h3', { textContent: '怎么操作' }, kbd('H')),
    el('div', { className: 'help' }, ...act.help().map(([h, rows]) => el('section', {}, el('h4', { textContent: h }), el('dl', {}, ...rows.flatMap(([k, t]) => [el('dt', {}, ...k.split(' ').map(q => el('kbd', { textContent: q }))), el('dd', { textContent: t })])))))];
  const letters = () => {
    const b = act.book(); if (!b) return [el('p', { className: 'note', textContent: '信没有载入，刷新页面可以补上。' })];
    const ask = el('div', { className: 'again' }), idle = () => ask.replaceChildren(el('button', { type: 'button', textContent: '从第一封重新开始', onclick: () => { ask.replaceChildren(el('span', { textContent: '读过的信会重新封上，确定吗？' }), el('button', { type: 'button', textContent: '重新开始', onclick: () => { act.restart(); show('letters'); } }), el('button', { type: 'button', textContent: '算了', onclick: idle })); ask.children[2].focus(); } })); idle();
    return [el('h3', { textContent: '六封信' }, kbd('J')), el('p', { className: 'now', textContent: b.now }), ...b.read.map(l => el('article', { className: 'mail' }, el('h4', { textContent: l.name }), ...l.lines.map(t => el('p', { textContent: t })))), b.replies.length ? el('article', { className: 'mail reply' }, el('h4', { textContent: `海里捡到的回信（${b.replies.length} / ${b.bottles}）` }), ...b.replies.map(t => el('p', { textContent: t }))) : null, b.read.length ? ask : null];
  };
  const TABS = [['sky', '时段和天气', sky], ['places', '地点', places], ['hanabi', '花火', fire], ['media', '声音和画面', media], ['control', '操作', control], ['letters', '六封信', letters]];

  // —— 外框 ——
  const body = el('div', { className: 'page', tabIndex: -1, attr: { role: 'tabpanel' } }), tabs = TABS.map(([id, name]) => el('button', { type: 'button', textContent: name, onclick: () => show(id), attr: { role: 'tab', id: 'tab-' + id, 'aria-controls': 'set-page' } })), nav = el('nav', { attr: { role: 'tablist', 'aria-label': '设置分类' } }, ...tabs), shut = el('button', { type: 'button', className: 'shut', onclick: () => close() }, '返回', cap('Esc', 'B'));
  const box = el('dialog', { id: 'settings', attr: { 'aria-labelledby': 'set-title' } }, el('header', {}, el('h2', { id: 'set-title', textContent: '设置' }), desk ? el('div', { className: 'ends' }, quitButton(), shut) : shut), nav, body); body.id = 'set-page'; stage.append(box);
  let tab = 'sky', locked = false;
  const show = id => { const top = id === tab ? body.scrollTop : 0; tab = id; tabs.forEach((b, i) => { const on = TABS[i][0] === id; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; }); body.setAttribute('aria-labelledby', 'tab-' + id); body.replaceChildren(...TABS.find(t => t[0] === id)[2]().filter(Boolean)); body.scrollTop = top; };
  const open = (id = tab) => { show(id); if (box.open) { tabs.find(b => b.tabIndex === 0).focus(); return; } locked = !!document.pointerLockElement; document.exitPointerLock?.(); stage.classList.add('paused'); box.showModal(); tabs.find(b => b.tabIndex === 0).focus(); };
  const close = () => { if (!box.open) return; box.close(); };
  box.addEventListener('close', () => { stage.classList.remove('paused'); act.focus(locked); locked = false; });
  box.addEventListener('pointerdown', e => { if (e.target !== box) return; const r = box.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) close(); }); // 点到外面的风景就回去
  nav.addEventListener('keydown', e => { const k = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (!k) return; e.preventDefault(); const i = (tabs.indexOf(document.activeElement) + k + tabs.length) % tabs.length; show(TABS[i][0]); tabs[i].focus(); });
  const refit = () => { if (box.open && tab === 'media') show('media'); }; document.addEventListener('fullscreenchange', refit); desk?.onFullscreen(refit);
  return {
    open, close, get isOpen() { return box.open; }, get tab() { return tab; }, set,
    toggle(id) { if (box.open && (id === undefined || tab === id)) close(); else open(id); },
    // 时段、天气、剧情从别处变了：开着就跟着刷新
    sync(id) { if (box.open && tab === id) show(id); },
  };
}
