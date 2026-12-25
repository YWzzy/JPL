import * as THREE from 'three';
import { get } from '../bin.js';
import { bindLight, lightGLSL, light, addLamp } from './light.js';
import { siteGLSL } from './land.js';
import { loadPack, build } from './pack.js';
import { makeSmoke } from './village.js';
import { fujiGLSL } from './fuji.js';
import { makeSteam, makeFalls, poolMat } from './onsen.js';
import { roofGaps } from './colliders.js';
import { ripple } from './water.js';
import { fallMaterial, ribbon, splashes } from './falls.js';

// 银山温泉：山中湖东北那道山脊西坡上的一条峡谷。布局和模型都出自 scripts/m12_ginzan.py（ginzan.json 是它写的）。
// carve 在地形上传显卡之前把山谷刻进富士山那份高度图，草、树、雪、影子、碰撞就都认得它，不用重跑 m5_fuji.py。
const clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, TAU = Math.PI * 2, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
let doc = null; const site = () => doc ||= get('./ginzan.json', import.meta.url).then(r => r.json()).then(S => {
  const c = Math.cos(S.yaw), n = Math.sin(S.yaw), bend = s => S.amp * Math.sin((s + S.phase) / S.wave), lean = s => S.amp / S.wave * Math.cos((s + S.phase) / S.wave);
  // 镇子坐标 (s 往上游, v 往左岸, z 离街面) ↔ 世界。和 m12_ginzan.py 的 warp 是同一个式子
  const local = (s, v, z = 0) => { const d = lean(s), q = Math.hypot(1, d); return V(s - v * d / q, bend(s) + v / q, z + S.slope * s); }, turn = p => p.set(S.x + p.x * c - p.y * n, S.y + p.x * n + p.y * c, S.z + p.z), at = (s, v, z) => turn(local(s, v, z));
  const back = (x, y) => { const dx = x - S.x, dy = y - S.y, a = dx * c + dy * n, b = -dx * n + dy * c; let s = a, v = 0; for (let i = 0; i < 2; i++) { const d = lean(s), q = Math.hypot(1, d); v = (b - bend(s)) * q; s = a + v * d / q; } return [s, v]; };
  return { ...S, at, back, turn, head: s => Math.atan(lean(s)) + S.yaw, base: new THREE.Matrix4().makeRotationZ(S.yaw).setPosition(S.x, S.y, S.z) };
});

const hash = (x, y) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); }, noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (hash(i, j) * (1 - a) + hash(i + 1, j) * a) * (1 - b) + (hash(i, j + 1) * (1 - a) + hash(i + 1, j + 1) * a) * b; };
const half = (S, s) => s > S.s0 - .1 ? S.half + .16 : 13, LOW = -240, TOP = 330; // 出了镇口水面铺得比河宽，岸线由河滩的坡自己切出来

export async function carve(f) {
  const S = await site(), { n, cell, x0, y0, H, coverData: C } = f, R = 420, i0 = Math.max(0, Math.floor((S.x - R - x0) / cell)), i1 = Math.min(n - 1, Math.ceil((S.x + R - x0) / cell)), j0 = Math.max(0, Math.floor((S.y - R - y0) / cell)), j1 = Math.min(n - 1, Math.ceil((S.y + R - y0) / cell));
  if (i1 <= i0 || j1 <= j0) return null;
  const step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
    const x = x0 + i * cell, y = y0 + j * cell, o = j * n + i, was = H[o] - S.z, [s, v] = S.back(x, y), t = Math.abs(v), left = v > 0; if (s < LOW - 70 || s > TOP || t > 250) continue;
    const st = S.slope * clamp(s, -112, 130), rough = noise(x / 46, y / 46) * .6 + noise(x / 19, y / 19) * .3 + noise(x / 8, y / 8) * .1, down = step(-118, -230, s), fall = step(S.fall + 5, S.fall + 13, s), side = step(S.fall - 75, S.fall + 3, s), k1 = .74 - .42 * side;
    // 谷底：镇里压到河床以下，由街面、渠壁、院地盖住；出了镇是一片缓缓放宽的河滩，河留一道浅沟
    let floor = t < 14 ? -4.3 : t < 20 ? -4.3 + (t - 14) / 6 * 4.6 : .3; const rise = .34 * step(18, 24, t);
    // 镇口：地形六米一格，街板最后几米底下就得开始往上抬，出了镇口正好和街面齐平；河两边是土坡，再往下游收成一个小水潭
    { const f = step(-103, -107.9, s) * step(9, 13, t); floor += (rise - .26 - floor) * f; }
    if (s < S.s0 - 1) { const pool = step(-158, -180, s) * (1 - step(-196, -220, s)), shut = step(-206, -230, s), bank = clamp((t - 4.4 - 3.2 * pool - rough * .8) / 5.2, 0, 1); floor = (-3.4 + 3.37 * bank * bank * (3 - 2 * bank)) * (1 - shut) - .03 + rise; }
    if (s > S.fall - 14 && s < S.fall + 12 && t < 20) floor = Math.min(floor, -5.2 + Math.max(0, t - 8) * .42); // 滝壺
    { const top = S.fallH + 1.2 + Math.max(0, s - S.fall - 13) * .20 + t * .10, f1 = Math.max(fall, step(15, 24, t) * step(S.fall - 11, S.fall + 3, s) * (1 - step(24, 34, t)), step(18, 74, t) * side); floor += f1 * (top - floor); } // 崖顶的台地往两边、往下游绕过来，把岩壁的两头包进山里
    // 两边的山：近处陡、往上渐缓；左岸这道脊是补出来的，翻过去就落回原来的山坡
    const edge = 20 + 16 * down, q = Math.max(0, t - edge), A = (left ? 78 : 92) * (1 - .82 * down), hill = A * (1 - Math.exp(-q * k1 / Math.max(A, 1))) * (1 - step(left ? 95 : 130, left ? 215 : 235, t)) + (rough - .45) * (15 - 8 * side) * step(0, 34, q) * (1 - down * .6);
    let z = floor + st + hill; const cap = floor + st + q * (.80 - .40 * side) + 1.5; if (q > 0) z = Math.min(Math.max(z, was), Math.max(cap, z)); // 原来的山更高就用原来的，但不许陡得站不住树
    const near = Math.max(step(LOW, LOW - 66, s), step(TOP - 130, TOP, s), step(150, 245, t)); z = z * (1 - near) + was * near; H[o] = S.z + z;
    // 覆盖：镇里铺装、不长树；坡上是杉林和杂木
    if (i < n - 1 && j < n - 1) { const k = o - j, a = k * 4, slim = 4.5 * step(98, 108, s) - 4.5 * step(-118, -104, s) * (1 - step(80, 94, s)), /* 房子背后让出几米，树冠才不会长进屋顶 */ town = (1 - step(20 - slim, 24 - slim, t)) * step(-124, -114, s) * (1 - step(S.fall - 6, S.fall, s)), rock = (1 - step(13, 17, t)) * step(S.fall - 8, S.fall - 2, s) * (1 - step(S.fall + 7, S.fall + 11, s)), wood = Math.max(step(edge + .5 - slim, edge + 5 - slim, t), step(S.fall + 10, S.fall + 16, s) * step(3.5, 6, t), step(15.5, 18, t) * step(S.fall - 12, S.fall - 4, s)) * (.80 + .2 * rough) * (1 - rock) * (1 - down * .45), keep = near; C[a] = C[a] * keep + 255 * Math.max(town, rock * .75) * (1 - keep); C[a + 1] = C[a + 1] * keep + 255 * wood * (1 - keep); C[a + 2] *= keep; C[a + 3] = C[a + 3] * keep + 60 * rock * (1 - keep); }
  }
  f.ginzan = S; return S;
}

// 能直接去、也能当出生地：站在镇口第一座桥前，往上游看
export function spot(f) {
  const S = f?.ginzan; if (!S) return null; const p = S.at(-61, 5.0), e = S.at(-83, 1.2, 4.4), l = S.at(6, 0, 4.4);
  return { id: 'ginzan', name: '银山温泉', note: '雪谷里的木造旅馆街', x: p.x, y: p.y, z: p.z + .02, yaw: S.head(-61), park: [['KeiWagon', -59, 13.5, 1.5], ['Cub', -57.5, 9.5, 1.2]], /* 车停在镇口外的空地上 */ intro: { eye: e.toArray(), look: l.toArray(), fov: 46 } };
}

const ROLE = { okami: 'KimonoF', cook: 'CookM', master: 'CookM' }, GUEST = ['KimonoF', 'TouristM', 'GrandpaM', 'TouristF', 'HikerM', 'KimonoF', 'GrandmaF', 'StudentF'], HOST = { okami: ['「欢迎。外头冷吧，先进来烤烤手。」', '「楼梯是老木头，踩上去会响，慢慢走。」', '「汤一直热着，想泡就泡。」'], cook: ['「鱼要慢慢烤，急不得。」', '「刚出锅的，趁热。」'], master: ['「虹吸壶煮的，要等三分钟。」', '「那台留声机是祖父从横滨背回来的。」'] };
const SAY = { bath: ['肩膀一沉进水里，外头的雪好像都远了。', '热气贴着木格子慢慢往上走。', '水声，还有自己的呼吸声。别的什么都没有。'], cafe: ['咖啡端上来，杯沿还冒着一圈细泡。', '「加一块布丁？今天的蛋是隔壁送来的。」', '唱片转完一面，店里静了一下，又响起来。'], ashi: ['脚一伸进去，冻僵的脚趾一根根醒过来。', '热水底下铺着小石子，踩上去有点痒。', '河在旁边哗哗地流，灯影碎在水里。'], bun: ['「刚出锅的，小心烫！」咬一口，咖喱从酥皮里淌出来。', '「今天最后几个了，都给你装上。」', '纸袋热乎乎的，揣在怀里正好暖手。'], fall: ['水从二十多米高的地方落下来，连脚底下的木板都在颤。', '水雾扑在脸上，凉丝丝的。'] };
const TALK = ['「天一黑，瓦斯灯就一盏盏亮起来。等着看吧，那才是银山。」', '「我们家这栋楼是曾祖父那辈盖的，楼梯踩上去还会响。」', '「下雪的晚上最好，声音都被吃掉了，只听得见河。」', '「上头有道瀑布，沿着河一直走就看见了。」', '「泡完汤出来走一圈，脸上是凉的，身子是热的。」', '「墙上那些画不是画上去的，是用抹子拿灰泥堆出来的。」'];

// 白银瀑布：从崖顶冲出来，在两道岩坎上摔碎、散开，越往下越宽，两边不齐，旁边还挂着几缕细流
function cascade(m, pool, layer) {
  const h = +m.props.h, g = new THREE.Group(), out = V(Math.sin(m.yaw), -Math.cos(m.yaw), 0), side = V(Math.cos(m.yaw), Math.sin(m.yaw), 0), ledge = [0, .30, .64, 1], push = k => { let x = .5; for (let i = 0; i < 3; i++) { const u = clamp((k - ledge[i]) / (ledge[i + 1] - ledge[i]), 0, 1); x += Math.sqrt(u) * [.95, 1.15, 1.35][i]; } return x; };
  const list = [], strand = (off, w0, w1, from, to, seed, lift) => { // 一缕水：一排排的点交给 falls.js 连成带子；坎上和脚下摔成白沫
    const n = 20, c = Math.max(2, Math.ceil(w1 / .55)), rows = []; for (let j = 0; j <= n; j++) {
      const k = from + (to - from) * j / n, spread = (w0 + (w1 - w0) * k ** 1.2) * (1 + .09 * Math.sin(k * 19 + seed) + .05 * Math.sin(k * 41 + seed * 2)), lean = off * (1 + k * .5) + .34 * Math.sin(k * 7 + seed), rise = from > 0 ? Math.min(1, j / 6) : 1, o = push(k) + lift - .55 * (1 - rise), p = [];
      for (let i = 0; i <= c; i++) { const u = i / c - .5; p.push(V().copy(m.pos).addScaledVector(out, o + .16 * Math.sin(u * 9 + k * 13 + seed) + .22 * (1 - 4 * u * u)).addScaledVector(side, lean + u * spread).add(V(0, 0, -h * k))); }
      rows.push({ v: h * (k - from), p, foam: Math.max(...ledge.slice(1).map((q, i) => i === 2 ? clamp(1 - (1 - k) * h / 2.2, 0, 1) : k > q ? clamp(1 - (k - q) * h / 2.0, 0, 1) * .8 : 0)) });
    }
    list.push({ rows, seed });
  };
  strand(0, 2.6, 5.4, 0, 1, 1.3, 0); strand(-.7, 1.2, 2.6, 0, 1, 4.1, .22); strand(.9, 1.0, 2.2, .05, 1, 7.7, .30); strand(-3.3, .35, 1.1, .30, 1, 2.9, -.25); strand(3.6, .30, 1.3, .30, 1, 5.5, -.2); strand(5.1, .2, .7, .62, 1, 9.2, -.4);
  { const e = new THREE.Mesh(ribbon(list), fallMaterial()); e.renderOrder = 4; e.name = '白银瀑布'; e.layers.set(layer); g.add(e); const wide = [-2.2, -.9, .4, 1.7, -4.6, 4.9]; g.add(splashes(wide.map((d, i) => { const p = V().copy(m.pos).addScaledVector(out, push(1) + (i < 4 ? .3 : 0)).addScaledVector(side, d); return { x: p.x, y: p.y, z: pool + .04, w: i < 4 ? 1.5 : .8, h }; }), layer)); }
  return g;
}

export async function createGinzan(ctx) {
  const { scene, camera, terrain, colliders, interact, fx, hero, water } = ctx, S = terrain.fuji?.ginzan; if (!S) return null;
  const [inns, street, rooms] = await Promise.all([loadPack('ginzan_inns'), loadPack('ginzan_street'), loadPack('ginzan_rooms').catch(e => { console.warn('银山温泉的室内没有载入，楼还在，进不去：', e); return null; })]), group = new THREE.Group(), still = new THREE.Group(), snowy = new THREE.Group(); group.name = '银山温泉'; still.name = '银山温泉不动件'; snowy.name = '银山温泉的雪'; scene.add(group, still, snowy);
  const m4 = new THREE.Matrix4(), marks = [], put = (o, parent, m, own = false) => { const g = build(o, { keep: false }); g.applyMatrix4(m); g.updateMatrixWorld(true); if (own) g.traverse(q => { if (q.isMesh) q.userData.still = true; }); parent.add(g); return g; };
  const place = (pack, tag, M, yaw, marks_ = marks) => { // 把一件东西的碰撞、可走面、标记搬到世界里。tag 是它在包里的名字
    for (const c of pack.cols) if (c.name.startsWith(`COL_${tag}_`)) { const p = V(...c.c).applyMatrix4(M); colliders.addBox({ c: p.toArray(), h: c.h, yaw: c.yaw + yaw }); }
    for (const w of pack.walks) if (w.name.startsWith(`WALK_${tag}_`)) { const tri = [], p = V(); for (let k = 0; k < w.tri.length; k += 3) { p.set(w.tri[k], w.tri[k + 1], w.tri[k + 2]).applyMatrix4(M); tri.push(p.x, p.y, p.z); } colliders.addWalk({ tri }); }
    for (const m of pack.marks) if (m.props?.b === tag) marks_.push({ ...m, pos: V(...m.p).applyMatrix4(M), yaw: m.yaw + yaw }); };

  // —— 室内：推门就进。二十栋共用七套家当，只在门开着或人在屋里时才画 ——
  // 瀑布两边和谷壁上另外种密些：通用的山林八米一棵，近看两侧的坡是光的
  if (terrain.fuji.planted) { const P = terrain.fuji.planted, n = V(); for (let i = 0; i < 26; i++) for (let j = 0; j < 14; j++) for (const side of [1, -1]) {
    const a = hash(i * 3.1 + side, j * 7.7), b = hash(i * 5.3, j * 2.9 + side), s = 72 + (i + a) * 3.3, t = 18 + (j + b) * 3.4, p = S.at(s, side * t); if (s < 100 && t < 27 || s > S.fall - 5 && t < 17 || a * b > .55) continue; terrain.normal(p.x, p.y, n); if (n.z < .34) continue;
    const q = hash(i + 11.3, j * side + 4.1), kind = q < .34 ? 'spruce' : q < .56 ? 'spruce2' : q < .74 ? 'oak' : q < .88 ? 'linden' : 'birch', key = Math.floor(p.x / 96) * 65536 + Math.floor(p.y / 96); if (!P.has(key)) P.set(key, []); P.get(key).push({ kind, x: p.x, y: p.y, z: terrain.height(p.x, p.y) - .25, s: .46 + .34 * b, yaw: a * 6.28, tint: .9 + .2 * q }); } }
  const falls = { value: Array.from({ length: 8 }, () => new THREE.Vector4(0, 0, -1e4, 0)) }, pool = poolMat(water, falls), WATER = { hinoki: pool({ tint: [.300, .420, .300], deep: [.150, .290, .215], milk: .20 }), kazoku: pool({ tint: [.300, .420, .300], deep: [.150, .290, .215], milk: .20 }), yu: pool({ tint: [.560, .700, .680], deep: [.360, .540, .545], milk: .85 }) }, HIGH = { E: 6.3, A: 6.3, F: 3.1, G: 3.7 };
  const furnish = h => {
    const { k, M, yaw } = h, has = rooms?.objects['ROOM_' + k]; h.marks = []; h.doors = []; h.tubs = []; h.on = h.open = false; h.back = new THREE.Matrix4().copy(M).invert(); h.room = new THREE.Group(); h.room.name = '室内' + k; h.room.visible = false; group.add(h.room);
    for (const o of Object.values(inns.objects)) if (o.name.startsWith(`DOOR_${k}_`)) { const m = new THREE.Matrix4().multiplyMatrices(M, o.matrix), g = put(o, group, m), at = V().setFromMatrixPosition(m), c = V(+o.props.cx || 0, .15, 1.3).applyMatrix4(M); h.doors.push({ g, at, slide: +o.props.slide || 0, swing: +o.props.swing || 0, yaw: g.rotation.z, w: +o.props.w }); (h.gate ||= V()).add(c); }
    if (h.doors.length) { h.gate.divideScalar(h.doors.length); const w = h.doors.reduce((s, d) => s + d.w, 0) / 2, y = h.doors[0].at.clone().applyMatrix4(h.back).y; h.gate.copy(V(h.gate.clone().applyMatrix4(h.back).x, y, 1.3).applyMatrix4(M)); h.bar = colliders.addBox({ c: h.gate.toArray(), h: [w, .07, 1.3], yaw }); h.t = 0; h.w2 = w; }
    if (!has) return h; place(rooms, k, M, yaw, h.marks); put(has, h.room, M);
    for (const o of Object.values(rooms.objects)) if (o.name.startsWith(`WATER_${k}_`)) { const g = new THREE.Group(), q = o.props; for (const p of o.parts) { const m = new THREE.Mesh(p.geometry, WATER[o.name.split('_')[2]] || WATER.hinoki); m.renderOrder = 3; m.layers.set(ctx.NO_MIRROR); g.add(m); } g.applyMatrix4(M); g.updateMatrixWorld(true); h.room.add(g); const c = V((q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2, q.z).applyMatrix4(M); h.tubs.push({ ...q, c, r: Math.max(q.x1 - q.x0, q.y1 - q.y0) / 2, wz: c.z }); }
    const mist = h.marks.filter(m => m.kind === 'steam').map(m => [m.pos.x, m.pos.y, m.pos.z, +(m.props?.size) || .7]); if (mist.length) h.room.add(makeSteam(mist, ctx.NO_MIRROR));
    h.spouts = h.marks.filter(m => m.kind === 'spout'); for (const m of h.spouts) h.room.add(pour(m, .07, clamp(m.p[2] - (+m.props.to || 0), .1, 1), .10));
    { const kept = []; for (const m of h.marks) if (m.kind === 'lantern' && !kept.some(q => q.distanceTo(m.pos) < 1.7)) { kept.push(m.pos); addLamp({ pos: m.pos, reach: (+m.props?.reach || 4) * 1.75, level: () => h.on ? .62 + .38 * light.wbNight.value : 0 }); } } // 墙和家具自己带着屋里的光；这几盏照的是人，页面同时只亮六盏，所以照得远些、挨着的只留一盏
    h.folk = h.marks.filter(m => m.kind === 'guest').map((m, i) => { const low = m.pos.z - colliders.floor(m.pos.x + Math.cos(m.yaw - Math.PI / 2) * .5, m.pos.y + Math.sin(m.yaw - Math.PI / 2) * .5, m.pos.z + .02, .02) < .2, p = m.props || {}, act = p.pose === 'sit' ? (low ? 'kneel' : 'sit') : p.pose === 'work' ? 'work' : 'idle'; return { kind: ROLE[p.role] || GUEST[(homes.length * 3 + i * 2) % GUEST.length], clip: act, x: m.pos.x, y: m.pos.y, z: p.pose === 'sit' ? m.pos.z - (low ? 0 : .42) : colliders.floor(m.pos.x, m.pos.y, m.pos.z + .1, .1), yaw: m.yaw - Math.PI / 2, say: p.role ? HOST[p.role] : undefined }; });
    return h;
  }, pour = makeFalls(ctx.NO_MIRROR);

  // —— 旅馆：七种原型沿街摆二十栋 ——
  const roofs = {}, homes = []; for (const [k, s, side] of S.inns) {
    const o = inns.objects['INN_' + k]; if (!o) continue; const p = S.at(s, side * S.street), yaw = S.head(s) + (side < 0 ? Math.PI : 0), M = new THREE.Matrix4().makeRotationZ(yaw).setPosition(p); put(o, still, M, true); const sn = inns.objects['SNOW_' + k]; if (sn) put(sn, snowy, M);
    place(inns, k, M, yaw); roofs[k] ??= roofGaps([o], inns.cols.filter(c => c.name.startsWith(`COL_${k}_`)), [], { walls: 3.6 }); colliders.addRoof(roofs[k], p.x, p.y, p.z, yaw); homes.push(furnish({ k, s, side, p, yaw, M, w: o.props.w, d: o.props.d }));
  }
  // —— 街、桥、瀑布 ——
  const rivers = []; for (const o of Object.values(street.objects)) { if (o.name.startsWith('WATER_')) rivers.push(o); else if (o.name.startsWith('SNOW_')) put(o, snowy, S.base); else put(o, still, S.base, true); } place(street, 'town', S.base, S.yaw);
  // 屋面瓦底下没有铺望板，从正上方看会漏：每栋的天花上藏一块只投影、不显示的板，屋里就不落雪、不漏光
  { const n = homes.length, m = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, .1), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), n), q = new THREE.Matrix4(); homes.forEach((h, i) => m.setMatrixAt(i, q.makeScale(h.w - .1, h.d - .1, 1).setPosition(0, h.d / 2, (HIGH[h.k] || 3.4) + .15).premultiply(h.M))); m.castShadow = true; m.frustumCulled = false; m.name = '银山楼板'; m.layers.enable(ctx.NO_MIRROR); group.add(m); }
  const of = k => marks.filter(m => m.kind === k); for (const m of of('lantern')) addLamp({ pos: m.pos, reach: +m.props?.reach || 6.5 });
  { const s = of('smoke'); if (s.length) { const k = makeSmoke(s.filter((_, i) => i % 3 !== 1).map(m => ({ x: m.pos.x, y: m.pos.y, z: m.pos.z, w: 1.1 }))); k.layers.set(1); group.add(k); } }

  // —— 河水：一段段平的水面，被小堰隔开。顺流的笔触、岸边和堰下的白沫、映着两岸灯火的倒影 ——
  const weirs = S.levels.slice(0, -1).map(l => l[1]), mat = new THREE.ShaderMaterial({ name: '银山川', transparent: true, side: THREE.DoubleSide, uniforms: bindLight({ ...water.shared, uWeir: { value: weirs }, uHalf: { value: S.half }, ...terrain.fuji.uniforms }),
    vertexShader: 'varying vec3 vP; varying vec2 vU; void main() { vU = uv; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL}${siteGLSL}${water.glsl} ${fujiGLSL} uniform float uWeir[${weirs.length}], uHalf; varying vec3 vP; varying vec2 vU;
      void main() {
        vec2 p = vP.xy; vec3 V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime, graze = pow(1.0 - max(V.z, 0.0), 2.4), nearK = 1.0 - smoothstep(14.0, 60.0, d), vis = wbVis(vP, vec3(0.0, 0.0, 1.0));
        float fl = vU.y + t * .95, deep = vP.z - fjHeight(p), wild = step(vU.y, ${(S.s0 - .09).toFixed(2)}), edge = mix(abs(vU.x) / uHalf, 1.0 - smoothstep(0.0, 1.0, deep), wild), b = texture2D(wbBrush, vec2(vU.x / 2.4, fl / 3.6)).r, t1 = texture2D(wbDab, vec2(vU.x / 3.1, fl / 9.0)).r, t2 = texture2D(wbDab, vec2(vU.x / 1.2 + .3, (vU.y + t * 1.5) / 4.1)).r, run = 0.0;
        for (int i = 0; i < ${weirs.length}; i++) { float q = uWeir[i] - .3 - vU.y; run = max(run, step(0.0, q) * exp(-q * .34)); } // 离上一道堰多近：水翻着白往下跑
        float w1 = floor((mix(t1, t2, nearK * .6) - .5) * 9.0 + .5) / 9.0; vec2 wob = vec2(w1 * .013, abs(w1) * .040) * (.7 + run);
        vec3 sky = mix(mix(wbSkyLow, wbSkyMid, smoothstep(.02, .30, V.z)), wbSkyTop, smoothstep(.25, .85, V.z) * .8), refl = abs(vP.z - wbMirrorZ) < .10 ? wbReflect(vP, V, vec3(0.0, 0.0, 1.0), wob) : mix(sky * .55, wbLight * vec3(.62, .36, .15) * .5, wbNight * .8);
        vec3 bed = mix(vec3(.120, .190, .150), vec3(.200, .205, .130), smoothstep(.45, 1.0, edge + (b - .5) * .4)), body = mix(bed, vec3(.055, .215, .235), .45) * (.80 + .4 * wbCut2(b, .52)); body = mix(body * vec3(.42, .52, .66), body, vis) * wbMoodMul(vis);
        vec3 c = mix(body, refl, clamp(.30 + graze * .62, 0.0, .92) * (1.0 - run * .55)); c = mix(c, c * vec3(.60, .74, .82), (1.0 - wbCut2(t1, .36)) * .55);
        vec3 white = mix(mix(wbShade * 1.8, wbSkyLow * .64, .45), wbLight * vec3(.92, .95, .94), vis);
        c = mix(c, white, wbCut2(t2, .84 - .34 * run) * mix(.30, .92, run) * (.35 + .65 * nearK)); c = mix(c, white, smoothstep(.55, .95, run + (b - .5) * .7) * .9); c = mix(c, white, smoothstep(.86, 1.0, edge + (b - .5) * .20 + sin(t * 1.1 + vU.y) * .02) * wbCut2(b, .50) * .7); c = mix(c, white, max(wbRingLines(p), wbBathe(p)) * .85);
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), clamp(.80 + graze * .2 + run * .3, 0.0, 1.0) * mix(1.0, smoothstep(.0, .10, deep), wild));
        #include <colorspace_fragment>
      }` });
  for (const o of rivers) { const g = new THREE.Group(); for (const q of o.parts) { const m = new THREE.Mesh(q.geometry, mat); m.renderOrder = 3; m.layers.set(ctx.NO_MIRROR); g.add(m); } g.name = o.name; g.applyMatrix4(S.base); g.updateMatrixWorld(true); group.add(g); }
  const basin = S.at(S.fall - 4.5, 0), poolZ = S.z + S.levels.at(-1)[2] + .5, bath = (() => { const o = street.objects.WATER_ashi; if (!o) return null; const b = new THREE.Box3(); for (const q of o.parts) b.union(q.geometry.boundingBox); return b.applyMatrix4(S.base); })();
  { const old = terrain.water, inside = terrain.brook = (x, y) => Math.abs(x - S.x) < 260 && Math.abs(y - S.y) < 60; terrain.water = (x, y) => { if (!inside(x, y)) return old(x, y); const [s, v] = S.back(x, y); if (s < S.s0 - .1 && s > LOW && Math.abs(v) < 13) { const l = S.z + S.levels[0][2]; return terrain.height(x, y) < l ? l : terrain.NONE; } if (Math.hypot((x - basin.x) / 6.2, (y - basin.y) / 6.6) < 1) return poolZ; if (now) { const t = inTub(x, y); if (t) return t.wz; } if (s < LOW || s > S.fall - 2 || Math.abs(v) > half(S, s)) return s < LOW ? old(x, y) : terrain.NONE; for (const l of S.levels) if (s < l[1]) return S.z + l[2]; return poolZ; }; }
  // 每道堰、每条瀑布的水帘；瀑布脚下一直有水雾
  const fall = makeFalls(ctx.NO_MIRROR), sheets = []; for (const m of of('fall')) { const q = fall(m, +m.props.w, +m.props.h, +m.props.out || .3); group.add(q); sheets.push(q); }
  for (const m of of('cascade')) group.add(cascade(m, poolZ, ctx.NO_MIRROR));
  { const src = of('steam').map(m => [m.pos.x, m.pos.y, m.pos.z, +(m.props?.size) || 1]); for (let i = 0; i < 15; i++) { const a = i * 2.4, r = 1 + (i % 5) * .9; src.push([basin.x + Math.cos(a) * r - 1, basin.y + Math.sin(a) * r, poolZ + (i % 3) * .5, 2.3]); }
    for (let s = -96; s < 92; s += 7.5) { const e = Math.round(s) % 2 ? 1 : -1, p = S.at(s, e * (S.half - .5), -S.deep + .1); src.push([p.x, p.y, p.z, .95]); } group.add(makeSteam(src, ctx.NO_MIRROR)); } // 旅馆的热汤从暗沟流进河里，一处处冒着汽

  // —— 进出 ——
  let now = null, spa = false; const loc = V(), inTub = (x, y) => { loc.set(x, y, 0).applyMatrix4(now.back); return now.tubs.find(t => loc.x > t.x0 && loc.x < t.x1 && loc.y > t.y0 && loc.y < t.y1) || null; };
  const within = (h, p, pad = 0) => { loc.copy(p).applyMatrix4(h.back); return Math.abs(loc.x) < h.w / 2 + pad && loc.y > .1 - pad && loc.y < h.d + pad && loc.z > -.4 && loc.z < (HIGH[h.k] || 3.4) + .3; };
  const enter = h => { // 人进了哪一栋：灯点上、雪挡在外头、汤池接管倒影
    if (now === h) return; if (now) { now.on = false; for (const t of now.tubs) { const i = water.pools.indexOf(t.pool); if (i >= 0) water.pools.splice(i, 1); } } now = h; ctx.weather?.shelter(null); for (const q of falls.value) q.w = 0; if (!h) return;
    h.on = true; for (const t of h.tubs) water.pools.push(t.pool = { x: t.c.x, y: t.c.y, z: t.wz, r: t.r }); h.spouts?.forEach((m, i) => falls.value[i]?.set(m.pos.x + Math.sin(m.yaw) * .1, m.pos.y - Math.cos(m.yaw) * .1, m.pos.z, .16)); const p = h.p; ctx.weather?.shelter({ x: p.x, y: p.y, yaw: h.yaw, x0: -h.w / 2, y0: .05, x1: h.w / 2, y1: h.d, top: p.z + (HIGH[h.k] || 3.4) }); };
  const doors = dt => {
    const p = hero.pos; let inside = null; for (const h of homes) {
      if (Math.abs(p.x - h.p.x) + Math.abs(p.y - h.p.y) > 60 && !h.open) { if (h.room.visible) h.room.visible = false; continue; } if (!inside && within(h, p)) inside = h;
      if (h.gate) { const d = Math.hypot(h.gate.x - p.x, h.gate.y - p.y), go = d < h.w2 + 1.5 && Math.abs(h.gate.z - p.z) < 2.4 && hero.state !== 'fly', was = h.t; h.t += ((go ? 1 : 0) - h.t) * (1 - Math.exp(-(go ? 6 : 2.6) * dt)); if (h.t < .004) h.t = 0; if (go && was < .03 && h.t >= .03) fx.emit('sound', { id: 'door', pos: h.gate, gain: .45 });
        if (h.t !== was) for (const d of h.doors) { if (d.slide) d.g.position.set(d.at.x + Math.cos(h.yaw) * d.slide * h.t, d.at.y + Math.sin(h.yaw) * d.slide * h.t, d.at.z); else d.g.rotation.z = d.yaw + d.swing * h.t; } h.bar.enabled = h.t < .4; h.open = h.t > .01; }
      h.room.visible = h.open || h === inside || h === now || within(h, camera.position, .4);
    } if (inside !== now) enter(inside); };

  // —— 互动 ——
  const near = () => Math.hypot(camera.position.x - S.x, camera.position.y - S.y), pick = l => l[Math.floor(Math.random() * l.length)]; let soak = 0;
  for (const m of of('soak')) interact.add({ label: '泡泡脚', pos: m.pos, radius: 1.5, when: () => hero.state === 'ground', action: h => { h.sit(m.pos.clone().sub(V(0, 0, .42)), m.yaw - Math.PI / 2, true); soak = 2.4; fx.emit('sound', { id: 'wade', pos: m.pos, gain: .7 }); } });
  const seats = of('seat'); let seat = null; const closest = (list, r) => { let b = null, l = r; for (const m of list) { if (Math.abs(m.pos.z - hero.pos.z) > 1.3) continue; const d = Math.hypot(m.pos.x - hero.pos.x, m.pos.y - hero.pos.y); if (d < l) { l = d; b = m; } } return b; };
  const taken = m => now?.folk?.some(g => Math.hypot(g.x - m.pos.x, g.y - m.pos.y) < .3); // 有人坐着的位子不让
  const atBar = () => { const o = seat && now?.marks.find(m => m.kind === 'order'); return !!o && Math.hypot(seat.pos.x - o.pos.x, seat.pos.y - o.pos.y) < 2.1; }; // 吧台前的高脚凳：坐下就点咖啡
  interact.add({ label: () => atBar() ? '坐到吧台，点杯咖啡' : '坐一会儿', pos: () => (seat = closest([...seats, ...(now?.marks.filter(m => m.kind === 'seat' && !taken(m)) || [])], 1.35))?.pos, radius: 1.35, when: () => hero.state === 'ground', action: h => { const bar1 = atBar(); h.sit(seat.pos.clone().sub(V(0, 0, seat.props?.high ?? .42)), seat.yaw - Math.PI / 2); if (bar1) { fx.emit('sound', { id: 'rustle', pos: seat.pos }); ctx.say(pick(SAY.cafe), 5); } } });
  // 屋里的汤池：换上浴巾泡进去，起来一会儿再换回原来的衣服
  let tub = null, wore = 'own', bathing = 0, dry = 0; interact.add({ label: '泡汤', pos: () => (tub = now && closest(now.marks.filter(m => m.kind === 'soak'), 2.1))?.pos, radius: 2.1, when: () => hero.state === 'ground', action: h => { wore = ctx.wearing?.() === 'bath' ? wore : ctx.wearing?.() || 'own'; ctx.wear?.('bath'); bathing = 2.6; h.sit(tub.pos.clone().sub(V(0, 0, .42)), tub.yaw - Math.PI / 2, true); for (let i = 0; i < 3; i++) setTimeout(() => ripple(tub.pos.x, tub.pos.y, 1), i * 160); fx.emit('sound', { id: 'wade', pos: tub.pos, gain: .8 }); } });
  const soakStep = dt => { if (ctx.wearing?.() !== 'bath' || !now && !dry) return; if (hero.state === 'sit') { dry = 6; if (bathing > 0 && (bathing -= dt) <= 0) ctx.say(pick(SAY.bath), 5.5); if (Math.random() < dt * .5) ripple(hero.pos.x + (Math.random() - .5) * .5, hero.pos.y + (Math.random() - .5) * .5, .5); } else if (dry && (dry -= hero.wade > .05 ? 0 : dt) <= 0 || dry && !now) { dry = 0; ctx.wear?.(wore === 'bath' ? 'own' : wore); } };
  let bar = null; interact.add({ label: '点一杯咖啡', pos: () => (bar = now?.marks.find(m => m.kind === 'order'))?.pos, radius: 1.8, when: () => hero.state === 'ground', action: h => { h.act?.('touch', 1.6, bar.pos.clone()); fx.emit('sound', { id: 'rustle', pos: bar.pos }); ctx.say(pick(SAY.cafe), 5); } });
  for (const m of of('shop')) interact.add({ label: '买一个咖喱面包', pos: m.pos, radius: 1.7, when: () => hero.state === 'ground', action: h => { h.act?.('touch', 1.6, m.pos.clone().setZ(m.pos.z + .95)); fx.emit('sound', { id: 'rustle', pos: m.pos }); ctx.say(pick(SAY.bun), 5); } });
  { const p = S.at(118.5, 4.2, .9); interact.add({ label: '看瀑布', pos: p, radius: 2.2, when: () => hero.state === 'ground', action: h => { h.act?.('sky', 3.6); ctx.say(pick(SAY.fall), 5); } }); }
  if (ctx.wear) { const rack = homes.flatMap(h => h.marks.filter(m => m.kind === 'yukata'))[0], p = rack?.pos || S.at(-7.4, S.street - 1.2, .9); interact.add({ label: () => ctx.wearing?.() === 'yukata' ? '换回自己的衣服' : '借一身浴衣', pos: p, radius: 1.9, when: () => hero.state === 'ground', action: h => { const on = ctx.wearing?.() === 'yukata'; h.act?.('push', .8, p); ctx.veil(() => ctx.wear(on ? 'own' : 'yukata')); fx.emit('sound', { id: 'rustle', pos: p }); if (!on) ctx.say('换好浴衣，踩着木屐到街上走走。', 4); } }); }

  // —— 街上的人：两岸来回散步的，桥上看河的，店里招呼客人的，泡脚的 ——
  const crowd = [], R = (i => () => (i = (i * 16807) % 2147483647) / 2147483647)(4711), ground = (s, v) => { const p = S.at(s, v, .3); p.z = colliders.floor(p.x, p.y, p.z + .3, .4); return p; };
  const add = (kind, clip, s, v, face, more) => { const p = ground(s, v); crowd.push({ kind, clip, x: p.x, y: p.y, z: p.z, yaw: S.head(s) + face, s, v, say: R() < .45 ? [pick(TALK), pick(TALK)] : undefined, ...more }); };
  const LANE = { 1: 5.24, [-1]: 4.74 }, KIND = ['KimonoF', 'TouristF', 'KimonoF', 'TouristM', 'GrandpaM', 'KimonoF', 'Mother', 'StudentF', 'GrandmaF', 'OfficeM', 'KimonoF', 'HikerF'];
  for (let i = 0; i < 15; i++) { const side = i % 2 ? 1 : -1, s = -104 + i * 13.3 + R() * 5; const dir = i % 4 < 2 ? 1 : -1; add(KIND[i % KIND.length], 'idle', s, side * LANE[dir], 0, { walk: true, side, dir, pace: .62 + R() * .35, wait: 0, next: 6 + R() * 20 }); }
  for (const [k, s] of S.bridges) { add(pick(['TouristF', 'KimonoF', 'StudentF']), 'photo', s + .8, -.9, Math.PI + .1); if (k !== 'red') add('KimonoF', 'talk', s - .7, 1.5, .4); }
  for (const h of homes) if (h.k === 'F') { const at = (x, y) => V(x * Math.cos(h.yaw) - y * Math.sin(h.yaw) + h.p.x, x * Math.sin(h.yaw) + y * Math.cos(h.yaw) + h.p.y, h.p.z + .05), a = at(-3, 1.0), b = at(-1.6, -1.25); crowd.push({ kind: 'CookM', clip: 'work', x: a.x, y: a.y, z: a.z, yaw: h.yaw - Math.PI / 2, say: SAY.bun.slice(0, 2) }, { kind: 'Kid', clip: 'idle', x: b.x, y: b.y, z: h.p.z, yaw: h.yaw + Math.PI / 2 }); } else if (R() < .30) { const a = h.yaw - Math.PI / 2, side = [2.3, 1.5, -1.5, 3.1, -2.3, -3.1], gate = (h.gate.x - h.p.x) * Math.cos(h.yaw) + (h.gate.y - h.p.y) * Math.sin(h.yaw), at = u => ({ x: h.p.x + Math.cos(a) * 1.1 + Math.cos(h.yaw) * u, y: h.p.y + Math.sin(a) * 1.1 + Math.sin(h.yaw) * u, z: h.p.z }), q = side.filter(u => Math.abs(u - gate) > 1).map(at).find(q => !colliders.push({ ...q }, .34, 1.35, .46)); /* 站在门边迎客，不挡门，也不站进柱子、花盆里 */ if (q) crowd.push({ kind: 'KimonoF', clip: 'idle', ...q, yaw: a, say: [TALK[1], TALK[4]] }); }
  { const f = of('soak'); for (const i of [1, 4, 6]) if (f[i]) crowd.push({ kind: ['GrandmaF', 'TouristF', 'KimonoF'][i % 3], clip: 'sit', x: f[i].pos.x, y: f[i].pos.y, z: f[i].pos.z - .42, yaw: f[i].yaw - Math.PI / 2 }); }
  const stroll = dt => { const kit = ctx.town?.folk?.kit; for (const a of crowd) { if (!a.walk || a.dye === undefined) continue; /* 等行人模块先给他配好衣服 */ const gait = kit?.[a.kind]?.walk || 'walk'; if (a.held || a.wait > 0) { a.wait -= dt; a.moved = 0; a.wants = 'idle'; continue; } if ((a.next -= dt) < 0) { a.wait = 4 + Math.random() * 8; a.next = 16 + Math.random() * 30; } const s = a.s + a.dir * a.pace * dt; if (s < -106 || s > 98) { a.dir *= -1; continue; } /* 靠灯柱和靠门廊各一条道，一来一去，不对着撞；前面有人就慢下来等 */ if (crowd.some(b => b !== a && b.walk && b.side === a.side && b.dir === a.dir && (b.s - s) * a.dir > 0 && (b.s - s) * a.dir < 1.1)) { a.moved = 0; a.wants = 'idle'; continue; } a.s = s; const lane = a.side * LANE[a.dir]; a.v += clamp(lane - a.v, -.5 * dt, .5 * dt); const p = S.at(s, a.v), yaw = S.head(s) + (a.dir > 0 ? 0 : Math.PI); a.x = p.x; a.y = p.y; a.z = p.z; a.yaw += Math.atan2(Math.sin(yaw - a.yaw), Math.cos(yaw - a.yaw)) * (1 - Math.exp(-4 * dt)); a.moved = a.pace * dt; a.wants = gait; } };

  // 出镇口往下的小路，画进地面图
  const path = []; { let a = null; for (let s = -236; s <= -112; s += 8) { const p = S.at(s, 11.8 + 1.6 * Math.sin((s + 112) * .05)); if (a) path.push([(a.x + p.x) / 2, (a.y + p.y) / 2, 9.4, 2.6, Math.atan2(p.y - a.y, p.x - a.x), 0, 0, 0, 1, 0]); a = p; } }
  let roar = 0, brook = 0;
  return {
    group, still, snowy, site: S, path, homes, marks, people: () => near() < 330 ? now?.folk ? [...crowd, ...now.folk] : crowd : [], get now() { return now; }, enter,
    update(dt, t) {
      const d = near(); group.visible = d < 1500; snowy.visible = d < 1700 && light.wbSnow.value.x > .12; if (d > 420) { if (now) enter(null); return; } stroll(dt); doors(dt); soakStep(dt); void t; if (!spa) { spa = true; const o = ctx.spa; ctx.spa = (x, y) => !!o?.(x, y) || !!now && !!inTub(x, y); }
      const p = hero.pos, [s, v] = S.back(p.x, p.y); if (soak > 0 && hero.state === 'sit' && (soak -= dt) <= 0) ctx.say(pick(SAY.ashi), 5);
      if ((roar -= dt) < 0) { roar = .9; const q = p.distanceTo(basin); if (q < 90) fx.emit('sound', { id: 'water', pos: V(basin.x, basin.y, poolZ), gain: .95 * (1 - q / 95), far: 95 }); }
      if ((brook -= dt) < 0) { brook = 1.6 + Math.random(); const w = weirs.reduce((a, b) => Math.abs(b - s) < Math.abs(a - s) ? b : a), l = Math.hypot(w - s, v); if (l < 26 && s > -130) { const at = S.at(w, 0, -S.deep); fx.emit('sound', { id: 'water', pos: at, gain: .42 * (1 - l / 28), far: 28 }); } }
    },
  };
}
