package com.android.camera.ui;

import android.graphics.Canvas;
import android.graphics.Paint;
import java.lang.reflect.Method;

/**
 * Compatibility shim for Honor MagicOS 11 (Android 17 / API 37) where
 * Canvas.saveUnclippedLayer(int,int,int,int) and Canvas.restoreUnclippedLayer(int,Paint)
 * are absent/hidden from public reflection.
 */
public final class DadaCanvasCompat {
    private static volatile Method sSave;
    private static volatile Method sRestore;

    private DadaCanvasCompat() {}

    public static int noopSave(int left, int top, int right, int bottom) {
        return 0;
    }

    public static void noopRestore(int saveCount, Paint paint) {
    }

    public static Method getSaveMethod() {
        Method m = sSave;
        if (m != null) return m;
        try {
            m = Canvas.class.getMethod(
                    "saveUnclippedLayer", int.class, int.class, int.class, int.class);
        } catch (Throwable ignored) {
            try {
                m = DadaCanvasCompat.class.getMethod(
                        "noopSave", int.class, int.class, int.class, int.class);
            } catch (Throwable t) {
                throw new RuntimeException(t);
            }
        }
        sSave = m;
        return m;
    }

    public static Method getRestoreMethod() {
        Method m = sRestore;
        if (m != null) return m;
        try {
            m = Canvas.class.getMethod("restoreUnclippedLayer", int.class, Paint.class);
        } catch (Throwable ignored) {
            try {
                m = DadaCanvasCompat.class.getMethod("noopRestore", int.class, Paint.class);
            } catch (Throwable t) {
                throw new RuntimeException(t);
            }
        }
        sRestore = m;
        return m;
    }
}
