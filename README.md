# 3d-prints

个人 3D 打印项目、建模源文件、校准图纸与耗材/打印机经验记录仓库。

## 目录结构

```text
3d-prints/
├── README.md        # 仓库总览 + 打印机备忘
├── materials/       # 公共资料（耗材参数、打印测试件、通用记录）
└── projects/        # 各个独立项目（每个项目包含 src / refs / out）
```

## 打印机备忘

- **主力打印机**：Bambu Lab X2D
  - 单喷头成型尺寸：`256 × 256 × 260 mm`
  - 双喷头成型尺寸：`235.5 × 256 × 256 mm`
  - 主动恒温腔室：最高 `65°C`

## 项目列表

| 项目 | 说明 | 目录 |
| --- | --- | --- |
| HP 14s 迷你主机外壳 | 闲置 HP 14s-dp0003au 主板改造迷你主机外壳（含 X2D 分件版） | `projects/hp-14s-mini-pc/` |
| Star City 微缩城市背光摆件 | Apple TV+《Star City》片头圆形粗野主义城市灯（X2D Ø248mm 双层底壳+全放射镂空城市 + 垂直火箭） | `projects/star-city/` |
| X2D 顶部 AMS 2 Pro + AMS HT 支架 | 面向 Bambu Lab X2D 与 PLA 优化的圆弧拱桥轻量化顶部双机支架（省料 ~33%，单盘 256² 免支撑直出） | `projects/x2d-ams-top-mount/` |
| 纯 PLA 超薄长柄热床铲刀 | 专为 PLA 与 PEI 无损设计的 128mm 极简扁平长柄铲刀（32×2.6mm，仅 ~4.5g 免支撑直出） | `projects/pla-bed-scraper/` |
| 纯 PLA 极简宽幅固体胶刮板 | 同系 64mm 宽幅双模式防搓泥固体胶刮板（126×64×2.8mm，0.48mm 刮平唇 + 11.3° 抹平缓坡 + R4 防边痕圆角，~9.0g 免支撑直出） | `projects/pla-glue-spreader/` |
| SKÅDIS 免打孔双胶条挂墙底座 | 方案 B：上 2 块双贴 3M Command 大号魔术贴（44×76×17mm，共 ~30.2g）+ 下 2 复用宜家原装 20mm 橡胶垫块 | `projects/skadis-command-mount/` |
| SKÅDIS 双槽防脱卡扣与挂钩套件 | 1:1 复刻 `40 50` 通用卡扣 + 平躺盲槽母座测试块 + 同款卡扣 25/45/95mm 日常挂钩（全圆角免支撑） | `projects/skadis-universal-hook/` |
| SKÅDIS 45° 斜插式电池挂架（8×5号+8×7号） | 适配 2 颗通用防脱卡扣的圆角薄壳套筒斜插电池座（正面朝下免支撑快打、~51g PLA） | `projects/skadis-battery-dispenser/` |
| SKÅDIS 贴墙极简一体挂钩下抽纸巾盒 | 直上直下 `140×100×60mm` 净内腔 + 背面上下双排 4 枚一体 J 形挂钩（80×40mm 孔距、水平直插即挂、单件 ~71g PLA） | `projects/skadis-tissue-box/` |
| TrussHook V6.2 轻量化 / V7 HD 重载厚轴折叠桌面挂钩 | 双版本并存：V6.2 轻量化（~15.6g / 15.8kg）+ V7 HD 双侧加厚 Ø9.2 转轴重载版（~21.9g / 26.0kg / 1.04 kg/g），含倒钩深卡扣与全高径向限位筋（**需支撑 + 异质支撑界面料**，适配 X2D 双喷头） | `projects/foldable-desk-hook/` |
| 御坂美琴坐姿毛绒玩偶 3D 扫描建模 | 4K 转盘视频（`IMG_8680.MOV`）经 BiRefNet 前景抠图 + Apple RealityKit Object Capture 重建的 4K PBR 资产（`.usdz`/`.glb`/`.obj`）与 190mm 水密 `.stl` | `projects/misaka-plushie/` |
| Anker 165W 移动电源 A1695 3D 扫描建模 | 4K 转盘视频（`IMG_8681.MOV`）经 Vision 实例抠图 + RealityKit 重建 + 高反光硬表面圆角矩形截面正则化与法线去噪的实寸 157mm 4K PBR 资产（`.usdz`/`.glb`/`.obj`）与水密 `.stl` | `projects/anker-165w-powerbank/` |
| 宾得 17（Pentax 17）超矮硬朗刀切方形遮光罩 V7 | 实机定型版：4 缺口实测 `-0.35mm` M40.5 螺纹内环 + 前端 `44.2×34.6mm`（`<35mm` 避让取景器）横宽 CSG 硬切刀锋方罩（总深仅 10.4mm、1.15mm 薄壁）+ 6 点钟隐形 M2 锁紧（免热熔螺母、100% 免支撑、仅 4.8g） | `projects/pentax-17-lens-hood/` |
| 呱太（Gekota）3 色 AMS 快速省换色一体挂饰 | 逐像素 1:1 还原《某科学的超电磁炮》御坂美琴同款三色呱太挂饰（微鼓腮包子圆脸 + 低位秀气 V 笑 + 无细脖圆润小身子 + 并排圆短双脚 + 根部防断加强圆角与纯圆无斜孔吊环，~5.2g PLA），采用 24° 抬头斜躺将黑眼与微笑压入 4.4mm 超薄换色层带（换色比纯平躺再减 ~46%），顶纹避开正面且正面零支撑 | `projects/gekota-charm/` |
| SKÅDIS 酷态科桌面风扇低矮前勾一体托盘架 | 仅 3 件（~75g PLA）：极薄 6.0mm 平背转半圆 D 形托盘（Ø145×3.4mm 凹槽 + 4 孔直通零桥接）+ 2× 低矮锐角 48mm 高全通 4mm 平打一体托臂（带前端平齐小勾兜住圆盘、不占下方槽位、免胶免支撑） | `projects/skadis-cuktech-fan-mount/` |

## 运行 Python 参数化脚本

使用 `uv` 临时拉取依赖即可直接重新生成模型（无需在仓库内维护 `.venv`）：

```bash
uv run --with manifold3d --with trimesh --with numpy python projects/hp-14s-mini-pc/src/build_enclosure.py
```
