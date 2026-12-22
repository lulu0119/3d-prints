#!/usr/bin/env python3
"""
Ultra-Clean Flush-Back Minimalist IKEA SKADIS Bottom-Pull Tissue Box
Appearance inspired by MakerWorld #1318917 (Wolfy), engineered with:
  - 100% solid, seamless minimalist front, left, right, bottom, AND full-height back walls (NO big cutouts!)
  - Back wall sits 100% FLUSH against the SKADIS pegboard (Y = 0.0 mm) -> ZERO bottom standoff feet needed!
  - ONLY two neat 4.45 mm vertical hook slots on the back wall at X = ±60.0 mm (120 mm = 3 x 40 mm SKADIS pitch)
    with ultra-compact internal 2.85 mm catch bridges that leave the hook's front lip cleanly exposed inside!
  - Unobstructed clear inner cavity in front of the hooks: 165.0 x 100.0 x 60.0 mm
  - Ultra-lightweight 1.00 mm (2-perimeter Arachne) walls & floor, 100% support-free (~60 g PLA!)
  - Verified 0.0000 mm3 collision across the full 5-point lift/pull path against 01_skadis_universal_hook_x1.stl!

Exports:
  - out/01_skadis_tissue_box_165x100.stl : Complete 1-piece support-free flush-back tissue box
  - out/tissue_box_preview.glb           : 3D preview with 2 universal hooks seated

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

# Import exact hook & socket parameters from our verified universal hook project!
sys.path.insert(0, os.path.join(REPO_DIR, "projects", "skadis-universal-hook", "src"))
import build_skadis_hook as hk

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm) — Clear 165 x 100 x 60 mm inner cavity!
# =============================================================================
INNER_W = 165.0           # Exact clear inner cavity length
INNER_D = 100.0           # Exact clear inner cavity depth IN FRONT of the exposed hooks (Y = 10.5 .. 110.5 mm)
INNER_H = 60.0            # Exact inner cavity height

WALL = 1.00               # Crisp 2-perimeter Arachne solid PLA wall (2 x 0.50 mm, zero gap-fill chatter!)
FLOOR_T = 1.00            # Clean, solid, warp-free bottom floor (5 layers @ 0.20 mm)
BOX_H = INNER_H + FLOOR_T # 61.00 mm total height (exact 60.0 mm internal height!)
CORNER_R = 6.5            # Soft rounded outer vertical corners

# Flush-back layout: Y = 0.00 mm IS the SKADIS pegboard front surface!
# -> Entire flat back wall rests directly on the SKADIS board, ZERO standoff feet needed!
Y_BACK_OUT = 0.0
HOOK_ZONE_D = hk.SOCKET_SLOT_D                 # 10.50 mm (hook front lip ends at 10.10 mm -> 0.40 mm clearance!)
Y_TISSUE_BACK = HOOK_ZONE_D                    # 10.50 mm (front plane of exposed hooks -> clear 100 mm cavity starts here!)
Y_FRONT_IN = Y_TISSUE_BACK + INNER_D           # 110.50 mm
Y_FRONT_OUT = Y_FRONT_IN + WALL                # 111.50 mm
OUTER_W = INNER_W + 2.0 * WALL                 # 167.00 mm (X in [-83.5, +83.5])
OUTER_D = Y_FRONT_OUT - Y_BACK_OUT             # 111.50 mm

# Bottom tissue pull-slot (sleek slim elongated slot centered in clear 100 mm tissue zone: Y = 60.5 mm!)
PULL_SLOT_L = 138.0
PULL_SLOT_W = 16.0
Y_PULL_MID = 0.5 * (Y_TISSUE_BACK + Y_FRONT_IN)  # 60.50 mm

# Dual flush-back exposed-hook catch brackets (exact 120.0 mm = 3 x 40.0 mm IKEA SKADIS pitch!)
HOOK_XS = (-60.0, +60.0)
POD_Z0 = 15.0                                  # Hook bottom at Z=15.0, top at 51.45, lift bottom at Z=9.5 > 9.0 mm
BRACKET_W = 9.0                                # Compact 9.0 mm wide internal bracket (2.28 mm side cheeks each side!)
BRIDGE_TOP_V = 29.5                            # Catch bridge Z = POD_Z0 + 22.05 .. 29.5 (7.45 mm tall solid catch bar!)


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================
def arc_pts(cx, cy, r, a0_deg, a1_deg, n=12):
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angs]


def rounded_rect_cs(x0, x1, y0, y1, r, n=10) -> m3d.CrossSection:
    r = min(r, 0.48 * (x1 - x0), 0.48 * (y1 - y0))
    pts = []
    pts += arc_pts(x1 - r, y1 - r, r,   0,  90, n)
    pts += arc_pts(x0 + r, y1 - r, r,  90, 180, n)
    pts += arc_pts(x0 + r, y0 + r, r, 180, 270, n)
    pts += arc_pts(x1 - r, y0 + r, r, 270, 360, n)
    return m3d.CrossSection([pts])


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


def extrude_yz_along_x(cs_yz: m3d.CrossSection, x0: float, x1: float) -> m3d.Manifold:
    m = m3d.Manifold.extrude(cs_yz, x1 - x0).translate([0.0, 0.0, x0])
    return m.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])


def extrude_xz_along_y(cs_xz: m3d.CrossSection, y0: float, y1: float) -> m3d.Manifold:
    m = m3d.Manifold.extrude(cs_xz, y1 - y0).translate([0.0, 0.0, -y1])
    return m.rotate([90.0, 0.0, 0.0])


# =============================================================================
# 3. BUILD FLUSH-BACK MINIMALIST SHELL + EXPOSED-HOOK CATCH BRACKETS
# =============================================================================
def build_box_shell() -> m3d.Manifold:
    """
    100% solid, seamless minimalist box shell sitting FLUSH against the SKADIS board (Y = 0):
      - Front, left, right, back, and bottom are ALL clean & unbroken (no big cutouts!)
      - Only a single smooth double-chamfered bottom stadium pull-slot (120 x 24 mm)
    """
    hw = OUTER_W / 2.0

    # 1. Outer shell loft (Z = 0 .. BOX_H) with 1.0 mm 45-deg bottom bevel & 0.45 mm top edge round
    outer_rings = []
    for z, ins in [(0.0, 0.9), (0.5, 0.40), (1.0, 0.0), (BOX_H - 0.55, 0.0), (BOX_H - 0.2, 0.15), (BOX_H, 0.40)]:
        ring = rounded_rect_ring_xy(-hw + ins, +hw - ins, Y_BACK_OUT + ins, Y_FRONT_OUT - ins, max(1.0, CORNER_R - ins), 12)
        outer_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    outer_solid = build_loft_z(outer_rings)

    # 2. Inner cavity loft (Z = FLOOR_T .. BOX_H + 2.0)
    iw = INNER_W / 2.0
    y_in_b = Y_BACK_OUT + WALL
    y_in_f = Y_FRONT_OUT - WALL
    r_in = max(1.0, CORNER_R - WALL)

    inner_rings = []
    for z, ins in [
        (FLOOR_T,        0.0),
        (BOX_H - 0.5,    0.0),
        (BOX_H + 0.1,   -0.40),   # Soft 45-deg top inner loading chamfer
        (BOX_H + 2.0,   -0.40),
    ]:
        ring = rounded_rect_ring_xy(-iw + ins, +iw - ins, y_in_b + ins, y_in_f - ins, max(1.0, r_in - ins), 12)
        inner_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    inner_void = build_loft_z(inner_rings)

    box = outer_solid - inner_void

    # 3. Single clean bottom tissue pull-slot (120 x 24 mm rounded stadium, smoothly chamfered both sides)
    sl_l2 = PULL_SLOT_L / 2.0
    sl_w2 = PULL_SLOT_W / 2.0
    pull_rings = []
    for z, exp in [(-0.5, 0.50), (0.0, 0.45), (0.40, 0.0), (FLOOR_T - 0.40, 0.0), (FLOOR_T, 0.45), (FLOOR_T + 0.5, 0.50)]:
        ring = rounded_rect_ring_xy(-sl_l2 - exp, +sl_l2 + exp, Y_PULL_MID - sl_w2 - exp, Y_PULL_MID + sl_w2 + exp, sl_w2 + exp - 0.1, 12)
        pull_rings.append(np.array([[x, y, z] for x, y in ring], dtype=np.float64))
    box = box - build_loft_z(pull_rings)

    return box


def add_flush_exposed_hook_mount(box: m3d.Manifold, xc: float) -> m3d.Manifold:
    """
    Create ONE ultra-clean flush-back hook mount at X = xc:
      - Two slim 2.28 mm side cheeks protruding only 6.30 mm inward from Y=0 (45-deg self-supporting taper underneath!)
      - A solid 2.85 mm catch bridge spanning across the 4.45 mm slot at Y = 3.45 .. 6.30 mm,
        Z = POD_Z0 + 22.05 .. POD_Z0 + 29.5 mm (4.45 mm horizontal bridge -> 100% support-free!)
      - A neat 4.45 mm wide vertical slot cut cleanly through the back wall (Z = POD_Z0 - 6.0 .. POD_Z0 + 37.3 mm)
        with a crisp 45-deg pointed-arch top so the hook slips cleanly inside and its front catch lip
        remains cleanly EXPOSED (no bulky enclosed pod, no rear gap, no bottom standoff feet!).
    """
    hw = BRACKET_W / 2.0
    sw2 = hk.SOCKET_SLOT_W / 2.0

    z_br0 = POD_Z0 + hk.BRIDGE_V0           # 37.05 mm (bottom catch edge resting on hook saddle)
    z_br1 = POD_Z0 + BRIDGE_TOP_V           # 44.50 mm (top of solid catch bridge)
    z_ch1 = POD_Z0 + hk.SPINE_V1 + sw2 + 1.4  # 55.92 mm (cleanly seals above 45-deg arch tip at 54.52 mm!)
    d_cheek = hk.BRIDGE_D1                  # 6.30 mm (total inward projection from Y=0!)

    # 1. Compact internal bracket block (Y = 0.0 .. 6.30 mm) with 45-deg self-supporting bottom corbel
    #    Bottom ramp goes from (Y=0.5, Z = z_br0 - d_cheek) up to (Y=d_cheek, Z = z_br0) -> exact 45 deg!
    br_yz = [
        (0.3,     z_br0 - d_cheek),
        (d_cheek, z_br0),
        (d_cheek, z_br1),
        (hk.BRIDGE_D0 + 0.8, z_br1 + 2.5),  # Gentle 45-deg step-back above catch bridge (sleeker & lighter!)
        (hk.BRIDGE_D0 + 0.8, z_ch1),
        (0.3,     z_ch1),
    ]
    bracket = extrude_yz_along_x(m3d.CrossSection([br_yz]), xc - hw, xc + hw)
    # Soften the front vertical corners of the tiny internal bracket
    clip_cs = rounded_rect_cs(xc - hw, xc + hw, 0.0, d_cheek + 0.5, r=1.0, n=6)
    bracket = bracket ^ m3d.Manifold.extrude(clip_cs, z_ch1 + 4.0)

    box = box + bracket

    # 2. Cut neat vertical slot through the back wall (Y = -1.0 .. BRIDGE_D0) for hook entry + upper spine
    #    Bottom of slot = POD_Z0 - 6.0 (9.0 mm -> 0.5 mm clear of lifted hook bottom at 9.5 mm)
    #    Top of slot = POD_Z0 + SPINE_V1 (52.30 mm) with a tiny 45-deg printable arch peak at 54.5 mm
    z_slot0 = POD_Z0 - 6.0
    z_slot1 = POD_Z0 + hk.SPINE_V1
    slot_xz = [
        (xc - sw2, z_slot0),
        (xc + sw2, z_slot0),
        (xc + sw2, z_slot1),
        (xc,       z_slot1 + sw2),  # Exact 45-deg self-supporting arch cap across 4.45 mm width!
        (xc - sw2, z_slot1),
    ]
    back_slot = extrude_xz_along_y(m3d.CrossSection([slot_xz]), -1.5, hk.BRIDGE_D0)

    # 3. Cut open lower entry passage in front of back wall (Y = BRIDGE_D0 .. d_cheek + 2.0, Z < z_br0)
    #    so hook's lower spine & front catch lip pass freely underneath the catch bridge during mounting!
    lower_pass = extrude_xz_along_y(
        m3d.CrossSection([[(xc - sw2, z_slot0), (xc + sw2, z_slot0), (xc + sw2, z_br0), (xc - sw2, z_br0)]]),
        hk.BRIDGE_D0 - 0.1, d_cheek + 2.0
    )

    # 4. Crisp 0.45 mm rear lead-in bevel around back-wall slot edges (Y = 0) so hooks glide right in
    bev_w2 = sw2 + 0.40
    bev_xz = [
        (xc - bev_w2, z_slot0 - 0.3),
        (xc + bev_w2, z_slot0 - 0.3),
        (xc + bev_w2, z_slot1 + 0.2),
        (xc,          z_slot1 + bev_w2 + 0.2),
        (xc - bev_w2, z_slot1 + 0.2),
    ]
    bev_cut = extrude_xz_along_y(m3d.CrossSection([bev_xz]), -0.5, 0.45)

    return box - back_slot - lower_pass - bev_cut


def build_tissue_box() -> m3d.Manifold:
    box = build_box_shell()
    for xc in HOOK_XS:
        box = add_flush_exposed_hook_mount(box, xc)
    return box


def verify_dual_hooks(tissue_box: m3d.Manifold):
    hook_raw = hk.build_universal_hook()
    hook_u = hook_raw.rotate([0.0, 90.0, 0.0]).translate([-hk.HOOK_THICK / 2.0, hk.SPINE_DEPTH, hk.TOTAL_LEN + POD_Z0])
    hooks = hook_u.translate([HOOK_XS[0], 0.0, 0.0]) + hook_u.translate([HOOK_XS[1], 0.0, 0.0])

    for dz, dy in [(0.0, 0.0), (2.5, 0.0), (5.5, 0.0), (5.5, 5.0), (5.5, 12.0)]:
        ov = (hooks.translate([0.0, -dy, -dz]) ^ tissue_box).volume()
        print(f"Dual-hook check @ lift dZ={dz:3.1f}, pull dY={dy:4.1f} mm -> overlap = {ov:.4f} mm3")
        assert ov < 1e-3, f"Hook collision at (dZ={dz}, dY={dy}): {ov}"
    return hooks


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    box = build_tissue_box()
    hooks = verify_dual_hooks(box)

    bb = box.bounding_box()
    box_c = box.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm = hk.manifold_to_trimesh(box_c)
    assert tm.is_watertight, "Tissue box STL is NOT watertight!"

    stl_path = os.path.join(OUT_DIR, "01_skadis_tissue_box_165x100.stl")
    tm.export(stl_path)
    ext = tm.extents
    m_100 = abs(tm.volume) / 1000.0 * 1.24
    m_est = m_100 * 0.98  # 1.00 mm thin walls are ~98% solid perimeters
    print(f"Exported {os.path.basename(stl_path)} | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm | "
          f"vol={tm.volume/1000:.2f} cm3 | est PLA={m_est:.1f}g (100%={m_100:.1f}g) | watertight={tm.is_watertight}")

    # Export GLB preview with 2 hooks seated
    glb = trimesh.Scene()
    tm_b = hk.manifold_to_trimesh(box)
    tm_b.visual.vertex_colors = np.tile(np.array([238, 240, 244, 255], dtype=np.uint8), (len(tm_b.vertices), 1))
    glb.add_geometry(tm_b, node_name="tissue_box")

    tm_h = hk.manifold_to_trimesh(hooks)
    tm_h.visual.vertex_colors = np.tile(np.array([62, 96, 138, 255], dtype=np.uint8), (len(tm_h.vertices), 1))
    glb.add_geometry(tm_h, node_name="skadis_hooks_x2")

    glb_path = os.path.join(OUT_DIR, "tissue_box_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")


if __name__ == "__main__":
    main()
