"""Geometry helpers for PT-Breakaway-Simulator."""

from config import SocketConfig
from models.annex_f_socket import magnet_ring_coordinates_mm


def socket_summary(cfg: SocketConfig) -> dict:
    coords = magnet_ring_coordinates_mm(cfg)
    return {
        "magnet_count": len(coords),
        "pitch_circle_radius_mm": cfg.pitch_circle_radius_mm,
        "coordinates_mm": coords,
    }
