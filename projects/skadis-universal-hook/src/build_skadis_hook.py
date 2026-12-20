#!/usr/bin/env python3
"""
Parametric IKEA SKADIS Universal Snap-Lock Hook ("40 50" Spec)
Reverse-engineered from caliper measurements to ±0.05 mm accuracy with smooth all-around fillets.

What "40 50" means:
  - 40 -> 4.0 mm hook width/thickness (slides smoothly into SKADIS 5.0 mm wide slots & accessory rear slots)
  - 50 -> 5.0 mm IKEA SKADIS board thickness (exact 5.0 mm semicircular board-clamp pocket)

Key Mechanical Features:
  - Double-slot SKADIS snap-lock (36.45 mm total height):
      * Upper J-hook passes through upper SKADIS slot and seats onto the 5.0 mm board
      * Lower flexible curved snap-arm clicks into the lower SKADIS slot (26.8 mm detent span across
        the 25.0 mm MDF bridge + 2x 1.0 mm rounded slot-end offset -> crisp wobble-free snap!)
  - Front upward-pointing accessory catch hook (3.3 mm slot gap, 10.1 mm spine depth, 14.0 mm step height):
      * Allows modular SKADIS bins/holders with a matching 4.4 mm rear vertical slot to slide on & lock
  - Print-side-down 3D edge rounding:
      * Bottom face: 45-deg printable chamfer-to-fillet transition (zero support, zero elephant's foot)
      * Top face: smooth multi-ring R0.65 mm rounded fillet ("四周圆滑")
      * All layer lines run continuously along the hook arms -> maximum PLA strength!

Exports:
  - out/01_skadis_universal_hook_x1.stl   : Single hook (36.45 x 20.9 x 4.0 mm, ~2.0 g PLA)
  - out/04_test_mating_socket_x1.stl      : Flat top-sealed mating receiver test block (~5-6 g PLA)
  - out/skadis_hook_preview.glb           : 3D preview

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/skadis-universal-hook/src/build_skadis_hook.py
"""

import os
import math
import numpy as np
import manifold3d as m3d
import trimesh

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm, matched to caliper ground truth)
# =============================================================================
TOTAL_LEN = 36.45         # Caliper IMG_8613: 36.45 mm
SPINE_DEPTH = 10.10       # Caliper IMG_8614: 10.15 mm (front face to SKADIS board contact wall)
BOARD_GAP = 5.00          # "50" -> 5.0 mm IKEA SKADIS board thickness (Y = 10.10 .. 15.10)
JHOOK_ARM_H = 5.80        # Upper J-hook arm height (Y = 15.10 .. 20.90) -> total width 20.90 mm
STEP_Y = 6.90             # Front recessed shoulder height -> 20.90 - 6.90 = 14.00 mm (IMG_8612: 13.96, IMG_8615: 14.07)
HOOK_THICK = 4.00         # "40" -> 4.0 mm nominal thickness (prints ~4.05-4.14 mm on PEI)

# Front accessory catch hook (upward-pointing lip at X = 9.65 .. 15.35, Y = 0.0 .. 6.90)
FRONT_SLOT_GAP = 3.30     # Y = 3.60 .. 6.90 (R = 1.65 mm inner pocket)
FRONT_LIP_H = 3.60        # Y = 0.00 .. 3.60 (R = 1.80 mm rounded nose)
FRONT_NOSE_CX = 11.45     # Nose tip at X = 11.45 - 1.80 = 9.65 mm
FRONT_POCKET_CX = 13.70   # Inner pocket apex at X = 13.70 + 1.65 = 15.35 mm

# Upper J-hook & lower snap-lock arm
JHOOK_POCKET_CX = 7.50    # Semicircle inner tangent at X = 7.50 - 2.50 = 5.00 mm (5.0 mm left bar)
JHOOK_NOSE_CX = 8.15      # Rounded nose tip at X = 8.15 + 2.90 = 11.05 mm (< 15 mm SKADIS slot!)
SNAP_TIP_CX = 34.05       # Lower snap-arm rounded bulb center (R = 2.40 -> X_max = 36.45, Y_max = 20.30)
SNAP_TIP_CY = 17.90
SNAP_TIP_R = 2.40

# Smooth 3D all-around edge rounding (printable without supports!)
BOT_CHAMFER_H = 0.55      # Bottom 45-deg printable chamfer-fillet height
TOP_FILLET_R = 0.65       # Top smooth rounded edge fillet radius
EMBOSS_LABEL = False      # Keep bed face 100% smooth & clean (no recessed text)
LABEL_DEPTH = 0.40

# Mating female receiver test block dimensions (TOP-SEALED blind pocket, LAYS FLAT on print bed for fast ~5 min print!)
SOCKET_W = 16.0           # Width (X: 5.8 mm solid side walls on each side of 4.45 mm slot)
SOCKET_D = 13.5           # Thickness (Y: 0 = SKADIS board face, +13.5 = flat front face resting on print bed!)
SOCKET_H = 39.5           # Length (V: 0 = bottom open slot entry, 37.3..39.5 = 2.2 mm SEALED top cap!)
SOCKET_SLOT_W = 4.45      # Sliding clearance for 4.00-4.14 mm hook (~0.15-0.22 mm/side)
SOCKET_SLOT_D = 10.50     # Depth clearance for 10.10-10.15 mm spine (+0.35-0.40 mm)
BRIDGE_D0 = 3.45          # Back face of sealed catch wall (+0.25 mm clear of 3.20 mm upper spine)
BRIDGE_D1 = 6.30          # Front face of sealed catch wall (2.85 mm thick inside 3.30 mm hook slot!)
BRIDGE_V0 = 22.05         # Bottom catch edge (seats snugly on hook's R1.65 saddle @ V=21.96!)
POCKET_V1 = 27.80         # Sealed roof of internal blind pocket for hook lip (+1.00 mm headroom above V=26.80!)
SPINE_V1 = 37.30          # Sealed top end of upper back spine channel (+0.85 mm headroom above V=36.45!)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")
REFS_DIR = os.path.join(PROJECT_DIR, "refs")


# =============================================================================
# 2. 2D CONTOUR & SMOOTH 3D FILLET HELPERS
# =============================================================================
def arc_pts(cx, cy, r, a0_deg, a1_deg, n=24):
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angs]


def bezier_pts(p0, p1, p2, p3, n=20):
    ts = np.linspace(0.0, 1.0, n)
    pts = []
    for t in ts:
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def hook_profile_2d_pts() -> list[tuple[float, float]]:
    """
    Exact 2D profile in image coordinates (X in [0, 36.45], Y in [0, 20.90], Y downward),
    then flipped to standard mathematical CCW (X, -Y) for manifold3d.
    """
    pts = []
    # 1. Top-right corner of main spine (R=1.75)
    pts += arc_pts(TOTAL_LEN - 1.75, 1.75, 1.75, -90, 0, 16)
    # 2. Right outer wall down to lower snap-arm rounded tip (bulb R=2.40)
    #    From 0 deg (X=36.45, Y=17.90) around bottom (Y=20.30) to 195 deg (detent X=31.73, Y=17.28)
    pts += arc_pts(SNAP_TIP_CX, SNAP_TIP_CY, SNAP_TIP_R, 0, 195, 28)
    # 3. Inner curved snap waist curving cleanly into horizontal board spine Y = SPINE_DEPTH (10.10)
    p_start = pts[-1]
    pts += bezier_pts(p_start, (32.65, 15.2), (32.95, 13.0), (32.75, 11.8), 16)[1:]
    pts += bezier_pts((32.75, 11.8), (32.55, 10.6), (31.90, SPINE_DEPTH), (30.50, SPINE_DEPTH), 16)[1:]
    # 4. Horizontal board-contact wall -> semicircular 5.0 mm SKADIS board pocket (Y = 10.10 .. 15.10)
    r_board = BOARD_GAP / 2.0
    pts += arc_pts(JHOOK_POCKET_CX, SPINE_DEPTH + r_board, r_board, -90, -270, 28)
    # 5. Upper J-hook rounded nose (Y = 15.10 .. 20.90, R = 2.90)
    r_nose = JHOOK_ARM_H / 2.0
    y_bot = SPINE_DEPTH + BOARD_GAP + JHOOK_ARM_H
    pts += arc_pts(JHOOK_NOSE_CX, SPINE_DEPTH + BOARD_GAP + r_nose, r_nose, -90, 90, 28)
    # 6. Bottom-left rounded corner (R = 2.20)
    pts += arc_pts(2.20, y_bot - 2.20, 2.20, 90, 180, 16)
    # 7. Left vertical wall up to top-left shoulder corner (R = 1.05 -> Y = STEP_Y)
    pts += arc_pts(1.05, STEP_Y + 1.05, 1.05, 180, 270, 14)
    # 8. Horizontal shoulder shelf -> semicircular inner pocket of front catch hook (Y = 6.90 .. 3.60)
    r_fslot = FRONT_SLOT_GAP / 2.0
    pts += arc_pts(FRONT_POCKET_CX, STEP_Y - r_fslot, r_fslot, 90, -90, 24)
    # 9. Front catch hook rounded nose (Y = 3.60 .. 0.00, R = 1.80)
    r_flip = FRONT_LIP_H / 2.0
    pts += arc_pts(FRONT_NOSE_CX, r_flip, r_flip, 90, 270, 24)

    # Deduplicate near-identical consecutive points & flip Y -> -Y so winding is CCW in XY plane!
    ccw = []
    for x, y in pts:
        p = (float(x), float(-y))
        if not ccw or math.hypot(p[0] - ccw[-1][0], p[1] - ccw[-1][1]) > 1e-4:
            ccw.append(p)
    if math.hypot(ccw[0][0] - ccw[-1][0], ccw[0][1] - ccw[-1][1]) < 1e-4:
        ccw.pop()
    # Ensure strictly CCW (positive signed area) for manifold3d CrossSection
    arr = np.asarray(ccw)
    area2 = np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1])
    if area2 < 0:
        ccw.reverse()
    return ccw


def make_digit_strokes(ch: str) -> list[list[tuple[float, float]]]:
    """Clean 7-segment-style rounded block strokes in normalized [0..1] x [0..1] box."""
    # Coordinates: x in [0, 1] left-to-right, y in [0, 1] bottom-to-top
    if ch == "4":
        return [
            [(0.15, 1.0), (0.15, 0.48), (0.95, 0.48)],
            [(0.72, 1.0), (0.72, 0.0)],
        ]
    if ch == "0":
        return [
            [(0.15, 0.15), (0.15, 0.85), (0.28, 0.98), (0.72, 0.98), (0.85, 0.85),
             (0.85, 0.15), (0.72, 0.02), (0.28, 0.02), (0.15, 0.15)],
        ]
    if ch == "5":
        return [
            [(0.85, 0.96), (0.18, 0.96), (0.18, 0.54), (0.72, 0.54), (0.85, 0.42),
             (0.85, 0.14), (0.72, 0.02), (0.15, 0.02)],
        ]
    return []


def build_label_cutout(text: str, x_center: float, y_center: float, char_w: float, char_h: float, stroke_r: float, depth: float) -> m3d.Manifold:
    """
    Build recessed bottom-face label (mirrored along X so it reads cleanly when looking at Z=0 bottom face,
    matching IMG_8612 / IMG_8613!).
    """
    # In IMG_8613 (looking directly at bottom face Z=0):
    # "40 50" runs horizontally along the spine at X in [16.5 .. 33.5], Y_img in [1.5 .. 7.5] -> Y_math in [-7.5 .. -1.5]
    # Note: looking at Z=0 from -Z flips X relative to looking from +Z, and text in IMG_8613 reads upside-down
    # (from right-to-left: "40 50" oriented upright when hook stands vertically with J-hook at bottom-right!).
    parts = []
    # Lay out characters along X in local text frame, then rotate 180 deg to match IMG_8613!
    spacing = char_w * 1.28
    # Positions for "4", "0", " ", "5", "0"
    chars = list(text)
    offsets = []
    cur = 0.0
    for c in chars:
        if c == " ":
            cur += char_w * 0.55
        else:
            offsets.append((c, cur))
            cur += spacing
    total_w = cur - (spacing - char_w)

    for c, ox in offsets:
        strokes = make_digit_strokes(c)
        for st in strokes:
            for k in range(len(st) - 1):
                p0, p1 = st[k], st[k + 1]
                x0 = (ox + p0[0] * char_w) - total_w / 2.0
                y0 = (p0[1] - 0.5) * char_h
                x1 = (ox + p1[0] * char_w) - total_w / 2.0
                y1 = (p1[1] - 0.5) * char_h
                # Segment capsule in 2D via hull of two circles!
                c0 = m3d.CrossSection.circle(stroke_r, 12).translate([x0, y0])
                c1 = m3d.CrossSection.circle(stroke_r, 12).translate([x1, y1])
                parts.append((c0 + c1).hull())

    label_cs = parts[0]
    for p in parts[1:]:
        label_cs = label_cs + p
    # Mirror X so it reads normally from Z=0 bottom face, rotate 180 deg to match IMG_8613 orientation
    label_cs = label_cs.mirror([1.0, 0.0]).rotate(180.0).translate([x_center, y_center])
    return m3d.Manifold.extrude(label_cs, depth + 0.1).translate([0.0, 0.0, -0.05])


def build_smooth_rounded_extrusion(cs: m3d.CrossSection, height: float, bot_chamfer: float, top_fillet: float) -> m3d.Manifold:
    """
    Create a super-smooth, 100% watertight, all-around rounded 3D extrusion from any arbitrary 2D CrossSection
    using fine smooth bevel/fillet slices (45-deg printable bottom edge + smooth R top edge).
    Because each bevel slice is only ~0.06 mm tall (smaller than 0.16 mm FDM layer height!),
    the resulting printed surface is completely glass-smooth!
    """
    slabs = []

    # 1. Bottom printable 45-deg chamfer-to-fillet transition (Z = 0 .. bot_chamfer)
    #    Starts at 45 deg from bed (zero overhang issues!), eases smoothly into vertical wall!
    n_bot = 10
    zs_b = np.linspace(0.0, bot_chamfer, n_bot + 1)
    for k in range(n_bot):
        z0, z1 = zs_b[k], zs_b[k + 1]
        zm = 0.5 * (z0 + z1)
        # Smoothly blend slope from 45 deg at z=0 to vertical (0 deg) at z=bot_chamfer:
        # u = zm / bot_chamfer in [0, 1]; inset = bot_chamfer * 0.72 * (1 - u)^1.65 (slope at u=0 is 1.18 -> ~40 deg overhang!)
        u = zm / bot_chamfer
        ins = bot_chamfer * 0.68 * ((1.0 - u) ** 1.55)
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        pad_lo = 0.0 if k == 0 else 0.015
        pad_hi = 0.015
        slabs.append(m3d.Manifold.extrude(cs_k, (z1 - z0) + pad_lo + pad_hi).translate([0.0, 0.0, z0 - pad_lo]))

    # 2. Vertical straight core (Z = bot_chamfer .. height - top_fillet)
    z_mid_lo = bot_chamfer
    z_mid_hi = height - top_fillet
    slabs.append(m3d.Manifold.extrude(cs, (z_mid_hi - z_mid_lo) + 0.03).translate([0.0, 0.0, z_mid_lo - 0.015]))

    # 3. Top smooth circular fillet (Z = height - top_fillet .. height)
    n_top = 12
    for k in range(n_top):
        th0 = (math.pi / 2.0) * (k / n_top)
        th1 = (math.pi / 2.0) * ((k + 1) / n_top)
        thm = 0.5 * (th0 + th1)
        z0 = z_mid_hi + top_fillet * math.sin(th0)
        z1 = z_mid_hi + top_fillet * math.sin(th1)
        ins = top_fillet * (1.0 - math.cos(thm))
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        pad_lo = 0.015
        pad_hi = 0.0 if k == n_top - 1 else 0.015
        slabs.append(m3d.Manifold.extrude(cs_k, (z1 - z0) + pad_lo + pad_hi).translate([0.0, 0.0, z0 - pad_lo]))

    res = slabs[0]
    for s in slabs[1:]:
        res = res + s
    return res


def build_universal_hook() -> m3d.Manifold:
    profile = hook_profile_2d_pts()
    cs = m3d.CrossSection([profile])
    body = build_smooth_rounded_extrusion(cs, HOOK_THICK, BOT_CHAMFER_H, TOP_FILLET_R)

    if EMBOSS_LABEL:
        # Place recessed "40 50" along the flat spine on the Z=0 bottom face (matching IMG_8612 / IMG_8613!)
        # In XY coords: spine is X in [15.5 .. 35.0], Y in [-9.0 .. -1.0] -> center at (25.5, -4.8)
        label = build_label_cutout("40 50", x_center=25.5, y_center=-4.7, char_w=2.9, char_h=5.2, stroke_r=0.42, depth=LABEL_DEPTH)
        body = body - label

    return body


def build_mating_socket_test() -> tuple[m3d.Manifold, m3d.Manifold]:
    """
    Top-sealed blind-pocket mating receiver test block (16 x 39.5 x 13.5 mm flat on bed, ~5-6 g sliced PLA!).
    Exact negative cavity matching the real sealed-top SKADIS bin:
      - Lower entry slot (V in [0, 22.05], D in [0, 10.50]): open at bottom & back
      - Internal blind pocket (V in [22.05, 27.80], D in [6.30, 10.50]): houses ONLY the hook's upward catch lip!
      - Upper shallow back channel (V in [22.05, 37.30], D in [0, 3.45]): houses ONLY the hook's recessed upper spine!
      - Everything above V=27.80 (front) & V=37.30 (top cap) is 100% SEALED SOLID!

    Returns:
      (socket_upright, socket_flat_for_print)
      - socket_upright: SKADIS world coords (X in [-8,8], Y=0 board face..13.5 front, Z=0 bottom..39.5 sealed top)
      - socket_flat_for_print: rotated flat on its solid front face (Z_bed = 0..13.5 mm -> 3x faster ~5 min print,
        100% support-free with just a single 4.45 mm horizontal bridge!)
    """
    # 1. Outer block built in FLAT-ON-BED coordinates first (X in [-8,8], Y_len in [0,39.5], Z_bed in [0,13.5])
    #    so outer corners & top/bottom edges are smoothly rounded for comfortable handling!
    w2 = SOCKET_W / 2.0
    r_c = 2.2
    plan_pts = []
    plan_pts += arc_pts( w2 - r_c, r_c,            r_c, -90,   0, 12)
    plan_pts += arc_pts( w2 - r_c, SOCKET_H - r_c, r_c,   0,  90, 12)
    plan_pts += arc_pts(-w2 + r_c, SOCKET_H - r_c, r_c,  90, 180, 12)
    plan_pts += arc_pts(-w2 + r_c, r_c,            r_c, 180, 270, 12)
    plan_cs = m3d.CrossSection([plan_pts])
    body_flat = build_smooth_rounded_extrusion(plan_cs, SOCKET_D, bot_chamfer=0.45, top_fillet=0.50)

    # Rotate into upright SKADIS world coords to subtract exact negative hook cavity cleanly:
    # (x, y_len, z_bed) -> rotate(+90, X): (x, -z_bed, y_len) -> translate(0, +SOCKET_D, 0):
    #   Y = SOCKET_D - z_bed (Y=0 at z_bed=13.5 [back face], Y=13.5 at z_bed=0 [front face])
    #   Z = y_len (0 = bottom entry, 39.5 = sealed top!)
    body_upright = body_flat.rotate([90.0, 0.0, 0.0]).translate([0.0, SOCKET_D, 0.0])

    # 2. Exact sealed-top negative cavity profile in YZ plane (Y = depth from SKADIS board, Z = height V from bottom):
    #    Trace the exact L+pocket cutout cleanly in YZ, then extrude across X in [-SOCKET_SLOT_W/2, +SOCKET_SLOT_W/2]!
    cavity_yz = [
        (-1.0,          -1.0),          # Open bottom-back entry
        (SOCKET_SLOT_D, -1.0),          # Lower slot full depth (10.50 mm)
        (SOCKET_SLOT_D, POCKET_V1),     # Up through internal blind pocket to sealed pocket roof (27.80 mm)
        (BRIDGE_D1,     POCKET_V1),     # Sealed pocket roof back to catch wall front face (6.30 mm)
        (BRIDGE_D1,     BRIDGE_V0),     # Down front of catch wall to catch saddle edge (22.05 mm)
        (BRIDGE_D0,     BRIDGE_V0),     # Across bottom of catch wall to back face (3.45 mm)
        (BRIDGE_D0,     SPINE_V1),      # Up shallow upper spine channel to sealed top cap (37.30 mm)
        (-1.0,          SPINE_V1),      # Out to open back face (Y=0)
    ]
    cav_cs = m3d.CrossSection([cavity_yz])
    # Map (x_cs=Y, y_cs=Z, z_ext=X) -> rotate(90, X) -> (Y, -X, Z) -> rotate(90, Z) -> (X, Y, Z)
    cav_man = m3d.Manifold.extrude(cav_cs, SOCKET_SLOT_W).translate([0.0, 0.0, -SOCKET_SLOT_W / 2.0])
    cav_man = cav_man.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])

    # Subtle 0.45 mm entry bevel along the open back mouth (Y=0) so the hook glides in smoothly
    bevel_yz = [
        (-0.5, -1.0),
        ( 0.5, -1.0),
        ( 0.5, SPINE_V1 + 0.4),
        (-0.5, SPINE_V1 + 0.4),
    ]
    bev_cs = m3d.CrossSection([bevel_yz])
    bev_w = SOCKET_SLOT_W + 0.70
    bev_man = m3d.Manifold.extrude(bev_cs, bev_w).translate([0.0, 0.0, -bev_w / 2.0])
    bev_man = bev_man.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])

    socket_upright = body_upright - cav_man - bev_man
    # Rotate back to FLAT-ON-BED orientation (solid front face at Z_bed=0, open slot facing UP at Z_bed=13.5 mm!)
    socket_flat = socket_upright.translate([0.0, -SOCKET_D, 0.0]).rotate([-90.0, 0.0, 0.0])
    return socket_upright, socket_flat


def verify_mating_kinematics(hook: m3d.Manifold, socket_upright: m3d.Manifold):
    """Verify mathematically ZERO interference during seating (dZ=0, 2.5, 5.5) AND forward pull-off (dZ=5.5, dY=0..12)."""
    hook_upright = hook.rotate([0.0, 90.0, 0.0]).translate([-HOOK_THICK / 2.0, SPINE_DEPTH, TOTAL_LEN])
    for dz, dy in [(0.0, 0.0), (2.5, 0.0), (5.5, 0.0), (5.5, 4.0), (5.5, 8.0), (5.5, 12.0)]:
        # Raising socket by +dz and pulling it forward by +dy == shifting hook by (-dy, -dz)
        inter = (hook_upright.translate([0.0, -dy, -dz]) ^ socket_upright)
        vol = inter.volume()
        print(f"Kinematic clearance check @ lift dZ={dz:3.1f} mm, pull dY={dy:4.1f} mm: overlap_vol = {vol:.4f} mm3")
        assert vol < 1e-3, f"Collision detected at (dZ={dz}, dY={dy})! overlap={vol}"
    return hook_upright


def manifold_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    return trimesh.Trimesh(
        vertices=np.array(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.array(mesh.tri_verts, dtype=np.int64),
        process=False,
    )


def estimate_pla_mass_g(tm: trimesh.Trimesh, rho=1.24):
    # At 4.0 mm thick with 4 walls (1.68 mm per side), this hook prints essentially 100% solid perimeters!
    return abs(tm.volume) / 1000.0 * rho


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    hook = build_universal_hook()

    def export_stl(man, name):
        bb = man.bounding_box()
        m_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        tm = manifold_to_trimesh(m_c)
        assert tm.is_watertight, f"{name} is NOT watertight!"
        path = os.path.join(OUT_DIR, name)
        tm.export(path)
        ext = tm.extents
        m_g = estimate_pla_mass_g(tm)
        print(f"Exported {name:34s} | {ext[0]:5.2f} x {ext[1]:5.2f} x {ext[2]:4.2f} mm | "
              f"vol={tm.volume/1000:5.2f} cm3 | est(solid PLA)={m_g:4.1f}g | watertight={tm.is_watertight}")
        return tm

    tm_x1 = export_stl(hook, "01_skadis_universal_hook_x1.stl")

    socket_upright, socket_flat = build_mating_socket_test()
    hook_upright = verify_mating_kinematics(hook, socket_upright)
    export_stl(socket_flat, "04_test_mating_socket_x1.stl")

    # Export GLB preview (assembled hook + mating test socket!)
    glb = trimesh.Scene()
    tm_hu = manifold_to_trimesh(hook_upright)
    tm_so = manifold_to_trimesh(socket_upright)
    for name, m, col in [("hook_seated", tm_hu, [75, 115, 165, 255]), ("mating_socket", tm_so, [235, 238, 242, 255])]:
        m.visual.vertex_colors = np.tile(np.array(col, dtype=np.uint8), (len(m.vertices), 1))
        glb.add_geometry(m, node_name=name)
    glb_path = os.path.join(OUT_DIR, "skadis_hook_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
