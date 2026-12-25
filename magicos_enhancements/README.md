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

## Phase 7.1: slow motion, time-lapse, modes without a download
`build_phase71.py` adds these changes:

- **Time-lapse**: files play from the first to the last frame. MagicOS writes the length in front of each HEVC unit itself, the encoder did it a second time. The ring around the shutter fills once per second of finished video at every speed, also in the power-saving view. A second tap stops and saves.
- **960 fps**: the interpolation library inside the APK is used. The other one needs system libraries that this phone has in no ROM.
- **Panorama, Long exposure and Sticker avatars** are part of the ROM. Their three packages lie as `libsplit_*.so` next to the app and are prepared at the first start without a network. The package files are the vendor's and are not in this repository.

`phase71/native/hardware_maker.c` concerns three vendor libraries (`libmorpho_sensor_fusion.so`, `libmorpho_panorama_gp3.so`, `libvideo_extra_interpolator.so`). They run only on a Xiaomi phone and read `ro.product.manufacturer` to find out. MagicOS says HONOR there, although the phone is a Xiaomi 15. The small library gives these three the maker from the vendor partition (`ro.product.vendor.manufacturer`). The vendor libraries are unchanged, and no system property is changed.

| Mode | Result on MagicOS 11 (ffprobe) |
|---|---|
| 720p / 1080p at 120 fps | 120 fps, frame gaps 8.1–9.2 ms |
| 720p / 1080p at 240 fps | 240 fps, frame gaps 4.0–4.3 ms |
| 720p / 1080p at 960 fps | 300 frames at 30 fps, 10 s |
| Time-lapse 4x to 1800x (13 speeds) | 2160p HEVC, 30 fps, no missing frames |

## Phase 7.2: Portrait, Video Leica, Fastshot, theme, smooth zoom
`build_phase72.py` adds these changes. The Java sources of the new classes are in `phase72/src`.

- **No more freeze after a lens change in Portrait.** The camera driver fixes the pair of lenses for depth when the session is made: main + ultra wide below 2.6x, main + telephoto from there on. The port asked the running session for the other pair, and the driver stopped for good. Crossing that border now starts a new session (`DadaPortrait`).
- **1x button**: goes to the main camera. Each further tap changes between 23, 28 and 35 mm. 28 mm is a crop of 23 mm, because the driver has no blur settings for it.
- **Master lenses in the viewfinder** (`DadaLensRenderer`): the driver draws the look of the lens into the photo, but its viewfinder engine ignores the lens. The app now draws it: darker corners for Noctilux, soft picture and lifted bright tones for Thambar. The numbers come from photos that carry their untouched source. Summicron and Anamorphic only differ in the blur itself.

Known limit: viewfinder and photo use two different depth engines of the driver. The viewfinder separates subject and background with a neural network, the photo compares two lenses. With a subject about 20 cm away the photo left parts of the background sharp that the viewfinder showed blurred. At normal distance the photo separates both cleanly.

### Leica Authentic and Vibrant in Video
The button of Photo is now in Video too, left of the resolution (`DadaVideoStyle`). It is the app's own style element, added to mode 162.

- **Vibrant** is the look Video already had. **Authentic** is colour table 180 of the camera driver, so viewfinder and recording get it from the same place. The table holds the step from Vibrant to Authentic, measured on photo pairs of this phone.
- Works in 720p, 1080p and 4K at 30 and 60 fps. In 8K the app records 1080p with a table, as it does with every film.
- With Authentic, the 12 films use tables 181 to 192: the film applied on top of Authentic. Changing the resolution puts the film back to Standard, as in the original app.

This part needs changes outside the APK; without them the button does not appear:

1. `phase72/video_leica/patch_videofilter.py IN.so OUT.so` for `/odm/lib64/camera/components/com.mi.node.videofilter.so` and `/odm/lib64/camera/plugins/com.xiaomi.plugin.videofilter.so`. The driver then reads table numbers it does not know from `/odm/etc/camera/videofilter/<number>.png`.
2. The tables in that folder: `180.png` is here. 181 to 192 are made from the vendor's film tables (order: 129, 130, 131, 132, 134, 169 to 175) and are not in this repository.
3. The property `debug.dada.video_leica_table=180` in a `build.prop` of the ROM.

### Fastshot
Fastshot closed at once, because the port has no lens data for this phone. The focal lengths (28, 35, 50 and 75 mm) and the values for the sharp range now come from the phone's own camera app. Focus distances from 0.2 to 35 m, exposure, motion capture, panning and quick presets work.

### LEITZPHONE theme on by default
A new installation starts with the theme. A stored choice stays as it is. The first page of the introduction is left out, since it explains a ring around the lenses that this phone does not have.

### Smooth lens changes in Video
A tap on 0.6x, 1x, 2x, 2.6x or 5x while recording jumped, most of all with something near in front of the phone. Three causes:

- **Too fast.** The app gave the driver a target zoom, and the driver ran there in 5 or 6 equal steps. In Video the driver now follows the app, which speeds up and slows down softly over 250 to 350 ms (`DadaVideoZoom`).
- **Short step back when leaving 2x and 5x.** The driver waits five frames there for another sensor mode. The zoom now starts with a tiny step, so that this wait does not show.
- **The picture jumped sideways at the lens change.** The driver shifts one lens to match the other. With near things it used a wrong shift, and it built it up within one frame. `phase72/video_zoom/patch_misat.py` corrects this in two files of `/odm`.

Largest sideways step from one frame to the next, measured on recordings (1080p, 30 fps, board at 25 cm):

| Change | Before | Now |
| --- | --- | --- |
| 0.6x to 1x | 4.9 % | 1.3 % |
| 2x to 2.6x | 9.9 % | 3.6 % |
| 5x to 2x | 15.7 % | 6.6 % |
| 1x to 0.6x | 10.3 % | 2.4 % |

What remains is a pan spread over the whole zoom. The lenses sit side by side, so with near things the background still moves a little against the foreground.

### Camera UI color: white and gray, also with the LEITZPHONE theme
- The colour bar has one more group at its end: white, light gray, medium gray and dark gray (`DadaUiColor`).
- `Camera settings > General > Camera UI color` stays visible with the LEITZPHONE theme on.
- The theme keeps its own colours until somebody picks one. After that the active mode, the active lens, the mark on the lens wheel and the names of active switches use it. Layout, buttons and fonts of the theme stay as they are.

### Shutter sounds: heard on real photos, and quieter
- All eight sounds played in the settings but not when taking a photo. Leica's camera mutes the shutter while Live Photo is on, and Live Photo is on by default. The shutter now plays there too. A motion clip may therefore contain the click.
- Silent and Vibrate mode still mute it.
- Every sound of the eight sets has 70 % of its former amplitude (-3.1 dB).
- `Mechanical` follows a slow shutter (0.4 s and longer, for example in Pro mode): opening click, motor for as long as the exposure lasts, closing click.

Measured on the phone with Android's audio statistics (`dumpsys media.metrics`):

| Press | Before | Now |
| --- | --- | --- |
| Any of the 8 sounds, Photo mode, Live Photo on | no track started | 1 track, volume 0.70 |
| `Mechanical`, Pro mode, 1 s | not measured | click, motor from 0.4 s to 1.5 s, click |
| `Mechanical`, Pro mode, 2 s | not measured | click, motor from 0.4 s to 2.5 s, click |
| Silent or Vibrate mode | not measured | no track started |

## Phase 7.4: frames in Video, Leica Authentic like in Photo, Portrait blur like in the viewfinder
`build_phase74.py` adds these changes. The Java source of the new class is in `phase74/src`.

### Frames (watermarks) in Video
Swipe down in Video > **Frame**. The page, its previews and the editor are the app's own. The styles are those of Photo, with other text: lens, resolution, frame rate and time (`23mm 1080P 30fps`, `23mm 4K 60fps`) instead of aperture, shutter speed and ISO. Photo's own styles are not changed.

- The app expects the camera driver to draw the frame. The driver of this phone ignores that request, so `DadaVideoFrame` draws it between camera and encoder: `ImageReader` > OpenGL > encoder. Without a frame the camera writes to the encoder directly, as before.
- Styles with a border make the video larger by that border. The camera picture is never scaled.
- Blurred backgrounds are made from the first picture of the video and stay still.
- 720p, 1080p and 4K up to 60 fps. HDR, Log and Dolby Vision record without a frame, because it is drawn with 8 bits.
- Measured: 33 styles at 1080p30 and 8 at 4K60 (up to 4160x2924), no lost picture. Colours with and without a frame differ by at most 1 of 255 levels.

Two details that matter if you change this class: the reader must have the usage `VIDEO_ENCODE` only (with `GPU_SAMPLED_IMAGE` pictures got lost when a recording stopped), and pictures must not be handed on with `ImageWriter`, which takes the buffer away from the camera.

### Leica Authentic in Video
The first table was measured on saved photos, which show only about half of the step that Photo's viewfinder shows. The new one is measured on the viewfinder and is one brightness curve that acts on all three colours alike. The step from Vibrant to Authentic is now 6 to 12 levels darker (Photo: 5 to 11) with the same hue. Copy `phase74/video_leica/180.png` to `/odm/etc/camera/videofilter/`. Tables 181 to 192 contain the vendor's films and are not in this repository.

### Portrait: the photo has the blur of the viewfinder
Viewfinder and photo use two different engines of the driver, and the photo was much sharper in the background. `native_hooks/dada_bokeh.cpp` renders the photo with the engine of the viewfinder at full size. The HDR gain map gets the same blur, so bright areas fit the picture.

- **Strength**: a full-size photo needs another zoom value than the small viewfinder for the same look, and which one depends on the scene. The start value comes from a measured table. Then the engine also renders the photo at the size of the viewfinder, and the value moves until both agree.
- **Waiting for the depth**: the engine computes the depth on its own thread and fades it in. The photo is rendered until it does not change for 300 ms; a fixed number of frames was too short on a fast phone and left the background too sharp.
- **Master lenses with a near subject**: the driver then skips its whole step, so Noctilux lost its dark corners and Thambar its softness. It checks the distance only while the focus point is within 10 pixels of the centre; the point it gets is now 12 pixels (0.3 %) beside it.
- Measured from f/0.95 to f/16 at 1x: photo and viewfinder differ by 0.7 to 0.9 of 255 levels in the blurred parts. A photo takes about 1 s for this step.
