# 3d-prints 仓库工程规范

## 结构与应力仿真规范（强制真 3D）

凡是本项目仓库中需要进行结构强度、受力变形或应力仿真验证时，**必须执行真 3D 实体有限元仿真（True 3D Solid FEA）**，不得使用 2D 或 2.5D 变厚度平面应力近似作为最终校核结论：

1. **真 3D 实体网格与求解**：
   - 使用真 3D 实体单元（如统一高分辨率 Hex8 实体单元 `h ≤ 0.60 mm` 或四面体 3D 实体网格，每节点 3 自由度 $u_x, u_y, u_z$），配合 3D 多体单侧接触（如 Semi-Smooth Newton + 精确线搜索，零虚假拉力泄漏）。
   - 必须通过严格 3D 静力与力矩平衡校验（$\sum R_y = F_{\text{load}}$，$\sum R_x \approx 0$，$\sum R_z \approx 0$，支撑合力中心与载荷中心一致）。
2. **全 3D 应力与 FDM 各向异性输出**：
   - 必须计算并按分零件输出完整 6 分量 3D 应力张量派生指标：
     - **3D Von Mises 等效应力**（对照 PLA/耗材 XY 屈服极限）；
     - **Z 向层间剥离拉应力 $\sigma_{zz}^+$**（结合实际打印摆放朝向，平躺件对照 Z 向层间强度，卧倒件注明沿 XY 强纤维方向）；
     - **横向剪切应力 $\tau_z = \sqrt{\tau_{xz}^2 + \tau_{yz}^2}$** 与 **面外 Z 翘曲位移 $|\Delta z|_{\max}$**；
     - **最弱零件控制承重（Weakest-Link Governing Yield）**，避免整体统计掩盖销轴/卡扣/燕尾等小件瓶颈。
3. **3D 云图渲染质量**：
   - 渲染 3D 应力云图前，先对精确 CAD 表面做细化三角划分（`max_edge ≈ 0.35–0.75 mm`），再做三维节点场插值并使用 Mitsuba 3 原生 `float32` 顶点色（明亮高对比工程色谱）出图。
   - 参考实现：[fea_3d_analysis.py](projects/foldable-desk-hook/src/fea_3d_analysis.py)。
