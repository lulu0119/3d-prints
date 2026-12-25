#!/usr/bin/env python3
"""
TrussHook V7 HD (Heavy-Duty Enlarged Pivot + Double-Sided Thickened Hinge Hub + Bottleneck-Reinforced)
======================================================================================================
Built alongside TrussHook V6.2 (preserving V6.2 untouched!) for maximum load capacity & durability:
  1. Double-Sided Thickened Hinge Hub (H_HUB = 12.80 mm vs 8.80 mm sleek arm body):
     - Takes advantage of the already-supported flat half-lap eye underside: BOTH Arm A's eye (-Z side)
       and Arm B's eye (+Z side) grow +2.00 mm outward into symmetrical chamfered hub bosses!
     - On the print bed, BOTH arm bodies still sit 100% flat (z_bed = 0..8.80), while the +2.00 mm hub
       bosses grow straight UPWARD (z_bed = 8.80..10.80); both flat half-lap eye undersides still require
       build-plate support with a dissimilar support interface material (e.g., PETG / Support-for-PLA, 0 mm Top Z).
     - Bearing ring web per arm jumps from 2.70 mm to 4.55 mm (+68.5% thicker, 9.10 mm total bearing!).
  2. Enlarged Pivot Shaft & Eye:
     - Pin shaft Ø9.20 mm (was Ø7.20 mm, +63% shear area, +109% bending stiffness), Ø20.90 mm eye
       (5.63 mm radial wall x 4.55 mm bearing web -> +105% eye ligament area!).
     - Massive vertical-printed flat slot (2.30 mm deep x 1.60 mm wide) backed by 5.55 mm XY walls.
     - Full-height vertical radial detent ribs + positive hard stop walls inside upward-facing counterbore.
  3. FEA Bottleneck Reinforcement:
     - Deepened spine & buttress lever arm (X_DOM_BACK=-17.2, X_BUTTRESS_OUT=-16.0), reinforced inner
       tension chords (5.20 mm), elbow roots (16.6 mm), elbow wrap, and Warren truss root chords.
  4. Tight Undercut Barb Folded Clasp (4.2 mm deep, 2.40 mm snap interference, 0.03 mm zero-rattle fit).

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/foldable-desk-hook/src/build_desk_hook_hd.py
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
# V7 HD HEAVY-DUTY GEOMETRIC PARAMETERS
# =============================================================================
H_Z = 8.80                  # Sleek 8.8 mm arm body (sits 100% flat on print bed!)
H_BOSS = 2.00               # Symmetric outward hinge hub thickening on EACH side (+2.00 mm per side!)
H_HUB = H_Z + 2.0 * H_BOSS  # 12.80 mm total hinge hub thickness!
Z_CLEAR = 0.30              # Generous axial hinge clearance between eyes
H_EYE_BASE = (H_Z - Z_CLEAR) / 2   # 4.25 mm inside arm thickness
H_EYE = H_EYE_BASE + H_BOSS        # 6.25 mm total thickness per half-lap eye (+47% thicker!)

R_PIN = 4.60                # Ø9.20 mm enlarged horizontal-printed bayonet shaft (+63% shear area!)
R_EYE_IN = 4.82             # Ø9.64 mm bore (0.22 mm radial clearance -> smooth turning)
R_EYE_OUT = 10.45           # Ø20.90 mm heavy-duty 360-deg eye (5.63 mm radial wall!)
PIN_FLAT_HALF = 4.00        # 8.00 mm flat print height (wide stable bed contact + huge slot walls)

CBORE_R = 6.65              # Ø13.30 mm upward-facing counterbore (leaves 3.80 mm outer rim wall)
CBORE_DEPTH = 1.70          # Leaves massive 4.55 mm solid cylindrical bearing web per arm (9.10 mm total!)
HEAD_R = 6.35               # 0.30 mm radial clearance inside counterbore
HEAD_T = 1.53               # Beefy 1.53 mm head flange
WING_R = 6.30               # 0.35 mm radial clearance inside counterbore
WING_W = 3.20
WING_T = 1.53               # Beefy 1.53 mm bayonet wings
KEYWAY_W = 3.70             # 0.25 mm clearance per side
KEYWAY_ANG_DEG = 45.0
PIN_NECK_FILLET = 0.40      # 45-deg stress-relief fillet at head & wing roots
BORE_CHAMFER = 0.65         # Matching counterbore-to-bore chamfer (clears neck fillet by 0.25 mm)
SLOT_W = 1.60               # Wide flat-blade slot
SLOT_DEPTH = 2.30           # Deep vertical-printed slot (0 overhang, 5.55 mm solid XY side walls!)

# Reinforced Compact Envelope (Folded Ring ~72 x 74 x 8.8 mm arms / 12.8 mm hub — still smaller XY than v2.8!)
X_DOM_BACK = -17.20         # +2.2 mm deeper spine bending section -> +28% spine section modulus!
X_BUTTRESS_OUT = -16.00     # +2.4 mm longer hinge compression lever arm -> ~15% lower pin tension!
X_SPINE_IN = -0.50          # Flush inner edge against desk front face
Y_DESK_BOT = 46.00          # Desk underside (+46 mm above pivot -> clears full 36 mm thick desk even with Ø20.9 mm eye!)
Y_HOOK_TOP = -44.00         # Bag strap saddle (-44 mm below pivot -> 90 mm clear vertical drop!)

H_TOP_ROOT = 16.60          # Deepened top elbow root (+2.2 mm -> slashes top elbow stress!)
H_TOP_TIP = 5.80            # Clean tapered desk tip
H_BOT_ROOT = 16.60          # Deepened bottom elbow root (+2.0 mm -> slashes bottom elbow stress!)
H_BOT_TIP = 5.80            # Clean tapered bag hook bend
X_DESK_TIP = 49.00          # Matches +2 mm desk height for identical deep barb clasp fit
X_HOOK_TIP = 40.00

# FEA Bottleneck-Reinforced Chords & Warren-Truss Ribs
CHORD_SPINE_IN = 5.20       # +30% reinforced inner tension chord (was 4.00 mm)
CHORD_SPINE_OUT = 3.65      # +24% reinforced outer compression chord (was 2.95 mm)
CHORD_ARM_TOP_ROOT = 3.60   # +26% reinforced top cantilever root chord
CHORD_ARM_TOP_TIP = 2.00
CHORD_ARM_BOT_ROOT = 3.70   # +23% reinforced bottom cantilever root chord
CHORD_ARM_BOT_TIP = 2.05
WARREN_DIAG_W = 2.15        # Reinforced Warren diagonals
ELBOW_STRUT_W = 3.30        # Reinforced radial Michell-fan elbow spoke

R_INNER_TOP = 4.00          # R4.0 inner desk corner (strict 0.0000 mm3 penetration against sharp 90-deg desk!)
R_INNER_BOT = 8.00          # Smooth R8.0 inner bag-strap cradle corner
X_DESK_EDGE = X_SPINE_IN + R_INNER_TOP  # Exact sharp 90-deg desk front face (+3.5 mm)

EDGE_CHAMFER = 0.45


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
# HEAVY-DUTY 2D PROFILES (REINFORCED WARREN TRUSS + ENLARGED EYE + BARB CLASP)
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

    # Compact R=3.5 mm inner tangent blend around enlarged R_EYE_OUT=10.45 mm eye
    R_bl = 3.5
    xc_bl = X_SPINE_IN + R_bl
    yc_bl = math.sqrt((R_EYE_OUT + R_bl) ** 2 - xc_bl ** 2)

    # ---------- ARM A ----------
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
    arm_A = poly_cs(top_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72)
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
    arm_A = arm_A - circle_cs(R_EYE_IN, 0.0, 0.0, 72) - rect_cs(xb - 5, -14.0, -R_EYE_OUT + 0.05, 0.0)

    # ---------- ARM B (Enlarged Eye + Tight Undercut Barb Clasp) ----------
    # Shifted (+2.0, -2.0) to match Y_DESK_BOT=46 / Y_HOOK_TOP=-44 for identical 4.2 mm deep undercut barb lock!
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
    arm_B = poly_cs(bot_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72)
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
    arm_B = round_outer_cs(arm_B_body, 1.15) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72) + blend_B + buttress_B
    arm_B = arm_B - circle_cs(R_EYE_IN, 0.0, 0.0, 72) - rect_cs(xb - 5, 0.0, -R_EYE_OUT + 0.05, 14.0)

    arm_A_solid = arm_A
    arm_B_solid = arm_B

    # =========================================================================
    # BOTTLENECK-REINFORCED GEOMETRIC CUTOUTS
    # =========================================================================
    def x_out_A(y):
        return np.where(y < y_waist, x_but + (xb - x_but) * (y / y_waist), xb)

    def x_out_B(y):
        return np.where(y > -y_waist, x_but + (xb - x_but) * (-y / y_waist), xb)

    # 1. Vertical Spines (start cleanly clear of enlarged Ø20.9 mm eye!)
    arm_A = _cut_open_spine_slot(arm_A, 13.0, yd - 5.2, x_out_A, X_SPINE_IN, CHORD_SPINE_OUT, CHORD_SPINE_IN, corner_r=2.10)
    arm_B = _cut_open_spine_slot(arm_B, yh + 6.4, -13.0, x_out_B, X_SPINE_IN, CHORD_SPINE_OUT, CHORD_SPINE_IN, corner_r=2.10)

    # 2. Top & Bottom Elbows (heavily reinforced inner corner wrap + thicker radial spoke!)
    elbow_A_inset = arm_A_solid.offset(-3.70, m3.JoinType.Round) - circle_cs(R_it + 5.20, X_SPINE_IN + R_it, yd - R_it, 48)
    spoke_A = capsule_cs([X_SPINE_IN + 1.2, yd - 1.2], [xb + 4.0, yt_r - 4.0], 0.5 * ELBOW_STRUT_W)
    elbow_A_pocket = (elbow_A_inset ^ rect_cs(xb, yd - 2.4, 2.2, yt_r)) - spoke_A
    arm_A = arm_A - round_outer_cs(elbow_A_pocket, 0.72)

    elbow_B_inset = arm_B_solid.offset(-3.70, m3.JoinType.Round) - circle_cs(R_ib + 4.70, X_SPINE_IN + R_ib, yh + R_ib, 48)
    spoke_B = capsule_cs([X_SPINE_IN + 2.5, yh + 2.5], [xb + 4.0, yb_r + 4.0], 0.5 * ELBOW_STRUT_W)
    elbow_B_pocket = (elbow_B_inset ^ rect_cs(xb, yb_r, 2.2, yh + 3.8)) - spoke_B
    arm_B = arm_B - round_outer_cs(elbow_B_pocket, 0.72)

    # 3. Top Desk Arm Warren Truss (ends cleanly at x=32.6 leaving thick solid bridge before clasp pocket)
    arm_A = _cut_warren_arm(
        arm_A, 4.2, 32.6,
        lambda x: np.full_like(x, yd),
        lambda x: yt_r + (yt_t - yt_r) * (x - xb) / (X_DESK_TIP - xb),
        CHORD_ARM_TOP_ROOT, CHORD_ARM_TOP_TIP, is_top=True, n_diags=3, corner_r=0.70,
    )

    # 4. Bottom Bag Hook Arm Warren Truss
    arm_B = _cut_warren_arm(
        arm_B, 4.2, 38.2,
        lambda x: np.full_like(x, yh),
        lambda x: yb_r + (yb_t - yb_r) * (x - xb) / (40.0 - xb),
        CHORD_ARM_BOT_ROOT, CHORD_ARM_BOT_TIP, is_top=False, n_diags=3, corner_r=0.70,
    )

    # ---------- DEEP FLUSH UNDERSIDE UNDERCUT-BARB SNAP CLASP AT ARM A TIP ----------
    arm_B_90_clr = (arm_B.rotate(90.0) ^ rect_cs(30.0, 43.0, 54.0, 54.0)).offset(0.03, m3.JoinType.Round)
    arm_A_raw = arm_A - arm_B_90_clr - rect_cs(X_DESK_EDGE + 0.5, 40.0, 53.5, yd)
    beak_region = arm_A_raw ^ rect_cs(38.0, yd, X_DESK_TIP + 1.0, 54.0)
    beak_smooth = round_outer_cs(beak_region, 0.70)
    replace_box = rect_cs(40.0, yd, 45.2, yd + 3.2)
    arm_A = ((arm_A_raw - replace_box) + (beak_smooth ^ replace_box)) - arm_B_90_clr

    pin_2d = circle_cs(R_PIN, 0.0, 0.0, 72)

    # Measure exact whole-ring click interference across 80..90 deg
    peak_ov, peak_th, peak_delta, peak_perp = 0.0, 0.0, 0.0, 0.0
    for th in np.linspace(80.0, 90.0, 101):
        inter = (arm_A ^ arm_B.rotate(th)) - circle_cs(R_EYE_OUT + 1.5, 0.0, 0.0, 48)
        a = inter.area()
        if a > peak_ov:
            ib = inter.bounds()
            dx, dy = float(ib[2] - ib[0]), float(ib[3] - ib[1])
            peak_ov, peak_th = a, th
            peak_delta = min(dx, dy)
            peak_perp = 2.0 * a / max(math.hypot(dx, dy), 1e-6)
    ov_90_latch = ((arm_A ^ arm_B.rotate(90.0)) - circle_cs(R_EYE_OUT + 1.5, 0.0, 0.0, 48)).area()

    n_holes_A = sum(1 for p in arm_A.to_polygons() if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0) - 1
    n_holes_B = sum(1 for p in arm_B.to_polygons() if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0) - 1

    guard_height = (j_tip_y + R_jtip) - yh
    meta = {
        "desk_y": yd,
        "hook_y": yh,
        "guard_height_mm": guard_height,
        "snap_peak_theta": peak_th,
        "snap_area_mm2": peak_ov,
        "snap_delta_mm": peak_delta,
        "snap_perp_mm": peak_perp,
        "snap_locked_ov": ov_90_latch,
        "n_windows_A": n_holes_A,
        "n_windows_B": n_holes_B,
    }
    return arm_A, arm_B, pin_2d, meta


# =============================================================================
# 3D SOLID BUILDERS — SYMMETRIC DOUBLE-SIDED THICKENED HINGE HUB!
# =============================================================================

def _eye_half_lap_mask() -> m3.CrossSection:
    return circle_cs(R_EYE_OUT + 1.45, 0.0, 0.0, 96)


def _hub_boss_mask() -> m3.CrossSection:
    # Extended thickened hub boss mask: covers the entire 360-deg eye + blends smoothly into
    # the adjacent spine/buttress neck (radius R_EYE_OUT + 3.2 mm)! Because Arm A's boss lives
    # strictly in z in [-H_BOSS, 0] and Arm B's boss lives strictly in z in [H_Z, H_Z + H_BOSS],
    # they NEVER collide during 0..90 deg folding, and BOTH grow UPWARD on the print bed
    # (support + dissimilar interface material still required under both flat eye undersides).
    return circle_cs(R_EYE_OUT + 3.20, 0.0, 0.0, 96)


def _sector_cs(r_in: float, r_out: float, a0_deg: float, a1_deg: float, n: int = 24) -> m3.CrossSection:
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    outer = np.column_stack([r_out * np.cos(angs), r_out * np.sin(angs)])
    inner = np.column_stack([r_in * np.cos(angs[::-1]), r_in * np.sin(angs[::-1])])
    return poly_cs(np.vstack([outer, inner]))


def _keyway_2d() -> m3.CrossSection:
    kw_rect = round_outer_cs(rect_cs(-(WING_R + 0.35), -0.5 * KEYWAY_W, WING_R + 0.35, 0.5 * KEYWAY_W), 0.65).rotate(KEYWAY_ANG_DEG)
    return kw_rect ^ circle_cs(CBORE_R, 0.0, 0.0, 96)


def _build_tapered_boss(boss_2d: m3.CrossSection, z_base: float, height: float, upward: bool = True) -> m3.Manifold:
    """Build a crisp 45-deg sloped/chamfered hub boss rising outward from the arm face (0 overhang on bed!)."""
    n_s = 6
    parts = []
    # Bottom 60% of boss transitions smoothly inward at ~45 deg over 1.2 mm; top 40% is full flat boss with 0.45 chamfer
    # Actually: taper the outer rim cleanly by 1.2 mm over the full H_BOSS=2.0 mm height (31 deg from vertical -> super sleek!)
    for k in range(n_s):
        t0, t1 = k / n_s, (k + 1) / n_s
        tm = 0.5 * (t0 + t1)
        # Smooth 45-deg collar on the outer perimeter (leaving eye circle full width!)
        off = 1.0 * tm if k < n_s - 1 else 1.25
        c_sub = (boss_2d.offset(-off, m3.JoinType.Round) + circle_cs(R_EYE_OUT - 0.15 * tm, 0.0, 0.0, 72)) ^ boss_2d
        if c_sub.area() > 1e-4:
            dz = height / n_s
            if upward:
                parts.append(m3.Manifold.extrude(c_sub, dz + 0.02).translate([0, 0, z_base + t0 * height - 0.01]))
            else:
                parts.append(m3.Manifold.extrude(c_sub, dz + 0.02).translate([0, 0, z_base - t1 * height - 0.01]))
    res = parts[0]
    for pt in parts[1:]:
        res = res + pt
    return res


def build_arm_A_3d(arm_A_2d: m3.CrossSection) -> m3.Manifold:
    R_clear_eye = R_EYE_OUT + 1.45
    eye_mask = _eye_half_lap_mask()
    full_2d = arm_A_2d - eye_mask
    half_2d = arm_A_2d ^ eye_mask.offset(0.8, m3.JoinType.Round)
    boss_2d = arm_A_2d ^ _hub_boss_mask()

    # Main 8.80 mm arm body + 4.25 mm base half-lap eye + outward -Z thickened hub boss (z = -H_BOSS..0)!
    arm_A = extrude_chamfered(full_2d, 0.0, H_Z, ch_bot=EDGE_CHAMFER, ch_top=EDGE_CHAMFER) \
          + extrude_chamfered(half_2d, 0.0, H_EYE_BASE, ch_bot=0.0, ch_top=0.30) \
          + _build_tapered_boss(boss_2d, 0.0, H_BOSS, upward=False)

    z_hub_bot = -H_BOSS
    cbore = m3.Manifold.cylinder(CBORE_DEPTH + 0.25, CBORE_R, CBORE_R, 72).translate([0, 0, z_hub_bot - 0.25])
    bore = m3.Manifold.cylinder(H_HUB + 2.0, R_EYE_IN, R_EYE_IN, 72).translate([0, 0, z_hub_bot - 1.0])
    bore_ch = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN + BORE_CHAMFER, R_EYE_IN, 72).translate([0, 0, z_hub_bot + CBORE_DEPTH - 0.05])
    mate_ch = m3.Manifold.cylinder(0.35, R_EYE_IN, R_EYE_IN + 0.35, 72).translate([0, 0, H_EYE_BASE - 0.35])
    keyway = m3.Manifold.extrude(_keyway_2d(), H_HUB + 2.0).translate([0, 0, z_hub_bot - 1.0])
    arm_A = arm_A - cbore - bore - bore_ch - mate_ch - keyway

    # Hidden internal 45-deg Z-interlock V-ridge on buttress
    x_v0, x_v1 = X_BUTTRESS_OUT + 1.5, -R_clear_eye - 0.2
    if x_v1 > x_v0 + 0.7:
        v_h, zc = 0.85, 0.5 * H_Z
        tri_yz = poly_cs([[0.15, zc - v_h], [-v_h, zc], [0.15, zc + v_h]])
        arm_A = arm_A + m3.Manifold.extrude(tri_yz, x_v1 - x_v0).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([x_v0, 0, 0])
    return arm_A


def build_arm_B_3d(arm_B_2d: m3.CrossSection) -> m3.Manifold:
    R_clear_eye = R_EYE_OUT + 1.45
    eye_mask = _eye_half_lap_mask()
    full_2d = arm_B_2d - eye_mask
    half_2d = arm_B_2d ^ eye_mask.offset(0.8, m3.JoinType.Round)
    boss_2d = arm_B_2d ^ _hub_boss_mask()

    # Main 8.80 mm arm body + 4.25 mm base half-lap eye + outward +Z thickened hub boss (z = H_Z..H_Z+H_BOSS)!
    arm_B = extrude_chamfered(full_2d, 0.0, H_Z, ch_bot=EDGE_CHAMFER, ch_top=EDGE_CHAMFER) \
          + extrude_chamfered(half_2d, H_Z - H_EYE_BASE, H_Z, ch_bot=0.30, ch_top=0.0) \
          + _build_tapered_boss(boss_2d, H_Z, H_BOSS, upward=True)

    z_hub_top = H_Z + H_BOSS
    cbore = m3.Manifold.cylinder(CBORE_DEPTH + 0.25, CBORE_R, CBORE_R, 72).translate([0, 0, z_hub_top - CBORE_DEPTH])
    bore = m3.Manifold.cylinder(H_HUB + 2.0, R_EYE_IN, R_EYE_IN, 72).translate([0, 0, -H_BOSS - 1.0])
    bore_ch = m3.Manifold.cylinder(BORE_CHAMFER + 0.05, R_EYE_IN, R_EYE_IN + BORE_CHAMFER, 72).translate([0, 0, z_hub_top - CBORE_DEPTH - BORE_CHAMFER])
    mate_ch = m3.Manifold.cylinder(0.35, R_EYE_IN + 0.35, R_EYE_IN, 72).translate([0, 0, H_Z - H_EYE_BASE])
    keyway = m3.Manifold.extrude(_keyway_2d(), H_HUB + 2.0).translate([0, 0, -H_BOSS - 1.0])
    arm_B = arm_B - cbore - bore - bore_ch - mate_ch - keyway

    # Full-Height Vertical Radial Detent Ribs + Positive Hard Stop Walls (facing UP on print bed!)
    stop1 = round_outer_cs(_sector_cs(5.15, CBORE_R + 0.5, 154.0, 202.0), 0.40)
    stop2 = round_outer_cs(_sector_cs(5.15, CBORE_R + 0.5, 334.0, 382.0), 0.40)
    det_r = 0.85
    det_dist = (WING_R - 0.18) + det_r  # inner crest gives crisp 0.18 mm radial / 0.36 mm diametral click!
    detents = m3.CrossSection()
    for ang_d in (110.0, 290.0):
        a = math.radians(ang_d)
        detents = detents + circle_cs(det_r, det_dist * math.cos(a), det_dist * math.sin(a), 32)
    cbore_features_2d = (stop1 + stop2 + detents) ^ circle_cs(R_EYE_OUT - 0.2, 0.0, 0.0, 72)
    arm_B = arm_B + extrude_chamfered(cbore_features_2d, z_hub_top - CBORE_DEPTH - 0.05, z_hub_top, ch_bot=0.0, ch_top=0.25)

    x_v0, x_v1 = X_BUTTRESS_OUT + 1.3, -R_clear_eye
    if x_v1 > x_v0 + 0.7:
        v_h, zc = 1.02, 0.5 * H_Z
        tri_yz = poly_cs([[0.25, zc - v_h], [-v_h, zc], [0.25, zc + v_h]])
        arm_B = arm_B - m3.Manifold.extrude(tri_yz, x_v1 - x_v0).rotate([90, 0, 0]).rotate([0, 0, 90]).translate([x_v0, 0, 0])
    return arm_B


def build_bayonet_pin_3d() -> m3.Manifold:
    # Axial stack across H_HUB = 12.80 mm (z = -2.00..10.80):
    #   Arm A counterbore floor = -0.30, Arm B counterbore floor = 9.10 -> nominal span = 9.40 mm (9.10 mm touching)
    #   Pin spans z_bot = -1.96 to z_top = 10.76 (12.72 mm total, flush inside 12.80 mm hub!)
    #   Head underside = -1.96 + 1.53 = -0.43, wing underside = 10.76 - 1.53 = 9.23 -> inner span = 9.66 mm
    #   -> 0.26 mm nominal / 0.56 mm max axial free play -> butter-smooth effortless rotation!
    z_bot, z_top = -H_BOSS + 0.04, H_Z + H_BOSS - 0.04
    shaft = m3.Manifold.cylinder(z_top - z_bot, R_PIN, R_PIN, 72).translate([0, 0, z_bot])

    head_main = m3.Manifold.cylinder(HEAD_T - 0.24, HEAD_R, HEAD_R, 72).translate([0, 0, z_bot + 0.24])
    head_ch = m3.Manifold.cylinder(0.24, HEAD_R - 0.24, HEAD_R, 72).translate([0, 0, z_bot])
    head_fillet = m3.Manifold.cylinder(PIN_NECK_FILLET, R_PIN + PIN_NECK_FILLET, R_PIN, 72).translate([0, 0, z_bot + HEAD_T])
    head = head_main + head_ch + head_fillet

    wing_2d = round_outer_cs(rect_cs(-WING_R, -0.5 * WING_W, WING_R, 0.5 * WING_W), 0.75)
    wings = extrude_chamfered(wing_2d, z_top - WING_T, z_top, ch_bot=0.22, ch_top=0.24)
    wing_mask = m3.Manifold.extrude(wing_2d, H_HUB + 2.0).translate([0, 0, z_bot - 1.0])
    wing_fillet = m3.Manifold.cylinder(PIN_NECK_FILLET, R_PIN, R_PIN + PIN_NECK_FILLET, 72).translate([0, 0, z_top - WING_T - PIN_NECK_FILLET]) ^ wing_mask

    pin = (shaft + head + wings + wing_fillet) ^ m3.Manifold.cube([24.0, 2.0 * PIN_FLAT_HALF, 24.0], center=True).translate([0, 0, 0.5 * H_Z])

    # Deep vertical-printed flat screwdriver slot (2.30 mm deep x 1.60 mm wide, 5.55 mm thick XY side walls!)
    slot_xz = poly_cs([
        [-0.5 * SLOT_W - 0.30, z_bot - 0.25],
        [+0.5 * SLOT_W + 0.30, z_bot - 0.25],
        [+0.5 * SLOT_W + 0.30, z_bot + 0.02],
        [+0.5 * SLOT_W, z_bot + 0.32],
        [+0.5 * SLOT_W, z_bot + SLOT_DEPTH - 0.28],
        [+0.5 * SLOT_W - 0.28, z_bot + SLOT_DEPTH],
        [-0.5 * SLOT_W + 0.28, z_bot + SLOT_DEPTH],
        [-0.5 * SLOT_W, z_bot + SLOT_DEPTH - 0.28],
        [-0.5 * SLOT_W, z_bot + 0.32],
        [-0.5 * SLOT_W - 0.30, z_bot + 0.02],
    ])
    slot = m3.Manifold.extrude(slot_xz, 12.0).translate([0, 0, -6.0]).rotate([90, 0, 0])
    return (pin - slot).rotate([0, 0, KEYWAY_ANG_DEG + 90.0])


def _xy_min_dist(m1: m3.Manifold, m2: m3.Manifold) -> float:
    s1, s2 = m1.slice(1.5), m2.slice(1.5)
    for d in (1.0, 2.5, 4.0, 5.5):
        if (s1.offset(d, m3.JoinType.Round) ^ s2).area() > 0.01:
            return d - 1.0
    return 6.0


def build_print_plate(arm_A: m3.Manifold, arm_B: m3.Manifold, pin: m3.Manifold):
    # On print bed:
    #   - Arm A flipped: arm body sits 100% flat at z_bed=0..8.80; eye boss grows UP to z_bed=10.80, counterbore UP!
    #   - Arm B upright: arm body sits 100% flat at z_bed=0..8.80; eye boss grows UP to z_bed=10.80, counterbore+detents UP!
    #   - Both flat horizontal eye undersides at z_bed=4.55 require build-plate support + dissimilar support interface material (0 mm Top Z).
    A_flip = arm_A.rotate([180, 0, 0])
    bA = A_flip.bounding_box()
    A_bed = A_flip.translate([-bA[0], -bA[1], -bA[2]])

    B_up = arm_B.rotate([0, 0, 180])
    bB = B_up.bounding_box()
    A_bb = A_bed.bounding_box()
    B_bed = B_up.translate([A_bb[3] - bB[0] - 24.0, A_bb[4] - bB[1] - 50.0, -bB[2]])
    while (A_bed ^ B_bed).volume() > 0.0 or _xy_min_dist(A_bed, B_bed) < 4.5:
        B_bed = B_bed.translate([2.0, 0.0, 0.0])

    P_flat = pin.rotate([0, 0, -(KEYWAY_ANG_DEG + 90.0)]).rotate([90, 0, 0])
    bP = P_flat.bounding_box()
    P_bed = P_flat.translate([26.0 - bP[0], 20.0 - bP[1], -bP[2]])
    while _xy_min_dist(A_bed + B_bed, P_bed) < 5.0:
        P_bed = P_bed.translate([0.0, 2.0, 0.0])

    plate = A_bed + B_bed + P_bed
    bp = plate.bounding_box()
    return plate.translate([-bp[0], -bp[1], -bp[2]]), A_bed, B_bed, P_bed


# =============================================================================
# AUTOMATED VERIFICATION SUITE
# =============================================================================

def verify_all(arm_A_2d, arm_B_2d, arm_A, arm_B, pin, plate, A_bed, B_bed, P_bed, meta):
    print("\n" + "=" * 78)
    print("  TRUSSHOOK V7 HD: ENLARGED Ø9.2 PIVOT + 12.8 mm DOUBLE-SIDED HUB + BARB CLASP")
    print("=" * 78)

    for name, m in [("Arm A (HD)", arm_A), ("Arm B (HD)", arm_B), ("Pin Ø9.2 HD", pin), ("Print Plate", plate)]:
        tm = manifold_to_trimesh(m)
        vol = m.volume() / 1000.0
        bb = m.bounding_box()
        dims = (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
        assert tm.is_watertight, f"{name} is NOT watertight!"
        print(f"  [OK] {name:13s}: {dims[0]:5.1f} x {dims[1]:5.1f} x {dims[2]:4.1f} mm | Vol={vol:5.2f} cm3 | Solid PLA={vol*1.24:5.1f} g | WT=True")

    total_vol = (arm_A.volume() + arm_B.volume() + pin.volume()) / 1000.0
    print(f"\n  >> Hinge Hub Thickness        : {H_HUB:.1f} mm ({H_Z:.1f} mm arm + 2x{H_BOSS:.1f} mm symmetric boss) | Eye Web={H_EYE-CBORE_DEPTH:.2f} mm/arm!")
    print(f"  >> Total 3-Part Solid Volume  : {total_vol:.2f} cm3 ({total_vol*1.24:.1f} g @ 100% solid PLA, vs Ref v2.8: 20.00 cm3 / 24.8 g)")
    print(f"  >> Est. Sliced Mass (5 walls + 25% gyroid): ~{total_vol*1.24*0.88:.1f} g | Vol vs v2.8: {(total_vol/20.003 - 1.0)*100:+.1f}%")

    # Verify flat bed contact on all 3 parts!
    for name, m in [("A_bed", A_bed), ("B_bed", B_bed), ("P_bed", P_bed)]:
        bb = m.bounding_box()
        c_area = m.slice(0.1).area()
        print(f"  [Bed Fit]      {name}: z=[{bb[2]:.2f}, {bb[5]:.2f}] mm | Bed contact area = {c_area:.1f} mm2")
        assert abs(bb[2]) < 1e-3 and c_area > 30.0

    max_free_ov = max((arm_A ^ arm_B.rotate([0, 0, th])).volume() for th in [0.0, 2.0, 15.0, 30.0, 45.0, 60.0, 75.0, 82.0])
    ov_90 = (arm_A ^ arm_B.rotate([0, 0, 90.0])).volume()
    print(f"  [Free Swing]   Max overlap across 0..82 deg   : {max_free_ov:.4f} mm3 (symmetric bosses NEVER collide!)")
    print(f"  [Barb Clasp]   Click @ theta={meta['snap_peak_theta']:.2f} deg : perp={meta['snap_perp_mm']:.2f} mm, area={meta['snap_area_mm2']:.2f} mm2")
    print(f"  [Locked 90°]   Overlap in closed ring state   : {ov_90:.4f} mm3")
    assert max_free_ov < 0.05, f"Free-swing interference: {max_free_ov}"
    assert 1.80 <= meta["snap_perp_mm"] <= 2.80
    assert ov_90 < 0.05

    ov_pA, ov_pB = (arm_A ^ pin).volume(), (arm_B ^ pin).volume()
    pin_asm = pin.rotate([0, 0, -90.0])
    max_pass = max(((arm_A + arm_B) ^ pin_asm.translate([0, 0, dz])).volume() for dz in np.linspace(-H_HUB, 0.0, 21))
    det_ov = max((arm_B ^ pin.rotate([0, 0, th - 135.0])).volume() for th in np.linspace(95.0, 125.0, 31))
    stop_ov = (arm_B ^ pin.rotate([0, 0, 155.0 - 135.0])).volume()
    print(f"  [Pin Lock]     Locked overlap: Arm A={ov_pA:.4f} mm3, Arm B={ov_pB:.4f} mm3 | Insert @ 45°={max_pass:.4f} mm3")
    print(f"  [Pin Detent]   Radial click peak @ ~110°={det_ov:.3f} mm3 | Positive stop @ 155°={stop_ov:.3f} mm3")
    assert ov_pA < 0.02 and ov_pB < 0.02 and max_pass < 0.02
    assert det_ov > 0.05 and stop_ov > 1.0

    # Strict 3D Sharp-90-deg Desk Non-Interpenetration Check
    desk_36 = m3.Manifold.cube([100.0, 36.0, 30.0]).translate([X_DESK_EDGE, Y_DESK_BOT - 36.0, -10.0])
    ov_desk = (arm_A ^ desk_36).volume() + (arm_B ^ desk_36).volume() + (pin ^ desk_36).volume()
    print(f"  [Desk Fit]     Sharp 90° 36mm desk @ x={X_DESK_EDGE:.1f}mm overlap : {ov_desk:.4f} mm3")
    assert ov_desk < 0.001

    folded = arm_A + arm_B.rotate([0, 0, 90.0]) + pin
    fb = folded.bounding_box()
    fw, fh, fz = fb[3] - fb[0], fb[4] - fb[1], fb[5] - fb[2]
    print(f"  [Folded Ring]  {fw:.1f} x {fh:.1f} x {fz:.1f} mm (arm body 8.8 mm, hinge hub 12.8 mm)")
    print("=" * 78 + "\n")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    arm_A_2d, arm_B_2d, pin_2d, meta = build_2d_profiles()
    arm_A = build_arm_A_3d(arm_A_2d)
    arm_B = build_arm_B_3d(arm_B_2d)
    pin = build_bayonet_pin_3d()
    plate, A_bed, B_bed, P_bed = build_print_plate(arm_A, arm_B, pin)

    verify_all(arm_A_2d, arm_B_2d, arm_A, arm_B, pin, plate, A_bed, B_bed, P_bed, meta)

    stl_plate = os.path.join(OUT_DIR, "02_trusshook_hd_print_plate.stl")
    manifold_to_trimesh(plate).export(stl_plate)
    manifold_to_trimesh(A_bed).export(os.path.join(OUT_DIR, "hd_part_A_upper_arm.stl"))
    manifold_to_trimesh(B_bed).export(os.path.join(OUT_DIR, "hd_part_B_lower_arm.stl"))
    manifold_to_trimesh(P_bed).export(os.path.join(OUT_DIR, "hd_part_C_bayonet_pin.stl"))
    print(f"Exported HD print plate STL: {stl_plate}")

    scene = trimesh.Scene()
    for m, col in [
        (manifold_to_trimesh(arm_A), [46, 56, 68, 255]),
        (manifold_to_trimesh(arm_B), [64, 78, 94, 255]),
        (manifold_to_trimesh(pin), [235, 118, 42, 255]),
        (manifold_to_trimesh(arm_A.translate([90.0, 0.0, 0.0])), [46, 56, 68, 255]),
        (manifold_to_trimesh(arm_B.rotate([0, 0, 90.0]).translate([90.0, 0.0, 0.0])), [64, 78, 94, 255]),
        (manifold_to_trimesh(pin.translate([90.0, 0.0, 0.0])), [235, 118, 42, 255]),
    ]:
        m.visual.vertex_colors = col
        scene.add_geometry(m)
    glb_path = os.path.join(OUT_DIR, "trusshook_hd_preview.glb")
    scene.export(glb_path)
    print(f"Exported HD preview GLB:     {glb_path}")


if __name__ == "__main__":
    main()
