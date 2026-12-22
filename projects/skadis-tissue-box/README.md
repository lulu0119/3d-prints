# SKÅDIS 贴墙极简下抽纸巾盒（165 × 100 × 60 mm 有效内腔）

外观参考 MakerWorld `#1318917`（Wolfy）的极简宜家 SKÅDIS 敞口下抽纸巾盒，采用 **全平贴墙背板 + 内藏极简半露卡扣挂耳** 方案：**正面、左右侧面、底面、背面均无多余大开孔**，背板整面紧贴 SKÅDIS 洞洞板，**完全不需要底部顶墙脚垫**。单件免支撑直出仅需 **~60 g PLA**。

![SKÅDIS 贴墙极简下抽纸巾盒渲染预览](refs/render_tissue_box_hero.png)

## 设计亮点

1. **全封闭极简外观（正面 / 侧面 / 底面 / 背面均清爽利落）**：
   - 正面与左右两侧完全无开孔，`R6.5` 圆润竖棱 + 底部柔和 `45°` 倒角；底面仅保留中央一道上下双面 `45°` 顺滑倒角的 `138 × 16 mm` 细长跑道形出纸口，抽纸丝滑且纸包剩少时也不易下坠。
   - 背面不再开大缺口，仅保留两道极窄的 `4.45 mm` 竖向卡扣穿槽，整体感极强。
2. **整面贴墙、零缝隙、无需顶墙脚垫**：
   - 纸巾盒背板外表面直接平贴 SKÅDIS 洞洞板（`Y = 0`），省去外凸挂座和底部顶墙脚垫，贴墙更稳、更省空间。
   - 两枚 [01_skadis_universal_hook_x1.stl](../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl) 通用防脱卡扣在 `X = ±60.0 mm`（`120 mm` = 3 格标准洞距）穿过背板窄槽，由盒内极简 `2.85 mm` 承重桥扣紧，卡扣前端圆润挂舌自然半露在盒内背面，省去笨重封闭盲盒外壳。
   - 脚本内置 5 组双卡扣挂入/提起/退拔路径碰撞校验，全路径干涉严格为 `0.0000 mm³`。
3. **1.00 mm 极致省料薄壳 + 完整有效内腔**：
   - 四壁与底板均为 `1.00 mm`（精准匹配 `0.4 mm` 喷嘴 Arachne 双道致密实心壁 / 5 层底板，无震纹空隙填充），免支撑直出仅 **~59.8 g PLA**。
   - 卡扣半露区前方严格留足 **`165.0 × 100.0 × 60.0 mm`** 无遮挡净内腔（外形 `167.0 × 111.5 × 61.0 mm`），纸巾包垂直落入不卡勾。

## 输出文件

| 文件 | 说明 | 估算用料 |
| --- | --- | --- |
| [`out/01_skadis_tissue_box_165x100.stl`](out/01_skadis_tissue_box_165x100.stl) | 贴墙极简下抽纸巾盒主体（165×100×60 净内腔，100% 免支撑） | ~59.8 g PLA |
| [`../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl`](../skadis-universal-hook/out/01_skadis_universal_hook_x1.stl) | 配套通用防脱卡扣（在切片软件中复制为 2 颗打印） | ~2.0 g × 2 |
| [`out/tissue_box_preview.glb`](out/tissue_box_preview.glb) | 纸巾盒 + 双卡扣装配 3D 预览 | — |

## Bambu Studio 打印建议（PLA / X2D）

- **摆放方向**：默认底面朝下平放热床（出纸口贴热床）
- **层高**：`0.20 mm`
- **墙生成器**：**Arachne（默认即可）**，`2–3 层墙`（`1.00 mm` 薄壁自动切片为 2 道致密外墙）
- **稀疏填充**：`15%` 螺旋体
- **支撑**：**完全关闭**（卡扣槽顶部自带 `45°` 拱顶、挂桥底部自带 `45°` 斜托，0 支撑直出）

## 重新生成模型与渲染图

```bash
uv run --with manifold3d --with trimesh --with numpy python projects/skadis-tissue-box/src/build_tissue_box.py
uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/skadis-tissue-box/src/render_tissue_box.py
```
