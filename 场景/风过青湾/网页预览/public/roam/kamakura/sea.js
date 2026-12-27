// 相模湾：远海、近岸的浪、冲上沙滩又退回去的水、湿沙、潮线上的杂物。
// 浪是算出来的：每 8.6 秒一道，按水深减速、变高、变陡，水太浅就翻白，到岸以后沿抛物线冲上去再退回来。
// 沙滩（kamakura.js 的地面材质）和海面用同一个 surf()，所以水退到哪，沙就从哪开始慢慢变干。
import * as THREE from 'three';
import { bind, litGLSL } from './look.js';
import { O, land, drawn, noise, way, MID_U } from './place.js';

export const SURF = { u0: -996, u1: 214, v0: 47, v1: 108 }, LINE = 61.4; // 浪区；平均水边线的 v
// surf(p, t)：h 浪高，w 冲上岸的水有多厚（负数是没有水），foam 新沫，old 旧沫，film 退水后沙面上还亮着几成，wet 沙湿不湿，lip 浪峰薄壁，edge 离水边前沿多远
export const surfGLSL = `
  struct Surf { float h, w, foam, old, film, wet, lip, edge, rush; };
  float kmH1(float i, float k) { vec3 q = fract(vec3(mod(i, 1021.0), mod(k, 337.0), mod(i, 1021.0) + mod(k, 337.0) * 1.7) * vec3(.1031, .11369, .13787)); q += dot(q, q.yzx + 19.19); return fract((q.x + q.y) * q.z); }
  float kmN1(float x, float k) { float i = floor(x), f = x - i; f = f * f * (3.0 - 2.0 * f); return mix(kmH1(i, k), kmH1(i + 1.0, k), f); } // 只沿岸变化的量用一维噪声，便宜四倍
  float kmF3(vec3 p) { return (kmN(p) * .5 + kmN(p * 2.03 + 11.7) * .28 + kmN(p * 4.12 + 34.0) * .16) / .94; }
  float kmOff(float u) { return kmWayAt(u, 1).x - ${LINE.toFixed(1)}; } // 浪区跟着水边线往海里挪多少
  float kmShoreX(vec2 p) { return kmWayAt(p.x, 1).x + (kmN1(p.x * .021, 3.1) - .5) * 5.0 + (kmN1(p.x * .085, 7.7) - .5) * 1.8 - p.y; } // 往岸上为正
  Surf kmSurf(vec2 p, float t) {
    Surf s; s.h = 0.0; s.w = -1.0; s.foam = 0.0; s.old = 0.0; s.film = 0.0; s.wet = 0.0; s.lip = 0.0; s.edge = 99.0; s.rush = 0.0; float x = kmShoreX(p), out_ = -x, P = 8.6, k0 = floor(t / P);
    float ta = (6.78 - sqrt(max(out_, 0.0))) / .3836; // 浪峰走到这里要几秒
    for (int i = 0; i < 4; i++) {
      float k = k0 - float(i), r = kmN1(p.x * .030, (k * 3.7) * 3.17 + (1.0) * 7.3), tau = t - k * P - 4.4 * kmN1(p.x * .021, (k * 5.1) * 3.17 + (4.0) * 7.3) - 1.1 * kmN1(p.x * .085, (k * 2.3) * 3.17 + (5.0) * 7.3), A = .26 + 1.05 * smoothstep(.22, .80, r) * (.75 + .5 * kmN1(p.x * .11, (k * 6.1) * 3.17 + (3.0) * 7.3));
      float sc = 6.78 - .3836 * tau; if (tau < 0.0) continue;
      if (sc > 0.0 && out_ > -2.0) { // 还在水里
        float c = sc * sc, dep = .058 * c + .12, big = .74 * A * smoothstep(46.0, 30.0, c), H = min(big * (1.0 + .5 * smoothstep(34.0, 14.0, c)), .80 * dep), brk = smoothstep(.74, .98, big * 1.5 / dep), q = out_ - c, wf = mix(2.6, .62, smoothstep(30.0, 13.0, c)) + brk * .35, wb = 2.3 + c * .07;
        float e = q > 0.0 ? exp(-q * q / (wb * wb)) : exp(-q * q / (wf * wf)); s.h += H * e; s.lip = max(s.lip, (1.0 - brk) * smoothstep(.55, .95, e) * smoothstep(.30, .62, H) * step(-.9, q));
        float jag = (kmN1(p.x * .9, (k) * 3.17 + (t * .8) * 7.3) - .5) * 1.1 + (kmN1(p.x * 3.1, (k) * 3.17 + (t * 1.6) * 7.3) - .5) * .5, roll = smoothstep(-1.25, -.35, q + jag * .6) * smoothstep(3.1 + jag, -.2, q); s.foam = max(s.foam, brk * roll * smoothstep(-.2, .5, out_));
      }
      float a = tau - ta, sb = .74 * A * 1.5 / .8 / .058; if (a > 0.0 && out_ > 0.0) s.old = max(s.old, smoothstep(sb * 1.12, sb * .8, out_) * exp(-a / 4.6)); // 浪走过以后留下的花
      float w = tau - 17.67; if (w > 0.0) { // 冲上来、退回去
        float R = (2.6 + 6.2 * kmN1(p.x * .060, (k * 2.9) * 3.17 + (8.0) * 7.3)) * (.72 + .5 * kmN1(p.x * .33, (k * 4.1) * 3.17 + (2.0) * 7.3)) * (.6 + .5 * A) + 1.15 * (kmN1(p.x * .95, (k) * 3.17 + (6.0) * 7.3) - .5) + .42 * (kmN1(p.x * 2.9, (k) * 3.17 + (9.0) * 7.3) - .5) + .14 * (kmN1(p.x * 8.0, (k) * 3.17 + (2.0) * 7.3) - .5), D = 6.4, z = clamp(w / D, 0.0, 1.0), up = 1.0 - (1.0 - 2.0 * z) * (1.0 - 2.0 * z), X = R * up, e = X - x; bool rise = z < .5;
        if (w < D && e > 0.0 && x > -3.0) { float th = (rise ? .015 + .10 * smoothstep(0.0, 2.2, e) : .008 + .05 * smoothstep(0.0, 3.0, e) * (1.0 - z)); s.w = max(s.w, th); s.edge = min(s.edge, e); s.rush = max(s.rush, rise ? 1.0 : 1.0 - (z - .5) * 2.0);
          float band = pow(smoothstep(rise ? mix(1.5, .55, z * 2.0) * (.45 + 1.1 * kmN1(p.x * .55, (k) * 3.17 + (3.0) * 7.3)) : .20, .0, e), .8); s.foam = max(s.foam, band * (rise ? 1.0 : 1.0 - smoothstep(.5, .72, z))); s.old = max(s.old, (rise ? .82 : mix(.72, .12, (z - .5) * 2.0)) * smoothstep(-3.0, .5, x) * smoothstep(6.5, .3, e)); }
        if (x < R && x > -1.0) { float gone = w - D * .5 * (1.0 + sqrt(max(1.0 - max(x, 0.0) / max(R, .01), 0.0))); if (gone > 0.0) { s.film = max(s.film, exp(-gone / 2.6)); s.wet = max(s.wet, exp(-gone / 26.0)); } else s.film = 1.0; }
        s.foam = max(s.foam, (1.0 - smoothstep(.0, .075, abs(x - R * .985))) * step(.5, z) * exp(-max(w - D * .5, 0.0) / 3.2) * .62); // 最远处留一道沫线
      }
    }
    s.wet = max(s.wet, smoothstep(9.5, 5.0, x)); if (x < 0.0) s.wet = 1.0; return s;
  }
  vec2 kmCell(vec2 p) { vec2 i = floor(p), f = p - i; float a = 9.0, b = 9.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(float(x), float(y)); vec3 h = vec3(i + g, 1.0); vec2 o = g + vec2(kmH(h), kmH(h + 7.3)) - f; float d = dot(o, o); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return sqrt(vec2(a, b)); }
  // 泡沫的花纹：新沫蓬松、有厚薄和泡泡眼，旧沫被扯成断断续续的网
  float kmFroth(vec2 p, float fresh, float old, float d, out float bump) {
    vec2 w1 = vec2(kmN(vec3(p * .55, 1.0)), kmN(vec3(p * .55, 5.0))) - .5, w2 = vec2(kmN(vec3(p * 2.1, 2.0)), kmN(vec3(p * 2.1, 6.0))) - .5, w3 = vec2(kmN(vec3(p * 6.0, 3.0)), kmN(vec3(p * 6.0, 7.0))) - .5, q = p + w1 * 1.05 + w2 * .42 + w3 * .16; float puff = kmF3(vec3(p * 1.6, 2.0)), thick = kmN(vec3(p * .75, 9.0));
    vec2 a = kmCell(q * vec2(.95, 1.25)), b = kmCell(q * 3.1 + 3.0); float web = max(1.0 - smoothstep(.0, mix(.10, .46, thick), a.y - a.x), (1.0 - smoothstep(.0, mix(.12, .42, puff), b.y - b.x)) * .85), torn = smoothstep(.30, .62, kmF3(vec3(p * .62 + 7.0, 1.0)) * .8 + old * .34);
    float m1 = smoothstep(1.02 - fresh * 1.02, 1.30 - fresh * .92, puff * .8 + .40), m2 = smoothstep(.98 - old * .72, 1.34 - old * .62, web * .80 + puff * .36) * torn * step(.02, old), nr = 1.0 - smoothstep(5.0, 16.0, d), eye_ = 1.0, small = .5; float mid = 1.0 - smoothstep(18.0, 48.0, d);
    if (mid > .0) { vec2 c = kmCell(q * 5.2), e = nr > .0 ? kmCell(q * 21.0) : vec2(.5, .9); eye_ = mix(1.0, smoothstep(.10, .30, c.x + (kmN(vec3(p * 4.0, 8.0)) - .35) * .5), nr * .75 * (1.0 - fresh * .45)); small = mix(.5, smoothstep(.02, .34, e.y - e.x) * .5 + smoothstep(.0, .5, c.y - c.x) * .5, mid); }
    bump = clamp(puff * .62 + kmN(vec3(p * 4.7, 4.0)) * .28 + (small - .5) * .52, 0.0, 1.0); return clamp(max(m1, m2 * .92), 0.0, 1.0) * eye_; }
`;

const WAV = `
  float wav(vec2 p, float t) { return kmN(vec3(p * vec2(.30, .85) + vec2(t * .10, -t * .42), t * .16)) * .55 + kmN(vec3(p * vec2(1.0, 2.1) - vec2(t * .2, t * .7), t * .3)) * .30 + kmN(vec3(p * vec2(3.1, 5.2) + vec2(t * .5, -t), t * .6)) * .15; }`;

export function createSea({ gl, root, placed, NO_MIRROR }) {
  const B = { x0: -1006, y0: 10, nx: 1230, ny: 120, w: 1230, h: 145 }, tex = new THREE.DataTexture(Float32Array.from({ length: B.nx * B.ny }, (_, i) => drawn(B.x0 + i % B.nx * B.w / (B.nx - 1), B.y0 + Math.floor(i / B.nx) * B.h / (B.ny - 1))), B.nx, B.ny, THREE.RedFormat, THREE.FloatType);
  tex.minFilter = tex.magFilter = gl.extensions.has('OES_texture_float_linear') ? THREE.LinearFilter : THREE.NearestFilter; tex.needsUpdate = true;
  const own = { hTex: { value: tex }, hBox: { value: new THREE.Vector4(B.x0, B.y0, B.w, B.h) } }, rect = `vec4(${SURF.u0}.0, ${SURF.v0}.0, ${SURF.u1}.0, ${SURF.v1}.0)`;
  const body = near => litGLSL + surfGLSL + WAV + `varying vec3 vP, vL; uniform sampler2D hTex; uniform vec4 hBox; ${near ? 'varying vec4 vS; varying vec2 vG;' : ''}
    void main() {
      vec3 l = vL, V = normalize(cameraPosition - vP); float d = distance(cameraPosition, vP), t = wbTime; vec2 p = l.xy; vec4 rc = ${rect};
      ${near ? '' : 'vec2 ps = vec2(p.x, p.y - kmOff(p.x)); if (all(greaterThan(ps, rc.xy)) && all(lessThan(ps, rc.zw))) discard;'} if (kmIn < .02 && length(p - vec2(${MID_U.toFixed(1)}, 0.0)) > 1230.0) discard; /* 再往外是原来那片海 */
      float inn = max(step(kmShell(l), 0.0), kmIn), e = .05 + d * .0022, far = smoothstep(60.0, 900.0, d);
      float h0 = wav(p, t), hx = wav(p + vec2(e, 0.0), t), hy = wav(p + vec2(0.0, e), t); vec2 s = vec2(hx - h0, hy - h0) / e * mix(.34, .10, far);
      vec2 uv = (p - hBox.xy) / hBox.zw; float dep = all(greaterThan(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0))) ? -10.1 - texture2D(hTex, uv).r : max(p.y - 62.0, 1.0) * .05, foam = 0.0, old = 0.0, lip = 0.0, sheet = 0.0, bump = 0.0, mask = 0.0, rush = 0.0, a = 1.0; vec2 g = vec2(0.0);
      ${near ? `Surf w = kmSurf(p, t); float fade = vG.x; foam = w.foam * fade; old = w.old * fade; lip = w.lip * fade; rush = w.rush; dep = vS.x; sheet = 1.0 - smoothstep(.02, .22, dep); if (kmShoreX(p) > 0.0 && w.w < 0.0 && dep < .035) discard; if (dep < -.03) discard;
        s = s * mix(1.0, .16, sheet) + vS.yz; if (foam + old > .02) mask = kmFroth(p + vec2(0.0, -t * .12 * (1.0 - sheet)), foam, old, d, bump);
        if (kmShoreX(p) > -.5) a = w.w < 0.0 ? smoothstep(.035, .07, dep) : max(smoothstep(.0, .06, w.edge), smoothstep(.06, .12, dep));` : 'if (dep < -.12) discard;'}
      vec3 n = normalize(vec3(-(s.x * kmUX + s.y * kmUY), 1.0)); float nv = max(dot(n, V), 0.0), F = .02 + .98 * pow(1.0 - nv, 5.0); F = mix(F, min(F, .62), far);
      vec3 sky = kmMirror(reflect(-V, n)), day = kmAmb * .9 + kmSun * .35, c = mix(vec3(.014, .078, .100), vec3(.010, .040, .085), smoothstep(1.0, 9.0, dep)) * (day * 2.6 + .02);
      ${near ? `float vis = wbSunVis(vP, n), thru = max(dep, 0.0) / max(V.z, .25) + max(dep, 0.0); vec3 bed = vec3(.092, .078, .064) * (.85 + .3 * kmN(vec3(p * 3.0, 1.0))) * (kmAmb + kmSun * max(wbSunDir.z, 0.0) * vis) * exp(-max(dep, 0.0) * vec3(.9, .35, .30)); c = mix(c * vec3(1.0, 1.25, 1.12), bed, exp(-thru * vec3(1.5, .95, 1.0))); // 浅处看得见底
        c += vec3(.030, .135, .105) * lip * (kmAmb * 1.2 + kmSun * (.25 + .9 * pow(max(dot(-V, wbSunDir), 0.0), 2.0)) * vis);` : ''} // 浪峰薄的地方透出绿
      c = mix(c, sky * mix(vec3(.55, .76, .92), vec3(.94), 1.0 - smoothstep(0.0, .5, wbNight)), F * (1.0 - .35 * mask)); float wind = kmF3(vec3(p * vec2(.006, .035), t * .01)); c *= mix(.86 + .30 * wind, 1.0, sheet); c += kmSun * pow(max(dot(reflect(-V, n), wbSunDir), 0.0), 180.0) * 1.6 * (1.0 - kmGrey);
      c += kmLamp * vec3(1.0, .72, .42) * .10 * pow(max(1.0 - abs(p.x - 21.0) / 26.0, 0.0), 2.0) * F * smoothstep(120.0, 20.0, p.y);
      ${near ? `if (mask > .001) { vec3 fn = normalize(vec3(n.xy + vec2(dFdx(bump), dFdy(bump)) * -.6 / max(fwidth(p.x) + fwidth(p.y), .004) * .05, n.z)); float up = max(dot(fn, wbSunDir), 0.0); float lit = smoothstep(.12, .85, bump); vec3 fc = vec3(.74, .76, .78) * (kmAmb * (.55 + .70 * lit) + kmSun * vis * (up * .74 + .14) * (.40 + .80 * lit)) + vec3(.8, .6, .4) * kmLamp * .02; c = mix(c, fc, mask * mix(.72, .97, foam)); }` : `float cap = far < 1.0 ? smoothstep(.66, .80, kmN(vec3(p * vec2(.05, .16) + vec2(0.0, -t * .35), t * .05))) : 0.0; if (cap > 0.0) cap *= smoothstep(.55, .75, kmF(vec3(p * vec2(.5, 1.3), t * .2))) * (.25 + wbRain.y) * (1.0 - far); c = mix(c, vec3(.8) * day, cap * .7);`} // 远处偶尔几朵白头浪
      if (wbRain.y > .01) c += wbDrops(vP.xy, d).z * .10 * day; c = kmAir(c, vP);
      if (inn < .999) { // 屏障外：色块分明的手绘水。镜头在里面时整片海都用写实的，海面才不会在屏障上断开
        float q = floor(mix(h0, kmN(vec3(p * vec2(.02, .09), t * .05)), far) * 6.0 + .5) / 6.0, g2 = pow(1.0 - max(V.z, 0.0), 2.4); vec3 body = mix(vec3(.075, .33, .40), vec3(.045, .20, .33), smoothstep(2.0, 12.0, dep)) * wbMoodMul(.72), refl = mix(mix(wbSkyLow, wbSkyMid, .55), wbSkyMid, q);
        vec3 o = mix(body * (.88 + .28 * q), refl, clamp(.22 + g2 * .62, 0.0, .92)); o = mix(o, vec3(.95) * wbMoodMul(.9), step(.5, mask) * .85 + smoothstep(.80, .83, h0) * .35 * (1.0 - far)); c = mix(wbHaze(o, vP, cameraPosition), c, inn); }
      gl_FragColor = vec4(c, a);
    }`;
  const N = 96, M = 90, P = [], I = []; for (let j = 0; j <= M; j++) for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, r = 9 * Math.exp(j / M * 7.55) - 9; P.push(MID_U + Math.cos(a) * r, 40 + Math.sin(a) * r, -O.z + .10); if (i && j) { const o = j * (N + 1) + i; I.push(o - N - 2, o - N - 1, o, o - N - 2, o, o - 1); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
  const sea = placed(new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '相模湾', side: THREE.DoubleSide, uniforms: bind({ ...own }), vertexShader: 'varying vec3 vP, vL; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vL = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: body(false) }))); sea.name = '相模湾'; sea.renderOrder = 3;

  // 浪区：细格子，顶点真的涌起来。分段，看不见的不画
  const vs = []; for (let v = SURF.v0; v < SURF.v1;) { vs.push(v); v += v < 60 ? .34 : v < 82 ? .30 : v < 95 ? .5 : 1.0; } vs.push(SURF.v1);
  const mat = new THREE.ShaderMaterial({ name: '浪', transparent: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 4, uniforms: bind({ ...own }), // 反向深度：正的偏移是朝镜头这边
    vertexShader: litGLSL + surfGLSL + `varying vec3 vP, vL; varying vec4 vS; varying vec2 vG; uniform sampler2D hTex; uniform vec4 hBox;
      float top(vec2 p, out float dep, out float fade) { vec4 rc = ${rect}; Surf s = kmSurf(p, wbTime); float g = texture2D(hTex, (p - hBox.xy) / hBox.zw).r; fade = smoothstep(0.0, 14.0, min(p.x - rc.x, rc.z - p.x)) * smoothstep(rc.w, rc.w - 9.0, p.y - kmOff(p.x)); float rough = s.foam * (kmN(vec3(p * 2.1, wbTime * 1.7)) * .24 + kmN(vec3(p * 5.0, wbTime * 2.3)) * .10) * smoothstep(-1.0, -4.0, kmShoreX(p)); float z = -10.1 + (s.h + rough) * fade; if (s.w > 0.0) z = max(z, g + s.w * fade + .012); dep = z - g; return z; }
      void main() { vec2 p = position.xy; p.y += kmOff(p.x); float dep, fade, q0, q1, z = top(p, dep, fade), e = .22, zx = top(p + vec2(e * 2.0, 0.0), q0, q1), zy = top(p + vec2(0.0, e), q0, q1); vS = vec4(dep, (zx - z) / (e * 2.0), (zy - z) / e, 0.0); vG = vec2(fade, 0.0); vL = vec3(p, z); vec4 w = modelMatrix * vec4(vL, 1.0); vP = w.xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(vL, 1.0); }`, fragmentShader: body(true) });
  const surf = placed(new THREE.Group()); surf.name = '浪区/镰仓'; const step = 57;
  // 每段四档疏密：越远，沿岸方向隔几列取一列；朝岸的行一行不少，相邻两段档位不同时接缝上的点仍一一对得上，不会裂开。顶点要算三遍浪，几百米外照细格子画是最费的一项
  const LOD = [[90, 1], [180, 2], [340, 4], [Infinity, 12]], waves = [];
  for (let u0 = SURF.u0; u0 < SURF.u1; u0 += step) { const u1 = Math.min(u0 + step, SURF.u1), n = Math.round((u1 - u0) / .95), Q = []; for (let j = 0; j < vs.length; j++) for (let i = 0; i <= n; i++) Q.push(u0 + (u1 - u0) * i / n, vs[j], -10.1);
    const at = LOD.map(([, k]) => { const J = [], cols = []; for (let i = 0; i < n; i += k) cols.push(i); cols.push(n); for (let j = 1; j < vs.length; j++) for (let c = 1; c < cols.length; c++) { const o = j * (n + 1), a = cols[c - 1], b = cols[c]; J.push(o - n - 1 + a, o - n - 1 + b, o + b, o - n - 1 + a, o + b, o + a); } return new THREE.BufferAttribute(new Uint16Array(J), 1); });
    const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(Q, 3)); q.setIndex(at[0]); q.boundingSphere = new THREE.Sphere(new THREE.Vector3((u0 + u1) / 2, (SURF.v0 + SURF.v1) / 2 + way((u0 + u1) / 2).shore - LINE, -9.6), Math.hypot(step / 2, (SURF.v1 - SURF.v0) / 2) + 8); const m = new THREE.Mesh(q, mat); m.name = '浪'; m.renderOrder = 4; m.layers.set(NO_MIRROR); surf.add(m); waves.push({ m, at, u0, u1, v: way((u0 + u1) / 2).shore, k: 0 }); }
  sea.frustumCulled = false; sea.layers.set(NO_MIRROR); root.add(sea, surf);

  // 潮线上的杂物：小石子、碎贝壳、一缕缕海藻、枯枝
  let k = 11; const rnd = () => (k = k * 16807 % 2147483647) / 2147483647, stone = new THREE.IcosahedronGeometry(1, 2), pos = stone.attributes.position; for (let i = 0; i < pos.count; i++) { const s = .78 + .44 * noise(pos.getX(i) * 1.7 + 3, pos.getY(i) * 1.7 + pos.getZ(i) * 2.3); pos.setXYZ(i, pos.getX(i) * s, pos.getY(i) * s * .8, pos.getZ(i) * s * .55); } stone.computeVertexNormals();
  const strand = []; for (let i = 0; i < 26; i++) { const w = [], L = .08 + rnd() * .16, a = rnd() * 6.28, b = (rnd() - .5) * 3, ox = (rnd() - .5) * .26, oy = (rnd() - .5) * .12; for (let j = 0; j <= 7; j++) { const t = j / 7; w.push(new THREE.Vector3(ox + Math.cos(a + b * t) * L * t, oy + Math.sin(a + b * t) * L * t, .008 + .016 * Math.sin(t * 9 + i) ** 2)); } strand.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(w), 9, .0035 + rnd() * .004, 4)); }
  const weed = join(strand), stick = join([0, 1, 2].map(i => new THREE.TubeGeometry(new THREE.CatmullRomCurve3([0, .3, .6, 1].map(t => new THREE.Vector3((t - .5) * (i ? .22 : .6) + (i ? .12 * i - .15 : 0), (i ? (t * .16 * (i - 1.5) * 2) : .03 * Math.sin(t * 5)), .012 + (i ? .03 * t : 0)))), 8, i ? .005 : .010, 5)));
  const bits = [[stone, 1300, () => .012 + rnd() ** 4 * .075, () => [.06 + rnd() * .10, .055 + rnd() * .09, .05 + rnd() * .085], 14], [stone, 460, () => .008 + rnd() * .012, () => [.55, .50, .44], 9], [weed, 380, () => .7 + rnd() * 1.5, () => [.030, .028, .012].map(c => c * (.7 + rnd() * .9)), 3], [stick, 200, () => .5 + rnd() * 1.3, () => [.16, .125, .09].map(c => c * (.6 + rnd() * .8)), 5]];
  const mb = new THREE.ShaderMaterial({ name: '沙滩杂物', uniforms: bind({}), vertexShader: 'varying vec3 vP, vN, vC; void main() { vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.0); vP = w.xyz; vN = mat3(modelMatrix) * mat3(instanceMatrix) * normal; vC = instanceColor; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: litGLSL + 'varying vec3 vP, vN, vC; void main() { vec3 l = kmLocal(vP); if (kmShell(l) > 0.0) discard; vec3 N = normalize(vN); gl_FragColor = vec4(kmAir(kmShade(vC * (.8 + .4 * kmN(l * 60.0)), N, vP, l, .55 + .45 * N.z, vec3(0.0), .22, .6, 1.0), vP), 1.0); }' });
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e3 = new THREE.Euler(), col = new THREE.Color(); const litter = []; for (const [geo, n, size, color, spread] of bits) { const cells = new Map(); for (let i = 0; i < n; i++) { const u = rnd() < .3 ? -75 + rnd() * 160 : -850 + rnd() * 780, v = way(u).shore - 8.6 - (rnd() + rnd() - 1) * spread * .5 - rnd() ** 3 * spread, s = size(), c = Math.floor(u / 40); if (!cells.has(c)) cells.set(c, []); cells.get(c).push([m4.compose(new THREE.Vector3(u, v, drawn(u, v) + .002), q4.setFromEuler(e3.set(0, 0, rnd() * 6.28)), new THREE.Vector3(s, s, s)).clone(), color()]); }
    for (const [c, l] of cells) { const m = new THREE.InstancedMesh(geo, mb, l.length); l.forEach(([t, k], i) => { m.setMatrixAt(i, t); m.setColorAt(i, col.setRGB(...k)); }); m.computeBoundingSphere(); m.name = '沙滩杂物'; m.castShadow = true; m.layers.set(NO_MIRROR); surf.add(m); litter.push(m); } } // 四十米一堆：走到跟前才画，几厘米的石子过了百米不到两个像素
  // u、v 是镜头的位置，zoom 是镜头拉近的倍数
  const update = (u, v, zoom = 1) => {
    for (const w of waves) { const d = Math.hypot(Math.max(w.u0 - u, u - w.u1, 0), Math.max(Math.abs(v - w.v) - 24, 0)) / zoom, k = LOD.findIndex(l => d < l[0]); if (k !== w.k) { w.k = k; w.m.geometry.setIndex(w.at[k]); } }
    for (const m of litter) { const S = m.boundingSphere, d = Math.max(Math.hypot(S.center.x - u, S.center.y - v) - S.radius, 0) / zoom; m.visible = d < 100; m.castShadow = d < 30; }
  };
  return { sea, surf, update };
}
function join(list) { const P = [], N = [], I = []; let o = 0; for (const g of list) { P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); for (const i of g.index.array) I.push(i + o); o += g.attributes.position.count; } const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); q.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); q.setIndex(I); return q; }

// 沙：干沙被踩得坑坑洼洼，湿沙发暗、映着天，表面有退水划出的细纹。kamakura.js 的地面材质里调用
export const sandGLSL = surfGLSL + `
  float kmSand(vec3 l, float d, inout vec3 c, out float shine, out float froth) {
    float x = kmShoreX(l.xy); Surf s; if (x < 12.0) s = kmSurf(l.xy, wbTime); else { s.w = -1.0; s.foam = s.film = s.wet = 0.0; } float dry = smoothstep(7.5, 13.0, x + (kmN(vec3(l.xy * .22, 3.0)) - .5) * 5.0), h = 0.0, b; vec2 q = l.xy;
    float m = kmN(vec3(q * .16, 1.0)) * .5 + kmN(vec3(q * .9, 2.0)) * .5; c = mix(vec3(.128, .112, .096), vec3(.205, .178, .148), m) * mix(1.0, 1.10, dry);
    float crisp = dry * (1.0 - smoothstep(26.0, 60.0, d)); if (crisp > .01) { // 脚印坑：六十米外看不见，不算
      vec2 qw = q + .30 * vec2(kmN(vec3(q * 1.7, 21.0)), kmN(vec3(q * 1.7, 25.0))), a = kmCell(qw * vec2(1.75, 1.45)), a2 = kmCell(qw.yx * vec2(.92, 1.10) + 9.0); float walk = smoothstep(.42, .68, kmN(vec3(q * .33, 14.0)) * .7 + kmN(vec3(q * 1.3, 4.0)) * .3), pit = smoothstep(.34, .06, a.x) * walk + smoothstep(.30, .04, a2.x) * smoothstep(.35, .6, kmN(vec3(q * .5, 31.0))) * .9, rim = smoothstep(.24, .36, a.x) * smoothstep(.52, .36, a.x) * walk;
      h = crisp * (-pit * .030 + rim * .010 + (kmN(vec3(q * 3.1, 1.0)) - .5) * .026 + (kmN(vec3(q * .8, 17.0)) - .5) * .06); c *= 1.0 - crisp * pit * .30; }
    float nr = 1.0 - smoothstep(1.6, 6.5, d); if (nr > .0) { float g = kmN(vec3(q * 95.0, 1.0)), g2 = kmN(vec3(q * 210.0, 2.0)); c *= mix(1.0, .84 + .20 * g + .14 * g2, nr); c = mix(c, vec3(.42, .39, .35), step(.955, g2) * step(.5, g) * nr * .55); h += (g * .0005 + g2 * .0002) * nr; }
    if (x > 14.0) { shine = 0.0; froth = 0.0; return h; } float rill = kmN(vec3(q.x * 1.3 + kmN(vec3(q * .8, 6.0)) * 2.0, q.y * .28, 5.0)); h += (1.0 - dry) * (rill * .010 + kmN(vec3(q * vec2(9.0, 3.0), 7.0)) * .0016);
    float wet = max(s.wet, 0.0) * (1.0 - dry); c *= mix(1.0, .46, wet); shine = max(wet * (.12 + .10 * rill), max(s.film, 0.0) * (1.0 - dry * .7) * (.55 + .45 * smoothstep(.30, .62, rill + s.film * .25))); froth = 0.0; float res = s.foam * step(s.w, 0.0); if (res > .02) froth = kmFroth(q * 1.6, res, res * .6, d, b); return h;
  }
`;
