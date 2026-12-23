package com.android.camera.util;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Corrects the header android.hardware.camera2.DngCreator writes. Plain Java, tested on a PC. */
public final class DadaDngHeader {
    private static final int WIDTH = 256;
    private static final int HEIGHT = 257;
    private static final int PHOTOMETRIC = 262;
    private static final int STRIP_OFFSETS = 273;
    private static final int ROWS_PER_STRIP = 278;
    private static final int STRIP_BYTE_COUNTS = 279;
    private static final int SUB_IFDS = 330;
    private static final int WHITE_LEVEL = 50717;
    private static final int CROP_ORIGIN = 50719;
    private static final int CROP_SIZE = 50720;
    private static final int ACTIVE_AREA = 50829;
    private static final int OPCODES_RAW = 51008;
    private static final int OPCODES_LINEAR = 51009;
    private static final int CFA = 32803;
    private static final int TYPE_SHORT = 3;
    private static final int TYPE_LONG = 4;
    private static final int TYPE_RATIONAL = 5;
    private static final int GAIN_MAP = 9;

    private final ByteBuffer data;
    private final int length;

    private DadaDngHeader(byte[] header, int length) {
        this.length = length;
        data = ByteBuffer.wrap(header, 0, length);
        data.order(header[0] == 'I' ? ByteOrder.LITTLE_ENDIAN : ByteOrder.BIG_ENDIAN);
    }

    /**
     * Describes a picture of width x height with the given white level, scale times as large per side
     * as the one the header was written for. Returns the file position of the first pixel.
     */
    public static int patch(byte[] header, int length, int width, int height, int scale, int white) {
        DadaDngHeader dng = new DadaDngHeader(header, length);
        int raw = dng.rawDirectory();
        int strips = dng.require(raw, STRIP_OFFSETS);
        int pixels = dng.value(strips, 0);
        if (pixels <= 0 || pixels > length) {
            throw new IllegalArgumentException("pixel data starts outside the header: " + pixels);
        }
        dng.setLong(strips, pixels);
        dng.setLong(dng.require(raw, STRIP_BYTE_COUNTS), width * height * 2);
        dng.setLong(dng.require(raw, ROWS_PER_STRIP), height);
        dng.setLong(dng.require(raw, WIDTH), width);
        dng.setLong(dng.require(raw, HEIGHT), height);
        dng.setLong(dng.require(raw, WHITE_LEVEL), white);
        if (scale != 1) {
            dng.scale(raw, ACTIVE_AREA, scale);
            dng.scale(raw, CROP_ORIGIN, scale);
            dng.scale(raw, CROP_SIZE, scale);
            dng.dropOpcodes(raw, OPCODES_RAW);  // Bad pixel positions of the smaller readout.
            dng.scaleGainMaps(raw, scale);
        }
        return pixels;
    }

    private int rawDirectory() {
        int main = data.getInt(4);
        if (isRaw(main)) {
            return main;
        }
        int subs = find(main, SUB_IFDS);
        int count = subs < 0 ? 0 : data.getInt(subs + 4);
        for (int i = 0; i < count; i++) {
            if (isRaw(value(subs, i))) {
                return value(subs, i);
            }
        }
        throw new IllegalArgumentException("no raw picture in the header");
    }

    private boolean isRaw(int directory) {
        int entry = find(directory, PHOTOMETRIC);
        return entry >= 0 && value(entry, 0) == CFA;
    }

    private int find(int directory, int tag) {
        int count = data.getShort(directory) & 0xffff;
        for (int i = 0; i < count; i++) {
            int entry = directory + 2 + 12 * i;
            if ((data.getShort(entry) & 0xffff) == tag) {
                return entry;
            }
        }
        return -1;
    }

    private int require(int directory, int tag) {
        int entry = find(directory, tag);
        if (entry < 0) {
            throw new IllegalArgumentException("tag " + tag + " is missing");
        }
        return entry;
    }

    private int type(int entry) {
        return data.getShort(entry + 2);
    }

    private int position(int entry, int index) {
        int size = type(entry) == TYPE_SHORT ? 2 : type(entry) == TYPE_LONG ? 4 : type(entry) == TYPE_RATIONAL ? 8 : 1;
        int start = size * data.getInt(entry + 4) <= 4 ? entry + 8 : data.getInt(entry + 8);
        return start + size * index;
    }

    private int value(int entry, int index) {
        int position = position(entry, index);
        return type(entry) == TYPE_SHORT ? data.getShort(position) & 0xffff : data.getInt(position);
    }

    private void setLong(int entry, int value) {
        data.putShort(entry + 2, (short) TYPE_LONG);
        data.putInt(entry + 4, 1);
        data.putInt(entry + 8, value);
    }

    private void scale(int directory, int tag, int factor) {
        int entry = find(directory, tag);
        if (entry < 0) {
            return;
        }
        for (int i = 0; i < data.getInt(entry + 4); i++) {
            int position = position(entry, i);
            if (type(entry) == TYPE_SHORT) {
                data.putShort(position, (short) (data.getShort(position) * factor));
            } else {
                data.putInt(position, data.getInt(position) * factor);  // LONG, or the numerator of a RATIONAL.
            }
        }
    }

    private void dropOpcodes(int directory, int tag) {
        int entry = find(directory, tag);
        if (entry >= 0) {
            data.putInt(entry + 4, 4);
            data.putInt(entry + 8, 0);
        }
    }

    /** Lens shading areas are given in pixels; opcode lists are always big-endian. */
    private void scaleGainMaps(int directory, int factor) {
        int entry = find(directory, OPCODES_LINEAR);
        if (entry < 0) {
            return;
        }
        ByteBuffer list = data.duplicate().order(ByteOrder.BIG_ENDIAN);
        int at = position(entry, 0);
        int count = list.getInt(at);
        at += 4;
        for (int i = 0; i < count && at + 32 <= length; i++) {
            if (list.getInt(at) == GAIN_MAP) {
                list.putInt(at + 24, list.getInt(at + 24) * factor);  // bottom
                list.putInt(at + 28, list.getInt(at + 28) * factor);  // right
            }
            at += 16 + list.getInt(at + 12);
        }
    }
}
