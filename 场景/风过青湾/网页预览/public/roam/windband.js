import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';

// 风带：青湾海滩和松原村之间，海面上的一条顺风路。白天往松原村吹，夜里（第五封信之后）掉头往海滩吹。
// 往北去五重塔的路上另有几处上升气流，进去就被托高，飞高了自然就快。看得见的部分：成群的花瓣、长长的风痕、海面上被风推着走的水纹。
const smooth = THREE.MathUtils.smoothstep, clamp = THREE.MathUtils.clamp, TAU = Math.PI * 2;
export const FROM = [1152, -68], TO = [3290, 1599], TOWER = [6316, 6642]; // 海滩、松原村、五重塔
const L = Math.hypot(TO[0] - FROM[0], TO[1] - FROM[1]), U = [(TO[0] - FROM[0]) / L, (TO[1] - FROM[1]) / L], V = [-U[1], U[0]], HALF = 180; export { U as DIR };
const SPEED = { v: 62, fast: 78 }, RISE = 14, WELL = 55, TOP = 340; // 风带里的飞行速度；上升气流的托举、半径、顶高（米/秒、米）
const COLUMNS = [150, 1050, 2000, 2950, 3900, 4850].map((r, i) => { const a = Math.atan2(TOWER[1] - TO[1], TOWER[0] - TO[0]), off = i % 2 ? 34 : -34; return [TO[0] + Math.cos(a) * r - Math.sin(a) * off, TO[1] + Math.sin(a) * r + Math.cos(a) * off]; });
// 风带从哪儿起、到哪儿止（沿海滩→松原村方向的米数）：去程在松原村外海放手，回程一直送到海滩跟前
const SPAN = { out: [-90, 40, L - 420, L - 260], home: [120, 240, L - 30, L + 70] };

export function createWindBand(ctx) {
  const { scene, hero, body, wind, terrain } = ctx, group = new THREE.Group(); group.name = '风带'; scene.add(group);
  const U_ = { uFrom: { value: new THREE.Vector2(...FROM) }, uDir: { value: new THREE.Vector2(...U) }, uSpan: { value: new THREE.Vector4(...SPAN.out) }, uSign: { value: 1 }, uOn: { value: 0 }, uBox: { value: new THREE.Vector3() } };
  // 一处的风有多强 0–1：a 沿风带，c 横向，z 离海面。着色器和 JS 各一份，要一起改
  const maskGLSL = `uniform vec2 uFrom, uDir; uniform vec4 uSpan; uniform float uSign, uOn; vec3 toBand(vec3 p) { vec2 d = p.xy - uFrom; return vec3(dot(d, uDir), dot(d, vec2(-uDir.y, uDir.x)), p.z); } vec3 fromBand(vec3 b) { return vec3(uFrom + uDir * b.x + vec2(-uDir.y, uDir.x) * b.y, b.z); }
    float mask(vec3 b) { return uOn * smoothstep(uSpan.x, uSpan.y, b.x) * (1.0 - smoothstep(uSpan.z, uSpan.w, b.x)) * (1.0 - smoothstep(125.0, ${HALF}.0, abs(b.y))) * smoothstep(3.0, 14.0, b.z) * (1.0 - smoothstep(235.0, 285.0, b.z)); }`;
  const st = { mode: 'off', on: 0, k: 0, along: 0, across: 0, well: 0, inside: false, L };
  const maskAt = (a, c, z) => { const s = SPAN[st.mode] || SPAN.out; return smooth(a, s[0], s[1]) * (1 - smooth(a, s[2], s[3])) * (1 - smooth(Math.abs(c), 125, HALF)) * smooth(z, 3, 14) * (1 - smooth(z, 235, 285)); };

  // —— 顺风走的东西：位置固定在风带自己的坐标里循环，镜头到哪就折回到镜头周围。long 为 0 是花瓣，大于 0 是一道道风痕 ——
  const stream = (n, box, long) => {
    const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * 4); for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: long ? '风痕' : '顺风的花瓣', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ ...U_, uBox: { value: new THREE.Vector3(...box) } }),
      vertexShader: `${lightGLSL} ${maskGLSL} attribute vec4 iA; uniform vec3 uBox; varying vec2 vQ; varying vec3 vP; varying float vA, vS;
        void main() {
          float k = iA.w, t = wbTime, fast = ${long ? '78.0' : 'mix(34.0, 58.0, fract(k * 7.7))'}; vec3 cam = toBand(cameraPosition), q = iA.xyz * uBox; q.x += uSign * t * fast;
          q.yz += vec2(sin(t * (.6 + k) + k * 40.0), cos(t * (.8 + k * .7) + k * 71.0)) * ${long ? '.6' : '1.6'} + vec2(0.0, sin(q.x * .031 + k * 3.0) * 1.8);
          vec3 rel = mod(q - cam + uBox * .5, uBox) - uBox * .5, b = cam + rel; float d = length(rel), edge = 1.0 - smoothstep(.40, .5, max(max(abs(rel.x) / uBox.x, abs(rel.y) / uBox.y), abs(rel.z) / uBox.z)); vec3 c = fromBand(b);
          vA = edge * mask(b) * smoothstep(1.2, 5.0, d); vS = k; vQ = position.xy; vec3 to = -normalize(vec3(uDir * rel.x + vec2(-uDir.y, uDir.x) * rel.y, rel.z)), flow = vec3(uDir * uSign, 0.0);
          ${long ? `vec3 s = normalize(cross(flow, to)); float w = max(.016, d * .0013), len = mix(5.0, 13.0, fract(k * 5.3)); vP = c + flow * position.x * len + s * position.y * w;`
            : `vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); float size = max(.10 * mix(.7, 1.4, fract(k * 17.3)), d * .0027 * mix(.7, 1.3, fract(k * 11.1))), a = t * (2.0 + k * 4.0) + k * 50.0, flat1 = .35 + .65 * abs(sin(t * (1.7 + k) + k * 20.0)); vec2 p = mat2(cos(a), sin(a), -sin(a), cos(a)) * (position.xy * vec2(1.0, .72 * flat1)); vP = c + (s * p.x + u * p.y) * size;`}
          gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (vA < .02) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying float vA, vS; void main() {
          ${long ? `float a = (1.0 - vQ.x * vQ.x) * (1.0 - smoothstep(.3, 1.0, abs(vQ.y))) * vA * .55; if (a < .015) discard; gl_FragColor = vec4(mix(wbLight, vec3(1.0), .5) * mix(1.0, .62, wbNight), a);`
            : `float r = length(vQ * vec2(1.0, 1.0 + .35 * vQ.x)); if (r > .95 || vA < .05) discard; vec3 base = mix(vec3(.90, .40, .54), vec3(1.0, .78, .84), smoothstep(-.6, .7, vQ.x + vS * .5)); gl_FragColor = vec4(wbHaze(base * mix(wbMid, wbLight, .45 + .55 * step(.4, vS)), vP, cameraPosition), min(vA * 1.6, 1.0));`}
          #include <colorspace_fragment>
        }` })); m.name = m.material.name; m.frustumCulled = false; m.renderOrder = 7; m.layers.set(ctx.NO_MIRROR); group.add(m); return m;
  };
  stream(3200, [190, 96, 52], 0); stream(130, [280, 150, 80], 1);

  // —— 海面上被风推着走的水纹 ——
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).translate(.5, 0, 0), new THREE.ShaderMaterial({ name: '风吹的水纹', transparent: true, depthWrite: false, uniforms: bindLight({ ...U_ }),
    vertexShader: `${maskGLSL} varying vec3 vB, vP; void main() { vB = vec3(position.x * ${(L + 200).toFixed(1)} - 100.0, position.y * ${(HALF * 2).toFixed(1)}, 0.0); vP = fromBand(vec3(vB.xy, .22)); gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `${lightGLSL} ${maskGLSL} varying vec3 vB, vP;
      void main() {
        float d = distance(vP, cameraPosition), x = vB.x * uSign - wbTime * 26.0, m = mask(vec3(vB.xy, 40.0)) * smoothstep(300.0, 420.0, vB.x) * (1.0 - smoothstep(700.0, 1500.0, d)); if (m < .01) discard;
        float gust = wbSnN(vec2(x * .0085, vB.y * .021)), dash = wbSnN(vec2(x * .055, vB.y * .62)) * .62 + wbSnN(vec2(x * .16 + 7.0, vB.y * 1.7)) * .38, far = smoothstep(60.0, 420.0, d), lim = mix(.80, .60, gust), a = mix(smoothstep(lim, lim + .05, dash), smoothstep(.50, .72, gust) * .34, far) * m;
        if (a < .02) discard; gl_FragColor = vec4(wbHaze(mix(wbSkyLow, wbLight, .55) * mix(.96, .55, wbNight), vP, cameraPosition), a * .50);
        #include <colorspace_fragment>
      }` })); sea.name = '风吹的水纹'; sea.frustumCulled = false; sea.renderOrder = 4; sea.layers.set(ctx.NO_MIRROR); group.add(sea);

  // —— 上升气流：花瓣打着旋往上走，远远就看得见 ——
  const PER = 90, cg = new THREE.InstancedBufferGeometry(), at = new Float32Array(COLUMNS.length * PER * 4), seeds = new Float32Array(COLUMNS.length * PER * 2); COLUMNS.forEach(([x, y], i) => { const z = Math.max(terrain.height(x, y), 0); for (let k = 0; k < PER; k++) { const o = i * PER + k; at.set([x, y, z, k / PER], o * 4); seeds.set([Math.random(), Math.random()], o * 2); } });
  cg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); cg.setIndex([0, 1, 2, 0, 2, 3]); cg.setAttribute('iA', new THREE.InstancedBufferAttribute(at, 4)); cg.setAttribute('iB', new THREE.InstancedBufferAttribute(seeds, 2)); cg.instanceCount = COLUMNS.length * PER;
  const rise = { value: 0 }, wells = new THREE.Mesh(cg, new THREE.ShaderMaterial({ name: '上升气流', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ uRise: rise }),
    vertexShader: `${lightGLSL} attribute vec4 iA; attribute vec2 iB; uniform float uRise; varying vec2 vQ; varying vec3 vP; varying float vA, vS;
      void main() { float h = fract(iA.w + iB.x * .3 + wbTime * .032), a = iB.x * 6.283 + wbTime * mix(.7, 1.3, iB.y) + h * 7.0, r = mix(9.0, ${WELL - 14}.0, sqrt(iB.y)) * mix(.8, 1.25, h); vec3 c = iA.xyz + vec3(cos(a) * r, sin(a) * r, 6.0 + h * ${TOP}.0), to = cameraPosition - c; float d = length(to); to /= max(d, .01);
        vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); float size = max(.14, d * .0026), w = wbTime * (2.0 + iB.x * 3.0) + iB.y * 40.0; vec2 p = mat2(cos(w), sin(w), -sin(w), cos(w)) * (position.xy * vec2(1.0, .7)); vP = c + (s * p.x + u * p.y) * size; vQ = position.xy; vS = iB.x;
        vA = uRise * smoothstep(0.0, .06, h) * (1.0 - smoothstep(.80, 1.0, h)) * (1.0 - smoothstep(1700.0, 2600.0, d)) * smoothstep(2.0, 7.0, d); gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (vA < .02) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying float vA, vS; void main() { if (length(vQ) > .95) discard; vec3 base = mix(vec3(.95, .60, .69), vec3(1.0, .90, .92), smoothstep(-.6, .7, vQ.x + vS * .5)); gl_FragColor = vec4(wbHaze(base * mix(wbMid, wbLight, .7), vP, cameraPosition), vA);
      #include <colorspace_fragment>
    }` })); wells.name = '上升气流'; wells.frustumCulled = false; wells.renderOrder = 7; wells.layers.set(ctx.NO_MIRROR); group.add(wells);

  const gale = body.gale, dir0 = wind.dir.value.clone(), away = new THREE.Vector2(); let back = false, risen = false;
  return {
    group, state: st, columns: COLUMNS,
    // 风带的方向：off 没有，out 去松原村，home 回海滩。wells：上升气流开不开
    set(mode, wellsOn) { if (mode !== 'off') { st.mode = mode; U_.uSpan.value.set(...SPAN[mode]); U_.uSign.value = mode === 'home' ? -1 : 1; } st.live = mode !== 'off'; risen = wellsOn; },
    // 全场的风掉头。草、云的相位按离原点的距离算，画面里直接转会整片乱跳，所以只在盖着纸色的时候调用
    get back() { return back; }, flip(v) { back = v; wind.dir.value.copy(dir0).multiplyScalar(v ? -1 : 1); },
    // 从主角指回风带中心的方向（偏离时花瓣往那边飘）
    toward() { const s = -Math.sign(st.across) || 1; return away.set(V[0] * s, V[1] * s); },
    update(dt) {
      st.on += clamp((st.live ? 1 : 0) - st.on, -dt / 1.5, dt / 1.5); U_.uOn.value = st.on; rise.value += clamp((risen ? 1 : 0) - rise.value, -dt / 2, dt / 2);
      const p = hero.pos, dx = p.x - FROM[0], dy = p.y - FROM[1], sign = st.mode === 'home' ? -1 : 1; st.along = dx * U[0] + dy * U[1]; st.across = dx * V[0] + dy * V[1]; const here = st.on * maskAt(st.along, st.across, p.z), face = (Math.cos(hero.yaw) * U[0] + Math.sin(hero.yaw) * U[1]) * sign;
      st.inside = here > .25; const want = hero.state === 'fly' ? here * smooth(face, .62, .84) : 0; st.k += (want - st.k) * (1 - Math.exp(-(want > st.k ? 1.5 : 1.1) * dt)); // 朝向和风差四十来度以内才吃得上风
      let up = 0; if (hero.state === 'fly' && rise.value > .5) for (const [x, y] of COLUMNS) { const r = Math.hypot(p.x - x, p.y - y); if (r < WELL + 14) up = Math.max(up, 1 - smooth(r, WELL - 8, WELL + 14)); } up *= 1 - smooth(hero.clearance, TOP - 50, TOP + 30); st.well += (up - st.well) * (1 - Math.exp(-2.2 * dt));
      gale.k = st.k; gale.v = SPEED.v; gale.fast = SPEED.fast; gale.lift = st.well * RISE;
      const e = ctx.camera.position, a = (e.x - FROM[0]) * U[0] + (e.y - FROM[1]) * U[1], c = (e.x - FROM[0]) * V[0] + (e.y - FROM[1]) * V[1], close = st.on > .01 && a > -500 && a < L + 500 && Math.abs(c) < 700; for (const o of group.children) o.visible = o === wells ? rise.value > .01 && Math.hypot(e.x - TO[0], e.y - TO[1]) < 8200 : close;
    },
  };
}
