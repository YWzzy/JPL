"""把漫游页打成可以直接上传到静态资源平台的包（只用标准库，不联网）。

    python3 pack_release.py --all                   # 一条命令全打：网页包、Windows 免安装版、Windows 安装程序，约六分钟
    python3 pack_release.py                         # 只打网页包。页面和资源放在同一个地方
    python3 pack_release.py --base https://域名/目录/  # 页面在别处，资源从这个地址取（资源那边要允许跨域）
    python3 pack_release.py --copy 目录            # 不压缩不改名，只把用得到的文件原样抄一份（../Windows版/build.mjs 用）

产物在 ../发布/：windbay-roam/ 是要上传的内容，windbay-roam.zip 是同一份的压缩包。
  index.html      入口。每次发布都会变，不要长期缓存
  v-<内容哈希>/   代码和资源。内容一变目录名就变，可以永久缓存，旧版本也不会和新版本混在一起
几何数据（.bin）在包里压缩成 .gz、超过 PART 的拆成几段：有的静态资源平台不放行 .bin，单文件上限也小（常见 2 MB 或 5 MB）。
"""
from pathlib import Path
import argparse, gzip, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile
HERE = Path(__file__).resolve().parent; ROOT = HERE / 'public'; OUT = HERE.parent / '发布'; NAME = 'windbay-roam'; WIN = HERE.parent / 'Windows版'; ENTRY = 'roam.html'; PART = 1_900_000
# 名字出现在共用代码里、但漫游页不会去取的图（只有飞行页用）
UNUSED = re.compile(r'paint/(CARD_(?!Flowers)\w+|TEX_Bark)\.png$|TEX_M4_StageGrass_brk\.jpg$')
# 不该公开的内容：本机路径、本机地址、内部域名
PRIVATE = re.compile(rb'/Users/|/home/|file://|localhost|127\.0\.0\.1|ctrip', re.I)

def code_files():
    """从入口页出发，凡是写着的相对路径（import、src、fetch……）都跟过去，找出全部代码文件。"""
    todo, seen = [ENTRY], []
    while todo:
        f = todo.pop()
        if f in seen: continue
        seen.append(f); text = (ROOT / f).read_text('utf8')
        refs = re.findall(r'''['"](\.\.?/[\w./-]+\.(?:js|css|json))['"]''', text)
        todo += [((ROOT / f).parent / r).resolve().relative_to(ROOT).as_posix() for r in refs]
    return sorted(seen)

def assets(code):
    """从代码里提到的名字出发，清单（.json）里再提到的接着找；够不着的不带，别的页面的资源不会混进来。
    贴图在清单里只写名字，不带 _col/_brk 和扩展名。代码里拼出来的名字，如 loadPack(s.id + '_far')，按“提到过的名字 + 这个后缀”认。"""
    swap = set(re.findall(r"(TEX_\w+): \['TEX_", (ROOT / 'roam/pack.js').read_text('utf8'))) # pack.js 的 SURF：清单里写着旧贴图名，载入时换成了新的，旧图不用带
    if used := [n for n in swap for f in code if f != 'roam/pack.js' and re.search(rf"['\"]{n}", (ROOT / f).read_text('utf8'))]: sys.exit(f'pack.js 的 SURF 换掉了这些贴图，可别处的代码还在直接用：{used}')
    left = [p for p in sorted((ROOT / 'assets').rglob('*')) if p.is_file() and not p.name.startswith('.') and not UNUSED.search(p.as_posix()) and re.sub(r'(_col|_brk)?\.\w+$', '', p.name) not in swap]
    text, found = '\n'.join((ROOT / f).read_text('utf8') for f in code), []
    tails = [t for t in set(re.findall(r"""loadPack\([^()]*\+ *['"](\w+)['"]\)""", text))]; quoted = lambda n, t: re.search(rf"""[\'"/]{re.escape(n)}[\'"]""", t)
    said = lambda p, t: p.name in t or quoted(re.sub(r'(_col|_brk)?\.\w+$', '', p.name), t) or any(p.stem.endswith(e) and quoted(p.stem[:-len(e)], t) for e in tails)
    while hit := [p for p in left if said(p, text)]:
        found += hit; left = [p for p in left if p not in hit]; text = '\n'.join(p.read_text('utf8') for p in hit if p.suffix == '.json')
    return sorted(p.relative_to(ROOT).as_posix() for p in found)

def exact(f):
    """macOS 不分大小写，线上服务器分：逐级核对文件名和磁盘上一模一样。"""
    d = ROOT
    for part in f.split('/'):
        if part not in {p.name for p in d.iterdir()}: sys.exit(f'文件名大小写对不上：{f}')
        d /= part

def pack_bin(f, b):
    """一份二进制 → {文件名: 内容}。先拆原始数据再分别压缩，每段都是完整的 gzip，单独解开也对。"""
    n = 1
    while True:
        step = -(-len(b) // n); parts = [b[i:i + step] for i in range(0, len(b), step)]; packed = [gzip.compress(p, 9, mtime=0) for p in parts]
        if max(map(len, packed)) <= PART: break
        n += 1
    if any(p[:2] == b'\x1f\x8b' for p in parts): sys.exit(f'{f} 有一段原样就以 gzip 文件头开始，会被 bin.js 误解压')
    return {f'{f[:-4]}{f".{i + 1}" if n > 1 else ""}.gz': p for i, p in enumerate(packed)}

def node_env():
    """打 Windows 包要 Node 22 以上。命令行里的那个不够新，就到 nvm、Homebrew 里找最新的；返回把它排在最前面的环境变量。"""
    home, seen = Path.home(), []
    for p in [shutil.which('node'), *(home / '.nvm/versions/node').glob('*/bin/node'), '/opt/homebrew/bin/node', '/usr/local/bin/node']:
        if not p or not Path(p).exists(): continue
        try: v = subprocess.run([str(p), '-v'], capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.TimeoutExpired): continue
        if m := re.match(r'v(\d+)\.(\d+)\.(\d+)', v): seen.append((tuple(map(int, m.groups())), Path(p).parent))
    ok = [s for s in seen if s[0][0] >= 22]
    if not ok: sys.exit('打 Windows 包要 Node 22 以上，这台电脑上没找到。装好再跑一次（用 nvm 的话：nvm install 22）。网页包已经打好了。')
    v, where = seen[0] if seen[0] in ok else max(ok); print(f'用 Node {".".join(map(str, v))}（{where}）', flush=True)
    return os.environ | {'PATH': f'{where}{os.pathsep}{os.environ.get("PATH", "")}'}

def windows(files):
    """同一份游戏文件交给 ../Windows版/build.mjs，打出免安装版和安装程序，再核对一遍。"""
    env, pkg = node_env(), json.loads((WIN / 'package.json').read_text('utf8')); have = lambda n: json.loads(p.read_text('utf8'))['version'] if (p := WIN / 'node_modules' / n / 'package.json').exists() else None
    if any(have(n) != v for n, v in pkg['devDependencies'].items()):
        print('先装打包工具（只有第一次，要联网）……', flush=True)
        if subprocess.run([shutil.which('npm', path=env['PATH']), 'install', '--no-audit', '--no-fund'], cwd=WIN, env=env).returncode: sys.exit('打包工具没装上，看上面的报错。网页包已经打好了。')
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix='windbay-') as tmp:
        for f, b in files.items(): p = Path(tmp) / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        print('打 Windows 包，安装程序要压五六分钟……', flush=True)
        if subprocess.run([shutil.which('node', path=env['PATH']), 'build.mjs', f'--game={tmp}'], cwd=WIN, env=env).returncode: sys.exit('Windows 包没打成，看上面的报错。网页包已经打好了，发布/ 里的 Windows 包还是上一次的。')
    made = [OUT / f'风过青湾_Windows_{pkg["version"]}{t}' for t in ('.zip', '_安装程序.exe')]; old = [p.name for p in made if not p.exists() or p.stat().st_mtime < t0]
    if old: sys.exit(f'没有打出来：{"、".join(old)}')
    with zipfile.ZipFile(made[0]) as z:
        if bad := z.testzip(): sys.exit(f'{made[0].name} 是坏的：{bad}')
    return made

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--base', default='', help='资源的完整网址前缀；不填就是和页面放在一起'); ap.add_argument('--copy', type=Path, help='只把用得到的文件原样抄到这个空目录'); ap.add_argument('--all', action='store_true', help='网页包和 Windows 包一起打')
    args = ap.parse_args(); sys.stdout.reconfigure(line_buffering=True); base = args.base; base = base.rstrip('/') + '/' if base else './'
    if base != './' and not re.match(r'https://[^\s"<>]+/$', base): sys.exit('--base 要写完整的 https 网址，例如 https://域名/目录/')
    code = code_files(); names = [f for f in code if f != ENTRY] + assets(code) + ['vendor/THREE-LICENSE.txt']
    data, bins, raw, plain = {}, {}, 0, {}
    for f in names:
        exact(f); b = plain[f] = (ROOT / f).read_bytes(); raw += len(b)
        if not f.startswith('vendor/') and (m := PRIVATE.search(b)): sys.exit(f'{f} 里有不该公开的内容：{m[0].decode()}')
        if args.copy: data[f] = b
        elif f.endswith('.bin'): bins[f] = pack_bin(f, b)
        else: data[f] = b
    if args.copy:
        if args.copy.exists() and any(args.copy.iterdir()): sys.exit(f'{args.copy} 不是空的')
        for f, b in (data | {ENTRY: (ROOT / ENTRY).read_bytes()}).items(): p = args.copy / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        return print(f'{len(data) + 1} 个文件，{raw / 1e6:.1f} MB → {args.copy}')
    # 代码和清单里写着的 "xxx.bin" 换成包里的文件名；拆了段的换成数组
    for f, parts in bins.items():
        old = f.rsplit('/', 1)[-1]; new = [p.rsplit('/', 1)[-1] for p in parts]; hits = 0
        for g in [g for g in data if g.endswith(('.js', '.json')) and not g.startswith('vendor/')]:
            text, k = re.subn(rf'''(["']){re.escape(old)}\1''', lambda m: json.dumps(new if len(new) > 1 else new[0]), data[g].decode()); hits += k
            if k: data[g] = text.encode()
        if hits != 1: sys.exit(f'{old} 应当正好被引用一次，实际 {hits} 次')
        data |= parts
    h = hashlib.sha256()
    for f in sorted(data): h.update(f.encode() + b'\0' + hashlib.sha256(data[f]).digest())
    ver = 'v-' + h.hexdigest()[:10]
    page = re.sub(r'''(["'])\./(?=[\w-]+/)''', lambda m: m[1] + base + ver + '/', (ROOT / ENTRY).read_text('utf8'))
    size = sum(map(len, data.values())); page = page.replace('<html ', f'<html data-bytes="{size}" ', 1)
    out = OUT / NAME
    if out.exists(): shutil.rmtree(out)
    for f, b in data.items(): p = out / ver / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
    (out / 'index.html').write_text(page, 'utf8'); (OUT / '.gitignore').write_text('*\n')
    with zipfile.ZipFile(OUT / (NAME + '.zip'), 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file(): z.write(p, p.relative_to(out).as_posix())
    big = max(data, key=lambda f: len(data[f]))
    print(f'{ver}：{len(data) + 1} 个文件，{size / 1e6:.1f} MB（原样 {raw / 1e6:.1f} MB），最大单个文件 {big} {len(data[big]) / 1e6:.1f} MB\n超过 2 MB 的（有的平台单文件上限就是这么多）：{", ".join(f for f in data if len(data[f]) > 2e6 and not f.endswith((".js", ".jpg"))) or "无"}\n目录 {out}\n压缩包 {OUT / (NAME + ".zip")} {(OUT / (NAME + ".zip")).stat().st_size / 1e6:.1f} MB')

    if args.all:
        made = [out, OUT / (NAME + '.zip'), *windows(plain | {ENTRY: (ROOT / ENTRY).read_bytes()})]
        print('\n全部打好：'); [print(f'  {p.stat().st_size / 1e6:6.0f} MB  {p}' if p.is_file() else f'  {"目录":>7}    {p}') for p in made]

if __name__ == '__main__': main()
