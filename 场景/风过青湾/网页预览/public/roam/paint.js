import * as THREE from 'three';
import { bindLight, lightGLSL } from './light.js';
import { get } from '../bin.js';

// 通用手绘材质：贴图 × 顶点色，过三档明暗和空气透视。支持实例、蒙皮、随风摆动、夜里发光。
// 网格属性（资产包里自带）：aCol 顶点色倍率（开方编码，0–4）、aAux = (occ 遮蔽, wear 磨损, sway 摆动量, 备用)。
// 拍宣传片用的画质：地址加 ?hq=1，近景精细模型摆得更多更远，草更密，影子更细。平时玩不开
export const HQ = new URLSearchParams(globalThis.location?.search || '').get('hq') === '1';
const texURL = new URL('../assets/m4/tex/', import.meta.url), cache = new Map();
const flat = (r, g, b) => { const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1); t.needsUpdate = true; return t; };
export const WHITE = flat(255, 255, 255), GREY = flat(128, 128, 128);
// 立即返回贴图，图片随后填进来（userData.ready 等它）。用 ImageBitmap：解码在别的线程做，传给显卡时主线程不停顿；传完就把内存里那份放掉
export function tile(file, srgb) {
  const key = file + srgb; if (cache.has(key)) return cache.get(key);
  const t = new THREE.Texture(); t.name = file; t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = HQ ? 16 : 8; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.onUpdate = () => { t.userData.sent = true; t.image?.close?.(); };
  t.userData.ready = get(file, texURL).then(r => r.blob()).then(b => createImageBitmap(b, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))
    .catch(e => { console.warn(`贴图 ${file} 没有载入，先用${srgb ? '白' : '灰'}色顶替：`, e); const v = srgb ? 255 : 128; return createImageBitmap(new ImageData(new Uint8ClampedArray([v, v, v, 255]), 1, 1)); }).then(im => { t.image = im; t.needsUpdate = true; return im; });
  cache.set(key, t); return t;
}
// 等已经要过的贴图全部到齐（没载入成功的会用顶替色，不会卡住）
export const tilesReady = () => Promise.all([...cache.values()].map(t => t.userData.ready));
// 趁还没开场把贴图都传给显卡（连同逐级缩小的那几层），免得走到哪、传到哪、卡到哪
export const sendTiles = gl => { for (const t of cache.values()) if (t.image && !t.userData.sent) gl.initTexture(t); };
// 载入收尾时调用：合批以后再没有材质用到的贴图，图片直接放掉
export function trimTiles() { for (const [k, t] of cache) if (!t.userData.sent) { t.image?.close?.(); cache.delete(k); } }

// 原地溶解：k 还剩几成。配合 alphaToCoverage，按像素里的采样点一点点变稀，不缩小、不下沉。k 是 1 时一定全不透明，是 0 时一定全没了
export const DISSOLVE = 'float wbDissolve(float k) { return clamp(k * 1.3 + (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - 1.0) * .30, 0.0, 1.0); }';
// 透明塑料伞面：正看几乎没有，斜看泛天光；下雨时挂着水珠，一道道往下淌
export const VINYL = `vec4 wbVinyl(vec3 p, vec3 N, vec2 uv) { vec3 V = normalize(cameraPosition - p); float f = pow(1.0 - abs(dot(N, V)), 2.0), bead = smoothstep(.76, .84, wbSnN(uv * 120.0)) * wbRain.y, run = smoothstep(.72, .82, wbSnN(vec2(uv.x * 70.0, uv.y * 9.0 + wbTime * .5))) * wbRain.y; vec3 c = mix(mix(wbSkyLow, wbLight, .42) * 1.05, wbLight * 1.12, bead * .6); float lamp; c = wbLampLit(c, p, lamp); return vec4(c, clamp(.10 + f * .42 + bead * .22 + run * .08, 0.0, .75)); }`;
const swayGLSL = `
  // 布、叶这类会动的件：sway 是每个顶点的摆动量（米）
  vec3 wbSwayAt(vec3 w, float k) { vec2 s = wbSway(w.xy, .3); float f = sin(wbTime * 5.3 + w.x * 2.1 + w.z * 3.7) * .25; return vec3(s * k + vec2(-wbWindDir.y, wbWindDir.x) * f * k * wbWindPower, -length(s) * k * .22); }
`;
// opts：tex 贴图名（取 <tex>_col.jpg / <tex>_brk.jpg）、map/brk 直接给贴图、span 一格多少米、box 按物体坐标投影、
//       flat 纯色（十六进制）、glow 夜里自发光强度、glowColor、side、alphaTest、alphaMap 在 map 的 a 通道、
//       layers 贴图数组（merge.js 合批用：rgb 颜色、a 破边，层号在 aLayer，发光标记在 aAux.w）、
//       helpers 着色片段要用的函数；body 上光前改固有色的 GLSL（可用 base, brk, occ, wear, P 世界坐标, N 法线, uv, d 离镜头距离）、tail 上光后改颜色的 GLSL（变量 c）、uniforms、vert 改 transformed 的 GLSL
export function paintMaterial(opts = {}) {
  const { name = '手绘', tex, span = 1, box = false, glow = 0, glowColor = '#FFC46B', side = 'front', alphaTest = 0, body = '', helpers = '', tail = '', vert = '', uniforms = {}, sway = true, layers = null, cap = 1, leaf = -1, fade = 0 } = opts; /* fade：离镜头这么远就没有了，最后两成路程里原地溶解淡出，大小位置都不变 */ // cap：雪天能盖多少雪（人物只落薄薄一点，家具不落）；leaf：≥0 是植物，跟着季节变色，1 是常青树
  const map = opts.map || (tex ? tile(tex + '_col.jpg', true) : WHITE), brk = opts.brk || (tex ? tile(tex + '_brk.jpg', false) : GREY);
  const mat = new THREE.MeshLambertMaterial({ name, side: side === 'double' ? THREE.DoubleSide : side === 'back' ? THREE.BackSide : THREE.FrontSide, fog: false });
  if (opts.flat) mat.color.set(opts.flat);
  if (alphaTest) { mat.alphaTest = alphaTest; mat.alphaToCoverage = true; } if (fade) mat.alphaToCoverage = true;
  const sp = Array.isArray(span) ? span : [span, span];
  const own = bindLight({ wbMap: { value: map }, wbBrk: { value: brk }, wbSpan: { value: new THREE.Vector2(1 / sp[0], 1 / sp[1]) }, wbFar: { value: fade }, wbGlow: { value: glow }, wbGlowCol: { value: new THREE.Color(glowColor) }, ...(layers ? { wbLayers: { value: layers } } : {}), ...uniforms });
  mat.userData.uniforms = own; mat.userData.paint = opts;
  const key = ['wb-paint', box, glow > 0, alphaTest > 0, helpers, body, tail, vert, side, sway, !!layers, cap, leaf, !!fade].join('|'); mat.customProgramCacheKey = () => key;
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, own);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      ${lightGLSL} ${swayGLSL}
      ${layers ? 'attribute vec4 aLayer; varying float wbLay;' : ''}
      ${fade ? 'uniform float wbFar; varying float wbGone;' : ''} attribute vec4 aCol, aAux; varying vec3 wbP, wbTint, wbO, wbON; varying vec4 wbAux; varying vec2 wbUV;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        ${vert}
        wbO = position; wbON = normal; wbTint = aCol.rgb * aCol.rgb * 4.0; wbAux = aAux;
        wbUV = uv; ${layers ? 'wbLay = aLayer.x;' : ''}`)
      .replace('#include <project_vertex>', `
        mat4 wbM = modelMatrix;
        #ifdef USE_INSTANCING
          wbM = modelMatrix * instanceMatrix;
        #endif
        ${fade ? 'wbGone = smoothstep(wbFar * .80, wbFar * .97, distance(cameraPosition, wbM[3].xyz));' : ''}
        ${sway ? 'if (aAux.z > .002) { vec3 w0 = (wbM * vec4(transformed, 1.0)).xyz; transformed += transpose(mat3(wbM)) * wbSwayAt(w0, aAux.z) / max(dot(wbM[0].xyz, wbM[0].xyz), 1e-6); }' : ''}
        wbP = (wbM * vec4(transformed, 1.0)).xyz;
        #include <project_vertex>`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      #define WB_CAP ${cap.toFixed(2)}
      ${lightGLSL}
      ${fade ? 'varying float wbGone;' : ''} ${DISSOLVE}
      uniform sampler2D wbMap, wbBrk; uniform vec2 wbSpan; uniform float wbGlow; uniform vec3 wbGlowCol;
      ${layers ? 'uniform highp sampler2DArray wbLayers; varying float wbLay;' : ''}
      ${Object.entries(uniforms).map(([k, u]) => decl(k, u.value)).join('\n')}
      varying vec3 wbP, wbTint, wbO, wbON; varying vec4 wbAux; varying vec2 wbUV; ${helpers}`)
      .replace('#include <clipping_planes_fragment>', `
        #include <clipping_planes_fragment>`);
    const a = s.fragmentShader.indexOf('#include <lights_lambert_fragment>'), b = s.fragmentShader.indexOf('#include <opaque_fragment>', a);
    if (a < 0 || b < 0) throw new Error('three.js 的 Lambert 着色器结构变了，手绘材质套不上');
    s.fragmentShader = s.fragmentShader.slice(0, a) + `
      vec3 N = normalize(transformNormalByInverseViewMatrix(normal, viewMatrix)), P = wbP; float d = distance(cameraPosition, P);
      vec2 uv = ${box ? '(abs(wbON.x) > abs(wbON.y) && abs(wbON.x) > abs(wbON.z) ? wbO.yz : (abs(wbON.y) > abs(wbON.z) ? wbO.xz : wbO.xy))' : 'wbUV'} * wbSpan;
      ${layers ? 'vec4 tx = texture(wbLayers, vec3(uv, floor(wbLay + .5))); float brk = tx.a; tx.a = 1.0;' : 'vec4 tx = texture2D(wbMap, uv); float brk = texture2D(wbBrk, uv).r;'} float occ = wbAux.x, wear = wbAux.y;
      ${alphaTest ? 'diffuseColor.a = tx.a;' : ''}
      vec3 base = tx.rgb * wbTint * diffuseColor.rgb;
      ${leaf >= 0 ? `base = wbLeafYear(base, fract(sin(dot(floor(P.xy / 2.7), vec2(12.9898, 78.233))) * 43758.5453), ${leaf.toFixed(2)});` : ''}
      ${body}
      vec3 c = wbPaint(base, N, wbVis(P, N), brk, occ, wear);
      ${glow > 0 ? 'c = mix(c, wbGlowCol * (tx.rgb * .5 + .6), clamp(wbGlow * wbNight, 0.0, 1.0));' : ''}
      ${layers ? 'c = mix(c, wbGlowCol * (tx.rgb * .5 + .6), clamp(wbAux.w * wbNight, 0.0, 1.0));' : ''}
      ${tail}
      ${fade ? 'diffuseColor.a = wbGone > .001 ? wbDissolve(1.0 - wbGone) : 1.0; if (diffuseColor.a < .02) discard;' : ''}
      vec3 outgoingLight = wbHaze(c, P, cameraPosition);
    ` + s.fragmentShader.slice(b);
  };
  return mat;
}
// 压在屋檐、石头、灯笼上的厚雪：各包里材质叫 MAT_M8_Snow 的都用它。雪越积越满，按笔触一块块长出来
let coat = null; export const snowCoat = () => coat ||= paintMaterial({ name: '厚雪', sway: false, cap: 0, vert: 'transformed.z -= .15 * (1.0 - smoothstep(.10, .85, wbSnow.x));', /* 从地面、屋面里慢慢长高 */ body: `float sn1 = wbSnN(P.xy * 1.3 + P.z * .9) * .6 + wbSnN(P.xy * 4.3 - P.z * 1.7) * .4; if (sn1 > wbSnow.x * 1.45 - .12) discard;
  wbWhite = 1.0; base = mix(vec3(.800, .860, .955), vec3(.965, .980, 1.0), smoothstep(.28, .62, sn1 + N.z * .16)); if (N.z > .75) { vec4 t = wbDent(P); N = normalize(N - vec3(t.xy * 1.9, 0.0)); base *= 1.0 - vec3(.36, .27, .13) * smoothstep(.04, .9, t.z) * (.80 + .45 * smoothstep(.62, .92, t.z)); } brk = .5 + (sn1 - .5) * .7; occ *= .55; wear = 0.0;` });
const decl = (k, v) => `uniform ${v && v.isTexture ? 'sampler2D' : v && v.isVector2 ? 'vec2' : v && (v.isVector3 || v.isColor) ? 'vec3' : v && v.isVector4 ? 'vec4' : v && v.isMatrix4 ? 'mat4' : 'float'} ${k};`;

// 外轮廓线：只给人物和动物用。把背面沿法线推出去一点，线宽按屏幕比例，深褐色。
export function outlineMaterial({ width = 1.4, color = '#3A2A24' } = {}) {
  const mat = new THREE.MeshBasicMaterial({ name: '轮廓线', side: THREE.BackSide, color, fog: false }), own = bindLight({ wbLine: { value: width } });
  mat.userData.uniforms = own; mat.customProgramCacheKey = () => 'wb-outline';
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, own);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float wbLine; varying vec3 wbP;')
      .replace('#include <project_vertex>', `
        vec3 on = normal;
        #ifdef USE_SKINNING
          mat4 bm = bindMatrixInverse * (skinWeight.x * getBoneMatrix(skinIndex.x) + skinWeight.y * getBoneMatrix(skinIndex.y) + skinWeight.z * getBoneMatrix(skinIndex.z) + skinWeight.w * getBoneMatrix(skinIndex.w)) * bindMatrix; on = mat3(bm) * on;
        #endif
        mat4 wbM = modelMatrix;
        #ifdef USE_INSTANCING
          wbM = modelMatrix * instanceMatrix;
        #endif
        float dist = distance(cameraPosition, (wbM * vec4(transformed, 1.0)).xyz);
        transformed += normalize(on) * clamp(dist * .00085, .0012, .03) * wbLine / max(length(wbM[0].xyz), 1e-5);
        wbP = (wbM * vec4(transformed, 1.0)).xyz;
        #include <project_vertex>`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${lightGLSL}\nvarying vec3 wbP;`)
      .replace('#include <opaque_fragment>', 'outgoingLight = wbHaze(diffuseColor.rgb * mix(1.0, .45, wbNight), wbP, cameraPosition);\n#include <opaque_fragment>');
  };
  return mat;
}
const lines = new Map();
export function addOutline(mesh, width = 1.4, color = '#3A2A24') {
  const key = width + color; if (!lines.has(key)) lines.set(key, outlineMaterial({ width, color }));
  let o;
  if (mesh.isSkinnedMesh) { o = new THREE.SkinnedMesh(mesh.geometry, lines.get(key)); o.bind(mesh.skeleton, mesh.bindMatrix); }
  else if (mesh.isInstancedMesh) { o = new THREE.InstancedMesh(mesh.geometry, lines.get(key), mesh.count); o.instanceMatrix = mesh.instanceMatrix; }
  else o = new THREE.Mesh(mesh.geometry, lines.get(key));
  o.name = mesh.name + '/轮廓'; o.frustumCulled = mesh.frustumCulled; o.castShadow = false; mesh.add(o);
  if (o !== mesh) { o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.set(1, 1, 1); }
  return o;
}
