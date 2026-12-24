package com.android.camera.util;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import java.lang.ref.WeakReference;

/**
 * The LEITZPHONE theme switch for MiuiCamera 6.8.003500.6. The theme changes while the app runs: the switch arms a
 * change, and the next return to the viewfinder reloads the theme holders and rebuilds the screen in the same process.
 * The theme is on until the user switches it off.
 *
 * Idea from Camera+_v4_mod.apk by @itzdfplayer (t.me/itzdfplayer_stash2).
 */
public final class DadaLeitzTheme {
    private static final String PREFS_NAME = "camera_settings_global";
    private static final String PREF_KEY = "pref_theme";
    private static final String LEITZ_CODE = "LCC";

    private static Context sContext;
    private static boolean sChanged;
    private static WeakReference<Gg.s.a> sWatermark = new WeakReference<>(null);

    private DadaLeitzTheme() {
    }

    /** Called first in CameraAppImpl.attachBaseContext, before Sa.b reads the theme property. */
    public static void initAppContext(Context context) {
        sContext = context;
    }

    private static SharedPreferences preferences() {
        return sContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
    }

    private static boolean isEnabled() {
        try {
            return sContext == null || preferences().getBoolean(PREF_KEY, true);
        } catch (IllegalStateException beforeFirstUnlock) {
            return true;
        }
    }

    /** The value of ro.theme_customize: "LCC" while the switch is on. */
    public static String overrideLeitzThemeProp(String original) {
        return isEnabled() ? LEITZ_CODE : original;
    }

    public static void registerWatermarkConfig(Object config) {
        sWatermark = new WeakReference<>((Gg.s.a) config);
    }

    public static void onPreferenceChanged(String key, Object value) {
        if (!PREF_KEY.equals(key) || value.equals(isEnabled())) {
            return;
        }
        preferences().edit().putBoolean(PREF_KEY, (Boolean) value).commit();
        sChanged = !sChanged;
    }

    /** Called in onRestart of the camera screens. Returns true if the screen is being rebuilt. */
    public static boolean maybeApplyThemeOnRestart(Activity activity) {
        if (!sChanged) {
            return false;
        }
        sChanged = false;
        String code = isEnabled() ? LEITZ_CODE : "";
        Sa.b.reloadLeitzProp(code);
        q9.a.reload();
        Y6.j.reload();
        i2.a.reload();
        Gg.s.a watermark = sWatermark.get();
        if (watermark != null) {
            watermark.d = code.toLowerCase(java.util.Locale.ROOT);
        }
        Intent same = new Intent(activity, activity.getClass());
        same.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK | Intent.FLAG_ACTIVITY_NO_ANIMATION);
        activity.finish();
        activity.startActivity(same);
        activity.overridePendingTransition(0, 0);
        return true;
    }
}
