# 3d-prints

个人 3D 打印项目、建模源文件、校准图纸与耗材/打印机经验记录仓库。

## 目录结构

```text
3d-prints/
├── README.md        # 仓库总览 + 打印机与公差备忘
├── materials/       # 公共资料（耗材参数、打印测试件、通用记录）
└── projects/        # 各个独立项目（每个项目包含 src / refs / out）
```

## 打印机与常用公差备忘

- **主力打印机**：Bambu Lab X2D
  - 单喷头成型尺寸：`256 × 256 × 260 mm`
  - 双喷头成型尺寸：`235.5 × 256 × 256 mm`
  - 主动恒温腔室：最高 `65°C`
- **常用经验公差**（随实测更新）：
  - 滑动/装配间隙：`0.15 ~ 0.20 mm`
  - M2 自攻底孔：`Ø1.85 mm`
  - M3 自攻底孔：`Ø2.80 mm` / 通孔：`Ø3.4 mm`

## 项目列表

| 项目 | 说明 | 目录 |
| --- | --- | --- |
| HP 14s 迷你主机外壳 | 闲置 HP 14s-dp0003au 主板改造迷你主机外壳（含 X2D 分件版） | `projects/hp-14s-mini-pc/` |
| Star City 微缩城市背光摆件 | Apple TV+《Star City》片头圆形粗野主义城市灯（X2D Ø248mm 双层底壳+全放射镂空城市 + 垂直火箭） | `projects/star-city/` |

## 运行 Python 参数化脚本

使用 `uv` 临时拉取依赖即可直接重新生成模型（无需在仓库内维护 `.venv`）：

```bash
uv run --with manifold3d --with trimesh --with numpy python projects/hp-14s-mini-pc/src/build_enclosure.py
```
