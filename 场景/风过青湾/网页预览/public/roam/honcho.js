import * as THREE from 'three';
import { get } from '../bin.js';
import { loadPack } from './pack.js';
import { paintMaterial } from './paint.js';
import { bindLight, lightGLSL, light, addLamp } from './light.js';

// 富士吉田本町通：拱廊、铃铛路灯、电杆电线、门架路牌、店名灯箱、信号灯、横幅、自行车、金鸟居。两旁的店面是城区房屋的一部分（fujitown.js 的 createHouses，房型名 Hon 开头），不在这里画。
// 模型 honcho（近景）和 honcho_far（剪影）由 scripts/m16_honcho.py 导出；摆在哪由同一个脚本的 layout 算好写进 honcho.json：沿街 u 米、离路心 v 米（左正右负）。高度在这里按真实路面取。
// 近景走到一公里半以内才下载。远处原地淡出（材质 fade），不缩小、不下沉。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), LOAD = 1500, LOD = 78;
// 近景换剪影的距离、整件看得见的距离。没有剪影的只有后一个数
const SEEN = { Lamp: 330, Pole: 330, ArcadeS: 420, ArcadeT: 420, ArcadeP: 420, Gantry: 420, Torii: 900, Signal: 260, SignalT: 260, Banner: 260, Bulb: 95, LotYard: 300, LotCorner: 300, LotPark: 260, LotVend: 260, LotPlay: 300, LotFence: 300, LotDye: 340 }, SWAP = { Torii: 170, Gantry: 120 }, REST = 150;
// 借街道精细版（jstreet_hd）的件
const BORROW = new Set(['PostBox', 'Vending', 'NoticeBoard', 'Bench', 'PhoneBox', 'Planter', 'FlowerBox', 'Bollard']);

export async function createHoncho(ctx, { street, houses } = {}) {
  const { terrain, scene, camera, colliders } = ctx, f = terrain.fuji, lane = f.late?.honcho; if (!lane) return null;
  const plan = await get('./honcho.json', import.meta.url).then(r => r.json()), group = new THREE.Group(); group.name = '本町通'; scene.add(group);
  const len = Math.hypot(...lane.d), d = lane.d.map(q => q / len), n = [-d[1], d[0]], yaw = Math.atan2(d[1], d[0]), at = (u, v) => [lane.a[0] + d[0] * u + n[0] * v, lane.a[1] + d[1] * u + n[1] * v], uv = (x, y) => { const p = x - lane.a[0], q = y - lane.a[1]; return [p * d[0] + q * d[1], p * n[0] + q * n[1]]; }, top = (u, v) => terrain.height(...at(u, v));
  const mid = at((lane.u[0] + lane.u[1]) / 2, 0), away = p => Math.max(0, Math.hypot(p.x - mid[0], p.y - mid[1]) - 160);

  // —— 每件摆在哪。拱廊和挂在它柱上的灯箱从柱脚量高，顺着街面的坡微微斜 ——
  const seat = ([kind, u, v, turn, lift = 0]) => { const long = /^(Arcade|Hang)/.test(kind), side = v < 0 ? -1 : 1, foot = long ? side * 6 : v, tip = long || kind.startsWith('Lot') ? (top(u + 2, foot) - top(u - 2, foot)) / 4 * side : 0, [x, y] = at(u, v); return { kind, u, v, x, y, z: top(u, foot) + lift, yaw: yaw + (v < 0 ? Math.PI : 0) + turn, tip }; };
  // 站亭和大路口的红绿灯由 fujitown.js 摆，先到先得：这里的件给它们让位
  const fixed = (street?.spots || []).filter(s => s.kind === 'BusStop' || s.kind === 'TrafficLight').map(s => [...uv(s.x, s.y), s.kind]).filter(([u, v]) => u > -10 && u < 320 && Math.abs(v) < 12);
  const room = ([kind, u, v]) => fixed.every(([a, b, k]) => { if (b * v < 0 && Math.abs(v) > 1) return true; const half = /^(Arcade|Hang)/.test(kind) ? 2 : kind.startsWith('Bike') ? .9 : kind === 'Lamp' || kind === 'Pole' ? .3 : .6; return Math.abs(u - a) > half + (k === 'BusStop' ? 2.3 : .5); });
  const items = plan.items.filter(room).map(seat); { const up = v => new Set(items.filter(s => s.kind === 'Lamp' && s.v * v > 0).map(s => s.u)), on = { 1: up(1), '-1': up(-1) }; plan.bulbs = plan.bulbs.filter(([a, b, v]) => on[Math.sign(v)].has(a) && on[Math.sign(v)].has(b)); }

  // —— 电线：细带子朝着镜头，近处有粗细，远处不细过半个像素；风大时轻轻晃 ——
  const lines = [], poleAt = v => Math.abs(v) > 5.6 ? Math.max(-8.4, Math.min(8.4, v)) : Math.sign(v || 1) * 5.7, strand = ([u0, v0, h0, u1, v1, h1, sag], m = 14) => { const A = V(...at(u0, v0), top(u0, poleAt(v0)) + h0), B = V(...at(u1, v1), top(u1, poleAt(v1)) + h1); return Array.from({ length: m + 1 }, (_, i) => { const t = i / m, p = A.clone().lerp(B, t); p.z -= sag * 4 * t * (1 - t); return p; }); };
  const poles = { 1: new Set(), '-1': new Set() }; for (const s of items) if (s.kind === 'Pole') poles[Math.sign(s.v)].add(s.u); const stands = (u, v) => Math.abs(v) > 7 || poles[Math.sign(v)].has(u);
  for (const w of plan.wires) if (stands(w[0], w[1]) && stands(w[3], w[4])) lines.push([strand(w), .011, w[6]]);
  for (const [a, b, v, h] of plan.bulbs) { const w = [a, v, h, b, v, h, .42]; lines.push([strand(w, 10), .007, .2]); const m = Math.max(3, Math.round((b - a) / .55)); strand(w, m).slice(1, -1).forEach((p, i) => items.push({ kind: 'Bulb', u: a + (b - a) * (i + 1) / m, v, x: p.x, y: p.y, z: p.z, yaw: 0, tip: 0 })); }
  { const P = [], T = [], S = [], I = [], a = V(); for (const [l, r, sway] of lines) for (let i = 0; i < l.length; i++) { a.subVectors(l[Math.min(i + 1, l.length - 1)], l[Math.max(i - 1, 0)]).normalize(); const o = P.length / 3, k = i / (l.length - 1); for (const e of [-1, 1]) { P.push(l[i].x, l[i].y, l[i].z); T.push(a.x, a.y, a.z); S.push(e, r, sway * 4 * k * (1 - k), l[0].x * .37 + l[0].z); } if (i) I.push(o - 2, o - 1, o + 1, o - 2, o + 1, o); }
    const g = new THREE.BufferGeometry(), uPx = { value: .001 }; g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(T, 3)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 4)); g.setIndex(I);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '本町电线', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ uPx }), vertexShader: `${lightGLSL} attribute vec3 aT; attribute vec4 aS; uniform float uPx; varying vec3 vP; varying float vA;
      void main() { vec3 p = position; float d = distance(p, cameraPosition), w = d * uPx * .62; p.z += sin(wbTime * 1.6 + aS.w) * aS.z * .03; vA = clamp(aS.y / w, .38, 1.0) * (1.0 - smoothstep(150.0, 400.0, d)); p += normalize(cross(aT, cameraPosition - p) + 1e-6) * aS.x * max(aS.y, w); vP = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
      fragmentShader: `${lightGLSL} varying vec3 vP; varying float vA; void main() { if (vA < .01) discard; gl_FragColor = vec4(wbHaze(vec3(.048, .050, .060) * mix(vec3(1.0), wbLight, .5), vP, cameraPosition), vA);
      #include <colorspace_fragment>
      }` })); m.name = '本町电线'; m.frustumCulled = false; m.renderOrder = 6; m.layers.set(ctx.NO_MIRROR ?? 1); const size = new THREE.Vector2(); m.onBeforeRender = (gl, _, cam) => { if (cam.isPerspectiveCamera) uPx.value = 2 * Math.tan(cam.fov * Math.PI / 360) / Math.max(1, gl.getDrawingBufferSize(size).y); }; group.add(m); }

  // —— 沿街空档的小块地（后院、街角、停车场、广场）：自己带铺地，底下不长草；院墙规划看 street.spots，边上报几个点，别家的院子就不伸进来 ——
  const lots = plan.lots || [], rim = []; for (const [u0, s, rows] of lots) for (const [y, x0, x1] of rows) { for (let x = x0 + .8; x < x1; x += 1.5) terrain.fuji.bald?.push([...at(u0 + s * x, s * (8.3 + y)), 1.35]); rim.push([u0 + s * x0, s * (8.3 + y)], [u0 + s * x1, s * (8.3 + y)]); }
  if (lots.length) f.noWild = (was => (x, y) => { const [u, v] = uv(x, y); return lots.some(([u0, s, rows]) => { const p = (u - u0) * s, q = v * s - 8.3; return q > -1 && q < rows.at(-1)[0] + 2.5 && rows.some(([w, x0, x1]) => Math.abs(q - w) < 2.6 && p > x0 - 2.5 && p < x1 + 2.5); }) || !!was?.(x, y); })(f.noWild); // 野树也让开

  // —— 金鸟居底下的石板带：横过整条街，一块块深浅不同，石缝用路面透出来 ——
  if (plan.flags?.length) { const P = [], N = [], U = [], C = [], I = [], slab = (u0, u1, v0, v1, k, uo) => { const o = P.length / 3; for (const [u, v] of [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]) { P.push(...at(u, v), top(u, Math.abs(v) > 5.5 ? Math.sign(v) * Math.max(5.53, Math.abs(v)) : v * .9985) + .010); N.push(0, 0, 1); U.push(u + uo, v + uo * .7); C.push(k, k * .985, k * .94, 255); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); };
    for (const [a, b] of plan.flags) { const rows = Math.round((b - a) / .6), w = (b - a) / rows; for (const [v0, v1, m] of [[-8.48, -5.53, 4], [-5.48, 5.48, 14], [5.53, 8.48, 4]]) for (let r = 0; r < rows; r++) { const edge = r === 0 || r === rows - 1, n = edge ? m * 2 : m, L = (v1 - v0) / n; for (let i = edge || r % 2 ? 0 : -.5; i < n; i++) { const p = Math.max(v0, v0 + i * L), q = Math.min(v1, v0 + (i + 1) * L), h = Math.abs(Math.sin(r * 12.9898 + i * 78.233 + v0) * 43758.5453) % 1; if (q - p < .1) continue; slab(a + r * w + .012, a + (r + 1) * w - .012, p + .012, q - .012, edge ? 96 + h * 14 : 118 + h * 26, h * 5); } } }
    const g = new THREE.BufferGeometry(), c = P.length / 3, mat = paintMaterial({ name: '本町石板', tex: 'TEX_M4_Stone', span: 1.6, sway: false, body: 'if (d > 170.0) discard;' }); mat.polygonOffset = true; mat.polygonOffsetFactor = -3; mat.polygonOffsetUnits = -3;
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(C), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(c * 4).fill(0), 4, true)); g.setIndex(I); const m = new THREE.Mesh(g, mat); m.name = '本町石板'; m.renderOrder = 3; m.receiveShadow = true; group.add(m); }

  // —— 斑马线、菱形预告标线：贴着路面铺，磨掉一些 ——
  { const P = [], N = [], U = [], I = [], cell = (a, b, c, e) => { const o = P.length / 3; for (const [u, v] of [a, b, c, e]) { P.push(...at(u, v), top(u, v) + .008); N.push(0, 0, 1); U.push(u, v); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); }, bar = (u0, u1, v0, v1) => { const m = Math.ceil((u1 - u0) / .8); for (let i = 0; i < m; i++) { const a = u0 + (u1 - u0) * i / m, b = u0 + (u1 - u0) * (i + 1) / m; cell([a, v0], [b, v0], [b, v1], [a, v1]); } };
    for (const [u0, u1] of plan.zebra) for (let v = -4.75; v < 4.9; v += .95) bar(u0, u1, v - .22, v + .22); for (const [u, v] of plan.diamond) { const c = [[-1.5, 0], [0, -.72], [1.5, 0], [0, .72]]; for (let i = 0; i < 4; i++) for (let k = 0; k < 2; k++) { const [p, q] = c[i], [r, s] = c[(i + 1) % 4], mx = t => [p + (r - p) * t, q + (s - q) * t], [a, b] = [mx(k / 2), mx((k + 1) / 2)], o = (w, z) => [u + w[0] * z, v + w[1] * z]; cell(o(a, 1), o(b, 1), o(b, .8), o(a, .8)); } }
    const g = new THREE.BufferGeometry(), c = P.length / 3, mat = paintMaterial({ name: '本町标线', tex: 'TEX_M4_Stone', span: 1.3, side: 'double', sway: false, body: 'if (brk < .34) discard; base = vec3(.62, .61, .57) * (.92 + .16 * brk); if (d > 125.0) discard;' }); mat.polygonOffset = true; mat.polygonOffsetFactor = -4; mat.polygonOffsetUnits = -4;
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(c * 4).fill(128), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(c * 4), 4, true)); g.setIndex(I); const m = new THREE.Mesh(g, mat); m.name = '本町标线'; m.renderOrder = 4; group.add(m); }

  // —— 近景和剪影：都是成批的实例，镜头走出几米重排一次 ——
  const sets = [], m4 = new THREE.Matrix4(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), one = V(1, 1, 1), Z = V(0, 0, 1), Y = V(0, 1, 0), poseOf = s => m4.compose(V(s.x, s.y, s.z), q1.setFromAxisAngle(Z, s.yaw).multiply(q2.setFromAxisAngle(Y, -Math.atan(s.tip))), one);
  const faded = new Map(), fading = (m, r) => { const p = m.userData.paint; if (!p) return m; const id = m.uuid + r; if (!faded.has(id)) faded.set(id, paintMaterial({ ...p, name: m.name, fade: r })); return faded.get(id); };
  const batch = (kind, o, list, r0, r1, mat) => { const meshes = o.parts.map(p => { const m = new THREE.InstancedMesh(p.geometry, mat ? mat(r1) : r1 >= (SEEN[kind] || REST) ? fading(p.material, r1) : p.material, list.length); m.name = `本町/${kind}/${p.mat}`; m.frustumCulled = false; m.castShadow = !mat && kind !== 'Bulb'; m.count = 0; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); group.add(m); return m; }); sets.push({ kind, list, r0, r1, meshes, pose: list.map(s => poseOf(s).clone()) }); return meshes; };
  // 剪影上记了 occ = 1 的面是灯，天擦黑就亮
  const dim = new Map(), shade = r => { if (!dim.has(r)) dim.set(r, paintMaterial({ name: '本町远景', side: 'double', sway: false, fade: r, body: 'float win = step(.9, occ); occ = 0.0; brk = .5;', tail: 'c = mix(c, vec3(1.0, .82, .52) * 1.08, win * smoothstep(.06, .32, wbNight));' })); return dim.get(r); };
  let state = 0, ready = null, sig = null; const byKind = new Map(); for (const s of items) byKind.has(s.kind) ? byKind.get(s.kind).push(s) : byKind.set(s.kind, [s]);
  const raise = async () => {
    const [near, far, more] = await Promise.all([loadPack('honcho'), loadPack('honcho_far'), loadPack('jstreet_hd').catch(() => ({ objects: {}, cols: [], walks: [], marks: [] }))]);
    for (const [kind, list] of byKind) {
      const pack = BORROW.has(kind) ? more : near, o = pack.objects[kind]; if (!o) { console.warn('本町通缺一件：', kind); continue; } const lo = far.objects[kind + '_far'], seen = SEEN[kind] || REST, swap = lo ? SWAP[kind] || LOD : seen;
      const meshes = batch(kind, o, list, 0, swap); if (lo) batch(kind, lo, list, swap, seen, shade); if (kind === 'Signal') sig = meshes.map(m => [m, /Sig([RYG])$/.exec(m.name)?.[1]]).filter(([, k]) => k);
      // 挡人的盒子、能站的棚顶、灯：都从资产包里读，换到每一件的位置上
      const e = o.matrix.elements, own = c => c.name.startsWith(`COL_${kind}_`), cols = pack.cols.filter(own), walks = pack.walks.filter(w => w.name.startsWith(`WALK_${kind}_`)), lit = pack.marks.filter(m => m.kind === 'lantern' && m.props?.of === kind);
      list.forEach((s, i) => { const c = Math.cos(s.yaw), t = Math.sin(s.yaw), to = (x, y) => [s.x + (x - e[12]) * c - (y - e[13]) * t, s.y + (x - e[12]) * t + (y - e[13]) * c], up = x => s.z + (x - e[12]) * s.tip - e[14];
        for (const b of cols) colliders.addBox({ c: [...to(b.c[0], b.c[1]), up(b.c[0]) + b.c[2]], h: b.h, yaw: b.yaw + s.yaw });
        for (const w of walks) { const tri = []; for (let k = 0; k < w.tri.length; k += 3) tri.push(...to(w.tri[k], w.tri[k + 1]), up(w.tri[k]) + w.tri[k + 2]); colliders.addWalk({ tri }); }
        const few = /^Arcade/.test(kind) ? i % 2 ? [] : lit : /^Hang/.test(kind) ? [] : lit.slice(0, 1); for (const m of few) addLamp({ pos: V(...to(m.p[0], m.p[1]), up(m.p[0]) + m.p[2]), reach: +m.props.reach || 6 }); });
    }
    state = 2; last.x = 1e9;
  };
  const call = () => { if (!state) { state = 1; ready = raise().catch(e => { console.warn('本町通的街道件没有载入：', e); state = 3; }); } return ready; };

  // 行人躲东西看的是 street.spots：柱子、灯杆、自行车和店门口摆的货都报上去。等别的模块（停车）都排好了再报，不然整条街的路边都停不了车
  const report = () => { if (!street?.spots) return; const tell = (u, v, kind = 'HonPost') => { const [x, y] = at(u, v); street.spots.push({ kind, x, y, z: top(u, v), yaw }); };
    for (const s of items) { if (/^(Bulb|Hang|Torii|Banner|Lot)/.test(s.kind)) continue; const side = Math.sign(s.v); if (/^Arcade/.test(s.kind)) tell(s.u, side * 6); else if (s.kind.startsWith('Bike')) for (const e of [-.6, 0, .6]) tell(s.u + e, s.v); else tell(s.u, s.v, BORROW.has(s.kind) ? s.kind + '本町' : 'HonPost'); }
    for (const s of items) if (s.kind === 'Torii') for (const v of [-7.6, 7.6]) for (const e of [-.4, .4]) tell(s.u + e, v); for (const [u, side, w] of plan.props) for (const e of [-.42, -.2, .22, .42]) tell(u + e * w, side * 8.42); };

  // 停车场里的车：和路边停着的车是同一批（drive.js），能开走
  const park = () => { for (const [k, u, v, lift, turn, tone] of plan.cars || []) { const [x, y] = at(u, v); if (ctx.drive.S[k]) ctx.drive.parked.push({ k, x, y, z: top(u, v) + lift, yaw: yaw - Math.sign(v) * Math.PI / 2 + turn, pitch: 0, roll: 0, tone: Math.floor(tone * 97), moved: true }); } };
  const last = V(1e9), hue = new THREE.Color(); let told = false, blink = 0, on = false, stood = false;
  return { group, items, plan, at, uv, get state() { return state; }, ready: (x, y) => away({ x, y }) < 420 ? call() : null, update(dt) {
    if (!told) { told = true; report(); for (const [u, v] of rim) { const [x, y] = at(u, v); street?.spots?.push({ kind: 'HonPost', x, y, z: top(u, v), yaw }); } } if (!stood && ctx.drive) { stood = true; park(); } const e = camera.position, far = away(e); if (far < LOAD) call(); group.visible = far < 1100; if (!group.visible || state !== 2) return;
    if (last.distanceToSquared(e) > 30) { last.copy(e); for (const s of sets) { let k = 0; s.list.forEach((p, i) => { const r = Math.hypot(p.x - e.x, p.y - e.y, p.z - e.z); if (r < s.r0 || r >= s.r1 + (s.r1 >= (SEEN[s.kind] || REST) ? 6 : 0)) return; for (const m of s.meshes) m.setMatrixAt(k, s.pose[i]); k++; }); for (const m of s.meshes) { m.count = k; m.visible = k > 0; if (k) m.instanceMatrix.needsUpdate = true; } } blink = 0; }
    if (sig && (blink -= dt) < 0) { blink = .62; on = !on; for (const [m, k] of sig) { for (let i = 0; i < m.instanceMatrix.count; i++) m.setColorAt(i, hue.setScalar(k === 'Y' && on ? 1 : .16)); m.instanceColor.needsUpdate = true; } } // 小路口的灯只闪黄
  } };
}
