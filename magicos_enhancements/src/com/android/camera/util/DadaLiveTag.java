package com.android.camera.util;

import android.media.MediaMetadataRetriever;
import android.util.Log;
import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Makes motion photos playable in the MagicOS Gallery.
 *
 * The app writes Google motion photos. The MagicOS Gallery does not know that format: it looks for three text fields
 * of 20 bytes at the very end of the file (version and cover frame, start and duration in ms, distance to the video).
 * The fields go into an MP4 "free" box at the end of the video, before the app joins it to the photo. Players skip
 * such a box, so the file stays a valid Google motion photo too.
 */
public final class DadaLiveTag {
    private static final String TAG = "DadaLiveTag";
    private static final int FIELD_BYTES = 20;
    private static final int BOX_HEADER_BYTES = 8;
    private static final int BOX_BYTES = BOX_HEADER_BYTES + 3 * FIELD_BYTES;
    private static final int COVER_FRAME = 0;

    private DadaLiveTag() {}

    public static void append(File video) {
        try {
            long duration = durationMs(video);
            try (RandomAccessFile file = new RandomAccessFile(video, "rw")) {
                long length = file.length();
                file.seek(length);
                file.write(box(length, duration));
            }
        } catch (IOException | RuntimeException e) {
            Log.w(TAG, "live photo tag not written", e);
        }
    }

    private static byte[] box(long videoLength, long durationMs) {
        long distance = videoLength + BOX_HEADER_BYTES + FIELD_BYTES;
        return ByteBuffer.allocate(BOX_BYTES)
                .putInt(BOX_BYTES)
                .put("free".getBytes(StandardCharsets.US_ASCII))
                .put(field(String.format(Locale.ROOT, "v2_f%02d", COVER_FRAME)))
                .put(field("0:" + durationMs))
                .put(field("LIVE_" + distance))
                .array();
    }

    private static byte[] field(String text) {
        return String.format(Locale.ROOT, "%-" + FIELD_BYTES + "s", text).getBytes(StandardCharsets.US_ASCII);
    }

    private static long durationMs(File video) throws IOException {
        MediaMetadataRetriever reader = new MediaMetadataRetriever();
        try {
            reader.setDataSource(video.getPath());
            return Long.parseLong(reader.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));
        } finally {
            reader.release();
        }
    }
}
