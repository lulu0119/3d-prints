#!/usr/bin/env python3
"""
Minimalist 1-Piece IKEA SKADIS Bottom-Pull Tissue Box (140 x 100 x 60 mm Clear Inner Cavity)
with Dual-Row Integrated SKADIS J-Hooks (4x Simple Drop-In Hooks, NO Anti-Drop Snap Latch).

Design Highlights:
  - Strictly vertical straight-up-and-down shell (0.00 deg wall tilt/draft from bottom to top!)
  - Unobstructed clear inner cavity: 140.0 x 100.0 x 60.0 mm (zero internal brackets/protrusions!)
  - 4x integrated SKADIS J-hooks (2 columns x 2 rows = 80.0 mm horizontal x 40.0 mm vertical exact pitch):
      * Both upper AND lower rows are simple downward-pointing J-hooks (no tight anti-drop snap-arm!)
      * 10.4 mm tall hook slides straight horizontally into 15.0 mm SKADIS slots (+4.6 mm entry margin!)
        and drops straight down ~5.5 mm to seat flush against the 5.0 mm board (5.30 mm board gap)
  - Flush back wall (Y = 0.0 mm) sits dead-vertical against the SKADIS pegboard with zero forward tilt/sag
  - Crisp 1.26 mm (3-perimeter) front/side walls + 1.20 mm floor + 114 x 16 mm double-chamfered bottom pull-slot

Exports:
  - out/01_skadis_tissue_box_140x100.stl : Complete 1-piece tissue box with 4x integrated SKADIS J-hooks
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

# 4x Integrated SKADIS J-Hooks (2 columns x 2 rows: 80.0 mm horizontal x 40.0 mm vertical pitch!)
# Both upper and lower rows are identical simple drop-in J-hooks (NO anti-drop snap latch!):
# - Straight horizontal slide-in (0 deg tilt!) through 15.0 mm SKADIS slots (10.4 mm hook -> +4.6 mm clearance!)
# - Straight vertical drop (~5.5 mm) seats all 4 hooks snugly onto the 5.0 mm SKADIS board (5.30 mm gap!)
HOOK_XS = (-40.0, +40.0)                  # Exact 80.0 mm = 2 x 40.0 mm horizontal SKADIS pitch
HOOK_Z_PITCH = 40.0                       # Exact 40.0 mm vertical same-column SKADIS slot pitch
HOOK_Z_TOP_UPPER = 57.00                  # Upper row top (4.20 mm cleanly below top rim; Z = 46.60..57.00)
HOOK_Z_TOPS = (HOOK_Z_TOP_UPPER, HOOK_Z_TOP_UPPER - HOOK_Z_PITCH)  # (57.00, 17.00 mm)
HOOK_THICK = 4.00                         # 4.0 mm wide (slides cleanly into 5.0 mm wide SKADIS slots)
HOOK_BOARD_GAP = 5.40                     # +0.40 mm comfortable clearance over 5.0 mm painted SKADIS MDF
HOOK_NECK_H = 4.80                        # Solid horizontal neck height
HOOK_LIP_T = 4.50                         # Downward rear hook lip thickness (R = 2.25 mm rounded nose)
HOOK_TOTAL_H = 10.40                      # Total hook height (15.0 mm slot -> 4.60 mm effortless entry room!)
HOOK_EMBED_D = 1.00                       # Embedded inside the 2.00 mm flat back wall
HOOK_SIDE_BEVEL = 0.55                    # Symmetric 45-deg smooth side rounding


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


def single_jhook_profile_2d_pts(embed_d: float = HOOK_EMBED_D) -> list[tuple[float, float]]:
    """
    Clean flat-seated SKADIS drop-in J-hook profile in local coordinates:
      - x_img in [0.0, HOOK_TOTAL_H=10.40] (top -> bottom)
      - y_img = 0.0 is SKADIS board front face (Y_world = 0.0); y_img > 0 protrudes behind the board (-Y_world)
      - Flat 5.40 mm board seat at x_img = HOOK_NECK_H (4.80 mm) with small R=0.45 mm inner fillets ->
        drops straight onto the 5.0 mm SKADIS MDF edge with full 5.60 mm rear catch lip & zero wedging!
    """
    r_in = 0.45                           # Subtle inner stress-relief fillet at board pocket corners
    r_nose = HOOK_LIP_T / 2.0             # 2.25 mm rounded downward J-hook nose
    y_back_max = HOOK_BOARD_GAP + HOOK_LIP_T  # 9.90 mm behind board front face
    nose_cx = HOOK_TOTAL_H - r_nose       # 8.15 mm (nose bottom at x_img = 10.40 mm)

    pts = []
    # Start embedded inside back wall just below pocket seat -> R=0.45 inner front corner -> flat seat -> R=0.45 inner rear corner
    pts.append((HOOK_NECK_H + r_in, -embed_d))
    pts.append((HOOK_NECK_H + r_in, 0.0))
    pts += hk.arc_pts(HOOK_NECK_H + r_in, r_in, r_in, -90, -180, 10)
    pts += hk.arc_pts(HOOK_NECK_H + r_in, HOOK_BOARD_GAP - r_in, r_in, -180, -270, 10)

    # Rounded downward J-hook nose (x_img = 8.15 + 2.25 = 10.40 mm)
    pts += hk.arc_pts(nose_cx, HOOK_BOARD_GAP + r_nose, r_nose, -90, 90, 28)

    # Top-back rounded corner (R = 2.20 mm) -> top horizontal edge embedded into back wall
    pts += hk.arc_pts(2.20, y_back_max - 2.20, 2.20, 90, 180, 16)
    pts.append((0.0, -embed_d))

    # Flip y_img -> -y_img so +Y_2d maps to +Y_world (front) and -Y_2d maps to -Y_world (rear behind board)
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


def build_jhook_at(xc: float, z_top: float) -> m3d.Manifold:
    """Build ONE upright integrated SKADIS drop-in J-hook centered at X = xc with top edge at Z = z_top."""
    prof = single_jhook_profile_2d_pts()
    cs = m3d.CrossSection([prof])
    raw = build_symmetric_rounded_extrusion(cs, HOOK_THICK, HOOK_SIDE_BEVEL)
    # Map (x_2d=x_img, y_2d=-y_img, z_ext=X) -> rotate(+90, Y) -> (z_ext, -y_img, -x_img)
    return raw.rotate([0.0, 90.0, 0.0]).translate([
        xc - HOOK_THICK / 2.0,
        0.0,
        z_top,
    ])


def build_tissue_box() -> m3d.Manifold:
    box = build_box_shell()
    for xc in HOOK_XS:
        for z_top in HOOK_Z_TOPS:
            box = box + build_jhook_at(xc, z_top)
    return box


def _build_virtual_skadis_board(board_t: float = 5.05) -> m3d.Manifold:
    """
    Build an exact 3D virtual IKEA SKADIS pegboard (Y in [-board_t, 0.0]) with real 5.0 x 15.0 mm
    stadium slots on the 40.0 mm x 40.0 mm grid aligned to our 4 seated J-hooks!
    When seated (dZ = 0), each hook's pocket roof (Z = z_top - HOOK_NECK_H) rests on the slot's
    rounded bottom edge (with 1.0 mm stadium-corner offset at X = ±2.0 mm -> slot bottom at Z_seat - 1.0).
    """
    board = m3d.Manifold.cube([220.0, board_t, 120.0]).translate([-110.0, -board_t, -20.0])
    # Stadium slot in XZ plane: width = 5.0 mm (R = 2.5 mm), total height = 15.0 mm
    slot_w, slot_h = 5.0, 15.0
    slot_ring = rounded_rect_ring_xy(-slot_w / 2.0, slot_w / 2.0, 0.0, slot_h, slot_w / 2.0 - 0.01, 14)
    slot_cs = m3d.CrossSection([slot_ring])
    # Extrude along Y across the full board thickness: (x, z, y) -> rotate(90, X) -> (x, -y, z)
    slot_man = m3d.Manifold.extrude(slot_cs, board_t + 2.0).translate([0.0, 0.0, -1.0]).rotate([90.0, 0.0, 0.0])
    for xc in HOOK_XS:
        for z_top in HOOK_Z_TOPS:
            # Seat flat hook pocket (z_top - HOOK_NECK_H) cleanly on the 5.0 mm stadium slot bottom
            # (at X = ±1.75 mm of the 4.0 mm bevelled hook, stadium bottom arc is ~0.75 mm above slot_bot)
            z_slot_bot = (z_top - HOOK_NECK_H) - 0.80
            board = board - slot_man.translate([xc, 1.0, z_slot_bot])
    return board


def verify_geometry(tissue_box: m3d.Manifold):
    """
    Verify:
      1. Exact 140.0 x 100.0 x 60.0 mm straight vertical unobstructed inner cavity (0.00 deg tilt)
      2. Strictly 90-deg vertical outer walls at Z = 1 / 15 / 30 / 45 / 60 mm
      3. Full 3D kinematic slide-in + drop-down verification against a real 5.05 mm IKEA SKADIS pegboard
         with 5.0 x 15.0 mm stadium slots at exact 80.0 mm horizontal x 40.0 mm vertical pitch!
    """
    # 1. Verify full-height 140.0 x 100.0 x 60.0 mm clear inner block has ZERO collision!
    eps = 0.02
    r_in = CORNER_R - WALL
    iw = INNER_W / 2.0 - eps
    probe_ring = rounded_rect_ring_xy(-iw, +iw, Y_BACK_IN + eps, Y_FRONT_IN - eps, r_in, 14)
    probe_man = m3d.Manifold.extrude(m3d.CrossSection([probe_ring]), INNER_H - eps).translate([0.0, 0.0, FLOOR_T + eps])
    ov_inner = (tissue_box ^ probe_man).volume()
    print(f"Inner cavity check (140.0 x 100.0 x 60.0 mm straight vertical) -> overlap = {ov_inner:.4f} mm3")
    assert ov_inner < 1e-3, f"Inner cavity obstruction detected: {ov_inner}"

    # 2. Verify verticality of outer shell using native Manifold3D slices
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

    # 3. Full 3D Virtual SKADIS Pegboard Slide-In + Drop-Down Kinematic Verification!
    #    Test against a slightly thick 5.10 mm painted MDF board to guarantee zero real-world binding!
    board = _build_virtual_skadis_board(board_t=5.10)
    # Phase A: Straight horizontal insertion at dZ = +6.2 mm (0 deg tilt!) across dY = 12 -> 0.1 mm
    max_ins_ov = max(
        (tissue_box.translate([0.0, dy, 6.2]) ^ board).volume()
        for dy in [12.0, 9.0, 6.0, 4.0, 2.0, 0.5, 0.1]
    )
    # Phase B: Straight vertical drop-down at dY = 0.10 mm from dZ = +6.2 -> +0.25 mm (seated on slot bottom!)
    max_drop_ov = max(
        (tissue_box.translate([0.0, 0.10, dz]) ^ board).volume()
        for dz in [6.2, 5.0, 3.5, 2.0, 1.0, 0.25]
    )
    print(f"3D SKADIS mount check (5.10 mm board, 4x 5x15 mm slots @ 80x40 mm pitch):")
    print(f"  Straight horizontal slide-in (dZ=+6.2 mm, dY=12..0.1 mm) max overlap = {max_ins_ov:.4f} mm3")
    print(f"  Straight vertical drop-down  (dY=0.10 mm, dZ=6.2..0.25 mm) max overlap = {max_drop_ov:.4f} mm3")
    assert max_ins_ov < 1e-3, f"Horizontal slide-in collision with SKADIS board: {max_ins_ov}"
    assert max_drop_ov < 1e-3, f"Vertical drop-down collision with SKADIS board: {max_drop_ov}"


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
