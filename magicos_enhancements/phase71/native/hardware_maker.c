/*
 * MagicOS sets ro.product.manufacturer to HONOR. The panorama and 960 fps libraries need the maker of the phone itself, which
 * the vendor partition still knows. This library loads them, so that their property reads arrive here first.
 * Nothing else in the process or in the system sees a different value.
 */
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>
#include <sys/system_properties.h>

#define PUBLIC __attribute__((visibility("default")))
#define SYSTEM_MAKER "ro.product.manufacturer"
#define HARDWARE_MAKER "ro.product.vendor.manufacturer"

typedef void (*property_reader)(void *cookie, const char *name, const char *value, uint32_t serial);
typedef void *(*symbol_lookup)(void *handle, const char *name);

struct request {
    property_reader reader;
    void *cookie;
};

static int read_property(const char *name, char *value) {
    return __system_property_get(strcmp(name, SYSTEM_MAKER) == 0 ? HARDWARE_MAKER : name, value);
}

static void forward(void *cookie, const char *name, const char *value, uint32_t serial) {
    const struct request *request = cookie;
    char maker[PROP_VALUE_MAX];
    if (strcmp(name, SYSTEM_MAKER) == 0 && read_property(name, maker) > 0) {
        value = maker;
    }
    request->reader(request->cookie, name, value, serial);
}

static void read_with_callback(const prop_info *property, property_reader reader, void *cookie) {
    struct request request = {reader, cookie};
    __system_property_read_callback(property, forward, &request);
}

static symbol_lookup system_lookup(void) {
    static symbol_lookup lookup;
    if (!lookup) {
        lookup = (symbol_lookup) dlvsym(dlopen("libdl.so", RTLD_NOW), "dlsym", "LIBC");
    }
    return lookup;
}

PUBLIC void *dlsym(void *handle, const char *name) {
    if (strcmp(name, "__system_property_read_callback") == 0) {
        return (void *) read_with_callback;
    }
    if (strcmp(name, "__system_property_get") == 0) {
        return (void *) read_property;
    }
    return system_lookup()(handle, name);
}
