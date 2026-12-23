# TrussHook V6.1 Reinforced — 原件直读 STL 对比验证版折叠桌面挂钩

面向 **Bambu Lab X2D / PLA**，直接加载参考件原始 STL（`obj_1_背包桌边挂钩v2.8_025公差.stl` + `obj_3_..._B.stl` 真实展开蝴蝶燕尾连接器，0 手工近似、10 层 Z 向厚度积分、自动表面单边接触）进行同工况对比验证：

![TrussHook V6.1 三视图渲染](./refs/render_desk_hook_hero.png)

## 1. 原件直读 STL 多体接触 FEA 对比（10.0 kg 背包载荷，Bambu PLA Basic）

统一工况 `F = 98.1 N`（10 kg）、相同直角桌边缘起算 **`27.0 mm` 背包力臂**（严格零穿模校验、`h = 0.40 mm`、严格满足 $\sum R_y = 98.1\text{ N}$ 静力平衡），Bambu PLA Basic（$E = 2600\text{ MPa}, \nu = 0.35, \sigma_y = 45\text{ MPa}$）：

![原件直读 STL 有限元对比](./refs/fea_comparison.png)

| 指标（`10.0 kg / 98.1 N` 同工况直接由原始 STL 求解） | 原件 v2.8 原始 STL（同 `27 mm` 力臂） | 原件 v2.8 原始 STL（自然 `37 mm` 外鞍座） | **TrussHook V6.1（同 `27 mm` 力臂）** | 相对原件同力臂变化 |
| --- | --- | --- | --- | --- |
| 连接器真实几何 | 原始蝴蝶双燕尾（10 层 Z 厚度积分） | 同左 | 360° 半搭接环 + `Ø7.2 mm` 水平实心卡口销 | 消除燕尾细颈应力集中 |
| 折叠收纳尺寸（外包盒） | `73.5 × 75.7 × 10.0 mm`（`55.6 cm³`） | 同左 | **`69.9 × 72.0 × 8.8 mm`（`44.3 cm³`）** | **收纳体积缩小 20.3%** |
| 实心体积 / 满填质量（切片估算） | `20.00 cm³` / `24.8 g`（`~23.5 g`） | `20.00 cm³` / `24.8 g` | **`14.29 cm³` / `17.7 g`（`~15.6 g`）** | **省料 28.5%（切片省 ~34%）** |
| Von Mises 应力（p99.5 / Max） | `45.4 / 160.3 MPa`（燕尾颈 `74.6`） | `58.0 / 205.2 MPa`（燕尾颈 `93.9`） | **`24.9 / 36.3 MPa`**（销轴 `9.0`） | **峰值降 45% / 77%** |
| 10 kg 挠度 / 整钩刚度 | `14.8 mm` / `6.7 N/mm` | `25.6 mm` / `3.8 N/mm` | **`5.5 mm` / `18.0 N/mm`** | **刚度提升 2.70×** |
| 安全系数 / 预估屈服承重 | `0.99×` / `9.9 kg` | `0.78×` / `7.8 kg` | **`1.81×` / `18.1 kg`** | **承重提升 +83%** |
| **比强度（每克 PLA 承重）** | `0.40 kg/g` | `0.31 kg/g` | **`1.02 kg/g`** | **结构效率提升 2.55×** |

## 文件清单与打印建议（X2D）

- **一键整盘平躺 STL（0 支撑）**：[01_trusshook_print_plate.stl](./out/01_trusshook_print_plate.stl)
- **分件 STL**：[part_A_upper_arm.stl](./out/part_A_upper_arm.stl)、[part_B_lower_arm.stl](./out/part_B_lower_arm.stl)、[part_C_bayonet_pin.stl](./out/part_C_bayonet_pin.stl)
- **3D 预览 & 源码**：[trusshook_preview.glb](./out/trusshook_preview.glb)、[build_desk_hook.py](./src/build_desk_hook.py)、[fea_analysis.py](./src/fea_analysis.py)、[render_desk_hook.py](./src/render_desk_hook.py)
- **切片推荐**：`0.20 mm` 层高、**Arachne 蛛网墙**、**`5 墙`**、顶/底 `5` 层、`25%` Gyroid 填充、**关闭支撑与 Brim**（整盘约 `15.6 g`）。
