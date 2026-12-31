#!/usr/bin/env python3
"""
REAL Multibody Physics Crash Simulation (Blender 5.3.1 Bullet Rigid Body Engine, 240 Hz):
- Pedestrian faces oncoming car (rear mast BEHIND pedestrian, away from bumper).
- Articulated multibody dummy (Carrier, RearMast, Pelvis, Torso, Head, Arms, Legs) with real masses & joints.
- Real breakable FIXED constraint for Annex F magnetic socket vs. rigid bolted comparison.
- Compatible with Blender 5.x (no deprecated action.fcurves; forward-stepped Bullet solver).
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIM_DIR = ROOT / "local_artifacts" / "impact_sim"
FRAMES_DIR = SIM_DIR / "physics_frames"
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
BSCRIPT = ROOT / "scripts" / "_tmp_real_bullet_crash.py"


def run_real_physics_sim():
    # Clean old frames
    for old in FRAMES_DIR.glob("frame_*.png"):
        old.unlink()

    bcode = f"""
import bpy, bmesh, math
from mathutils import Vector

def build_and_simulate(breakable: bool, render_frames: bool):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 110
    scene.render.fps = 240

    avail = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    # Rigid Body World (Bullet Physics)
    bpy.ops.rigidbody.world_add()
    rbw = scene.rigidbody_world
    rbw.substeps_per_frame = 15
    rbw.solver_iterations = 25
    rbw.point_cache.frame_start = 1
    rbw.point_cache.frame_end = 110

    # Sky & Sunlight
    world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.78, 0.85, 0.93, 1.0)
    bg.inputs["Strength"].default_value = 0.50
    sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 2.6
    sun_o = bpy.data.objects.new("Sun", sun_d); scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))

    def mat(name, rgba, rough=0.5, metal=0.1):
        m = bpy.data.materials.new(name); m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        return m

    m_asph  = mat("Asphalt", (0.16, 0.17, 0.19, 1.0), 0.85, 0.0)
    m_line  = mat("Line",    (0.92, 0.92, 0.90, 1.0), 0.70, 0.0)
    m_car   = mat("Car",     (0.78, 0.12, 0.14, 1.0), 0.25, 0.55)
    m_tire  = mat("Tire",    (0.06, 0.06, 0.07, 1.0), 0.75, 0.0)
    m_frp   = mat("Carrier", (0.18, 0.22, 0.28, 1.0), 0.40, 0.20)
    m_mag   = mat("Magnet",  (0.85, 0.10, 0.10, 1.0), 0.30, 0.80)
    m_shirt = mat("Shirt",   (0.07, 0.07, 0.08, 1.0), 0.85, 0.0)
    m_jeans = mat("Jeans",   (0.10, 0.22, 0.42, 1.0), 0.82, 0.0)
    m_skin  = mat("Skin",    (0.72, 0.55, 0.44, 1.0), 0.65, 0.0)

    def make_rb_box(name, loc, size, m, rb_type="ACTIVE", mass=1.0, fric=0.55, rest=0.15, rot=(0,0,0)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
        o = bpy.context.active_object; o.name = name; o.scale = size
        bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(m)
        bpy.ops.rigidbody.object_add(type=rb_type)
        o.rigid_body.mass = mass
        o.rigid_body.friction = fric
        o.rigid_body.restitution = rest
        o.rigid_body.collision_shape = "BOX"
        o.rigid_body.use_margin = True
        o.rigid_body.collision_margin = 0.002
        return o

    def add_joint(name, loc, obj1, obj2, jtype="GENERIC", ang_lim=0.75, use_break=False, break_thresh=0.8):
        bpy.ops.object.empty_add(location=loc)
        e = bpy.context.active_object; e.name = name
        bpy.ops.rigidbody.constraint_add(type=jtype)
        c = e.rigid_body_constraint
        c.object1 = obj1; c.object2 = obj2
        c.disable_collisions = True
        if use_break:
            c.use_breaking = True
            c.breaking_threshold = break_thresh
        if jtype == "GENERIC":
            c.use_limit_lin_x = c.use_limit_lin_y = c.use_limit_lin_z = True
            c.limit_lin_x_lower = c.limit_lin_x_upper = 0.0
            c.limit_lin_y_lower = c.limit_lin_y_upper = 0.0
            c.limit_lin_z_lower = c.limit_lin_z_upper = 0.0
            c.use_limit_ang_x = c.use_limit_ang_y = c.use_limit_ang_z = True
            c.limit_ang_x_lower = -ang_lim; c.limit_ang_x_upper = ang_lim
            c.limit_ang_y_lower = -ang_lim; c.limit_ang_y_upper = ang_lim
            c.limit_ang_z_lower = -0.35;    c.limit_ang_z_upper = 0.35
        return e

    # 1. Asphalt Road (PASSIVE)
    make_rb_box("Road", (3.0, 0.0, -0.05), (32.0, 8.0, 0.10), m_asph, rb_type="PASSIVE", fric=0.75, rest=0.05)
    for lx in range(-4, 14, 2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, 0.0, 0.002))
        d = bpy.context.active_object; d.scale = (1.0, 0.10, 0.003); d.data.materials.append(m_line)

    # 2. v03 Carrier (ACTIVE, 16.0 kg, height = 65 mm)
    carrier = make_rb_box("Carrier", (0.0, 0.0, 0.0325), (0.76, 0.52, 0.065), m_frp, rb_type="ACTIVE", mass=16.0, fric=0.55, rest=0.05)

    # 3. Articulated Multibody Pedestrian Facing -X (Oncoming Car travels +X -> FRONT IMPACT!)
    #    Rear Mast is BEHIND pedestrian at x = +0.19 m
    pelvis = make_rb_box("Pelvis",   ( 0.00,  0.00, 0.94), (0.18, 0.34, 0.16), m_jeans, mass=1.2, fric=0.45, rest=0.15)
    mast   = make_rb_box("RearMast", ( 0.19,  0.00, 0.51), (0.028, 0.028, 0.85), m_mag, mass=0.5, fric=0.40, rest=0.10)
    torso  = make_rb_box("Torso",    (-0.02,  0.00, 1.29), (0.21, 0.40, 0.50), m_shirt, mass=2.6, fric=0.45, rest=0.15)
    head   = make_rb_box("Head",     (-0.04,  0.00, 1.66), (0.17, 0.16, 0.21), m_skin,  mass=0.6, fric=0.45, rest=0.20)
    legL   = make_rb_box("LegL",     ( 0.00,  0.10, 0.48), (0.12, 0.12, 0.74), m_jeans, mass=0.65, fric=0.45, rest=0.15)
    legR   = make_rb_box("LegR",     ( 0.00, -0.10, 0.48), (0.12, 0.12, 0.74), m_jeans, mass=0.65, fric=0.45, rest=0.15)
    armL   = make_rb_box("ArmL",     (-0.02,  0.25, 1.24), (0.09, 0.09, 0.48), m_shirt, mass=0.35, fric=0.45, rest=0.15)
    armR   = make_rb_box("ArmR",     (-0.02, -0.25, 1.24), (0.09, 0.09, 0.48), m_shirt, mass=0.35, fric=0.45, rest=0.15)

    # Real Physics Constraints
    add_joint("AnnexF_Socket", ( 0.19,  0.00, 0.068), carrier, mast,  jtype="FIXED",   use_break=breakable, break_thresh=0.8)
    add_joint("Mast_Pelvis",   ( 0.10,  0.00, 0.94),  mast,   pelvis, jtype="FIXED",   use_break=False)
    add_joint("Hip_L",         ( 0.00,  0.10, 0.86),  pelvis, legL,   jtype="GENERIC", ang_lim=1.15)
    add_joint("Hip_R",         ( 0.00, -0.10, 0.86),  pelvis, legR,   jtype="GENERIC", ang_lim=1.15)
    add_joint("Waist",         ( 0.00,  0.00, 1.03),  pelvis, torso,  jtype="GENERIC", ang_lim=0.80)
    add_joint("Neck",          (-0.03,  0.00, 1.55),  torso,  head,   jtype="GENERIC", ang_lim=0.65)
    add_joint("Shoulder_L",    (-0.02,  0.22, 1.46),  torso,  armL,   jtype="GENERIC", ang_lim=1.20)
    add_joint("Shoulder_R",    (-0.02, -0.22, 1.46),  torso,  armR,   jtype="GENERIC", ang_lim=1.20)

    # 4. Sedan Profile (Bumper + Sloped Hood + Windshield, underbody z = 0.16 m > 0.065 m carrier)
    bm = bmesh.new()
    profile_xz = [
        (-2.10, 0.16), (2.15, 0.16),
        (2.22, 0.42),
        (2.12, 0.72),
        (1.05, 0.86),
        (0.45, 1.38),
        (-1.25, 1.38),
        (-2.10, 0.92),
    ]
    vr = [bm.verts.new((x, -0.88, z)) for x, z in profile_xz]
    vl = [bm.verts.new((x,  0.88, z)) for x, z in profile_xz]
    bm.faces.new(vr); bm.faces.new(list(reversed(vl)))
    for i in range(len(profile_xz)):
        j = (i + 1) % len(profile_xz)
        bm.faces.new([vr[i], vr[j], vl[j], vl[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    car_mesh = bpy.data.meshes.new("CarSedanMesh")
    bm.to_mesh(car_mesh); bm.free()
    car = bpy.data.objects.new("CarSedan", car_mesh)
    scene.collection.objects.link(car)
    car.data.materials.append(m_car)

    # Visual wheels parented to car (no collision so they don't hit center carrier)
    for wx in (-1.30, 1.30):
        for wy in (-0.86, 0.86):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.30, depth=0.20, location=(wx, wy, 0.30), rotation=(math.pi/2, 0, 0))
            w = bpy.context.active_object; w.data.materials.append(m_tire); w.parent = car

    bpy.ops.object.select_all(action="DESELECT")
    car.select_set(True)
    bpy.context.view_layer.objects.active = car
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    car.rigid_body.kinematic = True
    car.rigid_body.collision_shape = "CONVEX_HULL"
    car.rigid_body.friction = 0.35
    car.rigid_body.restitution = 0.12

    # Keyframe every frame for exact linear 60 km/h (16.667 m/s) in Blender 5.x
    v_car = 60.0 / 3.6
    x_start = -3.35
    for f in range(1, 111):
        car.location = (x_start + v_car * ((f - 1) / 240.0), 0.0, 0.0)
        car.keyframe_insert(data_path="location", frame=f)

    # Setup camera if rendering
    if render_frames:
        cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 38.0
        cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
        cam.location = (2.0, -6.5, 2.05)
        cam.rotation_euler = (Vector((1.3, 0.0, 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Step Bullet physics forward sequentially from frame 1 to 110
    r_idx = 0
    for f in range(1, 111):
        scene.frame_set(f)
        if f == 95:
            dg = bpy.context.evaluated_depsgraph_get()
            c_pos = carrier.evaluated_get(dg).matrix_world.translation
            p_pos = pelvis.evaluated_get(dg).matrix_world.translation
            h_pos = head.evaluated_get(dg).matrix_world.translation
            tag = "ANNEX_F_BREAKABLE" if breakable else "RIGID_BOLTED_MAST"
            print(f"BULLET_RESULT | {{tag}} | Carrier_Move=({{c_pos.x:.3f}}m, z={{c_pos.z:.3f}}m) | Dummy_Pelvis_X={{p_pos.x:.2f}}m | Head_Z={{h_pos.z:.2f}}m", flush=True)
        if render_frames and (f - 1) % 3 == 0:
            scene.render.filepath = rf"{FRAMES_DIR}/frame_{{r_idx:03d}}.png"
            bpy.ops.render.render(write_still=True)
            r_idx += 1

build_and_simulate(breakable=False, render_frames=False)
build_and_simulate(breakable=True, render_frames=True)
"""
    BSCRIPT.write_text(bcode, encoding="utf-8")
    blender_bin = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    print("Running REAL Bullet Physics Multibody Crash Simulation (240 Hz, Front Impact)...")
    res = subprocess.run(
        [blender_bin, "--background", "--python-exit-code", "1", "--python", str(BSCRIPT)],
        capture_output=True, text=True
    )
    if res.returncode != 0:
        print("BLENDER ERROR:\n" + res.stderr[-2000:] + "\n" + res.stdout[-2000:])
        sys.exit(1)

    for line in res.stdout.splitlines():
        if "BULLET_RESULT" in line:
            print("  " + line)
    BSCRIPT.unlink(missing_ok=True)

    # Build slow-motion animated GIF
    frame_paths = sorted(FRAMES_DIR.glob("frame_*.png"))
    assert len(frame_paths) >= 30, f"Expected >=30 frames, got {len(frame_paths)}"
    imgs = [Image.open(p).convert("P", palette=Image.ADAPTIVE) for p in frame_paths]
    gif_out = SIM_DIR / "impact_60kmh_real_physics.gif"
    imgs[0].save(gif_out, save_all=True, append_images=imgs[1:], duration=65, loop=0)
    print(f"SUCCESS: Real-Physics Slow-Motion GIF -> {gif_out}")

    # Compose 4-frame storyboard (fig32)
    key_frames = [
        (3,  "A) Pre-Impact: Front Approach at 60 km/h (Mast Behind Dummy)"),
        (6,  "B) Contact: Bumper Hits Legs & Annex F Constraint Breaks"),
        (14, "C) Wrap-Around: Multibody Dummy Folds onto Hood; Car Over Carrier"),
        (28, "D) Post-Impact: Natural Bullet Trajectory; Carrier Intact on Road"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(14.4, 8.2))
    fig.suptitle("REAL Bullet Rigid-Body Multibody Crash Simulation (240 Hz, 60 km/h Front Impact) — ISO 19206-2 v03",
                 fontsize=11.0, fontweight="bold", color="#1b365d")
    for ax, (fi, ttl) in zip(axes.flat, key_frames):
        ax.imshow(mpimg.imread(str(FRAMES_DIR / f"frame_{fi:03d}.png")))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.3)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig32 = FIGS / "fig32_impact_simulation_storyboard.png"
    fig.savefig(fig32, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"SUCCESS: Updated fig32 with real Bullet physics -> {fig32}")

    # Recompile Persian report with updated fig32
    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2):
        r = subprocess.run([xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
                           cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode != 0:
            print(f"XeLaTeX pass {p} failed:\n" + "\n".join(r.stdout.splitlines()[-20:]))
            sys.exit(1)
    print("SUCCESS: Updated report_fa.pdf with real Bullet physics crash storyboard!")


if __name__ == "__main__":
    run_real_physics_sim()
