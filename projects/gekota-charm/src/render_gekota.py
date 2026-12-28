#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for Pixel-Matched Round 3-Color Gekota (呱太) Charm.
Renders:
  1. refs/gekota_hero_sheet.png   (4-panel: Front Hero, Front-3/4, Rear-3/4, Flat-Lying Print Plate)
  2. refs/gekota_compare_ref.png  (Side-by-side direct visual verification against anime reference!)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with scipy --with scikit-image --with pillow python projects/gekota-charm/src/render_gekota.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import time

import manifold3d as m3
import mitsuba as mi
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

sys.path.insert(0, SCRIPT_DIR)
import build_gekota as bg


def select_variant() -> str:
    for v in ("metal_ad_rgb", "scalar_rgb"):
        if v in mi.variants():
            try:
                mi.set_variant(v)
                _ = mi.Float(1.0)
                print(f"[Mitsuba {mi.__version__}] Active backend: {v}")
                return v
            except Exception:
                pass
    mi.set_variant("scalar_rgb")
    return "scalar_rgb"


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.06) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def srgb_to_linear(rgb: tuple[float, float, float]) -> list[float]:
    return [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in rgb]


def make_pla_bsdf(srgb_rgb: tuple[float, float, float], alpha: float = 0.24) -> dict:
    return {
        "type": "roughplastic",
        "int_ior": 1.46,
        "ext_ior": 1.0,
        "distribution": "ggx",
        "alpha": alpha,
        "diffuse_reflectance": {"type": "rgb", "value": srgb_to_linear(srgb_rgb)},
        "nonlinear": True,
    }


def save_ply(man: m3.Manifold, path: str) -> None:
    tm = bg.manifold_to_trimesh(man)
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.visual = trimesh.visual.ColorVisuals()
    clean.export(path)


def render_panel(
    mesh_specs: list[tuple[str, dict]],
    cam_origin: list[float],
    cam_target: list[float],
    fov: float = 23.0,
    width: int = 760,
    height: int = 680,
    spp: int = 112,
    floor_z: float = 0.0,
    dark_plate: bool = False,
) -> Image.Image:
    env_val = [0.42, 0.44, 0.47] if dark_plate else [0.64, 0.67, 0.71]
    floor_val = [0.06, 0.065, 0.072] if dark_plate else [0.77, 0.79, 0.82]
    floor_alpha = 0.42 if dark_plate else 0.55

    scene: dict = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 8},
        "sensor": {
            "type": "perspective",
            "fov": fov,
            "to_world": mi.ScalarTransform4f().look_at(origin=cam_origin, target=cam_target, up=[0, 0, 1]),
            "film": {"type": "hdrfilm", "width": width, "height": height, "rfilter": {"type": "gaussian"}},
            "sampler": {"type": "independent", "sample_count": spp},
        },
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": env_val}},
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(
                origin=[-95.0, -135.0, 165.0], target=cam_target, up=[0, 0, 1]
            ) @ mi.ScalarTransform4f().scale([105.0, 105.0, 1.0]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.0, 2.95, 2.85]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(
                origin=[120.0, -90.0, 95.0], target=cam_target, up=[0, 0, 1]
            ) @ mi.ScalarTransform4f().scale([110.0, 110.0, 1.0]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.50, 1.60, 1.78]}},
        },
        "rim_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(
                origin=[40.0, 150.0, 130.0], target=cam_target, up=[0, 0, 1]
            ) @ mi.ScalarTransform4f().scale([100.0, 100.0, 1.0]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [2.2, 2.25, 2.35]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0.0, 0.0, floor_z])
            @ mi.ScalarTransform4f().scale([500.0, 500.0, 1.0]),
            "bsdf": {
                "type": "roughplastic",
                "int_ior": 1.46,
                "alpha": floor_alpha,
                "diffuse_reflectance": {"type": "rgb", "value": floor_val},
                "nonlinear": True,
            },
        },
    }

    for idx, (ply_path, bsdf) in enumerate(mesh_specs):
        scene[f"mesh_{idx}"] = {"type": "ply", "filename": ply_path, "bsdf": bsdf}

    mi_scene = mi.load_dict(scene)
    img_lin = np.array(mi.render(mi_scene, spp=spp))
    return Image.fromarray(aces_tonemap(img_lin, exposure=1.06))


def load_font(size: int):
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def add_caption(img: Image.Image, text: str) -> Image.Image:
    out = img.copy()
    draw = ImageDraw.Draw(out)
    font = load_font(20)
    pad_x, pad_y = 14, 9
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rounded_rectangle(
        [16, out.height - th - 2 * pad_y - 16, 16 + tw + 2 * pad_x, out.height - 16],
        radius=8,
        fill=(22, 26, 32),
    )
    draw.text((16 + pad_x, out.height - th - pad_y - 18), text, fill=(242, 245, 248), font=font)
    return out


def render_all() -> None:
    t0 = time.time()
    select_variant()
    os.makedirs(REFS_DIR, exist_ok=True)

    data = bg.build_all(export_files=False)
    upright_parts = data["upright_parts"]
    flat_parts = data["flat_parts"]

    mat_map = {
        "01_Body_Green":       make_pla_bsdf(bg.COLORS["01_Body_Green"][1], alpha=0.22),
        "02_Eyes_Mouth_Black": make_pla_bsdf(bg.COLORS["02_Eyes_Mouth_Black"][1], alpha=0.12),
        "03_Highlight_White":  make_pla_bsdf(bg.COLORS["03_Highlight_White"][1], alpha=0.10),
    }

    with tempfile.TemporaryDirectory() as tmp:
        up_specs = []
        for k, man in upright_parts.items():
            p = os.path.join(tmp, f"up_{k}.ply")
            save_ply(man, p)
            up_specs.append((p, mat_map[k]))

        flat_specs = []
        for k, man in flat_parts.items():
            p = os.path.join(tmp, f"flat_{k}.ply")
            save_ply(man, p)
            flat_specs.append((p, mat_map[k]))

        print("Rendering 4-panel hero sheet...")
        p_front_raw = render_panel(
            up_specs, cam_origin=[0.0, -152.0, 26.0], cam_target=[0.0, 0.0, 21.5], fov=23.0, spp=112
        )
        p_front = add_caption(p_front_raw, "1. Front Hero (Round 1:1 Anime Gekota, 3-Color AMS)")
        p_34 = add_caption(
            render_panel(up_specs, cam_origin=[-92.0, -120.0, 46.0], cam_target=[0.0, -0.5, 21.5], fov=23.5, spp=112),
            "2. Front-3/4 View (Plump Round Head, Egg Body, Pure Round Ring)",
        )
        p_rear = add_caption(
            render_panel(up_specs, cam_origin=[102.0, 98.0, 50.0], cam_target=[0.0, 0.0, 21.5], fov=23.5, spp=112),
            "3. Rear-3/4 View (Seamless 1-Piece Smooth Back)",
        )
        p_plate = add_caption(
            render_panel(
                flat_specs,
                cam_origin=[-42.0, -82.0, 108.0],
                cam_target=[0.0, 0.0, 10.0],
                fov=26.0,
                spp=112,
                floor_z=0.0,
                dark_plate=True,
            ),
            "4. Flat-Lying 1-Piece Print Orientation (Face Up + Support for PLA)",
        )

        w, h = p_front.size
        gap = 12
        sheet = Image.new("RGB", (2 * w + gap, 2 * h + gap), (28, 31, 36))
        sheet.paste(p_front, (0, 0))
        sheet.paste(p_34, (w + gap, 0))
        sheet.paste(p_rear, (0, h + gap))
        sheet.paste(p_plate, (w + gap, h + gap))
        hero_path = os.path.join(REFS_DIR, "gekota_hero_sheet.png")
        sheet.save(hero_path)
        print(f"Saved: {hero_path}")

        # Side-by-side verification against IMG_8763.jpg reference!
        ref_img_path = "/Users/lulu/.t3/userdata/providers/antigravity/ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32/antigravity-acp/brain/538d33b3-174f-4c67-8c67-c7cfbb301e7a/.user_uploaded/uploaded_media_1798452492133.jpg"
        if os.path.exists(ref_img_path):
            ref = Image.open(ref_img_path).convert("RGB")
            rw, rh = ref.size
            ref_crop = ref.crop((int(rw * 0.25), int(rh * 0.29), int(rw * 0.75), int(rh * 0.83)))
            ref_resized = ref_crop.resize((h, h), Image.Resampling.LANCZOS)
            off = (w - h) // 2
            ren_sq = p_front_raw.crop((off, 0, off + h, h))
            cmp = Image.new("RGB", (2 * h + gap, h), (28, 31, 36))
            cmp.paste(add_caption(ref_resized, "Reference (IMG_8763)"), (0, 0))
            cmp.paste(add_caption(ren_sq, "Our 3D Model (Front)"), (h + gap, 0))
            cmp.save("/tmp/gekota_compare_ref.png")
            print("Saved comparison: /tmp/gekota_compare_ref.png")

    print(f"All renders completed in {time.time() - t0:.2f}s!")


if __name__ == "__main__":
    render_all()
