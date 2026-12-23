#!/usr/bin/env python3
"""Second build step of the MagicOS camera port: adds the Phase 6.8 changes.

Input is the APK made by build_cam68pro_magicos.py. The patch holds every changed smali file, the
compiled helpers from src/ included. Four dex files are rebuilt, all other entries stay as they are.

  BASE_APK=MiuiCamera_mi18pro.apk OUT_APK=MiuiCamera_p68.apk python3 build_phase68.py [--dex-only FOLDER]

Needs baksmali, smali and patch in PATH. For the signed APK also ANDROID_BUILD_TOOLS, SIGN_KEYSTORE,
SIGN_KS_PASS and SIGN_KS_ALIAS. --dex-only writes just the four dex files and needs none of these.
"""
import os
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PATCH = Path(__file__).resolve().parent / 'mi18pro_6.8.003500.6_phase68_smali.patch'
TREES = ('classes', 'classes2', 'classes3', 'classes8')
SIGNATURE_SUFFIXES = ('.SF', '.RSA', '.DSA', '.EC', 'MANIFEST.MF')


def run(*command):
    subprocess.run([str(part) for part in command], check=True, stdout=subprocess.DEVNULL)


def is_signature(name):
    return name.startswith('META-INF/') and name.endswith(SIGNATURE_SUFFIXES)


def rebuild_dex(apk, work):
    """Return the new content of the changed dex files by entry name."""
    with zipfile.ZipFile(apk) as source:
        for tree in TREES:
            (work / f'{tree}.dex').write_bytes(source.read(f'{tree}.dex'))
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda t: run('baksmali', 'd', '-a', '36', work / f'{t}.dex', '-o', work / t), TREES))
        run('patch', '-p1', '-s', '-d', work, '-i', PATCH)
        list(pool.map(lambda t: run('smali', 'a', '-a', '36', work / t, '-o', work / f'new_{t}.dex'), TREES))
    return {f'{tree}.dex': (work / f'new_{tree}.dex').read_bytes() for tree in TREES}


def pack(apk, new_dex, work, output):
    tools = Path(os.environ['ANDROID_BUILD_TOOLS'])
    unsigned, aligned = work / 'unsigned.apk', work / 'aligned.apk'
    with zipfile.ZipFile(apk) as source, zipfile.ZipFile(unsigned, 'w') as target:
        for entry in source.infolist():
            if not is_signature(entry.filename):
                target.writestr(entry, new_dex.get(entry.filename) or source.read(entry.filename))
    run(tools / 'zipalign', '-f', '-P', '16', '4', unsigned, aligned)
    run(tools / 'apksigner', 'sign', '--ks', os.environ['SIGN_KEYSTORE'], '--ks-pass', 'env:SIGN_KS_PASS',
        '--ks-key-alias', os.environ['SIGN_KS_ALIAS'], '--v4-signing-enabled', 'false', '--out', output, aligned)


def main():
    apk = Path(os.environ['BASE_APK'])
    with tempfile.TemporaryDirectory(prefix='cam_phase68_') as folder:
        work = Path(folder)
        new_dex = rebuild_dex(apk, work)
        if sys.argv[1:2] == ['--dex-only']:
            for name, content in new_dex.items():
                (Path(sys.argv[2]) / name).write_bytes(content)
        else:
            pack(apk, new_dex, work, Path(os.environ['OUT_APK']))


if __name__ == '__main__':
    main()
