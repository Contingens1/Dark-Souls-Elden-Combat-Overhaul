"""Minimal BC3 (DXT5) block codec and PNG writer on numpy: enough to read and patch a rectangle of a game icon atlas."""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np


def _rgb565(c: np.ndarray) -> np.ndarray:
    r, g, b = (c >> 11) & 31, (c >> 5) & 63, c & 31
    return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], -1).astype(np.float32)


def _to565(rgb: np.ndarray) -> int:
    r, g, b = np.clip(rgb, 0, 255)
    return (int(round(r * 31 / 255)) << 11) | (int(round(g * 63 / 255)) << 5) | int(round(b * 31 / 255))


def _alpha_palette(a0: int, a1: int) -> np.ndarray:
    if a0 > a1:
        return np.array([a0, a1] + [((7 - i) * a0 + i * a1) / 7 for i in range(1, 7)], np.float32)
    return np.array([a0, a1] + [((5 - i) * a0 + i * a1) / 5 for i in range(1, 5)] + [0, 255], np.float32)


def decode_block(b: bytes) -> np.ndarray:
    abits = int.from_bytes(b[2:8], "little")
    alpha = _alpha_palette(b[0], b[1])[[(abits >> (3 * i)) & 7 for i in range(16)]]
    c0, c1, cbits = struct.unpack("<HHI", b[8:16])
    p0, p1 = _rgb565(np.array(c0)), _rgb565(np.array(c1))
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3])
    rgb = pal[[(cbits >> (2 * i)) & 3 for i in range(16)]]
    return np.concatenate([rgb, alpha[:, None]], 1).reshape(4, 4, 4)


def encode_block(px: np.ndarray) -> bytes:
    px = px.reshape(16, 4).astype(np.float32)
    a = px[:, 3]
    a0, a1 = int(round(a.max())), int(round(a.min()))
    apal = _alpha_palette(a0, a1)
    aidx = np.abs(a[:, None] - apal[None, :]).argmin(1)
    abits = sum(int(v) << (3 * i) for i, v in enumerate(aidx))
    rgb = px[:, :3]
    used = rgb[a > 8] if (a > 8).any() else rgb
    mean = used.mean(0)
    axis = np.linalg.eigh(np.cov((used - mean).T) if len(used) > 1 else np.eye(3))[1][:, -1]
    t = (used - mean) @ axis
    c0, c1 = _to565(mean + axis * t.max()), _to565(mean + axis * t.min())
    if c0 < c1:
        c0, c1 = c1, c0
    p0, p1 = _rgb565(np.array(c0)), _rgb565(np.array(c1))
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3])
    cidx = ((rgb[:, None, :] - pal[None, :, :]) ** 2).sum(2).argmin(1)
    cbits = sum(int(v) << (2 * i) for i, v in enumerate(cidx))
    return bytes([a0, a1]) + abits.to_bytes(6, "little") + struct.pack("<HHI", c0, c1, cbits)


class Dds:
    """A DXT5 DDS with mips; rectangles are read / written per level (only touched blocks are re-encoded)."""

    def __init__(self, data: bytes):
        if data[:4] != b"DDS " or data[84:88] != b"DXT5":
            raise ValueError("expected a DXT5 DDS")
        self.data = bytearray(data)
        self.height, self.width = struct.unpack_from("<II", data, 12)
        self.mips = max(1, struct.unpack_from("<I", data, 28)[0])

    def level(self, mip: int):
        off = 128
        for m in range(mip):
            off += self._size(m)
        return off, max(1, self.width >> mip), max(1, self.height >> mip)

    def _size(self, m: int) -> int:
        w, h = max(1, self.width >> m), max(1, self.height >> m)
        return ((w + 3) // 4) * ((h + 3) // 4) * 16

    def _blocks(self, mip, x0, y0, x1, y1):
        off, w, _ = self.level(mip)
        bw = (w + 3) // 4
        for by in range(y0 // 4, (y1 + 3) // 4):
            for bx in range(x0 // 4, (x1 + 3) // 4):
                yield bx, by, off + (by * bw + bx) * 16

    def read(self, x0, y0, x1, y1, mip=0) -> np.ndarray:
        ox, oy = x0 // 4 * 4, y0 // 4 * 4
        canvas = np.zeros(((y1 + 3) // 4 * 4 - oy, (x1 + 3) // 4 * 4 - ox, 4), np.float32)
        for bx, by, p in self._blocks(mip, x0, y0, x1, y1):
            canvas[by * 4 - oy:by * 4 - oy + 4, bx * 4 - ox:bx * 4 - ox + 4] = decode_block(bytes(self.data[p:p + 16]))
        return canvas[y0 - oy:y1 - oy, x0 - ox:x1 - ox]

    def write(self, x0, y0, rgba: np.ndarray, mip=0) -> None:
        x1, y1 = x0 + rgba.shape[1], y0 + rgba.shape[0]
        for bx, by, p in self._blocks(mip, x0, y0, x1, y1):
            blk = decode_block(bytes(self.data[p:p + 16]))
            for j in range(4):
                for i in range(4):
                    x, y = bx * 4 + i, by * 4 + j
                    if x0 <= x < x1 and y0 <= y < y1:
                        blk[j, i] = rgba[y - y0, x - x0]
            self.data[p:p + 16] = encode_block(blk)


def write_png(path: Path, rgba: np.ndarray) -> None:
    img = np.clip(rgba + 0.5, 0, 255).astype(np.uint8)
    h, w = img.shape[:2]
    raw = b"".join(b"\0" + img[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
