package com.android.camera.util;

import android.content.Context;
import android.content.SharedPreferences;

/**
 * LEITZPHONE theme toggle helper for Xiaomi 15 (dada) MiuiCamera 6.8.002230.0.
 *
 * Architecture adapted from Camera+_v4_mod.apk by @itzdfplayer
 * (t.me/itzdfplayer_stash2), mapped cleanly to MiuiCamera 6.8 (Sa/c.q, U8/j,
 * and CameraCommonPreferenceFragment.addCommonPreferences2).
 */
public final class DadaLeitzTheme {
    private static final String PREFS_NAME = "camera_settings_global";
    public static final String PREF_KEY = "pref_theme";
    private static final String LEITZ_CODE = "LCC";

    private static volatile Context sAppContext;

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

    /** Synchronously commits pref_theme to disk so immediate force-stop/restart never loses state. */
    public static void onPreferenceChanged(String key, Object newValue) {
        if (!PREF_KEY.equals(key) || !(newValue instanceof Boolean)) {
            return;
        }
        Context ctx = sAppContext;
        if (ctx == null) {
            return;
        }
        try {
            SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            if (sp != null) {
                sp.edit().putBoolean(PREF_KEY, (Boolean) newValue).commit();
            }
        } catch (Throwable ignored) {
        }
    }
}
