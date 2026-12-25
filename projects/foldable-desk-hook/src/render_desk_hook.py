#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for TrussHook (Foldable Desk Bag Hook).
Renders a crisp 3-panel hero image using Mitsuba 3 (metal_ad_rgb, low-distortion fov=22 deg):
  - Left:   Unfolded Working C-Hook mounted on a 30 mm oak desk edge
  - Center: Folded Closed-Loop Ring (76 x 80 x 8.6 mm, clips straight onto backpack strap)
  - Right:  1-Plate Flat Print Layout (requires build-plate support + dissimilar support interface material under both half-lap eyes)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/foldable-desk-hook/src/render_desk_hook.py
"""

import os
import sys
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
import build_desk_hook as dh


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


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.05) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def save_clean_ply(man: m3.Manifold, path: str):
    tm = dh.manifold_to_trimesh(man)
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
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.36, 0.38, 0.41]}},
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=key_pos, target=cam_target, up=up)
            @ mi.ScalarTransform4f().scale([240, 240, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.1, 3.05, 2.95]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=fill_pos, target=cam_target, up=up)
            @ mi.ScalarTransform4f().scale([220, 220, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.5, 1.65, 1.85]}},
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
        font_t = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
        font_s = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
    except Exception:
        font_t = ImageFont.load_default()
        font_s = ImageFont.load_default()
    draw.rectangle([16, 14, 460, 68], fill=(18, 21, 27))
    draw.text((26, 20), title, fill=(242, 245, 250), font=font_t)
    draw.text((26, 46), subtitle, fill=(170, 182, 198), font=font_s)
    return im


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    select_variant()

    arm_A_2d, arm_B_2d, _, _ = dh.build_2d_profiles()
    arm_A = dh.build_arm_A_3d(arm_A_2d)
    arm_B = dh.build_arm_B_3d(arm_B_2d)
    pin = dh.build_bayonet_pin_3d()
    _, A_bed, B_bed, P_bed = dh.build_print_plate(arm_A, arm_B, pin)

    # Materials
    mat_arm_A = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.18, 0.22, 0.28]}, "alpha": 0.24}
    mat_arm_B = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.25, 0.30, 0.37]}, "alpha": 0.24}
    mat_pin = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.90, 0.36, 0.08]}, "alpha": 0.20}
    mat_desk = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.58, 0.44, 0.30]}, "alpha": 0.38}

    with tempfile.TemporaryDirectory() as tmp:
        # --- PANEL 1: Unfolded Hook Mounted Upright on a 30 mm Oak Desk Edge ---
        # Stand the hook upright: map working (X, Y, Z) -> world (X, Z, Y + 70) so +Y (up) becomes +Z (up)!
        def stand_up(m):
            return m.rotate([90, 0, 0]).translate([0, 0, 70.0])

        uA_ply, uB_ply, uP_ply, desk_ply = [os.path.join(tmp, f) for f in ("uA.ply", "uB.ply", "uP.ply", "desk.ply")]
        save_clean_ply(stand_up(arm_A), uA_ply)
        save_clean_ply(stand_up(arm_B), uB_ply)
        save_clean_ply(stand_up(pin), uP_ply)
        # Virtual 28 mm thick sharp-90-deg oak desk slab strictly at x >= X_DESK_EDGE (ZERO interpenetration!)
        desk = m3.Manifold.cube([100.0, 110.0, 28.0]).translate([dh.X_DESK_EDGE, -58.0, 70.0 + dh.Y_DESK_BOT - 28.0])
        ov_render_desk = (stand_up(arm_A) ^ desk).volume() + (stand_up(arm_B) ^ desk).volume() + (stand_up(pin) ^ desk).volume()
        assert ov_render_desk < 0.001, f"Render desk interpenetration: {ov_render_desk:.4f} mm3!"
        save_clean_ply(desk, desk_ply)

        p1 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": uA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": uB_ply, "face_normals": True, "bsdf": mat_arm_B},
                "pin": {"type": "ply", "filename": uP_ply, "face_normals": True, "bsdf": mat_pin},
                "desk": {"type": "ply", "filename": desk_ply, "face_normals": True, "bsdf": mat_desk},
            },
            cam_origin=[-250, -260, 180], cam_target=[14, -4, 70], up=[0, 0, 1],
            key_pos=[-180, -280, 320], fill_pos=[240, -140, 220], floor_z=-5.0, fov=24.0,
        )

        # --- PANEL 2: Folded Closed-Loop Portable Ring (flat on studio table) ---
        fA = arm_A
        fB = arm_B.rotate([0, 0, 90.0])
        fP = pin
        bb = (fA + fB + fP).bounding_box()
        cx, cy = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4])
        fA_ply, fB_ply, fP_ply = [os.path.join(tmp, f) for f in ("fA.ply", "fB.ply", "fP.ply")]
        save_clean_ply(fA.translate([-cx, -cy, 0]), fA_ply)
        save_clean_ply(fB.translate([-cx, -cy, 0]), fB_ply)
        save_clean_ply(fP.translate([-cx, -cy, 0]), fP_ply)

        p2 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": fA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": fB_ply, "face_normals": True, "bsdf": mat_arm_B},
                "pin": {"type": "ply", "filename": fP_ply, "face_normals": True, "bsdf": mat_pin},
            },
            cam_origin=[-60, -148, 180], cam_target=[0, 2, 4.2], up=[0, 0, 1],
            key_pos=[-120, -160, 260], fill_pos=[180, 120, 180], floor_z=-0.05, fov=22.0,
        )

        # --- PANEL 3: 1-Plate Flat Print Layout (requires support + dissimilar interface material under both eyes) ---
        bbp = (A_bed + B_bed + P_bed).bounding_box()
        px, py = 0.5 * (bbp[0] + bbp[3]), 0.5 * (bbp[1] + bbp[4])
        pA_ply, pB_ply, pP_ply = [os.path.join(tmp, f) for f in ("pA.ply", "pB.ply", "pP.ply")]
        save_clean_ply(A_bed.translate([-px, -py, 0]), pA_ply)
        save_clean_ply(B_bed.translate([-px, -py, 0]), pB_ply)
        save_clean_ply(P_bed.translate([-px, -py, 0]), pP_ply)

        p3 = render_scene(
            {
                "arm_a": {"type": "ply", "filename": pA_ply, "face_normals": True, "bsdf": mat_arm_A},
                "arm_b": {"type": "ply", "filename": pB_ply, "face_normals": True, "bsdf": mat_arm_B},
                "pin": {"type": "ply", "filename": pP_ply, "face_normals": True, "bsdf": mat_pin},
            },
            cam_origin=[-18, -175, 220], cam_target=[0, 0, 4.2], up=[0, 0, 1],
            key_pos=[-150, -160, 280], fill_pos=[180, 140, 200], floor_z=-0.05, fov=23.0,
        )

    im1 = add_label(p1, "1. TrussHook V6.2 Reinforced", "16.3 kg Yield (+65%) | 5.5 mm Defl | 0.00 mm3 Overlap")
    im2 = add_label(p2, "2. Compact 70x72x8.8 mm Ring", "20% Smaller Box | 2.40 mm Deep Undercut Barb Clasp")
    im3 = add_label(p3, "3. Counterbore-UP Print Plate", "14.3 cm3 (~15.6 g) | Needs Support + Interface Material")

    gap = 12
    W = im1.width * 3 + gap * 2
    H = im1.height
    canvas = Image.new("RGB", (W, H), (22, 25, 31))
    canvas.paste(im1, (0, 0))
    canvas.paste(im2, (im1.width + gap, 0))
    canvas.paste(im3, (im1.width * 2 + gap * 2, 0))

    out_path = os.path.join(REFS_DIR, "render_desk_hook_hero.png")
    canvas.save(out_path)
    print(f"Saved 3-panel hero render: {out_path} ({W}x{H})")


if __name__ == "__main__":
    main()
