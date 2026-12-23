package com.android.camera.util;

import android.animation.TypeEvaluator;
import android.animation.ValueAnimator;
import android.os.SystemClock;
import android.util.Log;
import android.view.animation.LinearInterpolator;
import android.view.animation.PathInterpolator;

import java.util.ArrayList;
import java.util.List;

/**
 * Smooth zoom for the zoom buttons of the Pro modes. Photo mode leaves this to the camera driver, which can zoom across
 * the lenses; Pro opens one physical camera at a time, so stock jumps and hides the change behind a blur.
 * Here every step is sent to the camera. The lens changes where both lenses show the same view: zooming in, at the end of
 * the way on the old lens; zooming out, at its start, and the way is continued with the first picture of the new lens.
 * Pictures show a step about a quarter of a second after it was sent, so the old lens is kept until they have caught up.
 */
public final class DadaZoom {
    private static final String TAG = "DadaZoom";
    private static final int PRO = 167;
    private static final int PRO_VIDEO = 180;
    private static final long SHORTEST_MS = 220;
    private static final long MS_PER_DOUBLING = 130;
    private static final long LONGEST_MS = 520;
    /** Continue even if the new lens never reports a picture. */
    private static final long PATIENCE_MS = 1500;
    /** Time from a zoom step to the picture that shows it. */
    private static final long PICTURE_DELAY_MS = 300;
    /** A newly opened lens starts nearly black; its exposure needs this long. */
    private static final long EXPOSURE_MS = 230;
    private static final float WIDE_LENS = 1f;
    /** Just before the ratio at which the longer lens takes over. */
    private static final float ALMOST = 0.9985f;
    private static final PathInterpolator EASE = new PathInterpolator(0.3f, 0f, 0.2f, 1f);

    private static float from;
    private static float to;
    private static int mode;
    private static ValueAnimator animator;
    private static boolean lensChanging;
    private static boolean sharp;
    /** Until then the last picture of the old lens stays on the screen (uptime). */
    private static volatile long holdUntil;

    private DadaZoom() {
    }

    public static void request(float start, float target, int module) {
        from = start;
        to = target;
        mode = module;
    }

    /** Called when the zoom animator is set up; true if it shall send every step instead of only the target. */
    public static boolean smooth(ValueAnimator zoom, boolean stock, boolean recording) {
        animator = null;
        lensChanging = false;
        if (recording || (mode != PRO && mode != PRO_VIDEO) || from <= 0f || to <= 0f || from == to) {
            return stock;
        }
        List<Leg> way = plan(from, to);
        long total = 0;
        for (Leg leg : way) {
            total += leg.duration;
        }
        long duration = total;
        zoom.setDuration(duration);
        zoom.setInterpolator(new LinearInterpolator());
        zoom.setEvaluator((TypeEvaluator<Float>) (part, a, b) -> part >= 1f ? b : ratioAt(way, part * duration));
        animator = zoom;
        return true;
    }

    /** One glide between two ratios, or a wait if both are the same. */
    private static final class Leg {
        final float start;
        final float end;
        final long duration;

        Leg(float start, float end, long duration) {
            this.start = start;
            this.end = end;
            this.duration = duration;
        }
    }

    private static List<Leg> plan(float start, float target) {
        List<Leg> way = new ArrayList<>();
        boolean closer = target > start;
        float tele = Kr.j.h();
        float[] borders = closer ? new float[]{WIDE_LENS, tele} : new float[]{tele, WIDE_LENS};
        float at = start;
        for (float border : borders) {
            boolean crossed = closer ? at < border && target >= border : at > border && target < border;
            if (!crossed) {
                continue;
            }
            float stop = closer ? border * ALMOST : border;
            way.add(glide(at, stop));
            way.add(new Leg(stop, stop, PICTURE_DELAY_MS));
            at = border;
        }
        if (at != target) {
            way.add(glide(at, target));
        }
        return way;
    }

    private static Leg glide(float start, float end) {
        double doublings = Math.abs(Math.log(end / start) / Math.log(2));
        return new Leg(start, end, Math.min(LONGEST_MS, SHORTEST_MS + Math.round(MS_PER_DOUBLING * doublings)));
    }

    private static float ratioAt(List<Leg> way, float time) {
        for (Leg leg : way) {
            if (time < leg.duration) {
                // Equal steps in ratio, not in value: this is what the eye sees as constant speed.
                float eased = EASE.getInterpolation(time / leg.duration);
                return (float) (leg.start * Math.pow(leg.end / leg.start, eased));
            }
            time -= leg.duration;
        }
        return way.get(way.size() - 1).end;
    }

    /** The zoom ratio has just crossed to another lens, whose camera is opened now. */
    public static void lensChanges() {
        ValueAnimator zoom = animator;
        if (zoom == null || !zoom.isStarted()) {
            return;     // Pinch or dial: stock behaviour.
        }
        sharp = true;
        holdUntil = SystemClock.uptimeMillis() + PATIENCE_MS;
        if (zoom.getAnimatedFraction() < 1f) {
            lensChanging = true;
            zoom.pause();
            new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> resume(zoom), PATIENCE_MS);
        }
        Log.i(TAG, "lens change at " + zoom.getAnimatedValue() + ", way " + from + " to " + to);
    }

    /** Blur of the last picture: not wanted for the lens change of a button, because the view does not jump. */
    public static boolean blur(boolean stock) {
        boolean keepSharp = sharp;
        sharp = false;
        return stock && !keepSharp;
    }

    /** Asked before a drawn preview picture is put on the screen. */
    public static boolean keepsLastPicture() {
        return holdUntil != 0 && SystemClock.uptimeMillis() < holdUntil;
    }

    public static void pictureArrived() {
        if (keepsLastPicture()) {
            holdUntil = SystemClock.uptimeMillis() + EXPOSURE_MS;
        }
        if (lensChanging && animator != null) {
            resume(animator);
        }
    }

    private static void resume(ValueAnimator zoom) {
        if (zoom == animator && lensChanging) {
            lensChanging = false;
            zoom.resume();
            Log.i(TAG, "continues at " + zoom.getAnimatedValue());
        }
    }
}
