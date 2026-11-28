.class public final Lcom/mi/device/Dada;
.super L䞫䞧䞥䟦䞥䞡䟦䞬䞭䞾䞡䞫䞭䟦䞀䞧䞦䞯䞣䞧䞦䞯;
.source "Dada.java"


# direct methods
.method public constructor <init>()V
    .registers 1

    invoke-direct {p0}, L䞫䞧䞥䟦䞥䞡䟦䞬䞭䞾䞡䞫䞭䟦䞀䞧䞦䞯䞣䞧䞦䞯;-><init>()V

    return-void
.end method


# virtual methods
# Watermark device name: ["XIAOMI", "15"]
.method public d()Landroid/util/SparseArray;
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    new-instance v0, Landroid/util/SparseArray;

    const/4 v1, 0x1

    invoke-direct {v0, v1}, Landroid/util/SparseArray;-><init>(I)V

    const-string v1, "XIAOMI"

    const-string v2, "15"

    filled-new-array {v1, v2}, [Ljava/lang/String;

    move-result-object v1

    const/4 v2, 0x0

    invoke-virtual {v0, v2, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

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
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;"
        }
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    invoke-direct {p0}, Landroid/util/SparseArray;-><init>()V

    const v0, 0x3f19999a    # 0.6f

    invoke-static {v0}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v0

    const/high16 v1, 0x3f800000    # 1.0f

    invoke-static {v1}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v1

    const/high16 v2, 0x40000000    # 2.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v2

    const v3, 0x40266666    # 2.6f

    invoke-static {v3}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v3

    const/high16 v4, 0x40a00000    # 5.0f

    invoke-static {v4}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v4

    filled-new-array {v0, v1, v2, v3, v4}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xa3

    invoke-virtual {p0, v6, v5}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v0, v1, v3}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xaf

    invoke-virtual {p0, v6, v5}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v0, v1, v3}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xad

    invoke-virtual {p0, v6, v5}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v0, v1, v3}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xac

    invoke-virtual {p0, v6, v5}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v1, v3}, [Ljava/lang/Float;

    move-result-object v5

    const/16 v6, 0xab

    invoke-virtual {p0, v6, v5}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Zoom slider ticks: Photo up to 60x, Video up to 15x
.method public d1()Landroid/util/SparseArray;
    .registers 12
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;>;"
        }
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    invoke-direct {p0}, Landroid/util/SparseArray;-><init>()V

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {v0}, Landroid/util/SparseArray;-><init>()V

    new-instance v1, Landroid/util/SparseArray;

    invoke-direct {v1}, Landroid/util/SparseArray;-><init>()V

    const v2, 0x3f19999a    # 0.6f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v3

    const/high16 v2, 0x3f800000    # 1.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v4

    const/high16 v2, 0x40000000    # 2.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v5

    const v2, 0x40266666    # 2.6f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v6

    const/high16 v2, 0x40a00000    # 5.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v7

    const/high16 v2, 0x41200000    # 10.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v8

    const/high16 v2, 0x41f00000    # 30.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v9

    const/high16 v2, 0x42700000    # 60.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v10

    filled-new-array/range {v3 .. v10}, [Ljava/lang/Float;

    move-result-object v2

    const/4 v10, 0x0

    invoke-virtual {v0, v10, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/high16 v2, 0x41700000    # 15.0f

    invoke-static {v2}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v9

    filled-new-array/range {v3 .. v9}, [Ljava/lang/Float;

    move-result-object v2

    invoke-virtual {v1, v10, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v2, 0xa3

    invoke-virtual {p0, v2, v0}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0xa2

    invoke-virtual {p0, v0, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    return-object p0
.end method

# Focal length toggles on 1x/5x (Photo) & 1x/2.6x (Portrait)
.method public c1()Ljava/util/Map;
    .registers 7
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Ljava/util/Map<",
            "Ljava/lang/Integer;",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/String;",
            ">;>;"
        }
    .end annotation

    new-instance p0, Ljava/util/HashMap;

    invoke-direct {p0}, Ljava/util/HashMap;-><init>()V

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {v0}, Landroid/util/SparseArray;-><init>()V

    const-string v1, "1.0"

    const-string v2, "28mm"

    const-string v3, "35mm"

    filled-new-array {v1, v2, v3}, [Ljava/lang/String;

    move-result-object v2

    const/4 v4, 0x1

    invoke-virtual {v0, v4, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const-string v2, "5.0"

    const-string v5, "10"

    filled-new-array {v2, v5}, [Ljava/lang/String;

    move-result-object v2

    const/4 v5, 0x4

    invoke-virtual {v0, v5, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v2, 0xa3

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-virtual {p0, v2, v0}, Ljava/util/HashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    new-instance v0, Landroid/util/SparseArray;

    invoke-direct {v0}, Landroid/util/SparseArray;-><init>()V

    filled-new-array {v1, v3}, [Ljava/lang/String;

    move-result-object v1

    const/4 v2, 0x0

    invoke-virtual {v0, v2, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const-string v1, "2.6"

    const-string v2, "75mm"

    filled-new-array {v1, v2}, [Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v0, v4, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v1, 0xab

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-virtual {p0, v1, v0}, Ljava/util/HashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    return-object p0
.end method

# Master Lens Street/Portrait focal lengths: 28 / 35(23) / 50(52/46) / 75(75/60)
.method public J0()Landroid/util/SparseArray;
    .registers 8
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "LRe/b;",
            ">;"
        }
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    const/4 v0, 0x1

    invoke-direct {p0, v0}, Landroid/util/SparseArray;-><init>(I)V

    new-instance v0, LRe/b;

    invoke-direct {v0}, LRe/b;-><init>()V

    new-instance v1, LRe/b;

    const/high16 v2, 0x420c0000    # 35.0f

    const/high16 v3, 0x41b80000    # 23.0f

    const/4 v4, 0x3

    invoke-direct {v1, v4, v2, v3}, LRe/b;-><init>(IFF)V

    new-instance v2, LRe/b;

    const/high16 v3, 0x42500000    # 52.0f

    const/high16 v4, 0x42380000    # 46.0f

    const/4 v5, 0x2

    invoke-direct {v2, v5, v3, v4}, LRe/b;-><init>(IFF)V

    new-instance v3, LRe/b;

    const/high16 v4, 0x42960000    # 75.0f

    const/high16 v6, 0x42700000    # 60.0f

    invoke-direct {v3, v5, v4, v6}, LRe/b;-><init>(IFF)V

    const/16 v4, 0x1c

    invoke-virtual {p0, v4, v0}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x23

    invoke-virtual {p0, v0, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x32

    invoke-virtual {p0, v0, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v0, 0x4b

    invoke-virtual {p0, v0, v3}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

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
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Integer;",
            ">;"
        }
    .end annotation

    new-instance p0, Landroid/util/SparseArray;

    const/4 v0, 0x5

    invoke-direct {p0, v0}, Landroid/util/SparseArray;-><init>(I)V

    const/16 v0, 0x9

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    filled-new-array {v0}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xa2

    invoke-virtual {p0, v2, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    const/16 v1, 0x13

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    filled-new-array {v1, v0}, [Ljava/lang/Integer;

    move-result-object v2

    const/16 v3, 0xa3

    invoke-virtual {p0, v3, v2}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v1}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xad

    invoke-virtual {p0, v2, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v0}, [Ljava/lang/Integer;

    move-result-object v1

    const/16 v2, 0xba

    invoke-virtual {p0, v2, v1}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

    filled-new-array {v0}, [Ljava/lang/Integer;

    move-result-object v0

    const/16 v1, 0xbc

    invoke-virtual {p0, v1, v0}, Landroid/util/SparseArray;->put(ILjava/lang/Object;)V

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
        value = {
            "()",
            "Landroid/util/SparseArray<",
            "[",
            "Ljava/lang/Float;",
            ">;"
        }
    .end annotation

    const/4 p0, 0x0

    return-object p0
.end method

.method public c0()Ljava/util/Map;
    .registers 1
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Ljava/util/Map<",
            "Ljava/lang/String;",
            "LRe/a;",
            ">;"
        }
    .end annotation

    const/4 p0, 0x0

    return-object p0
.end method

.method public W0()Ljava/util/ArrayList;
    .registers 2

    new-instance p0, Ljava/util/ArrayList;

    invoke-direct {p0}, Ljava/util/ArrayList;-><init>()V

    const/16 v0, 0x1e

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    invoke-virtual {p0, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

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

    filled-new-array {p0}, [Ljava/lang/String;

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

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->q()I

    move-result v0

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->s()I

    move-result v1

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->M4()I

    move-result p0

    filled-new-array {v0, v1, p0}, [I

    move-result-object p0

    filled-new-array {p0}, [[I

    move-result-object p0

    return-object p0
.end method

.method public u()[[I
    .registers 3

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->r()I

    move-result v0

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->t()I

    move-result v1

    invoke-virtual {p0}, L枕枙枛柘枛枟柘枒枓枀枟枕枓柘枕枙枛枛枙枘柘枵枙枛枛枙枘;->M4()I

    move-result p0

    filled-new-array {v0, v1, p0}, [I

    move-result-object p0

    filled-new-array {p0}, [[I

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
