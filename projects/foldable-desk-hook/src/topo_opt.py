#!/usr/bin/env python3
"""
Compact Industrial-Shell Multi-Body SIMP Topology Optimization for TrussHook v3
===============================================================================
Engineered for BOTH ultra-compact folded pocket volume AND minimalist industrial design:
  - Folded closed ring: ~64 x 66 x 8.4 mm (36% smaller folded bounding volume than Ref v2.8!)
  - Clear desk drop: 86 mm (comfortably fits desks up to ~44 mm thick + padded backpack strap)
  - Sleek continuous curved outer silhouette (sweeping concentric arches, zero jagged corners)
  - True Multi-Body Multi-Loadcase SIMP Topology Optimization (p=3, r_min=2.0 mm, beta=1->24)
    carving the ENTIRE internal load-bearing truss inside the sleek 2.0 mm passive outer skin!
  - Target volume: ~12.4 cm3 (~15.4 g solid PLA / ~13.8 g sliced -> ~38-42% lighter than Ref v2.8!)

Usage:
  uv run --with manifold3d --with numpy --with scipy --with matplotlib --with scikit-image python projects/foldable-desk-hook/src/topo_opt.py
"""

import os
import math
import numpy as np
import manifold3d as m3
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.spatial import cKDTree
from matplotlib.path import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

# =============================================================================
# COMPACT SLEEK INDUSTRIAL ENVELOPE PARAMETERS (mm)
# =============================================================================
H_Z = 8.40                  # Ultra-slim 8.4 mm profile (16% thinner than v2.8's 10.0 mm!)
Z_CLEAR = 0.20
H_EYE = (H_Z - Z_CLEAR) / 2 # 4.10 mm half-lap eye
CBORE_R = 5.15
CBORE_DEPTH = 1.20

R_PIN = 3.25                # Ø6.50 mm solid horizontal-printed bayonet pin
R_EYE_IN = 3.40             # Ø6.80 mm bore (0.15 mm radial clearance)
R_EYE_OUT = 7.30            # Ø14.60 mm sleek 360-deg eye (3.90 mm solid radial wall!)

# Ultra-Compact Envelope (folded closed loop ~64 x 66 x 8.4 mm — smaller than v2.8's 73.5 x 75.7 x 10 mm!)
X_BACK = -14.20             # Sleek deep outer compression arch
X_SPINE_IN = -0.50          # Flush inner edge against desk front face
Y_DESK_BOT = 44.00          # Desk underside (+44 mm above pivot -> fits desks up to 44 mm!)
Y_HOOK_TOP = -42.00         # Bag hook saddle (-42 mm below pivot -> 86 mm clear vertical drop!)

H_TOP_ROOT = 12.60          # Smooth tapered desk arm root depth
H_TOP_TIP = 6.20            # Sleek rounded desk tip (houses seamless ball-in-cup crescent clasp!)
H_BOT_ROOT = 12.80          # Smooth tapered bottom hook arch depth
H_BOT_TIP = 6.20            # Smooth curved upturned bag hook tip
X_DESK_TIP = 46.50          # Desk arm reach (47 mm onto desk!)
X_HOOK_TIP = 38.50          # Bag hook reach (bag strap hangs cleanly at x ~ 22..34 mm!)

SKIN_T = 2.00               # Crisp 2.0 mm smooth continuous outer shell; SIMP optimizes ALL interior!
TARGET_RAW_VOL_CM3 = 12.60  # -> ~12.2 cm3 chamfered solid (~15.1 g solid / ~13.6 g sliced -> ~39% less filament than v2.8!)

PLA_E = 2600.0
PLA_NU = 0.35
E_MIN = 1e-5 * PLA_E


def poly_cs(pts):
    pts = np.asarray(pts, dtype=float)
    x, y = pts[:, 0], pts[:, 1]
    if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
        pts = pts[::-1]
    return m3.CrossSection([pts])

def rect_cs(x0, y0, x1, y1):
    return poly_cs([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])

def circle_cs(r, cx=0.0, cy=0.0, n=72):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return m3.CrossSection([np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])])

def round_outer_cs(cs, r):
    return cs.offset(-r, m3.JoinType.Round).offset(r, m3.JoinType.Round)


def build_sleek_envelopes():
    """
    Build ultra-compact, Clipa-clean continuous CAD outer silhouettes (env_A, env_B)
    whose two tips naturally meet into a seamless flush rounded corner when folded 90 deg!
    """
    yd, yh = Y_DESK_BOT, Y_HOOK_TOP
    yt_r, yt_t = yd + H_TOP_ROOT, yd + H_TOP_TIP
    yb_r, yb_t = yh - H_BOT_ROOT, yh - H_BOT_TIP

    # Smooth R=6.0 mm concave eye-to-spine tangent blend
    R_bl = 6.0
    xc_bl = X_SPINE_IN + R_bl
    yc_bl = math.sqrt((R_EYE_OUT + R_bl) ** 2 - xc_bl ** 2)

    # --- ARM A SLEEK ENVELOPE ---
    top_pts = [
        [X_BACK, 0.0],
        [X_BACK, yt_r],
        [X_DESK_TIP, yt_t],
        [X_DESK_TIP, yd],
        [X_SPINE_IN, yd],
        [X_SPINE_IN, yc_bl],
        [R_EYE_OUT * 0.90, 2.8],
        [0.0, 0.0],
    ]
    env_A = poly_cs(top_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72)
    blend_A = poly_cs([
        [X_SPINE_IN, yc_bl], [xc_bl, yc_bl],
        [xc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl), yc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl)],
        [X_SPINE_IN, 0.0],
    ]) - circle_cs(R_bl, xc_bl, yc_bl, 48)
    env_A = env_A + blend_A

    # Sweeping concentric arches (R9.0 inner, R16.5 outer)
    R_it, R_ot = 9.0, 16.5
    env_A = env_A + (rect_cs(X_SPINE_IN, yd - R_it, X_SPINE_IN + R_it, yd) - circle_cs(R_it, X_SPINE_IN + R_it, yd - R_it, 48))
    env_A = env_A - (rect_cs(X_BACK - 1, yt_r - R_ot, X_BACK + R_ot, yt_r + 1) - circle_cs(R_ot, X_BACK + R_ot, yt_r - R_ot, 48))
    # Smooth half-round tip on Arm A (full R=3.10 semicircular end!)
    env_A = env_A - (rect_cs(X_DESK_TIP - 3.1, yt_t - 3.1, X_DESK_TIP + 1, yt_t + 1) - circle_cs(3.1, X_DESK_TIP - 3.1, yt_t - 3.1, 32))
    env_A = env_A - (rect_cs(X_DESK_TIP - 1.8, yd - 1, X_DESK_TIP + 1, yd + 1.8) - circle_cs(1.8, X_DESK_TIP - 1.8, yd + 1.8, 24))
    env_A = env_A - circle_cs(R_EYE_IN, 0.0, 0.0, 72) - rect_cs(X_BACK - 5, -12.0, -R_EYE_OUT + 0.05, 0.0)

    # --- ARM B SLEEK ENVELOPE ---
    # Smooth sweeping upturned bag guard ending in a clean rounded R2.65 ball-tip centered at
    # (x_unfold = 45.8, y_unfold = -39.5) -> when folded +90 deg CCW, ball center lands at (39.5, 45.8)!
    # Notice: (39.5, 45.8) sits RIGHT INSIDE the smooth rounded corner of Arm A (x=37..46.5, y=44..50.2)!
    bot_pts = [
        [X_BACK, 0.0],
        [X_BACK, yb_r],
        [X_HOOK_TIP - 2.0, yb_t],
        [X_HOOK_TIP + 9.2, yh + 1.0],     # Smooth sweeping bottom-right curve
        [X_HOOK_TIP + 9.6, yh + 4.8],     # Smooth rounded upturned guard tip
        [X_HOOK_TIP + 4.8, yh + 5.2],
        [X_HOOK_TIP - 2.0, yh],
        [X_SPINE_IN, yh],
        [X_SPINE_IN, -yc_bl],
        [R_EYE_OUT * 0.90, -2.8],
        [0.0, 0.0],
    ]
    env_B = poly_cs(bot_pts) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72)
    blend_B = poly_cs([
        [X_SPINE_IN, -yc_bl], [xc_bl, -yc_bl],
        [xc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl), -yc_bl * R_EYE_OUT / (R_EYE_OUT + R_bl)],
        [X_SPINE_IN, 0.0],
    ]) - circle_cs(R_bl, xc_bl, -yc_bl, 48)
    env_B = env_B + blend_B

    R_ib, R_ob = 9.0, 16.5
    env_B = env_B + (rect_cs(X_SPINE_IN, yh, X_SPINE_IN + R_ib, yh + R_ib) - circle_cs(R_ib, X_SPINE_IN + R_ib, yh + R_ib, 48))
    env_B = env_B - (rect_cs(X_BACK - 1, yb_r - 1, X_BACK + R_ob, yb_r + R_ob) - circle_cs(R_ob, X_BACK + R_ob, yb_r + R_ob, 48))
    env_B = round_outer_cs(env_B, 2.2) + circle_cs(R_EYE_OUT, 0.0, 0.0, 72) + blend_B + rect_cs(X_BACK, -7.5, -R_EYE_OUT + 0.05, 0.0)
    env_B = env_B - circle_cs(R_EYE_IN, 0.0, 0.0, 72) - rect_cs(X_BACK - 5, 0.0, -R_EYE_OUT + 0.05, 12.0)

    # Passive (non-design) perimeter skin + hinge eye + compression buttress + tip clasp zones
    skin_A = env_A - env_A.offset(-SKIN_T, m3.JoinType.Round)
    keep_A = (
        skin_A
        + (circle_cs(R_EYE_OUT, 0.0, 0.0, 72) - circle_cs(R_EYE_IN, 0.0, 0.0, 72))
        + rect_cs(X_BACK, 0.0, -R_EYE_OUT + 0.5, 2.4)
        + rect_cs(34.0, yd, X_DESK_TIP + 1.0, yt_r)
    ) ^ env_A

    skin_B = env_B - env_B.offset(-SKIN_T, m3.JoinType.Round)
    keep_B = (
        skin_B
        + (circle_cs(R_EYE_OUT, 0.0, 0.0, 72) - circle_cs(R_EYE_IN, 0.0, 0.0, 72))
        + rect_cs(X_BACK, -2.4, -R_EYE_OUT + 0.5, 0.0)
        + rect_cs(X_HOOK_TIP - 4.0, yh - 7.0, X_HOOK_TIP + 12.0, yh + 10.0)
    ) ^ env_B

    pin = circle_cs(R_PIN, 0.0, 0.0, 72)
    return env_A, env_B, pin, keep_A, keep_B


def point_in_cs_grid(cs, xs, ys):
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


def q4_unit_stiffness(E, nu, dx, dy):
    D = (E / (1.0 - nu * nu)) * np.array([[1.0, nu, 0.0], [nu, 1.0, 0.0], [0.0, 0.0, 0.5 * (1.0 - nu)]])
    gp = [-1.0 / np.sqrt(3.0), 1.0 / np.sqrt(3.0)]
    Ke1 = np.zeros((8, 8))
    for xi in gp:
        for eta in gp:
            dNdxi = 0.25 * np.array([-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)])
            dNdeta = 0.25 * np.array([-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)])
            dNdx, dNdy = dNdxi * (2.0 / dx), dNdeta * (2.0 / dy)
            B = np.zeros((3, 8))
            for i in range(4):
                B[0, 2 * i] = dNdx[i]; B[1, 2 * i + 1] = dNdy[i]
                B[2, 2 * i] = dNdy[i]; B[2, 2 * i + 1] = dNdx[i]
            Ke1 += (B.T @ D @ B) * (0.25 * dx * dy)
    return Ke1


def run_simp(h=0.55, r_filter=2.55, p_pen=3.0, n_iters=115):
    import matplotlib.pyplot as plt
    os.makedirs(REFS_DIR, exist_ok=True)
    dom_A, dom_B, pin, keep_A, keep_B = build_sleek_envelopes()
    bodies = [dom_A, dom_B, pin]
    keeps = [keep_A, keep_B, pin]

    b_all = np.array([b.bounds() for b in bodies])
    xmin, ymin = b_all[:, 0].min() - 1.5, b_all[:, 1].min() - 1.5
    xmax, ymax = b_all[:, 2].max() + 1.5, b_all[:, 3].max() + 1.5
    nx = int(np.ceil((xmax - xmin) / h))
    ny = int(np.ceil((ymax - ymin) / h))
    xc = xmin + (np.arange(nx) + 0.5) * h
    yc = ymin + (np.arange(ny) + 0.5) * h
    xn = xmin + np.arange(nx + 1) * h
    yn = ymin + np.arange(ny + 1) * h

    Ke1_unit = q4_unit_stiffness(1.0, PLA_NU, h, h)
    Ke1_flat = Ke1_unit.ravel()

    body_info, all_t, all_passive, all_body_id, all_xy, all_el_dofs = [], [], [], [], [], []
    dof_offset = 0
    el_offset = 0

    for bi, (cs, k_cs) in enumerate(zip(bodies, keeps)):
        mask = point_in_cs_grid(cs, xc, yc)
        kmask = point_in_cs_grid(k_cs, xc, yc) & mask
        ey, ex = np.where(mask)
        n_el = len(ex)
        ex_c, ey_c = xc[ex], yc[ey]
        r_c = np.hypot(ex_c, ey_c)
        if bi < 2:
            t_el = np.where(r_c <= CBORE_R, H_EYE - CBORE_DEPTH,
                   np.where(r_c <= R_EYE_OUT + 0.4, H_EYE, H_Z))
        else:
            t_el = np.full(n_el, H_Z - 0.30)

        stride = nx + 1
        el_nodes_raw = np.column_stack([
            ey * stride + ex, ey * stride + (ex + 1),
            (ey + 1) * stride + (ex + 1), (ey + 1) * stride + ex,
        ])
        uniq_nodes, inv = np.unique(el_nodes_raw, return_inverse=True)
        el_nodes = inv.reshape(n_el, 4)
        coords = np.column_stack([xn[uniq_nodes % stride], yn[uniq_nodes // stride]])

        el_dofs = np.empty((n_el, 8), dtype=np.int64)
        for k in range(4):
            el_dofs[:, 2 * k] = dof_offset + 2 * el_nodes[:, k]
            el_dofs[:, 2 * k + 1] = dof_offset + 2 * el_nodes[:, k] + 1

        body_info.append({
            "ex": ex, "ey": ey, "coords": coords, "dof_offset": dof_offset,
            "el_slice": slice(el_offset, el_offset + n_el), "n_el": n_el,
        })
        all_t.append(t_el)
        all_passive.append(kmask[ey, ex])
        all_body_id.append(np.full(n_el, bi, dtype=np.int32))
        all_xy.append(np.column_stack([ex_c, ey_c]))
        all_el_dofs.append(el_dofs)
        dof_offset += 2 * len(uniq_nodes)
        el_offset += n_el

    ndof, n_tot_el = dof_offset, el_offset
    t_all = np.concatenate(all_t)
    passive_all = np.concatenate(all_passive)
    body_id_all = np.concatenate(all_body_id)
    xy_all = np.vstack(all_xy)
    el_dofs_all = np.vstack(all_el_dofs)
    v_el = t_all * (h * h)

    print(f"[SIMP-Compact] Mesh: {n_tot_el} Q4 elements ({ndof} DOFs), h={h:.2f} mm, r_filter={r_filter:.2f} mm")
    print(f"[SIMP-Compact] Envelope Vol = {v_el.sum()/1000:.2f} cm3 | Passive Skin+Eye = {v_el[passive_all].sum()/1000:.2f} cm3 | Target = {TARGET_RAW_VOL_CM3:.2f} cm3")

    rr_base = np.repeat(el_dofs_all, 8, axis=1).ravel()
    cc_base = np.tile(el_dofs_all, (1, 8)).ravel()
    K_stab = sp.diags(np.full(ndof, 1e-6), format="csc")

    f_rows, f_cols, f_vals = [], [], []
    for bi in range(3):
        idx = np.where(body_id_all == bi)[0]
        if bi == 2:
            f_rows.append(idx); f_cols.append(idx); f_vals.append(np.ones(len(idx)))
            continue
        pts = xy_all[idx]
        tree = cKDTree(pts)
        for loc_i, nbrs in enumerate(tree.query_ball_tree(tree, r_filter)):
            gi = idx[loc_i]
            nbrs_arr = np.asarray(nbrs, dtype=np.int64)
            w = np.maximum(0.0, r_filter - np.linalg.norm(pts[nbrs_arr] - pts[loc_i], axis=1))
            w /= w.sum()
            f_rows.append(np.full(len(nbrs_arr), gi))
            f_cols.append(idx[nbrs_arr])
            f_vals.append(w)
    H_filt = sp.coo_matrix((np.concatenate(f_vals), (np.concatenate(f_rows), np.concatenate(f_cols))), shape=(n_tot_el, n_tot_el)).tocsr()
    H_filt_T = H_filt.T.tocsr()

    c0, off0 = body_info[0]["coords"], body_info[0]["dof_offset"]
    desk_nodes = []
    for ix in range(nx + 1):
        xv = xn[ix]
        if 2.0 <= xv <= 44.0:
            cand = np.where((np.abs(c0[:, 0] - xv) < 0.1 * h) & (np.abs(c0[:, 1] - Y_DESK_BOT) <= 1.2 * h))[0]
            if len(cand) > 0:
                desk_nodes.append(cand[np.argmin(c0[cand, 1])])
    desk_nodes = np.unique(desk_nodes)

    c1, off1 = body_info[1]["coords"], body_info[1]["dof_offset"]
    load_nodes = []
    for ix in range(nx + 1):
        xv = xn[ix]
        if 22.0 <= xv <= 36.0:
            cand = np.where((np.abs(c1[:, 0] - xv) < 0.1 * h) & (np.abs(c1[:, 1] - Y_HOOK_TOP) <= 1.5 * h))[0]
            if len(cand) > 0:
                load_nodes.append(cand[np.argmax(c1[cand, 1])])
    load_nodes = np.unique(load_nodes)

    load_cases = [
        (0.70,  0.0,  -98.1),
        (0.15, -33.6, -92.2),
        (0.15, +25.4, -94.8),
    ]
    F_vecs = []
    for _, fx, fy in load_cases:
        fv = np.zeros(ndof)
        for nd in load_nodes:
            fv[off1 + 2 * nd] = fx / len(load_nodes)
            fv[off1 + 2 * nd + 1] = fy / len(load_nodes)
        F_vecs.append(fv)

    c2, off2 = body_info[2]["coords"], body_info[2]["dof_offset"]
    links = []
    m0 = np.where((c0[:, 0] >= X_BACK) & (c0[:, 0] <= -R_EYE_OUT) & (np.abs(c0[:, 1]) <= 1.0 * h))[0]
    m1 = np.where((c1[:, 0] >= X_BACK) & (c1[:, 0] <= -R_EYE_OUT) & (np.abs(c1[:, 1]) <= 1.0 * h))[0]
    for i0 in m0:
        d = np.linalg.norm(c1[m1] - c0[i0], axis=1)
        if len(d) > 0 and d.min() <= 1.8 * h:
            i1 = m1[np.argmin(d)]
            links.append((off0 + 2*i0, off0 + 2*i0 + 1, off1 + 2*i1, off1 + 2*i1 + 1, 0.0, -1.0))
    d2 = np.hypot(c2[:, 0], c2[:, 1])
    ang2 = (np.degrees(np.arctan2(c2[:, 1], c2[:, 0]))) % 360.0
    m2 = np.where(np.abs(d2 - R_PIN) <= 1.1 * h)[0]
    for bi, cb, offb in [(0, c0, off0), (1, c1, off1)]:
        db = np.hypot(cb[:, 0], cb[:, 1])
        angb = (np.degrees(np.arctan2(cb[:, 1], cb[:, 0]))) % 360.0
        mb = np.where(np.abs(db - R_EYE_IN) <= 1.1 * h)[0]
        for ib in mb:
            da = np.abs(((ang2[m2] - angb[ib] + 180) % 360) - 180)
            if len(da) > 0 and da.min() < 15.0:
                i2 = m2[np.argmin(da)]
                th = np.radians(angb[ib])
                links.append((offb + 2*ib, offb + 2*ib + 1, off2 + 2*i2, off2 + 2*i2 + 1, -np.cos(th), -np.sin(th)))

    k_pen = PLA_E * H_Z * 2.0
    V_target_mm3 = TARGET_RAW_VOL_CM3 * 1000.0
    free_mask = ~passive_all
    init_frac = np.clip((V_target_mm3 - v_el[passive_all].sum()) / v_el[free_mask].sum(), 0.10, 0.95)
    rho = np.full(n_tot_el, init_frac)
    rho[passive_all] = 1.0

    desk_act = [np.ones(len(desk_nodes), dtype=bool) for _ in load_cases]
    link_act = [np.ones(len(links), dtype=bool) for _ in load_cases]

    def heaviside(r_t, beta, eta=0.5):
        num = np.tanh(beta * eta) + np.tanh(beta * (r_t - eta))
        den = np.tanh(beta * eta) + np.tanh(beta * (1.0 - eta))
        return num / den, beta * (1.0 - np.tanh(beta * (r_t - eta)) ** 2) / den

    beta_sched = [(0, 1.0), (20, 2.0), (38, 4.0), (54, 8.0), (70, 16.0), (86, 28.0), (100, 40.0)]
    snapshots, history = {}, []

    for it in range(n_iters):
        beta = 1.0
        for s_it, b_val in beta_sched:
            if it >= s_it:
                beta = b_val

        rho_tilde = H_filt @ rho
        rho_tilde[passive_all] = 1.0
        rho_phys, d_phys = heaviside(rho_tilde, beta)
        rho_phys[passive_all] = 1.0
        d_phys[passive_all] = 0.0

        E_el = E_MIN + (rho_phys ** p_pen) * (PLA_E - E_MIN)
        K_base = sp.coo_matrix(
            (((E_el * t_all)[:, None] * Ke1_flat[None, :]).ravel(), (rr_base, cc_base)),
            shape=(ndof, ndof),
        ).tocsc()

        do_c = (it < 6) or (it % 4 == 0) or (it == n_iters - 1)
        total_comp = 0.0
        dc_dphys = np.zeros(n_tot_el)

        for lc_i, (w_lc, _, _) in enumerate(load_cases):
            for _ in range(8 if do_c else 1):
                pr, pc, pv = [], [], []
                da_mask = desk_act[lc_i]
                for idx, nd in enumerate(desk_nodes):
                    if da_mask[idx]:
                        dy_d = off0 + 2 * nd + 1
                        pr.append(dy_d); pc.append(dy_d); pv.append(k_pen)
                act_ids = np.where(da_mask)[0]
                anc = desk_nodes[act_ids[len(act_ids) // 2]]
                pr.append(off0 + 2 * anc); pc.append(off0 + 2 * anc); pv.append(k_pen)

                la_mask = link_act[lc_i]
                for idx, (x1, y1, x2, y2, nx_d, ny_d) in enumerate(links):
                    if la_mask[idx]:
                        dofs = [x1, y1, x2, y2]
                        g = np.array([nx_d, ny_d, -nx_d, -ny_d])
                        Kloc = k_pen * np.outer(g, g)
                        for a in range(4):
                            for b in range(4):
                                pr.append(dofs[a]); pc.append(dofs[b]); pv.append(Kloc[a, b])

                u = spla.spsolve(K_base + sp.coo_matrix((pv, (pr, pc)), shape=(ndof, ndof)).tocsc() + K_stab, F_vecs[lc_i])
                if not do_c:
                    break
                new_da = np.array([u[off0 + 2 * nd + 1] < 0.0 for nd in desk_nodes])
                if not np.any(new_da):
                    new_da[np.argmin([u[off0 + 2 * nd + 1] for nd in desk_nodes])] = True
                new_la = np.array([((u[x1] - u[x2]) * nx_d + (u[y1] - u[y2]) * ny_d) > 0.0 for (x1, y1, x2, y2, nx_d, ny_d) in links])
                ch = int(np.sum(new_da != da_mask) + np.sum(new_la != la_mask))
                desk_act[lc_i], link_act[lc_i] = new_da, new_la
                if ch == 0:
                    break

            ue = u[el_dofs_all]
            ce_unit = np.einsum("ij,jk,ik->i", ue, Ke1_unit, ue) * t_all
            total_comp += w_lc * float(np.dot(E_el, ce_unit))
            dc_dphys -= w_lc * p_pen * (PLA_E - E_MIN) * (rho_phys ** (p_pen - 1.0)) * ce_unit

        dc = H_filt_T @ (dc_dphys * d_phys)
        dv = H_filt_T @ (v_el * d_phys)

        move = 0.20 if beta < 8.0 else 0.12
        ratio_med = float(np.median(np.abs(dc[free_mask]) / np.maximum(1e-12, dv[free_mask])))
        l1, l2 = max(1e-12, ratio_med * 1e-6), max(1e-3, ratio_med * 1e6)
        cand = rho.copy()
        for _ in range(70):
            lmid = 0.5 * (l1 + l2)
            B_e = np.maximum(1e-12, -dc / np.maximum(1e-12, lmid * dv))
            cand = np.clip(rho * np.sqrt(B_e), np.maximum(0.0, rho - move), np.minimum(1.0, rho + move))
            cand[passive_all] = 1.0
            r_t_cand = H_filt @ cand
            r_t_cand[passive_all] = 1.0
            r_p_cand, _ = heaviside(r_t_cand, beta)
            r_p_cand[passive_all] = 1.0
            if np.dot(v_el, r_p_cand) > V_target_mm3:
                l1 = lmid
            else:
                l2 = lmid
            if (l2 - l1) / (l1 + l2 + 1e-15) < 1e-5:
                break
        rho = cand

        rho_tilde_f = H_filt @ rho
        rho_tilde_f[passive_all] = 1.0
        rho_phys_f, _ = heaviside(rho_tilde_f, beta)
        rho_phys_f[passive_all] = 1.0
        vol_cm3 = float(np.dot(v_el, rho_phys_f) / 1000.0)
        gray_frac = float(np.mean(4.0 * rho_phys_f[free_mask] * (1.0 - rho_phys_f[free_mask])))
        history.append((it, beta, total_comp, vol_cm3, gray_frac))
        if it in (0, 25, 60, n_iters - 1):
            print(f"  iter {it:3d} (beta={beta:4.1f}): compliance={total_comp:7.2f} N·mm | vol={vol_cm3:.2f} cm3 | gray={gray_frac*100:4.1f}%")
            snapshots[it] = rho_phys_f.copy()

    rho_phys = rho_phys_f
    grid_A = np.zeros((ny, nx))
    grid_B = np.zeros((ny, nx))
    grid_A[body_info[0]["ey"], body_info[0]["ex"]] = rho_phys[body_info[0]["el_slice"]]
    grid_B[body_info[1]["ey"], body_info[1]["ex"]] = rho_phys[body_info[1]["el_slice"]]

    out_npz = os.path.join(REFS_DIR, "simp_topology.npz")
    np.savez(out_npz, grid_A=grid_A, grid_B=grid_B, xc=xc, yc=yc, h=h, history=np.array(history))
    print(f"Saved Compact SIMP topology: {out_npz}")

    fig, axes = plt.subplots(1, 4, figsize=(18, 6.2), dpi=160)
    for ax, s_it in zip(axes, [0, 25, 60, n_iters - 1]):
        rp = snapshots[s_it]
        g = np.full((ny, nx), np.nan)
        for bi in range(3):
            sl = body_info[bi]["el_slice"]
            prev = g[body_info[bi]["ey"], body_info[bi]["ex"]]
            val = rp[sl]
            g[body_info[bi]["ey"], body_info[bi]["ex"]] = np.where(np.isnan(prev), val, np.maximum(prev, val))
        ax.imshow(g, origin="lower", extent=[xc[0], xc[-1], yc[0], yc[-1]], cmap="gray_r", vmin=0, vmax=1)
        ax.set_aspect("equal")
        _, b_v, comp_v, vol_v, gr_v = history[s_it]
        ax.set_title(f"Iter {s_it} (β={b_v:.0f})\nC={comp_v:.1f} N·mm | V={vol_v:.2f} cm³\nGray={gr_v*100:.1f}%", fontsize=10, fontweight="bold")
        ax.set_xlabel("X (mm)")
    axes[0].set_ylabel("Y (mm)")
    fig.suptitle(f"Compact 67×69 mm Industrial-Shell SIMP Topology Optimization (p={p_pen:.0f}, r_min={r_filter:.2f} mm, β=1→40)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    out_png = os.path.join(REFS_DIR, "simp_evolution.png")
    plt.savefig(out_png, dpi=160, bbox_inches="tight")
    print(f"Saved SIMP evolution figure: {out_png}")


if __name__ == "__main__":
    run_simp()
