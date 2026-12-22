#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for the Ultra-Lightweight SKADIS Tissue Box.
Renders a crisp 2-panel hero image:
  - Left:  Front-Top 3/4 view (minimalist white front, soft R7 corners, side arch window, bottom pull-slot)
  - Right: Rear 3/4 view (2x blue universal hooks seated in blind-pocket pods + back lightening arches + bottom feet)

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


def make_scene(box_ply, hooks_ply, cam_origin, cam_target, key_pos, fill_pos, width=900, height=680, spp=64):
    return {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 8},
        "sensor": {
            "type": "perspective",
            "fov": 32.0,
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
            @ mi.ScalarTransform4f().scale([260, 260, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.0, 2.95, 2.85]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=fill_pos, target=cam_target, up=[0, 0, 1])
            @ mi.ScalarTransform4f().scale([240, 240, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.5, 1.65, 1.85]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0, 60, -0.05]) @ mi.ScalarTransform4f().scale([1800, 1800, 1]),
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
        "skadis_hooks": {
            "type": "ply",
            "filename": hooks_ply,
            "face_normals": True,
            "bsdf": {
                "type": "roughplastic",
                "diffuse_reflectance": {"type": "rgb", "value": [0.12, 0.26, 0.48]},
                "alpha": 0.22,
            },
        },
    }


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    select_variant()

    box = tb.build_tissue_box()
    hooks = tb.verify_dual_hooks(box)

    with tempfile.TemporaryDirectory() as tmp:
        box_ply = os.path.join(tmp, "box.ply")
        hooks_ply = os.path.join(tmp, "hooks.ply")
        manifold_to_clean_ply(box, box_ply)
        manifold_to_clean_ply(hooks, hooks_ply)

        target = [0.0, 60.0, 26.0]

        # Left panel: Front-Top 3/4 view (high angle matching reference so slim 138x16mm bottom slot & hooks are clearly visible!)
        sc_front = make_scene(
            box_ply, hooks_ply,
            cam_origin=[210.0, 265.0, 385.0],
            cam_target=[0.0, 56.0, 18.0],
            key_pos=[320.0, 360.0, 420.0],
            fill_pos=[-340.0, 220.0, 240.0],
            spp=64,
        )
        img_front = aces_tonemap(np.array(mi.render(mi.load_dict(sc_front))), exposure=1.05)

        # Right panel: Rear 3/4 view (shows dual blue universal hooks seated in blind-pocket pods + back arches + feet)
        sc_rear = make_scene(
            box_ply, hooks_ply,
            cam_origin=[-255.0, -245.0, 175.0],
            cam_target=[0.0, 48.0, 25.0],
            key_pos=[-320.0, -260.0, 380.0],
            fill_pos=[320.0, -180.0, 220.0],
            spp=64,
        )
        img_rear = aces_tonemap(np.array(mi.render(mi.load_dict(sc_rear))), exposure=1.05)

    # Combine side by side with subtle divider
    h, w, _ = img_front.shape
    gap = 6
    canvas = Image.new("RGB", (w * 2 + gap, h), (28, 30, 34))
    canvas.paste(Image.fromarray(img_front), (0, 0))
    canvas.paste(Image.fromarray(img_rear), (w + gap, 0))

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    except Exception:
        font = ImageFont.load_default()
    m_est = abs(hk.manifold_to_trimesh(box).volume) / 1000.0 * 1.24 * 0.98
    draw.text((22, 18), f"Front-Top 3/4  |  Flush-Back Minimalist (Exposed Hooks Inside, ~{m_est:.0f}g PLA)", fill=(235, 238, 242), font=font)
    draw.text((w + gap + 22, 18), "Rear 3/4  |  100% Flush Flat Back Wall (NO Standoff Feet, 2x Hook Slots)", fill=(235, 238, 242), font=font)

    out_png = os.path.join(REFS_DIR, "render_tissue_box_hero.png")
    canvas.save(out_png)
    print(f"Saved {out_png} ({canvas.size[0]}x{canvas.size[1]})")


if __name__ == "__main__":
    main()
