import * as THREE from 'three';
import { mood, light } from './light.js';

// 声音全部现场合成，没有外部音频：风、溪水、鸟叫虫鸣，脚步与互动音效，四个时段各一首写好谱子的原创小曲。
// 费算力的素材（琴音、溪水、虫鸣）在载入时算成采样，运行时只是播放。音量以“世界为主、音乐在里面”为准：同一处的音乐不比环境声响。
const RATE = 32000, TAU = Math.PI * 2, clamp = THREE.MathUtils.clamp, hz = n => 440 * 2 ** ((n - 69) / 12);
const seeded = a => () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const rnd = seeded(20261224), pick = l => l[Math.floor(rnd() * l.length)], breath = () => new Promise(r => setTimeout(r));

// ———————————————————————————————— 采样
const blank = seconds => { const b = new AudioBuffer({ numberOfChannels: 2, length: Math.round(seconds * RATE), sampleRate: RATE }); return [b, b.getChannelData(0), b.getChannelData(1)]; };
// 毡锤钢琴的一个音：一串分音叠成，越高的越轻、散得越快；两根弦差一点音准，尾音会慢慢起伏；起音带一点闷闷的木声
function bakeKey(n) {
  const f0 = hz(n), [buf, L, R] = blank(clamp(5.4 - (n - 36) * .055, 2.2, 5.4)), T = 2.5 * 2 ** ((60 - n) / 26), r = seeded(n * 7919), N = L.length; let loud = 0;
  for (let k = 1; k <= 14; k++) {
    const f = f0 * k * Math.sqrt(1 + 2.4e-4 * 2 ** ((n - 60) / 14) * k * k); if (f > 7200) break;
    const a = k ** -1.1 * (.3 + .7 * Math.abs(Math.sin(k * .39))) * Math.exp(-f / 2100), fast = Math.exp(-1 / (RATE * T * .30 / (1 + .30 * k))), slow = Math.exp(-1 / (RATE * T * 1.5 / (1 + .22 * k))); loud += a * a * (f * f / (f * f + 8100)) * (1 + .58 * f * f / (f * f + 2.2e6));
    for (const [cents, l, q] of [[-.7, .66, .34], [.8, .34, .66]]) { const w = TAU * f * 2 ** (cents / 1200) / RATE, c = 2 * Math.cos(w), ph = r() * .5; let y1 = Math.sin(ph - w), y2 = Math.sin(ph - 2 * w), e = a * .7, s = a * .3; for (let i = 0; i < N; i++) { const y = c * y1 - y2; y2 = y1; y1 = y; const v = y * (e + s); e *= fast; s *= slow; L[i] += v * l; R[i] += v * q; } }
  }
  const g = .2 / Math.sqrt(loud) * 10 ** ((n - 48) * .0045), rise = Math.round(RATE * (.0035 + .004 * clamp((64 - n) / 28, 0, 1))), tail = Math.round(RATE * .25); let lp = 0, l2 = 0;
  for (let i = 0; i < N; i++) { lp += ((r() * 2 - 1) - lp) * .05; l2 += (lp - l2) * .07; const e = g * (i < rise ? .5 - .5 * Math.cos(Math.PI * i / rise) : 1) * (i > N - tail ? (N - i) / tail : 1), knock = i < 4000 ? l2 * 1.1 * Math.exp(-i / 700) * Math.min(1, i / 60) : 0; L[i] = L[i] * e + knock; R[i] = R[i] * e + knock; }
  return buf;
}
const KEY0 = 33, KEYS = 21; // 每三个半音一个采样，中间的音变速得到
// 溪水：几百个小水泡，每个是一声往上滑的短音；首尾相接
function bakeBrook() {
  const [buf, L, R] = blank(9), N = L.length, r = seeded(41);
  for (let k = 0; k < 760; k++) { const at = Math.floor(r() * N), f = 330 * 2 ** (r() ** 1.3 * 2.7), d = (.012 + .055 * r()) * (700 / f) ** .3, len = Math.floor(d * 5 * RATE), up = 1 + r() * .5, a = (.03 + .17 * r() ** 3) * (600 / f) ** .25, p = r(), gl = Math.cos(p * 1.57), gr = Math.sin(p * 1.57); let ph = 0; for (let i = 0; i < len; i++) { ph += TAU * f * (1 + (up - 1) * i / len) / RATE; const v = Math.sin(ph) * a * Math.exp(-i / (d * RATE)) * Math.min(1, i / 40), j = (at + i) % N; L[j] += v * gl; R[j] += v * gr; } }
  return buf;
}
// 草丛里的虫：几只蟋蟀各有音高和间隔，远处垫一层细细的颤音
function bakeInsects() {
  const [buf, L, R] = blank(11), N = L.length, r = seeded(97);
  for (let k = 0; k < 7; k++) { const f = 3500 + r() * 1300, times = 9 + Math.floor(r() * 9), gap = 11 / times, n = 3 + Math.floor(r() * 2), a = .05 + .10 * r() ** 2, p = r(), gl = Math.cos(p * 1.57), gr = Math.sin(p * 1.57), from = r() * gap; for (let c = 0; c < times; c++) { if (r() < .14) continue; const t0 = from + c * gap + r() * .03; for (let q = 0; q < n; q++) { const at = Math.floor((t0 + q * .034) * RATE), len = Math.floor(.024 * RATE); for (let i = 0; i < len; i++) { const v = Math.sin(TAU * f * i / RATE) * Math.sin(Math.PI * i / len) ** 2 * a * (.6 + .2 * q), j = (at + i) % N; L[j] += v * gl; R[j] += v * gr; } } } }
  const cyc = (f, i) => Math.sin(TAU * Math.round(f * 11) * i / N); for (let i = 0; i < N; i++) { const am = (.5 + .5 * cyc(41, i)) ** 2, sw = .5 + .5 * cyc(2 / 11, i); L[i] += cyc(2720, i) * am * .012 * (.3 + .7 * sw); R[i] += cyc(2905, i) * am * .012 * (1 - .7 * sw); }
  return buf;
}

// 夏天的蝉：一只「知——」地长鸣，一只一声声收尾的「咪——嗯、嗯、嗯」，此起彼伏；首尾接得上，循环放
function bakeCicadas() {
  const [buf, L, R] = blank(12), N = L.length, r = seeded(151), sing = (from, len, f, buzz, env, a, p) => { const n = Math.floor(len * RATE), gl = Math.cos(p * 1.57), gr = Math.sin(p * 1.57); let p1 = 0, p2 = 0, p3 = 0; for (let i = 0; i < n; i++) { const t = i / RATE, u = i / n, w = 1 + .012 * Math.sin(TAU * 5.5 * t); p1 += TAU * f * w / RATE; p2 += TAU * f * 1.49 * w / RATE; p3 += TAU * buzz / RATE; const am = .35 + .65 * Math.abs(Math.sin(p3)) ** .6, v = (Math.sin(p1) + .45 * Math.sin(p2) + (r() - .5) * .8) * am * env(t, u) * a, j = (Math.floor(from * RATE) + i) % N; L[j] += v * gl; R[j] += v * gr; } };
  for (const [from, len, p] of [[0, 7.5, .22], [5.8, 7.0, .78]]) sing(from, len, 4300 + r() * 500, 92, (t, u) => Math.min(1, u * 5, (1 - u) * 6) * (.75 + .25 * Math.sin(t * 2.1)), .040, p);
  for (const [from, p] of [[1.2, .62], [6.9, .35]]) sing(from, 4.6, 3650 + r() * 300, 68, t => t < 1.9 ? Math.min(1, t * 3) : Math.max(0, .35 + .65 * Math.cos(TAU * 1.55 * (t - 1.9))) * Math.max(0, 1 - (t - 1.9) / 2.7), .075, p);
  return buf;
}

// 雨：几千滴，每滴是一声极短的“嗒”；soft 是打在地上、叶子上，散而亮；drum 是打在伞面和屋顶上，闷一些、密一些。首尾相接
function bakeRain(drum) {
  const [buf, L, R] = blank(7), N = L.length, r = seeded(drum ? 311 : 277), n = drum ? 1500 : 4600;
  for (let k = 0; k < n; k++) { const at = Math.floor(r() * N), f = drum ? 380 * 2 ** (r() * 1.7) : 1500 * 2 ** (r() * 2.0), d = drum ? .006 + .014 * r() : .0015 + .0045 * r(), len = Math.floor(d * 5 * RATE), a = (drum ? .16 : .11) * (.15 + r() ** 4), p = r(), gl = Math.cos(p * 1.57), gr = Math.sin(p * 1.57), w = TAU * f / RATE; let lp = 0; for (let i = 0; i < len; i++) { lp += ((r() * 2 - 1) - lp) * (drum ? .22 : .7); const v = (Math.sin(w * i) * .6 + lp * (drum ? .9 : .7)) * a * Math.exp(-i / (d * RATE)) * Math.min(1, i / 6), j = (at + i) % N; L[j] += v * gl; R[j] += v * gr; } }
  return buf;
}

// ———————————————————————————————— 谱子
// 每段八小节。和弦一格一个；旋律写“音名+八度:拍数”，-:n 是休止，| 分小节。form 是演奏顺序，“A:4”表示只弹前四小节伴奏。
const SONGS = {
  // 草坡上的圆舞：六度跳起来，再一级级落下去
  day: { bpm: 90, beats: 3, end: 'Dadd9', form: 'A:4 A B C D',
    A: ['D A/C# Bm7 F#m/A Gmaj7 D/F# Em7 A7sus', 'F#4:1 D5:1.5 C#5:.5|E5:2 C#5:1|D5:1 B4:1.5 A4:.5|A4:3|G4:1 B4:1 F#5:1|E5:.5 F#5:.5 D5:2|E5:1 D5:1 B4:1|A4:3'],
    B: ['D A/C# Bm7 F#m G D/F# A7 D', 'F#4:1 D5:1.5 C#5:.5|E5:2 A5:1|F#5:1.5 E5:.5 D5:1|C#5:2 A4:1|B4:1 D5:1 G5:1|F#5:1.5 E5:.5 D5:1|E5:1 F#5:.5 E5:.5 C#5:1|D5:3'],
    C: ['G A/G F#m7 Bm Em7 Gm6 D/A A7', 'D5:1 G5:1.5 F#5:.5|E5:3|C#5:1 F#5:1.5 E5:.5|D5:3|B4:1 E5:1 G5:1|E5:1 D5:2|F#5:1 E5:1 D5:1|E5:3'],
    D: ['D A/C# Bm7 F#m Gmaj7 D/F# A7 D', 'F#4:1 D5:1.5 C#5:.5|E5:2 A5:1|B5:1 A5:1 F#5:1|A5:2 F#5:.5 E5:.5|D5:1 F#5:1 E5:1|D5:1 A4:2|B4:1 C#5:1 E5:1|D5:3'] },
  // 天亮：很宽的四拍，每句都往上多走一步
  dawn: { bpm: 66, beats: 4, end: 'Fadd9', form: 'A:2 A B',
    A: ['Fadd9 Bb/F F C/E Dm7 Bbmaj7 Gm7 C7', 'A4:1 C5:1 G5:2|F5:3 D5:1|C5:1 D5:1 A4:2|G4:4|A4:1 C5:1 A5:2|G5:1.5 F5:.5 D5:2|Bb4:1 D5:1 F5:1.5 D5:.5|E5:4'],
    B: ['Dm Am/C Bb F/A Gm7 Dbmaj7 C7 F', 'F5:1.5 G5:.5 A5:2|E5:3 C5:1|D5:1.5 E5:.5 F5:2|C5:4|Bb4:1 C5:1 D5:1 F5:1|F5:2 C5:2|A4:1 G4:2 C5:1|A4:4'] },
  // 傍晚回家：小调里走，每一句的末尾都看见一点亮光
  dusk: { bpm: 70, beats: 3, end: 'Dadd9', form: 'A:4 A B C B',
    A: ['Bm Bm/A Gmaj7 D/F# Em7 A7 D F#7', 'F#5:2 E5:.5 D5:.5|C#5:1 D5:2|B4:1 D5:1 F#5:1|A5:2 F#5:1|G5:1.5 F#5:.5 E5:1|E5:1 C#5:2|D5:1 E5:1 F#5:1|E5:1 C#5:2'],
    B: ['Bm Bm/A Gmaj7 D/F# Em7 A7 D D', 'F#5:2 E5:.5 D5:.5|C#5:1 D5:2|B4:1 D5:1 F#5:1|A5:2 B5:1|B5:1 A5:1 G5:1|F#5:1 E5:1 C#5:1|E5:.5 D5:2.5|-:3'],
    C: ['G A/G F#m7 Bm Em7 C#m7b5 F#7 Bm', 'B4:1 D5:1 G5:1|E5:2 C#5:1|E5:1 C#5:1 A4:1|B4:1 D5:2|G5:1 F#5:1 E5:1|E5:1 G5:1 E5:1|C#5:2 A#4:1|B4:3'] },
  // 月夜的摇篮曲：音少，留白多
  night: { bpm: 56, beats: 3, end: 'Gadd9', form: 'A:2 A B C', bright: .8,
    A: ['G C/G G D/F# Em7 Bm7 Cmaj7 D', 'D5:2 B4:1|E5:2 D5:1|G5:2 D5:1|A4:3|B4:1 E5:1 G5:1|F#5:2 D5:1|E5:1.5 D5:.5 B4:1|A4:3'],
    B: ['Cmaj7 Bm7 Am7 G Cmaj7 Bm7 Am7 D7', 'E5:1 G5:2|F#5:1 D5:2|C5:1 E5:2|D5:1 B4:2|E5:1 F#5:1 G5:1|A5:1 F#5:1 D5:1|C5:1 D5:1 E5:1|D5:3'],
    C: ['G C/G G/B Em7 Am7 Cm6 D7 G', 'D5:2 B4:1|E5:2 G5:1|B5:2 G5:1|G5:1 F#5:1 D5:1|E5:2 C5:1|D5:1 C5:1 A4:1|B4:1 A4:2|G4:3'] },
};
const PC = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }, pc = s => (PC[s[0]] + (s[1] === '#' ? 1 : s[1] === 'b' ? -1 : 0) + 12) % 12;
const QUALITY = { '': [0, 4, 7], m: [0, 3, 7], 7: [0, 4, 10], m7: [3, 7, 10], maj7: [4, 7, 11], add9: [2, 4, 7], '7sus': [5, 7, 10], m6: [3, 7, 9], m7b5: [3, 6, 10] }; // 四音和弦省掉根音，根音在低音里
const readChord = s => { const [, root, q, low] = s.match(/^([A-G][#b]?)([^/]*)(?:\/(.+))?$/), r = pc(root); if (!QUALITY[q]) throw new Error('不认识的和弦：' + s); return { tones: QUALITY[q].map(k => (r + k) % 12), bass: 38 + ((low ? pc(low) : r) + 10) % 12 }; };
const readBar = s => { let b = 0; const o = []; for (const w of s.trim().split(/\s+/)) { const [p, l] = w.split(':'); if (p !== '-') o.push({ b, l: +l, n: pc(p) + 12 * (+p.at(-1) + 1) }); b += +l; } return o; };
for (const s of Object.values(SONGS)) { s.end = readChord(s.end); s.list = s.form.split(' ').map(w => { const [k, n] = w.split(':'); return { bars: +n || 8, tune: !n, chords: s[k][0].split(' ').map(readChord), tune8: s[k][1].split('|').map(readBar) }; }); }

// 每个时段多久听见一次鸟（秒，最短与再加的随机量），以及会听见谁
SONGS.blue = SONGS.dusk; // 蓝调时刻接着弹黄昏的曲子
const CALLS = { dawn: { gap: [1.0, 3.2], who: ['warbler', 'tit', 'trill', 'tit', 'robin'] }, day: { gap: [1.8, 5], who: ['tit', 'robin', 'trill', 'cuckoo', 'warbler'] }, dusk: { gap: [4, 8], who: ['robin', 'cuckoo', 'robin'] }, blue: { gap: [6, 12], who: ['robin', 'cuckoo'] }, night: { gap: [9, 15], who: ['owl', 'frog'] } };
const LEVEL = .85, QUIET = .30, SOAR = .42; // 总音量；音乐在地上、在天上的音量

export async function createAudio(ctx) {
  const { hero, terrain, wind, camera, fx, site } = ctx, keys = []; for (let i = 0; i < KEYS; i++) { keys.push(bakeKey(KEY0 + i * 3)); if (i % 3 === 2) await breath(); } const brook = bakeBrook(), insects = bakeInsects(), cicadas = bakeCicadas(); await breath(); const rainfall = bakeRain(false), drumming = bakeRain(true); await breath();
  let ac = null, out, lid, wet, music, amb, noise, wanted = false, muted = false, sleepAt = 0, loud = 1, share = 1; const right = new THREE.Vector3(), here = { water: 99, open: 0, trees: 0 }, live = []; let probeAt = 0, birdAt = 2.5, flapAt = 0, strokeAt = 0;

  const boot = () => {
    ac = new AudioContext(); out = ac.createGain(); out.gain.value = 0;
    // 总线：先轻轻压一下大动态，再用软顶收住尖峰，几件事同时响也不会破音
    const comp = ac.createDynamicsCompressor(), roof = ac.createWaveShaper(); comp.threshold.value = -15; comp.knee.value = 18; comp.ratio.value = 2.6; comp.attack.value = .006; comp.release.value = .22;
    { const n = 2049, c = new Float32Array(n), k = .72; for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1, a = Math.abs(x); c[i] = Math.sign(x) * (a < k ? a : k + (.97 - k) * Math.tanh((a - k) / (.97 - k))); } roof.curve = c; } lid = ac.createBiquadFilter(); lid.type = 'lowpass'; lid.Q.value = -2; lid.frequency.value = 20000; out.connect(lid).connect(comp).connect(roof).connect(ac.destination);
    noise = ac.createBuffer(1, ac.sampleRate * 4, ac.sampleRate); { const d = noise.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) { const w = rnd() * 2 - 1; b = .97 * b + .03 * w; d[i] = w * .35 + b * 2.4; } const m = Math.round(ac.sampleRate * .05); for (let i = 0; i < m; i++) { const k = i / m; d[d.length - m + i] = d[d.length - m + i] * (1 - k) + d[i] * k; } } // 尾巴揉进开头，循环时没有“嗒”的一声
    // 混响：一段慢慢散掉的噪声
    const ir = ac.createBuffer(2, ac.sampleRate * 2.8, ac.sampleRate); for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); let lp = 0; for (let i = 0; i < d.length; i++) { const t = i / d.length; lp += ((rnd() * 2 - 1) - lp) * (.5 - .42 * t); d[i] = lp * (1 - t) ** 3.4; } }
    const conv = ac.createConvolver(); conv.buffer = ir; wet = ac.createGain(); const back = ac.createGain(); back.gain.value = .55; wet.connect(conv).connect(back).connect(out);
    music = ac.createGain(); music.gain.value = QUIET; music.connect(out); const send = ac.createGain(); send.gain.value = .5; music.connect(send).connect(wet);
    const loop = (buffer, rate, node, from) => { const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = buffer; s.loop = true; s.loopStart = buffer === noise ? .05 : 0; s.loopEnd = buffer.duration; s.playbackRate.value = rate; g.gain.value = 0; (node ? s.connect(node) : s).connect(g).connect(out); s.start(0, from); return g.gain; };
    const bed = (type, f, q) => { const fl = ac.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; return { f: fl.frequency, g: loop(noise, .8 + rnd() * .4, fl, .1 + rnd() * 3) }; };
    amb = { low: bed('lowpass', 320, .4), high: bed('bandpass', 900, .5), leaf: bed('bandpass', 4200, .35), river: bed('bandpass', 720, .4), foam: bed('bandpass', 2600, .5), lap: bed('lowpass', 520, .3), air: bed('bandpass', 520, .6), engine: bed('lowpass', 150, 3), brook: { g: loop(brook, 1, null, 0) }, insects: { g: loop(insects, 1, null, 0) }, cicadas: { g: loop(cicadas, 1, null, 0) }, hiss: bed('bandpass', 5200, .4), howl: bed('bandpass', 820, 7) };
    { const fl = ac.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = 14000; fl.Q.value = -2; amb.rain = { f: fl.frequency, g: loop(rainfall, 1, fl, 0) }; const f2 = ac.createBiquadFilter(); f2.type = 'lowpass'; f2.frequency.value = 5200; f2.Q.value = -2; amb.drum = { f: f2.frequency, g: loop(drumming, 1, f2, 0) }; }
  };
  // 开着声音、页面也看得见才发声；否则淡出后让整个音频上下文睡着，不占 CPU，乐曲也停在原处
  const awake = () => { if (!ac) return; const on = wanted && !muted && !document.hidden, t = ac.currentTime; clearTimeout(sleepAt); out.gain.cancelScheduledValues(t); out.gain.setTargetAtTime(on ? LEVEL * loud : 0, t, on ? .5 : .06); if (on) ac.resume(); else sleepAt = setTimeout(() => ac.suspend(), 350); };
  document.addEventListener('visibilitychange', awake); for (const k of ['pointerdown', 'keydown', 'touchend']) addEventListener(k, () => { if (ac && wanted && !muted && ac.state !== 'running') ac.resume(); }, { passive: true }); // 浏览器要求手势之后才许出声；来电打断后也靠下一次触碰恢复

  // —— 一次性音效的几块积木 ——
  const active = () => ac && !muted && ac.state === 'running', at = () => ac.currentTime + .004;
  const place = (pos, gain = 1, far = 34, echo = .2) => { // 按距离和左右摆放，返回入口节点；越远混响越多
    let k = 1, pan = 0, d = 0; if (pos) { const dx = pos.x - hero.pos.x, dy = pos.y - hero.pos.y; d = Math.hypot(dx, dy, pos.z - hero.pos.z); k = Math.max(0, 1 - d / far) ** 1.6; right.setFromMatrixColumn(camera.matrixWorld, 0); pan = clamp((dx * right.x + dy * right.y) / Math.max(d, 2.5), -.85, .85); }
    if (gain * k < .004 || live.length > 40) return null; const g = ac.createGain(), p = ac.createStereoPanner(), s = ac.createGain(); g.gain.value = gain * k; p.pan.value = pan; s.gain.value = echo * (1 + d / far); g.connect(p).connect(out); p.connect(s).connect(wet); live.push({ p, s, until: ac.currentTime + 6 }); return g;
  };
  const puff = (to, { type = 'bandpass', f = 900, f2 = f, q = 1, a = .004, d = .1, g = .3, t = at() }) => { const s = ac.createBufferSource(), fl = ac.createBiquadFilter(), e = ac.createGain(); s.buffer = noise; fl.type = type; fl.Q.value = q; fl.frequency.setValueAtTime(f, t); if (f2 !== f) fl.frequency.exponentialRampToValueAtTime(Math.max(40, f2), t + a + d); e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(g, t + a); e.gain.exponentialRampToValueAtTime(g * .001, t + a + d); e.gain.linearRampToValueAtTime(0, t + a + d + .02); s.connect(fl).connect(e).connect(to); s.start(t, rnd() * 3); s.stop(t + a + d + .03); };
  const tone = (to, { f = 440, f2 = f, type = 'sine', a = .005, d = .3, g = .2, t = at(), hold = 0 }) => { const o = ac.createOscillator(), e = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (f2 !== f) o.frequency.exponentialRampToValueAtTime(f2, t + a + hold + d); e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(g, t + a); if (hold) e.gain.setValueAtTime(g, t + a + hold); e.gain.exponentialRampToValueAtTime(g * .001, t + a + hold + d); e.gain.linearRampToValueAtTime(0, t + a + hold + d + .02); o.connect(e).connect(to); o.start(t); o.stop(t + a + hold + d + .03); };
  const ring = (to, f, d, g, parts, t = at()) => parts.forEach(([m, k, q]) => tone(to, { f: f * m, d: d * q, g: g * k, a: .003, t }));
  // 动物叫声：锯齿波过几个共鸣峰；抖动乘在包络里面，首尾都收到零。formants：[起始频率, 之后频率, 锐度, 音量]
  const voice = (to, { f0, slide, dur, wob: [rate, depth], formants, g = .5, t = at() }) => {
    const o = ac.createOscillator(), e = ac.createGain(), tr = ac.createGain(), l = ac.createOscillator(), lg = ac.createGain(), ld = ac.createGain(); o.type = 'sawtooth'; slide.forEach(([k, v], i) => i ? o.frequency.linearRampToValueAtTime(f0 * v, t + dur * k) : o.frequency.setValueAtTime(f0 * v, t)); l.frequency.value = rate; lg.gain.value = depth; ld.gain.value = depth * 90; l.connect(lg).connect(tr.gain); l.connect(ld).connect(o.detune);
    e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(g, t + Math.min(.06, dur * .2)); e.gain.setValueAtTime(g, t + dur * .6); e.gain.linearRampToValueAtTime(0, t + dur); for (const [f, f2, q, k] of formants) { const b = ac.createBiquadFilter(), bg = ac.createGain(); b.type = 'bandpass'; b.Q.value = q; b.frequency.setValueAtTime(f, t); b.frequency.linearRampToValueAtTime(f2, t + dur * .28); bg.gain.value = k; o.connect(b).connect(bg).connect(tr); } tr.connect(e).connect(to); o.start(t); l.start(t); o.stop(t + dur + .02); l.stop(t + dur + .02);
  };

  // 脚步：每一步音高、轻重都差一点，脚跟脚尖各一下，听起来才像在走
  const vary = () => .86 + rnd() * .28;
  const STEP = {
    grass: (n, k = vary()) => { puff(n, { f: 2300 * k, f2: 1300 * k, q: .5, a: .010, d: .075, g: .34 }); puff(n, { type: 'lowpass', f: 260 * k, a: .006, d: .06, g: .42 }); puff(n, { f: 3300 * k, q: .6, a: .014, d: .07, g: .13, t: at() + .05 }); },
    path: (n, k = vary()) => { puff(n, { f: 1500 * k, f2: 800, q: .7, d: .055, g: .30 }); tone(n, { f: 135 * k, f2: 78, a: .005, d: .075, g: .20 }); puff(n, { f: 2500 * k, q: .9, a: .006, d: .05, g: .13, t: at() + .055 }); },
    snow: (n, k = vary()) => { puff(n, { f: 1250 * k, f2: 620 * k, q: .9, a: .018, d: .10, g: .40 }); for (let i = 0; i < 5; i++) puff(n, { f: 2100 * k + rnd() * 1500, f2: 1300, q: 2.2, a: .004, d: .022, g: .20, t: at() + .012 + i * .017 + rnd() * .008 }); puff(n, { type: 'lowpass', f: 210 * k, a: .01, d: .08, g: .40 }); }, // 踩雪：咯吱一声
    gravel: (n, k = vary()) => { for (let i = 0; i < 6; i++) puff(n, { f: 1800 * k + rnd() * 2200, q: 1.6, a: .002, d: .028, g: .22, t: at() + i * .012 + rnd() * .012 }); puff(n, { type: 'lowpass', f: 300 * k, a: .005, d: .05, g: .3 }); },
    puddle: (n, k = vary()) => { puff(n, { f: 1100 * k, f2: 2500, q: .6, a: .008, d: .13, g: .55 }); puff(n, { type: 'lowpass', f: 420 * k, a: .004, d: .07, g: .5 }); for (let i = 0; i < 4; i++) tone(n, { f: 520 + rnd() * 500, f2: 1200 + rnd() * 700, d: .045, g: .055, t: at() + .03 + i * .03 + rnd() * .02 }); }, // 踩进水洼
    hard: (n, k = vary()) => { tone(n, { f: 215 * k, f2: 170 * k, a: .002, d: .085, g: .34 }); tone(n, { f: 487 * k, a: .002, d: .045, g: .12 }); puff(n, { f: 1900 * k, f2: 1100, q: 1, a: .002, d: .035, g: .24 }); },
  };
  const BELL = [[.5, .5, 1], [1, .9, .9], [1.19, .42, .7], [1.5, .28, .6], [2, .55, .5], [2.74, .22, .35], [3.76, .10, .2]], CUP = [[1, 1, 1], [1.48, .45, .6], [2.6, .20, .35]], GLASS = [[1, 1, 1], [2.76, .30, .4], [5.4, .08, .2]];
  const SFX = {
    door: n => { let t = at(); puff(n, { f: 1700, q: 2, a: .002, d: .03, g: .5, t }); tone(n, { f: 240, f2: 170, a: .002, d: .06, g: .16, t }); for (let i = 0; i < 15; i++) { t += .040 - i * .0011 + rnd() * .010; const f = 300 + i * 17 + rnd() * 26; for (const [m, q, g] of [[1, 9, 1.5], [2.3, 12, .9], [3.9, 12, .5]]) puff(n, { f: f * m, q, a: .003, d: .045, g: g * (.35 + .65 * Math.sin(Math.PI * (i + 1) / 16)), t }); } t += .05; tone(n, { f: 150, f2: 82, a: .003, d: .16, g: .34, t }); puff(n, { type: 'lowpass', f: 700, f2: 200, a: .003, d: .09, g: .5, t }); },
    bell: n => ring(n, 392, 4.6, .19, BELL),
    smash: n => { puff(n, { type: 'lowpass', f: 900, f2: 160, a: .002, d: .34, g: 1.5 }); puff(n, { f: 2400, f2: 900, q: .7, a: .001, d: .16, g: .8 }); for (const [f, g, d] of [[311, .30, .22], [523, .22, .16], [847, .16, .12], [1370, .10, .08]]) tone(n, { f: f * (.92 + rnd() * .16), f2: f * .8, type: 'square', a: .001, d, g: g * .5 }); for (let i = 0; i < 6; i++) puff(n, { f: 4200 + rnd() * 2600, q: 5, a: .001, d: .04, g: .22 * (1 - i * .13), t: at() + .08 + i * .06 + rnd() * .05 }); }, // 铁皮撞上，碎玻璃落地
    sheepbell: n => [0, .17, .41].forEach((q, i) => ring(n, 690 + i * 22, .8, .10 - i * .02, CUP, at() + q)),
    chime: n => { let t = at(); for (const k of [0, 4, 7, 11, 14].sort(() => rnd() - .5)) { ring(n, hz(81 + k), 1.9, .055 + rnd() * .025, GLASS, t); t += .09 + rnd() * .16; } },
    baa: n => voice(n, { f0: 230 + rnd() * 110, slide: [[0, .88], [.14, 1.06], [.6, 1], [1, .86]], dur: .75 + rnd() * .35, wob: [7.6 + rnd() * 2, .34], formants: [[380, 760, 4, 1], [1150, 1550, 6, .55], [2600, 2600, 7, .18]], g: .46 }),
    lamb: n => voice(n, { f0: 440 + rnd() * 120, slide: [[0, .9], [.2, 1.08], [1, .9]], dur: .46 + rnd() * .14, wob: [9.5, .30], formants: [[520, 980, 4, 1], [1700, 2050, 6, .45]], g: .38 }),
    bark: n => [0, .21].forEach((q, i) => { voice(n, { f0: 330 - i * 14, slide: [[0, 1.25], [.3, 1], [1, .55]], dur: .14, wob: [30, .1], formants: [[480, 720, 2.5, 1], [1300, 1500, 4, .6]], g: .48, t: at() + q }); puff(n, { f: 900, q: .8, a: .006, d: .08, g: .22, t: at() + q }); }),
    meow: n => voice(n, { f0: 540 + rnd() * 60, slide: [[0, .8], [.3, 1.16], [.7, 1.02], [1, .72]], dur: .66, wob: [5.5, .06], formants: [[620, 1150, 3, .9], [2000, 2600, 6, .4]], g: .36 }),
    purr: n => { for (let i = 0; i < 44; i++) { const w = Math.sin(Math.PI * (i % 22 + .5) / 22) ** .5; puff(n, { f: i < 22 ? 230 : 280, q: .7, a: .007, d: .028, g: .75 * w, t: at() + i * .042 }); } },
    cluck: n => [0, .15, .31].forEach((q, i) => voice(n, { f0: 560 + rnd() * 90, slide: [[0, .8], [.4, 1.2], [1, .8]], dur: .075 + (i === 2 ? .06 : 0), wob: [20, .05], formants: [[900, 1300, 3, 1], [2500, 2700, 5, .5]], g: .46, t: at() + q })),
    flutter: n => { for (let i = 0; i < 11; i++) puff(n, { f: 1300, f2: 600, q: .6, a: .008, d: .036, g: .75 * (1 - i * .055), t: at() + i * .052 + rnd() * .010 }); },
    rustle: n => { for (let i = 0; i < 13; i++) puff(n, { f: 2600 + rnd() * 2600, q: .5, a: .03, d: .13 + rnd() * .16, g: .20 * Math.sin(Math.PI * (i + 1.5) / 15), t: at() + i * .07 + rnd() * .05 }); },
    splash: n => { puff(n, { type: 'lowpass', f: 2600, f2: 420, a: .012, d: .6, g: 1.1 }); puff(n, { f: 3200, f2: 1800, q: .5, a: .05, d: .5, g: .30 }); for (let i = 0; i < 9; i++) tone(n, { f: 420 + rnd() * 700, f2: 1000 + rnd() * 900, d: .07, g: .07, t: at() + .12 + rnd() * .6 }); },
    cloth: n => { for (let i = 0; i < 5; i++) puff(n, { f: 1500 + rnd() * 900, f2: 700, q: .5, a: .03, d: .10 + rnd() * .08, g: .30 * (1 - i * .15), t: at() + i * .06 + rnd() * .03 }); puff(n, { type: 'lowpass', f: 380, a: .04, d: .22, g: .35 }); }, // 门帘被掀开
    shishi: n => { for (const [f, g, d] of [[415, .50, .09], [980, .22, .05], [1720, .10, .03]]) tone(n, { f, f2: f * .82, a: .001, d, g }); puff(n, { f: 1500, q: 1.4, a: .001, d: .035, g: .5 }); tone(n, { f: 210, f2: 180, a: .002, d: .22, g: .16 }); }, // 鹿威し敲在石头上
    horn: n => { for (const f of [392, 494]) tone(n, { f, a: .012, hold: .26, d: .10, g: .16 }); },
    bubble: n => { for (let i = 0; i < 7; i++) tone(n, { f: 260 + rnd() * 240, f2: 620 + rnd() * 520, d: .06, g: .09, t: at() + i * .055 + rnd() * .04 }); },
    wade: n => { puff(n, { f: 800 * vary(), f2: 1800, q: .7, a: .03, d: .20, g: .75 }); for (let i = 0; i < 3; i++) tone(n, { f: 380 + rnd() * 260, f2: 900 + rnd() * 400, d: .06, g: .07, t: at() + .05 + i * .05 }); },
    water: n => { for (let i = 0; i < 20; i++) tone(n, { f: 340 + rnd() * 520, f2: 760 + rnd() * 700, d: .075, g: .10, t: at() + i * .055 + rnd() * .05 }); puff(n, { f: 1300, q: .6, a: .15, d: 1.0, g: .30 }); },
    lamp: n => { puff(n, { f: 2600, q: 1.5, a: .002, d: .03, g: .6 }); tone(n, { f: 310, f2: 240, a: .002, d: .05, g: .10 }); puff(n, { f: 700, f2: 1500, q: .6, a: .07, d: .22, g: .20, t: at() + .05 }); tone(n, { f: 880, a: .03, d: .7, g: .05, t: at() + .08 }); },
    paper: n => { for (let i = 0; i < 6; i++) puff(n, { f: 3400 + rnd() * 1500, q: .7, a: .012, d: .05 + rnd() * .07, g: .34 * (i === 3 ? .4 : 1), t: at() + i * .075 + rnd() * .03 }); },
    pick: n => { puff(n, { f: 3000, q: .8, a: .003, d: .05, g: .4 }); [0, 4, 7].forEach((k, i) => tone(n, { f: hz(81 + k), d: .5, g: .045, t: at() + .05 + i * .07 })); },
    heart: n => [0, 7].forEach((k, i) => ring(n, hz(79 + k), .9, .055, GLASS, at() + i * .13)),
    whistle: n => { const t = at(); [[0, 1480, 2250, .06, .20], [.29, 2300, 1720, .22, .24]].forEach(([q, a, b, h, d]) => { tone(n, { f: a, f2: b, a: .035, hold: h, d, g: .085, t: t + q }); puff(n, { f: a, f2: b, q: 5, a: .03, d: h + d * .6, g: .16, t: t + q }); }); },
    glass: n => { for (const [q, k] of [[0, 0], [.10, 5], [.27, 2]]) { ring(n, hz(88 + k), .8, .075, GLASS, at() + q); puff(n, { f: 5200, q: 3, a: .001, d: .02, g: .10, t: at() + q }); } }, // 玻璃瓶轻轻相碰
    shiphorn: n => { for (const [q, d] of [[0, .5], [.95, 1.9]]) for (const [f, g] of [[116, .30], [174, .20], [233, .10]]) tone(n, { f, f2: f * .985, type: 'triangle', a: .10, hold: d, d: .5, g, t: at() + q }); },
    gust: n => { puff(n, { f: 320, f2: 1500, q: .45, a: .9, d: 1.9, g: .75 }); puff(n, { type: 'lowpass', f: 240, f2: 460, a: .7, d: 1.8, g: .80 }); },
    hoof: n => { for (let i = 0; i < 14; i++) { const t = at() + i * .085 + (i % 4) * .018 + rnd() * .02, k = 1 - i * .055; puff(n, { type: 'lowpass', f: 260, a: .003, d: .05, g: .62 * k, t }); puff(n, { f: 1500, q: .6, a: .004, d: .035, g: .14 * k, t }); } }, // 鹿群跑开
    clop: n => { const k = vary(); tone(n, { f: 760 * k, f2: 520 * k, a: .001, d: .045, g: .30 }); tone(n, { f: 1290 * k, a: .001, d: .022, g: .12 }); puff(n, { f: 1700 * k, q: 1.6, a: .001, d: .028, g: .30 }); puff(n, { type: 'lowpass', f: 240, a: .002, d: .05, g: .30 }); }, // 马蹄敲在石板、木板上
    thud: n => { const k = vary(); puff(n, { type: 'lowpass', f: 210 * k, a: .003, d: .075, g: .95 }); tone(n, { f: 96 * k, f2: 58, a: .003, d: .08, g: .30 }); puff(n, { f: 1500 * k, q: .6, a: .006, d: .05, g: .14, t: at() + .012 }); }, // 马蹄踩在草地、泥地上
    neigh: n => { voice(n, { f0: 620 + rnd() * 90, slide: [[0, .62], [.10, 1.22], [.32, 1.30], [.62, .96], [1, .46]], dur: 1.15 + rnd() * .25, wob: [12.5 + rnd() * 2, .30], formants: [[820, 1180, 3, 1], [1900, 2300, 5, .6], [3100, 2900, 6, .2]], g: .46 }); puff(n, { type: 'lowpass', f: 700, f2: 300, a: .05, d: .35, g: .22, t: at() + 1.05 }); },
    snort: n => { const t = at(); puff(n, { type: 'lowpass', f: 950, f2: 380, a: .02, d: .34, g: .65, t }); for (let i = 0; i < 9; i++) puff(n, { f: 330 + rnd() * 140, q: 1.2, a: .004, d: .026, g: .42 * (1 - i * .08), t: t + .05 + i * .034 }); }, // 打响鼻，嘴唇扑噜噜
    clap: n => { puff(n, { f: 1500, q: .8, a: .001, d: .045, g: 1.1 }); puff(n, { f: 2900, q: 1.1, a: .001, d: .022, g: .55 }); puff(n, { f: 900, q: .7, a: .002, d: .09, g: .28, t: at() + .012 }); }, // 击掌
    swan: n => { const p = .92 + rnd() * .18; voice(n, { f0: 205 * p, slide: [[0, .88], [.3, 1.14], [1, .80]], dur: .34 + rnd() * .14, wob: [28, .10], formants: [[520, 690, 5, 1], [1380, 1500, 6, .4]], g: .22, t: at() }); }, // 疣鼻天鹅不叫唤，只低低哼一声
    duck: n => { const k = 2 + (rnd() * 3 | 0), p = .92 + rnd() * .2; for (let i = 0; i < k; i++) voice(n, { f0: 265 * p * (1 - i * .03), slide: [[0, 1.12], [.4, 1], [1, .76]], dur: .13 + rnd() * .05, wob: [44, .12], formants: [[1180, 1000, 5, 1], [2350, 2100, 6, .5]], g: .20 * (1 - i * .14), t: at() + i * (.19 + rnd() * .04) }); }, // 野鸭：嘎嘎嘎，一声比一声低
    gull: n => { const k = 1 + (rnd() * 2.6 | 0), p = .90 + rnd() * .22; for (let i = 0; i < k; i++) voice(n, { f0: (720 + i * 26) * p, slide: [[0, .74], [.20, 1.16], [.55, 1.08], [1, .66]], dur: .30 + rnd() * .14, wob: [21, .07], formants: [[1250, 1750, 4, 1], [2600, 2950, 6, .6]], g: .30, t: at() + i * (.40 + rnd() * .06) }); }, // 黑尾鸥：像猫叫，一声高起来再落下去
    crane: n => [0, .42, 1.05].forEach((q, i) => voice(n, { f0: 610 + i * 34, slide: [[0, .82], [.18, 1.10], [.7, 1.04], [1, .80]], dur: .34, wob: [27, .30], formants: [[900, 1250, 4, 1], [2100, 2500, 6, .5]], g: .40, t: at() + q + rnd() * .06 })), // 鹤鸣：清亮，带颤
    // 花火大会：尺玉的闷响带着山谷回声；上膛那一下；升空的哨音；金色余烬的噼啪；尼亚加拉的嘶嘶声
    cheer: n => { for (let i = 0; i < 7; i++) { const t = at() + rnd() * .5, f = 210 + rnd() * 190; voice(n, { f0: f, slide: [[0, .92], [.35, 1.22], [1, .86]], dur: 1.1 + rnd() * .9, wob: [5 + rnd() * 2, .10], formants: [[760, 900, 5, .8], [1180, 1320, 7, .5], [2600, 2700, 9, .12]], g: .05 + rnd() * .04, t }); } for (let i = 0; i < 34; i++) puff(n, { f: 1250 + rnd() * 1300, q: 1.3, a: .001, d: .022, g: .10 + rnd() * .12, t: at() + .7 + rnd() * 2.6 }); }, // 人群“哇——”一声，接着稀稀落落的掌声
    boomBig: n => { tone(n, { f: 66, f2: 27, a: .008, d: 1.5, g: 1.15 }); puff(n, { type: 'lowpass', f: 360, f2: 55, a: .004, d: 1.3, g: 1.35 }); puff(n, { f: 1500, f2: 500, q: .6, a: .002, d: .06, g: .32 }); for (const [t, g] of [[.42, .34], [.95, .20], [1.6, .10]]) puff(n, { type: 'lowpass', f: 190, f2: 60, a: .05, d: .7, g, t: at() + t }); },
    lift: n => { puff(n, { type: 'lowpass', f: 620, f2: 110, a: .003, d: .20, g: .95 }); tone(n, { f: 128, f2: 58, a: .003, d: .16, g: .55 }); },
    rise: n => { tone(n, { f: 1750, f2: 760, a: .25, d: 1.25, g: .10 }); puff(n, { f: 2600, f2: 1100, q: 3, a: .2, d: 1.2, g: .16 }); },
    crackle: n => { for (let i = 0; i < 30; i++) puff(n, { f: 2400 + rnd() * 3800, q: 1.6, a: .001, d: .018 + rnd() * .02, g: .10 + rnd() * .16, t: at() + rnd() ** .8 * 2.3 }); },
    sizzle: n => { puff(n, { f: 5200, f2: 4300, q: .5, a: .35, d: 1.3, g: .20 }); puff(n, { f: 2300, q: .7, a: .3, d: 1.2, g: .08 }); },
    boom: n => { tone(n, { f: 92, f2: 38, a: .006, d: .75, g: .95 }); puff(n, { type: 'lowpass', f: 420, f2: 90, a: .004, d: .7, g: 1.1 }); for (let i = 0; i < 16; i++) puff(n, { f: 2600 + rnd() * 2600, q: 1.4, a: .002, d: .03, g: .07, t: at() + .55 + rnd() * 1.1 }); }, // 花火：闷响，跟着一阵细碎的噼啪
    puddle: n => STEP.puddle(n),
    thunder: n => { const t = at(); puff(n, { type: 'lowpass', f: 900, f2: 120, a: .02, d: .5, g: .9, t }); for (const [q, d, g, f] of [[.12, 1.5, 1.3, 210], [.75, 1.9, 1.0, 150], [1.7, 2.4, .7, 110], [2.9, 2.6, .4, 90]]) { puff(n, { type: 'lowpass', f, f2: f * .5, a: .22 + rnd() * .2, d, g: g * (.8 + rnd() * .4), t: t + q }); tone(n, { f: 52 + rnd() * 14, f2: 30, a: .2, d, g: g * .22, t: t + q }); } }, // 雷：先一声裂响，再一路滚远
    shutter: n => { puff(n, { f: 3200, q: 1, a: .002, d: .028, g: .8 }); tone(n, { f: 320, f2: 210, a: .002, d: .03, g: .10 }); puff(n, { f: 2100, q: 1, a: .002, d: .04, g: .7, t: at() + .085 }); },
  };
  const FAR = { neigh: 110, hoof: 70, crane: 150, gull: 170, swan: 60, duck: 70, shiphorn: 900, gust: 90, bell: 160, baa: 46, bark: 60, whistle: 60 }, play = (id, pos, gain = 1, far = FAR[id]) => { if (!active()) return; const n = place(pos, gain, far); if (n) SFX[id]?.(n); };
  fx.on('sound', e => play(e.id, e.pos, e.gain ?? 1, e.far)); // far：多远还听得见，不写按 FAR
  fx.on('music', () => { if (active() && resting && nextBar - at() > 1) nextBar = at() + .6; }); // 剧情需要音乐进来的时候
  const SOUND = { pool: 'puddle', snow: 'snow', deck: 'hard', stone: 'hard', asphalt: 'hard', gravel: 'gravel', sand: 'path', dirt: 'path', soil: 'path', grass: 'grass' }, ground = p => STEP[SOUND[ctx.tracks?.surface(p.x, p.y, p.z, hero.deck)] || 'grass'];
  fx.on('step', e => { if (!active() || hero.wade > .02) return; const n = place(null, (e.run ? 1 : .66) * (.85 + rnd() * .3), 1, .05); if (n) ground(e.pos)(n); }); // 踩水的声音由入口页发 wade
  fx.on('land', e => { if (!active() || hero.state === 'swim' || hero.wade > .3) return; const n = place(null, clamp(e.v * .09, .25, 1), 1, .08); if (n) { puff(n, { type: 'lowpass', f: 420, f2: 120, a: .006, d: .17, g: 1 }); ground(e.pos)(n); } }); // 落进水里只听水花
  fx.on('flap', e => { if (!active() || at() - flapAt < .16) return; flapAt = at(); const n = place(null, .5 + .5 * (e.power ?? 1), 1, .08); if (n) { puff(n, { type: 'lowpass', f: 260, f2: 900, a: .07, d: .24, g: .8 }); puff(n, { f: 1500, f2: 2600, q: .5, a: .08, d: .16, g: .10 }); } });
  fx.on('takeoff', () => { if (resting && nextBar - at() > 2) { nextBar = at() + .7; part = 1; } if (!active()) return; const n = place(null, 1, 1, .3); if (n) { puff(n, { f: 500, f2: 2200, q: .6, a: .12, d: .5, g: .5 }); [0, 4, 7, 12].forEach((k, i) => ring(n, hz(74 + k), 1.2, .034, GLASS, at() + i * .07)); } }); // 正好没有音乐时，起飞就把曲子接上来

  // —— 鸟和夜里的叫声 ——：[起始秒, 起始频率, 结束频率, 时长, 音量]
  const notes = (n, l, t = at()) => l.forEach(([q, f, f2, d, g]) => tone(n, { f, f2, a: Math.min(.03, d * .3), hold: d * .35, d: d * .65, g: g * .11, t: t + q }));
  const BIRD = {
    tit: n => { const k = vary(), m = 2 + Math.floor(rnd() * 3); for (let i = 0; i < m; i++) notes(n, [[i * .34, 5000 * k, 4850 * k, .08, .7], [i * .34 + .13, 3750 * k, 3650 * k, .13, 1]]); },
    robin: n => { let t = 0; const m = 4 + Math.floor(rnd() * 5), k = vary(); for (let i = 0; i < m; i++) { const f = pick([2100, 2500, 2900, 3300, 3700]) * k, d = .06 + rnd() * .13; notes(n, [[t, f, f * (.82 + rnd() * .4), d, .6 + rnd() * .4]]); t += d + .03 + rnd() * .09; } },
    trill: n => { const k = vary(); for (let i = 0; i < 13; i++) notes(n, [[i * .058, (4300 - i * 70) * k, (3700 - i * 70) * k, .042, .35 + .5 * Math.sin(Math.PI * i / 12)]]); },
    warbler: n => { const k = .94 + rnd() * .12; tone(n, { f: 1650 * k, f2: 1665 * k, a: .5, hold: .18, d: .12, g: .07 }); notes(n, [[.86, 2350 * k, 3300 * k, .09, 1], [.97, 3300 * k, 2300 * k, .12, 1], [1.12, 2500 * k, 2050 * k, .17, .8]]); },
    cuckoo: n => { const k = .97 + rnd() * .06, m = 2 + Math.floor(rnd() * 2); for (let i = 0; i < m; i++) for (const [q, f] of [[0, 690], [.36, 555]]) { tone(n, { f: f * k, f2: f * k * .985, a: .03, hold: .10, d: .14, g: .15, t: at() + i * 1.35 + q }); tone(n, { f: 2 * f * k, a: .03, hold: .08, d: .10, g: .017, t: at() + i * 1.35 + q }); } },
    owl: n => { for (const [q, d] of [[0, .22], [.55, .12], [.78, .5]]) { tone(n, { f: 392, f2: 372, a: .05, hold: d * .5, d: d * .7, g: .20, t: at() + q }); tone(n, { f: 784, f2: 744, a: .05, hold: d * .4, d: d * .5, g: .03, t: at() + q }); } },
    frog: n => { const m = 2 + Math.floor(rnd() * 3); for (let i = 0; i < m; i++) voice(n, { f0: 150, slide: [[0, .85], [.5, 1.1], [1, 1]], dur: .17, wob: [38, .5], formants: [[420, 620, 5, .9], [1250, 1450, 6, .6]], g: .34, t: at() + i * .30 + rnd() * .03 }); },
  };
  const call = as => { const who = as || pick(CALLS[mood.id].who); if (who === 'frog' && here.water > (as ? 40 : 14)) return; const far = who === 'cuckoo' || who === 'owl', a = rnd() * TAU, d = far ? 32 + rnd() * 14 : 9 + rnd() * 26, n = place({ x: hero.pos.x + Math.cos(a) * d, y: hero.pos.y + Math.sin(a) * d, z: hero.pos.z + (who === 'frog' ? 0 : 6) }, 1, far ? 95 : 62, .3); if (n) BIRD[who](n); };

  // —— 弹琴 ——
  const key = (n, t, v, len = 2) => { const i = clamp(Math.round((n - KEY0) / 3), 0, KEYS - 1), s = ac.createBufferSource(), lp = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = keys[i]; s.playbackRate.value = 2 ** ((n - KEY0 - i * 3) / 12); lp.type = 'lowpass'; lp.Q.value = -2; lp.frequency.value = (900 + 4800 * v) * (song.bright || 1); g.gain.setValueAtTime(v ** 1.4, t); g.gain.setTargetAtTime(0, t + len, .17); s.connect(lp).connect(g).connect(music); s.start(t); s.stop(t + len + 1.2); };
  const pad = (n, t, v, len) => { const g = ac.createGain(), lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = -2; lp.frequency.value = 820; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + len * .45); g.gain.setValueAtTime(v, t + len * .8); g.gain.linearRampToValueAtTime(0, t + len * 1.35); lp.connect(g).connect(music); for (const d of [-6, 5]) { const o = ac.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(n); o.detune.value = d; o.connect(lp); o.start(t); o.stop(t + len * 1.4); } };
  let song = SONGS.day, part = 0, bar = 0, nextBar = 0, resting = true, hand = [57, 61, 64], foot = 50;
  // 中间声部：每个和弦音放到离上一个和弦最近的位置，手不乱跳；与旋律差半音的那个音让开
  const voicing = (c, tune) => { let best = null, cost = 1e9; for (let lo = 52; lo < 58; lo++) { const v = c.tones.map(p => lo + ((p - lo) % 12 + 12) % 12).sort((a, b) => a - b), k = v.reduce((s, n, i) => s + Math.abs(n - hand[i]), 0); if (k < cost) { cost = k; best = v; } } hand = best; return best.filter(n => !tune.some(m => m.l >= 1 && ((m.n - n) % 12 === 1 || Math.abs(m.n - n) < 3))); };
  const writeBar = t => {
    const s = song, p = s.list[part], q = 60 / s.bpm, B = s.beats, soar = hero.state === 'fly', last = part === s.list.length - 1;
    if (part >= s.list.length) { [s.end.bass, ...s.end.tones.map(k => 55 + ((k - 55) % 12 + 12) % 12).sort((a, b) => a - b), s.end.bass + 36].forEach((n, i) => key(n, t + i * .13, .36 - i * .02, 5)); part = bar = 0; foot = 50; resting = true; return (soar ? 9 : 24) + rnd() * (soar ? 8 : 22); } // 曲终滚一个和弦，然后留一段只有风和鸟的时间
    resting = false; const c = p.chords[bar], tune = p.tune ? p.tune8[bar] : [], arc = Math.sin(Math.PI * (bar % 8 + 1) / 9), v = voicing(c, tune), late = () => t + rnd() * .014, len = B * q; // arc：一句中间稍强，句尾收
    foot = c.bass < 40 && foot - c.bass > 6 ? c.bass + 12 : c.bass; key(foot, t, .38 + .06 * arc, len * 1.02); if (soar) key(foot + 12, t, .20, len); // 低音就近走，下行线不断开
    if (soar) { const run = [v[0], v[1] ?? v[0] + 12, v[2] ?? v[0] + 12, v[0] + 12, v[2] ?? v[0], v[1] ?? v[0]]; for (let i = 1; i < B * 2; i++) key(run[(i - 1) % run.length], late() + i * q / 2, .19 + .05 * arc, q * 1.4); }
    else for (let b = 1; b < B; b++) { if (B === 4 && b === 2) continue; v.forEach((n, i) => key(n, late() + b * q + i * (b === 1 ? .018 : .006), (b === 1 ? .23 : .18) + .04 * arc, q * (B - b) * .95)); }
    if (soar || part >= 2) v.forEach(n => pad(n, t, soar ? .020 : .011, len));
    for (const m of tune) { key(m.n, late() + m.b * q, .50 + .13 * arc + (m.b === 0 ? .04 : 0), m.l * q * 1.12); if ((soar || last) && m.l >= 1) { const low = c.tones.map(k => m.n - 3 - (((m.n - 3 - k) % 12) + 12) % 12).sort((a, b) => b - a)[0]; if (m.n - low < 10) key(low, late() + m.b * q, .24, m.l * q); } } // 末段和飞行时旋律下面多一个和声音
    const slow = last && bar >= p.bars - 2 ? 1.12 : bar % 8 === 7 ? 1.05 : 1; if (++bar >= p.bars) { bar = 0; part++; } return len * slow;
  };

  const trees = [...site.cherries];
  return {
    start() { wanted = true; if (!ac) try { boot(); } catch (e) { console.warn('声音没有启动：', e); ac = null; return; } nextBar = at() + 4; awake(); }, mute(v) { muted = v; awake(); }, level(all, song) { loud = all; share = song; awake(); }, // 设置页里的总音量、音乐
    get running() { return !!ac && ac.state === 'running'; }, get context() { return ac; }, get mix() { return ac && active() ? { ac, out } : null; }, // mix：自己发声的模块（发动机、胎噪）接到总音量上
     get voices() { return live.length; },
    update(dt) {
      if (!ac || ac.state !== 'running') return; const t = at(), p = hero.pos, d = wind.dir.value, a = p.x * d.x + p.y * d.y, c = p.y * d.x - p.x * d.y, w = wind.time.value, fly = hero.state === 'fly', sp = fly ? Math.hypot(hero.speed, hero.vz) : hero.speed;
      const gust = .5 + .5 * Math.sin(a * .045 - w * .9 + Math.sin(c * .031 + w * .13) * 1.7 + Math.sin(a * .011 + c * .017) * 2.3); // 与 wind.js 的 wbGust 同一式：看见草浪过来的那一刻，风声也到
      for (let i = live.length - 1; i >= 0; i--) if (live[i].until < t) { live[i].p.disconnect(); live[i].s.disconnect(); live.splice(i, 1); }
      if ((probeAt -= dt) < 0) { probeAt = .4; let r0 = 99, n = 0; for (let r = 0; r <= 40 && r0 > 90; r += 5) for (let k = 0; k < 8; k++) if (terrain.water(p.x + Math.cos(k * .785) * r, p.y + Math.sin(k * .785) * r) > terrain.NONE + 1) { r0 = r; break; } if (r0 < 90) for (let k = 0; k < 12; k++) if (terrain.water(p.x + Math.cos(k * .5236) * 24, p.y + Math.sin(k * .5236) * 24) > terrain.NONE + 1) n++; here.water = r0; here.open = clamp((n - 3) / 5, 0, 1); here.trees = trees.reduce((m, q) => Math.max(m, 1 - Math.hypot(q.x - p.x, q.y - p.y) / 16), 0); }
      const set = (q, v, k = .25) => q.setTargetAtTime(v, t, k), height = clamp(hero.clearance / 60, 0, 1), low = 1 - height, night = light.wbNight.value;
      set(amb.low.g, (ctx.body?.gale.k || 0) * .075 + .038 + gust * .046 + height * .05 + sp * .0032); set(amb.low.f, 260 + gust * 180 + sp * 14); set(amb.high.g, (ctx.body?.gale.k || 0) * .055 + .018 + gust * .052 + height * .022); set(amb.high.f, 620 + gust * 620); set(amb.leaf.g, low * (.008 + gust * .026 + here.trees * (.012 + gust * .045))); set(amb.air.g, fly ? clamp((sp - 4) * .0085, 0, .2) : 0, .12); set(amb.air.f, 380 + sp * 48, .12);
      const river = clamp(1 - Math.hypot(here.water, hero.clearance) / 42, 0, 1) ** 1.8, wave = (.5 + .5 * Math.sin(t * 1.15 + Math.sin(t * .37) * 1.4)) ** 2; set(amb.river.g, river * (.10 - .05 * here.open)); set(amb.foam.g, river * (.030 - .012 * here.open + here.open * wave * .035)); set(amb.lap.g, river * here.open * (.05 + .14 * wave)); set(amb.brook.g, river * (.34 - .20 * here.open)); // 窄溪是水泡声，开阔水面是一下一下拍岸
      { // 雨声：露天是一片沙沙声；撑着伞、站在檐下多一层打在头顶的闷响；进了屋只剩隔着墙的低声
        const y = light.wbRain.value.y, pour = y * low * low, inn = !!ctx.parts.indoor?.now || hero.cockpit, lee = inn || y > .02 && !ctx.weather.open(p.x, p.y, p.z + .4); set(amb.rain.g, pour * (inn ? .22 : .62)); set(amb.rain.f, inn ? 900 : lee ? 5200 : 14000); set(amb.hiss.g, pour * (inn ? .004 : .034)); set(amb.drum.g, y * (hero.shade ? .60 : inn ? .26 : lee ? .42 : 0));
        const g = Math.max(0, wind.power.value - 1); set(amb.howl.g, g * gust * gust * (inn ? .05 : .11)); set(amb.howl.f, 560 + 620 * gust + 60 * Math.sin(w * 2.3)); if (g > .02) { const q = inn ? .35 : 1; amb.low.g.setTargetAtTime(.038 + gust * .046 + height * .05 + sp * .0032 + g * q * (.05 + .10 * gust), t, .25); amb.high.g.setTargetAtTime((.018 + gust * .052 + height * .022 + g * .07 * gust) * q, t, .25); amb.leaf.g.setTargetAtTime(low * q * (.008 + gust * .026 + here.trees * (.012 + gust * .045) + g * .045 * gust), t, .25); } }
      { const e = hero.engine || 0; set(amb.engine.g, e ? .16 + e * .22 * (hero.load || .4) : 0, .10); set(amb.engine.f, 70 + e * 240, .08); } // 发动机：转速越高声音越亮
      set(lid.frequency, hero.state === 'dive' ? 760 : 20000, .08); // 潜到水下，外面的声音都闷住
      const Y = light.wbYear.value; set(amb.insects.g, low * low * clamp((night - .1) / .7, 0, 1) * .27 * (Y.x * .7 + Y.y + Y.z * 1.2) * (1 - .8 * light.wbRain.value.y), .8); set(amb.cicadas.g, low * low * (1 - clamp(night / .4, 0, 1)) * Y.y * (.30 + .35 * here.trees) * (1 - light.wbSnow.value.y) * (1 - light.wbRain.value.y), 1.2); /* 蝉只在夏天的白天叫，虫夏秋的夜里最响，冬天都没有 */ set(music.gain, (fly ? SOAR : QUIET) * (ctx.swell || 1) * share, 1.5); // swell：剧情高潮时音乐往上推
      if (hero.state === 'swim' && sp > .4 && t - strokeAt > 1.05) { strokeAt = t; play('wade', null, .55); }
      if ((birdAt -= dt) < 0) { const g = CALLS[mood.id].gap; const wet = light.wbRain.value.y > .4 && light.wbYear.value.w < .5; birdAt = (g[0] + rnd() * g[1]) * (1 + 1.6 * light.wbYear.value.w + .8 * Math.max(0, wind.power.value - 1) + (wet ? .8 : 0)); if (height < .7) call(wet && rnd() < .8 ? 'frog' : null); }
      const want = SONGS[mood.id]; if (song !== want && (resting || bar % 4 === 0)) { nextBar = resting ? t + 5 : nextBar + 1.5; song = want; part = bar = 0; resting = true; } // 换时段：弹完手上这半句，歇一口气，再起新曲
      if (t > nextBar - .35) { if (nextBar < t) nextBar = t + .1; nextBar += writeBar(nextBar); }
    },
    render: null, SFX: Object.keys(SFX), play,
  };
}
