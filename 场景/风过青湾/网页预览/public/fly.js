import * as THREE from 'three';
import { loadWorld } from './world.js';
import { loadPlants } from './plants.js';
import { wind, updateCloudShade } from './wind.js';
import { buildTerrain } from './terrain.js';
import { loadFlora, loadTile, meanColor } from './flora.js';
import { makeSky, loadSky } from './sky.js';
import { makeBird, Flight } from './bird.js';

// 飞行模式：一只鸟在整个《风过青湾》里自由飞。地形和河岸沿用预览页的数据，草、树、云、风在这里加。
const $ = id => document.getElementById(id), stage = $('stage');
const status = text => { $('veil').hidden = !text; $('progress').textContent = text || ''; };
const SPAWNS = [
  { name: '河弯', x: 98, y: -122, agl: 5, yaw: 2.2 }, { name: '海湾', x: 1150, y: -980, agl: 30, yaw: 2.4 },
  { name: '雪峰下', x: -260, y: 300, agl: 70, yaw: 2.5 }, { name: '高空', x: 250, y: -700, agl: 330, yaw: 2.0 },
];

// 后期只做两件事：在物体轮廓上描一道线，再加一点纸纹。不做任何模糊。
const inkShader = `
  uniform sampler2D tScene, tDepth; uniform vec2 uTexel; uniform float uLogFar, wbInk;
  varying vec2 vUv;
  float grain(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }
  float dist(vec2 uv) { return exp2(texture2D(tDepth, uv).r * uLogFar) - 1.0; } // 对数深度还原成离镜头的距离
  void main() {
    vec3 col = texture2D(tScene, vUv).rgb;
    // 旁边的像素比自己近得多，说明自己紧贴着一个物体的轮廓外侧：用那个物体的颜色压深画线
    float z0 = dist(vUv), near = z0; vec2 at = vUv;
    for (int i = 0; i < 4; i++) {
      vec2 uv = vUv + (i == 0 ? vec2(1, 0) : (i == 1 ? vec2(-1, 0) : (i == 2 ? vec2(0, 1) : vec2(0, -1)))) * uTexel;
      float z = dist(uv); if (z < near) { near = z; at = uv; }
    }
    float edge = smoothstep(.30, .60, z0 / near - 1.0) * mix(.85, .40, smoothstep(150.0, 2500.0, near)) * smoothstep(5.0, 11.0, near) * wbInk; // 贴近镜头的草不描线
    col = mix(col, texture2D(tScene, at).rgb * vec3(.30, .38, .42), edge);
    col *= 1.0 + (grain(gl_FragCoord.xy * .5) - .5) * .028;
    gl_FragColor = vec4(max(col, 0.0), 1.0);
    #include <colorspace_fragment>
  }`;

async function main() {
  THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
  const gl = new THREE.WebGLRenderer({ antialias: false, alpha: false, logarithmicDepthBuffer: true, powerPreference: 'high-performance' });
  gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.NoToneMapping; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.setPixelRatio(1);
  stage.prepend(gl.domElement); gl.domElement.tabIndex = 0; gl.domElement.setAttribute('aria-label', '飞行画面');
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 16 / 9, .1, 80000); camera.up.set(0, 0, 1);
  const hemi = new THREE.HemisphereLight('#ecf2ff', '#9ea58a', 1.24); hemi.position.set(0, 0, 1);
  const light = new THREE.DirectionalLight('#fff1d7', 2.05); light.target.position.set(53, -68, 29);
  light.position.copy(light.target.position).add(new THREE.Vector3(-.519, -.519, .679).multiplyScalar(230)); light.castShadow = true; light.shadow.mapSize.set(2048, 2048);
  Object.assign(light.shadow.camera, { left: -81, right: 81, top: 81, bottom: -81, near: 80, far: 390 }); light.shadow.camera.updateProjectionMatrix(); light.shadow.bias = -.00025; light.shadow.normalBias = .045;
  const sky = makeSky(); scene.add(hemi, light, light.target, sky);

  status('正在载入地形和手绘素材…');
  const [meadow, cliff] = await Promise.all([loadTile('TEX_Ground_Meadow'), loadTile('TEX_Cliff')]);
  const fly = { meadow, cliff, meadowMean: meanColor(meadow.image), cliffMean: meanColor(cliff.image) };
  const [world, plants] = await Promise.all([loadWorld(scene, { fly }), loadPlants(scene, { fly: true, skipLayers: new Set(['Carpet', 'Clump', 'Far']) })]);
  const sun = new THREE.Vector3(...world.userData.manifest.sun).normalize();
  status('正在铺草、种树…');
  await new Promise(r => setTimeout(r));
  const terrain = buildTerrain(world, world.userData.textures.TEX_Terrain_Core.image);
  const [flora, air] = await Promise.all([
    loadFlora(scene, { terrain, land: world.userData.textures.TEX_Terrain_Core, sun, renderer: gl, protos: plants.userData.geometries }),
    loadSky(scene, { manifest: world.userData.manifest, sun, terrain }),
  ]);
  const bird = makeBird(); scene.add(bird);
  const flight = new Flight(terrain, bird), spawn = i => { const s = SPAWNS[i]; flight.place(s.x, s.y, s.agl, s.yaw); $('spawn').value = String(i); };
  $('spawn').replaceChildren(...SPAWNS.map((s, i) => new Option(s.name, String(i)))); spawn(0);

  // 先画到离屏画布，再过一遍手绘滤镜
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthBuffer: true, depthTexture: new THREE.DepthTexture(4, 4) });
  const post = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false, uniforms: { tScene: { value: target.texture }, tDepth: { value: target.depthTexture }, uTexel: { value: new THREE.Vector2() }, uLogFar: { value: Math.log2(camera.far + 1) }, wbInk: wind.ink },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: inkShader,
  }));
  post.frustumCulled = false; const postScene = new THREE.Scene(); postScene.add(post); const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const resize = () => {
    const b = stage.getBoundingClientRect(), ratio = Math.min(devicePixelRatio || 1, 2), w = Math.max(2, Math.round(b.width * ratio)), h = Math.max(2, Math.round(b.height * ratio));
    gl.setSize(w, h, false); target.setSize(w, h); post.material.uniforms.uTexel.value.set(1.5 / w, 1.5 / h); camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(stage); resize();
  gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = true;

  // 输入：键盘；点一下画面后鼠标也能带方向
  const flightKeys = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'ShiftLeft', 'ShiftRight']);
  const toggle = (id, on) => $(id).setAttribute('aria-pressed', String(on));
  const setView = fp => { flight.firstPerson = fp; flight._snap = true; toggle('view', fp); $('view').textContent = fp ? '第一视角' : '跟随视角'; };
  const setPaint = on => { wind.ink.value = on ? 1 : 0; toggle('paint', on); };
  let audio = null, sound = false;
  const setSound = on => {
    sound = on; toggle('sound', on);
    if (on && !audio) {
      const ctx = new AudioContext(), buf = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate), d = buf.getChannelData(0); let last = 0;
      for (let i = 0; i < d.length; i++) { last = (last + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = last * 3.5; }
      const src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain(); src.buffer = buf; src.loop = true; filter.type = 'lowpass'; gain.gain.value = 0;
      src.connect(filter).connect(gain).connect(ctx.destination); src.start(); audio = { ctx, filter, gain };
    }
    if (audio) on ? audio.ctx.resume() : audio.ctx.suspend();
  };
  addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.target instanceof HTMLSelectElement) return;
    if (flightKeys.has(e.code)) { flight.keys.add(e.code); e.preventDefault(); }
    else if (e.code === 'KeyV') setView(!flight.firstPerson);
    else if (e.code === 'KeyP') setPaint(wind.ink.value < .5);
    else if (e.code === 'KeyM') setSound(!sound);
    else if (e.code === 'KeyR') spawn(Number($('spawn').value));
  });
  addEventListener('keyup', e => flight.keys.delete(e.code)); addEventListener('blur', () => flight.keys.clear());
  let drag = false;
  gl.domElement.addEventListener('pointerdown', e => { gl.domElement.focus({ preventScroll: true }); drag = true; if (e.pointerType === 'mouse') gl.domElement.requestPointerLock?.()?.catch?.(() => {}); });
  addEventListener('pointerup', () => { drag = false; });
  addEventListener('pointermove', e => {
    if (document.pointerLockElement !== gl.domElement && !drag) return;
    flight.stick.x = THREE.MathUtils.clamp(flight.stick.x + e.movementX * .004, -1, 1); flight.stick.y = THREE.MathUtils.clamp(flight.stick.y + e.movementY * .004, -1, 1);
  });
  $('view').onclick = () => setView(!flight.firstPerson); $('paint').onclick = () => setPaint(wind.ink.value < .5); $('sound').onclick = () => setSound(!sound);
  $('spawn').onchange = () => { spawn(Number($('spawn').value)); gl.domElement.focus(); };
  $('full').onclick = async () => { try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); } catch { /* 浏览器不允许全屏时忽略 */ } };

  status(''); gl.domElement.focus();
  let prev = performance.now(), frames = 0, fpsAt = prev, fps = 0, flat = new THREE.Vector3(), drawn = [0, 0];
  const draw = () => {
    updateCloudShade(gl);
    gl.setRenderTarget(target); gl.render(scene, camera); drawn = [gl.info.render.calls, gl.info.render.triangles];
    gl.setRenderTarget(null); gl.render(postScene, postCam);
  };
  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(.05, Math.max(0, (now - prev) / 1000)); prev = now;
    if (document.hidden) return;
    wind.time.value += dt;
    flight.update(dt); flight.camera(camera, dt);
    sky.position.copy(camera.position);
    const camAgl = camera.position.z - Math.max(terrain.height(camera.position.x, camera.position.y), 0);
    flora.userData.update(camera, flat.set(Math.cos(flight.yaw), Math.sin(flight.yaw), 0), camAgl);
    air.userData.update(camera, wind.time.value, camAgl);
    draw();
    if (audio && sound) { audio.filter.frequency.value = 260 + flight.speed * 42; audio.gain.gain.value = .05 + flight.speed * .0075; }
    if (++frames && now - fpsAt > 500) { fps = frames * 1000 / (now - fpsAt); frames = 0; fpsAt = now; $('speed').textContent = (flight.speed * 3.6).toFixed(0); $('alt').textContent = flight.agl.toFixed(0); $('fps').textContent = fps.toFixed(0); }
  }
  requestAnimationFrame(frame);
  window.__fly = {
    flight, terrain, camera, scene, spawn, setPaint, setView, wind,
    // 连续画 n 帧并等显卡画完，返回每帧毫秒数；不受后台标签页限速影响
    bench: (n = 20) => { const c = gl.getContext(), px = new Uint8Array(4), t = performance.now(); for (let i = 0; i < n; i++) { wind.time.value += .016; draw(); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); } return +((performance.now() - t) / n).toFixed(2); },
    state: () => ({ pos: flight.pos.toArray().map(v => +v.toFixed(1)), yaw: +flight.yaw.toFixed(2), pitch: +flight.pitch.toFixed(2), speed: +flight.speed.toFixed(1), agl: +flight.agl.toFixed(1), fps: +fps.toFixed(0),
      calls: drawn[0], triangles: drawn[1], flora: flora.userData.stats, sky: air.userData.stats, plants: plants.children.length, time: +wind.time.value.toFixed(1) }),
  };
}

main().catch(e => { console.error('飞行模式：', e); status(''); $('error').hidden = false; $('error').textContent = '飞行画面没能启动（' + String(e.message || e).slice(0, 140) + '）。请用支持 WebGL 2 的 Chrome 或 Edge 打开。'; });
