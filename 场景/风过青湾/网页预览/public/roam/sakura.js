import * as THREE from 'three';
import { bindLight, light, lightGLSL } from './light.js';
import { paintMaterial } from './paint.js';
import { loadPack } from './pack.js';
import { fetchBin, get } from '../bin.js';

// 樱花：树（木头 + 花簇卡片）、飘落的花瓣、地上和水上的落花。资产由 scripts/m4_sakura.py 生成。
// 花簇：同一树形的几十棵一次画完（见 makeStand）。数据按“最远点优先”排好序，远了只画前一段、每张放大，花云的覆盖面不变，所以远近之间不跳。
// 明暗：法线取自花云球（不是卡片），算出一个受光值，再用每朵花自己的“破边”值去错开亮、中、暗的交界。
const base = new URL('../assets/m4/', import.meta.url), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), TAU = Math.PI * 2;
const rng = seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const lin = (hex, by) => { const c = new THREE.Color(hex); return new THREE.Vector3(c.r / by[0], c.g / by[1], c.b / by[2]); };

// 晴昼里三档正好落在：亮 #FFF1F2、中 #F8C9D6、暗 #C98BB0 上下（埋得深的 uDark、朝外的 uDusk）。除掉的是 light.js 晴昼的三档倍率，换时段时跟着倍率一起变。
const TONES = { uLit: lin('#FFF1F2', [1.17, 1.11, .96]), uMid: lin('#F7C6D4', [.88, .85, .77]), uDusk: lin('#E2B0C9', [.33, .43, .57]), uDark: lin('#C58FB4', [.33, .43, .57]) };
// 夏天是叶子的三档绿，秋天是红叶，冬天枝头只剩几片枯叶。花和叶按这一季各占几分混，直接改 TONES 里那几个向量，所有材质一起变
const YEAR = { spring: Object.fromEntries(Object.entries(TONES).map(([k, v]) => [k, v.clone()])) }; for (const [id, c] of Object.entries({ summer: ['#BFDB72', '#6C9F45', '#3F7048', '#28503A'], autumn: ['#FFB765', '#E2703A', '#A8503F', '#743238'], winter: ['#CDA981', '#9C7758', '#6E5B58', '#4E4348'] })) YEAR[id] = { uLit: lin(c[0], [1.17, 1.11, .96]), uMid: lin(c[1], [.88, .85, .77]), uDusk: lin(c[2], [.33, .43, .57]), uDark: lin(c[3], [.33, .43, .57]) };
const seen = new THREE.Vector4(1, 0, 0, 0); // 上次按哪一季调的色
function stepTones() { const Y = light.wbYear.value; if (Y.equals(seen)) return; seen.copy(Y); for (const k of Object.keys(TONES)) TONES[k].set(0, 0, 0).addScaledVector(YEAR.spring[k], Y.x).addScaledVector(YEAR.summer[k], Y.y).addScaledVector(YEAR.autumn[k], Y.z).addScaledVector(YEAR.winter[k], Y.w); }
const tones = () => Object.fromEntries(Object.entries(TONES).map(([k, v]) => [k, { value: v }]));
const toneGLSL = `
  uniform vec3 uLit, uMid, uDusk, uDark;
  // 受光值 raw（刻度同 wbPaint：.354 全暗，约 1.5 正对太阳）+ 破边 → 樱粉三档
  vec3 skTone(float raw, float off, vec3 tint) {
    float s1 = smoothstep(.56, .70, raw + off * .46), s2 = smoothstep(1.06, 1.20, raw + off * .64);
    vec3 dark = mix(uDark, uDusk, smoothstep(.35, .47, raw + off * .30)) * wbShade * mix(vec3(1.0), tint, .6) * (1.0 - wbNight * vec3(.50, .34, .10));   // 暗部里再分一层：朝外的浅玫瑰、埋在里面的深玫瑰
    return mix(mix(dark, uMid * wbMid * tint * (1.0 - wbNight * vec3(.24, .10, .0)), s1), // 天色越晚暗部越往蓝紫走，粉色不发“糖”
      uLit * wbLight * mix(vec3(1.0), tint, .35), s2);
  }
`;

// 水面高度：terrain.water 取的是最近一格（2 米），河面有坡度，直接用会差出几厘米、花瓣被水盖住；这里在四个格点之间补插值
const waterAt = (terrain, x, y) => { const x0 = Math.floor(x / 2) * 2, y0 = Math.floor(y / 2) * 2, fx = (x - x0) / 2, fy = (y - y0) / 2; let h = 0, k = 0; for (let j = 0; j < 4; j++) { const w = terrain.water(x0 + (j & 1) * 2, y0 + (j >> 1) * 2); if (w > terrain.NONE + 1) { const q = (j & 1 ? fx : 1 - fx) * (j >> 1 ? fy : 1 - fy) + 1e-4; h += w * q; k += q; } } return k ? h / k : terrain.NONE; };

const HITS = 5, shakes = { value: Array.from({ length: HITS }, () => new THREE.Vector4(0, 0, 0, 0)) }; // 正在摇的树：xy 树根，z 幅度，w 起始时间
const heroAt = { value: new THREE.Vector4(0, 0, -1e4, 0) };                                           // 主角：xyz 身体中心，w 拨开花枝的半径
const moveGLSL = `
  uniform vec4 uShakes[${HITS}]; uniform vec4 uHeroAt;
  vec3 skShake(vec2 root, float k, vec3 w) {
    vec3 o = vec3(0.0);
    for (int i = 0; i < ${HITS}; i++) { vec4 s = uShakes[i]; if (s.z <= 0.0 || distance(root, s.xy) > .5) continue; float a = wbTime - s.w, e = s.z * exp(-a * 1.9) * smoothstep(0.0, .06, a);
      o += vec3(sin(a * 17.0 + w.z * .8), cos(a * 14.0 + w.x * .9), .5 * sin(a * 23.0 + w.y)) * e * k; }
    return o;
  }
  vec3 skBrush(vec3 w) { vec3 d = w - uHeroAt.xyz; float l = length(d); return uHeroAt.w > 0.0 ? d / max(l, .05) * uHeroAt.w * .55 * (1.0 - smoothstep(0.0, uHeroAt.w, l)) : vec3(0.0); }
`;

// —— 一片树：同一份几何画很多棵 ——
// 每棵三格：(位置, 缩放)、(朝向 cos sin, 保留比例, 放大)、(远看程度, 浅色 r g b 里的 g b, 空)。每一趟画之前只写镜头里的那几棵
const STAND = 24, treeGLSL = `
  uniform vec4 uTrees[${STAND * 3}]; vec4 skA, skB, skC;
  void skPick(int i) { skA = uTrees[i * 3]; skB = uTrees[i * 3 + 1]; skC = uTrees[i * 3 + 2]; }
  vec3 skTurn(vec3 v) { return vec3(skB.x * v.x - skB.y * v.y, skB.y * v.x + skB.x * v.y, v.z); }
  mat4 skMatrix() { float s = skA.w; return mat4(vec4(skTurn(vec3(s, 0.0, 0.0)), 0.0), vec4(skTurn(vec3(0.0, s, 0.0)), 0.0), vec4(0.0, 0.0, s, 0.0), vec4(skA.xyz, 1.0)); }
`;
const cull = new THREE.Frustum(), cullM = new THREE.Matrix4();
// use(树, 这一趟) 返回 null（不画）或 [保留比例, 放大, 远看程度]；span(最大保留比例) 决定交给显卡多少顶点
function makeStand({ name, geometry, material, depth, trees, ball, use, span, cast = true, order = 0 }) {
  const geo = new THREE.InstancedBufferGeometry(), data = new Float32Array(STAND * 12); for (const [k, a] of Object.entries(geometry.attributes)) geo.setAttribute(k, a); geo.setIndex(geometry.index); geo.instanceCount = 0; geo.boundingSphere = new THREE.Sphere(V(), 1e7);
  const m = new THREE.Mesh(geo, material); m.name = name; m.frustumCulled = false; m.castShadow = cast; m.renderOrder = order; if (depth) m.customDepthMaterial = depth;
  const seen = [], fill = (mat, cam, pass) => {
    cull.setFromProjectionMatrix(cullM.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), THREE.WebGLCoordinateSystem, cam.reversedDepth); seen.length = 0; let top = 0;
    for (const T of trees) { T.use = use(T, pass); if (T.use && cull.intersectsSphere(ball(T))) { seen.push(T); top = Math.max(top, T.use[0]); } }
    if (pass === 'main') seen.sort((a, b) => a.near - b.near); // 近的先画，后面的花被挡住就不用再算颜色
    seen.forEach((T, i) => data.set([T.x, T.y, T.z, T.s, T.cos, T.sin, T.use[0], T.use[1], T.use[2], T.tint.y, T.tint.z, 0], i * 12)); geo.instanceCount = seen.length; if (span) geo.setDrawRange(0, span(top));
    const u = mat.userData.uniforms || mat.uniforms; u.uTrees.value = data; mat.uniformsNeedUpdate = true;
  };
  return { m, fill };
}

// —— 花簇材质（color=false 时只写深度，投影用） ——
function bloomMaterial(maps, color) {
  const mat = new THREE.ShaderMaterial({
    name: color ? '樱花簇' : '樱花簇投影', side: THREE.DoubleSide, alphaToCoverage: color, uniforms: bindLight({ ...tones(), uCol: { value: maps.col }, uMsk: { value: maps.msk }, tId: { value: maps.lid }, tSdf: { value: maps.lsdf }, uCount: { value: 1 }, uTrees: { value: new Float32Array(STAND * 12) }, uShakes: shakes, uHeroAt: heroAt }),
    vertexShader: `
      ${lightGLSL}${moveGLSL}${treeGLSL}
      attribute vec4 aP, aN, aC, aM; uniform float uCount; flat varying float vLeaf; varying vec2 vUv, vTint; varying vec4 vS; varying vec3 vP; varying float vHue, vSn;
      vec3 swayAt(vec3 w, float k) { vec2 s = wbSway(w.xy, .3); float f = sin(wbTime * 5.3 + w.x * 2.1 + w.z * 3.7) * .25; return vec3(s * k + vec2(-wbWindDir.y, wbWindDir.x) * f * k * wbWindPower, -length(s) * k * .22); } // 与 paint.js 的枝条同一个式子
      void main() {
        skPick(gl_InstanceID); float uCut = skB.z, uGrow = skB.w, uFar = skC.x, q = (float(gl_VertexID / 5) + .5) / uCount; if (q >= uCut) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        int corner = gl_VertexID % 5; vec3 position = corner == 4 ? vec3(0.0, 0.0, 1.0) : vec3(corner == 1 || corner == 2 ? .5 : -.5, corner > 1 ? .5 : -.5, 0.0); // 四角低、中心鼓的一片
        float keep = 1.0 - smoothstep(uCut * .84, uCut, q), rnd = aM.z, cell = floor(aM.x * 255.0 + .5), sc = skA.w; vTint = skC.yz; { float h = fract(sin(dot(skA.xy, vec2(12.9898, 78.233))) * 43758.5453); vTint *= mix(vec2(1.0), h < .4 ? vec2(.74, .80) : h < .75 ? vec2(1.0, .9) : vec2(1.34, .8), wbYear.z); } // 秋天每棵红得不一样
        float own = fract(rnd * 53.7 + aM.w * 9.1); vLeaf = step(own, 1.0 - wbYear.x); if (wbYear.w > 0.0) keep *= 1.0 - step(mix(.05, .42, smoothstep(40.0, 170.0, distance(cameraPosition, skA.xyz))), own) * wbTurn(wbYear.w, fract(skA.x * .37)); // 花一簇簇换成叶；冬天落光，远处留一些当细枝
        bool sprig = cell > 6.5 && cell < 9.5; vec3 c0 = skA.xyz + skTurn(aP.xyz) * sc; float k = max(aC.w, 0.0) * .4;
        vec3 C = c0 + swayAt(c0, k) + skShake(skA.xy, .25 + k * 1.2, c0); C += skBrush(C);
        vec3 N = normalize(skTurn(aN.xyz)), F = normalize(skTurn(aC.xyz));
        float size = aP.w * sc * keep * (sprig ? min(uGrow, 1.15) : uGrow);
        ${color ? `vec3 eye = cameraPosition - C; float away = length(eye); eye /= away; size *= smoothstep(.45, 1.5, away);` : 'vec3 eye = wbSunDir;'}
        vec2 p = position.xy; vec3 T, B, n; float ro = aN.w * 3.14159 + sin(wbTime * (2.1 + rnd) + rnd * 40.0 + c0.x) * .07 * wbWindPower;
        if (sprig) { // 疏枝：细枝的根扎在花云里，梢朝外、略下垂，绕着自己的轴转向镜头
          T = normalize(vec3(N.xy, N.z * .25) + F * .45 + vec3(0.0, 0.0, -.18)); n = normalize(eye - T * dot(eye, T) + F * .02); B = cross(n, T); C += T * size * .30;
        } else {     // 花团：朝向固定，只往镜头偏过来一些，既不会侧成一条线，走动时又有真的前后错动
          vec3 a = abs(F.z) < .8 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0), t0 = normalize(cross(a, F)), b0 = cross(F, t0); n = normalize(F + eye * 1.3);
          vec3 h = (F + n) / (1.0 + dot(F, n)); T = t0 - h * dot(t0, n); B = b0 - h * dot(b0, n); vec3 t1 = T * cos(ro) + B * sin(ro); B = B * cos(ro) - T * sin(ro); T = t1;
        }
        vec3 P = C + (T * p.x + B * p.y) * size + n * position.z * size * .20; vP = P;
        // 远了、放大了的卡片改用“远看的大团”那几格，花的实际大小才不会跟着变大
        if (!sprig && uFar > rnd) cell = 10.0 + floor(fract(rnd * 7.31) * 5.99);
        vUv = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + clamp(p + .5, .004, .996)) * .25;
        if (vLeaf > .5) { float lc = sprig ? 8.0 + step(.5, rnd) : cell > 9.5 ? 6.0 + step(.5, fract(rnd * 3.7)) : mod(cell, 6.0); vUv = (vec2(mod(lc, 4.0), floor(lc / 4.0)) + clamp(p + .5, .006, .994)) * vec2(.25, 1.0 / 6.0); } // 叶簇用 woods 的那张图集
        ${color ? `
        vec3 nn = normalize(N + (T * p.x + B * p.y) * .26); float lam = max((dot(nn, wbSunDir) + .38) / 1.38, 0.0), occ = aM.y;
        float vis = wbVis(P + N * .75 * sc + wbSunDir * .35, N);
        float raw = (.435 + 1.11 * lam * mix(.22, 1.0, vis) + .07 * nn.z) * (1.0 - occ * .40) - .08 * smoothstep(.0, -.8, nn.z) + (rnd - .5) * mix(.22, .12, min(uFar, 1.0)) + (fract(aM.w * 255.0 * .377) - .5) * .12; // 每簇的深浅略有出入，暗里挑出几笔亮的；花薄，被别的花挡住太阳也还透着一点
        // 逆光：太阳在花的另一侧、花又薄（云的边缘）时透亮
        float back = max(dot(-eye, wbSunDir), 0.0), rim = 1.0 - abs(dot(N, eye)); vS = vec4(raw, occ, back * back * mix(.42 * (1.0 - occ) * (1.0 - occ), .35 + .65 * rim, vis), away); // 仰头朝太阳看，薄的地方整片透粉光
        vHue = fract(aM.w * 255.0 * .618); vSn = wbSnow.x * (1.0 - .7 * occ) * smoothstep(-.1, .85, N.z);` : ''}
        gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0);
      }`,
    fragmentShader: `
      ${lightGLSL}${toneGLSL}
      uniform sampler2D uCol, uMsk, tId, tSdf; flat varying float vLeaf; varying vec2 vUv, vTint; varying vec4 vS; varying vec3 vP; varying float vHue, vSn;
      void main() {
        vec3 m = texture2D(uMsk, vUv).rgb, sd = texture2D(tSdf, vUv).rgb, li = texture2D(tId, vUv).rgb; vec2 px = fwidth(vUv) * 2048.0; float lod = max(0.0, log2(max(px.x, px.y) + 1e-5)), a = m.r * (1.0 + lod * .16); // 缩小后花边会变虚变少，按缩小的级数补回来
        if (vLeaf > .5) { a = .48 + (sd.r - .5) * 1.6; m.g = clamp(.5 + (li.r - .5) * 1.5 + (sd.g - .5) * .5, 0.0, 1.0); m.b = 0.0; } // 叶子：轮廓来自距离场，每片深浅不同
        ${color ? `a = clamp((a - .48) / max(fwidth(a), .02) + .5, 0.0, 1.0); if (a < .04) discard;
        vec3 t = vLeaf > .5 ? vec3(.935, .760, .815) * (1.0 + (sd.g - .5) * .5) : texture2D(uCol, vUv).rgb, tint = vec3(1.0, vTint) * mix(vec3(1.02, .97, .985), vec3(.985, 1.02, 1.01), vHue); float off = m.g - .5, raw = vS.x + vS.z * .75;
        float near = smoothstep(14.0, 3.0, vS.w), body = smoothstep(.45, .75, raw); vec3 petal = skTone(raw, off, tint) * mix(vec3(1.0), t / vec3(.935, .760, .815), mix(.40, .52, body) + .26 * near); // 远了把花瓣之间的反差收小，免得一片碎点
        petal += uLit * wbLight * vec3(.40, .17, .13) * vS.z * smoothstep(-.1, .35, off);                   // 透光的花缘，暖一点
        float s1 = smoothstep(.50, .74, raw + off * .3), s2 = smoothstep(1.0, 1.24, raw + off * .4); vec3 leaf = mix(t, uDusk * .42, .30) * mix(mix(wbShade * 1.75, wbMid, s1), wbLight * (1.0 + vS.z * .5), s2);
        vec3 bloom = mix(petal, leaf, smoothstep(.35, .65, m.b) * (1.0 - .85 * smoothstep(18.0, 50.0, vS.w))); if (vSn > .01) bloom = mix(bloom, mix(vec3(.86, .88, .96) * wbShade * 1.3, vec3(.98, .97, 1.0) * mix(wbMid, wbLight, s2), s1), smoothstep(.42, .56, vSn + off * .9) * .88); // 花上落雪
        gl_FragColor = vec4(wbHaze(bloom, vP, cameraPosition), a);
        #include <colorspace_fragment>` : 'if (a < .5) discard; gl_FragColor = vec4(1.0);'}
      }`,
  });
  return mat;
}

// —— 树皮：贴图 × 顶点色，青苔用破边值切出笔触边；背光面借一点花的粉紫反光 ——
// 一次画很多棵：自己算出 instanceMatrix 顶替实例属性，three 的实例化片段照常生效
const barkMaterial = spec => { const mat = paintMaterial({
  name: '樱花树皮', ...spec, uniforms: { uMoss: { value: new THREE.Color('#7C8A45') }, uMoss2: { value: new THREE.Color('#A3A85A') } },
  vert: `transformed += transpose(mat3(instanceMatrix)) * skShake(instanceMatrix[3].xy, aAux.z * 1.2, (instanceMatrix * vec4(position, 1.0)).xyz);`,
  body: `base = mix(base, wbTint * vec3(.362, .283, .232), .34); float ms = smoothstep(.40, .54, wear + (brk - .5) * .55); base = mix(base, mix(uMoss, uMoss2, smoothstep(.45, .7, brk)) * (.75 + .5 * tx.g), ms); wear = smoothstep(.60, .78, brk) * .35 * (1.0 - ms);`,
  tail: `c += base * vec3(.10, .045, .10) * (1.0 - wbNight) * smoothstep(1.5, 3.5, wbO.z) * (1.0 - occ);`,
}), hook = mat.onBeforeCompile; Object.assign(mat.userData.uniforms, { uShakes: shakes, uHeroAt: heroAt, uTrees: { value: new Float32Array(STAND * 12) } }); mat.onBeforeCompile = s => { hook(s); s.vertexShader = '#define USE_INSTANCING\n' + s.vertexShader.replace('void main() {', treeGLSL + moveGLSL + 'mat4 instanceMatrix;\nvoid main() { skPick(gl_InstanceID); instanceMatrix = skMatrix();'); }; return mat; };
const barkDepth = () => new THREE.ShaderMaterial({ name: '樱花树干投影', uniforms: { uTrees: { value: new Float32Array(STAND * 12) } }, vertexShader: treeGLSL + 'void main() { skPick(gl_InstanceID); gl_Position = projectionMatrix * viewMatrix * skMatrix() * vec4(position, 1.0); }', fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }' });

// ============================================================================ 花瓣
const PETALS = 9000;
function petalGeometry() { // 微弯、尖上有缺口的小片，长 1，花心端在 -y
  const nx = 2, ny = 4, P = [], N = [], I = []; const at = (i, j) => { const s = i / nx * 2 - 1, t = j / ny, w = .44 * Math.pow(Math.sin(Math.PI * Math.min(1, Math.pow(t * .84 + .03, .8))), .65); const y = t * (1 - .12 * s * s * t) - .17 * Math.exp(-(s * s) / .05) * Math.pow(t, 6) - .5; return [s * w, y, .20 * s * s * (.4 + t) + .26 * (t - .45) * (t - .45)]; };
  for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const p = at(i, j); P.push(...p); const a = at(Math.min(i + .5, nx), j), b = at(Math.max(i - .5, 0), j), c = at(i, Math.min(j + .5, ny)), d = at(i, Math.max(j - .5, 0)), n = V(a[0] - b[0], a[1] - b[1], a[2] - b[2]).cross(V(c[0] - d[0], c[1] - d[1], c[2] - d[2])).normalize(); N.push(n.x, n.y, n.z || 1); }
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; I.push(a, a + 1, b, a + 1, b + 1, b); }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); return g;
}
const petalMaterial = () => new THREE.ShaderMaterial({
  name: '花瓣', side: THREE.DoubleSide, uniforms: bindLight({ ...tones(), uPx: { value: .001 } }),
  vertexShader: `
    ${lightGLSL}${toneGLSL}
    attribute vec4 aPos, aSpin; uniform float uPx; varying vec3 vC, vP;
    vec3 turn(vec3 v, vec3 k, float a) { float c = cos(a); return v * c + cross(k, v) * sin(a) + k * dot(k, v) * (1.0 - c); }
    void main() { // aSpin：种子、翻滚角、躺平程度、淡入淡出
      float s = aSpin.x, d = distance(aPos.xyz, cameraPosition), size = max(aPos.w, min(d, 80.0) * uPx * 2.3) * aSpin.w * smoothstep(.55, 1.7, d); vec3 k = normalize(vec3(sin(s * 91.0), cos(s * 57.0), sin(s * 33.0) * .6));
      float yaw = s * 40.0 + aSpin.y * .35; vec3 lie = vec3(sin(s * 71.0) * .22, cos(s * 83.0) * .22, 1.0);
      vec3 p = turn(position, k, aSpin.y), n = turn(normal, k, aSpin.y); mat3 Z = mat3(cos(yaw), sin(yaw), 0.0, -sin(yaw), cos(yaw), 0.0, 0.0, 0.0, 1.0); vec3 X = normalize(cross(vec3(0.0, 1.0, 0.0), lie)), L = normalize(lie); mat3 flat3 = mat3(X, cross(L, X), L);
      p = mix(p, flat3 * (Z * position), aSpin.z); n = normalize(mix(n, L, aSpin.z)); vP = aPos.xyz + p * size;
      vec3 eye = normalize(cameraPosition - vP); if (dot(n, eye) < 0.0) n = -n; // 双面：朝向镜头的那一面
      float vis = wbVis(vP + vec3(0.0, 0.0, .05), vec3(0.0, 0.0, 1.0)), front = dot(n, wbSunDir), raw = .40 + vis * (.95 * max(front, 0.0) + .62 * max(-front, 0.0) + .12); // 背着光也透亮
      vC = skTone(raw, position.y * .25, vec3(1.0, .955, .97)) * mix(vec3(.96, .72, .81), vec3(1.0), smoothstep(-.5, .1, position.y));
      gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0);
    }`,
  fragmentShader: `${lightGLSL} varying vec3 vC, vP; void main() { gl_FragColor = vec4(wbHaze(vC, vP, cameraPosition), 1.0);
    #include <colorspace_fragment>
  }`,
});

// 花瓣的运动在 CPU 上算（9000 片，每帧不到 1 毫秒），这样能直接问地形、屋顶、水面和主角。活着的排在前面，死一片就拿最后一片补上。
function makePetals(ctx, trees, bloom, flowAt) {
  const { terrain, colliders, hero, wind } = ctx, R = rng(4177), g = petalGeometry(), S = new Float32Array(PETALS * 12); // 每片：x y z vx vy vz | 状态 年龄 寿命 地面 种子 躺平
  const pos = new THREE.InstancedBufferAttribute(new Float32Array(PETALS * 4), 4), spin = new THREE.InstancedBufferAttribute(new Float32Array(PETALS * 4), 4); pos.setUsage(THREE.DynamicDrawUsage); spin.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('aPos', pos); g.setAttribute('aSpin', spin); g.instanceCount = 0; const mesh = new THREE.Mesh(g, petalMaterial()); mesh.name = '花瓣'; mesh.frustumCulled = false; mesh.castShadow = false;
  const A = pos.array, B = spin.array, AIR = 0, LAND = 1, WATER = 2; let n = 0, frame = 0;
  const floor = colliders.floor ? (x, y, z) => colliders.floor(x, y, z, .05) : (x, y) => terrain.height(x, y);
  const add = (x, y, z, vx, vy, vz, size = 1) => {
    if (n >= PETALS) return; const o = n * 12, i = n * 4; S[o] = x; S[o + 1] = y; S[o + 2] = z; S[o + 3] = vx; S[o + 4] = vy; S[o + 5] = vz; S[o + 6] = AIR; S[o + 7] = 0; S[o + 8] = 16 + R() * 8; S[o + 9] = 1e9; S[o + 10] = R(); S[o + 11] = 0;
    A[i + 3] = (.043 + R() * .021) * size; B[i] = S[o + 10]; B[i + 1] = R() * 6; n++;
  };
  const kill = k => { n--; if (k === n) return; S.copyWithin(k * 12, n * 12, n * 12 + 12); A.copyWithin(k * 4, n * 4, n * 4 + 4); B.copyWithin(k * 4, n * 4, n * 4 + 4); };
  const gust = (x, y, t) => { const w = wind.dir.value, a = x * w.x + y * w.y, c = -x * w.y + y * w.x; return .5 + .5 * Math.sin(a * .045 - t * .9 + Math.sin(c * .031 + t * .13) * 1.7 + Math.sin(a * .011 + c * .017) * 2.3); }; // 与 wind.js 的 wbGust 同式
  const p = V(), from = (tree, count, v = 0, by = null) => { // 从树冠里随机挑花簇的位置放飞；给了 by 就多挑几次，取离它近的，并让一部分已经落到半空，花雨马上就在眼前
    const b = bloom.kinds[tree.kind]; for (let i = 0; i < count; i++) { let k = (R() * b.count | 0) * 4; if (by && i % 3) { let bd = 1e9; const m = tree.matrix.elements; for (let j = 0, c = k; j < 5; j++, c = (R() * b.count | 0) * 4) { const x = b.P[c], y = b.P[c + 1], d = Math.hypot(m[0] * x + m[4] * y + m[12] - by.x, m[1] * x + m[5] * y + m[13] - by.y); if (d < bd) { bd = d; k = c; } } } p.set(b.P[k], b.P[k + 1], b.P[k + 2] - .15).applyMatrix4(tree.matrix); if (by && R() < .6) p.z += (by.z + .6 - p.z) * R(); add(p.x + (R() - .5) * .3, p.y + (R() - .5) * .3, p.z, (R() - .5) * v, (R() - .5) * v, (R() - .7) * v); }
  };
  const burst = ({ pos: q, n: m = 24, v }) => { m *= Math.min(1, fallK() * 1.2); for (let i = 0; i < m; i++) { const a = R() * TAU, r = Math.sqrt(R()) * .8, up = .8 + R() * 2.2; add(q.x + Math.cos(a) * r, q.y + Math.sin(a) * r, q.z + .05 + R() * .35, Math.cos(a) * (.6 + R() * 1.6) + (v ? v.x * .45 : 0), Math.sin(a) * (.6 + R() * 1.6) + (v ? v.y * .45 : 0), up + (v ? Math.max(0, v.z) * .3 : 0)); } };
  const debt = trees.map(() => R()), fallK = () => { const Y = light.wbYear.value; return Y.x + Y.z * .30; }; let kick = 0; // 春天落花，秋天落叶，夏冬没有
  const step = (dt, t, focus) => {
    if (dt <= 0) return; dt = Math.min(dt, .05); frame++;
    const wx = wind.dir.value.x, wy = wind.dir.value.y, pw = wind.power.value, H = hero.pos, hv = hero.vel, hs = Math.hypot(hv.x, hv.y, hv.z), fly = hero.state === 'fly', hr = hs > .4 ? (fly ? 2.6 : 1.25) + hs * .07 : 0, hz = H.z + (fly ? .2 : .65);
    // 1) 树上落：阵风扫过哪棵，哪棵就掉一阵
    for (let i = 0; i < trees.length; i++) {
      const T = trees[i], d = Math.hypot(T.x - focus.x, T.y - focus.y); if (d > 90) continue; const q = gust(T.x, T.y, t);
      debt[i] += dt * fallK() * pw * (T.kind === 0 ? 300 : 52) * (.24 + 1.9 * q * q * q) * (1 - .84 * smooth(16, 60, d)); const m = debt[i] | 0; if (m) { debt[i] -= m; if (n < PETALS * .86) from(T, m, .4, d < T.r + 9 ? focus : null); } // 在树下时，多挑头顶附近的花簇落，镜头前才有花雨
    }
    // 2) 主角在落花地里跑、贴地飞过：把地上的带起来
    if (hr > 0 && !(hero.clearance > 2.2)) { let on = 0; for (const T of trees) on = Math.max(on, 1 - smooth(T.r * .55, T.r * 1.25, Math.hypot(T.x - H.x, T.y - H.y))); if (hs > 1.2) kick += dt * fallK() * on * (fly ? 90 + hs * 18 : hs * hs * 7); while (kick > 1) { kick--; const a = R() * TAU, r = (.15 + R() * .7) * (fly ? 1.8 : 1); const x = H.x + Math.cos(a) * r - hv.x * .07, y = H.y + Math.sin(a) * r - hv.y * .07; add(x, y, floor(x, y, H.z + .6) + .08 + R() * .3, hv.x * .36 + Math.cos(a) * (.5 + hs * .09), hv.y * .36 + Math.sin(a) * (.5 + hs * .09), 1.1 + R() * (.8 + Math.min(hs, 12) * .5), 1.1); } }
    // 3) 每片
    for (let k = 0; k < n; k++) {
      const o = k * 12, i = k * 4; let x = S[o], y = S[o + 1], z = S[o + 2], vx = S[o + 3], vy = S[o + 4], vz = S[o + 5]; const st = S[o + 6], s = S[o + 10], age = S[o + 7] += dt, left = S[o + 8] - age;
      if (left <= 0 || (x - focus.x) * (x - focus.x) + (y - focus.y) * (y - focus.y) > 9000) { kill(k--); continue; }
      if ((k + frame) % 7 === 0 || S[o + 9] > 1e8) { const w = waterAt(terrain, x, y), f = floor(x, y, z + .1); S[o + 9] = w > f ? w : f; if (w > f && st === LAND) S[o + 6] = WATER; }
      const gz = S[o + 9]; let hit = 0;
      if (hr > 0) { // 主角带起的气流：往前拖、往外推、绕着前进方向卷
        const dx = x - H.x, dy = y - H.y, dz = z - hz, l2 = dx * dx + dy * dy + dz * dz;
        if (l2 < hr * hr) { const q = 1 - Math.sqrt(l2) / hr, f = Math.min(1, q * dt * (st === AIR ? 7 : 10)), ux = hv.x / hs, uy = hv.y / hs, sd = dx * uy - dy * ux > 0 ? 1 : -1, sw = Math.min(hs, 11) * .55, ou = Math.min(hs, 10) * .30; hit = q; // 朝“被带着走”的速度靠拢，不会越推越快
          vx += (hv.x * .58 + dx * ou + uy * (dz + .3) * sw * sd - vx) * f; vy += (hv.y * .58 + dy * ou - ux * (dz + .3) * sw * sd - vy) * f; vz += (Math.min(hs, 12) * (.16 + .26 * s) + hv.z * .4 - vz) * f; }
      }
      if (st === AIR) {
        const q = gust(x, y, t), up = smooth(0, 3.5, z - gz), sp = (.35 + 4.6 * q * q) * pw * (.35 + .65 * up), f1 = Math.sin(t * (1.7 + s * 1.6) + s * 50), f2 = Math.cos(t * (1.3 + s * 1.9) + s * 80), drag = Math.min(1, dt * (hit ? .8 : 1.7));
        vx += (wx * sp + f1 * .55 - vx) * drag; vy += (wy * sp + f2 * .55 - vy) * drag; vz += (-(.62 + s * .42) + q * q * .42 * pw * up + f1 * f2 * .35 - vz) * drag;
        x += vx * dt; y += vy * dt; z += vz * dt; B[i + 1] += dt * (1.6 + s * 2.2 + Math.hypot(vx, vy, vz) * .9);
        if (z <= gz + .012) { z = gz + .012; const wet = waterAt(terrain, x, y) >= gz - .02; S[o + 6] = wet ? WATER : LAND; S[o + 8] = age + (wet ? 11 : 4) + s * 5; vx = vy = vz = 0; }
        S[o + 11] = Math.max(0, S[o + 11] - dt * 4);
      } else {
        S[o + 11] = Math.min(1, S[o + 11] + dt * 5);
        if (st === LAND) { if (hit > .12 && hs > 1.6) { S[o + 6] = AIR; S[o + 8] = age + 6 + s * 5; vz = Math.max(vz, .5 + hs * .22 * (.4 + s)); z += .03; } else vx = vy = vz = 0; }
        else { const fl = flowAt(x, y), d = Math.min(1, dt * 1.2); vx += (fl.x * (.55 + s * .25) + wx * .06 - vx) * d; vy += (fl.y * (.55 + s * .25) + wy * .06 - vy) * d; vz = 0; x += vx * dt; y += vy * dt; if (terrain.water(x, y) < terrain.NONE + 1) { x -= vx * dt; y -= vy * dt; vx = vy = 0; } z = gz + .026 + Math.sin(t * 1.9 + x * 2 + s * 9) * .006; B[i + 1] += dt * .12; if (hit > .3 && hs > 4) { S[o + 6] = AIR; vz = .8 + s; } }
      }
      S[o] = A[i] = x; S[o + 1] = A[i + 1] = y; S[o + 2] = A[i + 2] = z; S[o + 3] = vx; S[o + 4] = vy; S[o + 5] = vz; B[i + 2] = S[o + 11]; B[i + 3] = Math.min(1, age * 4, left * .8);
    }
    g.instanceCount = n; pos.clearUpdateRanges(); pos.addUpdateRange(0, n * 4); spin.clearUpdateRanges(); spin.addUpdateRange(0, n * 4); pos.needsUpdate = spin.needsUpdate = true;
    const h = ctx.gl.getDrawingBufferSize(size).y; mesh.material.uniforms.uPx.value = 2 * Math.tan(ctx.camera.fov * Math.PI / 360) / h;
  };
  const size = new THREE.Vector2();
  return { mesh, step, burst, from, get count() { return n; } };
}

// ============================================================================ 落花：贴地（和贴草尖）的花瓣小片，四角各自跟着地形；水边、路边聚成线
function makeCarpet(ctx, trees, maps, flowAt) {
  const { terrain, site } = ctx, NONE = terrain.NONE + 1, mat = new THREE.ShaderMaterial({
    name: '落花', transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: bindLight({ ...tones(), uCol: { value: maps.fcol }, uMsk: { value: maps.fmsk } }),
    vertexShader: `
      ${lightGLSL} attribute vec4 aFlow; varying vec2 vUv; varying vec3 vP; varying vec3 vK;
      void main() { // aFlow：xy 漂动方向（地上为 0），z 相位，w 浓淡
        vec3 p = position; float run = fract(wbTime * .035 + aFlow.z), wet = step(1e-4, dot(aFlow.xy, aFlow.xy)); p.xy += aFlow.xy * (run - .5) * 5.0; p.z += wet * sin(wbTime * 1.7 + aFlow.z * 40.0) * .006;
        vP = p; vUv = uv; vK = vec3(wbVis(p + vec3(0.0, 0.0, .06), vec3(0.0, 0.0, 1.0)), aFlow.w * mix(1.0, smoothstep(0.0, .15, run) * smoothstep(1.0, .85, run), wet), wet); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `
      ${lightGLSL}${toneGLSL} uniform sampler2D uCol, uMsk; varying vec2 vUv; varying vec3 vP; varying vec3 vK;
      void main() { float wbFall = wbYear.x + wbYear.z * .85; if (wbFall < .01) discard;
        vec3 m = texture2D(uMsk, vUv).rgb; vec2 px = fwidth(vUv) * 1024.0; float a = min(1.0, m.r * vK.y * wbFall * (1.0 + .22 * max(0.0, log2(max(px.x, px.y) + 1e-5)))); if (a < .01) discard; // 远看补足，成一层淡粉的晕染
        vec3 t = texture2D(uCol, vUv).rgb; float raw = .42 + 1.0 * vK.x * max(wbSunDir.z * .55 + .55, 0.0);
        gl_FragColor = vec4(wbHaze(skTone(raw, m.g - .5, vec3(1.0, .96, .975)) * mix(vec3(1.0), t / vec3(.93, .80, .85), .7), vP, cameraPosition), a);
        #include <colorspace_fragment>
      }`,
  });
  const group = new THREE.Group(); group.name = '落花'; const segs = (site?.paths || []).flatMap(q => q.p.slice(1).map((b, i) => ({ a: q.p[i], b, w: q.w / 2 })));
  const onPath = (x, y) => { let best = null; for (const s of segs) { const ex = s.b[0] - s.a[0], ey = s.b[1] - s.a[1], u = clamp(((x - s.a[0]) * ex + (y - s.a[1]) * ey) / (ex * ex + ey * ey), 0, 1), d = Math.hypot(x - s.a[0] - ex * u, y - s.a[1] - ey * u); if (!best || d - s.w < best.d) best = { d: d - s.w, yaw: Math.atan2(ey, ex) }; } return best; };
  const beds = [];
  trees.forEach((T, ti) => {
    const R = rng(900 + ti * 31), P = [], U = [], W = [], I = [], reach = T.r * 1.3;
    const put = (x, y, half, yaw, cell, lift, k, flow = null, thin = 1) => {
      const n = P.length / 3, c = Math.cos(yaw), s = Math.sin(yaw), ph = R(); for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        const px = x + (u * c - v * s * thin) * half, py = y + (u * s + v * c * thin) * half, w = flow ? waterAt(terrain, px, py) : 0; P.push(px, py, flow ? (w > NONE ? w : waterAt(terrain, x, y)) + .03 : terrain.height(px, py) + lift);
        U.push((cell % 2 + (u * .5 + .5) * .98 + .01) * .5, ((cell >> 1) + (v * .5 + .5) * .98 + .01) * .5); W.push(flow ? flow.x : 0, flow ? flow.y : 0, ph, k);
      } I.push(n, n + 1, n + 2, n, n + 2, n + 3);
    };
    const total = T.kind === 0 ? 1500 : 340 * T.s * T.s, ox = ctx.wind.dir.value.x * T.r * .14, oy = ctx.wind.dir.value.y * T.r * .14;
    for (let i = 0; i < total; i++) { // 树下密，往外稀，顺风一侧拖得远一点
      const a = R() * TAU, q = Math.pow(R(), .62), x = T.x + ox + Math.cos(a) * q * reach, y = T.y + oy + Math.sin(a) * q * reach, h = terrain.height(x, y), w = terrain.water(x, y), dense = 1 - smooth(.35, .95, q);
      if (w > h - .02) { if (R() < .62) { const f = flowAt(x, y), line = R() < .65; put(x, y, .6 + R() * .5, line ? Math.atan2(f.y, f.x) + (R() - .5) * .5 : R() * TAU, line ? 2 : 0, 0, .95, f, line ? .62 : 1); } continue; } // 花筏：顺着水流拉成一条条
      const path = onPath(x, y); if (path && path.d < -.1 && R() < .72) continue; // 路中间被踩散
      const cell = R() < dense ? (R() < .35 ? 3 : 1) : 0; put(x, y, .42 + R() * .28, R() * TAU, cell, .015 + R() * .02 + (path && path.d > .5 && R() < .55 ? .05 + R() * .09 : 0), .72 + .28 * dense);
      if (path && Math.abs(path.d) < .45 && R() < .8) put(x, y, .55 + R() * .25, path.yaw, 2, .03, 1, null, .55);
    }
    for (let i = 0; i < T.r * 26; i++) { // 花筏：离岸近的树，花瓣被水带着在附近水面拉成长条，越远越稀
      const a = R() * TAU, q = R(), x = T.x + Math.cos(a) * q * T.r * 3, y = T.y + Math.sin(a) * q * T.r * 3; if (R() < q * .8 || terrain.water(x, y) < terrain.height(x, y) + .04) continue;
      const f = flowAt(x, y); put(x, y, .8 + R() * .9, Math.atan2(f.y, f.x) + (R() - .5) * .35, R() < .8 ? 2 : 0, 0, .95 - q * .35, f, .45 + R() * .2);
    }
    for (let i = 0; i < reach * 26; i++) { // 水线：沿岸找到一边是地、一边是水的地方，顺着岸铺一条
      const a = R() * TAU, q = Math.sqrt(R()) * reach, x = T.x + Math.cos(a) * q, y = T.y + Math.sin(a) * q; let gx = 0, gy = 0, wet = 0, dry = 0;
      for (let j = 0; j < 8; j++) { const b = j * TAU / 8, sx = x + Math.cos(b) * .9, sy = y + Math.sin(b) * .9, inW = terrain.water(sx, sy) > terrain.height(sx, sy); if (inW) { wet++; gx += Math.cos(b); gy += Math.sin(b); } else dry++; }
      if (wet > 1 && dry > 1 && wet < 7) { const l = Math.hypot(gx, gy) || 1, inside = terrain.water(x, y) > terrain.height(x, y); put(x, y, .6 + R() * .3, Math.atan2(gx / l, -gy / l) + Math.PI, 2, .03, 1, inside ? V(1e-3, 0, 0) : null, .5); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('aFlow', new THREE.Float32BufferAttribute(W, 4)); g.setIndex(I); g.computeBoundingSphere(); g.boundingSphere.radius += 3;
    beds.push(g);
  });
  // 按 70 米一格合并，53 片变成几片
  const cells = new Map(); beds.forEach(g => { const c = g.boundingSphere.center, k = Math.floor(c.x / 70) + ',' + Math.floor(c.y / 70); cells.has(k) ? cells.get(k).push(g) : cells.set(k, [g]); });
  for (const [k, list] of cells) {
    const out = new THREE.BufferGeometry(); let nv = 0, ni = 0; for (const g of list) { nv += g.attributes.position.count; ni += g.index.count; }
    for (const [name, size] of [['position', 3], ['uv', 2], ['aFlow', 4]]) { const a = new Float32Array(nv * size); let o = 0; for (const g of list) { a.set(g.attributes[name].array, o); o += g.attributes[name].array.length; } out.setAttribute(name, new THREE.BufferAttribute(a, size)); }
    const ix = new Uint32Array(ni); let o = 0, base = 0; for (const g of list) { const a = g.index.array; for (let q = 0; q < a.length; q++) ix[o + q] = a[q] + base; o += a.length; base += g.attributes.position.count; g.dispose(); }
    out.setIndex(new THREE.BufferAttribute(ix, 1)); out.computeBoundingSphere(); const m = new THREE.Mesh(out, mat); m.name = '落花 ' + k; m.renderOrder = 3; group.add(m);
  }
  return group;
}

// ============================================================================ 组装
export async function createSakura(ctx) {
  const { scene, site, terrain, colliders, interact, fx, hero } = ctx, loader = new THREE.TextureLoader(), tex = (f, srgb) => loader.loadAsync(new URL('tex/' + f, base).href).then(t => { t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 4; return t; });
  const json = await get('sakura_bloom.json', base).then(r => r.json());
  const [bin, pack, col, msk, fcol, fmsk, lid, lsdf] = await Promise.all([fetchBin(json.bin, base), loadPack('sakura'), tex('TEX_M4_Sakura_Bloom_col.jpg', true), tex('TEX_M4_Sakura_Bloom_msk.png'), tex('TEX_M4_Sakura_Fallen_col.jpg', true), tex('TEX_M4_Sakura_Fallen_msk.png'), tex('TEX_M4_Woods_Leaf_id.png'), tex('TEX_M4_Woods_Leaf_sdf.png')]);
  const group = new THREE.Group(); group.name = '樱花'; scene.add(group);

  // 花簇数据：每簇 28 字节拆成四个属性；一簇五个顶点（四角加中心）、四个三角
  const bloom = { kinds: json.kinds.map(k => { const n = k.count, f = new Float32Array(bin, k.offset, n * 7), b = new Uint8Array(bin, k.offset, n * 28), P = new Float32Array(n * 4), A = new Float32Array(n * 20), N = new Int8Array(n * 20), C = new Int8Array(n * 20), M = new Uint8Array(n * 20), I = new Uint32Array(n * 12), geo = new THREE.BufferGeometry();
    for (let i = 0; i < n; i++) { P.set(f.subarray(i * 7, i * 7 + 4), i * 4); for (let v = 0; v < 5; v++) { const o = (i * 5 + v) * 4; for (let j = 0; j < 4; j++) { A[o + j] = P[i * 4 + j]; N[o + j] = b[i * 28 + 16 + j] << 24 >> 24; C[o + j] = b[i * 28 + 20 + j] << 24 >> 24; M[o + j] = b[i * 28 + 24 + j]; } } for (let e = 0; e < 4; e++) I.set([i * 5 + e, i * 5 + (e + 1) % 4, i * 5 + 4], (i * 4 + e) * 3); }
    for (const [key, a] of [['aN', N], ['aC', C], ['aM', M]]) geo.setAttribute(key, new THREE.BufferAttribute(a, 4, true)); geo.setAttribute('aP', new THREE.BufferAttribute(A, 4)); geo.setIndex(new THREE.BufferAttribute(I, 1)); return { ...k, P, geo }; }) };
  const maps = { col, msk, fcol, fmsk, lid, lsdf }, look = bloomMaterial(maps, true), spec = Object.values(pack.doc.materials)[0];

  // 水往哪边流：周围一圈水面高度最低的方向。按 6 米格子记住结果
  const flows = new Map(), still = { x: 0, y: 0 }, flowAt = (x, y) => {
    const k = Math.round(x / 6) * 8192 + Math.round(y / 6); let f = flows.get(k); if (f) return f; const w0 = terrain.water(x, y); if (w0 < terrain.NONE + 1) return still; let gx = 0, gy = 0;
    for (let i = 0; i < 16; i++) { const a = i * TAU / 16, w = terrain.water(x + Math.cos(a) * 9, y + Math.sin(a) * 9); if (w > terrain.NONE + 1) { gx += Math.cos(a) * (w0 - w); gy += Math.sin(a) * (w0 - w); } }
    const l = Math.hypot(gx, gy); f = l > 1e-4 ? { x: gx / l, y: gy / l } : { x: ctx.wind.dir.value.x * .3, y: ctx.wind.dir.value.y * .3 }; flows.set(k, f); return f;
  };
  // 斜伸的树形（kind 2，干向局部 +X 倾）附近有水就朝水伸出去；没有水按布局给的朝向
  const lean = c => { if (c.kind !== 2) return c.yaw; let sx = 0, sy = 0; for (let i = 0; i < 24; i++) for (const r of [5, 8, 11, 14]) { const a = i * TAU / 24, x = c.x + Math.cos(a) * r, y = c.y + Math.sin(a) * r; if (terrain.water(x, y) > terrain.height(x, y)) { sx += Math.cos(a) / r; sy += Math.sin(a) / r; } } return Math.hypot(sx, sy) > .05 ? Math.atan2(sy, sx) + (c.yaw / TAU - .5) * .7 : c.yaw; };

  const trees = [], marks = [], q = V(), R = rng(99), ONE = [1, 1, 0], wood = (k, l) => pack.objects[`WOOD_${k}_L${l}`].parts[0].geometry;
  for (const c of site.cherries) {
    const K = bloom.kinds[c.kind], s = c.s, yaw = lean(c), z = terrain.height(c.x, c.y) - .06, matrix = new THREE.Matrix4().compose(V(c.x, c.y, z), new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), yaw), V(s, s, s)), lo = V(...K.min), hi = V(...K.max);
    const T = { x: c.x, y: c.y, z, r: K.crown * s, h: K.height * s, kind: c.kind, s, yaw, cos: Math.cos(yaw), sin: Math.sin(yaw), trunk: K.trunk * s, matrix, mid: V(...K.centre).applyMatrix4(matrix), ball: new THREE.Sphere(lo.clone().add(hi).multiplyScalar(.5), lo.distanceTo(hi) * .5 + .8).applyMatrix4(matrix), foot: [0, 1].map(l => wood(c.kind, l).boundingSphere.clone().applyMatrix4(matrix)), lod: 0, cut: 1, near: 0, use: null, tint: V(1, .965 + R() * .06, .975 + R() * .045) }; trees.push(T);
    colliders.addCyl({ x: c.x, y: c.y, z0: z - 1, z1: z + T.h * .29, r: T.trunk });
    const at = V(c.x, c.y, z + 1), i = trees.length - 1; interact.add({ label: '摇一摇', pos: at, radius: T.trunk + 1.6, when: () => hero.state === undefined || hero.state === 'ground' || hero.state === 'idle', action: h => { h?.act?.('push', .9, at); shake(i, 1); } });
    if (c.kind === 0) { // 巨樱：根盘、低枝能坐，大枝能落脚
      for (const W of pack.walks) { const tri = []; for (let k = 0; k < W.tri.length; k += 3) { q.set(W.tri[k], W.tri[k + 1], W.tri[k + 2]).applyMatrix4(T.matrix); tri.push(q.x, q.y, q.z); } colliders.addWalk({ tri }); }
      for (const K2 of pack.marks) { const w2 = V(...K2.p).applyMatrix4(T.matrix), face = K2.yaw + yaw - Math.PI / 2, high = K2.props.high ?? .42; marks.push({ kind: K2.kind, name: K2.name, pos: w2, yaw: face });
        interact.add({ label: '坐一会儿', pos: w2.clone(), radius: K2.kind === 'perch' ? 1.6 : 1.15, when: () => hero.state === 'ground' && Math.abs(hero.pos.z - w2.z) < 1.1, action: h => h?.sit?.(w2.clone().sub(V(0, 0, high)), face) }); }
    }
  }
  // 同一树形的树合成几批：花簇分近、远两批（远的只交前一半顶点），树干按两级精度各一批。主画面、倒影、投影各自挑镜头里的树
  // 主画面按距离取前一段；倒影再减一半；投影只取三成多，阳光能从缝里漏下来，地上才有花影
  const bloomUse = far => (T, pass) => { if (!T.cut) return null; if (pass === 'shadow') { const f = Math.min(.34, T.cut); return far ? [f, .92 * Math.pow(Math.max(f, .06) / .34, -.5), 0] : null; } const f = pass === 'main' ? T.cut : T.cut * .5; return f <= .5 === far ? [f, Math.min(2.5, Math.pow(f, -.5)), smooth(.80, .40, f) * 1.01] : null; };
  const stand = (o, setup) => { const { m, fill } = makeStand(o); m.onBeforeRender = (_, __, cam) => { setup?.(o.material); fill(o.material, cam, cam === ctx.camera ? 'main' : 'mirror'); }; if (o.cast !== false) m.onBeforeShadow = (_, __, ___, sun) => { setup?.(o.depth); fill(o.depth, sun, 'shadow'); }; group.add(m); };
  bloom.kinds.forEach((K, kind) => { const all = trees.filter(T => T.kind === kind); for (let i = 0; i < all.length; i += STAND) {
    const some = all.slice(i, i + STAND), count = mat => { mat.uniforms.uCount.value = K.count; }, span = f => Math.ceil(K.count * f) * 12;
    for (const far of [false, true]) stand({ name: '花簇' + (far ? '远' : '近') + kind, geometry: K.geo, material: look, depth: far ? bloomMaterial(maps, false) : null, trees: some, ball: T => T.ball, use: bloomUse(far), span, cast: far, order: -1 }, count);
    for (const l of [0, 1]) stand({ name: '树干' + kind + l, geometry: wood(kind, l), material: barkMaterial(spec), depth: barkDepth(), trees: some, ball: T => T.foot[l], use: T => T.cut && T.lod === l ? ONE : null });
  } });
  const petals = makePetals(ctx, trees, bloom, flowAt), carpet = makeCarpet(ctx, trees, maps, flowAt); group.add(petals.mesh, carpet);
  if (ctx.NO_MIRROR !== undefined) { petals.mesh.layers.set(ctx.NO_MIRROR); carpet.children.forEach(m => m.layers.set(ctx.NO_MIRROR)); }

  let slot = 0; const lastShake = trees.map(() => -9);
  function shake(i, strength = 1) {
    const T = trees[i]; if (!T) return; const t = ctx.wind.time.value; shakes.value[slot].set(T.x, T.y, .34 * strength, t); slot = (slot + 1) % HITS; lastShake[i] = t;
    petals.from(T, Math.round((T.kind === 0 ? 620 : 260) * strength), 1.6, hero.pos); fx.emit('sound', { id: 'rustle', pos: T.mid, gain: clamp(.4 + strength * .5, 0, 1) });
  }
  fx.on('petals', petals.burst);

  const eye = V(), focus = V();
  function update(dt, t) {
    stepTones(); ctx.camera.getWorldPosition(eye); const zoom = Math.tan(ctx.camera.fov * Math.PI / 360) / .364;
    const hs = hero.vel.length(); heroAt.value.set(hero.pos.x, hero.pos.y, hero.pos.z + .8, hs > .2 ? 1.1 + Math.min(hs, 14) * .06 : .9);
    for (let i = 0; i < trees.length; i++) {
      const T = trees[i], d = Math.max(0, eye.distanceTo(T.mid) - T.r * .75) * zoom; T.cut = d > 1500 ? 0 : clamp(19 / Math.max(d, 1), .30, 1); // 一公里半以外看不出是樱花了，不画
      T.near = d; T.lod = (T.lod ? d > 34 : d > 38) ? 1 : 0;
      // 飞着穿过树冠：枝条一抖，撞下一把花
      if (hs > 3 && t - lastShake[i] > .7 && hero.pos.z > T.z + T.h * .28 && hero.pos.distanceTo(T.mid) < T.r * .85) shake(i, .28);
    }
    focus.copy(eye); if (eye.distanceTo(hero.pos) < 60) focus.lerp(hero.pos, .6); petals.step(dt, t, focus);
  }
  return { group, update, trees, shake, marks, petals };
}

// 测试台：kind=0..3 单树，all=1 一小片林子，all=site 正式布局的全部 53 棵（平地上，量耗时用）；hero=x,y,vx,vy 让主角占位匀速跑过；pond=1 在 +X 侧假装有一条往 +Y 流的水
export async function bench(ctx) {
  const p = ctx.params, kind = +(p.get('kind') || 0), all = p.get('all') === '1';
  const cherries = all ? [[0, 0, 0, 1, .6], [1, 14, -9, 1, 2.1], [2, 13, 6, 1.05, .3], [3, -15, -8, 1, 1.2], [2, -14, 9, .92, 4], [1, 3, 17, 1.1, 5.2], [3, 24, -1, .95, 3], [1, -25, 1, .9, .8], [3, 9, -21, 1.05, 2.6]].map(([k, x, y, s, yaw]) => ({ kind: k, x, y, s, yaw })) : [{ kind, x: 0, y: 0, s: 1, yaw: +(p.get('yaw') || 0) }];
  const site = p.get('all') === 'site' ? ctx.site : { ...ctx.site, cherries, paths: all ? [{ w: 1.7, p: [[-30, -13], [-8, -12], [8, -14], [30, -16]] }] : [] };
  const pond = p.get('pond') === '1', terrain = pond ? { ...ctx.terrain, height: x => x > 5 ? -.5 : 0, water: (x, y) => x > 5 ? .01 - y * 1e-5 : -1e4 } : ctx.terrain;
  if (pond) { const m = new THREE.Mesh(new THREE.PlaneGeometry(60, 200).translate(35, 0, 0), paintMaterial({ flat: '#52A6CC' })), n = m.geometry.attributes.position.count; m.geometry.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(n * 4).fill(128), 4, true)); m.geometry.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(n * 4), 4, true)); m.position.z = .01; ctx.scene.add(m); }
  // 测试台直接画到画布，花缘的半覆盖会把网页底色透上来；正式页面先画到后期画布，没有这个问题。最后补一遍，只把透明度填满
  const seal = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.ZeroFactor, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }' })); seal.frustumCulled = false; seal.renderOrder = 1e6; ctx.scene.add(seal);
  const api = await createSakura({ ...ctx, site, terrain }); ctx.sakura = api; const run = (p.get('hero') || '').split(',').map(Number);
  if (run.length === 4) { ctx.hero.pos.set(run[0], run[1], +(p.get('hz') || 0)); ctx.hero.vel.set(run[2], run[3], 0); ctx.hero.state = p.get('hz') ? 'fly' : 'ground'; ctx.hero.clearance = +(p.get('hz') || 0); const b = new THREE.Mesh(new THREE.CapsuleGeometry(.22, .9, 6, 12).rotateX(Math.PI / 2).translate(0, 0, .72), new THREE.MeshBasicMaterial({ color: '#DF9E32' })); ctx.scene.add(b); ctx.dummy = b; }
  return { ...api, update(dt, t) { if (ctx.dummy) { ctx.hero.pos.addScaledVector(ctx.hero.vel, dt); ctx.dummy.position.copy(ctx.hero.pos); } api.update(dt, t); } };
}
