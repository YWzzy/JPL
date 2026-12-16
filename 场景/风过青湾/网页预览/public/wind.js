import * as THREE from 'three';

// 全场景共用的一份风：时间、风向、强度、云影。地表、草、树、花、水面都读它，所以同一阵风经过时一起动。
export const MAX_CLOUDS = 12;
export const wind = {
  time: { value: 0 },
  dir: { value: new THREE.Vector2(0.78, 0.62).normalize() },
  power: { value: 1 },
  ink: { value: 1 }, // 描线强度，0 关 1 开
  // 每朵会移动的云：xy 为云影落在地面的中心，z 为半径，w 为浓度
  clouds: { value: Array.from({ length: MAX_CLOUDS }, () => new THREE.Vector4(0, 0, 1, 0)) },
  shade: { value: null }, // 云影图：每帧把所有云影画进一张小图，各处只查一次
};
export const SHADE_SPAN = 10400; // 云影图覆盖的范围（米），与云飘动的范围一致

const shadeTarget = new THREE.WebGLRenderTarget(512, 512, { depthBuffer: false });
shadeTarget.texture.generateMipmaps = false; wind.shade.value = shadeTarget.texture;
const shadeScene = new THREE.Scene(), shadeCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const shadeQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, uniforms: { wbClouds: wind.clouds },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `
    uniform vec4 wbClouds[${MAX_CLOUDS}]; varying vec2 vUv;
    void main() {
      vec2 p = (vUv - .5) * ${SHADE_SPAN.toFixed(1)}; float lit = 1.0;
      for (int i = 0; i < ${MAX_CLOUDS}; i++) {
        vec4 c = wbClouds[i];
        vec2 q = (p - c.xy) / c.z; q.x *= .72;
        float wob = sin(q.x * 5.1 + q.y * 3.3 + float(i)) * .07 + sin(q.y * 8.7 - q.x * 2.9) * .04;
        lit *= 1.0 - c.w * (1.0 - smoothstep(.86, 1.0, length(q) + wob));
      }
      gl_FragColor = vec4(lit, lit, lit, 1.0);
    }`,
}));
shadeQuad.frustumCulled = false; shadeScene.add(shadeQuad);
export function updateCloudShade(renderer) {
  const prev = renderer.getRenderTarget(); renderer.setRenderTarget(shadeTarget); renderer.render(shadeScene, shadeCamera); renderer.setRenderTarget(prev);
}

export const bindWind = uniforms => Object.assign(uniforms, {
  wbTime: wind.time, wbWindDir: wind.dir, wbWindPower: wind.power, wbShadeMap: wind.shade, wbInk: wind.ink,
});

// wbGust：沿风向推进的大阵风（波长约 140 m，速度约 20 m/s），0–1。
// wbSway：某一点的水平摆动量，单位是"每米高度的位移"，由调用方乘以高度。
export const windGLSL = `
  uniform float wbTime; uniform vec2 wbWindDir; uniform float wbWindPower, wbInk;
  uniform sampler2D wbShadeMap;
  float wbGust(vec2 p) {
    float a = dot(p, wbWindDir), c = dot(p, vec2(-wbWindDir.y, wbWindDir.x));
    return .5 + .5 * sin(a * .045 - wbTime * .9 + sin(c * .031 + wbTime * .13) * 1.7 + sin(a * .011 + c * .017) * 2.3);
  }
  vec2 wbSway(vec2 p, float seed) {
    float a = dot(p, wbWindDir), c = dot(p, vec2(-wbWindDir.y, wbWindDir.x));
    float s = .22 + .78 * wbGust(p);
    float w1 = sin(a * .9 - wbTime * 3.1 + seed * 6.283), w2 = sin(c * 1.7 + wbTime * 4.3 + seed * 12.1);
    return (wbWindDir * (s * (.62 + .38 * w1)) + vec2(-wbWindDir.y, wbWindDir.x) * w2 * .16 * s) * wbWindPower;
  }
  float wbCloudShade(vec2 p) { return texture2D(wbShadeMap, p / ${SHADE_SPAN.toFixed(1)} + .5).r; }
`;
