# MagicOS 11 (`PTP-AN10`, Android 17) Enhancements for Xiaomi 15 (`dada`)

Rebase of `MiuiCamera` **6.8.003500.6** (`Mi18Pro` base) for Xiaomi 15 (`dada`, SM8750, Kernel 6.12).

## Contents
- `mi18pro_6.8.003500.6_smali.patch` — 15-file smali patch set:
  - `Canvas.saveUnclippedLayer` / `restoreUnclippedLayer` compat (`DadaCanvasCompat`)
  - Device codename `"dada"` + `CommonFlagship` fallback + 2.6x tele + `H()I` + Pro zoom table
  - `obfu_res` `FileNotFoundException` guard
  - Front `0x9001` (`SESSION_OPERATION_MODE_ALGO_UP_QCFA`) routing
  - Vendor tag descriptor & filtered vendor-key union (`DadaMiviCompat`)
  - MIVI empty `imageName` resolution + BLOB trim + full-res JPEG watermark decode
  - `LPe/b;->B()` model override (`"MI PHONE"` -> `"15"`) so Leica watermark prints **`XIAOMI 15`**
- `src/com/android/camera/ui/DadaCanvasCompat.java`
- `src/com/android/camera/util/DadaMiviCompat.java`
- `../native_hooks/dada_camfix_magicos.cpp` — MagicOS-adapted native camera shim

## Live Verification Summary (MagicOS 11 DSU, Kernel 6.12.121)
- **PASS (0 crashes):** Rear Photo (`0.6x / 1x / 2x / 2.6x`), **`XIAOMI 15` Leica watermark**, Pro (`0.6/1/2/2.6`, `LEICA AUTH`, histogram), Video (`4K30`), Night (`2.1M`), Ultra HD (`6.7M`), Panorama (`3.7M`), Time-lapse (`1.6M`), Slow motion (`5.7M`), Selfie (`6.4M`), Front Portrait (`11M`).
- **OPEN (documented):**
  - Rear Portrait (`mid=171, cid=5`): `sr_harbo_warpper: mage dst mat init failed -> AISP_SR HarboProcess 1031903 -> smallPicture` fallback.
  - Movie / Cinematography (`mid=227`): preview opens cleanly with `createRecordSurface`, shutter intercepted (`isSwitchingModule=true`).
