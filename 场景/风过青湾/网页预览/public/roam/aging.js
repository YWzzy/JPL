// 做旧：照老村子茅屋那种墙皮的样子，给城里的房屋、景点、街道件和车补上使用痕迹。写在材质里，只改上光前的固有色 base，不占资产包体积，也不碰湿、雪、高光。
// 按贴图认材质是哪一类（灰泥、砂浆墙、木、朱漆、瓦、石、金属、上漆的小件、车漆），每一类一段。
// 轻重看三样：PACKS 里这个包的份量；这一栋的新旧（二十来米一格随机，有的人家勤打理，有的不管）；所在的位置——海边低处多锈和盐渍，湖边、山里多青苔和水痕，城里多灰。
// 判断分寸：旧而不破。大片剥落只出在灰泥和朱漆上，木头是褪色开裂，瓦和石头是青苔，金属是锈。
const PACKS = { jtown: .85, jtown_hd: 1, jshops: .85, jshops_hd: 1, jstreet: .8, jstreet_hd: 1, jyard: .9, kstation: .85, station: .8, yuen: .75, oishi: .8, sengen_n: .85, sengen_s: .85, oshino: .95, shiraito: .9, hyoketsu: .9, pagoda: .7, pagoda_ground: .85, shrine: .9, lakeside: 1, ryokan: .55, ginzan_inns: .85, ginzan_street: .85, sajiki: .5, cars: .95, racers: .45, kways: .85, kbridge: .85, ktrain: .5 };
const FLOATS = new Set(['shrine', 'station', 'lakeside', 'pagoda_ground', 'ryokan', 'ginzan_inns', 'ginzan_street', 'jyard', 'sajiki']); // 会被 merge.js 并成大块的：不能用物体自己的坐标，没有“离地多高”
const KIND = [['plaster', /Cottage_Plaster|M4_Plaster$/], ['mortar', /M5_Town_Wall/], ['white', /Pagoda_White/], ['lacquer', /Urushi|Kuro|Pagoda_Lacquer/], ['wood', /M4_Wood$|Props_Wood|Woodhouse_Board|OldWood/], ['roof', /Kawara|Town_Tile|Shrine_Tin|Hiwada|M4_Thatch$|Cottage_Thatch/], ['stone', /M4_Stone$|Granite|Shrine_Slab|Shrine_Toro|Pagoda_Step|Ways_Concrete|House_Brick|Park_Brick/], ['metal', /Room_Metal|Props_Metal|Town_Corr|House_Sheet|Paintsteel/], ['painted', /Room_Glaze/], ['car', /Car_Paint/], ['trim', /Car_Trim/]];

// 各类共用的底子：al 沿墙的位置，hh 离地多高，old 这一处多旧，salt 海边，damp 潮湿，nr 近处才画细节
// al 不能直接拿世界坐标乘法线：坐标有几千米，法线差千分之一就错开好几米，墙的两端会挤出一圈圈细线。房子用自己身上的坐标，合并成大块的用二十四米一格里的坐标，再各加一个随机起点
const ALONG = own => own ? `float al = dot(wbO.xy, vec2(-wbON.y, wbON.x)); { vec2 o0 = P.xy - al * vec2(-N.y, N.x) - dot(wbO.xy, wbON.xy) * N.xy; al += 40.0 * agH(floor(o0 / 5.0 + .5)); }` : 'vec2 c24 = floor(P.xy / 24.0); float al = dot(P.xy - (c24 + .5) * 24.0, vec2(-N.y, N.x)) + 40.0 * agH(c24);';
const HEAD = (k, own) => `${ALONG(own)} float hh = ${own ? 'wbO.z' : '9.0'}, nr = 1.0 - smoothstep(45.0, 120.0, d), east = step(2000.0, P.x), salt = east * (1.0 - smoothstep(6.0, 26.0, P.z)), damp = mix(.35, max(smoothstep(180.0, 236.0, P.z), .15), east);
  vec2 hs = floor(P.xy / 19.0 + .37); float old = ${k.toFixed(2)} * (.45 + .75 * fract(sin(dot(hs, vec2(12.9898, 78.233))) * 43758.5453)), up = abs(N.z); vec2 wp = vec2(al, P.z);`;
const NOISE = 'float n1 = agN(wp * .55 + 3.1), n2 = agN(wp * 1.7 + 11.3), n3 = texture2D(wbBrk, wp / 1.15).r - .5, n4 = texture2D(wbBrk, wp.yx / .43 + .31).r - .5;';
// 剥落：两层起伏叠出一块块参差的边。edge 皮还剩多厚；under 露出来的那一层
const PEEL = (th, under) => `float f0 = n1 * .60 + n2 * .31 + n3 * .13 + n4 * .025 + wear * .10 + foot * .05 + smoothstep(.25, .7, occ) * .05, th = ${th}, ed = max(fwidth(f0) * .8, .002), chip = smoothstep(th - ed, th + ed, f0), rim = smoothstep(th - .020, th - .003, f0) * (1.0 - chip), lip = chip * (1.0 - smoothstep(th + .003, th + .020, f0));
    base = mix(base, base * 1.12 + .015, rim * nr); base = mix(base, ${under}, chip); base *= 1.0 - .50 * lip * nr;`;
// 裂缝：碎块的边界，拐角分明；只在一小片一小片里有，线有粗有细
const CRACK = (d0, w) => `if (nr > .01) { vec2 q = wp * vec2(.95, .72) + (vec2(n2, agN(wp * 1.9 + 41.0)) - .5) * .34; float on = smoothstep(${d0}, ${d0} + .10, agN(wp * .36 + 21.0) + old * .16 + foot * .10); if (on > .0) { float e = agE(q); base *= 1.0 - .50 * (1.0 - smoothstep(${w} * .3, ${w} * (.5 + .9 * n3 + .5), e)) * on * nr; } }`;
const STREAK = k => `{ float s1 = texture2D(wbBrk, vec2(al / .62, P.z / 7.5) + .19).r - .5, s2 = texture2D(wbBrk, vec2(al / 2.3, P.z / 14.0) + .63).r - .5, st = smoothstep(.02, .20, s1 * .8 + s2 * .9) * (.55 + .45 * agN(vec2(al * .8, P.z * .22))); base *= mix(vec3(1.0), mix(vec3(.80, .77, .70), vec3(.70, .75, .68), damp), st * ${k} * old); }`;
const BODY = {
  plaster: `if (up < .5) { ${NOISE} float foot = 1.0 - smoothstep(.05, 1.25, hh + n3 * .7), tall = step(8.5, hh) * step(hh, 8.99), warm = step(fract(sin(dot(hs, vec2(39.3, 11.7))) * 24634.6), .74) * (1.0 - tall);
    float blot = texture2D(wbBrk, wp / 5.3 + .4).r - .5; base *= mix(vec3(1.0), blot > .0 ? vec3(1.05, 1.01, .93) : vec3(.86, .87, .86), smoothstep(.02, .16, abs(blot)) * .75 * old); /* 一片片深浅，补过、晒黄的 */
    ${STREAK('.55')} base = mix(base, base * mix(vec3(.80, .68, .47), vec3(.62, .68, .47), damp), foot * .80 * old); ${CRACK('.62', '.015')}
    vec3 mud = mix(vec3(.330, .222, .108), vec3(.475, .345, .190), smoothstep(-.16, .16, n3)) * (1.0 + n4 * .25), grey = mix(vec3(.300, .272, .225), vec3(.400, .370, .315), smoothstep(-.16, .16, n3)) * (1.0 + n4 * .3); { float deep = smoothstep(.030, .055, n1 * .60 + n2 * .31 + n3 * .13 - mix(.80, .66, clamp(old, 0.0, 1.0)) - .02); mud = mix(mud, mud * vec3(.62, .58, .48), step(.94, f01(wp)) * deep * nr); } /* 剥得深的地方露出竹编 */
    ${PEEL('mix(.80, .640, clamp(old, 0.0, 1.0))', 'mix(grey, mud, warm) * (.90 + .25 * occ)')} }`,
  mortar: `if (up < .5) { ${NOISE} float foot = 1.0 - smoothstep(.02, .95, hh + n3 * .7), blot = texture2D(wbBrk, wp / 4.6 + .4).r - .5; base *= mix(vec3(1.0), blot > .0 ? vec3(1.05, 1.02, .96) : vec3(.86, .885, .89), smoothstep(.02, .15, abs(blot)) * .8 * old);
    ${STREAK('.72')} base = mix(base, base * mix(vec3(.78, .72, .60), vec3(.60, .68, .50), damp), foot * .70 * old); ${CRACK('.64', '.014')}
    ${PEEL('mix(.84, .700, clamp(old, 0.0, 1.0))', 'mix(vec3(.270, .255, .225), vec3(.370, .350, .305), smoothstep(-.16, .16, n3)) * (1.0 + n4 * .3)')}
    { float r = smoothstep(.70, .86, agN(wp * vec2(1.6, .30) + 31.0) + n4 * .12) * (.25 + salt); base = mix(base, base * vec3(.86, .52, .28), r * .55 * old * nr); } }`,
  white: `if (up < .5) { ${NOISE} float foot = 1.0 - smoothstep(.02, .8, hh + n3 * .5); ${STREAK('.70')} base *= mix(vec3(1.0), vec3(.93, .90, .82), smoothstep(-.02, .14, n3) * .6 * old); base = mix(base, base * vec3(.74, .70, .56), foot * .6 * old); ${CRACK('.70', '.012')} }`,
  lacquer: `{ vec3 bn = abs(N); wp = bn.z > .6 ? P.xy : wp; ${NOISE} float foot = 1.0 - smoothstep(.0, .9, hh + n3 * .6), sun = smoothstep(-.1, .2, texture2D(wbBrk, wp / 3.7 + .2).r - .5 + (n1 - .5) * .4);
    base = mix(base, mix(base * vec3(1.16, 1.22, 1.20), vec3(dot(base, vec3(.34))) * vec3(1.25, .86, .72), .26), sun * .78 * old); base *= mix(vec3(1.0), vec3(.66, .60, .58), smoothstep(.30, .85, occ) * .55 * old); ${STREAK('.45')}
    vec3 bare = mix(vec3(.215, .138, .080), vec3(.420, .305, .195), smoothstep(-.2, .25, texture2D(wbBrk, vec2(al / .10, P.z / 1.6)).r - .5 + n4 * .4)); ${PEEL('mix(.86, .715, clamp(old, 0.0, 1.0)) - wear * .06', 'bare')} }`,
  wood: `{ ${NOISE} float foot = up < .5 ? 1.0 - smoothstep(.0, 1.0, hh + n3 * .6) : 0.0, bleach = smoothstep(-.06, .20, n3 + (n1 - .5) * .7); base = mix(base, vec3(dot(base, vec3(.36, .42, .22))) * vec3(1.10, 1.06, 1.0), bleach * .42 * old); /* 日晒雨淋发灰 */
    base *= mix(vec3(1.0), vec3(.64, .60, .56), foot * .60 * old); { float g = texture2D(wbBrk, uv * vec2(.23, 2.9)).r - .5 + (brk - .5) * .5, sp = smoothstep(.30, .36, g) * smoothstep(.48, .70, n2 + wear * .2); base *= 1.0 - .55 * sp * old * nr; } /* 顺着木纹的裂口 */
    base = mix(base, base * vec3(.62, .72, .45), smoothstep(.62, .80, n2 + n3 * .3) * damp * (foot * .8 + .12) * old); }`,
  roof: `{ float r1 = agN(P.xy * .42 + P.z * .31), r2 = agN(P.xy * 1.9 + 7.0), r3 = texture2D(wbBrk, P.xy / 1.3).r - .5, m = smoothstep(.66, .80, r1 * .62 + r2 * .34 + r3 * .22 + occ * .06 + damp * .10 * k0); base = mix(base, mix(vec3(.060, .082, .030), vec3(.150, .178, .062), r2) * (1.0 + r3 * .5), m * mix(.30, .80, damp) * old * nr * step(.12, N.z));
    base *= mix(vec3(1.0), r1 > .5 ? vec3(1.10, 1.07, 1.0) : vec3(.84, .85, .88), smoothstep(.03, .22, abs(r1 - .5)) * .7 * old); base = mix(base, vec3(.42, .42, .37), smoothstep(.80, .86, r2 + r3 * .25) * .40 * old * nr); base = mix(base, base * vec3(1.05, .78, .60), salt * smoothstep(.55, .8, r1) * .4 * old); }`,
  stone: `{ float s1 = agN(P.xy * .9 + P.z * 1.1), s2 = agN((P.xy + P.z) * 3.3), s3 = texture2D(wbBrk, (up > .5 ? P.xy : wp) / 1.7).r - .5, m = smoothstep(.60, .78, s1 * .58 + s2 * .30 + s3 * .25 + occ * .14 + damp * .08); base = mix(base, mix(vec3(.070, .092, .030), vec3(.165, .190, .070), s2), m * mix(.22, .62, damp) * old * nr);
    base *= mix(vec3(1.0), vec3(.76, .75, .70), smoothstep(.02, .18, s3 + (s1 - .5) * .5) * .55 * old); base = mix(base, vec3(.46, .46, .40), smoothstep(.80, .87, s2 + s3 * .3) * .45 * old * nr); if (up < .5) { ${STREAK('.60')} } }`,
  metal: `{ ${NOISE} float rk = smoothstep(.70, .86, n1 * .52 + n2 * .36 + n3 * .20 + wear * .20 + occ * .08 + salt * .16 + damp * .03); vec3 rust = mix(vec3(.150, .058, .022), vec3(.360, .150, .050), n2) * (1.0 + n4 * .6); base = mix(base, rust, rk * .88 * old); base = mix(base, base * vec3(.80, .56, .38), smoothstep(.10, .24, texture2D(wbBrk, vec2(al / .5, P.z / 5.0)).r - .5 + rk * .1) * step(up, .5) * (.25 + .5 * salt) * old); base *= mix(vec3(1.0), vec3(.82, .80, .76), smoothstep(-.05, .15, n3) * .6 * old); }`,
  painted: `{ ${NOISE} float rk = smoothstep(.80, .92, n1 * .40 + n2 * .42 + n3 * .20 + wear * .34 + salt * .12); base = mix(base, mix(vec3(.190, .085, .040), vec3(.330, .270, .215), n2), rk * .80 * old); base *= mix(vec3(1.0), vec3(.84, .81, .74), (smoothstep(-.02, .16, n3) * .5 + smoothstep(.35, .9, occ) * .4) * old); base = mix(base, vec3(dot(base, vec3(.33))), .10 * old); }`,
};
// 车：痕迹跟着车走，所以用车身坐标；每辆的脏和旧由车漆颜色和所在位置一起定
const SEED = `
  #ifdef USE_COLOR
    float cs = fract(dot(vColor.rgb, vec3(17.3, 31.7, 53.1)));
  #else
    float cs = .5;
  #endif
  float east = step(2000.0, P.x), salt = east * (1.0 - smoothstep(6.0, 26.0, P.z)), hill = east * smoothstep(200.0, 330.0, P.z), nr = 1.0 - smoothstep(30.0, 80.0, d); vec2 cq = abs(wbON.x) > .6 ? wbO.yz : abs(wbON.y) > .6 ? wbO.xz : wbO.xy; float c1 = agN(cq * 1.9 + cs * 40.0), c2 = agN(cq * 7.0 + cs * 90.0), c3 = texture2D(wbBrk, cq / .8 + cs).r - .5;`;
const CAR = {
  car: k => `{ ${SEED} float old = ${k.toFixed(2)} * (.45 + .80 * cs), low = 1.0 - smoothstep(.22, 1.02, wbO.z + (c1 - .5) * .55 + c3 * .18), wing = (1.0 - smoothstep(.40, .74, min(length(vec2(abs(wbO.y) - 1.28, wbO.z - .30)), 9.0) + c3 * .16)) * step(.5, abs(wbON.x)), tailK = smoothstep(.6, .95, wbON.y) * .34, film = .10 + .16 * smoothstep(.35, .75, c1); /* low 下半截的泥点，wing 轮拱边甩上来的，tailK 车尾扬的灰，film 全身一层薄灰 */
    float place = mix(.80, 1.0, hill), dirt = clamp((low * .78 + wing * .60 + tailK * smoothstep(.25, .7, c1 + c3 * .4) + film) * place, 0.0, 1.0) * old; vec3 mud = mix(vec3(.265, .235, .190), vec3(.215, .155, .095), hill);
    base = mix(base, mix(base, vec3(dot(base, vec3(.33))), .30) * 1.06 + .012, smoothstep(.45, .9, wbON.z) * smoothstep(.35, .65, c1 + c3 * .5) * .85 * old); /* 车顶、引擎盖晒得发白，深浅不匀 */ base = mix(base, mud * (.80 + c3 * .8), clamp(dirt, 0.0, .74));
    { float dr = smoothstep(.10, .20, texture2D(wbBrk, vec2(cq.x / .55, cq.y / 3.2) + cs).r - .5) * step(abs(wbON.z), .55); base *= 1.0 - .20 * dr * old * nr; } /* 雨水冲下来的道子 */
    float ch = smoothstep(.745, .775, c2 * .58 + c3 * .34 + wear * .30 + low * .14 + wing * .10 + salt * .05); base = mix(base, mix(vec3(.34, .345, .35), vec3(.285, .110, .042), clamp(salt * .8 + .55 * low + .25 * wing, 0.0, 1.0)) * (1.0 + c3 * .6), ch * min(old, 1.0) * nr); base = mix(base, base * vec3(.86, .58, .40), smoothstep(.62, .80, c1 + low * .12) * salt * low * .7 * old);
    float sc = smoothstep(.986, .995, agN(vec2(cq.x * 1.6 + cq.y * .5, cq.y * 46.0) + cs * 13.0)) * step(abs(wbON.z), .5); base = mix(base, base * 1.35 + .06, sc * .6 * nr * old); }`,
  trim: k => `{ ${SEED} float old = ${k.toFixed(2)} * (.4 + .8 * cs), low = 1.0 - smoothstep(.15, .85, wbO.z + (c1 - .5) * .4); base = mix(base, vec3(dot(base, vec3(.33))) * 1.30 + .020, .45 * old); /* 黑塑料晒得发灰 */ base = mix(base, mix(vec3(.255, .225, .180), vec3(.215, .155, .100), hill) * (.85 + c3 * .6), low * (.40 + .55 * c1) * old); }`,
};
const HELP = `float agH(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float agN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(agH(i), agH(i + vec2(1.0, 0.0)), f.x), mix(agH(i + vec2(0.0, 1.0)), agH(i + vec2(1.0, 1.0)), f.x), f.y); }
  float agE(vec2 p) { vec2 i = floor(p), f = fract(p); float a = 9.0, b = 9.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 o = vec2(float(x), float(y)), r = o + vec2(agH(i + o), agH(i + o + 57.0)) - f; float q = dot(r, r); if (q < a) { b = a; a = q; } else if (q < b) b = q; } return sqrt(b) - sqrt(a); } // 离碎块边界多远
  float f01(vec2 q) { return max(fract(q.y * 9.0), fract(q.x * 7.0)); }`; // f01：泥墙里的竹编骨架
// 给一个包里的一种材质配上做旧；不用做旧的原样返回
export function aged(pack, name, spec) {
  const k = PACKS[pack], tex = spec.tex || ''; if (!k || spec.glow || /Glass|Pane|Lamp|Lit|Print|Sign|Snow|Room$|Skin/i.test(name)) return spec; const kind = KIND.find(([, re]) => re.test(tex))?.[0]; if (!kind) return spec;
  const own = !FLOATS.has(pack) && !(pack === 'cars' || pack === 'racers'); if (CAR[kind]) return pack === 'cars' || pack === 'racers' ? { ...spec, helpers: HELP, body: CAR[kind](k) + (spec.body || '') } : spec; if (pack === 'cars' || pack === 'racers') return spec;
  return { ...spec, helpers: HELP, body: `if (d < 420.0) { ${HEAD(k, own)} const float k0 = ${k.toFixed(2)}; ${BODY[kind]} }${spec.body || ''}` };
}
