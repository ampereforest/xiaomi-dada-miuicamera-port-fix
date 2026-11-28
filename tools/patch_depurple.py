#!/usr/bin/env python3
"""
Surgical 4-byte double-free fix for Xiaomi /odm/lib64/libmorpho_Depurple.so.

Root cause (proven from tombstone_19 under Scudo + 11 jemalloc tombstones):
  - alCFR_Instance_Init() allocates an 8-byte handle P via malloc(8).
  - QAltekDepurple::process() invokes alCFR_Instance_Run(img, mHandle, ...).
  - Inside alCFR_Instance_Run() (0x11bb8..0x11bf4), when MorphoDepurple_process()
    returns non-zero, alCFR_Instance_Run() prematurely calls MorphoDepurple_uninit(x19)
    and free(x19) without clearing caller's mHandle (passed by value).
  - QAltekDepurple::process() sees ret != 0 and immediately calls deinitCFR() ->
    alCFR_Instance_Close(&mHandle), which calls MorphoDepurple_uninit(P) + free(P)
    a SECOND time on the same 8-byte chunk.
  - Under ColorOS 17 jemalloc, this 8-byte double-free corrupts the 8-byte tcache bin,
    causing live 8-byte objects (GraphicBufferWrapper in GrallocUtils, PluginPerfLockManager
    in com.xiaomi.plugin.ldc.so) and jemalloc arenas (camera.qcom.so, libllvm-qcom.so)
    to be silently overwritten / aborted -> cameraserver watchdog hang.
  - Under Scudo, it immediately aborts at alCFR_Instance_Close+188 with invalid chunk state.

Fix:
  - Replace instruction at 0x11be0 (mov x0, x19) with `b 0x11c20` (0x14000010) so
    alCFR_Instance_Run() returns the error code cleanly without freeing x19;
    QAltekDepurple::deinitCFR() -> alCFR_Instance_Close() then frees it exactly once
    and clears mHandle = NULL.
"""
import hashlib
import os
import struct
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "libmorpho_Depurple.so"
DST = sys.argv[2] if len(sys.argv) > 2 else "out/libmorpho_Depurple.so"

PATCH_OFF = 0x11BE0
EXPECTED_INSNS = (
    0xAA1303E0,  # 11be0: mov x0, x19
    0x97FFF72B,  # 11be4: bl  MorphoDepurple_uninit
    0xB40001D3,  # 11be8: cbz x19, 0x11c20
    0xAA1303E0,  # 11bec: mov x0, x19
    0x97FFF898,  # 11bf0: bl  free
    0x1400000B,  # 11bf4: b   0x11c20
)
NEW_INSN = 0x14000010  # 11be0: b 0x11c20 (+0x40 = +16 insns)

def main():
    data = bytearray(open(SRC, "rb").read())
    actual = struct.unpack_from("<6I", data, PATCH_OFF)
    if actual != EXPECTED_INSNS:
        raise SystemExit(
            f"Unexpected instructions at {hex(PATCH_OFF)}: "
            f"{[hex(x) for x in actual]} != {[hex(x) for x in EXPECTED_INSNS]}"
        )
    struct.pack_into("<I", data, PATCH_OFF, NEW_INSN)
    if os.path.dirname(DST): os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "wb") as f:
        f.write(data)
    os.chmod(DST, 0o644)
    print(f"Patched {DST} ({len(data)} bytes)")
    print(f"  src sha256: {hashlib.sha256(open(SRC,'rb').read()).hexdigest()[:16]}")
    print(f"  dst sha256: {hashlib.sha256(data).hexdigest()[:16]}")

if __name__ == "__main__":
    main()
