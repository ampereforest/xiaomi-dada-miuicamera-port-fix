package com.android.camera.util;

import android.graphics.Color;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.InsetDrawable;
import android.graphics.drawable.LayerDrawable;

import java.util.Map;

/** White and gray for "Camera UI color": one more group at the end of the colour bar. */
public final class DadaUiColor {
    // Colours and name the app already has: white, #D9D9D9, #999999, #666666, "Gray".
    private static final int[] GRAY = {0x7f060c06, 0x7f06018d, 0x7f060763, 0x7f0608c6, 0x7f140319};
    private static final int OUTLINE = 0x0dada001;
    private static final int OUTLINE_COLOR = 0xffdbdbdb;
    // The dot has a margin of 4 in a drawable of 34.
    private static final int SIZE = 34;
    private static final int MARGIN = 4;

    private DadaUiColor() {
    }

    public static void addGray(Map<String, int[]> groups) {
        groups.put("gray", GRAY);
    }

    /** The LEITZPHONE theme has fixed colours for active things. A colour somebody chose replaces them; without a choice they stay. */
    public static int accent(int original) {
        return g2.a.g().j("pref_tint_color", original);
    }

    /** A white dot on the white panel needs an outline. */
    public static void outline(LayerDrawable dot, int color) {
        Drawable outline = dot.findDrawableByLayerId(OUTLINE);
        if (outline == null) {
            if (color != Color.WHITE) {
                return;
            }
            int unit = Math.max(1, dot.getIntrinsicWidth() / SIZE);
            GradientDrawable ring = new GradientDrawable();
            ring.setShape(GradientDrawable.OVAL);
            ring.setStroke(unit, OUTLINE_COLOR);
            outline = new InsetDrawable(ring, MARGIN * unit);
            dot.mutate();
            dot.setId(dot.addLayer(outline), OUTLINE);
            dot.setLayerSize(dot.findIndexByLayerId(OUTLINE), dot.getIntrinsicWidth(), dot.getIntrinsicHeight());
            // A dot already on screen does not size a layer added later.
            outline.setBounds(dot.getBounds());
        }
        outline.setAlpha(color == Color.WHITE ? 255 : 0);
    }
}
