import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { tile } from './paint.js';

// 瀑布的水帘和落脚处的水花，白丝瀑布（sights.js）和白银瀑布（ginzan.js）共用。
// 一条水帘是一条带子：从上往下一排排的点。aS = 横向位置（-1 到 1）、这一处多宽（米）、摔碎的程度（0–1，坎上和脚下最白）、种子。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp;
const NOISE = `float fH(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
  float fN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fH(i), fH(i + vec2(1.0, 0.0)), f.x), mix(fH(i + vec2(0.0, 1.0)), fH(i + vec2(1.0, 1.0)), f.x), f.y); }`;

let sheet = null, spray = null;
// 水往下越落越快：图案按下落的时间铺，不按米铺，笔触就自然越往下拉得越长
export const fallMaterial = () => sheet ||= new THREE.ShaderMaterial({ name: '瀑布', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbDab: { value: tile('TEX_M4_Stonehouse_Water_brk.jpg', false) } }),
  vertexShader: 'attribute vec4 aS; varying vec2 vU; varying vec4 vS; varying vec3 vP; void main() { vU = uv; vS = aS; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: `${lightGLSL} ${NOISE}
    uniform sampler2D wbDab; varying vec2 vU; varying vec4 vS; varying vec3 vP;
    void main() {
      float t = wbTime, x = vU.x, v = vU.y, d = distance(cameraPosition, vP), f = sqrt(v * .204 + .03) - t * .72, fine = 1.0 - smoothstep(18.0, 60.0, d); // 远了细丝并成一片，不闪
      float drift = (fN(vec2(v * .5 + vS.w, vS.w * 3.1)) - .5) * .10;
      float big = fN(vec2((x + drift) * 5.2 + vS.w * 7.0, f * 2.4)), mid = fN(vec2((x + drift) * 13.0 + vS.w * 3.0, f * 4.2 + 5.0)), thin = fN(vec2((x + drift) * 34.0 - vS.w, f * 6.5 + 9.0)), dab = texture2D(wbDab, vec2(x * .9 + vS.w, f * .9)).r;
      float k = big * .42 + mix(.5, mid, .45 + .55 * fine) * .34 + mix(.5, thin, fine) * .14 + dab * .10; k = clamp((k - .5) * 1.75 + .46, 0.0, 1.0) + vS.z * .16;
      float e = 1.0 - abs(vS.x), soft = clamp(.10 / max(vS.y, .08), .16, .85), side = smoothstep(0.0, soft, e + (k - .56) * soft * 1.7); // 边上毛开十来厘米，窄的几乎整条都是毛边
      float lip = smoothstep(0.0, .45, v + e * .22 - .10 + (k - .5) * .25), gap = smoothstep(.20, .44, k + e * .08 - .08 * smoothstep(3.0, 12.0, v)); // 出水口是圆的；越往下越散，漏出后面的岩壁
      float a = side * lip * mix(.10, .93, gap); if (a < .012) discard;
      vec3 N = vec3(0.0, 0.0, 1.0); float vis = wbVis(vP, N);
      vec3 c = mix(vec3(.38, .57, .65), vec3(.70, .84, .88), smoothstep(.26, .36, k)); c = mix(c, vec3(.87, .94, .96), smoothstep(.50, .57, k)); c = mix(c, vec3(1.0), smoothstep(.72, .78, k)); c = mix(c * vec3(.80, .90, .95), c, smoothstep(.0, .55, e + (k - .5) * .6)) * .93; // 四档平涂，两边略转暗，看得出是一股圆的水
      c *= mix(wbShade * 1.7, wbLight, .38 + .62 * vis);
      gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a);
      #include <colorspace_fragment>
    }` });
export const sprayMaterial = () => spray ||= new THREE.ShaderMaterial({ name: '瀑布水花', transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: bindLight({}),
  vertexShader: 'attribute vec3 aS; varying vec2 vQ; varying vec3 vS, vP; void main() { vQ = uv; vS = aS; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: `${lightGLSL} ${NOISE}
    varying vec2 vQ; varying vec3 vS, vP;
    void main() {
      float r = length(vQ), t = wbTime * .55 + vS.x; if (r > 1.0) discard; vec2 w = vP.xy;
      float n = fN(w * 5.5 + vec2(t * .9, -t)) * .6 + fN(w * 13.0 - vec2(t, t * .7)) * .4, ring = fract(r * 2.1 - t * .8 + (n - .5) * .55); // 中间翻着白沫，外面一圈圈推开、碎掉
      float foam = smoothstep(.62, .20, r + (n - .5) * .75), wave = smoothstep(.70, .80, ring) * smoothstep(1.0, .55, r) * smoothstep(.40, .56, n);
      float a = max(foam * .92, wave * .62) * smoothstep(1.0, .8, r); if (a < .02) discard;
      vec3 c = mix(vec3(.74, .87, .90), vec3(1.0), smoothstep(.42, .50, n)) * mix(wbShade * 1.7, wbLight, .38 + .62 * wbVis(vP, vec3(0.0, 0.0, 1.0)));
      gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a);
      #include <colorspace_fragment>
    }` });

// 一条带子。rows：从上到下，每排若干个等距的点 { v: 离出水口多少米, p: [Vector3…], foam: 0–1 }；竖向插成平滑曲线
export function ribbon(list) {
  const P = [], U = [], S = [], I = [];
  for (const { rows, seed = 0, u0 = seed * 5 } of list) {
    const n = rows.length, m = rows[0].p.length, at = P.length / 3, cut = 3, cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t), R = i => rows[clamp(i, 0, n - 1)]; let count = 0;
    for (let j = 0; j < n - 1; j++) for (let q = 0; q < (j === n - 2 ? cut + 1 : cut); q++) {
      const t = q / cut, a = R(j - 1), b = R(j), c = R(j + 1), d = R(j + 2), v = b.v + (c.v - b.v) * t, foam = (b.foam || 0) + ((c.foam || 0) - (b.foam || 0)) * t, row = []; count++;
      for (let i = 0; i < m; i++) row.push(['x', 'y', 'z'].map(k => cr(a.p[i][k], b.p[i][k], c.p[i][k], d.p[i][k], t)));
      const wide = Math.hypot(...row[0].map((q, k) => q - row[m - 1][k])); row.forEach((q, i) => { const s = m > 1 ? i / (m - 1) * 2 - 1 : 0; P.push(...q); U.push(u0 + s * wide / 2, v); S.push(s, wide, foam, seed); });
    }
    for (let j = 0; j < count - 1; j++) for (let i = 0; i < m - 1; i++) { const o = at + j * m + i; I.push(o, o + 1, o + m + 1, o, o + m + 1, o + m); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 4)); g.setIndex(I); g.computeBoundingSphere(); return g;
}

// 资产包里的 FALL_ 网格 → 带子。包里每条水帘是规整的格子（u 横向、v 从出水口往下，都按米），按相连的面分成一条条，再按 v 分排、按 u 排序
export function sheets(geometry) {
  const p = geometry.attributes.position, uv = geometry.attributes.uv, ix = geometry.index.array, up = Int32Array.from({ length: p.count }, (_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < ix.length; i += 3) { up[root(ix[i])] = root(ix[i + 1]); up[root(ix[i + 1])] = root(ix[i + 2]); }
  const by = new Map(), feet = [], list = []; for (let i = 0; i < p.count; i++) { const r = root(i); by.has(r) ? by.get(r).push(i) : by.set(r, [i]); }
  for (const own of by.values()) {
    const rows = []; for (const i of own.sort((a, b) => uv.getY(a) - uv.getY(b) || uv.getX(a) - uv.getX(b))) { const v = uv.getY(i), last = rows.at(-1); if (last && Math.abs(last.v - v) < .05) last.ids.push(i); else rows.push({ v, ids: [i] }); }
    const m = Math.max(...rows.map(r => r.ids.length)), seen = rows.map(r => { const ids = r.ids.sort((a, b) => uv.getX(a) - uv.getX(b)).filter((q, k, all) => !k || uv.getX(q) - uv.getX(all[k - 1]) > .004); return { v: r.v, p: ids.map(i => V(p.getX(i), p.getY(i), p.getZ(i))) }; }).filter(r => r.p.length === m || m === 1); if (seen.length < 2 || m < 2) continue;
    const end = seen.at(-1).v, z0 = seen.at(-1).p[0].z; for (const r of seen) r.foam = Math.max(0, 1 - (r.p[0].z - z0) / 1.8); // 快落地时摔成白沫
    const seed = (Math.abs(Math.sin(seen[0].p[0].x * 12.9 + seen[0].p[0].y * 7.3)) * 43.7) % 1; list.push({ rows: seen, seed, u0: uv.getX(own[0]) }); const f = seen.at(-1).p, a = f[0], b = f.at(-1); feet.push({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2, w: a.distanceTo(b), h: end });
  }
  return { geometry: ribbon(list), feet };
}

// 水花：每个落水点一片贴着水面的圆，翻白沫、推波纹。feet：{ x, y, z, w, h }
export function splashes(feet, layer) {
  const P = [], U = [], S = [], I = [], n = 14; feet.forEach((f, k) => { const o = P.length / 3, r = .42 + f.w * .62 + Math.min(f.h, 20) * .022; P.push(f.x, f.y, f.z); U.push(0, 0); S.push(k * 1.37 % 7, r, 0); for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; P.push(f.x + Math.cos(a) * r, f.y + Math.sin(a) * r, f.z); U.push(Math.cos(a), Math.sin(a)); S.push(k * 1.37 % 7, r, 0); I.push(o, o + 1 + i, o + 1 + (i + 1) % n); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 3)); g.setIndex(I); g.computeBoundingSphere(); const m = new THREE.Mesh(g, sprayMaterial()); m.name = '瀑布水花'; m.renderOrder = 5; m.layers.set(layer); return m;
}
