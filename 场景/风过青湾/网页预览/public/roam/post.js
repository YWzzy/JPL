import * as THREE from 'three';
import { light } from './light.js';
import { km, gradeGLSL } from './kamakura/look.js';

// 后期：先画到高精度画布，再调色、加一点纸纹。不做模糊；只有入夜后灯火和月亮带一圈光晕。
export function makePost(gl) {
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), scene = new THREE.Scene(); quad.frustumCulled = false; scene.add(quad);
  const small = [0, 1].map(() => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false })), vs = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  const pass = (fragmentShader, uniforms) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: vs, fragmentShader, uniforms });
  const pick = pass(`uniform sampler2D t; uniform vec2 px; varying vec2 vUv; void main() { vec3 c = vec3(0.0); for (int i = 0; i < 4; i++) { vec3 s = min(texture2D(t, vUv + (vec2(i % 2, i / 2) - .5) * 2.0 * px).rgb, 3.0); c += s * smoothstep(.55, 1.0, max(s.r, max(s.g, s.b))); } gl_FragColor = vec4(c * .25, 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
  const blur = pass(`uniform sampler2D t; uniform vec2 px; varying vec2 vUv; void main() { vec3 c = texture2D(t, vUv).rgb * .20; for (int i = 1; i <= 6; i++) { float w = exp(-float(i * i) * .07) * .155; c += (texture2D(t, vUv + px * float(i) * 1.6).rgb + texture2D(t, vUv - px * float(i) * 1.6).rgb) * w; } gl_FragColor = vec4(c, 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
  const last = pass(`uniform sampler2D t, g; uniform float wbCross, uGlow, uVeil, kmIn, kmEye; ${gradeGLSL} uniform vec3 uVeilCol; uniform vec4 wbRain; varying vec2 vUv;
    float grain(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec3 raw = texture2D(t, vUv).rgb, c = raw; c += texture2D(g, vUv).rgb * uGlow; c += (c * .85 + vec3(.030, .036, .050)) * wbRain.w; // 闪电：整个画面亮一下
      float leaf = clamp((c.g - max(c.r, c.b)) / max(c.g, 1e-3) * 1.8, 0.0, 1.0); float gold = wbCross * leaf * (.30 + .70 * smoothstep(.07, .30, c.g)); c.r += c.g * gold; c.g *= 1.0 - .10 * gold; // 低太阳：照亮的绿泛金，影子里的绿仍偏冷，明暗才有冷暖对比
      float l = dot(c, vec3(.2126, .7152, .0722));
      c = max(mix(vec3(l), c, 1.06), 0.0);
      c = c / (1.0 + max(max(c.r, max(c.g, c.b)) - .92, 0.0) * .55);                                              // 高光柔和收口，不死白
      c *= 1.0 + (grain(gl_FragCoord.xy * .5) - .5) * .022; vec2 q = vUv - .5; c *= 1.0 - dot(q, q) * .16;
      if (kmIn > .002) c = mix(c, kmGrade(raw * kmEye, texture2D(g, vUv).rgb, q), kmIn); // 镜头在镰仓的屏障里：换成写实那边的调子
      c = mix(c, uVeilCol, uVeil); gl_FragColor = vec4(c, 1.0);
      #include <colorspace_fragment>
    }`, { t: { value: target.texture }, g: { value: small[0].texture }, wbCross: light.wbCross, wbRain: light.wbRain, kmIn: km.kmIn, kmEye: km.kmEye, uGlow: { value: 0 }, uVeil: { value: 0 }, uVeilCol: { value: new THREE.Color('#F4F7EE') } });
  const run = (mat, to) => { quad.material = mat; gl.setRenderTarget(to); gl.render(scene, cam); };
  return {
    target, veil: last.uniforms.uVeil,
    setSize(w, h) { target.setSize(w, h); const a = Math.max(2, w >> 2), b = Math.max(2, h >> 2); small.forEach(s => s.setSize(a, b)); pick.uniforms.px.value.set(1 / w, 1 / h); },
    render(to = null) {
      const n = light.wbNight.value; last.uniforms.uGlow.value = n * .55; const auto = gl.shadowMap.autoUpdate; gl.shadowMap.autoUpdate = false;
      if (n > .01 || km.kmIn.value > .002) { pick.uniforms.t.value = target.texture; run(pick, small[0]); for (let i = 0; i < 2; i++) { blur.uniforms.t.value = small[0].texture; blur.uniforms.px.value.set((1 + i) / small[0].width, 0); run(blur, small[1]); blur.uniforms.t.value = small[1].texture; blur.uniforms.px.value.set(0, (1 + i) / small[0].height); run(blur, small[0]); } }
      run(last, to); gl.shadowMap.autoUpdate = auto;
    },
  };
}
