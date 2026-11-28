#!/usr/bin/env python3
"""Build patched Xiaomi 15 (dada) MiuiCamera 6.8.002230.0 APK with Dada device class, DNG thumb, obfu_res fallback, and ColorOS 17 icons."""
import os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from PIL import Image

P = Path(os.environ.get("CAM68_PROJECT_DIR", "."))
W = P / "work-cam68"
TOOLS = P / "tools/bin"
ORIG_APK = P / "Camera-Apks/Mi18Pro_6.8.002230.0.apk"
ICON_SRC = W / "mnt-rom/trees/system/my_product/media/theme/uxicons/hdpi/com.oplus.camera"
APKTOOL_DIR = W / "apktool_68"
SMALI_DIR = W / "smali_68"
OUT_DIR = W / "out"
OUT_DIR.mkdir(parents=True, exist_ok=True)

HK_OBF = "䞫䞧䞥䟦䞥䞡䟦䞬䞭䞾䞡䞫䞭䟦䞀䞧䞦䞯䞣䞧䞦䞯"
CF_OBF = "ƂƎƌǏƌƈǏƅƄƗƈƂƄǏƙƈƀƎƌƈǏƢƎƌƌƎƏƧƍƀƆƒƉƈƑ"
CM_OBF = "枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘"

def run(cmd, **kw):
    print("+", " ".join(str(x) for x in cmd))
    r = subprocess.run(cmd, text=True, **kw)
    if r.returncode != 0:
        sys.exit(f"Command failed ({r.returncode}): {cmd}")
    return r

def patch_hongkong_nonfinal():
    for label, cls in [("Hongkong", HK_OBF), ("CommonFlagship", CF_OBF)]:
        p = SMALI_DIR / "classes3" / f"{cls}.smali"
        txt = p.read_text()
        orig = txt
        txt = txt.replace(".class public final ", ".class public ", 1)
        txt = re.sub(r'^(\.method (?:public|protected)) final ', r'\1 ', txt, flags=re.M)
        if txt != orig:
            p.write_text(txt)
            print(f"Un-finalized {label} class & virtual methods")
        else:
            print(f"{label} class & virtual methods already non-final")

def write_dada_class():
    dst = SMALI_DIR / "classes3/com/mi/device/Dada.smali"
    dst.parent.mkdir(parents=True, exist_ok=True)
    smali = f""".class public final Lcom/mi/device/Dada;
.super L{HK_OBF};
.source "Dada.java"


# direct methods
.method public constructor <init>()V
    .registers 1

    invoke-direct {{p0}}, L{HK_OBF};-><init>()V

    return-void
.end method


# virtual methods
# Watermark device name: ["XIAOMI", "15"]
.method public d()Landroid/util/SparseArray;
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/String;",
            ">;"
        }}
    .end annotation

    new-instance v0, Landroid/util/SparseArray;

    const/4 v1, 0x1

    invoke-direct {{v0, v1}}, Landroid/util/SparseArray;-><init>(I)V

    const-string v1, "XIAOMI"

    const-string v2, "15"

    filled-new-array {{v1, v2}}, [Ljava/lang/String;

    move-result-object v1

    const/4 v2, 0x0

    invoke-virtual {{v0, v2, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object v0
.end method

# Rear 50MP pixel sizes: Wide=4:8160x6144, UW=1:8160x6144, Tele=1:8160x6144, UltraTele=""
.method public o3()Z
    .registers 1

    const/4 p0, 0x0

    return p0
.end method

.method public v0()Ljava/lang/String;
    .registers 1

    const-string p0, "4:8160x6144"

    return-object p0
.end method

.method public u0()Ljava/lang/String;
    .registers 1

    const-string p0, "1:8160x6144"

    return-object p0
.end method

.method public y0()Ljava/lang/String;
    .registers 1

    const-string p0, "1:8160x6144"

    return-object p0
.end method

.method public x0()Ljava/lang/String;
    .registers 1

    const-string p0, ""

    return-object p0
.end method

# Zoom quick buttons per mode: 0.6x / 1.0x / 2.0x / 2.6x / 5.0x
.method public X0()Landroid/util/SparseArray;
    .registers 8
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;"
        }}
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    invoke-direct {{p0}}, Landroid/util/SparseArray;-><init>()V

    const v0, 0x3f19999a    # 0.6f

    invoke-static {{v0}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v0

    const/high16 v1, 0x3f800000    # 1.0f

    invoke-static {{v1}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v1

    const/high16 v2, 0x40000000    # 2.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v2

    const v3, 0x40266666    # 2.6f

    invoke-static {{v3}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v3

    const/high16 v4, 0x40a00000    # 5.0f

    invoke-static {{v4}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v4

    filled-new-array {{v0, v1, v2, v3, v4}}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xa3

    invoke-virtual {{p0, v6, v5}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v0, v1, v3}}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xaf

    invoke-virtual {{p0, v6, v5}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v0, v1, v3}}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xad

    invoke-virtual {{p0, v6, v5}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v0, v1, v3}}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xac

    invoke-virtual {{p0, v6, v5}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v1, v3}}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xab

    invoke-virtual {{p0, v6, v5}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Zoom slider ticks: Photo up to 60x, Video up to 15x
.method public d1()Landroid/util/SparseArray;
    .registers 12
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;>;"
        }}
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    invoke-direct {{p0}}, Landroid/util/SparseArray;-><init>()V

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {{v0}}, Landroid/util/SparseArray;-><init>()V

    new-instance v1, Landroid/util/SparseArray;

    invoke-direct {{v1}}, Landroid/util/SparseArray;-><init>()V

    const v2, 0x3f19999a    # 0.6f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v3

    const/high16 v2, 0x3f800000    # 1.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v4

    const/high16 v2, 0x40000000    # 2.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v5

    const v2, 0x40266666    # 2.6f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v6

    const/high16 v2, 0x40a00000    # 5.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v7

    const/high16 v2, 0x41200000    # 10.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v8

    const/high16 v2, 0x41f00000    # 30.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v9

    const/high16 v2, 0x42700000    # 60.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v10

    filled-new-array/range {{v3 .. v10}}, [Ljava/lang/Float;

    move-result-object v2

    const/4 v10, 0x0

    invoke-virtual {{v0, v10, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/high16 v2, 0x41700000    # 15.0f

    invoke-static {{v2}}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v9

    filled-new-array/range {{v3 .. v9}}, [Ljava/lang/Float;

    move-result-object v2

    invoke-virtual {{v1, v10, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v2, 0xa3

    invoke-virtual {{p0, v2, v0}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0xa2

    invoke-virtual {{p0, v0, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Focal length toggles on 1x/5x (Photo) & 1x/2.6x (Portrait)
.method public c1()Ljava/util/Map;
    .registers 7
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Ljava/util/Map<",
            "Ljava/lang/Integer;",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/String;",
            ">;>;"
        }}
    .end annotation

    new-instance p0, Ljava/util/HashMap;

    invoke-direct {{p0}}, Ljava/util/HashMap;-><init>()V

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {{v0}}, Landroid/util/SparseArray;-><init>()V

    const-string v1, "1.0"

    const-string v2, "28mm"

    const-string v3, "35mm"

    filled-new-array {{v1, v2, v3}}, [Ljava/lang/String;

    move-result-object v2

    const/4 v4, 0x1

    invoke-virtual {{v0, v4, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const-string v2, "5.0"

    const-string v5, "10"

    filled-new-array {{v2, v5}}, [Ljava/lang/String;

    move-result-object v2

    const/4 v5, 0x4

    invoke-virtual {{v0, v5, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v2, 0xa3

    invoke-static {{v2}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-virtual {{p0, v2, v0}}, Ljava/util/HashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {{v0}}, Landroid/util/SparseArray;-><init>()V

    filled-new-array {{v1, v3}}, [Ljava/lang/String;

    move-result-object v1

    const/4 v2, 0x0

    invoke-virtual {{v0, v2, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const-string v1, "2.6"

    const-string v2, "75mm"

    filled-new-array {{v1, v2}}, [Ljava/lang/String;

    move-result-object v1

    invoke-virtual {{v0, v4, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v1, 0xab

    invoke-static {{v1}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-virtual {{p0, v1, v0}}, Ljava/util/HashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    return-object p0
.end method

# Master Lens Street/Portrait focal lengths: 28 / 35(23) / 50(52/46) / 75(75/60)
.method public J0()Landroid/util/SparseArray;
    .registers 8
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "LRe/b;",
            ">;"
        }}
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    const/4 v0, 0x1

    invoke-direct {{p0, v0}}, Landroid/util/SparseArray;-><init>(I)V

    new-instance v0, LRe/b;

    invoke-direct {{v0}}, LRe/b;-><init>()V

    new-instance v1, LRe/b;

    const/high16 v2, 0x420c0000    # 35.0f

    const/high16 v3, 0x41b80000    # 23.0f

    const/4 v4, 0x3

    invoke-direct {{v1, v4, v2, v3}}, LRe/b;-><init>(IFF)V

    new-instance v2, LRe/b;

    const/high16 v3, 0x42500000    # 52.0f

    const/high16 v4, 0x42380000    # 46.0f

    const/4 v5, 0x2

    invoke-direct {{v2, v5, v3, v4}}, LRe/b;-><init>(IFF)V

    new-instance v3, LRe/b;

    const/high16 v4, 0x42960000    # 75.0f

    const/high16 v6, 0x42700000    # 60.0f

    invoke-direct {{v3, v5, v4, v6}}, LRe/b;-><init>(IFF)V

    const/16 v4, 0x1c

    invoke-virtual {{p0, v4, v0}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x23

    invoke-virtual {{p0, v0, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x32

    invoke-virtual {{p0, v0, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x4b

    invoke-virtual {{p0, v0, v3}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Pro exposure time range
.method public Q0()Ljava/lang/String;
    .registers 1

    const-string p0, "167:125000:30000000000;180:125000:125000000;164:125000:125000000;169:125000:30000000000"

    return-object p0
.end method

# Mode feature matrix j5() (Dada a8())
.method public j5()Landroid/util/SparseArray;
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Integer;",
            ">;"
        }}
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    const/4 v0, 0x5

    invoke-direct {{p0, v0}}, Landroid/util/SparseArray;-><init>(I)V

    const/16 v0, 0x9

    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    filled-new-array {{v0}}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xa2

    invoke-virtual {{p0, v2, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v1, 0x13

    invoke-static {{v1}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    filled-new-array {{v1, v0}}, [Ljava/lang/Integer;

    move-result-object v2

    const/16 v3, 0xa3

    invoke-virtual {{p0, v3, v2}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v1}}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xad

    invoke-virtual {{p0, v2, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v0}}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xba

    invoke-virtual {{p0, v2, v1}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {{v0}}, [Ljava/lang/Integer;

    move-result-object v0

    const/16 v1, 0xbc

    invoke-virtual {{p0, v1, v0}}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Default mode bar G() (Common/Dada)
.method public G()[I
    .registers 1

    const/4 p0, 0x6

    new-array p0, p0, [I

    fill-array-data p0, :array_8

    return-object p0

    nop

    :array_8
    .array-data 4
        0xa7
        0xa2
        0xa3
        0xab
        0xba
        0xfe
    .end array-data
.end method

# Disable Hongkong rear-subscreen / 3.2x MasterLive / 8K60 overrides
.method public Y0()Landroid/util/SparseArray;
    .registers 1
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;"
        }}
    .end annotation

    const/4 p0, 0x0

    return-object p0
.end method

.method public c0()Ljava/util/Map;
    .registers 1
    .annotation system Ldalvik/annotation/Signature;
        value = {{
            "()",
            "Ljava/util/Map<",
            "Ljava/lang/String;",
            "LRe/a;",
            ">;"
        }}
    .end annotation

    const/4 p0, 0x0

    return-object p0
.end method

.method public W0()Ljava/util/ArrayList;
    .registers 2

    new-instance p0, Ljava/util/ArrayList;

    invoke-direct {{p0}}, Ljava/util/ArrayList;-><init>()V

    const/16 v0, 0x1e

    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    invoke-virtual {{p0, v0}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    return-object p0
.end method

# CommonFlagship / Common hardware values matching Dada (v710)
.method public B5()I
    .registers 1

    const/4 p0, 0x4

    return p0
.end method

.method public I5()I
    .registers 1

    const/16 p0, 0xf

    return p0
.end method

.method public T0()I
    .registers 1

    const/4 p0, 0x1

    return p0
.end method

.method public H0()I
    .registers 1

    const/4 p0, 0x1

    return p0
.end method

.method public M()F
    .registers 1

    const/high16 p0, 0x41000000    # 8.0f

    return p0
.end method

.method public O()I
    .registers 1

    const/16 p0, 0x3e8

    return p0
.end method

.method public v()I
    .registers 1

    const p0, 0x650001

    return p0
.end method

.method public r0()[Ljava/lang/String;
    .registers 1

    const-string p0, "render_engine"

    filled-new-array {{p0}}, [Ljava/lang/String;

    move-result-object p0

    return-object p0
.end method

.method public n1()F
    .registers 1

    const/high16 p0, 0x41a00000    # 20.0f

    return p0
.end method

.method public p0()F
    .registers 1

    const/high16 p0, 0x3f800000    # 1.0f

    return p0
.end method

.method public x()I
    .registers 1

    const/16 p0, 0x12c

    return p0
.end method

.method public f1()[J
    .registers 1

    const/4 p0, 0x0

    return-object p0
.end method

# ASD flash/lowlight lux thresholds matching CommonFlagship/Dada
.method public o()I
    .registers 1

    const/16 p0, 0x186

    return p0
.end method

.method public p()I
    .registers 1

    const/16 p0, 0x168

    return p0
.end method

.method public q()I
    .registers 1

    const/16 p0, 0x168

    return p0
.end method

.method public r()I
    .registers 1

    const/16 p0, 0x12c

    return p0
.end method

.method public s()I
    .registers 1

    const/16 p0, 0x186

    return p0
.end method

.method public t()I
    .registers 1

    const/16 p0, 0x15e

    return p0
.end method

.method public n()[[I
    .registers 3

    invoke-virtual {{p0}}, L{CM_OBF};->q()I

    move-result v0

    invoke-virtual {{p0}}, L{CM_OBF};->s()I

    move-result v1

    invoke-virtual {{p0}}, L{CM_OBF};->M4()I

    move-result p0

    filled-new-array {{v0, v1, p0}}, [I

    move-result-object p0

    filled-new-array {{p0}}, [[I

    move-result-object p0

    return-object p0
.end method

.method public u()[[I
    .registers 3

    invoke-virtual {{p0}}, L{CM_OBF};->r()I

    move-result v0

    invoke-virtual {{p0}}, L{CM_OBF};->t()I

    move-result v1

    invoke-virtual {{p0}}, L{CM_OBF};->M4()I

    move-result p0

    filled-new-array {{v0, v1, p0}}, [I

    move-result-object p0

    filled-new-array {{p0}}, [[I

    move-result-object p0

    return-object p0
.end method

# Native Xiaomi 15 Dual Video (0xcc, Rear Wide + Front, 1.4f crop; disable Xiaomi 18 Pro Dual Video V3 0xce)
.method public F2()Z
    .registers 1

    const/4 p0, 0x1

    return p0
.end method

.method public G2()Z
    .registers 1

    const/4 p0, 0x0

    return p0
.end method
"""
    dst.write_text(smali)
    print(f"Wrote {dst} ({len(smali)} chars)")

def patch_obfu_res_fallback():
    p = SMALI_DIR / "classes3/Mf/a.smali"
    txt = p.read_text()
    if "catch Ljava/io/FileNotFoundException;" in txt:
        print("Mf/a.smali already patched")
        return
    old = """    if-eqz v0, :cond_1a

    const/4 p2, 0x0

    invoke-static {p0, p1, p2}, LMf/a;->c(Landroid/content/res/Resources;ILjava/lang/Integer;)Landroid/graphics/drawable/Drawable;

    move-result-object p0

    return-object p0

    :cond_1a"""
    new = """    if-eqz v0, :cond_1a

    :try_start_0
    const/4 v0, 0x0

    invoke-static {p0, p1, v0}, LMf/a;->c(Landroid/content/res/Resources;ILjava/lang/Integer;)Landroid/graphics/drawable/Drawable;

    move-result-object v0

    return-object v0
    :try_end_0
    .catch Ljava/io/FileNotFoundException; {:try_start_0 .. :try_end_0} :cond_1a

    :cond_1a"""
    assert old in txt, "Failed to match Mf/a.smali obfu_res target block"
    p.write_text(txt.replace(old, new, 1))
    print("Patched Mf/a.smali (obfu_res FileNotFoundException fallback)")

def patch_dng_thumbnail():
    p = SMALI_DIR / "classes/l7/A.smali"
    txt = p.read_text()
    if "embedPreviewThumb" in txt:
        print("l7/A.smali already patched")
        return
    # 1. Hook writeJpeg failure to call embedPreviewThumb
    old1 = """    const-string v1, "Failed to call method: writeJpeg , "

    invoke-static {v11, v1, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)V"""
    new1 = old1 + """

    move-object/from16 v1, v30

    invoke-static {v8, v1}, Ll7/A;->embedPreviewThumb(Landroid/hardware/camera2/DngCreator;Ljava/nio/ByteBuffer;)V"""
    assert old1 in txt, "Failed to match l7/A.smali writeJpeg catch block"
    txt = txt.replace(old1, new1, 1)

    # 2. Set "Xiaomi Ultra RAW" description before writeInputStream when 14-bit high bytes detected
    old2 = """    :cond_1d0
    new-instance v0, Landroid/util/Size;

    invoke-direct {v0, v13, v14}, Landroid/util/Size;-><init>(II)V"""
    new2 = """    :cond_1d0
    invoke-virtual {v6}, Ljava/nio/ByteBuffer;->duplicate()Ljava/nio/ByteBuffer;

    move-result-object v0

    invoke-virtual {v0}, Ljava/nio/Buffer;->remaining()I

    move-result v1

    const/high16 v4, 0x10000

    invoke-static {v1, v4}, Ljava/lang/Math;->min(II)I

    move-result v1

    invoke-virtual {v0}, Ljava/nio/Buffer;->position()I

    move-result v4

    const/4 v7, 0x1

    :cond_dada_ultra_raw_scan
    if-ge v7, v1, :cond_dada_ultra_raw_description_done

    add-int v9, v4, v7

    invoke-virtual {v0, v9}, Ljava/nio/ByteBuffer;->get(I)B

    move-result v9

    and-int/lit16 v9, v9, 0xff

    add-int/lit8 v9, v9, -0x3

    if-lez v9, :cond_dada_ultra_raw_next

    const-string v9, "Xiaomi Ultra RAW"

    invoke-virtual {v8, v9}, Landroid/hardware/camera2/DngCreator;->setDescription(Ljava/lang/String;)Landroid/hardware/camera2/DngCreator;

    goto :cond_dada_ultra_raw_description_done

    :cond_dada_ultra_raw_next
    add-int/lit8 v7, v7, 0x2

    goto :cond_dada_ultra_raw_scan

    :cond_dada_ultra_raw_description_done
    new-instance v0, Landroid/util/Size;

    invoke-direct {v0, v13, v14}, Landroid/util/Size;-><init>(II)V"""
    assert old2 in txt, "Failed to match l7/A.smali writeInputStream block"
    txt = txt.replace(old2, new2, 1)

    # 3. Append embedPreviewThumb helper method
    helper = """

.method private static embedPreviewThumb(Landroid/hardware/camera2/DngCreator;Ljava/nio/ByteBuffer;)V
    .locals 7

    if-eqz p0, :cond_5

    if-nez p1, :cond_0

    goto :goto_2

    :cond_0
    :try_start_0
    invoke-virtual {p1}, Ljava/nio/ByteBuffer;->duplicate()Ljava/nio/ByteBuffer;

    move-result-object v0

    invoke-virtual {v0}, Ljava/nio/Buffer;->remaining()I

    move-result v1

    if-gtz v1, :cond_1

    return-void

    :cond_1
    new-array v2, v1, [B

    invoke-virtual {v0, v2}, Ljava/nio/ByteBuffer;->get([B)Ljava/nio/ByteBuffer;

    new-instance v0, Landroid/graphics/BitmapFactory$Options;

    invoke-direct {v0}, Landroid/graphics/BitmapFactory$Options;-><init>()V

    const/4 v3, 0x1

    iput-boolean v3, v0, Landroid/graphics/BitmapFactory$Options;->inJustDecodeBounds:Z

    const/4 v4, 0x0

    invoke-static {v2, v4, v1, v0}, Landroid/graphics/BitmapFactory;->decodeByteArray([BIILandroid/graphics/BitmapFactory$Options;)Landroid/graphics/Bitmap;

    iget v5, v0, Landroid/graphics/BitmapFactory$Options;->outWidth:I

    iget v6, v0, Landroid/graphics/BitmapFactory$Options;->outHeight:I

    if-lez v5, :cond_5

    if-gtz v6, :cond_2

    goto :goto_2

    :cond_2
    invoke-static {v5, v6}, Ljava/lang/Math;->max(II)I

    move-result v5

    :goto_0
    div-int v6, v5, v3

    const/16 v4, 0x200

    if-le v6, v4, :cond_3

    mul-int/lit8 v3, v3, 0x2

    goto :goto_0

    :cond_3
    const/4 v4, 0x0

    iput-boolean v4, v0, Landroid/graphics/BitmapFactory$Options;->inJustDecodeBounds:Z

    iput v3, v0, Landroid/graphics/BitmapFactory$Options;->inSampleSize:I

    sget-object v3, Landroid/graphics/Bitmap$Config;->ARGB_8888:Landroid/graphics/Bitmap$Config;

    iput-object v3, v0, Landroid/graphics/BitmapFactory$Options;->inPreferredConfig:Landroid/graphics/Bitmap$Config;

    invoke-static {v2, v4, v1, v0}, Landroid/graphics/BitmapFactory;->decodeByteArray([BIILandroid/graphics/BitmapFactory$Options;)Landroid/graphics/Bitmap;

    move-result-object v0

    if-nez v0, :cond_4

    return-void

    :cond_4
    invoke-virtual {v0}, Landroid/graphics/Bitmap;->getWidth()I

    move-result v1

    invoke-virtual {v0}, Landroid/graphics/Bitmap;->getHeight()I

    move-result v2

    const/high16 v3, 0x43800000    # 256.0f

    invoke-static {v1, v2}, Ljava/lang/Math;->max(II)I

    move-result v4

    int-to-float v4, v4

    div-float/2addr v3, v4

    int-to-float v1, v1

    mul-float/2addr v1, v3

    invoke-static {v1}, Ljava/lang/Math;->round(F)I

    move-result v1

    const/4 v4, 0x1

    invoke-static {v4, v1}, Ljava/lang/Math;->max(II)I

    move-result v1

    const/16 v5, 0x100

    invoke-static {v5, v1}, Ljava/lang/Math;->min(II)I

    move-result v1

    int-to-float v2, v2

    mul-float/2addr v2, v3

    invoke-static {v2}, Ljava/lang/Math;->round(F)I

    move-result v2

    invoke-static {v4, v2}, Ljava/lang/Math;->max(II)I

    move-result v2

    invoke-static {v5, v2}, Ljava/lang/Math;->min(II)I

    move-result v2

    invoke-static {v0, v1, v2, v4}, Landroid/graphics/Bitmap;->createScaledBitmap(Landroid/graphics/Bitmap;IIZ)Landroid/graphics/Bitmap;

    move-result-object v1

    if-eq v1, v0, :cond_6

    invoke-virtual {v0}, Landroid/graphics/Bitmap;->recycle()V

    goto :goto_1

    :cond_6
    :goto_1
    invoke-virtual {p0, v1}, Landroid/hardware/camera2/DngCreator;->setThumbnail(Landroid/graphics/Bitmap;)Landroid/hardware/camera2/DngCreator;

    invoke-virtual {v1}, Landroid/graphics/Bitmap;->recycle()V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    goto :goto_2

    :catchall_0
    move-exception v0

    const-string v1, "Storage"

    const-string v2, "embedPreviewThumb failed"

    invoke-static {v1, v2, v0}, Lcom/android/camera/log/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)V

    :cond_5
    :goto_2
    return-void
.end method
"""
    p.write_text(txt + helper)
    print("Patched l7/A.smali (DNG SubIFD[0] thumbnail + Xiaomi Ultra RAW description)")

def place_centered_rgba(canvas_sz: int, layer: Image.Image, target_sz: int) -> Image.Image:
    canvas = Image.new("RGBA", (canvas_sz, canvas_sz), (0, 0, 0, 0))
    scaled = layer.resize((target_sz, target_sz), Image.Resampling.LANCZOS)
    off = (canvas_sz - target_sz) // 2
    if off >= 0:
        canvas.alpha_composite(scaled, (off, off))
    else:
        crop_off = -off
        sb = scaled.getbbox()
        assert sb and sb[0] >= crop_off and sb[1] >= crop_off and sb[2] <= crop_off + canvas_sz and sb[3] <= crop_off + canvas_sz, f"Clipped: {sb}"
        cropped = scaled.crop((crop_off, crop_off, crop_off + canvas_sz, crop_off + canvas_sz))
        canvas.alpha_composite(cropped, (0, 0))
    return canvas

def port_coloros_icons():
    if not (ICON_SRC / "recbg.png").exists() and (APKTOOL_DIR / "res/mipmap-anydpi-v26/fja.xml").exists():
        print("ColorOS adaptive icons already staged in apktool_68/res/mipmap-*")
        return
    s_fg, s_mono = 0.96, 1.524
    recbg = Image.open(ICON_SRC / "recbg.png").convert("RGBA")
    recfg = Image.open(ICON_SRC / "recfg.png").convert("RGBA")
    mono = Image.open(ICON_SRC / "monochrome.png").convert("RGBA")
    res_dir = APKTOOL_DIR / "res"
    adaptive = {"mipmap-xhdpi": (216, 144), "mipmap-xxhdpi": (324, 216), "mipmap-xxxhdpi": (432, 288)}
    legacy = {"mipmap-xhdpi": 235, "mipmap-xxhdpi": 470, "mipmap-xxxhdpi": 705}
    for folder, (canvas_sz, inner_sz) in adaptive.items():
        od = res_dir / folder
        od.mkdir(parents=True, exist_ok=True)
        recbg.resize((canvas_sz, canvas_sz), Image.Resampling.LANCZOS).save(od / "fja_bg.png", "PNG")
        place_centered_rgba(canvas_sz, recfg, round(inner_sz * s_fg)).save(od / "fja_fg.png", "PNG")
        place_centered_rgba(canvas_sz, mono, round(inner_sz * s_mono)).save(od / "fja_mono.png", "PNG")
        lsz = legacy[folder]
        leg_bg = recbg.resize((lsz, lsz), Image.Resampling.LANCZOS)
        leg_fg_sz = round(lsz * s_fg)
        leg_fg = recfg.resize((leg_fg_sz, leg_fg_sz), Image.Resampling.LANCZOS)
        leg_off = (lsz - leg_fg_sz) // 2
        leg_bg.alpha_composite(leg_fg, (leg_off, leg_off))
        leg_bg.convert("RGB").save(od / "fja.webp", "WEBP", lossless=True)
    anydpi = res_dir / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    (anydpi / "fja.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@mipmap/fja_bg" />\n'
        '    <foreground android:drawable="@mipmap/fja_fg" />\n'
        '    <monochrome android:drawable="@mipmap/fja_mono" />\n'
        '</adaptive-icon>\n'
    )
    mf_path = APKTOOL_DIR / "AndroidManifest.xml"
    mf = mf_path.read_text()
    if 'android:roundIcon="@mipmap/fja"' not in mf:
        mf_new, cnt = re.subn(r'(android:icon="@mipmap/fja")', r'\1 android:roundIcon="@mipmap/fja"', mf, count=1)
        assert cnt == 1, "Failed to inject android:roundIcon into AndroidManifest.xml"
        mf_path.write_text(mf_new)
    print("Ported ColorOS 17 Classic & Flux adaptive icons (fja, S_FG=0.96, S_MONO=1.524)")

def assemble_and_sign(dex_only=False, dex_targets=("classes", "classes3")):
    # 1. Reassemble patched dexes
    rebuilt_dex = {}
    for dname in dex_targets:
        dex_file = f"{dname}.dex"
        out_dex = OUT_DIR / dex_file
        run([str(TOOLS / "smali"), "a", "--api", "35", "-o", str(out_dex), str(SMALI_DIR / dname)])
        shutil.copy2(out_dex, APKTOOL_DIR / dex_file)
        rebuilt_dex[dex_file] = out_dex

    repacked_apk = OUT_DIR / "MiuiCamera_68_repacked.apk"
    if dex_only and repacked_apk.exists():
        # Fast DEX swap into existing repacked APK (preserves rebuilt resources, icons, and 57 mirrored obfu_res)
        tmp_apk = OUT_DIR / "MiuiCamera_68_repacked_new.apk"
        with zipfile.ZipFile(repacked_apk, "r") as zin, zipfile.ZipFile(tmp_apk, "w") as zout:
            for info in zin.infolist():
                if info.filename in rebuilt_dex:
                    data = rebuilt_dex[info.filename].read_bytes()
                else:
                    data = zin.read(info.filename)
                zi = zipfile.ZipInfo(info.filename)
                zi.date_time = info.date_time
                zi.external_attr = info.external_attr
                zi.compress_type = zipfile.ZIP_STORED if info.filename.endswith((".so", ".dex", ".arsc")) else info.compress_type
                zout.writestr(zi, data, compress_type=zi.compress_type)
        tmp_apk.replace(repacked_apk)
        print(f"Fast DEX-only repack updated {sorted(rebuilt_dex.keys())}")
    else:
        # 2. Rebuild APK with apktool 2.11.1 (uses its built-in patched aapt2 supporting $-prefixed inline drawables)
        unsigned_apk = OUT_DIR / "MiuiCamera_68_unsigned.apk"
        run(["java", "-jar", str(P / "tools/apktool_2.11.1.jar"), "b", "-o", str(unsigned_apk), str(APKTOOL_DIR)])

        # 2b. Map all 57 assets/obfu_res/<orig_path> -> assets/obfu_res/<new_path> so encrypted Leica icons load 100% natively!
        def parse_res_paths(apk_path):
            r = subprocess.run([str(TOOLS / "aapt2"), "dump", "resources", str(apk_path)], capture_output=True, text=True, check=True)
            res_map = {}
            cur_id = None
            for line in r.stdout.splitlines():
                m1 = re.match(r'\s*resource\s+(0x[0-9a-fA-F]+)\s+\S+', line)
                if m1:
                    cur_id = m1.group(1).lower()
                elif cur_id:
                    m2 = re.search(r'\(file\)\s+(res/\S+)', line)
                    if m2:
                        res_map.setdefault(cur_id, []).append(m2.group(1))
            return res_map

        orig_rmap = parse_res_paths(ORIG_APK)
        new_rmap = parse_res_paths(unsigned_apk)
        extra_obfu = {}
        with zipfile.ZipFile(ORIG_APK, "r") as zorig:
            orig_obfu = {n[len("assets/obfu_res/"):]: zorig.read(n) for n in zorig.namelist() if n.startswith("assets/obfu_res/")}
        for rid, orig_paths in orig_rmap.items():
            for op in orig_paths:
                if op in orig_obfu and rid in new_rmap:
                    for np in new_rmap[rid]:
                        target_name = f"assets/obfu_res/{np}"
                        if target_name not in extra_obfu:
                            extra_obfu[target_name] = orig_obfu[op]
        print(f"Mapped {len(extra_obfu)} encrypted obfu_res paths to rebuilt res/ paths")

        # 3. Verify compression of .so, .dex, resources.arsc & repack clean so all .so & .dex & resources.arsc are STORED!
        written_names = set()
        with zipfile.ZipFile(unsigned_apk, "r") as zin, zipfile.ZipFile(repacked_apk, "w") as zout:
            for info in zin.infolist():
                if info.filename.startswith("META-INF/") and (info.filename.endswith((".SF", ".RSA", ".DSA", ".EC")) or info.filename == "META-INF/MANIFEST.MF"):
                    continue
                data = zin.read(info.filename)
                zi = zipfile.ZipInfo(info.filename)
                zi.date_time = (2009, 1, 1, 0, 0, 0)
                zi.external_attr = info.external_attr
                if (info.filename.endswith((".so", ".dex", ".arsc")) or info.compress_type == zipfile.ZIP_STORED):
                    zi.compress_type = zipfile.ZIP_STORED
                else:
                    zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data, compress_type=zi.compress_type)
                written_names.add(info.filename)
            for ename, edata in sorted(extra_obfu.items()):
                if ename not in written_names:
                    zi = zipfile.ZipInfo(ename)
                    zi.date_time = (2009, 1, 1, 0, 0, 0)
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    zout.writestr(zi, edata, compress_type=zipfile.ZIP_DEFLATED)

    # 4. 16KB zipalign
    aligned_apk = OUT_DIR / "MiuiCamera_68_aligned.apk"
    run([str(TOOLS / "zipalign"), "-f", "-P", "16", "4", str(repacked_apk), str(aligned_apk)])
    run([str(TOOLS / "zipalign"), "-c", "-P", "16", "4", str(aligned_apk)])

    # 5. Sign V2+V3 (NO v1, NO v4/.idsig!) with Project1 release key
    final_apk = OUT_DIR / "MiuiCamera.apk"
    run([
        str(TOOLS / "apksigner"), "sign",
        "--ks", str(os.environ.get("CAM68_KEYSTORE", str(P / "keys/release.p12"))),
        "--ks-type", "PKCS12",
        "--ks-key-alias", os.environ.get("CAM68_KEY_ALIAS", "release"),
        "--ks-pass", f"file:{os.environ.get('CAM68_KEY_PASS_FILE', str(P / 'keys/release.pass'))}",
        "--v1-signing-enabled", "false",
        "--v2-signing-enabled", "true",
        "--v3-signing-enabled", "true",
        "--v4-signing-enabled", "false",
        "--out", str(final_apk),
        str(aligned_apk),
    ])
    run([str(TOOLS / "apksigner"), "verify", "--verbose", "--print-certs", str(final_apk)])
    print(f"SUCCESS: Built {final_apk} ({final_apk.stat().st_size:,} B)")

def patch_watermark_model():
    # 1. classes2/bv/a.smali: fallback "XIAOMI PHONE" -> "Xiaomi 15" when ro.product.marketname is empty
    p1 = SMALI_DIR / "classes2/bv/a.smali"
    t1 = p1.read_text()
    if 'const-string v1, "XIAOMI PHONE"' in t1:
        p1.write_text(t1.replace('const-string v1, "XIAOMI PHONE"', 'const-string v1, "Xiaomi 15"', 1))
        print("Patched classes2/bv/a.smali (watermark marketname -> Xiaomi 15)")
    else:
        print("classes2/bv/a.smali already patched")

    # 2. classes3/Pe/c.smali: fallback Build.MODEL ("PLZ110" on ColorOS) -> "Xiaomi 15" for LPe/c;->h
    p2 = SMALI_DIR / "classes3/Pe/c.smali"
    t2 = p2.read_text()
    old_blk = (
        '    sget-object v0, Landroid/os/Build;->MODEL:Ljava/lang/String;\n'
        '\n'
        '    const-string/jumbo v3, "ro.product.marketname"\n'
    )
    new_blk = (
        '    const-string v0, "Xiaomi 15"\n'
        '\n'
        '    const-string/jumbo v3, "ro.product.marketname"\n'
    )
    if old_blk in t2:
        p2.write_text(t2.replace(old_blk, new_blk, 1))
        print("Patched classes3/Pe/c.smali (LPe/c;->h fallback -> Xiaomi 15)")
    else:
        print("classes3/Pe/c.smali already patched")

def patch_cta_clean_flash():
    # Force LTh/c;->c()Z -> true (6.8 equivalent of libNyako_hook_default ei.c.c) so clean flash never stalls on MIUI CTA
    p = SMALI_DIR / "classes5/Th/c.smali"
    t = p.read_text()
    old = (
        '.method public static c()Z\n'
        '    .registers 1\n'
        '\n'
        '    invoke-static {}, LTh/c;->b()LTh/b;\n'
        '\n'
        '    move-result-object v0\n'
        '\n'
        '    invoke-virtual {v0}, LTh/b;->c()Z\n'
        '\n'
        '    move-result v0\n'
        '\n'
        '    return v0\n'
        '.end method'
    )
    new = (
        '.method public static c()Z\n'
        '    .registers 1\n'
        '\n'
        '    const/4 v0, 0x1\n'
        '\n'
        '    return v0\n'
        '.end method'
    )
    if old in t:
        p.write_text(t.replace(old, new, 1))
        print("Patched classes5/Th/c.smali (CTA c()Z -> true for clean flash)")
    else:
        print("classes5/Th/c.smali already patched")

def patch_coloros_gallery():
    # 1. AndroidManifest.xml: add com.coloros.gallery3d to <queries> for Android 17 package visibility
    mf_path = APKTOOL_DIR / "AndroidManifest.xml"
    mf = mf_path.read_text()
    if 'android:name="com.coloros.gallery3d"' not in mf:
        target = '<package android:name="com.miui.gallery"/>'
        assert target in mf, "Failed to find com.miui.gallery in AndroidManifest.xml <queries>"
        mf = mf.replace(target, target + '\n        <package android:name="com.coloros.gallery3d"/>', 1)
        mf_path.write_text(mf)
        print("Patched AndroidManifest.xml (<queries> += com.coloros.gallery3d)")
    else:
        print("AndroidManifest.xml <queries> already has com.coloros.gallery3d")

    # 2. classes/E1/X3.smali: target com.coloros.gallery3d directly with REVIEW + explicit MIME + FLAG_GRANT_READ_URI_PERMISSION
    p_x3 = SMALI_DIR / "classes/E1/X3.smali"
    t_x3 = p_x3.read_text()
    old_x3 = (
        '    if-eqz v1, :cond_39\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    const-string v5, "com.android.camera.action.SPILIT_SCREEN_REVIEW"\n'
        '\n'
        '    invoke-direct {v1, v5, p2}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    const p2, 0x10009000\n'
        '\n'
        '    invoke-virtual {v1, p2}, Landroid/content/Intent;->setFlags(I)Landroid/content/Intent;\n'
        '\n'
        '    goto :goto_45\n'
        '\n'
        '    :cond_39\n'
        '    new-array v1, v4, [Ljava/lang/Object;\n'
        '\n'
        '    const-string v6, "gotoGallery: com.android.camera.action.REVIEW"\n'
        '\n'
        '    invoke-static {v3, v6, v1}, Lcom/android/camera/log/Log;->d(Ljava/lang/String;Ljava/lang/String;[Ljava/lang/Object;)V\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v5, p2}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    :goto_45\n'
        '    const-string p2, "com.miui.gallery"\n'
        '\n'
        '    invoke-virtual {v1, p2}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;'
    )
    new_x3 = (
        '    if-eqz v1, :cond_39\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v5, p2}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    const v6, 0x10009000\n'
        '\n'
        '    invoke-virtual {v1, v6}, Landroid/content/Intent;->setFlags(I)Landroid/content/Intent;\n'
        '\n'
        '    goto :goto_45\n'
        '\n'
        '    :cond_39\n'
        '    new-array v1, v4, [Ljava/lang/Object;\n'
        '\n'
        '    const-string v6, "gotoGallery: com.android.camera.action.REVIEW"\n'
        '\n'
        '    invoke-static {v3, v6, v1}, Lcom/android/camera/log/Log;->d(Ljava/lang/String;Ljava/lang/String;[Ljava/lang/Object;)V\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v5, p2}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    :goto_45\n'
        '    if-eqz p1, :cond_dada_x3_img\n'
        '\n'
        '    iget-boolean v6, p1, LE1/k5;->h:Z\n'
        '\n'
        '    if-eqz v6, :cond_dada_x3_img\n'
        '\n'
        '    const-string v6, "video/*"\n'
        '\n'
        '    goto :goto_dada_x3_mime\n'
        '\n'
        '    :cond_dada_x3_img\n'
        '    const-string v6, "image/*"\n'
        '\n'
        '    :goto_dada_x3_mime\n'
        '    invoke-virtual {v1, p2, v6}, Landroid/content/Intent;->setDataAndType(Landroid/net/Uri;Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    const-string p2, "com.coloros.gallery3d"\n'
        '\n'
        '    invoke-virtual {v1, p2}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    invoke-virtual {v1, v2}, Landroid/content/Intent;->addFlags(I)Landroid/content/Intent;'
    )
    if old_x3 in t_x3:
        p_x3.write_text(t_x3.replace(old_x3, new_x3, 1))
        print("Patched classes/E1/X3.smali (direct REVIEW -> com.coloros.gallery3d)")
    else:
        assert "com.coloros.gallery3d" in t_x3, "Failed to match E1/X3.smali"
        print("classes/E1/X3.smali already patched")

    # 3. classes/E1/s2.smali: replace dead com.miui.gallery.action.BIND_SERVICE with one-shot ColorOS Gallery pre-warm
    p_s2 = SMALI_DIR / "classes/E1/s2.smali"
    t_s2 = p_s2.read_text()
    old_s2 = (
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    const-string v4, "com.miui.gallery.action.BIND_SERVICE"\n'
        '\n'
        '    invoke-direct {v1, v4}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V\n'
        '\n'
        '    const-string v4, "com.miui.gallery"\n'
        '\n'
        '    invoke-virtual {v1, v4}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    const-string/jumbo v4, "source"\n'
        '\n'
        '    invoke-virtual {v2}, Landroid/content/Context;->getPackageName()Ljava/lang/String;\n'
        '\n'
        '    move-result-object v2\n'
        '\n'
        '    invoke-virtual {v1, v4, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    invoke-static {}, Lcom/xiaomi/camera/basic/Global;->getContext()Landroid/content/Context;\n'
        '\n'
        '    move-result-object v2\n'
        '\n'
        '    iget-object v4, v0, LE1/X3;->f:LE1/X3$a;\n'
        '\n'
        '    const/4 v6, 0x5\n'
        '\n'
        '    invoke-virtual {v2, v1, v4, v6}, Landroid/content/Context;->bindService(Landroid/content/Intent;Landroid/content/ServiceConnection;I)Z\n'
        '\n'
        '    iput-boolean v3, v0, LE1/X3;->c:Z'
    )
    new_s2 = (
        '    invoke-static {}, Lcom/xiaomi/camera/basic/Global;->getContext()Landroid/content/Context;\n'
        '\n'
        '    move-result-object v2\n'
        '\n'
        '    invoke-virtual {v2}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;\n'
        '\n'
        '    move-result-object v2\n'
        '\n'
        '    const-string v4, "com.oppo.gallery3d.open.provider"\n'
        '\n'
        '    invoke-virtual {v2, v4}, Landroid/content/ContentResolver;->acquireUnstableContentProviderClient(Ljava/lang/String;)Landroid/content/ContentProviderClient;\n'
        '\n'
        '    move-result-object v2\n'
        '\n'
        '    if-eqz v2, :cond_4eb\n'
        '\n'
        '    invoke-virtual {v2}, Landroid/content/ContentProviderClient;->close()V'
    )
    if old_s2 in t_s2:
        p_s2.write_text(t_s2.replace(old_s2, new_s2, 1))
        print("Patched classes/E1/s2.smali (one-shot ColorOS Gallery pre-warm via GalleryOpenProvider)")
    else:
        assert "com.oppo.gallery3d.open.provider" in t_s2, "Failed to match E1/s2.smali"
        print("classes/E1/s2.smali already patched")

    # 4. classes/com/android/camera/Camera.smali: empty-thumbnail gallery launch -> com.coloros.gallery3d MAIN
    p_cam = SMALI_DIR / "classes/com/android/camera/Camera.smali"
    t_cam = p_cam.read_text()
    old_cam = (
        '    const-string v1, "gotoGallery: no gallery"\n'
        '\n'
        '    const-string v2, "com.miui.gallery"'
    )
    new_cam = (
        '    const-string v1, "gotoGallery: no gallery"\n'
        '\n'
        '    const-string v2, "com.coloros.gallery3d"'
    )
    if old_cam in t_cam:
        t_cam = t_cam.replace(old_cam, new_cam, 1)
        t_cam = t_cam.replace('const-string v3, "com.miui.gallery.action.VIEW_EMPTY_PHOTO"', 'const-string v3, "android.intent.action.MAIN"', 1)
        p_cam.write_text(t_cam)
        print("Patched classes/com/android/camera/Camera.smali (empty gallery fallback -> com.coloros.gallery3d)")
    else:
        assert 'const-string v2, "com.coloros.gallery3d"' in t_cam, "Failed to match Camera.smali"
        print("classes/com/android/camera/Camera.smali already patched")

    # 5. classes8/Qm/g.smali: target com.coloros.gallery3d directly with REVIEW + MIME + FLAG_GRANT_READ_URI_PERMISSION
    p_qg = SMALI_DIR / "classes8/Qm/g.smali"
    t_qg = p_qg.read_text()
    old_qg = (
        '    if-eqz v1, :cond_37\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    const-string v4, "com.android.camera.action.SPILIT_SCREEN_REVIEW"\n'
        '\n'
        '    invoke-direct {v1, v4, p3}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    const p3, 0x10009000\n'
        '\n'
        '    invoke-virtual {v1, p3}, Landroid/content/Intent;->setFlags(I)Landroid/content/Intent;\n'
        '\n'
        '    goto :goto_45\n'
        '\n'
        '    :cond_37\n'
        '    new-array v1, v3, [Ljava/lang/Object;\n'
        '\n'
        '    const-string v5, "GalleryHelper"\n'
        '\n'
        '    const-string v6, "gotoGallery: com.android.camera.action.REVIEW"\n'
        '\n'
        '    invoke-static {v5, v6, v1}, Lcom/android/camera/log/Log;->d(Ljava/lang/String;Ljava/lang/String;[Ljava/lang/Object;)V\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v4, p3}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    :goto_45\n'
        '    const-string p3, "com.miui.gallery"\n'
        '\n'
        '    invoke-virtual {v1, p3}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;'
    )
    new_qg = (
        '    if-eqz v1, :cond_37\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v4, p3}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    const v5, 0x10009000\n'
        '\n'
        '    invoke-virtual {v1, v5}, Landroid/content/Intent;->setFlags(I)Landroid/content/Intent;\n'
        '\n'
        '    goto :goto_45\n'
        '\n'
        '    :cond_37\n'
        '    new-array v1, v3, [Ljava/lang/Object;\n'
        '\n'
        '    const-string v5, "GalleryHelper"\n'
        '\n'
        '    const-string v6, "gotoGallery: com.android.camera.action.REVIEW"\n'
        '\n'
        '    invoke-static {v5, v6, v1}, Lcom/android/camera/log/Log;->d(Ljava/lang/String;Ljava/lang/String;[Ljava/lang/Object;)V\n'
        '\n'
        '    new-instance v1, Landroid/content/Intent;\n'
        '\n'
        '    invoke-direct {v1, v4, p3}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V\n'
        '\n'
        '    :goto_45\n'
        '    if-eqz p2, :cond_dada_qg_img\n'
        '\n'
        '    iget-boolean v5, p2, LE1/k5;->h:Z\n'
        '\n'
        '    if-eqz v5, :cond_dada_qg_img\n'
        '\n'
        '    const-string v5, "video/*"\n'
        '\n'
        '    goto :goto_dada_qg_mime\n'
        '\n'
        '    :cond_dada_qg_img\n'
        '    const-string v5, "image/*"\n'
        '\n'
        '    :goto_dada_qg_mime\n'
        '    invoke-virtual {v1, p3, v5}, Landroid/content/Intent;->setDataAndType(Landroid/net/Uri;Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    const-string p3, "com.coloros.gallery3d"\n'
        '\n'
        '    invoke-virtual {v1, p3}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    invoke-virtual {v1, v2}, Landroid/content/Intent;->addFlags(I)Landroid/content/Intent;'
    )
    if old_qg in t_qg:
        p_qg.write_text(t_qg.replace(old_qg, new_qg, 1))
        print("Patched classes8/Qm/g.smali (direct REVIEW -> com.coloros.gallery3d)")
    else:
        assert "com.coloros.gallery3d" in t_qg, "Failed to match Qm/g.smali"
        print("classes8/Qm/g.smali already patched")

    # 6. classes8/Qm/d.smali: one-shot ColorOS Gallery pre-warm
    p_qd = SMALI_DIR / "classes8/Qm/d.smali"
    t_qd = p_qd.read_text()
    old_qd = (
        '    new-instance p1, Landroid/content/Intent;\n'
        '\n'
        '    const-string v1, "com.miui.gallery.action.BIND_SERVICE"\n'
        '\n'
        '    invoke-direct {p1, v1}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V\n'
        '\n'
        '    const-string v1, "com.miui.gallery"\n'
        '\n'
        '    invoke-virtual {p1, v1}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    const-string v1, "source"\n'
        '\n'
        '    invoke-virtual {v0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;\n'
        '\n'
        '    move-result-object v4\n'
        '\n'
        '    invoke-virtual {p1, v1, v4}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;\n'
        '\n'
        '    iget-object v1, p0, LQm/g;->d:LQm/e;\n'
        '\n'
        '    invoke-virtual {v0, p1, v1, v3}, Landroid/content/Context;->bindService(Landroid/content/Intent;Landroid/content/ServiceConnection;I)Z\n'
        '\n'
        '    iput-boolean v3, p0, LQm/g;->c:Z'
    )
    new_qd = (
        '    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;\n'
        '\n'
        '    move-result-object p1\n'
        '\n'
        '    const-string v1, "com.oppo.gallery3d.open.provider"\n'
        '\n'
        '    invoke-virtual {p1, v1}, Landroid/content/ContentResolver;->acquireUnstableContentProviderClient(Ljava/lang/String;)Landroid/content/ContentProviderClient;\n'
        '\n'
        '    move-result-object p1\n'
        '\n'
        '    if-eqz p1, :cond_75\n'
        '\n'
        '    invoke-virtual {p1}, Landroid/content/ContentProviderClient;->close()V'
    )
    if old_qd in t_qd:
        p_qd.write_text(t_qd.replace(old_qd, new_qd, 1))
        print("Patched classes8/Qm/d.smali (one-shot ColorOS Gallery pre-warm)")
    else:
        assert "com.oppo.gallery3d.open.provider" in t_qd, "Failed to match Qm/d.smali"
        print("classes8/Qm/d.smali already patched")

    # 7. classes8/Ym/a$c.smali: empty gallery fallback -> com.coloros.gallery3d
    p_ym = SMALI_DIR / "classes8/Ym/a$c.smali"
    t_ym = p_ym.read_text()
    if 'const-string v0, "com.miui.gallery"' in t_ym:
        p_ym.write_text(t_ym.replace('const-string v0, "com.miui.gallery"', 'const-string v0, "com.coloros.gallery3d"', 1))
        print("Patched classes8/Ym/a$c.smali (empty gallery fallback -> com.coloros.gallery3d)")
    else:
        print("classes8/Ym/a$c.smali already patched")

def patch_720p_24_60():
    # 1. classes/r2/h0.smali: expose 720p24fps (0x518 / "5,24") and 720p60fps (0x53c / "5,60")
    p_h0 = SMALI_DIR / "classes/r2/h0.smali"
    t_h0 = p_h0.read_text()
    if ":sswitch_dada_720_24" not in t_h0:
        old_q_case = (
            '    :sswitch_c4\n'
            '    sget p0, LRh/b;->ic_config_720p_30:I'
        )
        new_q_case = (
            '    :sswitch_dada_720_60\n'
            '    sget p0, LRh/b;->ic_config_720p_30:I\n'
            '\n'
            '    invoke-static {}, Lcom/xiaomi/camera/basic/Global;->getApplication()Landroid/app/Application;\n'
            '\n'
            '    move-result-object v1\n'
            '\n'
            '    sget v2, LRh/e;->pref_video_quality_entry_720p:I\n'
            '\n'
            '    filled-new-array {v0}, [Ljava/lang/Object;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    invoke-virtual {v1, v2, v0}, Landroid/content/Context;->getString(I[Ljava/lang/Object;)Ljava/lang/String;\n'
            '\n'
            '    move-result-object v2\n'
            '\n'
            '    const-string v0, "5,60"\n'
            '\n'
            '    goto/16 :goto_23\n'
            '\n'
            '    :sswitch_dada_720_24\n'
            '    sget p0, LRh/b;->ic_config_720p_30:I\n'
            '\n'
            '    invoke-static {}, Lcom/xiaomi/camera/basic/Global;->getApplication()Landroid/app/Application;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    sget v1, LRh/e;->pref_video_quality_entry_720p:I\n'
            '\n'
            '    const/16 v2, 0x18\n'
            '\n'
            '    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n'
            '\n'
            '    move-result-object v2\n'
            '\n'
            '    filled-new-array {v2}, [Ljava/lang/Object;\n'
            '\n'
            '    move-result-object v2\n'
            '\n'
            '    invoke-virtual {v0, v1, v2}, Landroid/content/Context;->getString(I[Ljava/lang/Object;)Ljava/lang/String;\n'
            '\n'
            '    move-result-object v2\n'
            '\n'
            '    const-string v0, "5,24"\n'
            '\n'
            '    goto/16 :goto_23\n'
            '\n'
            '    :sswitch_c4\n'
            '    sget p0, LRh/b;->ic_config_720p_30:I'
        )
        assert old_q_case in t_h0, "Failed to match r2/h0.smali q() :sswitch_c4"
        t_h0 = t_h0.replace(old_q_case, new_q_case, 1)

        old_q_tbl = (
            '    :sswitch_data_fc\n'
            '    .sparse-switch\n'
            '        0x51e -> :sswitch_c4'
        )
        new_q_tbl = (
            '    :sswitch_data_fc\n'
            '    .sparse-switch\n'
            '        0x518 -> :sswitch_dada_720_24\n'
            '        0x51e -> :sswitch_c4\n'
            '        0x53c -> :sswitch_dada_720_60'
        )
        assert old_q_tbl in t_h0, "Failed to match r2/h0.smali :sswitch_data_fc"
        t_h0 = t_h0.replace(old_q_tbl, new_q_tbl, 1)

        old_m_720 = (
            '    :cond_17\n'
            '    const/16 v0, 0x51e\n'
            '\n'
            '    invoke-static {v0, p3, p4}, Lr2/h0;->p(ILr2/p1$a;Ljava/util/List;)Z\n'
            '\n'
            '    move-result v1\n'
            '\n'
            '    if-eqz v1, :cond_26\n'
            '\n'
            '    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n'
            '\n'
            '    :cond_26\n'
            '    :goto_26'
        )
        new_m_720 = (
            '    :cond_17\n'
            '    const/16 v0, 0x518\n'
            '\n'
            '    invoke-static {v0, p3, p4}, Lr2/h0;->p(ILr2/p1$a;Ljava/util/List;)Z\n'
            '\n'
            '    move-result v3\n'
            '\n'
            '    if-eqz v3, :cond_dada_720_30\n'
            '\n'
            '    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n'
            '\n'
            '    :cond_dada_720_30\n'
            '    const/16 v0, 0x51e\n'
            '\n'
            '    invoke-static {v0, p3, p4}, Lr2/h0;->p(ILr2/p1$a;Ljava/util/List;)Z\n'
            '\n'
            '    move-result v3\n'
            '\n'
            '    if-eqz v3, :cond_dada_720_60\n'
            '\n'
            '    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n'
            '\n'
            '    :cond_dada_720_60\n'
            '    const/16 v0, 0x53c\n'
            '\n'
            '    invoke-static {v0, p3, p4}, Lr2/h0;->p(ILr2/p1$a;Ljava/util/List;)Z\n'
            '\n'
            '    move-result v3\n'
            '\n'
            '    if-eqz v3, :cond_26\n'
            '\n'
            '    invoke-static {v1, v2, p6}, Lr2/h0;->J(IILl9/g;)Z\n'
            '\n'
            '    move-result v3\n'
            '\n'
            '    if-eqz v3, :cond_26\n'
            '\n'
            '    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n'
            '\n'
            '    :cond_26\n'
            '    :goto_26'
        )
        assert old_m_720 in t_h0, "Failed to match r2/h0.smali m() 720p block"
        t_h0 = t_h0.replace(old_m_720, new_m_720, 1)
        p_h0.write_text(t_h0)
        print("Patched classes/r2/h0.smali (added 720p24fps 0x518 and 720p60fps 0x53c)")
    else:
        print("classes/r2/h0.smali already patched for 720p24/60")

    # 2. classes/com/android/camera/data/data/g.smali: enable Video SAT for "5,24" and "5,60"
    p_dg = SMALI_DIR / "classes/com/android/camera/data/data/g.smali"
    t_dg = p_dg.read_text()
    if ":sswitch_dada_5_24" not in t_dg:
        old_g_case = (
            '    :sswitch_18f\n'
            '    const-string v1, "6,60"'
        )
        new_g_case = (
            '    :sswitch_dada_5_60\n'
            '    const-string v1, "5,60"\n'
            '\n'
            '    invoke-virtual {p1, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n'
            '\n'
            '    move-result v1\n'
            '\n'
            '    if-nez v1, :cond_198\n'
            '\n'
            '    goto :goto_1cc\n'
            '\n'
            '    :sswitch_dada_5_24\n'
            '    const-string v1, "5,24"\n'
            '\n'
            '    invoke-virtual {p1, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n'
            '\n'
            '    move-result v1\n'
            '\n'
            '    if-nez v1, :cond_1c0\n'
            '\n'
            '    goto :goto_1cc\n'
            '\n'
            '    :sswitch_18f\n'
            '    const-string v1, "6,60"'
        )
        assert old_g_case in t_dg, "Failed to match data/g.smali :sswitch_18f"
        t_dg = t_dg.replace(old_g_case, new_g_case, 1)

        old_g_tbl = (
            '        0x17e91e -> :sswitch_19a\n'
            '        0x1937f0 -> :sswitch_18f'
        )
        new_g_tbl = (
            '        0x17e91e -> :sswitch_19a\n'
            '        0x18c319 -> :sswitch_dada_5_24\n'
            '        0x18c391 -> :sswitch_dada_5_60\n'
            '        0x1937f0 -> :sswitch_18f'
        )
        assert old_g_tbl in t_dg, "Failed to match data/g.smali :sswitch_data_23a"
        t_dg = t_dg.replace(old_g_tbl, new_g_tbl, 1)
        p_dg.write_text(t_dg)
        print("Patched classes/com/android/camera/data/data/g.smali (Video SAT for 5,24 and 5,60)")
    else:
        print("classes/com/android/camera/data/data/g.smali already patched for 720p24/60")

def patch_legendary_luts():
    # classes/com/android/camera/features/mode/legendary/LegendaryModule.smali:
    # Map Essential Moments styles (M3 B&W Film, M10R CMOS Modern Vintage, M9 CCD Iconic CCD)
    # to built-in 64^3 Leica HaldCLUT PNGs (lut_l_ia, lut_l_chr, lut_l_brs) via EffectController
    # (live OpenGL RenderEngine LKu/d;->f preview) + MIVILutSaver/MIVIRenderTag (full-res MIVI 3.0 capture).
    p_lm = SMALI_DIR / "classes/com/android/camera/features/mode/legendary/LegendaryModule.smali"
    t_lm = p_lm.read_text()
    changed = False
    if ".method public updateFilter()V" not in t_lm:
        old_act = (
            '.method public onActive()V\n'
            '    .registers 1\n'
            '\n'
            '    invoke-super {p0}, Lcom/android/camera/module/Camera2Module;->onActive()V\n'
            '\n'
            '    return-void\n'
            '.end method'
        )
        new_act = (
            '.method public onActive()V\n'
            '    .registers 1\n'
            '\n'
            '    invoke-super {p0}, Lcom/android/camera/module/Camera2Module;->onActive()V\n'
            '\n'
            '    invoke-virtual {p0}, Lcom/android/camera/features/mode/legendary/LegendaryModule;->updateFilter()V\n'
            '\n'
            '    return-void\n'
            '.end method\n'
            '\n'
            '.method public onPause()V\n'
            '    .registers 3\n'
            '\n'
            '    invoke-static {}, Lcom/xiaomi/camera/effect/EffectController;->u()Lcom/xiaomi/camera/effect/EffectController;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    sget v1, Li3/b;->N:I\n'
            '\n'
            '    invoke-virtual {v0, v1}, Lcom/xiaomi/camera/effect/EffectController;->d0(I)V\n'
            '\n'
            '    invoke-super {p0}, Lcom/android/camera/module/Camera2Module;->onPause()V\n'
            '\n'
            '    return-void\n'
            '.end method\n'
            '\n'
            '.method public updateFilter()V\n'
            '    .registers 4\n'
            '\n'
            '    invoke-static {}, Lg2/a;->a()Lr2/l1;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    const-class v1, Lr2/B;\n'
            '\n'
            '    invoke-virtual {v0, v1}, LXh/b;->x(Ljava/lang/Class;)Ljava/lang/Object;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    check-cast v0, Lr2/B;\n'
            '\n'
            '    const/4 v1, 0x0\n'
            '\n'
            '    if-eqz v0, :cond_dada_leg_def\n'
            '\n'
            '    const/16 v2, 0x100\n'
            '\n'
            '    invoke-virtual {v0, v2}, Lcom/android/camera/data/data/c;->getComponentValue(I)Ljava/lang/String;\n'
            '\n'
            '    move-result-object v1\n'
            '\n'
            '    :cond_dada_leg_def\n'
            '    const-string v0, "M3"\n'
            '\n'
            '    invoke-static {v1, v0}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z\n'
            '\n'
            '    move-result v0\n'
            '\n'
            '    if-eqz v0, :cond_dada_leg_m9\n'
            '\n'
            '    const v0, 0x100fe\n'
            '\n'
            '    goto :goto_dada_leg_apply\n'
            '\n'
            '    :cond_dada_leg_m9\n'
            '    const-string v0, "M9"\n'
            '\n'
            '    invoke-static {v1, v0}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z\n'
            '\n'
            '    move-result v0\n'
            '\n'
            '    if-eqz v0, :cond_dada_leg_m10r\n'
            '\n'
            '    const v0, 0x100fc\n'
            '\n'
            '    goto :goto_dada_leg_apply\n'
            '\n'
            '    :cond_dada_leg_m10r\n'
            '    const v0, 0x100f8\n'
            '\n'
            '    :goto_dada_leg_apply\n'
            '    invoke-static {v0}, Lcom/xiaomi/camera/mivi/filter/MIVILutSaver;->saveLutByFilterId(I)V\n'
            '\n'
            '    iget-object v1, p0, Lcom/android/camera/module/v;->mCameraManager:Lk6/l;\n'
            '\n'
            '    if-eqz v1, :cond_dada_leg_ret\n'
            '\n'
            '    invoke-interface {v1}, Lk6/l;->K0()Ll9/l0;\n'
            '\n'
            '    move-result-object v1\n'
            '\n'
            '    if-eqz v1, :cond_dada_leg_ret\n'
            '\n'
            '    iget-object v1, p0, Lcom/android/camera/module/v;->mCallback:Lcom/android/camera/module/Y;\n'
            '\n'
            '    if-eqz v1, :cond_dada_leg_ret\n'
            '\n'
            '    const/16 v1, 0x64\n'
            '\n'
            '    invoke-virtual {p0, v0, v1}, Lcom/android/camera/module/Camera2Module;->updateFilter(II)V\n'
            '\n'
            '    :cond_dada_leg_ret\n'
            '    return-void\n'
            '.end method'
        )
        assert old_act in t_lm, "Failed to match LegendaryModule.smali onActive()"
        t_lm = t_lm.replace(old_act, new_act, 1)
        changed = True
    if ".method public onRenderEngineCreate()V" not in t_lm:
        re_methods = (
            '\n'
            '.method public onRenderEngineCreate()V\n'
            '    .registers 3\n'
            '\n'
            '    invoke-super {p0}, Lcom/android/camera/module/v;->onRenderEngineCreate()V\n'
            '\n'
            '    iget-object v0, p0, Lcom/android/camera/module/v;->mCallback:Lcom/android/camera/module/Y;\n'
            '\n'
            '    if-eqz v0, :cond_dada_re_done\n'
            '\n'
            '    invoke-interface {v0}, Lcom/android/camera/module/Y;->mi()LF8/l;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    if-eqz v0, :cond_dada_re_done\n'
            '\n'
            '    sget-object v1, LKu/d;->f:LKu/d;\n'
            '\n'
            '    invoke-virtual {v0, v1}, LF8/l;->Z0(LKu/d;)LTu/w;\n'
            '\n'
            '    invoke-virtual {p0}, Lcom/android/camera/features/mode/legendary/LegendaryModule;->updateFilter()V\n'
            '\n'
            '    :cond_dada_re_done\n'
            '    return-void\n'
            '.end method\n'
            '\n'
            '.method public onRenderEngineDestroy()V\n'
            '    .registers 3\n'
            '\n'
            '    invoke-super {p0}, Lcom/android/camera/module/v;->onRenderEngineDestroy()V\n'
            '\n'
            '    iget-object v0, p0, Lcom/android/camera/module/v;->mCallback:Lcom/android/camera/module/Y;\n'
            '\n'
            '    if-eqz v0, :cond_dada_red_done\n'
            '\n'
            '    invoke-interface {v0}, Lcom/android/camera/module/Y;->mi()LF8/l;\n'
            '\n'
            '    move-result-object v0\n'
            '\n'
            '    if-eqz v0, :cond_dada_red_done\n'
            '\n'
            '    sget-object v1, LKu/d;->f:LKu/d;\n'
            '\n'
            '    invoke-virtual {v0, v1}, LF8/l;->g1(LKu/d;)V\n'
            '\n'
            '    :cond_dada_red_done\n'
            '    return-void\n'
            '.end method\n'
        )
        t_lm = t_lm.rstrip() + "\n" + re_methods
        changed = True
    if changed:
        p_lm.write_text(t_lm)
        print("Patched classes/com/android/camera/features/mode/legendary/LegendaryModule.smali (M3/M10R/M9 Leica 3D LUTs + RenderEngine FILTER)")
    else:
        print("LegendaryModule.smali already patched (LUTs + RenderEngine FILTER)")


def patch_global_shutter_miku():
    """
    Task 3:
      1. Generate 4 luminous Miku shutter .webp assets (#86cecb brightened ~20% -> #a1e8e5)
         cloned from custom_shutter_red*.webp + add string "Miku" (0x7f14164a) & public IDs.
      2. Unify shutter preference key (pref_legend_shutter_button_type_key -> pref_shutter_button_type_key)
         so Shutter Style applies globally across all modes.
      3. Always include config item 0x10a (266 = Shutter Style) in swipe-down top menu (u2/u.smali U() & X())
         across all modes (Photo, Video, Front Selfie, Portrait, Pro, Dual Video, Essential Moments, etc.).
      4. Add "custom_shutter_miku" (Java hash -0xaba50da) everywhere "custom_shutter_red" is handled
         (j7/e.smali, A9/l.smali, A8/h.smali) and route all shooting modes to custom shutter rendering
         with clean Video recording start/stop stop-square transitions.
    """
    import numpy as np
    from PIL import Image

    MIKU_ICON_ID = "0x7f081123"
    MIKU_L2_ID   = "0x7f081124"
    MIKU_L3_ID   = "0x7f081125"
    MIKU_L45_ID  = "0x7f081126"
    MIKU_STR_ID  = "0x7f14164a"

    res_dir = APKTOOL_DIR / "res" / "drawable"

    def recolor_red_to_miku(img_rgba: Image.Image, preserve_neutral_ring: bool, lift_gamma: float, boost: float) -> Image.Image:
        arr = np.array(img_rgba.convert("RGBA"), dtype=np.float32)
        r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
        mx = np.maximum(np.maximum(r, g), b)
        mn = np.minimum(np.minimum(r, g), b)
        sat = np.where(mx > 1.0, (mx - mn) / np.maximum(mx, 1.0), 0.0)

        t = np.clip((r / 255.0) * boost, 0.0, 1.0)
        spec = np.clip(((g + b) * 0.5) / 255.0, 0.0, 1.0)
        t_lifted = np.power(t, lift_gamma)

        # Primary luminous Miku (#86cecb brightened ~20% -> #a1e8e5 = RGB(161, 232, 229))
        mr = 161.0 * t_lifted + 255.0 * spec * 0.30
        mg = 232.0 * t_lifted + 255.0 * spec * 0.30
        mb = 229.0 * t_lifted + 255.0 * spec * 0.30

        # Crisp luminous specular rim sheen toward #d4faf8 on top highlights
        hi = np.clip((t - 0.78) / 0.22, 0.0, 1.0)
        mr = mr + (212.0 - mr) * hi * 0.40
        mg = mg + (250.0 - mg) * hi * 0.40
        mb = mb + (248.0 - mb) * hi * 0.40

        if preserve_neutral_ring:
            blend = np.clip((sat - 0.15) / 0.20, 0.0, 1.0)
            out_r = r * (1.0 - blend) + mr * blend
            out_g = g * (1.0 - blend) + mg * blend
            out_b = b * (1.0 - blend) + mb * blend
        else:
            out_r, out_g, out_b = mr, mg, mb

        out = np.stack([
            np.clip(out_r, 0, 255),
            np.clip(out_g, 0, 255),
            np.clip(out_b, 0, 255),
            a,
        ], axis=-1).astype(np.uint8)
        return Image.fromarray(out, mode="RGBA")

    asset_specs = [
        ("custom_shutter_red.webp",    "custom_shutter_miku.webp",    True,  0.56, 1.15),
        ("custom_shutter_red_2.webp",  "custom_shutter_miku_2.webp",  False, 0.52, 1.18),
        ("custom_shutter_red_3.webp",  "custom_shutter_miku_3.webp",  False, 0.65, 1.08),
        ("custom_shutter_red_45.webp", "custom_shutter_miku_45.webp", False, 0.58, 1.18),
    ]
    for src_n, dst_n, keep_ring, gamma, boost in asset_specs:
        im = Image.open(res_dir / src_n)
        recolor_red_to_miku(im, keep_ring, gamma, boost).save(res_dir / dst_n, "WEBP", lossless=True, quality=100)

    # Save visual comparison preview on dark background
    screens_dir = W / "screens"
    screens_dir.mkdir(exist_ok=True)
    bg = Image.new("RGBA", (500, 260), (15, 15, 15, 255))
    base_ring = Image.open(res_dir / "custom_shutter_gold_1.webp").convert("RGBA")
    for col, prefix in [(0, "red"), (1, "miku")]:
        comp = Image.new("RGBA", (216, 216), (0, 0, 0, 0))
        comp.alpha_composite(base_ring)
        for suf in ["_2", "_3", "_45"]:
            comp.alpha_composite(Image.open(res_dir / f"custom_shutter_{prefix}{suf}.webp").convert("RGBA"))
        bg.alpha_composite(comp, (20 + col * 240, 22))
    bg.save(screens_dir / "preview_red_vs_miku.png")

    # Register "Miku" string & public.xml IDs
    p_str = APKTOOL_DIR / "res" / "values" / "strings.xml"
    t_str = p_str.read_text()
    if 'name="custom_shutter_miku_name"' not in t_str:
        t_str = t_str.replace(
            "</resources>",
            '    <string name="custom_shutter_miku_name">Miku</string>\n</resources>',
            1,
        )
        p_str.write_text(t_str)

    p_pub = APKTOOL_DIR / "res" / "values" / "public.xml"
    t_pub = p_pub.read_text()
    pub_entries = [
        f'    <public type="drawable" name="custom_shutter_miku" id="{MIKU_ICON_ID}" />',
        f'    <public type="drawable" name="custom_shutter_miku_2" id="{MIKU_L2_ID}" />',
        f'    <public type="drawable" name="custom_shutter_miku_3" id="{MIKU_L3_ID}" />',
        f'    <public type="drawable" name="custom_shutter_miku_45" id="{MIKU_L45_ID}" />',
        f'    <public type="string" name="custom_shutter_miku_name" id="{MIKU_STR_ID}" />',
    ]
    pub_changed = False
    for line in pub_entries:
        if line not in t_pub:
            t_pub = t_pub.replace("</resources>", line + "\n</resources>", 1)
            pub_changed = True
    if pub_changed:
        p_pub.write_text(t_pub)
    print("Generated Miku shutter .webp assets (#a1e8e5) + strings.xml + public.xml")

    # 1. Unify pref_legend_shutter_button_type_key -> pref_shutter_button_type_key (global across all modes)
    for rel in [
        "classes/com/android/camera/data/data/v.smali",
        "classes/j7/c.smali",
    ]:
        p = SMALI_DIR / rel
        t = p.read_text()
        if '"pref_legend_shutter_button_type_key"' in t:
            t = t.replace('"pref_legend_shutter_button_type_key"', '"pref_shutter_button_type_key"')
            p.write_text(t)
            print(f"Unified global shutter preference key in {rel}")

    # 2. Always include 0x10a (266 = Shutter Style) in swipe-down top menu across ALL modes (u2/u.smali)
    p_u = SMALI_DIR / "classes/u2/u.smali"
    t_u = p_u.read_text()
    u_changed = False
    old_u_ret = (
        "    invoke-static {p0}, Lu2/u;->c0(Ljava/util/ArrayList;)Ljava/util/ArrayList;\n\n"
        "    move-result-object p0\n\n"
        "    return-object p0"
    )
    new_u_ret = (
        "    invoke-static {p0}, Lu2/u;->c0(Ljava/util/ArrayList;)Ljava/util/ArrayList;\n\n"
        "    move-result-object p0\n\n"
        "    invoke-virtual {p0}, Ljava/util/ArrayList;->size()I\n\n"
        "    move-result v0\n\n"
        "    const/4 v1, 0x6\n\n"
        "    if-lt v0, v1, :cond_dada_u_shutter\n\n"
        "    const/16 v0, 0x10a\n\n"
        "    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {p0, v0}, Ljava/util/ArrayList;->contains(Ljava/lang/Object;)Z\n\n"
        "    move-result v1\n\n"
        "    if-nez v1, :cond_dada_u_shutter\n\n"
        "    invoke-virtual {p0, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n\n"
        "    :cond_dada_u_shutter\n"
        "    return-object p0"
    )
    if ":cond_dada_u_shutter" not in t_u:
        assert old_u_ret in t_u, "Failed to match u2/u.smali U(I) return"
        t_u = t_u.replace(old_u_ret, new_u_ret, 1)
        u_changed = True
    old_x_ret = (
        "    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->removeAll(Ljava/util/Collection;)Z\n\n"
        "    iget-object p0, p0, Lcom/android/camera/data/data/c;->TAG:Ljava/lang/String;"
    )
    new_x_ret = (
        "    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->removeAll(Ljava/util/Collection;)Z\n\n"
        "    const/16 v0, 0x10a\n\n"
        "    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->contains(Ljava/lang/Object;)Z\n\n"
        "    move-result v1\n\n"
        "    if-nez v1, :cond_dada_x_shutter\n\n"
        "    invoke-virtual {p1, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n\n"
        "    :cond_dada_x_shutter\n"
        "    iget-object p0, p0, Lcom/android/camera/data/data/c;->TAG:Ljava/lang/String;"
    )
    if ":cond_dada_x_shutter" not in t_u:
        assert old_x_ret in t_u, "Failed to match u2/u.smali X(I) return"
        t_u = t_u.replace(old_x_ret, new_x_ret, 1)
        u_changed = True
    if u_changed:
        p_u.write_text(t_u)
        print("Patched classes/u2/u.smali (global 0x10a Shutter Style in U() & X())")

    # 2b. Guarantee 0x10a (Shutter Style) survives FragmentTopMenu's ModeUI.l() removeIf filter (p5/T.smali)
    p_pt = SMALI_DIR / "classes/p5/T.smali"
    t_pt = p_pt.read_text()
    if "addGlobalShutterIfMissing" not in t_pt:
        old_c4 = (
            "    :cond_c4\n"
            "    sget-object p0, Lq9/a;->a:Lq9/b;"
        )
        new_c4 = (
            "    :cond_c4\n"
            "    invoke-static {v0}, Lp5/T;->addGlobalShutterIfMissing(Ljava/util/List;)V\n\n"
            "    sget-object p0, Lq9/a;->a:Lq9/b;"
        )
        assert old_c4 in t_pt, "Failed to match p5/T.smali :cond_c4"
        t_pt = t_pt.replace(old_c4, new_c4, 1)

        t_pt_new, n_da = re.subn(
            r"(:cond_(?:da|f0)\s+:goto_(?:da|f0)\s+new-instance p0, LA8/b;[\s\S]*?check-cast p0, Ljava/util/List;\s+)(return-object p0)",
            r"\1invoke-static {p0}, Lp5/T;->addGlobalShutterIfMissing(Ljava/util/List;)V\n\n    \2",
            t_pt,
            count=2,
        )
        assert n_da == 2, f"Expected 2 matches for :cond_da/:cond_f0 in p5/T.smali, got {n_da}"
        t_pt = t_pt_new

        helper = (
            "\n"
            ".method public static addGlobalShutterIfMissing(Ljava/util/List;)V\n"
            "    .registers 5\n\n"
            "    if-nez p0, :cond_ret_sh\n\n"
            "    return-void\n\n"
            "    :cond_ret_sh\n"
            "    invoke-interface {p0}, Ljava/util/List;->iterator()Ljava/util/Iterator;\n\n"
            "    move-result-object v0\n\n"
            "    :goto_loop_sh\n"
            "    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z\n\n"
            "    move-result v1\n\n"
            "    const/16 v2, 0x10a\n\n"
            "    if-eqz v1, :cond_add_sh\n\n"
            "    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;\n\n"
            "    move-result-object v1\n\n"
            "    check-cast v1, Lb5/i;\n\n"
            "    iget v1, v1, Lb5/i;->c:I\n\n"
            "    if-ne v1, v2, :goto_loop_sh\n\n"
            "    return-void\n\n"
            "    :cond_add_sh\n"
            "    invoke-static {v2}, LX9/k5;->D(I)Lb5/i;\n\n"
            "    move-result-object v0\n\n"
            "    invoke-interface {p0, v0}, Ljava/util/List;->add(Ljava/lang/Object;)Z\n\n"
            "    return-void\n"
            ".end method\n"
        )
        t_pt = t_pt.rstrip() + "\n" + helper
        p_pt.write_text(t_pt)
        print("Patched classes/p5/T.smali (addGlobalShutterIfMissing for all modes)")

    # 3. Add "custom_shutter_miku" to classes/j7/e.smali (a, b, c, d, e)
    p_je = SMALI_DIR / "classes/j7/e.smali"
    t_je = p_je.read_text()
    if '"custom_shutter_miku"' not in t_je:
        # 3a. a(I): insert Miku option right after Red (index 3)
        old_a = (
            "    invoke-static {v1}, Ljava/util/Collections;->unmodifiableList(Ljava/util/List;)Ljava/util/List;\n\n"
            "    move-result-object p0\n\n"
            "    invoke-virtual {v0, p0}, Ljava/util/ArrayList;->addAll(Ljava/util/Collection;)Z"
        )
        new_a = (
            old_a + "\n\n"
            "    new-instance v1, Lj7/d;\n\n"
            '    const-string v2, "custom_shutter_miku"\n\n'
            f"    const v4, {MIKU_STR_ID}\n\n"
            f"    const v5, {MIKU_ICON_ID}\n\n"
            "    invoke-direct {v1, v2, v4, v5}, Lj7/d;-><init>(Ljava/lang/String;II)V\n\n"
            "    const/4 v2, 0x3\n\n"
            "    invoke-virtual {v0, v2, v1}, Ljava/util/ArrayList;->add(ILjava/lang/Object;)V"
        )
        assert old_a in t_je, "Failed to match j7/e.smali a(I)"
        t_je = t_je.replace(old_a, new_a, 1)

        # 3b. b(String, LA8/E): add -0xaba50da -> :sswitch_miku_b -> v5=v2 (Red)
        old_b_case = (
            '    :sswitch_33\n'
            '    const-string v6, "custom_shutter_red"\n\n'
            '    invoke-virtual {p0, v6}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_3c\n\n'
            '    goto :goto_48\n\n'
            '    :cond_3c\n'
            '    move v5, v2\n\n'
            '    goto :goto_48'
        )
        new_b_case = old_b_case + (
            '\n\n    :sswitch_miku_b\n'
            '    const-string v6, "custom_shutter_miku"\n\n'
            '    invoke-virtual {p0, v6}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_miku_b\n\n'
            '    goto :goto_48\n\n'
            '    :cond_miku_b\n'
            '    move v5, v2\n\n'
            '    goto :goto_48'
        )
        assert old_b_case in t_je, "Failed to match j7/e.smali b() Red case"
        t_je = t_je.replace(old_b_case, new_b_case, 1)
        t_je = t_je.replace(
            "        -0xabcea01 -> :sswitch_12\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_12\n        -0xaba50da -> :sswitch_miku_b\n    .end sparse-switch",
            1,
        )

        # 3c. c(String, LA8/E): add -0xaba50da -> :sswitch_miku_c -> v8=v6 (Red)
        old_c_case = (
            '    :sswitch_51\n'
            '    const-string v9, "custom_shutter_red"\n\n'
            '    invoke-virtual {p0, v9}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_5a\n\n'
            '    goto :goto_71\n\n'
            '    :cond_5a\n'
            '    move v8, v6\n\n'
            '    goto :goto_71'
        )
        new_c_case = old_c_case + (
            '\n\n    :sswitch_miku_c\n'
            '    const-string v9, "custom_shutter_miku"\n\n'
            '    invoke-virtual {p0, v9}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_miku_c\n\n'
            '    goto :goto_71\n\n'
            '    :cond_miku_c\n'
            '    move v8, v6\n\n'
            '    goto :goto_71'
        )
        assert old_c_case in t_je, "Failed to match j7/e.smali c() Red case"
        t_je = t_je.replace(old_c_case, new_c_case, 1)
        t_je = t_je.replace(
            "        -0xabcea01 -> :sswitch_30\n        -0xc8b73d -> :sswitch_25",
            "        -0xabcea01 -> :sswitch_30\n        -0xaba50da -> :sswitch_miku_c\n        -0xc8b73d -> :sswitch_25",
            1,
        )

        # 3d. d(String, LA8/E): add -0xaba50da -> :sswitch_miku_d -> v6=v4 (Red)
        old_d_case = (
            '    :sswitch_4c\n'
            '    const-string v7, "custom_shutter_red"\n\n'
            '    invoke-virtual {p0, v7}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_55\n\n'
            '    goto :goto_6c\n\n'
            '    :cond_55\n'
            '    move v6, v4\n\n'
            '    goto :goto_6c'
        )
        new_d_case = old_d_case + (
            '\n\n    :sswitch_miku_d\n'
            '    const-string v7, "custom_shutter_miku"\n\n'
            '    invoke-virtual {p0, v7}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p0\n\n'
            '    if-nez p0, :cond_miku_d\n\n'
            '    goto :goto_6c\n\n'
            '    :cond_miku_d\n'
            '    move v6, v4\n\n'
            '    goto :goto_6c'
        )
        assert old_d_case in t_je, "Failed to match j7/e.smali d() Red case"
        t_je = t_je.replace(old_d_case, new_d_case, 1)
        t_je = t_je.replace(
            "        -0xabcea01 -> :sswitch_2b\n        -0xc8b73d -> :sswitch_20",
            "        -0xabcea01 -> :sswitch_2b\n        -0xaba50da -> :sswitch_miku_d\n        -0xc8b73d -> :sswitch_20",
            1,
        )

        # 3e. e(Context, String, LA8/E): add -0xaba50da -> :sswitch_miku_e -> v5=8 -> :pswitch_miku_e
        old_e_case = (
            '    :sswitch_4a\n'
            '    const-string v6, "custom_shutter_red"\n\n'
            '    invoke-virtual {p1, v6}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p1\n\n'
            '    if-nez p1, :cond_53\n\n'
            '    goto :goto_6a\n\n'
            '    :cond_53\n'
            '    move v5, v0\n\n'
            '    goto :goto_6a'
        )
        new_e_case = old_e_case + (
            '\n\n    :sswitch_miku_e\n'
            '    const-string v6, "custom_shutter_miku"\n\n'
            '    invoke-virtual {p1, v6}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result p1\n\n'
            '    if-nez p1, :cond_miku_e\n\n'
            '    goto :goto_6a\n\n'
            '    :cond_miku_e\n'
            '    const/16 v5, 0x8\n\n'
            '    goto :goto_6a'
        )
        assert old_e_case in t_je, "Failed to match j7/e.smali e() Red case"
        t_je = t_je.replace(old_e_case, new_e_case, 1)
        old_e_body = (
            "    :pswitch_f8\n"
            "    invoke-virtual {p2, p0, v4}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            "    const p1, 0x7f080298\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            "    const p1, 0x7f080299\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            "    const p1, 0x7f08029a\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            "    return-void"
        )
        new_e_body = old_e_body + (
            "\n\n    :pswitch_miku_e\n"
            "    invoke-virtual {p2, p0, v4}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            f"    const p1, {MIKU_L2_ID}\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            f"    const p1, {MIKU_L3_ID}\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            f"    const p1, {MIKU_L45_ID}\n\n"
            "    invoke-virtual {p2, p0, p1}, LA8/E;->p(Landroid/content/Context;I)V\n\n"
            "    return-void"
        )
        assert old_e_body in t_je, "Failed to match j7/e.smali e() :pswitch_f8"
        t_je = t_je.replace(old_e_body, new_e_body, 1)
        t_je = t_je.replace(
            "        -0xabcea01 -> :sswitch_29\n        -0xc8b73d -> :sswitch_1e",
            "        -0xabcea01 -> :sswitch_29\n        -0xaba50da -> :sswitch_miku_e\n        -0xc8b73d -> :sswitch_1e",
            1,
        )
        t_je = t_je.replace(
            "        :pswitch_7e\n        :pswitch_6e\n    .end packed-switch",
            "        :pswitch_7e\n        :pswitch_6e\n        :pswitch_miku_e\n    .end packed-switch",
            1,
        )
        p_je.write_text(t_je)
        print("Patched classes/j7/e.smali (added custom_shutter_miku across a/b/c/d/e)")

    # 4. Patch classes3/A9/l.smali (Leica Theme global custom shutter + Miku)
    p_al = SMALI_DIR / "classes3/A9/l.smali"
    t_al = p_al.read_text()
    if '"custom_shutter_miku"' not in t_al:
        old_l_gate = (
            "    const v10, 0x3f35c28f    # 0.71f\n\n"
            "    if-eq v15, v4, :cond_31f"
        )
        new_l_gate = (
            "    const v10, 0x3f35c28f    # 0.71f\n\n"
            "    const/16 v11, 0xfe\n\n"
            "    if-eq v15, v11, :cond_dada_al_norm\n\n"
            "    const/16 v11, 0xfc\n\n"
            "    if-eq v15, v11, :cond_dada_al_norm\n\n"
            "    const/16 v11, 0xe5\n\n"
            "    if-eq v15, v11, :cond_dada_al_norm\n\n"
            "    invoke-static {}, Lcom/android/camera/data/data/v;->v()Ljava/lang/String;\n\n"
            "    move-result-object v11\n\n"
            '    const-string v3, "custom_shutter_default"\n\n'
            "    invoke-static {v11, v3}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z\n\n"
            "    move-result v11\n\n"
            "    if-nez v11, :cond_dada_al_norm\n\n"
            "    iget-object v4, v1, LA8/h;->o:Landroid/content/Context;\n\n"
            "    goto/16 :pswitch_323\n\n"
            "    :cond_dada_al_norm\n"
            "    if-eq v15, v4, :cond_31f"
        )
        assert old_l_gate in t_al, "Failed to match A9/l.smali global gate"
        t_al = t_al.replace(old_l_gate, new_l_gate, 1)

        old_l_red = (
            '    :sswitch_359\n'
            '    const-string v5, "custom_shutter_red"\n\n'
            '    invoke-virtual {v3, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v5\n\n'
            '    if-nez v5, :cond_362\n\n'
            '    goto :goto_331\n\n'
            '    :cond_362\n'
            '    const/4 v5, 0x6\n\n'
            '    goto :goto_3a6'
        )
        new_l_red = old_l_red + (
            '\n\n    :sswitch_miku_l\n'
            '    const-string v5, "custom_shutter_miku"\n\n'
            '    invoke-virtual {v3, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v5\n\n'
            '    if-nez v5, :cond_miku_l\n\n'
            '    goto :goto_331\n\n'
            '    :cond_miku_l\n'
            '    const/4 v5, 0x6\n\n'
            '    goto :goto_3a6'
        )
        assert old_l_red in t_al, "Failed to match A9/l.smali Red case"
        t_al = t_al.replace(old_l_red, new_l_red, 1)
        t_al = t_al.replace(
            "        -0xabcea01 -> :sswitch_334\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_334\n        -0xaba50da -> :sswitch_miku_l\n    .end sparse-switch",
            1,
        )
        p_al.write_text(t_al)
        print("Patched classes3/A9/l.smali (global custom shutter + Miku)")

    # 5. Patch classes3/A8/h.smali (global custom shutter + Miku + Video start/stop record transition)
    p_ah = SMALI_DIR / "classes3/A8/h.smali"
    t_ah = p_ah.read_text()
    if '"custom_shutter_miku"' not in t_ah:
        # 5a. a() sparse-switch #1 (:sswitch_data_466)
        old_a1 = (
            "    :sswitch_98\n"
            "    invoke-virtual {v7, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n"
            "    move-result v2\n\n"
            "    if-nez v2, :cond_9f\n\n"
            "    goto :goto_77\n\n"
            "    :cond_9f\n"
            "    move/from16 v19, v10\n\n"
            "    goto :goto_ab"
        )
        new_a1 = old_a1 + (
            '\n\n    :sswitch_miku_a1\n'
            '    const-string v2, "custom_shutter_miku"\n\n'
            '    invoke-virtual {v7, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v2\n\n'
            '    if-nez v2, :cond_miku_a1\n\n'
            '    goto :goto_77\n\n'
            '    :cond_miku_a1\n'
            '    move/from16 v19, v10\n\n'
            '    goto :goto_ab'
        )
        assert old_a1 in t_ah, "Failed to match A8/h.smali a() switch 1"
        t_ah = t_ah.replace(old_a1, new_a1, 1)
        t_ah = t_ah.replace(
            "        -0xabcea01 -> :sswitch_7a\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_7a\n        -0xaba50da -> :sswitch_miku_a1\n    .end sparse-switch",
            1,
        )

        # 5b. a() sparse-switch #2 (:sswitch_data_48a)
        old_a2 = (
            "    :sswitch_1c6\n"
            "    invoke-virtual {v7, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n"
            "    move-result v2\n\n"
            "    if-nez v2, :cond_1cd\n\n"
            "    goto :goto_1a5\n\n"
            "    :cond_1cd\n"
            "    move/from16 v19, v10\n\n"
            "    goto :goto_1d9"
        )
        new_a2 = old_a2 + (
            '\n\n    :sswitch_miku_a2\n'
            '    const-string v2, "custom_shutter_miku"\n\n'
            '    invoke-virtual {v7, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v2\n\n'
            '    if-nez v2, :cond_miku_a2\n\n'
            '    goto :goto_1a5\n\n'
            '    :cond_miku_a2\n'
            '    move/from16 v19, v10\n\n'
            '    goto :goto_1d9'
        )
        assert old_a2 in t_ah, "Failed to match A8/h.smali a() switch 2"
        t_ah = t_ah.replace(old_a2, new_a2, 1)
        t_ah = t_ah.replace(
            "        -0xabcea01 -> :sswitch_1a8\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_1a8\n        -0xaba50da -> :sswitch_miku_a2\n    .end sparse-switch",
            1,
        )

        # 5c. k(Lv2/J0): global custom shutter routing + Miku case
        old_k_gate = (
            "    const v6, 0x3f35c28f    # 0.71f\n\n"
            "    if-eq v10, v4, :cond_5fb"
        )
        new_k_gate = (
            "    const v6, 0x3f35c28f    # 0.71f\n\n"
            "    const/16 v13, 0xfe\n\n"
            "    if-eq v10, v13, :cond_dada_k_norm\n\n"
            "    const/16 v13, 0xfc\n\n"
            "    if-eq v10, v13, :cond_dada_k_norm\n\n"
            "    const/16 v13, 0xe5\n\n"
            "    if-eq v10, v13, :cond_dada_k_norm\n\n"
            "    invoke-static {}, Lcom/android/camera/data/data/v;->v()Ljava/lang/String;\n\n"
            "    move-result-object v13\n\n"
            '    const-string v2, "custom_shutter_default"\n\n'
            "    invoke-static {v13, v2}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z\n\n"
            "    move-result v13\n\n"
            "    if-nez v13, :cond_dada_k_norm\n\n"
            "    iget-object v13, v0, LA8/h;->o:Landroid/content/Context;\n\n"
            "    goto/16 :pswitch_366\n\n"
            "    :cond_dada_k_norm\n"
            "    if-eq v10, v4, :cond_5fb"
        )
        assert old_k_gate in t_ah, "Failed to match A8/h.smali k() global gate"
        t_ah = t_ah.replace(old_k_gate, new_k_gate, 1)

        old_k_red = (
            '    :sswitch_39c\n'
            '    const-string v3, "custom_shutter_red"\n\n'
            '    invoke-virtual {v2, v3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v3\n\n'
            '    if-nez v3, :cond_3a5\n\n'
            '    goto :goto_374\n\n'
            '    :cond_3a5\n'
            '    const/4 v3, 0x6\n\n'
            '    goto :goto_3e8'
        )
        new_k_red = old_k_red + (
            '\n\n    :sswitch_miku_k\n'
            '    const-string v3, "custom_shutter_miku"\n\n'
            '    invoke-virtual {v2, v3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v3\n\n'
            '    if-nez v3, :cond_miku_k\n\n'
            '    goto :goto_374\n\n'
            '    :cond_miku_k\n'
            '    const/4 v3, 0x6\n\n'
            '    goto :goto_3e8'
        )
        assert old_k_red in t_ah, "Failed to match A8/h.smali k() Red case"
        t_ah = t_ah.replace(old_k_red, new_k_red, 1)
        t_ah = t_ah.replace(
            "        -0xabcea01 -> :sswitch_377\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_377\n        -0xaba50da -> :sswitch_miku_k\n    .end sparse-switch",
            1,
        )

        # 5d. o(Ly4/b): Miku case in :sswitch_data_718
        old_o_red = (
            '    :sswitch_3cf\n'
            '    const-string v5, "custom_shutter_red"\n\n'
            '    invoke-virtual {v2, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v2\n\n'
            '    if-nez v2, :cond_3d8\n\n'
            '    goto :goto_3e4\n\n'
            '    :cond_3d8\n'
            '    move v4, v8\n\n'
            '    goto :goto_3e4'
        )
        new_o_red = old_o_red + (
            '\n\n    :sswitch_miku_o\n'
            '    const-string v5, "custom_shutter_miku"\n\n'
            '    invoke-virtual {v2, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
            '    move-result v2\n\n'
            '    if-nez v2, :cond_miku_o\n\n'
            '    goto :goto_3e4\n\n'
            '    :cond_miku_o\n'
            '    move v4, v8\n\n'
            '    goto :goto_3e4'
        )
        assert old_o_red in t_ah, "Failed to match A8/h.smali o() Red case"
        t_ah = t_ah.replace(old_o_red, new_o_red, 1)
        t_ah = t_ah.replace(
            "        -0xabcea01 -> :sswitch_3ad\n    .end sparse-switch",
            "        -0xabcea01 -> :sswitch_3ad\n        -0xaba50da -> :sswitch_miku_o\n    .end sparse-switch",
            1,
        )

        # 5e. Video recording start (:cond_56c & :sswitch_34e) -> show crisp red stop-square while recording
        for label_tag, anchor in [
            ("56c", "    :cond_56c\n    sget-object v2, Lq9/a;->a:Lq9/b;"),
            ("34e", "    :sswitch_34e\n    sget-object v2, Lq9/a;->a:Lq9/b;"),
        ]:
            assert anchor in t_ah, f"Failed to match A8/h.smali o() {label_tag}"
            repl = (
                anchor.split("\n")[0] + "\n"
                "    invoke-virtual {v11}, LA8/E;->s()Z\n\n"
                "    move-result v2\n\n"
                f"    if-eqz v2, :cond_dada_rec_{label_tag}\n\n"
                "    invoke-virtual {v11, v3}, Lw8/c;->e(I)V\n\n"
                "    const/16 v2, 0x8\n\n"
                "    iput v2, v11, Lw8/c;->e:I\n\n"
                "    const/16 v6, 0xff\n\n"
                "    iget-object v2, v0, LA8/h;->e:LA8/A;\n\n"
                "    invoke-virtual {v2, v6}, Lw8/c;->i(I)V\n\n"
                "    iget-object v2, v0, LA8/h;->f:LA8/F;\n\n"
                "    const v4, -0x1ee4e5\n\n"
                "    invoke-virtual {v2, v4}, Lw8/c;->j(I)V\n\n"
                "    invoke-virtual {v2, v6}, Lw8/c;->i(I)V\n\n"
                f"    :cond_dada_rec_{label_tag}\n"
                "    sget-object v2, Lq9/a;->a:Lq9/b;"
            )
            t_ah = t_ah.replace(anchor, repl, 1)

        # 5f. Video recording stop (:sswitch_23b & :cond_2a5) -> restore custom shutter cleanly
        for label_tag, anchor in [
            ("23b", "    :sswitch_23b\n    iget-object v2, p0, LA8/h;->f:LA8/F;"),
            ("2a5", "    :cond_2a5\n    invoke-virtual {p0, v7, v7}, LA8/h;->D(ZZ)V"),
        ]:
            assert anchor in t_ah, f"Failed to match A8/h.smali A() {label_tag}"
            head, tail = anchor.split("\n", 1)
            repl = (
                head + "\n"
                "    invoke-virtual {v8}, LA8/E;->s()Z\n\n"
                "    move-result v2\n\n"
                f"    if-eqz v2, :cond_dada_stp_{label_tag}\n\n"
                "    const/4 v2, 0x0\n\n"
                "    iput v2, v8, Lw8/c;->e:I\n\n"
                "    const/16 v2, 0xff\n\n"
                "    invoke-virtual {v8, v2}, Lw8/c;->e(I)V\n\n"
                "    iget-object v2, v8, LA8/E;->L:Ljava/lang/String;\n\n"
                "    invoke-static {v2, v8}, Lj7/e;->b(Ljava/lang/String;LA8/E;)V\n\n"
                "    invoke-virtual {v8}, LA8/E;->h()V\n\n"
                f"    :cond_dada_stp_{label_tag}\n"
                + tail
            )
            t_ah = t_ah.replace(anchor, repl, 1)

        p_ah.write_text(t_ah)
        print("Patched classes3/A8/h.smali (global custom shutter + Miku + Video record transition)")

if __name__ == "__main__":
    dex_only = "--dex-only" in sys.argv
    dex_targets = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--dex=")]
    dex_targets = tuple(dex_targets[0].split(",")) if dex_targets else ("classes", "classes2", "classes3", "classes5", "classes8")
    patch_hongkong_nonfinal()
    write_dada_class()
    patch_obfu_res_fallback()
    patch_dng_thumbnail()
    patch_watermark_model()
    patch_cta_clean_flash()
    patch_coloros_gallery()
    patch_720p_24_60()
    patch_legendary_luts()
    patch_global_shutter_miku()
    if not dex_only:
        port_coloros_icons()
    assemble_and_sign(dex_only=dex_only, dex_targets=dex_targets)
