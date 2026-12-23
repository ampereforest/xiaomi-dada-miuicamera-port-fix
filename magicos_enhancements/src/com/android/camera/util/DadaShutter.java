package com.android.camera.util;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.widget.ImageView;
import android.widget.TextView;

import com.android.camera.data.data.x;

import java.util.ArrayList;
import java.util.List;

/**
 * The "Miku" shutter button: the four layers of the Red style, recoloured to teal (Pantone 14-4812).
 * All drawing and animation code of Red is reused, so shading, bevel and press effect are the same.
 */
public final class DadaShutter {
    private static final String RED = "custom_shutter_red";
    private static final String DEFAULT = "custom_shutter_default";
    private static final String MIKU = "custom_shutter_miku";
    /** Marks the list entry of Miku; not a valid resource id. */
    private static final int MIKU_ID = 0x39;
    private static final int POSITION = 4;

    private static final int RED_PREVIEW = 0x7f080294;
    private static final int RED_BODY = 0x7f080295;
    private static final int RED_BEVEL = 0x7f080297;

    /** Teal for each red level: edge, shade, core, light. */
    private static final int[] LEVELS = {0, 70, 125, 175, 225, 255};
    private static final int[] TEALS = {0xFF1D5656, 0xFF2F7D7D, 0xFF4BA3A3, 0xFF7EC8C8, 0xFF9AD8D8, 0xFFB2E4E4};

    /** Photo, Pro, Portrait, Night, Document, selfie and the other plain capture modes. */
    private static final int[] CAPTURE = {163, 167, 171, 173, 175, 182, 186, 187, 188, 191, 205, 226, 228, 230, 231, 232, 233};
    /** Modes whose button is a red record dot. */
    private static final int[] RECORD = {161, 162, 164, 169, 172, 179, 180, 183, 190, 214, 219, 227};

    private DadaShutter() {
    }

    /** Stock draws the chosen style only in Street and Legend; true for the other modes it is drawn in here. */
    public static boolean styled(int mode) {
        String style = x.v();
        boolean chosen = style != null && !style.isEmpty() && !DEFAULT.equals(style);
        return chosen && (contains(CAPTURE, mode) || records(mode));
    }

    public static boolean records(int mode) {
        return contains(RECORD, mode);
    }

    private static boolean contains(int[] modes, int mode) {
        for (int known : modes) {
            if (known == mode) {
                return true;
            }
        }
        return false;
    }

    /** The style whose drawing code is used for the given one. */
    public static String base(String style) {
        return MIKU.equals(style) ? RED : style;
    }

    public static void addTo(ArrayList<j7.c> styles) {
        styles.add(POSITION, new j7.c(MIKU, MIKU_ID, MIKU_ID));
    }

    public static void setLabel(TextView view, int id) {
        if (id == MIKU_ID) {
            view.setText("Miku");
        } else {
            view.setText(id);
        }
    }

    public static void setImage(ImageView view, int id) {
        if (id == MIKU_ID) {
            view.setImageBitmap(recolour(view.getContext(), RED_PREVIEW));
        } else {
            view.setImageResource(id);
        }
    }

    /** The recoloured picture of a Red layer while Miku is selected, else null. */
    public static Bitmap layer(Context context, int id) {
        boolean red = id >= RED_BODY && id <= RED_BEVEL;
        return red && MIKU.equals(x.v()) ? recolour(context, id) : null;
    }

    private static Bitmap recolour(Context context, int id) {
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inMutable = true;
        options.inPreferredConfig = Bitmap.Config.ARGB_8888;
        Bitmap bitmap = BitmapFactory.decodeResource(context.getResources(), id, options);
        int width = bitmap.getWidth();
        int[] pixels = new int[width * bitmap.getHeight()];
        bitmap.getPixels(pixels, 0, width, 0, 0, width, bitmap.getHeight());
        for (int i = 0; i < pixels.length; i++) {
            pixels[i] = teal(pixels[i]);
        }
        bitmap.setPixels(pixels, 0, width, 0, 0, width, bitmap.getHeight());
        return bitmap;
    }

    /** Grey pixels (the dark ring) stay, red ones become teal of the same depth. */
    private static int teal(int pixel) {
        int red = Color.red(pixel);
        int other = Math.max(Color.green(pixel), Color.blue(pixel));
        if (Color.alpha(pixel) == 0 || red <= other) {
            return pixel;
        }
        float share = (red - other) / (float) red;
        int level = 1;
        while (LEVELS[level] < red) {
            level++;
        }
        float part = (red - LEVELS[level - 1]) / (float) (LEVELS[level] - LEVELS[level - 1]);
        int target = mix(TEALS[level - 1], TEALS[level], part);
        int grey = Color.rgb(other, other, other);
        return (pixel & 0xFF000000) | (mix(grey, target, Math.min(1f, share * 1.25f)) & 0xFFFFFF);
    }

    private static int mix(int from, int to, float part) {
        return Color.rgb(
                Math.round(Color.red(from) + (Color.red(to) - Color.red(from)) * part),
                Math.round(Color.green(from) + (Color.green(to) - Color.green(from)) * part),
                Math.round(Color.blue(from) + (Color.blue(to) - Color.blue(from)) * part));
    }
}
