// Gives the camera provider the identity of the phone it runs on.
//
// Xiaomi's camera libraries enable tuning and whole features by ro.product.device ("dada").
// MagicOS sets that property to Honor's own name, so they fall back to "unknown phone". The true
// identity is still in ro.product.odm.*: lookups of the global names are redirected there. Only
// the camera provider loads this library, every other process keeps seeing MagicOS's values.
//
// Linked with DF_1_GLOBAL and listed as a dependency of the provider, so these functions come
// before libc's in every library the provider loads.

#include <dlfcn.h>
#include <string.h>
#include <sys/system_properties.h>

#include <atomic>

namespace {

struct Alias {
    const char* name;
    const char* source;
};

constexpr Alias kAliases[] = {
        {"ro.product.device", "ro.product.odm.device"},
        {"ro.product.product.device", "ro.product.odm.device"},
        {"ro.build.product", "ro.product.odm.device"},
        {"ro.product.name", "ro.product.odm.name"},
        {"ro.product.model", "ro.product.odm.model"},
        {"ro.product.brand", "ro.product.odm.brand"},
        {"ro.product.manufacturer", "ro.product.odm.manufacturer"},
};

const char* resolve(const char* name) {
    if (name == nullptr || strncmp(name, "ro.", 3) != 0) return name;
    for (const Alias& alias : kAliases) {
        if (strcmp(name, alias.name) == 0) return alias.source;
    }
    return name;
}

// Safe from any thread and before constructors ran: looking the symbol up twice is harmless.
template <typename Function>
Function next(std::atomic<Function>& cache, const char* symbol) {
    Function real = cache.load(std::memory_order_acquire);
    if (real == nullptr) {
        real = reinterpret_cast<Function>(dlsym(RTLD_NEXT, symbol));
        cache.store(real, std::memory_order_release);
    }
    return real;
}

std::atomic<const prop_info* (*)(const char*)> g_find;
std::atomic<int (*)(const char*, char*)> g_get;

}  // namespace

extern "C" __attribute__((visibility("default"))) const prop_info* __system_property_find(const char* name) {
    return next(g_find, "__system_property_find")(resolve(name));
}

extern "C" __attribute__((visibility("default"))) int __system_property_get(const char* name, char* value) {
    return next(g_get, "__system_property_get")(resolve(name), value);
}
