#!/usr/bin/env python3
"""Third build step of the MagicOS camera port: adds the Phase 6.9 changes to the APK made by build_phase68.py.

Same variables and options as build_phase68.py:
  BASE_APK=MiuiCamera_p68.apk OUT_APK=MiuiCamera_p69.apk python3 build_phase69.py [--dex-only FOLDER]
"""
import build_phase68

build_phase68.PATCH = build_phase68.PATCH.with_name('mi18pro_6.8.003500.6_phase69_smali.patch')

if __name__ == '__main__':
    build_phase68.main()
