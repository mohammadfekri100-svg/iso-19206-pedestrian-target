#!/usr/bin/env python3
"""
Blender 5.3.1 headless scenario renderer for build123d-exported STL parts + Target Carrier.
Supports scenarios S1..S6, atomic PNG output (IEND check + resume), single-line progress bar,
and ground_truth.csv (depth, TTC, dummy bbox, full bbox including carrier, COCO-17 keypoints).
"""

import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pt_core.specs import SCENARIOS, build_dimensions, mechanism_angles_deg

FPS = 30
FOCAL_MM = 35.0
SENSOR_MM = 36.0
CAM_HEIGHT = 1.30
STRIDE_M = 1.30


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--cad-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--scenario", default="S1", choices=sorted(SCENARIOS.keys()))
    p.add_argument("--mechanism", default="mechA")
    p.add_argument("--linkage-stages", type=int, default=2)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    p.add_argument("--overwrite", action="store_true")
    return p.parse_args(argv)


def make_mat(name, rgba, rough=0.80):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
    return m


def import_stl(stl_path: Path, name: str, mat, parent=None, loc=(0, 0, 0)):
    bpy.ops.object.select_all(action="DESELECT")
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    obj.location = loc
    return obj


def make_empty(name, parent=None, loc=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    return obj


def add_box(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def build_environment(sc_cfg: dict):
    asphalt = make_mat("asphalt", (0.08, 0.08, 0.09, 1.0), 0.95)
    paint = make_mat("paint", (0.80, 0.80, 0.78, 1.0), 0.70)
    curb = make_mat("curb", (0.48, 0.47, 0.44, 1.0), 0.90)
    grass = make_mat("grass", (0.06, 0.11, 0.03, 1.0), 1.0)
    car_mat = make_mat("parked_car", (0.12, 0.18, 0.25, 1.0), 0.35)

    add_box("ground", (5.0, 0.0, -0.06), (160.0, 100.0, 0.08), grass)
    add_box("road", (5.0, 0.35, -0.015), (160.0, 10.2, 0.03), asphalt)
    for y in (-1.75, 5.25):
        add_box(f"edge_{y}", (5.0, y, 0.002), (160.0, 0.12, 0.004), paint)
    for x in range(-60, 70, 9):
        add_box(f"dash_{x}", (float(x), 1.75, 0.002), (3.0, 0.12, 0.004), paint)
    for yc in (-4.85, 5.60):
        add_box(f"curb_{yc}", (5.0, yc, 0.06), (160.0, 0.20, 0.12), curb)
    if sc_cfg["occlusion"]:
        # Parked vehicle occluding pedestrian until emerging in CPNO
        add_box("occl_body", (-5.5, -2.5, 0.55), (4.4, 1.85, 0.80), car_mat)
        add_box("occl_cabin", (-5.7, -2.5, 1.25), (2.4, 1.65, 0.65), car_mat)


def build_lighting_and_cam(sc_cfg: dict, n_frames: int):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    is_night = sc_cfg["mode"] == "crossing_night"
    if bg:
        bg.inputs["Color"].default_value = (0.01, 0.012, 0.025, 1.0) if is_night else (0.48, 0.65, 0.92, 1.0)
        bg.inputs["Strength"].default_value = 0.25 if is_night else 0.85

    if not is_night:
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy = 3.2
        sun.color = (1.0, 0.95, 0.88)
        sun_obj = bpy.data.objects.new("sun", sun)
        scene.collection.objects.link(sun_obj)
        sun_obj.rotation_euler = Vector((0.55, 0.35, -0.75)).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = FOCAL_MM
    cam_data.sensor_width = SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (-sc_cfg["d_start"], 0.0, CAM_HEIGHT)
    cam.rotation_euler = (math.radians(90), 0.0, math.radians(-90))
    scene.camera = cam

    if is_night:
        for side in (-0.75, 0.75):
            ld = bpy.data.lights.new(f"headlight_{side}", "SPOT")
            ld.energy = 8500.0
            ld.spot_size = math.radians(52)
            ld.spot_blend = 0.45
            ld.color = (1.0, 0.97, 0.90)
            lo = bpy.data.objects.new(f"headlight_{side}", ld)
            scene.collection.objects.link(lo)
            lo.parent = cam
            # Camera local space: -Z is forward, +X is right, +Y is up
            lo.location = (side, -0.58, -0.25)
            lo.rotation_euler = (math.radians(-6), 0.0, 0.0)

    v_car = sc_cfg["v_car_kmh"] / 3.6
    for f in range(1, n_frames + 1):
        cam.location.x = -sc_cfg["d_start"] + v_car * (f - 1) / FPS
        cam.keyframe_insert("location", index=0, frame=f)
    return cam


def png_ok(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            if fh.read(8) != b"\x89PNG\r\n\x1a\n":
                return False
            fh.seek(-12, os.SEEK_END)
            return fh.read(12)[4:8] == b"IEND"
    except OSError:
        return False


def main():
    args = parse_args()
    cad_dir = Path(args.cad_dir)
    parts_dir = cad_dir / "parts"
    out_dir = Path(args.out_dir)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    cad_props = json.loads((cad_dir / "cad_properties.json").read_text())
    dims = cad_props["dimensions"]
    sc_cfg = SCENARIOS[args.scenario]
    n_frames = int(round(sc_cfg["duration"] * FPS))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = n_frames
    scene.render.fps = FPS
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"

    if args.engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = False
    else:
        avail = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = args.samples

    build_environment(sc_cfg)
    cam = build_lighting_and_cam(sc_cfg, n_frames)

    m_shirt = make_mat("shirt", (0.015, 0.015, 0.017, 1.0), 0.90)
    m_pants = make_mat("pants", (0.03, 0.08, 0.28, 1.0), 0.88)
    m_skin = make_mat("skin", (0.62, 0.36, 0.24, 1.0), 0.72)
    m_shoe = make_mat("shoe", (0.02, 0.02, 0.02, 1.0), 0.60)
    m_carrier = make_mat("carrier", (0.06, 0.06, 0.065, 1.0), 0.92)

    root = make_empty("PT_root")
    if sc_cfg["mode"] == "longitudinal":
        root.rotation_euler.z = 0.0  # walks away along +X
    else:
        root.rotation_euler.z = math.pi / 2.0  # crosses toward +Y

    carrier_obj = import_stl(parts_dir / "carrier.stl", "carrier", m_carrier, parent=root)
    pelvis = make_empty("pelvis", root, (0, 0, dims["hip_from_road"]))
    dummy_meshes = []
    dummy_meshes.append(import_stl(parts_dir / "pelvis.stl", "pelvis_mesh", m_pants, parent=pelvis))

    torso = make_empty("torso", pelvis, (0, 0, dims["pelvis_to_waist"]))
    dummy_meshes.append(import_stl(parts_dir / "torso.stl", "torso_mesh", m_shirt, parent=torso))

    head = make_empty("head", torso, (0, 0, dims["torso_h"]))
    dummy_meshes.append(import_stl(parts_dir / "head.stl", "head_mesh", m_skin, parent=head))

    j = {"root": root, "pelvis": pelvis, "torso": torso, "head": head}
    for side, s in (("l", 1), ("r", -1)):
        th = make_empty(f"thigh_{side}", pelvis, (0, s * dims["hip_half"], 0))
        dummy_meshes.append(import_stl(parts_dir / f"thigh_{side}.stl", f"thigh_{side}_m", m_pants, parent=th))
        sh = make_empty(f"shin_{side}", th, (0, 0, -dims["thigh_len"]))
        dummy_meshes.append(import_stl(parts_dir / f"shin_{side}.stl", f"shin_{side}_m", m_pants, parent=sh))
        ft = make_empty(f"foot_{side}", sh, (0, 0, -dims["shin_len"]))
        dummy_meshes.append(import_stl(parts_dir / f"foot_{side}.stl", f"foot_{side}_m", m_shoe, parent=ft))
        up = make_empty(f"arm_upper_{side}", torso, (0, s * dims["shoulder_half"], dims["torso_h"] * 0.88))
        dummy_meshes.append(import_stl(parts_dir / f"arm_upper_{side}.stl", f"arm_u_{side}_m", m_shirt, parent=up))
        lo = make_empty(f"arm_lower_{side}", up, (0, 0, -dims["upper_arm_len"]))
        dummy_meshes.append(import_stl(parts_dir / f"arm_lower_{side}.stl", f"arm_l_{side}_m", m_skin, parent=lo))
        j[f"thigh_{side}"], j[f"shin_{side}"], j[f"foot_{side}"] = th, sh, ft
        j[f"arm_u_{side}"], j[f"arm_l_{side}"] = up, lo

    # Animation synced to carrier speed
    v_ped = sc_cfg["v_ped_kmh"] / 3.6
    v_car = sc_cfg["v_car_kmh"] / 3.6
    t_conflict = sc_cfg["d_start"] / v_car
    ped_start_y = -v_ped * t_conflict

    knee_gt_r, knee_gt_l = [], []
    for f in range(1, n_frames + 1):
        t = (f - 1) / FPS
        dist = v_ped * t
        if sc_cfg["mode"] == "longitudinal":
            root.location = (dist, 0.0, 0.0)
        else:
            root.location = (0.0, ped_start_y + dist, 0.0)
        root.keyframe_insert("location", frame=f)

        u_l = (dist / STRIDE_M) % 1.0
        u_r = (u_l + 0.5) % 1.0
        hl, kl = mechanism_angles_deg(u_l, args.mechanism, args.linkage_stages, sc_cfg["static_legs"])
        hr, kr = mechanism_angles_deg(u_r, args.mechanism, args.linkage_stages, sc_cfg["static_legs"])
        knee_gt_l.append(kl)
        knee_gt_r.append(kr)

        j["thigh_l"].rotation_euler.y = -math.radians(hl)
        j["shin_l"].rotation_euler.y = math.radians(kl)
        j["thigh_r"].rotation_euler.y = -math.radians(hr)
        j["shin_r"].rotation_euler.y = math.radians(kr)
        j["arm_u_l"].rotation_euler.y = math.radians(hr * 0.72)
        j["arm_u_r"].rotation_euler.y = math.radians(hl * 0.72)
        j["arm_l_l"].rotation_euler.y = -math.radians(15.0 if not sc_cfg["static_legs"] else 0.0)
        j["arm_l_r"].rotation_euler.y = -math.radians(15.0 if not sc_cfg["static_legs"] else 0.0)

        for key in ("thigh_l", "shin_l", "thigh_r", "shin_r", "arm_u_l", "arm_u_r", "arm_l_l", "arm_l_r"):
            j[key].keyframe_insert("rotation_euler", frame=f)

    # Write ground_truth.csv atomically
    def proj(p):
        c = world_to_camera_view(scene, cam, p)
        return c.x * args.width, (1.0 - c.y) * args.height, c.z

    gt_tmp = out_dir / ".tmp_ground_truth.csv"
    with gt_tmp.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "depth_m", "ttc_s", "knee_l_gt_deg", "knee_r_gt_deg",
                    "dummy_x1", "dummy_y1", "dummy_x2", "dummy_y2", "full_y2"])
        for f in range(1, n_frames + 1):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            t = (f - 1) / FPS
            depth = root.matrix_world.translation.x - cam.matrix_world.translation.x
            v_rel = max(0.1, v_car - (v_ped if sc_cfg["mode"] == "longitudinal" else 0.0))
            pts_d = [proj(o.matrix_world @ v.co) for o in dummy_meshes for v in o.data.vertices]
            pts_d = [p for p in pts_d if p[2] > 0.1]
            pts_c = [proj(carrier_obj.matrix_world @ v.co) for v in carrier_obj.data.vertices]
            pts_c = [p for p in pts_c if p[2] > 0.1]
            if pts_d:
                x1, y1 = max(0.0, min(p[0] for p in pts_d)), max(0.0, min(p[1] for p in pts_d))
                x2, y2 = min(float(args.width), max(p[0] for p in pts_d)), min(float(args.height), max(p[1] for p in pts_d))
            else:
                x1 = y1 = x2 = y2 = 0.0
            full_y2 = max([y2] + [min(float(args.height), p[1]) for p in pts_c]) if pts_c else y2
            w.writerow([f, f"{t:.4f}", f"{depth:.4f}", f"{depth / v_rel:.4f}",
                        f"{knee_gt_l[f - 1]:.2f}", f"{knee_gt_r[f - 1]:.2f}",
                        f"{x1:.1f}", f"{y1:.1f}", f"{x2:.1f}", f"{y2:.1f}", f"{full_y2:.1f}"])
    os.replace(gt_tmp, out_dir / "ground_truth.csv")

    if args.overwrite:
        for old in frames_dir.glob("frame_*.png"):
            old.unlink()

    todo = [f for f in range(1, n_frames + 1) if not png_ok(frames_dir / f"frame_{f:04d}.png")]
    done = n_frames - len(todo)

    sys.stdout.flush()
    console = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    tty = os.isatty(console)

    def show(frame, elapsed, eta):
        pct = 100.0 * done / max(1, n_frames)
        filled = int(28 * done // max(1, n_frames))
        bar = "#" * filled + "-" * (28 - filled)
        line = f"[Render {args.scenario}/{args.mechanism}] [{bar}] {pct:5.1f}% {done}/{n_frames} f={frame:>2} {elapsed:5.1f}s ETA {eta}"
        os.write(console, (("\r\033[K" + line) if tty else (line + "\n")).encode())

    t0 = time.monotonic()
    show(0, 0.0, "--.-s")
    try:
        for n, f in enumerate(todo, 1):
            tmp_p = frames_dir / f".tmp_{f:04d}.png"
            final_p = frames_dir / f"frame_{f:04d}.png"
            scene.frame_set(f)
            scene.render.filepath = str(tmp_p)
            os.dup2(devnull, 1)
            try:
                bpy.ops.render.render(write_still=True)
            finally:
                sys.stdout.flush()
                os.dup2(console, 1)
            if not png_ok(tmp_p):
                raise RuntimeError(f"Frame {f} corrupted")
            os.replace(tmp_p, final_p)
            done += 1
            el = time.monotonic() - t0
            eta = f"{(el / n) * (len(todo) - n):4.1f}s"
            show(f, el, eta)
    finally:
        os.dup2(console, 1)
        os.close(devnull)
        os.write(console, b"\n")
        os.close(console)


if __name__ == "__main__":
    main()
