#include <android/log.h>
#include <dlfcn.h>
#include <link.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define LOG_TAG "DadaCamFixMOS"
#define ALOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define ALOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

namespace {

using GetHalJpegBufFn = int64_t (*)(void* self, const void* static_info,
                                    uint32_t width, uint32_t height);

constexpr uintptr_t kGotGetHalJpegBufSize = 0x3d2a78;
constexpr uintptr_t kTextMarkerOff = 0x215784;
constexpr uint32_t kBlPltInsn = 0x94060ec7; // bl 0x3992a0 in PTP-AN10 11.0.0.125(C00E125)
constexpr const char* kSymGetHalJpeg =
    "_ZN7hihonor17HwCamera3DeviceEx20GetHalJpegBufferSizeERKN7android14CameraMetadataEjj";

constexpr int64_t kMinHighResBuf = 25165824LL;  // 24 MiB (covers 4096x3072 UltraHDR+WM >19.14MB & 32MP Front 6528x4896 23.97MB)
constexpr int64_t kMaxHighResBuf = 41943040LL;  // 40 MiB hard cap

static GetHalJpegBufFn g_orig_get_hal_jpeg = nullptr;

static int64_t hook_GetHalJpegBufferSize(void* self, const void* static_info,
                                         uint32_t width, uint32_t height) {
    int64_t orig = 0;
    if (g_orig_get_hal_jpeg) {
        orig = g_orig_get_hal_jpeg(self, static_info, width, height);
    }
    // High-res QCFA (32MP Front 6528x4896, 50MP 8192x6144), UltraHDR GainMap (4096x3072 > 19.14 MiB),
    // and watermark-expanded BLOBs (4096x3526 / 4096x4404) exceed Honor's 1920px cap and
    // Xiaomi's 19,042,336 B rear android.jpeg.maxSize. Guarantee at least kMinHighResBuf.
    if (width >= 1920 && height >= 1440 &&
        (width >= 3072 || height >= 3072 || (static_cast<uint64_t>(width) * height >= 4000000ULL)) &&
        width <= 16384 && height <= 16384) {
        uint64_t pixels = static_cast<uint64_t>(width) * static_cast<uint64_t>(height);
        int64_t sized = static_cast<int64_t>((pixels * 3ULL) / 4ULL);
        if (sized < kMinHighResBuf) sized = kMinHighResBuf;
        if (sized > kMaxHighResBuf) sized = kMaxHighResBuf;
        int64_t ret = (orig > sized) ? orig : sized;
        ALOGI("High-res BLOB %ux%u orig=%lld -> %lld bytes",
              width, height, static_cast<long long>(orig), static_cast<long long>(ret));
        return ret;
    }
    return orig;
}

static bool patch_got_slot(uintptr_t addr, void* new_val) {
    long pg = sysconf(_SC_PAGESIZE);
    if (pg <= 0) pg = 4096;
    uintptr_t page_start = addr & ~static_cast<uintptr_t>(pg - 1);
    if (mprotect(reinterpret_cast<void*>(page_start), static_cast<size_t>(pg),
                 PROT_READ | PROT_WRITE) != 0) {
        ALOGE("mprotect RW failed at 0x%lx", static_cast<unsigned long>(addr));
        return false;
    }
    *reinterpret_cast<void**>(addr) = new_val;
    __sync_synchronize();
    mprotect(reinterpret_cast<void*>(page_start), static_cast<size_t>(pg), PROT_READ);
    return true;
}

static int phdr_cb(struct dl_phdr_info* info, size_t, void* data) {
    // On Android/Bionic, the main executable has dlpi_name == "" or full path ending in /cameraserver.
    if (!info->dlpi_name || info->dlpi_name[0] == '\0' ||
        strstr(info->dlpi_name, "/cameraserver") != nullptr) {
        *reinterpret_cast<uintptr_t*>(data) = static_cast<uintptr_t>(info->dlpi_addr);
        return 1;
    }
    return 0;
}

__attribute__((constructor)) static void init_dada_camfix_mos() {
    uintptr_t base = 0;
    dl_iterate_phdr(phdr_cb, &base);
    if (base == 0) {
        ALOGE("cameraserver base not found");
        return;
    }
    uint32_t insn = *reinterpret_cast<const uint32_t*>(base + kTextMarkerOff);
    if (insn != kBlPltInsn) {
        ALOGE("cameraserver fingerprint mismatch at +0x%lx: got 0x%08x expected 0x%08x; skipping",
              static_cast<unsigned long>(kTextMarkerOff), insn, kBlPltInsn);
        return;
    }
    void* orig = dlsym(RTLD_DEFAULT, kSymGetHalJpeg);
    void* slot_val = *reinterpret_cast<void**>(base + kGotGetHalJpegBufSize);
    g_orig_get_hal_jpeg = reinterpret_cast<GetHalJpegBufFn>(orig ? orig : slot_val);
    bool ok = patch_got_slot(base + kGotGetHalJpegBufSize,
                             reinterpret_cast<void*>(&hook_GetHalJpegBufferSize));
    ALOGI("Initialized for dada MagicOS (base=0x%lx, orig=%p, gotOk=%d)",
          static_cast<unsigned long>(base), reinterpret_cast<void*>(g_orig_get_hal_jpeg), ok ? 1 : 0);
}

} // namespace
