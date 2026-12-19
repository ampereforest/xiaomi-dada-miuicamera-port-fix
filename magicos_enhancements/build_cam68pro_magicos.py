#!/usr/bin/env python3
"""Build MiuiCamera 6.8.003500.6 (Mi18Pro base) for MagicOS 11 on Xiaomi 15 (dada).

Reproducible from the stock APK, no prior work tree needed:
  1. baksmali classes.dex / classes3.dex / classes8.dex of the stock APK into a fresh tree.
  2. Apply magicos_enhancements/mi18pro_6.8.003500.6_smali.patch (14 files): Canvas
     saveUnclippedLayer compat, device "dada" + CommonFlagship fallback, CommonFlagship
     2.6x tele + H()I + Pro zoom table, obfu_res FileNotFound guard, front 0x9001 routing,
     vendor tag descriptor + filtered vendor-key union, MIVI empty imageName resolve,
     BLOB trim (ResultOutputData + CvReProcessor), full-res JPEG watermark decode.
  2b. Apply anchored smali HOOKS & APPENDS (Phase 5.6: B.1 Light-mode settings, B.2 Movie &
      Portrait chips/lift/zero-restart, B.3 Selfie Classic/Textures preserved via CF e5()=1 &
      c2()=false, B.4 Mi18Pro UI/mode gates on CommonFlagship).
  3. Compile DadaMiviCompat.java (-> classes8), DadaCanvasCompat.java (-> classes3),
     DadaUiCompat.java / DadaZoomCompat.java / AudioParaManger.java (-> classes).
  4. Reassemble the 3 dex, repack (META-INF signatures dropped, entry compression kept),
     zipalign -P 16, sign v1/v2/v3 (no v4 / .idsig).
Output: MagicOS_release1_work/phase5_4_src/MiuiCamera_mi18pro.apk
Run from anywhere; scratch lives in Project5/tmp/cam68pro_build (purgeable).
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

P1 = Path(os.environ.get("ANDROID_ENV_ROOT", "."))
P5 = Path(os.environ.get("PORT_ROOT", "."))
TMP = P5 / "tmp"
WORK = TMP / "cam68pro_build"
REPO = Path(__file__).resolve().parent.parent
ENH = REPO / "magicos_enhancements"
PATCH = ENH / "mi18pro_6.8.003500.6_smali.patch"
MIVI_JAVA = ENH / "src/com/android/camera/util/DadaMiviCompat.java"
CANVAS_JAVA = ENH / "src/com/android/camera/ui/DadaCanvasCompat.java"
UI_JAVA = ENH / "src/com/android/camera/ui/DadaUiCompat.java"
ZOOM_JAVA = ENH / "src/com/android/camera/ui/DadaZoomCompat.java"
AUDIO_JAVA = ENH / "src/android/media/AudioParaManger.java"  # MIUI framework stub (Movie mode)
BASE_APK = Path(os.environ.get("BASE_APK", str(P5 / "Mi18Pro_6.8.003500.6.apk")))
OUT_APK = Path(os.environ.get("OUT_APK", str(TMP / "MiuiCamera_mi18pro.apk")))
BT = Path(os.environ.get("ANDROID_BUILD_TOOLS", str(P1 / "build-tools")))
AJAR = os.environ.get("ANDROID_JAR", str(P1 / "android.jar"))
D8, ZIPALIGN, APKSIGNER = str(BT / "d8"), str(BT / "zipalign"), str(BT / "apksigner")
KS = os.environ.get("SIGN_KEYSTORE", "")
DEXES = {"classes.dex": "smali_c1", "classes3.dex": "smali_c3", "classes8.dex": "smali_c8"}

# Phase 5.6 anchored smali hooks, applied after PATCH. Each anchor must occur exactly once in
# its file; the insertion goes right after the anchor line. (tree-relative path, anchor, insertion)
UI = "Lcom/android/camera/ui/DadaUiCompat;"
# Obfuscated CommonFlagship device-capability class (classes3).
CF = "smali_c3/\u5a38\u5a34\u5a36\u5a75\u5a36\u5a32\u5a75\u5a3f\u5a3e\u5a2d\u5a32\u5a38\u5a3e\u5a75\u5a23\u5a32\u5a3a\u5a34\u5a36\u5a32\u5a75\u5a18\u5a34\u5a36\u5a36\u5a34\u5a35\u5a1d\u5a37\u5a3a\u5a3c\u5a28\u5a33\u5a32\u5a2b.smali"
HOOKS = [
    # B.1 Light-mode settings status bar: drop the AOSP translucent-status scrim.
    ("smali_c1/com/android/camera/fragment/settings/a.smali",
     "    invoke-static {p0}, Lmiuix/appcompat/app/E;->a(Landroid/app/Activity;)V\n",
     f"\n    invoke-static {{p0}}, {UI}->fixSettingsWindow(Landroid/app/Activity;)V\n"),
    # B.1 Light-mode Photo|Video|General track (FilterSortView background).
    ("smali_c3/miuix/miuixbasewidget/widget/FilterSortView.smali",
     "    invoke-virtual {p0, v2}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V\n",
     f"\n    invoke-static {{p0}}, {UI}->fixFilterSortBg(Landroid/view/View;)V\n"),
    # B.2 rear Portrait lens picks: CommonFlagship.a4() gates the multi-lens Portrait chip path.
    (CF, ".method public final a4()Z\n    .registers 1\n\n    const/4 p0, 0x0\n",
     ".method public final a4()Z\n    .registers 1\n\n    const/4 p0, 0x1\n", "replace"),
    # B.2 rear Portrait: l9/g.G1() = HAL "MIVI SuperNight bokeh" capability (F() & 0x4). With the
    # Mi18Pro request set, low-light Portrait (algoType 18) crashes camera.provider in
    # libmialgo_aisn.so MialgoJddRun (libmi_supernight_raw.so) -> smallPicture "provider died".
    # Report it unsupported so night Portrait uses the regular MiDualCam bokeh path.
    ("smali_c3/l9/g.smali", ".method public static G1(Ll9/f;)Z\n    .registers 4\n\n    const/4 v0, 0x0\n",
     "\n    return v0\n"),
    # B.2 rear Portrait: even with G1() off, NightManager (m6/B.l) still fills a 7-frame night
    # EV bracket from the ASD night result and the HAL runs SuperNight inside the bokeh capture
    # (second camera.provider SIGSEGV). Route Portrait (0xab) to the method's own no-night exit
    # (:cond_44b -> j(), which clears the night state) like the modes excluded by m.j0().
    ("smali_c1/m6/B.smali", "    check-cast v5, Lyp/a;\n",
     "\n    if-eqz v5, :cond_44b\n\n    invoke-interface {v5}, Lyp/a;->getModuleIndex()I\n\n    move-result v6\n\n"
     "    const/16 v7, 0xab\n\n    if-eq v6, v7, :cond_44b\n"),
    # B.2 Movie (0xe3): the synchronous RecorderController.o() can throw out of its catchall-only
    # region; onCameraOpened() then dies silently before startCameraSession(). Log the throwable
    # (tag DadaMovie) and continue instead of losing the whole module start. v0/v1/v4 are
    # reassigned right after :goto_f9, so the handler may clobber them.
    ("smali_c1/com/android/camera/module/VideoModule.smali",
     "    :cond_f2\n    invoke-direct {p0}, Lcom/android/camera/module/VideoModule;->initRecorder()Z\n\n"
     "    iget-object v0, p0, Lcom/android/camera/module/VideoBase;->mRecordRuntimeInfo:Lcom/android/camera/module/video/t;\n\n"
     "    iput-boolean v2, v0, Lcom/android/camera/module/video/t;->o:Z\n",
     "    :cond_f2\n    :try_start_dada_mv\n    invoke-direct {p0}, Lcom/android/camera/module/VideoModule;->initRecorder()Z\n"
     "    :try_end_dada_mv\n    .catch Ljava/lang/Throwable; {:try_start_dada_mv .. :try_end_dada_mv} :catch_dada_mv\n\n"
     "    :goto_dada_mv\n"
     "    iget-object v0, p0, Lcom/android/camera/module/VideoBase;->mRecordRuntimeInfo:Lcom/android/camera/module/video/t;\n\n"
     "    iput-boolean v2, v0, Lcom/android/camera/module/video/t;->o:Z\n\n    goto :goto_f9\n\n"
     "    :catch_dada_mv\n    move-exception v0\n\n    const-string v1, \"DadaMovie\"\n\n"
     "    const-string v4, \"initRecorder threw\"\n\n"
     "    invoke-static {v1, v4, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I\n\n"
     "    goto :goto_dada_mv\n", "replace"),
    # B.2 rear Portrait focal picks: H4/t0.f (ViewSpecHelper setupByModule) hides the zoom toggle for
    # 0xab whenever the Mi18Pro CV-lens system is on (F.H() = isSupportCvLens) -> state -1 / GONE.
    # Xiaomi 15 keeps 1x/2.6x next to the Master-lens panel, so treat that check as false here only.
    ("smali_c1/H4/t0.smali",
     "    invoke-static {}, Lcom/android/camera/data/data/F;->H()Z\n\n    move-result v2\n\n    if-eqz v2, :cond_3a9\n",
     "    const/4 v2, 0x0\n\n    if-eqz v2, :cond_3a9\n", "replace"),
    # ... and when j.k1(0xab) is false (dada HAL has no Mi18Pro portrait-lens map), :cond_3bf shows the
    # toggle only if l9/g.A3 && !D4 && !isSupportCvLens -> -1 on dada. Show it for rear Portrait
    # (state 1, b=false = multi-chip like the k1 branch, chips from j.V(0xab) = DadaZoomCompat
    # [1.0, 2.6]); other modes keep the stock gate.
    ("smali_c1/H4/t0.smali",
     "    :cond_3bf\n    invoke-static {v8}, Ll9/g;->A3(Ll9/f;)Z\n",
     "    :cond_3bf\n    const/16 v2, 0xab\n\n    if-ne v0, v2, :cond_dada_pz\n\n"
     "    iput v5, v1, LH4/t0$a;->a:I\n\n    iput-boolean v6, v1, LH4/t0$a;->b:Z\n\n    goto :goto_3da\n\n"
     "    :cond_dada_pz\n    invoke-static {v8}, Ll9/g;->A3(Ll9/f;)Z\n", "replace"),
    # B.2 rear Portrait 1x/2.6x: PortraitZoomManager (j9/B.P8) restarts the module (i9/i.Z8 ->
    # REAR_SWITCH_LENS / onModeSelected 0xab->0xab) across all 3 branches (:cond_3f, :cond_6f->G7,
    # :cond_b9) when no HAL portrait-lens map exists (dada). Return 0 at entry so logical cam 5
    # transitions directly across 1.0x..2.6x via zoom ratio alone without restarting or flipping
    # Full body mode.
    ("smali_c3/j9/B.smali",
     ".method public final P8(IFF)Z\n    .registers 9\n\n    iget-object v0, p0, Li9/i;->b:Ljava/lang/ref/WeakReference;\n",
     ".method public final P8(IFF)Z\n    .registers 9\n\n    const/4 v0, 0x0\n\n    return v0\n\n    iget-object v0, p0, Li9/i;->b:Ljava/lang/ref/WeakReference;\n", "replace"),
    # B.2 rear Portrait: the shown chip pill shares its slot with the "Full body mode" popup button
    # (stock Mi18Pro hides the chips there) -> DadaUiCompat lifts the pill one row in Portrait only.
    ("smali_c3/com/android/camera/ui/zoom/ZoomRatioToggleView.smali",
     "    iput p1, p0, Lcom/android/camera/ui/zoom/ZoomRatioToggleView;->q:I\n\n    return-void\n",
     "    iput p1, p0, Lcom/android/camera/ui/zoom/ZoomRatioToggleView;->q:I\n\n"
     "    invoke-static {p0, p1}, Lcom/android/camera/ui/DadaUiCompat;->offsetPortraitToggle(Landroid/view/View;I)V\n\n"
     "    return-void\n", "replace"),
    # B.2 zoom chips: rename the per-mode chip resolver; APPENDS adds the wrapper V.
    ("smali_c1/com/android/camera/data/data/j.smali",
     ".method public static V(IZ)[F\n", ".method public static V_dada(IZ)[F\n", "replace"),
]

# (tree-relative path, text appended at end of file)
ZOOM = "Lcom/android/camera/ui/DadaZoomCompat;"
MI18PRO_CF_BOOLS = ("m3", "d3", "C4", "P2", "c3", "l4", "f6", "O1", "q3", "Q3", "Y2")
APPENDS = [
    ("smali_c1/com/android/camera/data/data/j.smali", f"""
.method public static V(IZ)[F
    .registers 4

    invoke-static {{p0, p1}}, Lcom/android/camera/data/data/j;->V_dada(IZ)[F

    move-result-object v0

    invoke-static {{}}, Lg2/a;->g()Lu2/Q;

    move-result-object v1

    invoke-virtual {{v1}}, Lu2/Q;->N()Z

    move-result v1

    invoke-static {{p0, v1, v0}}, {ZOOM}->chips(IZ[F)[F

    move-result-object v0

    return-object v0
.end method
"""),
    # B.4 Mi18Pro UI/mode feature gates on CommonFlagship (matching com.mi.device.Madrid overrides
    # without enabling Madrid's rear-display A3/k2/g2/u2, camera-ID L2/t1, or SuperNightBokeh l5
    # crash). Preserves CommonFlagship e5()=1 / c2()=false (B.3 Selfie Classic & Textures), a4()=1,
    # H()=1, dada zoom chips, and XIAOMI 15 watermark.
    (CF, "\n".join(f"""
.method public {m}()Z
    .registers 1

    const/4 p0, 0x1

    return p0
.end method""" for m in MI18PRO_CF_BOOLS) + "\n"),
]


def copy_madrid_c0() -> None:
    """Copy self-contained Madrid.c0()Ljava/util/Map; (Live cinematography presets) onto CommonFlagship."""
    mad_path = None
    for p in (WORK / "smali_c3").rglob("*.smali"):
        if any(ord(c) > 127 for c in p.name):
            t = p.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"^\.class.* (L[^;]+;)", t, re.M)
            if m and len(m.group(1)) > 6:
                inner = m.group(1)[1:-1]
                k = ord(inner[3]) ^ ord(".")
                if "".join(chr(ord(c) ^ k) for c in inner) == "com.mi.device.Madrid":
                    mad_path = p
                    break
    assert mad_path is not None, "com.mi.device.Madrid smali not found"
    mt = mad_path.read_text(encoding="utf-8")
    mm = re.search(r"^\.method public final c0\(\)Ljava/util/Map;.*?^\.end method", mt, re.M | re.S)
    assert mm, "Madrid.c0()Ljava/util/Map; not found"
    cf_f = WORK / CF
    cf_t = cf_f.read_text(encoding="utf-8")
    assert "c0()Ljava/util/Map;" not in cf_t, "CommonFlagship already defines c0()"
    cf_f.write_text(cf_t.rstrip("\n") + "\n\n" + mm.group(0).replace(".method public final c0(", ".method public c0(", 1) + "\n", encoding="utf-8")
    print(f"[OK] copy Madrid.c0() ({len(mm.group(0))} B) -> CommonFlagship")


def apply_hooks() -> None:
    for rel, anchor, insertion, *how in HOOKS:
        f = WORK / rel
        text = f.read_text(encoding="utf-8")
        n = text.count(anchor)
        assert n == 1, f"hook anchor found {n}x in {rel}"
        new = insertion if how == ["replace"] else anchor + insertion
        f.write_text(text.replace(anchor, new), encoding="utf-8")
        print(f"[OK] hook ({how[0] if how else 'after'}) -> {rel}")
    for rel, block in APPENDS:
        f = WORK / rel
        f.write_text(f.read_text(encoding="utf-8").rstrip("\n") + "\n" + block, encoding="utf-8")
        print(f"[OK] append -> {rel}")
    copy_madrid_c0()


# Compile-time stubs for the obfuscated types DadaMiviCompat touches (not packaged).
STUBS = {
    "xp/a.java": "package xp;\nimport java.nio.ByteBuffer;\n"
                 "public abstract class a { public abstract ByteBuffer duplicateBuffer(); }\n",
    "Vh/e.java": "package Vh;\nimport java.io.InputStream;\n"
                 "public interface e {\n  InputStream asInputStream();\n  xp.a b();\n  boolean c();\n"
                 "  byte[] d();\n  int getSize();\n  void release();\n}\n",
}


def run(cmd, **kw) -> None:
    print("[CMD]", " ".join(str(c) for c in cmd[:5]), "..." if len(cmd) > 5 else "")
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def keystore_params() -> tuple[str, str]:
    pw = os.environ.get("SIGN_KS_PASS", "")
    al = os.environ.get("SIGN_KS_ALIAS", "")
    assert KS and pw and al, "Set SIGN_KEYSTORE, SIGN_KS_PASS, and SIGN_KS_ALIAS"
    return pw, al


def compile_java(env) -> Path:
    jb = WORK / "jbuild"
    for sub in ("stubs", "stub_cls", "cls", "dex", "smali"):
        (jb / sub).mkdir(parents=True)
    for rel, src in STUBS.items():
        (jb / "stubs" / rel).parent.mkdir(parents=True, exist_ok=True)
        (jb / "stubs" / rel).write_text(src, encoding="utf-8")
    run(["javac", "--release", "11", "-d", jb / "stub_cls"] + sorted((jb / "stubs").rglob("*.java")), env=env)
    run(["javac", "--release", "11", "-cp", f"{AJAR}:{jb / 'stub_cls'}", "-d", jb / "cls", MIVI_JAVA, CANVAS_JAVA, UI_JAVA, ZOOM_JAVA, AUDIO_JAVA], env=env)
    run([D8, "--lib", AJAR, "--classpath", jb / "stub_cls", "--min-api", "35", "--output", jb / "dex"]
        + sorted((jb / "cls").rglob("*.class")), env=env)
    run(["baksmali", "d", jb / "dex/classes.dex", "-o", jb / "smali"], env=env)
    return jb / "smali"


def main() -> int:
    env = os.environ.copy()
    env["TMPDIR"] = str(TMP)
    env["_JAVA_OPTIONS"] = "-Djava.io.tmpdir=" + os.path.relpath(TMP, os.getcwd())
    env.pop("JAVA_TOOL_OPTIONS", None)
    for p in (BASE_APK, PATCH, MIVI_JAVA, CANVAS_JAVA, UI_JAVA, ZOOM_JAVA, AUDIO_JAVA):
        assert p.is_file(), f"missing {p}"
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)

    with zipfile.ZipFile(BASE_APK) as z:
        for dex, tree in DEXES.items():
            (WORK / dex).write_bytes(z.read(dex))
            run(["baksmali", "d", WORK / dex, "-o", WORK / tree], env=env)
    run(["patch", "-p1", "-s", "-d", WORK, "-i", PATCH], env=env)
    apply_hooks()

    jsmali = compile_java(env)
    for name, tree, pkg in (("DadaMiviCompat", "smali_c8", "com/android/camera/util"),
                            ("DadaCanvasCompat", "smali_c3", "com/android/camera/ui"),
                            ("DadaUiCompat", "smali_c1", "com/android/camera/ui"),
                            ("DadaZoomCompat", "smali_c1", "com/android/camera/ui"),
                            ("AudioParaManger", "smali_c1", "android/media")):
        dst = WORK / tree / pkg
        dst.mkdir(parents=True, exist_ok=True)
        files = sorted((jsmali / pkg).glob(f"{name}*.smali"))
        assert files, f"{name} smali missing"
        for f in files:
            shutil.copy2(f, dst / f.name)
        print(f"[OK] {name}: {len(files)} smali -> {tree}")

    new_dex = {}
    for dex, tree in DEXES.items():
        out = WORK / f"new_{dex}"
        run(["smali", "a", WORK / tree, "-o", out], env=env)
        new_dex[dex] = out.read_bytes()

    unsigned, aligned = WORK / "unsigned.apk", WORK / "aligned.apk"
    with zipfile.ZipFile(BASE_APK) as zin, zipfile.ZipFile(unsigned, "w") as zout:
        for info in zin.infolist():
            n = info.filename
            if n.startswith("META-INF/") and (n.endswith((".SF", ".RSA", ".DSA", ".EC")) or n == "META-INF/MANIFEST.MF"):
                continue
            zout.writestr(info, new_dex.get(n) or zin.read(n))
    run([ZIPALIGN, "-f", "-P", "16", "4", unsigned, aligned], env=env)
    ks_pass, ks_alias = keystore_params()
    OUT_APK.parent.mkdir(parents=True, exist_ok=True)
    OUT_APK.unlink(missing_ok=True)
    run([APKSIGNER, "sign", "--ks", KS, "--ks-pass", f"pass:{ks_pass}", "--ks-key-alias", ks_alias,
         "--v1-signing-enabled", "true", "--v2-signing-enabled", "true", "--v3-signing-enabled", "true",
         "--v4-signing-enabled", "false", "--out", OUT_APK, aligned], env=env)
    unsigned.unlink()
    aligned.unlink()
    print(f"[DONE] {OUT_APK} ({OUT_APK.stat().st_size:,} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
