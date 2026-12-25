import * as THREE from 'three';
import { light, bindLight, lightGLSL, season } from './light.js';
import { loadPack, build } from './pack.js';
import { VINYL } from './paint.js';

// 雨和大风里看得见、碰得着的东西：雨丝、溅起的水花、屋檐滴水、闪电，风里的落叶，主角的伞，路人被吹跑的帽子。
// 什么时候下、下多大由 weather.js 管；地面的湿和积水是 light.js 画的；行人的伞和雨衣在 people.js。模型来自 scripts/m14_rain.py。
const { sin, cos, min, max, floor, hypot, sqrt, random, atan2, PI } = Math, TAU = PI * 2, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep;
const SPLASH = 460, DRIPS = 64, QUAD = [-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], ROOM = `
  uniform vec4 uRoomAt, uRoomBox; uniform float uRoomTop; float inRoom(vec3 c) { vec2 h = c.xy - uRoomAt.xy, l = vec2(h.x * uRoomAt.z + h.y * uRoomAt.w, -h.x * uRoomAt.w + h.y * uRoomAt.z); return c.z < uRoomTop && l.x > uRoomBox.x && l.y > uRoomBox.y && l.x < uRoomBox.z && l.y < uRoomBox.w ? 1.0 : 0.0; }`;

// 把一根骨头转到让它的下一节朝 dir。撑伞的手臂用，story.js 从高处撑伞落下时也用它
const q1 = new THREE.Quaternion(), d1 = V(), rest = V();
export const aimBone = (b, child, dir) => { if (!b || !child) return; b.parent.getWorldQuaternion(q1).invert(); d1.copy(dir).applyQuaternion(q1); b.quaternion.setFromUnitVectors(rest.copy(child.position).normalize(), d1); b.updateMatrixWorld(true); };

export async function createStorm(ctx) {
  const { scene, camera, hero, terrain, colliders, wind, weather, fx, interact, parts, body } = ctx, rain = light.wbRain.value, group = new THREE.Group(); group.name = '风雨'; scene.add(group);
  const room = { uRoomAt: weather.room.at, uRoomBox: weather.room.box, uRoomTop: weather.room.top }, layer = (m, order) => { m.name = m.material.name; m.frustumCulled = false; m.castShadow = false; m.renderOrder = order; m.layers.set(ctx.NO_MIRROR); m.visible = false; group.add(m); return m; };
  const inst = (n, attrs, geo = QUAD) => { const g = new THREE.InstancedBufferGeometry(), out = { g }; g.setAttribute('position', new THREE.Float32BufferAttribute(geo, 3)); g.setIndex(geo.length === 12 ? [0, 1, 2, 0, 2, 3] : [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]); for (const k of attrs) { out[k] = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); g.setAttribute(k, out[k]); } g.instanceCount = n; return out; };
  const drift = { value: V() }, blown = { value: V() };

  // —— 雨丝：近处一根根看得清，远处连成帘。位置固定在世界里，镜头走到哪就折回到镜头周围；跑得快、飞得快时跟着斜过来 ——
  const streaks = (n, box, len, wide, tone) => {
    const { g, iA } = inst(n, ['iA']); for (let i = 0; i < n * 4; i++) iA.array[i] = random();
    return layer(new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '雨丝', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ ...room, uDrift: drift, uMove: { value: weather.move }, uBox: { value: V(...box) }, uK: { value: new THREE.Vector3(len, wide, tone) } }),
      vertexShader: `${lightGLSL} ${ROOM} attribute vec4 iA; uniform vec3 uDrift, uMove, uBox, uK; varying vec2 vQ; varying float vA; varying vec3 vC;
        void main() {
          float k = iA.w, speed = 8.2 + 2.6 * fract(k * 7.7); vec3 q = iA.xyz * uBox + uDrift; q.z -= wbTime * speed;
          vec3 rel = mod(q - cameraPosition + uBox * .5, uBox) - uBox * .5, c = cameraPosition + rel; float d = length(rel), edge = 1.0 - smoothstep(.38, .5, max(max(abs(rel.x) / uBox.x, abs(rel.y) / uBox.y), abs(rel.z) / uBox.z));
          vec3 v = vec3(wbWindDir * wbWindPower * 1.7, -speed) - uMove * .85, way = normalize(v), to = -rel / max(d, 1e-3), s = normalize(cross(way, to)); float len = uK.x * clamp(length(v) / 9.0, .7, 2.6) * (.7 + .6 * fract(k * 3.3));
          vA = edge * smoothstep(.7, 3.2, d) * step(fract(k * 13.7), wbRain.y * 1.02) * step(.5, wbOpenAt(c)) * (1.0 - inRoom(c)) * uK.z; vQ = position.xy; vec3 p = c + s * position.x * max(uK.y, d * .00062) + way * position.y * len * .5;
          vC = mix(mix(wbSkyLow, wbLight, .45) * 1.12, vec3(1.0), wbNight * .10) * min(wbLampMul(c), vec3(2.6)); gl_Position = vA > .01 ? projectionMatrix * viewMatrix * vec4(p, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: `varying vec2 vQ; varying float vA; varying vec3 vC; void main() { gl_FragColor = vec4(vC, vA * (1.0 - vQ.x * vQ.x) * smoothstep(-1.0, .2, -vQ.y) * smoothstep(-1.0, -.8, vQ.y));
        #include <colorspace_fragment>
      }` })), 8);
  };
  const curtain = [streaks(3400, [17, 17, 12], .46, .0030, .42), streaks(8200, [64, 64, 30], 1.05, .0070, .26)];

  // —— 水花：每滴落地溅一下，一圈贴地的水纹加一朵小王冠。落点用碰撞算高度，屋顶、栏台、桌面、水面上都有 ——
  const P2 = [...QUAD, ...QUAD.map((v, i) => i % 3 === 2 ? 1 : v)], sp = inst(SPLASH, ['iA', 'iB'], P2); sp.iA.setUsage(THREE.DynamicDrawUsage); sp.iB.setUsage(THREE.DynamicDrawUsage); for (let i = 0; i < SPLASH; i++) sp.iA.array[i * 4 + 3] = -99;
  const splashes = layer(new THREE.Mesh(sp.g, new THREE.ShaderMaterial({ name: '雨打的水花', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ ...room }),
    vertexShader: `${lightGLSL} ${ROOM} attribute vec4 iA, iB; varying vec2 vQ; varying float vT, vF, vS, vA; varying vec3 vP;
      void main() { // iA：落点、什么时候落；iB：随机数、大小、多久散、要不要看头顶
        float t = (wbTime - iA.w) / iB.z, flat1 = 1.0 - position.z; vec3 c = iA.xyz; vec3 to = cameraPosition - c; float d = length(to); to /= max(d, 1e-3); float size = max(iB.y, d * .0044 * min(iB.y / .05, 1.6));
        vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)); vQ = position.xy; vT = t; vF = flat1; vS = iB.x; vP = flat1 > .5 ? c + vec3(position.xy * size * (.35 + 1.15 * t), .014) : c + s * position.x * size * (.62 + .5 * t) + vec3(0.0, 0.0, (position.y * .5 + .5) * size * 1.55 * sin(3.1416 * min(t * .9 + .12, 1.0)));
        vA = (1.0 - smoothstep(16.0, 26.0, d)) * mix(1.0, step(.5, wbOpenAt(c + vec3(0.0, 0.0, .12))) * (1.0 - inRoom(c)), iB.w); gl_Position = t >= 0.0 && t < 1.0 && vA > .01 ? projectionMatrix * viewMatrix * vec4(vP, 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying float vT, vF, vS, vA; varying vec3 vP; float ball(vec2 q, vec2 c, float r) { return 1.0 - smoothstep(r * .7, r, length((q - c) * vec2(1.0, 1.35))); }
      void main() { float a; if (vF > .5) { float r = length(vQ); a = (1.0 - smoothstep(.04, .13, abs(r - .80))) * (1.0 - vT) * .75; }
        else { vec2 q = vec2(vQ.x, vQ.y * .5 + .5); a = 0.0; /* 五六颗水珠从落点往外、往上弹开，再落回去；中间一小截水柱 */ for (int i = 0; i < 6; i++) { float k = float(i), h1 = fract(sin(k * 12.9 + vS * 78.2) * 437.5), h2 = fract(h1 * 57.3), u = clamp(vT * (1.0 + .5 * h2), 0.0, 1.0); vec2 c = vec2((k - 2.5) / 2.5 * (.25 + .60 * u) + (h1 - .5) * .2, .06 + (.45 + .50 * h2) * 4.0 * u * (1.0 - u) * .92); a = max(a, ball(q, c, .050 + .045 * h1) * (1.0 - smoothstep(.75, 1.0, u))); }
          a = max(a, (1.0 - smoothstep(.02, .07, abs(q.x))) * (1.0 - smoothstep(.0, .38 * sin(3.1416 * min(vT * 1.6, 1.0)) + .01, q.y)) * .55); }
        if (a * vA < .03) discard; float lamp; vec3 c = wbLampLit(mix(wbSkyLow, wbLight, .55) * 1.14, vP, lamp); gl_FragColor = vec4(c, a * vA * .88);
        #include <colorspace_fragment>
      }` })), 7);
  let at = 0, due = 0; const splash = (x, y, z, size = .06, life = .34, look = 1) => { sp.iA.setXYZW(at, x, y, z, wind.time.value); sp.iB.setXYZW(at, random(), size, life, look); at = (at + 1) % SPLASH; };
  const fwd = V(), c0 = V(), top = (x, y) => { const g = colliders.floor(x, y, 1e9, 0), w = terrain.water(x, y); return w > terrain.NONE + 1 && w > g ? w : g; };
  const pour = dt => { // 落在镜头前面一片，越近越密；飞得高了不用管地面
    camera.getWorldDirection(fwd).setZ(0); if (fwd.lengthSq() < 1e-6) return; fwd.normalize(); c0.copy(camera.position).addScaledVector(fwd, 6.5); if (camera.position.z - top(c0.x, c0.y) > 22) return;
    due = min(due + dt * 950 * rain.y, 40); while (due >= 1) { due--; const a = random() * TAU, r = 13 * random() ** .72, x = c0.x + cos(a) * r, y = c0.y + sin(a) * r; splash(x, y, top(x, y), .034 + .036 * random()); }
  };

  // —— 屋檐滴水：在附近找到头顶从有到没有的那条边，挂上一个滴水点，一滴滴落到地上 ——
  const dr = inst(DRIPS, ['iA', 'iB']); dr.iA.setUsage(THREE.DynamicDrawUsage); dr.iB.setUsage(THREE.DynamicDrawUsage); const sites = []; let probe = 0;
  const drips = layer(new THREE.Mesh(dr.g, new THREE.ShaderMaterial({ name: '檐滴', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ ...room }),
    vertexShader: `${lightGLSL} ${ROOM} attribute vec4 iA, iB; varying vec2 vQ; varying float vA; void main() { float t = mod(wbTime + iB.x, iB.y), v = 9.8 * t; vec3 c = iA.xyz - vec3(0.0, 0.0, 4.9 * t * t); vec3 to = cameraPosition - c; float d = length(to); vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)); vQ = position.xy; vA = iB.z * (1.0 - smoothstep(14.0, 22.0, d)) * (1.0 - inRoom(c)); float on = step(4.9 * t * t, iA.w);
      gl_Position = vA * on > .01 ? projectionMatrix * viewMatrix * vec4(c + s * position.x * max(.0075, d * .0009) + vec3(0.0, 0.0, position.y * (.014 + .010 * v)), 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying float vA; void main() { float r = length(vec2(vQ.x * (1.0 + .5 * vQ.y), vQ.y)); if (r > 1.0) discard; gl_FragColor = vec4(mix(wbSkyLow, wbLight, .6) * 1.16, vA * .82);
      #include <colorspace_fragment>
    }` })), 8);
  const eaves = dt => {
    const p = hero.pos, t = wind.time.value, flow = max(rain.y, rain.x * .45);
    for (let i = sites.length - 1; i >= 0; i--) { const s = sites[i]; if (hypot(s.x - p.x, s.y - p.y) > 17 || flow < .1) { sites.splice(i, 1); continue; } s.on = s.k < flow ? 1 : 0; const u = (t + s.phase) % s.period; if (s.on && s.was < s.fall && u >= s.fall) splash(s.x, s.y, s.z0, .085, .40, 0); s.was = u; }
    if ((probe -= dt) < 0 && flow > .15) { probe = .1; for (let i = 0; i < 9 && sites.length < DRIPS; i++) {
      const a = random() * TAU, r = 2 + random() * 11; let x = p.x + cos(a) * r, y = p.y + sin(a) * r; const g = terrain.height(x, y), h = colliders.ceil(x, y, g + 1.6); if (h === Infinity || h > g + 11) continue;
      const b = random() * TAU, dx = cos(b), dy = sin(b); let l = 0, u = 0, eave = h; for (u = .35; u < 2.6; u += .35) { const q = colliders.ceil(x + dx * u, y + dy * u, g + 1.6); if (q === Infinity) break; l = u; eave = q; } if (u >= 2.6) continue; for (let k = 0; k < 4; k++) { const m = (l + u) / 2, q = colliders.ceil(x + dx * m, y + dy * m, g + 1.6); if (q === Infinity) u = m; else { l = m; eave = q; } }
      x += dx * u; y += dy * u; const z0 = top(x, y), H = eave - .03 - z0; if (H < 1.2 || H > 11 || sites.some(s => hypot(s.x - x, s.y - y) < .30)) continue; const fall = sqrt(H / 4.9), period = max(fall + .1, .42 + random() * .9); sites.push({ x, y, z0, top: eave - .03, H, fall, period, phase: random() * 9, k: random() * .95, was: 0, on: 1 });
    } }
    for (let i = 0; i < DRIPS; i++) { const s = sites[i]; if (s) { dr.iA.setXYZW(i, s.x, s.y, s.top, s.H); dr.iB.setXYZW(i, s.phase, s.period, s.on, 0); } else dr.iB.setXYZW(i, 0, 1, 0, 0); } dr.iA.needsUpdate = dr.iB.needsUpdate = true;
  };

  // —— 风里的落叶：春天是花瓣，夏天青叶，秋天红黄叶，冬天枯叶。贴着地面横着跑，一路翻跟头 ——
  const LEAVES = 1300, lf = inst(LEAVES, ['iA']); for (let i = 0; i < LEAVES * 4; i++) lf.iA.array[i] = random();
  const leaves = layer(new THREE.Mesh(lf.g, new THREE.ShaderMaterial({ name: '风里的落叶', side: THREE.DoubleSide, uniforms: bindLight({ ...room, uBlown: blown }),
    vertexShader: `${lightGLSL} ${ROOM} attribute vec4 iA; uniform vec3 uBlown; varying vec2 vQ; varying vec3 vP, vC; void main() {
        const vec3 B = vec3(44.0, 44.0, 9.0); float k = iA.w, t = wbTime, lift = iA.z * iA.z; vec3 q = vec3(iA.xy, lift) * B + uBlown * (.70 + .60 * k); vec2 side = vec2(-wbWindDir.y, wbWindDir.x); q.xy += side * (sin(t * (1.1 + k) + k * 50.0) * 1.1) + wbWindDir * sin(t * (.8 + .7 * k) + k * 31.0) * 1.3;
        vec3 o = vec3(cameraPosition.xy, cameraPosition.z - 2.4), rel = q - o; rel.xy = mod(rel.xy + B.xy * .5, B.xy) - B.xy * .5; rel.z = (lift - .28) * B.z + (.5 + .5 * sin(t * (1.6 + 1.7 * k) + k * 80.0)) * (.4 + 1.5 * lift); vec3 c = o + rel; float d = length(c - cameraPosition), on = step(k, smoothstep(1.35, 2.15, wbWindPower)) * step(.5, wbOpenAt(c)) * (1.0 - inRoom(c)) * (1.0 - smoothstep(18.0, 22.5, length(rel.xy))) * smoothstep(.8, 1.8, d);
        float a = t * (5.0 + 7.0 * fract(k * 9.0)) + k * 60.0, b = t * (3.0 + 5.0 * fract(k * 5.0)); vec3 u = normalize(vec3(cos(a) * wbWindDir + side * sin(b) * .5, sin(a))), w = normalize(cross(u, vec3(side, .25 * sin(b)))); float pink = step(.5, wbYear.x), size = max(mix(.052, .030, pink) * (.75 + .6 * fract(k * 3.0)), d * .0020); vQ = position.xy; vP = c + (u * position.y + w * position.x) * size * on;
        float r = fract(k * 23.0); vec3 autumn = r < .4 ? vec3(.62, .17, .045) : r < .75 ? vec3(.70, .34, .05) : vec3(.60, .44, .08); vC = (wbYear.x * mix(vec3(.90, .56, .62), vec3(.97, .80, .82), r) + wbYear.y * mix(vec3(.10, .25, .045), vec3(.22, .36, .07), r) + wbYear.z * autumn + wbYear.w * mix(vec3(.24, .16, .09), vec3(.36, .27, .15), r)) * mix(wbMid, wbLight, .5 + .5 * sin(a)); gl_Position = on > .5 ? projectionMatrix * viewMatrix * vec4(vP, 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP, vC; void main() { float w = (1.0 - vQ.y * vQ.y) * (.62 - .16 * vQ.y); if (abs(vQ.x) > w) discard; gl_FragColor = vec4(wbHaze(vC * (1.0 - .22 * (1.0 - smoothstep(.0, .10, abs(vQ.x)))), vP, cameraPosition), 1.0);
      #include <colorspace_fragment>
    }` })), 2);

  // —— 闪电和雷：雨下透了偶尔来一次，夏秋多些；先看见，过一会儿才听见 ——
  let bolt = 30 + random() * 40, flash = 0; const storm = dt => { flash = max(0, flash - dt * 2.6); rain.w = flash * flash * (.75 + .25 * sin(flash * 34)); if (rain.y < .95 || hero.state === 'dive') { bolt = max(bolt, 14); return; } if ((bolt -= dt * (season.id === 'spring' ? .5 : 1)) > 0) return; bolt = 38 + random() * 60; flash = 1; const far = 1 + random() * 3.2; timers.push([far, () => fx.emit('sound', { id: 'thunder', pos: null, gain: clamp(1.15 - far * .2, .35, 1) })]); };
  const timers = [];

  // —— 主角的伞 ——
  const pack = await loadPack('rainwear'), glass = new THREE.ShaderMaterial({ name: '透明伞面', transparent: true, depthWrite: false, uniforms: bindLight({}), vertexShader: 'varying vec3 vP, vN; varying vec2 vUv; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vN = normalize(mat3(modelMatrix) * normal); vUv = uv; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `${lightGLSL} ${VINYL} varying vec3 vP, vN; varying vec2 vUv; void main() { vec4 c = wbVinyl(vP, normalize(vN), vUv); gl_FragColor = vec4(wbHaze(c.rgb, vP, cameraPosition), c.a);
      #include <colorspace_fragment>
    }` });
  const brolly = build(pack.objects.BROLLY_HERO, { keep: false }); brolly.traverse(o => { if (o.isMesh && /Vinyl/.test(o.name)) { o.material = glass; o.castShadow = false; o.renderOrder = 6; } }); brolly.visible = false; group.add(brolly);
  const up = V(0, 0, 1), lean = V(0, 0, 1), side = V(), ahead = V(), dir = V(), hand = V(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(); let sprung = 0, airy = 0, drip = 0, shut = 1e9, told = false;
  const wants = dt => { // 下着雨、头顶没遮挡、手空着才撑；起跳那一下不收
    airy = hero.state === 'air' ? airy + dt : 0; if (api.auto === false || rain.y < .12 || hero.brolly || (hero.state !== 'ground' && hero.state !== 'sit' && !(hero.state === 'air' && airy < .7)) || hero.wade > .5) return false; if (hero.action && hero.action.t < hero.action.dur || api.busyHand) return false;
    if (!weather.open(hero.pos.x, hero.pos.y, hero.pos.z + .4)) return false; return true;
  };
  const holdUp = (dt, t) => {
    const on = wants(dt); shut = on ? 0 : shut + dt; const open = on || shut < .25; /* 从屋檐底下擦过去不来回开合 */ const was = sprung; sprung += ((open ? 1 : 0) - sprung) * (1 - Math.exp(-(open ? 11 : 15) * max(dt, .001))); brolly.visible = sprung > .04; hero.shade = sprung > .5; if (open && was < .3 && sprung >= .3) { fx.emit('sound', { id: 'flutter', pos: hero.pos, gain: .7 }); if (!told) { told = true; ctx.say('下雨了，把伞撑开。', 3.5); } }
    if (!brolly.visible) return; const b = parts.hero?.bones; if (!b) { brolly.visible = false; return; }
    const yaw = hero.yaw, run = smooth(hero.speed, 2.2, 6), gust = max(0, wind.power.value - 1), step = sin(t * 7.2) * min(hero.speed, 2) * .012; ahead.set(cos(yaw), sin(yaw), 0); side.set(sin(yaw), -cos(yaw), 0);
    const w = min(1, sprung * 1.2), turned = (bone, child, x, y, z) => { dir.copy(ahead).multiplyScalar(x).addScaledVector(side, y).addScaledVector(up, z).normalize(); const q0 = Q2.copy(bone.quaternion).clone(); aimBone(bone, child, dir); if (w < 1) { bone.quaternion.copy(q0.slerp(bone.quaternion.clone(), w)); bone.updateMatrixWorld(true); } };
    turned(b['arm.R'], b['fore.R'], .34 + run * .10, .30, -.86 + step); turned(b['fore.R'], b['hand.R'], .50, -.12, .82); b['hand.R'].getWorldPosition(hand);
    // 伞杆往头顶上靠；跑起来往前压，风大时迎着风斜过去
    dir.copy(up).addScaledVector(side, -.13).addScaledVector(ahead, -.16 + run * .52).addScaledVector(d1.set(wind.dir.value.x, wind.dir.value.y, 0), -.20 * gust); dir.x += sin(t * 1.7) * .018 + sin(t * 6.1) * .02 * gust; dir.y += sin(t * 1.3 + 1) * .018; lean.lerp(dir.normalize(), 1 - Math.exp(-8 * max(dt, .001))).normalize(); Q.setFromUnitVectors(up, lean); brolly.position.copy(hand); brolly.quaternion.copy(Q).multiply(Q2.setFromAxisAngle(up, yaw)); brolly.scale.set(sprung, sprung, 1).multiplyScalar(.93); brolly.scale.x = brolly.scale.y = max(.06, sprung) * .93;
    if (rain.y > .3 && sprung > .9 && (drip -= dt * rain.y) < 0) { drip = .11 + random() * .13; const a = floor(random() * 8) * PI / 4, R = pack.objects.BROLLY_HERO.props; dir.set(cos(a) * R.R, sin(a) * R.R, R.top - .165).multiplyScalar(.93).applyQuaternion(brolly.quaternion).add(brolly.position); fx.emit('drip', { pos: dir, vx: hero.vel.x * .8, vy: hero.vel.y * .8 }); }
  };

  // —— 踩水洼：溅起一圈，蹲在边上的雨点也跟着乱 ——
  const kick = (x, y, z, n, size, spread) => { for (let i = 0; i < n; i++) { const a = random() * TAU, r = spread * sqrt(random()); splash(x + cos(a) * r, y + sin(a) * r, z, size * (.6 + .7 * random()), .34 + random() * .14, 0); } splash(x, y, z, size * 2.6, .7, 0); };
  fx.on('step', e => { if (hero.wade > .02 || ctx.tracks?.on !== 'pool') return; kick(e.pos.x, e.pos.y, e.pos.z, e.run ? 9 : 4, e.run ? .13 : .085, e.run ? .30 : .16); if (e.run) fx.emit('wash', { x: e.pos.x, y: e.pos.y, z: e.pos.z, dir: hero.yaw + PI, v: 2.2, n: 3, r: .05 }); });
  fx.on('land', e => { if (hero.wade < .02 && e.v > 1.5 && ctx.tracks?.surface(e.pos.x, e.pos.y, e.pos.z, hero.deck) === 'pool') { kick(e.pos.x, e.pos.y, e.pos.z, 18, .18, .55); fx.emit('sound', { id: 'puddle', pos: e.pos, gain: 1 }); } });

  // —— 被吹跑的帽子：大风天，附近哪位路人的帽子飞了，一路蹦着往下风跑。追上按 E 抓住，拿回去还给他 ——
  const hat = build(pack.objects.HAT_STRAW, { keep: false }); hat.visible = false; group.add(hat); const H = { st: 'off', wait: 16 + random() * 14, p: hat.position, v: V(), own: null, t: 0, spin: 0, z: 0 }, tmp = V(), near2 = V();
  const folk = () => parts.fujitown?.folk, BARE = new Set(['StudentF', 'StudentM', 'OfficeF', 'OfficeM', 'Mother', 'TouristF', 'WeaverF']), lines = { lost: ['「哎呀，我的帽子！」', '「风把帽子吹跑了！谁帮我追一下！」'], back: ['「太谢谢你了！这顶帽子跟了我好多年。」', '「追了这么远……谢谢你，真是帮大忙了。」', '「你跑得比风还快呀，谢谢！」'] };
  const lose = () => { const f = folk(); if (!f) return false; let best = null; for (const a of f.walkers) { if (!BARE.has(a.kind) || a.mate || a.wx === undefined || !a.shown || a.wait > 0 || a.clip === 'sit') continue; const d = hypot(a.wx - hero.pos.x, a.wy - hero.pos.y); if (d > 7 && d < 34 && (!best || d < best[0]) && weather.open(a.wx, a.wy, a.wz)) best = [d, a]; } if (!best) return false; const a = H.own = best[1]; f.headOf(a, H.p); hat.scale.setScalar(1.08); H.v.set(wind.dir.value.x * 3.4, wind.dir.value.y * 3.4, 2.6); H.st = 'fly'; H.t = 0; H.spin = random() * TAU; a.stay = true; a.say = lines.lost; if (best[0] < 26) ctx.say(lines.lost[floor(random() * 2)], 3.5); fx.emit('sound', { id: 'gust', pos: H.p.clone(), gain: .7 }); return true; };
  const drop = () => { if (H.own) { H.own.stay = false; H.own.say = null; H.own.wait = 0; } H.own = null; H.st = 'off'; H.wait = 45 + random() * 50; hat.visible = false; api.busyHand = false; };
  const runHat = (dt, t) => {
    if (H.st === 'off') { if (weather.id === 'wind' && wind.power.value > 1.8 && hero.state === 'ground' && !parts.indoor?.now && (H.wait -= dt) < 0) { if (!lose()) H.wait = 6; } return; }
    H.t += dt; const a = H.own; if (!a || a.wx === undefined || hypot(a.wx - hero.pos.x, a.wy - hero.pos.y) > 120 || H.t > 150) { drop(); return; } hat.visible = true;
    if (H.st === 'worn') { folk().headOf(a, H.p); hat.rotation.set(-.06, 0, a.face + PI / 2, 'ZYX'); hat.scale.setScalar(1.15); H.p.z += .012; if (H.t > 40) drop(); return; }
    if (H.st === 'held') { const b = parts.hero?.bones?.['hand.L']; if (b) { b.getWorldPosition(H.p); H.p.z -= .05; } hat.rotation.set(1.25, .2, hero.yaw + PI / 2, 'ZYX'); return; }
    const W = wind.dir.value, gust = .5 + .5 * sin(t * 1.9 + H.spin) * sin(t * .63 + 1), g = colliders.floor(H.p.x, H.p.y, H.p.z + .3, .3), low1 = H.p.z - g < .04, far = hypot(H.p.x - a.wx, H.p.y - a.wy), tame = 1 - smooth(far, 26, 40); // 跑出三四十米就慢下来，不会真追不上
    H.v.z -= 7.5 * dt; const push = (low1 ? 1.6 : 2.4) * gust * tame; H.v.x += (W.x * push * 2.4 - H.v.x) * min(1, dt * (low1 ? 2.2 : .9)); H.v.y += (W.y * push * 2.4 - H.v.y) * min(1, dt * (low1 ? 2.2 : .9)); if (low1 && gust * tame > .62 && random() < dt * 3.2) H.v.z = 1.4 + 1.5 * random();
    tmp.copy(H.p); H.p.addScaledVector(H.v, dt); near2.copy(H.p); if (colliders.push(near2, .20, .3, .12)) { H.p.x = near2.x; H.p.y = near2.y; H.v.x *= .3; H.v.y *= .3; } const g2 = max(colliders.floor(H.p.x, H.p.y, tmp.z + .3, .3), terrain.water(H.p.x, H.p.y)); if (H.p.z < g2 + .012) { H.p.z = g2 + .012; H.v.z = H.v.z < -1 ? -H.v.z * .34 : 0; }
    const sp1 = hypot(H.v.x, H.v.y), roll = low1 ? smooth(sp1, .3, 1.6) : 1; H.spin += sp1 * dt * 2.6; H.z += ((roll ? .55 : 0) * roll - H.z) * min(1, dt * 5); hat.rotation.set(sin(H.spin * 1.3) * H.z, cos(H.spin) * H.z, H.spin * .7, 'ZYX');
  };
  interact.add({ label: '抓住帽子', radius: 1.7, first: true, pos: () => H.st === 'fly' ? near2.set(H.p.x, H.p.y, H.p.z + .4) : null, action: h => { h?.act?.('push', .7, H.p.clone()); H.st = 'held'; api.busyHand = true; fx.emit('sound', { id: 'cloth', pos: H.p.clone(), gain: .6 }); ctx.say('抓住了。帽子的主人还在后面等着。', 4); } });
  interact.add({ label: '把帽子还给他', radius: 2.8, first: true, pos: () => H.st === 'held' && H.own?.wx !== undefined ? near2.set(H.own.wx, H.own.wy, H.own.wz + .7) : null, action: h => { const a = H.own; h?.act?.('push', .9, near2.clone()); H.st = 'worn'; H.t = 0; api.busyHand = false; a.stay = false; a.say = lines.back; a.wait = 5; a.act = 'wave'; ctx.say(lines.back[floor(random() * lines.back.length)], 5); fx.emit('sound', { id: 'heart', pos: hero.pos, gain: .5 }); } });
  fx.on('visit', drop); fx.on('weather', e => { if (e.id !== 'wind' && H.st === 'fly') H.t = max(H.t, 120); });

  const api = {
    group, splash, sites, hat: H, lose, brolly, auto: true, busyHand: false, bolt: () => { bolt = 0; }, get open() { return sprung; },
    update(dt, t) {
      const wet = rain.y > .004 && !light.wbDive.value.y; for (const m of curtain) m.visible = wet; splashes.visible = wet || rain.x > .05; drips.visible = sites.length > 0; leaves.visible = wind.power.value > 1.32 && !light.wbDive.value.y;
      const p = wind.power.value, d = wind.dir.value; drift.value.x += d.x * p * 1.7 * dt; drift.value.y += d.y * p * 1.7 * dt; const q = (p ** 1.35) * 3.1 * dt; blown.value.x += d.x * q; blown.value.y += d.y * q;
      for (let i = timers.length - 1; i >= 0; i--) if ((timers[i][0] -= dt) <= 0) timers.splice(i, 1)[0][1]();
      if (dt > 0) { if (rain.y > .02) pour(dt); eaves(dt); storm(dt); runHat(dt, t); } holdUp(dt, t); if (splashes.visible) sp.iA.needsUpdate = sp.iB.needsUpdate = true;
    },
  };
  return api;
}
