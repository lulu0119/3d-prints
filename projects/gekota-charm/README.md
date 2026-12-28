# 呱太（Gekota）3 色 AMS 平躺一体可打印挂饰

参照《魔法禁书目录》/《某科学的超电磁炮》御坂美琴经典动画版**呱太手机挂饰**逐像素校核比例 1:1 还原的三色一体挂件，专为 **Bambu Lab X2D + AMS + Support for PLA** 优化。

![呱太三色挂饰四视角与平躺一体打印摆放图](refs/gekota_hero_sheet.png)

## 设计与造型特征

- **造型分明与防断加强圆角的黄金平衡**：
  - 保留高辨识度的独立圆润轮廓（大圆头、分立圆眼包、圆胖蛋形小肚子、外伸圆椭圆小手、并列圆豆双脚），同时在脖子、肩部、脚踝、眼眶及顶环根部加入 `R ≈ 0.48–0.68 mm` 紧凑防断加强圆角，消除硬直角应力集中、日常挂钥匙/书包不易磕断，且绝不糊成一团；
  - **纯圆形头顶吊环**（外径 `Ø6.9 mm`、内孔 `Ø3.8 mm`、厚 `2.5 mm`，根部圆角平滑过渡进头顶，内孔以精确解析圆柱精铰为 100% 真圆，无水滴斜切孔）：平躺打印时圆环位于 XY 水平面，抗拉强度最高。
- **忠实还原原作三色配色**：
  1. `01_Body_Green`（`#6AC742` 鲜嫩青绿）：柔和圆润微鼓腮帮包子脸、紧致圆眼包、零细脖圆润小肚子、紧贴脸下方的圆润小短手、并排垂落的细圆双脚与纯圆吊环；
  2. `02_Eyes_Mouth_Black`（`#15171A` 深黑）：占满眼包正面的圆润黑眼（四周均宽 `~1.25 mm` 亮绿包边）+ 脸部中下方的秀气柔和 V 微笑（`∨`，线宽 `0.80 mm`）；
  3. `03_Highlight_White`（`#FAFAFA` 纯白）：双眼左上方（~10:30 方向）`Ø1.44 mm` 圆形高光点。
- **平躺仰面一体直出，换色极省**：
  - 默认导出已按**背部朝下、面部朝上**摆正（`31.2 × 46.7 × 25.0 mm`，15% 填充约 `5.2 g` PLA）；
  - 黑色仅分布于顶部 `Z = 16.3–24.4 mm`，白色高光点仅占 `Z = 17.8–19.1 mm` 极薄层带，换色次数与废料显著减少，配合 **Support for PLA** 作为背部支撑接触面可无缝一体成型。

## 产出文件（`out/`）

| 文件 | 说明与用途 |
| --- | --- |
| [`gekota_charm_ams.3mf`](out/gekota_charm_ams.3mf) | **主文件**：平躺仰面一体 3 色 AMS 装配体 `.3mf`（直接拖入 Bambu Studio，无需旋转，开启支撑并选 Support for PLA 接触面即可打印） |
| [`gekota_charm_mono.stl`](out/gekota_charm_mono.stl) | 同朝向单色一体版 STL（眼部微凸浮雕 + `0.35 mm` 清晰凹刻柔 V 微笑） |
| [`ams_parts/`](out/ams_parts/) | 平躺预对齐的 3 枚独立分色 STL（`01_Body_Green.stl`、`02_Eyes_Mouth_Black.stl`、`03_Highlight_White.stl`） |

## 推荐打印参数（Bambu Lab X2D + AMS + Support for PLA）

- **喷嘴 / 层高**：`0.4 mm` 喷嘴，`0.12 mm` 层高（圆曲面最细腻）；建议开启 **Arachne** 墙体生成器确保 `Ø1.52 mm` 白色高光点与 `0.92 mm` 微笑线条锐利饱满。
- **支撑设置**：开启常规或树状支撑，**支撑/模型接触面材料**设为 `Support for PLA`（顶 Z 距离 `0 mm`，接触面间距 `0 mm`），拆支撑后背面光滑圆润无毛刺。
- **墙层与填充**：`3` 层外壁、`15%` 螺旋体（Gyroid）填充；若想要动画里更迷你的手机挂绳大小，可等比缩放至 `75%–85%`。

## 复现命令

```bash
# 重新生成平躺一体 3MF / STL 模型
uv run --with manifold3d --with trimesh --with numpy --with scikit-image python projects/gekota-charm/src/build_gekota.py

# 重新渲染 Mitsuba 3 多视角质检图
uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with scikit-image --with pillow python projects/gekota-charm/src/render_gekota.py
```
