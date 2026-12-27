// 能走进去的三栋（便利店、咖啡店、民房）：外壳、室内、印刷货品、会自己开的门、碰撞、座位、几句交互。模型来自 场景/镰仓/scripts/rooms.py，每栋一套自己的坐标，摆放位置在 rooms.json 的 place 里。
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = t => t * t * (3 - 2 * t);
const turnM = (a, m = new THREE.Matrix3()) => { const c = Math.cos(a), s = Math.sin(a); return m.set(c, -s, 0, s, c, 0, 0, 0, 1); };
const SEE = { goods: 48, inside: 95 }, TUBES = 24; // 远了先收货品，再收室内；外壳一直在

const detail = `
  // 室内几样料：地砖、木地板、木纹、吊顶板、布、卫浴砖、榻榻米。l 是本地坐标，返回凹凸高度（米），gl 是光滑度
  float rmSurf(int id, vec3 l, vec3 n, float d, inout vec3 a, inout float gl) {
    float f = 1.0 - smoothstep(5.0, 22.0, d), h = 0.0;
    vec2 q = abs(n.z) > .6 ? l.xy : abs(n.x) > .6 ? l.yz : l.xz;
    if (id == 30) { vec2 c = floor(q / .6), w = abs(fract(q / .6) - .5) * .6; float j = 1.0 - smoothstep(.0015, .004 + d * .0008, .30 - max(w.x, w.y)); a *= (.96 + .07 * kmH2(c)) * (1.0 - .32 * j * f); a *= .97 + .06 * kmN(l * 26.0) * f; gl = .72 - .5 * j; h = -.0012 * j; }
    else if (id == 31) { float r = floor(q.y / .12), o = kmH2(vec2(r, 3.0)) * 1.8, s = floor((q.x + o) / 1.8); float e = min(fract(q.y / .12), 1.0 - fract(q.y / .12)) * .12, g = min(fract((q.x + o) / 1.8), 1.0 - fract((q.x + o) / 1.8)) * 1.8, j = 1.0 - smoothstep(.0006, .0022 + d * .0006, min(e, g)); a *= .80 + .36 * kmH2(vec2(r, s)); a *= .90 + .20 * kmN(vec3(q.x * 3.0, q.y * 70.0, r)) * f; a *= 1.0 - .45 * j * f; gl = .46 - .3 * j; h = -.0010 * j; }
    else if (id == 33) { float k = kmN(vec3(q.x * 4.0, q.y * 60.0, l.x * 3.0)) * .6 + kmN(vec3(q.x * 9.0, q.y * 140.0, 1.0)) * .4; a *= 1.0 + (.30 * k - .15) * f; gl = .34; h = .0002 * k; }
    else if (id == 34) { vec2 w = abs(fract(l.xy / vec2(.91, .455)) - .5) * vec2(.91, .455); float j = 1.0 - smoothstep(.002, .005 + d * .0008, min(.455 - w.x, .2275 - w.y)); a *= 1.0 - .16 * j * f; a *= 1.0 - .10 * smoothstep(.62, .75, kmN(l * 120.0)) * (1.0 - smoothstep(1.0, 6.0, d)); gl = .03; }
    else if (id == 35) { float k = sin(q.x * 1500.0) * sin(q.y * 1500.0) * (1.0 - smoothstep(.6, 2.5, d)); a *= .95 + .08 * kmN(l * 18.0) + .05 * k; gl = .0; h = .0004 * kmN(l * 40.0); }
    else if (id == 37) { vec2 w = abs(fract(q / .10) - .5) * .10; float j = 1.0 - smoothstep(.0012, .003 + d * .0008, .05 - max(w.x, w.y)); a *= 1.0 - .22 * j * f; gl = .62 - .4 * j; h = -.0010 * j; }
    else if (id == 38) { a *= .90 + .16 * sin(l.x * 900.0) * (1.0 - smoothstep(.8, 3.0, d)) + .10 * kmN(vec3(l.x * 90.0, l.y * 4.0, 1.0)) * f; gl = .10; }
    return h; }
`;

/** ctx：漫游页给的主角、碰撞、交互；K：kamakura.js 传来的写实街区工具（材质、坐标、父节点） */
export function createRooms(ctx, K) {
  const { base, get, fetchBin, propMat, bind, litGLSL, detailGLSL, km, toWorld, toLocal, O, YAW, parent, NO_MIRROR } = K, houses = [], tex = { value: null }, still = { value: turnM(YAW) };
  km.kmEye ||= { value: 1 };

  // k：1 漆面 4 常亮的灯 5 透明玻璃 8 印刷品，其余粗糙。白天室内灯按每间自己的 uLit 亮着，夜里全亮
  const roomMat = (k, H, uR = still) => new THREE.ShaderMaterial({ name: '镰仓室内/' + k, side: k === 8 ? THREE.DoubleSide : THREE.FrontSide, defines: { KIND: k, TUBES }, uniforms: bind({ uR, uLit: H.lit, uTex: tex, uAt: H.at, uTube: H.tube, uTubeZ: H.tubeZ }), transparent: k === 5, depthWrite: k !== 5,
    vertexShader: `attribute vec4 aAlb, aLamp; attribute vec3 aNor; uniform mat3 uR; uniform vec3 kmO; uniform vec2 kmUX, kmUY; varying vec3 vL, vP, vN, vAlb, vLamp; varying vec2 vUv; varying float vSky; flat varying int vId;
      #if KIND == 8
        attribute vec2 aUv;
      #endif
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vec3 e = w.xyz - kmO; vL = vec3(dot(e.xy, kmUX), dot(e.xy, kmUY), e.z); vN = uR * aNor; vAlb = pow(aAlb.rgb, vec3(2.2)); vSky = aAlb.a * aAlb.a * 1.6; vLamp = aLamp.rgb * aLamp.rgb * 6.0; vId = int(aLamp.a * 255.0 + .5); vUv = vec2(0.0);
      #if KIND == 8
        vUv = aUv;
      #endif
      gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: litGLSL + detailGLSL + detail + `varying vec3 vL, vP, vN, vAlb, vLamp; varying vec2 vUv; varying float vSky; flat varying int vId; uniform float uLit, uTubeZ; uniform vec3 uAt; uniform vec4 uTube[TUBES]; uniform sampler2D uTex;
      void main() {
        vec3 l = vL; /* 三栋都整个在屏障里，不写 discard：苹果显卡上写了就没有遮挡剔除 */ vec3 N = normalize(vN), a = vAlb; if (!gl_FrontFacing) N = -N; float d = distance(cameraPosition, vP), on = max(kmLamp, uLit), sky = .20 + vSky * .80; vec3 lamp = vLamp * .72 + vec3(1.0, .86, .68) * .13; /* 顶点上烤的光在暗处有颗粒，掺一层匀的反射光 */ vec3 V = normalize(cameraPosition - vP);
        #if KIND == 5
          vec3 R = reflect(-V, N); float F = .04 + .96 * pow(1.0 - abs(dot(N, V)), 5.0); vec3 r = R.z > -.02 ? kmMirror(R) : vec3(.10) * (kmAmb + kmSun * .5); r *= min(sky, 1.0); float al = clamp(F * 1.5 + .035, 0.0, .85); gl_FragColor = vec4(kmAir(r, vP), al);
        #elif KIND == 4
          gl_FragColor = vec4(kmAir(a * mix(.75, 1.9, on), vP), 1.0);
        #else
          float gl = KIND == 1 ? .42 : .06;
          #if KIND == 8
            a *= texture2D(uTex, vUv).rgb; gl = .30;
          #endif
          vec3 nl = vec3(dot(N.xy, kmUX), dot(N.xy, kmUY), N.z); float h = vId >= 30 ? rmSurf(vId, l - uAt, nl, d, a, gl) : kmDetail(vId, l, nl, d, a); if (d < 26.0 && h != 0.0) N = kmBump(N, l, h, d);
          vec3 c = kmShade(a, N, vP, l, sky, vec3(0.0), gl, .0, 1.0) + a * lamp * on * 1.15;
          if (N.z > .9 && gl > .3 && uTubeZ > 0.0) { // 亮地面映出天花上的灯带
            vec3 R = reflect(-V, N), q = l - uAt; float t = (uTubeZ - q.z) / max(R.z, .05), s = 0.0, bl = .05 + t * .035; vec2 p = q.xy + vec2(dot(R.xy, kmUX), dot(R.xy, kmUY)) * t;
            for (int i = 0; i < TUBES; i++) { vec2 e = abs(p - uTube[i].xy) - uTube[i].zw; s += (1.0 - smoothstep(-bl, bl, e.x)) * (1.0 - smoothstep(-bl, bl, e.y)); }
            c += vec3(1.0, .96, .88) * min(s, 1.0) * on * gl * (.05 + .75 * pow(1.0 - max(dot(N, V), 0.0), 4.0)); }
          gl_FragColor = vec4(kmAir(c, vP), 1.0);
        #endif
      }` });

  // 分块格式同 kamakura.js 的 unpack，印刷件末尾多一段 uv
  function build(m, buf) {
    const H = { m, name: m.name, lit: { value: m.lit }, at: { value: V(...m.place) }, tube: { value: Array.from({ length: TUBES }, (_, i) => new THREE.Vector4(...(m.tubes?.[i] || [1e4, 1e4, 0, 0]))) }, tubeZ: { value: m.tubes ? m.tubeZ : 0 }, group: new THREE.Group(), parts: {}, doors: [] }, mats = {};
    H.group.name = m.name; H.group.position.set(...m.place.slice(0, 3)); let at = m.at; const take = (T, n) => { const a = new T(buf, at, n); at += Math.ceil(a.byteLength / 4) * 4; return a; };
    for (const [name, list] of Object.entries(m.parts)) {
      const g = H.parts[name] = new THREE.Group(); g.name = name; if (name.startsWith('leaf')) g.userData.uR = { value: turnM(YAW) };
      for (const p of list) {
        const geo = new THREE.BufferGeometry(), set = (id, a, n) => geo.setAttribute(id, new THREE.BufferAttribute(a, n, true)); set('position', take(Uint16Array, p.nv * 4), 4); set('aNor', take(Int8Array, p.nv * 4), 4); set('aAlb', take(Uint8Array, p.nv * 4), 4); set('aLamp', take(Uint8Array, p.nv * 4), 4); geo.setIndex(new THREE.BufferAttribute(take(p.wide ? Uint32Array : Uint16Array, p.ni), 1)); if (p.k === 8) set('aUv', take(Uint16Array, p.nv * 2), 2);
        geo.boundingSphere = new THREE.Sphere(V(.5, .5, .5), .87); const out = name === 'shell' && p.k !== 8, id = (out ? 'o' : g.userData.uR ? name : 'i') + p.k, o = new THREE.Mesh(geo, mats[id] ||= out ? propMat(p.k) : roomMat(p.k, H, g.userData.uR)); o.position.set(...p.min); o.scale.set(...p.size); o.name = `${name}/${p.k}`; o.castShadow = p.k !== 5 && p.k !== 6 && name !== 'goods'; o.layers.set(NO_MIRROR); if (p.k === 5) o.renderOrder = 20; if (p.lods) o.userData.lods = [geo.index, ...p.lods.map(([from, n]) => new THREE.BufferAttribute(new (p.wide ? Uint32Array : Uint16Array)(buf, from, n), 1))]; g.add(o);
      }
      H.group.add(g);
    }
    parent.add(H.group); H.group.updateMatrixWorld(true); return H;
  }

  // —— 坐标：某栋自己的 → 世界 ——
  const world = (H, x, y, z) => { const [a, b] = toWorld(H.m.place[0] + x, H.m.place[1] + y); return V(a, b, O.z + H.m.place[2] + z); }, inHouse = (H, p) => { const [u, v] = toLocal(p.x, p.y); return [u - H.m.place[0], v - H.m.place[1], p.z - O.z - H.m.place[2]]; };

  function furnish(H) {
    const { m } = H;
    for (const [x, y, z, hx, hy, hz] of m.boxes) ctx.colliders.addBox({ c: world(H, x, y, z).toArray(), h: [hx, hy, hz], yaw: YAW });
    if (m.walks.length) ctx.colliders.addWalk({ tri: m.walks.map(t => [0, 3, 6].flatMap(i => world(H, t[i], t[i + 1], t[i + 2]).toArray())) });
    for (const d of m.doors) {
      const across = d.n[0] ? [.04, d.w / 2] : [d.w / 2, .04], at = world(H, d.x, d.y, d.z + 1.1), leaves = d.leaves.map(q => { const g = H.parts[q.g]; if (q.pin) { for (const o of g.children) { o.position.x -= q.pin[0]; o.position.y -= q.pin[1]; } g.position.set(q.pin[0], q.pin[1], 0); } return { ...q, node: g }; });
      H.doors.push({ d, leaves, at, k: 0, want: false, box: ctx.colliders.addBox({ c: world(H, d.x, d.y, d.z + d.h / 2).toArray(), h: [across[0], across[1], d.h / 2], yaw: YAW }) });
    }
    const level = p => () => Math.abs(ctx.hero.pos.z - p.z) < 1.9 && ctx.hero.state === 'ground';
    for (const q of m.spots) { const p = world(H, ...q.p); ctx.interact.add({ pos: p, label: q.label, radius: 1.5, when: level(p), action: () => ctx.say(q.say) }); }
    for (const [x, y, z, yaw] of m.seats) { const p = world(H, x, y, z), foot = p.clone().add(V(0, 0, .45)); ctx.interact.add({ pos: foot, label: '坐下', radius: 1.05, when: level(p), action: () => ctx.sit({ pos: p.clone(), yaw: yaw + YAW }) }); }
  }

  // 门：朝门走近就开；人和镜头都离开门口再关；关着时门板挡人
  function swing(H, q, dt, me, eye) {
    const { d } = q, side = d.n[0] ? 0 : 1, u = me[1 - side] - (side ? d.x : d.y), v = me[side] - (side ? d.y : d.x), ev = eye[side] - (side ? d.y : d.x), e = d.w / 2, gap = Math.hypot(Math.max(0, Math.abs(u) - e), v), hero = ctx.hero, speed = hero.speed || 0;
    const fwd = hero.yaw - YAW, dir = [Math.cos(fwd), Math.sin(fwd)], toward = -Math.sign(v) * dir[side], hit = Math.abs(dir[side]) > .05 ? u - v / dir[side] * dir[1 - side] : 1e3, level = hero.state === 'ground' && Math.abs(me[2] - d.z) < 1.6;
    const come = level && ((toward > .2 && gap < 1.05 + speed * .42 && Math.abs(hit) < e + .5) || (gap < .5 && toward > .2)), stay = q.want && ((level && gap < (toward > 0 ? 1.5 : .9)) || (v * ev < 0 && Math.hypot(u, v) < 7)), was = q.want; q.want = come || stay;
    if (q.want && !was && q.k < .2) ctx.fx?.emit('sound', { id: 'door', pos: q.at, gain: .6 });
    const k = clamp(q.k + (q.want ? dt / .62 : -dt / .9), 0, 1); q.box.enabled = k < .4; if (k === q.k) return; q.k = k; const s = smooth(k);
    for (const f of q.leaves) { if (f.pin) { f.node.rotation.z = f.turn * s; turnM(YAW + f.turn * s, f.node.userData.uR.value); } else f.node.position.set(f.d[0] * s, f.d[1] * s, 0); f.node.updateMatrixWorld(true); }
  }

  let now = null;
  const within = H => { const p = inHouse(H, ctx.hero.pos); return H.m.rooms.find(r => r.c.every((c, i) => Math.abs((i === 2 ? p[2] + .9 : p[i]) - c) < r.h[i] + (i === 2 ? .3 : 0))); };
  const ready = (async () => {
    const [m, buf, bmp] = await Promise.all([get('rooms.json', base).then(r => r.json()), fetchBin('rooms.bin', base), get('goods_c.webp', base).then(r => r.blob()).then(b => createImageBitmap(b, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))]);
    const t = new THREE.Texture(bmp); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; tex.value = t;
    for (const h of m.houses) { const H = build(h, buf); furnish(H); houses.push(H); }
    return houses;
  })();

  return {
    ready, houses,
    /** 人在哪间屋里：{ house, name, lit }，不在就是 null */
    inside: () => now,
    update(dt) {
      now = null; const eyePos = ctx.camera.position;
      for (const H of houses) {
        const eye = inHouse(H, eyePos), me = inHouse(H, ctx.hero.pos), far = Math.hypot(eye[0], eye[1]); H.parts.goods.visible = far < SEE.goods; H.parts.inside.visible = far < SEE.inside; for (const n of ['shell', 'inside']) for (const o of H.parts[n]?.children || []) K.swap(o, far - 12);
        if (Math.hypot(me[0], me[1]) < 30 || H.doors.some(q => q.k > 0)) for (const q of H.doors) swing(H, q, dt, me, eye);
        const r = within(H); if (r) now = { house: H.m.id, name: r.name, lit: r.lit };
      }
      const night = clamp(km.kmLamp?.value ?? 0, 0, 1), want = now ? 1.12 + (1 - now.lit) * .75 * (1 - night) : 1; km.kmEye.value += (want - km.kmEye.value) * (1 - Math.exp(-dt * 1.8)); // 眼睛适应：进暗屋子慢慢变亮，出门慢慢收回
    },
  };
}
