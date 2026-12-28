# Experiments & Version Registry

Central tracking log for Blender versions, scripts, rendered scenarios, and Google Colab validation outputs.

## Naming Convention
- **Run ID:** `<Scenario>_v<Ver>_<Tag>_<Res>` (e.g., `S1_v02_ik_720p`, `S6_v02_staticArms_720p`)
- **Blender Scripts (`blender/`):** `sim_v<Ver>_<short_desc>.py`
- **Colab Notebooks (`simulation/`):** `eval_v<Ver>_<model>.ipynb`
- **Run Archive (`media/runs/<RUN_ID>/`):**
  - `video.mp4` (local Mac only, ignored by Git)
  - `ground_truth.csv`, `metadata.json`, `colab_results.csv`, `plots.png` (tracked in Git)

---

## Run Log

| Run ID | Date | Scenario | Blender Ver | Script | Git Commit | Local Video Path | Colab Eval / Status | Notes |
| :--- | :--- | :---: | :---: | :--- | :---: | :--- | :--- | :--- |
| `S1_v01_box_480p` | 2026-12-28 | S1 | 5.3.1 | `blender/poc_generate_video.py` | `a92a6e2` | `media/poc_scenario.mp4` | Pending | Initial cube-based PoC (640x480, 30fps) |
| `S1_v02_ik_720p` | 2026-12-28 | S1 | 5.3.1 | `blender/pt_aeb_poc.py` | `cba2c59` | `media/runs/S1_v02_ik_720p/S1_v02_ik_720p.mp4` | Pending | 1280x720, 16 samples, 2-link IK gait, Eevee |
