package com.android.camera.util;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.DngCreator;
import android.util.Log;
import android.util.Size;

import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.util.Arrays;

/**
 * Writes the DNG files of Pro mode. DngCreator refuses 8192x6144 pictures, and it describes the
 * 14-bit Ultra RAW data as 10-bit. HyperOS solves both inside its framework, MagicOS does not.
 */
public final class DadaDng {
    private static final String TAG = "DadaDng";
    private static final int ULTRA_RAW_WHITE = 16383;
    private static final int MAX_HEADER = 4 << 20;
    private static final int PREVIEW_SIDE = 256;  // Largest preview DngCreator accepts.

    private static final ThreadLocal<DadaDng> CURRENT = new ThreadLocal<>();

    private final DngCreator creator;
    private final Size sensor;
    private final int white;

    private DadaDng(DngCreator creator, CameraCharacteristics camera, CaptureResult result) {
        this.creator = creator;
        sensor = camera.get(CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE);
        int sensorWhite = camera.get(CameraCharacteristics.SENSOR_INFO_WHITE_LEVEL);
        // Sensor data has a black level between 0 and white. The HAL reports 0 for the black-corrected
        // 12.5 MP Ultra RAW and 1024 for the 50 MP one; both are 14-bit.
        float[] black = result.get(CaptureResult.SENSOR_DYNAMIC_BLACK_LEVEL);
        boolean ultra = black != null && (black[0] == 0 || black[0] > sensorWhite);
        white = ultra ? ULTRA_RAW_WHITE : sensorWhite;
    }

    /** Call right after the DngCreator was made, on the thread that will write. */
    public static void begin(DngCreator creator, CameraCharacteristics camera, CaptureResult result) {
        CURRENT.remove();
        try {
            CURRENT.set(new DadaDng(creator, camera, result));
        } catch (RuntimeException e) {
            Log.w(TAG, "begin", e);
        }
    }

    /** Adds a small preview, so that galleries can show the DNG quickly. */
    public static void preview(ByteBuffer jpeg) {
        DadaDng info = CURRENT.get();
        try {
            Bitmap preview = info == null ? null : decode(jpeg);
            if (preview != null) {
                info.creator.setThumbnail(preview);
            }
        } catch (RuntimeException e) {
            Log.w(TAG, "preview", e);
        }
    }

    /** Replaces DngCreator.writeInputStream. */
    public static void write(DngCreator creator, OutputStream out, Size size, InputStream pixels, long offset)
            throws IOException {
        DadaDng info = CURRENT.get();
        CURRENT.remove();
        if (info == null) {
            creator.writeInputStream(out, size, pixels, offset);
            return;
        }
        int scale = size.getWidth() / info.sensor.getWidth();
        if (scale < 1 || !size.equals(new Size(info.sensor.getWidth() * scale, info.sensor.getHeight() * scale))) {
            throw new IOException("unexpected picture size " + size + " for sensor " + info.sensor);
        }
        HeaderSink sink = new HeaderSink();
        creator.writeInputStream(sink, info.sensor, new ZeroStream(), 0);
        int start = DadaDngHeader.patch(sink.data, sink.length, size.getWidth(), size.getHeight(), scale, info.white);
        out.write(sink.data, 0, start);
        copy(pixels, offset, out, 2L * size.getWidth() * size.getHeight());
        Log.i(TAG, "wrote " + size + " white=" + info.white + " header=" + start);
    }

    private static void copy(InputStream in, long skip, OutputStream out, long count) throws IOException {
        byte[] block = new byte[1 << 16];
        while (skip > 0) {
            int n = in.read(block, 0, (int) Math.min(block.length, skip));
            if (n < 0) {
                throw new EOFException("no pixel data");
            }
            skip -= n;
        }
        while (count > 0) {
            int n = in.read(block, 0, (int) Math.min(block.length, count));
            if (n < 0) {
                throw new EOFException(count + " bytes of pixel data missing");
            }
            out.write(block, 0, n);
            count -= n;
        }
    }

    private static Bitmap decode(ByteBuffer jpeg) {
        if (jpeg == null) {
            return null;
        }
        ByteBuffer source = jpeg.duplicate();
        source.rewind();
        byte[] bytes = new byte[source.remaining()];
        source.get(bytes);
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inJustDecodeBounds = true;
        BitmapFactory.decodeByteArray(bytes, 0, bytes.length, options);
        int side = Math.max(options.outWidth, options.outHeight);
        if (side <= 0) {
            return null;
        }
        options.inJustDecodeBounds = false;
        options.inSampleSize = Math.max(1, Integer.highestOneBit(side / PREVIEW_SIDE));
        Bitmap decoded = BitmapFactory.decodeByteArray(bytes, 0, bytes.length, options);
        if (decoded == null) {
            return null;
        }
        float ratio = Math.min(1f, (float) PREVIEW_SIDE / Math.max(decoded.getWidth(), decoded.getHeight()));
        return Bitmap.createScaledBitmap(decoded, Math.max(1, Math.round(decoded.getWidth() * ratio)),
                Math.max(1, Math.round(decoded.getHeight() * ratio)), true)
                .copy(Bitmap.Config.ARGB_8888, false);
    }

    /** Keeps the start of the file, which holds the header, and drops the rest. */
    private static final class HeaderSink extends OutputStream {
        final byte[] data = new byte[MAX_HEADER];
        int length;

        @Override
        public void write(int b) {
            write(new byte[] {(byte) b}, 0, 1);
        }

        @Override
        public void write(byte[] b, int off, int len) {
            int kept = Math.min(len, data.length - length);
            System.arraycopy(b, off, data, length, kept);
            length += kept;
        }
    }

    private static final class ZeroStream extends InputStream {
        @Override
        public int read() {
            return 0;
        }

        @Override
        public int read(byte[] b, int off, int len) {
            Arrays.fill(b, off, off + len, (byte) 0);
            return len;
        }

        @Override
        public long skip(long n) {
            return n;
        }
    }
}
