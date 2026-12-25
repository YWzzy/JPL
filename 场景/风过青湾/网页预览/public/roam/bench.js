import * as THREE from 'three';
import { wind, updateCloudShade } from '../wind.js';
import { light, makeSun, setMood, stepMood, lightGLSL, bindLight } from './light.js';
import { paintMaterial } from './paint.js';
import { loadPack, buildPack } from './pack.js';
import { OrbitControls } from '../vendor/OrbitControls.js';

// 单件测试台：和正式场景同一套光、同一套材质。地址参数：
//   pack=名字[,名字]  摆出资产包        mod=roam 下的模块名  调用该模块导出的 bench(ctx)
//   eye=x,y,z look=x,y,z fov=40        mood=day|dawn|dusk|night     floor=0 不要地面     cols=1 画出碰撞盒和可站面
// 控制台：__bench.view([眼],[看],fov)、__bench.tick(秒)、__bench.ctx、__bench.stats()
const q = new URLSearchParams(location.search), vec = (k, d) => (q.get(k) || d).split(',').map(Number);
const err = m => { document.getElementById('err').textContent += m + '\n'; console.error(m); };
addEventListener('error', e => err(e.message)); addEventListener('unhandledrejection', e => err(String(e.reason && e.reason.message || e.reason)));

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
export const makeRenderer = () => {
  const gl = new THREE.WebGLRenderer({ antialias: true, reversedDepthBuffer: true, logarithmicDepthBuffer: true, powerPreference: 'high-performance', preserveDrawingBuffer: true });
  gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.NoToneMapping; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; return gl;
};
const gl = makeRenderer(); gl.setPixelRatio(Math.min(devicePixelRatio, 2)); document.body.prepend(gl.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(+(q.get('fov') || 40), 1, .05, 20000); camera.up.set(0, 0, 1);
camera.position.set(...vec('eye', '8,-14,5')); const orbit = new OrbitControls(camera, gl.domElement); orbit.target.set(...vec('look', '0,0,1.5')); orbit.update();
const sun = makeSun(scene, { near: +(q.get('near') || 14), far: 60 });

// 天空：简单渐变底，正式天空由 sky 模块提供
const dome = new THREE.Mesh(new THREE.SphereGeometry(9000, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: bindLight({}),
  vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform vec3 wbSkyTop, wbSkyMid, wbSkyLow; varying vec3 vD; void main(){ float h = normalize(vD).z; gl_FragColor = vec4(mix(mix(wbSkyLow, wbSkyMid, smoothstep(0.0, .28, h)), wbSkyTop, smoothstep(.22, .85, h)), 1.0);
    #include <colorspace_fragment>
  }` })); dome.frustumCulled = false; dome.name = '天空底'; scene.add(dome);
if (q.get('floor') !== '0') {
  const g = new THREE.PlaneGeometry(400, 400), n = g.attributes.position.count, one = new Uint8Array(n * 4).fill(128), zero = new Uint8Array(n * 4);
  g.setAttribute('aCol', new THREE.BufferAttribute(one, 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(zero, 4, true));
  const f = new THREE.Mesh(g, paintMaterial({ name: '测试台地面', tex: 'TEX_M4_StageGrass', span: 9, box: true })); f.name = '测试台地面'; scene.add(f);
}
const events = new Map();
const ctx = {
  gl, scene, camera, light, wind, orbit, setMood, params: q,
  terrain: { NONE: -1e4, height: () => 0, water: () => -1e4, normal: (x, y, o) => o.set(0, 0, 1), green: () => .3 },
  hero: { pos: new THREE.Vector3(0, -3, 0), vel: new THREE.Vector3(), yaw: Math.PI / 2, state: 'idle', speed: 0, height: 1.5 },
  colliders: { addBox() {}, addCyl() {}, addWalk() {}, addRoof() {}, addMover() {} }, interact: { add: o => o, items: [] },
  fx: { on: (k, f) => { if (!events.has(k)) events.set(k, []); events.get(k).push(f); }, emit: (k, d) => (events.get(k) || []).forEach(f => f(d)) },
  site: await fetch(new URL('./site.json', import.meta.url)).then(r => r.ok ? r.json() : null).catch(() => null),
};
const updates = [];
if (q.get('mood')) setMood(q.get('mood'));
for (const name of (q.get('pack') || '').split(',').filter(Boolean)) {
  const p = await loadPack(name), g = buildPack(p); scene.add(g);
  if (q.get('cols') === '1') {
    const wire = new THREE.MeshBasicMaterial({ color: '#ff3355', wireframe: true }), deck = new THREE.MeshBasicMaterial({ color: '#33aaff', transparent: true, opacity: .45, side: THREE.DoubleSide });
    for (const c of p.cols) { const m = new THREE.Mesh(new THREE.BoxGeometry(c.h[0] * 2, c.h[1] * 2, c.h[2] * 2), wire); m.position.set(...c.c); m.rotation.z = c.yaw; scene.add(m); }
    for (const w of p.walks) { const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(w.tri, 3)); scene.add(new THREE.Mesh(wg, deck)); }
    for (const k of p.marks) { const a = new THREE.ArrowHelper(new THREE.Vector3(Math.sin(k.yaw), -Math.cos(k.yaw), 0), new THREE.Vector3(...k.p), .6, '#ffee33', .2, .12); scene.add(a); }
  }
}
if (q.get('mod')) { const m = await import(`./${q.get('mod')}.js`); if (!m.bench) throw new Error('模块没有导出 bench(ctx)'); const r = await m.bench(ctx); if (r && r.update) updates.push((dt, t) => r.update(dt, t)); }

const size = () => { gl.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; addEventListener('resize', size); size();
let info = null;
const draw = () => { updateCloudShade(gl); dome.position.copy(camera.position); sun.update(orbit.target); gl.render(scene, camera); info = { calls: gl.info.render.calls, tris: gl.info.render.triangles }; sun.publish(); };
const tick = dt => { wind.time.value += dt; stepMood(dt); for (const u of updates) u(dt, wind.time.value); draw(); };
let prev = performance.now(), auto = q.get('still') !== '1';
const loop = now => { requestAnimationFrame(loop); const dt = Math.min(.05, (now - prev) / 1000); prev = now; if (auto) { orbit.update(); tick(dt); } }; requestAnimationFrame(loop);
await Promise.all([...document.images].map(i => i.decode?.().catch(() => {}))); await new Promise(r => { THREE.DefaultLoadingManager.itemStart('等'); THREE.DefaultLoadingManager.onLoad = r; THREE.DefaultLoadingManager.itemEnd('等'); setTimeout(r, 4000); });
tick(0); tick(0);
window.__bench = { ctx, tick, stats: () => info, ready: true,
  view: (eye, look, fov) => { camera.position.set(...eye); orbit.target.set(...look); if (fov) { camera.fov = fov; camera.updateProjectionMatrix(); } orbit.update(); tick(0); tick(0); return true; },
  time: s => { auto = false; wind.time.value = s; tick(0); }, auto: v => { auto = v; },
  ms: (n = 30) => { const c = gl.getContext(), px = new Uint8Array(4), t = performance.now(); for (let i = 0; i < n; i++) { tick(.016); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); } return +((performance.now() - t) / n).toFixed(2); } };
