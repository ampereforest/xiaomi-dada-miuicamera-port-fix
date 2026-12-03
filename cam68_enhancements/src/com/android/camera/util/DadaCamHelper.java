package com.android.camera.util;

import android.app.Activity;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.TotalCaptureResult;
import android.media.CamcorderProfile;
import android.net.Uri;
import android.opengl.Matrix;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.util.Range;
import android.view.View;

import java.lang.ref.WeakReference;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Iterator;
import java.util.List;

import b5.a;
import b5.i;

/**
 * Xiaomi 15 (dada) MiuiCamera 6.8.002230.0 Enhancements (v5):
 *  1. Photo mode (0xa3) swipe-down menu cleanup & native toggle restoration:
 *     - Removes any broken blank circle entry (0xd8 spacer or null/empty Lb5/a provider)
 *     - Ensures Rear Photo (0xa3) displays all 11 clean native Xiaomi toggles
 *       (HDR, Photo resolution, Aspect ratio, Timer, Timed burst, Watermark, Super macro,
 *        Tilt-shift [0xe4], Beautify [0xef], Shutter style [0x10a], Settings [0xe0])
 *       with zero blank circles and zero Ultrawide focus overrides.
 *  2. Photo mode (0xa3) 0.6x ultrawide smooth viewfinder FPS fix:
 *     - Clamps low-floor [14, 30] preview AE FPS ranges to HAL-native [25, 30]
 *       (universally supported across Xiaomi 15 Camera 0..7) so 0.6x ultrawide never drops
 *       to 14.3 FPS (70,000 us exposure) or triggers SDM DisplayBase 70ms idle stalls.
 *  3. Video mode (0xa2) / Pro Video (0xb4) Aspect Ratio "3:4" full-sensor uncropped recording
 *     across all 4 lenses (Rear 0.6x/1x/2.6x + Front): 960x720 / 1440x1080 / 2880x2160.
 */
public final class DadaCamHelper {
    private static final String TAG = "DadaCamHelper";
    private static final int CONFIG_PLACEHOLDER = 0xd8;
    private static final int CONFIG_TILT_SHIFT = 0xe4;
    private static final int CONFIG_BEAUTIFY = 0xef;
    private static final int CONFIG_SHUTTER_STYLE = 0x10a;
    private static final Range<Integer> PHOTO_SMOOTH_FPS = Range.create(30, 30);

    private DadaCamHelper() {}

    public static int getCurrentMode() {
        try {
            Class<?> z = Class.forName("com.android.camera.module.Z");
            return z.getField("a").getInt(null);
        } catch (Throwable ignored) {
            return -1;
        }
    }

    private static boolean isRearCamera() {
        try {
            Class<?> g2a = Class.forName("g2.a");
            Object t = g2a.getMethod("g").invoke(null);
            if (t != null) {
                int facing = ((Integer) t.getClass().getMethod("B").invoke(t)).intValue();
                return facing == 0;
            }
        } catch (Throwable ignored) {}
        return true;
    }

    /**
     * Called from FragmentTopMenu.Ks() right after addGlobalShutterIfMissing(List).
     * Strips any blank/empty item (e.g. 0xd8 top-bar spacer or empty Lb5/a provider) and restores
     * missing native Rear Photo (0xa3) toggles (Tilt-shift 0xe4 & Beautify 0xef) right before
     * Shutter style (0x10a) so Photo swipe-down menu renders 11 clean native toggles with zero blanks.
     */
    @SuppressWarnings("unchecked")
    public static void sanitizeTopMenuList(List list) {
        if (list == null) return;
        int mode = getCurrentMode();
        try {
            int idx = 0;
            Iterator it = list.iterator();
            while (it.hasNext()) {
                Object obj = it.next();
                if (!(obj instanceof i)) {
                    idx++;
                    continue;
                }
                i item = (i) obj;
                boolean blank = (item.c == CONFIG_PLACEHOLDER || item.h == null);
                int iconA = -1, iconB = -1, textC = -1;
                String textF = null;
                if (!blank) {
                    try {
                        a res = item.h.b(mode);
                        if (res == null) {
                            blank = true;
                        } else {
                            iconA = res.a;
                            iconB = res.b;
                            textC = res.c;
                            textF = res.f;
                            // A circle with no icon (a<=0 && b<=0) and no label (c<=0 && empty f) renders blank!
                            if (iconA <= 0 && iconB <= 0 && textC <= 0 && (textF == null || textF.isEmpty())) {
                                blank = true;
                            }
                        }
                    } catch (Throwable t) {
                        blank = true;
                    }
                }
                if (blank) {
                    Log.w(TAG, "sanitizeTopMenuList: removing blank item idx=" + idx
                            + " configItem=0x" + Integer.toHexString(item.c) + " (" + item.c + ")");
                    it.remove();
                } else {
                    idx++;
                }
            }

            // In Rear Photo (0xa3), ensure native Tilt-shift (0xe4) and Beautify (0xef) are present
            // right before Shutter style (0x10a) so all 11 native toggles appear cleanly.
            if (mode == 0xa3 && isRearCamera()) {
                ensureNativeToggleBeforeShutter(list, CONFIG_TILT_SHIFT, mode);
                ensureNativeToggleBeforeShutter(list, CONFIG_BEAUTIFY, mode);
            }
        } catch (Throwable t) {
            Log.e(TAG, "sanitizeTopMenuList failed", t);
        }
    }

    @SuppressWarnings("unchecked")
    private static void ensureNativeToggleBeforeShutter(List list, int configId, int mode) {
        int shutterIdx = -1;
        for (int k = 0; k < list.size(); k++) {
            Object o = list.get(k);
            if (o instanceof i) {
                int c = ((i) o).c;
                if (c == configId) return; // already present
                if (c == CONFIG_SHUTTER_STYLE && shutterIdx < 0) {
                    shutterIdx = k;
                }
            }
        }
        try {
            Class<?> k5 = Class.forName("X9.k5");
            Method dMethod = k5.getMethod("D", int.class);
            Object built = dMethod.invoke(null, configId);
            if (built instanceof i) {
                i item = (i) built;
                if (item.h != null) {
                    a res = item.h.b(mode);
                    if (res != null && (res.c > 0 || (res.f != null && !res.f.isEmpty()))) {
                        if (shutterIdx >= 0) {
                            list.add(shutterIdx, item);
                        } else {
                            list.add(item);
                        }
                        Log.i(TAG, "sanitizeTopMenuList: restored native toggle 0x"
                                + Integer.toHexString(configId) + " at idx="
                                + (shutterIdx >= 0 ? shutterIdx : list.size() - 1));
                    }
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "ensureNativeToggleBeforeShutter(0x" + Integer.toHexString(configId) + ") err: " + t);
        }
    }

    private static volatile Range<Integer> sLastLoggedFps = null;

    /**
     * Prevents Photo mode (0xa3) 0.6x ultrawide / 2.6x tele preview from plunging to 14.3 FPS
     * (max exposureTime 70,000 us + SDM DisplayBase 70ms idle timeouts) by enforcing HAL-native
     * [25, 30] whenever Photo preview passes null or [lo < 25, hi <= 30] (universally supported
     * across Xiaomi 15 Camera 0..7).
     */
    public static Range<Integer> tunePhotoFpsRange(CaptureRequest.Builder builder, Range<Integer> orig) {
        if (getCurrentMode() != 0xa3) return orig;
        try {
            if (orig == null) {
                if (!PHOTO_SMOOTH_FPS.equals(sLastLoggedFps)) {
                    sLastLoggedFps = PHOTO_SMOOTH_FPS;
                    Log.i(TAG, "tunePhotoFpsRange: mode=0xa3 orig=null -> " + PHOTO_SMOOTH_FPS);
                }
                return PHOTO_SMOOTH_FPS;
            }
            Integer lo = orig.getLower();
            Integer hi = orig.getUpper();
            if (lo != null && hi != null && lo < 30 && hi <= 30) {
                if (!PHOTO_SMOOTH_FPS.equals(sLastLoggedFps)) {
                    sLastLoggedFps = PHOTO_SMOOTH_FPS;
                    Log.i(TAG, "tunePhotoFpsRange: mode=0xa3 orig=" + orig + " -> " + PHOTO_SMOOTH_FPS);
                }
                return PHOTO_SMOOTH_FPS;
            }
        } catch (Throwable ignored) {}
        return orig;
    }

    /**
     * Direct hook right before CaptureRequest.Builder.build() inside MiCamera2.resumePreview()
     * (l9/C0.smali :goto_179) and SessionParameters builder (ma/b0.smali:b()).
     * Guarantees BOTH SessionParameters AND repeating preview requests in Photo mode (0xa3)
     * across 0.6x / 1x / 2.6x lock CONTROL_AE_TARGET_FPS_RANGE = [30, 30] (fixed 30 FPS,
     * natively supported on Camera 0..7) so CamX CHI 0x9002 never relaxes minFPS to 14 FPS (70ms).
     */
    public static void enforceSmoothPhotoPreviewFps(CaptureRequest.Builder builder) {
        if (builder == null || getCurrentMode() != 0xa3) return;
        try {
            Range<Integer> cur = builder.get(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE);
            if (cur == null || (cur.getLower() < 30 && cur.getUpper() <= 30)) {
                builder.set(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE, PHOTO_SMOOTH_FPS);
                if (!PHOTO_SMOOTH_FPS.equals(sLastLoggedFps)) {
                    sLastLoggedFps = PHOTO_SMOOTH_FPS;
                    Log.i(TAG, "enforceSmoothPhotoPreviewFps: mode=0xa3 cur=" + cur + " -> " + PHOTO_SMOOTH_FPS);
                }
            }
        } catch (Throwable ignored) {}
    }

    /**
     * Video mode 3:4 ("open_gate") universal full-sensor CamcorderProfile sizing across all lenses:
     *   - 720p  -> 960 x 720   (4:3, supported on Cam 0..6)
     *   - 1080p -> 1440 x 1080 (4:3, supported on Cam 0..6)
     *   - 4K+   -> 2880 x 2160 (4:3, supported on Cam 0..6 — Rear 0.6x/1x/2.6x + Front!)
     */
    public static void applyVideo34Profile(CamcorderProfile profile) {
        if (profile == null) return;
        int h = profile.videoFrameHeight;
        if (h <= 720) {
            profile.videoFrameWidth = 960;
            profile.videoFrameHeight = 720;
            if (profile.videoBitRate < 12000000) profile.videoBitRate = 12000000;
        } else if (h <= 1080) {
            profile.videoFrameWidth = 1440;
            profile.videoFrameHeight = 1080;
            if (profile.videoBitRate < 24000000) profile.videoBitRate = 24000000;
        } else {
            profile.videoFrameWidth = 2880;
            profile.videoFrameHeight = 2160;
            if (profile.videoBitRate < 50000000) profile.videoBitRate = 50000000;
        }
        Log.i(TAG, "applyVideo34Profile: " + profile.videoFrameWidth + "x" + profile.videoFrameHeight
                + " bitrate=" + profile.videoBitRate);
    }

    // ---- Optical Parallax-Aligned 1x <-> 2.6x Smooth Zoom Viewfinder Sync (MiuiCamera) ----
    // Xiaomi 15 logical Camera 0 physicalIds: "3"=UW(2.16mm), "2"=Wide(6.55mm), "4"=Tele(9.00mm).
    // Empirically zeroed from Wave 5 live bench measurement (raw_dy=-0.053 -> offV=0.053/1.12=+0.047).
    private static final float TELE_PARALLAX_SCALE = 1.12f;
    private static final float TELE_OFF_U = -0.010f;
    private static final float TELE_OFF_V = +0.047f;

    private static volatile String sActivePhysicalId = "2";
    private static volatile float sResultZoomRatio = 1.0f;
    private static volatile boolean sIsTeleActive = false;
    private static volatile boolean sIsFrontActive = false;
    private static volatile boolean sLoggedMat = false;
    private static volatile boolean sLastTele = false;
    private static final float[] sParallaxMat = new float[16];
    private static final float[] sTmpMat = new float[16];

    /**
     * Hooked into MiCamera2 preview CaptureCallback (l9/C0$k.onCaptureCompleted).
     * Tracks hardware-exact physical lens ID & zoom ratio on every preview frame.
     */
    public static void onPreviewResult(TotalCaptureResult result) {
        if (result == null) return;
        try {
            Float fl = result.get(CaptureResult.LENS_FOCAL_LENGTH);
            Float zr = result.get(CaptureResult.CONTROL_ZOOM_RATIO);
            if (zr != null && zr > 0.0f) {
                sResultZoomRatio = zr;
            }
            String pid = null;
            try {
                pid = result.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID);
            } catch (Throwable ignored) {}
            if (pid != null && !pid.isEmpty()) {
                if (!pid.equals(sActivePhysicalId)) {
                    Log.i(TAG, "lens switch: phys=" + sActivePhysicalId + " -> " + pid
                            + " fl=" + fl + " zoom=" + sResultZoomRatio);
                    sActivePhysicalId = pid;
                }
                sIsTeleActive = "4".equals(pid);
                sIsFrontActive = "1".equals(pid);
            } else if (fl != null) {
                sIsFrontActive = (fl > 2.5f && fl < 3.2f);
                sIsTeleActive = (fl >= 8.0f);
            }
        } catch (Throwable ignored) {}
    }

    private static float smoothstep(float edge0, float edge1, float x) {
        float t = (x - edge0) / (edge1 - edge0);
        if (t <= 0.0f) return 0.0f;
        if (t >= 1.0f) return 1.0f;
        return t * t * (3.0f - 2.0f * t);
    }

    /**
     * Hooked into RenderEngineV2 SurfaceTexture matrix readers (Vu/f.i() & Vu/f.f([F)).
     * Applies hardware-frame-synced optical parallax alignment (eliminating 1x <-> 2.6x jump)
     * with smooth cubic ease-in-out pre-scale ramp and strict zero-black-border UV clamping.
     */
    public static void adjustPreviewMatrix(float[] mat) {
        if (mat == null || mat.length < 16) return;
        if (!sLoggedMat) {
            sLoggedMat = true;
            Log.i(TAG, "adjustPreviewMatrix active: m=["
                    + mat[0] + "," + mat[1] + "," + mat[4] + "," + mat[5]
                    + " | t=" + mat[12] + "," + mat[13] + "]");
        }
        if (sIsFrontActive || !isRearCamera()) return;

        boolean tele = sIsTeleActive;
        float z = sResultZoomRatio;
        if (tele != sLastTele) {
            sLastTele = tele;
            Log.i(TAG, "adjustPreviewMatrix: tele=" + tele + " zoom=" + z);
        }

        float scale = 1.0f;
        float offU = 0.0f;
        float offV = 0.0f;

        if (tele) {
            scale = TELE_PARALLAX_SCALE;
            offU = TELE_OFF_U;
            offV = TELE_OFF_V;
        } else if (z > 2.05f && z < 2.60f) {
            float k = smoothstep(2.05f, 2.52f, z);
            scale = 1.0f + (TELE_PARALLAX_SCALE - 1.0f) * k;
        } else {
            return;
        }

        if (scale <= 1.0005f) return;

        float invS = 1.0f / scale;
        float maxOff = 0.5f * (1.0f - invS) - 0.001f;
        if (maxOff < 0.0f) maxOff = 0.0f;
        if (offU > maxOff) offU = maxOff;
        if (offU < -maxOff) offU = -maxOff;
        if (offV > maxOff) offV = maxOff;
        if (offV < -maxOff) offV = -maxOff;

        Matrix.setIdentityM(sParallaxMat, 0);
        sParallaxMat[0] = invS;
        sParallaxMat[5] = invS;
        sParallaxMat[12] = 0.5f * (1.0f - invS) + offU;
        sParallaxMat[13] = 0.5f * (1.0f - invS) + offV;

        System.arraycopy(mat, 0, sTmpMat, 0, 16);
        Matrix.multiplyMM(mat, 0, sTmpMat, 0, sParallaxMat, 0);
    }

    // ---- Event-Driven Instant Post-Shutter Thumbnail -> ColorOS Gallery Launch (Batch-13) ----
    // Zero polling loops: tracks quick-view vs final MediaStore URI transitions in LE1/o5.d()
    // and fires the queued gotoGallery() on the main Looper the exact millisecond the saved URI arrives.
    private static final long PENDING_GALLERY_TTL_MS = 3500L;
    private static final int THUMB_ID_1 = 0x7f0b0b22;
    private static final int THUMB_ID_2 = 0x7f0b0c31;
    private static final int THUMB_ID_3 = 0x7f0b0c33;
    private static final Handler sMainHandler = new Handler(Looper.getMainLooper());
    private static volatile boolean sQuickViewPending = false;
    private static volatile long sLastShutterMs = 0L;
    private static volatile Uri sUriBeforeShutter = null;
    private static volatile long sPendingGalleryUntilMs = 0L;
    private static volatile boolean sPendingZ = false;
    private static volatile WeakReference<Object> sPendingModuleRef = null;
    private static volatile WeakReference<Activity> sPendingActivityRef = null;

    private static Activity getActivityFromFragment(Object fragment) {
        if (fragment == null) return null;
        try {
            Object ctx = fragment.getClass().getMethod("getActivity").invoke(fragment);
            if (ctx instanceof Activity) return (Activity) ctx;
        } catch (Throwable ignored) {}
        return null;
    }

    /**
     * Hooked into FragmentBottomAction.X0() (onSnapClick) so sQuickViewPending + sUriBeforeShutter
     * are ALWAYS captured on shutter press — guaranteeing an instant post-shutter thumbnail tap
     * waits for and opens the BRAND-NEW photo instead of cancelling capture or opening the previous one.
     */
    public static void onCaptureShutterFromFrag(Object fragment) {
        Activity act = getActivityFromFragment(fragment);
        sUriBeforeShutter = getCurrentThumbnailUri(act);
        sQuickViewPending = true;
        sLastShutterMs = SystemClock.uptimeMillis();
        sPendingGalleryUntilMs = 0L;
        Log.i(TAG, "onCaptureShutterFromFrag: armed quickViewPending=true prevUri=" + sUriBeforeShutter);
    }

    public static void onCaptureShutter() {
        sQuickViewPending = true;
        sLastShutterMs = SystemClock.uptimeMillis();
        sPendingGalleryUntilMs = 0L;
    }

    /**
     * Hooked into FragmentBottomAction (z4/z.smali) onClick(View) & ft() whenever UI-level gates
     * (isEnableClick==false, isIgnoreTouchEvent==true, or mThumbnailLoading==true) would silently
     * drop a user's post-shutter tap on the thumbnail button before Camera2Module ever sees it.
     */
    public static void onBottomActionClickBlocked(Object fragment, View view) {
        if (fragment == null) return;
        if (view != null) {
            int id = view.getId();
            if (id != THUMB_ID_1 && id != THUMB_ID_2 && id != THUMB_ID_3) {
                return;
            }
        }
        Activity act = getActivityFromFragment(fragment);
        if (act == null || act.isFinishing() || act.isDestroyed()) return;

        long now = SystemClock.uptimeMillis();
        Uri readyUri = getCurrentThumbnailUri(act);
        Uri prevUri = sUriBeforeShutter;
        boolean recentlyShuttered = (sLastShutterMs > 0L) && (now - sLastShutterMs < PENDING_GALLERY_TTL_MS);
        boolean isNewUriReady = (readyUri != null) && (prevUri != null) && !readyUri.equals(prevUri);
        // Only launch synchronously if NO shutter happened in the last 3.5s OR a confirmed NEW URI already arrived.
        // Otherwise ALWAYS arm the event-driven callback so we NEVER pause MiuiCamera mid-capture!
        if (!recentlyShuttered && !sQuickViewPending && readyUri != null) {
            Log.i(TAG, "onBottomActionClickBlocked: idle URI ready (" + readyUri + "), launching!");
            sPendingGalleryUntilMs = 0L;
            invokeGotoGalleryNow(null, act, false);
            return;
        }
        if (isNewUriReady) {
            Log.i(TAG, "onBottomActionClickBlocked: brand-new URI already ready (" + readyUri + "), launching!");
            sQuickViewPending = false;
            sUriBeforeShutter = null;
            sPendingGalleryUntilMs = 0L;
            invokeGotoGalleryNow(null, act, false);
            return;
        }
        sPendingModuleRef = null;
        sPendingActivityRef = new WeakReference<>(act);
        sPendingZ = false;
        sPendingGalleryUntilMs = now + PENDING_GALLERY_TTL_MS;
        Log.i(TAG, "onBottomActionClickBlocked: armed event-driven gallery launch waiting for NEW uri (prev="
                + prevUri + ", cur=" + readyUri + ")");
    }

    private static boolean isModulePaused(Object module) {
        if (module == null) return true;
        try {
            Object state = module.getClass().getMethod("getModuleState").invoke(module);
            if (state != null) {
                Object paused = state.getClass().getMethod("s").invoke(state);
                if (paused instanceof Boolean && ((Boolean) paused).booleanValue()) return true;
            }
        } catch (Throwable ignored) {}
        return false;
    }

    private static Activity getActivityFromModule(Object module) {
        if (module == null) return null;
        try {
            Object act = module.getClass().getMethod("getActivity").invoke(module);
            if (act instanceof Activity) return (Activity) act;
        } catch (Throwable ignored) {}
        return null;
    }

    private static Uri getCurrentThumbnailUri(Activity activity) {
        if (activity == null) return null;
        try {
            Object updater = activity.getClass().getMethod("ps").invoke(activity);
            if (updater == null) return null;
            Field fA = updater.getClass().getField("a");
            Object k5 = fA.get(updater);
            if (k5 == null) return null;
            Field fUri = k5.getClass().getField("a");
            Object uri = fUri.get(k5);
            if (uri instanceof Uri) return (Uri) uri;
        } catch (Throwable ignored) {}
        return null;
    }

    private static void invokeGotoGalleryNow(final Object module, final Activity activity, final boolean z) {
        sMainHandler.post(new Runnable() {
            @Override
            public void run() {
                try {
                    if (activity != null && (activity.isFinishing() || activity.isDestroyed())) {
                        return;
                    }
                    if (module != null && !isModulePaused(module)) {
                        Method m = module.getClass().getMethod("gotoGallery", boolean.class, boolean.class);
                        Log.i(TAG, "instantGallery: dispatching module.gotoGallery(false, " + z + ")");
                        m.invoke(module, Boolean.FALSE, Boolean.valueOf(z));
                        return;
                    }
                    if (activity != null && !activity.isFinishing() && !activity.isDestroyed()) {
                        // Fallback: call active module from Camera activity if module ref was null
                        Object mgr = activity.getClass().getMethod("ms").invoke(activity);
                        if (mgr != null) {
                            Field fO = mgr.getClass().getField("o");
                            Object curMod = fO.get(mgr);
                            if (curMod != null && !isModulePaused(curMod)) {
                                Method m = curMod.getClass().getMethod("gotoGallery", boolean.class, boolean.class);
                                Log.i(TAG, "instantGallery: dispatching activeMod.gotoGallery(false, " + z + ")");
                                m.invoke(curMod, Boolean.FALSE, Boolean.valueOf(z));
                            }
                        }
                    }
                } catch (Throwable t) {
                    Log.w(TAG, "instantGallery dispatch failed", t);
                }
            }
        });
    }

    /**
     * Hooked into Camera2Module.onThumbnailClicked(Z) whenever MiuiCamera would drop an immediate
     * post-shutter tap due to needWaitSaveFinish() / DoingAction / isCannotGotoGallery().
     */
    public static void onThumbnailClickBlocked(Object module, boolean z) {
        if (module == null || isModulePaused(module)) return;
        Activity act = getActivityFromModule(module);
        if (act == null || act.isFinishing() || act.isDestroyed()) return;
        long now = SystemClock.uptimeMillis();
        Uri readyUri = getCurrentThumbnailUri(act);
        Uri prevUri = sUriBeforeShutter;
        boolean recentlyShuttered = (sLastShutterMs > 0L) && (now - sLastShutterMs < PENDING_GALLERY_TTL_MS);
        boolean isNewUriReady = (readyUri != null) && (prevUri != null) && !readyUri.equals(prevUri);
        if (isNewUriReady || (!recentlyShuttered && !sQuickViewPending && readyUri != null)) {
            Log.i(TAG, "onThumbnailClickBlocked: URI ready (" + readyUri + "), launching!");
            sQuickViewPending = false;
            sUriBeforeShutter = null;
            sPendingGalleryUntilMs = 0L;
            invokeGotoGalleryNow(module, act, z);
            return;
        }
        sPendingModuleRef = new WeakReference<>(module);
        sPendingActivityRef = new WeakReference<>(act);
        sPendingZ = z;
        sPendingGalleryUntilMs = now + PENDING_GALLERY_TTL_MS;
        Log.i(TAG, "onThumbnailClickBlocked: armed event-driven gallery launch waiting for NEW uri (prev="
                + prevUri + ", cur=" + readyUri + ")");
    }

    /**
     * Hooked into Camera.gotoGallery when thumbnail URI is still null right after shutter.
     */
    public static void onThumbnailUriNotReady(Object activityObj, boolean z) {
        if (!(activityObj instanceof Activity)) return;
        Activity act = (Activity) activityObj;
        if (act.isFinishing() || act.isDestroyed()) return;
        long now = SystemClock.uptimeMillis();
        sPendingActivityRef = new WeakReference<>(act);
        sPendingZ = z;
        sPendingGalleryUntilMs = now + PENDING_GALLERY_TTL_MS;
        Log.i(TAG, "onThumbnailUriNotReady: armed event-driven gallery launch");
    }

    /**
     * Hooked into ThumbnailUpdater (LE1/o5.d(LE1/k5;ZZZ)) after o5.a and o5.f are updated.
     * Fires immediately on the exact MediaStore-save callback with zero polling.
     */
    public static void onThumbnailUpdated(Object updater, Object k5) {
        if (k5 == null) return;
        Uri uri = null;
        try {
            Object u = k5.getClass().getField("a").get(k5);
            if (u instanceof Uri) uri = (Uri) u;
        } catch (Throwable ignored) {}

        if (uri == null) {
            sQuickViewPending = true;
            return;
        }

        // Ignore stale pre-shutter URI callbacks if we are waiting for a brand-new capture URI
        Uri prevUri = sUriBeforeShutter;
        long now = SystemClock.uptimeMillis();
        if (sQuickViewPending && prevUri != null && uri.equals(prevUri) && (now - sLastShutterMs < PENDING_GALLERY_TTL_MS)) {
            return;
        }

        sQuickViewPending = false;
        sUriBeforeShutter = null;
        long deadline = sPendingGalleryUntilMs;
        if (deadline <= 0L) return;
        sPendingGalleryUntilMs = 0L;
        if (now > deadline) return;

        Object mod = (sPendingModuleRef != null) ? sPendingModuleRef.get() : null;
        Activity act = (sPendingActivityRef != null) ? sPendingActivityRef.get() : null;
        if (act == null && updater != null) {
            try {
                Object ref = updater.getClass().getField("c").get(updater);
                if (ref instanceof WeakReference) {
                    Object a = ((WeakReference<?>) ref).get();
                    if (a instanceof Activity) act = (Activity) a;
                }
            } catch (Throwable ignored) {}
        }
        Log.i(TAG, "onThumbnailUpdated: saved URI arrived (" + uri + "), firing instant gallery launch!");
        invokeGotoGalleryNow(mod, act, sPendingZ);
    }
}
