package com.android.camera.util;

import java.util.ArrayList;

/**
 * Leica Authentic and Leica Vibrant in Video. The camera driver has these styles for photos only. In Video it colours
 * the picture with a numbered table, so Authentic is a table of its own, and each film has a second table with
 * Authentic below it. Vibrant is how Video looks without a table.
 */
public final class DadaVideoStyle {
    private static final int VIDEO = 162;
    /** Button of the photo style, resolution and an empty place in the lists of the top bar. */
    private static final Integer STYLE_BUTTON = 190;
    private static final Integer RESOLUTION = 173;
    private static final Integer EMPTY = 216;
    private static final String KEY = "pref_camera_cv_type_key_162";
    private static final String AUTHENTIC = "1";
    private static final String VIBRANT = "0";
    private static final int FULL_STRENGTH = 100;
    /** Number of the Authentic table; the tables of the films follow in the order below. The ROM names it if it has them. */
    private static final int TABLE = Kr.h.e("debug.dada.video_leica_table", 0);
    private static final int[] FILMS = {129, 130, 131, 132, 134, 169, 170, 171, 172, 173, 174, 175};

    private DadaVideoStyle() {
    }

    private static int mode() {
        u2.Q modes = g2.a.g();
        return modes.D(modes.u);
    }

    public static boolean supports(int mode) {
        return mode == VIDEO && TABLE > 0 && !g2.a.g().N();
    }

    /** True colour, HDR video and the driver's tables exclude each other; the app asks this wherever it asks for a film. */
    public static boolean authentic(int mode) {
        return supports(mode) && AUTHENTIC.equals(g2.a.a().m(KEY, VIBRANT));
    }

    /** Puts the style button into the empty place left of the resolution. */
    public static ArrayList<Integer> topBar(ArrayList<Integer> items, int mode) {
        int place = items.indexOf(RESOLUTION) - 1;
        if (supports(mode) && !items.contains(STYLE_BUTTON) && place >= 0 && EMPTY.equals(items.get(place))) {
            items.set(place, STYLE_BUTTON);
        }
        return items;
    }

    /** The app's test for a film also holds for Authentic; this one asks for a real film. */
    public static boolean filmOn(int mode) {
        return com.android.camera.data.data.F.L(mode) && (!authentic(mode) || com.android.camera.data.data.j.a0() != 0);
    }

    /** True if films may be used in 4K and at 60 fps. The tables come with a driver that can do both. */
    public static boolean filmsIn4k(l9.f camera) {
        return TABLE > 0 || l9.g.f2(camera);
    }

    public static int enabled(int chosen) {
        return authentic(mode()) ? 1 : chosen;
    }

    public static int table(int film) {
        if (!authentic(mode())) {
            return film;
        }
        for (int i = 0; i < FILMS.length; i++) {
            if (FILMS[i] == film) {
                return TABLE + 1 + i;
            }
        }
        return TABLE;
    }

    /** Without a film the strength is that of the last one, which has no meaning for the style. */
    public static int strength(int ofFilm) {
        int mode = mode();
        return authentic(mode) && com.android.camera.data.data.j.a0() == 0 ? FULL_STRENGTH : ofFilm;
    }
}
