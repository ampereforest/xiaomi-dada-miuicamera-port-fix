#pragma once

#include <stdint.h>

// Merges full-size Bayer frames of one exposure into the first one, in place.
//
// Every other frame is aligned to frames[0] tile by tile, in steps of two pixels so that the colour
// pattern stays intact, and averaged in where it agrees with it. Where something moved, the first
// frame is kept. `stride` is in pixels. Returns false, with frames[0] untouched, if memory is short.
bool mergeRawFrames(uint16_t* const* frames, int count, int width, int height, int stride, int black);
