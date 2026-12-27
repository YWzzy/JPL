import * as THREE from 'three';
import { loadPack } from './pack.js';
import { paintMaterial, tile } from './paint.js';
import { bindLight, light, lightGLSL } from './light.js';
import { siteGLSL } from './land.js';

// 枫树：河口湖北岸的红叶回廊。树形来自 scripts/m16_momiji.py 的 maple 包（四种，各两级精度），种在哪、朝哪、偏什么颜色写在场地包的 MARK_maple 里。
// 叶子是一片片“小枝”卡片，图上只有形状：r 叶形距离场，g 每片叶子一个号，b 叶脉深浅（近 0 是细枝）。颜色全在这里算：按季节、按树、按枝、按叶四级错开。
// 冬天按叶子的号一片片落掉，只剩细枝；远处两级精度之间原地溶解着换，大小不变。飘下来的叶子在显卡上算，只有秋天有。
// 包和场地一起，走近一公里半才下载；传送过来之前也一起等。
const SITES = ['momiji'], LOAD = 1500, SWAP = [44, 58], WOOD = 52, FALL = 340, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 0, 1), LEAF = 'TEX_M16_momiji_Leaf.png';
// 秋色由红到绿的一条带：0 深红、1 还没变的黄绿（m16_momiji.py 的 HUES 是同一份）
const HUES = [[0, '#A8202B'], [.17, '#D0352A'], [.34, '#E8622B'], [.52, '#F0913A'], [.68, '#F0B848'], [.84, '#CDBF50'], [1, '#8FA845']], lin = hex => { const c = new THREE.Color(hex); return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`; };
const HUE = `vec3 mpHue(float h) { h = clamp(h, 0.0, 1.0); vec3 c = ${lin(HUES[0][1])}; ${HUES.slice(1).map(([p, c], i) => `c = mix(c, ${lin(c)}, smoothstep(${HUES[i][0].toFixed(3)}, ${p.toFixed(3)}, h));`).join(' ')} return c; }`;
// 这片叶子冬天落没落：号越小越先落，留百分之三挂着
const GONE = 'float mpGone(float id, float card, float seed) { return step(fract(id * 7.31 + card * 3.7), smoothstep(seed * .4, seed * .4 + .6, wbYear.w) * .97 + (wbYear.w > .001 ? .001 : -1.0)); }';

// 地灯：两岸七米一盏，错开半格，灯头朝斜上方（位置、朝向和 m16_momiji.py 的 LAMPS、works 是同一份）。灯多，页面同时只算六盏，所以按坐标直接算：
// 哪一片叶子、哪一截树干离最近几盏多远、在不在光锥里。uSite 是场地的位置和朝向，uLit 是 0 的地方（湖岸上零星的枫树）没有灯
const LAMP = `uniform vec4 uSite; uniform float uSiteZ, uLit;
  vec3 mpIn(vec3 p) { vec2 q = p.xy - uSite.xy; return vec3(dot(q, uSite.zw), dot(q, vec2(-uSite.w, uSite.z)), p.z - uSiteZ); }
  vec3 mpAt(float s, float k) { float y = 7.0 * k + (s < 0.0 ? 0.0 : 3.5); return vec3(.55 * sin(y * .055 + .6) + s * 5.32, y, 1.16); }
  float mpLamp(vec3 p, vec3 n, float wrap) { if (uLit < .5) return 0.0; vec3 q = mpIn(p), m = vec3(dot(n.xy, uSite.zw), dot(n.xy, vec2(-uSite.w, uSite.z)), n.z); float sum = 0.0;
    for (int i = 0; i < 6; i++) { float s = i < 3 ? -1.0 : 1.0, k = clamp(floor((q.y - (s < 0.0 ? 0.0 : 3.5)) / 7.0 + .5) + float(i % 3) - 1.0, -6.0, s < 0.0 ? 6.0 : 5.0); vec3 l = q - mpAt(s, k); float d = max(length(l), .25); l /= d; sum += smoothstep(-.05, .80, dot(l, vec3(s * .497, 0.0, .868))) / (1.0 + d * d * .050) * (wrap + (1.0 - wrap) * max(dot(m, -l), 0.0)); }
    return sum; }`;
const place = s => ({ uSite: { value: new THREE.Vector4(s.x, s.y, Math.cos(s.yaw), Math.sin(s.yaw)) }, uSiteZ: { value: s.z }, uLit: { value: s.own ? 0 : 1 } });

function leafMaterial(map, far, s) {
  const mat = paintMaterial({ name: '枫叶' + (far ? '远' : ''), map, side: 'double', cap: .75, uniforms: { uFar: { value: far }, ...place(s) },
    helpers: `${HUE} ${GONE} ${LAMP.replace(/uniform [^;]+;\s*/g, '')} varying vec4 vTree; varying float vGone;`,
    vert: 'vTree = aTree; vGone = smoothstep(uSwap.x, uSwap.y, distance(cameraPosition, (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 5.0, 1.0)).xyz));',
    body: `float mpA = clamp((tx.r - .5) / max(fwidth(tx.r) * 1.1, .02) + .5, 0.0, 1.0), twig = 1.0 - smoothstep(.10, .20, tx.b); mpA *= mix(1.0, twig, mpGone(tx.g, wbTint.b, vTree.y)); mpA *= wbDissolve(mix(1.0 - vGone, vGone, uFar)) * smoothstep(.35, 1.1, d); if (mpA < .06) discard;
      if (!gl_FrontFacing) N = -N; float h = vTree.x + (wbTint.r - .5) * .62 + (tx.g - .5) * .22, late = clamp(vTree.y * .45 + (1.0 - wbTint.g) * .35 + tx.g * .2, 0.0, 1.0), top = wbTint.g;
      vec3 sp = mix(vec3(.262, .470, .060), vec3(.480, .640, .120), clamp(.2 + top * .5 + (tx.g - .5) * .5, 0.0, 1.0)); sp = mix(sp, vec3(.540, .230, .075), smoothstep(.30, .08, vTree.x) * smoothstep(.45, .95, top) * .55);
      vec3 su = mix(vec3(.058, .165, .034), vec3(.170, .330, .058), clamp(top * .7 + (tx.g - .5) * .5, 0.0, 1.0)), au = mpHue(h), wi = vec3(.260, .150, .085) * (.7 + .6 * tx.g);
      vec3 lf = mix(sp, su, wbTurn(wbYear.y, late)); lf = mix(lf, au, wbTurn(wbYear.z, late)); lf = mix(lf, wi, wbTurn(wbYear.w, late)); lf = mix(lf, sp, wbYear.x > .999 ? 1.0 : 0.0);
      base = mix(lf * (.44 + .80 * tx.b), vec3(.105, .072, .052), twig); brk = clamp(.5 + (tx.g - .5) * .62 + (wbTint.b - .5) * .30, 0.0, 1.0); wear = 0.0; occ *= .72;`,
    // 仰头看：薄薄一层叶子透着光，颜色更艳；迎着太阳看边上亮成一片。夜里树根的地灯从下往上照
    tail: `float lum = dot(c, vec3(.333)) / max(dot(base, vec3(.333)), .001), sunny = smoothstep(.40, .95, lum), leafy = (1.0 - twig) * (1.0 - wbWhite); vec3 ray = normalize(P - cameraPosition);
      c = mix(c, base * mix(wbMid, wbLight, .55) * 1.10, leafy * smoothstep(-.05, .45, ray.z) * (.62 - .38 * occ) * (1.0 - wbNight)); c += base * wbSunCol * leafy * pow(max(dot(ray, wbSunDir), 0.0), 4.0) * (.35 + 1.1 * sunny) * (1.0 - occ * .6) * (1.0 - wbNight);
      float hi = max(P.z - vTree.z, 0.0); float up = wbNight > .01 ? mpLamp(P, N, .62) : 0.0; c += base * wbNight * (1.15 - .5 * occ) * smoothstep(.0, 1.2, hi) * (vec3(1.55, .92, .42) * exp(-max(hi - 3.0, 0.0) * .17) * (.55 + .55 * smoothstep(.5, -.6, N.z)) * (uLit > .5 ? .34 : 1.0) + vec3(2.60, 1.42, .52) * min(up, 1.1) * (.70 + .5 * tx.b)) / max(wbLampMul(P).r * .8, 1.0); diffuseColor.a = mpA;` });
  mat.alphaToCoverage = true; const hook = mat.onBeforeCompile; mat.userData.uniforms.uSwap = { value: new THREE.Vector2(...SWAP) };
  mat.onBeforeCompile = s => { hook(s); s.vertexShader = 'attribute vec4 aTree; uniform vec2 uSwap; varying vec4 vTree; varying float vGone;\n' + s.vertexShader; }; return mat;
}
// 树干：夜里被脚边的地灯从下往上照亮，越往上越暗
const barkMaterial = (from, s) => { const o = from.userData.paint; return paintMaterial({ ...o, name: '枫树干', uniforms: { ...(o.uniforms || {}), ...place(s) }, helpers: (o.helpers || '') + LAMP.replace(/uniform [^;]+;\s*/g, ''), tail: (o.tail || '') + `if (wbNight > .01) c += base * vec3(3.10, 1.62, .62) * wbNight * min(mpLamp(P, N, .30), 1.2) * (.72 + .55 * brk) / max(wbLampMul(P).r * .8, 1.0);` }); };

// 溪水：浅、透明，看得见河床的卵石。水面映着头顶的树冠和天，流得急的地方起细纹，跌水底下翻白；夜里一盏盏地灯在水里拖成一道道竖的光。
// 网格的 uv 是（离中线几米, 沿沟的 y），aAux.x 是白沫多少（scripts/m16_momiji.py 的 water）
const brookMaterial = (ctx, s) => new THREE.ShaderMaterial({ name: '溪水', transparent: true, uniforms: bindLight({ ...ctx.water.shared, ...place(s) }),
  vertexShader: 'attribute vec4 aAux; varying vec3 vP; varying vec2 vUv; varying float vFoam; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vUv = uv; vFoam = aAux.x; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: `${lightGLSL}${siteGLSL}${ctx.water.glsl} ${LAMP} ${HUE} varying vec3 vP; varying vec2 vUv; varying float vFoam;
    void main() {
      vec3 V = normalize(cameraPosition - vP); vec2 p = vP.xy; float t = wbTime, d = distance(cameraPosition, vP), near = 1.0 - smoothstep(14.0, 46.0, d), ac = vUv.x, al = vUv.y, vis = wbVis(vP, vec3(0.0, 0.0, 1.0));
      float a = texture2D(wbDab, vec2(ac / 1.3, (al + t * .42) / 4.2)).r, b = texture2D(wbDab, vec2(ac / .62 + .37, (al + t * .72) / 2.1 + .2)).r, e = texture2D(wbBrush, vec2(ac * 1.1, al * .8 + t * .55)).r; vec2 wob = vec2(a - .5, b - .5);
      vec3 N = normalize(vec3(wob * (.20 + .35 * vFoam), 1.0)); float fres = clamp(.05 + pow(1.0 - max(dot(V, N), 0.0), 3.2) * 1.05, 0.0, 1.0); vec3 R = reflect(-V, N); R.z = max(R.z, .10);
      vec3 hit = vP + R * (4.8 / R.z); float gap = wbSnN(hit.xy * .42 + 3.0) * .62 + wbSnN(hit.xy * 1.7) * .38, crown = smoothstep(.34, .47, gap) * (1.0 - .82 * wbYear.w) * exp(-max(length(hit.xy - p) - 14.0, 0.0) * .02);
      vec3 leaf = vec3(.360, .540, .085) * wbYear.x + vec3(.105, .240, .045) * wbYear.y + mpHue(wbSnN(hit.xy * .13 + 7.0) * 1.1 - .08) * wbYear.z + vec3(.200, .150, .115) * wbYear.w; vec3 sky = mix(wbSkyLow, wbSkyMid, clamp(R.z * 1.5, 0.0, 1.0)), over = leaf * (mix(wbShade * 1.1, wbLight, .42 + .30 * step(.56, gap)) * (1.0 - .75 * wbNight) + vec3(1.05, .56, .22) * (.45 + .75 * smoothstep(.40, .75, gap)) * wbNight);
      vec3 refl = mix(sky, over, crown); float spark = 0.0;
      if (wbNight > .01) { vec3 q = mpIn(vP), r = vec3(dot(R.xy, uSite.zw), dot(R.xy, vec2(-uSite.w, uSite.z)), R.z); float ra = atan(r.y, r.x), re = asin(clamp(r.z, -1.0, 1.0)), dir = r.y < 0.0 ? -1.0 : 1.0;
        for (int i = 0; i < 12; i++) { float s = i < 6 ? -1.0 : 1.0, k = floor((q.y - (s < 0.0 ? 0.0 : 3.5)) / 7.0 + .5) + dir * (float(i % 6) - 1.0); if (k < -6.0 || k > (s < 0.0 ? 6.0 : 5.0)) continue; vec3 l = mpAt(s, k) + vec3(s * .1, 0.0, .25) - q; float w = abs(atan(l.y, l.x) - ra); w = min(w, 6.28318 - w); float h = re - atan(l.z, length(l.xy)); spark += exp(-w * w * 260.0) * exp(-h * h * 9.0) * step(.40, b * .6 + e * .4) * 1.3 / (1.0 + dot(l, l) * .004); } }
      vec3 body = vec3(.070, .170, .150) * mix(wbShade * 1.3, wbLight, .25 + .75 * vis) * (1.0 - .45 * wbNight); vec3 white = mix(mix(wbShade * 1.8, wbSkyLow * .64, .45), wbLight * vec3(.92, .95, .94), vis); white = mix(white, white * .5 + vec3(.42, .27, .12) * min(mpLamp(vP, vec3(0.0, 0.0, 1.0), .8) * 2.2, 1.0), wbNight);
      float k0 = .16 + .08 * (1.0 - e), k1 = fres * .86, line = wbCut2(b * .62 + a * .38, .66) * .30 * near * (.4 + .6 * vis), foam = max(wbRingLines(p), wbBathe(p)) * .85;
      foam = max(foam, smoothstep(.62 - .42 * vFoam, .72 - .42 * vFoam, b * .55 + e * .45) * smoothstep(.10, .55, vFoam) * .92); foam = max(foam, smoothstep(.80, 1.0, vFoam) * wbCut2(texture2D(wbDab, vec2(ac / .5, (al + t * 1.6) / 3.0)).r, .40) * .95);
      float al0 = clamp(k0 + k1 * (1.0 - k0) + line, 0.0, 1.0); vec3 c = (body * k0 * (1.0 - k1) + refl * k1 + white * line) / max(k0 * (1.0 - k1) + k1 + line, 1e-3); float vv = min(spark, 1.6); c += vec3(1.45, .86, .34) * vv * wbNight / max(al0, .25) * .8; c += wbSunCol * smoothstep(.60, .78, pow(max(dot(reflect(-V, normalize(vec3(wob * .8, 1.0))), wbSunDir), 0.0), 90.0)) * vis * .8;
      c = mix(c, white, foam); gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), clamp(max(max(al0, foam), min(vv, 1.0) * .85 * wbNight), 0.0, 1.0));
      #include <colorspace_fragment>
    }` });
const depthMaterial = map => new THREE.ShaderMaterial({ name: '枫叶投影', side: THREE.DoubleSide, uniforms: { uMap: { value: map }, wbYear: light.wbYear },
  vertexShader: 'attribute vec4 aTree, aCol; varying vec2 vUv, vK; void main() { vUv = uv; vK = vec2(aCol.b * aCol.b * 4.0, aTree.y); gl_Position = projectionMatrix * viewMatrix * modelMatrix * instanceMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D uMap; uniform vec4 wbYear; varying vec2 vUv, vK; ${GONE} void main() { vec3 t = texture2D(uMap, vUv).rgb; if (t.r < .5 || (t.b > .15 && mpGone(t.g, vK.x, vK.y) > .5)) discard; gl_FragColor = vec4(1.0); }` });

// 飘下来的叶子：每片一个固定的落点，从树冠底下摇摇晃晃落到地面，在地上躺一小会儿再换一片
function makeFall(rows) {
  const g = new THREE.InstancedBufferGeometry(), P = [0, 0, 0], I = [], a = [0, .33, .70, 1.05, 1.45, 2.35, Math.PI, -2.35, -1.45, -1.05, -.70, -.33], q = [1, .42, .92, .40, .72, .26, .16, .26, .72, .40, .92, .42]; a.forEach((t, i) => { P.push(q[i] * Math.cos(t), q[i] * Math.sin(t), .22 * q[i] * q[i]); I.push(0, i + 1, (i + 1) % 12 + 1); });
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.setAttribute('aFrom', new THREE.InstancedBufferAttribute(new Float32Array(rows.flatMap(r => r.slice(0, 4))), 4)); g.setAttribute('aMore', new THREE.InstancedBufferAttribute(new Float32Array(rows.flatMap(r => r.slice(4, 6))), 2)); g.instanceCount = rows.length;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '飘落的枫叶', side: THREE.DoubleSide, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} ${HUE} attribute vec4 aFrom; attribute vec2 aMore; varying vec3 vC, vP;
      vec3 turn(vec3 v, vec3 k, float t) { float c = cos(t); return v * c + cross(k, v) * sin(t) + k * dot(k, v) * (1.0 - c); }
      void main() { // aFrom：落点 xy、地面高、从多高落；aMore：随机数、色相
        float s = aMore.x, len = aFrom.w / (.62 + .5 * fract(s * 7.3)) + 4.0, t = wbTime / len + s * 17.0, k = fract(t) * len, air = len - 4.0, f = min(k / air, 1.0), on = step(s, wbYear.z * 1.02 - .02), size = (.042 + .024 * fract(s * 31.0)) * on;
        float up = 1.0 - f, w = wbTime * (1.1 + s) + s * 40.0; vec3 c = vec3(aFrom.xy, aFrom.z + .02 + up * aFrom.w); c.xy += wbWindDir * wbWindPower * up * aFrom.w * .22 + vec2(sin(w), cos(w * .83 + s * 9.0)) * .42 * smoothstep(0.0, .12, up); c.z += .10 * sin(w * 2.0) * smoothstep(0.0, .1, up);
        vec3 axis = normalize(vec3(sin(s * 91.0), cos(s * 57.0), sin(s * 33.0) * .6)), p = position; float spin = (wbTime * (1.6 + 2.2 * fract(s * 13.0))) * smoothstep(0.0, .06, up); p = mix(turn(p, axis, spin), p.xyz * vec3(cos(s * 40.0), cos(s * 40.0), .5) + vec3(-p.y, p.x, 0.0) * sin(s * 40.0), 1.0 - smoothstep(0.0, .05, up));
        vP = c + p * size; float vis = wbVis(vP + vec3(0.0, 0.0, .05), UPZ), gone = smoothstep(len, len - .8, k) * smoothstep(0.0, .5, k); vC = mpHue(aMore.y + (fract(s * 5.0) - .5) * .3) * mix(wbMid * .78, wbLight, vis) * (1.0 - .35 * wbNight) + mpHue(aMore.y) * vec3(1.1, .66, .30) * wbNight * .5; gl_Position = gone < .02 || on < .5 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(vP, 1.0);
      }`.replace('UPZ', 'vec3(0.0, 0.0, 1.0)'),
    fragmentShader: `${lightGLSL} varying vec3 vC, vP; void main() { gl_FragColor = vec4(wbHaze(vC, vP, cameraPosition), 1.0);
      #include <colorspace_fragment>
    }` })); m.frustumCulled = false; m.castShadow = false; m.name = '飘落的枫叶'; return m;
}

export async function createMaples(ctx) {
  const { scene, camera, colliders, terrain, fx, hero } = ctx, f = terrain.fuji, S = ctx.parts.fujitown?.sights, sites = SITES.map(id => S?.all.find(s => s.id === id)).filter(Boolean), group = new THREE.Group(); group.name = '枫树'; scene.add(group); if (!sites.length) return { group, update() {} };
  const ready = S.ready, raise = async s => {
    // 先等场地自己的地面登记好，飘叶的落点才量得准；场地里的溪水换成自己的材质
    await ready(s.x, s.y); { const wet = []; s.near?.traverse(m => { if (m.isMesh && /^WATER_nashigawa/.test(m.name)) wet.push(m); }); if (wet.length) { const mat = brookMaterial(ctx, s); for (const m of wet) m.material = mat; } }
    const [pack, place] = await Promise.all([loadPack('maple'), s.own ? { marks: s.own.map(o => ({ kind: 'maple', p: [o.x - s.x, o.y - s.y, o.z - s.z], yaw: o.yaw, props: o })) } : loadPack(s.id)]), map = tile(LEAF, false); await map.userData.ready; const looks = [leafMaterial(map, 0, s), leafMaterial(map, 1, s)], barks = new Map(), bark = m => { if (!barks.has(m)) barks.set(m, barkMaterial(m, s)); return barks.get(m); }, depth = depthMaterial(map), g = new THREE.Group(); g.name = s.name + '枫树'; g.visible = false; group.add(g);
    const base = new THREE.Matrix4().makeRotationZ(s.yaw).setPosition(s.x, s.y, s.z), q = new THREE.Quaternion(), trees = place.marks.filter(m => m.kind === 'maple').map((m, i) => { const at = V(...m.p).applyMatrix4(base), yaw = m.yaw + s.yaw, k = m.props.s || 1; return { at, yaw, s: k, form: m.props.form, hue: m.props.hue, seed: (i * .61803) % 1, m: new THREE.Matrix4().compose(at, q.setFromAxisAngle(UP, yaw), V(k, k, k)) }; });
    // 树干：三截圆柱跟着干的斜度走
    for (const T of trees) for (const m of pack.marks) if (m.kind === 'trunk' && m.props.form === T.form) { const p = V(...m.p).applyMatrix4(T.m); colliders.addCyl({ x: p.x, y: p.y, z0: p.z - (m.p[2] < .1 ? .5 : .02), z1: p.z + .82 * T.s, r: m.props.r * T.s }); }
    const sets = []; for (const form of new Set(trees.map(T => T.form))) { const own = trees.filter(T => T.form === form); for (const lod of [0, 1]) for (const kind of ['leaf', 'wood']) { const o = pack.objects[`${form}_${kind}${lod}`]; if (!o) continue; const part = o.parts[0], leaf = kind === 'leaf', geo = leaf ? part.geometry.clone() : part.geometry, tag = leaf ? new THREE.InstancedBufferAttribute(new Float32Array(own.length * 4), 4) : null; if (leaf) geo.setAttribute('aTree', tag);
      const mesh = new THREE.InstancedMesh(geo, leaf ? looks[lod] : bark(part.material), own.length); mesh.name = `枫树/${form}/${kind}${lod}`; mesh.castShadow = true; mesh.frustumCulled = false; mesh.count = 0; mesh.layers.set(ctx.NO_MIRROR); if (leaf) mesh.customDepthMaterial = depth; g.add(mesh); sets.push({ own, lod, leaf, mesh, tag, key: '' }); } }
    // 飘叶的落点：头顶真有叶子的地方才落
    const rnd = (seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; })(77), rows = []; for (let i = 0; i < FALL * 4 && rows.length < FALL; i++) { const T = trees[Math.floor(rnd() * trees.length)], a = rnd() * 6.283, r = Math.sqrt(rnd()) * 4.6 * T.s, o = T.form === 'slim' ? 0 : 2 * T.s, x = T.at.x + Math.cos(T.yaw) * o + Math.cos(a) * r, y = T.at.y + Math.sin(T.yaw) * o + Math.sin(a) * r, top = T.at.z + (4.2 + rnd() * 3.4) * T.s, z = colliders.floor(x, y, T.at.z + 3.2, 0); if (top - z > 2.5) rows.push([x, y, Math.max(z, terrain.water(x, y)), top - z, rnd(), T.hue]); }
    const fall = makeFall(rows); fall.layers.set(ctx.NO_MIRROR); g.add(fall); return { s, g, trees, sets, fall };
  };
  const done = [], jobs = new Map(), get = s => { if (!jobs.has(s)) jobs.set(s, raise(s).then(r => { done.push(r); step(r, true); }).catch(e => console.warn(`「${s.name}」的枫树没有载入：`, e))); return jobs.get(s); };
  // 传送过来时，场地和枫树一起等齐了再露面
  S.ready = (x, y) => Promise.all([ready(x, y), ...sites.filter(s => Math.hypot(s.x - x, s.y - y) < s.r + 260).map(get)]);
  const m4 = new THREE.Matrix4(), step = (r, force) => { // 按远近分到两级里：交接的那一段两级都画，各自溶解
    const e = camera.position; for (const q of r.sets) { const list = q.own.filter(T => { const d = Math.hypot(T.at.x - e.x, T.at.y - e.y, T.at.z + 5 * T.s - e.z); return q.leaf ? (q.lod ? d > SWAP[0] - 1 : d < SWAP[1] + 1) : q.lod ? d >= WOOD : d < WOOD; }), key = list.map(T => T.seed.toFixed(4)).join(); if (key === q.key && !force) continue; q.key = key; q.mesh.count = list.length; q.mesh.visible = list.length > 0; list.forEach((T, i) => { q.mesh.setMatrixAt(i, T.m); q.tag?.setXYZW(i, T.hue, T.seed, T.at.z, 0); }); q.mesh.instanceMatrix.needsUpdate = true; if (q.tag) q.tag.needsUpdate = true; }
  };
  let kick = 0, hush = 0;
  return { group, sites: done, update(dt) {
    // 别的模块（湖岸）要种的枫树记在 f.mapleAt，一处一组
    if (f.mapleAt?.length) for (const o of f.mapleAt.splice(0)) { const g = sites.find(s => s.own && Math.hypot(s.x - o.x, s.y - o.y) < 60); if (g) g.own.push(o); else sites.push({ id: 'maple' + sites.length, name: '岸边', x: o.x, y: o.y, z: o.z, yaw: 0, r: 30, own: [o] }); }
    const e = camera.position; for (const s of sites) if (Math.hypot(s.x - e.x, s.y - e.y) < LOAD + s.r) get(s);
    for (const r of done) {
      r.g.visible = r.s.own ? Math.hypot(e.x - r.s.x, e.y - r.s.y) < 700 : !!r.s.near?.visible; if (!r.g.visible) continue; step(r); r.fall.visible = light.wbYear.value.z > .02 && Math.hypot(e.x - r.s.x, e.y - r.s.y, e.z - r.s.z) < 180;
      const p = hero?.pos; if (!p || Math.hypot(p.x - r.s.x, p.y - r.s.y) > r.s.r + 6) continue; const sp = Math.hypot(hero.vel.x, hero.vel.y);
      // 跑过厚厚的落叶，脚边带起几片；飞进树冠，枝叶沙沙响
      if (hero.state === 'ground' && sp > 2.4 && light.wbYear.value.z > .4 && (kick -= dt) < 0) { kick = .13; fx?.emit('petals', { pos: p, n: 12, v: hero.vel }); }
      if ((hush -= dt) < 0 && sp > 1.5 && p.z > r.s.z + 3.2 && r.trees.some(T => Math.hypot(T.at.x + Math.cos(T.yaw) * 2 * T.s - p.x, T.at.y + Math.sin(T.yaw) * 2 * T.s - p.y) < 5 * T.s && p.z < T.at.z + 9.6 * T.s)) { hush = .4; fx?.emit('sound', { id: 'rustle', pos: p, gain: Math.min(1, .3 + sp * .05) }); }
    }
  } };
}
