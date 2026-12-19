package com.android.camera.ui;

import android.app.Activity;
import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.widget.FrameLayout;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * Light-mode fixes for Camera settings screens on non-HyperOS (AOSP-based) frameworks.
 *
 * Settings themes set android:windowTranslucentStatus=true. HyperOS draws that status bar
 * transparent; AOSP draws its translucent scrim (#66000000), a solid gray band on the white
 * Light page. The miuix FilterSortView (Photo | Video | General) uses a #FFFFFF track that
 * matches the #FFFFFF Light window background, so the track is invisible on Light.
 */
public final class DadaUiCompat {
    /** miuix surface_container_low_light: the Light counterpart of the Dark track (#24ffffff). */
    private static final int LIGHT_TRACK = 0x0f000000;
    private static final float CAPSULE_RADIUS_DP = 999f;

    private DadaUiCompat() {
    }

    private static boolean isNight(Context context) {
        int mode = context.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }

    /** Called at the end of the settings base activity's onCreate. */
    public static void fixSettingsWindow(Activity activity) {
        Window window = activity.getWindow();
        if (window == null) {
            return;
        }
        window.clearFlags(WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS);
        window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        window.setDecorFitsSystemWindows(false);
        window.setStatusBarColor(Color.TRANSPARENT);
        WindowInsetsController controller = window.getInsetsController();
        if (controller != null) {
            int light = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS;
            controller.setSystemBarsAppearance(isNight(activity) ? 0 : light, light);
        }
    }

    /** Called from FilterSortView's constructor right after it sets its track background. */
    public static void fixFilterSortBg(View view) {
        if (isNight(view.getContext())) {
            return;
        }
        GradientDrawable track = new GradientDrawable();
        track.setShape(GradientDrawable.RECTANGLE);
        track.setColor(LIGHT_TRACK);
        track.setCornerRadius(CAPSULE_RADIUS_DP * view.getResources().getDisplayMetrics().density);
        view.setBackground(track);
    }

    /** Rear Portrait mode index (CameraModeIndex 171). */
    private static final int MODE_PORTRAIT = 0xab;
    /** One bottom control row: the Portrait "Full body mode" button is 183 px = 64 dp tall. */
    private static final float PORTRAIT_TOGGLE_LIFT_DP = 64f;

    /**
     * Called from ZoomRatioToggleView.setCurrentMode(int). Stock Mi18Pro hides the zoom chips in
     * Portrait, so its centred "Full body mode" button shares their slot. With the dada 1x / 2.6x
     * chips shown, lift the chip row one row in Portrait and put it back in every other mode.
     *
     * The lift is applied to the toggle fragment's root (toggle -> zoom_toggle_button_layout ->
     * root), whose 183 px row lies inside the taller bottom_zoom_toggle container. Moving the
     * toggle itself would leave its parent's bounds, where it is neither drawn nor touchable, and
     * the root's translationY belongs to the fragment's show/hide animation. The root is a
     * bottom-gravity FrameLayout child placed by bottomMargin (672 px on dada), which the app
     * itself rewrites per mode, so the lift is applied relative to the current margin: the value
     * last written and the lift it carried are remembered, and a margin the app has rewritten
     * since is taken as the new base.
     */
    public static void offsetPortraitToggle(View toggle, int mode) {
        View target = toggle;
        for (int i = 0; i < 2 && target.getParent() instanceof View; i++) {
            target = (View) target.getParent();
        }
        if (!(target.getLayoutParams() instanceof FrameLayout.LayoutParams)) {
            return;
        }
        FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) target.getLayoutParams();
        if ((lp.gravity & Gravity.VERTICAL_GRAVITY_MASK) != Gravity.BOTTOM) {
            return;
        }
        int lift = mode == MODE_PORTRAIT
                ? Math.round(PORTRAIT_TOGGLE_LIFT_DP * toggle.getResources().getDisplayMetrics().density)
                : 0;
        int[] last = APPLIED.get(target);
        boolean ours = last != null && lp.bottomMargin == last[0];
        int base = ours ? lp.bottomMargin - last[1] : lp.bottomMargin;
        int bottom = base + lift;
        if (lp.bottomMargin != bottom) {
            lp.bottomMargin = bottom;
            target.setLayoutParams(lp);
        }
        APPLIED.put(target, new int[] {bottom, lift});
    }

    /** Per fragment root: {bottomMargin last written, lift contained in it}. */
    private static final Map<View, int[]> APPLIED = new WeakHashMap<>();
}
