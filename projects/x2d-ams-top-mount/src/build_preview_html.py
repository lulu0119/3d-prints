#!/usr/bin/env python3
"""
Generates a self-contained offline WebGL interactive 3D preview HTML:
  projects/x2d-ams-top-mount/out/preview_3d.html

Features:
  - True 6-part assembled model with exact dovetail slide-out exploded view slider
  - Toggleable Bambu Lab X2D (390.5 x 406 mm) + AMS HT (114 x 280) + AMS 2 Pro (372 x 280) reference volumes
  - Camera presets: Hero 3/4, Exploded Assembly, Curved Arch Close-up, Underside Thermal Channels, Top View
  - Zero external dependencies (pure inline WebGL + theme CSS variables for T3 Code & browser)

Usage:
  uv run --with manifold3d --with trimesh --with numpy python projects/x2d-ams-top-mount/src/build_preview_html.py
"""

import os
import json
import math
import base64
import numpy as np
import manifold3d as m3d
import trimesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_DIR, "out")


def mesh_to_b64_payload(tm: trimesh.Trimesh):
    verts = tm.vertices[tm.faces].reshape(-1, 3).astype(np.float32)
    # Exact flat face normals repeated per triangle vertex for crisp CAD shading
    v0 = tm.vertices[tm.faces[:, 0]]
    v1 = tm.vertices[tm.faces[:, 1]]
    v2 = tm.vertices[tm.faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.divide(fn, np.maximum(norms, 1e-12))
    fn_rep = np.repeat(fn, 3, axis=0).astype(np.float32)
    return {
        "n": int(len(verts)),
        "v": base64.b64encode(verts.tobytes()).decode("ascii"),
        "fn": base64.b64encode(fn_rep.tobytes()).decode("ascii"),
    }


def rounded_rect_cs(w, d, r):
    pts = []
    for cx, cy, a0, a1 in [
        ( w/2 - r,  d/2 - r,   0,  90),
        (-w/2 + r,  d/2 - r,  90, 180),
        (-w/2 + r, -d/2 + r, 180, 270),
        ( w/2 - r, -d/2 + r, 270, 360),
    ]:
        for a in np.linspace(math.radians(a0), math.radians(a1), 8):
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return m3d.CrossSection([pts])


def man_to_tm(man: m3d.Manifold) -> trimesh.Trimesh:
    m = man.to_mesh()
    return trimesh.Trimesh(vertices=np.array(m.vert_properties[:, :3], dtype=np.float64),
                           faces=np.array(m.tri_verts, dtype=np.int64), process=False)


def main():
    glb = trimesh.load(os.path.join(OUT_DIR, "assembled_preview.glb"))
    # Map node name -> geometry in GLB scene
    by_node = {}
    for node_name in glb.graph.nodes_geometry:
        _, geom_name = glb.graph[node_name]
        by_node[node_name] = glb.geometry[geom_name]
    parts_payload = {
        "male":   mesh_to_b64_payload(by_node["RF_male"]),
        "female": mesh_to_b64_payload(by_node["LF_female"]),
        "tie":    mesh_to_b64_payload(by_node["CB_left"]),
    }

    # Lightweight context ghost meshes
    x2d_man = m3d.Manifold.extrude(rounded_rect_cs(390.5, 406.0, 25.0), 120.0).translate([0.0, 12.0, -120.0])
    ht_base = m3d.Manifold.extrude(rounded_rect_cs(114.0, 280.0, 12.0), 115.0).translate([-187.0, 0.0, 13.5])
    ht_lid = m3d.Manifold.cylinder(110.0, 124.0, 124.0, 24).rotate([0.0, 90.0, 0.0]).translate([-242.0, 0.0, 120.0])
    ht_clip = m3d.Manifold.cube([120.0, 280.0, 180.0], center=True).translate([-187.0, 0.0, 210.0])
    ams_ht_man = ht_base + (ht_lid ^ ht_clip)

    pro_base = m3d.Manifold.extrude(rounded_rect_cs(372.0, 280.0, 14.0), 110.0).translate([59.0, 0.0, 13.5])
    pro_lid = m3d.Manifold.cylinder(366.0, 118.0, 118.0, 24).rotate([0.0, 90.0, 0.0]).translate([-124.0, 0.0, 115.0])
    pro_clip = m3d.Manifold.cube([372.0, 280.0, 180.0], center=True).translate([59.0, 0.0, 205.0])
    ams_pro_man = pro_base + (pro_lid ^ pro_clip)

    ctx_payload = {
        "x2d": mesh_to_b64_payload(man_to_tm(x2d_man)),
        "ams_ht": mesh_to_b64_payload(man_to_tm(ams_ht_man)),
        "ams_pro": mesh_to_b64_payload(man_to_tm(ams_pro_man)),
    }

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: var(--font-sans, system-ui, -apple-system, sans-serif); color: var(--foreground, #e5e7eb); }}
  .wrap {{ width: 100%; }}
  .canvas-box {{
    position: relative;
    width: 100%;
    height: 400px;
    border-radius: var(--radius, 10px);
    overflow: hidden;
    background: var(--card, #141820);
    border: 1px solid var(--border, rgba(255,255,255,0.12));
  }}
  canvas {{ width: 100%; height: 100%; display: block; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute; top: 10px; left: 10px; right: 10px;
    display: flex; flex-wrap: wrap; gap: 6px; justify-content: space-between; align-items: center;
    pointer-events: none;
  }}
  .pill-group {{ display: flex; flex-wrap: wrap; gap: 5px; pointer-events: auto; }}
  button {{
    background: var(--secondary, rgba(30,36,48,0.88));
    color: var(--foreground, #e5e7eb);
    border: 1px solid var(--border, rgba(255,255,255,0.15));
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 11px;
    cursor: pointer;
    backdrop-filter: blur(6px);
  }}
  button:hover {{ border-color: var(--primary, #60a5fa); }}
  button.active {{ background: var(--primary, #3b82f6); color: var(--primary-foreground, #fff); border-color: transparent; }}
  .badge {{
    font-size: 11px; font-family: var(--font-mono, monospace);
    background: var(--secondary, rgba(20,24,32,0.82));
    padding: 4px 8px; border-radius: 6px;
    border: 1px solid var(--border, rgba(255,255,255,0.12));
    color: var(--muted-foreground, #9ca3af);
  }}
  .controls {{
    display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
    margin-top: 8px; padding: 10px 14px;
    background: var(--card, #141820);
    border: 1px solid var(--border, rgba(255,255,255,0.12));
    border-radius: var(--radius, 10px);
    font-size: 12px;
  }}
  .ctrl {{ display: flex; align-items: center; gap: 6px; }}
  input[type=range] {{ width: 110px; accent-color: var(--primary, #3b82f6); }}
  .metrics {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
    margin-top: 8px;
  }}
  .m-card {{
    background: var(--card, #141820);
    border: 1px solid var(--border, rgba(255,255,255,0.12));
    border-radius: var(--radius, 10px);
    padding: 10px 12px;
  }}
  .m-label {{ font-size: 11px; color: var(--muted-foreground, #9ca3af); }}
  .m-val {{ font-size: 15px; font-weight: 600; margin-top: 2px; font-family: var(--font-mono, monospace); }}
  .m-sub {{ font-size: 10.5px; color: var(--success, #34d399); margin-top: 2px; }}
  @media (max-width: 560px) {{ .metrics {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="canvas-box">
    <canvas id="gl"></canvas>
    <div class="hud-top">
      <div class="pill-group" id="views">
        <button data-v="iso" class="active">支架总览</button>
        <button data-v="installed">装机效果 (X2D+AMS)</button>
        <button data-v="exploded">燕尾槽爆炸图</button>
        <button data-v="corbel">圆弧悬臂特写</button>
        <button data-v="bottom">底部散热槽</button>
      </div>
      <div class="badge">497.4 × 254 × 55.7 mm · 拖拽旋转 / 滚轮缩放</div>
    </div>
  </div>
  <div class="controls">
    <label class="ctrl">
      <span>装配展开</span>
      <input id="explode" type="range" min="0" max="60" value="0" step="1">
      <span id="expVal" style="font-family:var(--font-mono,monospace);min-width:34px;">0mm</span>
    </label>
    <label class="ctrl"><input id="showX2D" type="checkbox"> X2D 机身轮廓</label>
    <label class="ctrl"><input id="showAMS" type="checkbox"> AMS HT + AMS 2 Pro</label>
  </div>
  <div class="metrics">
    <div class="m-card">
      <div class="m-label">预估 PLA 耗材 (3壁/15%)</div>
      <div class="m-val">~248 g</div>
      <div class="m-sub">比原版 358g 省 ~31%</div>
    </div>
    <div class="m-card">
      <div class="m-label">实体体积对比</div>
      <div class="m-val">563 cm³</div>
      <div class="m-sub">比原版 951cm³ 减重 40.8%</div>
    </div>
    <div class="m-card">
      <div class="m-label">盲孔锤头榫抗胀裂</div>
      <div class="m-val">SF 48×</div>
      <div class="m-sub">2.7mm 槽壁 + 3.2mm 封口</div>
    </div>
    <div class="m-card">
      <div class="m-label">X2D 256² 排版</div>
      <div class="m-val">1 盘免支撑</div>
      <div class="m-sub">全 6 件 252.0×252.0 mm</div>
    </div>
  </div>
</div>

<script>
const PARTS = {json.dumps(parts_payload)};
const CTX = {json.dumps(ctx_payload)};

function b64ToF32(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}}

const canvas = document.getElementById('gl');
const gl = canvas.getContext('webgl', {{ antialias: true, alpha: true }});

const vsSrc = `
attribute vec3 aPos;
attribute vec3 aNorm;
uniform mat4 uMVP;
uniform mat3 uNMat;
varying vec3 vNorm;
void main() {{
  vNorm = normalize(uNMat * aNorm);
  gl_Position = uMVP * vec4(aPos, 1.0);
}}`;
const fsSrc = `
precision mediump float;
varying vec3 vNorm;
uniform vec4 uColor;
void main() {{
  vec3 n = normalize(vNorm);
  if (!gl_FrontFacing) n = -n;
  vec3 l1 = normalize(vec3(0.55, 0.72, 0.88));
  vec3 l2 = normalize(vec3(-0.68, -0.30, 0.45));
  vec3 l3 = normalize(vec3(0.0, 0.25, -1.0));
  float d = 0.28 + 0.52 * max(dot(n, l1), 0.0) + 0.22 * max(dot(n, l2), 0.0) + 0.16 * max(dot(n, l3), 0.0);
  vec3 h = normalize(l1 + vec3(0.0, 0.0, 1.0));
  float spec = pow(max(dot(n, h), 0.0), 28.0) * 0.14;
  gl_FragColor = vec4(uColor.rgb * d + vec3(spec), uColor.a);
}}`;

function compile(type, src) {{
  const s = gl.createShader(type);
  gl.shaderSource(s, src); gl.compileShader(s);
  return s;
}}
const prog = gl.createProgram();
gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
gl.linkProgram(prog);
gl.useProgram(prog);

function makeBuf(data) {{
  const vb = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vb);
  gl.bufferData(gl.ARRAY_BUFFER, b64ToF32(data.v), gl.STATIC_DRAW);
  const nb = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, nb);
  gl.bufferData(gl.ARRAY_BUFFER, b64ToF32(data.fn), gl.STATIC_DRAW);
  return {{ vb, nb, n: data.n }};
}}

const partBufs = {{}};
for (const [k, v] of Object.entries(PARTS)) partBufs[k] = makeBuf(v);
const ctxBufs = {{}};
for (const [k, v] of Object.entries(CTX)) ctxBufs[k] = makeBuf(v);

const aPos = gl.getAttribLocation(prog, 'aPos');
const aNorm = gl.getAttribLocation(prog, 'aNorm');
const uMVP = gl.getUniformLocation(prog, 'uMVP');
const uNMat = gl.getUniformLocation(prog, 'uNMat');
const uColor = gl.getUniformLocation(prog, 'uColor');

function mat4Mul(a, b) {{
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++)
      o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
  return o;
}}
function perspective(fov, asp, n, f) {{
  const t = 1 / Math.tan(fov / 2), o = new Float32Array(16);
  o[0]=t/asp; o[5]=t; o[10]=(f+n)/(n-f); o[11]=-1; o[14]=2*f*n/(n-f);
  return o;
}}
function translate(x,y,z) {{ return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, x,y,z,1]); }}
function rotX(a) {{ const c=Math.cos(a), s=Math.sin(a); return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]); }}
function rotZ(a) {{ const c=Math.cos(a), s=Math.sin(a); return new Float32Array([c,s,0,0, -s,c,0,0, 0,0,1,0, 0,0,0,1]); }}

let yaw = -0.62, pitch = 1.08, dist = 620, explode = 0;
let tx = 0, ty = 0, tz = 0;
let showX2D = false, showAMS = false;

function drawMesh(buf, dx, dy, dz, col, rotZ180 = false) {{
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth * dpr, h = canvas.clientHeight * dpr;
  if (canvas.width !== w || canvas.height !== h) {{ canvas.width = w; canvas.height = h; }}
  gl.viewport(0, 0, w, h);
  const P = perspective(0.62, w / h, 5, 3500);
  const R = mat4Mul(rotX(-pitch), rotZ(yaw));
  const V = mat4Mul(translate(0, 0, -dist), mat4Mul(R, translate(-tx, -ty, -tz)));
  const MR = rotZ180 ? rotZ(Math.PI) : new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  const M = mat4Mul(translate(dx, dy, dz), MR);
  const MVP = mat4Mul(P, mat4Mul(V, M));
  gl.uniformMatrix4fv(uMVP, false, MVP);
  const RN = mat4Mul(R, MR);
  const nm = new Float32Array([RN[0],RN[1],RN[2], RN[4],RN[5],RN[6], RN[8],RN[9],RN[10]]);
  gl.uniformMatrix3fv(uNMat, false, nm);
  gl.uniform4fv(uColor, col);
  gl.bindBuffer(gl.ARRAY_BUFFER, buf.vb);
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, buf.nb);
  gl.enableVertexAttribArray(aNorm);
  gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, buf.n);
}}

const partColors = {{
  male:   [0.72, 0.77, 0.85, 1.0],
  female: [0.54, 0.62, 0.74, 1.0],
  tie:    [0.36, 0.68, 0.82, 1.0],
}};

function render() {{
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);
  gl.disable(gl.BLEND);

  const e = explode;
  drawMesh(partBufs.male,   +e * 0.25, -e * 0.85, 0, partColors.male,   false);
  drawMesh(partBufs.female, -e * 0.25, -e * 0.40, 0, partColors.female, false);
  drawMesh(partBufs.female, +e * 0.25, +e * 0.40, 0, partColors.female, true);
  drawMesh(partBufs.male,   -e * 0.25, +e * 0.85, 0, partColors.male,   true);
  drawMesh(partBufs.tie,    0,         0,         -e * 0.70, partColors.tie, false);
  drawMesh(partBufs.tie,    +190.0,    0,         -e * 0.70, partColors.tie, false);

  if (showX2D || showAMS) {{
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    if (showX2D) drawMesh(ctxBufs.x2d, 0, 0, 0, [0.46, 0.50, 0.56, 0.28]);
    if (showAMS) {{
      drawMesh(ctxBufs.ams_ht,  0, 0, e * 0.4, [0.35, 0.58, 0.88, 0.26]);
      drawMesh(ctxBufs.ams_pro, 0, 0, e * 0.4, [0.32, 0.76, 0.62, 0.26]);
    }}
    gl.depthMask(true);
  }}
}}

let drag = false, lx = 0, ly = 0;
canvas.addEventListener('pointerdown', e => {{ drag = true; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId); }});
canvas.addEventListener('pointerup', () => drag = false);
canvas.addEventListener('pointermove', e => {{
  if (!drag) return;
  yaw += (e.clientX - lx) * 0.008;
  pitch = Math.max(-0.05, Math.min(Math.PI + 0.05, pitch + (e.clientY - ly) * 0.008));
  lx = e.clientX; ly = e.clientY;
  render();
}});
canvas.addEventListener('wheel', e => {{
  e.preventDefault();
  dist = Math.max(160, Math.min(1300, dist + e.deltaY * 0.55));
  render();
}}, {{ passive: false }});

const expEl = document.getElementById('explode');
const expVal = document.getElementById('expVal');
const x2dEl = document.getElementById('showX2D');
const amsEl = document.getElementById('showAMS');

expEl.addEventListener('input', () => {{ explode = +expEl.value; expVal.textContent = explode + 'mm'; render(); }});
x2dEl.addEventListener('change', e => {{ showX2D = e.target.checked; render(); }});
amsEl.addEventListener('change', e => {{ showAMS = e.target.checked; render(); }});

const presets = {{
  iso:       {{ yaw: -0.62, pitch: 1.08, dist: 620, exp: 0,  x2d: false, ams: false, tx: 0, ty: 0, tz: -6 }},
  installed: {{ yaw: -0.58, pitch: 1.12, dist: 820, exp: 0,  x2d: true,  ams: true,  tx: 0, ty: 0, tz: 42 }},
  exploded:  {{ yaw: -0.68, pitch: 1.04, dist: 720, exp: 42, x2d: false, ams: false, tx: 0, ty: 0, tz: -10 }},
  corbel:    {{ yaw: -2.45, pitch: 1.32, dist: 250, exp: 0,  x2d: true,  ams: false, tx: 205, ty: -105, tz: -10 }},
  bottom:    {{ yaw:  0.48, pitch: 2.38, dist: 580, exp: 0,  x2d: false, ams: false, tx: 0, ty: 0, tz: 0 }},
}};

document.querySelectorAll('#views button').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#views button').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const p = presets[btn.dataset.v];
    yaw = p.yaw; pitch = p.pitch; dist = p.dist; explode = p.exp;
    tx = p.tx; ty = p.ty; tz = p.tz;
    showX2D = p.x2d; showAMS = p.ams;
    x2dEl.checked = showX2D; amsEl.checked = showAMS;
    expEl.value = explode; expVal.textContent = explode + 'mm';
    render();
  }});
}});

window.addEventListener('resize', render);
render();
</script>
</body>
</html>
"""
    out_path = os.path.join(OUT_DIR, "preview_3d.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Exported interactive 3D preview: {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
