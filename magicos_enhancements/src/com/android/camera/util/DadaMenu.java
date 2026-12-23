package com.android.camera.util;

import com.android.camera.data.data.d;
import java.util.ArrayList;
import java.util.List;

/** Keeps the swipe-down menu complete: Shutter style is offered in every mode and in both themes. */
public final class DadaMenu {
    private static final int BEAUTIFY_TITLE = 0x7f1402a0;
    private static final int PORTRAIT_STYLE_TITLE = 0x7f141376;
    private static final int SETTINGS = 224;
    private static final int SHUTTER_STYLE = 266;

    private DadaMenu() {
    }

    public static List<b5.h> complete(List<b5.h> items) {
        if (items == null || items.isEmpty()) {
            return items;
        }
        ArrayList<b5.h> result = new ArrayList<>(items);
        int settings = position(result, SETTINGS);
        if (settings < 0) {
            settings = result.size();       // The Leitz theme has a Settings link below the list instead.
        }
        if (position(result, SHUTTER_STYLE) < 0) {
            result.add(settings, X9.k5.D(SHUTTER_STYLE));
        }
        return result;
    }

    private static int position(List<b5.h> items, int id) {
        for (int i = 0; i < items.size(); i++) {
            if (items.get(i).c == id) {
                return i;
            }
        }
        return -1;
    }

    /**
     * The pages opened by the Beautify entry of the swipe-down menu. The normal theme lists only the portrait style
     * page here, which left the list empty and the page crashing; both themes now get the pages of the Leitz theme.
     */
    public static ArrayList<d> beautifyPages(List<d> pages) {
        ArrayList<d> found = new ArrayList<>();
        if (pages != null) {
            for (d page : pages) {
                if (page.l == BEAUTIFY_TITLE || page.l == PORTRAIT_STYLE_TITLE) {
                    found.add(page);
                }
            }
        }
        return found;
    }
}
