package com.android.camera.util;

import android.app.Application;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.hardware.HardwareBuffer;
import android.hardware.SyncFence;
import android.location.Location;
import android.media.Image;
import android.media.ImageReader;
import android.media.MediaCodecInfo;
import android.media.MediaRecorder;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLExt;
import android.opengl.EGLSurface;
import android.opengl.GLES11Ext;
import android.opengl.GLES30;
import android.opengl.GLUtils;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Log;
import android.util.Size;
import android.view.Surface;

import com.android.camera.module.video.B;
import com.android.camera.module.video.H;
import com.android.camera.watermarkeffect.utils.JniGraphicBuffer;
import com.xiaomi.camera.basic.Global;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.ArrayDeque;
import java.util.concurrent.CompletableFuture;

/**
 * Draws the frame (watermark) into recorded videos. Xiaomi's app hands it to the camera driver, but the driver of this
 * phone only knows it for photos. So the camera writes into a stage of our own, which puts picture and frame together
 * on the graphics chip and passes them on to the encoder. Without a frame the camera writes to the encoder directly.
 */
public final class DadaVideoFrame {
    private static final String TAG = "DadaVideoFrame";
    private static final int VIDEO = 162;
    /** The app leaves out the same cases in its own list: 8K and 120 fps. */
    private static final int MAX_WIDTH = 3840;
    private static final int MAX_RATE = 60;
    /** 35 mm equivalent of the main camera, the other lenses follow from their zoom step (0.6 -> 14, 2.6 -> 60). */
    private static final float FOCAL_LENGTH = 23f;
    private static final int FRONT_FOCAL_LENGTH = 21;
    private static final String VIDEO_STYLES = "video_watermarks";

    private static volatile Plan plan;
    private static volatile String resolution = "4K";
    private static volatile int rate = 60;
    private static Stage stage;

    private DadaVideoFrame() {
    }

    private static boolean wanted(H setting, int rate) {
        u2.Q modes = g2.a.g();
        return modes.D(modes.u) == VIDEO && "normal".equals(setting.e) && rate <= MAX_RATE
                && setting.c.getWidth() <= MAX_WIDTH && com.android.camera.data.data.j.G1() && s5.a.b(true);
    }

    /** HDR, Log and Dolby Vision: the frame is drawn with 8 bits and would spoil their colours. */
    private static boolean tenBit(iq.p settings) {
        boolean hevc = settings.g == MediaRecorder.VideoEncoder.HEVC && settings.i != null
                && !Integer.valueOf(MediaCodecInfo.CodecProfileLevel.HEVCProfileMain).equals(settings.i.first);
        return hevc || settings.g == MediaRecorder.VideoEncoder.DOLBY_VISION;
    }

    /** Recorder settings are complete: remember what the frame says and enlarge the video by its border. */
    public static iq.p settings(iq.p settings, B recorder) {
        if (settings == null) {
            return null;
        }
        Size size = settings.k;
        resolution = size.getWidth() >= 7680 ? "8K" : size.getWidth() >= 3840 ? "4K" : size.getHeight() + "P";
        rate = settings.j;
        plan = null;
        try {
            if (wanted(recorder.e, settings.j) && !tenBit(settings)) {
                Plan next = new Plan(size, settings.q, focalLength(recorder));
                settings.k = next.encoded;
                plan = next;
            }
        } catch (RuntimeException e) {
            Log.e(TAG, "no frame", e);
        }
        return settings;
    }

    /** The surface the camera writes to. */
    public static synchronized Surface cameraSurface(Surface encoder, B recorder) {
        if (stage != null) {
            stage.close();
            stage = null;
        }
        if (encoder == null || plan == null) {
            return encoder;
        }
        stage = new Stage(encoder, recorder.e.c);
        return stage.surface();
    }

    private static int focalLength(B recorder) {
        if (g2.a.g().N()) {
            return FRONT_FOCAL_LENGTH;
        }
        B.c camera = recorder.g == null ? null : recorder.g.get();
        return Math.round(FOCAL_LENGTH * (camera == null ? 1f : camera.getCameraZoomRatio()));
    }

    private static boolean ofVideo(com.xiaomi.cam.watermark.a style) {
        return style.a.toString().contains(VIDEO_STYLES);
    }

    /** The styles of Video show resolution and frame rate where photos have shutter speed and ISO. */
    public static String speedOrResolution(com.xiaomi.cam.watermark.a style, String speed) {
        return ofVideo(style) ? resolution : speed;
    }

    /** Texts that the user can switch between time, place and exposure have their format in the engine. */
    public static void exposureFormat(com.xiaomi.cam.watermark.a style) {
        if (ofVideo(style)) {
            for (Object view : style.q().t()) {
                if (view instanceof vs.l) {
                    ((vs.l) view).F = "@{focal}mm  @{speed}  @{iso}fps";
                }
            }
        }
    }

    public static int isoOrRate(com.xiaomi.cam.watermark.a style, int iso) {
        return ofVideo(style) ? rate : iso;
    }

    /**
     * Size and place of picture and frame in one recording, seen upright. The engine only makes complete pictures, so it
     * frames a black and a white one: where both come out the same the frame is solid, where they differ the video shows.
     */
    private static final class Plan {
        private static final int[] SAMPLES = {Color.BLACK, Color.WHITE};
        private static final int GRID = 24;

        final Size encoded;
        final Size framed;
        final Rect picture;
        final int rotation;
        final CompletableFuture<Bitmap[]> frames;
        private final Application context = Global.getApplication();
        private final com.xiaomi.cam.watermark.a style = U8.d.c(true).a();
        private final Size upright;

        Plan(Size camera, int rotation, int focalLength) {
            this.rotation = rotation;
            boolean turned = rotation % 180 != 0;
            upright = turned ? new Size(camera.getHeight(), camera.getWidth()) : camera;
            Bitmap[] samples = new Bitmap[SAMPLES.length];
            for (int i = 0; i < samples.length; i++) {
                samples[i] = Bitmap.createBitmap(upright.getWidth(), upright.getHeight(), Bitmap.Config.ARGB_8888);
                samples[i].eraseColor(SAMPLES[i]);
            }
            Location location = i6.b.j().c();
            zi.a data = new zi.a(samples[0], qs.b.a, 0);
            data.f = (short) focalLength;
            data.g = 1f;
            data.h = 1;
            data.i = rate;
            data.l = System.currentTimeMillis();
            data.m = location;
            data.p = location != null;
            U8.d.a().a.f(style, data);
            Hg.a layout = style.E(context, samples[0], qs.b.a, 0, 1);
            framed = new Size(rounded(layout.a.getWidth()), rounded(layout.a.getHeight()));
            Rect place = layout.b;      // left, top, width, height
            picture = new Rect(place.left, place.top, place.left + place.right, place.top + place.bottom);
            encoded = turned ? new Size(framed.getHeight(), framed.getWidth()) : framed;
            Log.i(TAG, "style " + style.a + " camera " + camera + " turned " + rotation + " framed " + framed
                    + " picture " + picture);
            frames = CompletableFuture.supplyAsync(() -> new Bitmap[]{frame(samples[0]), frame(samples[1])});
        }

        /** The finished bitmap has sides that are multiples of 4. */
        private static int rounded(int side) {
            return side + 3 & ~3;
        }

        private Bitmap frame(Bitmap of) {
            long start = System.nanoTime();
            Bitmap result = style.c(context, of, qs.b.a, 0);
            Log.i(TAG, "frame " + result.getWidth() + "x" + result.getHeight() + " in "
                    + (System.nanoTime() - start) / 1000000 + " ms");
            return result;
        }

        /** Some backgrounds are the blurred picture itself. */
        boolean needsPicture() {
            Bitmap[] samples = frames.join();
            for (int i = 0; i < GRID * GRID; i++) {
                int x = (2 * (i % GRID) + 1) * samples[0].getWidth() / (2 * GRID);
                int y = (2 * (i / GRID) + 1) * samples[0].getHeight() / (2 * GRID);
                if (!picture.contains(x, y) && samples[0].getPixel(x, y) != samples[1].getPixel(x, y)) {
                    return true;
                }
            }
            return false;
        }

        Bitmap framed(Bitmap snapshot) {
            return frame(Bitmap.createScaledBitmap(snapshot, upright.getWidth(), upright.getHeight(), true));
        }
    }

    /** Camera -> ImageReader -> texture -> encoder. Everything after the reader runs on one thread. */
    private static final class Stage implements ImageReader.OnImageAvailableListener {
        /** The stabiliser holds back half a second of pictures and hands them over all at once when a recording stops. */
        private static final int WAITING_IMAGES = 16;
        private static final int READ_IMAGES = 3;
        private static final long READ_TIMEOUT_NS = 100_000_000;
        /** The encoder's surface is given back this long after the last picture, so the next recording can set it up. */
        private static final long IDLE_MS = 300;
        private static final int CORNERS = 4;
        /** Pixels of the picture below the frame's border; the engine rounds and would leave a dark line. */
        private static final int OVERLAP = 4;
        private static final String VERTEX_SHADER = "attribute vec4 place; attribute vec2 source;"
                + "varying vec2 at; void main() { gl_Position = place; at = source; }";
        private static final String PICTURE_SHADER = "#extension GL_OES_EGL_image_external : require\n"
                + "precision highp float; varying vec2 at; uniform samplerExternalOES image;"
                + "void main() { gl_FragColor = vec4(texture2D(image, at).rgb, 1.0); }";
        private static final String FRAME_SHADER = "precision highp float; varying vec2 at; uniform sampler2D image;"
                + "uniform sampler2D onWhite; void main() { vec3 black = texture2D(image, at).rgb;"
                + "vec3 seen = texture2D(onWhite, at).rgb - black;"
                + "gl_FragColor = vec4(black, 1.0 - clamp(max(seen.r, max(seen.g, seen.b)), 0.0, 1.0)); }";
        private static final String PLAIN_SHADER = "precision highp float; varying vec2 at; uniform sampler2D image;"
                + "void main() { gl_FragColor = texture2D(image, at); }";
        /** Long side of the picture that a blurred background is made of. */
        private static final int SNAPSHOT_SIDE = 640;

        private final Surface encoder;
        private final Size size;
        private final Handler handler;
        private final ImageReader reader;
        private final Runnable release = this::releaseEncoder;
        private final FloatBuffer places = floats();
        private final FloatBuffer sources = floats();
        private EGLDisplay display = EGL14.EGL_NO_DISPLAY;
        private EGLContext context;
        private EGLConfig config;
        private EGLSurface idle;
        private EGLSurface output = EGL14.EGL_NO_SURFACE;
        private Plan current;
        /** Pictures that the graphics chip may still be reading, oldest first. */
        private final ArrayDeque<Picture> read = new ArrayDeque<>();
        private int pictureTexture;
        private int onBlackTexture;
        private int onWhiteTexture;
        private int backgroundTexture;
        private boolean background;
        private int pictureProgram;
        private int frameProgram;
        private int plainProgram;
        private int drawn;

        Stage(Surface encoder, Size size) {
            this.encoder = encoder;
            this.size = size;
            HandlerThread thread = new HandlerThread(TAG, android.os.Process.THREAD_PRIORITY_DISPLAY);
            thread.start();
            handler = new Handler(thread.getLooper());
            // The same usage as the encoder's surface. With the one for textures the camera service would let a new picture
            // replace one that is still waiting.
            reader = ImageReader.newInstance(size.getWidth(), size.getHeight(), ImageFormat.PRIVATE, WAITING_IMAGES,
                    HardwareBuffer.USAGE_VIDEO_ENCODE);
            reader.setOnImageAvailableListener(this, handler);
            handler.post(this::prepare);
        }

        Surface surface() {
            return reader.getSurface();
        }

        void close() {
            handler.post(() -> {
                releaseEncoder();
                reader.close();
                if (display != EGL14.EGL_NO_DISPLAY) {
                    EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
                    EGL14.eglDestroySurface(display, idle);
                    EGL14.eglDestroyContext(display, context);
                    EGL14.eglReleaseThread();
                }
                handler.getLooper().quitSafely();
            });
        }

        private void prepare() {
            display = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
            int[] version = new int[2];
            EGL14.eglInitialize(display, version, 0, version, 1);
            EGLConfig[] found = new EGLConfig[1];
            EGL14.eglChooseConfig(display, new int[]{EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8,
                    EGL14.EGL_ALPHA_SIZE, 8, EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE,
                    EGL14.EGL_WINDOW_BIT | EGL14.EGL_PBUFFER_BIT, EGLExt.EGL_RECORDABLE_ANDROID, 1, EGL14.EGL_NONE},
                    0, found, 0, 1, new int[1], 0);
            config = found[0];
            context = EGL14.eglCreateContext(display, config, EGL14.EGL_NO_CONTEXT,
                    new int[]{EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE}, 0);
            idle = EGL14.eglCreatePbufferSurface(display, config,
                    new int[]{EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE}, 0);
            EGL14.eglMakeCurrent(display, idle, idle, context);
            int[] textures = new int[4];
            GLES30.glGenTextures(textures.length, textures, 0);
            pictureTexture = textures[0];
            onBlackTexture = textures[1];
            onWhiteTexture = textures[2];
            backgroundTexture = textures[3];
            pictureProgram = program(PICTURE_SHADER);
            frameProgram = program(FRAME_SHADER);
            plainProgram = program(PLAIN_SHADER);
            System.loadLibrary("watermark_effect");
        }

        @Override
        public void onImageAvailable(ImageReader from) {
            handler.removeCallbacks(release);
            try {
                Image image = from.acquireNextImage();
                if (image == null) {
                    return;
                }
                Picture picture = new Picture(image, pictureTexture);
                Plan wanted = plan;
                if (wanted != null && (wanted == current || start(wanted))) {
                    draw(image.getTimestamp());
                }
                picture.drawn();
                read.add(picture);
                returnPictures(READ_IMAGES);
            } catch (IOException | RuntimeException e) {
                Log.e(TAG, "picture lost", e);
            }
            handler.postDelayed(release, IDLE_MS);
        }

        /** Give pictures back to the camera until no more than this many are left. */
        private void returnPictures(int keep) {
            while (read.size() > keep) {
                read.poll().close();
            }
        }

        private boolean start(Plan wanted) {
            releaseEncoder();
            Bitmap[] frames = wanted.frames.join();
            current = wanted;
            background = wanted.needsPicture();
            if (background) {
                upload(backgroundTexture, wanted.framed(snapshot()));
            }
            output = EGL14.eglCreateWindowSurface(display, config, encoder, new int[]{EGL14.EGL_NONE}, 0);
            if (output == EGL14.EGL_NO_SURFACE || !EGL14.eglMakeCurrent(display, output, output, context)) {
                Log.e(TAG, "no way to the encoder, error " + EGL14.eglGetError());
                current = null;
                return false;
            }
            // With 0 a new picture would replace one that the encoder has not taken yet.
            EGL14.eglSwapInterval(display, 1);
            upload(onBlackTexture, frames[0]);
            upload(onWhiteTexture, frames[1]);
            drawn = 0;
            return true;
        }

        /** The camera's present picture, small and upright. */
        private Bitmap snapshot() {
            int scale = Math.max(1, Math.max(size.getWidth(), size.getHeight()) / SNAPSHOT_SIDE);
            int width = current.upright.getWidth() / scale;
            int height = current.upright.getHeight() / scale;
            int[] names = new int[2];
            GLES30.glGenTextures(1, names, 0);
            GLES30.glGenFramebuffers(1, names, 1);
            GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, names[0]);
            GLES30.glTexImage2D(GLES30.GL_TEXTURE_2D, 0, GLES30.GL_RGBA, width, height, 0, GLES30.GL_RGBA,
                    GLES30.GL_UNSIGNED_BYTE, null);
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, names[1]);
            GLES30.glFramebufferTexture2D(GLES30.GL_FRAMEBUFFER, GLES30.GL_COLOR_ATTACHMENT0, GLES30.GL_TEXTURE_2D, names[0], 0);
            GLES30.glViewport(0, 0, width, height);
            GLES30.glDisable(GLES30.GL_BLEND);
            sources.clear();
            for (int corner = 0; corner < CORNERS; corner++) {
                sources.put(turnedX(corner % 2, corner / 2)).put(turnedY(corner % 2, corner / 2));
            }
            // Rows are read from the bottom, so the top of the picture goes there.
            paint(pictureProgram, GLES11Ext.GL_TEXTURE_EXTERNAL_OES, pictureTexture, new float[]{-1, -1, 1, -1, -1, 1, 1, 1});
            ByteBuffer pixels = ByteBuffer.allocateDirect(4 * width * height).order(ByteOrder.nativeOrder());
            GLES30.glReadPixels(0, 0, width, height, GLES30.GL_RGBA, GLES30.GL_UNSIGNED_BYTE, pixels);
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0);
            GLES30.glDeleteFramebuffers(1, names, 1);
            GLES30.glDeleteTextures(1, names, 0);
            Bitmap result = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
            result.copyPixelsFromBuffer(pixels);
            return result;
        }

        private void draw(long time) {
            GLES30.glViewport(0, 0, current.encoded.getWidth(), current.encoded.getHeight());
            GLES30.glClearColor(0, 0, 0, 1);
            GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT);
            GLES30.glDisable(GLES30.GL_BLEND);
            Rect inside = current.picture;
            Rect all = new Rect(0, 0, current.framed.getWidth(), current.framed.getHeight());
            if (background) {
                paint(plainProgram, backgroundTexture, all, 0);
            }
            paint(pictureProgram, pictureTexture, inside, background ? 0 : OVERLAP);
            GLES30.glEnable(GLES30.GL_BLEND);
            GLES30.glBlendFunc(GLES30.GL_ONE, GLES30.GL_ONE_MINUS_SRC_ALPHA);
            GLES30.glActiveTexture(GLES30.GL_TEXTURE1);
            GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, onWhiteTexture);
            paint(frameProgram, onBlackTexture, background ? inside : all, 0);
            EGLExt.eglPresentationTimeANDROID(display, output, time);
            if (!EGL14.eglSwapBuffers(display, output)) {
                Log.w(TAG, "the encoder took no picture, error " + EGL14.eglGetError());
            }
            drawn++;
        }

        /**
         * One rectangle, given upright; the encoder's picture lies the way the sensor does. The camera's picture is read as
         * it lies in memory, like the encoder does: the turn that Android attaches to it is meant for the screen. Of a
         * frame bitmap the same rectangle is taken.
         */
        private void paint(int program, int texture, Rect upright, int overlap) {
            boolean ofCamera = program == pictureProgram;
            float width = current.framed.getWidth();
            float height = current.framed.getHeight();
            float[] corners = new float[2 * CORNERS];
            sources.clear();
            for (int corner = 0; corner < CORNERS; corner++) {
                int across = corner % 2;
                int down = corner / 2;
                float u = (across == 0 ? upright.left - overlap : upright.right + overlap) / width;
                float v = (down == 0 ? upright.top - overlap : upright.bottom + overlap) / height;
                corners[2 * corner] = 2 * turnedX(u, v) - 1;
                corners[2 * corner + 1] = 1 - 2 * turnedY(u, v);
                // Beyond its edge the camera's picture repeats the last row.
                float right = across + (2 * across - 1) * overlap / (float) upright.width();
                float below = down + (2 * down - 1) * overlap / (float) upright.height();
                sources.put(ofCamera ? turnedX(right, below) : u).put(ofCamera ? turnedY(right, below) : v);
            }
            paint(program, ofCamera ? GLES11Ext.GL_TEXTURE_EXTERNAL_OES : GLES30.GL_TEXTURE_2D, texture, corners);
        }

        private void paint(int program, int target, int texture, float[] corners) {
            places.clear();
            places.put(corners).flip();
            sources.flip();
            GLES30.glUseProgram(program);
            GLES30.glActiveTexture(GLES30.GL_TEXTURE0);
            GLES30.glBindTexture(target, texture);
            GLES30.glUniform1i(GLES30.glGetUniformLocation(program, "image"), 0);
            GLES30.glUniform1i(GLES30.glGetUniformLocation(program, "onWhite"), 1);
            attribute(program, "place", places);
            attribute(program, "source", sources);
            GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, CORNERS);
        }

        private static void upload(int texture, Bitmap picture) {
            GLES30.glActiveTexture(GLES30.GL_TEXTURE0);
            GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, texture);
            smooth(GLES30.GL_TEXTURE_2D);
            GLUtils.texImage2D(GLES30.GL_TEXTURE_2D, 0, picture, 0);
        }

        private float turnedX(float u, float v) {
            return switch (current.rotation) {
                case 90 -> v;
                case 180 -> 1 - u;
                case 270 -> 1 - v;
                default -> u;
            };
        }

        private float turnedY(float u, float v) {
            return switch (current.rotation) {
                case 90 -> 1 - u;
                case 180 -> 1 - v;
                case 270 -> u;
                default -> v;
            };
        }

        private void releaseEncoder() {
            returnPictures(0);
            if (output != EGL14.EGL_NO_SURFACE) {
                EGL14.eglMakeCurrent(display, idle, idle, context);
                EGL14.eglDestroySurface(display, output);
                output = EGL14.EGL_NO_SURFACE;
                Log.i(TAG, "pictures drawn: " + drawn);
            }
            current = null;
        }

        private static FloatBuffer floats() {
            return ByteBuffer.allocateDirect(2 * CORNERS * Float.BYTES).order(ByteOrder.nativeOrder()).asFloatBuffer();
        }

        private static void smooth(int target) {
            GLES30.glTexParameteri(target, GLES30.GL_TEXTURE_MIN_FILTER, GLES30.GL_LINEAR);
            GLES30.glTexParameteri(target, GLES30.GL_TEXTURE_MAG_FILTER, GLES30.GL_LINEAR);
            GLES30.glTexParameteri(target, GLES30.GL_TEXTURE_WRAP_S, GLES30.GL_CLAMP_TO_EDGE);
            GLES30.glTexParameteri(target, GLES30.GL_TEXTURE_WRAP_T, GLES30.GL_CLAMP_TO_EDGE);
        }

        private static void attribute(int program, String name, FloatBuffer values) {
            int place = GLES30.glGetAttribLocation(program, name);
            GLES30.glEnableVertexAttribArray(place);
            GLES30.glVertexAttribPointer(place, 2, GLES30.GL_FLOAT, false, 0, values);
        }

        private static int program(String fragmentShader) {
            int program = GLES30.glCreateProgram();
            GLES30.glAttachShader(program, shader(GLES30.GL_VERTEX_SHADER, VERTEX_SHADER));
            GLES30.glAttachShader(program, shader(GLES30.GL_FRAGMENT_SHADER, fragmentShader));
            GLES30.glLinkProgram(program);
            return program;
        }

        private static int shader(int kind, String text) {
            int shader = GLES30.glCreateShader(kind);
            GLES30.glShaderSource(shader, text);
            GLES30.glCompileShader(shader);
            String report = GLES30.glGetShaderInfoLog(shader);
            if (!report.isEmpty()) {
                Log.e(TAG, "shader: " + report);
            }
            return shader;
        }
    }

    /**
     * One picture of the camera as a texture. It is not taken out of the reader (ImageWriter would do that): the camera
     * would get a new buffer for every picture and lose some of those it hands over at once when a recording stops.
     */
    private static final class Picture {
        private final Image image;
        private final HardwareBuffer buffer;
        private final long texture;
        private long done;

        Picture(Image image, int name) throws IOException {
            this.image = image;
            SyncFence written = image.getFence();
            if (written.isValid()) {
                written.awaitForever();
            }
            buffer = image.getHardwareBuffer();
            texture = JniGraphicBuffer.bindTexId(buffer, name, GLES11Ext.GL_TEXTURE_EXTERNAL_OES);
        }

        void drawn() {
            done = GLES30.glFenceSync(GLES30.GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
        }

        void close() {
            GLES30.glClientWaitSync(done, GLES30.GL_SYNC_FLUSH_COMMANDS_BIT, Stage.READ_TIMEOUT_NS);
            GLES30.glDeleteSync(done);
            JniGraphicBuffer.releaseEglImageKHR(texture);
            buffer.close();
            image.close();
        }
    }
}
