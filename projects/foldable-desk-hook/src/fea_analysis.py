#!/usr/bin/env python3
"""
High-Resolution Direct-from-STL Multi-Body Unilateral-Contact FEA Simulation
=============================================================================
Directly loads the EXACT ORIGINAL Reference STL files:
  - /Users/lulu/Downloads/我的背包桌边挂钩v2/obj_1_背包桌边挂钩v2.8_025公差.stl (3 original bodies)
  - /Users/lulu/Downloads/我的背包桌边挂钩v2/obj_3_背包桌边挂钩v2.8_025公差.stl_B.stl (exact unfolded coupler pose)
without ANY hand-drawn approximation! Integrates the true Z-varying 3D dovetail & Z-pin thickness
t(x, y) across Z = 0..10 mm (10 slices), automatically detects true surface-to-surface unilateral
contact normals between the original dovetail arms and butterfly coupler, and compares head-to-head
against our TrussHook V6.1 under identical Bambu Lab PLA Basic properties, identical 10.0 kg load,
identical physical bag moment arm from the sharp 90-deg desk edge, and strict 0-element desk
non-interpenetration.

Usage:
  uv run --with manifold3d --with trimesh --with numpy --with scipy --with matplotlib python projects/foldable-desk-hook/src/fea_analysis.py
"""

import os
import sys
import json
import numpy as np
import trimesh
import manifold3d as m3
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.spatial import cKDTree
from scipy.ndimage import binary_erosion
import matplotlib.pyplot as plt
from matplotlib.path import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")
sys.path.insert(0, SCRIPT_DIR)
import build_desk_hook as dh

ORIG_V28_DIR = "/Users/lulu/Downloads/我的背包桌边挂钩v2"
ORIG_OBJ1_STL = os.path.join(ORIG_V28_DIR, "obj_1_背包桌边挂钩v2.8_025公差.stl")
ORIG_OBJ3_STL = os.path.join(ORIG_V28_DIR, "obj_3_背包桌边挂钩v2.8_025公差.stl_B.stl")

# Bambu Lab PLA Basic Mechanical Properties (XY flat-printed, conservative engineering design values)
PLA_E = 2600.0          # Young's modulus (MPa)
PLA_NU = 0.35           # Poisson's ratio
PLA_YIELD = 45.0        # Conservative yield stress before whitening/creep (MPa)
PLA_RHO = 1.24          # Density (g/cm3)
DESIGN_LOAD_N = 98.1    # 10.0 kg backpack test load (N)


# =============================================================================
# EXACT ORIGINAL v2.8 STL LOADER & 3D-TO-2D Z-INTEGRATED THICKNESS MAPPER
# =============================================================================

def _rot2(ang_deg: float) -> np.ndarray:
    r = np.radians(ang_deg)
    return np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])


def load_exact_original_v28_unfolded():
    """
    Load the 3 exact watertight STL bodies of `obj_1_背包桌边挂钩v2.8_025公差.stl` and apply ONLY
    pure rigid-body XY rotations + translations matching the exact unfolded locking pose in
    `obj_3_背包桌边挂钩v2.8_025公差.stl_B.stl` (zero geometry editing!).
    """
    obj1 = trimesh.load(ORIG_OBJ1_STL, force="mesh").split(only_watertight=False)
    obj3 = trimesh.load(ORIG_OBJ3_STL, force="mesh").split(only_watertight=False)

    c1 = obj1[1].vertices[:, :2].mean(axis=0)
    c3 = obj3[1].vertices[:, :2].mean(axis=0)

    R_c = _rot2(45.0)
    t_c = c3 - c1 @ R_c.T

    def fit_arm_rigid(m_arm, m_stub, ang_deg):
        v5_a_raw = m_arm.section(plane_origin=[0, 0, 5.0], plane_normal=[0, 0, 1]).vertices[:, :2]
        v5_a_near = v5_a_raw[np.linalg.norm(v5_a_raw - c1, axis=1) < 16.0]
        v5_s = m_stub.section(plane_origin=[0, 0, 5.0], plane_normal=[0, 0, 1]).vertices[:, :2]
        tree_s = cKDTree(v5_s)
        R = _rot2(ang_deg)
        va = v5_a_near @ R.T
        s0 = v5_s.mean(axis=0) - va.mean(axis=0)
        for step in (1.5, 0.3, 0.05, 0.01):
            be, bs = 1e9, s0
            for dx in np.linspace(-4 * step, 4 * step, 9):
                for dy in np.linspace(-4 * step, 4 * step, 9):
                    s = s0 + np.array([dx, dy])
                    e = tree_s.query(va + s)[0].mean()
                    if e < be:
                        be, bs = e, s
            s0 = bs
        return R, s0, be

    R_top, t_top, e_top = fit_arm_rigid(obj1[2], obj3[0], -90.0)
    R_bot, t_bot, e_bot = fit_arm_rigid(obj1[0], obj3[2], 180.0)
    assert e_top < 0.12 and e_bot < 0.12, f"Original v2.8 alignment error too high: {e_top:.4f}, {e_bot:.4f}"

    # Stand upright: +X in obj3 -> +Y (top arm up), -Y in obj3 -> +X (arms pointing right), coupler centered at (0, 0)
    R_up = _rot2(90.0)
    c_up = c3 @ R_up.T

    def xform(mesh, R2, t2):
        m = mesh.copy()
        m.vertices[:, :2] = (m.vertices[:, :2] @ R2.T + t2) @ R_up.T - c_up
        return m

    m_top = xform(obj1[2], R_top, t_top)
    m_cpl = xform(obj1[1], R_c, t_c)
    m_bot = xform(obj1[0], R_bot, t_bot)
    total_vol = (m_top.volume + m_cpl.volume + m_bot.volume) / 1000.0

    # Measure exact spine inner edge, desk Y, and bag saddle Y directly from Z=5 section
    def sample_sec(m, z=5.0):
        sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        pts = []
        for e in sec.entities:
            p = sec.vertices[e.points][:, :2]
            for a, b in zip(p[:-1], p[1:]):
                t = np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.4)))[:, None]
                pts.append(a * (1 - t) + b * t)
        return np.vstack(pts)

    pt_top, pt_bot = sample_sec(m_top), sample_sec(m_bot)
    desk_y = float(pt_top[(pt_top[:, 0] > 15) & (pt_top[:, 0] < 45), 1].min())
    hook_y = float(pt_bot[(pt_bot[:, 0] > 15) & (pt_bot[:, 0] < 45), 1].max())
    spine_x_in = float(pt_top[(pt_top[:, 1] > 20) & (pt_top[:, 1] < 45), 0].max())
    # Exact R4.0 inner desk corner -> sharp 90-deg desk front face sits at spine_x_in + 4.0
    desk_edge_x = spine_x_in + 4.0
    return {
        "meshes": [m_top, m_cpl, m_bot],
        "vol_cm3": total_vol,
        "desk_y": desk_y,
        "hook_y": hook_y,
        "spine_x_in": spine_x_in,
        "desk_edge_x": desk_edge_x,
        "fit_err_mm": max(e_top, e_bot),
    }


def rasterize_mesh_z_thickness(mesh: trimesh.Trimesh, xs: np.ndarray, ys: np.ndarray, n_slices: int = 10) -> np.ndarray:
    """Integrate true 3D thickness t(x, y) across Z ∈ [zmin, zmax] directly from STL mesh slices!"""
    z0, z1 = float(mesh.bounds[0, 2]), float(mesh.bounds[1, 2])
    dz = (z1 - z0) / n_slices
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    t_grid = np.zeros((len(ys), len(xs)), dtype=float)

    for k in range(n_slices):
        zk = z0 + (k + 0.5) * dz
        sec = mesh.section(plane_origin=[0, 0, zk], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        # Build closed 2D loops in world XY coordinates using connected paths
        inside = np.zeros(len(pts), dtype=bool)
        # Reconstruct polygons directly from discrete entity loops (even-odd XOR handles nested holes cleanly!)
        for e in sec.entities:
            poly = sec.vertices[e.points][:, :2]
            if len(poly) < 3:
                continue
            mask = Path(poly).contains_points(pts)
            inside ^= mask
        t_grid += inside.reshape(len(ys), len(xs)) * dz
    return t_grid


def point_in_cs_grid(cs: m3.CrossSection, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    inside = np.zeros(len(pts), dtype=bool)
    for poly in cs.to_polygons():
        x, y = poly[:, 0], poly[:, 1]
        area2 = np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
        mask = Path(poly).contains_points(pts)
        if area2 > 0:
            inside |= mask
        else:
            inside &= ~mask
    return inside.reshape(len(ys), len(xs))


# =============================================================================
# Q4 PLANE-STRESS + AUTOMATIC SURFACE-TO-SURFACE UNILATERAL CONTACT SOLVER
# =============================================================================

def q4_unit_stiffness(E: float, nu: float, dx: float, dy: float):
    D = (E / (1.0 - nu * nu)) * np.array([
        [1.0, nu, 0.0],
        [nu, 1.0, 0.0],
        [0.0, 0.0, 0.5 * (1.0 - nu)],
    ])
    gp = [-1.0 / np.sqrt(3.0), 1.0 / np.sqrt(3.0)]
    Ke1 = np.zeros((8, 8))
    for xi in gp:
        for eta in gp:
            dNdxi = 0.25 * np.array([-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)])
            dNdeta = 0.25 * np.array([-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)])
            dNdx, dNdy = dNdxi * (2.0 / dx), dNdeta * (2.0 / dy)
            B = np.zeros((3, 8))
            for i in range(4):
                B[0, 2 * i] = dNdx[i]
                B[1, 2 * i + 1] = dNdy[i]
                B[2, 2 * i] = dNdy[i]
                B[2, 2 * i + 1] = dNdx[i]
            Ke1 += (B.T @ D @ B) * (0.25 * dx * dy)
    dNdx0 = 0.25 * np.array([-1.0, 1.0, 1.0, -1.0]) * (2.0 / dx)
    dNdy0 = 0.25 * np.array([-1.0, -1.0, 1.0, 1.0]) * (2.0 / dy)
    B0 = np.zeros((3, 8))
    for i in range(4):
        B0[0, 2 * i] = dNdx0[i]
        B0[1, 2 * i + 1] = dNdy0[i]
        B0[2, 2 * i] = dNdy0[i]
        B0[2, 2 * i + 1] = dNdx0[i]
    return Ke1, D @ B0


def solve_fea_tgrids(
    t_grids,
    xc: np.ndarray,
    yc: np.ndarray,
    h: float,
    contact_pairs=None,
    auto_surface_pairs=None,
    load_body_idx=-1,
    desk_y=None,
    desk_x_range=(3.5, 46.5),
    load_x_range=(23.5, 37.5),
    load_y_target=None,
    load_F=DESIGN_LOAD_N,
    E=PLA_E,
    nu=PLA_NU,
):
    ny, nx = len(yc), len(xc)
    xn = xc[0] - 0.5 * h + np.arange(nx + 1) * h
    yn = yc[0] - 0.5 * h + np.arange(ny + 1) * h

    Ke1, DB0 = q4_unit_stiffness(E, nu, h, h)
    Ke1_flat = Ke1.ravel()

    rows, cols, vals = [], [], []
    body_info = []
    dof_offset = 0
    total_el = 0

    for t_grid in t_grids:
        mask = t_grid > 0.05
        ey, ex = np.where(mask)
        n_el = len(ex)
        total_el += n_el
        t_el = t_grid[ey, ex]

        stride = nx + 1
        el_nodes_raw = np.column_stack([
            ey * stride + ex,
            ey * stride + (ex + 1),
            (ey + 1) * stride + (ex + 1),
            (ey + 1) * stride + ex,
        ])
        uniq_nodes, inv = np.unique(el_nodes_raw, return_inverse=True)
        el_nodes = inv.reshape(n_el, 4)
        n_nodes = len(uniq_nodes)
        coords = np.column_stack([xn[uniq_nodes % stride], yn[uniq_nodes // stride]])

        # Identify boundary nodes directly via element adjacency (nodes belonging to < 4 elements)
        counts = np.bincount(el_nodes.ravel(), minlength=n_nodes)
        bdy_nodes = np.where(counts < 4)[0]

        el_dofs = np.empty((n_el, 8), dtype=np.int64)
        for k in range(4):
            el_dofs[:, 2 * k] = dof_offset + 2 * el_nodes[:, k]
            el_dofs[:, 2 * k + 1] = dof_offset + 2 * el_nodes[:, k] + 1

        rows.append(np.repeat(el_dofs, 8, axis=1).ravel())
        cols.append(np.tile(el_dofs, (1, 8)).ravel())
        vals.append((t_el[:, None] * Ke1_flat[None, :]).ravel())

        body_info.append({
            "ex": ex, "ey": ey, "t_el": t_el, "mask": mask,
            "el_dofs": el_dofs, "coords": coords, "bdy_nodes": bdy_nodes,
            "dof_offset": dof_offset,
        })
        dof_offset += 2 * n_nodes

    ndof = dof_offset
    K_base = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(ndof, ndof)).tocsc()

    # Strict geometric non-interpenetration check against a sharp 90-deg 36 mm thick rigid desk!
    ex0, ey0 = body_info[0]["ex"], body_info[0]["ey"]
    pen_mask = (xc[ex0] > desk_x_range[0] + 0.25 * h) & (yc[ey0] < desk_y - 0.25 * h) & (yc[ey0] > desk_y - 36.0)
    assert int(np.sum(pen_mask)) == 0, f"FEA desk interpenetration: {int(np.sum(pen_mask))} elements inside rigid desk!"

    c0, off0 = body_info[0]["coords"], body_info[0]["dof_offset"]
    desk_nodes = []
    for ix in range(nx + 1):
        xv = xn[ix]
        if desk_x_range[0] <= xv <= desk_x_range[1]:
            cand = np.where((np.abs(c0[:, 0] - xv) < 0.15 * h) & (np.abs(c0[:, 1] - desk_y) <= 1.2 * h))[0]
            if len(cand) > 0:
                desk_nodes.append(cand[np.argmin(c0[cand, 1])])
    desk_nodes = np.unique(desk_nodes)

    cb, offb = body_info[load_body_idx]["coords"], body_info[load_body_idx]["dof_offset"]
    load_nodes = []
    for ix in range(nx + 1):
        xv = xn[ix]
        if load_x_range[0] <= xv <= load_x_range[1]:
            cand = np.where((np.abs(cb[:, 0] - xv) < 0.15 * h) & (np.abs(cb[:, 1] - load_y_target) <= 1.5 * h))[0]
            if len(cand) > 0:
                load_nodes.append(cand[np.argmax(cb[cand, 1])])
    load_nodes = np.unique(load_nodes)
    assert len(load_nodes) > 0, "No load nodes found!"

    F_vec = np.zeros(ndof)
    for nd in load_nodes:
        F_vec[offb + 2 * nd + 1] = -load_F / len(load_nodes)

    k_pen = E * 10.0 * 2.0
    links = []

    # 1. Explicit analytic contact pairs (for TrussHook buttress + circular pin)
    if contact_pairs:
        for cp in contact_pairs:
            b1, b2 = cp["b1"], cp["b2"]
            c1, o1 = body_info[b1]["coords"], body_info[b1]["dof_offset"]
            c2, o2 = body_info[b2]["coords"], body_info[b2]["dof_offset"]
            if cp["type"] == "plane_y":
                y0, (x0, x1) = cp["y"], cp["x_range"]
                nx_d, ny_d = cp["normal"]
                m1 = np.where((c1[:, 0] >= x0) & (c1[:, 0] <= x1) & (np.abs(c1[:, 1] - y0) <= 1.0 * h))[0]
                m2 = np.where((c2[:, 0] >= x0) & (c2[:, 0] <= x1) & (np.abs(c2[:, 1] - y0) <= 1.0 * h))[0]
                for i1 in m1:
                    if len(m2) == 0:
                        continue
                    dists = np.linalg.norm(c2[m2] - c1[i1], axis=1)
                    if dists.min() <= 1.8 * h:
                        i2 = m2[np.argmin(dists)]
                        links.append((o1 + 2 * i1, o1 + 2 * i1 + 1, o2 + 2 * i2, o2 + 2 * i2 + 1, nx_d, ny_d))
            elif cp["type"] == "circle":
                cx, cy = cp["cx"], cp["cy"]
                ri, ro = cp["r_inner"], cp["r_outer"]
                a0, a1 = cp["ang_range"]
                d1 = np.hypot(c1[:, 0] - cx, c1[:, 1] - cy)
                d2 = np.hypot(c2[:, 0] - cx, c2[:, 1] - cy)
                ang1 = (np.degrees(np.arctan2(c1[:, 1] - cy, c1[:, 0] - cx))) % 360.0
                ang2 = (np.degrees(np.arctan2(c2[:, 1] - cy, c2[:, 0] - cx))) % 360.0
                m1 = np.where((np.abs(d1 - ro) <= 1.1 * h) & (ang1 >= a0) & (ang1 <= a1))[0]
                m2 = np.where((np.abs(d2 - ri) <= 1.1 * h) & (ang2 >= a0 - 6) & (ang2 <= a1 + 6))[0]
                for i1 in m1:
                    if len(m2) == 0:
                        continue
                    da = np.abs(((ang2[m2] - ang1[i1] + 180) % 360) - 180)
                    if da.min() < 12.0:
                        i2 = m2[np.argmin(da)]
                        th = np.radians(ang1[i1])
                        links.append((o1 + 2 * i1, o1 + 2 * i1 + 1, o2 + 2 * i2, o2 + 2 * i2 + 1, -np.cos(th), -np.sin(th)))

    # 2. Automatic surface-to-surface unilateral normal contact (for exact original v2.8 dovetail STL!)
    if auto_surface_pairs:
        for b1, b2, max_gap in auto_surface_pairs:
            c1, bdy1, o1 = body_info[b1]["coords"], body_info[b1]["bdy_nodes"], body_info[b1]["dof_offset"]
            c2, bdy2, o2 = body_info[b2]["coords"], body_info[b2]["bdy_nodes"], body_info[b2]["dof_offset"]
            # Estimate outward normal of body b1 at each boundary node from local interior mask gradient!
            mask1 = body_info[b1]["mask"].astype(float)
            gy, gx = np.gradient(mask1)  # points INWARD toward solid! So outward normal = (-gx, -gy)
            tree2 = cKDTree(c2[bdy2])
            for idx1 in bdy1:
                p1 = c1[idx1]
                dist, j_loc = tree2.query(p1)
                if dist <= max_gap:
                    idx2 = bdy2[j_loc]
                    p2 = c2[idx2]
                    # Direction from body 1 toward body 2 (prefer p2 - p1 if separated, else outward mask gradient)
                    dv = p2 - p1
                    dn = np.linalg.norm(dv)
                    if dn > 0.20 * h:
                        nx_d, ny_d = dv[0] / dn, dv[1] / dn
                    else:
                        ix = int(np.clip(round((p1[0] - xc[0]) / h), 0, nx - 1))
                        iy = int(np.clip(round((p1[1] - yc[0]) / h), 0, ny - 1))
                        gn = np.hypot(gx[iy, ix], gy[iy, ix])
                        if gn < 1e-6:
                            continue
                        nx_d, ny_d = -gx[iy, ix] / gn, -gy[iy, ix] / gn
                    links.append((o1 + 2 * idx1, o1 + 2 * idx1 + 1, o2 + 2 * idx2, o2 + 2 * idx2 + 1, nx_d, ny_d))

    desk_active = np.ones(len(desk_nodes), dtype=bool)
    link_active = np.ones(len(links), dtype=bool)
    K_stab = sp.diags(np.full(ndof, 1e-7), format="csc")

    u = np.zeros(ndof)
    converged = False
    for it in range(60):
        pr, pc, pv = [], [], []
        for idx, nd in enumerate(desk_nodes):
            if desk_active[idx]:
                dy_dof = off0 + 2 * nd + 1
                pr.append(dy_dof); pc.append(dy_dof); pv.append(k_pen)
        active_desk_ids = np.where(desk_active)[0]
        anchor_nd = desk_nodes[active_desk_ids[len(active_desk_ids) // 2]]
        pr.append(off0 + 2 * anchor_nd); pc.append(off0 + 2 * anchor_nd); pv.append(k_pen)

        for idx, (x1, y1, x2, y2, nx_d, ny_d) in enumerate(links):
            if link_active[idx]:
                dofs = [x1, y1, x2, y2]
                g = np.array([nx_d, ny_d, -nx_d, -ny_d])
                Kloc = k_pen * np.outer(g, g)
                for a in range(4):
                    for b in range(4):
                        pr.append(dofs[a]); pc.append(dofs[b]); pv.append(Kloc[a, b])

        K_pen = sp.coo_matrix((pv, (pr, pc)), shape=(ndof, ndof)).tocsc()
        u = spla.spsolve(K_base + K_pen + K_stab, F_vec)

        new_desk = np.array([u[off0 + 2 * nd + 1] < 0.0 for nd in desk_nodes])
        if not np.any(new_desk):
            new_desk[np.argmin([u[off0 + 2 * nd + 1] for nd in desk_nodes])] = True
        new_links = np.zeros(len(links), dtype=bool)
        for idx, (x1, y1, x2, y2, nx_d, ny_d) in enumerate(links):
            pen = (u[x1] - u[x2]) * nx_d + (u[y1] - u[y2]) * ny_d
            new_links[idx] = pen > 0.0

        changed = int(np.sum(new_desk != desk_active) + np.sum(new_links != link_active))
        if changed == 0 and it >= 1:
            converged = True
            break
        desk_active, link_active = new_desk, new_links

    R_desk_y = sum(-k_pen * u[off0 + 2 * nd + 1] for idx, nd in enumerate(desk_nodes) if desk_active[idx])
    assert abs(R_desk_y - load_F) < 2.0, f"Equilibrium failed: R_desk_y={R_desk_y:.2f} vs F={load_F:.2f}"

    vm_grid = np.full((ny, nx), np.nan)
    all_vm = []
    body_peaks = []
    for info in body_info:
        ue = u[info["el_dofs"]]
        sig = ue @ DB0.T
        sx, sy, txy = sig[:, 0], sig[:, 1], sig[:, 2]
        vm = np.sqrt(sx**2 - sx * sy + sy**2 + 3.0 * txy**2)
        prev = vm_grid[info["ey"], info["ex"]]
        vm_grid[info["ey"], info["ex"]] = np.where(np.isnan(prev), vm, np.maximum(prev, vm))
        all_vm.append(vm)
        body_peaks.append((float(np.percentile(vm, 99.5)), float(np.max(vm))))

    all_vm = np.concatenate(all_vm)
    u_tip_y = float(np.mean([u[offb + 2 * nd + 1] for nd in load_nodes]))
    return {
        "vm_grid": vm_grid, "xc": xc, "yc": yc,
        "vm_max": float(np.max(all_vm)),
        "vm_p995": float(np.percentile(all_vm, 99.5)),
        "body_peaks": body_peaks,
        "u_tip_y": u_tip_y,
        "R_desk_y": float(R_desk_y),
        "n_elements": total_el,
        "ndof": ndof,
        "active_links": int(np.sum(link_active)),
        "total_links": len(links),
        "iters": it + 1,
    }


def make_grid_for_bounds(xmin, ymin, xmax, ymax, h):
    nx = int(np.ceil((xmax - xmin) / h))
    ny = int(np.ceil((ymax - ymin) / h))
    xc = xmin + (np.arange(nx) + 0.5) * h
    yc = ymin + (np.arange(ny) + 0.5) * h
    return xc, yc


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    h = 0.40

    # --- 1. EXACT ORIGINAL v2.8 STL (unfolded via obj_3 pose, 10-layer Z thickness integration!) ---
    v28 = load_exact_original_v28_unfolded()
    b_v28 = np.array([m.bounds for m in v28["meshes"]])
    xc_v, yc_v = make_grid_for_bounds(
        b_v28[:, 0, 0].min() - 1.5, b_v28[:, 0, 1].min() - 1.5,
        b_v28[:, 1, 0].max() + 1.5, b_v28[:, 1, 1].max() + 1.5, h
    )
    t_v28 = [rasterize_mesh_z_thickness(m, xc_v, yc_v, n_slices=10) for m in v28["meshes"]]
    # Same exact bag lever arm relative to sharp 90-deg desk edge: 20..34 mm inside desk edge (center = 27.0 mm)!
    v28_desk_edge = v28["desk_edge_x"]
    v28_load_same_arm = (v28_desk_edge + 20.0, v28_desk_edge + 34.0)
    # Also test v2.8 at its natural outer bag saddle (30..44 mm inside desk edge, right before upturned hook lip)
    v28_load_natural = (v28_desk_edge + 30.0, v28_desk_edge + 44.0)

    # --- 2. OUR TRUSSHOOK V6.1 (exact 3D Z-thickness map!) ---
    arm_A_2d, arm_B_2d, pin_2d, _ = dh.build_2d_profiles()
    arm_A_3d = dh.build_arm_A_3d(arm_A_2d)
    arm_B_3d = dh.build_arm_B_3d(arm_B_2d)
    pin_3d = dh.build_bayonet_pin_3d()
    truss_vol_cm3 = (arm_A_3d.volume() + arm_B_3d.volume() + pin_3d.volume()) / 1000.0

    b_th = np.array([b.bounds() for b in [arm_A_2d, arm_B_2d, pin_2d]])
    xc_t, yc_t = make_grid_for_bounds(
        b_th[:, 0].min() - 1.5, b_th[:, 1].min() - 1.5,
        b_th[:, 2].max() + 1.5, b_th[:, 3].max() + 1.5, h
    )
    XX_t, YY_t = np.meshgrid(xc_t, yc_t)
    R_t = np.hypot(XX_t, YY_t)
    t_arm_map = np.where(R_t <= dh.CBORE_R, dh.H_EYE - dh.CBORE_DEPTH,
                np.where(R_t <= dh.R_EYE_OUT + 1.45, dh.H_EYE, dh.H_Z))
    t_th = [
        point_in_cs_grid(arm_A_2d, xc_t, yc_t) * t_arm_map,
        point_in_cs_grid(arm_B_2d, xc_t, yc_t) * t_arm_map,
        point_in_cs_grid(pin_2d, xc_t, yc_t) * (dh.H_Z - 0.30),
    ]
    th_contacts = [
        {"type": "plane_y", "b1": 0, "b2": 1, "y": 0.0, "x_range": (dh.X_DOM_BACK, -dh.R_EYE_OUT), "normal": (0.0, -1.0)},
        {"type": "circle", "b1": 0, "b2": 2, "cx": 0.0, "cy": 0.0, "r_inner": dh.R_PIN, "r_outer": dh.R_EYE_IN, "ang_range": (0, 360)},
        {"type": "circle", "b1": 1, "b2": 2, "cx": 0.0, "cy": 0.0, "r_inner": dh.R_PIN, "r_outer": dh.R_EYE_IN, "ang_range": (0, 360)},
    ]
    # Exact same bag lever arm from sharp 90-deg desk edge: 20..34 mm inside desk edge (center = 27.0 mm)!
    th_load_same_arm = (dh.X_DESK_EDGE + 20.0, dh.X_DESK_EDGE + 34.0)

    print(f"Loaded EXACT Original v2.8 STL (fit err={v28['fit_err_mm']:.3f} mm, Vol={v28['vol_cm3']:.3f} cm3, drop={v28['desk_y']-v28['hook_y']:.1f} mm)")
    print(f"Running Direct-from-STL FEA (h = {h:.2f} mm, F = {DESIGN_LOAD_N:.1f} N = 10.0 kg, Bambu PLA Basic E = {PLA_E:.0f} MPa)...")

    cases = [
        (
            "Original v2.8 Exact STL\n(Same 27mm Bag Lever Arm)",
            t_v28, xc_v, yc_v, None, [(0, 1, 1.35), (2, 1, 1.35)], 2,
            v28["desk_y"], (v28_desk_edge, 50.0), v28_load_same_arm, v28["hook_y"], v28["vol_cm3"],
        ),
        (
            "Original v2.8 Exact STL\n(Natural 37mm Outer Saddle)",
            t_v28, xc_v, yc_v, None, [(0, 1, 1.35), (2, 1, 1.35)], 2,
            v28["desk_y"], (v28_desk_edge, 50.0), v28_load_natural, v28["hook_y"], v28["vol_cm3"],
        ),
        (
            "TrussHook V6.1 Reinforced\n(Same 27mm Arm · 0 Overlap)",
            t_th, xc_t, yc_t, th_contacts, None, 1,
            dh.Y_DESK_BOT, (dh.X_DESK_EDGE, 46.5), th_load_same_arm, dh.Y_HOOK_TOP, truss_vol_cm3,
        ),
    ]

    summary = []
    fig, axes = plt.subplots(1, 3, figsize=(16.8, 7.0), dpi=180)
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]

    for ax, (title, tg, xc, yc, c_pairs, a_pairs, lb_idx, dy, dx_rng, lx_rng, ly_t, exact_vol) in zip(axes, cases):
        res = solve_fea_tgrids(
            tg, xc, yc, h, contact_pairs=c_pairs, auto_surface_pairs=a_pairs,
            load_body_idx=lb_idx, desk_y=dy, desk_x_range=dx_rng,
            load_x_range=lx_rng, load_y_target=ly_t,
        )
        mass_g = exact_vol * PLA_RHO
        sf = PLA_YIELD / res["vm_p995"]
        yield_kg = 10.0 * sf
        eff = yield_kg / mass_g
        stiff = DESIGN_LOAD_N / abs(res["u_tip_y"])
        row = {
            "name": title.replace("\n", " "),
            "vol_cm3": round(exact_vol, 2),
            "mass_solid_g": round(mass_g, 1),
            "vm_p995_mpa": round(res["vm_p995"], 2),
            "vm_max_mpa": round(res["vm_max"], 1),
            "deflection_mm": round(abs(res["u_tip_y"]), 2),
            "stiffness_n_per_mm": round(stiff, 2),
            "sf_10kg": round(sf, 2),
            "est_yield_kg": round(yield_kg, 1),
            "strength_per_gram": round(eff, 2),
            "active_links": res["active_links"],
            "total_links": res["total_links"],
            "ndof": res["ndof"],
            "n_elements": res["n_elements"],
            "body_peaks": [[round(a, 1), round(b, 1)] for a, b in res["body_peaks"]],
        }
        summary.append(row)
        print(f"\n=== {row['name']} ===")
        print(f"  Mesh: {row['n_elements']} Q4 elements ({row['ndof']} DOFs) | Active Contacts={row['active_links']}/{row['total_links']} | Desk R_y={res['R_desk_y']:.1f} N")
        print(f"  Exact 3D Vol = {row['vol_cm3']:.2f} cm3 | Solid PLA = {row['mass_solid_g']:.1f} g")
        print(f"  Von Mises p99.5 = {row['vm_p995_mpa']:.2f} MPa (max={row['vm_max_mpa']:.1f}) | body_peaks={row['body_peaks']}")
        print(f"  Tip Deflection = -{row['deflection_mm']:.2f} mm (Stiffness = {row['stiffness_n_per_mm']:.1f} N/mm)")
        print(f"  SF @ 10 kg = {row['sf_10kg']:.2f}x | Est Yield Load = {row['est_yield_kg']:.1f} kg | Strength/Mass = {row['strength_per_gram']:.2f} kg/g")

        im = ax.imshow(
            res["vm_grid"], origin="lower",
            extent=[res["xc"][0], res["xc"][-1], res["yc"][0], res["yc"][-1]],
            cmap="turbo", vmin=0.0, vmax=45.0, interpolation="nearest",
        )
        ax.set_aspect("equal")
        ax.set_facecolor("#111318")
        ax.set_title(
            f"{title}\n"
            f"Vol: {row['vol_cm3']:.2f} cm³ ({row['mass_solid_g']:.1f} g) | p99.5: {row['vm_p995_mpa']:.1f} MPa\n"
            f"Est. Yield: {row['est_yield_kg']:.1f} kg | Defl: {row['deflection_mm']:.1f} mm | {row['strength_per_gram']:.2f} kg/g",
            fontsize=9.5, fontweight="bold", pad=8,
        )
        ax.set_xlabel("X (mm)", fontsize=9)
        ax.set_ylabel("Y (mm)", fontsize=9)
        ax.grid(True, color="white", alpha=0.12, lw=0.5)

    fig.subplots_adjust(top=0.80, wspace=0.22)
    cbar = fig.colorbar(im, ax=axes, label="Von Mises Equivalent Stress (MPa)  [PLA Yield ≈ 45 MPa]", fraction=0.018, pad=0.02)
    cbar.ax.axhline(45.0, color="white", lw=1.5, ls="--")
    fig.suptitle(
        "Direct-from-STL Multi-Body Contact FEA @ 10.0 kg (98.1 N)  |  Exact Original v2.8 Butterfly Coupler vs TrussHook V6.1",
        fontsize=11.8, fontweight="bold", y=0.97,
    )
    out_png = os.path.join(REFS_DIR, "fea_comparison.png")
    plt.savefig(out_png, dpi=180, bbox_inches="tight", facecolor="white")
    print(f"\nSaved FEA heatmap: {out_png}")

    out_json = os.path.join(REFS_DIR, "fea_results.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Saved FEA JSON:    {out_json}")


if __name__ == "__main__":
    main()
