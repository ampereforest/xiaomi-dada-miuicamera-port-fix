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

## Phase 6.9
`build_phase69.py` adds these changes to the APK made by `build_phase68.py`:

- **LEITZPHONE theme**: switch in Settings > General, below "Shutter sound effect". Takes effect without a restart of the phone. All entries of the swipe menus and of the settings are present with the theme on and off.
- **Shutter style**: in the swipe-down menu of every mode and in both themes, with a fifth style, **Miku**. The style is drawn in all normal photo and video modes; stock drew it in two modes only. Panorama, dual video, clone and short film keep their own button.
- **Beautify** is offered in Photo and Video in the normal theme too.
- **Live cinematography**: the clip is recorded from the preview stream. The stabilised stream of this driver has twice the expected size, and the encoder kept only its upper left part. These clips therefore have no electronic stabilisation.
- **Pro zoom buttons**: the zoom glides. The lens is changed where both lenses show the same view; the last picture stays until the exposure of the new lens has settled. Pinch and dial are unchanged.

New classes are in `src/com/android/camera/util/` (`DadaLeitzTheme`, `DadaMenu`, `DadaShutter`, `DadaZoom`). They are placed in `classes8.dex`, because the first dex files are at the limit of 65,536 references.

The four `odm/etc/thermal-*camera.conf` files must be the unchanged stock files of the phone. They are not part of this repository.

## Phase 7.0: themed icon
`monet_icon/add_monet_icon.py` gives the camera an adaptive icon with a themed (monochrome) layer, so that its icon follows the wallpaper's colours. `monet_icon/ic_camera.xml` is the drawing: the lens has the size of the camera icon in Honor's dock and keeps the two reflections of the original icon, one at the top and one at the bottom. Without themed icons the original picture is shown.

```bash
python3 monet_icon/add_monet_icon.py IN.apk OUT_UNSIGNED.apk AAPT2 ANDROID_JAR WORK_DIR
```

Only `resources.arsc` changes and one XML file is added. Align and sign the result afterwards.
