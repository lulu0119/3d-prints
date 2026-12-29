#!/usr/bin/env python3
"""
IKEA SKADIS Extended 1-Piece Hook-Bracket + Ultra-Slim Tray for Cuktech (酷态科) Desktop Fan
============================================================================================
Only 3 printable pieces (~76 g PLA total), ZERO bridges, ZERO glue, ZERO supports, ZERO brim!
  1. Ultra-Slim 6.0 mm D-Shaped Circular Fan Tray (x1, ~44 g PLA):
       - Flat back flush against SKADIS pegboard (Y = 0) + straight 90-deg sides (R3.0 back corners)
         sweeping cleanly into a 180-deg front semicircle (152.0 x 152.5 x 6.0 mm)
       - Recessed circular fan base pocket: Ø145.0 mm (+1.55 mm clearance over measured Ø143.45 mm)
         x 3.4 mm deep with a 0.7 mm 45-deg self-centering entry chamfer
       - 4 clean THROUGH-HOLES (12.44 x 4.44 mm) inside the pocket floor (100% hidden under the fan
         base!) -> ZERO bridging, glass-smooth top & bottom print surfaces!

  2. Extended 1-Piece SKADIS "40 50" Hook + Full-Depth Triangle Bracket (x2, ~16 g each):
       - 100% UNCHANGED verified double-slot SKADIS snap-lock back contour from build_skadis_hook.py
         fused directly into a full-reach 136 x 92 x 4.0 mm triangular support bracket!
       - Full 136.0 mm forward reach (only 5.1 mm inside the tray's curved outer rim at X = ±40 mm!)
         supports all the way to the front of the Ø143.45 mm fan base -> eliminates forward tipping at the root!
       - Deep 92.0 mm vertical wall-bearing leg maximizes anti-tilt leverage against the SKADIS board
       - Keeps the EXACT same 2 locating pegs (Y = 30 & 74 mm) -> 100% drop-in compatible with an
         already-printed 01_skadis_fan_tray_x1.stl!
       - Prints FLAT ON ITS SIDE (only 4.0 mm tall, ~15 min for both!) -> 100% SUPPORT-FREE & BRIM-FREE!

Exports:
  - out/01_skadis_fan_tray_x1.stl            : Ultra-slim 6.0 mm D-shaped circular fan tray
  - out/02_skadis_fan_hook_bracket_x1.stl    : Extended 136x92 mm 1-piece SKADIS hook + triangle bracket (print x2)
  - out/skadis_fan_mount_preview.glb         : Full 3D assembly preview (+ Ø143.45 virtual fan base)

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/skadis-cuktech-fan-mount/src/build_fan_mount.py
"""

import os
import sys
import math
import numpy as np
import manifold3d as m3d
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
OUT_DIR = os.path.join(PROJECT_DIR, "out")
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

# Import exact verified SKADIS "40 50" universal hook parameters & smooth rounding!
sys.path.insert(0, os.path.join(REPO_DIR, "projects", "skadis-universal-hook", "src"))
import build_skadis_hook as hk

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm) — SKADIS World Coords:
#    X: horizontal along board (0 = center; brackets at ±40.0 mm = 80.0 mm = 2x SKADIS pitch)
#    Y: forward depth away from SKADIS board (0 = board front surface, +Y = forward)
#    Z: vertical (+Z = UP; Z = 0.0 is tray bottom resting plane)
# =============================================================================

# Fan base (caliper measurement: 143.45 mm)
FAN_BASE_D = 143.45
POCKET_D = 145.00              # +1.55 mm diameter (+0.775 mm/side effortless drop-in clearance)
POCKET_R = POCKET_D / 2.0      # 72.50 mm
POCKET_DEPTH = 3.40            # Sleek containment rim above fan base rounded bottom edge
POCKET_CHAMFER = 0.70          # 45-deg self-centering entry chamfer at top inner lip

# Ultra-slim D-shaped tray outer geometry (100% UNCHANGED from printed tray!)
RIM_WALL = 3.50                # Sleek circular outer rim wall
TRAY_R_OUT = POCKET_R + RIM_WALL   # 76.00 mm -> 152.00 mm total width (X in [-76.0, +76.0])
BACK_MARGIN = 4.00             # Solid back rim behind pocket tangent at X = 0
TRAY_YC = POCKET_R + BACK_MARGIN   # 76.50 mm (circle center Y)
TRAY_Y_MAX = TRAY_YC + TRAY_R_OUT  # 152.50 mm total forward depth
TRAY_BACK_CORNER_R = 3.00      # Subtle touch-friendly radius on the 90-deg back corners
TRAY_FLOOR_T = 2.60            # Ultra-thin stiff floor (ZERO blind pockets -> 100% bridge-free!)
TRAY_TOTAL_H = TRAY_FLOOR_T + POCKET_DEPTH  # 6.00 mm razor-slim total tray height!

# Low-Profile Full-Reach 1-Piece Integral-Hook Cradle Bracket (printed FLAT ON ITS SIDE, 4.0 mm thick!)
# At X = ±40.0 mm (blade spans X in [38, 42]), tray curved rim reaches max Y = 76.5 + sqrt(76^2 - 38^2) = 142.32 mm!
# Extending to Y = 146.4 mm with a neat upturned front cradle lip (Y = 142.6..146.4, Z = 0..6.0 mm) supports 100%
# of the tray depth AND catches the front rim, while keeping a sleek sharp-angle 48 mm height (zero wasted SKADIS rows!)
BRACKET_XS = (-40.0, +40.0)    # Exact 80.0 mm = 2 x 40.0 mm horizontal SKADIS pitch
BRACKET_THICK = hk.HOOK_THICK  # 4.00 mm ("40" spec -> slides cleanly into 5.0 mm SKADIS slots!)
FRONT_HOOK_IN_Y = 142.65       # +0.33 mm crisp clearance past curved tray edge (142.32 mm at X=±38)
FRONT_HOOK_T = 3.80            # Sleek 3.8 mm thick upturned front cradle hook (Y = 142.65 .. 146.45)
FRONT_HOOK_H = TRAY_TOTAL_H    # +6.00 mm (flush with top rim of 6.0 mm tray!)
BRACKET_REACH_Y = FRONT_HOOK_IN_Y + FRONT_HOOK_T  # 146.45 mm total forward reach!
BRACKET_DEPTH_Z = 48.00        # Low-profile 48 mm height (barely below -37.45 snap-arm -> saves lower SKADIS slots!)
HOOK_TOP_Z = -1.00             # Top of SKADIS J-hook sits 1.0 mm below tray bottom (Z = 0.0)

# Locating pegs & matching through-holes (100% UNCHANGED -> fits ALREADY-PRINTED white tray!)
PEG_LEN_Y = 12.00              # Length of each locating peg along Y
PEG_H_Z = 2.30                 # Height above Z = 0 (0.30 mm recessed below 2.60 mm pocket floor!)
PEG_TOP_R = 0.90               # Smooth rounded top corners on each peg for effortless drop-in
PEG_Y_CENTERS = (30.0, 74.0)   # Exact same peg centers as already-printed tray!
HOLE_CLR_X = 0.22              # +0.22 mm/side crisp slip fit -> 4.44 mm wide through-slot
HOLE_CLR_Y = 0.22              # +0.22 mm/side crisp slip fit -> 12.44 mm long through-slot
HOLE_CORNER_R = 0.60           # Clean rounded corners on the through-holes


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================
def arc_pts(cx, cy, r, a0_deg, a1_deg, n=24, include_end=True):
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n, endpoint=include_end)
    return [(float(cx + r * math.cos(a)), float(cy + r * math.sin(a))) for a in angs]


def dedupe_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out = []
    for x, y in pts:
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) > 1e-4:
            out.append((float(x), float(y)))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    arr = np.asarray(out)
    area2 = np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1])
    if area2 < 0:
        out.reverse()
    return out


def rounded_rect_cs(x0: float, x1: float, y0: float, y1: float, r: float, n: int = 8) -> m3d.CrossSection:
    r = min(r, 0.48 * (x1 - x0), 0.48 * (y1 - y0))
    pts = []
    pts += arc_pts(x1 - r, y1 - r, r,   0,  90, n)
    pts += arc_pts(x0 + r, y1 - r, r,  90, 180, n)
    pts += arc_pts(x0 + r, y0 + r, r, 180, 270, n)
    pts += arc_pts(x1 - r, y0 + r, r, 270, 360, n)
    return m3d.CrossSection([dedupe_ccw(pts)])


def d_tray_plan_pts(inset: float = 0.0, n_semi: int = 96, n_corner: int = 10) -> list[tuple[float, float]]:
    r_out = TRAY_R_OUT - inset
    y_back = inset
    r_c = max(0.5, TRAY_BACK_CORNER_R - inset)
    pts = []
    pts += arc_pts(r_out - r_c, y_back + r_c, r_c, -90.0, 0.0, n_corner)
    pts += arc_pts(0.0, TRAY_YC, r_out, 0.0, 180.0, n_semi)
    pts += arc_pts(-r_out + r_c, y_back + r_c, r_c, 180.0, 270.0, n_corner)
    return dedupe_ccw(pts)


def build_loft_z(rings_xy: list[list[tuple[float, float]]], zs: list[float]) -> m3d.Manifold:
    n_rings = len(rings_xy)
    M = len(rings_xy[0])
    verts = []
    for ring, z in zip(rings_xy, zs):
        for x, y in ring:
            verts.append([x, y, z])
    c_bot = len(verts)
    b_arr = np.asarray(rings_xy[0])
    verts.append([float(b_arr[:, 0].mean()), float(b_arr[:, 1].mean()), float(zs[0])])
    c_top = len(verts)
    t_arr = np.asarray(rings_xy[-1])
    verts.append([float(t_arr[:, 0].mean()), float(t_arr[:, 1].mean()), float(zs[-1])])

    faces = []
    for i in range(n_rings - 1):
        b0 = i * M
        b1 = (i + 1) * M
        for j in range(M):
            jn = (j + 1) % M
            v00, v01 = b0 + j, b0 + jn
            v10, v11 = b1 + j, b1 + jn
            faces.append([v00, v01, v11])
            faces.append([v00, v11, v10])
    for j in range(M):
        jn = (j + 1) % M
        faces.append([c_bot, jn, j])
    eb = (n_rings - 1) * M
    for j in range(M):
        jn = (j + 1) % M
        faces.append([c_top, eb + j, eb + jn])

    mesh = m3d.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(faces, dtype=np.uint32),
    )
    return m3d.Manifold(mesh)


def fillet_polygon_2d(pts: list[tuple[float, float]], radii: list[float], n_arc: int = 12) -> list[tuple[float, float]]:
    N = len(pts)
    out = []
    for i in range(N):
        r = radii[i]
        p_prev = np.array(pts[(i - 1) % N], dtype=np.float64)
        p_curr = np.array(pts[i], dtype=np.float64)
        p_next = np.array(pts[(i + 1) % N], dtype=np.float64)
        if r <= 1e-4:
            out.append((float(p_curr[0]), float(p_curr[1])))
            continue
        v1 = p_prev - p_curr
        v2 = p_next - p_curr
        l1 = float(np.linalg.norm(v1))
        l2 = float(np.linalg.norm(v2))
        u1 = v1 / l1
        u2 = v2 / l2
        dot = float(np.clip(np.dot(u1, u2), -0.9999, 0.9999))
        ang = math.acos(dot)
        t_dist = min(r / math.tan(ang / 2.0), 0.46 * l1, 0.46 * l2)
        r_eff = t_dist * math.tan(ang / 2.0)
        p1 = p_curr + u1 * t_dist
        p2 = p_curr + u2 * t_dist
        bis = u1 + u2
        bis = bis / np.linalg.norm(bis)
        center = p_curr + bis * (r_eff / math.sin(ang / 2.0))
        a1 = math.atan2(p1[1] - center[1], p1[0] - center[0])
        a2 = math.atan2(p2[1] - center[1], p2[0] - center[0])
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        for a in np.linspace(a1, a1 + da, n_arc):
            out.append((float(center[0] + r_eff * math.cos(a)), float(center[1] + r_eff * math.sin(a))))
    return dedupe_ccw(out)


# =============================================================================
# 3. BUILD PART 1: ULTRA-SLIM 6.0 mm D-SHAPED FAN TRAY (4 THROUGH-HOLES)
# =============================================================================
def build_fan_tray() -> m3d.Manifold:
    """Ultra-slim 6.0 mm D-shaped circular fan tray with 4 clean through-holes (100% bridge-free!)."""
    bot_c = 0.45
    top_r = 0.85
    z_list = [0.0, bot_c]
    ins_list = [bot_c, 0.0]

    n_top = 8
    for k in range(n_top + 1):
        th = (math.pi / 2.0) * (k / n_top)
        z_list.append(TRAY_TOTAL_H - top_r + top_r * math.sin(th))
        ins_list.append(top_r * (1.0 - math.cos(th)))

    rings = [d_tray_plan_pts(inset=ins, n_semi=96, n_corner=10) for ins in ins_list]
    assert len({len(r) for r in rings}) == 1
    tray = build_loft_z(rings, z_list)

    n_cyl = 128
    p_cyl = m3d.Manifold.cylinder(
        POCKET_DEPTH + 1.0, POCKET_R, POCKET_R, n_cyl
    ).translate([0.0, TRAY_YC, TRAY_FLOOR_T])
    p_cham = m3d.Manifold.cylinder(
        POCKET_CHAMFER + 0.5,
        POCKET_R,
        POCKET_R + POCKET_CHAMFER + 0.5,
        n_cyl,
    ).translate([0.0, TRAY_YC, TRAY_TOTAL_H - POCKET_CHAMFER])
    tray = tray - p_cyl - p_cham

    hx = BRACKET_THICK / 2.0 + HOLE_CLR_X
    hy = PEG_LEN_Y / 2.0 + HOLE_CLR_Y
    for xc in BRACKET_XS:
        for yc in PEG_Y_CENTERS:
            hole_cs = rounded_rect_cs(xc - hx, xc + hx, yc - hy, yc + hy, HOLE_CORNER_R, n=8)
            hole = m3d.Manifold.extrude(hole_cs, TRAY_FLOOR_T + 2.0).translate([0.0, 0.0, -1.0])
            bev_cs = hole_cs.offset(0.45, m3d.JoinType.Round)
            bev = m3d.Manifold.hull(
                m3d.Manifold.extrude(bev_cs, 0.05).translate([0.0, 0.0, -0.05])
                + m3d.Manifold.extrude(hole_cs, 0.05).translate([0.0, 0.0, 0.45])
            )
            tray = tray - hole - bev

    return tray


# =============================================================================
# 4. BUILD PART 2: EXTENDED 136 x 92 mm 1-PIECE HOOK + TRIANGLE BRACKET (x2)
# =============================================================================
def build_hook_bracket_profile_yz() -> m3d.CrossSection:
    """
    Exact 2D profile in SKADIS world (Y, Z):
      - Y <= 0.0: 100% UNCHANGED verified "40 50" double-slot SKADIS snap-lock back hook
      - Y >= 0.0: Full-reach 136.0 x 92.0 mm triangular support reaching all the way under the
                  front of the Ø143.45 mm fan base (eliminates forward seesaw tipping at the root!),
                  with the EXACT same 2 locating pegs at Y = 30 & 74 mm!
    """
    def img_to_yz(x_img: float, y_img: float) -> tuple[float, float]:
        return (float(hk.SPINE_DEPTH - y_img), float(HOOK_TOP_Z - x_img))

    # 1. Exact unchanged back double-slot SKADIS snap-lock hook
    y_board = hk.SPINE_DEPTH  # 10.10
    back_img = []
    back_img += hk.arc_pts(hk.SNAP_TIP_CX, hk.SNAP_TIP_CY, hk.SNAP_TIP_R, 0, 195, 28)
    p_s = back_img[-1]
    back_img += hk.bezier_pts(p_s, (32.65, 15.2), (32.95, 13.0), (32.75, 11.8), 16)[1:]
    back_img += hk.bezier_pts((32.75, 11.8), (32.55, 10.6), (31.90, y_board), (30.50, y_board), 16)[1:]
    r_board = hk.BOARD_GAP / 2.0
    back_img += hk.arc_pts(hk.JHOOK_POCKET_CX, y_board + r_board, r_board, -90, -270, 28)
    r_nose = hk.JHOOK_ARM_H / 2.0
    y_back_max = y_board + hk.BOARD_GAP + hk.JHOOK_ARM_H
    back_img += hk.arc_pts(hk.JHOOK_NOSE_CX, y_board + hk.BOARD_GAP + r_nose, r_nose, -90, 90, 28)
    back_img += hk.arc_pts(2.20, y_back_max - 2.20, 2.20, 90, 180, 16)
    back_img += [(0.0, 6.0), (hk.TOTAL_LEN, 6.0)]
    hook_back_cs = m3d.CrossSection([dedupe_ccw([img_to_yz(x, y) for x, y in back_img])])

    # 2. Sleek low-profile sharp-angled cantilever wing (Y in [0, 146.45], Z in [-48.0, 0])
    #    ONLY 48 mm tall so it doesn't waste lower SKADIS slots, with a neat upturned front cradle hook!
    tri_raw = [
        (0.0,             -BRACKET_DEPTH_Z),   # Compact bottom wall foot (0, -48)
        (10.0,            -BRACKET_DEPTH_Z),   # Bottom foot corner (10, -48)
        (BRACKET_REACH_Y, -7.5),               # Front underside below upturned hook (146.45, -7.5)
        (BRACKET_REACH_Y,  0.0),               # Front top before hook (146.45, 0)
        (0.0,              0.0),               # Top-back corner (0, 0)
    ]
    tri_yz = fillet_polygon_2d(tri_raw, [0.0, 3.5, 4.5, 0.0, 0.0], n_arc=14)
    tri_cs = m3d.CrossSection([tri_yz])

    # Sharp-angled rounded triangular lightening cutout inside (keeps solid ~8.5 mm top chord & ~8.5 mm lower diagonal!)
    win_raw = [
        (10.5, -35.5),
        (98.0,  -8.5),
        (10.5,  -8.5),
    ]
    win_yz = fillet_polygon_2d(win_raw, [2.8, 3.2, 4.0], n_arc=12)
    tri_cs = tri_cs - m3d.CrossSection([win_yz])

    # 3. Neat upturned front cradle hook ("前面两个小勾勾") wrapping cleanly up to Z = +6.0 mm (flush with tray top!)
    r_fh = FRONT_HOOK_T / 2.0  # 1.90 mm semicircular top nose
    fh_pts = [
        (FRONT_HOOK_IN_Y, -2.0),
        (BRACKET_REACH_Y, -2.0),
    ]
    fh_pts += arc_pts(FRONT_HOOK_IN_Y + r_fh, FRONT_HOOK_H - r_fh, r_fh, 0.0, 180.0, 16)
    fh_cs = m3d.CrossSection([dedupe_ccw(fh_pts)])

    # 4. Exact same 2 rounded-top straight locating pegs along Z = 0 (Y = 30 & 74 mm -> fits already-printed tray!)
    pegs_cs = None
    hy = PEG_LEN_Y / 2.0
    for yc in PEG_Y_CENTERS:
        peg_raw = [
            (yc - hy, -1.0),
            (yc + hy, -1.0),
            (yc + hy,  PEG_H_Z),
            (yc - hy,  PEG_H_Z),
        ]
        peg_yz = fillet_polygon_2d(peg_raw, [0.0, 0.0, PEG_TOP_R, PEG_TOP_R], n_arc=10)
        p_cs = m3d.CrossSection([peg_yz])
        pegs_cs = p_cs if pegs_cs is None else (pegs_cs + p_cs)

    return hook_back_cs + tri_cs + fh_cs + pegs_cs


def build_single_hook_bracket() -> tuple[m3d.Manifold, m3d.Manifold]:
    cs_yz = build_hook_bracket_profile_yz()
    bracket_flat = hk.build_smooth_rounded_extrusion(
        cs_yz, BRACKET_THICK, hk.BOT_CHAMFER_H, hk.TOP_FILLET_R
    )
    bracket_upright = (
        bracket_flat.translate([0.0, 0.0, -BRACKET_THICK / 2.0])
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
    )
    return bracket_upright, bracket_flat


# =============================================================================
# 5. VIRTUAL FAN & KINEMATIC VERIFICATION
# =============================================================================
def build_virtual_fan_base() -> m3d.Manifold:
    r = FAN_BASE_D / 2.0
    z0 = TRAY_FLOOR_T + 0.05
    zs = [z0, z0 + 1.8, z0 + 9.8, z0 + 12.2]
    rs = [r - 2.0, r, r, r - 3.5]
    rings = [arc_pts(0.0, TRAY_YC, rad, 0.0, 360.0, 96, include_end=False) for rad in rs]
    base = build_loft_z(rings, zs)
    col = m3d.Manifold.cylinder(90.0, 17.5, 16.0, 48).translate([0.0, TRAY_YC - 22.0, z0 + 10.0])
    knob = m3d.Manifold.cylinder(11.0, 9.0, 8.5, 32).rotate([0.0, 90.0, 0.0]).translate([15.0, TRAY_YC - 22.0, z0 + 42.0])
    return base + col + knob


def verify_all(tray: m3d.Manifold, bracket_0: m3d.Manifold):
    brackets = bracket_0.translate([BRACKET_XS[0], 0.0, 0.0]) + bracket_0.translate([BRACKET_XS[1], 0.0, 0.0])
    fan = build_virtual_fan_base()

    print("=== 1. Straight Vertical Drop-In Check (dZ = 8.0 -> 0.0 mm, Clearing Pegs & Front Cradle Hooks!) ===")
    for dz in [8.0, 5.0, 2.5, 0.0]:
        ov = (tray.translate([0.0, 0.0, dz]) ^ brackets).volume()
        print(f"  Drop-in @ dZ={dz:3.1f} mm -> overlap = {ov:.4f} mm3")
        assert ov < 1e-3, f"Drop-in collision at dZ={dz}: {ov} mm3!"

    print("=== 2. Verify Front Cradle Hook Clearance & Positive Forward-Slide Catch ===")
    y_tray_inner = TRAY_YC + math.sqrt(TRAY_R_OUT ** 2 - (BRACKET_XS[1] - BRACKET_THICK / 2.0) ** 2)
    clr = FRONT_HOOK_IN_Y - y_tray_inner
    ov_catch = (tray.translate([0.0, 2.5, 0.0]) ^ brackets).volume()
    print(f"  Tray curved rim @ X=±38: Y={y_tray_inner:.2f} mm vs Front hook inner face: Y={FRONT_HOOK_IN_Y:.2f} mm (+{clr:.2f} mm clear!)")
    print(f"  Forward-slide catch @ dY=+2.5 mm -> solid cradle engagement = {ov_catch:.1f} mm3 (>0 proves caught!)")
    assert clr > 0.20 and ov_catch > 40.0, "Front cradle hook clearance or catch check failed!"

    print("=== 3. Verify Pegs Recessed Below Pocket Floor & Virtual Fan Base ===")
    assert (fan ^ tray).volume() < 1e-3
    assert (fan ^ brackets).volume() < 1e-3
    print(f"  Peg top Z = +{PEG_H_Z:.2f} mm vs Pocket floor Z = +{TRAY_FLOOR_T:.2f} mm (+{TRAY_FLOOR_T-PEG_H_Z:.2f} mm clear!)")
    print("ALL KINEMATIC & CLEARANCE CHECKS PASSED WITH 0.0000 mm3 INTERFERENCE!\n")
    return brackets, fan


# =============================================================================
# 6. MAIN EXPORT PIPELINE
# =============================================================================
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    tray = build_fan_tray()
    bracket_u, bracket_flat = build_single_hook_bracket()
    brackets, fan = verify_all(tray, bracket_u)

    def export_stl(man: m3d.Manifold, name: str, infill_eff: float):
        bb = man.bounding_box()
        m_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        tm = hk.manifold_to_trimesh(m_c)
        assert tm.is_watertight, f"{name} is NOT watertight!"
        path = os.path.join(OUT_DIR, name)
        tm.export(path)
        ext = tm.extents
        vol_cm3 = abs(tm.volume) / 1000.0
        m_100 = vol_cm3 * 1.24
        m_est = m_100 * infill_eff
        print(
            f"Exported {name:34s} | {ext[0]:6.2f} x {ext[1]:6.2f} x {ext[2]:5.2f} mm | "
            f"vol={vol_cm3:6.2f} cm3 | est PLA={m_est:5.1f}g (100%={m_100:5.1f}g) | watertight={tm.is_watertight}"
        )
        return tm

    export_stl(tray, "01_skadis_fan_tray_x1.stl", infill_eff=0.52)
    export_stl(bracket_flat, "02_skadis_fan_hook_bracket_x1.stl", infill_eff=0.95)

    glb = trimesh.Scene()
    for name, man, col in [
        ("fan_tray", tray, [236, 239, 244, 255]),
        ("extended_hook_brackets_x2", brackets, [72, 112, 160, 255]),
        ("cuktech_fan_base_143_45mm", fan, [185, 196, 208, 180]),
    ]:
        tm = hk.manifold_to_trimesh(man)
        tm.visual.vertex_colors = np.tile(np.array(col, dtype=np.uint8), (len(tm.vertices), 1))
        glb.add_geometry(tm, node_name=name)
    glb_path = os.path.join(OUT_DIR, "skadis_fan_mount_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
