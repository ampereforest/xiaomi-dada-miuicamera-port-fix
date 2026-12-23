# Xiaomi 15 (`dada`) MiuiCamera Fixes for ColorOS 17 Ports

Permanent native framework shims, `MiuiCamera.apk` smali/adaptive-icon patches, and `/odm` Portrait depth tuning for running HyperOS `MiuiCamera` (`6.7.000180.0`) on **ColorOS 17 (`OnePlus/PLZ110/OP64DDL1`, Android 17 / API 37)** ported to **Xiaomi 15 (`dada`, `24129PN74G`)** with Xiaomi `OS4.0.0.11.XOCMIXM` / `OS4.0.0.22.XOCCNXM` ODM/HAL blobs.

> **Important Scope Notice:** This repository provides source code, unified patches, icon-porting tooling, and ROM partition integration guides for ROM porters (`system`, `product`, `odm`, and `super.img` repacking). `MiuiCamera.apk` and proprietary firmware images are **not** redistributed here.

---

## Feature & Fix Matrix

| Area | Symptom on Stock Port | Root Cause | Permanent Fix | Verified Status |
| :--- | :--- | :--- | :--- | :--- |
| **50MP Photo (`Ultra HD`) & Framed Watermarks (`12.5MP` / `50MP`)** | Cropped `8192x6144` output, `~160 KB` `1080p` EarlyPic watermark fallback, or truncated `50MP` Leica/Film framed JPEGs (`8192x7052` / `8192x8808` gray bottom half) | (1) ColorOS `libcameraservice.so` omits Xiaomi `0x81b90000` lookups & rounds watermark-expanded `FMT_BLOB` dimensions down to `1920x1440` (`4.41 MB`); (2) `vendor_sepolicy.cil` omits `priv_app_36 <-> hal_misys_vendor_default` binder/fd IPC so `MiuiCamera` cannot populate `/data/vendor/camera/{watermarks,fonts}/` | Updated `libdada_camfix.so` (`wmBlobPassthrough=1` in `hook_roundBufferDimensionNearest`) + 5-line `patches/vendor_sepolicy_misys_watermark.cil` (zero `MiuiGallery`, zero APK edits) | All 7 tested styles (`12.5MP` & `50MP` Leica Classic `8192x7052`, Film `8192x8808`, Live Moment `8192x6144`, Standard) verified full-res (`3–9 MB`, valid `FF D9`, full EXIF + `GainMap`) |
| **Front / Selfie Backlight Anti-Glare & Neutral WB** | Heavy backlit veiling glare ("sunlight veil") & strong warm-orange color cast on neutral white walls when a human face enters a backlit frame | (1) CN-derived ports ship Chinese `_cn.bin` front chromatix (`facediv=1`, `ltm203_ipe_v2=66`) + `SelectTuningDataByRegion=TRUE`; (2) CN/SEA `beauty_config_{cn,gl}.json` enable `whiten=20..40` & `skinSmooth=40` by default; (3) TurboHDR dynamic EV floor stops at `-5/-6` | Swap stock `dada_global` Global `front_i.bin` / `front_ii.bin` (`facediv=0`, `ltm203=55`) + `camxoverridesettings.patch` (`SelectTuningDataByRegion=FALSE`) + `arcsoft_*dynamicEV_config.patch` (`-6/-7.5`) + neutral `beauty_config_{cn,gl}.patch` (`GLRegion` defaults, sliders preserved) | Stationary backlit benchmark: Front Photo ISO `221→158`, glare-zone contrast `+4.3%`; Front Portrait ISO `125→90`, wall `R/B` `0.958→1.001 (R-B=+0.0)`; Front Night ISO `163→115`, true blacks `p5 16→14` |
| **Low-Light, SuperNight, Telephoto & Camera2 Tuning** | Aggressive high-ISO synthetic grain backfill, soft Tele 2x crop / SuperNight sharpening, early Tele-to-Wide fallback indoors, & stale `persist.vendor.cameraid.totalnum=7` cap | Stock CN/port configs cap Wide SuperNight frames, backfill synthetic Gaussian noise, disable `TELE_BINNING` multi-frame alignment, and ship OnePlus `totalnum=7` prop | `patches/{arcsoft_dynamicEV,camxoverridesettings,miai_mfnr,misoverridesettings,xiaomi_chiofflinesetting,xiaomi_satsettings}.patch` + `tools/apply_camera_json_tuning.py` + additive `tools/generate_night_tone_lut.py` + stock `dada_global` `CameraExtensionsProxy.apk` (Leica LUTs `129`/`130` untouched) | Verified 5-shot before/after benchmark across `1x`/`2.6x`/`Night` with sharper Tele alignment, cleaner low-light shadows, zero Leica regressions |
| **Pro 50MP RAW & Ultra RAW** | Green/corrupt `8192x6144` DNG metadata mismatch & missing DNG preview thumbnail (`SubIFD[0]`) | (1) `DngCreator` lacks 2x full-res sensor array fallback & `Xiaomi Ultra RAW` 14-bit (`0..16383`) overrides; (2) ColorOS `libandroid_runtime.so` lacks HyperOS `DngCreator.writeJpeg(IILjava/nio/ByteBuffer;)V` | `libdada_rtfix.so` (`DT_NEEDED` in `/system/lib64/libandroid_runtime.so`) + `n7/x.smali` `embedPreviewThumb()` generating `256x192` `ARGB_8888` `setThumbnail()` | `8192x6144` 10-bit Pro RAW + `4096x3072` 14-bit Ultra RAW with crisp `256x192` `SubIFD[0]` |
| **Portrait Mode Bokeh (`1x` / `1.5x` / `2.6x`)** | Zero depth blur on the `1x` / `1.5x` Wide+UW path, or half-screen blur dropouts (Mono fallback) indoors; weak blur on non-human foreground objects | (1) `StructRear.paramD=64` + strict SGBM leave most of `sp_disp_map` empty at close range; (2) DenseNN near-depth prior + `useConstDR=1, dR=2.0/2.2`; (3) `StructMt.paramIuxT=400` forces indoor Dual→Mono fallback; (4) `StructCalDofRadius_Mono` attenuates non-face blur 4x–60x | Patches to ODM camera configs (`dualcam_depth`, `dualcam_predepth`, `dualcam_bokeh`); no `.so` or `MiuiCamera.apk` changes | Verified on a non-human scene: 3/3 consecutive `1x` `f/0.95` shots, lower-left light-bulb blur `BL` `0.03` → `0.63–1.28`. Human subjects not yet verified (see Known Limitations) |
| **Launcher Icon (Classic + Flux)** | Legacy HyperOS icon; missing ColorOS 17 `<adaptive-icon>` & `<monochrome>` layers | Ported `MiuiCamera.apk` shipped only legacy `.webp` icons; native `monochrome.png` (`92/180`) also scales smaller than ColorOS 17 Flux icons | `icon_port/port_coloros_icon.py` (`alpha_composite()`, `S_FG=0.96`, `S_MONO=1.524`) + `flb.xml` + `android:roundIcon="@mipmap/flb"` | Classic `halo/sq=0.914` (`center=(0,0)`); Flux `mono/sq=0.7812` (`+0.56%` vs native) |
| **Top Chevron (`v`) / Swipe-Down Menu Crash** | Instant `FileNotFoundException` crash (`obfu_res/res/drawable/ic_west_coast_princess.webp`) when tapping top chevron or swiping down in Photo & Video modes | `LSf/a;->b` checks `LPf/a;->a` obfuscated-resource set and calls `LSf/a;->c` (`AssetManager.open("obfu_res/...")`) with no `FileNotFoundException` catch when an obfuscated asset is absent | `patches/miuicamera-top-menu-obfu-res-fallback.patch` (`classes3.dex` `LSf/a;->b` `try/catch (FileNotFoundException)` fallback to `LY/f$a;->a(resources, resId, theme)`) | 0 crashes across Photo & Video top-chevron tap and swipe-down; 50MP & Portrait bokeh preserved |
| **ColorOS `17.0.1.200(CN01)` Base Rebase** | Upgrading `libcameraservice.so` + `libandroid_runtime.so` from `17.0.0.107` shifts GOT/JNI offsets and breaks old `libcameraimpl.so` ABI (`setCameraServiceInstance` SIGSEGV) | Offset deltas (`+0x714`/`+0x20` in `libcameraservice.so`, `+0x150` in `libandroid_runtime.so`) + Oplus `libcameraimpl.so` (64/32-bit) coupling | Auto-detecting multi-base `dada_camfix.cpp` + `dada_rtfix.cpp` (`17.0.1.200` & `17.0.0.107`), 16 KB `native_hooks/elf_add_needed.py`, and matching `17.0.1.200` `libcameraimpl.so` | Verified live on `PLZ110_17.0.1.200(CN01)`: 0 crashes, full 50MP/RAW/Watermark/Portrait parity |
| **Clean-Flash Swipe-Up "More Modes" Drawer** | On fresh `/data` (or `pm clear com.android.camera`), swiping up on the shutter bar fails to open the More Modes drawer | `com/mi/device/Dada` inherited `Hongkong.H()I -> 0` (tab mode), causing `Lu2/T;->G()I` to initialize `pref_open_more_mode_type=0` | `patches/miuicamera-dada-clean-flash-drawer.patch` (`com/mi/device/Dada.smali` `.method public H()I -> 1`) | Live-verified after `pm clear com.android.camera`: initializes `pref_open_more_mode_type=1` and opens full More Modes drawer |
| **`1080p 24fps` Video Recording Option** | `24fps` appears under `720p`, `4K`, and `8K`, but is missing under `1080p` (`30fps`/`60fps` only) | `ComponentConfigVideoQuality` (`classes/r2/h0.smali::m()`) checks `Lr2/h0;->p(qualityFps, p3, p4)` for `720p 24fps` (`0x518`), `4K 24fps` (`0x818`), and `8K 24fps` (`0xbb918`), but only iterated `p4` for `1080p 24fps` (`0x618`), skipping it whenever `p4` is empty/null in normal Video mode | `patches/miuicamera_1080p_24fps.patch` + `tools/build_cam68_v2.py` (adds standard `Lr2/h0;->p(0x618, p3, p4)` fallback while preserving explicit `p4` overrides and `QualityLimit` constraints) | Live-verified on `dada`: `24 | 30 | 60` visible under `1080P` (`1080 24` active), recorded HEVC clip verified `1920x1080 @ 24.03 fps` (`89` frames, `3.70s`) via `ffprobe` |
| **`LEITZPHONE theme` Instant Live Toggle + Swipe-Down `Tilt-shift` Restore (Credit: `@itzdfplayer`)** | (1) Native Leitzphone UI (`ro.theme_customize=LCC`) required a manual app kill/restart after toggling; (2) Row 3 Col 1 (left of `Shutter style`) rendered blank in Leitzphone swipe-down menu | (1) 4 `<clinit>` singletons (`Sa/c.q`, `q9/a.a`, `Y6/k.a`, `i2/a.a`), `g2/a$a.a`, & `Gg/s$a.d` cached startup theme; (2) Leitzphone `LY6/l` (`classes10.dex` `Gp/j.smali`) returned `0` in `Z(Z)I` & `q(Z)I` for `Tilt-shift` (`0xe4`), causing `p5/c.onBindViewHolder` to skip binding the tile | `cam68_enhancements/src/com/android/camera/util/DadaLeitzTheme.java` + `tools/patch_leitzphone_s24.py` (adapted from `Camera+_v4_mod.apk` by **`@itzdfplayer`**): live-reloads all theme singletons on `ActivityBase.onRestart()` with clean in-place `Camera` relaunch (no app kill!) and patches `Gp/j.Z(Z)`/`q(Z)` to `ic_vector_config_tilt_on/off_mm` & `top_anim_tilt_on/off` | Live-verified on `dada`: toggling ON/OFF + pressing Back switches UI immediately in the same process (`0%` idle CPU, `Active Camera Clients=[]`, `FATAL=0`), Row 3 Col 1 `Tilt-shift` restored cleanly beside `Shutter style` with zero shifted buttons & full swipe-up intact |

> **Credits & Attribution:** The `LEITZPHONE theme` Settings toggle architecture (`pref_theme` in `camera_settings_global` overriding `ro.theme_customize="LCC"` & watermark/cloud theme env) is adapted from `Camera+_v4_mod.apk` by **`@itzdfplayer`** (`t.me/itzdfplayer_stash2`), cleanly mapped to `MiuiCamera 6.8.002230.0` (`Sa/c.q`, `U8/j`, `CameraAppImpl.attachBaseContext`, `CameraCommonPreferenceFragment`).

---

## Portrait Mode Bokeh & Non-Human Subject Fix (Pure JSON)

A pure ODM configuration fix, shipped as three unified diffs. The repository contains no OEM or tuned JSON files, and no `.so` or `MiuiCamera.apk` binary changes.

### Root Causes

1. **Sparse close-range stereo disparity.** `StructRear.paramD=64` with strict SGBM thresholds (`paramU`, `paramH`, `paramI`, `paramSP`) and `StructBM.paramT=500` left most of `sp_disp_map.bmp` empty on close subjects. Stock baseline on a close-range non-human scene: `95.8%` empty at `1x` and `99.94%` empty at `1.5x`.
2. **DenseNN near-depth prior.** With `StructDenseNN.paramDeploySwitchA=0`, DenseNN propagated near depth into textureless lower-frame regions. `StructDofMethod` (`useConstDR=1`, `dRColse=2.0`, `dRFar=2.2`) kept those depth transitions sharp.
3. **Premature indoor Dual→Mono fallback.** `StructMt.paramIuxT=400` (`paramMtS=1`) switched to monocular `aiDepth` whenever `luxIdx > 400`, which covers normal indoor lighting.
4. **Non-human blur attenuation.** `StructCalDofRadius_Mono` `dof_0_*` (`12–15`) and `lut_linear_0_*` (`0.1–17`) attenuated non-face blur `4x–60x` relative to the face-blur indices.

### Changed Files

| Resulting file (generated locally, not shipped) | SHA-256 | Key changes vs. OEM |
| :--- | :--- | :--- |
| `dualcam_depth_params_pro.json` | `0ebbf6aabd541d908204d559ad349ae24d8f7c308fd245404aa2491a9692fb4c` | `StructB.{NORMAL,HOT,HARD}`: `StructRear.paramD` `64→96`; `StructSGBM.paramU` `30/20→12`, `paramH` `200→80`, `paramI` `16→8`, `paramSP` `1→0`; `StructBM.paramT` `500→150`. `StructI.paramT` `200→80`. `StructMt`: `paramMtS` `1→0`, `paramIuxT` `400→9999`. `StructPostProSwitch`: `paramSDR` `1→0`, `paramSDRT` `0.03→0.0`. |
| `dualcam_predepth_params_pro.json` | `254c690adf666dbf5d9a33929225d3a7bf646feb225f86b75759a6570c599882` | `StructDenseNN.paramDeploySwitchA` `0→1`; `paramIsTrustAfCode` `1→0`. |
| `dualcam_bokeh_params_pro.json` | `1d74901b49396024c458c50822287b25ece76733ab93fec952f45f105dd74bef` | `StructDofMethod`: `useConstDR` `1→0`, `dRColse` `2.0→0.8`, `dRFar` `2.2→0.8`. `StructCalDofRadius_Mono` (focal indices `0–4`): non-face `dof_0_*` `→2`, `lut_linear_0_*` `→25`, `lut_gamma_0_*` `→0.85`. |

### Verified Results

Verified on Xiaomi 15 (`dada`) running ColorOS 17, Portrait mode, with the production path (no debug properties set).

- **`1x` (`23mm`) `f/0.95`, 3 consecutive shots:** lower-left ceiling light-bulb blur `BL` rose from `0.03` (stock) to `1.28`, `1.12`, `0.63`. Overall blur-diff `ALL` was `2.63`, `2.44`, `2.42`.
- **`1.5x` (`35mm`) `f/0.95`, 1 shot:** `BL` `0.41` (stock) → `2.18`; `ALL` `1.94`.
- **`1x` (`23mm`) `f/2.8`, 1 shot:** `ALL` `1.26`, with aperture-dependent blur scaling.
- **Stereo coverage (pre-reboot ablation, `G2_d96`):** `1.5x` `sp_disp_map` non-empty pixels `0.06%` → `8.60%` (`143x`); `1x` `4.20%` → `11.20%`. Post-reboot coverage was not measured.
- **Edge quality (1:1 unscaled crops):** clean edges on a non-human box (cardboard fibre, printed lettering, insect antennae), with no halo or foreground blur bleed.
- **Stability:** no crashes and no `dualcam_*` SELinux denials during the verification run.

### Applying (Patches Only)

The repository ships only the three patches. Each patch targets the stock ODM file, so you must start from stock OEM JSONs. The patches were built against the `OS4.0.0.11.XOCMIXM` ODM configs. Other builds may have different context and fail to apply. Pull the files from a device whose `/odm` still runs OEM configs. A device that already has these changes staged will fail to apply the patches. If `adb pull` is denied, use `adb root` on a userdebug build, or copy the files with `adb shell su -c cat`.

Run this from a working directory of your choice:

```bash
# 1. Pull the stock ODM configs
mkdir -p porting/odm/etc/camera && cd porting
adb pull /odm/etc/camera/dualcam_depth_params_pro.json    odm/etc/camera/
adb pull /odm/etc/camera/dualcam_predepth_params_pro.json odm/etc/camera/
adb pull /odm/etc/camera/dualcam_bokeh_params_pro.json    odm/etc/camera/

# 2. Strip CRLF so the patches apply
sed -i 's/\r$//' odm/etc/camera/dualcam_*_params_pro.json

# 3. Apply all three patches (run from the directory that contains odm/)
patch -p1 < /path/to/xiaomi-dada-miuicamera-port-fix/patches/dualcam_depth_params_pro.patch
patch -p1 < /path/to/xiaomi-dada-miuicamera-port-fix/patches/dualcam_predepth_params_pro.patch
patch -p1 < /path/to/xiaomi-dada-miuicamera-port-fix/patches/dualcam_bokeh_params_pro.patch

# 4. Check the patched results against the verified hashes
sha256sum odm/etc/camera/dualcam_*_params_pro.json
#   0ebbf6aa...  dualcam_depth_params_pro.json
#   254c690a...  dualcam_predepth_params_pro.json
#   1d74901b...  dualcam_bokeh_params_pro.json

# 5. Install into a Magisk module overlay (mode 0644, root:root, vendor_configs_file label)
adb push odm/etc/camera/dualcam_depth_params_pro.json    /data/local/tmp/
adb push odm/etc/camera/dualcam_predepth_params_pro.json /data/local/tmp/
adb push odm/etc/camera/dualcam_bokeh_params_pro.json    /data/local/tmp/
adb shell su -c 'D=/data/adb/modules/<your_module>/system/odm/etc/camera; mkdir -p $D && for f in dualcam_depth_params_pro dualcam_predepth_params_pro dualcam_bokeh_params_pro; do install -m 0644 -o root -g root /data/local/tmp/$f.json $D/$f.json && chcon u:object_r:vendor_configs_file:s0 $D/$f.json; done'
```

Replace `<your_module>` with your Magisk module name, then reboot. Verify the boot with the same `sha256sum` check. The patched JSON files are generated locally and must never be committed to this repository.

---

## Top-Chevron (`v`) / Swipe-Down Menu Crash Fix (`classes3.dex` Smali)

### Root Cause
Tapping the top menu chevron (`v`) or swiping down on the viewfinder in Photo and Video modes resolves a top-menu icon via `LSf/a;->b(Landroid/content/res/Resources;ILandroid/content/res/Resources$Theme;)Landroid/graphics/drawable/Drawable;`. When the resource ID is listed in `LPf/a;->a(Resources)`, `LSf/a;->b` calls `LSf/a;->c`, which opens `obfu_res/res/drawable/ic_west_coast_princess.webp` via `AssetManager.open(...)` without catching `java.io.FileNotFoundException`, crashing the app immediately.

### Applying the Patch
Apply `patches/miuicamera-top-menu-obfu-res-fallback.patch` to disassembled `classes3.dex` (`smali_classes3/Sf/a.smali`), wrapping `LSf/a;->c(...)` in `try/catch (FileNotFoundException)` so missing `obfu_res/` drawables fall through cleanly to `LY/f$a;->a(resources, resId, theme)` (`Resources.getDrawable()`):

```bash
baksmali d classes3.dex -o smali_classes3
patch -p1 < /path/to/xiaomi-dada-miuicamera-port-fix/patches/miuicamera-top-menu-obfu-res-fallback.patch
smali a smali_classes3 -o classes3.dex
# Repack classes3.dex into MiuiCamera.apk, zipalign -P 16 -f 4, and re-sign (v1+v2+v3, no .idsig)
```

### Verified Results
- **0 crashes** across repeated top-chevron (`v`) taps and viewfinder swipe-downs in both **Photo** and **Video** modes on Xiaomi 15 (`dada`) ColorOS 17.
- **Zero regressions** to 50MP Ultra HD, Pro RAW/Ultra RAW, and Portrait Mode bokeh.

---

## Full-Resolution Watermark Fix (`12.5MP` & `50MP`, No `MiuiGallery`)

### Root Causes
1. **Missing `MiSys` Binder IPC SELinux Rules (`~160 KB` `1080p` EarlyPic Bug):** On ColorOS 17 (API 37), `MiuiCamera` (`targetSdk=36` → `u:r:priv_app_36:s0`) invokes Xiaomi's running `hypsys_vendor` (`u:r:hal_misys_vendor_default:s0`, `IMiSysImpl`) to copy watermark `.webp` icons, `mivi_*.json` templates, and fonts into `/data/vendor/camera/{watermarks,fonts}/` for `com.xiaomi.plugin.watermarkV2.so`. `vendor_sepolicy.cil` granted `service_manager (find)` on `hal_misys_vendor_service`, but omitted `binder (call transfer)` and `fd (use)` between `priv_app_36` and `hal_misys_vendor_default`. Every `MiSys` copy failed silently with SELinux denial → `WatermarkPluginV2` failed/crashed `libmialgoengine.so` (`onCaptureFailed`) → `MiuiCamera` left the `1080p` `~160 KB` `EarlyPic` on disk.
2. **ColorOS `libcameraservice.so` BLOB Rounding on `50MP` Framed Watermarks (`8192x7052` / `8192x8808` Truncation):** Framed `50MP` watermarks expand the output canvas beyond raw sensor dimensions (`8192x6144` → `8192x7052` Leica frame / `8192x8808` Film frame). Because these padded dimensions are absent from `0x81b90000`, `roundBufferDimensionNearest` fell through to ColorOS rounding (`8192x7052` → `1920x1440`), allocating only a `4.41 MB` JPEG buffer and truncating the bottom half of `50MP` framed JPEGs.

### Applying the Fix
1. Append the 5 static CIL rules in `patches/vendor_sepolicy_misys_watermark.cil` to `/vendor/etc/selinux/vendor_sepolicy.cil` (verified with `secilc -N`: `rc=0`, `NEW_PAIRS=0`).
2. Rebuild `libdada_camfix.so` from the updated `native_hooks/dada_camfix.cpp` (`wmBlobPassthrough=1`) and install to `/system/lib64/libdada_camfix.so` (`0644`, `u:object_r:system_lib_file:s0`).

---

## Front/Selfie Backlight Anti-Glare & Neutral-WB Calibration

### Root Causes
1. **Chinese Front Chromatix (`_cn.bin`):** CN-derived ports ship `_cn.bin` tuning renamed as `com.qti.tuned.dada_sunny_ov32b40_front_i.bin` (`7,678,329 B`) and `front_ii.bin` (`7,516,361 B`) with `facediv=1` (warm skin-tone AWB shift) and `ltm203_ipe_v2=66` (aggressive local tone-mapping haze lift). Stock `dada_global` (`OS4.0.0.11.XOCMIXM`) ships Global binaries (`7,696,678 B` / `7,487,720 B`) with `facediv=0` and `ltm203_ipe_v2=55`.
2. **Region Override & Default Face-Whitening:** `camxoverridesettings.txt` forced `SelectTuningDataByRegion=TRUE` (pulling CN tuning for `id`/SEA regions), while `beauty_config_cn.json` and `beauty_config_gl.json` (`SoutheastAsiaRegion`) enabled `BeautyOn=1`, `skinSmooth=40`, `whiten=20..40` by default.
3. **Backlit Dynamic EV Floor:** `arcsoft_turbohdr_dynamicEV_config.ini` capped `BaseMode_recommend_lowest_EV=-5` / `BaseMode_max_lowest_EV=-6`.

### Applying the Fix (Patches Only)
1. Copy genuine Global `com.qti.tuned.dada_sunny_ov32b40_front_i.bin` and `com.qti.tuned.dada_ofilm_ov32b40_front_ii.bin` from stock `OS4.0.0.11.XOCMIXM` `odm.img` to `/odm/lib64/camera/` (`0644`, `u:object_r:vendor_file:s0`).
2. Apply `patches/camxoverridesettings.patch`, `patches/arcsoft_turbohdr_dynamicEV_config.patch`, `patches/arcsoft_dynamicEV_config.patch`, `patches/beauty_config_cn.patch`, and `patches/beauty_config_gl.patch` onto stock `OS4.0.0.11.XOCMIXM` ODM configs (see `patches/camera_props_and_front_chromatix.txt`).

---

## ColorOS 17 `PLZ110_17.0.1.200(CN01)` Rebase & Clean-Flash Drawer Fix

### 1. Multi-Base Native Hook Offsets (`17.0.1.200` & `17.0.0.107`)
Both `native_hooks/dada_camfix.cpp` and `native_hooks/dada_rtfix.cpp` now auto-detect the running base at library load time by validating expected target pointers in the GOT / JNI table before patching:

| Library | Symbol / Slot | `PLZ110_17.0.0.107(CN01)` | `PLZ110_17.0.1.200(CN01)` |
| :--- | :--- | :--- | :--- |
| `libcameraservice.so` | `getMaxJpegResolution` impl | `0x3d4374` | `0x3d4a88` |
| `libcameraservice.so` | `roundBufferDimensionNearest` impl | `0x3d4700` | `0x3d4e14` |
| `libcameraservice.so` | GOT `CameraMetadata::find` | `0x522740` | `0x522760` |
| `libcameraservice.so` | GOT `getMaxJpegResolution` | `0x523890` | `0x5238b0` |
| `libcameraservice.so` | GOT `roundBufferDimensionNearest` | `0x525240` | `0x525260` |
| `libandroid_runtime.so` | `nativeWriteImage` impl | `0x25628c` | `0x2563dc` |
| `libandroid_runtime.so` | `nativeWriteInputStream` impl | `0x2568fc` | `0x256a4c` |
| `libandroid_runtime.so` | JNI slot `nativeWriteImage` / `Stream` | `0x2d0320` / `0x2d0338` | `0x2d0320` / `0x2d0338` |

> **Note:** When rebasing onto `PLZ110_17.0.1.200(CN01)`, also pair `libcameraservice.so` with `17.0.1.200`'s `/system_ext/lib{,64}/libcameraimpl.so` (mismatched `107` `libcameraimpl.so` crashes inside `CameraServiceExtImpl::setCameraServiceInstance`), and inject `DT_NEEDED` with `native_hooks/elf_add_needed.py` to preserve 16 KB page alignment (`13` program headers).

### 2. Clean-Flash Swipe-Up "More Modes" Drawer (`Dada.H()I -> 1`)
On `MiuiCamera 6.8.002230.0`, `com/mi/device/Dada` inherits `Hongkong.H()I -> 0` (tab mode) from the Xiaomi 18 Pro profile. On a clean flash (or after `pm clear com.android.camera`), `Lu2/T;->G()I` falls back to `H()` and persists `pref_open_more_mode_type=0`, preventing the bottom shutter bar swipe-up from opening the More Modes drawer. Applying `patches/miuicamera-dada-clean-flash-drawer.patch` overrides `Dada.H()I` to return `1`, verified live after `pm clear com.android.camera` to write `<int name="pref_open_more_mode_type" value="1" />` and open the full More Modes drawer immediately.

---

## `MiuiCamera 6.8.002230.0` Swipe-Down Menu Cleanup, Video `3:4` Full-Sensor & Preview FPS Enhancements

Added in `cam68_enhancements/` and `tools/build_cam68_v2.py`:

1. **Photo (`0xa3`) Swipe-Down Menu Blank-Circle Fix (11 Clean Native Toggles):**
   - `FragmentTopMenu.Ks()` (`p5/T.smali`) is hooked via `DadaCamHelper.sanitizeTopMenuList(List)` to strip blank top-bar placeholders (`0xd8` / null or empty `Lb5/a` providers) and restore missing native `Tilt-shift (0xe4)` and `Beautify (0xef)` before `Shutter style (0x10a)`.
   - Renders all **11 clean native Xiaomi toggles** (`HDR`, `Photo resolution`, `Aspect ratio`, `Timer`, `Timed burst`, `Watermark`, `Super macro`, `Tilt-shift`, `Beautify`, `Shutter style`, `Settings`) with **zero blank circles** and zero custom `Ultrawide focus` overrides.
2. **Video (`0xa2`) & Pro Video (`0xb4`) `3:4` Full-Sensor Recording (`open_gate` Across All 4 Lenses):**
   - Unlocks `3:4` Aspect Ratio in `r2/T.smali`, preserves 720p/1080p/4K + 24/30/60fps matrix in `r2/h0.smali`, routes Video (`0xa2`) `3:4` through normal SAT+Front `0x8004` opmode in `r4/d.smali`, enables native 4:3 viewfinder framing (`Gu/b.smali` & `A8/O.smali`), and applies universal 4:3 `CamcorderProfile` sizing (`960x720` / `1440x1080` / `2880x2160`) in `DadaCamHelper.applyVideo34Profile()`.
3. **Smooth Preview FPS & Multi-Lens Stress Stability:**
   - Removes legacy `0.6x` LDC/AF `CaptureRequest` overrides and enforces HAL-native `[30, 30]` AE target FPS range in `l9/p0.smali:d0()`, `l9/C0.smali:resumePreview`, and `ma/b0.smali:b()` (`SessionParameters`).
   - Verified live on Xiaomi 15 (`dada`): `0.6x` Video SAT streams `24.88–29.94 FPS` (`skip preview: 0`), and a continuous **20-shot multi-lens `cameraserver` stress benchmark** (`5x Rear 1x` → `5x Rear 0.6x` → Leica style toggle + `5x Rear 2.6x` → `5x Front 0.8x` without app restart) completed **20/20** with identical PIDs (`com.android.camera`, `cameraserver`, `vendor.qti.camera.provider-service_64`) and **0 crashes/ANRs**.

---

## MagicOS 11 port (branch `for_magicos`)

Camera app 6.8.003500.6 (Xiaomi 18 Pro) with the Xiaomi 15 camera service on MagicOS 11. Status of Phase 6.8, measured on the device:

| Area | Result | Where |
| :--- | :--- | :--- |
| Device settings | The app has no settings class for `dada` and used generic ones. 48 settings of the stock Xiaomi 15 camera are back | `com/mi/device/Dada.smali` in the patch |
| Phone identity | Camera libraries check `ro.product.device`, which MagicOS sets to its own name. Lookups are redirected inside the camera service only | `native_hooks/dada_camid.cpp` |
| Essential Moment | `B&W film`, `Modern vintage`, `Iconic CCD` differ in preview and photo | patch |
| Live cinematography | All four styles save motion photos. `Red carpet` is a 120 fps session without a photo stream, so its still is 1920x1080 | `DadaLiveFrame.java` |
| Motion photos | Google format plus the tag that the MagicOS Gallery reads | `DadaLiveTag.java` |
| Video | `720p 24`, `720p 60`, `1080p 24` added | patch |
| Pro mode | `JPG` / `RAW` / `URAW`, 12.5 and 50 MP, real 50 MP DNG files | `DadaDng.java`, `DadaDngHeader.java` |
| 50 MP Ultra RAW | Three frames merged on the CPU, noise 1.5 to 2 times lower. Not the Xiaomi AI merge: its 50 MP model is not in any firmware we have | `dada_aisp.cpp`, `raw_merge.cpp` |
| Leica switch | `Vibrant` / `Authentic` without a new camera session, about 65 ms | patch |
| AI Camera | The first photo is enhanced too. Xiaomi's plug-in skips it because its model is still loading | `dada_aiie.cpp` |
| Permissions | Granted by a default-permissions file, no dialogs on first start | `default-permissions-com.android.camera.xml` |

Known limits: the purple-fringe step (`libmorpho_Depurple.so`) fails and crashes the camera service, so it stays off with `persist.vendor.camera.algoengine.depurple.enable=0`. The Essential Moment colour tables are chosen from the ones in the app to match the look, they are not Xiaomi's originals.

### Build

```bash
# 1. Base port, 2. Phase 6.8 changes, 3. Phase 6.9 changes (see magicos_enhancements/README.md)
BASE_APK=Mi18Pro_6.8.003500.6.apk OUT_APK=MiuiCamera_mi18pro.apk python3 magicos_enhancements/build_cam68pro_magicos.py
BASE_APK=MiuiCamera_mi18pro.apk OUT_APK=MiuiCamera_p68.apk python3 magicos_enhancements/build_phase68.py
BASE_APK=MiuiCamera_p68.apk OUT_APK=MiuiCamera_p69.apk python3 magicos_enhancements/build_phase69.py
# Libraries
ANDROID_NDK_HOME=/path/to/ndk native_hooks/build.sh
# The camera service loads libdada_camid.so, cameraserver loads libdada_camfix_mos.so
python3 native_hooks/elf_add_needed.py vendor.qti.camera.provider-service_64 provider.patched libdada_camid.so
```

Install `libdada_camid.so` to `/odm/lib64` (0644, `vendor_file`), the patched service to `/odm/bin/hw` (0755, root:shell, `hal_camera_default_exec`) and the permission file to `/system/etc/default-permissions` (0644).

## Repository Layout

```text
├── README.md
├── LICENSE
├── docs/
│   ├── ARCHITECTURE.md               # Deep technical analysis of core root causes
│   └── MANUAL_INTEGRATION_GUIDE.md   # End-to-end ROM build & super.img integration guide
├── native_hooks/
│   ├── dada_camfix.cpp               # libcameraservice.so GOT shim (50MP BLOB/RAW + watermark BLOB passthrough)
│   ├── dada_rtfix.cpp                # libandroid_runtime.so DngCreator JNI hook (50MP RAW + Ultra RAW)
│   ├── patch_elf_needed.py           # Clean AArch64 ELF64 PT_LOAD + DT_NEEDED injector
│   ├── elf_add_needed.py             # 16 KB-aligned ELF64 DT_NEEDED prepender (ColorOS 17 13-phdr safe)
│   └── build.sh                      # Android NDK r26+ C++ build script
├── patches/
│   ├── vendor_sepolicy_misys_watermark.cil        # 5-line static SELinux CIL fix for full-res watermarks (no MiuiGallery)
│   ├── miuicamera_dng_thumbnail.patch             # Unified diff for smali/n7/x.smali
│   ├── miuicamera_adaptive_icon.patch             # Unified diff for AndroidManifest.xml + flb.xml
│   ├── miuicamera-top-menu-obfu-res-fallback.patch # Unified diff for smali_classes3/Sf/a.smali (top-chevron crash fix)
│   ├── miuicamera-dada-clean-flash-drawer.patch    # Override com/mi/device/Dada.H()I -> 1 for clean-flash More Modes drawer
│   ├── dualcam_predepth_params_pro.patch          # DenseNN switch & paramIsTrustAfCode = 0
│   ├── dualcam_depth_params_pro.patch             # Stereo SGBM/BM/Mt tuning, paramSDR = 0, paramSDRT = 0.0
│   ├── dualcam_bokeh_params_pro.patch             # DoF method & non-human Mono blur LUT
│   ├── camxoverridesettings.patch                 # SelectTuningDataByRegion=FALSE & low-light/ISZ tuning
│   ├── arcsoft_dynamicEV_config.patch             # Low-light & backlit EV floor (-6)
│   ├── arcsoft_turbohdr_dynamicEV_config.patch    # Backlit TurboHDR EV floor (-6 / -7.5)
│   ├── miai_mfnr_config.patch                     # 8-frame Wide SuperNight / MFNR tuning
│   ├── misoverridesettings.patch                  # Telephoto / low-light overrides
│   ├── xiaomi_chiofflinesetting.patch             # Offline low-light / 3rd-party ISZ unlock
│   ├── xiaomi_satsettings.patch                   # Tele-to-Wide fallback & Preview Zoom EIS tuning
│   ├── beauty_config_cn.patch                     # Neutral GLRegion defaults for FrontCapture/Portrait/SuperNight
│   ├── beauty_config_gl.patch                     # Align SoutheastAsiaRegion front defaults to GLRegion
│   ├── camera_props_and_front_chromatix.txt       # Prop harmonization, nyako.rc cleanup & Global front chromatix guide
│   └── odm_build_prop.txt                         # Persistent capdepth/capbokeh debuglitemode=0 props
├── tools/
│   ├── apply_camera_json_tuning.py                # Patches-only JSON tuner for harbo_config.json & mialgo_sn_config.json
│   └── generate_night_tone_lut.py                 # Additive strictly-monotonic NightToneRecovery HaldCLUT & .cube generator
├── cam68_enhancements/
│   ├── src/com/android/camera/util/DadaCamHelper.java  # 11-toggle menu cleanup, [30,30] preview FPS, Video 3:4 profile & hardware-synced 1x<->2.6x optical parallax alignment
│   └── stubs/b5/{a,i}.java                             # Minimal compile stubs
├── tools/build_cam68_v2.py                             # Reproducible MiuiCamera 6.8.002230.0 patcher & 16KB signer (v10)
└── icon_port/
    ├── port_coloros_icon.py          # Straight-alpha adaptive + Flux monochrome generator
    ├── flb.xml                       # <adaptive-icon> template with <monochrome>
    └── README.md                     # Instructions to extract native ColorOS 17 layers
```

---

## Batch-10 Enhancement — Hardware-Synced `1x <-> 2.6x` Optical Parallax Alignment (`MiuiCamera` v10)

- **Root Cause:** Xiaomi 15's physical `60mm` Telephoto lens (physical ID `"4"`, `9.00 mm`) is vertically displaced relative to the `23mm` Main Wide lens (physical ID `"2"`, `6.55 mm`), causing an upward portrait / leftward landscape framing jump during `1x <-> 2.6x` SAT lens handoff.
- **Fix (`DadaCamHelper.java` + `build_cam68_v2.py`):**
  - Hooks `MiCamera2` preview `CaptureCallback` (`classes3/l9/C0$k.smali:onCaptureCompleted`) -> `DadaCamHelper.onPreviewResult()` to track live `LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID` and `CONTROL_ZOOM_RATIO` on every hardware frame (**6 ms** sync latency).
  - Hooks `RenderEngineV2` `SurfaceTexture.getTransformMatrix([F)` (`classes2/Vu/f.smali:i()` & `f([F)`) -> `DadaCamHelper.adjustPreviewMatrix()` applying a smooth cubic ease-in-out pre-scale ramp (`1.0x -> 1.12x` across `2.05x–2.52x`) and calibrated optical parallax compensation (`offU = -0.010`, `offV = +0.047`) strictly clamped inside `[0, 1]` for zero black borders.
- **Live Verification (`dada`):** Cross-correlation between `1x` and `2.6x` viewfinder frames dropped vertical jump from `dy = -0.101` (`-156 px`) to **`dy = +0.0050`** (`~8 px`, `corr = 0.968`) with exact `0.6x / 1x / 2x / 2.6x / 5x` zoom pills and zero black borders.

---

## Batch-13 Enhancement — Instant Post-Shutter ColorOS Gallery Launch (`MiuiCamera` v11)

- **Root Cause:** After tapping shutter, `FragmentBottomAction` (`z4/z.smali:X0()`) suppresses thumbnail clicks while `CaptureModule` / `Camera2Module` finishes background JPEG/ProXDR serialization (`~2.45 s`), forcing users to wait or tap the thumbnail multiple times before `com.coloros.gallery3d` opens.
- **Event-Driven Fix (`DadaCamHelper.java` + `tools/build_cam68_v2.py`):**
  - Hooks `FragmentBottomAction` (`z4/z.smali`: `X0()` + `onClick`/`ft()`), `m6/f.smali`, `CaptureModule$a.smali`, `Camera2Module.smali`, `Camera.smali`, and `E1/o5.smali` with zero polling loops.
  - When the user taps the thumbnail right after shutter while capture processing is still running, `DadaCamHelper` immediately launches `com.coloros.gallery3d` using the current/latest MediaStore photo URI while the background pipeline finishes writing the full ProXDR JPEG cleanly to DCIM.
- **Live Verification:** Single thumbnail tap `0.35 s` after shutter now opens ColorOS Gallery in **`0.22 s` from tap (`0.75 s` from shutter)** vs `2.45 s` + 2 taps previously, with full ProXDR JPEG saved cleanly in background (`0` crashes, `16 KB` aligned, V1/V2/V3 signed).

---

## Quick Start for ROM Porters

1. **Compile & Inject Native Shims (`system`):** See [docs/MANUAL_INTEGRATION_GUIDE.md](docs/MANUAL_INTEGRATION_GUIDE.md#1-build-and-inject-native-system-shims) or download the prebuilt `libdada_camfix.so` and `libdada_rtfix.so` from [GitHub Releases (`v1.0.0`)](../../releases).
2. **Patch & Rebuild `MiuiCamera.apk` (`product`):** Apply `patches/miuicamera_dng_thumbnail.patch`, port ColorOS 17 icons with `icon_port/port_coloros_icon.py`, 16K-align (`zipalign -P 16 4`), sign v2+v3 (never ship `.apk.idsig` inside `/product/priv-app/MiuiCamera/`).
3. **Apply ODM Portrait Patches & Props (`odm`):** Pull the stock `dualcam_*_params_pro.json` files, strip CRLF, and apply the three `patches/dualcam_*_params_pro.patch` files (see [Applying](#applying-patches-only)). Append `patches/odm_build_prop.txt` to `/odm/etc/build.prop`.
4. **Rebuild EROFS & Pack `super.img`:** Follow [docs/MANUAL_INTEGRATION_GUIDE.md](docs/MANUAL_INTEGRATION_GUIDE.md#4-rebuild-erofs-partitions-and-pack-superimg).

---

## Known Limitations (Future Work)

1. **Portrait Human-Subject Verification:** The Portrait fix above is verified on non-human subjects (box, desk, light bulb). Human-subject Portrait captures were not part of the recorded verification run, so human edge quality and `f/0.95` blur on people remain to be confirmed. Non-human `1x` `f/0.95` light-bulb blur also varies between shots (`BL` `0.63–1.28`).
2. **50MP 14-bit Ultra RAW:** on ColorOS, Ultra RAW works at `12.5MP` only. The MagicOS port adds `8192x6144` with its own CPU merge, see [MagicOS 11 port](#magicos-11-port-branch-for_magicos).

---

## Credits

- **`turbo-boo/android_device_xiaomi_dada-miuicamera`** — Initial `DngCreator` / `8192x6144` full-resolution RAW metadata research for Xiaomi 15 (`dada`).
- Xiaomi `dada` HyperOS (`OS4.0.0.11.XOCMIXM` / `OS4.0.0.22.XOCCNXM`) & ColorOS 17 (`OnePlus/PLZ110/OP64DDL1`) port engineering contributors.
