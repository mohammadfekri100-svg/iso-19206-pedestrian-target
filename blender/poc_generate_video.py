import bpy
import math
import os
import time

# ۱. پاکسازی صحنه پیش‌فرض
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# انتخاب خودکار موتور Eevee (سازگار با Blender 4.x و 5.x)
available_engines = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
if 'BLENDER_EEVEE_NEXT' in available_engines:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
elif 'BLENDER_EEVEE' in available_engines:
    scene.render.engine = 'BLENDER_EEVEE'

scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.fps = 30
duration_sec = 3.0
total_frames = int(duration_sec * scene.render.fps)
scene.frame_start = 1
scene.frame_end = total_frames

# خروجی اتمیک به‌صورت توالی PNG
frames_dir = os.path.abspath("media/poc_frames")
os.makedirs(frames_dir, exist_ok=True)
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.use_file_extension = False

# ۲. پس‌زمینه آسمان روز (برای کنتراست مناسب با لباس مشکی)
world = bpy.data.worlds.new("DaylightWorld")
scene.world = world
if world.node_tree is None:
    world.use_nodes = True
if world.node_tree:
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.55, 0.72, 0.92, 1.0)
        bg.inputs["Strength"].default_value = 1.0

# تابع ساخت متریال رنگی (سازگار با Blender 4.x و 5.x)
def make_mat(name, rgba):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
    return mat

mat_road  = make_mat("Road", (0.12, 0.12, 0.14, 1))
mat_line  = make_mat("Line", (0.92, 0.92, 0.92, 1))
mat_shirt = make_mat("BlackShirt", (0.05, 0.05, 0.05, 1))  # تی‌شرت مشکی استاندارد
mat_pants = make_mat("BluePants", (0.08, 0.18, 0.45, 1))   # شلوار آبی استاندارد
mat_skin  = make_mat("Skin", (0.80, 0.62, 0.50, 1))

# ۳. ساخت جاده و نور خورشید
bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 15, 0))
road = bpy.context.active_object
road.data.materials.append(mat_road)

for y_pos in range(-5, 45, 4):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y_pos, 0.01))
    line = bpy.context.active_object
    line.scale = (0.15, 1.5, 1)
    line.data.materials.append(mat_line)

bpy.ops.object.light_add(type='SUN', location=(5, -5, 15))
sun = bpy.context.active_object
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(35), math.radians(15), 0)

# ۴. ساخت آدمک مفصلی ۱.۸ متری (با پیوت روی مفاصل)
def create_part(name, scale, offset_z, mat, parent=None, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, offset_z))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj

pelvis = create_part("Pelvis", (0.34, 0.22, 0.16), 0, mat_pants, loc=(-2.2, 0, 0.92))
torso  = create_part("Torso",  (0.42, 0.24, 0.52), 0.26, mat_shirt, parent=pelvis, loc=(0, 0, 0.08))
head   = create_part("Head",   (0.20, 0.22, 0.24), 0.14, mat_skin,  parent=torso,  loc=(0, 0, 0.54))

thigh_R = create_part("Thigh_R", (0.14, 0.14, 0.45), -0.225, mat_pants, parent=pelvis, loc=(0.10, 0, -0.02))
shin_R  = create_part("Shin_R",  (0.11, 0.11, 0.45), -0.225, mat_pants, parent=thigh_R, loc=(0, 0, -0.45))

thigh_L = create_part("Thigh_L", (0.14, 0.14, 0.45), -0.225, mat_pants, parent=pelvis, loc=(-0.10, 0, -0.02))
shin_L  = create_part("Shin_L",  (0.11, 0.11, 0.45), -0.225, mat_pants, parent=thigh_L, loc=(0, 0, -0.45))

arm_R = create_part("Arm_R", (0.10, 0.10, 0.58), -0.29, mat_shirt, parent=torso, loc=(0.27, 0, 0.48))
arm_L = create_part("Arm_L", (0.10, 0.10, 0.58), -0.29, mat_shirt, parent=torso, loc=(-0.27, 0, 0.48))

# چرخش آدمک برای عبور عرضی (در راستای محور +X)
pelvis.rotation_euler.z = math.radians(-90)

# ۵. دوربین خودرو (فاصله کانونی 35mm، ارتفاع 1.3m)
bpy.ops.object.camera_add(location=(0, -30.0, 1.3))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.lens = 35
scene.camera = cam

# ۶. انیمیشن‌سازی پارامتریک
v_ped = 5.0 / 3.6      # سرعت عابر: 5 km/h
v_car = 36.0 / 3.6     # سرعت خودرو: 36 km/h (10 m/s)
stride_len = 1.3       # طول گام کامل

for f in range(1, total_frames + 1):
    t = (f - 1) / scene.render.fps

    pelvis.location.x = -2.2 + v_ped * t
    pelvis.keyframe_insert("location", frame=f)

    phase = 2 * math.pi * ((v_ped * t) / stride_len)

    thigh_R.rotation_euler.x = math.radians(28 * math.sin(phase))
    shin_R.rotation_euler.x  = math.radians(-35 * max(0, math.sin(phase - 0.6)))

    thigh_L.rotation_euler.x = math.radians(28 * math.sin(phase + math.pi))
    shin_L.rotation_euler.x  = math.radians(-35 * max(0, math.sin(phase + math.pi - 0.6)))

    arm_R.rotation_euler.x = math.radians(22 * math.sin(phase + math.pi))
    arm_L.rotation_euler.x = math.radians(22 * math.sin(phase))

    for part in [thigh_R, shin_R, thigh_L, shin_L, arm_R, arm_L]:
        part.keyframe_insert("rotation_euler", frame=f)

    cam.location.y = -30.0 + v_car * t
    cam.keyframe_insert("location", frame=f)

# ۷. رندر اتمیک فریم‌به‌فریم با نوار پیشرفت
def print_progress(done, total, skipped, start_time):
    pct = (done / total) * 100
    bar_len = 28
    filled = int(bar_len * done // total)
    bar = "█" * filled + "░" * (bar_len - filled)
    elapsed = time.time() - start_time
    rendered_now = done - skipped
    eta_str = f"{(elapsed / rendered_now) * (total - done):5.1f}s" if rendered_now > 0 else " --.-s"
    print(
        f"[PoC] [{bar}] {done:3d}/{total} ({pct:5.1f}%) | "
        f"Elapsed: {elapsed:5.1f}s | ETA: {eta_str} | Skipped: {skipped}",
        flush=True,
    )

print(f"Rendering {total_frames} frames atomically to: {frames_dir}", flush=True)
t0 = time.time()
skipped = 0

for f in range(1, total_frames + 1):
    final_path = os.path.join(frames_dir, f"frame_{f:04d}.png")
    if os.path.exists(final_path):
        skipped += 1
        print_progress(f, total_frames, skipped, t0)
        continue

    tmp_path = os.path.join(frames_dir, f".tmp_frame_{f:04d}.png")
    scene.frame_set(f)
    scene.render.filepath = tmp_path
    bpy.ops.render.render(write_still=True)
    os.replace(tmp_path, final_path)
    print_progress(f, total_frames, skipped, t0)

print(f"\nDONE! {total_frames} PNG frames ready in: {frames_dir}", flush=True)
