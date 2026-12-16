import * as THREE from 'three';
import { wind, windGLSL, bindWind } from './wind.js';
import { groundGLSL } from './terrain.js';

// 全世界的植被：跟着镜头走的草圈和花、成片的树，随同一份风摆动。
// 草是一片片真实的叶片几何体，树冠是程序画的叶团，都用平涂色块加描线，放大也不糊。
const paintURL = new URL('./assets/paint/', import.meta.url);
const HAZE = new THREE.Color('#D3E2E8');
const hazeGLSL = `vec3(${HAZE.toArray().map(v => v.toFixed(6)).join(',')})`;
const lin = hex => `vec3(${new THREE.Color(hex).toArray().map(v => v.toFixed(6)).join(',')})`;

// 图卡以"预乘 alpha + 原始 sRGB 数值"载入，过滤时不串色；着色器里再还原并转线性。
export const cardGLSL = `
  vec3 wbToLinear(vec3 c) { return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
  vec4 wbCard(sampler2D map, vec2 uv) { vec4 t = texture2D(map, uv); t.rgb = wbToLinear(clamp(t.rgb / max(t.a, 1e-4), 0.0, 1.0)); return t; }
  float wbCut(float a) { return clamp((a - .5) / max(fwidth(a), 1e-4) + .5, 0.0, 1.0); }
`;
// 一团叶子的轮廓：中心一个圆加五个小圆，边缘带小齿。返回到边缘的距离（内部为负），lit 是朝光一侧的亮部形状。
export const blobGLSL = `
  float bh(float n) { return fract(sin(n * 127.1) * 43758.5453); }
  float wbBlob(vec2 p, float seed, vec2 light, out float lit) {
    float d = length(p) - .25; lit = length(p - light * .08) - .19;
    for (int i = 0; i < 5; i++) {
      float f = float(i), a = (f + bh(seed + f)) * 1.2566, rr = .12 + .05 * bh(seed + f + 9.0), R = .19 + .05 * bh(seed + f + 5.0);
      vec2 c = vec2(cos(a), sin(a)) * R;
      d = min(d, length(p - c) - rr); lit = min(lit, length(p - c - light * rr * .34) - rr * .72);
    }
    return d + sin(atan(p.y, p.x) * 13.0 + seed * 30.0) * .010;
  }
`;

const loader = new THREE.TextureLoader();
export async function loadCard(name) {
  const t = await loader.loadAsync(new URL(name + '.png', paintURL).href);
  t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = true; t.anisotropy = 4; t.name = name; t.needsUpdate = true; return t;
}
export async function loadTile(name) {
  const t = await loader.loadAsync(new URL(name + '.png', paintURL).href);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.name = name; return t;
}
// 图片中不透明像素的平均色（线性空间）
export function meanColor(image) {
  const S = 96, cv = Object.assign(document.createElement('canvas'), { width: S, height: S }), cx = cv.getContext('2d');
  cx.drawImage(image, 0, 0, S, S);
  const d = cx.getImageData(0, 0, S, S).data, sum = [0, 0, 0], c = new THREE.Color(); let n = 0;
  for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) { c.setRGB(d[i] / 255, d[i + 1] / 255, d[i + 2] / 255, THREE.SRGBColorSpace); sum[0] += c.r; sum[1] += c.g; sum[2] += c.b; n++; }
  return new THREE.Vector3(sum[0] / n, sum[1] / n, sum[2] / n);
}
const cellsOf = (atlas, sheet, from = 0, count) => {
  const list = atlas.sheets[sheet].slice(from, count ? from + count : undefined);
  return { cells: list.map(c => new THREE.Vector4(c[0], c[1], c[2], c[3])), aspect: list.map(c => c[4]) };
};
const pad = (arr, n, fill) => arr.concat(Array.from({ length: n - arr.length }, () => (typeof fill === 'number' ? fill : fill.clone())));
function rng32(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// —— 草圈 ——
// 每个实例在边长 L 的方格里有一个固定位置，着色器把它折回到镜头周围，所以镜头移动时草不动、只是换一批。
const spotGLSL = `
  ${windGLSL}${groundGLSL}
  uniform vec2 uCenter, uSize, uFade, uPatch, uThin; uniform float uL, uPatchy;
  uniform sampler2D wbLand;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y); }
  vec2 sRoot; float sZ, sOk, sFade; vec3 sLand;
  // 这一株落在哪、地面多高、这里能不能长（要是绿地、不在水里、不太陡）、离镜头多远该淡出
  void wbSpot(vec4 seed, vec2 eye) {
    vec2 rel = mod(seed.xy * uL - uCenter + uL * .5, uL) - uL * .5; sRoot = uCenter + rel;
    vec4 g = wbGround(sRoot); sZ = g.x;
    sLand = textureLod(wbLand, sRoot / 2800.0 + .5, 1.5).rgb;
    float green = smoothstep(.03, .11, sLand.g - max(sLand.r, sLand.b)), camDist = distance(sRoot, eye);
    sOk = green * step(g.y + .04, g.x) * step(.3, g.x) * (1.0 - smoothstep(.5, .85, length(g.zw))) * step(max(abs(sRoot.x), abs(sRoot.y)), 1395.0);
    sFade = (1.0 - smoothstep(uL * .34, uL * .47, length(rel))) * smoothstep(uFade.x, uFade.y, camDist); // 外沿按草圈中心收，近处按离镜头的距离放出来
    if (uPatch.x > 0.0) sOk *= smoothstep(uPatch.y - .1, uPatch.y + .1, vnoise(sRoot / uPatch.x) * .7 + vnoise(sRoot / uPatch.x * 2.7 + 5.3) * .3); // 成片分布，留出空草地
    if (uThin.y > 0.0) sOk *= step(fract(seed.z * 13.37 + seed.w * 7.1), 1.0 - smoothstep(uThin.x, uThin.y, camDist) * .9); // 越远越稀，露出干净的地面
  }
  // 一丛草的高度（0 表示这里不长）和底色：取脚下地面的颜色，少数草丛偏蓝或偏黄，再叠一层成片的深浅
  // 花成片长：九米一格，约四成的格子里有一片花，每片一种
  float wbFlowerPatch(float r2) {
    vec2 pc = floor(sRoot / 9.0), pcen = (pc + .5 + (vec2(hash(pc + 3.1), hash(pc + 7.7)) - .5) * .5) * 9.0;
    return step(.60, hash(pc)) * step(length(sRoot - pcen), 2.2 + 2.8 * r2);
  }
  int wbFlowerType() { return int(floor(hash(floor(sRoot / 9.0) + 11.3) * 3.999)); }
  float wbTuftHeight(vec4 seed) { return mix(uSize.x, uSize.y, seed.w * seed.w) * sFade * step(seed.w * .98 + .01, sOk) * (uPatchy > .5 ? wbFlowerPatch(seed.w) : 1.0); }
  vec3 wbTuftColor(vec4 seed) {
    float kind = fract(seed.z * 31.7), blot = vnoise(sRoot / 17.0);
    return sLand * (kind < .15 ? vec3(.86, .98, 1.06) : (kind < .30 ? vec3(1.10, 1.02, .74) : vec3(1.0))) * mix(.76, 1.12, smoothstep(.25, .7, blot));
  }
`;
const spotUniforms = ({ L, size, fade = [-1, 0], patch = [0, 0], thin = [0, 0], patchy = 0, terrain, land }) => bindWind({
  uCenter: { value: new THREE.Vector2() }, uL: { value: L }, uSize: { value: new THREE.Vector2(...size) }, uFade: { value: new THREE.Vector2(...fade) },
  uPatch: { value: new THREE.Vector2(...patch) }, uThin: { value: new THREE.Vector2(...thin) }, uPatchy: { value: patchy }, wbHeight: { value: terrain.texture }, wbLand: { value: land },
});
const SPOT_W = 256;
const seedAttribute = (count, seed) => { const a = new Float32Array(count * 4), rnd = rng32(seed); for (let i = 0; i < a.length; i++) a[i] = rnd(); return new THREE.InstancedBufferAttribute(a, 4); };

// 草和花直接用 M2 河弯导出的原型（Blender 成图里的那几种草毯、草丛和花），按原样的颜色和明暗规则画，不描边。
// KIND 0 草毯：平涂，颜色取脚下地面；1 草丛：用原型自带的顶点色并受光；2 花：同草丛，花瓣按这一片的花种染色。
const protoVertex = `
  #include <common>
  #include <logdepthbuf_pars_vertex>
  ${spotGLSL}
  attribute vec4 aSeed; attribute vec3 aColor, aNormal;
  #ifdef SPOT_TEX
    uniform sampler2D uSpotA, uSpotB; // 每丛一格：A=(位置 xy, 地面高度, 大小)，B=(底色, 云影)
  #endif
  uniform float uBend;
  varying vec3 vColor, vNormal; varying float vLit;
  void main() {
    #ifdef SPOT_TEX
      ivec2 cell = ivec2(gl_InstanceID % ${SPOT_W}, gl_InstanceID / ${SPOT_W});
      vec4 A = texelFetch(uSpotA, cell, 0);
      if (A.w < .002) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
      vec4 B = texelFetch(uSpotB, cell, 0);
      sRoot = A.xy; sZ = A.z; float size = A.w; vec3 base = B.rgb; vLit = B.a;
    #else
      wbSpot(aSeed, cameraPosition.xy);
      float size = wbTuftHeight(aSeed); vec3 base = wbTuftColor(aSeed); vLit = wbCloudShade(sRoot);
    #endif
    float r1 = aSeed.z, ang = r1 * 6.2831853, ca = cos(ang), sa = sin(ang);
    vec3 lp = vec3(ca * position.x - sa * position.y, sa * position.x + ca * position.y, position.z) * size;
    vNormal = vec3(ca * aNormal.x - sa * aNormal.y, sa * aNormal.x + ca * aNormal.y, aNormal.z);
    // 风：越高的部位摆得越多，根部不动
    float h = max(lp.z, 0.0), k = h * h / (h + .25); vec2 sw = wbSway(sRoot, r1);
    lp.xy += sw * k * uBend; lp.z -= length(sw) * k * uBend * .33;
    #if KIND == 0
      vColor = aColor * base * (.88 + .24 * fract(r1 * 57.3)) * mix(.74, 1.16, smoothstep(0.0, .16, position.z));
    #elif KIND == 1
      vColor = aColor * (.88 + .24 * fract(r1 * 57.3));
    #else
      int type = wbFlowerType();
      vec3 petal = type == 0 ? vec3(1.0) : (type == 1 ? vec3(1.0, .60, .74) : (type == 2 ? vec3(1.0, .86, .32) : vec3(.58, .72, 1.0)));
      vColor = aColor * mix(vec3(1.0), petal, smoothstep(.40, .62, aColor.b)); // 只有花瓣是浅色，茎叶和花心不染
    #endif
    gl_Position = projectionMatrix * viewMatrix * vec4(vec3(sRoot, sZ - .012 * size) + lp, 1.0);
    if (size < .002) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    #include <logdepthbuf_vertex>
  }`;
const protoFragment = `
  #include <common>
  #include <logdepthbuf_pars_fragment>
  uniform vec3 uSun;
  varying vec3 vColor, vNormal; varying float vLit;
  void main() {
    #include <logdepthbuf_fragment>
    vec3 c = vColor;
    #if KIND == 0
      c = mix(c * vec3(.40, .42, .58) + vec3(.008, .011, .03), c, vLit);
    #else
      float lit = max(dot(normalize(vNormal) * (gl_FrontFacing ? 1.0 : -1.0), uSun), 0.0) * vLit;
      c = mix(c * vec3(.44, .50, .57) + vec3(.005), c, smoothstep(0.0, .78, .18 + lit * .82));
    #endif
    gl_FragColor = vec4(c, 1.0);
    #include <colorspace_fragment>
  }`;

// 每帧先把每丛草"长在哪、多高、什么底色"算进一张小图：每丛只算一次，视野外的直接记为不长，叶片顶点只查表。
const spotQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), spotScene = new THREE.Scene(), spotCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), viewProj = new THREE.Matrix4(), viewInv = new THREE.Matrix4();
spotQuad.frustumCulled = false; spotScene.add(spotQuad);
const spotFragment = `
  ${spotGLSL}
  uniform sampler2D uSeeds; uniform vec2 uEye; uniform mat4 uViewProj;
  layout(location = 0) out highp vec4 oA; layout(location = 1) out highp vec4 oB;
  void main() {
    vec4 seed = texelFetch(uSeeds, ivec2(gl_FragCoord.xy), 0);
    wbSpot(seed, uEye);
    float hgt = wbTuftHeight(seed), margin = uSize.y * 1.8 + 1.0;
    vec4 clip = uViewProj * vec4(sRoot, sZ + hgt * .5, 1.0);
    if (abs(clip.x) > clip.w + margin || abs(clip.y) > clip.w + margin || clip.w < -margin) hgt = 0.0;
    oA = vec4(sRoot, sZ, hgt); oB = vec4(wbTuftColor(seed), wbCloudShade(sRoot));
  }`;
function makeProtoRing({ name, proto, kind, count, seed, bend = .5, sun, precompute, ...spot }) {
  const geo = new THREE.InstancedBufferGeometry(), rows = Math.ceil(count / SPOT_W), seeds = new Float32Array(SPOT_W * rows * 4), rnd = rng32(seed);
  geo.setAttribute('position', proto.attributes.position); geo.setAttribute('aColor', proto.attributes.color); geo.setAttribute('aNormal', proto.attributes.normal); geo.setIndex(proto.index);
  for (let i = 0; i < count * 4; i++) seeds[i] = rnd();
  geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds.subarray(0, count * 4), 4)); geo.instanceCount = count; geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  const uniforms = Object.assign(spotUniforms(spot), { uBend: { value: bend }, uSun: { value: sun } });
  const mat = new THREE.ShaderMaterial({ name, side: THREE.DoubleSide, uniforms, defines: { KIND: kind }, vertexShader: protoVertex, fragmentShader: protoFragment });
  const mesh = new THREE.Mesh(geo, mat); mesh.name = name; mesh.frustumCulled = false; mesh.userData.L = spot.L;
  if (precompute) {
    const seedTex = new THREE.DataTexture(seeds, SPOT_W, rows, THREE.RGBAFormat, THREE.FloatType); seedTex.needsUpdate = true;
    const target = new THREE.WebGLRenderTarget(SPOT_W, rows, { count: 2, type: THREE.FloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const compute = new THREE.ShaderMaterial({
      name: name + '/定位', glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, fragmentShader: spotFragment, vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }',
      uniforms: Object.assign({ uSeeds: { value: seedTex }, uEye: { value: new THREE.Vector2() }, uViewProj: { value: viewProj } }, uniforms), // 与植物材质共用同一组草圈参数
    });
    mat.defines.SPOT_TEX = 1; uniforms.uSpotA = { value: target.textures[0] }; uniforms.uSpotB = { value: target.textures[1] };
    mesh.userData.locate = (renderer, camera) => {
      compute.uniforms.uEye.value.set(camera.position.x, camera.position.y);
      spotQuad.material = compute; renderer.setRenderTarget(target); renderer.render(spotScene, spotCamera);
    };
  }
  return mesh;
}

// 远一些的花：一根茎加一朵朝镜头的花头图卡，和近处的立体花长在同一片里
const flowerVertex = `
  #include <common>
  #include <logdepthbuf_pars_vertex>
  ${spotGLSL}
  attribute vec4 aSeed; uniform vec4 uCells[16]; uniform float uAspect[16];
  varying vec2 vUv; varying vec3 vGround; varying float vLit, vPart;
  void main() {
    wbSpot(aSeed, cameraPosition.xy);
    float r1 = aSeed.z, r2 = aSeed.w, pick = fract(r1 * 7.317);
    float ok = sOk * wbFlowerPatch(r2);
    int ci = wbFlowerType() * 4 + (pick > .88 ? 3 : int(floor(pick / .88 * 2.999)));
    float hgt = mix(uSize.x, uSize.y, r2 * r2) * sFade * step(r2 * .98 + .01, ok);
    vec3 base = vec3(sRoot, sZ - hgt * .04);
    vec2 sw = wbSway(sRoot, r1) * hgt;
    vec3 toCam = normalize(cameraPosition - base);
    vec3 side = normalize(cross(vec3(0.0, 0.0, 1.0), toCam) + vec3(1e-4, 0.0, 0.0)), lift = cross(toCam, side);
    vec3 P, top = base + vec3(sw * .5, hgt - length(sw) * .15); vec4 cell = uCells[ci]; vPart = 1.0;
    float head = hgt * mix(.34, .52, r1);
    if (position.z < .5) { P = mix(base, top, position.y * position.y * .2 + position.y * .8) + side * position.x * hgt * .035; vPart = 0.0; }
    else P = top + (side * position.x * uAspect[ci] + lift * (position.y - .5)) * head;
    vUv = mix(cell.xy, cell.zw, vec2(position.x + .5, position.y));
    vGround = sLand; vLit = wbCloudShade(sRoot);
    gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0);
    if (hgt < .002) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    #include <logdepthbuf_vertex>
  }`;
const flowerFragment = `
  #include <common>
  #include <logdepthbuf_pars_fragment>
  ${cardGLSL}
  uniform sampler2D uAtlas;
  varying vec2 vUv; varying vec3 vGround; varying float vLit, vPart;
  void main() {
    #include <logdepthbuf_fragment>
    vec3 c; float a = 1.0;
    if (vPart < .5) c = vGround * vec3(.50, .64, .56);
    else { vec4 t = wbCard(uAtlas, vUv); a = wbCut(t.a); c = t.rgb; }
    if (a < .02) discard;
    c = mix(c * vec3(.40, .42, .58) + vec3(.008, .011, .03), c, vLit);
    gl_FragColor = vec4(c, a);
    #include <colorspace_fragment>
  }`;
function makeFlowerRing({ name, atlasTex, cells, aspect, count, seed, ...spot }) {
  const pos = [], idx = [];
  for (const z of [0, 1]) { const b = pos.length / 3; pos.push(-.5, 0, z, .5, 0, z, .5, 1, z, -.5, 1, z); idx.push(b, b + 1, b + 2, b, b + 2, b + 3); }
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx);
  geo.setAttribute('aSeed', seedAttribute(count, seed)); geo.instanceCount = count; geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    name, side: THREE.DoubleSide, alphaToCoverage: true, vertexShader: flowerVertex, fragmentShader: flowerFragment,
    uniforms: Object.assign(spotUniforms(spot), { uCells: { value: pad(cells, 16, new THREE.Vector4()) }, uAspect: { value: pad(aspect, 16, 1) }, uAtlas: { value: atlasTex } }),
  }));
  mesh.name = name; mesh.frustumCulled = false; mesh.userData.L = spot.L; return mesh;
}

// —— 树 ——
function noise2(x, y) {
  const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); };
  const ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  return (h(ix, iy) * (1 - u) + h(ix + 1, iy) * u) * (1 - v) + (h(ix, iy + 1) * (1 - u) + h(ix + 1, iy + 1) * u) * v;
}
function scatterTrees(terrain, rnd) {
  const trees = [], n = new THREE.Vector3(), step = 13;
  for (let gy = -1370; gy < 1370; gy += step) for (let gx = -1370; gx < 1370; gx += step) {
    const x = gx + rnd() * step, y = gy + rnd() * step, grove = noise2(x / 260 + 3.7, y / 260 + 9.1) * .65 + noise2(x / 90, y / 90) * .35;
    if (rnd() > THREE.MathUtils.smoothstep(grove, .56, .78) * .30 + .005) continue;
    const z = terrain.height(x, y);
    if (z < 2.5 || z > 215 || terrain.green(x, y) < .10 || Math.hypot(x - 55, y + 70) < 100) continue;
    if (terrain.normal(x, y, n).z < .88) continue;
    let wet = false; for (const [dx, dy] of [[0, 0], [6, 0], [-6, 0], [0, 6], [0, -6]]) if (terrain.water(x + dx, y + dy) > terrain.NONE + 1) wet = true;
    if (wet) continue;
    const h = 8 + 10 * Math.pow(rnd(), 1.4);
    trees.push({ x, y, z, h, r: h * (.36 + .12 * rnd()), yaw: rnd() * 6.283 });
  }
  return trees;
}

function trunkGeometry() {
  const parts = [], tube = (pts, r0, r1, segs) => {
    const path = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), R = 7, g = new THREE.TubeGeometry(path, segs, 1, R, false), p = g.attributes.position, c = new THREE.Vector3(), uv = g.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      const ring = Math.floor(i / (R + 1)), t = ring / segs; path.getPointAt(t, c);
      const rad = THREE.MathUtils.lerp(r0, r1, t) * (r0 > .04 && ring === 0 ? 1.7 : (r0 > .04 && ring === 1 ? 1.2 : 1));
      p.setXYZ(i, c.x + (p.getX(i) - c.x) * rad, c.y + (p.getY(i) - c.y) * rad, c.z + (p.getZ(i) - c.z) * rad);
      uv.setXY(i, uv.getY(i) * 2, uv.getX(i) * 3);
    }
    g.computeVertexNormals(); parts.push(g);
  };
  tube([[0, 0, -.03], [.012, 0, .2], [-.006, .012, .42], [.0, .02, .66]], .05, .022, 8);
  tube([[0, .008, .36], [.1, .05, .5], [.22, .08, .7]], .024, .008, 5);
  tube([[-.004, .012, .43], [-.1, -.05, .56], [-.2, -.14, .74]], .022, .008, 5);
  tube([[0, .016, .5], [-.04, .12, .62], [-.03, .24, .78]], .018, .007, 5);
  const geo = new THREE.BufferGeometry(), pos = [], nor = [], uvs = [], idx = []; let base = 0;
  for (const g of parts) {
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); uvs.push(...g.attributes.uv.array);
    for (const i of g.index.array) idx.push(i + base); base += g.attributes.position.count;
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); geo.setIndex(idx); return geo;
}

// 树冠：每张朝镜头的卡片上程序画一团叶子，按受光分成四档平涂色，朝光一侧多一块亮部
const cardVertex = `
  #include <common>
  #include <logdepthbuf_pars_vertex>
  ${windGLSL}
  attribute vec4 aPos, aInfo; // aInfo：形状随机数、受光 0-1、摆动相位、离树根的高度
  uniform vec3 uSun;
  varying vec2 vP, vLight; varying float vShade, vLit, vDist; flat varying float vSeed;
  void main() {
    vec3 centre = aPos.xyz;
    centre.xy += wbSway(centre.xy * .25, .2) * .022 * aInfo.w + wbSway(centre.xy, aInfo.z) * .09;
    centre.z += sin(wbTime * 2.1 + aInfo.z * 40.0) * .05 * wbWindPower;
    float rot = (aInfo.z - .5) * .7 + sin(wbTime * 1.6 + aInfo.z * 31.0) * .07 * wbWindPower * (.4 + wbGust(centre.xy)), cr = cos(rot), sr = sin(rot);
    vec3 toCam = normalize(cameraPosition - centre);
    vec3 side = normalize(cross(vec3(0.0, 0.0, 1.0), toCam) + vec3(1e-4, 0.0, 0.0)), lift = cross(toCam, side);
    vec2 q = vec2(cr * position.x + sr * position.y, -sr * position.x + cr * position.y) * aPos.w;
    vec2 l2 = vec2(dot(uSun, side), dot(uSun, lift)); l2 /= max(length(l2), .2);
    vLight = vec2(cr * l2.x - sr * l2.y, sr * l2.x + cr * l2.y);
    vP = position.xy; vSeed = aInfo.x; vShade = aInfo.y; vLit = wbCloudShade(centre.xy); vDist = distance(cameraPosition, centre);
    gl_Position = projectionMatrix * viewMatrix * vec4(centre + side * q.x + lift * q.y + toCam * aPos.w * .28, 1.0); // 往镜头方向挪一点，盖住伸进树冠的枝干
    #include <logdepthbuf_vertex>
  }`;
const cardFragment = `
  #include <common>
  #include <logdepthbuf_pars_fragment>
  ${blobGLSL}
  uniform float wbInk;
  varying vec2 vP, vLight; varying float vShade, vLit, vDist; flat varying float vSeed;
  void main() {
    #include <logdepthbuf_fragment>
    float lit, d = wbBlob(vP, vSeed, vLight, lit), aa = max(fwidth(d), 1e-5), a = clamp(.5 - d / aa, 0.0, 1.0);
    if (a < .02) discard;
    float q = vShade + clamp(.5 - lit / aa, 0.0, 1.0) * .22 - .12 + (bh(vSeed + 2.0) - .5) * .12;
    vec3 c = mix(${lin('#2D5642')}, ${lin('#42793F')}, step(.22, q)); c = mix(c, ${lin('#77AD46')}, step(.60, q)); c = mix(c, ${lin('#B2D260')}, step(.86, q));
    float line = (1.0 - smoothstep(aa * 1.2, aa * 2.6, -d)) * smoothstep(26.0, 80.0, 1.0 / max(fwidth(vP.x), 1e-5)) * wbInk;
    c = mix(c, c * vec3(.42, .54, .58), line * .85);
    c = mix(c * vec3(.52, .58, .70), c, vLit);
    c = mix(c, ${hazeGLSL}, (1.0 - exp(-vDist / 11000.0)) * .9);
    gl_FragColor = vec4(c, a);
    #include <colorspace_fragment>
  }`;

function buildTrees({ terrain, bark, sun }) {
  const rnd = rng32(20261216), trees = scatterTrees(terrain, rnd), group = new THREE.Group(); group.name = '树';
  const cardPos = [], cardInfo = [], v = new THREE.Vector3(), dir = new THREE.Vector3();
  const add = (x, y, z, size, shade, hAbove) => { cardPos.push(x, y, z, size); cardInfo.push(rnd() * 90, shade, rnd(), hAbove); };
  for (const t of trees) {
    const cz = t.z + t.h * .68, blobs = 5 + Math.floor(rnd() * 3);
    for (let b = 0; b < blobs; b++) {
      const a = rnd() * 6.283, off = b === 0 ? 0 : t.r * (.35 + .3 * rnd()), bx = t.x + Math.cos(a) * off, by = t.y + Math.sin(a) * off, bz = cz + (rnd() - .35) * t.r * .5, br = t.r * (.46 + .16 * rnd());
      const n = 6 + Math.floor(rnd() * 3);
      for (let k = 0; k < n; k++) {
        dir.set(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 1.5 - .4).normalize(); const reach = br * (.5 + .5 * rnd());
        const x = bx + dir.x * reach, y = by + dir.y * reach, z = bz + dir.z * reach * .8;
        v.set(x - t.x, y - t.y, (z - cz) * 1.2).normalize();
        const shade = THREE.MathUtils.clamp(THREE.MathUtils.smoothstep(v.dot(sun), -.5, .6) * .8 + .2 * (v.z * .5 + .5), 0, 1);
        const outer = Math.hypot(x - t.x, y - t.y, z - cz) / t.r;
        if (outer > .82 && rnd() < .22) add(x + v.x * br * .3, y + v.y * br * .3, z + v.z * br * .25, br * 1.1, shade, z - t.z); // 轮廓外再探出几小团
        add(x, y, z, br * (1.5 + .6 * rnd()), shade, z - t.z);
      }
    }
  }
  const quad = new THREE.PlaneGeometry(1, 1), cg = new THREE.InstancedBufferGeometry(); cg.setAttribute('position', quad.attributes.position); cg.setIndex(quad.index);
  cg.setAttribute('aPos', new THREE.InstancedBufferAttribute(new Float32Array(cardPos), 4)); cg.setAttribute('aInfo', new THREE.InstancedBufferAttribute(new Float32Array(cardInfo), 4));
  cg.instanceCount = cardPos.length / 4; cg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  const canopy = new THREE.Mesh(cg, new THREE.ShaderMaterial({ name: '树冠', side: THREE.DoubleSide, alphaToCoverage: true, vertexShader: cardVertex, fragmentShader: cardFragment, uniforms: bindWind({ uSun: { value: sun.clone() } }) }));
  canopy.frustumCulled = false; canopy.name = '树冠'; group.add(canopy);
  // 树干
  const trunkMat = new THREE.MeshLambertMaterial({ map: bark, color: '#C9BC9C', fog: false });
  const trunks = new THREE.InstancedMesh(trunkGeometry(), trunkMat, trees.length), m = new THREE.Matrix4(), q = new THREE.Quaternion(), zAxis = new THREE.Vector3(0, 0, 1), s = new THREE.Vector3();
  trees.forEach((t, i) => { q.setFromAxisAngle(zAxis, t.yaw); const w = t.h * (1 + (t.h - 7) * .03); m.compose(v.set(t.x, t.y, t.z), q, s.set(w, w, t.h)); trunks.setMatrixAt(i, m); });
  trunks.instanceMatrix.needsUpdate = true; trunks.frustumCulled = false; trunks.name = '树干'; group.add(trunks);
  // 地上的树影：一块边缘清楚的相乘暗块，沿阳光方向落在树的另一侧
  const shadowMat = new THREE.ShaderMaterial({
    name: '树影', transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor,
    vertexShader: `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      varying vec2 vUv;
      void main() {
        vec4 wp = instanceMatrix * vec4(position, 1.0); vUv = uv;
        float dist = distance(cameraPosition, wp.xyz); wp.xyz += normalize(cameraPosition - wp.xyz) * min(.9, dist * .15);
        gl_Position = projectionMatrix * viewMatrix * wp;
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: `
      #include <common>
      #include <logdepthbuf_pars_fragment>
      ${blobGLSL}
      varying vec2 vUv;
      void main() {
        #include <logdepthbuf_fragment>
        float lit, d = wbBlob(vUv - .5, 3.0, vec2(0.0), lit), a = clamp(.5 - d / max(fwidth(d), 1e-5), 0.0, 1.0);
        gl_FragColor = vec4(mix(vec3(1.0), vec3(.46, .54, .68), a * .88), 1.0);
      }`,
  });
  const shadows = new THREE.InstancedMesh(quad, shadowMat, trees.length), n = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), sunFlat = new THREE.Vector2(sun.x, sun.y).divideScalar(sun.z);
  trees.forEach((t, i) => {
    let px = t.x - sunFlat.x * t.h * .68, py = t.y - sunFlat.y * t.h * .68;
    const drop = t.z + t.h * .68 - terrain.height(px, py); px = t.x - sunFlat.x * drop; py = t.y - sunFlat.y * drop;
    terrain.normal(px, py, n); u.set(-sun.x, -sun.y, 0); u.addScaledVector(n, -u.dot(n)).normalize(); w.crossVectors(n, u);
    m.makeBasis(u.multiplyScalar(t.r * 3.2), w.multiplyScalar(t.r * 2.5), n).setPosition(px, py, terrain.height(px, py) + .08); shadows.setMatrixAt(i, m);
  });
  shadows.instanceMatrix.needsUpdate = true; shadows.frustumCulled = false; shadows.name = '树影'; shadows.renderOrder = 2; group.add(shadows);
  group.userData.count = trees.length; group.userData.cards = cardPos.length / 4;
  return group;
}

export async function loadFlora(scene, { terrain, land, sun, renderer, protos }) {
  const atlas = await fetch(new URL('atlas.json', paintURL)).then(r => r.json());
  const [bark, flowers] = await Promise.all([loadTile('TEX_Bark'), loadCard('CARD_Flowers')]);
  const common = { terrain, land, sun, precompute: renderer.extensions.has('EXT_color_buffer_float') }; // 显卡不支持浮点画布时退回逐顶点现算
  const rings = []; let seed = 100;
  const spread = (label, names, each, opts) => { for (const n of names) rings.push(makeProtoRing({ ...common, ...opts, name: label + '/' + n, proto: protos[n], count: each, seed: seed++ })); };
  const carpet = [0, 1, 2, 3, 4, 5].map(i => 'VEG_Proto_Carpet_0' + i);
  // 草毯三层：近处每平方米约三十丛，越远越稀、每丛越大，远处和地面的颜色融在一起
  spread('草毯近', carpet, 11000, { kind: 0, L: 44, size: [.9, 1.6], thin: [12, 22], bend: .55 });
  spread('草毯中', carpet, 16000, { kind: 0, L: 130, size: [1.7, 3.0], fade: [6, 16], bend: .5 });
  spread('草毯远', carpet, 18000, { kind: 0, L: 440, size: [4.0, 7.5], fade: [40, 90], bend: .45 });
  spread('草丛', ['VEG_Proto_Blade_00', 'VEG_Proto_Blade_01'], 520, { kind: 1, L: 96, size: [.8, 1.25], bend: .5 });
  spread('细草', ['VEG_Proto_Fine_00', 'VEG_Proto_Fine_01'], 420, { kind: 1, L: 96, size: [.8, 1.3], bend: .5 });
  spread('高草', ['VEG_Proto_Sedge_00', 'VEG_Proto_Sedge_01'], 240, { kind: 1, L: 96, size: [.8, 1.25], bend: .45 });
  spread('远草丛', ['VEG_Proto_Far_00', 'VEG_Proto_Far_01', 'VEG_Proto_Far_02'], 3600, { kind: 1, L: 460, size: [1.0, 1.9], fade: [45, 80], patch: [90, .42], bend: .4 });
  spread('花', ['VEG_Proto_Flower_00', 'VEG_Proto_Flower_01', 'VEG_Proto_Flower_02', 'VEG_Proto_Flower_03'], 1700, { kind: 2, L: 56, size: [.75, 1.2], patchy: 1, bend: .35 });
  rings.push(makeFlowerRing({ terrain, land, name: '远花', atlasTex: flowers, ...cellsOf(atlas, 'CARD_Flowers'), L: 300, count: 110000, size: [.30, .56], fade: [16, 26], seed: 15 }));
  const trees = buildTrees({ terrain, bark, sun });
  const group = new THREE.Group(); group.name = '全世界的草、花、树'; group.add(...rings, trees); scene.add(group);
  // 每帧：把草圈中心放在镜头前方，离地太高时不画近处的小草
  group.userData.update = (camera, forward, agl) => {
    camera.updateMatrixWorld(); viewProj.multiplyMatrices(camera.projectionMatrix, viewInv.copy(camera.matrixWorld).invert());
    const prev = renderer.getRenderTarget();
    for (const r of rings) {
      const L = r.userData.L; r.material.uniforms.uCenter.value.set(camera.position.x + forward.x * L * .27, camera.position.y + forward.y * L * .27);
      r.visible = agl < L * 1.1;
      if (r.visible && r.userData.locate) r.userData.locate(renderer, camera);
    }
    renderer.setRenderTarget(prev);
  };
  group.userData.stats = { trees: trees.userData.count, leafCards: trees.userData.cards, grass: rings.reduce((a, r) => a + r.geometry.instanceCount, 0) };
  return group;
}
