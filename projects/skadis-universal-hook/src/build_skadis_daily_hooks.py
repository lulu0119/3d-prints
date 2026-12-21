#!/usr/bin/env python3
"""
IKEA SKADIS Everyday Snap-Lock Hooks — Classic 60 mm Drop-Stem J/L Profile (25 mm / 45 mm / 95 mm)
Built on the 100% UNCHANGED double-slot snap-lock back interface from build_skadis_hook.py!

Matches Official IKEA SKADIS Hook Proportions (vertical drop stem below clip -> smooth forward bend):
  - Short  25 x 60 mm (matches IKEA 203.208.02 5-pack: 2.5 cm D x 6.0 cm H) -> keys, scissors, lanyards (~3.0 g PLA)
  - Medium 45 x 60 mm (versatile everyday size: 4.5 cm D x 6.0 cm H)        -> coiled cables, tape, pliers (~4.1 g PLA)
  - Long   95 x 60 mm (matches IKEA 503.356.18 2-pack: 9.5 cm D x 6.0 cm H) -> headphones, tape rolls, tools (~7.2 g PLA)

Engineering Highlights:
  - Back SKADIS snap-lock profile (X = 0..36.45 mm) is 100% identical to 01_skadis_universal_hook_x1.stl
  - Vertical drop stem extends cleanly down to 60.0 mm flush against the SKADIS board before bending forward:
      * Gives generous headroom below the clip so items hang freely without hitting neighboring slots
      * Nearly doubles the anti-tilt support lever arm against the board (cuts pull-out force on top hook ~40%!)
  - Smooth all-around 3D rounding (45-deg printable bottom chamfer + R0.65 top fillet), 100% flat support-free print!

Exports:
  - out/05_skadis_hook_short_25mm_x1.stl   : Single 25 x 60 mm short hook (~3.0 g)
  - out/07_skadis_hook_medium_45mm_x1.stl  : Single 45 x 60 mm medium hook (~4.1 g)
  - out/08_skadis_hook_long_95mm_x1.stl    : Single 95 x 60 mm long hook (~7.2 g)
  - out/skadis_daily_hooks_preview.glb     : 3D family preview

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/skadis-universal-hook/src/build_skadis_daily_hooks.py
"""

import os
import sys
import math
import numpy as np
import manifold3d as m3d
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import build_skadis_hook as base

OUT_DIR = base.OUT_DIR
REFS_DIR = base.REFS_DIR


def fillet_polyline_2d(pts: list[tuple[float, float]], radii: list[float], n_arc: int = 16) -> list[tuple[float, float]]:
    """
    Smoothly fillet interior corners of an open 2D polyline using exact tangent circular arcs.
    pts[0] and pts[-1] are kept exact; radii[i] applies to vertex pts[i] (0 = sharp/keep).
    """
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        r = radii[i]
        p_prev = np.array(pts[i - 1], dtype=np.float64)
        p_curr = np.array(pts[i], dtype=np.float64)
        p_next = np.array(pts[i + 1], dtype=np.float64)
        if r <= 1e-4:
            out.append(tuple(p_curr))
            continue
        v1 = p_prev - p_curr
        v2 = p_next - p_curr
        l1 = np.linalg.norm(v1)
        l2 = np.linalg.norm(v2)
        u1 = v1 / l1
        u2 = v2 / l2
        dot = float(np.clip(np.dot(u1, u2), -0.9999, 0.9999))
        ang = math.acos(dot)
        t_dist = r / math.tan(ang / 2.0)
        t_dist = min(t_dist, 0.48 * l1, 0.48 * l2)
        r_eff = t_dist * math.tan(ang / 2.0)
        p1 = p_curr + u1 * t_dist
        p2 = p_curr + u2 * t_dist
        bis = u1 + u2
        bis = bis / np.linalg.norm(bis)
        c_dist = r_eff / math.sin(ang / 2.0)
        center = p_curr + bis * c_dist
        a1 = math.atan2(p1[1] - center[1], p1[0] - center[0])
        a2 = math.atan2(p2[1] - center[1], p2[0] - center[0])
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        for a in np.linspace(a1, a1 + da, n_arc):
            out.append((float(center[0] + r_eff * math.cos(a)), float(center[1] + r_eff * math.sin(a))))
    out.append(pts[-1])
    return out


def daily_hook_profile_2d_pts(
    total_h_mm: float,
    reach_mm: float,
    stem_t: float,
    root_arm_h: float,
    tip_arm_h: float,
    lip_up_h: float,
    root_fillet_r: float,
    inner_bend_r: float,
    outer_bend_r: float,
    back_bend_r: float,
    upward_deg: float = 2.0,
) -> list[tuple[float, float]]:
    """
    Build exact 2D profile in image coordinates (X in [0, total_h_mm] top->bottom, Y=10.10 board front face,
    Y < 10.10 protruding FORWARD away from SKADIS board!):
      - X = 0.0 .. 36.45 mm   : 100% UNCHANGED double-slot snap-lock back contour!
      - X = 36.45 .. 60.0 mm  : Sleek vertical drop stem flush on the SKADIS board (Y = 10.10),
                                then sweeping smoothly forward at X = 60.0 mm into the IKEA-style hook!
    """
    y_board = base.SPINE_DEPTH          # 10.10 mm (SKADIS board front surface)
    y_stem_front = y_board - stem_t     # Front face of vertical drop stem
    x_clip_bot = base.TOTAL_LEN         # 36.45 mm (bottom of unchanged SKADIS snap-lock clip)
    x_bot = total_h_mm                  # 60.00 mm (official IKEA SKADIS 6.0 cm hook height!)

    # =========================================================================
    # A. 100% UNCHANGED BACK SNAP-LOCK CONTOUR (X = 0..36.45 mm)
    # =========================================================================
    back_pts = []
    # Lower snap-arm outer wall & rounded detent bulb (EXACT match!)
    back_pts += base.arc_pts(base.SNAP_TIP_CX, base.SNAP_TIP_CY, base.SNAP_TIP_R, 0, 195, 28)
    p_start = back_pts[-1]
    back_pts += base.bezier_pts(p_start, (32.65, 15.2), (32.95, 13.0), (32.75, 11.8), 16)[1:]
    back_pts += base.bezier_pts((32.75, 11.8), (32.55, 10.6), (31.90, y_board), (30.50, y_board), 16)[1:]
    # Semicircular 5.0 mm SKADIS board pocket (EXACT match!)
    r_board = base.BOARD_GAP / 2.0
    back_pts += base.arc_pts(base.JHOOK_POCKET_CX, y_board + r_board, r_board, -90, -270, 28)
    # Upper J-hook rounded nose (EXACT match!)
    r_nose = base.JHOOK_ARM_H / 2.0
    y_back_max = y_board + base.BOARD_GAP + base.JHOOK_ARM_H
    back_pts += base.arc_pts(base.JHOOK_NOSE_CX, y_board + base.BOARD_GAP + r_nose, r_nose, -90, 90, 28)
    # Top-back rounded corner (EXACT match!)
    back_pts += base.arc_pts(2.20, y_back_max - 2.20, 2.20, 90, 180, 16)
    # Top-front rounded corner into vertical stem front face (Y = y_stem_front)
    r_top_front = 2.0
    back_pts += base.arc_pts(r_top_front, y_stem_front + r_top_front, r_top_front, 180, 270, 14)

    # =========================================================================
    # B. IKEA-STYLE VERTICAL DROP STEM (down to X = 60 mm) -> SMOOTH FORWARD BEND!
    # =========================================================================
    y_front = y_board - reach_mm
    r_tip = tip_arm_h / 2.0
    y_tip_inner = y_front + tip_arm_h

    # Top resting surface of hook arm rises gently UPWARD (-X) by upward_deg toward the tip
    run_y = max(2.0, y_stem_front - y_tip_inner)
    dx_top_rise = run_y * math.tan(math.radians(upward_deg))

    x_top_root = x_bot - root_arm_h
    x_top_bend = x_top_root - dx_top_rise
    x_bot_front = x_top_bend + tip_arm_h

    # Upturned tip nose center
    x_tip_center = x_top_bend - (lip_up_h - r_tip)
    y_tip_center = y_front + r_tip

    # 1. Inner cradle path: straight down vertical drop stem -> smooth inner bend -> top of arm -> upturned lip
    inner_poly = [
        (r_top_front,  y_stem_front),
        (x_top_root,   y_stem_front),
        (x_top_bend,   y_tip_inner),
        (x_tip_center, y_tip_inner),
    ]
    inner_filleted = fillet_polyline_2d(
        inner_poly,
        [0.0, root_fillet_r, inner_bend_r, 0.0],
        n_arc=18,
    )

    # 2. Semicircular rounded nose at top of upturned lip
    tip_arc = base.arc_pts(x_tip_center, y_tip_center, r_tip, 90, 270, 24)

    # 3. Outer underside path: down front tip -> outer bend -> underside of arm -> smooth back-bottom bend ->
    #    straight UP the SKADIS board face (Y = y_board) from X = 60.0 to X = 36.45 -> out to lower snap-arm (36.45, 17.9)!
    outer_poly = [
        (x_tip_center, y_front),
        (x_bot_front,  y_front),
        (x_bot,        y_board),
        (x_clip_bot,   y_board),
        (x_clip_bot,   base.SNAP_TIP_CY),
    ]
    outer_filleted = fillet_polyline_2d(
        outer_poly,
        [0.0, outer_bend_r, back_bend_r, 1.5, 0.0],
        n_arc=18,
    )

    pts = back_pts + inner_filleted[1:] + tip_arc[1:] + outer_filleted[1:-1]

    # Flip Y -> -Y and enforce strictly CCW winding for manifold3d
    ccw = []
    for x, y in pts:
        p = (float(x), float(-y))
        if not ccw or math.hypot(p[0] - ccw[-1][0], p[1] - ccw[-1][1]) > 1e-4:
            ccw.append(p)
    if math.hypot(ccw[0][0] - ccw[-1][0], ccw[0][1] - ccw[-1][1]) < 1e-4:
        ccw.pop()
    arr = np.asarray(ccw)
    area2 = np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1])
    if area2 < 0:
        ccw.reverse()
    return ccw


def build_daily_hook(**kwargs) -> m3d.Manifold:
    prof = daily_hook_profile_2d_pts(**kwargs)
    cs = m3d.CrossSection([prof])
    return base.build_smooth_rounded_extrusion(cs, base.HOOK_THICK, base.BOT_CHAMFER_H, base.TOP_FILLET_R)


SPECS = {
    # Exact 25 x 60 mm matching IKEA 203.208.02 (5-pack) — sleek continuous J-hook drop!
    "short_25mm": dict(
        total_h_mm=60.0, reach_mm=25.0, stem_t=5.5,
        root_arm_h=6.6, tip_arm_h=5.4, lip_up_h=12.5,
        root_fillet_r=5.2, inner_bend_r=4.2, outer_bend_r=8.5, back_bend_r=9.0, upward_deg=2.0,
    ),
    # Versatile 45 x 60 mm everyday depth — cables, tape, scissors, pliers
    "medium_45mm": dict(
        total_h_mm=60.0, reach_mm=45.0, stem_t=6.0,
        root_arm_h=8.2, tip_arm_h=5.8, lip_up_h=13.5,
        root_fillet_r=7.5, inner_bend_r=4.5, outer_bend_r=9.0, back_bend_r=9.5, upward_deg=2.0,
    ),
    # Exact 95 x 60 mm matching IKEA 503.356.18 (2-pack) — headphones, tape rolls, large tools!
    "long_95mm": dict(
        total_h_mm=60.0, reach_mm=95.0, stem_t=7.0,
        root_arm_h=11.5, tip_arm_h=6.4, lip_up_h=15.0,
        root_fillet_r=11.0, inner_bend_r=5.0, outer_bend_r=10.0, back_bend_r=10.5, upward_deg=1.5,
    ),
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    def export_stl(man, name):
        bb = man.bounding_box()
        m_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        tm = base.manifold_to_trimesh(m_c)
        assert tm.is_watertight, f"{name} is NOT watertight!"
        path = os.path.join(OUT_DIR, name)
        tm.export(path)
        ext = tm.extents
        m_g = base.estimate_pla_mass_g(tm)
        print(f"Exported {name:34s} | {ext[0]:5.2f} x {ext[1]:5.2f} x {ext[2]:4.2f} mm | "
              f"vol={tm.volume/1000:5.2f} cm3 | est(solid PLA)={m_g:4.1f}g | watertight={tm.is_watertight}")
        return tm

    h_short = build_daily_hook(**SPECS["short_25mm"])
    h_med = build_daily_hook(**SPECS["medium_45mm"])
    h_long = build_daily_hook(**SPECS["long_95mm"])

    tm_s = export_stl(h_short, "05_skadis_hook_short_25mm_x1.stl")
    tm_m = export_stl(h_med, "07_skadis_hook_medium_45mm_x1.stl")
    tm_l = export_stl(h_long, "08_skadis_hook_long_95mm_x1.stl")

    # Export family preview GLB
    glb = trimesh.Scene()
    for name, m, dx, col in [
        ("short_25mm",  tm_s.copy(), -70.0, [238, 240, 244, 255]),
        ("medium_45mm", tm_m.copy(),   0.0, [205, 218, 232, 255]),
        ("long_95mm",   tm_l.copy(), +70.0, [130, 158, 190, 255]),
    ]:
        m.apply_translation([dx, 0.0, 0.0])
        m.visual.vertex_colors = np.tile(np.array(col, dtype=np.uint8), (len(m.vertices), 1))
        glb.add_geometry(m, node_name=name)
    glb_path = os.path.join(OUT_DIR, "skadis_daily_hooks_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
