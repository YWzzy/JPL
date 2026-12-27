// 玻璃：普通窗（23 号，烘出来的固有色里存着窗内坐标）、磨砂板（22）、店面玻璃（21）、电车窗（CAR）、没有窗内坐标的老窗。
// 接在 litGLSL + detailGLSL 后面、props 片元着色器的 main 前面；用到外面的 vId、vP、uOn 等。
export const paneGLSL = `
      #ifdef CAR
        #define PANE .18
      #else
        #define PANE (abs(N.z) < .3 ? .90 : .30)
      #endif
      vec3 kmGlassSky(vec3 N, vec3 V, vec3 c, float sky, float day) { // 叠上映着的天；朝下的那半映着海或地面，交界处柔一点
        vec3 R = reflect(-V, N); float F = .10 + .90 * pow(1.0 - max(dot(N, V), 0.0), 4.0), sea = smoothstep(-.1, .5, dot(N.xy, kmUY));
        vec3 low = mix(vec3(.10, .10, .095) * (kmAmb + kmSun * .5), kmMirror(vec3(R.xy, .02)) * vec3(.30, .44, .55) + vec3(.010, .035, .05) * (kmAmb + kmSun * .3), sea), r = mix(low, kmMirror(vec3(R.xy, max(R.z, .01))), smoothstep(-.05, .035, R.z));
        return mix(c, r * min(.45 + sky, 1.0), F * mix(.50, 1.0, day)); }
      float kmWave(float x, float p) { float a = fwidth(x) / p; return .5 + .5 * sin(x * 6.2832 / p) * clamp(1.4 - a * 2.6, 0.0, 1.0); } // 周期条纹，看不清时自己抹平
      vec3 kmRoom(vec3 N, vec3 V, vec3 l, vec3 a, float sky, vec3 lamp, float lit) {
        vec3 s = pow(max(a, vec3(0.0)), vec3(1.0 / 2.2)), q = mix(s / 12.92, pow((s + .055) / 1.055, vec3(2.4)), step(.04045, s)); // 固有色按 2.2 次方解的码，先还原再按 sRGB 解；褶子、叶片这些细纹用本地坐标 l 排，细分接缝处不会断
        vec2 uv = clamp(q.xy, 0.0, 1.0); float id = floor(s.z * 255.0 + .5), r0 = kmH2(vec2(id, 1.7)), r1 = kmH2(vec2(id, 5.3)), r2 = kmH2(vec2(id, 9.1)), r3 = kmH2(vec2(id, 13.9)), r4 = kmH2(vec2(id, 21.3));
        // 由屏幕导数求出窗的横、竖方向和宽高（米）
        vec3 lx = dFdx(l), ly = dFdy(l); vec2 tx = dFdx(q.xy), ty = dFdy(q.xy); float det = tx.x * ty.y - tx.y * ty.x; det = abs(det) < 1e-12 ? 1e-12 : det; vec3 T = (lx * ty.y - ly * tx.y) / det, B = (ly * tx.x - lx * ty.x) / det;
        float W = clamp(length(T), .3, 8.0), H = clamp(length(B), .3, 3.2);
        vec3 Nl = vec3(dot(N.xy, kmUX), dot(N.xy, kmUY), N.z), Tn = normalize(vec3(-Nl.y, Nl.x, 1e-5)); T = Tn * (dot(T, Tn) < 0.0 ? -1.0 : 1.0); vec3 Vl = vec3(dot(V.xy, kmUX), dot(V.xy, kmUY), V.z), d = vec3(-dot(Vl, T), -Vl.z, max(dot(Vl, Nl), .02)), p = vec3(uv.x * W, uv.y * H, 0.0);
        // 屋子：比窗宽一截，落地窗地面就在窗脚，矮窗下面还有八十多公分墙
        float sill = H > 1.65 ? .04 : .86, lo = -sill, hi = H + .34, x0 = -.35 - 1.3 * r1, x1 = W + .35 + 1.3 * r2, D = 2.9 + 2.2 * r3; vec3 inv = 1.0 / (abs(d) + 1e-4);
        float kx = (d.x > 0.0 ? x1 - p.x : p.x - x0) * inv.x, ky = (d.y > 0.0 ? hi - p.y : p.y - lo) * inv.y, kz = D * inv.z, k = min(kx, min(ky, kz)); vec3 h = p + d * k;
        vec3 wall = mix(vec3(.50, .47, .42), vec3(.42, .43, .42), r2), wood = mix(vec3(.24, .15, .085), vec3(.36, .33, .20), step(.72, r1)), c; float glow = 0.0;
        vec2 lampAt = vec2((x0 + x1) * .5, D * .48);
        if (k == ky && d.y > 0.0) { c = wall * 1.25; glow = 1.0 - smoothstep(.20, .27, length(vec2(h.x, h.z) - lampAt)); } // 天花板和吸顶灯
        else if (k == ky) { float b = floor(h.x / .15); c = wood * (.82 + .30 * kmH2(vec2(b, id)) * clamp(1.0 - fwidth(h.x) * 5.0, 0.0, 1.0)); c = mix(c, mix(vec3(.30, .32, .30), vec3(.36, .22, .17), r3), .8 * step(abs(h.x - lampAt.x), 1.0) * step(abs(h.z - lampAt.y), .7)); } // 地板、地毯
        else if (k == kz) { // 后墙：门洞、挂画、柜子
          c = wall; float y = h.y + sill, dx = h.x - mix(x0 + .7, x1 - .7, r4); c = mix(c, vec3(.055, .05, .045), step(abs(dx), .42) * step(y, 2.02)); float gx = h.x - mix(x1 - .8, x0 + .8, r4);
          c = mix(c, mix(vec3(.10, .16, .20), vec3(.30, .18, .10), r0), step(abs(gx), .34) * step(abs(y - 1.55), .24) * step(.35, r3)); c = mix(c, vec3(.17, .11, .07) * (.8 + .5 * kmH2(vec2(floor(gx / .3), floor(y / .28)))), step(abs(gx), .62) * step(y, mix(.75, 1.9, step(.6, r2)))); }
        else c = wall * .86;
        float kf = D * .52 * inv.z; if (kf < k) { vec3 f = p + d * kf; float y = f.y + sill, sx = f.x - mix(x0 + 1.1, x1 - 1.1, r3), seat = step(abs(sx), .95) * step(y, .42) + step(abs(sx), .95) * step(y, .82) * step(.35, r1) + step(abs(sx - .55), .20) * step(y, 1.15) * step(r1, .35); // 沙发、桌椅的剪影
          if (seat > .0) { c = mix(vec3(.11, .115, .12), vec3(.20, .15, .10), r4) * (.7 + .5 * smoothstep(.0, .8, y)); h = f; glow = 0.0; } }
        float on = step(r0, lit > .5 ? .90 : .38) * clamp(kmLamp * 1.2, 0.0, 1.0), day = 1.0 - clamp(kmLamp * 1.2, 0.0, 1.0), sun = max(dot(N, wbSunDir), 0.0); vec3 bulb = r3 > .78 ? vec3(.86, .95, 1.0) : r3 > .4 ? vec3(1.0, .80, .54) : vec3(1.0, .69, .38);
        float away = length(vec2(h.x, h.z) - lampAt); vec3 out_ = kmAmb * (.32 + .68 * min(sky, 1.0)) + kmSun * (.05 + .10 * sun);
        c = c * (out_ * .62 * exp(-h.z * .42) + bulb * on * 1.05 / (1.0 + away * away * .16)) + bulb * glow * on * 2.4;
        // 窗帘：六种，按每扇窗的随机数挑
        float cover = 0.0, x = uv.x * W, y = uv.y * H, fx = dot(l, T), side = min(x, W - x), clear = 1.0; vec3 cloth = vec3(.66, .65, .62);
        if (r1 < .28) { cover = .70 + .16 * kmWave(fx + .02 * sin(l.z * 2.0), .13); cloth *= .80 + .26 * kmWave(fx + .015 * sin(l.z * 1.7 + r2 * 6.0), .13); clear = .5; } // 白纱
        else if (r1 < .56) { float open_ = W * mix(.10, .44, r2), e = side - open_ - .02 * sin(y * 3.0); cloth = mix(mix(vec3(.46, .40, .31), vec3(.30, .35, .38), step(.4, r3)), vec3(.44, .28, .20), step(.8, r3)) * (.66 + .50 * kmWave(fx, .17)); cover = 1.0 - smoothstep(-.01, .01 + fwidth(e), e); if (r4 > .45) { float g = (1.0 - cover) * .62; cloth = mix(cloth, vec3(.62) * (.82 + .24 * kmWave(fx, .12)), g / max(g + cover, 1e-3)); cover = max(cover, g); clear = mix(1.0, .5, g); } } // 两边拉着的布帘，有的里头还有一层纱
        else if (r1 < .68) { float top = mix(.25, 1.0, r2) * H, w = kmWave(l.z, .05); cover = step(H - top, y) * mix(.55, .96, w); cloth = vec3(.58, .57, .54) * (.70 + .42 * w); } // 百叶
        else if (r1 < .80) { float e = y - H * mix(.0, .72, r2); cover = smoothstep(0.0, .012 + fwidth(y), e); cloth = mix(vec3(.60, .57, .50), vec3(.42, .44, .43), step(.5, r3)) * (.94 + .06 * r4) * (1.0 - .35 * step(e, .03)); } // 卷帘
        else if (r1 < .90) { float gx = abs(fract(uv.x * max(floor(W / .30 + .5), 1.0) + .5) - .5) * .30, gy = abs(fract(y / .24 + .5) - .5) * .24, f = fwidth(x) + fwidth(y); cover = .97; cloth = mix(vec3(.72, .70, .63), vec3(.20, .13, .08), (1.0 - smoothstep(.009, .012 + f, min(gx, gy))) * clamp(1.3 - f * 9.0, .25, 1.0)); } // 和纸障子
        float shine = sun > .02 ? wbSunVis(vP, N) : 0.0; vec3 cl = cloth * (kmAmb * (.30 + .55 * min(sky, 1.0)) + kmSun * sun * shine * .42 + lamp * kmLamp * .6 + bulb * on * mix(.95, .55, clear)); c = mix(c, cl, cover); c *= .72 + .28 * smoothstep(0.0, .10, min(side, min(y, H - y))); // 靠窗框一圈暗一点
        return kmGlassSky(N, V, c, sky, day);
      }
      vec3 kmPane(vec3 N, vec3 V, vec3 l, vec3 a, float sky, vec3 lamp, float lit) {
        if (vId == 22) return kmShade(a * .80, N, vP, l, sky, lamp, .30, .2, 1.0) + a * kmSun * max(-dot(N, wbSunDir), 0.0) * .30 * wbSunVis(vP, -N); // 磨砂板：匀匀的一片，背着光时透亮
        if (vId == 23) return kmRoom(N, V, l, a, sky, lamp, lit);
        // 没有窗内坐标的：电车、店面、塔楼、拱窗。屋里只给一片暗，塔楼这些加一层匀的白纱
        float u = abs(dot(N.xy, kmUX)) > .7 ? l.y : l.x, day = 1.0 - clamp(kmLamp * 1.2, 0.0, 1.0), drawn = .55;
        #ifdef CAR
          drawn = 0.0;
        #endif
        if (vId == 21 || abs(N.z) > .3) drawn = 0.0;
        vec3 room = mix(vec3(.036, .037, .039), vec3(.46, .44, .40) * (.76 + .30 * kmWave(u, .14)), drawn); if (abs(N.z) > .3) room = a * .4;
        vec3 c = room * (kmAmb * (.32 + .68 * min(sky, 1.0)) + kmSun * .07 + lamp * kmLamp); if (lit > .5) c = mix(c, a * vec3(1.0, .92, .80) * (.84 + .22 * kmWave(u, .14)) * 1.15, (1.0 - day) * .92);
        return kmGlassSky(N, V, c, sky, day);
      }
`;
