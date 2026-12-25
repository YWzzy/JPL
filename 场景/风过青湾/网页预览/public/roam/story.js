import * as THREE from 'three';
import { get } from '../bin.js';
import { loadPack, build } from './pack.js';
import { light, mood, clock, season, setSeason, bindLight, lightGLSL } from './light.js';
import { createWindBand, FROM, TO, TOWER, DIR } from './windband.js';
import { aimBone } from './storm.js';
import { cap as keyCap } from './keys.js';

// 六封信：禾婆写给山那边的阿渡的信，一直没人取。你背着他留下的风翼，把两边的信送到。
// 剧情是一条线（ORDER），走到哪一步记在浏览器里；世界该是什么样子全部由这一步推出来（refresh、cast、setLamps），刷新以后也对得上。
// 文案、地点在 story.json；剧本见 美术参考/六封信_剧本.md。没有失败，没有倒计时，不接信也能照常玩。
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, TAU = Math.PI * 2, KEEP = 'windbay-letters', wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), yawTo = (dx, dy) => Math.atan2(dx, -dy); // yawTo：动物模型朝 -Y 为 0
const ORDER = ['mail0', 'bread1', 'bread2', 'mail1', 'lamb1', 'lamb2', 'mail2', 'bough1', 'bough2', 'bough3', 'mail3', 'brolly1', 'brolly2', 'mail4', 'boat', 'dive', 'reply', 'mail5', 'lamps', 'tower', 'sit', 'night', 'bottle8', 'mail8', 'free'];
const MAIL = { mail0: [[0, 1], 'bread1'], mail1: [[2], 'lamb1'], mail2: [[3], 'bough1'], mail3: [[4], 'brolly1'], mail4: [[5], 'boat'], mail5: [[6], 'lamps'], mail8: [[7], 'free'] }; // 哪一步拆哪几封、拆完去哪一步
const fresh = () => ({ v: 1, step: 'mail0', ready: true, read: 0, got: [], lit: [], note: false });
const load = () => { try { const s = JSON.parse(localStorage.getItem(KEEP)); return s?.v === 1 && ORDER.includes(s.step) ? { ...fresh(), ...s } : fresh(); } catch { return fresh(); } };
const seeded = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

export async function createStory(ctx) {
  const [T, pack] = await Promise.all([get('./story.json', import.meta.url).then(r => r.json()), loadPack('letters')]), { parts, hero, body, fx, terrain, scene, colliders, interact, camera } = ctx, { props, animals, boats } = parts, f = terrain.fuji, A = T.at, OLD = props.table.letters;
  const group = new THREE.Group(); group.name = '六封信'; scene.add(group); const band = f ? createWindBand(ctx) : null, flock = animals.flock, dog = animals.dog, man = animals.man;
  let S = load(), stepT = 0, hinted = false, began = false; const at = id => ORDER.indexOf(id), reach = id => at(S.step) >= at(id), past = id => at(S.step) > at(id), is = (...ids) => ids.includes(S.step), save = () => { try { localStorage.setItem(KEEP, JSON.stringify(S)); } catch { /* 不让存就只记这一次 */ } };
  const dark = () => mood.id === 'blue' || mood.id === 'night', bright = () => mood.id === 'day' || mood.id === 'dawn', rainy = () => ctx.weather.id === 'rain', gap = (x, y) => Math.hypot(hero.pos.x - x, hero.pos.y - y), sound = (id, pos, gain = 1, far) => fx.emit('sound', { id, pos, gain, far }), tell = (t, s) => ctx.say(t, s), ground = (x, y) => terrain.height(x, y), wet = (x, y) => { const w = terrain.water(x, y); return w > terrain.NONE + 1 && w > terrain.height(x, y) + .05; };
  const timers = [], soon = (t, run) => timers.push({ t, run }), blowTo = (x, y, n = 14) => { const dx = x - hero.pos.x, dy = y - hero.pos.y, l = Math.hypot(dx, dy) || 1; fx.emit('petals', { pos: V(hero.pos.x, hero.pos.y, hero.pos.z + .8), n, v: { x: dx / l * 17, y: dy / l * 17, z: 3 } }); };

  // ---------------------------------------------------------------- 信纸、对话
  const paper = document.createElement('button'), stage = document.getElementById('stage'), sayBox = document.getElementById('say'); Object.assign(paper, { id: 'letter', type: 'button', hidden: true, tabIndex: -1 }); paper.setAttribute('aria-live', 'polite'); stage.append(paper);
  let pages = [], turned = null; const readAt = V(), mk = (tag, text, ...kids) => { const e = document.createElement(tag); e.append(...(text ? [text] : []), ...kids); return e; };
  const draw = () => { const p = pages[0], key = keyCap('E'); paper.replaceChildren(mk('small', p.small), ...p.lines.map(t => mk('p', t)), ...(p.note ? [mk('small', p.note)] : []), mk('footer', '', ...(ctx.hudTouch?.() ? [] : [key]), pages.length > 1 ? '下一封' : '收好')); paper.hidden = true; void paper.offsetWidth; paper.hidden = false; sound('paper', hero.pos, .7); };
  const unfold = (list, done) => { finish(); pages = list; turned = done || null; readAt.copy(hero.pos); stage.classList.add('reading'); draw(); };
  const finish = () => { if (!pages.length) return false; pages = []; paper.hidden = true; stage.classList.remove('reading'); const run = turned; turned = null; run?.(); return true; };
  const leaf = () => { if (!pages.length) return false; if (pages.length > 1) { pages.shift(); draw(); } else finish(); return true; };
  paper.onclick = leaf;
  const lines = i => [OLD[T.letters[i].old], ...(T.letters[i].more || [])], letter = (list, done) => unfold(list.map(i => ({ small: [T.letters[i].name, T.letters[i].to].filter(Boolean).join('　'), lines: lines(i), note: T.letters[i].note })), done);
  let queue = [], left = 0, full = 0, talking = false, talked = null; const speak = (list, done) => { if (talked) { const run = talked; talked = null; run(); } queue = [].concat(list); talked = done || null; utter(); }; // 连着说几句，按 E 可以催下一句
  const utter = () => { if (!queue.length) { talking = false; const run = talked; talked = null; run?.(); return; } talking = true; const t = queue.shift(); left = full = 1.7 + t.length * .15; tell(t, left + .3); };

  // ---------------------------------------------------------------- 摆出来的东西
  const V2 = V(), Q = new THREE.Quaternion(), E = new THREE.Euler(), M = new THREE.Matrix4(), UP = V(0, 0, 1), make = (name, x, y, z, rx = 0, ry = 0, rz = 0, s = 1) => { const g = build(pack.objects[name], { keep: false }); g.position.set(x, y, z); g.rotation.set(rx, ry, rz, 'ZYX'); g.scale.setScalar(s); g.traverse(o => { if (o.isMesh) o.layers.set(ctx.NO_MIRROR); }); g.visible = false; group.add(g); return g; };
  const near = (list, x, y, r = 3) => list.reduce((m, q) => { const d = Math.hypot(q.x - x, q.y - y); return d < m[0] ? [d, q] : m; }, [r, null])[1], things = props.placed.map(me => ({ me, x: me.m.elements[12], y: me.m.elements[13] })), thing = (o, x, y) => near(things.filter(q => q.me.it.o === o), x, y, 6)?.me;
  const seatAt = (x, y, r = 2) => near(interact.items.filter(i => i.pos?.isVector3 && /^坐/.test(i.label)).map(i => ({ x: i.pos.x, y: i.pos.y, i })), x, y, r)?.i;
  const box = thing('MAILBOX', ...A.mailbox), post = box.w(0, -.35, 1), flag = make('Flag', ...box.w(.27, -.10, 1.10).toArray(), 0, 0, box.yaw, 1.7); flag.visible = true; let flagUp = 0;
  const sill = V(...A.sill, ground(...A.sill)), bread = make('Bread', 0, 0, 0), loaf = make('Bread', 0, 0, 0), sun = make('BrollyOpen', 0, 0, 0), cotY = ctx.site.buildings.find(b => b.pack === 'cottage'); { const c = Math.cos(cotY.yaw), n = Math.sin(cotY.yaw), to = (x, y, z) => V(cotY.x + x * c - y * n, cotY.y + x * n + y * c, cotY.z + z); sill.copy(to(-2.02, -2.86, 1.0)); bread.position.copy(sill); bread.rotation.z = cotY.yaw + .12; }
  const warm = { k: 0 }; ctx.addLamp({ pos: V(sill.x + Math.sin(cotY.yaw) * .5, sill.y - Math.cos(cotY.yaw) * .5, sill.z + .4), reach: 6, level: () => warm.k });
  { const [x, y] = A.line; sun.position.set(x, y, ground(x, y) + .50); sun.rotation.set(1.95, .12, 1.25); }
  const sunAt = V(A.line[0], A.line[1], ground(...A.line) + .7);
  // 主角身上：面包提在手里，花枝和收起的伞插在背后。只是挂上去，不动她自己的模型
  const bones = parts.hero.bones || {}, wear = (name, bone, p, r, s = 1) => { const b = bones[bone]; if (!b) return null; const g = build(pack.objects[name], { keep: false }); g.position.set(...p); g.rotation.set(...r); g.scale.setScalar(s); g.visible = false; b.add(g); return g; };
  const held = { bread: wear('Bread', 'hand.L', [.0, -.03, -.15], [.1, 0, 1.4], .82), bough: wear('Bough', 'chest', [.10, .20, -.02], [-.30, .42, 0], .95), brolly: wear('BrollyShut', 'chest', [-.15, .19, -.10], [-.16, -.46, 0], .86) }, open = make('BrollyOpen', 0, 0, 0); let sprung = 0;

  // 五重塔的长椅、山中湖的长椅
  const benchAt = q => seatAt(...q, 4) || { pos: V(q[0], q[1], colliders.floor(q[0], q[1], 1e9, 0) + .455) }, bench = f && benchAt(A.tower), lake = f && benchAt(A.lake), /* 找不到登记过的座位就用原地点顶上，剧情不会断 */ axis = f ? f.pagoda.yaw : 0, on = d => bench ? [bench.pos.x + Math.cos(axis) * d, bench.pos.y + Math.sin(axis) * d, bench.pos.z] : [0, 0, -99];
  const laid = make('Bough', ...on(.70), 1.50, 0, axis - 1.45), cover = make('BrollyCover', ...on(-.42), 0, 0, axis + .08), note = make('Note', ...on(.02), 0, 0, axis + 3.0);
  // 小船边的空瓶、第八只瓶子、海底的七只
  const boat = thing('BOAT', 0, 36), afloat = make('BottleEmpty', 0, 0, 0, 1.35, 0, .6, 1.25), eighth = make('Bottle', 0, 0, 0, 1.3, 0, -.4, 1.25), pier = thing('PIER', ctx.site.pier.x, ctx.site.pier.y), drift = { on: false, x: 0, y: 0, vx: 0, vy: 0, t: 0 }, bob = V();
  const beds = []; if (f) { const R = seeded(7); for (let k = 0; k < 6000 && beds.length < T.replies.length; k++) { const a = R() * TAU, r = Math.sqrt(R()) * A.coral[2], x = A.coral[0] + Math.cos(a) * r, y = A.coral[1] + Math.sin(a) * r, z = ground(x, y), w = terrain.water(x, y); if (!wet(x, y) || w - z < 4.4 || w - z > 9 || beds.some(b => Math.hypot(b.x - x, b.y - y) < 27)) continue; const n = terrain.normal(x, y, V()); if (n.z < .9) continue; beds.push({ x, y, z, w, i: beds.length, g: make('Bottle', x, y, z + .06, 1.05 + R() * .3, R() * .3, R() * TAU, 1.7), p: V(x, y, z + .7), bell: R() * 3 }); } }
  ctx.clear = (x, y) => beds.some(b => Math.abs(b.x - x) < 1.9 && Math.abs(b.y - y) < 1.9);
  // 反光：海底每只瓶子上一颗，水面上对应的地方也闪，从天上和岸边都找得到
  const spark = (() => {
    const n = beds.length * 2 + 1, g = new THREE.InstancedBufferGeometry(), a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(n), 1); a.setUsage(THREE.DynamicDrawUsage); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iA', a); g.setAttribute('iOn', b); g.instanceCount = n;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '瓶子的反光', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: bindLight({}),
      vertexShader: `${lightGLSL} attribute vec4 iA; attribute float iOn; varying vec2 vQ; varying float vA; void main() { vec3 to = cameraPosition - iA.xyz; float d = length(to), beat = pow(.5 + .5 * sin(wbTime * 2.3 + iA.w * 9.0), 5.0) + .35 * pow(.5 + .5 * sin(wbTime * 5.1 + iA.w * 4.0), 9.0); to /= max(d, .01); vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); float top = step(1.5, iOn), size = max(.26, d * mix(.011, .024, top)) * (.5 + .7 * beat); /* iOn：1 海底的，2 水面上的，要从远处看见 */ vQ = position.xy; vA = min(iOn, 1.0) * (.25 + .75 * beat) * (1.0 - smoothstep(wbDive.y > .5 ? 28.0 : 260.0, wbDive.y > .5 ? 60.0 : 560.0, d)); gl_Position = projectionMatrix * viewMatrix * vec4(iA.xyz + (s * position.x + u * position.y) * size + to * .25, 1.0); if (vA < .01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`,
      fragmentShader: `varying vec2 vQ; varying float vA; void main() { vec2 q = abs(vQ); float star = max(0.0, 1.0 - (q.x + q.y * 7.0)) + max(0.0, 1.0 - (q.y + q.x * 7.0)), core = pow(max(0.0, 1.0 - length(vQ)), 3.0); gl_FragColor = vec4(vec3(1.0, .97, .82) * (star * .9 + core * .7) * vA, 1.0);
        #include <colorspace_fragment>
      }` })); m.frustumCulled = false; m.renderOrder = 9; m.layers.set(ctx.NO_MIRROR); group.add(m); beds.forEach((o, i) => { a.setXYZW(i, o.x, o.y, o.z + .32, i * .37); a.setXYZW(i + beds.length, o.x, o.y, o.w + .45, i * .37 + .2); }); return { m, a, b, n };
  })();

  // —— 风车塔顶的大灯 ——
  const mill = parts.village.group.children.find(g => g.name === 'windmill'), cap = new THREE.Box3().setFromObject(mill.userData.parts.AST_WindmillCap), top = V((cap.min.x + cap.max.x) / 2, (cap.min.y + cap.max.y) / 2, cap.max.z), beacon = make('TowerLamp', top.x, top.y, top.z - .12, 0, 0, .3, 1.25); beacon.visible = true; let haloOf; const hand = { at: V() }, glow = { value: 0 }, eye = V(top.x, top.y, top.z + .45);
  { const own = bindLight({ uGlow: glow }), glass = new THREE.ShaderMaterial({ name: '塔灯玻璃', uniforms: own, vertexShader: 'varying vec3 vP, vN; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: `${lightGLSL} uniform float uGlow; varying vec3 vP, vN; void main() { vec3 N = normalize(vN), c = wbHaze(wbPaint(vec3(.62, .58, .44), N, wbVis(vP, N), .5, 0.0, 0.0), vP, cameraPosition); gl_FragColor = vec4(mix(c, vec3(1.0, .80, .42) * 1.15, uGlow), 1.0);
      #include <colorspace_fragment>
    }` }), g = build(pack.objects.TowerLamp_Glass, { keep: false }); g.traverse(o => { if (o.isMesh) { o.material = glass; o.castShadow = false; o.layers.set(ctx.NO_MIRROR); } }); beacon.add(g);
    // 远处也看得见的一点灯火：塔灯，和船头阿渡手里挥着的那盏
    haloOf = (name, at, on, size, far) => { const halo = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ name, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: bindLight({ uGlow: on, uAt: { value: at } }), vertexShader: `${lightGLSL} uniform vec3 uAt; varying vec2 vQ; varying float vD; void main() { vec3 to = cameraPosition - uAt; float d = length(to); to /= max(d, .01); vec3 s = normalize(cross(vec3(0.0, 0.0, 1.0), to)), u = cross(to, s); vQ = position.xy; vD = d; gl_Position = projectionMatrix * viewMatrix * vec4(uAt + (s * position.x + u * position.y) * max(${size.toFixed(2)}, d * ${far.toFixed(4)}) + to * ${(size * .6).toFixed(2)}, 1.0); }`,
      fragmentShader: `${lightGLSL} uniform float uGlow; varying vec2 vQ; varying float vD; void main() { float r = length(vQ), far = smoothstep(120.0, 900.0, vD), ray = max(0.0, 1.0 - (abs(vQ.y) * 26.0 + abs(vQ.x))) + max(0.0, 1.0 - (abs(vQ.x) * 26.0 + abs(vQ.y))) * .6, k = pow(max(0.0, 1.0 - r), 2.4) * .42 + smoothstep(.20, .06, r) * mix(.25, 1.0, far) + ray * .5 * far; gl_FragColor = vec4(vec3(1.0, .70, .32) * k * uGlow * mix(.35, 1.0, wbNight) * (.95 + .05 * sin(wbTime * 3.0)), 1.0);
        #include <colorspace_fragment>
      }` })); halo.frustumCulled = false; halo.renderOrder = 9; halo.layers.set(ctx.NO_MIRROR); halo.name = name; group.add(halo); return halo; }; beacon.halo = haloOf('塔灯光晕', eye, glow, 2.6, .026); hand.halo = haloOf('阿渡的灯', hand.at, { value: 1 }, .9, .012); hand.halo.visible = false; ctx.addLamp({ pos: eye, reach: 13, level: () => glow.value }); }

  // ---------------------------------------------------------------- 全村的灯：三十三盏分七处，每处点一盏，同一条路上的依次亮过去
  const LAMP = props.lamps, plaza = ctx.site.plaza, path = l => ctx.site.paths.reduce((m, w, i) => { for (let k = 0; k + 1 < w.p.length; k++) { const [ax, ay] = w.p[k], [bx, by] = w.p[k + 1], ux = bx - ax, uy = by - ay, t = clamp(((l.pos.x - ax) * ux + (l.pos.y - ay) * uy) / (ux * ux + uy * uy), 0, 1), d = Math.hypot(l.pos.x - ax - ux * t, l.pos.y - ay - uy * t); if (d < m[0]) m = [d, i]; } return m; }, [1e9, 0]);
  const PLACES = 7, PLACE_OF = { 0: 0, 1: 0, 8: 1, 2: 2, 3: 2, 4: 2, 5: 3, 6: 4, 7: 5 }, placeOf = LAMP.map(l => { const [d, i] = path(l); return Math.hypot(l.pos.x - plaza.x, l.pos.y - plaza.y) < plaza.r + .2 ? 2 : d > 10 ? 6 : PLACE_OF[i] ?? 0; }), chain = []; // 进村的路、樱花小路、广场和三户人家、水磨坊路、河东岸、风车路、码头
  for (const l of LAMP) { const i = interact.items.find(q => q.pos?.isVector3 && Math.hypot(q.pos.x - l.pos.x, q.pos.y - l.pos.y) < .01 && typeof q.label === 'function'); if (i) Object.defineProperty(i, 'first', { get: () => S.step === 'lamps' && l.hand !== 1 }); } // 有的灯紧挨着座位，点灯那会儿让灯排在前面
  const setLamps = () => { if (is('mail5', 'lamps')) LAMP.forEach((l, i) => { l.hand = S.lit.includes(placeOf[i]) ? 1 : -1; }); else if (is('tower', 'sit', 'night')) for (const l of LAMP) l.hand = 1; };
  const ignite = (place, from) => { S.lit.push(place); save(); LAMP.map((l, i) => [l.pos.distanceTo(from), l, i]).filter(q => placeOf[q[2]] === place).sort((a, b) => a[0] - b[0]).forEach(([, l], k) => chain.push({ l, t: k * .35 })); };

  // ---------------------------------------------------------------- 小羊、豆苗
  const lamb = flock.all.find(s => s.lamb), turf = lamb.ground, [cx, cy, ca] = A.bridge, cc = Math.cos(ca), cs = Math.sin(ca), along = (x, y) => (x - cx) * cc + (y - cy) * cs, across = (x, y) => (y - cy) * cc - (x - cx) * cs, deck = (x, y) => Math.abs(along(x, y)) < 9.4 && Math.abs(across(x, y)) < 1.7; let follow = 0, cry = 0, dry = { x: 0, y: 0 }, visitAt = 20, tinkle = 0;
  const stray = () => { lamb.ground = (x, y) => colliders.floor(x, y, lamb.z + .7, .6); lamb.x = A.lamb[0]; lamb.y = A.lamb[1]; lamb.z = ground(lamb.x, lamb.y); lamb.v = 0; lamb.lie = lamb.wantLie = 0; lamb.plant(); lamb.st = 'led'; follow = 0; dry = { x: lamb.x, y: lamb.y }; };
  const open2 = (x, y) => deck(x, y) || !wet(x, y);
  lamb.led = (dt, hp) => { // 跟着口哨走：隔着河就先上桥；前面是水就绕一绕
    lamb.wantGraze = lamb.wantLie = 0; const d = Math.hypot(hp.x - lamb.x, hp.y - lamb.y); if (d < 40) lamb.lookAt(hp.x, hp.y, hp.z + 1); else lamb.lookOff();
    if (follow <= 0 || d < 1.7) { lamb.move(dt, 0, lamb.yaw); return; }
    const a = along(lamb.x, lamb.y), h = along(hp.x, hp.y); let tx = hp.x, ty = hp.y, v = d > 7 ? 2.6 : d > 3 ? 1.8 : .9;
    if (deck(lamb.x, lamb.y) && Math.abs(h) > 2) { const s = Math.sign(h) * 10.5; tx = cx + cc * s; ty = cy + cs * s; } else if (a * h < 0 && Math.abs(a) > 8) { const s = Math.sign(a) * 8.8; tx = cx + cc * s; ty = cy + cs * s; if (Math.hypot(tx - lamb.x, ty - lamb.y) < 1.2) { tx = cx; ty = cy; } v = 2.6; }
    let to = Math.atan2(ty - lamb.y, tx - lamb.x); if (!deck(lamb.x, lamb.y)) for (const o of [0, .5, -.5, 1, -1, 1.6, -1.6, 2.3, -2.3]) if (open2(lamb.x + Math.cos(to + o) * 1.7, lamb.y + Math.sin(to + o) * 1.7)) { to += o; break; }
    const face = yawTo(Math.cos(to), Math.sin(to)), e = Math.abs(wrap(face - lamb.yaw)); lamb.move(dt, v * (e > 1.7 ? .2 : 1), face, 3.2); if (lamb.v > 1.5 && (lamb.hopAt -= dt) < 0) { lamb.hopAt = 1.1 + Math.random() * 1.5; lamb.jump(.17, .36); }
  };
  const bell = make('Bell', 0, 0, 0, 0, 0, 0, 1.15); let leg = 0, bark = 0, withMe = false;
  dog.led = dt => { // 豆苗带路：跑一段，回头坐下等你跟上
    const p = dog.p, P = A.dogPath, d = gap(p.x, p.y), q = P[Math.min(leg, P.length - 1)], last = P[P.length - 1], ahead = gap(...last) < Math.hypot(p.x - last[0], p.y - last[1]); /* 你跑到前头去了，它就追上来，不再等 */ p.wantWag = 1; p.wantPant = .8; bark -= dt;
    if (leg >= P.length || (d > 15 && !ahead)) { p.lookAt(hero.pos.x, hero.pos.y, hero.pos.z + 1); p.move(dt, 0, d > 15 ? yawTo(hero.pos.x - p.x, hero.pos.y - p.y) : p.yaw, 3); p.wantSit = p.v < .1 ? 1 : 0; if (bark < 0) { bark = 6; dog.say('bark', .9); } } else { p.lookOff(); if (p.go(dt, q[0], q[1], ahead ? 6.6 : 4.8, 4.4, .9)) leg++; }
  };

  // ---------------------------------------------------------------- 人：阿渡、禾婆、海滩小屋的店主，由 people.js 来画
  const du = { kind: 'GrandpaM', tint: new THREE.Color('#3E6C86'), clip: 'sit', x: 0, y: 0, z: 0, yaw: 0, say: T.people.du }, he = { kind: 'GrandmaF', clip: 'sit', x: 0, y: 0, z: 0, yaw: 0, say: T.people.he }, keeper = { kind: 'CookM', clip: 'idle', x: 0, y: 0, z: 0, yaw: 0, say: T.say.keeper }, list = [], swan = boats?.boats.find(b => b.name === 'SwanShip'), ferry = boats?.boats.find(b => b.name === 'Ferry'); let crossed = false, mate = null, ride = 0;
  const put = (a, x, y, z, yaw, clip) => { Object.assign(a, { x, y, z, yaw }); if (a.wants) a.wants = clip; else a.clip = clip; list.push(a); }, aboard = (a, b, p, turn, clip) => { V2.set(...p).applyMatrix4(b.g.matrix); put(a, V2.x, V2.y, V2.z, b.yaw + turn, clip); };
  const home = thing('BENCH', ...A.bench), homeYaw = home.yaw - Math.PI / 2, homeSeat = s => home.w(s * .40, -.04, .465), lakeYaw = f ? Math.atan2(f.summit[1] - f.views.F06.eye[1], f.summit[0] - f.views.F06.eye[0]) : 0, shoreYaw = Math.atan2(-DIR[1], -DIR[0]);
  const together = () => reach('bottle8') && !dark(), atLake = () => reach('brolly2') && !reach('night') && !swan?.aboard && !(past('brolly2') && mood.id === 'dusk');
  const cast = () => {
    list.length = 0; if (!f) return list; if (deskAt) put(keeper, deskAt.x, deskAt.y, deskAt.z, deskAt.yaw, 'idle');
    if (swan?.aboard && past('brolly2') && !reach('night')) aboard(du, swan, [-.98, -2.8, 3.48], 0, 'sit');
    else if (atLake()) { const up = S.step === 'brolly2' && gap(lake.pos.x, lake.pos.y) < 60, c = Math.cos(lakeYaw), s = Math.sin(lakeYaw); if (up) { const x = lake.pos.x + c * 4.1, y = lake.pos.y + s * 4.1; /* 起身迎到小屋门口 */ put(du, x, y, colliders.floor(x, y, lake.pos.z + .4, .5), Math.atan2(hero.pos.y - y, hero.pos.x - x), talking ? 'talk' : 'idle'); } else put(du, lake.pos.x, lake.pos.y, lake.pos.z - .455, lakeYaw, 'sit'); du.say = T.people.duLake; }
    else if (past('brolly2') && !reach('night') && mood.id === 'dusk') { put(du, bench.pos.x, bench.pos.y, bench.pos.z - .455, axis - Math.PI / 2, 'sit'); du.say = T.people.duTower; }
    else if (S.step === 'night') { du.say = T.people.du; if (crossed) { aboard(du, ferry, bow, 0, 'wave'); const w = Math.sin(ctx.wind.time.value * 3.4) * .55; hand.at.set(du.x - Math.sin(du.yaw) * w, du.y + Math.cos(du.yaw) * w, du.z + 2.05 - Math.abs(w) * .25); } else { const x = A.shore[0] + 2.6, y = A.shore[1] - 1.6; put(du, x, y, ground(x, y), shoreYaw, talking ? 'talk' : 'idle'); } }
    else if (together()) { const a = homeSeat(-1), b = homeSeat(1); put(he, a.x, a.y, a.z - .42, homeYaw, 'sit'); put(du, b.x, b.y, b.z - .42, homeYaw, 'sit'); du.say = T.people.du; }
    return list;
  };
  parts.fujitown?.folk?.guests.set('story', cast); for (const a of parts.fujitown?.folk?.idlers || []) if (a.kind === du.kind && [A.tower, A.lake].some(q => Math.hypot(a.x - q[0], a.y - q[1]) < 90)) a.kind = 'HikerF'; // 阿渡常去的两处，不留长得像他的路人
  for (const [seat, taken] of [[seatAt(home.w(0, 0, 0).x, home.w(0, 0, 0).y), together], [lake, atLake], [bench, () => past('brolly2') && !reach('night') && mood.id === 'dusk']]) if (seat) { const was = seat.when; seat.when = () => !taken() && (!was || was()); } // 有人坐着的长椅不再提示坐下
  const desk = interact.items.find(i => i.label === '借面镜和脚蹼'), rack = interact.items.find(i => typeof i.label === 'function' && /冲浪板/.test(i.label())); let deskAt = null, bow = [0, -18, 5.2];
  if (f && desk) { const dx = desk.pos.x - rack.pos.x, dy = desk.pos.y - rack.pos.y, l = Math.hypot(dx, dy), x = desk.pos.x + dx / l * 1.5, y = desk.pos.y + dy / l * 1.5; deskAt = { x, y, z: colliders.floor(x, y, desk.pos.z + .2, .5), yaw: Math.atan2(desk.pos.y - y, desk.pos.x - x) + .5 }; }
  if (ferry) { const ray = new THREE.Raycaster(V(0, -17.5, 30), V(0, 0, -1)); ferry.g.updateMatrixWorld(true); M.copy(ferry.g.matrixWorld); ray.ray.origin.applyMatrix4(M); ray.ray.direction.transformDirection(M); const hit = ray.intersectObject(ferry.g, true).find(h => h.object.name.startsWith('Ferry')); if (hit) bow = hit.point.applyMatrix4(M.clone().invert()).toArray(); }

  // ---------------------------------------------------------------- 每一步该是什么样子
  let ate = false, asked = false;
  const refresh = () => {
    bread.visible = S.step === 'bread1' || (past('bread2') && mood.id === 'dawn' && !ate); sun.visible = !past('brolly1') && !dark() && !rainy(); cover.visible = !!bench && reach('bough1') && !past('brolly2'); laid.visible = past('bough3'); note.visible = past('bough3') && S.note; bell.visible = past('lamb2'); afloat.visible = S.step === 'boat' || drift.on; eighth.visible = S.step === 'bottle8'; for (const b of beds) b.g.visible = reach('dive') && !S.got.includes(b.i);
    if (held.bread) held.bread.visible = S.step === 'bread2'; if (held.bough) held.bough.visible = is('bough2', 'bough3'); body.canOpen = past('brolly2');
    if (band) band.set(mood.id === 'night' ? (past('reply') ? 'home' : 'off') : reach('bough2') ? 'out' : 'off', reach('bough3')); beds.forEach((b, i) => { const v = b.g.visible ? 1 : 0; spark.b.setX(i, v); spark.b.setX(i + beds.length, v * 2); }); spark.b.setX(spark.n - 1, eighth.visible || S.step === 'boat' ? 1 : 0); spark.b.needsUpdate = true;
  };
  const go = step => { S.step = step; S.ready = is('mail0', 'mail8'); stepT = 0; hinted = asked = false; save(); ENTER[step]?.(); setLamps(); refresh(); ctx.settings?.sync('letters'); if (turns(mood.id)) ctx.change(mood.id); };
  const backAt = id => !!band && past('reply') && id === 'night', turns = id => !!band && backAt(id) !== band.back;
  const met = {}, once = (k, run) => { if (met[k]) return; met[k] = 1; run(); };
  const ENTER = {
    bread1() { warm.t = 4; }, lamb1() { stray(); leg = 0; bark = 1; }, bough2() { delete met.shore; delete met.music; }, dive() { delete met.three; },
    mail5() { S.lit = []; chain.length = 0; sound('gust', hero.pos, .8); }, night() { crossed = false; for (const k of ['ferry', 'tower', 'home']) delete met[k]; if (ferry) { ferry.s = ferryAt - 46; ferry.v = 0; } },
    bottle8() { for (const l of LAMP) l.hand = 0; ctx.swell = 1; ctx.freeTime?.(); },
  };
  const ferryAt = (() => { if (!ferry) return 0; const o = {}; let best = [1e9, 0]; for (let s = 0; s < ferry.route.L; s += 12) { ferry.route.at(s, o); const d = Math.hypot(o.x - A.ferry[0], o.y - A.ferry[1]); if (d < best[0]) best = [d, s]; } return best[1]; })();
  const cross = () => ctx.veil(() => { if (S.step !== 'night') go('night'); else ENTER.night(); ctx.settle('night', 0); ctx.putHero({ x: A.shore[0], y: A.shore[1], yaw: shoreYaw }); soon(1.6, () => speak(T.say.duShore)); });
  const wake = () => ctx.veil(() => { go('bottle8'); ctx.settle('dawn', 0); ctx.putHero({ x: A.wake[0], y: A.wake[1], yaw: Math.atan2(A.bench[1] - A.wake[1], A.bench[0] - A.wake[0]) }); soon(1.2, () => tell(T.say.dawn, 6)); });

  // ---------------------------------------------------------------- 互动
  const add = o => interact.add({ first: 1, radius: 2, ...o }), push = q => body.act('push', .8, q);
  const isMail = () => S.step in MAIL, closed = () => S.step === 'mail2' && !f;
  add({ pos: post, radius: 2, label: () => S.step === 'reply' && S.got.length >= 3 ? '放进回信' : isMail() ? (S.ready ? (S.step === 'mail5' && bright() ? '看信封' : '拆信') : '看信箱') : is('reply') ? '看信箱' : '再看一遍信', action: () => {
    push(post); box.flap?.(true); sound('paper', post, .6);
    if (S.step === 'reply') { if (S.got.length < 3) return tell(T.say.need); tell(T.say.reply, 6.5); smokeGap(); warm.t = 9; sound('heart', post, .8); go('mail5'); return; }
    if (isMail()) { if (!S.ready) return tell(closed() ? T.say.far : T.say.empty); if (S.step === 'mail5' && bright()) { asked = true; return tell(T.say.sealed); } const [which, then] = MAIL[S.step]; letter(which, () => { S.read = Math.max(S.read, which[which.length - 1] + 1); go(then); if (then === 'free') tell(T.say.end, 5); }); return; }
    letter([S.read - 1]);
  } });
  add({ pos: sill, radius: 2.1, label: '拿面包', when: () => bread.visible, action: () => { push(sill); sound('pick', sill, .7); if (S.step === 'bread1') { tell(T.say.bread); go('bread2'); } else { ate = true; refresh(); tell(T.say.breadAgain, 5); } } });
  const manAt = V(man.x, man.y, man.z + 1.2); add({ pos: manAt, radius: 2.8, label: '递面包', when: () => S.step === 'bread2', action: () => { body.act('wave', 1.4, manAt); greet(); sound('heart', manAt, .8); go('mail1'); speak(T.say.shepherd); dog.p.st = 'greet'; dog.p.tm = 14; dog.cool = 60; } });
  const greet = man.greet.bind(man); man.greet = () => { greet(); if (is('lamb1', 'lamb2', 'bough1', 'bough2')) tell(`「${T.hint[S.step]}」`); };
  const treeAt = V(), blooming = () => light.wbYear.value.x > .5; let tree = null; const nearTree = () => { tree = null; let best = 4; parts.sakura?.trees.forEach((t, i) => { const d = Math.hypot(t.x - hero.pos.x, t.y - hero.pos.y) - t.trunk; if (d < best) { best = d; tree = i; treeAt.set(t.x, t.y, t.z + 1); } }); return tree === null ? null : treeAt; };
  add({ pos: () => S.step === 'bough1' ? nearTree() : null, radius: 4, label: () => blooming() ? '折一枝' : '看看枝头', when: () => tree !== null && Math.hypot(treeAt.x - hero.pos.x, treeAt.y - hero.pos.y) < parts.sakura.trees[tree].trunk + 1.6, action: () => { push(treeAt); if (!blooming()) { asked = true; return tell(T.say.bare, 5); } parts.sakura.shake(tree, .5); sound('pick', treeAt); tell(T.say.bough); go('bough2'); } });
  if (bench) {
    const p = bench.pos; add({ pos: p, radius: 2.2, label: '放下花枝', when: () => is('bough2', 'bough3'), action: () => { push(p); sound('rustle', p, .6); go('mail3'); fx.emit('petals', { pos: p, n: 18, v: null }); speak(T.say.bench); } });
    add({ pos: V(...on(.02)), radius: 1.6, label: '看纸条', when: () => note.visible && !met.note, action: () => { met.note = 1; unfold([{ small: '压在小石子底下', lines: [T.say.note] }]); } });
  }
  add({ pos: sunAt, radius: 2.4, label: () => dark() || rainy() ? '找伞' : '收起伞', when: () => S.step === 'brolly1', action: () => { if (rainy()) return tell(T.say.brollyRain); if (dark()) { asked = true; return tell(T.say.brollyDark); } push(sunAt); sound('flutter', sunAt, .5); tell(T.say.brolly); go('brolly2'); } });
  const duAt = V(); add({ pos: () => S.step === 'brolly2' && !talking && list.includes(du) ? duAt.set(du.x, du.y, du.z + .7) : null, radius: 2.6, label: '把伞给他', action: () => { body.act('push', .9, duAt); du.chat = 99; speak(T.say.du, () => { du.chat = 0; go('mail4'); soon(.6, () => tell(ctx.hudTouch?.() ? T.say.brollyHowTouch : T.say.brollyHow, 7)); }); } });
  for (const b of beds) add({ pos: b.p, radius: 2.4, deep: 1, label: '捡起瓶子', when: () => hero.state === 'dive' && b.g.visible, action: () => { S.got.push(b.i); save(); sound('glass', b.p, 1); fx.emit('sound', { id: 'bubble', pos: b.p, gain: .8 }); tell(T.replies[S.got.length - 1], 7); refresh(); ctx.settings?.sync('letters'); if (S.got.length === 3) { if (S.step === 'dive') go('reply'); soon(7.2, () => tell(T.say.three, 5)); } else if (S.got.length === beds.length) soon(7.2, () => tell(T.say.allSeven, 5)); } });
  const deckAt = V(...A.deck, 0); deckAt.z = colliders.floor(A.deck[0], A.deck[1], 1e9, 0) + .7; { const s = seatAt(...A.deck); if (s) deckAt.z = s.pos.z + .3; } add({ pos: deckAt, radius: 2.8, label: '点塔灯', when: () => S.step === 'tower', action: () => { push(deckAt); sound('lamp', deckAt); soon(.9, () => { sound('chime', eye, .8, 200); tell(T.say.tower); go('sit'); }); } });
  const eighthAt = V(); add({ pos: () => S.step === 'bottle8' ? eighthAt : null, radius: 3, label: '捡起瓶子', action: () => { push(eighthAt); sound('glass', eighthAt); unfold([{ small: '第八只瓶子　塞子上刻着「渡」', lines: [T.say.eighth] }], () => go('mail8')); } });

  // 炊烟停一会儿：把主屋那根烟囱的烟团缩没，再放回来
  const smoke = parts.village.group.getObjectByName('炊烟')?.geometry.attributes, puffs = []; if (smoke) for (let i = 0; i < smoke.aAt.count; i++) if (Math.hypot(smoke.aAt.getX(i) - A.house[0], smoke.aAt.getY(i) - A.house[1]) < 5) puffs.push([i, smoke.aInfo.getY(i)]); let hush = 0; const smokeGap = () => { hush = 11; };

  // ---------------------------------------------------------------- 事件
  fx.on('call', () => { if (is('lamb1', 'lamb2')) { const d = gap(lamb.x, lamb.y); if (d < 34) { follow = 30 + Math.random() * 6; lamb.st = 'led'; soon(.5 + d * .03, () => flock.say(lamb, 'lamb', 1)); if (S.step === 'lamb1') go('lamb2'); } } if (past('bread2') && Math.hypot(hero.pos.x - A.house[0], hero.pos.y - A.house[1]) < 220) withMe = true; });
  fx.on('state', e => {
    if (e.to !== 'sit') return; const sat = (t, run) => soon(t, () => { if (hero.state === 'sit') run(); });
    if (S.step === 'boat' && gap(boat.w(0, 0, 0).x, boat.w(0, 0, 0).y) < 3.2) sat(1.2, () => speak([T.say.boat, T.say.drift], () => { drift.on = true; drift.t = 0; go('dive'); }));
    if (S.step === 'bough1' && asked && !blooming()) sat(1.5, () => { ctx.settings?.set('year', 'auto'); setSeason('spring', 7); }); // 坐着等到春天
    if (S.step === 'mail5' && asked && bright()) sat(1.5, () => ctx.change('dusk', 8)); if (S.step === 'brolly1' && asked && dark()) sat(1.5, () => ctx.change('dawn', 8));
    if ((S.step === 'sit' || (S.step === 'night' && !crossed)) && gap(...A.deck) < 2.2) sat(2.4, cross);
  });
  fx.on('visit', () => { if (S.step === 'night') { crossed = false; soon(1.2, () => { if (S.step === 'night') tell(T.say.strayTeleport, 6); }); } });
  fx.on('weather', () => refresh()); fx.on('mood', () => { ate = ate && mood.id === 'dawn'; refresh(); });
  fx.on('brolly', e => { sound('flutter', hero.pos, e.open ? .9 : .5); });

  // ---------------------------------------------------------------- 每帧
  const armTo = V(), rest = V(), q1 = new THREE.Quaternion(), aim = aimBone;
  const float = (g, x, y, t, out) => { const w = wet(x, y) ? terrain.water(x, y) : g.position.z; g.position.set(x, y, w - .03 + Math.sin(t * 1.7) * .025); g.rotation.set(1.35 + Math.sin(t * 1.3) * .12, Math.sin(t * .9) * .15, g.rotation.z); out?.set(x, y, w + .45); };
  const flowAt = (x, y) => { let best = [1e9, 0, 0]; for (let i = 0; i < 14; i++) { const a = i / 14 * TAU, u = x + Math.cos(a) * 5, v = y + Math.sin(a) * 5; if (wet(u, v) && terrain.water(u, v) - terrain.height(u, v) > .3) { const w = terrain.water(u, v); if (w < best[0]) best = [w, Math.cos(a), Math.sin(a)]; } } return best; };
  const seesTower = () => { const c = camera.position, n = 26; for (let i = 1; i < n; i++) { const k = i / n, x = c.x + (eye.x - c.x) * k, y = c.y + (eye.y - c.y) * k; if (terrain.height(x, y) > c.z + (eye.z - c.z) * k) return false; } return true; };
  const HINT_AT = { mail0: A.mailbox, bread1: A.sill, bread2: [man.x, man.y], bough2: FROM, bough3: TOWER, brolly1: A.line, brolly2: A.lake, boat: [0, 36], dive: A.coral, reply: A.mailbox, tower: A.windmill, sit: A.windmill, bottle8: [0, 36], mail8: A.mailbox }; let look = 0, off = 0, shed = 0, wasIn = false;
  const update = dt => {
    band?.update(dt); const t = ctx.wind.time.value, p = hero.pos;
    // 主角身上的东西、撑开的伞：右臂举起来，伞骨一下子绷开
    if (held.brolly) held.brolly.visible = past('brolly1') && !hero.brolly; sprung += ((hero.brolly ? 1 : 0) - sprung) * (1 - Math.exp(-13 * Math.max(dt, .001))); open.visible = sprung > .04;
    if (open.visible) { const lean = Math.sin(t * 1.9) * .05, side = armTo.set(Math.sin(hero.yaw), -Math.cos(hero.yaw), 0); if (hero.brolly) { const d = side.multiplyScalar(.20).add(V2.set(Math.cos(hero.yaw) * .16, Math.sin(hero.yaw) * .16, 1)).normalize().clone(); aim(bones['arm.R'], bones['fore.R'], d); aim(bones['fore.R'], bones['hand.R'], d.set(Math.cos(hero.yaw) * .12, Math.sin(hero.yaw) * .12, 1).normalize()); } (bones['hand.R'] || parts.hero.group).getWorldPosition(open.position); open.rotation.set(lean + clamp(hero.vel.y * -.03, -.2, .2), clamp(hero.vel.x * .03, -.2, .2) + lean * .6, hero.yaw); open.scale.set(sprung, sprung, 1).multiplyScalar(1.12); }
    flagUp += ((isMail() && S.ready ? 1 : 0) - flagUp) * (1 - Math.exp(-4 * dt)); flag.rotation.set(0, (1 - flagUp) * 1.72 + Math.sin(t * 5) * .02 * flagUp, box.yaw);
    warm.t = Math.max(0, (warm.t || 0) - dt); warm.k += ((warm.t > 0 ? .75 + .25 * Math.sin(t * 5) : 0) - warm.k) * Math.min(1, dt * 4);
    const lit = past('tower') && (dark() || mood.id === 'dusk') ? 1 : 0; glow.value += (lit - glow.value) * Math.min(1, dt * 1.4); beacon.halo.visible = glow.value > .01; hand.halo.visible = S.step === 'night' && crossed;
    if (drift.on) { const [, vx, vy] = flowAt(drift.x, drift.y); drift.vx += (vx - drift.vx) * dt; drift.vy += (vy - drift.vy) * dt; const nx = drift.x + drift.vx * dt * 1.2, ny = drift.y + drift.vy * dt * 1.2; if (wet(nx, ny)) { drift.x = nx; drift.y = ny; } float(afloat, drift.x, drift.y, t); if ((drift.t += dt) > 45) { drift.on = false; refresh(); } } else if (afloat.visible) { const q = boat.w(1.05, .55, 0); drift.x = q.x; drift.y = q.y; float(afloat, q.x, q.y, t, bob); spark.a.setXYZW(spark.n - 1, q.x, q.y, bob.z, .5); spark.a.needsUpdate = true; }
    if (eighth.visible) { const q = pier.w(1.35, -5.6, 0); float(eighth, q.x, q.y, t, eighthAt); spark.a.setXYZW(spark.n - 1, q.x, q.y, eighthAt.z, .5); spark.a.needsUpdate = true; }
    if (hush > 0 && puffs.length) { hush -= dt; const k = hush <= 0 ? 1 : 1 - Math.min(1, (11 - hush) / 1.5) * Math.min(1, hush / 2); for (const [i, v] of puffs) smoke.aInfo.setY(i, v * k); smoke.aInfo.needsUpdate = true; }
    if (!dt) return;

    if (!began) { began = true; resume(); } stepT += dt; for (let i = timers.length - 1; i >= 0; i--) if ((timers[i].t -= dt) <= 0) { const [o] = timers.splice(i, 1); o.run(); }
    if (talking && (left -= dt) <= 0) utter(); if (pages.length && p.distanceTo(readAt) > 3.4) finish();
    // 下一封什么时候到：离开过信箱六十米，或者坐下歇过一次
    if (isMail() && !S.ready && !closed() && !talking && stepT > 9 && (gap(...A.mailbox) > 60 || hero.state === 'sit')) { S.ready = true; stepT = 0; save(); sound('sheepbell', post, 1, 130); soon(.8, () => tell(T.say.call)); ctx.settings?.sync('letters'); }
    if (S.step === 'mail0') once('call', () => soon(15, () => { if (S.step === 'mail0' && !pages.length) { tell(T.say.call); blowTo(...A.mailbox); } }));
    if (stepT > 180 && !hinted && !talking && !pages.length && !(isMail() && !S.ready)) { hinted = true; const h = T.hint[isMail() && !T.hint[S.step] ? 'mail8' : S.step]; if (h) { tell(h, 5.5); const q = S.step === 'lamb1' ? [lamb.x, lamb.y] : HINT_AT[S.step] || (isMail() ? A.mailbox : null); if (q) blowTo(...q, 26); } }

    STEP[S.step]?.(dt, t);
    if (chain.length) for (let i = chain.length - 1; i >= 0; i--) if ((chain[i].t -= dt) <= 0) { const { l } = chain[i]; chain.splice(i, 1); l.hand = 1; sound('lamp', l.pos, .7, 60); }
    // 小羊的铃铛；认得你以后，走近了会自己跑过来
    if (bell.visible) { const k = lamb.scale; bell.position.set(lamb.x + Math.sin(lamb.yaw) * .225 * k, lamb.y - Math.cos(lamb.yaw) * .225 * k, lamb.z + lamb.bob + (.365 - .10 * lamb.graze - .16 * lamb.lie) * k); bell.rotation.set(Math.sin(t * 7) * .25 * lamb.act, 0, lamb.yaw); const d = gap(lamb.x, lamb.y); visitAt -= dt; if (visitAt < 0 && d < 12 && d > 2.5 && hero.state === 'ground' && ['graze', 'look', 'walk', 'play'].includes(lamb.st)) { visitAt = 26; lamb.st = 'follow'; lamb.tm = 9; lamb.delay = .3; lamb.ring = 0; lamb.answer = .8; } if ((tinkle -= dt) < 0 && lamb.v > .5 && d < 24) { tinkle = 2.4; sound('sheepbell', bell.position, .28, 26); } }
    if (withMe) { const q = dog.p, d = gap(q.x, q.y); if (Math.hypot(p.x - A.house[0], p.y - A.house[1]) > 260) withMe = false; else if (q.st === 'heel') q.tm = 10; else if ((q.st === 'patrol' || q.st === 'watch') && hero.state === 'ground' && d < 120) { q.st = 'greet'; q.tm = 25; } }
    if (reach('dive') && gap(A.coral[0], A.coral[1]) < 190) for (const b of beds) if (b.g.visible) { const d = Math.hypot(b.x - p.x, b.y - p.y, b.z - p.z); if (d < 15 && (b.bell -= dt) < 0) { b.bell = 2.6 + Math.random() * 1.6; sound('glass', b.p, .55); } }
    if (past('bough3') && !S.note && gap(...A.tower) > 300) { S.note = true; save(); refresh(); }
    if (swan?.aboard && past('brolly2') && !reach('night')) { if (!mate) { mate = swan.crew.shift(); ride = 0; } const was = ride; ride += dt; if (was < 24 && ride >= 24) tell(T.say.ship, 5); } else if (mate) { swan.crew.unshift(mate); mate = null; }
    if (hero.brolly) { hero.vel.x += ctx.wind.dir.value.x * 1.6 * dt; hero.vel.y += ctx.wind.dir.value.y * 1.6 * dt; } // 撑着伞，会被风带着走一点
    if (band) { const inBand = band.state.k > .5; if (inBand && !wasIn) fx.emit('music'); wasIn = inBand; if (S.step !== 'night') ctx.swell = 1 + .35 * band.state.k; }
  };
  const STEP = {
    lamb1(dt) { herd(dt); if (dog.p.st !== 'led' && dog.p.st !== 'pet') dog.p.st = 'led'; }, lamb2(dt) { herd(dt); if (dog.p.st === 'led') { dog.p.st = 'patrol'; dog.p.tm = 3; dog.dir ||= 1; }
      if (flock.inside(lamb.x, lamb.y, 1.35)) { lamb.ground = turf; lamb.st = 'come'; lamb.tm = 14; lamb.jump(.24, .4); soon(.7, () => lamb.jump(.24, .4)); if (lamb.mom) flock.say(lamb.mom, 'baa', 1); flock.love?.(lamb); go('mail2'); soon(1.6, () => speak(T.say.lamb)); } },
    bough2(dt) {
      petal(dt); const b = band?.state; if (!b) return; if (gap(...FROM) < 150) once('shore', () => tell(T.say.shore, 5.5));
      if (hero.state === 'fly' && b.along > 150 && b.along < b.L - 450 && !b.inside && met.shore) { if ((off += dt) > 3) { off = 1.9; const q = band.toward(); fx.emit('petals', { pos: V(hero.pos.x, hero.pos.y, hero.pos.z + .5), n: 10, v: { x: q.x * 22, y: q.y * 22, z: 2 } }); } } else off = 0;
      if (gap(...TO) < 400) { go('bough3'); tell(T.say.landfall, 6); blowTo(...TOWER, 40); }
    }, bough3: dt => petal(dt),
    lamps() {
      for (let i = 0; i < LAMP.length; i++) { const l = LAMP[i], g = placeOf[i]; if (S.lit.includes(g)) continue; if (hero.state === 'fly' && l.pos.distanceTo(hero.pos) < 5) l.hand = 1; if (l.hand === 1) ignite(g, l.pos); }
      if (S.lit.length >= PLACES && !chain.length && !talking) { go('tower'); soon(.8, () => tell(T.say.groups, 5)); }
    },
    night(dt) {
      clock.hold = true; const b = band.state, F = ferry.g.position, d = Math.hypot(hero.pos.x - F.x, hero.pos.y - F.y, hero.pos.z - F.z); if (hero.state === 'fly' && b.along < b.L - 160 && b.along > 0 && Math.abs(b.across) < 1200) crossed = true;
      if (gap(...A.ferry) > 750 && !met.ferry) ferry.wait = Math.max(ferry.wait, .5); if (crossed && d < 150) once('ferry', () => { sound('shiphorn', V(F.x, F.y, F.z + 8), 1); tell(T.say.ferry, 4.5); });
      if ((look -= dt) < 0) { look = .4; if (crossed && !met.tower && b.along < b.L - 500 && seesTower()) once('tower', () => { ctx.swell = 1.6; fx.emit('music'); tell(T.say.seeTower, 4.5); }); if (crossed && !met.home && Math.hypot(hero.pos.x - A.house[0], hero.pos.y - A.house[1]) < 700) once('home', () => { ctx.swell = 2.1; fx.emit('music'); tell(T.say.seeHome, 5); }); }
      if (!crossed) ctx.swell = 1; if (crossed && hero.state === 'ground' && gap(...A.house) < 15 && !stage.classList.contains('away')) { crossed = false; wake(); }
    },
  };
  function petal(dt) { if ((shed -= dt) < 0) { shed = hero.speed > 1 ? .42 : 1.3; fx.emit('petals', { pos: V(hero.pos.x, hero.pos.y, hero.pos.z + 1.1), n: 1, v: null }); } }
  function herd(dt) { // 走散的小羊：不许它自己跑回家，也不让它掉进河里
    if (!['led', 'flee', 'pet'].includes(lamb.st)) lamb.st = 'led'; follow -= dt; if (open2(lamb.x, lamb.y)) { dry.x = lamb.x; dry.y = lamb.y; } else { lamb.x = dry.x; lamb.y = dry.y; lamb.v = 0; lamb.plant(); }
    if ((cry -= dt) < 0) { cry = 6; const d = gap(lamb.x, lamb.y); if (d < 60) { sound('lamb', V(lamb.x, lamb.y, lamb.z + .5), 1.3, 75); lamb.open = 1; } }
  }
  // 接着上次那一步的开头继续
  function resume() { if (S.step === 'lamb2') S.step = 'lamb1'; if (S.step === 'lamb1') ENTER.lamb1(); if (S.step === 'night') { ENTER.night(); } setLamps(); band?.flip(backAt(mood.id)); refresh(); }

  refresh();
  return {
    group, band, get state() { return S; }, go, update, lamb, dog, beds, lamps: placeOf, people: cast, seesTower,
    // 按 E：先翻信纸、催下一句话；没有这两件事才轮到互动
    next() { if (leaf()) return true; if (talking && (queue.length || talked) && full - left > .35) { sayBox.hidden = true; utter(); return true; } return false; }, shut: finish,
    turns, blow(id) { band?.flip(backAt(id)); refresh(); },
    book() { const wait = isMail() && !S.ready; return { now: wait ? (closed() ? T.say.far : T.now.wait) : isMail() && !T.now[S.step] ? T.now.mail : T.now[S.step], read: T.letters.slice(0, S.read).map((l, i) => ({ name: l.name, lines: lines(i) })).reverse(), replies: S.got.map((_, i) => T.replies[i]).concat(past('bottle8') ? [T.say.eighth] : []), bottles: T.replies.length + 1 }; },
    restart() { S = fresh(); for (const l of LAMP) l.hand = 0; chain.length = timers.length = 0; for (const k in met) delete met[k]; lamb.ground = turf; if (['led'].includes(lamb.st)) lamb.st = 'back'; crossed = withMe = drift.on = false; ctx.swell = 1; ctx.freeTime?.(); go('mail0'); },
  };
}
