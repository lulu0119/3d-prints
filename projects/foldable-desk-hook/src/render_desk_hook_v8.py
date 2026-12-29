#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for TrussHook V8 Clevis (1+1+1 GoPro Hinge + Exposed M6x12 304 Steel Screw).
Renders a crisp 3-panel hero image using Mitsuba 3 (metal_ad_rgb):
  - Left:   Unfolded C-Hook mounted on a 28 mm oak desk edge (showing brushed stainless M6x12 head)
  - Center: Folded Closed-Loop Ring (76 x 78 x 11.6 mm body / 17.5 mm across exposed steel heads)
  - Right:  2-Part Flat Print Plate (Arm A Fork + Arm B Tongue, zero printed pin!)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/foldable-desk-hook/src/render_desk_hook_v8.py
"""

import os
import sys
import json
import tempfile
import numpy as np
import trimesh
import manifold3d as m3
import mitsuba as mi
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

sys.path.insert(0, SCRIPT_DIR)
import build_desk_hook_v8 as v8


def select_variant():
    for v in ("metal_ad_rgb", "scalar_rgb"):
        if v in mi.variants():
            try:
                mi.set_variant(v)
                _ = mi.Float(1.0)
                print(f"[Mitsuba {mi.__version__}] Backend: {v}")
                return v
            except Exception:
                pass
    mi.set_variant("scalar_rgb")
    return "scalar_rgb"


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.08) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def save_clean_ply(man: m3.Manifold, path: str):
    tm = v8.manifold_to_trimesh(man)
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.visual = trimesh.visual.ColorVisuals()
    clean.export(path)


def render_scene(objs: dict, cam_origin, cam_target, up, key_pos, fill_pos, floor_z=-0.05, fov=22.0, width=760, height=620, spp=128):
    scene_dict = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 8},
        "sensor": {
            "type": "perspective",
            "fov": fov,
            "to_world": mi.ScalarTransform4f().look_at(origin=cam_origin, target=cam_target, up=up),
            "film": {"type": "hdrfilm", "width": width, "height": height, "rfilter": {"type": "gaussian"}},
            "sampler": {"type": "independent", "sample_count": spp},
        },
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.38, 0.40, 0.44]}},
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=key_pos, target=cam_target, up=up)
            @ mi.ScalarTransform4f().scale([240, 240, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.2, 3.15, 3.05]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=fill_pos, target=cam_target, up=up)
            @ mi.ScalarTransform4f().scale([220, 220, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.6, 1.75, 1.95]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0, 0, floor_z]) @ mi.ScalarTransform4f().scale([1800, 1800, 1]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.16, 0.17, 0.20]}},
        },
    }
    scene_dict.update(objs)
    sc = mi.load_dict(scene_dict)
    img = np.array(mi.render(sc))
    return aces_tonemap(img)


def add_label(img_arr: np.ndarray, title: str, subtitle: str) -> Image.Image:
    im = Image.fromarray(img_arr)
    draw = ImageDraw.Draw(im)
    try:
        font_t = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 21)
        font_s = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
    except Exception:
        font_t = ImageFont.load_default()
        font_s = ImageFont.load_default()
    draw.rectangle([16, 14, 520, 68], fill=(18, 21, 27))
    draw.text((26, 20), title, fill=(242, 245, 250), font=font_t)
    draw.text((26, 46), subtitle, fill=(170, 182, 198), font=font_s)
    return im


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    select_variant()

    arm_A_2d, arm_B_2d, _ = v8.build_2d_profiles()
    arm_A = v8.build_arm_A_3d(arm_A_2d)
    arm_B = v8.build_arm_B_3d(arm_B_2d)
    screw = v8.build_steel_screw_3d()
    _, A_bed, B_bed = v8.build_print_plate(arm_A, arm_B)

    # Read FEA summary if available for accurate banner caption
    fea_sub = "1+1+1 Double-Shear | M6x12 (Ø8) 304 Steel | 0.00 mm3 Desk Fit"
    fea_json = os.path.join(REFS_DIR, "fea_3d_v8_results.json")
    if os.path.exists(fea_json):
        with open(fea_json) as f:
            res = json.load(f)
        if len(res) >= 3:
            r8 = res[2]
            fea_sub = f"3D Yield: {r8['comp_governing_yield_kg']:.1f} kg | Defl: {r8['deflection_y_mm']:.2f} mm | |Δz|={r8['deflection_z_max_mm']:.3f} mm"

    # Materials: Slate-charcoal PLA arms + realistic brushed 304 stainless steel screw
    mat_arm_A = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.16, 0.20, 0.26]}, "alpha": 0.24}
    mat_arm_B = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.24, 0.29, 0.36]}, "alpha": 0.24}
    mat_steel = {
        "type": "roughconductor",
        "material": "none",
        "eta": {"type": "rgb", "value": [0.24, 0.24, 0.25]},
        "k": {"type": "rgb", "value": [2.75, 2.75, 2.70]},
        "alpha": 0.24,
    }
    mat_desk = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.58, 0.44, 0.30]}, "alpha": 0.38}

    with tempfile.TemporaryDirectory() as tmp:
        # --- PANEL 1: Unfolded V8 Clevis on 28 mm Oak Desk Edge ---
        def stand_up(m):
            return m.rotate([90, 0, 0]).translate([0, 0, 72.0])

        uA_ply, uB_ply, uS_ply, desk_ply = [os.path.join(tmp, f) for f in ("uA.ply", "uB.ply", "uS.ply", "desk.ply")]
        save_clean_ply(stand_up(arm_A), uA_ply)
        save_clean_ply(stand_up(arm_B), uB_ply)
        save_clean_ply(stand_up(screw), uS_ply)
        desk = m3.Manifold.cube([100.0, 110.0, 28.0]).translate([v8.X_DESK_EDGE, -58.0, 72.0 + v8.Y_DESK_BOT - 28.0])
        assert (stand_up(arm_A) ^ desk).volume() + (stand_up(arm_B) ^ desk).volume() + (stand_up(screw) ^ desk).volume() < 0.001
        save_clean_ply(desk, desk_ply)

        p1 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": uA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": uB_ply, "face_normals": True, "bsdf": mat_arm_B},
                "screw": {"type": "ply", "filename": uS_ply, "face_normals": True, "bsdf": mat_steel},
                "desk": {"type": "ply", "filename": desk_ply, "face_normals": True, "bsdf": mat_desk},
            },
            cam_origin=[-250, -265, 185], cam_target=[14, -4, 72], up=[0, 0, 1],
            key_pos=[-180, -280, 320], fill_pos=[240, -140, 220], floor_z=-5.0, fov=24.5,
        )

        # --- PANEL 2: Folded Closed-Loop Ring (shows 1+1+1 Clevis + Exposed Steel Screw Head) ---
        fA = arm_A
        fB = arm_B.rotate([0, 0, 90.0])
        fS = screw
        bb = (fA + fB + fS).bounding_box()
        cx, cy, zmin = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), bb[2]
        fA_ply, fB_ply, fS_ply = [os.path.join(tmp, f) for f in ("fA.ply", "fB.ply", "fS.ply")]
        save_clean_ply(fA.translate([-cx, -cy, -zmin]), fA_ply)
        save_clean_ply(fB.translate([-cx, -cy, -zmin]), fB_ply)
        save_clean_ply(fS.translate([-cx, -cy, -zmin]), fS_ply)

        p2 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": fA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": fB_ply, "face_normals": True, "bsdf": mat_arm_B},
                "screw": {"type": "ply", "filename": fS_ply, "face_normals": True, "bsdf": mat_steel},
            },
            cam_origin=[-85, -165, 155], cam_target=[0, 2, 8.5], up=[0, 0, 1],
            key_pos=[-120, -160, 260], fill_pos=[180, 120, 180], floor_z=-0.05, fov=23.5,
        )

        # --- PANEL 3: 2-Part Flat Print Plate (Arm A Fork + Arm B Tongue, NO Printed Pin) ---
        bbp = (A_bed + B_bed).bounding_box()
        px, py = 0.5 * (bbp[0] + bbp[3]), 0.5 * (bbp[1] + bbp[4])
        pA_ply, pB_ply = [os.path.join(tmp, f) for f in ("pA.ply", "pB.ply")]
        save_clean_ply(A_bed.translate([-px, -py, 0]), pA_ply)
        save_clean_ply(B_bed.translate([-px, -py, 0]), pB_ply)

        p3 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": pA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": pB_ply, "face_normals": True, "bsdf": mat_arm_B},
            },
            cam_origin=[-20, -225, 265], cam_target=[0, 0, 5.8], up=[0, 0, 1],
            key_pos=[-150, -160, 280], fill_pos=[180, 140, 200], floor_z=-0.05, fov=26.5,
        )

    im1 = add_label(p1, "1. TrussHook V8 Clevis (1+1+1 Steel)", fea_sub)
    im2 = add_label(p2, "2. Exposed M6x12 304 Steel Hinge", "11.6 mm Flat Body (17.5 mm w/ Heads) | 2.38 mm Barb Clasp")
    im3 = add_label(p3, "3. 2-Part Flat Bed Plate (No Pin)", "24.3 cm3 (~25.6 g PLA) + M6x12 Screw | Normal Auto Support")

    gap = 12
    W = im1.width * 3 + gap * 2
    H = im1.height
    canvas = Image.new("RGB", (W, H), (22, 25, 31))
    canvas.paste(im1, (0, 0))
    canvas.paste(im2, (im1.width + gap, 0))
    canvas.paste(im3, (im1.width * 2 + gap * 2, 0))

    out_path = os.path.join(REFS_DIR, "render_desk_hook_v8.png")
    canvas.save(out_path)
    print(f"Saved V8 3-panel hero render: {out_path} ({W}x{H})")


if __name__ == "__main__":
    main()
