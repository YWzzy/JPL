import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { paintMaterial } from './paint.js';

// 门帘：挂在杆上的一幅幅布。人走过来用手和头把布顶开，布搭在身上滑过去，落下来前后晃几下才停。
// 约定：物体原点在挂杆正中，布往下垂（-Z），布面法线沿 Y，幅与幅沿 X 排开。每一幅是一个带阻尼的摆，另有左右扭转。
const MAX = 12, REACH = 11, LOW = 1.31, // LOW：布下沿离地多高。主角一米四五，走过去额头正好碰到
   clamp = THREE.MathUtils.clamp, damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

// 布要够细才弯得圆：把长边一分为二，直到都短于 size。只看边长决定切不切，相邻三角片切在同一点，不会裂缝
function refine(g, size = .085) {
  const names = Object.keys(g.attributes), data = names.map(n => ({ n, w: g.attributes[n].itemSize, a: Array.from({ length: g.attributes[n].count * g.attributes[n].itemSize }, (_, i) => { const at = g.attributes[n], k = Math.floor(i / at.itemSize), c = i % at.itemSize; return c === 0 ? at.getX(k) : c === 1 ? at.getY(k) : c === 2 ? at.getZ(k) : at.getW(k); }) })), P = data.find(d => d.n === 'position').a; let ix = Array.from(g.index.array);
  for (let pass = 0; pass < 6; pass++) {
    const mids = new Map(), next = []; let cut = false; const mid = (a, b) => { const dx = P[a * 3] - P[b * 3], dy = P[a * 3 + 1] - P[b * 3 + 1], dz = P[a * 3 + 2] - P[b * 3 + 2]; if (dx * dx + dy * dy + dz * dz < size * size) return -1; const k = a < b ? a * 1e6 + b : b * 1e6 + a; let m = mids.get(k); if (m === undefined) { m = P.length / 3; for (const d of data) for (let i = 0; i < d.w; i++) d.a.push((d.a[a * d.w + i] + d.a[b * d.w + i]) / 2); mids.set(k, m); } cut = true; return m; };
    for (let i = 0; i < ix.length; i += 3) { const [a, b, c] = [ix[i], ix[i + 1], ix[i + 2]], x = mid(a, b), y = mid(b, c), z = mid(c, a), n = (x >= 0) + (y >= 0) + (z >= 0); if (!n) next.push(a, b, c); else if (n === 3) next.push(a, x, z, x, b, y, z, y, c, x, y, z); else { const [p, q, r, s, t] = x < 0 ? n === 2 ? [b, c, a, y, z] : y >= 0 ? [b, c, a, y, -1] : [c, a, b, z, -1] : y < 0 ? n === 2 ? [c, a, b, z, x] : [a, b, c, x, -1] : [a, b, c, x, y]; if (n === 1) next.push(p, s, r, s, q, r); else next.push(p, s, r, s, q, t, s, t, r); } }
    ix = next; if (!cut) break;
  }
  const out = new THREE.BufferGeometry(); for (const d of data) out.setAttribute(d.n, new THREE.Float32BufferAttribute(d.a, d.w)); out.setIndex(ix); return out;
}
// 每个顶点属于第几幅、在这幅里偏左还是偏右：按连在一起的网格分幅，分不开就按宽度平分
function panels(parts) {
  const cloth = parts.reduce((a, p) => { p.geometry.computeBoundingBox(); return !a || p.geometry.boundingBox.min.z < a.geometry.boundingBox.min.z ? p : a; }, null).geometry, p = cloth.attributes.position, up = Array.from({ length: p.count }, (_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, seen = new Map(), join = (a, b) => { up[find(a)] = find(b); }; for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => Math.round(v * 500)).join(); if (seen.has(k)) join(i, seen.get(k)); else seen.set(k, i); } const ix = cloth.index.array; for (let i = 0; i < ix.length; i += 3) { join(ix[i], ix[i + 1]); join(ix[i], ix[i + 2]); }
  const box = new Map(); for (let i = 0; i < p.count; i++) { const r = find(i), x = p.getX(i), z = p.getZ(i), b = box.get(r) || box.set(r, [1e9, -1e9, 0]).get(r); b[0] = Math.min(b[0], x); b[1] = Math.max(b[1], x); b[2] = Math.min(b[2], z); } const low = Math.min(...[...box.values()].map(b => b[2])); let list = [...box.values()].filter(b => b[1] - b[0] > .12 && b[2] < low * .6).sort((a, b) => a[0] - b[0]);
  const one = []; for (const b of list) { const l = one.at(-1); if (l && b[0] < l[1] - .04) { l[1] = Math.max(l[1], b[1]); } else one.push([b[0], b[1]]); } list = one; if (list.length < 2) { const [a, b] = list[0] || [cloth.boundingBox.min.x, cloth.boundingBox.max.x], n = clamp(Math.round((b - a) / .42), 1, MAX); list = Array.from({ length: n }, (_, i) => [a + (b - a) * i / n, a + (b - a) * (i + 1) / n]); }
  list = list.slice(0, MAX).map(([a, b]) => ({ x: (a + b) / 2, hw: Math.max(.05, (b - a) / 2) })); return { list, drop: -low };
}
const BEND = `
  { float ds = max(-position.z, 0.0); vec2 dq = uDrape[int(aPanel.x + .5)]; float da = dq.x + dq.y * aPanel.y, th = da * (.60 + .40 * clamp(ds / uDrop, 0.0, 1.0)), dc = cos(th), dn = sin(th); // 上段随杆，下段弯得更多，像真布
    float soft = smoothstep(.04, .30, ds), lap = (sin(position.x * 13.0 + wbTime * 1.9) * .010 + sin(position.x * 5.0 - wbTime * 1.3 + ds * 6.0) * .008) * soft * (1.0 + 3.0 * abs(dq.y) + min(abs(da), 1.0) * 1.5);
    transformed.y = position.y * dc + dn * ds + lap; transformed.z = position.z + ds * (1.0 - dc) + position.y * dn; DRAPE_N }`, DECL = `attribute vec2 aPanel; uniform vec2 uDrape[${MAX}]; uniform float uDrop;`;

export function createDrapes(ctx) {
  const { hero, fx } = ctx, group = new THREE.Group(), all = new Set(), shapes = new Map(), L = new THREE.Vector3(), U = new THREE.Vector3(); group.name = '门帘'; ctx.scene.add(group); let lift = 0;
  // k：把布放长多少。只有垂下来的布要细分，挂杆和布襻不弯
  const shape = (o, k) => { const id = o.name + k.toFixed(2), had = shapes.get(id); if (had?.o === o) return had; const { list, drop: d0 } = panels(o.parts), drop = d0 * k, s = { o, list, drop, parts: o.parts.map(p => { p.geometry.computeBoundingBox(); const g = p.geometry.boundingBox.min.z < -.2 ? refine(p.geometry, .11) : p.geometry.clone(), q = g.attributes.position; if (k !== 1) for (let i = 0; i < q.count; i++) if (q.getZ(i) < -.05) q.setZ(i, -.05 + (q.getZ(i) + .05) * k); const a = new Float32Array(q.count * 2); for (let i = 0; i < q.count; i++) { const x = q.getX(i); let n = 0; for (let j = 1; j < list.length; j++) if (Math.abs(x - list[j].x) - list[j].hw < Math.abs(x - list[n].x) - list[n].hw) n = j; a[i * 2] = n; a[i * 2 + 1] = clamp((x - list[n].x) / list[n].hw, -1.1, 1.1); } g.setAttribute('aPanel', new THREE.BufferAttribute(a, 2)); g.computeBoundingSphere(); g.boundingSphere.radius += drop; return { g, mat: p.material }; }) }; shapes.set(id, s); return s; };
  const cloth = (mat, uni, fade) => { const m = paintMaterial({ ...mat.userData.paint, fade, side: 'double', sway: false, vert: BEND.replace('DRAPE_N', 'vNormal = normalize(normalMatrix * vec3(objectNormal.x, objectNormal.y * dc - objectNormal.z * dn, objectNormal.y * dn + objectNormal.z * dc));') }), prev = m.onBeforeCompile, key = m.customProgramCacheKey(); m.onBeforeCompile = s => { prev(s); Object.assign(s.uniforms, uni); s.vertexShader = s.vertexShader.replace('void main() {', DECL + '\nvoid main() {'); }; m.customProgramCacheKey = () => key + '|门帘'; return m; };
  const shade = uni => { const m = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }), own = bindLight({}); m.onBeforeCompile = s => { Object.assign(s.uniforms, own, uni); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${lightGLSL}\n${DECL}`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${BEND.replace('DRAPE_N', '')}`); }; m.customProgramCacheKey = () => '门帘投影'; return m; };
  const api = {
    group, all,
    // 挂一幅：o 是资产包里的物体，world 是挂杆正中的世界矩阵，fade 多远淡出（不给就一直在）
    add(o, world, fade = 0) {
      const at = new THREE.Vector3().setFromMatrixPosition(world), ny = new THREE.Vector3(0, 1, 0).transformDirection(world), foot = Math.max(...[0, .45, -.45].map(k => ctx.colliders.floor(at.x + ny.x * k, at.y + ny.y * k, at.z - 1.5, .2))), need = (at.z - foot - LOW) / panels(o.parts).drop, s = shape(o, need > 1.02 && need < 1.6 ? +need.toFixed(2) : 1), uni = { uDrape: { value: Array.from({ length: MAX }, () => new THREE.Vector2()) }, uDrop: { value: s.drop } }, g = new THREE.Group(); g.matrixAutoUpdate = false; g.matrix.copy(world); g.name = o.name; const depth = shade(uni);
      for (const p of s.parts) { const m = new THREE.Mesh(p.g, cloth(p.mat, uni, fade)); m.name = o.name + '/布'; m.castShadow = true; m.customDepthMaterial = depth; m.layers.set(ctx.NO_MIRROR); g.add(m); } group.add(g); g.updateMatrixWorld(true);
      const d = { g, o, s, uni, inv: world.clone().invert(), at, half: Math.max(...s.list.map(p => Math.abs(p.x) + p.hw)), p: s.list.map((q, i) => ({ ...q, a: 0, v: 0, t: 0, w: 0, dir: 0, ph: i * 1.7 + world.elements[12] })), seen: false }; all.add(d); return d;
    },
    remove(d) { if (!all.delete(d)) return; group.remove(d.g); for (const m of d.g.children) { m.material.dispose(); m.customDepthMaterial.dispose(); } },
    update(dt, t) {
      dt = Math.min(dt, .04); lift = Math.max(0, lift - dt); const pos = hero.pos, moving = hero.state === 'ground' || hero.state === 'air', gust = ctx.wind.power.value;
      for (const d of all) {
        const near = Math.abs(d.at.x - pos.x) < REACH && Math.abs(d.at.y - pos.y) < REACH && Math.abs(d.at.z - pos.z) < 6; if (!near && !d.seen) continue; d.seen = near || d.p.some(q => Math.abs(q.a) + Math.abs(q.v) > .01);
        L.copy(pos).applyMatrix4(d.inv); U.set(pos.x + hero.vel.x, pos.y + hero.vel.y, pos.z).applyMatrix4(d.inv).sub(L); const vy = U.y, r = .23, hand = lift > 0, head = L.z + 1.45, top = -Math.max(head, hand ? L.z + 1.72 : head), fwd = hand && lift < .78 ? .34 * Math.min(1, lift * 4) : 0, inside = moving && near && Math.abs(L.x) < d.half + .1 && L.z < -.6;
        // 快走到帘子前：抬手去拨
        if (inside && !lift && !hero.action && hero.state === 'ground' && Math.abs(vy) > .35 && -Math.sign(vy) * L.y > .18 && -Math.sign(vy) * L.y < .35 + Math.abs(vy) * .32 && L.z + 1.72 > -d.s.drop + .02) { lift = 1.0; ctx.body.act('part', .95); fx.emit('sound', { id: 'cloth', pos: d.at, gain: .5 }); }
        for (const q of d.p) {
          const u = clamp((L.x - q.x) / q.hw, -1, 1), over = inside && Math.abs(L.x - q.x) < q.hw + r * .7 && top < d.s.drop - .015; let held = false;
          // 贴上来的那一刻记住往哪边顶；布梢从头上滑过去（loose）以后就让它自己落下来
          if (!over) { q.dir = 0; q.loose = false; } else {
            const arm = Math.abs(L.x - q.x) < q.hw + .12 ? fwd : 0; if (!q.dir && Math.abs(L.y) < r + .04 + arm) { q.dir = Math.sign(Math.abs(vy) > .08 ? vy : -L.y) || 1; q.loose = false; }
            if (q.dir && !q.loose) { const push = q.dir * L.y + r + arm, away = Math.hypot(push, Math.max(top, .12)) > d.s.drop * 1.03, want = Math.atan2(push, Math.max(top, .16)); if (push <= 0) q.dir = 0; else if (away) q.loose = true; /* 布梢够不着头了，自己落下去 */ else if (q.dir * q.a < want) { const n = damp(q.a, q.dir * Math.min(want, 1.4), 26, dt); q.v = (n - q.a) / Math.max(dt, 1e-3) * .55; q.a = n; held = true; } }
            if (q.loose && Math.abs(L.y) > r + .12) { q.dir = 0; q.loose = false; }
          }
          if (!held) { const air = near && Math.abs(L.y) < .9 && Math.abs(L.x - q.x) < q.hw + .55 ? vy * .55 : 0; q.v += (-17 / Math.max(d.s.drop, .4) * .72 * Math.sin(q.a) - q.v * 2.1 + air + Math.sin(t * 1.15 + q.ph) * .22 * gust) * dt; q.a = clamp(q.a + q.v * dt, -1.45, 1.45); }
          q.w += ((held ? u * q.a * .55 : 0) - q.t) * (held ? 90 : 34) * dt - q.w * (held ? 12 : 3.2) * dt; q.t = clamp(q.t + q.w * dt, -.7, .7);
        }
        d.p.forEach((q, i) => { const l = d.p[i - 1], n = d.p[i + 1]; let e = 0; if (l && Math.abs(l.a) > Math.abs(q.a)) e += l.a - q.a; if (n && Math.abs(n.a) > Math.abs(q.a)) e += n.a - q.a; q.v += e * 5 * dt; d.uni.uDrape.value[i].set(q.a, q.t); }); // 旁边那幅被掀起来，会带着这幅动一动
      }
    },
  };
  return api;
}
