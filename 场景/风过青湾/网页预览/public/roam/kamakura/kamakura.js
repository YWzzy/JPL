// 镰仓高校前道口：接在大地图东边真实的位置上，隔着一层透明的屏障。里面写实，外面还是手绘。
// 建模、烘焙在 场景/镰仓/scripts（web_export.py 导出到 assets/kamakura）；位置和地形在 place.js，光和天空在 look.js。
// 电车按时刻过道口：先响警报、落杆，车过以后升杆。天色、天气、季节、雨雪、投影都读全场共用的那一份。
import * as THREE from 'three';
import { get, fetchBin } from '../../bin.js';
import { light } from '../light.js';
import { O, UX, UY, YAW, SEGS, toLocal, toWorld, yawOf, placed, shell, onShell, bubble, land, shore, drawn, addGrid, noise, geo, way, BUILT, NEAR, MID_U, EDGE, SHOPS } from './place.js';
import { bind, km, stepLook, skyGLSL, litGLSL, detailGLSL } from './look.js';
import { createSea, sandGLSL } from './sea.js';
import { paneGLSL } from './panes.js';
import { loadAtlas, planted, forest, lawn, stepGreen, leafMats } from './green.js';

const base = new URL('../../assets/kamakura/', import.meta.url), { clamp, smoothstep, damp } = THREE.MathUtils, V = (...a) => new THREE.Vector3(...a), RIP = 8;
const GREEN = 12, SPEED = 7.8, GAP = [46, 80], HALF = 12.7, LINE = [-770, 175]; // 行人灯绿几秒；电车米/秒；两班之间隔几秒；半列车长；电车从哪儿开到哪儿

export async function createKamakura(ctx) {
  const { scene, camera, terrain, colliders, fx, hero, body, gl, NO_MIRROR } = ctx, SITES = await Promise.all(SEGS.map(async D => ({ D, id: D.id, meta: await get(`kamakura_${D.id}.json`, base).then(r => r.json()), state: 'idle', wait: null }))), meta = SITES[0].meta;
  const root = new THREE.Group(); root.name = '镰仓'; scene.add(root); for (const s of SITES) { s.real = placed(new THREE.Group()); s.real.name = s.D.name; s.real.visible = false; root.add(s.real); } const real = SITES[0].real;
  // 高度先到：走过去之前地面就是对的
  await Promise.all(SITES.map(async s => { const h = s.meta.height, q = new Uint16Array(await fetchBin(`height_${s.id}.bin`, base)), n = h.nx * h.ny, k = (h.zmax - h.zmin) / 65535, read = at => Float32Array.from({ length: n }, (_, i) => h.zmin + q[at + i] * k); addGrid(h.grid = { ...h, d: read(0), low: read(n + h.pad) }); const wall = ([u, v, w, a, b, c]) => { const [x, y] = toWorld(u, v); return colliders.addBox({ c: [x, y, O.z + w], h: [a, b, c], yaw: YAW }); }; s.meta.boxes.forEach(wall); s.shut = (s.meta.open || []).map(wall); /* 能进的三栋：室内到位前先整栋挡着 */ }));

  // —— 屏障 ——
  const rip = { value: Array.from({ length: RIP }, () => new THREE.Vector4(0, 0, 0, 99)) }, ripS = { value: new Float32Array(RIP) }; let ripAt = 0;
  const touch = (p, s = 1) => { rip.value[ripAt].set(...p, 0); ripS.value[ripAt] = s; ripAt = (ripAt + 1) % RIP; };
  const ripGLSL = `uniform vec4 kmRip[${RIP}]; uniform float kmRipS[${RIP}];
    vec2 kmRipple(vec3 l) { float h = 0.0, g = 0.0; for (int i = 0; i < ${RIP}; i++) { vec4 r = kmRip[i]; if (r.w > 6.0) continue; float d = distance(l, r.xyz), s = kmRipS[i], front = r.w * 5.2, w = .55 + r.w * .35, e = (d - front) / w;
      float k = s * exp(-e * e * .5) * exp(-r.w * .62) / (1.0 + d * .035); h += k * sin(d * 5.2 / (1.0 + r.w * .22) - r.w * 9.0); g += k + s * .8 * exp(-d * d * 1.6) * exp(-r.w * 1.7); } return vec2(h, g); }`;
  const veilMat = new THREE.ShaderMaterial({ name: '屏障', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bind({ kmRip: rip, kmRipS: ripS, uDoor: { value: 0 } }),
    vertexShader: 'varying vec3 vP, vL, vN; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vL = position; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: litGLSL + ripGLSL + `varying vec3 vP, vL, vN; uniform float uDoor;
      void main() {
        vec3 V = normalize(cameraPosition - vP), N = normalize(vN); float nv = abs(dot(N, V)), rim = pow(1.0 - nv, 5.0); vec2 r = kmRipple(vL); float d = distance(cameraPosition, vP), line = smoothstep(.10, .65, r.x), dark = smoothstep(.10, .65, -r.x); // 波峰亮、波谷暗，像水面立了起来
        if (vP.z < .0 || rim * .10 + r.y * .10 + line * .5 + dark * .16 + uDoor < .006) discard; // 绝大多数时候整层都看不见，到这里就结束
        float film = .5 + .5 * sin(6.0 * nv + vL.z * .10 + kmF(vL * .06 + wbTime * .03) * 7.0 + r.x * 3.0); vec3 hue = mix(vec3(.62, .80, 1.0), vec3(1.0, .76, .86), film); vec3 sky = kmBase(reflect(-V, N) * vec3(1.0, 1.0, sign(reflect(-V, N).z)), 4.0);
        float a = rim * .10 + clamp(r.y, 0.0, 1.0) * .10 + line * .50 + dark * .16 + uDoor * (.10 + .14 * film); vec3 c = mix(sky * 1.25 + .02, hue * (dot(sky, vec3(.33)) * 1.6 + .10), .45 + .3 * line); c = mix(c, sky * .35, dark * (1.0 - line));
        float near1 = smoothstep(.25, 1.1, d); a *= near1; // 贴着脸的时候不糊住画面
        gl_FragColor = vec4(c, clamp(a, 0.0, .85));
      }` });
  const veil = placed(new THREE.Mesh(bubble(), veilMat)); veil.name = '屏障'; veil.renderOrder = 60; veil.frustumCulled = false; veil.layers.set(NO_MIRROR); root.add(veil);

  // —— 屏障里的天空：盖在手绘的天和云上面，镜头出去就收掉 ——
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({ name: '写实天空', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bind({}),
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 q = projectionMatrix * vec4(mat3(viewMatrix) * position * 26000.0, 1.0); gl_Position = q; }', fragmentShader: lightless(skyGLSL) + 'varying vec3 vD; void main() { vec3 d = normalize(vD); gl_FragColor = vec4(kmSky(vec3(d.xy, abs(d.z))), kmIn); }' }));
  sky.frustumCulled = false; sky.renderOrder = -700; sky.layers.set(NO_MIRROR); root.add(sky);

  // —— 屏障外：手绘的海岸、山坡、房子和树。和里面用同一个高度函数，正好沿着屏障切开 ——
  let woods = null; let town = null; const lots = []; const outside = placed(new THREE.Group()); outside.name = '镰仓外圈'; root.add(outside);
  // 外圈的地面、房子、树铺满整片，只在已经载入的街区那几块让开；没载入的路段先由它顶着
  const holes = { value: SEGS.map(() => new THREE.Vector4(1, 1, 0, 0)) }, box = SITES.map(s => s.meta.ground.wide), clear = (u, v, r) => box.every(q => u < q[0] - r || u > q[2] + r || v < q[1] - r || v > q[3] + r) || shell(u, v, land(u, v)) > .06;
  {
    const n = 230, R = EDGE, rows = (() => { const l = Array.from({ length: n }, (_, j) => { const t = j / (n - 1) * 2 - 1; return (Math.sign(t) * (Math.abs(t) * 330 + Math.abs(t) ** 3.4 * (R - 330))) * .96; }); { let b = 0; l.forEach((q, j) => { if (Math.abs(q - 12.86) < Math.abs(l[b] - 12.86)) b = j; }); l[b] = 12.86; l[b + 1] = 13.62; } /* 堤顶、堤脚各占一行 */ return l.sort((a, b) => a - b); })(), at = i => { const t = i / (n - 1) * 2 - 1; return MID_U + Math.sign(t) * (Math.abs(t) * 620 + Math.abs(t) ** 3.4 * (R - 620)); }, P = new Float32Array(n * n * 3), I = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const u = at(i), a = way(u), v = rows[j] + (a.wall - 13.1) * smoothstep(rows[j], -70, 8), [x, y] = toWorld(u, v), q = v - a.wall; P.set([u, v, q > -.6 && q < 3 ? shore(u, v) : q >= 3 && v < a.shore ? land(u, v) : terrain.height(x, y) - O.z], (j * n + i) * 3); /* 堤岸一带用算式，和街区里的海堤对得齐 */ if (i && j) { const o = j * n + i; I.push(o - n - 1, o - n, o, o - n - 1, o, o - 1); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '外圈地面', side: THREE.DoubleSide, uniforms: bind({ kmHole: holes }), vertexShader: litGLSL + `uniform vec4 kmHole[${SEGS.length}]; ` + 'varying vec3 vP, vN, vL; void main() { vec3 q = position; float s = 0.0; for (int i = 0; i < ' + SEGS.length + '; i++) { vec4 h = kmHole[i]; s = max(s, smoothstep(0.0, 3.0, min(min(q.x - h.x, h.z - q.x), min(q.y - h.y, h.w - q.y)))); } q.z -= .5 * s * smoothstep(0.0, -.030, kmShell(position)); vec4 w = modelMatrix * vec4(q, 1.0); vP = w.xyz; vL = q; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: litGLSL + sandGLSL + `uniform vec4 kmHole[${SEGS.length}]; varying vec3 vP, vN, vL; float band(float v, float c, float w) { return 1.0 - smoothstep(w, w + max(fwidth(v), .02), abs(v - c)); } float kmBandX(float x, float w) { float f = abs(fract(x) - .5), a = max(fwidth(x), 1e-4); return (1.0 - smoothstep(w, w + a, f)) * min(1.0, .25 / a); }
        void main() { if (kmShell(vL) < -.05) for (int i = 0; i < ${SEGS.length}; i++) { vec4 h = kmHole[i]; if (vL.x > h.x + 4.0 && vL.x < h.z - 4.0 && vL.y > h.y + 4.0 && vL.y < h.w - 4.0) discard; } /* 往街区里多铺几米、压低半米，垫住接缝 */ vec3 N = normalize(vN); if (N.z < 0.0) N = -N; float d = distance(cameraPosition, vP), n = kmN(vL * vec3(.09, .09, 0.0)) * .6 + kmN(vL * vec3(.4, .4, 0.0)) * .4, brk = kmN(vL * vec3(1.7, 1.7, .5));
          vec3 c = mix(vec3(.10, .185, .055), vec3(.155, .25, .075), smoothstep(.35, .65, n)); c = wbGrassYear(c, vP.xy); float v = vL.y, u = vL.x; vec4 w0 = kmWayAt(u, 0), wr = kmWayAt(u, 1); float rv = v - wr.z;
          float wall = smoothstep(w0.w - .24, w0.w - .20, v) * smoothstep(w0.w + .62, w0.w + .50, v); if (wall > .5) { N = normalize(vec3(kmUY, .06)); } c = mix(c, vec3(.30, .26, .21), step(w0.w - .2, v)); c = mix(c, vec3(.165, .155, .14) * (.66 + .55 * kmN(vec3(u * .9, vL.z * .22, 3.0))) * (1.0 - .45 * max(kmBandX(vL.z * .55, .010), kmBandX(u / 2.4, .012))) * mix(.62, 1.0, smoothstep(-8.0, -5.2, vL.z + 1.2 * kmN(vec3(u * .7, 1.0, 1.0)))), wall); float road = band(v, w0.x, w0.y), walk = max(band(v, w0.x + w0.y + 1.3, 1.3), band(v, w0.x - w0.y - 1.0, .9)), bed = band(rv, 0.0, 1.7), beach = smoothstep(w0.w + .1, w0.w + 1.5, v) * (1.0 - wall); c = mix(c, vec3(.36, .31, .25), beach); c = mix(c, vec3(.215, .18, .15), beach * smoothstep(-9.0, -9.9, vL.z));
          if (v < w0.w - .22 && (v > w0.x - w0.y - 3.4 || abs(rv) < 2.6)) { c = mix(c, vec3(.30, .29, .27), max(smoothstep(-3.4, -3.0, v - w0.x + w0.y), smoothstep(2.6, 2.2, abs(rv)))); c = mix(c, vec3(.155, .16, .175), road); c = mix(c, vec3(.40, .385, .36), walk); c = mix(c, vec3(.25, .19, .14) * (.75 + .5 * brk), bed);
            float tie = bed * step(abs(rv), 1.05) * step(.62, fract(u / .62)); c = mix(c, vec3(.33, .25, .17), tie * .8); c = mix(c, vec3(.42, .40, .40), max(band(rv, .57, .035), band(rv, -.57, .035)));
            c = mix(c, vec3(.78), max(band(v, w0.x - w0.y + .3, .07), band(v, w0.x + w0.y - .3, .07))); c = mix(c, vec3(.74, .40, .10), band(v, w0.x, .10)); }
          float vis = wbVis(vP, N); vec3 b = c; c = wbHaze(wbPaint(c, N, vis, brk, 0.0, 0.0), vP, cameraPosition);
          if (kmIn > .001) { float f = kmN(vL * vec3(.55, .55, .2)), g = kmN(vL * vec3(5.0, 5.0, 2.0)); float veg = smoothstep(.02, .06, b.g - max(b.r, b.b)), w1 = kmN(vL * vec3(.045, .045, 0.0)), w2 = kmN(vL * vec3(.17, .17, .05) + 9.0); vec3 under = mix(vec3(.030, .038, .016), vec3(.070, .082, .030), f), dry = mix(vec3(.125, .108, .062), vec3(.105, .088, .066), w2); under = mix(under, dry, smoothstep(.52, .74, w1 * .6 + w2 * .4)); b = mix(b, under * (.60 + .55 * f + .45 * g), veg); float sh = 0.0, fr = 0.0; if (v > w0.w + .1 && wall < .5) kmSand(vL, d, b, sh, fr); /* 林下的暗绿、枯草、露土混着来 */ c = mix(c, kmAir(kmShade(b, N, vP, vL, .95, vec3(0.0), .06, .4, 1.0), vP), kmIn); } gl_FragColor = vec4(c, 1.0); }` })); m.receiveShadow = true; m.renderOrder = 2.1; m.frustumCulled = false; outside.add(m);
    // 房子、树：不多，立在坡上
    const paint = extra => new THREE.ShaderMaterial({ uniforms: bind({}), vertexShader: `varying vec3 vP, vN, vC; varying float vS; void main() { vec4 q = instanceMatrix * vec4(position, 1.0), w = modelMatrix * q; vP = w.xyz; vN = mat3(modelMatrix) * mat3(instanceMatrix) * normal; vC = color * instanceColor; vS = float(gl_InstanceID); ${extra} gl_Position = projectionMatrix * viewMatrix * w; }`, vertexColors: true,
      fragmentShader: litGLSL + `varying vec3 vP, vN, vC; varying float vS; void main() { vec3 N = normalize(vN), c = vC; float brk = kmN(vP * 1.9); if (vC.g > vC.r * 1.15 && vC.g > vC.b * 1.2) c = wbLeafYear(c * (.8 + .5 * brk), fract(vS * .618), .45); float vis = wbVis(vP, N); vec3 b = c, rl = vec3(0.0); if (kmIn > .001) { vec3 l = kmLocal(vP); float st = 1.0 - .30 * smoothstep(.45, .8, kmN(vec3(l.xy * .9, l.z * .18))); rl = kmShade(b * st * .82, N, vP, l, .9, vec3(0.0), .05, .5, 1.0); rl = kmAir(rl, vP); } c = wbPaint(c, N, vis, brk, 0.0, 0.0);
        gl_FragColor = vec4(mix(wbHaze(c, vP, cameraPosition), rl, kmIn), 1.0); }` });
    const tint = (g, c) => { const q = g.index ? g.toNonIndexed() : g, k = q.attributes.position.count, a = new Float32Array(k * 3); for (let i = 0; i < k; i++) a.set(c, i * 3); q.setAttribute('color', new THREE.BufferAttribute(a, 3)); q.deleteAttribute('uv'); return q; };
    const fuse = l => { const q = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'color']) { const a = l.map(g => g.attributes[k].array), o = new Float32Array(a.reduce((s, b) => s + b.length, 0)); let i = 0; for (const b of a) { o.set(b, i); i += b.length; } q.setAttribute(k, new THREE.BufferAttribute(o, 3)); } return q; };
    const homes = [], woodsAt = [], col = new THREE.Color(), m4 = new THREE.Matrix4(), e = new THREE.Euler(), q4 = new THREE.Quaternion(), rise = (u, v) => terrain.height(...toWorld(u, v)) - O.z, put = (l, u, v, turn, s) => { const w = rise(u, v); /* 边上地形往老地图过渡，得问合好以后的高度 */ l.push([new THREE.Matrix4().compose(V(u, v, w), q4.setFromEuler(e.set(0, 0, turn)), V(s, s, s)).clone()]); rnd(); /* 多取一个随机数：后面的树和房子位置不能变 */ };
    const free = (u, v, r) => rise(u, v) > -O.z + 3 && clear(u, v, r) && homes.every(([m]) => Math.hypot(m.elements[12] - u, m.elements[13] - v) > r + (m.elements[10] - 1) * 5.6);
    let a = 7; const rnd = () => (a = a * 16807 % 2147483647) / 2147483647;
    // 高校前一带按地图上的真实轮廓摆，再往外才是随手铺的
    for (const [u, v, w, d, t] of BUILT.filter(b => b[2] * b[3] > 45).map(b => [...b, Math.abs(b[1] - way(b[0]).rail)]).sort((a, b) => a[6] - b[6]).slice(0, 900)) if (homes.length < 430 && free(u, v, 5)) put(homes, u, v, t, clamp(Math.sqrt(w * d) / 9.4, .7, 1.9)); // 离铁路近的先摆
    for (let k = 0; k < 500 && homes.length < 470; k++) { const u = rnd() < .5 ? 200 + rnd() * 330 : -1290 - rnd() * 260, v = way(u).rail - 11 - rnd() ** 1.6 * 260; if (free(u, v, 13)) put(homes, u, v, (rnd() - .5) * .3, .85 + rnd() * .3); }
    // 树：坡上越往里越密，海边常绿阔叶为主，掺三成黑松，树脚下是灌丛
    const taken = new Set(), dense = (u, v) => .50 + .50 * smoothstep(-v, 30, 130) * smoothstep(noise(u / 70 + 3, v / 70), .25, .50);
    for (let k = 0; k < 42000 && woodsAt.length < 4600; k++) { const u = MID_U + (rnd() * 2 - 1) * 1000, v = Math.min(way(u).rail, way(u).c - 12) - 9 - rnd() ** 1.05 * 440, low = rnd() < .30, g = low ? 2.4 : 4.4, key = Math.round(u / g) + ',' + Math.round(v / g) + (low ? 'b' : ''); if (rnd() > dense(u, v) || taken.has(key) || !free(u, v, low ? 6.2 : 7.8)) continue; taken.add(key);
      const kind = low ? 5 : rnd() < .28 ? 3 + (rnd() * 2 | 0) : rnd() * 3 | 0, s = low ? .7 + rnd() * .8 : .72 + rnd() * .55, w = rise(u, v); woodsAt.push({ kind, u, v, w, m: new THREE.Matrix4().compose(V(u, v, w - .15), q4.setFromEuler(e.set(0, 0, rnd() * 6.283)), V(s, s, s * (.9 + rnd() * .25))) }); }
    // 房子：六种整栋的，110 米以内用细模型（按 120 米一格分堆），再远换省面的；两份尺寸、开窗、阳台都对得上
    Promise.all([fetchBin('homes.bin', base), fetchBin('homes_far.bin', base), get('kamakura_h.json', base).then(r => r.json())]).then(([nb, fb, hm]) => {
      const own = {}, group = new THREE.Group(), mat = k => own[k] ||= propMat(k, { out: true }), names = p => Object.keys(hm.parts).filter(k => k.startsWith(p)), fine = names('home'), plain = names('far'), near = unpack(hm, nb, fine, mat), far = unpack(hm, fb, plain, mat), heaps = new Map(), P = V(), Q = new THREE.Quaternion(), Z = V(); group.name = '外圈房子';
      for (const [m] of homes) { const u = m.elements[12], v = m.elements[13], n = Math.floor(noise(u * 3.1 + 5, v * 2.7) * 997) % fine.length, k = n + '|' + Math.floor(u / 120) + '|' + Math.floor(v / 120); m.decompose(P, Q, Z); const s = clamp(Z.x, .86, 1.22); if (!heaps.has(k)) heaps.set(k, { n, l: [], meshes: [], near: null }); heaps.get(k).l.push(new THREE.Matrix4().compose(P, Q, Z.set(s, s, clamp(s, .92, 1.08)))); }
      const piece = (o, l, name) => { const p = new THREE.InstancedMesh(o.geometry, o.material, l.length); o.updateMatrix(); l.forEach((m, i) => p.setMatrixAt(i, m4.multiplyMatrices(m, o.matrix))); p.name = name; p.castShadow = o.castShadow && o.name.endsWith('/0'); p.renderOrder = 2.2; /* 排在街区和地面后面：多半被前排挡着 */ group.add(p); return p; }, sphere = l => { const c = l.reduce((a, m) => a.add(P.setFromMatrixPosition(m)), V()).divideScalar(l.length); return new THREE.Sphere(c, Math.max(...l.map(m => P.setFromMatrixPosition(m).distanceTo(c))) + 14); };
      for (const [k, h] of heaps) { h.S = sphere(h.l); for (const o of near[fine[h.n]].children) { const p = piece(o, h.l, '外圈房子/' + k); p.boundingSphere = h.S; p.visible = false; h.meshes.push(p); } }
      const list = [...heaps.values()], area = h => Math.floor(h.S.center.x / 420) + '|' + Math.floor(h.S.center.y / 420), wide = plain.flatMap((name, n) => [...new Set(list.filter(h => h.n === n).map(area))].map(k => { const hs = list.filter(h => h.n === n && area(h) === k), all = hs.flatMap(h => h.l), S = sphere(all); return { hs, S, ps: far[name].children.map(o => { const own = new THREE.Mesh(new THREE.BufferGeometry(), o.material); for (const [k, a] of Object.entries(o.geometry.attributes)) own.geometry.setAttribute(k, a); own.geometry.setIndex(o.geometry.index); own.geometry.boundingSphere = o.geometry.boundingSphere; own.position.copy(o.position); own.scale.copy(o.scale); own.name = o.name; own.castShadow = o.castShadow; const p = piece(own, all, '外圈房子/远' + n); p.userData.lods = o.userData.lods; p.boundingSphere = S; p.userData.at = o.matrix; return p; }) }; })); // 省面版四百来米一片，背后的整片不画
      town = { list, wide, fill() { wide.forEach(({ hs, ps }) => { const l = hs.filter(h => !h.near).flatMap(h => h.l); for (const p of ps) { l.forEach((m, i) => p.setMatrixAt(i, m4.multiplyMatrices(m, p.userData.at))); p.count = l.length; p.visible = l.length > 0; p.instanceMatrix.needsUpdate = true; } }); } };
      outside.add(group); ctx.warm?.add(group); }).catch(e => console.warn('外圈的房子没有载入：', e));
    { const bark = paint(''); Promise.all([loadAtlas(get, base, gl), fetchBin('trees.bin', base), get('trees.json', base).then(r => r.json())]).then(([, buf, tm]) => { woods = forest(buf, tm, woodsAt, bark); outside.add(woods); ctx.warm?.add(woods); }).catch(e => console.warn('外圈的树没有载入：', e)); }
    for (const [m] of homes) { const [x, y] = toWorld(m.elements[12], m.elements[13]), s = m.elements[10]; colliders.addBox({ c: [x, y, O.z + m.elements[14] + 2.8 * s], h: [4.3 * s, 3.6 * s, 2.8 * s], yaw: YAW + Math.atan2(m.elements[1], m.elements[0]) }); }
    // 江之岛、伊豆大岛：按真实经纬度，大小按地图比例，从道口看过去和现实里一样大
    const isle = (lat, lon, rx, ry, h, turn, name, shape) => { const [x, y] = geo(lat, lon), N = 64, P2 = [], I2 = []; for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) { const s = i / N * 2 - 1, t = j / N * 2 - 1, r = Math.hypot(s, t), k = shape(s, t, r) * (.86 + .28 * noise(i / 5, j / 5)); P2.push(s * rx, t * ry, k * h - 2 - smoothstep(r, .92, 1.1) * h * .3); if (i && j) { const o = j * (N + 1) + i; I2.push(o - N - 2, o - N - 1, o, o - N - 2, o, o - 1); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P2, 3)); g.setIndex(I2); g.computeVertexNormals(); const m = new THREE.Mesh(g, isleMat); m.name = name; m.position.set(x, y, 0); m.rotation.z = turn; m.renderOrder = 2; root.add(m); return m; };
    const isleMat = new THREE.ShaderMaterial({ name: '海岛', uniforms: bind({}), vertexShader: 'varying vec3 vP, vN; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: litGLSL + `varying vec3 vP, vN; void main() { vec3 N = normalize(vN); if (vP.z < -.4) discard; float n = kmN(vP * .16), b = kmN(vP * .55); vec3 c = mix(vec3(.075, .15, .05), vec3(.12, .20, .07), n); c = mix(c, vec3(.36, .30, .22), smoothstep(.62, .45, N.z) * .8); c = mix(c, vec3(.40, .37, .33), smoothstep(2.6, 1.2, vP.z)); c = wbLeafYear(c, n, .6); c = wbPaint(c, N, 1.0, b, 0.0, 0.0);
        float w = step(.90, kmH(floor(vP * vec3(.45, .45, .6)))) * smoothstep(9.0, 2.0, vP.z) * step(1.0, vP.z); c = mix(c, vec3(1.0, .72, .38), w * smoothstep(.2, .7, wbNight)); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), 1.0); }` });
    isle(35.2995, 139.4795, 96, 46, 19, YAW + .25, '江之岛', (s, t, r) => Math.max(0, 1 - r ** 3.2) * (.8 + .2 * Math.cos(s * 2)) * (s > .55 ? .7 : 1)); isle(34.728, 139.394, 1650, 1300, 214, .3, '伊豆大岛', (s, t, r) => Math.max(0, 1 - r) ** .9 * (1 + .12 * Math.cos(r * 9)));
    { const [x, y] = geo(35.2998, 139.4785), L = fuse([tint(new THREE.CylinderGeometry(.7, 1.0, 14, 10).rotateX(Math.PI / 2).translate(0, 0, 7), [.62, .64, .66]), tint(new THREE.CylinderGeometry(2.0, 1.4, 2.2, 14).rotateX(Math.PI / 2).translate(0, 0, 13.4), [.70, .72, .74]), tint(new THREE.CylinderGeometry(.25, .6, 4, 8).rotateX(Math.PI / 2).translate(0, 0, 16.4), [.66, .68, .7])]), m = new THREE.InstancedMesh(L, paint(''), 1); m.setMatrixAt(0, m4.identity()); m.setColorAt(0, col.set('#ffffff')); m.position.set(x, y, 15); m.name = '海蜡烛'; m.frustumCulled = false; root.add(m); }
  }

  // —— 海：屏障里是写实的水，外面是手绘的水（sea.js） ——
  const water = createSea({ gl, root, placed, NO_MIRROR });

  // —— 写实的一半：走近了才下载 ——
  const flat = { uR: { value: new THREE.Matrix3() } }, turnM = a => new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().makeRotationZ(a)); flat.uR.value.copy(turnM(YAW));
  const propMat = (k, own = {}) => new THREE.ShaderMaterial({ name: '镰仓/' + k, side: k === 3 ? THREE.DoubleSide : THREE.FrontSide, defines: { KIND: k, SHOPS: SHOPS.length, ...(own.out ? { OUT: 1 } : {}), ...(own.inner ? { INNER: 1 } : {}), ...(own.car ? { CAR: 1 } : {}) }, uniforms: bind({ uR: own.uR || flat.uR, uOn: own.uOn || { value: 1 }, kmShopC: { value: SHOPS.map(q => V(...q.c)) }, kmShopH: { value: SHOPS.map(q => V(...q.h)) } }), transparent: k === 5, depthWrite: k !== 5,
    vertexShader: `attribute vec4 aAlb, aLamp; attribute vec3 aNor; uniform mat3 uR; uniform vec3 kmO; uniform vec2 kmUX, kmUY; varying vec3 vL, vP, vN, vAlb, vLamp; varying float vSky; flat varying int vId; ${windNote} void main() { vec3 q = position; mat4 M = modelMatrix;
      #ifdef USE_INSTANCING
        M = M * instanceMatrix;
      #endif
      vec4 w = M * vec4(q, 1.0); vP = w.xyz; { vec3 e = w.xyz - kmO; vL = vec3(dot(e.xy, kmUX), dot(e.xy, kmUY), e.z); } vN = uR * aNor;
      #ifdef OUT
        vN = mat3(modelMatrix) * mat3(normalize(instanceMatrix[0].xyz), normalize(instanceMatrix[1].xyz), normalize(instanceMatrix[2].xyz)) * aNor;
      #endif
       vAlb = pow(aAlb.rgb, vec3(2.2)); vSky = aAlb.a * aAlb.a * 1.6; vLamp = aLamp.rgb * aLamp.rgb * 6.0; vId = int(aLamp.a * 255.0 + .5);
      #if KIND == 3
        float sway = sin(wbTime * 1.7 + w.x * .9 + w.y * .7) * .5 + sin(wbTime * 3.9 + w.x * 2.3) * .25; w.xy += wbWindDir * sway * .022 * (1.0 + 2.2 * wbGustK); gl_Position = projectionMatrix * viewMatrix * w;
      #else
        gl_Position = projectionMatrix * viewMatrix * w;
      #endif
      }`.replace('wbWindDir', 'vec2(.8, .6)').replace('wbGustK', 'wbRain.y'),
    fragmentShader: litGLSL + detailGLSL + `varying vec3 vL, vP, vN, vAlb, vLamp; varying float vSky; flat varying int vId; uniform float uOn; uniform vec3 kmShopC[SHOPS], kmShopH[SHOPS];
      
      ${paneGLSL}
      void main() {
        vec3 l = vL;
        #ifdef OUT
          // 外圈的房子本来就避开了街区
        #elif !defined(INNER)
          if (kmShell(l) > 0.0) discard;
        #endif
        vec3 N = normalize(vN), a = vAlb; if (!gl_FrontFacing) N = -N; float d = distance(cameraPosition, vP); vec3 V = normalize(cameraPosition - vP);
        #if KIND == 0
          vec3 nl = vec3(dot(N.xy, kmUX), dot(N.xy, kmUY), N.z); float h = kmDetail(vId, l, nl, d, a); if (d < 34.0) N = kmBump(N, l, h, d); vec3 c = kmShade(a, N, vP, l, vSky, vLamp, vId == 7 ? .30 : .06, .7, 1.0);
        #elif KIND == 1
          float f = 1.0 - smoothstep(4.0, 18.0, d); if (f > .0) a *= mix(1.0, .86 + .28 * kmN(l * 31.0), f); vec3 c = kmShade(a, N, vP, l, vSky, vLamp, .42, .6, 1.0);
        #elif KIND == 2
          vec3 c = kmPane(N, V, l, a, vSky, vLamp, 1.0);
        #elif KIND == 3
          a = wbLeafYear(wbGrassYear(a, vP.xy), fract(floor(l.x * .4) * .37 + floor(l.y * .4) * .61), .55); vec3 c = kmShade(a, N, vP, l, vSky, vLamp, .22, .4, 1.0); c += a * kmSun * pow(max(dot(-V, wbSunDir), 0.0), 3.0) * .5 * wbSunVis(vP, N);
        #elif KIND == 4
          vec3 c = mix(kmShade(a * .25, N, vP, l, vSky, vLamp, .6, .2, 1.0), a * (vId == 20 ? mix(.62, .98, kmLamp) : mix(2.2, 5.0, wbNight)), uOn); // 灯箱、店内灯不能糊成一片白
        #elif KIND == 5
          float F = .10 + .90 * pow(1.0 - max(dot(N, V), 0.0), 4.0); vec3 c = kmPane(N, V, l, a, vSky, vLamp, 0.0);
        #ifdef OUT
          gl_FragColor = vec4(mix(wbHaze(vId == 22 ? wbPaint(a, N, wbVis(vP, N), .5, 0.0, 0.0) : wbPaint(vec3(.10, .15, .21), N, 1.0, .5, 0.0, 0.0), vP, cameraPosition), kmAir(c, vP), kmIn), 1.0); return;
        #endif
          gl_FragColor = vec4(kmAir(c, vP), mix(vId == 21 ? .16 : PANE, .95, F)); return;
        #elif KIND == 6
          vec3 c = vec3(.012) * (kmAmb + kmSun * .5) + kmMirror(vec3(N.xy, abs(N.z))) * .015;
        #else
          vec3 c = mix(kmShade(vec3(.6, .58, .54), N, vP, l, vSky, vLamp, .3, .2, 1.0), a * 5.0, clamp(kmLamp * 1.3, 0.0, 1.0));
        #endif
        #if (KIND == 0 || KIND == 1) && !defined(OUT) && !defined(CAR)
          for (int i = 0; i < SHOPS; i++) { vec3 e = abs(l - kmShopC[i]) - kmShopH[i]; if (max(e.x, max(e.y, e.z)) < 0.0) c += a * (vLamp * 1.5 + .10) * (1.0 - kmLamp); } // 店里白天也亮着灯
        #endif
        c = kmAir(c, vP);
        #ifdef OUT
          if (kmIn < .999) c = mix(wbHaze(wbPaint(KIND == 2 || KIND == 5 ? vec3(.10, .15, .21) : a * 1.1, N, wbVis(vP, N), kmN(vP * 1.9), (1.0 - min(vSky, 1.0)) * .5, 0.0) + (KIND == 2 ? vec3(1.0, .72, .36) * smoothstep(.2, .7, wbNight) : vec3(0.0)), vP, cameraPosition), c, kmIn);
        #endif
        gl_FragColor = vec4(c, 1.0);
      }` });
  // 苹果显卡上材质里只要写了 discard，被挡住的像素就不会自动剔掉，墙后面、路底下全都白白上色。所以按构件分两种：整个在屏障里面的（绝大多数）用不带 discard 的，跨在屏障边上的才用带的
  const mats = new Map(), shared = (k, _, inner = false) => { const id = k + (inner ? '内' : ''); if (!mats.has(id)) mats.set(id, propMat(k, { inner })); return mats.get(id); };
  const within = (p, s) => { for (let i = 0; i < 27; i++) if (shell(p[0] + s[0] * (i % 3) / 2, p[1] + s[1] * ((i / 3 | 0) % 3) / 2, p[2] + s[2] * (i / 9 | 0) / 2) > -.004) return false; return true; };
  // 远处换成简化过的索引（scripts/lod.mjs 算好接在 .bin 末尾）：平的墙并起来，不到一个像素的窗框、栏杆条不画。七十米以内永远是原样
  const FAR = [70, 180, 420], swap = (o, d) => { const L = o.userData.lods; if (!L) return; const k = FAR.findIndex(x => d < x), q = L[k < 0 ? 3 : k]; if (o.geometry.index !== q) o.geometry.setIndex(q); };
  const unpack = (meta, buf, names, mat = shared) => { let at = 0; const take = (T, n) => { const a = new T(buf, at, n); at += Math.ceil(a.byteLength / 4) * 4; return a; }, out = {}; for (const name of names) { const group = new THREE.Group(); group.name = name; out[name] = group;
    for (const p of meta.parts[name]) { const pos = take(Uint16Array, p.nv * 4), nor = take(Int8Array, p.nv * 4), alb = take(Uint8Array, p.nv * 4), lamp = take(Uint8Array, p.nv * 4), idx = take(p.wide ? Uint32Array : Uint16Array, p.ni), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 4, true)); g.setAttribute('aNor', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('aAlb', new THREE.BufferAttribute(alb, 4, true)); g.setAttribute('aLamp', new THREE.BufferAttribute(lamp, 4, true)); g.setIndex(new THREE.BufferAttribute(idx, 1));
      g.boundingSphere = new THREE.Sphere(V(.5, .5, .5), .87); const m = new THREE.Mesh(g, mat(p.k, name, within(p.min, p.size))); if (p.lods) m.userData.lods = [g.index, ...p.lods.map(([from, n]) => new THREE.BufferAttribute(new (p.wide ? Uint32Array : Uint16Array)(buf, from, n), 1))]; m.position.set(...p.min); m.scale.set(...p.size); m.name = `${name}/${p.k}`; m.castShadow = ![5, 6].includes(p.k); m.layers.set(NO_MIRROR); if (p.k === 5) m.renderOrder = 20; if (p.k === 3) thin.push({ g, n: p.ni, at: V(p.min[0] + p.size[0] / 2, p.min[1] + p.size[1] / 2, 0), r: Math.hypot(p.size[0], p.size[1]) / 2 }); group.add(m); } } return out; };
  // 灌木、树、草：五十米外少画一部分叶子，树形由里面的芯撑着，看不出来
  const thin = [], stepThin = () => { const [u, v] = toLocal(camera.position.x, camera.position.y), zoom = camera.fov / 52; for (const q of thin) { const d = (Math.hypot(q.at.x - u, q.at.y - v) - q.r) * zoom, k = d < 45 ? 1 : d < 90 ? .62 : d < 180 ? .38 : .22, n = Math.floor(q.n * k / 36) * 36; if (q.g.drawRange.count !== n) q.g.setDrawRange(0, k === 1 ? Infinity : n); } };

  // 远处省着画：金属小件过了一百四十米、电线过了两百多米看不出来就不画；影子只有近处一片才落得到，远的不参与投影。镜头拉近按放大倍数放宽
  const pieces = []; let farAt = [1e9, 0, 0, 0]; const note = s => s.real.traverse(o => { if (!o.isMesh || !o.geometry.boundingSphere || o.name === '草叶' || /^(lens|gate|pedman|train)/.test(o.parent.name)) return; const b = o.geometry.boundingSphere, c = b.center.clone().multiply(o.scale).add(o.position); pieces.push({ o, u: c.x, v: c.y, r: b.radius * Math.hypot(o.scale.x, o.scale.y), small: /\/[146]$/.test(o.name), cast: o.castShadow }); });
  const stepFar = (u, v) => { const zoom = Math.max(52 / camera.fov, 1); if (veiled.length || Math.hypot(farAt[0] - u, farAt[1] - v) < 6 && Math.abs(farAt[2] - zoom) < .1 && farAt[3] === pieces.length) return; farAt = [u, v, zoom, pieces.length]; for (const p of pieces) { const d = Math.max(Math.hypot(p.u - u, p.v - v) - p.r, 0); swap(p.o, d / zoom); if (p.o.userData.grid) thinGround(p.o, d / zoom); if (p.small) p.o.visible = d < (/6$/.test(p.o.name) ? 260 : 140) * zoom; p.o.castShadow = p.cast && d < 95; } water.update(u, v, zoom); };
  const veiled = [], S = { lens: [], gates: [], train: null, trainOn: { value: 1 } }, ped = { t: -1, on: { value: 1 }, go: { value: 1 }, set() {} };
  const tex = (f, srgb) => get(f, base).then(r => r.blob()).then(b => createImageBitmap(b, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then(b => { const t = new THREE.Texture(b); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; }); // 在后台线程解码
  async function loadSite(s) {
    const m = s.meta, id = s.id, [pb, gb, a, b, as, al, bs, bl] = await Promise.all([fetchBin(`props_${id}.bin`, base), fetchBin(`green_${id}.bin`, base), tex(`ground_fine_${id}.jpg`, true), tex(`ground_wide_${id}.jpg`, true), tex(`ground_fine_sky_${id}.jpg`), tex(`ground_fine_lamp_${id}.jpg`), tex(`ground_wide_sky_${id}.jpg`), tex(`ground_wide_lamp_${id}.jpg`)]);
    if (id === 'a') await crossing(m, pb); else { const got = unpack(m, pb, ['props', 'plants', 'wires', ...(m.parts.shells ? ['shells'] : [])]); s.real.add(...Object.values(got)); s.shell = got.shells; }
    { const g = planted(gb, m.green); s.real.add(g); lots.push(g); s.real.add(s.lawn = lawn(m.height.grid, m.ground.wide, b)); } await ground(s, a, b, as, al, bs, bl); s.real.traverse(o => { if (o.isMesh) { o.matrixAutoUpdate = o.parent.name.startsWith('gate') || o.parent.name.startsWith('lens'); o.updateMatrix(); } });
    if (ctx.warm?.add) { ctx.warm.add(s.real); for (let i = 0; i < 900 && ctx.warm.left; i++) { ctx.warm.step(busy() ? 3 : 14); await rest(); } }
    if (busy()) { const [u, v] = toLocal(camera.position.x, camera.position.y); s.real.traverse(o => { if (o.isMesh && o.visible) { o.visible = false; o.updateWorldMatrix(true, false); const c = V(.5, .5, 0).applyMatrix4(o.matrix); veiled.push([Math.hypot(c.x - u, c.y - v), o]); } }); veiled.sort((a, b) => b[0] - a[0]); } // 正在玩：由近到远分几帧露面
    holes.value[SITES.indexOf(s)].set(...s.meta.ground.wide); note(s); s.state = 'ready';
  }
  // 道口：警报灯、遮断杆、行人灯、电车要单独拿出来动
  async function crossing(m, pb) {
    const tb = await fetchBin('train.bin', base), names = [...m.lens.map((_, i) => 'lens' + i), ...m.gates.map((_, i) => 'gate' + i), ...(m.parts.pedman ? ['pedman'] : [])], lensOn = m.lens.map(() => ({ value: 0 })), gateR = m.gates.map(() => ({ value: new THREE.Matrix3() }));
    const got = unpack(m, pb, ['props', 'plants', 'wires', ...names], (k, n, inner) => n.startsWith('lens') ? propMat(4, { uOn: lensOn[+n.slice(4)] }) : n === 'pedman' ? propMat(4, { uOn: ped.on }) : n.startsWith('gate') ? propMat(k, { uR: gateR[+n.slice(4)] }) : shared(k, n, inner));
    real.add(got.props, got.plants, got.wires);
    if (got.pedman) { const red = got.pedman, green = new THREE.Group(); real.add(red); for (const q of red.children) { const g = q.geometry.clone(), a = g.attributes.aAlb.array, o = new THREE.Mesh(g, propMat(4, { uOn: ped.go })); for (let k = 0; k < a.length; k += 4) { a[k] = 40; a[k + 1] = 255; a[k + 2] = 178; } o.position.copy(q.position); o.scale.copy(q.scale); green.add(o); } green.position.z = -.32; green.visible = false; real.add(green); ped.set = go => { red.visible = !go; green.visible = go; }; }
    m.lens.forEach((q, i) => { const g = got['lens' + i], h = new THREE.Group(); g.rotation.x = q.face < 0 ? Math.PI / 2 : -Math.PI / 2; h.position.set(...q.pos); h.add(g); real.add(h); for (const o of g.children) { const a = o.geometry.attributes.aAlb.array; for (let k = 0; k < a.length; k += 4) { a[k] = 255; a[k + 1] = 62; a[k + 2] = 48; } o.material.uniforms.uR = { value: turnM(YAW).multiply(new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().makeRotationX(g.rotation.x))) }; } S.lens.push({ on: lensOn[i], slot: q.slot }); });
    m.gates.forEach((q, i) => { const g = got['gate' + i]; g.position.set(...q.pos); g.rotation.order = 'ZYX'; real.add(g); const [x, y] = toWorld(q.pos[0] + q.sgn * 2.3, q.pos[1]), wall = colliders.addBox({ c: [x, y, O.z + .85], h: [2.3, .08, .35], yaw: YAW }); wall.enabled = false; S.gates.push({ g, sgn: q.sgn, r: gateR[i], wall }); });
    const tr = unpack(m, tb, ['train'], k => propMat(k, { car: true, uR: S.trainR = S.trainR || { value: turnM(YAW) }, uOn: S.trainOn })).train; S.train = new THREE.Group(); S.train.add(tr); S.train.visible = false; real.add(S.train);
  }
  // 地面：高度格子就是网格，贴图是从正上方烤下来的
  const strips = { a: [[-84, -83, -82.25, 93, 94], [-66, -19, -18.25, 16, 66]], b: [[-867.1, -866.1, -865.35, -716.1, -715.1], [-30.5, 13.5, 14.25, 45.5, 97.5]] }; // 25 厘米一格的范围；中间几段整片半米一格
  const chan = new MessageChannel(), queue = []; chan.port1.onmessage = () => queue.shift()?.(); const rest = () => new Promise(r => { queue.push(r); chan.port2.postMessage(0); }), /* 不用 setTimeout：页面在后台时它一秒才走一次 */ busy = () => document.getElementById('stage')?.classList.contains('playing'); // 正在玩的时候载入：干一点歇一下，不占住画面
  const groundMat = (F, W, a, b, as, al, bs, bl, inner = false) => new THREE.ShaderMaterial({ name: '镰仓/地面', defines: inner ? { INNER: 1 } : {}, uniforms: bind({ tF: { value: a }, tW: { value: b }, sF: { value: as }, sW: { value: bs }, lF: { value: al }, lW: { value: bl }, bF: { value: new THREE.Vector4(F[0], F[1], F[2] - F[0], F[3] - F[1]) }, bW: { value: new THREE.Vector4(W[0], W[1], W[2] - W[0], W[3] - W[1]) } }),
      vertexShader: 'varying vec3 vP, vN, vL; void main() { vL = position; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: litGLSL + detailGLSL + sandGLSL + `varying vec3 vP, vN, vL; uniform sampler2D tF, tW, sF, sW, lF, lW; uniform vec4 bF, bW; float band(float v, float c, float w) { return 1.0 - smoothstep(w, w + max(fwidth(v), .015), abs(v - c)); }
        void main() {
          #ifndef INNER
            if (kmShell(vL) > 0.0) discard;
          #endif
          vec2 a = (vL.xy - bF.xy) / bF.zw, b = (vL.xy - bW.xy) / bW.zw, q = min(a, 1.0 - a); float k = smoothstep(0.0, .02, min(q.x, q.y)), d = distance(cameraPosition, vP); vec3 N = normalize(vN);
          vec3 c = mix(texture2D(tW, b).rgb, max(texture2D(tF, a).rgb, texture2D(tF, a, 3.0).rgb * .80), k); float s = mix(texture2D(sW, b).r, texture2D(sF, a).r, k), sky = s * s * 1.6; vec3 lm = mix(texture2D(lW, b).rgb, texture2D(lF, a).rgb, k); lm = lm * lm * 4.0;
          vec4 w0 = kmWayAt(vL.x, 0), wr = kmWayAt(vL.x, 1); float u = vL.x, v = vL.y, green = smoothstep(.004, .03, c.g - max(c.r, c.b)); if (dot(c, vec3(1.0)) < .004) { c = v > w0.w - .6 ? vec3(.17, .145, .12) : v < wr.z - 8.0 ? vec3(.062, .085, .032) : vec3(.12, .115, .11); green = v < wr.z - 8.0 ? 1.0 : 0.0; sky = .8; }
          if (u > -722.0 && (u > 16.0 || u < -16.0) && abs(v - w0.x) < w0.y) { float wear = .55 + .45 * kmN(vL * 5.0), m = v - w0.x; c = mix(c, vec3(.62), max(band(m, u > 0.0 ? -2.15 : -w0.y + .22, .065), band(m, w0.y - .50, .065)) * wear); c = mix(c, vec3(.45, .15, .025), max(band(m, -.09, .045), band(m, .15, .045)) * wear); }
          float nr = 1.0 - smoothstep(3.0, 16.0, d), sand = smoothstep(w0.w - .1, w0.w + .7, v) * step(vL.z, w0.z - 2.2), h = 0.0, shine = 0.0, froth = 0.0, steep = 0.0; { vec3 gn = normalize(cross(dFdx(vL), dFdy(vL))); if (gn.z < 0.0) gn = -gn; steep = smoothstep(.62, .40, gn.z) * (1.0 - sand); if (steep > .01) N = normalize(mix(N, vec3(kmUX * gn.x + kmUY * gn.y, gn.z), steep)); } /* 看面片本身陡不陡：格子稀的地方顶点法线看不出来 */ if (steep > .01) { c = mix(c, vec3(.150, .145, .135) * (.70 + .55 * kmN(vec3(vL.xy * 1.3, vL.z * .35))), steep); green *= 1.0 - steep; sky = mix(sky, .62, steep); lm *= 1.0 - .7 * steep; } /* 从正上方烤的贴图在陡坎上会拉花，换成旧混凝土 */ if (sand > .5) h = kmSand(vL, d, c, shine, froth); else if (green > .5) h = kmDetail(16, vL, vec3(0.0, 0.0, 1.0), d, c); else if (nr > 0.0) { vec3 g = vL * 62.0; float n = kmN(g), m = kmN(g * 2.3 + 5.0); c *= mix(1.0, .84 + .32 * (n * .5 + m * .5), nr * mix(1.0, .6, sand)); h = (n * .0013 + m * .0005) * nr; } // 骨料、草皮
          float lu = 0.0; if (d < 34.0) N = kmBump(N, vL, h, d);
          float hold = mix(1.0, .25, max(sand, green)); wbPrintOn(vP, sand * .8, c, N, lu); kmBare = sand > .5 ? smoothstep(11.0, 7.0, kmShoreX(vL.xy)) : 0.0; // 沙滩踩得出脚印；浪冲得到的地方不积雪
          vec3 o = kmShade(c, N, vP, vL, sky, lm, max(.10, shine * .45) * (1.0 - green * .8), hold, 1.0); if (shine > .02) { vec3 V = normalize(cameraPosition - vP); float nv = max(dot(N, V), 0.0); vec3 sk = kmMirror(reflect(-V, normalize(mix(N, vec3(0.0, 0.0, 1.0), .45)))); sk = mix(sk, vec3(dot(sk, vec3(.3, .59, .11))), .22); o = mix(o, sk, shine * (.04 + .74 * pow(1.0 - nv, 3.6))); } if (froth > .01) o = mix(o, vec3(.74, .76, .78) * (kmAmb * .85 + kmSun * max(wbSunDir.z, 0.0) * wbSunVis(vP, N) * .55), froth * .8); gl_FragColor = vec4(kmAir(wbStainOn(vP, o), vP), 1.0);
        }` });
  // 标题页上先把着色器编好，走近了再载入时就不会顿
  { const g = new THREE.BoxGeometry(); for (const [n, k] of [['aNor', 3], ['aAlb', 4], ['aLamp', 4]]) g.setAttribute(n, new THREE.BufferAttribute(new Int8Array(24 * k), k, true)); const m = new THREE.Mesh(g); for (let k = 0; k < 8; k++) for (const inner of [false, true]) ctx.warm?.alt(m, shared(k, '', inner)); for (const q of Object.values(leafMats())) ctx.warm?.alt(m, q.mat); for (const inner of [false, true]) ctx.warm?.alt(m, groundMat([0, 0, 1, 1], [0, 0, 1, 1], null, null, null, null, null, null, inner)); }
  // 远处的地面隔几格取一格，但只并本来就平的格子：海堤、路沿、坡脚这些有落差的地方保持原来的密度，不然会抹成斜坡。
  // 密的和稀的挨着时，稀的那格把公共边上的点也收进来拆成扇形，不裂缝；每块最外一圈当作挨着密的
  const thinner = (P, n, m, k, cell) => { const cut = l => { const r = []; for (let i = 0; i < l - 1; i += k) r.push(i); r.push(l - 1); return r; }, A = cut(n), B = cut(m), W = A.length - 1, H = B.length - 1, z = (i, j) => P[(j * n + i) * 3 + 2], keep = new Uint8Array(W * H), tol = .035 * k * cell, I = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const a = A[x], b = A[x + 1], c = B[y], d = B[y + 1], z0 = z(a, c), z1 = z(b, c), z2 = z(a, d), z3 = z(b, d); for (let j = c; j <= d && !keep[y * W + x]; j++) for (let i = a; i <= b; i++) { const p = (i - a) / (b - a), q = (j - c) / (d - c); if (Math.abs(z(i, j) - (z0 * (1 - p) + z1 * p) * (1 - q) - (z2 * (1 - p) + z3 * p) * q) > tol) { keep[y * W + x] = 1; break; } } }
    const busyAt = (x, y) => x < 0 || y < 0 || x >= W || y >= H || keep[y * W + x], corner = (x, y) => { const s = busyAt(x, y - 1), e = busyAt(x + 1, y), t = busyAt(x, y + 1), w = busyAt(x - 1, y); return !w && !s ? 0 : !s && !e ? 1 : !e && !t ? 2 : !t && !w ? 3 : -1; };
    for (let more = true; more;) { more = false; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!keep[y * W + x] && corner(x, y) < 0) { keep[y * W + x] = 1; more = true; } } // 四角都不能当扇心的也留着
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const a = A[x], b = A[x + 1], c = B[y], d = B[y + 1]; if (keep[y * W + x]) { for (let j = c + 1; j <= d; j++) for (let i = a + 1; i <= b; i++) { const q = j * n + i; I.push(q - n - 1, q - n, q, q - n - 1, q, q - 1); } continue; }
      const R = [], at = [], put = (i, j) => R.push(j * n + i); at.push(0); put(a, c); if (busyAt(x, y - 1)) for (let i = a + 1; i < b; i++) put(i, c); at.push(R.length); put(b, c); if (busyAt(x + 1, y)) for (let j = c + 1; j < d; j++) put(b, j); at.push(R.length); put(b, d); if (busyAt(x, y + 1)) for (let i = b - 1; i > a; i--) put(i, d); at.push(R.length); put(a, d); if (busyAt(x - 1, y)) for (let j = d - 1; j > c; j--) put(a, j);
      const o = at[corner(x, y)]; for (let i = 1; i < R.length - 1; i++) I.push(R[o], R[(o + i) % R.length], R[(o + i + 1) % R.length]); }
    return new THREE.BufferAttribute(new Uint16Array(I), 1); };
  const thinGround = (o, d) => { const G = o.userData.grid, { n, m, cell, full } = G, want = d < 80 ? 0 : d < 170 ? 1 : d < 340 ? 2 : 4, k = Math.min(Math.round(want / cell), Math.floor((Math.min(n, m) - 1) / 2)), q = k > 1 ? G[k] ||= thinner(o.geometry.attributes.position.array, n, m, k, cell) : full; if (o.geometry.index !== q) o.geometry.setIndex(q); };
  async function ground(s, a, b, as, al, bs, bl) {
    const pair = [false, true].map(q => groundMat(s.meta.ground.fine, s.meta.ground.wide, a, b, as, al, bs, bl, q)), line = (a, b, s) => Array.from({ length: Math.round((b - a) / s) + 1 }, (_, i) => a + i * s), W = s.meta.ground.wide, F = s.meta.ground.fine, [X, Y] = strips[s.id] || [], axis = ([a, b, c, d, e]) => [...line(a, b, 1), ...line(c - .5, d, .25), ...line(d + 1, e, 1)], U = X ? axis(X) : line(W[0], W[2], .5), last = X ? Y[4] : W[3], VV = [...(X ? axis(Y) : [...line(W[1], F[1] - 1, 1), ...line(F[1] - .5, F[3] + 2, .5), ...line(F[3] + 3, W[3], 1)]), last + 14, last + 34, last + 59];
    const TILE = 40; let t0 = performance.now(); for (let j0 = 0; j0 < VV.length - 1; j0 += TILE) for (let i0 = 0; i0 < U.length - 1; i0 += TILE) { // 分块，看不见的不画
      if (busy() && performance.now() - t0 > 5) { await rest(); t0 = performance.now(); }
      const us = U.slice(i0, i0 + TILE + 1), vs = VV.slice(j0, j0 + TILE + 1), n = us.length, P = new Float32Array(n * vs.length * 3), Nn = new Float32Array(P.length), I = []; let hit = false, whole = true;
      vs.forEach((v, j) => us.forEach((u, i) => { const z = drawn(u, v), o = (j * n + i) * 3; P.set([u, v, z], o); const e = .25, nx = drawn(u - e, v) - drawn(u + e, v), ny = drawn(u, v - e) - drawn(u, v + e), L = Math.hypot(nx, ny, 2 * e); Nn.set([nx / L, ny / L, 2 * e / L], o); { const q = shell(u, v, z); if (q < .06) hit = true; if (q > -.004) whole = false; } if (i && j) { const q = j * n + i; I.push(q - n - 1, q - n, q, q - n - 1, q, q - 1); } }));
      if (!hit) continue; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Nn, 3)); g.setIndex(I); g.computeBoundingSphere(); const m = new THREE.Mesh(g, pair[+whole]); m.name = '地面'; m.userData.grid = { n, m: vs.length, cell: Math.min(us[1] - us[0], vs[1] - vs[0]), full: g.index }; m.castShadow = false; m.renderOrder = 2; m.layers.set(NO_MIRROR); s.real.add(m); }
  }
  const off = (s, x, y) => { const [u, v] = toLocal(x, y), q = s.meta.ground.wide; return Math.hypot(Math.max(q[0] - u, u - q[2], 0), Math.max(q[1] - v, v - q[3], 0)); }; // 离这段街区还有多远
  const open = s => s.wait ||= (s.state = 'loading', loadSite(s).catch(e => { console.warn('镰仓没有载入：', s.id, e); s.state = 'failed'; ctx.say?.('镰仓的景物没有载入，刷新页面可以再试一次。', 6); }));
  const ready = (x, y) => Promise.all(SITES.filter(s => off(s, x, y) < 70).map(open));

  // —— 道口的一班车 ——
  const T = { wait: 14, x: -999, dir: 1, v: 0, ring: 0, shut: 0, beat: 0, hold: 0 }; let clock = 0;
  const out = () => ctx.parts.audio?.mix, spatial = (u, v, far) => { const m = out(); if (!m) return null; const [x, y] = toWorld(u, v), d = Math.hypot(x - hero.pos.x, y - hero.pos.y); if (d > far) return null; const p = m.ac.createStereoPanner(), g = m.ac.createGain(), r = camera.matrixWorld.elements; p.pan.value = clamp(((x - hero.pos.x) * r[0] + (y - hero.pos.y) * r[1]) / Math.max(d, 4), -.85, .85); g.gain.value = (1 - d / far) ** 2; g.connect(p).connect(m.out); return { ac: m.ac, g, t: m.ac.currentTime }; };
  const ding = k => { const n = spatial(-4.9, -1.9, 120); if (!n) return; for (const [f, a] of k ? [[712, .10], [748, .08], [1431, .02]] : [[698, .10], [735, .08], [1403, .02]]) { const o = n.ac.createOscillator(), e = n.ac.createGain(); o.frequency.value = f; e.gain.setValueAtTime(0, n.t); e.gain.linearRampToValueAtTime(a, n.t + .003); e.gain.exponentialRampToValueAtTime(.0004, n.t + .55); o.connect(e).connect(n.g); o.start(n.t); o.stop(n.t + .6); } };
  const hum = (() => { let n = null; return (level, u) => { const m = out(); if (!m || level < .002) { if (n) { n.g.gain.setTargetAtTime(0, n.ac.currentTime, .2); if (level <= 0 && n.idle++ > 90) { n.s.stop(); n = null; } } return; } if (!n) { const ac = m.ac, L = ac.sampleRate * 2, b = ac.createBuffer(1, L, ac.sampleRate), d = b.getChannelData(0); let a = 0, c = 0; for (let i = 0; i < L; i++) { a += (Math.random() * 2 - 1 - a) * .035; c = Math.random() * 2 - 1; d[i] = a * 5.5 + c * .035 + .05 * Math.sin(i / ac.sampleRate * 168 * 6.283) + (i % (L / 4 | 0) < 900 || Math.abs(i % (L / 4 | 0) - 9000) < 700 ? a * 7 : 0); } const s = ac.createBufferSource(), g = ac.createGain(), p = ac.createStereoPanner(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g).connect(p).connect(m.out); s.start(); n = { ac, s, g, p, idle: 0 }; } n.idle = 0; n.g.gain.setTargetAtTime(level, n.ac.currentTime, .12); const [x, y] = toWorld(u, way(u).rail), r = camera.matrixWorld.elements, dd = Math.max(Math.hypot(x - hero.pos.x, y - hero.pos.y), 4); n.p.pan.setTargetAtTime(clamp(((x - hero.pos.x) * r[0] + (y - hero.pos.y) * r[1]) / dd, -.8, .8), n.ac.currentTime, .1); }; })();
  const beep = (f, a = .10, d = .12) => { const n = spatial(...toLocal(hero.pos.x, hero.pos.y), 20); if (!n) return; const o = n.ac.createOscillator(), e = n.ac.createGain(); o.frequency.value = f; e.gain.setValueAtTime(a, n.t); e.gain.exponentialRampToValueAtTime(.0005, n.t + d); o.connect(e).connect(n.g); o.start(); o.stop(n.t + d + .02); };
  const chime = s => { const n = spatial(...toLocal(hero.pos.x, hero.pos.y), 30); if (!n) return; [523, 784, 1175, 1568].forEach((f, i) => { const o = n.ac.createOscillator(), e = n.ac.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(f * 1.02, n.t); o.frequency.exponentialRampToValueAtTime(f, n.t + .3); e.gain.setValueAtTime(0, n.t); e.gain.linearRampToValueAtTime(.045 * s / (1 + i * .5), n.t + .03 + i * .04); e.gain.exponentialRampToValueAtTime(.0004, n.t + 2.2); o.connect(e).connect(n.g); o.start(); o.stop(n.t + 2.3); }); };
  const stepTrain = dt => {
    if (T.x === -999) { T.wait -= dt; if (T.wait < 0) { T.dir *= -1; T.x = LINE[T.dir > 0 ? 0 : 1]; T.v = SPEED; } } else {
      const toGo = -T.x * T.dir - HALF; if (T.hold > 0) { T.hold -= dt; T.v = Math.max(0, T.v - (toGo > 0 ? 2.6 : 0) * dt); } else { const top = Math.abs(T.x) < 130 ? SPEED : 13; T.v += clamp(top - T.v, -1.3 * dt, 1.1 * dt); } T.x += T.v * T.dir * dt; if (T.dir > 0 ? T.x > LINE[1] : T.x < LINE[0]) { T.x = -999; T.wait = GAP[0] + Math.random() * (GAP[1] - GAP[0]); } }
    const near = T.x !== -999 && T.x * T.dir < HALF + 6 && -T.x * T.dir < 92 + HALF, was = T.ring; T.ring = near ? T.ring + dt : 0; if (T.ring && !was) T.beat = 0; const want = T.ring > 2.6 ? 1 : 0; T.shut = want ? Math.min(1, T.shut + dt / 3.2) : Math.max(0, T.shut - dt / 2.8);
    if (T.ring) { T.beat -= dt; if (T.beat <= 0) { T.beat += .46; ding(T.k = !T.k); } } const on = T.ring ? Math.floor(clock / .55) % 2 : -1; for (const l of S.lens) l.on.value = l.slot === on ? 1 : 0;
    const glow = on < 0 ? 0 : .30 + 1.2 * km.kmLamp.value; km.kmRed.value[0].set(-5.14, -2.3, on === 0 ? 2.7 : 2.28, glow); km.kmRed.value[1].set(5.16, -2.3, on === 0 ? 2.7 : 2.28, glow);
    const k = T.shut * T.shut * (3 - 2 * T.shut); for (const q of S.gates) { const a = -(1 - k) * 82 * Math.PI / 180; q.g.rotation.set(0, a, q.sgn > 0 ? 0 : Math.PI); q.g.updateMatrix(); q.r.value.setFromMatrix4(q.m4 = (q.m4 || new THREE.Matrix4()).makeRotationZ(YAW + q.g.rotation.z).multiply(tmp4.makeRotationY(a))); q.wall.enabled = k > .75; }
    if (S.train) { S.train.visible = T.x !== -999; if (S.train.visible) { const a = way(T.x - 8.4), b = way(T.x + 8.4); /* 两个转向架压在轨道上，车身是它们的连线 */ S.train.position.set(T.x, (a.rail + b.rail) / 2, (a.railz + b.railz) / 2); S.train.rotation.z = (T.dir > 0 ? 0 : Math.PI) + Math.atan2(b.rail - a.rail, 16.8); S.trainR.value.copy(turnM(YAW + S.train.rotation.z)); } }
    km.kmTrain.value.set(T.x === -999 ? -9999 : T.x, T.x === -999 ? 0 : km.kmLamp.value, T.dir, 0); const [u, v0] = toLocal(hero.pos.x, hero.pos.y), track = way(u).rail, v = v0 - track, d = T.x === -999 ? 999 : Math.hypot(Math.max(Math.abs(u - T.x) - HALF, 0), v); hum(clamp(1 - d / 85, 0, 1) ** 2 * .55 * (.25 + .75 * T.v / SPEED), T.x);
    // 人站在车边上：往外让开，不会被穿过去
    if (T.x !== -999 && Math.abs(u - T.x) < HALF + .4 && Math.abs(v) < 1.55 && hero.pos.z < O.z + 3.6 && hero.state !== 'fly') { const s = v < 0 ? -1.6 : 1.6, [x, y] = toWorld(u, track + s); hero.pos.x = x; hero.pos.y = y; body.settle(); }
  };
  const tmp4 = new THREE.Matrix4();

  // —— 能碰的东西 ——
  const at = (u, v, w) => { const [x, y] = toWorld(u, v); return V(x, y, O.z + w); }, item = (u, v, w, label, act, more = {}) => ctx.interact.add({ pos: at(u, v, w), label, radius: 1.7, when: () => SITES[0].state === 'ready', action: act, ...more });
  item(11.9, 10.7, 1.1, () => ped.t < 0 ? '按过街按钮' : ped.t > 3 ? '绿灯了，可以走' : '请稍候', () => { if (ped.t < 0) { ped.t = 0; beep(1320); ctx.say('按钮亮了，等绿灯。', 2.5); } });
  for (const u of [-5.45, 5.75]) item(u, -2.5, 1.35, '按下紧急按钮', () => { if (T.x !== -999 && -T.x * T.dir > HALF - 4) { T.hold = 9; beep(880, .14, .5); ctx.say('按下了非常按钮，电车在道口前停住了。过一会儿它会再开。', 4.5); } else { beep(660); ctx.say('现在没有电车过来，按钮只响了一声。', 3); } });
  for (const [u, v] of [[10.6, -3.2], [12.7, -3.3]]) item(u, v, .9, '拨一下车铃', () => { beep(2350, .12, .7); setTimeout(() => beep(2350, .10, .7), 190); });
  item(11.3, 13.9, 1.1, '靠着栏杆看海', () => { const [x, y] = toWorld(11.3, 14.0); ctx.sit({ pos: V(x, y, O.z + .12), yaw: yawOf(Math.PI / 2) }); });
  const nearest = V(); ctx.interact.add({ pos: () => { const [u, v] = toLocal(hero.pos.x, hero.pos.y); if (Math.abs(shell(u, v, hero.pos.z + 1.1 - O.z)) > .05) return null; const q = onShell(u, v, hero.pos.z + 1.1 - O.z), [x, y] = toWorld(q[0], q[1]); return nearest.set(x, y, O.z + q[2]); }, label: '碰一碰这层屏障', radius: 2.4, action: () => { const p = nearest.clone(), [u, v] = toLocal(p.x, p.y); touch([u, v, p.z - O.z], 1.0); chime(.7); const n = V(hero.pos.x - p.x, hero.pos.y - p.y, 0).normalize(); body.act('push', 1.3, p, () => ({ p, n })); } });

  // —— 潮门：立在路上的两扇小屏障，把御殿场东边的路和 134 号连起来，走路、开车都能过去 ——
  const doors = []; const door = (x, y, z, yaw, name, to, say) => { const g = new THREE.CircleGeometry(1, 64); g.rotateX(Math.PI / 2); g.rotateZ(Math.PI / 2); g.scale(1, 4.2, 4.6); g.computeVertexNormals(); const mat = veilMat.clone(); mat.uniforms = bind({ kmRip: { value: rip.value.map(() => new THREE.Vector4(0, 0, 0, 99)) }, kmRipS: { value: new Float32Array(RIP) }, uDoor: { value: 1 } }); const m = new THREE.Mesh(g, mat); m.position.set(x, y, z + 3.4); m.rotation.z = yaw; m.renderOrder = 61; m.layers.set(NO_MIRROR); m.name = name; root.add(m); doors.push({ m, x, y, z, yaw, to, say, side: 0, c: Math.cos(yaw), s: Math.sin(yaw), n: 0 }); };
  { const f = terrain.fuji, best = (() => { // 御殿场大街上，出生点往镰仓方向走几十米：沿路每 5 米取一个点，挑离那儿最近的
      const c = f.towns['御殿场'], L = Math.hypot(O.x - c[0], O.y - c[1]), dx = (O.x - c[0]) / L, dy = (O.y - c[1]) / L, tx = c[0] + dx * 742, ty = c[1] + dy * 742 - 190; let b = null;
      for (const r of f.roads) if (r.town === '御殿场' && r.w >= 7) for (let i = 1; i < r.p.length; i++) { const [x0, y0] = r.p[i - 1], [x1, y1] = r.p[i], n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / 5)); for (let k = 0; k <= n; k++) { const x = x0 + (x1 - x0) * k / n, y = y0 + (y1 - y0) * k / n, d = Math.hypot(x - tx, y - ty); if (!b || d < b.d) { let yaw = Math.atan2(y1 - y0, x1 - x0); if (Math.cos(yaw) * dx + Math.sin(yaw) * dy < 0) yaw += Math.PI; b = { d, x, y, yaw }; } } }
      return b; })();
    if (best) { const [wx, wy] = toWorld(150, 11.4), g = best, back = 5; // 朝镰仓走进去，从 134 号西头朝东走出来；反过来也一样
      door(g.x, g.y, f.height(g.x, g.y), g.yaw, '潮门/御殿场', () => ({ x: toWorld(150 - 6, 11.4)[0], y: toWorld(150 - 6, 11.4)[1], yaw: yawOf(Math.PI) }), '海风吹过来了。前面就是镰仓。'); door(wx, wy, O.z + .1, yawOf(0), '潮门/镰仓', () => ({ x: g.x - Math.cos(g.yaw) * back, y: g.y - Math.sin(g.yaw) * back, yaw: g.yaw + Math.PI }), '回到富士山东麓的御殿场。'); } }
  const stepDoors = dt => { for (const d of doors) { d.m.visible = Math.hypot(camera.position.x - d.x, camera.position.y - d.y) < 900; const x = hero.pos.x - d.x, y = hero.pos.y - d.y, a = x * d.c + y * d.s, b = -x * d.s + y * d.c, in1 = Math.abs(b) < 4 && Math.abs(hero.pos.z - d.z) < 6, s = Math.sign(a) || 1; for (const r of d.m.material.uniforms.kmRip.value) r.w += dt;
      if (in1 && Math.abs(a) < 1.1 && hero.speed > .2 && (d.n -= dt) < 0) { d.n = .5; ring(d, b, .6); } if (in1 && d.side && s !== d.side && Math.abs(a) < 3 && !d.busy) { d.busy = true; ring(d, b, 1.8); chime(1); const to = d.to(); ready(to.x, to.y).then(() => ctx.veil(() => { ctx.putHero(to); km.kmIn.value = 0; d.busy = false; d.side = 0; for (const q of doors) q.side = 0; setTimeout(() => ctx.say(d.say, 4), 900); })); } d.side = Math.abs(a) < 30 ? s : 0; } };
  const ring = (d, b, s) => { const u = d.m.material.uniforms, i = d.i = ((d.i ?? -1) + 1) % RIP; u.kmRip.value[i].set(0, b, hero.pos.z + 1 - d.z - 3.4, 0); u.kmRipS.value[i] = s; };

  // —— 人在镰仓时，二十公里外的老村子、樱花、牲口都不画（看过去不到一个像素） ——
  const AWAY = ['樱花', '静物合批', 'M2 河弯植被与河岸', '动物', '马', '村落', '新仓山不动件', '沉船', '村落小件', '浪区', '云影'], shut = []; let away = false;
  // 外圈房子：110 米内换细模型，退到 124 米外才换回去，站在界线上不会来回跳；镜头拉近时按放大倍数放宽
  const stepTown = (u, v) => { if (!town) return; const zoom = Math.max(52 / camera.fov, 1), z = camera.position.z - O.z; let dirty = false;
    for (const h of town.list) { const d = Math.max(Math.hypot(h.S.center.x - u, h.S.center.y - v, h.S.center.z - z) - h.S.radius, 0) / zoom, near = d < (h.near ? 124 : 110); if (near === h.near) continue; h.near = near; dirty = true; for (const p of h.meshes) p.visible = near; }
    if (dirty) town.fill(); for (const { S, ps } of town.wide) { const d = Math.max(Math.hypot(S.center.x - u, S.center.y - v) - S.radius, FAR[0]) / zoom; for (const p of ps) swap(p, d); } };
  const stepAway = on => { if (on && !away) { shut.length = 0; for (const o of scene.children) if (AWAY.includes(o.name)) shut.push([o, o.visible]); } if (on) for (const [o] of shut) o.visible = false; else if (away) for (const [o, v] of shut) o.visible = v; away = on; };

  // —— 134 号上的车（cars.js）、能走进去的三栋（rooms.js）：各自载入，哪个没来都不影响别的 ——
  const K = { base, get, fetchBin, unpack, swap, propMat, bind, litGLSL, detailGLSL, paneGLSL, km, toWorld, toLocal, yawOf, O, YAW, NO_MIRROR, way, parent: placed(new THREE.Group()) }, extra = []; K.parent.name = '镰仓/会动的'; root.add(K.parent);
  for (const [name, load] of [['车', () => import('./cars.js').then(m => m.createCars(ctx, K))], ['室内', () => import('./rooms.js').then(m => m.createRooms(ctx, K))]]) load().then(async p => { p = await p; extra.push(p); api[name === '车' ? 'cars' : 'rooms'] = p; await p.ready; p.on = true; }).catch(e => console.warn('镰仓的' + name + '没有载入：', e));

  // —— 每帧 ——
  let was = null, rub = 0, inside = false, paint = null, dome = null; const haze = { base: 0, set: -1 }; const surface = ctx.tracks?.surface; if (surface) ctx.tracks.surface = (x, y, z, d) => { if (shell(...toLocal(x, y), z - O.z) < .2) { const [u, v] = toLocal(x, y); return z < O.z - 5 ? 'sand' : v < way(u).rail - 34 ? 'grass' : 'asphalt'; } return surface(x, y, z, d); };
  const api = {
    root, SITES, S, T, ped, touch, ready, doors, get state() { return SITES.map(s => s.state).join(); }, get inside() { return inside; }, get town() { return town; },
    spots: [{ id: 'kamakura', name: '镰仓', note: '高校前道口', x: toWorld(4.6, -13.6)[0], y: toWorld(4.6, -13.6)[1], yaw: yawOf(Math.PI * .56), intro: { eye: [...toWorld(-.4, -28), O.z + 6.7], look: [...toWorld(.1, 0), O.z + 4.15], fov: 30 } }, { id: 'shichiri', name: '七里滨', note: '行合桥的店', x: toWorld(-801, 32.7)[0], y: toWorld(-801, 32.7)[1], yaw: yawOf(-Math.PI * .72), intro: { eye: [...toWorld(-781, 40.5), O.z + .25], look: [...toWorld(-819, 23.5), O.z - .55], fov: 46 } }],
    update(dt) {
      stepAway(Math.hypot(camera.position.x - O.x, camera.position.y - O.y) < 5200); clock += dt; const c = camera.position, far = Math.hypot(c.x - O.x, c.y - O.y); root.visible = far < 24000; outside.visible = far < 7000; veil.visible = far < 6000; if (!SITES.some(s => s.state === 'loading')) { const l = SITES.filter(s => s.state === 'idle').map(s => [off(s, c.x, c.y), s]).sort((a, b) => a[0] - b[0])[0]; if (l && l[0] < 900) open(l[1]); } /* 一段一段来，近的先载入 */ for (const s of SITES) { const d = off(s, c.x, c.y); s.real.visible = s.state === 'ready' && d < 1500; if (s.lawn) { s.lawn.visible = d < 25; if (s.lawn.visible) s.lawn.userData.step(...toLocal(c.x, c.y)); } }
      const [cu, cv] = toLocal(c.x, c.y), into = shell(cu, cv, c.z - O.z) < 0 ? 1 : 0; km.kmIn.value = Math.abs(km.kmIn.value - into) < .004 ? into : damp(km.kmIn.value, into, 4.2, dt || 1); if (!dt) km.kmIn.value = into; sky.visible = km.kmIn.value > .003; stepDoors(dt); 
      { const h = light.wbHazeK; if (h.value !== haze.set) haze.base = h.value; h.value = haze.set = haze.base * (1 - km.kmIn.value * (1 - km.kmGrey.value) * (.58 + .20 * light.wbYear.value.w)); } /* 海边空气透亮，富士山看得清，冬天最清楚 */ if (ctx.flora) ctx.flora.visible = far > NEAR; paint ||= ['WAT_Sea', '萤火虫', '斜光束', '风线与水花', '云', '日月', '星星', '雁群和海鸟', '蒲公英', '风带', '城镇远景', '西岸远树', '远处树影'].map(n => scene.getObjectByName(n)).filter(Boolean).map(o => [o, o.name === '风线与水花' ? o.children.filter(q => q.material?.name === '风线') : o.isGroup ? o.children : [o]]).flatMap(q => q[1]); const hide = km.kmIn.value > .5; const whole = km.kmIn.value >= 1; ctx.water.idle = whole; /* 镰仓的海、湿路用自己的倒影，老水面的那张不用拍 */ dome ||= scene.getObjectByName('天空底'); if (dome && dome.userData.under !== whole) { dome.userData.under = whole; dome.userData.mask ??= dome.layers.mask; if (whole) dome.layers.set(7); else dome.layers.mask = dome.userData.mask; } /* 手绘的天已经整个被盖住，不用再上色 */ if (paint.hide !== hide) { paint.hide = hide; for (const o of paint) { o.userData.mask ??= o.layers.mask; if (hide) o.layers.set(7); else o.layers.mask = o.userData.mask; } } // 手绘的草花、风线、云和日月不进屏障里来（要排在下面那句提前返回之前，不然从镰仓直接传走就回不来了）
      if (far > 7000) { hum(0, 0); inside = false; was = null; return; }
      stepLook(); for (const r of rip.value) r.w += dt; water.surf.visible = far < 2200;
      // 人穿过、贴着屏障走：起波纹
      const [u, v] = toLocal(hero.pos.x, hero.pos.y), w = hero.pos.z + 1.0 - O.z, k = shell(u, v, w); inside = k < 0; if (was !== null && Math.sign(k) !== Math.sign(was) && Math.abs(k - was) < .2) { const q = onShell(u, v, w); touch(q, 2.0); touch([q[0], q[1], Math.max(q[2] - .8, -9)], 1.2); chime(1); ctx.say(k < 0 ? '穿过屏障，镰仓的海风扑过来。' : '穿过屏障，回到画里的世界。', 3); fx.emit('sound', { id: 'gust', pos: hero.pos, gain: .7 }); } was = k;
      if (Math.abs(k) < .012 && hero.speed > .2 && (rub -= dt) < 0) { rub = .45; touch(onShell(u, v, w), .55); }
      for (let i = 0; i < 24 && veiled.length; i++) veiled.pop()[1].visible = true; stepThin(); stepFar(cu, cv); stepGreen(camera, [...lots, woods], toLocal, O.z); stepTown(cu, cv); for (const p of extra) p.update(dt); if (api.rooms?.on) for (const s of SITES) { if (s.shell) s.shell.visible = false; if (s.shut.length) { colliders.remove(s.shut, []); s.shut = []; } } if (SITES[0].state !== 'ready') return; stepTrain(dt); if (ped.t >= 0) { ped.t += dt; if (ped.t > 3 && ped.t - dt <= 3) beep(1050, .10, .4); if (ped.t > 3 && ped.t < 3 + GREEN && Math.floor(ped.t * 1.6) !== Math.floor((ped.t - dt) * 1.6)) beep(Math.floor(ped.t * 1.6) % 2 ? 1900 : 1500, .035, .09); if (ped.t > 3 + GREEN) ped.t = -1; ped.set(ped.t > 3 && (ped.t < GREEN || Math.floor(ped.t * 3) % 2 === 0)); }
    },
  };
  return api;
}
const windNote = 'uniform float wbTime; uniform vec4 wbRain;';
// 天空只要 light.js 里的几样东西，不用整段
function lightless(s) { return 'uniform float wbTime, wbNight; uniform vec3 wbSunDir;\n' + s; }
