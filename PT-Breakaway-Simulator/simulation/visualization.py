"""Save parameter sweep plot to outputs/reports."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from simulation.parameter_sweep import sweep_air_gap_mm


def save_gap_sweep_plot(out_path: Path) -> Path:
    gaps = [0.05, 0.15, 0.25, 0.5, 1.0, 2.0]
    rows = sweep_air_gap_mm(gaps)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot([r["gap_mm"] for r in rows], [r["pull_n"] for r in rows], marker="o")
    ax.set_xlabel("Residual Air Gap [mm]")
    ax.set_ylabel("Nominal Pull Force [N]")
    ax.set_title("Annex F Gap Sensitivity")
    ax.grid(True, ls="--", alpha=0.4)
    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out_path
