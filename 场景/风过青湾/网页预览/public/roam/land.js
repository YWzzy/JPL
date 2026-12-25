import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { loadTile, meanColor } from '../flora.js';
import { tile } from './paint.js';

// 地表：沿用 M1 的地形网格和颜色图，重画着色。颜色图 1.4 m 一个像素，近看会糊，所以只拿它判断“这里是草、岩、雪还是沙”，
// 交界用笔触贴图打碎成利落的边，质感全部来自可平铺的手绘贴图。路、花带、落花由场地图（site mask）给出。
export const SITE_SPAN = 300, SITE_AT = [-52, 20], SITE_PX = 2048;

// 场地图：R 裸地（路、屋内），G 花更密，B 落花。从 site.json 现画，改布局不用重新出图。
export function siteMask(site, shapes = { polys: [], circles: [] }, marks = []) {
  const layer = () => { const c = Object.assign(document.createElement('canvas'), { width: SITE_PX, height: SITE_PX }), x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = '#000'; x.fillRect(0, 0, SITE_PX, SITE_PX); const k = SITE_PX / SITE_SPAN; x.setTransform(k, 0, 0, k, (SITE_SPAN / 2 - SITE_AT[0]) * k, (SITE_SPAN / 2 - SITE_AT[1]) * k); x.lineCap = x.lineJoin = 'round'; return x; };
  const R = layer(), G = layer(), B = layer(), curve = p => new THREE.SplineCurve(p.map(q => new THREE.Vector2(...q))).getSpacedPoints(p.length * 14);
  const stroke = (x, pts, w, a) => { x.globalAlpha = a; x.lineWidth = w; x.strokeStyle = '#fff'; x.beginPath(); pts.forEach((q, i) => i ? x.lineTo(q.x, q.y) : x.moveTo(q.x, q.y)); x.stroke(); };
  const blob = (x, cx, cy, r, a) => { x.globalAlpha = 1; const g = x.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, `rgba(255,255,255,${a})`); g.addColorStop(.55, `rgba(255,255,255,${a * .62})`); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.beginPath(); x.arc(cx, cy, r, 0, 7); x.fill(); };
  // 路：由外到里一层层加，得到两侧柔、中间实的坡度，着色时再用笔触切出边
  for (const path of site.paths) { const pts = curve(path.p); for (let i = 0; i < 8; i++) { const cut = Math.max(0, 7 - i) * 2; stroke(R, pts.slice(cut, pts.length - cut), path.w * (2.3 - i * .22), .20); } for (let i = 0; i < 5; i++) stroke(G, pts, path.w + 9 - i * 1.6, .10); }
  blob(R, site.plaza.x, site.plaza.y, site.plaza.r * 1.35, 1); blob(R, site.plaza.x, site.plaza.y, site.plaza.r, .8);
  for (const b of site.buildings) {
    R.save(); R.translate(b.x, b.y); R.rotate(b.yaw); R.globalAlpha = .28; R.fillStyle = '#fff'; for (let i = 0; i < 5; i++) { const m = 1.5 - i * .28; R.fillRect(-b.w / 2 - m, -b.d / 2 - m, b.w + 2 * m, b.d + 2 * m); }
    R.globalAlpha = 1; R.fillRect(-b.w / 2, -b.d / 2, b.w, b.d); R.restore(); blob(G, b.x, b.y, 13, .55);
  }
  R.globalAlpha = 1; R.fillStyle = R.strokeStyle = '#fff'; R.lineWidth = .5; for (const q of shapes.polys) { R.beginPath(); q.forEach(([x, y], i) => i ? R.lineTo(x, y) : R.moveTo(x, y)); R.closePath(); R.fill(); R.stroke(); }
  for (const q of shapes.circles) blob(R, q.x, q.y, q.r * 1.5, 1); for (const m of marks) blob(R, m.x, m.y, m.r * 1.25, .95); // 溪水、菜畦、野餐布底下不长草
  for (const c of site.cherries) { const r = c.kind === 0 ? 13 : 6.2 * c.s; blob(B, c.x, c.y, r, .95); blob(G, c.x, c.y, r * .9, .25); }
  const out = new Uint8Array(SITE_PX * SITE_PX * 4), [r, g, b] = [R, G, B].map(x => x.getImageData(0, 0, SITE_PX, SITE_PX).data);
  for (let i = 0; i < out.length; i += 4) { out[i] = r[i]; out[i + 1] = g[i]; out[i + 2] = b[i]; out[i + 3] = 255; }
  const t = new THREE.DataTexture(out, SITE_PX, SITE_PX); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
  const at = (x, y) => { const u = Math.floor(((x - SITE_AT[0]) / SITE_SPAN + .5) * SITE_PX), v = Math.floor(((y - SITE_AT[1]) / SITE_SPAN + .5) * SITE_PX); if (u < 0 || v < 0 || u >= SITE_PX || v >= SITE_PX) return [0, 0, 0]; const i = (v * SITE_PX + u) * 4; return [out[i] / 255, out[i + 1] / 255, out[i + 2] / 255]; };
  return { texture: t, at };
}

// 走过、低空掠过留下的痕迹：xy 位置，z 强度，w 半径。草往外倒，过一会儿立起来。
const TRAIL = 16;
export const trail = { value: Array.from({ length: TRAIL }, () => new THREE.Vector4(0, 0, 0, 1)) };
let head = 0; const last = new THREE.Vector2(1e9, 0);
export function stepTrail(dt, pos, clearance, speed, radius = .62) {
  for (const t of trail.value) t.z = Math.max(0, t.z - dt * .42);
  const near = Math.max(0, 1 - clearance / 3.2), cur = trail.value[head];
  if (near <= 0) { last.set(1e9, 0); return; }
  const r = radius + (clearance > .3 ? 1.1 : 0) + Math.min(speed, 24) * .03;
  if (Math.hypot(pos.x - last.x, pos.y - last.y) > r * .55) { head = (head + 1) % TRAIL; last.set(pos.x, pos.y); trail.value[head].set(pos.x, pos.y, near, r); }
  else { cur.x = pos.x; cur.y = pos.y; cur.z = Math.max(cur.z, near); cur.w = r; }
}

export const siteGLSL = `
  uniform sampler2D wbSite, wbYard; uniform vec3 wbSiteBox; uniform vec4 wbYardBox; uniform vec4 wbTrail[${TRAIL}];
  float wbH2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float wbN2(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f); return mix(mix(wbH2(i), wbH2(i + vec2(1, 0)), u.x), mix(wbH2(i + vec2(0, 1)), wbH2(i + vec2(1, 1)), u.x), u.y); }
  // 离开老村子多远（0 还在老地图里，1 是富士山那边）。那边没有画好的地色图，草坡的深浅由下面的 wbMeadowTone 自己刷
  float wbAway(vec2 p) { return smoothstep(1400.0, 1900.0, max(abs(p.x), abs(p.y))); }
  // 野花四种，每季换一套颜色：春 白粉黄蓝，夏 雏菊、百合、向日葵、桔梗，秋 波斯菊和野菊；冬天没有花
  vec3 wbPetal(float t) {
    vec3 a = t < .5 ? vec3(1.0) : t < 1.5 ? vec3(1.0, .60, .74) : t < 2.5 ? vec3(1.0, .86, .32) : vec3(.58, .72, 1.0); if (wbYear.x > .999) return a;
    return a * wbYear.x + (t < .5 ? vec3(1.0, .98, .90) : t < 1.5 ? vec3(1.0, .46, .20) : t < 2.5 ? vec3(1.0, .74, .10) : vec3(.56, .48, .98)) * wbYear.y + (t < .5 ? vec3(1.0, .84, .92) : t < 1.5 ? vec3(.94, .30, .56) : t < 2.5 ? vec3(1.0, .60, .14) : vec3(.80, .62, .96)) * (wbYear.z + wbYear.w);
  }
  float wbBloomK() { return dot(wbYear, vec4(1.0, .78, .85, 0.0)); } // 这一季开多少花
  // 树下的落花；秋天是落叶。w 铺多厚
  vec4 wbFallen() { return vec4(mix(vec3(.81, .52, .60), vec3(.74, .27, .07), wbYear.z / max(wbYear.x + wbYear.z, .01)), wbYear.x + wbYear.z * .9); }
  // 场地图。花的疏密再叠一层几十米宽的起伏：有的坡开成一整片，有的坡一朵没有，不是满山均匀撒点（可以是负数）
  vec4 wbSiteAt(vec2 p) { vec4 s = textureLod(wbSite, clamp((p - wbSiteBox.xy) * wbSiteBox.z + .5, 0.0, 1.0), 0.0); s.g += smoothstep(.36, .70, wbN2(p / 83.0 + 3.1) * .7 + wbN2(p / 31.0) * .3) * 1.05 - .50 + .34 * max(1.0 - smoothstep(55.0, 130.0, distance(p, wbSiteBox.xy)), wbAway(p)); return s; }
  // 城里这一点是什么地：x 石板水泥，y 草（1 是没人管的野地，.5 是修剪过的草坪），z 碎石，w 泥土。图由 yards.js 画，人走远了就都当野地
  vec4 wbYardAt(vec2 p) { vec2 u = (p - wbYardBox.xy) * wbYardBox.z + .5; return wbYardBox.w > .5 && min(min(u.x, u.y), 1.0 - max(u.x, u.y)) > .004 ? textureLod(wbYard, u, 0.0) : vec4(0.0, 1.0, 0.0, 0.0); }
  // 野地里草长得密不密：路边、空地一片片的
  float wbWildAt(vec2 p) { return smoothstep(.27, .42, wbN2(p / 13.0 + 3.0) * .62 + wbN2(p / 4.1) * .38); }
  // 草地底色：大片的暖黄绿和冷蓝绿交替，地面和草用同一个函数，所以长在哪就是哪的颜色
  vec3 wbMeadowTone(vec3 c, vec2 p) {
    // 颜色图在草和岩的交界是一圈糊掉的灰：凡是发灰的都还原成草色，岩石由地表材质另画、切出利落的边
    float sat = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b)); c = mix(vec3(.098, .350, .024), c, smoothstep(.20, .31, sat)); if (c.g > c.r) { c.r = min(c.r, c.g * .60); c.b = min(c.b, c.g * .13); }
    // 没有地色图的地方只有一个底色：照村子那张图的三档草色（深、中、向阳的亮）一块块刷上去，边上咬成笔触
    float bare = wbAway(p) * (1.0 - smoothstep(.02, .05, distance(c, vec3(.100, .352, .026)))); if (bare > 0.0) { float q = wbN2(p / 71.0 + 4.0) * .55 + wbN2(p / 24.0 + 1.7) * .30 + wbN2(p / 7.0) * .15; c *= mix(vec3(1.0), mix(mix(vec3(.92, .98, 1.0), vec3(1.48, 1.17, .85), smoothstep(.40, .45, q)), vec3(2.22, 1.42, 1.35), smoothstep(.56, .61, q)), bare); }
    float a = wbN2(p / 46.0) * .65 + wbN2(p / 19.0 + 7.3) * .35, g = smoothstep(.02, .12, c.g - max(c.r, c.b));
    vec3 k = mix(vec3(.80, .86, 1.9), vec3(1.52, 1.04, 1.1), smoothstep(.32, .68, a)); c *= mix(vec3(1.0), k, g);
    return wbGrassYear(mix(c, dot(c, vec3(.2126, .7152, .0722)) * vec3(1.05, 1.02, .50), .16 * g), p); // 压一点荧光感，往橄榄绿靠；再按季节换色
  }
  vec2 wbPressAt(vec2 p) {
    vec2 s = vec2(0.0);
    for (int i = 0; i < ${TRAIL}; i++) { vec4 t = wbTrail[i]; if (t.z <= 0.0) continue; vec2 d = p - t.xy; float l = length(d); s += d / max(l, .05) * t.z * (1.0 - smoothstep(t.w * .35, t.w, l)); }
    float m = length(s); return m > 1.0 ? s / m : s;
  }
`;

// 远处的花：和草圈里的花片用同一套九米格子，画成一簇簇小点，不是一团色晕。老村子和富士山两种地表共用，用之前要有 wbStone
export const bloomGLSL = `
  vec3 wbBloomFar(vec3 g, vec2 p, float d, float dense, float green) {
    float near = smoothstep(80.0, 150.0, d) * (1.0 - smoothstep(350.0, 900.0, d)) * green * wbBloomK(); vec2 fc = floor(p / 9.0); if (near <= .004 || wbH2(fc) < .60 - dense * .75) return g;
    vec2 fo = vec2(wbH2(fc + 3.1), wbH2(fc + 7.7)); float ft = floor(wbH2(fc + 11.3) * 3.999), fin = 1.0 - smoothstep(1.6, 5.0 * (1.0 + dense * .8), length(p - (fc + .5 + (fo - .5) * .5) * 9.0) + (wbN2(p / 2.6) - .5) * 4.0);
    float dot1 = mix(textureLod(wbStone, p / 3.1 + fo, 1.0).r, textureLod(wbStone, p / 8.3 + fo, 1.0).r, step(230.0, d + (wbH2(fc + 5.7) - .5) * 160.0)); // 两种固定大小按片切换；若让大小随距离连续变，人一走花点就会满坡乱窜
    vec3 k = wbPetal(ft); return mix(g, k * k * .86, smoothstep(.62, .67, dot1 + fin * .16 - .08) * fin * .72 * near);
  }
`;

// 离水多近：返回（四周有水的比例 0–1，按格点插值所以是圆滑的；水面高度）
const shoreGLSL = `
  uniform sampler2D wbHeight;
  vec2 wbShoreAt(vec2 p) {
    vec2 g = clamp((p + 1400.0) / 2.0, vec2(0.0), vec2(1398.99)), f = fract(g); ivec2 i = ivec2(floor(g));
    vec4 w = vec4(texelFetch(wbHeight, i, 0).g, texelFetch(wbHeight, i + ivec2(1, 0), 0).g, texelFetch(wbHeight, i + ivec2(0, 1), 0).g, texelFetch(wbHeight, i + ivec2(1, 1), 0).g), k = step(-9000.0, w) * vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y); float s = k.x + k.y + k.z + k.w;
    return vec2(s, dot(w, k) / max(s, 1e-4)); // 水面高度也按同样的权重插值，坡陡的急流边上才不会一格一格地断开
  }
`;

export async function buildLand({ world, terrain, site, shapes, marks }) {
  const mask = siteMask(site, shapes, marks), [meadow, cliff] = await Promise.all([loadTile('TEX_Ground_Meadow'), loadTile('TEX_Cliff')]);
  const blade = tile('TEX_M4_StageGrass_col.jpg', true), stone = tile('TEX_M4_Stone_brk.jpg', false), T = world.userData.textures;
  const siteUniforms = { wbSite: { value: mask.texture }, wbSiteBox: { value: new THREE.Vector3(SITE_AT[0], SITE_AT[1], 1 / SITE_SPAN) }, wbTrail: trail, wbYard: { value: null }, wbYardBox: { value: new THREE.Vector4(0, 0, 1, 0) } };
  const make = (kind, map) => new THREE.ShaderMaterial({
    name: '地表/' + kind,
    uniforms: bindLight({ wbColorMap: { value: map }, wbMeadow: { value: meadow }, wbCliff: { value: cliff }, wbBlade: { value: blade }, wbStone: { value: stone }, wbMeadowMean: { value: meanColor(meadow.image) }, wbCliffMean: { value: meanColor(cliff.image) }, wbHeight: { value: terrain.texture }, ...siteUniforms }),
    vertexShader: `varying vec3 vP, vN; varying vec2 vUv; void main() { vP = position; vN = normal; vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      #define WB_POOLS
      ${lightGLSL}${siteGLSL}${shoreGLSL}
      uniform sampler2D wbColorMap, wbMeadow, wbCliff, wbBlade, wbStone; uniform vec3 wbMeadowMean, wbCliffMean; ${bloomGLSL}
      varying vec3 vP, vN; varying vec2 vUv;
      vec3 rock(vec3 p, vec3 w, float s) { return (texture2D(wbCliff, p.yz / s).rgb * w.x + texture2D(wbCliff, p.xz / s).rgb * w.y + texture2D(wbCliff, p.xy / s).rgb * w.z) / wbCliffMean; }
      float chip(vec3 p, vec3 w, float s) { return texture2D(wbStone, p.yz / s).r * w.x + texture2D(wbStone, p.xz / s).r * w.y + texture2D(wbStone, p.xy / s).r * w.z; }
      float cut(float v, float e) { float w = max(fwidth(v) * .8, .004); return smoothstep(e - w, e + w, v); } // 利落又不锯齿的边
      void main() {
        vec3 N = normalize(vN); vec2 p = vP.xy; float d = distance(cameraPosition, vP);
        vec3 c0 = texture2D(wbColorMap, vUv, 1.4).rgb;
        vec3 m1 = texture2D(wbMeadow, p / 31.0).rgb / wbMeadowMean, m2 = texture2D(wbMeadow, mat2(.8, .6, -.6, .8) * p / 173.0 + .31).rgb / wbMeadowMean;
        float n1 = dot(m1 - 1.0, vec3(.34)), n2 = dot(m2 - 1.0, vec3(.34)), nearK = 1.0 - smoothstep(30.0, 130.0, d);
        float brush = (texture2D(wbStone, p / 5.3).r - .5) * nearK, big = texture2D(wbStone, p / 61.0).r - .5;
        float hi = max(c0.r, max(c0.g, c0.b)), sat = hi - min(c0.r, min(c0.g, c0.b)), lum = dot(c0, vec3(.2126, .7152, .0722));
        // 灰的是岩、亮而灰的是雪、有颜色的是草和沙；再用坡度补一刀：太陡的地方露岩
        float tooth = (texture2D(wbStone, p / 12.7 + .4).r - .5) * (1.0 - smoothstep(260.0, 700.0, d)), rocky = 1.0 - cut(sat + big * .10 + n1 * .10 + tooth * .05 + .22 * smoothstep(.79, .86, N.z) * (1.0 - smoothstep(80.0, 140.0, vP.z)) - .14 * smoothstep(230.0, 330.0, vP.z), .095); // 低处缓坡上的零星灰斑并进草坡，只留真正陡的坎露岩
         rocky = max(rocky, 1.0 - cut(N.z + big * .16 + tooth * .10, .63));
        float snow = smoothstep(.40, .47, lum + big * .16) * step(140.0, vP.z) * rocky;

        vec3 g = wbMeadowTone(c0, p); float green = smoothstep(.02, .10, g.g - max(g.r, g.b));
        // 草坡的笔触分三个尺度，各管一段距离，都用同一张叶形笔触贴图，切成深、中、浅三档，远处也是利落的一笔一笔
        mat2 turn = mat2(.78, .62, -.62, .78); vec3 lay = vec3(1.0 - smoothstep(22.0, 70.0, d), smoothstep(16.0, 60.0, d) * (1.0 - smoothstep(170.0, 420.0, d)), smoothstep(150.0, 400.0, d));
        float k1 = dot(mix(texture2D(wbBlade, turn * p / 2.3).rgb, texture2D(wbBlade, turn * p / 6.3).rgb, smoothstep(5.0, 18.0, d)), vec3(.33)), k2 = dot(texture2D(wbBlade, turn * p / 27.0 + .37).rgb, vec3(.33)), k3 = dot(texture2D(wbBlade, turn * p / 96.0 + .11).rgb, vec3(.33));
        float ks = dot(vec3(k1, k2, k3), lay) / max(lay.x + lay.y + lay.z, .01) / .188, tuft = 1.0 + (smoothstep(1.02, 1.16, ks) * .34 - smoothstep(.98, .84, ks) * .26) * (1.0 - .45 * smoothstep(900.0, 3000.0, d));
        g *= mix(1.0, tuft, green); g *= mix(vec3(1.0), clamp(m2, .6, 1.5), .45 * green);
        vec4 st = wbSiteAt(p); g = wbBloomFar(g, p, d, st.g, green);

        vec3 w = pow(abs(N), vec3(4.0)); w /= w.x + w.y + w.z;
        // 岩石只在露岩的地方算：满山大半是草，省下十几次取样。边界上 rocky 正好是 0，分支里的导数误差看不见
        vec3 rk = vec3(0.0), Nr = N; float rough = 0.0, nearRock = 0.0;
        if (rocky > 0.0) {
          vec3 r1 = rock(vP, w, 118.0), r2 = rock(vP.yzx, w.yzx, 31.0); rough = dot(r1 * r2 - 1.0, vec3(.45));
          rk = mix(vec3(.30, .315, .36), vec3(.44, .40, .36), smoothstep(.30, .72, wbN2(p / 74.0) * .7 + big * .8 + .18)) * (.72 + .9 * lum);
          rk *= r1 * mix(vec3(1.0), r2 * r2, .75 * (1.0 - .5 * smoothstep(900.0, 2600.0, d)));
          float strata = sin(vP.z * .115 + big * 7.0 + wbN2(p / 40.0) * 5.0); rk *= 1.0 + .10 * smoothstep(.2, .7, strata) - .12 * smoothstep(.5, .9, -strata);
          // 走近了看：岩面是一块块切面，深、中、浅三档，每块朝向略有不同；高山和远处仍用上面的大笔触
          float alp = smoothstep(90.0, 150.0, vP.z); nearRock = 1.0 - smoothstep(mix(240.0, 60.0, alp), mix(560.0, 190.0, alp), d);
          if (nearRock > 0.0) {
            float f1 = chip(vP, w, 38.0), f2 = chip(vP.yxz + 3.7, w.yxz, 9.0), fv = mix(f1, f1 * .66 + f2 * .34, 1.0 - smoothstep(60.0, 170.0, d)), wall = 1.0 - smoothstep(.35, .70, N.z);
            vec3 dark = mix(vec3(.50, .57, .70), vec3(.80, .84, .92), wall), pale = mix(vec3(1.42, 1.36, 1.22), vec3(1.20, 1.17, 1.10), wall);
            vec3 slab = mix(vec3(.40, .385, .350), vec3(.36, .375, .385), smoothstep(.35, .65, wbN2(p / 23.0))) * mix(mix(dark, vec3(1.0), cut(fv, .40)), pale, cut(fv, .58));
            // 岩坎按高度分层：每层上沿受光、下沿压暗；近处看细层，远处看粗层，陡壁上每层深浅还各不相同
            float fine = fract(vP.z / 1.9 + (f1 - .5) * .9 + (wbN2(p / 6.0) - .5) * .8), lay2 = vP.z / 6.8 + (f1 - .5) * .7 + (wbN2(p / 26.0) - .5) * 1.1, wide = fract(lay2);
            slab *= mix(vec3(1.0), mix(vec3(.84, .90, 1.02), vec3(1.24, 1.12, .94), wbH2(vec2(floor(lay2), 3.0))), wall);
            slab *= mix(1.0, mix(mix(1.0, 1.26, cut(fine, .74)), .56, 1.0 - cut(fine, .20)), 1.0 - smoothstep(30.0, 150.0, d)) * mix(1.0, mix(mix(1.0, 1.30, cut(wide, .66)), .60, 1.0 - cut(wide, .22)), smoothstep(50.0, 160.0, d));
            rk = mix(rk, slab, nearRock * .88); Nr = normalize(N + vec3(f1 - .5, f2 - .5, 0.0) * .85 * nearRock);
          }
          rk = mix(rk, vec3(.90, .94, .98), snow);
        }

        // 路：土色分三档，边缘咬进草里；路心更亮更干
        float road = smoothstep(.40, .46, st.r + (texture2D(wbBlade, turn * p / 3.1).g / .395 - 1.0) * .20 * nearK + n1 * .3), core = smoothstep(.72, .92, st.r + brush * .45);
        float grit = texture2D(wbStone, p / 1.9 + .3).r - .5; vec3 dirt = mix(vec3(.330, .205, .092), vec3(.470, .318, .165), core * .85 + grit * .55 * nearK) * (1.0 + (texture2D(wbStone, p / .83).r - .5) * .16 * nearK) * mix(vec3(1.0), vec3(1.06, .97, .90), smoothstep(.45, .6, wbN2(p / 3.0)));
        float speck = texture2D(wbStone, p * vec2(.92, .92) + .17).r * .6 + texture2D(wbStone, p / 3.1).r * .4 - .5; vec4 fall = wbFallen(); dirt = mix(dirt, fall.rgb * 1.02, smoothstep(.54, .58, st.b * .50 + speck * 1.1) * .72 * step(.04, st.b) * fall.w);   // 路上积的落花
        g = mix(g, fall.rgb * .97, smoothstep(.56, .62, st.b * .52 + (texture2D(wbStone, p / 2.3).r - .5) * .9 + .06) * step(.05, st.b) * .55 * fall.w); // 树下草里的落花，远看是一圈淡粉

        // 海边：低处是浅色沙滩，高处是金黄的干草坡；都用同样的笔触，不是一块平涂的芥末黄
        float sandy = cut(c0.r - c0.g + (wbN2(p / 33.0) * .6 + wbN2(p / 9.0) * .4 - .5) * .22 + tooth * .07, -.03) * step(.22, sat), low = 1.0 - cut(vP.z + big * 7.0 + tooth * 2.0, 5.5), rip = texture2D(wbStone, p * vec2(.5, 1.0) / 17.0 + .2).r;
        vec3 shoreCol = mix(mix(vec3(.47, .385, .115), vec3(.64, .53, .20), smoothstep(.45, .55, big + .5)) * mix(1.0, tuft, .9), vec3(.68, .575, .390) * (1.0 + .10 * cut(rip, .62) - .13 * (1.0 - cut(rip, .34))) * (1.0 + brush * .10), low);
        g = mix(g, shoreCol, sandy);
        // 水边一圈湿土和碎石，草和水之间有个交代。水下深处不涂，否则倒影里会映出一大片泥色
        vec2 sh = wbShoreAt(p); float peb = texture2D(wbStone, p / 1.7 + .6).r, up = vP.z - sh.y, bank = sh.x * (1.0 - smoothstep(.0, .22, up)) * smoothstep(-.34, -.12, up), wet = cut(bank * (1.0 + (wbN2(p / 2.7) - .5) * 1.3 + (peb - .5) * .4 + brush * .5), .52) * (1.0 - smoothstep(90.0, 220.0, d));
        g = mix(g, mix(vec3(.225, .175, .095), vec3(.375, .325, .225), cut(peb, .66)) * mix(1.0, .80, 1.0 - cut(peb, .30)), wet * (1.0 - low * sandy));

        vec3 base = mix(g, rk, rocky); base = mix(base, dirt, road * step(.0, vP.z));
        // 软地上的脚印；雪天盖雪，路上被踩薄一些
        float vis = wbVis(vP, N), dentOcc = 0.0, lie = 0.0; vec3 Ns = N; if (d < 150.0) wbPrintOn(vP, (1.0 - rocky) * max(mix(.30, .62, road), .85 * sandy * low) * (1.0 - smoothstep(.2, .6, wbCap)), base, Ns, dentOcc); wbWetLay(vP, N, mix(.12, .86, road) * (1.0 - rocky) * (1.0 - sandy), base);
        if (wbCap > .002) { vec3 Nw = N; lie = wbSnowLay(vP, wbCap * mix(1.0, .86, road), .5 + tooth, base, Nw); Ns = normalize(mix(Ns, Nw, lie)); green *= 1.0 - lie; } wbCap = 0.0;
        float raw = .354 + 1.2136 * wbNdl(Ns) * vis; vec3 dim = mix(vec3(.36, .45, .56), vec3(.47, .42, .47), max(road, sandy) * (1.0 - rocky)); // 土和沙的暗部留住暖味，不然棕乘蓝就成了死灰
        float bump = rocky > .5 ? rough : (tuft - 1.0) * .7 * (1.0 - road) + brush * .22 * road;
        vec3 soft; { float s = smoothstep(.46, 1.02, raw + bump * .28); soft = mix(base * dim + vec3(.004, .012, .020) * (1.0 - road), base * 1.06, s) * wbMoodMul(s) * (1.0 - .4 * dentOcc); }
        vec3 hard = wbPaint(base, Nr, vis, clamp(.5 + bump * mix(1.5, .4, nearRock), 0.0, 1.0), 0.0, 0.0);
        vec3 c = mix(soft, hard, rocky); if (lie > 0.0) c = mix(c, wbPaint(base, Ns, vis, .5 + tooth * .5, 0.0, 0.0), lie);
        float gust = wbGust(p); c *= 1.0 + green * (1.0 - rocky) * (1.0 - road) * (1.0 - smoothstep(1400.0, 3400.0, d)) * wbWindPower * vis * smoothstep(.62, .95, gust) * vec3(.20, .17, .07);
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), 1.0);
        #include <colorspace_fragment>
      }` });
  const mats = { landCore: make('core', T.TEX_Terrain_Core), landOuter: make('outer', T.TEX_Terrain_Outer) };
  const kinds = Object.fromEntries(world.userData.manifest.meshes.map(m => [m.name, m.kind]));
  for (const m of world.children) { const k = kinds[m.name]; if (mats[k]) { m.material = mats[k]; m.receiveShadow = m.castShadow = false; } }
  return { mask, mats, uniforms: siteUniforms, kinds };
}
