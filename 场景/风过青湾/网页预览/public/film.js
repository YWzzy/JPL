import * as THREE from 'three';

// 宣传片：十个镜头，各用一种运镜手法，把河弯、花草地、树林、河流、雪峰、海湾走一遍。
// 镜头位置都从场景数据推出来（河道中线、地形高度），不写死高度。
const ease = t => t * t * (3 - 2 * t), clamp01 = t => Math.min(1, Math.max(0, t)), lerp = THREE.MathUtils.lerp;

// 河道中线：把河面网格的顶点按顺流方向的 uv 分段取平均，再连成一条按弧长取点的曲线
function riverCurve(world) {
  const mesh = world.getObjectByName('WAT_River'); if (!mesh) throw new Error('场景里没有河面网格 WAT_River');
  mesh.updateWorldMatrix(true, false);
  const pos = mesh.geometry.attributes.position, uv = mesh.geometry.attributes.uv, v = new THREE.Vector3(), bins = new Map();
  for (let i = 0; i < pos.count; i++) {
    const k = Math.round(uv.getY(i) * 2); v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
    const b = bins.get(k) || bins.set(k, { p: new THREE.Vector3(), n: 0 }).get(k); b.p.add(v); b.n++;
  }
  const pts = [...bins.entries()].sort((a, b) => a[0] - b[0]).map(([, b]) => b.p.divideScalar(b.n));
  return new THREE.CatmullRomCurve3(pts, false, 'centripetal');
}

export function makeFilm({ camera, bird, terrain, world, plants }) {
  const river = riverCurve(world), riverLength = river.getLength();
  const V = (x, y, z) => new THREE.Vector3(x, y, z), tmp = V(0, 0, 0), tan = V(0, 0, 0);
  const ground = (x, y) => { const w = terrain.water(x, y); return Math.max(terrain.height(x, y), w > terrain.NONE + 1 ? w : -1e9, 0); };
  const at = (x, y, agl) => V(x, y, ground(x, y) + agl);
  const riverAt = metres => river.getPointAt(clamp01(metres / riverLength));
  const riverDir = metres => river.getTangentAt(clamp01(metres / riverLength)).setZ(0).normalize();
  // 离某个点最近的河段（沿河的米数）
  const nearest = (x, y) => { let best = 0, bd = 1e18; for (let m = 0; m <= riverLength; m += 4) { const p = riverAt(m), d = (p.x - x) ** 2 + (p.y - y) ** 2; if (d < bd) { bd = d; best = m; } } return best; };
  const bend = nearest(55, -70);          // M2 河弯样区
  const shoot = (pos, target, fov, roll = 0) => {
    camera.position.copy(pos); const floor = ground(pos.x, pos.y) + .35; if (camera.position.z < floor) camera.position.z = floor;
    camera.up.set(0, 0, 1); camera.lookAt(target); if (roll) camera.rotateZ(roll);
    if (Math.abs(camera.fov - fov) > 1e-3) { camera.fov = fov; camera.updateProjectionMatrix(); }
  };
  const poseBird = (pos, yaw, pitch, roll, time, power = .5) => { bird.visible = true; bird.position.copy(pos); bird.rotation.set(roll, -pitch, yaw, 'ZYX'); bird.userData.flap(time * 20, power); };
  // 鸟沿直线滑翔，离地高度跟着地形走
  const glide = (x0, y0, yaw, speed, agl, t) => { const x = x0 + Math.cos(yaw) * speed * t, y = y0 + Math.sin(yaw) * speed * t; return at(x, y, agl + Math.sin(t * 1.3) * .4); };
  const dirOf = yaw => V(Math.cos(yaw), Math.sin(yaw), 0);
  // 从河心往一侧走到岸上，再多走 extra 米
  const bank = (m, toward, extra) => {
    const p = riverAt(m), d = riverDir(m), n = V(-d.y, d.x, 0); if (n.dot(toward) < 0) n.multiplyScalar(-1);
    let r = 1; while (r < 80 && terrain.water(p.x + n.x * r, p.y + n.y * r) > terrain.NONE + 1) r += .5;
    return { p, d, n, r: r + extra };
  };
  // 河弯那棵主树：位置取自 M2 导出的树干
  const trunk = plants?.getObjectByName('bark/VEG_MainTrunk'), tree = riverAt(bend).clone();
  if (trunk) { const mat = new THREE.Matrix4(); trunk.getMatrixAt(0, mat); tree.setFromMatrixPosition(mat); }
  tree.z = ground(tree.x, tree.y) + 8.5;
  const peak = riverAt(riverLength * .05);

  const shots = [
    { cn: '拉镜', en: 'Pull back', dur: 5.5, note: '从花草近景后拉，拉出河弯和雪峰',
      frame(t, u) {
        bird.visible = false; const k = ease(u), back = dirOf(2.2).multiplyScalar(-1);
        const p = at(86 + back.x * lerp(0, 46, k), -108 + back.y * lerp(0, 46, k), lerp(.55, 13, k));
        shoot(p, tmp.copy(at(60, -72, 2)).lerp(V(-120, 170, 95), ease(clamp01(u * 1.15))), 52);
      } },
    { cn: '推镜', en: 'Push in', dur: 5, note: '从河谷全景缓缓前推到河弯的大树',
      frame(t, u) {
        bird.visible = false; const k = ease(u), d = lerp(170, 21, k), dir = dirOf(-.62);
        shoot(V(tree.x + dir.x * d, tree.y + dir.y * d, tree.z + lerp(34, -3.5, k)), tmp.copy(tree).setZ(tree.z + lerp(-4, .5, k)), 46);
      } },
    { cn: '横移', en: 'Truck', dur: 5, note: '贴着河岸平行横移，隔河看对岸',
      frame(t, u) {
        bird.visible = false; const { p, n, r } = bank(bend - 42 + 62 * u, V(.7, -.7, 0), 0);      // 站在东南岸，朝雪峰方向看
        shoot(at(p.x + n.x * (r + 4), p.y + n.y * (r + 4), 1.3), tmp.copy(p).addScaledVector(n, -30).setZ(p.z + 3), 50);
      } },
    { cn: '固定', en: 'Static', dur: 5, note: '机位不动，风吹草动，鸟从画面里掠过',
      frame(t, u) {
        const c = at(190, -260, 1.0), look = at(140, -206, 5.5), v = tmp.copy(look).sub(c).setZ(0).normalize(), yaw = Math.atan2(-v.x, v.y) + Math.PI; // 鸟从左往右横穿
        shoot(c, look, 48);
        const p = glide(c.x + v.x * 9 - Math.cos(yaw) * 22, c.y + v.y * 9 - Math.sin(yaw) * 22, yaw, 9.5, 2.5, t - .3); poseBird(p, yaw, .03, Math.sin(t * .9) * .14, t);
      } },
    { cn: '跟随', en: 'Follow', dur: 6, note: '跟在鸟的身后，沿河顺流而下',
      frame(t, u) {
        const m = bend + 22 + 15 * t, p = riverAt(m).clone(), d = riverDir(m), d2 = riverDir(m + 9); p.z += 3.2 + Math.sin(t * 1.1) * .35;
        const yaw = Math.atan2(d.y, d.x), turn = Math.atan2(d.x * d2.y - d.y * d2.x, d.dot(d2));
        poseBird(p, yaw, 0, THREE.MathUtils.clamp(-turn * 3.2, -.7, .7), t);
        const c = riverAt(m - 3.6).clone(); c.z = p.z + .95;
        shoot(c, tmp.copy(p).addScaledVector(d, 7).setZ(p.z + .1), 56, THREE.MathUtils.clamp(turn * .5, -.12, .12));
      } },
    { cn: '环绕', en: 'Orbit', dur: 6, note: '绕着滑翔的鸟转半圈，河弯和雪峰在身后转过',
      frame(t, u) {
        const yaw = .9, p = glide(40, -150, yaw, 11, 12, t); poseBird(p, yaw, .02, Math.sin(t * .8) * .1, t, .42);
        const a = yaw + Math.PI + lerp(-1.75, 1.45, ease(u)), r = lerp(4.6, 3.6, u);
        shoot(V(p.x + Math.cos(a) * r, p.y + Math.sin(a) * r, p.z + lerp(1.7, .7, u)), p, 46);
      } },
    { cn: '摇镜', en: 'Pan', dur: 5.5, note: '站在坡顶水平摇过，从雪峰扫到海湾',
      frame(t, u) {
        bird.visible = false; const p = at(150, -520, 30), yaw = lerp(2.25, .05, ease(u));
        shoot(p, tmp.copy(p).add(dirOf(yaw).multiplyScalar(100)).setZ(p.z - 9), 50);
      } },
    { cn: '手持', en: 'Handheld', dur: 5, note: '蹲在水边手持，带一点呼吸感的晃动',
      frame(t, u) {
        bird.visible = false; const { p, d, n, r } = bank(bend + 6, V(.7, -.7, 0), 2.2);
        const c = at(p.x + n.x * r + d.x * u * 1.6, p.y + n.y * r + d.y * u * 1.6, .62);
        c.x += Math.sin(t * 2.3) * .035 + Math.sin(t * 5.1 + 1) * .012; c.y += Math.sin(t * 1.9 + 2) * .03; c.z += Math.sin(t * 2.7 + .5) * .03 + Math.sin(t * 6.3) * .01;
        const look = tmp.copy(p).addScaledVector(n, -26).addScaledVector(d, 6).setZ(p.z + 1.2);
        look.x += Math.sin(t * 1.7 + 3) * .5; look.z += Math.sin(t * 2.1 + 1) * .35 + Math.sin(t * 4.7) * .12;
        shoot(c, look, 56, Math.sin(t * 1.3) * .012 + Math.sin(t * 3.9) * .005);
      } },
    { cn: '变焦', en: 'Zoom in', dur: 4, note: '高处远望，快速变焦拉到雪峰下的瀑布',
      frame(t, u) {
        bird.visible = false; const z = ease(clamp01(t / 1.5));
        shoot(at(250, -700, 190), tmp.copy(V(0, -150, 60)).lerp(V(peak.x, peak.y, peak.z + 10), ease(clamp01(t / 1.2))), lerp(58, 12, z));
      } },
    { cn: '升降', en: 'Crane up', dur: 7, note: '从草丛里缓缓升起，俯瞰整个青湾',
      frame(t, u) {
        bird.visible = false; const k = ease(u), p = at(350, -700, 0); p.z += lerp(.7, 300, k * k);
        shoot(p, tmp.copy(at(300, -640, 1.4)).lerp(V(-250, 250, 60), ease(clamp01(u * 1.2))), lerp(50, 58, k));
      } },
  ];
  let start = 0; for (const s of shots) { s.start = start; start += s.dur; }
  const total = start, state = { time: 0, index: 0, playing: false };
  const apply = () => {
    let i = shots.findIndex(s => state.time < s.start + s.dur); if (i < 0) i = shots.length - 1;
    state.index = i; const s = shots[i], t = Math.min(state.time - s.start, s.dur); s.frame(t, t / s.dur);
  };
  return {
    shots, total, state, riverLength,
    start() { state.time = 0; state.playing = true; apply(); },
    stop() { state.playing = false; },
    // 前进 dt 秒；片子放完返回 false
    step(dt) { state.time += dt; if (state.time >= total) { state.time = total - 1e-4; apply(); state.playing = false; return false; } apply(); return true; },
    seek(time) { state.time = Math.min(Math.max(time, 0), total - 1e-4); apply(); },
    // 片头片尾字幕的不透明度
    titles(time = state.time) { return { open: clamp01((time - .5) / .9) * (1 - clamp01((time - 3.6) / .9)), close: clamp01((time - (total - 3.2)) / 1.0) }; },
  };
}
