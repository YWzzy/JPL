# 风过青湾 WindBay

走一走，跑一跑，然后飞起来。一个跑在浏览器里的手绘风开放世界：从樱花老村出发，飞过海湾，去富士山脚下的湖、街道、温泉和海边道口。

*A hand-painted open world in the browser, built with Blender and three.js. No build step: clone, run one Python script, play.*

**[在线游玩](https://ywzzy.github.io/JPL/)** · [本地运行](#本地运行) · [操作](#操作) · [仓库结构](#仓库结构) · [数据来源与许可](#数据来源与许可)

![从新仓山五重塔看富士山和富士吉田](docs/images/cover.jpg)

在线版首次打开要下载约 360 MB，建议用 Wi-Fi；标题页的按钮变成「走进山谷」就能进。

## 截图

都是网页版的实时画面（拍摄画质），不是离线渲染。

| | |
| --- | --- |
| ![展开风翼掠过河口湖](docs/images/fly.jpg) 展翼掠过河口湖 | ![雪夜里的银山温泉](docs/images/ginzan.jpg) 雪夜的银山温泉 |
| ![黄昏时电车驶过镰仓道口](docs/images/kamakura.jpg) 镰仓高校前道口（写实街区） | ![河口湖上空的花火](docs/images/hanabi.jpg) 河口湖花火大会 |
| ![在秋天的山道上漂移](docs/images/drift.jpg) 秋日山道漂移 | ![在浪管里冲浪](docs/images/surf.jpg) 青湾海滩冲浪 |

同一条路的春、夏、秋、冬：

| | | | |
| --- | --- | --- | --- |
| ![春](docs/images/spring.jpg) | ![夏](docs/images/summer.jpg) | ![秋](docs/images/autumn.jpg) | ![冬](docs/images/winter.jpg) |

## 有什么

- **怎么走都行**：走、跑、游泳、滑翔，骑马、开车漂移、坐公交、坐船、坐缆车、冲浪。
- **真实地理**：富士山一带的高程、湖岸、道路、铁路来自公开地理数据，平面按 1:4 缩小；五重塔、忍野八海、白丝瀑布等景点照实物搭建。
- **会变的世界**：昼夜连续流动，四季轮换，有晴、雨、大风、下雪；路面积水有倒影，雪地留脚印。
- **能进的屋子**：推门直接走进去，不切画面。
- **六封信**：一条送信的小故事，没有失败，也没有倒计时，不理它也能随便逛。

## 本地运行

只需要 Python 3 和一个支持 WebGL 2 的浏览器（Chrome / Edge 92、Firefox 113、Safari 16.4 以上），建议用带独立显卡或 Apple 芯片的电脑。不用装依赖，不用构建，运行时不联网。

```bash
git clone --depth 1 -b develop https://github.com/YWzzy/JPL.git
cd JPL
python3 '场景/风过青湾/网页预览/preview_server.py' --port 5183
```

然后打开 <http://127.0.0.1:5183/roam.html>，等按钮变成「走进山谷」再点。按 `Ctrl+C` 停止。

同一个服务下还有两个早期页面：`/fly.html` 化身一只鸟飞行，`/` 自由观察河弯样区。

- 检出后的文件约 1.6 GB，`--depth 1` 可以不下载历史版本。
- Windows 上把 `python3` 换成 `python`。
- macOS 也可以双击根目录的 `一键运行.command`，会自动打开浏览器。提示“无法验证开发者”时，右键选「打开」。
- 端口被占用就换一个：`--port 5184`，或 `./一键运行.command 5184`。
- 服务只绑定 `127.0.0.1`，同一局域网的其他设备打不开。
- 直接双击 HTML 文件打不开，必须经过本机服务。

## 操作

| 场合 | 按键 |
| --- | --- |
| 地上 | `W` `A` `S` `D` 走，`Shift` 跑，空格跳（空中再按一次展翼），`F` 起飞，`E` 互动 |
| 天上 | 鼠标看向哪就飞向哪，`W` 加速，`S` 悬停，空格爬升，`C` 俯冲，`F` 收翼 |
| 开车 | 走到车旁按 `E` 上下车，`W` `S` 油门和刹车，`A` `D` 方向，空格手刹 |
| 随时 | `T` 换地点，`V` 第一 / 第三视角，`G` 花火大会，`P` 拍照，`H` 全部按键，`O` 设置 |
| 时间与天气 | `1`–`5` 晨、昼、暮、蓝调、夜，`9` 换季，`6` 晴，`-` 雨，`=` 大风，`7` 雪 |

支持 Xbox、PlayStation、Switch Pro 手柄，插上按任意键就切换。

网址参数可以直达某处，也能组合，例如 `roam.html?at=ginzan&season=winter&weather=snow`。常用地点：`home` 老村、`beach` 海滩、`pagoda` 五重塔、`kawaguchi` 河口湖、`ginzan` 银山温泉、`kamakura` 镰仓。

## 仓库结构

```text
场景/
├── 风过青湾/
│   ├── 网页预览/        网页版，public/ 就是整个站点（原生 ES 模块 + three.js r187）
│   ├── scripts/         Blender 建模、贴图、地形的 Python 脚本，和拍宣传片的脚本
│   ├── 贴图_M4/         手绘贴图原图
│   ├── Godot版/         河弯样区的 Godot 实时版
│   ├── Windows版/       Electron 外壳，打包 Windows 版
│   ├── 预览/            各阶段的效果图
│   └── *.blend          场景源文件，v001–v004
└── 镰仓/                写实街区的建模脚本与地理数据
美术参考/                画风规范、建模提示词、剧本、参考图
```

想改东西，从这几份文档开始：

| 想做的事 | 看哪里 |
| --- | --- |
| 改网页版的玩法、地点、天气，重新导出资产 | [网页预览/使用说明.md](场景/风过青湾/网页预览/使用说明.md) |
| 改镰仓街区 | [镰仓/参考说明.md](场景/镰仓/参考说明.md) |
| 改 Godot 版 | [Godot版/参考说明.md](场景/风过青湾/Godot版/参考说明.md) |
| 了解画风标准 | [画风规范.md](美术参考/画风规范.md) |

## 其他版本与部署

- **Godot 版**（只有河弯样区）：装好 Godot 4.7，双击 `场景/风过青湾/Godot版/启动.command`，或在该目录运行 `godot --path .`。
- **Windows 版**：需要 Node 22 以上，产物在 `场景/风过青湾/发布/`。

  ```bash
  cd '场景/风过青湾/Windows版' && npm install && npm run build
  ```

- **部署自己的一份**：fork 后在仓库设置里把 Pages 来源选为 **GitHub Actions**，推送到 `develop` 或 `main` 就会自动发布，流程在 [pages.yml](.github/workflows/pages.yml)。

## 数据来源与许可

再分发或二次发布时，请保留下面的署名：

- 富士山一带的高程：Copernicus DEM GLO-30 © DLR / Airbus，由欧盟与 ESA 提供。
- 道路、铁路、湖岸、用地：© OpenStreetMap contributors, Overture Maps Foundation，[ODbL](https://opendatacommons.org/licenses/odbl/) 许可。由它整理出的数据（如 `scripts/geo/fuji_net.json`）同样适用 ODbL。
- 镰仓的高程、道路、房屋轮廓：出典：国土地理院（<https://maps.gsi.go.jp/>），加工して作成。
- [three.js](https://threejs.org/)：MIT，许可证在 [THREE-LICENSE.txt](场景/风过青湾/网页预览/public/vendor/THREE-LICENSE.txt)。

`美术参考/` 里的 `原图/`、`富士山参考/` 和 `参考图总览.jpg` 是建模时对照用的图片，版权归原作者，不属于本项目可授权的内容。场景里的店名和路人都是虚构的。

**本项目自己的代码和美术资产还没有选定开源许可证**，在仓库加入 `LICENSE` 文件之前，默认保留所有权利。
