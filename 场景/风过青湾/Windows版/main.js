// 风过青湾的 Windows 外壳：开一个窗口，把打在包里的漫游页放进去。游戏本身全在 game/，这里只管窗口、文件和系统的事。
// 不联网：页面只能取包里的文件，其余地址一律不放行。
const { app, BrowserWindow, Menu, ipcMain, powerSaveBlocker, protocol, screen } = require('electron');
const fs = require('node:fs'), path = require('node:path');

const ROOT = path.join(__dirname, 'game'), HOME = 'windbay://game/roam.html';
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.txt': 'text/plain; charset=utf-8' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' data: blob:; media-src 'self' blob:; worker-src 'self' blob:; font-src 'self' data:; base-uri 'none'; form-action 'none'";

// 存档（六封信的进度、设置、出生地）跟着用户走，换新版本不丢
app.setPath('userData', path.join(app.getPath('appData'), 'WindBay'));
app.setAppUserModelId('windbay.game');
// 双显卡的笔记本用独立显卡；旧驱动在黑名单里也照样用显卡画，不退回纯 CPU
app.commandLine.appendSwitch('force_high_performance_gpu'); app.commandLine.appendSwitch('ignore-gpu-blocklist');
protocol.registerSchemesAsPrivileged([{ scheme: 'windbay', privileges: { standard: true, secure: true, supportFetchAPI: true, codeCache: true } }]);

const KEEP = path.join(app.getPath('userData'), 'window.json');
const load = () => { try { return JSON.parse(fs.readFileSync(KEEP, 'utf8')); } catch { return {}; } };
const save = o => { try { fs.mkdirSync(path.dirname(KEEP), { recursive: true }); fs.writeFileSync(KEEP, JSON.stringify(o)); } catch { /* 存不了就下次重新来 */ } };

// 只给 game/ 里面的文件：归一化以后还在目录里才读
async function serve(request) {
  let file; try { const u = new URL(request.url); if (u.host !== 'game') throw 0; file = path.join(ROOT, path.normalize(decodeURIComponent(u.pathname))); } catch { return new Response(null, { status: 404 }); }
  const type = TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream';
  if (!file.startsWith(ROOT + path.sep) || file.includes('\0')) return new Response(null, { status: 403 });
  try { const body = await fs.promises.readFile(file); return new Response(body, { headers: { 'Content-Type': type, 'Content-Length': String(body.length), 'Content-Security-Policy': CSP, 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-cache' } }); } catch { return new Response(null, { status: 404 }); }
}

let win = null;
function open() {
  const kept = load(), area = screen.getPrimaryDisplay().workAreaSize, fits = kept.bounds && screen.getAllDisplays().some(d => kept.bounds.x < d.bounds.x + d.bounds.width - 80 && kept.bounds.x + kept.bounds.width > d.bounds.x + 80 && kept.bounds.y >= d.bounds.y - 10 && kept.bounds.y < d.bounds.y + d.bounds.height - 80);
  win = new BrowserWindow({
    ...(fits ? kept.bounds : { width: Math.min(1600, area.width), height: Math.min(900, area.height) }), minWidth: 800, minHeight: 500, fullscreen: kept.full !== false, show: false, backgroundColor: '#8fc4dc', title: '风过青湾', autoHideMenuBar: true,
    // 只用手柄时没有点击和按键，浏览器默认不让出声，这里放开
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false, autoplayPolicy: 'no-user-gesture-required', spellcheck: false },
  });
  const page = win.webContents, tell = () => page.send('full', win.isFullScreen());
  win.once('ready-to-show', () => win.show());
  win.on('enter-full-screen', tell); win.on('leave-full-screen', tell); page.on('did-finish-load', tell);
  win.on('close', () => save({ full: win.isFullScreen(), bounds: win.getNormalBounds() })); win.on('closed', () => { win = null; });
  // F11、Alt+Enter 切换全屏，F5 重新载入；其余按键全交给游戏
  page.on('before-input-event', (e, k) => {
    if (k.type !== 'keyDown' || k.isAutoRepeat) return;
    if (k.key === 'F11' || (k.key === 'Enter' && k.alt)) { e.preventDefault(); win.setFullScreen(!win.isFullScreen()); } else if (k.key === 'F5') { e.preventDefault(); page.reload(); }
  });
  page.on('will-navigate', (e, url) => { if (url !== HOME) e.preventDefault(); }); page.setWindowOpenHandler(() => ({ action: 'deny' }));
  // 驱动重置、显存不够时画面进程会没掉：自己重开一次，进度都在存档里
  let died = 0; page.on('render-process-gone', (_, d) => { if (d.reason !== 'clean-exit' && Date.now() - died > 60000) { died = Date.now(); page.reload(); } });
  page.session.setPermissionRequestHandler((_, what, done) => done(what === 'pointerLock' || what === 'fullscreen'));
  // 拍的照片直接存进“图片”，不弹窗：用手柄时点不了保存对话框
  page.session.on('will-download', (_, item) => {
    const dir = path.join(app.getPath('pictures'), '风过青湾'), name = path.basename(item.getFilename()).replace(/[<>:"/\\|?*]/g, '-');
    try { fs.mkdirSync(dir, { recursive: true }); } catch { /* 建不了目录，下面存的时候会报失败 */ }
    item.setSavePath(path.join(dir, name)); item.once('done', (__, state) => win?.webContents.send('photo', state === 'completed'));
  });
  win.loadURL(HOME);
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => { if (!win) return; if (win.isMinimized()) win.restore(); win.focus(); });
  ipcMain.on('quit', () => win?.close()); ipcMain.on('fullscreen', () => win?.setFullScreen(!win.isFullScreen()));
  // 手柄的动静系统不当作“有人在用”：窗口在前面时别让屏幕自己熄掉
  let awake = null; const stay = on => { if (on && awake === null) awake = powerSaveBlocker.start('prevent-display-sleep'); else if (!on && awake !== null) { powerSaveBlocker.stop(awake); awake = null; } };
  app.on('browser-window-focus', () => stay(true)); app.on('browser-window-blur', () => stay(false));
  app.on('window-all-closed', () => app.quit());
  app.whenReady().then(() => { Menu.setApplicationMenu(null); protocol.handle('windbay', serve); open(); });
}
