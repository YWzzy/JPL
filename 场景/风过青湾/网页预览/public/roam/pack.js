import * as THREE from 'three';
import { paintMaterial, snowCoat } from './paint.js';
import { fetchBin, get } from '../bin.js';
import { aged } from './aging.js';

// 资产包：Blender 里建好的物体（scripts/m4_export.py 导出），坐标与 Blender 一致（Z 朝上、米）。
const base = new URL('../assets/m4/', import.meta.url), TYPES = { u8: Uint8Array, i8: Int8Array, u16: Uint16Array, u32: Uint32Array, f32: Float32Array };
const cache = new Map();

export function loadPack(name) { if (!cache.has(name)) cache.set(name, read(name)); return cache.get(name); }

const CAPS = { hero: .40, people: .40, sheep: .52, critters: .36, shepherd: .40, rooms: 0, sealife: 0, hero_yukata: .40, letters: .35, horse: .45 }; // 雪天各包能积多少雪，没写的照常盖满
// 景点里的草地、泥地、柏油、碎石、水泥，还有青苔、树皮、岩石，换成 M17 那套手绘贴图（scripts/m17_ground.py 的 SKINS，平均色和原来一样）：原贴图名 → [新贴图, 一格多少米]
const SURF = { TEX_M13_Waters_Grass: ['TEX_M17_Turf', 3], TEX_M13_Waters_Earth: ['TEX_M17_Earth', 2.6], TEX_M13_Rail_Asphalt: ['TEX_M17_Tar', 3], TEX_M13_Ways_Road: ['TEX_M17_Tar', 3], TEX_M8_Bath_Gravel: ['TEX_M17_Pebble', 1.6], TEX_M13_Ways_Concrete: ['TEX_M17_Cement', 3], TEX_M8_Bath_Moss: ['TEX_M17_Moss', 1.5], TEX_M8_Bath_Bark: ['TEX_M17_Bark', 1.2], TEX_M4_Woods_Bark: ['TEX_M17_Trunk', 1.2], TEX_M8_Bath_Rock: ['TEX_M17_Cliff', 2.6] };
const ground2 = spec => { const to = SURF[spec.tex]; return to ? { ...spec, tex: to[0], span: to[1] } : spec; };
async function read(name) {
  const doc = await (await get(name + '.json', base)).json(), bin = await fetchBin(doc.bin, base);
  if (doc.format !== 'windbay-pack-1') throw new Error('不认识的资产包格式：' + name);
  for (const [k, spec] of Object.entries(doc.materials)) if (name in CAPS) doc.materials[k] = { ...spec, cap: CAPS[name] };
  for (const [k, spec] of Object.entries(doc.materials)) doc.materials[k] = ground2(aged(name, k, spec)); // 墙皮、锈、青苔这些使用痕迹（aging.js）
  const view = (t, off, n) => new TYPES[t](bin, off, n), mats = {};
  for (const [k, spec] of Object.entries(doc.materials)) mats[k] = k === 'MAT_M8_Snow' ? snowCoat() : paintMaterial({ name: k, ...spec, ...(/(plant|leaf|moss)$/i.test(k) ? { leaf: /Bath_Plant$/.test(k) ? .86 : /moss$/i.test(k) ? .55 : .35 } : {}) }); // 盆栽、爬藤、青苔跟着季节变色；温泉庭院里多是松和竹，常青
  const skins = {};
  for (const [k, s] of Object.entries(doc.skins || {})) skins[k] = s;
  const objects = {};
  for (const o of doc.objects) {
    const parts = o.parts.map(p => {
      const g = new THREE.BufferGeometry(), q = view('u16', p.position, p.v * 3), P = new Float32Array(p.v * 3), k = p.max.map((m, i) => (m - p.min[i]) / 65535);
      for (let i = 0; i < P.length; i += 3) for (let j = 0; j < 3; j++) P[i + j] = p.min[j] + q[i + j] * k[j];
      g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(view('i8', p.normal, p.v * 4), 4, true));
      const n4 = g.attributes.normal, N = new Float32Array(p.v * 3); for (let i = 0; i < p.v; i++) { N[i * 3] = n4.getX(i); N[i * 3 + 1] = n4.getY(i); N[i * 3 + 2] = n4.getZ(i); } g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
      const uq = view('u16', p.uv, p.v * 2), T = new Float32Array(p.v * 2), uk = p.uvmax.map((m, i) => (m - p.uvmin[i]) / 65535);
      for (let i = 0; i < T.length; i += 2) { T[i] = p.uvmin[0] + uq[i] * uk[0]; T[i + 1] = p.uvmin[1] + uq[i + 1] * uk[1]; }
      g.setAttribute('uv', new THREE.BufferAttribute(T, 2));
      g.setAttribute('aCol', new THREE.BufferAttribute(view('u8', p.col, p.v * 4), 4, true)); g.setAttribute('aAux', new THREE.BufferAttribute(view('u8', p.aux, p.v * 4), 4, true));
      if (p.skinIndex !== undefined) { g.setAttribute('skinIndex', new THREE.BufferAttribute(view('u8', p.skinIndex, p.v * 4), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(view('u8', p.skinWeight, p.v * 4), 4, true)); }
      g.setIndex(new THREE.BufferAttribute(view(p.it, p.index, p.n), 1)); g.computeBoundingBox(); g.computeBoundingSphere(); g.name = o.name + '/' + p.mat;
      return { geometry: g, material: mats[p.mat], mat: p.mat };
    });
    if (o.name.startsWith('Flat')) for (const p of parts) { const a = p.geometry.attributes.aAux.array; for (let i = 3; i < a.length; i += 4) a[i] = 255; } /* 钢筋混凝土的楼：剥落出来的底子不一样（aging.js） */
    objects[o.name] = { name: o.name, parts, matrix: new THREE.Matrix4().fromArray(o.matrix), props: o.props || {}, skin: o.skin };
  }
  return { name, doc, objects, materials: mats, skins, cols: doc.cols || [], walks: doc.walks || [], marks: doc.marks || [] };
}

// 单个物体 → 一组网格。keep=true 时保留它在资产里的位置（门、桶这类要单独动的件，原点就是转轴）。
export function build(obj, { keep = true, cast = true } = {}) {
  const g = new THREE.Group(); g.name = obj.name;
  for (const p of obj.parts) { const m = new THREE.Mesh(p.geometry, p.material); m.name = obj.name + '/' + p.mat; m.castShadow = cast && !obj.name.startsWith('WATER_'); g.add(m); } // 水面不投影
  if (keep) obj.matrix.decompose(g.position, g.quaternion, g.scale);
  g.userData.props = obj.props; return g;
}
// 整包 → 一组，按物体名可取：group.userData.parts['DOOR_main']
export function buildPack(pack, { filter = () => true } = {}) {
  const g = new THREE.Group(); g.name = pack.name; g.userData.parts = {};
  for (const o of Object.values(pack.objects)) if (!o.skin && filter(o.name)) { const m = build(o); g.add(m); g.userData.parts[o.name] = m; }
  return g;
}
// 实例化：matrices 为 Matrix4 数组，tints 可选 Color 数组。返回一组 InstancedMesh（每种材质一个）。
export function instance(obj, matrices, { tints, cast = true } = {}) {
  const g = new THREE.Group(); g.name = obj.name + '×' + matrices.length;
  for (const p of obj.parts) {
    const m = new THREE.InstancedMesh(p.geometry, p.material, matrices.length); m.castShadow = cast; m.name = g.name + '/' + p.mat;
    matrices.forEach((x, i) => m.setMatrixAt(i, x)); if (tints) tints.forEach((c, i) => m.setColorAt(i, c)); m.computeBoundingSphere(); g.add(m);
  }
  return g;
}
// 带骨骼的物体：同一副骨架下的所有网格共用一个 skeleton。返回 { group, bones: {名字: Bone}, meshes, skeleton }。
export function buildSkinned(pack, skinName = Object.keys(pack.skins)[0]) {
  const spec = pack.skins[skinName], bones = spec.bones.map(b => { const n = new THREE.Bone(); n.name = b.name; new THREE.Matrix4().fromArray(b.rest).decompose(n.position, n.quaternion, n.scale); n.userData.rest = { p: n.position.clone(), q: n.quaternion.clone() }; return n; });
  const group = new THREE.Group(); group.name = skinName;
  spec.bones.forEach((b, i) => (b.parent < 0 ? group : bones[b.parent]).add(bones[i])); group.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton(bones), meshes = [];
  for (const o of Object.values(pack.objects)) if (o.skin === skinName) for (const p of o.parts) {
    const m = new THREE.SkinnedMesh(p.geometry, p.material); m.name = o.name + '/' + p.mat; m.castShadow = true; m.frustumCulled = false; m.bind(skeleton, new THREE.Matrix4()); group.add(m); meshes.push(m);
  }
  return { group, bones: Object.fromEntries(bones.map(b => [b.name, b])), meshes, skeleton };
}
