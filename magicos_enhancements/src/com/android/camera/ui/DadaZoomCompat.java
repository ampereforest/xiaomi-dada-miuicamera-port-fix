package com.android.camera.ui;

import android.util.Log;
import android.util.SparseArray;

import java.util.Arrays;

/**
 * Zoom chip post-processing for the Xiaomi 15 (dada) rear camera set
 * (0.6x ultra-wide, 1x main, 2.6x / 60 mm telephoto).
 *
 * Wraps com.android.camera.data.data.j.V(int mode, boolean) (renamed V_dada):
 *  - any rear chip list that offers the 2.6x telephoto gains a 5x tele crop chip after it
 *    (Photo 0xa3, Video 0xa2, Pro 0xa7, Documents and other 2.6x modes);
 *  - rear Portrait (0xab) gets 1x / 2.6x lens picks when the stock resolver has none.
 */
public final class DadaZoomCompat {
    private static final String TAG = "DadaZoom";
    private static final int MODE_PORTRAIT = 0xab;
    private static final float TELE = 2.6f;
    private static final float TELE_5X = 5.0f;
    private static final float EPS = 0.05f;
    private static final SparseArray<String> LAST = new SparseArray<>();

    private DadaZoomCompat() {
    }

    private static boolean has(float[] chips, float value) {
        for (float c : chips) {
            if (Math.abs(c - value) < EPS) {
                return true;
            }
        }
        return false;
    }

    public static float[] chips(int mode, boolean front, float[] in) {
        float[] out = in;
        if (!front) {
            if (mode == MODE_PORTRAIT) {
                if (in == null || in.length < 2) {
                    out = new float[] {1.0f, TELE};
                }
            } else if (in != null && has(in, TELE) && !has(in, TELE_5X)) {
                out = Arrays.copyOf(in, in.length + 1);
                out[in.length] = TELE_5X;
                Arrays.sort(out);
            }
        }
        String sig = (front ? "F" : "R") + Arrays.toString(in) + "->" + Arrays.toString(out);
        synchronized (LAST) {
            if (!sig.equals(LAST.get(mode))) {
                LAST.put(mode, sig);
                Log.i(TAG, "mode=0x" + Integer.toHexString(mode) + " " + sig);
            }
        }
        return out;
    }
}
