import * as THREE from 'three';
import { tile } from './paint.js';

// 地面贴图：草、泥、柏油、碎石、水泥、沙、林下落叶、岩面八张手绘图（下面 GLSL 里的层号 0–7 按这个顺序）叠成一个贴图数组，只占一个贴图位（地表着色器的贴图位快用满了）。
// 图由 scripts/m17_ground.py 一笔一笔画出来，三个通道是数据不是颜色：r 明暗、g 冷暖（石子、草屑、裂缝）、b 高低（交界处谁压住谁）。
// 颜色仍由各处自己定，所以四季、昼夜、雨雪都照旧变色。
const FILES = ['TEX_M17_Grass.jpg', 'TEX_M17_Dirt.jpg', 'TEX_M17_Asphalt.jpg', 'TEX_M17_Gravel.jpg', 'TEX_M17_Concrete.jpg', 'TEX_M17_Sand.jpg', 'TEX_M17_Litter.jpg', 'TEX_M17_Rock.jpg'], SIZE = 1024;
const pack = (data, size) => { const t = new THREE.DataArrayTexture(data, size, size, FILES.length); t.name = '地面贴图'; t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = size > 1; t.anisotropy = 8; t.needsUpdate = true; return t; };
export const ground = { value: pack(new Uint8Array(FILES.length * 4).fill(128), 1) }; // 图没到齐之前是一片中灰，等于没有纹理
let job = null;
export const loadGround = () => job ||= Promise.all(FILES.map(f => tile(f, false).userData.ready)).then(images => {
  const cv = document.createElement('canvas'); cv.width = cv.height = SIZE; const cx = cv.getContext('2d', { willReadFrequently: true }), data = new Uint8Array(SIZE * SIZE * 4 * FILES.length);
  images.forEach((im, i) => { cx.drawImage(im, 0, 0, SIZE, SIZE); data.set(cx.getImageData(0, 0, SIZE, SIZE).data, SIZE * SIZE * 4 * i); });
  ground.value.dispose(); ground.value = pack(data, SIZE); ground.value.onUpdate = () => { ground.value.image.data = null; };
});

// 要放在 siteGLSL 后面（用到那里的 wbN2），着色器的 uniforms 里带上 wbGround: ground
export const groundGLSL = `
  uniform highp sampler2DArray wbGround;
  const mat2 wbGA = mat2(.78, .62, -.62, .78), wbGB = mat2(-.36, .93, -.93, -.36);
  vec3 wbG(float layer, vec2 uv) { return texture(wbGround, vec3(uv, layer)).rgb; }
  // 同一张图转个方向、换个大小再铺一层，按大块噪声轮流露面，高的压住低的：看不出一格格的重复
  vec3 wbG2(float layer, vec2 p, float s) { vec3 a = wbG(layer, p / s), b = wbG(layer, wbGA * p / (s * 1.31) + .37); return mix(a, b, smoothstep(.40, .60, wbN2(p / (s * .83)) + (b.z - a.z) * .22)); }
  vec3 wbGRamp(float v, vec3 dark, vec3 lit, vec3 tip) { return v < .5 ? mix(dark, vec3(1.0), v * 2.0) : mix(mix(vec3(1.0), lit, clamp((v - .5) / .28, 0.0, 1.0)), tip, clamp((v - .78) / .20, 0.0, 1.0)); }
  // 草地：四个尺度各管一段距离。返回 明暗、冷暖、草尖高低、大块明暗（1 受光 0 背光，边界由草尖咬出来）
  vec4 wbTurf(vec2 p, float d) {
    vec4 k = vec4(1.0 - smoothstep(26.0, 75.0, d), smoothstep(14.0, 60.0, d) * (1.0 - smoothstep(110.0, 260.0, d)) * .8, smoothstep(90.0, 240.0, d) * (1.0 - smoothstep(520.0, 1300.0, d)) * .8, smoothstep(420.0, 1200.0, d) * .7); vec3 t = vec3(0.0);
    if (k.x > 0.0) t += wbG2(0.0, p, 2.5) * k.x; if (k.y > 0.0) t += wbG(0.0, wbGB * p / 11.0 + .21) * k.y; if (k.z > 0.0) t += wbG(0.0, wbGA * p / 37.0 + .53) * k.z; if (k.w > 0.0) t += wbG(0.0, wbGB * p / 118.0 + .77) * k.w;
    t /= k.x + k.y + k.z + k.w; float big = wbN2(p / 23.0 + 5.0) * .50 + wbN2(p / 7.7 + 2.0) * .32 + wbN2(p / 71.0) * .18; return vec4(t, smoothstep(.455, .545, big + (t.z - .54) * .34));
  }
  // 把草地贴图乘到草色上：绿草暗处偏青、亮处偏黄；枯草只分深浅
  vec3 wbTurfOn(vec3 g, vec4 t, float d) {
    float green = smoothstep(.0, .12, g.g - max(g.r, g.b)), far = smoothstep(20.0, 120.0, d);
    float yel = clamp(g.r / max(g.g, .001) * 1.7, 0.0, 1.0); /* 本来就偏黄的草，亮处不再往黄里推，免得发荧光 */ vec3 a = wbGRamp(t.x, vec3(.40, .46, 1.05), vec3(mix(2.10, 1.52, yel), 1.48, 1.35), vec3(mix(2.90, 1.90, yel), 1.88, 2.10)) * (1.0 + (t.y - .5) * vec3(.26, .05, -.30)) / mix(vec3(mix(1.29, 1.10, yel), 1.08, 1.12), vec3(mix(1.20, 1.06, yel), 1.06, 1.08), far);
    vec3 b = wbGRamp(t.x, vec3(.42, .44, .52), vec3(1.75, 1.65, 1.45), vec3(2.30, 2.20, 1.90)) / mix(vec3(1.18, 1.14, 1.07), vec3(1.12, 1.09, 1.05), far);
    vec3 c = mix(vec3(1.0), mix(b, a, green), 1.0 - .35 * smoothstep(900.0, 3000.0, d)); return g * c * mix(mix(vec3(.80, .84, .92), vec3(.62, .77, 1.12), green), mix(vec3(1.10, 1.08, 1.04), vec3(mix(1.18, 1.05, yel), 1.06, .92), green), t.w);
  }
  // 泥地：石子偏灰，草屑发黄，裂缝和坑洼压暗
  vec3 wbSoilOn(vec3 c, vec3 t) { vec3 o = c * wbGRamp(t.x, vec3(.36, .38, .44), vec3(1.52, 1.50, 1.46), vec3(2.0, 2.0, 1.9)) / 1.05; o = mix(o, vec3(dot(o, vec3(.2126, .7152, .0722))) * vec3(1.10, 1.0, .88), clamp((.40 - t.y) * 3.4, 0.0, .8)); return mix(o, o * vec3(1.25, 1.12, .62), clamp((t.y - .72) * 4.0, 0.0, 1.0)); }
  // 碎石：每颗石头冷暖不同，缝里是黑的
  vec3 wbStoneOn(vec3 c, vec3 t) { return c * wbGRamp(t.x, vec3(.16, .16, .17), vec3(1.62, 1.60, 1.56), vec3(2.1, 2.1, 2.05)) * mix(vec3(.88, .97, 1.10), vec3(1.14, 1.0, .82), t.y) / .93; }
  // 沙：浪纹一明一暗；深色的是海草屑
  vec3 wbSandOn(vec3 c, vec3 t) { return mix(c * wbGRamp(t.x, vec3(.58, .56, .58), vec3(1.30, 1.28, 1.22), vec3(1.55, 1.55, 1.55)) / 1.02, vec3(.150, .115, .070), clamp((t.y - .76) * 5.0, 0.0, .8)); }
  // 林下：g 低的是青苔（颜色跟着草走），其余是落叶，越黄的越新；秋天红些，冬天灰些
  vec3 wbLitterOn(vec3 green, vec3 t) { vec3 l = mix(vec3(.026, .020, .013), mix(vec3(.170, .112, .058), vec3(.400, .270, .130), smoothstep(.42, .80, t.x)), smoothstep(.08, .46, t.x)) * mix(vec3(.80, .92, 1.05), vec3(1.28, 1.02, .72), smoothstep(.45, .90, t.y)); l = mix(l, l * vec3(1.35, .92, .70), wbYear.z); l = mix(l, vec3(dot(l, vec3(.33))) * vec3(1.05, .98, .92), wbYear.w * .6); return mix(l, green * mix(.35, 1.75, smoothstep(.12, .80, t.x)), smoothstep(.34, .22, t.y)); }
  // 岩面：斑驳压暗、提亮，g 高的是地衣
  vec3 wbRockOn(vec3 c, vec3 t) { return mix(c * wbGRamp(t.x, vec3(.24, .27, .34), vec3(1.42, 1.38, 1.30), vec3(1.80, 1.76, 1.66)) * (1.0 + (t.y - .5) * vec3(.24, 0.0, -.24)) / 1.03, vec3(.42, .41, .24), clamp((t.y - .76) * 5.0, 0.0, .7)); }
  vec3 wbG3(float layer, vec3 p, vec3 w, float s) { return wbG(layer, p.yz / s) * w.x + wbG(layer, p.xz / s) * w.y + wbG(layer, p.xy / s) * w.z; }
  // 水泥、石板面：水渍、磨痕、细裂；g 高的是地衣
  vec3 wbStoneFace(vec3 c, vec3 t) { return mix(c * wbGRamp(t.x, vec3(.26, .27, .30), vec3(1.50, 1.49, 1.46), vec3(1.8)) / 1.04, vec3(.44, .42, .26), clamp((t.y - .74) * 5.0, 0.0, .8)); }
`;
