package com.iqiyi.android.qigsaw.core.splitinstall;

import android.content.Context;
import android.util.Log;

import com.iqiyi.android.qigsaw.core.common.SplitBaseInfoProvider;
import com.iqiyi.android.qigsaw.core.splitrequest.splitinfo.SplitInfo;
import com.iqiyi.android.qigsaw.core.splitrequest.splitinfo.SplitInfoManagerService;
import com.iqiyi.android.qigsaw.core.splitrequest.splitinfo.SplitPathManager;

/**
 * Prepares the camera modes that the ROM ships (Panorama, Long exposure, Sticker avatars), so that they never need
 * a download. Runs once in the background after the app data was cleared; later starts only check three marker files.
 */
public final class DadaBuiltInSplits {
    private static final String TAG = "DadaBuiltInSplits";
    private static final String[] NAMES = {"panorama", "ambilight", "mimojifu2"};
    private static Thread worker;

    private DadaBuiltInSplits() {
    }

    public static synchronized void start(final Context context) {
        if (worker != null) {
            return;
        }
        worker = new Thread(TAG) {
            @Override
            public void run() {
                prepare(context);
            }
        };
        worker.start();
    }

    /** The split loader reads the marker files once, therefore it has to wait for a first run that is still busy. */
    public static void await(Context context) {
        start(context);
        try {
            worker.join();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private static void prepare(Context context) {
        try {
            SplitBaseInfoProvider.setPackageName(context.getPackageName());
            SplitInfoManagerService.install(context, true);
            SplitPathManager.install(context);
            for (String name : NAMES) {
                prepare(context, name);
            }
        } catch (RuntimeException e) {
            Log.w(TAG, "The mode packages stay as they are", e);
        }
    }

    private static void prepare(Context context, String name) {
        SplitInfo split = SplitInfoManagerService.getInstance().getSplitInfo(context, name);
        if (split == null || !split.isBuiltIn() || SplitPathManager.require().getSplitMarkFile(split).exists()) {
            return;
        }
        long start = System.nanoTime();
        try {
            new SplitInstallerImpl(context, false).install(true, split);
            Log.i(TAG, name + " ready after " + (System.nanoTime() - start) / 1000000 + " ms");
        } catch (Exception e) {
            Log.w(TAG, name + " cannot be prepared", e);
        }
    }
}
