#!/usr/bin/env python3
"""Smooth lens changes in Video: corrects two files of the Xiaomi 15 camera driver (miSAT 3.0.18, HyperOS 4.0.0.11).

libmiSAT.so: when point matching between two lenses fails, the library adds a shift from phase correlation to the factory calibration. With a tele
picture that is still out of focus this shift is wrong (9 % of the picture at 25 cm). The patch leaves it at zero: the calibration at the measured
distance stays.
miSAT_params_3sat_video.json: the shift between two lenses builds up from 2.02x and 0.61x on, not only from 2.2x and 0.7x.

Usage: patch_misat.py IN OUT       (either file; both live in /odm: lib64/libmiSAT.so, etc/camera/miSAT_params_3sat_video.json)"""
import hashlib
import struct
import sys
from pathlib import Path

ADDRESS, ORIGINAL, CHANGED = 0x11164c, 0x94076ee1, 0x2a1f03e0   # bl FindShiftPhaseCorrelate -> mov w0, wzr (success, shift stays 0,0)
SETTINGS = ((b'"paramL": 2.2,', b'"paramL": 2.02,', 2), (b'"paramL": 0.7,', b'"paramL": 0.61,', 1))


def patched(data):
    if data[:4] != b'\x7fELF':
        for old, new, count in SETTINGS:
            if data.count(old) != count:
                raise SystemExit(f'{old.decode()} found {data.count(old)} times, expected {count}')
            data = data.replace(old, new)
        return data
    found = struct.unpack_from('<I', data, ADDRESS)[0]
    if found != ORIGINAL:
        raise SystemExit(f'{ADDRESS:#x}: unexpected instruction {found:#x}, another version of the library?')
    return data[:ADDRESS] + struct.pack('<I', CHANGED) + data[ADDRESS + 4:]


if __name__ == '__main__':
    result = patched(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(result)
    print(hashlib.sha256(result).hexdigest(), sys.argv[2])
