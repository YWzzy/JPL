import * as THREE from 'three';
import { light, bindLight, lightGLSL } from './light.js';
import { ripple } from './water.js';

// 看得见的风：空中偶尔划过一道带卷的白线；飞快时翼尖拖出尾迹；落水、贴水飞行溅起水滴。
const SEG = 72, LINES = 12, TRAIL = 40, DROPS = 260, PUFFS = 170;

export function createFx(ctx) {
  const { scene, hero, camera, wind, terrain, fx } = ctx, group = new THREE.Group(); group.name = '风线与水花'; scene.add(group); const layer = o => { o.frustumCulled = false; o.layers.set(ctx.NO_MIRROR); o.castShadow = false; group.add(o); return o; };
  // —— 风线：一条细带，沿风向往前跑，中段打一个卷；头尾收尖 ——
  const strip = (n, warp = x => x) => { const p = [], idx = []; for (let i = 0; i <= n; i++) { const x = warp(i / n); p.push(x, -1, 0, x, 1, 0); if (i < n) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } } return { p, idx }; };
  const lineGeo = new THREE.InstancedBufferGeometry(), st = strip(SEG, x => x < .25 ? x / .25 * .45 : x < .8 ? .45 + (x - .25) / .55 * .17 : .62 + (x - .8) / .2 * .38); // 一半多的顶点留给卷，圈才圆
  lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(st.p, 3)); lineGeo.setIndex(st.idx);
  const from = new THREE.InstancedBufferAttribute(new Float32Array(LINES * 4), 4), info = new THREE.InstancedBufferAttribute(new Float32Array(LINES * 4), 4), way = new THREE.InstancedBufferAttribute(new Float32Array(LINES * 2), 2); way.setUsage(THREE.DynamicDrawUsage); lineGeo.setAttribute('aWay', way); from.setUsage(THREE.DynamicDrawUsage); info.setUsage(THREE.DynamicDrawUsage); lineGeo.setAttribute('aFrom', from); lineGeo.setAttribute('aInfo', info); lineGeo.instanceCount = LINES;
  const lines = layer(new THREE.Mesh(lineGeo, new THREE.ShaderMaterial({ name: '风线', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({}),
    vertexShader: `${lightGLSL} attribute vec4 aFrom, aInfo; attribute vec2 aWay; varying float vA; varying vec3 vP; // aFrom：起点、随机数；aInfo：进度、长度、卷的半径、浓度；aWay：走向
      vec3 dir2() { return vec3(aWay, 0.0); }
      vec3 path(float s) {
        vec3 dir = vec3(aWay, 0.0), side = vec3(-aWay.y, aWay.x, 0.0); float L = aInfo.y, k = clamp((s - .46) / .15, 0.0, 1.0), e = k * k * (3.0 - 2.0 * k), a = e * 6.2831853, r = aInfo.z; // 卷的角速度两头慢中间快，进出都圆
        vec3 p = aFrom.xyz + dir * (s * L) + side * sin(s * 3.0 + aFrom.w * 9.0) * .5 + vec3(0.0, 0.0, sin(s * 3.0 + aFrom.w * 5.0) * .55); return p + dir * (sin(a) * r - e * L * .06) + vec3(0.0, 0.0, (1.0 - cos(a)) * r) + side * e * r * .35;
      }
      void main() {
        float s = position.x, head = aInfo.x * 1.46, tail = head - .46; // 看得见的一段总比卷长，不会只剩一个孤零零的圈
        vec3 p = path(s), q = path(s + .004), t = normalize(q - p), v = normalize(cameraPosition - p), n = normalize(cross(t, v));
        float w = smoothstep(tail, tail + .22, s) * (1.0 - smoothstep(head - .10, head, s)), d = distance(cameraPosition, p); vec3 look = normalize(aFrom.xyz + dir2() * aInfo.y * .5 - cameraPosition); vA = w * aInfo.w * smoothstep(.45, .80, length(cross(look, dir2()))); p += n * position.y * w * max(.012, d * .00115); vP = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `${lightGLSL} varying float vA; varying vec3 vP; void main() { if (vA < .02) discard; gl_FragColor = vec4(mix(wbLight, vec3(1.0), .5) * mix(1.0, .55, wbNight), min(vA * 1.4, 1.0) * .78);
      #include <colorspace_fragment>
    }` })));
  const pool = Array.from({ length: LINES }, (_, i) => ({ t: 1, life: 1, wait: i * 1.1 })); let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  // 风线大致顺着风，但正对或背对视线时会被透视压成折角：往画面横向偏一点（最多约 50°），卷才看得圆
  const turned = new THREE.Vector2(), way2 = (w, dx, dy) => { const l = Math.hypot(dx, dy) || 1, ax = -dy / l, ay = dx / l, s = w.x * ax + w.y * ay < 0 ? -1 : 1, k = 1 - Math.abs(w.x * ax + w.y * ay); return turned.set(w.x + ax * s * k * 1.3, w.y + ay * s * k * 1.3).normalize(); };
  // —— 翼尖尾迹：记下最近一段时间的翼尖位置连成带子 ——
  const tips = [1, -1].map(side => { const g = new THREE.BufferGeometry(), s2 = strip(TRAIL - 1), pos = new THREE.BufferAttribute(new Float32Array(TRAIL * 2 * 3), 3), a = new THREE.BufferAttribute(new Float32Array(TRAIL * 2), 1); pos.setUsage(THREE.DynamicDrawUsage); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', pos); g.setAttribute('aA', a); g.setIndex(s2.idx);
    layer(new THREE.Mesh(g, new THREE.ShaderMaterial({ name: '翼尖尾迹', transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindLight({}), vertexShader: 'attribute float aA; varying float vA; void main() { vA = aA; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }', fragmentShader: `${lightGLSL} varying float vA; void main() { if (vA < .01) discard; gl_FragColor = vec4(mix(wbLight, vec3(1.0), .6) * mix(1.0, .6, wbNight), vA);
      #include <colorspace_fragment>
    }` }))); return { side, pos, a, at: Array.from({ length: TRAIL }, () => new THREE.Vector3()), s: new Float32Array(TRAIL) }; });
  // —— 水滴 ——
  const dropGeo = new THREE.InstancedBufferGeometry(), quad = new THREE.PlaneGeometry(1, 1), dv = new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 3), 3).setUsage(THREE.DynamicDrawUsage); dropGeo.setAttribute('aV', dv); dropGeo.setAttribute('position', quad.attributes.position); dropGeo.setIndex(quad.index); const dp = new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 4), 4); dp.setUsage(THREE.DynamicDrawUsage); dropGeo.setAttribute('aD', dp); dropGeo.instanceCount = DROPS;
  layer(new THREE.Mesh(dropGeo, new THREE.ShaderMaterial({ name: '水滴', side: THREE.DoubleSide, uniforms: bindLight({}), vertexShader: `attribute vec4 aD; attribute vec3 aV; varying vec2 vQ; void main() { vQ = position.xy * 2.0; vec3 v = normalize(cameraPosition - aD.xyz), f = aV - v * dot(aV, v); float sp = length(f); vec3 u = sp > .2 ? f / sp : normalize(cross(v, vec3(1., 0., 0.))), s = cross(u, v); gl_Position = projectionMatrix * viewMatrix * vec4(aD.xyz + (s * position.x * .62 + u * position.y * (.8 + min(sp, 4.0) * .34)) * aD.w, 1.0); if (aD.w <= 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }`, fragmentShader: `${lightGLSL} varying vec2 vQ; void main() { float r = length(vec2(vQ.x * (1.0 - .38 * vQ.y), vQ.y)); if (r > 1.0) discard; /* 顺着飞的方向拉长的水珠，尾巴收尖 */ gl_FragColor = vec4(mix(wbLight * vec3(.92, .98, 1.0), mix(wbSkyMid, wbLight, .45), smoothstep(.55, .85, r)), 1.0);
      #include <colorspace_fragment>
    }` })));
  const drops = Array.from({ length: DROPS }, () => ({ v: new THREE.Vector3(), life: 0, size: 0 })); let dropAt = 0;
  const spray = (pos, n, power, vel) => { for (let i = 0; i < n; i++) { const d = drops[dropAt], a = rnd() * 6.283, r = rnd(); dp.setXYZ(dropAt, pos.x + Math.cos(a) * .25, pos.y + Math.sin(a) * .25, pos.z + .1); d.v.set(Math.cos(a) * power * (.3 + r), Math.sin(a) * power * (.3 + r), power * (.7 + rnd() * .9)); if (vel) d.v.addScaledVector(vel, .35); d.life = .9; d.size = .022 + rnd() * rnd() * .075; dropAt = (dropAt + 1) % DROPS; } };
  fx.on('splash', e => spray({ x: e.pos.x, y: e.pos.y, z: e.z ?? Math.max(terrain.water(e.pos.x, e.pos.y), terrain.height(e.pos.x, e.pos.y)) }, Math.min(70, 16 + e.v * 6), Math.min(3.6, 1.4 + e.v * .2)));
  let skim = 0; fx.on('skim', e => { if ((skim += 1) % 3 === 0) spray({ x: e.pos.x, y: e.pos.y, z: terrain.water(e.pos.x, e.pos.y) }, 3, 1.5, hero.vel); });
  const kick = new THREE.Vector3(); fx.on('spray', e => { kick.set(Math.cos(e.dir) * e.v * .5, Math.sin(e.dir) * e.v * .5, 1.5); spray({ x: e.pos.x + Math.cos(e.dir) * .7, y: e.pos.y + Math.sin(e.dir) * .7, z: hero.surfDeck ?? e.pos.z }, e.n, .7 + e.v * .16, kick); }); // 板尾划起来的水花
  // 踩雪、落雪地：扬起一小团雪粉
  const puffs = Array.from({ length: PUFFS }, () => ({ t: 1, v: new THREE.Vector3() })), pg = new THREE.InstancedBufferGeometry(), pa = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS * 4), 4).setUsage(THREE.DynamicDrawUsage), pb = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS * 2), 2).setUsage(THREE.DynamicDrawUsage); let puffAt = 0; pg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); pg.setIndex([0, 1, 2, 0, 2, 3]); pg.setAttribute('iA', pa); pg.setAttribute('iB', pb); pg.instanceCount = PUFFS;
  const powder = layer(new THREE.Mesh(pg, new THREE.ShaderMaterial({ name: '雪粉', transparent: true, depthWrite: false, uniforms: bindLight({}), vertexShader: 'attribute vec4 iA; attribute vec2 iB; varying vec2 vQ; varying vec3 vP; varying vec2 vB; void main() { vQ = position.xy; vB = iB; vec3 v = normalize(cameraPosition - iA.xyz), s = normalize(cross(vec3(0., 0., 1.), v)), u = cross(v, s); vP = iA.xyz + (s * position.x + u * position.y) * iA.w; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); if (iB.x < .01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }',
    fragmentShader: `${lightGLSL} varying vec2 vQ; varying vec3 vP; varying vec2 vB; void main() { float r = length(vQ) + (wbSnN(vQ * 2.6 + vB.y * 60.0) - .5) * .75, a = (1.0 - smoothstep(.45, .80, r)) * vB.x; if (a < .02) discard; gl_FragColor = vec4(wbHaze(mix(wbMid * vec3(.90, .95, 1.04), wbLight, smoothstep(-.4, .5, vQ.y)), vP, cameraPosition), a);
      #include <colorspace_fragment>
    }` }))); powder.renderOrder = 7;
  fx.on('puff', e => { const n = e.big ? 14 : e.run ? 5 : 2, c = Math.cos(e.yaw), s = Math.sin(e.yaw); for (let i = 0; i < n; i++) { const q = puffs[puffAt], a = rnd() * 6.283; q.soft = 0; const w = e.big ? 1.5 : e.run ? .8 : .3; q.t = 0; q.life = .5 + rnd() * .5; q.x = e.pos.x + Math.cos(a) * .06; q.y = e.pos.y + Math.sin(a) * .06; q.z = e.pos.z + .03; q.v.set(Math.cos(a) * w * .5 - c * w * .6, Math.sin(a) * w * .5 - s * w * .6, .35 + rnd() * w * .8); q.r = (e.big ? .16 : .07) * (.7 + rnd() * .8); pb.setY(puffAt, rnd()); puffAt = (puffAt + 1) % PUFFS; } });
  // 雨天车轮、快跑的脚从湿地上甩起来的水雾；伞边、衣角滴下来的一滴
  fx.on('wash', e => { for (let i = 0; i < e.n; i++) { const q = puffs[puffAt], c = Math.cos(e.dir), s = Math.sin(e.dir), k = .5 + rnd() * .8; q.soft = .3; q.t = 0; q.life = .45 + rnd() * .4; q.x = e.x + (rnd() - .5) * .2; q.y = e.y + (rnd() - .5) * .2; q.z = e.z + .05; q.v.set(c * e.v * k + (rnd() - .5) * .8, s * e.v * k + (rnd() - .5) * .8, .5 + rnd() * .35 * e.v); q.r = e.r * (.7 + rnd() * .8); pb.setY(puffAt, rnd()); puffAt = (puffAt + 1) % PUFFS; } });
  fx.on('drip', e => { const d = drops[dropAt]; dp.setXYZ(dropAt, e.pos.x, e.pos.y, e.pos.z); d.v.set(e.vx || 0, e.vy || 0, -.3); d.life = 1.1; d.size = .017; dropAt = (dropAt + 1) % DROPS; });
  // 冷天呵出的白气
  let breath = 2; const puffOut = dt => { if ((breath -= dt) > 0) return; breath = 2.6 + rnd() * 1.4 - Math.min(hero.speed, 6) * .2; if (light.wbSnow.value.x < .3 || !['ground', 'sit', 'drive', 'ride'].includes(hero.state) || hero.cockpit) return; const c = Math.cos(hero.yaw), s = Math.sin(hero.yaw), h = hero.state === 'ground' ? 1.13 : .98; for (let i = 0; i < 3; i++) { const q = puffs[puffAt]; q.t = -.10 * i; q.life = 1.3; q.x = hero.pos.x + c * .2; q.y = hero.pos.y + s * .2; q.z = hero.pos.z + h; q.v.set(c * .55 + hero.vel.x, s * .55 + hero.vel.y, .75 + rnd() * .1); q.r = .035 + i * .012; q.soft = .5; pb.setY(puffAt, rnd()); puffAt = (puffAt + 1) % PUFFS; } };
  const stepPuffs = dt => { puffOut(dt); let any = false; puffs.forEach((q, i) => { if (q.t >= 1) { if (pb.getX(i)) { pb.setX(i, 0); any = true; } return; } any = true; q.t += dt / q.life; q.v.z -= (q.soft ? .5 : 1.6) * dt; q.v.multiplyScalar(Math.exp(-2.4 * dt)); q.x += q.v.x * dt; q.y += q.v.y * dt; q.z += q.v.z * dt; pa.setXYZW(i, q.x, q.y, q.z, q.r * (1 + q.t * 1.9)); pb.setX(i, q.t < 0 ? 0 : Math.max(0, 1 - q.t) * (q.soft === .3 ? .24 : q.soft ? .34 : .62)); }); if (any) pa.needsUpdate = pb.needsUpdate = true; };
  fx.on('step', e => { if (hero.wade > .05) spray({ x: e.pos.x, y: e.pos.y, z: terrain.water(e.pos.x, e.pos.y) }, e.run ? 9 : 4, e.run ? 1.7 : 1); });

  // 游泳：划水时两只手前各翻起一小片，蹬腿时脚后溅得高些；停着踩水只有一圈圈细波
  fx.on('stroke', e => { const c = Math.cos(e.yaw), s = Math.sin(e.yaw), z = terrain.water(e.pos.x, e.pos.y), at = (a, b) => ({ x: e.pos.x + c * a - s * b, y: e.pos.y + s * a + c * b, z }), k = Math.min(1, e.v / 2.3); if (z < terrain.NONE + 1) return;
    if (e.kind === 'pull') for (const b of [.42, -.42]) { const q = at(.42, b); spray(q, 4 + Math.round(4 * k), .9 + .5 * k, hero.vel); ripple(q.x, q.y, .34); } else if (e.kind === 'kick') { const q = at(-.85, 0); for (const b of [.2, -.2]) spray(at(-.85, b), 6 + Math.round(7 * k), 1.2 + .7 * k, hero.vel); ripple(q.x, q.y, .62); } else if (rnd() < .5) ripple(e.pos.x, e.pos.y, .4); });

  const indoors = () => !!ctx.parts.indoor?.now || hero.state !== 'fly' && ctx.colliders.ceil(hero.pos.x, hero.pos.y, hero.pos.z + .5) < hero.pos.z + 6;
  // 尾迹离镜头越近画得越细，屏幕上粗细差不多
  const f = new THREE.Vector3(), r = new THREE.Vector3(), u = new THREE.Vector3(), p = new THREE.Vector3(), v = new THREE.Vector3(), n = new THREE.Vector3();
  return {
    group,
    update(dt) { stepPuffs(dt);
      const flying = hero.state === 'fly', power = wind.power.value; lines.visible = !ctx.parts.indoor?.now;
      pool.forEach((l, i) => {
        l.t += dt / l.life; if (l.t < 1) { info.setX(i, l.t); return; } l.wait -= dt * (flying ? 2.4 : 1) * power; if (l.wait > 0) { info.setW(i, 0); return; } if (indoors()) { l.wait = 1; info.setW(i, 0); return; } // 屋里没有风线
        const ang = Math.atan2(camera.matrixWorld.elements[9], camera.matrixWorld.elements[8]) + Math.PI + (rnd() - .5) * 1.5, d = 9 + rnd() * (flying ? 40 : 24), x = hero.pos.x + Math.cos(ang) * d, y = hero.pos.y + Math.sin(ang) * d, L = 13 + rnd() * 12, w = way2(wind.dir.value, x - camera.position.x, y - camera.position.y), base = flying ? hero.pos.z + (rnd() - .4) * 9 : terrain.height(x, y) + 1.2 + rnd() * 3.4;
        from.setXYZW(i, x - w.x * L * .5, y - w.y * L * .5, Math.max(base, terrain.height(x, y) + .9), rnd()); way.setXY(i, w.x, w.y); info.setXYZW(i, 0, L, .45 + rnd() * .45, .62 + rnd() * .3); l.t = 0; l.life = 2.1 + rnd() * 1.5; l.wait = 3 + rnd() * 8;
      }); from.needsUpdate = info.needsUpdate = way.needsUpdate = true;
      const on = flying ? THREE.MathUtils.smoothstep(Math.hypot(hero.speed, hero.vz), 12, 21) * (1 - hero.flap * .6) : 0; f.set(Math.cos(hero.yaw), Math.sin(hero.yaw), 0); r.set(Math.sin(hero.yaw), -Math.cos(hero.yaw), 0); u.set(0, 0, 1);
      for (const t of tips) {
        p.copy(hero.pos).addScaledVector(r, Math.cos(hero.bank) * 1.62 * t.side).addScaledVector(u, .95 - Math.sin(hero.bank) * 1.62 * t.side).addScaledVector(f, -.35); for (let i = TRAIL - 1; i > 0; i--) { t.at[i].copy(t.at[i - 1]); t.s[i] = t.s[i - 1] * (1 - dt * 1.3); } t.at[0].copy(p); t.s[0] = on; let any = 0;
        for (let i = 0; i < TRAIL; i++) { const a = t.at[Math.max(0, i - 1)], b = t.at[Math.min(TRAIL - 1, i + 1)]; v.subVectors(camera.position, t.at[i]); n.subVectors(a, b).cross(v).normalize(); const k = 1 - i / (TRAIL - 1), far = v.length(), w = Math.min(.014, far * .0011) * k; for (const [j, q] of [[0, -1], [1, 1]]) { t.pos.setXYZ(i * 2 + j, t.at[i].x + n.x * w * q, t.at[i].y + n.y * w * q, t.at[i].z + n.z * w * q); t.a.setX(i * 2 + j, t.s[i] * k * .62 * Math.min(1, Math.max(0, (far - 1.6) / 2))); } any = Math.max(any, t.s[i]); }
        t.pos.needsUpdate = t.a.needsUpdate = any > .003;
      }
      let live = false; for (let i = 0; i < DROPS; i++) { const d = drops[i]; if (d.life <= 0) { if (dp.getW(i)) { dp.setW(i, 0); live = true; } continue; } live = true; d.life -= dt; d.v.z -= 9.8 * dt; const x = dp.getX(i) + d.v.x * dt, y = dp.getY(i) + d.v.y * dt, z = dp.getZ(i) + d.v.z * dt, w = terrain.water(x, y); if (z < Math.max(terrain.height(x, y), w)) d.life = 0; dp.setXYZW(i, x, y, z, d.life > 0 ? d.size * Math.min(1, d.life * 3) : 0); dv.setXYZ(i, d.v.x, d.v.y, d.v.z); } if (live) dp.needsUpdate = dv.needsUpdate = true;
    },
  };
}
