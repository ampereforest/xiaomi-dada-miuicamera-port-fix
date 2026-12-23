#include "raw_merge.h"

#include <pthread.h>
#include <stdlib.h>
#include <string.h>

#include <atomic>

namespace {

constexpr int kThreads = 6;
constexpr int kMaxFrames = 8;
constexpr int kBins = 64;
constexpr int kWhite = 16383;

// One brightness value per 2x2 colour cell (the sum of its four pixels), and two smaller levels.
constexpr int kLevels = 3;
constexpr int kLevelStep = 4;
constexpr int kTile[kLevels] = {32, 16, 16};
constexpr int kSearch[kLevels] = {3, 4, 6};

struct Plane {
    uint16_t* data = nullptr;
    int width = 0;
    int height = 0;
    const uint16_t* row(int y) const { return data + static_cast<size_t>(y) * width; }
    uint16_t* row(int y) { return data + static_cast<size_t>(y) * width; }
    bool allocate(int w, int h) {
        width = w;
        height = h;
        data = static_cast<uint16_t*>(malloc(static_cast<size_t>(w) * h * sizeof(uint16_t)));
        return data != nullptr;
    }
    ~Plane() { free(data); }
};

struct Shift {
    int16_t x, y;
};

struct Shifts {
    Shift* data = nullptr;
    int columns = 0;
    int rows = 0;
    bool allocate(const Plane& plane, int tile) {
        columns = (plane.width + tile - 1) / tile;
        rows = (plane.height + tile - 1) / tile;
        data = static_cast<Shift*>(calloc(static_cast<size_t>(columns) * rows, sizeof(Shift)));
        return data != nullptr;
    }
    Shift& at(int column, int row) { return data[row * columns + column]; }
    const Shift& at(int column, int row) const { return data[row * columns + column]; }
    ~Shifts() { free(data); }
};

struct Pyramid {
    Plane level[kLevels];
};

int clamp(int value, int low, int high) { return value < low ? low : value > high ? high : value; }

template <typename Body>
struct Job {
    const Body* body;
    std::atomic<int> next{0};
    int count;
    static void* run(void* argument) {
        auto* job = static_cast<Job*>(argument);
        for (int i; (i = job->next.fetch_add(1)) < job->count;) (*job->body)(i);
        return nullptr;
    }
};

// Calls body(0) ... body(count - 1) on several threads. The caller works too, so it always finishes.
template <typename Body>
void parallel(int count, const Body& body) {
    Job<Body> job;
    job.body = &body;
    job.count = count;
    pthread_t threads[kThreads - 1];
    int started = 0;
    while (started < kThreads - 1 && pthread_create(&threads[started], nullptr, Job<Body>::run, &job) == 0) started++;
    Job<Body>::run(&job);
    for (int i = 0; i < started; i++) pthread_join(threads[i], nullptr);
}

bool buildPyramid(const uint16_t* raw, int width, int height, int stride, Pyramid& pyramid) {
    Plane& full = pyramid.level[0];
    if (!full.allocate(width / 2, height / 2)) return false;
    parallel(full.height, [&](int y) {
        const uint16_t* a = raw + static_cast<size_t>(2 * y) * stride;
        const uint16_t* b = a + stride;
        uint16_t* out = full.row(y);
        for (int x = 0; x < full.width; x++) out[x] = static_cast<uint16_t>(a[2 * x] + a[2 * x + 1] + b[2 * x] + b[2 * x + 1]);
    });
    for (int l = 1; l < kLevels; l++) {
        const Plane& fine = pyramid.level[l - 1];
        Plane& coarse = pyramid.level[l];
        if (!coarse.allocate(fine.width / kLevelStep, fine.height / kLevelStep)) return false;
        parallel(coarse.height, [&](int y) {
            uint16_t* out = coarse.row(y);
            for (int x = 0; x < coarse.width; x++) {
                uint32_t sum = 0;
                for (int j = 0; j < kLevelStep; j++) {
                    const uint16_t* in = fine.row(y * kLevelStep + j) + x * kLevelStep;
                    for (int i = 0; i < kLevelStep; i++) sum += in[i];
                }
                out[x] = static_cast<uint16_t>(sum / (kLevelStep * kLevelStep));
            }
        });
    }
    return true;
}

uint32_t difference(const Plane& a, const Plane& b, int x, int y, int width, int height, Shift shift) {
    uint32_t sum = 0;
    for (int j = 0; j < height; j++) {
        const uint16_t* p = a.row(y + j) + x;
        const uint16_t* q = b.row(y + j + shift.y) + x + shift.x;
        for (int i = 0; i < width; i++) sum += static_cast<uint32_t>(p[i] > q[i] ? p[i] - q[i] : q[i] - p[i]);
    }
    return sum;
}

// Keeps the shifted tile inside the picture.
Shift inside(const Plane& plane, int x, int y, int width, int height, int dx, int dy) {
    return {static_cast<int16_t>(clamp(dx, -x, plane.width - width - x)),
            static_cast<int16_t>(clamp(dy, -y, plane.height - height - y))};
}

void align(const Plane& base, const Plane& other, int level, const Shifts* coarse, Shifts& result) {
    const int tile = kTile[level];
    const int search = kSearch[level];
    parallel(result.rows, [&](int row) {
        for (int column = 0; column < result.columns; column++) {
            const int x = column * tile;
            const int y = row * tile;
            const int width = clamp(base.width - x, 1, tile);
            const int height = clamp(base.height - y, 1, tile);
            Shift start = {0, 0};
            if (coarse != nullptr) {
                const int size = kTile[level + 1] * kLevelStep;
                start = coarse->at(clamp(x / size, 0, coarse->columns - 1), clamp(y / size, 0, coarse->rows - 1));
            }
            const int scale = coarse != nullptr ? kLevelStep : 1;
            const Shift centre = inside(base, x, y, width, height, start.x * scale, start.y * scale);
            const uint32_t expected = difference(base, other, x, y, width, height, centre);
            // In flat areas noise decides: a shift must be clearly better than the prediction.
            const uint32_t penalty = expected / 64;
            Shift best = centre;
            uint32_t lowest = expected;
            for (int dy = -search; dy <= search; dy++) {
                for (int dx = -search; dx <= search; dx++) {
                    const Shift shift = inside(base, x, y, width, height, centre.x + dx, centre.y + dy);
                    const uint32_t cost = difference(base, other, x, y, width, height, shift) +
                                          penalty * static_cast<uint32_t>(abs(dx) + abs(dy));
                    if (cost < lowest) {
                        lowest = cost;
                        best = shift;
                    }
                }
            }
            result.at(column, row) = best;
        }
    });
}

int binOf(int cell, int black) {
    const int signal = cell - 4 * black;
    return signal <= 0 ? 0 : clamp(signal * kBins / (4 * (kWhite - black)), 0, kBins - 1);
}

int compareFloats(const void* a, const void* b) {
    const float x = *static_cast<const float*>(a);
    const float y = *static_cast<const float*>(b);
    return (x > y) - (x < y);
}

// Mean absolute difference between two aligned frames for each brightness: the noise. The lower
// third of the tiles is used, which leaves out tiles with movement or alignment errors.
bool measureNoise(const Plane& base, const Plane& other, const Shifts& shifts, int black, float* noise) {
    const int tile = kTile[0];
    const int tiles = shifts.columns * shifts.rows;
    auto* values = static_cast<float*>(malloc(sizeof(float) * tiles));
    auto* bins = static_cast<uint8_t*>(malloc(tiles));
    auto* sorted = static_cast<float*>(malloc(sizeof(float) * tiles));
    const bool ok = values != nullptr && bins != nullptr && sorted != nullptr;
    if (ok) {
        parallel(shifts.rows, [&](int row) {
            for (int column = 0; column < shifts.columns; column++) {
                const int x = column * tile;
                const int y = row * tile;
                const int width = clamp(base.width - x, 1, tile);
                const int height = clamp(base.height - y, 1, tile);
                uint32_t sum = 0;
                for (int j = 0; j < height; j++) {
                    const uint16_t* p = base.row(y + j) + x;
                    for (int i = 0; i < width; i++) sum += p[i];
                }
                const int index = row * shifts.columns + column;
                bins[index] = static_cast<uint8_t>(binOf(static_cast<int>(sum / (width * height)), black));
                values[index] = static_cast<float>(difference(base, other, x, y, width, height, shifts.at(column, row))) /
                                static_cast<float>(width * height);
            }
        });
        float last = 0;
        for (int bin = 0; bin < kBins; bin++) {
            int found = 0;
            for (int i = 0; i < tiles; i++) {
                if (bins[i] == bin) sorted[found++] = values[i];
            }
            if (found >= 12) {
                qsort(sorted, found, sizeof(float), compareFloats);
                last = sorted[found / 3];
            }
            noise[bin] = last;
        }
        for (int bin = kBins - 2; bin >= 0; bin--) {
            if (noise[bin] == 0) noise[bin] = noise[bin + 1];
        }
    }
    free(values);
    free(bins);
    free(sorted);
    return ok && noise[0] > 0;
}

struct Other {
    const uint16_t* raw;
    Pyramid pyramid;
    Shifts shifts;
    float noise[kBins];
};

// Agreement of one colour cell row, 0 ... 256: full below one noise unit, none above 2.2 of them. The
// 3x3 mean is compared, so noise alone rarely lowers it and small movements still do.
void agreement(const Plane& base, const Other& other, int y, int black, uint16_t* weights) {
    const Plane& plane = other.pyramid.level[0];
    const int tile = kTile[0];
    const uint16_t* p[3];
    for (int j = 0; j < 3; j++) p[j] = base.row(clamp(y + j - 1, 0, base.height - 1));
    for (int column = 0; column < other.shifts.columns; column++) {
        const Shift shift = other.shifts.at(column, y / tile);
        const uint16_t* q[3];
        for (int j = 0; j < 3; j++) q[j] = plane.row(clamp(y + j - 1 + shift.y, 0, plane.height - 1));
        const int first = column * tile;
        const int end = clamp(first + tile, 0, base.width);
        for (int x = first; x < end; x++) {
            int sum = 0;
            for (int i = -1; i <= 1; i++) {
                const int u = clamp(x + i, 0, base.width - 1);
                const int v = clamp(x + i + shift.x, 0, plane.width - 1);
                for (int j = 0; j < 3; j++) sum += p[j][u] - q[j][v];
            }
            const float unit = 1.25f * other.noise[binOf(p[1][x], black)];
            const float distance = static_cast<float>(abs(sum)) / (9.0f * unit);
            const float weight = (2.2f - distance) * (256.0f / 1.2f);
            weights[x] = static_cast<uint16_t>(weight <= 0 ? 0 : weight >= 256 ? 256 : weight);
        }
    }
}

}  // namespace

bool mergeRawFrames(uint16_t* const* frames, int count, int width, int height, int stride, int black) {
    if (count < 2 || count > kMaxFrames) return false;
    Pyramid base;
    Other others[kMaxFrames - 1];
    const int number = count - 1;
    if (!buildPyramid(frames[0], width, height, stride, base)) return false;
    for (int n = 0; n < number; n++) {
        Other& other = others[n];
        other.raw = frames[n + 1];
        if (!buildPyramid(other.raw, width, height, stride, other.pyramid)) return false;
        Shifts coarse[kLevels];
        for (int level = kLevels - 1; level >= 0; level--) {
            Shifts& result = level == 0 ? other.shifts : coarse[level];
            if (!result.allocate(base.level[level], kTile[level])) return false;
            align(base.level[level], other.pyramid.level[level], level, level == kLevels - 1 ? nullptr : &coarse[level + 1],
                  result);
        }
        if (!measureNoise(base.level[0], other.pyramid.level[0], other.shifts, black, other.noise)) return false;
    }
    const Plane& cells = base.level[0];
    const int tile = kTile[0];
    parallel(others[0].shifts.rows, [&](int row) {
        // Without memory for these a band keeps the first frame, which is a valid picture.
        // One line of weights per frame, and the weighted sums of the two pixel lines of a cell line.
        auto* weights = static_cast<uint16_t*>(malloc(sizeof(uint16_t) * cells.width));
        auto* total = static_cast<uint32_t*>(malloc(sizeof(uint32_t) * cells.width));
        auto* sums = static_cast<uint32_t*>(malloc(sizeof(uint32_t) * width * 2));
        if (weights != nullptr && total != nullptr && sums != nullptr) {
            for (int y = row * tile; y < clamp((row + 1) * tile, 0, cells.height); y++) {
                uint16_t* lines[2] = {frames[0] + static_cast<size_t>(2 * y) * stride,
                                      frames[0] + static_cast<size_t>(2 * y + 1) * stride};
                for (int x = 0; x < cells.width; x++) total[x] = 256;
                for (int j = 0; j < 2; j++) {
                    for (int x = 0; x < width; x++) sums[j * width + x] = lines[j][x] * 256u;
                }
                for (int n = 0; n < number; n++) {
                    const Other& other = others[n];
                    agreement(cells, other, y, black, weights);
                    for (int x = 0; x < cells.width; x++) total[x] += weights[x];
                    for (int column = 0; column < other.shifts.columns; column++) {
                        const Shift shift = other.shifts.at(column, row);
                        const int first = column * tile;
                        const int end = clamp(first + tile, 0, cells.width);
                        for (int j = 0; j < 2; j++) {
                            const uint16_t* in = other.raw + static_cast<size_t>(2 * (y + shift.y) + j) * stride + 2 * shift.x;
                            uint32_t* out = sums + j * width;
                            for (int x = first; x < end; x++) {
                                out[2 * x] += static_cast<uint32_t>(in[2 * x]) * weights[x];
                                out[2 * x + 1] += static_cast<uint32_t>(in[2 * x + 1]) * weights[x];
                            }
                        }
                    }
                }
                for (int j = 0; j < 2; j++) {
                    const uint32_t* in = sums + j * width;
                    for (int x = 0; x < cells.width; x++) {
                        const float share = 1.0f / static_cast<float>(total[x]);
                        lines[j][2 * x] = static_cast<uint16_t>(static_cast<float>(in[2 * x]) * share + 0.5f);
                        lines[j][2 * x + 1] = static_cast<uint16_t>(static_cast<float>(in[2 * x + 1]) * share + 0.5f);
                    }
                }
            }
        }
        free(weights);
        free(total);
        free(sums);
    });
    return true;
}
