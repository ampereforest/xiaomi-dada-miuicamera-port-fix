#!/usr/bin/env python3
"""
Sprint 24 Reproducible Patcher — MiuiCamera 6.8.002230.0 "LEITZPHONE theme" Toggle
Credit: @itzdfplayer (Camera+_v4_mod.apk / t.me/itzdfplayer_stash2)

Applies 4 minimal, zero-regression DEX hooks on top of the Sprint 22 MiuiCamera.apk
(preserving 100% of existing features: 1080p 24fps, Light Mode Settings UI fix,
3:4 Video, tele parallax sync, instant Gallery thumb, META-INF/services/*,
16 KB page alignment, and V1/V2/V3 signing):
  1. classes.dex:  CameraAppImpl.attachBaseContext -> DadaLeitzTheme.initAppContext(p1)
                   at entry (strictly BEFORE LSa/c;->q0 triggers Sa/c.<clinit>).
  2. classes3.dex: Sa/c.<clinit> -> DadaLeitzTheme.overrideLeitzThemeProp(v0)
                   before sput-object v0, LSa/c;->q (ro.theme_customize).
  3. classes3.dex: U8/j -> DadaLeitzTheme.overrideLeitzThemeProp(v2)
                   at :cond_3a before lowercasing into LGg/s$a;->d (watermark/cloud theme).
  4. classes.dex:  CameraCommonPreferenceFragment.addCommonPreferences2()
                   reorders group2 to:
                     (1) custom_shutter_sound_key ("Shutter sound | Distinct >")
                     (2) pref_theme ("LEITZPHONE theme" / "Unique theme made in inspiration with LEICA cameras (needs camera restart)")
                     (3) pref_camerasound_key ("Shutter sound" toggle)
                   and hooks CameraCommonPreferenceFragment.onPreferenceChange() to commit
                   pref_theme synchronously to camera_settings_global.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

P = Path(os.environ.get("PROJECT_ROOT", "."))
REPO = Path(__file__).resolve().parent.parent
BASE_APK = Path(os.environ.get("BASE_APK", P / "work-v98/miuicam_s22/MiuiCamera.apk"))
OUT_APK = Path(os.environ.get("OUT_APK", P / "work-v98/miuicam_s24/MiuiCamera.apk"))
WORK = Path(os.environ.get("WORK_DIR", P / "tmp/v98/leitz_build_s24"))
JAVA_SRC = REPO / "cam68_enhancements/src/com/android/camera/util/DadaLeitzTheme.java"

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
    print("  +", " ".join(str(x) for x in cmd[:6]), "..." if len(cmd) > 6 else "")
    subprocess.run([str(x) for x in cmd], check=True)


def compile_leitz_helper(classes_dir: Path):
    jtmp = WORK / "jbuild"
    (jtmp / "obj").mkdir(parents=True, exist_ok=True)
    (jtmp / "dex").mkdir(parents=True, exist_ok=True)
    run(["javac", "--release", "17", "-cp", SDK_JAR, "-d", jtmp / "obj", JAVA_SRC])
    cls = sorted((jtmp / "obj").rglob("*.class"))
    assert cls, "No compiled class files for DadaLeitzTheme!"
    run([D8, "--min-api", "34", "--lib", SDK_JAR, "--output", jtmp / "dex", *cls])
    run([BAKSMALI, "d", jtmp / "dex/classes.dex", "-o", classes_dir])
    helper_smali = classes_dir / "com/android/camera/util/DadaLeitzTheme.smali"
    assert helper_smali.exists(), f"Missing {helper_smali}"
    print(f"  [OK] Compiled DadaLeitzTheme ({len(cls)} class) -> {helper_smali.name}")


def patch_classes_dex(cdir: Path):
    # Hook 1: CameraAppImpl.attachBaseContext(Context)
    p_app = cdir / "com/android/camera/CameraAppImpl.smali"
    t_app = p_app.read_text(encoding="utf-8")
    old_app = (
        ".method public final attachBaseContext(Landroid/content/Context;)V\n"
        "    .registers 15\n\n"
        '    const-string v0, "attachBaseContext"'
    )
    new_app = (
        ".method public final attachBaseContext(Landroid/content/Context;)V\n"
        "    .registers 15\n\n"
        "    invoke-static {p1}, Lcom/android/camera/util/DadaLeitzTheme;->initAppContext(Landroid/content/Context;)V\n\n"
        '    const-string v0, "attachBaseContext"'
    )
    assert old_app in t_app, "CameraAppImpl.attachBaseContext anchor not found!"
    assert t_app.count(old_app) == 1
    t_app = t_app.replace(old_app, new_app, 1)
    p_app.write_text(t_app, encoding="utf-8")
    print("  [OK] Hook 1: CameraAppImpl.attachBaseContext -> DadaLeitzTheme.initAppContext(p1)")

    # Hook 4a & 4b: CameraCommonPreferenceFragment.addCommonPreferences2 & onPreferenceChange
    p_frag = cdir / "com/android/camera/fragment/settings/CameraCommonPreferenceFragment.smali"
    t_frag = p_frag.read_text(encoding="utf-8")

    old_group2 = """.method public addCommonPreferences2()V
    .registers 9

    const-string v0, "category_common_setting_group2"

    const/4 v1, -0x1

    invoke-virtual {p0, v0, v1}, Lcom/android/camera/fragment/settings/b;->addCategory(Ljava/lang/String;I)Landroidx/preference/PreferenceCategory;

    move-result-object v3

    iget-object v0, p0, Lcom/android/camera/fragment/settings/b;->mPreferenceGroup:Landroidx/preference/PreferenceScreen;

    invoke-virtual {v0, v3}, Landroidx/preference/PreferenceGroup;->j0(Landroidx/preference/Preference;)Z

    sget-boolean v0, LPe/b;->j:Z

    sget-object v0, LPe/b$b;->a:LPe/b;

    invoke-virtual {v0}, LPe/b;->K()Z

    move-result v0

    if-nez v0, :cond_30

    invoke-static {}, LLr/n;->a()Z

    move-result v0

    if-eqz v0, :cond_21

    const v0, 0x7f141031

    :goto_1f
    move v7, v0

    goto :goto_25

    :cond_21
    const v0, 0x7f141032

    goto :goto_1f

    :goto_25
    const v6, 0x7f140f5f

    const-string v4, "pref_camerasound_key"

    const/4 v5, 0x1

    move-object v2, p0

    invoke-virtual/range {v2 .. v7}, Lcom/android/camera/fragment/settings/b;->addCheckBoxPreference(Landroidx/preference/PreferenceGroup;Ljava/lang/String;ZII)Landroidx/preference/CheckBoxPreference;

    goto :goto_31

    :cond_30
    move-object v2, p0

    :goto_31
    const-string p0, "custom_shutter_sound_key"

    const v0, 0x7f141038

    invoke-virtual {v2, v3, p0, v0, v1}, Lcom/android/camera/fragment/settings/b;->addValuePreference(Landroidx/preference/PreferenceGroup;Ljava/lang/String;II)V

    invoke-virtual {v2, v3}, Lcom/android/camera/fragment/settings/CameraPreferenceFragment;->hideCategoryIfGroupEmpty(Landroidx/preference/PreferenceCategory;)V

    return-void
.end method"""

    new_group2 = """.method public addCommonPreferences2()V
    .registers 9

    const-string v0, "category_common_setting_group2"

    const/4 v1, -0x1

    invoke-virtual {p0, v0, v1}, Lcom/android/camera/fragment/settings/b;->addCategory(Ljava/lang/String;I)Landroidx/preference/PreferenceCategory;

    move-result-object v3

    iget-object v0, p0, Lcom/android/camera/fragment/settings/b;->mPreferenceGroup:Landroidx/preference/PreferenceScreen;

    invoke-virtual {v0, v3}, Landroidx/preference/PreferenceGroup;->j0(Landroidx/preference/Preference;)Z

    move-object v2, p0

    const-string v0, "custom_shutter_sound_key"

    const v4, 0x7f141038

    invoke-virtual {v2, v3, v0, v4, v1}, Lcom/android/camera/fragment/settings/b;->addValuePreference(Landroidx/preference/PreferenceGroup;Ljava/lang/String;II)V

    const-string v4, "pref_theme"

    const/4 v5, 0x0

    const v6, 0x7f140f5f

    const-string v7, "Unique theme made in inspiration with LEICA cameras (needs camera restart)"

    invoke-virtual/range {v2 .. v7}, Lcom/android/camera/fragment/settings/b;->addCheckBoxPreference(Landroidx/preference/PreferenceGroup;Ljava/lang/String;ZILjava/lang/String;)Landroidx/preference/CheckBoxPreference;

    move-result-object v0

    const-string v4, "LEITZPHONE theme"

    invoke-virtual {v0, v4}, Landroidx/preference/Preference;->e0(Ljava/lang/String;)V

    sget-boolean v0, LPe/b;->j:Z

    sget-object v0, LPe/b$b;->a:LPe/b;

    invoke-virtual {v0}, LPe/b;->K()Z

    move-result v0

    if-nez v0, :cond_31

    invoke-static {}, LLr/n;->a()Z

    move-result v0

    if-eqz v0, :cond_21

    const v0, 0x7f141031

    :goto_1f
    move v7, v0

    goto :goto_25

    :cond_21
    const v0, 0x7f141032

    goto :goto_1f

    :goto_25
    const v6, 0x7f140f5f

    const-string v4, "pref_camerasound_key"

    const/4 v5, 0x1

    invoke-virtual/range {v2 .. v7}, Lcom/android/camera/fragment/settings/b;->addCheckBoxPreference(Landroidx/preference/PreferenceGroup;Ljava/lang/String;ZII)Landroidx/preference/CheckBoxPreference;

    :cond_31
    invoke-virtual {v2, v3}, Lcom/android/camera/fragment/settings/CameraPreferenceFragment;->hideCategoryIfGroupEmpty(Landroidx/preference/PreferenceCategory;)V

    return-void
.end method"""

    assert old_group2 in t_frag, "CameraCommonPreferenceFragment.addCommonPreferences2 anchor not found!"
    assert t_frag.count(old_group2) == 1
    t_frag = t_frag.replace(old_group2, new_group2, 1)

    old_onchg = (
        '    const-string v5, "CameraPreferenceFragment"\n\n'
        "    invoke-static {v5, v4}, Lcom/android/camera/log/LogU;->i(Ljava/lang/String;Ljava/lang/String;)V\n\n"
        "    invoke-virtual {v3}, Ljava/lang/Object;->getClass()Ljava/lang/Class;"
    )
    new_onchg = (
        '    const-string v5, "CameraPreferenceFragment"\n\n'
        "    invoke-static {v5, v4}, Lcom/android/camera/log/LogU;->i(Ljava/lang/String;Ljava/lang/String;)V\n\n"
        "    invoke-static {v3, p2}, Lcom/android/camera/util/DadaLeitzTheme;->onPreferenceChanged(Ljava/lang/String;Ljava/lang/Object;)V\n\n"
        "    invoke-virtual {v3}, Ljava/lang/Object;->getClass()Ljava/lang/Class;"
    )
    assert old_onchg in t_frag, "CameraCommonPreferenceFragment.onPreferenceChange anchor not found!"
    assert t_frag.count(old_onchg) == 1
    t_frag = t_frag.replace(old_onchg, new_onchg, 1)

    p_frag.write_text(t_frag, encoding="utf-8")
    print("  [OK] Hook 4: CameraCommonPreferenceFragment (LEITZPHONE theme between Shutter sound Distinct > & Shutter sound toggle + sync commit)")


def patch_classes3_dex(c3dir: Path):
    # Hook 2: Sa/c.<clinit> ro.theme_customize -> Sa/c.q
    p_sac = c3dir / "Sa/c.smali"
    t_sac = p_sac.read_text(encoding="utf-8")
    old_sac = (
        '    const-string/jumbo v0, "ro.theme_customize"\n\n'
        "    invoke-static {v0, v4}, LKr/g;->b(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    sput-object v0, LSa/c;->q:Ljava/lang/String;"
    )
    new_sac = (
        '    const-string/jumbo v0, "ro.theme_customize"\n\n'
        "    invoke-static {v0, v4}, LKr/g;->b(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-static {v0}, Lcom/android/camera/util/DadaLeitzTheme;->overrideLeitzThemeProp(Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    sput-object v0, LSa/c;->q:Ljava/lang/String;"
    )
    assert old_sac in t_sac, "Sa/c.smali ro.theme_customize anchor not found!"
    assert t_sac.count(old_sac) == 1
    t_sac = t_sac.replace(old_sac, new_sac, 1)
    p_sac.write_text(t_sac, encoding="utf-8")
    print("  [OK] Hook 2: Sa/c.<clinit> -> DadaLeitzTheme.overrideLeitzThemeProp(v0) -> Sa/c.q")

    # Hook 3: U8/j LGg/s$a.d watermark/cloud theme
    p_u8j = c3dir / "U8/j.smali"
    t_u8j = p_u8j.read_text(encoding="utf-8")
    old_u8j = (
        '    const-string/jumbo v2, "ro.boot.product.theme_customize"\n\n'
        "    invoke-static {v2, v6}, LKr/g;->b(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v2\n\n"
        "    :cond_3a\n"
        "    invoke-virtual {v2}, Ljava/lang/String;->isEmpty()Z"
    )
    new_u8j = (
        '    const-string/jumbo v2, "ro.boot.product.theme_customize"\n\n'
        "    invoke-static {v2, v6}, LKr/g;->b(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v2\n\n"
        "    :cond_3a\n"
        "    invoke-static {v2}, Lcom/android/camera/util/DadaLeitzTheme;->overrideLeitzThemeProp(Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v2\n\n"
        "    invoke-virtual {v2}, Ljava/lang/String;->isEmpty()Z"
    )
    assert old_u8j in t_u8j, "U8/j.smali :cond_3a anchor not found!"
    assert t_u8j.count(old_u8j) == 1
    t_u8j = t_u8j.replace(old_u8j, new_u8j, 1)
    p_u8j.write_text(t_u8j, encoding="utf-8")
    print("  [OK] Hook 3: U8/j -> DadaLeitzTheme.overrideLeitzThemeProp(v2) -> Gg/s$a.d")


def main():
    assert BASE_APK.exists(), f"Missing base APK: {BASE_APK}"
    assert JAVA_SRC.exists(), f"Missing Java source: {JAVA_SRC}"
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    OUT_APK.parent.mkdir(parents=True, exist_ok=True)

    print(f"=== [1/4] Extracting & baksmaling classes.dex + classes3.dex from {BASE_APK.name} ===")
    with zipfile.ZipFile(BASE_APK, "r") as zin:
        for dex in ("classes.dex", "classes3.dex"):
            (WORK / dex).write_bytes(zin.read(dex))
    run([BAKSMALI, "d", WORK / "classes.dex", "-o", WORK / "sm_classes"])
    run([BAKSMALI, "d", WORK / "classes3.dex", "-o", WORK / "sm_classes3"])

    print("=== [2/4] Compiling DadaLeitzTheme & applying 4 hooks ===")
    compile_leitz_helper(WORK / "sm_classes")
    patch_classes_dex(WORK / "sm_classes")
    patch_classes3_dex(WORK / "sm_classes3")

    print("=== [3/4] Assembling classes.dex & classes3.dex ===")
    rebuilt = {}
    for dex, sdir in (("classes.dex", "sm_classes"), ("classes3.dex", "sm_classes3")):
        out_dex = WORK / f"new_{dex}"
        run([SMALI, "a", "--api", "35", WORK / sdir, "-o", out_dex])
        rebuilt[dex] = out_dex.read_bytes()

    print("=== [4/4] Repacking, 16KB-aligning & V1/V2/V3 signing MiuiCamera.apk ===")
    repack = WORK / "MiuiCamera_repack.apk"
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

    aligned = WORK / "MiuiCamera_aligned.apk"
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
        "--out", OUT_APK,
        aligned,
    ])
    run([ZIPALIGN, "-c", "-P", "16", "4", OUT_APK])
    v = subprocess.run([str(APKSIGNER), "verify", "--min-sdk-version", "21", "--verbose", str(OUT_APK)],
                       capture_output=True, text=True, check=True)
    for k in ("v1 scheme (JAR signing): true", "v2 scheme (APK Signature Scheme v2): true", "v3 scheme (APK Signature Scheme v3): true"):
        assert k in v.stdout, f"Signature verification failed for {k}:\n{v.stdout}"
    with zipfile.ZipFile(OUT_APK, "r") as zf:
        svc = [n for n in zf.namelist() if n.startswith("META-INF/services/")]
        assert len(svc) >= 6, f"Missing META-INF/services entries! {svc}"
    sha = hashlib.sha256(OUT_APK.read_bytes()).hexdigest()
    print(f"[PASS] {OUT_APK} ({OUT_APK.stat().st_size:,} B, 16KB+V1/V2/V3, META-INF/services={len(svc)}, sha256={sha})")


if __name__ == "__main__":
    main()
