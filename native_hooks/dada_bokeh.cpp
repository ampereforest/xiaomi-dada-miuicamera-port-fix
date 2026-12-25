// Portrait photos (1x and tele): the saved picture gets the same background blur as the viewfinder.
//
// The driver blurs the viewfinder with one engine (libAncHumanPreviewBokeh: depth from one lens by a
// neural network) and the photo with another (depth from two lenses). The second one finds no depth on
// near or plain subjects: the photo is then saved without any blur, whatever aperture is chosen.
//
// Here the viewfinder's parameters are noted while it runs. When the driver has finished its own blur
// step, the untouched photo goes through the viewfinder's engine at full size with those parameters.
// The gain map of the HDR photo gets the same blur, otherwise a HDR screen would bring the detail back.
// Everything after that step (watermark, EXIF) stays as it is. If anything fails, the driver's result is kept.

#include <android/log.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <linux/dma-buf.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define LOG(...) __android_log_print(ANDROID_LOG_INFO, "DadaBokeh", __VA_ARGS__)
#define EXPORT extern "C" __attribute__((visibility("default")))

namespace {

// Interface of libAncHumanPreviewBokeh.so, read from com.mi.node.realtimebokeh.so.
struct Config {
    int32_t mode;
    int32_t power;
    const char* cache;
    const char* libraries;
    const void* model;
    size_t model_size;
    const char* model_path;
    int32_t width;
    int32_t height;
    int32_t camera;
    int32_t reserved;
};
static_assert(sizeof(Config) == 0x40);

struct Value {
    int32_t type;
    int32_t reserved;
    union {
        float f;
        int32_t i;
        const float* list;
    };
    int64_t count;
};
static_assert(sizeof(Value) == 0x18);

struct Frame {
    int32_t unknown0;
    int32_t type;
    int32_t format;
    int32_t unknown1;
    int64_t unknown2[2];
    int32_t width;
    int32_t height;
    int32_t rotation;
    int32_t stride;
    int32_t rows;
    int32_t unknown3;
    const uint8_t* y;
    size_t y_size;
    const uint8_t* uv;
    size_t uv_size;
    uint8_t unknown4[0x48];
};
static_assert(sizeof(Frame) == 0xa0);

struct Engine {
    int (*init)();
    int (*version)(const char**);
    int (*create)(void**, Config*);
    int (*set)(void*, uint32_t, Value*);
    void* unused[3];
    int (*process)(void*, Frame*, Frame*);
    void* unused2;
    int (*release)(void**);
};
static_assert(sizeof(Engine) == 0x50);

enum Parameter : uint32_t { kFNumber = 0x10000, kFocus, kStyle, kAfCode, kZoom, kCamera };
enum Type : int32_t { kInt = 2, kFloat = 8, kFloatList = 10 };

// AlgoMultiCams::MiImage and the arguments of MialgoCaptureBokehProcess, read from com.xiaomi.plugin.capbokeh.so.
struct Image {
    int32_t format;
    int32_t width;
    int32_t height;
    int32_t unknown0;
    int32_t stride[4];
    int32_t rows[4];
    int64_t unknown1[2];
    uint8_t* plane[4];
    int32_t fd[4];
};
static_assert(sizeof(Image) == 0x70);

struct Pictures {
    Image* photo;
    Image* depth;
    int64_t depth_size;
    Image* result;
    int32_t* result_depth_size;
    Image* gain_map;
    Image* result_gain_map;
    Image* original;
};

constexpr int kBlurLevel = 0;   // First argument of the blur step: place of the f-number in this list.
constexpr float kApertures[] = {0.95f, 1.1f, 1.2f, 1.4f, 1.6f, 1.8f, 2.0f, 2.2f, 2.5f, 2.8f, 3.2f, 3.5f, 4.0f,
                                4.5f, 5.0f, 5.6f, 6.3f, 7.1f, 8.0f, 9.0f, 10.0f, 11.0f, 13.0f, 14.0f, 16.0f};
constexpr int kApertureCount = sizeof(kApertures) / sizeof(kApertures[0]);
constexpr int kGrey = 1000;     // Image format of the gain map.
constexpr int kSummicron = 0;   // Plain blur, no look of its own.
constexpr int kDepthFocusX = 23;    // Depth step: place of the focus point in its arguments.
constexpr int kOffCentre = 12;

constexpr const char* kModel = "/odm/etc/camera/bokehmodel.data";
// The depth is computed on a thread of its own, arrives some frames late and fades in. How many frames that takes
// depends on the speed of the phone at that moment, so the photo is rendered until it does not change any more.
constexpr int kMinFrames = 7;
constexpr long kMaxMillis = 2000;
constexpr long kStillMillis = 300;  // Longer than the time between two depth maps.
constexpr float kStill = 0.2f;      // Mean change of the brightness, of 255. Fading in: 0.8 and more, flicker of the depth: less.
constexpr int kSampleRow = 16;
constexpr int kSampleColumn = 14;
constexpr int kFrameMillis = 34;
constexpr long kMaxAgeMillis = 1500;

// The viewfinder is judged in cells: how much of the detail (edges and noise) is left after the blur.
constexpr int kColumns = 32;
constexpr int kRows = 24;
constexpr int kStep = 4;            // Every 4th pixel is enough.
constexpr float kInFocus = 0.9f;    // Share of the detail that is left in the plane of focus.

// What the viewfinder's engine was told last.
struct Look {
    float f_number;
    float focus[4];
    int64_t focus_count;
    int32_t style;
    int32_t af_code;
    float zoom;
    int32_t camera;
    int32_t rotation;
    int32_t width;
    int32_t height;
    long time;
};

struct Cells {
    float share[kRows][kColumns];
    bool valid;
};

pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;
Look g_view;    // Viewfinder now.
Look g_shot;    // Viewfinder when the depth step of the photo began.
Cells g_view_cells;
Cells g_shot_cells;
Engine g_real;

struct Locked {
    Locked() { pthread_mutex_lock(&g_lock); }
    ~Locked() { pthread_mutex_unlock(&g_lock); }
};

long milliseconds() {
    timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

// The libraries are loaded by plug-ins, not globally, so RTLD_NEXT does not find them.
template <typename Function>
Function real(const char* library_name, const char* symbol) {
    void* library = dlopen(library_name, RTLD_NOW | RTLD_NOLOAD);
    if (library == nullptr) return nullptr;
    auto function = reinterpret_cast<Function>(dlsym(library, symbol));
    dlclose(library);
    return function;
}

int setNoted(void* handle, uint32_t parameter, Value* value) {
    if (value != nullptr) {
        Locked lock;
        switch (parameter) {
            case kFNumber: g_view.f_number = value->f; break;
            case kFocus:
                g_view.focus_count = value->count;
                if (value->list != nullptr && value->count == 4) memcpy(g_view.focus, value->list, sizeof(g_view.focus));
                break;
            case kStyle: g_view.style = value->i; break;
            case kAfCode: g_view.af_code = value->i; break;
            case kZoom: g_view.zoom = value->f; break;
            case kCamera: g_view.camera = value->i; break;
        }
    }
    return g_real.set(handle, parameter, value);
}

int detail(const Frame& frame, int left, int top, int width, int height) {
    int sum = 0;
    for (int y = top; y < top + height; y += kStep) {
        const uint8_t* row = frame.y + static_cast<size_t>(y) * frame.stride;
        for (int x = left; x < left + width - 1; x += kStep) sum += abs(row[x + 1] - row[x]);
    }
    return sum;
}

void judge(const Frame& input, const Frame& output, Cells& cells) {
    const int width = input.width / kColumns;
    const int height = input.height / kRows;
    for (int row = 0; row < kRows; row++) {
        for (int column = 0; column < kColumns; column++) {
            const int before = detail(input, column * width, row * height, width, height);
            const int after = detail(output, column * width, row * height, width, height);
            cells.share[row][column] = before > 0 ? static_cast<float>(after) / before : 0;
        }
    }
    cells.valid = true;
}

// The spot nearest to the wanted one that the viewfinder shows in focus, with its neighbours. On the
// border of two planes the engine keeps the plane it had before, a new engine could choose the other.
void moveIntoFocus(const Cells& cells, float focus[4]) {
    if (!cells.valid || focus[2] > 0 || focus[3] > 0) return;  // A face: its whole area counts.
    float best = 1e9f;
    float x = focus[0];
    float y = focus[1];
    for (int row = 1; row + 1 < kRows; row++) {
        for (int column = 1; column + 1 < kColumns; column++) {
            float share = 0;
            for (int i = -1; i <= 1; i++) {
                for (int j = -1; j <= 1; j++) share += cells.share[row + i][column + j] / 9;
            }
            const float dx = (column + 0.5f) / kColumns - focus[0];
            const float dy = (row + 0.5f) / kRows - focus[1];
            const float distance = dx * dx + dy * dy;
            if (share < kInFocus || distance >= best) continue;
            best = distance;
            x = (column + 0.5f) / kColumns;
            y = (row + 0.5f) / kRows;
        }
    }
    focus[0] = x;
    focus[1] = y;
}

int processNoted(void* handle, Frame* input, Frame* output) {
    const int error = g_real.process(handle, input, output);
    if (error == 0 && input != nullptr && output != nullptr) {
        Cells cells;
        judge(*input, *output, cells);
        Locked lock;
        g_view_cells = cells;
        g_view.rotation = input->rotation;
        g_view.width = input->width;
        g_view.height = input->height;
        g_view.time = milliseconds();
    }
    return error;
}

void sync(const Image& image, uint64_t flags) {
    dma_buf_sync request = {flags};
    if (image.fd[0] > 0) ioctl(image.fd[0], DMA_BUF_IOCTL_SYNC, &request);
}

// The engine limits its blur in pixels, so a photo needs a higher zoom value than the smaller viewfinder
// for the same look. How much higher depends on the scene too. These are the values to start with, measured
// with tools/p74_bokeh_match.py (4096x3072 against 1280x960); matchZoom() finds the one of the photo.
constexpr float kViewZooms[] = {1.0f, 1.51f, 2.0f, 2.6f, 3.24f, 4.0f};
constexpr float kNumbers[] = {0.95f, 1.4f, 2.0f, 2.8f, 4.5f, 8.0f};
constexpr int kZoomCount = sizeof(kViewZooms) / sizeof(kViewZooms[0]);
constexpr int kNumberCount = sizeof(kNumbers) / sizeof(kNumbers[0]);
constexpr float kPhotoZooms[kNumberCount][kZoomCount] = {
        {1.80f, 2.30f, 2.79f, 5.35f, 6.90f, 7.60f}, {1.80f, 2.50f, 2.79f, 5.35f, 6.90f, 7.42f},
        {1.90f, 2.50f, 3.11f, 5.35f, 7.20f, 7.42f}, {1.95f, 2.70f, 3.86f, 5.97f, 7.42f, 7.60f},
        {1.75f, 2.50f, 4.40f, 6.65f, 8.00f, 8.27f}, {1.62f, 2.10f, 2.79f, 6.65f, 8.27f, 8.80f},
};

// Place of a value in a rising list: index of the entry before it and the part of the way to the next one.
int placeIn(const float* list, int count, float value, float& part) {
    int i = 0;
    while (i + 2 < count && value > list[i + 1]) i++;
    part = (value - list[i]) / (list[i + 1] - list[i]);
    part = part < 0 ? 0 : part > 1 ? 1 : part;
    return i;
}

float zoomOfPhoto(float f_number, float zoom) {
    float down, right;
    const int row = placeIn(kNumbers, kNumberCount, f_number, down);
    const int column = placeIn(kViewZooms, kZoomCount, zoom, right);
    const float(*cell)[kZoomCount] = kPhotoZooms + row;
    const float upper = cell[0][column] + right * (cell[0][column + 1] - cell[0][column]);
    const float lower = cell[1][column] + right * (cell[1][column + 1] - cell[1][column]);
    return upper + down * (lower - upper);
}

struct Model {
    void* data = MAP_FAILED;
    size_t size = 0;
    Model() {
        const int fd = open(kModel, O_RDONLY | O_CLOEXEC);
        struct stat info;
        if (fd >= 0 && fstat(fd, &info) == 0) {
            size = info.st_size;
            data = mmap(nullptr, size, PROT_READ, MAP_PRIVATE, fd, 0);
        }
        if (fd >= 0) close(fd);
    }
    ~Model() {
        if (data != MAP_FAILED) munmap(data, size);
    }
};

void set(void* handle, const Look& look, float zoom) {
    Value value = {};
    value.type = kFloat;
    value.f = look.f_number;
    g_real.set(handle, kFNumber, &value);
    value.f = zoom;
    g_real.set(handle, kZoom, &value);
    value.type = kInt;
    value.i = look.style;
    g_real.set(handle, kStyle, &value);
    value.i = look.af_code;
    g_real.set(handle, kAfCode, &value);
    value.i = look.camera;
    g_real.set(handle, kCamera, &value);
    value = {};
    value.type = kFloatList;
    value.list = look.focus;
    value.count = look.focus_count;
    g_real.set(handle, kFocus, &value);
}

Frame frameOf(const Image& image, int rotation) {
    Frame frame = {};
    frame.type = 2;
    frame.format = 0x100;
    frame.unknown1 = 1;
    frame.width = image.width;
    frame.height = image.height;
    frame.rotation = rotation;
    frame.stride = image.stride[0];
    frame.rows = image.rows[0];
    frame.y = image.plane[0];
    frame.y_size = static_cast<size_t>(image.stride[0]) * image.rows[0];
    frame.uv = image.plane[1];
    frame.uv_size = frame.y_size / 2;
    return frame;
}

bool usable(const Image* image) {
    return image != nullptr && image->width >= 1920 && image->height >= 1080 && image->plane[0] != nullptr &&
           image->plane[1] != nullptr && image->stride[0] >= image->width && image->rows[0] >= image->height;
}

struct Buffer {
    uint8_t* data;
    explicit Buffer(size_t size) : data(static_cast<uint8_t*>(malloc(size))) {}
    ~Buffer() { free(data); }
    Buffer(const Buffer&) = delete;
    Buffer& operator=(const Buffer&) = delete;
};

// The gain map (grey, half the photo's size) goes through the engine as one more frame. The depth is
// always that of an earlier frame, so it still is the depth of the photo.
bool renderGainMap(void* handle, const Image& photo, const Pictures& pictures, const Look& look) {
    const Image* gain = pictures.gain_map;
    Image* result = pictures.result_gain_map;
    if (gain == nullptr || result == nullptr || gain->format != kGrey || result->format != kGrey) return false;
    if (gain->plane[0] == nullptr || result->plane[0] == nullptr || gain->width * 2 != photo.width ||
        gain->height * 2 != photo.height || result->width != gain->width || result->height != gain->height) {
        return false;
    }
    Image large = {};
    large.width = large.stride[0] = photo.width;
    large.height = large.rows[0] = photo.height;
    const size_t size = static_cast<size_t>(photo.width) * photo.height;
    Buffer before(size * 3 / 2);
    Buffer after(size * 3 / 2);
    if (before.data == nullptr || after.data == nullptr) return false;
    sync(*gain, DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
    for (int y = 0; y < gain->height; y++) {
        const uint8_t* from = gain->plane[0] + static_cast<size_t>(y) * gain->stride[0];
        uint8_t* to = before.data + static_cast<size_t>(y) * 2 * photo.width;
        for (int x = 0; x < gain->width; x++) to[2 * x] = to[2 * x + 1] = from[x];
        memcpy(to + photo.width, to, photo.width);
    }
    sync(*gain, DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
    memset(before.data + size, 128, size / 2);
    large.plane[0] = before.data;
    large.plane[1] = before.data + size;
    Frame input = frameOf(large, look.rotation);
    large.plane[0] = after.data;
    large.plane[1] = after.data + size;
    Frame output = frameOf(large, look.rotation);
    if (g_real.process(handle, &input, &output) != 0) return false;
    sync(*result, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    for (int y = 0; y < result->height; y++) {
        const uint8_t* upper = after.data + static_cast<size_t>(y) * 2 * photo.width;
        const uint8_t* lower = upper + photo.width;
        uint8_t* to = result->plane[0] + static_cast<size_t>(y) * result->stride[0];
        for (int x = 0; x < result->width; x++) to[x] = (upper[2 * x] + upper[2 * x + 1] + lower[2 * x] + lower[2 * x + 1] + 2) / 4;
    }
    sync(*result, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    return true;
}

// Mean change of the picture's brightness since the last call.
float changeOf(const Frame& frame, uint8_t* before) {
    long sum = 0;
    int count = 0;
    for (int y = 0; y < frame.height; y += kSampleRow) {
        const uint8_t* row = frame.y + static_cast<size_t>(y) * frame.stride;
        for (int x = 0; x < frame.width; x += kSampleColumn) {
            sum += abs(row[x] - before[count]);
            before[count++] = row[x];
        }
    }
    return static_cast<float>(sum) / count;
}

void* createEngine(const Model& model, int width, int height) {
    Config config = {};
    config.mode = 2;
    config.cache = "/data/vendor/camera/";
    config.libraries = "/odm/lib64";
    config.model = model.data;
    config.model_size = model.size;
    config.width = width;
    config.height = height;
    config.camera = 1;
    void* handle = nullptr;
    return g_real.create(&handle, &config) == 0 ? handle : nullptr;
}

// Returns the number of frames, 0 after an error.
int renderUntilStill(void* handle, Frame& input, Frame& output) {
    Buffer before(static_cast<size_t>(output.width / kSampleColumn + 1) * (output.height / kSampleRow + 1));
    if (before.data == nullptr) return 0;
    const long begin = milliseconds();
    long changed = begin;
    int frames = 0;
    for (;;) {
        const long start = milliseconds();
        if (frames >= kMinFrames && (start - changed >= kStillMillis || start - begin >= kMaxMillis)) break;
        if (g_real.process(handle, &input, &output) != 0) return 0;
        if (changeOf(output, before.data) >= kStill) changed = milliseconds();
        frames++;
        const long rest = kFrameMillis - (milliseconds() - start);
        if (rest > 0) usleep(rest * 1000);
    }
    return frames;
}

// Brightness at the size of the viewfinder: mean of the pixels that fall into each of its pixels.
void reduce(const Frame& from, int width, int height, uint8_t* to) {
    for (int y = 0; y < height; y++) {
        const int top = y * from.height / height;
        const int bottom = (y + 1) * from.height / height;
        for (int x = 0; x < width; x++) {
            const int left = x * from.width / width;
            const int right = (x + 1) * from.width / width;
            int sum = 0;
            for (int row = top; row < bottom; row++) {
                const uint8_t* line = from.y + static_cast<size_t>(row) * from.stride;
                for (int column = left; column < right; column++) sum += line[column];
            }
            *to++ = sum / ((bottom - top) * (right - left));
        }
    }
}

// The photo at the size of the viewfinder, blurred by the engine with the values of the viewfinder.
// Rendered on a thread of its own, while the photo waits for its depth.
struct Goal {
    const Model& model;
    const Look& look;
    const Frame& photo;
    int width;
    int height;
    Buffer plain;
    Buffer blurred;
    bool valid = false;
    pthread_t thread;
    bool running;

    Goal(const Model& from, const Look& seen, const Frame& picture)
        : model(from), look(seen), photo(picture), width(seen.width), height(seen.height),
          plain(size() * 3 / 2), blurred(size() * 3 / 2) {
        // Same shape and at least twice as large, otherwise the start values are used.
        const bool fits = photo.width >= 2 * width && photo.width * height == photo.height * width && !(width & 1) && !(height & 1);
        running = fits && plain.data != nullptr && blurred.data != nullptr && pthread_create(&thread, nullptr, run, this) == 0;
    }
    ~Goal() { ready(); }

    size_t size() const { return static_cast<size_t>(width) * height; }

    bool ready() {
        if (running) pthread_join(thread, nullptr);
        running = false;
        return valid;
    }

    static void* run(void* self) {
        static_cast<Goal*>(self)->render();
        return nullptr;
    }

    void render() {
        reduce(photo, width, height, plain.data);
        uint8_t* to = plain.data + size();
        for (int y = 0; y < height / 2; y++) {
            const uint8_t* line = photo.uv + static_cast<size_t>(y * photo.height / height) * photo.stride;
            for (int x = 0; x < width / 2; x++) {
                const int column = x * photo.width / width * 2;
                *to++ = line[column];
                *to++ = line[column + 1];
            }
        }
        void* handle = createEngine(model, width, height);
        if (handle == nullptr) return;
        set(handle, look, look.zoom);
        Image image = {};
        image.width = image.stride[0] = width;
        image.height = image.rows[0] = height;
        image.plane[0] = plain.data;
        image.plane[1] = plain.data + size();
        Frame input = frameOf(image, look.rotation);
        image.plane[0] = blurred.data;
        image.plane[1] = blurred.data + size();
        Frame output = frameOf(image, look.rotation);
        valid = renderUntilStill(handle, input, output) > 0;
        g_real.release(&handle);
    }

    // Mean difference in the blurred parts, of 255.
    float differenceTo(const Frame& result, uint8_t* scratch) const {
        reduce(result, width, height, scratch);
        long sum = 0;
        long count = 0;
        for (size_t i = 0; i < size(); i++) {
            if (abs(blurred.data[i] - plain.data[i]) <= 1) continue;
            sum += abs(scratch[i] - blurred.data[i]);
            count++;
        }
        return count > 0 ? static_cast<float>(sum) / count : 0;
    }
};

constexpr float kZoomStep = 1.12f;
constexpr int kMaxSteps = 2;        // The right value never was further away. More would hide that the engine saw another plane.
constexpr float kGoodMatch = 0.4f;  // Of 255. Below that nobody sees a difference, e.g. at f/16.

// Leaves the photo rendered with the zoom value that comes closest to the viewfinder.
bool matchZoom(void* handle, const Look& look, Goal& goal, Frame& input, Frame& output, float zoom) {
    if (!goal.ready()) return true;
    Buffer scratch(goal.size());
    if (scratch.data == nullptr) return true;
    float shown = zoom;
    const auto show = [&](float value) {    // The second frame has the new value everywhere.
        shown = value;
        set(handle, look, value);
        return g_real.process(handle, &input, &output) == 0 && g_real.process(handle, &input, &output) == 0;
    };
    const float first = goal.differenceTo(output, scratch.data);
    float best = first;
    float best_zoom = zoom;
    constexpr float kSteps[] = {kZoomStep, 1 / kZoomStep};
    for (const float step : kSteps) {
        for (int i = 0; i < kMaxSteps && best > kGoodMatch; i++) {
            const float value = best_zoom * step;
            if (!show(value)) return false;
            const float difference = goal.differenceTo(output, scratch.data);
            if (difference >= best) break;
            best = difference;
            best_zoom = value;
        }
        if (best_zoom != zoom) break;       // This was the right direction.
    }
    LOG("zoom value %.2f -> %.2f, difference to the viewfinder %.2f -> %.2f of 255", zoom, best_zoom, first, best);
    return shown == best_zoom || show(best_zoom);
}

// Renders into the driver's result pictures. The engine writes them only when a frame succeeds.
bool render(const Pictures& pictures, const Look& look) {
    const Image& photo = *pictures.photo;
    Image& result = *pictures.result;
    Model model;
    if (model.data == MAP_FAILED) return false;
    void* handle = createEngine(model, photo.width, photo.height);
    if (handle == nullptr) return false;
    const float zoom = zoomOfPhoto(look.f_number, look.zoom);
    set(handle, look, zoom);
    Frame input = frameOf(photo, look.rotation);
    Frame output = frameOf(result, look.rotation);
    sync(photo, DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
    sync(result, DMA_BUF_SYNC_START | DMA_BUF_SYNC_RW);
    bool done;
    {
        Goal goal(model, look, input);
        done = renderUntilStill(handle, input, output) > 0 && matchZoom(handle, look, goal, input, output, zoom);
    }
    sync(result, DMA_BUF_SYNC_END | DMA_BUF_SYNC_RW);
    sync(photo, DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
    if (done) renderGainMap(handle, photo, pictures, look);
    g_real.release(&handle);
    return done;
}

// The viewfinder at the moment of this photo, false if there is none.
bool takeLook(Look& look) {
    Locked lock;
    // The driver's combined depth step does not pass the function below: then the viewfinder is still the one of the photo.
    const bool noted = g_shot.width != 0;
    look = noted ? g_shot : g_view;
    moveIntoFocus(noted ? g_shot_cells : g_view_cells, look.focus);
    g_shot.width = 0;
    return look.width != 0 && milliseconds() - look.time < kMaxAgeMillis;
}

void copyPlanes(const Image& from, uint8_t* to) {
    const size_t size = static_cast<size_t>(from.stride[0]) * from.rows[0];
    memcpy(to, from.plane[0], size);
    memcpy(to + size, from.plane[1], size / 2);
}

void copyPlanes(const uint8_t* from, Image& to) {
    const size_t size = static_cast<size_t>(to.stride[0]) * to.rows[0];
    sync(to, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    memcpy(to.plane[0], from, size);
    memcpy(to.plane[1], from + size, size / 2);
    sync(to, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
}

// Master lenses: the driver draws their look (dark corners, glow) in its blur step, stronger with a lower
// f-number. It gets the blurred picture for that. The untouched photo is put back, the file keeps a copy.
template <typename Function>
int withLensLook(Function function, void* handle, int32_t* parameters, Pictures* pictures, const Look& look, bool& done) {
    Image& photo = *pictures->photo;
    auto* source = static_cast<uint8_t*>(malloc(static_cast<size_t>(photo.stride[0]) * photo.rows[0] * 3 / 2));
    done = source != nullptr && render(*pictures, look);
    if (!done) {
        free(source);
        return function(handle, parameters, pictures);
    }
    copyPlanes(photo, source);
    const Image& blurred = *pictures->result;
    for (int plane = 0; plane < 2; plane++) {
        const int rows = photo.height >> plane;
        for (int y = 0; y < rows; y++) {
            memcpy(photo.plane[plane] + static_cast<size_t>(y) * photo.stride[0],
                   blurred.plane[plane] + static_cast<size_t>(y) * blurred.stride[0], photo.width);
        }
    }
    sync(photo, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    sync(photo, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    Image* const gain_map = pictures->gain_map;
    Image blurred_gain_map;
    if (gain_map != nullptr && pictures->result_gain_map != nullptr) {
        blurred_gain_map = *pictures->result_gain_map;
        pictures->gain_map = &blurred_gain_map;
    }
    const int error = function(handle, parameters, pictures);
    pictures->gain_map = gain_map;
    copyPlanes(source, photo);
    free(source);
    return error;
}

}  // namespace

EXPORT int _anc_human_effects_preview_bokeh_get_api_impl(Engine* table, int size, int major, int minor, int build) {
    auto function = real<int (*)(Engine*, int, int, int, int)>("libAncHumanPreviewBokeh.so",
                                                               "_anc_human_effects_preview_bokeh_get_api_impl");
    if (function == nullptr) return 1;
    const int error = function(table, size, major, minor, build);
    if (error == 0 && table != nullptr && size == sizeof(Engine)) {
        Locked lock;
        g_real = *table;
        g_view = {};
        g_view_cells = {};
        table->set = setNoted;
        table->process = processNoted;
    }
    return error;
}

EXPORT int MialgoBokehDepthProcess(void* handle, int32_t* parameters) {
    Look look;
    {
        Locked lock;
        look = g_shot = g_view;
        g_shot_cells = g_view_cells;
    }
    auto function = real<int (*)(void*, int32_t*)>("libmialgo_bokeh_depth.so", "MialgoBokehDepthProcess");
    if (function == nullptr) return -1;
    // With a near subject the driver gives up, and the photo would be without the look of its master lens. It
    // checks that only while the focus point is within 10 pixels of the centre, that is until somebody taps.
    if (parameters == nullptr || look.style == kSummicron) return function(handle, parameters);
    parameters[kDepthFocusX] += kOffCentre;
    const int error = function(handle, parameters);
    parameters[kDepthFocusX] -= kOffCentre;
    return error;
}

EXPORT int MialgoCaptureBokehProcess(void* handle, int32_t* parameters, Pictures* pictures) {
    auto function = real<int (*)(void*, int32_t*, Pictures*)>("libmiphone_capture_bokeh.so", "MialgoCaptureBokehProcess");
    if (function == nullptr) return -1;
    Look look;
    if (parameters == nullptr || pictures == nullptr || !takeLook(look) || !usable(pictures->photo) || !usable(pictures->result) ||
        pictures->photo->width != pictures->result->width || pictures->photo->height != pictures->result->height) {
        LOG("driver's picture kept");
        return function(handle, parameters, pictures);
    }
    const long start = milliseconds();
    const int level = parameters[kBlurLevel];
    if (level >= 0 && level < kApertureCount) look.f_number = kApertures[level];
    int error;
    bool done;
    if (look.style == kSummicron) {
        error = function(handle, parameters, pictures);
        done = error == 0 && render(*pictures, look);
    } else {
        error = withLensLook(function, handle, parameters, pictures, look, done);
    }
    LOG("photo %dx%d f/%.2f zoom %.2f style %d focus %.3f %.3f: blurred like the viewfinder %d, %ld ms", pictures->photo->width,
        pictures->photo->height, look.f_number, look.zoom, look.style, look.focus[0], look.focus[1], done, milliseconds() - start);
    return error;
}
