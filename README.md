# ISO 19206-2:2018 Articulated Pedestrian Target

<!-- PHOTOREAL-SHOWCASE-START -->
## Photorealistic Final Product Showcase (`v03` Fabrication-Ready)

| Final Product Hero Shot (`mechA_hip` + Carrier) | Internal Carrier Cutaway (`8S LiFePO4` + `PCB` + `BLDC/FOC`) |
| :---: | :---: |
| ![Final Product Hero](docs/figures/hero_photoreal_v03.png) | ![Carrier Cutaway](docs/figures/carrier_cutaway_photoreal_v03.png) |

> **Full 3-Panel Engineering Sheet:** [`fig30_photorealistic_final_product.png`](docs/figures/fig30_photorealistic_final_product.png) | **KiCad 10 3D PCB:** [`fig28_kicad_pcb_renders.png`](docs/figures/fig28_kicad_pcb_renders.png) | **Persian Final Report:** [`docs/report_fa.pdf`](docs/report_fa.pdf) | **Design Evolution Report:** [`docs/design_evolution_report_fa.pdf`](docs/design_evolution_report_fa.pdf)
<!-- PHOTOREAL-SHOWCASE-END -->


Design, kinematic simulation, and computer-vision validation of an articulated Pedestrian Target (PT) dummy compliant with **ISO 19206-2:2018** for Autonomous Emergency Braking (AEB-Pedestrian) evaluation.

## Project Structure
- `docs/`: LaTeX reports (XeLaTeX / xepersian) and standard notes
- `cad/`: 3D CAD assemblies and separated body parts
- `blender/`: Blender scenes and `bpy` parametric animation scripts (Annex D gait cycle)
- `simulation/`: Google Colab notebooks (`YOLOv8-Pose`, depth estimation, TTC/AEB logic) and MATLAB kinematic scripts
- `media/`: Rendered figures and validation plots
