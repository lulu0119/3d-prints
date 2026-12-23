#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for PLA Glue-Stick Spreader (`pla-glue-spreader`).
Renders a 3-panel hero image using Mitsuba 3 (metal_ad_rgb, low-distortion fov=22 deg):
  - Left:   3/4 Hero View of the 64 mm Glue Spreader
  - Center: Macro Closeup of the Dual-Mode Spreading Edge (0.48 mm lip + micro-bullnose + 11.3 deg ramp + R4 corner)
  - Right:  Side-by-Side Scale Comparison with the 32 mm Bed Scraper (`pla-bed-scraper`)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/pla-glue-spreader/src/render_spreader.py
"""

import os
import sys
import tempfile
import numpy as np
import trimesh
import manifold3d as m3d
import mitsuba as mi
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
REFS_DIR = os.path.join(PROJECT_DIR, "refs")
SCRAPER_STL = os.path.join(REPO_DIR, "projects", "pla-bed-scraper", "out", "pla_scraper_slim_long.stl")

sys.path.insert(0, SCRIPT_DIR)
import build_spreader as bs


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


def save_clean_ply(tm: trimesh.Trimesh, path: str):
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.visual = trimesh.visual.ColorVisuals()
    clean.export(path)


def render_scene(
    objs: dict,
    cam_origin,
    cam_target,
    up,
    key_pos,
    fill_pos,
    floor_z=0.0,
    fov=22.0,
    width=720,
    height=560,
    spp=128,
):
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
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.42, 0.44, 0.48]}},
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
            "to_world": mi.ScalarTransform4f().translate([0, 0, floor_z - 0.02])
            @ mi.ScalarTransform4f().scale([1800, 1800, 1]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.22, 0.24, 0.27]}},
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

    man = bs.build_glue_spreader()
    bb = man.bounding_box()
    man_c = man.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    tm_spreader = bs.manifold_to_trimesh(man_c)

    # Load sibling bed scraper for scale comparison
    tm_scraper = trimesh.load(SCRAPER_STL, force="mesh")
    # Center scraper XY and place Z=0
    sc_b = tm_scraper.bounds
    tm_scraper.apply_translation(
        [-0.5 * (sc_b[0, 0] + sc_b[1, 0]), -0.5 * (sc_b[0, 1] + sc_b[1, 1]), -sc_b[0, 2]]
    )

    mat_spreader = {
        "type": "roughplastic",
        "diffuse_reflectance": {"type": "rgb", "value": [0.22, 0.30, 0.40]},
        "int_ior": 1.46,
        "alpha": 0.24,
    }
    mat_scraper = {
        "type": "roughplastic",
        "diffuse_reflectance": {"type": "rgb", "value": [0.58, 0.60, 0.64]},
        "int_ior": 1.46,
        "alpha": 0.26,
    }

    with tempfile.TemporaryDirectory() as tmp:
        sp_ply = os.path.join(tmp, "spreader.ply")
        sc_ply = os.path.join(tmp, "scraper.ply")
        save_clean_ply(tm_spreader, sp_ply)
        save_clean_ply(tm_scraper, sc_ply)

        # Panel 1: 3/4 Hero View (full tool framed cleanly)
        p1_objs = {
            "spreader": {
                "type": "ply",
                "filename": sp_ply,
                "face_normals": True,
                "to_world": mi.ScalarTransform4f().rotate([0, 0, 1], -25.0),
                "bsdf": mat_spreader,
            }
        }
        img1 = render_scene(
            p1_objs,
            cam_origin=[-190, -250, 185],
            cam_target=[0, 0, 0],
            up=[0, 0, 1],
            key_pos=[-180, -140, 280],
            fill_pos=[210, 160, 180],
            fov=22.0,
        )

        # Panel 2: Macro Closeup of Dual-Mode Spreading Edge (front blade sits at X = -63 mm)
        p2_objs = {
            "spreader": {
                "type": "ply",
                "filename": sp_ply,
                "face_normals": True,
                "bsdf": mat_spreader,
            }
        }
        img2 = render_scene(
            p2_objs,
            cam_origin=[-148, -92, 46],
            cam_target=[-50, 6, 1.2],
            up=[0, 0, 1],
            key_pos=[-110, -150, 140],
            fill_pos=[90, 140, 120],
            fov=20.0,
        )

        # Panel 3: Side-by-Side Family Comparison (64 mm Spreader vs 32 mm Bed Scraper)
        p3_objs = {
            "spreader": {
                "type": "ply",
                "filename": sp_ply,
                "face_normals": True,
                "to_world": mi.ScalarTransform4f().translate([0, -24, 0]),
                "bsdf": mat_spreader,
            },
            "scraper": {
                "type": "ply",
                "filename": sc_ply,
                "face_normals": True,
                "to_world": mi.ScalarTransform4f().translate([0, 32, 0]),
                "bsdf": mat_scraper,
            },
        }
        img3 = render_scene(
            p3_objs,
            cam_origin=[-105, -285, 325],
            cam_target=[0, 0, 0],
            up=[0, 0, 1],
            key_pos=[-290, -80, 440],
            fill_pos=[260, 200, 320],
            fov=23.0,
        )

    vol_cm3 = abs(tm_spreader.volume) / 1000.0
    m_100 = vol_cm3 * 1.24
    im1 = add_label(
        img1,
        "1. 64 mm PLA Glue Spreader",
        f"126 x 64 x 2.8 mm | ~{m_100:.1f} g Solid | Flat Bed Zero Support",
    )
    im2 = add_label(
        img2,
        "2. Dual-Mode Leveling Edge",
        "0.48 mm Z=0 Squeegee Lip | Micro-Bullnose | 11.3 deg Ramp | R4 Corners",
    )
    im3 = add_label(
        img3,
        "3. Companion to 32 mm Bed Scraper",
        "2x Spreading Width (4 Passes on X2D) | Same Skeleton Handle Family",
    )

    sep = 8
    total_w = im1.width + im2.width + im3.width + 2 * sep
    canvas = Image.new("RGB", (total_w, im1.height), (16, 18, 22))
    canvas.paste(im1, (0, 0))
    canvas.paste(im2, (im1.width + sep, 0))
    canvas.paste(im3, (im1.width + im2.width + 2 * sep, 0))

    out_path = os.path.join(REFS_DIR, "render_spreader_hero.png")
    canvas.save(out_path)
    print(f"Saved hero render: {out_path} ({canvas.size[0]}x{canvas.size[1]})")


if __name__ == "__main__":
    main()
