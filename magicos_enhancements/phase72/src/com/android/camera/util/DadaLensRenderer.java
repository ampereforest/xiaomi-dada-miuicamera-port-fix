package com.android.camera.util;

import android.opengl.GLES30;
import android.util.Log;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/**
 * Look of the master lenses in the viewfinder. The driver draws it into the photo, but its viewfinder engine ignores the
 * lens. The numbers are measured from photos that carry their untouched source: Noctilux darkens the corners, Thambar
 * lays a soft picture over the sharp one and lifts the bright tones. The other lenses only differ in the blur itself.
 * Takes the place of the app's own soft focus renderer, which nothing switches on.
 */
public final class DadaLensRenderer extends Tu.x {
    private static final String TAG = "DadaLensRenderer";
    private static final int PORTRAIT = 171;
    private static final int NOCTILUX = 2;
    private static final int THAMBAR = 4;
    private static final int VERTICES = 4;

    private static final String VERTEX_SHADER = "#version 300 es\n"
            + "in vec2 corner;\n"
            + "out vec2 place;\n"
            + "void main() {\n"
            + "    place = corner * 0.5 + 0.5;\n"
            + "    gl_Position = vec4(corner, 0.0, 1.0);\n"
            + "}\n";

    private static final String FRAGMENT_SHADER = "#version 300 es\n"
            + "precision highp float;\n"
            + "uniform sampler2D frame;\n"
            + "uniform vec2 size;\n"
            + "uniform int lens;\n"
            + "in vec2 place;\n"
            + "out vec4 color;\n"
            // Gauss blur of 0.25 % of the long side: the centre and two rings of eight.
            + "vec3 soft(vec3 sharp) {\n"
            + "    vec2 sigma = 0.0025 * max(size.x, size.y) / size;\n"
            + "    vec3 sum = sharp;\n"
            + "    float total = 1.0;\n"
            + "    for (int i = 0; i < 8; i++) {\n"
            + "        float angle = 0.7853982 * float(i);\n"
            + "        vec2 inner = vec2(cos(angle), sin(angle));\n"
            + "        vec2 outer = vec2(cos(angle + 0.3926991), sin(angle + 0.3926991));\n"
            + "        sum += 0.61 * texture(frame, place + inner * sigma).rgb;\n"
            + "        sum += 0.27 * texture(frame, place + outer * sigma * 2.0).rgb;\n"
            + "        total += 0.88;\n"
            + "    }\n"
            + "    return sum / total;\n"
            + "}\n"
            + "void main() {\n"
            + "    vec4 source = texture(frame, place);\n"
            + "    vec3 result = source.rgb;\n"
            + "    if (lens == " + NOCTILUX + ") {\n"
            + "        float radius = length((place - 0.5) * size) / length(size * 0.5);\n"
            + "        float outside = max(radius - 0.55, 0.0);\n"
            + "        result *= 1.0 - 1.225 * pow(outside, 1.61);\n"
            + "    } else if (lens == " + THAMBAR + ") {\n"
            + "        result = mix(result, soft(result), 0.65);\n"
            + "        float level = clamp(dot(result, vec3(0.299, 0.587, 0.114)), 0.001, 1.0);\n"
            + "        result *= 1.0 + 0.67 * pow(level, 1.5) * (1.0 - level);\n"
            + "    }\n"
            + "    color = vec4(min(result, 1.0), source.a);\n"
            + "}\n";

    private static volatile int lens;
    private static volatile DadaLensRenderer attached;

    private final FloatBuffer corners = ByteBuffer.allocateDirect(VERTICES * 2 * Float.BYTES)
            .order(ByteOrder.nativeOrder()).asFloatBuffer().put(new float[] {-1f, -1f, 1f, -1f, -1f, 1f, 1f, 1f});
    private Iu.y engine;
    private int program;
    private int cornerInput;
    private int frameInput;
    private int sizeInput;
    private int lensInput;

    /** The lens the app has just asked the driver for. */
    public static void show(int number) {
        lens = number;
        DadaLensRenderer renderer = attached;
        if (renderer != null) {
            renderer.follow();
        }
    }

    private void follow() {
        boolean wanted = (lens == NOCTILUX || lens == THAMBAR) && inPortrait();
        if (a != wanted) {
            Log.i(TAG, "lens " + lens + " drawn " + wanted);
            engine.S(b(), wanted);
        }
    }

    private static boolean inPortrait() {
        u2.Q modes = g2.a.g();
        return modes.D(modes.u) == PORTRAIT;
    }

    @Override
    public Ku.d b() {
        return Ku.d.h;
    }

    @Override
    public void d(Iu.y engine) {
        super.d(engine);
        this.engine = engine;
        attached = this;
        follow();
    }

    @Override
    public void f() {
        super.f();
        if (attached == this) {
            attached = null;
        }
        if (program != 0) {
            GLES30.glDeleteProgram(program);
            program = 0;
        }
    }

    @Override
    public int g(Iu.C frame) {
        if (program == 0) {
            prepare();
        }
        int width = frame.b();
        int height = frame.a();
        GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, frame.c.d.a());
        GLES30.glViewport(0, 0, width, height);
        GLES30.glDisable(GLES30.GL_BLEND);
        GLES30.glUseProgram(program);
        GLES30.glActiveTexture(GLES30.GL_TEXTURE0);
        GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, frame.c.c.c());
        GLES30.glUniform1i(frameInput, 0);
        GLES30.glUniform2f(sizeInput, width, height);
        GLES30.glUniform1i(lensInput, lens);
        GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, 0);
        corners.position(0);
        GLES30.glEnableVertexAttribArray(cornerInput);
        GLES30.glVertexAttribPointer(cornerInput, 2, GLES30.GL_FLOAT, false, 0, corners);
        GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, VERTICES);
        GLES30.glDisableVertexAttribArray(cornerInput);
        GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0);
        return frame.c.d.c();
    }

    private void prepare() {
        int vertex = compile(GLES30.GL_VERTEX_SHADER, VERTEX_SHADER);
        int fragment = compile(GLES30.GL_FRAGMENT_SHADER, FRAGMENT_SHADER);
        program = GLES30.glCreateProgram();
        GLES30.glAttachShader(program, vertex);
        GLES30.glAttachShader(program, fragment);
        GLES30.glLinkProgram(program);
        GLES30.glDeleteShader(vertex);
        GLES30.glDeleteShader(fragment);
        cornerInput = GLES30.glGetAttribLocation(program, "corner");
        frameInput = GLES30.glGetUniformLocation(program, "frame");
        sizeInput = GLES30.glGetUniformLocation(program, "size");
        lensInput = GLES30.glGetUniformLocation(program, "lens");
    }

    private static int compile(int type, String source) {
        int shader = GLES30.glCreateShader(type);
        GLES30.glShaderSource(shader, source);
        GLES30.glCompileShader(shader);
        int[] compiled = new int[1];
        GLES30.glGetShaderiv(shader, GLES30.GL_COMPILE_STATUS, compiled, 0);
        if (compiled[0] == 0) {
            Log.e(TAG, "shader: " + GLES30.glGetShaderInfoLog(shader));
        }
        return shader;
    }
}
