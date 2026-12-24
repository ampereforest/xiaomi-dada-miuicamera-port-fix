package com.android.camera.util;

/** Speed of the dotted ring around the shutter in Time-lapse: one turn is one second of finished video. */
public final class DadaTimeLapse {
    private static final String FRAME_INTERVAL = "pref_new_video_time_lapse_frame_interval_key";
    private static final String DEFAULT_INTERVAL_MS = "500";
    private static final int VIDEO_FRAME_RATE = 30;

    private DadaTimeLapse() {
    }

    public static int cycleMillis() {
        return Integer.parseInt(g2.a.j().m(FRAME_INTERVAL, DEFAULT_INTERVAL_MS)) * VIDEO_FRAME_RATE;
    }
}
