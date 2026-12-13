"""Renders the Ring of the Crucible inventory icon (160x180 RGBA) with a small numpy SDF ray marcher.

Own art, no game or Elden Ring pixels: an antique gold signet whose face carries a coiled, ribbed horn (the primordial
Crucible) around an amber ember, on a braided band. Deterministic.

  python -B tools\\porty\\ring_icon.py --out <png> [--scale 4]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bc3 import write_png  # noqa: E402

W, H = 160, 180
FACE_R = 0.62


def _rot(ax: float, ay: float, az: float) -> np.ndarray:
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return z @ y @ x


# object -> world; the face looks to the viewer, turned a little left and up; the band runs back to the right
ROT = _rot(-0.20, 0.70, -0.22)


def _relief(x: np.ndarray, y: np.ndarray):
    """Height of the face ornament and a material mask (0 gold, 1 horn, 2 ember, 3 dark recess)."""
    r = np.hypot(x, y) + 1e-9
    th = np.arctan2(y, x)
    h = np.zeros_like(r)
    mat = np.full(r.shape, 3.0)
    # coiled horn: a logarithmic spiral whose thickness grows outwards, with growth ribs
    turn = ((th + 0.4) / (2 * np.pi)) % 1.0
    horn_d = np.full(r.shape, 9.0)
    horn_w = np.zeros_like(r)
    along = np.zeros_like(r)
    for k in range(2):
        s = turn + k                      # 0..2 turns
        centre = 0.15 + 0.17 * s ** 1.12
        width = 0.030 + 0.052 * s
        d = np.abs(r - centre) / width
        pick = d < horn_d
        horn_d, horn_w, along = np.where(pick, d, horn_d), np.where(pick, width, horn_w), np.where(pick, s, along)
    on = (horn_d < 1.0) & (r < 0.50)
    ribs = 0.80 + 0.20 * np.abs(np.sin(along * 38.0 + 2.5 * horn_d)) ** 0.45
    h = np.where(on, np.sqrt(np.clip(1 - horn_d ** 2, 0, 1)) * (horn_w * 1.25) * ribs, h)
    mat = np.where(on, 1.0, mat)
    # raised rim with beads
    rim = np.clip(1 - ((r - 0.555) / 0.055) ** 2, 0, 1)
    beads = 0.55 + 0.45 * np.abs(np.sin(th * 13.0)) ** 0.6
    h = np.where(rim > 0, np.maximum(h, np.sqrt(rim) * 0.075 * beads), h)
    mat = np.where(rim > 0, 0.0, mat)
    # ember in the heart of the coil
    gem = np.clip(1 - (r / 0.135) ** 2, 0, 1)
    h = np.where(gem > 0, np.maximum(h, np.sqrt(gem) * 0.13), h)
    mat = np.where(gem > 0, 2.0, mat)
    return h, mat


def _sdf(p: np.ndarray):
    """p: (..., 3) in object space. Returns distance and material."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    r = np.hypot(x, y)
    h, mat = _relief(x, y)
    # signet: rounded disc, face towards -z
    dr = r - FACE_R + 0.05
    dz = np.abs(z) - 0.12 + 0.05
    disc = np.hypot(np.maximum(dr, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dr, dz), 0) - 0.05
    front = np.maximum(r - FACE_R + 0.03, (-z - 0.12) - h)
    signet = np.minimum(disc, np.where(z < 0, front * 0.55, 9.0))
    # band: a vertical loop (y-z plane) running back from the signet, two twisted strands braided on it
    cz, ring_r = 0.60, 0.62
    qy, qz = y - 0.03, z - cz
    rad = np.hypot(qy, qz)
    ang = np.arctan2(qz, qy)
    a, b = rad - ring_r, x
    twist = np.arctan2(b, a)
    braid = 0.020 * np.sin(2 * twist + ang * 18.0)
    band = (np.hypot(a, b / 1.45) - (0.092 + braid)) * 0.8
    d = np.minimum(signet, band)
    mat = np.where(band < signet, 0.0, np.where((r < FACE_R) & (z < -0.05), mat, 0.0))
    return d, mat


def _noise(p: np.ndarray, f: float) -> np.ndarray:
    q = p * f
    return (np.sin(q[..., 0] * 1.7 + np.sin(q[..., 1] * 2.3)) * np.sin(q[..., 1] * 1.9 + np.sin(q[..., 2] * 2.9))
            * np.sin(q[..., 2] * 2.1 + np.sin(q[..., 0] * 1.3)))


def render(scale: int = 4) -> np.ndarray:
    w, h = W * scale, H * scale
    px = 1.68 / w                                   # orthographic: object units per pixel
    xs = (np.arange(w) - w * 0.42) * px
    ys = (np.arange(h) - h * 0.46) * px             # +y down
    gx, gy = np.meshgrid(xs, ys)
    origin = np.stack([gx, gy, np.full_like(gx, -3.0)], -1)
    direction = np.array([0.0, 0.0, 1.0])
    to_obj = ROT.T
    o = origin @ to_obj.T
    d = to_obj @ direction
    t = np.zeros((h, w))
    alive = np.ones((h, w), bool)
    hit = np.zeros((h, w), bool)
    for _ in range(220):
        idx = np.nonzero(alive)
        if not idx[0].size:
            break
        dist, _m = _sdf(o[idx] + d * t[idx][:, None])
        done = dist < 0.0015
        hit[idx] = done
        t[idx] += np.clip(dist * 0.8, 0.001, 0.2)
        alive[idx] = ~done & (t[idx] < 6.0)

    rgba = np.zeros((h, w, 4))
    idx = np.nonzero(hit)
    p = o[idx] + d * t[idx][:, None]
    _, mat = _sdf(p)
    e = 0.004
    n = np.stack([_sdf(p + np.eye(3)[i] * e)[0] - _sdf(p - np.eye(3)[i] * e)[0] for i in range(3)], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    ao = np.ones(len(p))
    for k, step in enumerate((0.02, 0.05, 0.10)):
        ao -= np.clip(step - _sdf(p + n * step)[0], 0, None) / step * (0.30 / (k + 1))
    ao = np.clip(ao, 0.18, 1)
    nw = n @ ROT.T
    key = np.array([-0.55, -0.70, -0.45]); key /= np.linalg.norm(key)
    fill = np.array([0.75, 0.25, -0.55]); fill /= np.linalg.norm(fill)
    view = np.array([0.0, 0.0, -1.0])
    refl = 2 * (nw @ view)[:, None] * nw - view
    diff = np.clip(nw @ key, 0, 1)
    spec = np.clip(refl @ key, 0, 1) ** 18
    spec2 = np.clip(refl @ fill, 0, 1) ** 8
    sky = np.clip(-refl[:, 1], 0, 1)

    base = np.array([[150, 112, 52],      # antique gold
                     [196, 160, 96],      # pale horn gold
                     [235, 120, 18],      # amber
                     [70, 46, 24]], float)[mat.astype(int)]
    grime = 1.0 + 0.16 * _noise(p, 9.0) + 0.10 * _noise(p, 27.0)
    col = base * (0.24 + 0.86 * diff + 0.22 * sky)[:, None] * (ao * grime)[:, None]
    col += (spec * 0.85 * ao)[:, None] * np.array([255, 224, 160]) * np.where(mat == 3, 0.2, 1.0)[:, None]
    col += (spec2 * 0.28 * ao)[:, None] * np.array([190, 150, 110])
    gem = mat == 2
    r_face = np.hypot(p[:, 0], p[:, 1])
    glow = np.clip(1 - r_face / 0.15, 0, 1)
    col[gem] = (np.array([150, 52, 6]) * (0.7 + 0.5 * diff[gem])[:, None]
                + glow[gem][:, None] ** 1.3 * np.array([150, 150, 70])
                + (np.clip(refl[gem] @ key, 0, 1) ** 40)[:, None] * 255)
    warm = np.clip(1 - np.abs(r_face - 0.16) / 0.16, 0, 1) * (p[:, 2] < -0.05) * (~gem)
    col += warm[:, None] * np.array([75, 28, 0])          # ember light spilling on the coil
    rgba[idx[0], idx[1], :3] = np.clip(col, 0, 255)
    rgba[idx[0], idx[1], 3] = 255

    # soft contact shadow below, like the vanilla icons
    sx, sy = (gx - 0.30) / 0.62, (gy - 0.70) / 0.14
    shadow = np.clip(1 - np.sqrt(sx ** 2 + sy ** 2), 0, 1) ** 0.7 * 190
    behind = (~hit) & (shadow > 0)
    rgba[behind] = np.stack([np.zeros(behind.sum())] * 3 + [shadow[behind]], -1)

    small = rgba.reshape(H, scale, W, scale, 4)
    alpha = small[..., 3].mean((1, 3))
    rgb = (small[..., :3] * small[..., 3:4]).sum((1, 3)) / np.maximum(small[..., 3:4].sum((1, 3)), 1)
    # slight unsharp mask: the vanilla icons are crisp painted photographs
    pad = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
    blur = sum(pad[i:i + H, j:j + W] for i in range(3) for j in range(3)) / 9
    rgb = np.where(alpha[..., None] > 250, np.clip(rgb + 0.55 * (rgb - blur), 0, 255), rgb)
    return np.concatenate([rgb, alpha[..., None]], -1).astype(np.float32)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scale", type=int, default=4)
    a = ap.parse_args()
    img = render(a.scale)
    write_png(a.out, img)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
