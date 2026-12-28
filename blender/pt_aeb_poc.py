#!/usr/bin/env python3
"""
pt_aeb_poc.py - ISO 19206-2 *inspired* adult pedestrian target (PT), crossing scenario.

Run (macOS, headless):
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python-exit-code 1 -P pt_aeb_poc.py

Options go after a bare "--":
  --overwrite          delete existing frames and ground truth, then re-render
  --frames 1-90        render only this range (inclusive)
  --width/--height     default 1920x1080
  --samples 32         render samples
  --engine eevee|cycles
  --static-arms        no arm swing (closer to how test dummies behave)
  --save-blend         also save media/scene.blend for inspection

Outputs: media/frames/frame_####.png, media/ground_truth.csv

World frame: +X vehicle travel, +Y vehicle left, +Z up. Units: metres, seconds.
Visual PoC only: no NIR/radar properties, no claim of ISO conformity.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# ---------------------------------------------------------------- scenario
FPS = 30
N_FRAMES = 90
CAR_SPEED = 10.0                  # m/s (36 km/h)
CAM_START_DIST = 30.0             # m, camera to crossing line at t=0
CAM_HEIGHT = 1.3
FOCAL_MM = 35.0
SENSOR_MM = 36.0
PED_SPEED = 5.0 / 3.6             # m/s
T_CONFLICT = CAM_START_DIST / CAR_SPEED          # 3.0 s
PED_START_Y = -PED_SPEED * T_CONFLICT            # reaches y=0 at T_CONFLICT

# ---------------------------------------------------------------- body / gait
HIP_H = 0.92                      # standing hip-joint height
THIGH = 0.425
SHIN = 0.415
ANKLE_H = HIP_H - THIGH - SHIN    # 0.08
HIP_HALF = 0.09
HEEL_BACK = 0.06                  # ankle -> heel contact (rearwards)
TOE_FWD = 0.19                    # ankle -> toe-off contact (forwards)
STRIDE = 1.3                      # one full cycle (two steps)
STANCE = 0.60                     # stance fraction of the cycle
ANKLE_PLANT = 0.327               # flat-foot ankle, metres ahead of cycle start
PITCH_HEEL_STRIKE = math.radians(22)     # toes up
PITCH_TOE_OFF = math.radians(-50)        # heel up
SWING_LIFT = 0.04

HERE = Path(__file__).resolve().parent
MEDIA = HERE.parent / "media"
FRAMES = MEDIA / "frames"


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="pt_aeb_poc.py")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--frames", default=f"1-{N_FRAMES}")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--static-arms", action="store_true")
    p.add_argument("--save-blend", action="store_true")
    a = p.parse_args(argv)
    first, _, last = a.frames.partition("-")
    a.first, a.last = int(first), int(last or first)
    if not 1 <= a.first <= a.last <= N_FRAMES:
        p.error(f"--frames must lie within 1-{N_FRAMES}")
    return a


# ================================================================ helpers
def material(name, rgb, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.2
            break
    return m


def link(obj, parent=None, loc=(0, 0, 0)):
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    return obj


def empty(name, parent=None, loc=(0, 0, 0)):
    return link(bpy.data.objects.new(name, None), parent, loc)


def mesh_object(name, verts, faces, mats, face_mats=None, parent=None,
                loc=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for i, poly in enumerate(me.polygons):
        poly.use_smooth = smooth
        if face_mats:
            poly.material_index = face_mats[i]
    me.update()
    return link(bpy.data.objects.new(name, me), parent, loc)


def loft(name, rings, mats, parent=None, loc=(0, 0, 0), ring_mats=None, n=24):
    """Closed surface through elliptical rings (z, rx, ry, cx), ordered in +Z or -Z."""
    if rings[0][0] > rings[-1][0]:            # keep normals pointing outwards
        rings = rings[::-1]
        ring_mats = ring_mats[::-1] if ring_mats else None
    verts, faces, fmats = [], [], []
    for z, rx, ry, cx in rings:
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((cx + rx * math.cos(a), ry * math.sin(a), z))
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
            fmats.append(ring_mats[i] if ring_mats else 0)
    faces.append(tuple(range(n))[::-1])
    fmats.append(ring_mats[0] if ring_mats else 0)
    top = (len(rings) - 1) * n
    faces.append(tuple(range(top, top + n)))
    fmats.append(ring_mats[-1] if ring_mats else 0)
    return mesh_object(name, verts, faces, mats, fmats, parent, loc)


def ellipsoid(name, radii, mat, parent=None, loc=(0, 0, 0), n=24):
    rx, ry, rz = radii
    rings = []
    for i in range(13):
        a = -math.pi / 2 + math.pi * i / 12
        c = max(math.cos(a), 0.04)
        rings.append((rz * math.sin(a), rx * c, ry * c, 0.0))
    return loft(name, rings, [mat], parent, loc, n=n)


def box(name, center, size, mat, parent=None):
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_object(name, v, f, [mat], parent=parent, loc=center, smooth=False)


# ================================================================ pedestrian
def build_pedestrian():
    """Character faces local +X, left side is local +Y. Joints are object origins."""
    skin = material("skin", (0.55, 0.30, 0.18), 0.7)
    shirt = material("shirt_black", (0.012, 0.012, 0.013))
    pants = material("pants_blue", (0.025, 0.07, 0.24))
    hair = material("hair_black", (0.008, 0.007, 0.006), 0.6)
    shoe = material("shoe_black", (0.015, 0.015, 0.015), 0.5)

    j, meshes = {}, []
    add = meshes.append

    root = j["root"] = empty("PT_root")
    root.rotation_euler.z = math.pi / 2                  # walk towards world +Y
    pelvis = j["pelvis"] = empty("pelvis", root, (0, 0, HIP_H))
    add(loft("pelvis_mesh", [(-0.085, 0.075, 0.11, 0), (-0.03, 0.11, 0.165, -0.005),
                             (0.05, 0.11, 0.165, 0), (0.12, 0.10, 0.145, 0)],
             [pants], pelvis))

    torso = j["torso"] = empty("torso", pelvis, (0, 0, 0.10))     # z = 1.02
    add(loft("torso_mesh", [(-0.02, 0.105, 0.150, 0), (0.12, 0.100, 0.145, 0),
                            (0.28, 0.120, 0.170, 0.005), (0.40, 0.115, 0.190, 0),
                            (0.46, 0.090, 0.200, -0.005), (0.50, 0.065, 0.130, -0.005),
                            (0.53, 0.050, 0.060, 0)], [shirt], torso))

    head = j["head"] = empty("head", torso, (0, 0, 0.52))         # z = 1.54
    add(loft("neck", [(-0.02, 0.052, 0.052, 0), (0.07, 0.048, 0.048, 0.008)],
             [skin], head))
    # ISO-style head: no facial features
    add(ellipsoid("skull", (0.097, 0.080, 0.118), skin, head, (0.012, 0, 0.138)))
    add(ellipsoid("hair", (0.102, 0.087, 0.085), hair, head, (-0.008, 0, 0.180)))

    for side, s in (("l", 1), ("r", -1)):
        # ---- leg
        th = j[f"thigh_{side}"] = empty(f"thigh_{side}", pelvis, (0, s * HIP_HALF, 0))
        add(loft(f"thigh_{side}_mesh",
                 [(0.04, 0.070, 0.070, 0), (-0.05, 0.087, 0.082, 0),
                  (-0.22, 0.070, 0.068, 0), (-THIGH, 0.056, 0.055, 0)], [pants], th))
        sh = j[f"shin_{side}"] = empty(f"shin_{side}", th, (0, 0, -THIGH))
        add(ellipsoid(f"knee_{side}", (0.057, 0.056, 0.057), pants, sh))
        add(loft(f"shin_{side}_mesh",
                 [(0, 0.056, 0.055, 0), (-0.12, 0.062, 0.057, -0.008),
                  (-0.28, 0.047, 0.046, -0.004), (-SHIN + 0.01, 0.042, 0.042, 0)],
                 [pants], sh))
        ft = j[f"foot_{side}"] = empty(f"foot_{side}", sh, (0, 0, -SHIN))
        add(ellipsoid(f"ankle_{side}", (0.042, 0.042, 0.042), shoe, ft))
        # shoe profile: (x, half-width, z-bottom, z-top) relative to the ankle
        prof = [(-0.075, 0.030, -0.070, -0.015), (-0.040, 0.047, -ANKLE_H, 0.020),
                (0.040, 0.050, -ANKLE_H, 0.000), (0.130, 0.052, -ANKLE_H, -0.030),
                (0.190, 0.028, -0.072, -0.048)]
        verts, faces = [], []
        for x, w, zb, zt in prof:
            verts += [(x, -w, zb), (x, w, zb), (x, w * 0.8, zt), (x, -w * 0.8, zt)]
        for i in range(len(prof) - 1):
            a, b = 4 * i, 4 * i + 4
            faces += [(a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k) for k in range(4)]
        faces += [(0, 3, 2, 1), tuple(range(len(verts) - 4, len(verts)))]
        add(mesh_object(f"shoe_{side}", verts, faces, [shoe], parent=ft, smooth=False))

        # ---- arm
        up = j[f"arm_{side}"] = empty(f"arm_{side}", torso, (0, s * 0.215, 0.445))
        up.rotation_euler.x = s * math.radians(5)        # clear the hips
        add(ellipsoid(f"shoulder_{side}", (0.058, 0.055, 0.058), shirt, up))
        add(loft(f"upperarm_{side}",
                 [(0, 0.052, 0.050, 0), (-0.16, 0.045, 0.043, 0),
                  (-0.165, 0.040, 0.038, 0), (-0.30, 0.034, 0.033, 0)],
                 [shirt, skin], up, ring_mats=[0, 0, 1, 1]))
        fo = j[f"forearm_{side}"] = empty(f"forearm_{side}", up, (0, 0, -0.30))
        add(loft(f"forearm_{side}_mesh",
                 [(0, 0.034, 0.033, 0), (-0.07, 0.037, 0.034, 0),
                  (-0.26, 0.024, 0.026, 0)], [skin], fo))
        add(ellipsoid(f"hand_{side}", (0.038, 0.022, 0.085), skin, fo, (0, 0, -0.33)))

    # COCO-17 keypoint anchors, in YOLOv8-Pose order (used for ground truth only)
    kp = [("nose", head, (0.108, 0, 0.130)),
          ("l_eye", head, (0.095, 0.032, 0.155)), ("r_eye", head, (0.095, -0.032, 0.155)),
          ("l_ear", head, (0.012, 0.080, 0.140)), ("r_ear", head, (0.012, -0.080, 0.140))]
    for part, pos in (("arm", (0, 0, 0)), ("forearm", (0, 0, 0)), ("forearm", (0, 0, -0.27))):
        label = "shoulder" if part == "arm" else ("elbow" if pos[2] == 0 else "wrist")
        kp += [(f"{s}_{label}", j[f"{part}_{s}"], pos) for s in ("l", "r")]
    for label, part in (("hip", "thigh"), ("knee", "shin"), ("ankle", "foot")):
        kp += [(f"{s}_{label}", j[f"{part}_{s}"], (0, 0, 0)) for s in ("l", "r")]
    anchors = [(name, empty(f"kp_{name}", parent, pos)) for name, parent, pos in kp]
    return j, meshes, anchors


# ================================================================ gait
def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def pivot_ankle(pivot_x, ankle_from_pivot_x, pitch):
    """Ankle (x, z) when a flat foot is pitched (toes up > 0) about a ground point."""
    c, s = math.cos(pitch), math.sin(pitch)
    return (pivot_x + ankle_from_pivot_x * c - ANKLE_H * s,
            ankle_from_pivot_x * s + ANKLE_H * c)


def heel_pose(pitch):
    return pivot_ankle(ANKLE_PLANT - HEEL_BACK, HEEL_BACK, pitch)


def toe_pose(pitch):
    return pivot_ankle(ANKLE_PLANT + TOE_FWD, -TOE_FWD, pitch)


def foot_path(u):
    """
    Ankle (x, z, pitch) at cycle fraction u, x measured in a GROUND-FIXED frame
    whose origin is the hip position at this leg's heel strike (u=0).
    Stance poses rotate about a fixed heel or toe point, so there is no sliding.
    """
    if u < 0.10:                                         # heel rocker
        pitch = PITCH_HEEL_STRIKE * (1 - smooth(u / 0.10))
        return (*heel_pose(pitch), pitch)
    if u < 0.35:                                         # foot flat
        return ANKLE_PLANT, ANKLE_H, 0.0
    if u < STANCE:                                       # heel off
        pitch = PITCH_TOE_OFF * smooth((u - 0.35) / (STANCE - 0.35))
        return (*toe_pose(pitch), pitch)
    w = (u - STANCE) / (1 - STANCE)                      # swing
    x0, z0 = toe_pose(PITCH_TOE_OFF)
    x1, z1 = heel_pose(PITCH_HEEL_STRIKE)
    x = x0 + (x1 + STRIDE - x0) * smooth(w)
    z = z0 + (z1 - z0) * smooth(w) + SWING_LIFT * math.sin(math.pi * w) ** 2
    pitch = PITCH_TOE_OFF + (PITCH_HEEL_STRIKE - PITCH_TOE_OFF) * smooth(w)
    return x, z, pitch


def gait(distance, static_arms=False):
    """All joint states as a pure function of forward distance walked."""
    phase = 2 * math.pi * distance / STRIDE
    cycle = phase / (2 * math.pi)
    hip_z = 0.896 - 0.018 * math.cos(2 * phase)          # pelvis bob, 2 per cycle
    out = {"hip_z": hip_z, "lean": math.radians(4)}

    for side, offset in (("l", 0.0), ("r", 0.5)):        # 180 degrees apart
        u = (cycle + offset) % 1.0
        x, z, pitch = foot_path(u)
        dx, down = x - STRIDE * u, hip_z - z             # ankle relative to hip
        d = min(math.hypot(dx, down), (THIGH + SHIN) * 0.9999)
        # two-link inverse kinematics, knee bends forwards
        a1 = math.acos((THIGH**2 + d**2 - SHIN**2) / (2 * THIGH * d))
        interior = math.acos((THIGH**2 + SHIN**2 - d**2) / (2 * THIGH * SHIN))
        hip = math.atan2(dx, down) + a1                  # + = thigh forward
        knee = math.pi - interior                        # + = flexed
        out[f"hip_{side}"] = hip
        out[f"knee_{side}"] = knee
        # rotation about +Y swings a hanging limb BACKWARDS, hence the signs
        out[f"foot_{side}"] = -pitch + hip - knee

        swing = -math.cos(2 * math.pi * u)               # opposes same-side leg
        if static_arms:
            swing = 0.0
        out[f"shoulder_{side}"] = math.radians(22) * swing
        out[f"elbow_{side}"] = math.radians(18 + 14 * max(swing, 0.0))
    return out


def animate(j, static_arms):
    """Bake one keyframe per rendered frame (vehicle camera is keyed separately)."""
    for f in range(1, N_FRAMES + 1):
        dist = PED_SPEED * (f - 1) / FPS
        g = gait(dist, static_arms)

        def key(name, attr, index, value):
            getattr(j[name], attr)[index] = value
            j[name].keyframe_insert(attr, index=index, frame=f)

        key("root", "location", 1, PED_START_Y + dist)
        key("pelvis", "location", 2, g["hip_z"])
        key("torso", "rotation_euler", 1, g["lean"])
        key("head", "rotation_euler", 1, -g["lean"])
        for s in ("l", "r"):
            key(f"thigh_{s}", "rotation_euler", 1, -g[f"hip_{s}"])
            key(f"shin_{s}", "rotation_euler", 1, g[f"knee_{s}"])
            key(f"foot_{s}", "rotation_euler", 1, g[f"foot_{s}"])
            key(f"arm_{s}", "rotation_euler", 1, -g[f"shoulder_{s}"])
            key(f"forearm_{s}", "rotation_euler", 1, -g[f"elbow_{s}"])


# ================================================================ scene
def build_environment():
    asphalt = material("asphalt", (0.085, 0.085, 0.09), 0.95)
    paint = material("paint", (0.75, 0.75, 0.72), 0.7)
    concrete = material("concrete", (0.36, 0.34, 0.31), 0.95)
    curb = material("curb", (0.50, 0.49, 0.46), 0.9)
    grass = material("grass", (0.06, 0.11, 0.025), 1.0)

    x_mid, length = 50.0, 200.0
    box("ground", (x_mid, 0, -0.10), (length, 120, 0.10), grass)
    # road surface top is exactly z=0; y from -4.75 (curb) to +5.50
    box("road", (x_mid, 0.375, -0.025), (length, 10.25, 0.05), asphalt)
    for y in (-1.75, 5.25):                              # solid lane edge lines
        box("edge_line", (x_mid, y, 0.001), (length, 0.12, 0.004), paint)
    for i in range(int(length // 9)):                    # 3 m dash, 6 m gap
        box("dash", (x_mid - length / 2 + 2 + i * 9, 1.75, 0.001), (3, 0.12, 0.004), paint)
    for y_curb, y_walk in ((-4.85, -6.45), (5.60, 7.20)):
        box("curb", (x_mid, y_curb, 0.06), (length, 0.20, 0.14), curb)
        box("sidewalk", (x_mid, y_walk, 0.04), (length, 3.0, 0.12), concrete)


def build_lighting():
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.0
    sun.color = (1.0, 0.95, 0.88)
    sun.angle = math.radians(0.53)
    obj = link(bpy.data.objects.new("sun", sun))
    # light travels forward and towards +Y, so the side facing the camera is lit
    obj.rotation_euler = Vector((0.55, 0.40, -0.73)).to_track_quat("-Z", "Y").to_euler()

    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.45, 0.62, 0.90, 1.0)
    bg.inputs["Strength"].default_value = 0.8


def build_camera():
    cam = bpy.data.cameras.new("vehicle_cam")
    cam.lens = FOCAL_MM
    cam.sensor_width = SENSOR_MM
    cam.sensor_fit = "HORIZONTAL"
    obj = link(bpy.data.objects.new("vehicle_cam", cam), loc=(-CAM_START_DIST, 0, CAM_HEIGHT))
    obj.rotation_euler = (math.radians(90), 0, math.radians(-90))     # look +X, level
    for f in range(1, N_FRAMES + 1):
        obj.location.x = -CAM_START_DIST + CAR_SPEED * (f - 1) / FPS
        obj.keyframe_insert("location", index=0, frame=f)
    bpy.context.scene.camera = obj
    return obj


def configure_render(args):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, N_FRAMES
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = args.width, args.height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"

    if args.engine == "cycles":
        sc.render.engine = "CYCLES"
        sc.cycles.samples = args.samples
        sc.cycles.use_denoising = False
        return
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):   # 4.2-4.5 / others
        try:
            sc.render.engine = engine
            break
        except TypeError:
            continue
    else:
        raise RuntimeError("No EEVEE engine available; try --engine cycles")
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = args.samples
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True


# ================================================================ ground truth
def write_ground_truth(cam, j, meshes, anchors, width, height):
    """Projected bbox / keypoints per frame. 'in_frame' does NOT test occlusion."""
    sc = bpy.context.scene
    fx = FOCAL_MM / SENSOR_MM * width
    header = ["frame", "time_s", "depth_m", "ttc_s", "ped_x", "ped_y", "fx_px",
              "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2", "truncated"]
    for name, _ in anchors:
        header += [f"{name}_u", f"{name}_v", f"{name}_in_frame"]

    def project(p):
        c = world_to_camera_view(sc, cam, p)
        return c.x * width, (1 - c.y) * height, c.z

    tmp = MEDIA / "ground_truth.csv.tmp"
    with tmp.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for f in range(1, N_FRAMES + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            root = j["root"].matrix_world.translation
            depth = root.x - cam.matrix_world.translation.x
            pts = [project(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices]
            pts = [p for p in pts if p[2] > 0.1]
            us, vs = [p[0] for p in pts], [p[1] for p in pts]
            raw = (min(us), min(vs), max(us), max(vs))
            clipped = (max(raw[0], 0), max(raw[1], 0),
                       min(raw[2], width), min(raw[3], height))
            row = [f, f"{(f - 1) / FPS:.4f}", f"{depth:.4f}", f"{depth / CAR_SPEED:.4f}",
                   f"{root.x:.4f}", f"{root.y:.4f}", f"{fx:.2f}",
                   *[f"{v:.1f}" for v in clipped], int(raw != clipped)]
            for _, anchor in anchors:
                u, v, z = project(anchor.matrix_world.translation)
                row += [f"{u:.1f}", f"{v:.1f}",
                        int(z > 0 and 0 <= u < width and 0 <= v < height)]
            w.writerow(row)
    os.replace(tmp, MEDIA / "ground_truth.csv")


# ================================================================ rendering
def png_is_complete(path):
    try:
        with path.open("rb") as fh:
            if fh.read(8) != b"\x89PNG\r\n\x1a\n":
                return False
            fh.seek(-12, os.SEEK_END)
            return fh.read(12)[4:8] == b"IEND"
    except OSError:
        return False


def check_settings(args):
    """Refuse to mix frames made with a different script or different settings."""
    fingerprint = {
        "script": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16],
        "blender": bpy.app.version_string,
        "settings": [args.width, args.height, args.samples, args.engine, args.static_arms],
    }
    stamp = FRAMES / "render_settings.json"
    existing = list(FRAMES.glob("frame_*.png")) + list(FRAMES.glob(".tmp_*.png"))
    if args.overwrite:
        for p in existing:
            p.unlink()
    elif existing and (not stamp.exists() or json.loads(stamp.read_text()) != fingerprint):
        sys.exit("ERROR: existing frames were made with a different script or settings. "
                 "Re-run with:  -- --overwrite")
    stamp.write_text(json.dumps(fingerprint, indent=2))


def clock(seconds):
    m, s = divmod(int(round(seconds)), 60)
    return f"{m:02d}:{s:02d}"


def render_sequence(args):
    sc = bpy.context.scene
    frames = range(args.first, args.last + 1)
    paths = {f: FRAMES / f"frame_{f:04d}.png" for f in frames}
    todo = [f for f in frames if not png_is_complete(paths[f])]
    total, done = len(frames), len(frames) - len(todo)

    # Blender logs to stdout on every frame: keep a private copy for the bar
    sys.stdout.flush()
    console = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    tty = os.isatty(console)

    def say(text):
        os.write(console, text.encode())

    def bar(frame, elapsed, eta):
        filled = int(30 * done / total)
        line = (f"[{'#' * filled}{'-' * (30 - filled)}] {100 * done / total:5.1f}%  "
                f"{done}/{total}  frame {frame:>3}  elapsed {clock(elapsed)}  "
                f"ETA {eta}")
        say(("\r\033[K" + line) if tty else line + "\n")

    if done:
        say(f"Resuming: {done} frame(s) already rendered.\n")
    start = time.monotonic()
    bar("-", 0, "--:--")
    try:
        for n, f in enumerate(todo, 1):
            tmp = FRAMES / f".tmp_{f:04d}.png"
            sc.frame_set(f)
            sc.render.filepath = str(tmp)
            os.dup2(devnull, 1)
            try:
                bpy.ops.render.render(write_still=True)
            finally:
                sys.stdout.flush()
                os.dup2(console, 1)
            if not png_is_complete(tmp):
                raise RuntimeError(f"Frame {f} was not written correctly")
            os.replace(tmp, paths[f])                    # atomic publish
            done += 1
            elapsed = time.monotonic() - start
            bar(f, elapsed, clock(elapsed / n * (len(todo) - n)))
    except KeyboardInterrupt:
        say("\nInterrupted. Run the same command again to resume.\n")
        sys.exit(130)
    finally:
        os.dup2(console, 1)
        os.close(devnull)
        say("\n")
        os.close(console)


def main():
    args = parse_args()
    FRAMES.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(args)
    build_environment()
    build_lighting()
    cam = build_camera()
    j, meshes, anchors = build_pedestrian()
    animate(j, args.static_arms)

    check_settings(args)
    write_ground_truth(cam, j, meshes, anchors, args.width, args.height)
    if args.save_blend:
        bpy.context.scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(MEDIA / "scene.blend"))
    print(f"Blender {bpy.app.version_string} | engine {bpy.context.scene.render.engine} | "
          f"{args.width}x{args.height}", flush=True)
    render_sequence(args)

    print(f"Frames:       {FRAMES}")
    print(f"Ground truth: {MEDIA / 'ground_truth.csv'}")
    print("\nStitch to MP4:")
    print(f'  ffmpeg -y -framerate {FPS} -start_number 1 -i "{FRAMES}/frame_%04d.png" '
          f'-c:v libx264 -crf 17 -pix_fmt yuv420p "{MEDIA}/poc_scenario.mp4"')


if __name__ == "__main__":
    main()

# ----------------------------------------------------------------------------
# macOS commands (run from the folder containing this script)
#
#   /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
#       --python-exit-code 1 -P pt_aeb_poc.py
#
#   ffmpeg -y -framerate 30 -start_number 1 -i media/frames/frame_%04d.png \
#       -c:v libx264 -crf 17 -pix_fmt yuv420p media/poc_scenario.mp4
# ----------------------------------------------------------------------------
