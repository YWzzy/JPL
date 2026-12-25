import * as THREE from 'three';
import { bindWind, windGLSL } from '../wind.js';

// 漫游页全场共用的一份光：太阳方向、亮/中/暗三档倍率、空气透视、实时投影。
// 所有材质都读这里的 uniform，换时段时整个世界一起变。数值沿用 scripts/m4_kit.py 的 paint_light。
const lin = hex => new THREE.Color(hex);
const v3 = (...a) => new THREE.Vector3(...a);
const dirOf = (az, el) => { const a = az * Math.PI / 180, e = el * Math.PI / 180; return v3(Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)); };

// 方位角 225° = 太阳在西南（与 Blender 工程一致）。倍率乘在固有色上（线性）。
export const MOODS = {
  day: { name: '晴昼', sun: dirOf(225, 42.76), light: v3(1.17, 1.11, .96), mid: v3(.88, .85, .77), shade: v3(.33, .43, .57), bounce: v3(.44, .50, .40), mist: 0,
    haze: lin('#C3DEEC'), hazeSun: lin('#F1EDDA'), hazeK: 1 / 6000, top: lin('#0A6FB4'), mid2: lin('#3C9FD3'), low: lin('#BCE0EC'),
    cloudLit: lin('#FFFCF2'), cloudMid: lin('#DCE8EF'), cloudDark: lin('#9DB8CF'), night: 0, cross: 0, sunCol: lin('#FFF6DC') },
  dawn: { name: '晨光', sun: dirOf(158, 20), light: v3(1.25, 1.12, .92), mid: v3(.92, .88, .83), shade: v3(.40, .49, .66), bounce: v3(.50, .53, .48), mist: .80,
    haze: lin('#DFE9EC'), hazeSun: lin('#FFEBCB'), hazeK: 1 / 5200, top: lin('#4C9BCB'), mid2: lin('#A6D3E0'), low: lin('#FCEBD3'),
    cloudLit: lin('#FFF5E3'), cloudMid: lin('#F3E0DA'), cloudDark: lin('#AEBBD3'), night: 0, cross: .10, sunCol: lin('#FFE9BE') },
  dusk: { name: '黄昏', sun: dirOf(222, 13.5), light: v3(1.42, 1.02, .55), mid: v3(1.0, .74, .54), shade: v3(.32, .35, .57), bounce: v3(.50, .40, .40), mist: .22,
    haze: lin('#F0C39C'), hazeSun: lin('#FFD07C'), hazeK: 1 / 5200, top: lin('#5F93CE'), mid2: lin('#F6BC92'), low: lin('#FFD98C'),
    cloudLit: lin('#FFE7B4'), cloudMid: lin('#F8B587'), cloudDark: lin('#9682AE'), night: .25, cross: .48, sunCol: lin('#FFB45C') },
  // 蓝调时刻：太阳刚落到地平线下，天边留一线橙，天顶已经发蓝；地面是蓝紫的，窗灯和车灯都亮了
  blue: { name: '蓝调', sun: dirOf(222, 5.5), light: v3(.74, .66, .82), mid: v3(.46, .45, .68), shade: v3(.205, .225, .435), bounce: v3(.26, .25, .40), mist: .16,
    haze: lin('#8C86B4'), hazeSun: lin('#F0A47C'), hazeK: 1 / 6200, top: lin('#27407E'), mid2: lin('#7E7DB8'), low: lin('#EBAF97'),
    cloudLit: lin('#E9B7B4'), cloudMid: lin('#A58FBE'), cloudDark: lin('#565C93'), night: .52, cross: .10, sunCol: lin('#FFB07C') },
  night: { name: '月夜', sun: dirOf(118, 47), light: v3(.38, .50, .76), mid: v3(.21, .30, .52), shade: v3(.075, .12, .255), bounce: v3(.08, .125, .25), mist: .30,
    haze: lin('#284872'), hazeSun: lin('#5F83B5'), hazeK: 1 / 5200, top: lin('#081A3C'), mid2: lin('#15376A'), low: lin('#35608F'),
    cloudLit: lin('#8FA9CF'), cloudMid: lin('#4D6A99'), cloudDark: lin('#223A66'), night: 1, cross: 0, sunCol: lin('#E8EEFF') },
};

const U = m => ({
  wbSunDir: { value: m.sun.clone() }, wbLight: { value: m.light.clone() }, wbMid: { value: m.mid.clone() }, wbShade: { value: m.shade.clone() }, wbBounce: { value: m.bounce.clone() },
  wbHazeCol: { value: m.haze.clone() }, wbHazeSun: { value: m.hazeSun.clone() }, wbHazeK: { value: m.hazeK }, wbNight: { value: m.night }, wbCross: { value: m.cross }, // wbCross：调色时把多少绿匀给红，低太阳下草坡才会泛金
  wbMist: { value: m.mist }, // 贴着河谷的薄雾：清晨最浓，正午没有
  wbSkyTop: { value: m.top.clone() }, wbSkyMid: { value: m.mid2.clone() }, wbSkyLow: { value: m.low.clone() }, wbSunCol: { value: m.sunCol.clone() },
  wbCloudLit: { value: m.cloudLit.clone() }, wbCloudMid: { value: m.cloudMid.clone() }, wbCloudDark: { value: m.cloudDark.clone() },
});
export const light = {
  ...U(MOODS.day),
  // 两级投影：近处一张细的，外面一张粗的；wbShadowOn 在第一帧投影画好之前为 0
  wbShadowN: { value: null }, wbShadowF: { value: null }, wbShadowMN: { value: new THREE.Matrix4() }, wbShadowMF: { value: new THREE.Matrix4() },
  wbShadowPx: { value: new THREE.Vector2(1 / 2048, 1 / 4096) }, wbShadowOn: { value: 0 },
  // 灯火：离主角最近的几盏灯（xyz 位置，w 亮度×开关），把周围照暖。每帧由 stepLamps 选出来
  wbLamps: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, -1e4, 0)) }, wbLampOn: { value: 0 },
  // 季节：春、夏、秋、冬各占几分，换季时此消彼长
  wbYear: { value: new THREE.Vector4(1, 0, 0, 0) },
  // 天气：x 积了多厚的雪 0–1，y 正下得多大 0–1，z 头顶遮挡图能不能用。由 weather.js 设
  wbSnow: { value: new THREE.Vector4(0, 0, 0, 0) }, wbSkyMap: { value: null }, wbSkyM: { value: new THREE.Matrix4() },
  // 雨：x 地面多湿，y 正下得多大，z 低洼处积了多少水，w 闪电那一下。由 weather.js 设，着色在下面「湿地和积水」
  wbRain: { value: new THREE.Vector4(0, 0, 0, 0) },
  // 积水里的倒影：镜面是哪个平面（朝上的方向 xyz、到原点的距离 w），xyz 全为 0 就是没有。镜面顺着街的坡走。画倒影那一趟要换成空图，不能边画边读。由 water.js 设
  wbPoolMap: { value: null }, wbPoolMat: { value: new THREE.Matrix4() }, wbPoolAt: { value: new THREE.Vector4(0, 0, 0, 0) },
  // 脚印和车辙：近处一张细的（28 米见方），远处一张粗的（224 米）。xy 中心，z 脚下的高度，w 开关。由 tracks.js 画
  wbTrkN: { value: null }, wbTrkF: { value: null }, wbTrkAt: { value: new THREE.Vector4(0, 0, 0, 0) },
  // 花火：xyz 爆开的位置，w 多亮；颜色；正在放的时候 wbShow 是 1。由 hanabi.js 设
  wbFire: { value: new THREE.Vector4(0, 0, 0, 0) }, wbFireCol: { value: new THREE.Vector3(1, 1, 1) }, wbShow: { value: 0 },
  wbDive: { value: new THREE.Vector4(0, 0, 0, 0) }, // 镜头潜到水下时：x 水面高度，y 1，z 淡水 1 / 海水 0。由 deep.js 设
};
// 登记一盏灯。level() 返回 0–1 的亮度，缺省随夜色点亮；reach 照多远（米）
const lamps = []; let murk = 0; // murk：雨天把天色压暗了多少。窗户里会亮灯，但白天的路灯不跟着照出一圈黄
export function addLamp({ pos, reach = 7, level = () => light.wbNight.value - murk }) { const l = { pos, reach, level, d: 0, v: 0 }; lamps.push(l); return l; }
export function dropLamp(l) { const i = lamps.indexOf(l); if (i >= 0) lamps.splice(i, 1); }
export function stepLamps(near) {
  let any = 0; for (const l of lamps) { l.v = l.level(); l.d = l.v > .01 ? l.pos.distanceToSquared(near) : 1e12; }
  lamps.sort((a, b) => a.d - b.d);
  light.wbLamps.value.forEach((u, i) => { const l = lamps[i]; if (l && l.d < 1e11) { u.set(l.pos.x, l.pos.y, l.pos.z, l.v * l.reach * Math.min(1, Math.max(0, (360 - Math.sqrt(l.d)) / 120))); any = 1; /* 隔得很远就不照地面了，免得夜里从天上看是一块黄斑 */ } else u.w = 0; }); light.wbLampOn.value = any;
}
export const bindLight = uniforms => Object.assign(bindWind(uniforms), light);

const PAIR = { wbSunDir: 'sun', wbLight: 'light', wbMid: 'mid', wbShade: 'shade', wbBounce: 'bounce', wbHazeCol: 'haze', wbHazeSun: 'hazeSun', wbSkyTop: 'top', wbSkyMid: 'mid2', wbSkyLow: 'low', wbSunCol: 'sunCol', wbCloudLit: 'cloudLit', wbCloudMid: 'cloudMid', wbCloudDark: 'cloudDark' };
let from = null, mix = 1, span = 1, fell = -1; const NUM = { k: ['wbHazeK', 'hazeK'], n: ['wbNight', 'night'], c: ['wbCross', 'cross'], m: ['wbMist', 'mist'] };
const cur = { ...Object.fromEntries(Object.entries(PAIR).map(([k, m]) => [k, MOODS.day[m].clone()])), ...Object.fromEntries(Object.entries(NUM).map(([k, [, m]]) => [k, MOODS.day[m]])) };
export const mood = { id: 'day' };

// —— 一天 ——
// 时间自己往前走。DIAL：几点最像哪个时段，两个时刻之间连续过渡；STARTS：几点算进入哪个时段；AT：直接切到某时段时拨到几点。
// 太阳上午在东边升起、过正南、傍晚落到西南；月亮另走一条路。日月交接的那一刻天地几乎没有影子，光从哪边来换过去看不出来。
const DIAL = [[0, 'night'], [4.0, 'night'], [5.9, 'dawn'], [7.2, 'dawn'], [9.8, 'day'], [15.6, 'day'], [17.2, 'dusk'], [17.8, 'dusk'], [18.7, 'blue'], [19.2, 'blue'], [20.6, 'night'], [24, 'night']];
const STARTS = [[4.9, 'dawn'], [8.4, 'day'], [16.4, 'dusk'], [18.3, 'blue'], [19.8, 'night']], AT = { dawn: 6.4, day: 14.2, dusk: 17.5, blue: 18.95, night: 22.5 }, SWAP = [4.75, 19.6];
const SUN = [[4.75, 6, 4.5], [5.6, -3, 9], [6.4, -13, 18], [8.5, -40, 36], [11, -76, 52], [12.4, -98, 55], [14.2, -135, 42.76], [17.5, -138, 13.5], [18.95, -138, 5.5], [19.6, -139, 4.5]], MOON = [[19.6, 96, 20], [22.5, 118, 47], [26, 130, 50], [28.75, 150, 24]];
const trace = (path, h) => { let i = 0; while (i < path.length - 2 && h > path[i + 1][0]) i++; const [h0, a0, e0] = path[i], [h1, a1, e1] = path[i + 1], t = clamp01((h - h0) / (h1 - h0)); return [a0 + (a1 - a0) * t, e0 + (e1 - e0) * t]; }, clamp01 = v => Math.min(1, Math.max(0, v)), ease = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
// hour 几点；hold 停住；speed 快慢（1：白天一小时约合一分钟，夜里走得快些，一昼夜二十分钟左右）；day 过了几天；tell(id) 自然走进下一个时段时通知入口页
export const clock = { hour: AT.day, hold: false, speed: 1, day: 0, tell: null };
const moodAt = h => { let id = 'night'; for (const [t, k] of STARTS) if (h >= t) id = k; return id; }, aim = v3(), now = { ...Object.fromEntries(Object.entries(PAIR).map(([k, m]) => [k, MOODS.day[m].clone()])) };
// 这一刻的天光：写进 now
function readDial(h) {
  let i = 0; while (h > DIAL[i + 1][0]) i++; const [h0, a] = DIAL[i], [h1, b] = DIAL[i + 1], A = MOODS[a], B = MOODS[b], t = a === b ? 0 : ease(h0, h1, h);
  for (const [k, m] of Object.entries(PAIR)) if (k !== 'wbSunDir') now[k].copy(A[m]).lerp(B[m], t); for (const [k, [, m]] of Object.entries(NUM)) now[k] = A[m] + (B[m] - A[m]) * t;
  const moon = h < SWAP[0] || h >= SWAP[1], [az, el] = moon ? trace(MOON, h < 12 ? h + 24 : h) : trace(SUN, h), Y = light.wbYear.value, noon = moon ? 1 : 1 + ease(14, 40, el) * (.14 * Y.y - .06 * Y.z - .22 * Y.w); aim.copy(dirOf(az, el * noon));
  const flat = Math.max(...SWAP.map(q => 1 - ease(.12, .62, Math.abs(h - q)))); if (flat > 0) { const m = now.wbMid; now.wbLight.lerp(m, flat); now.wbShade.lerp(tmpV.copy(m).multiplyScalar(.80), flat * .92); } now.f = flat;
}
const tmpV = v3();
// 换时段：拨到那个钟点，seconds 秒内渐变过去，然后时间照常往前走
export function setMood(id, seconds = 0) {
  if (!MOODS[id]) throw new Error('没有这个时段：' + id);
  from = Object.fromEntries(Object.entries(cur).map(([k, v]) => [k, v.clone ? v.clone() : v]));
  clock.hour = AT[id]; mix = 0; span = Math.max(seconds, 1e-3); mood.id = id; stepMood(seconds ? 0 : 1);
}

// —— 一年 ——
// 每过一夜换一季（auto）；也可以指定停在哪一季。颜色在着色器里一片片地换（wbGrassYear、wbLeafYear），不是整片一起褪
export const SEASONS = { spring: { name: '春' }, summer: { name: '夏' }, autumn: { name: '秋' }, winter: { name: '冬' } }, season = { id: 'spring', auto: true, tell: null };
const ORDER = Object.keys(SEASONS), yFrom = new THREE.Vector4(1, 0, 0, 0), yTo = new THREE.Vector4(1, 0, 0, 0); let yMix = 1, ySpan = 1, yDay = 0;
export function setSeason(id, seconds = 0) { const i = ORDER.indexOf(id); if (i < 0) throw new Error('没有这个季节：' + id); season.id = id; yDay = clock.day; yFrom.copy(light.wbYear.value); yTo.set(+(i === 0), +(i === 1), +(i === 2), +(i === 3)); yMix = seconds ? 0 : 1; ySpan = Math.max(seconds, 1e-3); if (!seconds) light.wbYear.value.copy(yTo); fell = -1; season.tell?.(id); }
function stepYear(dt) {
  if (season.auto && clock.day > yDay && clock.hour > 1.2 && clock.hour < 12) setSeason(ORDER[(ORDER.indexOf(season.id) + 1) % 4], 55 / Math.max(clock.speed, .5)); // 后半夜开始变，天亮时已经换了颜色
  if (yMix < 1) { yMix = Math.min(1, yMix + dt / ySpan); light.wbYear.value.lerpVectors(yFrom, yTo, yMix); }
}
// 四季的天光：夏天天更蓝影子更实，秋天偏金，冬天清冷透亮
const TONE = { wbLight: [[1.02, 1.02, .97], [1.05, 1.0, .90], [.97, .99, 1.05]], wbMid: [[1.0, 1.01, .98], [1.03, 1.0, .93], [.98, 1.0, 1.05]], wbShade: [[.94, 1.0, 1.02], [1.02, .99, .96], [1.0, 1.04, 1.10]], wbHazeCol: [[.97, 1.0, 1.02], [1.05, 1.0, .93], [1.0, 1.01, 1.03]], wbHazeSun: [[1, 1, 1], [1.03, .99, .90], [.99, 1.0, 1.04]], wbSkyTop: [[.80, .92, 1.03], [.98, .97, .98], [1.10, 1.06, 1.0]], wbSkyMid: [[.88, .97, 1.03], [1.05, 1.0, .95], [1.08, 1.04, 1.0]], wbSkyLow: [[.98, 1.0, 1.01], [1.05, 1.0, .92], [1.01, 1.01, 1.02]] };
function yearTone(k, v) { const T = TONE[k], Y = light.wbYear.value; if (!T || Y.x > .999) return; const g = i => 1 + (T[0][i] - 1) * Y.y + (T[1][i] - 1) * Y.z + (T[2][i] - 1) * Y.w; if (v.isColor) v.setRGB(v.r * g(0), v.g * g(1), v.b * g(2)); else v.set(v.x * g(0), v.y * g(1), v.z * g(2)); }
// 下雪的天：日光变软变淡，暗部被满天的云和满地的雪照亮，颜色往青灰里收；时段原来的冷暖还留着几分
const grey = (c, k, tint, gain, luma = c.isColor ? c.r * .2126 + c.g * .7152 + c.b * .0722 : c.x * .2126 + c.y * .7152 + c.z * .0722) => { const f = (v, t) => v + (luma * t * gain - v) * k; if (c.isColor) c.setRGB(f(c.r, tint[0]), f(c.g, tint[1]), f(c.b, tint[2])); else c.set(f(c.x, tint[0]), f(c.y, tint[1]), f(c.z, tint[2])); }, COOL = [.90, 1.0, 1.13], WET = [.91, 1.0, 1.09], tmpC = new THREE.Color();
function dress() {
  const fall = light.wbSnow.value.y, lie = light.wbSnow.value.x, L = light, day = 1 - cur.n; for (const k of Object.keys(PAIR)) { if (k === 'wbSunDir') { if (L[k].value.distanceTo(cur[k]) > .0035 || mix < 1) L[k].value.copy(cur[k]); continue; } /* 太阳一小步一小步地挪，影子边才不会一直爬 */ L[k].value.copy(cur[k]); yearTone(k, L[k].value); }
  if (fall > 0) { grey(L.wbLight.value, .72 * fall, COOL, .90); grey(L.wbMid.value, .72 * fall, COOL, 1.02); grey(L.wbShade.value, .55 * fall, COOL, 1.45); grey(L.wbSunCol.value, .7 * fall, COOL, .5);
    grey(L.wbHazeCol.value, .80 * fall, [.94, 1.0, 1.06], 1.0 + .04 * day); grey(L.wbHazeSun.value, .62 * fall, [.96, 1.0, 1.04], .98); tmpC.copy(L.wbHazeCol.value); L.wbSkyLow.value.lerp(tmpC, .86 * fall); L.wbSkyMid.value.lerp(tmpC.multiplyScalar(.90), .80 * fall); L.wbSkyTop.value.lerp(tmpC.multiplyScalar(.80), .80 * fall);
    tmpC.copy(L.wbHazeCol.value); L.wbCloudLit.value.lerp(tmpC.multiplyScalar(1.05), .74 * fall); L.wbCloudMid.value.lerp(tmpC.multiplyScalar(.90), .74 * fall); L.wbCloudDark.value.lerp(tmpC.multiplyScalar(.86), .74 * fall); }
  const rain = light.wbRain.value.y * (1 - fall); // 雨天：云压得低，天和远山都收进一片青灰，日影几乎没有；比雪天暗
  if (rain > 0) { grey(L.wbLight.value, .86 * rain, WET, .74); grey(L.wbMid.value, .80 * rain, WET, .90); grey(L.wbShade.value, .60 * rain, WET, 1.30); grey(L.wbBounce.value, .5 * rain, WET, 1.0); grey(L.wbSunCol.value, .92 * rain, WET, .22);
    grey(L.wbHazeCol.value, .86 * rain, WET, .74 + .10 * cur.n); grey(L.wbHazeSun.value, .90 * rain, WET, .72 + .10 * cur.n); tmpC.copy(L.wbHazeCol.value); L.wbSkyLow.value.lerp(tmpC, .92 * rain); L.wbSkyMid.value.lerp(tmpC.multiplyScalar(.84), .90 * rain); L.wbSkyTop.value.lerp(tmpC.multiplyScalar(.80), .92 * rain);
    tmpC.copy(L.wbHazeCol.value); L.wbCloudLit.value.lerp(tmpC.multiplyScalar(.98), .95 * rain); L.wbCloudMid.value.lerp(tmpC.multiplyScalar(.90), .95 * rain); L.wbCloudDark.value.lerp(tmpC.multiplyScalar(.90), .95 * rain); }
  if (lie > 0) { L.wbShade.value.lerp(new THREE.Vector3().copy(L.wbMid.value).multiply(new THREE.Vector3(.60, .72, .92)), .30 * lie); L.wbBounce.value.lerp(new THREE.Vector3().copy(L.wbMid.value).multiply(new THREE.Vector3(.86, .92, 1.0)), .60 * lie); } // 雪地把光往上返
  L.wbHazeK.value = cur.k * (1 + 1.1 * fall + 4.2 * rain); murk = cur.n < .9 ? (1 - cur.n) * .20 * rain : 0; L.wbNight.value = cur.n + (1 - cur.n) * .16 * fall * (cur.n < .9 ? 1 : 0) + murk; L.wbCross.value = cur.c * (1 - fall) * (1 - .9 * rain); L.wbMist.value = cur.m * (1 - .6 * fall) + .10 * fall + .30 * rain;
}
export function stepMood(dt) {
  if (!clock.hold && dt > 0) { const h = clock.hour, dark = h < 4.6 || h > 20.4 ? 2.1 : 1; clock.hour += dt / 60 * clock.speed * dark; if (clock.hour >= 24) { clock.hour -= 24; clock.day++; } const id = moodAt(clock.hour); if (id !== mood.id && mix >= 1) { mood.id = id; clock.tell?.(id); } }
  stepYear(dt); const w = light.wbSnow.value, Y = light.wbYear.value, key = w.x * 7 + w.y + light.wbRain.value.y * 13 + clock.hour * 100 + Y.y * 3 + Y.z * 5 + Y.w * 11; if (mix >= 1 && key === fell) return false; fell = key; readDial(clock.hour);
  if (mix < 1) mix = Math.min(1, mix + dt / span); const t = mix * mix * (3 - 2 * mix), k1 = mix < 1;
  for (const k of Object.keys(PAIR)) { const to = k === 'wbSunDir' ? aim : now[k]; if (k1) cur[k].copy(from[k]).lerp(to, t); else cur[k].copy(to); } cur.wbSunDir.normalize(); for (const k of Object.keys(NUM)) cur[k] = k1 ? from[k] + (now[k] - from[k]) * t : now[k];
  dress(); return true;
}

// wbVis：这一点有没有被太阳直接照到（0 暗 1 亮），含实时投影和云影。顶点、片元着色器都能用。
// wbPaint：固有色 → 三档手绘明暗。brk 是贴图的“破边”值（0–1，没有就给 .5），occ 缝隙遮蔽，wear 棱边磨损。
// wbHaze：空气透视。三者按这个顺序用。
export const lightGLSL = windGLSL + `
  uniform vec3 wbSunDir, wbLight, wbMid, wbShade, wbBounce, wbHazeCol, wbHazeSun, wbSunCol, wbSkyTop, wbSkyMid, wbSkyLow;
  uniform float wbHazeK, wbNight, wbShadowOn, wbMist; uniform vec4 wbSnow, wbRain; float wbWhite = 0.0; // wbWhite：这一点盖了多少雪，灯光照上去要收着些
  uniform highp sampler2DShadow wbShadowN, wbShadowF; uniform mat4 wbShadowMN, wbShadowMF; uniform vec2 wbShadowPx;
  float wbTaps(highp sampler2DShadow m, vec3 c, float r) {
    return (texture(m, c) * 2.0 + texture(m, c + vec3(r, r * .4, 0.0)) + texture(m, c + vec3(-r, -r * .4, 0.0)) + texture(m, c + vec3(-r * .4, r, 0.0)) + texture(m, c + vec3(r * .4, -r, 0.0))) / 6.0;
  }
  float wbSunVis(vec3 p, vec3 n) {
    if (wbShadowOn < .5) return 1.0;
    float g = 1.0 - clamp(dot(n, wbSunDir), 0.0, 1.0); // 光越斜，取样点往外让得越多，免得自己给自己画影子
    vec3 a = (wbShadowMN * vec4(p + n * (.018 + .05 * g) + wbSunDir * .02, 1.0)).xyz; vec2 e = abs(a.xy - .5);
    float inN = 1.0 - smoothstep(.44, .49, max(e.x, e.y)); if (a.z <= 0.0 || a.z >= 1.0) inN = 0.0;
    float s = 1.0;
    if (inN < 1.0) {
      vec3 b = (wbShadowMF * vec4(p + n * (.08 + .16 * g) + wbSunDir * .08, 1.0)).xyz; vec2 f = abs(b.xy - .5);
      float inF = 1.0 - smoothstep(.44, .495, max(f.x, f.y));
      if (inF > 0.0 && b.z > 0.0 && b.z < 1.0) s = mix(1.0, wbTaps(wbShadowF, b, wbShadowPx.y * 1.1), inF);
    }
    if (inN > 0.0) s = mix(s, wbTaps(wbShadowN, a, wbShadowPx.x * 1.2), inN);
    return mix(smoothstep(.18, .82, s), .80, max(wbSnow.y * .62, wbRain.y * .80));
  }
  // —— 雪和脚印。每种材质上光前都要先问 wbVis，这里顺手记下位置和这一点能落多厚的雪，wbPaint 再把它盖上去 ——
  uniform highp sampler2DShadow wbSkyMap; uniform mat4 wbSkyM; uniform sampler2D wbTrkN, wbTrkF; uniform vec4 wbTrkAt;
  #ifndef WB_CAP
    #define WB_CAP 1.0
  #else // 自己写明了 WB_CAP 的是 paint.js 的通用材质（石板街、栈桥、屋顶平台）：平的面上也积水、映倒影
    #define WB_POOLS
    #define WB_FLAGS
  #endif
  vec3 wbAt = vec3(0.0); float wbCap = -1.0; float wbDamp = 0.0, wbPoolK = 0.0, wbGloss = 0.0; // 这一点多湿、积水盖住几成、湿面有多亮
  float wbSnH(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float wbSnN(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f); return mix(mix(wbSnH(i), wbSnH(i + vec2(1, 0)), u.x), mix(wbSnH(i + vec2(0, 1)), wbSnH(i + vec2(1, 1)), u.x), u.y); }
  // —— 季节。n 是这一处先变还是后变（0–1），w 是这一季占几分；草坡、树林都一片片地换颜色 ——
  uniform vec4 wbYear;
  float wbTurn(float w, float n) { return smoothstep(n * .62, n * .62 + .38, w); }
  // 草：春天鲜绿，夏天深绿，秋天金黄夹着没褪尽的绿，冬天枯草色。只动绿的部分，土、石头、花不受影响
  vec3 wbGrassYear(vec3 c, vec2 p) {
    if (wbYear.x > .999) return c; float g = smoothstep(.006, .07, c.g - max(c.r * .94, c.b)); if (g <= 0.0) return c;
    float l = dot(c, vec3(.2126, .7152, .0722)), n = wbSnN(p / 23.0) * .6 + wbSnN(p / 6.1 + 3.0) * .4, m = wbSnN(p / 37.0 + 11.0) * .65 + wbSnN(p / 9.0 + 5.0) * .35; vec3 o = c;
    o = mix(o, c * mix(vec3(.60, .76, .95), vec3(.80, .84, .70), smoothstep(.35, .65, m)), wbTurn(wbYear.y, n));
    o = mix(o, l * mix(mix(vec3(1.36, 1.06, .20), vec3(2.05, 1.30, .30), smoothstep(.34, .52, m)), vec3(1.92, 1.02, .34), smoothstep(.66, .78, m)), wbTurn(wbYear.z, n) * .90);
    o = mix(o, l * mix(vec3(1.52, 1.24, .74), vec3(2.02, 1.60, .98), smoothstep(.36, .62, m)), wbTurn(wbYear.w, n) * .94); return mix(c, o, g);
  }
  // 灌木、盆栽、爬藤这类叶子：evergreen 越大越不变。seed 每株一个数，决定秋天是黄是红
  vec3 wbLeafYear(vec3 c, float seed, float evergreen) {
    if (wbYear.x > .999) return c; float g = smoothstep(.004, .05, c.g - max(c.r * .96, c.b)) * (1.0 - evergreen); if (g <= 0.0) return c; float l = dot(c, vec3(.2126, .7152, .0722)); vec3 o = c;
    o = mix(o, c * vec3(.72, .84, .92), wbTurn(wbYear.y, seed)); o = mix(o, l * (seed < .34 ? vec3(2.6, .72, .30) : seed < .68 ? vec3(2.3, 1.05, .20) : vec3(1.9, 1.28, .22)), wbTurn(wbYear.z, seed) * .88); o = mix(o, l * vec3(1.42, 1.06, .72), wbTurn(wbYear.w, seed) * .85); return mix(c, o, g);
  }
  // 头顶空不空：从正上方看下来的一张深度图。屋檐下、树冠下、屋里落不到雪；图以外的地方当作露天
  float wbOpenAt(vec3 p) {
    if (wbSnow.z < .5) return 1.0; vec3 c = (wbSkyM * vec4(p + vec3(0.0, 0.0, .30), 1.0)).xyz; vec2 e = abs(c.xy - .5); float m = max(e.x, e.y); if (m > .497 || c.z <= 0.0 || c.z >= 1.0) return 1.0;
    float r = .0026, s = (texture(wbSkyMap, c) * 2.0 + texture(wbSkyMap, c + vec3(r, r * .4, 0.0)) + texture(wbSkyMap, c + vec3(-r, -r * .4, 0.0)) + texture(wbSkyMap, c + vec3(-r * .4, r, 0.0)) + texture(wbSkyMap, c + vec3(r * .4, -r, 0.0))) / 6.0; return mix(s, 1.0, smoothstep(.46, .497, m));
  }
  // 脚印图：x 压下去多深，y 边上拱起多高，z 沾了多少湿泥。细图管脚边十来米，粗图管后面一路的踪迹
  vec3 wbTrkAtP(vec2 p, float far) { return far > .5 ? textureLod(wbTrkF, p / 224.0, 0.0).rgb : textureLod(wbTrkN, p / 28.0, 0.0).rgb; }
  // 返回 (高低的坡度 xy, 深 z, 湿泥 w)
  vec4 wbDent(vec3 p) {
    if (wbTrkAt.w < .5) return vec4(0.0); vec2 q = abs(p.xy - wbTrkAt.xy); float m = max(q.x, q.y); if (m > 110.0) return vec4(0.0); float flat1 = 1.0 - smoothstep(2.4, 4.0, abs(p.z - wbTrkAt.z) - m * .35); if (flat1 <= 0.0) return vec4(0.0);
    float k = smoothstep(10.5, 13.4, m), e; vec4 o = vec4(0.0);
    if (k < 1.0) { e = .016; vec3 c = wbTrkAtP(p.xy, 0.0); if (c.x + c.y + c.z > .004) { vec3 a = wbTrkAtP(p.xy + vec2(e, 0.0), 0.0), b = wbTrkAtP(p.xy - vec2(e, 0.0), 0.0), u = wbTrkAtP(p.xy + vec2(0.0, e), 0.0), v = wbTrkAtP(p.xy - vec2(0.0, e), 0.0); o += vec4((a.y * .7 - a.x) - (b.y * .7 - b.x), (u.y * .7 - u.x) - (v.y * .7 - v.x), c.x, c.z) * (1.0 - k); } }
    if (k > 0.0) { e = .12; vec3 c = wbTrkAtP(p.xy, 1.0); if (c.x + c.z > .004) { vec3 a = wbTrkAtP(p.xy + vec2(e, 0.0), 1.0), b = wbTrkAtP(p.xy - vec2(e, 0.0), 1.0), u = wbTrkAtP(p.xy + vec2(0.0, e), 1.0), v = wbTrkAtP(p.xy - vec2(0.0, e), 1.0); o += vec4(b.x - a.x, v.x - u.x, c.x, c.z) * k * (1.0 - smoothstep(80.0, 110.0, m)); } }
    return o * flat1;
  }
  // 软地上的印子：soft 有多软（干土 .5，沙 .8，草 .3），湿处颜色变深
  void wbPrintOn(vec3 p, float soft, inout vec3 base, inout vec3 N, inout float occ) { if (soft <= .01) return; vec4 t = wbDent(p); float k = min(soft * 1.35, 1.0); N = normalize(N - vec3(t.xy * k * 2.1, 0.0)); base *= 1.0 - k * (.22 * smoothstep(.05, .4, t.z) + .46 * smoothstep(.55, .95, t.z)); occ = max(occ, k * .45 * smoothstep(.25, 1.0, t.z)); }
  // 硬地上的湿脚印
  vec3 wbStainOn(vec3 p, vec3 base) { vec4 t = wbDent(p); return base * (1.0 - .40 * smoothstep(.06, .55, t.w)); }
  // 盖雪：thin 这里的雪薄多少（车道、常走的路）。返回盖住的比例；底下原来的颜色会从踩实的脚印里透出来
  float wbSnowLay(vec3 p, float cap, float brk, inout vec3 base, inout vec3 N) {
    if (cap <= .002) return 0.0; float n1 = wbSnN(p.xy * 1.9 + p.z * .7), n2 = wbSnN(p.xy * 6.3 - p.z), n = n1 * .65 + n2 * .35, lim = mix(1.05, .46, cap), k = smoothstep(lim - .04, lim + .04, N.z + (n - .5) * .30 + (brk - .5) * .14); if (k <= 0.0) return 0.0;
    vec3 under = base, white = mix(vec3(.835, .885, .965), vec3(.965, .980, 1.0), smoothstep(.30, .62, wbSnN(p.xy * .55 + 3.7) * .7 + n1 * .3)); float up = smoothstep(.80, .95, N.z);
    if (up > 0.0) { vec4 t = wbDent(p); float dep = smoothstep(.04, .9, t.z); N = normalize(N - vec3(t.xy * 1.9, 0.0) * up); white *= 1.0 - vec3(.36, .27, .13) * dep * up * (.80 + .45 * smoothstep(.62, .92, t.z)); white = mix(white, under * .80, smoothstep(.55, 1.0, t.z) * up * smoothstep(1.02, .55, cap) * .75); }
    base = mix(base, white, k); wbWhite = max(wbWhite, k); return k;
  }
  // —— 湿地和积水 ——
  // 哪里低洼（0–1）。整数哈希，网页脚本里 weather.js 的 low() 是同一式：画出来的水洼和脚踩到的是同一个
  float wbLowH(ivec2 i) { uint h = uint(i.x) * 374761393u + uint(i.y) * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return float((h ^ (h >> 16)) & 65535u) / 65535.0; }
  float wbLowN(vec2 p) { vec2 i = floor(p), f = p - i, u = f * f * (3.0 - 2.0 * f); ivec2 k = ivec2(i); return mix(mix(wbLowH(k), wbLowH(k + ivec2(1, 0)), u.x), mix(wbLowH(k + ivec2(0, 1)), wbLowH(k + ivec2(1, 1)), u.x), u.y); }
  float wbLow(vec2 p) { return wbLowN(p / 2.7) * .56 + wbLowN(p / 1.05 + 37.0) * .20 + wbLowN(p / 8.3 + 11.0) * .24; }
  // 地面淋湿：颜色变深变艳。hold 存得住多少水（柏油 1，石板、土路略少，草地很少，沙地没有）；平的地方才积水
  void wbWetLay(vec3 p, vec3 N, float hold, inout vec3 base) {
    if (wbDamp <= .002) return; float l = dot(base, vec3(.30, .59, .11)), d = distance(cameraPosition, p); base = mix(base, mix(vec3(l), base, 1.22) * mix(.58, .72, smoothstep(.02, .45, l)), wbDamp * (.40 + .60 * hold));
    wbGloss = wbDamp * hold * smoothstep(.90, .985, N.z);
    if (wbRain.z > .002 && hold > .05) { float lim = .95 - .37 * wbRain.z * hold, w = .010 + d * .0007; wbPoolK = smoothstep(lim - w, lim + w, wbLow(p.xy)) * smoothstep(.984, .9955, N.z) * wbDamp * (1.0 - smoothstep(110.0, 190.0, d)); base *= 1.0 - .46 * wbPoolK; }
    wbDamp = 0.0;
  }
  // 雨点打出来的一圈圈：xy 水面往哪歪，z 圈有多亮。两层格子，每格过一会儿换个地方落一滴；远了看不清就收掉
  vec3 wbDrops(vec2 p, float d) {
    float k = wbRain.y * (1.0 - smoothstep(14.0, 38.0, d)); vec3 o = vec3(0.0); if (k < .01) return o;
    for (int i = 0; i < 2; i++) { vec2 q = p / (i == 0 ? .33 : .54) + float(i) * 17.3, id = floor(q), e = q - id; float h = wbSnH(id + float(i) * 31.0), t = wbTime * (1.1 + .6 * h) + h * 9.0, n = floor(t), f = t - n; e -= vec2(.32 + .36 * wbSnH(id + n * 1.7), .32 + .36 * wbSnH(id.yx + n * 2.3)); float r = length(e), a = step(wbSnH(id + n * .9), k * .92) * (1.0 - f) * (1.0 - smoothstep(0.0, .030 + .03 * f + d * .0022, abs(r - f * .30))); o.xy += e / max(r, .02) * a; o.z = max(o.z, a); }
    return o;
  }
  uniform highp sampler2D wbPoolMap; uniform mat4 wbPoolMat; uniform vec4 wbPoolAt;
  // 湿面上映着的：水洼清楚，湿柏油是竖着拖长的一片。声明了 WB_POOLS 的地面取真倒影，其余只映天色
  vec3 wbWetShine(vec3 c, vec3 p, vec3 eye) {
    vec3 v = p - eye; float d = length(v); v /= max(d, 1e-4); float graze = pow(1.0 - clamp(-v.z, 0.0, 1.0), 2.0); vec3 drop = wbPoolK > .01 ? wbDrops(p.xy, d) : vec3(0.0); vec2 wob = drop.xy * .16 + (vec2(wbSnN(p.xy * 3.1 + wbTime * .9), wbSnN(p.yx * 3.1 - wbTime * .8)) - .5) * .022 * wbWindPower;
    vec3 R = normalize(vec3(v.xy + wob, max(-v.z, .02))), hit = mix(mix(wbSkyLow, wbSkyMid, smoothstep(.02, .30, R.z)), wbSkyTop, smoothstep(.25, .85, R.z) * .8), far = hit;
    #ifdef WB_POOLS
      if (wbPoolAt.z > .5) { float off = dot(wbPoolAt.xyz, p) - wbPoolAt.w, near1 = 1.0 - smoothstep(.7, 2.6, abs(off)); if (near1 > 0.0) { vec4 q = wbPoolMat * vec4(p - wbPoolAt.xyz * off, 1.0); vec2 uv = q.xy / q.w * .5 + .5; vec2 e = max(-uv, uv - 1.0); near1 *= step(0.0, q.w) * (1.0 - smoothstep(-.06, -.015, max(e.x, e.y))); // 快到图边上就换成天色
        vec3 a = texture(wbPoolMap, uv + wob * vec2(.10, .16)).rgb, s = vec3(0.0), top = vec3(0.0); if (wbPoolK < .99) { for (int i = 0; i < 6; i++) { float k = float(i) - 2.0; vec3 t = texture(wbPoolMap, clamp(uv + vec2((wbLowN(p.xy * 6.0 + float(i) * 7.0) - .5) * .018, (k + wbLowN(p.xy * 31.0 + float(i) * 3.0) - .5) * .030), .012, .988)).rgb; s += t; top = max(top, t); } s = mix(s / 6.0, top, .45); /* 亮的东西拖得长，灯火才成一道一道 */ } hit = mix(hit, a, near1); far = mix(far, s, near1); } }
    #endif
    float patchy = .55 + .45 * smoothstep(.36, .60, wbLowN(p.xy * 1.7 + 5.0)); { float g = wbGloss * (1.0 - wbPoolK) * patchy; c = mix(c * (1.0 - .40 * g), far, clamp(g * (.12 + .84 * graze), 0.0, .86)); }
    return mix(c, hit + wbSkyLow * drop.z * .55, wbPoolK * clamp(.34 + .62 * graze, 0.0, .94));
  }
  // 花火的光：朝着它的面亮得多。wbFireN 由 wbPaint 顺手记下，没经过 wbPaint 的（草、水）按平均算
  uniform vec4 wbFire; uniform vec3 wbFireCol; uniform float wbShow; float wbFireN = .60;
  vec3 wbFireLit(vec3 c, vec3 p) { vec3 q = wbFire.xyz - p; float l = dot(c, vec3(.30, .59, .11)); return c + (c * 1.7 + vec3(.006)) / (1.0 + l * 4.5) * wbFireCol * (wbFire.w / (.55 + dot(q, q) / 110000.0)) * wbFireN * wbNight; } // 本来就亮的（雪地、白墙）少加一点，爆开那一下不会冲成一片白
  vec3 wbFireGlint(vec3 p, vec3 V, vec3 N, float sharp) { if (wbFire.w < .003) return vec3(0.0); vec3 L = normalize(wbFire.xyz - p); return wbFireCol * min(wbFire.w, 2.4) * pow(max(dot(reflect(-V, N), L), 0.0), sharp); }
  float wbVis(vec3 p, vec3 n) { wbAt = p; wbPoolK = wbGloss = 0.0; wbDamp = wbRain.x > .002 ? wbRain.x * WB_CAP * wbOpenAt(p) : 0.0; wbCap = wbSnow.x > .002 ? wbSnow.x * WB_CAP * wbOpenAt(p) : 0.0; return wbSunVis(p, n) * wbCloudShade(p.xy); }
  // 朝光程度。太阳很低时平地只擦到一点光，照实算整片地都落在暗部，早晚就灰；这里把“平地”抬回受光档，靠长影子分明暗
  float wbNdl(vec3 N) { return min(max(dot(N, wbSunDir), 0.0) * mix(1.0, max(.68 / max(wbSunDir.z, .2), 1.0), .72), 1.0); }
  vec3 wbPaint(vec3 base, vec3 N, float vis, float brk, float occ, float wear) {
    if (wbSnow.x > .002) { float lay = wbSnowLay(wbAt, wbCap < 0.0 ? wbSnow.x * WB_CAP : wbCap, brk, base, N); occ *= 1.0 - .7 * lay; wear *= 1.0 - lay; brk = mix(brk, .5, lay * .7); }
    #ifdef WB_FLAGS
      if (wbDamp > .002 && WB_CAP > .9 && N.z > .984) wbWetLay(wbAt, N, .96, base);
    #endif
    if (wbDamp > .002) { base *= mix(vec3(1.0), vec3(.70, .74, .79), wbDamp * (.35 + .65 * smoothstep(-.3, .6, N.z))); wbGloss = wbDamp * .55 * smoothstep(.35, .90, N.z); wbDamp = 0.0; } // 屋面、墙、石头：淋湿了深一层，朝上的面泛着天光
    float raw = (.354 + 1.2136 * wbNdl(N) * vis + .05 * N.z) * (1.0 - occ * .55), off = brk - .5;
    float s1 = smoothstep(.50, .80, raw + off * .30), s2 = smoothstep(1.00, 1.32, raw + off * .405 + wear * .22);
    base = mix(base, base * vec3(1.30, 1.24, 1.14), wear * .65);
    vec3 c = mix(base * mix(wbShade, wbBounce, smoothstep(.05, -.65, N.z)), base * wbMid, s1);
    c = mix(c, base * wbLight, s2);
    if (wbFire.w > .002) wbFireN = .20 + 1.05 * max(dot(N, normalize(wbFire.xyz - wbAt)), 0.0);
    return mix(c, c * vec3(.46, .50, .62), occ * .85);
  }
  // 已经按晴昼配好色的旧素材（M2 的草、花、河岸）换时段用：lit 0 暗部 1 亮部，晴昼时等于不变
  vec3 wbMoodMul(float lit) { return mix(wbShade / vec3(.33, .43, .57), wbLight / vec3(1.17, 1.11, .96), lit) * mix(vec3(1.0), vec3(.80, .74, .82), wbRain.y); } // 雨里的草木沉下去一档，不然在灰天底下绿得发亮
  vec3 wbHazeTo(vec3 dir) { return mix(wbHazeCol, wbHazeSun, pow(max(dot(dir, wbSunDir) * .5 + .5, 0.0), 6.0) * .75); }
  uniform vec4 wbLamps[6]; uniform float wbLampOn;
  vec3 wbLampMul(vec3 p) { // 灯光按“把暗部乘亮乘暖”来画，分两圈，边界利落
    float k = 0.0; // 几盏灯挨着时取最亮的一盏，不相加，免得浅色墙面和人脸过曝
    for (int i = 0; i < 6; i++) { vec4 l = wbLamps[i]; if (l.w <= 0.0) continue; float q = 1.0 - length(p - l.xyz) / l.w; k = max(k, smoothstep(0.0, .22, q) * .13 + smoothstep(.34, .50, q) * .50 + smoothstep(.70, .84, q) * .45); }
    return 1.0 + k * vec3(5.6, 3.1, .75) * max(wbNight, .18);
  }
  // 灯下的颜色往琥珀色靠：只相乘的话，绿草会变成荧光黄绿
  vec3 wbLampLit(vec3 c, vec3 p, out float s) { vec3 m = wbLampMul(p); s = clamp((m.r - 1.0) / 3.2, 0.0, 1.0) * wbNight; m = 1.0 + (m - 1.0) * mix(vec3(1.0), vec3(.40, .42, .55), wbWhite); c *= m; c /= 1.0 + max(dot(c, vec3(.30, .59, .11)) - .52, 0.0) * 1.15 * s; /* 雪地、白墙本来就亮，灯下别冲成一片白 */ return mix(c, dot(c, vec3(.30, .59, .11)) * vec3(1.46, .94, .38), min(s * 1.5, .46) * (1.0 - .45 * wbWhite)); }
  // 月光下颜色退成蓝；灯照到的地方（s）和自己发亮的暖色不退。放在这里而不是后期，是因为后期分不出一块深色木头有没有被灯照着
  vec3 wbMoonlit(vec3 c, float s) { return mix(c, dot(c, vec3(.2126, .7152, .0722)) * vec3(.50, .92, 1.75), wbNight * wbNight * .66 * (1.0 - smoothstep(.12, .34, c.r - c.b)) * (1.0 - min(s * 2.4, 1.0))); }
  // 水下：红光先被吃掉，水面在低处投下一张晃动的光网，远处化进水色。所有材质都从 wbHaze 走到这里，不用各写一遍
  uniform vec4 wbDive;
  float wbNet(vec2 p, float t) { vec2 q = p * .62; q += vec2(sin(q.y * 1.31 + t * .7), cos(q.x * 1.17 - t * .6)) * .75; q += vec2(sin(q.y * 2.3 - t * .9), sin(q.x * 2.1 + t * .8)) * .28; return 1.0 - smoothstep(.03, .20, min(abs(sin(q.x)), abs(sin(q.y * .93 + 1.0)))); }
  vec3 wbDeepTo(vec3 dir) {
    vec3 mid = mix(vec3(.026, .245, .345), vec3(.060, .235, .195), wbDive.z), up = mix(vec3(.115, .520, .585), vec3(.215, .455, .320), wbDive.z), low = mix(vec3(.010, .100, .190), vec3(.026, .100, .085), wbDive.z);
    return mix(mix(mid, up, smoothstep(.0, .75, dir.z)), low, smoothstep(.0, -.70, dir.z)) * wbMoodMul(.7);
  }
  vec3 wbUnder(vec3 c, vec3 p, vec3 eye) {
    vec3 v = p - eye; float d = length(v), dep = max(wbDive.x - p.z, 0.0); c += c * wbNet(p.xy + p.z * .35, wbTime) * vec3(.55, .62, .50) * exp(-dep * .10) * smoothstep(.0, .8, dep) * (1.0 - wbNight * .8);
    c *= exp(-(d * .62 + dep * .9) * mix(vec3(.105, .020, .014), vec3(.078, .026, .064), wbDive.z)); /* 水里能看清的也就十来米，再远化进水色 */ return mix(c, wbDeepTo(v / max(d, 1e-4)), 1.0 - exp(-pow(d * mix(.047, .088, wbDive.z), 1.30)));
  }
  vec3 wbHaze(vec3 c, vec3 p, vec3 eye) {
    if (wbDive.y > .5) return wbUnder(c, p, eye);
    float lamp = 0.0; if (wbLampOn > .5) c = wbLampLit(c, p, lamp); if (wbNight > .01) c = wbMoonlit(c, lamp); if (wbFire.w > .002) c = wbFireLit(c, p); if (wbGloss + wbPoolK > .004) c = wbWetShine(c, p, eye); vec3 v = p - eye; float d = length(v), k = (1.0 - exp(-d * wbHazeK * mix(1.0, .22, smoothstep(700.0, 3200.0, eye.z)))) * .93; /* 飞得很高时空气薄，看得远 */ vec3 to = wbHazeTo(v / max(d, 1e-4));
    if (wbMist > .004) { // 薄雾：只看这一点离谷底多高，中景以外才有；一团浓一团淡地慢慢飘，近处始终清楚
      float drift = .62 + .38 * sin(p.x * .019 + p.y * .007 + wbTime * .035 + 1.9 * sin(p.y * .015 - wbTime * .021)); c = mix(c, to, wbMist * exp(-max(p.z - 28.0, 0.0) / 24.0) * smoothstep(45.0, 330.0, d) * (1.0 - smoothstep(.10, .42, (eye.z - p.z) / max(d, 1.0))) * drift * .62); // 从高处往下看时雾层很薄，不该蒙住山谷
    }
    return mix(c, mix(mix(wbSkyMid, to, .30), to, smoothstep(.08, .55, k)), k); // 近一层山先偏天蓝，再远才化进天边的浅色，前后才拉得开
  }
`;

// 太阳投影：跟着 focus 走，按贴图像素对齐，走动时影子边缘不抖。
export function makeSun(scene, { near = 26, far = 150, nearSize = 2048, farSize = 4096 } = {}) {
  const make = (half, size, depth) => {
    const l = new THREE.DirectionalLight('#ffffff', 0); l.castShadow = true; l.shadow.mapSize.set(size, size); l.shadow.bias = 0;
    Object.assign(l.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 1, far: depth }); l.shadow.camera.up.set(0, 0, 1);
    l.shadow.autoUpdate = false; scene.add(l, l.target); return { l, half, size, depth, at: v3(1e9, 0, 0), sun: v3() };
  };
  const N = make(near, nearSize, 220), F = make(far, farSize, 900), s = v3(), u = v3(), d = v3(), snap = v3();
  light.wbShadowPx.value.set(1 / nearSize, 1 / farSize);
  const place = (c, focus) => {
    d.copy(light.wbSunDir.value); s.set(0, 0, 1).cross(d).normalize(); u.crossVectors(d, s); const px = 2 * c.half / c.size;
    const a = Math.round(focus.dot(s) / px) * px, b = Math.round(focus.dot(u) / px) * px, e = focus.dot(d);
    snap.copy(s).multiplyScalar(a).addScaledVector(u, b).addScaledVector(d, e);
    c.l.target.position.copy(snap); c.l.position.copy(snap).addScaledVector(d, c.depth * .5); c.l.target.updateMatrixWorld(); c.l.updateMatrixWorld(); c.l.shadow.needsUpdate = true;
  };
  return {
    lights: [N.l, F.l],
    // 近的每帧画；远的由调用方决定哪几帧画（redraw），走远了、太阳动了也会画
    update(focus, ahead = null, redraw = true) {
      const f = ahead ? snap.copy(focus).addScaledVector(ahead, near * .55).clone() : focus.clone(); place(N, f);
      if (F.at.distanceTo(focus) > 6 || F.sun.distanceTo(light.wbSunDir.value) > .002 || redraw) { place(F, ahead ? focus.clone().addScaledVector(ahead, far * .5) : focus.clone()); F.at.copy(focus); F.sun.copy(light.wbSunDir.value); }
    },
    // 画完一帧后调用：把投影图交给所有材质
    publish() {
      if (!N.l.shadow.map || !F.l.shadow.map) return;
      light.wbShadowN.value = N.l.shadow.map.depthTexture; light.wbShadowF.value = F.l.shadow.map.depthTexture;
      light.wbShadowMN.value.copy(N.l.shadow.matrix); light.wbShadowMF.value.copy(F.l.shadow.matrix); light.wbShadowOn.value = 1;
    },
  };
}
