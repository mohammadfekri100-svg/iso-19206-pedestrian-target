"""Parameter sweep over residual air gap."""

from config import SocketConfig
from models.annex_f_socket import nominal_pull_force_n


def sweep_air_gap_mm(gaps_mm: list[float]) -> list[dict]:
    rows = []
    for g in gaps_mm:
        cfg = SocketConfig(residual_air_gap_mm=g)
        rows.append({"gap_mm": g, "pull_n": round(nominal_pull_force_n(cfg), 2)})
    return rows
