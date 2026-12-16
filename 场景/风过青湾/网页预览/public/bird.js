import * as THREE from 'three';

// 主角：一只原创的小鸟（蓝灰背、奶白腹、橙喙）。本体坐标 +X 朝前、+Y 朝左、+Z 朝上。
const COL = { back: '#4E77A6', belly: '#F6EEDB', wing: '#426A96', tip: '#2A4566', beak: '#EE9838', eye: '#1B1F26', tail: '#2C4460' };

function flat(points, tris, colors) {
  const geo = new THREE.BufferGeometry(), pos = [], col = [], c = new THREE.Color();
  for (const t of tris) for (const i of t) { pos.push(...points[i]); c.set(colors[i]); col.push(c.r, c.g, c.b); }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.computeVertexNormals(); return geo;
}

export function makeBird() {
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, fog: false });
  const root = new THREE.Group(); root.name = '主角小鸟';
  const body = new THREE.SphereGeometry(1, 18, 12), bp = body.attributes.position, bc = [], c = new THREE.Color(), back = new THREE.Color(COL.back), belly = new THREE.Color(COL.belly);
  body.rotateX(Math.PI / 2);
  for (let i = 0; i < bp.count; i++) {
    const x = bp.getX(i), z = bp.getZ(i), taper = x < 0 ? 1 + x * .35 : 1 - x * x * .25;   // 尾部收细，胸部饱满
    bp.setXYZ(i, x * .30, bp.getY(i) * .105 * taper, z * .115 * taper + (x > .2 ? .012 : 0));
    c.copy(belly).lerp(back, THREE.MathUtils.smoothstep(z, -.35, .15)); bc.push(c.r, c.g, c.b);
  }
  body.setAttribute('color', new THREE.Float32BufferAttribute(bc, 3)); body.computeVertexNormals();
  root.add(new THREE.Mesh(body, mat));
  const head = new THREE.SphereGeometry(.082, 14, 10), hc = [];
  for (let i = 0; i < head.attributes.position.count; i++) { c.copy(belly).lerp(back, THREE.MathUtils.smoothstep(head.attributes.position.getY(i), -.05, .0)); hc.push(c.r, c.g, c.b); }
  head.rotateX(Math.PI / 2); head.setAttribute('color', new THREE.Float32BufferAttribute(hc, 3));
  const headMesh = new THREE.Mesh(head, mat); headMesh.position.set(.285, 0, .045); root.add(headMesh);
  const solid = hex => new THREE.MeshLambertMaterial({ color: hex, fog: false });
  const beak = new THREE.Mesh(new THREE.ConeGeometry(.026, .09, 8).rotateZ(-Math.PI / 2), solid(COL.beak)); beak.position.set(.395, 0, .035); root.add(beak);
  for (const s of [1, -1]) { const eye = new THREE.Mesh(new THREE.SphereGeometry(.013, 8, 6), solid(COL.eye)); eye.position.set(.325, s * .062, .068); root.add(eye); }
  root.add(new THREE.Mesh(flat([[-.2, 0, .01], [-.56, .11, .0], [-.6, 0, -.005], [-.56, -.11, .0], [-.24, .05, .0], [-.24, -.05, .0]],
    [[0, 4, 1], [0, 1, 2], [0, 2, 3], [0, 3, 5]], [COL.back, COL.tail, COL.tail, COL.tail, COL.back, COL.back]), mat));
  const wings = [];
  for (const s of [1, -1]) {
    const inner = new THREE.Group(); inner.position.set(.06, s * .07, .04);
    inner.add(new THREE.Mesh(flat([[.11, 0, 0], [-.13, 0, 0], [-.16, s * .31, 0], [.07, s * .31, 0]], [[0, 1, 2], [0, 2, 3]], [COL.back, COL.back, COL.wing, COL.wing]), mat));
    const outer = new THREE.Group(); outer.position.set(0, s * .31, 0);
    outer.add(new THREE.Mesh(flat([[.07, 0, 0], [-.16, 0, 0], [-.21, s * .22, 0], [-.19, s * .40, 0], [-.02, s * .26, 0]],
      [[0, 1, 2], [0, 2, 4], [4, 2, 3]], [COL.wing, COL.wing, COL.tip, COL.tip, COL.wing]), mat));
    inner.add(outer); root.add(inner); wings.push({ inner, outer, s });
  }
  root.scale.setScalar(.8);
  // phase：拍翅相位；power 0 = 滑翔，1 = 用力拍
  root.userData.flap = (phase, power) => {
    const amp = .16 + .62 * power, glide = .10 * (1 - power);
    for (const w of wings) {
      w.inner.rotation.x = w.s * (Math.sin(phase) * amp + glide);
      w.outer.rotation.x = w.s * (Math.sin(phase - 1.0) * amp * .9 - .12 * power * Math.max(0, Math.cos(phase)));
    }
  };
  return root;
}

const KEYS = { up: ['KeyW', 'ArrowUp'], down: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], boost: ['Space'], brake: ['ShiftLeft', 'ShiftRight'] };

// 飞行：左右压坡度转弯，上下抬头或俯冲；俯冲加速、爬升减速，空格振翅加速。贴近地面和水面时自动托起。
export class Flight {
  constructor(terrain, bird) {
    Object.assign(this, { terrain, bird, pos: new THREE.Vector3(), yaw: 0, pitch: 0, roll: 0, speed: 13, phase: 0, power: .4, firstPerson: false });
    this.keys = new Set(); this.stick = new THREE.Vector2(); this.fwd = new THREE.Vector3(1, 0, 0); this.agl = 10; this.skim = 0;
    this._cam = new THREE.Vector3(); this._look = new THREE.Vector3(); this._tmp = new THREE.Vector3(); this._q = new THREE.Quaternion(); this._snap = true;
  }
  place(x, y, agl, yaw) { this.pos.set(x, y, this.floor(x, y) + agl); this.yaw = yaw; this.pitch = 0; this.roll = 0; this.speed = 13; this._snap = true; }
  floor(x, y) { return Math.max(this.terrain.height(x, y), this.terrain.water(x, y)); }
  axis(neg, pos) { const on = n => KEYS[n].some(k => this.keys.has(k)); return (on(pos) ? 1 : 0) - (on(neg) ? 1 : 0); }
  update(dt) {
    const { pos } = this, turn = THREE.MathUtils.clamp(this.axis('right', 'left') - this.stick.x, -1, 1);
    let climb = THREE.MathUtils.clamp(this.axis('down', 'up') - this.stick.y, -1, 1);
    const boost = KEYS.boost.some(k => this.keys.has(k)), brake = KEYS.brake.some(k => this.keys.has(k));
    this.stick.multiplyScalar(Math.exp(-dt * 1.4));
    // 前方地形预判：来不及拉起时自动抬头
    const ahead = Math.max(this.floor(pos.x + this.fwd.x * this.speed * .9, pos.y + this.fwd.y * this.speed * .9), this.floor(pos.x + this.fwd.x * this.speed * 2, pos.y + this.fwd.y * this.speed * 2) - this.speed * .5);
    const need = (ahead + 1.6 - pos.z) / (this.speed * .9);
    let target = climb * .8;
    if (need > Math.sin(target)) target = Math.min(1.05, Math.asin(Math.min(.86, need)) + .08);
    if (pos.z > 880) target = Math.min(target, -(pos.z - 880) * .01);
    this.pitch += (target - this.pitch) * Math.min(1, dt * (need > 0 ? 4.5 : 2.4));
    let steer = turn; const r = Math.hypot(pos.x, pos.y);
    if (r > 4200) { // 飞出世界边缘前缓缓转回
      const home = Math.atan2(-pos.y, -pos.x), diff = Math.atan2(Math.sin(home - this.yaw), Math.cos(home - this.yaw));
      steer = THREE.MathUtils.clamp(steer + THREE.MathUtils.clamp(diff, -1, 1) * THREE.MathUtils.smoothstep(r, 4200, 4900) * 1.6, -1, 1);
    }
    this.roll += (-steer * .95 - this.roll) * Math.min(1, dt * 3.6);
    this.yaw += (-this.roll / .95) * THREE.MathUtils.clamp(19 / this.speed, .55, 1.5) * dt;
    const sp = Math.sin(this.pitch), lift = need > 0 ? 6 : 0; // 爬升只掉一部分速度，俯冲明显加速；被地形逼着拉起时自动多扇几下
    const acc = (boost ? 15 : 0) + lift + (13.5 - this.speed) * (brake ? 0 : .6) - 9.8 * sp * (sp > 0 ? .45 : 1.0) - (brake ? (this.speed - 6) * 1.6 : 0) - Math.max(0, this.speed - 30) * .5;
    this.speed = THREE.MathUtils.clamp(this.speed + acc * dt, 5.5, 46);
    this.fwd.set(Math.cos(this.pitch) * Math.cos(this.yaw), Math.cos(this.pitch) * Math.sin(this.yaw), Math.sin(this.pitch));
    pos.addScaledVector(this.fwd, this.speed * dt);
    const ground = this.floor(pos.x, pos.y), waterHere = this.terrain.water(pos.x, pos.y) >= this.terrain.height(pos.x, pos.y) - .02;
    if (pos.z < ground + .55) { pos.z = ground + .55; this.pitch = Math.max(this.pitch, .05); }
    this.agl = pos.z - ground; this.skim = waterHere && this.agl < 1.4 ? 1 : 0;
    const effort = THREE.MathUtils.clamp((boost ? .9 : 0) + Math.max(0, Math.sin(this.pitch)) * 1.6 + (13 - this.speed) * .06 + .28 - Math.max(0, -Math.sin(this.pitch)) * 1.2, 0, 1);
    this.power += (effort - this.power) * Math.min(1, dt * 3);
    this.phase += dt * (5.5 + 11 * this.power);
    this.bird.position.copy(pos);
    this.bird.rotation.set(this.roll + Math.sin(this.phase * .5) * .02, -this.pitch, this.yaw, 'ZYX');
    this.bird.userData.flap(this.phase, this.power);
    this.bird.position.z += Math.sin(this.phase) * -.018 * this.power; // 拍翅时身体的起伏
  }
  camera(cam, dt) {
    const { pos } = this, cp = Math.cos(this.pitch * .55), back = this._tmp.set(cp * Math.cos(this.yaw), cp * Math.sin(this.yaw), Math.sin(this.pitch * .55));
    this.bird.visible = !this.firstPerson;
    if (this.firstPerson) {
      cam.position.copy(pos).addScaledVector(this.fwd, .22); cam.position.z += .06;
      this._look.copy(cam.position).add(this.fwd);
    } else {
      this._cam.copy(pos).addScaledVector(back, -(3.1 + this.speed * .035)); this._cam.z += 1.3;
      const floor = this.floor(this._cam.x, this._cam.y) + .35; if (this._cam.z < floor) this._cam.z = floor;
      if (this._snap) cam.position.copy(this._cam); else cam.position.lerp(this._cam, 1 - Math.exp(-dt * 7));
      this._look.copy(pos).addScaledVector(this.fwd, 5); this._look.z += .35;
    }
    this._snap = false;
    cam.up.set(0, 0, 1); cam.lookAt(this._look);
    cam.rotateZ(-this.roll * (this.firstPerson ? .75 : .22));
    const fov = THREE.MathUtils.clamp(60 + (this.speed - 13) * .5, 56, 80);
    if (Math.abs(cam.fov - fov) > .05) { cam.fov += (fov - cam.fov) * Math.min(1, dt * 3); cam.updateProjectionMatrix(); }
  }
}
