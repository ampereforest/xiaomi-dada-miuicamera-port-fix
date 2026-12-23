// Completes Xiaomi's 50 MP Ultra RAW step (AISP_ALGO_NR_LL_50M), which this phone's firmware leaves
// switched off (aisp.json: "bypass": 1, and its library is not shipped): of the three captured
// frames it only copies the first one to the output. Two things are done to the frames before that:
//
// 1. White balance is taken out. The pass that expands the sensor's 10-bit frames to 14 bits also
//    applies the gains to the red and blue pixels, black level included. The DNG and the later
//    RAW-to-YUV step apply them again: the picture turned purple.
// 2. The three frames are merged into the first one (raw_merge.cpp).

#include <android/log.h>
#include <dlfcn.h>
#include <linux/dma-buf.h>
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>

#include "raw_merge.h"

#define LOG(...) __android_log_print(ANDROID_LOG_INFO, "DadaAisp", __VA_ARGS__)
#define EXPORT extern "C" __attribute__((visibility("default")))

namespace {

constexpr int kUltraRaw50M = 12;  // AIspAlgoType, the first field of the init parameters.
constexpr int kWidth = 8192;
constexpr int kHeight = 6144;
constexpr int kMaxFrames = 8;

// Offsets in AIspFrame, read from com.xiaomi.plugin.mialgoallinone.so (setInputImg, getWBGain).
constexpr size_t kBlackLevel = 0x14;
constexpr size_t kRedGain = 0x24;
constexpr size_t kBlueGain = 0x30;
constexpr size_t kImageWidth = 0xe8c;
constexpr size_t kImageHeight = 0xe90;
constexpr size_t kImagePlane = 0xe98;
constexpr size_t kImageStride = 0xeb8;
constexpr size_t kImageFd = 0xec8;

// The picture being processed. The plug-in handles one at a time.
struct Picture {
    void* handle;
    uint16_t* planes[kMaxFrames];
    int fds[kMaxFrames];
    int count;
    int stride;
    int black;
} g_picture;
pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;

struct Locked {
    Locked() { pthread_mutex_lock(&g_lock); }
    ~Locked() { pthread_mutex_unlock(&g_lock); }
};

template <typename T>
T field(const void* base, size_t offset) {
    T value;
    memcpy(&value, static_cast<const char*>(base) + offset, sizeof(value));
    return value;
}

// The library is loaded by a plug-in, not globally, so RTLD_NEXT does not find it.
template <typename Function>
Function real(const char* symbol) {
    void* library = dlopen("libmialgo_aisp.so", RTLD_NOW | RTLD_NOLOAD);
    if (library == nullptr) return nullptr;
    auto function = reinterpret_cast<Function>(dlsym(library, symbol));
    dlclose(library);
    return function;
}

void sync(int fd, uint64_t phase) {
    dma_buf_sync request = {phase | DMA_BUF_SYNC_RW};
    if (fd >= 0) ioctl(fd, DMA_BUF_IOCTL_SYNC, &request);
}

long milliseconds() {
    timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

void divide(uint16_t* row, int first, float gain) {
    const uint32_t factor = static_cast<uint32_t>(65536.0f / gain + 0.5f);
    for (int x = first; x < kWidth; x += 2) row[x] = static_cast<uint16_t>((row[x] * factor + 32768) >> 16);
}

void removeWhiteBalance(uint16_t* plane, int stride, float red, float blue) {
    for (int y = 0; y < kHeight; y++) divide(plane + static_cast<size_t>(y) * stride, y & 1, (y & 1) ? blue : red);
}

bool plausible(float gain) { return gain >= 1.0f && gain <= 8.0f; }

void takeFrame(const void* frame) {
    auto* plane = field<uint16_t*>(frame, kImagePlane);
    const int stride = field<int>(frame, kImageStride) / 2;
    const int fd = field<int>(frame, kImageFd);
    const float red = field<float>(frame, kRedGain);
    const float blue = field<float>(frame, kBlueGain);
    if (field<int>(frame, kImageWidth) != kWidth || field<int>(frame, kImageHeight) != kHeight || plane == nullptr ||
        stride < kWidth || !plausible(red) || !plausible(blue) || g_picture.count == kMaxFrames) {
        LOG("frame left as it is: gains %f %f", red, blue);
        g_picture.handle = nullptr;  // Frames with and without the correction must not be merged.
        return;
    }
    sync(fd, DMA_BUF_SYNC_START);
    removeWhiteBalance(plane, stride, red, blue);
    sync(fd, DMA_BUF_SYNC_END);
    if (g_picture.count == 0) {
        g_picture.stride = stride;
        g_picture.black = field<int>(frame, kBlackLevel);
    } else if (g_picture.stride != stride) {
        return;
    }
    g_picture.planes[g_picture.count] = plane;
    g_picture.fds[g_picture.count++] = fd;
}

void merge() {
    const long start = milliseconds();
    for (int i = 0; i < g_picture.count; i++) sync(g_picture.fds[i], DMA_BUF_SYNC_START);
    const bool merged = mergeRawFrames(g_picture.planes, g_picture.count, kWidth, kHeight, g_picture.stride, g_picture.black);
    for (int i = 0; i < g_picture.count; i++) sync(g_picture.fds[i], DMA_BUF_SYNC_END);
    LOG("50 MP Ultra RAW: %d frames, merged %d, %ld ms", g_picture.count, merged, milliseconds() - start);
}

}  // namespace

EXPORT int AIspInit(void* handle, void* parameters) {
    {
        Locked lock;
        g_picture = {};
        if (parameters != nullptr && field<int>(parameters, 0) == kUltraRaw50M) g_picture.handle = handle;
    }
    auto function = real<int (*)(void*, void*)>("AIspInit");
    return function ? function(handle, parameters) : -1;
}

EXPORT int AIspAddFrame(void* handle, void* frame, void* output) {
    {
        Locked lock;
        if (handle != nullptr && handle == g_picture.handle && frame != nullptr) takeFrame(frame);
    }
    auto function = real<int (*)(void*, void*, void*)>("AIspAddFrame");
    return function ? function(handle, frame, output) : -1;
}

EXPORT int AIspRun(void* handle) {
    {
        Locked lock;
        if (handle != nullptr && handle == g_picture.handle) merge();
        g_picture = {};
    }
    auto function = real<int (*)(void*)>("AIspRun");
    return function ? function(handle) : -1;
}
