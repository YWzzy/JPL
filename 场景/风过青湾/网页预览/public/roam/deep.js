import * as THREE from 'three';
import { light, bindLight, lightGLSL } from './light.js';
import { tile } from './paint.js';

// 水下的画面：海底（湖底、河底）、从下面看的水面、水色背景、光柱、浮尘和气泡。
// 镜头一沉到水下就把岸上的世界整个藏起来，只画这里的东西和留在水里的（船底、栈桥、鱼、主角）；一出水面全部还原。
const SPAN = 200, CELLS = 100, SNAP = 8, DOME = 420, KEEP = new Set(['水下', '主角', '静物合批', '新仓山与湖岸', '船', '水里的生物', '冲浪', '六封信', '沉船']);
const cutGLSL = 'float wbCut2(float v, float e) { float w = max(fwidth(v) * .8, .004); return smoothstep(e - w, e + w, v); }';

export function createDeep(ctx) {
  const { scene, camera, terrain, fx } = ctx, hero = ctx.hero, dive = light.wbDive.value, group = new THREE.Group(); group.name = '水下'; group.visible = false; scene.add(group);
  const brush = { value: tile('TEX_M4_Stone_brk.jpg', false) }, dab = { value: tile('TEX_M4_Stonehouse_Water_brk.jpg', false) };
  const add = (g, m, order) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.layers.set(ctx.NO_MIRROR); o.renderOrder = order; o.name = m.name; group.add(o); return o; };

  // —— 底：跟着镜头走的一块网格，高度取自同一份地形 ——
  const n = CELLS + 1, P = new Float32Array(n * n * 3), N = new Float32Array(n * n * 3), I = []; for (let j = 0; j < CELLS; j++) for (let i = 0; i < CELLS; i++) { const a = j * n + i; I.push(a, a + 1, a + n + 1, a, a + n + 1, a + n); }
  const g = new THREE.BufferGeometry(), at = { x: 1e9, y: 1e9 }, step = SPAN / CELLS, H = new Float32Array((n + 2) * (n + 2)); g.setAttribute('position', new THREE.BufferAttribute(P, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3).setUsage(THREE.DynamicDrawUsage)); g.setIndex(I);
  const lay = (cx, cy) => {
    const x0 = cx - SPAN / 2, y0 = cy - SPAN / 2, w = n + 2; for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) H[j * w + i] = terrain.height(x0 + (i - 1) * step, y0 + (j - 1) * step);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = (j * n + i) * 3, q = (j + 1) * w + i + 1, dx = (H[q + 1] - H[q - 1]) / (2 * step), dy = (H[q + w] - H[q - w]) / (2 * step), l = Math.hypot(dx, dy, 1); P[o] = x0 + i * step; P[o + 1] = y0 + j * step; P[o + 2] = H[q] - .02; N[o] = -dx / l; N[o + 1] = -dy / l; N[o + 2] = 1 / l; }
    g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
  };
  add(g, new THREE.ShaderMaterial({ name: '水底', uniforms: bindLight({ wbBrush: brush, wbDab: dab }),
    vertexShader: 'varying vec3 vP, vN; void main() { vP = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `${lightGLSL} uniform sampler2D wbBrush, wbDab; varying vec3 vP, vN; ${cutGLSL}
      void main() {
        vec2 p = vP.xy; vec3 N = normalize(vN); float dep = wbDive.x - vP.z, d = distance(vP, cameraPosition), nearK = 1.0 - smoothstep(10.0, 40.0, d), a = texture2D(wbBrush, p / 23.0).r, b = texture2D(wbBrush, p / 4.3 + .3).r, k = texture2D(wbDab, vec2(p.x + p.y * .3, p.y * 2.6 - p.x * .5) / 7.0).r, wide = texture2D(wbBrush, p / 91.0 + .17).r;
        // 沙：暖白，风浪推出来的一道道沙纹；坡陡、成片的地方露出长了藻的礁石
        vec3 sand = mix(vec3(.62, .55, .37), vec3(.33, .30, .19), wbDive.z); sand *= .90 + .16 * wbCut2(a, .52); sand = mix(sand, sand * vec3(.78, .82, .88), wbCut2(k, .60) * (.30 + .40 * nearK));
        float rock = smoothstep(.0, 1.0, (1.0 - N.z) * 5.5 + (wide - .54) * 4.5 + (a - .5) * 1.6); vec3 stone = mix(mix(vec3(.23, .22, .22), vec3(.15, .16, .13), wbDive.z), mix(vec3(.24, .29, .12), vec3(.16, .23, .07), wbDive.z), wbCut2(b * .6 + a * .4, .50)); stone = mix(stone, vec3(.42, .24, .30), wbCut2(b, .66) * (1.0 - wbDive.z) * .6);
        vec3 c = mix(sand, stone, wbCut2(rock + (b - .5) * .7, .5)); c = mix(c, vec3(.13, .21, .08), wbCut2(texture2D(wbBrush, p / 9.0 + .6).r + (a - .5) * .4, .68) * .55);
        float peb = texture2D(wbBrush, p / 1.7).r; c *= 1.0 + (wbCut2(peb, .62) * .20 - (1.0 - wbCut2(peb, .36)) * .20) * nearK * mix(.55, 1.0, wbDive.z);
        gl_FragColor = vec4(wbHaze(wbPaint(c, N, 1.0, b, 0.0, 0.0), vP, cameraPosition), 1.0);
        #include <colorspace_fragment>
      }` }), 0);

  // —— 从水下看水面：头顶一圈能望见天（斯涅耳窗），圈外映着水色，波纹是一片片叶形的亮笔 ——
  const top = add(new THREE.CircleGeometry(DOME, 48), new THREE.ShaderMaterial({ name: '水面背面', side: THREE.BackSide, uniforms: bindLight({ wbBrush: brush, wbDab: dab }),
    vertexShader: 'varying vec3 vP; void main() { vP = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }',
    fragmentShader: `${lightGLSL} uniform sampler2D wbBrush, wbDab; varying vec3 vP; ${cutGLSL}
      void main() {
        vec3 v = vP - cameraPosition; float d = length(v), t = wbTime; vec3 V = v / d; vec2 p = vP.xy, q = mat2(.94, .34, -.34, .94) * p; float a = texture2D(wbDab, vec2(q.x / 9.0 + t * .02, q.y / 24.0 - t * .03)).r, b = texture2D(wbDab, vec2(q.x / 2.9 - t * .05, q.y / 7.5 + t * .04)).r, n = texture2D(wbBrush, p / 6.0 + t * .03).r, nearK = 1.0 - smoothstep(12.0, 46.0, d);
        float open = wbCut2(V.z + (mix(a, b, nearK * .5) - .5) * .30, .66); vec3 deep = wbDeepTo(vec3(V.xy, .55)), sky = mix(wbSkyLow, wbSkyMid, smoothstep(.62, .95, V.z)) * mix(vec3(.62, .95, .96), vec3(.80, .98, .80), wbDive.z);
        vec3 c = mix(mix(deep, deep * 1.55 + .02, wbCut2(a, .62) * .7), sky, open); c = mix(c, wbLight * vec3(.86, .98, .96), wbCut2(b, .80) * nearK * mix(.35, .8, open)); c *= mix(1.0, .82, (1.0 - wbCut2(n, .40)) * .7);
        vec3 S = normalize(vec3(wbSunDir.xy * .75, sqrt(max(1.0 - .5625 * dot(wbSunDir.xy, wbSunDir.xy), .05)))); float s = dot(V, S) + (b - .5) * .05; c = mix(c, wbSunCol * 1.5, smoothstep(.955, .985, s) * (1.0 - wbNight * .7)); c += wbSunCol * .22 * smoothstep(.80, .98, s) * (1.0 - wbNight * .7);
        gl_FragColor = vec4(mix(c, wbDeepTo(V), 1.0 - exp(-pow(d * mix(.040, .080, wbDive.z), 1.30))), 1.0);
        #include <colorspace_fragment>
      }` }), 1);
  // —— 水色的底：最远处就是它，和各材质的雾是同一个颜色 ——
  const back = add(new THREE.SphereGeometry(DOME + 60, 24, 16), new THREE.ShaderMaterial({ name: '水色', side: THREE.BackSide, depthWrite: false, uniforms: bindLight({}),
    vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }',
    fragmentShader: `${lightGLSL} varying vec3 vD; void main() { gl_FragColor = vec4(wbDeepTo(normalize(vD)), 1.0);
      #include <colorspace_fragment>
    }` }), -10);

  // —— 光柱：顺着折进水里的太阳光斜插下来的几道亮带，绕着镜头循环摆放 ——
  const strips = (count, make) => { const q = new THREE.InstancedBufferGeometry(), a = new Float32Array(count * 4); for (let i = 0; i < count; i++) a.set(make(i), i * 4); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); q.setAttribute('iA', new THREE.InstancedBufferAttribute(a, 4)); q.instanceCount = count; return q; };
  const hash = i => { const v = Math.sin(i * 91.17 + 4.7) * 43758.5453; return v - Math.floor(v); }, box = 44;
  add(strips(16, i => [hash(i) * box, hash(i + 40) * box, .8 + hash(i + 80) * 2.2, hash(i + 120)]), new THREE.ShaderMaterial({ name: '光柱', transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} attribute vec4 iA; varying vec2 vQ; varying float vA; void main() { vec3 S = normalize(vec3(wbSunDir.xy * .75, 1.0)); vec2 c = cameraPosition.xy + mod(iA.xy - cameraPosition.xy, ${box}.0) - ${box / 2}.0; vec3 foot = vec3(c, wbDive.x), p = foot - S * position.y * 17.0, s = normalize(cross(S, normalize(cameraPosition - foot)));
      p += s * position.x * iA.z * mix(.55, 1.5, position.y); vQ = position.xy; float d = distance(foot.xy, cameraPosition.xy); vA = (.55 + .45 * sin(wbTime * .5 + iA.w * 40.0)) * smoothstep(3.0, 9.0, d) * (1.0 - smoothstep(14.0, ${box / 2}.0, d)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying float vA; void main() { float k = (1.0 - smoothstep(.35, 1.0, abs(vQ.x))) * (1.0 - vQ.y) * vA; gl_FragColor = vec4(wbSunCol * vec3(.45, .85, .80) * k * mix(.17, .10, wbDive.z) * (1.0 - wbNight * .75), 1.0);
      #include <colorspace_fragment>
    }` }), 6);
  // —— 浮尘：水里悬着的小点，慢慢漂 ——
  add(strips(420, i => [hash(i) * 26, hash(i + 500) * 26, hash(i + 1000) * 26, hash(i + 1500)]), new THREE.ShaderMaterial({ name: '浮尘', transparent: true, depthWrite: false, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} attribute vec4 iA; varying vec2 vQ; varying float vA; void main() { vec3 q = iA.xyz + vec3(sin(wbTime * .13 + iA.w * 30.0), cos(wbTime * .11 + iA.w * 20.0), sin(wbTime * .09 + iA.w * 50.0)) * .9, p = cameraPosition + mod(q - cameraPosition, 26.0) - 13.0; vec3 v = cameraPosition - p; float d = length(v); vec3 s = normalize(cross(vec3(0., 0., 1.), v)), u = cross(v / d, s); vQ = vec2(position.x, position.y * 2.0 - 1.0); vA = smoothstep(.8, 2.5, d) * (1.0 - smoothstep(8.0, 13.0, d)) * step(p.z, wbDive.x - .1); gl_Position = projectionMatrix * viewMatrix * vec4(p + (s * vQ.x + u * vQ.y) * (.008 + .012 * iA.w), 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying float vA; void main() { if (dot(vQ, vQ) > 1.0) discard; gl_FragColor = vec4(wbLight * vec3(.62, .84, .80), vA * .42);
      #include <colorspace_fragment>
    }` }), 7);
  // —— 气泡：一圈亮边加一点高光，越升越大，到水面就没了 ——
  const BUB = 90, bg = strips(BUB, () => [0, 0, 0, 0]), ba = bg.attributes.iA; ba.setUsage(THREE.DynamicDrawUsage); const bub = Array.from({ length: BUB }, () => ({ p: new THREE.Vector3(), r: 0, v: 0, ph: 0 })); let bi = 0, breath = 1, stroke = 0;
  add(bg, new THREE.ShaderMaterial({ name: '气泡', transparent: true, depthWrite: false, uniforms: bindLight({}),
    vertexShader: `attribute vec4 iA; varying vec2 vQ; void main() { vec3 v = normalize(cameraPosition - iA.xyz), s = normalize(cross(vec3(0., 0., 1.), v)), u = cross(v, s); vQ = vec2(position.x, position.y * 2.0 - 1.0); gl_Position = iA.w > 0.0 ? projectionMatrix * viewMatrix * vec4(iA.xyz + (s * vQ.x + u * vQ.y) * iA.w, 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; void main() { float r = length(vQ); if (r > 1.0) discard; float e = smoothstep(.70, .86, r), hi = 1.0 - smoothstep(.16, .24, length(vQ - vec2(-.38, .42))); gl_FragColor = vec4(wbLight * mix(vec3(.50, .84, .88), vec3(.95, 1.0, 1.0), max(e, hi)), max(max(e * .85, hi), .14));
      #include <colorspace_fragment>
    }` }), 8);
  const puff = (p, count, spread = .12, size = .03) => { for (let i = 0; i < count; i++) { const b = bub[bi = (bi + 1) % BUB]; b.p.set(p.x + (Math.random() - .5) * spread, p.y + (Math.random() - .5) * spread, p.z + (Math.random() - .5) * spread); b.r = size * (.35 + Math.random()); b.v = .5 + Math.random() * .5; b.ph = Math.random() * 9; } };
  const mouth = new THREE.Vector3(), atMouth = () => mouth.set(hero.pos.x + Math.cos(hero.yaw) * .55 * Math.cos(hero.pitch), hero.pos.y + Math.sin(hero.yaw) * .55 * Math.cos(hero.pitch), hero.pos.z + 1.0 + Math.sin(hero.pitch) * .5);
  fx.on('state', e => { if (e.to === 'dive') puff(atMouth(), 40, 1.1, .045); });

  // —— 进出水面 ——
  const hidden = []; let on = false;
  const api = {
    group, get on() { return on; }, puff,
    // 每帧在镜头摆好之后调用
    update(dt) {
      const c = camera.position, w = terrain.water(c.x, c.y); on = w > terrain.NONE + 1 && c.z < w; dive.y = on ? 1 : 0; if (hero.state !== 'dive' && !on) { for (const b of bub) b.r = 0; return; }
      if (on) { dive.x = w; dive.z = w === 0 ? 0 : 1; top.position.set(c.x, c.y, w); back.position.copy(c); const x = Math.round(c.x / SNAP) * SNAP, y = Math.round(c.y / SNAP) * SNAP; if (x !== at.x || y !== at.y) lay(at.x = x, at.y = y); }
      if (hero.state === 'dive') { if ((breath -= dt) < 0) { breath = 2.4 + Math.random() * 1.6; puff(atMouth(), 7, .10, .030); fx.emit('sound', { id: 'bubble', pos: hero.pos, gain: .5 }); } if (hero.speed > 3 && (stroke -= dt) < 0) { stroke = .16; puff(atMouth().addScaledVector(hero.vel, -.35), 1, .5, .016); } }
      const surf = dive.x - .03; bub.forEach((b, i) => { if (b.r > 0) { b.v = Math.min(1.5, b.v + dt * .8); b.p.z += b.v * dt; b.p.x += Math.sin(b.ph + b.p.z * 5) * dt * .12; b.p.y += Math.cos(b.ph + b.p.z * 4) * dt * .12; b.r *= 1 + dt * .10; if (b.p.z > surf) b.r = 0; } ba.setXYZW(i, b.p.x, b.p.y, b.p.z, b.r); }); ba.needsUpdate = true;
    },
    // 画之前藏起岸上的，画完还回去：别的模块自己开关显隐，互不干扰
    before() { if (!on) return; for (const o of scene.children) if (o.visible && !o.isLight && !KEEP.has(o.name)) { o.visible = false; hidden.push(o); } group.visible = true; },
    after() { group.visible = false; while (hidden.length) hidden.pop().visible = true; },
  };
  return api;
}
