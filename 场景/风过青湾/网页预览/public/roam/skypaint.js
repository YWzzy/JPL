import * as THREE from 'three';
import { wind, MAX_CLOUDS } from '../wind.js';
import { bindLight, lightGLSL, light } from './light.js';

// 天空、日月星、积云、云影、光束、萤火虫、雁群。
// 云是离线画好的（scripts/m4_clouds.py）：贴图里存左/右/上三个方向的受光和到轮廓的距离，颜色在这里按太阳方向和时段上。
// 所有云片合成一次绘制，每帧从远到近排好；远处的塔云钉在世界外圈，近处的积云随共用风向漂，影子写进 wind.clouds。
const texURL = new URL('../assets/m4/tex/', import.meta.url), D2R = Math.PI / 180, V = (...a) => new THREE.Vector3(...a), Z = V(0, 0, 1);
const { smoothstep, lerp, clamp, euclideanModulo: mod } = THREE.MathUtils;

// 云的编排。塔云：图、方位角（度，0=东 90=北）、距离、宽、云底高、是否左右翻。方位 205–250 是太阳一侧，只放低的，给日落留出天空。
const TOWERS = [
  ['H1', 84, 8800, 5900, 380, 0], ['H3', 129, 15500, 8600, 250, 0], ['H2', 169, 10400, 5100, 420, 1], ['H3', 222, 17500, 7400, 60, 1], ['H1', 268, 12600, 4400, 420, 1],
  ['H2', 304, 10800, 5300, 480, 0], ['H3', 350, 13600, 7800, 420, 1], ['H2', 27, 12200, 4700, 520, 1],
  // 塔脚前面垫一点中云，前后叠开；再远远散几朵小的
  ['M1', 70, 7000, 1700, 640, 0], ['M4', 97, 7400, 1900, 520, 1], ['M3', 157, 8600, 2100, 640, 0], ['M1', 317, 8600, 2000, 640, 1], ['M4', 338, 8800, 2100, 640, 0],
];
// 远处散着的小云：方位、距离、云底高、这一撮铺开的宽度、几朵
const PUFFS = [[112, 9800, 2300, 1900, 3], [44, 9600, 1700, 2400, 3], [197, 11200, 1500, 2600, 4], [247, 11800, 1300, 2800, 3], [12, 10800, 2600, 2200, 2], [146, 11600, 3000, 2000, 2], [285, 9900, 1900, 2000, 3], [327, 10600, 2500, 2400, 2]];
// 卷云：方位、仰角、宽（在 11 km 外）、浓度、翻转
const CIRRUS = [['C1', 128, 30, 7600, .62, 0], ['C2', 66, 36, 7000, .52, 1], ['C1', 10, 31, 8200, .55, 1], ['C2', 175, 38, 7200, .5, 0], ['C2', 300, 33, 8200, .58, 0], ['C1', 243, 26, 7600, .5, 0], ['C2', 214, 47, 6600, .4, 1], ['C1', 100, 56, 7000, .42, 1]];
// 漂着的积云（投影子的就是它们）：每组由前后几片错开叠成。DOMAIN 是绕圈范围，出了边先化掉再从另一头长出来
const DOMAIN = 6400, DRIFT = 8, GROUPS = 7, FADE = [150, 470];

const skyGLSL = `
  uniform sampler2D uStroke;
  // 天空底色。云脚也用它融进天里，所以是单独一个函数
  vec3 wbSkyAt(vec3 d) {
    float h = d.z; vec3 c = mix(wbSkyLow, wbSkyMid, smoothstep(-.03, .20, h)); c = mix(c, wbSkyTop, smoothstep(.10, .66, h) * .96);
    float s = max(dot(d, wbSunDir), 0.0), low = 1.0 - smoothstep(.0, .42, h), day = 1.0 - smoothstep(.3, .8, wbNight);
    // 朝太阳一侧更亮更暖。高太阳往蓝天里加白（直接掺暖色会发灰），低太阳才掺暖色
    float dusk = (1.0 - smoothstep(.22, .55, wbSunDir.z)) * day, k = (pow(s, 5.0) * .42 * low + pow(s, 26.0) * .30) * mix(.45, 1.0, day);
    vec3 glow = mix(wbHazeSun * .8, mix(wbSkyLow, wbSunCol, .45), day); c = mix(1.0 - (1.0 - c) * (1.0 - glow * (pow(s, 5.0) * .10 + pow(s, 30.0) * .26)), mix(c, wbHazeSun, k), dusk);
    return mix(c, wbHazeTo(d), smoothstep(.055, -.012, h) * .85);
  }`;

const domeMaterial = u => new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthWrite: false, depthTest: false, uniforms: u,
  vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * viewMatrix * vec4(cameraPosition + position * 9000.0, 1.0); }',
  fragmentShader: `${lightGLSL} ${skyGLSL}
    uniform vec3 uMilky, wbCloudLit; varying vec3 vD;
    vec3 brush(vec3 d) { // 方位×仰角铺笔触；接近天顶会挤成一点，换成俯视铺法
      vec2 a = vec2(atan(d.y, d.x) / 6.28318 * 7.0, asin(clamp(d.z, -1.0, 1.0)) * 1.12), b = d.xy * .85;
      return mix(textureLod(uStroke, a, 0.0).rgb, textureLod(uStroke, b, 0.0).rgb, smoothstep(.72, .86, d.z));
    }
    void main() {
      vec3 d = normalize(vD), c = wbSkyAt(d), k = brush(d); float up = smoothstep(.0, .16, d.z);
      // 笔触：宽笔只差一点点明度，干笔纹更亮一丝；地平线附近收掉
      c *= 1.0 + (k.r - .5) * mix(.13, .18, wbNight) * up; c = mix(c, mix(wbSkyLow, vec3(1.0), .15), k.g * smoothstep(.44, .60, k.b) * .045 * up * (1.0 - wbNight * .75));
      // 太阳外圈：三层画出来的光圈，边缘被笔触咬碎
      float thin = 1.0 - smoothstep(.10, .80, wbRain.y), day = (1.0 - smoothstep(.3, .55, wbNight)) * thin, ang = /* thin：雨云越厚，日晕、月晕、银河越看不见 */ acos(clamp(dot(d, wbSunDir), -1.0, 1.0)), big = 1.0 - smoothstep(.2, .5, wbSunDir.z), r = mix(.062, .125, big), n = (k.b - .5) * .55 + (k.r - .5) * .35;
      float e = mix(.22, .0, big), r1 = 1.0 - smoothstep(.90 - e, 1.05 + e, ang / r + n * .34), r2 = 1.0 - smoothstep(.86 - e, 1.08 + e, ang / (r * 1.8) + n * .40), r3 = 1.0 - smoothstep(.80 - e, 1.12 + e, ang / (r * 3.1) + n * .45), ring = (r1 * .30 + r2 * .17 + r3 * .10) * day * mix(.85, 1.0, big);
      c = mix(1.0 - (1.0 - c) * (1.0 - vec3(1.0, .98, .90) * ring), mix(c, mix(wbHazeSun, wbSunCol, .6), ring * 1.15), big);
      // 早晚：从太阳往外扫开的放射笔触
      vec3 sx = normalize(cross(vec3(0.0, 0.0, 1.0), wbSunDir)), sy = cross(wbSunDir, sx); float fan = atan(dot(d, sy), dot(d, sx)) / 6.28318; vec3 f1 = textureLod(uStroke, vec2(fan * 5.0, ang * .10 + .2), 0.0).rgb, f2 = textureLod(uStroke, vec2(fan * 13.0, ang * .16 + .7), 0.0).rgb;
      c = mix(c, mix(wbHazeSun, wbSunCol, .35), (smoothstep(.46, .60, f1.b) * .7 + smoothstep(.52, .60, f2.b) * .4) * smoothstep(r * .9, r * 1.6, ang) * exp(-ang * 2.3) * .16 * big * day);
      float moon = smoothstep(.6, .95, wbNight) * thin, halo = (1.0 - smoothstep(.90, 1.08, ang / .078 + n * .4)) * .16 + (1.0 - smoothstep(.90, 1.10, ang / .135 + n * .6)) * .08 + (1.0 - smoothstep(.92, 1.10, ang / .23 + n * .7)) * .045;
      c = mix(c, wbCloudLit, halo * moon * 1.4);
      // 银河：一条斜带，几块深浅的色块叠成，中间有暗隙
      float b = dot(d, uMilky), night = smoothstep(.5, 1.0, wbNight) * thin;
      if (night > .01) {
        vec3 q = textureLod(uStroke, d.xz * .55 + .13, 0.0).rgb, q2 = textureLod(uStroke, d.yz * 1.5 + .4, 0.0).rgb; float bb = b + (q.b - .5) * .10, body = exp(-bb * bb * 62.0), m = body * (.62 + (q.b - .5) * .9 + (q2.b - .5) * .7) + (k.r - .5) * .07 * body;
        float lay = smoothstep(.10, .20, m) * .22 + smoothstep(.30, .36, m) * .26 + smoothstep(.47, .51, m) * .28 + smoothstep(.62, .65, m) * .34, rift = smoothstep(.030, .008, abs(bb + .012 + (q2.b - .5) * .10)) * smoothstep(.44, .54, q.b);
        c += mix(wbSkyMid * vec3(.55, .60, .80), vec3(.088, .108, .20), smoothstep(.40, .70, m)) * lay * (1.0 - rift * .75) * night * smoothstep(-.02, .20, d.z);
      }
      c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5) / 400.0; // 抖掉 8 位色阶的条带
      gl_FragColor = vec4(c, 1.0);
      #include <colorspace_fragment>
    }` });

// 日月：一张对着镜头的方片。太阳是干净的圆，月亮有淡淡的月海
const discMaterial = u => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: u,
  vertexShader: `${lightGLSL} varying vec2 vQ; varying float vR; varying vec3 vP;
    void main() {
      float big = 1.0 - smoothstep(.2, .5, wbSunDir.z); vR = mix(mix(.0165, .040, big), .036, smoothstep(.5, .9, wbNight)); vQ = position.xy * 2.0;
      vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), wbSunDir)), t = cross(wbSunDir, s); vP = cameraPosition + (wbSunDir + (s * vQ.x + t * vQ.y) * vR * 1.12) * 24000.0; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
  fragmentShader: `${lightGLSL} uniform sampler2D uStroke; uniform vec3 wbCloudLit; varying vec2 vQ; varying float vR; varying vec3 vP;
    void main() {
      
      vec2 p = vQ * 1.12; float r = length(p), aa = fwidth(r), a = clamp((1.0 - r) / aa + .5, 0.0, 1.0); vec3 k = texture2D(uStroke, p * .13 + .31).rgb, k2 = texture2D(uStroke, p * .30 + .67).rgb;
      float sun = 1.0 - smoothstep(.3, .55, wbNight), moon = smoothstep(.6, .95, wbNight), big = 1.0 - smoothstep(.2, .5, wbSunDir.z);
      vec3 s = mix(vec3(1.0, .985, .93), mix(wbSunCol, vec3(1.0, .93, .74), .62 + .16 * p.y + (k.r - .5) * .25), big);
      float sea = smoothstep(.52, .56, k.b * .7 + k2.b * .3 + .05) * .75 + smoothstep(.62, .65, k.b * .6 + k2.b * .4 + .03) * .5;
      vec3 m = mix(vec3(.98, .96, .85), vec3(.46, .56, .70), sea * .62); m = mix(m, m * vec3(.80, .86, .97), smoothstep(.55, 1.02, length(p - vec2(-.22, .20))) * .6);
      gl_FragColor = vec4(mix(s, m, moon), a * max(sun, moon) * (1.0 - smoothstep(.10, .70, wbRain.y))); // 雨云遮住日月
      #include <colorspace_fragment>
    }` });

const cloudMaterial = u => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: u,
  vertexShader: `${lightGLSL}
    attribute vec4 aAt, aRect, aBox, aMisc; attribute vec2 aTune; varying vec2 vQ; varying vec4 vRect, vMisc; varying vec3 vP, vSun; varying vec2 vAspect; varying float vMist;
    void main() {
      // aAt 云底中心 + 宽；aBox 贴图里云身的左右、底边、高宽比；aMisc 翻转、薄云浓度（实云为 0）、种子、显隐；aTune 对屏比例、额外雾气
      vec3 base = aAt.xyz, f = cameraPosition - base; float tall = aAt.w * aBox.w; f.z -= tall * .4; vec3 z = vec3(0.0, 0.0, 1.0), n = normalize(vec3(f.xy, 0.0) + vec3(1e-4, 0.0, 0.0)), side0 = normalize(cross(z, n));
      // 云片介于“朝着镜头”和“平行画面”之间：完全朝镜头时，画面两侧的平云底会斜得像搁板
      vec2 back = vec2(viewMatrix[0][2], viewMatrix[1][2]); vec3 m = normalize(mix(n, vec3(back / max(length(back), 1e-3), 0.0), aTune.x * smoothstep(.15, .5, length(back)))), side = normalize(cross(z, m));
      float steep = f.z / max(length(f.xy), 1.0); vec3 face = normalize(vec3(m.xy, clamp(steep, -1.2, 1.2) * .8)), up = normalize(cross(face, side)); // 从下往上看、从上往下看时跟着仰起来，不会压成一条
      vQ = uv; float x = (uv.x - (aBox.x + aBox.y) * .5) * (aMisc.x > .5 ? -1.0 : 1.0), y = uv.y - aBox.z;
      vP = base + side * x * aAt.w + up * y * tall; vRect = aRect; vMisc = aMisc; vAspect = vec2(1.0, aBox.w);
      vSun = vec3(dot(wbSunDir, side0) * (aMisc.x > .5 ? -1.0 : 1.0), wbSunDir.z, dot(wbSunDir, n)); vMist = aTune.y; // 受光按云的方位算，转头时明暗不变
      gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (aMisc.w < .004) gl_Position = vec4(2.0, 2.0, 2.0, 0.0);
    }`,
  fragmentShader: `${lightGLSL} ${skyGLSL}
    uniform sampler2D uAtlas; uniform vec3 wbCloudLit, wbCloudMid, wbCloudDark; uniform float uAtlasPx, uRange, uGain; varying vec2 vQ, vAspect; varying float vMist; varying vec4 vRect, vMisc; varying vec3 vP, vSun;
    void main() {
      
      vec2 px = vQ * vRect.zw * uAtlasPx; float foot = max(max(length(dFdx(px)), length(dFdy(px))), 1e-4), t = wbTime, seed = vMisc.z; // foot：一个屏幕像素盖住贴图多少像素
      // 翻卷：轮廓和团块沿上升方向慢慢起伏，底边不动
      vec2 p = vQ * vAspect * 2.0; float rise = smoothstep(.10, .55, vQ.y);
      vec2 w = vec2(sin(p.y * 15.0 - t * .16 + sin(p.x * 8.0 + seed) * 1.7), sin(p.x * 13.0 + seed - t * .05 + sin(p.y * 10.0 - t * .13) * 1.6)) + vec2(sin(p.y * 39.0 - t * .34 + p.x * 12.0), sin(p.x * 35.0 + p.y * 9.0 - t * .27 + seed)) * .42;
      vec2 q = vQ + w * vec2(.0042, .0042 / vAspect.y) * rise * (vMisc.y > 0.0 ? .3 : 1.0); vec2 uv = vRect.xy + clamp(q, 0.0, 1.0) * vRect.zw;
      vec4 m = texture2D(uAtlas, uv); vec3 g = m.rgb * m.rgb * uGain; float sd = (m.a - .5) * 2.0 * uRange, a, l, rim = 0.0; vec3 view = normalize(vP - cameraPosition);
      float shown = vMisc.w;
      if (vMisc.y > 0.0) { // 薄云：浓度就是透明度
        a = clamp((g.g - .035) * 1.10 - (1.0 - shown) * .8, 0.0, 1.0) * vMisc.y * (1.0 - .45 * wbNight); l = g.r * .78 + .10; if (a < .004) discard;
      } else {
        // 离得近、贴图被放大时，用笔触给轮廓和暗部补细节；要消失时按笔触碎成云絮，而不是整片变透明
        float close = smoothstep(.75, .28, foot); vec3 k = texture2D(uStroke, px / 330.0).rgb, k2 = texture2D(uStroke, px / 760.0 + seed).rgb; sd += ((k.r - .5) * 7.0 + (k2.b - .5) * 9.0) * close * (1.0 - smoothstep(8.0, 20.0, sd));
        a = clamp(sd / foot + .5, 0.0, 1.0); if (shown < .995) { float n = clamp((k2.b - .5) * 1.25 + (k.b - .5) * .7 + (k.r - .5) * .24 + .5, 0.0, 1.0), cut = (1.0 - shown) * 1.12 - .06; a *= smoothstep(cut - .035, cut + .035, n * (.55 + .45 * clamp(sd / uRange, 0.0, 1.0))); } if (a < .004) discard;
        // 光往侧面偏一点：正面光会把体块打平，画云的人总让光从一边来
        vec3 s = normalize(vSun * vec3(1.7, 1.25, 1.0)), s2 = s * s; float front = (g.r + g.g + g.b) * .345;
        l = g.r * (s.x < 0.0 ? s2.x : 0.0) + g.g * (s.x > 0.0 ? s2.x : 0.0) + g.b * s2.y * step(0.0, s.y) + front * (s.z > 0.0 ? s2.z : s2.z * .42);
        l *= 1.0 + .46 * dot((vQ - vec2(.5, .44)) * 2.0, s.xy) - .08;      // 整朵云先分出朝光的一头和背光的一头
        // 朝阳的边：往太阳方向挪一点再取一次距离，变小了说明边缘正对着光
        vec2 to = s.xy / max(length(s.xy), .05); float ahead = (texture2D(uAtlas, uv + to * 15.0 / uAtlasPx).a - .5) * 2.0 * uRange; l += (k.r - .5) * .16 * close; l *= 1.0 - .34 * max(-vSun.z, 0.0); rim = clamp((sd - ahead) / 15.0, 0.0, 1.0) * (1.0 - smoothstep(5.0, 19.0, sd)); l += rim * (s.z < 0.0 ? .55 - .3 * s.z : .10);
      }
      if (vMist > 0.0) { // 山腰的云：底下不是一条平边，化成几缕横着的雾，透出后面的山
        float k = texture2D(uStroke, vec2(vQ.x * .55 + seed, vQ.y * 1.5 * vAspect.y)).b, up = (vQ.y - .05) / .5; a *= smoothstep(.30, .52, up * .95 + (k - .5) * 1.5 + .12) * (1.0 - vMist * .35); if (a < .004) discard; }
      // 三档平涂 + 档内一点点过渡；交界的形状来自贴图里的笔触
      vec3 c = mix(wbCloudDark * .92, wbCloudDark * 1.10, smoothstep(.02, .15, l)); c = mix(c, mix(wbCloudDark, wbCloudMid, .5), smoothstep(.17, .22, l)); c = mix(c, wbCloudMid, smoothstep(.28, .33, l)); c = mix(c, mix(wbCloudMid, wbCloudLit, .62), smoothstep(.40, .45, l)); c = mix(c, wbCloudLit, smoothstep(.51, .57, l));
      c = mix(c, min(wbCloudLit * 1.10 + .02, vec3(1.0)), smoothstep(.72, .80, l) * .6); c = mix(c, wbSunCol, rim * (vSun.z < 0.0 ? .55 : .12));
      if (vMisc.y > 0.0) c = mix(c, wbCloudMid * 1.12, .75 * (1.0 - smoothstep(.22, .5, wbSunDir.z)) * (1.0 - smoothstep(.3, .8, wbNight))); // 早晚的高云先染上霞色
      // 云脚融进天色：越低、越远越淡
      float d = distance(vP, cameraPosition), far = 1.0 - exp(-d * wbHazeK * .55), low = exp(-max(view.z, 0.0) * 9.0);
      c = mix(c, wbSkyAt(view), clamp(far * (.15 + .82 * low) + vMist * (1.0 - .6 * smoothstep(.2, .55, l)), 0.0, .96));
      gl_FragColor = vec4(c, a);
      #include <colorspace_fragment>
    }` });

export async function createSky(ctx) {
  const { scene, camera, terrain } = ctx, group = new THREE.Group(); group.name = '天空'; scene.add(group);
  let rs = 20261224; const rnd = () => (rs = (rs * 1664525 + 1013904223) >>> 0) / 4294967296, between = (a, b) => a + (b - a) * rnd();
  const loader = new THREE.TextureLoader(), get = async f => { const t = await loader.loadAsync(new URL(f, texURL).href); t.colorSpace = THREE.NoColorSpace; return t; };
  const [atlas, stroke, sheet] = await Promise.all([get('CLOUD_atlas.webp'), get('CLOUD_stroke.webp'), fetch(new URL('CLOUD_atlas.json', texURL)).then(r => { if (!r.ok) throw new Error('云图集说明 HTTP ' + r.status); return r.json(); })]);
  atlas.anisotropy = 4; stroke.wrapS = stroke.wrapT = THREE.RepeatWrapping;
  const milky = V(.52, .62, .59).normalize(), common = () => bindLight({ uStroke: { value: stroke } });

  // ---- 天空底、日月
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), domeMaterial(Object.assign(common(), { uMilky: { value: milky } }))); dome.name = '天空底'; dome.renderOrder = -1000; dome.frustumCulled = false; group.add(dome);
  const sunDisc = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), discMaterial(common())); sunDisc.name = '日月'; sunDisc.renderOrder = -980; sunDisc.frustumCulled = false; sunDisc.userData.dir = light.wbSunDir.value; group.add(sunDisc);

  // ---- 星星：大小疏密不一，银河附近更密；最亮的几颗带十字
  {
    const n = 3400, p = new Float32Array(n * 3), k = new Float32Array(n * 4), d = V(), a = V().crossVectors(milky, Z).normalize(), b = V().crossVectors(milky, a);
    for (let i = 0; i < n; i++) {
      if (i < n * .56) { const f = rnd() * 6.283, w = (rnd() + rnd() + rnd() - 1.5) * .20; d.copy(a).multiplyScalar(Math.cos(f)).addScaledVector(b, Math.sin(f)).addScaledVector(milky, w).normalize(); }
      else { const z = between(-.05, 1), f = rnd() * 6.283, r = Math.sqrt(1 - z * z); d.set(Math.cos(f) * r, Math.sin(f) * r, z); }
      const m = Math.pow(rnd(), i < n * .56 ? 7 : 4.5); p.set([d.x, d.y, d.z], i * 3); k.set([1.1 + m * 5.2, .34 + .66 * Math.sqrt(m) + rnd() * .16, rnd() * 6.283, rnd()], i * 4);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aK', new THREE.BufferAttribute(k, 4));
    const stars = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: Object.assign(common(), { uPx: { value: 1 } }),
      vertexShader: `${lightGLSL} attribute vec4 aK; uniform float uPx; varying vec4 vK; varying float vS;
        void main() { vK = aK; float tw = .74 + .26 * sin(wbTime * (.7 + aK.w * 2.3) + aK.z); vK.y *= tw * (1.0 - smoothstep(.05, .60, wbRain.y)) * smoothstep(.55, 1.0, wbNight) * smoothstep(-.01, .16, position.z); vS = aK.x > 5.0 ? aK.x * 2.6 : aK.x + 1.0; gl_PointSize = vS * uPx;
          gl_Position = projectionMatrix * viewMatrix * vec4(cameraPosition + position * 24500.0, 1.0); if (vK.y < .004) gl_Position = vec4(2.0, 2.0, 2.0, 0.0); }`,
      fragmentShader: `varying vec4 vK; varying float vS;
        void main() { vec2 q = (gl_PointCoord - .5) * vS; float r = length(q), a = clamp(vK.x * .5 - r + .5, 0.0, 1.0); if (vK.x > 5.0) { a = clamp(vK.x * .30 - r + .5, 0.0, 1.0); vec2 e = abs(q); a = max(a, clamp(.62 - min(e.x, e.y) * 1.4, 0.0, 1.0) * clamp(1.0 - max(e.x, e.y) / (vS * .5), 0.0, 1.0)); }
          gl_FragColor = vec4(mix(vec3(.66, .80, 1.0), vec3(1.0, .92, .76), step(.72, vK.w)), a * vK.y);
          #include <colorspace_fragment>
        }` }));
    stars.name = '星星'; stars.renderOrder = -990; stars.frustumCulled = false; group.add(stars); group.userData.stars = stars;
  }

  // ---- 云片清单
  const cards = [], card = (img, o) => { const r = sheet.rects[img]; if (!r) throw new Error('图集里没有 ' + img); const c = { img, r, pos: V(), w: 1000, flip: 0, thin: 0, seed: rnd() * 40, show: 1, align: .35, mist: 0, d: 0, ...o }; cards.push(c); return c; };
  const polar = (az, d, z) => V(Math.cos(az * D2R) * d, Math.sin(az * D2R) * d, z);
  for (const [img, az, d, w, z, f] of TOWERS) card(img, { pos: polar(az, d, z), w, flip: f });
  const small = Object.keys(sheet.rects).filter(k => sheet.rects[k].kind === 'puff'), puff = () => small[rnd() * small.length | 0];
  for (const [az, d, z, span, n] of PUFFS) for (let i = 0; i < n; i++) card(puff(), { pos: polar(az + (i - (n - 1) / 2 + between(-.25, .25)) * span / d / n / D2R * 1.6, d + between(-600, 600), z + between(-.22, .22) * span), w: span * between(.16, .42), flip: rnd() < .5 ? 1 : 0 });
  for (const [img, az, el, w, k, f] of CIRRUS) card(img, { pos: polar(az, 11000 * Math.cos(el * D2R), 11000 * Math.sin(el * D2R)), w, thin: k, flip: f });
  // 山腰云带：从地形里找最高的两座峰，各绕一圈；贴着坡面外侧放，不插进山里
  const peaks = []; for (let pass = 0; pass < 2; pass++) { let best = null; for (let y = -1360; y <= 1360; y += 40) for (let x = -1360; x <= 1360; x += 40) { const h = terrain.height(x, y); if ((!best || h > best.z) && h > 220 && peaks.every(p => Math.hypot(p.x - x, p.y - y) > 260)) best = V(x, y, h); } if (best) peaks.push(best); }
  peaks.forEach((p, i) => { const n = 4; for (let k = 0; k < n; k++) {
    const o = peaks[1 - i], away = o ? -Math.sign(-p.x * (o.y - p.y) + p.y * (o.x - p.x)) : 1, a = Math.atan2(-p.y, -p.x) + (i ? .5 : .12) * away + (k + between(-.1, .1)) / n * 6.283, // 第一片朝着山谷，偏向没有另一座峰的那边，免得把它挡住
      z = p.z * (k ? .36 + .2 * ((k * .618 + i * .4) % 1) : .64 - i * .06), band = k % 2 === 0, w = band ? between(280, 390) : between(150, 230); let r = 40; while (r < 900 && terrain.height(p.x + Math.cos(a) * r, p.y + Math.sin(a) * r) > z - 20) r += 12;
    card(band ? (k % 4 ? 'B2' : 'B1') : puff(), { pos: V(p.x + Math.cos(a) * (r + 24), p.y + Math.sin(a) * (r + 24), z), w, flip: rnd() < .5 ? 1 : 0, ring: { p, a, r: r + 24, z }, near: [40, 170], align: .8, mist: .26 });
  } });
  // 随风漂的积云：一组里大片在后、小片在前，错开几十到一两百米，走动时有前后视差
  const groups = [], M = ['M1', 'M2', 'M3', 'M4'];
  for (let i = 0; i < GROUPS; i++) {
    const g = { x: ((i % 3) + .5 + between(-.32, .32)) / 3 * DOMAIN - DOMAIN / 2, y: ((i / 3 | 0) + .5 + between(-.32, .32)) / 3 * DOMAIN - DOMAIN / 2, z: between(640, 960), w: between(430, 820), cards: [] };
    const add = (img, dx, dy, dz, w) => g.cards.push(card(img, { off: V(dx, dy, dz), w, flip: rnd() < .5 ? 1 : 0, near: FADE, align: .85 }));
    add(M[i % 4], 0, 0, 0, g.w); add(M[(i + 2) % 4], between(-.35, .35) * g.w, between(.18, .34) * g.w, between(-20, 40), g.w * between(.55, .75)); add(puff(), between(-.7, .7) * g.w, -between(.24, .4) * g.w, between(-60, 10), g.w * between(.24, .4)); add(puff(), between(.6, .9) * g.w * (rnd() < .5 ? -1 : 1), between(-.2, .2) * g.w, between(-40, 60), g.w * between(.14, .3));
    if (i % 2) add(M[(i + 1) % 4], between(-.6, .6) * g.w, -between(.1, .3) * g.w, between(-10, 30), g.w * between(.35, .5)); groups.push(g);
  }
  // 能飞穿的薄云：低空几缕
  const veils = []; for (let i = 0; i < 12; i++) veils.push({ x: between(-.5, .5) * 3600, y: between(-.5, .5) * 3600, c: card(i % 3 === 2 ? 'C2' : 'V1', { pos: V(0, 0, between(230, 620)), w: between(260, 520), thin: between(.45, .7), flip: rnd() < .5 ? 1 : 0, near: [18, 110] }) });
  // 穿云时从身边掠过的小云絮：只在漂着的云附近出现，绕着镜头循环
  const tufts = []; for (let i = 0; i < 26; i++) tufts.push({ at: V(rnd(), rnd(), rnd()), c: card(['V1', 'M3', 'B2', 'V1', 'M4'][i % 5], { w: between(24, 62), thin: i % 5 % 3 ? 0 : between(.7, .95), flip: rnd() < .5 ? 1 : 0, near: [9, 38], show: 0, align: .7 }) });

  const N = cards.length, quad = new THREE.PlaneGeometry(1, 1), geo = new THREE.InstancedBufferGeometry(); geo.index = quad.index; geo.setAttribute('position', quad.attributes.position); geo.setAttribute('uv', quad.attributes.uv); geo.instanceCount = N;
  const at = {}; for (const k of ['aAt', 'aRect', 'aBox', 'aMisc', 'aTune']) { const n = k === 'aTune' ? 2 : 4; at[k] = new THREE.InstancedBufferAttribute(new Float32Array(N * n), n); at[k].setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, at[k]); }
  const clouds = new THREE.Mesh(geo, cloudMaterial(Object.assign(common(), { uAtlas: { value: atlas }, uAtlasPx: { value: sheet.size }, uRange: { value: sheet.range }, uGain: { value: sheet.gain } }))); clouds.name = '云'; clouds.renderOrder = -900; clouds.frustumCulled = false; group.add(clouds);
  const order = cards.slice(), put = (a, i, x, y, z, w) => { const v = a.array; i *= 4; v[i] = x; v[i + 1] = y; v[i + 2] = z; v[i + 3] = w; }, buf = new THREE.Vector2();

  const life = createLife(ctx, group, { rnd, between });
  const beams = createBeams(group, { between, stroke });

  // 走出旧地图以后，整片天跟着人走，不然远处的塔云会贴到脸上；朝富士山的方向，云让开，山顶才干净
  const fuji = terrain.fuji, off = new THREE.Vector2(); for (const c of cards) if (!c.ring) c.home = c.pos.clone();
  const loose = new Set([...groups.flatMap(g => g.cards), ...veils.map(v => v.c), ...tufts.map(f => f.c)]);
  const thin = new Set([...veils.map(v => v.c), ...tufts.map(f => f.c)]);
  const follow = eye => { const r = Math.hypot(eye.x, eye.y), k = r > 1500 ? 1 - 1500 / r : 0; off.set(Math.round(eye.x * k / 20) * 20, Math.round(eye.y * k / 20) * 20); wind.shadeAt.value.copy(off); for (const c of cards) if (c.home && !loose.has(c)) { c.pos.x = c.home.x + off.x; c.pos.y = c.home.y + off.y; } };
  const parting = (c, eye, dt) => { // 1 照常，0 散开。按方位角差算，把云自己多宽、山有多宽都算上；整朵慢慢化掉，不停在碎成一半的样子
    const [sx, sy] = fuji.summit, fx = sx - eye.x, fy = sy - eye.y, fd = Math.hypot(fx, fy); let want = 1;
    if (fd > 900 && !thin.has(c)) { const x = c.pos.x - eye.x, y = c.pos.y - eye.y, a = Math.abs(Math.atan2(fx * y - fy * x, fx * x + fy * y)), half = Math.atan(c.w * .5 / Math.max(Math.hypot(x, y), 1)), hill = Math.atan(1150 / fd), low = c.pos.z - eye.z < Math.hypot(x, y) * (sz(fd, eye) + .035); want = (low && a < half * .75 + hill * (c.part === 1 ? .62 : .72)) || (loose.has(c) && c.show < .97 && a < half + hill * .5) ? 0 : 1; } // 漂到边界正在化掉的云，也不挡在山前
    if (c.part === undefined || jumped) c.veil = want; c.part = want; c.veil += clamp(want - c.veil, -dt / 5, dt / 5); return c.veil;
  }, sz = (fd, eye) => (fuji.summit[2] - eye.z) / fd; let jumped = true; const was = new THREE.Vector3(1e9, 0, 0);

  let run = DRIFT * wind.time.value; // 云飘出去多远。风大时飘得快，所以按每帧累加，不能拿时间直接乘
  function update(dt, t) {
    run += DRIFT * dt * (1 + 2.2 * Math.max(0, wind.power.value - 1)); if (fuji) { follow(camera.position); wind.peak.value.set(fuji.summit[0], fuji.summit[1], fuji.summit[2], 1.72); wind.peakSun.value.copy(light.wbSunDir.value); jumped = was.distanceTo(camera.position) > 120; was.copy(camera.position); }
    const eye = camera.position, sun = light.wbSunDir.value, dx = wind.dir.value.x * run, dy = wind.dir.value.y * run; let k = 0, inCloud = 0;
    const aloft = smoothstep(eye.z - Math.max(terrain.height(eye.x, eye.y), 0), 50, 160); // 站在地上时头顶的薄纱会被放得很大，像抹布，只在飞起来后出现
    const flatX = sun.x / Math.max(sun.z, .3), flatY = sun.y / Math.max(sun.z, .3), dark = lerp(.62, .34, light.wbNight.value) * (1 - .85 * light.wbRain.value.y); // 雨天满天是云，地上看不出一块块云影
    for (const g of groups) {
      const x = mod(g.x + dx - off.x + DOMAIN / 2, DOMAIN) - DOMAIN / 2 + off.x, y = mod(g.y + dy - off.y + DOMAIN / 2, DOMAIN) - DOMAIN / 2 + off.y, edge = 1 - smoothstep(Math.max(Math.abs(x - off.x), Math.abs(y - off.y)), DOMAIN * .41, DOMAIN * .495);
      for (const c of g.cards) { c.pos.set(x + c.off.x, y + c.off.y, g.z + c.off.z); c.show = edge; }
      inCloud = Math.max(inCloud, (1 - smoothstep(Math.hypot(eye.x - x, eye.y - y), g.w * .30, g.w * .62)) * (1 - smoothstep(Math.abs(eye.z - g.z - g.w * .16), g.w * .2, g.w * .4)) * edge);
      if (k < MAX_CLOUDS) wind.clouds.value[k++].set(x - flatX * (g.z - 40), y - flatY * (g.z - 40), g.w * .56, dark * edge);
    }
    for (; k < MAX_CLOUDS; k++) wind.clouds.value[k].w = 0;
    for (const v of veils) { const x = mod(v.x + dx * 1.15 - off.x + 1800, 3600) - 1800, y = mod(v.y + dy * 1.15 - off.y + 1800, 3600) - 1800; v.c.pos.x = x + off.x; v.c.pos.y = y + off.y; v.c.show = (1 - smoothstep(Math.max(Math.abs(x), Math.abs(y)), 1450, 1780)) * aloft; }
    const B = 260; for (const f of tufts) { const c = f.c; c.pos.set(eye.x + mod(f.at.x * B + dx - eye.x, B) - B / 2, eye.y + mod(f.at.y * B + dy - eye.y, B) - B / 2, eye.z + mod(f.at.z * 120 - eye.z, 120) - 64); const e = Math.max(Math.abs(c.pos.x - eye.x), Math.abs(c.pos.y - eye.y)) / (B / 2); c.show = inCloud * (1 - smoothstep(e, .7, .98)); }
    for (const c of cards) {
      if (c.ring) { const a = c.ring.a + Math.sin(t * .011 + c.seed) * .10; c.pos.x = c.ring.p.x + Math.cos(a) * c.ring.r; c.pos.y = c.ring.p.y + Math.sin(a) * c.ring.r; }
      c.d = Math.hypot(c.pos.x - eye.x, c.pos.y - eye.y, c.pos.z - eye.z);
    }
    order.sort((a, b) => b.d - a.d);
    for (let i = 0; i < N; i++) {
      const c = order[i], r = c.r, u = r.uv, b = r.box, show = (c.near ? c.show * smoothstep(c.d, c.near[0], c.near[1]) : c.show) * (fuji && !c.ring ? parting(c, eye, dt) : 1);
      put(at.aAt, i, c.pos.x, c.pos.y, c.pos.z, c.w); put(at.aRect, i, u[0], u[1], u[2], u[3]); put(at.aBox, i, b[0], b[2], c.thin ? .5 : b[1], r.size[1] / r.size[0]); put(at.aMisc, i, c.flip, c.thin, c.seed, show); at.aTune.array[i * 2] = c.align; at.aTune.array[i * 2 + 1] = c.mist;
    }
    for (const a of Object.values(at)) a.needsUpdate = true;
    group.userData.stars.material.uniforms.uPx.value = ctx.gl.getDrawingBufferSize(buf).y / 900; group.userData.stars.visible = light.wbNight.value > .5;
    life.update(dt, t); beams.update(dt, t);
  }
  update(0, wind.time.value);
  return { group, update, sunDisc, clouds, life, cards, peaks, stats: { cards: N } };
}

// ---- 萤火虫和鸟
function createLife(ctx, group, { rnd, between }) {
  const { terrain, hero } = ctx, ground = (x, y) => { const h = terrain.height(x, y), w = terrain.water(x, y); return Math.max(h, w); }, buf = new THREE.Vector2();
  // 萤火虫：围着主角一圈安家，走远了就悄悄（灭着的时候）搬到前面去；偏爱水边和草地
  const n = 120, R = 30, pos = new Float32Array(n * 3), aK = new Float32Array(n * 4), bugs = [];
  const settle = (b, far) => { let best = -1; for (let k = 0; k < 4; k++) { const a = rnd() * 6.283, r = far ? between(R * .55, R * .95) : Math.sqrt(rnd()) * R, x = hero.pos.x + Math.cos(a) * r, y = hero.pos.y + Math.sin(a) * r, wet = terrain.water(x + 5, y) > terrain.height(x + 5, y) || terrain.water(x - 5, y) > terrain.height(x - 5, y), score = terrain.green(x, y) + (wet ? .5 : 0) + rnd() * .3; if (score > best) { best = score; b.x = x; b.y = y; } } b.z = ground(b.x, b.y) + between(.25, 1.9); b.on = 0; };
  for (let i = 0; i < n; i++) { const b = { x: 0, y: 0, z: 0, on: 0, f: between(.5, 1.1), s: rnd() * 6.283, w: between(.6, 2.6) }; settle(b, false); bugs.push(b); aK.set([between(.7, 1.35), rnd() * 6.283, between(.55, 1.3), 0], i * 4); }
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); fg.setAttribute('aK', new THREE.BufferAttribute(aK, 4).setUsage(THREE.DynamicDrawUsage));
  const flies = new THREE.Points(fg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: bindLight({ uPx: { value: 900 } }),
    vertexShader: `${lightGLSL} attribute vec4 aK; uniform float uPx; varying float vA, vS;
      void main() { float s = sin(wbTime * aK.z * 1.9 + aK.y), g = smoothstep(-.25, .6, s); vA = g * aK.w * smoothstep(.2, .8, wbNight) * (1.0 - smoothstep(.02, .2, wbSnow.x));
        vec4 e = viewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * e; vS = clamp(uPx * .42 * aK.x / max(-e.z, .3), 7.0, uPx * .075); gl_PointSize = vS; if (vA < .01) gl_Position = vec4(2.0, 2.0, 2.0, 0.0); }`,
    fragmentShader: `varying float vA, vS;
      void main() { float r = length(gl_PointCoord - .5) * 2.0, e = 2.0 / vS; float core = 1.0 - smoothstep(.24 - e, .24 + e, r), ring = 1.0 - smoothstep(.22, .62, r), out_ = 1.0 - smoothstep(.40, .96, r);
        gl_FragColor = vec4(mix(vec3(.80, .95, .06), vec3(1.0, .93, .34), core), (core + ring * .38 + out_ * .16) * vA);
        #include <colorspace_fragment>
      }` }));
  flies.name = '萤火虫'; flies.frustumCulled = false; flies.renderOrder = 4; group.add(flies);

  // 鸟：一只 20 个面，翅膀两节，在顶点着色器里扇
  const T = [], tri = (...v) => { for (const p of v) T.push(p[0], p[1], p[2]); };
  const nose = [.66, 0, .015], neck = [.30, 0, .05], back = [-.05, 0, .10], belly = [.0, 0, -.09], tail = [-.62, 0, .01], L = [.06, .085, .02], Q = [.06, -.085, .02];
  tri(nose, neck, L); tri(nose, Q, neck); tri(nose, L, belly); tri(nose, belly, Q); tri(neck, back, L); tri(neck, Q, back); tri(back, tail, L); tri(back, Q, tail); tri(L, tail, belly); tri(Q, belly, tail);
  for (const s of [1, -1]) { const a = [.20, .06 * s, .04], b = [-.18, .06 * s, .03], m = [-.20, .28 * s, .03], c = [.30, .46 * s, .04], d = [-.10, .52 * s, .03], f = [-.10, .80 * s, .03], e = [-.20, 1.12 * s, .03]; tri(a, m, b); tri(a, c, m); tri(m, c, d); tri(c, f, d); tri(c, e, f); }
  const bg = new THREE.InstancedBufferGeometry(); bg.setAttribute('position', new THREE.Float32BufferAttribute(T, 3));
  // 雁阵按人字排开绕山谷大圈；海鸟各飞各的，多滑翔少扇翅
  const birds = [], home = hero.pos.clone(); let sea = null; for (let r = 200; r < 2400 && !sea; r += 80) for (let k = 0; k < 24 && !sea; k++) { const a = k / 24 * 6.283, x = Math.cos(a) * r, y = Math.sin(a) * r, w = terrain.water(x, y); if (w !== terrain.NONE && w < 1 && w > -1) sea = V(x, y, 0); }
  const flocks = [{ n: 11, cx: -160, cy: 260, rx: 1250, ry: 900, z: 330, sp: 15, ph: 3.55, dir: 1, sc: 2.5 }, { n: 7, cx: 260, cy: -100, rx: 1000, ry: 1150, z: 430, sp: 14, ph: 1.3, dir: -1, sc: 2.4 }];
  flocks.forEach(f => { for (let i = 0; i < f.n; i++) birds.push({ f, row: Math.ceil(i / 2), side: i % 2 ? 1 : -1, ph: i * .7, sc: f.sc * between(.94, 1.06), kind: 0, jx: between(-.6, .6), jy: between(-.6, .6) }); });
  const gulls = (c, n, r0, r1, z0, z1) => { for (let i = 0; i < n; i++) birds.push({ g: { c, r: between(r0, r1), z: between(z0, z1), w: between(.09, .16) * (rnd() < .5 ? 1 : -1), e: between(.6, 1) }, ph: rnd() * 6.283, sc: between(1.0, 1.35), kind: 1 }); };
  gulls(V(home.x - 40, home.y + 60, 0), 6, 45, 120, 34, 70); if (sea) gulls(sea, 8, 60, 220, 18, 60);
  const m = birds.length, A = new THREE.InstancedBufferAttribute(new Float32Array(m * 4), 4), B = new THREE.InstancedBufferAttribute(new Float32Array(m * 4), 4); A.setUsage(THREE.DynamicDrawUsage); B.setUsage(THREE.DynamicDrawUsage); bg.setAttribute('aA', A); bg.setAttribute('aB', B); bg.setAttribute('aS', new THREE.InstancedBufferAttribute(new Float32Array(birds.map(b => b.sc)), 1)); bg.instanceCount = m;
  const flock = new THREE.Mesh(bg, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: bindLight({}),
    vertexShader: `attribute vec4 aA, aB; attribute float aS; varying vec3 vP; varying float vKind, vTip;
      void main() { vec3 p = position; float k = aB.w, y = abs(p.y); if (k < .5 && p.x > .2 && y < .05) p.x = p.x * 1.55 - .08; // 雁的脖子长
        float s = sign(p.y); // aA 位置+朝向，aB 扇翅相位、幅度、侧倾、种类
        float a1 = sin(aB.x) * aB.y + mix(.05, .22, k), a2 = sin(aB.x - .9) * aB.y * 1.25 - mix(.0, .38, k), y1 = min(y, .5), y2 = max(y - .5, 0.0); if (y > .055) { p.y = s * (cos(a1) * y1 + cos(a1 + a2) * y2); p.z += sin(a1) * y1 + sin(a1 + a2) * y2; }
        vTip = y; vKind = k; float c = cos(aB.z), n = sin(aB.z); p = vec3(p.x, p.y * c - p.z * n, p.y * n + p.z * c); c = cos(aA.w); n = sin(aA.w); p *= aS; vP = aA.xyz + vec3(p.x * c - p.y * n, p.x * n + p.y * c, p.z);
        gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `${lightGLSL} varying vec3 vP; varying float vKind, vTip;
      void main() { vec3 N = normalize(cross(dFdx(vP), dFdy(vP))); if (dot(N, cameraPosition - vP) < 0.0) N = -N;
        vec3 base = mix(mix(vec3(.105, .095, .088), vec3(.045, .043, .045), smoothstep(.45, .6, vTip)), mix(vec3(.90, .90, .86), vec3(.16, .18, .21), step(.86, vTip)), vKind);
        gl_FragColor = vec4(wbHaze(mix(wbPaint(base, N, 1.0, .5, 0.0, 0.0), base * wbMid, .45), vP, cameraPosition), 1.0);
        #include <colorspace_fragment>
      }` }));
  flock.name = '雁群和海鸟'; flock.frustumCulled = false; group.add(flock);

  const put = (a, i, x, y, z, w) => { const v = a.array; i *= 4; v[i] = x; v[i + 1] = y; v[i + 2] = z; v[i + 3] = w; };
  function update(dt, t) {
    const night = light.wbNight.value; flies.visible = night > .22 && light.wbRain.value.y < .1;
    if (flies.visible) {
      flies.material.uniforms.uPx.value = ctx.gl.getDrawingBufferSize(buf).y;
      for (let i = 0; i < n; i++) { const b = bugs[i], d = Math.hypot(b.x - hero.pos.x, b.y - hero.pos.y); if (d > R) { b.on -= dt * 1.5; if (b.on <= 0) settle(b, d < R * 3); } else b.on = Math.min(1, b.on + dt * .6 + (dt === 0 ? 1 : 0));
        const q = t * b.f; pos[i * 3] = b.x + Math.sin(q * .9 + b.s) * b.w + Math.sin(q * 2.3 + b.s * 3) * .35; pos[i * 3 + 1] = b.y + Math.cos(q * .7 + b.s * 2) * b.w + Math.sin(q * 1.9 + b.s) * .3; pos[i * 3 + 2] = b.z + Math.sin(q * 1.3 + b.s * 5) * .45; aK[i * 4 + 3] = clamp(b.on, 0, 1); }
      fg.attributes.position.needsUpdate = true; fg.attributes.aK.needsUpdate = true;
    }
    for (let i = 0; i < m; i++) {
      const b = birds[i]; let x, y, z, yaw, bank, flap, amp;
      if (b.f) { const f = b.f, a = f.ph + f.dir * t * f.sp / ((f.rx + f.ry) / 2), hx = -Math.sin(a) * f.rx * f.dir, hy = Math.cos(a) * f.ry * f.dir, l = Math.hypot(hx, hy), ux = hx / l, uy = hy / l, bk = b.row * 2.5 * f.sc * .62 + b.jx, sd = b.side * b.row * 2.1 * f.sc * .62 + b.jy;
        x = f.cx + Math.cos(a) * f.rx - ux * bk - uy * sd; y = f.cy + Math.sin(a) * f.ry - uy * bk + ux * sd; z = f.z + Math.sin(t * .35 + b.ph) * 1.4 + Math.sin(t * .05 + f.ph) * 25; yaw = Math.atan2(uy, ux); bank = -.06 * f.dir; flap = t * 6.4 - b.row * .55 + b.ph * .2; amp = .50; }
      else { const g = b.g, a = b.ph + t * g.w, w = Math.sign(g.w); x = g.c.x + Math.cos(a) * g.r; y = g.c.y + Math.sin(a) * g.r * g.e; z = Math.max(ground(g.c.x, g.c.y), 0) + g.z + Math.sin(t * .23 + b.ph * 3) * 6; yaw = Math.atan2(Math.cos(a) * g.e * w, -Math.sin(a) * w); bank = -.32 * w; const go = smoothstep(Math.sin(t * .31 + b.ph * 7), .2, .7); flap = t * 7.5 + b.ph; amp = .06 + .5 * go; }
      put(A, i, x, y, z, yaw); put(B, i, flap, amp, bank, b.kind);
    }
    A.needsUpdate = B.needsUpdate = true;
  }
  return { update, flies, flock, birds: A };
}

// ---- 斜光束：顺着太阳方向的长条，只在朝太阳看时出现，早晚明显、正午几乎没有。边缘是笔触条纹，不是一团光晕
function createBeams(group, { between, stroke }) {
  const n = 20, g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1, 1, 8), k = new Float32Array(n * 4); g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
  for (let i = 0; i < n; i++) k.set([between(0, 1), between(0, 1), between(0, 1), between(0, 1)], i * 4); g.setAttribute('aK', new THREE.InstancedBufferAttribute(k, 4)); g.instanceCount = n;
  const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: bindLight({ uStroke: { value: stroke }, uPower: { value: 0 } }),
    vertexShader: `${lightGLSL} attribute vec4 aK; uniform float uPower; varying vec2 vQ; varying float vA, vSeed; varying vec3 vP;
      void main() { const vec3 BOX = vec3(130.0, 130.0, 26.0); vec3 c = cameraPosition + mod(vec3(aK.xy * BOX.xy, 0.0) - vec3(cameraPosition.xy, 0.0) + vec3(BOX.xy * .5, 0.0), vec3(BOX.xy, 1.0)) - vec3(BOX.xy * .5, 0.0); c.z = cameraPosition.z + 4.0 + aK.z * 16.0;
        float len = mix(46.0, 80.0, aK.w), wide = mix(4.0, 15.0, aK.z * aK.w + .1); vec3 mid = c + wbSunDir * position.y * len, side = normalize(cross(wbSunDir, normalize(cameraPosition - mid) + vec3(1e-4))); vP = mid + side * position.x * wide; vQ = uv; vSeed = aK.x * 7.0 + aK.w;
        vec3 to = normalize(vP - cameraPosition); float d = distance(vP, cameraPosition); vec3 e = 1.0 - smoothstep(BOX * .34, BOX * .5, abs(vec3(c.xy - cameraPosition.xy, 0.0)));
        vA = uPower * smoothstep(.45, .95, dot(to, wbSunDir)) * smoothstep(5.0, 16.0, d) * e.x * e.y * (.6 + .4 * sin(wbTime * (.12 + .1 * aK.w) + aK.y * 20.0)); gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }`,
    fragmentShader: `uniform vec3 wbHazeSun; uniform sampler2D uStroke; varying vec2 vQ; varying float vA, vSeed; varying vec3 vP;
      void main() { float s = texture2D(uStroke, vec2(vQ.x * .34 + vSeed, vSeed * .37 + vQ.y * .04)).b, e = smoothstep(.0, .22, vQ.x) * smoothstep(1.0, .78, vQ.x); float a = vA * e * (.55 + smoothstep(.42, .56, s) * .6) * pow(max(sin(clamp(vQ.y, 0.0, 1.0) * 3.14159), 0.0), 1.6); if (a < .002) discard;
        gl_FragColor = vec4(wbHazeSun, a);
        #include <colorspace_fragment>
      }` }));
  mesh.name = '斜光束'; mesh.frustumCulled = false; mesh.renderOrder = 5; group.add(mesh);
  return { mesh, update() { const z = light.wbSunDir.value.z, p = (1 - smoothstep(z, .28, .62)) * .055 * (1 - smoothstep(light.wbNight.value, .4, .8)); mesh.material.uniforms.uPower.value = p; mesh.visible = p > .003; } };
}

// 测试台：按真实双峰的山脊搭一片向远处伸展的坡，作云的对照
export async function bench(ctx) {
  const { paintMaterial } = await import('./paint.js'), ridge = (pts, c) => { const o = []; for (let i = 0; i + 1 < pts.length; i++) { const [a, b, h] = pts[i], [x, y, z] = pts[i + 1], n = Math.max(1, Math.hypot(x - a, y - b) / c | 0); for (let k = 0; k < n; k++) o.push([a + (x - a) * k / n, b + (y - b) * k / n, h + (z - h) * k / n]); } return o; };
  const near = [[[-860, 800, 560], [-735, 872, 362], [-650, 900, 372], [-560, 930, 446]], [[-860, 800, 560], [-790, 570, 372], [-590, 330, 228], [-320, 120, 84]], [[-560, 930, 446], [-490, 670, 318], [-310, 460, 200], [-120, 255, 72]], [[-960, 860, 440], [-1130, 1080, 250]]].flatMap(p => ridge(p, 26));
  const far = [[[-3100, -500, 380], [-2650, 1100, 760], [-2250, 1900, 820], [-800, 2850, 640], [100, 3000, 500], [1900, 3150, 300]], [[-4000, 400, 640], [-3100, 2600, 1020], [-900, 3900, 760], [500, 4100, 580]]].flatMap(p => ridge(p, 160));
  const fold = (x, y) => Math.sin(x * .011 + Math.sin(y * .007) * 2) * Math.sin(y * .013 + 1.3) * 9 + Math.sin(x * .031 + y * .023) * 3, peak = (x, y, list) => { let h = -40; for (const p of list) { const c = 1.25 + .95 * smoothstep(p[2], 100, 450), v = p[2] - c * Math.pow((x - p[0]) ** 2 + (y - p[1]) ** 2 + 1, .41); if (v > h) h = v; } return h; };
  const height = (x, y) => { const m = Math.max(peak(x, y, near), Math.hypot(x, y) > 1500 ? peak(x, y, far) : -40); return Math.max(m + fold(x, y) * .8, 26 + fold(x, y) + clamp(-x * .06, -30, 40) + clamp(y * .02, -20, 30) - smoothstep(-y - x * .3, 500, 1500) * 70); };
  Object.assign(ctx.terrain, { height, water: (x, y) => height(x, y) < 0 ? 0 : ctx.terrain.NONE, green: () => .3 }); ctx.camera.far = 30000; ctx.camera.updateProjectionMatrix();
  for (const n of ['测试台地面', '天空底']) { const o = ctx.scene.getObjectByName(n); if (o) o.visible = false; }
  const mat = paintMaterial({ name: '对照坡', tex: 'TEX_M4_StageGrass', span: 26, box: true });
  for (const [half, n, hole] of [[1400, 280, 0], [5200, 130, 1360]]) {
    const g = new THREE.PlaneGeometry(half * 2, half * 2, n, n), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, height(p.getX(i), p.getY(i)) - (hole && Math.max(Math.abs(p.getX(i)), Math.abs(p.getY(i))) < hole ? 60 : 0)); g.computeVertexNormals();
    g.setAttribute('aCol', new THREE.BufferAttribute(new Uint8Array(p.count * 4).fill(122), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(new Uint8Array(p.count * 4), 4, true)); const m = new THREE.Mesh(g, mat); m.name = '对照坡'; ctx.scene.add(m);
  }
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(60000, 60000), new THREE.ShaderMaterial({ uniforms: bindLight({}), vertexShader: 'varying vec3 vP; void main(){ vP = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); }',
    fragmentShader: `${lightGLSL} varying vec3 vP; void main(){ gl_FragColor = vec4(wbHaze(mix(wbSkyMid, wbSkyTop, .4) * .8, vP, cameraPosition), 1.0);
      #include <colorspace_fragment>
    }` })); sea.name = '海'; ctx.scene.add(sea);
  ctx.hero.pos.set(-13, -57, height(-13, -57)); const sky = await createSky(ctx); ctx.sky = sky; return sky;
}
