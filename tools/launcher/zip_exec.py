#!/usr/bin/env python3
"""zip_exec.py FILE.zip ENTRY... - marks entries of a ZIP as executable for Linux (only the attributes in the list at its end change).

The .NET of Windows PowerShell writes entries "made by" DOS: unzip then ignores the Unix rights and Setup_Linux would not start.
"""
import struct
import sys
import zipfile


def main():
    path, *names = sys.argv[1:]
    want = {n.encode(): False for n in names}
    data = bytearray(open(path, "rb").read())
    end = data.rfind(b"PK\x05\x06")
    count, _, at = struct.unpack_from("<HII", data, end + 10)
    if at == 0xFFFFFFFF or count == 0xFFFF:
        raise SystemExit("zip_exec.py: ZIP64 is not supported")
    for _ in range(count):
        if data[at:at + 4] != b"PK\x01\x02":
            raise SystemExit("zip_exec.py: the list of files is damaged")
        n, extra, comment = struct.unpack_from("<HHH", data, at + 28)
        if bytes(data[at + 46:at + 46 + n]) in want:
            data[at + 5] = 3   # made by Unix
            struct.pack_into("<I", data, at + 38, 0o100755 << 16)
            want[bytes(data[at + 46:at + 46 + n])] = True
        at += 46 + n + extra + comment
    if missing := [k.decode() for k, v in want.items() if not v]:
        raise SystemExit(f"zip_exec.py: not in the ZIP: {', '.join(missing)}")
    open(path, "wb").write(data)
    with zipfile.ZipFile(path) as z:
        for n in names:
            i = z.getinfo(n)
            assert i.create_system == 3 and i.external_attr >> 16 == 0o100755
    print(f"executable on Linux: {', '.join(names)}")


main()
