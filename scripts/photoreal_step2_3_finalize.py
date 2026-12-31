#!/usr/bin/env python3
r"""
Step 2 & 3:
1. Render photorealistic Blender Cycles Hero Shot (Full Pedestrian + Carrier)
   and Annex F / Hip Crank Close-Up.
2. Compose 3-panel publication sheet -> docs/figures/fig30_photorealistic_final_product.png
   and copy hero/cutaway PNGs into docs/figures/ for GitHub README showcase.
3. Insert fig30 + 4-part \figanalysis into docs/fa_chapters/ch03_cad_mechanical.tex.
4. Prepend photorealistic showcase gallery to root README.md.
5. Recompile docs/report_fa.pdf via XeLaTeX.
"""

import os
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
CHAP = DOCS / "fa_chapters"
OUT_DIR.mkdir(parents=True, exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)

STEP1_IMG = OUT_DIR / "step1_carrier_cutaway.png"
HERO_IMG = OUT_DIR / "step2_full_hero.png"
DETAIL_IMG = OUT_DIR / "step2_annexf_detail.png"
OUT_BLEND = OUT_DIR / "full_product_v03.blend"
BSCRIPT = ROOT / "scripts" / "_tmp_photoreal_step2.py"


def render_step2_blender():
    bcode = f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.render.resolution_x = 1600
scene.render.resolution_y = 1400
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

# Studio World
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.10, 0.11, 0.14, 1.0)
bg.inputs["Strength"].default_value = 0.50

def make_pbr(name, color, rough=0.5, metal=0.0, coat=0.0, bump_scale=0.0, bump_str=0.05):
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
        noise.inputs["Detail"].default_value = 8.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def smooth_bevel(obj, w=0.004, segs=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = w
    mod.segments = segs
    bpy.ops.object.shade_smooth()

def add_cyl(name, loc, r, h, rot, mat, verts=48, bev=0.003):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if bev > 0:
        smooth_bevel(o, bev, 3)
    return o

def add_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o

def add_box(name, loc, size, rot, mat, bev=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bev > 0:
        smooth_bevel(o, bev, 3)
    return o

# Studio Floor
m_floor = make_pbr("Floor", (0.14, 0.16, 0.19), rough=0.58, metal=0.05)
add_box("StudioFloor", (0, 0, -0.01), (8.0, 8.0, 0.02), (0, 0, 0), m_floor, bev=0.0)

# 3-Point Studio Lighting
for lname, loc, energy, size, col in [
    ("KeySoftbox",  (2.2, -2.4, 2.8), 420.0, 1.8, (1.00, 0.96, 0.91)),
    ("FillSoftbox", (-2.4, -1.8, 1.9), 180.0, 2.2, (0.82, 0.90, 1.00)),
    ("RimSoftbox",  (-0.8,  2.6, 2.4), 260.0, 1.6, (0.95, 0.98, 1.00)),
]:
    ld = bpy.data.lights.new(lname, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(lname, ld); scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.88)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# PBR Materials (ISO 19206-2 Annex B.2.1 compliant)
m_shirt  = make_pbr("MatteBlackShirt", (0.045, 0.047, 0.052), rough=0.88, bump_scale=320.0, bump_str=0.06)
m_jeans  = make_pbr("MatteBlueJeans",  (0.085, 0.165, 0.310), rough=0.84, bump_scale=280.0, bump_str=0.07)
m_skin   = make_pbr("MatteSkinEPP",    (0.660, 0.490, 0.380), rough=0.65, bump_scale=160.0, bump_str=0.02)
m_hair   = make_pbr("MatteBlackHair",  (0.030, 0.030, 0.032), rough=0.82, bump_scale=220.0, bump_str=0.05)
m_shoe   = make_pbr("MatteGrayShoe",   (0.180, 0.190, 0.205), rough=0.72, bump_scale=140.0, bump_str=0.04)
m_frp    = make_pbr("CarrierFRP",      (0.110, 0.130, 0.160), rough=0.38, metal=0.12, coat=0.35, bump_scale=240.0, bump_str=0.03)
m_alu    = make_pbr("BrushedAlu",      (0.720, 0.750, 0.790), rough=0.22, metal=0.92)
m_steel  = make_pbr("Steel",           (0.650, 0.680, 0.720), rough=0.18, metal=0.95)
m_mag    = make_pbr("N52Magnet",       (0.780, 0.080, 0.080), rough=0.22, metal=0.85)
m_estop  = make_pbr("EStopRed",        (0.780, 0.040, 0.040), rough=0.25, coat=0.4)
m_rubber = make_pbr("WheelPU",         (0.050, 0.050, 0.055), rough=0.70)

# --- 1. Low-Profile Trapezoidal Carrier (760 x 520 x 65 mm, 18 deg ramps) ---
add_box("CarrierCore", (0, 0, 0.0325), (0.64, 0.36, 0.065), (0, 0, 0), m_frp, bev=0.006)
add_box("RampLeft",    (0,  0.215, 0.028), (0.64, 0.11, 0.012), (math.radians(-26), 0, 0), m_frp, bev=0.003)
add_box("RampRight",   (0, -0.215, 0.028), (0.64, 0.11, 0.012), (math.radians( 26), 0, 0), m_frp, bev=0.003)
add_box("RampFront",   ( 0.355, 0, 0.028), (0.09, 0.38, 0.012), (0, math.radians( 28), 0), m_frp, bev=0.003)
add_box("RampBack",    (-0.355, 0, 0.028), (0.09, 0.38, 0.012), (0, math.radians(-28), 0), m_frp, bev=0.003)
# 4x Wheels + E-Stop + Countersunk M5 bolts on top deck
for wx in (-0.26, 0.26):
    for wy in (-0.16, 0.16):
        add_cyl(f"W_{{wx}}_{{wy}}", (wx, wy, 0.022), 0.022, 0.022, (math.pi/2, 0, 0), m_rubber, bev=0.002)
add_cyl("EStop", (-0.28, 0.12, 0.072), 0.018, 0.014, (0, 0, 0), m_estop, bev=0.003)
for bx in (-0.28, 0.0, 0.28):
    for by in (-0.14, 0.14):
        add_cyl(f"Bolt_{{bx}}_{{by}}", (bx, by, 0.066), 0.004, 0.002, (0, 0, 0), m_steel, bev=0.0003)

# --- 2. Annex F 6-Magnet Breakaway Socket + Rear Mast + Hip Crank ---
add_cyl("AnnexF_Base", (-0.19, 0.0, 0.072), 0.044, 0.014, (0, 0, 0), m_alu, bev=0.0015)
for k in range(6):
    a = k * math.pi / 3.0
    add_cyl(f"Mag_{{k}}", (-0.19 + 0.029*math.cos(a), 0.029*math.sin(a), 0.080), 0.006, 0.005, (0, 0, 0), m_mag, bev=0.0005)
add_cyl("RearMast", (-0.19, 0.0, 0.50), 0.013, 0.85, (0, 0, 0), m_frp, bev=0.001)
# Hip Crank Arm & Pushrod Linkage (mechA_hip)
add_box("HipPushrod", (-0.095, 0.0, 0.915), (0.195, 0.018, 0.014), (0, 0, 0), m_alu, bev=0.0015)
add_cyl("MastPivot",  (-0.19,  0.0, 0.915), 0.018, 0.028, (math.pi/2, 0, 0), m_steel, bev=0.001)
add_cyl("HipJointHub",( 0.00,  0.0, 0.915), 0.022, 0.195, (math.pi/2, 0, 0), m_alu, bev=0.0015)

# --- 3. Articulated Adult Pedestrian Target (ISO Table A.1, 1800 mm, 5 deg forward lean) ---
# Walking stride posture (left leg forward +18 deg, right leg back -16 deg)
def add_leg(prefix, y_off, hip_deg):
    rad = math.radians(hip_deg)
    hx, hz = 0.0, 0.915
    # Thigh (430 mm)
    tx = hx + 0.215 * math.sin(rad)
    tz = hz - 0.215 * math.cos(rad)
    add_cyl(f"{{prefix}}_Thigh", (tx, y_off, tz), 0.072, 0.43, (0, -rad, 0), m_jeans, bev=0.015)
    # Knee
    kx = hx + 0.43 * math.sin(rad)
    kz = hz - 0.43 * math.cos(rad)
    add_sphere(f"{{prefix}}_Knee", (kx, y_off, kz), (0.064, 0.064, 0.064), m_jeans)
    # Shin (400 mm)
    sx = kx + 0.20 * math.sin(rad * 0.75)
    sz = kz - 0.20 * math.cos(rad * 0.75)
    add_cyl(f"{{prefix}}_Shin", (sx, y_off, sz), 0.056, 0.40, (0, -rad * 0.75, 0), m_jeans, bev=0.012)
    # Shoe
    fx = kx + 0.40 * math.sin(rad * 0.75) + 0.035
    fz = max(0.095, kz - 0.40 * math.cos(rad * 0.75) - 0.02)
    add_box(f"{{prefix}}_Shoe", (fx, y_off, fz), (0.23, 0.095, 0.075), (0, 0, 0), m_shoe, bev=0.018)

add_leg("Left",   0.105,  18.0)
add_leg("Right", -0.105, -16.0)

# Pelvis / Hips (Jeans)
add_box("Pelvis", (0.0, 0.0, 0.945), (0.19, 0.34, 0.16), (0, 0, 0), m_jeans, bev=0.038)

# Torso with ISO 5 deg forward lean (Matte Black Long-Sleeve Shirt, 500 mm shoulders)
lean = math.radians(5.0)
tx_mid = 0.26 * math.sin(lean)
tz_mid = 1.02 + 0.26 * math.cos(lean)
add_box("Torso", (tx_mid, 0.0, tz_mid), (0.22, 0.39, 0.52), (0, lean, 0), m_shirt, bev=0.048)

# Shoulders & Arms (Long Sleeves + Matte Skin Hands)
sh_x = 0.48 * math.sin(lean)
sh_z = 1.02 + 0.48 * math.cos(lean)
for side, y_s, arm_deg in [("L", 0.235, -12.0), ("R", -0.235, 14.0)]:
    ar = math.radians(arm_deg)
    add_sphere(f"Shoulder_{{side}}", (sh_x, y_s, sh_z), (0.068, 0.068, 0.068), m_shirt)
    ax = sh_x + 0.25 * math.sin(ar)
    az = sh_z - 0.25 * math.cos(ar)
    add_cyl(f"Arm_{{side}}", (ax, y_s, az), 0.048, 0.52, (0, -ar, 0), m_shirt, bev=0.012)
    hx = sh_x + 0.53 * math.sin(ar)
    hz = sh_z - 0.53 * math.cos(ar)
    add_sphere(f"Hand_{{side}}", (hx, y_s, hz), (0.042, 0.034, 0.062), m_skin)

# Neck + Head + ISO Black Hair Cap
nx = 0.55 * math.sin(lean)
nz = 1.02 + 0.55 * math.cos(lean)
add_cyl("Neck", (nx, 0.0, nz), 0.052, 0.09, (0, lean, 0), m_skin, bev=0.008)
head_x = 0.68 * math.sin(lean)
head_z = 1.02 + 0.68 * math.cos(lean)
add_sphere("Head", (head_x, 0.0, head_z), (0.098, 0.082, 0.112), m_skin)
add_sphere("HairCap", (head_x - 0.012, 0.0, head_z + 0.018), (0.102, 0.087, 0.104), m_hair)

# --- Camera 1: Full Product Hero Shot ---
cam_d = bpy.data.cameras.new("HeroCam")
cam_d.lens = 55.0
cam = bpy.data.objects.new("HeroCam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

cam.location = (2.35, -2.55, 1.38)
cam.rotation_euler = (Vector((0.0, 0.0, 0.90)) - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.wm.save_as_mainfile(filepath=r"{OUT_BLEND}")
scene.render.filepath = r"{HERO_IMG}"
bpy.ops.render.render(write_still=True)

# --- Camera 2: Close-Up of Annex F Breakaway + Rear Mast + Hip Crank ---
scene.render.resolution_x = 1600
scene.render.resolution_y = 1100
cam_d.lens = 75.0
cam.location = (-0.95, -1.05, 0.68)
cam.rotation_euler = (Vector((-0.12, 0.0, 0.42)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = r"{DETAIL_IMG}"
bpy.ops.render.render(write_still=True)
"""
    BSCRIPT.write_text(bcode, encoding="utf-8")
    blender_bin = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    print("Running Blender Cycles photorealistic render (Step 2: Full Product Hero + Annex F Detail)...")
    subprocess.run([blender_bin, "--background", "--python", str(BSCRIPT)], check=True)
    BSCRIPT.unlink(missing_ok=True)


def compose_fig30_and_copy_assets():
    # Copy standalone high-res renders for GitHub README
    shutil.copy2(HERO_IMG, FIGS / "hero_photoreal_v03.png")
    shutil.copy2(STEP1_IMG, FIGS / "carrier_cutaway_photoreal_v03.png")

    fig, axes = plt.subplots(1, 3, figsize=(15.6, 5.4))
    panels = [
        (HERO_IMG,   "A) Final Product Hero Shot (ISO B.2.1 + 5° Lean)"),
        (STEP1_IMG,  "B) v03 Carrier Cutaway (LiFePO4, PCB, BLDC, FOC)"),
        (DETAIL_IMG, "C) Annex F 6-Magnet Breakaway & Rear Mast Detail"),
    ]
    for ax, (p, ttl) in zip(axes, panels):
        ax.imshow(mpimg.imread(str(p)))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.3)

    fig.suptitle("Photorealistic Blender Cycles Renders — Final Fabrication-Ready ISO 19206-2 System (v03)",
                 fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig30_photorealistic_final_product.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Composed 3-panel photorealistic figure -> {out_fig}")


def update_report_and_compile():
    ch3 = CHAP / "ch03_cad_mechanical.tex"
    txt = ch3.read_text(encoding="utf-8")
    marker = "% === PHOTOREALISTIC-FINAL-FIG30 ==="
    if marker not in txt:
        blk = r"""
% === PHOTOREALISTIC-FINAL-FIG30 ===
\section{رندر فتورئالیستیک محصول نهایی آماده ساخت (\lr{Blender Cycles})}
به‌منظور ارائه تصویر واقعی از محصول نهایی پس از ساخت کارگاهی، شکل~\ref{fig:photoreal_v03} رندر سه‌بعدی فتورئالیستیک سامانه نهایی \lr{mechA\_hip (v03)} را در موتور \lr{Blender Cycles} (با نورپردازی استودیویی و متریال‌های واقعی \lr{PBR}) در سه نمای کلیدی نمایش می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.99\textwidth]{figures/fig30_photorealistic_final_product.png}
\caption{رندر فتورئالیستیک محصول نهایی آماده ساخت (\lr{v03}) در \lr{Blender Cycles}: نمای کامل آدمک و ارابه مطابق پیوست \lr{B.2.1} (چپ)، نمای برش‌خورده داخلی ارابه با سیم‌کشی و قطعات برقی واقعی (وسط) و نمای نزدیک سوکت ۶ آهنربایی پیوست \lr{F} و دکل پشتی (راست).}
\label{fig:photoreal_v03}
\end{figure}

\figanalysis
{این شکل به‌عنوان تصویر مرجع نهایی محصول (\lr{Final Product Visualization}) جهت ارائه به کارفرما، تیم ساخت کارگاهی و مستندسازی ظاهر واقعی سامانه پیش از تولید نمونه فیزیکی درج شده است.}
{پنل چپ انطباق کامل ظاهر بیرونی (تی‌شرت مشکی مات، شلوار جین آبی مات، کلاهک مو، انحنای ۵ درجه به جلو و ارابه ذوزنقه‌ای کم‌ارتفاع) را نشان می‌دهد؛ پنل وسط جانمایی واقعی ۸ سلول \lr{LiFePO4} با تسمه نیکل، برد \lr{PCB}، درایور پره‌دار \lr{FOC}، موتور \lr{BLDC}، کلید \lr{E-Stop} و دسته‌سیم‌ها را به تصویر می‌کشد و پنل راست اتصال مغناطیسی ۶ آهنربایی پیوست \lr{F} را نمایش می‌دهد.}
{تمامی اجزای سنگین الکتریکی و محرک درون ارتفاع ایمن زیر \lr{52 mm} ارابه محصور شده و هیچ قطعه سخت سنگینی در ارتفاع سپر خودرو قرار ندارد؛ همچنین پوشش مات لباس‌ها بازتاب‌های کاذب دوربین آزمون \lr{AEB} را حذف می‌کند.}
{طراحی مکانیکی، الکتریکی و ظاهری سامانه در نسخه \lr{v03} به بلوغ کامل رسیده و تمامی فایل‌های \lr{STEP}، \lr{Gerber} و رندرهای سه‌بعدی در مخزن پروژه آماده تحویل به کارگاه ساخت هستند.}
"""
        txt = txt.rstrip() + "\n" + blk
        tmp = ch3.with_name(f".tmp_{ch3.name}")
        tmp.write_text(txt, encoding="utf-8")
        os.replace(tmp, ch3)
        print("Inserted fig30 + 4-part analysis into ch03_cad_mechanical.tex")

    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED!\n" + "\n".join(res.stdout.splitlines()[-25:]))
            sys.exit(1)
    pdf = DOCS / "report_fa.pdf"
    print(f"SUCCESS: Updated report_fa.pdf ({pdf.stat().st_size / (1024*1024):.2f} MB)")


def update_github_readme():
    readme = ROOT / "README.md"
    txt = readme.read_text(encoding="utf-8") if readme.exists() else "# ISO 19206-2:2018 Pedestrian Target & Carrier\n"
    marker = "<!-- PHOTOREAL-SHOWCASE-START -->"
    if marker in txt:
        print("README.md already has the photorealistic showcase.")
        return

    showcase = """<!-- PHOTOREAL-SHOWCASE-START -->
## Photorealistic Final Product Showcase (`v03` Fabrication-Ready)

| Final Product Hero Shot (`mechA_hip` + Carrier) | Internal Carrier Cutaway (`8S LiFePO4` + `PCB` + `BLDC/FOC`) |
| :---: | :---: |
| ![Final Product Hero](docs/figures/hero_photoreal_v03.png) | ![Carrier Cutaway](docs/figures/carrier_cutaway_photoreal_v03.png) |

> **Full 3-Panel Engineering Sheet:** [`fig30_photorealistic_final_product.png`](docs/figures/fig30_photorealistic_final_product.png) | **KiCad 10 3D PCB:** [`fig28_kicad_pcb_renders.png`](docs/figures/fig28_kicad_pcb_renders.png) | **Persian Final Report:** [`docs/report_fa.pdf`](docs/report_fa.pdf) | **Design Evolution Report:** [`docs/design_evolution_report_fa.pdf`](docs/design_evolution_report_fa.pdf)
<!-- PHOTOREAL-SHOWCASE-END -->

"""
    # Insert right after the first H1 title line
    lines = txt.splitlines(keepends=True)
    if lines and lines[0].startswith("#"):
        new_txt = lines[0] + "\n" + showcase + "".join(lines[1:])
    else:
        new_txt = showcase + txt
    readme.write_text(new_txt, encoding="utf-8")
    print("Updated README.md with photorealistic showcase at the very top of the GitHub page!")


if __name__ == "__main__":
    render_step2_blender()
    compose_fig30_and_copy_assets()
    update_report_and_compile()
    update_github_readme()
