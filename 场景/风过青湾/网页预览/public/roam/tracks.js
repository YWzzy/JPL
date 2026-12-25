import * as THREE from 'three';
import { light } from './light.js';

// 脚印和车辙：把每一脚、每一段轮印画进两张跟着人走的图（x 压深、y 边上拱起、z 沾的湿泥），地面材质读图凹下去。
// 图按世界坐标折叠，人走动时不用搬动像素，只把新进来的一条擦干净。雪天新雪会把旧印子慢慢填平。
const MAPS = { near: { px: 2048, span: 28 }, far: { px: 2048, span: 224 } }, TILES = 32, CELL = 256, MAX = 640;
// 印子的样式：在图集里的格子（列, 行），实际宽、长（米），多深
export const SOLES = { boot: [0, 0, .135, .285, 1], shoe: [1, 0, .105, .28, .82], geta: [2, 0, .105, .24, .95], kid: [3, 0, .08, .19, .72], bare: [0, 1, .10, .235, .7], hoof: [1, 1, .065, .075, .85], paw: [2, 1, .06, .07, .6], bird: [3, 1, .05, .06, .35], tyre: [0, 2, .19, 0, .9], cycle: [1, 2, .055, 0, .7], bus: [0, 2, .30, 0, 1], body: [2, 2, .7, .7, .8], monkey: [3, 2, .08, .12, .6], horse: [0, 3, .125, .135, 1] };

function atlas() {
  const W = CELL * 4, make = () => { const c = document.createElement('canvas'); c.width = c.height = W; const x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = '#000'; x.fillRect(0, 0, W, W); x.fillStyle = x.strokeStyle = '#fff'; x.lineCap = x.lineJoin = 'round'; return x; }, S = make(), T = make();
  // 每格 -1…1 的坐标：y 朝前，留一圈边给拱起的雪
  const cell = (i, j, fn) => { for (const [x, k] of [[S, 0], [T, 1]]) { x.save(); x.beginPath(); x.rect(i * CELL, j * CELL, CELL, CELL); x.clip(); x.translate((i + .5) * CELL, (j + .5) * CELL); x.scale(CELL * .5, -CELL * .5); fn(x, k); x.restore(); } };
  const path = (x, p) => { x.beginPath(); p.forEach((q, i) => i ? x.bezierCurveTo(...q) : x.moveTo(...q)); x.closePath(); };
  const sole = (x, w = 1) => path(x, [[-.06 * w, .80], [.34 * w, .84, .52 * w, .52, .46 * w, .18], [.42 * w, -.06, .30 * w, -.12, .32 * w, -.34], [.36 * w, -.62, .22 * w, -.80, 0, -.80], [-.24 * w, -.80, -.34 * w, -.62, -.30 * w, -.36], [-.26 * w, -.10, -.44 * w, .02, -.46 * w, .30], [-.48 * w, .62, -.32 * w, .78, -.06 * w, .80]]);
  cell(0, 0, (x, k) => { if (!k) { sole(x, 1.25); x.fill(); } else { x.save(); sole(x, 1.12); x.clip(); x.lineWidth = .075; for (let y = -.72; y < -.36; y += .135) { x.beginPath(); x.moveTo(-.5, y); x.lineTo(.5, y); x.stroke(); } for (let y = -.06; y < .82; y += .155) { x.beginPath(); x.moveTo(-.62, y - .10); x.lineTo(0, y + .05); x.lineTo(.62, y - .10); x.stroke(); } x.restore(); } });
  cell(1, 0, (x, k) => { if (!k) { sole(x, 1); x.fill(); } else { x.save(); sole(x, .9); x.clip(); x.lineWidth = .045; for (let y = -.8; y < .82; y += .095) if (y < -.30 || y > -.08) { x.beginPath(); for (let u = -.5; u <= .5; u += .05) x.lineTo(u, y + Math.sin(u * 22) * .022); x.stroke(); } x.restore(); } });
  cell(2, 0, (x, k) => { if (!k) { x.globalAlpha = .28; x.beginPath(); x.roundRect(-.44, -.8, .88, 1.6, .16); x.fill(); } else for (const y of [-.42, .28]) x.fillRect(-.42, y, .84, .15); });
  cell(3, 0, (x, k) => { if (!k) { sole(x, 1.05); x.fill(); } else for (const [a, b] of [[0, -.52], [-.14, .16], [.16, .22], [0, .48], [-.2, .5], [.2, .52]]) { x.beginPath(); x.arc(a, b, .10, 0, 7); x.fill(); } });
  cell(0, 1, (x, k) => { if (k) return; path(x, [[-.05, .42], [.30, .48, .46, .24, .36, .02], [.24, -.18, .24, -.30, .26, -.48], [.26, -.70, .14, -.80, 0, -.80], [-.16, -.80, -.26, -.68, -.24, -.46], [-.20, -.22, -.40, -.02, -.42, .16], [-.42, .36, -.26, .40, -.05, .42]]); x.fill(); for (const [a, b, r] of [[-.30, .60, .125], [-.08, .68, .088], [.10, .66, .078], [.25, .58, .07], [.37, .46, .06]]) { x.beginPath(); x.ellipse(a, b, r * .8, r, 0, 0, 7); x.fill(); } });
  cell(1, 1, (x, k) => { for (const s of [-1, 1]) { path(x, [[s * .07, .72], [s * .46, .60, s * .52, -.2, s * .40, -.62], [s * .30, -.76, s * .12, -.70, s * .09, -.5], [s * .04, 0, s * .03, .4, s * .07, .72]]); x.globalAlpha = k ? .6 : 1; x.fill(); } });
  cell(2, 1, (x, k) => { x.beginPath(); x.ellipse(0, -.24, .36, .30, 0, 0, 7); x.fill(); for (const [a, b] of [[-.42, .20], [-.16, .50], [.16, .50], [.42, .20]]) { x.beginPath(); x.ellipse(a, b, .13, .18, a * -.5, 0, 7); x.fill(); } });
  cell(3, 1, (x, k) => { x.lineWidth = .11; for (const [a, b] of [[-.42, .62], [0, .80], [.42, .62], [0, -.62]]) { x.beginPath(); x.moveTo(0, -.05); x.lineTo(a, b); x.stroke(); } });
  cell(0, 2, (x, k) => { if (!k) x.fillRect(-.74, -1, 1.48, 2); else { for (let y = -1.2; y < 1.2; y += .2) { x.lineWidth = .085; for (const s of [-1, 1]) { x.beginPath(); x.moveTo(s * .12, y); x.lineTo(s * .40, y + .10); x.lineTo(s * .70, y + .10); x.stroke(); } } x.lineWidth = .05; x.beginPath(); x.moveTo(0, -1); x.lineTo(0, 1); x.stroke(); } });
  cell(1, 2, (x, k) => { if (!k) x.fillRect(-.6, -1, 1.2, 2); else for (let y = -1; y < 1; y += .25) { x.fillRect(-.5, y, .4, .12); x.fillRect(.1, y + .12, .4, .12); } });
  cell(2, 2, (x, k) => { if (k) return; const g = x.createRadialGradient(0, 0, 0, 0, 0, .8); g.addColorStop(0, '#fff'); g.addColorStop(.6, '#bbb'); g.addColorStop(1, '#000'); x.fillStyle = g; x.beginPath(); x.arc(0, 0, .8, 0, 7); x.fill(); });
  cell(3, 2, (x, k) => { x.beginPath(); x.ellipse(0, -.2, .26, .5, 0, 0, 7); x.fill(); for (const [a, b] of [[-.42, .1], [-.24, .56], [-.05, .66], [.14, .62], [.30, .48]]) { x.beginPath(); x.ellipse(a, b, .08, .17, a * -.4, 0, 7); x.fill(); } });
  cell(0, 3, (x, k) => { x.lineWidth = k ? .16 : .34; x.beginPath(); x.moveTo(-.44, -.62); x.bezierCurveTo(-.72, .30, -.40, .70, 0, .70); x.bezierCurveTo(.40, .70, .72, .30, .44, -.62); x.stroke(); if (!k) { x.globalAlpha = .55; x.beginPath(); x.ellipse(0, .06, .42, .52, 0, 0, 7); x.fill(); x.globalAlpha = 1; path(x, [[0, .18], [.12, 0, .22, -.3, .24, -.56], [.1, -.62, -.1, -.62, -.24, -.56], [-.22, -.3, -.12, 0, 0, .18]]); x.fill(); } }); // 马蹄铁：一道弯，中间一块蹄叉
  const s = S.getImageData(0, 0, W, W).data, t = T.getImageData(0, 0, W, W).data, n = W * W, M = new Float32Array(n); for (let i = 0; i < n; i++) M[i] = s[i * 4] / 255;
  const blur = (src, r) => { let a = src; for (const [st, len] of [[1, W], [W, W]]) { const b = new Float32Array(n); for (let l = 0; l < len; l++) { const o = st === 1 ? l * W : l; let sum = 0; for (let k = -r; k <= r; k++) sum += a[o + Math.max(0, Math.min(W - 1, k)) * st]; for (let k = 0; k < W; k++) { b[o + k * st] = sum / (2 * r + 1); sum += a[o + Math.min(W - 1, k + r + 1) * st] - a[o + Math.max(0, k - r) * st]; } } a = b; } return a; };
  const soft = blur(M, 3), wide = blur(blur(M, 9), 9), out = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { out[i * 4] = Math.min(255, (soft[i] * .60 + soft[i] * t[i * 4] / 255 * .40) * 255); out[i * 4 + 1] = Math.max(0, Math.min(255, (wide[i] * 1.9 - soft[i] * 2.1) * 255)); out[i * 4 + 2] = Math.min(255, (soft[i] * .45 + t[i * 4] / 255 * soft[i] * .55) * 255); out[i * 4 + 3] = 255; }
  const tex = new THREE.DataTexture(out, W, W); tex.minFilter = THREE.LinearMipmapLinearFilter; tex.magFilter = THREE.LinearFilter; tex.generateMipmaps = true; tex.needsUpdate = true; return tex;
}

export function createTracks(ctx) {
  const { gl, hero, fx, terrain } = ctx, maps = {}, scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), A = new Float32Array(MAX * 4), B = new Float32Array(MAX * 4), C = new Float32Array(MAX * 4);
  for (const [k, m] of Object.entries(MAPS)) { const rt = new THREE.WebGLRenderTarget(m.px, m.px, { depthBuffer: false, generateMipmaps: false }); rt.texture.wrapS = rt.texture.wrapT = THREE.RepeatWrapping; rt.texture.name = '脚印图/' + k; maps[k] = { ...m, rt, at: null, queue: [] }; }
  light.wbTrkN.value = maps.near.rt.texture; light.wbTrkF.value = maps.far.rt.texture;
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const iA = new THREE.InstancedBufferAttribute(A, 4), iB = new THREE.InstancedBufferAttribute(B, 4), iC = new THREE.InstancedBufferAttribute(C, 4); for (const a of [iA, iB, iC]) a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', iA); g.setAttribute('iB', iB); g.setAttribute('iC', iC);
  const blend = { transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor };
  // iA：图上的位置、朝向；iB：半宽半长、图集里的格子；iC：深、拱起、湿泥、顺长方向取哪一段
  const stamp = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '印子', ...blend, blendEquation: THREE.MaxEquation, side: THREE.DoubleSide, uniforms: { tex: { value: atlas() } },
    vertexShader: 'attribute vec4 iA, iB, iC; varying vec2 vUv; varying vec3 vK; void main() { vec2 p = position.xy * iB.xy, e = vec2(iA.z, iA.w); vec2 q = iA.xy + vec2(p.y * e.x + p.x * e.y, p.y * e.y - p.x * e.x); vUv = (iB.zw + vec2(position.x * .5 + .5, iC.w < 0.0 ? .5 - position.y * .5 : mix(iC.w, iC.w + .24, position.y * .5 + .5))) / 4.0; vK = iC.xyz; gl_Position = vec4(q * 2.0 - 1.0, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tex; varying vec2 vUv; varying vec3 vK; void main() { gl_FragColor = vec4(texture2D(tex, vUv).rgb * vK, 1.0); }' })); stamp.frustumCulled = false;
  const wipe = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ name: '印子变浅', ...blend, blendEquation: THREE.ReverseSubtractEquation, uniforms: { k: { value: new THREE.Vector3() } }, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: 'uniform vec3 k; void main() { gl_FragColor = vec4(k, 0.0); }' })); wipe.frustumCulled = false; scene.add(wipe, stamp);
  const old = new THREE.Color();
  // 走动时把新进来的那几格擦掉
  const roll = (m, x, y) => {
    const T = m.span / TILES, cx = Math.floor(x / T), cy = Math.floor(y / T); if (m.at && m.at[0] === cx && m.at[1] === cy) return; const px = m.px / TILES, H = TILES / 2, rt = m.rt, clear = (i, j, w, h) => { rt.scissor.set(i * px, j * px, w * px, h * px); rt.scissorTest = true; gl.setRenderTarget(rt); gl.clear(true, false, false); };
    if (!m.at || Math.abs(cx - m.at[0]) >= TILES || Math.abs(cy - m.at[1]) >= TILES) clear(0, 0, TILES, TILES); else { const mod = v => ((v % TILES) + TILES) % TILES, sx = Math.sign(cx - m.at[0]), sy = Math.sign(cy - m.at[1]); for (let c = m.at[0]; c !== cx; c += sx) clear(mod(sx > 0 ? c + H : c - H - 1 + 0), 0, 1, TILES); for (let c = m.at[1]; c !== cy; c += sy) clear(0, mod(sy > 0 ? c + H : c - H - 1 + 0), TILES, 1); }
    rt.scissorTest = false; rt.scissor.set(0, 0, m.px, m.px); m.at = [cx, cy];
  };
  const put = (m, x, y, yaw, w, l, S, d, rim, wet, v) => { const c = Math.cos(yaw), s = Math.sin(yaw), r = Math.max(Math.abs(w), l) / m.span, u0 = x / m.span, v0 = y / m.span, u = u0 - Math.floor(u0), t = v0 - Math.floor(v0); for (const i of u < r ? [0, 1] : u > 1 - r ? [0, -1] : [0]) for (const j of t < r ? [0, 1] : t > 1 - r ? [0, -1] : [0]) if (m.queue.length < MAX) m.queue.push([u + i, t + j, c, s, w / 2 / m.span, l / 2 / m.span, S[0], S[1], d, rim, wet, v]); };
  // 一脚。side 1 左 -1 右；press 踩得多重（跑、跳更深）
  const step = (x, y, yaw, kind, side = 1, press = 1, wet = 0) => { const S = SOLES[kind] || SOLES.shoe, e = ctx.camera.position, dx = Math.abs(x - hero.pos.x), dy = Math.abs(y - hero.pos.y), m = 1.34; if (Math.max(dx, dy) < 13.6) put(maps.near, x, y, yaw, S[2] * m * side, S[3] * m, S, Math.min(1, S[4] * press), Math.min(1, S[4] * press), wet, -1); if (Math.max(dx, dy) < 108 && S[3] > .1) put(maps.far, x, y, yaw, .24, .36, SOLES.body, S[4] * .85, 0, wet * .6, -1); };
  // 一段轮印：从上一处到这一处
  const wheel = (o, i, x, y, kind, press = 1, wet = 0) => { const l = (o.trk ||= [])[i] ||= { x, y, s: 0 }, dx = x - l.x, dy = y - l.y, d = Math.hypot(dx, dy); if (d < .20) return; if (d < 3) { const S = SOLES[kind], yaw = Math.atan2(dy, dx), cx = (x + l.x) / 2, cy = (y + l.y) / 2, q = Math.max(Math.abs(cx - hero.pos.x), Math.abs(cy - hero.pos.y)); if (q < 13.6) { const n = Math.ceil(d / .32); for (let k = 0; k < n; k++) { l.s += d / n; put(maps.near, l.x + dx * (k + .5) / n, l.y + dy * (k + .5) / n, yaw, S[2] * 1.36, d / n + .03, S, S[4] * press, S[4] * press, wet, Math.floor(l.s / .3) % 4 * .19); } } if (q < 108) put(maps.far, cx, cy, yaw, Math.max(.30, S[2] * 1.5), d + .10, [0, 2], .8 * press, 0, wet * .7, .2); } l.x = x; l.y = y; };

  // —— 脚下是什么地 ——
  const hold = { asphalt: 1, stone: .92, gravel: .84, dirt: .86, soil: .80, grass: .12, deck: .96 }; // 各种地存得住多少水，和着色里给 wbWetLay 的数一致
  const soft = { pool: 0, snow: 1, dirt: .6, soil: .75, sand: .85, grass: .35, gravel: .4, stone: 0, asphalt: 0, deck: 0 }, f = terrain.fuji;
  const surface = (x, y, z, deck = false) => { const k = bare(x, y, z, deck); return ctx.weather.wet > .2 && hold[k] && ctx.weather.pooled(x, y, hold[k], deck) > .5 && ctx.weather.open(x, y, z) ? 'pool' : k; }; // pool：正踩在水洼里
  const bare = (x, y, z, deck) => {
    if (light.wbSnow.value.x > .3 && ctx.weather.open(x, y, z)) return 'snow'; if (deck) return 'deck';
    if (f?.inside(x, y)) { const r = ctx.town?.roads; if (r?.near(x, y, 0)) return 'asphalt'; if (r?.near(x, y, 3.1) && f.top(x, y) > f.height(x, y) + .1) return 'stone'; if (z < 2.7) return 'sand'; const k = ctx.town?.yards?.at(x, y); return k || (f.urban(x, y) > .5 ? 'gravel' : 'grass'); }
    return ctx.land.mask.at(x, y)[0] > .45 ? 'dirt' : z < 4.4 && terrain.green(x, y) < .06 ? 'sand' : 'grass';
  };
  // 主角的脚：踩过湿雪、泥土再走上硬地，会带出几步湿印子
  let carry = 0, on = 'grass'; fx.on('step', e => { if (hero.wade > .05) { carry = 1; return; } on = surface(e.pos.x, e.pos.y, e.pos.z, hero.deck); if (on === 'pool') { carry = 1; return; } const k = soft[on] ?? .3; step(e.pos.x, e.pos.y, e.yaw ?? hero.yaw, hero.sole || 'boot', e.side || 1, e.run ? 1 : .86, k > .3 ? 0 : carry); if (on === 'snow' || on === 'dirt' || on === 'soil') carry = Math.min(1, carry + .5); else if (k < .3) carry *= .84; if (on === 'snow') fx.emit('puff', { pos: e.pos, run: e.run, yaw: e.yaw ?? hero.yaw }); });
  fx.on('land', e => { const s = surface(e.pos.x, e.pos.y, e.pos.z, hero.deck); if (soft[s] > .3 && hero.wade < .05) { step(e.pos.x - Math.sin(hero.yaw) * .09, e.pos.y + Math.cos(hero.yaw) * .09, hero.yaw, 'boot', 1, 1); step(e.pos.x + Math.sin(hero.yaw) * .09, e.pos.y - Math.cos(hero.yaw) * .09, hero.yaw, 'boot', -1, 1); if (s === 'snow') fx.emit('puff', { pos: e.pos, run: true, yaw: hero.yaw, big: true }); } });

  let fade = 0, fadeF = 0;
  return {
    step, wheel, surface, soft, maps, get on() { return on; },
    // 走动的人和动物：每走一步长落一只脚。o 是它自己，moved 这一帧走了多少米
    walk(o, x, y, yaw, moved, kind, stride = .62, wide = .075) { if (Math.abs(x - hero.pos.x) > 100 || Math.abs(y - hero.pos.y) > 100) return; const k = o.trkStep ||= { d: Math.random() * stride, side: 1 }; if ((k.d += moved) < stride) return; k.d = 0; k.side = -k.side; step(x - Math.sin(yaw) * wide * k.side, y + Math.cos(yaw) * wide * k.side, yaw, kind, k.side, .85); },
    update(dt) {
      const p = hero.pos, prev = gl.getRenderTarget(), auto = gl.autoClear, alpha = gl.getClearAlpha(); gl.getClearColor(old); gl.autoClear = false; gl.setClearColor(0, 0); light.wbTrkAt.value.set(p.x, p.y, p.z, 1);
      // 多久填平：下雪时两分多钟；雪停了、干地上留得久
      const life = light.wbSnow.value.y > .3 ? 150 : light.wbSnow.value.x > .3 ? 900 : 260; let n = 0; fade += dt * 255 / life; if (fade >= 1) { n = Math.min(40, Math.floor(fade)); fade -= Math.floor(fade); }
      for (const m of [maps.near, maps.far]) {
        roll(m, p.x, p.y); if (n) { wipe.visible = true; stamp.visible = false; wipe.material.uniforms.k.value.set(n, n, n * 5).multiplyScalar(1 / 255); gl.setRenderTarget(m.rt); gl.render(scene, cam); }
        if (m.queue.length) { m.queue.forEach((q, i) => { A.set([q[0], q[1], q[2], q[3]], i * 4); B.set([q[4], q[5], q[6], q[7]], i * 4); C.set([q[8], q[9], q[10], q[11]], i * 4); }); for (const a of [iA, iB, iC]) { a.clearUpdateRanges(); a.addUpdateRange(0, m.queue.length * 4); a.needsUpdate = true; } g.instanceCount = m.queue.length; m.queue.length = 0; wipe.visible = false; stamp.visible = true; gl.setRenderTarget(m.rt); gl.render(scene, cam); }
      }
      gl.setRenderTarget(prev); gl.autoClear = auto; gl.setClearColor(old, alpha);
    },
  };
}
