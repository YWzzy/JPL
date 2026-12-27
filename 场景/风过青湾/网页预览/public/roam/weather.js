import * as THREE from 'three';
import { light, bindLight, lightGLSL, clock, season } from './light.js';
import { wind } from '../wind.js';

// 天气：晴、雨、大风、飘雪、雪霁。积雪、湿地、积水和天色由 light.js 里的公共着色代码画，这里管三件事：
// 该是什么天气（自己变，或者照设置停在一种），雨雪慢慢积起来、慢慢干掉；从正上方看一张深度图，屋檐下、树下、屋里就落不到雨雪；空中的雪片。
// 雨丝、水花、檐滴、风里的落叶和主角的伞在 storm.js，行人撑伞穿雨衣在 people.js。
// lie 积雪多厚，fall 雪多大，rain 雨多大，wind 风力（1 是平常）
export const WEATHERS = { clear: { name: '晴' }, rain: { name: '雨', rain: 1, wind: 1.35 }, wind: { name: '大风', wind: 2.35 }, snow: { name: '雪', lie: 1, fall: 1 }, after: { name: '霁', lie: .94 } };
const CALM = { lie: 0, fall: 0, rain: 0, wind: 1 };
// 自己变的时候：每一季各种天气的分量，每种天气待几个钟头（游戏里的，白天一小时约合一分钟）。冬天照旧下雪
const ODDS = { spring: { rain: 2, wind: 1.6 }, summer: { rain: 2.4, wind: .9 }, autumn: { rain: 1.6, wind: 2.2 } }, LAST = { clear: [3.0, 6.0], rain: [2.6, 4.8], wind: [1.8, 3.2] };
// 哪里低洼（0–1），和 light.js 的 wbLow 同一式：积水、脚踩到的水洼、水花都问它
const lowH = (i, j) => { let h = Math.imul(i, 374761393) + Math.imul(j, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) & 65535) / 65535; }, lowN = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (lowH(i, j) * (1 - u) + lowH(i + 1, j) * u) * (1 - v) + (lowH(i, j + 1) * (1 - u) + lowH(i + 1, j + 1) * u) * v; };
export const low = (x, y) => lowN(x / 2.7, y / 2.7) * .56 + lowN(x / 1.05 + 37, y / 1.05 + 37) * .20 + lowN(x / 8.3 + 11, y / 8.3 + 11) * .24;
const SPAN = 92, STEP = 24; // 遮挡图：以人为中心，半边多少米；走出多远重画一次

export function createWeather(ctx) {
  const { scene, camera, hero, terrain } = ctx, snow = light.wbSnow.value, rain = light.wbRain.value, want = { ...CALM }, tilt = new THREE.Vector3(), crowd = [], room = { at: { value: new THREE.Vector4(0, 0, 1, 0) }, box: { value: new THREE.Vector4(0, 0, 0, 0) }, top: { value: -1e5 } }, sides = new Map(); let id = 'clear', blow = 1, left = 1.5 + Math.random() * 1.2, at = null, due = false, stale = 0, shy = [];
  // —— 正上方的“太阳”，只用来算哪里露天 ——
  const down = new THREE.DirectionalLight('#ffffff', 0); down.castShadow = true; down.shadow.mapSize.set(1536, 1536); down.shadow.bias = 0; Object.assign(down.shadow.camera, { left: -SPAN, right: SPAN, top: SPAN, bottom: -SPAN, near: 1, far: 420 }); down.shadow.camera.up.set(0, 1, 0); down.shadow.autoUpdate = false; down.shadow.needsUpdate = false; scene.add(down, down.target);
  // —— 雪片：两层，近的看得清一朵朵，远的连成一片。位置固定在世界里，镜头走到哪就折回到镜头周围 ——
  const layer = (n, box, size, slow) => {
    const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * 4); for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '雪片', transparent: true, depthWrite: false, uniforms: bindLight({ uBox: { value: new THREE.Vector3(...box) }, uSize: { value: size }, uSlow: { value: slow }, uMove: { value: move }, uRoomAt: room.at, uRoomBox: room.box, uRoomTop: room.top }),
      vertexShader: `${lightGLSL} attribute vec4 iA; uniform vec4 uRoomAt, uRoomBox; uniform float uRoomTop; uniform vec3 uBox, uMove; uniform float uSize, uSlow; varying vec2 vQ; varying vec3 vP; varying float vA, vS;
        void main() {
          float k = iA.w, t = wbTime, fast = mix(.75, 1.55, fract(k * 7.7)) * uSlow; vec3 q = iA.xyz * uBox; q.z -= t * fast; q.xy += wbWindDir * t * (.55 + .5 * fract(k * 3.1)) + vec2(sin(t * (.7 + k) + k * 40.0), cos(t * (.55 + k * .8) + k * 71.0)) * (.35 + .5 * fract(k * 5.3));
          vec3 rel = mod(q - cameraPosition + uBox * .5, uBox) - uBox * .5, c = cameraPosition + rel; float d = length(rel), edge = 1.0 - smoothstep(.36, .5, max(max(abs(rel.x) / uBox.x, abs(rel.y) / uBox.y), abs(rel.z) / uBox.z));
          vA = edge * smoothstep(.35, 1.3, d) * step(fract(k * 13.7), wbSnow.y * 1.02) * step(.5, wbOpenAt(c)); { vec2 h = c.xy - uRoomAt.xy, l = vec2(h.x * uRoomAt.z + h.y * uRoomAt.w, -h.x * uRoomAt.w + h.y * uRoomAt.z); if (c.z < uRoomTop && l.x > uRoomBox.x && l.y > uRoomBox.y && l.x < uRoomBox.z && l.y < uRoomBox.w) vA = 0.0; } /* 人在屋里：这栋房子里头一片雪也没有 */ vS = k; vQ = position.xy;
          vec3 to = -rel / max(d, 1e-3), s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); float size = max(uSize * mix(.55, 1.35, fract(k * 17.3) * fract(k * 17.3)), d * .00085);
          float spin = t * (1.0 + k * 2.0) + k * 50.0; vec2 p = mat2(cos(spin), sin(spin), -sin(spin), cos(spin)) * position.xy; vec3 v = -uMove + vec3(wbWindDir * .8, -fast), along = v - to * dot(v, to); vP = c + (s * p.x + u * p.y) * size + along * position.y * .011 * smoothstep(4.0, 14.0, length(uMove)); // 开快车、飞快时拉成一道
          gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (vA < .01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying float vA, vS;
        void main() { float a = atan(vQ.y, vQ.x), r = length(vQ) * (1.0 + .16 * sin(a * 3.0 + vS * 40.0) + .10 * sin(a * 5.0 + vS * 90.0)), e = 1.0 - smoothstep(.62, .92, r); if (e * vA < .02) discard;
          vec3 c = mix(wbMid * vec3(.93, .97, 1.04), wbLight * vec3(1.02, 1.03, 1.04), .55 + .45 * smoothstep(-.5, .6, vQ.y)); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), e * vA * .92);
          #include <colorspace_fragment>
        }` })); m.name = '雪片'; m.frustumCulled = false; m.renderOrder = 8; m.layers.set(ctx.NO_MIRROR); m.visible = false; scene.add(m); return m;
  };
  const move = new THREE.Vector3(), was = new THREE.Vector3(1e9), flakes = [layer(5200, [30, 30, 20], .021, 1), layer(9000, [120, 120, 60], .046, 1.5)];
  const ramp = (v, to, up, dn, dt) => v < to ? Math.min(to, v + dt / up) : Math.max(to, v - dt / dn);
  // 自己变天。冬天：夜里到清早下雪，白天雪停；别的季节在晴、风、雨之间换，刮过大风常常接着下雨，雨后一定放晴
  const span = k => { const [a, b] = LAST[k]; return a + Math.random() * (b - a); }, turn = dt => {
    if (season.id === 'winter') { const h = clock.hour, go = snow.x < .6 || h < 9.5 || h > 20.5 ? 'snow' : 'after'; if (go !== id && !(go === 'after' && snow.x < .97)) api.set(go); return; }
    if (WEATHERS[id].lie) { api.set('clear'); left = span('clear'); return; }
    left -= dt / 60 * api.pace * Math.max(clock.speed, .5); const hold = api.waits.some(f => f()); if (hold) { if (id !== 'clear') api.set('clear'); left = Math.max(left, .6); return; } if (left > 0) return;
    const o = ODDS[season.id], go = id === 'rain' ? 'clear' : id === 'wind' ? (Math.random() < .55 ? 'rain' : 'clear') : Math.random() * (o.rain + o.wind) < o.rain ? 'rain' : 'wind'; left = span(go); api.set(go);
  };
  const api = {
    get id() { return id; }, names: WEATHERS, flakes, auto: true, // auto：天气自己变，规则见 turn
    set(next, now = false) { if (!WEATHERS[next]) throw new Error('没有这种天气：' + next); const from = id; id = next; Object.assign(want, CALM, WEATHERS[next]); if (now) { snow.x = want.lie; snow.y = want.fall; rain.x = rain.y = want.rain; rain.z = want.rain * .9; wind.power.value = blow = want.wind; } due = true; ctx.fx.emit('weather', { id, from, now, auto: api.auto }); },
    room, move, pace: 1, // room：主角在哪栋房子里，雨丝也要让开；pace：自己变天时走得多快，设置页里的「多久变一次」
    // 有些时候不能变天：剧情正演到要紧处、花火大会正在放。别的模块往这里放判断，任何一个返回真就先等着
    waits: [], get left() { return left; }, set left(v) { left = v; },
    // 会走动的东西不留影子在遮挡图上，不然走开以后地上会空出一块没有雪的
    movers(list) { crowd.push(...list.filter(Boolean)); }, // 记的是组：开出去的车、换上的衣服是后来才加进去的，每次重画时现找
    // 进了哪栋房子：{ x, y, yaw, x0, y0, x1, y1, top }，出来给空值
    shelter(b) { if (!b) { room.top.value = -1e5; return; } room.at.value.set(b.x, b.y, Math.cos(b.yaw), Math.sin(b.yaw)); room.box.value.set(b.x0, b.y0, b.x1, b.y1); room.top.value = b.top; due = true; },
    get lie() { return snow.x; }, get fall() { return snow.y; }, get rain() { return rain.y; }, get wet() { return rain.x; }, get gale() { return Math.max(0, wind.power.value - 1); },
    // 这一点的积水有多满（0 没有，1 正在水洼里）。hold 是地面存得住多少水，和着色里各种地面给的数一致；坡上存不住
    pooled(x, y, hold = 1, flat = false) { if (rain.z < .03 || hold < .1) return 0; const lim = .95 - .37 * rain.z * hold, k = THREE.MathUtils.smoothstep(low(x, y), lim - .02, lim + .02); if (!k) return 0; if (flat) return k * Math.min(1, rain.x * 1.4); terrain.normal(x, y, tilt); return tilt.z > .99 ? k * Math.min(1, rain.x * 1.4) : 0; },
    // 这一点露不露天（给脚印、声音用）
    open: (x, y, z) => ctx.colliders.ceil(x, y, z + .6) === Infinity,
    update(dt) {
      if (api.auto && dt > 0) turn(dt);
      rain.y = ramp(rain.y, want.rain, 7, 9, dt); rain.x = ramp(rain.x, rain.y > .12 ? 1 : 0, 14, 95 / Math.max(1, blow), dt); rain.z = ramp(rain.z, rain.y > .3 ? 1 : 0, 80, 170 / Math.max(1, blow), dt); // 地面一刻钟就湿透，水洼慢慢涨、慢慢干，起风干得快
      blow = ramp(blow, want.wind, 7, 9, dt); { const t = wind.time.value, k = Math.max(0, blow - 1); wind.power.value = blow * (1 + Math.min(k, 1) * (.13 * Math.sin(t * .41) + .08 * Math.sin(t * 1.07 + 1.3))); }
      snow.x = ramp(snow.x, want.lie, id === 'snow' ? 24 : 5, 10, dt); snow.y = ramp(snow.y, want.fall, 4, 5, dt); const on = snow.y > .004; for (const m of flakes) m.visible = on && !light.wbDive.value.y;
      const e = camera.position; if (was.x < 1e8 && dt > 0) { const k = 1 - Math.exp(-6 * dt); move.x += ((e.x - was.x) / dt - move.x) * k; move.y += ((e.y - was.y) / dt - move.y) * k; move.z += ((e.z - was.z) / dt - move.z) * k; if (move.lengthSq() > 6400) move.set(0, 0, 0); } was.copy(e);
    },
    // 画主画面之前调用。要重画遮挡图的那一帧，两张日影沿用上一帧的
    before(focus, suns) {
      if (snow.x < .003 && snow.y < .003 && rain.x < .003 && rain.y < .003) return; stale++; if (!at || Math.hypot(focus.x - at.x, focus.y - at.y) > STEP || Math.abs(focus.z - at.z) > 60 || due || stale > 900) {
        at = focus.clone(); due = false; stale = 0; const px = 2 * SPAN / 1536; down.target.position.set(Math.round(focus.x / px) * px, Math.round(focus.y / px) * px, focus.z - 40); down.position.copy(down.target.position); down.position.z += 260; down.updateMatrixWorld(); down.target.updateMatrixWorld();
        down.shadow.needsUpdate = true; for (const l of suns) l.shadow.needsUpdate = false; shy = []; for (const g of crowd) g.traverse(o => { if (o.isMesh && o.castShadow) shy.push(o); }); for (const o of shy) o.castShadow = false; api.busy = true;
        // 投影默认只画背面，屋顶没做底面的房子从上往下看就是漏的，屋里会飘雪。画这张图时两面都算
        sides.clear(); scene.traverseVisible(o => { if (o.isMesh && o.castShadow) for (const m of [].concat(o.material)) if (!sides.has(m)) { sides.set(m, m.shadowSide); m.shadowSide = THREE.DoubleSide; } });
      }
    },
    after() { if (!api.busy) return; api.busy = false; for (const o of shy) o.castShadow = true; for (const [m, s] of sides) m.shadowSide = s; sides.clear(); if (down.shadow.map) { light.wbSkyMap.value = down.shadow.map.depthTexture; light.wbSkyM.value.copy(down.shadow.matrix); snow.z = 1; } },
  };
  return api;
}
