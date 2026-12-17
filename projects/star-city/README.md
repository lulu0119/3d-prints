# Star City（星城）双层模块化背光微缩城市灯（Bambu Lab X2D）

专为 **Bambu Lab X2D（`256 × 256 mm` 单喷头热床）** 设计的双层可拆卸背光微缩城市摆件，还原 Apple TV+ 美剧 **《Star City》** 片头粗野主义圆形基地。单色深炭灰 PLA 直接打印，无柔光板、无薄壁透光膜，全部光线均从真实镂空的建筑侧窗、贴地柱廊与中央发射井透出。

## 独立打印零件清单（共 3 个独立零件）

| 序号 | 文件名 | 尺寸 | 耗材与体积 | 角色与作用 |
| --- | --- | --- | --- | --- |
| **1** | `out/01_base_housing.stl` | `248.0 × 248.0 × 31.5 mm` | **深炭灰 PLA**（`301.7 cm³`） | **第一层：底部灯箱底板 + 外侧整圈高墙**。内含两条平行 `10.6 mm` LED 贴片定位槽（正对 `STAR • CITY` 下方，`Y = ±5.6 mm`）、`9.6 mm` 灯腔与走线空间、内部理线柱、12 点钟后侧免支撑 45° 尖顶电源出线口（`5.6 × 6.0 mm`，`Z = 2.4..8.4 mm`）、`Z = 12.0 mm` 承托台阶与 12 点钟防转定位键 |
| **2** | `out/02_city_top.stl` | `233.2 × 233.2 × 28.0 mm` | **深炭灰 PLA**（`197.4 cm³`） | **第二层：城市主体盘**。纯平底面直接落座于第一层 `Z = 12.0 mm` 台阶（单边装配间隙 `0.20 mm`），`3.0 mm` 实心不透光路基，内外双环大道与中央双大道 8 处路口全部无缝贯通（零挡路、零建筑重叠），全部三圈建筑严格朝向圆心 `(0, 0)` 并高密度开窗（内环 100% / 中环 92% / 外环 85%），`STAR • CITY` 放大侧窗与贴地柱廊强出光，两侧配楼压低减孔 |
| **3** | `out/03_vertical_rocket.stl` | `9.6 × 9.6 × 48.0 mm` | **深炭灰或半透明 PLA**（`0.9 cm³`） | **可选独立件：垂直发射火箭 + 8 棱尾焰**，直接垂直插入中央 `Ø10.0 mm` 发射井 |

> 全部 3 个零件均已平放至 `Z = 0.0 mm`、同轴对齐 `(0, 0)`，并通过 `manifold3d` 单连通水密流形校验（`components = 1`，`status = No error`）。

## 组装与布线步骤

1. 在 **第一层 `01_base_housing.stl`** 底部两条平行定位槽内（`Y = ±5.6 mm`，长约 `170 mm`）粘贴两条 5V 2400K/2700K 暖黄 LED 贴片灯带（标准 `8 mm` 或 `10 mm` 宽均可）。
2. 将电源线从灯带右侧经内腔三组理线柱引导至 **12 点钟后侧出线槽** 穿出（出线槽位于 `Z = 2.4..8.4 mm`，完全处于第二层城市底面之下，不压线）。
3. 将 **第二层 `02_city_top.stl`** 对准 12 点钟定位凸键直接平放入底壳 `Z = 12.0 mm` 台阶（无需打胶，方便日后检修灯带）。
4. （可选）将 **第三件 `03_vertical_rocket.stl`** 垂直插入中央发射井。

## 光学效果（Mitsuba 3 物理路径追踪）

经 Apple Silicon `metal_ad_rgb` GPU 18 阶全局光照实测对比，取消中间半透明柔光板后，两条 2400K 暖光灯带在 `9.6 mm` 腔体内通过低角度掠射能更远地照亮中环与外环的镂空建筑侧窗，同时保持 `STAR • CITY` 字体中心最亮、向外逐级衰减的粗野主义戏剧感（成品渲染图见 `refs/render_top.png`、`refs/render_hero45.png`、`refs/render_closeup.png`）。

## Bambu Lab X2D 推荐切片参数

- **第一层 `01_base_housing.stl` & 第二层 `02_city_top.stl`（深炭灰哑光 PLA）**：`0.4 mm` 喷嘴，`0.16` 或 `0.20 mm` 层高，Arachne 墙生成器，`3~4` 层墙，**关闭支撑**（出线口与所有侧窗均为免支撑设计）；打印第一层 `Ø248 mm` 时请**关闭 Skirt/Brim**。
- **第三件 `03_vertical_rocket.stl`**：直立打印，`0.12 ~ 0.16 mm` 层高（若用半透明暖黄 PLA 打印尾焰，透光层次更佳）。

## 重新生成模型与物理光学模拟

```bash
# 重新生成 3 个独立 STL、整机合并 GLB 与双层爆炸 3D 预览页
uv run --with manifold3d --with trimesh --with numpy --with pillow python projects/star-city/src/build_star_city.py

# 重新运行 Mitsuba 3 物理路径追踪渲染（2x 2400K LED 直照 + 18 阶 GI）
uv run --with mitsuba --with trimesh --with numpy --with pillow python projects/star-city/src/render_mitsuba.py
```
