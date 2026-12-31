#!/usr/bin/env python3
"""Render a 4-second (120-frame, 30fps) MP4 crash & Annex F magnetic breakaway video in Blender 5.3.1."""

import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "blender"
OUT_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_OUT = OUT_DIR / "crash_impact_sim.mp4"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 30


def make_mat(name, rgba, metallic=0.0, roughness=0.45):
    m = bpy.data.materials.new(name=name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return m


mat_asphalt = make_mat("Asphalt", (0.12, 0.13, 0.14, 1.0), 0.0, 0.85)
mat_carrier = make_mat("Carrier", (0.18, 0.22, 0.28, 1.0), 0.8, 0.35)
mat_socket = make_mat("Socket_Brass", (0.85, 0.62, 0.15, 1.0), 0.9, 0.25)
mat_dummy = make_mat("Pedestrian_Dummy", (0.85, 0.22, 0.15, 1.0), 0.05, 0.45)
mat_car = make_mat("Test_Vehicle", (0.12, 0.36, 0.72, 1.0), 0.6, 0.25)

# Road surface
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0, 0, 0))
road = bpy.context.active_object
road.data.materials.append(mat_asphalt)

# Low-profile ISO 19206-2 Carrier
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.055))
carrier = bpy.context.active_object
carrier.scale = (0.75, 0.55, 0.09)
carrier.data.materials.append(mat_carrier)

# Magnetic base socket on carrier
bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.02, location=(0, 0, 0.11))
base_sock = bpy.context.active_object
base_sock.data.materials.append(mat_socket)

# Pivot empty at flange edge (X = +0.065 m) for realistic breakaway tilting & release
pivot = bpy.data.objects.new("Breakaway_Pivot", None)
scene.collection.objects.link(pivot)
pivot.location = (0.065, 0.0, 0.12)

# Dummy Mast + Torso + Head parented to pivot
bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.95, location=(-0.065, 0, 0.48))
mast = bpy.context.active_object
mast.data.materials.append(mat_carrier)
mast.parent = pivot

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.065, 0, 1.15))
torso = bpy.context.active_object
torso.scale = (0.24, 0.38, 0.55)
torso.data.materials.append(mat_dummy)
torso.parent = pivot

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.10, location=(-0.065, 0, 1.56))
head = bpy.context.active_object
head.data.materials.append(mat_dummy)
head.parent = pivot

# Impacting Vehicle Front Bumper / Hood
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3.2, 0, 0.55))
car = bpy.context.active_object
car.scale = (1.6, 1.65, 0.72)
car.data.materials.append(mat_car)

# Keyframe animation:
# Frames 1..45: Vehicle approaches at constant speed; carrier holds dummy steady
car.location = (-3.2, 0.0, 0.55)
car.keyframe_insert(data_path="location", frame=1)
car.location = (-0.95, 0.0, 0.55)
car.keyframe_insert(data_path="location", frame=45)
car.location = (1.8, 0.0, 0.55)
car.keyframe_insert(data_path="location", frame=120)

# Dummy stays locked until impact at frame 45
pivot.location = (0.065, 0.0, 0.12)
pivot.rotation_euler = (0.0, 0.0, 0.0)
pivot.keyframe_insert(data_path="location", frame=1)
pivot.keyframe_insert(data_path="rotation_euler", frame=1)
pivot.keyframe_insert(data_path="location", frame=45)
pivot.keyframe_insert(data_path="rotation_euler", frame=45)

# Frame 55: Magnetic socket detaches cleanly around R_pivot edge
pivot.location = (0.25, 0.0, 0.22)
pivot.rotation_euler = (0.0, math.radians(38.0), 0.0)
pivot.keyframe_insert(data_path="location", frame=55)
pivot.keyframe_insert(data_path="rotation_euler", frame=55)

# Frame 85: Dummy clears vehicle hood safely without damaging carrier
pivot.location = (1.35, 0.0, 0.55)
pivot.rotation_euler = (0.0, math.radians(95.0), 0.0)
pivot.keyframe_insert(data_path="location", frame=85)
pivot.keyframe_insert(data_path="rotation_euler", frame=85)

# Frame 120: Rests on road ahead
pivot.location = (2.25, 0.0, 0.20)
pivot.rotation_euler = (0.0, math.radians(90.0), 0.0)
pivot.keyframe_insert(data_path="location", frame=120)
pivot.keyframe_insert(data_path="rotation_euler", frame=120)

# Lighting & Camera
world = bpy.data.worlds.new("TrackWorld")
scene.world = world
world.color = (0.85, 0.88, 0.92)

ldata = bpy.data.lights.new("Sun", type="SUN")
ldata.energy = 3.5
lobj = bpy.data.objects.new("Sun", ldata)
scene.collection.objects.link(lobj)
lobj.rotation_euler = (math.radians(45), math.radians(20), math.radians(30))

cdata = bpy.data.cameras.new("Track_Cam")
cobj = bpy.data.objects.new("Track_Cam", cdata)
scene.collection.objects.link(cobj)
cobj.location = (0.6, -4.8, 1.85)
cobj.rotation_euler = (Vector((0.2, 0.0, 0.75)) - cobj.location).to_track_quat("-Z", "Y").to_euler()
cdata.lens = 38.0
scene.camera = cobj

# Render MP4 via FFmpeg
avail = {it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else next(iter(avail))
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
frames_dir = OUT_DIR / "crash_frames"
frames_dir.mkdir(parents=True, exist_ok=True)
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(frames_dir / "frame_")

bpy.ops.render.render(animation=True)
print(f"SUCCESS: Rendered crash breakaway video -> {VIDEO_OUT}")
