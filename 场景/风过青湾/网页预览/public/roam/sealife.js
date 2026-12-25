import * as THREE from 'three';
import { light, bindLight, lightGLSL } from './light.js';
import { loadPack } from './pack.js';
import { tile } from './paint.js';
import { BREAK } from './surf.js';

// 水里的生物。不动的（珊瑚、海草、礁石、水草）按格子撒在镜头周围，走到哪长到哪；鱼成群，每条鱼沿群的路线错开一段跟着游，人靠近就散开。
// 两种画法：镜头在水下时照常画；在水上看时，把水下的点沿视线投到水面上、罩一层水色，等于透过水面看见。水面本身是不透明的，不用改。
const CELL = 3.1, REACH = 46, STEP = 6, GRID = 27, FAR = 82, TAU = Math.PI * 2, clamp = THREE.MathUtils.clamp, sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const hash = (a, b, k = 0) => { const s = Math.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453; return s - Math.floor(s); };
const noise = (x, y, k = 0) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (hash(i, j, k) * (1 - u) + hash(i + 1, j, k) * u) * (1 - v) + (hash(i, j + 1, k) * (1 - u) + hash(i + 1, j + 1, k) * u) * v; };
const warm = ['#E9C9D8', '#D9B7E0', '#F0D39A', '#F2B79C', '#B9C98C'], tints = {
  CoralStag: ['#C9A6E8', '#F2D58E', '#F5A9B8', '#8FC7E6', '#E9E1C8'], CoralTable: ['#B9A05E', '#8FA863', '#C98F6B', '#9A86B8'], CoralBrain: ['#D9B25E', '#A9B85E', '#D08A7A'], CoralFan: ['#C24A86', '#E0703F', '#8E4FB0', '#E8B23F'], CoralTube: ['#E9B53C', '#E0703F', '#8C6BC9', '#5FA8C9'], CoralBush: ['#F0A0A8', '#E8C6E6', '#F2C27A', '#A8D6B0'], Anemone: ['#E8B0D0', '#CFE0A0', '#F0C9A0'],
  RockA: ['#FFFFFF', '#D9DDE0'], RockB: ['#FFFFFF', '#E3DACB'], RockC: ['#FFFFFF', '#CFD6D8'], Star: ['#E8623A', '#D9437A', '#E9A23B'], Urchin: ['#FFFFFF'], Shell: warm, Kelp: ['#FFFFFF', '#E6D9A0'], Arame: ['#FFFFFF', '#D8C48C'], Seagrass: ['#FFFFFF', '#D6E8A0'], Weed: ['#FFFFFF', '#DCE8B0'], WeedLeaf: ['#FFFFFF', '#E8DDB0'], WeedPlume: ['#FFFFFF', '#CFE0C0'], Lily: ['#FFFFFF', '#E6F0D0'] };
// 鱼：n 一群几条，size 放大多少（小鱼画大一点才看得见），pace 游速 米/秒，spread 群的（前后，左右，上下）散开范围，at 离底多高（占水深的比例），wag 摆尾，turn 路线半径
const FISH = {
  Carp: { n: [5, 10], size: 1.2, pace: .5, spread: [3.6, 2.8, .4], at: [.5, .82], wag: 2.6, turn: 7, tint: ['#F4EDE2', '#E8742E', '#F2B23C', '#6E7A62', '#8A7A56', '#F6F0E6', '#5C6A5A'] }, Trout: { n: [6, 13], size: 1.4, pace: .8, spread: [4.2, 2.6, .4], at: [.45, .8], wag: 4.2, turn: 8 }, Bass: { n: [1, 3], size: 1.1, pace: .6, spread: [2.5, 2, .5], at: [.2, .5], wag: 3, turn: 9 }, Smelt: { n: [26, 44], size: 1.5, pace: .9, spread: [3.2, 1.3, .7], at: [.4, .7], wag: 7, turn: 7 },
  Damsel: { n: [12, 26], size: 1.45, pace: .45, spread: [2.4, 2.2, 1.0], at: [.18, .45], wag: 6, turn: 2.6 }, Clown: { n: [2, 4], size: 1.4, pace: .25, spread: [.5, .5, .25], at: [.05, .12], wag: 6, turn: .5 }, Butterfly: { n: [2, 5], size: 1.3, pace: .5, spread: [1.4, 1.0, .5], at: [.15, .4], wag: 4, turn: 4 }, Parrot: { n: [1, 4], size: 1.1, pace: .8, spread: [2.4, 1.6, .5], at: [.12, .35], wag: 3.4, turn: 8 },
  Bream: { n: [3, 7], size: 1.1, pace: .9, spread: [3, 2, .8], at: [.2, .5], wag: 3.4, turn: 10 }, Mackerel: { n: [34, 60], size: 1.15, pace: 1.9, spread: [6, 2.0, 1.5], at: [.45, .8], wag: 7, turn: 13 }, Ray: { n: [1, 2], size: 1.2, pace: 1.0, spread: [4, 3, .4], at: [.18, .45], wag: 0, flap: 1, turn: 15 }, Turtle: { n: [1, 2], size: 1.1, pace: .7, spread: [4, 3, .8], at: [.35, .75], wag: 0, turn: 12 }, Jelly: { n: [5, 12], size: 1.25, pace: .08, spread: [6, 6, 2.2], at: [.45, .8], wag: 0, turn: 3 },
};
// 珊瑚最密的几处：海滩南边的浅湾，还有西岸两个渔村门口
const reefs = terrain => [{ x: BREAK.x + 34, y: BREAK.y - 170, r: 120 }, ...(terrain.fuji ? ['松原村', '矶边村'].map(n => terrain.fuji.towns[n]).filter(Boolean).map(([x, y]) => ({ x: x - 190, y, r: 130 })) : [])];

function lifeMaterial({ fish = 0, half = 1, flap = 0, top = false }) {
  return new THREE.ShaderMaterial({ name: (top ? '透过水面/' : '水里/') + (fish ? '鱼' : '礁'), transparent: top, uniforms: bindLight({ uHalf: { value: half }, wbMap: { value: tile('TEX_M6_Life_col.jpg', true) }, wbBrk: { value: tile('TEX_M6_Life_brk.jpg', false) }, wbSkin: { value: tile(fish ? 'TEX_M4_Animals_Hide_brk.jpg' : 'TEX_M4_Stone_brk.jpg', false) } }), defines: { ...(fish ? { FISH: 1 } : {}), ...(flap ? { FLAP: 1 } : {}), ...(top ? { TOP: 1 } : {}) },
    vertexShader: `${lightGLSL} attribute vec4 aCol, aAux, iA; uniform float uHalf; varying vec3 vP, vN, vC, vS; varying vec2 vO, vUv; varying float vD; // iA：相位、摆幅、摆得多快、水面高度
      void main() {
        vec3 q = position; vUv = uv; vO = aAux.xy; vC = aCol.rgb * aCol.rgb * 4.0;
        #ifdef USE_INSTANCING_COLOR
          vC *= instanceColor;
        #endif
        #ifdef FISH
          float s = clamp(q.y / uHalf * .5 + .5, 0.0, 1.0); q.x += sin(iA.x + wbTime * iA.z - s * 3.3) * iA.y * uHalf * (.03 + .30 * s * s);
          #ifdef FLAP
            q.z += sin(iA.x + wbTime * 1.9 - abs(q.x) * 1.6) * pow(abs(q.x), 1.4) * .42;
          #endif
        #endif
        vec3 o = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz, w = (modelMatrix * instanceMatrix * vec4(q, 1.0)).xyz;
        #ifndef FISH
          w = mix(o - vec3(0.0, 0.0, .3), w, 1.0 - smoothstep(36.0, 45.0, distance(o.xy, cameraPosition.xy))); float a = aAux.z; w.xy += vec2(sin(wbTime * .9 + w.x * .35 + w.z * .8), cos(wbTime * .7 + w.y * .35 + w.z * .6)) * a;
        #endif
        vD = iA.w - w.z; vN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal); vS = w; vP = w;
        #ifdef TOP
          float L = iA.w; w.z = min(w.z, L - .03); float below = L - w.z; vec3 e = cameraPosition; w.z = L - below * .75; float k = (e.z - L) / max(e.z - w.z, .001); w = mix(e, w, k * (.972 - .0005 * min(below, 8.0))); // 折射让水下的东西显得浅一些；往镜头挪一点点，好画在水面之上
          if (e.z < L || o.z > L) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } // 整株一起判断；只丢几个顶点会把三角形拉成长条
        #endif
        gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
      }`,
    fragmentShader: `${lightGLSL} varying vec3 vP, vN, vC, vS; varying vec2 vO, vUv; varying float vD; uniform sampler2D wbMap, wbBrk, wbSkin;
      void main() {
        vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; float brk = texture2D(wbBrk, vUv).r, fine = texture2D(wbSkin, vUv * ${fish ? '2.6' : '1.4'}).r; vec3 base = vC * texture2D(wbMap, vUv).rgb * (.86 + .28 * smoothstep(.36, .62, fine)); // 贴图给大块笔触，细纹（鳞、珊瑚孔、礁石面）再叠一层
        vec3 c = wbPaint(base, N, wbCloudShade(vP.xy), brk, vO.x, vO.y);
        #ifdef TOP
          float below = max(vD, 0.0); vec3 V = normalize(cameraPosition - vS); float fres = pow(1.0 - max(V.z, 0.0), 2.4), d = distance(cameraPosition, vS);
          vec3 tone = vec3(.045, .27, .30) * wbMoodMul(.8); c = mix(c, tone, 1.0 - exp(-below * .85)); gl_FragColor = vec4(wbHaze(c, vS, cameraPosition), (1.0 - fres) * exp(-below * .95) * (1.0 - smoothstep(9.0, 24.0, d)) * .66); // 水有颜色：半米深还认得出，一米多就只剩淡影子，要看清得潜下去
        #else
          gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), 1.0);
        #endif
        #include <colorspace_fragment>
      }` });
}

export async function createSeaLife(ctx) {
  const { scene, camera, terrain, fx } = ctx, hero = ctx.hero, pack = await loadPack('sealife'), group = new THREE.Group(); group.name = '水里的生物'; scene.add(group); const reef = reefs(terrain), wet = (x, y) => { if (ctx.spa?.(x, y)) return 0; /* 汤池里不长水草 */ const w = terrain.water(x, y); return w > terrain.NONE + 1 ? w : null; };
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'ZYX'), P = new THREE.Vector3(), S = new THREE.Vector3(), col = new THREE.Color();
  const make = (name, cap, spec) => {
    const o = pack.objects[name]; if (!o) return null; const part = o.parts[0], b = part.geometry.boundingBox, g = part.geometry.clone(), iA = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', iA);
    const opt = { ...spec, half: Math.max(.05, (b.max.y - b.min.y) / 2) }, deep = spec.float ? part.material : lifeMaterial(opt), top = spec.float ? part.material : lifeMaterial({ ...opt, top: true }), m = new THREE.InstancedMesh(g, deep, cap); m.name = '水里/' + name; m.count = 0; m.frustumCulled = false; m.castShadow = false; m.layers.set(ctx.NO_MIRROR); m.renderOrder = 5; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.setColorAt(0, col.set('#fff')); m.instanceColor.setUsage(THREE.DynamicDrawUsage); group.add(m); ctx.warm?.alt(m, top);
    return { m, iA, deep, top, cap, n: 0, tint: (tints[name] || spec.tint || ['#FFFFFF']).map(h => new THREE.Color(h)), local: o.matrix };
  };
  const still = {}, swim = {}; for (const k of Object.keys(tints)) still[k] = make(k, /^(Seagrass|Weed)/.test(k) ? 900 : k.startsWith('Coral') ? 640 : 260, { float: k === 'Lily' }); for (const [k, q] of Object.entries(FISH)) swim[k] = make(k, q.n[1] > 20 ? 260 : 90, { fish: 1, flap: q.flap || 0, tint: q.tint }); for (const k of ['Turtle_FinL', 'Turtle_FinR']) swim[k] = make(k, 90, { fish: 1 });
  const put = (k, x, y, z, yaw, s, level, seed, lean = 0) => { const b = still[k]; if (!b || b.n >= b.cap || ctx.clear?.(x, y)) return; /* clear：剧情里的瓶子旁边不长珊瑚，免得挡住 */ M.compose(P.set(x, y, z), Q.setFromEuler(E.set(lean * Math.cos(seed * 9), lean * Math.sin(seed * 9), yaw)), S.setScalar(s)); b.m.setMatrixAt(b.n, M); b.m.setColorAt(b.n, b.tint[Math.floor(seed * 997) % b.tint.length]); b.iA.setXYZW(b.n, seed * TAU, 0, 0, level); b.n++; };

  // —— 撒珊瑚、海草、礁石 ——
  const seed = new THREE.Vector2(1e9, 0);
  const sow = (cx, cy) => {
    for (const b of Object.values(still)) if (b) b.n = 0; const n = Math.ceil(REACH / CELL), i0 = Math.round(cx / CELL), j0 = Math.round(cy / CELL);
    for (let j = j0 - n; j <= j0 + n; j++) for (let i = i0 - n; i <= i0 + n; i++) {
      const x = (i + hash(i, j, 1)) * CELL, y = (j + hash(i, j, 2)) * CELL; if ((x - cx) ** 2 + (y - cy) ** 2 > REACH * REACH) continue; const w = wet(x, y); if (w === null || terrain.brook?.(x, y)) continue; const h = terrain.height(x, y), d = w - h; if (d < .55) continue; const r = hash(i, j, 3), r2 = hash(i, j, 4), r3 = hash(i, j, 5), yaw = r3 * TAU;
      if (w !== 0) { // 湖和河：岸边一丛丛苦草，浅湾里几片睡莲，零星石头
        const patch = noise(x / 13, y / 13, 7), flow = Math.abs((wet(x + 8, y) ?? w) - (wet(x - 8, y) ?? w)) + Math.abs((wet(x, y + 8) ?? w) - (wet(x, y - 8) ?? w)) > .04;
        if (d < 5.5 && patch > .45 && r < .84) for (let k = 0; k < (patch > .56 ? 4 : 2); k++) { const a = x + (hash(i, j, 20 + k) - .5) * 2.8, b = y + (hash(i, j, 30 + k) - .5) * 2.8; if (wet(a, b) !== null) put(noise(a / 7, b / 7, 15) > .60 ? 'WeedLeaf' : noise(a / 5, b / 5, 16) > .58 ? 'WeedPlume' : 'Weed', a, b, // 苦草成片，眼子菜一丛丛，金鱼藻一小片一小片夹在里头；草密的地方长得更挤，高矮不齐
           terrain.height(a, b) - .04, yaw + k * 1.9, Math.min(.65 + hash(i, j, 45 + k) * 1.25, d * .95), w, hash(i, j, 40 + k)); } else if (r > .93) put(r2 < .7 ? 'RockA' : 'RockB', x, y, h - .12, yaw, .35 + r2 * .5, w, r2);
        if (!flow && d > .6 && d < 1.9 && noise(x / 21, y / 21, 9) > .60 && r2 > .45) put('Lily', x, y, w + .012, yaw, .7 + r * .6, w, r3); continue;
      }
      if (d > 26) continue; let near = 0; for (const q of reef) near = Math.max(near, 1 - sm(q.r * .45, q.r, Math.hypot(x - q.x, y - q.y)));
      const field = noise(x / 24, y / 24, 11) * .7 + noise(x / 9, y / 9, 12) * .3, lush = sm(.60 - .40 * near, .76 - .40 * near, field) * sm(1.3, 2.4, d) * (1 - sm(13, 20, d)), deep01 = sm(3, 11, d);
      if (r < lush) {
        const pick = hash(i, j, 6), k = pick < .24 ? 'CoralStag' : pick < .38 ? 'CoralTable' : pick < .50 ? 'CoralBrain' : pick < .60 ? 'CoralFan' : pick < .70 ? 'CoralTube' : pick < .84 ? 'CoralBush' : pick < .90 ? 'Anemone' : pick < .96 ? 'RockB' : 'RockC'; put(k, x, y, h - .05, yaw, Math.min((k.startsWith('Rock') ? .6 : .75) + r2 * .85, Math.max(.5, d * .55)), 0, r3, .10);
        for (let e = 0; e < 2; e++) if (hash(i, j, 50 + e) < .62) { const a = x + (hash(i, j, 52 + e) - .5) * 3, b = y + (hash(i, j, 54 + e) - .5) * 3, t = hash(i, j, 56 + e); put(t < .36 ? 'CoralBush' : t < .62 ? 'CoralStag' : t < .80 ? 'CoralTube' : t < .90 ? 'Urchin' : 'Star', a, b, terrain.height(a, b) - .03, t * 40, t > .8 ? 1.1 : .35 + t * .55, 0, hash(i, j, 58 + e), .12); }
      } else if (noise(x / 31, y / 31, 13) > .56 && d > 1.1 && d < 8 && r2 < .85) for (let e = 0; e < 3; e++) { const a = x + (hash(i, j, 60 + e) - .5) * 3, b = y + (hash(i, j, 64 + e) - .5) * 3; put('Seagrass', a, b, terrain.height(a, b) - .03, e * 2 + yaw, .8 + hash(i, j, 68 + e) * .8, 0, hash(i, j, 70 + e)); }
      else if (noise(x / 37, y / 37, 14) > .60 && d > 5 && r2 < .42) put('Kelp', x, y, h - .05, yaw, clamp((d - .8) / 5, .6, 1.7) * (.7 + r3 * .35), 0, r3); else if (r2 > .90) put('Arame', x, y, h - .05, yaw, .7 + r3 * .7, 0, r3, .05);
      else if (r2 < .035 + .03 * deep01) put(r3 < .4 ? 'RockA' : r3 < .75 ? 'RockB' : 'RockC', x, y, h - .15, yaw, .6 + r * .7, 0, r); else if (r2 > .80 && r2 < .835) put(r3 < .5 ? 'Shell' : 'Star', x, y, h + .01, yaw, 1.2, 0, r3);
    }
    for (const b of Object.values(still)) if (b) { b.m.count = b.n; b.m.instanceMatrix.needsUpdate = b.m.instanceColor.needsUpdate = b.iA.needsUpdate = true; }
  };

  // —— 鱼群 ——
  const schools = new Map(), choose = (list, r) => { let s = 0; for (const [, w] of list) s += w; r *= s; for (const [k, w] of list) if ((r -= w) <= 0) return k; return list[0][0]; };
  const found = (i, j) => {
    const x = (i + .2 + hash(i, j, 81) * .6) * GRID, y = (j + .2 + hash(i, j, 82) * .6) * GRID, w = wet(x, y); if (w === null) return null; const d = w - terrain.height(x, y), r = hash(i, j, 83); if (d < .8) return null; let kind, up = null;
    if (w !== 0) { const gx = (wet(x + 7, y) ?? w) - (wet(x - 7, y) ?? w), gy = (wet(x, y + 7) ?? w) - (wet(x, y - 7) ?? w); if (Math.hypot(gx, gy) > .02) up = Math.atan2(gy, gx); kind = up !== null ? choose([['Trout', 5], ['Carp', 4]], r) : choose(d < 2.5 ? [['Carp', 5], ['Trout', 2], ['Smelt', 2]] : [['Smelt', 4], ['Bass', 3], ['Trout', 3], ['Carp', 2]], r); if (r > .93) return null; }
    else { let near = 0; for (const q of reef) near = Math.max(near, 1 - sm(q.r * .5, q.r * 1.1, Math.hypot(x - q.x, y - q.y))); if (hash(i, j, 84) > .55 + near * .45) return null; kind = choose(d < 2 ? [['Damsel', 1]] : d < 7 ? [['Damsel', 5], ['Butterfly', 4], ['Clown', 2], ['Parrot', 3], ['Bream', 1], ['Turtle', 1]] : [['Mackerel', 4], ['Bream', 4], ['Parrot', 2], ['Ray', 2], ['Turtle', 2], ['Jelly', 2], ['Damsel', 2]], r); }
    const q = FISH[kind], n = Math.round(q.n[0] + (q.n[1] - q.n[0]) * hash(i, j, 85)), list = Array.from({ length: n }, (_, k) => { const a = hash(i * 31 + k, j, 86), b = hash(i, j * 31 + k, 87), c = hash(i + k * 7, j - k, 88); return { lag: a * q.spread[0], side: (b - .5) * 2 * q.spread[1], lift: (c - .5) * 2 * q.spread[2], ph: a * 40, size: q.size * (.78 + .44 * b), tint: Math.floor(c * 997), ox: 0, oy: 0, oz: 0, seen: 0 }; });
    return { kind, q, x, y, w, list, up, at: q.at[0] + (q.at[1] - q.at[0]) * hash(i, j, 89), ph: r * 50, R: up === null ? q.turn : Math.min(q.turn, 5) };
  };
  const way = (s, t, o) => { // 群在 t 时刻的位置和朝向：两个不同周期的圆叠起来，不会原地打转；河里的鱼顶着水流，左右慢慢换位
    const k = s.q.pace / s.R; if (s.up !== null) { const a = Math.sin(t * .11 + s.ph) * s.R, b = Math.sin(t * .17 + s.ph * 2) * s.R * .8, c = Math.cos(s.up), n = Math.sin(s.up); o.x = s.x + c * a - n * b; o.y = s.y + n * a + c * b; o.a = s.up + Math.cos(t * .17 + s.ph * 2) * .35; return o; }
    const u = t * k + s.ph, v = u * .41 + s.ph; o.x = s.x + Math.cos(u) * s.R + Math.sin(v) * s.R * .6; o.y = s.y + Math.sin(u) * s.R + Math.cos(v) * s.R * .6; o.a = Math.atan2(Math.cos(u) - .41 * .6 * Math.sin(v), -Math.sin(u) + .41 * .6 * Math.cos(v)); return o;
  };
  const o = {}, fishAt = new THREE.Vector2(1e9, 0); let clock = 0;
  const roam = (dt, eye, under) => {
    if (Math.hypot(eye.x - fishAt.x, eye.y - fishAt.y) > 8) { fishAt.set(eye.x, eye.y); const n = Math.ceil(FAR / GRID), i0 = Math.floor(eye.x / GRID), j0 = Math.floor(eye.y / GRID), want = new Set(); for (let j = j0 - n; j <= j0 + n; j++) for (let i = i0 - n; i <= i0 + n; i++) if (Math.hypot((i + .5) * GRID - eye.x, (j + .5) * GRID - eye.y) < FAR) { const k = i + ',' + j; want.add(k); if (!schools.has(k)) schools.set(k, found(i, j)); } for (const k of schools.keys()) if (!want.has(k)) schools.delete(k); }
    for (const b of Object.values(swim)) if (b) b.n = 0; const near = hero.state === 'dive' || hero.state === 'swim' || hero.state === 'surf', bx = hero.pos.x, by = hero.pos.y, bz = hero.pos.z + 1;
    for (const s of schools.values()) {
      if (!s) continue; const b = swim[s.kind]; if (!b) continue; const { q } = s;
      for (const f of s.list) {
        if (b.n >= b.cap) break; way(s, clock - f.lag / q.pace, o); const c = Math.cos(o.a), n = Math.sin(o.a); let x = o.x - n * f.side + f.ox, y = o.y + c * f.side + f.oy; const w = wet(x, y); if (w === null || terrain.brook?.(x, y)) continue; const h = terrain.height(x, y), d = w - h; if (d < .45) continue;
        let z = clamp(h + d * s.at + f.lift + Math.sin(clock * .5 + f.ph) * .12 + f.oz, h + .12, w - (s.kind === 'Ray' || s.kind === 'Turtle' ? .5 : .16)), yaw = o.a, wild = 0; // 离人两三米就惊散，过一会儿再归队
        if (near) { const dx = x - bx, dy = y - by, dz = z - bz, l = Math.hypot(dx, dy, dz), R = q.pace < .3 ? .9 : 2.4; if (l < R) { const k = (R - l) / R * dt * 7 / Math.max(l, .3); f.ox += dx * k; f.oy += dy * k; f.oz += dz * k * .6; wild = 1; } } const e = Math.exp(-dt * .55); f.ox *= e; f.oy *= e; f.oz *= e; f.seen += (wild - f.seen) * Math.min(1, dt * 4);
        yaw += Math.sin(clock * .8 + f.ph) * .12; if (f.seen > .05) yaw += Math.atan2(Math.sin(Math.atan2(f.oy, f.ox) - yaw), Math.cos(Math.atan2(f.oy, f.ox) - yaw)) * f.seen * .8; const pulse = s.kind === 'Jelly' ? 1 + .10 * Math.sin(clock * 2.1 + f.ph) : 1;
        M.compose(P.set(x, y, z), Q.setFromEuler(E.set(s.kind === 'Jelly' ? .2 * Math.sin(clock * .3 + f.ph) : Math.sin(clock * .4 + f.ph) * .10, 0, yaw + Math.PI / 2)), S.set(f.size * pulse, f.size * pulse, f.size / pulse)); b.m.setMatrixAt(b.n, M); b.m.setColorAt(b.n, b.tint[f.tint % b.tint.length]); b.iA.setXYZW(b.n, f.ph, q.wag ? 1 + f.seen * .8 : 0, q.wag * (1 + f.seen * 1.4), w); b.n++;
        if (s.kind === 'Turtle') for (const [k, side] of [['Turtle_FinL', 1], ['Turtle_FinR', -1]]) { const a = swim[k]; if (!a || a.n >= a.cap) continue; const beat = Math.sin(clock * 1.5 + f.ph); fin.makeRotationY(side * beat * .55).multiply(sweep.makeRotationZ(side * (.18 + .28 * Math.cos(clock * 1.5 + f.ph)))); a.m.setMatrixAt(a.n, fin.premultiply(a.local).premultiply(M)); a.m.setColorAt(a.n, a.tint[0]); a.iA.setXYZW(a.n, 0, 0, 0, w); a.n++; }
      }
    }
    for (const b of Object.values(swim)) if (b) { b.m.count = b.n; b.m.visible = b.n > 0; b.m.instanceMatrix.needsUpdate = b.m.instanceColor.needsUpdate = b.iA.needsUpdate = true; }
  };
  const fin = new THREE.Matrix4(), sweep = new THREE.Matrix4();

  // —— 偶尔有条鱼跃出水面 ——
  const leap = { t: -1, wait: 4, x: 0, y: 0, z: 0, a: 0, k: 'Trout' }, jumpers = Object.fromEntries(['Trout', 'Mackerel'].map(k => { const o = pack.objects[k], m = new THREE.Mesh(o.parts[0].geometry, o.parts[0].material); m.visible = false; m.scale.setScalar(1.5); m.layers.set(ctx.NO_MIRROR); group.add(m); return [k, m]; })), look = new THREE.Vector3();
  const jump = (dt, under) => {
    const m = jumpers[leap.k]; if (leap.t < 0) { m.visible = false; if (under || (leap.wait -= dt) > 0) return; leap.wait = 1; camera.getWorldDirection(look); const a = Math.atan2(look.y, look.x) + (Math.random() - .5) * .9, r = 9 + Math.random() * 20, x = camera.position.x + Math.cos(a) * r, y = camera.position.y + Math.sin(a) * r, w = wet(x, y); if (w === null || w - terrain.height(x, y) < .9 || camera.position.z - w > 14) return; Object.assign(leap, { t: 0, x, y, z: w, a: Math.random() * TAU, k: w === 0 ? 'Mackerel' : 'Trout' }); fx.emit('splash', { pos: P.set(x, y, w).clone(), v: 1.2 }); return; }
    leap.t += dt; const T = .95, u = leap.t / T; if (u >= 1) { m.visible = false; leap.t = -1; leap.wait = 6 + Math.random() * 9; fx.emit('splash', { pos: new THREE.Vector3(leap.x + Math.cos(leap.a) * 1.7, leap.y + Math.sin(leap.a) * 1.7, leap.z), v: 1.6 }); return; }
    m.visible = true; m.position.set(leap.x + Math.cos(leap.a) * 1.7 * u, leap.y + Math.sin(leap.a) * 1.7 * u, leap.z + 3.2 * u * (1 - u) - .12); m.rotation.set(0, 0, 0); m.rotation.order = 'ZXY'; m.rotation.z = leap.a + Math.PI / 2; m.rotation.x = -(1 - 2 * u) * 1.05; m.rotation.y = Math.sin(leap.t * 30) * .12;
  };
  let mode = null;
  return { group, reefs: reef, schools, counts: () => Object.fromEntries([...Object.entries(still), ...Object.entries(swim)].filter(([, b]) => b).map(([k, b]) => [k, b.m.count])), update(dt) {
    clock += dt; const eye = camera.position, under = light.wbDive.value.y > .5, w = wet(eye.x, eye.y), high = eye.z - (w ?? terrain.height(eye.x, eye.y)); group.visible = under || high < 40; if (!group.visible) return;
    if (mode !== under) { mode = under; for (const b of [...Object.values(still), ...Object.values(swim)]) if (b) b.m.material = under ? b.deep : b.top; }
    if (Math.hypot(eye.x - seed.x, eye.y - seed.y) > STEP) { seed.set(eye.x, eye.y); sow(eye.x, eye.y); } roam(dt, eye, under); jump(dt, under);
  } };
}
