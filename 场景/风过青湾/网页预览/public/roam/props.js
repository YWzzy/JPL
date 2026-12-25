import * as THREE from 'three';
import { wind } from '../wind.js';
import { light, bindLight, lightGLSL } from './light.js';
import { paintMaterial } from './paint.js';
import { loadPack, build } from './pack.js';

// 村落小件：资产包 props（scripts/m4_props.py）+ 摆放表 props.json → 落地、合批、碰撞、互动。
// 名字约定（都写在资产里，这里不认具体物件）：
//   物体属性 of   这件附属于谁，跟着主件一起摆。另有 spin 持续转（wind=1 受风）、vane 指向风、lit 夜灯玻璃、cloth 布料、board 路牌板序号、float 浮在水上
//   COL_<件>_n / WALK_<件>_n   跟着主件登记碰撞；MARK_<类别>_<件>   类别决定互动（见 ACTS）
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 0, 1), rad = d => d * Math.PI / 180;
// 固定种子的随机数：同一张摆放表每次结果一致
const seeded = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const ease = t => t * t * (3 - 2 * t), clamp = (v, a, b) => Math.min(b, Math.max(a, v));

// ---------------------------------------------------------------- 落地
// lean 0 直立、1 贴着坡；shear 沿自身 X 方向顺坡错切（长墙、栅栏、晾衣绳：柱子仍然竖直，底边贴地）
function stand(ctx, it, out = new THREE.Matrix4()) {
  const { x, y, yaw = 0, s = 1, sx = 1, lean = 0, shear = 0 } = it, c = Math.cos(yaw), n = Math.sin(yaw), z = it.z ?? ctx.terrain.height(x, y);
  if (lean) {
    const up = ctx.terrain.normal(x, y, V()).lerp(UP, 1 - lean).normalize(), ax = V(c, n, 0).addScaledVector(up, -(c * up.x + n * up.y)).normalize(), ay = V().crossVectors(up, ax);
    out.makeBasis(ax, ay, up);
  } else {
    let k = 0; if (shear) { const h = shear * .5; k = (ctx.terrain.height(x + c * h, y + n * h) - ctx.terrain.height(x - c * h, y - n * h)) / shear; }
    out.makeBasis(V(c, n, k), V(-n, c, 0), UP);
  }
  return out.scale(V(s * sx, s, s)).setPosition(x, y, z + (it.dz || 0));
}

// 摆放表 → 逐件清单。runs 一段段接成墙或栅栏；along 沿路每隔一段放一件；trails 踏脚石；fields 菜畦成行；items 单件
function expand(ctx, T) {
  const out = [], site = ctx.site, H = (x, y) => ctx.terrain.height(x, y), put = it => { out.push(it); return it; };
  for (const it of T.items || []) {
    const a = it.at ? site[it.at] : null, p = { ...it, x: it.x ?? a.x, y: it.y ?? a.y, yaw: it.deg !== undefined ? rad(it.deg) : a?.yaw ?? 0 };
    if (it.off) { const c = Math.cos(p.yaw), s = Math.sin(p.yaw); p.x += c * it.off[0] - s * it.off[1]; p.y += s * it.off[0] + c * it.off[1]; }   // 相对锚点自己的朝向偏移
    if (it.face) p.yaw = Math.atan2(it.face[1] - p.y, it.face[0] - p.x) + Math.PI / 2;
    // 河面有落差：离锚点有距离的件（小船）按自己脚下的水位
    if (it.on === 'water') { const here = ctx.terrain.water(p.x, p.y), w = it.off || !a ? Math.max(here, a?.water ?? here) : a.water; p.z = w > ctx.terrain.NONE / 2 && !ctx.flat ? w : 0; }
    put(p);
  }
  for (const r of T.runs || []) {
    const rnd = seeded(r.seed || 1); let k = 0;
    const post = (x, y, yaw) => r.post && put({ o: r.post, x, y, yaw: yaw + (rnd() - .5) * .25, dz: -.02 });
    for (let i = 0; i + 1 < r.p.length; i++) {
      const [ax, ay] = r.p[i], [bx, by] = r.p[i + 1], D = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.round(D / r.len)), yaw = Math.atan2(by - ay, bx - ax);
      post(ax, ay, yaw);
      for (let j = 0; j < n; j++, k++) {
        const t = (j + .5) / n, turn = r.flip && rnd() < .5, sx = D / n / r.len, x = ax + (bx - ax) * t, y = ay + (by - ay) * t;
        put({ o: r.seg[Math.floor(rnd() * r.seg.length)], x, y, yaw: yaw + (turn ? Math.PI : 0), sx, shear: D / n });
        const c = Math.cos(yaw), s = Math.sin(yaw), h = D / n / 2, za = H(x - c * h, y - s * h), zb = H(x + c * h, y + s * h);
        ctx.colliders.addBox({ c: [x, y, (za + zb) / 2 + r.h / 2 - .2], h: [h, r.t / 2, r.h / 2 + .2 + Math.abs(za - zb) / 4], yaw });
        if (r.postEach && j < n - 1) post(ax + (bx - ax) * (j + 1) / n, ay + (by - ay) * (j + 1) / n, yaw);
      }
    }
    const e = r.p[r.p.length - 1], f = r.p[r.p.length - 2]; post(e[0], e[1], Math.atan2(e[1] - f[1], e[0] - f[0]));
  }
  // 沿路：避开房屋、树、已摆好的件、保护圈
  const taken = (x, y, r) => site.buildings.some(b => Math.hypot(x - b.x, y - b.y) < Math.max(b.w, b.d) * .5 + r) || site.cherries.some(c => Math.hypot(x - c.x, y - c.y) < (c.kind ? 1.3 : 3.2) + r) ||
    (site.protect || []).some(c => Math.hypot(x - c.x, y - c.y) < c.r + r) || out.some(o => Math.hypot(x - o.x, y - o.y) < r + .8);
  const roadGap = (x, y) => { let d = 1e9; for (const w of site.paths) for (let i = 0; i + 1 < w.p.length; i++) { const [ax, ay] = w.p[i], [bx, by] = w.p[i + 1], ux = bx - ax, uy = by - ay, t = clamp(((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy), 0, 1); d = Math.min(d, Math.hypot(x - ax - ux * t, y - ay - uy * t) - w.w / 2); } return d; };
  for (const g of T.along || []) for (const pi of g.paths) {
    const w = site.paths[pi], rnd = seeded(97 + pi * 13); let left = g.first ?? g.every * .5, side = pi % 2 ? 1 : -1;
    for (let i = 0; i + 1 < w.p.length; i++) {
      const [ax, ay] = w.p[i], [bx, by] = w.p[i + 1], D = Math.hypot(bx - ax, by - ay), ux = (bx - ax) / D, uy = (by - ay) / D; let d = left;
      while (d < D) {
        let done = false;
        for (const [o, sd] of [[0, side], [0, -side], [1.6, side], [-1.6, side], [1.6, -side], [-1.6, -side], [3, side], [-3, side]]) {
          const q = clamp(d + o, 0, D), x = ax + ux * q - uy * sd * (w.w / 2 + g.off), y = ay + uy * q + ux * sd * (w.w / 2 + g.off);
          if (taken(x, y, g.clear) || roadGap(x, y) < g.off * .75) continue;
          put({ o: g.o, x, y, yaw: Math.atan2(-ux * sd, uy * sd) + (rnd() - .5) * .5, s: .95 + rnd() * .1 }); side = -sd; done = true; break;   // 灯臂（+X）朝路心
        }
        d += done ? g.every * (.88 + rnd() * .24) : 4;
      }
      left = d - D;
    }
  }
  for (const g of T.trails || []) {
    const rnd = seeded(g.seed || 5); let left = 0, side = 1;
    for (let i = 0; i + 1 < g.p.length; i++) {
      const [ax, ay] = g.p[i], [bx, by] = g.p[i + 1], D = Math.hypot(bx - ax, by - ay), ux = (bx - ax) / D, uy = (by - ay) / D; let d = left;
      for (; d < D; d += g.step * (.9 + rnd() * .25)) { side = -side; const j = side * g.jit * (.6 + rnd() * .6); put({ o: g.seg[Math.floor(rnd() * g.seg.length)], x: ax + ux * d - uy * j, y: ay + uy * d + ux * j, yaw: rnd() * 6.28, s: .85 + rnd() * .35, lean: 1 }); }
      left = d - D;
    }
  }
  for (const g of T.fields || []) {
    const rnd = seeded(g.seed || 9), c = Math.cos(rad(g.deg)), s = Math.sin(rad(g.deg));
    for (const [r, o, step, sc] of g.rows) {
      const ly = r * g.gap, x0 = -g.len / 2;
      if (g.bed) put({ o: g.bed, x: g.x - s * ly, y: g.y + c * ly, yaw: rad(g.deg), sx: g.len / g.bedLen, shear: g.len });
      for (let q = x0 + step * .6; q < g.len / 2 - step * .3; q += step * (.92 + rnd() * .16)) { const j = (rnd() - .5) * .1, x = g.x + c * q - s * (ly + j), y = g.y + s * q + c * (ly + j); put({ o, x, y, yaw: rnd() * 6.28 * (g.face === undefined ? 1 : 0) + (g.face === undefined ? 0 : rad(g.face) + (rnd() - .5) * .7), s: sc * (.82 + rnd() * .36), dz: g.lift }); }
    }
  }
  return out;
}

// 需要压低草、露出土的地方（菜畦、草垛、野餐布……）：给地面模块画场地图用，圆 {x,y,r}。摆放表里写 bare 半径，菜畦按垄铺
export function groundMarks(T) {
  const out = (T.items || []).filter(i => i.bare).map(i => ({ x: i.x, y: i.y, r: i.bare }));
  for (const g of T.fields || []) if (g.bed) for (const [r] of g.rows) for (let q = -g.len / 2 + .3; q < g.len / 2; q += .6) { const c = Math.cos(rad(g.deg)), s = Math.sin(rad(g.deg)); out.push({ x: g.x + c * q - s * r * g.gap, y: g.y + s * q + c * r * g.gap, r: .85 }); }
  for (const g of T.trails || []) if (g.bare) for (let i = 0; i + 1 < g.p.length; i++) { const [ax, ay] = g.p[i], [bx, by] = g.p[i + 1], n = Math.ceil(Math.hypot(bx - ax, by - ay) / .6); for (let k = 0; k < n; k++) out.push({ x: ax + (bx - ax) * k / n, y: ay + (by - ay) * k / n, r: g.bare }); }
  return out;
}

// ---------------------------------------------------------------- 合批
// 只出现一两次的件按 40 m 方格、按材质并成一个网格；重复的件用实例
const CELL = 40;
function mergeParts(list, name) {
  let nv = 0, ni = 0; for (const { g } of list) { nv += g.attributes.position.count; ni += g.index.count; }
  const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), T = new Float32Array(nv * 2), C = new Uint8Array(nv * 4), A = new Uint8Array(nv * 4), I = nv < 65536 ? new Uint16Array(ni) : new Uint32Array(ni), v = V(), nm = new THREE.Matrix3(); let o = 0, q = 0;
  for (const { g, m } of list) {
    const p = g.attributes.position, n = g.attributes.normal, k = p.count, ix = g.index.array; nm.getNormalMatrix(m);
    for (let i = 0; i < k; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m).toArray(P, (o + i) * 3); v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray(N, (o + i) * 3); }
    T.set(g.attributes.uv.array, o * 2); C.set(g.attributes.aCol.array, o * 4); A.set(g.attributes.aAux.array, o * 4);
    for (let i = 0; i < ix.length; i++) I[q + i] = ix[i] + o; o += k; q += ix.length;
  }
  const G = new THREE.BufferGeometry(); G.name = name;
  for (const [k, a, s, z] of [['position', P, 3], ['normal', N, 3], ['uv', T, 2], ['aCol', C, 4, true], ['aAux', A, 4, true]]) G.setAttribute(k, new THREE.BufferAttribute(a, s, !!z));
  G.setIndex(new THREE.BufferAttribute(I, 1)); G.computeBoundingBox(); G.computeBoundingSphere(); return G;
}

// ---------------------------------------------------------------- 布料
// 每块布都挂在同一条绳上：离绳的垂距 h 决定摆幅。风吹时整片往下风向鼓起，再叠两道往下跑的波纹；法线按形变重新算，褶子的明暗跟着动。
const clothGLSL = p => `
  vec3 wbCloth(vec3 q, float k, vec2 w, float g) {
    float h = max(${p.z.toFixed(4)} + ${p.sag.toFixed(4)} * q.x * q.x / ${(p.half * p.half).toFixed(4)} - q.z, 0.0), t = wbTime, a = g * k;
    float run = h * 2.7 - t * 3.4 + q.x * 2.3 + sin(q.x * 1.3 + t * .7) * .8, rip = h * 5.6 - t * 6.1 - q.x * 4.6;
    float y = sign(w.y + 1e-4) * (.45 + .55 * abs(w.y)) * a * (1.05 * h * h / (h + .42) + h * (.170 * sin(run) + .055 * sin(rip) + .120 * sin(q.x * 4.3 - t * 1.9) * min(h, 1.0)));
    float x = w.x * a * .14 * h + a * h * .030 * sin(run * .8 + 1.7);
    return vec3(x, y, min(.60 * (x * x + y * y) / max(h, .12), h * .55));
  }`;
const clothBend = `
  mat4 cm = modelMatrix; float ck = aAux.z; vec3 cw = (cm * vec4(position, 1.0)).xyz; vec2 cl = vec2(dot(normalize(cm[0].xy), wbWindDir), dot(normalize(cm[1].xy), wbWindDir));
  float cg = (.34 + .76 * wbGust(cw.xy)) * wbWindPower; vec3 cd = wbCloth(position, ck, cl, cg);`;
function clothMaterials(opts, p) {
  const fn = clothGLSL(p), vert = clothBend + `
    vec3 ca = (wbCloth(position + vec3(.02, 0., 0.), ck, cl, cg) - cd) / .02, cb = (wbCloth(position + vec3(0., 0., .02), ck, cl, cg) - cd) / .02;
    vec3 c0 = vec3(1., 0., 0.) + ca, c1 = vec3(0., 1., 0.), c2 = vec3(0., 0., 1.) + cb;
    transformed = position + cd; vNormal = normalize(normalMatrix * (normal.x * cross(c1, c2) + normal.y * cross(c2, c0) + normal.z * cross(c0, c1)));`;
  // 布面明暗收成三块平涂：受光、半明、背光，交界利落；背光面不压死，太阳在布背后时透成暖色（两层叠着的地方因为前层挡光自然暗一截）
  const body = `if (wbRain.y > .02 && wbSnN(P.xz * 11.0 + P.y * 8.0) < wbRain.y * 1.5 - .2) discard; /* 下雨了，晾着的都收进屋；雨停了再晾出来 */ float cq = dot(N, wbSunDir), ce = (brk - .5) * .10; N = normalize(N + wbSunDir * (mix(.02, mix(.54, .84, smoothstep(.350, .400, cq + ce)), smoothstep(.13, .18, cq + ce)) - cq) * 1.15);`;
  const tail = `c = max(c, base * mix(wbShade, wbMid, .40 + .16 * smoothstep(-.02, .04, dot(N, normalize(vec3(wbSunDir.y, -wbSunDir.x, .30))) + ce)));
    float bk = -cq; if (bk > .1) { float one = wbVis(P - N * .03, -N), two = wbVis(P - N * .03 + wbSunDir * .30, -N); c = mix(c, base * mix(wbMid, wbLight, .5), smoothstep(.16, .24, bk + ce) * (.40 * two + .48 * one)); }`;
  const mat = paintMaterial({ ...opts, name: '晾着的布', sway: false, vert, body, tail }), prev = mat.onBeforeCompile, key = mat.customProgramCacheKey();
  mat.onBeforeCompile = s => { prev(s); s.vertexShader = s.vertexShader.replace('void main() {', fn + '\nvoid main() {'); }; mat.customProgramCacheKey = () => key + fn;
  const depth = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }), own = bindLight({});
  depth.onBeforeCompile = s => { Object.assign(s.uniforms, own); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${lightGLSL}\nattribute vec4 aAux;`).replace('void main() {', fn + '\nvoid main() {').replace('#include <begin_vertex>', `#include <begin_vertex>\n${clothBend}\ntransformed = position + cd;`); };
  depth.customProgramCacheKey = () => 'wb-cloth-depth' + fn; return { mat, depth };
}

// ---------------------------------------------------------------- 灯
// 每盏灯一个亮度 aLit（0–1），由 JS 算好：天黑自动亮，手动点过的以手动为准
// 共用灯火（wbLamps）会把灯近旁的东西乘亮。灯玻璃的颜色已经是最终亮度，灯架要留住深色剪影，所以两者在灯芯半米内都把那一乘除掉
const unlit = lightGLSL.includes('wbLampMul(') && lightGLSL.includes('wbLamps[6]') ? `float nl = 9.0; if (wbLampOn > .5) for (int i = 0; i < 6; i++) if (wbLamps[i].w > 0.0) nl = min(nl, distance(P, wbLamps[i].xyz)); if (nl < .6) c /= mix(vec3(1.0), wbLampMul(P), smoothstep(.60, .42, nl));` : '';
function litMaterial(opts) {
  const mat = paintMaterial({ ...opts, name: '灯玻璃', glow: 0, tail: `c = mix(c, vec3(1.0, .67, .27) * (tx.rgb * .40 + .76) , vLit); ${unlit}` }), prev = mat.onBeforeCompile, key = mat.customProgramCacheKey();
  mat.onBeforeCompile = s => { s.vertexShader = 'attribute float aLit; varying float vLit;\n' + s.vertexShader.replace('#include <begin_vertex>', 'vLit = aLit;\n#include <begin_vertex>'); s.fragmentShader = 'varying float vLit;\n' + s.fragmentShader; prev(s); };
  mat.customProgramCacheKey = () => key + 'lit'; return mat;
}
// 灯下的暖光：共用光照（ctx.addLamp）只照离主角最近的几盏，远处的灯在地上补一圈贴地薄光，走近时淡出；外加灯周围一小团光晕
function lampPools(ctx, lamps, brk) {
  const R = 4.6, NR = 7, NA = 22, n = lamps.length, P = [], Q = [], K = [], I = [];
  lamps.forEach((l, k) => {
    const b = P.length / 3; P.push(l.pos.x, l.pos.y, ctx.terrain.height(l.pos.x, l.pos.y) + .05); Q.push(0, 0); K.push(k);
    for (let i = 1; i <= NR; i++) for (let j = 0; j < NA; j++) { const r = R * i / NR, a = j / NA * Math.PI * 2, x = l.pos.x + r * Math.cos(a), y = l.pos.y + r * Math.sin(a); P.push(x, y, ctx.terrain.height(x, y) + .05 + .012 * i); Q.push(Math.cos(a) * i / NR, Math.sin(a) * i / NR); K.push(k); }
    for (let j = 0; j < NA; j++) I.push(b, b + 1 + j, b + 1 + (j + 1) % NA);
    for (let i = 0; i < NR - 1; i++) for (let j = 0; j < NA; j++) { const a = b + 1 + i * NA + j, c = b + 1 + i * NA + (j + 1) % NA; I.push(a, a + NA, c + NA, a, c + NA, c); }
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aQ', new THREE.Float32BufferAttribute(Q, 2)); g.setAttribute('aK', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); g.computeBoundingSphere();
  const lit = { value: new Float32Array(Math.max(n, 1)) };
  const mat = new THREE.ShaderMaterial({ name: '灯下暖光', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: bindLight({ wbLit: lit, wbBrk: { value: brk } }),
    vertexShader: `uniform float wbLit[${Math.max(n, 1)}]; attribute vec2 aQ; attribute float aK; varying vec2 vQ; varying vec3 vP; varying float vL; void main() { vQ = aQ; vP = position; vL = wbLit[int(aK + .5)]${ctx.addLamp ? ' * smoothstep(26.0, 52.0, distance(cameraPosition, position))' : ''}; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); if (vL < .004) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} uniform sampler2D wbBrk; varying vec2 vQ; varying vec3 vP; varying float vL;
      void main() { float b = texture2D(wbBrk, vP.xy * .42).r - .5, r = length(vQ) + b * .22;
        float k = smoothstep(1.0, .90, r) * .17 + smoothstep(.62, .52, r) * .20 + smoothstep(.30, .20, r) * .20;
        gl_FragColor = vec4(vec3(1.0, .60, .22) * k * vL * .55, 1.0);
        #include <colorspace_fragment>
      }` });
  const pool = new THREE.Mesh(g, mat); pool.name = '灯下暖光'; pool.renderOrder = 3;
  const hg = new THREE.InstancedBufferGeometry(), quad = new THREE.PlaneGeometry(2, 2); hg.index = quad.index; hg.setAttribute('position', quad.attributes.position); hg.instanceCount = n;
  hg.setAttribute('aAt', new THREE.InstancedBufferAttribute(new Float32Array(lamps.flatMap(l => l.pos.toArray())), 3)); hg.setAttribute('aK', new THREE.InstancedBufferAttribute(new Float32Array(lamps.map((l, i) => i)), 1));
  const halo = new THREE.Mesh(hg, new THREE.ShaderMaterial({ name: '灯晕', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: bindLight({ wbLit: lit }),
    vertexShader: `uniform float wbLit[${Math.max(n, 1)}]; attribute vec3 aAt; attribute float aK; varying vec2 vQ; varying vec3 vP; varying float vL; void main() { vQ = position.xy; vL = wbLit[int(aK + .5)]; vP = aAt; vec4 c = viewMatrix * vec4(aAt, 1.0); float hd = length(c.xyz); c.xy += position.xy * max(.95, hd * .0120); c.z += .2 + hd * .004; /* 远处也留一点亮，夜里飞回来认得出村子 */ gl_Position = projectionMatrix * c; if (vL < .004) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying float vL; void main() { float r = length(vQ); float k = (pow(max(1.0 - r, 0.0), 2.2) * .46 + smoothstep(.46, .40, r) * .05) * (.25 + .75 * smoothstep(.08, .30, r)); gl_FragColor = vec4(vec3(1.0, .62, .26) * k * vL, 1.0);
      #include <colorspace_fragment>
    }` })); halo.name = '灯晕'; halo.frustumCulled = false; halo.renderOrder = 4; if (ctx.NO_MIRROR !== undefined) { pool.layers.set(ctx.NO_MIRROR); }
  return { lit, meshes: [pool, halo] };
}

// ---------------------------------------------------------------- 主入口
export async function createProps(ctx, table) {
  const pack = await loadPack('props'), T = table || await fetch(new URL('./props.json', import.meta.url)).then(r => { if (!r.ok) throw new Error('摆放表 props.json：HTTP ' + r.status); return r.json(); });
  const group = new THREE.Group(); group.name = '村落小件'; ctx.scene.add(group);
  const kids = {}, own = (list, tag) => { const m = {}; for (const e of list) { const k = e.name.slice(tag.length).replace(/_\d+$/, ''); (m[k] ||= []).push(e); } return m; };
  for (const o of Object.values(pack.objects)) if (o.props.of) (kids[o.props.of] ||= []).push(o);
  const cols = own(pack.cols, 'COL_'), walks = own(pack.walks, 'WALK_'), marks = {}; for (const k of pack.marks) (marks[k.name.split('_').slice(2).join('_')] ||= []).push(k);
  // 铁件（灯架、提梁）换成自己的材质：贴着灯芯的部分保持深色
  if (unlit) for (const o of Object.values(pack.objects)) for (const p of o.parts) if (p.mat === 'MAT_Props_Metal') p.material = pack.metal ||= paintMaterial({ ...p.material.userData.paint, tail: unlit });
  const list = expand(ctx, T), at = {}, spinners = [], lamps = [], ticks = [], placed = [];
  const sound = (id, pos, gain = 1) => ctx.fx.emit('sound', { id, pos, gain }), addAct = o => ctx.interact.add(o);

  for (const it of list) {
    const obj = pack.objects[it.o]; if (!obj) { if (T.strict !== false) throw new Error('摆放表里的件不在资产包里：' + it.o); continue; }
    const m = stand(ctx, it), me = { it, m, parts: {}, w: (x, y, z) => V(x, y, z).applyMatrix4(m), yaw: it.yaw || 0 }; placed.push(me);
    if (obj.props.float) { const g = build(obj, { keep: false }); g.matrixAutoUpdate = false; g.matrix.copy(m); group.add(g); me.body = g; } else (at[it.o] ||= []).push(m);
    for (const c of kids[it.o] || []) {
      const cm = m.clone().multiply(c.matrix), p = c.props;
      if (p.spin) spinners.push({ o: c, m: cm, a: spinners.length * 1.7, v: 0, pos: V().setFromMatrixPosition(cm), face: V(0, -1, 0).transformDirection(cm) });
      else if (p.lit) { const k = (marks[it.o] || []).find(e => e.kind === 'lantern'); const l = { o: c, it, m: cm, pos: me.w(...k.p), hand: 0, k: 0, seed: lamps.length * 2.4 }; lamps.push(l); me.lamp = l; ctx.addLamp?.({ pos: l.pos, reach: 7.5, level: () => l.k * .95 }); }
      else if (p.cloth) for (const part of c.parts) { const { mat, depth } = clothMaterials(part.material.userData.paint, p), x = new THREE.Mesh(part.geometry, mat); x.name = c.name; x.castShadow = true; x.customDepthMaterial = depth; x.matrixAutoUpdate = false; x.matrix.copy(cm); x.frustumCulled = false; group.add(x); }
      else { const g = build(c); g.userData.home = { p: g.position.clone(), q: g.quaternion.clone() }; const w = new THREE.Group(); w.name = it.o + '/' + c.name; w.matrixAutoUpdate = false; w.matrix.copy(m); w.add(g); (me.body || group).add(me.body ? g : w); me.parts[c.name] = g; if (p.vane) ticks.push(vaneTick(me, g)); if (p.board !== undefined && it.boards) { const b = it.boards[p.board]; g.rotation.z = Math.atan2(b[1] - it.y, b[0] - it.x) - me.yaw; } }
    }
    const s = it.s || 1;
    for (const c of cols[it.o] || []) { const p = me.w(...c.c); ctx.colliders.addBox({ c: p.toArray(), h: c.h.map((v, i) => v * s * (i ? 1 : it.sx || 1)), yaw: c.yaw + me.yaw }); }
    for (const w of walks[it.o] || []) { const tri = []; for (let i = 0; i < w.tri.length; i += 3) tri.push(...me.w(w.tri[i], w.tri[i + 1], w.tri[i + 2]).toArray()); ctx.colliders.addWalk({ tri }); }
    for (const k of marks[it.o] || []) { const f = ACTS[k.kind]; if (f) { const u = f({ ctx, me, it, k, pos: me.w(...k.p), yaw: me.yaw + k.yaw, sound, addAct, T, ticks }); if (u) ticks.push(u); } }
    if (me.body && obj.props.float) ticks.push(floatTick(me));
  }

  // 静物：重复的用实例，零散的并进方格。小件离得够远（投到屏幕不足三四个像素）就不画，按个头分三档
  const cells = {}, far = [], sizeOf = {}, RANGE = [230, 520, Infinity], CAST = [55, 90, 170];
  // 离水面远的件不进倒影：八个方向、几档距离探一圈，都没有水就算远
  const byWater = (x, y, r) => { for (const d of [0, 14, 28, 42]) for (let a = 0; a < 6.28; a += .785) if (ctx.terrain.water(x + Math.cos(a) * (d + r), y + Math.sin(a) * (d + r)) > ctx.terrain.NONE / 2) return true; return false; };
  for (const n of Object.keys(at)) { const b = new THREE.Box3(); for (const p of pack.objects[n].parts) b.union(p.geometry.boundingBox); const d = b.getSize(V()).length(); sizeOf[n] = d < .9 ? 0 : d < 2 ? 1 : 2; }
  const addStatic = (x, c) => { x.castShadow = true; x.userData.still = true; group.add(x); const b = x.boundingSphere || x.geometry.boundingSphere; far.push({ x, at: b.center.clone(), d: RANGE[c] + b.radius, s: CAST[c] + b.radius }); if (ctx.NO_MIRROR !== undefined && !byWater(b.center.x, b.center.y, b.radius)) { x.layers.set(ctx.NO_MIRROR); x.layers.enable(ctx.POOL_MIRROR); } };
  for (const [name, ms] of Object.entries(at)) {
    const c = sizeOf[name];
    if (ms.length >= 4) {
      // 大范围重复的件再按方格拆开，离开视野的那一半不用画
      const by = {}; for (const m of ms) { const e = m.elements; (by[Math.floor(e[12] / CELL / 2) + ',' + Math.floor(e[13] / CELL / 2)] ||= []).push(m); }
      const groups = ms.length > 24 ? Object.values(by) : [ms];
      for (const g of groups) for (const p of pack.objects[name].parts) { const x = new THREE.InstancedMesh(p.geometry, p.material, g.length); g.forEach((m, i) => x.setMatrixAt(i, m)); x.name = name + '×' + g.length; x.computeBoundingSphere(); addStatic(x, c); }
    } else for (const m of ms) for (const p of pack.objects[name].parts) { const e = m.elements; (cells[Math.floor(e[12] / CELL) + ',' + Math.floor(e[13] / CELL) + '|' + c + '|' + p.mat] ||= []).push({ g: p.geometry, m, mat: p.material, c }); }
  }
  for (const [k, l] of Object.entries(cells)) { const x = new THREE.Mesh(mergeParts(l, k), l[0].mat); x.name = '小件 ' + k; addStatic(x, l[0].c); }

  // 转动件（纸风车）：每种一个实例网格，逐帧改矩阵
  const spinSets = []; for (const s of spinners) { let e = spinSets.find(z => z.o === s.o); if (!e) spinSets.push(e = { o: s.o, list: [], meshes: [] }); e.list.push(s); }
  for (const e of spinSets) for (const p of e.o.parts) { const x = new THREE.InstancedMesh(p.geometry, p.material, e.list.length); x.name = e.o.name; x.castShadow = true; x.frustumCulled = false; group.add(x); e.meshes.push(x); }
  const mR = new THREE.Matrix4(), mX = new THREE.Matrix4(), AX = { x: 'makeRotationX', y: 'makeRotationY', z: 'makeRotationZ' };
  const gust = (x, y, t) => { const d = wind.dir.value, a = x * d.x + y * d.y, c = -x * d.y + y * d.x; return .5 + .5 * Math.sin(a * .045 - t * .9 + Math.sin(c * .031 + t * .13) * 1.7 + Math.sin(a * .011 + c * .017) * 2.3); };   // 与 wind.js 的 wbGust 同一式
  const spin = (dt, t) => { for (const e of spinSets) { e.list.forEach((s, i) => { const p = s.o.props, go = p.wind ? (.12 + .88 * gust(s.pos.x, s.pos.y, t)) * Math.max(.25, Math.abs(s.face.x * wind.dir.value.x + s.face.y * wind.dir.value.y)) * wind.power.value : 1; s.v += (p.spin * go - s.v) * Math.min(1, dt * 1.8); s.a += s.v * dt; mX.multiplyMatrices(s.m, mR[AX[p.axis || 'y']](s.a)); for (const x of e.meshes) x.setMatrixAt(i, mX); }); for (const x of e.meshes) x.instanceMatrix.needsUpdate = true; } };

  // 灯
  if (lamps.length) {
    const glass = []; let mat = null;
    for (const o of new Set(lamps.map(l => l.o))) {
      const own = lamps.filter(l => l.o === o), g = o.parts[0].geometry.clone(), a = new THREE.InstancedBufferAttribute(new Float32Array(own.length), 1), x = new THREE.InstancedMesh(g, mat ||= litMaterial(o.parts[0].material.userData.paint), own.length);
      g.setAttribute('aLit', a); own.forEach((l, i) => { x.setMatrixAt(i, l.m); l.show = v => { a.array[i] = v; }; }); x.name = o.name; x.castShadow = false; x.computeBoundingSphere(); group.add(x); glass.push(a);
    }
    const P = lampPools(ctx, lamps, pack.materials.MAT_Props_Stone.userData.uniforms.wbBrk.value); group.add(...P.meshes);
    ticks.push((dt, t) => { const night = light.wbNight.value; let hot = false; lamps.forEach((l, i) => { const want = l.hand > 0 ? 1 : l.hand < 0 ? 0 : ease(clamp((night - .04) / .24, 0, 1)); l.k += (want - l.k) * Math.min(1, dt * 3.2 + (dt === 0 ? 1 : 0)); const f = l.k * (.94 + .06 * Math.sin(t * 7.1 + l.seed) * Math.sin(t * 3.3 + l.seed * 2)); l.show(f); P.lit.value[i] = f * (.35 + .65 * Math.max(night, .15)); hot ||= f > .004; }); for (const a of glass) a.needsUpdate = true; for (const m of P.meshes) m.visible = hot; });
  }
  const update = (dt, t) => { spin(dt, t); for (const u of ticks) u(dt, t); const eye = ctx.camera.position; for (const f of far) { const q = f.at.distanceToSquared(eye); f.x.visible = q < f.d * f.d; f.x.castShadow = q < f.s * f.s; } };
  update(0, wind.time.value);
  return { group, update, placed, lamps, table: T, marks: groundMarks(T) };
}

// ---------------------------------------------------------------- 会动的
// 风向标：指着来风方向，跟阵风左右摆
function vaneTick(me, g) { let a = 0, v = 0; return (dt, t) => { const w = wind.dir.value, want = Math.atan2(w.y, w.x) - me.yaw + (Math.sin(t * .83) * .22 + Math.sin(t * 2.1 + 1) * .10); if (!dt) a = want; v += ((want - a) * 6 - v * 1.6) * dt; a += v * dt; g.rotation.z = a; }; }
// 小船：随水起伏、左右轻晃，缆绳长度以内前后漂一点；人坐上去时压低一些
function floatTick(me) {
  const base = me.m.clone(), p = V(), q = new THREE.Quaternion(), s = V(), e = new THREE.Euler(), d = new THREE.Matrix4(); me.load = 0; me.dip = 0;
  return (dt, t) => { me.dip += (me.load - me.dip) * Math.min(1, dt * 2); e.set(Math.sin(t * .9) * .016 + Math.sin(t * 1.7 + 1) * .006, Math.sin(t * 1.15 + .6) * .045 + me.dip * .03 * Math.sin(t * 2.2), Math.sin(t * .31) * .05); d.compose(p.set(Math.sin(t * .37) * .05, Math.sin(t * .29 + 1) * .10, Math.sin(t * 1.05) * .024 - me.dip * .025), q.setFromEuler(e), s.set(1, 1, 1)); me.body.matrix.multiplyMatrices(base, d); me.body.matrixWorldNeedsUpdate = true; };
}

// ---------------------------------------------------------------- 互动（按标记类别）
const pick = (a, s) => a[s.i = ((s.i ?? Math.floor(Math.random() * a.length)) + 1 + Math.floor(Math.random() * (a.length - 1))) % a.length];   // 不连着抽到同一条
// 坐：主角脚底放在座面下 high 米处，yaw 是面朝的方向角（与 village.js 一致）
const HIGH = .42, sitDown = (ctx, hero, pos, yaw, high = HIGH) => { const p = pos.clone(); p.z -= high; const face = yaw - Math.PI / 2; hero?.sit ? hero.sit(p, face) : ctx.sit?.({ pos: p, yaw: face }); }, standing = ctx => !ctx.hero || ctx.hero.state === 'ground' || ctx.hero.state === 'idle';
const ACTS = {
  // 打水：放桶（越放越快）→ 入水 → 摇上来 → 晃两下
  well({ ctx, me, pos, sound, addAct, T }) {
    const b = me.parts.BUCKET, r = me.parts.WELL_ROPE, d = me.parts.WELL_DRUM; if (!b || !r || !d) return null;
    const z0 = b.position.z, top = r.position.z, rest = top - z0, DOWN = 1.35, R = .1; let t = -1, wet = false; r.scale.z = rest;
    addAct({ label: '打水', pos, radius: 1.7, when: () => t < 0, action: hero => { t = 0; wet = false; hero?.act?.('push', 1.4, pos); sound('door', pos, .5); } });
    return dt => {
      if (t < 0) return; t += dt; const a = clamp(t / 1.5, 0, 1), c = clamp((t - 2.2) / 2.6, 0, 1), k = a * a * (1 - ease(c)), sw = t > 4.8 ? Math.sin((t - 4.8) * 7) * Math.exp(-(t - 4.8) * 2.2) * .10 : 0;
      b.position.z = z0 - DOWN * k; r.scale.z = rest + DOWN * k; d.rotation.x = DOWN * k / R; b.rotation.x = sw; r.rotation.x = sw * .4;
      if (!wet && a >= .93) { wet = true; const p = me.w(0, 0, .2); ctx.fx.emit('splash', { pos: p, v: 2.2 }); }
      if (t > 7) { t = -1; b.rotation.x = r.rotation.x = 0; sound('water', pos, .6); if (T.say?.well) ctx.say?.(T.say.well); }
    };
  },
  // 敲钟：阻尼摆
  bell({ ctx, me, pos, sound, addAct }) {
    const b = me.parts.BELL; if (!b) return null; let a = 0, v = 0, cool = 0; const from = V().setFromMatrixPosition(me.m);
    addAct({ label: '敲钟', pos, radius: 1.9, when: () => cool <= 0, action: hero => { const s = hero?.pos ? Math.sign((hero.pos.x - from.x) * -Math.sin(me.yaw) + (hero.pos.y - from.y) * Math.cos(me.yaw)) || 1 : 1; v = 4.2 * s; cool = 1.1; hero?.act?.('ring', 1.1, pos); sound('bell', me.w(0, 0, 2), 1); } });
    return dt => { cool -= dt; const h = Math.min(dt, .033); v += (-a * 21 - v * .55) * h; a = clamp(a + v * h, -.95, .95); b.rotation.x = a; };
  },
  gate({ ctx, me, k, pos, sound, addAct, it }) {
    const d = Object.entries(me.parts).find(([n]) => n.startsWith('DOOR_'))?.[1]; if (!d) return null; const full = d.userData.props.open || 1.6; let open = it.open ? 1 : 0, a = open;
    const block = ctx.colliders.addBox({ c: me.w(0, 0, .6).toArray(), h: [1.0, .06, .55], yaw: me.yaw }); if (block) block.enabled = !open;
    addAct({ label: () => open ? '关上栅门' : '推开栅门', pos, radius: 1.9, action: hero => { open = 1 - open; hero?.act?.('push', .9, pos); sound('door', pos, .8); } });
    return dt => { a += (open - a) * Math.min(1, dt * 3.4); d.rotation.z = full * ease(clamp(a, 0, 1)); if (block) block.enabled = a < .5; };
  },
  seat({ ctx, k, pos, yaw, addAct }) { addAct({ label: k.props.label || '坐下', pos, radius: 1.4, when: () => standing(ctx), action: hero => sitDown(ctx, hero, pos, yaw, k.props.high) }); },
  // 坐船：人坐在船上时，每帧把主角跟着船身一起放
  boat({ ctx, me, k, pos, yaw, addAct }) {
    const at = pos.clone(), local = V(...k.p); let aboard = false;
    addAct({ label: '坐船', pos: at, radius: 2.4, when: () => standing(ctx), action: hero => { sitDown(ctx, hero, at, yaw); aboard = true; me.load = 1; } });
    return () => { at.copy(local).applyMatrix4(me.body.matrix); if (!aboard) return; if (ctx.hero?.state !== 'sit') { aboard = false; me.load = 0; return; } ctx.hero.pos.set(at.x, at.y, at.z - HIGH); };
  },
  lantern({ me, pos, sound, addAct }) { const p = pos.clone(); p.z -= 1; addAct({ label: () => me.lamp.k > .5 ? '熄灯' : '点灯', pos: p, radius: 1.8, action: hero => { me.lamp.hand = me.lamp.k > .5 ? -1 : 1; hero?.act?.('push', .6, pos); sound('lamp', pos, .8); } }); },
  sign({ ctx, it, pos, addAct, T }) { const say = it.say || T.say?.sign; if (say) addAct({ label: '看路牌', pos, radius: 2.1, when: () => !!ctx.say, action: () => ctx.say(say) }); },
  mail({ ctx, me, pos, sound, addAct, T }) {
    const d = me.parts.DOOR_mail, s = {}, notes = T.notes || T.letters; let t = -1, a = 0; if (!notes?.length) return null; me.flap = v => { t = v ? 0 : -1; }; // 主屋那只由 story.js 接管，letters 是它的；别家信箱里放 notes
    addAct({ label: '看信', pos, radius: 1.6, when: () => t < 0, action: () => { t = 0; sound('paper', pos, .7); ctx.say?.(pick(notes, s)); } });
    return dt => { if (t >= 0 && (t += dt) > 3.2) t = -1; const w = t >= 0 && t < 2.6 ? 1 : 0; a += (w - a) * Math.min(1, dt * 5); if (d) d.rotation.x = a * (d.userData.props.open || 1.3); };
  },
};

// ---------------------------------------------------------------- 测试台
// only=WELL,LAMP 只看几件（一排排摆开）；all=1 按摆放表在平地上展开；land=1 用真实地形
export async function bench(ctx) {
  const q = ctx.params, only = (q.get('only') || '').split(',').filter(Boolean); ctx.site ||= { paths: [], buildings: [], cherries: [] };
  if (q.get('all') === '1') { ctx.flat = q.get('land') !== '1'; if (!ctx.flat) await realGround(ctx); const p = await createProps(ctx); globalThis.__props = p; return p; }
  const pack = await loadPack('props'), items = []; let x = 0, y = 0, deep = 0;
  for (const o of Object.values(pack.objects)) {
    if (o.props.of || (only.length && !only.some(n => o.name.startsWith(n)))) continue;
    const b = new THREE.Box3(); for (const p of o.parts) b.union(p.geometry.boundingBox); const w = b.max.x - b.min.x + .9, d = b.max.y - b.min.y;
    if (x + w > (+q.get('wide') || 22)) { x = 0; y += deep + 1.8; deep = 0; }
    items.push({ o: o.name, x: x + w / 2 - (b.min.x + b.max.x) / 2, y, deg: +(q.get('deg') || 0) }); x += w; deep = Math.max(deep, d);
  }
  ctx.flat = true; const cx = (Math.max(...items.map(i => i.x)) + Math.min(...items.map(i => i.x))) / 2; for (const i of items) i.x -= cx;
  const p = await createProps(ctx, { items }); globalThis.__props = p; return p;
}
// 真实地形：读 M1 地形网格，铺一块测试草地，看贴坡和悬空
async function realGround(ctx) {
  const [{ loadWorld }, { buildTerrain }] = await Promise.all([import('../world.js'), import('../terrain.js')]), world = await loadWorld(new THREE.Scene(), {}); world.updateMatrixWorld(true);
  ctx.terrain = buildTerrain(world, world.userData.textures.TEX_Terrain_Core.image); ctx.scene.children.filter(c => c.name === '测试台地面').forEach(c => { c.visible = false; });
  const N = 340, S = 1.5, g = new THREE.PlaneGeometry(N * S, N * S, N, N), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) - 40, y = p.getY(i); p.setXYZ(i, x, y, ctx.terrain.height(x, y)); } g.computeVertexNormals();
  g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(p.count * 4).fill(128), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(p.count * 4), 4, true));
  const m = new THREE.Mesh(g, paintMaterial({ name: '测试草坡', tex: 'TEX_M4_StageGrass', span: 9, box: true })); ctx.scene.add(m);
  const pts = []; for (const r of ctx.site.paths) for (let i = 0; i + 1 < r.p.length; i++) { const [ax, ay] = r.p[i], [bx, by] = r.p[i + 1], D = Math.hypot(bx - ax, by - ay), nx = -(by - ay) / D * r.w / 2, ny = (bx - ax) / D * r.w / 2; for (let d = 0; d < D; d += 1) { const e = Math.min(D, d + 1), a = d / D, b = e / D, c = [[ax + (bx - ax) * a + nx, ay + (by - ay) * a + ny], [ax + (bx - ax) * a - nx, ay + (by - ay) * a - ny], [ax + (bx - ax) * b - nx, ay + (by - ay) * b - ny], [ax + (bx - ax) * b + nx, ay + (by - ay) * b + ny]].map(([x, y]) => [x, y, ctx.terrain.height(x, y) + .06]); pts.push(...c[0], ...c[1], ...c[2], ...c[0], ...c[2], ...c[3]); } }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); ctx.scene.add(new THREE.Mesh(pg, new THREE.MeshBasicMaterial({ color: '#B98F5C', side: THREE.DoubleSide })));
  const dummy = new THREE.MeshBasicMaterial({ color: '#D8B880' }); for (const b of ctx.site.buildings) { const x = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.d, 3.2), dummy); x.position.set(b.x, b.y, b.z + 1.6); x.rotation.z = b.yaw; ctx.scene.add(x); }
  const pink = new THREE.MeshBasicMaterial({ color: '#F0B7C6', transparent: true, opacity: .5 }); for (const c of ctx.site.cherries) { const x = new THREE.Mesh(new THREE.CylinderGeometry(.35, .5, 4, 8), pink); x.rotation.x = Math.PI / 2; x.position.set(c.x, c.y, c.z + 2); ctx.scene.add(x); }
  const wm = new THREE.Mesh(new THREE.PlaneGeometry(40, 60), new THREE.MeshBasicMaterial({ color: '#52A6CC' })); wm.position.set(ctx.site.pier.x + 14, ctx.site.pier.y, ctx.site.pier.water); ctx.scene.add(wm);
}
