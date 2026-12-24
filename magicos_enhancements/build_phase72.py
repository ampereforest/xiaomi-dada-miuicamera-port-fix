#!/usr/bin/env python3
"""Fifth build step of the MagicOS camera port: adds the Phase 7.2 changes to the APK made by build_phase71.py.

Same variables and options as build_phase68.py:
  BASE_APK=MiuiCamera_p71.apk OUT_APK=MiuiCamera_p72.apk python3 build_phase72.py [--dex-only FOLDER]
"""
import build_phase68

build_phase68.PATCH = build_phase68.PATCH.with_name('mi18pro_6.8.003500.6_phase72_smali.patch')
build_phase68.TREES = ('classes', 'classes3', 'classes4', 'classes5', 'classes8')

if __name__ == '__main__':
    build_phase68.main()
