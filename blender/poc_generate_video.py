import bpy
import math
import os

# ۱. پاکسازی صحنه پیش‌فرض
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# تنظیمات رندر (سریع برای PoC روی مک‌بوک)
scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items else 'BLENDER_EEVEE'
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.fps = 30
duration_sec = 3.0
total_frames = int(duration_sec * scene.render.fps)
scene.frame_start = 1
scene.frame_end = total_frames

# تنظیم خروجی ویدیو (MP4)
output_path = os.path.abspath("media/poc_scenario.mp4")
scene.render.filepath = output_path
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'

# ۲. تابع ساخت متریال رنگی
def make_mat(name, rgba):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
    return mat

mat_road  = make_mat("Road", (0.08, 0.08, 0.09, 1))
mat_line  = make_mat("Line", (0.9, 0.9, 0.9, 1))
mat_shirt = make_mat("BlackShirt", (0.05, 0.05, 0.05, 1))  # تی‌شرت مشکی استاندارد
mat_pants = make_mat("BluePants", (0.08, 0.18, 0.45, 1))   # شلوار آبی استاندارد
mat_skin  = make_mat("Skin", (0.8, 0.62, 0.5, 1))

# ۳. ساخت جاده و نور خورشید
bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 15, 0))
road = bpy.context.active_object
road.data.materials.append(mat_road)

# خط‌کشی وسط جاده
for y_pos in range(-5, 45, 4):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y_pos, 0.01))
    line = bpy.context.active_object
    line.scale = (0.15, 1.5, 1)
    line.data.materials.append(mat_line)

# نورپردازی روز
bpy.ops.object.light_add(type='SUN', location=(5, -5, 15))
sun = bpy.context.active_object
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(35), math.radians(15), 0)

# ۴. ساخت آدمک مفصلی ۱.۸ متری (با پیوت روی مفاصل)
def create_part(name, scale, offset_z, mat, parent=None, loc=(0,0,0)):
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

# لگن (ریشه آدمک در ارتفاع 0.92 متر)
pelvis = create_part("Pelvis", (0.34, 0.22, 0.16), 0, mat_pants, loc=(-2.2, 0, 0.92))
# تنه و سر
torso = create_part("Torso", (0.42, 0.24, 0.52), 0.26, mat_shirt, parent=pelvis, loc=(0, 0, 0.08))
head  = create_part("Head",  (0.20, 0.22, 0.24), 0.14, mat_skin,  parent=torso,  loc=(0, 0, 0.54))

# پاها (ران 0.45m و ساق 0.45m)
thigh_R = create_part("Thigh_R", (0.14, 0.14, 0.45), -0.225, mat_pants, parent=pelvis, loc=(0.10, 0, -0.02))
shin_R  = create_part("Shin_R",  (0.11, 0.11, 0.45), -0.225, mat_pants, parent=thigh_R, loc=(0, 0, -0.45))

thigh_L = create_part("Thigh_L", (0.14, 0.14, 0.45), -0.225, mat_pants, parent=pelvis, loc=(-0.10, 0, -0.02))
shin_L  = create_part("Shin_L",  (0.11, 0.11, 0.45), -0.225, mat_pants, parent=thigh_L, loc=(0, 0, -0.45))

# دست‌ها
arm_R = create_part("Arm_R", (0.10, 0.10, 0.58), -0.29, mat_shirt, parent=torso, loc=(0.27, 0, 0.48))
arm_L = create_part("Arm_L", (0.10, 0.10, 0.58), -0.29, mat_shirt, parent=torso, loc=(-0.27, 0, 0.48))

# چرخش آدمک برای عبور عرضی (در راستای محور +X)
pelvis.rotation_euler.z = math.radians(-90)

# ۵. ساخت دوربین خودرو (فاصله کانونی 35mm، ارتفاع 1.3m)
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
    
    # حرکت خطی عابر در عرض جاده
    x_ped = -2.2 + v_ped * t
    pelvis.location.x = x_ped
    pelvis.keyframe_insert("location", frame=f)
    
    # فاز گام‌برداری هماهنگ با سرعت
    phase = 2 * math.pi * ((v_ped * t) / stride_len)
    
    # زاویه مفاصل (چون لگن چرخیده، نوسان رو به جلو حول محور X محلی است)
    thigh_R.rotation_euler.x = math.radians(28 * math.sin(phase))
    shin_R.rotation_euler.x  = math.radians(-35 * max(0, math.sin(phase - 0.6)))
    
    thigh_L.rotation_euler.x = math.radians(28 * math.sin(phase + math.pi))
    shin_L.rotation_euler.x  = math.radians(-35 * max(0, math.sin(phase + math.pi - 0.6)))
    
    arm_R.rotation_euler.x = math.radians(22 * math.sin(phase + math.pi))
    arm_L.rotation_euler.x = math.radians(22 * math.sin(phase))
    
    for part in [thigh_R, shin_R, thigh_L, shin_L, arm_R, arm_L]:
        part.keyframe_insert("rotation_euler", frame=f)
        
    # حرکت دوربین خودرو به سمت عابر (از y = -30 به سمت y = 0)
    cam.location.y = -30.0 + v_car * t
    cam.keyframe_insert("location", frame=f)

# ۷. رندر گرفتن ویدیو
bpy.ops.render.render(animation=True)
print("DONE! Video saved to:", output_path)
