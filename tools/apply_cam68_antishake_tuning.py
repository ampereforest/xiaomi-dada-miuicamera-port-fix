#!/usr/bin/env python3
"""
Phase 5 Handheld Anti-Shake (Hand-Tremor Motion-Blur Reduction) Tuning for Xiaomi 15 (dada).

Reads the v7.10 Wave-1-tuned odm/etc/camera/ configs (preserving 100% of Wave 1 low-light,
telephoto Harbo, SuperNight, UltraRAW, SAT, and Global front-selfie tuning) and writes
surgically calibrated anti-shake overrides into the target directory.

Tuned levers (all verified directly in Xiaomi 15 odm/lib64 HAL binaries):
  1. xiaomiSceneDetection.xml: enable gyro-gated HDR/SE ghost rejection (ghost_L1_gyro_enable=1,
     ghost_{hdr,se}_gyro_thres 0.4->0.25), lower hand-tremor gyro detection thresholds
     (low 0.4->0.22, middle 0.8->0.48, shake 1.2->0.75), and tighten zoom-progressive
     global_motion thresholds (0.28/0.42 wide, 0.20/0.32 tele, frame_in 4->2).
  2. mialgo_sn_config.json: upgrade LocalAlignArgs.ev0_finest_scale 2->1 across default/Wide/Tele
     for pixel-accurate full-res EV0 multi-frame alignment on handheld captures (keeping all
     Wave 1 BackFillNoiseArgs & FinalSharpenArgs and stock GyroArgs intact).
  3. misoverridesettings.txt: lower MISV2previewEISRatioThreshold 10.0->5.0 so Preview Zoom EIS
     stabilizes handheld telephoto framing starting right at the 5x quick zoom button.
  4. camxoverridesettings.txt: extend OISPowersavingThreadTime 3000->5000ms (prevents OIS servo
     re-centering lag between rapid handheld shots) and AEExposureAdjustRatio 2->3 for crisper
     handheld portrait shutter speed (keeping all Wave 1 overrides intact).
  5. motiontuning.xml: halve Motion Capture reaction latency (short_loop 4->2,
     device_stable_short_loop 2->1), match Tele/UW gyro_thres to Wide (0.7->0.45/0.50), and
     lower indoor slow_factor velocity trigger (24->16) for subtle hand-tremor/subject motion.
"""
import argparse, json, re
from pathlib import Path

def tune_scene_detection(src: Path, dst: Path) -> None:
    txt = src.read_text(encoding="utf-8")
    subs = [
        (r"<ghost_hdr_gyro_thres>0\.4</ghost_hdr_gyro_thres>", "<ghost_hdr_gyro_thres>0.25</ghost_hdr_gyro_thres>"),
        (r"<ghost_se_gyro_thres>0\.4</ghost_se_gyro_thres>", "<ghost_se_gyro_thres>0.25</ghost_se_gyro_thres>"),
        (r"<ghost_L1_gyro_enable>0</ghost_L1_gyro_enable>", "<ghost_L1_gyro_enable>1</ghost_L1_gyro_enable>"),
        (r"<aiscene_param_gyro_low_thres>0\.4</aiscene_param_gyro_low_thres>", "<aiscene_param_gyro_low_thres>0.22</aiscene_param_gyro_low_thres>"),
        (r"<aiscene_param_gyro_middle_thres>0\.8</aiscene_param_gyro_middle_thres>", "<aiscene_param_gyro_middle_thres>0.48</aiscene_param_gyro_middle_thres>"),
        (r"<aiscene_param_gyro_shake_thres>1\.2</aiscene_param_gyro_shake_thres>", "<aiscene_param_gyro_shake_thres>0.75</aiscene_param_gyro_shake_thres>"),
    ]
    for pat, rep in subs:
        txt, n = re.subn(pat, rep, txt, count=1)
        assert n == 1, f"Failed to match {pat} in xiaomiSceneDetection.xml"

    # Tighten global_motion zoom-progressively (0.6/1/1.4x: 0.28/0.42; 2.6/5/10x: 0.20/0.32; frame_in 4->2)
    def tune_gm(m):
        blk = m.group(0)
        z = float(re.search(r"<global_motion_start_zoom>([\d.]+)</global_motion_start_zoom>", blk).group(1))
        tin, tout = ("0.20", "0.32") if z >= 2.5 else ("0.28", "0.42")
        blk = re.sub(r"<global_motion_thres_in>[\d.]+</global_motion_thres_in>", f"<global_motion_thres_in>{tin}</global_motion_thres_in>", blk)
        blk = re.sub(r"<global_motion_thres_out>[\d.]+</global_motion_thres_out>", f"<global_motion_thres_out>{tout}</global_motion_thres_out>", blk)
        blk = re.sub(r"<global_motion_frame_in>4</global_motion_frame_in>", "<global_motion_frame_in>2</global_motion_frame_in>", blk)
        return blk

    txt, cnt = re.subn(r"<global_motion_range\d+>.*?</global_motion_range\d+>", tune_gm, txt, flags=re.S)
    assert cnt == 6, f"Expected 6 global_motion_range blocks, got {cnt}"
    dst.write_text(txt, encoding="utf-8")
    print(f"[OK] Tuned {dst.name} (gyro ghost proof + hand-tremor thresholds + {cnt} zoom-progressive global_motion ranges)")

def tune_mialgo_sn(src: Path, dst: Path) -> None:
    data = json.loads(src.read_text(encoding="utf-8"))
    # Verify Wave 1 BackFillNoiseArgs preserved
    assert data["BackFillNoiseArgs"]["Wide"]["common"]["fill_final_gaussian_noise_scales"][1][1] == 0.16, "Wave 1 SN tuning missing!"
    changed = 0
    def walk_align(obj):
        nonlocal changed
        if isinstance(obj, dict):
            if "ev0_finest_scale" in obj and obj["ev0_finest_scale"] == 2:
                obj["ev0_finest_scale"] = 1
                changed += 1
            if "ev0_finest_scale_ref_is_evn" in obj and obj["ev0_finest_scale_ref_is_evn"] == 2:
                obj["ev0_finest_scale_ref_is_evn"] = 1
                changed += 1
            for v in obj.values():
                walk_align(v)
        elif isinstance(obj, list):
            for x in obj:
                walk_align(x)
    walk_align(data["AlignArgs"])
    assert changed >= 10, f"Expected >=10 ev0_finest_scale updates, got {changed}"
    dst.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] Tuned {dst.name} (ev0_finest_scale 2->1 at {changed} alignment nodes; Wave 1 grain/sharpen preserved)")

def tune_misoverride(src: Path, dst: Path) -> None:
    txt = src.read_text(encoding="utf-8")
    txt, n = re.subn(r"^MISV2previewEISRatioThreshold=10\.0$", "MISV2previewEISRatioThreshold=5.0", txt, flags=re.M)
    assert n == 1, "Failed to match MISV2previewEISRatioThreshold=10.0"
    dst.write_text(txt, encoding="utf-8")
    print(f"[OK] Tuned {dst.name} (MISV2previewEISRatioThreshold 10.0->5.0)")

def tune_camxoverride(src: Path, dst: Path) -> None:
    txt = src.read_text(encoding="utf-8")
    # Sanity-check Wave 1 tuning is intact
    assert "SelectTuningDataByRegion=FALSE" in txt and "satFallbackT2W=0:0:470:430|0:0:420:380" in txt and "UltraRawFeatureMask=0x1387" in txt
    txt, n1 = re.subn(r"^OISPowersavingThreadTime=3000$", "OISPowersavingThreadTime=5000", txt, flags=re.M)
    txt, n2 = re.subn(r"^AEExposureAdjustRatio=2$", "AEExposureAdjustRatio=3", txt, flags=re.M)
    txt, n3 = re.subn(r"^vsquality=5@30\|6@30\|6@60\|8@30\|8@60\|3001@24$", "vsquality=5@24|5@30|5@60|6@30|6@60|8@30|8@60|3001@24", txt, flags=re.M)
    assert n1 == 1 and n2 == 1 and n3 == 1, f"camxoverride match failed: n1={n1}, n2={n2}, n3={n3}"
    dst.write_text(txt, encoding="utf-8")
    print(f"[OK] Tuned {dst.name} (OISPowersavingThreadTime 3000->5000, AEExposureAdjustRatio 2->3, vsquality +5@24|+5@60; Wave 1 preserved)")

def tune_motiontuning(src: Path, dst: Path) -> None:
    txt = src.read_text(encoding="utf-8")
    # Halve short_loop 4->2 & device_stable_short_loop 2->1 across cameras for 2x faster tremor reaction
    txt, n_sl = re.subn(r"<short_loop>4</short_loop>", "<short_loop>2</short_loop>", txt)
    txt, n_ds = re.subn(r"<device_stable_short_loop>2</device_stable_short_loop>", "<device_stable_short_loop>1</device_stable_short_loop>", txt)
    # Match Tele (id 3) & UW (id 2) gyro_thres closer to Wide (0.45)
    parts = txt.split("<cameraId>")
    assert len(parts) >= 5, f"Unexpected cameraId count: {len(parts)-1}"
    # parts[2] = id 2 (UW), parts[3] = id 3 (Tele)
    parts[2] = re.sub(r"<gyro_thres>0\.7</gyro_thres>", "<gyro_thres>0.50</gyro_thres>", parts[2], count=1)
    parts[3] = re.sub(r"<gyro_thres>0\.7</gyro_thres>", "<gyro_thres>0.45</gyro_thres>", parts[3], count=1)
    txt = "<cameraId>".join(parts)
    # Lower indoor slow_factor velocity threshold (24 -> 16) in lux >= 290 triggers to catch gentle hand tremor
    vel_changed = 0
    def tune_trig(m):
        nonlocal vel_changed
        blk = m.group(0)
        ls = int(re.search(r"<luxstart>(\d+)</luxstart>", blk).group(1))
        if ls >= 250 and "<max_velocity_start>24</max_velocity_start>" in blk:
            blk = blk.replace("<max_velocity_start>24</max_velocity_start>", "<max_velocity_start>16</max_velocity_start>")
            blk = blk.replace("<max_velocity_end>24</max_velocity_end>", "<max_velocity_end>16</max_velocity_end>")
            vel_changed += 1
        return blk
    txt = re.sub(r"<trigger>.*?</trigger>", tune_trig, txt, flags=re.S)
    assert n_sl >= 4 and vel_changed >= 6, f"motiontuning counts unexpected: sl={n_sl}, ds={n_ds}, vel={vel_changed}"
    dst.write_text(txt, encoding="utf-8")
    print(f"[OK] Tuned {dst.name} (short_loop 4->2 x{n_sl}, stable_loop 2->1 x{n_ds}, Tele/UW gyro_thres 0.45/0.50, indoor slow_vel 24->16 x{vel_changed})")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="v7.10 Wave-1 odm/etc/camera dir")
    ap.add_argument("--dst", required=True, help="Output dir for tuned anti-shake configs")
    args = ap.parse_args()
    src, dst = Path(args.src), Path(args.dst)
    dst.mkdir(parents=True, exist_ok=True)
    tune_scene_detection(src / "xiaomiSceneDetection.xml", dst / "xiaomiSceneDetection.xml")
    tune_mialgo_sn(src / "mialgo_sn_config.json", dst / "mialgo_sn_config.json")
    tune_misoverride(src / "misoverridesettings.txt", dst / "misoverridesettings.txt")
    tune_camxoverride(src / "camxoverridesettings.txt", dst / "camxoverridesettings.txt")
    tune_motiontuning(src / "motiontuning.xml", dst / "motiontuning.xml")

if __name__ == "__main__":
    main()
