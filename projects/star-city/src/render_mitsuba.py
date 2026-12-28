#!/usr/bin/env python3
"""
Mitsuba 3 Physical Path-Tracing Renderer for the Final 2-Layer "STAR CITY" Lamp
(5V 5mm 0.5m Warm-White COB LED Strip on Banked S-Track inside Layer 1).

Loads the 3 final printable parts in exact assembled coordinates:
  - 01_base_housing.stl    (Z = 0.0 .. 31.5 mm)
  - 02_city_top.stl        (Z = 12.0 .. 40.0 mm)
  - 03_vertical_rocket.stl (Z = 12.0 .. 46.5 mm)
  + Exact 500 mm 3D banked S-shaped COB LED ribbon emitter mesh

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/star-city/src/render_mitsuba.py
"""

import os
import sys
import time
import numpy as np
import trimesh
import mitsuba as mi
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_star_city as bsc

Z_CITY_BOT = bsc.Z_CITY_BOT
LED_RADIANCE = [960.0, 425.0, 82.0]  # 2700K warm-white 5V COB LED strip


def select_variant():
    for v in ("metal_ad_rgb", "llvm_ad_rgb", "scalar_rgb"):
        if v in mi.variants():
            try:
                mi.set_variant(v)
                _ = mi.Float(1.0)
                print(f"[Mitsuba {mi.__version__}] Active backend: {v}")
                return v
            except Exception as e:
                print(f"[Mitsuba] Backend {v} unavailable ({e}), trying next...")
    mi.set_variant("scalar_rgb")
    return "scalar_rgb"


def stl_to_ply(stl_path: str, ply_path: str, z_shift: float = 0.0):
    tm = trimesh.load(stl_path)
    if abs(z_shift) > 1e-6:
        tm.apply_translation([0.0, 0.0, z_shift])
    tm.export(ply_path)
    return ply_path


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.0) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def build_scene(
    base_ply, city_ply, rocket_ply, cob_emit_ply, cob_body_ply,
    cam_origin, cam_target, cam_up, fov, width, height, spp,
    include_city=True, include_rocket=True, open_base_mode=False
):
    charcoal_pla = {
        "type": "roughplastic",
        "int_ior": 1.46,
        "ext_ior": 1.0,
        "distribution": "ggx",
        "alpha": 0.36,
        "diffuse_reflectance": {"type": "rgb", "value": [0.095, 0.105, 0.118]},
        "nonlinear": True,
    }
    rocket_pla = {
        "type": "roughplastic",
        "int_ior": 1.46,
        "ext_ior": 1.0,
        "distribution": "ggx",
        "alpha": 0.32,
        "diffuse_reflectance": {"type": "rgb", "value": [0.16, 0.165, 0.18]},
        "nonlinear": True,
    }
    cob_fpc = {
        "type": "roughplastic",
        "int_ior": 1.46,
        "ext_ior": 1.0,
        "distribution": "ggx",
        "alpha": 0.25,
        "diffuse_reflectance": {"type": "rgb", "value": [0.85, 0.85, 0.82]},
        "nonlinear": True,
    }

    env_val = [0.22, 0.26, 0.32] if open_base_mode else [0.068, 0.088, 0.112]
    key_val = [4.2, 4.6, 5.2] if open_base_mode else [1.4, 1.7, 2.1]
    cob_rad = [6.5, 3.8, 0.85] if open_base_mode else LED_RADIANCE

    scene = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 18, "rr_depth": 8, "hide_emitters": False},
        "sensor": {
            "type": "perspective",
            "fov": fov,
            "near_clip": 1.0,
            "far_clip": 2000.0,
            "to_world": mi.ScalarTransform4f().look_at(origin=cam_origin, target=cam_target, up=cam_up),
            "sampler": {"type": "independent", "sample_count": spp},
            "film": {"type": "hdrfilm", "width": width, "height": height, "rfilter": {"type": "gaussian"}, "sample_border": True},
        },
        "env_fill": {"type": "constant", "radiance": {"type": "rgb", "value": env_val}},
        "studio_key": {
            "type": "rectangle",
            "to_world": (
                mi.ScalarTransform4f()
                .look_at(origin=[-200.0, 170.0, 290.0], target=[0.0, 0.0, 24.0], up=[0.0, 0.0, 1.0])
                .scale([130.0, 130.0, 1.0])
            ),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": key_val}},
        },
        "desk": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0.0, 0.0, -0.05]).scale([650.0, 650.0, 1.0]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.022, 0.026, 0.032]}},
        },
        "layer1_housing": {"type": "ply", "filename": base_ply, "face_normals": True, "bsdf": charcoal_pla},
        "cob_strip_body": {"type": "ply", "filename": cob_body_ply, "face_normals": True, "bsdf": cob_fpc},
        "cob_strip_emitter": {
            "type": "ply",
            "filename": cob_emit_ply,
            "face_normals": True,
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": cob_rad}},
        },
    }
    if include_city:
        scene["layer2_city"] = {"type": "ply", "filename": city_ply, "face_normals": True, "bsdf": charcoal_pla}
    if include_rocket:
        scene["part3_rocket"] = {"type": "ply", "filename": rocket_ply, "face_normals": True, "bsdf": rocket_pla}
    return scene


def main():
    backend = select_variant()
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(base_dir, "out")
    refs_dir = os.path.join(base_dir, "refs")
    os.makedirs(refs_dir, exist_ok=True)

    base_ply = stl_to_ply(os.path.join(out_dir, "01_base_housing.stl"),    os.path.join(out_dir, "_tmp_01.ply"), z_shift=0.0)
    city_ply = stl_to_ply(os.path.join(out_dir, "02_city_top.stl"),        os.path.join(out_dir, "_tmp_02.ply"), z_shift=Z_CITY_BOT)
    rock_ply = stl_to_ply(os.path.join(out_dir, "03_vertical_rocket.stl"), os.path.join(out_dir, "_tmp_03.ply"), z_shift=Z_CITY_BOT)

    cob_emit_ply = os.path.join(out_dir, "_tmp_cob_emit.ply")
    cob_body_ply = os.path.join(out_dir, "_tmp_cob_body.ply")
    bsc.build_cob_strip_mesh(emitting_only=True).export(cob_emit_ply)
    bsc.build_cob_strip_mesh(emitting_only=False).export(cob_body_ply)

    is_gpu = backend.startswith("metal")
    spp_std = 512 if is_gpu else 64
    spp_hi = 768 if is_gpu else 64

    views = [
        ("render_base_track.png", [-110.0, -210.0, 230.0], [0.0, 4.0, 8.0],  [0.0, 0.0, 1.0], 39.0, 1120, 740, 256 if is_gpu else 48, 1.15, False, False, True),
        ("render_top.png",        [0.0, -6.0, 402.0],      [0.0, 0.0, 20.0], [0.0, 1.0, 0.0], 38.0, 960,  960, spp_std, 1.45, True, False, False),
        ("render_hero45.png",     [-135.0, -245.0, 207.0], [0.0, 2.0, 26.0], [0.0, 0.0, 1.0], 40.0, 1120, 740, spp_std, 1.45, True, True,  False),
        ("render_closeup.png",    [-24.0, -104.0, 72.0],   [4.0, 2.0, 29.0], [0.0, 0.0, 1.0], 40.0, 1120, 740, spp_hi,  1.40, True, True,  False),
    ]
    for fname, orig, tgt, up, fov, w, h, spp, exp, inc_city, inc_rock, open_mode in views:
        t0 = time.time()
        scene = mi.load_dict(build_scene(
            base_ply, city_ply, rock_ply, cob_emit_ply, cob_body_ply,
            orig, tgt, up, fov, w, h, spp,
            include_city=inc_city, include_rocket=inc_rock, open_base_mode=open_mode,
        ))
        arr = np.array(mi.render(scene), dtype=np.float32)
        arr = np.maximum(np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0), 0.0)
        p_hi = float(np.percentile(arr, 99.92))
        if p_hi > 1e-4:
            arr = np.minimum(arr, p_hi * 4.5)
        out_png = os.path.join(refs_dir, fname)
        Image.fromarray(aces_tonemap(arr, exposure=exp)).save(out_png)
        print(f"  [OK] {fname:22s} -> {out_png} ({w}x{h}, {time.time() - t0:.1f}s)")

    for p in (base_ply, city_ply, rock_ply, cob_emit_ply, cob_body_ply):
        if os.path.exists(p):
            os.remove(p)


if __name__ == "__main__":
    main()
