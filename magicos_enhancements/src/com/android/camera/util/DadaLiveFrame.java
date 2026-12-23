package com.android.camera.util;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.Matrix;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Log;
import android.view.PixelCopy;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewGroup;
import com.android.camera.features.mode.masterlive.MasterLiveModule;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;

/**
 * Still picture for the 120 fps "Live cinematography" style (Red carpet).
 *
 * The Mi 18 Pro takes the still from an extra camera stream. The Xiaomi 15 camera cannot add such a stream to a
 * 120 fps session, so the app would wait for a picture that never comes and would save nothing. This helper copies the
 * preview picture at the moment of the shutter and hands it over as a JPEG in sensor orientation.
 */
public final class DadaLiveFrame {
    private static final String TAG = "DadaLiveFrame";
    /** Size of the preview stream of a 120 fps session, in portrait. */
    private static final int WIDTH = 1080;
    private static final int HEIGHT = 1920;
    private static final int QUALITY = 96;
    /** The rear sensors are mounted a quarter turn from portrait. */
    private static final int PORTRAIT_TO_SENSOR = -90;

    private DadaLiveFrame() {}

    public static void capture(Activity activity, MasterLiveModule module, long timestamp) {
        SurfaceView preview = activity == null ? null : findPreview(activity.getWindow().getDecorView());
        if (preview == null) {
            Log.w(TAG, "no preview surface");
            return;
        }
        HandlerThread thread = new HandlerThread(TAG);
        thread.start();
        Bitmap frame = Bitmap.createBitmap(WIDTH, HEIGHT, Bitmap.Config.ARGB_8888);
        try {
            PixelCopy.request(preview, frame, result -> {
                try {
                    if (result == PixelCopy.SUCCESS) {
                        deliver(module, frame, timestamp);
                    } else {
                        Log.w(TAG, "preview copy failed: " + result);
                    }
                } finally {
                    thread.quitSafely();
                }
            }, new Handler(thread.getLooper()));
        } catch (IllegalArgumentException e) {
            Log.w(TAG, "preview surface not valid", e);
            thread.quitSafely();
        }
    }

    private static void deliver(MasterLiveModule module, Bitmap frame, long timestamp) {
        Matrix turn = new Matrix();
        turn.postRotate(PORTRAIT_TO_SENSOR);
        Bitmap turned = Bitmap.createBitmap(frame, 0, 0, WIDTH, HEIGHT, turn, false);
        ByteArrayOutputStream jpeg = new ByteArrayOutputStream(1 << 20);
        turned.compress(Bitmap.CompressFormat.JPEG, QUALITY, jpeg);
        Log.i(TAG, "still " + turned.getWidth() + "x" + turned.getHeight() + ", " + jpeg.size() + " B");
        module.fillImage2Module(new Jpeg(jpeg.toByteArray()), timestamp, turned.getWidth(), turned.getHeight());
        frame.recycle();
        turned.recycle();
    }

    private static SurfaceView findPreview(View view) {
        if (view instanceof SurfaceView && view.isShown() && view.getWidth() >= view.getRootView().getWidth()) {
            return (SurfaceView) view;
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                SurfaceView found = findPreview(group.getChildAt(i));
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }

    /** JPEG bytes in the form that the app passes between its save stages. */
    private static final class Jpeg implements Vh.e {
        private final byte[] data;

        Jpeg(byte[] data) {
            this.data = data;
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
        public boolean c() {
            return false;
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
}
