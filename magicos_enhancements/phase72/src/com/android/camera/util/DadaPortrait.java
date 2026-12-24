package com.android.camera.util;

import android.util.Log;

import com.android.camera.module.Z;

/**
 * Lens change of the rear Portrait mode. The camera driver sets up the pair of lenses for depth when the session is made:
 * main + ultra wide below the telephoto, main + telephoto from there on. A request for the other side of that border
 * stops the driver for good, so crossing it always starts a new session.
 */
public final class DadaPortrait {
    private static final String TAG = "DadaPortrait";
    private static final int PORTRAIT = 171;
    /** 28 mm on the 23 mm main camera. The driver's table has 23, 35, 60 and 75 mm; this one is a crop of the first. */
    private static final float BUTTON_28_MM = 1.2f;
    private static final float CROP_28_MM = 28f / 23f;
    private static final float TABLE_23_MM = 1f;
    private static final float ROUNDING = 0.005f;
    private static final String FULL_BODY = "pref_ultra_wide_bokeh_enabled";

    private DadaPortrait() {
    }

    private static boolean telephoto(float ratio) {
        return ratio >= Kr.j.h() - ROUNDING;
    }

    /** True if a button has to go straight to its ratio, because the way there would cross to the other pair of lenses. */
    public static boolean changesLens(int mode, float from, float to) {
        return mode == PORTRAIT && !g2.a.g().N() && telephoto(from) != telephoto(to);
    }

    /** The zoom ratio of Portrait has changed; true if the session is started again for it. */
    public static boolean zoomed(float from, float to, Z module) {
        if (!changesLens(PORTRAIT, from, to)) {
            return false;
        }
        Log.i(TAG, "lens change " + from + " to " + to);
        i9.i.Z8(module, false);
        return true;
    }

    /** "Full body" of phones with one Portrait button would keep the ultra wide pair, which this driver has no entry for. */
    public static void usePairOfTable() {
        Xh.a settings = g2.a.a();
        if (settings.h(FULL_BODY, false)) {
            settings.g();
            settings.n(FULL_BODY, false);
            settings.c();
        }
    }

    /** Zoom ratio sent to the camera: the one of the driver's table, or the crop for 28 mm. */
    public static float deviceRatio(float requested, float ofTable) {
        return Math.abs(requested - BUTTON_28_MM) < ROUNDING ? CROP_28_MM : ofTable;
    }

    /** Focal length for the blur, which has to be one of the driver's table. */
    public static float blurFocal(float ratio) {
        return Math.abs(ratio - CROP_28_MM) < ROUNDING ? TABLE_23_MM : ratio;
    }
}
