"""Read 4-byte values at virtual addresses of a PE file (read only); prints float and hex.
Usage: python pe_read_floats.py <exe> <va_hex> [<va_hex> ...]"""
import struct
import sys
from pathlib import Path


def main():
    data = Path(sys.argv[1]).read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    base = struct.unpack_from("<Q", data, pe + 24 + 24)[0]
    secs = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        vsize, va, rsize, raw = struct.unpack_from("<IIII", data, o + 8)
        secs.append((va, max(vsize, rsize), raw, rsize))
    for a in sys.argv[2:]:
        rva = int(a, 16) - base
        for va, size, raw, rsize in secs:
            if va <= rva < va + size:
                off = rva - va
                if off + 4 > rsize:
                    print(f"{a}: uninitialised (.bss), set at runtime")
                else:
                    b = data[raw + off: raw + off + 4]
                    print(f"{a}: float {struct.unpack('<f', b)[0]:.6g}  hex {b[::-1].hex()}")
                break
        else:
            print(f"{a}: not in any section")


if __name__ == "__main__":
    main()
