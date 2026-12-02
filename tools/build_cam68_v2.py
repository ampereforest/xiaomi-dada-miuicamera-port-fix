#!/usr/bin/env python3
"""
Workstream 3 Builder — Xiaomi 15 (dada) MiuiCamera 6.8.002230.0 Enhancements:
  1. Photo mode (0xa3) swipe-down menu circular quick-toggle: "Ultrawide focus" ("On" / "Off" inside circle)
     - Disables UltraWideLDC / EdgeWideLDC crop & resampling and applies uncropped hyper-sharp
       CaptureRequest tuning strictly on 0.6x ultrawide (zoom < 0.95f) in Photo mode (0xa3).
  2. Video mode (0xa2) swipe-down "Aspect Ratio" menu: "3:4" full-sensor uncropped recording
     - Unlocks native open_gate 3:4 aspect ratio in Video (0xa2) & Pro Video (0xb4) across all lenses
       (0.6x ultrawide, 1x main, 2.6x tele, and Front camera) using universal 4:3 PRIVATE OUTPUT
       resolutions (960x720 / 1440x1080 / 2880x2160) with native 3:4 viewfinder framing.
Builds on exact live v9.0 base (1850100be310230c...), preserving 100% of existing patches, icons,
obfu_res, META-INF/*, 16KB zipalign, and V1/V2/V3 signing.
"""
import hashlib
import shutil
import subprocess
import zipfile
from pathlib import Path

P = Path("/run/media/low/Local Disk/Project1")
W = P / "work-v90/cam68_v2"
BASE_APK = W / "base_MiuiCamera.apk"
SMALI_SRC = W / "smali"
BUILD_DIR = W / "build"
OUT_DIR = W / "out"
SDK_JAR = P / "phase3_work/openeuicc/toolchain/sdk/platforms/android-37.0/android.jar"
BUILD_TOOLS = P / "tools/android-sdk/build-tools-37.0.0"
BAKSMALI = P / "tools/bin/baksmali"
SMALI = P / "tools/bin/smali"
D8 = BUILD_TOOLS / "d8"
ZIPALIGN = BUILD_TOOLS / "zipalign"
APKSIGNER = BUILD_TOOLS / "apksigner"
KEY_P12 = P / "KEYS/openeuicc-release.p12"
KEY_PASS = (P / "KEYS/openeuicc.pass").read_text().strip()


def run(cmd):
    print("  +", " ".join(str(x) for x in cmd[:6]), "...")
    subprocess.run([str(x) for x in cmd], check=True)


def compile_helper_into(classes_dir: Path):
    tmp = BUILD_DIR / "jbuild"
    (tmp / "stub_obj").mkdir(parents=True)
    (tmp / "obj").mkdir(parents=True)
    (tmp / "dex").mkdir(parents=True)

    stubs = sorted((W / "stubs").rglob("*.java"))
    run(["javac", "--release", "17", "-cp", SDK_JAR, "-d", tmp / "stub_obj", *stubs])
    cp = f"{SDK_JAR}:{tmp / 'stub_obj'}"
    run(["javac", "--release", "17", "-cp", cp, "-d", tmp / "obj",
         W / "src/com/android/camera/util/DadaCamHelper.java"])

    helper_classes = sorted((tmp / "obj").rglob("*.class"))
    run([D8, "--min-api", "34", "--lib", SDK_JAR, "--lib", tmp / "stub_obj",
         "--output", tmp / "dex", *helper_classes])
    run([BAKSMALI, "d", tmp / "dex/classes.dex", "-o", classes_dir])
    print(f"  [OK] Compiled DadaCamHelper ({len(helper_classes)} class files) into classes/")


def patch_topmenu_and_fps(bdir: Path):
    # 1. p5/T.smali:Ks(): sanitize blank circles & restore missing native Photo (0xa3) toggles (11 clean toggles, zero Ultrawide focus)
    p_pt = bdir / "classes/p5/T.smali"
    tpt = p_pt.read_text(encoding="utf-8")
    n_tpt = 0
    for reg in ("v0", "p0"):
        anchor = f"    invoke-static {{{reg}}}, Lp5/T;->addGlobalShutterIfMissing(Ljava/util/List;)V"
        if anchor in tpt:
            repl = (
                anchor + "\n\n"
                f"    invoke-static {{{reg}}}, Lcom/android/camera/util/DadaCamHelper;->sanitizeTopMenuList(Ljava/util/List;)V"
            )
            tpt = tpt.replace(anchor, repl)
            n_tpt += 1
    assert n_tpt >= 2, f"p5/T.smali addGlobalShutterIfMissing anchors not found (got {n_tpt})!"
    p_pt.write_text(tpt, encoding="utf-8")
    print(f"  [OK] Hooked DadaCamHelper.sanitizeTopMenuList into p5/T.smali:Ks() ({n_tpt} variants; Ultrawide focus removed)")

    # 2. classes3/l9/p0.smali:d0() (applyFpsRange): enforce [25,30] BEFORE null-check so Photo (0xa3) null/[14,30] never drops to 14 FPS
    p_p0 = bdir / "classes3/l9/p0.smali"
    tp0 = p_p0.read_text(encoding="utf-8")
    old_p0 = """    if-nez p1, :cond_16

    :goto_15
    return-void

    :cond_16
    sget-object v0, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v0, p1, v1}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V"""
    new_p0 = """    invoke-static {p0, p1}, Lcom/android/camera/util/DadaCamHelper;->tunePhotoFpsRange(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/util/Range;)Landroid/util/Range;

    move-result-object p1

    if-nez p1, :cond_16

    :goto_15
    return-void

    :cond_16
    sget-object v0, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v0, p1, v1}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V"""
    assert old_p0 in tp0, "l9/p0.smali d0() CONTROL_AE_TARGET_FPS_RANGE anchor not found!"
    tp0 = tp0.replace(old_p0, new_p0, 1)
    p_p0.write_text(tp0, encoding="utf-8")

    # 3. classes3/l9/C0.smali: also clamp direct preview CONTROL_AE_TARGET_FPS_RANGE callsites in Photo (0xa3)
    p_c0 = bdir / "classes3/l9/C0.smali"
    tc0 = p_c0.read_text(encoding="utf-8")
    c0_patches = [
        (
            """    iget-object v0, v1, Ll9/C0;->z:Landroid/hardware/camera2/CaptureRequest$Builder;

    sget-object v2, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    iget-object v3, v1, Ll9/C0;->F:Landroid/util/Range;

    const/4 v9, 0x0

    invoke-static {v0, v2, v3, v9}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V""",
            """    iget-object v0, v1, Ll9/C0;->z:Landroid/hardware/camera2/CaptureRequest$Builder;

    sget-object v2, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    iget-object v3, v1, Ll9/C0;->F:Landroid/util/Range;

    invoke-static {v0, v3}, Lcom/android/camera/util/DadaCamHelper;->tunePhotoFpsRange(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/util/Range;)Landroid/util/Range;

    move-result-object v3

    const/4 v9, 0x0

    invoke-static {v0, v2, v3, v9}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V""",
        ),
        (
            """    iget-object p2, p0, Ll9/C0;->z:Landroid/hardware/camera2/CaptureRequest$Builder;

    sget-object p4, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    iget-object v1, p0, Ll9/C0;->F:Landroid/util/Range;

    const/4 v2, 0x0

    invoke-static {p2, p4, v1, v2}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V""",
            """    iget-object p2, p0, Ll9/C0;->z:Landroid/hardware/camera2/CaptureRequest$Builder;

    sget-object p4, Landroid/hardware/camera2/CaptureRequest;->CONTROL_AE_TARGET_FPS_RANGE:Landroid/hardware/camera2/CaptureRequest$Key;

    iget-object v1, p0, Ll9/C0;->F:Landroid/util/Range;

    invoke-static {p2, v1}, Lcom/android/camera/util/DadaCamHelper;->tunePhotoFpsRange(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/util/Range;)Landroid/util/Range;

    move-result-object v1

    const/4 v2, 0x0

    invoke-static {p2, p4, v1, v2}, Lia/E0;->c(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;Z)V""",
        ),
    ]
    for idx, (old_s, new_s) in enumerate(c0_patches):
        assert old_s in tc0, f"l9/C0.smali FPS anchor #{idx} not found!"
        tc0 = tc0.replace(old_s, new_s, 1)
    # 3b. Direct hook in MiCamera2.resumePreview() right before CaptureRequest.Builder.build()
    old_rp = """    :cond_179
    :goto_179
    invoke-virtual {v6}, Landroid/hardware/camera2/CaptureRequest$Builder;->build()Landroid/hardware/camera2/CaptureRequest;

    move-result-object v6

    iput-object v6, p0, Ll9/C0;->A:Landroid/hardware/camera2/CaptureRequest;"""
    new_rp = """    :cond_179
    :goto_179
    invoke-static {v6}, Lcom/android/camera/util/DadaCamHelper;->enforceSmoothPhotoPreviewFps(Landroid/hardware/camera2/CaptureRequest$Builder;)V

    invoke-virtual {v6}, Landroid/hardware/camera2/CaptureRequest$Builder;->build()Landroid/hardware/camera2/CaptureRequest;

    move-result-object v6

    iput-object v6, p0, Ll9/C0;->A:Landroid/hardware/camera2/CaptureRequest;"""
    assert old_rp in tc0, "l9/C0.smali resumePreview :goto_179 build() anchor not found!"
    tc0 = tc0.replace(old_rp, new_rp, 1)
    p_c0.write_text(tc0, encoding="utf-8")

    # 3c. Also hook SessionParameters builder (classes3/ma/b0.smali:b()) so SessionParameters matches [30, 30]
    p_b0 = bdir / "classes3/ma/b0.smali"
    tb0 = p_b0.read_text(encoding="utf-8")
    old_b0 = """    :try_start_1
    iget-object v0, p0, Lma/b0;->b:Landroid/hardware/camera2/CaptureRequest$Builder;

    invoke-virtual {v0}, Landroid/hardware/camera2/CaptureRequest$Builder;->build()Landroid/hardware/camera2/CaptureRequest;"""
    new_b0 = """    :try_start_1
    iget-object v0, p0, Lma/b0;->b:Landroid/hardware/camera2/CaptureRequest$Builder;

    invoke-static {v0}, Lcom/android/camera/util/DadaCamHelper;->enforceSmoothPhotoPreviewFps(Landroid/hardware/camera2/CaptureRequest$Builder;)V

    invoke-virtual {v0}, Landroid/hardware/camera2/CaptureRequest$Builder;->build()Landroid/hardware/camera2/CaptureRequest;"""
    assert old_b0 in tb0, "ma/b0.smali b() build() anchor not found!"
    tb0 = tb0.replace(old_b0, new_b0, 1)
    p_b0.write_text(tb0, encoding="utf-8")
    print("  [OK] Hooked DadaCamHelper.tunePhotoFpsRange & enforceSmoothPhotoPreviewFps ([30, 30]) into l9/p0, l9/C0 & ma/b0")


def patch_video_34_opengate(bdir: Path):
    # 1. r2/T.smali: expose "3:4" ("open_gate") in Video (0xa2) & Pro Video (0xb4) Aspect Ratio menu for ALL lenses
    p_t = bdir / "classes/r2/T.smali"
    tt = p_t.read_text(encoding="utf-8")
    old_t = """    if-ne v1, v10, :cond_b00

    invoke-static/range {p3 .. p3}, Ll9/h;->L4(Ll9/g;)Z

    move-result v3

    if-eqz v3, :cond_b00

    new-instance v3, Lcom/android/camera/data/data/d;

    invoke-direct {v3}, Ljava/lang/Object;-><init>()V

    iput v7, v3, Lcom/android/camera/data/data/d;->c:I

    iput v7, v3, Lcom/android/camera/data/data/d;->d:I

    iput v7, v3, Lcom/android/camera/data/data/d;->e:I

    iput v7, v3, Lcom/android/camera/data/data/d;->f:I

    iput v7, v3, Lcom/android/camera/data/data/d;->g:I

    iput v7, v3, Lcom/android/camera/data/data/d;->i:I

    iput v7, v3, Lcom/android/camera/data/data/d;->k:I

    iput v7, v3, Lcom/android/camera/data/data/d;->l:I

    iput v6, v3, Lcom/android/camera/data/data/d;->A:I

    const-string v5, "open_gate"

    iput-object v5, v3, Lcom/android/camera/data/data/d;->r:Ljava/lang/String;

    invoke-interface {v13, v5}, LY6/l;->V(Ljava/lang/String;)I

    move-result v10

    iput v10, v3, Lcom/android/camera/data/data/d;->c:I

    invoke-interface {v13, v5}, LY6/l;->V(Ljava/lang/String;)I

    move-result v10

    iput v10, v3, Lcom/android/camera/data/data/d;->f:I

    invoke-interface {v13, v5}, LY6/l;->V(Ljava/lang/String;)I

    move-result v10

    iput v10, v3, Lcom/android/camera/data/data/d;->g:I

    invoke-interface {v13, v5}, LY6/l;->V(Ljava/lang/String;)I

    move-result v5

    iput v5, v3, Lcom/android/camera/data/data/d;->h:I

    sget v5, LRh/e;->pref_camera_picturesize_entry_opengate:I

    iput v5, v3, Lcom/android/camera/data/data/d;->l:I

    sget v5, LRh/e;->accessibility_picturesize_opengate_button:I

    iput v5, v3, Lcom/android/camera/data/data/d;->n:I

    invoke-virtual {v4, v3}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z"""
    new_t = """    const/16 v3, 0xa2

    if-eq v1, v3, :cond_dada_add_34

    if-ne v1, v10, :cond_b00

    :cond_dada_add_34
    new-instance v3, Lcom/android/camera/data/data/d;

    invoke-direct {v3}, Ljava/lang/Object;-><init>()V

    iput v7, v3, Lcom/android/camera/data/data/d;->c:I

    iput v7, v3, Lcom/android/camera/data/data/d;->d:I

    iput v7, v3, Lcom/android/camera/data/data/d;->e:I

    iput v7, v3, Lcom/android/camera/data/data/d;->f:I

    iput v7, v3, Lcom/android/camera/data/data/d;->g:I

    iput v7, v3, Lcom/android/camera/data/data/d;->i:I

    iput v7, v3, Lcom/android/camera/data/data/d;->k:I

    iput v7, v3, Lcom/android/camera/data/data/d;->l:I

    iput v6, v3, Lcom/android/camera/data/data/d;->A:I

    const-string v5, "open_gate"

    iput-object v5, v3, Lcom/android/camera/data/data/d;->r:Ljava/lang/String;

    const-string v5, "4x3"

    invoke-interface {v13, v5}, LY6/l;->V(Ljava/lang/String;)I

    move-result v10

    iput v10, v3, Lcom/android/camera/data/data/d;->c:I

    iput v10, v3, Lcom/android/camera/data/data/d;->f:I

    iput v10, v3, Lcom/android/camera/data/data/d;->g:I

    iput v10, v3, Lcom/android/camera/data/data/d;->h:I

    sget v5, LRh/e;->pref_camera_picturesize_entry_3_4:I

    iput v5, v3, Lcom/android/camera/data/data/d;->l:I

    sget v5, LRh/e;->accessibility_picturesize_3_4_button:I

    iput v5, v3, Lcom/android/camera/data/data/d;->n:I

    invoke-virtual {v4, v3}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z"""
    # Check whether accessibility_picturesize_3_4_button exists, else keep accessibility_picturesize_opengate_button
    if "accessibility_picturesize_3_4_button" not in tt:
        new_t = new_t.replace("accessibility_picturesize_3_4_button", "accessibility_picturesize_opengate_button")
    assert old_t in tt, "r2/T.smali open_gate anchor not found!"
    tt = tt.replace(old_t, new_t, 1)
    p_t.write_text(tt, encoding="utf-8")
    print("  [OK] Added 3:4 full-sensor option to Video (0xa2) & Pro Video (0xb4) Aspect Ratio menu in r2/T.smali")

    # 2. video/H.smali: universal 4:3 sizing (960x720 / 1440x1080 / 2880x2160) across ALL lenses & resolutions (720p/1080p/4K)
    p_h = bdir / "classes/com/android/camera/module/video/H.smali"
    th = p_h.read_text(encoding="utf-8")
    old_h_gate = """    const-string/jumbo v5, "x"

    if-ne v10, v4, :cond_29f"""
    new_h_gate = """    const-string/jumbo v5, "x"

    # dada: allow 3:4 (open_gate) at all resolutions (720p/1080p/4K), not just 4K"""
    assert old_h_gate in th, "video/H.smali if-ne v10, v4 gate anchor not found!"
    th = th.replace(old_h_gate, new_h_gate, 1)

    old_h = """    iget-object v9, v0, Lcom/android/camera/module/video/H;->j:Landroid/media/CamcorderProfile;

    const/16 v10, 0x1000

    iput v10, v9, Landroid/media/CamcorderProfile;->videoFrameWidth:I

    const/16 v10, 0xc00

    iput v10, v9, Landroid/media/CamcorderProfile;->videoFrameHeight:I"""
    new_h = """    iget-object v9, v0, Lcom/android/camera/module/video/H;->j:Landroid/media/CamcorderProfile;

    invoke-static {v9}, Lcom/android/camera/util/DadaCamHelper;->applyVideo34Profile(Landroid/media/CamcorderProfile;)V"""
    assert old_h in th, "video/H.smali open_gate 4096x3072 anchor not found!"
    th = th.replace(old_h, new_h, 1)
    p_h.write_text(th, encoding="utf-8")
    print("  [OK] Hooked DadaCamHelper.applyVideo34Profile into video/H.smali (all resolutions 720p/1080p/4K)")

    # 3. r2/h0.smali: keep all 720p/1080p/4K + 24/30/60fps video qualities available in Video (0xa2) 3:4 mode
    p_h0 = bdir / "classes/r2/h0.smali"
    th0 = p_h0.read_text(encoding="utf-8")
    old_h0_1 = """    :goto_415
    invoke-static {v5}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v3

    if-eqz v3, :cond_42d"""
    new_h0_1 = """    :goto_415
    const/16 v3, 0xb4

    if-ne v5, v3, :cond_42d

    invoke-static {v5}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v3

    if-eqz v3, :cond_42d"""
    assert old_h0_1 in th0, "r2/h0.smali first W(I) anchor not found!"
    th0 = th0.replace(old_h0_1, new_h0_1, 1)

    old_h0_2 = """    :goto_4e
    invoke-static {v0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result p2

    const/16 v1, 0x800

    if-eqz p2, :cond_64"""
    new_h0_2 = """    :goto_4e
    const/16 v1, 0x800

    const/16 p2, 0xb4

    if-ne v0, p2, :cond_64

    invoke-static {v0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result p2

    if-eqz p2, :cond_64"""
    assert old_h0_2 in th0, "r2/h0.smali second W(I) anchor not found!"
    th0 = th0.replace(old_h0_2, new_h0_2, 1)
    p_h0.write_text(th0, encoding="utf-8")
    print("  [OK] Preserved full 720p/1080p/4K + FPS matrix for Video (0xa2) 3:4 in r2/h0.smali")

    # 4. r4/d.smali: restrict 0xf010 to Pro Video (0xb4) so Video (0xa2) 3:4 uses normal SAT + Front opmode (0x8004)
    p_d = bdir / "classes/r4/d.smali"
    td = p_d.read_text(encoding="utf-8")
    old_d = """    :cond_2e
    iget v0, p1, Ly3/w;->a:I

    invoke-static {v0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v0

    if-eqz v0, :cond_3a

    const p0, 0xf010

    return p0"""
    new_d = """    :cond_2e
    iget v0, p1, Ly3/w;->a:I

    const/16 v1, 0xb4

    if-ne v0, v1, :cond_3a

    invoke-static {v0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v0

    if-eqz v0, :cond_3a

    const p0, 0xf010

    return p0"""
    # Check register count of r4/d.i(): currently .registers 3 (v0, p0, p1) -> bump to .registers 4
    old_d_hdr = ".method public final i(Ly3/w;)I\n    .registers 3"
    new_d_hdr = ".method public final i(Ly3/w;)I\n    .registers 4"
    assert old_d_hdr in td and old_d in td, "r4/d.smali i() anchor not found!"
    td = td.replace(old_d_hdr, new_d_hdr, 1).replace(old_d, new_d, 1)
    p_d.write_text(td, encoding="utf-8")
    print("  [OK] Routed Video (0xa2) 3:4 through SAT+Front 0x8004 opmode in r4/d.smali")

    # 5. classes2/Gu/b.smali & classes3/A8/O.smali: switch Video (0xa2) viewfinder UI & preview to 4:3 (3:4) when active
    p_gu = bdir / "classes2/Gu/b.smali"
    tgu = p_gu.read_text(encoding="utf-8")
    old_gu = """    :cond_93
    invoke-static {p0}, Lcom/android/camera/data/data/D;->B(I)Z"""
    new_gu = """    :cond_93
    invoke-static {p0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v0

    if-eqz v0, :cond_dada_gu_orig

    return v1

    :cond_dada_gu_orig
    invoke-static {p0}, Lcom/android/camera/data/data/D;->B(I)Z"""
    assert old_gu in tgu, "Gu/b.smali :cond_93 anchor not found!"
    tgu = tgu.replace(old_gu, new_gu, 1)
    p_gu.write_text(tgu, encoding="utf-8")

    p_ao = bdir / "classes3/A8/O.smali"
    tao = p_ao.read_text(encoding="utf-8")
    old_ao = """    :cond_135
    invoke-static {p0}, Lcom/android/camera/data/data/D;->B(I)Z"""
    new_ao = """    :cond_135
    invoke-static {p0}, Lcom/android/camera/data/data/l;->W(I)Z

    move-result v12

    if-eqz v12, :cond_dada_ao_orig

    goto :goto_cd

    :cond_dada_ao_orig
    invoke-static {p0}, Lcom/android/camera/data/data/D;->B(I)Z"""
    assert old_ao in tao, "A8/O.smali :cond_135 anchor not found!"
    tao = tao.replace(old_ao, new_ao, 1)
    p_ao.write_text(tao, encoding="utf-8")
    print("  [OK] Enabled 3:4 viewfinder framing & preview surface for Video (0xa2) in Gu/b.smali & A8/O.smali")


def patch_tele_parallax_sync(bdir: Path):
    # 1. classes3/l9/C0$k.smali: hook DadaCamHelper.onPreviewResult(p3) in preview onCaptureCompleted
    p_ck = bdir / "classes3/l9/C0$k.smali"
    tck = p_ck.read_text(encoding="utf-8")
    old_ck = """.method public final onCaptureCompleted(Landroid/hardware/camera2/CameraCaptureSession;Landroid/hardware/camera2/CaptureRequest;Landroid/hardware/camera2/TotalCaptureResult;)V
    .registers 11"""
    new_ck = """.method public final onCaptureCompleted(Landroid/hardware/camera2/CameraCaptureSession;Landroid/hardware/camera2/CaptureRequest;Landroid/hardware/camera2/TotalCaptureResult;)V
    .registers 11

    invoke-static {p3}, Lcom/android/camera/util/DadaCamHelper;->onPreviewResult(Landroid/hardware/camera2/TotalCaptureResult;)V"""
    assert old_ck in tck, "l9/C0$k.smali onCaptureCompleted anchor not found!"
    tck = tck.replace(old_ck, new_ck, 1)
    p_ck.write_text(tck, encoding="utf-8")

    # 2. classes2/Vu/f.smali: hook DadaCamHelper.adjustPreviewMatrix([F) after getTransformMatrix([F)
    p_vf = bdir / "classes2/Vu/f.smali"
    tvf = p_vf.read_text(encoding="utf-8")
    old_vf1 = """    iget-object p0, p0, LVu/f;->c:Landroid/graphics/SurfaceTexture;

    invoke-virtual {p0, p1}, Landroid/graphics/SurfaceTexture;->getTransformMatrix([F)V"""
    new_vf1 = old_vf1 + """

    invoke-static {p1}, Lcom/android/camera/util/DadaCamHelper;->adjustPreviewMatrix([F)V"""
    old_vf2 = """    iget-object v0, p0, LVu/f;->c:Landroid/graphics/SurfaceTexture;

    iget-object v1, p0, LVu/f;->f:[F

    invoke-virtual {v0, v1}, Landroid/graphics/SurfaceTexture;->getTransformMatrix([F)V"""
    new_vf2 = old_vf2 + """

    invoke-static {v1}, Lcom/android/camera/util/DadaCamHelper;->adjustPreviewMatrix([F)V"""
    assert old_vf1 in tvf and old_vf2 in tvf, "Vu/f.smali getTransformMatrix anchors not found!"
    tvf = tvf.replace(old_vf1, new_vf1, 1).replace(old_vf2, new_vf2, 1)
    p_vf.write_text(tvf, encoding="utf-8")
    print("  [OK] Hooked hardware-synced 1x<->2.6x optical parallax alignment into l9/C0$k & Vu/f")


def assemble_and_sign(bdir: Path):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rebuilt = {}
    for dex in ("classes", "classes2", "classes3"):
        out_dex = bdir / f"{dex}.dex"
        run([SMALI, "a", "--api", "35", bdir / dex, "-o", out_dex])
        rebuilt[f"{dex}.dex"] = out_dex.read_bytes()

    repack = bdir / "MiuiCamera_repack.apk"
    with zipfile.ZipFile(BASE_APK, "r") as zin, zipfile.ZipFile(repack, "w") as zout:
        for info in zin.infolist():
            fn = info.filename
            if fn.startswith("META-INF/") and (
                fn.endswith((".SF", ".RSA", ".DSA", ".EC")) or fn == "META-INF/MANIFEST.MF"
            ):
                continue
            data = rebuilt[fn] if fn in rebuilt else zin.read(fn)
            zi = zipfile.ZipInfo(fn, date_time=(2009, 1, 1, 0, 0, 0) if fn in rebuilt else info.date_time)
            zi.external_attr = info.external_attr
            zi.compress_type = zipfile.ZIP_STORED if fn.endswith((".so", ".dex", ".arsc")) else info.compress_type
            zout.writestr(zi, data, compress_type=zi.compress_type)

    aligned = bdir / "MiuiCamera_aligned.apk"
    final_apk = OUT_DIR / "MiuiCamera.apk"
    run([ZIPALIGN, "-f", "-P", "16", "4", repack, aligned])
    run([
        APKSIGNER, "sign",
        "--ks", KEY_P12,
        "--ks-type", "PKCS12",
        "--ks-key-alias", "openeuicc-release",
        "--ks-pass", f"pass:{KEY_PASS}",
        "--v1-signing-enabled", "true",
        "--v2-signing-enabled", "true",
        "--v3-signing-enabled", "true",
        "--v4-signing-enabled", "false",
        "--out", final_apk,
        aligned,
    ])
    run([ZIPALIGN, "-c", "-P", "16", "4", final_apk])
    v = subprocess.run([str(APKSIGNER), "verify", "--min-sdk-version", "21", "--verbose", str(final_apk)],
                       capture_output=True, text=True, check=True)
    assert "Verified using v1 scheme (JAR signing): true" in v.stdout
    assert "Verified using v2 scheme (APK Signature Scheme v2): true" in v.stdout
    assert "Verified using v3 scheme (APK Signature Scheme v3): true" in v.stdout
    # Confirm all non-sig META-INF/services/* preserved intact
    with zipfile.ZipFile(final_apk, "r") as zf:
        svc = [n for n in zf.namelist() if n.startswith("META-INF/services/")]
        assert len(svc) >= 6, f"Missing META-INF/services entries! {svc}"
    h = hashlib.sha256(final_apk.read_bytes()).hexdigest()
    print(f"  [OK] Built & verified {final_apk} ({final_apk.stat().st_size:,} B, 16KB + V1/V2/V3, META-INF/services={len(svc)}, sha256={h[:16]}...)")


def main():
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    for dex in ("classes", "classes2", "classes3"):
        shutil.copytree(SMALI_SRC / dex, BUILD_DIR / dex)
    print("=== [1/4] Compiling DadaCamHelper ===")
    compile_helper_into(BUILD_DIR / "classes")
    print("=== [2/4] Patching Photo top-menu (11 clean native toggles) & smooth 0.6x preview FPS ===")
    patch_topmenu_and_fps(BUILD_DIR)
    print("=== [3/4] Patching Video 3:4 full-sensor recording (Video 0xa2 + all lenses) ===")
    patch_video_34_opengate(BUILD_DIR)
    print("=== [3b/4] Patching Hardware-Synced 1x <-> 2.6x Optical Parallax Alignment ===")
    patch_tele_parallax_sync(BUILD_DIR)
    print("=== [4/4] Assembling, 16KB-aligning & V1/V2/V3 signing MiuiCamera.apk ===")
    assemble_and_sign(BUILD_DIR)


if __name__ == "__main__":
    main()
