#!/usr/bin/env python3
"""
True 3D Solid Multi-Material Multi-Body Contact FEA: Ref v2.8 vs V7 HD vs V8 Clevis (1+1+1 + 304 Steel M6x12)
=============================================================================================================
Compliant with AGENTS.md True 3D Solid FEA Standard:
  - Uniform high-resolution 3D Hex8 solid elements (h = 0.60 mm, 3 DOF/node)
  - Multi-material support: Bambu PLA Basic (E = 2600 MPa, nu = 0.35, sy_XY = 45 MPa, sy_Z = 20 MPa)
    for printed arms, and 304 Stainless Steel (E = 193,000 MPa, nu = 0.29, sy = 205 MPa) for the
    M6x12 (Ø8 mm shaft) Chicago screw!
  - True 3D Semi-Smooth Newton unilateral contact with exact 1D convex line search (zero tension leakage)
  - Strict 3D force & moment equilibrium verification (sum R_y = 98.10 N, sum R_x ~ 0, sum R_z ~ 0)
  - Full 6-component 3D stress tensor per part: 3D Von Mises, Z-peel szz+, transverse shear tau_z,
    out-of-plane warping |dz|_max, and weakest-link governing yield (per-body material yield limits)
  - Mitsuba 3 float32 vertex-color studio 3D stress cloud comparison sheet

Usage:
  uv run --with pyamg --with scipy --with numpy --with trimesh --with manifold3d --with matplotlib --with pillow --with mitsuba python projects/foldable-desk-hook/src/fea_3d_v8.py
"""

import os
import sys
import time
import json
import tempfile
import numpy as np
import trimesh
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import pyamg
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")
sys.path.insert(0, SCRIPT_DIR)

import fea_analysis as fa2d
import fea_3d_analysis as fa3d
import build_desk_hook_hd as v7hd
import build_desk_hook_v8 as v8

PLA_MAT = {"name": "PLA", "E": 2600.0, "nu": 0.35, "yield_xy": 45.0, "yield_z": 20.0, "rho": 1.24}
STEEL_304_MAT = {"name": "304 Steel", "E": 193000.0, "nu": 0.29, "yield_xy": 205.0, "yield_z": 205.0, "rho": 7.93}
DESIGN_LOAD_N = 98.1


def assemble_global_K_multimat(bodies: list, Ke_list: list, total_nodes: int) -> sp.csr_matrix:
    """Assemble global 3D stiffness matrix supporting distinct (E, nu) per solid body."""
    r_list, c_list, v_list = [], [], []
    for b, Ke in zip(bodies, Ke_list):
        el_dofs = b["el_dofs"]
        n_el = b["n_el"]
        rr = np.repeat(el_dofs, 24, axis=1).ravel()
        cc = np.tile(el_dofs, (1, 24)).ravel()
        vv = np.tile(Ke.ravel(), n_el)
        r_list.append(rr)
        c_list.append(cc)
        v_list.append(vv)
    ndof = 3 * total_nodes
    return sp.coo_matrix(
        (np.concatenate(v_list), (np.concatenate(r_list), np.concatenate(c_list))),
        shape=(ndof, ndof),
    ).tocsr()


def solve_3d_fea_multimat(
    name: str,
    objs: list,
    body_names: list,
    body_mats: list,
    body_pairs: list,
    load_body_idx: int,
    desk_y: float,
    desk_x_range: tuple,
    load_x_range: tuple,
    load_y_target: float,
    h: float = 0.60,
    exact_pla_vol_cm3: float = 0.0,
    z_print_aligned: list = None,
):
    t0 = time.time()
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
    occs = [fa3d.voxelize_body(obj, xs, ys, zs) for obj in objs]
    vox_vols = [int(np.sum(o)) * (h ** 3) / 1000.0 for o in occs]
    print(f"  Voxel volumes (cm3): {[round(v, 2) for v in vox_vols]} | sum={sum(vox_vols):.2f}")

    Ke_list, DB0_list = [], []
    bodies = []
    node_offset = 0
    for occ, mat in zip(occs, body_mats):
        Ke, DB0 = fa3d.hex8_matrices(mat["E"], mat["nu"], h, h, h)
        Ke_list.append(Ke)
        DB0_list.append(DB0)
        b = fa3d.assemble_body_hex8(occ, xn, yn, zn, Ke, node_offset)
        bodies.append(b)
        node_offset += b["n_nodes"]
    total_nodes = node_offset
    ndof = 3 * total_nodes
    total_el = sum(b["n_el"] for b in bodies)
    print(f"  Mesh: {total_el:,} Hex8 elements | {total_nodes:,} nodes | {ndof:,} DOFs ({time.time()-t0:.1f}s)")

    t_asm = time.time()
    K_base = assemble_global_K_multimat(bodies, Ke_list, total_nodes)
    print(f"  Global 3D stiffness assembled in {time.time()-t_asm:.1f}s (nnz={K_base.nnz:,})")

    max_gap = max(1.65 * h, 1.15)
    links = fa3d.build_contact_links_3d(bodies, body_pairs, max_gap=max_gap)
    links_arr = np.array(links, dtype=np.float64) if links else np.zeros((0, 5))
    n_links = len(links)
    print(f"  Detected {n_links:,} opposing 3D surface contact pairs (max_gap={max_gap:.2f} mm)")

    b0 = bodies[0]
    c0, bn0, n0 = b0["coords"], b0["bdy_nodes"], b0["bdy_nrm"]
    desk_mask_loc = (
        (c0[bn0, 0] >= desk_x_range[0])
        & (c0[bn0, 0] <= desk_x_range[1])
        & (np.abs(c0[bn0, 1] - desk_y) <= 1.25 * h)
        & (n0[:, 1] < -0.35)
    )
    desk_nodes = b0["node_offset"] + bn0[desk_mask_loc]
    assert len(desk_nodes) > 10, f"Too few desk nodes: {len(desk_nodes)}"

    bl = bodies[load_body_idx]
    cl, bnl, nl = bl["coords"], bl["bdy_nodes"], bl["bdy_nrm"]
    load_mask_loc = (
        (cl[bnl, 0] >= load_x_range[0])
        & (cl[bnl, 0] <= load_x_range[1])
        & (np.abs(cl[bnl, 1] - load_y_target) <= 1.65 * h)
        & (nl[:, 1] > 0.35)
    )
    load_nodes = bl["node_offset"] + bnl[load_mask_loc]
    assert len(load_nodes) > 5, f"Too few load nodes: {len(load_nodes)}"

    F_vec = np.zeros(ndof, dtype=np.float64)
    F_vec[3 * load_nodes + 1] = -DESIGN_LOAD_N / len(load_nodes)
    print(f"  Desk nodes={len(desk_nodes)} | Load saddle nodes={len(load_nodes)} (z in [{cl[bnl[load_mask_loc],2].min():.1f}, {cl[bnl[load_mask_loc],2].max():.1f}])")

    # Contact penalty governed by softer PLA body (physical contact compliance)
    k_pen = PLA_MAT["E"] * h * 25.0

    desk_coords_all = c0[bn0[desk_mask_loc]]
    z_mid_desk = float(desk_coords_all[:, 2].mean())
    x_min_d, x_max_d = float(desk_coords_all[:, 0].min()), float(desk_coords_all[:, 0].max())
    mid_z_idx = np.where(np.abs(desk_coords_all[:, 2] - z_mid_desk) <= 0.75 * h)[0]
    if len(mid_z_idx) < 2:
        mid_z_idx = np.arange(len(desk_coords_all))
    anchor_z1 = int(desk_nodes[mid_z_idx[np.argmin(desk_coords_all[mid_z_idx, 0])]])
    anchor_z2 = int(desk_nodes[mid_z_idx[np.argmax(desk_coords_all[mid_z_idx, 0])]])
    anchor_x = int(desk_nodes[mid_z_idx[np.argmin(np.abs(desk_coords_all[mid_z_idx, 0] - 0.5 * (x_min_d + x_max_d)))]])

    B_rbm = fa3d.build_rbm_nullspace(bodies, total_nodes)
    anc_dofs = np.array([3 * anchor_x, 3 * anchor_z1 + 2, 3 * anchor_z2 + 2], dtype=np.int64)
    K_anc = sp.coo_matrix((np.full(3, k_pen), (anc_dofs, anc_dofs)), shape=(ndof, ndof)).tocsr()
    K_lin = K_base + K_anc + sp.diags(np.full(ndof, 1e-8), format="csr")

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

    desk_active = np.ones(len(desk_nodes), dtype=bool)
    link_active = np.ones(n_links, dtype=bool)
    u = np.zeros(ndof, dtype=np.float64)
    Ku = np.zeros(ndof, dtype=np.float64)
    f_norm = float(np.linalg.norm(F_vec))

    for it in range(25):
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
            K6[:, :3, :3] = nnT; K6[:, :3, 3:] = -nnT
            K6[:, 3:, :3] = -nnT; K6[:, 3:, 3:] = nnT
            d6 = np.column_stack([3 * g1, 3 * g1 + 1, 3 * g1 + 2, 3 * g2, 3 * g2 + 1, 3 * g2 + 2])
            rows.append(np.repeat(d6, 6, axis=1).ravel())
            cols.append(np.tile(d6, (1, 6)).ravel())
            vals.append(K6.ravel())

        K_pen = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(ndof, ndof)).tocsr() if rows else sp.csr_matrix((ndof, ndof))
        K_tot = (K_lin + K_pen).tobsr(blocksize=(3, 3))
        ml = pyamg.smoothed_aggregation_solver(K_tot, B=B_rbm, max_coarse=500)
        M = ml.aspreconditioner(cycle="V")
        u_trial, info = spla.cg(K_tot, F_vec, x0=u, rtol=1e-7, maxiter=600, M=M)
        if info != 0:
            print(f"    [warn] CG info={info} at iter {it+1}")

        if it == 0:
            u = u_trial
            Ku = K_lin @ u
            step_s = 1.0
        else:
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

    R_desk_vec = k_pen * np.maximum(g_desk, 0.0)
    R_desk_y = float(np.sum(R_desk_vec))
    R_anc_x = float(-k_pen * u[3 * anchor_x])
    R_anc_z = float(-k_pen * (u[3 * anchor_z1 + 2] + u[3 * anchor_z2 + 2]))
    x_cop_desk = float(np.sum(desk_coords_all[:, 0] * R_desk_vec) / max(R_desk_y, 1e-6))
    x_load_mean = float(cl[bnl[load_mask_loc], 0].mean())
    print(f"  3D Equilibrium: R_y={R_desk_y:.2f} N (target {DESIGN_LOAD_N:.2f} N), R_x={R_anc_x:.3f} N, R_z={R_anc_z:.3f} N | CoP_x={x_cop_desk:.2f} vs Load_x={x_load_mean:.2f} mm")
    assert abs(R_desk_y - DESIGN_LOAD_N) < 0.5, f"3D Equilibrium Y failed: {R_desk_y:.2f}"
    assert abs(R_anc_x) < 0.5 and abs(R_anc_z) < 0.5, f"3D Equilibrium X/Z failed: Rx={R_anc_x:.2f}, Rz={R_anc_z:.2f}"

    pla_vm_all, pla_szz_all, pla_tauz_all = [], [], []
    body_stats, body_nodal = [], []

    for b_idx, (b, mat, DB0) in enumerate(zip(bodies, body_mats, DB0_list)):
        ue = u[b["el_dofs"]]
        sig = ue @ DB0.T
        sxx, syy, szz = sig[:, 0], sig[:, 1], sig[:, 2]
        txy, tyz, txz = sig[:, 3], sig[:, 4], sig[:, 5]
        vm = np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2) + 3.0 * (txy ** 2 + tyz ** 2 + txz ** 2))
        szz_pos = np.maximum(szz, 0.0)
        tau_z = np.sqrt(txz ** 2 + tyz ** 2)

        n_nodes = b["n_nodes"]
        cnt = np.bincount(b["el_nodes"].ravel(), minlength=n_nodes).astype(np.float64)
        vm_n = np.zeros(n_nodes); szz_n = np.zeros(n_nodes); tz_n = np.zeros(n_nodes)
        for k in range(8):
            np.add.at(vm_n, b["el_nodes"][:, k], vm)
            np.add.at(szz_n, b["el_nodes"][:, k], szz_pos)
            np.add.at(tz_n, b["el_nodes"][:, k], tau_z)
        vm_n /= np.maximum(cnt, 1.0); szz_n /= np.maximum(cnt, 1.0); tz_n /= np.maximum(cnt, 1.0)

        off = b["node_offset"]
        u_body = u[3 * off : 3 * (off + n_nodes)].reshape(n_nodes, 3)

        if mat["name"] == "PLA":
            pla_vm_all.append(vm)
            pla_tauz_all.append(tau_z)
            if z_print_aligned is None or z_print_aligned[b_idx]:
                pla_szz_all.append(szz_pos)

        z_al = True if z_print_aligned is None else bool(z_print_aligned[b_idx])
        body_stats.append({
            "body": body_names[b_idx],
            "material": mat["name"],
            "yield_xy_mpa": mat["yield_xy"],
            "yield_z_mpa": mat["yield_z"],
            "z_is_print_layer": z_al,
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

    pla_vm_all = np.concatenate(pla_vm_all)
    pla_szz_all = np.concatenate(pla_szz_all)
    pla_tauz_all = np.concatenate(pla_tauz_all)

    u_tip_y = float(np.mean(u[3 * load_nodes + 1]))
    u_max_z_abs = float(np.max(np.abs(u[2::3])))
    # Out-of-plane warping on PLA arms specifically
    pla_uz_max = max(bs["uz_max_abs"] for bs in body_stats if bs["material"] == "PLA")

    vm_p995 = float(np.percentile(pla_vm_all, 99.5))
    vm_max = float(np.max(pla_vm_all))
    szz_p995 = float(np.percentile(pla_szz_all, 99.5))
    szz_max = float(np.max(pla_szz_all))
    tz_p995 = float(np.percentile(pla_tauz_all, 99.5))

    # Weakest-link governing yield across EVERY component using each component's own true material limit!
    comp_yields = []
    for bs in body_stats:
        y_vm = 10.0 * bs["yield_xy_mpa"] / max(bs["vm_p995"], 1e-6)
        comp_yields.append((y_vm, f"{bs['body']} 3D VM ({bs['vm_p995']:.1f}/{bs['yield_xy_mpa']:.0f} MPa)"))
        if bs["z_is_print_layer"] and bs["material"] == "PLA":
            y_z = 10.0 * bs["yield_z_mpa"] / max(bs["szz_pos_p995"], 1e-6)
            comp_yields.append((y_z, f"{bs['body']} Z-Peel ({bs['szz_pos_p995']:.1f}/{bs['yield_z_mpa']:.0f} MPa)"))
    comp_gov_yield, comp_gov_mode = min(comp_yields, key=lambda x: x[0])

    pla_mass_g = exact_pla_vol_cm3 * PLA_MAT["rho"]
    stiffness = DESIGN_LOAD_N / abs(u_tip_y)
    yield_kg_vm = 10.0 * PLA_MAT["yield_xy"] / vm_p995
    sf_z = PLA_MAT["yield_z"] / max(szz_p995, 1e-6)

    metrics = {
        "name": name,
        "h_mm": h,
        "pla_vol_cm3": round(exact_pla_vol_cm3, 2),
        "pla_mass_solid_g": round(pla_mass_g, 1),
        "n_elements": int(total_el),
        "ndof": int(ndof),
        "active_links": int(np.sum(link_active)),
        "total_links": int(n_links),
        "R_desk_y_N": round(R_desk_y, 2),
        "R_anc_x_N": round(R_anc_x, 3),
        "R_anc_z_N": round(R_anc_z, 3),
        "CoP_x_mm": round(x_cop_desk, 2),
        "Load_x_mm": round(x_load_mean, 2),
        "pla_vm_p995_mpa": round(vm_p995, 2),
        "pla_vm_max_mpa": round(vm_max, 1),
        "pla_szz_p995_mpa": round(szz_p995, 2),
        "pla_szz_max_mpa": round(szz_max, 1),
        "pla_tau_z_p995_mpa": round(tz_p995, 2),
        "deflection_y_mm": round(abs(u_tip_y), 2),
        "deflection_z_max_mm": round(pla_uz_max, 3),
        "stiffness_n_per_mm": round(stiffness, 2),
        "sf_z_peel_10kg": round(sf_z, 2),
        "est_yield_pla_vm_kg": round(yield_kg_vm, 1),
        "comp_governing_yield_kg": round(comp_gov_yield, 1),
        "comp_governing_mode": comp_gov_mode,
        "strength_per_gram_gov": round(comp_gov_yield / pla_mass_g, 2),
        "body_stats": body_stats,
        "solve_time_s": round(time.time() - t0, 1),
    }

    print(f"  ==> PLA 3D VM p99.5 = {vm_p995:.2f} MPa (max {vm_max:.1f}) | Z-Peel szz+ p99.5 = {szz_p995:.2f} MPa (max {szz_max:.1f}) | tau_z = {tz_p995:.2f} MPa")
    print(f"  ==> Tip Defl: dy = -{abs(u_tip_y):.2f} mm, max |dz| = {pla_uz_max:.3f} mm | Stiffness = {stiffness:.1f} N/mm")
    print(f"  ==> Weakest-Link Governing Yield = {comp_gov_yield:.1f} kg  [{comp_gov_mode}]")
    for bs in body_stats:
        print(f"      - {bs['body']:20s} ({bs['material']:9s}): VM p99.5={bs['vm_p995']:5.1f} (max {bs['vm_max']:5.1f}), szz+={bs['szz_pos_p995']:4.1f}, tau_z={bs['tau_z_p995']:4.1f}, |uz|max={bs['uz_max_abs']:.3f}mm")
    return metrics, body_nodal


def render_3d_v8_comparison_mitsuba(results_bundle: list, out_png: str):
    """Render 3x3 Mitsuba 3 studio 3D stress cloud sheet: Ref v2.8 vs V7 HD vs V8 Clevis."""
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

    cmap_vm = plt.get_cmap("turbo")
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
                fa3d.write_float_color_ply(ply_path, tm.vertices, tm.faces, rgb_lin)
                objs_dict[f"b{k}"] = {
                    "type": "ply",
                    "filename": ply_path,
                    "bsdf": {
                        "type": "roughplastic",
                        "alpha": 0.36,
                        "specular_reflectance": {"type": "rgb", "value": [0.16, 0.16, 0.16]},
                        "diffuse_reflectance": {"type": "mesh_attribute", "name": "vertex_color"},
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
                "key": {"type": "directional", "direction": [-0.30, -0.45, -0.84], "irradiance": {"type": "rgb", "value": [2.4, 2.4, 2.4]}},
                "fill": {"type": "directional", "direction": [0.55, 0.35, -0.75], "irradiance": {"type": "rgb", "value": [1.3, 1.35, 1.45]}},
                "rim": {"type": "directional", "direction": [0.25, -0.25, 0.93], "irradiance": {"type": "rgb", "value": [1.0, 1.05, 1.15]}},
            }
            scene_dict.update(objs_dict)
            sc = mi.load_dict(scene_dict)
            return aces(np.array(mi.render(sc)))

    fig, axes = plt.subplots(3, 3, figsize=(18.4, 16.4), dpi=180)
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]

    # Row 3 highlights the joint bottleneck:
    # Col 0: v2.8 Butterfly Coupler (idx 1)
    # Col 1: V7 HD Ø9.2 PLA Pin (idx 2)
    # Col 2: V8 Clevis 1+1+1 PLA Center Tongue + Steel Screw (idx 1 -> Arm B Tongue eye close-up!)
    remesh_edges = [
        [0.85, 0.40, 0.85],  # v2.8
        [0.75, 0.75, 0.35],  # V7 HD
        [0.65, 0.65, 0.40],  # V8 Clevis
    ]
    z_centers = [5.0, 4.4, 5.8]

    for col, (metrics, objs, body_nodal) in enumerate(results_bundle):
        mapped_full = fa3d.map_nodal_to_trimeshes(objs, body_nodal, deform_scale=1.0, max_edges=remesh_edges[col])

        img_vm = render_one(
            mapped_full, field_idx=0, vmax=45.0, cmap=cmap_vm,
            cam_dir=[0.38, -0.14, 0.91], target_override=None, margin_scale=1.08, fov=26.0, w=900, h=800, spp=64,
        )
        img_szz = render_one(
            mapped_full, field_idx=1, vmax=20.0, cmap=cmap_szz,
            cam_dir=[-0.52, 0.24, 0.82], target_override=[-2.0, 0.0, z_centers[col]], margin_scale=1.18, fov=26.0, w=900, h=680, spp=64,
        )
        if col == 0:
            j_meshes = [mapped_full[1]]
            j_bs = metrics["body_stats"][1]
            j_target = None
            j_title = f"Core Joint: {j_bs['body']}\n3D VM p99.5: {j_bs['vm_p995']:.1f} MPa (Limit 45) | τz: {j_bs['tau_z_p995']:.1f} MPa"
            j_vmax = 55.0
        elif col == 1:
            j_meshes = [mapped_full[2]]
            j_bs = metrics["body_stats"][2]
            j_target = None
            j_title = f"Core Joint: {j_bs['body']}\n3D VM p99.5: {j_bs['vm_p995']:.1f} MPa (Limit 45) | τz: {j_bs['tau_z_p995']:.1f} MPa"
            j_vmax = 55.0
        else:
            # Show V8's 1+1+1 clevis PLA fork & tongue bearing eyes (with screw hidden so you see exact bore stress!)
            j_meshes = [mapped_full[0], mapped_full[1]]
            j_bs_s = metrics["body_stats"][2]
            j_target = [0.0, 0.0, 5.8]
            j_title = f"1+1+1 Clevis Eyes (304 Steel Pin VM: {j_bs_s['vm_p995']:.1f}/205 MPa)\nPLA Fork/Tongue VM: {metrics['body_stats'][0]['vm_p995']:.1f} / {metrics['body_stats'][1]['vm_p995']:.1f} MPa"
            j_vmax = 45.0

        img_joint = render_one(
            j_meshes, field_idx=0, vmax=j_vmax, cmap=cmap_vm,
            cam_dir=[0.62, 0.32, 0.72], target_override=j_target, margin_scale=1.18, fov=26.0, w=900, h=640, spp=64,
        )

        ax0 = axes[0, col]
        ax0.imshow(img_vm); ax0.axis("off")
        ax0.set_title(
            f"{metrics['name']}\n"
            f"PLA 3D VM p99.5: {metrics['pla_vm_p995_mpa']:.1f} MPa (max {metrics['pla_vm_max_mpa']:.0f}) | Gov. Yield: {metrics['comp_governing_yield_kg']:.1f} kg\n"
            f"Defl: Δy=-{metrics['deflection_y_mm']:.2f} mm, |Δz|max={metrics['deflection_z_max_mm']:.3f} mm | Stiff: {metrics['stiffness_n_per_mm']:.1f} N/mm",
            fontsize=9.6, fontweight="bold", pad=7,
        )

        ax1 = axes[1, col]
        ax1.imshow(img_szz); ax1.axis("off")
        ax1.set_title(
            f"Hinge 3D Z-Interlayer Peel (σzz+) Close-Up\n"
            f"Flat-Printed PLA Z-Peel p99.5: {metrics['pla_szz_p995_mpa']:.1f} MPa (max {metrics['pla_szz_max_mpa']:.1f}) | SF(@20): {metrics['sf_z_peel_10kg']:.2f}×",
            fontsize=9.3, fontweight="bold", pad=7,
        )

        ax2 = axes[2, col]
        ax2.imshow(img_joint); ax2.axis("off")
        ax2.set_title(
            f"{j_title}\n"
            f"Weakest-Link Governing Yield: {metrics['comp_governing_yield_kg']:.1f} kg ({metrics['strength_per_gram_gov']:.2f} kg/g PLA)",
            fontsize=9.2, fontweight="bold", pad=7,
        )

    fig.subplots_adjust(left=0.02, right=0.91, top=0.91, bottom=0.02, wspace=0.06, hspace=0.22)
    sm0 = plt.cm.ScalarMappable(cmap=cmap_vm, norm=plt.Normalize(vmin=0, vmax=45.0))
    cbar0 = fig.colorbar(sm0, cax=fig.add_axes([0.925, 0.65, 0.015, 0.25]))
    cbar0.set_label("Full 3D Von Mises (MPa) [PLA Yield≈45]", fontsize=9.4, fontweight="bold")

    sm1 = plt.cm.ScalarMappable(cmap=cmap_szz, norm=plt.Normalize(vmin=0, vmax=20.0))
    cbar1 = fig.colorbar(sm1, cax=fig.add_axes([0.925, 0.34, 0.015, 0.24]))
    cbar1.set_label("3D Z-Peel σzz+ (MPa) [Z Limit≈20]", fontsize=9.4, fontweight="bold")

    sm2 = plt.cm.ScalarMappable(cmap=cmap_vm, norm=plt.Normalize(vmin=0, vmax=50.0))
    cbar2 = fig.colorbar(sm2, cax=fig.add_axes([0.925, 0.04, 0.015, 0.24]))
    cbar2.set_label("Joint Close-Up 3D VM (MPa)", fontsize=9.4, fontweight="bold")

    fig.suptitle(
        "True 3D Solid Multi-Body Contact FEA (Hex8, h=0.60mm) @ 10.0 kg (98.1 N, 27 mm Arm)  |  v2.8 vs V7 HD vs V8 Clevis (1+1+1 + M6x12 304 Steel)",
        fontsize=12.4, fontweight="bold", y=0.98,
    )
    plt.savefig(out_png, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"Saved V8 3D FEA comparison sheet: {out_png}")


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    h = 0.60

    # 1. Exact Original Reference v2.8 STL
    v28 = fa2d.load_exact_original_v28_unfolded()
    v28_objs = v28["meshes"]
    v28_desk_edge = v28["desk_edge_x"]

    # 2. TrussHook V7 HD (PLA Ø9.2 Pin)
    a7, b7, _, _ = v7hd.build_2d_profiles()
    A7, B7, P7 = v7hd.build_arm_A_3d(a7), v7hd.build_arm_B_3d(b7), v7hd.build_bayonet_pin_3d()
    v7_vol = (A7.volume() + B7.volume() + P7.volume()) / 1000.0

    # 3. TrussHook V8 Clevis (1+1+1 GoPro Hinge + M6x12 304 Stainless Steel Screw)
    a8, b8, _ = v8.build_2d_profiles()
    A8, B8, S8 = v8.build_arm_A_3d(a8), v8.build_arm_B_3d(b8), v8.build_steel_screw_3d()
    v8_pla_vol = (A8.volume() + B8.volume()) / 1000.0

    specs = [
        (
            "Original Reference v2.8 (Exact STL)",
            v28_objs,
            ["Top Arm", "Butterfly Coupler", "Bottom Arm"],
            [PLA_MAT, PLA_MAT, PLA_MAT],
            [(0, 1), (2, 1), (0, 2)],
            2,
            v28["desk_y"],
            (v28_desk_edge, 62.0),
            (v28_desk_edge + 20.0, v28_desk_edge + 34.0),
            v28["hook_y"],
            v28["vol_cm3"],
            [True, True, True],
        ),
        (
            "TrussHook V7 HD (PLA Ø9.2 Pin)",
            [A7, B7, P7],
            ["Arm A (Upper)", "Arm B (Lower)", "PLA Pin Ø9.2"],
            [PLA_MAT, PLA_MAT, PLA_MAT],
            [(0, 1), (0, 2), (1, 2)],
            1,
            v7hd.Y_DESK_BOT,
            (v7hd.X_DESK_EDGE, 49.0),
            (v7hd.X_DESK_EDGE + 20.0, v7hd.X_DESK_EDGE + 34.0),
            v7hd.Y_HOOK_TOP,
            v7_vol,
            [True, True, False],
        ),
        (
            "TrussHook V8 Clevis (1+1+1 + M6x12 Steel)",
            [A8, B8, S8],
            ["Arm A (Fork)", "Arm B (Tongue)", "M6x12 304 Screw"],
            [PLA_MAT, PLA_MAT, STEEL_304_MAT],
            [(0, 1), (0, 2), (1, 2)],
            1,
            v8.Y_DESK_BOT,
            (v8.X_DESK_EDGE, 49.0),
            (v8.X_DESK_EDGE + 20.0, v8.X_DESK_EDGE + 34.0),
            v8.Y_HOOK_TOP,
            v8_pla_vol,
            [True, True, False],
        ),
    ]

    all_metrics = []
    results_bundle = []
    for (name, objs, bnames, bmats, pairs, lb_idx, dy, dxr, lxr, lyt, vol, z_align) in specs:
        m, bn = solve_3d_fea_multimat(
            name=name, objs=objs, body_names=bnames, body_mats=bmats, body_pairs=pairs,
            load_body_idx=lb_idx, desk_y=dy, desk_x_range=dxr, load_x_range=lxr, load_y_target=lyt,
            h=h, exact_pla_vol_cm3=vol, z_print_aligned=z_align,
        )
        all_metrics.append(m)
        results_bundle.append((m, objs, bn))

    out_json = os.path.join(REFS_DIR, "fea_3d_v8_results.json")
    with open(out_json, "w") as f:
        json.dump(all_metrics, f, indent=2)
    print(f"\nSaved V8 3D FEA JSON: {out_json}")

    out_png = os.path.join(REFS_DIR, "fea_3d_v8_comparison.png")
    render_3d_v8_comparison_mitsuba(results_bundle, out_png)


if __name__ == "__main__":
    main()
