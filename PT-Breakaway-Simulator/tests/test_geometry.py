import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import SocketConfig
from simulation.geometry import socket_summary
from simulation.static_analysis import evaluate_static_release


def test_socket_geometry_and_statics():
    cfg = SocketConfig()
    summary = socket_summary(cfg)
    assert summary["magnet_count"] == 6
    res = evaluate_static_release(cfg)
    assert res["nominal_pull_n"] > 0
