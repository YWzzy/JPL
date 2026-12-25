import * as THREE from 'three';
import { POOL_MIRROR } from './water.js';
import { paintMaterial, tile, WHITE } from './paint.js';

// 合批：主画面、倒影、两级投影都要把场景过一遍，网格越少四趟都越省。分三种情况——
// 1) 不动的普通件（石、木、瓦、灰泥）：贴图叠成一张数组（rgb 颜色、a 破边），共用一个材质，按方格并成大块；
// 2) 不动、但材质带自己着色片段的：同一种材质的并到一起；
// 3) 会动的件（门、桶、路牌）和离远了不画的室内：各自内部几种普通材质并成一个网格，照样能单独动、单独藏。
const SIZE = 1024, CELL = 64, SMALL = 90000; // SMALL：同一材质合起来不到这么多个索引就不再分格

const plain = p => p && !(p.leaf >= 0) && !p.body && !p.tail && !p.vert && !p.box && !p.map && !p.alphaTest && !p.uniforms;
// 着色片段里用到物体自身坐标的，顶点改成世界坐标以后就不对了，不能合
const movable = p => p && !p.vert && !p.box && !/\b(wbON?|modelMatrix|wbM)\b/.test((p.body || '') + (p.tail || ''));
const spanOf = p => Array.isArray(p.span) ? p.span : [p.span || 1, p.span || 1];
// 不同资产包里写法完全一样的材质算同一种；带贴图对象或 uniform 的只认材质本身
const kinds = new Map(), kindOf = m => { if (!kinds.has(m)) { const { name, ...p } = m.userData.paint; kinds.set(m, p.uniforms || p.map || p.brk ? m.uuid : JSON.stringify(p)); } return kinds.get(m); };

async function textureArray(names) {
  const data = new Uint8Array(SIZE * SIZE * 4 * (names.length + 1)).fill(255), cv = Object.assign(document.createElement('canvas'), { width: SIZE, height: SIZE }), cx = cv.getContext('2d', { willReadFrequently: true });
  for (let i = 3; i < SIZE * SIZE * 4; i += 4) data[i] = 128; // 第 0 层：白底、中性破边，给纯色件用
  const images = await Promise.all(names.map(n => Promise.all([tile(n + '_col.jpg', true).userData.ready, tile(n + '_brk.jpg', false).userData.ready]))), read = im => { cx.drawImage(im, 0, 0, SIZE, SIZE); return cx.getImageData(0, 0, SIZE, SIZE).data; };
  images.forEach(([col, brk], n) => { const off = SIZE * SIZE * 4 * (n + 1); data.set(read(col), off); const b = read(brk); for (let i = 0; i < b.length; i += 4) data[off + i + 3] = b[i]; });
  const t = new THREE.DataArrayTexture(data, SIZE, SIZE, names.length + 1); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  t.onUpdate = () => { t.image.data = null; }; return t; // 传给显卡以后，内存里这份（七十多兆）就不留了
}

// list：[{ g 几何, m 矩阵, p 材质参数 }] → 一个几何。names 给出时按贴图数组写层号、把 span 和纯色折进顶点
function bake(list, names) {
  let nv = 0, ni = 0; for (const { g } of list) { nv += g.attributes.position.count; ni += g.index.count; }
  const P = new Float32Array(nv * 3), N = new Int8Array(nv * 4), T = new Float32Array(nv * 2), C = new Uint8Array(nv * 4), A = new Uint8Array(nv * 4), L = names && new Uint8Array(nv * 4), I = nv < 65536 ? new Uint16Array(ni) : new Uint32Array(ni), v = new THREE.Vector3(), nm = new THREE.Matrix3(), col = new THREE.Color(), one = new THREE.Color(1, 1, 1); let at = 0, q = 0;
  for (const { g, m, p } of list) {
    const { position, normal, uv, aCol, aAux } = g.attributes, n = position.count, ix = g.index.array, sp = names ? spanOf(p) : [1, 1], lay = names && p.tex ? names.indexOf(p.tex) + 1 : 0, f = names && p.flat ? col.set(p.flat) : one, k = [Math.sqrt(f.r), Math.sqrt(f.g), Math.sqrt(f.b)], glow = names && p.glow ? 255 : 0, flip = m.determinant() < 0; nm.getNormalMatrix(m);
    for (let i = 0; i < n; i++) {
      const j = at + i; v.fromBufferAttribute(position, i).applyMatrix4(m); P[j * 3] = v.x; P[j * 3 + 1] = v.y; P[j * 3 + 2] = v.z; v.fromBufferAttribute(normal, i).applyMatrix3(nm).normalize(); N[j * 4] = v.x * 127; N[j * 4 + 1] = v.y * 127; N[j * 4 + 2] = v.z * 127;
      T[j * 2] = uv.getX(i) / sp[0]; T[j * 2 + 1] = uv.getY(i) / sp[1]; for (let e = 0; e < 3; e++) { C[j * 4 + e] = Math.min(255, aCol.array[i * 4 + e] * k[e]); A[j * 4 + e] = aAux.array[i * 4 + e]; } C[j * 4 + 3] = 255; A[j * 4 + 3] = names ? glow : aAux.array[i * 4 + 3]; if (L) L[j * 4] = lay;
    }
    for (let i = 0; i < ix.length; i += 3) { I[q + i] = ix[i] + at; I[q + i + 1] = ix[i + (flip ? 2 : 1)] + at; I[q + i + 2] = ix[i + (flip ? 1 : 2)] + at; } at += n; q += ix.length;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(T, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(C, 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(A, 4, true)); if (L) g.setAttribute('aLayer', new THREE.BufferAttribute(L, 4)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g;
}

// roots 里的静物合并成一组网格，原来的网格从场景里拿掉。near(x,y,r) 返回这一格要不要进倒影；apart(网格) 为真的不并进大块，只在自己内部合
export async function mergeStill(roots, { near = () => true, apart = () => false, noMirror } = {}) {
  const still = [], own = new Map(), names = [], m4 = new THREE.Matrix4(), stats = { from: 0, to: 0, layers: 0 };
  const count = root => { let n = 0; root.traverse(o => { if (o.isMesh) n++; }); return n; };
  for (const root of roots) {
    root.updateMatrixWorld(true); stats.from += count(root);
    root.traverse(o => {
      if (!o.isMesh || !o.geometry.attributes.aCol) return; const p = o.material.userData.paint; if (!p) return;
      if (o.userData.still && !apart(o)) { if (plain(p) || movable(p)) still.push(o); if (!plain(p)) return; } else if (plain(p) && !o.isInstancedMesh && !o.children.length && !o.customDepthMaterial) { if (!own.has(o.parent)) own.set(o.parent, []); own.get(o.parent).push(o); } else return;
      if (p.tex && !names.includes(p.tex)) names.push(p.tex);
    });
  }
  for (const [k, l] of own) if (l.length < 2) own.delete(k);
  if (!still.length) return null; const map = await textureArray(names), cells = new Map(), box = new THREE.Box3(), c = new THREE.Vector3(), size3 = new THREE.Vector3(), size = new Map(), mats = {}, layered = side => mats[side] ||= paintMaterial({ name: '静物/' + side, map: WHITE, side, layers: map });
  const group = new THREE.Group(); group.name = '静物合批';
  for (const o of still) if (!plain(o.material.userData.paint)) { const k = kindOf(o.material); size.set(k, (size.get(k) || 0) + o.geometry.index.count * (o.isInstancedMesh ? o.count : 1)); }
  for (const o of still) {
    const p = o.material.userData.paint, easy = plain(p), kind = easy ? p.side || 'front' : kindOf(o.material), whole = !easy && size.get(kind) < SMALL, n = o.isInstancedMesh ? o.count : 1; o.geometry.boundingBox || o.geometry.computeBoundingBox();
    for (let i = 0; i < n; i++) {
      const m = new THREE.Matrix4(); if (o.isInstancedMesh) { o.getMatrixAt(i, m4); m.multiplyMatrices(o.matrixWorld, m4); } else m.copy(o.matrixWorld); box.copy(o.geometry.boundingBox).applyMatrix4(m).getCenter(c);
      // 不分格的批次跨得远，进不进倒影要一件件分，否则倒影里会冒出只有内墙的房子
      const wet = easy || near(c.x, c.y, box.getSize(size3).length() / 2), k = `${whole ? '全' : Math.floor(c.x / CELL) + ',' + Math.floor(c.y / CELL)}${wet ? '' : '岸上'}|${kind}`;
      if (!cells.has(k)) cells.set(k, { mat: easy ? layered(kind) : o.material, easy, wet, list: [] }); cells.get(k).list.push({ g: o.geometry, m, p });
    }
    o.removeFromParent();
  }
  for (const [key, { mat, easy, wet, list }] of cells) {
    const g = bake(list, easy && names), mesh = new THREE.Mesh(g, mat), s = g.boundingSphere; mesh.name = '静物 ' + (easy ? key : key.split('|')[0] + '|' + mat.name); mesh.castShadow = true; if (noMirror !== undefined && !(wet && near(s.center.x, s.center.y, s.radius))) { mesh.layers.set(noMirror); mesh.layers.enable(POOL_MIRROR); } group.add(mesh);
  }
  for (const [parent, l] of own) for (const side of new Set(l.map(o => o.material.userData.paint.side || 'front'))) {
    const some = l.filter(o => (o.material.userData.paint.side || 'front') === side); for (const o of some) { o.updateMatrix(); o.removeFromParent(); }
    const mesh = new THREE.Mesh(bake(some.map(o => ({ g: o.geometry, m: o.matrix, p: o.material.userData.paint })), names), layered(side)); mesh.name = some[0].name.split('/')[0] + '/合'; mesh.castShadow = some.some(o => o.castShadow); parent.add(mesh);
  }
  stats.to = group.children.length + roots.reduce((a, r) => a + count(r), 0); stats.layers = names.length + 1; group.userData.stats = stats; return group;
}
