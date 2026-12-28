#!/usr/bin/env python3
"""
Parametric 3D-Printable "STAR CITY" Brutalist Lamp (2-Layer Modular Assembly Edition)
Target Printer: Bambu Lab X2D (Single-nozzle build volume 256 x 256 x 260 mm)

3 Independent Printable Parts (2 core structural layers + 1 optional vertical rocket):
  1. 01_base_housing.stl    — Layer 1 (Matte Charcoal PLA):
       * Outer Ø248.0 mm x 34.5 mm tall circular high wall + 2.4 mm solid floor
       * 500 mm banked S-shaped mounting track for 5V 5mm 0.5m COB LED strip:
         extended 172 mm center leg (X = -88..+84 mm) covering ALL 8 STAR • CITY letters including
         S & Y, smooth 24 mm helicoid twist ramps, two 164 deg R=18.0 mm concave 90 deg banked
         U-turns (zero geodesic curvature!), and 16 deg swept North/South Ring-2 illumination arms
       * 12.6 mm internal light & wiring cavity (Z = 2.4 .. 15.0 mm; wide 7.9 mm beam spread below city!)
       * NW heat-shrink strain-relief entry ramp + wire routing guide posts + support-free
         45-deg-peaked rear cable exit tunnel at 12 o'clock (8.0 x 7.6 mm, Z = 2.4 .. 10.0 mm)
       * 4.0 mm wide internal support ledge at Z = 15.0 mm + 12 o'clock anti-rotation alignment key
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
CAVITY_H = 12.6              # Light & wiring cavity height (Z = 2.4 .. 15.0 mm -> wide 7.9 mm light cone under S & Y!)
Z_LEDGE = BASE_FLOOR_T + CAVITY_H  # 15.0 mm (top of internal shelf; underside of Layer 2 city disc)
Z_CITY_BOT = Z_LEDGE         # 15.0 mm (city disc rests directly on the Z = 15.0 mm circular ledge!)
WALL_ABOVE_CITY = 19.5       # Outer high wall rises 19.5 mm above city bottom plane
RIM_TOTAL_H = Z_CITY_BOT + WALL_ABOVE_CITY  # 34.5 mm total height of Layer 1 outer wall
RIM_CHAMFER = 1.1            # Clean outer top bevel on Layer 1 high wall

# Anti-rotation alignment key at 12 o'clock (X = 0, Y = +R_INNER_RIM)
KEY_W = 3.2                  # Key width on Layer 1 inner wall
KEY_DEPTH = 1.6              # Key radial protrusion inward
NOTCH_W = KEY_W + 0.40       # 3.6 mm mating notch on Layer 2 city disc (0.20 mm/side clearance)
NOTCH_DEPTH = KEY_DEPTH + 0.25

# Power cable exit channel at 12 o'clock rear (between Layer 1 floor & Layer 2 city disc)
# 10.0 mm wide x 10.2 mm tall (5.2 mm straight sides + 45-deg peaked roof, Z = 2.4..12.6 mm < 15.0 mm)
# -> 5mm COB strip + bulky ~6.5-7.5mm x 4.5mm heat-shrink sleeve thread in effortlessly from outside!
WIRE_EXIT_W = 10.0           # Generous width for 5mm COB strip + white heat-shrink solder joint
WIRE_EXIT_SIDE_H = 5.2       # Vertical side height before 45-deg roof (+5.0 mm -> Z_top = 12.6 mm, 2.4 mm under ledge)

# 5V 5mm 0.5m COB LED Strip — Banked S-Track Parameters (all in mm)
COB_STRIP_W = 5.0            # Nominal COB LED strip width
COB_STRIP_T = 1.6            # Nominal COB LED strip thickness (FPC + phosphor + 3M adhesive)
TRACK_SLOT_W = 5.6           # Channel width (+0.30 mm clearance/side so 5.0mm strip seats without binding)
TRACK_RIM_W = 0.85           # Guide rim width along +/-b
TRACK_WALL_T = 2.4           # Backing wall thickness behind strip along -n
TRACK_Z_CENTER = 5.4         # Constant ribbon centerline Z (flat bed Z=5.4; vert slot Z=2.6..8.2; peak Z=9.05 < 15.0)
S_X_WEST = -88.0             # West turn tangent directly past S (-88.0..-68.6) -> S fully lit!
S_X_EAST = +84.0             # East turn tangent directly past Y (+61.7..+82.4) -> Y fully lit!
S_R = 18.0                   # Banked U-turn centerline radius (R=18mm > 15mm COB spec; fits inside R_LEDGE_IN=112.8)
S_ARM_TILT_DEG = 16.0        # Gentle diagonal sweep of North & South arms to hug Ring 2 (12 & 6 o'clock hero slabs!)
S_TWIST_LEN = 24.0           # Smooth C1 helicoid twist ramp length (0 deg <-> 90 deg; 1.84% peak edge strain)
S_TARGET_LEN = 500.0         # Exact nominal 0.5m COB LED strip length
S_TAIL_MARGIN = 8.0          # Open flat runoff past 500mm at SE tail for strip-length tolerance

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
# 3. LAYER 1: BASE HOUSING + BANKED S-TRACK FOR 5V 5MM 0.5M COB LED STRIP
# =============================================================================
def _ease_twist(t: float, blend: float = 0.15) -> float:
    """C1-smooth linear-with-quadratic-fillets ease on [0, 1]. Max slope = 1/(1-blend) = 1.1765."""
    t = max(0.0, min(1.0, float(t)))
    a = blend
    if t < a:
        return (t * t) / (2.0 * a * (1.0 - a))
    if t <= 1.0 - a:
        return (t - 0.5 * a) / (1.0 - a)
    u = 1.0 - t
    return 1.0 - (u * u) / (2.0 * a * (1.0 - a))


def _s_track_geometry_params():
    alpha = math.radians(S_ARM_TILT_DEG)
    ca, sa = math.cos(alpha), math.sin(alpha)
    turn_rad = math.pi - alpha               # 164 deg banked arc
    l_uturn = S_R * turn_rad                 # 51.5221 mm each
    l_center = S_X_EAST - S_X_WEST           # 172.0 mm
    l_arm = (S_TARGET_LEN - l_center - 2.0 * l_uturn) / 2.0  # 112.4779 mm each

    # East U-turn (center = (S_X_EAST, +S_R), CW from theta = pi/2 - alpha down to -pi/2)
    e_in_x = S_X_EAST + S_R * sa
    e_in_y = S_R + S_R * ca
    # North arm runs along T_arm = (+ca, -sa) from n_start to (e_in_x, e_in_y)
    n_start_x = e_in_x - l_arm * ca
    n_start_y = e_in_y + l_arm * sa

    # West U-turn (center = (S_X_WEST, -S_R), CCW from theta = +pi/2 up to 3*pi/2 - alpha)
    w_out_x = S_X_WEST - S_R * sa
    w_out_y = -S_R - S_R * ca
    # South arm runs along T_arm = (+ca, -sa) from (w_out_x, w_out_y) to s_end_500 (+ tail)
    s_end_500_x = w_out_x + l_arm * ca
    s_end_500_y = w_out_y - l_arm * sa

    return {
        "x_w": S_X_WEST,
        "x_e": S_X_EAST,
        "alpha": alpha,
        "ca": ca,
        "sa": sa,
        "turn_rad": turn_rad,
        "l_uturn": l_uturn,
        "l_center": l_center,
        "l_arm": l_arm,
        "e_in": (e_in_x, e_in_y),
        "n_start": (n_start_x, n_start_y),
        "w_out": (w_out_x, w_out_y),
        "s_end_500": (s_end_500_x, s_end_500_y),
        "s_total": S_TARGET_LEN + S_TAIL_MARGIN,
    }


def sample_banked_s_track(include_tail: bool = True):
    """
    Sample the continuous 500 mm extended-center banked S-shaped COB strip path (NW start -> SE end):
      Seg 1 (North arm, 16 deg): NW (-19.2, +66.3) -> NE (+89.0, +35.3), flat 0 deg then ramps 0 -> +90 deg
      Seg 2 (East U-turn):       CW 164 deg arc around (+84, +18), R=18 mm, constant +90 deg (shines into Y V-arms!)
      Seg 3 (Center leg, Y=0):   (+84, 0) -> (-88, 0), ramps +90->0 -> 124mm flat under STAR•CITY -> 0->-90 deg
      Seg 4 (West U-turn):       CCW 164 deg arc around (-88, -18), R=18 mm, constant -90 deg (shines into S portals!)
      Seg 5 (South arm, 16 deg): SW (-93.0, -35.3) -> SE (+15.2, -66.3) [+8mm runoff], ramps -90->0 then flat

    Frame convention at each station:
      T = (tx, ty, 0)         unit tangent in XY
      L = (-ty, tx, 0)        horizontal left normal (U x T)
      b = cos(phi)*L + sin(phi)*U   transverse ribbon width axis
      n = cos(phi)*U - sin(phi)*L   emitting face normal (+Z when phi=0, concave inward on both turns!)
      Geodesic curvature kappa_g = kappa * cos(phi) == 0.0 IDENTICALLY everywhere!
    """
    p = _s_track_geometry_params()
    x_w, x_e = p["x_w"], p["x_e"]
    alpha, ca, sa = p["alpha"], p["ca"], p["sa"]
    l_arm, l_uturn, l_center = p["l_arm"], p["l_uturn"], p["l_center"]
    n_sx, n_sy = p["n_start"]
    w_ox, w_oy = p["w_out"]
    l_tw = S_TWIST_LEN
    half_pi = math.pi / 2.0

    s1 = l_arm
    s2 = s1 + l_uturn
    s3 = s2 + l_center
    s4 = s3 + l_uturn
    s5 = S_TARGET_LEN + (S_TAIL_MARGIN if include_tail else 0.0)

    knots = [
        (0.0,            s1 - l_tw,     1.6),   # North flat
        (s1 - l_tw,      s1,            0.55),  # North -> East twist ramp (0 -> +90)
        (s1,             s2,            0.85),  # East 164-deg banked U-turn (+90)
        (s2,             s2 + l_tw,     0.55),  # East -> Center un-twist ramp (+90 -> 0)
        (s2 + l_tw,      s3 - l_tw,     1.6),   # Center dead-flat (124 mm under T1 A R • C I T2!)
        (s3 - l_tw,      s3,            0.55),  # Center -> West twist ramp (0 -> -90)
        (s3,             s4,            0.85),  # West 164-deg banked U-turn (-90)
        (s4,             s4 + l_tw,     0.55),  # West -> South un-twist ramp (-90 -> 0)
        (s4 + l_tw,      s5,            1.6),   # South flat (+ tail runoff)
    ]

    s_vals = []
    for a, b, step in knots:
        if b <= a + 1e-6:
            continue
        n_seg = max(2, int(math.ceil((b - a) / step)))
        pts = np.linspace(a, b, n_seg + 1)
        if s_vals:
            pts = pts[1:]
        s_vals.extend(pts.tolist())

    stations = []
    for s in s_vals:
        if s <= s1 + 1e-9:
            # Seg 1: North swept arm heading (+ca, -sa)
            x = n_sx + s * ca
            y = n_sy - s * sa
            tx, ty = ca, -sa
            kappa = 0.0
            if s <= s1 - l_tw:
                phi = 0.0
            else:
                phi = +half_pi * _ease_twist((s - (s1 - l_tw)) / l_tw)
        elif s <= s2 + 1e-9:
            # Seg 2: East CW 164-deg banked U-turn around (x_e, +S_R)
            u = (s - s1) / S_R
            theta = (half_pi - alpha) - u
            x = x_e + S_R * math.cos(theta)
            y = +S_R + S_R * math.sin(theta)
            tx, ty = math.sin(theta), -math.cos(theta)
            kappa = -1.0 / S_R
            phi = +half_pi
        elif s <= s3 + 1e-9:
            # Seg 3: Center leg heading West (-1, 0) along Y = 0 from x_e to x_w
            u = s - s2
            x = x_e - u
            y = 0.0
            tx, ty = -1.0, 0.0
            kappa = 0.0
            if u < l_tw:
                phi = +half_pi * (1.0 - _ease_twist(u / l_tw))
            elif u <= l_center - l_tw:
                phi = 0.0
            else:
                phi = -half_pi * _ease_twist((u - (l_center - l_tw)) / l_tw)
        elif s <= s4 + 1e-9:
            # Seg 4: West CCW 164-deg banked U-turn around (x_w, -S_R)
            u = (s - s3) / S_R
            theta = half_pi + u
            x = x_w + S_R * math.cos(theta)
            y = -S_R + S_R * math.sin(theta)
            tx, ty = -math.sin(theta), math.cos(theta)
            kappa = +1.0 / S_R
            phi = -half_pi
        else:
            # Seg 5: South swept arm heading (+ca, -sa)
            u = s - s4
            x = w_ox + u * ca
            y = w_oy - u * sa
            tx, ty = ca, -sa
            kappa = 0.0
            if u < l_tw:
                phi = -half_pi * (1.0 - _ease_twist(u / l_tw))
            else:
                phi = 0.0

        lx, ly = -ty, tx
        stations.append((s, x, y, tx, ty, lx, ly, phi, kappa))

    return stations


def _track_section_lz(phi: float, z_floor: float = BASE_FLOOR_T - 0.6):
    """
    Support-free 10-vertex cross-section in local (L, Z) at bank angle phi in [-pi/2, +pi/2].
    Returned in strictly CCW order in (L, Z) (so L x U = +T gives outward normals!).
    """
    wh = TRACK_SLOT_W / 2.0  # 2.8 mm
    wr = TRACK_RIM_W         # 0.85 mm
    tw = TRACK_WALL_T        # 2.6 mm
    zc = TRACK_Z_CENTER      # 5.6 mm
    c, s = math.cos(phi), math.sin(phi)

    # Side guide lip heights along +n:
    # Lower edge stays supported down to the floor; upper edge lip smoothly tapers to 0 by 40 deg
    # with dv >= dd * tan(|phi|) bevel so n_z >= 0 EVERYWHERE -> LITERALLY ZERO OVERHANGS (>45 deg)!
    lip_max = 1.05
    if phi >= 0.0:
        lip_a = lip_max
        t_up = min(1.0, abs(phi) / math.radians(40.0))
        lip_b = lip_max * ((1.0 - t_up) ** 2)
        dv_a = 0.08
        dv_b = max(0.08, min(wr * 0.75, lip_b * math.tan(min(abs(phi), math.radians(42.0))) + 0.08))
    else:
        lip_b = lip_max
        t_up = min(1.0, abs(phi) / math.radians(40.0))
        lip_a = lip_max * ((1.0 - t_up) ** 2)
        dv_b = 0.08
        dv_a = max(0.08, min(wr * 0.75, lip_a * math.tan(min(abs(phi), math.radians(42.0))) + 0.08))

    def q(v, d):
        return (v * c - d * s, zc + v * s + d * c)

    v0 = q(-(wh + wr), lip_a)
    v1 = q(-(wh + dv_a), lip_a)
    v2 = q(-wh, 0.0)
    v3 = q(+wh, 0.0)
    v4 = q(+(wh + dv_b), lip_b)
    v5 = q(+(wh + wr), lip_b)
    b0 = q(-(wh + wr), -tw)
    b5 = q(+(wh + wr), -tw)

    p0 = (v0[0], max(z_floor + 0.10, v0[1]))
    p1 = (v1[0], max(z_floor + 0.15, v1[1]))
    p2 = (v2[0], max(z_floor + 0.20, v2[1]))
    p3 = (v3[0], max(z_floor + 0.20, v3[1]))
    p4 = (v4[0], max(z_floor + 0.15, v4[1]))
    p5 = (v5[0], max(z_floor + 0.10, v5[1]))

    # Backing shoulders drop cleanly straight down to z_floor (0 deg vertical walls!)
    p6_l = max(p5[0] + 0.05, b5[0])
    p6_z = max(z_floor + 0.10, b5[1])
    p9_l = min(p0[0] - 0.05, b0[0])
    p9_z = max(z_floor + 0.10, b0[1])

    p6 = (p6_l, p6_z)
    p7 = (p6_l, z_floor)
    p8 = (p9_l, z_floor)
    p9 = (p9_l, p9_z)

    # CW order along top -> reverse to strictly CCW in (L, Z)
    pts_ccw = list(reversed([p0, p1, p2, p3, p4, p5, p6, p7, p8, p9]))
    # Sanity check positive area
    area2 = 0.0
    n_pts = len(pts_ccw)
    for k in range(n_pts):
        x0, y0 = pts_ccw[k]
        x1, y1 = pts_ccw[(k + 1) % n_pts]
        area2 += x0 * y1 - x1 * y0
    assert area2 > 1.0, f"Degenerate track section at phi={math.degrees(phi):.1f} deg (area2={area2})"
    return pts_ccw


def build_banked_s_track_solid():
    """Build watertight Manifold solid of the 500 mm banked S-track + NE heat-shrink ramp."""
    stations = sample_banked_s_track(include_tail=True)
    n_st = len(stations)
    n_sec = 10

    verts = []
    for (_, x, y, _tx, _ty, lx, ly, phi, _kappa) in stations:
        sec_lz = _track_section_lz(phi)
        for (l_val, z_val) in sec_lz:
            verts.append([x + l_val * lx, y + l_val * ly, z_val])

    # Cap centroids (start i=0 and end i=n_st-1) — both flat sections (phi=0) where section is star-shaped
    c0_xy = np.mean(verts[:n_sec], axis=0)
    c1_xy = np.mean(verts[(n_st - 1) * n_sec:n_st * n_sec], axis=0)
    idx_c0 = len(verts)
    verts.append(c0_xy.tolist())
    idx_c1 = len(verts)
    verts.append(c1_xy.tolist())

    tris = []
    # Side quad strip: CCW in (L, Z) + marching along +T => outward normal is (k->k+1) x (+T)
    for i in range(n_st - 1):
        base0 = i * n_sec
        base1 = (i + 1) * n_sec
        for k in range(n_sec):
            kn = (k + 1) % n_sec
            v00 = base0 + k
            v01 = base0 + kn
            v10 = base1 + k
            v11 = base1 + kn
            tris.append([v00, v01, v11])
            tris.append([v00, v11, v10])

    # Start cap (outward normal -T -> CW in (L, Z))
    for k in range(n_sec):
        kn = (k + 1) % n_sec
        tris.append([idx_c0, kn, k])

    # End cap (outward normal +T -> CCW in (L, Z))
    base_end = (n_st - 1) * n_sec
    for k in range(n_sec):
        kn = (k + 1) % n_sec
        tris.append([idx_c1, base_end + k, base_end + kn])

    track_man = m3d.Manifold(
        m3d.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(tris, dtype=np.uint32),
        )
    )
    assert track_man.status() == m3d.Error.NoError and track_man.volume() > 0, (
        f"Banked S-track mesh error: status={track_man.status()}, vol={track_man.volume()}"
    )

    # Verify differential geometry metrics for the exact 500 mm COB strip
    st_500 = sample_banked_s_track(include_tail=False)
    max_kg = max(abs(k * math.cos(phi)) for (*_, phi, k) in st_500)
    # Compute actual 3D edge lengths (v = +/- 2.5 mm) vs centerline (v = 0)
    pts_c, pts_l, pts_r = [], [], []
    for (_, x, y, _tx, _ty, lx, ly, phi, _k) in st_500:
        c, s = math.cos(phi), math.sin(phi)
        bx, by, bz = c * lx, c * ly, s
        pts_c.append([x, y, TRACK_Z_CENTER])
        pts_l.append([x + 2.5 * bx, y + 2.5 * by, TRACK_Z_CENTER + 2.5 * bz])
        pts_r.append([x - 2.5 * bx, y - 2.5 * by, TRACK_Z_CENTER - 2.5 * bz])
    pts_c, pts_l, pts_r = np.array(pts_c), np.array(pts_l), np.array(pts_r)
    ds_c = np.linalg.norm(np.diff(pts_c, axis=0), axis=1)
    ds_l = np.linalg.norm(np.diff(pts_l, axis=0), axis=1)
    ds_r = np.linalg.norm(np.diff(pts_r, axis=0), axis=1)
    len_c = float(ds_c.sum())
    len_l = float(ds_l.sum())
    len_r = float(ds_r.sum())
    max_strain = float(max(np.max(np.abs(ds_l / ds_c - 1.0)), np.max(np.abs(ds_r / ds_c - 1.0))))
    print(
        f"    [S-Track] L_center={len_c:.2f} mm | L_edge_L={len_l:.2f} mm | L_edge_R={len_r:.2f} mm | "
        f"max |kappa_g|={max_kg:.6f} mm^-1 | peak twist strain={max_strain * 100:.2f}%"
    )

    # NW heat-shrink strain-relief entry ramp (sloping gently from Z=5.4 mm at n_start down to floor Z=2.4 mm over 15 mm!)
    p = _s_track_geometry_params()
    n_sx, n_sy = p["n_start"]
    arm_deg = -S_ARM_TILT_DEG  # North arm direction is (+cos 16, -sin 16) -> angle = -16 deg
    ramp_len = 15.0
    ramp_half_w = 4.1  # 8.2 mm trough width fits even plump 6.5-7.5 mm white heat-shrink cleanly
    wall_t = 1.1
    z_bot = BASE_FLOOR_T - 0.5
    # Build in local X in [-ramp_len, +0.5] (where X=0 is n_start), then rotate by arm_deg & translate to n_start!
    bed_xz = [(-ramp_len, z_bot), (0.5, z_bot), (0.5, TRACK_Z_CENTER), (-ramp_len, BASE_FLOOR_T + 0.05)]
    side_xz = [(-ramp_len, z_bot), (0.5, z_bot), (0.5, TRACK_Z_CENTER + 1.05), (-ramp_len, BASE_FLOOR_T + 1.2)]
    ramp_local = batch_add([
        prism_from_x_profile(bed_xz, -ramp_half_w, +ramp_half_w),
        prism_from_x_profile(side_xz, +ramp_half_w - 0.05, +ramp_half_w + wall_t),
        prism_from_x_profile(side_xz, -ramp_half_w - wall_t, -ramp_half_w + 0.05),
    ])
    ramp_world = ramp_local.rotate([0.0, 0.0, arm_deg]).translate([n_sx, n_sy, 0.0])

    full_track = batch_add([track_man, ramp_world])

    # Crisp 500 mm reference tick notches on the side guide lips at SE s_end_500
    e500_x, e500_y = p["s_end_500"]
    tick_cut = box_centered(e500_x, e500_y, TRACK_Z_CENTER + 0.05, 0.9, 8.4, 2.0, arm_deg)
    return full_track - tick_cut


def build_cob_strip_mesh(emitting_only: bool = False) -> trimesh.Trimesh:
    """
    Build exact 3D mesh of the 500.0 mm x 5.0 mm x 1.6 mm banked COB LED strip sitting in the S-track.
      - emitting_only=True:  returns only the 4.0 mm wide luminous phosphor top face (for Mitsuba area emitter)
      - emitting_only=False: returns the full 5.0 mm wide x 1.6 mm thick 3D ribbon (for WebGL / visual preview)
    """
    stations = sample_banked_s_track(include_tail=False)
    n_st = len(stations)

    if emitting_only:
        hw = 2.0  # 4.0 mm wide glowing COB phosphor band on 5.0 mm FPC
        d_emit = 0.05 + COB_STRIP_T + 0.12
        verts, tris = [], []
        for (_, x, y, _tx, _ty, lx, ly, phi, _k) in stations:
            c, s = math.cos(phi), math.sin(phi)
            bx, by, bz = c * lx, c * ly, s
            nx, ny, nz = -s * lx, -s * ly, c
            p_neg = [x - hw * bx + d_emit * nx, y - hw * by + d_emit * ny, TRACK_Z_CENTER - hw * bz + d_emit * nz]
            p_pos = [x + hw * bx + d_emit * nx, y + hw * by + d_emit * ny, TRACK_Z_CENTER + hw * bz + d_emit * nz]
            verts.append(p_neg)
            verts.append(p_pos)
        for i in range(n_st - 1):
            a0, b0 = 2 * i, 2 * i + 1
            a1, b1 = 2 * (i + 1), 2 * (i + 1) + 1
            # Emitting normal = +n = T x b -> (a0 -> a1) x (a0 -> b0) = (+T) x (+b) = +n!
            tris.append([a0, a1, b1])
            tris.append([a0, b1, b0])
        return trimesh.Trimesh(vertices=np.asarray(verts, dtype=np.float64), faces=np.asarray(tris, dtype=np.int64), process=False)

    hw = COB_STRIP_W / 2.0
    d0, d1 = 0.05, 0.05 + COB_STRIP_T
    # 4-vertex CCW rect in (v, d): (-hw, d0) -> (+hw, d0) -> (+hw, d1) -> (-hw, d1)
    # Wait: (b x n = +T), so CCW in (b, n) has normal +T!
    sec_vd = [(-hw, d0), (+hw, d0), (+hw, d1), (-hw, d1)]
    verts, tris = [], []
    for (_, x, y, _tx, _ty, lx, ly, phi, _k) in stations:
        c, s = math.cos(phi), math.sin(phi)
        bx, by, bz = c * lx, c * ly, s
        nx, ny, nz = -s * lx, -s * ly, c
        for v_val, d_val in sec_vd:
            verts.append([
                x + v_val * bx + d_val * nx,
                y + v_val * by + d_val * ny,
                TRACK_Z_CENTER + v_val * bz + d_val * nz,
            ])
    for i in range(n_st - 1):
        b0 = i * 4
        b1 = (i + 1) * 4
        for k in range(4):
            kn = (k + 1) % 4
            tris.append([b0 + k, b0 + kn, b1 + kn])
            tris.append([b0 + k, b1 + kn, b1 + k])
    # End caps
    tris.extend([[0, 2, 1], [0, 3, 2]])
    be = (n_st - 1) * 4
    tris.extend([[be, be + 1, be + 2], [be, be + 2, be + 3]])
    return trimesh.Trimesh(vertices=np.asarray(verts, dtype=np.float64), faces=np.asarray(tris, dtype=np.int64), process=False)


def build_layer1_base_housing():
    """
    Part 1 (Matte Charcoal PLA):
      - Solid 2.4 mm floor + full-height Ø248.0 x 31.5 mm smooth outer circular wall
      - 4.0 mm wide internal support ledge at Z = 12.0 mm supporting Layer 2 city disc
      - 500 mm banked S-shaped COB LED track (5.6 mm slot, 0 deg straightaways, 30 mm helicoid
        twist ramps, 90 deg concave R=27 mm banked U-turns, NE heat-shrink ramp, SW 8mm runoff)
      - Power cable routing guide posts + support-free 45-deg-peaked 8.0 x 7.6 mm cable exit tunnel
        at 12 o'clock rear (Z = 2.4 .. 10.0 mm, passes 5mm COB strip + heat-shrink from outside-in!)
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

    # 4. 500 mm Banked S-Track for 5V 5mm 0.5m COB LED Strip (zero geodesic curvature, 100% support-free!)
    adds.append(build_banked_s_track_solid())

    # 5. Internal wire-routing guide posts (smoothly curve white USB cable from NW heat-shrink ramp to 12 o'clock exit!)
    #    All guide posts stay at Z = 2.4 .. 6.8 mm, well below Z_LEDGE = 15.0 mm!
    for wx, wy, ang in [(-38.0, 82.0, 22.0), (-20.0, 99.0, 52.0)]:
        # Pair of low cable guide posts (clear gap 5.6 mm between posts for ~3.5 mm round USB wire)
        for off in (-3.7, 3.7):
            rad = math.radians(ang)
            px = wx + off * math.cos(rad)
            py = wy + off * math.sin(rad)
            adds.append(box_centered(px, py, BASE_FLOOR_T - 0.1, 1.8, 4.8, 4.4, ang))

    # 6. 12 o'clock anti-rotation alignment key (Z = 12.0 .. 15.5 mm, strictly above wire tunnel!)
    #    Locks Layer 2 (city) cleanly so STAR • CITY aligns straight over the Center leg of the S-track!
    adds.append(box(-KEY_W / 2.0, R_INNER_RIM - KEY_DEPTH, Z_LEDGE - 0.2,
                     KEY_W / 2.0, R_INNER_RIM + 0.6, Z_CITY_BOT + 3.5))

    # 7. Support-free 45-degree-peaked rear cable exit tunnel at 12 o'clock (X = 0, Y = +111..126 mm)!
    #    8.0 mm wide x 7.6 mm tall (Z = 2.4 .. 10.0 mm, leaving 2.0 mm solid bridge under Z_LEDGE = 12.0 mm)
    #    so the 5 mm COB strip + ~6.2 mm white heat-shrink sleeve thread in smoothly from outside!
    hw = WIRE_EXIT_W / 2.0          # 4.0 mm
    z_b = BASE_FLOOR_T              # 2.4 mm
    z_m = z_b + WIRE_EXIT_SIDE_H    # 6.0 mm
    z_t = z_m + hw                  # 10.0 mm (45-deg pitched roof -> 100% support-free bridging!)
    wire_tunnel = prism_from_x_profile(
        [(-hw, z_b), (hw, z_b), (hw, z_m), (0.0, z_t), (-hw, z_m)],
        R_LEDGE_IN - 2.0,
        R_OUTER + 2.0,
    )
    cuts.append(wire_tunnel)
    # Wider inner wire relief notch through the internal ledge (so wire bends smoothly without kinking)
    cuts.append(box(-7.0, R_LEDGE_IN - 2.0, BASE_FLOOR_T, 7.0, R_INNER_RIM - 0.4, Z_LEDGE - 2.4))

    solid = batch_add(adds)
    hollow = batch_add(cuts)
    return (solid - hollow) ^ cyl_z(0.0, 0.0, 0.0, RIM_TOTAL_H + 1.0, R_OUTER + 1.0, segs=128)


# =============================================================================
# 4. AUTHENTIC SOVIET BRUTALIST & KHRUSHCHYOVKA ARCHITECTURAL ENGINE (LAYER 2)
# =============================================================================
def pierce_sheer_windows(
    cuts, cx, cy, angle_deg, w, d, z_start, z_cav_top, lit_sides, rng,
    base_slots=True, window_density=0.85, n_sections=None, win_h=1.85, floor_pitch=3.45
):
    cav_w = w - 2.0 * OPAQUE_WALL_T
    cav_d = d - 2.0 * OPAQUE_WALL_T
    if cav_w < 1.4 or cav_d < 1.4 or z_cav_top < z_start + 2.2:
        return

    # Street-level base portals (Z = 3.0 .. 5.8 mm)
    z_slot_b = BASE_T
    z_slot_h = 2.85

    # Crisp uniform Soviet horizontal window bands
    tiers = []
    zc = z_start + (3.6 if base_slots else 1.0)
    while zc + win_h <= z_cav_top - 0.7:
        tiers.append((zc, zc + win_h))
        zc += floor_pitch

    pierce_d = OPAQUE_WALL_T + 2.2

    for side in lit_sides:
        if side in (-1, 1):
            usable = cav_w - 0.35
            if usable < 1.2:
                continue
            n_bays = max(1, int(usable // 3.1))
            pitch = usable / n_bays
            win_w = min(1.55, max(1.15, pitch * 0.50))
            slot_w = min(1.95, max(1.25, pitch * 0.56))
            y_mid = side * (d / 2.0 - OPAQUE_WALL_T / 2.0)

            if base_slots and z_cav_top >= z_start + 2.5:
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
            # If modular pod'yezd sections are given, align window bays cleanly between pilasters!
            if n_sections is not None and n_sections >= 2:
                sec_len = d / n_sections
                bay_ys = []
                for si in range(n_sections):
                    y_s0 = -d / 2.0 + si * sec_len
                    y_s1 = y_s0 + sec_len
                    # Clamp to cavity interior (stay clear of end walls + pilasters)
                    lo = max(y_s0 + 0.65, -cav_d / 2.0 + 0.25)
                    hi = min(y_s1 - 0.65,  cav_d / 2.0 - 0.25)
                    span = hi - lo
                    if span >= 1.15:
                        sub = 2 if span >= 5.4 else 1
                        sp = span / sub
                        for k in range(sub):
                            bay_ys.append((lo + (k + 0.5) * sp, min(1.55, max(1.15, sp * 0.54))))
            else:
                n_bays = max(1, int(usable // 3.1))
                pitch = usable / n_bays
                w_nom = min(1.55, max(1.15, pitch * 0.52))
                bay_ys = [(-usable / 2.0 + (bi + 0.5) * pitch, w_nom) for bi in range(n_bays)]

            x_mid = s_sign * (w / 2.0 - OPAQUE_WALL_T / 2.0)

            if base_slots and z_cav_top >= z_start + 2.5:
                for by, bw_loc in bay_ys:
                    slot_w = min(1.90, bw_loc * 1.15)
                    cuts.append(box_centered(x_mid, by, z_slot_b, pierce_d, slot_w, z_slot_h, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))

            for zb, zt in tiers:
                for by, bw_loc in bay_ys:
                    if rng.random() > window_density:
                        continue
                    cuts.append(box_centered(x_mid, by, zb, pierce_d, bw_loc, zt - zb, 0.0)
                                .rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))


def _place_local(adds, parts, cx, cy, angle_deg):
    for p in parts:
        if p is not None:
            adds.append(p.rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0]))


def add_soviet_panel_roof(adds, cx, cy, z_roof, w, d, angle_deg, rng, roof_style="panel_flat", n_sec=3):
    """
    Authentic Soviet Khrushchyovka / Brezhnevka roofline details (100% solid & support-free):
      - 'gable':      Classic 5-story Khrushchyovka shallow-pitched gable ridge + firewall section ribs + vent stacks
      - 'panel_flat': Flat Soviet panelka roof with modular section pads, dark expansion seams & elevator headhouses
      - 'stair_core': Panel roof + rhythmic rooftop elevator/stairwell machine rooms aligned to pod'yezd sections
    """
    if w < 3.4 or d < 3.4:
        return
    parts = []
    n_sec = max(2, min(5, int(n_sec)))
    sec_len = d / n_sec

    if roof_style == "gable":
        # Low longitudinal pitched Khrushchyovka concrete ridge (22-28 deg -> zero overhang!)
        hw = max(1.2, (w - 0.55) / 2.0)
        ridge_h = min(1.45, max(0.95, hw * 0.48))
        xz_ridge = [(-hw, z_roof - 0.15), (hw, z_roof - 0.15), (0.0, z_roof + ridge_h)]
        parts.append(prism_from_x_profile(xz_ridge, -d / 2.0 + 0.35, d / 2.0 - 0.35))
        # Crisp transverse firewall / expansion-joint ribs dividing the gable into Soviet sections
        for si in range(1, n_sec):
            ys = -d / 2.0 + si * sec_len
            parts.append(box_centered(0.0, ys, z_roof - 0.1, w - 0.25, 0.72, ridge_h + 0.32, 0.0))
        # Rhythmic chimney / ventilation duct boxes along the ridge (classic Khrushchyovka!)
        for si in range(n_sec):
            ym = -d / 2.0 + (si + 0.5) * sec_len
            if si % 2 == 0 or n_sec <= 3:
                parts.append(box_centered(0.0, ym, z_roof + ridge_h * 0.45, 1.15, 1.35, ridge_h * 0.55 + 0.85, 0.0))

    elif roof_style == "stair_core":
        # Raised modular roof panels with crisp 0.75 mm transverse shadow seams
        for si in range(n_sec):
            ym = -d / 2.0 + (si + 0.5) * sec_len
            parts.append(box_centered(0.0, ym, z_roof - 0.15, w - 0.35, max(1.2, sec_len - 0.78), 0.62, 0.0))
        # Symmetrical rooftop elevator/stairwell headhouses (лифтовая шахта) at each section
        for si in range(n_sec):
            ym = -d / 2.0 + (si + 0.5) * sec_len
            if n_sec <= 3 or (si % 2 == 0) or (si == n_sec - 1):
                parts.append(box_centered(w * 0.06, ym, z_roof + 0.25, min(2.4, w * 0.46), min(2.2, sec_len * 0.44), rng.uniform(1.1, 1.65), 0.0))

    else:  # "panel_flat"
        # Clean Soviet perimeter parapet + segmented concrete roof bays + twin elevator penthouses
        rim = 0.68
        for sx in (-1.0, 1.0):
            parts.append(box_centered(sx * (w / 2.0 - rim / 2.0), 0.0, z_roof - 0.1, rim, d, 0.68, 0.0))
        for sy in (-1.0, 1.0):
            parts.append(box_centered(0.0, sy * (d / 2.0 - rim / 2.0), z_roof - 0.1, w, rim, 0.68, 0.0))
        # Transverse raised panel bays with dark expansion seams (super legible from overhead!)
        inner_w = max(1.4, w - 2.0 * rim - 0.35)
        for si in range(n_sec):
            ym = -d / 2.0 + (si + 0.5) * sec_len
            bay_d = max(1.0, sec_len - 0.85)
            if abs(ym) + bay_d / 2.0 < d / 2.0 - rim + 0.1:
                parts.append(box_centered(0.0, ym, z_roof - 0.1, inner_w, bay_d, 0.42, 0.0))
        # 2 symmetric elevator headhouses (or 1 central on short slabs)
        if d >= 13.0:
            for frac in (-0.27, 0.27):
                parts.append(box_centered(0.0, frac * d, z_roof - 0.1, min(2.5, w * 0.48), 2.3, rng.uniform(1.2, 1.85), 0.0))
        else:
            parts.append(box_centered(0.0, 0.0, z_roof - 0.1, min(2.4, w * 0.48), min(2.4, d * 0.34), rng.uniform(1.1, 1.6), 0.0))

    _place_local(adds, parts, cx, cy, angle_deg)


def mod_khrushchyovka(
    adds, cuts, cx, cy, angle_deg, w, d, h, rng,
    lit=True, lit_sides=(2, -2, -1, 1), roof_style="gable",
    stair_side=0, podium=True, base_slots=True, window_density=0.88, win_rng=None
):
    """
    Iconic Soviet 5-story prefab panel housing block (赫鲁晓夫楼 / Хрущёвка):
      - Long slender bar (w ~ 5.4..6.2 mm, d ~ 13..24 mm, aspect ratio 2.5:1 to 4:1)
      - Full-height vertical concrete panel pilasters dividing into modular pod'yezd sections
      - Optional full-height protruding entrance/stairwell cores along one flank (zero overhang!)
      - Authentic shallow-gable OR segmented panel-flat roof with transverse seams & vents
      - 100% single straight vertical hollow shaft -> ZERO mid-air overhang rings!
    """
    z_curb = BASE_T + CURB_H
    n_sec = max(2, min(5, int(round(d / 4.8))))
    sec_len = d / n_sec

    local_adds = []
    if podium:
        local_adds.append(box_centered(0.0, 0.0, 0.0, w + 0.9, d + 0.9, z_curb, 0.0))
    local_adds.append(box_centered(0.0, 0.0, 0.0, w, d, h, 0.0))

    # Full-height vertical precast concrete panel pilasters at every section seam (zero overhang!)
    for si in range(1, n_sec):
        ys = -d / 2.0 + si * sec_len
        local_adds.append(box_centered(0.0, ys, 0.0, w + 0.72, 0.78, h, 0.0))

    # Optional Soviet exterior stairwell / pod'yezd vertical cores (stair_side in {-1, +1})
    if stair_side in (-1, 1) and d >= 12.0:
        core_count = 2 if d < 18.5 else 3
        for ci in range(core_count):
            frac = (-0.28 + 0.56 * ci / max(1, core_count - 1)) if core_count > 1 else 0.0
            local_adds.append(box_centered(
                stair_side * (w / 2.0 + 0.28), frac * d, 0.0,
                0.92, 1.95, h + 0.95, 0.0
            ))

    _place_local(adds, local_adds, cx, cy, angle_deg)
    add_soviet_panel_roof(adds, cx, cy, h, w, d, angle_deg, rng, roof_style=roof_style, n_sec=n_sec)

    if lit:
        w_rng = rng if win_rng is None else win_rng
        cw, cd = w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
        z_cav = h - ROOF_OPAQUE_T
        if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.2:
            cuts.append(box_centered(cx, cy, -0.5, cw, cd, z_cav + 0.5, angle_deg))
            pierce_sheer_windows(
                cuts, cx, cy, angle_deg, w, d, z_curb, z_cav, lit_sides, w_rng,
                base_slots=base_slots, window_density=window_density,
                n_sections=n_sec, win_h=1.75, floor_pitch=3.25
            )


def mod_brezhnevka_slab(
    adds, cuts, cx, cy, angle_deg, w, d, h, rng,
    lit=True, lit_sides=(2, -2, -1, 1), end_step=False, win_rng=None
):
    """
    Tall Late-Soviet Prefab Panel Tower Slab (勃列日涅夫高层板楼 / 巨型长条板楼):
      - Tall, commanding slender slab (w ~ 5.8..6.8 mm, d ~ 18..25 mm, h ~ 17..23 mm)
      - Bold transverse panel-section roof bays, perimeter parapet, twin elevator headhouses
      - Full-height vertical concrete loggia/stairwell fins along the flanks (zero overhang!)
      - 100% single straight vertical hollow shaft -> ZERO mid-air overhang rings!
    """
    z_curb = BASE_T + CURB_H
    n_sec = max(3, min(5, int(round(d / 5.0))))
    sec_len = d / n_sec

    local_adds = [
        box_centered(0.0, 0.0, 0.0, w + 1.0, d + 1.0, z_curb, 0.0),
        box_centered(0.0, 0.0, 0.0, w, d, h, 0.0),
    ]
    # Crisp precast structural pilasters dividing sections
    for si in range(1, n_sec):
        ys = -d / 2.0 + si * sec_len
        local_adds.append(box_centered(0.0, ys, 0.0, w + 0.80, 0.85, h, 0.0))

    # Optional stepped top mechanical penthouse at outer end (solid cap -> zero overhang!)
    if end_step and d >= 16.0:
        sub_d = d * 0.30
        sub_h = h + rng.uniform(1.8, 2.8)
        local_adds.append(box_centered(0.0, (d - sub_d) * 0.45, h - 0.3, w * 0.90, sub_d, sub_h - h + 0.3, 0.0))
        local_adds.append(box_centered(0.0, (d - sub_d) * 0.45, sub_h - 0.1, w * 0.48, sub_d * 0.42, 1.35, 0.0))

    _place_local(adds, local_adds, cx, cy, angle_deg)
    add_soviet_panel_roof(adds, cx, cy, h, w, d, angle_deg, rng, roof_style="panel_flat", n_sec=n_sec)

    if lit:
        w_rng = rng if win_rng is None else win_rng
        cw, cd = w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
        z_cav = h - ROOF_OPAQUE_T
        if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.4:
            cuts.append(box_centered(cx, cy, -0.5, cw, cd, z_cav + 0.5, angle_deg))
            pierce_sheer_windows(
                cuts, cx, cy, angle_deg, w, d, z_curb, z_cav, lit_sides, w_rng,
                base_slots=True, window_density=0.88,
                n_sections=n_sec, win_h=1.85, floor_pitch=3.40
            )


def mod_soviet_courtyard(
    adds, cuts, cx, cy, angle_deg, span_w, span_d, h, rng,
    variant="U", wing_w=5.5, open_inner=True, lit_sides=(2, -2, -1, 1)
):
    """
    Authentic Soviet Constructivist / Mikrorayon Courtyard Complex (H / U / L / T shapes):
      - Built strictly from slender Soviet panel wings (wing_w ~ 5.4..5.8 mm), enclosing crisp courtyards!
      - Every wing gets an INDEPENDENT straight vertical light shaft separated by full-height
        OPAQUE_WALL_T (1.50 mm) load-bearing junction walls -> ZERO mid-air overhang rings!
    """
    z_curb = BASE_T + CURB_H
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def to_world(lx, ly):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)

    # Shared base plinth under courtyard wings
    adds.append(box_centered(cx, cy, 0.0, span_w + 0.9, span_d + 0.9, z_curb, angle_deg))

    if variant in ("U", "H"):
        x_off = (span_w - wing_w) / 2.0
        gap_x = span_w - 2.0 * wing_w
        # Left & Right parallel radial wings
        for sgn, dh in ((-1.0, 0.0), (1.0, -0.6)):
            wx, wy = to_world(sgn * x_off, 0.0)
            mod_khrushchyovka(
                adds, cuts, wx, wy, angle_deg, wing_w, span_d, h + dh, rng,
                lit=True, lit_sides=(2, -2, -1, 1),
                roof_style=("panel_flat" if variant == "H" else "stair_core"),
                podium=False, window_density=0.86
            )
        # Connecting crossbar wing (at outer end for U-open-inner, inner end for U-open-outer, or mid for H)
        bar_d = min(5.6, max(4.8, span_d * 0.30))
        if variant == "H":
            by_loc = 0.0
            h_bar = max(z_curb + 5.2, h * 0.80)
        else:
            by_loc = ((span_d - bar_d) / 2.0) if open_inner else (-(span_d - bar_d) / 2.0)
            h_bar = max(z_curb + 5.2, h * 0.86)
        bx, by = to_world(0.0, by_loc)
        bar_full_w = gap_x + 1.0  # overlaps cleanly into both side wings
        adds.append(box_centered(bx, by, 0.0, bar_full_w, bar_d, h_bar, angle_deg))
        add_soviet_panel_roof(adds, bx, by, h_bar, bar_full_w, bar_d, angle_deg, rng, roof_style="panel_flat", n_sec=2)
        # Hollow crossbar independently ONLY if gap_x provides >= 2.2 mm shaft after full 1.50 mm shear walls
        cw_b = gap_x - 2.0 * OPAQUE_WALL_T
        cd_b = bar_d - 2.0 * OPAQUE_WALL_T
        z_cb = h_bar - ROOF_OPAQUE_T
        if cw_b >= 2.2 and cd_b >= 2.2 and z_cb >= z_curb + 2.2:
            cuts.append(box_centered(bx, by, -0.5, cw_b, cd_b, z_cb + 0.5, angle_deg))
            pierce_sheer_windows(cuts, bx, by, angle_deg, gap_x, bar_d, z_curb, z_cb, (-1, 1), rng, base_slots=True, window_density=0.85)

    elif variant == "T":
        # Cruciform / T-shaped Soviet Research Institute: tall slender central spine + symmetrical crossbar wings
        spine_w = 5.8
        mod_brezhnevka_slab(adds, cuts, cx, cy, angle_deg, spine_w, span_d, h, rng, lit=True, lit_sides=(2, -2, -1, 1))
        bar_d = min(6.0, max(5.4, span_d * 0.32))
        by_loc = (span_d * 0.14) if open_inner else (-span_d * 0.14)
        h_bar = max(z_curb + 5.4, h * 0.78)
        arm_len = (span_w - spine_w) / 2.0
        for sgn in (-1.0, 1.0):
            ax_loc = sgn * (spine_w / 2.0 + arm_len / 2.0 - 0.25)
            aw = arm_len + 0.5
            ax, ay = to_world(ax_loc, by_loc)
            adds.append(box_centered(ax, ay, 0.0, aw, bar_d, h_bar, angle_deg))
            add_soviet_panel_roof(adds, ax, ay, h_bar, aw, bar_d, angle_deg, rng, roof_style="panel_flat", n_sec=2)
            # Independent vertical shaft starting OPAQUE_WALL_T strictly outside spine!
            cav_len = arm_len - 2.0 * OPAQUE_WALL_T
            cav_d = bar_d - 2.0 * OPAQUE_WALL_T
            z_cb = h_bar - ROOF_OPAQUE_T
            if cav_len >= 2.2 and cav_d >= 2.2 and z_cb >= z_curb + 2.2:
                cx_a = sgn * (spine_w / 2.0 + arm_len / 2.0)
                cax, cay = to_world(cx_a, by_loc)
                cuts.append(box_centered(cax, cay, -0.5, cav_len, cav_d, z_cb + 0.5, angle_deg))
                pierce_sheer_windows(
                    cuts, cax, cay, angle_deg, arm_len, bar_d, z_curb, z_cb,
                    (-1, 1, 2 if sgn > 0 else -2), rng, base_slots=True, window_density=0.84
                )

    else:  # "L" / Г-shaped Soviet corner courtyard block
        x_main = -(span_w - wing_w) / 2.0
        mx, my = to_world(x_main, 0.0)
        mod_khrushchyovka(
            adds, cuts, mx, my, angle_deg, wing_w, span_d, h, rng,
            lit=True, lit_sides=(2, -2, -1, 1), roof_style="stair_core",
            podium=False, window_density=0.88
        )
        wing2_len = span_w - wing_w
        wing2_d = min(5.8, max(5.4, span_d * 0.34))
        by_loc = ((span_d - wing2_d) / 2.0) if open_inner else (-(span_d - wing2_d) / 2.0)
        h2 = max(z_curb + 5.2, h * 0.78)
        w2_cx = -span_w / 2.0 + wing_w + wing2_len / 2.0 - 0.25
        wx2, wy2 = to_world(w2_cx, by_loc)
        adds.append(box_centered(wx2, wy2, 0.0, wing2_len + 0.5, wing2_d, h2, angle_deg))
        add_soviet_panel_roof(adds, wx2, wy2, h2, wing2_len + 0.5, wing2_d, angle_deg, rng, roof_style="gable", n_sec=2)
        cw2 = wing2_len - 2.0 * OPAQUE_WALL_T
        cd2 = wing2_d - 2.0 * OPAQUE_WALL_T
        z_c2 = h2 - ROOF_OPAQUE_T
        if cw2 >= 2.2 and cd2 >= 2.2 and z_c2 >= z_curb + 2.2:
            c2x_l = -span_w / 2.0 + wing_w + wing2_len / 2.0
            c2x, c2y = to_world(c2x_l, by_loc)
            cuts.append(box_centered(c2x, c2y, -0.5, cw2, cd2, z_c2 + 0.5, angle_deg))
            pierce_sheer_windows(cuts, c2x, c2y, angle_deg, wing2_len, wing2_d, z_curb, z_c2, (-1, 1, 2), rng, base_slots=True, window_density=0.84)


def mod_stalinist_hero(adds, cuts, cx, cy, angle_deg, w, d, h, rng):
    """
    12 o'clock Monumental Stalinist-Brutalist Soviet Space HQ Complex (斯大林阶梯主楼巨构):
      - Matches the unmistakable stepped multi-ribbed northern hero landmark directly above A-R
      - Deep central tall axial tower spine (h = 25.5 mm) flanked by 3 symmetric pairs of
        stepped concrete side wings/buttresses + transverse shadow joints + high crown cap
      - Hollowed via one deep straight central vertical shaft -> ZERO mid-air overhang rings!
    """
    z_curb = BASE_T + CURB_H
    spine_w = max(6.8, w * 0.54)
    wing_span = w
    h_wings = h * 0.68
    h_mid = h * 0.86

    local_adds = [
        box_centered(0.0, 0.0, 0.0, wing_span + 1.0, d + 1.0, z_curb, 0.0),
        # Tall central axial spine
        box_centered(0.0, 0.0, 0.0, spine_w, d, h_mid, 0.0),
        # Monumental stepped central crown rising above the spine (solid cap -> zero overhang!)
        box_centered(0.0, 0.0, h_mid - 0.3, spine_w * 0.86, d * 0.62, h - h_mid + 0.3, 0.0),
        box_centered(0.0, 0.0, h - 0.2, spine_w * 0.56, d * 0.34, 1.85, 0.0),
    ]
    # 3 symmetric pairs of stepped Stalinist concrete flanking wings with recessed light courts between them!
    for frac, wf, df, hf in [
        (-0.33, 0.94, 0.22, h_wings * 0.94),
        ( 0.00, 1.00, 0.28, h_wings * 1.06),
        ( 0.33, 0.92, 0.22, h_wings * 0.90),
    ]:
        local_adds.append(box_centered(0.0, frac * d, 0.0, wing_span * wf, d * df, hf, 0.0))
        # Crisp modular roof panel pads on each side wing (twin-bay Soviet rhythm)
        for sx in (-1.0, 1.0):
            local_adds.append(box_centered(sx * (wing_span * wf * 0.35), frac * d, hf - 0.1, wing_span * 0.22, d * df * 0.72, 0.65, 0.0))

    # Transverse monumental cornice ribs across the spine
    for frac in (-0.17, 0.17):
        local_adds.append(box_centered(0.0, frac * d, 0.0, spine_w + 1.1, 0.90, h_mid + 0.45, 0.0))

    _place_local(adds, local_adds, cx, cy, angle_deg)

    # Clean single straight central vertical shaft through the full spine (Z = -0.5 .. h_mid - ROOF_OPAQUE_T)
    cw, cd = spine_w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
    z_cav = h_mid - ROOF_OPAQUE_T
    if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.6:
        cuts.append(box_centered(cx, cy, -0.5, cw, cd, z_cav + 0.5, angle_deg))
        # Pierce dramatic windows on front/back ends AND into the recessed flank notches between side wings
        pierce_sheer_windows(cuts, cx, cy, angle_deg, spine_w, d, z_curb, z_cav, (-1, 1, 2, -2), rng, base_slots=True, window_density=0.90, n_sections=4)


def mod_curved_nose_slab(adds, cuts, cx, cy, angle_deg, w, d, h, rng, curve_side=1, lit_sides=(2, -2, -1, 1)):
    """
    Soviet Modernist Curved-Flank Pavilion Slab (苏联现代主义弧面长条楼):
      - Matches the unmistakable twin curved-outer-edge brutalist slabs at ~2 o'clock in Star City!
      - One long flank gently bows outward in a smooth 6-segment brutalist concrete arc (Z = 0..h, zero overhang!)
      - Hollowed via clean inscribed straight vertical shaft -> ZERO mid-air overhang rings!
    """
    z_curb = BASE_T + CURB_H
    hw, hd = w / 2.0, d / 2.0
    bulge = 1.65

    # Build 2D convex bow-flank polygon in local (X, Y)
    n_arc = 7
    pts = []
    if curve_side >= 0:
        pts.append((-hw, -hd))
        pts.append(( hw, -hd))
        for k in range(1, n_arc):
            t = k / n_arc
            yy = -hd + t * d
            xx = hw + bulge * math.sin(math.pi * t)
            pts.append((xx, yy))
        pts.append(( hw,  hd))
        pts.append((-hw,  hd))
    else:
        pts.append((-hw, -hd))
        pts.append(( hw, -hd))
        pts.append(( hw,  hd))
        pts.append((-hw,  hd))
        for k in range(1, n_arc):
            t = k / n_arc
            yy = hd - t * d
            xx = -hw - bulge * math.sin(math.pi * t)
            pts.append((xx, yy))

    body_cs = cs_poly(pts)
    plinth_cs = body_cs.offset(0.45, m3d.JoinType.Miter)
    local_adds = [
        extrude_cs(plinth_cs, 0.0, z_curb),
        extrude_cs(body_cs, 0.0, h),
    ]
    # Crisp transverse Soviet roof bay ribs across the slab
    n_sec = max(3, int(round(d / 5.0)))
    for si in range(1, n_sec):
        ys = -hd + si * (d / n_sec)
        local_adds.append(box_centered(curve_side * 0.4, ys, h - 0.1, w + bulge * 0.55, 0.78, 0.65, 0.0))
    # Twin elevator penthouses along centerline
    for frac in (-0.24, 0.24):
        local_adds.append(box_centered(curve_side * 0.25, frac * d, h - 0.1, w * 0.48, 2.3, 1.55, 0.0))

    _place_local(adds, local_adds, cx, cy, angle_deg)

    # Clean straight rectangular cavity strictly inside the base rectangle (zero overhang!)
    cw, cd = w - 2.0 * OPAQUE_WALL_T, d - 2.0 * OPAQUE_WALL_T
    z_cav = h - ROOF_OPAQUE_T
    if cw >= 2.2 and cd >= 2.2 and z_cav >= z_curb + 2.2:
        cuts.append(box_centered(cx, cy, -0.5, cw, cd, z_cav + 0.5, angle_deg))
        # Pierce the straight flank + both ends (curved flank is thicker, keep straight flank & ends crisp!)
        straight_side = -2 if curve_side >= 0 else 2
        pierce_sheer_windows(cuts, cx, cy, angle_deg, w, d, z_curb, z_cav, (straight_side, -1, 1), rng, base_slots=True, window_density=0.90, n_sections=n_sec)


def mod_stepped_tower(adds, cuts, cx, cy, angle_deg, w, d, h, lit, lit_sides, rng, win_rng=None):
    z_curb = BASE_T + CURB_H
    adds.append(box_centered(cx, cy, 0.0, w + 1.0, d + 1.0, z_curb, angle_deg))

    h1 = max(z_curb + 4.9, h * 0.56)
    h2 = min(h, max(h1 + 3.2, h * 0.84))
    h3 = h
    adds.append(box_centered(cx, cy, 0.0, w, d, h1, angle_deg))
    w2, d2 = max(4.6, w * 0.80), max(4.6, d * 0.78)
    if h2 > h1 + 0.4:
        adds.append(box_centered(cx, cy, h1 - 0.4, w2, d2, h2 - h1 + 0.4, angle_deg))
    w3, d3 = max(3.4, w * 0.56), max(3.4, d * 0.52)
    if h3 > h2 + 0.4:
        adds.append(box_centered(cx, cy, h2 - 0.4, w3, d3, h3 - h2 + 0.4, angle_deg))
        add_soviet_panel_roof(adds, cx, cy, h3, w3, d3, angle_deg, rng, roof_style="panel_flat", n_sec=2)
    else:
        add_soviet_panel_roof(adds, cx, cy, h2, w2, d2, angle_deg, rng, roof_style="panel_flat", n_sec=2)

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


# =============================================================================
# 6. MONUMENTAL "S T Λ R • C I T Y" LETTER-BUILDINGS
# =============================================================================
def build_letter_cross_sections():
    y0, y1 = -LETTER_Y_SPAN / 2.0, LETTER_Y_SPAN / 2.0
    t = STROKE  # 5.4 mm
    c = 2.6
    ci = 1.1
    letters = {}

    # Full monumental STROKE = 5.4 mm across ALL letters (R restored to full 18.8 mm width!)
    # with R's right diagonal leg at 22.0 deg (slightly steeper slant than A's 18.03 deg),
    # and STAR / CITY balanced symmetrically around the Launch Silo (West 12.6 mm vs East 12.9 mm)!
    xl, xr = -88.0, -68.6
    ym_b, ym_t = -t / 2.0, t / 2.0
    letters["S"] = cs_poly([
        (xl + c, y1), (xr, y1), (xr, y1 - t), (xl + t, y1 - t),
        (xl + t, ym_t), (xr - c, ym_t), (xr, ym_t - c),
        (xr, y0 + c), (xr - c, y0), (xl, y0), (xl, y0 + t),
        (xr - t, y0 + t), (xr - t, ym_b), (xl + c, ym_b),
        (xl, ym_b + c), (xl, y1 - c)
    ])

    xl, xr = -66.3, -47.8
    xm = (xl + xr) / 2.0
    letters["T1"] = cs_rect(xl, y1 - t, xr, y1) + cs_rect(xm - t / 2.0, y0, xm + t / 2.0, y1)

    # A: full 20.0 mm width ([-49.8, -29.8]), apex_half = 2.8394 -> dx_slope = 7.1606 mm -> 18.03 deg
    xl, xr = -49.8, -29.8
    xm = (xl + xr) / 2.0
    apex_half = 2.8394
    a_dx_slope = (xr - xl) / 2.0 - apex_half  # 7.1606 mm
    a_slope_ratio = a_dx_slope / (y1 - y0)    # 0.32548 (18.03 deg)
    a_outer = cs_poly([(xl, y0), (xr, y0), (xm + apex_half, y1), (xm - apex_half, y1)])
    slope_len = math.hypot(a_dx_slope, y1 - y0)
    dx_leg = t * slope_len / (y1 - y0)
    x_in_l, x_in_r = xl + dx_leg, xr - dx_leg
    slope = (y1 - y0) / a_dx_slope
    y_in_apex = y0 + slope * ((x_in_r - x_in_l) / 2.0)
    a_inner = cs_poly([(x_in_l, y0 - 1.0), (x_in_r, y0 - 1.0), (xm, min(y_in_apex, y1 - t))])
    letters["A"] = a_outer - a_inner

    # R: full un-narrowed 18.8 mm width ([-28.3, -9.5]) with right diagonal leg at 22.0 deg
    # (slightly more slanted than A's 18.03 deg -> 5.58 mm bowl right wall matching STROKE = 5.4 mm,
    # generous 7.82 mm top / 4.23 mm bottom middle crossbar, and exact 45-deg bevel meeting the straight diagonal)!
    xl, xr = -28.3, -9.5
    r_y_ctop = 2.80    # Bottom of inner hole / top of middle crossbar
    r_y_cbot = -2.20   # Bottom of middle crossbar (5.0 mm thick)
    r_diag_dy = r_y_ctop - y0                    # 13.80 mm
    r_slope_ratio = math.tan(math.radians(22.0)) # 0.40403 (22.0 deg slant from vertical)
    r_diag_dx = r_diag_dy * r_slope_ratio        # 5.5756 mm
    r_x_diag_top = xr - r_diag_dx                # -15.0756 mm (flush with bottom-right corner of inner hole!)
    r_diag_len = math.hypot(r_diag_dx, r_diag_dy)
    r_leg_dx = 5.20 * r_diag_len / r_diag_dy     # 5.608 mm horizontal width -> clean 5.2 mm diagonal leg
    r_x_in_cbot = (xr - r_leg_dx) - r_slope_ratio * (r_y_cbot - y0)
    # Exact intersection of 45-deg lower bowl bevel from (xr, 0.2) with the straight diagonal edge
    r_bev_y = (0.2 + r_slope_ratio * y0) / (1.0 + r_slope_ratio)
    r_bev_x = xr - (0.2 - r_bev_y)

    r_stem = cs_rect(xl, y0, xl + t, y1)
    r_bowl_out = cs_poly([
        (xl, y1), (xr - c, y1), (xr, y1 - c),
        (xr, 0.2), (r_bev_x, r_bev_y), (r_bev_x - 2.2, r_y_cbot), (xl, r_y_cbot)
    ])
    r_bowl_in = cs_rect(xl + t, r_y_ctop, r_x_diag_top, y1 - t * 0.90)
    r_leg = cs_poly([
        (xl + t - 0.1, r_y_ctop),
        (r_x_diag_top, r_y_ctop),
        (xr, y0),
        (xr - r_leg_dx, y0),
        (r_x_in_cbot, r_y_cbot),
        (xl + t - 0.1, r_y_cbot),
    ])
    letters["R"] = r_stem + (r_bowl_out - r_bowl_in) + r_leg

    # Balanced CITY right half ([+9.5, +82.4]) to mirror STAR's visual reach around the Launch Silo
    xl, xr = 9.5, 28.0
    letters["C"] = cs_poly([
        (xr, y1), (xl + c, y1), (xl, y1 - c),
        (xl, y0 + c), (xl + c, y0), (xr, y0),
        (xr, y0 + t), (xl + t + ci, y0 + t), (xl + t, y0 + t + ci),
        (xl + t, y1 - t - ci), (xl + t + ci, y1 - t), (xr, y1 - t)
    ])

    letters["I"] = cs_rect(31.2, y0, 37.0, y1)

    xl, xr = 40.2, 59.4
    xm = (xl + xr) / 2.0
    letters["T2"] = cs_rect(xl, y1 - t, xr, y1) + cs_rect(xm - t / 2.0, y0, xm + t / 2.0, y1)

    xl, xr = 61.7, 82.4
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

    # Exact perpendicular rectangular split for letter A:
    #   Left leg (Red = HIGH 22.4 mm) terminates in a crisp 90-deg perpendicular cut
    #   starting right at the inner apex (xm, y_in_apex) straight across to the outer left slope;
    #   upper apex cap + right leg = LOW (14.4 mm).
    a_xl, a_xr, a_xm = -49.8, -29.8, -39.8
    a_y0, a_y1, a_apex_half = -LETTER_Y_SPAN / 2.0, LETTER_Y_SPAN / 2.0, 2.8394
    a_dx_slope = (a_xr - a_xl) / 2.0 - a_apex_half  # 7.1606 mm
    a_slope_len = math.hypot(a_dx_slope, a_y1 - a_y0)
    a_dx_leg = STROKE * a_slope_len / (a_y1 - a_y0)
    a_x_in_l, a_x_in_r = a_xl + a_dx_leg, a_xr - a_dx_leg
    a_y_in_apex = a_y0 + ((a_y1 - a_y0) / a_dx_slope) * ((a_x_in_r - a_x_in_l) / 2.0)
    a_nx = -(a_y1 - a_y0) / a_slope_len
    a_ny = a_dx_slope / a_slope_len
    a_cut_lx = a_xm + a_nx * (STROKE + 2.5)
    a_cut_ly = a_y_in_apex + a_ny * (STROKE + 2.5)
    a_high_mask = cs_poly([
        (a_xl - 2.0, a_y0 - 1.0),
        (a_xm, a_y0 - 1.0),
        (a_xm, a_y_in_apex),
        (a_cut_lx, a_cut_ly),
        (a_xl - 2.0, a_cut_ly),
    ])

    r_slope_ratio = math.tan(math.radians(22.0))
    r_x_diag_top = -9.50 - 13.80 * r_slope_ratio

    # Exact HIGH (Red) masks per letter; "low": "rest" sets all non-HIGH parts directly to LOW (14.4 mm).
    tier_masks = {
        "S": {
            "high": cs_rect(-88.6, 4.0, -68.1, 11.5),      # Top bar + upper-left bend (22.4 mm)
            "low":  cs_rect(-88.6, -11.5, -78.8, -5.0),    # Left half of bottom bar (14.4 mm); middle = 18.4 mm
        },
        "T1": {
            "high": cs_rect(-66.8, 5.6, -47.3, 11.5) + cs_rect(-60.2, -11.5, -53.8, -2.2),  # Top bar + lower stem
            "low":  "rest",
        },
        "A": {
            "high": a_high_mask,
            "low":  "rest",
        },
        "R": {
            # Middle crossbar (-22.90 .. r_x_diag_top) + diagonal leg at 22.0 deg slant = HIGH
            "high": cs_poly([
                (-22.90, 2.80),
                (r_x_diag_top, 2.80),
                (-9.50 + r_slope_ratio * 1.0, -12.0),
                (-22.90, -12.0),
            ]),
            "low":  "rest",
        },
        "C": {
            "high": cs_rect(9.0, -11.5, 18.8, 0.5),        # Lower-left L-section = HIGH; upper half + right tip = LOW
            "low":  "rest",
        },
        "I": {
            "high": cs_rect(30.7, 0.6, 37.5, 11.5),        # Upper half = HIGH; lower half = LOW
            "low":  "rest",
        },
        "T2": {
            "high": cs_rect(46.6, -11.5, 53.0, 0.2),       # Lower ~65% of vertical stem = HIGH; top + upper stem = LOW
            "low":  "rest",
        },
        "Y": {
            "high": cs_rect(68.8, -11.5, 75.3, -6.6),      # Bottom foot of vertical stem = HIGH; V + upper stem = LOW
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

    # 5. Low, Quiet West & East Flanking Soviet Buildings on Grand Avenue (strictly outside Outer Ring r > 92.5 mm)
    #    Echoes the West gatehouse left of 'S' and the paired horizontal bars right of 'Y' in the title frame.
    mod_khrushchyovka(
        adds, cuts, -103.5, 0.0, 0.0, 5.8, 17.2, 10.8, rng,
        lit=True, lit_sides=(2,), roof_style="panel_flat",
        base_slots=False, window_density=0.35
    )
    mod_khrushchyovka(
        adds, cuts, 101.8, 5.2, 90.0, 5.4, 13.0, 10.2, rng,
        lit=True, lit_sides=(1,), roof_style="panel_flat",
        base_slots=False, window_density=0.38
    )
    mod_khrushchyovka(
        adds, cuts, 101.8, -5.2, 90.0, 5.4, 13.0, 9.6, rng,
        lit=True, lit_sides=(1,), roof_style="panel_flat",
        base_slots=False, window_density=0.38, win_rng=np.random.default_rng(7702)
    )

    def place_polar(r_val, th_deg):
        rad = math.radians(th_deg)
        return (r_val * math.cos(rad), r_val * math.sin(rad), th_deg - 90.0)

    # 6A. RING 1 (Inner Ring, r = 30.5..44.4 mm):
    #     Crisp radial cadence of compact Soviet Khrushchyovka mini-slabs framing the Grand Avenue,
    #     preserving a clean North-South ceremonial sightline above & below the central Launch Silo (0, 0).
    ring1_specs = [
        # North hemisphere (8 slender radial Khrushchyovka blocks)
        (37.2,  81.0, 5.5, 11.8, 15.8, "stair_core",  1),
        (37.2,  99.0, 5.5, 11.8, 16.2, "panel_flat", -1),
        (37.4,  67.5, 5.4, 11.4, 14.0, "gable",       0),
        (37.4, 112.5, 5.4, 11.4, 14.4, "gable",       0),
        (37.8,  54.0, 5.4, 10.8, 13.2, "panel_flat",  0),
        (37.8, 126.0, 5.4, 10.8, 13.6, "stair_core",  0),
        (38.8,  40.0, 5.4,  9.0, 11.8, "gable",       0),
        (38.8, 140.0, 5.4,  9.0, 12.2, "panel_flat",  0),
        # South hemisphere (8 slender radial Khrushchyovka blocks)
        (37.2, 261.0, 5.5, 11.8, 15.4, "panel_flat",  1),
        (37.2, 279.0, 5.5, 11.8, 15.0, "stair_core", -1),
        (37.4, 247.5, 5.4, 11.4, 13.8, "gable",       0),
        (37.4, 292.5, 5.4, 11.4, 13.5, "gable",       0),
        (37.8, 234.0, 5.4, 10.8, 13.0, "stair_core",  0),
        (37.8, 306.0, 5.4, 10.8, 12.8, "panel_flat",  0),
        (38.8, 220.0, 5.4,  9.0, 11.8, "panel_flat",  0),
        (38.8, 320.0, 5.4,  9.0, 11.6, "gable",       0),
    ]
    for r1, th1, w1, d1, h1, rstyle, sside in ring1_specs:
        bcx, bcy, ang = place_polar(r1, th1)
        mod_khrushchyovka(
            adds, cuts, bcx, bcy, ang, w1, d1, h1, rng,
            lit=True, lit_sides=(2, -2, -1, 1), roof_style=rstyle, stair_side=sside
        )

    # 6B. RING 2 (Middle Hero Ring, r = 52.8..77.8 mm):
    #     Choreographed Soviet Star City architectural landmarks — ALL strictly radial toward center (0, 0)!
    #
    # --- NORTH HEMISPHERE HERO LANDMARKS ---
    # 1) 12 o'clock West Paired Slender Soviet Hero Slabs (replaces oversized fat monolith -> max internal bridge <= 2.8 mm!)
    bcx, bcy, ang = place_polar(65.4, 96.0)
    mod_brezhnevka_slab(adds, cuts, bcx, bcy, ang, 5.8, 21.4, 23.2, rng, lit=True, lit_sides=(2, -2, -1, 1), end_step=True)
    bcx, bcy, ang = place_polar(65.4, 104.5)
    mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, 21.0, 19.6, rng, lit=True, lit_sides=(2, -2, -1, 1), roof_style="stair_core", stair_side=-1)

    # 2) 12:30 Iconic Twin Parallel Radial Brezhnevka Mega-Slabs (strictly radial at 85.0 & 76.5 deg!)
    bcx, bcy, ang = place_polar(65.4, 85.0)
    mod_brezhnevka_slab(adds, cuts, bcx, bcy, ang, 5.8, 21.4, 21.4, rng, lit=True, lit_sides=(2, -2, -1, 1), end_step=True)
    bcx, bcy, ang = place_polar(65.4, 76.5)
    mod_brezhnevka_slab(adds, cuts, bcx, bcy, ang, 5.8, 21.2, 20.2, rng, lit=True, lit_sides=(2, -2, -1, 1))

    # 3) 11:00 Soviet U-shaped Dormitory Courtyard Complex
    bcx, bcy, ang = place_polar(65.2, 120.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 15.2, 21.4, 18.8, rng, variant="U", wing_w=5.5, open_inner=True)

    # 4) 10:00 Iconic Triple Parallel Khrushchyovka Slab Row (glowing narrow residential canyons!)
    for r_k, th_k, d_k, h_k, rstyle, sside in [
        (65.4, 135.5, 21.2, 14.6, "gable",       1),
        (65.4, 143.5, 21.2, 15.2, "stair_core", -1),
        (67.6, 151.0, 16.4, 13.2, "gable",       0),
    ]:
        bcx, bcy, ang = place_polar(r_k, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.5, d_k, h_k, rng, roof_style=rstyle, stair_side=sside)

    # 5) 1:30 Cruciform / T-shaped Soviet Research Institute
    bcx, bcy, ang = place_polar(65.2, 59.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 16.2, 21.4, 20.8, rng, variant="T", wing_w=5.8, open_inner=False)

    # 6) 2:00 Iconic Twin Curved-Flank Soviet Modernist Pavilions (above T2-Y)
    for r_c, th_c, d_c, h_c in [(65.4, 41.5, 20.4, 17.8), (66.8, 31.5, 17.8, 16.4)]:
        bcx, bcy, ang = place_polar(r_c, th_c)
        mod_curved_nose_slab(adds, cuts, bcx, bcy, ang, 5.6, d_c, h_c, rng, curve_side=1)

    # --- SOUTH HEMISPHERE HERO LANDMARKS ---
    # 7) 7:30-8:30 Iconic Triple Parallel Khrushchyovka & Brezhnevka Mega-Slab Row
    for r_k, th_k, d_k, h_k, is_brezh, rstyle in [
        (67.6, 209.0, 16.4, 14.4, False, "gable"),
        (65.4, 217.0, 21.6, 19.2, True,  "panel_flat"),
        (65.4, 225.5, 21.8, 17.8, True,  "panel_flat"),
    ]:
        bcx, bcy, ang = place_polar(r_k, th_k)
        if is_brezh:
            mod_brezhnevka_slab(adds, cuts, bcx, bcy, ang, 5.8, d_k, h_k, rng, end_step=(th_k == 217.0))
        else:
            mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, roof_style=rstyle, stair_side=1)

    # 8) 7:00 Rectilinear Soviet L-shaped Courtyard Complex (strictly radial, no circular drums!)
    bcx, bcy, ang = place_polar(65.2, 241.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 13.6, 21.0, 17.6, rng, variant="L", wing_w=5.6, open_inner=True)

    # 9) 6:00 Monumental South-West Slender Stepped Soviet Tower-Slab (w = 5.8 mm -> 2.8 mm easy bridge!)
    bcx, bcy, ang = place_polar(65.4, 259.5)
    mod_brezhnevka_slab(adds, cuts, bcx, bcy, ang, 5.8, 22.0, 22.8, rng, end_step=True)

    # 10) 5:45 Rectilinear Soviet H-shaped Civic Complex (East of 6 o'clock ceremonial avenue)
    bcx, bcy, ang = place_polar(65.2, 281.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 14.6, 21.2, 19.2, rng, variant="H", wing_w=5.5)

    # 11) 4:30-5:00 Twin Parallel Khrushchyovka / Brezhnevka Slabs (glowing amber canyon!)
    for th_k, d_k, h_k, rstyle, sside in [
        (299.5, 21.8, 17.6, "panel_flat",  1),
        (308.5, 21.6, 15.8, "gable",      -1),
    ]:
        bcx, bcy, ang = place_polar(65.4, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.8, d_k, h_k, rng, roof_style=rstyle, stair_side=sside)

    # 12) 3:45 Soviet L-shaped Mikrorayon Courtyard Block
    bcx, bcy, ang = place_polar(65.0, 324.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 14.4, 19.4, 15.8, rng, variant="L", wing_w=5.6, open_inner=False)

    # 6C. RING 3 (Outer Perimeter Ring, r = 93.2..111.2 mm):
    #     Rhythmic Soviet Khrushchyovka perimeter bands + 11:15 H-Palace + 4:30 U-Courtyard + 1:30 Curved Pavilion!
    #
    # 1) 12 o'clock Iconic 6 Parallel Radial Khrushchyovka Slabs (two triples flanking the 90-deg axis!)
    for idx, th_k in enumerate([73.5, 79.0, 84.5, 95.5, 101.0, 106.5]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        rstyle = "gable" if (idx % 2 == 0) else "stair_core"
        mod_khrushchyovka(
            adds, cuts, bcx, bcy, ang, 5.6, 16.6, 12.8 + (idx % 3) * 0.5, rng,
            lit_sides=(2, -2, -1), roof_style=rstyle, stair_side=(1 if idx < 3 else -1)
        )

    # 2) 11:15 Symmetrical H-shaped Soviet Research Palace (exact upper-left landmark!)
    bcx, bcy, ang = place_polar(102.0, 119.0)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 16.2, 16.2, 15.4, rng, variant="H", wing_w=5.4)

    # 3) 9:30-10:45 Five Rhythmic Radial Khrushchyovka Slabs + West Corner Block
    for idx, (th_k, d_k, h_k) in enumerate([
        (131.5, 16.4, 13.0), (137.5, 16.4, 12.2), (143.5, 16.4, 13.4),
        (149.5, 16.2, 12.4), (155.5, 15.8, 12.8), (162.5, 14.4, 11.6),
    ]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        rstyle = "gable" if (idx % 2 == 0) else "panel_flat"
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=rstyle)

    # 4) 1:00-2:30 Outer North-East Soviet Modernist Pavilion + Khrushchyovka Perimeter Blocks
    bcx, bcy, ang = place_polar(102.0, 64.0)
    mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, 16.0, 12.6, rng, lit_sides=(2, -2, -1), roof_style="gable")

    bcx, bcy, ang = place_polar(102.0, 52.5)
    mod_curved_nose_slab(adds, cuts, bcx, bcy, ang, 5.6, 16.2, 14.2, rng, curve_side=-1)

    for idx, (th_k, d_k, h_k) in enumerate([
        (41.0, 16.2, 13.2), (35.0, 16.0, 12.4), (25.5, 15.4, 12.0), (18.5, 14.8, 11.4),
    ]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        rstyle = "stair_core" if (idx % 2 == 0) else "gable"
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=rstyle)

    # 5) 6 o'clock Iconic 6 Parallel Radial Khrushchyovka Slabs (bottom perimeter band!)
    for idx, th_k in enumerate([253.5, 259.0, 264.5, 275.5, 281.0, 286.5]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        rstyle = "gable" if (idx % 2 == 0) else "panel_flat"
        mod_khrushchyovka(
            adds, cuts, bcx, bcy, ang, 5.6, 16.6, 12.6 + (idx % 3) * 0.5, rng,
            lit_sides=(2, -2, -1), roof_style=rstyle, stair_side=(-1 if idx < 3 else 1)
        )

    # 6) 7:00-8:30 Outer South-West Khrushchyovka Rows + L-Courtyard Block
    for idx, (th_k, d_k, h_k) in enumerate([
        (198.5, 15.0, 11.8), (204.5, 16.0, 12.6), (210.5, 16.2, 13.2),
    ]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=("gable" if idx != 1 else "stair_core"))

    bcx, bcy, ang = place_polar(102.0, 222.0)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 14.8, 16.0, 14.4, rng, variant="L", wing_w=5.5, open_inner=True)

    for idx, (th_k, d_k, h_k) in enumerate([
        (234.5, 16.2, 13.0), (240.5, 16.4, 12.2), (246.5, 16.4, 13.4),
    ]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=("panel_flat" if idx == 1 else "gable"))

    # 7) 3:30-5:30 Outer South-East Khrushchyovka Rows + U-shaped Mikrorayon Courtyard
    for idx, (th_k, d_k, h_k) in enumerate([(294.5, 16.2, 12.8), (300.5, 16.2, 13.4)]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=("gable" if idx == 0 else "stair_core"))

    bcx, bcy, ang = place_polar(102.0, 312.5)
    mod_soviet_courtyard(adds, cuts, bcx, bcy, ang, 15.6, 16.0, 14.8, rng, variant="U", wing_w=5.5, open_inner=True)

    for idx, (th_k, d_k, h_k) in enumerate([
        (325.5, 16.0, 13.0), (331.5, 15.8, 12.2), (337.5, 15.4, 12.6), (343.5, 14.6, 11.5),
    ]):
        bcx, bcy, ang = place_polar(102.0, th_k)
        mod_khrushchyovka(adds, cuts, bcx, bcy, ang, 5.6, d_k, h_k, rng, lit_sides=(2, -2, -1), roof_style=("gable" if idx % 2 == 0 else "panel_flat"))

    # 7. Boulevard Framing Khrushchyovka Bars along Y = +/- 23.2 mm (strictly inside Ring 2 pocket X = +/- 63.0 mm)
    for y_sign in (1.0, -1.0):
        for bx, bd, bh in [
            (-63.0, 10.6, 11.8),
            ( 63.0, 10.6, 11.8),
        ]:
            mod_khrushchyovka(
                adds, cuts, bx, y_sign * 23.2, 90.0, 5.4, bd, bh, rng,
                lit=True, lit_sides=(2, -2, -1, 1), roof_style="gable"
            )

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


def build_exploded_preview_html(tm_base, tm_city, tm_rocket, tm_cob, out_path):
    """Interactive 2-Layer + Vertical Rocket Exploded/Assembled WebGL preview with 500mm Banked S-Track COB Strip!"""
    def encode_mesh(tm: trimesh.Trimesh):
        v = tm.vertices[tm.faces].astype("<f4").reshape(-1)
        return {"n": int(len(tm.faces)), "v": base64.b64encode(v.tobytes()).decode("ascii")}

    base_js = json.dumps(encode_mesh(tm_base))
    city_js = json.dumps(encode_mesh(tm_city))
    rocket_js = json.dumps(encode_mesh(tm_rocket))
    cob_js = json.dumps(encode_mesh(tm_cob))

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
        <button data-v="track" class="active">侧倾S型轨道特写</button>
        <button data-v="exploded">双层爆炸分解图</button>
        <button data-v="assembled">整机闭合视角</button>
        <button data-v="top">俯视全放射检查</button>
        <button data-v="wire">12点后部出线口</button>
      </div>
      <div class="badge">5V 5mm 0.5m COB 侧倾S轨 · Ø248 mm</div>
    </div>
  </div>
  <div class="controls">
    <label class="ctrl">
      <span>爆炸展开</span>
      <input id="explode" type="range" min="0" max="65" value="0">
      <span id="expVal" style="font-family:var(--font-mono,monospace);min-width:34px;">0mm</span>
    </label>
    <label class="ctrl"><input id="showBase" type="checkbox" checked> 1.底壳+S轨</label>
    <label class="ctrl"><input id="showCob" type="checkbox" checked> 500mm COB灯带</label>
    <label class="ctrl"><input id="showCity" type="checkbox"> 2.城市主体</label>
    <label class="ctrl"><input id="showRocket" type="checkbox"> 3.垂直火箭</label>
  </div>
</div>

<script>
const BASE = {base_js};
const CITY = {city_js};
const ROCKET = {rocket_js};
const COB = {cob_js};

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
    vec3 N = normalize(vNorm);
    float d = 0.72 + 0.28 * max(dot(N, normalize(uLightDir)), 0.0);
    gl_FragColor = vec4(1.0 * d, 0.76 * d, 0.28 * d, 1.0);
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

const baseBuf = buildBuf(BASE);
const cityBuf = buildBuf(CITY);
const rocketBuf = buildBuf(ROCKET);
const ledBuf = buildBuf(COB);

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

let yaw = -0.35, pitch = 0.78, dist = 290, target = [-2, 0, 8];

const PRESETS = {{
  track:     {{ yaw: -0.35, pitch: 0.78, dist: 290, target: [-2, 0, 8], exp: 0, city: false, rocket: false }},
  exploded:  {{ yaw: -0.45, pitch: 0.44, dist: 380, target: [0, 0, 44], exp: 44, city: true, rocket: true }},
  assembled: {{ yaw: -0.40, pitch: 0.58, dist: 330, target: [0, 6, 20], exp: 0, city: true, rocket: true }},
  top:       {{ yaw:  0.0,  pitch: 1.52, dist: 395, target: [0, 14, 16], exp: 0, city: true, rocket: true }},
  wire:      {{ yaw:  3.00, pitch: 0.38, dist: 220, target: [20, 80, 12], exp: 35, city: false, rocket: false }},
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
    document.getElementById('showCity').checked = p.city;
    document.getElementById('showRocket').checked = p.rocket;
    draw();
  }});
}});

expSlider.addEventListener('input', () => {{ expVal.textContent = expSlider.value + 'mm'; draw(); }});
['showBase','showCob','showCity','showRocket'].forEach(id => document.getElementById(id).addEventListener('input', draw));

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
  }}
  if (document.getElementById('showCob').checked) {{
    renderMesh(ledBuf, [1.0, 0.72, 0.24], 0.0, 2.0);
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
        (base_man, 3.20, "Layer 1 (Z=3.2mm) | Extended 172mm Center S-Track, NW Ramp & 8mm Cable Exit", 0, 0, (120, 200, 255)),
        (base_man, 6.00, "Layer 1 (Z=6.0mm) | Flat Guide Lips + 164-deg Concave U-Turn Walls (R=18mm)", 1, 0, (160, 210, 140)),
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

    print("1/3 Building Layer 1 — Base Housing + 500mm Banked S-Track + 8mm Cable Exit...")
    base_man = build_layer1_base_housing()
    tm_cob = build_cob_strip_mesh(emitting_only=False)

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

    build_exploded_preview_html(tm_base, tm_city, tm_rock, tm_cob, os.path.join(out_dir, "preview_3d.html"))
    export_slicer_check(base_man, city_man, refs_dir)


if __name__ == "__main__":
    main()
