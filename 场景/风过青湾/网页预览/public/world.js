import * as THREE from 'three';
import { windGLSL, bindWind } from './wind.js';
import { fetchBin } from './bin.js';

// 贴图色表来自 M1 材质；只在创建材质时从 sRGB 转为线性 RGB。
const rgb = hex => `vec3(${new THREE.Color(hex).toArray().map(v => v.toFixed(7)).join(',')})`;
const shade = rgb('#D3E2E8');
const worldURL = new URL('./assets/', import.meta.url);
const type = { uint8: Uint8Array, uint16: Uint16Array, uint32: Uint32Array, float32: Float32Array };

const shared = `
  varying vec3 wbPoint;
  varying vec2 wbUV;
  uniform vec3 wbSun;
  uniform sampler2D wbCoreShadow, wbOuterShadow;
  float wbShadow() {
    float extent = max(abs(wbPoint.x), abs(wbPoint.y));
    if (extent > 5200.0) return 1.0;
    return extent < 1396.0
      ? texture2D(wbCoreShadow, wbPoint.xy / 2800.0 + 0.5).r
      : texture2D(wbOuterShadow, wbPoint.xy / 10400.0 + 0.5).r;
  }
  vec3 wbAir(vec3 color, float d, float scale, float cap) {
    return mix(color, ${shade}, (1.0 - exp(-d / scale)) * cap);
  }
  // 周期梯度噪声：对超出屏幕分辨率的笔触取均值，避免远处水纹闪烁。
  vec2 wbGrad(vec2 p) {
    vec2 q = fract(p*vec2(.1031,.11369)); q += dot(q,q.yx+19.19);
    float a = fract((q.x+q.y)*q.x)*6.2831853;
    return vec2(cos(a),sin(a));
  }
  float wbNoise(vec2 p) {
    vec2 i=floor(p),f=fract(p),w=f*f*(3.0-2.0*f);
    float a=dot(wbGrad(i),f), b=dot(wbGrad(i+vec2(1,0)),f-vec2(1,0));
    float c=dot(wbGrad(i+vec2(0,1)),f-vec2(0,1)), e=dot(wbGrad(i+1.0),f-1.0);
    return mix(mix(a,b,w.x),mix(c,e,w.x),w.y);
  }
  float wbStroke(vec2 p) {
    float detail = wbNoise(p)*.48 + wbNoise(p*2.03+5.27)*.21;
    return .5 + detail * (1.0-smoothstep(.38,1.60,max(fwidth(p.x),fwidth(p.y))));
  }
`;

const surfaces = {
  landCore: `
    vec3 c = texture2D(wbColorMap, wbUV).rgb;
    float brush = wbStroke(vec2(wbPoint.x*.50, wbPoint.y*2.2));
    c *= 1.0 + (smoothstep(.36,.69,brush)-.5)*.11*(1.0-smoothstep(25.,140.,d));
    // 原材质的背光面乘冷色并保留地表色，云影和植物的实时投影相乘。
    float illuminated = smoothstep(.42,1.30,.20 + 1.28 * max(dot(wbNormal,wbSun),0.0) * shadow);
    c = mix(c*vec3(.40,.42,.58)+vec3(.008,.011,.03),c,illuminated);
    outgoingLight=wbAir(c,d,11000.,.9);
  `,
  sea: `
    float extent = max(abs(wbPoint.x),abs(wbPoint.y));
    float depth = extent < 1396.0 ? texture2D(wbDepthCore,wbPoint.xy/2800.0+.5).r
                                 : texture2D(wbDepthOuter,wbPoint.xy/10400.0+.5).r;
    if(extent>5200.0) depth=1.0;
    float farWater=smoothstep(250.,1700.,d);
    vec3 c = mix(${rgb('#7CC6B8')},${rgb('#3FA7A0')},clamp(depth/.10,0.,1.));
    c=mix(c,${rgb('#2D9693')},clamp((depth-.10)/.24,0.,1.));
    c=mix(c,${rgb('#1F7F97')},clamp((depth-.34)/.66,0.,1.));
    c=mix(c,${rgb('#1C7793')},farWater*.8);
    vec2 p = mat2(.7071,.7071,-.7071,.7071) * (wbPoint.xy * vec2(.03,.22));
    float wave=wbStroke(p);
    c=mix(c,${rgb('#176A87')},(1.-smoothstep(.33,.37,wave))*.22);
    c=mix(c,${rgb('#86C6CC')},smoothstep(.685,.70,wave)*(1.-smoothstep(.25,1.,farWater))*.6);
    float foam=(1.-smoothstep(.03,.14,depth))*smoothstep(.45,.55,wbStroke(wbPoint.xy*.07));
    c=mix(c,${rgb('#D8E8DA')},foam*.85);
    c=mix(c*vec3(.62,.68,.82),c,shadow);
    outgoingLight=wbAir(c,d,14000.,.92);
  `,
  river: `
    float edge = wbRiver.x, steep = wbRiver.y;
    vec3 c=mix(${rgb('#52A6CC')},${rgb('#2E7566')},smoothstep(.35,1.,edge));
    float shallow=smoothstep(.56,.62,wbStroke(wbUV*vec2(2.2,1.1)))*smoothstep(.25,.8,edge);
    c=mix(c,${rgb('#6E9F7E')},shallow*.7);
    float glint=smoothstep(.63,.66,wbStroke(wbUV*vec2(1.3,9.0)))*(1.-smoothstep(.4,.95,edge));
    c=mix(c,${rgb('#BFE3EE')},glint*.75);
    float white=smoothstep(.42,.52,wbStroke(wbUV*vec2(14.,1.6)))*smoothstep(.09,.26,steep);
    c=mix(c,${rgb('#EDF4F2')},white*.9);
    c=mix(c,${rgb('#6BBDB3')},wbRiver.z);
    c=mix(c*vec3(.55,.62,.80),c,shadow);
    outgoingLight=wbAir(c,d,11000.,.9);
  `,
};
surfaces.landOuter = surfaces.landCore.replace('11000.', '6000.');

// —— 飞行模式（fly.html）专用：不改上面的静态预览 ——
const flyShared = windGLSL + `
  uniform sampler2D wbMeadow, wbCliff; uniform vec3 wbMeadowMean, wbCliffMean;
` + shared.replace(/float wbShadow\(\) \{[\s\S]*?\n  \}/, 'float wbShadow() { return wbCloudShade(wbPoint.xy); }');
const flyLand = `
    vec3 c = texture2D(wbColorMap, wbUV, 1.8).rgb;
    float wbGreen = smoothstep(.02, .10, c.g - max(c.r, c.b));
    vec3 m1 = texture2D(wbMeadow, wbPoint.xy / 31.0).rgb / wbMeadowMean, m2 = texture2D(wbMeadow, mat2(.8, .6, -.6, .8) * wbPoint.xy / 211.0 + .31).rgb / wbMeadowMean;
    vec3 md = mix(m1 * mix(vec3(1.0), m2, .5), m2, smoothstep(25., 150., d)); // 近处两层叠加，远处只留大尺度一层，不出现重复的格纹
    md = mix(md, vec3(1.0), smoothstep(1200., 3200., d) * .55);
    c *= mix(vec3(1.0), md, wbGreen * .95);
    vec3 an = abs(wbNormal); vec2 cuv = an.x > an.y ? wbPoint.yz : wbPoint.xz;
    vec3 cl = texture2D(wbCliff, cuv / 58.0).rgb / wbCliffMean;
    float lum = dot(c, vec3(.2126, .7152, .0722));
    c *= mix(vec3(1.0), cl, (1.0 - wbGreen) * .85 * (1.0 - smoothstep(.55, .8, lum)));
    // 远处的花：和草圈里的花片用同一套九米格子，草圈够不到的地方也能看见成片的花色
    vec2 fpc = floor(wbPoint.xy / 9.0), fo = vec2(fract(sin(dot(fpc + 3.1, vec2(127.1, 311.7))) * 43758.5453), fract(sin(dot(fpc + 7.7, vec2(127.1, 311.7))) * 43758.5453));
    float fhas = step(.60, fract(sin(dot(fpc, vec2(127.1, 311.7))) * 43758.5453)), ftype = floor(fract(sin(dot(fpc + 11.3, vec2(127.1, 311.7))) * 43758.5453) * 3.999);
    float fin = 1.0 - smoothstep(1.6, 5.0, length(wbPoint.xy - (fpc + .5 + (fo - .5) * .5) * 9.0));
    vec3 fcol = ftype < .5 ? ${rgb('#EEEDE1')} : (ftype < 1.5 ? ${rgb('#CE6880')} : (ftype < 2.5 ? ${rgb('#F1C44C')} : ${rgb('#8FB2DA')}));
    c = mix(c, fcol, fhas * fin * .30 * smoothstep(.2, .3, wbGreen) * smoothstep(95., 150., d) * (1.0 - smoothstep(1500., 3000., d)));
    float gust = wbGust(wbPoint.xy), far = 1.0 - smoothstep(1400., 3400., d);
    c *= 1.0 + wbGreen * far * wbWindPower * ((gust - .5) * .17 + smoothstep(.80, .97, gust) * .07);
`;
const flySurfaces = {
  landCore: surfaces.landCore.replace(/vec3 c = texture2D\(wbColorMap, wbUV\)\.rgb;[\s\S]*?\(1\.0-smoothstep\(25\.,140\.,d\)\);/, flyLand),
  sea: surfaces.sea.replace('(wbPoint.xy * vec2(.03,.22));', '(wbPoint.xy * vec2(.03,.22)) + vec2(wbTime*.035, wbTime*.10);')
    .replace('wbStroke(wbPoint.xy*.07)', 'wbStroke(wbPoint.xy*.07 + wbWindDir*wbTime*.05)'),
  // 河：底色之上叠天空倒影、对岸的深色倒影、岸边暗部、顺流的细波纹和迎着太阳的碎光
  river: `
    float edge = wbRiver.x, steep = wbRiver.y, flow = wbUV.y - wbTime*.06;
    vec3 V = normalize(cameraPosition - wbPoint); float graze = pow(1.0 - max(V.z, 0.0), 3.0);
    vec3 c = mix(${rgb('#4A9FCB')}, ${rgb('#2E7566')}, smoothstep(.35,1.,edge));
    float shallow = smoothstep(.56,.62,wbStroke(vec2(wbUV.x*2.2,(wbUV.y-wbTime*.02)*1.1)))*smoothstep(.25,.8,edge);
    c = mix(c, ${rgb('#6E9F7E')}, shallow*.7);
    c = mix(c, ${rgb('#A6D6EC')}, graze*.62);                                   // 视线越平，水面越像天
    float dark = smoothstep(.47,.56,wbStroke(vec2(flow*.9, wbUV.x*1.5+sin(flow*2.3)*.25)));
    c = mix(c, ${rgb('#2A79A6')}, dark*.50*(1.0-graze*.4));                    // 成片的深色倒影，随水慢慢晃
    c = mix(c, ${rgb('#235F62')}, smoothstep(.55,.97,edge)*.60);               // 岸边：河岸和草的倒影
    float ripple = smoothstep(.70,.73,wbStroke(vec2(flow*6.5, wbUV.x*30.0)))*(1.0-smoothstep(.5,.95,edge));
    c = mix(c, ${rgb('#CDE9F4')}, ripple*.42);                                  // 顺流的细波纹
    float glint = smoothstep(.66,.69,wbStroke(vec2((wbUV.y-wbTime*.07)*5.0, wbUV.x*24.0)))*(1.-smoothstep(.4,.95,edge));
    c = mix(c, ${rgb('#D9EFF6')}, glint*.60);                                   // 细碎的亮纹
    vec3 N = normalize(vec3((wbStroke(wbPoint.xy*2.6+wbTime*vec2(.5,.3))-.5)*.5, (wbStroke(wbPoint.yx*2.6-wbTime*vec2(.4,.45))-.5)*.5, 1.0));
    float spark = smoothstep(.35,.7,pow(max(dot(reflect(-V,N), wbSun),0.0), 200.0))*(1.0-smoothstep(50.,180.,d));
    c += vec3(1.0,.97,.86)*spark*.75*shadow;                                    // 迎着太阳看过去的碎光
    float white = smoothstep(.42,.52,wbStroke(vec2(wbUV.x*14.,(wbUV.y-wbTime*.16)*1.6)))*smoothstep(.09,.26,steep);
    c = mix(c, ${rgb('#EDF4F2')}, white*.9);
    c = mix(c, ${rgb('#6BBDB3')}, wbRiver.z);
    c = mix(c*vec3(.55,.62,.80), c, shadow);
    outgoingLight = wbAir(c, d, 11000., .9);
  `,
};
flySurfaces.sea = flySurfaces.sea.replace('c=mix(c*vec3(.62,.68,.82),c,shadow);', `
    vec3 V = normalize(cameraPosition - wbPoint); float graze = pow(1.0 - max(V.z, 0.0), 4.0);
    c = mix(c, ${rgb('#8FC9DE')}, graze*.50);                                   // 远处海面映着天色
    float swell = wbStroke(mat2(.94,.34,-.34,.94)*(wbPoint.xy*vec2(.012,.075)) + vec2(wbTime*.02, wbTime*.05));
    c = mix(c, ${rgb('#186886')}, smoothstep(.52,.60,swell)*.30*(1.0-graze*.6)); // 一道道涌浪的暗面
    vec3 N = normalize(vec3((wbStroke(wbPoint.xy*.35+wbTime*vec2(.3,.2))-.5)*.5, (wbStroke(wbPoint.yx*.35-wbTime*vec2(.24,.3))-.5)*.5, 1.0));
    float spark = smoothstep(.2,.7,pow(max(dot(reflect(-V,N), wbSun),0.0), 90.0));
    c += vec3(1.0,.97,.86)*spark*.85*shadow*(1.0-smoothstep(1500.,5000.,d));    // 太阳方向的一片碎光
    c=mix(c*vec3(.62,.68,.82),c,shadow);`);
flySurfaces.landOuter = flySurfaces.landCore.replace('11000.', '6000.');
for (const [k, v] of Object.entries(flySurfaces)) if (v === surfaces[k]) throw Error('飞行模式着色片段未能套用：' + k);

function makeSurface(kind, textures, sun, fly) {
  // 复用 Lambert 内置顶点、对数深度、阴影和输出色域；仅替换原材质的颜色段。
  const mat = new THREE.MeshLambertMaterial({ fog:false, side:kind==='river'?THREE.DoubleSide:THREE.FrontSide });
  mat.name = 'M1_'+kind;
  mat.customProgramCacheKey = () => 'windbay-world-1-'+kind+(fly?'-fly':'');
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, {
      wbSun:{value:sun}, wbCoreShadow:{value:textures.shadowCore}, wbOuterShadow:{value:textures.shadowOuter},
      wbColorMap:{value:kind==='landOuter'?textures.TEX_Terrain_Outer:textures.TEX_Terrain_Core},
      wbDepthCore:{value:textures.TEX_SeaDepth_Core},wbDepthOuter:{value:textures.TEX_SeaDepth_Outer}
    });
    if (fly) bindWind(Object.assign(s.uniforms, {
      wbMeadow:{value:fly.meadow}, wbCliff:{value:fly.cliff}, wbMeadowMean:{value:fly.meadowMean}, wbCliffMean:{value:fly.cliffMean}
    }));
    const river=kind==='river';
    const rv=river?'attribute vec3 riverFields; varying vec3 wbRiver;':'';
    s.vertexShader=s.vertexShader.replace('void main() {',`
      varying vec3 wbPoint; varying vec2 wbUV; ${rv}
      void main() {
        wbPoint=(modelMatrix*vec4(position,1.0)).xyz; wbUV=uv;
        ${river?'wbRiver=riverFields;':''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <shadowmap_pars_fragment>',`#include <shadowmap_pars_fragment>
      #include <shadowmask_pars_fragment>
      ${fly?flyShared:shared}
      uniform sampler2D wbColorMap, wbDepthCore, wbDepthOuter;
      ${river?'varying vec3 wbRiver;':''}`);
    const begin=s.fragmentShader.indexOf('#include <lights_lambert_fragment>');
    const end=s.fragmentShader.indexOf('#include <opaque_fragment>',begin);
    if(begin<0 || end<0) throw Error('M1 需要离线供应的 Three.js Lambert 着色器');
    s.fragmentShader=s.fragmentShader.slice(0,begin)+`
      vec3 wbNormal=normalize(transformNormalByInverseViewMatrix(normal,viewMatrix));
      float d=distance(cameraPosition,wbPoint); float shadow=wbShadow()*getShadowMask();
      vec3 outgoingLight; ${(fly?flySurfaces:surfaces)[kind]}
    `+s.fragmentShader.slice(end);
  };
  return mat;
}

function makeCloud() {
  const mat = new THREE.MeshBasicMaterial({ fog:false });
  mat.name='M1_Cloud';
  mat.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('void main() {',`attribute float tone; varying float wbTone; varying vec3 wbPoint;
      void main() { wbTone=tone; wbPoint=(modelMatrix*vec4(position,1.)).xyz;`);
    s.fragmentShader = s.fragmentShader.replace('void main() {',`varying float wbTone; varying vec3 wbPoint; void main() {`)
      .replace('#include <opaque_fragment>',`
        vec3 c=mix(${rgb('#A9B8C7')},${rgb('#C6D0D9')},clamp((wbTone-.10)/.22,0.,1.));
        c=mix(c,${rgb('#DEE5E8')},clamp((wbTone-.32)/.14,0.,1.));
        c=mix(c,${rgb('#F0F1EB')},clamp((wbTone-.46)/.06,0.,1.));
        c=mix(c,${rgb('#FCFAF1')},clamp((wbTone-.52)/.33,0.,1.));
        outgoingLight=mix(c,${shade},(1.-exp(-distance(cameraPosition,wbPoint)/16000.))*.8);
        #include <opaque_fragment>`);
  };
  return mat;
}

async function fetchAsset(file, fmt) {
  const r=await fetch(new URL(file,worldURL));
  if(!r.ok) throw new Error(`M1 资源 ${file}：HTTP ${r.status}`);
  return r[fmt]();
}

export async function loadWorld(scene, opts = {}) {
  const m=await fetchAsset('world.json','json');
  if(m.version!==1 || m.axis!=='Z_UP') throw new Error('无法识别 M1 资产坐标系或版本');
  const loader=new THREE.TextureLoader();
  const [buffer, texEntries] = await Promise.all([
    fetchBin(m.geometry,worldURL),
    Promise.all(Object.entries(m.textures).map(async ([key,file])=>{
      const t=await loader.loadAsync(new URL(file,worldURL).href);
      t.name=key; t.anisotropy=4;
      t.colorSpace=key.startsWith('TEX_Terrain')?THREE.SRGBColorSpace:THREE.NoColorSpace;
      return [key,t];
    }))
  ]);
  if(buffer.byteLength!==m.stats.geometryBytes) throw new Error('M1 几何文件不完整');
  const textures=Object.fromEntries(texEntries), sun=new THREE.Vector3(...m.sun).normalize();
  const mats=Object.fromEntries(Object.keys(surfaces).map(k=>[k,makeSurface(k,textures,sun,opts.fly)])); mats.cloud=makeCloud();
  const group=new THREE.Group(); group.name='M1 地形、河海和云';
  const view=a=>new type[a.dtype](buffer,a.offset,a.count*a.dim);
  for(const mesh of m.meshes) {
    if(opts.fly && mesh.kind==='cloud') continue; // 飞行模式用手绘云片代替网格云
    const geo=new THREE.BufferGeometry(), q=view(mesh.attributes.position), p=new Float32Array(q.length);
    const scale=mesh.min.map((v,i)=>(mesh.max[i]-v)/65535);
    for(let i=0;i<q.length;i+=3) {
      p[i]=mesh.min[0]+q[i]*scale[0]; p[i+1]=mesh.min[1]+q[i+1]*scale[1]; p[i+2]=mesh.min[2]+q[i+2]*scale[2];
    }
    geo.setAttribute('position',new THREE.BufferAttribute(p,3));
    for(const [key,a] of Object.entries(mesh.attributes)) if(key!=='position') {
      geo.setAttribute(key,new THREE.BufferAttribute(view(a),a.dim,key==='tone'||(key==='uv'&&a.dtype==='uint16')));
    }
    geo.setIndex(new THREE.BufferAttribute(view(mesh.index),1));
    if(mesh.kind!=='cloud') geo.computeVertexNormals();
    geo.boundingBox=new THREE.Box3(new THREE.Vector3(...mesh.min),new THREE.Vector3(...mesh.max));
    geo.boundingSphere=geo.boundingBox.getBoundingSphere(new THREE.Sphere());
    const obj=new THREE.Mesh(geo,mats[mesh.kind]); obj.name=mesh.name;
    obj.receiveShadow=mesh.kind!=='cloud'; obj.castShadow=false; group.add(obj);
  }
  group.userData.stats={...m.stats}; group.userData.manifest=m; group.userData.textures=textures; scene.add(group); return group;
}
