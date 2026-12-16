import * as THREE from 'three';
import { loadWorld } from './world.js';
import { loadPlants } from './plants.js';
import { wind, updateCloudShade } from './wind.js';
import { buildTerrain } from './terrain.js';
import { loadFlora, loadTile, meanColor } from './flora.js';
import { makeSky, loadSky } from './sky.js';
import { makeBird, Flight } from './bird.js';
import { makeFilm } from './film.js';

// 飞行模式：一只鸟在整个《风过青湾》里自由飞，也可以切到自由视角或播放宣传片。地形和河岸沿用预览页的数据，草、树、云、风在这里加。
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
  let fixed = null; // 导出视频时固定画面尺寸
  const resize = () => {
    const b = stage.getBoundingClientRect(), ratio = Math.min(devicePixelRatio || 1, 2), w = fixed ? fixed[0] : Math.max(2, Math.round(b.width * ratio)), h = fixed ? fixed[1] : Math.max(2, Math.round(b.height * ratio));
    gl.setSize(w, h, false); target.setSize(w, h); post.material.uniforms.uTexel.value.set(1.5 / w, 1.5 / h); camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(stage); resize();
  gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = true;

  // 三种看法：bird 跟着鸟飞；free 自由视角，自己移动镜头；film 按镜头脚本放宣传片（capture 是逐帧导出）
  const film = makeFilm({ camera, bird, terrain, world, plants });
  let mode = 'bird';
  const free = { pos: new THREE.Vector3(), yaw: 0, pitch: 0, keys: new Set() }, fwd = new THREE.Vector3(), right = new THREE.Vector3();
  const floorAt = (x, y) => { const w = terrain.water(x, y); return Math.max(terrain.height(x, y), w > terrain.NONE + 1 ? w : -1e9, 0); };
  const freeStep = dt => {
    const k = free.keys, on = (...c) => c.some(x => k.has(x)) ? 1 : 0, step = 9 * (on('ShiftLeft', 'ShiftRight') ? 5 : 1) * dt;
    fwd.set(Math.cos(free.pitch) * Math.cos(free.yaw), Math.cos(free.pitch) * Math.sin(free.yaw), Math.sin(free.pitch)); right.set(Math.sin(free.yaw), -Math.cos(free.yaw), 0);
    free.pos.addScaledVector(fwd, (on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown')) * step).addScaledVector(right, (on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft')) * step);
    free.pos.z = THREE.MathUtils.clamp(free.pos.z + (on('KeyE', 'Space') - on('KeyQ')) * step, floorAt(free.pos.x, free.pos.y) + .4, 1600);
    const r = Math.hypot(free.pos.x, free.pos.y); if (r > 5000) free.pos.multiplyScalar(5000 / r).setZ(free.pos.z);
    camera.position.copy(free.pos); camera.up.set(0, 0, 1); camera.lookAt(fwd.add(free.pos));
    if (camera.fov !== 60) { camera.fov = 60; camera.updateProjectionMatrix(); }
  };
  const flightKeys = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'ShiftLeft', 'ShiftRight']);
  const toggle = (id, on) => $(id).setAttribute('aria-pressed', String(on));
  const setMode = next => {
    if (mode === 'capture' || next === mode) return;
    if (next === 'free') { camera.getWorldDirection(fwd); free.pos.copy(camera.position); free.yaw = Math.atan2(fwd.y, fwd.x); free.pitch = Math.asin(THREE.MathUtils.clamp(fwd.z, -1, 1)); }
    if (next === 'film') film.start(); else film.stop();
    mode = next; flight.keys.clear(); free.keys.clear(); flight._snap = true; bird.visible = true;
    toggle('free', mode === 'free'); toggle('film', mode === 'film'); stage.classList.toggle('filming', mode === 'film');
    $('hintBird').hidden = mode !== 'bird'; $('hintFree').hidden = mode !== 'free'; $('view').disabled = mode !== 'bird';
  };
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
    if (mode === 'film') { if (e.code === 'Escape' || e.code === 'KeyC') setMode('bird'); return; }
    if (flightKeys.has(e.code)) { (mode === 'free' ? free.keys : flight.keys).add(e.code); e.preventDefault(); }
    else if (e.code === 'KeyV' && mode === 'bird') setView(!flight.firstPerson);
    else if (e.code === 'KeyF') setMode(mode === 'free' ? 'bird' : 'free');
    else if (e.code === 'KeyC') setMode('film');
    else if (e.code === 'KeyP') setPaint(wind.ink.value < .5);
    else if (e.code === 'KeyM') setSound(!sound);
    else if (e.code === 'KeyR') spawn(Number($('spawn').value));
  });
  addEventListener('keyup', e => { flight.keys.delete(e.code); free.keys.delete(e.code); }); addEventListener('blur', () => { flight.keys.clear(); free.keys.clear(); });
  let drag = false;
  gl.domElement.addEventListener('pointerdown', e => { if (mode === 'film') return setMode('bird'); gl.domElement.focus({ preventScroll: true }); drag = true; if (e.pointerType === 'mouse') gl.domElement.requestPointerLock?.()?.catch?.(() => {}); });
  addEventListener('pointerup', () => { drag = false; });
  addEventListener('pointermove', e => {
    if (document.pointerLockElement !== gl.domElement && !drag) return;
    if (mode === 'free') { free.yaw -= e.movementX * .0026; free.pitch = THREE.MathUtils.clamp(free.pitch - e.movementY * .0026, -1.5, 1.5); }
    else { flight.stick.x = THREE.MathUtils.clamp(flight.stick.x + e.movementX * .004, -1, 1); flight.stick.y = THREE.MathUtils.clamp(flight.stick.y + e.movementY * .004, -1, 1); }
  });
  $('view').onclick = () => setView(!flight.firstPerson); $('paint').onclick = () => setPaint(wind.ink.value < .5); $('sound').onclick = () => setSound(!sound);
  $('free').onclick = () => { setMode(mode === 'free' ? 'bird' : 'free'); gl.domElement.focus(); }; $('film').onclick = () => setMode('film');
  $('spawn').onchange = () => { setMode('bird'); spawn(Number($('spawn').value)); gl.domElement.focus(); };
  $('full').onclick = async () => { try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); } catch { /* 浏览器不允许全屏时忽略 */ } };

  status(''); gl.domElement.focus();
  let prev = performance.now(), frames = 0, fpsAt = prev, fps = 0, flat = new THREE.Vector3(), drawn = [0, 0], camAgl = 0;
  // 镜头定好之后：天空跟上、草圈和云跟上
  const follow = () => {
    sky.position.copy(camera.position); camAgl = camera.position.z - Math.max(terrain.height(camera.position.x, camera.position.y), 0);
    camera.getWorldDirection(flat).setZ(0); if (flat.lengthSq() < 1e-6) flat.set(Math.cos(flight.yaw), Math.sin(flight.yaw), 0); flat.normalize();
    flora.userData.update(camera, flat, camAgl); air.userData.update(camera, wind.time.value, camAgl);
  };
  const draw = () => {
    updateCloudShade(gl);
    gl.setRenderTarget(target); gl.render(scene, camera); drawn = [gl.info.render.calls, gl.info.render.triangles];
    gl.setRenderTarget(null); gl.render(postScene, postCam);
  };
  const showTitles = () => { const t = mode === 'film' ? film.titles() : { open: 0, close: 0 }; $('titleOpen').style.opacity = t.open; $('titleClose').style.opacity = t.close; };
  // 往前走一帧：世界时间、鸟、镜头、草圈，然后画出来
  const tick = dt => {
    wind.time.value += dt;
    if (mode === 'film') { if (film.state.playing) { if (!film.step(dt)) setTimeout(() => setMode('bird'), 1200); } else film.seek(film.state.time); }
    else { flight.update(dt); if (mode === 'free') { bird.visible = true; freeStep(dt); } else flight.camera(camera, dt); }
    follow(); draw(); showTitles();
  };
  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(.05, Math.max(0, (now - prev) / 1000)); prev = now;
    if (document.hidden || mode === 'capture') return;
    tick(dt);
    if (audio && sound) { audio.filter.frequency.value = 260 + flight.speed * 42; audio.gain.gain.value = .05 + flight.speed * .0075; }
    if (++frames && now - fpsAt > 500) { fps = frames * 1000 / (now - fpsAt); frames = 0; fpsAt = now; $('speed').textContent = (flight.speed * 3.6).toFixed(0); $('alt').textContent = (mode === 'bird' ? flight.agl : camAgl).toFixed(0); $('fps').textContent = fps.toFixed(0); }
  }
  requestAnimationFrame(frame);

  // 逐帧导出宣传片：每一帧按固定的时间步长算好、画好、叠上片头片尾字，再作为一张图片发给本机的接收程序
  const cap = { running: false, done: 0, total: 0, error: null, cancel: false };
  const drawTitles = (cx, w, h, t) => {
    const s = h / 1080, text = (str, x, y, size, weight, spacing, alpha) => { cx.globalAlpha = alpha; cx.font = `${weight} ${size * s}px "Songti SC", "STSong", "Noto Serif CJK SC", serif`; cx.letterSpacing = spacing * s + 'px'; cx.fillText(str, x, y); };
    cx.textAlign = 'center'; cx.textBaseline = 'middle'; cx.fillStyle = '#fffdf2'; cx.shadowColor = 'rgba(12, 40, 36, .55)'; cx.shadowBlur = 22 * s;
    if (t.open > 0) { text('风过青湾', w / 2 + 14 * s, h * .40, 132, 700, 28, t.open); text('WIND OVER THE GREEN BAY', w / 2 + 7 * s, h * .40 + 108 * s, 26, 400, 14, t.open * .92); }
    if (t.close > 0) { text('风过青湾', w / 2 + 12 * s, h * .44, 108, 700, 24, t.close); text('河弯　花野　林间　雪峰　海湾', w / 2 + 6 * s, h * .44 + 96 * s, 30, 400, 12, t.close * .92); }
    cx.globalAlpha = 1; cx.shadowBlur = 0;
  };
  const capture = async ({ url, width = 1920, height = 1080, fps = 30, from = 0, to = film.total, quality = .93 } = {}) => {
    if (cap.running) throw new Error('已经在导出了'); if (!url) throw new Error('缺少接收地址');
    const back = mode; mode = 'capture'; Object.assign(cap, { running: true, done: 0, total: Math.round((to - from) * fps), error: null, cancel: false });
    stage.classList.add('filming'); fixed = [width, height]; resize();
    const sheet = Object.assign(document.createElement('canvas'), { width, height }), cx = sheet.getContext('2d');
    try {
      for (let i = 0; i < cap.total && !cap.cancel; i++) {
        const time = from + i / fps; wind.time.value = 40 + time; film.seek(time); follow(); draw();
        cx.drawImage(gl.domElement, 0, 0, width, height); drawTitles(cx, width, height, film.titles(time));
        const b64 = atob(sheet.toDataURL('image/jpeg', quality).split(',')[1]), bytes = new Uint8Array(b64.length); for (let j = 0; j < b64.length; j++) bytes[j] = b64.charCodeAt(j);
        const blob = new Blob([bytes], { type: 'image/jpeg' }); // 同步编码：页面在后台时 toBlob 会被限速
        const resp = await fetch(`${url}/frame/${String(i).padStart(5, '0')}`, { method: 'POST', body: blob });
        if (!resp.ok) throw new Error('接收程序返回 ' + resp.status);
        cap.done = i + 1;
      }
    } catch (e) { cap.error = String(e.message || e); }
    finally { fixed = null; resize(); stage.classList.remove('filming'); cap.running = false; mode = back === 'film' ? 'bird' : back; setMode('bird'); }
    return { ...cap };
  };
  window.__fly = {
    flight, terrain, camera, scene, spawn, setPaint, setView, setMode, wind, film, capture, cap, tick, flora,
    // 停在宣传片的某一秒，方便逐个镜头检查
    still: time => { setMode('film'); film.stop(); film.seek(time); wind.time.value = 40 + time; follow(); draw(); return film.shots[film.state.index].cn; },
    // 连续画 n 帧并等显卡画完，返回每帧毫秒数；不受后台标签页限速影响
    bench: (n = 20) => { const c = gl.getContext(), px = new Uint8Array(4), t = performance.now(); for (let i = 0; i < n; i++) { wind.time.value += .016; follow(); draw(); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); } return +((performance.now() - t) / n).toFixed(2); },
    state: () => ({ mode, pos: flight.pos.toArray().map(v => +v.toFixed(1)), yaw: +flight.yaw.toFixed(2), pitch: +flight.pitch.toFixed(2), speed: +flight.speed.toFixed(1), agl: +flight.agl.toFixed(1), fps: +fps.toFixed(0),
      cam: camera.position.toArray().map(v => +v.toFixed(1)), calls: drawn[0], triangles: drawn[1], flora: flora.userData.stats, sky: air.userData.stats, plants: plants.children.length, time: +wind.time.value.toFixed(1) }),
  };
}

main().catch(e => { console.error('飞行模式：', e); status(''); $('error').hidden = false; $('error').textContent = '飞行画面没能启动（' + String(e.message || e).slice(0, 140) + '）。请用支持 WebGL 2 的 Chrome 或 Edge 打开。'; });
