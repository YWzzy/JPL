// 打 Windows 包：在 macOS、Linux、Windows 上都能跑，要 Node 22 以上和 Python 3。
//   npm install           第一次，装打包工具
//   （网页包和 Windows 包一起打，用 python3 ../网页预览/pack_release.py --all，会自己找 Node、装打包工具）
//   npm run build         产物在 ../发布/：免安装的 zip 和安装程序，安装程序要压五六分钟。加 -- --dir 只出程序目录，不压缩（build/win/）；加 -- --game=目录 用现成的一份游戏文件，不重新挑
// 游戏文件由 ../网页预览/pack_release.py --copy 挑出来，和网页版是同一份，这里不改。
import { packager } from '@electron/packager';
import { execFile } from 'node:child_process'; import { promisify } from 'node:util';
import { createHash } from 'node:crypto'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const run = promisify(execFile), HERE = import.meta.dirname, at = (...p) => path.join(HERE, ...p), BUILD = at('build'), OUT = at('..', '发布'), pkg = JSON.parse(fs.readFileSync(at('package.json'), 'utf8')), ver = pkg.version, electron = pkg.devDependencies.electron, NAME = `风过青湾_Windows_${ver}`;
const say = t => console.log(`${(process.uptime()).toFixed(0).padStart(4)} 秒  ${t}`), BIG = { maxBuffer: 1 << 26 };

// 1. 凑出程序：外壳 + 游戏文件
fs.rmSync(BUILD, { recursive: true, force: true }); const app = path.join(BUILD, 'app'); fs.mkdirSync(app, { recursive: true });
const ready = process.argv.find(a => a.startsWith('--game='))?.slice(7); if (ready) fs.cpSync(ready, path.join(app, 'game'), { recursive: true }); else say((await run('python3', [at('..', '网页预览', 'pack_release.py'), '--copy', path.join(app, 'game')], BIG)).stdout.trim());
for (const f of ['main.js', 'preload.js']) fs.copyFileSync(at(f), path.join(app, f));
const { devDependencies, scripts, ...slim } = pkg; fs.writeFileSync(path.join(app, 'package.json'), JSON.stringify(slim, null, 2));

// 2. 套上 Electron。本机缓存里有同版本、校验和对得上的就直接用，没有就由 packager 下载
const zip = `electron-v${electron}-win32-x64.zip`, cache = path.join(os.homedir(), 'Library/Caches/electron'), sums = JSON.parse(fs.readFileSync(at('node_modules/electron/checksums.json'), 'utf8')), kept = path.join(cache, zip), good = fs.existsSync(kept) && createHash('sha256').update(fs.readFileSync(kept)).digest('hex') === sums[zip];
const [made] = await packager({ dir: app, out: BUILD, platform: 'win32', arch: 'x64', name: 'WindBay', executableName: 'WindBay', electronVersion: electron, ...(good ? { electronZipDir: cache } : {}), asar: true, prune: false, overwrite: true, quiet: true, icon: at('icon.ico'), appVersion: ver, appCopyright: '风过青湾', win32metadata: { CompanyName: '风过青湾', FileDescription: '风过青湾', ProductName: '风过青湾', InternalName: 'WindBay', OriginalFilename: 'WindBay.exe' } });
const win = path.join(BUILD, 'win', '风过青湾'); fs.mkdirSync(path.dirname(win), { recursive: true }); fs.renameSync(made, win);
for (const f of fs.readdirSync(path.join(win, 'locales'))) if (!/^(en-US|de|zh-CN|zh-TW)\.pak$/.test(f)) fs.rmSync(path.join(win, 'locales', f)); // 只留系统对话框用得到的几种语言
fs.writeFileSync(path.join(win, '使用说明.txt'), '\ufeff' + fs.readFileSync(at('使用说明.txt'), 'utf8').replace(/\r?\n/g, '\r\n')); fs.copyFileSync(at('兼容启动.bat'), path.join(win, '兼容启动.bat'));
const all = fs.readdirSync(win, { recursive: true, withFileTypes: true }), files = all.filter(e => e.isFile()).map(e => path.relative(win, path.join(e.parentPath, e.name))), dirs = all.filter(e => e.isDirectory()).map(e => path.relative(win, path.join(e.parentPath, e.name))).sort((a, b) => b.length - a.length), size = files.reduce((s, f) => s + fs.statSync(path.join(win, f)).size, 0);
say(`程序目录 ${files.length} 个文件，${(size / 1e6).toFixed(0)} MB：${win}`); if (process.argv.includes('--dir')) process.exit(0);

// 3. 免安装的 zip 和安装程序，两样同时压。zip 用 Python 写，中文文件名带 UTF-8 标记，Windows 解开不乱码
fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, '.gitignore'), '*\n'); const zipTo = path.join(BUILD, NAME + '.zip'), exeTo = path.join(BUILD, NAME + '_安装程序.exe'); // 先在 build/ 里打，两样都好了再换上去：中途停掉，发布/ 里还是上一次的好包
const zipping = run('python3', ['-c', `import sys, zipfile; from pathlib import Path
src, out = Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in sorted(src.rglob('*')):
        if p.is_file(): z.write(p, (src.name / p.relative_to(src)).as_posix())`, win, zipTo], BIG).then(() => say(`免安装版压好，${(fs.statSync(zipTo).size / 1e6).toFixed(0)} MB`));
const nsis = process.env.NSISDIR || path.join(os.homedir(), 'Library/Caches/electron-builder/nsis/nsis-3.0.4.1'), make = process.env.MAKENSIS || path.join(nsis, 'mac/makensis');
const setup = async () => {
  if (!fs.existsSync(make)) return say('没有找到 makensis，跳过安装程序（装 NSIS 3 后用环境变量 MAKENSIS、NSISDIR 指过去）');
  const list = path.join(BUILD, 'remove.nsh'), w = p => p.replaceAll('/', '\\'); fs.writeFileSync(list, [...files.map(f => `Delete "$INSTDIR\\${w(f)}"`), ...dirs.map(d => `RMDir "$INSTDIR\\${w(d)}"`)].join('\n') + '\n');
  const nsi = path.join(BUILD, 'installer.nsi'); fs.copyFileSync(at('installer.nsi'), nsi);
  await run(make, ['-V2', '-INPUTCHARSET', 'UTF8', `-DSRC=${win}`, `-DOUT=${exeTo}`, `-DVER=${ver}`, `-DICON=${at('icon.ico')}`, `-DLIST=${list}`, `-DSIZE=${Math.round(size / 1024)}`, nsi], { ...BIG, env: { ...process.env, NSISDIR: nsis, LANG: 'en_US.UTF-8', LC_ALL: 'en_US.UTF-8' } }); say(`安装版压好，${(fs.statSync(exeTo).size / 1e6).toFixed(0)} MB`);
};
await Promise.all([zipping, setup()]);
for (const f of [zipTo, exeTo]) if (fs.existsSync(f)) { const to = path.join(OUT, path.basename(f)); fs.renameSync(f, to); say(to); }
