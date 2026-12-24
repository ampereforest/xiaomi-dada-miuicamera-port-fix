package com.android.camera.util;

/** Fastshot needs lens data of the phone, which this port lacks. The values are those of the phone's own camera app. */
public final class DadaFastshot {
    private static final int TELEPHOTO = 3;

    private DadaFastshot() {
    }

    /** What the sharp range of a focus distance is worked out from: 0 for "calculate", focal length (mm), blur circle. */
    public static float[] focusRange(int lens) {
        return lens == TELEPHOTO ? new float[] {0, 9f, 1.28f} : new float[] {0, 6.55f, 2.4f};
    }
}
