import * as THREE from 'three';
import { wind, windGLSL, bindWind, MAX_CLOUDS } from './wind.js';

// 天空、程序画的积云（随风飘，云影落到地上）、风线、飘絮和远处的鸟群。
const lin = hex => `vec3(${new THREE.Color(hex).toArray().map(v => v.toFixed(6)).join(',')})`;

export function makeSky() {
  const sky = new THREE.Mesh(new THREE.SphereGeometry(54000, 32, 20), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false,
    vertexShader: 'varying vec3 dir; void main(){ dir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 dir;
      void main() {
        float z = normalize(dir).z;
        vec3 c = mix(${lin('#D3E2E8')}, ${lin('#9CCFE6')}, smoothstep(-.01, .07, z));
        c = mix(c, ${lin('#4AA7D2')}, smoothstep(.07, .24, z)); c = mix(c, ${lin('#1489BE')}, smoothstep(.24, .56, z)); c = mix(c, ${lin('#0570A8')}, smoothstep(.56, 1.0, z));
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  sky.renderOrder = -1000; sky.frustumCulled = false; sky.name = '天空'; return sky;
}

// 一朵云是一串圆的并集：底排九个、中排六个、顶上四个，底边压平。边缘永远是清楚的，受光面和背光面各一块平涂色。
const cloudMaterial = (seed, aspect) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide,
  uniforms: { uSeed: { value: seed }, uAspect: { value: aspect }, uOpacity: { value: 1 }, uLight: { value: new THREE.Vector2(-.6, .8) }, wbInk: wind.ink },
  vertexShader: `
    #include <common>
    #include <logdepthbuf_pars_vertex>
    varying vec2 vUv; varying float vDist;
    void main() {
      vUv = uv; vec4 wp = modelMatrix * vec4(position, 1.0); vDist = distance(cameraPosition, wp.xyz);
      gl_Position = projectionMatrix * viewMatrix * wp;
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: `
    #include <common>
    #include <logdepthbuf_pars_fragment>
    uniform float uSeed, uAspect, uOpacity, wbInk; uniform vec2 uLight; varying vec2 vUv; varying float vDist;
    float h1(float n) { return fract(sin(n * 91.3458 + uSeed * 17.31) * 47453.5453); }
    vec2 cloud(vec2 p) {
      float d = 1e3, l = 1e3, span = uAspect - .5;
      for (int i = 0; i < 19; i++) {
        float f = float(i), u = h1(f), v = h1(f + 31.0), w = h1(f + 57.0), x, y, r;
        if (i < 9) { x = (f / 8.0 - .5) * span + (u - .5) * .1; y = .20 + v * .07; float bell = 1.0 - pow(abs(x) * 2.0 / span, 2.0); r = (.09 + .06 * w) * mix(.70, 1.25, bell); }
        else if (i < 15) { x = ((f - 9.0) / 5.0 - .5) * span * .66 + (u - .5) * .14; y = .38 + v * .12; r = .12 + .07 * w; }
        else { x = ((f - 15.0) / 3.0 - .5) * span * .34 + (u - .5) * .12; y = .58 + v * .12; r = .11 + .08 * w; }
        vec2 c = vec2(x, y);
        d = min(d, length(p - c) - r); l = min(l, length(p - c - uLight * r * .30) - r * .82);
        // 每个大圆的上半边再鼓出一个小圆，轮廓碎一些，像一团团堆起来的积云
        float ba = (h1(f + 83.0) - .5) * 2.4 + 1.5708, br = r * (.36 + .20 * h1(f + 97.0)); vec2 bc = c + vec2(cos(ba), sin(ba)) * r * .78;
        d = min(d, length(p - bc) - br); l = min(l, length(p - bc - uLight * br * .30) - br * .82);
      }
      return vec2(max(d, .15 - p.y + sin(p.x * 9.0 + uSeed) * .012), l);
    }
    void main() {
      #include <logdepthbuf_fragment>
      vec2 p = vec2((vUv.x - .5) * uAspect, vUv.y) * 1.2 - vec2(0.0, .03), dl = cloud(p);
      float aa = max(fwidth(dl.x), 1e-5), a = clamp(.5 - dl.x / aa, 0.0, 1.0);
      if (a < .01) discard;
      vec3 c = mix(${lin('#B3D3D4')}, ${lin('#FBF6E6')}, clamp(.5 - dl.y / aa, 0.0, 1.0));
      c = mix(c, ${lin('#9CC4CC')}, (1.0 - clamp(.5 - (dl.y - .05) / aa, 0.0, 1.0)) * smoothstep(.36, .22, p.y)); // 云底再压一档
      c = mix(c, ${lin('#6FA3B4')}, (1.0 - smoothstep(aa * 1.2, aa * 2.6, -dl.x)) * .8 * wbInk);
      c = mix(c, ${lin('#D3E2E8')}, (1.0 - exp(-vDist / 16000.0)) * .75);
      gl_FragColor = vec4(c, a * uOpacity * smoothstep(60.0, 260.0, vDist));
      #include <colorspace_fragment>
    }`,
});

export async function loadSky(scene, { manifest, sun, terrain }) {
  const group = new THREE.Group(); group.name = '云、风和鸟群'; scene.add(group);
  const plane = new THREE.PlaneGeometry(1, 1), clouds = [], pieces = [];
  let rs = 20261216; const rnd = () => (rs = (rs * 1664525 + 1013904223) >>> 0) / 4294967296;
  const addCloud = (x, y, z, w, drift, shadow) => {
    const aspect = 1.7 + .8 * rnd(), mesh = new THREE.Mesh(plane, cloudMaterial(rnd() * 50, aspect));
    mesh.scale.set(w, w / aspect, 1); mesh.renderOrder = 1; group.add(mesh); pieces.push(mesh);
    clouds.push({ base: new THREE.Vector3(x, y, z), w, drift, shadow, pos: new THREE.Vector3(), mesh });
  };
  // 沿用 M1 每朵云的位置和大小；近处的随风移动并在地上投影，地平线上的保持不动
  manifest.meshes.filter(m => m.kind === 'cloud').forEach(m => {
    const w = Math.max(m.max[0] - m.min[0], m.max[1] - m.min[1]) * 1.6, cx = (m.min[0] + m.max[0]) / 2, cy = (m.min[1] + m.max[1]) / 2, far = Math.hypot(cx, cy) > 5200;
    addCloud(cx, cy, (m.min[2] + m.max[2]) / 2 + (far ? 0 : 130), w, !far, !far);
  });
  // 再散一批小云朵，天空不空
  for (let i = 0; i < 30; i++) { const a = rnd() * 6.283, r = 1400 + rnd() * 7200; addCloud(Math.cos(a) * r, Math.sin(a) * r, 560 + rnd() * 900 + r * .05, 200 + rnd() * 480, r < 5000, false); }
  const sunFlat = new THREE.Vector2(sun.x, sun.y).divideScalar(sun.z), toCam = new THREE.Vector3(), side = new THREE.Vector3(), up = new THREE.Vector3(0, 0, 1), basis = new THREE.Matrix4();
  const SPAN = 10400, speed = 9;

  // 风线：偶尔出现的细白弧线，让风看得见
  const N = 90, strip = new THREE.PlaneGeometry(1, 1, 10, 1), seeds = new Float32Array(N * 4); for (let i = 0; i < seeds.length; i++) seeds[i] = Math.random();
  const sg = new THREE.InstancedBufferGeometry(); sg.setAttribute('position', strip.attributes.position); sg.setAttribute('uv', strip.attributes.uv); sg.setIndex(strip.index);
  sg.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4)); sg.instanceCount = N; sg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  const streaks = new THREE.Mesh(sg, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindWind({ uEye: { value: new THREE.Vector3() } }),
    vertexShader: `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      ${windGLSL}
      attribute vec4 aSeed; uniform vec3 uEye; varying float vA; varying vec2 vUv;
      void main() {
        const vec3 BOX = vec3(150.0, 150.0, 46.0);
        vec3 flow = vec3(wbWindDir * 21.0, 0.0) * wbTime * (.8 + .4 * aSeed.w);
        vec3 c = mod(aSeed.xyz * BOX + flow - uEye + BOX * .5, BOX) - BOX * .5;
        float len = mix(7.0, 17.0, aSeed.w), s = position.x * len, life = sin(wbTime * (.25 + .3 * aSeed.x) + aSeed.y * 40.0);
        vec3 along = vec3(wbWindDir, 0.0), p = uEye + c + along * s;
        p.z += sin(s * .35 + wbTime * 1.7 + aSeed.z * 20.0) * .5; p.xy += vec2(-wbWindDir.y, wbWindDir.x) * sin(s * .22 + aSeed.x * 9.0) * .6;
        vec3 sideways = normalize(cross(along, normalize(cameraPosition - p)));
        p += sideways * position.y * mix(.04, .09, aSeed.z);
        vec3 edge = 1.0 - smoothstep(BOX * .36, BOX * .5, abs(c));
        vA = smoothstep(.55, .95, life) * edge.x * edge.y * edge.z * (1.0 - pow(abs(position.x) * 2.0, 3.0)) * wbWindPower; vUv = uv;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: `
      #include <common>
      #include <logdepthbuf_pars_fragment>
      varying float vA; varying vec2 vUv;
      void main() {
        #include <logdepthbuf_fragment>
        gl_FragColor = vec4(vec3(1.0, .99, .95), vA * .42 * (1.0 - abs(vUv.y - .5) * 2.0));
        #include <colorspace_fragment>
      }`,
  }));
  streaks.frustumCulled = false; streaks.renderOrder = 3; streaks.name = '风线'; group.add(streaks);

  // 飘絮和花瓣：贴近地面飞时才看得到
  const M = 420, mq = new THREE.PlaneGeometry(1, 1), ms = new Float32Array(M * 4); for (let i = 0; i < ms.length; i++) ms[i] = Math.random();
  const mg = new THREE.InstancedBufferGeometry(); mg.setAttribute('position', mq.attributes.position); mg.setIndex(mq.index);
  mg.setAttribute('aSeed', new THREE.InstancedBufferAttribute(ms, 4)); mg.instanceCount = M; mg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  const motes = new THREE.Mesh(mg, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: bindWind({ uEye: { value: new THREE.Vector3() }, uShow: { value: 1 } }),
    vertexShader: `
      #include <common>
      #include <logdepthbuf_pars_vertex>
      ${windGLSL}
      attribute vec4 aSeed; uniform vec3 uEye; uniform float uShow; varying float vA; varying vec3 vC; varying vec2 vP;
      void main() {
        const vec3 BOX = vec3(64.0, 64.0, 22.0);
        vec3 flow = vec3(wbWindDir * (5.0 + 5.0 * aSeed.w), -.25 - .3 * aSeed.z) * wbTime;
        vec3 c = mod(aSeed.xyz * BOX + flow - uEye + BOX * .5, BOX) - BOX * .5;
        c.z += sin(wbTime * (1.1 + aSeed.x) + aSeed.y * 30.0) * .6; c.xy += vec2(-wbWindDir.y, wbWindDir.x) * sin(wbTime * .9 + aSeed.w * 25.0) * .8;
        vec3 p = uEye + c, toCam = normalize(cameraPosition - p), side = normalize(cross(vec3(0.0, 0.0, 1.0), toCam) + vec3(1e-4, 0.0, 0.0)), lift = cross(toCam, side);
        float spin = wbTime * (2.0 + 4.0 * aSeed.x) + aSeed.y * 9.0, size = mix(.035, .085, aSeed.w);
        vec2 q = mat2(cos(spin), -sin(spin), sin(spin), cos(spin)) * (position.xy * vec2(1.0, .45 + .5 * abs(sin(spin * .7))));
        p += (side * q.x + lift * q.y) * size;
        vec3 edge = 1.0 - smoothstep(BOX * .36, BOX * .5, abs(c));
        vA = edge.x * edge.y * edge.z * uShow; vP = position.xy;
        vC = aSeed.z < .5 ? vec3(1.0, .98, .9) : (aSeed.z < .72 ? vec3(.96, .62, .72) : (aSeed.z < .9 ? vec3(.98, .86, .42) : vec3(.72, .9, .5)));
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: `
      #include <common>
      #include <logdepthbuf_pars_fragment>
      varying float vA; varying vec3 vC; varying vec2 vP;
      void main() {
        #include <logdepthbuf_fragment>
        gl_FragColor = vec4(vC * vC, vA * .9 * (1.0 - smoothstep(.3, .5, length(vP))));
        #include <colorspace_fragment>
      }`,
  }));
  motes.frustumCulled = false; motes.renderOrder = 3; motes.name = '飘絮'; group.add(motes);

  // 远处的鸟群：两队，绕着河谷慢慢盘旋
  const flockMat = new THREE.MeshBasicMaterial({ color: '#2B3A4A', side: THREE.DoubleSide, fog: false }), tri = pts => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flat(), 3)); return g; };
  const flocks = [{ n: 9, cx: 120, cy: -60, rx: 520, ry: 380, alt: 95, w: .028, ph: 0 }, { n: 7, cx: -420, cy: 380, rx: 360, ry: 300, alt: 150, w: -.035, ph: 2.1 }];
  const total = flocks.reduce((a, f) => a + f.n, 0), geos = [tri([[.5, 0, 0], [-.45, .09, 0], [-.45, -.09, 0]]), tri([[.18, 0, 0], [-.2, 0, 0], [-.32, 1.0, 0]]), tri([[.18, 0, 0], [-.32, -1.0, 0], [-.2, 0, 0]])];
  const flockMeshes = geos.map(g => { const im = new THREE.InstancedMesh(g, flockMat, total); im.frustumCulled = false; im.name = '鸟群'; group.add(im); return im; });
  const fm = new THREE.Matrix4(), fq = new THREE.Quaternion(), fq2 = new THREE.Quaternion(), fe = new THREE.Euler(), fp = new THREE.Vector3(), fs = new THREE.Vector3(1.5, 1.5, 1.5), xAxis = new THREE.Vector3(1, 0, 0);

  group.userData.update = (camera, time, agl) => {
    const shift = time * speed; let k = 0;
    for (const c of clouds) {
      c.pos.copy(c.base);
      if (c.drift) { c.pos.x = THREE.MathUtils.euclideanModulo(c.base.x + wind.dir.value.x * shift + SPAN / 2, SPAN) - SPAN / 2; c.pos.y = THREE.MathUtils.euclideanModulo(c.base.y + wind.dir.value.y * shift + SPAN / 2, SPAN) - SPAN / 2; }
      const edge = c.drift ? 1 - THREE.MathUtils.smoothstep(Math.max(Math.abs(c.pos.x), Math.abs(c.pos.y)), 4300, 5150) : 1;
      toCam.set(camera.position.x - c.pos.x, camera.position.y - c.pos.y, 0).normalize(); side.crossVectors(up, toCam);
      basis.makeBasis(side, up, toCam);
      c.mesh.position.copy(c.pos); c.mesh.quaternion.setFromRotationMatrix(basis);
      c.mesh.material.uniforms.uOpacity.value = edge; c.mesh.material.uniforms.uLight.value.set(sun.dot(side), sun.z).normalize();
      if (c.shadow && k < MAX_CLOUDS) { // 云影：沿阳光方向投到地面
        const drop = c.pos.z - 40;
        wind.clouds.value[k++].set(c.pos.x - sunFlat.x * drop, c.pos.y - sunFlat.y * drop, c.w * .5, .72 * edge);
      }
    }
    for (; k < MAX_CLOUDS; k++) wind.clouds.value[k].w = 0;
    streaks.material.uniforms.uEye.value.copy(camera.position); motes.material.uniforms.uEye.value.copy(camera.position);
    motes.material.uniforms.uShow.value = 1 - THREE.MathUtils.smoothstep(agl, 25, 60); motes.visible = agl < 60;
    let i = 0;
    for (const f of flocks) for (let b = 0; b < f.n; b++, i++) {
      const row = Math.ceil(b / 2), sgn = b % 2 ? 1 : -1, a = time * f.w + f.ph - row * .012 * Math.sign(f.w);
      const x = f.cx + Math.cos(a) * (f.rx + sgn * row * 2.6), y = f.cy + Math.sin(a) * (f.ry + sgn * row * 2.6);
      const yaw = Math.atan2(Math.cos(a) * f.ry * Math.sign(f.w), -Math.sin(a) * f.rx * Math.sign(f.w));
      fp.set(x, y, Math.max(terrain.height(x, y), 0) + f.alt + Math.sin(time * .4 + b) * 1.5);
      fq.setFromEuler(fe.set(-.25 * Math.sign(f.w), 0, yaw, 'ZYX'));
      const flap = Math.sin(time * 7.5 + b * 1.7) * .6;
      flockMeshes[0].setMatrixAt(i, fm.compose(fp, fq, fs));
      flockMeshes[1].setMatrixAt(i, fm.compose(fp, fq2.copy(fq).multiply(new THREE.Quaternion().setFromAxisAngle(xAxis, flap)), fs));
      flockMeshes[2].setMatrixAt(i, fm.compose(fp, fq2.copy(fq).multiply(new THREE.Quaternion().setFromAxisAngle(xAxis, -flap)), fs));
    }
    for (const m of flockMeshes) m.instanceMatrix.needsUpdate = true;
  };
  group.userData.stats = { clouds: clouds.length, cloudCards: pieces.length };
  return group;
}
