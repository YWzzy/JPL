// 按键的名字：现在用的是键盘、触屏还是手柄，画面上的提示就写哪一种。各处的文案都按键盘写，用手柄时在这里换成手柄上对应的键。
// PAD：键盘上的键 → 手柄上的键（按 Xbox 的叫法）。改键位要和 gamepad.js 的 GAME 一起改。
const PAD = { 空格: 'A', C: 'B', E: 'X', F: 'Y', Q: 'LB', Shift: 'RB', V: 'R3', G: '十字键左', P: '十字键右', T: 'View', O: 'Menu', Esc: 'Menu', W: 'RT', S: 'LT', 鼠标: '右摇杆' };
// 几种手柄同一个位置上印的字不一样
const PRINT = {
  xbox: { View: '视图键', Menu: '菜单键' },
  ps: { A: '✕', B: '○', X: '□', Y: '△', LB: 'L1', RB: 'R1', LT: 'L2', RT: 'R2', View: '创建键', Menu: '选项键' },
  switch: { A: 'B', B: 'A', X: 'Y', Y: 'X', LB: 'L', RB: 'R', LT: 'ZL', RT: 'ZR', View: '－', Menu: '＋' },
};
export const BRANDS = { xbox: 'Xbox 手柄', ps: 'PlayStation 手柄', switch: 'Switch 手柄' };
export const scheme = { id: 'keys', brand: 'xbox' };
export const brandOf = id => /054c|playstation|dualshock|dualsense|wireless controller/i.test(id) && !/xbox/i.test(id) ? 'ps' : /057e|nintendo|pro controller|joy-con/i.test(id) ? 'switch' : 'xbox';
export const padName = k => PRINT[scheme.brand][k] || k;

// 按键帽。pad：手柄上是哪个键，不写就按 PAD 换；手柄上没有的键不显示；key 写空的只在用手柄时出现
const paint = k => { const on = scheme.id === 'pad', to = k.dataset.pad; k.textContent = on && to ? padName(to) : k.dataset.key; k.hidden = on ? !to : !k.dataset.key; return k; };
export const cap = (key, pad = PAD[key] || '') => { const k = document.createElement('kbd'); k.dataset.key = key; k.dataset.pad = pad; return paint(k); };
export function setScheme(id, brand = scheme.brand) { scheme.id = id; scheme.brand = brand; for (const k of document.querySelectorAll('kbd[data-key]')) paint(k); }

// 一整句话里的键名。先换成句的说法，再换单个的键；汉字和字母之间留一个空格
const PHRASES = [[/按方向键|按 ?W A S D/g, '推左摇杆'], [/方向键|W A S D ?|(?<![A-Z] )A D ?/g, '左摇杆'], [/按 W ?/g, '往前推左摇杆'], [/鼠标/g, '右摇杆'], [/滚轮/g, '十字键上']];
const KEY = /空格|Shift|Esc|(?<![A-Za-z0-9])[A-Z](?![A-Za-z0-9])/g;
export function words(text) {
  if (scheme.id !== 'pad') return text;
  // 先占位再写回：换上去的“A”“X”不会被当成键盘的键再换一次
  const put = [], keep = s => `\u0001${put.push(s) - 1}\u0002`; let t = text;
  for (const [from, to] of PHRASES) t = t.replace(from, () => keep(to));
  t = t.replace(KEY, k => PAD[k] ? keep(` ${padName(PAD[k])} `) : k);
  return t.replace(/\u0001(\d+)\u0002/g, (_, i) => put[i]).replace(/ {2,}/g, ' ').replace(/ ?([，。；、：！？”）]) ?/g, '$1').trim();
}
