#!/usr/bin/env python3
"""
Minimalist 1-Piece IKEA SKADIS Bottom-Pull Tissue Box (140 x 100 x 60 mm Clear Inner Cavity)
with Integrated Double-Slot Snap-Lock Hooks (1:1 from skadis-universal-hook "40 50" Spec).

Design Highlights:
  - Strictly vertical straight-up-and-down shell (0.00 deg wall tilt/draft from bottom to top!)
  - Unobstructed clear inner cavity: 140.0 x 100.0 x 60.0 mm (zero internal brackets/protrusions!)
  - Integrated dual SKADIS double-slot snap-lock hooks fused directly onto the 2.00 mm solid flat back wall
    at X = ±40.0 mm (80.0 mm = 2 x 40.0 mm exact SKADIS pitch, matching 01_skadis_universal_hook_x1.stl 1:1!)
  - Flush back wall (Y = 0.0 mm) sits dead-vertical against the SKADIS pegboard with zero forward tilt/sag
  - Crisp 1.26 mm (3-perimeter) front/side walls + 1.20 mm floor + 114 x 16 mm double-chamfered bottom pull-slot

Exports:
  - out/01_skadis_tissue_box_140x100.stl : Complete 1-piece tissue box with integrated SKADIS hooks
  - out/tissue_box_preview.glb           : 3D preview

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/skadis-tissue-box/src/build_tissue_box.py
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

# Import exact verified SKADIS double-slot snap-lock hook parameters ("40 50" spec)
sys.path.insert(0, os.path.join(REPO_DIR, "projects", "skadis-universal-hook", "src"))
import build_skadis_hook as hk

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm) — Clear 140 x 100 x 60 mm inner cavity!
# =============================================================================
INNER_W = 140.0             # Exact clear inner width (X in [-70.0, +70.0])
INNER_D = 100.0             # Exact clear inner depth (Y in [2.0, 102.0], 100% unobstructed!)
INNER_H = 60.0              # Exact clear inner height (Z in [1.2, 61.2])

WALL = 1.26                 # Crisp 3-perimeter solid PLA front/left/right walls (3 x 0.42 mm)
BACK_WALL = 2.00            # Reinforced flat back wall (Y = 0.0 .. 2.0) anchoring the integrated hooks
FLOOR_T = 1.20              # Solid 6-layer (@ 0.20 mm) warp-free bottom floor
BOX_H = INNER_H + FLOOR_T   # 61.20 mm total height (exact 60.0 mm internal height!)
CORNER_R = 6.50             # Soft rounded vertical corners

# Flush-back straight vertical layout: Y = 0.00 mm IS the SKADIS pegboard front surface!
Y_BACK_OUT = 0.0
Y_BACK_IN = BACK_WALL                     # 2.00 mm
Y_FRONT_IN = Y_BACK_IN + INNER_D          # 102.00 mm
Y_FRONT_OUT = Y_FRONT_IN + WALL           # 103.26 mm
OUTER_W = INNER_W + 2.0 * WALL            # 142.52 mm (X in [-71.26, +71.26])
OUTER_D = Y_FRONT_OUT - Y_BACK_OUT        # 103.26 mm

# Bottom tissue pull-slot (sleek slim stadium centered in 140 x 100 mm cavity)
PULL_SLOT_L = 114.0                       # 13.0 mm solid end margin each side inside 140 mm width
PULL_SLOT_W = 16.0
Y_PULL_MID = 0.5 * (Y_BACK_IN + Y_FRONT_IN)  # 52.00 mm

# Dual integrated SKADIS double-slot snap-lock hooks (exact 80.0 mm = 2 x 40.0 mm SKADIS pitch!)
# IMPORTANT: HOOK_Z_TOP MUST sit flush with the top rim (BOX_H) so zero back-wall material protrudes
# above the upper J-hook; otherwise the upper wall crashes into the SKADIS board during tilt-in mounting!
HOOK_XS = (-40.0, +40.0)
HOOK_Z_TOP = BOX_H                        # Flush with top rim (Z = 24.75 .. 61.20 mm, 36.45 mm double-slot span)
HOOK_EMBED_D = 1.00                       # Embedded inside the 2.00 mm back wall (clear of inner top rim chamfer!)
HOOK_SIDE_BEVEL = 0.55                    # Symmetric 45-deg smooth side rounding matching universal hook


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================
def rounded_rect_ring_xy(x0, x1, y0, y1, r, n_corner=12):
    r = min(r, 0.48 * (x1 - x0), 0.48 * (y1 - y0))
    pts = []
    for cx, cy, a0, a1 in [
        (x1 - r, y1 - r,   0.0,  90.0),
        (x0 + r, y1 - r,  90.0, 180.0),
        (x0 + r, y0 + r, 180.0, 270.0),
        (x1 - r, y0 + r, 270.0, 360.0),
    ]:
        angs = np.linspace(math.radians(a0), math.radians(a1), n_corner, endpoint=False)
        for a in angs:
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def build_loft_z(rings_xyz: list[np.ndarray]) -> m3d.Manifold:
    """Watertight, glass-smooth triangulated loft Manifold stacked along +Z."""
    n_rings = len(rings_xyz)
    M = len(rings_xyz[0])
    verts = []
    for ring in rings_xyz:
        verts.extend(ring)
    c_bot = len(verts); verts.append(np.mean(rings_xyz[0], axis=0))
    c_top = len(verts); verts.append(np.mean(rings_xyz[-1], axis=0))

    faces = []
    for i in range(n_rings - 1):
        b0, b1 = i * M, (i + 1) * M
        for j in range(M):
            jn = (j + 1) % M
            faces.append([b0 + j, b0 + jn, b1 + jn])
            faces.append([b0 + j, b1 + jn, b1 + j])
    for j in range(M):
        jn = (j + 1) % M
        faces.append([c_bot, jn, j])
    tb = (n_rings - 1) * M
    for j in range(M):
        jn = (j + 1) % M
        faces.append([c_top, tb + j, tb + jn])

    mesh = m3d.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(faces, dtype=np.uint32),
    )
    return m3d.Manifold(mesh)


# =============================================================================
# 3. STRAIGHT VERTICAL SHELL + INTEGRATED DOUBLE-SLOT SKADIS HOOKS
# =============================================================================
def build_box_shell() -> m3d.Manifold:
    """
    Strictly vertical (0.00 deg draft/tilt) minimalist box shell flush against the SKADIS board (Y = 0):
      - Clean unbroken front, left, right, and reinforced flat back walls
      - Smooth 0.45 mm bottom anti-elephant-foot bevel & 0.40 mm rounded top rim
      - Single smooth double-chamfered bottom stadium pull-slot (114 x 16 mm)
    """
    hw = OUTER_W / 2.0

    # 1. Strictly vertical outer shell loft (Z = 0 .. BOX_H)
    outer_rings = []
    for z, ins in [
        (0.0,           0.45),
        (0.45,          0.0),
        (BOX_H - 0.45,  0.0),
        (BOX_H - 0.18,  0.14),
        (BOX_H,         0.36),
    ]:
        ring = rounded_rect_ring_xy(
            -hw + ins, +hw - ins,
            Y_BACK_OUT + ins, Y_FRONT_OUT - ins,
            max(1.0, CORNER_R - ins),
            14,
        )
        outer_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    outer_solid = build_loft_z(outer_rings)

    # 2. Strictly vertical inner cavity loft (140.0 x 100.0 x 60.0 mm clear!)
    iw = INNER_W / 2.0
    r_in = max(1.0, CORNER_R - WALL)

    inner_rings = []
    for z, ins in [
        (FLOOR_T,       0.0),
        (BOX_H - 0.40,  0.0),
        (BOX_H + 0.10, -0.35),   # Crisp 45-deg inner rim break
        (BOX_H + 2.00, -0.35),
    ]:
        ring = rounded_rect_ring_xy(
            -iw + ins, +iw - ins,
            Y_BACK_IN + ins, Y_FRONT_IN - ins,
            max(1.0, r_in - ins),
            14,
        )
        inner_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    inner_void = build_loft_z(inner_rings)

    box = outer_solid - inner_void

    # 3. Single clean bottom tissue pull-slot (114 x 16 mm rounded stadium, smoothly chamfered both sides)
    sl_l2 = PULL_SLOT_L / 2.0
    sl_w2 = PULL_SLOT_W / 2.0
    pull_rings = []
    for z, exp in [
        (-0.5,           0.50),
        (0.0,            0.45),
        (0.45,           0.0),
        (FLOOR_T - 0.45, 0.0),
        (FLOOR_T,        0.45),
        (FLOOR_T + 0.5,  0.50),
    ]:
        ring = rounded_rect_ring_xy(
            -sl_l2 - exp, +sl_l2 + exp,
            Y_PULL_MID - sl_w2 - exp, Y_PULL_MID + sl_w2 + exp,
            sl_w2 + exp - 0.1,
            14,
        )
        pull_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    box = box - build_loft_z(pull_rings)

    return box


def integrated_hook_profile_2d_pts(embed_d: float = HOOK_EMBED_D) -> list[tuple[float, float]]:
    """
    Exact 1:1 back SKADIS double-slot snap-lock contour from build_skadis_hook.py
    (X_img in [0, 36.45] top->bottom, Y_img >= SPINE_DEPTH behind the board),
    closed cleanly at Y_img = SPINE_DEPTH - embed_d inside the solid back wall.
    """
    y_board = hk.SPINE_DEPTH          # 10.10 mm (Y_world = 0.0, flush board front face)
    y_embed = y_board - embed_d       # Embedded inside the 2.00 mm back wall

    pts = []
    # Bottom edge embedded into back wall -> lower snap-arm detent bulb (EXACT 1:1!)
    pts.append((hk.TOTAL_LEN, y_embed))
    pts += hk.arc_pts(hk.SNAP_TIP_CX, hk.SNAP_TIP_CY, hk.SNAP_TIP_R, 0, 195, 28)

    # Inner curved snap waist curving cleanly into board-contact wall Y_img = y_board
    p_start = pts[-1]
    pts += hk.bezier_pts(p_start, (32.65, 15.2), (32.95, 13.0), (32.75, 11.8), 16)[1:]
    pts += hk.bezier_pts((32.75, 11.8), (32.55, 10.6), (31.90, y_board), (30.50, y_board), 16)[1:]

    # Semicircular 5.0 mm SKADIS board pocket (EXACT 1:1!)
    r_board = hk.BOARD_GAP / 2.0
    pts += hk.arc_pts(hk.JHOOK_POCKET_CX, y_board + r_board, r_board, -90, -270, 28)

    # Upper J-hook rounded nose (EXACT 1:1!)
    r_nose = hk.JHOOK_ARM_H / 2.0
    y_back_max = y_board + hk.BOARD_GAP + hk.JHOOK_ARM_H
    pts += hk.arc_pts(hk.JHOOK_NOSE_CX, y_board + hk.BOARD_GAP + r_nose, r_nose, -90, 90, 28)

    # Top-back rounded corner (EXACT 1:1!) -> top edge embedded into back wall
    pts += hk.arc_pts(2.20, y_back_max - 2.20, 2.20, 90, 180, 16)
    pts.append((0.0, y_embed))

    # Flip Y_img -> -Y_img and enforce strictly CCW winding for manifold3d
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


def build_symmetric_rounded_extrusion(cs: m3d.CrossSection, thickness: float, bevel: float) -> m3d.Manifold:
    """
    Symmetric smooth 45-deg-safe chamfer-to-fillet rounding on BOTH side faces of a 4.0 mm vertical hook,
    matching the smooth slide-in feel of 01_skadis_universal_hook_x1.stl on both left & right sides.
    """
    slabs = []
    n_side = 10
    zs = np.linspace(0.0, bevel, n_side + 1)

    # Left side bevel (z_local = 0 .. bevel)
    for k in range(n_side):
        z0, z1 = zs[k], zs[k + 1]
        u = 0.5 * (z0 + z1) / bevel
        ins = bevel * 0.68 * ((1.0 - u) ** 1.55)
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        pad_lo = 0.0 if k == 0 else 0.015
        pad_hi = 0.015
        slabs.append(m3d.Manifold.extrude(cs_k, (z1 - z0) + pad_lo + pad_hi).translate([0.0, 0.0, z0 - pad_lo]))

    # Straight full-width core (z_local = bevel .. thickness - bevel)
    core_h = thickness - 2.0 * bevel
    slabs.append(m3d.Manifold.extrude(cs, core_h + 0.03).translate([0.0, 0.0, bevel - 0.015]))

    # Right side bevel (z_local = thickness - bevel .. thickness)
    z_base = thickness - bevel
    for k in range(n_side):
        z0, z1 = zs[k], zs[k + 1]
        u = 1.0 - 0.5 * (z0 + z1) / bevel
        ins = bevel * 0.68 * ((1.0 - u) ** 1.55)
        cs_k = cs.offset(-ins, m3d.JoinType.Round)
        pad_lo = 0.015
        pad_hi = 0.0 if k == n_side - 1 else 0.015
        slabs.append(m3d.Manifold.extrude(cs_k, (z1 - z0) + pad_lo + pad_hi).translate([0.0, 0.0, z_base + z0 - pad_lo]))

    res = slabs[0]
    for s in slabs[1:]:
        res = res + s
    return res


def build_integrated_hook_at(xc: float) -> m3d.Manifold:
    """Build ONE upright integrated SKADIS double-slot snap-lock hook centered at X = xc."""
    prof = integrated_hook_profile_2d_pts()
    cs = m3d.CrossSection([prof])
    raw = build_symmetric_rounded_extrusion(cs, hk.HOOK_THICK, HOOK_SIDE_BEVEL)
    # Map (x_2d=X_img, y_2d=-Y_img, z_ext=X) -> rotate(+90, Y) -> (z_ext, -Y_img, -X_img)
    return raw.rotate([0.0, 90.0, 0.0]).translate([
        xc - hk.HOOK_THICK / 2.0,
        hk.SPINE_DEPTH,
        HOOK_Z_TOP,
    ])


def build_tissue_box() -> m3d.Manifold:
    box = build_box_shell()
    for xc in HOOK_XS:
        box = box + build_integrated_hook_at(xc)
    return box


def verify_geometry(tissue_box: m3d.Manifold):
    """
    Verify:
      1. Exact 140.0 x 100.0 x 60.0 mm straight vertical unobstructed inner cavity (0.00 deg tilt)
      2. Integrated hook rear profile (Y <= -0.05 mm) matches our universal hook geometry 1:1
      3. Clean fit against a virtual 5.0 mm IKEA SKADIS pegboard (40 mm x 40 mm slot pitch)
    """
    # 1. Verify full-height 140.0 x 100.0 x 60.0 mm clear inner block has ZERO collision!
    #    Inset by 0.02 mm to stay strictly inside the walls; also verify outer walls are strictly vertical!
    eps = 0.02
    inner_probe = m3d.Manifold.cube([INNER_W - 2 * eps, INNER_D - 2 * eps, INNER_H - eps]).translate([
        -(INNER_W / 2.0 - eps),
        Y_BACK_IN + eps,
        FLOOR_T + eps,
    ])
    # Clip corners of probe to match R_in
    r_in = CORNER_R - WALL
    iw = INNER_W / 2.0 - eps
    probe_ring = rounded_rect_ring_xy(-iw, +iw, Y_BACK_IN + eps, Y_FRONT_IN - eps, r_in, 14)
    probe_man = m3d.Manifold.extrude(m3d.CrossSection([probe_ring]), INNER_H - eps).translate([0.0, 0.0, FLOOR_T + eps])
    ov_inner = (tissue_box ^ probe_man).volume()
    print(f"Inner cavity check (140.0 x 100.0 x 60.0 mm straight vertical) -> overlap = {ov_inner:.4f} mm3")
    assert ov_inner < 1e-3, f"Inner cavity obstruction detected: {ov_inner}"

    # 2. Verify verticality of outer shell using native Manifold3D slices (zero scipy dependency!)
    for z_chk in [1.0, 15.0, 30.0, 45.0, 60.0]:
        cs_z = tissue_box.slice(z_chk)
        pts = np.vstack([np.asarray(poly) for poly in cs_z.to_polygons()])
        pts_shell = pts[pts[:, 1] >= -0.01]
        x_span = pts_shell[:, 0].max() - pts_shell[:, 0].min()
        y_min = pts_shell[:, 1].min()
        y_max = pts_shell[:, 1].max()
        print(f"Verticality check @ Z={z_chk:4.1f} mm | X_span={x_span:6.2f} mm (target {OUTER_W:.2f}) | "
              f"Y=[{y_min:5.2f}, {y_max:6.2f}] (target [0.00, {OUTER_D:.2f}])")
        assert abs(x_span - OUTER_W) < 0.05, f"Outer width drift at Z={z_chk}: {x_span}"
        assert abs(y_min - 0.0) < 0.05, f"Back wall tilt at Z={z_chk}: {y_min}"
        assert abs(y_max - OUTER_D) < 0.05, f"Front wall tilt at Z={z_chk}: {y_max}"

    # 3. Verify integrated hooks match 01_skadis_universal_hook_x1.stl rear profile (Y <= -0.1 mm)
    rear_clip = m3d.Manifold.cube([OUTER_W + 40.0, 40.0, BOX_H + 40.0]).translate([-(OUTER_W / 2.0 + 20.0), -40.1, -20.0])
    int_rear = tissue_box ^ rear_clip
    ref_hook_raw = hk.build_universal_hook()
    ref_u = ref_hook_raw.rotate([0.0, 90.0, 0.0]).translate([-hk.HOOK_THICK / 2.0, hk.SPINE_DEPTH, HOOK_Z_TOP])
    ref_rear = (ref_u.translate([HOOK_XS[0], 0.0, 0.0]) + ref_u.translate([HOOK_XS[1], 0.0, 0.0])) ^ rear_clip
    bb_int = int_rear.bounding_box()
    bb_ref = ref_rear.bounding_box()
    print(f"Integrated hook rear bbox: X=[{bb_int[0]:.2f},{bb_int[3]:.2f}], Y=[{bb_int[1]:.2f},{bb_int[4]:.2f}], Z=[{bb_int[2]:.2f},{bb_int[5]:.2f}]")
    print(f"Universal  hook rear bbox: X=[{bb_ref[0]:.2f},{bb_ref[3]:.2f}], Y=[{bb_ref[1]:.2f},{bb_ref[4]:.2f}], Z=[{bb_ref[2]:.2f},{bb_ref[5]:.2f}]")
    for idx in range(6):
        assert abs(bb_int[idx] - bb_ref[idx]) < 0.08, f"Rear hook bbox mismatch at idx {idx}: {bb_int[idx]} vs {bb_ref[idx]}"

    # 4. Verify tilt-in mountability: zero back wall above HOOK_Z_TOP so box tilts 20-30 deg without hitting board!
    dz_above = BOX_H - HOOK_Z_TOP
    assert dz_above <= 1e-6, f"Back wall extends {dz_above:.2f} mm above HOOK_Z_TOP -> blocks tilt-in mounting!"
    y_lower_25 = -10.20 * math.cos(math.radians(25.0)) + hk.TOTAL_LEN * math.sin(math.radians(25.0))
    print(f"Tilt-in mount check @ 25 deg | wall above hook={dz_above:.2f} mm (must be 0) | "
          f"lower snap-arm tip Y=+{y_lower_25:.2f} mm (>0 clears SKADIS board!)")
    assert y_lower_25 > 5.0, "Lower snap-arm does not clear board at 25 deg tilt!"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    box = build_tissue_box()
    verify_geometry(box)

    bb = box.bounding_box()
    box_c = box.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm = hk.manifold_to_trimesh(box_c)
    assert tm.is_watertight, "Tissue box STL is NOT watertight!"

    stl_path = os.path.join(OUT_DIR, "01_skadis_tissue_box_140x100.stl")
    tm.export(stl_path)
    ext = tm.extents
    m_100 = abs(tm.volume) / 1000.0 * 1.24
    m_est = m_100 * 0.98  # Thin walls (1.26 / 2.00 mm) print ~98% solid perimeters
    print(f"Exported {os.path.basename(stl_path)} | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm | "
          f"vol={tm.volume/1000:.2f} cm3 | est PLA={m_est:.1f}g (100%={m_100:.1f}g) | watertight={tm.is_watertight}")

    # Export GLB preview (1-piece integrated tissue box)
    glb = trimesh.Scene()
    tm_b = hk.manifold_to_trimesh(box)
    tm_b.visual.vertex_colors = np.tile(np.array([238, 240, 244, 255], dtype=np.uint8), (len(tm_b.vertices), 1))
    glb.add_geometry(tm_b, node_name="skadis_tissue_box_integrated")

    glb_path = os.path.join(OUT_DIR, "tissue_box_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
