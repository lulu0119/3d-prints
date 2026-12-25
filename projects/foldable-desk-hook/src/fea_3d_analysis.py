#!/usr/bin/env python3
"""
True 3D Solid Multi-Body Unilateral-Contact FEA Simulation (Hex8 Brick Elements + AMG-PCG)
==========================================================================================
Directly compares ALL THREE 3D solid models under identical 10.0 kg (98.1 N) backpack load:
  1. Original Reference v2.8 Exact STL (3 bodies: Top Arm + Butterfly Coupler + Bottom Arm)
  2. TrussHook V6.2 Lightweight        (3 bodies: Arm A + Arm B + Ø7.2 mm Bayonet Pin)
  3. TrussHook V7 HD Heavy-Duty        (3 bodies: Arm A + Arm B + Ø9.2 mm Bayonet Pin + 12.8 mm Hub)

Unlike 2.5D plane-stress FEA, this full 3D Hex8 solid solver computes:
  - Full 3D displacement field (ux, uy, uz): captures out-of-plane Z-prying, hinge twist, and pin bending
  - Full 3D stress tensor (sxx, syy, szz, txy, tyz, txz):
      * True 3D Von Mises equivalent stress (vs PLA XY yield ~45 MPa)
      * Z-axis interlayer tensile/peel stress szz+ (critical FDM layer delamination risk, ~20 MPa limit)
      * Transverse Z-shear tau_z = sqrt(txz^2 + tyz^2) (pin & half-lap bearing shear)
  - True 3D surface-to-surface unilateral contact (including half-lap Z-face contact, counterbore-to-head
    and counterbore-to-wing axial clamping, radial bore bearing, buttress stop, and v2.8 3D dovetail lips).

Usage:
  uv run --with pyamg --with scipy --with numpy --with trimesh --with manifold3d --with matplotlib --with pillow python projects/foldable-desk-hook/src/fea_3d_analysis.py
"""

import os
import sys
import time
import json
import numpy as np
import trimesh
import manifold3d as m3
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.spatial import cKDTree
import pyamg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")
sys.path.insert(0, SCRIPT_DIR)

import fea_analysis as fa2d
import build_desk_hook as v62
import build_desk_hook_hd as v7hd

# Bambu Lab PLA Basic Mechanical Properties (engineering design values)
PLA_E = 2600.0          # Young's modulus (MPa)
PLA_NU = 0.35           # Poisson's ratio
PLA_YIELD_XY = 45.0     # In-plane XY conservative yield stress (MPa)
PLA_YIELD_Z = 20.0      # Conservative FDM Z-layer adhesion tensile limit (MPa)
PLA_RHO = 1.24          # Solid density (g/cm3)
DESIGN_LOAD_N = 98.1    # 10.0 kg test load (N)


# =============================================================================
# 1. EXACT 3D HEX8 SOLID ELEMENT MATRICES (2x2x2 GAUSS QUADRATURE)
# =============================================================================

def hex8_matrices(E: float, nu: float, hx: float, hy: float, hz: float):
    """Return exact 24x24 Hex8 stiffness matrix Ke and 6x24 center stress matrix DB0."""
    lam = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    mu = E / (2.0 * (1.0 + nu))
    D = np.array([
        [lam + 2 * mu, lam, lam, 0.0, 0.0, 0.0],
        [lam, lam + 2 * mu, lam, 0.0, 0.0, 0.0],
        [lam, lam, lam + 2 * mu, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, mu, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, mu, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, mu],
    ], dtype=np.float64)

    # Local node signs (xi, eta, zeta) in {-1, +1}^3 matching (x0,y0,z0)..(x0,y1,z1)
    # 0:(0,0,0), 1:(1,0,0), 2:(1,1,0), 3:(0,1,0), 4:(0,0,1), 5:(1,0,1), 6:(1,1,1), 7:(0,1,1)
    xi_n = np.array([-1, 1, 1, -1, -1, 1, 1, -1], dtype=np.float64)
    et_n = np.array([-1, -1, 1, 1, -1, -1, 1, 1], dtype=np.float64)
    ze_n = np.array([-1, -1, -1, -1, 1, 1, 1, 1], dtype=np.float64)

    def B_at(xi, et, ze):
        dNdxi = 0.125 * xi_n * (1.0 + et_n * et) * (1.0 + ze_n * ze)
        dNdet = 0.125 * et_n * (1.0 + xi_n * xi) * (1.0 + ze_n * ze)
        dNdze = 0.125 * ze_n * (1.0 + xi_n * xi) * (1.0 + et_n * et)
        dNdx = dNdxi * (2.0 / hx)
        dNdy = dNdet * (2.0 / hy)
        dNdz = dNdze * (2.0 / hz)
        B = np.zeros((6, 24), dtype=np.float64)
        for i in range(8):
            c = 3 * i
            B[0, c] = dNdx[i]
            B[1, c + 1] = dNdy[i]
            B[2, c + 2] = dNdz[i]
            B[3, c] = dNdy[i]
            B[3, c + 1] = dNdx[i]
            B[4, c + 1] = dNdz[i]
            B[4, c + 2] = dNdy[i]
            B[5, c] = dNdz[i]
            B[5, c + 2] = dNdx[i]
        return B

    gp = (-1.0 / np.sqrt(3.0), 1.0 / np.sqrt(3.0))
    detJ = 0.125 * hx * hy * hz
    Ke = np.zeros((24, 24), dtype=np.float64)
    for xi in gp:
        for et in gp:
            for ze in gp:
                B = B_at(xi, et, ze)
                Ke += (B.T @ D @ B) * detJ

    DB0 = D @ B_at(0.0, 0.0, 0.0)
    return Ke, DB0


# =============================================================================
# 2. FAST EXACT 3D SLICE-BY-SLICE VOXELIZATION FOR TRIMESH & MANIFOLD3D
# =============================================================================

def _rasterize_trimesh_slice(mesh: trimesh.Trimesh, z: float, pts_xy: np.ndarray, ny: int, nx: int) -> np.ndarray:
    sec = mesh.section(plane_origin=[0.0, 0.0, z], plane_normal=[0.0, 0.0, 1.0])
    if sec is None:
        return np.zeros((ny, nx), dtype=bool)
    inside = np.zeros(len(pts_xy), dtype=bool)
    for e in sec.entities:
        poly = sec.vertices[e.points][:, :2]
        if len(poly) < 3:
            continue
        inside ^= Path(poly).contains_points(pts_xy)
    return inside.reshape(ny, nx)


def _rasterize_manifold_slice(man: m3.Manifold, z: float, pts_xy: np.ndarray, ny: int, nx: int) -> np.ndarray:
    cs = man.slice(float(z))
    polys = cs.to_polygons()
    if not polys:
        return np.zeros((ny, nx), dtype=bool)
    inside = np.zeros(len(pts_xy), dtype=bool)
    for poly in polys:
        if len(poly) < 3:
            continue
        inside ^= Path(poly).contains_points(pts_xy)
    return inside.reshape(ny, nx)


def voxelize_body(obj, xs: np.ndarray, ys: np.ndarray, zs: np.ndarray) -> np.ndarray:
    """Return 3D boolean occupancy array of shape (nz, ny, nx)."""
    nx, ny, nz = len(xs), len(ys), len(zs)
    XX, YY = np.meshgrid(xs, ys)
    pts_xy = np.column_stack([XX.ravel(), YY.ravel()])
    occ = np.zeros((nz, ny, nx), dtype=bool)

    if isinstance(obj, trimesh.Trimesh):
        zmin, zmax = float(obj.bounds[0, 2]), float(obj.bounds[1, 2])
        for iz, z in enumerate(zs):
            if zmin + 1e-4 < z < zmax - 1e-4:
                occ[iz] = _rasterize_trimesh_slice(obj, z, pts_xy, ny, nx)
    else:
        bb = obj.bounding_box()
        zmin, zmax = float(bb[2]), float(bb[5])
        for iz, z in enumerate(zs):
            if zmin + 1e-4 < z < zmax - 1e-4:
                occ[iz] = _rasterize_manifold_slice(obj, z, pts_xy, ny, nx)

    # Keep only the largest 6-connected component per solid body to avoid isolated floating voxel specks
    from scipy.ndimage import label
    labeled, n_comp = label(occ)
    if n_comp > 1:
        sizes = np.bincount(labeled.ravel())
        sizes[0] = 0
        occ = labeled == np.argmax(sizes)
    return occ


# =============================================================================
# 3. TRUE 3D MULTI-BODY UNILATERAL CONTACT SOLVER (BSR + PyAMG PCG)
# =============================================================================

def assemble_body_hex8(occ: np.ndarray, xn: np.ndarray, yn: np.ndarray, zn: np.ndarray, Ke: np.ndarray, node_offset: int):
    """Build node coordinates, element connectivity, boundary normals, and sparse K for one 3D body."""
    nz, ny, nx = occ.shape
    ez, ey, ex = np.where(occ)
    n_el = len(ex)

    sx = 1
    sy = nx + 1
    sz = (nx + 1) * (ny + 1)
    base = ez * sz + ey * sy + ex * sx

    # 8 corner indices matching hex8_matrices node ordering
    offsets = np.array([
        0,
        sx,
        sx + sy,
        sy,
        sz,
        sx + sz,
        sx + sy + sz,
        sy + sz,
    ], dtype=np.int64)
    el_nodes_raw = base[:, None] + offsets[None, :]
    uniq_grid_ids, inv = np.unique(el_nodes_raw, return_inverse=True)
    el_nodes = inv.reshape(n_el, 8)
    n_nodes = len(uniq_grid_ids)

    iz_n = uniq_grid_ids // sz
    rem = uniq_grid_ids % sz
    iy_n = rem // sy
    ix_n = rem % sy
    coords = np.column_stack([xn[ix_n], yn[iy_n], zn[iz_n]]).astype(np.float64)

    # Compute exact discrete outward surface normal at every node from its 8 surrounding voxel slots
    # Each element has 8 corners; corner k sees the voxel center in direction (-xi_k, -et_k, -ze_k),
    # so the OUTWARD direction pointing away from the occupied voxel is (+xi_k, +et_k, +ze_k) wait:
    # Corner 0=(0,0,0) has voxel at (+0.5,+0.5,+0.5) -> outward normal points (-1,-1,-1) = (xi_0, et_0, ze_0)!
    # Let's verify: corner 1=(1,0,0) has voxel at (-0.5,+0.5,+0.5) -> outward points (+1,-1,-1) = (xi_1, et_1, ze_1)!
    xi_n = np.array([-1, 1, 1, -1, -1, 1, 1, -1], dtype=np.float64)
    et_n = np.array([-1, -1, 1, 1, -1, -1, 1, 1], dtype=np.float64)
    ze_n = np.array([-1, -1, -1, -1, 1, 1, 1, 1], dtype=np.float64)

    adj_count = np.bincount(el_nodes.ravel(), minlength=n_nodes)
    nrm = np.zeros((n_nodes, 3), dtype=np.float64)
    for k in range(8):
        np.add.at(nrm[:, 0], el_nodes[:, k], xi_n[k])
        np.add.at(nrm[:, 1], el_nodes[:, k], et_n[k])
        np.add.at(nrm[:, 2], el_nodes[:, k], ze_n[k])

    bdy_nodes = np.where(adj_count < 8)[0]
    bdy_nrm = nrm[bdy_nodes]
    norms = np.linalg.norm(bdy_nrm, axis=1, keepdims=True)
    valid = norms[:, 0] > 1e-8
    bdy_nodes = bdy_nodes[valid]
    bdy_nrm = bdy_nrm[valid] / norms[valid]

    # Chunked vectorized sparse matrix assembly for low peak memory
    global_nodes = el_nodes + node_offset
    el_dofs = np.empty((n_el, 24), dtype=np.int32)
    for k in range(8):
        el_dofs[:, 3 * k] = 3 * global_nodes[:, k]
        el_dofs[:, 3 * k + 1] = 3 * global_nodes[:, k] + 1
        el_dofs[:, 3 * k + 2] = 3 * global_nodes[:, k] + 2

    return {
        "ex": ex, "ey": ey, "ez": ez,
        "n_el": n_el, "n_nodes": n_nodes,
        "node_offset": node_offset,
        "el_nodes": el_nodes,
        "el_dofs": el_dofs,
        "coords": coords,
        "bdy_nodes": bdy_nodes,
        "bdy_nrm": bdy_nrm,
    }


def assemble_global_K(bodies, Ke: np.ndarray, total_nodes: int) -> sp.csr_matrix:
    ndof = 3 * total_nodes
    Ke_flat = Ke.ravel()
    K_acc = sp.csr_matrix((ndof, ndof), dtype=np.float64)
    chunk = 8000
    for b in bodies:
        ed = b["el_dofs"]
        n_el = b["n_el"]
        for s in range(0, n_el, chunk):
            e = min(s + chunk, n_el)
            sub = ed[s:e]
            r = np.repeat(sub, 24, axis=1).ravel()
            c = np.tile(sub, (1, 24)).ravel()
            v = np.tile(Ke_flat, e - s)
            K_acc = K_acc + sp.coo_matrix((v, (r, c)), shape=(ndof, ndof)).tocsr()
    return K_acc


def build_contact_links_3d(bodies, body_pairs, max_gap: float):
    """Automatically detect opposing 3D surface-to-surface unilateral contact node pairs."""
    links = []  # list of (g_node1, g_node2, nx, ny, nz)
    for b1_idx, b2_idx in body_pairs:
        b1, b2 = bodies[b1_idx], bodies[b2_idx]
        c1, n1, bn1, off1 = b1["coords"][b1["bdy_nodes"]], b1["bdy_nrm"], b1["bdy_nodes"], b1["node_offset"]
        c2, n2, bn2, off2 = b2["coords"][b2["bdy_nodes"]], b2["bdy_nrm"], b2["bdy_nodes"], b2["node_offset"]

        tree2 = cKDTree(c2)
        dists, idxs2 = tree2.query(c1, distance_upper_bound=max_gap)
        valid = np.isfinite(dists)
        for i1_loc in np.where(valid)[0]:
            i2_loc = idxs2[i1_loc]
            p1, p2 = c1[i1_loc], c2[i2_loc]
            o1, o2 = n1[i1_loc], n2[i2_loc]
            # Must be opposing surfaces (outward normals pointing roughly opposite)
            if float(np.dot(o1, o2)) > -0.20:
                continue
            dv = p2 - p1
            dn = float(np.linalg.norm(dv))
            # Prefer exact separation vector if clearly separated & aligned with outward normal
            if dn > 0.15:
                d_hat = dv / dn
                if float(np.dot(d_hat, o1)) < 0.25 or float(np.dot(d_hat, -o2)) < 0.25:
                    continue
                n_vec = d_hat
            else:
                n_raw = o1 - o2
                nn = float(np.linalg.norm(n_raw))
                if nn < 1e-6:
                    continue
                n_vec = n_raw / nn
            links.append((off1 + int(bn1[i1_loc]), off2 + int(bn2[i2_loc]), float(n_vec[0]), float(n_vec[1]), float(n_vec[2])))
    return links


def build_rbm_nullspace(bodies, total_nodes: int) -> np.ndarray:
    """Build global 6-vector rigid-body near-nullspace for smoothed aggregation 3D elasticity AMG."""
    coords_all = np.vstack([b["coords"] for b in bodies])
    center = coords_all.mean(axis=0)
    r = coords_all - center
    B = np.zeros((3 * total_nodes, 6), dtype=np.float64)
    # 3 translations
    B[0::3, 0] = 1.0
    B[1::3, 1] = 1.0
    B[2::3, 2] = 1.0
    # 3 linearized rotations: rx=(0, -z, y), ry=(z, 0, -x), rz=(-y, x, 0)
    scale = max(float(np.max(np.abs(r))), 1.0)
    B[1::3, 3] = -r[:, 2] / scale
    B[2::3, 3] = r[:, 1] / scale
    B[0::3, 4] = r[:, 2] / scale
    B[2::3, 4] = -r[:, 0] / scale
    B[0::3, 5] = -r[:, 1] / scale
    B[1::3, 5] = r[:, 0] / scale
    return B


def solve_3d_fea(
    name: str,
    objs: list,
    body_names: list,
    body_pairs: list,
    load_body_idx: int,
    desk_y: float,
    desk_x_range: tuple,
    load_x_range: tuple,
    load_y_target: float,
    h: float = 0.75,
    exact_vol_cm3: float = 0.0,
    z_print_aligned: list = None,
):
    t0 = time.time()
    # Global bounding box across all 3 bodies
    bmins, bmaxs = [], []
    for obj in objs:
        if isinstance(obj, trimesh.Trimesh):
            bmins.append(obj.bounds[0])
            bmaxs.append(obj.bounds[1])
        else:
            bb = obj.bounding_box()
            bmins.append(bb[:3])
            bmaxs.append(bb[3:])
    bmin = np.min(bmins, axis=0)
    bmax = np.max(bmaxs, axis=0)

    # Align voxel grid cleanly around bounds
    xmin, ymin, zmin = bmin - 0.25 * h
    xmax, ymax, zmax = bmax + 0.25 * h
    nx = int(np.ceil((xmax - xmin) / h))
    ny = int(np.ceil((ymax - ymin) / h))
    nz = int(np.ceil((zmax - zmin) / h))
    xn = xmin + np.arange(nx + 1) * h
    yn = ymin + np.arange(ny + 1) * h
    zn = zmin + np.arange(nz + 1) * h
    xs = xn[:-1] + 0.5 * h
    ys = yn[:-1] + 0.5 * h
    zs = zn[:-1] + 0.5 * h

    print(f"\n[{name}] Voxelizing 3D solids on {nx}x{ny}x{nz} grid (h={h:.2f} mm)...")
    occs = [voxelize_body(obj, xs, ys, zs) for obj in objs]
    vox_vols = [int(np.sum(o)) * (h ** 3) / 1000.0 for o in occs]
    print(f"  Voxel volumes (cm3): {[round(v, 2) for v in vox_vols]} | sum={sum(vox_vols):.2f} vs CAD={exact_vol_cm3:.2f}")

    Ke, DB0 = hex8_matrices(PLA_E, PLA_NU, h, h, h)
    bodies = []
    node_offset = 0
    for idx, occ in enumerate(occs):
        b = assemble_body_hex8(occ, xn, yn, zn, Ke, node_offset)
        bodies.append(b)
        node_offset += b["n_nodes"]
    total_nodes = node_offset
    ndof = 3 * total_nodes
    total_el = sum(b["n_el"] for b in bodies)
    print(f"  Mesh: {total_el:,} Hex8 elements | {total_nodes:,} nodes | {ndof:,} DOFs ({time.time()-t0:.1f}s)")

    t_asm = time.time()
    K_base = assemble_global_K(bodies, Ke, total_nodes)
    print(f"  Global 3D stiffness assembled in {time.time()-t_asm:.1f}s (nnz={K_base.nnz:,})")

    # Build 3D unilateral contact links
    max_gap = max(1.65 * h, 1.15)
    links = build_contact_links_3d(bodies, body_pairs, max_gap=max_gap)
    links_arr = np.array(links, dtype=np.float64) if links else np.zeros((0, 5))
    n_links = len(links)
    print(f"  Detected {n_links:,} opposing 3D surface contact pairs (max_gap={max_gap:.2f} mm)")

    # Identify 3D desk contact nodes on Body 0 (bottom face of upper arm over desk_x_range)
    b0 = bodies[0]
    c0 = b0["coords"]
    bn0 = b0["bdy_nodes"]
    n0 = b0["bdy_nrm"]
    # Nodes on downward-facing desk contact surface
    desk_mask_loc = (
        (c0[bn0, 0] >= desk_x_range[0]) &
        (c0[bn0, 0] <= desk_x_range[1]) &
        (np.abs(c0[bn0, 1] - desk_y) <= 1.25 * h) &
        (n0[:, 1] < -0.35)
    )
    desk_nodes = b0["node_offset"] + bn0[desk_mask_loc]
    assert len(desk_nodes) > 10, f"Too few desk contact nodes: {len(desk_nodes)}"

    # Identify 3D load nodes on lower arm bag saddle (upward-facing surface across full Z width)
    bl = bodies[load_body_idx]
    cl = bl["coords"]
    bnl = bl["bdy_nodes"]
    nl = bl["bdy_nrm"]
    load_mask_loc = (
        (cl[bnl, 0] >= load_x_range[0]) &
        (cl[bnl, 0] <= load_x_range[1]) &
        (np.abs(cl[bnl, 1] - load_y_target) <= 1.65 * h) &
        (nl[:, 1] > 0.35)
    )
    load_nodes = bl["node_offset"] + bnl[load_mask_loc]
    assert len(load_nodes) > 5, f"Too few load nodes: {len(load_nodes)}"

    # Distribute 98.1 N uniformly across all 3D saddle surface nodes
    F_vec = np.zeros(ndof, dtype=np.float64)
    F_vec[3 * load_nodes + 1] = -DESIGN_LOAD_N / len(load_nodes)
    print(f"  Desk nodes={len(desk_nodes)} | Load saddle nodes={len(load_nodes)} (z in [{cl[bnl[load_mask_loc],2].min():.1f}, {cl[bnl[load_mask_loc],2].max():.1f}])")

    # Penalty stiffness scaled cleanly to element stiffness (~E * h * 25)
    # Purely normal convex unilateral contact potential -> exact Semi-Smooth Newton with 1D exact line search!
    k_pen = PLA_E * h * 25.0

    # Minimal desk in-plane friction anchor (eliminates rigid-body Tx, Tz, Ry without clamping Z Poisson strain)
    desk_coords_all = c0[bn0[desk_mask_loc]]
    z_mid_desk = float(desk_coords_all[:, 2].mean())
    x_min_d, x_max_d = float(desk_coords_all[:, 0].min()), float(desk_coords_all[:, 0].max())
    mid_z_idx = np.where(np.abs(desk_coords_all[:, 2] - z_mid_desk) <= 0.75 * h)[0]
    if len(mid_z_idx) < 2:
        mid_z_idx = np.arange(len(desk_coords_all))
    anchor_z1 = int(desk_nodes[mid_z_idx[np.argmin(desk_coords_all[mid_z_idx, 0])]])
    anchor_z2 = int(desk_nodes[mid_z_idx[np.argmax(desk_coords_all[mid_z_idx, 0])]])
    anchor_x = int(desk_nodes[mid_z_idx[np.argmin(np.abs(desk_coords_all[mid_z_idx, 0] - 0.5 * (x_min_d + x_max_d)))]])

    B_rbm = build_rbm_nullspace(bodies, total_nodes)
    # Base stiffness + minimal desk rigid-body anchors + ultra-tiny 1e-9 stabilization (<0.001 N across 60k nodes)
    anc_dofs = np.array([3 * anchor_x, 3 * anchor_z1 + 2, 3 * anchor_z2 + 2], dtype=np.int64)
    K_anc = sp.coo_matrix((np.full(3, k_pen), (anc_dofs, anc_dofs)), shape=(ndof, ndof)).tocsr()
    K_lin = K_base + K_anc + sp.diags(np.full(ndof, 1e-9), format="csr")

    n1_arr = links_arr[:, 0].astype(np.int64) if n_links else np.array([], dtype=np.int64)
    n2_arr = links_arr[:, 1].astype(np.int64) if n_links else np.array([], dtype=np.int64)
    nv_arr = links_arr[:, 2:5] if n_links else np.zeros((0, 3))
    desk_y_dofs = 3 * desk_nodes + 1

    def contact_gaps(u_vec):
        g_desk = -u_vec[desk_y_dofs]
        if n_links > 0:
            du = np.column_stack([
                u_vec[3 * n1_arr] - u_vec[3 * n2_arr],
                u_vec[3 * n1_arr + 1] - u_vec[3 * n2_arr + 1],
                u_vec[3 * n1_arr + 2] - u_vec[3 * n2_arr + 2],
            ])
            g_link = np.sum(du * nv_arr, axis=1)
        else:
            g_link = np.zeros(0)
        return g_desk, g_link

    def residual_vec(u_vec, Ku_vec, g_desk, g_link):
        r = Ku_vec - F_vec
        # Desk active penalty force: d/du [0.5 * k_pen * max(0, -u_y)^2] = -k_pen * max(0, -u_y)
        r[desk_y_dofs] -= k_pen * np.maximum(g_desk, 0.0)
        if n_links > 0:
            pos = g_link > 0.0
            if np.any(pos):
                fn = (k_pen * g_link[pos])[:, None] * nv_arr[pos]
                np.add.at(r, 3 * n1_arr[pos], fn[:, 0])
                np.add.at(r, 3 * n1_arr[pos] + 1, fn[:, 1])
                np.add.at(r, 3 * n1_arr[pos] + 2, fn[:, 2])
                np.add.at(r, 3 * n2_arr[pos], -fn[:, 0])
                np.add.at(r, 3 * n2_arr[pos] + 1, -fn[:, 1])
                np.add.at(r, 3 * n2_arr[pos] + 2, -fn[:, 2])
        return r

    # Start with all desk + contact links active for iteration 0 initial guess
    desk_active = np.ones(len(desk_nodes), dtype=bool)
    link_active = np.ones(n_links, dtype=bool)
    u = np.zeros(ndof, dtype=np.float64)
    Ku = np.zeros(ndof, dtype=np.float64)
    f_norm = float(np.linalg.norm(F_vec))

    max_iters = 25
    for it in range(max_iters):
        t_it = time.time()
        rows, cols, vals = [], [], []

        dn_act = desk_y_dofs[desk_active]
        if len(dn_act) > 0:
            rows.append(dn_act); cols.append(dn_act); vals.append(np.full(len(dn_act), k_pen))

        if n_links > 0 and np.any(link_active):
            idx_a = np.where(link_active)[0]
            g1, g2, nv = n1_arr[idx_a], n2_arr[idx_a], nv_arr[idx_a]
            m = len(idx_a)
            nnT = k_pen * (nv[:, :, None] * nv[:, None, :])
            K6 = np.empty((m, 6, 6), dtype=np.float64)
            K6[:, :3, :3] = nnT
            K6[:, :3, 3:] = -nnT
            K6[:, 3:, :3] = -nnT
            K6[:, 3:, 3:] = nnT
            d6 = np.column_stack([3 * g1, 3 * g1 + 1, 3 * g1 + 2, 3 * g2, 3 * g2 + 1, 3 * g2 + 2])
            rows.append(np.repeat(d6, 6, axis=1).ravel())
            cols.append(np.tile(d6, (1, 6)).ravel())
            vals.append(K6.ravel())

        if rows:
            K_pen = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(ndof, ndof)).tocsr()
            K_tot = (K_lin + K_pen).tobsr(blocksize=(3, 3))
        else:
            K_tot = K_lin.tobsr(blocksize=(3, 3))

        ml = pyamg.smoothed_aggregation_solver(K_tot, B=B_rbm, max_coarse=500)
        M = ml.aspreconditioner(cycle="V")
        u_trial, info = spla.cg(K_tot, F_vec, x0=u, rtol=1e-7, maxiter=500, M=M)
        if info != 0:
            print(f"    [warn] CG returned info={info} at iter {it+1}")

        if it == 0:
            u = u_trial
            Ku = K_lin @ u
            step_s = 1.0
        else:
            # Exact 1D convex line search minimizing Pi(u + s * du) for s in (0, 1]
            du_vec = u_trial - u
            Kdu = K_lin @ du_vec
            gd0, gl0 = contact_gaps(u)
            dgd, dgl = contact_gaps(du_vec)

            c_lin0 = float(np.dot(Ku - F_vec, du_vec))
            c_lin1 = float(np.dot(Kdu, du_vec))

            def dphi(s):
                gd_s = gd0 + s * dgd
                gl_s = gl0 + s * dgl
                val = c_lin0 + s * c_lin1 + k_pen * float(np.dot(np.maximum(gd_s, 0.0), dgd))
                if n_links > 0:
                    val += k_pen * float(np.dot(np.maximum(gl_s, 0.0), dgl))
                return val

            if dphi(1.0) <= 0.0:
                step_s = 1.0
            else:
                lo, hi = 0.0, 1.0
                for _ in range(18):
                    mid = 0.5 * (lo + hi)
                    if dphi(mid) > 0.0:
                        hi = mid
                    else:
                        lo = mid
                step_s = 0.5 * (lo + hi)

            u = u + step_s * du_vec
            Ku = Ku + step_s * Kdu

        g_desk, g_link = contact_gaps(u)
        r_vec = residual_vec(u, Ku, g_desk, g_link)
        rel_res = float(np.linalg.norm(r_vec)) / f_norm

        new_desk = g_desk > 0.0
        if not np.any(new_desk):
            new_desk[np.argmax(g_desk)] = True
        new_links = g_link > 0.0

        changed = int(np.sum(new_desk != desk_active)) + int(np.sum(new_links != link_active))
        print(f"    iter {it+1:2d}: s={step_s:.3f} desk={int(np.sum(new_desk))}/{len(desk_nodes)} links={int(np.sum(new_links))}/{n_links} chg={changed:3d} rel_res={rel_res:.2e} ({time.time()-t_it:.2f}s)")
        desk_active, link_active = new_desk, new_links
        if rel_res < 1e-4 or (changed == 0 and it >= 1):
            break

    # Verify EXACT 3D static force & moment equilibrium directly from positive unilateral contact forces!
    R_desk_vec = k_pen * np.maximum(g_desk, 0.0)
    R_desk_y = float(np.sum(R_desk_vec))
    R_anc_x = float(-k_pen * u[3 * anchor_x])
    R_anc_z = float(-k_pen * (u[3 * anchor_z1 + 2] + u[3 * anchor_z2 + 2]))
    x_cop_desk = float(np.sum(desk_coords_all[:, 0] * R_desk_vec) / max(R_desk_y, 1e-6))
    x_load_mean = float(cl[bnl[load_mask_loc], 0].mean())
    print(f"  3D Equilibrium: R_y={R_desk_y:.2f} N (target {DESIGN_LOAD_N:.2f} N), R_x={R_anc_x:.3f} N, R_z={R_anc_z:.3f} N | CoP_x={x_cop_desk:.2f} vs Load_x={x_load_mean:.2f} mm")
    assert abs(R_desk_y - DESIGN_LOAD_N) < 0.5, f"3D Equilibrium Y failed: {R_desk_y:.2f} vs {DESIGN_LOAD_N:.2f}"
    assert abs(R_anc_x) < 0.5 and abs(R_anc_z) < 0.5, f"3D Equilibrium X/Z failed: Rx={R_anc_x:.2f}, Rz={R_anc_z:.2f}"

    # Compute full 3D stress tensor per element and average to nodes for smooth surface mapping
    all_vm = []
    all_szz_pos = []
    all_tau_z = []
    body_stats = []
    body_nodal = []

    for b_idx, b in enumerate(bodies):
        ue = u[b["el_dofs"]]  # (n_el, 24)
        sig = ue @ DB0.T      # (n_el, 6): sxx, syy, szz, txy, tyz, txz
        sxx, syy, szz = sig[:, 0], sig[:, 1], sig[:, 2]
        txy, tyz, txz = sig[:, 3], sig[:, 4], sig[:, 5]

        vm = np.sqrt(
            0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
            + 3.0 * (txy ** 2 + tyz ** 2 + txz ** 2)
        )
        szz_pos = np.maximum(szz, 0.0)
        tau_z = np.sqrt(txz ** 2 + tyz ** 2)

        # Nodal averaging (for smooth 3D rendering on exact CAD surface)
        n_nodes = b["n_nodes"]
        cnt = np.bincount(b["el_nodes"].ravel(), minlength=n_nodes).astype(np.float64)
        vm_n = np.zeros(n_nodes)
        szz_n = np.zeros(n_nodes)
        tz_n = np.zeros(n_nodes)
        for k in range(8):
            np.add.at(vm_n, b["el_nodes"][:, k], vm)
            np.add.at(szz_n, b["el_nodes"][:, k], szz_pos)
            np.add.at(tz_n, b["el_nodes"][:, k], tau_z)
        vm_n /= np.maximum(cnt, 1.0)
        szz_n /= np.maximum(cnt, 1.0)
        tz_n /= np.maximum(cnt, 1.0)

        off = b["node_offset"]
        u_body = u[3 * off : 3 * (off + n_nodes)].reshape(n_nodes, 3)

        all_vm.append(vm)
        if z_print_aligned is None or z_print_aligned[b_idx]:
            all_szz_pos.append(szz_pos)
        all_tau_z.append(tau_z)

        body_stats.append({
            "body": body_names[b_idx],
            "z_is_print_layer": True if z_print_aligned is None else bool(z_print_aligned[b_idx]),
            "vm_p995": round(float(np.percentile(vm, 99.5)), 2),
            "vm_max": round(float(np.max(vm)), 1),
            "szz_pos_p995": round(float(np.percentile(szz_pos, 99.5)), 2),
            "szz_pos_max": round(float(np.max(szz_pos)), 1),
            "tau_z_p995": round(float(np.percentile(tau_z, 99.5)), 2),
            "uz_max_abs": round(float(np.max(np.abs(u_body[:, 2]))), 3),
        })
        body_nodal.append({
            "coords": b["coords"],
            "u": u_body,
            "vm": vm_n,
            "szz_pos": szz_n,
            "tau_z": tz_n,
        })

    all_vm = np.concatenate(all_vm)
    all_szz_pos = np.concatenate(all_szz_pos)
    all_tau_z = np.concatenate(all_tau_z)

    u_tip_y = float(np.mean(u[3 * load_nodes + 1]))
    u_tip_z_abs = float(np.mean(np.abs(u[3 * load_nodes + 2])))
    u_max_z_abs = float(np.max(np.abs(u[2::3])))

    mass_g = exact_vol_cm3 * PLA_RHO
    vm_p995 = float(np.percentile(all_vm, 99.5))
    vm_max = float(np.max(all_vm))
    szz_p995 = float(np.percentile(all_szz_pos, 99.5))
    szz_max = float(np.max(all_szz_pos))
    tz_p995 = float(np.percentile(all_tau_z, 99.5))

    sf_xy = PLA_YIELD_XY / vm_p995
    sf_z = PLA_YIELD_Z / max(szz_p995, 1e-6)
    sf_eff = min(sf_xy, sf_z)
    # Weakest-component governing yield (checks every part's own VM p99.5 vs 45 MPa & Z-peel vs 20 MPa if flat-printed)
    comp_yields = []
    for bs in body_stats:
        y_vm = 10.0 * PLA_YIELD_XY / max(bs["vm_p995"], 1e-6)
        comp_yields.append((y_vm, f"{bs['body']} 3D VM ({bs['vm_p995']:.1f} MPa)"))
        if bs["z_is_print_layer"]:
            y_z = 10.0 * PLA_YIELD_Z / max(bs["szz_pos_p995"], 1e-6)
            comp_yields.append((y_z, f"{bs['body']} Z-Peel ({bs['szz_pos_p995']:.1f} MPa)"))
    comp_gov_yield, comp_gov_mode = min(comp_yields, key=lambda x: x[0])

    yield_kg_vm = 10.0 * sf_xy
    yield_kg_z = 10.0 * sf_z
    yield_kg_eff = 10.0 * sf_eff
    stiffness = DESIGN_LOAD_N / abs(u_tip_y)

    metrics = {
        "name": name,
        "h_mm": h,
        "vol_cm3": round(exact_vol_cm3, 2),
        "mass_solid_g": round(mass_g, 1),
        "n_elements": int(total_el),
        "ndof": int(ndof),
        "active_links": int(np.sum(link_active)),
        "total_links": int(n_links),
        "R_desk_y_N": round(R_desk_y, 2),
        "vm_p995_mpa": round(vm_p995, 2),
        "vm_max_mpa": round(vm_max, 1),
        "szz_p995_mpa": round(szz_p995, 2),
        "szz_max_mpa": round(szz_max, 1),
        "tau_z_p995_mpa": round(tz_p995, 2),
        "deflection_y_mm": round(abs(u_tip_y), 2),
        "deflection_z_tip_mm": round(u_tip_z_abs, 2),
        "deflection_z_max_mm": round(u_max_z_abs, 2),
        "stiffness_n_per_mm": round(stiffness, 2),
        "sf_vm_10kg": round(sf_xy, 2),
        "sf_z_peel_10kg": round(sf_z, 2),
        "sf_governing_10kg": round(sf_eff, 2),
        "est_yield_vm_kg": round(yield_kg_vm, 1),
        "est_yield_z_kg": round(yield_kg_z, 1),
        "est_yield_governing_kg": round(yield_kg_eff, 1),
        "comp_governing_yield_kg": round(comp_gov_yield, 1),
        "comp_governing_mode": comp_gov_mode,
        "strength_per_gram_vm": round(yield_kg_vm / mass_g, 2),
        "strength_per_gram_gov": round(comp_gov_yield / mass_g, 2),
        "body_stats": body_stats,
        "solve_time_s": round(time.time() - t0, 1),
    }

    print(f"  ==> 3D VM p99.5 = {vm_p995:.2f} MPa (max {vm_max:.1f}) | Z-Peel szz+ p99.5 = {szz_p995:.2f} MPa (max {szz_max:.1f}) | tau_z p99.5 = {tz_p995:.2f} MPa")
    print(f"  ==> Tip Defl: dy = -{abs(u_tip_y):.2f} mm, max |dz| = {u_max_z_abs:.2f} mm | Stiffness = {stiffness:.1f} N/mm")
    print(f"  ==> Yield (3D VM 45 MPa) = {yield_kg_vm:.1f} kg | Yield (Z-Peel 20 MPa) = {yield_kg_z:.1f} kg | Governing = {yield_kg_eff:.1f} kg")
    for bs in body_stats:
        print(f"      - {bs['body']:18s}: VM p99.5={bs['vm_p995']:5.1f} (max {bs['vm_max']:5.1f}), szz+ p99.5={bs['szz_pos_p995']:4.1f} (max {bs['szz_pos_max']:4.1f}), tau_z={bs['tau_z_p995']:4.1f}, |uz|max={bs['uz_max_abs']:.2f}mm")

    return metrics, body_nodal


# =============================================================================
# 4. STUDIO 3D STRESS CLOUD RENDERING (SMOOTH DEFORMED CAD MESHES + MITSUBA/MPL)
# =============================================================================

def map_nodal_to_trimeshes(objs: list, body_nodal: list, deform_scale: float = 0.0, max_edges=None):
    """Subdivide exact CAD surfaces to fine triangles and interpolate 3D FEA nodal fields smoothly."""
    mapped = []
    for i, (obj, bn) in enumerate(zip(objs, body_nodal)):
        if isinstance(obj, trimesh.Trimesh):
            tm = obj.copy()
        else:
            tm = v62.manifold_to_trimesh(obj)
        me = 0.75 if max_edges is None else max_edges[i]
        v_sub, f_sub = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=me, max_iter=12)
        tm = trimesh.Trimesh(vertices=v_sub, faces=f_sub, process=False)

        tree = cKDTree(bn["coords"])
        # 8-nearest inverse-distance-squared interpolation for silky-smooth ANSYS-like 3D stress contours
        dists, idxs = tree.query(tm.vertices, k=8)
        w = 1.0 / np.maximum(dists, 1e-4) ** 2
        w /= np.sum(w, axis=1, keepdims=True)
        vm_v = np.sum(bn["vm"][idxs] * w, axis=1)
        szz_v = np.sum(bn["szz_pos"][idxs] * w, axis=1)
        u_v = np.sum(bn["u"][idxs] * w[:, :, None], axis=1)
        if deform_scale != 0.0:
            tm.vertices = tm.vertices + deform_scale * u_v
        mapped.append((tm, vm_v, szz_v, u_v))
    return mapped


def write_float_color_ply(path: str, vertices: np.ndarray, faces: np.ndarray, rgb_linear: np.ndarray):
    """Write binary little-endian PLY with float32 red/green/blue in [0, 1] for native Mitsuba 3 vertex_color."""
    verts = np.asarray(vertices, dtype="<f4")
    cols = np.clip(np.asarray(rgb_linear, dtype="<f4"), 0.0, 1.0)
    f_arr = np.asarray(faces, dtype="<i4")
    v_block = np.hstack([verts, cols])
    face_dtype = np.dtype([("cnt", "u1"), ("idx", "<i4", (3,))])
    f_block = np.empty(len(f_arr), dtype=face_dtype)
    f_block["cnt"] = 3
    f_block["idx"] = f_arr
    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {len(verts)}\n"
        "property float x\n"
        "property float y\n"
        "property float z\n"
        "property float red\n"
        "property float green\n"
        "property float blue\n"
        f"element face {len(f_arr)}\n"
        "property list uchar int vertex_indices\n"
        "end_header\n"
    ).encode("ascii")
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(v_block.tobytes())
        fh.write(f_block.tobytes())


def render_3d_comparison_mitsuba(results_bundle: list, out_png: str):
    """Render ultra-crisp 3D perspective Von Mises, Z-peel & isolated joint stress clouds via Mitsuba 3."""
    import tempfile
    import mitsuba as mi

    for v in ("metal_ad_rgb", "scalar_rgb"):
        if v in mi.variants():
            try:
                mi.set_variant(v)
                _ = mi.Float(1.0)
                print(f"\n[Mitsuba {mi.__version__}] Rendering 3D stress clouds on {v}...")
                break
            except Exception:
                pass

    from matplotlib.colors import LinearSegmentedColormap
    cmap_vm = plt.get_cmap("turbo")
    # High-contrast bright engineering colormap for Z-Peel (cool steel-blue at 0 MPa -> cyan -> gold -> red-hot at 20 MPa; NEVER pitch-black!)
    cmap_szz = LinearSegmentedColormap.from_list(
        "eng_peel",
        [
            (0.00, "#355070"),
            (0.18, "#2b83ba"),
            (0.38, "#4ecdc4"),
            (0.60, "#ffe66d"),
            (0.80, "#ff6b35"),
            (1.00, "#d90429"),
        ],
    )

    def aces(img):
        x = np.maximum(np.nan_to_num(img, nan=0.0, posinf=0.0, neginf=0.0) * 1.12, 0.0)
        y = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0)
        srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
        return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)

    def render_one(mapped_meshes, field_idx: int, vmax: float, cmap, cam_dir, target_override=None, margin_scale=1.35, fov=26.0, w=900, h=760, spp=64):
        with tempfile.TemporaryDirectory() as td:
            all_v = np.vstack([m[0].vertices for m in mapped_meshes])
            vmin, vmax_b = all_v.min(axis=0), all_v.max(axis=0)
            c = 0.5 * (vmin + vmax_b) if target_override is None else np.array(target_override, dtype=float)
            extent = vmax_b - vmin
            radius = 0.5 * float(np.linalg.norm(extent)) if target_override is None else 21.0
            dist = (radius * margin_scale) / np.tan(np.radians(fov * 0.5))
            d_hat = np.asarray(cam_dir, dtype=float)
            d_hat /= np.linalg.norm(d_hat)
            cam_origin = (c + d_hat * dist).tolist()

            objs_dict = {}
            for k, (tm, vm_v, szz_v, _) in enumerate(mapped_meshes):
                vals = vm_v if field_idx == 0 else szz_v
                rgba = cmap(np.clip(vals / vmax, 0.0, 1.0))
                rgb_lin = np.where(rgba[:, :3] <= 0.04045, rgba[:, :3] / 12.92, ((rgba[:, :3] + 0.055) / 1.055) ** 2.4)
                ply_path = os.path.join(td, f"b{k}.ply")
                write_float_color_ply(ply_path, tm.vertices, tm.faces, rgb_lin)
                objs_dict[f"b{k}"] = {
                    "type": "ply",
                    "filename": ply_path,
                    "bsdf": {
                        "type": "roughplastic",
                        "alpha": 0.36,
                        "specular_reflectance": {"type": "rgb", "value": [0.16, 0.16, 0.16]},
                        "diffuse_reflectance": {
                            "type": "mesh_attribute",
                            "name": "vertex_color",
                        },
                    },
                }

            scene_dict = {
                "type": "scene",
                "integrator": {"type": "path", "max_depth": 4},
                "sensor": {
                    "type": "perspective",
                    "fov": fov,
                    "to_world": mi.ScalarTransform4f().look_at(origin=cam_origin, target=c.tolist(), up=[0, 1, 0]),
                    "film": {"type": "hdrfilm", "width": w, "height": h, "rfilter": {"type": "gaussian"}},
                    "sampler": {"type": "independent", "sample_count": spp},
                },
                "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.16, 0.18, 0.22]}},
                "key": {
                    "type": "directional",
                    "direction": [-0.30, -0.45, -0.84],
                    "irradiance": {"type": "rgb", "value": [2.4, 2.4, 2.4]},
                },
                "fill": {
                    "type": "directional",
                    "direction": [0.55, 0.35, -0.75],
                    "irradiance": {"type": "rgb", "value": [1.3, 1.35, 1.45]},
                },
                "rim": {
                    "type": "directional",
                    "direction": [0.25, -0.25, 0.93],
                    "irradiance": {"type": "rgb", "value": [1.0, 1.05, 1.15]},
                },
            }
            scene_dict.update(objs_dict)
            sc = mi.load_dict(scene_dict)
            img = np.array(mi.render(sc))
            return aces(img)

    fig, axes = plt.subplots(3, 3, figsize=(18.4, 16.4), dpi=180)
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]

    joint_indices = [1, 2, 2]
    remesh_edges = [
        [0.85, 0.40, 0.85],  # v2.8: ultra-fine 0.40mm on Butterfly Coupler
        [0.75, 0.75, 0.35],  # V6.2: ultra-fine 0.35mm on Ø7.2 Pin
        [0.75, 0.75, 0.35],  # V7 HD: ultra-fine 0.35mm on Ø9.2 Pin
    ]
    for col, (metrics, objs, body_nodal) in enumerate(results_bundle):
        mapped_full = map_nodal_to_trimeshes(objs, body_nodal, deform_scale=1.0, max_edges=remesh_edges[col])
        j_idx = joint_indices[col]
        j_bs = metrics["body_stats"][j_idx]

        img_vm = render_one(
            mapped_full, field_idx=0, vmax=45.0, cmap=cmap_vm,
            cam_dir=[0.38, -0.14, 0.91], target_override=None, margin_scale=1.08, fov=26.0,
            w=900, h=800, spp=64,
        )
        img_szz = render_one(
            mapped_full, field_idx=1, vmax=20.0, cmap=cmap_szz,
            cam_dir=[-0.52, 0.24, 0.82], target_override=[-2.0, 0.0, 4.5], margin_scale=1.18, fov=26.0,
            w=900, h=680, spp=64,
        )
        img_joint = render_one(
            [mapped_full[j_idx]], field_idx=0, vmax=55.0, cmap=cmap_vm,
            cam_dir=[0.65, 0.35, 0.67], target_override=None, margin_scale=1.22, fov=26.0,
            w=900, h=640, spp=64,
        )

        ax0 = axes[0, col]
        ax0.imshow(img_vm)
        ax0.axis("off")
        ax0.set_title(
            f"{metrics['name']}\n"
            f"3D VM p99.5: {metrics['vm_p995_mpa']:.1f} MPa (max {metrics['vm_max_mpa']:.0f}) | Overall Yield: {metrics['est_yield_vm_kg']:.1f} kg\n"
            f"Defl: Δy=-{metrics['deflection_y_mm']:.1f} mm, |Δz|max={metrics['deflection_z_max_mm']:.2f} mm | Stiff: {metrics['stiffness_n_per_mm']:.1f} N/mm",
            fontsize=9.8, fontweight="bold", pad=7,
        )

        ax1 = axes[1, col]
        ax1.imshow(img_szz)
        ax1.axis("off")
        ax1.set_title(
            f"Hinge 3D Z-Interlayer Peel (σzz+) Close-Up\n"
            f"Arms/Flat Z-Peel p99.5: {metrics['szz_p995_mpa']:.1f} MPa (max {metrics['szz_max_mpa']:.1f}) | SF(@20): {metrics['sf_z_peel_10kg']:.2f}×",
            fontsize=9.4, fontweight="bold", pad=7,
        )

        ax2 = axes[2, col]
        ax2.imshow(img_joint)
        ax2.axis("off")
        ax2.set_title(
            f"Core Joint Bottleneck: {j_bs['body']}\n"
            f"3D VM p99.5: {j_bs['vm_p995']:.1f} MPa (max {j_bs['vm_max']:.1f}) | τz: {j_bs['tau_z_p995']:.1f} MPa\n"
            f"Weakest-Link Governing Yield: {metrics['comp_governing_yield_kg']:.1f} kg ({metrics['strength_per_gram_gov']:.2f} kg/g)",
            fontsize=9.4, fontweight="bold", pad=7,
        )

    fig.subplots_adjust(left=0.02, right=0.91, top=0.91, bottom=0.02, wspace=0.06, hspace=0.22)
    sm0 = plt.cm.ScalarMappable(cmap=cmap_vm, norm=plt.Normalize(vmin=0, vmax=45.0))
    cbar0 = fig.colorbar(sm0, cax=fig.add_axes([0.925, 0.65, 0.015, 0.25]))
    cbar0.set_label("Full 3D Von Mises (MPa) [Yield≈45]", fontsize=9.5, fontweight="bold")

    sm1 = plt.cm.ScalarMappable(cmap=cmap_szz, norm=plt.Normalize(vmin=0, vmax=20.0))
    cbar1 = fig.colorbar(sm1, cax=fig.add_axes([0.925, 0.34, 0.015, 0.24]))
    cbar1.set_label("3D Z-Peel σzz+ (MPa) [Z Limit≈20]", fontsize=9.5, fontweight="bold")

    sm2 = plt.cm.ScalarMappable(cmap=cmap_vm, norm=plt.Normalize(vmin=0, vmax=55.0))
    cbar2 = fig.colorbar(sm2, cax=fig.add_axes([0.925, 0.04, 0.015, 0.24]))
    cbar2.set_label("Core Joint 3D VM (MPa) [0–55]", fontsize=9.5, fontweight="bold")

    fig.suptitle(
        "True 3D Solid Multi-Body Contact FEA (Hex8) @ 10.0 kg (98.1 N, Same 27 mm Arm)  |  Ref v2.8 vs TrussHook V6.2 vs V7 HD",
        fontsize=13.0, fontweight="bold", y=0.98,
    )
    plt.savefig(out_png, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"Saved 3D FEA comparison sheet: {out_png}")


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    h = 0.60  # High-resolution 0.60 mm uniform 3D Hex8 voxels (~65k-95k elements, ~270k-360k DOFs per model)

    # 1. Exact Original Reference v2.8 STL
    v28 = fa2d.load_exact_original_v28_unfolded()
    v28_objs = v28["meshes"]
    v28_desk_edge = v28["desk_edge_x"]

    # 2. TrussHook V6.2
    a6, b6, p6, _ = v62.build_2d_profiles()
    A6, B6, P6 = v62.build_arm_A_3d(a6), v62.build_arm_B_3d(b6), v62.build_bayonet_pin_3d()
    v62_vol = (A6.volume() + B6.volume() + P6.volume()) / 1000.0

    # 3. TrussHook V7 HD
    a7, b7, p7, _ = v7hd.build_2d_profiles()
    A7, B7, P7 = v7hd.build_arm_A_3d(a7), v7hd.build_arm_B_3d(b7), v7hd.build_bayonet_pin_3d()
    v7_vol = (A7.volume() + B7.volume() + P7.volume()) / 1000.0

    specs = [
        (
            "Original Reference v2.8 (Exact STL)",
            v28_objs,
            ["Top Arm", "Butterfly Coupler", "Bottom Arm"],
            [(0, 1), (2, 1), (0, 2)],
            2,
            v28["desk_y"],
            (v28_desk_edge, 62.0),
            (v28_desk_edge + 20.0, v28_desk_edge + 34.0),
            v28["hook_y"],
            v28["vol_cm3"],
            [True, True, True],  # All 3 parts printed flat in Z
        ),
        (
            "TrussHook V6.2 (Lightweight)",
            [A6, B6, P6],
            ["Arm A (Upper)", "Arm B (Lower)", "Bayonet Pin Ø7.2"],
            [(0, 1), (0, 2), (1, 2)],
            1,
            v62.Y_DESK_BOT,
            (v62.X_DESK_EDGE, 47.0),
            (v62.X_DESK_EDGE + 20.0, v62.X_DESK_EDGE + 34.0),
            v62.Y_HOOK_TOP,
            v62_vol,
            [True, True, False],  # Pin is printed horizontally!
        ),
        (
            "TrussHook V7 HD (Heavy-Duty 12.8mm Hub)",
            [A7, B7, P7],
            ["Arm A (Upper)", "Arm B (Lower)", "Bayonet Pin Ø9.2"],
            [(0, 1), (0, 2), (1, 2)],
            1,
            v7hd.Y_DESK_BOT,
            (v7hd.X_DESK_EDGE, 49.0),
            (v7hd.X_DESK_EDGE + 20.0, v7hd.X_DESK_EDGE + 34.0),
            v7hd.Y_HOOK_TOP,
            v7_vol,
            [True, True, False],  # Pin is printed horizontally!
        ),
    ]

    all_metrics = []
    results_bundle = []
    for (name, objs, bnames, pairs, lb_idx, dy, dxr, lxr, lyt, vol, z_align) in specs:
        m, bn = solve_3d_fea(
            name=name, objs=objs, body_names=bnames, body_pairs=pairs,
            load_body_idx=lb_idx, desk_y=dy, desk_x_range=dxr,
            load_x_range=lxr, load_y_target=lyt, h=h,
            exact_vol_cm3=vol, z_print_aligned=z_align,
        )
        all_metrics.append(m)
        results_bundle.append((m, objs, bn))

    out_json = os.path.join(REFS_DIR, "fea_3d_results.json")
    with open(out_json, "w") as f:
        json.dump(all_metrics, f, indent=2)
    print(f"\nSaved 3D FEA JSON: {out_json}")

    out_png = os.path.join(REFS_DIR, "fea_3d_comparison.png")
    render_3d_comparison_mitsuba(results_bundle, out_png)


if __name__ == "__main__":
    main()
