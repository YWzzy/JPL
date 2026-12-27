// 134 号上的车：靠左双向行驶，跟车、让人、偶尔在路口排队，开到两头原地淡出再从另一头进来；便利店门前停着两辆。
// 车在街区坐标里算（u 向西、v 朝海、w 向上），矩阵也按街区坐标给显卡，离世界原点两万多米也不会抖。
import * as THREE from 'three';

const KINDS = 5, FAR = 45, FROM = 90, TO = -860, FADE = 16, COUNT = 26, { clamp, damp } = THREE.MathUtils;
const PAINT = [['#dfe2e0', 5], ['#b9bdc0', 4], ['#15171b', 4], ['#4d5258', 3], ['#23395f', 2], ['#7c1a1c', 1.4], ['#7fa9b8', 1.2], ['#cdbf9d', 1.2], ['#37503f', .8]], SHARE = [6, 7, 5, 5, 2]; // 白、银、黑居多；五种车各占几成
const HOLDS = [{ u: -779, half: 8, shut: [13, 20], open: [32, 60] }, { u: 11, half: 5, shut: [9, 14], open: [45, 90] }]; // 行合橋路口、高校前的过街灯
const PARKED = [{ u: -805, v: 29.5, w: -3.05, a: -Math.PI / 2, k: 0, tone: '#e4e6e3' }, { u: -811, v: 29.5, w: -3.05, a: -Math.PI / 2, k: 2, tone: '#1a1c21' }];

const vertex = `attribute vec4 aAlb, aLamp; attribute vec3 aNor, iTone; attribute vec4 iLit; varying vec3 vL, vP, vN, vAlb, vLamp, vTone; varying float vSky; varying vec4 vLit;
  void main() { vec4 q = instanceMatrix * vec4(position, 1.0); vL = q.xyz; vP = (modelMatrix * q).xyz; vN = mat3(modelMatrix) * mat3(normalize(instanceMatrix[0].xyz), normalize(instanceMatrix[1].xyz), normalize(instanceMatrix[2].xyz)) * aNor;
    vAlb = pow(aAlb.rgb, vec3(2.2)); vSky = aAlb.a * aAlb.a * 1.6; vLamp = aLamp.rgb * aLamp.rgb * 6.0; vTone = iTone; vLit = iLit; gl_Position = projectionMatrix * modelViewMatrix * q; }`; // iLit：尾灯、车头灯、浓淡、路面高
const fragment = (lit, detail) => lit + detail + `varying vec3 vL, vP, vN, vAlb, vLamp, vTone; varying float vSky; varying vec4 vLit;
  void main() { if (vLit.z < .999 && fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(.06711056, .00583715)))) >= vLit.z) discard;
    vec3 N = normalize(vN), V = normalize(cameraPosition - vP), a = vAlb, l = vL; if (!gl_FrontFacing) N = -N; float nv = max(dot(N, V), 0.0), day = 1.0 - clamp(kmLamp * 1.2, 0.0, 1.0), al = 1.0, h = l.z - vLit.w;
    vec3 R = reflect(-V, N), road = vec3(.13, .13, .135) * (kmAmb + kmSun * .30), env = mix(road, kmMirror(R) * min(.15 + vSky * 1.1, 1.0), smoothstep(-.05, .12, R.z)); vec3 c;
    #if PART == 1 // 车漆：底色上面罩一层清漆，下半截沾一点路上的灰
      a = mix(a * vTone, vec3(.30, .28, .25), .20 * smoothstep(.62, .18, h) * (.5 + kmN(l * 5.0))); float F = .045 + .955 * pow(1.0 - nv, 5.0);
      c = mix(kmShade(a, N, vP, l, vSky, vLamp, .22, .3, 1.0), env, F * .92) + kmSun * wbSunVis(vP, N) * pow(max(dot(R, wbSunDir), 0.0), 380.0) * 1.8;
    #elif PART == 2 // 玻璃：透得见座椅，斜着看映天
      float F = .06 + .94 * pow(1.0 - nv, 4.0); c = mix(vec3(.020, .026, .026) * (kmAmb * min(vSky + .2, 1.0) + kmSun * .12), env, F * mix(.6, 1.0, day)); al = mix(.52, .97, F); a = vec3(.06, .08, .10);
    #elif PART == 3 // 车头灯
      c = mix(kmShade(a * .7, N, vP, l, vSky, vLamp, .7, .2, 1.0), vec3(1.0, .95, .84) * 5.5, clamp(vLit.y, 0.0, 1.0)); a = mix(a, vec3(1.0, .95, .80), vLit.y);
    #elif PART == 4 // 尾灯、刹车灯
      c = kmShade(a * .55, N, vP, l, vSky, vLamp, .6, .2, 1.0) + vec3(1.0, .045, .02) * vLit.x; a += vec3(.9, .02, .0) * vLit.x * .4;
    #else
      c = kmShade(a, N, vP, l, vSky, vLamp, GLOSS, .4, 1.0);
    #endif
    float real = max(step(kmShell(l), 0.0), kmIn); c = kmAir(c, vP); if (real < .999) c = mix(wbHaze(wbPaint(a * 1.05, N, wbVis(vP, N), kmN(vP * 1.9), (1.0 - min(vSky, 1.0)) * .5, 0.0), vP, cameraPosition), c, real); // 屏障外是手绘的画风
    gl_FragColor = vec4(c, al); }`;
// 贴着路面的三片：车底的影子、车头灯照亮的一片、尾灯的一点红。预乘的颜色，影子只压暗，灯光只加亮
const sheetV = `attribute vec3 iTone; attribute vec4 iLit; varying vec2 vQ; varying vec3 vTone; varying vec4 vLit; varying vec3 vP; void main() { vec4 q = instanceMatrix * vec4(position, 1.0); vQ = position.xy * 2.0; vTone = iTone; vLit = iLit; vP = (modelMatrix * q).xyz; gl_Position = projectionMatrix * modelViewMatrix * q; }`;
const sheetF = lit => lit + `varying vec2 vQ; varying vec3 vTone, vP; varying vec4 vLit; void main() { vec2 e = 1.0 - smoothstep(vec2(.52, .40), vec2(1.0), abs(vQ)); if (vLit.x > .5) { gl_FragColor = vec4(0.0, 0.0, 0.0, e.x * e.y * .62 * vLit.z); return; }
  float x = vQ.x * .5 + .5, w = mix(.32, 1.0, x), b = exp(-vQ.y * vQ.y / (w * w) * 3.2) * smoothstep(0.0, .16, x) * smoothstep(1.0, .35, x) * (1.0 - smoothstep(.8, 1.0, abs(vQ.y))); gl_FragColor = vec4(vTone * b * vLit.y * vLit.z * exp(-distance(cameraPosition, vP) / 260.0), 0.0); }`;

export async function createCars(ctx, K) {
  const { base, get, fetchBin, unpack, bind, litGLSL, detailGLSL, km, toWorld, toLocal, yawOf, O, YAW, parent, NO_MIRROR, way } = K, { body, colliders, fx, camera } = ctx, hero = ctx.hero ?? body.state;
  const [meta, buf] = await Promise.all([get('cars.json', base).then(r => r.json()), fetchBin('cars.bin', base)]), spec = meta.cars, rnd = (a, b) => a + Math.random() * (b - a);
  const pick = (list, w) => { let r = Math.random() * list.reduce((s, x) => s + w(x), 0); return list.find(x => (r -= w(x)) <= 0) ?? list[0]; };
  const mats = {}, material = (part, gloss = .06) => mats[part + '/' + gloss] ||= new THREE.ShaderMaterial({ name: `镰仓/车${part}`, defines: { PART: part, GLOSS: gloss.toFixed(2) }, uniforms: bind({}), vertexShader: vertex, fragmentShader: fragment(litGLSL, detailGLSL), transparent: part === 2, depthWrite: part !== 2 });
  const matOf = (k, n) => n.endsWith('paint') ? material(1) : n.endsWith('head') ? material(3) : n.endsWith('tail') ? material(4) : k === 5 ? material(2) : k === 1 ? material(0, .42) : material(0);
  const got = unpack(meta, buf, Object.keys(meta.parts), matOf);

  // 不管 parent 自己有没有挪过，root 都正好是街区坐标
  const root = new THREE.Group(); root.name = '车'; parent.add(root); parent.updateWorldMatrix(true, false);
  root.applyMatrix4(parent.matrixWorld.clone().invert().multiply(new THREE.Matrix4().makeRotationZ(YAW).setPosition(O.x, O.y, O.z)));
  const cap = COUNT + PARKED.length, all = [], M = new THREE.Matrix4(), W = new THREE.Matrix4(), Q = new THREE.Matrix4();
  const batch = (geo, mat, n, local, order = 0, shadow = false) => { const g = geo.clone(), m = new THREE.InstancedMesh(g, mat, n), tone = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3), lit = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
    for (const a of [m.instanceMatrix, tone, lit]) a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iTone', tone); g.setAttribute('iLit', lit); m.count = 0; m.castShadow = shadow; m.renderOrder = order; m.layers.set(NO_MIRROR); m.boundingSphere = new THREE.Sphere(); root.add(m);
    const b = { m, tone, lit, local, lo: new THREE.Vector3(), hi: new THREE.Vector3() }; all.push(b); return b; };
  const put = (b, m, tone, x, y, z, w) => { const i = b.m.count++; b.m.setMatrixAt(i, b.local ? Q.multiplyMatrices(m, b.local) : m); b.tone.setXYZ(i, tone.r, tone.g, tone.b); b.lit.setXYZW(i, x, y, z, w); const e = m.elements; for (const [k, j] of [['x', 12], ['y', 13], ['z', 14]]) { b.lo[k] = i ? Math.min(b.lo[k], e[j]) : e[j]; b.hi[k] = i ? Math.max(b.hi[k], e[j]) : e[j]; } };
  const parts = (n, shadow) => got[n].children.map(o => { o.updateMatrix(); return batch(o.geometry, o.material, n.endsWith('wheel') ? cap * 4 : cap, o.matrix.clone(), o.material === mats['2/0.06'] ? 20 : 0, shadow && o.material !== mats['2/0.06']); });
  const near = spec.map((_, i) => ['paint', 'body', 'head', 'tail'].flatMap(p => parts(`car${i}_${p}`, p === 'paint' || p === 'body'))), wheels = spec.map((_, i) => parts(`car${i}_wheel`, true)), far = spec.map((_, i) => [...parts(`car${i}_fpaint`, true), ...parts(`car${i}_fbody`, false)]);

  // 开车的人：坐在右边，只露出上半身的剪影
  const man = new THREE.LatheGeometry([[0, .62], [.055, .61], [.092, .55], [.098, .48], [.075, .41], [.052, .36], [.06, .32], [.17, .27], [.215, .18], [.20, -.05], [0, -.06]].reverse().map(p => new THREE.Vector2(...p)), 14).rotateX(Math.PI / 2), pn = man.attributes.position.count, alb = new Uint8Array(pn * 4), lamp = new Uint8Array(pn * 4);
  for (let i = 0; i < pn; i++) { const z = man.attributes.position.getZ(i); alb.set(z > .53 ? [38, 32, 29, 120] : z > .33 ? [196, 158, 134, 120] : [84, 92, 108, 110], i * 4); }
  man.setAttribute('aNor', man.attributes.normal); man.setAttribute('aAlb', new THREE.BufferAttribute(alb, 4, true)); man.setAttribute('aLamp', new THREE.BufferAttribute(lamp, 4, true));
  const drivers = batch(man, material(0), COUNT), seat = spec.map(s => new THREE.Matrix4().makeScale(.82, 1, 1).setPosition(s.driver[0], s.driver[1], s.driver[2]));
  const sheet = batch(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ name: '镰仓/车灯影', uniforms: bind({}), vertexShader: sheetV, fragmentShader: sheetF(litGLSL), transparent: true, premultipliedAlpha: true, depthWrite: false }), cap * 3, null, 3), white = new THREE.Color(1, 1, 1), beam = new THREE.Color(1, .88, .66).multiplyScalar(.34), red = new THREE.Color(1, .06, .03).multiplyScalar(.10);

  const kinds = SHARE.map((w, k) => ({ w, k })).slice(0, KINDS), dress = c => { c.k = pick(kinds, x => x.w).k; c.s = spec[c.k]; c.tone = new THREE.Color(c.s.taxi ? '#dfe2e0' : pick(PAINT, x => x[1])[0]); c.want = rnd(9.6, 12.4); c.gap = rnd(1.1, 1.9); c.off = rnd(-.12, .12); return c; };
  // x 是沿行驶方向走了多远：dir=+1 向西（海侧车道），−1 向东（山侧车道）
  const LEN = FROM - TO, lanes = [1, -1].map(dir => { const n = COUNT / 2, list = []; let x = LEN - rnd(5, 40); for (let i = 0; i < n; i++) { const c = dress({ dir, x, v: 10, a: 0, spin: 0, lit: 0, stop: 0, mad: 0, wait: 0 }); list.push(c); x -= Math.max(12, LEN / n * rnd(.35, 1.6)); } for (const c of list) if (c.x < 0) c.wait = rnd(1, 20); return { dir, list, next: 0 }; }); // list[0] 开在最前面
  const holds = HOLDS.map(h => ({ ...h, closed: false, t: rnd(5, h.open[1]) })), uOf = c => c.dir > 0 ? TO + c.x : FROM - c.x, along = (dir, u) => dir > 0 ? u - TO : FROM - u;
  const pose = c => { const at = (u, o) => { const r = way(u); return [r.c + c.dir * (r.hw / 2 + o), r.z]; }, u = uOf(c), a = at(u + c.dir * c.s.xf, c.off), b = at(u + c.dir * c.s.xr, c.off), base = c.s.xf - c.s.xr, du = c.dir * base, dv = a[0] - b[0], l = Math.hypot(du, dv), k = -c.s.xr / base;
    const yaw = Math.atan2(dv, du), ahead = at(u + c.dir * (c.s.xf + 3), c.off); c.u = u; c.y = b[0] + dv * k; c.z = b[1] + (a[1] - b[1]) * k; c.cos = du / l; c.sin = dv / l; c.yaw = yaw; c.steer = clamp(Math.atan2(Math.sin(Math.atan2(ahead[0] - a[0], c.dir * 3) - yaw), Math.cos(Math.atan2(ahead[0] - a[0], c.dir * 3) - yaw)) * 1.3, -.5, .5); c.pitch = Math.atan2(b[1] - a[1], l); };
  const place = (c, m) => m.makeRotationZ(c.yaw).multiply(W.makeRotationY(c.pitch)).setPosition(c.u, c.y, c.z);

  const parked = PARKED.map(p => { const s = spec[p.k], [x, y] = toWorld(p.u, p.v); colliders.addBox({ c: [x, y, O.z + p.w + s.H / 2], h: [s.L / 2, s.W / 2, s.H / 2], yaw: yawOf(p.a) }); return { s, k: p.k, tone: new THREE.Color(p.tone), u: p.u, y: p.v, z: p.w, yaw: p.a, cos: Math.cos(p.a), sin: Math.sin(p.a), pitch: 0, steer: 0, spin: 0, lit: 0, fade: 1, still: true }; });

  const draw = (c, eye, night) => { const near_ = Math.hypot(c.u - eye[0], c.y - eye[1]) < FAR, s = c.s, on = c.still ? 0 : night, tail = c.still ? 0 : .55 * night + c.lit * 2.4; place(c, M);
    for (const b of (near_ ? near : far)[c.k]) put(b, M, c.tone, tail, on, c.fade, c.z);
    if (near_) { if (!c.still) put(drivers, P.multiplyMatrices(M, seat[c.k]), white, 0, 0, c.fade, c.z); for (let i = 0; i < 4; i++) { const sg = i & 1 ? -1 : 1, front = i < 2; P.makeRotationZ((sg > 0 ? 0 : Math.PI) + (front ? c.steer : 0)).multiply(W.makeRotationY(sg * c.spin)).setPosition(front ? s.xf : s.xr, sg * s.wy, s.r); P.premultiply(M); for (const b of wheels[c.k]) put(b, P, white, 0, 0, c.fade, c.z); } }
    const lay = (x, len, wide, tone, dark, k) => { P.makeScale(len, wide, 1).setPosition(x, 0, .045); P.premultiply(M); put(sheet, P, tone, dark, k, c.fade, c.z); };
    lay(0, s.L + .7, s.W + .7, white, 1, 0); if (on > .02) { lay(s.L / 2 + 6.2, 13, 6.4, beam, 0, on); } if (tail > .1 && night > .02) { P.makeRotationZ(Math.PI).multiply(W.makeScale(3.4, 3, 1)).setPosition(-s.L / 2 - 1.5, 0, .045); P.premultiply(M); put(sheet, P, red, 0, tail * night, c.fade, c.z); } };
  const P = new THREE.Matrix4();

  const block = (c, u, v, w) => { // 人贴着车：沿最近的一边让开
    const dx = u - c.u, dy = v - c.y, fx_ = dx * c.cos + dy * c.sin, fy = -dx * c.sin + dy * c.cos, a = c.s.L / 2 + .30, b = c.s.W / 2 + .30; if (Math.abs(fx_) >= a || Math.abs(fy) >= b || w > c.z + c.s.H || w < c.z - 1.6) return;
    let x = fx_, y = fy; if (a - Math.abs(fx_) < b - Math.abs(fy)) x = Math.sign(fx_) * a; else y = (Math.sign(fy) || 1) * b; const [wx, wy] = toWorld(c.u + x * c.cos - y * c.sin, c.y + x * c.sin + y * c.cos); hero.pos.x = wx; hero.pos.y = wy; body.settle(); };

  const update = dt => {
    if (dt <= 0) return; dt = Math.min(dt, .1); const [hu, hv] = toLocal(hero.pos.x, hero.pos.y), hw = hero.pos.z - O.z, eye = toLocal(camera.position.x, camera.position.y), night = clamp(km.kmLamp.value * 1.3, 0, 1), afoot = !['fly', 'drive', 'surf'].includes(hero.state);
    for (const h of holds) if ((h.t -= dt) <= 0) { h.closed = !h.closed; h.t = rnd(...(h.closed ? h.shut : h.open)); }
    for (const L of lanes) { let lead = null;
      for (const c of L.list) { if (c.wait > 0) { const last = L.list.reduce((m, o) => o !== c && !(o.wait > 0) ? Math.min(m, o.x - o.s.L / 2) : m, 1e9); if ((c.wait -= dt) > 0) continue; if (last < 16) { c.wait = .5; continue; } c.x = 0; c.v = Math.min(c.want, last < 40 ? 7 : 11); c.wait = 0; L.mixed = true; continue; }
        const nose = c.x + c.s.L / 2; let target = c.want, person = false; const heed = (gap, v) => { const b = 3.2, g = Math.max(gap, 0); target = Math.min(target, gap <= 0 ? 0 : -b * .55 + Math.sqrt(b * b * .3 + v * v + 2 * b * g)); };
        if (lead) heed(Math.min(lead.x - lead.s.L / 2 - nose - 1.8, (lead.x - lead.s.L / 2 - nose - 1.8) / c.gap * 1.2), lead.v);
        for (const h of holds) if (h.closed) { const g = along(c.dir, h.u) - h.half - nose; if (g > -1 && g > c.v * c.v / 11 - 1) heed(g, 0); }
        if (hero.state !== 'fly') { const g = along(c.dir, hu) - nose; if (g > -c.s.L && g < 45) { const r = way(hu), side = Math.abs(hv - (r.c + c.dir * r.hw / 2)); if (side < c.s.W / 2 + .75 && Math.abs(hw - r.z) < 2.4) { heed(g - 2.6, 0); person = g < 14; } } }
        const acc = clamp((target - c.v) / Math.max(dt, .05), -7.5, 1.5 * (1 - .6 * c.v / 14)); c.v = Math.max(0, c.v + acc * dt); if (c.v < .04 && target < .3) c.v = 0; c.lit = damp(c.lit, acc < -.7 || c.v < .15 ? 1 : 0, 14, dt);
        c.stop = person && c.v < .6 ? c.stop + dt : 0; if (c.stop > 1.6 && (c.mad -= dt) <= 0) { c.mad = rnd(5, 9); const [x, y] = toWorld(c.u, c.y); fx.emit('sound', { id: 'horn', pos: new THREE.Vector3(x, y, O.z + c.z + .8), gain: .22 }); }
        pose(c); c.seen = true; const step = c.v * dt * Math.abs(c.cos); c.x += step; c.spin = (c.spin + c.v * dt / c.s.r) % (Math.PI * 2); c.fade = clamp(Math.min(c.x, LEN - c.x) / FADE, 0, 1); lead = c; }
      if (L.mixed) { L.mixed = false; L.list.sort((a, b) => (a.wait > 0) - (b.wait > 0) || b.x - a.x); } /* 刚进来的排到末尾，前车永远在前面 */ const head = L.list[0]; if (head && !(head.wait > 0) && head.x >= LEN) { L.list.shift(); dress(head); head.x = 0; head.seen = false; head.wait = rnd(1.5, 9); L.list.push(head); } }
    for (const b of all) b.m.count = 0;
    for (const L of lanes) for (const c of L.list) if (!(c.wait > 0) && c.seen) { if (afoot && c.fade > .5) block(c, hu, hv, hw); draw(c, eye, night); }
    for (const c of parked) draw(c, eye, night);
    for (const b of all) { b.m.visible = b.m.count > 0; if (!b.m.visible) continue; for (const a of [b.m.instanceMatrix, b.tone, b.lit]) { a.clearUpdateRanges(); a.addUpdateRange(0, b.m.count * a.itemSize); a.needsUpdate = true; } b.m.boundingSphere.center.addVectors(b.lo, b.hi).multiplyScalar(.5); b.m.boundingSphere.radius = b.lo.distanceTo(b.hi) / 2 + 9; }
  };
  return { update, holds, root }; // holds[i].closed：两处路口现在是不是拦着车，信号灯可以跟着它走
}
