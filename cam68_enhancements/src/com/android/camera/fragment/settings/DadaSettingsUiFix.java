package com.android.camera.fragment.settings;

import android.app.Activity;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.View;
import android.view.Window;
import android.view.WindowInsetsController;
import android.view.WindowManager;

/**
 * Native Light Mode UI parity fix for MiuiCamera Settings on ColorOS 17 / Android 17:
 *  1. Clears legacy FLAG_TRANSLUCENT_STATUS & FLAG_TRANSLUCENT_NAVIGATION added by
 *     miuix.appcompat.app.J.a() (which render gray status-bar & nav-pill scrims on non-HyperOS),
 *     enabling seamless edge-to-edge transparent system bars with adaptive light/dark icons.
 *  2. Restores a visible rounded outer pill container track (#EFEFF2) and crisp elevated white
 *     active pill (#FFFFFF) on the Photo | Video | General segmented tab bar (FilterSortView)
 *     in Light Mode (where HyperOS's MiBlur/MiShadow fallback rendered white-on-white), while
 *     leaving Dark Mode 100% untouched.
 */
public final class DadaSettingsUiFix {
    private DadaSettingsUiFix() {}

    public static void applySystemBars(Activity activity) {
        if (activity == null) return;
        final Window w = activity.getWindow();
        if (w == null) return;
        final boolean isNight = isNightMode(activity.getResources().getConfiguration());
        applyWindowChrome(w, isNight);
        View decor = w.getDecorView();
        if (decor != null) {
            decor.post(() -> applyWindowChrome(w, isNight));
        }
    }

    private static void applyWindowChrome(Window w, boolean isNight) {
        try {
            w.clearFlags(WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS
                    | WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION);
            w.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
            w.setDecorFitsSystemWindows(false);
            w.setStatusBarColor(Color.TRANSPARENT);
            w.setNavigationBarColor(Color.TRANSPARENT);
            w.setStatusBarContrastEnforced(false);
            w.setNavigationBarContrastEnforced(false);
            WindowInsetsController ctrl = w.getInsetsController();
            if (ctrl != null) {
                int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                        | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                ctrl.setSystemBarsAppearance(isNight ? 0 : mask, mask);
            }
        } catch (Throwable ignored) {}
    }

    public static void styleSegmentedTabBar(final View container, final View activePill) {
        if (container == null) return;
        if (isNightMode(container.getResources().getConfiguration())) {
            return; // Keep native Dark Mode segmented tab bar 100% untouched
        }
        applyLightTabStyle(container, activePill);
        container.post(() -> applyLightTabStyle(container, activePill));
    }

    private static void applyLightTabStyle(View container, View activePill) {
        try {
            if (isNightMode(container.getResources().getConfiguration())) {
                return;
            }
            float density = container.getResources().getDisplayMetrics().density;
            float pillRadius = 999f * density;
            int strokePx = Math.max(1, Math.round(0.6f * density));

            GradientDrawable trackBg = new GradientDrawable();
            trackBg.setShape(GradientDrawable.RECTANGLE);
            trackBg.setCornerRadius(pillRadius);
            trackBg.setColor(0xFFECECF0);
            trackBg.setStroke(strokePx, 0x10000000);
            container.setBackground(trackBg);

            if (activePill != null) {
                // Keep elevation = 0f so activePill (child 0) stays strictly BEHIND the tab TextViews!
                GradientDrawable pillBg = new GradientDrawable();
                pillBg.setShape(GradientDrawable.RECTANGLE);
                pillBg.setCornerRadius(pillRadius);
                pillBg.setColor(0xFFFFFFFF);
                pillBg.setStroke(strokePx, 0x18000000);
                activePill.setBackground(pillBg);
                activePill.setElevation(0f);
            }
        } catch (Throwable ignored) {}
    }

    private static boolean isNightMode(Configuration cfg) {
        return cfg != null
                && (cfg.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }
}
