package com.android.camera.util;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.ColorSpace;
import android.graphics.Matrix;
import android.util.Log;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Compatibility helper for Xiaomi 15 (dada) MiuiCamera 6.8 on Honor MagicOS 11.
 *
 * MagicOS's camera path emits an empty xiaomi.snapshot.imageName ("") in MockCamera
 * TotalCaptureResult callbacks, causing MIVICaptureManager lookups to miss "|<frame>"
 * instead of "<pictureName>|<frame>". This event-driven helper tracks registered
 * frameNumber -> pictureName pairs (bounded to 64 entries) with zero polling loops.
 */
public final class DadaMiviCompat {
    private static final int MAX_ENTRIES = 64;
    private static final Map<Long, String> sFrameToName = Collections.synchronizedMap(
            new LinkedHashMap<Long, String>(32, 0.75f, false) {
                @Override
                protected boolean removeEldestEntry(Map.Entry<Long, String> eldest) {
                    return size() > MAX_ENTRIES;
                }
            });
    private static volatile String sPendingName;

    private DadaMiviCompat() {}

    public static void recordPending(String pictureName) {
        if (pictureName != null && !pictureName.isEmpty()) {
            sPendingName = pictureName;
        }
    }

    public static void recordFrame(long frameNumber, String pictureName) {
        if (pictureName != null && !pictureName.isEmpty() && frameNumber >= 0L) {
            sFrameToName.put(frameNumber, pictureName);
            sPendingName = pictureName;
        }
    }

    public static String resolve(String pictureName, long frameNumber) {
        if (pictureName != null && !pictureName.isEmpty()) {
            return pictureName;
        }
        String mapped = sFrameToName.get(frameNumber);
        if (mapped != null && !mapped.isEmpty()) {
            return mapped;
        }
        String pending = sPendingName;
        return (pending != null && !pending.isEmpty()) ? pending : pictureName;
    }

    public static String resolveWithMap(
            String pictureName, long frameNumber, ConcurrentHashMap<?, ?> taskMap) {
        if (pictureName != null && !pictureName.isEmpty()) {
            return pictureName;
        }
        if (taskMap != null) {
            String suffix = "|" + frameNumber;
            for (Object k : taskMap.keySet()) {
                if (k instanceof String) {
                    String ks = (String) k;
                    if (ks.endsWith(suffix)) {
                        int idx = ks.lastIndexOf('|');
                        if (idx > 0) {
                            String name = ks.substring(0, idx);
                            sFrameToName.put(frameNumber, name);
                            return name;
                        }
                    }
                }
            }
        }
        return resolve(pictureName, frameNumber);
    }

    /**
     * Vendor keys the app may see besides getAvailableCaptureRequestKeys(). Every key is needed for
     * some stock feature (Ultra RAW, 50 MP sizes, movie looks, motion capture...). Only satPip is
     * hidden: with it Photo mode waits for a second preview MagicOS never delivers, and ignores touches.
     */
    public static boolean allowExtraVendorKey(String name) {
        return name != null && !name.endsWith(".satPip");
    }

    private static final int MIN_BLOATED_BLOB = 12 * 1024 * 1024;
    private static final int MAX_SCAN_BACK = 12 * 1024 * 1024;
    private static final int MIN_VALID_JPEG = 16 * 1024;

    private static boolean startsWithJpeg(byte[] data, int len) {
        return data != null
                && len >= 4
                && data[0] == (byte) 0xFF
                && data[1] == (byte) 0xD8
                && data[2] == (byte) 0xFF;
    }

    /**
     * Locates Xiaomi HAL's CAMERA3_JPEG_BLOB_ID (0x00FF) footer inside a padded 24 MiB BLOB buffer.
     * Returns the exact raw JPEG byte length (verified ending in 0xFF 0xD9), or -1 if no trim needed.
     */
    public static int findJpegBlobEnd(byte[] src) {
        if (src == null || src.length < MIN_BLOATED_BLOB || !startsWithJpeg(src, src.length)) {
            return -1;
        }
        int len = src.length;
        // Already trimmed/aligned if footer sits at buffer end.
        if (src[len - 8] == (byte) 0xFF && src[len - 7] == 0x00) {
            return -1;
        }
        int minPos = Math.max(MIN_VALID_JPEG, len - MAX_SCAN_BACK);
        for (int pos = len - 8; pos >= minPos; pos--) {
            if (src[pos] == (byte) 0xFF
                    && src[pos + 1] == 0x00
                    && src[pos + 2] == 0x00
                    && src[pos + 3] == 0x00) {
                int sz = (src[pos + 4] & 0xFF)
                        | ((src[pos + 5] & 0xFF) << 8)
                        | ((src[pos + 6] & 0xFF) << 16)
                        | ((src[pos + 7] & 0xFF) << 24);
                if (sz >= MIN_VALID_JPEG
                        && sz <= pos
                        && src[sz - 2] == (byte) 0xFF
                        && src[sz - 1] == (byte) 0xD9) {
                    return sz;
                }
            }
        }
        return -1;
    }

    /** Vh.e of MiuiCamera 6.8.003500.6 (Mi18Pro): c() = direct-buffer flag, d() = heap bytes. */
    public static final class TrimmedJpeg implements Vh.e {
        private final byte[] data;

        public TrimmedJpeg(byte[] data) {
            this.data = data;
        }

        @Override
        public boolean c() {
            return false;
        }

        @Override
        public InputStream asInputStream() {
            return new ByteArrayInputStream(data);
        }

        @Override
        public xp.a b() {
            return null;
        }

        @Override
        public byte[] d() {
            return data;
        }

        @Override
        public int getSize() {
            return data.length;
        }

        @Override
        public void release() {}
    }

    /**
     * Wraps a bloated 24 MiB BLOB Vh.e image buffer with its exact JPEG slice so downstream
     * storage/watermark/portrait stages receive 3.5-6.4 MB instead of 25.2 MB / 51.4 MB.
     */
    public static Vh.e trimImageData(Vh.e in) {
        if (in == null) {
            return null;
        }
        try {
            int origSize = in.getSize();
            if (origSize < MIN_BLOATED_BLOB) {
                return in;
            }
            byte[] raw = in.d();
            int end = findJpegBlobEnd(raw);
            if (end > 0 && end < raw.length) {
                byte[] trimmed = Arrays.copyOf(raw, end);
                Log.i("DadaMiviCompat", "Trimmed BLOB " + raw.length + " -> " + end + " bytes");
                in.release();
                return new TrimmedJpeg(trimmed);
            }
        } catch (Throwable t) {
            Log.w("DadaMiviCompat", "trimImageData skipped: " + t);
        }
        return in;
    }

    /**
     * CloudWatermark.processWatermark (U8/d.smali) calls YuvUtils.I420ToBitmap unconditionally.
     * When MagicOS delivers a JPEG payload instead of I420 YUV, decode the full-resolution JPEG
     * cleanly (preserving ColorSpace & orientation) instead of rendering rainbow static.
     */
    public static Bitmap tryDecodeJpegWatermark(byte[] data, int ori, ColorSpace cs) {
        if (!startsWithJpeg(data, data == null ? 0 : data.length)) {
            return null;
        }
        try {
            int end = findJpegBlobEnd(data);
            int len = (end > 0) ? end : data.length;
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inMutable = true;
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            if (cs != null) {
                opts.inPreferredColorSpace = cs;
            }
            Bitmap bmp = BitmapFactory.decodeByteArray(data, 0, len, opts);
            if (bmp == null) {
                return null;
            }
            int rot = ((ori % 360) + 360) % 360;
            if (rot != 0) {
                Matrix m = new Matrix();
                m.postRotate(rot);
                Bitmap rotated = Bitmap.createBitmap(bmp, 0, 0, bmp.getWidth(), bmp.getHeight(), m, true);
                if (rotated != bmp) {
                    bmp.recycle();
                }
                bmp = rotated;
            }
            Log.i("DadaMiviCompat", "Decoded JPEG watermark source "
                    + bmp.getWidth() + "x" + bmp.getHeight() + " (len=" + len + ", rot=" + rot + ")");
            return bmp;
        } catch (Throwable t) {
            Log.w("DadaMiviCompat", "tryDecodeJpegWatermark fallback to I420: " + t);
            return null;
        }
    }

    public static Bitmap tryDecodeJpegWatermark(ByteBuffer buf, int ori, ColorSpace cs) {
        if (buf == null) {
            return null;
        }
        ByteBuffer dup = buf.duplicate();
        dup.rewind();
        if (dup.remaining() < 4
                || dup.get(0) != (byte) 0xFF
                || dup.get(1) != (byte) 0xD8
                || dup.get(2) != (byte) 0xFF) {
            return null;
        }
        byte[] bytes = new byte[dup.remaining()];
        dup.get(bytes);
        return tryDecodeJpegWatermark(bytes, ori, cs);
    }
}
