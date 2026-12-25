import * as THREE from 'three';
import { bindLight, lightGLSL, light, addLamp } from './light.js';
import { siteGLSL } from './land.js';
import { tile } from './paint.js';
import { loadPack, build } from './pack.js';
import { makeSmoke } from './village.js';
import { ripple } from './water.js';
import { roofGaps } from './colliders.js';

// 河口湖北岸的温泉旅馆「青湾荘」：本馆、前庭（ryokan 包）和三级台地的露天温泉（rotenburo 包），隔着湖正对富士山。
// 这里管会动的部分：各池的水色与倒影、热气、热汤瀑布、鹿威し、漂着的柚子、雪天才来的猴子、自动拉门、泡汤和换浴衣。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, TAU = Math.PI * 2, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
// 每池的水：tint 浅处、deep 深处的颜色，milk 有多浑，steam 汽有多浓
const POOLS = {
  iwa: { name: '岩の湯', tint: [.150, .420, .385], deep: [.052, .235, .240], milk: .35, steam: 1 }, nyuto: { name: '乳の湯', tint: [.640, .765, .750], deep: [.430, .620, .625], milk: 1, steam: 1.25 }, hinoki: { name: '檜の湯', tint: [.260, .400, .300], deep: [.130, .275, .215], milk: .22, steam: .9 },
  tsubo1: { name: '壺湯', tint: [.420, .480, .360], deep: [.240, .330, .250], milk: .5, steam: .8 }, tsubo2: { name: '壺湯', tint: [.300, .430, .440], deep: [.150, .285, .315], milk: .5, steam: .8 }, mugen: { name: '無限の湯', tint: [.105, .385, .430], deep: [.036, .205, .290], milk: .28, steam: .9 },
  ashi: { name: '足湯', tint: [.205, .410, .375], deep: [.100, .270, .260], milk: .25, steam: .5 }, uchiyu: { name: '内湯', tint: [.225, .400, .350], deep: [.110, .265, .240], milk: .25, steam: .7 } };
const SAY = ['「呼——」肩膀一沉进水里，整个人都化开了。', '热气往上飘，雪往下落，在半空里碰到就不见了。', '对岸的富士山像是也在泡汤。', '水从竹筒里流下来，咚地响了一声。'];

// 热气：src 是一处处 [x, y, z, 大小]。温泉旅馆、银山温泉都用它
export function makeSteam(src, layer) {
    const PER = 2, N = src.length * PER, g = new THREE.InstancedBufferGeometry(), A = new Float32Array(N * 4), B = new Float32Array(N * 2); src.forEach((s, i) => { for (let k = 0; k < PER; k++) { A.set([s[0], s[1], s[2], (k + Math.random() * .8) / PER], (i * PER + k) * 4); B.set([Math.random(), s[3]], (i * PER + k) * 2); } });
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(B, 2)); g.instanceCount = N;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '汤气', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({}),
      vertexShader: `${lightGLSL} attribute vec4 iA; attribute vec2 iB; varying vec2 vQ; varying vec3 vP; varying float vL, vS, vA; void main() { float life = fract(iA.w + wbTime * mix(.075, .125, iB.x)), rise = (1.0 - pow(1.0 - life, 1.6)) * mix(1.3, 2.5, iB.x) * iB.y; vL = life; vS = iB.x * 61.0; vec2 blow = wbWindDir * life * life * 1.5 * (.5 + .5 * wbGust(iA.xy)) * wbWindPower;
        vec3 c = iA.xyz + vec3(blow + vec2(sin(life * 5.0 + vS), cos(life * 4.0 + vS * 1.7)) * .28, .12 + rise); float size = mix(.38, 1.35, pow(life, .75)) * iB.y, d = distance(c, cameraPosition); vec3 v = normalize(cameraPosition - c), s = normalize(cross(vec3(0., 0., 1.), v)), u = cross(v, s); vQ = position.xy; vP = c + (s * position.x * 1.15 + u * position.y) * size;
        vA = smoothstep(0.0, .16, life) * (1.0 - smoothstep(.42, 1.0, life)) * smoothstep(1.4, 6.5, d) * (.55 + .45 * wbSnow.x) * mix(1.0, .55, smoothstep(40.0, 140.0, d)); gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (vA < .01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
      fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying float vL, vS, vA; void main() { float k = wbSnN(vQ * 1.25 + vec2(vS, vS * .3 - wbTime * .22)) * .62 + wbSnN(vQ * 2.9 + vec2(vS * 1.7, -wbTime * .35)) * .38, r = length(vQ), e = 1.0 - r + (k - .5) * .85, a = smoothstep(.05, .80, e) * smoothstep(1.0, .72, r) * vA * .30; if (a < .006) discard; // 团团的软边，不拉丝
        vec3 c = mix(mix(wbShade * 1.7, wbMid, .55) * vec3(.94, .98, 1.02), wbLight * vec3(.97, .98, .97), smoothstep(.30, .66, k + vQ.y * .22)); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a);
        #include <colorspace_fragment>
      }` })); m.name = '汤气'; m.frustumCulled = false; m.renderOrder = 6; m.layers.set(layer); return m;
}
// 落下来的水：一条条往下跑的白绿笔触。返回 (标记, 宽, 高, 往外冲多远) → 网格
export function makeFalls(layer) {
  const fallMat = new THREE.ShaderMaterial({ name: '热汤瀑布', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbDab: { value: tile('TEX_M4_Stonehouse_Water_brk.jpg', false) } }), vertexShader: 'varying vec2 vU; varying vec3 vP; attribute float aL; varying float vH; void main() { vU = uv; vH = aL; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL} uniform sampler2D wbDab; varying vec2 vU; varying vec3 vP; varying float vH; void main() { float t = wbTime, a1 = texture2D(wbDab, vec2(vU.x * 1.1, vU.y * .33 - t * .95 - vU.y * vU.y * .04)).r, a2 = texture2D(wbDab, vec2(vU.x * 2.7 + .4, vU.y * .75 - t * 1.7)).r, e = vH, k = a1 * .6 + a2 * .4, vis = wbVis(vP, vec3(0.0, 0.0, 1.0)); float body = smoothstep(.0, .16, e + (a1 - .5) * .24); if (body < .05) discard;
      vec3 c = mix(vec3(.34, .60, .58), vec3(.72, .87, .86), smoothstep(.40, .50, k)); c = mix(c, vec3(1.0), smoothstep(.56, .64, k)); c = c * mix(wbShade * 1.5, wbLight, .35 + .65 * vis); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), body * mix(.62, .95, smoothstep(.45, .6, k)));
      #include <colorspace_fragment>
    }` });
  return Object.assign((m, w, h, out) => { const n = 9, k = Math.max(2, Math.ceil(w / .25)), P = [], U = [], L = [], I = []; for (let j = 0; j <= n; j++) for (let i = 0; i <= k; i++) { const s = j / n, x = (i / k - .5) * w * (1 - .12 * s) + Math.sin(i * 2.1 + j) * .012, z = -h * s, y = -out * Math.sqrt(s) - .03 * Math.sin(i * 1.7); P.push(x, y, z); U.push(x, -z); L.push(Math.min(1, Math.min(i, k - i) / k * 5 + (w < .2 ? .6 : 0)) ); if (i < k && j < n) { const a = j * (k + 1) + i; I.push(a, a + 1, a + k + 2, a, a + k + 2, a + k + 1); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aL', new THREE.Float32BufferAttribute(L, 1)); g.setIndex(I); const q = new THREE.Mesh(g, fallMat); q.position.copy(m.pos); q.rotation.z = m.yaw; q.renderOrder = 4; q.layers.set(layer); return q; }, { mat: fallMat });
}

// 汤池的水面。P：{ tint, deep, milk }；falls：热汤落进来的几处。温泉旅馆、银山温泉共用
export const poolMat = (water, falls) => P => new THREE.ShaderMaterial({ name: '汤池', transparent: true, side: THREE.DoubleSide, uniforms: bindLight({ ...water.shared, uTint: { value: new THREE.Vector3(...P.tint) }, uDeep: { value: new THREE.Vector3(...P.deep) }, uMilk: { value: P.milk }, uFalls: falls }),
    vertexShader: 'varying vec3 vP; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL}${siteGLSL}${water.glsl} uniform vec3 uTint, uDeep; uniform float uMilk; uniform vec4 uFalls[8]; varying vec3 vP;
      void main() {
        vec2 p = vP.xy; vec3 V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime, vis = wbVis(vP, vec3(0.0, 0.0, 1.0)), graze = pow(1.0 - max(V.z, 0.0), 2.4), nearK = 1.0 - smoothstep(10.0, 40.0, d);
        float b = texture2D(wbBrush, p / 1.9 + vec2(t * .013, -t * .010)).r, t1 = texture2D(wbDab, vec2(p.x / 2.6 + t * .012, p.y / 6.4 - t * .016)).r, t2 = texture2D(wbDab, vec2(p.y / 1.3, p.x / 3.1 + t * .021) + .37).r, swell = wbN2(p * .75 + vec2(t * .08, -t * .06)) * .6 + wbN2(p * 1.9 - t * .10) * .4;
        // 热汤落下的地方：一圈圈往外推的波、翻着的白沫
        float foam = 0.0, push = 0.0; for (int i = 0; i < 8; i++) { vec4 q = uFalls[i]; if (q.w <= 0.0 || abs(q.z - vP.z) > 6.0 || q.z < vP.z - .3) continue; float r = distance(p, q.xy), k = 1.0 - smoothstep(q.w, q.w * 5.0, r); push += sin(r * 9.0 - t * 7.0) * k; foam = max(foam, 1.0 - smoothstep(q.w * .35, q.w * 1.5, r + (b - .5) * .9)); foam = max(foam, .55 * k * smoothstep(.72, .92, sin(r * 7.0 - t * 5.0 + b * 3.0))); }
        float w1 = floor((mix(t1, t2, nearK * .55) - .5) * 9.0 + .5) / 9.0; vec2 wob = vec2(w1 * .010 + push * .006, abs(w1) * .024 + push * .008);
        vec3 sky = mix(mix(wbSkyLow, wbSkyMid, smoothstep(.02, .30, V.z)), wbSkyTop, smoothstep(.25, .85, V.z) * .8), refl = abs(vP.z - wbMirrorZ) < .12 ? wbReflect(vP, V, vec3(0.0, 0.0, 1.0), wob) : sky * .72;
        vec3 c = mix(uDeep, uTint, wbCut2(swell + (b - .5) * .22, .50) * .62 + .38 * smoothstep(.2, .8, swell)); c = mix(c, uTint * 1.22, wbCut2(t2 + (b - .5) * .3, .74) * .28 * (1.0 - uMilk * .5)); c = mix(c * vec3(.46, .56, .66), c * 1.04, vis) * wbMoodMul(vis);
        c = mix(c, refl, clamp(mix(.26, .10, uMilk) + graze * mix(.62, .46, uMilk), 0.0, .88)); vec3 white = mix(mix(wbShade * 1.8, wbSkyLow * .66, .45), wbLight * vec3(.93, .96, .95), vis);
        c = mix(c, white, clamp(foam, 0.0, 1.0) * wbCut2(b + foam * .3, .50) * .92); c = mix(c, white, wbRingLines(p) * .85); c = mix(c, white, .10 + .12 * swell * (1.0 - nearK * .4)); // 水面浮着薄薄一层汽
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), clamp(mix(.74, .975, uMilk) + graze * .26 + foam * .3, 0.0, 1.0));
        #include <colorspace_fragment>
      }` });

export async function createOnsen(ctx) {
  const { scene, camera, terrain, colliders, interact, fx, hero, water, body } = ctx, f = terrain.fuji, S = f?.onsen; if (!S) return null;
  const [inn, bath] = await Promise.all(['ryokan', 'rotenburo'].map(n => loadPack(n).catch(e => { console.warn(`温泉旅馆的 ${n} 没有载入：`, e); return { objects: {}, cols: [], walks: [], marks: [] }; }))), group = new THREE.Group(), still = new THREE.Group(), snowy = new THREE.Group(); group.name = '温泉旅馆'; still.name = '温泉旅馆不动件'; snowy.name = '温泉旅馆的雪'; scene.add(group, still, snowy);
  const cs = Math.cos(S.yaw), sn = Math.sin(S.yaw), to = (x, y, z = 0) => V(S.x + x * cs - y * sn, S.y + x * sn + y * cs, S.z + z), base = new THREE.Matrix4().makeRotationZ(S.yaw).setPosition(S.x, S.y, S.z);
  const put = (o, parent, at = null) => { const g = build(o); if (at) { g.position.copy(at.pos); g.rotation.set(0, 0, at.yaw); } else g.applyMatrix4(base); g.updateMatrixWorld(true); parent.add(g); return g; };
  const marks = [...inn.marks, ...bath.marks].map(m => ({ ...m, pos: to(...m.p), yaw: m.yaw + S.yaw })), of = k => marks.filter(m => m.name.startsWith('MARK_' + k + '_'));

  // —— 摆进世界 ——
  const doors = [], hang = [], floats = [], monkeys = [], pools = [], curtains = []; let tube = null;
  for (const pack of [inn, bath]) {
    for (const o of Object.values(pack.objects)) {
      if (o.name.startsWith('MONKEY_')) monkeys.push(o); else if (o.name.startsWith('WATER_')) pools.push(o); else if (/^(SNOW|WINTER)_/.test(o.name)) put(o, snowy);
      else if (o.name.startsWith('DOOR_')) { const g = put(o, group); doors.push({ g, rest: g.position.clone(), yaw: g.rotation.z, slide: +o.props.slide || 0, open: +o.props.open || 1.5, t: 0, solids: [] , name: o.name }); }
      else if (o.name.startsWith('FLOAT_')) { const g = put(o, group); floats.push({ g, home: g.position.clone(), v: V(), ph: floats.length * 1.9, r0: g.rotation.z }); }
      else if (o.name.startsWith('NOREN_')) curtains.push(o);
      else if (o.name === 'SHISHI_tube') tube = put(o, group); else if (o.name.startsWith('LANTERN_') && hang.length < 24) { const g = put(o, group); hang.push({ g, q: g.quaternion.clone(), ph: hang.length * 1.3 }); }
      else { const g = put(o, still); g.traverse(m => { if (m.isMesh) m.userData.still = true; }); }
    }
    for (const c of pack.cols) { const p = to(...c.c), s = colliders.addBox({ c: [p.x, p.y, p.z], h: c.h, yaw: c.yaw + S.yaw }), d = doors.find(q => c.name.includes(q.name)); if (d) d.solids.push(s); }
    for (const w of pack.walks) { const tri = []; for (let k = 0; k < w.tri.length; k += 3) { const p = to(w.tri[k], w.tri[k + 1], w.tri[k + 2]); tri.push(p.x, p.y, p.z); } colliders.addWalk({ tri }); }
    colliders.addRoof(roofGaps(Object.values(pack.objects).filter(o => /^(RYOKAN_(roof|body)|COURT_gate|CORRIDOR|BATH_house|GAZEBO)$/.test(o.name)), pack.cols, pack.walks, { walls: 3.6 }), S.x, S.y, S.z, S.yaw); // 资产里只给了一楼的天花板，往上的屋面和阁楼墙照模型补
  }
  for (const o of curtains) ctx.drapes.add(o, new THREE.Matrix4().multiplyMatrices(base, o.matrix)); // 门帘：人穿过去会掀开。要等地板登记好了再挂，才知道离地多高
  // 屋顶有些地方没做下表面，从正上方看会漏：在本馆和汤屋的天花板高处各藏一块只投影、不显示的板，屋里就落不到雪
  for (const [x, y, w, d, z] of [[0, 11, 33.6, 17.6, 3.0], [-16.5, -9.5, 8.4, 6.4, 3.2]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, .1), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); m.castShadow = true; m.position.copy(to(x, y, z)); m.rotation.z = S.yaw; m.layers.enable(ctx.NO_MIRROR); group.add(m); }
  // 可走面按简化网格给的，和画出来的石板、苔地、榻榻米会差几厘米。这里把贴着可走面、朝上的那些可见面也登记成能踩的，脚就正好落在看得见的那一层上
  { const tri = [], a = V(), b = V(), c = V(), n = V(), e1 = V(), e2 = V(), m4 = new THREE.Matrix4(); for (const pack of [inn, bath]) for (const o of Object.values(pack.objects)) { if (!/^(GROUND_|ROCKS|RYOKAN_in|RYOKAN_body|CORRIDOR|BATH_house)/.test(o.name)) continue; m4.multiplyMatrices(base, o.matrix); for (const q of o.parts) { const p = q.geometry.attributes.position, ix = q.geometry.index; for (let i = 0; i < ix.count; i += 3) { a.fromBufferAttribute(p, ix.getX(i)); b.fromBufferAttribute(p, ix.getX(i + 1)); c.fromBufferAttribute(p, ix.getX(i + 2)); n.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a)); const l = n.length(); if (n.z < l * .72 || l < 2e-4) continue; a.applyMatrix4(m4); b.applyMatrix4(m4); c.applyMatrix4(m4); const x = (a.x + b.x + c.x) / 3, y = (a.y + b.y + c.y) / 3, z = (a.z + b.z + c.z) / 3, g = colliders.floor(x, y, z + .02, 0); if (z - g > .004 && z - g < .20) tri.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z); } } } colliders.addWalk({ tri }); }
  for (const m of of('lantern')) addLamp({ pos: m.pos, reach: +m.props?.reach || 6.5 }); { const s = of('smoke'); if (s.length) { const k = makeSmoke(s.map(m => ({ x: m.pos.x, y: m.pos.y, z: m.pos.z, w: 1.2 }))); k.layers.set(1); group.add(k); } }

  // —— 汤池的水面 ——
  const falls = { value: Array.from({ length: 8 }, () => new THREE.Vector4(0, 0, -1e4, 0)) }; let fn = 0; const drop = (p, r) => { if (fn < 8) falls.value[fn++].set(p.x, p.y, p.z, r); };
  const surface = poolMat(water, falls);
  const tubs = pools.map(o => { const id = o.name.slice(6), P = POOLS[id] || POOLS.iwa, g = new THREE.Group(); for (const q of o.parts) { const m = new THREE.Mesh(q.geometry, surface(P)); m.renderOrder = 3; m.layers.set(ctx.NO_MIRROR); g.add(m); } g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(base, o.matrix)); g.updateMatrixWorld(true); group.add(g); const box = new THREE.Box3().setFromObject(g, true), c = box.getCenter(V()), r = Math.max(box.max.x - box.min.x, box.max.y - box.min.y) / 2; (water.pools ||= []).push({ x: c.x, y: c.y, z: c.z, r }); return { id, P, g, o, c, r, z: c.z }; }), tubAt = p => tubs.reduce((a, t) => { const d = Math.hypot(t.c.x - p.x, t.c.y - p.y) - t.r; return !a || d < a[0] ? [d, t] : a; }, null)?.[1];
  // 站在水里：各池的水面高度（人走进去会溅水、留水圈，不会在水底留脚印）
  const ray = new THREE.Raycaster(), inTub = (x, y) => { for (const t of tubs) if (Math.hypot(x - t.c.x, y - t.c.y) < t.r + .1) { for (const [a, b, c] of t.tris ||= (() => { const out = []; t.g.traverse(m => { if (!m.isMesh) return; const p = m.geometry.attributes.position, ix = m.geometry.index, v = i => V().fromBufferAttribute(p, ix.getX(i)).applyMatrix4(m.matrixWorld); for (let i = 0; i < ix.count; i += 3) out.push([v(i), v(i + 1), v(i + 2)]); }); return out; })()) { const s = (u, v) => (v.x - u.x) * (y - u.y) - (v.y - u.y) * (x - u.x), q = s(a, b), w = s(b, c), e = s(c, a); if (q >= 0 && w >= 0 && e >= 0 || q <= 0 && w <= 0 && e <= 0) return t; } } return null; }; void ray;
  { const old = terrain.water, near = p => Math.abs(p[0] - S.x) < 34 && Math.abs(p[1] - S.y) < 40; terrain.water = (x, y) => { if (near([x, y])) { const t = inTub(x, y); if (t) return t.z; const l = old(x, y); if (l > terrain.NONE + 1) { const v = -(x - S.x) * sn + (y - S.y) * cs, u = (x - S.x) * cs + (y - S.y) * sn; if (Math.abs(u) < 24 && v > -27 && v < 24) return terrain.NONE; } return l; } return old(x, y); }; }

  ctx.spa = (x, y) => Math.abs(x - S.x) < 34 && Math.abs(y - S.y) < 40 && !!inTub(x, y);

  // —— 热气：每池按大小撒几处，加上标记的浓汽点。冷天更浓 ——
  { const src = []; for (const t of tubs) { const n = Math.max(2, Math.round(t.r * t.r * .34 * t.P.steam)); let got = 0; for (let i = 0; i < n * 9 && got < n; i++) { const a = Math.random() * TAU, r = Math.sqrt(Math.random()) * t.r, x = t.c.x + Math.cos(a) * r, y = t.c.y + Math.sin(a) * r; if (inTub(x, y) === t) { got++; src.push([x, y, t.z, .7 + Math.min(t.r, 5) * .22]); } } } for (const m of of('steam')) src.push([m.pos.x, m.pos.y, m.pos.z, +(m.props?.size) || 1]);
    group.add(makeSteam(src, ctx.NO_MIRROR)); }

  // —— 瀑布和竹管出水：一条条往下跑的白绿笔触 ——
  const fall = makeFalls(ctx.NO_MIRROR), pour = (m, w, h, out) => { group.add(fall(m, w, h, out)); drop(V(m.pos.x + Math.sin(m.yaw) * out, m.pos.y - Math.cos(m.yaw) * out, m.pos.z - h + .1), Math.max(.16, w * .42)); };
  for (const m of of('fall')) pour(m, +m.props?.w || 1, +m.props?.h || 1.3, .32); for (const m of of('spout')) { const z = m.props?.to !== undefined ? m.p[2] - m.props.to : .5; pour(m, .07, clamp(Math.abs(z), .1, 2), .10); }

  // —— 雪猴 ——
  const homes = of('monkey').sort((a, b) => a.name.localeCompare(b.name, 'en', { numeric: true })); monkeys.sort((a, b) => a.name.localeCompare(b.name, 'en', { numeric: true })); const troop = new THREE.Group(); troop.name = '雪猴'; group.add(troop); const apes = monkeys.map((o, i) => { const m = homes[i]; if (!m) return null; const g = put(o, troop, m); return { g, z: g.position.z, ph: i * 1.7, yaw: m.yaw, tub: !!inTub(m.pos.x, m.pos.y) }; }).filter(Boolean);
  if (apes.length) interact.add({ label: '看看雪猴', pos: () => { if (!troop.visible) return null; let b = null; for (const a of apes) { const d = a.g.position.distanceTo(hero.pos); if (!b || d < b[0]) b = [d, a]; } return b[0] < 3.4 ? V().copy(b[1].g.position).setZ(b[1].z + .5) : null; }, radius: 3.4, when: () => hero.state === 'ground' || hero.state === 'sit', action: h => { h.act?.('wave', 1.4); ctx.say(['雪猴眯着眼看了看她，又闭上了。', '小猴子抓着妈妈的背，偷偷探出头来。', '它往旁边挪了挪，让出一点热水。'][Math.floor(Math.random() * 3)], 4); } });

  // —— 泡汤、坐下、换衣 ——
  let soaking = null, wore = 'own', dry = 0; const wear = id => { ctx.wear?.(id); };
  for (const m of of('soak')) { const id = m.name.split('_')[2], foot = id === 'ashi'; interact.add({ label: foot ? '泡泡脚' : `泡${POOLS[id]?.name || '温泉'}`, pos: m.pos, radius: 1.9, when: () => hero.state === 'ground', action: h => { wore = ctx.wearing?.() === 'bath' ? wore : ctx.wearing?.() || 'own'; soaking = { id, t: 0, said: 0, foot }; if (!foot) wear('bath'); h.sit(m.pos.clone().sub(V(0, 0, .42)), m.yaw - Math.PI / 2, true); for (let i = 0; i < 3; i++) setTimeout(() => ripple(m.pos.x, m.pos.y, 1), i * 160); fx.emit('sound', { id: 'wade', pos: m.pos, gain: .8 }); } }); }
  for (const m of of('seat')) interact.add({ label: '坐一会儿', pos: m.pos, radius: 1.35, when: () => hero.state === 'ground', action: h => h.sit(m.pos.clone().sub(V(0, 0, m.props?.high ?? .42)), m.yaw - Math.PI / 2) });
  const robeAt = of('yukata')[0]?.pos || to(9, 13, 1.4); interact.add({ label: () => ctx.wearing?.() === 'yukata' ? '换回自己的衣服' : '换上浴衣', pos: () => ctx.wear ? robeAt : null, radius: 2.1, when: () => hero.state === 'ground', action: h => { const on = ctx.wearing?.() === 'yukata'; h.act?.('push', .8, robeAt); ctx.veil(() => wear(on ? 'own' : 'yukata')); fx.emit('sound', { id: 'rustle', pos: robeAt }); if (!on) ctx.say('换好浴衣，木屐踩在石板上，嗒、嗒。', 4); } });
  fx.on('takeoff', () => { if (ctx.wearing?.() !== 'own') wear('own'); });

  // —— 旅馆里的人 ——
  const low = m => m.pos.z - colliders.floor(m.pos.x + Math.cos(m.yaw - Math.PI / 2) * .5, m.pos.y + Math.sin(m.yaw - Math.PI / 2) * .5, m.pos.z + .02, .02) < .2; // 脚前面的地和座位差不多高（坐垫）：跪坐，不是坐椅子
  const CAST = ['KimonoF', 'HikerM', 'GrandpaM', 'TouristF', 'KimonoF', 'GrandmaF', 'TouristM', 'Mother', 'HikerF'], ROLE = { okami: 'KimonoF', nakai: 'KimonoF', sweeper: 'GrandmaF', cook: 'CookM' }, crowd = of('guest').filter(m => !m.props?.bath).map((m, i) => ({ kind: ROLE[m.props?.role] || CAST[i % CAST.length], clip: { sit: low(m) ? 'kneel' : 'sit', bow: 'idle', work: 'work', idle: 'idle' }[m.props?.pose] || 'idle', x: m.pos.x, y: m.pos.y, z: m.props?.pose === 'sit' ? m.pos.z - (low(m) ? 0 : .42) : colliders.floor(m.pos.x, m.pos.y, m.pos.z + .12, .1), yaw: m.yaw - Math.PI / 2 }));

  // 院子里的厚雪：积起来以后人踩在雪面上，化了再踩回地面。只取贴着地的那些面，石头、灯笼顶上的不算
  const crust = []; let laid = null; snowy.updateMatrixWorld(true); snowy.traverse(m => { if (!m.isMesh || !/SNOW_(garden|court)/.test(m.name)) return; const p = m.geometry.attributes.position, ix = m.geometry.index, a = V(), b = V(), c = V(), n = V(), e = V(); for (let i = 0; i < ix.count; i += 3) { a.fromBufferAttribute(p, ix.getX(i)).applyMatrix4(m.matrixWorld); b.fromBufferAttribute(p, ix.getX(i + 1)).applyMatrix4(m.matrixWorld); c.fromBufferAttribute(p, ix.getX(i + 2)).applyMatrix4(m.matrixWorld); n.crossVectors(e.subVectors(b, a), V().subVectors(c, a)); if (n.z <= 0 || n.z < n.length() * .55) continue; const x = (a.x + b.x + c.x) / 3, y = (a.y + b.y + c.y) / 3, z = (a.z + b.z + c.z) / 3, g = colliders.floor(x, y, z + .05, 0); if (z - g < .34 && z - g > -.02) crust.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z); } });

  // —— 每帧 ——
  const mid = to(0, 0), turnQ = new THREE.Quaternion(), X = V(1, 0, 0); let tip = 0, knocked = false, gurgle = 0; const tubeQ = tube?.quaternion.clone();
  // 沿湖的小路：碎石铺面，隔一段一盏灯。地面画法交给庭院图
  const path = S.path, ground = to(0, 5.5), stones = [[ground.x, ground.y, 49, 68, S.yaw, 0, 0, 0, 0, 0]]; /* 旅馆占的这块地不长草 */ for (let i = 1; i < path.length; i++) { const [ax, ay] = path[i - 1], [bx, by] = path[i], l = Math.hypot(bx - ax, by - ay); if (l > .1) stones.push([(ax + bx) / 2, (ay + by) / 2, l + 1.2, 2.3, Math.atan2(by - ay, bx - ax), 0, 0, 0, 1, 0]); }
  return {
    group, still, snowy, site: S, to, tubs, apes, doors, path: stones, people: () => hero.pos.distanceTo(mid) < 70 ? crowd : [], inside: (x, y, pad = 0) => { const dx = x - S.x, dy = y - S.y, u = dx * cs + dy * sn, v = -dx * sn + dy * cs; return Math.abs(u) < 25 + pad && v > -28 - pad && v < 40 + pad; }, inTub,
    update(dt, t) {
      const e = camera.position, d = Math.hypot(e.x - S.x, e.y - S.y); group.visible = d < 900; snowy.visible = d < 1400 && light.wbSnow.value.x > .12; troop.visible = light.wbSnow.value.x > .4; if (!group.visible) return;
      if (crust.length && !laid && light.wbSnow.value.x > .5) laid = colliders.addWalk({ tri: crust }); else if (laid && light.wbSnow.value.x < .45) { colliders.remove([], laid); laid = null; }
      const p = hero.pos; for (const q of doors) { const near = Math.hypot(q.rest.x - p.x, q.rest.y - p.y) < 2.1 && Math.abs(q.rest.z - p.z) < 2.6 || crowd.some(a => false); const was = q.t; q.t = damp(q.t, near ? 1 : 0, near ? 5 : 2.5, dt); if (near && was < .03 && q.t >= .03) fx.emit('sound', { id: 'door', pos: q.rest, gain: .4 }); if (q.slide) q.g.position.set(q.rest.x + Math.cos(q.yaw) * q.slide * q.t, q.rest.y + Math.sin(q.yaw) * q.slide * q.t, q.rest.z); else q.g.rotation.z = q.yaw + q.open * q.t; for (const s of q.solids) s.enabled = q.t < .4; }
      if (d < 120) { const blow = ctx.wind.power.value; for (const l of hang) l.g.quaternion.copy(l.q).multiply(turnQ.setFromAxisAngle(X, Math.sin(t * 1.4 + l.ph) * .05 * blow)); for (const a of apes) { const s = Math.sin(t * 1.5 + a.ph); a.g.scale.set(1 + s * .006, 1 + s * .006, 1 + s * .012); if (a.tub) a.g.position.z = a.z + Math.sin(t * .9 + a.ph) * .008; } }
      for (const q of floats) { const at = q.g.position, dx = at.x - p.x, dy = at.y - p.y, l = Math.hypot(dx, dy); if (l < .75 && l > .01 && hero.wade > .05) { q.v.x += dx / l * dt * 1.6; q.v.y += dy / l * dt * 1.6; } q.v.x += (q.home.x - at.x) * dt * .05 + Math.sin(t * .3 + q.ph) * dt * .02; q.v.y += (q.home.y - at.y) * dt * .05 + Math.cos(t * .26 + q.ph) * dt * .02; q.v.multiplyScalar(Math.exp(-dt * .9)); const nx = at.x + q.v.x * dt, ny = at.y + q.v.y * dt; if (inTub(nx, ny)) { at.x = nx; at.y = ny; } else q.v.multiplyScalar(-.4); at.z = q.home.z + Math.sin(t * 1.6 + q.ph) * .012; q.g.rotation.set(Math.sin(t * 1.1 + q.ph) * .07, Math.sin(t * .9 + q.ph * 2) * .07, q.r0 + Math.sin(t * .13 + q.ph) * .8); }
      // 鹿威し：竹筒慢慢灌满，一头沉下去倒空，弹回来敲在石头上
      if (tube) { tip = (tip + dt) % 12; const a = tip < 9.6 ? smooth(tip, 6, 9.6) * .10 : tip < 10.0 ? .10 + smooth(tip, 9.6, 10.0) * .62 : tip < 10.9 ? .72 : tip < 11.08 ? .72 * (1 - (tip - 10.9) / .18) : .05 * Math.sin((tip - 11.08) * 40) * Math.exp(-(tip - 11.08) * 9); tube.quaternion.copy(tubeQ).multiply(turnQ.setFromAxisAngle(X, a)); if (tip > 11.08 && !knocked) { knocked = true; fx.emit('sound', { id: 'shishi', pos: tube.position, gain: .9 }); } if (tip < 1) knocked = false; }
      if ((gurgle -= dt) < 0 && fn) { gurgle = 1.5 + Math.random(); let b = null; for (let i = 0; i < fn; i++) { const q = falls.value[i], l = Math.hypot(q.x - p.x, q.y - p.y); if (!b || l < b[0]) b = [l, q]; } if (b[0] < 16) fx.emit('sound', { id: 'water', pos: V(b[1].x, b[1].y, b[1].z), gain: .34 * (1 - b[0] / 18) }); }
      if (soaking) { if (hero.state !== 'sit') { soaking = null; dry = 6; fx.emit('sound', { id: 'wade', pos: p, gain: .7 }); } else { soaking.t += dt; if (soaking.t > 2.5 && !soaking.said) { soaking.said = 1; ctx.say(soaking.foot ? '脚一伸进热水里，走了一天的路都不算什么了。' : SAY[Math.floor(Math.random() * SAY.length)], 5.5); } if (Math.random() < dt * .5) ripple(p.x + (Math.random() - .5) * .5, p.y + (Math.random() - .5) * .5, .5); } }
      else if (ctx.wearing?.() === 'bath') { dry -= hero.wade > .05 ? 0 : dt; const away = Math.hypot(p.x - S.x, p.y - S.y) > 46; if (away || dry <= 0) { wear(wore === 'bath' ? 'own' : wore); } }
    },
  };
}
