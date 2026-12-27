import * as THREE from 'three';
import { loadPack, build } from './pack.js';
import { roofGaps } from './colliders.js';
import { bindLight, lightGLSL, light, addLamp, season } from './light.js';
import { paintMaterial, tilesReady } from './paint.js';
import { siteGLSL } from './land.js';
import { makeSmoke } from './village.js';
import { makeSteam } from './onsen.js';
import { track } from './ways.js';
import { fallMaterial, sheets, splashes } from './falls.js';

const TILES = /Town_Tile|Town_Corr|M13_Tin|Hiwada|PG_Thatch|WT_Copper|WT_Straw/; // 这些材质是屋面

// 富士山周边照实物建的景点：河口湖站、过山车乐园、两座浅间神社、忍野八海、大石公园、白丝瀑布、鸣泽冰穴。
// 模型是 scripts/m13_*.py，位置和压平的场地在 scripts/m5_fuji.py 的 SIGHTS，种树、站人的点也由它从资产包里读出来写进 fuji.json。
// 每处有近景包和一份远景剪影（_far）。近景走到一公里半以内才下载，换上以前先登记好能站的面；传送过去之前先等 ready。
// 物体按名字认：WATER_ 水面，FALL_ 瀑布，WHEEL / GONDOLA 摩天轮和水车，COASTER + CAR 过山车，CUPS / CAROUSEL 转盘，FISH_ 鱼，BED_ 应季的花圃，其余不动。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Z = V(0, 0, 1), TAU = Math.PI * 2, LOAD = 1500, NEAR = 620, FINE = .125, SOFT = /(Plant|Moss|Cloth|Light|Water|Tone)$/;
const TINT = { default: [[.20, .42, .40], [.035, .20, .27]], wakuike: [[.16, .46, .50], [.015, .20, .38]], nakaike: [[.12, .44, .56], [.005, .13, .36]], nigoriike: [[.26, .42, .34], [.06, .22, .22]], wakutama: [[.20, .46, .42], [.03, .22, .28]], shiraito: [[.24, .52, .56], [.03, .25, .36]] };
const tinted = hex => { if (!hex) return null; const c = new THREE.Color(hex); return [[c.r, c.g, c.b], [c.r * .22, c.g * .42, c.b * .5]]; };
const BED = { spring: 'BED_tulip', summer: 'BED_lavender', autumn: 'BED_kochia', winter: 'BED_bare' };

export async function createSights(ctx) {
  const { scene, terrain, camera, colliders, interact, fx, hero } = ctx, f = terrain.fuji, all = Object.entries(f.sights || {}).map(([id, s]) => ({ id, ...s })), group = new THREE.Group(); group.name = '景点'; scene.add(group);
  const water = ([a, b], flow = [0, 0]) => new THREE.ShaderMaterial({ name: '泉水', transparent: true, uniforms: bindLight({ ...ctx.water.shared, uA: { value: V(...a) }, uB: { value: V(...b) }, uFlow: { value: new THREE.Vector2(...flow) } }), vertexShader: 'varying vec3 vP; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL}${siteGLSL}${ctx.water.glsl} uniform vec3 uA, uB; uniform vec2 uFlow; varying vec3 vP; void main() { vec3 N = vec3(0.0, 0.0, 1.0), e = normalize(cameraPosition - vP); vec2 p = vP.xy; float t = wbTime, d = distance(cameraPosition, vP), vis = wbVis(vP, N), a = texture2D(wbDab, (p - uFlow * t) / 5.3 + vec2(t * .018, -t * .011)).r, b = texture2D(wbDab, (p - uFlow * t * 1.3) / 1.7 - vec2(t * .03, t * .021)).r, k = a * .6 + b * .4, graze = pow(1.0 - max(e.z, 0.0), 3.0);
      vec3 body = mix(uB, uA, smoothstep(.35, .62, k * .7 + e.z * .32)) * mix(wbShade * 1.35, wbLight, .3 + .7 * vis), sky = mix(wbSkyLow, wbSkyMid, clamp(e.z * 1.6, 0.0, 1.0)); vec3 c = mix(body, sky, clamp(.10 + graze * .85 + smoothstep(.60, .66, k) * .10, 0.0, .92)); c += wbSunCol * smoothstep(.72, .78, k) * vis * .20;
      float foam = max(wbRingLines(p), wbBathe(p)) * .85; c = mix(c, mix(mix(wbShade * 1.8, wbSkyLow * .64, .45), wbLight * vec3(.92, .95, .94), vis), foam); // 蹚水、游泳荡开的涟漪和白沫，和河湖同一套
      gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), max(foam, mix(.52, .97, clamp(graze * 1.5 + smoothstep(30.0, 160.0, d) * .5, 0.0, 1.0))));
      #include <colorspace_fragment>
    }` });
  // 景点里的池子、小河也是真的水：能蹚、能游、溅得起水花。照水面网格登记，二十厘米一格
  const ponds = [], BIT = .2, wetland = terrain.water; terrain.water = (x, y) => { for (const q of ponds) { const i = Math.floor((x - q.x0) / BIT), j = Math.floor((y - q.y0) / BIT); if (i >= 0 && j >= 0 && i < q.nx && j < q.ny && q.on[j * q.nx + i]) return q.z; } return wetland(x, y); };
  const pond = m => m.traverse(q => { if (!q.isMesh) return; if (!ponds.length) { const spa = ctx.spa; ctx.spa = (x, y) => !!spa?.(x, y) || pooled(x, y); } const a = q.geometry.attributes.position, ix = q.geometry.index, P = [], v = V(); for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(q.matrixWorld); P.push([v.x, v.y, v.z]); } const x0 = Math.min(...P.map(p => p[0])), y0 = Math.min(...P.map(p => p[1])), nx = Math.ceil((Math.max(...P.map(p => p[0])) - x0) / BIT) + 1, ny = Math.ceil((Math.max(...P.map(p => p[1])) - y0) / BIT) + 1, on = new Uint8Array(nx * ny), z = P.reduce((s, p) => s + p[2], 0) / P.length;
    for (let t = 0; t < ix.count; t += 3) { const [A, B, C] = [0, 1, 2].map(k => P[ix.getX(t + k)]), den = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (Math.abs(den) < 1e-6) continue; const lo = k => Math.floor((Math.min(A[k], B[k], C[k]) - (k ? y0 : x0)) / BIT), hi = k => Math.ceil((Math.max(A[k], B[k], C[k]) - (k ? y0 : x0)) / BIT); for (let j = lo(1); j <= hi(1); j++) for (let i = lo(0); i <= hi(0); i++) { if (i < 0 || j < 0 || i >= nx || j >= ny) continue; const x = x0 + (i + .5) * BIT, y = y0 + (j + .5) * BIT, u = ((x - A[0]) * (C[1] - A[1]) - (y - A[1]) * (C[0] - A[0])) / den, w = ((B[0] - A[0]) * (y - A[1]) - (B[1] - A[1]) * (x - A[0])) / den; if (u >= -.01 && w >= -.01 && u + w <= 1.01) on[j * nx + i] = 1; } }
    ponds.push({ x0, y0, nx, ny, on, z, name: m.name }); });
  // 池子里不撒湖里的水草、石头和鱼，它自带
  const pooled = (x, y) => ponds.some(q => q.on[Math.floor((y - q.y0) / BIT) * q.nx + Math.floor((x - q.x0) / BIT)] && x >= q.x0 && x < q.x0 + q.nx * BIT);
  // 自带地面的场地：物体带 walk 的（地面、护岸石、铺石、屋基），低于 walk 米、朝上的硬面都能踩。照画出来的三角面量成 12.5 厘米一格的高度，踩着的面从它来；
  // 高出脚面一步的格子当墙，池壁、护岸石穿不过去；terrain.height 也从它来，潜水、镜头、影子都不会钻到地面底下
  const beds = [], under = terrain.height; terrain.height = (x, y) => { for (const q of beds) { const dx = x - q.x, dy = y - q.y; if (Math.abs(dx) > q.r || Math.abs(dy) > q.r) continue; const i = Math.round((dx * q.cos + dy * q.sin - q.x0) / FINE), j = Math.round((-dx * q.sin + dy * q.cos - q.y0) / FINE); if (i >= 0 && j >= 0 && i < q.nx && j < q.ny && q.low[j * q.nx + i] > -99) return q.z + q.low[j * q.nx + i]; } return under(x, y); };
  const bed = (s, list) => {
    const [x0, x1, y0, y1] = s.box.map((q, i) => q + (i & 1 ? FINE : -FINE)) /* 四周多留一圈空格，场地外面才不会被当成有面 */, nx = Math.round((x1 - x0) / FINE) + 1, ny = Math.round((y1 - y0) / FINE) + 1, h = new Float32Array(nx * ny).fill(-100), v = V();
    for (const o of list) for (const p of o.parts) { if (SOFT.test(p.mat)) continue; const at = p.geometry.attributes.position, ix = p.geometry.index.array, P = new Float32Array(at.count * 3); for (let i = 0; i < at.count; i++) v.fromBufferAttribute(at, i).applyMatrix4(o.matrix).toArray(P, i * 3);
      for (let t = 0; t < ix.length; t += 3) { const A = ix[t] * 3, B = ix[t + 1] * 3, C = ix[t + 2] * 3, ax = (P[A] - x0) / FINE, ay = (P[A + 1] - y0) / FINE, bx = (P[B] - x0) / FINE, by = (P[B + 1] - y0) / FINE, cx = (P[C] - x0) / FINE, cy = (P[C + 1] - y0) / FINE, den = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); if (den < 1e-6 || Math.max(P[A + 2], P[B + 2], P[C + 2]) > o.props.walk) continue;
        for (let j = Math.max(0, Math.ceil(Math.min(ay, by, cy) - .01)); j <= Math.min(ny - 1, Math.max(ay, by, cy) + .01); j++) for (let i = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - .01)); i <= Math.min(nx - 1, Math.max(ax, bx, cx) + .01); i++) { const u = ((i - ax) * (cy - ay) - (j - ay) * (cx - ax)) / den, w = ((bx - ax) * (j - ay) - (by - ay) * (i - ax)) / den; if (u < -.01 || w < -.01 || u + w > 1.01) continue; const z = P[A + 2] + u * (P[B + 2] - P[A + 2]) + w * (P[C + 2] - P[A + 2]), k = j * nx + i; if (z > h[k]) h[k] = z; } } }
    { const o = h.slice(); for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const k = j * nx + i; for (const d of [1, nx, nx + 1, nx - 1]) { const z = Math.min(o[k - d], o[k + d]); if (z > h[k]) h[k] = z; } } } // 石板、石头之间十来厘米的缝漏不下脚
    const about = (i, j, pick, z) => { for (let b = Math.max(0, j - 1); b <= Math.min(ny - 1, j + 1); b++) for (let a = Math.max(0, i - 1); a <= Math.min(nx - 1, i + 1); a++) z = pick(z, h[b * nx + a]); return z; };
    const on = Uint8Array.from(h, z => z > -99 ? 1 : 0), low = new Float32Array(nx * ny), mx = (nx + 1) >> 1, my = (ny + 1) >> 1, hi = new Float32Array(mx * my), span = { x0, y0, x1, y1 };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { low[j * nx + i] = about(i, j, Math.min, 1e9) - .02; if (!(i & 1 || j & 1)) hi[(j >> 1) * mx + (i >> 1)] = about(i, j, Math.max, -100); }
    beds.push({ x: s.x, y: s.y, z: s.z, cos: Math.cos(s.yaw), sin: Math.sin(s.yaw), r: Math.max(...s.box.map(Math.abs)) * 1.5, x0, y0, nx, ny, low });
    colliders.addRoof({ ...span, nx, ny, rc: FINE, on, h }, s.x, s.y, s.z, s.yaw); colliders.addRoof({ ...span, nx: mx, ny: my, on: new Uint8Array(mx * my), h: hi, lo: new Float32Array(mx * my).fill(-100), hi, walls: -100 }, s.x, s.y, s.z, s.yaw);
  };
  const raise = async s => { // 把近景摆进世界
    const pack = await loadPack(s.id), base = new THREE.Matrix4().makeRotationZ(s.yaw).setPosition(s.x, s.y, s.z), cs = Math.cos(s.yaw), sn = Math.sin(s.yaw), to = (x, y, z = 0) => V(s.x + x * cs - y * sn, s.y + x * sn + y * cs, s.z + z), still = new THREE.Group(), g = new THREE.Group(), O = pack.objects, step = []; g.name = s.name; still.name = s.name + '不动件'; g.add(still); g.visible = false;
    for (const n of { oshino: ['oshino2'], yume: ['yume2'], momiji: ['momiji2', 'momiji3'], nenba: ['nenba2'] }[s.id] || []) { const q = await loadPack(n); Object.assign(pack.objects, q.objects); for (const k of ['cols', 'walks', 'marks']) pack[k].push(...q[k]); } // 一个包装不下的，坐标相同的几包叠在一起
    const clumps = (o, parent) => { const list = JSON.parse(o.props.at), kind = o.name.slice(4), by = new Map(), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(); for (const p of list) { if (!by.has(p[5] || 0)) by.set(p[5] || 0, []); by.get(p[5] || 0).push(p); } for (const [k, at] of by) { const c = O['CLUMP_' + kind + '_' + k]; if (!c) continue; const own = new THREE.Matrix4().copy(c.matrix).setPosition(0, 0, 0); for (const part of c.parts) { const mesh = new THREE.InstancedMesh(part.geometry, part.material, at.length); mesh.name = o.name; mesh.castShadow = true; at.forEach(([x, y, z, yaw, s], i) => mesh.setMatrixAt(i, m4.compose(V(x, y, z), q.setFromAxisAngle(Z, yaw), V(s, s, s)).premultiply(base).multiply(own))); mesh.computeBoundingSphere(); parent.add(mesh); } } };
    const put = (o, parent = g) => { const m = build(o); m.applyMatrix4(base); m.updateMatrixWorld(true); parent.add(m); return m; }, beds = {}, feet = [], fixed = [];
    for (const o of Object.values(O)) {
      if (/^(WATER|FALL)_/.test(o.name)) { const wet = o.name[0] === 'W', key = o.name.slice(6), m = put(o); m.traverse(q => { if (q.isMesh) { if (!wet) { const f = sheets(q.geometry); q.geometry = f.geometry; feet.push(...f.feet.map(p => { const w = V(p.x, p.y, p.z).applyMatrix4(m.matrixWorld); return { ...p, x: w.x, y: w.y, z: w.z }; })); } q.material = wet ? water(TINT[key] || tinted(o.props.tint) || TINT.default, [(+o.props.flow_x || 0) * cs - (+o.props.flow_y || 0) * sn, (+o.props.flow_x || 0) * sn + (+o.props.flow_y || 0) * cs]) : fallMaterial(); q.renderOrder = wet ? 3 : 4; q.castShadow = false; q.layers.set(ctx.NO_MIRROR); } }); if (wet) pond(m); }
      else if (/^WHEEL/.test(o.name)) { const w = put(o), hub = w.quaternion.clone(), ax = { x: V(1, 0, 0), y: V(0, 1, 0), z: Z }[o.props.axis || 'y'], q = new THREE.Quaternion(), n = +o.props.count || 0, r = +o.props.radius || 0, cab = O.GONDOLA && n ? Array.from({ length: n }, () => put(O.GONDOLA)) : [], speed = +o.props.speed || (n ? .045 : .55), c = w.position.clone(); if (o.props.tints) { const by = JSON.parse(o.props.tints).map(t => new Map()); cab.forEach((k, i) => k.traverse(m => { if (!m.isMesh || !/Cabin/.test(m.material.name)) return; const own = by[i % by.length]; if (!own.has(m.material)) own.set(m.material, paintMaterial({ ...m.material.userData.paint, flat: JSON.parse(o.props.tints)[i % by.length] })); m.material = own.get(m.material); })); } let a = 0; step.push(dt => { a += speed * dt; w.quaternion.copy(hub).multiply(q.setFromAxisAngle(ax, a)); cab.forEach((k, i) => { const b = a + i / n * TAU, u = Math.sin(b) * r, h = Math.cos(b) * r; k.position.set(c.x + (o.props.axis === 'x' ? -sn : cs) * u, c.y + (o.props.axis === 'x' ? cs : sn) * u, c.z + h); }); }); }
      else if (o.name === 'GONDOLA' || o.name === 'CAR' || o.props.on) continue;
      else if (/^(CUPS|CAROUSEL)/.test(o.name) && (o.props.spin || o.props.axis)) { const w = put(o), r0 = w.rotation.z, v = +o.props.spin || .4; let a = 0; step.push(dt => { a += v * dt; w.rotation.z = r0 + a; }); }
      else if (o.name.startsWith('FISH_')) { const w = put(o), p = w.position.clone(), ph = step.length * 1.7, r = +o.props.roam || 1.1; let a = ph; step.push(dt => { a += dt * (.16 + .1 * Math.sin(a * 2.1 + ph)); w.position.set(p.x + Math.cos(a) * r, p.y + Math.sin(a * 1.0) * r * .7, p.z + Math.sin(a * 1.7) * .05); w.rotation.z = Math.atan2(Math.cos(a) * .7, -Math.sin(a)) + Math.sin(a * 23) * .06; }); }
      else if (/^NIAGARA_plant/.test(o.name)) { const w = put(o); step.push(() => { w.visible = season.id !== 'winter'; }); } // 花架上的花，冬天只剩木架
      else if (o.name.startsWith('CLUMP_')) continue;
      else if (o.name.startsWith('BED_')) { const b = beds[o.name] = o.props.at ? new THREE.Group() : put(o); if (o.props.at) { g.add(b); if (o.parts.length) put(o, b); clumps(o, b); } }
      else if (o.matrix.elements.every((q, i) => Math.abs(q - (i % 5 ? 0 : 1)) < 1e-4)) fixed.push(o);
      else put(o, still);
    }
    { const own = new Set(fixed); for (const o of Object.values(O)) if (!own.has(o)) for (const p of o.parts) for (const q of [...Object.values(p.geometry.attributes), p.geometry.index]) if (q?.array && q.array.byteLength < q.array.buffer.byteLength) q.array = q.array.slice(); } // 会动的件各自留一份，不然一片水面就拖着整个资产包（四五兆）不能放
    for (const m of fuse(fixed)) { m.applyMatrix4(base); m.updateMatrixWorld(true); still.add(m); }
    { const wet = feet.filter(p => s.terraced || p.z < s.z + .12); if (wet.length) g.add(splashes(wet.map(p => ({ ...p, z: s.terraced ? p.z + .035 : s.z + .035 })), ctx.NO_MIRROR)); } // 落进水面的才有水花
    if (O.COASTER?.props.path && O.CAR) coaster(O.COASTER, Array.from({ length: +O.CAR.props.count || 7 }, () => O.CAR), +O.CAR.props.length || 2.6, put, to, step);
    for (const o of Object.values(O)) if (o.name !== 'COASTER' && o.props.path && Object.values(O).some(c => c.props.on === o.name)) { const mine = Object.values(O).filter(c => c.props.on === o.name).sort((a, b) => a.props.index - b.props.index); coaster(o, mine, +mine[0].props.gap || 1.8, put, to, step, .55); } // 另有自己车厢的小过山车
    if (Object.keys(beds).length) { let now = ''; step.push(() => { if (season.id === now) return; now = season.id; const want = beds[BED[now]] ? BED[now] : Object.keys(beds)[0]; for (const k in beds) beds[k].visible = k === want; }); }
    for (const c of pack.cols) { const p = to(...c.c); colliders.addBox({ c: [p.x, p.y, p.z], h: c.h, yaw: c.yaw + s.yaw }); }
    for (const w of pack.walks) { const tri = []; for (let k = 0; k < w.tri.length; k += 3) { const p = to(w.tri[k], w.tri[k + 1], w.tri[k + 2]); tri.push(p.x, p.y, p.z); } colliders.addWalk({ tri }); }
    { const own = Object.values(O).filter(o => o.props.walk); if (own.length) bed(s, own); }
    { const own = Object.values(O).filter(o => o.props.roof), lay = r => r && colliders.addRoof(r, s.x, s.y, s.z, s.yaw); if (own.length) for (const o of own) lay(roofGaps([o], pack.cols, pack.walks, { walls: o.props.roof, low: o.props.low ?? 1.8 /* 坡地上低处的房子，屋檐在 z=0 附近 */ })); // 屋顶站得住、飞不进去
      else for (const o of Object.values(O)) { if (o.props.on || o.props.spin || /^(WATER|FALL|WHEEL|CLUMP|BED|GONDOLA|CAR|COASTER)/.test(o.name)) continue; const parts = o.parts.filter(p => TILES.test(p.mat)); if (parts.length) lay(roofGaps([{ parts, matrix: o.matrix }], pack.cols, pack.walks)); } } // 没单独标屋顶的，按屋面材质认
    { const m = apron(ctx, s, to); if (m) g.add(m); }
    const smoke = []; for (const m of pack.marks) { const pos = to(...m.p), yaw = m.yaw + s.yaw, kind = m.kind; if (kind === 'lantern' || kind === 'window') addLamp({ pos, reach: +m.props?.reach || 7, ...(m.props?.always ? { level: () => 1 } : {}) }); else if (kind === 'smoke') smoke.push({ x: pos.x, y: pos.y, z: pos.z, w: +m.props?.w || 1.4 }); else if (kind === 'bell') interact.add({ label: '摇一摇铃', pos, radius: 1.8, action: h => { h.act?.('ring', 1.1, pos); fx.emit('sound', { id: 'chime', pos }); } }); else if (kind === 'seat') interact.add({ label: '坐一会儿', pos, radius: 1.35, when: () => hero.state === 'ground', action: h => h.sit(pos.clone().sub(V(0, 0, +m.props?.high || .42)), yaw - Math.PI / 2) }); }
    { const mist = pack.marks.filter(m => m.kind === 'mist').map(m => { const p = to(...m.p); return [p.x, p.y, p.z + .3, (+m.props?.r || 2) * .9]; }); if (mist.length) g.add(makeSteam(mist, ctx.NO_MIRROR)); } // 瀑脚的水雾
    if (smoke.length) { const m = makeSmoke(smoke); m.layers.set(1); g.add(m); }
    { const big = pack.marks.filter(m => m.kind === 'tree' && /goshinboku/.test(m.name)); if (big.length) { const bark = Object.values((await loadPack('cedar')).materials).find(m => /bark/i.test(m.name)); if (bark) for (const m of big) { const c = new THREE.Mesh(sacred(), bark); c.position.copy(to(...m.p)); c.castShadow = true; c.name = '御神木'; g.add(c); } } }
    for (const o of fixed) o.parts.length = 0; // 已经并进大网格，屋面、地面也量完了，原件不用再占内存
    await Promise.race([tilesReady(), new Promise(r => setTimeout(r, 8000))]); // 贴图还没下载完就露面，会先看到一片黑：到齐了再换上，之前先看远景剪影
    // 站着的人按脚下真的那一层落地：底稿里的高度是建模时估的，木台、铺石会差出一截
    for (const q of ctx.town?.folk?.idlers || ctx.parts?.fujitown?.folk?.idlers || []) { const dx = q.x - s.x, dy = q.y - s.y, u = dx * cs + dy * sn, v = -dx * sn + dy * cs; if (u < s.box[0] || u > s.box[1] || v < s.box[2] || v > s.box[3]) continue; const z = colliders.floor(q.x, q.y, q.z + .42, .01); if (Math.abs(z - q.z) < .43) q.z = q.z0 = z; }
    group.add(g); s.near = g; s.step = step; s.loud = Object.keys(O).some(k => k.startsWith('FALL_'));
  };
  const get = s => s.job ||= raise(s).catch(e => { console.warn(`景点「${s.name}」没有载入：`, e); s.bad = true; });
  // 远景剪影都很小，开场就备好
  await Promise.all(all.map(async s => { const b = s.box; s.r = Math.hypot(b[1] - b[0], b[3] - b[2]) / 2; const p = await loadPack(s.id + '_far').catch(() => null); if (!p) return; const g = new THREE.Group(); for (const o of Object.values(p.objects)) g.add(build(o)); g.position.set(s.x, s.y, s.z); g.rotation.z = s.yaw; g.name = s.name + '远景'; g.updateMatrixWorld(true); group.add(g); s.far = g; }));

  let roar = 0; return { all, group, ponds, ready: (x, y) => Promise.all(all.filter(s => Math.hypot(s.x - x, s.y - y) < s.r + 260).map(get)), update(dt, t) {
    if (ctx.body) ctx.body.crowd ||= () => ctx.town?.folk?.idlers;
    const e = camera.position; for (const s of all) { const d = Math.hypot(s.x - e.x, s.y - e.y, (s.z - e.z) * .7); if (d < LOAD + s.r) get(s); const on = !!s.near && d < NEAR + s.r * 1.6; if (s.near) s.near.visible = on; if (s.far) s.far.visible = !on && d < 9000; if (on) for (const f of s.step) f(dt, t); }
    if ((roar -= dt) < 0) { roar = 1.4; for (const s of all) if (s.loud && s.near?.visible) { const d = Math.hypot(s.x - e.x, s.y - e.y); if (d < 90) fx.emit('sound', { id: 'water', pos: V(s.x, s.y, s.z + 2), gain: .6 * (1 - d / 95) }); } }
  } };
}

// 原点都在场地中心、没转过的件，同一种材质的并成一个网格：坐标一点没变，花纹、做旧也就不变，只是少画几十批
function shed() { this.array = null; } // 传给显卡以后，内存里那份就放掉：这些件不动、不改、也没人拿射线去量
function fuse(objects) {
  const by = new Map(); for (const o of objects) for (const p of o.parts) { if (!by.has(p.material)) by.set(p.material, []); by.get(p.material).push(p); }
  return [...by].map(([material, list]) => { let g; { const nv = list.reduce((a, p) => a + p.geometry.attributes.position.count, 0), ni = list.reduce((a, p) => a + p.geometry.index.count, 0), I = nv < 65536 ? new Uint16Array(ni) : new Uint32Array(ni), out = {}; g = new THREE.BufferGeometry();
      for (const k of ['position', 'normal', 'uv', 'aCol', 'aAux']) { const a = list[0].geometry.attributes[k]; out[k] = new a.array.constructor(nv * a.itemSize); let at = 0; for (const p of list) { const b = p.geometry.attributes[k]; out[k].set(b.array.length === b.count * b.itemSize ? b.array : b.array.subarray(0, b.count * b.itemSize), at); at += b.count * b.itemSize; } g.setAttribute(k, new THREE.BufferAttribute(out[k], a.itemSize, a.normalized).onUpload(shed)); }
      let v = 0, q = 0; for (const p of list) { const ix = p.geometry.index; for (let i = 0; i < ix.count; i++) I[q++] = ix.array[i] + v; v += p.geometry.attributes.position.count; } g.setIndex(new THREE.BufferAttribute(I, 1).onUpload(shed)); g.computeBoundingBox(); g.computeBoundingSphere(); }
    const m = new THREE.Mesh(g, material); m.name = '不动件/' + list[0].mat; m.castShadow = true; return m; });
}

// 场地外沿的裙坡：地形六米一格，场地比外面高的地方会露出一截断面，沿着外框铺一圈土坡接下去。有路、有水的地方不铺
function apron(ctx, s, to) {
  const { terrain, colliders } = ctx, f = terrain.fuji, [a, b, c, d] = s.box, ring = [], OUT = [0, .7, 1.6, 2.8, 4.4, 6.4, 9, 12, 16], P = [], I = [], tri = []; let need = false;
  const side = (x0, y0, x1, y1, nx, ny) => { const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 1.6); for (let i = 0; i <= n; i++) ring.push([x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, nx, ny]); }, turn = (x, y, a0) => { for (let i = 1; i < 6; i++) { const t = a0 + i / 6 * Math.PI / 2; ring.push([x, y, Math.cos(t), Math.sin(t)]); } };
  side(a, c, b, c, 0, -1); turn(b, c, -Math.PI / 2); side(b, c, b, d, 1, 0); turn(b, d, 0); side(b, d, a, d, 0, 1); turn(a, d, Math.PI / 2); side(a, d, a, c, -1, 0); turn(a, c, Math.PI);
  const rim = ring.map(([x, y]) => { const p = to(Math.min(Math.max(x, a + .4), b - .4), Math.min(Math.max(y, c + .4), d - .4)); return colliders.floor(p.x, p.y, Math.min(s.z + 60, f.height(p.x, p.y) + 3.2), .01); }); // 只认离地三米以内的面，屋檐伸到场地边上的不算
  const railed = (x, y) => (f.rails || []).some(r => r.p.some((p, k) => { const n = r.p[k + 1]; if (!n) return false; const dx = n[0] - p[0], dy = n[1] - p[1], l = dx * dx + dy * dy, t = l ? Math.min(1, Math.max(0, ((x - p[0]) * dx + (y - p[1]) * dy) / l)) : 0; return Math.hypot(p[0] + dx * t - x, p[1] + dy * t - y) < 4; })); // 铁轨上不铺
  const lift = ring.map(([x, y, nx, ny], i) => { const p = to(x + nx * .8, y + ny * .8), q = to(x + nx * 3, y + ny * 3), g = f.height(p.x, p.y); return rim[i] - g > .16 && ![2, 6].some(o => railed(...(e => [e.x, e.y])(to(x + nx * o, y + ny * o)))) && ![p, q].some(o => terrain.water(o.x, o.y) > terrain.NONE + 1 || terrain.height(o.x, o.y) - f.height(o.x, o.y) > .04); });
  ring.forEach(([x, y, nx, ny], i) => { const near = lift[i] ? 1 : 0; if (near) need = true; for (const o of OUT) { const p = to(x + nx * (o - .12), y + ny * (o - .12)), g = f.height(p.x, p.y), z = near ? rim[i] - .03 - o * .62 : g - .5; P.push(p.x, p.y, z > g ? z : g - .4); } });
  if (!need) return null; const m = OUT.length, n = ring.length; for (let i = 0; i < n; i++) for (let j = 0; j < m - 1; j++) { const k = (i + 1) % n; if (!lift[i] && !lift[k]) continue; const q = [i * m + j, i * m + j + 1, k * m + j + 1, k * m + j]; I.push(q[0], q[1], q[2], q[0], q[2], q[3]); for (const e of [q[0], q[1], q[2], q[0], q[2], q[3]]) tri.push(P[e * 3], P[e * 3 + 1], P[e * 3 + 2]); }
  colliders.addWalk({ tri }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); g.computeBoundingSphere(); const mesh = new THREE.Mesh(g, f.moundMat); mesh.name = s.name + '裙坡'; return mesh;
}

// 御神木：树干下半截加粗，注连绳（离地 1.55 米、半径 1.14）才箍得住；根部张开，表面有竖棱
function sacred() {
  const R = [[-1, 1.95], [0, 1.62], [.35, 1.36], [.9, 1.18], [1.55, 1.10], [3.2, 1.02], [5.5, .92], [8, .78], [10.5, .62], [12.6, .46]], n = 30, P = [], N = [], U = [], I = []; R.forEach(([z, r], j) => { for (let i = 0; i <= n; i++) { const a = i / n * TAU, k = 1 + .035 * Math.sin(a * 7 + z * .15) + .018 * Math.sin(a * 13 + 1.7) + (z < 1 ? .10 * (1 - z) * Math.max(0, Math.sin(a * 5 + .6)) : 0); P.push(Math.cos(a) * r * k, Math.sin(a) * r * k, z); const s = j ? (R[j - 1][1] - r) / (z - R[j - 1][0]) : .3, l = Math.hypot(1, s); N.push(Math.cos(a) / l, Math.sin(a) / l, s / l); U.push(z, a * 1.1); if (i < n && j < R.length - 1) { const o = j * (n + 1) + i; I.push(o, o + 1, o + n + 2, o, o + n + 2, o + n + 1); } } });
  const g = new THREE.BufferGeometry(), v = P.length / 3; g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(v * 4).map((_, i) => [122, 108, 96, 255][i % 4]), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(v * 4), 4, true)); g.setIndex(I); g.computeBoundingSphere(); return g;
}

// 过山车：轨道中心线是闭合的一圈采样点 [x, y, z, 倾斜]。爬坡段匀速，其余按高低换算速度，进站停一停
function coaster(rail, list, gap, put, to, step, tame = 1) { // tame：小过山车慢一些
  const P = JSON.parse(rail.props.path), lift = [].concat(JSON.parse(rail.props.lift || '[0,0]')), dock = [].concat(JSON.parse(rail.props.station || '[0,0]')), pts = P.map(p => { const v = to(p[0], p[1], p[2]); return [v.x, v.y, v.z, p[3] || 0]; }); pts.push(pts[0]);
  const T = track(pts, true), roll = q => { let lo = 0, hi = T.s.length - 1; while (hi - lo > 1) { const m = lo + hi >> 1; if (T.s[m] <= q) lo = m; else hi = m; } const k = (q - T.s[lo]) / Math.max(T.s[hi] - T.s[lo], .01); return pts[lo][3] + (pts[hi][3] - pts[lo][3]) * k; }, top = Math.max(...pts.map(p => p[2])), up0 = T.s[lift[0]] ?? 0, up1 = T.s[lift[1]] ?? 0, home0 = T.s[dock[1]] ?? up0, cars = list.map(o => put(o)), a = {}, b = {}, X = V(), Y = V(), N = V(), M = new THREE.Matrix4(); let q = home0, wait = 6, v = 0;
  const wrap = x => (x % T.len + T.len) % T.len; step.push(dt => {
    if (wait > 0) wait -= dt; else { T.at(q, 0, a); const climb = q >= up0 && q <= up1, want = climb ? 3.4 * (.5 + tame * .5) : tame * Math.max(5, Math.sqrt(2 * 9.8 * Math.max(top - a.z, 0) * .72 + 20)), home = wrap(home0 - q); v += (Math.min(want, home < 60 && !climb ? 3 + home * .3 : 99) - v) * (1 - Math.exp(-3 * dt)); const next = q + v * dt; if (!climb && home < v * dt + .05 && v > .5) { q = home0; v = 0; wait = 14; } else q = wrap(next); }
    cars.forEach((c, i) => { const at = wrap(q - i * (gap + .06)); T.at(wrap(at + .8), 0, a); T.at(wrap(at - .8), 0, b); X.set(a.x - b.x, a.y - b.y, a.z - b.z).normalize(); Y.crossVectors(Z, X).normalize(); N.crossVectors(X, Y); const r = roll(at), cr = Math.cos(r), sr = Math.sin(r), y2 = Y.clone().multiplyScalar(cr).addScaledVector(N, sr), n2 = N.clone().multiplyScalar(cr).addScaledVector(Y, -sr); c.quaternion.setFromRotationMatrix(M.makeBasis(X, y2, n2)); c.position.set((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2); });
  });
}

// 新的地点：站在哪、朝哪看、开场的机位。u、v 是场地里的坐标（正面 −Y）
export function sightSpots(f) {
  const S = f.sights || {}, make = (id, key, name, note, u, v, yaw, eye, look, fov = 48) => { const s = S[key]; if (!s) return null; const c = Math.cos(s.yaw), n = Math.sin(s.yaw), at = (a, b) => [s.x + a * c - b * n, s.y + a * n + b * c]; return { id, name, note, x: at(u, v)[0], y: at(u, v)[1], z: undefined, yaw: s.yaw + yaw, intro: { eye: [...at(eye[0], eye[1]), s.z + eye[2]], look: [...at(look[0], look[1]), s.z + look[2]], fov } }; }, IN = Math.PI / 2;
  const top = f.roads.find(r => r.town === '富士宫口登山公路')?.p.at(-1), t = top && Math.atan2(f.summit[1] - top[1], f.summit[0] - top[0]), z = top && f.height(...top);
  const park = make('oishi', 'oishi', '大石公園', '花田隔湖看山', -4, 12, 0, [-10, 21, 6.2], [0, 0, 0], 52); if (park) { const s = S.oishi, [x, y, z] = f.summit; park.yaw = Math.atan2(y - park.y, x - park.x); const e = park.intro.eye, k = 60 / Math.hypot(x - e[0], y - e[1]); park.intro.look = [e[0] + (x - e[0]) * k, e[1] + (y - e[1]) * k, s.z + 7.5]; }
  // 2026-12-25 对照小红书补的机位
  const late = [make('konbini', 'konbini', '駅前コンビニ', '富士山从屋顶后面升起来', -1.6, -16, IN, [-2.2, -22.6, 1.5], [-2.35, 0, 4.0], 56), make('tenku', 'tenku', '天空の鳥居', '河口浅間神社遥拝所', -1.7, -9.2, IN, [-1.2, -11.6, 1.7], [.2, 6, 2.6], 49),
    make('komitake', 'komitake', '小御嶽神社', '五合目，海拔两千三百米', 0, -26, IN, [.5, -30.6, 1.75], [-.1, -20, 2.45], 58), make('yume', 'yume', '富士山夢の大橋', '石阶尽头就是富士山', .2, -35.5, IN, [.15, -44.6, 1.25], [.15, 4, 6.9], 31),
    make('shimoyoshida', 'shimoyoshida', '下吉田駅', '铁轨尽头是富士山', 14.5, 7.2, .3, [12.6, 7.9, 2.6], [33, 14.1, 3.55], 51), make('otodome', 'otodome', '音止の滝', '一整道水柱，落差二十五米', -4, -33, IN, [-9, -34, 29.5], [-2, 8, 18], 56),
    make('momiji', 'momiji', 'もみじ回廊', '秋天来最好看', -8.6, -33, IN, [.15, -29.6, 1.85], [.55, 6, 5.4], 60), make('ropeway', 'rope_low', '天上山ロープウェイ', '山麓駅，坐缆车上山', 7, -8.6, IN, [-9, -14.5, 1.8], [1.5, -1, 3.6], 55), make('tenjo', 'rope_top', '天上山 山頂', '看富士山和河口湖', -4.2, 1, IN, [-4.2, -1.8, 1.65], [-4.2, 14, 2.5], 51),
    make('nenba', 'nenba', '西湖いやしの里根場', '富士山脚下的茅葺村', -.4, 18.4, -IN, [-.4, 19.6, 4.3], [.6, -30, 3.0], 48)];
  { const PARK = { konbini: [['Hatch', 10.8, -6.65, 0], ['KeiWagon', 10.9, 10.15, 0]], shimoyoshida: [], nenba: [], otodome: [], yume: [], momiji: [], ropeway: [], tenjo: [] }; for (const q of late) if (q && PARK[q.id]) q.park = PARK[q.id]; } // 停在车位里，或者干脆不停：铁轨边、村道和石阶前别摆车
  return [...late, make('kstation', 'kstation', '河口湖駅', '富士急行线终点', 0, -20, IN, [-16, -34, 9], [0, 6, 6]), park, make('sengen', 'sengen_n', '北口本宮', '杉木参道，吉田口登山道起点', 0, -71, IN, [0, -80, 4], [0, 0, 9]), make('oshino', 'oshino', '忍野八海', '富士雪水的涌泉', 2, -34, IN, [2.4, -36.4, 3.4], [1.6, 8, 3.6], 56), make('yuen', 'yuen', '青湾ゆうえんち', '过山车和摩天轮', 0, -64, IN, [-60, -96, 26], [10, 10, 26]),
    make('hyoketsu', 'hyoketsu', '鳴沢氷穴', '青木原树海里的熔岩洞', 0, -16, IN, [-2.4, -25, 3.0], [.4, 4, -.4]), make('shiraito', 'shiraito', '白糸ノ滝', '富士宫，几百道细流', 0, -34, IN, [-14, -40, 7], [2, 10, 10], 58), Object.assign(make('hongu', 'sengen_s', '浅間大社', '富士宫，全国浅间神社的总本宫', 0, -50, IN, [-10, -60, 6], [0, 10, 9]) || {}, { park: [['Coupe', -15, 9, 1.5], ['Cub', -14, 5, 1.5], ['Hachi', -15, -9, -1.5]] /* 停在朱漆鸟居外面，不停进参道边的花坛 */ }),
    top && { id: 'fujinomiya5', name: '富士宮口五合目', note: '南麓登山公路尽头', x: top[0], y: top[1], z: undefined, yaw: t, intro: { eye: [top[0] - Math.cos(t) * 26 + 10, top[1] - Math.sin(t) * 26, z + 8], look: [top[0] + Math.cos(t) * 40, top[1] + Math.sin(t) * 40, z + 14], fov: 52 } }].filter(q => q?.id);
}
