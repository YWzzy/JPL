import * as THREE from 'three';
import { windGLSL, bindWind } from './wind.js';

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
function paintedMaterial(kind, texture, fly) {
  const mat = new THREE.MeshLambertMaterial({
    name:`河岸/${kind}`, vertexColors:true, side:foliage.has(kind) ? THREE.DoubleSide : THREE.FrontSide,
    toneMapped:false,
    ...(texture && kind !== 'rock' ? {map:texture} : {})
  });
  mat.customProgramCacheKey = () => `bank-paint-v1/${kind}${fly?'/fly':''}`;
  mat.onBeforeCompile = shader => {
    const rock = kind === 'rock', soil = kind === 'soil';
    let vertexDecl = '', vertexCode = '', fragmentDecl = '', paint = '';
    if (rock || soil) {
      vertexDecl += 'attribute vec3 surface; varying vec3 vBankSurface;\n';
      vertexCode += 'vBankSurface=surface;\n'; fragmentDecl += 'varying vec3 vBankSurface;\n';
    }
    if (rock) {
      vertexDecl += 'varying vec3 vRockPos; varying vec3 vRockNormal;\n';
      vertexCode += 'vRockPos=position/1.2; vRockNormal=normal;\n';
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
      bindWind(shader.uniforms);
      shader.vertexShader=windGLSL+'varying vec3 vWbWorld;\n'+shader.vertexShader.replace('#include <project_vertex>',`
        vec4 mvPosition=vec4(transformed,1.0); vec3 wbRoot=vec3(0.0);
        #ifdef USE_INSTANCING
          mvPosition=instanceMatrix*mvPosition; wbRoot=instanceMatrix[3].xyz;
        #endif
        { float hgt=max(mvPosition.z-wbRoot.z,0.0); vec2 sw=wbSway(wbRoot.xy,fract(wbRoot.x*.37+wbRoot.y*.61)); ${flySway[kind]||''} }
        vWbWorld=mvPosition.xyz;
        mvPosition=modelViewMatrix*mvPosition; gl_Position=projectionMatrix*mvPosition;`);
      if (!shader.vertexShader.includes('vWbWorld=mvPosition.xyz')) throw new Error('当前 Three.js 不匹配河岸风动管线');
      fragmentDecl=windGLSL+'varying vec3 vWbWorld;\n'+fragmentDecl;
    }
    shader.fragmentShader=fragmentDecl+shader.fragmentShader.replace('#include <shadowmap_pars_fragment>','#include <shadowmap_pars_fragment>\n#include <shadowmask_pars_fragment>');
    const anchor='vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;';
    if (!shader.fragmentShader.includes(anchor)) throw new Error('当前 Three.js 不匹配河岸材质管线');
    shader.fragmentShader=shader.fragmentShader.replace(anchor,`float visibility = getShadowMask()${fly?'*wbCloudShade(vWbWorld.xy)':''};
      vec3 towardSun=normalize(mat3(viewMatrix)*vec3(-.51917,-.51917,.67891));
      #if NUM_DIR_LIGHTS > 0
        towardSun=directionalLights[0].direction;
      #endif
      float lit=max(dot(normal,towardSun),0.)*visibility;
      vec3 outgoingLight; ${paint}`);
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
    response('plants.json').then(r=>r.json()),response('plants.bin').then(r=>r.arrayBuffer())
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
  for (const draw of doc.draws) {
    if (opts.skipLayers?.has(draw.layer)) continue;
    const {material:kind,name}=doc.geometries[draw.geometry];
    if (!materials.has(kind)) materials.set(kind,paintedMaterial(kind,textures[kind],opts.fly));
    const mesh=new THREE.InstancedMesh(geometries[draw.geometry],materials.get(kind),draw.count);
    const values=new Float32Array(bin,...draw.instances);
    for (let i=0,k=0;i<draw.count;++i,k+=15) {
      matrix.set(values[k],values[k+1],values[k+2],values[k+3],values[k+4],values[k+5],values[k+6],values[k+7],
        values[k+8],values[k+9],values[k+10],values[k+11],0,0,0,1);
      mesh.setMatrixAt(i,matrix); mesh.setColorAt(i,tint.fromArray(values,k+12));
    }
    mesh.instanceMatrix.needsUpdate=true; mesh.instanceColor.needsUpdate=true;
    mesh.name=`${draw.layer}/${name}`; mesh.castShadow=cast.has(kind); mesh.receiveShadow=true;
    mesh.computeBoundingSphere(); group.add(mesh);
  }
  group.userData.stats=doc.stats; group.userData.geometries=Object.fromEntries(geometries.map(g=>[g.name,g])); // 飞行模式拿这些原型去铺满全世界
  scene.add(group); return group;
}
