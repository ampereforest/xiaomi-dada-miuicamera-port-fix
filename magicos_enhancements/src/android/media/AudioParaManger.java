package android.media;

import android.content.Context;

/**
 * No-op stand-in for the MIUI framework class of the same name (Xiaomi audio zoom / Ozo tuning).
 *
 * MagicOS has no such class. The recorder wrappers of the camera app keep a field of type
 * {@link TuneListener}, so without this class Movie mode dies in {@code iq.q.<init>} with
 * NoClassDefFoundError before its capture session starts. Every call reports "unsupported"
 * ({@code false}, {@code null}, {@code -1}) so the app keeps its plain recording path.
 */
public class AudioParaManger {

    /** Marker interface; the app's implementer declares no methods. */
    public interface TuneListener {
    }

    /** Callbacks from the audio effect engine; never fired by this stub. */
    public interface EventListener {
        void onAudioLevel(int level, int channel);

        void onMicBlocking(int state, int channel);
    }

    public AudioParaManger(MediaRecorder recorder, Context context) {
    }

    public AudioParaManger(AudioRecord record, Context context) {
    }

    public boolean createAudioEffects(int type) {
        return false;
    }

    public void createAudioObject(EventListener events, TuneListener tune) {
    }

    public void createOzo(EventListener events) {
    }

    public void createOzo(EventListener events, TuneListener tune) {
    }

    public boolean creatOzoEffect(int type) {
        return false;
    }

    public int[] getAudioConfig() {
        return null;
    }

    public boolean init(int a, int b, int c, double d, double e, double f, double g, double h,
            boolean i) {
        return false;
    }

    public void prepare() {
    }

    public void start() {
    }

    public void releaseAudioEffect() {
    }

    public void releaseOzoEffect() {
    }

    public void setAudioFocusAzimuth(double azimuth) {
    }

    public void setAudioFocusAzimuth(double azimuth, int index) {
    }

    public void setAudioFocusElevation(double elevation) {
    }

    public void setAudioFocusElevation(double elevation, int index) {
    }

    public void setAudioFocusHeight(double height) {
    }

    public void setAudioFocusWidth(double width) {
    }

    public void setAudioWindNoise(boolean on) {
    }

    public void setAudioZoomLevel(double level) {
    }

    public int setFocusRegion(int a, int b, int c, int d, int e) {
        return -1;
    }

    public int setViewRegion(int a, int b, int c, int d, int e) {
        return -1;
    }

    public void setMaxSupportLevel(int level) {
    }

    public void setRecordType(int type) {
    }

    public void setUserGain(double gain) {
    }

    public void setUserMode(boolean on) {
    }
}
