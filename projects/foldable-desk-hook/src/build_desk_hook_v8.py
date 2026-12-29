#!/usr/bin/env python3
"""
TrussHook V8 Clevis (GoPro-Style 1+1+1 Double-Shear Hinge + Exposed 304 Steel M6x12 Chicago Screw)
==================================================================================================
Built at the exact V7 HD footprint (~72 x 74 mm folded ring, Ø20.9 mm eye) while upgrading the
hinge from half-lap (1+1) + printed PLA pin to a zero-eccentricity 1+1+1 GoPro-style double-shear
clevis + off-the-shelf GUWANJI 304 stainless steel M6x12 (Ø8 mm shaft) exposed-head Chicago screw:

  1. Exact Hardware Spec (GUWANJI 304 Stainless Steel Threadlocked Chamfered Hex Chicago Screw):
     - SKU: M6x12 (Ø8 mm shaft)
     - Shaft OD: 8.00 mm (internal M6 thread, male thread length 8.0 mm < 12.0 mm sleeve -> clean
       metal-to-metal bottom-out on sleeve end face!)
     - Sleeve Grip Length: 12.00 mm (excluding heads)
     - Nut Head: Ø13.10 mm x 3.00 mm (4 mm hex socket), exposed proud on Arm A lower ear
     - Bolt Head: Ø12.50 mm x 2.50 mm (4 mm hex socket), exposed proud on Arm A upper ear
     - Total assembled width across exposed heads: 12.00 + 3.00 + 2.50 = 17.50 mm
  2. Symmetric 1+1+1 GoPro-Style Clevis Z-Stack (H_Z = 11.60 mm uniform flat arm body):
     - Arm A (Upper Fork, 2 outer ears): z = [0.00, 3.20] + [8.40, 11.60] (2 x 3.20 = 6.40 mm!)
       Open center slot z = [3.20, 8.40] (5.20 mm clear)
     - Arm B (Lower Tongue, 1 center ear): z = [3.45, 8.15] (4.70 mm thick, centered at z = 5.80 mm!)
     - Two 0.25 mm sliding gaps (3.20 + 0.25 + 4.70 + 0.25 + 3.20 = 11.60 mm)
     - 0.40 mm axial dead-stop free play (12.00 - 11.60 = 0.40 mm): tighten screw fully dead-stop
       against the steel sleeve end face -> ZERO clamping on PLA, ZERO creep/binding, silky swing!
  3. Flat Build-Plate Printability (2 PLA parts only, NO printed pin!):
     - Both Arm A (fork) and Arm B (tongue) sit 100% flat on z = 0 with uniform H_Z = 11.60 mm body!
     - Only the flat horizontal clevis slot (Arm A) and flat tongue underside (Arm B) need normal
       support with dissimilar support interface material (e.g. PETG / Support-for-PLA, 0 mm Top Z).
  4. Zero-Eccentricity Double-Shear + Massive 11.60 mm Truss Arms:
     - Eliminates half-lap out-of-plane prying moment completely (|Δz| -> ~0 mm).
     - Radial bore clearance Ø8.36 mm around Ø8.00 mm steel shaft -> 6.27 mm radial PLA eye wall!
     - Retains V7 HD's 2.40 mm deep undercut barb clasp & strict 0.0000 mm3 36 mm sharp desk fit.

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/foldable-desk-hook/src/build_desk_hook_v8.py
"""

import os
import math
import numpy as np
import manifold3d as m3
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")

# =============================================================================
# V8 CLEVIS PARAMETERS (V7 HD FOOTPRINT + 1+1+1 GOPRO HINGE + M6x12 STEEL SCREW)
# =============================================================================
# Exact GUWANJI 304 Stainless Steel M6x12 (Ø8 mm shaft) Chicago Screw Dimensions
SCREW_SHAFT_D = 8.00          # Ø8.00 mm smooth cylindrical bearing shaft
SCREW_SLEEVE_L = 12.00        # 12.00 mm grip length between undersides of nut & bolt heads
SCREW_NUT_HEAD_D = 13.10      # Ø13.10 mm nut flange diameter
SCREW_NUT_HEAD_T = 3.00       # 3.00 mm nut head thickness (exposed)
SCREW_BOLT_HEAD_D = 12.50     # Ø12.50 mm bolt flange diameter
SCREW_BOLT_HEAD_T = 2.50      # 2.50 mm bolt head thickness (exposed)
SCREW_HEX_AF = 4.00           # 4.00 mm hex socket across flats

# Symmetric 1+1+1 GoPro-Style Clevis Z-Stack (strictly centered at z = H_Z / 2 = 5.80 mm!)
AXIAL_PLAY = 0.40             # 12.00 - 11.60 = 0.40 mm dead-stop metal-on-metal clearance
H_Z = SCREW_SLEEVE_L - AXIAL_PLAY  # 11.60 mm uniform flat arm thickness (ZERO side bosses!)
Z_CLEAR = 0.25                # 0.25 mm axial sliding clearance on EACH side of center tongue
T_EAR_OUT = 3.20              # 3.20 mm per outer fork ear (2 x 3.20 = 6.40 mm combined!)
T_EAR_MID = H_Z - 2.0 * T_EAR_OUT - 2.0 * Z_CLEAR  # 4.70 mm center tongue!
assert abs(2 * T_EAR_OUT + 2 * Z_CLEAR + T_EAR_MID - H_Z) < 1e-6

# Bearing Eye & Clevis Transition Radii (Exact V7 HD Ø20.90 mm Eye!)
R_SHAFT = 0.5 * SCREW_SHAFT_D  # 4.00 mm
BORE_RAD_CLEAR = 0.18          # 0.18 mm radial clearance -> Ø8.36 mm bore for silky rotation
R_EYE_IN = R_SHAFT + BORE_RAD_CLEAR  # 4.18 mm (Ø8.36 mm bore)
R_EYE_OUT = 10.45              # Ø20.90 mm outer eye (exact V7 HD size -> huge 6.27 mm radial wall!)
R_CLEVIS_CLEAR = R_EYE_OUT + 1.50    # 11.95 mm full-body yoke cutout radius (1.50 mm radial swing clearance)
BORE_CHAMFER = 0.45            # Clean lead-in chamfer at outer & inner bore mouths

# Exact V7 HD Footprint & Reinforced Envelope (~72 x 74 mm Folded Ring!)
X_DOM_BACK = -17.20
X_BUTTRESS_OUT = -16.00
X_SPINE_IN = -0.50
Y_DESK_BOT = 46.00            # +46 mm above pivot -> clears full 36 mm sharp 90-deg desk!
Y_HOOK_TOP = -44.00           # -44 mm below pivot -> 90 mm clear vertical drop

H_TOP_ROOT = 16.60
H_TOP_TIP = 5.80
H_BOT_ROOT = 16.60
H_BOT_TIP = 5.80
X_DESK_TIP = 49.00
X_HOOK_TIP = 40.00

# V7 HD Bottleneck-Reinforced Chords & Warren-Truss Ribs
CHORD_SPINE_IN = 5.20
CHORD_SPINE_OUT = 3.65
CHORD_ARM_TOP_ROOT = 3.60
CHORD_ARM_TOP_TIP = 2.00
CHORD_ARM_BOT_ROOT = 3.70
CHORD_ARM_BOT_TIP = 2.05
WARREN_DIAG_W = 2.15
ELBOW_STRUT_W = 3.30

R_INNER_TOP = 4.00
R_INNER_BOT = 8.00
X_DESK_EDGE = X_SPINE_IN + R_INNER_TOP  # +3.50 mm sharp 90-deg desk front face

EDGE_CHAMFER = 0.50


# =============================================================================
# 2D / 3D GEOMETRY HELPERS
# =============================================================================

def poly_cs(pts) -> m3.CrossSection:
    pts = np.asarray(pts, dtype=float)
    x, y = pts[:, 0], pts[:, 1]
    if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
        pts = pts[::-1]
    return m3.CrossSection([pts])


def rect_cs(x0, y0, x1, y1) -> m3.CrossSection:
    return poly_cs([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def circle_cs(r, cx=0.0, cy=0.0, n=72) -> m3.CrossSection:
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return m3.CrossSection([np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])])


def hex_cs(af: float, cx=0.0, cy=0.0) -> m3.CrossSection:
    r = af / math.sqrt(3.0)
    a = np.linspace(0, 2 * np.pi, 6, endpoint=False) + math.pi / 6.0
    return m3.CrossSection([np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])])


def capsule_cs(p0, p1, r, n=32) -> m3.CrossSection:
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    v = p1 - p0
    if np.linalg.norm(v) < 1e-9:
        return circle_cs(r, p0[0], p0[1], n)
    ang = np.arctan2(v[1], v[0])
    a1 = np.linspace(ang - np.pi / 2, ang + np.pi / 2, n // 2 + 1)
    a2 = np.linspace(ang + np.pi / 2, ang + 3 * np.pi / 2, n // 2 + 1)
    return poly_cs(np.vstack([
        p1 + np.column_stack([r * np.cos(a1), r * np.sin(a1)]),
        p0 + np.column_stack([r * np.cos(a2), r * np.sin(a2)]),
    ]))


def round_outer_cs(cs: m3.CrossSection, r: float) -> m3.CrossSection:
    return cs.offset(-r, m3.JoinType.Round).offset(r, m3.JoinType.Round)


def extrude_chamfered(cs: m3.CrossSection, z0: float, z1: float, ch_bot: float = 0.0, ch_top: float = 0.0) -> m3.Manifold:
    h = z1 - z0
    assert h > ch_bot + ch_top + 0.05
    parts = []
    z_m0, z_m1 = z0 + ch_bot, z1 - ch_top
    parts.append(m3.Manifold.extrude(cs, z_m1 - z_m0).translate([0, 0, z_m0]))
    if ch_bot > 1e-4:
        n_s = 3
        for k in range(n_s):
            t0, t1 = k / n_s, (k + 1) / n_s
            off = ch_bot * (1.0 - 0.5 * (t0 + t1))
            c_sub = cs.offset(-off, m3.JoinType.Miter)
            if c_sub.area() > 1e-4:
                parts.append(m3.Manifold.extrude(c_sub, ch_bot / n_s + 0.01).translate([0, 0, z0 + t0 * ch_bot]))
    if ch_top > 1e-4:
        n_s = 3
        for k in range(n_s):
            t0, t1 = k / n_s, (k + 1) / n_s
            off = ch_top * (0.5 * (t0 + t1))
            c_sub = cs.offset(-off, m3.JoinType.Miter)
            if c_sub.area() > 1e-4:
                parts.append(m3.Manifold.extrude(c_sub, ch_top / n_s + 0.01).translate([0, 0, z_m1 + t0 * ch_top - 0.01]))
    res = parts[0]
    for pt in parts[1:]:
        res = res + pt
    return res


def manifold_to_trimesh(man: m3.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    faces = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


# =============================================================================
# 2D PROFILES (V7 HD WARREN TRUSS + Ø20.9 CLEVIS EYE + DEEP BARB CLASP)
# =============================================================================

def _cut_warren_arm(arm, x0, x1, yi_fn, yo_fn, chord_root, chord_tip, is_top=True, n_diags=3, corner_r=0.70):
    xs = np.linspace(x0, x1, 32)
    t = (xs - x0) / max(x1 - x0, 1e-6)
    chord_a = chord_root + (chord_tip - chord_root) * t
    yi, yo = yi_fn(xs), yo_fn(xs)
    lo = (yi + chord_a) if is_top else (yo + chord_a)
    hi = (yo - chord_a) if is_top else (yi - chord_a)
    ok = (hi - lo) >= 1.35
    if ok.sum() < 4:
        return arm
    xs, lo, hi = xs[ok], lo[ok], hi[ok]
    full_w = poly_cs(np.vstack([np.column_stack([xs, lo]), np.column_stack([xs[::-1], hi[::-1]])]))
    L = xs[-1] - xs[0]
    struts = m3.CrossSection()
    for k in range(n_diags):
        xa = xs[0] + ((k + 0.55) / (n_diags + 0.75)) * L
        xb = xs[0] + ((k + 1.18) / (n_diags + 0.75)) * L
        xa = np.clip(xa, xs[0], xs[-1])
        xb = np.clip(xb, xs[0], xs[-1])
        go_up = (k % 2 == 0) if is_top else (k % 2 == 1)
        ya = (np.interp(xa, xs, lo) - 1.5) if go_up else (np.interp(xa, xs, hi) + 1.5)
        yb = (np.interp(xb, xs, hi) + 1.5) if go_up else (np.interp(xb, xs, lo) - 1.5)
        struts = struts + capsule_cs([xa, ya], [xb, yb], 0.5 * WARREN_DIAG_W)
    return arm - round_outer_cs(full_w - struts, corner_r)


def _cut_open_spine_slot(arm, y0, y1, x_out_fn, x_in, chord_out, chord_in, corner_r=2.10):
    ys = np.linspace(y0, y1, 32)
    xl = x_out_fn(ys) + chord_out
    xr = np.full_like(ys, x_in - chord_in)
    ok = (xr - xl) >= 2.0
    if ok.sum() < 4:
        return arm
    ys, xl, xr = ys[ok], xl[ok], xr[ok]
    slot = poly_cs(np.vstack([np.column_stack([xl, ys]), np.column_stack([xr[::-1], ys[::-1]])]))
    return arm - round_outer_cs(slot, corner_r)


def build_2d_profiles():
    yd, yh = Y_DESK_BOT, Y_HOOK_TOP
    yt_r, yt_t = yd + H_TOP_ROOT, yd + H_TOP_TIP
    yb_r, yb_t = yh - H_BOT_ROOT, yh - H_BOT_TIP
    xb = X_DOM_BACK
    x_but = X_BUTTRESS_OUT

    R_bl = 3.5
    xc_bl = X_SPINE_IN + R_bl
    yc_bl = math.sqrt((R_EYE_OUT + R_bl) ** 2 - xc_bl ** 2)

    # ---------- ARM A (Upper Fork Arm) ----------
    y_waist = 13.5
    top_pts = [
        [x_but, 0.0],
        [xb, y_waist],
        [xb, yt_r],
        [X_DESK_TIP, yt_t],
        [X_DESK_TIP, yd],
        [X_SPINE_IN, yd],
        [X_SPINE_IN, yc_bl],
        [R_EYE_OUT * 0.90, 3.2],
        [0.0, 0.0],
    ]
    arm_A = poly_cs(top_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 96)
    blend_A = poly_cs([
        [X_SPINE_IN, yc_bl], [xc_bl, yc_bl],
        [xc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl), yc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl)],
        [X_SPINE_IN, 0.0],
    ]) - circle_cs(R_bl, xc_bl, yc_bl, 48)
    arm_A = arm_A + blend_A

    R_it, R_ot = R_INNER_TOP, 17.5
    arm_A = arm_A + (rect_cs(X_SPINE_IN, yd - R_it, X_SPINE_IN + R_it, yd) - circle_cs(R_it, X_SPINE_IN + R_it, yd - R_it, 64))
    arm_A = arm_A - (rect_cs(xb - 1, yt_r - R_ot, xb + R_ot, yt_r + 1) - circle_cs(R_ot, xb + R_ot, yt_r - R_ot, 64))

    slope_top = (yt_t - yt_r) / (X_DESK_TIP - xb)
    r_nt = 2.6
    cx_nt = X_DESK_TIP - r_nt
    cy_nt = yt_t + slope_top * (-r_nt) - r_nt * math.hypot(1.0, slope_top)
    tx_top = cx_nt - r_nt * (-slope_top) / math.hypot(1.0, slope_top)
    ty_top = cy_nt + r_nt * 1.0 / math.hypot(1.0, slope_top)
    nose_cut = poly_cs([[tx_top, ty_top], [X_DESK_TIP + 1.0, ty_top + 2.0], [X_DESK_TIP + 1.0, cy_nt], [cx_nt, cy_nt]]) - circle_cs(r_nt, cx_nt, cy_nt, 64)
    arm_A = arm_A - nose_cut
    arm_A = arm_A - (rect_cs(X_DESK_TIP - 1.0, yd - 1, X_DESK_TIP + 1, yd + 1.0) - circle_cs(1.0, X_DESK_TIP - 1.0, yd + 1.0, 24))
    arm_A = arm_A - (rect_cs(x_but - 1.0, -0.5, x_but + 1.8, 2.0) - circle_cs(1.8, x_but + 1.8, 1.8, 24))
    arm_A = arm_A - circle_cs(R_EYE_IN, 0.0, 0.0, 96) - rect_cs(xb - 5, -14.0, -R_EYE_OUT + 0.05, 0.0)

    # ---------- ARM B (Lower Center-Tongue Arm + Undercut Barb Clasp) ----------
    j_tip_x, j_tip_y, R_jtip = 43.2, -33.8, 2.35
    bulb_x, bulb_y, bulb_r = 47.7, -39.7, 2.52
    bot_pts = [
        [x_but, 0.0],
        [xb, -y_waist],
        [xb, yb_r],
        [38.5, yb_t],
        [42.6, -48.2],
        [44.8, -45.5],
        [bulb_x, bulb_y],
        [j_tip_x + 2.2, j_tip_y + 0.6],
        [j_tip_x - 2.1, j_tip_y - 0.8],
        [40.5, -39.2],
        [36.0, yh],
        [X_SPINE_IN, yh],
        [X_SPINE_IN, -yc_bl],
        [R_EYE_OUT * 0.90, -3.2],
        [0.0, 0.0],
    ]
    arm_B = poly_cs(bot_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 96)
    blend_B = poly_cs([
        [X_SPINE_IN, -yc_bl], [xc_bl, -yc_bl],
        [xc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl), -yc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl)],
        [X_SPINE_IN, 0.0],
    ]) - circle_cs(R_bl, xc_bl, -yc_bl, 48)
    arm_B = arm_B + blend_B

    R_ib, R_ob = R_INNER_BOT, 17.5
    arm_B = arm_B + (rect_cs(X_SPINE_IN, yh, X_SPINE_IN + R_ib, yh + R_ib) - circle_cs(R_ib, X_SPINE_IN + R_ib, yh + R_ib, 64))
    arm_B = arm_B - (rect_cs(xb - 1, yb_r - 1, xb + R_ob, yb_r + R_ob) - circle_cs(R_ob, xb + R_ob, yb_r + R_ob, 64))

    buttress_B = poly_cs([[x_but, 0.0], [xb, -y_waist], [-R_EYE_OUT + 0.05, -y_waist], [-R_EYE_OUT + 0.05, 0.0]])
    buttress_B = buttress_B - (rect_cs(x_but - 1.0, -2.0, x_but + 1.8, 0.5) - circle_cs(1.8, x_but + 1.8, -1.8, 24))
    j_lip = capsule_cs([bulb_x, bulb_y], [j_tip_x, j_tip_y], bulb_r)
    neck_cut = capsule_cs([46.2, -43.3], [45.2, -45.5], 1.72)
    arm_B_body = ((arm_B + j_lip) - neck_cut).offset(0.95, m3.JoinType.Round).offset(-0.95, m3.JoinType.Round)
    arm_B = round_outer_cs(arm_B_body, 1.15) + circle_cs(R_EYE_OUT, 0.0, 0.0, 96) + blend_B + buttress_B
    arm_B = arm_B - circle_cs(R_EYE_IN, 0.0, 0.0, 96) - rect_cs(xb - 5, 0.0, -R_EYE_OUT + 0.05, 14.0)

    arm_A_solid = arm_A
    arm_B_solid = arm_B

    # ---------- STRUCTURAL TRUSS CUTOUTS (V7 HD PROVEN TOPOLOGY) ----------
    def x_out_A(y):
        return np.where(y < y_waist, x_but + (xb - x_but) * (y / y_waist), xb)

    def x_out_B(y):
        return np.where(y > -y_waist, x_but + (xb - x_but) * (-y / y_waist), xb)

    arm_A = _cut_open_spine_slot(arm_A, 13.0, yd - 5.2, x_out_A, X_SPINE_IN, CHORD_SPINE_OUT, CHORD_SPINE_IN, corner_r=2.10)
    arm_B = _cut_open_spine_slot(arm_B, yh + 6.4, -13.0, x_out_B, X_SPINE_IN, CHORD_SPINE_OUT, CHORD_SPINE_IN, corner_r=2.10)

    elbow_A_inset = arm_A_solid.offset(-3.70, m3.JoinType.Round) - circle_cs(R_it + 5.20, X_SPINE_IN + R_it, yd - R_it, 48)
    spoke_A = capsule_cs([X_SPINE_IN + 1.2, yd - 1.2], [xb + 4.0, yt_r - 4.0], 0.5 * ELBOW_STRUT_W)
    elbow_A_pocket = (elbow_A_inset ^ rect_cs(xb, yd - 2.4, 2.2, yt_r)) - spoke_A
    arm_A = arm_A - round_outer_cs(elbow_A_pocket, 0.72)

    elbow_B_inset = arm_B_solid.offset(-3.70, m3.JoinType.Round) - circle_cs(R_ib + 4.70, X_SPINE_IN + R_ib, yh + R_ib, 48)
    spoke_B = capsule_cs([X_SPINE_IN + 2.5, yh + 2.5], [xb + 4.0, yb_r + 4.0], 0.5 * ELBOW_STRUT_W)
    elbow_B_pocket = (elbow_B_inset ^ rect_cs(xb, yb_r, 2.2, yh + 3.8)) - spoke_B
    arm_B = arm_B - round_outer_cs(elbow_B_pocket, 0.72)

    arm_A = _cut_warren_arm(
        arm_A, 4.2, 32.6,
        lambda x: np.full_like(x, yd),
        lambda x: yt_r + (yt_t - yt_r) * (x - xb) / (X_DESK_TIP - xb),
        CHORD_ARM_TOP_ROOT, CHORD_ARM_TOP_TIP, is_top=True, n_diags=3, corner_r=0.70,
    )
    arm_B = _cut_warren_arm(
        arm_B, 4.2, 38.2,
        lambda x: np.full_like(x, yh),
        lambda x: yb_r + (yb_t - yb_r) * (x - xb) / (40.0 - xb),
        CHORD_ARM_BOT_ROOT, CHORD_ARM_BOT_TIP, is_top=False, n_diags=3, corner_r=0.70,
    )

    # ---------- DEEP FLUSH UNDERSIDE UNDERCUT-BARB SNAP CLASP ----------
    arm_B_90_clr = (arm_B.rotate(90.0) ^ rect_cs(30.0, 43.0, 54.0, 54.0)).offset(0.03, m3.JoinType.Round)
    arm_A_raw = arm_A - arm_B_90_clr - rect_cs(X_DESK_EDGE + 0.5, 40.0, 53.5, yd)
    beak_region = arm_A_raw ^ rect_cs(38.0, yd, X_DESK_TIP + 1.0, 54.0)
    beak_smooth = round_outer_cs(beak_region, 0.70)
    replace_box = rect_cs(40.0, yd, 45.2, yd + 3.2)
    arm_A = ((arm_A_raw - replace_box) + (beak_smooth ^ replace_box)) - arm_B_90_clr

    # Measure exact whole-ring click interference across 80..90 deg
    peak_ov, peak_th, peak_delta, peak_perp = 0.0, 0.0, 0.0, 0.0
    for th in np.linspace(80.0, 90.0, 101):
        inter = (arm_A ^ arm_B.rotate(th)) - circle_cs(R_EYE_OUT + 1.6, 0.0, 0.0, 48)
        a = inter.area()
        if a > peak_ov:
            ib = inter.bounds()
            dx, dy = float(ib[2] - ib[0]), float(ib[3] - ib[1])
            peak_ov, peak_th = a, th
            peak_delta = min(dx, dy)
            peak_perp = 2.0 * a / max(math.hypot(dx, dy), 1e-6)
    ov_90_latch = ((arm_A ^ arm_B.rotate(90.0)) - circle_cs(R_EYE_OUT + 1.6, 0.0, 0.0, 48)).area()

    meta = {
        "desk_y": yd,
        "hook_y": yh,
        "guard_height_mm": (j_tip_y + R_jtip) - yh,
        "snap_peak_theta": peak_th,
        "snap_area_mm2": peak_ov,
        "snap_delta_mm": peak_delta,
        "snap_perp_mm": peak_perp,
        "snap_locked_ov": ov_90_latch,
    }
    return arm_A, arm_B, meta


# =============================================================================
# 3D SOLID BUILDERS — SYMMETRIC 1+1+1 GOPRO CLEVIS + M6x12 STEEL SCREW MODEL
# =============================================================================

def _clevis_mask() -> m3.CrossSection:
    return circle_cs(R_CLEVIS_CLEAR, 0.0, 0.0, 96)


def build_arm_A_3d(arm_A_2d: m3.CrossSection) -> m3.Manifold:
    """Upper Arm — 2-Ear Outer Fork ('1 + gap + 1'): z in [0, 3.20] and [8.40, 11.60]."""
    clevis_mask = _clevis_mask()
    full_2d = arm_A_2d - clevis_mask
    # Overlap slightly into full_2d so fork ears fuse seamlessly into the solid yoke shoulder
    ear_2d = arm_A_2d ^ clevis_mask.offset(1.20, m3.JoinType.Round)

    # Full-thickness uniform 11.60 mm arm body + bottom outer ear + top outer ear
    arm_A = (
        extrude_chamfered(full_2d, 0.0, H_Z, ch_bot=EDGE_CHAMFER, ch_top=EDGE_CHAMFER)
        + extrude_chamfered(ear_2d, 0.0, T_EAR_OUT, ch_bot=EDGE_CHAMFER, ch_top=0.25)
        + extrude_chamfered(ear_2d, H_Z - T_EAR_OUT, H_Z, ch_bot=0.25, ch_top=EDGE_CHAMFER)
    )

    # Clean Ø8.36 mm through-bore + gentle lead-in chamfers on all 4 ear bore mouths
    bore = m3.Manifold.cylinder(H_Z + 4.0, R_EYE_IN, R_EYE_IN, 96).translate([0, 0, -2.0])
    ch_z0 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN + BORE_CHAMFER, R_EYE_IN, 96).translate([0, 0, -0.05])
    ch_z1 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN, R_EYE_IN + BORE_CHAMFER, 96).translate([0, 0, T_EAR_OUT - BORE_CHAMFER])
    ch_z2 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN + BORE_CHAMFER, R_EYE_IN, 96).translate([0, 0, H_Z - T_EAR_OUT - 0.05])
    ch_z3 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN, R_EYE_IN + BORE_CHAMFER, 96).translate([0, 0, H_Z - BORE_CHAMFER])
    arm_A = arm_A - bore - ch_z0 - ch_z1 - ch_z2 - ch_z3

    # Hidden internal 45-deg Z-interlock V-ridge on back buttress (centers arms under load)
    x_v0, x_v1 = X_BUTTRESS_OUT + 1.5, -R_CLEVIS_CLEAR - 0.25
    if x_v1 > x_v0 + 0.6:
        v_h, zc = 0.95, 0.5 * H_Z
        tri_yz = poly_cs([[0.15, zc - v_h], [-v_h, zc], [0.15, zc + v_h]])
        arm_A = arm_A + m3.Manifold.extrude(tri_yz, x_v1 - x_v0).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([x_v0, 0, 0])

    return arm_A


def build_arm_B_3d(arm_B_2d: m3.CrossSection) -> m3.Manifold:
    """Lower Arm — 1-Ear Center Tongue ('1'): z in [3.45, 8.15] (4.70 mm thick, centered!)."""
    clevis_mask = _clevis_mask()
    full_2d = arm_B_2d - clevis_mask
    tongue_2d = arm_B_2d ^ clevis_mask.offset(1.20, m3.JoinType.Round)

    z_t0 = T_EAR_OUT + Z_CLEAR          # 3.45 mm
    z_t1 = H_Z - T_EAR_OUT - Z_CLEAR    # 8.15 mm

    arm_B = (
        extrude_chamfered(full_2d, 0.0, H_Z, ch_bot=EDGE_CHAMFER, ch_top=EDGE_CHAMFER)
        + extrude_chamfered(tongue_2d, z_t0, z_t1, ch_bot=0.25, ch_top=0.25)
    )

    bore = m3.Manifold.cylinder(H_Z + 4.0, R_EYE_IN, R_EYE_IN, 96).translate([0, 0, -2.0])
    ch_b0 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN + BORE_CHAMFER, R_EYE_IN, 96).translate([0, 0, z_t0 - 0.05])
    ch_b1 = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN, R_EYE_IN + BORE_CHAMFER, 96).translate([0, 0, z_t1 - BORE_CHAMFER])
    arm_B = arm_B - bore - ch_b0 - ch_b1

    # Matching V-groove on Arm B buttress
    x_v0, x_v1 = X_BUTTRESS_OUT + 1.3, -R_CLEVIS_CLEAR - 0.05
    if x_v1 > x_v0 + 0.6:
        v_h, zc = 1.12, 0.5 * H_Z
        tri_yz = poly_cs([[0.25, zc - v_h], [-v_h, zc], [0.25, zc + v_h]])
        arm_B = arm_B - m3.Manifold.extrude(tri_yz, x_v1 - x_v0).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([x_v0, 0, 0])

    return arm_B


def build_steel_screw_3d() -> m3.Manifold:
    """Exact 3D hardware model of GUWANJI 304 Stainless Steel M6x12 (Ø8 mm shaft) Chicago Screw.

    Centered symmetrically along Z around the 11.60 mm clevis (0.20 mm axial free play per side):
      - Sleeve shaft: Ø8.00 mm, z in [-0.20, 11.80] (L = 12.00 mm)
      - Nut head (-Z side): Ø13.10 mm, z in [-3.20, -0.20] (3.00 mm thick, chamfered edge + 4 mm hex)
      - Bolt head (+Z side): Ø12.50 mm, z in [11.80, 14.30] (2.50 mm thick, chamfered edge + 4 mm hex)
    Used for interference verification, studio rendering, and True 3D multi-material FEA (NOT printed!).
    """
    z_s0 = -0.5 * AXIAL_PLAY                  # -0.20 mm
    z_s1 = H_Z + 0.5 * AXIAL_PLAY             # +11.80 mm

    shaft = m3.Manifold.cylinder(SCREW_SLEEVE_L, R_SHAFT, R_SHAFT, 96).translate([0, 0, z_s0])

    # Chamfered exposed nut head (-Z side)
    r_nh = 0.5 * SCREW_NUT_HEAD_D
    ch_nh = 0.75
    nut_main = m3.Manifold.cylinder(SCREW_NUT_HEAD_T - ch_nh, r_nh, r_nh, 96).translate([0, 0, z_s0 - SCREW_NUT_HEAD_T + ch_nh])
    nut_bev = m3.Manifold.cylinder(ch_nh + 0.02, r_nh - ch_nh, r_nh, 96).translate([0, 0, z_s0 - SCREW_NUT_HEAD_T])
    nut_hex = m3.Manifold.extrude(hex_cs(SCREW_HEX_AF), 2.4).translate([0, 0, z_s0 - SCREW_NUT_HEAD_T - 0.1])
    nut_head = (nut_main + nut_bev) - nut_hex

    # Chamfered exposed bolt head (+Z side)
    r_bh = 0.5 * SCREW_BOLT_HEAD_D
    ch_bh = 0.65
    bolt_main = m3.Manifold.cylinder(SCREW_BOLT_HEAD_T - ch_bh, r_bh, r_bh, 96).translate([0, 0, z_s1])
    bolt_bev = m3.Manifold.cylinder(ch_bh + 0.02, r_bh, r_bh - ch_bh, 96).translate([0, 0, z_s1 + SCREW_BOLT_HEAD_T - ch_bh - 0.02])
    bolt_hex = m3.Manifold.extrude(hex_cs(SCREW_HEX_AF), 2.0).translate([0, 0, z_s1 + SCREW_BOLT_HEAD_T - 1.9])
    bolt_head = (bolt_main + bolt_bev) - bolt_hex

    return shaft + nut_head + bolt_head


def _xy_min_dist(m1: m3.Manifold, m2: m3.Manifold) -> float:
    s1, s2 = m1.slice(1.5), m2.slice(1.5)
    for d in (1.0, 2.5, 4.0, 5.5):
        if (s1.offset(d, m3.JoinType.Round) ^ s2).area() > 0.01:
            return d - 1.0
    return 6.0


def build_print_plate(arm_A: m3.Manifold, arm_B: m3.Manifold):
    """2-Part Flat Print Plate (NO printed pin! Both arms sit 100% flat at z = 0..11.60 mm)."""
    bA = arm_A.bounding_box()
    A_bed = arm_A.translate([-bA[0], -bA[1], -bA[2]])

    B_up = arm_B.rotate([0, 0, 180])
    bB = B_up.bounding_box()
    A_bb = A_bed.bounding_box()
    B_bed = B_up.translate([A_bb[3] - bB[0] - 24.0, A_bb[4] - bB[1] - 50.0, -bB[2]])
    while (A_bed ^ B_bed).volume() > 0.0 or _xy_min_dist(A_bed, B_bed) < 5.0:
        B_bed = B_bed.translate([2.0, 0.0, 0.0])

    plate = A_bed + B_bed
    bp = plate.bounding_box()
    return plate.translate([-bp[0], -bp[1], -bp[2]]), A_bed, B_bed


# =============================================================================
# AUTOMATED VERIFICATION SUITE
# =============================================================================

def verify_all(arm_A, arm_B, screw, plate, A_bed, B_bed, meta):
    print("\n" + "=" * 82)
    print("  TRUSSHOOK V8 CLEVIS: 1+1+1 GOPRO DOUBLE-SHEAR + EXPOSED M6x12 (Ø8) 304 STEEL")
    print("=" * 82)

    for name, m in [
        ("Arm A (Fork)", arm_A),
        ("Arm B (Tongue)", arm_B),
        ("M6x12 Screw", screw),
        ("Print Plate", plate),
    ]:
        tm = manifold_to_trimesh(m)
        vol = m.volume() / 1000.0
        bb = m.bounding_box()
        dims = (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
        assert tm.is_watertight, f"{name} is NOT watertight!"
        rho = 7.93 if "Screw" in name else 1.24
        mat = "304 Steel" if "Screw" in name else "Solid PLA"
        print(f"  [OK] {name:15s}: {dims[0]:5.1f} x {dims[1]:5.1f} x {dims[2]:4.1f} mm | Vol={vol:5.2f} cm3 | {mat}={vol*rho:5.1f} g | WT=True")

    pla_vol = (arm_A.volume() + arm_B.volume()) / 1000.0
    screw_g = (screw.volume() / 1000.0) * 7.93
    print(f"\n  >> 1+1+1 Clevis Stack         : {T_EAR_OUT:.2f} + {Z_CLEAR:.2f} + {T_EAR_MID:.2f} + {Z_CLEAR:.2f} + {T_EAR_OUT:.2f} = {H_Z:.2f} mm (Sleeve {SCREW_SLEEVE_L:.1f} mm -> {AXIAL_PLAY:.2f} mm play!)")
    print(f"  >> Total Width (Exposed Heads): {SCREW_SLEEVE_L + SCREW_NUT_HEAD_T + SCREW_BOLT_HEAD_T:.1f} mm ({H_Z:.1f} mm flat body + {SCREW_NUT_HEAD_T:.1f}/{SCREW_BOLT_HEAD_T:.1f} mm steel heads)")
    print(f"  >> Total 2-Part PLA Volume    : {pla_vol:.2f} cm3 ({pla_vol*1.24:.1f} g solid / ~{pla_vol*1.24*0.85:.1f} g sliced) + ~{screw_g:.1f} g 304 steel screw")

    for name, m in [("A_bed (Fork)", A_bed), ("B_bed (Tongue)", B_bed)]:
        bb = m.bounding_box()
        c_area = m.slice(0.1).area()
        print(f"  [Bed Fit]      {name:14s}: z=[{bb[2]:.2f}, {bb[5]:.2f}] mm | Bed contact area = {c_area:.1f} mm2")
        assert abs(bb[2]) < 1e-3 and abs(bb[5] - H_Z) < 0.05 and c_area > 500.0

    # Full 0..82 deg 3D swing interference check
    max_free_ov = max((arm_A ^ arm_B.rotate([0, 0, th])).volume() for th in np.linspace(0.0, 82.0, 42))
    ov_90 = (arm_A ^ arm_B.rotate([0, 0, 90.0])).volume()
    ov_sA, ov_sB = (arm_A ^ screw).volume(), (arm_B ^ screw).volume()
    print(f"  [Free Swing]   Max 3D overlap across 0..82°  : {max_free_ov:.4f} mm3")
    print(f"  [Screw Fit]    3D overlap with M6x12 screw   : Arm A={ov_sA:.4f} mm3, Arm B={ov_sB:.4f} mm3")
    print(f"  [Barb Clasp]   Click @ theta={meta['snap_peak_theta']:.2f} deg   : perp={meta['snap_perp_mm']:.2f} mm, area={meta['snap_area_mm2']:.2f} mm2")
    print(f"  [Locked 90°]   Overlap in closed ring state  : {ov_90:.4f} mm3")
    assert max_free_ov < 0.05, f"Free-swing collision: {max_free_ov:.4f} mm3!"
    assert ov_sA < 0.01 and ov_sB < 0.01, f"Screw interference: A={ov_sA}, B={ov_sB}"
    assert 1.80 <= meta["snap_perp_mm"] <= 2.80
    assert ov_90 < 0.05

    # Strict 3D Sharp-90-deg Desk Non-Interpenetration Check (36 mm desk!)
    desk_36 = m3.Manifold.cube([100.0, 36.0, 36.0]).translate([X_DESK_EDGE, Y_DESK_BOT - 36.0, -12.0])
    ov_desk = (arm_A ^ desk_36).volume() + (arm_B ^ desk_36).volume() + (screw ^ desk_36).volume()
    print(f"  [Desk Fit]     Sharp 90° 36mm desk @ x={X_DESK_EDGE:.1f}mm overlap : {ov_desk:.4f} mm3")
    assert ov_desk < 0.001

    folded_pla = arm_A + arm_B.rotate([0, 0, 90.0])
    fb = folded_pla.bounding_box()
    fw, fh, fz = fb[3] - fb[0], fb[4] - fb[1], fb[5] - fb[2]
    folded_all = folded_pla + screw
    fba = folded_all.bounding_box()
    print(f"  [Folded Ring]  PLA Body: {fw:.1f} x {fh:.1f} x {fz:.1f} mm | Across Exposed Screw Heads: {fba[5]-fba[2]:.1f} mm")
    print("=" * 82 + "\n")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    arm_A_2d, arm_B_2d, meta = build_2d_profiles()
    arm_A = build_arm_A_3d(arm_A_2d)
    arm_B = build_arm_B_3d(arm_B_2d)
    screw = build_steel_screw_3d()
    plate, A_bed, B_bed = build_print_plate(arm_A, arm_B)

    verify_all(arm_A, arm_B, screw, plate, A_bed, B_bed, meta)

    stl_plate = os.path.join(OUT_DIR, "03_trusshook_v8_clevis_print_plate.stl")
    manifold_to_trimesh(plate).export(stl_plate)
    manifold_to_trimesh(A_bed).export(os.path.join(OUT_DIR, "v8_part_A_fork_arm.stl"))
    manifold_to_trimesh(B_bed).export(os.path.join(OUT_DIR, "v8_part_B_tongue_arm.stl"))
    print(f"Exported V8 print plate STL: {stl_plate}")

    scene = trimesh.Scene()
    for m, col in [
        (manifold_to_trimesh(arm_A), [46, 56, 68, 255]),
        (manifold_to_trimesh(arm_B), [64, 78, 94, 255]),
        (manifold_to_trimesh(screw), [200, 206, 214, 255]),
        (manifold_to_trimesh(arm_A.translate([92.0, 0.0, 0.0])), [46, 56, 68, 255]),
        (manifold_to_trimesh(arm_B.rotate([0, 0, 90.0]).translate([92.0, 0.0, 0.0])), [64, 78, 94, 255]),
        (manifold_to_trimesh(screw.translate([92.0, 0.0, 0.0])), [200, 206, 214, 255]),
    ]:
        m.visual.vertex_colors = col
        scene.add_geometry(m)
    glb_path = os.path.join(OUT_DIR, "trusshook_v8_clevis_preview.glb")
    scene.export(glb_path)
    print(f"Exported V8 preview GLB:     {glb_path}")


if __name__ == "__main__":
    main()
