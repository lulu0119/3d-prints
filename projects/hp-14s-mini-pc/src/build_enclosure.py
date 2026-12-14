#!/usr/bin/env python3
"""
Parametric 3D-printable Mini-PC Enclosure Generator
Target: HP 14s-dp0003au (Motherboard ASHMORE 6050A3068501-MB-A01 + Daughterboard 6050A2979701 + Speakers FG-R/FG-L)

Coordinate system (TRUE RIGHT-HANDED Desk Orientation: C-side UP, D-side DOWN):
  Facing the front of the finished mini-PC (Rear exhaust away from you, Power Button at Rear-Left):
  - X in [0, 325.0] mm:
      X = 0     -> LEFT wall  (USB Type-C, SD Card Reader, Status LEDs, Power Button near Rear-Left)
      X = 325.0 -> RIGHT wall (DC Power Jack, RJ45, HDMI, USB-A x2, 3.5mm Audio)
      Exact right-handed mapping from rectified D-side photo (x_ref, y_ref):
        X = 338.5 - x_ref
        Y = 162.5 - y_ref
  - Y in [0, 135.0] mm:
      Y = 0     -> FRONT wall (clean minimalist front)
      Y = 135.0 -> REAR wall  (Heatsink Exhaust Vent + internal FG-L / FG-R Speakers)
  - Z in [0, 21.0] mm:
      Z =  0.0 ..  2.0 mm -> Bottom Cover floor (D-side down, 4 corner foot recesses)
      Z =  2.0 .. 12.8 mm -> D-side cavity (10.8 mm below PCB D-side: dual RAM, fan, heatsink, RJ45 latch)
      Z = 12.8 .. 14.0 mm -> Motherboard PCB (1.2 mm thick; D-side Z=12.8, C-side Z=14.0)
      Z = 14.0 .. 19.0 mm -> C-side cavity (5.0 mm M2 standoffs: CPU backplate, USB/HDMI, RJ45 top, SD cage, SW9209)
      Z = 19.0 .. 21.0 mm -> Top Shell ceiling (2.0 mm thick: compliant power button + speaker grilles)
      Z = 11.0 mm         -> Horizontal split seam (all side ports intact in Top Shell; rigid RJ45 latch pocket in Bottom Cover)
"""

import os
import math
import numpy as np
import manifold3d as m3d
import trimesh

# =============================================================================
# 1. GLOBAL PARAMETRIC DIMENSIONS (all in mm)
# =============================================================================
W = 325.0           # Outer width (X)
D = 135.0           # Outer depth (Y)
H = 21.0            # Outer height (Z)
WALL = 2.5          # Perimeter wall thickness
FLOOR_T = 2.0       # Bottom cover floor thickness
CEIL_T = 2.0        # Top shell ceiling thickness
SEAM_Z = 11.0       # Horizontal split between Bottom Cover and Top Shell
CORNER_R = 6.0      # Outer vertical corner fillet radius

PCB_C_Z = 14.0      # Motherboard & Daughterboard PCB C-side surface
PCB_D_Z = 12.8      # Motherboard PCB D-side surface (1.2 mm PCB)
TOP_INNER_Z = H - CEIL_T   # 19.0 mm
BOT_INNER_Z = FLOOR_T      # 2.0 mm

# Exact right-handed conversion from rectified 10px/mm D-side photo (x_ref, y_ref) -> Desk (X, Y)
def ref_to_xy(x_ref, y_ref):
    return (338.5 - x_ref, 162.5 - y_ref)

# =============================================================================
# 2. VERIFIED HARDWARE COORDINATES (from 0.2%-calibrated Sony A7C II 105mm photos)
# =============================================================================

# Motherboard M2 standoffs — ALL 10 holes cross-verified on BOTH DSC07293 (installed) & DSC07298 (bare C-side)!
# (Independent 8-hole rigid Procrustes cross-validation RMS = 0.46 mm across 280 mm span; visually centered to ±0.1 mm)
MB_HOLES_REF = [
    ("MB1",       36.1,  55.1),
    ("MB2",       39.1, 106.2),
    ("MB3",       25.1, 144.8),
    ("MB4",      130.3, 155.1),
    ("MB5",      148.4,  35.8),
    ("MB6",      193.6,  55.3),
    ("MB7",      164.5,  92.3),
    ("MB8_SSD",  223.7, 113.1),   # M.2 2280 SSD standoff ST1900 (also mounts motherboard)
    ("MB8b_FAN", 231.6, 117.4),   # Shared MB + Fan screw
    ("MB9_FAN",  276.8, 124.5),   # Shared MB + Fan screw
]

# Blower Fan (FCN DFS200005AR0T) extra mounting holes
FAN_HOLES_REF = [
    ("F1", 232.0, 63.8),
    ("F2", 292.1, 67.2),
]
FAN_ROTOR_REF = (260.0, 83.5)
FAN_INTAKE_R = 26.0  # 52 mm diameter intake grille

# M.2 2230 Wi-Fi tail standoff (1.0 mm toward D-side vs MB C-side -> Z = 13.0 mm -> 6.0 mm tall)
WIFI_HOLE_REF = (315.7, 127.8)
WIFI_Z = 13.0

# Daughterboard 6050A2979701 (Type-C + SD + Power Button) mounting holes (C-side at Z = 14.0 mm)
DB_HOLES_REF = [
    ("DB1", 309.1, 56.8),
    ("DB2", 309.2, 94.2),
]
PWR_BTN_REF = (309.9, 41.8)   # Tactile switch SW9209 center on C-side of daughterboard!

# Speakers FG-R (rear-right in desk view) and FG-L (rear-center in desk view)
SPEAKER_R_BOX_REF = (45.2, 30.2, 93.8, 46.8)
SPEAKER_R_CONE_REF = (62.0, 39.0)
SPEAKER_L_BOX_REF = (180.2, 30.2, 220.8, 47.8)
SPEAKER_L_CONE_REF = (196.0, 39.0)

# Heatsink rear exhaust fins span in ref coords
EXHAUST_X_REF = (221.0, 297.0)

# RIGHT WALL PORTS in Desk View (X = W side, x_ref ≈ 16.5):
# (name, y_ref_center, width_along_Y, z_bottom, z_top)
RIGHT_IO_PORTS_REF = [
    ("DC_JACK",  42.0,  8.6, 11.6, 18.6),
    ("RJ45_TOP", 64.6, 13.0, 11.0, 18.4),
    ("HDMI",     83.6, 16.0, 12.0, 18.4),
    ("USB1",    103.1, 14.4, 11.4, 18.2),
    ("USB2",    120.1, 14.4, 11.4, 18.2),
    ("AUDIO",   134.8,  8.0, 11.4, 19.0),
]

# LEFT WALL PORTS in Desk View (X = 0 side, x_ref ≈ 335.5):
LEFT_IO_PORTS_REF = [
    ("TYPE_C",   56.0, 11.0, 13.2, 18.2),
    ("SD_SLOT",  78.5, 27.5, 13.4, 18.8),
]
LEFT_LEDS_REF = [95.0, 101.0]  # D9200, D9201 status LED pinholes

# Perimeter Case Closure Screws (M3 bolts from Bottom Cover into Top Shell corner/edge bosses)
# Every single position verified 100% clear of PCB, HDD FFC, DC jack, speakers, fan, and split line (X=162.5)!
CASE_SCREWS_XY = [
    (7.5,   7.5),     # Front-left (empty space ahead of Wi-Fi card)
    (110.0, 7.5),     # Front-mid-left (empty battery bay)
    (190.0, 7.5),     # Front-mid-right (empty battery bay, 18mm clear of MB4)
    (302.0, 7.5),     # Front-right (empty HDD bay, clear of unused HDD FFC & MB3)
    (7.5,   129.5),   # Rear-left (empty hinge corner, left of PWR_SW)
    (317.5, 129.5),   # Rear-right (empty hinge corner, behind DC jack)
]

# =============================================================================
# 3. MANIFOLD3D PRIMITIVE HELPERS
# =============================================================================
def box(x0, y0, z0, x1, y1, z1):
    xa, xb = (x0, x1) if x0 < x1 else (x1, x0)
    ya, yb = (y0, y1) if y0 < y1 else (y1, y0)
    za, zb = (z0, z1) if z0 < z1 else (z1, z0)
    return m3d.Manifold.cube([xb - xa, yb - ya, zb - za], False).translate([xa, ya, za])

def cyl_z(cx, cy, z0, z1, r, segs=36):
    return m3d.Manifold.cylinder(z1 - z0, r, r, segs, False).translate([cx, cy, z0])

def cyl_x(x0, x1, cy, cz, r, segs=36):
    c = m3d.Manifold.cylinder(x1 - x0, r, r, segs, False)
    return c.rotate([0, 90, 0]).translate([x0, cy, cz])

def rounded_rect_2d(x0, y0, x1, y1, r, segs=12):
    pts = []
    corners = [
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
        (x1 - r, y0 + r, 3 * math.pi / 2, 2 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return pts

def rounded_box(x0, y0, z0, x1, y1, z1, r, segs=12):
    poly = rounded_rect_2d(x0, y0, x1, y1, r, segs)
    cs = m3d.CrossSection([poly])
    return m3d.Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])

def stadium_slot_z(cx, cy, length, width, z0, z1, horizontal=True, segs=16):
    r = width / 2.0
    half = max(0.01, (length - width) / 2.0)
    if horizontal:
        return (cyl_z(cx - half, cy, z0, z1, r, segs)
                + cyl_z(cx + half, cy, z0, z1, r, segs)
                + box(cx - half, cy - r, z0, cx + half, cy + r, z1))
    else:
        return (cyl_z(cx, cy - half, z0, z1, r, segs)
                + cyl_z(cx, cy + half, z0, z1, r, segs)
                + box(cx - r, cy - half, z0, cx + r, cy + half, z1))

def to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    faces = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)

# =============================================================================
# 4. BUILD TOP SHELL (C-side UP, Z = SEAM_Z .. H)
# =============================================================================
def build_top_shell():
    outer = rounded_box(0, 0, SEAM_Z, W, D, H, CORNER_R)
    inner = rounded_box(WALL, WALL, SEAM_Z - 1.0, W - WALL, D - WALL, TOP_INNER_Z, max(1.0, CORNER_R - WALL))
    shell = outer - inner

    # Alignment rabbet step along inside of seam
    lip_cut = rounded_box(WALL - 1.2, WALL - 1.2, SEAM_Z - 0.5,
                          W - (WALL - 1.2), D - (WALL - 1.2), SEAM_Z + 1.2,
                          max(1.0, CORNER_R - WALL + 1.2))
    shell = shell - lip_cut

    standoff_adds = []
    standoff_holes = []

    def add_m2_standoff(x_ref, y_ref, z_tip, od=5.6, hole_d=1.85):
        x, y = ref_to_xy(x_ref, y_ref)
        standoff_adds.append(cyl_z(x, y, z_tip, TOP_INNER_Z + 0.5, od / 2.0, 28))
        standoff_adds.append(
            m3d.Manifold.cylinder(1.5, od / 2.0, od / 2.0 + 1.0, 28, False).translate([x, y, TOP_INNER_Z - 1.5])
        )
        standoff_holes.append(cyl_z(x, y, z_tip - 0.5, TOP_INNER_Z + 0.2, hole_d / 2.0, 24))

    for _, xr, yr in MB_HOLES_REF:
        add_m2_standoff(xr, yr, PCB_C_Z)
    for _, xr, yr in FAN_HOLES_REF:
        add_m2_standoff(xr, yr, PCB_C_Z)
    for _, xr, yr in DB_HOLES_REF:
        add_m2_standoff(xr, yr, PCB_C_Z)
    add_m2_standoff(WIFI_HOLE_REF[0], WIFI_HOLE_REF[1], WIFI_Z, od=5.2, hole_d=1.85)

    # 6 Perimeter M3 Closure Screw Bosses
    for cx, cy in CASE_SCREWS_XY:
        standoff_adds.append(cyl_z(cx, cy, SEAM_Z + 0.3, TOP_INNER_Z + 0.5, 4.2, 32))
        standoff_holes.append(cyl_z(cx, cy, SEAM_Z - 0.5, TOP_INNER_Z - 0.2, 1.38, 24))

    # DC Power Jack Internal Retention Cradle (on RIGHT wall, X = W side, y_ref = 42.0)
    _, dc_y = ref_to_xy(16.0, 42.0)
    dc_half_w = 4.2
    standoff_adds.append(box(W - 15.0, dc_y - dc_half_w - 2.0, 12.0, W - WALL + 0.2, dc_y - dc_half_w, TOP_INNER_Z + 0.4))
    standoff_adds.append(box(W - 15.0, dc_y + dc_half_w,       12.0, W - WALL + 0.2, dc_y + dc_half_w + 2.0, TOP_INNER_Z + 0.4))
    standoff_adds.append(box(W - 15.5, dc_y - dc_half_w - 2.0, 14.5, W - 13.5,       dc_y + dc_half_w + 2.0, TOP_INNER_Z + 0.4))

    # Screwless Speaker Retention Cradles (FG-R and FG-L)
    for sbox in (SPEAKER_R_BOX_REF, SPEAKER_L_BOX_REF):
        p1 = ref_to_xy(sbox[0], sbox[1])
        p2 = ref_to_xy(sbox[2], sbox[3])
        sx0, sx1 = min(p1[0], p2[0]), max(p1[0], p2[0])
        sy_front, sy_rear = min(p1[1], p2[1]), max(p1[1], p2[1])
        standoff_adds.append(box(sx0 - 1.6, sy_front + 2.0, 13.5, sx0, sy_rear, TOP_INNER_Z + 0.4))
        standoff_adds.append(box(sx1, sy_front + 2.0, 13.5, sx1 + 1.6, sy_rear, TOP_INNER_Z + 0.4))
        standoff_adds.append(box(sx0, sy_front - 1.5, 16.0, sx1, sy_front, TOP_INNER_Z + 0.4))

    # SD Card Internal Guide Cheek Ribs (on LEFT wall interior, X = 2.5..14.0)
    _, sd_y = ref_to_xy(335.0, 78.5)
    standoff_adds.append(box(WALL - 0.2, sd_y - 14.8, 13.8, 14.0, sd_y - 13.3, TOP_INNER_Z + 0.4))
    standoff_adds.append(box(WALL - 0.2, sd_y + 13.3, 13.8, 14.0, sd_y + 14.8, TOP_INNER_Z + 0.4))

    # Integrated Compliant Power Button Plunger over SW9209 (Rear-Left corner!)
    px, py = ref_to_xy(PWR_BTN_REF[0], PWR_BTN_REF[1])
    standoff_adds.append(cyl_z(px, py, 17.0, TOP_INNER_Z + 0.3, 2.2, 24))

    # Top-side Blower Fan Intake Baffle Ring (dual-side intake! channels cool top air straight into C-side fan opening)
    fcx, fcy = ref_to_xy(FAN_ROTOR_REF[0], FAN_ROTOR_REF[1])
    top_fan_r = 21.5  # Matches the ~40mm circular intake on the silver C-side of the FCN blower fan
    top_ring_o = cyl_z(fcx, fcy, 16.2, TOP_INNER_Z + 0.3, top_fan_r + 2.0, 48)
    top_ring_i = cyl_z(fcx, fcy, 15.8, TOP_INNER_Z + 0.5, top_fan_r + 0.2, 48)
    standoff_adds.append(top_ring_o - top_ring_i)

    shell = m3d.Manifold.batch_boolean([shell] + standoff_adds, m3d.OpType.Add)

    # --- Subtractions ---
    cuts = list(standoff_holes)

    # 1. Right Wall Ports (DC, RJ45 upper, HDMI, USB1, USB2, Audio)
    for name, y_ref, pw, z0, z1 in RIGHT_IO_PORTS_REF:
        _, cy = ref_to_xy(16.0, y_ref)
        if name == "AUDIO":
            cuts.append(cyl_x(W - WALL - 2.0, W + 1.0, cy, 15.4, 4.0, 28))
        elif name == "DC_JACK":
            cuts.append(cyl_x(W - WALL - 2.0, W + 1.0, cy, 15.3, 4.2, 28))
        else:
            cuts.append(box(W - WALL - 2.0, cy - pw / 2.0, z0, W + 1.0, cy + pw / 2.0, z1))

    # 2. Left Wall Ports (Type-C, SD Card Slot, Status LEDs)
    for name, y_ref, pw, z0, z1 in LEFT_IO_PORTS_REF:
        _, cy = ref_to_xy(335.0, y_ref)
        cuts.append(box(-1.0, cy - pw / 2.0, z0, WALL + 2.0, cy + pw / 2.0, z1))
    for y_ref in LEFT_LEDS_REF:
        _, cy = ref_to_xy(335.0, y_ref)
        cuts.append(cyl_x(-1.0, WALL + 2.0, cy, 15.2, 0.85, 16))

    # 3. Rear Heatsink Exhaust Vent (Upper half in Top Shell)
    ex_a, _ = ref_to_xy(EXHAUST_X_REF[0], 30.0)
    ex_b, _ = ref_to_xy(EXHAUST_X_REF[1], 30.0)
    ex0, ex1 = min(ex_a, ex_b), max(ex_a, ex_b)
    x_cur = ex0
    while x_cur + 5.0 <= ex1:
        cuts.append(box(x_cur, D - WALL - 2.0, SEAM_Z - 1.0, min(ex1, x_cur + 5.5), D + 1.0, 17.2))
        x_cur += 7.5

    # 4. Upward-Firing Speaker Grille Slots in Top Ceiling
    for cone_ref in (SPEAKER_R_CONE_REF, SPEAKER_L_CONE_REF):
        cx, cy = ref_to_xy(cone_ref[0], cone_ref[1])
        for i in range(-3, 4):
            sx = cx + i * 3.8
            cuts.append(stadium_slot_z(sx, cy, 11.0, 2.0, TOP_INNER_Z - 1.0, H + 1.0, horizontal=False))

    # 4b. Top-Side Blower Fan Intake Grille (Dual-Side Intake: Ø42 mm slotted grille directly over FCN C-side intake!)
    for offset in range(-18, 19, 6):
        if abs(offset) < 19.5:
            chord = 2.0 * math.sqrt(20.5**2 - offset**2)
            if chord > 6.0:
                cuts.append(stadium_slot_z(fcx, fcy + offset, chord, 3.4, TOP_INNER_Z - 1.0, H + 1.0, horizontal=True))

    # 5. Compliant U-Shaped Living-Hinge Power Button + Recessed 0.5mm Tactile Dimple (keeps outer top 100% FLAT to print!)
    # Hinged on right/inward side (X = px + 7.5), free tip towards left (X = px - 5.5)
    slot_w = 1.2
    bx0 = px - 5.5
    bx1 = px + 7.5
    by0 = py - 5.5
    by1 = py + 5.5
    cuts.append(box(bx0, by0, TOP_INNER_Z - 0.5, bx0 + slot_w, by1, H + 1.0))
    cuts.append(box(bx0, by1 - slot_w, TOP_INNER_Z - 0.5, bx1, by1, H + 1.0))
    cuts.append(box(bx0, by0, TOP_INNER_Z - 0.5, bx1, by0 + slot_w, H + 1.0))
    # Underside flex relief groove at hinge root
    cuts.append(box(bx1 - 1.5, by0 + slot_w, TOP_INNER_Z - 0.2, bx1 + 1.0, by1 - slot_w, TOP_INNER_Z + 0.9))
    # Shallow Ø6.0 mm x 0.5 mm recessed circular dimple on top surface so you feel the power button cleanly!
    cuts.append(cyl_z(px, py, H - 0.5, H + 0.5, 3.0, 28))

    shell = shell - m3d.Manifold.batch_boolean(cuts, m3d.OpType.Add)
    return shell

# =============================================================================
# 5. BUILD BOTTOM COVER (D-side DOWN, Z = 0 .. SEAM_Z)
# =============================================================================
def build_bottom_cover():
    outer = rounded_box(0, 0, 0, W, D, SEAM_Z, CORNER_R)
    inner = rounded_box(WALL, WALL, BOT_INNER_Z, W - WALL, D - WALL, SEAM_Z + 1.0, max(1.0, CORNER_R - WALL))
    cover = outer - inner

    # Stepped alignment lip rising from SEAM_Z to SEAM_Z + 1.0
    lip_outer = rounded_box(WALL - 0.95, WALL - 0.95, SEAM_Z - 0.2,
                            W - (WALL - 0.95), D - (WALL - 0.95), SEAM_Z + 1.0,
                            max(1.0, CORNER_R - WALL + 0.95))
    lip_inner = rounded_box(WALL + 0.1, WALL + 0.1, SEAM_Z - 0.5,
                            W - (WALL + 0.1), D - (WALL + 0.1), SEAM_Z + 1.5,
                            max(1.0, CORNER_R - WALL - 0.1))
    lip = lip_outer - lip_inner

    ex_a, _ = ref_to_xy(EXHAUST_X_REF[0], 30.0)
    ex_b, _ = ref_to_xy(EXHAUST_X_REF[1], 30.0)
    ex0, ex1 = min(ex_a, ex_b), max(ex_a, ex_b)
    _, rj_y = ref_to_xy(16.0, 64.6)

    # Clear alignment lip at Rear Exhaust and Right RJ45 shroud
    lip = lip - box(ex0 - 2.0, D - WALL - 3.0, SEAM_Z - 1.0, ex1 + 2.0, D + 1.0, SEAM_Z + 2.0)
    lip = lip - box(W - WALL - 3.0, rj_y - 9.5, SEAM_Z - 1.0, W + 1.0, rj_y + 9.5, SEAM_Z + 2.0)

    adds = [cover, lip]
    cuts = []

    # --- 1. INTEGRATED RIGID RJ45 LOWER SHROUD & LATCH POCKET (on RIGHT wall, X = W side!) ---
    # No folding flap needed: rigid 3D-printed T-channel + 1.8mm internal locking step behind the 2.5mm outer wall!
    shroud = box(W - 13.5, rj_y - 9.2, BOT_INNER_Z - 0.2, W, rj_y + 9.2, SEAM_Z)
    adds.append(shroud)
    # Upper plug-body funnel opening (width 12.4 mm, Z = 9.6 .. 11.5)
    cuts.append(box(W - 14.5, rj_y - 6.2, 9.6, W + 1.0, rj_y + 6.2, SEAM_Z + 1.0))
    # Front wall latch keyway (X = W-2.8 .. W+1, width 6.8 mm, Z = 6.0 .. 11.5)
    cuts.append(box(W - 2.8, rj_y - 3.4, 6.0, W + 1.0, rj_y + 3.4, SEAM_Z + 1.0))
    # Internal locking cavity behind outer 2.5mm wall (X = W-14.5 .. W-2.5, width 7.6 mm, Z = 4.2 .. 11.5)
    cuts.append(box(W - 14.5, rj_y - 3.8, 4.2, W - 2.5, rj_y + 3.8, SEAM_Z + 1.0))
    # Finger-release relief notch at outer bottom of latch keyway
    cuts.append(box(W - 1.4, rj_y - 4.5, 4.2, W + 1.0, rj_y + 4.5, 6.3))

    # --- 2. 6 Perimeter M3 Countersunk Screw Bosses ---
    for cx, cy in CASE_SCREWS_XY:
        adds.append(cyl_z(cx, cy, BOT_INNER_Z - 0.2, SEAM_Z - 0.1, 4.2, 32))
        cuts.append(cyl_z(cx, cy, -1.0, SEAM_Z + 1.0, 1.7, 24))
        cuts.append(cyl_z(cx, cy, -0.5, 2.4, 3.2, 28))

    # --- 3. Blower Fan Intake Duct Ring & High-Airflow Grille ---
    fcx, fcy = ref_to_xy(FAN_ROTOR_REF[0], FAN_ROTOR_REF[1])
    ring_o = cyl_z(fcx, fcy, BOT_INNER_Z - 0.2, 5.2, FAN_INTAKE_R + 2.2, 48)
    ring_i = cyl_z(fcx, fcy, BOT_INNER_Z - 0.5, 5.5, FAN_INTAKE_R + 0.4, 48)
    adds.append(ring_o - ring_i)
    for offset in range(-21, 22, 6):
        if abs(offset) < 23.5:
            chord = 2.0 * math.sqrt(24.5**2 - offset**2)
            if chord > 6.0:
                cuts.append(stadium_slot_z(fcx, fcy + offset, chord, 3.6, -1.0, BOT_INNER_Z + 1.0, horizontal=True))

    # --- 4. Gentle Speaker Z-Retention Hold-Down Pads ---
    for sbox in (SPEAKER_R_BOX_REF, SPEAKER_L_BOX_REF):
        p1 = ref_to_xy(sbox[0], sbox[1])
        p2 = ref_to_xy(sbox[2], sbox[3])
        cx = (p1[0] + p2[0]) / 2.0
        cy = (p1[1] + p2[1]) / 2.0
        adds.append(box(cx - 10.0, cy - 3.5, BOT_INNER_Z - 0.2, cx + 10.0, cy + 3.5, 5.8))

    # --- 5. Rear Heatsink Exhaust Vent (Lower half in Bottom Cover) ---
    x_cur = ex0
    while x_cur + 5.0 <= ex1:
        cuts.append(box(x_cur, D - WALL - 2.0, 5.5, min(ex1, x_cur + 5.5), D + 1.0, SEAM_Z + 1.0))
        x_cur += 7.5

    # --- 6. Four Corner Foot Recesses (Ø14 mm x 0.8 mm deep) ---
    for fx, fy in [(18.0, 16.0), (W - 18.0, 16.0), (18.0, D - 16.0), (W - 18.0, D - 16.0)]:
        cuts.append(cyl_z(fx, fy, -0.5, 0.8, 7.0, 32))

    # --- 7. Passive RAM + NVMe SSD Breathing Slots (under Right-Center area) ---
    for i in range(6):
        vx = 205.0 + i * 10.0
        cuts.append(stadium_slot_z(vx, 48.0, 22.0, 2.8, -1.0, BOT_INNER_Z + 1.0, horizontal=False))

    return m3d.Manifold.batch_boolean(adds, m3d.OpType.Add) - m3d.Manifold.batch_boolean(cuts, m3d.OpType.Add)

# =============================================================================
# 6. BUILD 2-PIECE SPLIT VERSION (FOR <= 256mm HOME FDM PRINTERS)
# =============================================================================
def split_with_joiner(man: m3d.Manifold, split_x: float, z_bot: float, z_top: float, plate_z0: float, plate_z1: float):
    """Split cleanly along X = split_x with interlocking dovetail tabs in the flat ceiling/floor."""
    def make_dovetail(cy, tol=0.0):
        w_neck = 8.0 + tol * 2
        w_tip  = 12.0 + tol * 2
        length = 7.0 + tol
        pts = [
            [split_x - 0.5, cy - w_neck / 2.0],
            [split_x + length, cy - w_tip / 2.0],
            [split_x + length, cy + w_tip / 2.0],
            [split_x - 0.5, cy + w_neck / 2.0],
        ]
        cs = m3d.CrossSection([pts])
        return m3d.Manifold.extrude(cs, plate_z1 - plate_z0 + 0.4).translate([0, 0, plate_z0 - 0.2])

    left_mask  = box(-5.0, -5.0, z_bot - 5.0, split_x, D + 5.0, z_top + 5.0)
    right_mask = box(split_x, -5.0, z_bot - 5.0, W + 5.0, D + 5.0, z_top + 5.0)

    dt_pos = make_dovetail(22.0, 0.0) + make_dovetail(112.0, 0.0)
    dt_neg = make_dovetail(22.0, 0.18) + make_dovetail(112.0, 0.18)

    left_part  = man ^ (left_mask + dt_pos)
    right_part = man ^ (right_mask - dt_neg)
    return left_part, right_part

# =============================================================================
# 7. BUILD 1.5mm FAST TEST-FIT JIG PLATE (BUILT IN EXACT TOP-SHELL COORDINATES!)
# =============================================================================
def build_test_fit_plate():
    """
    Fast 1.6mm test jig sharing the EXACT mounting plane of Top Shell (Z = 14.0..21.0, flipped for bed).
    Print in ~15 min, drop the bare motherboard + daughterboard + fan D-side UP onto it to verify
    every screw hole, side port notch, and SW9209 power button alignment before printing the full case!
    """
    base = rounded_box(0, 0, TOP_INNER_Z, W, D, H, CORNER_R)
    rim  = (rounded_box(0, 0, 15.0, W, D, H, CORNER_R)
            - rounded_box(WALL, WALL, 14.0, W - WALL, D - WALL, H + 1.0, max(1.0, CORNER_R - WALL)))
    adds = [base, rim]
    cuts = []

    for _, xr, yr in MB_HOLES_REF + FAN_HOLES_REF + DB_HOLES_REF:
        x, y = ref_to_xy(xr, yr)
        adds.append(cyl_z(x, y, PCB_C_Z, TOP_INNER_Z + 0.4, 2.7, 24))
        cuts.append(cyl_z(x, y, PCB_C_Z - 0.5, H + 0.5, 0.95, 20))
    wx, wy = ref_to_xy(*WIFI_HOLE_REF)
    adds.append(cyl_z(wx, wy, WIFI_Z, TOP_INNER_Z + 0.4, 2.5, 24))
    cuts.append(cyl_z(wx, wy, WIFI_Z - 0.5, H + 0.5, 0.95, 20))

    # Through-hole Ø4.6mm directly centered over Power Button SW9209 for visual verification!
    px, py = ref_to_xy(*PWR_BTN_REF)
    cuts.append(cyl_z(px, py, TOP_INNER_Z - 0.5, H + 0.5, 2.3, 24))

    # Port cutout notches in the low rim
    for _, y_ref, pw, _, _ in RIGHT_IO_PORTS_REF:
        _, cy = ref_to_xy(16.0, y_ref)
        cuts.append(box(W - WALL - 1.5, cy - pw / 2.0, 14.0, W + 1.0, cy + pw / 2.0, TOP_INNER_Z))
    for _, y_ref, pw, _, _ in LEFT_IO_PORTS_REF:
        _, cy = ref_to_xy(335.0, y_ref)
        cuts.append(box(-1.0, cy - pw / 2.0, 14.0, WALL + 1.5, cy + pw / 2.0, TOP_INNER_Z))

    # Weight-saving windows so it prints in ~15 min
    cuts.append(rounded_box(205.0, 22.0, TOP_INNER_Z - 1.0, 280.0, 95.0, H + 1.0, 4.0))
    fcx, fcy = ref_to_xy(*FAN_ROTOR_REF)
    cuts.append(cyl_z(fcx, fcy, TOP_INNER_Z - 1.0, H + 1.0, 22.0, 36))

    return m3d.Manifold.batch_boolean(adds, m3d.OpType.Add) - m3d.Manifold.batch_boolean(cuts, m3d.OpType.Add)

# =============================================================================
# 8. BUILD PRINTABLE FEET (4x 3.8 mm tall -> 3.0mm desk lift)
# =============================================================================
def build_feet_x4():
    feet = []
    for i in range(4):
        feet.append(m3d.Manifold.cylinder(3.8, 6.75, 6.0, 36, False).translate([i * 18.0, 0, 0]))
    return m3d.Manifold.batch_boolean(feet, m3d.OpType.Add)

# =============================================================================
# 9. EXPORT ALL MODELS & VERIFY WATERTIGHTNESS
# =============================================================================
def export_part(man: m3d.Manifold, path: str, flip_top_for_printing: bool = False):
    part = man
    if flip_top_for_printing:
        # Roll 180° around Y axis so outer flat ceiling (Z=H) lies flat on Z=0 print bed
        # AND looking down at the bed matches DSC07293 (RJ45/USB on left, Type-C/Fan on right, Rear at top)!
        part = part.rotate([0, 180, 0]).translate([W, 0, H])
    tm = to_trimesh(part)
    bmin = tm.bounds[0]
    tm.apply_translation([-bmin[0], -bmin[1], -bmin[2]])
    tm.export(path)
    ext = tm.extents
    vol_cm3 = tm.volume / 1000.0
    print(f"  [OK] {os.path.basename(path):28s} | {ext[0]:6.1f} x {ext[1]:5.1f} x {ext[2]:4.1f} mm | "
          f"tris={len(tm.faces):6d} | vol={vol_cm3:5.1f} cm³ | watertight={tm.is_watertight}")
    assert tm.is_watertight, f"ERROR: {path} is NOT watertight!"
    return tm

def main():
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
    os.makedirs(out_dir, exist_ok=True)
    print("Building Top Shell (C-side UP)...")
    top_shell = build_top_shell()
    print("Building Bottom Cover (D-side DOWN)...")
    bot_cover = build_bottom_cover()
    print("Building Test-Fit Verification Plate...")
    test_plate = build_test_fit_plate()
    print("Building 4x Printable Feet...")
    feet = build_feet_x4()

    print("\nExporting Full 1-Piece STLs (for 350mm+ printers / JLCPCB / resin/PA12 service):")
    export_part(top_shell,  os.path.join(out_dir, "top_shell_full.stl"),      flip_top_for_printing=True)
    export_part(bot_cover,  os.path.join(out_dir, "bottom_cover_full.stl"),   flip_top_for_printing=False)
    export_part(test_plate, os.path.join(out_dir, "test_fit_plate_full.stl"), flip_top_for_printing=True)
    export_part(feet,       os.path.join(out_dir, "feet_x4.stl"),             flip_top_for_printing=False)

    print("\nExporting 2-Piece Staggered Split STLs (for Bambu Lab X2D 256x256 / 235.5x256 bed):")
    # Staggered brick-bond seams: Top Shell splits at X=162.5mm, Bottom Cover splits at X=181.0mm!
    # The 18.5mm overlap means Top bridges Bottom's seam & Bottom bridges Top's seam -> rock-solid rigidity!
    top_l, top_r = split_with_joiner(top_shell,  162.5, SEAM_Z, H,   TOP_INNER_Z, H)
    bot_l, bot_r = split_with_joiner(bot_cover,  181.0, 0.0, SEAM_Z, 0.0, BOT_INNER_Z)
    tst_l, tst_r = split_with_joiner(test_plate, 162.5, 12.0, H,     TOP_INNER_Z, H)
    export_part(top_l, os.path.join(out_dir, "top_shell_left.stl"),       flip_top_for_printing=True)
    export_part(top_r, os.path.join(out_dir, "top_shell_right.stl"),      flip_top_for_printing=True)
    export_part(bot_l, os.path.join(out_dir, "bottom_cover_left.stl"),    flip_top_for_printing=False)
    export_part(bot_r, os.path.join(out_dir, "bottom_cover_right.stl"),   flip_top_for_printing=False)
    export_part(tst_l, os.path.join(out_dir, "test_fit_plate_left.stl"),  flip_top_for_printing=True)
    export_part(tst_r, os.path.join(out_dir, "test_fit_plate_right.stl"), flip_top_for_printing=True)

    # Export assembled desk-orientation GLB (plus slightly exploded preview data for interactive HTML viewer)
    tm_top = to_trimesh(top_shell)
    tm_bot = to_trimesh(bot_cover)
    tm_top.visual.face_colors = [228, 233, 240, 255]
    tm_bot.visual.face_colors = [68, 76, 88, 255]
    scene = trimesh.Scene()
    scene.add_geometry(tm_bot, node_name="bottom_cover")
    scene.add_geometry(tm_top, node_name="top_shell")
    glb_path = os.path.join(out_dir, "assembled_preview.glb")
    scene.export(glb_path)
    print(f"\n[OK] Exported {glb_path}")

if __name__ == "__main__":
    main()
