#!/usr/bin/env python3
"""
Compact Clip-On Front Anti-Slide Hook for the Bambu Lab X2D AMS Top Mount
Snaps right over the existing red front rail (32.0 x 14.2 mm) and hooks over the X2D top-front bezel,
maintaining >= 5 cm (52.0 mm) front clearance for the tilting touchscreen & top-glass knob while
preventing fore-aft creep during high-speed CoreXY printing.

Exact Dimensions (referenced directly from build_mount.py):
  - Front clearance gap (X2D front panel -> front of AMS rail) : 52.0 mm (>= 5 cm!)
  - Red rail saddle pocket                                     : 32.4 x 14.4 mm (matches RAIL_D=32.0, RAIL_H=14.2)
  - Ultra-low-profile top bridge above rail                    : 2.6 mm thick (clears under AMS 2 Pro belly between feet!)
  - Front bezel drop lip                                       : 12.5 mm drop x 4.0 mm thick (clears X2D logo & door)
  - Hook width                                                 : 12.0 mm (~6.8 g PLA, 100% support-free flat print!)

Exports:
  - out/04_front_anti_slide_hook.stl : Single compact anti-slide hook (~6.8 g PLA; print 1 or 2)

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/x2d-ams-top-mount/src/build_front_hook.py
"""

import os
import sys
import math
import numpy as np
import manifold3d as m3d
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import build_mount as bm

OUT_DIR = bm.OUT_DIR
REFS_DIR = bm.REFS_DIR

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm)
# =============================================================================
FRONT_CLEAR_GAP = 52.0    # >= 5 cm clear distance from X2D front panel face to front face of AMS rail!
HOOK_W = 12.0             # Compact width along X (fits cleanly anywhere along rail, ~6.8 g PLA)

# X2D front bezel hook end (at Y = 0)
FRONT_LIP_DROP = 12.5     # Drops 12.5 mm down X2D front panel (clears X2D logo & front glass door)
FRONT_LIP_T = 4.0         # Sturdy front hook wall thickness
BEZEL_COVE_R = 2.0        # Concave corner relief at X2D front-top bezel edge (prevents rocking)

# Connecting spacer arm resting flat on X2D top bezel (Y = 0 .. 52.0 mm)
ARM_H = 4.6               # Low-profile flat spacer bar thickness

# Inverted U-saddle clamping over our red AMS front rail (RAIL_D = 32.0, RAIL_H = 14.2)
RAIL_CLEAR_D = 0.40       # Total front-to-back clearance (0.20 mm per side -> 32.4 mm pocket)
RAIL_CLEAR_H = 0.25       # Vertical clearance above rail (14.45 mm pocket)
SADDLE_TOP_T = 2.6        # Ultra-low-profile top strap (slips cleanly under AMS 2 Pro belly between feet!)
SADDLE_FRONT_T = 4.0      # Front jaw wall thickness (part of the 52.0 mm gap -> sits at Y = 48.0..52.0!)
SADDLE_REAR_T = 3.8       # Rear jaw wall thickness behind red rail
REAR_JAW_CLEAR_Z = 0.8    # Rear jaw stops 0.8 mm above Z=0 so it never lifts the mount off X2D

# Smooth 3D edge rounding along Print-Z (HOOK_W = 12.0 mm)
BOT_CHAMFER = 0.65
TOP_FILLET = 0.85


# =============================================================================
# 2. BUILD 2D SIDE-ELEVATION PROFILE (Y = Front->Back, Z = Down->Up)
# =============================================================================
def build_hook_2d_cs() -> m3d.CrossSection:
    """
    Coordinates in 2D profile plane (x2d = Y_front_to_back, y2d = Z_up):
      - x2d = 0.0                  : X2D front panel face (inner face of front drop lip!)
      - x2d = -FRONT_LIP_T (-4.0)  : Outer front face of hook
      - x2d = FRONT_CLEAR_GAP (52) : Front face of our red AMS rail!
      - x2d = 52 + 32.4 (84.4)     : Rear face of our red AMS rail!
      - y2d = 0.0                  : X2D top bezel resting plane!
      - y2d = RAIL_H + 0.25 (14.45): Inside top of U-saddle!
    """
    y_rail_f = FRONT_CLEAR_GAP                         # 52.0 mm (inner front jaw face -> front of red rail!)
    y_rail_b = y_rail_f + bm.RAIL_D + RAIL_CLEAR_D     # 84.4 mm (inner rear jaw face -> back of red rail!)
    y_outer_b = y_rail_b + SADDLE_REAR_T               # 88.2 mm
    y_jaw_f_out = y_rail_f - SADDLE_FRONT_T            # 48.0 mm (front of U-saddle jaw!)

    z_sad_in = bm.RAIL_H + RAIL_CLEAR_H                # 14.45 mm
    z_sad_top = z_sad_in + SADDLE_TOP_T                # 17.05 mm

    # Trace CCW starting from front-bottom rounded nose of the X2D front drop lip:
    r_tip = FRONT_LIP_T / 2.0
    pts = []

    # 1. Front drop lip bottom rounded nose (x in [-4.0 .. 0.0], z down to -12.5)
    pts += bm.arc_pts(-r_tip, -FRONT_LIP_DROP + r_tip, r_tip, 180.0, 360.0, 14)

    # 2. Inner vertical contact face against X2D front panel up to concave bezel cove relief
    pts.append((0.0, -BEZEL_COVE_R))
    cove = bm.cubic_bezier(
        (0.0, -BEZEL_COVE_R),
        (-0.7, -0.3),
        (0.3, 0.7),
        (BEZEL_COVE_R, 0.0),
        n=10,
    )
    pts.extend(cove[1:])

    # 3. Flat resting underside along X2D top bezel up to front face of red rail (Y = 52.0)
    #    Note: stop at y_rail_f and go straight UP the inner front jaw wall (with R2.8 matching rail's R3.0 fillet!)
    pts.append((y_rail_f, 0.0))

    # 4. Inner inverted U-saddle pocket hugging the 32.0 x 14.2 mm red rail:
    #    - Front upper inner corner: R2.6 (clears red rail's R3.0 front fillet comfortably!)
    #    - Rear upper inner corner : R1.4 (clears red rail's 1.6 mm rear chamfer!)
    #    - Rear jaw drops down to Z = REAR_JAW_CLEAR_Z (0.8 mm above X2D top glass)
    r_in_f = 2.4
    r_in_b = 1.4
    pts += bm.arc_pts(y_rail_f + r_in_f, z_sad_in - r_in_f, r_in_f, 180.0, 90.0, 12)
    pts += bm.arc_pts(y_rail_b - r_in_b, z_sad_in - r_in_b, r_in_b, 90.0, 0.0, 10)

    # 5. Rear jaw rounded bottom tip (width 3.8 mm, R1.9 mm nose!)
    r_rear_tip = SADDLE_REAR_T / 2.0
    pts += bm.arc_pts(y_rail_b + r_rear_tip, REAR_JAW_CLEAR_Z + r_rear_tip, r_rear_tip, 180.0, 360.0, 14)

    # 6. Outer rear vertical wall -> rounded top-back corner -> flat top strap -> rounded top-front corner
    r_top_b = 2.4
    r_top_f = 2.6
    pts += bm.arc_pts(y_outer_b - r_top_b, z_sad_top - r_top_b, r_top_b, 0.0, 90.0, 12)
    pts += bm.arc_pts(y_jaw_f_out + r_top_f, z_sad_top - r_top_f, r_top_f, 90.0, 180.0, 12)

    # 7. Smooth concave fillet transition from front jaw wall down onto the 4.6 mm spacer arm!
    r_blend = 5.0
    pts += bm.arc_pts(y_jaw_f_out - r_blend, ARM_H + r_blend, r_blend, 0.0, -90.0, 14)

    # 8. Top of spacer arm forward to rounded front-top corner above X2D bezel!
    r_front_top = 2.8
    pts += bm.arc_pts(-FRONT_LIP_T + r_front_top, ARM_H - r_front_top, r_front_top, 90.0, 180.0, 12)

    return bm.poly_to_cs(pts)


def build_front_hook() -> m3d.Manifold:
    cs = build_hook_2d_cs()
    return bm.extrude_beveled_z(cs, HOOK_W, bot_chamfer=BOT_CHAMFER, top_fillet_r=TOP_FILLET)


def verify_against_ams_rail(hook_print: m3d.Manifold):
    """
    Place our actual red AMS front rail from build_mount.py right inside the hook's U-saddle
    and mathematically verify 0.0000 mm3 collision!
    """
    # Build actual male rail half (in rail coords: X=length along printer, Y=Z_up [0..14.2], Z=depth [0..32.0] where Z=32 is front!)
    rail_raw = bm.make_rail_half(is_male=True)
    # In assembled world coords:
    #   Let X_world = along printer width (hook centered at X_world = 60.0 mm, straight flat section!)
    #   Let Y_world = front->back (0 = X2D front bezel, 52.0 = front of red rail, 84.0 = back of red rail!)
    #   Let Z_world = UP (0 = X2D top bezel, 14.2 = top of red rail!)
    # Map rail_raw (x_r, y_r=Z_up, z_r=32->0 front-to-back):
    #   rotate([90, 0, 0]): (x_r, -z_r, y_r) -> y_world = -z_r in [-32, 0] -> translate(+84.2) -> y_world in [52.2, 84.2]!
    rail_world = rail_raw.rotate([90.0, 0.0, 0.0]).translate([0.0, FRONT_CLEAR_GAP + bm.RAIL_D + RAIL_CLEAR_D / 2.0, 0.0])

    # Map hook_print (x2d=Y_world, y2d=Z_world, z_print=X_world [0..12]) -> world (X, Y, Z):
    #   rotate([90, 0, 0]): (Y, -X, Z) -> rotate([0, 0, 90]): (X, Y, Z)!
    hook_world = hook_print.translate([0.0, 0.0, -HOOK_W / 2.0]).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0]).translate([60.0, 0.0, 0.0])

    ov = (hook_world ^ rail_world).volume()
    print(f"AMS front-rail fit check (X=60 mm straight span): overlap_vol = {ov:.4f} mm3")
    assert ov < 1e-3, f"Collision with AMS front rail! overlap = {ov}"
    return hook_world, rail_world


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    hook = build_front_hook()
    verify_against_ams_rail(hook)

    bb = hook.bounding_box()
    hook_c = hook.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm = bm.manifold_to_trimesh(hook_c)
    assert tm.is_watertight, "Front anti-slide hook is NOT watertight!"

    stl_path = os.path.join(OUT_DIR, "04_front_anti_slide_hook.stl")
    tm.export(stl_path)
    ext = tm.extents
    m_4w = bm.estimate_fdm_mass_g(tm, walls=4, infill=0.25)
    m_100 = abs(tm.volume) / 1000.0 * 1.24
    print(f"Exported {os.path.basename(stl_path)} | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm | "
          f"vol={tm.volume/1000:.2f} cm3 | est PLA(4w/25%)={m_4w:.1f}g (100%={m_100:.1f}g) | watertight={tm.is_watertight}")


if __name__ == "__main__":
    main()
