#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for the Extended 136x92 mm 1-Piece Hook-Bracket SKADIS Fan Mount.
Renders a crisp 3-panel hero image with low-distortion studio optics (fov = 24 deg):
  - Left   : Assembled Front-Top 3/4 on IKEA SKADIS Pegboard (+ virtual Ø143.45 mm Cuktech fan base)
  - Center : Low Underside 3/4 view (shows full-reach 136x92 mm 1-piece Hook+Triangle reaching front rim!)
  - Right  : Exploded View (shows 100% drop-in compatibility with existing 6 mm tray's 4 through-holes!)

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/skadis-cuktech-fan-mount/src/render_fan_mount.py
"""

import os
import sys
import tempfile
import numpy as np
import manifold3d as m3d
import trimesh
import mitsuba as mi
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
REFS_DIR = os.path.join(PROJECT_DIR, "refs")

sys.path.insert(0, SCRIPT_DIR)
import build_fan_mount as fm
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


def aces_tonemap(img_lin: np.ndarray, exposure: float = 1.05) -> np.ndarray:
    x = np.maximum(np.nan_to_num(img_lin, nan=0.0, posinf=0.0, neginf=0.0) * exposure, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * (y ** (1.0 / 2.4)) - 0.055)
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def manifold_to_clean_ply(man: m3d.Manifold, path: str):
    tm = hk.manifold_to_trimesh(man)
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.visual = trimesh.visual.ColorVisuals()
    clean.export(path)


def build_virtual_skadis_board() -> m3d.Manifold:
    board = m3d.Manifold.cube([220.0, 5.0, 215.0]).translate([-110.0, -5.0, -145.0])
    r = 2.5
    c_top = m3d.CrossSection.circle(r, 16).translate([0.0, +5.0])
    c_bot = m3d.CrossSection.circle(r, 16).translate([0.0, -5.0])
    slot_cs = (c_top + c_bot).hull()
    slot_base = m3d.Manifold.extrude(slot_cs, 7.0).translate([0.0, 0.0, -1.0]).rotate([90.0, 0.0, 0.0])

    slots = []
    z_ref = 0.85
    for row in range(-5, 3):
        zc = z_ref + row * 20.0
        if row % 2 == 0:
            xs = [-80.0, -40.0, 0.0, 40.0, 80.0]
        else:
            xs = [-100.0, -60.0, -20.0, 20.0, 60.0, 100.0]
        for xc in xs:
            if -132.0 < zc < 58.0:
                slots.append(slot_base.translate([xc, 0.0, zc]))
    slot_u = slots[0]
    for s in slots[1:]:
        slot_u = slot_u + s
    return board - slot_u


def render_scene(objs: dict, cam_origin, cam_target, key_pos, fill_pos, fov=24.0, width=780, height=640, spp=128):
    sc = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 8},
        "sensor": {
            "type": "perspective",
            "fov": fov,
            "to_world": mi.ScalarTransform4f().look_at(origin=cam_origin, target=cam_target, up=[0, 0, 1]),
            "film": {"type": "hdrfilm", "width": width, "height": height, "rfilter": {"type": "gaussian"}},
            "sampler": {"type": "independent", "sample_count": spp},
        },
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.34, 0.36, 0.40]}},
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=key_pos, target=cam_target, up=[0, 0, 1])
            @ mi.ScalarTransform4f().scale([320, 320, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.0, 2.95, 2.85]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=fill_pos, target=cam_target, up=[0, 0, 1])
            @ mi.ScalarTransform4f().scale([280, 280, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.5, 1.65, 1.85]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0, 60, -195.0]) @ mi.ScalarTransform4f().scale([2600, 2600, 1]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.16, 0.17, 0.19]}},
        },
    }
    sc.update(objs)
    return aces_tonemap(np.array(mi.render(mi.load_dict(sc))), exposure=1.05)


def main():
    os.makedirs(REFS_DIR, exist_ok=True)
    select_variant()

    tray = fm.build_fan_tray()
    bracket_0, _ = fm.build_single_hook_bracket()
    brackets = bracket_0.translate([fm.BRACKET_XS[0], 0.0, 0.0]) + bracket_0.translate([fm.BRACKET_XS[1], 0.0, 0.0])
    fan = fm.build_virtual_fan_base()
    board = build_virtual_skadis_board()

    tray_exp = tray.translate([0.0, 0.0, 26.0])

    with tempfile.TemporaryDirectory() as tmp:
        paths = {}
        for k, man in [
            ("tray", tray),
            ("brackets", brackets),
            ("fan", fan),
            ("board", board),
            ("tray_exp", tray_exp),
        ]:
            p = os.path.join(tmp, f"{k}.ply")
            manifold_to_clean_ply(man, p)
            paths[k] = p

        mat_tray = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.88, 0.89, 0.91]}, "alpha": 0.24}
        mat_brk = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.24, 0.39, 0.58]}, "alpha": 0.24}
        mat_fan = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.62, 0.66, 0.70]}, "alpha": 0.30}
        mat_board = {"type": "roughplastic", "diffuse_reflectance": {"type": "rgb", "value": [0.76, 0.69, 0.58]}, "alpha": 0.45}

        # Panel 1: Assembled on SKADIS Pegboard + Virtual Ø143.45 mm Fan
        objs_p1 = {
            "board": {"type": "ply", "filename": paths["board"], "face_normals": True, "bsdf": mat_board},
            "tray": {"type": "ply", "filename": paths["tray"], "face_normals": True, "bsdf": mat_tray},
            "brackets": {"type": "ply", "filename": paths["brackets"], "face_normals": True, "bsdf": mat_brk},
            "fan": {"type": "ply", "filename": paths["fan"], "face_normals": True, "bsdf": mat_fan},
        }
        img_1 = render_scene(
            objs_p1,
            cam_origin=[345.0, 425.0, 210.0],
            cam_target=[0.0, 64.0, -4.0],
            key_pos=[400.0, 460.0, 480.0],
            fill_pos=[-420.0, 260.0, 220.0],
        )

        # Panel 2: Low Underside 3/4 showing full-reach 136x92 mm brackets supporting right to front rim!
        objs_p2 = {
            "board": {"type": "ply", "filename": paths["board"], "face_normals": True, "bsdf": mat_board},
            "tray": {"type": "ply", "filename": paths["tray"], "face_normals": True, "bsdf": mat_tray},
            "brackets": {"type": "ply", "filename": paths["brackets"], "face_normals": True, "bsdf": mat_brk},
        }
        img_2 = render_scene(
            objs_p2,
            cam_origin=[340.0, 420.0, -110.0],
            cam_target=[0.0, 74.0, -16.0],
            key_pos=[380.0, 420.0, -20.0],
            fill_pos=[-360.0, 280.0, -180.0],
            fov=24.5,
        )

        # Panel 3: Exploded View showing low-profile 48mm sharp-angle cradle + front hooks + existing 4 pegs!
        objs_p3 = {
            "tray": {"type": "ply", "filename": paths["tray_exp"], "face_normals": True, "bsdf": mat_tray},
            "brackets": {"type": "ply", "filename": paths["brackets"], "face_normals": True, "bsdf": mat_brk},
        }
        img_3 = render_scene(
            objs_p3,
            cam_origin=[-395.0, 325.0, 145.0],
            cam_target=[0.0, 72.0, -4.0],
            key_pos=[-360.0, 420.0, 380.0],
            fill_pos=[380.0, 220.0, 200.0],
            fov=25.0,
        )

    h, w, _ = img_1.shape
    gap = 6
    bar_h = 44
    canvas = Image.new("RGB", (w * 3 + gap * 2, h + bar_h), (24, 27, 32))
    canvas.paste(Image.fromarray(img_1), (0, bar_h))
    canvas.paste(Image.fromarray(img_2), (w + gap, bar_h))
    canvas.paste(Image.fromarray(img_3), (w * 2 + gap * 2, bar_h))

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
    except Exception:
        font = ImageFont.load_default()
    draw.text((18, 11), "Assembled on SKADIS  |  Full Cradle + Front Rim Hooks", fill=(238, 241, 246), font=font)
    draw.text((w + gap + 18, 11), "Underside 3/4  |  Low-Profile 48mm Sharp-Angle Wing", fill=(238, 241, 246), font=font)
    draw.text((w * 2 + gap * 2 + 18, 11), "Drop-In Compatible  |  Front Hooks + Same 4 Pegs", fill=(238, 241, 246), font=font)

    out_png = os.path.join(REFS_DIR, "render_fan_mount_hero.png")
    canvas.save(out_png)
    print(f"Saved {out_png} ({canvas.size[0]}x{canvas.size[1]})")


if __name__ == "__main__":
    main()
