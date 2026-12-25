#!/usr/bin/env python3
"""Sixth build step of the MagicOS camera port: adds the Phase 7.4 changes to the APK made by build_phase72.py.

Same variables and options as build_phase68.py:
  BASE_APK=MiuiCamera_p72.apk OUT_APK=MiuiCamera_p74.apk python3 build_phase74.py [--dex-only FOLDER]
CLOUD_STYLES (optional): folder with frame styles that Photo has downloaded on the phone,
a copy of /data/data/com.android.camera/files/watermarks. They are then offered in Video too.
"""
import os
import sys
import tempfile
import zipfile
from pathlib import Path

import build_phase68

sys.path.insert(0, str(Path(__file__).resolve().parent / 'phase74'))
from video_styles import video_styles

build_phase68.PATCH = build_phase68.PATCH.with_name('mi18pro_6.8.003500.6_phase74_smali.patch')
build_phase68.TREES = ('classes', 'classes3', 'classes8')


def add_styles(apk, target):
    """Copy of the APK with the frame styles of Photo in the folder for Video."""
    with tempfile.TemporaryDirectory() as nothing:
        styles = video_styles(apk, Path(os.environ.get('CLOUD_STYLES', nothing)))
    with zipfile.ZipFile(apk) as source, zipfile.ZipFile(target, 'w') as output:
        for entry in source.infolist():
            output.writestr(entry, styles.pop(entry.filename, None) or source.read(entry.filename))
        for name, content in styles.items():
            output.writestr(name, content)


def main():
    if '--dex-only' not in sys.argv:
        with tempfile.TemporaryDirectory(prefix='cam_phase74_') as folder:
            base = Path(folder) / 'base.apk'
            add_styles(Path(os.environ['BASE_APK']), base)
            os.environ['BASE_APK'] = str(base)
            build_phase68.main()
    else:
        build_phase68.main()


if __name__ == '__main__':
    main()
