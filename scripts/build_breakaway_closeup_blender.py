#!/usr/bin/env python3
"""Blender 5.3.1 high-detail studio exploded view of the Annex F 6-magnet breakaway socket."""

import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "blender"
OUT_DIR.mkdir(parents=True, exist_ok=True)
BLEND_OUT = OUT_DIR / "breakaway_socket_exploded.blend"
PNG_OUT = OUT_DIR / "breakaway_socket_exploded.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def make_mat(name, rgba, metallic=0.0, roughness=0.35):
    m = bpy.data.materials.new(name=name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return m


mat_alu_dark = make_mat("Alu_Anodized_Dark", (0.12, 0.15, 0.19, 1.0), metallic=0.88, roughness=0.30)
mat_alu_light = make_mat("Alu_6061_Machined", (0.72, 0.75, 0.80, 1.0), metallic=0.88, roughness=0.24)
mat_steel = make_mat("Steel_Strike_Plate", (0.42, 0.45, 0.49, 1.0), metallic=0.95, roughness=0.20)
mat_magnet = make_mat("Magnet_N52_Nickel", (0.86, 0.89, 0.93, 1.0), metallic=0.98, roughness=0.10)
mat_brass = make_mat("Brass_Taper_Pin", (0.88, 0.64, 0.16, 1.0), metallic=0.94, roughness=0.20)
mat_bolt = make_mat("Steel_M5_Bolt", (0.18, 0.20, 0.22, 1.0), metallic=0.92, roughness=0.25)
mat_ptfe = make_mat("PTFE_Film_025mm", (0.95, 0.97, 0.99, 1.0), metallic=0.0, roughness=0.45)
mat_hall = make_mat("Hall_Sensor_PCB", (0.08, 0.48, 0.18, 1.0), metallic=0.10, roughness=0.35)
mat_mast = make_mat("Carbon_Mast", (0.06, 0.07, 0.08, 1.0), metallic=0.25, roughness=0.32)
mat_axis = make_mat("Explode_Axis", (0.65, 0.70, 0.78, 1.0), metallic=0.0, roughness=0.60)


def add_bevel(obj, width=0.0008, segments=2):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments


def add_cyl(name, r, h, z, mat, x=0.0, y=0.0, verts=72, bevel=0.0008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(x, y, z))
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel(obj, width=bevel)
    return obj


def add_cone(name, r1, r2, h, z, mat, x=0.0, y=0.0, verts=48):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=(x, y, z))
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


R_PIVOT = 0.065   # 65 mm outer flange radius
R_PITCH = 0.045   # 45 mm magnet pitch circle
R_MAG = 0.010     # D20 mm N52 magnet
H_MAG = 0.008     # 8 mm magnet height

# 1. Carrier Base Flange (Z = 0.000 .. 0.014)
add_cyl("Carrier_Base_Flange", R_PIVOT, 0.014, 0.007, mat_alu_dark, bevel=0.0012)
# Recessed magnet pocket collars + M5 mounting bolts on base flange
for i in range(6):
    ang = math.radians(i * 60.0 + 30.0)
    mx, my = R_PITCH * math.cos(ang), R_PITCH * math.sin(ang)
    add_cyl(f"Magnet_Pocket_Ring_{i+1}", R_MAG + 0.0018, 0.003, 0.0155, mat_alu_light, x=mx, y=my, bevel=0.0004)
    # Exploded N52 Magnet (clear gap above base, Z = 0.042)
    add_cyl(f"Magnet_N52_{i+1}", R_MAG, H_MAG, 0.042, mat_magnet, x=mx, y=my, bevel=0.0006)
    # M5 socket-head bolts between magnets
    bang = math.radians(i * 60.0)
    bx, by = 0.056 * math.cos(bang), 0.056 * math.sin(bang)
    add_cyl(f"M5_Bolt_Base_{i+1}", 0.0042, 0.005, 0.0165, mat_bolt, x=bx, y=by, verts=24, bevel=0.0004)

# 2. Two 35-deg Tapered Brass Dowel Pins (X = +/- 32 mm)
for idx, sgn in enumerate((-1.0, 1.0), 1):
    px = sgn * 0.032
    add_cyl(f"Pin_Base_Collar_{idx}", 0.007, 0.004, 0.016, mat_alu_light, x=px, bevel=0.0004)
    add_cyl(f"Pin_Shank_{idx}", 0.005, 0.012, 0.022, mat_brass, x=px, bevel=0.0003)
    add_cone(f"Pin_Taper35_{idx}", 0.005, 0.0014, 0.007, 0.0315, mat_brass, x=px)
    # Guide axis line showing alignment to upper plate
    add_cyl(f"Pin_Axis_{idx}", 0.0004, 0.135, 0.095, mat_axis, x=px, verts=12, bevel=0.0)

# 3. Hall-Effect Breakaway Sensor Module on carrier flange front edge
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -R_PIVOT + 0.010, 0.017))
hall = bpy.context.active_object
hall.name = "Hall_Sensor_Module"
hall.scale = (0.015, 0.011, 0.0045)
hall.data.materials.append(mat_hall)
add_bevel(hall, width=0.0004)

# 4. Thin PTFE 0.25mm Protective Film (Exploded, Z = 0.082)
add_cyl("PTFE_Gap_Film_025mm", R_PIVOT - 0.002, 0.0014, 0.082, mat_ptfe, bevel=0.0002)

# 5. Steel Strike Plate + Matching Tapered Pin Bushings (Exploded, Z = 0.114)
add_cyl("Steel_Strike_Plate", R_PIVOT - 0.003, 0.006, 0.114, mat_steel, bevel=0.0008)
for idx, sgn in enumerate((-1.0, 1.0), 1):
    add_cyl(f"Upper_Pin_Bushing_{idx}", 0.0065, 0.007, 0.114, mat_brass, x=sgn * 0.032, bevel=0.0004)

# 6. Upper Dummy Mast Flange + Clamping Collar + Hollow Carbon Mast (Exploded, Z = 0.156+)
add_cyl("Upper_Mast_Flange", R_PIVOT, 0.011, 0.156, mat_alu_light, bevel=0.0012)
for i in range(6):
    bang = math.radians(i * 60.0)
    bx, by = 0.056 * math.cos(bang), 0.056 * math.sin(bang)
    add_cyl(f"M5_Bolt_Top_{i+1}", 0.0042, 0.005, 0.164, mat_bolt, x=bx, y=by, verts=24, bevel=0.0004)

add_cyl("Mast_Clamping_Collar", 0.024, 0.024, 0.173, mat_alu_dark, bevel=0.0010)
add_cyl("Hollow_Carbon_Mast", 0.016, 0.080, 0.220, mat_mast, bevel=0.0006)

# Clean bright engineering studio world
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.94, 0.95, 0.97, 1.0)
    bg.inputs[1].default_value = 0.85

for name, loc, energy, size in [
    ("Key_Light", (0.45, -0.45, 0.55), 35.0, 0.35),
    ("Fill_Light", (-0.45, -0.30, 0.35), 18.0, 0.40),
    ("Rim_Light", (0.0, 0.50, 0.40), 22.0, 0.35),
]:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    scene.collection.objects.link(lobj)
    lobj.location = loc
    lobj.rotation_euler = (Vector((0.0, 0.0, 0.115)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# Wider isometric camera framing the entire exploded stack with margin
cdata = bpy.data.cameras.new("Closeup_Cam")
cobj = bpy.data.objects.new("Closeup_Cam", cdata)
scene.collection.objects.link(cobj)
cobj.location = (0.36, -0.36, 0.26)
cobj.rotation_euler = (Vector((0.0, 0.0, 0.112)) - cobj.location).to_track_quat("-Z", "Y").to_euler()
cdata.lens = 50.0
scene.camera = cobj

avail = {it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else next(iter(avail))
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(PNG_OUT)

bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
bpy.ops.render.render(write_still=True)
print(f"Saved upgraded exploded render -> {PNG_OUT}")
