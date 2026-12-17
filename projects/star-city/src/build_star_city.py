#!/usr/bin/env python3
"""
Parametric 3D-Printable "STAR CITY" Brutalist Lamp (2-Layer Modular Assembly Edition)
Target Printer: Bambu Lab X2D (Single-nozzle build volume 256 x 256 x 260 mm)

3 Independent Printable Parts (2 core structural layers + 1 optional vertical rocket):
  1. 01_base_housing.stl    — Layer 1 (Matte Charcoal PLA):
       * Outer Ø248.0 mm x 31.5 mm tall circular high wall + 2.4 mm solid floor
       * Two parallel 10.6 mm LED strip guide lanes directly underneath STAR • CITY (Y = +/- 5.6 mm)
       * 9.6 mm internal light & wiring cavity (Z = 2.4 .. 12.0 mm)
       * Support-free rear USB power cable exit channel at 12 o'clock (Y = +124 mm, Z = 2.4 .. 8.4 mm)
         + internal wire routing guide posts below the city base
       * 4.0 mm wide internal support ledge at Z = 12.0 mm + 12 o'clock anti-rotation alignment key
  2. 02_city_top.stl        — Layer 2 (Matte Charcoal PLA):
       * Flat-bottom Ø233.2 mm city disc sitting directly on Layer 1's Z = 12.0 mm ledge
         (0.20 mm radial assembly clearance, keyed at 12 o'clock over the 2 LED strips)
       * Solid 3.0 mm opaque road plate (ZERO thin-floor cuts, ZERO thin-wall membrane)
       * Outer sweeping ring boulevard seamlessly connected into both horizontal central boulevards
       * All buildings across all 3 concentric radial rings (including top 12 o'clock!) strictly
         oriented radially toward the circle center (0, 0), with high-density pierced windows
       * High-output enlarged side portals & windows on STAR • CITY + Ø10.0 mm Launch Silo
       * Low, quiet flanking buildings left of 'S' and right of 'Y'
  3. 03_vertical_rocket.stl — Optional Plug-in Centerpiece (Matte Charcoal or Translucent PLA):
       * Strictly vertical 9.6 x 9.6 x 34.5 mm scaled rocket + 8-flute exhaust plume dropping into Ø10 mm Silo

All parts exported flat on Z = 0.0 mm, coaxial at (0, 0), for support-free Bambu Lab X2D printing.
"""

import os
import math
import json
import base64
import numpy as np
import manifold3d as m3d
import trimesh

# =============================================================================
# 1. GLOBAL PARAMETRIC DIMENSIONS & ASSEMBLY STACK (all in mm)
# =============================================================================
OUTER_D = 248.0              # Layer 1 outer diameter (fits X2D 256 x 256 mm plate with 4mm margin)
R_OUTER = OUTER_D / 2.0      # 124.0 mm
RIM_WIDTH = 7.2              # Layer 1 outer circular wall thickness
R_INNER_RIM = R_OUTER - RIM_WIDTH  # 116.8 mm

# Assembly fit tolerance (per repo README: 0.15 ~ 0.20 mm on Bambu Lab X2D)
FIT_GAP = 0.20
R_DISC = R_INNER_RIM - FIT_GAP     # 116.6 mm -> Ø233.2 mm for Layer 2 city disc
R_LEDGE_IN = R_INNER_RIM - 4.0     # 112.8 mm (4.0 mm wide circular support shelf inside Layer 1)

# Vertical Z-Stack (in assembled coordinates — 2-layer direct LED lighting, no diffuser plate):
BASE_FLOOR_T = 2.4           # Layer 1 solid floor (Z = 0.0 .. 2.4 mm)
CAVITY_H = 9.6               # Light & wiring cavity height (Z = 2.4 .. 12.0 mm)
Z_LEDGE = BASE_FLOOR_T + CAVITY_H  # 12.0 mm (top of internal shelf; underside of Layer 2 city disc)
Z_CITY_BOT = Z_LEDGE         # 12.0 mm (city disc rests directly on the Z = 12.0 mm circular ledge!)
WALL_ABOVE_CITY = 19.5       # Outer high wall rises 19.5 mm above city bottom plane
RIM_TOTAL_H = Z_CITY_BOT + WALL_ABOVE_CITY  # 31.5 mm total height of Layer 1 outer wall
RIM_CHAMFER = 1.1            # Clean outer top bevel on Layer 1 high wall

# Anti-rotation alignment key at 12 o'clock (X = 0, Y = +R_INNER_RIM)
KEY_W = 3.2                  # Key width on Layer 1 inner wall
KEY_DEPTH = 1.6              # Key radial protrusion inward
NOTCH_W = KEY_W + 0.40       # 3.6 mm mating notch on Layer 2 city disc (0.20 mm/side clearance)
NOTCH_DEPTH = KEY_DEPTH + 0.25

# Power cable exit channel at 12 o'clock rear (between Layer 1 floor & Layer 2 city disc)
WIRE_EXIT_W = 5.6            # Fits standard 3.5-4.5 mm USB power cable cleanly
WIRE_EXIT_H = 5.4            # Z = 2.4 .. 8.4 mm (well below Z_LEDGE = 12.0 mm)

# Layer 2 City parameters (measured locally from Layer 2 bottom Z_local = 0.0)
BASE_T = 3.0                 # Solid opaque road/ground plate of Layer 2
CURB_H = 0.65                # Raised sidewalk plinth elevation
OPAQUE_WALL_T = 1.50         # Sturdy building concrete wall thickness (4 perimeters, rock-solid pillars!)
LETTER_WALL_T = 1.25         # Leaner letter wall -> 2.9 mm wide internal light shaft
ROOF_OPAQUE_T = 2.20         # Solid 11-layer opaque roof thickness (clean flat bridging, zero light bleed)

# Central Launch Silo (0, 0)
SILO_R_OUT = 8.2             # OD 16.4 mm
SILO_R_IN = 5.0              # ID 10.0 mm wide open glowing shaft
SILO_H = 18.2

# STAR CITY Monumental Letter-Buildings
LETTER_H = 19.6
LETTER_Y_SPAN = 22.0
STROKE = 5.4

CITY_SEED = 1969


# =============================================================================
# 2. MANIFOLD3D PRIMITIVE HELPERS
# =============================================================================
def box(x0, y0, z0, x1, y1, z1):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if dx <= 1e-4 or dy <= 1e-4 or dz <= 1e-4:
        return None
    return m3d.Manifold.cube([dx, dy, dz], False).translate([x0, y0, z0])


def box_centered(cx, cy, z0, w, d, h, angle_deg=0.0):
    if w <= 1e-4 or d <= 1e-4 or h <= 1e-4:
        return None
    m = m3d.Manifold.cube([w, d, h], True).translate([0.0, 0.0, z0 + h / 2.0])
    if abs(angle_deg) > 1e-5:
        m = m.rotate([0.0, 0.0, angle_deg])
    return m.translate([cx, cy, 0.0])


def rect_frustum_z(cx, cy, z0, z1, w0, d0, w1, d1, angle_deg=0.0):
    """Self-supporting tapered rectangular cavity transition (corbelled vault, <=40 deg overhang)."""
    if (z1 - z0) <= 1e-4 or w0 <= 1e-4 or d0 <= 1e-4 or w1 <= 1e-4 or d1 <= 1e-4:
        return None
    hw0, hd0 = w0 / 2.0, d0 / 2.0
    hw1, hd1 = w1 / 2.0, d1 / 2.0
    verts = np.array([
        [-hw0, -hd0, z0], [hw0, -hd0, z0], [hw0, hd0, z0], [-hw0, hd0, z0],
        [-hw1, -hd1, z1], [hw1, -hd1, z1], [hw1, hd1, z1], [-hw1, hd1, z1],
    ], dtype=np.float32)
    tris = np.array([
        [0, 3, 2], [0, 2, 1],
        [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6],
        [3, 0, 4], [3, 4, 7],
    ], dtype=np.uint32)
    m = m3d.Manifold(m3d.Mesh(vert_properties=verts, tri_verts=tris))
    if abs(angle_deg) > 1e-5:
        m = m.rotate([0.0, 0.0, angle_deg])
    return m.translate([cx, cy, 0.0])


def cyl_z(cx, cy, z0, z1, r, segs=64):
    h = z1 - z0
    if h <= 1e-4 or r <= 1e-4:
        return None
    return m3d.Manifold.cylinder(h, r, r, segs, False).translate([cx, cy, z0])


def frustum_z(cx, cy, z0, z1, r_bot, r_top, segs=64):
    h = z1 - z0
    if h <= 1e-4:
        return None
    return m3d.Manifold.cylinder(h, r_bot, r_top, segs, False).translate([cx, cy, z0])


def ring_z(cx, cy, z0, z1, r_in, r_out, segs=96):
    return cyl_z(cx, cy, z0, z1, r_out, segs) - cyl_z(cx, cy, z0 - 0.5, z1 + 0.5, r_in, segs)


def cs_poly(pts):
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        pts = list(reversed(pts))
    return m3d.CrossSection([pts])


def cs_rect(x0, y0, x1, y1):
    return m3d.CrossSection([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])


def extrude_cs(cs: m3d.CrossSection, z0: float, z1: float):
    if cs.is_empty() or (z1 - z0) <= 1e-4:
        return None
    return m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def prism_from_y_profile(yz_pts, x0, x1):
    dx = x1 - x0
    if dx <= 1e-4:
        return None
    cs = cs_poly(yz_pts)
    m = m3d.Manifold.extrude(cs, dx)
    return m.rotate([0.0, 0.0, 90.0]).rotate([0.0, 90.0, 0.0]).translate([x0, 0.0, 0.0])


def prism_from_x_profile(xz_pts, y0, y1):
    """Extrude a 2D polygon in (X, Z) along Y from y0 to y1."""
    dy = y1 - y0
    if dy <= 1e-4:
        return None
    cs = cs_poly(xz_pts)
    m = m3d.Manifold.extrude(cs, dy)
    # Local (u=X, v=Z, w=extrude) -> rotate X -90 maps (u, v, w) -> (u, w, -v); rotate X +90 maps -> (u, -w, v)
    return m.rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])


def batch_add(items):
    valid = [x for x in items if x is not None]
    if not valid:
        return None
    return m3d.Manifold.batch_boolean(valid, m3d.OpType.Add)


def to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    verts = np.array(mesh.vert_properties, dtype=np.float64)[:, :3]
    faces = np.array(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def rect_corners(cx, cy, w, d, angle_deg):
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hd = w / 2.0, d / 2.0
    return [
        (cx + sx * hw * ca - sy * hd * sa, cy + sx * hw * sa + sy * hd * ca)
        for sx in (-1.0, 1.0)
        for sy in (-1.0, 1.0)
    ]


# =============================================================================
# 3. LAYER 1: BASE HOUSING + OUTER HIGH WALL + LED STRIP LANES + POWER WIRE EXIT
# =============================================================================
def build_layer1_base_housing():
    """
    Part 1 (Matte Charcoal PLA):
      - Solid 2.4 mm floor + full-height Ø248.0 x 31.5 mm smooth outer circular wall
      - 4.0 mm wide internal support ledge at Z = 12.0 mm supporting Layer 2 city disc
      - Two parallel 10.6 mm LED strip alignment rails directly under STAR • CITY (Y = +/- 5.6 mm)
      - Power cable routing guide ribs + support-free arched USB cable exit slot at 12 o'clock rear
        (Z = 2.4 .. 8.4 mm, strictly in the wiring cavity below Layer 2!)
      - 12 o'clock anti-rotation alignment key (Z = 12.0 .. 15.5 mm) so Layer 2 locks in alignment
    """
    adds = []
    cuts = []

    # 1. Solid circular floor (Z = 0.0 .. BASE_FLOOR_T = 2.4 mm)
    adds.append(cyl_z(0.0, 0.0, 0.0, BASE_FLOOR_T, R_OUTER, segs=128))

    # 2. Outer monolithic circular high wall (r = 116.8 .. 124.0 mm, Z = 0.0 .. RIM_TOTAL_H = 31.5 mm)
    adds.append(ring_z(0.0, 0.0, 0.0, RIM_TOTAL_H - RIM_CHAMFER, R_INNER_RIM, R_OUTER, segs=128))
    outer_top = frustum_z(0.0, 0.0, RIM_TOTAL_H - RIM_CHAMFER, RIM_TOTAL_H, R_OUTER, R_OUTER - RIM_CHAMFER, segs=128)
    inner_top = frustum_z(0.0, 0.0, RIM_TOTAL_H - RIM_CHAMFER - 0.2, RIM_TOTAL_H + 0.2, R_INNER_RIM, R_INNER_RIM + RIM_CHAMFER * 0.4, segs=128)
    adds.append(outer_top - inner_top)

    # 3. Internal circular support ledge for Layer 2 city disc (r = 112.8 .. 117.0, Z = 0 .. 12.0 mm)
    adds.append(ring_z(0.0, 0.0, 0.0, Z_LEDGE, R_LEDGE_IN, R_INNER_RIM + 0.4, segs=128))

    # 4. Two parallel LED strip mounting rails directly underneath STAR • CITY!
    #    Two 10.6 mm wide flat mounting lanes centered at Y = -5.6 mm and Y = +5.6 mm, X in [-92, +82] mm
    #    (fits standard 8mm or 10mm 5V COB/SMD LED strips cleanly!)
    for ry in (-11.4, -0.5, 0.5, 11.4):
        adds.append(box(-92.0, ry - 0.45, BASE_FLOOR_T - 0.1, 82.0, ry + 0.45, BASE_FLOOR_T + 1.0))
    # End-stop rib at West end of LED lanes (X = -92.5 mm)
    adds.append(box(-93.2, -11.8, BASE_FLOOR_T - 0.1, -92.0, 11.8, BASE_FLOOR_T + 1.0))

    # 5. Internal wire-routing guide channel & tie-down ribs (from East end of LED strips to 12 o'clock rear exit!)
    #    Cleanly guides the power cable along the floor below Z = 12.0 mm without touching Layer 2!
    for wx, wy, ang in [(66.0, 46.0, -35.0), (38.0, 82.0, -52.0), (14.0, 102.0, -70.0)]:
        # Pair of low cable guide posts (gap 6.0 mm between posts for wire)
        for off in (-4.2, 4.2):
            rad = math.radians(ang)
            px = wx + off * math.cos(rad)
            py = wy + off * math.sin(rad)
            adds.append(box_centered(px, py, BASE_FLOOR_T - 0.1, 1.8, 5.0, 3.8, ang))

    # 6. 12 o'clock anti-rotation alignment key (Z = 12.0 .. 15.5 mm, strictly above wire tunnel!)
    #    Locks Layer 2 (city) cleanly so STAR • CITY aligns straight over the 2 LED strips!
    adds.append(box(-KEY_W / 2.0, R_INNER_RIM - KEY_DEPTH, Z_LEDGE - 0.2,
                     KEY_W / 2.0, R_INNER_RIM + 0.6, Z_CITY_BOT + 3.5))

    # 7. Support-free 45-degree-roofed USB power cable exit tunnel at 12 o'clock rear (X = 0, Y = +111..126 mm)!
    #    Carved through both the internal ledge & outer high wall at Z = 2.4 .. 8.4 mm (well below Z_LEDGE = 12.0 mm!)
    hw = WIRE_EXIT_W / 2.0  # 2.8 mm
    z_b = BASE_FLOOR_T      # 2.4 mm
    z_m = z_b + 3.2         # 5.6 mm
    z_t = z_m + hw          # 8.4 mm (45-deg pitched roof -> 100% support-free bridging!)
    wire_tunnel = prism_from_x_profile(
        [(-hw, z_b), (hw, z_b), (hw, z_m), (0.0, z_t), (-hw, z_m)],
        R_LEDGE_IN - 2.0,
        R_OUTER + 2.0,
    )
    cuts.append(wire_tunnel)
    # Wider inner wire relief notch through the internal ledge (so wire bends smoothly without kinking)
    cuts.append(box(-5.5, R_LEDGE_IN - 2.0, BASE_FLOOR_T, 5.5, R_INNER_RIM - 0.4, Z_LEDGE - 2.0))

    solid = batch_add(adds)
    hollow = batch_add(cuts)
    return (solid - hollow) ^ cyl_z(0.0, 0.0, 0.0, RIM_TOTAL_H + 1.0, R_OUTER + 1.0, segs=128)


# =============================================================================
# 4. CLEAN SOVIET BRUTALIST MODULAR BUILDING ENGINE (FOR LAYER 2 CITY)
# =============================================================================
def pierce_sheer_windows(
    cuts, cx, cy, angle_deg, w, d, z_start, z_cav_top, lit_sides, rng,
    base_slots=True, window_density=0.85
):
    cav_w = w - 2.0 * OPAQUE_WALL_T
    cav_d = d - 2.0 * OPAQUE_WALL_T
    if cav_w < 1.4 or cav_d < 1.4 or z_cav_top < z_start + 2.2:
        return

    # Enlarged street-level base portals (Z = 3.0 .. 6.0 mm, 3.0 mm tall!)
    z_slot_b = BASE_T
    z_slot_h = 3.0

    # Enlarged upper pierced brutalist windows (2.0 mm tall, generous pitch!)
    tiers = []
    zc = z_start + (4.2 if base_slots else 1.2)
    while zc + 2.0 <= z_cav_top - 0.8:
        tiers.append((zc, zc + 2.0))
        zc += 3.7

    pierce_d = OPAQUE_WALL_T + 1.8

    for side in lit_sides:
        if side in (-1, 1):
            usable = cav_w - 0.35
            if usable < 1.2:
                continue
            n_bays = max(1, int(usable // 3.3))
            pitch = usable / n_bays
            win_w = min(1.65, max(1.20, pitch * 0.52))
            slot_w = min(2.05, max(1.30, pitch * 0.58))
            y_mid = side * (d / 2.0 - OPAQUE_WALL_T / 2.0)

            if base_slots and z_cav_top >= z_start + 2.6:
                for bi in range(n_bays):
                    bx = -usable / 2.0 + (bi + 0.5) * pitch
                    cuts.append(box_centered(bx, y_mid, z_slot_b, slot_w, pierce_d, z_slot_h, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))

            for zb, zt in tiers:
                for bi in range(n_bays):
                    if rng.random() > window_density:
                        continue
                    bx = -usable / 2.0 + (bi + 0.5) * pitch
                    cuts.append(box_centered(bx, y_mid, zb, win_w, pierce_d, zt - zb, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))

        elif side in (-2, 2):
            s_sign = 1.0 if side == 2 else -1.0
            usable = cav_d - 0.35
            if usable < 1.2:
                continue
            n_bays = max(1, int(usable // 3.3))
            pitch = usable / n_bays
            win_w = min(1.65, max(1.20, pitch * 0.52))
            slot_w = min(2.05, max(1.30, pitch * 0.58))
            x_mid = s_sign * (w / 2.0 - OPAQUE_WALL_T / 2.0)

            if base_slots and z_cav_top >= z_start + 2.6:
                for bi in range(n_bays):
                    by = -usable / 2.0 + (bi + 0.5) * pitch
                    cuts.append(box_centered(x_mid, by, z_slot_b, pierce_d, slot_w, z_slot_h, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))

            for zb, zt in tiers:
                for bi in range(n_bays):
                    if rng.random() > window_density:
                        continue
                    by = -usable / 2.0 + (bi + 0.5) * pitch
                    cuts.append(box_centered(x_mid, by, zb, pierce_d, win_w, zt - zb, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))


def add_clean_rooftop_massing(adds, cx, cy, z_roof, w, d, angle_deg, rng):
    if w < 3.4 or d < 3.4:
        return
    style = int(rng.integers(0, 4))
    parts = []
    if style == 0:
        if d >= w:
            parts.append(box_centered(0.0, 0.0, z_roof - 0.2, w * 0.44, d * 0.78, rng.uniform(1.1, 2.1), 0.0))
            parts.append(box_centered(0.0, d * 0.16, z_roof + 0.8, w * 0.64, d * 0.24, rng.uniform(0.9, 1.5), 0.0))
        else:
            parts.append(box_centered(0.0, 0.0, z_roof - 0.2, w * 0.78, d * 0.44, rng.uniform(1.1, 2.1), 0.0))
            parts.append(box_centered(w * 0.16, 0.0, z_roof + 0.8, w * 0.24, d * 0.64, rng.uniform(0.9, 1.5), 0.0))
    elif style == 1:
        if d >= w * 1.35:
            for frac in (-0.28, 0.0, 0.28):
                bh = rng.uniform(0.9, 2.5)
                parts.append(box_centered(0.0, frac * d, z_roof - 0.2, w * 0.88, d * 0.26, bh + 0.2, 0.0))
        else:
            parts.append(box_centered(0.0, 0.0, z_roof - 0.2, w * 0.64, d * 0.62, rng.uniform(1.3, 2.5), 0.0))
    elif style == 2:
        parts.append(box_centered(w * 0.14, d * 0.18, z_roof - 0.2, w * 0.46, d * 0.34, rng.uniform(1.5, 2.8), 0.0))
        parts.append(box_centered(-w * 0.18, -d * 0.20, z_roof - 0.2, w * 0.30, d * 0.22, rng.uniform(0.9, 1.6), 0.0))
    else:
        rim = 0.78
        for sx in (-1.0, 1.0):
            parts.append(box_centered(sx * (w / 2.0 - rim / 2.0), 0.0, z_roof - 0.1, rim, d, 0.78, 0.0))
        for sy in (-1.0, 1.0):
            parts.append(box_centered(0.0, sy * (d / 2.0 - rim / 2.0), z_roof - 0.1, w, rim, 0.78, 0.0))
        parts.append(box_centered(0.0, 0.0, z_roof - 0.2, w * 0.40, d * 0.36, rng.uniform(1.3, 2.2), 0.0))

    for p in parts:
        if p is not None:
            adds.append(p.rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))


def mod_brutalist_slab(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, podium=True, base_slots=True, window_density=0.85, win_rng=None):
    z_curb = BASE_T + CURB_H
    if podium:
        adds.append(box_centered(cx, cy, 0.0, w + 1.0, d + 1.0, z_curb, angle_deg))
    adds.append(box_centered(cx, cy, 0.0, w, d, h, angle_deg))

    if d >= 14.0 and rng.random() < 0.70:
        rad = math.radians(angle_deg)
        end_sgn = rng.choice([-1.0, 1.0])
        sub_w = w * 0.92
        sub_d = d * 0.36
        sub_h = h + rng.uniform(1.8, 3.8)
        dy_l = end_sgn * (d - sub_d) * 0.44
        sx, sy = cx - dy_l * math.sin(rad), cy + dy_l * math.cos(rad)
        adds.append(box_centered(sx, sy, h - 0.4, sub_w, sub_d, sub_h - h + 0.4, angle_deg))
        add_clean_rooftop_massing(adds, sx, sy, sub_h, sub_w, sub_d, angle_deg, rng)
    else:
        add_clean_rooftop_massing(adds, cx, cy, h, w, d, angle_deg, rng)

    # Keep small rooftop sub-steps solid so the main slab ceiling is a single clean straight bridge
    if lit:
        w_rng = rng if win_rng is None else win_rng
        cw, cd = w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
        z_cav = h - ROOF_OPAQUE_T
        if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.4:
            cuts.append(box_centered(cx, cy, -0.5, cw, cd, z_cav + 0.5, angle_deg))
            pierce_sheer_windows(cuts, cx, cy, angle_deg, w, d, z_curb, z_cav, lit_sides, w_rng, base_slots=base_slots, window_density=window_density)


def mod_stepped_tower(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, win_rng=None):
    z_curb = BASE_T + CURB_H
    adds.append(box_centered(cx, cy, 0.0, w + 1.1, d + 1.1, z_curb, angle_deg))

    h1 = max(z_curb + 4.9, h * 0.52)
    h2 = min(h, max(h1 + 3.2, h * 0.82))
    h3 = h
    adds.append(box_centered(cx, cy, 0.0, w, d, h1, angle_deg))
    w2, d2 = max(4.6, w * 0.80), max(4.6, d * 0.78)
    if h2 > h1 + 0.4:
        adds.append(box_centered(cx, cy, h1 - 0.4, w2, d2, h2 - h1 + 0.4, angle_deg))
    w3, d3 = max(3.6, w * 0.58), max(3.6, d * 0.54)
    if h3 > h2 + 0.4:
        adds.append(box_centered(cx, cy, h2 - 0.4, w3, d3, h3 - h2 + 0.4, angle_deg))
        add_clean_rooftop_massing(adds, cx, cy, h3, w3, d3, angle_deg, rng)
    else:
        add_clean_rooftop_massing(adds, cx, cy, h2, w2, d2, angle_deg, rng)

    # Support-free hollowing: Tier 1 tapers smoothly at <=39 deg (internal corbelled vault)
    # into Tier 2 (ZERO floating mid-air rings!), while the small Tier 3 crown stays solid.
    if lit:
        w_rng = rng if win_rng is None else win_rng
        cw1, cd1 = w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
        cw2, cd2 = w2 - 2.0 * OPAQUE_WALL_T, d2 - 2.0 * OPAQUE_WALL_T
        z1_top = h1 - ROOF_OPAQUE_T
        z2_top = h2 - ROOF_OPAQUE_T
        if cw1 >= 2.2 and cd1 >= 2.2 and z1_top >= z_curb + 2.4:
            dx = max(0.0, (cw1 - cw2) / 2.0)
            dy = max(0.0, (cd1 - cd2) / 2.0)
            max_step = max(dx, dy)
            taper_h = 1.25 * max_step
            overhang_out = max(0.0, (w - w2) / 2.0 - OPAQUE_WALL_T, (d - d2) / 2.0 - OPAQUE_WALL_T)
            z_corb_bot = z1_top - overhang_out * 1.25
            z_corb_top = z_corb_bot + taper_h
            can_step2 = (cw2 >= 2.2 and cd2 >= 2.2 and h2 >= h1 + 1.2
                         and z_corb_bot >= z_curb + 2.0 and z2_top >= z_corb_top + 0.2)
            if can_step2:
                cuts.append(box_centered(cx, cy, -0.5, cw1, cd1, z_corb_bot + 0.55, angle_deg))
                cuts.append(rect_frustum_z(cx, cy, z_corb_bot, z_corb_top, cw1, cd1, cw2, cd2, angle_deg))
                cuts.append(box_centered(cx, cy, z_corb_top - 0.05, cw2, cd2, z2_top - z_corb_top + 0.05, angle_deg))
                pierce_sheer_windows(cuts, cx, cy, angle_deg, w, d, z_curb, z1_top, lit_sides, w_rng, base_slots=True, window_density=0.88)
                pierce_sheer_windows(cuts, cx, cy, angle_deg, w2, d2, h1 + 0.3, z2_top, lit_sides, w_rng, base_slots=False, window_density=0.82)
            else:
                cuts.append(box_centered(cx, cy, -0.5, cw1, cd1, z1_top + 0.5, angle_deg))
                pierce_sheer_windows(cuts, cx, cy, angle_deg, w, d, z_curb, z1_top, lit_sides, w_rng, base_slots=True, window_density=0.88)


def mod_terraced_radial(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, win_rng=None):
    z_curb = BASE_T + CURB_H
    adds.append(box_centered(cx, cy, 0.0, w + 1.0, d + 1.0, z_curb, angle_deg))

    t1_h = max(z_curb + 4.9, h * 0.56)
    t2_h = min(h, max(t1_h + 3.0, h * 0.80))
    t3_h = h
    adds.append(box_centered(cx, cy, 0.0, w, d, t1_h, angle_deg))

    rad = math.radians(angle_deg)
    def shift_y(dy_l):
        return (cx - dy_l * math.sin(rad), cy + dy_l * math.cos(rad))

    w2 = w * 0.94
    d2 = d * 0.68
    dy2 = (d - d2) * 0.46
    c2x, c2y = shift_y(dy2)
    adds.append(box_centered(c2x, c2y, t1_h - 0.4, w2, d2, t2_h - t1_h + 0.4, angle_deg))

    d3 = d * 0.38
    c3x, c3y = shift_y((d - d3) * 0.46)
    if t3_h > t2_h + 0.4:
        adds.append(box_centered(c3x, c3y, t2_h - 0.4, w * 0.86, d3, t3_h - t2_h + 0.4, angle_deg))
        add_clean_rooftop_massing(adds, c3x, c3y, t3_h, w * 0.86, d3, angle_deg, rng)
    else:
        add_clean_rooftop_massing(adds, c2x, c2y, t2_h, w2, d2, angle_deg, rng)

    # Support-free dual-shaft hollowing:
    #   - Back Cavity goes straight up from Z=-0.5 to t2_h - ROOF_OPAQUE_T inside Tier 2 (zero overhang!)
    #   - Front Cavity goes straight up from Z=-0.5 to t1_h - ROOF_OPAQUE_T under Tier 1 terrace,
    #     separated by a full 1.50 mm load-bearing wall directly under Tier 2's front facade!
    #   - Small Tier 3 top penthouse stays solid.
    if lit:
        w_rng = rng if win_rng is None else win_rng
        z1_top = t1_h - ROOF_OPAQUE_T
        z2_top = t2_h - ROOF_OPAQUE_T
        cw2, cd2 = w2 - 2.0 * OPAQUE_WALL_T, d2 - 2.0 * OPAQUE_WALL_T
        if cw2 >= 2.2 and cd2 >= 2.2 and z2_top >= z_curb + 2.4:
            cuts.append(box_centered(c2x, c2y, -0.5, cw2, cd2, z2_top + 0.5, angle_deg))
            pierce_sheer_windows(cuts, c2x, c2y, angle_deg, w, d2, z_curb, z1_top, (2, -2), w_rng, base_slots=True, window_density=0.85)
            pierce_sheer_windows(cuts, c2x, c2y, angle_deg, w2, d2, t1_h + 0.3, z2_top, (-1, 2, -2), w_rng, base_slots=False, window_density=0.82)

        y_t2_front = dy2 - d2 / 2.0
        y_f_lo = -d / 2.0 + OPAQUE_WALL_T
        cd_f = y_t2_front - y_f_lo
        cw1 = w - 2.0 * OPAQUE_WALL_T
        if cw1 >= 2.2 and cd_f >= 2.2 and z1_top >= z_curb + 2.4:
            dy_f = (y_f_lo + y_t2_front) / 2.0
            cfx, cfy = shift_y(dy_f)
            cuts.append(box_centered(cfx, cfy, -0.5, cw1, cd_f, z1_top + 0.5, angle_deg))
            # Pierce front street facade (-1) and side facades (2, -2) into the Front Cavity
            d_f_eff = cd_f + 2.0 * OPAQUE_WALL_T
            pierce_sheer_windows(cuts, cfx, cfy, angle_deg, w, d_f_eff, z_curb, z1_top, (-1, 2, -2), w_rng, base_slots=True, window_density=0.85)
        elif cw2 >= 2.2 and cd2 >= 2.2 and z1_top >= z_curb + 2.4:
            # Short Ring 1 terraced block (front terrace too narrow to hollow separately): keep front solid
            pass


def mod_courtyard_u(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, win_rng=None):
    z_curb = BASE_T + CURB_H
    adds.append(box_centered(cx, cy, 0.0, w + 1.0, d + 1.0, z_curb, angle_deg))
    if d < 11.0 or w < 7.2:
        mod_brutalist_slab(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, podium=False, win_rng=win_rng)
        return

    rad = math.radians(angle_deg)
    def to_world(lx, ly):
        return (cx + lx * math.cos(rad) - ly * math.sin(rad),
                cy + lx * math.sin(rad) + ly * math.cos(rad))

    w1, d1 = w * 0.48, d
    x1, y1 = to_world(-w * 0.25, 0.0)
    adds.append(box_centered(x1, y1, 0.0, w1, d1, h, angle_deg))
    add_clean_rooftop_massing(adds, x1, y1, h, w1, d1, angle_deg, rng)

    w2, d2 = w * 0.62, d * 0.44
    h2 = max(z_curb + 4.9, h * 0.68)
    x2, y2 = to_world(w * 0.18, d * 0.27)
    adds.append(box_centered(x2, y2, 0.0, w2, d2, h2, angle_deg))
    add_clean_rooftop_massing(adds, x2, y2, h2, w2, d2, angle_deg, rng)

    if lit:
        w_rng = rng if win_rng is None else win_rng
        cw, cd = w1 - 2.0 * OPAQUE_WALL_T, d1 - 2.0 * OPAQUE_WALL_T
        z_cav = h - ROOF_OPAQUE_T
        if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.4:
            cuts.append(box_centered(x1, y1, -0.5, cw, cd, z_cav + 0.5, angle_deg))
            pierce_sheer_windows(cuts, x1, y1, angle_deg, w1, d1, z_curb, z_cav, (2, -2, -1, 1), w_rng, base_slots=True, window_density=0.85)

        # Also hollow Wing 2 cleanly with a full OPAQUE_WALL_T (1.50 mm) shared structural wall to Wing 1
        cw2 = 0.50 * w - OPAQUE_WALL_T
        cd2 = d2 - 2.0 * OPAQUE_WALL_T
        z_cav2 = h2 - ROOF_OPAQUE_T
        if cw2 >= 2.2 and cd2 >= 2.2 and z_cav2 >= z_curb + 2.4:
            x2_c, y2_c = to_world(0.24 * w - 0.5 * OPAQUE_WALL_T, 0.27 * d)
            cuts.append(box_centered(x2_c, y2_c, -0.5, cw2, cd2, z_cav2 + 0.5, angle_deg))
            w2_eff = 0.50 * w + OPAQUE_WALL_T
            wing2_rng = np.random.default_rng(int(round(abs(cx * 37.0 + cy * 19.0) * 100.0)) + 2026)
            pierce_sheer_windows(cuts, x2_c, y2_c, angle_deg, w2_eff, d2, z_curb, z_cav2, (1, -1, 2), wing2_rng, base_slots=True, window_density=0.80)


# =============================================================================
# 6. MONUMENTAL "S T Λ R • C I T Y" LETTER-BUILDINGS
# =============================================================================
def build_letter_cross_sections():
    y0, y1 = -LETTER_Y_SPAN / 2.0, LETTER_Y_SPAN / 2.0
    t = STROKE  # 5.4 mm
    c = 2.6
    ci = 1.1
    letters = {}

    xl, xr = -90.5, -70.5
    ym_b, ym_t = -t / 2.0, t / 2.0
    letters["S"] = cs_poly([
        (xl + c, y1), (xr, y1), (xr, y1 - t), (xl + t, y1 - t),
        (xl + t, ym_t), (xr - c, ym_t), (xr, ym_t - c),
        (xr, y0 + c), (xr - c, y0), (xl, y0), (xl, y0 + t),
        (xr - t, y0 + t), (xr - t, ym_b), (xl + c, ym_b),
        (xl, ym_b + c), (xl, y1 - c)
    ])

    xl, xr = -68.0, -49.5
    xm = (xl + xr) / 2.0
    letters["T1"] = cs_rect(xl, y1 - t, xr, y1) + cs_rect(xm - t / 2.0, y0, xm + t / 2.0, y1)

    xl, xr = -48.0, -28.0
    xm = (xl + xr) / 2.0
    apex_half = 2.8
    a_outer = cs_poly([(xl, y0), (xr, y0), (xm + apex_half, y1), (xm - apex_half, y1)])
    slope_len = math.hypot((xr - xl) / 2.0 - apex_half, y1 - y0)
    dx_leg = t * slope_len / (y1 - y0)
    x_in_l, x_in_r = xl + dx_leg, xr - dx_leg
    slope = (y1 - y0) / ((xr - xl) / 2.0 - apex_half)
    y_in_apex = y0 + slope * ((x_in_r - x_in_l) / 2.0)
    a_inner = cs_poly([(x_in_l, y0 - 1.0), (x_in_r, y0 - 1.0), (xm, min(y_in_apex, y1 - t))])
    letters["A"] = a_outer - a_inner

    xl, xr = -26.5, -9.5
    r_stem = cs_rect(xl, y0, xl + t, y1)
    r_bowl_out = cs_poly([
        (xl, y1), (xr - c, y1), (xr, y1 - c),
        (xr, -1.8 + c), (xr - c, -1.8), (xl, -1.8)
    ])
    r_bowl_in = cs_rect(xl + t, -1.8 + t * 0.84, xr - t, y1 - t * 0.90)
    r_leg = cs_poly([
        (xr - t - 1.5, -1.8 + t * 0.72),
        (xr - 1.3, -1.8 + t * 0.38),
        (xr, y0),
        (xr - t - 0.4, y0),
    ])
    letters["R"] = r_stem + (r_bowl_out - r_bowl_in) + r_leg

    xl, xr = 9.5, 27.0
    letters["C"] = cs_poly([
        (xr, y1), (xl + c, y1), (xl, y1 - c),
        (xl, y0 + c), (xl + c, y0), (xr, y0),
        (xr, y0 + t), (xl + t + ci, y0 + t), (xl + t, y0 + t + ci),
        (xl + t, y1 - t - ci), (xl + t + ci, y1 - t), (xr, y1 - t)
    ])

    letters["I"] = cs_rect(30.2, y0, 36.0, y1)

    xl, xr = 38.8, 57.3
    xm = (xl + xr) / 2.0
    letters["T2"] = cs_rect(xl, y1 - t, xr, y1) + cs_rect(xm - t / 2.0, y0, xm + t / 2.0, y1)

    xl, xr = 58.8, 78.4
    xm = (xl + xr) / 2.0
    y_fork = -1.0
    y_stem = cs_rect(xm - t / 2.0, y0, xm + t / 2.0, y_fork + 1.5)
    y_left = cs_poly([
        (xl, y1), (xl + t + 0.5, y1),
        (xm + t * 0.35, y_fork + 0.5), (xm - t / 2.0, y_fork - 0.8)
    ])
    y_right = cs_poly([
        (xr - t - 0.5, y1), (xr, y1),
        (xm + t / 2.0, y_fork - 0.8), (xm - t * 0.35, y_fork + 0.5)
    ])
    letters["Y"] = y_stem + y_left + y_right

    return letters


def build_letter_buildings():
    letters = build_letter_cross_sections()
    adds, cuts = [], []
    rng = np.random.default_rng(CITY_SEED + 101)

    # 3-tier architectural elevation (HIGH unchanged at 22.4 mm):
    #   LOW (Green) = 14.4 mm | MID (Yellow, S only) = 18.4 mm | HIGH (Red) = 22.4 mm
    #   All 7 two-tier letters (T1, A, R, C, I, T2, Y) use full LOW <-> HIGH contrast (14.4 <-> 22.4 mm);
    #   only 3-tier letter S retains the middle 18.4 mm deck.
    H_LOW, H_MID, H_HIGH = 14.4, 18.4, 22.4

    # Exact HIGH (Red) masks per letter; "low": "rest" sets all non-HIGH parts directly to LOW (14.4 mm).
    tier_masks = {
        "S": {
            "high": cs_rect(-91.0, 4.0, -70.0, 11.5),      # Top bar + upper-left bend (22.4 mm)
            "low":  cs_rect(-91.0, -11.5, -81.2, -5.0),    # Left half of bottom bar (14.4 mm); middle = 18.4 mm
        },
        "T1": {
            "high": cs_rect(-68.5, 5.6, -49.0, 11.5) + cs_rect(-62.0, -11.5, -55.5, -2.2),  # Top bar + lower stem
            "low":  "rest",
        },
        "A": {
            # Left leg up to crisp perpendicular cut at inner apex; apex + right leg = LOW
            "high": cs_poly([(-50.0, -12.0), (-38.0, -12.0), (-38.0, 5.6), (-45.0, 7.8), (-50.0, 7.8)]),
            "low":  "rest",
        },
        "R": {
            # Middle crossbar + entire lower-right diagonal leg = HIGH; left stem + top bar + right bowl = LOW
            "high": cs_poly([(-21.1, 2.75), (-14.2, 2.75), (-10.8, 0.25), (-8.5, -11.5), (-16.5, -11.5), (-21.1, -1.8)]),
            "low":  "rest",
        },
        "C": {
            "high": cs_rect(9.0, -11.5, 18.2, 0.5),        # Lower-left L-section = HIGH; upper half + right tip = LOW
            "low":  "rest",
        },
        "I": {
            "high": cs_rect(29.8, 0.6, 36.5, 11.5),        # Upper half = HIGH; lower half = LOW
            "low":  "rest",
        },
        "T2": {
            "high": cs_rect(45.0, -11.5, 51.2, 0.2),       # Lower ~65% of vertical stem = HIGH; top + upper stem = LOW
            "low":  "rest",
        },
        "Y": {
            "high": cs_rect(65.5, -11.5, 71.8, -6.6),      # Bottom foot of vertical stem = HIGH; V + upper stem = LOW
            "low":  "rest",
        },
    }

    for name, cs in letters.items():
        spec = tier_masks[name]
        high_mask = spec["high"]
        low_mask = spec["low"]

        high_cs = (cs ^ high_mask) if high_mask is not None else m3d.CrossSection()
        if low_mask == "rest":
            low_cs = cs - high_cs
            mid_cs = m3d.CrossSection()
        else:
            low_cs = (cs ^ low_mask) if low_mask is not None else m3d.CrossSection()
            mid_cs = cs - high_cs - low_cs

        min_h = H_LOW if not low_cs.is_empty() else H_MID

        # Base solid extrusion up to min_h, then clean stepped MID / HIGH decks
        adds.append(extrude_cs(cs, 0.0, min_h))
        if not mid_cs.is_empty() and H_MID > min_h + 1e-3:
            adds.append(extrude_cs(mid_cs, min_h - 0.2, H_MID))
        if not high_cs.is_empty():
            adds.append(extrude_cs(high_cs, min_h - 0.2, H_HIGH))

        # Stepped hollow internal light shafts — guarantees >= 2.2 mm solid opaque roof on every tier
        # AND solid 1.25 mm opaque vertical step walls at every tier boundary (zero light leaks!):
        #   Cavity 1 (full letter):   up to min_h - 2.2  (12.2 mm on Green letters, 16.2 mm on Yellow-min letters)
        #   Cavity 2 (MID + HIGH):    up to H_MID - 2.4  (16.0 mm, setback 1.25 mm from Green step seam)
        #   Cavity 3 (HIGH towers):   up to H_HIGH - 2.4 (20.0 mm, setback 1.25 mm from Mid/Green step seams)
        cs_core = cs.offset(-LETTER_WALL_T, m3d.JoinType.Miter)
        z_cav_base = min_h - (2.2 if min_h <= H_LOW + 0.1 else 2.4)
        if not cs_core.is_empty():
            cuts.append(extrude_cs(cs_core, -0.5, z_cav_base))

        mid_high_cs = mid_cs + high_cs
        if not mid_high_cs.is_empty() and H_MID > min_h + 1e-3:
            mh_core = mid_high_cs.offset(-LETTER_WALL_T, m3d.JoinType.Miter)
            if not mh_core.is_empty():
                cuts.append(extrude_cs(mh_core, -0.5, H_MID - 2.4))

        if not high_cs.is_empty():
            high_core = high_cs.offset(-LETTER_WALL_T, m3d.JoinType.Miter)
            if not high_core.is_empty():
                cuts.append(extrude_cs(high_core, -0.5, H_HIGH - 2.4))

        for poly in cs.to_polygons():
            n = len(poly)
            for i in range(n):
                p0, p1 = poly[i], poly[(i + 1) % n]
                dx, dy = float(p1[0] - p0[0]), float(p1[1] - p0[1])
                edge_len = math.hypot(dx, dy)
                if edge_len < 4.2:
                    continue
                tx, ty = dx / edge_len, dy / edge_len
                nx, ny = ty, -tx
                edge_angle = math.degrees(math.atan2(dy, dx))

                margin = 1.45
                usable = edge_len - 2.0 * margin
                if usable < 1.5:
                    continue
                n_bays = max(1, int(usable // 3.3))
                pitch = usable / n_bays
                col_w = min(2.55, max(1.50, pitch * 0.68))
                win_w = min(1.95, max(1.30, pitch * 0.56))
                pierce_d = LETTER_WALL_T + 1.8
                in_shift = LETTER_WALL_T / 2.0

                for bi in range(n_bays):
                    s = margin + (bi + 0.5) * pitch
                    wx = float(p0[0]) + tx * s - nx * in_shift
                    wy = float(p0[1]) + ty * s - ny * in_shift
                    # Ground portal + 1st upper window tier fit cleanly even under 14.4 mm Green roofs
                    cuts.append(box_centered(wx, wy, BASE_T, col_w, pierce_d, 3.4, edge_angle))
                    cuts.append(box_centered(wx, wy, 8.0, win_w, pierce_d, 2.2, edge_angle))

                    # Check local roof tier around this bay with safety margin so upper windows never clip lower roofs
                    probe = cs_rect(wx - 1.35, wy - 1.35, wx + 1.35, wy + 1.35)
                    hits_low = (not low_cs.is_empty()) and (not (probe ^ low_cs).is_empty())
                    hits_mid = (not mid_cs.is_empty()) and (not (probe ^ mid_cs).is_empty())
                    in_high = (not high_cs.is_empty()) and (not (probe ^ high_cs).is_empty())

                    # 2nd upper window tier (Z = 11.8 .. 14.0 mm) on MID & HIGH zones
                    if (not hits_low) and rng.random() < 0.90:
                        cuts.append(box_centered(wx, wy, 11.8, win_w, pierce_d, 2.2, edge_angle))
                    # 3rd upper window tier (Z = 15.6 .. 17.6 mm) on tall 22.4 mm HIGH towers
                    if in_high and (not hits_low) and (not hits_mid) and rng.random() < 0.85:
                        cuts.append(box_centered(wx, wy, 15.6, win_w, pierce_d, 2.0, edge_angle))

    return adds, cuts


# =============================================================================
# 6. LAYER 2: INNER CITY DISC (Ø233.2 mm, ALL 3 RINGS STRICTLY RADIAL TO CENTER!)
# =============================================================================
def build_layer2_city_top():
    """
    Part 2 (Matte Charcoal PLA):
      - Flat-bottom Ø233.2 mm inner city disc (0.20 mm radial clearance inside Layer 1 high wall)
      - 12 o'clock alignment notch locks STAR • CITY straight above Layer 1's 2 LED strips
      - ALL buildings in Ring 1, Ring 2 & Ring 3 (including the top 12 o'clock buildings!)
        are strictly oriented radially toward the circle center (0, 0)!
    """
    rng = np.random.default_rng(CITY_SEED)
    adds, cuts = [], []

    # 1. Solid opaque flat base disc for Layer 2 (r = R_DISC = 116.6 mm, Z = 0 .. 3.0 mm)
    adds.append(cyl_z(0.0, 0.0, 0.0, BASE_T, R_DISC, segs=128))

    # 2. Concentric Ring Boulevards & Grand Avenue curbs (Z = 3.0 .. 3.55 mm)
    ave_mask = box(-120.0, -18.5, BASE_T - 1.0, 120.0, 18.5, BASE_T + 2.0)

    out_curb_in = ring_z(0.0, 0.0, BASE_T - 0.1, BASE_T + 0.48, 78.4, 79.2, segs=128)
    out_curb_out = ring_z(0.0, 0.0, BASE_T - 0.1, BASE_T + 0.48, 91.3, 92.1, segs=128)
    out_lane = ring_z(0.0, 0.0, BASE_T - 0.1, BASE_T + 0.25, 85.0, 85.6, segs=128)
    adds.append((out_curb_in + out_curb_out + out_lane) - ave_mask)

    in_curb_in = ring_z(0.0, 0.0, BASE_T - 0.1, BASE_T + 0.42, 45.0, 45.7, segs=96)
    in_curb_out = ring_z(0.0, 0.0, BASE_T - 0.1, BASE_T + 0.42, 51.3, 52.0, segs=96)
    adds.append((in_curb_in + in_curb_out) - ave_mask)

    for y_sign in (-1.0, 1.0):
        # Horizontal Grand Central Boulevard outer curb — cleanly OPEN at ALL 8 ring-road
        # intersections (Outer Ring r=78.4..92.1 -> |X| in [76.2, 90.2];
        #                Inner Ring r=45.0..52.0 -> |X| in [41.0, 48.6])!
        for x0, x1 in [(-113.0, -90.2), (-76.2, -48.6), (-41.0, 41.0), (48.6, 76.2), (90.2, 113.0)]:
            adds.append(box(x0, y_sign * 18.5 - 0.45, BASE_T - 0.1,
                            x1, y_sign * 18.5 + 0.45, BASE_T + 0.55))
        for x0, x1 in [(-111.0, -90.6), (-77.2, -50.2), (-42.7, 42.7), (50.2, 77.2), (90.6, 111.0)]:
            adds.append(box(x0, y_sign * 14.2 - 0.28, BASE_T - 0.1,
                            x1, y_sign * 14.2 + 0.28, BASE_T + 0.26))

    # 3. Central Launch Silo (0, 0) — Smooth Monolithic Collar + 6 Base Arches
    adds.append(ring_z(0.0, 0.0, 0.0, SILO_H - 0.9, SILO_R_IN, SILO_R_OUT, segs=64))
    silo_top = frustum_z(0.0, 0.0, SILO_H - 0.9, SILO_H, SILO_R_OUT, SILO_R_OUT - 0.7, segs=64)
    silo_top_hole = cyl_z(0.0, 0.0, SILO_H - 1.2, SILO_H + 0.5, SILO_R_IN, segs=64)
    adds.append(silo_top - silo_top_hole)
    cuts.append(cyl_z(0.0, 0.0, -0.5, SILO_H + 1.0, SILO_R_IN, segs=64))
    for k in range(6):
        cuts.append(box_centered(0.0, (SILO_R_IN + SILO_R_OUT) / 2.0, BASE_T, 2.4, 5.2, 3.0, 0.0).rotate([0.0, 0.0, k * 60.0]))
    for k in range(4):
        adds.append(box_centered(0.0, SILO_R_IN - 0.45, 1.5, 0.95, 1.1, 4.5, 0.0).rotate([0.0, 0.0, k * 90.0 + 45.0]))

    # 4. Monumental STAR • CITY Letters
    l_adds, l_cuts = build_letter_buildings()
    adds.extend(l_adds)
    cuts.extend(l_cuts)

    # 5. Low, Quiet West & East Flanking Buildings on Grand Avenue (Y in [-11, +11])
    #    Positioned strictly OUTSIDE the outer ring boulevard (r > 92.5 mm) with clean 1.5 mm
    #    alleys between every flanking block (zero overlap!). The two larger slabs are hollowed;
    #    the two tiny 5.4 x 6.8/7.4 mm East stubs stay solid for easy, clean FDM printing.
    mod_brutalist_slab(adds, cuts, -105.0,  0.0, 0.0, 7.6, 17.5, 10.4, True,  (2,),  rng, base_slots=False, window_density=0.32)
    mod_brutalist_slab(adds, cuts,   96.4,  4.8, 0.0, 5.4,  7.4,  9.2, False, (),    rng)
    mod_brutalist_slab(adds, cuts,   96.4, -5.2, 0.0, 5.4,  6.8,  8.4, False, (),    rng)
    mod_brutalist_slab(adds, cuts,  105.4,  0.0, 0.0, 7.4, 16.5, 10.2, True,  (-2,), rng, base_slots=False, window_density=0.32, win_rng=np.random.default_rng(7702))

    # 6. ALL 3 CONCENTRIC RADIAL RINGS — EVERY SINGLE BUILDING STRICTLY POINTING TOWARD CENTER (0, 0)!
    #    Ring 1 (Inner Ring, r = 32..44 mm): 12 cleanly spaced radial buildings (6 North + 6 South!)
    ring1_specs = [
        # North hemisphere (all pointing radially to center (0,0)!)
        (36.0,  74.5, 8.4, 13.5, 18.0, mod_stepped_tower),
        (36.0, 105.5, 8.4, 13.5, 19.0, mod_stepped_tower),
        (38.0,  53.0, 8.0, 11.0, 15.5, mod_brutalist_slab),
        (39.5,  36.0, 7.2,  9.5, 12.5, mod_terraced_radial),
        (38.0, 127.0, 8.0, 11.0, 16.0, mod_brutalist_slab),
        (39.5, 144.0, 7.2,  9.5, 13.0, mod_terraced_radial),
        # South hemisphere (all pointing radially to center (0,0)!)
        (36.0, 254.5, 8.4, 13.5, 17.0, mod_stepped_tower),
        (36.0, 285.5, 8.4, 13.5, 16.5, mod_stepped_tower),
        (38.0, 233.0, 8.0, 11.0, 15.5, mod_brutalist_slab),
        (39.5, 216.0, 7.2,  9.5, 13.0, mod_terraced_radial),
        (38.0, 307.0, 8.0, 11.0, 15.0, mod_brutalist_slab),
        (39.5, 324.0, 7.2,  9.5, 12.5, mod_terraced_radial),
    ]
    for r1, th1, w1, d1, h1, mfn1 in ring1_specs:
        rad1 = math.radians(th1)
        bcx1, bcy1 = r1 * math.cos(rad1), r1 * math.sin(rad1)
        ang1 = th1 - 90.0  # Exact radial alignment toward (0, 0)!
        corners1 = rect_corners(bcx1, bcy1, w1 + 1.0, d1 + 1.0, ang1)
        if not any(abs(py) < 19.0 for _, py in corners1):
            mfn1(adds, cuts, bcx1, bcy1, ang1, w1, d1, h1, True, (-1, 1, 2, -2), rng)

    #    Ring 2 (Middle Hero Ring, r = 53.2..77.2 mm, 26 sectors) &
    #    Ring 3 (Outer Perimeter Ring, r = 93.0..110.6 mm, 36 sectors)
    #    100% hollowed & lit across every building (except tiny rooftop/cap details below wall limits)!
    radial_rings = [
        (53.2, 77.2, 26, 12.5, 25.0, 0.92, 2.7, [0.42, 0.24, 0.18, 0.16]),
        (93.0, 110.6, 36, 9.5, 17.5, 0.85, 2.5, [0.56, 0.14, 0.18, 0.12]),
    ]
    mod_pool = [mod_brutalist_slab, mod_stepped_tower, mod_terraced_radial, mod_courtyard_u]

    for ring_idx, (r_lo, r_hi, n_sec, h_lo, h_hi, lit_prob, s_gap, weights) in enumerate(radial_rings):
        r_mid = (r_lo + r_hi) / 2.0
        max_d = r_hi - r_lo
        dtheta = 360.0 / n_sec
        arc_w = 2.0 * math.pi * r_mid / n_sec

        for i in range(n_sec):
            theta_deg = (i + 0.5) * dtheta
            rad = math.radians(theta_deg)
            ux, uy = math.cos(rad), math.sin(rad)

            bw = max(5.4, min((arc_w - s_gap) * rng.uniform(0.86, 0.98), 11.2))
            bd = max_d * rng.uniform(0.84, 0.96)
            bcx, bcy = r_mid * ux, r_mid * uy
            angle_deg = theta_deg - 90.0  # 100% STRICTLY RADIAL TOWARD CENTER (0, 0)!

            # Exact 4-corner clearance check against Grand Boulevard & Layer 3 outer rim (r <= 112.0 mm)
            corners = rect_corners(bcx, bcy, bw + 1.1, bd + 1.1, angle_deg)
            if any(abs(py) < 19.3 for _, py in corners):
                bd_try = bd * 0.72
                bcx_try, bcy_try = (r_mid + 2.2) * ux, (r_mid + 2.2) * uy
                corners_try = rect_corners(bcx_try, bcy_try, bw + 1.1, bd_try + 1.1, angle_deg)
                r_max_lim = 78.2 if ring_idx == 0 else 112.0
                if any(abs(py) < 19.3 for _, py in corners_try) or any(math.hypot(px, py) > r_max_lim for px, py in corners_try):
                    continue
                bd, bcx, bcy, corners = bd_try, bcx_try, bcy_try, corners_try
            if any(math.hypot(px, py) > 112.0 for px, py in corners):
                continue

            # Extra dramatic hero height near 12 o'clock & 6 o'clock in Ring 2
            is_hero_axis = (ring_idx == 0) and (abs(theta_deg - 90.0) < 18.0 or abs(theta_deg - 270.0) < 18.0)
            if is_hero_axis:
                bh = rng.uniform(21.0, 26.8)
                was_lit = True
                mfn = mod_stepped_tower if (i % 2 == 0) else mod_brutalist_slab
            else:
                roll = rng.random()
                if roll < 0.25:
                    bh = rng.uniform(h_lo, h_lo + (h_hi - h_lo) * 0.35)
                elif roll < 0.55:
                    bh = rng.uniform(h_lo + (h_hi - h_lo) * 0.35, h_lo + (h_hi - h_lo) * 0.72)
                else:
                    bh = rng.uniform(h_lo + (h_hi - h_lo) * 0.72, h_hi)
                # Preserve exact RNG draw order so every building footprint/height stays identical,
                # while hollowing 100% of Ring 2 & Ring 3 buildings.
                was_lit = rng.random() < lit_prob
                mfn = mod_pool[int(rng.choice(len(mod_pool), p=weights))]

            lit_sides = (-1, 1, 2, -2) if (ring_idx == 0) else (-1, 2, -2)
            extra_win_rng = None if was_lit else np.random.default_rng(CITY_SEED + 5000 + ring_idx * 100 + i)

            mfn(adds, cuts, bcx, bcy, angle_deg, bw, bd, bh, True, lit_sides, rng, win_rng=extra_win_rng)

    # 7. Boulevard Framing Blocks along Y = +/- 24.0 mm
    #    Only placed in the clear Ring-2 pocket at X = +/- 63.0 mm (strictly between the Inner
    #    Ring Road r = 45..52 mm and Outer Ring Road r = 79..91.5 mm, zero road or building overlap!).
    #    All intersection-blocking blocks at (+/-48, +/-24) and (+/-82, +/-24) are removed so BOTH
    #    the Inner Ring Road and Outer Ring Road connect seamlessly into both horizontal boulevards!
    for y_sign in (1.0, -1.0):
        for bx, bw, bh in [
            (-63.0, 10.4, 12.0),
            ( 63.0, 10.4, 12.0),
        ]:
            mod_brutalist_slab(adds, cuts, bx, y_sign * 24.0, 90.0, 5.6, bw, bh, True,
                               (-1, 1, 2, -2), rng)

    # 8. 12 o'clock anti-rotation alignment keyway notch on Layer 2's outer edge!
    cuts.append(box(-NOTCH_W / 2.0, R_DISC - NOTCH_DEPTH, -0.5,
                     NOTCH_W / 2.0, R_DISC + 2.0, BASE_T + 1.5))

    solid = batch_add(adds)
    hollow = batch_add(cuts)
    model = (solid - hollow) ^ cyl_z(0.0, 0.0, 0.0, 60.0, R_DISC, segs=128)
    return model


# =============================================================================
# 7. PART 3: STRICTLY VERTICAL PLUG-IN LAUNCHING ROCKET
# =============================================================================
def build_part3_vertical_rocket():
    """
    Part 3: Sleek scaled-down vertical plug-in launching rocket (9.6 x 9.6 x 34.5 mm).
    Proportioned to feel like a true miniature rocket lifting out of a massive brutalist city
    while keeping 0.4 mm FDM nozzle strength (Ø2.1-2.5 mm fuselage, 0.80 mm thick 47.7-deg support-free fins).
    """
    parts = []
    # Base alignment collar (OD 9.60 mm -> 0.20 mm slip fit inside Ø10.0 mm Launch Silo; hollow center lets LED light flood up)
    base_ring = ring_z(0.0, 0.0, 0.0, 5.5, 3.0, SILO_R_IN - 0.20, segs=48)
    parts.append(base_ring)

    # 8-flute sculpted exhaust plume rising just above the 18.2 mm silo rim (Z = 1.5 .. 20.2 mm)
    parts.append(frustum_z(0.0, 0.0, 1.5, 20.2, 3.4, 0.95, segs=24))
    taper_env = frustum_z(0.0, 0.0, 1.2, 19.8, 4.2, 1.25, segs=32)
    for k in range(8):
        fin = box_centered(0.0, 0.0, 1.5, 0.60, 8.6, 18.5, k * 45.0)
        parts.append(fin ^ taper_env)

    # Scaled sleek Soviet rocket body (Z = 19.6 .. 34.5 mm -> 14.9 mm fuselage, 16.3 mm above silo rim)
    parts.append(frustum_z(0.0, 0.0, 19.6, 22.8, 1.25, 1.05, segs=32))  # Engine skirt / booster flare
    parts.append(frustum_z(0.0, 0.0, 22.8, 29.0, 1.05, 0.92, segs=32))  # Main fuselage (Ø1.84-2.10 mm)
    parts.append(frustum_z(0.0, 0.0, 29.0, 32.2, 0.92, 0.48, segs=32))  # Upper ogive taper
    parts.append(frustum_z(0.0, 0.0, 32.2, 34.5, 0.48, 0.20, segs=32))  # Crisp 0.40 mm tip

    # 4 swept delta tail fins (5.9 mm tip-to-tip span < Ø10 mm silo; 0.80 mm thick = 2x 0.4 mm wall; 47.7-deg support-free underside)
    for k in range(4):
        fin_yz = [(0.90, 18.6), (2.95, 20.8), (2.65, 22.0), (0.90, 25.0)]
        parts.append(prism_from_y_profile(fin_yz, -0.40, 0.40).rotate([0.0, 0.0, k * 90.0]))

    full = batch_add(parts) - cyl_z(0.0, 0.0, -0.5, 5.2, 2.8, segs=32)
    return full ^ cyl_z(0.0, 0.0, 0.0, 45.0, 20.0, segs=48)


# =============================================================================
# 8. EXPORT ALL 3 INDEPENDENT STLS, ASSEMBLED GLB, SLICER CHECK & 3D EXPLODED PREVIEW
# =============================================================================
def export_part(man: m3d.Manifold, path: str, center_xy: bool = False):
    tm = to_trimesh(man)
    bmin, bmax = tm.bounds[0], tm.bounds[1]
    if center_xy:
        tm.apply_translation([-(bmin[0] + bmax[0]) / 2.0, -(bmin[1] + bmax[1]) / 2.0, -bmin[2]])
    else:
        # Preserve exact (0, 0) coaxial alignment across all 3 circular parts!
        tm.apply_translation([0.0, 0.0, -bmin[2]])
    tm.export(path)
    ext = tm.extents
    vol_cm3 = tm.volume / 1000.0
    print(
        f"  [OK] {os.path.basename(path):28s} | {ext[0]:6.1f} x {ext[1]:5.1f} x {ext[2]:4.1f} mm | "
        f"tris={len(tm.faces):6d} | vol={vol_cm3:5.1f} cm³ | watertight={tm.is_watertight}"
    )
    assert tm.is_watertight, f"ERROR: {path} is NOT watertight!"
    return tm


def build_exploded_preview_html(tm_base, tm_city, tm_rocket, out_path):
    """Interactive 2-Layer + Vertical Rocket Exploded/Assembled WebGL preview with 2x bare LED strips!"""
    def encode_mesh(tm: trimesh.Trimesh):
        v = tm.vertices[tm.faces].astype("<f4").reshape(-1)
        return {"n": int(len(tm.faces)), "v": base64.b64encode(v.tobytes()).decode("ascii")}

    base_js = json.dumps(encode_mesh(tm_base))
    city_js = json.dumps(encode_mesh(tm_city))
    rocket_js = json.dumps(encode_mesh(tm_rocket))

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: var(--font-sans, system-ui, sans-serif); color: var(--foreground, #e5e7eb); background: transparent; }}
  .wrap {{ width: 100%; }}
  .canvas-box {{
    position: relative; width: 100%; height: 465px;
    border-radius: var(--radius, 10px); overflow: hidden;
    background: #07090d; border: 1px solid var(--border, rgba(255,255,255,0.12));
  }}
  canvas {{ width: 100%; height: 100%; display: block; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute; top: 10px; left: 10px; right: 10px;
    display: flex; flex-wrap: wrap; gap: 6px; justify-content: space-between; align-items: center;
    pointer-events: none;
  }}
  .pill-group {{ display: flex; flex-wrap: wrap; gap: 5px; pointer-events: auto; }}
  button {{
    background: rgba(18, 23, 32, 0.88); color: #e5e7eb;
    border: 1px solid rgba(255,255,255,0.16); border-radius: 6px;
    padding: 4px 9px; font-size: 11px; cursor: pointer; backdrop-filter: blur(6px);
  }}
  button:hover {{ border-color: #f59e0b; }}
  button.active {{ background: #d97706; color: #fff; border-color: transparent; }}
  .badge {{
    font-size: 11px; font-family: var(--font-mono, monospace);
    background: rgba(14, 18, 25, 0.88); padding: 4px 8px; border-radius: 6px;
    border: 1px solid rgba(255,255,255,0.14); color: #cbd5e1;
  }}
  .controls {{
    display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
    margin-top: 10px; padding: 10px 14px;
    background: var(--card, #141820); border: 1px solid var(--border, rgba(255,255,255,0.12));
    border-radius: var(--radius, 10px); font-size: 12px;
  }}
  .ctrl {{ display: flex; align-items: center; gap: 6px; cursor: pointer; }}
  input[type=range] {{ width: 110px; accent-color: #f59e0b; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="canvas-box">
    <canvas id="gl"></canvas>
    <div class="hud-top">
      <div class="pill-group" id="views">
        <button data-v="exploded" class="active">双层爆炸分解图</button>
        <button data-v="assembled">整机闭合视角</button>
        <button data-v="top">俯视全放射检查</button>
        <button data-v="wire">12点后部出线口</button>
      </div>
      <div class="badge">2 层主体 + 1 垂直火箭 = 3 独立打印件 · Ø248 mm</div>
    </div>
  </div>
  <div class="controls">
    <label class="ctrl">
      <span>爆炸展开</span>
      <input id="explode" type="range" min="0" max="65" value="44">
      <span id="expVal" style="font-family:var(--font-mono,monospace);min-width:34px;">44mm</span>
    </label>
    <label class="ctrl"><input id="showBase" type="checkbox" checked> 1.底壳+高墙</label>
    <label class="ctrl"><input id="showCity" type="checkbox" checked> 2.城市主体</label>
    <label class="ctrl"><input id="showRocket" type="checkbox" checked> 3.垂直火箭</label>
  </div>
</div>

<script>
const BASE = {base_js};
const CITY = {city_js};
const ROCKET = {rocket_js};

function decodeB64F32(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}}

const canvas = document.getElementById('gl');
const gl = canvas.getContext('webgl', {{ antialias: true, preserveDrawingBuffer: true }});

const vsSrc = `
attribute vec3 aPos;
attribute vec3 aNorm;
uniform mat4 uMVP;
uniform float uZOffset;
varying vec3 vPos;
varying vec3 vNorm;
void main() {{
  vec3 p = vec3(aPos.x, aPos.y, aPos.z + uZOffset);
  vPos = p;
  vNorm = aNorm;
  gl_Position = uMVP * vec4(p, 1.0);
}}
`;

const fsSrc = `
precision mediump float;
varying vec3 vPos;
varying vec3 vNorm;
uniform vec3 uLightDir;
uniform vec3 uBaseColor;
uniform float uMode;

void main() {{
  if (uMode > 1.5) {{
    gl_FragColor = vec4(1.0, 0.72, 0.24, 1.0);
    return;
  }}
  vec3 N = normalize(vNorm);
  float diff = max(dot(N, normalize(uLightDir)), 0.0);
  float fill = max(dot(N, normalize(vec3(-0.6, -0.5, 0.6))), 0.0) * 0.28;
  vec3 col = uBaseColor * (0.28 + 0.72 * diff + fill);
  gl_FragColor = vec4(col, 1.0);
}}
`;

function compile(type, src) {{
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  return s;
}}
const prog = gl.createProgram();
gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
gl.linkProgram(prog);
gl.useProgram(prog);

function buildBufFromVerts(verts) {{
  const norms = new Float32Array(verts.length);
  for (let i = 0; i < verts.length; i += 9) {{
    const ax = verts[i+3]-verts[i], ay = verts[i+4]-verts[i+1], az = verts[i+5]-verts[i+2];
    const bx = verts[i+6]-verts[i], by = verts[i+7]-verts[i+1], bz = verts[i+8]-verts[i+2];
    let nx = ay*bz-az*by, ny = az*bx-ax*bz, nz = ax*by-ay*bx;
    const l = Math.hypot(nx,ny,nz) || 1; nx/=l; ny/=l; nz/=l;
    for (let k=0;k<3;k++) {{ norms[i+k*3]=nx; norms[i+k*3+1]=ny; norms[i+k*3+2]=nz; }}
  }}
  const pBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, pBuf); gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
  const nBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, nBuf); gl.bufferData(gl.ARRAY_BUFFER, norms, gl.STATIC_DRAW);
  return {{ pBuf, nBuf, count: verts.length / 3 }};
}}
function buildBuf(d) {{ return buildBufFromVerts(decodeB64F32(d.v)); }}

function buildLedStrips() {{
  const arr = [];
  for (const yc of [-5.6, 5.6]) {{
    const x0 = -90, x1 = 80, y0 = yc - 4.0, y1 = yc + 4.0, z = 3.0;
    arr.push(x0,y0,z, x1,y0,z, x1,y1,z, x0,y0,z, x1,y1,z, x0,y1,z);
  }}
  return buildBufFromVerts(new Float32Array(arr));
}}

const baseBuf = buildBuf(BASE);
const cityBuf = buildBuf(CITY);
const rocketBuf = buildBuf(ROCKET);
const ledBuf = buildLedStrips();

function mat4Persp(fovy, aspect, near, far) {{
  const f = 1/Math.tan(fovy/2), nf = 1/(near-far);
  return new Float32Array([f/aspect,0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
}}
function mat4LookAt(eye, ctr, up) {{
  let zx=eye[0]-ctr[0], zy=eye[1]-ctr[1], zz=eye[2]-ctr[2], zl=Math.hypot(zx,zy,zz); zx/=zl; zy/=zl; zz/=zl;
  let xx=up[1]*zz-up[2]*zy, xy=up[2]*zx-up[0]*zz, xz=up[0]*zy-up[1]*zx, xl=Math.hypot(xx,xy,xz)||1; xx/=xl; xy/=xl; xz/=xl;
  let yx=zy*xz-zz*xy, yy=zz*xx-zx*xz, yz=zx*xy-zy*xx;
  return new Float32Array([xx,yx,zx,0, xy,yy,zy,0, xz,yz,zz,0,
    -(xx*eye[0]+xy*eye[1]+xz*eye[2]), -(yx*eye[0]+yy*eye[1]+yz*eye[2]), -(zx*eye[0]+zy*eye[1]+zz*eye[2]), 1]);
}}
function mat4Mul(a, b) {{
  const o = new Float32Array(16);
  for (let i=0;i<4;i++) for (let j=0;j<4;j++) o[j*4+i]=a[i]*b[j*4]+a[4+i]*b[j*4+1]+a[8+i]*b[j*4+2]+a[12+i]*b[j*4+3];
  return o;
}}

let yaw = -0.45, pitch = 0.44, dist = 380, target = [0, 0, 44];

const PRESETS = {{
  exploded:  {{ yaw: -0.45, pitch: 0.44, dist: 380, target: [0, 0, 44], exp: 44 }},
  assembled: {{ yaw: -0.40, pitch: 0.58, dist: 330, target: [0, 6, 20], exp: 0 }},
  top:       {{ yaw:  0.0,  pitch: 1.52, dist: 395, target: [0, 14, 16], exp: 0 }},
  wire:      {{ yaw:  3.00, pitch: 0.32, dist: 230, target: [0, 95, 16], exp: 35 }},
}};

const expSlider = document.getElementById('explode');
const expVal = document.getElementById('expVal');

document.querySelectorAll('#views button').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#views button').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const p = PRESETS[btn.dataset.v];
    yaw = p.yaw; pitch = p.pitch; dist = p.dist; target = p.target.slice();
    expSlider.value = p.exp; expVal.textContent = p.exp + 'mm';
    draw();
  }});
}});

expSlider.addEventListener('input', () => {{ expVal.textContent = expSlider.value + 'mm'; draw(); }});
['showBase','showCity','showRocket'].forEach(id => document.getElementById(id).addEventListener('input', draw));

let dragging=false, lx=0, ly=0;
canvas.addEventListener('mousedown', e => {{ dragging=true; lx=e.clientX; ly=e.clientY; }});
window.addEventListener('mouseup', () => dragging=false);
window.addEventListener('mousemove', e => {{
  if (!dragging) return;
  yaw -= (e.clientX-lx)*0.008;
  pitch = Math.max(-1.54, Math.min(1.55, pitch+(e.clientY-ly)*0.008));
  lx=e.clientX; ly=e.clientY; draw();
}});
canvas.addEventListener('wheel', e => {{
  e.preventDefault(); dist = Math.max(80, Math.min(680, dist*(1+e.deltaY*0.001))); draw();
}}, {{ passive: false }});

const locPos = gl.getAttribLocation(prog, 'aPos');
const locNorm = gl.getAttribLocation(prog, 'aNorm');
const uMVP = gl.getUniformLocation(prog, 'uMVP');
const uZOffset = gl.getUniformLocation(prog, 'uZOffset');
const uLightDir = gl.getUniformLocation(prog, 'uLightDir');
const uBaseColor = gl.getUniformLocation(prog, 'uBaseColor');
const uMode = gl.getUniformLocation(prog, 'uMode');

function renderMesh(buf, color, zOff, mode) {{
  gl.bindBuffer(gl.ARRAY_BUFFER, buf.pBuf); gl.enableVertexAttribArray(locPos); gl.vertexAttribPointer(locPos,3,gl.FLOAT,false,0,0);
  gl.bindBuffer(gl.ARRAY_BUFFER, buf.nBuf); gl.enableVertexAttribArray(locNorm); gl.vertexAttribPointer(locNorm,3,gl.FLOAT,false,0,0);
  gl.uniform3fv(uBaseColor, color); gl.uniform1f(uZOffset, zOff); gl.uniform1f(uMode, mode);
  gl.drawArrays(gl.TRIANGLES, 0, buf.count);
}}

function draw() {{
  const dpr = Math.min(window.devicePixelRatio||1, 2);
  const w = canvas.clientWidth*dpr, h = canvas.clientHeight*dpr;
  if (canvas.width!==w || canvas.height!==h) {{ canvas.width=w; canvas.height=h; }}
  gl.viewport(0,0,w,h);
  gl.clearColor(0.025,0.032,0.045,1.0);
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);

  const eye = [target[0]+dist*Math.cos(pitch)*Math.sin(yaw), target[1]-dist*Math.cos(pitch)*Math.cos(yaw), target[2]+dist*Math.sin(pitch)];
  const up = Math.abs(pitch)>1.5 ? [0,1,0] : [0,0,1];
  const mvp = mat4Mul(mat4Persp(0.75, w/h, 1, 1500), mat4LookAt(eye, target, up));
  gl.uniformMatrix4fv(uMVP, false, mvp);
  gl.uniform3fv(uLightDir, [0.42, 0.48, 0.78]);

  const exp = Number(expSlider.value);
  if (document.getElementById('showBase').checked) {{
    renderMesh(baseBuf, [0.27, 0.30, 0.35], 0.0, 0.0);
    renderMesh(ledBuf, [1.0, 0.7, 0.2], 0.0, 2.0);
  }}
  if (document.getElementById('showCity').checked) {{
    renderMesh(cityBuf, [0.35, 0.39, 0.44], {Z_CITY_BOT} + exp * 1.15, 0.0);
  }}
  if (document.getElementById('showRocket').checked) {{
    renderMesh(rocketBuf, [0.50, 0.52, 0.57], {Z_CITY_BOT} + exp * 1.75, 0.0);
  }}
}}
window.addEventListener('resize', draw);
draw();
</script>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  [OK] Exported 2-layer exploded 3D preview -> {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")


def export_slicer_check(base_man, city_man, refs_dir):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    W = 680
    panel = Image.new("RGB", (W * 2, W * 2), (12, 16, 22))
    scale = (W - 44) / OUTER_D
    slices = [
        (base_man, 3.00, "Layer 1 (Z=3.0mm) | 2x LED Strip Rails, Wire Guides & 12 o'clock Cable Exit", 0, 0, (120, 200, 255)),
        (base_man, 13.5, "Layer 1 (Z=13.5mm) | Support Ledge + 12 o'clock Anti-Rotation Key", 1, 0, (160, 210, 140)),
        (city_man, 3.30, "Layer 2 (Z=3.3mm) | ALL 3 Rings Strictly Radial to Center (0,0)!", 0, 1, (255, 185, 75)),
        (city_man, 4.50, "Layer 2 (Z=4.5mm) | Enlarged STAR CITY Portals & 12 o'clock Keyway Notch", 1, 1, (245, 135, 65)),
    ]
    for man, z, title, gx, gy, col in slices:
        img = Image.new("RGB", (W, W), (12, 16, 22))
        draw = ImageDraw.Draw(img)
        cs = man.slice(z)
        for poly in cs.to_polygons():
            pts = [(W / 2.0 + float(p[0]) * scale, W / 2.0 - float(p[1]) * scale) for p in poly]
            if len(pts) >= 3:
                pts.append(pts[0])
                draw.line(pts, fill=col, width=1)
        draw.text((14, 10), title, fill=(235, 240, 248))
        panel.paste(img, (gx * W, gy * W))
    out_png = os.path.join(refs_dir, "slicer_sections_check.png")
    panel.save(out_png)
    print(f"  [OK] Exported 2-layer assembly check -> {out_png}")


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(base_dir, "out")
    refs_dir = os.path.join(base_dir, "refs")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(refs_dir, exist_ok=True)

    print("1/3 Building Layer 1 — Base Housing + Outer High Wall + LED Rails + Wire Exit...")
    base_man = build_layer1_base_housing()

    print("2/3 Building Layer 2 — Radial City Top Disc (Ø233.2 mm, ALL buildings radial to center)...")
    city_man = build_layer2_city_top()

    print("3/3 Building Part 3 — Strictly Vertical Plug-in Rocket...")
    rocket_man = build_part3_vertical_rocket()

    # Clean up legacy / diffuser STLs so out/ only contains the final 3 independent parts
    for old_name in ("star_city_main.stl", "star_city_rocket.stl", "arch_test_module.stl",
                     "02_diffuser_plate.stl", "03_city_top.stl", "04_vertical_rocket.stl"):
        old_p = os.path.join(out_dir, old_name)
        if os.path.exists(old_p):
            os.remove(old_p)

    print("\nExporting 3 Independent Watertight STLs (all flat on Z = 0.0 mm, coaxial (0,0) for Bambu Lab X2D):")
    tm_base = export_part(base_man,   os.path.join(out_dir, "01_base_housing.stl"),    center_xy=False)
    tm_city = export_part(city_man,   os.path.join(out_dir, "02_city_top.stl"),        center_xy=False)
    tm_rock = export_part(rocket_man, os.path.join(out_dir, "03_vertical_rocket.stl"), center_xy=False)

    # Export assembled GLB (in exact real Z-stack coordinates)
    tm_b = tm_base.copy()
    tm_c = tm_city.copy(); tm_c.apply_translation([0.0, 0.0, Z_CITY_BOT])
    tm_r = tm_rock.copy(); tm_r.apply_translation([0.0, 0.0, Z_CITY_BOT])
    tm_b.visual.vertex_colors = np.tile([60, 66, 74, 255], (len(tm_b.vertices), 1)).astype(np.uint8)
    tm_c.visual.vertex_colors = np.tile([76, 84, 94, 255], (len(tm_c.vertices), 1)).astype(np.uint8)
    tm_r.visual.vertex_colors = np.tile([128, 134, 144, 255], (len(tm_r.vertices), 1)).astype(np.uint8)

    scene = trimesh.Scene()
    scene.add_geometry(tm_b, node_name="01_base_housing")
    scene.add_geometry(tm_c, node_name="02_city_top")
    scene.add_geometry(tm_r, node_name="03_vertical_rocket")
    glb_path = os.path.join(out_dir, "star_city_preview.glb")
    scene.export(glb_path)
    print(f"  [OK] Exported assembled 2-layer GLB -> {glb_path}")

    build_exploded_preview_html(tm_base, tm_city, tm_rock, os.path.join(out_dir, "preview_3d.html"))
    export_slicer_check(base_man, city_man, refs_dir)


if __name__ == "__main__":
    main()
