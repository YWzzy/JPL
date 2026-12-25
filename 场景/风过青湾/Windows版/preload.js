// 页面能用到的系统功能只有这几样（window.windbay）。网页版没有这个对象，页面据此决定显不显示“退出游戏”等按钮。
const { contextBridge, ipcRenderer } = require('electron');
let full = false; const hear = []; ipcRenderer.on('full', (_, v) => { full = v; for (const f of hear) f(v); });
contextBridge.exposeInMainWorld('windbay', {
  isFull: () => full, fullscreen: () => ipcRenderer.send('fullscreen'), quit: () => ipcRenderer.send('quit'),
  onFullscreen: f => { hear.push(f); }, onPhoto: f => { ipcRenderer.on('photo', (_, ok) => f(ok)); },
});
