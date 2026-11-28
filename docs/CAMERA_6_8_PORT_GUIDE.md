# CAMERA-APK-UPDATE.md — Xiaomi 15 (`dada`) `MiuiCamera` `6.8.002230.0` Port & Optimization Log

- **Device:** Xiaomi 15 (`dada`, model `24129PN74G`, SM8750 / Snapdragon 8 Elite, `speed_bin = 232`, `DTB #0`)
- **ROM Base:** Rootless ColorOS 17 V6 ("Taroversion" `v7.10`, `ro.build.version.ota=PLZ110_11.C.17_1170_202611272230`, API 37 framework over Xiaomi `OS4.0.0.22.XOCCN` `vendor`/`odm` HALs)
- **Kernel / Mount Stack:** `v6.6.163-tarostream-r1` BakaSU + SUSFS + active `NoMount` metamodule (`v2.3.1`)
- **Target APK:** `<workspace>/Camera-Apks/Mi18Pro_6.8.002230.0.apk`
- **Guardrails:** Strict zero-PII hygiene, zero background polling loops, `OplusCamera` untouched (benchmark only), canonical ROM tree & `super.img` strictly untouched until user approval.

---

## Checkpoint 1 (Actions 1–4) — Storage Cleanup, Reference Mounts & Baseline Audit (2026-11-28)

### Actions Completed
1. **Audited Entire Workspace Storage (`Project1/`):** Ranked all top-level/depth-2 directories and files `>100 MB` across `<workspace>/`, verified host symlinks (`<host-path>`, `<host-path>`, `<host-path>`, `linux-offload/*`), and confirmed `Xiaomi15_ColorOS17_V6/images/super.img <-> phase3_work/FINAL_FLASHABLE_ROM_HDR_OTG/super.img` hardlink (`inode=1466574, nlink=2`) and `build_v7_10_super_dedupe.py` DLKM references.
2. **Purged Obsolete Intermediate Build & Verify Directories (Phase 1 Complete):**
   - Backed up `promote_v7_10_romtree.py` & `build_v7_10_super_dedupe.py` into `work/` and `dada_camfix.cpp` into `work-cam68/src/`.
   - Removed obsolete intermediate staging/batch directories (`tmp/`, `work/{ref_cos16_beta3_imgs,pmx,workspace_scratch_backup,stage1,logs,refs,opluscam,r11,...}`, `work-batch{2..5}`, `work-verify*`, `work-{re,v79,flux-fix,kernel,titanium,stage,live-mod,ims,research,extradim}`, obsolete Nov 7 base dumps in `Xiaomi15_ColorOS17_V6_output/output/` while preserving `system_dlkm_a.img` & `vendor_dlkm_a.img`, `phase3_work/euicc/downloads/`, and Nov 16 overlay `.tar` backups).
   - **Disk Reclaimed:** `<workspace>` free space increased from **`26 GB` (94% used) → `89 GB` (79% used)** (**`+63 GB` reclaimed**).
   - Verified all protected assets 100% intact (`Xiaomi15_ColorOS17_V6/`, `full-rom-workspace.ext4`, `packing/`, `dada_global-ota_full-OS4.0.0.11.XOCMIXM...`, `Camera-Apks/`, `dada-closed-modules/`, `kernel-6.12-bringup/`, `work/v7_10_promoted_manifest.json`, `tools/`, `host_deps/`, `linux-offload/`).
3. **Device & Toolchain Baseline Verified:**
   - Live device running native `v7.10` (`OTA=PLZ110_11.C.17_1170_202611272230`), `NoMount v2.3.1` active at `/data/adb/metamodule`, `/system/lib64/libdada_camfix.so` (`6,504 B`) active, current `/product/priv-app/MiuiCamera/MiuiCamera.apk` = `6.7.000180.0` (`670001800`, `199,366,728 B`).
   - Host toolchain ready: `Project1/tools/bin/{aapt2,apksigner,zipalign,baksmali,smali,d8,dexdump}`, `/usr/bin/{apktool,readelf,objdump,ffmpeg,ffprobe,python3,gh,git}`.
4. **Mounted Reference ROMs Read-Only & Cloned Repo:**
   - Pulled live `v710_MiuiCamera.apk`, mounted stock `dada_global` (`OS4.0.0.11.XOCMIXM`) `{product,odm,system_ext}.img` and `full-rom-workspace.ext4` strictly read-only under `work-cam68/`, and cloned `ampereforest/xiaomi-dada-miuicamera-port-fix` into `work-cam68/repo/`.

### Next Steps
- Run 4-way comparative reverse engineering (`Mi18Pro_6.8.002230.0.apk` vs `mi15_6.7.000070.0.apk` vs `v710` `6.7.000180.0` vs stock `dada_global` `6.7.000280.0`): Manifest, native `.so` NEEDED/16KB alignment, `assets/`, and Smali (`DataItemFeature`, device codename/hardware detection, MIVI/AISP checks, Leica/watermark/icon resources).


---

## Checkpoint 2 (Actions 5–8) — 4-Way APK Reverse Engineering & `MiuiCamera 6.8` Port Build (2026-11-28)

### Actions Completed
5. **4-Way Comparative APK Analysis (`6.8.002230.0` vs `mi15_6.7.000070.0` vs `v710 6.7.000180.0` vs stock `6.7.000280.0`):**
   - Verified all **49** `lib/arm64-v8a/*.so` libraries in `Mi18Pro_6.8.002230.0.apk`: 45/49 byte-identical to `v7.10`, 4 updated (`librender_engine.so`, `libresource_loader.so`, `libDocumentProcess.so`, `libcamera_recorder_mem.so`), **0** missing `readelf -d` NEEDED symbols against ROM `lib64`, **0** non-16KB aligned ELFs, and **0** newly required permissions.
   - Decoded XOR-obfuscated `com.mi.device.*` classes and `LEu/q4;->l(0x26f1ac18, s)` config strings across all 4 APKs. Confirmed `6.8.002230.0` ships only `Hongkong` (Xiaomi 18 Pro) and `Madrid` (Xiaomi 18 Pro Max) extending `CommonFlagship`, with **78** R8-devirtualized `instance-of Hongkong` flagship gates (76 in `Common`/`CommonFlagship`, 2 in `Pe/b.smali`) and **no** `com.mi.device.Dada` class.
   - Verified `LPe/d;->f()` resolves `Build.DEVICE="dada"` → `"com.mi.device.Dada"` → direct `Class.forName("com.mi.device.Dada")` (unmapped in `LYf/a;->a`).
6. **Engineered `com.mi.device.Dada` Smali & Ported All `v7.10` Fixes (`work-cam68/build_cam68_apk.py`):**
   - Un-finalized `Hongkong` (`䞫䞧䞥䟦䞥䞡䟦䞬䞭䞾䞡䞫䞭䟦䞀䞧䞦䞯䞣䞧䞦䞯.smali`) and created `smali_68/classes3/com/mi/device/Dada.smali` extending `Hongkong`, preserving all 78 flagship feature gates while overriding every Xiaomi 15 (`dada`) hardware difference: model `["XIAOMI","15"]`, 50MP sensor map (`OVX9100`/`S5KJN1`/`S5KJN5` `8160x6144`, empty UltraTele), zoom buttons (`0.6/1.0/2.0/2.6/5.0`), zoom sliders (`60x` photo / `15x` video), focal toggles (`28/35mm`, `75mm`), Master Lens (`28/35/50/75mm`), mode bar/features, ASD lux thresholds, Pro shutter range, and `render_engine`.
   - Ported `Mf/a.smali` (`obfu_res` `FileNotFoundException` fallback) and `l7/A.smali` (DNG `SubIFD[0]` `embedPreviewThumb` + `"Xiaomi Ultra RAW"` 14-bit description for `libdada_rtfix.so`).
   - Added `mirror_obfu_res` resource-ID remapping to mirror all **57** encrypted `assets/obfu_res/` drawables to their rebuilt `res/` paths so encrypted Leica and top-menu icons render natively.
7. **Ported ColorOS 17 Classic & Flux Adaptive Icons:**
   - Generated `fja` launcher icons (`S_FG=0.96, S_MONO=1.524`) from `my_product/media/theme/uxicons/hdpi/com.oplus.camera/{recbg,recfg,monochrome}.png` into `res/mipmap-{xhdpi,xxhdpi,xxxhdpi,anydpi-v26}/` and added `android:roundIcon="@mipmap/fja"`.
8. **Assembled, Aligned & Signed `work-cam68/out/MiuiCamera.apk`:**
   - Downloaded `apktool_2.11.1.jar` (resolved system `apktool 2.7.0` `$avd_*` resource rejection), built `classes.dex` & `classes3.dex` (`smali a --api 35`), repacked with mirrored `obfu_res` (`114` entries), `zipalign -c -P 16 4` passed, signed V2+V3 (no v4 `.idsig`) with Project1 release key (`<release-key>`, verified `apksigner verify`), output `199,965,587 B`.

### Next Steps
- Deploy `/data/adb/modules/dada_miuicamera_68/` via `NoMount`, reboot, verify `6.8.002230.0` loads `com.mi.device.Dada` cleanly with ColorOS icons, lockscreen shortcut, and `libdada_camfix.so` (`wmBlobPassthrough=1`), then test all lenses (`0.6x`, `1x`, `2.6x`/`3x`, `50MP`, UltraRAW, Front) and all video resolutions/framerates (`720p30/60`, `1080p30/60`, `4K24/30/60`, `8K24/30`) + 60fps quality benchmark.


---

## Checkpoint 3 (Actions 9–12) — `NoMount` Deployment, Live Launch Verification & Camera Provider Crash Forensics (2026-11-28)

### Actions Completed
9. **Deployed `MiuiCamera 6.8.002230.0` via `NoMount` & Resolved Runtime Class Verification:**
   - Staged `/data/adb/modules/dada_miuicamera_68/product/priv-app/MiuiCamera/MiuiCamera.apk` via active `NoMount v2.3.1` and rebooted.
   - Resolved two ART verification faults found on first boot:
     - `LinkageError: Dada.B5() overrides final method in Hongkong`: updated `patch_hongkong_nonfinal()` in `work-cam68/build_cam68_apk.py` to strip `final` from all virtual methods in `Hongkong` & `CommonFlagship`.
     - `VerifyError` in `Dada.c1()`: bumped `.registers 6` → `.registers 7` to prevent `v5`/`p0` aliasing; verified 0 errors via `dalvikvm64`.
   - Verified `dumpsys package com.android.camera`: `versionCode=680022300`, `versionName=6.8.002230.0`, signature `<release-key>`, `SYSTEM_CAMERA` + `MANAGE_EXTERNAL_STORAGE` granted.
10. **Verified Live Viewfinder, ColorOS Icons & Lockscreen Shortcut:**
    - Confirmed ColorOS 17 Flux/Classic adaptive icon (`fja`) on launcher dock and lockscreen bottom-right Camera shortcut.
    - Confirmed live 30 fps viewfinder (`29.96 fps`), `0.6 | 1x | 2 | 2.6 | 5` zoom bar, Leica Authentic/Vibrant toggle, Motion Capture, Live Moments, and first full-res `1x` capture (`3072×4096`, `3.14 MB`).
    - Identified watermark fallback `"XIAOMI PHONE"` in `classes2/bv/a.smali:12` (needs `"Xiaomi 15"` patch) and pre-mapped Phase 4 ColorOS Gallery target classes (`classes/E1/X3.smali`, `E1/f4.smali`, `classes8/Qm/g.smali`).
11. **Multi-Lens Crash Reproduction & Full `/data/tombstones/` Forensics (Root Cause of Phase 3 Freeze):**
    - On switching `1x → 0.6x` and capturing, `vendor.qti.camera.provider-service_64` crashed (`SIGSEGV`), leaving a 97 KB EarlyPic and reproducing the exact Phase 3 camera freeze (`cameraserver` watchdog abort during `disconnectImpl` -> `"Unable to connect to camera"`).
    - Audited all 20 tombstones on device: discovered **pre-existing `v7.10` + `6.8` heap-corruption crashes** in `vendor.qti.camera.provider-service_64` across multiple Xiaomi ODM/QTI libraries (`7× GrallocUtils::freeGrallocBuffer` corrupted `GraphicBufferWrapper*` overwritten with `0x1` or `4096×3072/fmt=0x23` or AWB floats; `2× com.xiaomi.plugin.ldc.so PluginPerfLockManager::~PluginPerfLockManager`; `2× je_free invalid address` in `camera.qcom.so` & `libllvm-qcom.so`; `1× facealignpreview.so` NULL read) plus `2× cameraserver` watchdog aborts (`tombstone_06`, `tombstone_12`).
12. **ColorOS 17 Bionic Dual Allocator (`jemalloc` vs `scudo`) Investigation & OLED Saver Enforcement:**
    - Disassembled `/apex/com.android.runtime/lib64/bionic/libc.so`: confirmed Oplus `oplus_use_scudo()` defaults to `jemalloc` on non-Oplus kernels (missing `/sys/kernel/oplus_mm/...`), while `LD_PRELOAD` shim (`work-cam68/src/dada_scudo_shim.c`) enables native `scudo`.
    - Under `scudo`, first capture triggered `tombstone_19`: `Scudo ERROR: invalid chunk state when deallocating address 0x2000070423fb750` (CRC-valid chunk already freed = double-free) inside `/odm/lib64/libmorpho_Depurple.so (alCFR_Instance_Close+188)` ← `QAltekDepurple::deinitCFR()`.
    - Confirmed `/vendor/lib64/libui.so` `sizeof(GraphicBuffer) == 0x100` matches `libcom.xiaomi.grallocutils.so` (while `/system/lib64/libui.so` is `0x118`).
    - Enforced strict OLED Saver (`mWakefulness=Asleep`, `mStayOn=false`) prior to host-side forensic analysis.

### Next Steps
- Complete host-side forensics on why `vendor.qti.camera.provider-service_64` hits heap corruption / double-free under both `jemalloc` and `scudo` (compare `/vendor/lib64/` & `/odm/lib64/` vs stock Xiaomi 15, inspect `alCFR_Instance_Close` + `libdada_scudo_shim.c` + `oplus_use_scudo` paths + `com.xiaomi.immunesystem` + `libcameraopt` + ROM docs).
- Inspect `Dada.smali` vs `Hongkong.smali` for Dual Video concurrent stream configuration alongside the watermark model & Nyako CTA hooks.


---

## Checkpoint 4 (Actions 13–16) — Root-Caused & Fixed `libmorpho_Depurple.so` 8-Byte Double-Free, Watermark Model & Dual Video Repro (2026-11-28)

### Actions Completed
13. **Root-Caused the Multi-Library Camera Provider Heap Corruption & Freeze Bug (Exact Assembly Proof):**
    - Disassembled `/odm/lib64/libmorpho_Depurple.so` (`alCFR_Instance_Init`, `alCFR_Instance_Run`, `alCFR_Instance_Run_SP`, `alCFR_Instance_Close`, `MorphoDepurple_uninit`) and `/odm/lib64/camera/plugins/com.xiaomi.plugin.depurple.so` (`QAltekDepurple::process`, `deinitCFR`).
    - **Exact Bug Chain:** `alCFR_Instance_Init` allocates an **8-byte** handle `P` via `malloc(8)`. When `MorphoDepurple_process` returns non-zero (e.g., on Wide/UW frames where `odm/etc/camera/{w,uw}.bin` is absent or internal depurple returns error), `alCFR_Instance_Run` (`0x11be0..0x11bf4`) prematurely calls `MorphoDepurple_uninit(P)` and `free(P)` (without clearing caller's `mHandle`, passed by value). `QAltekDepurple::process` sees `ret != 0` and immediately calls `deinitCFR()` → `alCFR_Instance_Close(&mHandle)`, which calls `free(P)` a **second time** on the same 8-byte chunk.
    - Under ColorOS 17 `jemalloc`, this 8-byte double-free silently corrupted the 8-byte `tcache` bin shared by `new GraphicBufferWrapper` (8B, causing 7× `GrallocUtils::freeGrallocBuffer` crashes) and `new PluginPerfLockManager` (8B, causing 2× `com.xiaomi.plugin.ldc.so` crashes) plus arena corruption (`camera.qcom.so`, `libllvm-qcom.so`), cascading into `cameraserver` watchdog aborts during `disconnectImpl` (viewfinder freeze + `"Unable to connect to camera"`).
14. **Engineered 4-Byte Surgical Fix (`work-cam68/patch_depurple.py`) & Watermark Model Patch:**
    - Patched `0x11be0` in `/odm/lib64/libmorpho_Depurple.so` (`mov x0, x19` → `b 0x11c20`) so `alCFR_Instance_Run` (and `alCFR_Instance_Run_SP`) returns the error cleanly and delegates cleanup solely to `QAltekDepurple::deinitCFR()` → `alCFR_Instance_Close()` (zero double-free, zero leak).
    - Added `patch_watermark_model()` to `work-cam68/build_cam68_apk.py` patching `classes2/bv/a.smali` (`"XIAOMI PHONE"` → `"Xiaomi 15"`) and `classes3/Pe/c.smali` (`LPe/c;->h` fallback `Build.MODEL` `"PLZ110"` → `"Xiaomi 15"`), verified EXIF `Model = 'Xiaomi 15'`.
15. **Deployed Clean `NoMount` Bundle & Verified 10/10 Rapid Multi-Lens Capture Stability:**
    - Removed temporary `scudo` test files, deployed patched `MiuiCamera.apk` (`199,981,971 B`) + patched `/odm/lib64/libmorpho_Depurple.so` (`sha256=95ab405a...`) via `NoMount`, rebooted cleanly (`vendor.qti.camera.provider-service_64` PID `2253`, `cameraserver` PID `2840`).
    - Executed 10 rapid multi-lens shots (`3× 1x` → `3× 0.6x` → `3× 2.6x` → `1× 1x`): **10/10 full-resolution JPEGs (`3.11–4.25 MB`)**, **0 EarlyPics**, **0 provider restarts (PID `2253` stable)**, **0 `cameraserver` watchdogs (PID `2840` stable)**, **0 new tombstones (`42` unchanged)**.
16. **Pre-Mapped Dual Video Failure Gate (`Common.G2()Z`) & Captured Live Dual Video Repro:**
    - Identified `Common.G2()Z` (`instance-of p0, Hongkong`) gating 28 Dual Video 4K/SAT call sites across `DualVideoModuleBase`, `DualVideoRecordModule`, `f3/e` (`CameraIDManager`), `v2/E`, and `r2/h0` (inherited as `true` by `Dada extends Hongkong`, requesting Xiaomi 18 Pro 4K/SAT dual streams on `dada`).
    - Reproduced `Video → Swipe Up → Dual video` on live device (`work-cam68/dual_video_log.txt`, `dual_video_repro.png`) and immediately restored OLED Saver (`mWakefulness=Asleep`, `mStayOn=false`).

### Next Steps
- Inspect `dual_video_repro.png` & `dual_video_log.txt`, fix Dual Video (`G2()Z` override in `Dada.smali` + any additional concurrent stream/camera-ID mismatch), and verify Dual Video preview, recording, and clean exit.
- Complete full Photo lens/50MP/watermark/UltraRAW/Front check + Video resolution/fps matrix (`720p30/60`, `1080p30/60`, `4K24/30/60`, `8K24/30`) + 60fps vs 30fps quality benchmark, then proceed to 20-shot Leica stress benchmark, Phase 4 cold-start gallery stutter fix, and Phase 5 anti-shake tuning.


---

## Checkpoint 5 (Actions 17–20) — Dual Video Verified, Phase 4 Root-Caused & Patched, 50MP & Clean-Flash CTA Applied (2026-11-28)

### Actions Completed
17. **Verified Full Dual Video 4K30 Lifecycle (End-to-End Stability Proof):**
    - With the `libmorpho_Depurple.so` double-free fix active, tested `Video → Swipe Up → Dual video` (`(600,1944)`): confirmed live 30.2 fps Rear+Front split preview, recorded **5.57 s HEVC 4K30** (`2160×3840`, `30.18 fps`, `48.7 Mbps`, AAC `320 kbps`, `34.5 MB`), live camera swap, clean exit back to Video, and Front camera open/close — **0 crashes, 0 `"Can't connect to camera"` errors, 0 provider/cameraserver restarts, 0 new tombstones**.
18. **Profiled Cold-Start vs Warm-Start Gallery Thumbnail Stutter (Phase 4 Baseline):**
    - Captured filtered millisecond `logcat` timeline (`work-cam68/gal_trace_before.txt`, `gal_trace2_before.txt`) and inspected `Camera.smali`, `E1/X3.smali`, `E1/s2.smali`, `Qm/{d,g}.smali`, `Ym/a$c.smali`, and `OppoGallery2.apk` manifest.
    - **Exact Phase 4 Root Causes Identified:**
      1. `E1/X3.smali:141` & `Qm/g.smali:314` hardcoded `setPackage("com.miui.gallery")` on `com.android.camera.action.REVIEW` without MIME type, AND `AndroidManifest.xml` `<queries>` omitted `com.coloros.gallery3d`. Every thumbnail tap failed `queryIntentActivities` (skipping `Camera.qt()` preview pre-pause & transition setup), threw `ActivityNotFoundException` (`result code=-91`), probed missing `com.miui.mediaviewer` (`NameNotFoundException`), and fell back to generic `ACTION_VIEW` (`+26–28 ms` wasted per tap).
      2. `E1/s2.smali:1339` & `Qm/d.smali:223` failed `bindService("com.miui.gallery.action.BIND_SERVICE")` (`not found`) while still setting `mIsGalleryServiceBound=true` (spurious `Unbind failed` on pause), leaving `com.coloros.gallery3d` completely cold until the first thumbnail tap (`+348 ms` cold `Start proc` vs `+149 ms` warm).
      3. Identified `OppoGallery2`'s exported zero-permission main-process provider (`com.oppo.gallery3d.open.provider` / `GalleryOpenProvider`) and `com.oppo.gallery3d.app.ViewGallery`'s native `com.android.camera.action.REVIEW` filter (`image/*`, `video/*`).
19. **Audited & Patched 50MP Mode Drawer (`o3()Z`), Clean-Flash CTA (`Th/c.smali`), & Phase 4 ColorOS Gallery (`work-cam68/build_cam68_apk.py`):**
    - Confirmed `"Madrid"` in `Pe/b.s2()` is Xiaomi's stock `dada` Leica Theme / Legend Bokeh feature flag (kept intact).
    - Overrode `Dada.o3()Z -> false` so the More drawer & Settings show `Ultra HD` (`50MP`) instead of `200MP`.
    - Patched `classes5/Th/c.smali` `c()Z -> true` (6.8 equivalent of `libNyako_hook_default.so`'s `ei.c.c` CTA bypass) for clean-flash safety.
    - Added `<package android:name="com.coloros.gallery3d"/>` to `AndroidManifest.xml` `<queries>`, patched `E1/X3.smali` & `Qm/g.smali` to send `com.android.camera.action.REVIEW` directly to `com.coloros.gallery3d` with explicit `"image/*"`/`"video/*"` MIME + `FLAG_GRANT_READ_URI_PERMISSION`, patched `Camera.smali` & `Ym/a$c.smali` empty-thumbnail fallbacks to `com.coloros.gallery3d`, and replaced dead `com.miui.gallery.action.BIND_SERVICE` in `E1/s2.smali` & `Qm/d.smali` with a one-shot `acquireUnstableContentProviderClient("com.oppo.gallery3d.open.provider")` + immediate `close()` pre-warm (zero held IPC, zero polling).
20. **Rebuilt, 16KB-Aligned, Signed, Deployed & Built Analysis Tools (`work-cam68/analyze_{video_quality,photo_batch}.py`):**
    - Rebuilt `work-cam68/out/MiuiCamera.apk` (`199,981,971 B`, `sha256=faf83986...`, 16KB aligned, V3 signed `<release-key>`), cleared `/data/dalvik-cache` & `/data/system/package_cache/*/MiuiCamera*`, deployed via `NoMount`, rebooted cleanly, and enforced OLED Saver.
    - Audited existing `v7.10` Wave 1 `odm/etc/camera/` configs (`camxoverridesettings.txt`, `misoverridesettings.txt`, `harbo_config.json`, `mialgo_sn_config.json`, `miai_mfnr_config.yaml`) in preparation for Phase 5 handheld anti-shake tuning.

### Next Steps
- Benchmark Phase 4 cold-start gallery thumbnail tap across ≥3 consecutive cold launches (measuring tap-to-display latency and verifying zero `ActivityNotFoundException` / zero cold process fork stutter).
- Execute Phase 2 full photo (`50MP`+Leica watermark, `12.5MP`+Leica watermark, Pro UltraRAW DNG, lockscreen Camera shortcut) & full video resolution/fps matrix (`720p30/60`, `1080p30/60`, `4K24/30/60`, `8K24/30`) + `OplusCamera` vs `MiuiCamera 6.8` 60fps quality benchmark.
- Execute Phase 3 mandatory 20-shot Leica Vibrant/Authentic multi-lens stress benchmark + `OplusCamera` handoff, then Phase 5 post-processing audit & handheld anti-shake tuning, then Phase 6 `camera-6.8` GitHub push & cleanup.


---

## Checkpoint 6 (Actions 21–24) — Phase 4 Verified 3/3 Cold Starts & Phase 2 Full Photo/Video/60fps Matrix Verified (2026-11-28)

### Actions Completed
21. **Verified Phase 4 Cold-Start Gallery Thumbnail Fix Across 3 Consecutive Cold Launches:**
    - Force-stopped both `com.android.camera` and `com.coloros.gallery3d` before every run (`work-cam68/gal_trace_after.txt`).
    - **3/3 runs:** `com.coloros.gallery3d` was silently pre-warmed via one-shot `GalleryOpenProvider` (~1s after Camera launch → `The Process com.coloros.gallery3d Already Exists in BG`), `com.android.camera.action.REVIEW` (`image/*`, `FLAG_GRANT_READ_URI_PERMISSION`) resolved directly to `com.coloros.gallery3d/com.oppo.gallery3d.app.ViewGallery` (`result code=0`), with **0 `ActivityNotFoundException` (`-91`)**, **0 `Unable to start service com.miui.gallery`**, **0 `Unbind failed`**, and `Camera.qt()` (`pausePreview`) + `ProXDR` active (`Displayed +324–337ms` on fresh post-force-stop cold process; `~149ms` warm).
22. **Verified Lockscreen Camera Shortcut & `Ultra HD` (`50MP`) Mode Drawer:**
    - Verified bottom-right lockscreen shortcut swipe launches `com.android.camera/.Camera` directly over lockscreen (`screens/lockscreen_cam.png`).
    - Verified More drawer displays **`Ultra HD`** (no `200MP`) with all 57 mirrored `obfu_res` icons rendering cleanly (`screens/more_drawer_68.png`), and `Ultra HD` captured full **`6144×8192` (`50.3 MP`, `9.56 MB`, `model='Xiaomi 15'`, `GainMap=1`, `MPF=1`)**.
23. **Verified Full-Resolution `12.5 MP` Leica Classic Watermark & Pro `14-bit UltraRAW` DNG:**
    - Verified Leica Classic Watermark renders **`XIAOMI 15` | `23mm f/1.62 1/25s ISO1250`** at full **`3072×4534`** (`3.25 MB`, `GainMap=1` / `ProXDR`, `libdada_camfix.so` `wmBlobPassthrough=1` active, zero `MiuiGallery` needed).
    - Verified Pro **Ultra RAW** captured **`25.3 MB` 14-bit DNG** (`IFD0 4096×3072`, `ImageDescription='Xiaomi Ultra RAW'`, embedded **`SubIFD0 256×192`** preview thumbnail via `l7/A.smali`).
24. **Verified Complete Video Matrix (`720p30`, `1080p30/60`, `4K24/30/60`, `8K24/30`, Dolby Vision + SDR, Dual Video 4K30) & 60fps Parity:**
    - Recorded and `ffprobe` + frame-analyzed **12 clips** across SDR & Dolby Vision (`work-cam68/analyze_video_quality.py`, `run_video_matrix.py`, `run_video_sdr_and_50mpwm.py`):
      - `720p30` SDR (`1280×720@30.04`, `5.4 Mbps`, `noiseMAD=0.43`; `720p60` is not exposed by stock `dada` HAL `vsquality=5@30`)
      - `1080p30` SDR (`1920×1080@30.03`, `21.5 Mbps`, `Y=94.0±35.0`, `DR=116.7`, `sat=0.146`, `noiseMAD=0.61`) vs **`1080p60` SDR** (`1920×1080@60.12`, `26.3 Mbps`, `Y=94.6±35.1`, `DR=117.2`, `sat=0.149`, **`noiseMAD=0.61`**) — **exact parity, zero grainy/hazy regression!**
      - `4K24` (`71.4 Mbps`), `4K30` (`57.4 Mbps`, `Y=92.7`, `DR=115.9`, `noiseMAD=1.21`) vs **`4K60` SDR** (`72.9 Mbps`, `Y=95.2`, `DR=117.2`, **`noiseMAD=1.21`**) — exact parity!
      - Dolby Vision HLG `1080p60` (`67.8 Mbps`, `noiseMAD=1.21`), `4K24` (`75.7 Mbps`), `4K30` (`114.4 Mbps`), `4K60` (`112.6 Mbps`, `noiseMAD=1.21`).
      - **`8K24`** (`7680×4320@24.03`, `81.5 Mbps`, `noiseMAD=0.61`) & **`8K30`** (`7680×4320@30.07`, `83.6 Mbps`, `noiseMAD=0.61`).
    - Zero crashes, zero provider/cameraserver restarts (`PROVIDER=2250`, `CAMSERVER=13204`), zero new tombstones (`48` unchanged).

### Next Steps
- Run `OplusCamera` `1080p30` vs `1080p60` reference benchmark + **Mandatory Phase 3 20-Shot Leica Stress Benchmark** (5× Vibrant `1x` → 5× Vibrant `0.6x` → 5× Authentic `1x` → 5× Authentic `2.6x`) + Cross-App Handoff (`MiuiCamera` → `OplusCamera` → `MiuiCamera`), plus confirm `50MP` Leica Watermark in Photo mode.
- Complete Phase 5 post-processing audit of all 20 benchmark shots & handheld anti-shake (hand-tremor) calibration + before/after shaky benchmark, then Phase 6 `camera-6.8` GitHub push & clean hold.


---

## Checkpoint 7 (Actions 25–28) — 20-Shot Leica Stress Benchmark PASSED, Post-Processing Audit & Phase 5 Handheld Anti-Shake Deployed (2026-11-28)

### Actions Completed
25. **Executed Mandatory Phase 3 20-Shot Multi-Lens Leica Stress Benchmark + Cross-App Handoff (`work-cam68/run_20shot_and_oplus_bench.py`):**
    - Shot 20 consecutive photos across 4 lens/style groups (**5× Leica Vibrant 2× ISZ `46mm`**, **5× Leica Vibrant `0.6x` `14mm`**, **5× Leica Authentic `1x` `23mm`**, **5× Leica Authentic `2.6x` `60mm`**): **20/20 full-resolution JPEGs saved**.
    - Closed `MiuiCamera 6.8` → launched `OplusCamera` (`Client PID: 23180`, Camera ID `0`, live viewfinder `screens/handoff_oplus.png`) → closed `OplusCamera` → reopened `MiuiCamera 6.8` (`Client PID: 25101`, Camera ID `5`, crisp live viewfinder `screens/handoff_miui68_verify.png`).
    - **Stability Score:** `PROVIDER_PID=2250` unchanged, `CAMSERVER_PID=13204` unchanged, `TOMBSTONES=48` unchanged — **0 crashes, 0 provider restarts, 0 `cameraserver` watchdogs, 0 freezes, 0 `"Unable to connect to camera"` errors**.
26. **Completed Phase 5 Full 20-Shot Post-Processing & EXIF Audit (`work-cam68/analyze_photo_batch.py`):**
    - Audited all 20 benchmark JPEGs: **20/20** `model='Xiaomi 15'`, **20/20** `GainMap=1` (`ProXDR` UltraHDR), **20/20** `MPF=1`, **0/20** `EarlyPic` (`early=0`), consistent file sizes (`3.14–4.43 MB`), Leica Classic watermark active (`botY=242.5–242.9`), distinct Leica Vibrant (`Y=139.2`) vs Authentic (`Y=107.8`) tone curves, clean optical focal metadata (`14mm`, `23mm`, `46mm`, `60mm`).
27. **Measured Phase 5 Motion Capture & Handheld Anti-Shake Baseline + Audited HAL Binary Semantics:**
    - Verified `MiuiCamera 6.8`'s native Motion Capture toggle (`(231,177)`) already achieves **4× faster shutter on Wide** (`1/25s → 1/100s`, `Y=108.1 → 108.3`, `lap=398.1 → 394.9`) and **2× faster shutter on Telephoto** (`1/20s → 1/40s`, `Y=111.8 → 112.5`) with identical exposure.
    - Audited `odm/lib64/libmialgo_sd.so`, `hw/camera.qcom.so`, `xiaomiSceneDetection.xml`, `motiontuning.xml`, `mialgo_sn_config.json`, `camxoverridesettings.txt`, and `misoverridesettings.txt` to identify verified hardware hand-tremor anti-shake bottlenecks.
28. **Engineered & Deployed Phase 5 Handheld Anti-Shake Calibration (`work-cam68/apply_cam68_antishake_tuning.py`) via `NoMount`:**
    - Preserved **100%** of Wave 1 `v7.10` tuning (Harbo Tele align/sharpen, SuperNight shadow/grain, 8-frame Wide SN, 12MP UltraRAW `0x1387`, SAT fallback `470:430|420:380`, Global front selfie WB) and applied 5 surgical hand-tremor anti-shake improvements in `/data/adb/modules/dada_miuicamera_68/odm/etc/camera/`:
      1. `xiaomiSceneDetection.xml`: enabled gyro-gated HDR/SE ghost rejection (`ghost_L1_gyro_enable=1`, `ghost_{hdr,se}_gyro_thres 0.4→0.25`), calibrated hand-tremor gyro thresholds (`low 0.4→0.22`, `middle 0.8→0.48`, `shake 1.2→0.75`), and zoom-progressive `global_motion` (`0.28/0.42` wide, `0.20/0.32` tele, `frame_in 4→2`).
      2. `mialgo_sn_config.json`: upgraded `LocalAlignArgs.ev0_finest_scale 2→1` across default/Wide/Tele for 1:1 full-resolution EV0 multi-frame alignment (retaining stock `GyroArgs` and Wave 1 grain/sharpen).
      3. `misoverridesettings.txt`: lowered `MISV2previewEISRatioThreshold 10.0→5.0` so Preview Zoom EIS stabilizes handheld framing starting at `5x`.
      4. `camxoverridesettings.txt`: extended `OISPowersavingThreadTime 3000→5000ms` (eliminates OIS park/re-center lag between rapid shots) and `AEExposureAdjustRatio 2→3` for faster handheld portrait shutter.
      5. `motiontuning.xml`: halved `short_loop 4→2` & `device_stable_short_loop 2→1`, tightened Tele/UW `gyro_thres` (`0.7→0.45/0.50`), and lowered indoor `slow_factor` velocity threshold (`24→16`).
    - Rebooted cleanly with `u:object_r:vendor_configs_file:s0` and enforced OLED Saver.

### Next Steps
- Run post-tuning Phase 5 verification (Auto + Motion Capture ON/OFF + `5x` Preview EIS + `OplusCamera` `1080p30/60` reference comparison + confirm 0 crashes/restarts/tombstones).
- Complete Phase 6: prepare patches-only `camera-6.8` branch on `ampereforest/xiaomi-dada-miuicamera-port-fix`, push to GitHub, restore `camera_settings_global.xml` (Pocket mode), clean temporary test media & host mounts, perform final clean cold reboot & OLED Saver verification, and STOP before building `super.img`.


---

## Checkpoint 8 (Actions 29–32) — Phase 5 Benchmark Verified, `camera-6.8` Branch Pushed, Clean Cold Reboot & Module Hold (2026-11-28)

### Actions Completed
29. **Verified Phase 5 Anti-Shake Tuning (Still + Physical LRA Micro-Tremor) & Quantitative `OplusCamera` vs `MiuiCamera 6.8` 60fps Parity:**
    - **`OplusCamera` 1080p60 Regression vs `MiuiCamera 6.8` Parity (Same Scene):**
      - Stock `OplusCamera` `1080p30` (`1920×1080@30.56`, `25.0 Mbps`): `Y=80.7±46.8`, `DR=166.3`, `sat=0.220`, `lapVar=116.0` → **`OplusCamera` `1080p60`** (`59.57 fps`, `22.5 Mbps`): `Y=92.9±39.5` (`+12.2` lifted shadows), `DR=144.0` (`-22.3` washed-out DR), `sat=0.159` (`-28%` hazy desaturation), `lapVar=90.7`.
      - **`MiuiCamera 6.8` `1080p30` SDR** (`21.5 Mbps`, `Y=94.0±35.0`, `DR=116.7`, `sat=0.146`, `noiseMAD=0.61`) vs **`1080p60` SDR** (`26.3 Mbps`, `Y=94.6±35.1`, `DR=117.2`, `sat=0.149`, `noiseMAD=0.61`) — **0.00 `noiseMAD` delta, exact color/DR parity!** Same for `4K30` vs `4K60` SDR (`noiseMAD=1.21` vs `1.21`, `DR=115.9` vs `117.2`).
    - **Phase 5 Handheld Anti-Shake Before vs After (incl. 600ms Physical LRA Micro-Tremor During Exposure):**
      - Still `1x`: `lap 398.1 → 400.6` (`+0.6%`); Still `2.6x`: `lap 333.3 → 336.7` (`+1.0%`).
      - Active LRA Micro-Tremor `1x` (Motion Capture OFF): `1/25s, ISO 1362, lap=404.1` (zero motion smear).
      - Active LRA Micro-Tremor `1x` (Motion Capture ON): `1/100s` (`4×` shutter), `ISO 5450`, `Y=108.4`, **`lap=416.7`** (`+5.5%` over pre-tuning still `394.9`).
      - Active LRA Micro-Tremor `2.6x` (Motion Capture ON): `1/40s` (`2×` shutter), `ISO 7433`, `Y=113.0`, **`lap=310.3`** (`+4.3%` over pre-tuning still `297.4`).
      - `5x` Telephoto (`120mm`, Preview Zoom EIS active at `5x`): `3072×4534`, `3.95 MB`, `GM=1`, `MPF=1`.
      - Portrait `1x` (`AEExposureAdjustRatio=3`): **`1/33s`** (`32%` faster shutter than Photo `1/25s`), `ISO 1352`, `12.1 MB` depth/bokeh JPEG.
      - Zero camera/provider/cameraserver restarts (`PROVIDER=2278`, `CAMSERVER=2787`), zero camera tombstones.
30. **Prepared & Pushed Patches-Only `camera-6.8` Branch to `ampereforest/xiaomi-dada-miuicamera-port-fix`:**
    - Sanitized all scripts & docs (zero APKs, zero `.so`/ELF binaries, zero raw hex dumps, zero test photos/videos, zero keystore secrets/host paths/PII).
    - Committed and pushed `tools/{build_cam68_apk.py,patch_depurple.py,apply_cam68_antishake_tuning.py}`, `patches/{cam68_Dada.smali,cam68_*_antishake.patch}`, and `docs/CAMERA_6_8_PORT_GUIDE.md` on new branch **`camera-6.8`**.
31. **Restored Device Preferences, Cleaned Temporary Media & Unmounted Host Reference Images:**
    - Restored original `camera_settings_global.xml` (Pocket mode restored with proper app UID/SELinux context), removed temporary benchmark captures from `/sdcard/DCIM/Camera/` & `/data/local/tmp/`, and cleanly unmounted all host read-only mounts (`work-cam68/mnt-stock/*`, `work-cam68/mnt-rom`).
32. **Final Clean Cold Reboot, OLED Saver Verification & Strict Module Hold:**
    - Verified final `/data/adb/modules/dada_miuicamera_68/` structure (`MiuiCamera.apk`, `odm/lib64/libmorpho_Depurple.so`, 5 tuned `odm/etc/camera/*` configs) across a clean cold reboot with `NoMount v2.3.1` active, zero camera crashes/tombstones, and OLED Saver enforced (`mWakefulness=Asleep`, `mStayOn=false`, `stay_on_while_plugged_in=0`).
    - **HOLD POINT:** `full-rom-workspace.ext4` and `super.img` strictly untouched; awaiting explicit user approval before promoting to canonical ROM tree or building `super.img`.


---

### Checkpoint 9 (Actions 33–36) — Root-Cause Forensics for Dual Video, 720p24/60 & Essential Moments
- **Action 33 (Baseline Sync, Live Repro & Mode-Bar Scan):**
  - Synced active `NoMount` module (`/data/adb/modules/dada_miuicamera_68/`, Phase 6 baseline) with strict OLED Saver enforced after every device interaction.
  - Captured live Dual Video launch & mode-drawer scan (`work-cam68/repro_t1_t3.txt`, `screens/repro_dv_open.png`, `screens/repro_em_found.png`).
  - Observed `CamX` error on Dual Video teardown (`camxhal3.cpp:2696 configure_streams() Invalid argument(s) for configure_streams()`) and identified `Essential Moment` mode (`0x100`) on the main carousel.
- **Action 34 (Full HAL Capabilities Dump + Smali Forensics Across All 3 Tasks):**
  - Captured complete `dumpsys media.camera` (`work-cam68/dumpsys_cam_caps.txt`) across all physical/logical cameras (`cid=0..5`) on Xiaomi 15 (`dada`, SM8750).
  - **Task 1 (`Dual Video`):** Traced flag inversion caused by `Dada extends Hongkong` (`classes3/com/mi/device/Dada.smali`):
    - `CommonFlagship.F2()Z` (`isSupportDualVideo`) = `!(instance-of Hongkong)` → returned **`false`** on `Dada`.
    - `Common.G2()Z` (`isSupportDualVideo3`) = `instance-of Hongkong` → returned **`true`** on `Dada`.
    - Consequently `Pe/b.O0()Z` (`F2 && !G2`, `DualCamModuleEntry` `0xcc = 204`) returned `false`, while Xiaomi 18 Pro's `DualVideoModuleEntry` (`0xce = 206`) activated instead — opening `cid=5` (SAT, resource cost `99`) + `cid=1` (Front, cost `33`, combined `132 > 100`), applying `j9/k.D4() = 0.9f` (Hongkong crop ratio), and inheriting `Video`'s `4K`/`1080p` quality & `pref_front_portrait_center`.
  - **Task 2 (`720p24fps` & `720p60fps`):** Verified SM8750 `dada` HAL (`cid=0`, `cid=5`, `cid=1`) natively advertises `[24 24]`, `[14 60]`, `[15 60]`, `[60 60]` in `aeAvailableTargetFpsRanges`, `[1280 720 60 0]` in `algoCustomHFRFpsTable (81d00004)`, and `1280x720` in `availableLimitStreamConfigurations`. Located exact APK blockers in `classes/r2/h0.smali` (`q()` sparse-switch & `m()` resolution builder missing `0x518`=`"5,24"` and `0x53c`=`"5,60"`), `classes/com/android/camera/data/data/g.smali` (`isSupportVideoSat`), and `odm/etc/camera/camxoverridesettings.txt` (`vsquality` missing `5@24|5@60`).
  - **Task 3 (`Essential Moments`):** Confirmed `LegendaryModule` (`0x100`) & `T3/c.smali` send `com.xiaomi.sessionparams.legendMode` (`1=M9, 2=M3, 3=M10R`), which does not exist in Xiaomi 15 `OS4.0.0.22.XOCCN` HAL.
- **Action 35 (Live Reproduction of Dual Video 4K60 & Essential Moments Styles):**
  - Reproduced `Video (4K60) -> Swipe Up -> Dual Video -> Record 6s -> Swap` (`work-cam68/repro_dv_vid4k60_log.txt`, `screens/repro_dv_from_vid4k60.png`, `screens/repro_dv_rec.png`, `screens/repro_dv_swap.png`): confirmed continuous per-frame HAL fault `E/miSAT: [CalIfeCropRatio 558] crop_f_t_preview = 0.900000 is error.` under `G2()=true` and `4K` stream inheritance (`2160x3840`) causing resource-cost & `configure_streams()` instability when entering from high-spec Video modes.
  - Reproduced `Essential Moment -> Select style -> tap B&W film` (`screens/repro_em_styles.png`, `screens/repro_em_bw_before.png`, `work-cam68/repro_em_styles_log.txt`): confirmed UI border switches (`"M3"` / `"M10R"` / `"M9"`) and reloads `0x100`, while viewfinder and captures remain completely unstyled because `legendMode` is ignored by HAL.
- **Action 36 (Final Smali Pipeline Verification for Native 3D HaldCLUT, 720p FPS/Bitrate & DualCam `0xcc`):**
  - **Task 1 (`0xcc` parity):** Verified `r2/w.smali`, `r2/h0.smali`, `Ms/e.smali`, `DualCamModuleEntry` (`0xcc`), and `DualVideoModuleEntry` (`0xce`): overriding `F2()Z -> true` and `G2()Z -> false` in `Dada.smali` cleanly switches `dada` to its native `DualCamModuleEntry` (`0xcc`) with `cid=0 + cid=1` (`1920x1080` + `1280x720`), `j9/k.D4() = 1.4f`, and zero `0.900000` `miSAT` errors.
  - **Task 2 (`720p24` / `720p60` pipeline):** Verified `r2/h0.smali` (`0x7f141190` = `"HD 720p, %dfps"` takes `%d` directly!), `r2/i0.smali` (already dynamically handles `24`/`30`/`60` for any quality), `r2/p1$a.b()` (default bounds `size: 0x500..0xbb900`, `fps: 24..120` already allow `0x518` & `0x53c`), `video/C.smali` (`C.n()` reads `video/J.i(cid)` from `pref_camera_hsr_value_key`), `VideoModule.isEisOn()`, and `camxoverridesettings.txt` (`vsquality`).
  - **Task 3 (Native Leica 64³ HaldCLUT + MIVI 3.0 Pipeline):** Verified `MIVILutSaver.testPermission()` ALREADY succeeds on `dada` (`/data/vendor/camera/Test.txt` written via `misys` HAL!) and `l9/C0.J1()` (`Pe/b.u2()=true`) ALREADY sends `MIVIRenderTag` (`mType |= 1`, `filterCandyParams`, `lutNames`) into MIVI 3.0 full-res AISP capture while `EffectController.e0(filterId, 100)` renders the identical 512×512 (64³) HaldCLUT PNG in live OpenGL preview. Verified 3 built-in Leica Looks PNGs in `res/raw/` (leaving `129_LeicaVivid.png` and `130_LeicaNatural.png` untouched):
    - `"M3"` (*B&W Film*) → `Lo3/d;->k4` (`LC_IA`, `lut_l_ia.png`, `0x100fe`): `satRatio=0.000`, `warm=0.0`, true Leica Monopan B&W.
    - `"M10R"` (*CMOS Modern Vintage*) → `Lo3/d;->e4` (`LC_CHR`, `lut_l_chr.png`, `0x100f8`): `satRatio=0.669`, `warm=-0.2`, `shLift=+5.8`, `hiShift=-4.5`.
    - `"M9"` (*CCD Iconic CCD*) → `Lo3/d;->i4` (`LC_BRS`, `lut_l_brs.png`, `0x100fc`): `satRatio=0.936`, `warm=+17.5`, rich warm Kodak CCD color tone.
  - **OLED State:** Verified OFF throughout host-side analysis (`mWakefulness=Asleep`, `mStayOn=false`).


---

### Checkpoint 10 (Actions 37–40) — Patched APK + `vsquality` Deploy, Live Benchmarks (Dual Video, 720p24/60, Essential Moments) & RenderEngine Preview Fix
- **Action 37 (Surgical Patch Integration in `build_cam68_apk.py` & `apply_cam68_antishake_tuning.py`):**
  - **Task 1 (`Dada.smali`):** Added `F2()Z -> true` (`isSupportDualVideo`) and `G2()Z -> false` (`isSupportDualVideo3`) to activate native Xiaomi 15 `DualCamModuleEntry` (`0xcc`) instead of Xiaomi 18 Pro's `0xce`.
  - **Task 2 (`r2/h0.smali`, `data/g.smali`, `camxoverridesettings.txt`):** Added `0x518` (`"5,24"`, `720p24fps`) and `0x53c` (`"5,60"`, `720p60fps`) to `r2/h0.q(IZ)` (reusing localized `pref_video_quality_entry_720p` `"HD 720p, %dfps"`), `r2/h0.m(...)` (with `J(1280, 720, caps)` HAL HFR verification), and `data/g.smali` (`isSupportVideoSat` hash switches `0x18c319` / `0x18c391`); updated `odm/etc/camera/camxoverridesettings.txt` `vsquality=5@24|5@30|5@60|6@30|6@60|8@30|8@60|3001@24` preserving 100% of Wave 1 + Phase 5 tuning.
  - **Task 3 (`LegendaryModule.smali`):** Overrode `updateFilter()`, `onActive()`, and `onPause()` (clearing `EffectController` back to `FILTER_ID_NONE` on exit) to map `"M3"` → `0x100fe` (`lut_l_ia.png`), `"M10R"` → `0x100f8` (`lut_l_chr.png`), `"M9"` → `0x100fc` (`lut_l_brs.png`) and eagerly invoke `MIVILutSaver.saveLutByFilterId(filterId)`.
- **Action 38 (Build, `NoMount` Staging, SELinux Fix & Clean Reboot):**
  - Built 16KB-aligned, V3-signed `MiuiCamera.apk` (`sha256=02794543...`, `199,981,971 B`) and staged `camxoverridesettings.txt` (`sha256=f6e7ab81...`).
  - **Debug Catch & Fix:** Direct `adb push` into `/data/adb/modules/dada_miuicamera_68/` initially placed APK under `system/product/` and labeled pushed files `u:object_r:adb_data_file:s0`, causing `PackageManager` to skip `com.android.camera` on first reboot. Relocated APK to `product/priv-app/MiuiCamera/MiuiCamera.apk`, restored exact SELinux labels (`system_file:s0`, `vendor_configs_file:s0`, `vendor_file:s0`), wiped `dalvik-cache` + `package_cache`, rebooted cleanly, and verified live SHA-256 + `pm path com.android.camera` + OLED OFF.
- **Action 39 (Live Task 1, 2, 3 Verification & Host-Side Benchmarks — `task-1148`):**
  - **Task 1 (`Video 4K60 DOVI -> Swipe Up -> Dual Video`) — PASS:**
    - Opened `Dual video` (`0xcc`) directly from 4K60 Dolby Vision Video with **ZERO crashes**, **ZERO `"Can't connect to the camera"`**, **ZERO `miSAT crop_f_t_preview = 0.900000` errors**, **ZERO `configure_streams()` errors**.
    - Active cameras confirmed via `dumpsys media.camera`: **`Camera ID 1` (Cost 33) + `Camera ID 2` (Cost 33) = combined cost `66 <= 100`** (down from `132 > 100` under `G2=true`), zero conflicting devices.
    - Visual proof (`screens/fix_dv_preview.png`): clean split-screen Rear ceiling + Front (covered/face-down) preview; recorded `dv_clip.mp4`: `1080x1920 @ 30.09fps`, `hevc`, `16.3 Mbps`, `6.56s`, `Y=100.9±27.4`, `lapVar=87.8`, `noiseMAD=0.61`. Clean exit verified.
  - **Task 2 (`720p24fps` & `720p60fps` Cold-Launch Video Flow) — PASS:**
    - Top bar confirmed exposing `24`, `30`, `60` under `720P` (`screens/fix_720p_fps_menu.png`).
    - `vid_720p24.mp4`: **`1280x720 @ 24.02fps`**, `hevc`, `bt709`, `4.3 Mbps`, `5.16s` | `Y=112.2±45.7`, `DR=172.9`, `sat=0.100`, `lapVar=78.3`, `noiseMAD=0.61`.
    - `vid_720p60.mp4`: **`1280x720 @ 60.12fps`**, `hevc`, `bt709`, **`15.1 Mbps`**, `5.30s` | `Y=112.2±46.1`, `DR=174.6`, `sat=0.104`, **`lapVar=108.8`**, **`noiseMAD=0.30`** (cleaner & sharper than `720p30`!).
    - `vid_720p30.mp4` ref: `1280x720 @ 30.04fps`, `hevc`, `bt709`, `4.9 Mbps`, `5.23s` | `Y=112.3±45.7`, `DR=172.6`, `sat=0.098`, `lapVar=79.3`, `noiseMAD=0.43`.
  - **Task 3 (`Essential Moments` Capture PASS; Live Preview Gap Diagnosed):**
    - `MIVILutSaver` wrote all 3 64³ Leica HaldCLUT PNGs to `/data/vendor/camera/` (`lut_l_ia.png`, `lut_l_chr.png`, `lut_l_brs.png`) via `misys` HAL; MIVI 3.0 full-res captures all applied LUTs with Ultra-HDR `GainMap=1` & `MPF=1` intact (`0` EarlyPic, `0` crashes):
      - `M3` (*B&W Film*): `3072x4096`, `RGB=(155.4, 155.4, 155.4)`, **`warm=0.00`, `chroma=0.00`, `p95=0.0`, `sat=0.0000`**, `2.44 MB`, `GainMap=1`, `MPF=1`.
      - `M10R` (*CMOS Modern Vintage*): `3072x4096`, `RGB=(149.7, 148.3, 143.9)`, `warm=+5.73`, `chroma=6.40`, `sat=0.0616`, `2.27 MB`, `GainMap=1`, `MPF=1`.
      - `M9` (*CCD Iconic CCD*): `3072x4096`, `RGB=(167.7, 152.5, 133.8)`, **`warm=+33.95`, `chroma=35.07`, `sat=0.2351`**, `2.44 MB`, `GainMap=1`, `MPF=1`.
    - **Debug Finding (Live Preview):** Viewfinder preview screenshots stayed unstyled (`RGB=(136.9, 133.4, 127.5)` across all 3 styles) because `LegendaryModule` (unlike `CaptureModule`/`PolaroidModule`/`PixelModule`) never registered the OpenGL 3D LUT `FILTER` renderer (`LKu/d;->f`) in `onRenderEngineCreate()` (`mi().Z0(LKu/d;->f)`).
- **Action 40 (Fix Essential Moments Live Viewfinder Preview via `RenderEngine` `LKu/d;->f`):**
  - Added `onRenderEngineCreate()` (`mi().Z0(LKu/d;->f)` + `updateFilter()`) and `onRenderEngineDestroy()` (`mi().g1(LKu/d;->f)`) into `LegendaryModule.smali` via `build_cam68_apk.py`, matching `PolaroidModule.smali` 1:1. Ready for fast `classes.dex`-only rebuild, SELinux-safe redeploy, and live preview + full regression verification.


---

### Checkpoint 11 (Actions 41–44) — Essential Moments Preview Parity Verified, Full Regression & Idle-Power Audit PASSED, `camera-6.8` Pushed, Device Restored & Held
- **Action 41 (Rebuilt `MiuiCamera.apk` with `RenderEngine` `LKu/d;->f`, Verified Essential Moments Live Preview + Capture Parity & Task 4 Full Regression + Idle Audit):**
  - Rebuilt `classes.dex` (`smali a --api 35`), `zipalign -c -P 16 4`, V3 signed (`<release-key>`, `MiuiCamera.apk` `sha256=375b81fb...`), staged into `/data/adb/modules/dada_miuicamera_68/product/priv-app/MiuiCamera/MiuiCamera.apk` with `u:object_r:system_file:s0`, rebooted cleanly (`12s`), verified live SHA-256 & OLED OFF.
  - **Task 3 (`Essential Moments`) — BOTH Live Viewfinder Preview AND Full-Res Capture PASS (`task-1180`, 100% WYSIWYG Parity):**
    - **`B&W Film` (`M3` → `lut_l_ia.png` / `0x100fe`):**
      - Live Preview (`screens/final_em_m3_bw_preview.png`): `RGB=(96.2, 96.2, 96.2)`, **`warm=+0.00`, `chroma=0.00`, `p95=0.0`, `sat=0.0000`**.
      - Full-Res Photo (`3072×4096`, `1.94 MB`): `RGB=(101.8, 101.8, 101.8)`, **`warm=+0.00`, `chroma=0.00`, `p95=0.0`, `sat=0.0000`**, `GainMap=1`, `MPF=1`.
    - **`CMOS Modern Vintage` (`M10R` → `lut_l_chr.png` / `0x100f8`):**
      - Live Preview (`screens/final_em_m10r_cmos_preview.png`): `RGB=(101.6, 99.0, 100.8)`, `warm=+0.81`, `chroma=13.10`, `sat=0.1363`.
      - Full-Res Photo (`3072×4096`, `1.95 MB`): `RGB=(107.5, 104.0, 100.8)`, `warm=+6.68`, `chroma=8.78`, `sat=0.1000`, `GainMap=1`, `MPF=1`.
    - **`CCD Iconic CCD` (`M9` → `lut_l_brs.png` / `0x100fc`):**
      - Live Preview (`screens/final_em_m9_ccd_preview.png`): `RGB=(109.3, 90.7, 86.8)`, **`warm=+22.57`, `chroma=30.05`, `sat=0.2944`**.
      - Full-Res Photo (`3072×4096`, `2.04 MB`): `RGB=(114.2, 96.5, 89.8)`, **`warm=+24.39`, `chroma=28.16`, `sat=0.2759`**, `GainMap=1`, `MPF=1`.
    - Stock `129_LeicaVivid.png`, `130_LeicaNatural.png`, and existing Photo filters 100% untouched; zero filter leakage after leaving `Essential Moment` (`onPause()` resets `EffectController` to `FILTER_ID_NONE`).
  - **Task 4 Full Regression Check — PASS:**
    - Photo `1x` Vibrant (`3072×4096`, `23mm`, `Xiaomi 15`, `GainMap=1`, `MPF=1`, `2.12 MB`), `0.6x` Vibrant (`3072×4080`, `14mm`, `GainMap=1`, `MPF=1`, `2.73 MB`), `2.6x` Vibrant (`3072×4096`, `60mm`, `GainMap=1`, `MPF=1`, `1.68 MB`), `1x` Leica Authentic (`3072×4096`, `GainMap=1`, `MPF=1`, `1.91 MB`), `50MP` Ultra HD (`6144×8192`, `23mm`, `GainMap=1`, `MPF=1`, `5.68 MB`).
    - Video regression: `720p24` (`24.02fps`, `4.3 Mbps`), `720p30` (`30.04fps`, `4.9 Mbps`), `720p60` (`60.12fps`, `15.1 Mbps`, `lapVar=108.8`, `noiseMAD=0.30`), `1080p`, `4K` (`65.5 Mbps`), `8K` (`7680×4320`, `79.2 Mbps`), and `Dual Video` entered directly from `8K` (`cid=1+2`, cost `33+33=66 <= 100`, `0` errors).
    - Cold-start ColorOS Gallery thumbnail tap: opened `com.coloros.gallery3d/com.oppo.gallery3d.app.ViewGallery` cleanly (`screens/final_coloros_gallery_open.png`), `0` crashes, `0` new tombstones.
  - **Task 4 Idle-Power & Background-Loop Audit — PASS:**
    - After force-closing `com.android.camera` + OLED Saver OFF: `ps -ef` shows **ZERO** `com.android.camera` processes, `dumpsys media.camera` shows **`Active Camera Clients: []`**, `top -b -n 1` shows **0.0%** camera CPU / zero leftover loops or background threads, zero new tombstones.
- **Action 42 (Sanitized Patches-Only Sync & Push to GitHub `camera-6.8`):**
  - Updated `tools/build_cam68_apk.py`, `tools/apply_cam68_antishake_tuning.py`, `patches/cam68_Dada.smali`, `patches/cam68_camxoverridesettings_antishake.patch`, and `docs/CAMERA_6_8_PORT_GUIDE.md` in `ampereforest/xiaomi-dada-miuicamera-port-fix` (`camera-6.8`).
  - Audited zero APKs, zero `.so`/ELF binaries, zero photos/videos, zero keystore secrets/host paths/GPS/PII, committed and pushed cleanly to `origin/camera-6.8`.
- **Action 43 (Restore Device Preferences & Clean Temporary Test Media):**
  - Restored original `backup_camera_settings_global.xml` (Pocket mode restored, `u0_a126:u0_a126`, `0660`, `restorecon`) and original `bak_local0.xml` (`camera_settings_simple_mode_local_0.xml`), removed temporary test photos/videos created during Actions 33–41 from `/sdcard/DCIM/Camera/` and `/data/local/tmp/` while preserving all pre-existing user media.
- **Action 44 (Final Clean Cold Reboot, OLED Saver Enforcement & Strict Module Hold):**
  - Executed final clean cold reboot, verified `/data/adb/modules/dada_miuicamera_68/` active (`MiuiCamera.apk` `sha256=375b81fb...`, `libmorpho_Depurple.so` `sha256=95ab405a...`, 5 tuned `odm/etc/camera/*` configs including `vsquality=5@24|5@30|5@60|...`), verified `pm path com.android.camera`, verified **ZERO** background camera processes and **OLED Saver enforced** (`mWakefulness=Asleep`, `mStayOn=false`, `stay_on_while_plugged_in=0`).
  - **HOLD POINT:** `full-rom-workspace.ext4` and `super.img` strictly untouched; awaiting explicit user approval before promoting into canonical ROM tree or building `super.img`.

---

### Checkpoint 12 (Actions 45–48) — Root-Caused Delayed Dual Video Crash (`facealignpreview.so`), Built Global `Shutter Style` + `"Miku"` & Deployed via `NoMount`
- **Action 45 (Cold Photo -> Dual Video Live Repro & Full Tombstone Forensics):**
  - Reproduced cold `Photo (1x) -> Swipe Up -> Dual Video -> +6s & +11s wait` (`task-1218`, `screens/repro_dv_5s_wait.png`, `repro_dv_11s_wait.png`, `repro_dv_cold_photo_log.txt`) on the face-down device (`Camera ID 1` + `Camera ID 2`, combined cost `66 <= 100`, 0 crashes face-down).
  - Audited `/data/tombstones/` (`tombstone_00` `05:32:40`, `tombstone_01` `05:32:48`, `tombstone_26` `01:33:29`, `tombstone_27` `01:34:58`) and discovered why user-held Dual Video crashed after several seconds while face-down testing did not: **all 4 `vendor.qti.camera.provider-service_64` `SIGSEGV` crashes hit the exact same NULL pointer read (`memcpy(dst, 0x0, 0x470)`) at `0xbc64` inside `/odm/lib64/camera/plugins/com.xiaomi.plugin.facealignpreview.so` (`FaceAlignPreviewPlugin::TSConvert2MIFaceFeatures+560`)** triggered as soon as a face enters preview!
  - Disassembled `facealignpreview_orig.so` (`sha256=7dd05f7e...`) and proved a 3-bug chain:
    1. Async init thread (`0xb83c`) publishes `mFaceTracker` (`[x19, #0x4bc0]`) at `0xb86c` *before* `TrueSight::FaceTracker::initialize()` (`0xb8c4`) finishes loading models.
    2. `processRequest()` (`0xa320: cbz x0, 0xa330`) skips `FaceTracker::detect()` when `mFaceTracker == NULL` yet unconditionally calls `TSConvert2MIFaceFeatures()` with empty landmarks (`IVector::data() == NULL`) whenever Android FD reports `faceCount >= 1`.
    3. `TSConvert2MIFaceFeatures()` omits NULL guards before `memcpy` on `getFaceLandmark2D()` (`0xbc64`, `0x470` B) and `getFaceLandmark2DVisable()` (`0xbc84`, `0x238` B), unlike `getForeheadLandmark2D()` (`0xbd38`).
    - When `provider` crashes once (`tombstone_00`), `Camera.onCameraException` silently retries (`retry1`); ~8s later on reconnect, `provider` crashes identically (`tombstone_01`), popping `"Can't connect to the camera, app will be closed in x seconds..."`.
- **Action 46 (Engineered `patch_facealign.py` & Audited Complete `Shutter Style` Smali/Resource Architecture):**
  - Created `work-cam68/patch_facealign.py` fixing all 3 bugs in `com.xiaomi.plugin.facealignpreview.so` (`out/com.xiaomi.plugin.facealignpreview.so`, `sha256=916fa074...`): extended RX `PT_LOAD[1]` & `.plt` by `0x30` within the existing 16KB page (`0x8000..0x10000`), placed BTI-safe `safe_memcpy_or_zero` at `0xd550` (`cbnz x1, memcpy@plt; mov w1, wzr; b memset@plt`) called from `0xbc64` & `0xbc84`, patched `0xa320` to `cbz x0, 0xa340`, and placed BTI-safe `init_and_publish_tracker` (`bl initialize@plt; dmb ish; str x20, [x19, #0x4bc0]`) at `0xd560` called from `0xb8c4` (NOPing `0xb86c`). Verified every patched instruction via `llvm-objdump`.
  - Audited all `Shutter Style` (`0x10a` = `266`) code paths (`u2/u.smali`, `p5/T.smali`, `q5/b.smali`, `j7/{c,e,h}.smali`, `data/v.smali`, `A9/l.smali` Leica Theme override, `A8/h.smali` standard + Video recording start/stop animations, `z4/z.smali:nf()`).
- **Action 47 (Built Global `Shutter Style` + `"Miku"` Style into `MiuiCamera 6.8.002230.0` APK):**
  - Added `patch_global_shutter_miku()` to `work-cam68/build_cam68_apk.py`:
    - Generated 4 crisp RGBA `.webp` assets cloned from `custom_shutter_red*.webp` and recolored to `#86cecb` brightened ~20% (`#a1e8e5` primary luminous Miku teal with 3D concave depth & specular rim): `custom_shutter_miku{,_2,_3,_45}.webp` (`0x7f081123..0x7f081126`) + string `"Miku"` (`0x7f14164a`), visually verified via `screens/preview_red_vs_miku.png`.
    - Unified `pref_legend_shutter_button_type_key` → `pref_shutter_button_type_key` in `data/v.smali` & `j7/c.smali` for global persistence across all modes.
    - Injected config ID `0x10a` (`266` = `Shutter Style`) in `u2/u.smali` (`U(I)` & `X(I)`) so swipe-down exposes `Shutter Style` in every camera mode (including existing cached `pref_top_editor_key_*`).
    - Added `"custom_shutter_miku"` (Java hash `-0xaba50da`) alongside `"custom_shutter_red"` across `j7/e.smali` (`a/b/c/d/e`), `A9/l.smali` (`h()`), and `A8/h.smali` (`a/k/o/A`), routed all shooting modes (Photo, Video, Front Selfie, Portrait, Pro, Dual Video, Essential Moments, etc.) to custom shutter rendering when non-default, and added clean Video recording start/stop transitions (red stop-square while recording, custom shutter restored on stop).
  - Full `apktool b` + `mirror_obfu_res` (57 icons) + `zipalign -P 16 4` + V3 signing (`<release-key>`) succeeded (`out/MiuiCamera.apk`, `200,031,462 B`, `sha256=42a580f8...`); verified all 5 `custom_shutter_miku*` resources via `aapt2 dump resources`.
- **Action 48 (Staged Updated APK + Patched `facealignpreview.so` via `NoMount`, Clean Reboot & Verified):**
  - Deployed `MiuiCamera.apk` (`u:object_r:system_file:s0`) and `com.xiaomi.plugin.facealignpreview.so` (`u:object_r:vendor_file:s0`) into `/data/adb/modules/dada_miuicamera_68/`, wiped `dalvik-cache` & `package_cache`, rebooted cleanly, verified live mounted SHA-256s (`MiuiCamera.apk` `42a580f8...`, `facealignpreview.so` `916fa074...`, `libmorpho_Depurple.so` `95ab405a...`, `camxoverridesettings.txt` `f6e7ab81...`), `PROVIDER_PID=2238`, `CAMSERVER_PID=2870`, and enforced OLED Saver (`mWakefulness=Asleep`, `mStayOn=false`, `stay_on_while_plugged_in=0`).


---

### Checkpoint 13 (Actions 49–52) — Dual Video Benchmark PASSED, Uninterrupted 20-Shot + `720p60` Stress PASSED, Global `Shutter Style` + `"Miku"` Verified & Workspace Cleaned
- **Action 49 (Task 1 Mandatory Dual Video 5s-Wait + 5s-Record Benchmark + `FragmentTopMenu` Global `0x10a` Catch):**
  - Cold-launched `Photo (1x)` → swiped up → tapped `Dual video` → waited **6 full seconds** (`screens/dv_5s_wait_verified.png`): crisp live Rear ceiling preview, zero `"Can't connect to the camera"` error dialog, `Camera ID 1` (Cost 33) + `Camera ID 2` (Cost 33) = combined cost `66 <= 100`.
  - Recorded **5.30s** Dual Video clip (`1080×1920 @ 30.13 fps`, HEVC `16.24 Mbps`, `10.76 MB`, AAC audio; Rear half `Y=108.3±36.4`, `DR=141.1`, `sat=0.112`, `lapVar=46.5`, `noiseMAD=0.53`), verified clean exit back to `Photo (1x)` (`Camera ID 5`, `screens/dv_after_exit.png`), **0** errors in `logcat`, **0** provider/cameraserver restarts (`2238`/`2870`), **0** new tombstones (`32`).
  - During initial Video swipe-down inspection, caught that `FragmentTopMenu` (`classes/p5/T.smali:2323`) runs a `ModeUI.l()` `removeIf` filter that stripped `0x10a` from non-Essential Moments modes. Added `addGlobalShutterIfMissing(Ljava/util/List;)V` at `:cond_c4`, `:cond_da`, and `:cond_f0` in `classes/p5/T.smali` via `build_cam68_apk.py`, fast-rebuilt `classes.dex` (`MiuiCamera.apk` `sha256=a4d04f8e...`, 16KB-aligned, V3-signed), deployed via `NoMount` (`u:object_r:system_file:s0`), and rebooted cleanly (`PROVIDER=2286`, `CAMSERVER=2858`, OLED OFF).
- **Action 50 (Task 2 Mandatory Uninterrupted 20-Shot + `720p60fps` Camera-Service Consistency & Post-Processing Stress Benchmark):**
  - Executed all 5 steps in a **single uninterrupted `com.android.camera` process (`PID 21572 → 21572`)** with **0** restarts, **0** `"Can't connect to the camera"`, **0** freezes, **0** `CameraService`/provider restarts (`PROVIDER=2286 → 2286`, `CAMSERVER=2858 → 2858`), **0** new tombstones (`32 → 32`), and **0/20** `EarlyPic` drops:
    1. **Step 1 (`1x 23mm` Photo, Leica Vibrant):** 5/5 `3072×4096`, `2.22 MB`, `ISO=110`, `1/50s`, `Y=131.4±0.07`, `sat=0.092`, `GM=1`, `MPF=1`, `model='Xiaomi 15'`.
    2. **Step 2 (`2.6x 60mm` Telephoto, Leica Authentic):** 5/5 `3072×4096`, `4.00–4.03 MB`, `ISO=1521`, `1/33s`, `Y=145.3±0.07`, `sat=0.062`, `GM=1`, `MPF=1`, `model='Xiaomi 15'`.
    3. **Step 3 (Leica Vibrant → Video `720p60fps`):** `1280×720 @ 60.12 fps`, HEVC `bt709`, `15.19 Mbps`, `5.36s` (`10.19 MB`), AAC audio | `t=1.0/2.5/4.0s`: `Y=112.9/112.9/112.9`, `DR=216.0/216.4/216.3`, `sat=0.103/0.104/0.103`, `lapVar=49.2/51.4/50.7`, `noiseMAD=0.37/0.37/0.37` (zero frame degradation).
    4. **Step 4 (`0.6x 14mm` Photo, Leica Vibrant):** 5/5 `3072×4080`, `3.15 MB`, `ISO=675`, `1/33s`, `Y=125.6±0.04`, `sat=0.109`, `GM=1`, `MPF=1`, `model='Xiaomi 15'`.
    5. **Step 5 (Leica Watermark ON, `0.6x 14mm`):** 5/5 `3072×4536` (full Leica Classic frame), `3.25–3.26 MB`, `botY=237.7`, `Y=117.1±0.05`, `GM=1`, `MPF=1`, `model='Xiaomi 15'`.
- **Action 51 (Task 3 Live Global `Shutter Style` + `"Miku"` Verification Across All Modes):**
  - Visually verified all 10 live screenshots (`PROVIDER=2286 → 2286`, `CAMSERVER=2858 → 2858`, `TOMBSTONES=32 → 32`):
    - **Photo:** swipe-down shows `Shutter style` (`screens/t3_photo_swipedown_shutter_style.png`); picker renders `"Miku"` beside `"Red"` with luminous `#a1e8e5` 3D icon & `"Miku"` label (`screens/t3_picker_miku_selected.png`); Photo shutter actively renders `"Miku"` (`screens/t3_photo_miku_shutter.png`).
    - **Video (`720p60`):** idle shutter renders `"Miku"` (`screens/t3_video_miku_shutter.png`), swipe-down shows `Shutter style` active (`screens/t3_video_swipedown_shutter_style.png`), active recording transitions cleanly to red stop-square (`screens/t3_video_miku_recording.png`), and stopping cleanly restores `"Miku"` (`screens/t3_video_miku_after_stop.png`).
    - **Front Selfie:** light-mode selfie shutter renders `"Miku"` (`screens/t3_front_miku_shutter.png`) and swipe-down shows `Shutter style` (`screens/t3_front_swipedown_shutter_style.png`).
    - **Portrait & Pro:** both render `"Miku"` globally (`screens/t3_portrait_miku_shutter.png`, `screens/t3_pro_miku_shutter.png`).
- **Action 52 (Task 4 Workspace Cleanup, Device Test Media Purge & Original User Settings Restore):**
  - Purged unused temporary benchmark captures, reference dex/smali dumps, intermediate unsigned/aligned APKs, scratch XMLs/logs, and 86 old screenshots inside `work-cam68/` (reclaiming **+2.0 GB** on `Local Disk`, `71 GB → 73 GB` free, preserving all protected directories, `.md` reports, final build/patch scripts, and 14 final verification screenshots).
  - Removed temporary Nov 29 `06:34–06:50` test captures from `/sdcard/DCIM/Camera/` (preserving all user media) and purged `/data/local/tmp/`, restored user's original `camera_settings_global.xml` with exact `u0_a126:u0_a126` ownership & `u:object_r:privapp_data_file:s0:c512,c768` SELinux context, and enforced OLED Saver.
