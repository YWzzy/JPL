import * as THREE from 'three';
import { loadPack, buildPack } from './pack.js';
import { bindLight, lightGLSL, addLamp, light } from './light.js';
import { roofGaps } from './colliders.js';
import { blobGLSL } from '../flora.js';

// 村落：按 site.json 摆房子和桥，登记碰撞与可站面，让门能开、风叶和水轮会转、烟囱冒烟、窗子入夜亮灯。
// 资产里的约定见 scripts/m4_export.py 文件头，这里只按约定读，不认具体是哪一座房子。
const turn = new THREE.Quaternion(), V = (...a) => new THREE.Vector3(...a), smooth = t => t * t * (3 - 2 * t);

export function makeSmoke(sources) {
  const PER = 15, n = sources.length * PER, geo = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); geo.setAttribute('position', q.attributes.position); geo.setIndex(q.index);
  const at = new Float32Array(n * 4), info = new Float32Array(n * 2); sources.forEach((s, i) => { for (let k = 0; k < PER; k++) { at.set([s.x, s.y, s.z, k / PER], (i * PER + k) * 4); info.set([i * 7.13 + k * 1.37, s.w || 1], (i * PER + k) * 2); } });
  geo.setAttribute('aAt', new THREE.InstancedBufferAttribute(at, 4)); geo.setAttribute('aInfo', new THREE.InstancedBufferAttribute(info, 2)); geo.instanceCount = n;
  const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({ name: '炊烟', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} attribute vec4 aAt; attribute vec2 aInfo; varying vec2 vQ; varying float vLife, vSeed; varying vec3 vP;
      void main() {
        float life = fract(aAt.w + wbTime * .062); vLife = life; vSeed = aInfo.x; vQ = position.xy;
        float rise = life * 7.5 * aInfo.y; vec2 blow = wbWindDir * (pow(life, 1.5) * 5.6) * (.55 + .45 * wbGust(aAt.xy)) * wbWindPower;
        vec3 c = aAt.xyz + vec3(blow + vec2(sin(life * 9.0 + vSeed), cos(life * 7.0 + vSeed)) * .22 * life, rise); float size = mix(.42, 2.6, pow(life, .8)) * aInfo.y;
        vec3 to = normalize(cameraPosition - c), side = normalize(cross(vec3(0., 0., 1.), to)), up = cross(to, side); vP = c + (side * position.x + up * position.y) * size; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
      }`,
    fragmentShader: `${lightGLSL}${blobGLSL} varying vec2 vQ; varying float vLife, vSeed; varying vec3 vP;
      void main() {
        float lit, d = wbBlob(vQ, vSeed, normalize(vec2(-.6, .8)), lit), aa = max(fwidth(d), 1e-4), a = clamp(.5 - d / aa, 0.0, 1.0) * smoothstep(0.0, .06, vLife) * (1.0 - smoothstep(.45, 1.0, vLife)) * .82; if (a < .01) discard;
        vec3 c = mix(wbShade * 1.55 + .06, wbLight * vec3(.90, .92, .94), clamp(.5 - lit / aa, 0.0, 1.0)); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a);
        #include <colorspace_fragment>
      }` }));
  mesh.name = '炊烟'; mesh.frustumCulled = false; mesh.renderOrder = 5; return mesh;
}
function makeFire(at) { // 炉火：几片平涂的火舌
  const geo = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1).translate(0, .5, 0), n = at.length * 5; geo.setAttribute('position', q.attributes.position); geo.setIndex(q.index);
  const a = new Float32Array(n * 4); at.forEach((p, i) => { for (let k = 0; k < 5; k++) a.set([p.x + (k - 2) * .075, p.y + (k % 2 - .5) * .06, p.z, k * 1.7 + i], (i * 5 + k) * 4); }); geo.setAttribute('aAt', new THREE.InstancedBufferAttribute(a, 4)); geo.instanceCount = n;
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ name: '炉火', side: THREE.DoubleSide, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} attribute vec4 aAt; varying vec2 vQ; varying float vS; void main() { vQ = position.xy; vS = aAt.w; vec3 to = normalize(cameraPosition - aAt.xyz), s = normalize(cross(vec3(0., 0., 1.), to)); float h = .26 + .13 * sin(wbTime * 9.0 + aAt.w * 5.0) + .07 * sin(wbTime * 17.0 + aAt.w); gl_Position = projectionMatrix * viewMatrix * vec4(aAt.xyz + s * (position.x * .17 + sin(wbTime * 7.0 + aAt.w * 3.0 + position.y * 4.0) * .03 * position.y) + vec3(0., 0., position.y * h), 1.0); }`,
    fragmentShader: `varying vec2 vQ; varying float vS; void main() { float w = .5 * pow(1.0 - vQ.y, .7) * smoothstep(0.0, .22, vQ.y + .12), d = abs(vQ.x) - w; if (d > 0.0) discard; gl_FragColor = vec4(d < -.17 ? vec3(1.0, .82, .32) : (d < -.07 ? vec3(1.0, .46, .08) : vec3(.86, .16, .03)), 1.0);
      #include <colorspace_fragment>
    }` })); m.frustumCulled = false; m.name = '炉火'; return m;
}

// 房屋的落地范围：碰撞盒、贴地的可站面、clear 标记，交给地表模块去除草、铺土。按资产自己的形状来，不用另外量尺寸。
export async function footprints(site) {
  const out = { polys: [], circles: [] }, spots = [...site.buildings, { ...site.bridge, z: site.bridge.water }], got = await Promise.allSettled(spots.map(b => loadPack(b.pack)));
  got.forEach((r, i) => {
    if (r.status !== 'fulfilled') return; const b = spots[i], c = Math.cos(b.yaw), s = Math.sin(b.yaw), at = (x, y) => [b.x + x * c - y * s, b.y + x * s + y * c];
    for (const m of r.value.marks) if (m.kind === 'clear') { const [x, y] = at(m.p[0], m.p[1]); out.circles.push({ x, y, r: m.props.r || 1 }); }
    for (const q of r.value.cols) if (q.c[2] - q.h[2] < .7) { const cc = Math.cos(q.yaw), ss = Math.sin(q.yaw); out.polys.push([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => at(q.c[0] + u * q.h[0] * cc - v * q.h[1] * ss, q.c[1] + u * q.h[0] * ss + v * q.h[1] * cc))); }
    for (const w of r.value.walks) for (let k = 0; k < w.tri.length; k += 9) { const t = w.tri.slice(k, k + 9); if (Math.max(t[2], t[5], t[8]) < 1) out.polys.push([at(t[0], t[1]), at(t[3], t[4]), at(t[6], t[7])]); }
  });
  return out;
}

export async function createVillage(ctx) {
  const { scene, site, colliders, interact, fx, wind, terrain } = ctx, group = new THREE.Group(); group.name = '村落'; scene.add(group);
  const spots = [...site.buildings.map(b => ({ ...b })), { ...site.bridge, z: site.bridge.water }], got = await Promise.allSettled(spots.map(b => loadPack(b.pack)));
  const inside = [], doors = [], spins = [], swings = [], vanes = [], smoke = [], fires = [], missing = [], p = V(), M = new THREE.Matrix4(), AXIS = { x: V(1, 0, 0), y: V(0, 1, 0), z: V(0, 0, 1) };
  got.forEach((r, i) => {
    const b = spots[i]; if (r.status !== 'fulfilled') { missing.push(b.pack + '：' + r.reason.message); return; }
    const pack = r.value, g = buildPack(pack); g.position.set(b.x, b.y, b.z); g.rotation.z = b.yaw; g.updateMatrixWorld(true); group.add(g); M.copy(g.matrixWorld);
    const world = a => V(...a).applyMatrix4(M);
    for (const [name, o] of Object.entries(g.userData.parts)) { const q = o.userData.props; if (!q.spin && !q.swing && !q.vane && !name.startsWith('DOOR_')) o.traverse(m => { if (m.isMesh) m.userData.still = true; }); if (name.startsWith('Inside')) inside.push({ o, at: g.position.clone() }); } // 不动的交给合批；室内离远了不画
    const boxes = Object.fromEntries(pack.cols.map(c => { const w = world(c.c); return [c.name, colliders.addBox({ c: [w.x, w.y, w.z], h: c.h, yaw: c.yaw + b.yaw })]; }));
    for (const w of pack.walks) { const tri = []; for (let k = 0; k < w.tri.length; k += 3) { p.set(w.tri[k], w.tri[k + 1], w.tri[k + 2]).applyMatrix4(M); tri.push(p.x, p.y, p.z); } colliders.addWalk({ tri }); }
    colliders.addRoof(roofGaps(Object.values(pack.objects).filter(o => !o.skin && !/^(DOOR_|Inside|WATER_)/.test(o.name) && !o.props.spin && !o.props.swing && !o.props.vane), pack.cols, pack.walks), b.x, b.y, b.z, b.yaw); // 雨棚、檐口这些没登记可站面的
    for (const [name, o] of Object.entries(g.userData.parts)) {
      const props = o.userData.props; if (props.spin) spins.push({ o, axis: AXIS[props.axis || 'z'], rate: props.spin, wind: !!props.wind });
      if (props.swing) swings.push({ o, pack: b.pack, axis: AXIS[props.axis || 'x'], rest: o.quaternion.clone(), amp: props.swing, wind: !!props.wind, kick: 0, ph: swings.length * 1.7 }); // 风铃、吊钩、摇椅
      if (props.vane) vanes.push({ o, yaw: b.yaw });
      if (name.startsWith('DOOR_')) {
        const at = o.getWorldPosition(V()); o.updateWorldMatrix(true, true); const box = new THREE.Box3().setFromObject(o); box.getCenter(at); let block = boxes['COL_' + name] || null;
        if (!block) { const leaf = new THREE.Box3(), size = V(), mid = V(); o.traverse(m => { if (m.isMesh) leaf.union(m.geometry.boundingBox); }); leaf.getCenter(mid).applyMatrix4(o.matrixWorld); leaf.getSize(size); block = colliders.addBox({ c: mid.toArray(), h: [Math.max(.06, size.x / 2 - .02), Math.max(.06, Math.min(size.y / 2, .1)), size.z / 2], yaw: b.yaw + o.rotation.z }); } // 资产里没配门板碰撞盒的，按门板自己的大小补一个，关着就过不去
        const d = { o, name, group: g, pair: props.pair, base: o.rotation.z, open: props.open ?? 1.45, want: 0, t: 0, block }; doors.push(d);
        interact.add({ label: () => d.want ? '关门' : '推门', pos: at, radius: 1.7, action: hero => { d.want = 1 - d.want; const other = d.pair && doors.find(q => q.group === d.group && q.name === d.pair); if (other) other.want = d.want; hero.act('push', .9, at); fx.emit('sound', { id: 'door', pos: at }); } });
      }
    }
    for (const m of pack.marks) {
      const w = world(m.p), yaw = m.yaw + b.yaw, face = yaw - Math.PI / 2;
      if (m.kind === 'smoke') smoke.push({ x: w.x, y: w.y, z: w.z, w: m.props.size || 1 });
      else if (m.kind === 'fire') { if (!g.userData.parts.Fire) fires.push(w); // 资产自带炉火就不再画一遍
        addLamp({ pos: w.clone().add(V(0, 0, .5)), reach: 6.5, level: () => .55 + .06 * Math.sin(wind.time.value * 11) + .45 * light.wbNight.value }); }
      else if (m.kind === 'window') addLamp({ pos: w.clone().add(V(Math.cos(face) * .7, Math.sin(face) * .7, 0)), reach: 4.6 });
      else if (m.kind === 'lantern') addLamp({ pos: w, reach: 7.5 });
      else if (m.kind === 'seat') interact.add({ label: '坐一会儿', pos: w.clone(), radius: 1.35, when: () => ctx.hero.state === 'ground', action: hero => hero.sit(w.clone().sub(V(0, 0, m.props.high ?? .42)), face) });
      else if (m.kind === 'bell') interact.add({ label: '碰一碰铃铛', pos: w.clone(), radius: 1.8, action: hero => { hero.act('ring', 1.1, w); for (const s of swings) if (s.pack === b.pack && s.wind) s.kick = 1; fx.emit('sound', { id: m.props.sound || 'chime', pos: w }); } });
    }
  });
  if (missing.length) console.warn('还没有这些资产包，先空着：\n' + missing.join('\n'));
  if (smoke.length) { const s = makeSmoke(smoke); s.layers.set(1); group.add(s); }
  if (fires.length) group.add(makeFire(fires));
  return {
    group, missing,
    update(dt) {
      for (const q of inside) q.o.visible = q.at.distanceToSquared(ctx.camera.position) < 1600;
      const t = wind.time.value, blow = wind.power.value * (.75 + .5 * Math.sin(t * .23));
      for (const s of spins) s.o.rotateOnAxis(s.axis, s.rate * dt * (s.wind ? blow : 1));
      for (const s of swings) { if (!s.wind && !s.kick) continue; s.kick *= Math.exp(-dt * .9); if (s.kick < .01) s.kick = 0; s.o.quaternion.copy(s.rest).multiply(turn.setFromAxisAngle(s.axis, s.amp * ((s.wind ? .28 * blow : 0) + s.kick * 1.5) * Math.sin(t * (2.1 + s.kick * 4) + s.ph))); }
      for (const v of vanes) v.o.rotation.z = Math.atan2(wind.dir.value.y, wind.dir.value.x) - v.yaw + Math.sin(t * 1.3) * .16 * blow + Math.sin(t * 3.7) * .05;
      for (const d of doors) if (d.t !== d.want) { d.t = d.want > d.t ? Math.min(1, d.t + dt * 1.5) : Math.max(0, d.t - dt * 1.7); d.o.rotation.z = d.base + smooth(d.t) * d.open; if (d.block) d.block.enabled = d.t < .5; }
    },
  };
}
