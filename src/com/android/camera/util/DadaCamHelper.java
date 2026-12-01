package com.android.camera.util;

import android.app.Application;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import android.hardware.camera2.CaptureRequest;
import android.media.CamcorderProfile;
import android.util.Log;
import android.view.View;
import android.widget.ImageView;
import android.widget.TextView;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Optional;

import b5.a;
import b5.i;

/**
 * Xiaomi 15 (dada) MiuiCamera 6.8 extensions:
 *  1. Photo mode (0xa3) swipe-down menu circular quick-toggle: "Ultrawide focus" ("On" / "Off" inside circle)
 *     - When On: disables software UltraWideLDC / EdgeWideLDC crop & resampling and sets uncropped
 *       hyper-sharp CaptureRequest tuning (EIS=OFF, AF=OFF/infinity, EDGE=HQ, NR=HQ) strictly on 0.6x
 *       ultrawide (zoom < 0.95f) in Photo mode (0xa3) without affecting any other lens or mode.
 *  2. Video mode (0xa2) Aspect Ratio "3:4" full-sensor uncropped recording across all lenses (0.6x, 1x, 2.6x, Front)
 *     - Maps selected video height tier (720p/1080p/4K) to universal 4:3 PRIVATE OUTPUT resolutions
 *       (960x720, 1440x1080, 2880x2160) supported by every Xiaomi 15 HAL camera (0..6).
 */
public final class DadaCamHelper {
    private static final String TAG = "DadaCamHelper";
    public static final int CONFIG_ULTRAWIDE_FOCUS = 0xda1;
    private static final String PREF_FILE = "dada_cam68_prefs";
    private static final String KEY_UW_FOCUS = "pref_dada_ultrawide_focus_key";

    private static volatile Boolean sUwFocusCached = null;
    private static volatile Bitmap sBadgeOn = null;
    private static volatile Bitmap sBadgeOff = null;

    private DadaCamHelper() {}

    private static Context getAppContext() {
        try {
            Class<?> g = Class.forName("com.xiaomi.camera.basic.Global");
            Object app = g.getMethod("getApplication").invoke(null);
            if (app instanceof Context) return (Context) app;
        } catch (Throwable ignored) {}
        try {
            Class<?> at = Class.forName("android.app.ActivityThread");
            Object app = at.getMethod("currentApplication").invoke(null);
            if (app instanceof Context) return (Context) app;
        } catch (Throwable ignored) {}
        return null;
    }

    public static int getCurrentMode() {
        try {
            Class<?> z = Class.forName("com.android.camera.module.Z");
            return z.getField("a").getInt(null);
        } catch (Throwable ignored) {
            return -1;
        }
    }

    public static boolean isUltrawideFocusEnabled() {
        Boolean cached = sUwFocusCached;
        if (cached != null) return cached;
        Context ctx = getAppContext();
        boolean val = false;
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences(PREF_FILE, Context.MODE_PRIVATE);
                val = sp.getBoolean(KEY_UW_FOCUS, false);
            } catch (Throwable ignored) {}
        }
        sUwFocusCached = val;
        return val;
    }

    public static boolean toggleUltrawideFocus() {
        boolean next = !isUltrawideFocusEnabled();
        sUwFocusCached = next;
        Context ctx = getAppContext();
        if (ctx != null) {
            try {
                SharedPreferences sp = ctx.getSharedPreferences(PREF_FILE, Context.MODE_PRIVATE);
                sp.edit().putBoolean(KEY_UW_FOCUS, next).apply();
            } catch (Throwable ignored) {}
        }
        Log.i(TAG, "Ultrawide focus toggled -> " + (next ? "On" : "Off"));
        return next;
    }

    /**
     * Returns true when Photo mode (0xa3) should disable software UltraWideLDC / EdgeWideLDC
     * to prevent 0.6x ultrawide distortion-warp cropping and resampling softness.
     */
    public static boolean shouldDisableUltraWideLdc() {
        return isUltrawideFocusEnabled() && getCurrentMode() == 0xa3;
    }

    /**
     * Applies crisp uncropped fixed-focus tuning strictly when:
     *  - "Ultrawide focus" toggle is On
     *  - Current mode is Photo (0xa3)
     *  - Active zoom ratio < 0.95f (0.6x ultrawide lens only; 1x/2x/2.6x/5x untouched!)
     */
    public static void applyUltrawideFocusToRequest(CaptureRequest.Builder builder) {
        if (builder == null || !isUltrawideFocusEnabled()) return;
        if (getCurrentMode() != 0xa3) return;
        try {
            Float zr = builder.get(CaptureRequest.CONTROL_ZOOM_RATIO);
            if (zr == null || zr >= 0.95f) return;
            builder.set(CaptureRequest.CONTROL_VIDEO_STABILIZATION_MODE, 0);
            builder.set(CaptureRequest.EDGE_MODE, 2);
            builder.set(CaptureRequest.NOISE_REDUCTION_MODE, 2);
            builder.set(CaptureRequest.CONTROL_AF_MODE, 0);
            builder.set(CaptureRequest.LENS_FOCUS_DISTANCE, 0.0f);
        } catch (Throwable ignored) {}
    }

    /**
     * Appends the circular "Ultrawide focus" toggle item to Photo mode (0xa3) Rear swipe-down menu
     * directly from FragmentTopMenu.Ks() (supports customizable & default top-menu pipelines).
     */
    public static void addUltrawideFocusToMenuList(java.util.List list) {
        if (list == null) return;
        if (getCurrentMode() != 0xa3) return;
        if (!isRearCamera()) return;
        try {
            for (Object o : list) {
                if (o instanceof i && ((i) o).c == CONFIG_ULTRAWIDE_FOCUS) {
                    return; // already present
                }
            }
            i.a builder = new i.a();
            builder.a = CONFIG_ULTRAWIDE_FOCUS;
            builder.d = new UwFocusResourceProvider();
            builder.f = new UwFocusClickListener();
            builder.h = true;
            builder.i = true;
            list.add(new i(builder));
        } catch (Throwable t) {
            Log.e(TAG, "addUltrawideFocusToMenuList failed", t);
        }
    }

    private static boolean isRearCamera() {
        try {
            Class<?> g2a = Class.forName("g2.a");
            Object t = g2a.getMethod("g").invoke(null);
            if (t != null) {
                int facing = ((Integer) t.getClass().getMethod("B").invoke(t)).intValue();
                return facing == 0;
            }
        } catch (Throwable ignored) {}
        return true;
    }

    public static void addUltrawideFocusMenuItem(ArrayList list) {
        addUltrawideFocusToMenuList(list);
    }

    /**
     * Renders crisp "On" (active Leica gold) or "Off" (white) centered inside the native circle view.
     */
    public static void bindUltrawideFocusCircle(ImageView iv, boolean isOn) {
        if (iv == null) return;
        try {
            Bitmap bmp = getStatusBadgeBitmap(isOn);
            iv.clearColorFilter();
            iv.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
            iv.setImageDrawable(new BitmapDrawable(iv.getResources(), bmp));
        } catch (Throwable t) {
            Log.e(TAG, "bindUltrawideFocusCircle failed", t);
        }
    }

    private static Bitmap getStatusBadgeBitmap(boolean isOn) {
        Bitmap cached = isOn ? sBadgeOn : sBadgeOff;
        if (cached != null && !cached.isRecycled()) return cached;

        int sz = 144;
        Bitmap bmp = Bitmap.createBitmap(sz, sz, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(isOn ? 0xFFFFCC00 : 0xFFFFFFFF);
        p.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        p.setTextAlign(Paint.Align.CENTER);
        p.setTextSize(46f);
        Paint.FontMetrics fm = p.getFontMetrics();
        float cy = (sz * 0.5f) - ((fm.ascent + fm.descent) * 0.5f);
        c.drawText(isOn ? "On" : "Off", sz * 0.5f, cy, p);

        if (isOn) sBadgeOn = bmp;
        else sBadgeOff = bmp;
        return bmp;
    }

    private static void triggerLivePreviewRefresh() {
        try {
            // Invoke ConfigChanges.bo(0xa3, false) via MiuiCamera protocol registry (LR6/c0)
            Class<?> c0 = Class.forName("R6.c0");
            Method aMethod = c0.getMethod("a");
            Object optObj = aMethod.invoke(null);
            if (optObj instanceof Optional) {
                Optional<?> opt = (Optional<?>) optObj;
                if (opt.isPresent()) {
                    Object impl = opt.get();
                    Method bo = impl.getClass().getMethod("bo", int.class, boolean.class);
                    bo.invoke(impl, 0xa3, false);
                }
            }
        } catch (Throwable ignored) {}
    }

    /**
     * Video mode 3:4 ("open_gate") universal full-sensor CamcorderProfile sizing across all lenses:
     *   - 720p  -> 960 x 720   (4:3, supported on Cam 0..6)
     *   - 1080p -> 1440 x 1080 (4:3, supported on Cam 0..6)
     *   - 4K+   -> 2880 x 2160 (4:3, supported on Cam 0..6 — Rear 0.6x/1x/2.6x + Front!)
     */
    public static void applyVideo34Profile(CamcorderProfile profile) {
        if (profile == null) return;
        int h = profile.videoFrameHeight;
        if (h <= 720) {
            profile.videoFrameWidth = 960;
            profile.videoFrameHeight = 720;
            if (profile.videoBitRate < 12000000) profile.videoBitRate = 12000000;
        } else if (h <= 1080) {
            profile.videoFrameWidth = 1440;
            profile.videoFrameHeight = 1080;
            if (profile.videoBitRate < 24000000) profile.videoBitRate = 24000000;
        } else {
            profile.videoFrameWidth = 2880;
            profile.videoFrameHeight = 2160;
            if (profile.videoBitRate < 50000000) profile.videoBitRate = 50000000;
        }
        Log.i(TAG, "applyVideo34Profile: " + profile.videoFrameWidth + "x" + profile.videoFrameHeight
                + " bitrate=" + profile.videoBitRate);
    }

    public static final class UwFocusResourceProvider implements i.b {
        @Override
        public a b(int mode) {
            boolean isOn = isUltrawideFocusEnabled();
            try {
                // R8 removed Lb5/a;-><init>()V and moved construction into Lb5/a$a;->a()Lb5/a;
                Class<?> builderCls = Class.forName("b5.a$a");
                Object ab = builderCls.getConstructor().newInstance();
                builderCls.getField("a").setInt(ab, CONFIG_ULTRAWIDE_FOCUS); // 0xda1 sentinel
                builderCls.getField("b").setInt(ab, 0); // Not Lottie
                builderCls.getField("c").setInt(ab, -1); // Use dynamic string res.f
                builderCls.getField("d").setInt(ab, -1);
                builderCls.getField("e").set(ab, isOn ? "On" : "Off");
                builderCls.getField("f").setBoolean(ab, isOn); // -> res.g (selected)
                builderCls.getField("g").setBoolean(ab, true); // -> res.h (enabled)
                builderCls.getField("i").setBoolean(ab, false); // -> res.j
                builderCls.getField("j").setBoolean(ab, false); // -> res.m (no color tint)
                a res = (a) builderCls.getMethod("a").invoke(ab);
                if (res != null) {
                    res.f = "Ultrawide focus";
                }
                return res;
            } catch (Throwable t) {
                Log.e(TAG, "UwFocusResourceProvider failed", t);
                return null;
            }
        }
    }

    public static final class UwFocusClickListener implements View.OnClickListener {
        @Override
        public void onClick(View v) {
            boolean isOn = toggleUltrawideFocus();
            if (v != null) {
                try {
                    View iv = v.findViewById(0x7f0b0422);
                    if (iv instanceof ImageView) {
                        bindUltrawideFocusCircle((ImageView) iv, isOn);
                    }
                    View tv = v.findViewById(0x7f0b0424);
                    if (tv instanceof TextView) {
                        ((TextView) tv).setTextColor(isOn ? 0xFFFFCC00 : 0xFFFFFFFF);
                    }
                    View bg = v.findViewById(0x7f0b0423);
                    if (bg != null) {
                        bg.setContentDescription("Ultrawide focus," + (isOn ? "On" : "Off"));
                    }
                } catch (Throwable ignored) {}
            }
            triggerLivePreviewRefresh();
        }
    }
}
