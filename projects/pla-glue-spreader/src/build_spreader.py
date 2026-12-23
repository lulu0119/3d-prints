#!/usr/bin/env python3
"""
Parametric Ultra-Light Flat Glue-Stick Spreader (~8.5 g)
Companion tool to `projects/pla-bed-scraper/` (same minimalist flat-handle design family).
Target: Bambu Lab X2D (Smooth/Textured PEI / Cool Plate), pure PLA, 100% support-free.

Design highlights:
  - Overall size: 126.0 (L) x 64.0 (blade W) x 2.8 (H) mm (2x wider than the 32 mm bed scraper;
    covers a 256 mm build plate in 4 clean passes with minimal seam overlap).
  - Dual-mode glue-leveling edge:
      * 0.48 mm crisp Z=0 squeegee lip + 0.35 mm micro-bullnose chamfer to 0.72 mm
        (prevents rolling/pilling waxy PVP glue stick into crumbs)
      * Gentle 11.3 deg smoothing ramp (10.45 mm long) — flip bevel-down to iron/feather
        a thin uniform film, or flat-down to skim ridges cleanly
      * R4.0 mm smooth outer corners — eliminates raised side tracks ("railroad ridges")
  - Solid pocket-free blade & fan pressure shoulder (zero crevices to trap sticky glue,
    easy 2-second rinse under water, high torsional stiffness across the 64 mm width).
  - Long skeletonized handle (18.0 mm wide, 3.2 mm solid rails, concentric tail hanging loop
    compatible with SKADIS hooks, R0.85 mm top-edge rounding).

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/pla-glue-spreader/src/build_spreader.py
"""

import os
import math
import numpy as np
import manifold3d as m3d
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

# Parametric dimensions (mm)
TOTAL_LEN = 126.0
BLADE_W = 64.0
HANDLE_W = 18.0
BODY_H = 2.80
CORNER_R = 4.0
R_TOP = 0.85

# Dual-mode spreading edge profile
LIP_VERT_H = 0.48     # 4 layers @ 0.12 mm — crisp flat Z=0 squeegee edge
BULLNOSE_X = 0.35     # micro-chamfer setback to soften upper tip corner
TIP_T = 0.72          # 6 layers @ 0.12 mm — sturdy non-chipping, non-gouging nose
RAMP_END_X = 10.80    # 11.26 deg smooth leveling ramp


def cubic_bezier(p0, p1, p2, p3, n=32):
    ts = np.linspace(0.0, 1.0, n)
    pts = []
    for t in ts:
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((float(x), float(y)))
    return pts


def arc_pts(cx, cy, r, a0_deg, a1_deg, n=18):
    angles = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]


def clean_poly(pts, eps=1e-4):
    res = []
    for p in pts:
        if not res or math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) > eps:
            res.append((float(p[0]), float(p[1])))
    if len(res) > 1 and math.hypot(res[0][0] - res[-1][0], res[0][1] - res[-1][1]) <= eps:
        res.pop()
    area = 0.5 * sum(
        res[i][0] * res[(i + 1) % len(res)][1] - res[(i + 1) % len(res)][0] * res[i][1]
        for i in range(len(res))
    )
    if area < 0:
        res.reverse()
    return res


def poly_to_cs(pts):
    return m3d.CrossSection([clean_poly(pts)])


def stadium_cs(x0, x1, half_w, n=16):
    r = half_w
    pts = []
    pts.extend(arc_pts(x1 - r, 0.0, r, -90.0, 90.0, n))
    pts.extend(arc_pts(x0 + r, 0.0, r, 90.0, 270.0, n))
    return poly_to_cs(pts)


def extrude_top_rounded(cs: m3d.CrossSection, height: float, r_top: float, steps: int = 8) -> m3d.Manifold:
    parts = [m3d.Manifold.extrude(cs, height - r_top + 0.02)]
    for k in range(steps):
        th0 = (math.pi / 2.0) * (k / steps)
        th1 = (math.pi / 2.0) * ((k + 1) / steps)
        z0 = (height - r_top) + r_top * math.sin(th0)
        z1 = (height - r_top) + r_top * math.sin(th1)
        ins = r_top * (1.0 - math.cos(0.5 * (th0 + th1)))
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        z_top = height if k == steps - 1 else (z1 + 0.01)
        z_bot = z0 - 0.01
        parts.append(m3d.Manifold.extrude(cs_k, z_top - z_bot).translate([0.0, 0.0, z_bot]))
    res = parts[0]
    for p in parts[1:]:
        res = res + p
    return res


def build_glue_spreader() -> m3d.Manifold:
    hw_b = BLADE_W / 2.0      # 32.0 mm
    hw_h = HANDLE_W / 2.0     # 9.0 mm
    rail_w = 3.2              # crisp solid side rails
    slot_hw = hw_h - rail_w   # 5.8 mm (11.6 mm wide slots)

    # --- 1. Top-Down Plan Silhouette (XY) ---
    top_u = []
    # Smooth R4.0 front corners prevent plowing tracks along pass edges
    top_u.extend(arc_pts(CORNER_R, hw_b - CORNER_R, CORNER_R, 180.0, 90.0, 16))
    top_u.append((12.0, hw_b))
    # Graceful S-curve fan shoulder from 64 mm blade -> 18 mm handle (X = 12..52 mm)
    top_u.extend(
        cubic_bezier(
            (12.0, hw_b),
            (24.0, hw_b),
            (34.0, hw_h),
            (52.0, hw_h),
            n=32,
        )[1:]
    )
    tail_cx = TOTAL_LEN - hw_h  # 117.0 mm
    top_u.append((tail_cx, hw_h))
    tail = arc_pts(tail_cx, 0.0, hw_h, 90.0, -90.0, 24)
    top_l = [(x, -y) for (x, y) in reversed(top_u)]
    plan_cs = poly_to_cs(top_u + tail[1:-1] + top_l)

    # --- 2. Two Skeletonized Handle Cutouts (tail slot concentric with tail arc) ---
    slot1 = stadium_cs(49.0, 84.0, slot_hw, n=16)
    slot2 = stadium_cs(90.0, tail_cx + slot_hw, slot_hw, n=16)  # concentric 3.2 mm tail rim
    plan_cs = plan_cs - slot1 - slot2

    # --- 3. Extrude with Smooth R0.85 Top-Edge Rounding ---
    body_rounded = extrude_top_rounded(plan_cs, height=BODY_H, r_top=R_TOP, steps=8)

    # --- 4. Dual-Mode Spreading Ramp Profile (XZ cutter) ---
    #   (0, 0) -> (0, 0.48) vertical Z=0 squeegee lip
    #   -> (0.35, 0.72) micro-bullnose bevel (no sharp catch on glue)
    #   -> (10.80, 2.80) gentle 11.3 deg smoothing ramp -> flat top
    side_pts = [
        (0.0, 0.0),
        (TOTAL_LEN + 2.0, 0.0),
        (TOTAL_LEN + 2.0, BODY_H + 0.5),
        (RAMP_END_X, BODY_H),
        (BULLNOSE_X, TIP_T),
        (0.0, LIP_VERT_H),
    ]
    ramp_cutter = (
        m3d.Manifold.extrude(poly_to_cs(side_pts), BLADE_W + 10.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, (BLADE_W + 10.0) / 2.0, 0.0])
    )

    return body_rounded ^ ramp_cutter


def manifold_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    return trimesh.Trimesh(
        vertices=np.array(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.array(mesh.tri_verts, dtype=np.int64),
        process=False,
    )


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    man = build_glue_spreader()
    bb = man.bounding_box()
    # Center XY, place bottom flush on Z = 0
    man_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm = manifold_to_trimesh(man_c)

    n_bodies = len(man_c.decompose())
    assert tm.is_watertight, "Glue spreader mesh is NOT watertight!"
    assert n_bodies == 1, f"Expected single connected solid, got {n_bodies}!"
    assert abs(tm.bounds[0, 2]) < 1e-4, f"Bottom Z not flush on bed: {tm.bounds[0, 2]}"

    ramp_deg = math.degrees(math.atan2(BODY_H - TIP_T, RAMP_END_X - BULLNOSE_X))

    stl_name = "pla_glue_spreader_64mm.stl"
    stl_path = os.path.join(OUT_DIR, stl_name)
    tm.export(stl_path)

    vol_cm3 = abs(tm.volume) / 1000.0
    m_100 = vol_cm3 * 1.24
    ext = tm.extents
    print(
        f"Exported {stl_name} | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.2f} mm | "
        f"ramp={ramp_deg:.1f} deg | vol={vol_cm3:.2f} cm3 | "
        f"PLA mass (100% solid)={m_100:.1f} g | watertight={tm.is_watertight} | bodies={n_bodies}"
    )

    tm_vis = tm.copy()
    tm_vis.visual.vertex_colors = np.tile(
        np.array([72, 84, 100, 255], dtype=np.uint8), (len(tm_vis.vertices), 1)
    )
    glb_path = os.path.join(OUT_DIR, "glue_spreader_preview.glb")
    trimesh.Scene([tm_vis]).export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
