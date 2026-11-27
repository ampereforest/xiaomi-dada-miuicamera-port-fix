#!/usr/bin/env python3
"""
Generate additive strictly-monotonic NightToneRecovery 3D LUTs for Xiaomi 15 (dada):
  - 512x512 8-bit PNG HaldCLUT (odm/etc/camera/videofilter/136_NightToneRecovery.png)
  - 33x33x33 .cube LUT (product/etc/camera/luts/NightToneRecovery.cube)

Strictly additive: never modifies stock Leica LUTs (129_LeicaVivid.png / 130_LeicaNatural.png).

Usage:
  python3 tools/generate_night_tone_lut.py --out-dir ./out_luts
"""

import argparse
from pathlib import Path
from PIL import Image


def transform_rgb(r: float, g: float, b: float) -> tuple[float, float, float]:
    # Gentle low-light shadow-lift S-curve (monotonic) + subtle chroma recovery in dim midtones
    def tone(x: float) -> float:
        # Smooth Hermite shadow lift peaking softly around x=0.25..0.5, identity at 0.0 and 1.0
        lift = 0.014 * (x * (1.0 - x) * (1.0 - 0.65 * x) * 4.0)
        return max(0.0, min(1.0, x + lift))

    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # Slight saturation boost (+6%) tapered smoothly to 0 in deep shadows and bright highlights
    sat_w = 1.0 + 0.06 * (4.0 * luma * (1.0 - luma))
    ro = tone(luma + (r - luma) * sat_w)
    go = tone(luma + (g - luma) * sat_w)
    bo = tone(luma + (b - luma) * sat_w)
    return (ro, go, bo)


def write_hald_png(out_png: Path) -> None:
    # 512x512 = 8x8 tiles of 64x64 (R=x%64, G=y%64, B=(y//64)*8 + (x//64))
    img = Image.new("RGB", (512, 512))
    px = img.load()
    for y in range(512):
        by = y // 64
        g = (y % 64) / 63.0
        for x in range(512):
            bx = x // 64
            r = (x % 64) / 63.0
            b = (by * 8 + bx) / 63.0
            ro, go, bo = transform_rgb(r, g, b)
            px[x, y] = (int(round(ro * 255)), int(round(go * 255)), int(round(bo * 255)))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    print(f"[OK] Wrote {out_png}")


def write_cube(out_cube: Path, size: int = 33) -> None:
    out_cube.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        'TITLE "NightToneRecovery_Smooth3DLUT"',
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    denom = float(size - 1)
    for bi in range(size):
        b = bi / denom
        for gi in range(size):
            g = gi / denom
            for ri in range(size):
                r = ri / denom
                ro, go, bo = transform_rgb(r, g, b)
                lines.append(f"{ro:.6f} {go:.6f} {bo:.6f}")
    out_cube.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {out_cube}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    write_hald_png(out / "136_NightToneRecovery.png")
    write_cube(out / "NightToneRecovery.cube")


if __name__ == "__main__":
    main()
