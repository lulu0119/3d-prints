# IKEA SKÅDIS 45° 斜插式电池挂架（8 节 7 号 AAA + 8 节 5 号 AA · 超轻薄壳套筒版）

参考 MakerWorld [#2473694](https://makerworld.com/zh/models/2473694-aaa-battery-storage-box-easy-to-access-ikea-skadis?from=search#profileId-2721774) 的 45° 斜插矩阵造型，改为 **8 节 7 号（上 2×4）+ 8 节 5 号（下 2×4）** 一体布局，适配 2 颗本项目复刻的 [SKÅDIS 双槽防脱通用卡扣](../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl)（`40.0 mm` 标准一格孔距），并采用「薄壳 + 独立薄壁圆柱套筒」中空减重结构，正面与侧面完全光洁一体、背面深度掏空省料。

![45° 斜插式 8×7号 + 8×5号 电池挂架正反渲染预览](refs/render_dispenser_hero.png)

## 核心设计亮点

1. **正面与原版同款极简斜插美学，边角更圆润**：
   - 上 2 排 **8 节 7 号电池（AAA，`Ø11.3 mm` 孔，深 `26.5 mm`，外露 `~18 mm`）**；下 2 排 **8 节 5 号电池（AA，`Ø15.3 mm` 孔，深 `29.0 mm`，外露 `~21.5 mm`）**，充放电偏粗电池（如爱乐普）同样顺滑插拔、单手即取。
   - 外框四周 **`R7.0 mm` 大圆角** + 正面 `1.6 mm` 顺滑 `45°` 倒角 + 背面 `R1.8 mm` 圆角，无任何尖锐棱角。
2. **「薄壳 + 独立套筒」极致省料结构**：
   - 外壳仅 `1.26 mm`（3 层墙），内部 16 根独立 `45°` 闭底圆柱套筒壁厚仅 `0.90 mm`（2 层墙），套筒之间与背面全中空（相比实心块体减少 **~63%** 体积），整件仅 **`~51 g` PLA**，但从正面、侧面、顶底看完全是光洁一体的无缝外壳。
3. **正面贴热床快打 + 100% 免支撑**：
   - 模型导出时已默认**正面朝下平躺贴热床**（打印总高仅 **`37.5 mm`**）：
     - 最常看到的正面直接获得热床板细腻磨砂质感；
     - 所有 16 根 `45°` 套筒（含 `45°` 封闭底盖）及上下斜坡均为严格 `45°`，**无需任何支撑**；
     - 背面两个盲槽卡扣母座通过直通前板的双薄肋落地生根，母座槽口朝天打印（与我们验证过的平躺测试块完全同向，仅需一段 `4.45 mm` 极短直桥）。
4. **无缝直挂 2 颗通用防脱卡扣**：
   - 背面 `X = ±20.0 mm`（精确 `40.0 mm` 宜家 SKÅDIS 一格横向孔距）内嵌两个顶面封死盲槽，已通过两颗 [01_skadis_universal_hook_x1.stl](../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl) 装卸全路径及全部 16 节虚拟电池 `0.0000 mm³` 零干涉校验。

## 导出文件与打印建议（纯 PLA）

- **单件成品 STL（默认正面朝下贴热床，`70.6 × 121.3 × 37.5 mm`，约 `~51 g`）**：`out/01_skadis_battery_holder_8AA_8AAA.stl`
- **配对卡扣（需 2 颗）**：直接打印 2 个 [01_skadis_universal_hook_x1.stl](../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl)（共 `~4.0 g`）

**Bambu Studio 切片建议**：
- **摆放**：导入即默认**正面朝下**，无需旋转
- **层高**：`0.20 mm`（或 `0.16 mm` 让上下斜坡更细腻）
- **墙数 / 填充**：**`2 层墙`** 或 **`3 层墙`** + **`10%–15%` 填充**（外壳和套筒均为薄壁自动全实心走线）
- **支撑**：**关闭**

## 重新生成模型

```bash
uv run --with manifold3d --with trimesh --with numpy python projects/skadis-battery-dispenser/src/build_battery_dispenser.py
```
