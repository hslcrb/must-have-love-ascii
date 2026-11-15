"""3D → 2D for the ASCII tree: yaw/pitch rotation with a soft perspective."""
from __future__ import annotations

import numpy as np


def rotate(points: np.ndarray, yaw: float, pitch: float = 0.0, roll: float = 0.0) -> np.ndarray:
    """Rotate (N,3) points: yaw about Y, pitch about X, roll about Z."""
    cy, sy = np.cos(yaw), np.sin(yaw)
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float32)
    p = points @ ry.T
    if pitch:
        cp, sp = np.cos(pitch), np.sin(pitch)
        rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]], dtype=np.float32)
        p = p @ rx.T
    if roll:
        cr, sr = np.cos(roll), np.sin(roll)
        rz = np.array([[cr, -sr, 0.0], [sr, cr, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)
        p = p @ rz.T
    return p


def project(
    points: np.ndarray,
    yaw: float = 0.0,
    pitch: float = 0.0,
    roll: float = 0.0,
    *,
    dist: float = 8.0,
    focal: float = 1200.0,
    center: tuple[float, float] = (540.0, 600.0),
    scale: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (screen_xy, depth). depth ~ 1/distance, larger = nearer."""
    p = rotate(points, yaw, pitch, roll) * scale
    z = p[:, 2] + dist
    z = np.maximum(z, 0.05)
    sx = focal * p[:, 0] / z + center[0]
    sy = -focal * p[:, 1] / z + center[1]
    near = (dist - p[:, 2]) / dist  # 0 = middle plane, +1 = nearest
    return np.stack([sx, sy], axis=1), near


def fib_sphere(n: int, radius: float = 1.0) -> np.ndarray:
    """Evenly spread points on a sphere (golden-angle spiral)."""
    i = np.arange(n, dtype=np.float32) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    theta = np.pi * (1.0 + 5.0 ** 0.5) * i
    return np.stack(
        [np.cos(theta) * np.sin(phi), np.cos(phi), np.sin(theta) * np.sin(phi)], axis=1
    ).astype(np.float32) * radius
