#!/usr/bin/env python3
"""Fourth build step of the MagicOS camera port: adds the Phase 7.1 changes to the APK made by the earlier steps.

  BASE_APK=MiuiCamera_p70.apk OUT_APK=MiuiCamera_p71.apk SPLITS=FOLDER OUT_SPLITS=FOLDER NDK=ANDROID_NDK python3 build_phase71.py

SPLITS holds panorama.apk, ambilight.apk and mimojifu2.apk, the unchanged packages that the app downloads for these modes
(they are the vendor's and not part of this repository). OUT_SPLITS gets libsplit_*.so for MiuiCamera/lib/arm64 in the ROM.
Signing and tools: see build_phase68.py.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import build_phase68

HERE = Path(__file__).resolve().parent
MANIFEST = 'assets/qigsaw_5.0.0.0_2.0.json'
BUILT_IN = ('panorama', 'ambilight', 'mimojifu2')
MAKER_OF_PANORAMA, MAKER_OF_INTERPOLATOR = 'dada_panorama_maker', 'dada_interpolator_maker'
PANORAMA_LIBRARIES = ('morpho_sensor_fusion', 'morpho_panorama_gp3')
INTERPOLATOR_LIBRARIES = ('video_extra_interpolator',)
ABI = 'arm64-v8a'


def md5(data):
    return hashlib.md5(data).hexdigest()


def maker_library(name, archive, vendor_libraries, work):
    """Compile hardware_maker.c so that it loads the (unchanged) vendor libraries of this archive."""
    with zipfile.ZipFile(archive) as source:
        for vendor in vendor_libraries:
            source.extract(f'lib/{ABI}/lib{vendor}.so', work / name)
    library = work / f'lib{name}.so'
    clang = Path(os.environ['NDK']) / 'toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android34-clang'
    subprocess.run([clang, '-shared', '-Os', '-Wall', '-Werror', '-fvisibility=hidden',
                    '-Wl,-s,--no-as-needed,--allow-shlib-undefined,-z,max-page-size=16384,--enable-new-dtags,-rpath,$ORIGIN',
                    f'-Wl,-soname,{library.name}', '-o', library, HERE / 'phase71/native/hardware_maker.c',
                    '-L', work / f'{name}/lib/{ABI}', *(f'-l{vendor}' for vendor in vendor_libraries)], check=True)
    return library


def add_library(split, package, library):
    with zipfile.ZipFile(package, 'a') as archive:
        archive.writestr(zipfile.ZipInfo(f'lib/{ABI}/{library.name}', (1981, 1, 1, 1, 1, 2)), library.read_bytes())
    split['nativeLibraries'][0]['jniLibs'].append(
        {'name': library.name, 'md5': md5(library.read_bytes()), 'size': library.stat().st_size})
    split.update(md5=md5(package.read_bytes()), size=package.stat().st_size)


def split_manifest(original, work):
    manifest, target = json.loads(original), Path(os.environ['OUT_SPLITS'])
    target.mkdir(parents=True, exist_ok=True)
    for split in manifest['splits']:
        name = split['splitName']
        if name not in BUILT_IN:
            continue
        package = Path(os.environ['SPLITS']) / f'{name}.apk'
        if md5(package.read_bytes()) != split['md5']:
            raise RuntimeError(f'{package} is not the file of the manifest')
        split.update(url=f'native://libsplit_{name}.so', builtIn=True)
        built_in = Path(shutil.copyfile(package, target / f'libsplit_{name}.so'))
        if name == 'panorama':
            add_library(split, built_in, maker_library(MAKER_OF_PANORAMA, package, PANORAMA_LIBRARIES, work))
    return json.dumps(manifest, separators=(',', ':')).encode()


def main():
    build_phase68.PATCH = HERE / 'mi18pro_6.8.003500.6_phase71_smali.patch'
    build_phase68.TREES = ('classes', 'classes3', 'classes10')
    apk = Path(os.environ['BASE_APK'])
    with tempfile.TemporaryDirectory(prefix='cam_phase71_') as folder:
        work = Path(folder)
        changed = build_phase68.rebuild_dex(apk, work)
        library = maker_library(MAKER_OF_INTERPOLATOR, apk, INTERPOLATOR_LIBRARIES, work)
        with zipfile.ZipFile(apk) as base:
            changed[MANIFEST] = split_manifest(base.read(MANIFEST), work)
        extended = work / 'extended.apk'
        shutil.copyfile(apk, extended)
        with zipfile.ZipFile(extended, 'a') as archive:
            archive.writestr(f'lib/{ABI}/{library.name}', library.read_bytes())
        build_phase68.pack(extended, changed, work, Path(os.environ['OUT_APK']))


if __name__ == '__main__':
    main()
