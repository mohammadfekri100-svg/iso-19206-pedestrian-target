#!/usr/bin/env python3
"""
Update Step 1 Photorealistic Blender Cycles Carrier Cutaway with complete drivetrain:
  - Planetary Gearbox (1:12) mounted directly to 24V BLDC motor
  - HTD 5M Drive & Driven Pulleys + Timing Belt to Rear Axle
  - Eccentric Crank Disc + Connecting Rod to Annex F Rear Mast
Then refresh fig30_photorealistic_final_product.png, README image, and recompile report_fa.pdf.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "local_artifacts" / "photoreal_v03"
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
OUT_IMG = OUT_DIR / "step1_carrier_cutaway.png"
OUT_BLEND = OUT_DIR / "carrier_cutaway.blend"
BSCRIPT = ROOT / "scripts" / "_tmp_photoreal_drivetrain.py"

BCODE = f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.render.resolution_x = 1920
scene.render.resolution_y = 1180
scene.render.image_settings.file_format = "PNG"

try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = 0.15

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.08, 0.09, 0.11, 1.0)
bg.inputs["Strength"].default_value = 0.55

def make_pbr(name, color, rough=0.35, metal=0.0, coat=0.0, bump_scale=0.0, bump_str=0.05):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_scale > 0.0:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def bevel_obj(obj, width=0.0015, segs=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segs
    bpy.ops.object.shade_smooth()

def add_box(name, loc, size, mat, rot=(0, 0, 0), bev=0.0012):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bev > 0:
        bevel_obj(o, bev, 3)
    return o

def add_cyl(name, loc, r, h, rot, mat, verts=48, bev=0.0008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if bev > 0:
        bevel_obj(o, bev, 2)
    return o

def add_cable(name, pts, radius, mat):
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6
    poly = curve_data.splines.new("NURBS")
    poly.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        poly.points[i].co = (p[0], p[1], p[2], 1.0)
    poly.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

# Studio Floor & 3-Point Softbox Lighting
m_floor = make_pbr("StudioFloor", (0.14, 0.16, 0.19), rough=0.55, metal=0.05)
add_box("Floor", (0, 0, -0.005), (4.5, 4.5, 0.01), m_floor, bev=0.0)

for lname, loc, energy, size, col in [
    ("KeyLight",  (0.85, -1.10, 1.15), 115.0, 0.9, (1.00, 0.96, 0.90)),
    ("FillLight", (-1.10, -0.75, 0.85), 50.0, 1.2, (0.82, 0.90, 1.00)),
    ("RimLight",  (-0.35,  1.25, 0.95), 80.0, 0.8, (0.95, 0.98, 1.00)),
]:
    ld = bpy.data.lights.new(lname, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(lname, ld); scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((-0.05, 0, 0.04)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# PBR Materials
m_frp    = make_pbr("FRP_Carbon", (0.12, 0.14, 0.17), rough=0.38, metal=0.10, coat=0.35, bump_scale=240.0, bump_str=0.04)
m_rib    = make_pbr("FRP_Rib",    (0.18, 0.21, 0.25), rough=0.45, metal=0.10)
m_alu    = make_pbr("BrushedAlu", (0.72, 0.75, 0.79), rough=0.22, metal=0.92, bump_scale=180.0, bump_str=0.02)
m_steel  = make_pbr("Steel",      (0.65, 0.68, 0.72), rough=0.20, metal=0.95)
m_gear   = make_pbr("Gearbox",    (0.45, 0.48, 0.54), rough=0.26, metal=0.90)
m_belt   = make_pbr("HTD_Belt",   (0.05, 0.05, 0.06), rough=0.72, metal=0.00, bump_scale=300.0, bump_str=0.05)
m_brass  = make_pbr("BrassCrank", (0.85, 0.64, 0.18), rough=0.22, metal=0.95)
m_cell   = make_pbr("LiFePO4",    (0.05, 0.44, 0.18), rough=0.28, metal=0.08, coat=0.4)
m_nickel = make_pbr("Nickel",     (0.82, 0.83, 0.85), rough=0.18, metal=0.98)
m_pcb    = make_pbr("PCB_Mask",   (0.02, 0.26, 0.09), rough=0.30, metal=0.05, coat=0.5)
m_motor  = make_pbr("BLDC_Blue",  (0.05, 0.16, 0.42), rough=0.26, metal=0.82)
m_foc    = make_pbr("FOC_Orange", (0.78, 0.26, 0.03), rough=0.28, metal=0.75)
m_estop  = make_pbr("EStop_Red",  (0.75, 0.03, 0.03), rough=0.25, metal=0.05, coat=0.4)
m_yel    = make_pbr("XT60_Yellow",(0.90, 0.68, 0.02), rough=0.40, metal=0.02)
m_white  = make_pbr("JST_White",  (0.90, 0.90, 0.88), rough=0.42, metal=0.00)
m_rubber = make_pbr("PU_Wheel",   (0.06, 0.06, 0.07), rough=0.68, metal=0.00)
m_mag    = make_pbr("N52_Magnet", (0.78, 0.08, 0.08), rough=0.22, metal=0.85)
m_wr_r   = make_pbr("WireRed",    (0.75, 0.04, 0.04), rough=0.40)
m_wr_b   = make_pbr("WireBlack",  (0.05, 0.05, 0.06), rough=0.42)
m_wr_y   = make_pbr("WireSig",    (0.85, 0.65, 0.05), rough=0.42)

# 1. Hollow FRP Cutaway Carrier Chassis (760 x 520 x 65 mm)
add_box("BasePlate", (0, 0, 0.004), (0.76, 0.52, 0.008), m_frp, bev=0.002)
add_box("WallBack",  (-0.374, 0, 0.034), (0.012, 0.52, 0.060), m_frp, bev=0.002)
add_box("WallRight", (0, 0.254, 0.034), (0.76, 0.012, 0.060), m_frp, bev=0.002)
add_box("WallFront", (0.374, 0, 0.018), (0.012, 0.52, 0.028), m_frp, bev=0.002)
add_box("TopLidCut", (-0.28, 0.16, 0.064), (0.19, 0.19, 0.005), m_frp, bev=0.0015)
for bx, by in [(-0.35, 0.23), (-0.21, 0.23), (-0.35, 0.09)]:
    add_cyl(f"Bolt_{{bx}}_{{by}}", (bx, by, 0.0665), 0.0045, 0.002, (0, 0, 0), m_steel, bev=0.0003)
for rx in (-0.22, -0.07, 0.08, 0.22):
    add_box(f"Rib_{{rx}}", (rx, 0, 0.013), (0.005, 0.34, 0.012), m_rib, bev=0.0008)

# 2. 8x 32700 LiFePO4 Battery Pack + Nickel Busbars + BMS
for ix in range(4):
    for iy in (-1, 1):
        cx, cy = 0.07 + ix * 0.036, iy * 0.058
        add_cyl(f"Cell_{{ix}}_{{iy}}", (cx, cy, 0.026), 0.0158, 0.068, (math.pi/2, 0, 0), m_cell, bev=0.001)
        add_cyl(f"TermP_{{ix}}_{{iy}}", (cx, cy + 0.035, 0.026), 0.010, 0.003, (math.pi/2, 0, 0), m_nickel, bev=0.0003)
        add_cyl(f"TermN_{{ix}}_{{iy}}", (cx, cy - 0.035, 0.026), 0.011, 0.002, (math.pi/2, 0, 0), m_nickel, bev=0.0003)
add_box("NickelBus1", (0.124, 0.094, 0.026), (0.135, 0.002, 0.010), m_nickel, bev=0.0002)
add_box("NickelBus2", (0.124, -0.094, 0.026), (0.135, 0.002, 0.010), m_nickel, bev=0.0002)
add_box("BMS_8S", (0.235, 0.0, 0.022), (0.032, 0.115, 0.010), m_pcb, bev=0.0008)

# 3. Custom 2-Layer PCB (100x70mm)
px, py, pz = -0.075, 0.095, 0.020
for sx in (-0.044, 0.044):
    for sy in (-0.029, 0.029):
        add_cyl(f"Standoff_{{sx}}_{{sy}}", (px + sx, py + sy, 0.014), 0.003, 0.012, (0, 0, 0), m_brass, bev=0.0003)
add_box("PCB_Board", (px, py, pz), (0.100, 0.070, 0.0022), m_pcb, bev=0.0004)
add_box("ESP32_Shield", (px + 0.018, py + 0.006, pz + 0.0045), (0.020, 0.024, 0.005), m_alu, bev=0.0005)
add_box("Relay_40A", (px - 0.028, py + 0.004, pz + 0.010), (0.020, 0.016, 0.018), m_motor, bev=0.0008)
add_box("XT60_In", (px - 0.035, py - 0.020, pz + 0.005), (0.015, 0.008, 0.009), m_yel, bev=0.0006)
add_box("XT60_Out", (px - 0.010, py - 0.020, pz + 0.005), (0.015, 0.008, 0.009), m_yel, bev=0.0006)
for jx in (0.008, 0.024, 0.038):
    add_box(f"JST_{{jx}}", (px + jx, py - 0.026, pz + 0.004), (0.011, 0.006, 0.007), m_white, bev=0.0004)

# 4. COMPLETE DRIVETRAIN: 24V BLDC + Planetary Gearbox (1:12) + HTD 5M Pulleys & Belt + Eccentric Crank
# Motor oriented along Y-axis so gearbox shaft is parallel to the rear wheel axle!
mx, my, mz = -0.105, -0.055, 0.027
add_cyl("BLDC_Motor",   (mx, my + 0.035, mz), 0.021, 0.064, (math.pi/2, 0, 0), m_motor, bev=0.0015)
add_cyl("Planetary_GB", (mx, my - 0.020, mz), 0.021, 0.044, (math.pi/2, 0, 0), m_gear, bev=0.0012)
add_box("GB_MountBrkt", (mx, my - 0.042, 0.024), (0.048, 0.006, 0.036), m_alu, bev=0.0008)
add_cyl("GB_Shaft",     (mx, my - 0.058, mz), 0.005, 0.032, (math.pi/2, 0, 0), m_steel, bev=0.0003)

# HTD 5M Pulley on Gearbox Output (Drive) + Pulley on Rear Axle (Driven)
belt_y = my - 0.062  # y = -0.117
add_cyl("Pulley_Drive",  (mx,    belt_y, mz),    0.015, 0.014, (math.pi/2, 0, 0), m_alu, bev=0.0006)
add_cyl("Pulley_Driven", (-0.26, belt_y, 0.022), 0.020, 0.014, (math.pi/2, 0, 0), m_alu, bev=0.0006)
# Flanges on pulleys
for px_p, pz_p, rp in [(mx, mz, 0.017), (-0.26, 0.022, 0.022)]:
    add_cyl(f"Flange1_{{px_p}}", (px_p, belt_y - 0.0075, pz_p), rp, 0.0015, (math.pi/2, 0, 0), m_steel, bev=0.0002)
    add_cyl(f"Flange2_{{px_p}}", (px_p, belt_y + 0.0075, pz_p), rp, 0.0015, (math.pi/2, 0, 0), m_steel, bev=0.0002)

# HTD 5M Timing Belt (Upper & Lower Runs connecting Drive and Driven Pulleys)
belt_len = abs(-0.26 - mx)
belt_mid_x = (-0.26 + mx) / 2.0
add_box("HTD_Belt_Top", (belt_mid_x, belt_y, 0.0425), (belt_len, 0.012, 0.0035), m_belt, rot=(0, math.radians(-2.0), 0), bev=0.0004)
add_box("HTD_Belt_Bot", (belt_mid_x, belt_y, 0.0075), (belt_len, 0.012, 0.0035), m_belt, rot=(0, math.radians( 3.5), 0), bev=0.0004)

# Eccentric Crank Disc on Rear Axle + Connecting Pushrod to Annex F Mast Base
add_cyl("Eccentric_Crank", (-0.26, -0.015, 0.022), 0.016, 0.008, (math.pi/2, 0, 0), m_brass, bev=0.0006)
add_cyl("Crank_Pin",       (-0.25, -0.015, 0.032), 0.0035, 0.014, (math.pi/2, 0, 0), m_steel, bev=0.0003)
add_box("Mast_Pushrod",    (-0.222, -0.015, 0.030), (0.058, 0.006, 0.008), m_alu, rot=(0, math.radians(4.0), 0), bev=0.0006)

# FOC Driver + E-Stop
add_box("FOC_Base", (0.010, -0.095, 0.020), (0.072, 0.052, 0.016), m_foc, bev=0.001)
for fi in range(6):
    add_box(f"FOC_Fin_{{fi}}", (0.010, -0.115 + fi*0.008, 0.030), (0.070, 0.0025, 0.006), m_foc, bev=0.0003)
add_cyl("EStop_Collar", (-0.295, 0.115, 0.040), 0.016, 0.018, (0, 0, 0), m_yel, bev=0.001)
add_cyl("EStop_Cap",    (-0.295, 0.115, 0.054), 0.021, 0.012, (0, 0, 0), m_estop, bev=0.003)

# 5. 4x PU Wheels + Steel Axles
for wx in (-0.26, 0.26):
    add_cyl(f"Axle_{{wx}}", (wx, 0, 0.022), 0.0045, 0.35, (math.pi/2, 0, 0), m_steel, bev=0.0003)
    for wy in (-0.155, 0.155):
        add_cyl(f"Wheel_{{wx}}_{{wy}}", (wx, wy, 0.022), 0.022, 0.024, (math.pi/2, 0, 0), m_rubber, bev=0.002)
        add_cyl(f"Hub_{{wx}}_{{wy}}",   (wx, wy, 0.022), 0.010, 0.026, (math.pi/2, 0, 0), m_alu, bev=0.0006)

# 6. Annex F 6-Magnet Aluminum Breakaway Socket + Mast Stub
add_cyl("AnnexF_Base", (-0.195, -0.015, 0.016), 0.040, 0.016, (0, 0, 0), m_alu, bev=0.0012)
for k in range(6):
    a = k * math.pi / 3.0
    add_cyl(f"Mag_{{k}}", (-0.195 + 0.027*math.cos(a), -0.015 + 0.027*math.sin(a), 0.025), 0.0055, 0.005, (0, 0, 0), m_mag, bev=0.0005)
add_cyl("MastStub", (-0.195, -0.015, 0.095), 0.012, 0.145, (0, 0, 0), m_frp, bev=0.001)

# 7. Routed Color-Coded Wiring Harnesses
add_cable("PowerRed1",   [(0.22, 0.045, 0.024), (0.04, 0.120, 0.024), (-0.03, 0.120, 0.024), (-0.11, 0.075, 0.024)], 0.0026, m_wr_r)
add_cable("PowerBlack1", [(0.22, 0.032, 0.024), (0.04, 0.110, 0.024), (-0.03, 0.110, 0.024), (-0.11, 0.065, 0.024)], 0.0026, m_wr_b)
add_cable("FocBusRed",   [(-0.085, 0.075, 0.024), (-0.035, 0.010, 0.018), (0.005, -0.068, 0.022)], 0.0024, m_wr_r)
add_cable("FocBusBlk",   [(-0.078, 0.075, 0.024), (-0.028, 0.010, 0.018), (0.015, -0.068, 0.022)], 0.0024, m_wr_b)
add_cable("MotorPhase",  [(-0.025, -0.090, 0.022), (-0.060, -0.060, 0.024), (-0.095, -0.020, 0.027)], 0.0022, m_wr_y)

# Camera angled slightly closer to drivetrain & gearbox side
cam_d = bpy.data.cameras.new("StudioCam")
cam_d.lens = 65.0
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = 1.02
cam_d.dof.aperture_fstop = 8.0
cam = bpy.data.objects.new("StudioCam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (0.58, -0.82, 0.50)
cam.rotation_euler = (Vector((-0.05, -0.01, 0.03)) - cam.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.wm.save_as_mainfile(filepath=r"{OUT_BLEND}")
scene.render.filepath = r"{OUT_IMG}"
bpy.ops.render.render(write_still=True)
"""

BSCRIPT.write_text(BCODE, encoding="utf-8")
blender_bin = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
print("Rendering updated Cycles Carrier Cutaway WITH Planetary Gearbox + HTD 5M Belt + Eccentric Crank...")
subprocess.run([blender_bin, "--background", "--python", str(BSCRIPT)], check=True)
BSCRIPT.unlink(missing_ok=True)

# Refresh README image + fig30 + report_fa.pdf
shutil.copy2(OUT_IMG, FIGS / "carrier_cutaway_photoreal_v03.png")
fig, axes = plt.subplots(1, 3, figsize=(15.6, 5.4))
for ax, (p, ttl) in zip(axes, [
    (OUT_DIR / "step2_full_hero.png",   "A) Final Product Hero Shot (ISO B.2.1 + 5° Lean)"),
    (OUT_IMG,                           "B) v03 Carrier Cutaway (Gearbox, HTD Belt, LiFePO4, PCB)"),
    (OUT_DIR / "step2_annexf_detail.png","C) Annex F 6-Magnet Breakaway & Rear Mast Detail"),
]):
    ax.imshow(mpimg.imread(str(p)))
    ax.set_title(ttl, fontsize=8.6, fontweight="bold", color="#1b365d")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.3)
fig.suptitle("Photorealistic Blender Cycles Renders — Final Fabrication-Ready ISO 19206-2 System (v03)", fontsize=11.0, fontweight="bold", color="#1b365d")
plt.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(FIGS / "fig30_photorealistic_final_product.png", dpi=210, bbox_inches="tight", facecolor="white")
plt.close(fig)

xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
for p in (1, 2):
    res = subprocess.run([xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
                         cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if res.returncode != 0:
        print(f"XeLaTeX pass {p} failed:\n" + "\n".join(res.stdout.splitlines()[-20:]))
        sys.exit(1)
print(f"SUCCESS: Updated drivetrain cutaway, fig30, README image, and report_fa.pdf!")
