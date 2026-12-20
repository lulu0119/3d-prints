#!/usr/bin/env python3
"""
Parametric IKEA SKADIS No-Drill Dual-Strip Top Mount (Plan B)
Designed for:
  - 2x Upper Mounts holding 4x 3M Command Large Velcro Strips total (2 side-by-side per mount -> 7 kg rating!)
  - Reuses IKEA SKADIS original 2x upper M4 screws + 2x original bottom 20 mm rubber wall spacers (NO bottom prints needed!)
  - Pure PLA, 100% support-free, zero extra metal hardware!

Exact Dimensional Engineering:
  - 3M Command Large Velcro (17206): 93 x 19-20 mm total = 74 x 19-20 mm adhesive + 19 mm bottom pull tab.
  - Base footprint: 44.0 mm (W) x 76.0 mm (H) -> fits TWO 20x74 mm strips side-by-side with 2.0 mm clean
    center gap & 1.0 mm outer border; bottom 19 mm pull tabs stay 100% exposed below mount.
  - Standoff height: 17.0 mm PLA + ~3.0 mm compressed Command Velcro = 20.0 mm exact match to IKEA's original
    bottom rubber wall spacers -> board hangs dead plumb vertical with full 20 mm hook clearance!
  - Asymmetric boss offset: 24.0 mm from top edge, 52.0 mm from bottom edge -> completely hidden behind
    SKADIS top (~28 mm) and side (~28 mm) margins from the front!
  - Industrial Trilobular 3-Lobe Self-Tapping M4 Bore: Ø3.58 mm inscribed lobes + Ø4.16 mm relief pockets
    + 1.2 mm 45-deg lead-in funnel + 1.6 mm solid closed backing floor (15.4 mm deep bore).

Exports:
  - out/00_test_m4_screw_fit.stl            : ~6.5 g 3-bore calibration block (1-dot 3.50 / 2-dot 3.58 / 3-dot 3.66 mm)
  - out/01_skadis_dual_strip_mount_x1.stl   : Single dual-strip top mount (44 x 76 x 17.0 mm, ~15.1 g)
  - out/02_skadis_dual_strip_pair_x2.stl    : Complete 1-plate pair for 1 SKADIS board (~30.2 g total!)
  - out/skadis_mount_preview.glb            : 3D preview

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/skadis-command-mount/src/build_skadis_mount.py
"""

import os
import math
import numpy as np
import manifold3d as m3d
import trimesh

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (all in mm)
# =============================================================================
# 2x 3M Command Large Velcro side-by-side: 2*(19..20) + 2.0 center gap + 2*1.0 margin = 44.0 mm
BASE_W = 44.0          # Dual-strip width (fits 2x 20 mm Command Large strips side-by-side!)
BASE_H = 76.0          # Fits 74 mm adhesive zone cleanly; 19 mm pull tabs protrude freely below!
BASE_CORNER_R = 4.0    # Smooth rounded outer corners
BASE_T_TOP = 4.4       # Rigid upper flange (distributes peel load evenly across BOTH strips!)
BASE_T_BOT = 3.2       # Slimmed lower tail thickness to save PLA without losing shear rigidity

# IKEA SKADIS Plumb Alignment (matches IKEA's 20.0 mm bottom rubber spacers!)
STANDOFF_H = 17.0      # 17.0 mm PLA + 3.0 mm Command Velcro = 20.0 mm exact match to bottom spacers!
BOSS_Y_FROM_TOP = 24.0 # Hidden behind SKADIS top margin (~27-30 mm); ±22 mm hidden behind side margin (~28 mm)
BOSS_TOP_OD = 15.0     # Flat circular contact pad behind SKADIS 5x15 mm slot

# Trilobular 3-Lobe Self-Tapping M4 Bore (for IKEA original M4 steel shaft, major Ø3.98 / minor Ø3.24 mm)
M4_LOBE_ID = 3.58      # Inscribed circle diameter across 3 biting lobes (tune via 00_test_m4_screw_fit.stl)
M4_VALLEY_OD = 4.16    # Relief pocket diameter between lobes (captures displaced PLA, prevents splitting)
BORE_FLOOR_T = 1.6     # Solid closed backing floor (8 layers @ 0.20mm -> 15.4 mm clear bore depth!)
BORE_LEADIN = 1.2      # 45-deg entry funnel chamfer at top of boss

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")
REFS_DIR = os.path.join(PROJECT_DIR, "refs")


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================
def arc_pts(cx, cy, r, a0_deg, a1_deg, n=16):
    angles = np.linspace(math.radians(a0_deg), math.radians(a1_deg), n)
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]


def rounded_rect_cs(w, h, r, cx=0.0, cy=0.0, n=10) -> m3d.CrossSection:
    r = min(r, 0.49 * min(w, h))
    pts = []
    for ox, oy, a0, a1 in [
        ( w/2 - r,  h/2 - r,   0,  90),
        (-w/2 + r,  h/2 - r,  90, 180),
        (-w/2 + r, -h/2 + r, 180, 270),
        ( w/2 - r, -h/2 + r, 270, 360),
    ]:
        pts.extend(arc_pts(cx + ox, cy + oy, r, a0, a1, n))
    return m3d.CrossSection([pts])


def trilobular_bore_cs(inscribed_d: float, valley_d: float, cx=0.0, cy=0.0, n=96) -> m3d.CrossSection:
    r_min = inscribed_d / 2.0
    r_max = valley_d / 2.0
    r_mid = 0.5 * (r_min + r_max)
    amp = 0.5 * (r_max - r_min)
    angles = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    pts = [(cx + (r_mid - amp * math.cos(3.0 * a)) * math.cos(a),
            cy + (r_mid - amp * math.cos(3.0 * a)) * math.sin(a)) for a in angles]
    return m3d.CrossSection([pts])


def rounded_rect_ring_pts(w, h, r, cx=0.0, cy=0.0, n_per_corner=16):
    """Return exactly 4 * n_per_corner CCW points on a rounded rectangle (constant topology for smooth lofting)."""
    r = min(r, 0.495 * min(w, h))
    pts = []
    for ox, oy, a0, a1 in [
        ( w/2 - r,  h/2 - r,   0.0,  90.0),
        (-w/2 + r,  h/2 - r,  90.0, 180.0),
        (-w/2 + r, -h/2 + r, 180.0, 270.0),
        ( w/2 - r, -h/2 + r, 270.0, 360.0),
    ]:
        angles = np.linspace(math.radians(a0), math.radians(a1), n_per_corner, endpoint=False)
        for a in angles:
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return pts


def build_loft_manifold(rings_xyz: list[np.ndarray]) -> m3d.Manifold:
    """
    Build a watertight, mathematically smooth triangulated loft Manifold from a list of
    CCW 2D rings stacked along +Z. Every ring must have the exact same point count M.
    """
    n_rings = len(rings_xyz)
    M = len(rings_xyz[0])
    verts = []
    for ring in rings_xyz:
        verts.extend(ring)
    # Bottom and top cap centers
    bot_center_idx = len(verts)
    verts.append(np.mean(rings_xyz[0], axis=0))
    top_center_idx = len(verts)
    verts.append(np.mean(rings_xyz[-1], axis=0))

    faces = []
    # Side quads split into 2 CCW triangles
    for i in range(n_rings - 1):
        b0 = i * M
        b1 = (i + 1) * M
        for j in range(M):
            jn = (j + 1) % M
            v00, v01 = b0 + j, b0 + jn
            v10, v11 = b1 + j, b1 + jn
            faces.append([v00, v01, v11])
            faces.append([v00, v11, v10])
    # Bottom cap (normal -Z -> CW from top)
    for j in range(M):
        jn = (j + 1) % M
        faces.append([bot_center_idx, jn, j])
    # Top cap (normal +Z -> CCW from top)
    top_base = (n_rings - 1) * M
    for j in range(M):
        jn = (j + 1) % M
        faces.append([top_center_idx, top_base + j, top_base + jn])

    mesh = m3d.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(faces, dtype=np.uint32),
    )
    return m3d.Manifold(mesh)


def sum_manifolds(items):
    res = items[0]
    for it in items[1:]:
        res = res + it
    return res


def manifold_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    return trimesh.Trimesh(
        vertices=np.array(mesh.vert_properties[:, :3], dtype=np.float64),
        faces=np.array(mesh.tri_verts, dtype=np.int64),
        process=False,
    )


# =============================================================================
# 3. BUILD SCULPTED DUAL-STRIP TOP MOUNT (44 x 76 x 17.0 mm)
# =============================================================================
def build_dual_mount(lobe_id: float = M4_LOBE_ID) -> m3d.Manifold:
    """
    Coordinates:
      - X in [-22.0, +22.0] mm (BASE_W = 44.0 mm -> 2x Command Large strips side-by-side!)
      - Y in [-52.0, +24.0] mm (BASE_H = 76.0 mm; Boss at (0, 0), TOP at +24, BOTTOM at -52)
      - Z in [0.0, +17.0]   mm (Z = 0 dead-flat closed back; Z = 17.0 SKADIS contact face)
    """
    y_top = +BOSS_Y_FROM_TOP                 # +24.0 mm
    y_bot = -(BASE_H - BOSS_Y_FROM_TOP)      # -52.0 mm
    y_mid = 0.5 * (y_top + y_bot)            # -14.0 mm

    base_plan = rounded_rect_cs(BASE_W, BASE_H, BASE_CORNER_R, cx=0.0, cy=y_mid, n=12)

    # 1. Rigid tapered base plate: 4.4 mm across top & boss zone (Y >= -14), tapering smoothly to 3.2 mm at bottom (-52)
    #    with a mathematically smooth R1.1 rounded top perimeter loft!
    r_edge = 1.1
    n_r = 8
    base_rings = []
    # Vertical side wall from Z=0 to Z = BASE_T_TOP - r_edge
    ring_0 = rounded_rect_ring_pts(BASE_W, BASE_H, BASE_CORNER_R, cx=0.0, cy=y_mid, n_per_corner=16)
    base_rings.append(np.array([[x, y, 0.0] for x, y in ring_0], dtype=np.float64))
    for k in range(n_r + 1):
        th = (math.pi / 2.0) * (k / n_r)
        zk = (BASE_T_TOP - r_edge) + r_edge * math.sin(th)
        ins = r_edge * (1.0 - math.cos(th))
        rk = max(0.3, BASE_CORNER_R - ins)
        ring_k = rounded_rect_ring_pts(BASE_W - 2.0 * ins, BASE_H - 2.0 * ins, rk, cx=0.0, cy=y_mid, n_per_corner=16)
        base_rings.append(np.array([[x, y, zk] for x, y in ring_k], dtype=np.float64))
    base_full = build_loft_manifold(base_rings)

    # Gentle weight-saving bottom taper (Y in [-52, -14]: top Z slopes cleanly from 4.4 -> 3.2 mm)
    taper_pts = [
        (y_bot - 2.0, -1.0),
        (y_top + 2.0, -1.0),
        (y_top + 2.0, STANDOFF_H + 2.0),
        (-14.0,       STANDOFF_H + 2.0),
        (-14.0,       BASE_T_TOP),
        (y_bot - 2.0, BASE_T_BOT),
    ]
    # Extrude taper profile (in YZ plane) along X across [-30, +30]
    taper_cs = m3d.CrossSection([taper_pts])
    # Map (x_cs=Y, y_cs=Z, z_ext=X) -> rotate(90, X) -> (Y, -X, Z) -> rotate(90, Z) -> (X, Y, Z)!
    taper_man = m3d.Manifold.extrude(taper_cs, BASE_W + 10.0).translate([0.0, 0.0, -(BASE_W + 10.0)/2.0])
    taper_man = taper_man.rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])
    base_plate = base_full ^ taper_man

    # 2. Wide Sweeping Concave Parabolic Dome + Lateral Stiffening Wings!
    #    True smooth triangulated loft (0 staircase facets!) from Ø15.0 mm top pad (exact Z=17.000 mm)
    #    out across the 44 mm width (X=±21) and upward to the anti-peel top edge (+23) + downward to -36 mm!
    z_start = 2.0
    n_loft = 48
    zs = np.linspace(z_start, STANDOFF_H, n_loft + 1)
    r_top = BOSS_TOP_OD / 2.0  # 7.5 mm
    boss_rings = []

    for z in zs:
        t = (z - z_start) / (STANDOFF_H - z_start)  # 0 at base -> 1 at exact boss top (17.000 mm)
        fx = (1.0 - t) ** 2.65
        fy = (1.0 - t) ** 2.25

        rx = r_top + (BASE_W / 2.0 - 0.8 - r_top) * fx      # 7.5 -> 21.2 mm (spreads load to BOTH strips!)
        y_hi = r_top + (y_top - 0.8 - r_top) * fy           # +7.5 -> +23.2 mm (anti-peel top flange!)
        y_lo = -(r_top + (36.0 - r_top) * (fy ** 1.12))     # -7.5 -> -36.0 mm (compression arch leg!)

        cy_s = 0.5 * (y_hi + y_lo)
        ry_s = 0.5 * (y_hi - y_lo)
        r_cor = min(rx * (0.42 + 0.575 * t), ry_s * 0.995)
        ring_xy = rounded_rect_ring_pts(2.0 * rx, 2.0 * ry_s, r_cor, cx=0.0, cy=cy_s, n_per_corner=20)
        boss_rings.append(np.array([[x, y, z] for x, y in ring_xy], dtype=np.float64))

    # Intersect with extruded base_plan to guarantee crisp outer containment within the 44 x 76 mm footprint
    base_clip = m3d.Manifold.extrude(base_plan, STANDOFF_H + 2.0).translate([0.0, 0.0, -1.0])
    boss_dome = build_loft_manifold(boss_rings) ^ base_clip

    body = base_plate + boss_dome

    # 3. Tiny Centerline Alignment V-Notches on Top & Bottom Edges (helps center left/right 20mm strips!)
    #    Only 1.0 mm deep at the very top/bottom edge (zero loss of adhesive area!)
    notch_tri = m3d.CrossSection([[(-1.0, 0.0), (1.0, 0.0), (0.0, 1.1)]])
    n_bot = m3d.Manifold.extrude(notch_tri, BASE_T_BOT + 2.0).translate([0.0, y_bot - 0.1, -0.5])
    n_top = m3d.Manifold.extrude(notch_tri.rotate(180.0), BASE_T_TOP + 2.0).translate([0.0, y_top + 0.1, -0.5])

    # 4. Subtract Precision 3-Lobe Self-Tapping M4 Bore (Z = BORE_FLOOR_T .. STANDOFF_H) + 45-deg Funnel
    bore_cs = trilobular_bore_cs(lobe_id, M4_VALLEY_OD, cx=0.0, cy=0.0, n=96)
    bore_man = m3d.Manifold.extrude(bore_cs, STANDOFF_H - BORE_FLOOR_T + 1.0).translate([0.0, 0.0, BORE_FLOOR_T])
    r_in = M4_VALLEY_OD / 2.0 - 0.1
    funnel = m3d.Manifold.cylinder(BORE_LEADIN + 0.5, r_in, r_in + BORE_LEADIN + 0.5, 48).translate([0.0, 0.0, STANDOFF_H - BORE_LEADIN])

    return body - bore_man - funnel - n_bot - n_top


def build_m4_test_block() -> m3d.Manifold:
    """
    ~6.5 g calibration block with 3 labeled trilobular M4 bores:
      1 dot = Ø3.50 mm (tight) | 2 dots = Ø3.58 mm (default) | 3 dots = Ø3.66 mm (easy)
    """
    block_cs = rounded_rect_cs(48.0, 16.0, 3.0, cx=0.0, cy=0.0, n=10)
    block = m3d.Manifold.extrude(block_cs, 12.0)

    for x0, d_lobe, n_dots in [(-15.0, 3.50, 1), (0.0, 3.58, 2), (+15.0, 3.66, 3)]:
        b_cs = trilobular_bore_cs(d_lobe, d_lobe + 0.58, cx=x0, cy=0.5, n=96)
        bore = m3d.Manifold.extrude(b_cs, 11.0).translate([0.0, 0.0, 2.0])
        r_in = (d_lobe + 0.58) / 2.0 - 0.1
        funnel = m3d.Manifold.cylinder(1.5, r_in, r_in + 1.5, 48).translate([x0, 0.5, 11.0])
        block = block - bore - funnel
        for k in range(n_dots):
            dx = (k - 0.5 * (n_dots - 1)) * 2.6
            dot = m3d.Manifold.cylinder(1.2, 0.75, 0.75, 16).translate([x0 + dx, -5.8, 11.2])
            block = block - dot
    return block


def estimate_pla_mass_g(tm: trimesh.Trimesh, walls=4, line_w=0.42, top_bot_t=0.8, infill=0.25, rho=1.24):
    vol_mm3 = abs(tm.volume)
    area_mm2 = tm.area
    eff_shell = 0.65 * (walls * line_w) + 0.35 * top_bot_t
    shell_vol = min(vol_mm3, area_mm2 * eff_shell * 0.88)
    core_vol = max(0.0, vol_mm3 - shell_vol)
    return (shell_vol + core_vol * infill) / 1000.0 * rho


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(REFS_DIR, exist_ok=True)

    # Remove old Plan A single-strip STLs so out/ only holds the clean Plan B files
    for old in ["01_skadis_command_large_x1.stl", "02_skadis_command_large_set_x4.stl"]:
        p = os.path.join(OUT_DIR, old)
        if os.path.exists(p):
            os.remove(p)

    mount = build_dual_mount(M4_LOBE_ID)
    test_blk = build_m4_test_block()

    def export_stl(man, name):
        bb = man.bounding_box()
        m_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
        tm = manifold_to_trimesh(m_c)
        assert tm.is_watertight, f"{name} is NOT watertight!"
        path = os.path.join(OUT_DIR, name)
        tm.export(path)
        ext = tm.extents
        m_est = estimate_pla_mass_g(tm, walls=4, infill=0.25)
        m_100 = abs(tm.volume) / 1000.0 * 1.24
        print(f"Exported {name:34s} | {ext[0]:5.1f} x {ext[1]:5.1f} x {ext[2]:4.1f} mm | "
              f"vol={tm.volume/1000:5.2f} cm3 | est(4w/25%)={m_est:4.1f}g (100%={m_100:4.1f}g) | watertight={tm.is_watertight}")
        return tm

    tm_x1 = export_stl(mount, "01_skadis_dual_strip_mount_x1.stl")
    export_stl(test_blk, "00_test_m4_screw_fit.stl")

    # Complete 1-plate pair for 1 IKEA SKADIS board (2x dual-strip top mounts, 10 mm gap)
    pair = mount.translate([-27.0, 0.0, 0.0]) + mount.translate([+27.0, 0.0, 0.0])
    export_stl(pair, "02_skadis_dual_strip_pair_x2.stl")

    # Export GLB preview
    glb = trimesh.Scene()
    t_a = tm_x1.copy(); t_a.apply_translation([-28.0, 0.0, 0.0])
    t_b = tm_x1.copy(); t_b.apply_translation([+28.0, 0.0, 0.0])
    for name, m, col in [("mount_left", t_a, [225, 228, 232, 255]), ("mount_right", t_b, [195, 205, 218, 255])]:
        m.visual.vertex_colors = np.tile(np.array(col, dtype=np.uint8), (len(m.vertices), 1))
        glb.add_geometry(m, node_name=name)
    glb_path = os.path.join(OUT_DIR, "skadis_mount_preview.glb")
    glb.export(glb_path)
    print(f"Exported {glb_path}")
    pair_g = 2 * estimate_pla_mass_g(tm_x1, 4, infill=0.25)
    print(f"\nComplete Plan-B Pair (2 mounts, 4x Command Large strips total): ~{pair_g:.1f} g PLA "
          f"(vs Ref #1503641 4-pack 68 g -> {(pair_g/68 - 1)*100:+.1f}%!)")


if __name__ == "__main__":
    main()
