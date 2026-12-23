// Lets the first "AI Camera" photo after opening the camera get its enhancement.
//
// Xiaomi's plug-in starts loading the enhancement model on a second thread at the first photo and
// processes that same photo at once. The model is not ready then, so the plug-in saves the photo
// without the enhancement. Here processing waits until the loading thread has finished.

#include <android/log.h>
#include <dlfcn.h>
#include <stdint.h>
#include <time.h>

#define PROCESS _ZN12MiaiiePlugin16onProcessRequestERN7mialgo213MiImageBufferES2_
#define NAME_OF(symbol) #symbol
#define TEXT(symbol) NAME_OF(symbol)

namespace {

// Field of MiaiiePlugin: 0 while the model is not loaded, 1 when it is ready, anything else on failure.
constexpr size_t kModelState = 0x18;
constexpr int kLoading = 0;
constexpr int kStepMs = 2;
constexpr int kMaxWaitMs = 800;

int modelState(const void* plugin) {
    return __atomic_load_n(reinterpret_cast<const int*>(static_cast<const char*>(plugin) + kModelState), __ATOMIC_ACQUIRE);
}

// The plug-in is loaded by the engine, not globally, so RTLD_NEXT does not find it.
void* realFunction() {
    void* library = dlopen("/odm/lib64/camera/plugins/com.xiaomi.plugin.miaiie.so", RTLD_NOW | RTLD_NOLOAD);
    if (library == nullptr) return nullptr;
    void* function = dlsym(library, TEXT(PROCESS));
    dlclose(library);
    return function;
}

}  // namespace

extern "C" __attribute__((visibility("default"))) int PROCESS(void* plugin, void* input, void* output) {
    int waited = 0;
    for (; modelState(plugin) == kLoading && waited < kMaxWaitMs; waited += kStepMs) {
        const timespec step = {0, kStepMs * 1000000};
        nanosleep(&step, nullptr);
    }
    if (waited > 0) __android_log_print(ANDROID_LOG_INFO, "DadaAiie", "waited %d ms for the model, state %d", waited, modelState(plugin));
    auto function = reinterpret_cast<int (*)(void*, void*, void*)>(realFunction());
    return function ? function(plugin, input, output) : -1;
}
