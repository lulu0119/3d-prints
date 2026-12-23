#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for the 1-Piece Integrated-Hook SKADIS Tissue Box (140 x 100 x 60 mm).
Renders a crisp 3-panel hero image with low-distortion studio optics (fov=22 deg):
  - Left:   Front-Top 3/4 view (clean unobstructed 140x100x60 cavity + slim 114x16mm bottom pull-slot)
  - Center: Rear 3/4 view (flat flush back wall + 2x integrated SKADIS double-slot snap-lock hooks)
  - Right:  Side Profile view (verifies strictly 90-deg straight vertical walls & integrated hook contour)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/skadis-tissue-box/src/render_tissue_box.py
"""

import os
import sys
import tempfile
import numpy as np
import trimesh
import mitsuba as mi
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

sys.path.insert(0, SCRIPT_DIR)
import build_tissue_box as tb
sys.path.insert(0, os.path.join(REPO_DIR, "projects", "skadis-universal-hook", "src"))
import build_skadis_hook as hk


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


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.0) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def manifold_to_clean_ply(man, path: str):
    tm = hk.manifold_to_trimesh(man)
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.visual = trimesh.visual.ColorVisuals()
    clean.export(path)


def make_scene(box_ply, cam_origin, cam_target, key_pos, fill_pos, fov=22.0, width=760, height=620, spp=64):
    return {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 8},
        "sensor": {
            "type": "perspective",
            "fov": fov,
            "to_world": mi.ScalarTransform4f().look_at(
                origin=cam_origin, target=cam_target, up=[0, 0, 1]
            ),
            "film": {"type": "hdrfilm", "width": width, "height": height, "rfilter": {"type": "gaussian"}},
            "sampler": {"type": "independent", "sample_count": spp},
        },
        "env": {
            "type": "constant",
            "radiance": {"type": "rgb", "value": [0.34, 0.36, 0.39]},
        },
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=key_pos, target=cam_target, up=[0, 0, 1])
            @ mi.ScalarTransform4f().scale([280, 280, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.0, 2.95, 2.85]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=fill_pos, target=cam_target, up=[0, 0, 1])
            @ mi.ScalarTransform4f().scale([260, 260, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.5, 1.65, 1.85]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0, 50, -0.05]) @ mi.ScalarTransform4f().scale([2200, 2200, 1]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.16, 0.17, 0.19]}},
        },
        "tissue_box": {
            "type": "ply",
            "filename": box_ply,
            "face_normals": True,
            "bsdf": {
                "type": "roughplastic",
                "diffuse_reflectance": {"type": "rgb", "value": [0.84, 0.85, 0.87]},
                "alpha": 0.24,
            },
        },
    }


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    select_variant()

    box = tb.build_tissue_box()
    tb.verify_geometry(box)

    with tempfile.TemporaryDirectory() as tmp:
        box_ply = os.path.join(tmp, "box.ply")
        manifold_to_clean_ply(box, box_ply)

        # Panel 1: Front-Top 3/4 view (shows clean unobstructed 140x100x60 cavity + bottom pull-slot)
        sc_front = make_scene(
            box_ply,
            cam_origin=[260.0, 330.0, 465.0],
            cam_target=[0.0, 52.0, 16.0],
            key_pos=[340.0, 380.0, 460.0],
            fill_pos=[-360.0, 240.0, 260.0],
            fov=22.0,
            spp=64,
        )
        img_front = aces_tonemap(np.array(mi.render(mi.load_dict(sc_front))), exposure=1.05)

        # Panel 2: Rear 3/4 view (shows flat vertical back wall + 2x integrated SKADIS double-slot hooks)
        sc_rear = make_scene(
            box_ply,
            cam_origin=[-310.0, -320.0, 170.0],
            cam_target=[0.0, 44.0, 28.0],
            key_pos=[-340.0, -280.0, 380.0],
            fill_pos=[340.0, -200.0, 220.0],
            fov=22.0,
            spp=64,
        )
        img_rear = aces_tonemap(np.array(mi.render(mi.load_dict(sc_rear))), exposure=1.05)

        # Panel 3: Clean Side-Elevation view (strictly 90-deg straight vertical bucket + exact hook contour!)
        sc_side = make_scene(
            box_ply,
            cam_origin=[-520.0, 46.0, 46.0],
            cam_target=[0.0, 46.0, 28.0],
            key_pos=[-360.0, 260.0, 360.0],
            fill_pos=[-360.0, -260.0, 220.0],
            fov=20.0,
            spp=64,
        )
        img_side = aces_tonemap(np.array(mi.render(mi.load_dict(sc_side))), exposure=1.05)

    # Combine 3 panels side by side with subtle dividers
    h, w, _ = img_front.shape
    gap = 6
    canvas = Image.new("RGB", (w * 3 + gap * 2, h), (28, 30, 34))
    canvas.paste(Image.fromarray(img_front), (0, 0))
    canvas.paste(Image.fromarray(img_rear), (w + gap, 0))
    canvas.paste(Image.fromarray(img_side), (w * 2 + gap * 2, 0))

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
    except Exception:
        font = ImageFont.load_default()
    m_est = abs(hk.manifold_to_trimesh(box).volume) / 1000.0 * 1.24 * 0.98
    draw.text((18, 16), f"Front-Top 3/4 | 140x100x60 Clear Inner (~{m_est:.0f}g PLA)", fill=(235, 238, 242), font=font)
    draw.text((w + gap + 18, 16), "Rear 3/4 | Integrated Dual SKADIS Hooks (80mm Pitch)", fill=(235, 238, 242), font=font)
    draw.text((w * 2 + gap * 2 + 18, 16), "Side Profile | 90-Deg Vertical Walls & Hook Contour", fill=(235, 238, 242), font=font)

    out_png = os.path.join(REFS_DIR, "render_tissue_box_hero.png")
    canvas.save(out_png)
    print(f"Saved {out_png} ({canvas.size[0]}x{canvas.size[1]})")


if __name__ == "__main__":
    main()
