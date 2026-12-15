package com.android.camera.util;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.util.Log;

import java.lang.ref.WeakReference;
import java.lang.reflect.Field;
import java.lang.reflect.Method;

/**
 * LEITZPHONE theme instant-apply toggle helper for Xiaomi 15 (dada) MiuiCamera 6.8.002230.0.
 *
 * Architecture adapted from Camera+_v4_mod.apk by @itzdfplayer
 * (t.me/itzdfplayer_stash2), extended for zero-restart live theme switching across
 * Sa/c.q, q9/a.a, Y6/k.a, i2/a.a, g2/a$a.a, and Gg/s$a.d.
 */
public final class DadaLeitzTheme {
    private static final String TAG = "DadaLeitzTheme";
    private static final String PREFS_NAME = "camera_settings_global";
    public static final String PREF_KEY = "pref_theme";
    private static final String LEITZ_CODE = "LCC";

    private static volatile Context sAppContext;
    private static volatile boolean sPendingThemeApply = false;
    private static volatile WeakReference<Object> sWatermarkCfgRef = null;

    private DadaLeitzTheme() {}

    /** Must be called at the top of CameraAppImpl.attachBaseContext before Sa/c.<clinit>. */
    public static void initAppContext(Context ctx) {
        if (ctx != null && sAppContext == null) {
            Context app = ctx.getApplicationContext();
            sAppContext = (app != null) ? app : ctx;
        }
    }

    public static boolean isLeitzThemeEnabled() {
        Context ctx = sAppContext;
        if (ctx == null) {
            return false;
        }
        try {
            SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            return sp != null && sp.getBoolean(PREF_KEY, false);
        } catch (Throwable t) {
            return false;
        }
    }

    /** Overrides ro.theme_customize ("LCC" when enabled, original stock value when disabled). */
    public static String overrideLeitzThemeProp(String original) {
        if (isLeitzThemeEnabled()) {
            return LEITZ_CODE;
        }
        return (original != null) ? original : "";
    }

    /** Hooked into U8/j after initializing LGg/s$a so watermark theme updates live without restart. */
    public static void registerWatermarkConfig(Object wmCfg) {
        if (wmCfg != null) {
            sWatermarkCfgRef = new WeakReference<Object>(wmCfg);
        }
    }

    /** Synchronously commits pref_theme and arms instant live theme switch on return to Camera. */
    public static void onPreferenceChanged(String key, Object newValue) {
        if (!PREF_KEY.equals(key) || !(newValue instanceof Boolean)) {
            return;
        }
        Context ctx = sAppContext;
        if (ctx == null) {
            return;
        }
        boolean next = ((Boolean) newValue).booleanValue();
        try {
            SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            if (sp != null) {
                boolean prev = sp.getBoolean(PREF_KEY, false);
                sp.edit().putBoolean(PREF_KEY, next).commit();
                if (prev != next) {
                    sPendingThemeApply = true;
                    Log.i(TAG, "onPreferenceChanged: pref_theme " + prev + " -> " + next + " (armed instant apply)");
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static void invokeStaticReload(String className, String methodName) {
        try {
            Class<?> cls = Class.forName(className);
            Method m = cls.getDeclaredMethod(methodName);
            m.setAccessible(true);
            m.invoke(null);
        } catch (Throwable t) {
            Log.w(TAG, "reload " + className + "." + methodName + " err: " + t);
        }
    }

    /**
     * Hooked into ActivityBase (com/android/camera/a.smali) onRestart() right after super.onRestart():
     * Hot-swaps all 5 theme singletons + DataRepository + watermark theme and relaunches Camera
     * cleanly in-place (savedInstanceState=null, zero app kill, zero camera leak, zero CPU loop).
     */
    public static boolean maybeApplyThemeOnRestart(Activity act) {
        if (!sPendingThemeApply || act == null) {
            return false;
        }
        sPendingThemeApply = false;
        boolean enabled = isLeitzThemeEnabled();
        String propVal = enabled ? LEITZ_CODE : "";
        try {
            Class<?> sac = Class.forName("Sa.c");
            Method m = sac.getDeclaredMethod("reloadLeitzProp", String.class);
            m.setAccessible(true);
            m.invoke(null, propVal);
        } catch (Throwable t) {
            Log.w(TAG, "reload Sa.c.q err: " + t);
        }

        // Reload all static UI/icon/compat/data singletons bound to Pe/b.Y()
        invokeStaticReload("q9.a", "reload");
        invokeStaticReload("Y6.k", "reload");
        invokeStaticReload("i2.a", "reload");
        invokeStaticReload("g2.a$a", "reload");

        // Update live watermark/cloud theme config (LGg/s$a;->d)
        try {
            WeakReference<Object> ref = sWatermarkCfgRef;
            Object cfg = (ref != null) ? ref.get() : null;
            if (cfg != null) {
                Field fd = cfg.getClass().getDeclaredField("d");
                fd.setAccessible(true);
                fd.set(cfg, enabled ? "lcc" : "");
            }
        } catch (Throwable t) {
            Log.w(TAG, "update Gg.s$a.d err: " + t);
        }

        Log.i(TAG, "maybeApplyThemeOnRestart: live hot-swapped LEITZPHONE=" + enabled
                + " -> relaunching " + act.getClass().getSimpleName() + " cleanly");
        try {
            Intent restart = new Intent(act, act.getClass());
            restart.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                    | Intent.FLAG_ACTIVITY_CLEAR_TASK
                    | Intent.FLAG_ACTIVITY_NO_ANIMATION);
            act.finish();
            act.overridePendingTransition(0, 0);
            act.startActivity(restart);
            act.overridePendingTransition(0, 0);
            return true;
        } catch (Throwable t) {
            Log.e(TAG, "relaunch Camera err", t);
            return false;
        }
    }
}
