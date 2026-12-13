"""Paints the icon of Crucible Tremor (Devonia's miracle) (160 x 180, same parchment scroll as the other miracles).

The parchment is taken at build time from the game's own miracle icons (their glows are additive, so the darkest
pixel of several icons is close to the bare scroll); the golden ground wave on it is painted here from scratch.
"""
from __future__ import annotations

import numpy as np

W, H = 160, 180


def _smooth(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def parchment(icons: list[np.ndarray]) -> np.ndarray:
    stack = np.stack(icons)
    lum = stack[..., :3] @ np.array([0.30, 0.59, 0.11], dtype=np.float32)
    lum = np.where(stack[..., 3] > 200, lum, lum + 1000)  # prefer opaque pixels
    pick = lum.argmin(axis=0)
    base = np.take_along_axis(stack, pick[None, ..., None], axis=0)[0].copy()
    base[..., 3] = np.median(stack[..., 3], axis=0)
    return base


def _over(base: np.ndarray, colour, alpha: np.ndarray) -> None:
    a = np.clip(alpha, 0, 1)[..., None]
    base[..., :3] = base[..., :3] * (1 - a) + np.array(colour, dtype=np.float32) * a
    base[..., 3] = np.maximum(base[..., 3], a[..., 0] * 255)


def _add(base: np.ndarray, colour, alpha: np.ndarray) -> None:
    a = np.clip(alpha, 0, 1)[..., None]
    c = np.array(colour, dtype=np.float32)
    base[..., :3] = 255 - (255 - base[..., :3]) * (1 - c * a / 255)  # screen blend
    base[..., 3] = np.maximum(base[..., 3], a[..., 0] * 235)


def _triangle(x, y, p0, p1, p2) -> np.ndarray:
    def side(a, b):
        d = np.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
    orient = np.sign((p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]))
    s = np.stack([side(p0, p1), side(p1, p2), side(p2, p0)]) * orient
    return _smooth(-0.8, 0.8, s.min(axis=0))


def paint(base: np.ndarray, seed: int = 5800) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = base.copy()
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 79.0, 116.0
    ex, ey = (x - cx), (y - cy) / 0.42  # flattened to read as a ring lying on the ground
    r = np.hypot(ex, ey)
    ang = np.arctan2(ey, ex)

    # amber haze and scorched earth under the glow so the gold stands out on the light parchment
    _over(img, (150, 82, 14), 0.62 * (1 - _smooth(28, 74, np.hypot((x - cx) / 1.02, (y - 90) / 1.12))))
    _over(img, (46, 24, 8), 0.90 * (1 - _smooth(36, 78, r)))
    _over(img, (58, 32, 12), 0.60 * (1 - _smooth(0, 50, np.hypot((x - cx) / 0.9, (y - 78) / 1.3))))

    ragged = 1 + 0.022 * np.sin(ang * 9 + 1.3) + 0.014 * np.sin(ang * 17 + 0.4)
    for radius, width, strength in ((66.0, 4.2, 1.0), (47.0, 3.2, 0.92), (27.0, 3.0, 0.85)):
        d = np.abs(r * ragged - radius)
        _add(img, (255, 150, 30), strength * np.exp(-(d / (width * 2.4)) ** 2) * 0.75)
        _add(img, (255, 226, 130), strength * np.exp(-(d / width) ** 2))

    # light thrown up from the point of impact
    column = np.exp(-((x - cx) / (5.0 + (cy - y).clip(0) * 0.13)) ** 2) * _smooth(18, 108, y) * (1 - _smooth(cy, cy + 6, y))
    _add(img, (255, 168, 40), column * 0.95)
    _add(img, (255, 240, 180), column ** 3 * 0.95)

    # rays and rock shards flung outwards
    for k, a in enumerate(np.linspace(-2.75, -0.39, 7)):
        length = 52 + 18 * ((k * 7) % 3)
        px, py = cx + np.cos(a) * length, cy + np.sin(a) * length
        nx, ny = -np.sin(a) * 3.0, np.cos(a) * 3.0
        _add(img, (255, 196, 70), 0.85 * _triangle(x, y, (cx + nx, cy + ny), (cx - nx, cy - ny), (px, py)))
    for _ in range(11):
        a = rng.uniform(-2.9, -0.24)
        dist = rng.uniform(28, 60)
        px, py = cx + np.cos(a) * dist * 1.05, cy + np.sin(a) * dist * 0.9
        s = rng.uniform(3.5, 8.0)
        pts = [(px + np.cos(t) * s * rng.uniform(0.7, 1.3), py + np.sin(t) * s * rng.uniform(0.7, 1.3))
               for t in rng.uniform(0, 1.5) + np.array([0.0, 1.5, 3.1, 4.6])]
        mid = (px + s * 0.1, py - s * 0.1)
        # four facets, lit from the impact below
        for i, shade in enumerate(((92, 66, 40), (178, 124, 58), (232, 180, 90), (66, 46, 30))):
            _over(img, shade, 0.95 * _triangle(x, y, pts[i], pts[(i + 1) % 4], mid))

    core = np.hypot((x - cx) / 1.5, y - cy)
    _add(img, (255, 200, 80), np.exp(-(core / 17) ** 2))
    _add(img, (255, 250, 220), np.exp(-(core / 7.5) ** 2))
    return np.clip(img, 0, 255)
