import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { tile } from './paint.js';

// 瀑布的水帘和落脚处的水花，白丝瀑布（sights.js）和白银瀑布（ginzan.js）共用。
// 一条水帘是一条带子：从上往下一排排的点。aS = 横向位置（-1 到 1）、这一处多宽（米）、摔碎的程度（0–1，坎上和脚下最白）、种子。
// aK = 画法、浓淡（0–1）、断续（0–1）、这条带子多长（米）。画法：0 一整幅平涂的水帘（白银瀑布）；1 一层水丝：许多根极细的、直着落的丝，合起来是半透明的纱，断续写 0 就是当中有实心水股的一缕；2 散开的雾纱，断续写 1 就是瀑脚翻起来的白沫；3 又厚又急的主瀑；4 平着流的急流白沫。
// 资产包用顶点色带过来：红 = .6 + .1 × 画法，绿 = 浓淡，蓝 = 断续；没写的（白色，红 .5）就是画法 0。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp;
const NOISE = `float fH(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
  float fN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fH(i), fH(i + vec2(1.0, 0.0)), f.x), mix(fH(i + vec2(0.0, 1.0)), fH(i + vec2(1.0, 1.0)), f.x), f.y); }`;

// 1–4 四种画法，返回没上光的颜色和不透明度。fine：近处一根根水丝，远了并成一片，不闪
// 水丝：横着每米分 F 格，一格一根，位置、粗细、从哪儿开始各不相同；比一个像素还细时不再变窄、改成整体变淡，再远就并成一片，不走样
const STREAM = `float fpx = .01;
    float strands(float x, float v, float q, float f, float F, float seed, float fat, float cut, float rim) { // rim：离整幅外沿多近（1 就在边上），越靠边丝越稀、起得越低
      float c = x * F, id = floor(c), r1 = fH(vec2(id + 3.7, seed * 91.0 + F)), r2 = fH(vec2(id - 8.1, seed * 57.0 + F)), r3 = fH(vec2(id + 21.3, seed * 33.0 + F)), r4 = fH(vec2(id + 40.9, seed * 71.0 + F)), aa = fpx * F, keep = smoothstep(rim * 1.12 - .16, rim * 1.12 + .04, r4);
      float hw = mix(.045, .20, r3 * r3) * fat * (1.0 + .5 * q), W = max(hw, aa * .8), d = abs(c - id - .5 - (r1 - .5) * .44), line = (1.0 - smoothstep(W * .30, W + aa * .4, d)) * min(1.0, hw / W);
      float beat = fN(vec2(id * 5.3 + seed * 17.0, f * 2.3 + r1 * 9.0)), on = mix(1.0, smoothstep(cut * .55, cut * .55 + .35, beat + .18), .75) * keep * smoothstep(0.0, .6, v - r2 * r2 * 2.6 - rim * r1 * 4.0);
      return mix(line, hw * 1.3, smoothstep(.35, .95, aa)) * on; // 一根不到两个像素宽了：换成平均值
    }
    vec4 stream() {
      float t = wbTime, x = vU.x, v = vU.y, s = abs(vS.x), w = max(vS.y, .02), seed = vS.w, d = distance(cameraPosition, vP), near = 1.0 - smoothstep(5.0, 16.0, d), fine = 1.0 - smoothstep(18.0, 60.0, d), left = vK.w - v;
      float f = sqrt(v * .204 + .03) - t * .72, sway = (fN(vec2(v * .7 + seed * 9.0, seed * 31.0)) - .5) * .05;
      vec3 deep = vec3(.34, .52, .58), pale = vec3(.72, .86, .89), foam = vec3(.93, .97, .98); vec3 c; float a;
      if (vK.x < 1.5) { // 水丝。零星几根碰着石头，短促地错开几厘米，错完照旧直着落
        float q = clamp(v / max(vK.w, .5), 0.0, 1.0), h1 = vK.w * (.08 + .8 * fN(vec2(x * 3.1, seed * 9.0))), g1 = smoothstep(.52, .80, fN(vec2(x * 4.3 + 7.0, seed * 5.0))), rim = smoothstep(.22, 1.0, s + (fN(vec2(x * 1.3 + seed * 3.0, 2.0)) - .5) * .5);
        float X = x + g1 * (fN(vec2(x * 2.3 + seed * 11.0, 1.0)) - .5) * .12 * smoothstep(h1, h1 + .14, v), fat = mix(.7, 1.45, vK.y), solid = 1.0 - smoothstep(0.0, .12, vK.z);
        float n1 = strands(X, v, q, f, 5.0, seed, fat, vK.z, rim), n2 = strands(X + .07, v, q, f * 1.1, 13.0, seed + .31, fat, vK.z, rim), n3 = strands(X + .03, v, q, f * 1.2, 31.0, seed + .67, fat, vK.z * .8, rim);
        float film = fN(vec2(X * 2.4 + seed * 19.0, f * 1.3)) * .6 + fN(vec2(X * 8.0 - seed * 5.0, f * 2.4)) * .4, net = 1.0 - (1.0 - n1 * .92) * (1.0 - n2 * .74) * (1.0 - n3 * .50);
        float edge = 1.0 - smoothstep(.55, 1.0, s), core = solid * (1.0 - smoothstep(.05, .80, s + (fN(vec2(vS.x * 2.6 + seed * 23.0, f * 2.0)) - .5) * .55)) * mix(.62, .96, fN(vec2(X * 16.0, f * 2.8))) * smoothstep(0.0, 1.0, v + .15 - s * .55);
        float mist = smoothstep(.10, .85, film) * mix(.07, .62, q * q) * mix(.45, 1.0, vK.y) * smoothstep(0.0, 1.0, v) * (1.0 - smoothstep(.1, .95, s)); // 越往下散得越开
        net *= mix(1.0, .50, q * q); a = 1.0 - (1.0 - net * mix(.62, .95, vK.y)) * (1.0 - mist) * (1.0 - core); a *= edge * smoothstep(0.0, .35, v + .08) * smoothstep(.4, 1.8, w / fpx);
        float hot = max(max(n1, n2 * .85), core); c = mix(mix(deep, pale, .55 + .45 * q), pale, smoothstep(.05, .30, hot)); c = mix(c, foam, smoothstep(.30, .75, hot + .25 * vS.z)); }
      else if (vK.x < 2.5 && vK.z > .9) { // 主瀑脚下翻起来的白沫：一团团往上涌，上缘和两边散开
        float q = clamp(v / max(vK.w, .5), 0.0, 1.0), n = fN(vec2(x * .85 + seed * 9.0, v * .95 + t * .42)) * .56 + fN(vec2(x * 2.3 - seed * 4.0, v * 2.5 + t * 1.0)) * .30 + fN(vec2(x * 6.5, v * 6.5 + t * 1.9)) * .14, rise = q * 1.30 - s * s * .75 + (n - .5) * 1.15;
        a = smoothstep(.26, 1.02, rise) * .90 * smoothstep(0.0, .4, v) * mix(.5, 1.0, vK.y) * (1.0 - smoothstep(.72, 1.0, s)); c = mix(pale, vec3(1.0), smoothstep(.34, .62, n + q * .16)); }
      else if (vK.x < 2.5) { // 雾纱：一层薄薄的水粉，竖着一缕缕飘
        float X = x + sway * 2.0, big = fN(vec2(X * 1.9 + seed * 13.0, f * 1.5)), lace = fN(vec2(X * 9.0 - seed * 3.0, f * 2.6 + 2.0)), silk = fN(vec2(X * 34.0 + seed, f * 3.8)), k = big * .45 + mix(.5, lace, .3 + .7 * fine) * .37 + mix(.5, silk, near) * .18;
        a = (1.0 - smoothstep(.0, 1.0, s + (big - .5) * .5)) * smoothstep(.24, .78, k) * mix(.16, .62, vK.y) * smoothstep(0.0, 1.3, v) * mix(1.0, 1.25, vS.z);
        c = mix(pale, foam, smoothstep(.42, .64, k)); }
      else if (vK.x < 3.5) { // 主瀑：一整股厚水，里头一团团白沫往下追，两边炸开毛边
        float e = 1.0 - s, big = fN(vec2(x * 1.3 + seed * 7.0, f * 1.9)), mid = fN(vec2(x * 3.6 + seed * 3.0 + big * .5, f * 4.0 + 5.0)), thin = fN(vec2(x * 13.0 - seed, f * 4.6 + 9.0)), silk = fN(vec2(x * 44.0, f * 6.0)), dab = texture2D(wbDab, vec2(x * .42 + seed, f * .85)).r;
        float k = big * .34 + mid * .30 + mix(.5, thin, .45 + .55 * fine) * .20 + mix(.5, silk, near) * .07 + dab * .09; k = clamp((k - .5) * 2.3 + .46, 0.0, 1.0);
        float boil = smoothstep(4.6, .3, left + (big - .5) * 3.0), soft = clamp(.80 / w, .26, .85), side = smoothstep(0.0, soft, e + (k - .55) * soft * 1.7 - .04) * mix(clamp(strands(x, v, .5, f, 7.0, seed, 1.5, .4, 0.0) + strands(x, v, .5, f, 17.0, seed + .4, 1.4, .4, 0.0) * .7, 0.0, 1.0), 1.0, smoothstep(.02, soft * .85, e + (k - .5) * .2)), lip = smoothstep(0.0, .5, v + e * .35 + (k - .5) * .4), glass = 1.0 - smoothstep(.2, 1.4, v + (k - .5) * .9);
        a = side * smoothstep(0.0, soft * .62, e) * lip * mix(.66, 1.0, smoothstep(.10, .36, k + e * .22)) * mix(.8, 1.0, smoothstep(.0, 1.0, v));
        c = mix(vec3(.36, .53, .60), vec3(.62, .77, .82), smoothstep(.16, .30, k)); c = mix(c, vec3(.82, .905, .93), smoothstep(.40, .50, k)); c = mix(c, vec3(1.0), smoothstep(.62, .72, k + .20 * vS.z + .26 * boil)); c = mix(c, vec3(.40, .62, .66) + .22 * thin, glass * .7); c *= mix(vec3(.74, .85, .91), vec3(1.0), smoothstep(0.0, .5, e + (k - .5) * .6)); }
      else { // 急流：顺着水道拉长的白沫，一片片断开
        float g = v * .8 - t * 1.25, X = x + (fN(vec2(v * .9, seed * 20.0)) - .5) * .35, a1 = fN(vec2(X * 3.4 + seed * 9.0, g * 1.1)), a2 = fN(vec2(X * 9.0 - seed, g * 2.7 + a1)), a3 = fN(vec2(X * 24.0, g * 6.0)), k = a1 * .46 + a2 * .36 + mix(.5, a3, fine) * .18, end = smoothstep(0.0, .35, v) * smoothstep(0.0, vK.w * .45 + .2, left);
        a = smoothstep(.60 - .22 * vK.y, .70 - .16 * vK.y, k + .10 * end) * (1.0 - smoothstep(.45, 1.0, s + (a1 - .5) * .8)) * end * .92; c = mix(pale, foam, smoothstep(.50, .62, k)); }
      return vec4(c * .95, a);
    }`;

let sheet = null, spray = null;
// 水往下越落越快：图案按下落的时间铺，不按米铺，笔触就自然越往下拉得越长
export const fallMaterial = () => sheet ||= new THREE.ShaderMaterial({ name: '瀑布', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({ wbDab: { value: tile('TEX_M4_Stonehouse_Water_brk.jpg', false) } }),
  vertexShader: 'attribute vec4 aS, aK; varying vec2 vU; varying vec4 vS, vK; varying vec3 vP; void main() { vU = uv; vS = aS; vK = aK; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: `${lightGLSL} ${NOISE}
    uniform sampler2D wbDab; varying vec2 vU; varying vec4 vS, vK; varying vec3 vP;
    ${STREAM}
    void main() {
      fpx = max(fwidth(vU.x), 1e-4); if (vK.x > .5) { vec4 q = stream(); if (q.a < .012) discard; q.rgb *= mix(wbShade * 1.7, wbLight, .58 + .42 * wbVis(vP, vec3(0.0, 0.0, 1.0))); gl_FragColor = vec4(wbHaze(q.rgb, vP, cameraPosition), q.a); }
      else {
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
      gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), a); }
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
  const P = [], U = [], S = [], Q = [], I = [];
  for (const { rows, seed = 0, u0 = seed * 5, style = [0, 0, 0] } of list) {
    const n = rows.length, m = rows[0].p.length, at = P.length / 3, cut = 3, cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t), R = i => rows[clamp(i, 0, n - 1)]; let count = 0;
    for (let j = 0; j < n - 1; j++) for (let q = 0; q < (j === n - 2 ? cut + 1 : cut); q++) {
      const t = q / cut, a = R(j - 1), b = R(j), c = R(j + 1), d = R(j + 2), v = b.v + (c.v - b.v) * t, foam = (b.foam || 0) + ((c.foam || 0) - (b.foam || 0)) * t, row = []; count++;
      for (let i = 0; i < m; i++) row.push(['x', 'y', 'z'].map(k => cr(a.p[i][k], b.p[i][k], c.p[i][k], d.p[i][k], t)));
      const wide = Math.hypot(...row[0].map((q, k) => q - row[m - 1][k])); row.forEach((q, i) => { const s = m > 1 ? i / (m - 1) * 2 - 1 : 0; P.push(...q); U.push(u0 + s * wide / 2, v); S.push(s, wide, foam, seed); Q.push(...style, rows[n - 1].v); });
    }
    for (let j = 0; j < count - 1; j++) for (let i = 0; i < m - 1; i++) { const o = at + j * m + i; I.push(o, o + 1, o + m + 1, o, o + m + 1, o + m); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 4)); g.setAttribute('aK', new THREE.Float32BufferAttribute(Q, 4)); g.setIndex(I); g.computeBoundingSphere(); return g;
}

// 资产包里的 FALL_ 网格 → 带子。包里每条水帘是规整的格子（u 横向、v 从出水口往下，都按米），按相连的面分成一条条，再按 v 分排、按 u 排序
export function sheets(geometry) {
  const p = geometry.attributes.position, uv = geometry.attributes.uv, tag = geometry.attributes.aCol, ix = geometry.index.array, up = Int32Array.from({ length: p.count }, (_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < ix.length; i += 3) { up[root(ix[i])] = root(ix[i + 1]); up[root(ix[i + 1])] = root(ix[i + 2]); }
  const by = new Map(), feet = [], list = []; for (let i = 0; i < p.count; i++) { const r = root(i); by.has(r) ? by.get(r).push(i) : by.set(r, [i]); }
  for (const own of by.values()) {
    const rows = []; for (const i of own.sort((a, b) => uv.getY(a) - uv.getY(b) || uv.getX(a) - uv.getX(b))) { const v = uv.getY(i), last = rows.at(-1); if (last && Math.abs(last.v - v) < .05) last.ids.push(i); else rows.push({ v, ids: [i] }); }
    const m = Math.max(...rows.map(r => r.ids.length)), seen = rows.map(r => { const ids = r.ids.sort((a, b) => uv.getX(a) - uv.getX(b)).filter((q, k, all) => !k || uv.getX(q) - uv.getX(all[k - 1]) > .004); return { v: r.v, p: ids.map(i => V(p.getX(i), p.getY(i), p.getZ(i))) }; }).filter(r => r.p.length === m || m === 1); if (seen.length < 2 || m < 2) continue;
    const end = seen.at(-1).v, z0 = seen.at(-1).p[0].z; for (const r of seen) r.foam = Math.max(0, 1 - (r.p[0].z - z0) / 1.8); // 快落地时摔成白沫
    const seed = (Math.abs(Math.sin(seen[0].p[0].x * 12.9 + seen[0].p[0].y * 7.3)) * 43.7) % 1; const red = tag ? tag.getX(own[0]) : .5, kind = red > .65 ? Math.round((red - .6) * 10) : 0, style = kind ? [kind, tag.getY(own[0]), tag.getZ(own[0])] : undefined; list.push({ rows: seen, seed, u0: uv.getX(own[0]), style }); const f = seen.at(-1).p, a = f[0], b = f.at(-1), k = [1, .45, 0, 1.7, 0][kind], w = a.distanceTo(b), n = kind === 1 ? Math.max(1, Math.round(w / .9)) : 1; if (k) for (let i = 0; i < n; i++) { const q = V().lerpVectors(a, b, (i + .5) / n); feet.push({ x: q.x, y: q.y, z: q.z, w: w / n, h: end, k }); } // 雾纱和急流没有落水点；宽的水丝沿落脚线排几片小的
  }
  return { geometry: ribbon(list), feet };
}

// 水花：每个落水点一片贴着水面的圆，翻白沫、推波纹。feet：{ x, y, z, w, h, k 放大几倍 }
export function splashes(feet, layer) {
  const P = [], U = [], S = [], I = [], n = 14; feet.forEach((f, k) => { const o = P.length / 3, r = (.42 + f.w * .62 + Math.min(f.h, 20) * .022) * (f.k || 1); P.push(f.x, f.y, f.z); U.push(0, 0); S.push(k * 1.37 % 7, r, 0); for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; P.push(f.x + Math.cos(a) * r, f.y + Math.sin(a) * r, f.z); U.push(Math.cos(a), Math.sin(a)); S.push(k * 1.37 % 7, r, 0); I.push(o, o + 1 + i, o + 1 + (i + 1) % n); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aS', new THREE.Float32BufferAttribute(S, 3)); g.setIndex(I); g.computeBoundingSphere(); const m = new THREE.Mesh(g, sprayMaterial()); m.name = '瀑布水花'; m.renderOrder = 5; m.layers.set(layer); return m;
}
