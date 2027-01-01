<div align="center">

# ISO 19206 Pedestrian Target
### CAD Geometry (STEP / STL) & Crash-Impact Simulation Assets

[![Standard](https://img.shields.io/badge/Standard-ISO%2019206-1F2937?style=for-the-badge)](https://www.iso.org/)
[![CAD](https://img.shields.io/badge/CAD-STEP%20%7C%20STL-0284C7?style=for-the-badge)](#included-assets)
[![Blender](https://img.shields.io/badge/Simulation-Blender%205.3.1-EA7600?style=for-the-badge&logo=blender&logoColor=white)](#simulation-workflow)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0008--2630--2601-A6CE39?style=for-the-badge&logo=orcid&logoColor=white)](https://orcid.org/0009-0008-2630-2601)

*Parametric CAD models and headless 3D crash-impact simulation assets aligned with ISO 19206 pedestrian target specifications.*

[Overview](#overview) • [Included Assets](#included-assets) • [Simulation Workflow](#simulation-workflow) • [Repository Structure](#repository-structure) • [Author](#author)

</div>

<p align="center">
  <img src="docs/figures/hero_photoreal_v03.png" alt="ISO 19206 Pedestrian Target Preview" width="820" />
</p>


---

## Overview

This repository provides engineered 3D CAD models and simulation-ready assets for an **ISO 19206 Pedestrian Target** used in active safety testing, ADAS evaluation, and biomechanical impact analysis. All geometries and Blender scenes are organized for reproducible, headless CLI rendering and physics simulation workflows.

---

## Included Assets

| Category | Formats / Tools | Description |
| :--- | :--- | :--- |
| **CAD Geometry** | `.step`, `.stl` | Dimensionally consistent pedestrian target assemblies and watertight meshes |
| **3D Simulation** | `Blender 5.3.1` (`.blend`, `.py`) | Crash-impact scene setup, lighting, camera rigs, and physics configurations |
| **Documentation** | Markdown / Media | Reference dimensions, coordinate conventions, and simulation outputs |

---

## Simulation Workflow

Run headless rendering or simulation scripts with **Blender 5.3.1** on macOS:

```bash
/Applications/Blender.app/Contents/MacOS/Blender \
  --background path/to/scene.blend \
  --python path/to/script.py
```

---

## Repository Structure

```text
iso/
├── EXPERIMENTS.md
├── PT-Breakaway-Simulator/
│   ├── README.md
│   ├── config.py
│   ├── docs/
│   ├── models/
│   ├── outputs/
│   ├── requirements.txt
│   ├── simulation/
│   └── tests/
├── README.md
├── blender/
│   ├── poc_generate_video.py
│   ├── pt_aeb_poc.py
│   └── render_scenario.py
├── breakaway_design_workspace.py
├── cad/
├── cad_gen/
│   ├── __init__.py
│   ├── build_pt_cad.py
│   └── build_pt_cad_v3.py
├── data/
│   ├── __init__.py
│   ├── ai_export/
│   ├── db_manager.py
│   └── exports/
├── docs/
│   ├── assets/
│   ├── design_evolution_report_fa.pdf
│   ├── design_evolution_report_fa.tex
│   ├── fa_chapters/
│   ├── figures/
│   ├── fonts/
│   ├── optimization_modeling.md
│   └── report.pdf
├── electrical/
│   ├── electrical_bom_iran.csv
│   ├── firmware/
│   └── kicad/
├── jobs/
│   ├── done/
│   ├── pending/
│   └── running/
├── media/
│   ├── ground_truth.csv
│   └── runs/
├── optimization/
│   ├── __init__.py
│   ├── cv_feedback.json
│   ├── cv_feedback_iter2_clean.json
│   ├── iteration_01_selected.json
│   ├── iteration_02_selected.json
│   └── optimize_pt.py
├── outputs/
│   ├── blender/
│   ├── cad/
│   ├── kicad_real/
│   └── phase01/
├── pt_core/
│   ├── __init__.py
│   ├── iran_cost_model.py
│   └── specs.py
├── requirements.txt
├── scripts/
│   ├── add_final_4optima_visuals.py
│   ├── analyze_db.py
│   ├── archive_run.py
│   ├── build_breakaway_cad.py
│   ├── build_breakaway_closeup_blender.py
│   ├── build_clean_kicad10_project.py
│   ├── build_design_evolution_report.py
│   └── build_phase2_electrical.py
└── simulation/
    └── eval_v01_yolov8m_pose.py
```

---

## Author

**Mohammad Reza Fekri**  
Department of Sports Engineering, University of Tehran  
- GitHub: [@mohammadfekri100-svg](https://github.com/mohammadfekri100-svg)
- ORCID: [0009-0008-2630-2601](https://orcid.org/0009-0008-2630-2601)
