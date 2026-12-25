import * as THREE from 'three';
import { windGLSL, bindWind } from './wind.js';
import { fetchBin } from './bin.js';

const base = new URL('./assets/', import.meta.url);
const itemSize = {position:3, normal:3, color:3, uv:2, surface:3, ground:3};
const cast = new Set(['leaf','core','bark','twig','petal','rock','soil']);
const foliage = new Set(['leaf','carpet','meadow','petal']);

// 保留 Lambert 的实例、深度、投影、色彩空间和雾管线；替换最终直射光为与源画一致的分档色。
// 使用场景方向光；未启用阴影时，Three 自带的 getShadowMask() 返回 1。
// 飞行模式下各类植物随风摆动的方式（世界坐标，实例变换之后）
const flySway = {
  carpet: 'float k=hgt*hgt/(hgt+.25); mvPosition.xy+=sw*k*.55; mvPosition.z-=length(sw)*k*.18;',
  meadow: 'float k=hgt*hgt/(hgt+.25); mvPosition.xy+=sw*k*.50; mvPosition.z-=length(sw)*k*.16;',
  leaf: `float away=length(mvPosition.xyz-wbRoot); vec2 limb=wbSway(wbRoot.xy*.3,.3);
    mvPosition.xy+=limb*.11+sw*away*.06; mvPosition.z+=sin(wbTime*3.7+wbRoot.x*3.1+wbRoot.y*1.7+away*5.)*.035*away*wbWindPower;`,
  twig: 'vec2 limb=wbSway(wbRoot.xy*.3,.3); mvPosition.xy+=limb*.11;',
  petal: 'mvPosition.xy+=wbSway(mvPosition.xy,.5)*.05;',
};
// 漫游页：不需要逐个实例化的件（石头、土、树干、细枝、零星的草花）按材质并成一个网格，84 次绘制降到二十来次。
// 顶点直接写成世界坐标；石头的贴图按自身坐标投影、草和枝条的摆动按根部算，所以另带 aObj/aObjN、aRoot。
const MERGE = new Set(['rock','soil','bark','core','twig','meadow','petal']);
function mergeDraws(list) { // list：[{ geo, matrix, tint }]
  let nv=0, ni=0; for (const {geo} of list) { nv+=geo.attributes.position.count; ni+=geo.index.count; }
  const out={}, names=Object.keys(list[0].geo.attributes), index=nv<65536?new Uint16Array(ni):new Uint32Array(ni), v=new THREE.Vector3(), nm=new THREE.Matrix3(); let o=0, q=0;
  for (const k of [...names,'aRoot','aObj','aObjN']) out[k]=new Float32Array(nv*(itemSize[k]||3));
  for (const {geo,matrix,tint} of list) {
    const A=geo.attributes, n=A.position.count, e=matrix.elements; nm.getNormalMatrix(matrix);
    for (const k of names) if (k!=='position'&&k!=='normal'&&k!=='color') out[k].set(A[k].array,o*itemSize[k]);
    out.aObj.set(A.position.array,o*3); out.aObjN.set(A.normal.array,o*3);
    for (let i=0;i<n;i++) { const j=(o+i)*3; v.fromBufferAttribute(A.position,i).applyMatrix4(matrix).toArray(out.position,j); v.fromBufferAttribute(A.normal,i).applyMatrix3(nm).normalize().toArray(out.normal,j);
      out.color[j]=A.color.getX(i)*tint.r; out.color[j+1]=A.color.getY(i)*tint.g; out.color[j+2]=A.color.getZ(i)*tint.b; out.aRoot[j]=e[12]; out.aRoot[j+1]=e[13]; out.aRoot[j+2]=e[14]; }
    const ix=geo.index.array; for (let i=0;i<ix.length;i++) index[q+i]=ix[i]+o; o+=n; q+=ix.length;
  }
  const g=new THREE.BufferGeometry(); for (const [k,a] of Object.entries(out)) g.setAttribute(k,new THREE.BufferAttribute(a,itemSize[k]||3)); g.setIndex(new THREE.BufferAttribute(index,1)); g.computeBoundingSphere(); return g;
}
// 树干根部那一圈：中心取物体原点，半径取离地半米到两米半之间各点离轴的平均距离
function footOf(geo, matrix) {
  const p=geo.attributes.position, z0=geo.boundingBox.min.z; let r=0, n=0; for (let i=0;i<p.count;i++) { const h=p.getZ(i)-z0; if (h>.5&&h<2.5) { r+=Math.hypot(p.getX(i),p.getY(i)); n++; } }
  return { x:matrix.elements[12], y:matrix.elements[13], r:n?r/n:.3 };
}
function paintedMaterial(kind, texture, fly, roam, merged) {
  const mat = new THREE.MeshLambertMaterial({
    name:`河岸/${kind}`, vertexColors:true, side:foliage.has(kind) ? THREE.DoubleSide : THREE.FrontSide,
    toneMapped:false,
    ...(texture && kind !== 'rock' ? {map:texture} : {})
  });
  mat.customProgramCacheKey = () => `bank-paint-v1/${kind}${roam?'/roam':fly?'/fly':''}${merged?'/merged':''}`;
  mat.onBeforeCompile = shader => {
    const rock = kind === 'rock', soil = kind === 'soil';
    let vertexDecl = '', vertexCode = '', fragmentDecl = '', paint = '';
    if (rock || soil) {
      vertexDecl += 'attribute vec3 surface; varying vec3 vBankSurface;\n';
      vertexCode += 'vBankSurface=surface;\n'; fragmentDecl += 'varying vec3 vBankSurface;\n';
    }
    if (rock) {
      vertexDecl += 'varying vec3 vRockPos; varying vec3 vRockNormal;\n';
      if (merged) vertexDecl += 'attribute vec3 aObj, aObjN;\n';
      vertexCode += merged ? 'vRockPos=aObj/1.2; vRockNormal=aObjN;\n' : 'vRockPos=position/1.2; vRockNormal=normal;\n';
      fragmentDecl += 'uniform sampler2D rockPaint; varying vec3 vRockPos; varying vec3 vRockNormal;\n';
      shader.uniforms.rockPaint={value:texture};
      paint = `vec3 w=pow(abs(normalize(vRockNormal)),vec3(5.0)); w/=max(w.x+w.y+w.z,0.0001);
        vec3 c=w.x*texture2D(rockPaint,vRockPos.yz).rgb+w.y*texture2D(rockPaint,vRockPos.xz).rgb+w.z*texture2D(rockPaint,vRockPos.xy).rgb;
        vec3 warm=c*mix(vec3(.88,.93,1.),vec3(1.05,1.,.93),vBankSurface.y);
        warm=mix(warm,vec3(.165,.25,.098),.68*smoothstep(.46,.60,vBankSurface.z));
        outgoingLight=mix(warm*vec3(.22,.33,.40),warm*vec3(.88,.79,.56),smoothstep(.06,.47,lit));
        outgoingLight=mix(outgoingLight,warm*vec3(1.24,1.20,1.15),smoothstep(.64,.94,lit));
        outgoingLight=mix(c*vec3(.10,.15,.15),outgoingLight,smoothstep(.055,.1,vBankSurface.x));`;
    } else if (soil) {
      vertexDecl+='attribute vec3 ground; varying vec3 vBankGround;\n'; vertexCode+='vBankGround=ground;\n'; fragmentDecl+='varying vec3 vBankGround;\n';
      paint=`outgoingLight=diffuseColor.rgb*mix(vec3(.20,.30,.28),vec3(.94,.90,.76),smoothstep(.06,.48,lit));
        outgoingLight*=mix(.70,1.0,smoothstep(.055,.1,vBankSurface.x));
        outgoingLight=mix(outgoingLight,vBankGround*mix(.66,1.,visibility),vBankSurface.y);`;
    } else if (kind==='bark') {
      paint=`vec3 mid=diffuseColor.rgb*vec3(.88,.82,.68);
        outgoingLight=mix(diffuseColor.rgb*vec3(.29,.36,.34),mid,smoothstep(.07,.4,lit));
        outgoingLight=mix(outgoingLight,diffuseColor.rgb*vec3(1.10,1.05,.92),smoothstep(.53,.87,lit));`;
    } else if (kind==='core') { paint='outgoingLight=diffuseColor.rgb;'; }
    else if (kind==='leaf') { paint=`outgoingLight=diffuseColor.rgb*mix(vec3(.62,.72,.67),vec3(1.),mix(.20,1.,visibility));`; }
    else if (kind==='carpet') { paint=`outgoingLight=mix(diffuseColor.rgb*vec3(.40,.42,.58)+vec3(.008,.011,.03),diffuseColor.rgb,visibility);`; }
    else {paint=`outgoingLight=mix(diffuseColor.rgb*vec3(.44,.50,.57)+vec3(.005),diffuseColor.rgb,smoothstep(0.,.78,.18+lit*.82));`;}
    shader.vertexShader=vertexDecl+shader.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>\n${vertexCode}`);
    if (fly) {
      bindWind(shader.uniforms); if (roam) Object.assign(shader.uniforms, roam.uniforms);
      shader.vertexShader=windGLSL+`varying vec3 vWbWorld;${merged?'attribute vec3 aRoot;':''}\n`+shader.vertexShader.replace('#include <project_vertex>',`
        vec4 mvPosition=vec4(transformed,1.0); vec3 wbRoot=${merged?'aRoot':'vec3(0.0)'};
        #ifdef USE_INSTANCING
          mvPosition=instanceMatrix*mvPosition; wbRoot=instanceMatrix[3].xyz;
        #endif
        { float hgt=max(mvPosition.z-wbRoot.z,0.0); vec2 sw=wbSway(wbRoot.xy,fract(wbRoot.x*.37+wbRoot.y*.61)); ${flySway[kind]||''} }
        vWbWorld=mvPosition.xyz;
        mvPosition=modelViewMatrix*mvPosition; gl_Position=projectionMatrix*mvPosition;`);
      if (!shader.vertexShader.includes('vWbWorld=mvPosition.xyz')) throw new Error('当前 Three.js 不匹配河岸风动管线');
      fragmentDecl=(roam?roam.glsl:windGLSL)+'varying vec3 vWbWorld;\n'+fragmentDecl;
    }
    shader.fragmentShader=fragmentDecl+shader.fragmentShader.replace('#include <shadowmap_pars_fragment>','#include <shadowmap_pars_fragment>\n#include <shadowmask_pars_fragment>');
    const anchor='vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;';
    if (!shader.fragmentShader.includes(anchor)) throw new Error('当前 Three.js 不匹配河岸材质管线');
    shader.fragmentShader=shader.fragmentShader.replace(anchor,`float visibility = getShadowMask()${fly?'*wbCloudShade(vWbWorld.xy)':''};
      vec3 towardSun=normalize(mat3(viewMatrix)*vec3(-.51917,-.51917,.67891));
      #if NUM_DIR_LIGHTS > 0
        towardSun=directionalLights[0].direction;
      #endif
      ${roam?'towardSun=normalize(mat3(viewMatrix)*wbSunDir); visibility=wbVis(vWbWorld, normalize(transformNormalByInverseViewMatrix(normal, viewMatrix)));':''}
      float lit=max(dot(normal,towardSun),0.)*visibility;
      ${roam&&kind==='petal'?'if (wbYear.w>.5) discard;':''}
      ${roam&&(foliage.has(kind)||kind==='core')?`diffuseColor.rgb=${/leaf|core/.test(kind)?'wbLeafYear(diffuseColor.rgb,fract(sin(dot(floor(vWbWorld.xy/8.0),vec2(12.9898,78.233)))*43758.5453),.15)':'wbGrassYear(diffuseColor.rgb,vWbWorld.xy)'};`:''}
      vec3 outgoingLight; ${roam?paint.replace('vBankGround*','wbGrassYear(vBankGround,vWbWorld.xy)*'):paint}
      ${roam?'outgoingLight=wbHaze(outgoingLight*wbMoodMul(smoothstep(.1,.6,lit)), vWbWorld, cameraPosition);':''}`);
  };
  return mat;
}

async function response(name) {
  const resp=await fetch(new URL(name,base));
  if (!resp.ok) throw new Error(`河岸资源 ${name}：HTTP ${resp.status}`);
  return resp;
}

export async function loadPlants(scene, opts = {}) {
  const [doc,bin]=await Promise.all([
    response('plants.json').then(r=>r.json()),fetchBin('plants.bin',base)
  ]);
  if (doc.format!==1 || doc.stats.binaryBytes!==bin.byteLength) throw new Error('河岸清单与二进制资产不匹配');
  const loader=new THREE.TextureLoader(), textures={};
  await Promise.all(Object.entries(doc.textures).map(async ([kind,file])=>{
    const tex=await loader.loadAsync(new URL(file,base).href); tex.name=file;
    tex.wrapS=tex.wrapT=THREE.RepeatWrapping; tex.colorSpace=THREE.SRGBColorSpace; textures[kind]=tex;
  }));
  const group=new THREE.Group(); group.name='M2 河弯植被与河岸';
  const materials=new Map();
  const geometries=doc.geometries.map(data=>{
    const geo=new THREE.BufferGeometry(); geo.name=data.name;
    for (const [key,[offset,length]] of Object.entries(data.attrs)) {
      geo.setAttribute(key,new THREE.BufferAttribute(new Float32Array(bin,offset,length),itemSize[key]));
    }
    geo.setIndex(new THREE.BufferAttribute(new Uint16Array(bin,...data.indices),1)); geo.computeBoundingSphere();
    return geo;
  });
  const matrix=new THREE.Matrix4(), tint=new THREE.Color();
  const read=(values,k)=>{ matrix.set(values[k],values[k+1],values[k+2],values[k+3],values[k+4],values[k+5],values[k+6],values[k+7],
    values[k+8],values[k+9],values[k+10],values[k+11],0,0,0,1); tint.fromArray(values,k+12); };
  let draws=doc.draws.filter(d=>!opts.skipLayers?.has(d.layer)).map(d=>({...d,values:new Float32Array(bin,...d.instances)}));
  if (opts.roam) {
    const solids={}, byKind=new Map(), shared=new Map(), box=new THREE.Box3(); // solids：各件的世界包围盒，合并以后碰撞还要用
    draws=draws.filter(d=>{
      const {material:kind,name}=doc.geometries[d.geometry], geo=geometries[d.geometry];
      if (MERGE.has(kind)) { for (let i=0;i<d.count;i++) { read(d.values,i*15); if (!byKind.has(kind)) byKind.set(kind,[]); byKind.get(kind).push({geo,matrix:matrix.clone(),tint:tint.clone()}); geo.boundingBox||geo.computeBoundingBox(); box.copy(geo.boundingBox).applyMatrix4(matrix); solids[name]=solids[name]?solids[name].union(box):box.clone(); if (kind==='bark') solids[name].foot=footOf(geo,matrix); } return false; }
      // 各处灌木用的是同几种叶簇：同一种几何的实例并到一次绘制里（大树的叶簇自成一套，不受影响）
      const same=shared.get(d.geometry); if (!same) { shared.set(d.geometry,d); return true; }
      const v=new Float32Array(same.values.length+d.values.length); v.set(same.values); v.set(d.values,same.values.length); same.values=v; same.count+=d.count; return false;
    });
    for (const [kind,list] of byKind) { const mesh=new THREE.Mesh(mergeDraws(list),paintedMaterial(kind,textures[kind],opts.fly,opts.roam,true)); mesh.name='河岸合并/'+kind; mesh.castShadow=cast.has(kind); group.add(mesh); }
    group.userData.solids=solids;
  }
  for (const draw of draws) {
    const {material:kind,name}=doc.geometries[draw.geometry], {values}=draw;
    if (!materials.has(kind)) materials.set(kind,paintedMaterial(kind,textures[kind],opts.fly,opts.roam));
    const mesh=new THREE.InstancedMesh(geometries[draw.geometry],materials.get(kind),draw.count);
    for (let i=0;i<draw.count;++i) { read(values,i*15); mesh.setMatrixAt(i,matrix); mesh.setColorAt(i,tint); }
    mesh.instanceMatrix.needsUpdate=true; mesh.instanceColor.needsUpdate=true;
    mesh.name=`${draw.layer}/${name}`; mesh.castShadow=cast.has(kind); mesh.receiveShadow=true;
    mesh.computeBoundingSphere(); group.add(mesh);
  }
  group.userData.stats=doc.stats; group.userData.geometries=Object.fromEntries(geometries.map(g=>[g.name,g])); // 飞行模式拿这些原型去铺满全世界
  scene.add(group); return group;
}
