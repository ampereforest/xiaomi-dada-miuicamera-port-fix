package com.android.camera.util;

import android.animation.TimeInterpolator;
import android.animation.ValueAnimator;

/**
 * A tap on a zoom button in Video. The app zooms at constant speed and arrives after about 200 ms, six frames of a
 * recording. The camera driver spreads the step from one lens to the next over the zoom, so it needs more frames.
 */
public final class DadaVideoZoom {
    private static final int VIDEO = 162;
    private static final long SHORTEST = 250;
    private static final long LONGEST = 350;
    /**
     * When the zoom leaves 2x or 5x, the driver waits five frames for another sensor mode and meanwhile goes back from
     * the first value it got to the start. A first value next to the start makes this wait invisible.
     */
    private static final float LEAD_TIME = 70;
    private static final float LEAD_WAY = 0.001f;

    private DadaVideoZoom() {
    }

    /** The animator runs over the logarithm of the zoom, so equal steps look like equal steps. */
    public static ValueAnimator ease(ValueAnimator zoom) {
        u2.Q modes = g2.a.g();
        if (modes.D(modes.u) == VIDEO) {
            long move = Math.max(SHORTEST, Math.min(LONGEST, 2 * zoom.getDuration()));
            zoom.setDuration(move + (long) LEAD_TIME);
            zoom.setInterpolator(new SoftStart(LEAD_TIME / (move + LEAD_TIME)));
        }
        return zoom;
    }

    /** With a target the driver runs a fixed animation of six equal steps; without one it follows the values of the app. */
    public static float target(float zoom) {
        u2.Q modes = g2.a.g();
        return modes.D(modes.u) == VIDEO ? 0 : zoom;
    }

    private static final class SoftStart implements TimeInterpolator {
        private final float lead;

        SoftStart(float lead) {
            this.lead = lead;
        }

        @Override
        public float getInterpolation(float time) {
            if (time < lead) {
                return LEAD_WAY * time / lead;
            }
            double angle = Math.PI * (time - lead) / (1 - lead);
            return LEAD_WAY + (1 - LEAD_WAY) * (float) (1 - Math.cos(angle)) / 2;
        }
    }
}
