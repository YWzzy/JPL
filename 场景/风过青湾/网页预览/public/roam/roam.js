import * as THREE from 'three';
import { loadWorld } from '../world.js';
import { loadPlants } from '../plants.js';
import { loadFlora, loadTile, meanColor } from '../flora.js';
import { buildTerrain } from '../terrain.js';
import { wind, updateCloudShade } from '../wind.js';
import { light, bindLight, lightGLSL, makeSun, setMood, stepMood, stepLamps, addLamp, dropLamp, mood, clock, season, setSeason, SEASONS } from './light.js';
import { buildLand, siteGLSL, stepTrail } from './land.js';
import { tilesReady, sendTiles, HQ } from './paint.js';
import { get } from '../bin.js';
import { buildWater, ripple, NO_MIRROR, POOL_MIRROR } from './water.js';
import { makeColliders } from './colliders.js';
import { makeBody, makeCamera } from './body.js';
import { createVillage, footprints } from './village.js';
import { makeHud } from './hud.js';
import { makePost } from './post.js';
import { createFx } from './fx.js';
import { mergeStill } from './merge.js';
import { createDeep } from './deep.js';
import { createSurf, beachSpot, swell } from './surf.js';
import { seatWreck, wreckSpot } from './wreck.js';
import { createWeather } from './weather.js';
import { createTracks } from './tracks.js';
import { createSettings, loadPrefs, quitButton } from './settings.js';
import { createGamepad } from './gamepad.js';
import { createDrapes } from './drape.js';
import { makeWarm } from './warm.js';

// 漫游页入口：在《风过青湾》里走、跑、游、飞。世界数据沿用 M1/M2，村落与人物来自 M4 资产包。
const desk = globalThis.windbay; // 桌面版的外壳，网页里没有
const $ = id => document.getElementById(id), stage = $('stage'), query = new URLSearchParams(location.search);
// 载入提示。发布包的页面上写着总字节数（pack_release.py 填的），有它就带上百分比；本机开发没有，只显示文字
const total = +document.documentElement.dataset.bytes || 0; let phase = $('start').textContent, got = 0;
const progress = t => { phase = t; $('start').textContent = t + (total && got ? ` ${Math.min(99, Math.floor(got / total * 100))}%` : ''); };
const STUCK = '网络好像停住了。可以再等等，或者刷新页面重试。'; let beat = performance.now();
const meter = new PerformanceObserver(l => { for (const e of l.getEntries()) got += e.encodedBodySize || 0; beat = performance.now(); if ($('error').textContent === STUCK) $('error').hidden = true; progress(phase); });
// 半分钟没有新文件到：某个连接挂住了，不提示的话会一直停在这里
const watch = desk ? 0 : setInterval(() => { if (performance.now() - beat > 30000 && $('error').hidden) { $('error').textContent = STUCK; $('error').hidden = false; } }, 2000);
// 图片载入失败时抛出来的是事件，没有 message
const why = e => e?.target?.src ? `图片 ${e.target.src.split('/').pop()} 没有载入` : String(e?.message || e);
// 可选模块：缺了或出错时只影响它自己，其余照常
async function optional(file, make, ctx) { try { const m = await import(file); return await m[make](ctx); } catch (e) { console.warn(`模块 ${file} 没有启动：`, e); failed.push(file + '：' + why(e)); return null; } }
const failed = [];

async function main() {
  meter.observe({ type: 'resource', buffered: true });
  THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
  const gl = new THREE.WebGLRenderer({ antialias: false, alpha: false, reversedDepthBuffer: true, powerPreference: 'high-performance' }), deep = gl.capabilities.reversedDepthBuffer; // 反向深度要 EXT_clip_control，Firefox 没有；退回普通深度时见 step 里的 near
  gl.outputColorSpace = THREE.SRGBColorSpace; gl.toneMapping = THREE.NoToneMapping; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.info.autoReset = false;
  stage.prepend(gl.domElement); gl.domElement.tabIndex = 0; gl.domElement.setAttribute('aria-label', '漫游画面');
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(52, 16 / 9, .1, 30000); camera.up.set(0, 0, 1); camera.layers.enable(NO_MIRROR);
  const sun = makeSun(scene, HQ ? { near: 34, far: 190, nearSize: 6144, farSize: 8192 } : { near: 26, far: 150 }), post = makePost(gl), warm = makeWarm({ gl, scene, camera, target: post.target });

  const site = await get('./site.json', import.meta.url).then(r => r.json());
  const shapesReady = footprints(site), marksReady = import('./props.js').then(async m => m.groundMarks(await fetch(new URL('./props.json', import.meta.url)).then(r => r.json()))).catch(() => []);
  const [meadow, cliff] = await Promise.all([loadTile('TEX_Ground_Meadow'), loadTile('TEX_Cliff')]), fly = { meadow, cliff, meadowMean: meanColor(meadow.image), cliffMean: meanColor(cliff.image) };
  const world = await loadWorld(scene, { fly }), terrain = buildTerrain(world, world.userData.textures.TEX_Terrain_Core.image);
  // 富士山及周边：把地形往东北扩出去。先接好地形，后面的草、水、碰撞、樱花就都认得它。地址加 ?fuji=0 只开老村子
  const east = query.get('fuji') !== '0' ? await import('./fuji.js') : null, town = east && await import('./fujitown.js'), fuji = east && await east.loadFuji({ terrain, site, world }); if (town) town.plantCherries(fuji, site); fuji?.grass.bindLand(world.userData.textures.TEX_Terrain_Core); seatWreck(terrain);
  // 镰仓：接在大地图东边真实的位置，隔一层屏障。先把相模湾和那一带的地形接好，后面的模块就都认得。?kamakura=0 不开
  const kamakura = fuji && query.get('kamakura') !== '0'; if (kamakura) (await import('./kamakura/place.js')).open(terrain, fuji);
  progress('正在铺草、开花…');
  const land = await buildLand({ world, terrain, site, shapes: await shapesReady, marks: await marksReady }), roam = { glsl: lightGLSL + siteGLSL, uniforms: { ...bindLight({}), ...land.uniforms, ...fuji?.grass.uniforms } };
  const plants = await loadPlants(scene, { fly: true, roam, skipLayers: new Set(['Carpet', 'Clump', 'Far']) });
  const flora = await loadFlora(scene, { terrain, land: world.userData.textures.TEX_Terrain_Core, sun: light.wbSunDir.value, renderer: gl, protos: plants.userData.geometries, roam });
  for (const r of flora.userData.rings) r.layers.set(NO_MIRROR);
  const water = buildWater({ gl, scene, camera, world, terrain, land, coast: fuji && { glsl: east.fujiGLSL, uniforms: fuji.uniforms } });

  if (HQ) water.setQuality(1);
  const colliders = makeColliders(terrain), events = new Map(), fx = { on: (k, f) => { if (!events.has(k)) events.set(k, []); events.get(k).push(f); }, emit: (k, d) => { const l = events.get(k); if (l) for (const f of l) f(d); } };
  const body = makeBody({ terrain, colliders, fx, wind, swell }), view = makeCamera({ camera, body, colliders, terrain, swell }), hud = makeHud({ body, camera, view });
  const parts = {}, ctx = { parts, gl, scene, camera, light, wind, terrain, site, setMood, hero: body.state, body, world, colliders, interact: hud.interact, fx, say: hud.say, sit: s => body.sit(s.pos, s.yaw), addLamp, dropLamp, view, veil: work => veil(work), land, water, flora, NO_MIRROR, POOL_MIRROR, warm };
  world.updateMatrixWorld(true);
  // M2 河岸的石头、树干也挡路：石头按包围盒收小一圈，树干按根部那一圈
  for (const [name, { min, max, foot }] of Object.entries(plants.userData.solids)) if (/VEG_(BankBoulder|HeroStone)/.test(name)) colliders.addBox({ c: [(min.x + max.x) / 2, (min.y + max.y) / 2, (min.z + max.z) / 2], h: [(max.x - min.x) * .4, (max.y - min.y) * .4, (max.z - min.z) * .4] }); else if (/Trunk/.test(name)) colliders.addCyl({ ...foot, z0: min.z, z1: min.z + 6 });

  // 能直接去、也能当出生地的地方
  const beach = beachSpot(terrain).spot, home0 = { id: 'home', name: '风过青湾', note: '老村子', ...site.spawn, intro: null }, spots = fuji ? town.destinations(fuji, site) : [home0]; if (fuji?.sights) spots.push(...(await import('./sights.js')).sightSpots(fuji)); if (fuji?.late) try { spots.push(...(await import('./shores.js')).shoreSpots(fuji)); } catch (e) { console.warn('湖岸地点没有载入：', e); } if (fuji?.late) try { const t = (await import('./tea.js')).teaSpot(fuji); if (t) spots.push(t); } catch (e) { console.warn('茶园地点没有载入：', e); } spots.splice(1, 0, beach); { const g = fuji?.ginzan && (await import('./ginzan.js')).spot(fuji); if (g) spots.splice(2, 0, g); } spots.splice(2, 0, wreckSpot(terrain)); ctx.spots = spots; water.floorAt = (x, y, z) => colliders.floor(x, y, z, .3);
  progress('正在盖房子、种樱花…'); const weather = ctx.weather = createWeather(ctx), tracks = ctx.tracks = createTracks(ctx), drapes = ctx.drapes = createDrapes(ctx);
  const load = async (k, p) => { parts[k] = await p; };
  if (east) parts.fuji = await east.createFujiLand(ctx);
  if (town) { parts.fujitown = await town.createFujiTown(ctx); failed.push(...parts.fujitown.failed); }
  await Promise.all([load('village', createVillage(ctx)), load('sakura', optional('./sakura.js', 'createSakura', ctx)), load('props', optional('./props.js', 'createProps', ctx)), load('hero', optional('./hero.js', 'createHero', ctx)), load('sky', optional('./skypaint.js', 'createSky', ctx)), load('woods', optional('./woods.js', 'createWoods', ctx))]);
  progress('正在放船下水…'); ctx.town = parts.fujitown; ctx.heroBones = () => parts.hero?.bones; view.eyes = parts.hero?.eyes || null; view.onEye = id => { settings.set('eye', id); settings.sync('control'); };
  parts.deep = createDeep(ctx); await Promise.all([load('surf', optional('./surf.js', 'createSurf', ctx)), load('wreck', optional('./wreck.js', 'createWreck', ctx)), load('boats', optional('./boats.js', 'createBoats', ctx)), load('sealife', optional('./sealife.js', 'createSeaLife', ctx)), load('drive', optional('./drive.js', 'createDrive', ctx)), load('indoor', optional('./indoor.js', 'createIndoor', ctx)), ...(fuji?.onsen ? [load('onsen', optional('./onsen.js', 'createOnsen', ctx))] : []), ...(fuji?.ginzan ? [load('ginzan', optional('./ginzan.js', 'createGinzan', ctx))] : [])]);
  ctx.paths = [parts.onsen?.path, parts.ginzan?.path].filter(Boolean); // 湖边小路、银山谷口的小路画进地面图
  { const g = parts.fujitown?.folk?.guests; if (g) for (const k of ['boats', 'indoor', 'drive', 'surf', 'onsen', 'ginzan']) if (parts[k]?.people) g.set(k, parts[k].people); } // 船上的乘客、屋里的主人、车里的司机都由行人模块来画
  await load('hanabi', optional('./hanabi.js', 'createHanabi', ctx)); { const g = parts.fujitown?.folk?.guests; if (g && parts.hanabi) g.set('hanabi', parts.hanabi.people); if (parts.hanabi?.props) ctx.paths.push(parts.hanabi.props.path); }
  await load('bus', optional('./bus.js', 'createBus', ctx)); if (parts.bus) parts.fujitown?.folk?.guests.set('bus', parts.bus.people); // 观光公交：站牌、乘客、坐车
  ctx.drive = parts.drive; progress('正在把小羊赶上山坡…');
  await Promise.all([load('animals', optional('./animals.js', 'createAnimals', ctx)), load('wild', optional('./wild.js', 'createWild', ctx)), load('gulls', optional('./gulls.js', 'createGulls', ctx)), load('horses', optional('./horses.js', 'createHorses', ctx)), load('audio', optional('./audio.js', 'createAudio', ctx))]);
  // 对照小红书补的机位里会动、要按地形铺的几样：本町通的街道件、茶园、红叶、缆车、天鹅、各湖岸边。哪个没建好就不显示
  if (fuji?.late) { await Promise.all([load('tea', optional('./tea.js', 'createTea', ctx)), load('maples', optional('./maples.js', 'createMaples', ctx)), load('ropeway', optional('./ropeway.js', 'createRopeway', ctx)), load('swans', optional('./swans.js', 'createSwans', ctx)), load('shores', optional('./shores.js', 'createShores', ctx))]); parts.extra = ['tea', 'maples', 'swans', 'shores'].map(k => parts[k]).filter(Boolean); }
  if (parts.horses) parts.animals?.flock.others.push(...parts.horses.all); // 羊给马让路
  await load('story', optional('./story.js', 'createStory', ctx)); // 六封信：要等人、羊、灯、船都到齐
  if (kamakura) { await load('kamakura', optional('./kamakura/kamakura.js', 'createKamakura', ctx)); if (parts.kamakura) spots.push(...parts.kamakura.spots); }
  await load('storm', optional('./storm.js', 'createStorm', ctx)); // 雨丝、水花、伞、被吹跑的帽子
  // 静物合批；离水面远的格子不进倒影
  const nearWater = (x, y, r) => { for (const d of [0, 18, 36]) for (let a = 0; a < 6.28; a += .52) if (terrain.water(x + Math.cos(a) * (d + r * .6), y + Math.sin(a) * (d + r * .6)) > terrain.NONE + 1) return true; return false; };
  const batch = await mergeStill([parts.village.group, parts.props?.group, parts.fujitown?.still, parts.boats?.group, parts.surf?.group, parts.onsen?.still, parts.ginzan?.still].filter(Boolean), { near: nearWater, noMirror: NO_MIRROR, apart: o => o.parent.name.startsWith('Inside') }); if (batch) scene.add(batch); parts.fujitown?.adopt(batch);
  const seat = new THREE.Sphere(); for (const g of [parts.village.group, parts.props?.group, parts.animals?.group, plants]) g?.traverse(o => { if (!o.isMesh) return; if (g === parts.animals?.group) { o.layers.set(NO_MIRROR); return; } const b = o.isInstancedMesh ? o.boundingSphere || (o.computeBoundingSphere(), o.boundingSphere) : (o.geometry.boundingSphere || (o.geometry.computeBoundingSphere(), o.geometry.boundingSphere)); seat.copy(b).applyMatrix4(o.matrixWorld); if (seat.radius < 900 && !nearWater(seat.center.x, seat.center.y, seat.radius)) { o.layers.set(NO_MIRROR); o.layers.enable(POOL_MIRROR); } });
  for (const m of world.children) if (!m.material.transparent) m.renderOrder = 2; // 地表和海的着色最贵，放到最后画：被树、草、房子挡住的地方就不用算了
  weather.movers([parts.hero?.group, parts.fujitown?.folk?.group, parts.animals?.group, parts.wild?.group, parts.gulls?.group, parts.horses?.group, parts.drive?.group, parts.boats?.group, parts.storm?.group, parts.ropeway?.movers, parts.swans?.group]);
  parts.fx = createFx(ctx); if (!parts.sky) scene.add(plainSky());
  if (!parts.hero) parts.hero = stand(scene);
  if (parts.village.missing.length) failed.push(...parts.village.missing);

  // —— 画面尺寸：按帧率在 1–2 倍像素之间自动调 ——
  // 开场就按画面大小定清晰度：普通窗口直接给足，超大屏先从四百多万像素起步，跑得动再往上加
  let fixed = null, ratio = (() => { const b = stage.getBoundingClientRect(), m = Math.min(devicePixelRatio || 1, 2); return THREE.MathUtils.clamp(Math.sqrt(4.4e6 / Math.max(b.width * b.height, 1)), Math.min(.9, m), m); })();
  const resize = () => { const b = stage.getBoundingClientRect(), w = fixed ? fixed[0] : Math.max(2, Math.round(b.width * ratio)), h = fixed ? fixed[1] : Math.max(2, Math.round(b.height * ratio)); gl.setPixelRatio(1); gl.setSize(w, h, false); post.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); };
  new ResizeObserver(resize).observe(stage); resize();

  // —— 事件：脚步、落水、贴水飞行带起水圈 ——
  let skimAt = 0, dipped = 0, shoalAt = -9; fx.on('state', e => { if (e.to === 'swim' && playing && !(e.from === 'dive') && dipped++ < 2) hud.say('按 C 下潜，空格飞起来，Shift 游快些。', 5); }); fx.on('shallow', () => { if (body.clock - shoalAt > 4) { shoalAt = body.clock; hud.say('这里太浅，再往深处游一点就能潜下去。', 3); } });
  fx.on('step', e => { if (body.state.wade > .02) { ripple(e.pos.x, e.pos.y, .8); fx.emit('sound', { id: 'wade', pos: e.pos, gain: .6 }); } }); fx.on('splash', e => { for (let i = 0; i < 3; i++) setTimeout(() => ripple(e.pos.x, e.pos.y, 1), i * 140); fx.emit('sound', { id: 'splash', pos: e.pos, gain: Math.min(1, .3 + e.v * .1) }); });
  fx.on('skim', e => { if (body.clock - skimAt > .11) { skimAt = body.clock; ripple(e.pos.x, e.pos.y, .9); } }); fx.on('land', e => { if (e.v > 7) view.kick(Math.min(.16, e.v * .012)); fx.emit('petals', { pos: e.pos, n: Math.min(60, 8 + e.v * 5), v: null }); });

  // —— 输入 ——
  const game = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'ShiftLeft', 'ShiftRight', 'KeyC', 'ControlLeft', 'KeyF']); let playing = false, drag = false, photo = false;
  // 换时段。风要跟着掉头的那几次（第五封信之后进出夜里）不能在画面里渐变，盖一下纸色再换
  const settle = (id, s) => { setMood(id, s); parts.story?.blow(id); fx.emit('mood', { id }); settings.sync('sky'); }, change = (id, s = 5) => { if (parts.story?.turns(id)) veil(() => settle(id, 0)); else settle(id, s); }; ctx.change = change; ctx.settle = settle; ctx.hudTouch = () => hud.touch; ctx.freeTime = () => apply('time');
  // 天气：auto 自己变，其余停在一种。自己变的时候在屏幕上说一句；剧情要紧处和花火大会期间不变天
  const setWeather = (id, now) => { weather.auto = id === 'auto'; if (!weather.auto) weather.set(id, now); else if (weather.id !== 'clear' && season.id !== 'winter') weather.left = Math.min(weather.left, 1.5); settings.sync('sky'); };
  const SKY = { rain: '下雨了。', wind: '起风了。' }; fx.on('weather', e => { settings.sync('sky'); if (!e.auto || e.now || !playing || parts.indoor?.now) return; const t = e.id === 'clear' ? { rain: '雨停了。', wind: '风小了。' }[e.from] : SKY[e.id]; if (t) hud.say(t, 3); });
  weather.waits.push(() => !!parts.hanabi?.on, () => ['bough2', 'bough3', 'brolly1', 'brolly2', 'lamps', 'tower', 'sit', 'night'].includes(parts.story?.state.step));
  // 时间自己走进下一个时段、换了季节：和手动切换走同一套通知
  clock.tell = id => { const run = () => { parts.story?.blow(id); fx.emit('mood', { id }); settings.sync('sky'); }; if (parts.story?.turns(id)) veil(run); else run(); }; season.tell = id => { fx.emit('season', { id }); settings.sync('sky'); };
  const setPhoto = on => { photo = on; stage.classList.toggle('photo', on); };
  // —— 出生地：开场时选，记在浏览器里；地址里写 ?at=kawaguchi 这样的编号也行 ——
  const KEEP = 'windbay-birth', stored = () => { try { return localStorage.getItem(KEEP); } catch { return null; } };
  // 地点归在哪个地区，也决定先后；没写到的按原来的顺序排在最后
  { const AREA = Object.entries({ 青湾: 'home beach wreck', 河口湖: 'kawaguchi kstation konbini ropeway tenjo oishi momiji tenku onsen', 富士吉田: 'yoshida pagoda shimoyoshida sengen yuen', '山中湖・忍野': 'yamanaka hirano oshino ginzan', '西湖・本栖湖': 'nenba saiko shoji motosu hyoketsu', 富士山: 'station komitake summit fujinomiya5', '富士宫・富士市': 'hongu shiraito otodome chaen fujicity yume gotemba', 镰仓: 'kamakura shichiri' }), rank = q => { for (let i = 0; i < AREA.length; i++) { const k = AREA[i][1].split(' ').indexOf(q.id); if (k >= 0) { q.area = AREA[i][0]; return i * 100 + k; } } q.area = '其他'; return 9e3; }, at = new Map(spots.map(q => [q, rank(q)])); spots.sort((a, b) => at.get(a) - at.get(b)); }
  let birth = spots.find(q => q.id === (query.get('at') || stored())) || spots[0] || null;
  const land2 = to => { body.keys.clear(); body.place(to.x, to.y, to.yaw); if (to.z !== undefined) body.state.pos.z = to.z; else { const at = parts.fujitown?.sights?.all.find(q => Math.hypot(q.x - to.x, q.y - to.y) < q.r); if (at && body.state.pos.z < at.z - 1) body.state.pos.z = colliders.floor(to.x, to.y, at.z + 3.2, 0); } /* 白丝瀑布、冰穴这类挖了坑的景点，地面是模型不是地形，落在模型上 */ view.snap(); }, spawn = () => birth ? land2(birth) : land2(site.spawn);
  // —— 设置页 ——
  const prefs = loadPrefs(), turn = view.turn; view.turn = (x, y) => turn(x * prefs.sense, y * prefs.sense * (prefs.flip ? -1 : 1));
  const apply = (k, v = prefs[k]) => { // v：网址里临时指定的，不写进保存的设置
     if (k === 'input') pad.choose(); else if (k === 'eye') view.setFirst(prefs.eye === 'first'); else if (k === 'venue') parts.hanabi?.choose(prefs.venue); else if (k === 'weather') setWeather(v in weather.names || v === 'auto' ? v : 'auto', !playing); else if (k === 'pace') weather.pace = { slow: .45, fast: 2.6 }[v] || 1; else if (k === 'brolly') { if (parts.storm) parts.storm.auto = prefs.brolly; } else if (k === 'nightly') { if (parts.hanabi) parts.hanabi.nightly = prefs.nightly; } else if (k === 'sound') parts.audio?.mute(!prefs.sound); else if (k === 'time') { clock.hold = v === 'hold'; clock.speed = { slow: .5, fast: 4 }[v] || 1; } else if (k === 'year') { season.auto = v === 'auto'; if (v in SEASONS && v !== season.id) setSeason(v, playing ? 5 : 0); } else if (k === 'volume' || k === 'music') parts.audio?.level(prefs.volume, prefs.music); else if (k === 'sharp') { const m = Math.min(devicePixelRatio || 1, 2); if (prefs.sharp !== 'auto') { ratio = prefs.sharp === 'low' ? Math.min(1, m) : m; resize(); } } };
  const settings = createSettings({ stage, act: { prefs, apply, mood: id => change(id), moodNow: () => mood.id, weatherNow: () => weather.id, seasonNow: () => season.id, spots, visit: to => visit(to), birth: () => birth, setBirth: to => setBirth(to), shoot: () => shoot(), book: () => parts.story?.book(), restart: () => parts.story?.restart(), credit: fuji?.credit, hanabi: () => parts.hanabi, help: () => hud.help(), pad: () => pad.name, focus: lock => { gl.domElement.focus({ preventScroll: true }); if (lock) gl.domElement.requestPointerLock?.()?.catch?.(() => {}); } } }); ctx.settings = settings;
  const pad = createGamepad({ stage, body, view, turn, hud, settings, prefs, fx });
  const start = () => { if (playing) return; playing = true; stage.classList.replace('intro', 'playing'); $('meter').classList.add('on'); gl.domElement.focus(); parts.audio?.start(); for (const k of ['sound', 'volume', 'sharp', 'eye']) apply(k); view.snap(); if (failed.length) hud.say('有几处景物没有载入，刷新页面可以补上。', 8); };
  addEventListener('keydown', e => {
    if (!playing || e.metaKey || e.altKey) return;
    const page = { KeyO: undefined, KeyT: 'places', KeyH: 'control', KeyJ: 'letters' }; if (e.code in page) { if (!e.repeat) { body.keys.clear(); settings.toggle(page[e.code]); } return; }
    if (settings.isOpen && !/^Digit|^KeyM$|^Minus$|^Equal$/.test(e.code)) return; // 设置页开着：方向键、空格、回车留给页面自己，Esc 由它关上
    if (game.has(e.code)) { if (!e.repeat) { body.keys.add(e.code); body.press(e.code); } e.preventDefault(); return; }
    if (e.repeat) return;
    if (e.code === 'KeyE' && parts.story?.next()) return; // 正在读信或听人说话：翻到下一句
    if (e.code === 'KeyE') { if (body.state.state === 'sit') body.rise(); else if (body.state.state === 'surf') parts.surf.leave(); else if (body.state.state === 'drive') parts.drive.leave(); else if (body.state.state === 'ride') parts.horses.leave(); else hud.use(); } else if (e.code === 'KeyV') { if (body.state.state === 'drive') parts.drive?.view(); else { settings.set('eye', prefs.eye === 'first' ? 'third' : 'first'); settings.sync('control'); } } else if (e.code === 'KeyG') parts.hanabi?.toggle(); else if (e.code === 'KeyQ' && body.state.state === 'drive') parts.drive.horn(); else if (e.code === 'KeyQ') { fx.emit('call', { pos: body.state.pos }); fx.emit('sound', { id: 'whistle', pos: body.state.pos }); if (body.state.state === 'ground') body.act('wave', 1.2); }
    else if (/^Digit[1-5]$/.test(e.code)) change(['dawn', 'day', 'dusk', 'blue', 'night'][+e.code[5] - 1]); else if (/^(Digit[678]|Minus|Equal)$/.test(e.code)) { const id = { Digit6: 'clear', Digit7: 'snow', Digit8: 'after', Minus: 'rain', Equal: 'wind' }[e.code]; settings.set('weather', id); settings.sync('sky'); } else if (e.code === 'Digit9') { const all = Object.keys(SEASONS), id = all[(all.indexOf(season.id) + 1) % 4]; settings.set('year', id); hud.say(SEASONS[id].name + '天来了。', 3); } else if (e.code === 'Digit0') { settings.set('time', clock.hold ? 'flow' : 'hold'); settings.sync('sky'); hud.say(clock.hold ? '时间停在这一刻。' : '时间又走起来了。', 3); } else if (e.code === 'KeyP') shoot(); else if (e.code === 'KeyR') { spawn(); fx.emit('visit', {}); } else if (e.code === 'KeyM') { settings.set('sound', !prefs.sound); settings.sync('media'); } else if (e.code === 'Escape') { if (photo) setPhoto(false); else if (!parts.story?.shut()) { e.preventDefault(); settings.open(); } }
  });
  addEventListener('keyup', e => body.keys.delete(e.code)); addEventListener('blur', () => body.keys.clear());
  gl.domElement.addEventListener('pointerdown', e => { if (!playing) return; gl.domElement.focus({ preventScroll: true }); drag = true; if (e.pointerType === 'mouse') gl.domElement.requestPointerLock?.()?.catch?.(() => {}); }); addEventListener('pointerup', () => { drag = false; });
  addEventListener('pointermove', e => { if (playing && (document.pointerLockElement === gl.domElement || drag)) view.turn(e.movementX * .0024, e.movementY * .0021); });
  gl.domElement.addEventListener('wheel', e => { e.preventDefault(); view.zoom(Math.exp(e.deltaY * .0011)); }, { passive: false });
  $('open-settings').onclick = () => { body.keys.clear(); settings.open(); }; $('start').onclick = start;
  // 拍照：把当前画面存成图片
  const shoot = () => { draw(); gl.domElement.toBlob(b => { if (!b) return; const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(b), download: `风过青湾_${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.png` }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }); fx.emit('sound', { id: 'shutter', pos: body.state.pos }); };

  if (desk) { $('title').append(quitButton({ id: 'quit' })); desk.onPhoto(ok => hud.say(ok ? '照片存好了，在「图片」里的「风过青湾」文件夹。' : '照片没能存下来，看看磁盘是不是满了。', 4)); }

  // —— 去别的地方 ——
  // 换地方：先盖一层纸色，底下把那边的树、房子、草摆齐了再揭开
  const veil = work => { stage.classList.add('away'); setTimeout(() => { work(); parts.fujitown?.update(0, wind.time.value, true); tick(0); tick(0); stage.classList.remove('away'); }, 300); };
  ctx.putHero = land2; const near = to => Promise.all([parts.fujitown?.sights?.ready(to.x, to.y), parts.kamakura?.ready(to.x, to.y)]), visit = async to => { gl.domElement.focus(); await near(to); veil(() => { land2(to); fx.emit('visit', { to }); }); };
  const marks = []; // 选中的出生地在开场那排里标出来，地点页打开时现画
  const setBirth = (to, look = true) => { birth = to; try { localStorage.setItem(KEEP, to.id); } catch { /* 浏览器不让存就只记这一次 */ } for (const m of marks) m(); if (!playing && look) Promise.resolve(near(to)).then(() => veil(() => { introT = 0; spawn(); })); };
  if (spots.length) {
    // 地点按地区分组：上面一排选地区，下面一排是这个地区的地点
    const from = $('from'), tabs = $('area'), areas = [...new Set(spots.map(q => q.area))]; let shownArea = birth?.area || areas[0]; if (areas.length > 1) { tabs.hidden = false; tabs.append(...areas.map(a => { const b = document.createElement('button'); b.type = 'button'; b.textContent = a; b.onclick = () => { shownArea = a; for (const m of marks) m(); }; marks.push(() => b.setAttribute('aria-pressed', String(shownArea === a))); return b; })); }
    from.hidden = false; from.append(...spots.map(to => { const b = document.createElement('button'); b.type = 'button'; b.textContent = to.name; b.title = to.note; b.setAttribute('role', 'radio'); b.onclick = () => { if (birth !== to) { shownArea = to.area; setBirth(to); } }; marks.push(() => { b.setAttribute('aria-checked', String(birth === to)); b.hidden = areas.length > 1 && to.area !== shownArea; b.tabIndex = birth === to || birth?.area !== shownArea ? 0 : -1; }); return b; }));
    from.addEventListener('keydown', e => { const k = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!k) return; e.preventDefault(); e.stopPropagation(); const i = (spots.indexOf(birth) + k + spots.length) % spots.length; shownArea = spots[i].area; setBirth(spots[i]); from.children[i].focus(); });
    for (const m of marks) m();
  }

  // —— 每帧 ——
  const flat = new THREE.Vector3(), sunAt = new THREE.Vector3(), fwd = new THREE.Vector3(); let free = null, frameNo = 0, stats = {}, introT = 0, still = false;
  const step = dt => {
    pad.update(dt); wind.time.value += dt; weather.update(dt); stepMood(dt); parts.boats?.update(dt, wind.time.value); parts.ropeway?.update(dt, wind.time.value); /* 船和缆车先走，人再走：不然人总比脚下的甲板慢一帧 */ body.update(settings.isOpen ? 0 : dt, view.view); if (body.state.state === 'ground' && (parts.animals?.push?.(body.state.pos) | parts.wild?.push(body.state.pos) | parts.horses?.push(body.state.pos))) body.settle(); drapes.update(dt, wind.time.value); hud.update(dt); parts.village.update(dt, wind.time.value);
    parts.hero.update(dt, body.state); parts.story?.update(playing && !settings.isOpen ? dt : 0); parts.storm?.update(dt, wind.time.value); parts.props?.update(dt, wind.time.value); parts.animals?.update(dt, wind.time.value); parts.wild?.update(dt, wind.time.value); parts.gulls?.update(dt, wind.time.value); parts.wreck?.update(); parts.horses?.update(dt, wind.time.value); if (parts.extra) for (const p of parts.extra) p.update?.(dt, wind.time.value);
    if (free) { camera.position.set(...free.eye); camera.up.set(0, 0, 1); camera.lookAt(...free.look); if (free.roll) camera.rotateZ(free.roll); if (camera.fov !== free.fov) { camera.fov = free.fov; camera.updateProjectionMatrix(); } }
    else if (!playing) { introT += dt; const c = birth?.intro || site.cams.hero, a = Math.sin(introT * .05) * .10, sway = c === site.cams.hero ? 1 : .12; camera.position.set(c.eye[0] + a * 26 * sway, c.eye[1] + a * 10 * sway, c.eye[2] + Math.sin(introT * .07) * .5 * sway); camera.up.set(0, 0, 1); camera.lookAt(...c.look); if (camera.fov !== c.fov) { camera.fov = c.fov; camera.updateProjectionMatrix(); } }
    else { const d = view.update(dt, wind.time.value); parts.hero.group.visible = d > .75; }
    parts.hero.peek?.(!free && playing && view.inside);
    camera.updateMatrixWorld(); stepTrail(dt, body.state.pos, body.state.clearance, body.state.speed); water.update(dt); stepLamps(free || !playing ? camera.position : body.state.pos);
    parts.drive?.update(dt); parts.bus?.update(dt); parts.indoor?.update(dt); parts.onsen?.update(dt, wind.time.value); parts.ginzan?.update(dt, wind.time.value); parts.surf?.update(dt, wind.time.value); parts.deep.update(dt); parts.sealife?.update(dt); parts.fuji?.update(dt, wind.time.value); parts.fujitown?.update(dt, wind.time.value, !!free); parts.sakura?.update(dt, wind.time.value); parts.woods?.update(dt, wind.time.value); parts.sky?.update(dt, wind.time.value); parts.hanabi?.update(dt); parts.fx.update(dt); parts.kamakura?.update(dt); parts.audio?.update(dt);
    camera.getWorldDirection(fwd); flat.copy(fwd).setZ(0); if (flat.lengthSq() < 1e-6) flat.set(1, 0, 0); flat.normalize();
    const agl = camera.position.z - Math.max(terrain.height(camera.position.x, camera.position.y), 0); flora.userData.update(camera, flat, agl);
    // 普通深度远处不够细，海岸线会漏边：离地越高，近裁剪面放得越远，把精度让给远处
    if (!deep) { const n = THREE.MathUtils.clamp(agl * .04, .1, 1); if (Math.abs(n / camera.near - 1) > .05) { camera.near = n; camera.updateProjectionMatrix(); } }
    sunAt.copy(free || !playing ? camera.position : body.state.pos); if (free?.film) sunAt.set(...(free.focus || free.look)); /* 拍片：影子最细的那一圈套在主体身上 */ else if (free || !playing) sunAt.addScaledVector(flat, 14).setZ(terrain.height(sunAt.x, sunAt.y)); sun.update(sunAt, free?.film ? null : flat, !!free?.film || frameNo % 4 === 0); weather.before(sunAt, sun.lights); tracks.update(dt);
  };
  const draw = () => { gl.info.reset(); updateCloudShade(gl); if (!parts.deep.on) { if (free?.film) { water.renderMirror(true); if (water.onStreet()) water.renderMirror(true); } else water.renderMirror(frameNo % 2 === 1); } parts.deep.before(); frameNo++; gl.setRenderTarget(post.target); // 倒影在单数帧、远处投影在双数帧，免得挤在同一帧
     gl.render(scene, camera); parts.deep.after(); sun.publish(); weather.after(); stats = { calls: gl.info.render.calls, tris: gl.info.render.triangles }; post.render(null); };
  const tick = dt => { step(dt); draw(); };
  ctx.idle = () => { if (warm.left) warm.step(playing ? 2 : 9); }; // 标题页上多备一些，进去以后每帧只占两毫秒
  // 贴图没到的东西会先画成黑的（羊、人物），网速慢时要黑很久，所以等齐了再放行
  progress('正在上色…'); if (birth) await near(birth); await tilesReady(); await warm.compile(); sendTiles(gl); meter.disconnect(); clearInterval(watch); got = 0; if ($('error').textContent === STUCK) $('error').hidden = true;
  spawn(); apply('time', query.get('time') || prefs.time); apply('year', query.get('season') || prefs.year); setMood(query.get('mood') || 'day'); for (const k of ['pace', 'brolly', 'input']) apply(k); if (query.get('weather') in weather.names) setWeather(query.get('weather'), true); else apply('weather'); progress('走进山谷'); $('start').disabled = false; tick(0); tick(0);
  let prev = performance.now(), frames = 0, at = prev, fps = 0, slow = 0, fast = 0;
  const frame = now => {
    requestAnimationFrame(frame); const gap = now - prev, dt = Math.min(.05, Math.max(0, gap / 1000)); prev = now; if (document.hidden || still) return; tick(dt); ctx.idle();
    // 窗口被挡住或切走时浏览器会把刷新压到每秒一次，那不是卡顿，不能据此把画面调糊
    if (gap > 250) { frames = slow = fast = 0; at = now; return; }
    if (++frames && now - at > 500) {
      fps = frames * 1000 / (now - at); frames = 0; at = now; const s = body.state; $('speed').textContent = s.speed > .3 ? `${(s.speed * 3.6).toFixed(0)} 公里/时` : ''; $('alt').textContent = s.state === 'fly' ? `离地 ${s.clearance.toFixed(0)} 米` : s.state === 'dive' ? `水深 ${s.depth.toFixed(1)} 米` : '';
      if (fps < 46) { slow++; fast = 0; } else if (fps > 58) { fast++; slow = 0; } else slow = fast = 0; const max = Math.min(devicePixelRatio || 1, 2);
      if (prefs.sharp !== 'auto') slow = fast = 0; else if (slow >= 3 && ratio > .8) { ratio = Math.max(.8, ratio * .88); slow = 0; resize(); } else if (fast >= 6 && ratio < max) { ratio = Math.min(max, ratio * 1.06); fast = 0; resize(); }
    }
  };
  requestAnimationFrame(frame);
  if (query.get('auto') === '1') start();

  window.__roam = {
    ready: true, spots, visit, setBirth, get birth() { return birth; }, ctx, body, view, parts, hud, failed, start, change, settings, veil, setWeather, tick, step, draw, flora, land,
    freeze: v => { still = v; }, frame: () => frameNo, size: (w, h) => { fixed = w ? [w, h] : null; resize(); },
    // 固定机位：cam([眼],[看],fov)，不给参数则恢复跟随
    cam: (eye, look, fov = 50) => { free = eye ? { eye, look, fov } : null; for (let i = 0; i < 4; i++) tick(0); return true; },
    // 宣传片（film.js）逐帧给机位：{ eye, look, fov, roll, focus 影子对着哪, film: true }；给空值恢复跟随
    rig: f => { free = f; },
    film: name => import('./film.js').then(m => m.createFilm(window.__roam, name)),
    // 模拟按键走 seconds 秒
    play: (keys, seconds, hz = 60) => { keys.forEach(k => { body.keys.add(k); body.press(k); }); for (let i = 0; i < seconds * hz; i++) step(1 / hz); keys.forEach(k => body.keys.delete(k)); tick(1 / hz); return __roam.state(); },
    bench: (n = 30) => { const c = gl.getContext(), px = new Uint8Array(4); tick(.016); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); const t = performance.now(); let cpu = 0; for (let i = 0; i < n; i++) { const a = performance.now(); step(.016); cpu += performance.now() - a; draw(); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); } return { ms: +((performance.now() - t) / n).toFixed(2), stepMs: +(cpu / n).toFixed(2), ...stats, size: [gl.domElement.width, gl.domElement.height] }; },
    state: () => { const s = body.state; return { state: s.state, pos: s.pos.toArray().map(v => +v.toFixed(2)), yaw: +s.yaw.toFixed(2), speed: +s.speed.toFixed(2), vz: +s.vz.toFixed(2), clearance: +s.clearance.toFixed(2), wade: +s.wade.toFixed(2), deck: s.deck, near: hud.near ? (typeof hud.near.label === 'function' ? hud.near.label() : hud.near.label) : null, fps: +fps.toFixed(0), ratio: +ratio.toFixed(2), mood: mood.id, colliders: colliders.stats, ...stats }; },
  };
}

// 天空模块没起来时的底：三段渐变
function plainSky() {
  const m = new THREE.Mesh(new THREE.SphereGeometry(20000, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: bindLight({}), vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); }',
    fragmentShader: `uniform vec3 wbSkyTop, wbSkyMid, wbSkyLow; varying vec3 vD; void main() { float h = normalize(vD).z; gl_FragColor = vec4(mix(mix(wbSkyLow, wbSkyMid, smoothstep(0.0, .28, h)), wbSkyTop, smoothstep(.22, .85, h)), 1.0);
      #include <colorspace_fragment>
    }` })); m.frustumCulled = false; m.renderOrder = -10; return m;
}
// 主角模型没起来时的占位
function stand(scene) { const g = new THREE.Group(), m = new THREE.Mesh(new THREE.CapsuleGeometry(.25, .95, 6, 12).rotateX(Math.PI / 2).translate(0, 0, .72), new THREE.MeshBasicMaterial({ color: '#DF9E32' })); m.castShadow = true; g.add(m); scene.add(g); return { group: g, update: (dt, s) => { g.position.copy(s.pos); g.rotation.z = s.yaw; } }; }

main().catch(e => { clearInterval(watch); console.error('漫游模式：', e); $('error').hidden = false; $('error').textContent = '画面没能启动（' + why(e).slice(0, 160) + '）。' + (desk ? '请按 F5 重试；还是不行，先更新显卡驱动，再看看「使用说明.txt」里的兼容启动。' : '请先刷新重试；还是不行，就换支持 WebGL 2 的 Chrome 或 Edge 打开。'); });
