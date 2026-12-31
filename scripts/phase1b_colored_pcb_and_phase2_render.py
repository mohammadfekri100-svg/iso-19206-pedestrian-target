#!/usr/bin/env python3
"""
Phase 1b + Phase 2:
1. Generate full-color VRML 2.0 (.wrl) 3D models for all 11 PCB components (realistic colors & metallic shields),
   attach them to electrical/kicad/pt_carrier_ctrl.kicad_pcb, and re-render fig28_kicad_pcb_renders.png via KiCad 10.
2. Render high-resolution Blender 5.3.1 cutaway & isometric views of the electrical components
   (8x 32700 LiFePO4 cells, colored PCB, 24V BLDC motor, FOC driver, E-Stop, 6-magnet Annex F socket)
   mounted inside the v03 mechanical carrier -> docs/figures/fig29_electrical_in_mechanical_cad.png.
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
MOD_DIR.mkdir(parents=True, exist_ok=True)

# KiCad VRML unit is 1 unit = 2.54 mm (0.1 inch)
MM = 1.0 / 2.54


def vrml_box(cx, cy, cz, sx, sy, sz, rgb, metal=0.1, rough=0.4):
    r, g, b = rgb
    return f"""Transform {{
  translation {cx*MM:.4f} {cy*MM:.4f} {cz*MM:.4f}
  children [
    Shape {{
      appearance Appearance {{
        material Material {{
          diffuseColor {r:.3f} {g:.3f} {b:.3f}
          specularColor {0.2+0.7*metal:.3f} {0.2+0.7*metal:.3f} {0.2+0.7*metal:.3f}
          shininess {max(0.05, 1.0-rough):.2f}
        }}
      }}
      geometry Box {{ size {sx*MM:.4f} {sy*MM:.4f} {sz*MM:.4f} }}
    }}
  ]
}}
"""


def vrml_cyl(cx, cy, cz, radius, height, rgb, metal=0.2, rough=0.3):
    r, g, b = rgb
    # VRML Cylinder axis is Y; rotate 90 deg around X to align with Z
    return f"""Transform {{
  translation {cx*MM:.4f} {cy*MM:.4f} {cz*MM:.4f}
  rotation 1 0 0 1.5708
  children [
    Shape {{
      appearance Appearance {{
        material Material {{
          diffuseColor {r:.3f} {g:.3f} {b:.3f}
          specularColor {0.2+0.7*metal:.3f} {0.2+0.7*metal:.3f} {0.2+0.7*metal:.3f}
          shininess {max(0.05, 1.0-rough):.2f}
        }}
      }}
      geometry Cylinder {{ radius {radius*MM:.4f} height {height*MM:.4f} }}
    }}
  ]
}}
"""


def build_colored_wrl_models():
    YELLOW = (0.95, 0.78, 0.05)
    GOLD = (0.88, 0.70, 0.18)
    RED = (0.82, 0.12, 0.12)
    BLUE = (0.10, 0.34, 0.72)
    DARK_PCB = (0.10, 0.12, 0.14)
    BLUE_PCB = (0.08, 0.25, 0.55)
    PURPLE_PCB = (0.36, 0.14, 0.48)
    TEAL_PCB = (0.05, 0.42, 0.44)
    SILVER = (0.78, 0.80, 0.83)
    WHITE = (0.93, 0.93, 0.91)
    BLACK = (0.14, 0.14, 0.15)

    parts_wrl = {
        "J1": vrml_box(0, 0, 4.2, 15.5, 8.1, 8.4, YELLOW, 0.05, 0.5)
              + vrml_cyl(-3.6, 0, 8.8, 1.8, 2.6, GOLD, 0.9, 0.2)
              + vrml_cyl(3.6, 0, 8.8, 1.8, 2.6, GOLD, 0.9, 0.2),
        "J2": vrml_box(0, 0, 4.2, 15.5, 8.1, 8.4, YELLOW, 0.05, 0.5)
              + vrml_cyl(-3.6, 0, 8.8, 1.8, 2.6, GOLD, 0.9, 0.2)
              + vrml_cyl(3.6, 0, 8.8, 1.8, 2.6, GOLD, 0.9, 0.2),
        "F1": vrml_box(0, 0, 4.5, 19.0, 6.2, 9.0, BLACK, 0.05, 0.6)
              + vrml_box(0, 0, 11.0, 18.5, 4.8, 4.5, RED, 0.1, 0.4),
        "K1": vrml_box(0, 0, 9.5, 20.5, 16.0, 19.0, BLUE, 0.1, 0.35)
              + vrml_box(0, 0, 19.1, 16.0, 11.0, 0.3, WHITE, 0.0, 0.8),
        "U2": vrml_box(0, 0, 1.2, 34.0, 12.0, 2.0, BLUE_PCB, 0.1, 0.4)
              + vrml_cyl(-10.0, 0, 5.5, 3.8, 7.0, BLACK, 0.2, 0.3)
              + vrml_cyl(-10.0, 0, 9.1, 3.2, 0.3, SILVER, 0.9, 0.2)
              + vrml_box(1.5, 0, 5.0, 7.5, 7.5, 6.0, BLACK, 0.1, 0.5)
              + vrml_cyl(11.0, 0, 5.2, 3.4, 6.5, BLACK, 0.2, 0.3)
              + vrml_cyl(11.0, 0, 8.5, 2.8, 0.3, SILVER, 0.9, 0.2),
        "U1": vrml_box(0, 0, 2.5, 24.0, 26.0, 1.6, DARK_PCB, 0.1, 0.4)
              + vrml_box(0, -3.5, 5.0, 18.0, 16.0, 3.2, SILVER, 0.9, 0.2)
              + vrml_box(0, 11.0, 4.5, 9.0, 4.8, 3.2, SILVER, 0.85, 0.25)
              + vrml_box(-7.5, 8.0, 3.9, 3.0, 2.0, 1.2, WHITE, 0.1, 0.5)
              + vrml_box(7.5, 8.0, 3.9, 3.0, 2.0, 1.2, WHITE, 0.1, 0.5),
        "U3": vrml_box(0, 0, 2.5, 12.0, 14.0, 1.6, TEAL_PCB, 0.1, 0.4)
              + vrml_box(0, 0, 4.8, 9.0, 10.0, 2.8, SILVER, 0.9, 0.2),
        "U4": vrml_box(0, 0, 2.5, 12.0, 14.0, 1.6, PURPLE_PCB, 0.1, 0.4)
              + vrml_box(0, 0, 3.8, 4.0, 4.0, 1.0, BLACK, 0.1, 0.4),
        "J3": vrml_box(0, 0, 3.5, 12.5, 5.8, 7.0, WHITE, 0.05, 0.5),
        "J4": vrml_box(0, 0, 3.5, 12.5, 5.8, 7.0, WHITE, 0.05, 0.5),
        "J5": vrml_box(0, 0, 3.5, 10.0, 5.8, 7.0, WHITE, 0.05, 0.5),
    }

    for ref, body in parts_wrl.items():
        (MOD_DIR / f"{ref}.wrl").write_text("#VRML V2.0 utf8\n" + body, encoding="utf-8")

    # Point .kicad_pcb to .wrl colored models
    txt = PCB.read_text(encoding="utf-8")
    txt = re.sub(r'\.step"', '.wrl"', txt)
    PCB.write_text(txt, encoding="utf-8")
    print("Generated 11 full-color VRML (.wrl) models and linked to pt_carrier_ctrl.kicad_pcb")


def rerender_kicad_fig28():
    kcli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    top_png = KC_DIR / "pt_carrier_ctrl_top.png"
    bot_png = KC_DIR / "pt_carrier_ctrl_bottom.png"
    iso_png = KC_DIR / "pt_carrier_ctrl_3d.png"

    for side, rot, out in [
        ("top", None, top_png),
        ("bottom", None, bot_png),
        ("top", "-42,0,28", iso_png),
    ]:
        cmd = [kcli, "pcb", "render", "--side", side, "--width", "1600", "--height", "1150",
               "--background", "opaque", "--quality", "high", "--output", str(out)]
        if rot:
            cmd.extend(["--rotate", rot])
        cmd.append(str(PCB))
        subprocess.run(cmd, check=True)

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0))
    panels = [
        (top_png, "Top View — Full-Color 3D Components (F.Cu + Silkscreen)"),
        (bot_png, "Bottom View — B.Cu Routing + Full GND Copper Pour"),
        (iso_png, "3D Isometric Render — PT-CTRL-REV1 (100 x 70 mm, 2oz Cu)"),
    ]
    for ax, (p, ttl) in zip(axes, panels):
        ax.imshow(mpimg.imread(str(p)))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.2)
    fig.suptitle("KiCad 10 Full-Color 3D PCB Renders — PT-CTRL-REV1 (Ready for Fabrication)", fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig28_kicad_pcb_renders.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Updated colored PCB render -> {out_fig}")


def render_phase2_blender_electrical_in_cad():
    blender_bin = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    bscript = ROOT / "scripts" / "_tmp_render_elec_in_cad.py"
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

# Studio white background
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.96, 0.97, 0.99, 1.0)
bg.inputs["Strength"].default_value = 1.0

def mat(name, rgba, rough=0.45, metal=0.1, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"): m.blend_method = "BLEND"
    return m

def add_box(name, loc, size, m):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size; o.data.materials.append(m); return o

def add_cyl(name, loc, r, h, rot, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

# Studio lighting
for loc, en in [((1.2, -1.2, 1.8), 600), ((-1.2, 1.0, 1.2), 300)]:
    ld = bpy.data.lights.new("L", "AREA"); ld.energy = en; ld.size = 1.5
    lo = bpy.data.objects.new("L", ld); scene.collection.objects.link(lo)
    lo.location = loc; lo.rotation_euler = (Vector((0,0,0.03)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

m_shell = mat("ShellGlass", (0.55, 0.65, 0.78, 1.0), 0.25, 0.1, alpha=0.22)
m_base  = mat("BasePlate",  (0.28, 0.32, 0.38, 1.0), 0.6, 0.2)
m_rib   = mat("Rib",        (0.42, 0.48, 0.56, 1.0), 0.5, 0.2)
m_cell  = mat("LiFePO4",    (0.10, 0.58, 0.22, 1.0), 0.3, 0.3)
m_pcb   = mat("PCB",        (0.08, 0.36, 0.14, 1.0), 0.35, 0.1)
m_motor = mat("BLDC",       (0.12, 0.26, 0.52, 1.0), 0.3, 0.7)
m_foc   = mat("FOC",        (0.85, 0.36, 0.04, 1.0), 0.35, 0.4)
m_estop = mat("EStop",      (0.85, 0.08, 0.08, 1.0), 0.3, 0.1)
m_wheel = mat("Wheel",      (0.12, 0.12, 0.13, 1.0), 0.7, 0.0)
m_steel = mat("Steel",      (0.75, 0.77, 0.80, 1.0), 0.2, 0.9)
m_mag   = mat("Magnet",     (0.80, 0.12, 0.12, 1.0), 0.25, 0.8)
m_alu   = mat("Alu",        (0.70, 0.74, 0.79, 1.0), 0.25, 0.85)
m_wire_r= mat("WireR",      (0.85, 0.10, 0.10, 1.0), 0.4, 0.0)
m_wire_b= mat("WireB",      (0.10, 0.10, 0.12, 1.0), 0.4, 0.0)

# Carrier base plate + 4 structural ribs + translucent top shell
add_box("Base", (0, 0, 0.003), (0.76, 0.52, 0.006), m_base)
for rx in (-0.22, -0.07, 0.08, 0.22):
    add_box(f"Rib_{{rx}}", (rx, 0, 0.014), (0.005, 0.34, 0.016), m_rib)
add_box("ShellTop", (0, 0, 0.036), (0.74, 0.46, 0.060), m_shell)

# 8x 32700 LiFePO4 cells
for ix in range(4):
    for iy in (-1, 1):
        add_cyl(f"Cell_{{ix}}_{{iy}}", (0.04 + ix*0.036, iy*0.055, 0.025), 0.016, 0.070, (math.pi/2, 0, 0), m_cell)

# Custom PCB (100x70mm) + ESP32 shield + Blue Relay + Yellow XT60
add_box("PCB", (-0.08, 0.075, 0.022), (0.100, 0.070, 0.004), m_pcb)
add_box("ESP_Shield", (-0.064, 0.075, 0.027), (0.022, 0.024, 0.006), m_steel)
add_box("Relay", (-0.112, 0.075, 0.032), (0.020, 0.016, 0.018), m_motor)

# 24V BLDC Motor + FOC Driver + E-Stop
add_cyl("BLDC", (-0.09, -0.065, 0.030), 0.022, 0.075, (0, math.pi/2, 0), m_motor)
add_box("FOC", (0.00, -0.085, 0.022), (0.070, 0.050, 0.022), m_foc)
add_cyl("EStop", (-0.29, 0.11, 0.048), 0.018, 0.024, (0, 0, 0), m_estop)

# Power bus wires (Battery -> PCB -> FOC -> Motor)
add_box("Bus1", (0.00, 0.065, 0.024), (0.06, 0.005, 0.005), m_wire_r)
add_box("Bus2", (-0.04, -0.01, 0.022), (0.005, 0.14, 0.005), m_wire_r)
add_box("Bus3", (-0.045, -0.075, 0.026), (0.04, 0.005, 0.005), m_wire_b)

# 4x Wheels + Steel Axles
for wx in (-0.26, 0.26):
    add_cyl(f"Axle_{{wx}}", (wx, 0, 0.022), 0.004, 0.34, (math.pi/2, 0, 0), m_steel)
    for wy in (-0.15, 0.15):
        add_cyl(f"W_{{wx}}_{{wy}}", (wx, wy, 0.022), 0.022, 0.024, (math.pi/2, 0, 0), m_wheel)

# Annex F 6-Magnet Socket + Rear Mast
add_cyl("SocketBase", (-0.19, 0, 0.071), 0.042, 0.012, (0, 0, 0), m_alu)
for k in range(6):
    a = k * math.pi / 3.0
    add_cyl(f"Mag_{{k}}", (-0.19 + 0.028*math.cos(a), 0.028*math.sin(a), 0.078), 0.006, 0.005, (0, 0, 0), m_mag)
add_cyl("Mast", (-0.19, 0, 0.22), 0.012, 0.30, (0, 0, 0), m_rib)

cam_d = bpy.data.cameras.new("C"); cam_d.lens = 50.0
cam = bpy.data.objects.new("C", cam_d); scene.collection.objects.link(cam); scene.camera = cam

# View 1: 3D Cutaway Isometric
cam.location = (0.72, -0.78, 0.56)
cam.rotation_euler = (Vector((-0.02, 0.0, 0.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = r"{out_iso}"
bpy.ops.render.render(write_still=True)

# View 2: Top Internal Packaging View
cam.location = (0.0, -0.02, 1.05)
cam.rotation_euler = (Vector((0.0, 0.0, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = r"{out_top}"
bpy.ops.render.render(write_still=True)
"""
    bscript.write_text(bcode, encoding="utf-8")
    subprocess.run([blender_bin, "--background", "--python", str(bscript)], check=True, stdout=subprocess.DEVNULL)
    bscript.unlink(missing_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.4))
    axes[0].imshow(mpimg.imread(str(out_iso)))
    axes[0].set_title("3D Cutaway View: Electrical Packaging Inside v03 Hollow Carrier (z < 52 mm)", fontsize=9.2, fontweight="bold", color="#1b365d")
    axes[1].imshow(mpimg.imread(str(out_top)))
    axes[1].set_title("Top X-Ray View: 8x 32700 LiFePO4 (Green), PCB, BLDC (Blue), FOC (Orange), E-Stop (Red)", fontsize=9.0, fontweight="bold", color="#1b365d")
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
    print(f"SUCCESS: Phase 2 graphic integration render saved -> {out_fig}")


if __name__ == "__main__":
    build_colored_wrl_models()
    rerender_kicad_fig28()
    render_phase2_blender_electrical_in_cad()
