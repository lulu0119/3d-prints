#!/usr/bin/env python3
"""
Parametric Ultra-Light Flat Long-Handle PLA Build-Plate Scraper (~4.7 g!)
Target: Bambu Lab X2D (Textured/Smooth PEI), pure PLA, 100% support-free.

V3 Ultra-Minimalist:
  - Total size: 128.0 (L) x 32.0 (blade W) x 2.6 (H) mm — ZERO thumb hump, completely flat sleek top!
  - Blade: 0.40 mm chip-proof leading edge + 15.5 deg single-plane bevel (8.0 mm) + R2.5 PEI-safe corners
  - Long 94 mm skeletonized handle (14.8 mm wide, 2.8 mm solid rails, R0.8 smooth top edges)
  - Solid PLA mass: only ~4.7 g (~9 minutes on Bambu Lab X2D!)

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/pla-bed-scraper/src/build_scraper.py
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


def cubic_bezier(p0, p1, p2, p3, n=28):
    ts = np.linspace(0.0, 1.0, n)
    pts = []
    for t in ts:
        u = 1.0 - t
        x = u**3*p0[0] + 3*u**2*t*p1[0] + 3*u*t**2*p2[0] + t**3*p3[0]
        y = u**3*p0[1] + 3*u**2*t*p1[1] + 3*u*t**2*p2[1] + t**3*p3[1]
        pts.append((float(x), float(y)))
    return pts


def arc_pts(cx, cy, r, a0_deg, a1_deg, n=16):
    angles = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]


def clean_poly(pts, eps=1e-4):
    res = []
    for p in pts:
        if not res or math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) > eps:
            res.append((float(p[0]), float(p[1])))
    if len(res) > 1 and math.hypot(res[0][0] - res[-1][0], res[0][1] - res[-1][1]) <= eps:
        res.pop()
    area = 0.5 * sum(res[i][0]*res[(i+1)%len(res)][1] - res[(i+1)%len(res)][0]*res[i][1] for i in range(len(res)))
    if area < 0:
        res.reverse()
    return res


def poly_to_cs(pts):
    return m3d.CrossSection([clean_poly(pts)])


def stadium_cs(x0, x1, half_w, n=14):
    r = half_w
    pts = []
    pts.extend(arc_pts(x1 - r, 0.0, r, -90.0, 90.0, n))
    pts.extend(arc_pts(x0 + r, 0.0, r, 90.0, 270.0, n))
    return poly_to_cs(pts)


def extrude_top_rounded(cs: m3d.CrossSection, height: float, r_top: float, steps: int = 6) -> m3d.Manifold:
    parts = [m3d.Manifold.extrude(cs, height - r_top + 0.02)]
    for k in range(steps):
        th0 = (math.pi / 2.0) * (k / steps)
        th1 = (math.pi / 2.0) * ((k + 1) / steps)
        z0 = (height - r_top) + r_top * math.sin(th0)
        z1 = (height - r_top) + r_top * math.sin(th1)
        ins = r_top * (1.0 - math.cos(0.5 * (th0 + th1)))
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        parts.append(m3d.Manifold.extrude(cs_k, (z1 - z0) + 0.02).translate([0.0, 0.0, z0 - 0.01]))
    res = parts[0]
    for p in parts[1:]:
        res = res + p
    return res


def build_slim_scraper() -> m3d.Manifold:
    """
    Ultra-light flat long-handle PLA scraper (no bolster hump!):
      - Overall: 128.0 mm (L) x 32.0 mm (blade W) x 2.6 mm (H), handle 14.8 mm wide
      - Single-plane 15.5 deg chisel bevel: 0.40 mm edge -> 2.60 mm flat top over 8.0 mm
      - Two large rounded handle cutouts + triangular neck lightening pocket?
        Keep neck solid (only ~0.8g) for zero flex, 2 long stadium cutouts in handle (2.8 mm rails)
      - Smooth R0.8 top-edge rounding (starts at Z=1.8 mm -> never touches the 0.40 mm front edge!)
    """
    L = 128.0
    blade_w = 32.0
    handle_w = 14.8
    hw_b = blade_w / 2.0      # 16.0 mm
    hw_h = handle_w / 2.0     # 7.4 mm
    corner_r = 2.5
    body_h = 2.6              # Sleek ultra-thin 2.6 mm flat body!
    tip_t = 0.40
    bevel_deg = 15.5
    bevel_len = (body_h - tip_t) / math.tan(math.radians(bevel_deg))  # ~7.93 mm

    # --- 1. Top-Down Plan Silhouette (XY) ---
    top_u = []
    top_u.extend(arc_pts(corner_r, hw_b - corner_r, corner_r, 180.0, 90.0, 12))
    top_u.append((9.5, hw_b))
    # Compact smooth S-taper from 32 mm blade -> 14.8 mm handle over X = 9.5 .. 32 mm
    top_u.extend(cubic_bezier(
        (9.5, hw_b),
        (19.5, hw_b),
        (21.5, hw_h),
        (32.0, hw_h),
        n=24
    )[1:])
    top_u.append((L - hw_h, hw_h))
    tail = arc_pts(L - hw_h, 0.0, hw_h, 90.0, -90.0, 20)
    top_l = [(x, -y) for (x, y) in reversed(top_u)]
    plan_cs = poly_to_cs(top_u + tail[1:-1] + top_l)

    # Subtract 2 generous stadium cutouts along the long handle (leaves 2.8 mm crisp solid side rails!)
    slot1 = stadium_cs(35.0, 79.0, 4.6, n=14)
    slot2 = stadium_cs(84.5, 121.5, 4.6, n=14)
    plan_cs = plan_cs - slot1 - slot2

    # --- 2. Extrude with Smooth R0.75 Top Rounding + Single-Plane Chisel Bevel ---
    body_rounded = extrude_top_rounded(plan_cs, height=body_h, r_top=0.75, steps=6)

    # Single crisp chisel plane from (0, 0.40) -> (bevel_len, 2.60) -> flat top
    side_pts = [
        (0.0, 0.0),
        (L + 2.0, 0.0),
        (L + 2.0, body_h + 0.5),
        (bevel_len, body_h),
        (0.0, tip_t),
    ]
    chisel_cutter = m3d.Manifold.extrude(poly_to_cs(side_pts), blade_w + 10.0).rotate([90.0, 0.0, 0.0]).translate([0.0, (blade_w + 10.0) / 2.0, 0.0])

    return body_rounded ^ chisel_cutter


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

    man = build_slim_scraper()
    bb = man.bounding_box()
    man_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm = manifold_to_trimesh(man_c)
    assert tm.is_watertight, "Scraper mesh is NOT watertight!"

    stl_path = os.path.join(OUT_DIR, "pla_scraper_slim_long.stl")
    tm.export(stl_path)

    vol_cm3 = abs(tm.volume) / 1000.0
    m_100 = vol_cm3 * 1.24
    ext = tm.extents
    print(f"Exported pla_scraper_slim_long.stl | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm | "
          f"vol={vol_cm3:.2f} cm3 | PLA mass (100% solid)={m_100:.1f} g | watertight={tm.is_watertight}")

    tm_vis = tm.copy()
    tm_vis.visual.vertex_colors = np.tile(np.array([72, 84, 100, 255], dtype=np.uint8), (len(tm_vis.vertices), 1))
    glb_path = os.path.join(OUT_DIR, "scraper_preview.glb")
    trimesh.Scene([tm_vis]).export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
