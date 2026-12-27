# JPL

《风过青湾》场景项目：Blender 建模脚本、网页漫游版、Godot 版、Windows 版，以及镰仓写实街区。

## 一键运行（macOS）

需要本机装有 Python 3（`python3 --version` 能输出版本即可），不需要联网，也不需要 `npm install`。

- **双击** 项目根目录的 `一键运行.command`，会启动本机服务并自动打开浏览器。
- 或在终端里，从项目根目录执行：

```bash
./一键运行.command          # 默认端口 5183
./一键运行.command 5184     # 5183 被占用时换端口
```

第一次双击如果 macOS 提示“无法验证开发者”，右键文件选「打开」即可。保持终端窗口开着，按 `Ctrl+C` 或关闭窗口停止服务。

打开后的页面（端口按实际为准）：

| 页面 | 地址 |
| --- | --- |
| 漫游（主入口） | http://127.0.0.1:5183/roam.html |
| 实时三维 | http://127.0.0.1:5183/ |
| 乘风飞行 | http://127.0.0.1:5183/fly.html |

## 网上直接打开

推到 `develop` 或 `main` 后，GitHub Actions 会把漫游页发到 GitHub Pages：

**https://ywzzy.github.io/JPL/**

需要 Chrome / Edge 92、Firefox 113、Safari 16.4 以上（WebGL 2）。首次打开要下载大约 600 MB 资源，等标题页出现「走进山谷」再点进去。

仓库设置里 Pages 的来源选 **GitHub Actions**。发布内容就是 `场景/风过青湾/网页预览/public/`，首页用漫游页。

服务只绑定 `127.0.0.1`，仅本机可访问。不用脚本时，也可以手动运行：

```bash
python3 '场景/风过青湾/网页预览/preview_server.py' --port 5183
```

## 其他版本

- 网页版操作说明、各模块的修改方式：`场景/风过青湾/网页预览/使用说明.md`
- Godot 版：双击 `场景/风过青湾/Godot版/启动.command`（需要 Godot 4.7）
- Windows 版打包：`cd '场景/风过青湾/Windows版' && npm install && npm run build`（需要 Node 22+）

## 说明

`场景/风过青湾/宣传片/` 下 v002、v003 成片单个超过 GitHub 的 100MB 上限，没有进仓库，只在本机。
