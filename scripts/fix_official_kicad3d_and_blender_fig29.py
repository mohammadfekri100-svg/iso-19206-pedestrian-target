#!/usr/bin/env python3
"""
1. Link official KiCad 10 built-in 3D models (/Applications/KiCad/.../SharedSupport/3dmodels)
   directly to pt_carrier_ctrl.kicad_pcb and re-render fig28_kicad_pcb_renders.png.
2. Fix Blender 5.3.1 overexposure in fig29_electrical_in_mechanical_cad.png with proper studio
   lighting and an open cutaway carrier shell so every electrical component is crisp and clear.
"""

import math
import re
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
KC_DIR = ROOT / "electrical" / "kicad"
MOD_DIR = KC_DIR / "3dmodels"
FIGS = ROOT / "docs" / "figures"
PCB = KC_DIR / "pt_carrier_ctrl.kicad_pcb"

KICAD_3D_ROOT = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels")


def find_official_model(patterns: list[str]) -> Path | None:
    if not KICAD_3D_ROOT.exists():
        return None
    for pat in patterns:
        hits = sorted(KICAD_3D_ROOT.glob(pat))
        if hits:
            # Prefer .wrl (full color) if available, otherwise .step
            wrl = [h for h in hits if h.suffix.lower() == ".wrl"]
            return wrl[0] if wrl else hits[0]
    return None


def attach_official_kicad_3d_models():
    print(f"Searching official KiCad 10 3D library: {KICAD_3D_ROOT}")
    mapping_queries = {
        "J1": ["Connector_AMASS.3dshapes/*XT60*Vertical*.wrl", "Connector_AMASS.3dshapes/*XT60*.wrl", "Connector_AMASS.3dshapes/*XT60*.step"],
        "J2": ["Connector_AMASS.3dshapes/*XT60*Vertical*.wrl", "Connector_AMASS.3dshapes/*XT60*.wrl", "Connector_AMASS.3dshapes/*XT60*.step"],
        "F1": ["Fuse.3dshapes/*Blade*.wrl", "Fuse.3dshapes/*Fuseholder*.wrl", "Fuse.3dshapes/*Fuse*.wrl"],
        "K1": ["Relay_THT.3dshapes/*Relay_SPDT_SANYOU*.wrl", "Relay_THT.3dshapes/*Relay_SPDT*.wrl", "Relay_THT.3dshapes/*Relay*.wrl"],
        "U1": ["RF_Module.3dshapes/*ESP32-S3-WROOM-1*.wrl", "RF_Module.3dshapes/*ESP32-WROOM*.wrl", "RF_Module.3dshapes/*ESP32*.wrl"],
        "U2": ["Converter_DCDC.3dshapes/*LM2596*.wrl", "Converter_DCDC.3dshapes/*.wrl"],
        "U3": ["RF_Module.3dshapes/*SX127*.wrl", "RF_Module.3dshapes/*RFM95*.wrl", "RF_Module.3dshapes/*NRF24*.wrl"],
        "U4": ["Connector_PinHeader_2.54mm.3dshapes/*1x04*Vertical*.wrl"],
        "J3": ["Connector_JST.3dshapes/*JST_XH_B4B-XH-A*.wrl", "Connector_JST.3dshapes/*XH*4*.wrl"],
        "J4": ["Connector_JST.3dshapes/*JST_XH_B4B-XH-A*.wrl", "Connector_JST.3dshapes/*XH*4*.wrl"],
        "J5": ["Connector_JST.3dshapes/*JST_XH_B3B-XH-A*.wrl", "Connector_JST.3dshapes/*XH*3*.wrl"],
    }

    txt = PCB.read_text(encoding="utf-8")
    txt = re.sub(r'\n\s*\(model\s+"[^"]+"[\s\S]*?\)\s*(?=\n\s*\))', "", txt)

    for ref, pats in mapping_queries.items():
        official = find_official_model(pats)
        chosen = official if official else (MOD_DIR / f"{ref}.wrl").resolve()
        src_tag = "OFFICIAL KiCad" if official else "fallback .wrl"
        print(f"  {ref:<3} -> [{src_tag}] {chosen.name}")

        model_block = (
            f'\n    (model "{chosen}"\n'
            f'      (offset (xyz 0 0 0))\n'
            f'      (scale (xyz 1 1 1))\n'
            f'      (rotate (xyz 0 0 0))\n'
            f'    )'
        )
        pattern = rf'(\(footprint "PT_Lib:{ref}"[\s\S]*?)(\n  \))'
        txt, _ = re.subn(pattern, lambda m: m.group(1) + model_block + m.group(2), txt, count=1)

    PCB.write_text(txt, encoding="utf-8")

    kcli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    top_png = KC_DIR / "pt_carrier_ctrl_top.png"
    bot_png = KC_DIR / "pt_carrier_ctrl_bottom.png"
    iso_png = KC_DIR / "pt_carrier_ctrl_3d.png"

    for side, rot, out in [("top", None, top_png), ("bottom", None, bot_png), ("top", "-42,0,28", iso_png)]:
        cmd = [kcli, "pcb", "render", "--side", side, "--width", "1600", "--height", "1150",
               "--background", "opaque", "--quality", "high", "--output", str(out)]
        if rot:
            cmd.extend(["--rotate", rot])
        cmd.append(str(PCB))
        subprocess.run(cmd, check=True)

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0))
    for ax, (p, ttl) in zip(axes, [
        (top_png, "Top View — Official KiCad 3D Library Components"),
        (bot_png, "Bottom View — B.Cu Routing + Full GND Pour"),
        (iso_png, "3D Isometric Render — PT-CTRL-REV1 (100 x 70 mm, 2oz Cu)"),
    ]):
        ax.imshow(mpimg.imread(str(p)))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.2)
    fig.suptitle("KiCad 10 Official 3D Library PCB Renders — PT-CTRL-REV1", fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig28_kicad_pcb_renders.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Updated official-library PCB render -> {out_fig}")


def render_fixed_blender_fig29():
    blender_bin = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    bscript = ROOT / "scripts" / "_tmp_fix_fig29.py"
    out_iso = FIGS / "_tmp_v03_cutaway_iso.png"
    out_top = FIGS / "_tmp_v03_cutaway_top.png"

    bcode = f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
avail = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
scene.render.resolution_x = 1400
scene.render.resolution_y = 950
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"

# Balanced soft gray studio background (NO overexposure!)
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.86, 0.89, 0.93, 1.0)
bg.inputs["Strength"].default_value = 0.45

# Balanced SUN key light + gentle fill
sun_d = bpy.data.lights.new("SunKey", "SUN"); sun_d.energy = 2.4; sun_d.color = (1.0, 0.98, 0.95)
sun_o = bpy.data.objects.new("SunKey", sun_d); scene.collection.objects.link(sun_o)
sun_o.rotation_euler = (math.radians(42), math.radians(15), math.radians(-35))

fill_d = bpy.data.lights.new("SunFill", "SUN"); fill_d.energy = 0.7; fill_d.color = (0.85, 0.92, 1.0)
fill_o = bpy.data.objects.new("SunFill", fill_d); scene.collection.objects.link(fill_o)
fill_o.rotation_euler = (math.radians(55), math.radians(-20), math.radians(140))

def mat(name, rgba, rough=0.45, metal=0.1):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m

def add_box(name, loc, size, m):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size; o.data.materials.append(m); return o

def add_cyl(name, loc, r, h, rot, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

m_base  = mat("BasePlate",  (0.22, 0.25, 0.30, 1.0), 0.60, 0.15)
m_wall  = mat("ShellWall",  (0.36, 0.42, 0.50, 1.0), 0.45, 0.10)
m_rib   = mat("Rib",        (0.48, 0.53, 0.60, 1.0), 0.50, 0.15)
m_cell  = mat("LiFePO4",    (0.08, 0.52, 0.18, 1.0), 0.32, 0.25)
m_pcb   = mat("PCB",        (0.04, 0.34, 0.12, 1.0), 0.35, 0.10)
m_motor = mat("BLDC",       (0.08, 0.22, 0.55, 1.0), 0.30, 0.65)
m_foc   = mat("FOC",        (0.85, 0.34, 0.03, 1.0), 0.35, 0.35)
m_estop = mat("EStop",      (0.82, 0.06, 0.06, 1.0), 0.30, 0.10)
m_wheel = mat("Wheel",      (0.10, 0.10, 0.11, 1.0), 0.70, 0.00)
m_steel = mat("Steel",      (0.68, 0.70, 0.74, 1.0), 0.22, 0.85)
m_mag   = mat("Magnet",     (0.80, 0.10, 0.10, 1.0), 0.25, 0.75)
m_alu   = mat("Alu",        (0.62, 0.66, 0.72, 1.0), 0.28, 0.80)
m_yel   = mat("XT60",       (0.92, 0.72, 0.04, 1.0), 0.40, 0.05)
m_wire_r= mat("WireR",      (0.82, 0.08, 0.08, 1.0), 0.40, 0.00)
m_wire_b= mat("WireB",      (0.08, 0.08, 0.10, 1.0), 0.40, 0.00)

# Open-Top Cutaway Carrier Chassis (Base + Back/Left Walls + 4 Ribs)
add_box("Base", (0, 0, 0.004), (0.76, 0.52, 0.008), m_base)
add_box("WallBack", (-0.375, 0, 0.032), (0.010, 0.52, 0.056), m_wall)
add_box("WallRight", (0, 0.255, 0.032), (0.76, 0.010, 0.056), m_wall)
add_box("WallFront", (0.375, 0, 0.020), (0.010, 0.52, 0.032), m_wall)
for rx in (-0.22, -0.07, 0.08, 0.22):
    add_box(f"Rib_{{rx}}", (rx, 0, 0.013), (0.005, 0.34, 0.012), m_rib)

# 8x 32700 LiFePO4 cells (Green cylinders with silver caps)
for ix in range(4):
    for iy in (-1, 1):
        cx, cy = 0.04 + ix*0.036, iy*0.055
        add_cyl(f"Cell_{{ix}}_{{iy}}", (cx, cy, 0.025), 0.0155, 0.068, (math.pi/2, 0, 0), m_cell)
        add_cyl(f"Cap_{{ix}}_{{iy}}",  (cx, cy + 0.035, 0.025), 0.011, 0.003, (math.pi/2, 0, 0), m_steel)

# Custom PCB (100x70mm) + ESP32 shield + Blue Relay + Yellow XT60
add_box("PCB", (-0.08, 0.075, 0.022), (0.100, 0.070, 0.003), m_pcb)
add_box("ESP_Shield", (-0.062, 0.078, 0.027), (0.022, 0.024, 0.006), m_steel)
add_box("Relay", (-0.112, 0.078, 0.033), (0.020, 0.016, 0.018), m_motor)
add_box("XT60", (-0.118, 0.052, 0.028), (0.015, 0.008, 0.009), m_yel)

# 24V BLDC Motor + FOC Driver + E-Stop
add_cyl("BLDC", (-0.09, -0.065, 0.030), 0.022, 0.075, (0, math.pi/2, 0), m_motor)
add_cyl("BLDC_Shaft", (-0.045, -0.065, 0.030), 0.004, 0.025, (0, math.pi/2, 0), m_steel)
add_box("FOC", (0.00, -0.085, 0.022), (0.070, 0.050, 0.022), m_foc)
add_cyl("EStop", (-0.29, 0.11, 0.044), 0.018, 0.024, (0, 0, 0), m_estop)

# Power bus wires (Battery -> PCB -> FOC -> Motor)
add_box("Bus1", (0.00, 0.065, 0.024), (0.065, 0.005, 0.005), m_wire_r)
add_box("Bus2", (-0.035, -0.01, 0.022), (0.005, 0.145, 0.005), m_wire_r)
add_box("Bus3", (-0.045, -0.075, 0.026), (0.045, 0.005, 0.005), m_wire_b)

# 4x Wheels + Steel Axles
for wx in (-0.26, 0.26):
    add_cyl(f"Axle_{{wx}}", (wx, 0, 0.022), 0.004, 0.34, (math.pi/2, 0, 0), m_steel)
    for wy in (-0.15, 0.15):
        add_cyl(f"W_{{wx}}_{{wy}}", (wx, wy, 0.022), 0.022, 0.024, (math.pi/2, 0, 0), m_wheel)

# Annex F 6-Magnet Socket + Rear Mast
add_cyl("SocketBase", (-0.19, 0, 0.016), 0.042, 0.014, (0, 0, 0), m_alu)
for k in range(6):
    a = k * math.pi / 3.0
    add_cyl(f"Mag_{{k}}", (-0.19 + 0.028*math.cos(a), 0.028*math.sin(a), 0.025), 0.006, 0.006, (0, 0, 0), m_mag)
add_cyl("Mast", (-0.19, 0, 0.14), 0.012, 0.24, (0, 0, 0), m_rib)

cam_d = bpy.data.cameras.new("C"); cam_d.lens = 50.0
cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam); scene.camera = cam

# View 1: 3D Cutaway Isometric
cam.location = (0.68, -0.76, 0.54)
cam.rotation_euler = (Vector((-0.02, 0.0, 0.04)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = r"{out_iso}"
bpy.ops.render.render(write_still=True)

# View 2: Top Internal Packaging View
cam.location = (0.0, -0.01, 1.05)
cam.rotation_euler = (Vector((0.0, 0.0, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = r"{out_top}"
bpy.ops.render.render(write_still=True)
"""
    bscript.write_text(bcode, encoding="utf-8")
    subprocess.run([blender_bin, "--background", "--python", str(bscript)], check=True, stdout=subprocess.DEVNULL)
    bscript.unlink(missing_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.4))
    axes[0].imshow(mpimg.imread(str(out_iso)))
    axes[0].set_title("3D Cutaway View: Electrical Packaging Inside v03 Carrier Chassis", fontsize=9.2, fontweight="bold", color="#1b365d")
    axes[1].imshow(mpimg.imread(str(out_top)))
    axes[1].set_title("Top Internal View: 8x LiFePO4 (Green), PCB, BLDC (Blue), FOC (Orange), E-Stop (Red)", fontsize=8.9, fontweight="bold", color="#1b365d")
    for ax in axes:
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.3)

    fig.suptitle("Blender 5.3.1 Graphic Integration: Electrical Subsystems Mounted Inside v03 Mechanical Chassis", fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig29_electrical_in_mechanical_cad.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    out_iso.unlink(missing_ok=True); out_top.unlink(missing_ok=True)
    print(f"SUCCESS: Fixed crisp Blender cutaway render -> {out_fig}")


if __name__ == "__main__":
    attach_official_kicad_3d_models()
    render_fixed_blender_fig29()
