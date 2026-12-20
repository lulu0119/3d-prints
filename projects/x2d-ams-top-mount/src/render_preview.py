#!/usr/bin/env python3
"""
Studio Path-Tracing Renderer for the X2D Aero-Arch AMS 2 Pro + AMS HT Top Mount.
Uses crisp face_normals + photorealistic studio softboxes + rounded context volumes for X2D, AMS HT, AMS 2 Pro.

Usage:
  uv run --with mitsuba --with manifold3d --with trimesh --with numpy --with pillow python projects/x2d-ams-top-mount/src/render_preview.py
"""

import os
import math
import tempfile
import numpy as np
import manifold3d as m3d
import trimesh
import mitsuba as mi
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")
REFS_DIR = os.path.join(PROJECT_DIR, "refs")


def select_variant():
    for v in ("metal_ad_rgb", "llvm_ad_rgb", "scalar_rgb"):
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


def rounded_rect_cs(w, d, r):
    pts = []
    for cx, cy, a0, a1 in [
        ( w/2 - r,  d/2 - r,   0,  90),
        (-w/2 + r,  d/2 - r,  90, 180),
        (-w/2 + r, -d/2 + r, 180, 270),
        ( w/2 - r, -d/2 + r, 270, 360),
    ]:
        for a in np.linspace(math.radians(a0), math.radians(a1), 10):
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return m3d.CrossSection([pts])


def export_clean_ply(tm: trimesh.Trimesh, path: str):
    clean = trimesh.Trimesh(vertices=tm.vertices, faces=tm.faces, process=False)
    clean.export(path)


def manifold_to_ply(man: m3d.Manifold, path: str):
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(vertices=np.array(mesh.vert_properties[:, :3], dtype=np.float64),
                         faces=np.array(mesh.tri_verts, dtype=np.int64), process=False)
    tm.export(path)


def render_view(scene_dict, out_path, exposure=1.0):
    scene = mi.load_dict(scene_dict)
    img = mi.render(scene)
    arr = aces_tonemap(np.array(img), exposure=exposure)
    Image.fromarray(arr).save(out_path)
    print(f"  Saved {out_path} ({arr.shape[1]}x{arr.shape[0]})")


def base_studio_scene(cam_origin, cam_target, fov, width, height, spp, floor_z=-40.2):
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
            "radiance": {"type": "rgb", "value": [0.22, 0.24, 0.28]},
        },
        "key_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=[-850, -900, 920], target=[0, 0, 0], up=[0, 0, 1]) @ mi.ScalarTransform4f().scale([460, 460, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [14.0, 13.6, 13.0]}},
        },
        "fill_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=[900, -520, 480], target=[0, 0, 0], up=[0, 0, 1]) @ mi.ScalarTransform4f().scale([380, 380, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [5.5, 6.2, 7.5]}},
        },
        "rim_light": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=[220, 920, 620], target=[0, 0, 0], up=[0, 0, 1]) @ mi.ScalarTransform4f().scale([420, 340, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [8.0, 8.8, 10.2]}},
        },
        "floor": {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().translate([0, 0, floor_z]) @ mi.ScalarTransform4f().scale([2600, 2600, 1]),
            "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.11, 0.12, 0.14]}},
        },
    }


def main():
    select_variant()
    os.makedirs(REFS_DIR, exist_ok=True)
    glb = trimesh.load(os.path.join(OUT_DIR, "assembled_preview.glb"))

    with tempfile.TemporaryDirectory() as tmp:
        part_plys = {}
        for name, geom in glb.geometry.items():
            p = os.path.join(tmp, f"{name}.ply")
            export_clean_ply(geom, p)
            part_plys[name] = p

        # Realistic rounded context bodies:
        # 1. Bambu Lab X2D upper chassis (390.5 x 406 mm, R26 vertical corners, top at Z=0)
        x2d_man = m3d.Manifold.extrude(rounded_rect_cs(390.5, 406.0, 25.0), 190.0).translate([0.0, 12.0, -190.0])
        x2d_ply = os.path.join(tmp, "x2d_body.ply")
        manifold_to_ply(x2d_man, x2d_ply)

        # 2. AMS HT mockup (Left: 114 x 280 x 145 mm base + domed lid, bottom at Z=13.5)
        ht_base = m3d.Manifold.extrude(rounded_rect_cs(114.0, 280.0, 12.0), 115.0).translate([-187.0, 0.0, 13.5])
        ht_lid = m3d.Manifold.cylinder(110.0, 128.0, 128.0, 48).rotate([0.0, 90.0, 0.0]).translate([-242.0, 0.0, 125.0])
        ht_clip = m3d.Manifold.cube([120.0, 280.0, 200.0], center=True).translate([-187.0, 0.0, 225.0])
        ams_ht_man = ht_base + (ht_lid ^ ht_clip)
        ams_ht_ply = os.path.join(tmp, "ams_ht.ply")
        manifold_to_ply(ams_ht_man, ams_ht_ply)

        # 3. AMS 2 Pro mockup (Right: 372 x 280 x 226 mm with rounded lid, bottom at Z=13.5)
        pro_base = m3d.Manifold.extrude(rounded_rect_cs(372.0, 280.0, 14.0), 110.0).translate([59.0, 0.0, 13.5])
        pro_lid = m3d.Manifold.cylinder(366.0, 122.0, 122.0, 48).rotate([0.0, 90.0, 0.0]).translate([-124.0, 0.0, 120.0])
        pro_clip = m3d.Manifold.cube([372.0, 280.0, 200.0], center=True).translate([59.0, 0.0, 220.0])
        ams_pro_man = pro_base + (pro_lid ^ pro_clip)
        ams_pro_ply = os.path.join(tmp, "ams_pro.ply")
        manifold_to_ply(ams_pro_man, ams_pro_ply)

        # Matte Bambu-style Charcoal PLA materials
        mat_male = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.34,
            "diffuse_reflectance": {"type": "rgb", "value": [0.055, 0.062, 0.072]},
        }
        mat_female = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.34,
            "diffuse_reflectance": {"type": "rgb", "value": [0.082, 0.092, 0.108]},
        }
        mat_tie = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.30,
            "diffuse_reflectance": {"type": "rgb", "value": [0.125, 0.140, 0.162]},
        }
        mat_x2d = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.36,
            "diffuse_reflectance": {"type": "rgb", "value": [0.28, 0.30, 0.33]},
        }
        mat_ams_ht = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.28,
            "diffuse_reflectance": {"type": "rgb", "value": [0.11, 0.16, 0.22]},
        }
        mat_ams_pro = {
            "type": "roughplastic", "int_ior": 1.46, "distribution": "ggx", "alpha": 0.28,
            "diffuse_reflectance": {"type": "rgb", "value": [0.12, 0.19, 0.17]},
        }

        def add_mount_shapes(sc):
            for name, ply in part_plys.items():
                bsdf = mat_male if "male" in name else (mat_female if "female" in name else mat_tie)
                sc[f"part_{name}"] = {"type": "ply", "filename": ply, "face_normals": True, "bsdf": bsdf}

        # 1. Hero standalone 3/4 view (full bracket in frame!)
        s1 = base_studio_scene([-390, -560, 290], [0, 0, -8], 38, 1200, 760, 64, floor_z=-40.2)
        add_mount_shapes(s1)
        render_view(s1, os.path.join(REFS_DIR, "render_hero_standalone.png"), exposure=1.15)

        # 2. Close-up of sweeping concave arch corbel + subtle lip + X2D side fit
        s2 = base_studio_scene([345, -245, 38], [212, -110, -10], 34, 1000, 720, 64, floor_z=-190.0)
        add_mount_shapes(s2)
        s2["x2d"] = {"type": "ply", "filename": x2d_ply, "face_normals": True, "bsdf": mat_x2d}
        render_view(s2, os.path.join(REFS_DIR, "render_corbel_closeup.png"), exposure=1.15)

        # 3. Full installed context on Bambu Lab X2D with AMS HT + AMS 2 Pro!
        s3 = base_studio_scene([-440, -680, 290], [0, 0, 48], 40, 1200, 820, 64, floor_z=-190.0)
        add_mount_shapes(s3)
        s3["x2d"] = {"type": "ply", "filename": x2d_ply, "face_normals": True, "bsdf": mat_x2d}
        s3["ams_ht"] = {"type": "ply", "filename": ams_ht_ply, "face_normals": True, "bsdf": mat_ams_ht}
        s3["ams_pro"] = {"type": "ply", "filename": ams_pro_ply, "face_normals": True, "bsdf": mat_ams_pro}
        render_view(s3, os.path.join(REFS_DIR, "render_on_x2d.png"), exposure=1.25)

        # 4. Underside joints + thermal relief air channels
        s4 = base_studio_scene([210, -370, -230], [0, -10, 0], 40, 1100, 720, 64, floor_z=-500.0)
        s4["under_light"] = {
            "type": "rectangle",
            "to_world": mi.ScalarTransform4f().look_at(origin=[-320, -420, -480], target=[0, 0, 0], up=[0, 1, 0]) @ mi.ScalarTransform4f().scale([460, 460, 1]),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [12.0, 12.2, 12.8]}},
        }
        add_mount_shapes(s4)
        render_view(s4, os.path.join(REFS_DIR, "render_underside_joints.png"), exposure=1.25)


if __name__ == "__main__":
    main()
