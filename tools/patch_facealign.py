#!/usr/bin/env python3
"""
Surgical AArch64 ELF fix for /odm/lib64/camera/plugins/com.xiaomi.plugin.facealignpreview.so.

Root cause (verified across 4 vendor.qti.camera.provider-service_64 SIGSEGV tombstones):
  1. Async init thread (0xb83c) stores mFaceTracker ([x19, #0x4bc0]) at 0xb86c BEFORE
     TrueSight::FaceTracker::initialize() (0xb8c4) finishes loading models, racing with
     FaceTracker::detect() on the AlgoFwk worker thread.
  2. In processRequest() (0xa320), `cbz x0, 0xa330` skips FaceTracker::detect() when
     mFaceTracker == NULL yet still calls TSConvert2MIFaceFeatures() with unpopulated
     landmarks (IVector::data() == NULL) while faceCount >= 1 from Android FD.
  3. In TSConvert2MIFaceFeatures() (0xbc64 & 0xbc84), memcpy(dst, data(), 0x470/0x238)
     dereferences NULL without checking src != NULL (unlike getForeheadLandmark2D at 0xbd38).

Fix:
  - Extend PT_LOAD[1] (R E, 0x8000..0xd550 within 16KB page 0x8000..0x10000) by 0x30 bytes.
  - At 0xd550: BTI-safe `safe_memcpy_or_zero` (if x1 != NULL -> memcpy@plt; else memset(x0, 0, x2)).
  - Redirect 0xbc64 & 0xbc84 `bl memcpy@plt` -> `bl 0xd550`.
  - Patch 0xa320 `cbz x0, 0xa330` -> `cbz x0, 0xa340` (skip TSConvert2MIFaceFeatures when NULL).
  - At 0xd560: BTI-safe `init_and_publish_tracker` (calls FaceTracker::initialize(), executes
    `dmb ish`, then publishes `[x19, #0x4bc0] = x20`); NOP premature store at 0xb86c,
    set `mov x0, x20` at 0xb8c0, and call `bl 0xd560` at 0xb8c4.
"""
import hashlib
import struct
import os
import sys
from pathlib import Path

ORIG_SHA256 = "7dd05f7e12313d7a49c208823943647f41be72fa04cb32d5bc961f00f525ab66"

# AArch64 instruction encoders
def enc_b(pc: int, target: int) -> int:
    imm26 = ((target - pc) >> 2) & 0x03FFFFFF
    return 0x14000000 | imm26

def enc_bl(pc: int, target: int) -> int:
    imm26 = ((target - pc) >> 2) & 0x03FFFFFF
    return 0x94000000 | imm26

def enc_cbz_x(reg: int, pc: int, target: int) -> int:
    imm19 = ((target - pc) >> 2) & 0x7FFFF
    return 0xB4000000 | (imm19 << 5) | (reg & 0x1F)

def enc_cbnz_x(reg: int, pc: int, target: int) -> int:
    imm19 = ((target - pc) >> 2) & 0x7FFFF
    return 0xB5000000 | (imm19 << 5) | (reg & 0x1F)

def patch_elf(src: Path, dst: Path) -> None:
    data = bytearray(src.read_bytes())
    sha_in = hashlib.sha256(data).hexdigest()
    if sha_in != ORIG_SHA256:
        raise RuntimeError(f"Unexpected input SHA256: {sha_in} (expected {ORIG_SHA256})")

    # Verify expected original instructions before patching
    checks = {
        0xa320: enc_cbz_x(0, 0xa320, 0xa330),   # cbz x0, 0xa330
        0xb86c: 0xF925E274,                     # str x20, [x19, #0x4bc0]
        0xb8c0: 0xF965E260,                     # ldr x0, [x19, #0x4bc0]
        0xb8c4: enc_bl(0xb8c4, 0xd010),         # bl initialize@plt
        0xbc64: enc_bl(0xbc64, 0xcf08),         # bl memcpy@plt
        0xbc84: enc_bl(0xbc84, 0xcf08),         # bl memcpy@plt
    }
    for off, expected in checks.items():
        actual = struct.unpack_from("<I", data, off)[0]
        if actual != expected:
            raise RuntimeError(f"Mismatch at 0x{off:x}: got 0x{actual:08x}, expected 0x{expected:08x}")

    if any(data[0xd550:0xd580]):
        raise RuntimeError("Expected zero padding at 0xd550..0xd580")

    # Extend PT_LOAD[1] (p_offset=0x8000, p_filesz=0x5550 -> 0x5580)
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 0x36)
    extended = False
    for i in range(e_phnum):
        ph = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<IIQQQQQQ", data, ph)
        if p_type == 1 and p_offset == 0x8000 and p_filesz == 0x5550 and p_memsz == 0x5550:
            struct.pack_into("<QQ", data, ph + 32, 0x5580, 0x5580)
            extended = True
            break
    if not extended:
        raise RuntimeError("Failed to locate RX PT_LOAD segment at 0x8000 (size 0x5550)")

    # Also extend .plt section sh_size (0x890 -> 0x8c0) for clean objdump/ELF section parity
    e_shoff = struct.unpack_from("<Q", data, 0x28)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", data, 0x3A)
    for i in range(e_shnum):
        sh = e_shoff + i * e_shentsize
        sh_offset, sh_size = struct.unpack_from("<QQ", data, sh + 24)
        if sh_offset == 0xCCC0 and sh_size == 0x890:
            struct.pack_into("<Q", data, sh + 32, 0x8C0)
            break

    # Helper 1 at 0xd550: safe_memcpy_or_zero
    #   bti c
    #   cbnz x1, memcpy@plt (0xcf08)
    #   mov w1, wzr
    #   b memset@plt (0xcd58)
    tramp1 = [
        0xD503245F,                      # bti c
        enc_cbnz_x(1, 0xd554, 0xcf08),   # cbnz x1, 0xcf08 (memcpy@plt)
        0x2A1F03E1,                      # mov w1, wzr
        enc_b(0xd55c, 0xcd58),           # b 0xcd58 (memset@plt)
    ]
    for idx, insn in enumerate(tramp1):
        struct.pack_into("<I", data, 0xd550 + idx * 4, insn)

    # Helper 2 at 0xd560: init_and_publish_tracker
    #   bti c
    #   stp x29, x30, [sp, #-0x10]!
    #   bl initialize@plt (0xd010)
    #   dmb ish
    #   str x20, [x19, #0x4bc0]
    #   ldp x29, x30, [sp], #0x10
    #   ret
    tramp2 = [
        0xD503245F,                      # bti c
        0xA9BF7BFD,                      # stp x29, x30, [sp, #-0x10]!
        enc_bl(0xd568, 0xd010),          # bl 0xd010 (FaceTracker::initialize@plt)
        0xD5033BBF,                      # dmb ish
        0xF925E274,                      # str x20, [x19, #0x4bc0]
        0xA8C17BFD,                      # ldp x29, x30, [sp], #0x10
        0xD65F03C0,                      # ret
    ]
    for idx, insn in enumerate(tramp2):
        struct.pack_into("<I", data, 0xd560 + idx * 4, insn)

    # Apply callsite patches
    struct.pack_into("<I", data, 0xa320, enc_cbz_x(0, 0xa320, 0xa340))  # skip TSConvert when NULL
    struct.pack_into("<I", data, 0xb86c, 0xD503201F)                    # nop (defer publish)
    struct.pack_into("<I", data, 0xb8c0, 0xAA1403E0)                    # mov x0, x20
    struct.pack_into("<I", data, 0xb8c4, enc_bl(0xb8c4, 0xd560))        # bl init_and_publish_tracker
    struct.pack_into("<I", data, 0xbc64, enc_bl(0xbc64, 0xd550))        # bl safe_memcpy_or_zero
    struct.pack_into("<I", data, 0xbc84, enc_bl(0xbc84, 0xd550))        # bl safe_memcpy_or_zero

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    sha_out = hashlib.sha256(data).hexdigest()
    print(f"Patched {dst} ({len(data)} bytes) sha256={sha_out}")

if __name__ == "__main__":
    base = Path(os.environ.get("CAM68_WORK_DIR", "work-cam68"))
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else base / "facealignpreview_orig.so"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else base / "out" / "com.xiaomi.plugin.facealignpreview.so"
    patch_elf(src, dst)
