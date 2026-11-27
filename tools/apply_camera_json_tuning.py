#!/usr/bin/env python3
"""
Apply Xiaomi 15 (dada) low-light SuperNight & telephoto Harbo JSON tuning
in-place onto stock OS4.0.0.11.XOCMIXM ODM camera JSON configs.

Patches-only policy compliant: modifies only the exact tuned parameters without
redistributing OEM JSON files.

Usage:
  python3 tools/apply_camera_json_tuning.py --odm-camera-dir /path/to/odm/etc/camera
"""

import argparse
import json
from pathlib import Path


def patch_harbo(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    # TP1: Enable multi-frame alignment on TELE_BINNING and ISO/ADRC-tapered sharpening on TELE_BINNING_2X
    data["TELE_BINNING"]["align"] = 1
    data["TELE_BINNING"]["align_motion"] = 1
    tb2 = data["TELE_BINNING_2X"]
    tb2["sharpen"] = 0.25
    local = tb2["local"]
    local["0"]["0"]["denoise"] = 1.0
    local["0"]["0"]["sharpen"] = 0.35
    local["0"]["1"]["sharpen"] = 0.35
    local["1"]["0"]["denoise"] = 1.0
    local["1"]["0"]["sharpen"] = 0.35
    local["1"]["1"]["sharpen"] = 0.25
    local["1"]["2"]["sharpen"] = 0.25
    local["2"]["0"]["sharpen"] = 0.2
    local["2"]["1"]["sharpen"] = 0.15
    local["3"]["0"]["sharpen"] = 0.2
    local["3"]["1"]["sharpen"] = 0.15
    local["3"]["2"]["sharpen"] = 0.15
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Patched {path}")


def patch_mialgo_sn(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    # LL1: Reduce synthetic high-ISO grain backfill & rebalance Tele SuperNight final sharpening
    tele_bf = data["BackFillNoiseArgs"]["Tele"]["common"]["fill_final_gaussian_noise_scales"]
    tele_bf[2][1] = 0.16
    tele_bf[3][1] = 0.2
    tele_bf[4][1] = 0.22
    tele_bf[5][1] = 0.24

    wide_bf = data["BackFillNoiseArgs"]["Wide"]["common"]["fill_final_gaussian_noise_scales"]
    wide_bf[1][1] = 0.16
    wide_bf[2][1] = 0.18
    wide_bf[3][1] = 0.16
    wide_bf[4][1] = 0.18

    tele_sh = data["FinalSharpenArgs"]["Tele"]["common"]["sharpen_amount"]
    tele_sh[0][1] = 3.2
    tele_sh[2][1] = 0.75
    tele_sh[3][1] = 0.25

    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Patched {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--odm-camera-dir", required=True, help="Path to extracted stock odm/etc/camera directory")
    args = ap.parse_args()
    d = Path(args.odm_camera_dir)
    patch_harbo(d / "harbo_config.json")
    patch_mialgo_sn(d / "mialgo_sn_config.json")


if __name__ == "__main__":
    main()
