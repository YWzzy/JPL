import * as THREE from 'three';

// 从已载入的 M1 地形网格反推高度场：鸟的贴地避让、草和树的落点都用它，和画面里的地形是同一份数据。
const CORE = { n: 1401, cell: 2, min: -1400 };
const OUTER = { n: 521, cell: 20, min: -5200 };
const NONE = -1e4;

function raster(grid, spec, geo) {
  const p = geo.attributes.position.array, idx = geo.index.array, { n, cell, min } = spec;
  for (let t = 0; t < idx.length; t += 3) {
    const a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3;
    const ax = (p[a] - min) / cell, ay = (p[a + 1] - min) / cell, bx = (p[b] - min) / cell, by = (p[b + 1] - min) / cell;
    const cx = (p[c] - min) / cell, cy = (p[c + 1] - min) / cell;
    const den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
    if (Math.abs(den) < 1e-12) continue;
    const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 1e-3)), x1 = Math.min(n - 1, Math.floor(Math.max(ax, bx, cx) + 1e-3));
    const y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) - 1e-3)), y1 = Math.min(n - 1, Math.floor(Math.max(ay, by, cy) + 1e-3));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const wa = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den, wb = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den, wc = 1 - wa - wb;
      if (wa < -2e-3 || wb < -2e-3 || wc < -2e-3) continue;
      grid[y * n + x] = wa * p[a + 2] + wb * p[b + 2] + wc * p[c + 2];
    }
  }
}

function bilinear(grid, spec, x, y) {
  const gx = Math.min(spec.n - 1.001, Math.max(0, (x - spec.min) / spec.cell)), gy = Math.min(spec.n - 1.001, Math.max(0, (y - spec.min) / spec.cell));
  const ix = gx | 0, iy = gy | 0, fx = gx - ix, fy = gy - iy, i = iy * spec.n + ix;
  return (grid[i] * (1 - fx) + grid[i + 1] * fx) * (1 - fy) + (grid[i + spec.n] * (1 - fx) + grid[i + spec.n + 1] * fx) * fy;
}

export function buildTerrain(world, landImage) {
  const core = new Float32Array(CORE.n * CORE.n).fill(NONE), outer = new Float32Array(OUTER.n * OUTER.n).fill(NONE);
  const river = new Float32Array(CORE.n * CORE.n).fill(NONE);
  for (const mesh of world.children) {
    if (mesh.name.startsWith('TER_Core')) raster(core, CORE, mesh.geometry);
    else if (mesh.name === 'TER_Outer') raster(outer, OUTER, mesh.geometry);
    else if (mesh.name === 'WAT_River') raster(river, CORE, mesh.geometry);
  }
  const hole = outer.map(v => v === NONE ? 1 : 0); for (let i = 0; i < outer.length; i++) if (hole[i]) outer[i] = -38;
  for (let y = 0; y < CORE.n; y++) for (let x = 0; x < CORE.n; x++) {
    const i = y * CORE.n + x;
    if (core[i] === NONE) core[i] = bilinear(outer, OUTER, CORE.min + x * CORE.cell, CORE.min + y * CORE.cell);
  }
  // 外圈网格中间挖空的地方补上内圈的高度，否则两圈交界那 20 米会混进海底的 -38
  for (let y = 0; y < OUTER.n; y++) for (let x = 0; x < OUTER.n; x++) { const X = OUTER.min + x * OUTER.cell, Y = OUTER.min + y * OUTER.cell; if (hole[y * OUTER.n + x] && Math.abs(X) <= 1400 && Math.abs(Y) <= 1400) outer[y * OUTER.n + x] = bilinear(core, CORE, X, Y); }
  const inCore = (x, y) => Math.abs(x) < 1399 && Math.abs(y) < 1399;
  const height = (x, y) => inCore(x, y) ? bilinear(core, CORE, x, y)
    : (Math.abs(x) < 5199 && Math.abs(y) < 5199 ? bilinear(outer, OUTER, x, y) : -38);
  // 水面高度：河面网格处取河面；海平面为 0。没有水返回 NONE。
  const water = (x, y) => {
    let w = NONE;
    if (inCore(x, y)) {
      const gx = Math.round((x - CORE.min) / CORE.cell), gy = Math.round((y - CORE.min) / CORE.cell);
      w = river[gy * CORE.n + gx];
    }
    return height(x, y) < 0 ? Math.max(w, 0) : w;
  };
  const normal = (x, y, out) => {
    const e = 2, dx = (height(x + e, y) - height(x - e, y)) / (2 * e), dy = (height(x, y + e) - height(x, y - e)) / (2 * e);
    return out.set(-dx, -dy, 1).normalize();
  };
  // GPU 用：R 为地面高度，G 为水面高度（无水为 NONE）
  const data = new Float32Array(CORE.n * CORE.n * 2);
  for (let i = 0; i < core.length; i++) { data[i * 2] = core[i]; data[i * 2 + 1] = core[i] < 0 ? Math.max(river[i], 0) : river[i]; }
  const texture = new THREE.DataTexture(data, CORE.n, CORE.n, THREE.RGFormat, THREE.FloatType);
  texture.minFilter = texture.magFilter = THREE.NearestFilter; texture.needsUpdate = true;
  // CPU 用的地表色：判断哪里是草地（绿）、哪里是岩石、雪、沙
  const S = 700, cv = Object.assign(document.createElement('canvas'), { width: S, height: S }), cx = cv.getContext('2d', { willReadFrequently: true });
  cx.drawImage(landImage, 0, 0, S, S);
  const px = cx.getImageData(0, 0, S, S).data;
  const green = (x, y) => {
    if (!inCore(x, y)) return 0;
    const u = Math.min(S - 1, Math.max(0, Math.floor((x / 2800 + .5) * S))), v = Math.min(S - 1, Math.max(0, Math.floor((.5 - y / 2800) * S))), i = (v * S + u) * 4;
    return (px[i + 1] - Math.max(px[i], px[i + 2])) / 255;
  };
  return { height, water, normal, green, texture, NONE };
}

// 顶点着色器里取地面：返回 (地面高度, 水面高度, 坡度 dx, 坡度 dy)
export const groundGLSL = `
  uniform sampler2D wbHeight; uniform vec2 wbGroundAt; // wbGroundAt：高度图的中心，不传就是原点；漫游页走到富士山那边时会换
  vec4 wbGround(vec2 p) {
    vec2 g = clamp((p - wbGroundAt + 1400.0) / 2.0, vec2(0.0), vec2(1399.0)); vec2 f = fract(g); ivec2 i = ivec2(floor(g));
    vec2 a = texelFetch(wbHeight, i, 0).rg, b = texelFetch(wbHeight, i + ivec2(1, 0), 0).rg;
    vec2 c = texelFetch(wbHeight, i + ivec2(0, 1), 0).rg, d = texelFetch(wbHeight, i + ivec2(1, 1), 0).rg;
    return vec4(mix(mix(a.x, b.x, f.x), mix(c.x, d.x, f.x), f.y), max(max(a.y, b.y), max(c.y, d.y)), (b.x - a.x) * .5, (c.x - a.x) * .5);
  }
`;
