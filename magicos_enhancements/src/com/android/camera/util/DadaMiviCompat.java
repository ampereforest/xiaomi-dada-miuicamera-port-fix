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
     * Allowlist extra keys returned by CameraMetadataNative.getAllVendorKeys() that are
     * absent from getAvailableCaptureRequestKeys(). On MagicOS 11, merging all vendor keys
     * locks Photo (163) ("ZoomToggle isn't interactive" / "ignore touch event in snap view"),
     * whereas Rear Portrait (171, 0x9000 DualBokeh) needs bokeh/dualcal/portrait/sessionparams
     * keys beyond "bokeh" alone to avoid CamxResultExtBindFailed (MemMap errno=22).
     */
    public static boolean allowExtraVendorKey(String name) {
        if (name == null) {
            return false;
        }
        String lower = name.toLowerCase(Locale.US);
        if (lower.contains("livephoto") || lower.contains("liveshot")) {
            return false;
        }
        // Binary search step 2 (m2p12): allow xiaomi.* extra keys + m2p10 portrait/bokeh set
        // (m2p11 proved the Photo 163 breaker is in !xiaomi.*, and the Rear Portrait fixer is in xiaomi.*)
        if (lower.startsWith("xiaomi.")) {
            return true;
        }
        // com.xiaomi.scaler.availableMinDigitalZoom carries each lens' native ratio (tele = 2.6 on dada).
        // Without it l9/h.E() is null, Lr/i.h() falls back to 2.0 and Pro crops the tele 2.6/2.0 = 1.3x.
        if (lower.equals("com.xiaomi.scaler.availablemindigitalzoom")) {
            return true;
        }
        // Video capability descriptors (read-only): per-mode video qualities (videoHdr/videoNight/
        // videologformat/Cinelook.quality), QCOM custom HFR fps table and video SAT range. Without
        // them ComponentConfigVideoQuality offers 1080p only and ComponentConfigVideoSubFPS is empty.
        if (lower.startsWith("com.xiaomi.capabilities.")
                || lower.startsWith("com.xiaomi.videosat.")
                || lower.startsWith("org.quic.camera2.customhfrfps.")) {
            return true;
        }
        return lower.contains("bokeh")
                || lower.contains("dualcal")
                || lower.contains("portrait")
                || lower.contains("depth")
                || lower.contains("madrid")
                || lower.contains("aperture")
                || lower.contains("sessionparams")
                || lower.contains("mfnr")
                || lower.contains("beauty")
                || lower.contains("supernight");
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
