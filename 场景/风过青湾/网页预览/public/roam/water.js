import * as THREE from 'three';
import { light, bindLight, lightGLSL } from './light.js';
import { siteGLSL } from './land.js';
import { groundGLSL } from '../terrain.js';
import { tile } from './paint.js';
import { surfGrid, surfVertex, surfFragment, surfUniforms, soundings } from './surf.js';

// 河与海：先把岸上的东西沿水面翻过去再画一遍当倒影，再叠水色、顺流的笔触、岸边白沫和人踩出来的水圈。
// 第 1 层（layers 1）的东西不进倒影：草、花瓣、水自己。
export const NO_MIRROR = 1;
// 第 2 层：离水面远、平时不进倒影的房子和静物。雨天路面积了水，倒影按地面高度拍，这时要把它们也拍进去
export const POOL_MIRROR = 2;
const RINGS = 14, rings = { value: Array.from({ length: RINGS }, () => new THREE.Vector4(0, 0, 99, 0)) }; let ringAt = 0;
export function ripple(x, y, strength = 1) { rings.value[ringAt].set(x, y, 0, strength); ringAt = (ringAt + 1) % RINGS; }

// 泡在水里的人：xy 位置，z 有多少（0–1），w 游多快；dir 朝哪游。海、河、湖三种水面共用
export const bather = { value: new THREE.Vector4(0, 0, 0, 0) }, batherDir = { value: new THREE.Vector2(1, 0) };
const bathGLSL = `
  uniform vec4 wbRings[${RINGS}], wbBather; uniform vec2 wbBatherDir;
  float wbRingLines(vec2 p) {
    float s = 0.0;
    for (int i = 0; i < ${RINGS}; i++) { vec4 r = wbRings[i]; if (r.z > 2.6) continue; float d = length(p - r.xy) + (texture2D(wbBrush, p * .7).r - .5) * .16;
      for (int k = 0; k < 3; k++) { float R = (r.z - float(k) * .26) * 1.15; if (R <= 0.0) continue; s = max(s, (1.0 - smoothstep(.018, .040 + R * .012, abs(d - R))) * (1.0 - r.z / 2.6) * r.w); } }
    if (wbRain.y > .01) s = max(s, wbDrops(p, (fwidth(p.x) + fwidth(p.y)) * 350.0).z * .8); // 下雨时水面上一圈圈的雨点；按一个像素盖多大一块水面估远近，从天上往下看才不会闪
    return s;
  }
  // 身子四周一圈翻着的白沫；游起来身后拖出八字浪，脚后是一溜碎沫
  float wbBathe(vec2 p) {
    if (wbBather.z < .01) return 0.0; vec2 q = p - wbBather.xy; float r = length(q); if (r > 8.0) return 0.0;
    float n = texture2D(wbBrush, p * .85 + vec2(wbTime * .05, -wbTime * .07)).r, n2 = texture2D(wbBrush, p * 2.3 - wbTime * .09).r, v = smoothstep(.25, 2.0, wbBather.w), back = -dot(q, wbBatherDir), side = abs(q.x * wbBatherDir.y - q.y * wbBatherDir.x);
    float ring = (1.0 - smoothstep(.02, .09, abs(r - .40 - .05 * sin(wbTime * 2.6) + (n - .5) * .34))) * smoothstep(.40, .52, n2);
    float arm = (1.0 - smoothstep(.02, .07 + back * .03, abs(side - .20 - back * .36 + (n - .5) * .42))) * smoothstep(.1, .7, back) * (1.0 - smoothstep(2.2, 6.2, back)) * smoothstep(.36, .50, n2);
    float churn = (1.0 - smoothstep(.14, .46, side + (n - .5) * .5)) * smoothstep(.35, .8, back) * (1.0 - smoothstep(1.3, 3.4, back)) * smoothstep(.50, .60, n2);
    return max(ring * .85, v * max(arm * .85, churn)) * wbBather.z;
  }`;

// coast（可选）：富士山那边的海岸，{ glsl, uniforms }，海水的深浅和白沫从它的地形取
export function buildWater({ gl, scene, camera, world, terrain, land, coast = null }) {
  const T = world.userData.textures, brush = tile('TEX_M4_Stone_brk.jpg', false), dab = tile('TEX_M4_Stonehouse_Water_brk.jpg', false), streak = tile('TEX_M4_Wood_brk.jpg', false); // dab：叶形的横笔，河面的水纹都用它
  const target = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, samples: 0 }); target.texture.name = '倒影';
  const eye = new THREE.PerspectiveCamera(); eye.layers.set(0); eye.matrixAutoUpdate = false;
  const shared = { wbMirror: { value: target.texture }, wbMirrorMat: { value: new THREE.Matrix4() }, wbMirrorZ: { value: 0 }, wbMirrorOn: { value: 0 }, wbRings: rings, wbBather: bather, wbBatherDir: batherDir, wbBrush: { value: brush }, wbStreak: { value: streak }, wbDab: { value: dab }, wbHeight: { value: terrain.texture }, ...land.uniforms };
  const waterGLSL = `
    uniform sampler2D wbMirror, wbBrush, wbStreak, wbDab; uniform mat4 wbMirrorMat; uniform float wbMirrorZ, wbMirrorOn; ${bathGLSL}
    float wbCut2(float v, float e) { float w = max(fwidth(v) * .8, .004); return smoothstep(e - w, e + w, v); } // 边缘利落又不锯齿的阈值
    // 倒影：在镜像画面里取这一点；没有镜像时用天色代替。wob 为水纹造成的错位
    vec3 wbReflect(vec3 p, vec3 V, vec3 n, vec2 wob) {
      vec3 sky = mix(mix(wbSkyLow, wbSkyMid, smoothstep(.02, .30, V.z)), wbSkyTop, smoothstep(.25, .85, V.z) * .8);
      if (wbMirrorOn < .5) return sky;
      // 河有落差，镜像只按一个水位拍；上游的水面还是斜的，常常比镜头都高，按水平面算反射会朝着地底下去，取到一块空白的天。
      // 所以离镜像水位越远，越按水面真正的倾斜求反射方向，再往前推到岸上的树那么远（约 34 米）去镜像里找：从岸坡、树冠到天色是连着变的
      float lift = smoothstep(.0, .8, abs(p.z - wbMirrorZ)); vec3 R = reflect(-V, normalize(mix(vec3(0.0, 0.0, 1.0), n, lift))), far = p + R * min(34.0, 2.0 + distance(cameraPosition, p) * .8) * lift;
      vec4 q = wbMirrorMat * vec4(far.xy, max(far.z, wbMirrorZ), 1.0); vec2 uv = q.xy / q.w * .5 + .5 + wob; vec2 e = max(-uv, uv - 1.0); float off = max(q.w > .0 ? 0.0 : 1.0, smoothstep(.02, .24, max(e.x, e.y))); uv = 1.0 - abs(1.0 - abs(uv)); // 稍稍超出镜像画面的部分对折回来取，再远渐渐换成天色：不拉丝，也不留硬边
      vec3 hit = texture2D(wbMirror, uv).rgb; if (wbShow > .5) for (int i = 1; i <= 7; i++) { float k = float(i); vec2 o = vec2(wob.x * 1.6 * sin(k * 2.3), .0095 * k * (1.0 + k * .10)); hit += (max(texture2D(wbMirror, uv + o).rgb - .16, 0.0) + max(texture2D(wbMirror, uv - o).rgb - .16, 0.0)) * (1.0 - k / 8.0) * .20; } // 放花火时，亮的东西在水里拖成一道道竖的光
      return mix(hit, sky, off);
    }
    `;
  const river = new THREE.ShaderMaterial({
    name: '河', side: THREE.DoubleSide, transparent: true, uniforms: bindLight({ ...shared }),
    vertexShader: `attribute vec3 riverFields; varying vec3 vP, vF, vN; varying vec2 vUv; void main() { vP = position; vF = riverFields; vN = normal; vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      ${lightGLSL}${siteGLSL}${groundGLSL}${waterGLSL}
      varying vec3 vP, vF, vN; varying vec2 vUv;
      void main() {
        
        vec2 p = vP.xy; vec3 V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime;
        vec4 gr = wbGround(p); float edge = vF.x, steep = vF.y, depth = clamp(vP.z - gr.x, 0.0, 3.0);
        vec2 m = vUv * 24.0; float flow = m.y - t * .55; // 换成米：m.x 横过河面，m.y 顺流
        // 水纹：叶形的笔触，横向铺得密、顺流铺得疏，落到水面上长宽相近，从哪个方向看过去都压成一片片横的，不会变成斜排的刮痕
        float t1 = texture2D(wbDab, vec2(m.x / 5.6, flow / 19.0)).r, t2 = texture2D(wbDab, vec2(m.x / 2.3 + .37, (m.y - t * .8) / 8.1 + .2)).r, b = texture2D(wbBrush, p / 3.7 + vec2(t * .010, -t * .016)).r;
        float calm = 1.0 - smoothstep(.05, .22, steep), graze = pow(1.0 - max(V.z, 0.0), 2.6), farK = smoothstep(25.0, 170.0, d), nearK = 1.0 - smoothstep(18.0, 60.0, d), foot = smoothstep(8.0, 34.0, d); // foot：贴着镜头的笔触收淡，免得一笔占半个画面
        // 倒影被水纹打碎：一片笔触错开一点，边缘就是一片片横着的叶形
        float w1 = floor((mix(t1, t2, nearK * .55) - .5) * 9.0 + .5) / 9.0; vec2 wob = vec2(w1 * .012, abs(w1) * .034) * (.45 + .55 * calm) * (1.0 - .75 * farK);
        vec3 refl = wbReflect(vP, V, normalize(vN), wob);
        // 水色：岸边透出河底的暖褐，往中间变青、变蓝
        vec3 bed = mix(vec3(.21, .22, .11), vec3(.085, .25, .20), smoothstep(.05, .55, depth)) * (.84 + .32 * wbCut2(b, .53));
        vec3 body = mix(bed, vec3(.050, .255, .320), smoothstep(.12, .85, depth));
        float vis = wbVis(vP, vec3(0.0, 0.0, 1.0)); body = mix(body * vec3(.42, .52, .66), body, vis) * wbMoodMul(vis);
        // 水越陡越碎，映不出清楚的倒影：急流里倒影退掉，露出溪水自己的蓝；不然站在前面的人会被拖成一道红影映在浪上
        body = mix(body, vec3(.080, .345, .520) * mix(vec3(.42, .52, .66), vec3(1.0), vis) * wbMoodMul(vis), (1.0 - calm) * smoothstep(.10, .5, depth));
        vec3 c = mix(body, refl, clamp(.34 + graze * .70, 0.0, .95) * mix(.10, 1.0, calm));
        float patchy = wbN2(vec2(m.x / 7.0, flow / 13.0)); // 有笔触的地方和留白的地方分开
        c = mix(c, c * vec3(.62, .77, .84), (1.0 - wbCut2(t1, .33)) * .50 * calm * (.3 + .7 * foot) * smoothstep(.22, .55, patchy));                // 成片的深色水纹
        c = mix(c, c * 1.10 + wbSkyLow * .10, wbCut2(t1, .74) * .42 * calm * foot * smoothstep(.6, 2.4, cameraPosition.z - vP.z));                                                       // 映着天光的浅色水纹
        vec3 white = mix(mix(wbShade * 1.7, wbSkyLow * .62, .5), wbLight * vec3(.86, .92, .92), vis);
        c = mix(c, white, wbCut2(t2, .90) * smoothstep(.42, .60, patchy) * (1.0 - farK) * .62 * calm);                           // 少量白色细笔
        // 急流：顺流拉长的白水和一道道横着的浪头
        float run = texture2D(wbDab, vec2((m.y - t * 3.2) / 5.6, m.x / 2.9)).r, ledge = texture2D(wbDab, vec2(m.x / 4.1 + .1, (m.y - t * .7) / 7.0 + .6)).r, fast = smoothstep(.07, .24, steep);
        c = mix(c, c * vec3(.70, .84, .92), (1.0 - wbCut2(run, .36)) * fast * .6); c = mix(c, white, max(wbCut2(run, .84 - .12 * fast) * smoothstep(.10, .20, steep), wbCut2(ledge, .82) * (1.0 - fast) * smoothstep(.05, .10, steep)) * (.45 + .55 * smoothstep(4.0, 14.0, d)) * .92);
        float shore = 1.0 - smoothstep(.02, .15, depth + (b - .5) * .16 + sin(t * .9 + m.y * .3) * .025); c = mix(c, white, shore * wbCut2(b + sin(t * .7 + m.y * .4) * .06, .47) * .72);
        c = mix(c, white, max(wbRingLines(p), wbBathe(p)) * .85);
        vec3 N = normalize(vec3((texture2D(wbBrush, p * .55 + t * .03).r - .5) * .6, (texture2D(wbBrush, p.yx * .55 - t * .035).r - .5) * .6, 1.0));
        c += wbSunCol * smoothstep(.55, .75, pow(max(dot(reflect(-V, N), wbSunDir), 0.0), 160.0)) * vis * (1.0 - smoothstep(70.0, 260.0, d)) * .9;   // 迎着太阳的碎光
        c = mix(c, vec3(.085, .42, .44) * wbMoodMul(vis), vF.z * .8);
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), mix(wbCut2(depth + (b - .5) * .10 * nearK, .035), 1.0, smoothstep(40.0, 120.0, d)));
        #include <colorspace_fragment>
      }` });
  // surf：海滩外的浪区。同一份海色，网格被浪抬起来，再加上浪面、浪唇和白水
  const seaOf = surf => new THREE.ShaderMaterial({
    name: surf ? '浪' : '海', side: surf ? THREE.DoubleSide : THREE.FrontSide, uniforms: bindLight({ ...shared, wbDepthCore: { value: T.TEX_SeaDepth_Core }, wbDepthOuter: { value: T.TEX_SeaDepth_Outer }, ...(coast ? coast.uniforms : {}), ...(surf ? surfUniforms : {}) }),
    vertexShader: surf ? lightGLSL + surfVertex : `varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      ${lightGLSL}${siteGLSL}${coast ? coast.glsl : ''}
      uniform sampler2D wbBrush, wbDab, wbDepthCore, wbDepthOuter; ${bathGLSL} varying vec3 vP; ${surf ? 'varying vec4 vW, vK; varying vec3 vSN; varying vec2 vUV;' : ''}
      float wbCut2(float v, float e) { float w = max(fwidth(v) * .8, .004); return smoothstep(e - w, e + w, v); }
      void main() {
        
        vec2 p = vP.xy; vec3 V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime, ext = max(abs(p.x), abs(p.y));
        float depth = ext < 1396.0 ? texture2D(wbDepthCore, p / 2800.0 + .5).r : (ext < 5190.0 ? texture2D(wbDepthOuter, p / 10400.0 + .5).r : 1.0); ${coast ? 'if (fjInside(p)) depth = clamp(-fjHeight(p) / 38.0, 0.0, 1.0);' : ''} float far = clamp((d - 1400.0) / 6600.0, 0.0, 1.0);
        vec2 q = mat2(.94, .34, -.34, .94) * p;
        // 浪纹和河里一样用叶形笔触，长宽相近，从哪个方向贴着飞都是一片片横的浪，不会拉成放射的刮痕；大、中、小三层各管一段距离
        float a = texture2D(wbDab, vec2(q.x / 150.0 + t * .0022, q.y / 520.0 + t * .0030)).r, b = texture2D(wbDab, vec2(q.x / 38.0 - t * .006, q.y / 128.0 + t * .009)).r, s = texture2D(wbDab, vec2(q.x / 9.4 + t * .012, q.y / 31.0 - t * .020)).r, n = texture2D(wbBrush, p / 41.0 + t * .004).r, nearK = 1.0 - smoothstep(60.0, 240.0, d);
        vec3 c = mix(vec3(.17, .52, .46), vec3(.045, .36, .37), clamp(depth / .22, 0.0, 1.0)); c = mix(c, vec3(.016, .205, .305), clamp((depth - .2) / .7, 0.0, 1.0)); c = mix(c, vec3(.014, .165, .27), far * .7);
        c = mix(c, c * vec3(.66, .78, .85), (1.0 - wbCut2(a, .36)) * .75); float foot = smoothstep(5.0, 34.0, d); /* 镜头贴着水面时，几十米一笔的大浪纹收淡，换成巴掌大的小波纹，免得脚边一整块一整块的 */ c = mix(c, c * vec3(.74, .84, .90), (1.0 - wbCut2(b, .34)) * .7 * (1.0 - far) * mix(.45, 1.0, foot)); c = mix(c, c * 1.28 + vec3(.0, .03, .04), wbCut2(b, .73) * .55 * (1.0 - far) * mix(.35, 1.0, foot)); c = mix(c, c * 1.18 + vec3(.0, .02, .03), wbCut2(s, .72) * .5 * nearK);
        if (d < 46.0) { float tiny = texture2D(wbDab, vec2(q.x / 2.1 - t * .030, q.y / 6.2 + t * .045)).r, mid = texture2D(wbDab, vec2(q.x / 4.7 + t * .021, q.y / 14.0 - t * .031) + .37).r, k1 = 1.0 - smoothstep(16.0, 46.0, d); c = mix(c, c * vec3(.80, .88, .92), (1.0 - wbCut2(mid, .36)) * .62 * k1); c = mix(c, c * 1.20 + vec3(.0, .025, .03), wbCut2(tiny, .70) * .55 * k1); }
        float vis = wbCloudShade(p), graze = pow(1.0 - max(V.z, 0.0), 4.0); vec3 mul = wbMoodMul(vis); c = mix(c * vec3(.50, .60, .74), c, vis) * mix(vec3(dot(mul, vec3(.333))), mul, .45); // 水留住自己的青蓝，黄昏的金交给天光倒影，两边才对得起来
        c = mix(c, mix(wbSkyLow, wbSkyMid, .35), graze * .66);
        vec3 white = wbLight * vec3(.84, .92, .90);
        ${surf ? surfFragment : ''}
        float cap = wbCut2(s, .88 - .13 * clamp(wbWindPower - 1.0, 0.0, 1.4)) * smoothstep(.50 - .10 * clamp(wbWindPower - 1.0, 0.0, 1.4), .66, b * .5 + a * .5) * (1.0 - smoothstep(120.0, 420.0, d)) * smoothstep(22.0, 75.0, d); ${surf ? 'cap *= 1.0 - smoothstep(.15, .7, vW.x);' : ''} c = mix(c, white, cap * .75);
        // 岸边的白沫：近看只在不到一米深的地方，一道道往岸上推；远看放宽，海岸线才看得出来（depth 1 = 38 米）
        float wide = smoothstep(90.0, 700.0, d), swash = depth * 38.0 + sin(t * .5 + p.x * .02 + p.y * .03) * mix(.22, .75, wide) + (n - .5) * .5, surf = (1.0 - smoothstep(mix(.10, 1.1, wide), mix(.85, 5.7, wide), swash)) * wbCut2(mix(texture2D(wbBrush, p / 6.5 + t * .010).r, n, wide), .49); c = mix(c, white, surf * .85);
        c = mix(c, white, max(wbRingLines(p) * .62, wbBathe(p)) * .85);
        vec2 nb = vec2(texture2D(wbBrush, p * .05 + t * .012).r, texture2D(wbBrush, p.yx * .05 - t * .014).r) - .5; if (foot < 1.0) nb = mix((vec2(texture2D(wbBrush, p * .62 + t * .030).r, texture2D(wbBrush, p.yx * .62 - t * .034).r) - .5) * 1.25, nb, foot); { float wideK = smoothstep(180.0, 800.0, d); if (wideK > .0) { vec2 r1 = mat2(.80, .60, -.60, .80) * p; nb = mix(nb, (vec2(texture2D(wbBrush, r1 / 173.0 + t * .003).r + texture2D(wbBrush, r1.yx / 61.0 - t * .006).r, texture2D(wbBrush, q / 211.0 - t * .003).r + texture2D(wbBrush, q.yx / 47.0 + t * .006).r) - 1.0) * .62, wideK); } } /* 远处换成转了角度的大波纹：二十米一格的小波纹铺到海平线会排成一条条线 */ vec3 N = normalize(vec3(nb * .7, 1.0)); // 近处的反光碎成小片，不是一整块白
        c += wbSunCol * smoothstep(.35, .7, pow(max(dot(reflect(-V, N), wbSunDir), 0.0), 60.0)) * vis * (1.0 - smoothstep(2500.0, 9000.0, d)) * .8;
        c += wbFireGlint(vP, V, normalize(vec3(nb * vec2(.34, .34), 1.0)), 22.0) * (.30 + 1.5 * smoothstep(.50, .72, s * .6 + b * .4)) * .55; // 花火在海面上碎成一条光路
        gl_FragColor = vec4(wbHaze(c, vP, cameraPosition), 1.0);
        #include <colorspace_fragment>
      }` });
  soundings(terrain); const sea = seaOf(false), breakers = new THREE.Mesh(surfGrid(), seaOf(true)); breakers.name = '浪区'; breakers.layers.set(NO_MIRROR); breakers.renderOrder = 2; scene.add(breakers);
  const surfaces = [];
  for (const m of world.children) { const k = land.kinds[m.name]; if (k === 'river' || k === 'sea') { m.material = k === 'river' ? river : sea; m.receiveShadow = m.castShadow = false; m.layers.set(NO_MIRROR); surfaces.push(m); if (k === 'river') m.renderOrder = 1; } }

  const flat = new THREE.Vector3(), probe = [0, 4, 9, 16, 26, 40, 60, 90]; let z = 0, has = false, street = false, beat = 0; const pave = { n: new THREE.Vector3(0, 0, 1), d: 0 }; const last = new THREE.Vector3(1e9, 0, 0);
  // 倒影的水面高度：视线前方、左右各找最近的一处河面
  const findWater = () => {
    camera.getWorldDirection(flat).setZ(0); if (flat.lengthSq() < 1e-6) return; flat.normalize(); const had = has; has = false;
    // 汤池离得近时先照顾它（各池高低不同，一次只能映一个平面）
    let tub = null; for (const q of api.pools) { const dx = q.x - camera.position.x, dy = q.y - camera.position.y, d = Math.hypot(dx, dy) - q.r; if (d > 4.5 || q.z > camera.position.z - .05 || d > 1 && dx * flat.x + dy * flat.y < 0) continue; if (!tub || d < tub[0]) tub = [d, q.z]; } if (tub) { z = tub[1]; last.copy(camera.position); has = true; return; }
    for (const r of probe) for (const s of [0, .55, -.55, 1.2, -1.2]) {
      const c = Math.cos(s), n = Math.sin(s), w = terrain.water(camera.position.x + (flat.x * c - flat.y * n) * r, camera.position.y + (flat.x * n + flat.y * c) * r);
      if (w > terrain.NONE + 1 && w < camera.position.z) { z = !had || Math.abs(w - z) > 3 || last.distanceTo(camera.position) > 5 ? w : z + (w - z) * .3; last.copy(camera.position); has = true; return; }
    }
  };
  // 把镜像相机的近裁剪面斜过来贴住水面，水下的东西由显卡裁掉。
  // 不在着色器里写 discard：苹果显卡上只要有 discard，遮挡剔除就失效，整个画面都会变慢。
  const plane = new THREE.Vector4(), far4 = new THREE.Vector4();
  const tilt = (n, d) => { // 平面 n·p = d 变到相机空间
    const e = eye.projectionMatrix.elements, rev = eye.reversedDepth, v = eye.matrixWorldInverse.elements;
    plane.set(v[0] * n.x + v[4] * n.y + v[8] * n.z, v[1] * n.x + v[5] * n.y + v[9] * n.z, v[2] * n.x + v[6] * n.y + v[10] * n.z, 0); plane.w = -d - (plane.x * v[12] + plane.y * v[13] + plane.z * v[14]);
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert(); far4.set(Math.sign(plane.x), Math.sign(plane.y), rev ? 0 : 1, 1).applyMatrix4(eye.projectionMatrixInverse);
    const w = -far4.z, k = (rev ? w : 2 * w) / plane.dot(far4); // 让远处那个角仍落在远裁剪面上
    if (rev) { e[2] = -plane.x * k; e[6] = -plane.y * k; e[10] = -1 - plane.z * k; e[14] = -plane.w * k; } else { e[2] = plane.x * k; e[6] = plane.y * k; e[10] = plane.z * k + 1; e[14] = plane.w * k; }
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();
  };
  const P = new THREE.Vector3(), L = new THREE.Vector3(), up = new THREE.Vector3(), size = new THREE.Vector2(), wet = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType, samples: 0 }); wet.texture.name = '积水的倒影'; let quality = .5;
  const UP = new THREE.Vector3(0, 0, 1), flip = v => v.addScaledVector(face, -2 * face.dot(v)), face = new THREE.Vector3(), tone = new THREE.Color();
  const shoot = (n, d, to, mat, fine, far) => { // 以平面 n·p = d 为镜面
    gl.getDrawingBufferSize(size); const w = Math.max(8, Math.round(size.x * fine)), h = Math.max(8, Math.round(size.y * fine)); if (to.width !== w || to.height !== h) to.setSize(w, h);
    camera.updateMatrixWorld(); P.setFromMatrixPosition(camera.matrixWorld); camera.getWorldDirection(L); up.set(0, 1, 0).transformDirection(camera.matrixWorld);
    face.copy(n); eye.position.copy(P).addScaledVector(n, 2 * (d - n.dot(P))); flip(L); flip(up); eye.up.copy(up); eye.updateMatrix(); /* lookAt 按矩阵里的位置算朝向，这台相机不自动更新，不先算就用成上一张的位置 */ eye.lookAt(L.add(eye.position)); eye.updateMatrix(); eye.updateMatrixWorld(true); eye.matrixWorldInverse.copy(eye.matrixWorld).invert();
    Object.assign(eye, { fov: camera.fov, aspect: camera.aspect, near: camera.near, far }); if (to === wet) eye.layers.enable(POOL_MIRROR); else eye.layers.disable(POOL_MIRROR); eye._reversedDepth = gl.capabilities.reversedDepthBuffer; eye.updateProjectionMatrix(); tilt(n, to === wet ? d + .07 : d - .04); mat.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
    const prev = gl.getRenderTarget(), auto = gl.shadowMap.autoUpdate, held = light.wbPoolMap.value; gl.shadowMap.autoUpdate = false; if (to === wet) light.wbPoolMap.value = null; // 地面材质也读这张图，正在往里画的时候要先摘下来
    const alpha = gl.getClearAlpha(); gl.getClearColor(tone); if (to === wet) gl.setClearColor(light.wbHazeCol.value, 1); /* 天边以下没有东西的地方是雾色，不是黑的 */ gl.setRenderTarget(to); gl.clear(); gl.setClearColor(tone, alpha); gl.render(scene, eye); gl.setRenderTarget(prev); gl.shadowMap.autoUpdate = auto; light.wbPoolMap.value = held;
  };
  const api = {
    pools: [], setQuality(q) { quality = q; },
    // 在主画面之前调用：把相机沿水面翻到水下再拍一张（shoot）
    // 每两帧拍一次：水面取倒影时用的是拍摄那一刻的相机矩阵，隔一帧看不出来
    // 雨天路上积了水，另拍一张以路面为镜面的（wet），给 light.js 的水洼用。河湖就在旁边时两张轮流拍，加起来不比平时多画
    idle: false, // 镜头附近没有东西用得上倒影时由外面置真（kamakura.js）
    renderMirror(now = true) {
      if (api.idle) { has = street = false; shared.wbMirrorOn.value = 0; light.wbPoolAt.value.set(0, 0, 0, 0); return; }
      if (!now && (has || street)) return; findWater(); shared.wbMirrorOn.value = has && quality > 0 ? 1 : 0; street = quality > 0 && api.onStreet(); if (!street) light.wbPoolAt.value.set(0, 0, 0, 0); if (!has && !street || quality <= 0) return;
      beat = (beat + 1) % 2; if (street && beat) { shoot(pave.n, pave.d, wet, light.wbPoolMat.value, quality * .7, 260); /* 街面高低差几厘米，贴着镜面那一层切掉，不然从底下看满眼是石板的底 */ light.wbPoolAt.value.set(pave.n.x, pave.n.y, pave.n.z, pave.d); light.wbPoolMap.value = wet.texture; } else if (has) { shoot(UP, z, target, shared.wbMirrorMat.value, quality, coast ? 16000 : 6000); shared.wbMirrorZ.value = z; }
    },
    floorAt: null, // (x, y, z) → 脚下能站的面有多高，入口页给；石板街、栈桥比地形高
    // 镜头前十来米的路面，连坡度一起：离得不太高、地上湿了才拍
    onStreet() {
      if (light.wbRain.value.x < .12) return false; camera.getWorldDirection(flat).setZ(0); if (flat.lengthSq() < 1e-6) return false; flat.normalize(); const c = camera.position, at = r => { const x = c.x + flat.x * r, y = c.y + flat.y * r, g = api.floorAt?.(x, y, c.z) ?? terrain.height(x, y); return terrain.water(x, y) > g ? null : g; };
      const a = at(3.5), b = at(11), g = a ?? b; if (g === null || c.z - g > 26 || c.z < g + .1) return false; let s = a !== null && b !== null ? (b - a) / 7.5 : 0; if (Math.abs(s) > .2) s = 0; up.set(-flat.x * s, -flat.y * s, 1).normalize(); const r = a !== null ? 3.5 : 11, off = P.set(c.x + flat.x * r, c.y + flat.y * r, g).dot(pave.n) - pave.d;
      if (!street || Math.abs(off) > 1.2) pave.n.copy(up); else pave.n.lerp(up, .2).normalize(); const d = P.dot(pave.n); pave.d = !street || Math.abs(off) > 1.2 ? d : d - off * .75; return true;
    },
    update(dt) { for (const r of rings.value) if (r.z < 9) r.z += dt; },
    get level() { return has ? z : null; }, target, glsl: waterGLSL, shared,
  };
  return api;
}
