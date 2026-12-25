import * as THREE from 'three';

// 预热：第一次看见某种东西时，浏览器要现编着色器、现传贴图和顶点，会顿几十到两百毫秒。开场前先备好，路上才不卡。
// 着色器在开场前一起编（浏览器能并行）；顶点和显卡那一头的准备分摊到标题页和开场后的空闲帧里做。小图的采样数要和正式画布一样，不然显卡还得再备一份。
export function makeWarm({ gl, scene, camera, target }) {
  const queue = [], seen = new Set(), tiny = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: target.samples }), extra = [], id = o => o.geometry.uuid + (Array.isArray(o.material) ? '' : o.material.uuid) + (o.isInstancedMesh ? o.instanceColor ? 'c' : 'i' : o.isSkinnedMesh ? 's' : '');
  // 换着用的材质（水上、水下各一份之类）场景里一次只挂一种，另一种由各模块报上来
  const alt = (mesh, material) => extra.push([mesh, material]);
  const like = (o, material = o.material) => { let m; if (o.isInstancedMesh) { m = new THREE.InstancedMesh(o.geometry, material, 1); if (o.instanceColor) m.setColorAt(0, new THREE.Color(1, 1, 1)); } else m = new o.constructor(o.geometry, material); m.frustumCulled = false; m.layers.mask = o.layers.mask; return m; };
  const add = root => root.traverse(o => { if (!(o.isMesh || o.isPoints || o.isLine) || o.isSkinnedMesh || !o.geometry) return; const k = id(o); if (!seen.has(k)) { seen.add(k); queue.push(o); } });
  return {
    alt, add, get left() { return queue.length; },
    async compile() {
      const spare = new THREE.Group(); for (const [o, m] of extra) spare.add(like(o, m)); const prev = gl.getRenderTarget(); gl.setRenderTarget(target); // 编出来的版本跟着画布的颜色格式走，要先换到正式画布上
      try { const jobs = [gl.compileAsync(scene, camera)]; if (spare.children.length) jobs.push(gl.compileAsync(spare, camera, scene)); gl.setRenderTarget(prev); await Promise.race([Promise.all(jobs), new Promise(r => setTimeout(r, 12000))]); } catch (e) { console.warn('着色器没能提前编好，用到时再编：', e); } finally { gl.setRenderTarget(prev); }
      add(scene); for (const m of spare.children) if (!seen.has(id(m))) { seen.add(id(m)); queue.push(m); }
    },
    // 每帧画完以后调用：还有空就挑几件，单独画到一张 4×4 的小图上，数据就传过去了
    step(ms = 2.5) {
      if (!queue.length) return; const t = performance.now(), hidden = [], auto = gl.shadowMap.autoUpdate, prev = gl.getRenderTarget(); for (const o of scene.children) if (o.visible && !o.isLight) { o.visible = false; hidden.push(o); } gl.shadowMap.autoUpdate = false; gl.setRenderTarget(tiny);
      do { const o = queue.pop(), m = like(o); m.onBeforeRender = o.onBeforeRender; scene.add(m); try { gl.render(scene, camera); } finally { scene.remove(m); if (m.isInstancedMesh) m.dispose(); } } while (queue.length && performance.now() - t < ms);
      gl.setRenderTarget(prev); gl.shadowMap.autoUpdate = auto; for (const o of hidden) o.visible = true; if (!queue.length) tiny.dispose();
    },
  };
}
