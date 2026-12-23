#!/usr/bin/env python3
"""Give MiuiCamera an adaptive icon with a themed (monochrome) layer. Every other file of the APK stays byte-identical.

Usage: add_monet_icon.py IN.apk OUT_UNSIGNED.apk AAPT2 ANDROID_JAR WORK_DIR

The icon is a plain picture in three densities (0x7f110000). The table gets a second entry (0x7f110001) for the largest
picture; the old entry then points to the adaptive icon. The two smaller pictures are not used any more: the string
that named the first one now names the XML file, so the string pool keeps its size.
"""
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ICON, PICTURE = 0x7F110000, 0x7F110001
LARGE, UNUSED = 'res/9eM.webp', ('res/znu.webp', 'res/Mc7.webp')
XML = 'res/znu0.xml'
TABLE, STRINGS, PACKAGE, TYPE_SPEC, TYPE = 0x0002, 0x0001, 0x0200, 0x0202, 0x0201


def compiled_icon(source, aapt2, android_jar, work):
    """Compile the XML with @mipmap/icon_picture fixed to PICTURE."""
    project = work / 'icon'
    for folder in ('res/mipmap-anydpi-v26', 'res/mipmap-xxxhdpi'):
        (project / folder).mkdir(parents=True, exist_ok=True)
    (project / 'res/mipmap-anydpi-v26/icon.xml').write_bytes(source.read_bytes())
    (project / 'res/mipmap-xxxhdpi/icon_picture.webp').write_bytes(b'')
    (project / 'AndroidManifest.xml').write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="icon.tool"/>')
    (project / 'ids.txt').write_text(f'icon.tool:mipmap/icon = {ICON:#x}\nicon.tool:mipmap/icon_picture = {PICTURE:#x}\n')
    run = lambda *args: subprocess.run([str(a) for a in args], check=True, timeout=60)
    run(aapt2, 'compile', '--dir', project / 'res', '-o', project / 'res.zip')
    run(aapt2, 'link', '-o', project / 'icon.apk', '--manifest', project / 'AndroidManifest.xml', '-I', android_jar,
        '--min-sdk-version', '31', '--stable-ids', project / 'ids.txt', project / 'res.zip')
    with zipfile.ZipFile(project / 'icon.apk') as apk:
        name, = [n for n in apk.namelist() if n.endswith('icon.xml')]
        return apk.read(name)


def chunks(data, start, end):
    while start < end:
        kind, header, size = struct.unpack_from('<HHI', data, start)
        yield kind, start, header, size
        start += size


def string_index(data, pool, text):
    """Return (index, offset of the characters) in a UTF-8 string pool."""
    count, _, flags, strings = struct.unpack_from('<IIII', data, pool + 8)
    if not flags & 0x100:
        raise RuntimeError('UTF-8 string pool expected')
    wanted = bytes([len(text), len(text)]) + text.encode() + b'\0'
    for index in range(count):
        offset = pool + strings + struct.unpack_from('<I', data, pool + 28 + 4 * index)[0]
        if data[offset:offset + len(wanted)] == wanted:
            return index, offset + 2
    raise RuntimeError(f'{text} not found')


def grow(data, edits, sizes):
    """Insert bytes ({offset: bytes}) and enlarge the chunks (starts in `sizes`) that contain them."""
    for start, extra in sizes:
        struct.pack_into('<I', data, start + 4, struct.unpack_from('<I', data, start + 4)[0] + extra)
    for offset in sorted(edits, reverse=True):
        data[offset:offset] = edits[offset]


def new_table(data):
    data = bytearray(data)
    _, header, size = struct.unpack_from('<HHI', data, 0)
    parts = list(chunks(data, header, size))
    pool = next(start for kind, start, _, _ in parts if kind == STRINGS)
    package, package_header, package_size = next((s, h, z) for kind, s, h, z in parts if kind == PACKAGE)
    large = string_index(data, pool, LARGE)[0]
    xml, xml_offset = string_index(data, pool, UNUSED[0])
    data[xml_offset:xml_offset + len(XML)] = XML.encode()
    edits, sizes, grown = {}, [], 0
    for kind, start, head, length in chunks(data, package + package_header, package + package_size):
        if kind not in (TYPE_SPEC, TYPE) or data[start + 8] != ICON >> 16 & 0xFF:
            continue
        if kind == TYPE_SPEC:
            if struct.unpack_from('<I', data, start + 12)[0] != 1:
                raise RuntimeError('One icon entry expected')
            struct.pack_into('<I', data, start + 12, 2)
            edits[start + head + 4] = bytes(data[start + head:start + head + 4])
            sizes.append((start, 4))
            grown += 4
            continue
        flags, count, entries = data[start + 9], *struct.unpack_from('<II', data, start + 12)
        if flags or count != 1:
            raise RuntimeError('Unexpected icon table')
        entry = start + entries + struct.unpack_from('<I', data, start + head)[0]
        body = bytes(data[entry:entry + 16])          # ResTable_entry (8) + Res_value (8)
        if struct.unpack('<H', body[:2])[0] != 8 or body[11] != 3:
            raise RuntimeError('Unexpected icon entry')
        picture = body[:12] + struct.pack('<I', large)
        struct.pack_into('<I', data, entry + 12, xml)
        struct.pack_into('<II', data, start + 12, 2, entries + 4)
        edits[start + head + 4] = struct.pack('<I', entry + 16 - start - entries)
        edits[entry + 16] = picture
        sizes.append((start, 20))
        grown += 20
    grow(data, edits, [*sizes, (package, grown), (0, grown)])
    return bytes(data)


def main():
    source, target, aapt2, android_jar, work = map(Path, sys.argv[1:6])
    icon = compiled_icon(Path(__file__).with_name('ic_camera.xml'), aapt2, android_jar, work)
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, 'w') as new:
        for item in old.infolist():
            name = item.filename
            if name in UNUSED or name.startswith('META-INF/') and name.count('/') == 1 and name.endswith(('.SF', '.RSA', 'MANIFEST.MF')):
                continue
            new.writestr(item, new_table(old.read(item)) if name == 'resources.arsc' else old.read(item))
        new.writestr(zipfile.ZipInfo(XML), icon, zipfile.ZIP_DEFLATED)
    print('icon added,', target.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
