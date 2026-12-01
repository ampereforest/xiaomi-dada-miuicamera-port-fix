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


def patch_ultrawide_focus(bdir: Path):
    # 1. capture/s.smali: append "Ultrawide focus" circular toggle to Photo (0xa3) Rear swipe-down menu
    p_s = bdir / "classes/com/android/camera/features/mode/capture/s.smali"
    ts = p_s.read_text(encoding="utf-8")
    old_s = """    :cond_1dd
    if-nez v8, :cond_209"""
    new_s = """    :cond_1dd
    if-nez v11, :cond_dada_uw_skip

    invoke-static {v5}, Lcom/android/camera/util/DadaCamHelper;->addUltrawideFocusMenuItem(Ljava/util/ArrayList;)V

    :cond_dada_uw_skip
    if-nez v8, :cond_209"""
    assert old_s in ts, "capture/s.smali anchor not found!"
    ts = ts.replace(old_s, new_s, 1)
    p_s.write_text(ts, encoding="utf-8")
    print("  [OK] Hooked Ultrawide focus menu item into capture/s.smali (Photo Rear swipe-down menu)")

    # 1b. p5/T.smali:Ks(): inject "Ultrawide focus" right alongside addGlobalShutterIfMissing(List)
    p_pt = bdir / "classes/p5/T.smali"
    tpt = p_pt.read_text(encoding="utf-8")
    n_tpt = 0
    for reg in ("v0", "p0"):
        anchor = f"    invoke-static {{{reg}}}, Lp5/T;->addGlobalShutterIfMissing(Ljava/util/List;)V"
        if anchor in tpt:
            repl = (
                anchor + "\n\n"
                f"    invoke-static {{{reg}}}, Lcom/android/camera/util/DadaCamHelper;->addUltrawideFocusToMenuList(Ljava/util/List;)V"
            )
            tpt = tpt.replace(anchor, repl)
            n_tpt += 1
    assert n_tpt >= 2, f"p5/T.smali addGlobalShutterIfMissing anchors not found (got {n_tpt})!"
    p_pt.write_text(tpt, encoding="utf-8")
    print(f"  [OK] Hooked addUltrawideFocusToMenuList into p5/T.smali:Ks() ({n_tpt} register variants)")

    # 2. p5/c.smali: render crisp "On" / "Off" inside circle when Lb5/a;->a == 0xda1 (both selected & unselected)
    p_c = bdir / "classes/p5/c.smali"
    tc = p_c.read_text(encoding="utf-8")

    old_sel = """    iget v1, v6, Lb5/a;->a:I

    if-lez v1, :cond_44c

    invoke-virtual {v3, v1}, Lcom/airbnb/lottie/LottieAnimationView;->setImageResource(I)V

    :cond_44c"""
    new_sel = """    iget v1, v6, Lb5/a;->a:I

    if-lez v1, :cond_44c

    const/16 v7, 0xda1

    if-ne v1, v7, :cond_dada_sel_orig

    iget-boolean v7, v6, Lb5/a;->g:Z

    invoke-static {v3, v7}, Lcom/android/camera/util/DadaCamHelper;->bindUltrawideFocusCircle(Landroid/widget/ImageView;Z)V

    goto :goto_44c

    :cond_dada_sel_orig
    invoke-virtual {v3, v1}, Lcom/airbnb/lottie/LottieAnimationView;->setImageResource(I)V

    :goto_44c
    :cond_44c"""
    assert old_sel in tc, "p5/c.smali selected branch anchor not found!"
    tc = tc.replace(old_sel, new_sel, 1)

    old_unsel = """    iget v7, v6, Lb5/a;->a:I

    if-lez v7, :cond_4b7

    invoke-virtual {v3, v7}, Lcom/airbnb/lottie/LottieAnimationView;->setImageResource(I)V

    :cond_4b7"""
    new_unsel = """    iget v7, v6, Lb5/a;->a:I

    if-lez v7, :cond_4b7

    const/16 v8, 0xda1

    if-ne v7, v8, :cond_dada_unsel_orig

    iget-boolean v8, v6, Lb5/a;->g:Z

    invoke-static {v3, v8}, Lcom/android/camera/util/DadaCamHelper;->bindUltrawideFocusCircle(Landroid/widget/ImageView;Z)V

    goto :goto_4b7

    :cond_dada_unsel_orig
    invoke-virtual {v3, v7}, Lcom/airbnb/lottie/LottieAnimationView;->setImageResource(I)V

    :goto_4b7
    :cond_4b7"""
    assert old_unsel in tc, "p5/c.smali unselected branch anchor not found!"
    tc = tc.replace(old_unsel, new_unsel, 1)
    p_c.write_text(tc, encoding="utf-8")
    print("  [OK] Hooked On/Off circular badge rendering into p5/c.smali")

    # 3. data/data/v.smali:I0() & CaptureModule.supportEdgeWideLDC(): bypass UltraWideLDC crop when On in Photo (0xa3)
    p_v = bdir / "classes/com/android/camera/data/data/v.smali"
    tv = p_v.read_text(encoding="utf-8")
    old_v = """.method public static I0()Z
    .registers 3

    invoke-static {}, Lg2/a;->g()Lu2/T;"""
    new_v = """.method public static I0()Z
    .registers 3

    invoke-static {}, Lcom/android/camera/util/DadaCamHelper;->shouldDisableUltraWideLdc()Z

    move-result v0

    if-eqz v0, :cond_dada_ldc_orig

    const/4 v0, 0x0

    return v0

    :cond_dada_ldc_orig
    invoke-static {}, Lg2/a;->g()Lu2/T;"""
    assert old_v in tv, "data/data/v.smali I0() anchor not found!"
    tv = tv.replace(old_v, new_v, 1)
    p_v.write_text(tv, encoding="utf-8")

    p_cm = bdir / "classes/com/android/camera/features/mode/capture/CaptureModule.smali"
    tcm = p_cm.read_text(encoding="utf-8")
    old_cm = """.method public supportEdgeWideLDC()Z
    .registers 1
    .annotation build Lcom/android/camera/jacoco/JacocoForceIgnore;
    .end annotation

    const/4 p0, 0x1

    return p0
.end method"""
    new_cm = """.method public supportEdgeWideLDC()Z
    .registers 1
    .annotation build Lcom/android/camera/jacoco/JacocoForceIgnore;
    .end annotation

    invoke-static {}, Lcom/android/camera/util/DadaCamHelper;->shouldDisableUltraWideLdc()Z

    move-result p0

    if-eqz p0, :cond_dada_edge_orig

    const/4 p0, 0x0

    return p0

    :cond_dada_edge_orig
    const/4 p0, 0x1

    return p0
.end method"""
    assert old_cm in tcm, "CaptureModule.supportEdgeWideLDC anchor not found!"
    tcm = tcm.replace(old_cm, new_cm, 1)
    p_cm.write_text(tcm, encoding="utf-8")
    print("  [OK] Hooked UltraWideLDC / EdgeWideLDC bypass into v.smali & CaptureModule.smali")

    # 4. classes3/l9/C0.smali: apply uncropped 0.6x ultrawide CaptureRequest tuning (zoom < 0.95f, mode 0xa3 only)
    p_c0 = bdir / "classes3/l9/C0.smali"
    tc0 = p_c0.read_text(encoding="utf-8")
    for builder_reg, cap_reg, bool_reg in [("v2", "v8", "v1"), ("v2", "v9", "v1"), ("p1", "v1", "v0")]:
        anchor = f"    invoke-static {{{builder_reg}, {cap_reg}, {bool_reg}}}, Ll9/p0;->E0(Landroid/hardware/camera2/CaptureRequest$Builder;Ll9/g;Z)V"
        repl = (
            anchor + "\n\n"
            f"    invoke-static {{{builder_reg}}}, Lcom/android/camera/util/DadaCamHelper;->applyUltrawideFocusToRequest(Landroid/hardware/camera2/CaptureRequest$Builder;)V"
        )
        assert anchor in tc0, f"l9/C0.smali E0 anchor not found for {builder_reg},{cap_reg},{bool_reg}"
        tc0 = tc0.replace(anchor, repl, 1)
    p_c0.write_text(tc0, encoding="utf-8")
    print("  [OK] Hooked applyUltrawideFocusToRequest into all 3 CaptureRequest builders in l9/C0.smali")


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
    print("=== [2/4] Patching Ultrawide focus toggle (Photo 0xa3) ===")
    patch_ultrawide_focus(BUILD_DIR)
    print("=== [3/4] Patching Video 3:4 full-sensor recording (Video 0xa2 + all lenses) ===")
    patch_video_34_opengate(BUILD_DIR)
    print("=== [4/4] Assembling, 16KB-aligning & V1/V2/V3 signing MiuiCamera.apk ===")
    assemble_and_sign(BUILD_DIR)


if __name__ == "__main__":
    main()
